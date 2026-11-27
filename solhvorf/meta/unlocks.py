"""Opnanir (v3 · V21): afrek opna efni (PLAN-V3.md, V21; ákvarðanir S4 og S5).

Hreinar töflur og föll; flytur ekki inn pygame.

- `BASE_UNLOCKS`: (tegund, id) → afrek, fyrir efni úr v2.2 sem er læst í NÝRRI vistun.
  Efni v3 bætist við úr efnisskránni (`unlock=` í `reg.*` og `reg.unlock`). Efni sem er í
  hvorugri töflu er alltaf opið (t.d. Kaupaloki og Veiðistafur).
- `UnlockGate`: `is_open(kind, id)`, `allowed(kind, ids)` (heldur röð), `fresh(kind)`
  (hlutir sem voru tilkynntir í lok síðasta runs: þeir ganga fyrir í þessu). `OPEN` er
  gátt sem opnar allt og hefur ekkert nýopnað. `gate_of(obj)` skilar gátt leiksins
  (`game.unlocks.gate` þegar `game.gating is True`) eða `OPEN`.
- `UnlockManager(events, save_data, achievements, gating, toast=None)` (`game.unlocks`):
  í `run_ended` (á eftir StatsTracker og AchievementManager) tæmist `unlocks_next`, hlutir
  opinna afreka fara aftast í `unlocks_new` (í röð afrekatöflunnar), og hlutir fyrstu
  TVEGGJA afreka í `unlocks_new` fara í `unlocks` og `unlocks_next`; `last_announced` er
  listi (mest 2) af {aid, items: [(kind, id, nafn)]} og toast fyrir hvort. Með
  `gating=False` gerist ekkert af þessu (engir hlustendur) og `last_announced == []`.
- Eldri vistun, einu sinni (`v21_open_v22`, V08): vistun með `stats.runs_started ≥ 1`
  fær alla lykla `BASE_UNLOCKS` í `meta.unlocks` án tilkynningar, og afrek með `check`
  sem þegar er uppfyllt fá `unlocked`, `date` og `progress` beint, hljóðlaust. Ný vistun
  fær ekkert.

Vistunarlyklarnir `meta.unlocks`, `meta.unlocks_new` og `meta.unlocks_next` (listar af
„kind:id“) eru skráðir í `content/packs/v21_opnanir.py`.
"""

from datetime import datetime

from .. import content
content.ensure_loaded()         # afrek og opnanir efnispakka eru skráð

from .. import strings
from .save import _ACHIEVEMENT_IDS

UPGRADE_ID = "v21_open_v22"
TOAST_KIND = "unlock"
ANNOUNCED_EVENT = "unlocks_announced"   # entries=[{aid, items}]; toast fyrir hvert
UNLOCK_SOUND = "ui_select"              # opnun spilar hljóð sem er til (PLAN-V3, V21)
ANNOUNCE_PER_RUN = 2            # mest tvær opnanir tilkynntar í lok runs
KEY_SEP = ":"
LIST_KEYS = ("unlocks", "unlocks_new", "unlocks_next")
ISO_TIMESPEC = "seconds"
REPORT_FALLBACK = "{open} · {waiting}"     # ef pakkinn er ekki hlaðinn (texti í pakkanum)

# Tegundir sem gáttin þekkir (hlið í skrám V21; síðari pakkar beita gáttinni sjálfir á
# elite, boss, variant, kvod, system, look og decor).
GATE_KINDS = ("enemy", "rune", "stave", "event", "encounter", "mood", "haunt", "weapon",
              "elite", "boss", "variant", "kvod", "system", "look", "decor")

# ── Efni v2.2 sem er læst í nýrri vistun (G2.16; orðrétt úr pakkalýsingunni) ──
BASE_UNLOCKS = {
    ("enemy", "thorgeirsboli"): "daybreak",
    ("encounter", "oskasteinn"): "new_clothes",
    ("stave", "rosahringur"): "untouched",
    ("rune", "aegishjalmur"): "in_the_dark",
    ("stave", "thjofastafur"): "thief_caught",
    ("rune", "madur"): "perseverance",
    ("enemy", "utburdur"): "first_night",
    ("stave", "ginfaxi"): "draugar10",
    ("event", "draugaljos"): "flares10",
    ("mood", "hrun"): "weather",
    ("mood", "skafrenningur"): "weather",
    ("mood", "glodagos"): "weather",
    ("event", "haugaeldur"): "treasure",
    ("haunt", "haugbui"): "treasure",
    ("rune", "hagall"): "dodge25",
    ("encounter", "fylgja"): "fylgja5",
    ("rune", "naud"): "near_death",
    ("stave", "draumstafur"): "rooms40",
    ("rune", "yr"): "sling",
    ("rune", "vegvisir"): "floor3",
}


def _registry():
    return content.REGISTRY


def key_of(kind, ident):
    return f"{kind}{KEY_SEP}{ident}"


def split_key(key):
    kind, _, ident = str(key).partition(KEY_SEP)
    return kind, ident


_TABLE_CACHE = [None, None, None]     # [reg, fjöldi opnana í reg, tafla]


def unlock_table(reg=None):
    """(tegund, id) → afrek: BASE_UNLOCKS og svo opnanir efnisskrárinnar (aðeins tegundir
    gáttarinnar), í skráningarröð. Ekki breyta skilagildinu (cache: skráningar bætast
    aðeins við, svo fjöldinn segir til um breytingu)."""
    reg = _registry() if reg is None else reg
    unlocks = getattr(reg, "unlocks", {})
    cache = _TABLE_CACHE
    if cache[0] is reg and cache[1] == len(unlocks) and cache[2] is not None:
        return cache[2]
    table = dict(BASE_UNLOCKS)
    for (kind, ident), aid in unlocks.items():
        if aid and kind in GATE_KINDS and (kind, ident) not in table:
            table[(kind, ident)] = aid
    cache[0], cache[1], cache[2] = reg, len(unlocks), table
    return table


_IDS_CACHE = [None, None, None]       # [reg, fjöldi afreka í reg, tuple]


def achievement_ids(reg=None):
    """Afrekin í röð afrekatöflunnar (16 úr kafla 18 og svo skráð afrek); tuple."""
    reg = _registry() if reg is None else reg
    registered = getattr(reg, "achievements", {})
    cache = _IDS_CACHE
    if cache[0] is reg and cache[1] == len(registered) and cache[2] is not None:
        return cache[2]
    ids = list(_ACHIEVEMENT_IDS)
    for aid in registered:
        if aid not in ids:
            ids.append(aid)
    cache[0], cache[1], cache[2] = reg, len(registered), tuple(ids)
    return cache[2]


def items_of(aid, reg=None):
    """[(tegund, id)] sem afrekið opnar, í röð töflunnar."""
    return [item for item, owner in unlock_table(reg).items() if owner == aid]


def aid_of(kind, ident, reg=None):
    return unlock_table(reg).get((kind, ident))


def item_name(kind, ident, reg=None):
    """Nafnið sem leikmaðurinn sér (strings-töflur leiksins eða nafnið úr reg.unlock)."""
    reg = _registry() if reg is None else reg
    name = getattr(reg, "unlock_names", {}).get((kind, ident))
    if name:
        return name
    s = strings
    try:
        if kind in ("enemy", "boss", "haunt", "elite"):
            return s.ENEMY_NAMES[ident]
        if kind == "rune":
            return s.RUNES[ident]["name"]
        if kind == "stave":
            return s.STAVE_TEXT[ident]["name"]
        if kind == "event":
            return s.EVENT_TEXT[ident]["title"]
        if kind == "encounter":
            return s.EVENT_TEXT_P21[ident]["title"]
        if kind == "mood":
            return s.MOOD_TEXT["name"][ident]
        if kind == "weapon":
            return s.WEAPON_NAMES[ident]
    except (KeyError, TypeError, AttributeError):
        pass
    return ident


def join_names(names):
    return ", ".join(n for n in names if n)


def unlock_of(aid, reg=None):
    """Nöfn hlutanna sem afrekið opnar („“ ef engir); spjald V20 „NÆST“ kallar á þetta."""
    return join_names(item_name(k, i, reg) for k, i in items_of(aid, reg))


def _list(meta, key):
    value = meta.get(key) if isinstance(meta, dict) else None
    return value if isinstance(value, list) else []


def _ensure_lists(meta):
    for key in LIST_KEYS:
        value = meta.get(key)
        if not isinstance(value, list):
            meta[key] = []
        else:
            meta[key] = [v for v in value if isinstance(v, str)]


# ══ Gáttin ═════════════════════════════════════════
class UnlockGate:
    """Hvað er opið (les vistunina lifandi). source: hlutur með `meta` (dict vistunar)
    eða None (allt opið)."""

    def __init__(self, source=None):
        self.source = source

    @property
    def open_all(self):
        return self.source is None

    def _meta(self):
        meta = getattr(self.source, "meta", None)
        return meta if isinstance(meta, dict) else {}

    def is_open(self, kind, ident):
        if self.source is None:
            return True
        aid = aid_of(kind, ident)
        if aid is None or aid not in achievement_ids():
            return True                 # ekki læst (eða afrekið er ekki til: aldrei læst)
        return key_of(kind, ident) in _list(self._meta(), "unlocks")

    def allowed(self, kind, ids):
        """Opnu auðkennin úr ids, í sömu röð."""
        ids = list(ids)
        if self.source is None:
            return ids
        return [i for i in ids if self.is_open(kind, i)]

    def fresh(self, kind):
        """Hlutir af tegundinni sem voru tilkynntir í lok síðasta runs (unlocks_next)."""
        if self.source is None:
            return ()
        out = []
        for key in _list(self._meta(), "unlocks_next"):
            k, ident = split_key(key)
            if k == kind and ident not in out:
                out.append(ident)
        return tuple(out)


OPEN = UnlockGate(None)


def _game_of(obj):
    """Leikurinn sem obj tilheyrir (obj sjálfur, obj.game, obj.run.game eða
    obj.world.game), eða None."""
    if obj is None:
        return None
    if hasattr(obj, "gating") and hasattr(obj, "unlocks"):
        return obj
    for attr in ("game", "run", "world"):
        sub = getattr(obj, attr, None)
        if sub is None:
            continue
        if attr == "game":
            return sub
        game = getattr(sub, "game", None)
        if game is not None:
            return game
    return None


def gate_of(obj):
    """Gátt leiksins sem obj tilheyrir ef hlið eru á (game.gating is True og
    game.unlocks er til), annars OPEN (hlutur án game, próf sem smíða RuneManager()
    beint, --smoke án --fresh)."""
    game = _game_of(obj)
    if game is None or getattr(game, "gating", None) is not True:
        return OPEN
    unlocks = getattr(game, "unlocks", None)
    gate = getattr(unlocks, "gate", None)
    return gate if isinstance(gate, UnlockGate) else OPEN


# ══ Stjórinn ══════════════════════════════════════
class UnlockManager:
    """game.unlocks: tilkynnir mest tvær opnanir í lok hvers runs (öll úrslit)."""

    def __init__(self, events, save_data, achievements=None, gating=False, toast=None):
        self.events = events
        self.data = save_data
        self.achievements = achievements
        self.gating = bool(gating)
        self.toast = toast
        self.last_announced = []
        meta = save_data.get("meta")
        if not isinstance(meta, dict):
            meta = save_data["meta"] = {}
        _ensure_lists(meta)
        self.gate = UnlockGate(self) if self.gating else OPEN
        if events is not None and self.gating:
            events.subscribe("run_ended", self._on_run_ended, owner=self)
            events.subscribe("achievement_unlocked", self._on_achievement_unlocked,
                             owner=self)
            events.subscribe(ANNOUNCED_EVENT, self._on_announced, owner=self)

    # ── Fyrirspurnir ──────────────────────────────
    @property
    def meta(self):
        meta = self.data.get("meta")
        return meta if isinstance(meta, dict) else {}

    def _unlocked(self, aid):
        am = self.achievements
        if am is not None and hasattr(am, "unlocked"):
            try:
                return bool(am.unlocked(aid))
            except KeyError:
                return False
        entry = self.data.get("achievements", {}).get(aid)
        return isinstance(entry, dict) and bool(entry.get("unlocked"))

    def status(self, aid):
        """Staða afreksins á afrekaskjánum: None (opnar ekkert), "opens" (læst),
        "waiting" (opið, ekki tilkynnt) eða "opened" (tilkynnt). Hlið af: opið afrek
        hefur alltaf "opened"."""
        items = items_of(aid)
        if not items:
            return None
        if not self._unlocked(aid):
            return "opens"
        if not self.gating:
            return "opened"
        have = set(_list(self.meta, "unlocks"))
        return "opened" if all(key_of(k, i) in have for k, i in items) else "waiting"

    def counts(self):
        """(opnir hlutir, hlutir sem bíða)."""
        meta = self.meta
        return len(_list(meta, "unlocks")), len(_list(meta, "unlocks_new"))

    def report_line(self):
        n_open, n_wait = self.counts()
        fmt = getattr(strings, "SMOKE_REPORT", {}).get("unlocks", REPORT_FALLBACK)
        return fmt.format(open=n_open, waiting=n_wait)

    # ── Hlustendur ────────────────────────────────
    def collect(self):
        """Hlutir opinna afreka sem eru hvorki í unlocks né unlocks_new fara aftast í
        unlocks_new (í röð afrekatöflunnar). Skilar lyklunum sem bættust við."""
        meta = self.meta
        _ensure_lists(meta)
        have = set(meta["unlocks"]) | set(meta["unlocks_new"])
        added = []
        for aid in achievement_ids():
            if not self._unlocked(aid):
                continue
            for kind, ident in items_of(aid):
                key = key_of(kind, ident)
                if key not in have:
                    have.add(key)
                    meta["unlocks_new"].append(key)
                    added.append(key)
        return added

    def _on_achievement_unlocked(self, **_):
        if self.gating:
            self.collect()

    def _on_run_ended(self, **_):
        if not self.gating:
            return
        meta = self.meta
        _ensure_lists(meta)
        meta["unlocks_next"] = []                       # (1)
        self.collect()                                  # (2)
        table = unlock_table()
        groups = []                                     # [(aid, [lyklar])]
        for key in meta["unlocks_new"]:
            aid = table.get(split_key(key))
            for group in groups:
                if group[0] == aid:
                    group[1].append(key)
                    break
            else:
                groups.append((aid, [key]))
        announced = []
        done = set()
        for aid, keys in groups[:ANNOUNCE_PER_RUN]:     # (3)
            items = []
            for key in keys:
                if key not in meta["unlocks"]:
                    meta["unlocks"].append(key)
                if key not in meta["unlocks_next"]:
                    meta["unlocks_next"].append(key)
                done.add(key)
                kind, ident = split_key(key)
                items.append((kind, ident, item_name(kind, ident)))
            announced.append({"aid": aid, "items": items})
        meta["unlocks_new"] = [k for k in meta["unlocks_new"] if k not in done]
        self.last_announced = announced
        if not announced:
            return
        # Toast á eftir toasts afrekanna sem opnuðust í sama run_ended (þeirra
        # achievement_unlocked eru þegar í biðröðinni): atburður í biðröð.
        if self.events is not None:
            self.events.emit(ANNOUNCED_EVENT, entries=list(announced))
        else:
            self._on_announced(entries=announced)

    def _on_announced(self, entries=(), **_):
        for entry in entries:
            self._toast(entry)

    def _toast(self, entry):
        if self.toast is None:
            return
        names = join_names(name for _k, _i, name in entry["items"])
        title = getattr(strings, "TOAST", {}).get("unlock_title", "")
        self.toast((TOAST_KIND, title, names))


def push_toast(game, entry):
    """Toast aftast í biðröð leiksins (game.toasts; sama regla og Game.notify) og
    hljóðið ui_select (sem er til; engin ný hljóð-id)."""
    toasts = getattr(game, "toasts", None)
    if toasts is None:
        return
    if not toasts:
        game.toast_ms = 0.0
    toasts.append(entry)
    audio = getattr(game, "audio", None)
    if audio is not None and hasattr(audio, "play"):
        audio.play(UNLOCK_SOUND)


def install(game, gating=True):
    """Setur game.gating og game.unlocks (eins og Game.__init__ eftir samsetningu) á leik
    sem er þegar til: senur og próf sem keyra leikinn eins og nýr leikmaður sér hann.
    Kveikir á mati check-afreka (AchievementManager.content_checks). Eldri UnlockManager
    leiksins er aftengdur. Skilar nýja stjóranum."""
    events = getattr(game, "events", None)
    old = getattr(game, "unlocks", None)
    if old is not None and events is not None:
        events.unsubscribe_owner(old)
    game.gating = bool(gating)
    am = getattr(game, "achievements", None)
    if am is not None and hasattr(am, "content_checks"):
        am.content_checks = True
    game.unlocks = UnlockManager(events, game.save_data, am, game.gating,
                                 toast=lambda entry: push_toast(game, entry))
    return game.unlocks


# ══ Eldri vistun (V08: reg.save_upgrade) ═══════════
def _iso_now():
    return datetime.now().replace(microsecond=0).isoformat(timespec=ISO_TIMESPEC)


def _check_value(check, data):
    try:
        value = check(data)
    except Exception:                   # gallað check má aldrei skemma vistunina
        return 0
    if isinstance(value, bool):
        return int(value)
    try:
        return max(0, int(value))
    except (TypeError, ValueError, OverflowError):
        return 0


def upgrade_open_v22(data, reg=None, now=None):
    """Eldri vistun (stats.runs_started ≥ 1): allir lyklar BASE_UNLOCKS í meta.unlocks
    (án tilkynningar) og afrek með check sem er þegar uppfyllt opin beint í vistuninni
    (unlocked, date, progress), hljóðlaust. Ný vistun: ekkert. Breytir data og skilar því."""
    reg = _registry() if reg is None else reg
    stats = data.get("stats")
    runs = stats.get("runs_started") if isinstance(stats, dict) else 0
    if isinstance(runs, bool) or not isinstance(runs, (int, float)) or runs < 1:
        return data
    meta = data.get("meta")
    if not isinstance(meta, dict):
        meta = data["meta"] = {}
    _ensure_lists(meta)
    for kind, ident in BASE_UNLOCKS:
        key = key_of(kind, ident)
        if key not in meta["unlocks"]:
            meta["unlocks"].append(key)
    store = data.get("achievements")
    if not isinstance(store, dict):
        store = data["achievements"] = {}
    stamp = (now or _iso_now)()
    targets = getattr(reg, "achievement_targets", {})
    for aid, check in getattr(reg, "achievements", {}).items():
        if check is None:
            continue
        entry = store.get(aid)
        if not isinstance(entry, dict):
            entry = store[aid] = {"unlocked": False, "date": None, "progress": 0}
        if entry.get("unlocked"):
            continue
        target = targets.get(aid)
        value = _check_value(check, data)
        if value >= (target if target is not None else 1):
            entry["unlocked"] = True
            entry["date"] = stamp
            entry["progress"] = target if target is not None else 0
    return data


def register_upgrade(reg=None):
    """Skráir uppfærsluna `v21_open_v22` einu sinni (kallað við innflutning)."""
    reg = _registry() if reg is None else reg
    if any(uid == UPGRADE_ID for uid, _fn in getattr(reg, "save_upgrades", ())):
        return False
    reg.save_upgrade(UPGRADE_ID, upgrade_open_v22)
    return True


register_upgrade()
