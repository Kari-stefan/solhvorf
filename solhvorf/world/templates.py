"""Sniðmát bardagaherbergja (v3 · V32; PLAN-V3.md, V32).

`apply(floor, seed, floor_no, force=None)` er kallað í `RunState.load_floor` strax á eftir
`FloorGenerator().generate(...)` (frá öðru runi vistunar, `world/variety.py`). Hreint fall
með eigin slembiröð: `Random(mix_seed(seed, hæð) ^ salt ^ room.index)`, salt
`ROOM_TEMPLATES["salt"]` (0x7E3A). Breytir AÐEINS `floor.tiles` innan herbergja með
`room.type == "combat"` (gólf, sprunga, svell, bein → T_WALL; aldrei dyr) og
`room.template` / `room.anchor`. FloorGenerator og slembiröð hans eru ósnert.

Hvert bardagaherbergi fær sniðmát með líkum `chance` (0,85); sniðmátin sjö eru reynd í
stokkaðri röð og það fyrsta sem stenst ALLAR reglurnar er notað (standist ekkert er
herbergið óbreytt):

- enginn nýr veggur á dyra-tile, innan `door_clear` (Chebyshev) frá dyra-tile, á eldstæði,
  á tunnu né á 3 × 3 miðju (nema Hólmur, sem setur `room.anchor`);
- súlur kortagerðarinnar haldast (veggur verður aldrei gólf);
- allt gólf herbergisins er tengt, og 2 × 2 fótspor kemst milli allra dyra og miðjunnar
  (eða `anchor`);
- minnst `min_floor` gólf-tiles eftir.

Rúmfræðin (hnit innan innra gólfs, w × h = 11–20 × 8–13) er í pakkalýsingunni. Frávik:
Súlnagöng sleppa súlu sem lendir á vernduðum reit, raðirnar eru í ⌊s/3⌋ − 1 og
s − ⌊s/3⌋ − 1 (einum reit fjær miðju en í pakkalýsingunni, sem lenti alltaf á 3 × 3
miðjunni; ákvörðun V32 A í samsetningu bylgju 6), og sniðmátið stenst aðeins ef minnst
`min_pillars` (4) súlur verða til; Kross skilur verndaða reiti (eldstæði og tunnur í
hornunum) eftir sem gólf.

`check(floor, room, protected=None)` skilar lista af brotum (tómur = stenst); prófin nota
það. `protected_tiles(floor, room, center=True)` skilar vernduðu reitunum.

Hrein rökfræði: flytur ekki inn pygame.
"""

import math
import random

from ..core.rng import mix_seed
from .floor import T_BONES, T_CRACK, T_FLOOR, T_ICE, T_WALL

try:                                            # sama tafla og efnisskráin skráir
    from ..content.packs.v32_herbergi import TEMPLATES as _PACK_TEMPLATES
except ImportError:                             # pragma: no cover
    _PACK_TEMPLATES = None

CONVERTIBLE = frozenset((T_FLOOR, T_CRACK, T_ICE, T_BONES))
_DIRS = ((1, 0), (-1, 0), (0, 1), (0, -1))


def config():
    """config.ROOM_TEMPLATES (efnisskráin), annars tafla efnispakkans."""
    try:
        from .. import config as cfg
        table = getattr(cfg, "ROOM_TEMPLATES", None)
    except ImportError:                         # pragma: no cover
        table = None
    return table if table else _PACK_TEMPLATES


TEMPLATES = _PACK_TEMPLATES
TEMPLATE_IDS = tuple(_PACK_TEMPLATES["ids"]) if _PACK_TEMPLATES else ()


def room_rng(seed, floor_no, room, salt=None):
    cfg = config()
    salt = cfg["salt"] if salt is None else salt
    return random.Random(mix_seed(seed, floor_no) ^ int(salt) ^ int(room.index))


# ══ Rúmfræðin ══════════════════════════════════════
def _rect(x, y, w, h):
    return [(x + i, y + j) for j in range(h) for i in range(w)]


def _long_axis(room):
    """True ef lengri ásinn er x (w ≥ h)."""
    return room.w >= room.h


def _sulnagong(room, rng, cfg):
    """Tvær raðir af 2 × 2 súlum eftir lengri ás, í ⌊s/3⌋ − 1 og s − ⌊s/3⌋ − 1 á styttri ás
    (── V32 A, bylgja 6 ── einum reit frá miðju);
    súla á `step` tiles fresti, `wall_gap` tiles frá veggjum. Hver súla er sér hluti
    (súla sem lendir á vernduðum reit er sleppt, sjá docstring einingarinnar)."""
    size, step, gap = int(cfg["pillar"]), int(cfg["step"]), int(cfg["wall_gap"])
    horizontal = _long_axis(room)
    L, s = (room.w, room.h) if horizontal else (room.h, room.w)
    rows = (s // 3 - 1, s - s // 3 - 1)              # ── V32 A (bylgja 6) ──
    pieces = []
    p = gap
    while p + size <= L - gap:
        for q in rows:
            if horizontal:
                pieces.append(_rect(room.x + p, room.y + q, size, size))
            else:
                pieces.append(_rect(room.x + q, room.y + p, size, size))
        p += step
    return pieces, None


def _hringur(room, rng, cfg):
    """Sex 2 × 2 súlur jafndreifðar á sporbaug um miðju, radíusar (w/2 − 3, h/2 − 3)."""
    n, size, inset = int(cfg["pillars"]), int(cfg["pillar"]), float(cfg["inset"])
    cx, cy = room.w / 2.0, room.h / 2.0
    rx, ry = cx - inset, cy - inset
    if rx <= 0 or ry <= 0:
        return None, None
    tiles = []
    for k in range(n):
        a = 2.0 * math.pi * k / n
        px, py = cx + rx * math.cos(a), cy + ry * math.sin(a)
        tx = int(math.floor(px - size / 2.0 + 0.5))
        ty = int(math.floor(py - size / 2.0 + 0.5))
        tiles.extend(_rect(room.x + tx, room.y + ty, size, size))
    return [tiles], None


def _threngsli(room, rng, cfg):
    """Tveir 1 tile þykkir veggstubbar þvert á lengri ásinn í miðju hans, frá báðum
    veggjum, með `gap` tiles skarði í miðjunni."""
    gap = int(cfg["gap"])
    horizontal = _long_axis(room)
    L, s = (room.w, room.h) if horizontal else (room.h, room.w)
    m = L // 2
    g0 = s // 2 - gap // 2
    g1 = g0 + gap
    tiles = []
    for q in range(s):
        if g0 <= q < g1:
            continue
        tiles.append((room.x + m, room.y + q) if horizontal else (room.x + q, room.y + m))
    return [tiles], None


def _kross(room, rng, cfg):
    """Hornin fjögur fyllt, cw × ch tiles hvert (verndaðir reitir verða eftir sem gólf)."""
    cw, ch = cfg["corner"]
    x0, y0 = room.x, room.y
    x1, y1 = room.x + room.w - cw, room.y + room.h - ch
    tiles = []
    for x, y in ((x0, y0), (x1, y0), (x0, y1), (x1, y1)):
        tiles.extend(_rect(x, y, cw, ch))
    return [tiles], None


def _holmur(room, rng, cfg):
    """Einn rw × rh klettur í miðju; anchor = næsta gólf-tile við miðjuna utan hans
    (reiknað í _try eftir að kletturinn er kominn)."""
    rw, rh = cfg["rock"]
    cx, cy = room.center_tile()
    x0, y0 = cx - rw // 2, cy - rh // 2
    return [_rect(x0, y0, rw, rh)], "anchor"


def _rustir(room, rng, cfg, protected=frozenset(), floor=None):
    """6–9 stakir 1 × 1 steinar á slembnum gólf-tiles, minnst `gap` tiles (Chebyshev)
    á milli."""
    lo, hi = cfg["stones"]
    gap = int(cfg["gap"])
    want = rng.randint(int(lo), int(hi))
    cands = [t for t in room.interior_tiles() if t not in protected
             and (floor is None or floor.tiles[t[1]][t[0]] in CONVERTIBLE)]
    rng.shuffle(cands)
    placed = []
    for t in cands:
        if len(placed) >= want:
            break
        if all(max(abs(t[0] - p[0]), abs(t[1] - p[1])) >= gap for p in placed):
            placed.append(t)
    if len(placed) < int(lo):
        return None, None
    return [placed], None


def _vinkill_quadrants(room, cfg):
    """[(hornið, tiles)] fjórðunganna sem hafa engar dyr á sínum veggjum."""
    shrink = int(cfg.get("shrink", 1))
    qw, qh = room.w // 2 - shrink, room.h // 2 - shrink
    if qw <= 0 or qh <= 0:
        return []
    door_tiles = {t for door in room.doors for t in door}
    out = []
    for corner in ("nw", "ne", "sw", "se"):
        x = room.x if corner[1] == "w" else room.x + room.w - qw
        y = room.y if corner[0] == "n" else room.y + room.h - qh
        wall_y = room.y - 1 if corner[0] == "n" else room.y + room.h
        wall_x = room.x - 1 if corner[1] == "w" else room.x + room.w
        on_walls = ({(tx, wall_y) for tx in range(x - 1, x + qw + 1)}
                    | {(wall_x, ty) for ty in range(y - 1, y + qh + 1)})
        if on_walls & door_tiles:
            continue
        out.append((corner, _rect(x, y, qw, qh)))
    return out


GEOMETRY = {
    "sulnagong": ("drop", _sulnagong),
    "hringur": ("strict", _hringur),
    "threngsli": ("strict", _threngsli),
    "kross": ("carve", _kross),
    "holmur": ("strict", _holmur),
    "rustir": ("strict", None),         # sérstakt: steinarnir velja sjálfir lausa reiti
    "vinkill": ("strict", None),        # sérstakt: fjórðungar án dyra, reyndir í röð
}


# ══ Reglurnar ══════════════════════════════════════
def protected_tiles(floor, room, center=True):
    """Reitir herbergisins sem enginn nýr veggur má lenda á: innan `door_clear` frá
    dyra-tile (Chebyshev), eldstæði, tunnur og (ef `center`) 3 × 3 miðjan."""
    cfg = config()
    d = int(cfg["door_clear"])
    out = set()
    for door in room.doors:
        for dx, dy in door:
            for ty in range(dy - d, dy + d + 1):
                for tx in range(dx - d, dx + d + 1):
                    if room.contains_tile(tx, ty):
                        out.add((tx, ty))
    out.update(tuple(t) for t in room.braziers)
    out.update(tuple(t) for t in getattr(floor, "barrels", ()) if room.contains_tile(*t))
    if center:
        c = int(cfg["center_clear"])
        cx, cy = room.x + room.w // 2, room.y + room.h // 2
        for ty in range(cy - c, cy + c + 1):
            for tx in range(cx - c, cx + c + 1):
                out.add((tx, ty))
    return out


def _passable(floor, room):
    """Gólf herbergisins (ekki veggur) og dyra-tiles þess."""
    tiles = floor.tiles
    out = {(tx, ty) for tx, ty in room.interior_tiles() if tiles[ty][tx] != T_WALL}
    for door in room.doors:
        out.update(tuple(t) for t in door)
    return out


def _door_footprints(room, passable):
    """Hverjar dyr: 2 × 2 fótspor (efra vinstra horn) dyra-tile-anna og tile-anna innan
    við þau (None ef það er lokað)."""
    out = []
    for door in room.doors:
        (ax, ay), (bx, by) = sorted(tuple(t) for t in door)
        if ay == by:                                   # dyr á efri eða neðri vegg
            inner = ay + 1 if room.contains_tile(ax, ay + 1) else ay - 1
            top = min(ay, inner)
            fp = (ax, top)
        else:                                          # dyr á vinstri eða hægri vegg
            inner = ax + 1 if room.contains_tile(ax + 1, ay) else ax - 1
            left = min(ax, inner)
            fp = (left, ay)
        out.append(fp if _fits(fp, passable) else None)
    return out


def _fits(fp, passable):
    x, y = fp
    return ((x, y) in passable and (x + 1, y) in passable
            and (x, y + 1) in passable and (x + 1, y + 1) in passable)


def _component(start, nodes):
    seen = {start}
    stack = [start]
    while stack:
        x, y = stack.pop()
        for dx, dy in _DIRS:
            n = (x + dx, y + dy)
            if n in nodes and n not in seen:
                seen.add(n)
                stack.append(n)
    return seen


def target_tile(room):
    """Miðjan sem 2 × 2 leiðin verður að ná: anchor ef hann er settur, annars miðja."""
    anchor = getattr(room, "anchor", None)
    return tuple(anchor) if anchor is not None else (room.x + room.w // 2,
                                                     room.y + room.h // 2)


def check(floor, room, protected=None, new_walls=()):
    """Brot á reglunum (listi af strengjum; tómur = stenst). `protected` og `new_walls`
    (ef gefin): enginn nýr veggur má vera á vernduðum reit."""
    cfg = config()
    bad = []
    if protected is not None:
        hit = set(new_walls) & set(protected)
        if hit:
            bad.append(f"protected:{sorted(hit)[:4]}")
    tiles = floor.tiles
    interior = [(tx, ty) for tx, ty in room.interior_tiles() if tiles[ty][tx] != T_WALL]
    if len(interior) < int(cfg["min_floor"]):
        bad.append(f"floor:{len(interior)}")
        return bad
    target = target_tile(room)
    if not room.contains_tile(*target) or tiles[target[1]][target[0]] == T_WALL:
        bad.append("target_wall")
        return bad
    # Allt gólf herbergisins tengt (4-nágrannar).
    if len(_component(target, set(interior))) != len(interior):
        bad.append("disconnected")
    # 2 × 2 fótspor milli allra dyra og miðjunnar.
    passable = _passable(floor, room)
    nodes = {(x, y) for x, y in passable if _fits((x, y), passable)}
    doors = _door_footprints(room, passable)
    if any(fp is None for fp in doors):
        bad.append("door_blocked")
        return bad
    tx, ty = target
    goals = [fp for fp in ((tx - 1, ty - 1), (tx, ty - 1), (tx - 1, ty), (tx, ty))
             if fp in nodes]
    if not goals:
        bad.append("target_narrow")
        return bad
    comp = _component(goals[0], nodes)
    for g in goals[1:]:
        if g not in comp:
            comp |= _component(g, nodes)
    if any(fp not in comp for fp in doors):
        bad.append("narrow_path")
    return bad


# ══ Ein tilraun ════════════════════════════════════
def _place(floor, tiles):
    """Breytir gólfi í vegg á `tiles`; skilar [(tx, ty, gamla tile)] til baka."""
    undo = []
    grid = floor.tiles
    for tx, ty in tiles:
        old = grid[ty][tx]
        if old in CONVERTIBLE:
            undo.append((tx, ty, old))
            grid[ty][tx] = T_WALL
    return undo


def _undo(floor, undo):
    grid = floor.tiles
    for tx, ty, old in reversed(undo):
        grid[ty][tx] = old


def _nearest_open(floor, room, origin):
    """Næsta gólf-tile herbergisins við origin (jafnt: lægra (ty, tx))."""
    ox, oy = origin
    grid = floor.tiles
    best = None
    for tx, ty in room.interior_tiles():
        if grid[ty][tx] == T_WALL:
            continue
        key = ((tx - ox) ** 2 + (ty - oy) ** 2, ty, tx)
        if best is None or key < best[0]:
            best = (key, (tx, ty))
    return best[1] if best else None


def _try(floor, room, tid, rng, cfg):
    """Reynir sniðmátið `tid`; skilar True og skilur breytinguna eftir ef það stenst."""
    policy, fn = GEOMETRY[tid]
    tcfg = cfg[tid]
    old_anchor = getattr(room, "anchor", None)
    room.anchor = None
    center = tid != "holmur"
    protected = protected_tiles(floor, room, center=center)
    in_room = lambda t: room.contains_tile(*t)          # noqa: E731
    if tid == "rustir":
        pieces, mode = _rustir(room, rng, tcfg, protected, floor)
        options = [pieces] if pieces else []
    elif tid == "vinkill":
        quads = _vinkill_quadrants(room, tcfg)
        rng.shuffle(quads)
        options = [[tiles] for _, tiles in quads]
        mode = None
    else:
        pieces, mode = fn(room, rng, tcfg)
        options = [pieces] if pieces else []
    min_pieces = int(tcfg.get("min_pillars", 0))      # ── V32 A (bylgja 6) ── Súlnagöng: 4
    for pieces in options:
        walls = []
        kept = 0
        for piece in pieces:
            piece = [t for t in piece if in_room(t)]
            if policy == "drop" and any(t in protected for t in piece):
                continue
            if policy == "carve":
                piece = [t for t in piece if t not in protected]
            if piece:
                kept += 1
            walls.extend(piece)
        if kept < min_pieces:
            continue
        walls = [t for t in dict.fromkeys(walls)
                 if floor.tiles[t[1]][t[0]] in CONVERTIBLE]
        if not walls or any(t in protected for t in walls):
            continue
        undo = _place(floor, walls)
        if mode == "anchor":
            room.anchor = _nearest_open(floor, room, room.center_tile())
        if not check(floor, room):
            room.template = tid
            return True
        _undo(floor, undo)
        room.anchor = None
    room.anchor = old_anchor
    return False


def apply_room(floor, room, seed, floor_no, force=None):
    """Sniðmát eins herbergis (aðeins combat). `force`: sniðmátið sem er reynt (eitt,
    líkunum sleppt; senur og próf). Skilar id sniðmátsins eða None."""
    if room.type != "combat":
        return None
    cfg = config()
    rng = room_rng(seed, floor_no, room, cfg["salt"])
    if force is None:
        if rng.random() >= float(cfg["chance"]):
            return None
        order = list(cfg["ids"])
        rng.shuffle(order)
    else:
        rng.random()
        order = [force]
    for tid in order:
        if _try(floor, room, tid, rng, cfg):
            return tid
    return None


def apply(floor, seed, floor_no, force=None):
    """Sniðmát allra bardagaherbergja hæðarinnar. `force` (senur og próf): id sniðmáts
    sem öll bardagaherbergi reyna (eða dict {room.index: id}). Skilar {index: id}."""
    out = {}
    for room in floor.rooms:
        if room.type != "combat":
            continue
        f = force.get(room.index) if isinstance(force, dict) else force
        tid = apply_room(floor, room, seed, floor_no, force=f)
        if tid is not None:
            out[room.index] = tid
    return out


__all__ = ["CONVERTIBLE", "GEOMETRY", "TEMPLATES", "TEMPLATE_IDS", "apply", "apply_room",
           "check", "config", "protected_tiles", "room_rng", "target_tile"]

