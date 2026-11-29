"""Skammdegi (v3 · V26; PLAN-V3.md, V26): hrein föll erfiðleikastiganna þrettán.

Hvert stig bætir EINNI reglu ofan á þær fyrri og hver regla er einkenni eins jólasveins.
Gögnin eru í `config.SKAMMDEGI` (efnispakkinn `content/packs/v26_skammdegi.py` skráir
þau): `{"max_level", "silver_per_level", "levels": {n: regla}}`. Regla hefur eitt af:

- `"stat"`: grunngildi tölu sem `RunState.base_stat` les FYRST (á undan flíkum, rúnum og
  viðbótum, svo rúnir og stafir leggjast ofan á), með aðgerðunum `set`, `mul`, `add`,
  `div` (heiltöludeiling) og `min` (minnst), í þessari röð;
- `"hook"`: krókar V21 í `WaveDirector.start` (`fight_budget`, `fight_pool`,
  `next_wave_alive`), sem viðbótin `addons/skammdegi.py` svarar (`hook`);
- `"haunt"`: Gluggagægir á öllum hæðum (`glugg_all_floors`);
- `"boss_extra"`: Kertasníkir í Boss-bardögum (`boss_extra`).

Stig n gildir um öll stig ≥ n. `silver_mult` fær + `silver_per_level` × stig. Á stigi 0,
og fyrir alla aðra lykla, skilar `value` grunngildinu óbreyttu.

Vistunin: `meta.skammdegi = {"open", "selected", "best"}` (`best`: vopn → hæsta stig sem
hefur verið sigrað). `level(save)` er stig runs sem byrjar núna: `selected` (klemmt við
`open`), 0 ef kerfið er læst (`open` 0) eða lykillinn vantar. Framvinda (sigur opnar
næsta stig, `best`, merki run-sögunnar) er í hlustendum efnispakkans.

Flytur hvorki inn pygame né states/; `config.SKAMMDEGI` er lesið letilega.
"""

from .. import config

SAVE_KEY = "skammdegi"              # meta.skammdegi
SILVER_KEY = "silver_mult"
HOOK_KEYS = ("fight_budget", "fight_pool", "next_wave_alive")
OPS = ("set", "mul", "add", "div", "min")

_RULES_CACHE = {}                   # (id(levels), stig) -> {lykill: (regla, …)}


# ── Gögnin ────────────────────────────────────────
def table():
    """config.SKAMMDEGI (hleður efnisskrána ef pakkinn er ekki kominn)."""
    data = getattr(config, "SKAMMDEGI", None)
    if data is None:
        from .. import content
        content.ensure_loaded()
        data = config.SKAMMDEGI
    return data


def max_level():
    return int(table()["max_level"])


def levels():
    return table()["levels"]


def rule(n):
    """Regla stigs n (dict) eða None."""
    return levels().get(int(n))


def _clamp_level(level):
    try:
        level = int(level)
    except (TypeError, ValueError, OverflowError):
        return 0
    return max(0, min(level, max_level()))


def active_rules(level):
    """Reglur stiganna 1..level í röð: [(n, regla)]."""
    level = _clamp_level(level)
    table_ = levels()
    return [(n, table_[n]) for n in sorted(table_) if 1 <= n <= level]


def _stat_rules(level):
    data = levels()
    key = (id(data), level)
    cached = _RULES_CACHE.get(key)
    if cached is None:
        out = {}
        for _n, r in active_rules(level):
            stat = r.get("stat")
            if stat is not None:
                out.setdefault(stat, []).append(r)
        cached = {k: tuple(v) for k, v in out.items()}
        if len(_RULES_CACHE) > 64:
            _RULES_CACHE.clear()
        _RULES_CACHE[key] = cached
    return cached


def apply_op(r, value):
    """Aðgerðir reglunnar á gildið, í röðinni set, mul, add, div, min."""
    if "set" in r:
        value = r["set"]
    if "mul" in r:
        value = value * r["mul"]
    if "add" in r:
        value = value + r["add"]
    if "div" in r:
        value = value // r["div"]
    if "min" in r:
        value = max(r["min"], value)
    return value


# ── Grunngildi (RunState.base_stat) ───────────────
def value(level, key, base):
    """Grunngildi tölunnar `key` á stigi `level` (base óbreytt á stigi 0 og fyrir lykla
    sem engin regla nefnir); silver_mult fær + silver_per_level × stig."""
    if not level or level <= 0:
        return base
    level = _clamp_level(level)
    if level <= 0:
        return base
    if key == SILVER_KEY:
        base = base + float(table()["silver_per_level"]) * level
    rules = _stat_rules(level).get(key)
    if rules:
        for r in rules:
            base = apply_op(r, base)
    return base


def silver_pct(level):
    """Laun stigsins í heilum prósentum (5 × stig; stig 13: 65)."""
    level = _clamp_level(level)
    return int(round(float(table()["silver_per_level"]) * 100 * level))


# ── Krókar V21 (addons/skammdegi.py) ──────────────
def hook(level, name, current, floor=None):
    """Gildi króksins `name` (fight_budget, fight_pool, next_wave_alive) á stigi
    `level`; `floor` er hæðin (1–3) fyrir reglur sem gilda aðeins á sumum hæðum.
    fight_pool fær nýtt dict (veran bætist við með vægi sínu ef hún er ekki í pool)."""
    if not level or level <= 0 or name not in HOOK_KEYS:
        return current
    for _n, r in active_rules(level):
        if r.get("hook") != name:
            continue
        floors = r.get("floors")
        if floors is not None and floor not in floors:
            continue
        if name == "fight_pool":
            pool = dict(current)
            enemy = r["enemy"]
            if enemy not in pool:
                pool[enemy] = r["weight"]
            current = pool
        else:
            current = apply_op(r, current)
    return current


def glugg_all_floors(level):
    """Skammdegi 10 (Gluggagægir): getur birst á öllum hæðum."""
    return any(r.get("haunt") == "gluggagaegir" and r.get("all_floors")
               for _n, r in active_rules(level))


def boss_extra(level):
    """Skammdegi 13 (Kertasníkir): regla Boss-bardagans (dict) eða None."""
    for _n, r in active_rules(level):
        if r.get("boss_extra"):
            return r
    return None


# ── Vistunin (meta.skammdegi) ─────────────────────
def _int(v):
    if isinstance(v, bool) or not isinstance(v, (int, float)) or v != v:
        return 0
    try:
        return int(v)
    except (OverflowError, ValueError):
        return 0


def section(save):
    """meta.skammdegi (dict) eða None."""
    meta = save.get("meta") if isinstance(save, dict) else None
    sk = meta.get(SAVE_KEY) if isinstance(meta, dict) else None
    return sk if isinstance(sk, dict) else None


def state(save):
    """(open, selected, best) klemmt: open 0–max_level, selected 0–open, best {vopn:
    stig ≥ 1}."""
    sk = section(save)
    if sk is None:
        return 0, 0, {}
    top = max_level()
    o = max(0, min(_int(sk.get("open")), top))
    s = max(0, min(_int(sk.get("selected")), o))
    raw = sk.get("best")
    best = {}
    if isinstance(raw, dict):
        for wid, v in raw.items():
            n = min(_int(v), top)
            if isinstance(wid, str) and n >= 1:
                best[wid] = n
    return o, s, best


def level(save):
    """Stig runs sem byrjar núna: meta.skammdegi.selected (≤ open); 0 ef kerfið er læst
    (open 0) eða lykillinn vantar."""
    o, s, _best = state(save)
    return s if o >= 1 else 0


def run_level(run):
    """Stig runsins: `run.skammdegi_level` (reiknað einu sinni við upphaf runs), annars
    level(game.save_data)."""
    n = getattr(run, "skammdegi_level", None)
    if isinstance(n, int) and not isinstance(n, bool):
        return n
    game = getattr(run, "game", None)
    return level(getattr(game, "save_data", None))


def best_max(save):
    """Hæsta stig sem hefur verið sigrað (með einhverju vopni); 0 ef ekkert."""
    return max(state(save)[2].values(), default=0)


def is_open(save):
    return state(save)[0] >= 1


def _ensure(save):
    meta = save.setdefault("meta", {})
    sk = meta.get(SAVE_KEY)
    if not isinstance(sk, dict):
        sk = meta[SAVE_KEY] = {"open": 0, "selected": 0, "best": {}}
    return sk


def select(save, n):
    """Velur stig n (klemmt 0..open) og skilar því."""
    o, _s, _best = state(save)
    n = max(0, min(_int(n), o))
    _ensure(save)["selected"] = n
    return n


def force(save, n):
    """--skammdegi N (með --smoke): vistunin í minni fær open = selected = N (klemmt
    0..max_level); best helst."""
    n = max(0, min(_int(n), max_level()))
    sk = _ensure(save)
    sk["open"] = n
    sk["selected"] = n
    if not isinstance(sk.get("best"), dict):
        sk["best"] = {}
    return n
