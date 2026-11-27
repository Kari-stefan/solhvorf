"""Spjaldið „NÆST“ á lokaskjánum (v3 · V20): hrein föll af vistuninni.

`next_goals(save_data) -> [(texti, litur)]`, mest þrjár línur í þessari röð:

(a) ódýrustu kaupin: „Þú hefur efni á: {nafn} ({verð})“ (`UI["ok"]`) fyrir ódýrustu kaupin
    sem silfrið dugar fyrir, annars „Vantar {n} silfur í {nafn}“ fyrir ódýrustu næstu
    kaup. Kaup = næsta level flíkur (`GARMENTS[gid]["costs"]`) eða vopn í Vopnakistunni
    sem er ekki keypt og skilyrði þess uppfyllt (`WEAPONS[wid]["cost"]`). Jafnt verð:
    flíkur á undan vopnum, svo röð taflnanna.
(b) ólæsta teljara-afrekið sem er hlutfallslega næst marki: „{nafn} {n} / {N}“, og
    „: opnar {efni}“ á eftir ef `meta/unlocks.unlock_of(aid)` (V21) skilar nöfnum.
    Framvinda: geymt `progress`, eða `check(save)` efnisskrárinnar ef það er hærra
    (afrek V21); klemmt við markið. Jafnt hlutfall: röð afrekatöflunnar.
(c) línur síðari pakka: `register_goal(fn)`, `fn(save_data) -> (texti, litur) | None`
    (V26: næsta Skammdegi). Tómt í V20.

Ekkert keypt eftir og öll afrek komin: `[]` (spjaldið er ekki teiknað).
`affordable(save_data) -> bool`: silfrið dugar fyrir einhverjum næstu kaupum (glóð Ömmu).

Einingin flytur ekki inn pygame og breytir engu í vistuninni.
"""

from .. import strings
from ..config import GARMENTS, UI, WEAPONS

MAX_LINES = 3
COLOR_AFFORD = UI["ok"]
COLOR_NEED = UI["text"]             # ekki rautt: rautt þýðir aðeins hætta
COLOR_ACH = UI["text_dim"]

_GOALS = []                         # (c): föll síðari pakka, í skráningarröð


def register_goal(fn):
    """Bætir við línu (c): `fn(save_data)` skilar (texti, litur) eða None. Skilar fn."""
    if not callable(fn):
        raise ValueError(f"register_goal: fn verður að vera fall, fékk {fn!r}")
    if fn not in _GOALS:
        _GOALS.append(fn)
    return fn


def registered_goals():
    return tuple(_GOALS)


# ── Vistunin (þolir lykla sem vantar) ──────────────
def _meta(save_data):
    meta = (save_data or {}).get("meta")
    return meta if isinstance(meta, dict) else {}


def _int(value):
    try:
        return max(0, int(value or 0))
    except (TypeError, ValueError):
        return 0


def silver_of(save_data):
    return _int(_meta(save_data).get("silver", 0))


def purchases(save_data):
    """[(verð, röð, nafn, (tegund, id))] næstu kaupa sem hægt er að gera: næsta level
    hverrar flíkur sem er ekki full og hvert vopn sem er ekki keypt og skilyrðið uppfyllt."""
    meta = _meta(save_data)
    garments = meta.get("garments") if isinstance(meta.get("garments"), dict) else {}
    owned = meta.get("weapons_unlocked") if isinstance(meta.get("weapons_unlocked"),
                                                       (list, tuple)) else ()
    defeated = meta.get("bosses_defeated") if isinstance(meta.get("bosses_defeated"),
                                                         dict) else {}
    out = []
    order = 0
    for gid, cfg in GARMENTS.items():
        level = _int(garments.get(gid, 0))
        costs = cfg["costs"]
        if level < len(costs):
            out.append((int(costs[level]), order, strings.GARMENT_NAMES.get(gid, gid),
                        ("garment", gid)))
        order += 1
    for wid, cfg in WEAPONS.items():
        if wid not in owned:
            req = cfg.get("requires")
            if req is None or _int(defeated.get(req, 0)) >= 1:
                out.append((int(cfg["cost"]), order, strings.WEAPON_NAMES.get(wid, wid),
                            ("weapon", wid)))
        order += 1
    out.sort(key=lambda p: (p[0], p[1]))
    return out


def affordable(save_data):
    """True ef silfrið dugar fyrir einhverjum næstu kaupum."""
    silver = silver_of(save_data)
    return any(price <= silver for price, *_ in purchases(save_data))


def purchase_line(save_data):
    """(a): (texti, litur) eða None ef ekkert er eftir að kaupa."""
    items = purchases(save_data)
    if not items:
        return None
    G = strings.GAME_OVER
    silver = silver_of(save_data)
    can = [p for p in items if p[0] <= silver]
    if can:
        price, _, name, _ = can[0]
        return G["next_afford"].format(name=name, price=price), COLOR_AFFORD
    price, _, name, _ = items[0]
    return G["next_need"].format(n=price - silver, name=name), COLOR_NEED


# ── Afrekin ───────────────────────────────────────
def achievement_targets():
    """{id: mark} teljara-afrekanna (mark er heiltala > 0), í röð afrekatöflunnar."""
    from . import achievements as ach_mod
    out = {}
    for aid, target in getattr(ach_mod, "ACHIEVEMENTS", {}).items():
        if isinstance(target, int) and not isinstance(target, bool) and target > 0:
            out[aid] = target
    return out


def _checks():
    from .. import content
    return getattr(content.REGISTRY, "achievements", {}) or {}


def achievement_progress(save_data, aid, target=None):
    """Framvinda afreksins `aid`: geymt progress eða check(save) ef hærra; klemmt við
    markið (ef gefið)."""
    store = (save_data or {}).get("achievements")
    entry = store.get(aid) if isinstance(store, dict) else None
    n = _int(entry.get("progress", 0)) if isinstance(entry, dict) else 0
    check = _checks().get(aid)
    if callable(check):
        n = max(n, _int(check(save_data)))
    if target is not None:
        n = min(n, int(target))
    return n


def achievement_unlocked(save_data, aid):
    store = (save_data or {}).get("achievements")
    entry = store.get(aid) if isinstance(store, dict) else None
    return bool(entry.get("unlocked")) if isinstance(entry, dict) else False


def closest_achievement(save_data):
    """(id, framvinda, mark) ólæsta teljara-afreksins sem er hlutfallslega næst marki,
    eða None. Afrek sem hefur náð markinu en er ekki enn opnað (opnast við næsta mat,
    t.d. í run_ended) er ekki markmið og er sleppt."""
    best = None
    for aid, target in achievement_targets().items():
        if achievement_unlocked(save_data, aid):
            continue
        n = achievement_progress(save_data, aid, target)
        if n >= target:
            continue
        frac = n / target
        if best is None or frac > best[0]:
            best = (frac, aid, n, target)
    return None if best is None else best[1:]


def unlock_text(aid):
    """Nöfn þess sem afrekið opnar (V21 `meta/unlocks.unlock_of`), annars „“."""
    try:
        from . import unlocks
    except ModuleNotFoundError as exc:          # V21 ekki komið: ekkert
        if exc.name != f"{__package__}.unlocks":
            raise
        return ""
    fn = getattr(unlocks, "unlock_of", None)
    if not callable(fn):
        return ""
    return str(fn(aid) or "")


def achievement_line(save_data):
    """(b): (texti, litur) eða None ef öll teljara-afrek eru komin."""
    found = closest_achievement(save_data)
    if found is None:
        return None
    aid, n, target = found
    G = strings.GAME_OVER
    name = strings.ACHIEVEMENTS.get(aid, {}).get("name", aid)
    text = G["next_ach"].format(name=name, n=n, total=target)
    opens = unlock_text(aid)
    if opens:
        text += G["next_opens"].format(items=opens)
    return text, COLOR_ACH


# ── Spjaldið ──────────────────────────────────────
def next_goals(save_data):
    """Mest MAX_LINES línur (texti, litur): (a), (b) og línur síðari pakka (c)."""
    lines = []
    for fn in (purchase_line, achievement_line) + tuple(_GOALS):
        if len(lines) >= MAX_LINES:
            break
        line = fn(save_data)
        if line:
            text, color = line
            if text:
                lines.append((str(text), color))
    return lines[:MAX_LINES]


__all__ = ["next_goals", "affordable", "register_goal", "registered_goals", "purchases",
           "purchase_line", "achievement_line", "closest_achievement", "achievement_targets",
           "achievement_progress", "unlock_text", "silver_of"]
