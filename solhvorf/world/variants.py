"""Afbrigði sérherbergja (v3 · V32; PLAN-V3.md, V32).

`apply(floor, seed, floor_no, open_ids, force=None)` er kallað í `RunState.load_floor`
strax á eftir `templates.apply` (frá öðru runi vistunar). Hreint fall með eigin
slembiröð (`ROOM_VARIANTS["salt"]` = 0x7A21, blandað við room.index eða eigið undirsalt
hvers afbrigðis). Breytir `room.variant` og `floor.secrets`, og má breyta T_WALL → T_FLOOR
utan herbergja AÐEINS á reitum leyniherbergis (`floor.secrets[i].tiles`; veggreitur opsins
`floor.secrets[i].wall` verður gólf þegar leyniherbergið er opnað). `room.type` og fjöldi
herbergja haldast. Afbrigði utan `open_ids` (V21: gate.allowed("variant", ids)) koma ekki.

- Blótsteinn (`blotsteinn`): kistuherbergið á `chance` (25%) hæða.
- Álagablettur (`alagablettur`): á `chance` (40%) hæða fær bardagaherbergi (ekki Elite)
  afbrigðið; röð kandídatanna fer í `floor.curse_order` svo viðbótin (addons/
  v32_herbergi.py) geti fært það í næsta herbergi ef atburður, fundur, bragur eða húð
  Þorgeirsbola lendir í því (þau verða til í on_floor, á eftir þessu falli).
- Leyniherbergi (`leyniherbergi`): á `chance` (35%) hæða, size (5 × 4) grafið í fast berg
  með eins tile vegg að gangi eða herbergi sem læsist ekki (ekki bardaga-, Elite- né
  Boss-sal), snertir ekkert annað. Innihaldið dregið eftir vægi `rewards`.

Hrein rökfræði: flytur ekki inn pygame.
"""

import random

from ..core.rng import mix_seed
from .floor import FLOOR_TILES, T_DOOR, T_FLOOR, T_WALL

try:
    from ..content.packs.v32_herbergi import VARIANTS as _PACK_VARIANTS
    from ..content.packs.v32_herbergi import VARIANT_IDS
except ImportError:                             # pragma: no cover
    _PACK_VARIANTS, VARIANT_IDS = None, ()

SUB_SALT = {"blotsteinn": 0xB10, "alagablettur": 0xA1A, "leyniherbergi": 0x5EC}
LOCKED_TYPES = ("combat", "elite", "boss")      # leyniherbergi opnast ekki út í þau
VARIANTS = _PACK_VARIANTS


def config():
    """config.ROOM_VARIANTS (efnisskráin), annars tafla efnispakkans."""
    try:
        from .. import config as cfg
        table = getattr(cfg, "ROOM_VARIANTS", None)
    except ImportError:                         # pragma: no cover
        table = None
    return table if table else _PACK_VARIANTS


def variant_rng(seed, floor_no, vid, index=0):
    cfg = config()
    return random.Random(mix_seed(seed, floor_no) ^ int(cfg["salt"]) ^ SUB_SALT[vid]
                         ^ int(index))


class Secret:
    """Leyniherbergi: `tiles` (innra gólf, 5 × 4), `wall` (veggreitur opsins), `outside`
    (gólfreiturinn handan hans), `rect` (x, y, w, h), `reward` og `opened`."""

    def __init__(self, x, y, w, h, wall, outside, reward):
        self.rect = (x, y, w, h)
        self.tiles = [(tx, ty) for ty in range(y, y + h) for tx in range(x, x + w)]
        self.wall = tuple(wall)
        self.outside = tuple(outside)
        self.reward = reward
        self.opened = False

    def contains_tile(self, tx, ty):
        x, y, w, h = self.rect
        return x <= tx < x + w and y <= ty < y + h

    def center_px(self, tile=16):
        x, y, w, h = self.rect
        return ((x + w / 2) * tile, (y + h / 2) * tile)

    def __repr__(self):
        return f"Secret({self.rect}, wall={self.wall}, {self.reward}, opened={self.opened})"


# ══ Leyniherbergi ══════════════════════════════════
def _room_of_tile(floor, tx, ty):
    for room in floor.rooms:
        if room.contains_tile(tx, ty):
            return room
    return None


def _near_door(floor, tx, ty, d):
    for room in floor.rooms:
        for door in room.doors:
            for dx, dy in door:
                if max(abs(dx - tx), abs(dy - ty)) <= d:
                    return True
    return False


def secret_candidates(floor, size):
    """[(x, y, veggreitur, gólfreitur handan)] allra staða leyniherbergis: innra gólfið
    (size) og 1 tile umhverfis eru fast berg; gólf í 2 tiles fjarlægð er aðeins á hlið
    opsins, og gólfreiturinn handan opsins er gangur eða herbergi sem læsist ekki (ekki
    dyr, eldstæði, tunna né nærri dyrum)."""
    w, h = size
    grid = floor.tiles
    cfg = config()["leyniherbergi"]
    dclear = int(cfg.get("door_clear", 2))
    blocked = set(tuple(t) for t in getattr(floor, "barrels", ()))
    for room in floor.rooms:
        blocked.update(tuple(t) for t in room.braziers)
    W, H = floor.w, floor.h
    # Heiltöluflötur (summed area) veggja: hraðvirk athugun á 9 × 8 blokk.
    # Innra gólf herbergja telst ekki fast berg (sniðmát geta gert það að vegg).
    in_room = [[False] * W for _ in range(H)]
    for room in floor.rooms:
        for ty in range(max(0, room.y), min(H, room.y + room.h)):
            row = in_room[ty]
            for tx in range(max(0, room.x), min(W, room.x + room.w)):
                row[tx] = True
    acc = [[0] * (W + 1) for _ in range(H + 1)]
    for ty in range(H):
        row, mask, prev, cur = grid[ty], in_room[ty], acc[ty], acc[ty + 1]
        s = 0
        for tx in range(W):
            s += 1 if (row[tx] != T_WALL or mask[tx]) else 0
            cur[tx + 1] = prev[tx + 1] + s

    def opens(x0, y0, x1, y1):
        """Fjöldi ekki-veggja í [x0, x1) × [y0, y1)."""
        return acc[y1][x1] - acc[y0][x1] - acc[y1][x0] + acc[y0][x0]

    out = []
    for y in range(3, H - h - 3):
        for x in range(3, W - w - 3):
            if opens(x - 1, y - 1, x + w + 1, y + h + 1):
                continue                    # innra gólfið og hringurinn: fast berg
            n = opens(x - 2, y - 2, x + w + 2, y + h + 2)
            if n == 0:
                continue
            # Allt gólf í 2 tiles fjarlægð er á EINNI hlið: leyniherbergið snertir
            # aðeins ganginn eða herbergið handan opsins.
            sides = {"n": opens(x - 2, y - 2, x + w + 2, y - 1),
                     "s": opens(x - 2, y + h + 1, x + w + 2, y + h + 2),
                     "w": opens(x - 2, y - 2, x - 1, y + h + 2),
                     "e": opens(x + w + 1, y - 2, x + w + 2, y + h + 2)}
            side = next((k for k, v in sides.items() if v == n), None)
            if side is None:
                continue
            for wx, wy, ox, oy, sd in _openings(x, y, w, h):
                if sd != side:
                    continue
                if grid[oy][ox] == T_WALL or grid[oy][ox] == T_DOOR:
                    continue
                if grid[oy][ox] not in FLOOR_TILES or (ox, oy) in blocked:
                    continue
                room = _room_of_tile(floor, ox, oy)
                if room is not None and room.type in LOCKED_TYPES:
                    continue
                if _near_door(floor, ox, oy, dclear):
                    continue
                out.append((x, y, (wx, wy), (ox, oy)))
    return out


def _openings(x, y, w, h):
    """(veggreitur, reitur handan) fyrir hvern veggreit í hring innra gólfsins (ekki horn)."""
    for tx in range(x, x + w):
        yield tx, y - 1, tx, y - 2, "n"
        yield tx, y + h, tx, y + h + 1, "s"
    for ty in range(y, y + h):
        yield x - 1, ty, x - 2, ty, "w"
        yield x + w, ty, x + w + 1, ty, "e"


def _weighted(rng, items):
    total = sum(max(0.0, float(w)) for _, w in items)
    r = rng.random() * total
    for key, w in items:
        r -= max(0.0, float(w))
        if r < 0:
            return key
    return items[-1][0]


def place_secret(floor, rng, force_reward=None):
    cfg = config()["leyniherbergi"]
    size = tuple(cfg["size"])
    cands = secret_candidates(floor, size)
    reward = _weighted(rng, list(cfg["rewards"]))
    if force_reward is not None:
        reward = force_reward
    if not cands:
        return None
    x, y, wall, outside = cands[int(rng.random() * len(cands)) % len(cands)]
    secret = Secret(x, y, size[0], size[1], wall, outside, reward)
    grid = floor.tiles
    for tx, ty in secret.tiles:
        grid[ty][tx] = T_FLOOR
    return secret


def open_secret(floor, secret):
    """Veggreitur opsins verður gólf (einu sinni). Skilar True ef hann opnaðist núna."""
    if secret.opened:
        return False
    wx, wy = secret.wall
    floor.tiles[wy][wx] = T_FLOOR
    secret.opened = True
    return True


# ══ Öll afbrigðin ══════════════════════════════════
def apply(floor, seed, floor_no, open_ids=VARIANT_IDS, force=None):
    """Afbrigði hæðarinnar. `force` (senur og próf): dict {id: True/False} sem hunsar
    líkurnar (og `open_ids`) fyrir þau afbrigði sem eru nefnd; {"leyniherbergi_reward":
    lykill} þvingar innihaldið. Skilar {id: herbergi eða Secret}."""
    cfg = config()
    force = dict(force or {})
    open_ids = set(open_ids if open_ids is not None else VARIANT_IDS)
    floor.secrets = []
    floor.curse_order = []
    out = {}

    def wanted(vid, rng):
        roll = rng.random() < float(cfg[vid]["chance"])
        if vid in force:
            return bool(force[vid])
        return roll and vid in open_ids

    chest = next((r for r in floor.rooms if r.type == "chest"), None)
    rng = variant_rng(seed, floor_no, "blotsteinn", chest.index if chest else 0)
    if wanted("blotsteinn", rng) and chest is not None:
        chest.variant = "blotsteinn"
        out["blotsteinn"] = chest

    rng = variant_rng(seed, floor_no, "alagablettur")
    if wanted("alagablettur", rng):
        rooms = sorted((r for r in floor.rooms if r.type == "combat"), key=lambda r: r.index)
        rng.shuffle(rooms)
        if rooms:
            floor.curse_order = [r.index for r in rooms]
            rooms[0].variant = "alagablettur"
            out["alagablettur"] = rooms[0]

    rng = variant_rng(seed, floor_no, "leyniherbergi")
    if wanted("leyniherbergi", rng):
        secret = place_secret(floor, rng, force.get("leyniherbergi_reward"))
        if secret is not None:
            floor.secrets.append(secret)
            out["leyniherbergi"] = secret
    return out


def secrets_of(floor):
    return getattr(floor, "secrets", None) or ()


def secret_at(floor, tx, ty):
    """Leyniherbergið sem tile (tx, ty) er í (innra gólf), eða None."""
    for s in secrets_of(floor):
        if s.contains_tile(tx, ty):
            return s
    return None


__all__ = ["LOCKED_TYPES", "Secret", "VARIANTS", "VARIANT_IDS", "apply", "config",
           "open_secret", "place_secret", "secret_at", "secret_candidates", "secrets_of",
           "variant_rng"]
