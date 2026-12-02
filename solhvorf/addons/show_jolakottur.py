"""P12 · Jólakötturinn sem atriði (POLISH.md U5): myrkrið er óvinurinn.

Viðbótin gerir aðeins eitthvað á hæð Íshella (Boss hæðarinnar er Jólakötturinn) og
aldrei í prufuherbergi. Hún breytir engri spilun: kötturinn, árásir hans og
eldstæðin eru aðeins lesin.

  bake_floor   Salurinn (einu sinni per hæð): snjóskaflar við veggi, risavaxin
               loppuför í hringjum, klóruð ísblokk, rifnar flíkur, vettlingar og skór
               frosin í gólfið, grýlukerti meðfram norðurvegg. Ekkert á tile-um
               eldstæða (né næst þeim), hliðs, svells eða annarra hættu-tile.
  draw_emissive  Augun: daufur bjarmi (stærri og sterkari í 2. fasa, rauðleitari í
               3.), slóð 2–3 fölnandi afrita í myrkri, blikk stöku sinnum, opnun og
               lokun í innkomunni og mal sem daufar bylgjur. Klórákir sem blika,
               ískorn hvæssins og reykur úr eldstæðinu sem hann slekkur.
  draw_over    (aðallag, lýst af ljósinu) stökkrák með hvítum klóm, snjógusa við
               lendingu, snjór sem hvæsið feykir, skuggaslæður Skuggastökksins og
               skafrenningurinn sem feldurinn leysist upp í við dauðann.
  update       Leifar á run.floor_image (hnykill og rifin flík) þegar kötturinn er
               horfinn.

Kjarnareglan (ósýnilegur utan ljóss) helst: allt sem tengist staðsetningu kattarins
er aðeins teiknað þar sem ljós er (eða þegar hann sést), nema augnabjarminn og
augnaslóðin, sem eru innan EYE_REACH_PX frá augunum.

Slembi: eigin random.Random úr run.ctx.seed og númeri hæðar (ALDREI run.rng).
Hreyfing ræðst af uppsöfnuðum leiktíma (self.t). Engin ný Surface í ramma.
"""

import math
import random

import pygame
from pygame.math import Vector2

from ..config import OUTLINE, PALETTE, TILE
from ..entities.entity import Entity
from ..render import anim
from ..sprites import EXTRA_SPRITES
from ..world.floor import T_FLOOR, T_WALL
from . import Addon
from ..core.pgcompat import fill_clipped  # V50: rect klipptur (X27)

# ══ Sjónrænir fastar ════════════════════════════════
SHOW_ORDER = 26                     # á eftir detail (20), á undan decals (30)
BOSS_ID = "jolakottur"
BIOME_ID = "is"
SEED_SALT = 0x1A7C0D12
SEED_MUL = 1000033
FLOOR_MUL = 6151

# ── Salurinn ──
BRAZIER_CLEAR = 1                   # tiles kringum eldstæði án skrauts (Chebyshev)
DOOR_CLEAR = 2                      # tiles kringum hliðið án skrauts
DRIFT_CHANCE = 0.5                 # líkur á skafli per gólf-tile sem snertir vegg
DRIFT_R = ((9, 15), (5, 8))         # (rx, ry) bil skafla við vegg
CORNER_DRIFT_R = (20, 12)
SNOW_MIX = (0.36, 0.56, 0.78)       # skafl: jaðar, miðja, toppur (blanda gólfs og hvíts)
PRINT_LOOPS = (                     # (miðja-hliðrun x, y, rx, ry, upphafshorn, lengd boga)
    (0, 4, 150, 92, 0.4, 5.2),
    (-118, 46, 44, 34, 2.2, 4.4),
    (124, -40, 40, 30, 5.0, 3.8),
)
PRINT_STEP = 24                     # px milli spora eftir leiðinni
PRINT_SIDE = 7                      # hliðrun vinstri/hægri loppu frá leiðinni
PRINT_DENT = 0.70                   # far: margföldun gólfsins
PRINT_RIM = 0.30                    # ljós brún fars (blanda við hvítt)
ICE_BLOCK = (20, 15)                # klóruð ísblokk (px)
CLOTHES = ("j_vettlingur", "j_skor", "j_tuska", "j_vettlingur", "j_skor", "j_tuska")
CLOTHES_MIN_GAP = 26
CLOTHES_CENTER_CLEAR = 74           # px frá miðju salar (merkið þar)
FROST_ALPHA = 70                    # ísfilma yfir frosnum flíkum
ICICLE_LEN = (4, 12)
ICICLE_GAP = (2, 5)

# ── Augun ──
EYE_REACH_PX = 40                   # allt sem augun teikna í myrkri er innan þessa
HALO = {1: (5, (52, 40, 10)), 2: (6, (80, 60, 16)), 3: (8, (112, 40, 14))}
HALO_RED = (6, (90, 14, 16))        # stökkviðvörun (augun eru þá rauð)
HALO_INTRO = (8, (70, 54, 14))
EYE_RIM_COLOR = (96, 74, 20)        # augun „stækka“ frá 2. fasa (ADD-rammi)
TRAIL_EVERY_MS = 55
TRAIL_LIFE_MS = 280
TRAIL_KEEP = 3
TRAIL_ALPHA = 80
TRAIL_MAX_PX = 32
BLINK_GAP_S = (2.2, 4.8)
BLINK_S = 0.16
BLINK_STATES = ("idle", "recover", "intro")
# Innkoman: (frá ms, til ms, lok frá, lok til) — 1 = alveg lokað
INTRO_LIDS = ((800, 1100, 1.0, 0.0), (1750, 1950, 0.0, 1.0), (1950, 2250, 1.0, 1.0),
              (2250, 2450, 1.0, 0.0))
PURR_FROM_MS, PURR_TO_MS = 900, 2600
PURR_EVERY_MS = 420
PURR_LIFE_MS = 760
PURR_R = (5, 22)
PURR_COLOR = (58, 50, 24)

# ── Áhrif ──
MAX_PARTS = 240
STREAK_LIFE_S = 0.34
STREAK_W = 3                        # rákir hlið við hlið
STREAK_COLOR = (14, 15, 22)
STREAK_CLAW = (236, 240, 248)
SPLASH_COUNT = 22
CLAW_FLASH_S = 0.22
CLAW_REACH = 0.62                   # klórák á þessu hlutfalli drægni
CLAW_LEN = 20
CLAW_COLORS = ((210, 220, 236), (120, 140, 170))
HISS_PER_STEP = 5
HISS_SNOW_EVERY = 2
HISS_SPEED = (150, 240)
HISS_COLORS = ((170, 205, 228), (110, 165, 205), (215, 232, 245))
WISP_COUNT = 26
TENDRIL_PER_STEP = 2
SMOKE_S = 1.6
SMOKE_PER_STEP = 1
SMOKE_COLORS = ((34, 34, 40), (26, 26, 32), (44, 40, 40))
EMBER_COLOR = (150, 70, 20)
DEATH_PER_STEP = 7
DEATH_COLORS = ((27, 30, 43), (42, 46, 63), (11, 12, 18), (214, 230, 240), (240, 246, 250))
PHASE_FLECKS = 18
REMAINS_OFFSET = ((-6, 4), (8, 6))  # hnykill, flík miðað við staðinn þar sem hann dó
THREAD_COLOR = "#8E1F2B"

# Litir
SNOW = (226, 238, 246)
FROST = (214, 240, 250)
ICE_DARK = (36, 56, 95)
SHADOW_WISP = ((11, 12, 18), (27, 30, 43), (42, 30, 66))

# Lög agna
L_MAIN, L_EMIT = 0, 1
# Hlið agna: G_NONE (alltaf), G_LIT (aðeins þar sem ljós er), G_SEEN (sýnilegt tile)
G_NONE, G_LIT, G_SEEN = 0, 1, 2

# ══ Sprite-grid pakkans eru í sprites.py (kafli P12 í EXTRA_SPRITES) ══
GRIDS = {name: EXTRA_SPRITES[name]["grid"] for name in ("j_vettlingur", "j_skor", "j_tuska", "j_hnykill", "j_flik")}

_ALLOC = {"n": 0}
_GRID_CACHE = {}
_HALO_CACHE = {}


def alloc_count():
    """Fjöldi Surface sem viðbótin hefur búið til (próf: stöðugt í ramma)."""
    return _ALLOC["n"]


def _surface(size, alpha=True):
    _ALLOC["n"] += 1
    if alpha:
        s = pygame.Surface(size, pygame.SRCALPHA)
        s.fill((0, 0, 0, 0))
    else:
        s = pygame.Surface(size)
        s.fill((0, 0, 0))
    return s


def _rgb(c):
    c = pygame.Color(c)
    return (c.r, c.g, c.b)


def _mix(a, b, t):
    return tuple(int(round(a[i] + (b[i] - a[i]) * t)) for i in range(3))


def _scale(a, k):
    return tuple(max(0, min(255, int(round(v * k)))) for v in a)


def show_seed(seed, floor_no):
    return ((int(seed) * SEED_MUL + int(floor_no) * FLOOR_MUL) ^ SEED_SALT) & 0xFFFFFFFFFFFF


def grid_image(name, flip=False):
    """Grid úr GRIDS sem mynd með 1 px útlínu (cache)."""
    key = (name, bool(flip))
    img = _GRID_CACHE.get(key)
    if img is not None:
        return img
    grid = GRIDS[name]
    w, h = len(grid[0]), len(grid)
    img = _surface((w + 2, h + 2))
    for y, row in enumerate(grid):
        for x, ch in enumerate(row):
            if ch != ".":
                img.set_at((x + 1, y + 1), _rgb(PALETTE[ch]))
    outline = _rgb(OUTLINE)
    solid = {(x + 1, y + 1) for y, row in enumerate(grid) for x, ch in enumerate(row)
             if ch != "."}
    for y in range(h + 2):
        for x in range(w + 2):
            if (x, y) in solid:
                continue
            if any((x + dx, y + dy) in solid for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1))):
                img.set_at((x, y), outline)
    if flip:
        img = pygame.transform.flip(img, True, False)
    _GRID_CACHE[key] = img
    return img


def halo_image(r, color):
    """Mjúkur (í þrepum) bjarmi: fylltur hringur, dofnar út á við (cache)."""
    key = (r, color)
    img = _HALO_CACHE.get(key)
    if img is not None:
        return img
    size = 2 * r + 1
    img = _surface((size, size), alpha=False)
    for y in range(size):
        for x in range(size):
            d = math.hypot(x - r, y - r) / (r + 0.5)
            if d >= 1.0:
                continue
            k = (1.0 - d) ** 1.6
            k = math.floor(k * 4 + 0.5) / 4.0       # þrep (pixel art)
            if k > 0:
                img.set_at((x, y), _scale(color, k))
    _HALO_CACHE[key] = img
    return img


# ══ Bökun salarins ══════════════════════════════════
class _HallBaker:
    def __init__(self, run, surf, rng):
        self.run = run
        self.surf = surf
        self.rng = rng
        floor = run.floor
        self.floor = floor
        self.tiles = floor.tiles
        self.hall = floor.boss_room
        biome = run.ctx.biome
        self.F = _rgb(biome.floor)
        self.W = _rgb(biome.wall)
        self.E = _rgb(biome.edge)
        h = self.hall
        # Strigi: salurinn með einu tile af vegg í kring (grýlukerti á norðurvegg).
        self.x0, self.y0 = (h.x - 1) * TILE, (h.y - 1) * TILE
        self.cw, self.ch = (h.w + 2) * TILE, (h.h + 2) * TILE
        self.cv = _surface((self.cw, self.ch))
        forbid = set()
        for b in run.hall_braziers():
            tx, ty = floor.tile_at(b.pos)
            for dy in range(-BRAZIER_CLEAR, BRAZIER_CLEAR + 1):
                for dx in range(-BRAZIER_CLEAR, BRAZIER_CLEAR + 1):
                    forbid.add((tx + dx, ty + dy))
        self.door_near = set()
        for gate in getattr(run, "boss_gates", ()):
            for tx, ty in gate.tiles:
                for dy in range(-DOOR_CLEAR, DOOR_CLEAR + 1):
                    for dx in range(-DOOR_CLEAR, DOOR_CLEAR + 1):
                        self.door_near.add((tx + dx, ty + dy))
        self.forbid = forbid | self.door_near
        self.center = Vector2(h.center_px())

    # ── hjálparföll ──
    def tile(self, tx, ty):
        if 0 <= ty < self.floor.h and 0 <= tx < self.floor.w:
            return self.tiles[ty][tx]
        return T_WALL

    def ok_tile(self, tx, ty):
        return self.tile(tx, ty) == T_FLOOR and (tx, ty) not in self.forbid \
            and self.hall.contains_tile(tx, ty)

    def ok_px(self, x, y):
        return self.ok_tile(int(x // TILE), int(y // TILE))

    def px(self, x, y, color, a=255):
        lx, ly = int(math.floor(x)) - self.x0, int(math.floor(y)) - self.y0
        if 0 <= lx < self.cw and 0 <= ly < self.ch:
            self.cv.set_at((lx, ly), (*color, a))

    def bake(self):
        self.drifts()
        self.paw_prints()
        self.ice_block()
        self.clothes()
        self.clip()
        self.icicles()
        self.surf.blit(self.cv, (self.x0, self.y0))

    # ── 1. snjóskaflar ──
    def drift(self, cx, cy, rx, ry, side):
        """Skafl upp við vegg; `side` er átt veggjarins (dx, dy): toppurinn er þar."""
        rng = self.rng
        sx, sy = side
        edge, midc, top = (_mix(self.F, SNOW, k) for k in SNOW_MIX)
        for y in range(int(cy - ry - 1), int(cy + ry + 2)):
            for x in range(int(cx - rx - 1), int(cx + rx + 2)):
                nx, ny = (x - cx) / rx, (y - cy) / ry
                d = nx * nx + ny * ny + rng.uniform(-0.12, 0.12)
                if d > 1.0:
                    continue
                toward = nx * sx + ny * sy           # > 0: nær veggnum
                if d > 0.78:
                    if (x + y) % 2:
                        self.px(x, y, edge)
                    continue
                self.px(x, y, top if toward > 0.25 else midc)
        # skuggi á gólfi frá skaflinum (frá veggnum)
        for i in range(-rx + 2, rx - 1):
            if sx == 0:
                x, y = cx + i, cy - sy * (ry + 1)
            else:
                x, y = cx - sx * (rx + 1), cy + i * ry / rx
            if (int(x) + int(y)) % 2 == 0:
                self.px(x, y, _scale(self.F, 0.82))

    def drifts(self):
        h, rng = self.hall, self.rng
        for ty in range(h.y, h.y + h.h):
            for tx in range(h.x, h.x + h.w):
                if not self.ok_tile(tx, ty):
                    continue
                sides = [(dx, dy) for dx, dy in ((0, -1), (-1, 0), (1, 0), (0, 1))
                         if self.tile(tx + dx, ty + dy) == T_WALL]
                if not sides or rng.random() >= DRIFT_CHANCE:
                    continue
                sx, sy = rng.choice(sides)
                rx = rng.randint(*DRIFT_R[0])
                ry = rng.randint(*DRIFT_R[1])
                if sx:
                    rx, ry = ry, rx
                cx = (tx + 0.5) * TILE + sx * (TILE / 2)
                cy = (ty + 0.5) * TILE + sy * (TILE / 2)
                self.drift(cx, cy, rx, ry, (sx, sy))
        rx, ry = CORNER_DRIFT_R
        for (tx, ty, sx, sy) in ((h.x, h.y, -1, -1), (h.x + h.w - 1, h.y, 1, -1),
                                 (h.x, h.y + h.h - 1, -1, 1),
                                 (h.x + h.w - 1, h.y + h.h - 1, 1, 1)):
            if not self.ok_tile(tx, ty):
                continue
            cx = (tx + (1 if sx > 0 else 0)) * TILE
            cy = (ty + (1 if sy > 0 else 0)) * TILE
            self.drift(cx, cy, rx, ry, (sx, 0))
            self.drift(cx, cy, ry, rx, (0, sy))

    # ── 2. risavaxin loppuför ──
    @staticmethod
    def paw_shape(u, v):
        """0 utan fars, 1 far, 2 djúpt far, 3 kló; u fram, v til hliðar (px)."""
        pad = (u + 2.5) ** 2 / 10.0 + v * v / 18.0
        if pad <= 0.4:
            return 2
        if pad <= 1.0:
            return 1
        for tu, tv in ((3.2, -4.6), (5.0, -1.7), (5.0, 1.7), (3.2, 4.6)):
            d = (u - tu) ** 2 + (v - tv) ** 2
            if d <= 2.3:
                return 1 if d > 0.6 else 2
            if abs(v - tv) < 0.6 and tu + 2.0 <= u < tu + 3.6:
                return 3
        return 0

    def paw(self, x, y, ang):
        """Eitt risavaxið loppufar (um 14 × 14 px) í stefnu ang: þófi, tær og klær;
        ljós brún snjós aftan og neðan við farið."""
        dent = _scale(self.F, PRINT_DENT)
        deep = _scale(self.F, PRINT_DENT - 0.14)
        claw = _scale(self.F, PRINT_DENT - 0.22)
        rim = _mix(self.F, SNOW, PRINT_RIM)
        ca, sa = math.cos(ang), math.sin(ang)
        cols = {1: dent, 2: deep, 3: claw}
        shape = {}
        for dy in range(-10, 11):
            for dx in range(-10, 11):
                u = dx * ca + dy * sa
                v = -dx * sa + dy * ca
                k = self.paw_shape(u, v)
                if k:
                    shape[(dx, dy)] = k
        for (dx, dy), k in shape.items():
            self.px(x + dx, y + dy, cols[k])
        for (dx, dy), k in shape.items():       # snjóbrún neðan við farið
            if k != 3 and (dx, dy + 1) not in shape:
                self.px(x + dx, y + dy + 1, rim)

    def paw_prints(self):
        c = self.center
        for ox, oy, rx, ry, a0, span in PRINT_LOOPS:
            cx, cy = c.x + ox, c.y + oy
            per = 2 * math.pi * math.sqrt((rx * rx + ry * ry) / 2)
            n = max(2, int(per * span / (2 * math.pi) / PRINT_STEP))
            for i in range(n):
                a = a0 + span * i / n
                x, y = cx + math.cos(a) * rx, cy + math.sin(a) * ry
                tx, ty = -math.sin(a) * rx, math.cos(a) * ry
                ang = math.atan2(ty, tx)
                side = PRINT_SIDE if i % 2 else -PRINT_SIDE
                x += -math.sin(ang) * side
                y += math.cos(ang) * side
                if self.ok_px(x, y):
                    self.paw(x, y, ang)

    # ── 3. klóruð ísblokk ──
    def ice_block(self):
        h, rng = self.hall, self.rng
        bw, bh = ICE_BLOCK
        cands = []
        for ty in range(h.y + 2, h.y + h.h - 3):
            for tx in (h.x, h.x + h.w - 1):
                if all(self.ok_tile(tx, ty + k) for k in (-1, 0, 1)):
                    cands.append((tx, ty))
        if not cands:
            return
        tx, ty = rng.choice(cands)
        left = tx == h.x
        x0 = tx * TILE + (1 if left else TILE - bw - 1)
        y0 = ty * TILE + TILE // 2 - bh // 2
        body, light, dark = _rgb(PALETTE["C"]), _rgb(PALETTE["c"]), _rgb(PALETTE["B"])
        top = _mix(light, SNOW, 0.5)
        for y in range(bh):
            for x in range(bw):
                if (x in (0, bw - 1)) and (y in (0, bh - 1)):
                    continue
                if x in (0, bw - 1) or y == bh - 1:
                    col = dark
                elif y <= 3:
                    col = top if y < 3 else light
                else:
                    col = _mix(body, light, 0.25 * ((x + y) % 3 == 0))
                self.px(x0 + x, y0 + y, col)
        # þrjár klórákir á framhliðinni
        for k in range(3):
            sx = x0 + 4 + k * 4
            for i in range(8):
                self.px(sx + i * 0.5, y0 + 5 + i, SNOW)
                self.px(sx + i * 0.5 + 1, y0 + 5 + i, dark)
        # skuggi og snjór við fótinn
        for x in range(-1, bw + 1):
            self.px(x0 + x, y0 + bh, _scale(self.F, 0.78))
            if x % 3 == 0:
                self.px(x0 + x, y0 + bh - 1, SNOW)

    # ── 4. frosnar flíkur ──
    def clothes(self):
        h, rng = self.hall, self.rng
        c = self.center
        spots = []
        tiles = [(tx, ty) for ty in range(h.y + 1, h.y + h.h - 1)
                 for tx in range(h.x + 1, h.x + h.w - 1) if self.ok_tile(tx, ty)]
        rng.shuffle(tiles)
        for name in CLOTHES:
            for tx, ty in tiles:
                p = Vector2((tx + 0.5) * TILE, (ty + 0.5) * TILE)
                if (p - c).length() < CLOTHES_CENTER_CLEAR:
                    continue
                if any((p - q).length() < CLOTHES_MIN_GAP for q in spots):
                    continue
                if not all(self.ok_tile(tx + dx, ty) for dx in (-1, 0, 1)):
                    continue
                spots.append(p)
                self.frozen(name, p, rng.random() < 0.5)
                break

    def frozen(self, name, p, flip):
        img = grid_image(name, flip)
        w, h = img.get_size()
        x0, y0 = int(p.x - w // 2), int(p.y - h // 2)
        self.cv.blit(img, (x0 - self.x0, y0 - self.y0))
        film = _mix(FROST, self.F, 0.3)
        for y in range(h):
            for x in range(w):
                if img.get_at((x, y)).a == 0:
                    continue
                if (x + 2 * y) % 9 == 0:
                    self.px(x0 + x, y0 + y, FROST, 200)
                elif (x + y) % 4 == 0:
                    self.px(x0 + x, y0 + y, _mix(_rgb(img.get_at((x, y))), film, 0.35))
        for x in range(-1, w + 1):          # ísskorpa sem heldur flíkinni
            if (x + int(p.x)) % 3:
                self.px(x0 + x, y0 + h, _mix(self.F, FROST, 0.45), FROST_ALPHA + 100)

    # ── 5. klipping ──
    def clip(self):
        """Ekkert skraut utan venjulegs gólfs salarins né á bönnuðum tiles."""
        tx0, ty0 = self.x0 // TILE, self.y0 // TILE
        clear = (0, 0, 0, 0)
        for ty in range(ty0, ty0 + self.ch // TILE):
            for tx in range(tx0, tx0 + self.cw // TILE):
                if not self.ok_tile(tx, ty):
                    self.cv.fill(clear, ((tx - tx0) * TILE, (ty - ty0) * TILE, TILE, TILE))

    # ── 6. grýlukerti meðfram norðurvegg ──
    def icicles(self):
        h, rng = self.hall, self.rng
        ty = h.y - 1
        root, body, tip = SNOW, _rgb(PALETTE["c"]), _rgb(PALETTE["C"])
        x = h.x * TILE + rng.randint(1, 3)
        end = (h.x + h.w) * TILE - 2
        while x < end:
            tx = int(x // TILE)
            if self.tile(tx, ty) == T_WALL and self.tile(tx, ty + 1) != T_WALL \
                    and (tx, ty) not in self.door_near and (tx, ty + 1) not in self.door_near:
                n = rng.randint(*ICICLE_LEN)
                y0 = ty * TILE + 1
                for i in range(n):
                    col = root if i < 2 else (body if i < n - 2 else tip)
                    self.px(x, y0 + i, col)
                    if i < n // 3:
                        self.px(x + 1, y0 + i, _mix(body, ICE_DARK, 0.3))
                if n > 7:
                    self.px(x, y0 + n, _mix(tip, ICE_DARK, 0.5))     # dropi
            x += rng.randint(*ICICLE_GAP)


# ══ Viðbótin ════════════════════════════════════════
class JolakotturShow(Addon):
    """Bardaginn við Jólaköttinn sem atriði (P12)."""
    order = SHOW_ORDER

    def __init__(self, run):
        super().__init__(run)
        self._bus = None
        self.t = 0.0
        self.on = False
        self.rng = random.Random(0)
        self.parts = []
        self._reset()

    # ── líftími ──
    def _reset(self):
        self.cat = None
        self.parts = []                 # [x, y, vx, vy, life, max, color, size, layer, gate, swirl]
        self.streaks = []               # [x0, y0, x1, y1, t_end or None, has_claws]
        self.claws = []                 # [(x0, y0, x1, y1), t0]
        self.trail = []                 # [frame, x, y, t]
        self._trail_acc = 0.0
        self.hiss = None                # (origin, dir_deg, arc, range)
        self.smokes = []                # [x, y, t_end]
        self.tendril = None             # Brazier sem Skuggastökkið stefnir á
        self._st = None
        self._st_ms = 0.0
        self._sub = None
        self._phase = 1
        self._dead_seen = False
        self._last_pos = None
        self._blink_at = 0.0
        self._rect_cache = {}
        self._body_px = {}
        self._lit_cache = {}
        self.counts = {"pounce": 0, "jump": 0, "land": 0, "claw": 0, "hiss": 0, "snuff": 0,
                       "smoke": 0, "phase": 0, "death": 0, "remains": 0,
                       "hall": getattr(self, "counts", {}).get("hall", 0)}
        self.remains_pos = None

    def on_enter(self):
        bus = getattr(self.run, "bus", None)
        self._bus = bus
        if bus is not None:
            bus.subscribe("brazier_changed", self._on_brazier_changed, owner=self)
            bus.subscribe("boss_phase", self._on_boss_phase, owner=self)

    def on_exit(self):
        if self._bus is not None:
            self._bus.unsubscribe_owner(self)
        self._bus = None
        self._reset()

    def _floor_ok(self):
        run = self.run
        if getattr(run, "test_room", False) or run.floor is None:
            return False
        if getattr(run.floor, "boss_room", None) is None:
            return False
        biome = run.ctx.biome
        fn = getattr(run, "floor_boss", None)           # ── V34 ──
        boss = fn() if callable(fn) else getattr(biome, "boss", None)
        return getattr(biome, "id", None) == BIOME_ID and boss == BOSS_ID

    def on_floor(self):
        self._reset()
        self.t = 0.0
        self.on = self._floor_ok()
        ctx = self.run.ctx
        self.rng = random.Random(show_seed(ctx.seed, ctx.biome_index) ^ 0x5A5A)
        self._blink_at = self.rng.uniform(*BLINK_GAP_S)

    def bake_floor(self, surf):
        if surf is None or not self._floor_ok():
            return
        ctx = self.run.ctx
        _HallBaker(self.run, surf, random.Random(show_seed(ctx.seed, ctx.biome_index))).bake()
        self.counts["hall"] += 1

    # ── atburðir ──
    def _on_brazier_changed(self, pos=None, lit=True, **_):
        cat = self.cat
        if not self.on or lit or pos is None or cat is None or cat.dead:
            return
        if cat.pattern != "snuff":
            return
        self.smokes.append([float(pos[0]), float(pos[1]), self.t + SMOKE_S])
        self.counts["smoke"] += 1
        self.tendril = None

    def _on_boss_phase(self, boss_id=None, phase=None, **_):
        cat = self.cat
        if not self.on or boss_id != BOSS_ID or cat is None:
            return
        self.counts["phase"] += 1
        for _ in range(PHASE_FLECKS):
            x, y = self._silhouette_point(cat)
            a = self.rng.uniform(0, math.tau)
            sp = self.rng.uniform(20, 50)
            self._spawn(x, y, math.cos(a) * sp, math.sin(a) * sp - 10,
                        self.rng.uniform(0.3, 0.6), DEATH_COLORS[self.rng.randrange(3)],
                        1, L_MAIN, G_LIT)

    # ── hjálparföll ──
    def _spawn(self, x, y, vx, vy, life, color, size, layer, gate, swirl=0.0):
        if len(self.parts) >= MAX_PARTS:
            return
        self.parts.append([x, y, vx, vy, life, life, color, size, layer, gate, swirl])

    def _see_all(self):
        run = self.run
        return bool(getattr(run, "reveal_all", False) or getattr(run, "see_all", False))

    def _lit(self, x, y):
        if self._see_all():
            return True
        tile = (int(x // TILE), int(y // TILE))
        v = self._lit_cache.get(tile)
        if v is None:
            lm = getattr(self.run, "lightmap", None)
            v = bool(lm is not None and lm.is_lit(((tile[0] + 0.5) * TILE,
                                                   (tile[1] + 0.5) * TILE)))
            self._lit_cache[tile] = v
        return v

    def _seen(self, x, y):
        if self._see_all():
            return True
        return (int(x // TILE), int(y // TILE)) in self.run.visible

    def _cat_visible(self, cat):
        return cat is not None and not cat.hidden and cat.seen() and cat.show_sprite()

    def _body_points(self, cat):
        flip = cat.facing == -1
        pts = self._body_px.get(flip)
        if pts is None:
            img = Entity.assets.sprite(cat.sprite, flip=flip)
            w, h = img.get_size()
            pts = [(x, y) for y in range(h) for x in range(w) if img.get_at((x, y)).a]
            self._body_px[flip] = pts
        return pts

    def _silhouette_point(self, cat):
        if Entity.assets is None or not cat.sprite:
            return cat.pos.x, cat.pos.y
        img = Entity.assets.sprite(cat.sprite, flip=cat.facing == -1)
        left, top = cat.sprite_topleft(img, round(cat.pos.x), round(cat.pos.y))
        x, y = self.rng.choice(self._body_points(cat))
        return left + x, top + y

    def eye_spots(self, cat, alpha=1.0):
        """(rammi augnanna, (x, y) efra vinstra horn í heimshnitum, augnarétthyrningar
        í hnitum rammans) eins og Jolakottur.draw_emissive teiknar þau."""
        assets = Entity.assets
        flip = cat.facing == -1
        eyes = assets.sprite(cat.frame_name(), flip=flip, eyes=True)    # ── V33 ──
        pose = cat.anim_pose()
        frame, ox, oy = anim.frame(eyes, pose, cat.anim_geometry())
        rects = self._rect_cache.get(frame)
        if rects is None:
            rects = sorted(pygame.mask.from_surface(frame).get_bounding_rects(),
                           key=lambda r: (r.x, r.y))
            self._rect_cache[frame] = rects
        rp = cat.render_pos(alpha)
        left, top = cat.sprite_topleft(eyes, round(rp.x), round(rp.y))
        return frame, (left + ox + pose.dx, top + oy + pose.dy), rects

    # ── update ──
    def update(self, dt):
        if not self.on:
            return
        self.t += dt
        self._lit_cache.clear()
        run = self.run
        boss = getattr(run, "boss", None)
        if boss is not None and getattr(boss, "boss_id", None) == BOSS_ID:
            self.cat = boss
        cat = self.cat
        if cat is not None:
            if not cat.alive:
                self._leave_remains(cat)
                self.cat = None
            else:
                self._last_pos = Vector2(cat.pos)
                self._watch(cat, dt)
        self._step_parts(dt)

    def _watch(self, cat, dt):
        rng = self.rng
        if cat.dead:
            if not self._dead_seen:
                self._dead_seen = True
                self.counts["death"] += 1
                self.streaks.clear()
                self.hiss = None
            self._death_flurry(cat)
            return
        st, ms, pat = cat.fsm.state, cat.fsm.time_ms, cat.pattern
        entered = st != self._st or ms < self._st_ms - 1e-6
        if entered:
            if st == "active" and pat == "pounce":
                self.counts["pounce"] += 1
            elif st == "active" and pat == "claw":
                self._start_claw(cat)
            elif st == "active" and pat == "hiss":
                self._start_hiss(cat)
            elif st == "telegraph" and pat == "snuff":
                self._start_snuff(cat)
            if st != "active" or pat != "hiss":
                self.hiss = None
        self._st, self._st_ms = st, ms
        # Stökk: rák á meðan hann stekkur, snjógusa þegar hann lendir.
        sub = cat.pounce_sub if (pat == "pounce" and st == "active") else None
        if sub == "jump" and self._sub != "jump":
            self.counts["jump"] += 1
            self.streaks.append([cat.pos.x, cat.pos.y, cat.pos.x, cat.pos.y, None])
        if sub == "jump" and self.streaks and self.streaks[-1][4] is None:
            self.streaks[-1][2], self.streaks[-1][3] = cat.pos.x, cat.pos.y
        if self._sub == "jump" and sub != "jump":
            self._land(cat)
        self._sub = sub
        if self.hiss is not None:
            self._hiss_step(cat)
        if self.tendril is not None:
            if st == "telegraph" and pat == "snuff" and self.tendril.lit:
                self._tendril_step(self.tendril)
            else:
                self.tendril = None
        self._trail_step(cat, dt)

    def _land(self, cat):
        if self.streaks and self.streaks[-1][4] is None:
            s = self.streaks[-1]
            s[2], s[3] = cat.pos.x, cat.pos.y
            s[4] = self.t + STREAK_LIFE_S
        self.counts["land"] += 1
        rng = self.rng
        d = cat.pounce_dir
        for i in range(SPLASH_COUNT):
            a = math.atan2(d.y, d.x) + rng.uniform(-1.4, 1.4)
            sp = rng.uniform(30, 90)
            self._spawn(cat.pos.x + rng.uniform(-6, 6), cat.pos.y + rng.uniform(0, 8),
                        math.cos(a) * sp, math.sin(a) * sp * 0.6 - 25,
                        rng.uniform(0.3, 0.6), SNOW if i % 3 else FROST, 1 + (i % 4 == 0),
                        L_MAIN, G_LIT)

    def _start_claw(self, cat):
        self.counts["claw"] += 1
        arcs = [a for a in cat.boss_attacks if a.shape == "sector"]
        cfg = cat.pattern_cfg("claw")
        if arcs:
            dirs = [(Vector2(a.origin), a.direction_deg, a.range_px) for a in arcs]
        else:
            base = cat._deg_to_player()
            dirs = [(Vector2(cat.pos), d, cfg["range"]) for d in cat.claw_directions(base)]
        for origin, deg, rng_px in dirs:
            a = math.radians(deg)
            u = Vector2(math.cos(a), math.sin(a))
            n = Vector2(-u.y, u.x)
            c = origin + u * (rng_px * CLAW_REACH)
            p0, p1 = c - n * (CLAW_LEN / 2) - u * 3, c + n * (CLAW_LEN / 2) + u * 3
            self.claws.append([(p0.x, p0.y, p1.x, p1.y), self.t])

    def _start_hiss(self, cat):
        self.counts["hiss"] += 1
        a = cat.hiss_attack
        cfg = cat.pattern_cfg("hiss")
        if a is not None:
            self.hiss = (Vector2(a.origin), a.direction_deg, a.arc_deg, a.range_px)
        else:
            self.hiss = (Vector2(cat.pos), cat._deg_to_player(), cfg["arc"], cfg["range"])

    def _hiss_step(self, cat):
        origin, deg, arc, rng_px = self.hiss
        rng = self.rng
        for i in range(HISS_PER_STEP):
            a = math.radians(deg + rng.uniform(-arc / 2, arc / 2))
            sp = rng.uniform(*HISS_SPEED)
            d0 = rng.uniform(6, 16)
            self._spawn(origin.x + math.cos(a) * d0, origin.y + math.sin(a) * d0,
                        math.cos(a) * sp, math.sin(a) * sp, rng_px / sp,
                        HISS_COLORS[rng.randrange(len(HISS_COLORS))], 1 + (i == 0),
                        L_EMIT, G_LIT)
        if int(self.t * 60) % HISS_SNOW_EVERY == 0:
            a = math.radians(deg + rng.uniform(-arc / 2, arc / 2))
            d0 = rng.uniform(20, rng_px * 0.8)
            sp = rng.uniform(40, 80)
            self._spawn(origin.x + math.cos(a) * d0, origin.y + math.sin(a) * d0,
                        math.cos(a) * sp, math.sin(a) * sp - 6, rng.uniform(0.4, 0.8),
                        SNOW, 2, L_MAIN, G_LIT)

    def _start_snuff(self, cat):
        self.counts["snuff"] += 1
        rng = self.rng
        for _ in range(WISP_COUNT):
            x, y = self._silhouette_point(cat)
            self._spawn(x, y, rng.uniform(-14, 14), rng.uniform(-36, -10),
                        rng.uniform(0.35, 0.8), SHADOW_WISP[rng.randrange(3)],
                        1 + (rng.random() < 0.3), L_MAIN, G_LIT, swirl=rng.uniform(2, 5))
        lit = cat.lit_braziers()
        p = cat.player
        if lit:
            ref = Vector2(p.pos) if p is not None else Vector2(cat.pos)
            self.tendril = max(lit, key=lambda br: (br.pos - ref).length_squared())

    def _tendril_step(self, b):
        rng = self.rng
        for _ in range(TENDRIL_PER_STEP):
            a = rng.uniform(0, math.tau)
            r = rng.uniform(18, 28)
            x, y = b.pos.x + math.cos(a) * r, b.pos.y + math.sin(a) * r
            life = rng.uniform(0.25, 0.45)
            self._spawn(x, y, -math.cos(a) * r / life * 0.8, -math.sin(a) * r / life * 0.8,
                        life, SHADOW_WISP[rng.randrange(3)], 1, L_MAIN, G_LIT)

    def _trail_step(self, cat, dt):
        """Augnaslóð í myrkri: staða augnanna geymd á TRAIL_EVERY_MS fresti meðan hann
        hreyfist og sést ekki."""
        if Entity.assets is None or cat.hidden or not cat.seen() or cat.show_sprite() \
                or not cat.moving:
            self._trail_acc = 0.0
            return
        self._trail_acc += dt * 1000.0
        if self._trail_acc < TRAIL_EVERY_MS:
            return
        self._trail_acc = 0.0
        frame, (x, y), _ = self.eye_spots(cat)
        self.trail.append([frame, x, y, self.t])
        if len(self.trail) > TRAIL_KEEP:
            del self.trail[0]

    def _death_flurry(self, cat):
        rng = self.rng
        t = min(1.0, cat.death_ms / float(cat.cfg["death_ms"]))
        n = int(round(DEATH_PER_STEP * (0.4 + t)))
        for _ in range(n):
            x, y = self._silhouette_point(cat)
            col = DEATH_COLORS[rng.randrange(len(DEATH_COLORS))]
            self._spawn(x, y, rng.uniform(-20, 20), rng.uniform(-55, -20) * (0.6 + t),
                        rng.uniform(0.7, 1.3), col, 1 + (rng.random() < 0.25), L_MAIN,
                        G_NONE, swirl=rng.uniform(3, 7))

    def _leave_remains(self, cat):
        """Hnykill og rifin flík á gólfinu þar sem hann dó (bakað einu sinni)."""
        if self.remains_pos is not None or not cat.dead:
            return
        run = self.run
        img_floor = getattr(run, "floor_image", None)
        if img_floor is None or getattr(run, "_floor_image_of", run.floor) is not run.floor:
            return
        pos = Vector2(self._last_pos if self._last_pos is not None else cat.pos)
        self.remains_pos = pos
        floor = run.floor
        for name, (ox, oy) in zip(("j_hnykill", "j_flik"), REMAINS_OFFSET):
            img = grid_image(name)
            w, h = img.get_size()
            x0, y0 = int(pos.x + ox - w // 2), int(pos.y + oy - h // 2)
            if all(floor.tiles[int((y0 + y) // TILE)][int((x0 + x) // TILE)] == T_FLOOR
                   for x in (0, w - 1) for y in (0, h - 1)
                   if 0 <= (y0 + y) // TILE < floor.h and 0 <= (x0 + x) // TILE < floor.w):
                img_floor.blit(img, (x0, y0))
        # lafandi þráður frá hnyklinum
        thread = _rgb(THREAD_COLOR)
        sx, sy = pos.x + REMAINS_OFFSET[0][0] + 3, pos.y + REMAINS_OFFSET[0][1] + 2
        for i in range(12):
            x = int(sx + i)
            y = int(sy + 2 + round(math.sin(i * 0.8) * 1.5))
            tx, ty = x // TILE, y // TILE
            if 0 <= tx < floor.w and 0 <= ty < floor.h and floor.tiles[ty][tx] == T_FLOOR:
                img_floor.fill(thread, (x, y, 1, 1))
        self.counts["remains"] += 1

    def _step_parts(self, dt):
        parts = self.parts
        if not parts:
            return
        t = self.t
        keep = []
        for p in parts:
            p[4] -= dt
            if p[4] <= 0:
                continue
            sw = p[10]
            if sw:
                p[0] += (p[2] + math.sin(t * sw + p[5] * 7.0) * 18.0) * dt
            else:
                p[0] += p[2] * dt
            p[1] += p[3] * dt
            p[2] *= 0.96
            if p[8] == L_MAIN and not sw:
                p[3] += 60.0 * dt               # snjór fellur aftur
            keep.append(p)
        self.parts = keep

    # ── teikning ──
    def _active(self):
        return self.on and (self.cat is not None or self.parts or self.streaks
                            or self.claws or self.smokes)

    def draw_over(self, surf, cam, alpha):
        if not self._active():
            return
        ox, oy = int(cam[0]), int(cam[1])
        self._draw_streaks(surf, ox, oy)
        self._draw_parts(surf, ox, oy, L_MAIN)

    def draw_emissive(self, surf, cam, alpha):
        if not self._active():
            return
        ox, oy = int(cam[0]), int(cam[1])
        self._draw_smoke(surf, ox, oy)
        self._draw_claws(surf, ox, oy)
        self._draw_parts(surf, ox, oy, L_EMIT)
        cat = self.cat
        if cat is not None and cat.alive and not cat.dead and not cat.hidden \
                and Entity.assets is not None and cat.sprite and cat.seen():
            self._draw_eyes(surf, cat, alpha, ox, oy)

    def _draw_parts(self, surf, ox, oy, layer):
        add = pygame.BLEND_RGB_ADD if layer == L_EMIT else 0
        for p in self.parts:
            if p[8] != layer:
                continue
            x, y = p[0], p[1]
            gate = p[9]
            if gate == G_LIT and not self._lit(x, y):
                continue
            if gate == G_SEEN and not self._seen(x, y):
                continue
            k = p[4] / p[5]
            col = p[6]
            if layer == L_EMIT:
                col = _scale(col, min(1.0, 0.3 + k))
            elif k < 0.35 and (int(x) + int(y)) % 2:
                continue                        # dofnar (dithered)
            s = p[7]
            fill_clipped(surf, col, (int(x) - ox, int(y) - oy, s, s), special_flags=add)

    def _draw_streaks(self, surf, ox, oy):
        t = self.t
        cat = self.cat
        live = []
        for s in self.streaks:
            if s[4] is not None and t >= s[4]:
                continue
            live.append(s)
            x0, y0, x1, y1, end = s
            if not (self._lit(x0, y0) or self._lit(x1, y1)
                    or self._cat_visible(cat)):
                continue
            d = Vector2(x1 - x0, y1 - y0)
            length = d.length()
            if length < 2:
                continue
            u = d / length
            n = Vector2(-u.y, u.x)
            fade = 1.0 if end is None else max(0.0, (end - t) / STREAK_LIFE_S)
            # rákin styttist aftan frá þegar hún dofnar
            start = length * (1.0 - fade)
            for j in range(STREAK_W):
                off = n * ((j - (STREAK_W - 1) / 2) * 3)
                step = 1 if j == 1 else 2
                i = int(start)
                while i < length:
                    p = Vector2(x0, y0) + u * i + off
                    surf.fill(STREAK_COLOR, (int(p.x) - ox, int(p.y) - oy, 1, 1))
                    i += step
                # hvít kló fremst
                tip = Vector2(x1, y1) + off + u * 2
                for k in range(4):
                    q = tip + u * k - n * (k * 0.5)
                    surf.fill(STREAK_CLAW, (int(q.x) - ox, int(q.y) - oy, 1, 1))
        self.streaks = live

    def _draw_claws(self, surf, ox, oy):
        t = self.t
        cat = self.cat
        live = []
        for c in self.claws:
            age = t - c[1]
            if age >= CLAW_FLASH_S:
                continue
            live.append(c)
            x0, y0, x1, y1 = c[0]
            mx, my = (x0 + x1) / 2, (y0 + y1) / 2
            if not (self._lit(mx, my) or self._cat_visible(cat)):
                continue
            col = CLAW_COLORS[int(age / 0.05) % 2]
            k = 1.0 - age / CLAW_FLASH_S
            col = _scale(col, 0.4 + 0.6 * k)
            a, b = Vector2(x0, y0), Vector2(x1, y1)
            d = b - a
            n = Vector2(-d.y, d.x).normalize() if d.length_squared() else Vector2(0, 1)
            for j in (-1, 0, 1):
                off = n * (j * 3)
                steps = int(d.length())
                for i in range(steps + 1):
                    f = i / max(1, steps)
                    bend = math.sin(f * math.pi) * 2.0
                    p = a + d * f + off + n * bend
                    surf.fill(col, (int(p.x) - ox, int(p.y) - oy, 1, 1),
                              special_flags=pygame.BLEND_RGB_ADD)
        self.claws = live

    def _draw_smoke(self, surf, ox, oy):
        if not self.smokes:
            return
        t = self.t
        rng = self.rng
        live = []
        for s in self.smokes:
            if t >= s[2]:
                continue
            live.append(s)
            x, y = s[0], s[1]
            if not self._seen(x, y):
                continue
            k = (s[2] - t) / SMOKE_S
            for i in range(6):
                ph = t * 1.3 + i * 0.37
                age = ph % 1.0
                px = x + math.sin(ph * 5.0 + i) * (2 + age * 5)
                py = y - 6 - age * 22
                col = _scale(SMOKE_COLORS[i % 3], k * (1.0 - age * 0.6))
                sz = 1 + (age > 0.4)
                fill_clipped(surf, col, (int(px) - ox, int(py) - oy, sz, sz),
                          special_flags=pygame.BLEND_RGB_ADD)
            if k > 0.5 and int(t * 20) % 3 == 0:
                ex = x + rng.uniform(-3, 3)
                surf.fill(EMBER_COLOR, (int(ex) - ox, int(y - 3) - oy, 1, 1),
                          special_flags=pygame.BLEND_RGB_ADD)
        self.smokes = live

    def _lids(self, cat):
        """Hve lokuð augun eru (0 opin, 1 lokuð)."""
        st = cat.fsm.state
        if st == "intro":
            ms = cat.fsm.time_ms
            for a, b, f0, f1 in INTRO_LIDS:
                if a <= ms < b:
                    return f0 + (f1 - f0) * (ms - a) / (b - a)
            return 0.0
        if cat.show_sprite() or cat.eyes_red or st not in BLINK_STATES:
            return 0.0
        t = self.t
        if t >= self._blink_at + BLINK_S:
            self._blink_at = t + self.rng.uniform(*BLINK_GAP_S)
        if self._blink_at <= t < self._blink_at + BLINK_S:
            f = (t - self._blink_at) / BLINK_S
            return 1.0 - abs(2.0 * f - 1.0)
        return 0.0

    def _draw_eyes(self, surf, cat, alpha, ox, oy):
        frame, (bx, by), rects = self.eye_spots(cat, alpha)
        if not rects:
            return
        dark = not cat.show_sprite()
        t = self.t
        # slóð: fölnandi afrit augnanna þar sem þau voru
        if dark:
            live = []
            for tr in self.trail:
                age = (t - tr[3]) * 1000.0
                if age >= TRAIL_LIFE_MS:
                    continue
                live.append(tr)
                if abs(tr[1] - bx) + abs(tr[2] - by) < 2 \
                        or math.hypot(tr[1] - bx, tr[2] - by) > TRAIL_MAX_PX:
                    continue
                a = int(TRAIL_ALPHA * (1.0 - age / TRAIL_LIFE_MS))
                Entity.blit_alpha(surf, tr[0], (int(tr[1]) - ox, int(tr[2]) - oy), a)
            self.trail = live
        else:
            self.trail.clear()
        lids = self._lids(cat)
        intro = cat.fsm.state == "intro"
        if lids < 0.5:
            if cat.eyes_red:
                r, col = HALO_RED
            elif intro:
                r, col = HALO_INTRO
            else:
                r, col = HALO[min(3, max(1, cat.phase))]
            halo = halo_image(r, col)
            for rc in rects:
                cx, cy = bx + rc.centerx, by + rc.centery
                surf.blit(halo, (int(cx) - r - ox, int(cy) - r - oy),
                          special_flags=pygame.BLEND_RGB_ADD)
            if cat.phase >= 2 and not cat.eyes_red:
                add = pygame.BLEND_RGB_ADD
                for rc in rects:
                    x, y = bx + rc.x - 1 - ox, by + rc.y - 1 - oy
                    w, h = rc.w + 2, rc.h + 2
                    fill_clipped(surf, EYE_RIM_COLOR, (x + 1, y, w - 2, 1), special_flags=add)
                    fill_clipped(surf, EYE_RIM_COLOR, (x + 1, y + h - 1, w - 2, 1), special_flags=add)
                    fill_clipped(surf, EYE_RIM_COLOR, (x, y + 1, 1, h - 2), special_flags=add)
                    fill_clipped(surf, EYE_RIM_COLOR, (x + w - 1, y + 1, 1, h - 2), special_flags=add)
        if intro:
            self._draw_purr(surf, cat, bx, by, rects, ox, oy)
        if lids > 0:
            # augnlok: svart yfir augunum ofan frá (og neðan frá síðasta helminginn)
            for rc in rects:
                cover = int(math.ceil(rc.h * lids))
                x, y = bx + rc.x - ox, by + rc.y - oy
                fill_clipped(surf, (0, 0, 0), (x - 1, y - 1, rc.w + 2, cover + 1))
                if lids >= 0.999:
                    fill_clipped(surf, (0, 0, 0), (x - 1, y - 1, rc.w + 2, rc.h + 2))

    def _draw_purr(self, surf, cat, bx, by, rects, ox, oy):
        ms = cat.fsm.time_ms
        if not (PURR_FROM_MS <= ms < PURR_TO_MS):
            return
        cx = bx + sum(r.centerx for r in rects) / len(rects)
        cy = by + sum(r.centery for r in rects) / len(rects)
        k0 = ms - PURR_FROM_MS
        n = int(k0 // PURR_EVERY_MS)
        for i in range(n, max(-1, n - 3), -1):
            age = k0 - i * PURR_EVERY_MS
            if not (0 <= age < PURR_LIFE_MS):
                continue
            f = age / PURR_LIFE_MS
            r = PURR_R[0] + (PURR_R[1] - PURR_R[0]) * f
            col = _scale(PURR_COLOR, 1.0 - f)
            steps = int(2 * math.pi * r / 2)
            for j in range(steps):
                if j % 2:
                    continue
                a = 2 * math.pi * j / steps
                surf.fill(col, (int(cx + math.cos(a) * r) - ox,
                                int(cy + math.sin(a) * r * 0.7) - oy, 1, 1),
                          special_flags=pygame.BLEND_RGB_ADD)


ADDON = JolakotturShow
