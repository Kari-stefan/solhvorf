"""SaveManager: les og skrifar save.json á öruggan hátt (kafli 25; v3 · V08).

Hleðsla (mynd 33): skrá ekki til → sjálfgildi (skrifuð strax); ógilt JSON, ekki dict
eða tegundavilla → save.corrupt.json, svo er save.bak.json reynd sömu leið og sjálfgildi
aðeins ef afritið er líka ónothæft; gilt → migrate, deep merge við sjálfgildi,
uppfærslur efnispakka og klemmun. Skrif fara í save.tmp (flush og fsync) og svo
os.replace() yfir save.json. Skemmd skrá eða skrif sem bregðast stöðva aldrei leikinn.

v3 · V08:
- `version` 2 (`migrate_1_to_2`). Afrekin og vistunarlyklar efnispakka
  (`reg.save_default`, `reg.save_upgrade`) eru lesin úr `content.REGISTRY` letilega, við
  hvert kall, í gegnum `_registry()` (próf skipta því út fyrir tímabundna `Registry`).
- Afrit við hlið vistunarinnar: `save.bak.json` (fyrsta vel heppnaða save() hvers
  SaveManager afritar þá save.json sem er á diski á undan skrifunum),
  `save.v<n>.bak.json` (upprunalega skráin eftir uppfærslu úr útgáfu n, á undan fyrstu
  skrifum; aldrei yfirskrifað) og `save.v<n>.newer.json` (vistun úr nýrri útgáfu;
  aldrei yfirskrifað). Afrit sem mistekst stöðvar ekki vistunina.
- `SaveManager.notices`: [(lykill, dict)] sem load() fyllir; Game sýnir þær sem
  tilkynningar (strings.TOAST[lykill + "_title" / "_body"]).
- Ákvörðun B (samsetning bylgju 2): save.json sem er til en verður ekki lesin (OSError,
  ekki skemmt JSON) setur `read_only`: sjálfgildi í minni, save() skrifar ekkert og
  skilar False, og tilkynningin `save_unreadable` fer í notices.
"""

import copy
import json
import logging
import os
import shutil

from .. import content
content.ensure_loaded()         # V08: afrek og vistunarlyklar efnispakka eru skráð

from ..config import GARMENTS, RUN_HISTORY_MAX, SAVE_PATH, SAVE_VERSION, WEAPONS

TMP_NAME = "save.tmp"
CORRUPT_NAME = "save.corrupt.json"
BAK_NAME = "save.bak.json"                 # V08: fyrsta vistun hverrar keyrslu
VERSION_BAK_NAME = "save.v{n}.bak.json"    # V08: upprunaleg skrá útgáfu n
NEWER_NAME = "save.v{n}.newer.json"        # V08: vistun úr nýrri útgáfu
COPY_TMP_SUFFIX = ".tmp"                   # afrit fer fyrst hingað og svo os.replace()
DEFAULT_WEAPON = "atgeir"
JSON_INDENT = 2

VERSION_KEY = "version"
UPGRADES_KEY = "upgrades"                  # V08: uid skráðra uppfærslna sem hafa keyrt
RESERVED_KEYS = (VERSION_KEY, UPGRADES_KEY)   # skráð slóð má ekki byrja á þessum

# Tilkynningar sem load() setur í SaveManager.notices (V08).
NOTICE_FROM_BACKUP = "from_backup"
NOTICE_CORRUPT = "corrupt"
NOTICE_NEWER = "newer"
NOTICE_UNREADABLE = "save_unreadable"      # ákvörðun B: save.json ólæsileg (OSError)

VOLUME_KEYS = ("master_volume", "sfx_volume", "music_volume", "screen_shake")
TOGGLE_KEYS = ("muted", "fullscreen", "vsync", "damage_numbers", "show_fps")
UNIT_MIN, UNIT_MAX = 0.0, 1.0

log = logging.getLogger("solhvorf.save")

# Ástæður þess að skrá varð ekki lesin (_read_json).
_MISSING, _UNREADABLE, _CORRUPT = "missing", "unreadable", "corrupt"


def _registry():
    """Efnisskráin sem vistunin les (letilega, við hvert kall). Próf skipta fallinu út
    fyrir tímabundna `content.Registry`."""
    return content.REGISTRY


# Kafli 18: afrekin 16, í þessari röð; afrek efnispakka koma á eftir í skráningarröð.
_BASE_ACHIEVEMENT_IDS = (
    "first_light", "daybreak", "new_clothes", "solstice", "untouched",
    "in_the_dark", "last_drop", "thief_caught", "stone_garden", "collector",
    "master", "before_dawn", "rune_master", "knitting", "dancer", "perseverance",
)
_ACHIEVEMENT_IDS = _BASE_ACHIEVEMENT_IDS + tuple(
    aid for aid in _registry().achievements if aid not in _BASE_ACHIEVEMENT_IDS)


def _achievement_default():
    return {"unlocked": False, "date": None, "progress": 0}


# Kafli 25: skráin eins og hún lítur út við fyrstu keyrslu (jafnframt sjálfgildið).
# default_save() bætir við afrekum og vistunarlyklum efnispakka og "upgrades".
_DEFAULT_SAVE = {
    "version": 2,
    "meta": {
        "silver": 0,
        "garments": {
            "vettlingar": 0,
            "hufa": 0,
            "skor": 0,
            "sokkar": 0,
            "trefill": 0,
            "peysa": 0,
        },
        "weapons_unlocked": ["atgeir"],
        "selected_weapon": "atgeir",
        "bosses_defeated": {
            "natttroll": 0,
            "jolakottur": 0,
            "gryla": 0,
        },
        "intros_seen": [],
        "hints_seen": [],
    },
    "settings": {
        "master_volume": 0.8,
        "sfx_volume": 1.0,
        "music_volume": 0.6,
        "muted": False,
        "fullscreen": False,
        "vsync": True,
        "screen_shake": 1.0,
        "damage_numbers": True,
        "show_fps": False,
    },
    "achievements": {aid: _achievement_default() for aid in _ACHIEVEMENT_IDS},
    "stats": {
        "runs_started": 0,
        "runs_won": 0,
        "total_kills": 0,
        "kills_by_enemy": {},
        "bosses_defeated": {},
        "deaths_by_source": {},
        "total_silver": 0,
        "playtime_s": 0,
        "best_time_s": None,
        "highest_biome": 0,
        "damage_dealt": 0,
        "hearts_lost": 0,
        "dashes": 0,
        "iframe_dodges": 0,
        "dark_kills": 0,
        "braziers_lit": 0,
        "flares": 0,
        "oil_stolen_back": 0,
        "runs_by_weapon": {},
        "wins_by_weapon": {},
    },
    "run_history": [],
}


def _upgrade_ids(reg):
    return [uid for uid, _fn in getattr(reg, "save_upgrades", ())]


def _insert_registered(data, path, value):
    """Setur skráð sjálfgildi á slóð sína. ValueError ef slóðin byrjar á version eða
    upgrades, foreldri hennar er ekki dict eða hún er þegar til (kafli 25)."""
    if path[0] in RESERVED_KEYS:
        raise ValueError(f"vistunarlykill {path!r}: {path[0]!r} er frátekið")
    parent = data
    for depth, part in enumerate(path[:-1]):
        if part not in parent:
            parent[part] = {}
        child = parent[part]
        if not isinstance(child, dict):
            raise ValueError(f"vistunarlykill {path!r}: foreldrið "
                             f"{path[:depth + 1]!r} er ekki dict")
        parent = child
    key = path[-1]
    if key in parent:
        raise ValueError(f"vistunarlykill {path!r} er þegar til í kafla 25")
    parent[key] = copy.deepcopy(value)


def default_save():
    """Nýtt (djúpt) afrit af sjálfgildi vistunarinnar (kafli 25), með afrekum og
    vistunarlyklum efnispakka (`_registry()`) og "upgrades" = öll skráð uid (ný vistun
    þarf enga uppfærslu)."""
    reg = _registry()
    data = copy.deepcopy(_DEFAULT_SAVE)
    achievements = data["achievements"]
    for aid in getattr(reg, "achievements", ()):
        if aid not in achievements:
            achievements[aid] = _achievement_default()
    for path, value in getattr(reg, "save_defaults", ()):
        _insert_registered(data, path, value)
    data[UPGRADES_KEY] = _upgrade_ids(reg)
    return data


def deep_merge(defaults, data):
    """Lyklar sem vantar í data eru fylltir úr defaults (endurkvæmt); óþekktir lyklar
    í data haldast. Ef sjálfgildið er dict en gildið í data ekki, kemur sjálfgildið."""
    if not isinstance(data, dict):
        return copy.deepcopy(defaults)
    out = dict(data)
    for key, dval in defaults.items():
        if key not in out:
            out[key] = copy.deepcopy(dval)
        elif isinstance(dval, dict):
            out[key] = deep_merge(dval, out[key])
    return out


def migrate_0_to_1(data):
    """Skrá án "version": version = 1 og öll sjálfgildi fyllt."""
    out = deep_merge(default_save(), data if isinstance(data, dict) else {})
    out["version"] = 1
    return out


def migrate_1_to_2(data):
    """version 1 → 2 (V08). Hreint: engin uppfærsla hefur keyrt á eldri skrá, svo allar
    skráðar uppfærslur keyra í load()."""
    out = dict(data)
    out["version"] = 2
    out[UPGRADES_KEY] = []
    return out


# Eitt fall per útgáfuskref: útgáfa → fall sem uppfærir í næstu útgáfu.
MIGRATIONS = {0: migrate_0_to_1, 1: migrate_1_to_2}


def _version_of(data):
    v = data.get("version")
    if isinstance(v, bool) or not isinstance(v, int):
        return 0
    return v


def migrate(data):
    """Uppfærir data skref fyrir skref upp í SAVE_VERSION."""
    version = _version_of(data)
    while version < SAVE_VERSION and version in MIGRATIONS:
        data = MIGRATIONS[version](data)
        version = _version_of(data)
    return data


def _clean_upgrades(value, reg):
    """Listi uid (strengir); ranga tegund fær sjálfgildið (öll skráð uid)."""
    if not isinstance(value, list):
        return _upgrade_ids(reg)
    return [uid for uid in value if isinstance(uid, str)]


def apply_upgrades(data, reg=None):
    """Keyrir hverja skráða uppfærslu (reg.save_upgrades, í skráningarröð) sem er ekki í
    data["upgrades"] og bætir uid hennar við. Hver keyrir á afriti: kasti hún er henni
    sleppt (ekki merkt; reynd næst) og gögnin standa óbreytt. Skilar (data, [(uid,
    villa)])."""
    reg = _registry() if reg is None else reg
    done = _clean_upgrades(data.get(UPGRADES_KEY), reg)
    errors = []
    for uid, fn in getattr(reg, "save_upgrades", ()):
        if uid in done:
            continue
        trial = copy.deepcopy(data)
        try:
            out = fn(trial)
        except Exception as exc:            # uppfærsla pakka má aldrei skemma vistunina
            errors.append((uid, exc))
            log.warning("Uppfærsla vistunar %r brást og verður reynd næst: %r", uid, exc)
            continue
        data = out if isinstance(out, dict) else trial
        done.append(uid)
    data[UPGRADES_KEY] = done
    return data, errors


def _number(value, default):
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return default
    if value != value:                  # NaN
        return default
    return value


def _unit(value, default):
    return float(min(UNIT_MAX, max(UNIT_MIN, _number(value, default))))


def _count(value):
    """Heiltala ≥ 0 (ógilt gildi → 0)."""
    try:
        return max(0, int(_number(value, 0)))
    except (OverflowError, ValueError):
        return 0


def _json_kind(value):
    """JSON-tegund gildis: dict, list, str, bool eða tala (None: ekkert)."""
    if isinstance(value, bool):
        return "bool"
    if isinstance(value, (int, float)):
        return "number"
    for kind in (str, list, dict):
        if isinstance(value, kind):
            return kind.__name__
    return None if value is None else type(value).__name__


def _clamp_registered(data, reg):
    """Skráð gildi með aðra JSON-tegund en sjálfgildið fær sjálfgildið (sjálfgildi None
    leyfir allt); svo reg.save_clamps[slóð](gildi) ef til (kast → sjálfgildi)."""
    clamps = getattr(reg, "save_clamps", {})
    for path, default in getattr(reg, "save_defaults", ()):
        parent = data
        for part in path[:-1]:
            parent = parent.get(part) if isinstance(parent, dict) else None
        key = path[-1]
        if not isinstance(parent, dict) or key not in parent:
            continue
        kind = _json_kind(default)
        if kind is not None and _json_kind(parent[key]) != kind:
            parent[key] = copy.deepcopy(default)
        fn = clamps.get(path)
        if fn is None:
            continue
        try:
            parent[key] = fn(parent[key])
        except Exception as exc:            # klemmun pakka má aldrei stöðva hleðslu
            log.warning("Klemmun vistunarlykils %r brást: %r", path, exc)
            parent[key] = copy.deepcopy(default)


def clamp(data):
    """Gildi utan marka klemmd (kafli 25, „Reglur“), og skráð gildi efnispakka (V08).
    Breytir data og skilar því."""
    defaults = _DEFAULT_SAVE
    settings = data.get("settings")
    if isinstance(settings, dict):
        for key in VOLUME_KEYS:
            if key in settings:
                settings[key] = _unit(settings[key], defaults["settings"][key])
        for key in TOGGLE_KEYS:
            if key in settings:
                settings[key] = bool(settings[key])

    meta = data.get("meta")
    if isinstance(meta, dict):
        meta["silver"] = _count(meta.get("silver", 0))
        garments = meta.get("garments")
        if isinstance(garments, dict):
            for gid, cfg in GARMENTS.items():
                if gid in garments:
                    garments[gid] = min(len(cfg["costs"]), _count(garments[gid]))
        unlocked = meta.get("weapons_unlocked")
        if not isinstance(unlocked, list):
            unlocked = []
        clean = [DEFAULT_WEAPON]
        for wid in unlocked:
            if isinstance(wid, str) and wid in WEAPONS and wid not in clean:
                clean.append(wid)
        meta["weapons_unlocked"] = clean
        if meta.get("selected_weapon") not in clean:
            meta["selected_weapon"] = DEFAULT_WEAPON
        bosses = meta.get("bosses_defeated")
        if isinstance(bosses, dict):
            for bid in list(bosses):
                bosses[bid] = _count(bosses[bid])
        for key in ("intros_seen", "hints_seen"):
            if not isinstance(meta.get(key), list):
                meta[key] = []

    history = data.get("run_history")
    if not isinstance(history, list):
        data["run_history"] = []
    elif len(history) > RUN_HISTORY_MAX:
        data["run_history"] = history[:RUN_HISTORY_MAX]     # nýjasta fremst

    # ── V08: vistunarlyklar efnispakka og listi uppfærslna ──
    reg = _registry()
    _clamp_registered(data, reg)
    if UPGRADES_KEY in data:
        data[UPGRADES_KEY] = _clean_upgrades(data[UPGRADES_KEY], reg)
    return data


def _read_json(path):
    """(gögn, ástæða, villa): ástæða None ef dict var lesið, annars _MISSING,
    _UNREADABLE (t.d. engin leshemild) eða _CORRUPT (ógilt JSON, ekki UTF-8, ekki dict)."""
    try:
        with open(path, "r", encoding="utf-8") as fh:
            data = json.load(fh)
    except FileNotFoundError as exc:
        return None, _MISSING, exc
    except (ValueError, RecursionError) as exc:     # ógilt JSON eða ekki UTF-8
        return None, _CORRUPT, exc
    except OSError as exc:
        return None, _UNREADABLE, exc
    if not isinstance(data, dict):
        return None, _CORRUPT, TypeError(f"vistunin er {type(data).__name__}, ekki dict")
    return data, None, None


def _copy_file(src, dst):
    """Afrit src → dst (shutil.copy2 í bráðabirgðaskrá og svo os.replace, svo hálft
    afrit verður aldrei til). src er aðeins lesin. Skilar True ef tókst; OSError er
    skráð í log og gleypt."""
    tmp = dst + COPY_TMP_SUFFIX
    try:
        shutil.copy2(src, tmp)
        os.replace(tmp, dst)
    except OSError as exc:
        log.warning("Afrit vistunar mistókst (%s -> %s): %s", src, dst, exc)
        try:
            if os.path.isfile(tmp):
                os.remove(tmp)
        except OSError:
            pass
        return False
    return True


class SaveManager:
    """`load() -> dict`, `save(data)` (kafli 20, „Helstu viðmót“).

    path=None: aðeins í minni; ekkert er lesið né skrifað á disk.
    """

    def __init__(self, path=SAVE_PATH):
        self.path = None if path is None else os.fspath(path)
        self.last_error = None
        self.created_new = False        # ── V09 ── síðasta load() fann enga vistun
        self.notices = []               # V08: [(lykill, dict)] sem load() fyllir
        # Ákvörðun B: save.json er til en ólæsileg (OSError) → save() skrifar ekkert
        self.read_only = False
        self._bak_done = False          # V08: save.bak.json skrifað (eða sleppt) í keyrslunni
        self._version_bak = None        # V08: (n, upprunaslóð) eftir uppfærslu úr útgáfu n

    def _sibling(self, name):
        return os.path.join(os.path.dirname(self.path), name)

    @property
    def tmp_path(self):
        return None if self.path is None else self._sibling(TMP_NAME)

    @property
    def corrupt_path(self):
        return None if self.path is None else self._sibling(CORRUPT_NAME)

    @property
    def bak_path(self):
        return None if self.path is None else self._sibling(BAK_NAME)

    def version_bak_path(self, version):
        return None if self.path is None else self._sibling(
            VERSION_BAK_NAME.format(n=version))

    def newer_path(self, version):
        return None if self.path is None else self._sibling(NEWER_NAME.format(n=version))

    # ── Hleðsla ───────────────────────────────────
    def load(self):
        self.created_new = False        # ── V09 ──
        self.notices = []
        self.read_only = False
        if self.path is None:
            return default_save()
        # Utan try: villa í skráningu efnispakka er forritunarvilla, ekki skemmd vistun.
        default_save()
        data, problem, exc = _read_json(self.path)
        if problem == _MISSING:
            data = default_save()
            self.save(data)
            self.created_new = True     # ── V09 ── hvorki notendamappa né eldri save/
            return data
        if problem == _UNREADABLE:      # t.d. engin leshemild: sjálfgildi, ekkert skrifað
            # Ákvörðun B: skráin er til en verður ekki lesin (læst, aðgangur bannaður):
            # sjálfgildi í minni og ALDREI skrifað yfir hana í þessari keyrslu.
            self.last_error = exc
            self.read_only = True
            log.warning("Vistun ólæsileg (%s): %r; ekki skrifað yfir hana", self.path, exc)
            self.notices.append((NOTICE_UNREADABLE,
                                 {"folder": os.path.dirname(os.path.abspath(self.path))}))
            return default_save()
        if problem is None:
            try:
                return self._prepare(data, self.path)
            except (TypeError, ValueError, AttributeError) as err:
                exc = err
        self.last_error = exc
        return self._recover_corrupt()

    def _prepare(self, data, source):
        """migrate, deep_merge, uppfærslur og clamp (kastar TypeError, ValueError eða
        AttributeError ef gögnin eru ónothæf). source er skráin sem data kom úr: hún er
        afrituð í save.v<n>.bak.json á undan fyrstu skrifum ef hún var uppfærð úr
        útgáfu n, og í save.v<n>.newer.json strax ef hún er úr nýrri útgáfu."""
        version = _version_of(data)
        if version < SAVE_VERSION:
            data = migrate(data)
        data = deep_merge(default_save(), data)
        data, errors = apply_upgrades(data)
        if errors:
            self.last_error = errors[-1][1]
        data = clamp(data)
        if version < SAVE_VERSION:
            self._version_bak = (version, source)
        elif version > SAVE_VERSION:
            self._keep_newer(version, source)
        return data

    def _keep_newer(self, version, source):
        """Vistun úr nýrri útgáfu: afrit í save.v<n>.newer.json ef það er ekki til."""
        target = self.newer_path(version)
        if not os.path.exists(target):
            _copy_file(source, target)
        if os.path.isfile(target):
            self.notices.append((NOTICE_NEWER, {"name": os.path.basename(target)}))

    def _recover_corrupt(self):
        """Skemmda skráin endurnefnd í save.corrupt.json; svo er save.bak.json reynd
        sömu leið (migrate, merge, uppfærslur, clamp) og skrifuð sem save.json;
        sjálfgildi aðeins ef afritið er líka ónothæft."""
        try:
            os.replace(self.path, self.corrupt_path)
        except OSError as exc:
            self.last_error = exc
        # Skemmd skrá sem er enn á diski (endurnefning brást) fer aldrei yfir afritið.
        self._bak_done = True
        data, problem, exc = _read_json(self.bak_path)
        if problem is None:
            try:
                data = self._prepare(data, self.bak_path)
            except (TypeError, ValueError, AttributeError) as err:
                self.last_error = err
                data = None
        if data is not None:
            self.notices.append((NOTICE_FROM_BACKUP, {}))
        else:
            self._version_bak = None
            data = default_save()
            self.notices.append((NOTICE_CORRUPT, {}))
        self.save(data)
        return data

    # ── Skrif ─────────────────────────────────────
    def _backups_before_write(self):
        """V08: save.bak.json (fyrsta vistun þessa SaveManager) og save.v<n>.bak.json
        (eftir uppfærslu; aldrei yfirskrifað). Afrit sem mistekst stöðvar ekki vistun."""
        if not self._bak_done and os.path.isfile(self.path):
            _copy_file(self.path, self.bak_path)
        if self._version_bak is not None:
            version, source = self._version_bak
            target = self.version_bak_path(version)
            if not os.path.exists(target) and os.path.isfile(source):
                _copy_file(source, target)

    def save(self, data):
        """Skrifar í save.tmp (flush og fsync) og os.replace() yfir save.json. Skilar True
        ef tókst; OSError er gleypt (last_error) og leikurinn heldur áfram. Ákvörðun B:
        read_only (ólæsileg save.json) → ekkert skrifað og False."""
        if self.path is None:
            return True
        if self.read_only:
            return False
        tmp = self.tmp_path
        try:
            folder = os.path.dirname(self.path)
            if folder:
                os.makedirs(folder, exist_ok=True)
            self._backups_before_write()
            with open(tmp, "w", encoding="utf-8") as fh:
                json.dump(data, fh, ensure_ascii=False, indent=JSON_INDENT)
                fh.flush()
                os.fsync(fh.fileno())
            os.replace(tmp, self.path)
        except (OSError, TypeError, ValueError) as exc:
            self.last_error = exc
            try:
                if os.path.isfile(tmp):
                    os.remove(tmp)
            except OSError:
                pass
            return False
        self._bak_done = True
        self._version_bak = None
        self.last_error = None
        return True
