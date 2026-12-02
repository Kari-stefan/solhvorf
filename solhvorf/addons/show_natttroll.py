"""P11 · Nátttröllið sem atriði (POLISH.md U5): salurinn, innkoman, árásirnar,
Dagar uppi, fasaskipti og dauðinn sem molnar í grjóthrúgu.

Aðeins útlit. Viðbótin les stöðu Bossins (run.boss, árásarform í run.collision) og
breytir engu: engin trauma, ekkert ljós í lightmap, engin hljóð, ekkert run.rng.
Hún gerir EKKERT nema á hæð Nátttröllsins (biome.boss == "natttroll") utan
prufuherbergisins, og sýningarhlutinn aðeins meðan Nátttröllið er til.

Lög:
  bake_floor      hellisskúti tröllsins, bakaður einu sinni á run.floor_image:
                  beinahrúga og nagaðar leifar við einn vegg, bæli úr mosa og grjóti í
                  horni, grjóthrun í hornum, sprungur að miðju, stalaktítar á norðurvegg
                  og RIFA í loftinu (ljósari rák á gólfinu). Eldstæði, hlið, dyr og
                  hættu-tile halda nákvæmlega sínum pixlum.
  draw_floor      skuggar hnullunga sem stækka á leið niður; grjóthrúgan sem vex
                  meðan tröllið molnar
  draw_over       ryk úr lofti, steinvölur sem skoppa í innkomu, fallandi hnullungar,
                  rykmekkir, höggbylgjur, grjótflísar og steinskel sem brotnar af
  draw_emissive   ljósgeislinn í Dögum uppi og morgunljósið í dauðanum (með rykkornum),
                  neistar við vegg, hljóðbylgjur Öskurs
Í lok dauðans er grjóthrúgan bökuð á run.floor_image (kostar ekkert per ramma).

Hreyfing ræðst af uppsöfnuðum leiktíma (update, frýs í hit stop) og tíma Bossins;
hver áhrif eru lokuð formúla (aldur → staða). Slembi: eigin random.Random úr
run.ctx.seed og hæð (ALDREI run.rng). Myndir (rykhnoðrar, geislar, hnullungar) eru
búnar til einu sinni í cache; grjóthrúgan einu sinni per dauða.
"""

import math
import random

import pygame
from pygame.math import Vector2

from ..config import PALETTE, TILE
from ..entities.bosses import natttroll as troll
from ..entities.entity import shadow_surface_wh
from ..render.dither import quantize as _quantize
from ..sprites import EXTRA_SPRITES
from ..world.floor import T_FLOOR, T_WALL
from . import Addon
from ..core.pgcompat import fill_clipped  # V50: rect klipptur (X27)

# ══ Sjónrænir fastar ════════════════════════════════
SHOW_ORDER = 25                 # á eftir detail (20), á undan decals (30)
BOSS_ID = "natttroll"
SEED_SALT = 0x11A7_7201
SEED_MUL = 1000003
FLOOR_MUL = 7919
FX_MAX = 48                     # hámarksfjöldi virkra áhrifa (elsta víkur)


def _rgb(c):
    col = pygame.Color(c)
    return (col.r, col.g, col.b)


def _mix(a, b, t):
    return tuple(int(round(a[i] + (b[i] - a[i]) * t)) for i in range(3))


def _shade(a, k):
    return tuple(max(0, min(255, int(round(v * k)))) for v in a)


WHITE = (255, 255, 255)
DUST = _rgb(PALETTE["g"])
DUST_LIGHT = _rgb(PALETTE["s"])
DUST_DARK = _rgb(PALETTE["G"])
CREAM = _rgb(PALETTE["w"])
PALE_GOLD = _rgb(PALETTE["Y"])
GOLD = _rgb(PALETTE["y"])
ORANGE = _rgb(PALETTE["o"])
BONE = (217, 212, 195)
MOSS = (_rgb(PALETTE["E"]), _rgb(PALETTE["U"]), _rgb(PALETTE["u"]))
STRAW = _rgb(PALETTE["T"])
STONE = {"hi": (222, 226, 236), "lt": troll.DAYBREAK_COLOR, "md": _rgb(PALETTE["g"]),
         "dk": _rgb(PALETTE["G"]), "ol": _rgb(PALETTE["x"])}

# ── Salurinn (bakaður) ──
PROTECT_PAD_TILES = 2           # svæðið sem er bakað: salurinn + 2 tiles af vegg
KEEP_BRAZIER_PX = 26            # stórir hlutir ekki nær eldstæði en þetta
KEEP_DOOR_PX = 44               # ... né hliði
EMBLEM_R = 62                   # sólarmerkið í miðjunni (detail): sprungur enda hér
HALL_MUTE = 0.35                # bein og mosi blandast gólfinu (lágstemmt)
RIFT_FROM_CENTER = 92           # rifan liggur 92 px frá miðju, fjær hliðinu
RIFT_SPAN = (0.14, 0.86)        # hluti breiddar salarins
RIFT_TILT_PX = 18
RIFT_CORE = 0.16                # blanda gólfs og fölgulls í kjarna rákarinnar
RIFT_EDGE = 0.08
RIFT_MOTES = 26
FLOOR_CRACKS = 7
CRACK_STEP = (5, 9)
CRACK_DARK = 0.52               # margföldun gólflitar í sprungu
STALACTITES = (9, 13)
STALACTITE_LEN = (12, 20)
BONE_HEAP_RX, BONE_HEAP_RY = 15, 27
BONE_HEAP_BONES = 22
BONE_SCATTER = 9
NEST_RX, NEST_RY = 27, 17
NEST_STONES = 15
CORNER_RUBBLE = (5, 8)
SINGLE_ROCKS = 5

# ── Innkoma ──
INTRO_DUST_MS = (600, 2500)     # ryk fellur úr lofti meðan salurinn nötrar
INTRO_COLUMNS = 22
INTRO_COLUMN_MOTES = 3
INTRO_COLUMN_PERIOD = (520, 900)
INTRO_COLUMN_H = (40, 90)
INTRO_PEBBLES = 14              # völur sem skoppa á gólfinu kringum tröllið
INTRO_PEBBLE_R = (22, 58)
INTRO_PEBBLE_HOP_MS = 60
INTRO_PUFFS = 8                 # rykhnoðrar sem gjósa upp úr gólfinu
INTRO_PUFF_MS = 520
INTRO_GLINT = (_shade(DUST_LIGHT, 0.42), _shade(DUST_LIGHT, 0.26))   # ryk í daufri birtu

# ── Árásir ──
SLAM_RING_MS = 380
SLAM_DEBRIS = 10
SLAM_DUST = 8
SLAM_CEILING = 16
BOULDER_FALL_MS = 240           # steinninn sést falla síðustu 240 ms aðdragandans
BOULDER_FALL_H = 96
BOULDER_SHADOW = (6, 22)        # breidd skuggans (px) frá upphafi til lendingar
BOULDER_DEBRIS = 9
BOULDER_DUST = 5
CHARGE_DUST_EVERY_PX = 9.0
CHARGE_PEBBLE_EVERY = 3         # þriðji hver rykhnoðri fær völur með sér
WALL_SPARKS = 11
WALL_DEBRIS = 9
ROAR_WAVES = 3
ROAR_WAVE_GAP_MS = 130
ROAR_MS = 560
ROAR_R = (14, 112)
ROAR_DASH_DEG = (16, 10)        # boginn: 16° á, 10° af
ROAR_MOUTH_DY = -15             # munnurinn miðað við pos
PHASE_RING_MS = 620
PHASE_DEBRIS = 14
PHASE_CEILING = 34

# ── Dagar uppi og dauði ──
BEAM = {"daybreak": dict(wb=30, wt=18, h=150, slant=24, base=0.30, pool=(21, 6)),
        "dawn": dict(wb=54, wt=30, h=196, slant=24, base=0.42, pool=(34, 9))}
BEAM_FADE_IN_MS = 90
BEAM_LEVELS = 8                 # V12: þrep geislans (Bayer-dither, sami stíll og bjarminn)
BEAM_CORE = 0.9                 # V12: styrkur í miðju geislans (fellur sem 1 − e²)
BEAM_FADE_TOP = 0.35            # geislinn dofnar inn efstu 35 % hæðarinnar
BEAM_POOL = 0.55                # V12: ljóspollurinn á gólfinu (fellur sem 1 − d²)
BEAM_MOTES = 9
BEAM_MOTE_MS = (1400, 2600)
DAWN_LEVELS = ((0, 0.35), (220, 0.6), (520, 1.0), (2050, 0.6), (2300, 0.3))
SHED_FLAKES = 18
CRUMBLE_CHUNKS = (14, 10)       # tvær bylgjur steinbrota (við upphaf og miðju molnunar)
HEAP_SIZE = (56, 32)
HEAP_BOTTOM = (28, 27)          # fótapunktur trölls í hrúgumyndinni

# ── Áhrifa-eðlisfræði ──
GRAVITY = 420.0                 # px/s² (hæð z yfir gólfi)
FX_FADE_FROM = 0.72             # síðasti hluti líftíma: blikkar út (pixel art)
PUFF_ALPHA = (150, 100, 55)

# ══ Sprite-grid pakkans eru í sprites.py (kafli P11 í EXTRA_SPRITES) ══
GRIDS = {name: EXTRA_SPRITES[name]["grid"] for name in ("n_skull", "n_face")}
for _name, _grid in GRIDS.items():
    if any(len(row) != len(_grid[0]) for row in _grid):
        raise ValueError(f"ójafnar raðir í {_name}")

class _CappedCache(dict):
    """P26: dict með þaki. Ný færsla í fullt cache tæmir það fyrst; færslurnar eru
    hrein föll af lyklinum, svo þær verða til aftur eins (sama útkoma)."""

    def __init__(self, cap):
        super().__init__()
        self.cap = cap

    def __setitem__(self, key, value):
        if len(self) >= self.cap and key not in self:
            self.clear()
        super().__setitem__(key, value)


CACHE_MAX = 512                     # P26: þak á _cache (myndir)
_cache = _CappedCache(CACHE_MAX)
_alloc = [0]


def alloc_count():
    """Fjöldi mynda sem viðbótin hefur búið til (próf: stöðugt í stöðugu ástandi)."""
    return _alloc[0]


def _new_surface(size, alpha=True):
    _alloc[0] += 1
    if alpha:
        s = pygame.Surface(size, pygame.SRCALPHA)
        s.fill((0, 0, 0, 0))
    else:
        s = pygame.Surface(size)
        s.fill((0, 0, 0))
    return s


def show_seed(seed, floor_no):
    return ((int(seed) * SEED_MUL + int(floor_no) * FLOOR_MUL) ^ SEED_SALT) & 0xFFFFFFFFFFFF


# ══ Myndir í cache ══════════════════════════════════
def _grid_image(name, colors, mute=0.0, toward=None):
    key = ("grid", name, tuple(sorted(colors.items())), mute, toward)
    img = _cache.get(key)
    if img is None:
        grid = EXTRA_SPRITES[name]["grid"] if name in EXTRA_SPRITES else GRIDS[name]
        img = _new_surface((len(grid[0]), len(grid)))
        for y, row in enumerate(grid):
            for x, ch in enumerate(row):
                if ch == ".":
                    continue
                c = colors.get(ch) or _rgb(PALETTE[ch])
                if mute and toward is not None:
                    c = _mix(c, toward, mute)
                img.set_at((x, y), c)
        _cache[key] = img
    return img


def _puff(r, level, color):
    """Rykhnoðri: dithered diskur (jaðarinn annar hver pixill)."""
    key = ("puff", r, level, color)
    img = _cache.get(key)
    if img is None:
        img = _new_surface((2 * r + 1, 2 * r + 1))
        a = PUFF_ALPHA[level]
        for y in range(-r, r + 1):
            for x in range(-r, r + 1):
                d = math.hypot(x, y)
                if d > r:
                    continue
                if d > r * 0.6 and (x + y) % 2:
                    continue
                img.set_at((x + r, y + r), (*color, a))
        _cache[key] = img
    return img


def _beam(kind, k):
    """Ljósgeisli niður um rifuna (RGB, svartur grunnur, teiknað með ADD). Botnmiðjan er
    í (bx, h) í myndinni; skilar (mynd, bx, h).

    V12: einn stíll á geislum. Styrkurinn (geislinn, dofnun efst og ljóspollurinn) er
    samfelldur og settur í BEAM_LEVELS þrep með Bayer-dither (render.dither.quantize),
    eins og bjarminn; liturinn í þrepi i er PALE_GOLD × base · k · i / (BEAM_LEVELS − 1)."""
    key = ("beam", kind, round(k, 3))
    hit = _cache.get(key)
    if hit is not None:
        return hit
    p = BEAM[kind]
    wb, wt, h, slant = p["wb"], p["wt"], p["h"], p["slant"]
    prx, pry = p["pool"]
    bx = max(wb // 2, prx) + 1
    W = bx + slant + max(wb, wt) // 2 + 2
    H = h + pry + 1
    img = _new_surface((W, H), alpha=False)
    base = p["base"] * k
    top = BEAM_LEVELS - 1
    colors = [_shade(PALE_GOLD, base * i / top) for i in range(BEAM_LEVELS)]
    field = [[0.0] * W for _ in range(H)]          # styrkur 0..1 (1 = base)
    for y in range(h):
        frac = y / max(1, h - 1)                    # 0 efst, 1 við gólf
        width = wt + (wb - wt) * frac
        cx = bx + slant * (1.0 - frac)
        fade = min(1.0, frac / BEAM_FADE_TOP)
        row = field[y]
        for x in range(int(cx - width / 2) - 1, int(cx + width / 2) + 2):
            e = abs(x + 0.5 - cx) / max(1.0, width / 2)
            if e > 1.0 or not 0 <= x < W:
                continue
            row[x] = BEAM_CORE * (1.0 - e * e) * fade
    for y in range(-pry, pry + 1):
        for x in range(-prx, prx + 1):
            d = (x / prx) ** 2 + (y / pry) ** 2
            if d > 1.0:
                continue
            px, py = bx + x, h + y
            if 0 <= px < W and 0 <= py < H:
                field[py][px] += BEAM_POOL * (1.0 - d * d)
    for y in range(H):
        row = field[y]
        for x in range(W):
            v = row[x]
            if v > 0.0:
                i = _quantize(v, x, y, BEAM_LEVELS)
                if i:
                    img.set_at((x, y), colors[i])
    hit = (img, bx, h)
    _cache[key] = hit
    return hit


def _draw_boulder(surf, cx, cy, rx, ry, pal, rng, shadow=True):
    """Hnullungur í pixlum: ljós að ofan til vinstri, dökk útlína neðan og hægra megin."""
    bumps = [rng.uniform(-0.12, 0.12) for _ in range(8)]
    if shadow:
        for y in range(-ry, ry + 2):
            for x in range(-rx, rx + 2):
                if (x / (rx + 0.5)) ** 2 + (y / (ry + 0.5)) ** 2 <= 1.0:
                    px, py = cx + x + 1, cy + y + 2
                    c = surf.get_at((px, py)) if surf.get_rect().collidepoint(px, py) else None
                    if c is not None and c.a:
                        surf.set_at((px, py), (*_shade((c.r, c.g, c.b), 0.6), c.a))
    for y in range(-ry - 1, ry + 2):
        for x in range(-rx - 1, rx + 2):
            nx, ny = x / max(0.5, rx), y / max(0.5, ry)
            ang = math.atan2(ny, nx)
            r = 1.0 + bumps[int((ang + math.pi) / (2 * math.pi) * 8) % 8]
            d = math.hypot(nx, ny) / r
            px, py = cx + x, cy + y
            if not surf.get_rect().collidepoint(px, py):
                continue
            if d <= 1.0:
                light = -0.62 * nx - 0.78 * ny
                if d > 0.8 and (nx + ny) > 0.3:
                    col = pal["ol"]
                elif light > 0.5:
                    col = pal["hi"]
                elif light > 0.05:
                    col = pal["lt"]
                elif light > -0.45:
                    col = pal["md"]
                else:
                    col = pal["dk"]
                surf.set_at((px, py), col)


def _boulder_sprite(pal_key, pal, rx, ry, seed):
    key = ("boulder", pal_key, rx, ry, seed)
    img = _cache.get(key)
    if img is None:
        img = _new_surface((2 * rx + 4, 2 * ry + 5))
        _draw_boulder(img, rx + 1, ry + 1, rx, ry, pal, random.Random(seed), shadow=False)
        _cache[key] = img
    return img


def _line_px(x0, y0, x1, y1):
    """Pixlar línunnar (Bresenham)."""
    x0, y0, x1, y1 = int(round(x0)), int(round(y0)), int(round(x1)), int(round(y1))
    dx, dy = abs(x1 - x0), -abs(y1 - y0)
    sx, sy = (1 if x0 < x1 else -1), (1 if y0 < y1 else -1)
    err = dx + dy
    out = []
    while True:
        out.append((x0, y0))
        if x0 == x1 and y0 == y1:
            return out
        e2 = 2 * err
        if e2 >= dy:
            err += dy
            x0 += sx
        if e2 <= dx:
            err += dx
            y0 += sy


# ══ Bökun salarins ══════════════════════════════════
class _Lair:
    """Hellisskúti tröllsins, bakaður einu sinni á floor_image."""

    def __init__(self, run, surf):
        self.run = run
        self.surf = surf
        floor = run.floor
        self.floor = floor
        self.hall = hall = floor.boss_room
        ctx = run.ctx
        self.rng = random.Random(show_seed(ctx.seed, ctx.biome_index))
        biome = run.biome
        F = _rgb(biome.floor)
        F2 = _rgb(biome.floor2)
        W = _rgb(biome.wall)
        E = _rgb(biome.edge)
        self.F, self.F2, self.W, self.E = F, F2, W, E
        self.rock = {"hi": _mix(_mix(W, F, 0.3), WHITE, 0.16), "lt": _mix(W, F, 0.3),
                     "md": _mix(W, E, 0.5), "dk": E, "ol": _shade(E, 0.62)}
        self.bone = _mix(BONE, F, HALL_MUTE)
        self.bone_dk = _mix(_shade(BONE, 0.7), F, HALL_MUTE)
        self.bone_sh = _shade(F2, 0.62)
        self.bone_ol = _shade(F2, 0.42)
        T = TILE
        self.x0, self.y0 = hall.x * T, hall.y * T
        self.x1, self.y1 = (hall.x + hall.w) * T, (hall.y + hall.h) * T
        self.cx, self.cy = hall.center_px()
        pad = PROTECT_PAD_TILES
        self.region = pygame.Rect((hall.x - pad) * T, (hall.y - pad) * T,
                                  (hall.w + 2 * pad) * T, (hall.h + 2 * pad) * T
                                  ).clip(surf.get_rect())
        self.braziers = [((tx + 0.5) * T, (ty + 0.5) * T) for tx, ty in hall.braziers]
        self.brazier_tiles = set(hall.braziers)
        for b in getattr(run, "braziers", ()):
            tx, ty = floor.tile_at(b.pos)
            if hall.contains_tile(tx, ty):
                self.brazier_tiles.add((tx, ty))
                self.braziers.append((b.pos.x, b.pos.y))
        doors = [t for pair in hall.doors for t in pair]
        self.doors = [((tx + 0.5) * T, (ty + 0.5) * T) for tx, ty in doors]
        gx = sum(p[0] for p in self.doors) / len(self.doors) if self.doors else self.cx
        gy = sum(p[1] for p in self.doors) / len(self.doors) if self.doors else self.y1
        self.gate = (gx, gy)
        # fjærsti langveggur (rifan og bælið) og hliðarveggur beinanna
        if abs(gy - self.cy) * hall.w >= abs(gx - self.cx) * hall.h:
            self.far_north = gy >= self.cy
        else:
            self.far_north = True
        self.bone_west = gx >= self.cx

    # ── hjálparföll ──
    def tile(self, x, y):
        tx, ty = int(x // TILE), int(y // TILE)
        if not self.floor.in_bounds(tx, ty):
            return T_WALL
        return self.floor.tiles[ty][tx]

    def free(self, x, y, keep=0):
        if self.tile(x, y) != T_FLOOR:
            return False
        for bx, by in self.braziers:
            if (x - bx) ** 2 + (y - by) ** 2 < (KEEP_BRAZIER_PX + keep) ** 2:
                return False
        for dx, dy in self.doors:
            if (x - dx) ** 2 + (y - dy) ** 2 < (KEEP_DOOR_PX + keep) ** 2:
                return False
        return True

    def px(self, x, y, color):
        self.surf.fill(color, (int(x), int(y), 1, 1))

    def mul(self, x, y, k):
        x, y = int(x), int(y)
        if not self.region.collidepoint(x, y):
            return
        c = self.surf.get_at((x, y))
        self.surf.set_at((x, y), _shade((c.r, c.g, c.b), k))

    def tint(self, x, y, color, t):
        x, y = int(x), int(y)
        if not self.region.collidepoint(x, y):
            return
        c = self.surf.get_at((x, y))
        self.surf.set_at((x, y), _mix((c.r, c.g, c.b), color, t))

    # ── bökun ──
    def bake(self):
        surf = self.surf
        orig = surf.subsurface(self.region).copy()
        prev_clip = surf.get_clip()
        surf.set_clip(self.region)
        try:
            self.rift()
            self.cracks()
            self.stalactites()
            self.corner_rubble()
            self.single_rocks()
            self.nest()
            self.bone_heap()
        finally:
            surf.set_clip(prev_clip)
        self.restore(orig)

    def restore(self, orig):
        """Hættu-, dyra- og eldstæðatile og veggir (nema framhlið norðurveggjar)
        fá aftur upprunalega pixla."""
        hall = self.hall
        rx, ry = self.region.x, self.region.y
        T = TILE
        for ty in range(self.region.y // T, (self.region.bottom + T - 1) // T):
            for tx in range(self.region.x // T, (self.region.right + T - 1) // T):
                if not self.floor.in_bounds(tx, ty):
                    continue
                t = self.floor.tiles[ty][tx]
                keep = (tx, ty) in self.brazier_tiles
                if t == T_WALL:
                    face = ty == hall.y - 1 and hall.x <= tx < hall.x + hall.w
                    keep = keep or not face
                elif t != T_FLOOR:
                    keep = True
                if keep:
                    r = pygame.Rect(tx * T, ty * T, T, T).clip(self.region)
                    if r.w and r.h:
                        self.surf.blit(orig, r.topleft, r.move(-rx, -ry))

    def rift(self):
        """Rifa í loftinu: ljósari, örlítið hlykkjótt rák á gólfinu (þar kemur dagsljósið)."""
        rng = self.rng
        sign = -1 if self.far_north else 1
        y_mid = self.cy + sign * RIFT_FROM_CENTER
        xa = self.x0 + (self.x1 - self.x0) * RIFT_SPAN[0]
        xb = self.x0 + (self.x1 - self.x0) * RIFT_SPAN[1]
        core = _mix(self.F, PALE_GOLD, RIFT_CORE)
        edge = _mix(self.F, PALE_GOLD, RIFT_EDGE)
        wob = 0.0
        n = int(xb - xa)
        for i in range(n):
            x = xa + i
            u = i / max(1, n - 1)
            if i % 6 == 0:
                wob = max(-2.0, min(2.0, wob + rng.uniform(-1.0, 1.0)))
            y = y_mid + (u - 0.5) * RIFT_TILT_PX + wob
            half = 1 if 0.12 < u < 0.88 else 0
            for d in range(-half - 2, half + 3):
                yy = int(round(y)) + d
                if self.tile(x, yy) != T_FLOOR:
                    continue
                if abs(d) <= half:
                    self.tint(x, yy, PALE_GOLD, RIFT_CORE)
                elif (int(x) + yy) % 2 == 0:
                    self.tint(x, yy, PALE_GOLD, RIFT_EDGE)
        for _ in range(RIFT_MOTES):
            x = rng.uniform(xa, xb)
            y = y_mid + ((x - xa) / max(1, xb - xa) - 0.5) * RIFT_TILT_PX + rng.uniform(-7, 7)
            if self.tile(x, y) == T_FLOOR:
                self.px(x, y, core if rng.random() < 0.4 else edge)

    def cracks(self):
        """Stórar sprungur frá veggjum að miðju (enda við sólarmerkið)."""
        rng = self.rng
        dark = _shade(self.F2, CRACK_DARK)
        deep = _shade(self.F2, CRACK_DARK * 0.7)
        lip = _mix(self.F, self.W, 0.38)
        a0 = rng.uniform(0, math.tau)
        for i in range(FLOOR_CRACKS):
            a = a0 + math.tau * i / FLOOR_CRACKS + rng.uniform(-0.25, 0.25)
            # byrjar nálægt vegg í stefnunni a frá miðju
            ca, sa = math.cos(a), math.sin(a)
            tmax = min((self.x1 - 10 - self.cx) / ca if ca > 1e-6 else 1e9,
                       (self.x0 + 10 - self.cx) / ca if ca < -1e-6 else 1e9,
                       (self.y1 - 10 - self.cy) / sa if sa > 1e-6 else 1e9,
                       (self.y0 + 10 - self.cy) / sa if sa < -1e-6 else 1e9)
            x, y = self.cx + ca * tmax, self.cy + sa * tmax
            pts = [(x, y)]
            while True:
                tx, ty = self.cx - x, self.cy - y
                dist = math.hypot(tx, ty)
                if dist <= EMBLEM_R + 2:
                    break
                ang = math.atan2(ty, tx) + rng.uniform(-0.55, 0.55)
                step = min(rng.uniform(*CRACK_STEP), dist - EMBLEM_R)
                x, y = x + math.cos(ang) * step, y + math.sin(ang) * step
                pts.append((x, y))
                if len(pts) > 2 and rng.random() < 0.28:
                    ba = ang + rng.choice((-1, 1)) * rng.uniform(0.7, 1.3)
                    bl = rng.uniform(5, 11)
                    for (px, py) in _line_px(x, y, x + math.cos(ba) * bl, y + math.sin(ba) * bl):
                        if self.tile(px, py) == T_FLOOR:
                            self.px(px, py, dark)
            total = len(pts) - 1
            for k in range(total):
                (xa, ya), (xb, yb) = pts[k], pts[k + 1]
                thick = 2 if k < total * 0.55 else 1
                for (px, py) in _line_px(xa, ya, xb, yb):
                    if self.tile(px, py) != T_FLOOR:
                        continue
                    self.px(px, py, deep if thick == 2 else dark)
                    if thick == 2:
                        if self.tile(px + 1, py) == T_FLOOR:
                            self.px(px + 1, py, dark)
                    if self.tile(px, py + thick) == T_FLOOR and (px + py) % 3:
                        self.px(px, py + thick, lip)

    def stalactites(self):
        """Stalaktítar hanga af brún norðurveggjar og ná út yfir efstu raðir gólfsins;
        ljós vinstri brún, dökk hægri brún og útlína, skuggi á gólfinu."""
        rng = self.rng
        hall = self.hall
        ty = hall.y - 1
        r = self.rock
        hi = _mix(self.W, WHITE, 0.3)
        ol = _shade(self.E, 0.5)
        n = rng.randint(*STALACTITES)
        xs = []
        for _ in range(n * 6):
            if len(xs) >= n:
                break
            x = rng.uniform(self.x0 + 6, self.x1 - 6)
            if any(abs(x - q) < 14 for q in xs):
                continue
            tx = int(x // TILE)
            if self.floor.tiles[ty][tx] != T_WALL or self.tile(x, self.y0 + 2) != T_FLOOR:
                continue
            if any(abs(x - dx) < KEEP_DOOR_PX and abs(self.y0 - dy) < KEEP_DOOR_PX
                   for dx, dy in self.doors):
                continue
            if not all(self.free(x + d, self.y0 + 8) for d in (-6, 0, 6)):
                continue
            xs.append(x)
        top = ty * TILE + 6
        for x in xs:
            length = rng.randint(*STALACTITE_LEN)
            w = rng.randint(2, 3)
            x = int(x)
            shape = {}
            for i in range(length):
                half = max(0, int(math.ceil(w * (1.0 - i / length) ** 0.8)))
                if i == length - 1:
                    half = 0
                for d in range(-half, half + 1):
                    if d == -half:
                        col = hi
                    elif d == half and half > 0:
                        col = r["dk"]
                    else:
                        col = r["lt"] if i < length * 0.5 else r["md"]
                    shape[(x + d, top + i)] = col
            for (px, py) in list(shape):     # skuggi á gólfinu
                q = (px + 2, py + 3)
                if py >= self.y0 and q not in shape and self.tile(*q) == T_FLOOR:
                    self.mul(q[0], q[1], 0.7)
            for (px, py) in list(shape):     # útlína
                for q in ((px - 1, py), (px + 1, py), (px, py + 1)):
                    if q not in shape:
                        self.px(q[0], q[1], ol)
            for (px, py), col in shape.items():
                self.px(px, py, col)


    def _place(self, pts, keep):
        return [p for p in pts if self.free(p[0], p[1], keep)]

    def corner_rubble(self):
        """Grjóthrun í hornunum (ekki hornið þar sem bælið er)."""
        rng = self.rng
        corners = [(self.x0 + 14, self.y0 + 12), (self.x1 - 14, self.y0 + 12),
                   (self.x0 + 14, self.y1 - 12), (self.x1 - 14, self.y1 - 12)]
        nest = self.nest_center()
        for (cx, cy) in corners:
            if math.hypot(cx - nest[0], cy - nest[1]) < 60:
                continue
            stones = []
            for _ in range(rng.randint(*CORNER_RUBBLE)):
                x = cx + rng.uniform(-13, 13)
                y = cy + rng.uniform(-9, 9)
                rx = rng.randint(2, 6)
                stones.append((y, x, rx))
            stones.sort()
            for y, x, rx in stones:
                if self.free(x, y, rx):
                    _draw_boulder(self.surf, int(x), int(y), rx, max(2, int(rx * 0.75)),
                                  self.rock, rng)

    def single_rocks(self):
        rng = self.rng
        placed = 0
        for _ in range(SINGLE_ROCKS * 6):
            if placed >= SINGLE_ROCKS:
                break
            side = rng.randrange(4)
            if side == 0:
                x, y = rng.uniform(self.x0 + 8, self.x1 - 8), self.y0 + rng.uniform(6, 14)
            elif side == 1:
                x, y = rng.uniform(self.x0 + 8, self.x1 - 8), self.y1 - rng.uniform(6, 12)
            elif side == 2:
                x, y = self.x0 + rng.uniform(6, 14), rng.uniform(self.y0 + 8, self.y1 - 8)
            else:
                x, y = self.x1 - rng.uniform(6, 14), rng.uniform(self.y0 + 8, self.y1 - 8)
            rx = rng.randint(3, 5)
            if self.free(x, y, rx + 4) and math.hypot(x - self.cx, y - self.cy) > EMBLEM_R + 10:
                _draw_boulder(self.surf, int(x), int(y), rx, max(2, rx - 1), self.rock, rng)
                placed += 1
                for _ in range(3):
                    px, py = x + rng.uniform(-rx - 4, rx + 4), y + rng.uniform(-2, rx + 2)
                    if self.free(px, py):
                        self.px(px, py, self.rock["md"])

    def nest_center(self):
        x = self.x1 - NEST_RX - 8 if self.bone_west else self.x0 + NEST_RX + 8
        y = self.y0 + NEST_RY + 6 if self.far_north else self.y1 - NEST_RY - 6
        return x, y

    def nest(self):
        """Bæli tröllsins: hringur af grjóti, mosi og strá, dæld í miðjunni."""
        rng = self.rng
        cx, cy = self.nest_center()
        rx, ry = NEST_RX, NEST_RY
        hollow = _shade(self.F2, 0.55)
        moss = [_mix(c, self.F, HALL_MUTE) for c in MOSS]
        straw = _mix(STRAW, self.F, HALL_MUTE)
        for y in range(-ry, ry + 1):
            for x in range(-rx, rx + 1):
                d = (x / rx) ** 2 + (y / ry) ** 2
                px, py = cx + x, cy + y
                if d > 1.0 or not self.free(px, py, -KEEP_BRAZIER_PX + 4):
                    continue
                if d < 0.28:
                    if d > 0.2 and (x + y) % 2:
                        continue
                    self.px(px, py, hollow)
                elif d < 0.95:
                    n = (math.sin(px * 0.9) + math.cos(py * 1.3) + rng.uniform(-0.6, 0.6))
                    if n > 0.6:
                        self.px(px, py, moss[2])
                    elif n > -0.4:
                        self.px(px, py, moss[1])
                    elif (x + y) % 2 == 0:
                        self.px(px, py, moss[0])
        for _ in range(14):
            a = rng.uniform(0, math.tau)
            d = rng.uniform(0.25, 0.7)
            x, y = cx + math.cos(a) * rx * d, cy + math.sin(a) * ry * d
            b = a + rng.uniform(-1.2, 1.2)
            for (px, py) in _line_px(x, y, x + math.cos(b) * 5, y + math.sin(b) * 2):
                if self.free(px, py, -KEEP_BRAZIER_PX + 4):
                    self.px(px, py, straw)
        stones = []
        for i in range(NEST_STONES):
            a = math.tau * i / NEST_STONES + rng.uniform(-0.12, 0.12)
            x = cx + math.cos(a) * rx * rng.uniform(0.92, 1.08)
            y = cy + math.sin(a) * ry * rng.uniform(0.92, 1.08)
            stones.append((y, x, rng.randint(3, 5)))
        stones.sort()
        for y, x, r in stones:
            if self.free(x, y, r):
                _draw_boulder(self.surf, int(x), int(y), r, max(2, r - 1), self.rock, rng)
                if rng.random() < 0.45:
                    self.px(x - 1, y - r + 1, moss[2])
                    self.px(x, y - r + 1, moss[1])

    def _shape_px(self, pts, body, under, outline):
        """Teiknar pixlamengi með dökkri útlínu og skuggahlið (neðri brún)."""
        s = set(pts)
        for (x, y) in s:
            for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1), (1, 1)):
                q = (x + dx, y + dy)
                if q not in s and self.free(q[0], q[1], -KEEP_BRAZIER_PX + 2):
                    self.px(q[0], q[1], outline)
        for (x, y) in s:
            if self.free(x, y, -KEEP_BRAZIER_PX + 2):
                self.px(x, y, under if (x, y + 1) not in s else body)

    def _bone(self, x0, y0, x1, y1):
        """Bein: skaft með hnúðum á endum, dökk útlína."""
        pts = _line_px(x0, y0, x1, y1)
        s = set(pts)
        for (ex, ey) in (pts[0], pts[-1]):
            for dx, dy in ((0, -1), (1, 0), (-1, 0), (0, 1)):
                s.add((ex + dx, ey + dy))
        self._shape_px(s, self.bone, self.bone_dk, self.bone_ol)

    def _rib(self, cx, cy, r, flip):
        """Rifbein: hryggur og bognir rifbeinsbogar."""
        s = set(_line_px(cx - r - 1, cy, cx + r + 1, cy))
        for i in range(-r + 1, r, 2):
            for k in range(0, 5):
                y = cy + (k if not flip else -k)
                x = cx + i + (k // 2 if i > 0 else -(k // 2))
                s.add((x, y))
        self._shape_px(s, self.bone, self.bone_dk, self.bone_ol)

    def _stamp(self, img, x, y):
        """Grid-mynd með útlínu (bökun)."""
        w, h = img.get_size()
        opaque = {(i, j) for j in range(h) for i in range(w) if img.get_at((i, j)).a}
        for (i, j) in opaque:
            for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                q = (i + dx, j + dy)
                if q not in opaque and self.free(x + q[0], y + q[1], -KEEP_BRAZIER_PX + 2):
                    self.px(x + q[0], y + q[1], self.bone_ol)
        for (i, j) in opaque:
            if self.free(x + i, y + j, -KEEP_BRAZIER_PX + 2):
                c = img.get_at((i, j))
                self.px(x + i, y + j, (c.r, c.g, c.b))

    def bone_heap(self):
        """Beinahrúga og nagaðar leifar upp við hliðarvegg (fjær hliðinu)."""
        rng = self.rng
        cx = self.x0 + BONE_HEAP_RX - 1 if self.bone_west else self.x1 - BONE_HEAP_RX + 1
        cy = self.cy + rng.uniform(-6, 6)
        rx, ry = BONE_HEAP_RX, BONE_HEAP_RY
        for y in range(-ry - 2, ry + 3):
            for x in range(-rx - 2, rx + 3):
                d = (x / (rx + 2)) ** 2 + (y / (ry + 2)) ** 2
                if d <= 1.0 and self.free(cx + x, cy + y, -KEEP_BRAZIER_PX + 2):
                    if d < 0.6 or (x + y) % 2:
                        self.mul(cx + x, cy + y, 0.62 if d < 0.6 else 0.8)
        items = []
        for _ in range(BONE_HEAP_BONES):
            a = rng.uniform(0, math.tau)
            d = math.sqrt(rng.random()) * 0.85
            x, y = cx + math.cos(a) * rx * d, cy + math.sin(a) * ry * d
            items.append((y, 0, "bone", x, rng.uniform(0, math.pi), rng.randint(6, 11)))
        for _ in range(2):
            items.append((cy + rng.uniform(-ry * 0.5, ry * 0.5), 1, "rib",
                          cx + rng.uniform(-rx * 0.3, rx * 0.3), 0, rng.random() < 0.5))
        for k in range(3):
            items.append((cy + (k - 1) * ry * 0.55 + rng.uniform(-3, 3), 2, "skull",
                          cx + rng.uniform(-rx * 0.4, rx * 0.4), 0, rng.random() < 0.5))
        items.sort(key=lambda t: (t[0], t[1]))
        skull_cols = {"w": self.bone, "t": self.bone_dk, "T": _shade(self.bone_dk, 0.8),
                      "N": self.bone_ol}
        for y, _, kind, x, ang, ln in items:
            if not self.free(x, y, -KEEP_BRAZIER_PX + 6):
                continue
            if kind == "bone":
                dx, dy = math.cos(ang) * ln / 2, math.sin(ang) * ln / 2
                self._bone(x - dx, y - dy, x + dx, y + dy)
            elif kind == "rib":
                self._rib(int(x), int(y), 4, ln)
            else:
                img = _grid_image("n_skull", skull_cols)
                if ln:
                    img = pygame.transform.flip(img, True, False)
                self._stamp(img, int(x) - img.get_width() // 2, int(y) - img.get_height() // 2)
        # nagaðar leifar á víð og dreif út frá hrúgunni
        for _ in range(BONE_SCATTER):
            a = rng.uniform(-1.2, 1.2) + (0 if self.bone_west else math.pi)
            d = rng.uniform(rx + 6, rx + 40)
            x, y = cx + math.cos(a) * d, cy + math.sin(a) * d * 1.3
            if not self.free(x, y, -KEEP_BRAZIER_PX + 6):
                continue
            ang = rng.uniform(0, math.pi)
            ln = rng.randint(4, 7)
            self._bone(x, y, x + math.cos(ang) * ln, y + math.sin(ang) * ln)


# ══ Áhrif (lokaðar formúlur) ════════════════════════
class _Fx:
    __slots__ = ("kind", "x", "y", "t0", "life", "parts", "p")

    def __init__(self, kind, x, y, t0, life, parts=(), p=None):
        self.kind = kind
        self.x = float(x)
        self.y = float(y)
        self.t0 = t0
        self.life = float(life)
        self.parts = parts
        self.p = p or {}


def _blink_out(u, s_ms):
    """Síðasti hluti líftímans: blikkar (annar hver 60 ms rammi) í stað fade."""
    return u >= FX_FADE_FROM and int(s_ms // 60) % 2 == 1


# ══ Viðbótin ═══════════════════════════════════════
class ShowNatttroll(Addon):
    """Nátttröllið sem atriði (P11): aðeins teikning; les stöðu Bossins."""
    order = SHOW_ORDER

    def __init__(self, run):
        super().__init__(run)
        self.baked = False          # salurinn bakaður á þessa hæð
        self._reset()

    # ── líftími ──
    def _reset(self):
        self.active = False
        self.t = 0.0                # uppsafnaður leiktími (ms)
        self.effects = []
        self.boss = None
        self._prev = None
        self._seen = {}
        self._charge_from = None
        self._charge_acc = 0.0
        self._charge_n = 0
        self.beam_t0 = None
        self.death = None           # dict(pos, heap) meðan tröllið deyr
        self._crumble_waves = 0
        self.heap_baked = None      # (x, y) þar sem grjóthrúgan var bökuð
        self.rng = random.Random(0)
        self._columns = ()
        self._pebbles = ()
        self._puffs = ()
        self.bake_count = 0

    def floor_ok(self):
        run = self.run
        if getattr(run, "test_room", False) or run.floor is None \
                or run.floor.boss_room is None:
            return False
        fn = getattr(run, "floor_boss", None)           # ── V34 ──
        if callable(fn):
            return fn() == BOSS_ID
        biome = getattr(run.ctx, "biome", None)
        return getattr(biome, "boss", None) == BOSS_ID

    def bake_floor(self, surf):
        self.baked = False
        if surf is None or not self.floor_ok():
            return
        _Lair(self.run, surf).bake()
        self.baked = True
        self.bake_count += 1

    def on_floor(self):
        baked = self.baked
        count = self.bake_count
        self._reset()
        self.baked = baked
        self.bake_count = count
        if not self.floor_ok():
            return
        self.active = True
        run = self.run
        ctx = run.ctx
        self.rng = random.Random(show_seed(ctx.seed, ctx.biome_index) ^ 0x5EED)
        rng = random.Random(show_seed(ctx.seed, ctx.biome_index) ^ 0x1D)
        hall = run.floor.boss_room
        x0, y0 = hall.x * TILE, hall.y * TILE
        w, h = hall.w * TILE, hall.h * TILE
        self._columns = tuple(
            (x0 + rng.uniform(12, w - 12), y0 + rng.uniform(16, h - 10),
             rng.uniform(*INTRO_COLUMN_PERIOD), rng.uniform(0, 1000),
             rng.uniform(*INTRO_COLUMN_H), rng.choice((-1, 0, 1)))
            for _ in range(INTRO_COLUMNS))
        self._pebbles = tuple(
            (math.cos(a) * d, math.sin(a) * d * 0.6 + 14, rng.randrange(4), rng.random() < 0.5)
            for a, d in ((rng.uniform(0, math.tau), rng.uniform(*INTRO_PEBBLE_R))
                         for _ in range(INTRO_PEBBLES)))
        self._puffs = tuple(
            (rng.uniform(-70, 70), rng.uniform(-30, 50) + 14,
             rng.uniform(INTRO_DUST_MS[0], INTRO_DUST_MS[1] - INTRO_PUFF_MS))
            for _ in range(INTRO_PUFFS))

    # ── uppfærsla (aðeins lestur á stöðu leiksins) ──
    def update(self, dt):
        if not self.active:
            return
        self.t += dt * 1000.0
        if self.effects:
            t = self.t
            self.effects = [e for e in self.effects if t - e.t0 < e.life]
        boss = self._track()
        if boss is None:
            return
        self._watch(boss)

    def _track(self):
        b = getattr(self.run, "boss", None)
        if b is not None and b is not self.boss and b.alive \
                and getattr(b, "boss_id", None) == BOSS_ID:
            self.boss = b
            self._prev = None
            self._seen = {}
            self.beam_t0 = None
            self.death = None
            self._crumble_waves = 0
        return self.boss

    def _watch(self, boss):
        st = (boss.fsm.state, boss.pattern, boss.phase, bool(boss.daybreak), bool(boss.dead))
        prev = self._prev
        state, pattern, phase, daybreak, dead = st
        if prev is not None:
            pstate, ppattern, pphase, pday, pdead = prev
            if dead and not pdead:
                self._on_death(boss)
            if not dead:
                if phase > pphase:
                    self._on_phase(boss)
                if daybreak and not pday:
                    self.beam_t0 = self.t
                if pday and not daybreak:
                    self._shed_stone(boss)
                if pstate == "telegraph" and state == "active":
                    if pattern == "roar":
                        self._on_roar(boss)
                    elif pattern == "slam":
                        self._feet_dust(boss, 4)
                if ppattern == "charge" and pstate == "active" and state != "active":
                    self._on_charge_end(boss)
        elif dead:
            self._on_death(boss)
        if daybreak and self.beam_t0 is None:
            self.beam_t0 = self.t
        if not daybreak:
            self.beam_t0 = None
        if not dead and state == "active" and pattern == "charge":
            self._charge_trail(boss)
        else:
            self._charge_from = None
        self._watch_attacks(boss)
        if dead:
            self._watch_death(boss)
        self._prev = st

    def _watch_attacks(self, boss):
        attacks = getattr(self.run.collision, "attacks", None)
        seen = self._seen
        if not attacks:
            if seen:
                seen.clear()
            return
        live = {}
        for a in attacks:
            if a.source is not boss or a.shape != "circle":
                continue
            key = id(a)
            if seen.get(key) is a:
                live[key] = a
            elif a.phase == "active":
                live[key] = a
                if a.radius < 30:
                    self._on_boulder(a.center, a.radius)
                else:
                    self._on_slam(a.center, a.radius)
        self._seen = live

    # ── kveikjur áhrifa ──
    def _add(self, fx):
        if len(self.effects) >= FX_MAX:
            self.effects.pop(0)
        self.effects.append(fx)
        return fx

    def _debris(self, x, y, n, pal, speed=(30, 80), up=(50, 120), size=(1, 2), life=700,
                spread=0.0, origin=None):
        rng = self.rng
        parts = []
        cols = (pal["hi"], pal["lt"], pal["md"], pal["dk"])
        for _ in range(n):
            a = rng.uniform(0, math.tau)
            v = rng.uniform(*speed)
            ox = oy = oz = 0.0
            if origin is not None:
                ox = rng.uniform(-origin[0], origin[0])
                oy = rng.uniform(0, origin[1])
                oz = rng.uniform(0, origin[2])
            parts.append((math.cos(a) * v, math.sin(a) * v * 0.6, rng.uniform(*up),
                          rng.randint(*size), cols[rng.randrange(len(cols))], ox, oy, oz))
        return self._add(_Fx("debris", x, y, self.t, life, parts))

    def _dust(self, x, y, n, r=(2, 4), dist=(4, 20), rise=(3, 10), grow=(1, 4), life=560,
              color=DUST, ring=False):
        rng = self.rng
        parts = []
        for i in range(n):
            a = (math.tau * i / n + rng.uniform(-0.3, 0.3)) if ring else rng.uniform(0, math.tau)
            d = rng.uniform(*dist)
            parts.append((math.cos(a) * d, math.sin(a) * d * 0.6, rng.uniform(*rise),
                           rng.randint(*r), rng.randint(*grow), rng.uniform(0, 0.15)))
        return self._add(_Fx("dust", x, y, self.t, life, parts, dict(color=color)))

    def _ring(self, x, y, r0, r1, life, color=DUST_LIGHT, width=2):
        return self._add(_Fx("ring", x, y, self.t, life, (), dict(r0=r0, r1=r1, color=color,
                                                                   width=width)))

    def _ceiling(self, x, y, n, spread=50, life=900):
        rng = self.rng
        parts = tuple((rng.uniform(-spread, spread), rng.uniform(-spread * 0.6, spread * 0.6),
                       rng.uniform(0, 0.4), rng.uniform(50, 110), rng.uniform(40, 80),
                       rng.random() < 0.3) for _ in range(n))
        return self._add(_Fx("ceiling", x, y, self.t, life, parts))

    def _feet(self, boss):
        return boss.pos.x, boss.pos.y + boss.radius

    def _feet_dust(self, boss, n):
        fx, fy = self._feet(boss)
        self._dust(fx, fy - 2, n, r=(2, 4), dist=(10, 22), rise=(1, 4), ring=True, life=420)

    def _on_slam(self, center, radius):
        x, y = center.x, center.y
        self._ring(x, y, 6, radius + 14, SLAM_RING_MS, DUST_LIGHT, 2)
        self._ring(x, y, 3, radius * 0.6, SLAM_RING_MS + 120, DUST, 1)
        self._debris(x, y, SLAM_DEBRIS, self._rock_pal(), speed=(40, 110), up=(70, 150),
                     size=(1, 2), life=760)
        self._dust(x, y, SLAM_DUST, r=(3, 5), dist=(radius * 0.4, radius * 0.9), rise=(4, 10),
                   ring=True, life=640)
        self._ceiling(x, y, SLAM_CEILING, spread=radius + 20, life=1100)

    def _on_boulder(self, center, radius):
        x, y = center.x, center.y
        self._ring(x, y, 3, radius + 4, 260, DUST_LIGHT, 1)
        self._debris(x, y, BOULDER_DEBRIS, self._rock_pal(), speed=(30, 90), up=(60, 130),
                     size=(1, 3), life=680)
        self._dust(x, y, BOULDER_DUST, r=(2, 4), dist=(3, 12), rise=(3, 8), life=520)

    def _on_phase(self, boss):
        fx, fy = self._feet(boss)
        self._ring(fx, fy, 10, 120, PHASE_RING_MS, DUST_LIGHT, 2)
        self._ring(fx, fy, 6, 80, PHASE_RING_MS + 160, DUST, 1)
        self._debris(fx, fy, PHASE_DEBRIS, self._rock_pal(), speed=(50, 130), up=(80, 170),
                     size=(1, 3), life=820)
        self._dust(fx, fy, 10, r=(3, 6), dist=(14, 40), rise=(4, 12), ring=True, life=700)
        self._ceiling(fx, fy - 10, PHASE_CEILING, spread=140, life=1300)

    def _on_roar(self, boss):
        mx, my = boss.pos.x, boss.pos.y + ROAR_MOUTH_DY
        self._add(_Fx("arcs", mx, my, self.t, ROAR_MS + ROAR_WAVE_GAP_MS * (ROAR_WAVES - 1),
                      (), dict(phase0=self.rng.uniform(0, 360))))
        fx, fy = self._feet(boss)
        self._dust(fx, fy - 2, 12, r=(3, 5), dist=(26, 56), rise=(2, 8), grow=(2, 5),
                   ring=True, life=700, color=DUST)
        self._ceiling(fx, fy - 20, 18, spread=90, life=1000)

    def _charge_trail(self, boss):
        fx, fy = self._feet(boss)
        cur = Vector2(fx, fy)
        if self._charge_from is None:
            self._charge_from = cur
            self._charge_acc = 0.0
            return
        self._charge_acc += (cur - self._charge_from).length()
        self._charge_from = cur
        d = Vector2(boss.charge_dir)
        while self._charge_acc >= CHARGE_DUST_EVERY_PX:
            self._charge_acc -= CHARGE_DUST_EVERY_PX
            self._charge_n += 1
            back = cur - d * 10
            self._dust(back.x, back.y - 2, 2, r=(3, 5), dist=(2, 8), rise=(2, 6), grow=(2, 4),
                       life=520)
            if self._charge_n % CHARGE_PEBBLE_EVERY == 0:
                self._debris(back.x, back.y, 3, self._rock_pal(), speed=(15, 45), up=(30, 70),
                             size=(1, 2), life=520)

    def _on_charge_end(self, boss):
        d = Vector2(boss.charge_dir)
        if d.length_squared() <= 1e-9:
            return
        d = d.normalize()
        front = boss.pos + d * (boss.radius + 3)
        floor = self.run.floor
        tx, ty = floor.tile_at(front + d * 4)
        if not floor.is_wall(tx, ty):
            return                                  # áhlaupið rann út án veggjar
        self._add(_Fx("sparks", front.x, front.y - 8, self.t, 360,
                      self._spark_parts(d), dict()))
        self._debris(front.x, front.y, WALL_DEBRIS, self._rock_pal(), speed=(40, 110),
                     up=(60, 140), size=(1, 3), life=760)
        self._dust(front.x, front.y - 4, 6, r=(3, 6), dist=(4, 16), rise=(4, 12), life=640)
        self._ceiling(front.x, front.y - 6, 14, spread=40, life=1000)

    def _spark_parts(self, d):
        rng = self.rng
        base = math.atan2(-d.y, -d.x)
        parts = []
        for _ in range(WALL_SPARKS):
            a = base + rng.uniform(-1.2, 1.2)
            v = rng.uniform(70, 160)
            parts.append((math.cos(a) * v, math.sin(a) * v - 30, rng.randint(2, 3),
                          GOLD if rng.random() < 0.5 else ORANGE))
        return tuple(parts)

    def _shed_stone(self, boss):
        """Steinskelin brotnar af í flísum þegar Dagar uppi líða hjá."""
        fx, fy = self._feet(boss)
        self._debris(fx, fy, SHED_FLAKES, STONE, speed=(25, 75), up=(40, 100), size=(1, 2),
                     life=760, origin=(16, 0, 34))
        self._dust(fx, fy - 6, 5, r=(3, 5), dist=(4, 18), rise=(6, 14), color=DUST_LIGHT,
                   life=560)

    def _rock_pal(self):
        biome = self.run.biome
        W, E, F = _rgb(biome.wall), _rgb(biome.edge), _rgb(biome.floor)
        return {"hi": _mix(W, WHITE, 0.35), "lt": _mix(W, WHITE, 0.12),
                "md": _mix(W, E, 0.5), "dk": E, "ol": _shade(E, 0.6)}

    # ── dauðinn ──
    def _on_death(self, boss):
        pos = Vector2(boss.pos)
        rng = random.Random(show_seed(self.run.ctx.seed, 0xDEAD) ^ int(pos.x) * 31
                            ^ int(pos.y) * 17)
        self.death = dict(pos=pos, r=boss.radius, heap=self._build_heap(rng))
        self._crumble_waves = 0
        self._feet_dust(boss, 8)

    def _build_heap(self, rng):
        """Grjóthrúgan sem tröllið molnar í (einu sinni per dauða)."""
        w, h = HEAP_SIZE
        bx, by = HEAP_BOTTOM
        img = _new_surface((w, h))
        for y in range(-6, 7):
            for x in range(-24, 25):
                if (x / 24.5) ** 2 + (y / 6.5) ** 2 <= 1.0 and ((x + y) % 2 == 0 or abs(x) < 18):
                    img.set_at((bx + x, by - 1 + y), (12, 12, 18, 120))
        stones = []
        for i in range(16):
            a = rng.uniform(math.pi, math.tau) if i < 10 else rng.uniform(0, math.tau)
            d = rng.uniform(0, 1) ** 0.7
            x = bx + math.cos(a) * 19 * d
            y = by - 4 + math.sin(a) * 11 * d
            r = rng.randint(4, 7) if i < 6 else rng.randint(2, 4)
            stones.append((y + r * 0.3, x, r))
        stones.sort()
        moss = MOSS
        for y, x, r in stones:
            _draw_boulder(img, int(x), int(y), r, max(2, int(r * 0.8)), STONE, rng)
            if rng.random() < 0.3:
                img.set_at((int(x) - 1, int(y) - r + 1), moss[2])
                img.set_at((int(x), int(y) - r + 1), moss[1])
        face = _grid_image("n_face", {"s": STONE["hi"], "g": STONE["lt"], "G": STONE["md"],
                                      "x": STONE["ol"], "K": STONE["dk"]})
        img.blit(face, (bx - face.get_width() // 2 + rng.randint(-4, 4), by - 23))
        for _ in range(10):
            x = bx + rng.uniform(-24, 24)
            y = by + rng.uniform(-2, 3)
            img.fill(STONE[rng.choice(("md", "lt", "dk"))], (int(x), int(y), 1, 1))
        return img

    def _watch_death(self, boss):
        d = self.death
        if d is None:
            return
        u = boss.crumble_fraction()
        fx, fy = d["pos"].x, d["pos"].y + d["r"]
        if self._crumble_waves < len(CRUMBLE_CHUNKS) and u > 0.0 \
                and u >= 0.5 * self._crumble_waves:
            n = CRUMBLE_CHUNKS[self._crumble_waves]
            self._crumble_waves += 1
            self._debris(fx, fy, n, STONE, speed=(10, 50), up=(10, 50), size=(2, 3),
                         life=820, origin=(14, 0, 36 - 14 * self._crumble_waves))
            self._dust(fx, fy - 4, 8, r=(3, 6), dist=(6, 26), rise=(6, 16), grow=(2, 5),
                       color=DUST_LIGHT, life=760)
        if not boss.alive:
            self._bake_heap()
            self.boss = None

    def _bake_heap(self):
        d = self.death
        self.death = None
        run = self.run
        img = run.floor_image
        if d is None or img is None:
            return
        heap = d["heap"]
        x = int(round(d["pos"].x)) - HEAP_BOTTOM[0]
        y = int(round(d["pos"].y + d["r"])) - HEAP_BOTTOM[1]
        rect = pygame.Rect(x, y, heap.get_width(), heap.get_height()).clip(img.get_rect())
        if rect.w <= 0 or rect.h <= 0:
            return
        orig = img.subsurface(rect).copy()
        img.blit(heap, (x, y))
        floor = run.floor
        hall = floor.boss_room
        keep = set(hall.braziers) if hall is not None else set()
        for b in getattr(run, "braziers", ()):
            keep.add(floor.tile_at(b.pos))
        T = TILE
        for ty in range(rect.y // T, (rect.bottom - 1) // T + 1):
            for tx in range(rect.x // T, (rect.right - 1) // T + 1):
                if floor.in_bounds(tx, ty) and floor.tiles[ty][tx] == T_FLOOR \
                        and (tx, ty) not in keep:
                    continue
                r = pygame.Rect(tx * T, ty * T, T, T).clip(rect)
                if r.w and r.h:
                    img.blit(orig, r.topleft, r.move(-rect.x, -rect.y))
        self.heap_baked = (d["pos"].x, d["pos"].y)

    # ── teikning ──
    def _vis(self, x, y):
        run = self.run
        if getattr(run, "see_all", False):
            return True
        return (int(x // TILE), int(y // TILE)) in run.visible

    def _boss_shown(self):
        b = self.boss
        return b is not None and b.seen()

    def draw_floor(self, surf, cam, alpha):
        if not self.active or self.boss is None:
            return
        boss = self.boss
        ox, oy = cam
        if not boss.dead:
            self._draw_boulder_shadows(surf, cam, boss)
        d = self.death
        if d is not None and self._boss_shown():
            u = boss.crumble_fraction()
            if u > 0:
                heap = d["heap"]
                hw, hh = heap.get_size()
                q = min(4, int(u * 4) + 1) / 4.0
                vis = max(1, int(round(hh * q)))
                x = int(round(d["pos"].x)) - HEAP_BOTTOM[0] - ox
                y = int(round(d["pos"].y + d["r"])) - HEAP_BOTTOM[1] - oy
                surf.blit(heap, (x, y + hh - vis), (0, hh - vis, hw, vis))

    def _draw_boulder_shadows(self, surf, cam, boss):
        attacks = getattr(self.run.collision, "attacks", None)
        if not attacks:
            return
        ox, oy = cam
        for a in attacks:
            if a.source is not boss or a.shape != "circle" or a.radius >= 30 \
                    or a.phase != "telegraph":
                continue
            if not self._vis(a.center.x, a.center.y):
                continue
            u = min(1.0, a.time_ms / max(1.0, a.telegraph_ms))
            w = int(BOULDER_SHADOW[0] + (BOULDER_SHADOW[1] - BOULDER_SHADOW[0]) * u) // 2 * 2
            sh = shadow_surface_wh(w, max(2, w // 2 - 1))
            surf.blit(sh, (int(a.center.x) - ox - sh.get_width() // 2,
                           int(a.center.y) - oy - sh.get_height() // 2))

    def draw_over(self, surf, cam, alpha):
        if not self.active:
            return
        boss = self.boss
        if boss is not None and not boss.dead:
            t = boss.intro_ms()
            if t is not None and self._boss_shown():
                self._draw_intro(surf, cam, boss, t)
            self._draw_falling(surf, cam, boss)
        for e in self.effects:
            if e.kind in ("debris", "dust", "ring", "ceiling") and self._vis(e.x, e.y):
                getattr(self, "_fx_" + e.kind)(surf, cam, e)

    def draw_emissive(self, surf, cam, alpha):
        if not self.active:
            return
        boss = self.boss
        if boss is not None and self._boss_shown():
            if boss.dead and self.death is not None:
                self._draw_dawn(surf, cam, boss)
            elif boss.daybreak and self.beam_t0 is not None:
                k = 0.5 if self.t - self.beam_t0 < BEAM_FADE_IN_MS else 1.0
                self._draw_beam(surf, cam, "daybreak", k, boss.pos, boss.radius)
            else:
                t = boss.intro_ms()
                if t is not None and INTRO_DUST_MS[0] <= t < INTRO_DUST_MS[1]:
                    self._draw_intro_glints(surf, cam, t)
        for e in self.effects:
            if e.kind in ("sparks", "arcs") and self._vis(e.x, e.y):
                getattr(self, "_fx_" + e.kind)(surf, cam, e)

    # ── innkoman ──
    def _draw_intro_glints(self, surf, cam, t):
        """Rykið sem fellur grípur daufa birtu (emissive), svo það sést í myrkrinu."""
        ox, oy = cam
        for (cx, cy, period, phase, height, drift) in self._columns:
            if not self._vis(cx, cy):
                continue
            for k in range(INTRO_COLUMN_MOTES):
                u = ((t + phase + k * period / INTRO_COLUMN_MOTES) % period) / period
                z = height * (1.0 - u * u)
                x = int(cx + drift * u * 3 + (k - 1)) - ox
                y = int(cy - z) - oy
                fill_clipped(surf, INTRO_GLINT[min(k, 1)], (x, y, 1, 2 if k == 0 else 1))

    def _draw_intro(self, surf, cam, boss, t):
        ox, oy = cam
        if INTRO_DUST_MS[0] <= t < INTRO_DUST_MS[1]:
            for (cx, cy, period, phase, height, drift) in self._columns:
                if not self._vis(cx, cy):
                    continue
                for k in range(INTRO_COLUMN_MOTES):
                    u = ((t + phase + k * period / INTRO_COLUMN_MOTES) % period) / period
                    z = height * (1.0 - u * u)
                    x = int(cx + drift * u * 3 + (k - 1)) - ox
                    y = int(cy - z) - oy
                    col = DUST_LIGHT if k == 0 else DUST
                    fill_clipped(surf, col, (x, y, 1, 2 if k == 0 else 1))
                if int((t + phase) // 90) % 5 == 0:     # lendir: örlítið ryk á gólfinu
                    fill_clipped(surf, DUST_DARK, (int(cx) - ox - 1, int(cy) - oy, 3, 1))
            bx, by = boss.pos.x, boss.pos.y
            for i, (dx, dy, ph, big) in enumerate(self._pebbles):
                hop = 1 if int(t // INTRO_PEBBLE_HOP_MS + ph) % 2 else 0
                x = int(bx + dx) - ox
                y = int(by + dy) - oy - hop
                fill_clipped(surf, DUST if i % 2 else DUST_DARK, (x, y, 2 if big else 1, 1))
            for (dx, dy, t0) in self._puffs:
                age = t - t0
                if 0 <= age < INTRO_PUFF_MS:
                    u = age / INTRO_PUFF_MS
                    img = _puff(3 + int(u * 3), min(2, int(u * 3)), DUST)
                    surf.blit(img, (int(bx + dx) - ox - img.get_width() // 2,
                                    int(by + dy - u * 8) - oy - img.get_height() // 2))

    # ── grjót sem fellur ──
    def _draw_falling(self, surf, cam, boss):
        attacks = getattr(self.run.collision, "attacks", None)
        if not attacks:
            return
        ox, oy = cam
        pal = self._rock_pal()
        for a in attacks:
            if a.source is not boss or a.shape != "circle" or a.radius >= 30 \
                    or a.phase != "telegraph":
                continue
            rem = a.telegraph_ms - a.time_ms
            if rem > BOULDER_FALL_MS or not self._vis(a.center.x, a.center.y):
                continue
            f = max(0.0, rem / BOULDER_FALL_MS)
            hgt = BOULDER_FALL_H * f * f
            img = _boulder_sprite("rock", pal, 7, 6,
                                  (int(a.center.x) * 7 + int(a.center.y)) % 3)
            x = int(a.center.x) - ox - img.get_width() // 2
            y = int(a.center.y - hgt) - oy - img.get_height() + 3
            surf.blit(img, (x, y))
            if hgt > 8:                             # fartrák fyrir ofan steininn
                for k in (3, 6, 9):
                    fill_clipped(surf, DUST if k < 9 else DUST_DARK,
                              (x + img.get_width() // 2 - 1, y - k, 1, 2))

    # ── geislar ──
    def _draw_beam(self, surf, cam, kind, k, pos, radius):
        img, bx, h = _beam(kind, k)
        ox, oy = cam
        x = int(round(pos.x)) - ox - bx
        y = int(round(pos.y + radius)) - oy - h
        surf.blit(img, (x, y), special_flags=pygame.BLEND_RGB_ADD)
        p = BEAM[kind]
        t = self.t
        for i in range(BEAM_MOTES):
            period = BEAM_MOTE_MS[0] + (BEAM_MOTE_MS[1] - BEAM_MOTE_MS[0]) * ((i * 0.618) % 1)
            u = ((t + i * 377.0) % period) / period
            frac = 0.25 + 0.75 * u                  # sígur niður geislann
            width = p["wt"] + (p["wb"] - p["wt"]) * frac
            side = ((i * 0.381) % 1) - 0.5
            mx = bx + p["slant"] * (1.0 - frac) + side * width * 0.8
            my = frac * (h - 2)
            surf.fill(_shade(PALE_GOLD, 0.55 * k), (x + int(mx), y + int(my), 1, 1))

    def _draw_dawn(self, surf, cam, boss):
        ms = boss.death_ms
        k = DAWN_LEVELS[0][1]
        for at, level in DAWN_LEVELS:
            if ms >= at:
                k = level
        d = self.death
        self._draw_beam(surf, cam, "dawn", k, d["pos"], d["r"])

    # ── áhrif ──
    def _fx_debris(self, surf, cam, e):
        s = (self.t - e.t0) / 1000.0
        u = (self.t - e.t0) / e.life
        if _blink_out(u, self.t - e.t0):
            return
        ox, oy = cam
        for (vx, vy, vz, size, col, px0, py0, pz0) in e.parts:
            # lendir þegar z nær 0; liggur svo kyrr
            disc = vz * vz + 2 * GRAVITY * pz0
            tl = (vz + math.sqrt(disc)) / GRAVITY
            st = min(s, tl)
            z = max(0.0, pz0 + vz * st - 0.5 * GRAVITY * st * st)
            x = e.x + px0 + vx * st
            y = e.y + py0 + vy * st - z
            fill_clipped(surf, col, (int(x) - ox, int(y) - oy, size, size))

    def _fx_dust(self, surf, cam, e):
        age = self.t - e.t0
        u = age / e.life
        ox, oy = cam
        color = e.p.get("color", DUST)
        for (dx, dy, rise, r0, grow, delay) in e.parts:
            v = (u - delay) / max(0.01, 1.0 - delay)
            if v < 0:
                continue
            ease = 1.0 - (1.0 - v) ** 2
            r = r0 + int(grow * v)
            img = _puff(r, min(2, int(v * 3)), color)
            x = e.x + dx * ease
            y = e.y + dy * ease - rise * ease
            surf.blit(img, (int(x) - ox - r, int(y) - oy - r))

    def _fx_ring(self, surf, cam, e):
        u = (self.t - e.t0) / e.life
        if u >= 1.0:
            return
        p = e.p
        ease = 1.0 - (1.0 - u) ** 2
        r = p["r0"] + (p["r1"] - p["r0"]) * ease
        level = min(2, int(u * 3))
        col = _shade(p["color"], (1.0, 0.8, 0.6)[level])
        ox, oy = cam
        n = max(12, min(220, int(math.tau * r / 1.6)))
        skip = level              # dofnar: fleiri göt
        for i in range(n):
            if skip and i % (4 - skip) == 0:
                continue
            a = math.tau * i / n
            x = e.x + math.cos(a) * r
            y = e.y + math.sin(a) * r * 0.62
            surf.fill(col, (int(x) - ox, int(y) - oy, 1, 1))
            if p["width"] > 1 and i % 2 == 0:
                x2 = e.x + math.cos(a) * (r - 1.5)
                y2 = e.y + math.sin(a) * (r - 1.5) * 0.62
                surf.fill(col, (int(x2) - ox, int(y2) - oy, 1, 1))

    def _fx_ceiling(self, surf, cam, e):
        s = (self.t - e.t0) / 1000.0
        ox, oy = cam
        for (dx, dy, delay, height, speed, streak) in e.parts:
            v = s - delay * e.life / 1000.0
            if v < 0:
                continue
            z = height - speed * v - 0.5 * 120.0 * v * v
            x = int(e.x + dx) - ox
            y = int(e.y + dy) - oy
            if z > 0:
                fill_clipped(surf, DUST_LIGHT if streak else DUST, (x, y - int(z), 1, 2 if streak else 1))
            elif z > -30:
                surf.fill(DUST_DARK, (x, y, 1, 1))

    def _fx_sparks(self, surf, cam, e):
        s = (self.t - e.t0) / 1000.0
        u = (self.t - e.t0) / e.life
        if _blink_out(u, self.t - e.t0):
            return
        ox, oy = cam
        for (vx, vy, ln, col) in e.parts:
            x = e.x + vx * s
            y = e.y + vy * s + 0.5 * GRAVITY * s * s
            n = math.hypot(vx, vy + GRAVITY * s) or 1.0
            ux, uy = vx / n, (vy + GRAVITY * s) / n
            c = col if u < 0.5 else _shade(col, 0.6)
            for k in range(ln):
                surf.fill(c, (int(x - ux * k) - ox, int(y - uy * k) - oy, 1, 1))

    def _fx_arcs(self, surf, cam, e):
        age = self.t - e.t0
        ox, oy = cam
        on, off = ROAR_DASH_DEG
        for w in range(ROAR_WAVES):
            a_ms = age - w * ROAR_WAVE_GAP_MS
            if not 0 <= a_ms < ROAR_MS:
                continue
            u = a_ms / ROAR_MS
            ease = 1.0 - (1.0 - u) ** 2
            r = ROAR_R[0] + (ROAR_R[1] - ROAR_R[0]) * ease
            level = min(2, int(u * 3))
            col = _shade(CREAM, (0.75, 0.5, 0.28)[level])
            start = e.p["phase0"] + w * 9 + age * 0.05
            n = max(16, min(260, int(math.tau * r / 1.4)))
            for i in range(n):
                deg = 360.0 * i / n
                if ((deg - start) % (on + off)) >= on:
                    continue
                a = math.radians(deg)
                x = e.x + math.cos(a) * r
                y = e.y + math.sin(a) * r * 0.7
                surf.fill(col, (int(x) - ox, int(y) - oy, 1, 1))


ADDON = ShowNatttroll
