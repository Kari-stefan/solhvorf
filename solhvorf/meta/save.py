"""SaveManager: les og skrifar save/save.json á öruggan hátt (kafli 25).

Hleðsla (mynd 33): skrá ekki til → sjálfgildi (skrifuð strax); ógilt JSON →
save.corrupt.json og sjálfgildi; gilt → migrate, deep merge við sjálfgildi og
klemmun. Skrif fara í save.tmp og svo os.replace() yfir save.json. Skemmd skrá
eða skrif sem bregðast stöðva aldrei leikinn.
"""

import copy
import json
import os

from ..config import GARMENTS, RUN_HISTORY_MAX, SAVE_PATH, SAVE_VERSION, WEAPONS

TMP_NAME = "save.tmp"
CORRUPT_NAME = "save.corrupt.json"
DEFAULT_WEAPON = "atgeir"
JSON_INDENT = 2

VOLUME_KEYS = ("master_volume", "sfx_volume", "music_volume", "screen_shake")
TOGGLE_KEYS = ("muted", "fullscreen", "vsync", "damage_numbers", "show_fps")
UNIT_MIN, UNIT_MAX = 0.0, 1.0

_ACHIEVEMENT_IDS = (
    "first_light", "daybreak", "new_clothes", "solstice", "untouched",
    "in_the_dark", "last_drop", "thief_caught", "stone_garden", "collector",
    "master", "before_dawn", "rune_master", "knitting", "dancer", "perseverance",
)

# Kafli 25: skráin eins og hún lítur út við fyrstu keyrslu (jafnframt sjálfgildið).
_DEFAULT_SAVE = {
    "version": 1,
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
    "achievements": {
        aid: {"unlocked": False, "date": None, "progress": 0} for aid in _ACHIEVEMENT_IDS
    },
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


def default_save():
    """Nýtt (djúpt) afrit af sjálfgildi vistunarinnar (kafli 25)."""
    return copy.deepcopy(_DEFAULT_SAVE)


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


# Eitt fall per útgáfuskref: útgáfa → fall sem uppfærir í næstu útgáfu.
MIGRATIONS = {0: migrate_0_to_1}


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


def clamp(data):
    """Gildi utan marka klemmd (kafli 25, „Reglur“). Breytir data og skilar því."""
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
    return data


class SaveManager:
    """`load() -> dict`, `save(data)` (kafli 20, „Helstu viðmót“).

    path=None: aðeins í minni; ekkert er lesið né skrifað á disk.
    """

    def __init__(self, path=SAVE_PATH):
        self.path = None if path is None else os.fspath(path)
        self.last_error = None

    def _sibling(self, name):
        return os.path.join(os.path.dirname(self.path), name)

    @property
    def tmp_path(self):
        return None if self.path is None else self._sibling(TMP_NAME)

    @property
    def corrupt_path(self):
        return None if self.path is None else self._sibling(CORRUPT_NAME)

    def load(self):
        if self.path is None:
            return default_save()
        try:
            with open(self.path, "r", encoding="utf-8") as fh:
                data = json.load(fh)
        except FileNotFoundError:
            data = default_save()
            self.save(data)
            return data
        except ValueError as exc:       # ógilt JSON eða ekki UTF-8
            self.last_error = exc
            return self._recover_corrupt()
        except OSError as exc:          # t.d. engin leshemild: sjálfgildi, ekkert skrifað
            self.last_error = exc
            return default_save()
        if not isinstance(data, dict):
            return self._recover_corrupt()
        try:
            if _version_of(data) < SAVE_VERSION:
                data = migrate(data)
            data = deep_merge(default_save(), data)
            return clamp(data)
        except (TypeError, ValueError, AttributeError) as exc:
            self.last_error = exc
            return self._recover_corrupt()

    def _recover_corrupt(self):
        """Skemmda skráin endurnefnd í save.corrupt.json; sjálfgildi skrifuð."""
        try:
            os.replace(self.path, self.corrupt_path)
        except OSError as exc:
            self.last_error = exc
        data = default_save()
        self.save(data)
        return data

    def save(self, data):
        """Skrifar í save.tmp og os.replace() yfir save.json. Skilar True ef tókst;
        OSError er gleypt (last_error) og leikurinn heldur áfram."""
        if self.path is None:
            return True
        tmp = self.tmp_path
        try:
            folder = os.path.dirname(self.path)
            if folder:
                os.makedirs(folder, exist_ok=True)
            with open(tmp, "w", encoding="utf-8") as fh:
                json.dump(data, fh, ensure_ascii=False, indent=JSON_INDENT)
            os.replace(tmp, self.path)
        except (OSError, TypeError, ValueError) as exc:
            self.last_error = exc
            try:
                if os.path.isfile(tmp):
                    os.remove(tmp)
            except OSError:
                pass
            return False
        self.last_error = None
        return True
