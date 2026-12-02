"""P13 · Grýla sem atriði (POLISH.md U5): eldhús Grýlu, potturinn, Myrkrið og sólin.

Viðbótin gerir EKKERT nema á hæð Grýlu (biome.boss == "gryla") utan prufuherbergis.
Salurinn (potturinn og sólarbúrið) lifir alla hæðina þar til Grýla deyr; sýningar-
hlutinn (innkoma, árásir, Myrkrið, fasaskipti, dauði) aðeins meðan Grýla er til.

  bake_floor   eldhúsið bakað einu sinni á run.floor_image: risapottur á hlóðum við
               norðurvegg, smápottar, sleifahengi, pokar (sumir með fætur upp úr),
               beinahrúgur, hálmbæli Leppalúða og sólin í búri hátt á norðurveggnum.
               Tile eldstæða, hliðs, dyra og hættu-tile fá aftur fyrri pixla.
  draw_floor   kraumandi yfirborð pottsins, loftbólur, lok sem glamra; langur skuggi
               Grýlu í innkomu; Myrkrið (dithered dekking frá jöðrum og fálmarar) og
               tætlur þess; troðinn rykhringur Stapps; poki sem synirnir stökkva úr.
  draw_over    gufa pottsins, gufustraumurinn í innkomu, brúnn bogi Pokasveiflu og
               rykgusa, ausur sem snúast á flugi og flísar, reykur, öskur.
  draw_emissive  grænn bjarmi pottsins og glóð undir honum, dauft gull sólarinnar,
               púlsandi hringir slökktra eldstæða í Myrkrinu, ljóshringir, gullið
               flóð þegar Myrkrið rifnar og sólargeislinn þegar Grýla deyr.

Allt er reiknað úr uppsöfnuðum leiktíma (self.t), tíma FSM Grýlu eða death_ms og föstum
færibreytum (eigin random.Random úr run.ctx.seed og númeri hæðar; ALDREI run.rng).
Myndir eru búnar til einu sinni og geymdar í cache (engin ný Surface per ramma í
stöðugu ástandi); stórar myndir (dekking, flóð, geisli) eru gerðar með blend-aðgerðum.
Spilun er aðeins lesin: ekkert er skrifað í Grýlu, eldstæði, skot eða óvini.
"""

import math
import random

import pygame

from ..config import PALETTE, TILE
from ..render.dither import BAYER4, quantize_surface
from ..sprites import EXTRA_SPRITES
from ..world.floor import T_BONES, T_CRACK, T_DOOR, T_FLOOR, T_ICE, T_WALL
from . import Addon
from ..core.pgcompat import fill_clipped  # V50: rect klipptur (X27)

# ══ Sprite-grid pakkans eru í sprites.py (kafli P13 í EXTRA_SPRITES) ══
GRIDS = {name: EXTRA_SPRITES[name]["grid"] for name in ("g_gryla_dazed", "g_sack", "g_sack_feet", "g_sack_hang", "g_sack_open", "g_bones", "g_ladle", "g_rack", "g_smallpot", "g_lid", "g_cage", "g_cage_open")}

# ══ Stóra sólarbúrið (P24b) er í sprites.py (kafli P24b í EXTRA_SPRITES); utan GRIDS ══
P24B_GRIDS = {name: EXTRA_SPRITES[name]["grid"] for name in ("g_cage_big", "g_cage_big_open")}


# ══ Sjónrænir fastar ════════════════════════════════
SHOW_SEED_SALT = 0x6E71A13
SHOW_SEED_MUL = 1000003
SHOW_FLOOR_MUL = 7919
GRYLA_ID = "gryla"
SON_ID = "kertasnikir"

BLACK = (0, 0, 0)
WHITE = (255, 255, 255)
KEY = (255, 0, 255)                 # colorkey mynda með gegnsæi


def _rgb(c):
    c = pygame.Color(c)
    return (c.r, c.g, c.b)


def _shade(c, k):
    return (max(0, min(255, int(c[0] * k))), max(0, min(255, int(c[1] * k))),
            max(0, min(255, int(c[2] * k))))


def _mix(a, b, t):
    return (int(a[0] + (b[0] - a[0]) * t), int(a[1] + (b[1] - a[1]) * t),
            int(a[2] + (b[2] - a[2]) * t))


IRON_K = _rgb(PALETTE["k"])
IRON_D = _rgb(PALETTE["K"])
IRON_M = _rgb(PALETTE["x"])
IRON_L = _rgb(PALETTE["G"])
IRON_H = _rgb(PALETTE["g"])
WOOD_D = _rgb(PALETTE["N"])
WOOD = _rgb(PALETTE["n"])
STRAW = _rgb(PALETTE["t"])
STRAW_D = _rgb(PALETTE["T"])
GOLD = _rgb(PALETTE["y"])
GOLD_PALE = _rgb(PALETTE["Y"])
EMBER = _rgb(PALETTE["o"])
EMBER_D = _rgb(PALETTE["r"])
BREW_D = _rgb(PALETTE["E"])
BREW = _rgb(PALETTE["e"])
BREW_U = _rgb(PALETTE["U"])
VIOLET = _rgb(PALETTE["P"])
SMOKE = _rgb(PALETTE["G"])
SMOKE_HI = _rgb(PALETTE["g"])

# Litir grid-anna (sama paletta; „.“ gegnsætt)
GRID_COLORS = {ch: _rgb(v) for ch, v in PALETTE.items()}
OBJ_DIM = 0.82                      # eldhúsið er lágstemmt: hlutir dekktir

# ── Uppröðun salarins (px miðað við innra gólf salarins) ──
POT_OFFSETS = (-88, -120, 88, 120, -56, 56)     # x pottsins frá miðju (fyrsti sem passar)
POT_RX, POT_RY = 23, 14             # bolur pottsins
POT_BODY_DY = 1                     # miðja bolsins undir efri brún innra gólfs
POT_RIM_DY = -11                    # barmur miðað við miðju bolsins
POT_RIM_RX, POT_RIM_RY = 22, 5
LIQ_RX, LIQ_RY = 19, 3              # yfirborðið innan barmsins
HEARTH_W, HEARTH_H = 56, 9          # hlóðir undir pottinum
CAGE_OFFSETS = (0, 36, -36, 72, -72)
CAGE_TOP_DY = -20                   # efri brún búrsins miðað við innra gólf (hangir á veggnum)
RACK_OFFSETS = (84, 116, -150, 150)
RACK_TOP_DY = -15
HANG_SACK_X = (0.07, 0.93, 0.78)    # hlutfall af breidd: pokar sem hanga á norðurvegg
SMALLPOT_DX = (-44, 40)             # smápottar við hlóðirnar (miðað við pottinn)
SMALLPOT_DY = 4
FLOOR_SACKS = (                     # (fx, fy, nafn, spegla): hlutfall af stærð salarins
    (0.03, 0.80, "g_sack_feet", False),
    (0.95, 0.66, "g_sack", True),
    (0.30, 0.93, "g_sack", False),
    (0.90, 0.92, "g_sack_feet", True),
    (0.04, 0.42, "g_sack", False),
)
BONE_SPOTS = ((0.02, 0.03), (0.94, 0.04), (0.02, 0.93), (0.60, 0.94), (0.97, 0.30))
STRAW_SPOT = (0.74, 0.90)           # hálmbæli Leppalúða (miðja)
STRAW_RX, STRAW_RY = 24, 9
STRAW_STRANDS = 150
STRAW_DIM = 0.55
CENTER_CLEAR_PX = 70                # merki salarins í miðju: ekkert skraut
GATE_CLEAR_TILES = 3
BRAZIER_CLEAR_TILES = 1
CAGE_SEEP_DOTS = 70                 # hlý korn á gólfi undir búrinu
CAGE_SEEP_LEN = 40

# ── Potturinn lifir ──
LIQ_FRAME_MS = 180                  # kraumið: 3 rammar
LIQ_FRAMES = 3
LIQ_GLOW_MULT = (50, 78, 52)          # seyðið glóir (ADD), áferðin sést enn
BUBBLES = 5
BUBBLE_HI = (190, 236, 170)
BUBBLE_PERIOD = (0.7, 1.25)         # s
STEAM_WISPS = 8
STEAM_PERIOD = (1.9, 2.9)           # s
STEAM_RISE = 30                     # px
STEAM_SIZE = (2, 6)                 # P24b: radíus stróksins (byrjun, lok)
STEAM_LOBES = ((0.0, 0.0, 1.0), (-0.65, 0.35, 0.7), (0.6, 0.25, 0.72))  # (dx, dy, r) × stærð
STEAM_GLOW = 0.9                   # gufan glóir dauft (sést líka í myrkri)
POT_GLOW_R = 36
POT_GLOW_COLOR = (26, 70, 38)
POT_GLOW_PULSE_MS = 1300
POT_EMBERS = 7
LID_RATTLE_MS = 50
GEYSER_DROPS = 28
GEYSER_MS = 900
GEYSER_COLUMN = (40, 120, 60)

# ── Sólarbúrið ──
CAGE_GLOW_PULSE_MS = 2300
CAGE_RAYS = 9                       # geislar flóðsins
CAGE_RAY_HALF_DEG = 78              # geislar breiðast niður frá búrinu ±78°
# P24b: stærra búr (keðja, rimlar, sól sem glóandi kúla) og hægir geislar milli rimla
CAGE_BIG = "g_cage_big"
CAGE_BIG_OPEN = "g_cage_big_open"
CAGE_BIG_TOP_DY = -16               # efri brún stóra búrsins (keðjan) miðað við innra gólf:
                                    # efst á sýnilegri framhlið veggjarins
CAGE_BIG_CX = 12                    # miðdálkur g_cage_big (sama x og miðja g_cage)
CAGE_SUN_BIG = (12, 17)             # miðja sólarinnar í g_cage_big
CAGE_SUN_GLOW_R = 12                # glóð kúlunnar sjálfrar (minni en gamli bjarminn)
CAGE_SUN_GLOW = (120, 92, 30)
CAGE_GAP_DEG = (-58, -24, 0, 24, 58)  # geislar sleppa út milli rimlanna (0° = beint niður)
CAGE_GAP_LEN = (30, 54)             # lengd geisla (px), sveiflast hægt
CAGE_GAP_PERIOD = (5.0, 8.5)        # s á sveiflu hvers geisla
CAGE_GAP_SWAY = 4.0                 # gráður sem geisli sveiflast
CAGE_GAP_COLOR = (92, 72, 24)       # dauft gull (ADD)

# ── Innkoma (ms frá upphafi innkomu; tímar úr kafla 12) ──
INTRO_STREAM = (0, 2900)            # gufustraumur frá pottinum að Grýlu
INTRO_STREAM_PUFFS = 16
INTRO_STREAM_TRAVEL = 1300
INTRO_CLOUD = (600, 3300)           # gufuský um fætur hennar
INTRO_CLOUD_PUFFS = 12
INTRO_SHADOW = (800, 3600)          # langi skugginn
INTRO_SHADOW_LEN = (96, 6)          # lengd (px) í byrjun og lok
INTRO_SHADOW_W = 26
INTRO_SHADOW_LEVELS = 8
INTRO_SHADOW_MULT = (118, 112, 128)

# ── Árásir ──
SACK_ARC_HALF = 70                  # hálfur bogi Pokasveiflu (140°)
SACK_TRAIL_R = (24, 50)             # radíus brúnu rákarinnar
SACK_TRAIL_FADE_MS = 650
SACK_DUST = 7
LADLE_SPIN_PX = 9                   # px á hvern 45° snúning
LADLE_TRAIL = 3
CHIPS = 7
CHIP_MS = 380
STOMP_DUST_PUFFS = 30
STOMP_DUST = ((120, 106, 88), (150, 134, 112), (96, 86, 74))
STOMP_DUST_GLOW = 0.22               # rykið sést dauft líka í myrkri
SUMMON_SMOKE = 9
SUMMON_SACK_MS = 700
ROAR_MS = 1000

# ── Myrkrið ──
DARK_LEVELS = 4
DARK_DEPTH = 96                     # px frá jaðri sem dekkingin nær
DARK_GAMMA = 1.7
DARK_TAPER = 56                     # px: dekkingin dofnar að miðlínum salarins
DARK_TAPER_MIN = 0.35
DARK_EDGE = 0.92                    # þekja við jaðarinn í hæsta þrepi
DARK_MULT = (22, 18, 32)            # litur dekkingar (margfaldað)
DARK_CREEP_S = 1.8                  # tími sem Myrkrið er að skríða inn
DARK_RETREAT_S = 0.35               # fjórðungur hörfar þegar eldstæði kviknar
TENDRILS_PER_Q = 5
TENDRIL_SEGS = 5
TENDRIL_LEN = (60, 128)
TENDRIL_W = (6, 10)
TENDRIL_COLOR = (5, 4, 9)
TENDRIL_EDGE = (34, 20, 50)
# P26: (s, s · 3.4, (1 − s)^0.8) fyrir hvern lið tentaklanna (fastar töflur)
_TENDRIL_SEG_TABLE = tuple((i / TENDRIL_SEGS, (i / TENDRIL_SEGS) * 3.4,
                            (1.0 - i / TENDRIL_SEGS) ** 0.8)
                           for i in range(TENDRIL_SEGS + 1))
SHREDS_PER_TENDRIL = 4
SHRED_MS = (450, 800)
CALL_RING_R = (9, 14)               # púlsandi hringur slökkts eldstæðis
CALL_PULSE_MS = 900
CALL_COLOR = (110, 72, 22)
BURST_MS = 600
BURST_R = 46
FLOOD_LEVELS = 4
FLOOD_COLOR = (92, 72, 26)
FLOOD_REACH = 1.25                  # fall-off flóðsins (× hæð salarins)
FLOOD_MAX = 0.8                     # þéttleiki flóðsins í hæsta þrepi
FLOOD_RISE_MS = 160
FLOOD_HOLD_MS = 1400
FLOOD_STUN_MS = 6000
FLOOD_HOLE_PAD = 1                  # P24b: flóðið nær ekki inn fyrir útlínu Grýlu og Sunnu

# ── Dauði ──
BEAM_LEVELS = 8                     # V12: 7 → 8 (geislamyndir og styrkþrep, Bayer-dither)
BEAM_HALF_DEG = (7, 96)             # hálf breidd geislans í byrjun og þegar hann fyllir salinn
BEAM_COLOR = (196, 156, 62)
BEAM_SHADES = tuple(_shade(BEAM_COLOR, i / (BEAM_LEVELS - 1)) for i in range(BEAM_LEVELS))
BEAM_FULL_AT = 0.72                 # hlutfall dauðans þegar geislinn nær yfir allan salinn
CAGE_SHARDS = 18

MAX_FX = 220                        # hámark áhrifa í einu

GLOW_BANDS = 4
# V12: Bayer-fylkið er sameiginlegt (render.dither.BAYER4, sömu gildi og áður)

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


_ALLOC = [0]
CACHE_MAX = 512                     # P26: þak á _CACHE (myndir)
_CACHE = _CappedCache(CACHE_MAX)


def alloc_count():
    """Fjöldi yfirborða sem viðbótin hefur búið til (próf: ekkert nýtt per ramma)."""
    return _ALLOC[0]


def _surface(size, key=False):
    _ALLOC[0] += 1
    s = pygame.Surface((max(1, int(size[0])), max(1, int(size[1]))))
    if key:
        s.fill(KEY)
        s.set_colorkey(KEY)
    else:
        s.fill(BLACK)
    return s


def _copy(s):
    _ALLOC[0] += 1
    return s.copy()


_HASH_MEMO = {}                     # P26: args -> _hash (hreint fall; þak HASH_MEMO_MAX)
HASH_MEMO_MAX = 8192


def _hash(*vals):
    hit = _HASH_MEMO.get(vals)
    if hit is not None:
        return hit
    h = _hash_now(vals)
    if len(_HASH_MEMO) >= HASH_MEMO_MAX:
        _HASH_MEMO.clear()
    _HASH_MEMO[vals] = h
    return h


def _hash_now(vals):
    x = 0x9E3779B9
    for v in vals:
        x = (x ^ (int(v) & 0xFFFFFFFF)) * 0x01000193 & 0xFFFFFFFF
        x ^= x >> 15
        x = (x * 0x2C1B3C6D) & 0xFFFFFFFF
        x ^= x >> 12
    return x / 4294967296.0


def show_seed(seed, floor_no):
    return ((int(seed) * SHOW_SEED_MUL + int(floor_no) * SHOW_FLOOR_MUL)
            ^ SHOW_SEED_SALT) & 0xFFFFFFFFFFFF


def grid_image(name, flip=False, dim=OBJ_DIM, outline=True):
    """Mynd úr grid (litir PALETTE dekktir um `dim`, 1 px dökk útlína), í cache."""
    key = ("grid", name, flip, dim, outline)
    img = _CACHE.get(key)
    if img is not None:
        return img
    grid = GRIDS[name] if name in GRIDS else P24B_GRIDS[name]
    w, h = len(grid[0]), len(grid)
    pad = 1 if outline else 0
    img = _surface((w + 2 * pad, h + 2 * pad), key=True)
    solid = set()
    for y, row in enumerate(grid):
        for x, ch in enumerate(row):
            if ch == "." or ch == "*":
                continue
            img.set_at((x + pad, y + pad), _shade(GRID_COLORS[ch], dim))
            solid.add((x, y))
    if outline:
        line = _shade(IRON_K, 1.0)
        for (x, y) in solid:
            for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                n = (x + dx, y + dy)
                if n not in solid:
                    img.set_at((n[0] + pad, n[1] + pad), line)
    if flip:
        _ALLOC[0] += 1
        img = pygame.transform.flip(img, True, False)
        img.set_colorkey(KEY)
    _CACHE[key] = img
    return img


def _bayer_surface(size):
    """Bayer-þröskuldar (4 × 4) sem gráskalamynd af stærð `size` (í cache)."""
    key = ("bayer", size)
    s = _CACHE.get(key)
    if s is not None:
        return s
    tile = _surface((4, 4))
    for y in range(4):
        for x in range(4):
            v = int((BAYER4[y][x] + 0.5) / 16 * 255)
            tile.set_at((x, y), (v, v, v))
    s = _surface(size)
    for y in range(0, size[1], 4):
        for x in range(0, size[0], 4):
            s.blit(tile, (x, y))
    _CACHE[key] = s
    return s


def dither_mask(gray, level):
    """Tvíundamaski (hvítt/svart) úr gráskalamynd: hvítt þar sem grátt × level er
    yfir Bayer-þröskuldinum. Aðeins blend-aðgerðir (hratt)."""
    size = gray.get_size()
    m = _copy(gray)
    v = max(0, min(255, int(round(level * 255))))
    m.fill((v, v, v), special_flags=pygame.BLEND_RGB_MULT)
    m.blit(_bayer_surface(size), (0, 0), special_flags=pygame.BLEND_RGB_SUB)
    tmp = _surface(size)
    for _ in range(8):
        tmp.blit(m, (0, 0))
        m.blit(tmp, (0, 0), special_flags=pygame.BLEND_RGB_ADD)
    return m


def _glow_image(r, color, level):
    """Bjarmi (ADD) í heilum þrepum (pixel art, engin slétt halli), checker aðeins á
    mjórri rönd milli þrepa; í cache."""
    key = ("glow", r, color, level)
    img = _CACHE.get(key)
    if img is not None:
        return img
    img = _surface((2 * r, 2 * r))
    for y in range(2 * r):
        for x in range(2 * r):
            d = math.hypot(x + 0.5 - r, y + 0.5 - r) / r
            if d >= 1.0:
                continue
            v = (1.0 - d) ** 1.6 * GLOW_BANDS
            band = int(v)
            frac = v - band
            if frac > 0.75 and (x + y) % 2:
                band += 1
            k = band / GLOW_BANDS * level
            if k > 0:
                img.set_at((x, y), _shade(color, k))
    _CACHE[key] = img
    return img


# ══ Pottur (teiknaður í kóða) ═══════════════════════
def _ellipse_pts(cx, cy, rx, ry):
    for y in range(-ry, ry + 1):
        for x in range(-rx, rx + 1):
            if (x / (rx + 0.5)) ** 2 + (y / (ry + 0.5)) ** 2 <= 1.0:
                yield cx + x, cy + y, x / (rx + 0.5), y / (ry + 0.5)


def draw_pot(surf, bx, by, cold=False):
    """Risapotturinn á hlóðum: hlóðir, bolur með skyggingu í þrepum, fætur, eyru og
    barmur. `cold`: kaldur pottur (skán í stað seyðis, aska í stað glóðar)."""
    # skuggi og sót á gólfi kringum hlóðirnar
    hy = by + POT_RY - 1
    for x, y, nx, ny in _ellipse_pts(bx, hy + 3, HEARTH_W // 2 + 6, 6):
        if (x + y) % 2 == 0 or abs(nx) < 0.75:
            surf.fill(_shade(IRON_K, 1.0), (x, y, 1, 1))
    # hlóðir: steinar í boga undir pottinum
    rng = random.Random(bx * 31 + by)
    stones = 9
    for i in range(stones):
        f = i / (stones - 1)
        sx = int(bx - HEARTH_W // 2 + f * HEARTH_W)
        sy = int(hy + 2 - 3 * math.sin(f * math.pi))
        w, h = rng.randint(5, 7), rng.randint(3, 5)
        r = pygame.Rect(sx - w // 2, sy - h // 2, w, h)
        surf.fill(IRON_M, r)
        surf.fill(IRON_L, (r.x + 1, r.y, r.w - 2, 1))
        surf.fill(IRON_D, (r.x, r.bottom - 1, r.w, 1))
    # eldhólf: glóð eða aska milli steinanna
    for x in range(bx - 17, bx + 18):
        for y in range(hy - 1, hy + 4):
            h = _hash(x, y, 5)
            if cold:
                c = IRON_L if h < 0.25 else (IRON_M if h < 0.6 else IRON_D)
            else:
                c = EMBER if h < 0.18 else (EMBER_D if h < 0.5 else _shade(EMBER_D, 0.45))
            surf.fill(c, (x, y, 1, 1))
    # fætur
    for dx in (-15, 0, 15):
        surf.fill(IRON_K, (bx + dx - 1, by + POT_RY - 2, 3, 4))
        surf.fill(IRON_M, (bx + dx - 1, by + POT_RY - 2, 1, 3))
    # bolur: lýstur ofan frá vinstri, þrep
    for x, y, nx, ny in _ellipse_pts(bx, by, POT_RX, POT_RY):
        nz = math.sqrt(max(0.0, 1.0 - nx * nx - ny * ny))
        light = -0.55 * nx - 0.45 * ny + 0.55 * nz
        if light > 0.62:
            c = IRON_L
        elif light > 0.34:
            c = IRON_M
        elif light > 0.02:
            c = IRON_D
        else:
            c = IRON_K
        if 0.34 < light <= 0.62 and (x + y) % 2:
            c = IRON_D if light < 0.45 else IRON_L
        if not cold and ny < -0.55 and (x + y) % 2 == 0 and abs(nx) < 0.8:
            c = _mix(c, BREW_D, 0.55)       # seyðið speglast í efri brún bolsins
        surf.fill(c, (x, y, 1, 1))
    # brún bolsins (útlína)
    pygame.draw.ellipse(surf, IRON_K, (bx - POT_RX - 1, by - POT_RY - 1,
                                       2 * POT_RX + 3, 2 * POT_RY + 3), 1)
    # glampi
    surf.fill(IRON_H, (bx - 14, by - 2, 1, 5))
    surf.fill(IRON_L, (bx - 13, by - 5, 1, 2))
    surf.fill(IRON_L, (bx - 15, by + 3, 1, 2))
    # eyru
    for side in (-1, 1):
        ex = bx + side * (POT_RX + 1)
        pygame.draw.rect(surf, IRON_K, (ex - 2, by - 10, 5, 6), 1)
        surf.fill(IRON_L, (ex - 1 if side < 0 else ex + 1, by - 9, 1, 3))
    # barmur
    ry = by + POT_RIM_DY
    pygame.draw.ellipse(surf, IRON_K, (bx - POT_RIM_RX - 1, ry - POT_RIM_RY - 1,
                                       2 * POT_RIM_RX + 3, 2 * POT_RIM_RY + 3))
    pygame.draw.ellipse(surf, IRON_M, (bx - POT_RIM_RX, ry - POT_RIM_RY,
                                       2 * POT_RIM_RX + 1, 2 * POT_RIM_RY + 1))
    pygame.draw.ellipse(surf, IRON_L, (bx - POT_RIM_RX, ry - POT_RIM_RY,
                                       2 * POT_RIM_RX + 1, 2 * POT_RIM_RY + 1), 1)
    # innra borð og seyðið (eða köld skán)
    inner = pygame.Rect(bx - LIQ_RX - 1, ry - LIQ_RY - 1, 2 * LIQ_RX + 3, 2 * LIQ_RY + 3)
    pygame.draw.ellipse(surf, IRON_K, inner)
    liq = pygame.Rect(bx - LIQ_RX, ry - LIQ_RY, 2 * LIQ_RX + 1, 2 * LIQ_RY + 1)
    if cold:
        pygame.draw.ellipse(surf, _shade(BREW_U, 0.45), liq)
        for i in range(9):
            surf.fill(_shade(IRON_L, 0.8), (bx - 12 + i * 3, ry - 1 + (i % 2), 2, 1))
    else:
        pygame.draw.ellipse(surf, BREW_D, liq)
        pygame.draw.ellipse(surf, _shade(BREW_D, 0.7), liq, 1)


def liquid_frame(i, cold=False):
    """Kraumandi yfirborð seyðisins (rammi i af LIQ_FRAMES), í cache."""
    key = ("liq", i)
    img = _CACHE.get(key)
    if img is not None:
        return img
    w, h = 2 * LIQ_RX + 1, 2 * LIQ_RY + 1
    img = _surface((w, h), key=True)
    pygame.draw.ellipse(img, BREW_D, (0, 0, w, h))
    rng = random.Random(1000 + i)
    for _ in range(14):
        x = rng.randint(2, w - 3)
        y = rng.randint(0, h - 1)
        if (((x - LIQ_RX) / (LIQ_RX + 0.5)) ** 2 + ((y - LIQ_RY) / (LIQ_RY + 0.5)) ** 2) > 1:
            continue
        img.fill(BREW if rng.random() < 0.55 else BREW_U, (x, y, rng.randint(1, 3), 1))
    for _ in range(2):
        x = rng.randint(4, w - 6)
        img.fill(_rgb(PALETTE["Y"]) if i == 1 else BREW, (x, rng.randint(0, h - 1), 1, 1))
    _CACHE[key] = img
    return img


def ladle_frame(k):
    """Sleif snúin um k × 45° (nearest; í cache)."""
    key = ("ladle", k % 8)
    img = _CACHE.get(key)
    if img is not None:
        return img
    base = grid_image("g_ladle", dim=1.0)
    _ALLOC[0] += 1
    img = pygame.transform.rotate(base, -45 * (k % 8))
    img.set_colorkey(KEY)
    _CACHE[key] = img
    return img


def puff_image(r, color):
    """Reykhnoðri (dithered hringur), í cache (litur í 8-þrepum: fáir lyklar)."""
    color = (color[0] & ~7, color[1] & ~7, color[2] & ~7)
    key = ("puff", r, color)
    img = _CACHE.get(key)
    if img is not None:
        return img
    img = _surface((2 * r + 1, 2 * r + 1), key=True)
    for y in range(2 * r + 1):
        for x in range(2 * r + 1):
            d = math.hypot(x - r, y - r)
            if d > r + 0.3:
                continue
            if d > r - 1.2 and (x + y) % 2:
                continue
            c = color if d > r * 0.45 else _shade(color, 1.18)
            img.set_at((x, y), c)
    _CACHE[key] = img
    return img


# V50: (stærðir, grunnlitur) skammlífra hnoðra (`_add("dust"|"smoke", …)`); `_draw_fx`
# teiknar þá með puff_image(max(1, int(size · (0,6 + 0,8 u))), _shade(litur, 1 − 0,4 u)).
FX_PUFFS = (((3, 4, 5), (104, 92, 76)), ((3,), (90, 84, 78)), ((3, 4, 5), SMOKE))
WARM_STEPS = 2048
_WARM_PUFFS = []                    # lyklar puff_image sem eru hitaðir (reiknaðir einu sinni)


def _puff_keys():
    if _WARM_PUFFS:
        return _WARM_PUFFS
    keys = {}
    for sizes, color in FX_PUFFS:
        for size in sizes:
            for i in range(WARM_STEPS):
                u = i / WARM_STEPS
                s = max(1, int(size * (0.6 + 0.8 * u)))
                keys[(s, _shade(color, 1.0 - 0.4 * u))] = True
    for i in range(STOMP_DUST_PUFFS):                       # rykhringur Stapps
        size = 3 + int(_hash(i, 23) * 3)
        col = STOMP_DUST[i % 3]
        keys[(size, col)] = True
        keys[(size, _shade(col, STOMP_DUST_GLOW))] = True
    _WARM_PUFFS.extend(keys)
    return _WARM_PUFFS


def warm_puffs():
    """V50: allir hnoðrar sem árásir Grýlu geta teiknað smíðaðir í einu við hleðslu hæðar
    hennar (fastur staður), svo fyrsti hnoðri nýs lits/stærðar smíði enga mynd í miðjum
    bardaga. Myndirnar eru hrein föll af lyklinum: útkoman er sú sama."""
    for s, c in _puff_keys():
        puff_image(s, c)


def steam_image(r, color, level):
    """P24b: mjúkur gufustrókur: hnoðri úr þremur hringjum (STEAM_LOBES) með ljósari
    toppi og dithered jaðri; `level` 0–2 þynnir hann (köflótt, strjált). Í cache (litur
    í 8-þrepum: fáir lyklar)."""
    color = (color[0] & ~7, color[1] & ~7, color[2] & ~7)
    key = ("steam", r, color, level)
    img = _CACHE.get(key)
    if img is not None:
        return img
    pad = r + 2
    size = 2 * pad + 1
    img = _surface((size, size), key=True)
    hi = _shade(color, 1.22)
    lobes = [(pad + dx * r, pad + dy * r, max(1.0, k * r + 0.4)) for dx, dy, k in STEAM_LOBES]
    for y in range(size):
        for x in range(size):
            best = None
            for cx, cy, rr in lobes:
                d = math.hypot(x - cx, y - cy) / rr
                if best is None or d < best:
                    best = d
            if best > 1.0:
                continue
            edge = best > 0.72
            if edge and (x + y) % 2:
                continue
            if level == 1 and (x + y) % 2:
                continue
            if level >= 2 and (x % 2 or (y + x // 2) % 2):
                continue
            top = y < pad - r * 0.25
            img.set_at((x, y), hi if top and not edge else color)
    _CACHE[key] = img
    return img


# ══ Viðbótin ═══════════════════════════════════════
class _Fx:
    """Eitt skammlíft áhrif (staða reiknuð úr aldri)."""
    __slots__ = ("kind", "x", "y", "vx", "vy", "t0", "life", "size", "color", "g")

    def __init__(self, kind, x, y, vx, vy, t0, life, size, color, g=0.0):
        self.kind, self.x, self.y, self.vx, self.vy = kind, x, y, vx, vy
        self.t0, self.life, self.size, self.color, self.g = t0, life, size, color, g


class ShowGrylaAddon(Addon):
    order = 27

    def __init__(self, run):
        super().__init__(run)
        self.t = 0.0
        self.active = False         # hæð Grýlu (utan prufuherbergis)
        self.layout = None
        self.rng = random.Random(0)
        self.seed = 0
        self.gryla = None           # Grýla meðan hún er til (líka í dauðanum)
        self.cold = False           # potturinn kólnaður og búrið opið (bakað)
        self.heat = 1.0             # 1 = kraumar, 0 = kaldur
        self.fx = []
        self.reach = [0.0, 0.0, 0.0, 0.0]   # Myrkrið í hverjum fjórðungi (0..1)
        self.flood_t0 = None        # þegar Myrkrið rifnaði (self.t)
        self.geyser_t0 = None
        self.roar_t0 = None
        self._last = {}             # síðasta ástand Grýlu (fyrir breytingar)
        self._lit = {}              # id(eldstæði) -> logaði síðast
        self._ladles = {}           # id(skot) -> (x, y, vx, vy, traveled)
        self._sons = set()
        self._sack = None           # (x, y, stefna°, drægni) síðustu Pokasveiflu
        self._sack_end_t = None
        self._cage_under = None     # veggurinn undir búrinu (fyrir opna búrið)
        self._flood_buf = None      # P24b: flóðið með útlínum Grýlu og Sunnu klipptum úr
        self._holes = {}            # P24b: (rammi) -> gríma útlínu
        self._alpha = 1.0

    # ── Hæð ──────────────────────────────────────
    def _floor_active(self):
        run = self.run
        if getattr(run, "test_room", False) or run.floor is None \
                or getattr(run.floor, "boss_room", None) is None:
            return False
        biome = getattr(run, "biome", None) or run.ctx.biome
        return getattr(biome, "boss", None) == GRYLA_ID

    def on_floor(self):
        self.active = self._floor_active()
        self.t = 0.0
        self.gryla = None
        self.cold = False
        self.heat = 1.0
        self.fx = []
        self.reach = [0.0, 0.0, 0.0, 0.0]
        self.flood_t0 = self.geyser_t0 = self.roar_t0 = None
        self._last = {}
        self._lit = {}
        self._ladles = {}
        self._sons = set()
        self._sack = None
        self._sack_end_t = None
        if not self.active:
            self.layout = None
            return
        run = self.run
        self.seed = show_seed(run.ctx.seed, run.ctx.biome_index)
        self.rng = random.Random(self.seed)
        if self.layout is None or self.layout.get("floor") is not run.floor:
            self.layout = self._make_layout()
        warm_puffs()                    # V50: skyndiminnið hitað á föstum stað

    # ── Uppröðun ─────────────────────────────────
    def _make_layout(self):
        run = self.run
        floor = run.floor
        hall = floor.boss_room
        X0, Y0 = hall.x * TILE, hall.y * TILE
        W, H = hall.w * TILE, hall.h * TILE
        cx, cy = X0 + W // 2, Y0 + H // 2
        lay = dict(floor=floor, X0=X0, Y0=Y0, W=W, H=H, cx=cx, cy=cy, hall=hall)
        gate_tiles = set()
        for g in getattr(run, "boss_gates", ()) or ():
            gate_tiles.update(tuple(t) for t in g.tiles)
        near_gate = set()
        for gx, gy in gate_tiles:
            for dy in range(-GATE_CLEAR_TILES, GATE_CLEAR_TILES + 1):
                for dx in range(-GATE_CLEAR_TILES, GATE_CLEAR_TILES + 1):
                    near_gate.add((gx + dx, gy + dy))
        braz = [floor.tile_at(b.pos) for b in run.hall_braziers()]
        near_braz = set()
        for bx, by in braz:
            for dy in range(-BRAZIER_CLEAR_TILES, BRAZIER_CLEAR_TILES + 1):
                for dx in range(-BRAZIER_CLEAR_TILES, BRAZIER_CLEAR_TILES + 1):
                    near_braz.add((bx + dx, by + dy))
        protected = set(gate_tiles) | set(braz)
        for ty in range(hall.y - 2, hall.y + hall.h + 2):
            for tx in range(hall.x - 2, hall.x + hall.w + 2):
                if floor.in_bounds(tx, ty) and floor.tiles[ty][tx] in (
                        T_BONES, T_DOOR, T_CRACK, T_ICE):
                    protected.add((tx, ty))
        lay["protected"] = sorted(protected)
        used = []

        def free(rect, wall_ok=False):
            r = pygame.Rect(rect)
            if any(r.colliderect(u) for u in used):
                return False
            if math.hypot(r.centerx - cx, r.centery - cy) < CENTER_CLEAR_PX:
                return False
            for ty in range(r.top // TILE, (r.bottom - 1) // TILE + 1):
                for tx in range(r.left // TILE, (r.right - 1) // TILE + 1):
                    t = (tx, ty)
                    if t in near_gate or t in near_braz or t in protected:
                        return False
                    if not floor.in_bounds(tx, ty):
                        return False
                    tile = floor.tiles[ty][tx]
                    if hall.contains_tile(tx, ty):
                        if tile != T_FLOOR:
                            return False
                    elif not (wall_ok and tile == T_WALL):
                        return False
            return True

        # risapotturinn við norðurvegg
        lay["pot"] = None
        for off in POT_OFFSETS:
            bx, by = cx + off, Y0 + POT_BODY_DY
            rect = (bx - HEARTH_W // 2 - 6, Y0 - 15, HEARTH_W + 12, 15 + POT_RY + 6)
            if free(rect, wall_ok=True):
                lay["pot"] = (bx, by)
                used.append(pygame.Rect(rect))
                break
        # sólarbúrið hátt á norðurveggnum
        lay["cage"] = None
        cw, ch = len(GRIDS["g_cage"][0]), len(GRIDS["g_cage"])
        for off in CAGE_OFFSETS:
            x = cx + off - cw // 2
            rect = (x - 1, Y0 + CAGE_TOP_DY, cw + 2, ch + 1)
            r = pygame.Rect(rect)
            ok = not any(r.colliderect(u) for u in used) and all(
                (tx, (Y0 - 1) // TILE) not in near_gate and
                floor.in_bounds(tx, (Y0 - 1) // TILE) and
                floor.tiles[(Y0 - 1) // TILE][tx] == T_WALL
                for tx in range(r.left // TILE, (r.right - 1) // TILE + 1))
            if ok:
                lay["cage"] = (x, Y0 + CAGE_TOP_DY)
                used.append(r)
                break
        # sleifahengi
        lay["rack"] = None
        rw, rh = len(GRIDS["g_rack"][0]), len(GRIDS["g_rack"])
        for off in RACK_OFFSETS:
            x = cx + off - rw // 2
            rect = (x, Y0 + RACK_TOP_DY, rw, rh)
            r = pygame.Rect(rect)
            row = (Y0 - 1) // TILE
            ok = not any(r.colliderect(u) for u in used) and all(
                (tx, row) not in near_gate and floor.in_bounds(tx, row)
                and floor.tiles[row][tx] == T_WALL
                for tx in range(r.left // TILE, (r.right - 1) // TILE + 1))
            if ok:
                lay["rack"] = (x, Y0 + RACK_TOP_DY)
                used.append(r)
                break
        # smápottar við hlóðirnar
        lay["smallpots"] = []
        if lay["pot"] is not None:
            sw, sh = len(GRIDS["g_smallpot"][0]), len(GRIDS["g_smallpot"])
            for dx in SMALLPOT_DX:
                x = lay["pot"][0] + dx - sw // 2
                y = Y0 + SMALLPOT_DY
                rect = (x, y - 3, sw, sh + 3)
                if free(rect):
                    lay["smallpots"].append((x, y))
                    used.append(pygame.Rect(rect))
        # pokar sem hanga á norðurvegg
        lay["hang"] = []
        hw, hh = len(GRIDS["g_sack_hang"][0]), len(GRIDS["g_sack_hang"])
        row = (Y0 - 1) // TILE
        for fx in HANG_SACK_X:
            x = int(X0 + fx * W) - hw // 2
            r = pygame.Rect(x, Y0 - 15, hw, hh)
            if any(r.colliderect(u) for u in used):
                continue
            if all((tx, row) not in near_gate and floor.in_bounds(tx, row)
                   and floor.tiles[row][tx] == T_WALL
                   for tx in range(r.left // TILE, (r.right - 1) // TILE + 1)):
                lay["hang"].append((x, Y0 - 15))
                used.append(r)
        # hálmbæli Leppalúða
        lay["straw"] = None
        sx, sy = int(X0 + STRAW_SPOT[0] * W), int(Y0 + STRAW_SPOT[1] * H)
        rect = (sx - STRAW_RX, sy - STRAW_RY, 2 * STRAW_RX, 2 * STRAW_RY)
        if free(rect):
            lay["straw"] = (sx, sy)
            used.append(pygame.Rect(rect))
        # pokar á gólfinu
        lay["sacks"] = []
        for fx, fy, name, flip in FLOOR_SACKS:
            w, h = len(GRIDS[name][0]) + 2, len(GRIDS[name]) + 2
            x = int(X0 + fx * W) - w // 2
            y = int(Y0 + fy * H) - h // 2
            x = max(X0, min(X0 + W - w, x))
            y = max(Y0, min(Y0 + H - h, y))
            if free((x, y, w, h)):
                lay["sacks"].append((x, y, name, flip))
                used.append(pygame.Rect(x, y, w, h))
        # beinahrúgur
        lay["bones"] = []
        bw, bh = len(GRIDS["g_bones"][0]) + 2, len(GRIDS["g_bones"]) + 2
        for fx, fy in BONE_SPOTS:
            x = max(X0, min(X0 + W - bw, int(X0 + fx * W) - bw // 2))
            y = max(Y0, min(Y0 + H - bh, int(Y0 + fy * H) - bh // 2))
            if free((x, y, bw, bh)):
                lay["bones"].append((x, y, len(lay["bones"]) % 2 == 1))
                used.append(pygame.Rect(x, y, bw, bh))
        # fjórðungar og eldstæði þeirra
        lay["quads"] = [self._quad_rect(lay, q) for q in range(4)]
        # fálmarar
        rng = random.Random(self.seed ^ 0x51DE)
        tendrils = []
        for q in range(4):
            right, bottom = q % 2 == 1, q >= 2
            for i in range(TENDRILS_PER_Q):
                horiz = i % 2 == 0          # á láréttum jaðri (norður/suður)
                f = (i // 2 + 0.25 + 0.5 * rng.random()) / ((TENDRILS_PER_Q + 1) // 2)
                if horiz:
                    x = cx + (f if right else -f) * (W // 2)
                    y = Y0 + H if bottom else Y0
                else:
                    x = X0 + W if right else X0
                    y = cy + (f if bottom else -f) * (H // 2)
                ang = math.atan2(cy - y, cx - x) + (rng.random() - 0.5) * 0.7
                length = rng.uniform(*TENDRIL_LEN) * (0.8 if horiz else 1.0)
                tendrils.append(dict(q=q, x=x, y=y, a=ang, len=length,
                                     w=rng.randint(*TENDRIL_W), ph=rng.random() * 6.283,
                                     sp=rng.uniform(1.4, 2.6), amp=rng.uniform(5, 11)))
        lay["tendrils"] = tendrils
        return lay

    @staticmethod
    def _quad_rect(lay, q):
        """Fjórðungur q (0 NV, 1 NA, 2 SV, 3 SA) í heimshnitum, með veggbrún að utan."""
        X0, Y0, W, H, cx, cy = lay["X0"], lay["Y0"], lay["W"], lay["H"], lay["cx"], lay["cy"]
        m = TILE
        x0 = X0 - m if q % 2 == 0 else cx
        x1 = cx if q % 2 == 0 else X0 + W + m
        y0 = Y0 - m if q < 2 else cy
        y1 = cy if q < 2 else Y0 + H + m
        return pygame.Rect(x0, y0, x1 - x0, y1 - y0)

    def quadrant_of(self, pos):
        lay = self.layout
        return (1 if pos[0] >= lay["cx"] else 0) + (2 if pos[1] >= lay["cy"] else 0)

    # ── Bökun ────────────────────────────────────
    def bake_floor(self, surf):
        if surf is None:
            return
        if not self.active or self.layout is None or self.layout.get("floor") is not self.run.floor:
            self.active = self._floor_active()
            if not self.active:
                return
            self.seed = show_seed(self.run.ctx.seed, self.run.ctx.biome_index)
            self.layout = self._make_layout()
        self._bake(surf, cold=self.cold)

    def _snapshot(self, surf):
        out = []
        for tx, ty in self.layout["protected"]:
            r = pygame.Rect(tx * TILE, ty * TILE, TILE, TILE)
            if surf.get_rect().contains(r):
                _ALLOC[0] += 1
                out.append((r.topleft, surf.subsurface(r).copy()))
        return out

    def _bake(self, surf, cold=False):
        lay = self.layout
        saved = self._snapshot(surf)
        rng = random.Random(self.seed ^ 0xBA4E)
        if lay["straw"] is not None:
            self._bake_straw(surf, *lay["straw"], rng)
        for x, y, flip in lay["bones"]:
            surf.blit(grid_image("g_bones", flip=flip), (x, y))
        for x, y, name, flip in lay["sacks"]:
            surf.blit(grid_image(name, flip=flip), (x, y))
        for x, y in lay["hang"]:
            surf.blit(grid_image("g_sack_hang"), (x, y))
        if lay["rack"] is not None:
            surf.blit(grid_image("g_rack"), lay["rack"])
        if lay["pot"] is not None:
            draw_pot(surf, *lay["pot"], cold=cold)
        for x, y in lay["smallpots"]:
            surf.blit(grid_image("g_smallpot"), (x - 1, y - 1))
        if lay["cage"] is not None:
            r = self._cage_rect().clip(surf.get_rect())
            _ALLOC[0] += 1
            self._cage_under = (r.topleft, surf.subsurface(r).copy())
            self._bake_cage(surf, cold, rng)
        for pos, img in saved:
            surf.blit(img, pos)

    def _bake_straw(self, surf, sx, sy, rng):
        # dæld í miðju, strá í allar áttir
        for _ in range(STRAW_STRANDS):
            a = rng.random() * 6.283
            d = math.sqrt(rng.random())
            x = sx + math.cos(a) * d * STRAW_RX
            y = sy + math.sin(a) * d * STRAW_RY
            ln = rng.randint(2, 4)
            ang = rng.random() * 3.14
            c = _shade(STRAW if rng.random() < 0.45 else STRAW_D, STRAW_DIM * (0.7 + 0.3 * d))
            for k in range(ln):
                surf.fill(c, (int(x + math.cos(ang) * k), int(y + math.sin(ang) * k * 0.5), 1, 1))
        for x, y, nx, ny in _ellipse_pts(sx + 2, sy, STRAW_RX // 2, STRAW_RY // 2):
            if (x + y) % 2 == 0:
                surf.fill(_shade(STRAW_D, 0.45), (x, y, 1, 1))

    def _cage_big_pos(self):
        """Efra vinstra horn stóra búrsins (P24b): sólin á sama stað og í gamla búrinu,
        keðjan nær upp á vegginn og búrið aðeins niður fyrir brún hans."""
        x, _ = self.layout["cage"]
        cx = x + len(GRIDS["g_cage"][0]) // 2
        return cx - CAGE_BIG_CX, self.layout["Y0"] + CAGE_BIG_TOP_DY

    def _cage_sun(self):
        """Miðja sólarinnar í búrinu (heimshnit)."""
        bx, by = self._cage_big_pos()
        return bx + CAGE_SUN_BIG[0], by + CAGE_SUN_BIG[1]

    def _cage_rect(self):
        """Svæðið sem búrið (gamla og stóra, með útlínu) þekur."""
        x, y = self.layout["cage"]
        old = pygame.Rect(x - 1, y - 1, len(GRIDS["g_cage"][0]) + 2, len(GRIDS["g_cage"]) + 2)
        bx, by = self._cage_big_pos()
        big = pygame.Rect(bx - 1, by - 1, len(P24B_GRIDS[CAGE_BIG][0]) + 2,
                          len(P24B_GRIDS[CAGE_BIG]) + 2)
        return old.union(big)

    def _bake_cage(self, surf, cold, rng):
        x, y = self.layout["cage"]
        name = CAGE_BIG_OPEN if cold else CAGE_BIG
        img = grid_image(name, dim=0.9 if cold else 1.0)
        bx, by = self._cage_big_pos()
        surf.blit(img, (bx - 1, by - 1))
        if cold:
            return
        # dauft gull seytlar niður á gólfið undir búrinu
        cx = x + len(GRIDS["g_cage"][0]) // 2
        top = by + len(P24B_GRIDS[CAGE_BIG]) - 1        # P24b: undir stóra búrinu
        for _ in range(CAGE_SEEP_DOTS):
            d = rng.random() ** 1.6
            yy = int(top + d * CAGE_SEEP_LEN)
            spread = 3 + d * 14
            xx = int(cx + (rng.random() - 0.5) * 2 * spread)
            if (xx + yy) % 2:
                continue
            surf.fill(_shade(GOLD, 0.30 * (1.0 - d) + 0.08), (xx, yy, 1, 1))

    def _bake_aftermath(self):
        """Grýla er dáin: kaldur pottur og opið búr bökuð á run.floor_image."""
        run = self.run
        surf = getattr(run, "floor_image", None)
        if surf is None or self.layout is None or getattr(run, "_floor_image_of", run.floor) \
                is not run.floor:
            return
        lay = self.layout
        saved = self._snapshot(surf)
        if lay["pot"] is not None:
            draw_pot(surf, *lay["pot"], cold=True)
        if lay["cage"] is not None:
            # veggurinn undir gamla búrinu aftur og opið búr ofan á
            if self._cage_under is not None:
                surf.blit(self._cage_under[1], self._cage_under[0])
            self._bake_cage(surf, True, None)
        for pos, img in saved:
            surf.blit(img, pos)

    # ── Uppfærsla ────────────────────────────────
    def _gryla_now(self):
        b = getattr(self.run, "boss", None)
        if b is not None and getattr(b, "boss_id", None) == GRYLA_ID:
            return b
        return None

    def update(self, dt):
        if not self.active or self.layout is None:
            return
        self.t += dt
        run = self.run
        g = self._gryla_now()
        if g is not None and g is not self.gryla:
            self.gryla = g
            self._last = {}
            self._sons = set(id(e) for e in getattr(run, "enemies", ()))
        g = self.gryla
        if g is not None:
            self._watch(g, dt)
            if not g.alive and self._gryla_now() is not g:
                if not self.cold:
                    self.cold = True
                    self._bake_aftermath()
                self.gryla = None
        if self.fx:
            t = self.t
            self.fx = [f for f in self.fx if t - f.t0 < f.life]

    def _add(self, *args, **kw):
        if len(self.fx) >= MAX_FX:
            self.fx.pop(0)
        self.fx.append(_Fx(*args, **kw))

    def _darkness_on(self, g):
        if g.dead:
            return False
        return bool(g.shielded) or (g.pattern == "darkness" and g.fsm.state == "telegraph")

    def _watch(self, g, dt):
        run = self.run
        last = self._last
        t = self.t
        lay = self.layout
        # fasaskipti: potturinn gýs og hún öskrar
        if last.get("phase") is not None and g.phase > last["phase"]:
            self._geyser()
            self.roar_t0 = t
        last["phase"] = g.phase
        # dauði
        if g.dead and not last.get("dead"):
            self._death_start()
            if not self.cold:
                self.cold = True
                self._bake_aftermath()
        last["dead"] = g.dead
        if g.dead:
            self.heat = max(0.0, 1.0 - g.death_ms / 1600.0)
        # eldstæðin: kviknar → ljóshringur og fjórðungurinn hörfar
        dark = self._darkness_on(g)
        braz = run.hall_braziers()
        lit_q = [False, False, False, False]
        for b in braz:
            was = self._lit.get(id(b))
            q = self.quadrant_of(b.pos)
            if b.lit:
                lit_q[q] = True
                if was is False and (dark or g.dazed):
                    self._add("burst", b.pos.x, b.pos.y, 0, 0, t, BURST_MS / 1000.0, BURST_R,
                              GOLD)
            self._lit[id(b)] = bool(b.lit)
        # vönkuð: Myrkrið rifnar
        if g.dazed and not last.get("dazed"):
            self._tear()
            self.flood_t0 = t
        last["dazed"] = g.dazed
        if not g.dazed and not g.dead and self.flood_t0 is not None \
                and t - self.flood_t0 > FLOOD_STUN_MS / 1000.0:
            self.flood_t0 = None
        # Myrkrið í hverjum fjórðungi
        for q in range(4):
            target = 1.0 if (dark and not lit_q[q]) else 0.0
            r = self.reach[q]
            if target > r:
                r = min(target, r + dt / DARK_CREEP_S)
            elif target < r:
                r = max(target, r - dt / DARK_RETREAT_S)
            self.reach[q] = r
        if g.dazed or g.dead:
            self.reach = [0.0, 0.0, 0.0, 0.0]
        # Pokasveifla: stefna og lok (rykgusa)
        if g.pattern == "sack" and g.fsm.state in ("telegraph", "active"):
            for a in g.boss_attacks:
                if a.shape == "sector":
                    self._sack = (a.origin.x, a.origin.y, a.direction_deg, a.range_px)
        state_key = (g.pattern, g.fsm.state)
        if state_key == ("sack", "recover") and last.get("state") == ("sack", "active") \
                and self._sack is not None:
            self._sack_end_t = t
            self._sack_dust()
        last["state"] = state_key
        # sleifar: flísar þegar þær hverfa
        seen = {}
        for p in getattr(run.projectiles, "active", ()):
            if p.alive and p.source is g:
                seen[id(p)] = (p.pos.x, p.pos.y, p.velocity.x, p.velocity.y, p.traveled)
        for pid, (x, y, vx, vy, tr) in self._ladles.items():
            now = seen.get(pid)
            if now is None or now[4] < tr:
                self._chips(x, y, vx, vy)
        self._ladles = seen
        # synirnir: reykur og opinn poki
        for e in getattr(run, "enemies", ()):
            if id(e) in self._sons:
                continue
            self._sons.add(id(e))
            if getattr(e, "enemy_id", None) == SON_ID and not g.dead:
                self._summon_fx(e.pos.x, e.pos.y)

    # ── Áhrif sem verða til við atburði ───────────
    def _geyser(self):
        lay = self.layout
        if lay["pot"] is None:
            return
        self.geyser_t0 = self.t
        bx, by = lay["pot"]
        ly = by + POT_RIM_DY
        rng = self.rng
        for _ in range(GEYSER_DROPS):
            vx = rng.uniform(-38, 38)
            vy = -rng.uniform(70, 150)
            c = BREW if rng.random() < 0.6 else (GOLD_PALE if rng.random() < 0.2 else BREW_U)
            self._add("drop", bx + rng.uniform(-10, 10), ly, vx, vy, self.t,
                      rng.uniform(0.55, 0.95), rng.choice((1, 1, 2)), c, g=240.0)

    def _tear(self):
        lay = self.layout
        rng = self.rng
        t = self.t
        for td in lay["tendrils"]:
            q = td["q"]
            ln = td["len"] * max(0.35, self.reach[q])
            for k in range(SHREDS_PER_TENDRIL):
                s = (k + 0.5) / SHREDS_PER_TENDRIL
                x = td["x"] + math.cos(td["a"]) * ln * s
                y = td["y"] + math.sin(td["a"]) * ln * s
                sp = rng.uniform(60, 150)
                a = td["a"] + math.pi + rng.uniform(-0.9, 0.9)
                self._add("shred", x, y, math.cos(a) * sp, math.sin(a) * sp, t,
                          rng.uniform(*SHRED_MS) / 1000.0, rng.choice((2, 3, 3, 4)),
                          TENDRIL_COLOR)
        if lay["cage"] is not None:
            cx = lay["cage"][0] + len(GRIDS["g_cage"][0]) // 2
            self._add("burst", cx, lay["Y0"] - 6, 0, 0, t, 0.8, 70, GOLD)

    def _sack_dust(self):
        x, y, deg, rng_px = self._sack
        rng = self.rng
        end = math.radians(deg + SACK_ARC_HALF * self._sack_sign())
        for i in range(SACK_DUST):
            f = 0.55 + 0.45 * rng.random()
            a = end + rng.uniform(-0.5, 0.2) * self._sack_sign()
            px = x + math.cos(a) * rng_px * f
            py = y + math.sin(a) * rng_px * f
            self._add("dust", px, py, math.cos(a) * 18 + rng.uniform(-8, 8),
                      math.sin(a) * 12 - rng.uniform(4, 14), self.t,
                      rng.uniform(0.5, 0.9), rng.choice((3, 4, 4, 5)), (104, 92, 76))

    def _sack_sign(self):
        g = self.gryla
        return -1 if (g is not None and g.facing < 0) else 1

    def _chips(self, x, y, vx, vy):
        floor = self.run.floor
        sp = math.hypot(vx, vy) or 1.0
        ux, uy = vx / sp, vy / sp
        ahead = floor.tile_at((x + ux * 8, y + uy * 8))
        if not (floor.in_bounds(*ahead) and floor.is_wall(*ahead)):
            return
        rng = self.rng
        for _ in range(CHIPS):
            a = math.atan2(-uy, -ux) + rng.uniform(-1.1, 1.1)
            s = rng.uniform(30, 80)
            c = WOOD if rng.random() < 0.5 else IRON_L
            self._add("chip", x + ux * 4, y + uy * 4, math.cos(a) * s, math.sin(a) * s - 20,
                      self.t, CHIP_MS / 1000.0 * rng.uniform(0.7, 1.2), 1, c, g=160.0)
        self._add("dust", x + ux * 4, y + uy * 4, -ux * 10, -uy * 10 - 6, self.t, 0.5, 3,
                  (90, 84, 78))

    def _summon_fx(self, x, y):
        rng = self.rng
        self._add("sack", x, y + 6, 0, 0, self.t, SUMMON_SACK_MS / 1000.0, 0, WOOD)
        for i in range(SUMMON_SMOKE):
            a = i / SUMMON_SMOKE * 6.283 + rng.uniform(-0.3, 0.3)
            s = rng.uniform(14, 30)
            self._add("smoke", x, y + 2, math.cos(a) * s, math.sin(a) * s * 0.6 - 10, self.t,
                      rng.uniform(0.5, 0.85), rng.choice((3, 4, 4, 5)), SMOKE)

    def _death_start(self):
        lay = self.layout
        if lay["cage"] is None:
            return
        rng = self.rng
        cx = lay["cage"][0] + len(GRIDS["g_cage"][0]) // 2
        cy = lay["Y0"] - 8
        for _ in range(CAGE_SHARDS):
            a = rng.uniform(0.15, math.pi - 0.15)
            s = rng.uniform(50, 120)
            c = IRON_L if rng.random() < 0.5 else GOLD
            self._add("chip", cx, cy, math.cos(a) * s, math.sin(a) * s * 0.6 + 10, self.t,
                      rng.uniform(0.5, 0.9), rng.choice((1, 2)), c, g=150.0)
        self._add("burst", cx, cy, 0, 0, self.t, 0.9, 80, GOLD_PALE)

    # ── Hjálparföll teikningar ───────────────────
    def _drawing(self):
        return self.active and self.layout is not None and self.run.player is not None

    def _visible(self, wx, wy):
        run = self.run
        if getattr(run, "reveal_all", False):
            return True
        return run.floor.tile_at((wx, wy)) in run.visible

    def _pot_visible(self):
        lay = self.layout
        if lay["pot"] is None:
            return False
        bx, by = lay["pot"]
        return self._visible(bx, lay["Y0"] + 4)

    def _intro_ms(self):
        g = self.gryla
        if g is None or g.dead or g.fsm.state != "intro":
            return None
        return g.fsm.time_ms

    # ── draw_floor ──────────────────────────────
    def draw_floor(self, surf, cam, alpha):
        if not self._drawing():
            return
        ox, oy = int(cam[0]), int(cam[1])
        lay = self.layout
        if self.heat > 0 and lay["pot"] is not None and self._pot_visible():
            self._draw_pot_live(surf, ox, oy)
        if self.gryla is not None:
            ti = self._intro_ms()
            if ti is not None:
                self._draw_long_shadow(surf, ox, oy, ti)
            if any(r > 0.001 for r in self.reach):
                self._draw_darkness(surf, ox, oy)
            self._draw_stomp(surf, ox, oy)
        if self.fx:
            self._draw_fx(surf, ox, oy, ("shred", "sack"))

    def _rattle(self):
        """(dx, dy) loka og seyðis: glamra í Stappi og fasaskiptum."""
        g = self.gryla
        shaking = False
        if g is not None and not g.dead:
            shaking = g.stomp_ring is not None or g.fsm.state == "transition"
        if not shaking:
            return 0, 0
        k = int(self.t * 1000.0 // LID_RATTLE_MS)
        return (1 if k % 2 else -1), (-1 if k % 3 == 0 else 0)

    def _draw_pot_live(self, surf, ox, oy):
        lay = self.layout
        bx, by = lay["pot"]
        ly = by + POT_RIM_DY
        t = self.t
        rdx, rdy = self._rattle()
        if self.heat > 0.3:
            i = int(t * 1000.0 // LIQ_FRAME_MS) % LIQ_FRAMES
            surf.blit(liquid_frame(i), (bx - LIQ_RX - ox, ly - LIQ_RY - oy + min(0, rdy)))
            # loftbólur sem þenjast og springa
            for k in range(BUBBLES):
                period = BUBBLE_PERIOD[0] + (BUBBLE_PERIOD[1] - BUBBLE_PERIOD[0]) * _hash(k, 3)
                ph = _hash(k, 4)
                u = (t / period + ph) % 1.0
                cyc = int(t / period + ph)
                x = bx - LIQ_RX + 3 + int(_hash(k, cyc, 7) * (2 * LIQ_RX - 6)) - ox
                y = ly - oy + int((_hash(k, cyc, 8) - 0.5) * 2)
                if u < 0.45:
                    surf.fill(BREW, (x, y, 1, 1))
                elif u < 0.8:
                    fill_clipped(surf, BREW_D, (x - 1, y - 2, 3, 3))
                    fill_clipped(surf, BREW, (x - 1, y - 2, 2, 1))
                    surf.fill(BUBBLE_HI, (x - 1, y - 2, 1, 1))
                elif u < 0.92:
                    surf.fill(BUBBLE_HI, (x - 2, y - 2, 1, 1))
                    surf.fill(BUBBLE_HI, (x + 2, y - 2, 1, 1))
                    surf.fill(BREW, (x, y - 4, 1, 1))
                    fill_clipped(surf, BREW, (x - 1, y, 3, 1))
        for x, y in lay["smallpots"]:
            surf.blit(grid_image("g_lid"), (x + 1 + rdx - ox, y - 3 + rdy - oy))

    def _draw_long_shadow(self, surf, ox, oy, ti):
        a, b = INTRO_SHADOW
        if not (a <= ti < b) or self.layout["pot"] is None:
            return
        g = self.gryla
        f = (ti - a) / (b - a)
        level = min(INTRO_SHADOW_LEVELS - 1, int(f * INTRO_SHADOW_LEVELS))
        img, (dx, dy) = self._shadow_image(level)
        surf.blit(img, (int(g.pos.x) + dx - ox, int(g.pos.y + g.radius) + dy - oy),
                  special_flags=pygame.BLEND_RGB_MULT)

    def _shadow_image(self, level):
        """Langur skuggi frá fótum Grýlu, frá pottinum (bjarmi hans er bak við hana)."""
        g = self.gryla
        bx, by = self.layout["pot"]
        vx, vy = g.pos.x - bx, (g.pos.y + g.radius) - by
        n = math.hypot(vx, vy) or 1.0
        ux, uy = vx / n, vy / n
        key = ("shadow", level, round(ux, 2), round(uy, 2))
        hit = _CACHE.get(key)
        if hit is not None:
            return hit
        L0, L1 = INTRO_SHADOW_LEN
        length = L0 + (L1 - L0) * level / (INTRO_SHADOW_LEVELS - 1)
        half = INTRO_SHADOW_W / 2
        px, py = -uy, ux
        pts = [(px * half * 0.8, py * half * 0.8), (-px * half * 0.8, -py * half * 0.8),
               (ux * length - px * half * 1.2, uy * length - py * half * 1.2),
               (ux * length + px * half * 1.2, uy * length + py * half * 1.2)]
        minx = int(min(p[0] for p in pts)) - 2
        miny = int(min(p[1] for p in pts)) - 2
        maxx = int(max(p[0] for p in pts)) + 2
        maxy = int(max(p[1] for p in pts)) + 2
        img = _surface((maxx - minx, maxy - miny))
        img.fill(WHITE)
        shape = _surface(img.get_size())
        pygame.draw.polygon(shape, WHITE, [(x - minx, y - miny) for x, y in pts])
        pygame.draw.ellipse(shape, WHITE, (-minx - half, -miny - half * 0.5, 2 * half, half))
        for y in range(img.get_height()):
            for x in range(img.get_width()):
                if shape.get_at((x, y))[0] and ((x + y) % 2 == 0 or
                                                 abs((x + minx) * ux + (y + miny) * uy)
                                                 < length * 0.55):
                    img.set_at((x, y), INTRO_SHADOW_MULT)
        hit = (img, (minx, miny))
        _CACHE[key] = hit
        return hit

    def _dark_images(self, q):
        """DARK_LEVELS margföldunarmyndir fjórðungs q (dithered frá jöðrunum)."""
        key = ("dark", q, self.layout["quads"][q].size)
        hit = _CACHE.get(key)
        if hit is not None:
            return hit
        rect = self.layout["quads"][q]
        w, h = rect.size
        gray = _surface((w, h))
        right, bottom = q % 2 == 1, q >= 2
        # fjarlægð frá ytri jöðrunum (L-laga línur), gildi minnkar inn á við
        for d in range(DARK_DEPTH, -1, -1):
            v = (1.0 - d / DARK_DEPTH) ** DARK_GAMMA * DARK_EDGE
            c = (int(255 * v),) * 3
            xe = w - 1 - d if right else d
            ye = h - 1 - d if bottom else d
            if 0 <= ye < h:
                if right:
                    pygame.draw.line(gray, c, (0, ye), (xe, ye))
                else:
                    pygame.draw.line(gray, c, (xe, ye), (w - 1, ye))
            if 0 <= xe < w:
                if bottom:
                    pygame.draw.line(gray, c, (xe, 0), (xe, ye))
                else:
                    pygame.draw.line(gray, c, (xe, ye), (xe, h - 1))
        # mjúk skil að innri brúnum (miðlínum salarins)
        for vertical in (True, False):
            tp = _surface((w, h))
            tp.fill(WHITE)
            for i in range(DARK_TAPER):
                v = int(255 * (DARK_TAPER_MIN + (1.0 - DARK_TAPER_MIN) * i / DARK_TAPER))
                if vertical:
                    x = i if right else w - 1 - i
                    pygame.draw.line(tp, (v, v, v), (x, 0), (x, h - 1))
                else:
                    y = i if bottom else h - 1 - i
                    pygame.draw.line(tp, (v, v, v), (0, y), (w - 1, y))
            gray.blit(tp, (0, 0), special_flags=pygame.BLEND_RGB_MULT)
        out = []
        tint = (255 - DARK_MULT[0], 255 - DARK_MULT[1], 255 - DARK_MULT[2])
        for lv in range(1, DARK_LEVELS + 1):
            m = dither_mask(gray, lv / DARK_LEVELS)
            m.fill(tint, special_flags=pygame.BLEND_RGB_MULT)
            inv = _surface((w, h))
            inv.fill(WHITE)
            inv.blit(m, (0, 0), special_flags=pygame.BLEND_RGB_SUB)
            out.append(inv)
        _CACHE[key] = out
        return out

    def _draw_darkness(self, surf, ox, oy):
        lay = self.layout
        t = self.t
        for q in range(4):
            r = self.reach[q]
            if r <= 0.001:
                continue
            lv = min(DARK_LEVELS, max(1, int(math.ceil(r * DARK_LEVELS - 1e-6))))
            rect = lay["quads"][q]
            surf.blit(self._dark_images(q)[lv - 1], (rect.x - ox, rect.y - oy),
                      special_flags=pygame.BLEND_RGB_MULT)
        # P26: sömu reikniaðgerðir í sömu röð; föstu liðirnir (s, (1 − s)^0.8, cos/sin
        # hornsins) reiknaðir einu sinni.
        sin = math.sin
        line, circle = pygame.draw.line, pygame.draw.circle
        reach = self.reach
        segs = _TENDRIL_SEG_TABLE
        for td in lay["tendrils"]:
            r = reach[td["q"]]
            if r <= 0.02:
                continue
            ph = td["ph"]
            ln = td["len"] * r * (0.9 + 0.1 * sin(t * 0.8 + ph))
            a = td["a"]
            ca, sa = math.cos(a), sin(a)
            tsp = t * td["sp"]
            amp, tx0, ty0, tw = td["amp"], td["x"], td["y"], td["w"]
            wr = 0.55 + 0.45 * r
            prev = None
            prev_w = 0
            for s, s34, taper in segs:
                off = sin(tsp + s34 + ph) * amp * s
                x = tx0 + ca * ln * s - sa * off - ox
                y = ty0 + sa * ln * s + ca * off - oy
                w = max(1, int(round(tw * taper * wr)))
                pt = (int(x), int(y))
                if prev is not None:
                    line(surf, TENDRIL_COLOR, prev, pt, max(1, prev_w))
                if w >= 3:
                    circle(surf, TENDRIL_COLOR, pt, w // 2)
                prev, prev_w = pt, w
            # sogskál á oddinum
            surf.fill(TENDRIL_EDGE, (prev[0], prev[1], 1, 1))

    def _draw_stomp(self, surf, ox, oy, emissive=False):
        g = self.gryla
        ring = getattr(g, "stomp_ring", None)
        if ring is None or g.dead:
            return
        r = ring.radius
        if r < 4:
            return
        cx, cy = ring.center.x - ox, ring.center.y - oy
        rot = self.t * 0.6
        for i in range(STOMP_DUST_PUFFS):
            a = i / STOMP_DUST_PUFFS * 6.283 + rot + (_hash(i, 21) - 0.5) * 0.2
            rr = r - 3 - 4 * _hash(i, 22)
            x, y = int(cx + math.cos(a) * rr), int(cy + math.sin(a) * rr * 0.92)
            size = 3 + int(_hash(i, 23) * 3)
            col = STOMP_DUST[i % 3]
            if emissive:
                col = _shade(col, STOMP_DUST_GLOW)
            surf.blit(puff_image(size, col), (x - size, y - size))
        # troðið gólf: daufur innri hringur
        if r > 14 and not emissive:
            pygame.draw.circle(surf, (40, 36, 34), (int(cx), int(cy)), int(r - 10), 1)

    # ── draw_over ───────────────────────────────
    def draw_over(self, surf, cam, alpha):
        if not self._drawing():
            return
        ox, oy = int(cam[0]), int(cam[1])
        if self.heat > 0 and self.layout["pot"] is not None and self._pot_visible():
            self._draw_steam(surf, ox, oy)
        g = self.gryla
        if g is not None:
            ti = self._intro_ms()
            if ti is not None:
                self._draw_intro_steam(surf, ox, oy, ti)
            self._draw_sack_trail(surf, ox, oy)
            self._draw_ladles(surf, ox, oy)
            self._draw_roar(surf, ox, oy)
        if self.fx:
            self._draw_fx(surf, ox, oy, ("dust", "smoke", "chip", "drop"))

    def _draw_steam(self, surf, ox, oy, emissive=False):
        bx, by = self.layout["pot"]
        ly = by + POT_RIM_DY - 2
        t = self.t
        heat = self.heat
        n = STEAM_WISPS if heat > 0.5 else STEAM_WISPS // 2
        for k in range(n):
            period = STEAM_PERIOD[0] + (STEAM_PERIOD[1] - STEAM_PERIOD[0]) * _hash(k, 11)
            u = (t / period + _hash(k, 12)) % 1.0
            x0 = (_hash(k, 13) - 0.5) * 2 * (LIQ_RX - 3)
            x = bx + x0 + math.sin(u * 5.0 + k) * 3.0 * u - ox
            y = ly - u * STEAM_RISE - oy
            # P24b: mjúkir strókar sem stækka og þynnast (ekki tígullaga hnoðrar)
            size = STEAM_SIZE[0] + int(u * (STEAM_SIZE[1] - STEAM_SIZE[0]))
            level = 0 if u < 0.35 else (1 if u < 0.7 else 2)
            c = _mix((96, 150, 110), (70, 84, 80), round(u * 4) / 4)
            if emissive:
                c = _shade(c, STEAM_GLOW * heat * (1.0 - u) * 0.6)
            img = steam_image(size, c, level)
            half = img.get_width() // 2
            surf.blit(img, (int(x) - half, int(y) - half))

    def _draw_intro_steam(self, surf, ox, oy, ti, emissive=False):
        lay = self.layout
        if lay["pot"] is None:
            return
        g = self.gryla
        bx, by = lay["pot"]
        sx, sy = bx, by + POT_RIM_DY - 2
        gx, gy = g.pos.x, g.pos.y + g.radius - 4
        a, b = INTRO_STREAM
        if a <= ti < b:
            for i in range(INTRO_STREAM_PUFFS):
                start = a + i * (b - a - INTRO_STREAM_TRAVEL) / INTRO_STREAM_PUFFS
                u = (ti - start) / INTRO_STREAM_TRAVEL
                if not 0.0 <= u < 1.0:
                    continue
                bulge = math.sin(u * math.pi) * 18
                x = sx + (gx - sx) * u - bulge * 0.3 - ox
                y = sy + (gy - sy) * u - bulge - oy
                size = 2 + int(u * 3) + (i % 2)
                c = _mix((72, 120, 88), (88, 100, 96), round(u * 4) / 4)
                if emissive:
                    c = _shade(c, STEAM_GLOW * 0.6)
                surf.blit(puff_image(size, c), (int(x) - size, int(y) - size))
        a, b = INTRO_CLOUD
        if a <= ti < b:
            f = (ti - a) / (b - a)
            for i in range(INTRO_CLOUD_PUFFS):
                ang = i / INTRO_CLOUD_PUFFS * 6.283 + ti / 900.0
                rr = 14 + 10 * f + 4 * _hash(i, 31)
                x = gx + math.cos(ang) * rr - ox
                y = gy - 4 + math.sin(ang) * rr * 0.45 - oy - f * 6
                size = max(1, int(5 - 4 * f + _hash(i, 32) * 2))
                if f > 0.6 and (i + int(ti // 80)) % 2:
                    continue
                c = _mix((80, 120, 96), (70, 80, 80), round(f * 4) / 4)
                if emissive:
                    c = _shade(c, STEAM_GLOW * 0.5 * (1.0 - f))
                surf.blit(puff_image(size, c), (int(x) - size, int(y) - size))

    def _draw_sack_trail(self, surf, ox, oy):
        g = self.gryla
        if self._sack is None or g.dead:
            return
        st = g.fsm.state
        if g.pattern != "sack" or st not in ("active", "recover"):
            return
        x, y, deg, rng_px = self._sack
        sign = self._sack_sign()
        if st == "active":
            f = min(1.0, g.fsm.time_ms / max(1.0, g.active_ms))
            fade = 0
        else:
            f = 1.0
            fade = g.fsm.time_ms / SACK_TRAIL_FADE_MS
            if fade >= 1.0:
                return
        a0 = deg - SACK_ARC_HALF * sign
        a1 = a0 + 2 * SACK_ARC_HALF * f * sign
        r0, r1 = SACK_TRAIL_R
        r1 = min(r1, rng_px - 2)
        steps = 44
        cols = ((122, 78, 45), (154, 120, 72), (74, 47, 29))
        for i in range(steps + 1):
            s = i / steps
            if fade > 0 and _hash(i, int(fade * 6)) < fade:
                continue
            a = math.radians(a0 + (a1 - a0) * s)
            # rákin er þykkust við oddinn (pokinn sjálfur), mjókkar aftur á bak
            thick = 2 + int(s * 7)
            ca, sa = math.cos(a), math.sin(a)
            for k in range(thick):
                rr = r1 - k * (r1 - r0) / 8.0
                px = int(x + ca * rr) - ox
                py = int(y + sa * rr) - oy
                fill_clipped(surf, cols[(i + k) % 3] if s > 0.3 else cols[2], (px, py, 2, 2))
        if st == "active":
            # pokinn sjálfur á oddinum
            a = math.radians(a1)
            px = int(x + math.cos(a) * (r1 - 4)) - ox
            py = int(y + math.sin(a) * (r1 - 4)) - oy
            img = grid_image("g_sack", dim=1.0)
            surf.blit(img, (px - img.get_width() // 2, py - img.get_height() // 2))

    def _draw_ladles(self, surf, ox, oy):
        g = self.gryla
        for p in getattr(self.run.projectiles, "active", ()):
            if not p.alive or p.source is not g:
                continue
            x, y = p.render_pos(1.0) if hasattr(p, "render_pos") else p.pos
            if not self._visible(x, y):
                continue
            v = p.velocity
            n = math.hypot(v.x, v.y) or 1.0
            ux, uy = v.x / n, v.y / n
            for k in range(1, LADLE_TRAIL + 1):
                tx = int(x - ux * k * 4) - ox
                ty = int(y - uy * k * 4) - oy
                c = (122, 78, 45) if k == 1 else (74, 47, 29)
                if k == LADLE_TRAIL and int(p.traveled) % 2:
                    continue
                fill_clipped(surf, c, (tx, ty, 2 if k == 1 else 1, 1))
            img = ladle_frame(int(p.traveled // LADLE_SPIN_PX))
            surf.blit(img, (int(x) - img.get_width() // 2 - ox,
                            int(y) - img.get_height() // 2 - oy))

    def _draw_roar(self, surf, ox, oy):
        g = self.gryla
        if self.roar_t0 is None or g.dead:
            return
        e = (self.t - self.roar_t0) * 1000.0
        if e >= ROAR_MS:
            return
        hx, hy = int(g.pos.x) - ox, int(g.pos.y) - 34 - oy
        for k in range(3):
            u = (e / ROAR_MS * 2.0 - k * 0.3)
            if not 0.0 < u < 1.0:
                continue
            r = int(10 + u * 40)
            c = (185, 190, 208) if u < 0.5 else (85, 90, 110)
            rect = (hx - r, hy - r // 2, 2 * r, r)
            pygame.draw.arc(surf, c, rect, math.radians(200), math.radians(340), 1)
            pygame.draw.arc(surf, c, rect, math.radians(20), math.radians(160), 1)

    def _draw_fx(self, surf, ox, oy, kinds):
        t = self.t
        for f in self.fx:
            if f.kind not in kinds:
                continue
            a = t - f.t0
            u = a / f.life
            if u >= 1.0 or a < 0:
                continue
            x = f.x + f.vx * a - ox
            y = f.y + f.vy * a + 0.5 * f.g * a * a - oy
            kind = f.kind
            if kind == "shred":
                s = max(1, int(f.size * (1.0 - u)))
                fill_clipped(surf, f.color, (int(x), int(y), s, max(1, s - 1)))
            elif kind in ("dust", "smoke"):
                s = max(1, int(f.size * (0.6 + 0.8 * u)))
                if u > 0.6 and (int(a * 30) + int(f.x)) % 2:
                    continue
                c = _shade(f.color, 1.0 - 0.4 * u)
                surf.blit(puff_image(s, c), (int(x) - s, int(y) - s))
            elif kind in ("chip", "drop"):
                fill_clipped(surf, f.color, (int(x), int(y), f.size, f.size))
            elif kind == "sack":
                img = grid_image("g_sack_open")
                if u > 0.7 and int(a * 30) % 2:
                    continue
                surf.blit(img, (int(f.x) - img.get_width() // 2 - ox,
                                int(f.y) - img.get_height() // 2 - oy))

    # ── draw_emissive ───────────────────────────
    def draw_emissive(self, surf, cam, alpha):
        if not self._drawing():
            return
        self._alpha = alpha if alpha is not None else 1.0
        ox, oy = int(cam[0]), int(cam[1])
        lay = self.layout
        t = self.t
        g = self.gryla
        dark = sum(self.reach) / 4.0
        if lay["pot"] is not None and self.heat > 0 and self._pot_visible():
            self._emit_pot(surf, ox, oy, dark)
            self._draw_steam(surf, ox, oy, emissive=True)
        if lay["cage"] is not None and not self.cold and self._visible(
                lay["cage"][0], lay["Y0"] + 2):
            cx, cy = self._cage_sun()
            pulse = 0.5 + 0.5 * math.sin(t * 6.283 / (CAGE_GLOW_PULSE_MS / 1000.0))
            lv = 0.55 + 0.25 * pulse - 0.4 * dark
            if lv > 0.1:
                self._emit_cage_rays(surf, cx - ox, cy - oy, lv)
                img = _glow_image(CAGE_SUN_GLOW_R, CAGE_SUN_GLOW, round(lv * 4) / 4.0)
                surf.blit(img, (cx - CAGE_SUN_GLOW_R - ox, cy - CAGE_SUN_GLOW_R - oy),
                          special_flags=pygame.BLEND_RGB_ADD)
        if g is None:
            return
        if not self._in_hall():
            return
        ti = self._intro_ms()
        if ti is not None:
            self._draw_intro_steam(surf, ox, oy, ti, emissive=True)
        if dark > 0.001 or (self._darkness_on(g)):
            self._emit_calls(surf, ox, oy)
        self._draw_stomp(surf, ox, oy, emissive=True)
        if self.geyser_t0 is not None:
            self._emit_geyser(surf, ox, oy)
        if self.flood_t0 is not None and not g.dead:
            self._emit_flood(surf, ox, oy)
        if g.dead:
            self._emit_beam(surf, ox, oy, g)
        if self.fx:
            for f in self.fx:
                if f.kind != "burst":
                    continue
                u = (t - f.t0) / f.life
                if not 0.0 <= u < 1.0:
                    continue
                r = int(4 + f.size * (1.0 - (1.0 - u) ** 2))
                c = _shade(f.color, 0.75 * (1.0 - u))
                pygame.draw.circle(surf, c, (int(f.x) - ox, int(f.y) - oy), r, 2 if u < 0.5 else 1)
                if u < 0.35:
                    pygame.draw.circle(surf, _shade(f.color, 0.4 * (1 - u / 0.35)),
                                       (int(f.x) - ox, int(f.y) - oy), max(1, r // 2), 1)

    def _emit_cage_rays(self, surf, sx, sy, lv):
        """P24b: hægir ljósgeislar sem sleppa út milli rimla búrsins, niður á vegginn og
        gólfið (ADD): dauft gull sem dofnar út eftir geislanum í þrepum."""
        t = self.t
        lo, hi = CAGE_GAP_LEN
        for i, deg in enumerate(CAGE_GAP_DEG):
            per = CAGE_GAP_PERIOD[0] + (CAGE_GAP_PERIOD[1] - CAGE_GAP_PERIOD[0]) * _hash(i, 91)
            ph = _hash(i, 92) * 6.283
            s = math.sin(t * 6.283 / per + ph)
            a = math.radians(90 + deg + s * CAGE_GAP_SWAY)
            length = lo + (hi - lo) * (0.5 + 0.5 * math.sin(t * 6.283 / (per * 1.3) + ph * 2))
            k = lv * (0.75 + 0.25 * s)
            ca, sa = math.cos(a), math.sin(a)
            start = 6
            segs = 4
            for j in range(segs):
                d0 = start + (length - start) * j / segs
                d1 = start + (length - start) * (j + 1) / segs
                c = _shade(CAGE_GAP_COLOR, k * (1.0 - j / segs) ** 1.3)
                p0 = (int(sx + ca * d0), int(sy + sa * d0))
                p1 = (int(sx + ca * d1), int(sy + sa * d1))
                w = 2 if j < 2 else 1
                pygame.draw.line(surf, c, p0, p1, w)

    def _in_hall(self):
        run = self.run
        fn = getattr(run, "in_boss_hall", None)
        if getattr(run, "reveal_all", False):
            return True
        return bool(fn()) if callable(fn) else True

    def _emit_pot(self, surf, ox, oy, dark):
        lay = self.layout
        bx, by = lay["pot"]
        ly = by + POT_RIM_DY
        t = self.t
        heat = self.heat
        pulse = 0.5 + 0.5 * math.sin(t * 6.283 / (POT_GLOW_PULSE_MS / 1000.0))
        lv = round((0.5 + 0.25 * pulse) * heat * 4) / 4.0
        if lv > 0:
            img = _glow_image(POT_GLOW_R, POT_GLOW_COLOR, lv)
            surf.blit(img, (bx - POT_GLOW_R - ox, ly - POT_GLOW_R - oy),
                      special_flags=pygame.BLEND_RGB_ADD)
        if heat > 0.3:
            i = int(t * 1000.0 // LIQ_FRAME_MS) % LIQ_FRAMES
            img = self._liq_glow(i)
            surf.blit(img, (bx - LIQ_RX - ox, ly - LIQ_RY - oy), special_flags=pygame.BLEND_RGB_ADD)
        # glóð undir pottinum
        hy = by + POT_RY - 1
        for k in range(POT_EMBERS):
            ph = int(t * 1000.0 // 110) + k * 7
            if _hash(k, ph, 41) < 0.35:
                continue
            x = bx - 16 + int(_hash(k, 42) * 33) - ox
            y = hy + int(_hash(k, 43) * 4) - oy
            c = EMBER if _hash(k, ph, 44) < 0.5 else _shade(EMBER, 0.55)
            surf.fill(_shade(c, heat), (x, y, 1, 1))

    def _liq_glow(self, i):
        key = ("liqglow", i)
        img = _CACHE.get(key)
        if img is None:
            img = _copy(liquid_frame(i))
            img.set_colorkey(None)
            # gegnsætt (KEY) → svart; liturinn dofnaður
            mask = _surface(img.get_size())
            pygame.draw.ellipse(mask, WHITE, mask.get_rect())
            img.blit(mask, (0, 0), special_flags=pygame.BLEND_RGB_MULT)
            img.fill(LIQ_GLOW_MULT, special_flags=pygame.BLEND_RGB_MULT)
            _CACHE[key] = img
        return img

    def _emit_calls(self, surf, ox, oy):
        """Slökkt eldstæði í Myrkrinu fá daufan púlsandi hring sem kallar á Sunnu."""
        t = self.t
        for b in self.run.hall_braziers():
            if b.lit:
                continue
            ph = (t * 1000.0 / CALL_PULSE_MS + (b.pos.x + b.pos.y) * 0.01) % 1.0
            r = int(CALL_RING_R[0] + (CALL_RING_R[1] - CALL_RING_R[0]) * ph)
            k = 1.0 - ph
            pygame.draw.circle(surf, _shade(CALL_COLOR, 0.35 + 0.65 * k),
                               (int(b.pos.x) - ox, int(b.pos.y) - oy), r, 1)
            for i in range(4):
                a = i * 1.5708 + t * 1.3
                x = int(b.pos.x + math.cos(a) * (r + 3)) - ox
                y = int(b.pos.y + math.sin(a) * (r + 3)) - oy
                surf.fill(_shade(CALL_COLOR, 0.6 * k), (x, y, 1, 1))

    def _emit_geyser(self, surf, ox, oy):
        lay = self.layout
        e = (self.t - self.geyser_t0) * 1000.0
        if e >= GEYSER_MS or lay["pot"] is None:
            if e >= GEYSER_MS:
                self.geyser_t0 = None
            return
        bx, by = lay["pot"]
        ly = by + POT_RIM_DY
        u = e / GEYSER_MS
        h = int(70 * math.sin(min(1.0, u * 1.6) * math.pi / 2) * (1.0 - u * 0.5))
        w = max(2, int(10 * (1.0 - u)))
        k = 1.0 - u
        for i in range(h):
            if (i + int(e // 40)) % 3 == 0:
                continue
            c = _shade(GEYSER_COLUMN, k * (0.5 + 0.5 * (1 - i / max(1, h))))
            ww = max(1, w - i * w // max(1, 2 * h))
            fill_clipped(surf, c, (bx - ww // 2 - ox + int(math.sin(i * 0.4 + e / 60) * 1.5),
                          ly - i - oy, ww, 1))
        for f in self.fx:
            if f.kind == "drop":
                a = self.t - f.t0
                if 0 <= a < f.life:
                    x = f.x + f.vx * a - ox
                    y = f.y + f.vy * a + 0.5 * f.g * a * a - oy
                    surf.fill(_shade(BREW, 0.6), (int(x), int(y), 1, 1))

    def _rays_gray(self):
        """Gráskalamynd geislanna frá búrinu yfir salinn (í cache)."""
        key = ("rays", self.layout["X0"], self.layout["Y0"])
        img = _CACHE.get(key)
        if img is not None:
            return img
        lay = self.layout
        W, H = lay["W"] + 2 * TILE, lay["H"] + 2 * TILE
        x0, y0 = lay["X0"] - TILE, lay["Y0"] - TILE
        cx = (lay["cage"][0] + len(GRIDS["g_cage"][0]) // 2) if lay["cage"] else lay["cx"]
        ox, oy = cx - x0, lay["Y0"] - 6 - y0
        rays = _surface((W, H))
        R = int(math.hypot(W, H)) + 10
        for i in range(CAGE_RAYS * 2):
            a0 = -CAGE_RAY_HALF_DEG + i * (2 * CAGE_RAY_HALF_DEG) / (CAGE_RAYS * 2)
            a1 = a0 + (2 * CAGE_RAY_HALF_DEG) / (CAGE_RAYS * 2)
            g = 255 if i % 2 == 0 else 120
            pts = [(ox, oy)]
            for a in (a0, a1):
                r = math.radians(90 + a)
                pts.append((ox + math.cos(r) * R, oy + math.sin(r) * R))
            pygame.draw.polygon(rays, (g, g, g), pts)
        fall = _surface((W, H))
        steps = 24
        rf = int(lay["H"] * FLOOD_REACH)
        for i in range(steps):
            rr = rf * (1.0 - i / steps)
            v = int(255 * (i / steps) ** 2.2)
            pygame.draw.circle(fall, (v, v, v), (ox, oy), int(rr))
        rays.blit(fall, (0, 0), special_flags=pygame.BLEND_RGB_MULT)
        img = (rays, (x0, y0), (ox, oy), R)
        _CACHE[key] = img
        return img

    def _flood_images(self):
        key = ("flood", self.layout["X0"], self.layout["Y0"])
        hit = _CACHE.get(key)
        if hit is not None:
            return hit
        rays, pos, _, _ = self._rays_gray()
        out = []
        for lv in range(1, FLOOD_LEVELS + 1):
            m = dither_mask(rays, FLOOD_MAX * lv / FLOOD_LEVELS)
            m.fill(FLOOD_COLOR, special_flags=pygame.BLEND_RGB_MULT)
            out.append(m)
        hit = (out, pos)
        _CACHE[key] = hit
        return hit

    def _emit_flood(self, surf, ox, oy):
        e = (self.t - self.flood_t0) * 1000.0
        if e < FLOOD_RISE_MS:
            k = e / FLOOD_RISE_MS
        elif e < FLOOD_RISE_MS + FLOOD_HOLD_MS:
            k = 1.0
        else:
            k = max(0.0, 1.0 - (e - FLOOD_RISE_MS - FLOOD_HOLD_MS) / (FLOOD_STUN_MS - 1600))
            k = 0.25 + 0.5 * k if k > 0 else 0.0
        lv = int(math.ceil(k * FLOOD_LEVELS - 1e-6))
        if lv <= 0:
            return
        imgs, (x0, y0) = self._flood_images()
        img = imgs[min(FLOOD_LEVELS, lv) - 1]
        # P24b: flóðið lýsir gólfið Í KRINGUM Grýlu og Sunnu: útlínur þeirra (posed
        # rammi, 1 px spássía) eru klipptar úr því áður en það er lagt við.
        buf = self._flood_buf
        if buf is None or buf.get_size() != img.get_size():
            buf = self._flood_buf = _surface(img.get_size())
        buf.blit(img, (0, 0))
        for ent in (self.gryla, self.run.player):
            hole = self._hole(ent)
            if hole is not None:
                himg, (hx, hy) = hole
                buf.blit(himg, (hx - x0, hy - y0), special_flags=pygame.BLEND_RGB_MULT)
        surf.blit(buf, (x0 - ox, y0 - oy), special_flags=pygame.BLEND_RGB_ADD)

    def _hole(self, ent):
        """(gríma, heimsstaða efra vinstra horns): svart þar sem veran er teiknuð (posed
        rammi hreyfimyndarinnar, útvíkkaður um FLOOD_HOLE_PAD), hvítt annars."""
        if ent is None or not getattr(ent, "sprite", None):
            return None
        try:
            from ..render import anim
            img = ent.sprite_image()
            pose = ent.anim_pose()
            geom = ent.anim_geometry(bool(getattr(ent, "elite", False)))
            frame, fx, fy = anim.frame(img, pose, geom)
        except Exception:               # noqa: BLE001 (aðeins útlit)
            return None
        rp = ent.render_pos(self._alpha)
        sx, sy = round(rp.x), round(rp.y)
        left, top = ent.sprite_topleft(img, sx, sy)
        pad = FLOOD_HOLE_PAD
        key = ("hole", id(frame), frame.get_size())
        hole = self._holes.get(key)
        if hole is None or hole[0] is not frame:
            w, h = frame.get_size()
            m = _surface((w + 2 * pad, h + 2 * pad))
            m.fill(WHITE)
            sil = pygame.mask.from_surface(frame).to_surface(
                setcolor=(0, 0, 0, 255), unsetcolor=(255, 255, 255, 255))
            for dy in range(-pad, pad + 1):
                for dx in range(-pad, pad + 1):
                    m.blit(sil, (pad + dx, pad + dy), special_flags=pygame.BLEND_RGB_MIN)
            if len(self._holes) > 96:
                self._holes.clear()
            hole = (frame, m)
            self._holes[key] = hole
        return hole[1], (left + fx + pose.dx - pad, top + fy + pose.dy - pad)

    def _beam_images(self):
        key = ("beam", self.layout["X0"], self.layout["Y0"])
        hit = _CACHE.get(key)
        if hit is not None:
            return hit
        rays, pos, (cx, cy), R = self._rays_gray()
        w, h = rays.get_size()
        out = []
        for lv in range(BEAM_LEVELS):
            f = lv / (BEAM_LEVELS - 1)
            half = BEAM_HALF_DEG[0] + (BEAM_HALF_DEG[1] - BEAM_HALF_DEG[0]) * f
            wedge = _surface((w, h))
            pts = [(cx, cy)]
            n = 8
            for i in range(n + 1):
                a = math.radians(90 - half + 2 * half * i / n)
                pts.append((cx + math.cos(a) * R, cy + math.sin(a) * R))
            pygame.draw.polygon(wedge, (255, 255, 255), pts)
            # kjarni geislans skærastur
            core = _copy(rays)
            core.fill((255, 255, 255), special_flags=pygame.BLEND_RGB_ADD)
            core.blit(rays, (0, 0), special_flags=pygame.BLEND_RGB_MULT)
            wedge.blit(core, (0, 0), special_flags=pygame.BLEND_RGB_MULT)
            # V12: styrkurinn í BEAM_LEVELS þrepum með Bayer-dither (render.dither), sami
            # stíll og bjarminn og geisli Nátttröllsins (ekki tvíundamaski)
            v = max(0, min(255, int(round((0.55 + 0.45 * f) * 255))))
            wedge.fill((v, v, v), special_flags=pygame.BLEND_RGB_MULT)
            m = quantize_surface(wedge, BEAM_SHADES, dest=_surface((w, h)))
            out.append(m)
        hit = (out, pos)
        _CACHE[key] = hit
        return hit

    def _emit_beam(self, surf, ox, oy, g):
        if self.layout["cage"] is None:
            return
        total = float(g.cfg.get("death_ms", 3500)) or 3500.0
        u = min(1.0, g.death_ms / total)
        f = min(1.0, u / BEAM_FULL_AT)
        lv = min(BEAM_LEVELS - 1, int(f * (BEAM_LEVELS - 1) + 0.5))
        imgs, (x0, y0) = self._beam_images()
        surf.blit(imgs[lv], (x0 - ox, y0 - oy), special_flags=pygame.BLEND_RGB_ADD)


ADDON = ShowGrylaAddon
