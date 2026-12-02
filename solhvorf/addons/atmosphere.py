"""P07 · Ljós og andrúmsloft (POLISH.md U3): bjarmi, lifandi logar og loft hvers biome.

Allt er teiknað í heimsupplausn (640 × 360) á eigið lag sem er svo lagt á
emissive-lagið (ADD). Lagið er margfaldað með sjónlínumaska LightMap (tiles sem
Sunna sér NÚNA eru hvít, annað svart), svo ekkert glóir á óséðu eða séðu-en-
ekki-sýnilegu tile og bjarmi nær ekki handan veggjar. LightMap, ambient og
sjónlína eru aðeins lesin; viðbótin bætir engum ljósum við (add_lights er ekki
notað) og cache geislaljósa vex því ekki.

  - Bjarmi (halo): þrepaskiptir kransar (heil þrep, mjó checker-rönd milli þrepa) (pixel art, engin
    slétt halli), í cache eftir (radíus, lit). Lampi Sunnu (fylgir lýsinu og
    flöktir), logandi eldstæði, skot sem lýsa, sprengingar, lýsis-pickups,
    rúnasteinar, stiginn, sprungur (biome 1) og glóð í hornum (biome 3).
    Mest MAX_HALOS per ramma, þau næstu Sunnu fyrst.
  - Logar: logatungur eldstæða (4 rammar, valdir eftir tíma og fasa hvers
    eldstæðis), neistar sem stíga upp; logi lampans blaktir.
  - Biome 1: sprungur púlsa (hver með sinn fasa) og glóð stígur upp.
  - Biome 2: snjókorn í tveimur dýptarlögum, glit á svelli, andardráttur Sunnu.
  - Biome 3: aska og sót, glóð sem berst langt frá eldstæðum, glóð í hornum.
  - Öll biome: rykkorn í ljóshring lampans.
  - Lítið lýsi (< low_oil): óreglulegt flökt, kippir (heimurinn dökknar augnablik)
    og sót úr lampanum; við 0 aðeins dauf glóð í kveiknum.
  - V12: bjarmalagið er margfaldað með skuggamynd Sunnu (SUNNA_HALO_KEEP) á undan
    loga lampans, svo hún verði ekki gulhvít klessa í eigin ljósi; helmingur
    glampanna á svelli liggur yfir brún flekans; hrímbrúnarlag detail (bakað einu
    sinni per hæð) er lagt á gólfið í draw_floor.

Korn eru reiknuð beint úr uppsöfnuðum leiktíma (self.t) og föstum færibreytum
hvers korns (eigin random.Random úr run.ctx.seed og númeri hæðar; ALDREI run.rng):
fastur fjöldi, engin úthlutun per ramma og sama skrefatala gefur sömu mynd.
Ekkert er teiknað í prufuherberginu.
"""

import bisect
import math
import random
import weakref

import pygame

from ..config import LAMP, PALETTE, TILE, VIEW
from ..render import anim as _anim
from ..sprites import EXTRA_SPRITES
from ..world.floor import T_CRACK, T_FLOOR, T_ICE, T_WALL
from . import Addon
from ..core.pgcompat import fill_clipped  # V50: rect klipptur (X27)

# ══ Sjónrænir fastar ════════════════════════════════
ATMO_SEED_SALT = 0xA7305E
ATMO_SEED_MUL = 1000003
ATMO_FLOOR_MUL = 7919
BLACK = (0, 0, 0)
WHITE = (255, 255, 255)

# Hámörk per ramma
MAX_HALOS = 24              # bjarmar (eldstæði, lampi, skot ... næst Sunnu fyrst)
MAX_PARTICLES = 220         # korn alls (snjór, aska, glóð, neistar, ryk, sót)
MAX_GLINTS = 16             # ísglit í einu
HALO_CACHE_MAX = 192        # litaðar bjarmamyndir í cache
CULL_MARGIN = 24            # px utan sýnar sem enn er reiknað

# Bjarmi: lögun (gráskali) = þrep af (1 − d/r)^HALO_EXP
HALO_EXP = 1.7
HALO_BANDS = 8              # P24b: fleiri, grynnri þrep (ekki skotskífa) ...
HALO_R_STEP = 2             # radíus í heilum þrepum (færri myndir í cache)
HALO_LEVELS = 16            # styrkur í 1/16 þrepum
HALO_EDGE_LO = 0.62         # (eldri checker-rönd; P24b notar Bayer-dither yfir allt þrepið)
HALO_EDGE_HI = 0.86
BAYER4 = ((0, 8, 2, 10), (12, 4, 14, 6), (3, 11, 1, 9), (15, 7, 13, 5))
HALO_WOBBLE = 0.07          # ... og ójafn jaðar: radíus sveiflast ±7 % eftir horni
HALO_WOBBLE_WAVES = ((3, 0.55), (5, 0.30), (8, 0.15))    # (bylgjur á hring, vægi)

# Lampi Sunnu
LAMP_OFFSET = (5, -1)               # loginn í lampanum miðað við pos (x speglast; vinstri −6)
LAMP_OFFSET_LEFT = -6
_NEUTRAL_POSE = _anim.NEUTRAL
LAMP_PIXEL = tuple(pygame.Color(PALETTE["Y"]))[:3]    # bjartasti pixill lampans í sprite Sunnu
LAMP_HALO_FRAC = 0.34               # radíus bjarma × ljósradíus (P24b: 0.42 → 0.34; mýkri hali nær lengra)
LAMP_HALO_CORE_R = 12               # heitur kjarni við lampann
LAMP_HALO_PEAK = 0.48               # styrkur við fullt lýsi (P24b: 0.42 → 0.48)
LAMP_HALO_MIN = 0.16                # styrkur við low_oil
LAMP_CORE_COLOR = (255, 209, 102)
LAMP_FLICKER_MS = 90
LAMP_FLAME = (                       # (dx, dy, litur) logans ofan á lampanum, 3 rammar
    ((0, -2, (150, 110, 40)), (0, -1, (120, 100, 60))),
    ((0, -2, (110, 70, 20)), (1, -3, (90, 50, 10)), (0, -1, (130, 110, 70))),
    ((0, -1, (140, 120, 70)),),
)
LOW_FLICKER_MS = 70                 # lítið lýsi: nýtt flökt-þrep á 70 ms fresti
LOW_LEVELS = (1.0, 0.8, 0.55, 0.3)  # P24b: dramatískara flökt (dökknar og kviknar)
LOW_SURGE = 1.25                    # P24b: loginn blossar upp eftir kipp (kviknar aftur)
KIPP_LEVEL = 0.08                   # bjarmi í kipp
KIPP_DARKEN = (176, 170, 184)       # heimurinn margfaldaður í kipp (draw_over)
KIPP_CHANCE = (0.08, 0.34)          # líkur á kipp per bil: við low_oil → við 0
WICK_COLOR = (200, 80, 25)          # kveikurinn við 0 lýsi
WICK_HALO_R = 5
WICK_PERIOD = 1.7
SOOT_SLOTS = 12                     # reykslæða úr lampanum við lítið lýsi (P24b: sýnileg)
SOOT_LIFE = (1.0, 1.7)
SOOT_RISE = 22.0                    # px sem sótið rís á líftímanum
SOOT_COLOR = (58, 52, 58)           # neðst: þétt, dökkgrátt
SOOT_COLOR2 = (92, 86, 92)          # ofar: ljósari, þynnri slæða
SOOT_EDGE = (30, 27, 32)
# V12: Sunna ekki yfirlýst. Bjarmalagið er margfaldað með skuggamynd rammans sem Sunna er
# teiknuð í: innan hennar helst SUNNA_HALO_KEEP / 255 af bjarmanum, utan hennar allt.
SUNNA_HALO_KEEP = 64                # 25 % (viðbót ritara)
SUNNA_SIL_MAX = 128                 # skuggamyndir í cache (ein per rammamynd)
SUNNA_SIL_BUF = (64, 64)            # margföldunarmynd gatsins (búin til einu sinni)

# Eldstæði
BRAZIER_FLAME_Y = -4                # miðja logans miðað við pos
BRAZIER_HALO_R = 46                 # P24b: 52 → 46 (mýkri hali nær lengra)
BRAZIER_HALO_LEVEL = 0.52              # P24b: 0.42 → 0.52 (MAX-blöndun: skarast ekki í hvítt)
BRAZIER_CORE_R = 18
BRAZIER_CORE_LEVEL = 0.45
BRAZIER_CORE_COLOR = (255, 190, 90)
BRAZIER_FLICKER_MS = 110
BRAZIER_FRAME_MS = 95
SPARK_SLOTS = 5
SPARK_LIFE = (0.6, 1.2)
SPARK_RISE = (14.0, 28.0)
SPARK_COLORS = ((255, 230, 150), (255, 190, 80), (220, 110, 40), (120, 40, 20))
# Logatungur (lagðar ofan á loga sprite-sins, ADD); efsta vinstra horn miðað við pos
FLAME_ORIGIN = (-4, -13)
FLAME_COLORS = {"r": (70, 18, 8), "o": (120, 50, 12), "y": (150, 110, 30),
                "Y": (170, 160, 100)}
FLAME_FRAMES = ("a_flame_0", "a_flame_1", "a_flame_2", "a_flame_3")
# Sprite-grid logatungnanna eru í sprites.py (kafli P07 í EXTRA_SPRITES)
GRIDS = {name: EXTRA_SPRITES[name]["grid"] for name in FLAME_FRAMES}

# Önnur ljós
PROJ_HALO_FRAC = 0.55
PROJ_HALO_COLOR = (200, 220, 255)
PROJ_HALO_LEVEL = 0.30
BLAST_HALO_FRAC = 0.6
BLAST_HALO_COLOR = (255, 150, 90)
BLAST_HALO_LEVEL = 0.35
OIL_HALO_R = 9
OIL_HALO_COLOR = (255, 209, 102)
OIL_HALO_LEVEL = 0.22
RUNE_HALO_R = 22
RUNE_HALO_COLOR = (60, 200, 185)    # kaldur blágrænn
RUNE_HALO_LEVEL = 0.26
STAIRS_HALO_R = 20
STAIRS_HALO_COLOR = (185, 205, 230)
STAIRS_HALO_LEVEL = 0.16
FLARE_HALO_R = 30
FLARE_HALO_COLOR = (255, 240, 200)
FLARE_HALO_LEVEL = 0.35

# Biome 1: hraunsprungur
CRACK_SRC_COLOR = (0xE0, 0x75, 0x2D)    # litur sprungunnar í gólfmyndinni (render/assets)
CRACK_CORE = (230, 120, 40)             # rauðgul glóð: aldrei hreint rautt (rautt = hætta)
CRACK_FRINGE = (90, 32, 10)
CRACK_PULSE = (2.4, 4.2)                # sekúndur á púls
CRACK_LEVELS = (0.30, 0.50, 0.72, 1.0)
CRACK_HALO_R = 20
CRACK_HALO_COLOR = (220, 100, 35)
CRACK_HALO_LEVEL = 0.30
CRACK_EMBER_SLOTS = 2
CRACK_EMBER_LIFE = (1.4, 2.4)
CRACK_EMBER_RISE = (10.0, 24.0)
CRACK_EMBER_CHANCE = 0.6
CRACK_EMBER_COLORS = ((255, 170, 70), (220, 100, 35), (130, 50, 18))

# Biome 2: snjór, glit og andardráttur
SNOW_COLOR = (230, 245, 255)
SNOW_LAYERS = (                 # (fjöldi, parallax, fall px/s, sveifla px, styrkur, stærð)
    (80, 0.55, (8.0, 13.0), 2.5, 0.55, 1),
    (40, 1.0, (16.0, 26.0), 4.5, 1.00, 2),
)
SNOW_DRIFT_X = (1.0, 6.0)       # snjórinn fellur á ská
SNOW_LIGHT_BASE = 0.50          # snjór sést dauft utan ljóss (innan sjónsviðs)
GLINT_COLOR = (214, 240, 250)
GLINT_PERIOD = (2.2, 5.5)
GLINT_ON = 0.40                 # sekúndur sem glitið varir
GLINT_EDGE_SHARE = 0.5          # V12: hlutfall glampa með miðju á brún svellflekans
GLINT_EDGE_INSET = 3            # ... ekki nær horni tile-sins en þetta (px)
GLINT_EDGE_SALT = 97
BREATH_PERIOD = 3.1
BREATH_ON = 1.0
BREATH_COLOR = (200, 225, 240)
BREATH_PUFFS = 5
BREATH_OFFSET = (6, -9)         # munnur Sunnu (x speglast)

# Biome 3: aska, sót, glóð og horn
ASH_COUNT = 70
ASH_COLOR = (150, 159, 150)
ASH_LEVEL = 0.80
SOOT_FLAKES = 45
SOOT_FLAKE_COLOR = (22, 22, 26)
ASH_FALL = (3.0, 8.0)
ASH_SWAY = 6.0
ASH_BIG = 0.85                  # aska með styrk > 0.85 er 2 px flygsa
FAR_EMBER_SLOTS = 4
FAR_EMBER_LIFE = (2.8, 4.2)
FAR_EMBER_RANGE = (40.0, 90.0)
CORNER_CHANCE = 0.85
CORNER_COLORS = ((95, 191, 122), (255, 209, 102))
CORNER_HALO = (24, 10)           # sporbaugur (lágt við gólf)
CORNER_LEVEL = (0.14, 0.26)
CORNER_PERIOD = (4.0, 7.0)
CORNER_INSET = 4
CORNER_MAX = 96

# Öll biome: ryk í ljósinu
DUST_COUNT = 22
DUST_BOX = 240                  # kassinn sem rykið vefst í (miðja: lampinn)
DUST_COLOR = (255, 228, 190)
DUST_LEVEL = 0.60
DUST_SPEED = 3.0
DUST_MIN_LIGHT = 0.18


FALLOFF_EXP = 1.6               # eins og LightMap (aðeins til að meta birtu korna)

_ALLOC = [0]                    # fjöldi Surface sem viðbótin hefur búið til (próf)
_SHAPES = {}                    # radíus -> gráskala bjarmamynd (sameiginlegt)
_HALOS = {}                     # (rx, ry, litur) -> lituð mynd
_FLAMES = {}                    # nafn -> mynd logatungu
_SILS = weakref.WeakKeyDictionary()     # V12: rammamynd Sunnu -> (keep, skuggamynd)


def alloc_count():
    return _ALLOC[0]


def _surface(size):
    _ALLOC[0] += 1
    s = pygame.Surface(size)
    s.fill(BLACK)
    return s


_HASH_MEMO = {}                 # P26: args -> _hash (hreint fall; þak HASH_MEMO_MAX)
HASH_MEMO_MAX = 8192


def _hash(*vals):
    """Endurtakanlegt suð í [0, 1) úr heiltölum."""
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


def _scale(color, k):
    return (min(255, int(color[0] * k)), min(255, int(color[1] * k)),
            min(255, int(color[2] * k)))


def _shape(r):
    """Gráskala bjarmamynd (2r × 2r), reiknuð einu sinni per radíus.

    P24b: HALO_BANDS grunn þrep með Bayer-dither yfir allt bilið milli þrepa (lesið
    sem mjúkt ljós, ekki sammiðja hringir) og ójafn jaðar (radíusinn sveiflast lítillega
    eftir horni, föst lögun per radíus). Pixel art: aðeins heil þrep, engin sléttun."""
    img = _SHAPES.get(r)
    if img is not None:
        return img
    size = 2 * r
    buf = bytearray(size * size * 3)
    ph = [_hash(r, k, 7) * math.tau for k in range(len(HALO_WOBBLE_WAVES))]
    for y in range(size):
        cy = y + 0.5 - r
        brow = BAYER4[y & 3]
        for x in range(size):
            cx = x + 0.5 - r
            d = math.hypot(cx, cy)
            if d >= r:
                continue
            a = math.atan2(cy, cx)
            wob = 0.0
            for (n, w), p in zip(HALO_WOBBLE_WAVES, ph):
                wob += w * math.sin(n * a + p)
            rr = r * (1.0 + HALO_WOBBLE * wob)
            if d >= rr:
                continue
            i = (1.0 - d / rr) ** HALO_EXP
            raw = i * HALO_BANDS
            band = int(raw)
            if raw - band > (brow[x & 3] + 0.5) / 16.0:
                band += 1
            if band > 0:
                g = int(255 * min(1.0, band / HALO_BANDS))
                o = (y * size + x) * 3
                buf[o] = buf[o + 1] = buf[o + 2] = g
    img = _surface((size, size))
    img.blit(pygame.image.frombuffer(bytes(buf), (size, size), "RGB"), (0, 0))
    _SHAPES[r] = img
    return img


def _halo_image(rx, ry, color):
    key = (rx, ry, color)
    img = _HALOS.get(key)
    if img is None:
        if len(_HALOS) >= HALO_CACHE_MAX:
            _HALOS.clear()
        base = _shape(rx)
        if ry != rx:
            _ALLOC[0] += 1
            img = pygame.transform.scale(base, (2 * rx, 2 * ry))
        else:
            _ALLOC[0] += 1
            img = base.copy()
        img.fill(color, special_flags=pygame.BLEND_RGB_MULT)
        _HALOS[key] = img
    return img


WARM_STEPS = 4096                   # V50: sýni á [0, 1) þegar bjarmar eldstæða eru hitaðir
_WARM_KEYS = {}                     # V50: grow -> lyklarnir (hreint fall; mest 8 færslur)


def _halo_key(rx, ry, color, level):
    """(rxi, ryi, litur) sem `_draw_halos` biður um fyrir bjarma (sama reikningur)."""
    q = _quant(level)
    if q <= 0:
        return None
    rxi = max(HALO_R_STEP, int(round(rx / HALO_R_STEP)) * HALO_R_STEP)
    ryi = max(1, int(round(ry / HALO_R_STEP)) * HALO_R_STEP) if ry != rx else rxi
    return rxi, ryi, _scale(color, q / HALO_LEVELS)


def warm_brazier_halos(grow=1.0):
    """V50: allir bjarmar sem logandi eldstæði (fullur radíus, `grow`) getur beðið um í
    flökti (h ∈ [0, 1), sami reikningur og `_collect_halos`) smíðaðir í einu, við hleðslu
    hæðar, svo nýr flökt-lykill smíði enga mynd í miðjum bardaga. Myndirnar eru hrein
    föll af lyklinum: útkoman er sú sama og ef þær hefðu orðið til síðar."""
    memo = _WARM_KEYS.get(grow)
    if memo is not None:
        for k in memo:
            _halo_image(*k)
        return memo
    keys = {}
    for i in range(WARM_STEPS):
        h = i / WARM_STEPS
        r = (BRAZIER_HALO_R + (h - 0.5) * 4) * grow
        rc = BRAZIER_CORE_R * grow * (0.9 + 0.2 * h)
        for k in (_halo_key(r, r, LAMP["brazier_color"], BRAZIER_HALO_LEVEL * (0.85 + 0.3 * h)),
                  _halo_key(rc, rc, BRAZIER_CORE_COLOR, BRAZIER_CORE_LEVEL)):
            if k is not None:
                keys[k] = True
    keys = tuple(keys)
    if len(_WARM_KEYS) < 8:
        _WARM_KEYS[grow] = keys
    for k in keys:
        _halo_image(*k)
    return keys


_LAMP_KEYS = {}                     # V50: (light_mult, min_radius_frac, max_oil) -> lyklar (≤ 8)


def lamp_halo_keys(light_mult=1.0, min_radius_frac=0.0, max_oil=None):
    """V50: lyklar `_halo_image` sem lampabjarminn (og kjarni hans) biður um á lýsisbilinu
    [low_oil, max_oil] með fullum krafti (lv = 1), sami reikningur og `_collect_halos`
    (radíus úr `entities.lantern.light_radius`, flökt ±flicker_px og 0,9–1,0)."""
    from ..entities.lantern import light_radius
    if max_oil is None:
        max_oil = float(LAMP["max_oil"])
    memo_key = (light_mult, min_radius_frac, max_oil)
    memo = _LAMP_KEYS.get(memo_key)
    if memo is not None:
        return memo
    px = max(0, int(LAMP["flicker_px"]))
    low_oil = float(LAMP["low_oil"])
    low = low_oil / max_oil
    color = LAMP["color"]
    core_r = LAMP_HALO_CORE_R * (0.6 + 0.4 * 1.0)
    rci = max(HALO_R_STEP, int(round(core_r / HALO_R_STEP)) * HALO_R_STEP)
    keys = {}
    n = WARM_STEPS
    for i in range(n + 1):
        oil = low_oil + (max_oil - low_oil) * i / n
        if oil <= 0:
            continue
        base = light_radius(oil)
        if min_radius_frac > 0:
            base = max(base, min_radius_frac * LAMP["radius_max"])
        radius = base * light_mult
        frac = min(1.0, oil / max_oil)
        strength = LAMP_HALO_MIN + (LAMP_HALO_PEAK - LAMP_HALO_MIN) * max(
            0.0, (frac - low) / (1.0 - low)) if low < 1.0 else LAMP_HALO_MIN
        lo, hi = max(1, _quant(strength * 0.9)), _quant(strength)
        for off in range(-px, px + 1):
            r = (radius + off) * LAMP_HALO_FRAC
            if r < 1:
                continue
            rxi = max(HALO_R_STEP, int(round(r / HALO_R_STEP)) * HALO_R_STEP)
            for q in range(lo, hi + 1):
                keys[(rxi, rxi, _scale(color, q / HALO_LEVELS))] = True
        for q in range(max(1, _quant(strength * 0.9 * 1.2)), _quant(strength * 1.2) + 1):
            keys[(rci, rci, _scale(LAMP_CORE_COLOR, q / HALO_LEVELS))] = True
    keys = tuple(keys)
    if len(_LAMP_KEYS) < 8:
        _LAMP_KEYS[memo_key] = keys
    return keys


def _flame(name):
    img = _FLAMES.get(name)
    if img is None:
        grid = GRIDS[name]
        img = _surface((len(grid[0]), len(grid)))
        for y, row in enumerate(grid):
            for x, ch in enumerate(row):
                c = FLAME_COLORS.get(ch)
                if c is not None:
                    img.set_at((x, y), c)
        _FLAMES[name] = img
    return img


def _quant(level):
    return max(0, min(HALO_LEVELS, int(round(level * HALO_LEVELS))))


def _silhouette(frame):
    """V12: skuggamynd rammans (pygame.mask.Mask, ekki Surface: engin ný mynd þótt
    nýr rammi birtist í miðjum bardaga). Búin til einu sinni per rammamynd (veik
    tilvísun; mest SUNNA_SIL_MAX í cache)."""
    hit = _SILS.get(frame)
    if hit is not None:
        return hit
    if len(_SILS) >= SUNNA_SIL_MAX:
        _SILS.clear()
    hit = pygame.mask.from_surface(frame)
    _SILS[frame] = hit
    return hit


def atmo_seed(seed, floor_no):
    return ((int(seed) * ATMO_SEED_MUL + int(floor_no) * ATMO_FLOOR_MUL)
            ^ ATMO_SEED_SALT) & 0xFFFFFFFFFFFF


def snow_pos(flake, t, ox, oy, W=VIEW[0] + 2 * CULL_MARGIN, H=VIEW[1] + 2 * CULL_MARGIN):
    """Skjástaða snjókorns á tíma t (vefst í W × H; parallax eftir dýptarlagi)."""
    bx, by, par, fall, vx, sway, sway_p, ph = flake[:8]
    x = (bx * W + vx * t - ox * par) % W - CULL_MARGIN
    x += math.sin(t * 2 * math.pi / sway_p + ph * 6.283) * sway
    y = (by * H + fall * t - oy * par) % H - CULL_MARGIN
    return x, y


def _falloff(d2, r):
    if r <= 0:
        return 0.0
    f = d2 / (r * r)
    if f >= 1.0:
        return 0.0
    return (1.0 - f) ** FALLOFF_EXP


class AtmosphereAddon(Addon):
    order = 60

    def __init__(self, run):
        super().__init__(run)
        self.t = 0.0                    # uppsafnaður leiktími (s)
        self.floor = None
        self.biome_id = 0
        self.seed = 0
        self.cracks = []                # (cx, cy, tx, ty, period, phase, overlays)
        self.glints = []                # (x, y, tx, ty, period, phase)
        self.corners = []               # (x, y, tx, ty, color, level, period, phase)
        self.snow = []
        self.ash = []
        self.soot_flakes = []
        self.dust = []
        self.layer = None
        self._halo_layer = None         # P24b: bjarmar með MAX-blöndun
        self._sil_buf = None            # V12: margföldunarmynd gatsins á Sunnu
        self._cores = []
        self._lamp_cache = {}           # P24b: (mynd ramma) -> staða Y-pixils lampans
        self._window = None
        self._scaled = None
        self.counts = {"halos": 0, "particles": 0, "glints": 0}
        self.kipp = False
        self._lights = []
        # P26 (afköst, sama útkoma): staða lampans reiknuð einu sinni per draw_emissive,
        # skalaður sjónlínumaski geymdur þar til sjónlína eða tile-hliðrun breytist og
        # bjarmalagið hreinsað/lagt við aðeins þar sem bjarmar lentu.
        self._lamp_memo = None          # (alpha, staða) meðan draw_emissive keyrir
        self._lamp_memo_on = False
        self._mask_key = None           # (lightmap, vis_mask, vis_ref, tx0, ty0)
        self._hl_dirty = None           # svæði bjarmalagsins sem er ekki svart
        self._glint_rows = None         # ty hvers glampa (glampar eru í röð eftir ty)
        self._glint_rows_of = None      # listinn sem _glint_rows á við

    # ── Hæð ──────────────────────────────────────
    def on_floor(self):
        run = self.run
        floor = run.floor
        self.floor = floor
        self.t = 0.0
        biome = getattr(run, "biome", None) or run.ctx.biome
        self.biome_id = BIOME_IDS.get(getattr(biome, "id", ""), 0)
        self.seed = atmo_seed(run.ctx.seed, run.ctx.biome_index)
        rng = random.Random(self.seed)
        self.cracks, self.glints, self.corners = [], [], []
        if floor is None or getattr(run, "test_room", False):
            self._fields(rng)
            return
        surf = floor.surface
        if self.biome_id == 1 and surf is not None:
            self._scan_cracks(floor, surf, rng)
        if self.biome_id == 2 and surf is not None:
            self._scan_glints(floor, surf, rng)
            self._edge_glints(floor)
        if self.biome_id == 3:
            self._scan_corners(floor, rng)
        self._fields(rng)
        if getattr(run, "braziers", None):
            warm_brazier_halos()        # V50: fastur staður (hleðsla hæðar), ekki í bardaga
        if getattr(getattr(run, "player", None), "lantern", None) is not None:
            self._warm_lamp()

    def _scan_cracks(self, floor, surf, rng):
        mask = pygame.mask.from_threshold(surf, CRACK_SRC_COLOR, (2, 2, 2, 255))
        for ty in range(floor.h):
            row = floor.tiles[ty]
            for tx in range(floor.w):
                if row[tx] != T_CRACK:
                    continue
                pts = [(x, y) for y in range(TILE) for x in range(TILE)
                       if mask.get_at((tx * TILE + x, ty * TILE + y))]
                overlays = []
                if pts:
                    core = _surface((TILE + 2, TILE + 2))
                    for x, y in pts:
                        for dx, dy in ((-1, 0), (1, 0), (0, -1), (0, 1)):
                            core.set_at((x + 1 + dx, y + 1 + dy), CRACK_FRINGE)
                    for x, y in pts:
                        core.set_at((x + 1, y + 1), CRACK_CORE)
                    for lv in CRACK_LEVELS:
                        img = core.copy()
                        _ALLOC[0] += 1
                        img.fill(_scale(WHITE, lv), special_flags=pygame.BLEND_RGB_MULT)
                        overlays.append(img)
                self.cracks.append(((tx + 0.5) * TILE, (ty + 0.5) * TILE, tx, ty,
                                    rng.uniform(*CRACK_PULSE), rng.random(), overlays,
                                    rng.randrange(1 << 30)))

    def _scan_glints(self, floor, surf, rng):
        mask = pygame.mask.from_threshold(surf, (0xD6, 0xF0, 0xFA), (2, 2, 2, 255))
        for ty in range(floor.h):
            row = floor.tiles[ty]
            for tx in range(floor.w):
                if row[tx] != T_ICE:
                    continue
                found = None
                for y in range(TILE):
                    for x in range(TILE):
                        if mask.get_at((tx * TILE + x, ty * TILE + y)):
                            found = (x, y)
                            break
                    if found:
                        break
                if found is None:
                    found = (TILE // 2 - 2, TILE // 2)
                # miðja 5 × 1 glampans
                gx = tx * TILE + found[0] + 2
                gy = ty * TILE + found[1]
                self.glints.append((gx, gy, tx, ty, rng.uniform(*GLINT_PERIOD), rng.random()))

    def _edge_glints(self, floor):
        """V12: helmingur glampanna fær miðju á brún svellflekans (á svell-pixlinum næst
        gólfinu), svo glampinn liggi yfir hana. Valið og staðan ráðast af _hash (engin
        slembitala dregin: snjór og annað sem kemur á eftir helst eins)."""
        glints = self.glints
        tiles = floor.tiles
        edge = []
        for i, (_gx, _gy, tx, ty, _p, _ph) in enumerate(glints):
            sides = [(dx, dy) for dx, dy in ((0, -1), (0, 1), (-1, 0), (1, 0))
                     if floor.in_bounds(tx + dx, ty + dy)
                     and tiles[ty + dy][tx + dx] == T_FLOOR]
            if sides:
                edge.append((_hash(self.seed, tx, ty, GLINT_EDGE_SALT), i, sides))
        edge.sort()
        for _h, i, sides in edge[:int(len(glints) * GLINT_EDGE_SHARE)]:
            _gx, _gy, tx, ty, period, phase = glints[i]
            dx, dy = sides[int(_hash(self.seed, tx, ty, GLINT_EDGE_SALT + 1) * len(sides))]
            along = GLINT_EDGE_INSET + int(_hash(self.seed, tx, ty, GLINT_EDGE_SALT + 2)
                                           * (TILE - 2 * GLINT_EDGE_INSET))
            if dx:
                gx = tx * TILE + (0 if dx < 0 else TILE - 1)
                gy = ty * TILE + along
            else:
                gx = tx * TILE + along
                gy = ty * TILE + (0 if dy < 0 else TILE - 1)
            glints[i] = (gx, gy, tx, ty, period, phase)

    def _scan_corners(self, floor, rng):
        tiles = floor.tiles
        out = []
        for ty in range(1, floor.h - 1):
            for tx in range(1, floor.w - 1):
                if tiles[ty][tx] == T_WALL:
                    continue
                up = tiles[ty - 1][tx] == T_WALL
                down = tiles[ty + 1][tx] == T_WALL
                left = tiles[ty][tx - 1] == T_WALL
                right = tiles[ty][tx + 1] == T_WALL
                for vert, hor, sx, sy in ((up, left, -1, -1), (up, right, 1, -1),
                                          (down, left, -1, 1), (down, right, 1, 1)):
                    if not (vert and hor):
                        continue
                    if rng.random() >= CORNER_CHANCE:
                        continue
                    cx = (tx + 0.5) * TILE + sx * (TILE / 2 - CORNER_INSET)
                    cy = (ty + 0.5) * TILE + sy * (TILE / 2 - CORNER_INSET)
                    out.append((cx, cy, tx, ty, rng.choice(CORNER_COLORS),
                                rng.uniform(*CORNER_LEVEL), rng.uniform(*CORNER_PERIOD),
                                rng.random()))
        self.corners = out[:CORNER_MAX] if len(out) <= CORNER_MAX else rng.sample(out, CORNER_MAX)

    def _fields(self, rng):
        """Fastar færibreytur korna (staða í [0, 1), hraði, sveifla, fasi)."""
        self.snow = []
        for li, (n, par, fall, sway, lvl, size) in enumerate(SNOW_LAYERS):
            for _ in range(n):
                self.snow.append((rng.random(), rng.random(), par, rng.uniform(*fall),
                                  rng.uniform(*SNOW_DRIFT_X), sway * rng.uniform(0.5, 1.0),
                                  rng.uniform(1.5, 4.0), rng.random(), lvl,
                                  size if rng.random() < 0.4 else 1))
        self.ash = [(rng.random(), rng.random(), rng.uniform(*ASH_FALL),
                     rng.uniform(-3.0, 3.0), rng.uniform(2.5, 6.0), rng.random(),
                     rng.uniform(0.6, 1.0)) for _ in range(ASH_COUNT)]
        self.soot_flakes = [(rng.random(), rng.random(), rng.uniform(*ASH_FALL),
                             rng.uniform(-2.0, 2.0), rng.uniform(2.0, 5.0), rng.random())
                            for _ in range(SOOT_FLAKES)]
        self.dust = [(rng.random(), rng.random(), rng.uniform(-DUST_SPEED, DUST_SPEED),
                      rng.uniform(-DUST_SPEED, DUST_SPEED), rng.uniform(3.0, 7.0),
                      rng.random()) for _ in range(DUST_COUNT)]

    # ── Tími ─────────────────────────────────────
    def update(self, dt):
        self.t += dt

    # ── Hjálparföll ──────────────────────────────
    def _active(self):
        run = self.run
        return (not getattr(run, "test_room", False) and run.floor is not None
                and run.player is not None)

    def _see_all(self):
        run = self.run
        return bool(getattr(run, "reveal_all", False))

    def _buffers(self):
        if self.layer is None:
            self.layer = _surface(VIEW)
            vt = (math.ceil(VIEW[0] / TILE) + 1, math.ceil(VIEW[1] / TILE) + 1)
            self._window = _surface(vt)
            self._scaled = _surface((vt[0] * TILE, vt[1] * TILE))

    def _lamp_pos(self, alpha):
        if self._lamp_memo_on:
            memo = self._lamp_memo
            if memo is not None and memo[0] == alpha:
                return memo[1]
            pos = self._lamp_pos_now(alpha)
            self._lamp_memo = (alpha, pos)
            return pos
        return self._lamp_pos_now(alpha)

    def _lamp_pos_now(self, alpha):
        p = self.run.player
        rp = p.render_pos(alpha)
        # ── V11 ── logi lampans eins og hann er teiknaður í ramma Sunnu (Player.lamp_offset)
        lamp_offset = getattr(p, "lamp_offset", None)
        off = lamp_offset() if lamp_offset is not None else None
        if off is not None:
            return round(rp.x) + off[0], round(rp.y) + off[1]
        dx = LAMP_OFFSET[0] if p.facing >= 0 else LAMP_OFFSET_LEFT
        ax, ay = self._lamp_anim_offset(p)
        return round(rp.x) + dx + ax, round(rp.y) + LAMP_OFFSET[1] + ay

    def _lamp_anim_offset(self, p):
        """P24b: hliðrun lampans í hreyfimynd Sunnu (render.anim: sveifla lampans,
        hopp, halli, kremja ...) miðað við kyrrstöðu, svo loginn og bjarminn fylgi
        hendinni. Lampinn (Y-pixill) er fundinn í rammanum (cache eftir ramma)."""
        assets = getattr(getattr(self.run, "game", None), "assets", None)
        if assets is None or not getattr(p, "sprite", None) or p.dead:
            return 0, 0
        try:
            pose = p.anim_pose()
        except Exception:               # noqa: BLE001 (aðeins útlit)
            return 0, 0
        if pose == _NEUTRAL_POSE:
            return 0, 0
        try:
            src = p.sprite_image()
            geom = p.anim_geometry()
            frame, fx, fy = _anim.frame(src, pose, geom)
        except Exception:               # noqa: BLE001
            return 0, 0
        base = self._find_lamp(src)
        here = self._find_lamp(frame)
        if base is None or here is None:
            # (t.d. hvítt höggblikk): rúmfræðilegt mat
            return pose.dx, pose.dy + pose.lamp
        return (fx + pose.dx + here[0] - base[0], fy + pose.dy + here[1] - base[1])

    def _find_lamp(self, img):
        hit = self._lamp_cache.get(img, False)
        if hit is not False:
            return hit
        found = None
        w, h = img.get_size()
        for y in range(h):
            for x in range(w):
                c = img.get_at((x, y))
                if c.a and (c.r, c.g, c.b) == LAMP_PIXEL:
                    found = (x, y)
                    break
            if found:
                break
        if len(self._lamp_cache) > 256:
            self._lamp_cache.clear()
        self._lamp_cache[img] = found
        return found

    def _oil(self):
        return float(self.run.player.lantern.oil)

    def _low_state(self):
        """(styrkur bjarma 0..1, kippur) lampans við lítið lýsi; endurtakanlegt úr t."""
        oil = self._oil()
        low = LAMP["low_oil"]
        if oil >= low or oil <= 0:
            return 1.0, False
        step = int(self.t * 1000.0 // LOW_FLICKER_MS)
        k = 1.0 - oil / low
        chance = KIPP_CHANCE[0] + (KIPP_CHANCE[1] - KIPP_CHANCE[0]) * k
        h = _hash(self.seed, step, 77)
        if h < chance:
            return KIPP_LEVEL, True
        if _hash(self.seed, step - 1, 77) < chance:
            return LOW_SURGE, False         # kviknar aftur: blossar augnablik
        lv = LOW_LEVELS[int(_hash(self.seed, step, 78) * len(LOW_LEVELS))]
        return lv, False

    def _glow_lights(self, alpha):
        """Ljós sem korn meta birtu sína út frá: (x, y, r)."""
        run = self.run
        out = self._lights
        out.clear()
        lantern = run.player.lantern
        lx, ly = self._lamp_pos(alpha)
        out.append((lx, ly, lantern.visual_radius()))
        for b in run.braziers:
            if b.lit and b.light_radius > 0:
                out.append((b.pos.x, b.pos.y, b.light_radius))
        for fl in getattr(run, "flares", ()):
            out.append((fl.pos[0], fl.pos[1], FLARE_HALO_R * 2.5 * fl.fraction))
        return out

    def _lights_in_view(self, ox, oy):
        """Ljósin sem geta náð punkti á skjánum (ox ≤ x < ox + VIEW[0] o.s.frv.); hin
        gefa 0 í _light_at fyrir alla slíka punkta (sama útkoma, styttri lykkja)."""
        x0, y0 = ox - 1, oy - 1
        x1, y1 = ox + VIEW[0] + 1, oy + VIEW[1] + 1
        return [lt for lt in self._lights
                if lt[0] + lt[2] > x0 and lt[0] - lt[2] < x1
                and lt[1] + lt[2] > y0 and lt[1] - lt[2] < y1]

    def _light_at(self, x, y, lights=None):
        best = 0.0
        for lx, ly, r in (self._lights if lights is None else lights):
            dx, dy = x - lx, y - ly
            d2 = dx * dx + dy * dy
            if d2 < r * r:
                f = _falloff(d2, r)
                if f > best:
                    best = f
        return best

    # ── Teikning ─────────────────────────────────
    def draw_floor(self, surf, cam, alpha):
        """V12: hrímbrún meðfram svelli, lag sem detail bakar einu sinni per hæð
        (DetailAddon.ice_rim, colorkey) lagt ofan á gólfið á undan verum og ljósi:
        ljós og sjónlína gilda um hana eins og gólfið. Engin ný mynd per ramma."""
        if not self._active():
            return
        det = self.run.addons.get("detail")
        rim = getattr(det, "ice_rim", None)
        if rim is None or det.rim_floor is not self.run.floor:
            return
        surf.blit(rim, (-int(cam[0]), -int(cam[1])))

    def draw_over(self, surf, cam, alpha):
        """Á heiminn á undan ljósi: sót (dökkt) og kippir lampans við lítið lýsi."""
        if not self._active():
            return
        run = self.run
        oil = self._oil()
        lv, kipp = self._low_state()
        self.kipp = kipp
        ox, oy = cam
        visible = None if self._see_all() else run.visible
        n = 0
        if 0 < oil < LAMP["low_oil"] and not run.player.dead:
            lx, ly = self._lamp_pos(alpha)
            n += self._lamp_soot(surf, lx - ox, ly - oy, oil, visible, ox, oy)
        if self.biome_id == 3:
            n += self._soot_flakes(surf, ox, oy, visible)
        if kipp:
            surf.fill(KIPP_DARKEN, special_flags=pygame.BLEND_RGB_MULT)
        self.counts["over"] = n

    def _lamp_soot(self, surf, sx, sy, oil, visible, ox, oy):
        """P24b: sýnileg reykslæða úr lampanum: hnoðrar sem stækka (1 → 3 px), hlykkjast
        og þynnast (dither) á leið upp; dökk brún neðst svo hún sjáist á ljósu gólfi."""
        t = self.t
        k = 1.0 - oil / LAMP["low_oil"]
        n = 0
        for i in range(SOOT_SLOTS):
            life = SOOT_LIFE[0] + (SOOT_LIFE[1] - SOOT_LIFE[0]) * _hash(self.seed, i, 3)
            u = t / life + _hash(self.seed, i, 4)
            cyc = int(u)
            age = u - cyc
            if _hash(self.seed, i, cyc, 5) > 0.45 + 0.55 * k:
                continue
            drift = (_hash(self.seed, i, cyc, 6) - 0.5) * 12.0
            x = sx + drift * age + math.sin(age * 5.0 + i * 0.7) * (1.0 + 2.5 * age)
            y = sy - 3 - SOOT_RISE * age
            px, py = int(x), int(y)
            if visible is not None and ((px + ox) // TILE, (py + oy) // TILE) not in visible:
                continue
            if age < 0.3:
                fill_clipped(surf, SOOT_EDGE, (px, py, 1, 2))
                surf.fill(SOOT_COLOR, (px, py, 1, 1))
            elif age < 0.65:
                fill_clipped(surf, SOOT_COLOR, (px, py, 2, 2))
                surf.fill(SOOT_COLOR2, (px, py, 1, 1))
            else:
                for dx, dy in ((0, 0), (2, 0), (1, 1), (0, 2), (2, 2)):
                    if (dx + dy + cyc) % 2 == 0 or age < 0.85:
                        surf.fill(SOOT_COLOR2, (px - 1 + dx, py - 1 + dy, 1, 1))
            n += 1
        return n

    def _soot_flakes(self, surf, ox, oy, visible):
        t = self.t
        W, H = VIEW[0] + 2 * CULL_MARGIN, VIEW[1] + 2 * CULL_MARGIN
        n = 0
        for bx, by, fall, vx, sway_p, ph in self.soot_flakes:
            x = (bx * W + vx * t - ox) % W - CULL_MARGIN
            x += math.sin(t * 2 * math.pi / sway_p + ph * 6.283) * ASH_SWAY
            y = (by * H + fall * t - oy) % H - CULL_MARGIN
            px, py = int(x), int(y)
            if not (0 <= px < VIEW[0] and 0 <= py < VIEW[1]):
                continue
            if visible is not None and ((px + ox) // TILE, (py + oy) // TILE) not in visible:
                continue
            surf.fill(SOOT_FLAKE_COLOR, (px, py, 1, 1))
            n += 1
        return n

    def draw_emissive(self, surf, cam, alpha):
        if not self._active():
            return
        run = self.run
        see_all = self._see_all()
        lm = run.lightmap
        if not see_all and (lm is None or not lm.has_visibility):
            return              # sjónlína ekki komin: ekkert má glóa
        self._buffers()
        self._lamp_memo = None
        self._lamp_memo_on = True
        try:
            self._draw_emissive_layer(surf, run, lm, see_all, cam, alpha)
        finally:
            self._lamp_memo_on = False
            self._lamp_memo = None

    def _draw_emissive_layer(self, surf, run, lm, see_all, cam, alpha):
        layer = self.layer
        layer.fill(BLACK)
        ox, oy = int(cam[0]), int(cam[1])
        visible = None if see_all else run.visible
        self._glow_lights(alpha)

        halos = []
        self._collect_halos(halos, alpha, ox, oy)
        self._draw_halos(layer, halos, ox, oy)
        self._sunna_hole(layer, alpha, ox, oy)      # V12: á eftir bjarma, á undan loga lampans
        np = 0
        np += self._draw_flames(layer, ox, oy, visible)
        np += self._draw_lamp(layer, alpha, ox, oy)
        if self.biome_id == 1:
            self._draw_cracks(layer, ox, oy, visible)
            np += self._crack_embers(layer, ox, oy, visible, MAX_PARTICLES - np)
        elif self.biome_id == 2:
            np += self._draw_snow(layer, ox, oy, visible, MAX_PARTICLES - np)
            self._draw_glints(layer, ox, oy, visible)
            np += self._draw_breath(layer, alpha, ox, oy)
        elif self.biome_id == 3:
            np += self._draw_ash(layer, ox, oy, visible, MAX_PARTICLES - np)
            np += self._far_embers(layer, ox, oy, visible, MAX_PARTICLES - np)
        np += self._draw_dust(layer, alpha, ox, oy, visible, MAX_PARTICLES - np)
        self.counts["particles"] = np

        if not see_all:
            self._apply_mask(layer, lm, ox, oy)
        surf.blit(layer, (0, 0), special_flags=pygame.BLEND_RGB_ADD)

    def _apply_mask(self, layer, lm, ox, oy):
        """Margfaldar lagið með sjónlínumaskanum (sýnileg tiles hvít, annað svart).
        P30: mjúki maskinn úr LightMap (sóttur, ekki endurreiknaður), sú útgáfa hans sem
        er núll utan sýnilegra tiles: glóðin dofnar mjúklega inn að brúninni."""
        soft = getattr(lm, "soft_visibility_inner", None)
        if soft is not None:
            got = soft((ox, oy))
            if got is not None:
                layer.blit(got[0], got[1], special_flags=pygame.BLEND_RGB_MULT)
                return
        tx0, ty0 = ox // TILE, oy // TILE
        scaled = self._scaled
        vis, ref = lm._vis_mask, lm._vis_ref
        key = self._mask_key
        if not (key is not None and key[0] is lm and key[1] is vis and key[2] is ref
                and key[3] == tx0 and key[4] == ty0):
            window = self._window
            window.fill(BLACK)
            window.blit(vis, (-tx0, -ty0))
            pygame.transform.scale(window, scaled.get_size(), scaled)
            self._mask_key = (lm, vis, ref, tx0, ty0)
        layer.blit(scaled, (tx0 * TILE - ox, ty0 * TILE - oy),
                   special_flags=pygame.BLEND_RGB_MULT)

    # ── Bjarmi ───────────────────────────────────
    def _collect_halos(self, out, alpha, ox, oy):
        """(forgangur, fjarlægð², x, y, rx, ry, litur, styrkur)."""
        run = self.run
        player = run.player
        px, py = player.pos.x, player.pos.y
        x0, y0 = ox - CULL_MARGIN * 3, oy - CULL_MARGIN * 3
        x1, y1 = ox + VIEW[0] + CULL_MARGIN * 3, oy + VIEW[1] + CULL_MARGIN * 3

        def add(prio, x, y, rx, ry, color, level, core=False):
            if level <= 0 or rx < 1 or not (x0 <= x <= x1 and y0 <= y <= y1):
                return
            d2 = (x - px) ** 2 + (y - py) ** 2
            out.append((prio, d2, x, y, rx, ry, color, level, core))

        t = self.t
        # Lampi Sunnu
        oil = self._oil()
        lx, ly = self._lamp_pos(alpha)
        lantern = player.lantern
        if not player.dead:
            if oil > 0:
                lv, _ = self._low_state()
                frac = min(1.0, oil / lantern.max_oil)
                low = LAMP["low_oil"] / lantern.max_oil
                strength = LAMP_HALO_MIN + (LAMP_HALO_PEAK - LAMP_HALO_MIN) * max(
                    0.0, (frac - low) / (1.0 - low))
                strength *= lv
                self._warm_lamp()
                fl = int(t * 1000.0 // LAMP_FLICKER_MS)
                strength *= 0.9 + 0.1 * _hash(self.seed, fl, 11)
                r = lantern.visual_radius() * LAMP_HALO_FRAC
                add(0, lx, ly, r, r, LAMP["color"], strength)
                add(0, lx, ly, LAMP_HALO_CORE_R * (0.6 + 0.4 * lv),
                    LAMP_HALO_CORE_R * (0.6 + 0.4 * lv), LAMP_CORE_COLOR, strength * 1.2,
                    core=True)
            else:
                pulse = 0.5 + 0.5 * math.sin(t * 2 * math.pi / WICK_PERIOD)
                add(0, lx, ly, WICK_HALO_R, WICK_HALO_R, WICK_COLOR, 0.10 + 0.08 * pulse)
        # Eldstæði
        for i, b in enumerate(run.braziers):
            if not b.lit or b.light_radius <= 0:
                continue
            grow = b.light_radius / max(1.0, float(LAMP["brazier_radius"]))
            fl = int(t * 1000.0 // BRAZIER_FLICKER_MS)
            h = _hash(self.seed, i, fl, 21)
            bx, by = b.pos.x, b.pos.y + BRAZIER_FLAME_Y
            r = (BRAZIER_HALO_R + (h - 0.5) * 4) * grow
            add(1, bx, by, r, r, LAMP["brazier_color"], BRAZIER_HALO_LEVEL * (0.85 + 0.3 * h))
            rc = BRAZIER_CORE_R * grow * (0.9 + 0.2 * _hash(self.seed, i, fl, 22))
            add(1, bx, by, rc, rc, BRAZIER_CORE_COLOR, BRAZIER_CORE_LEVEL, core=True)
        # Blossar
        for fl in getattr(run, "flares", ()):
            f = fl.fraction
            add(1, fl.pos[0], fl.pos[1], FLARE_HALO_R, FLARE_HALO_R, FLARE_HALO_COLOR,
                FLARE_HALO_LEVEL * f)
        # Skot sem lýsa og sprengingar
        for p in run.projectiles.active:
            if p.alive and p.light_radius > 0:
                pp = p.render_pos(alpha)
                r = p.light_radius * PROJ_HALO_FRAC
                add(2, pp.x, pp.y, r, r, PROJ_HALO_COLOR, PROJ_HALO_LEVEL)
        for bl in getattr(run, "blasts", ()):
            r = bl.radius * BLAST_HALO_FRAC
            add(2, bl.pos[0], bl.pos[1], r, r, BLAST_HALO_COLOR,
                BLAST_HALO_LEVEL * bl.fraction)
        # Lýsis-pickups, rúnasteinar, stigi
        for pk in run.pickups:
            if pk.alive and pk.kind == "oil":
                pulse = 0.8 + 0.2 * math.sin(t * 4.0 + pk.pos.x * 0.1)
                add(3, pk.pos.x, pk.pos.y, OIL_HALO_R, OIL_HALO_R, OIL_HALO_COLOR,
                    OIL_HALO_LEVEL * pulse)
        for stone in getattr(run, "rune_stones", ()):
            if stone.alive:
                lvl = RUNE_HALO_LEVEL * (0.5 if stone.used else 1.0)
                pulse = 0.85 + 0.15 * math.sin(t * 1.6)
                add(3, stone.pos.x, stone.pos.y - 2, RUNE_HALO_R, RUNE_HALO_R,
                    RUNE_HALO_COLOR, lvl * pulse)
        stairs = run.stairs() if hasattr(run, "stairs") else None
        if stairs is not None:
            add(3, stairs.pos.x, stairs.pos.y, STAIRS_HALO_R, STAIRS_HALO_R,
                STAIRS_HALO_COLOR, STAIRS_HALO_LEVEL)
        # Sprungur (biome 1) og horn (biome 3)
        for cx, cy, tx, ty, period, phase, _ov, _s in self.cracks:
            lvl = self._crack_level(period, phase)
            add(4, cx, cy, CRACK_HALO_R, CRACK_HALO_R, CRACK_HALO_COLOR,
                CRACK_HALO_LEVEL * lvl)
        for cx, cy, tx, ty, color, level, period, phase in self.corners:
            pulse = 0.7 + 0.3 * math.sin(2 * math.pi * (t / period + phase))
            add(4, cx, cy, CORNER_HALO[0], CORNER_HALO[1], color, level * pulse)

    def _warm_lamp(self):
        """V50: bjarmar lampans eftir öllum lýsisferlinum (lýsi ≥ low_oil, fullur kraftur:
        radíusflökt ±flicker_px × styrkflökt 0,9–1,0) smíðaðir þegar margfaldarar
        lampans (light_mult, min_radius_frac, max_oil) eru nýir: við hleðslu hæðar og ef
        rún breytir þeim. Lýsi sem minnkar í bardaga biður þá ekki um nýja mynd. Lítið
        lýsi (flöktandi styrkur) og tímabundin dimma (`dim`, `dims`) eru utan þessa."""
        lantern = self.run.player.lantern
        key = (lantern.light_mult, lantern.min_radius_frac, lantern.max_oil)
        if key == getattr(self, "_lamp_warm", None):
            return
        self._lamp_warm = key
        for k in lamp_halo_keys(*key):
            _halo_image(*k)

    def _draw_halos(self, layer, halos, ox, oy):
        """P24b: stóru bjarmarnir fara á eigið lag með MAX-blöndun (bjarmar ólíkra ljósa
        sem skarast leggjast ekki saman í hvítt) og lagið er svo lagt við (ADD); litlu,
        heitu kjarnarnir (lampi, eldstæði) eru lagðir beint við eins og áður."""
        halos.sort(key=lambda h: (h[0], h[1]))
        if self._halo_layer is None:
            self._halo_layer = _surface(VIEW)
            self._hl_dirty = pygame.Rect(0, 0, 0, 0)
        hl = self._halo_layer
        dirty = self._hl_dirty
        if dirty is None:
            hl.fill(BLACK)
        elif dirty.w and dirty.h:
            hl.fill(BLACK, dirty)
        hits = []
        cores = self._cores
        cores.clear()
        n = 0
        mx = pygame.BLEND_RGB_MAX
        for prio, _d2, x, y, rx, ry, color, level, core in halos:
            if n >= MAX_HALOS:
                break
            q = _quant(level)
            if q <= 0:
                continue
            rxi = max(HALO_R_STEP, int(round(rx / HALO_R_STEP)) * HALO_R_STEP)
            ryi = max(1, int(round(ry / HALO_R_STEP)) * HALO_R_STEP) if ry != rx else rxi
            img = _halo_image(rxi, ryi, _scale(color, q / HALO_LEVELS))
            pos = (int(x) - ox - rxi, int(y) - oy - ryi)
            if core:
                cores.append((img, pos))
            else:
                r = hl.blit(img, pos, special_flags=mx)
                if r.w and r.h:
                    hits.append(r)
            n += 1
        # Utan `area` er bjarmalagið svart: ADD þar breytir engu (sama útkoma).
        area = hits[0].unionall(hits[1:]) if hits else pygame.Rect(0, 0, 0, 0)
        self._hl_dirty = area
        if n and area.w and area.h:
            layer.blit(hl, area.topleft, area, special_flags=pygame.BLEND_RGB_ADD)
            for img, pos in cores:
                layer.blit(img, pos, special_flags=pygame.BLEND_RGB_ADD)
        self.counts["halos"] = n

    # ── V12: gat í bjarmann þar sem Sunna er ─────
    def _sunna_frame(self, alpha, ox, oy):
        """(rammamynd, staða á skjánum) eins og Player.draw teiknar Sunnu (anim.frame,
        sprite_topleft, dx/dy stöðunnar), eða None þegar hún er ekki teiknuð."""
        p = self.run.player
        if not getattr(p, "sprite", None) or getattr(p, "hurt_blink_hidden", False):
            return None
        try:
            img = p.sprite_image()
            pose = p.anim_pose()
            frame, fx, fy = _anim.frame(img, pose, p.anim_geometry())
            sx, sy = p.screen_pos((ox, oy), alpha)
            left, top = p.sprite_topleft(img, sx, sy)
        except Exception:               # noqa: BLE001 (aðeins útlit)
            return None
        return frame, (left + fx + pose.dx, top + fy + pose.dy)

    def _sunna_hole(self, layer, alpha, ox, oy):
        """V12: bjarmalagið margfaldað (BLEND_RGB_MULT) með skuggamynd Sunnu: innan
        hennar helst SUNNA_HALO_KEEP / 255 af bjarmanum, utan hennar breytist ekkert.
        Logi lampans og ryk eru teiknuð á eftir og haldast. V11: vopnið í hendi hennar
        (Player.held_weapon) er hluti af skuggamyndinni."""
        keep = SUNNA_HALO_KEEP
        if keep >= 255:
            return
        got = self._sunna_frame(alpha, ox, oy)
        if got is None:
            return
        frame, pos = got
        parts = [(_silhouette(frame), pos)]
        held = self._sunna_held(alpha, ox, oy)                  # ── V11 ──
        if held is not None:
            parts.append((_silhouette(held[0]), held[1]))
        rect = pygame.Rect(pos, parts[0][0].get_size())
        for mask, at in parts[1:]:
            rect.union_ip(pygame.Rect(at, mask.get_size()))
        w, h = rect.size
        buf = self._sil_buf
        if buf is None or buf.get_width() < w or buf.get_height() < h:
            bw, bh = SUNNA_SIL_BUF
            if buf is not None:
                bw, bh = max(bw, buf.get_width()), max(bh, buf.get_height())
            buf = self._sil_buf = _surface((max(bw, w), max(bh, h)))
        k = max(0, int(keep))
        buf.fill(WHITE, (0, 0, w, h))
        for mask, at in parts:
            mask.to_surface(buf, setcolor=(k, k, k), unsetcolor=None,
                            dest=(at[0] - rect.x, at[1] - rect.y))
        layer.blit(buf, rect.topleft, (0, 0, w, h), special_flags=pygame.BLEND_RGB_MULT)

    def _sunna_held(self, alpha, ox, oy):
        """V11: (mynd, staða) vopnsins í hendi Sunnu eins og Player.draw teiknar það, eða None."""
        p = self.run.player
        held_weapon = getattr(p, "held_weapon", None)
        if held_weapon is None or getattr(p, "hurt_blink_hidden", False):
            return None
        try:
            img = p.sprite_image()
            sx, sy = p.screen_pos((ox, oy), alpha)
            left, top = p.sprite_topleft(img, sx, sy)
            return held_weapon(left, top, p.anim_pose())
        except Exception:               # noqa: BLE001 (aðeins útlit)
            return None

    # ── Logar ────────────────────────────────────
    def _draw_flames(self, layer, ox, oy, visible):
        run = self.run
        t = self.t
        add = pygame.BLEND_RGB_ADD
        n = 0
        for i, b in enumerate(run.braziers):
            if not b.lit:
                continue
            bx, by = int(b.pos.x), int(b.pos.y)
            if not (ox - CULL_MARGIN <= bx <= ox + VIEW[0] + CULL_MARGIN
                    and oy - CULL_MARGIN <= by <= oy + VIEW[1] + CULL_MARGIN):
                continue
            if visible is not None and (bx // TILE, by // TILE) not in visible:
                continue
            step = int(t * 1000.0 // BRAZIER_FRAME_MS)
            frame = FLAME_FRAMES[int(_hash(self.seed, i, step, 31) * len(FLAME_FRAMES))]
            layer.blit(_flame(frame), (bx - ox + FLAME_ORIGIN[0], by - oy + FLAME_ORIGIN[1]),
                       special_flags=add)
            # Neistar
            sx, sy = bx - ox, by - oy + BRAZIER_FLAME_Y - 4
            for k in range(SPARK_SLOTS):
                life = SPARK_LIFE[0] + (SPARK_LIFE[1] - SPARK_LIFE[0]) * _hash(self.seed, i, k, 32)
                u = t / life + _hash(self.seed, i, k, 33)
                cyc = int(u)
                age = u - cyc
                rise = SPARK_RISE[0] + (SPARK_RISE[1] - SPARK_RISE[0]) * _hash(i, k, cyc, 34)
                drift = (_hash(i, k, cyc, 35) - 0.5) * 8.0
                x = sx + drift * age + math.sin(age * 9.0 + k) * 1.2
                y = sy - rise * age
                c = SPARK_COLORS[min(len(SPARK_COLORS) - 1, int(age * len(SPARK_COLORS)))]
                layer.fill(c, (int(x), int(y), 1, 1))
                n += 1
        return n

    def _draw_lamp(self, layer, alpha, ox, oy):
        player = self.run.player
        if player.dead:
            return 0
        lx, ly = self._lamp_pos(alpha)
        sx, sy = int(lx) - ox, int(ly) - oy
        t = self.t
        oil = self._oil()
        if oil <= 0:
            pulse = 0.5 + 0.5 * math.sin(t * 2 * math.pi / WICK_PERIOD)
            layer.fill(_scale(WICK_COLOR, 0.5 + 0.4 * pulse), (sx, sy, 1, 1))
            return 1
        lv, kipp = self._low_state()
        if kipp:
            return 0
        step = int(t * 1000.0 // LAMP_FLICKER_MS)
        frame = LAMP_FLAME[int(_hash(self.seed, step, 41) * len(LAMP_FLAME))]
        for dx, dy, c in frame:
            layer.fill(_scale(c, lv), (sx + dx, sy + dy, 1, 1))
        return len(frame)

    # ── Biome 1 ──────────────────────────────────
    def _crack_level(self, period, phase):
        s = 0.5 + 0.5 * math.sin(2 * math.pi * (self.t / period + phase))
        return CRACK_LEVELS[min(len(CRACK_LEVELS) - 1, int(s * len(CRACK_LEVELS)))]

    def _crack_in_view(self, cx, cy, ox, oy):
        return (ox - TILE <= cx <= ox + VIEW[0] + TILE
                and oy - TILE <= cy <= oy + VIEW[1] + TILE)

    def _draw_cracks(self, layer, ox, oy, visible):
        add = pygame.BLEND_RGB_ADD
        for cx, cy, tx, ty, period, phase, overlays, _s in self.cracks:
            if not overlays or not self._crack_in_view(cx, cy, ox, oy):
                continue
            if visible is not None and (tx, ty) not in visible:
                continue
            s = 0.5 + 0.5 * math.sin(2 * math.pi * (self.t / period + phase))
            img = overlays[min(len(overlays) - 1, int(s * len(overlays)))]
            layer.blit(img, (tx * TILE - 1 - ox, ty * TILE - 1 - oy), special_flags=add)

    def _crack_embers(self, layer, ox, oy, visible, budget):
        t = self.t
        n = 0
        for ci, (cx, cy, tx, ty, period, phase, _ov, s) in enumerate(self.cracks):
            if n >= budget:
                break
            if not self._crack_in_view(cx, cy, ox, oy):
                continue
            if visible is not None and (tx, ty) not in visible:
                continue
            for k in range(CRACK_EMBER_SLOTS):
                life = CRACK_EMBER_LIFE[0] + (CRACK_EMBER_LIFE[1] - CRACK_EMBER_LIFE[0]) * \
                    _hash(s, k, 51)
                u = t / life + _hash(s, k, 52)
                cyc = int(u)
                if _hash(s, k, cyc, 53) > CRACK_EMBER_CHANCE:
                    continue
                age = u - cyc
                rise = CRACK_EMBER_RISE[0] + (CRACK_EMBER_RISE[1] - CRACK_EMBER_RISE[0]) * \
                    _hash(s, k, cyc, 54)
                x0 = cx + (_hash(s, k, cyc, 55) - 0.5) * 10
                x = x0 + math.sin(age * 5.0 + k * 2.0) * 2.0 - ox
                y = cy + (_hash(s, k, cyc, 56) - 0.5) * 8 - rise * age - oy
                c = CRACK_EMBER_COLORS[min(2, int(age * 3))]
                layer.fill(c, (int(x), int(y), 1, 1))
                n += 1
        return n

    # ── Biome 2 ──────────────────────────────────
    def _draw_snow(self, layer, ox, oy, visible, budget):
        t = self.t
        W, H = VIEW[0] + 2 * CULL_MARGIN, VIEW[1] + 2 * CULL_MARGIN
        n = 0
        lights = self._lights_in_view(ox, oy)
        vw, vh = VIEW
        sin, pi = math.sin, math.pi
        for flake in self.snow:
            if n >= budget:
                break
            # snow_pos() í línu (sömu reikniaðgerðir í sömu röð)
            bx, by, par, fall, vx, sway, sway_p, ph, lvl, size = flake[:10]
            x = (bx * W + vx * t - ox * par) % W - CULL_MARGIN
            x += sin(t * 2 * pi / sway_p + ph * 6.283) * sway
            y = (by * H + fall * t - oy * par) % H - CULL_MARGIN
            px, py = int(x), int(y)
            if not (0 <= px < vw and 0 <= py < vh):
                continue
            wx, wy = px + ox, py + oy
            if visible is not None and (wx // TILE, wy // TILE) not in visible:
                continue
            light = self._light_at(wx, wy, lights) if lights else 0.0
            k = lvl * (SNOW_LIGHT_BASE + (1.0 - SNOW_LIGHT_BASE) * light)
            k = int(k * 4 + 0.5) / 4.0
            if k <= 0:
                continue
            c = _scale(SNOW_COLOR, k)
            layer.fill(c, (px, py, 1, 1))
            if size > 1:
                layer.fill(_scale(c, 0.5), (px + 1, py, 1, 1))
                layer.fill(_scale(c, 0.5), (px, py + 1, 1, 1))
            n += 1
        return n

    def _draw_glints(self, layer, ox, oy, visible):
        t = self.t
        n = 0
        for gx, gy, tx, ty, period, phase in self._glints_near(oy):
            if n >= MAX_GLINTS:
                break
            if not (ox <= gx < ox + VIEW[0] and oy <= gy < oy + VIEW[1]):
                continue
            if visible is not None and (tx, ty) not in visible:
                continue
            u = t / period + phase
            age = (u - int(u)) * period
            if age >= GLINT_ON:
                continue
            stage = age / GLINT_ON                      # 0..1: kviknar, nær hámarki, slokknar
            arm = (0, 1, 2, 2, 1, 0)[min(5, int(stage * 6))]
            lvl = (0.5, 0.8, 1.0, 1.0, 0.8, 0.5)[min(5, int(stage * 6))]
            sx, sy = gx - ox, gy - oy
            c = _scale(GLINT_COLOR, lvl)
            layer.fill(c, (sx, sy, 1, 1))
            for a in range(1, arm + 1):
                ca = _scale(GLINT_COLOR, lvl * (0.6 if a == 1 else 0.35))
                layer.fill(ca, (sx - a, sy, 1, 1))
                layer.fill(ca, (sx + a, sy, 1, 1))
                layer.fill(ca, (sx, sy - a, 1, 1))
                layer.fill(ca, (sx, sy + a, 1, 1))
            n += 1
        self.counts["glints"] = n

    def _glints_near(self, oy):
        """Glampar í röðum sem geta verið á skjánum, í sömu röð og self.glints (listinn er
        í röð eftir ty frá _scan_glints); allur listinn ef hann er það ekki."""
        glints = self.glints
        if self._glint_rows_of is not glints:
            rows = [g[3] for g in glints]
            ok = all(rows[i] <= rows[i + 1] for i in range(len(rows) - 1))
            self._glint_rows = rows if ok else None
            self._glint_rows_of = glints
        rows = self._glint_rows
        if rows is None:
            return glints
        lo = bisect.bisect_left(rows, oy // TILE - 1)
        hi = bisect.bisect_right(rows, (oy + VIEW[1]) // TILE + 1)
        return glints[lo:hi]

    def _draw_breath(self, layer, alpha, ox, oy):
        player = self.run.player
        if player.dead:
            return 0
        u = self.t / BREATH_PERIOD
        age = (u - int(u)) * BREATH_PERIOD
        if age >= BREATH_ON:
            return 0
        cyc = int(u)
        k = age / BREATH_ON
        rp = player.render_pos(alpha)
        f = 1 if player.facing >= 0 else -1
        bx = rp.x + f * BREATH_OFFSET[0] - ox
        by = rp.y + BREATH_OFFSET[1] - oy
        lvl = (0.55, 0.45, 0.32, 0.2, 0.1)[min(4, int(k * 5))]
        light = self._light_at(rp.x + f * BREATH_OFFSET[0], rp.y + BREATH_OFFSET[1])
        c = _scale(BREATH_COLOR, lvl * (0.5 + 0.5 * light))
        spread = 1.0 + 4.0 * k
        n = 0
        for i in range(BREATH_PUFFS):
            a = _hash(self.seed, cyc, i, 61) * 2 * math.pi
            d = spread * (0.4 + 0.6 * _hash(self.seed, cyc, i, 62))
            x = bx + f * 7.0 * k + math.cos(a) * d
            y = by - 3.0 * k + math.sin(a) * d * 0.6
            layer.fill(c, (int(x), int(y), 1, 1))
            n += 1
        return n

    # ── Biome 3 ──────────────────────────────────
    def _draw_ash(self, layer, ox, oy, visible, budget):
        t = self.t
        W, H = VIEW[0] + 2 * CULL_MARGIN, VIEW[1] + 2 * CULL_MARGIN
        n = 0
        lights = self._lights_in_view(ox, oy)
        for bx, by, fall, vx, sway_p, ph, lvl in self.ash:
            if n >= budget:
                break
            x = (bx * W + vx * t - ox) % W - CULL_MARGIN
            x += math.sin(t * 2 * math.pi / sway_p + ph * 6.283) * ASH_SWAY
            y = (by * H + fall * t - oy) % H - CULL_MARGIN
            px, py = int(x), int(y)
            if not (0 <= px < VIEW[0] and 0 <= py < VIEW[1]):
                continue
            wx, wy = px + ox, py + oy
            if visible is not None and (wx // TILE, wy // TILE) not in visible:
                continue
            light = self._light_at(wx, wy, lights)
            k = ASH_LEVEL * lvl * (0.3 + 0.7 * light)
            k = int(k * 6 + 0.5) / 6.0
            if k <= 0:
                continue
            c = _scale(ASH_COLOR, k)
            layer.fill(c, (px, py, 1, 1))
            if lvl > ASH_BIG:                   # stærri flygsur: 2 px, ytri dekkri
                layer.fill(_scale(c, 0.5), (px + 1, py, 1, 1))
            n += 1
        return n

    def _far_embers(self, layer, ox, oy, visible, budget):
        run = self.run
        t = self.t
        n = 0
        for i, b in enumerate(run.braziers):
            if not b.lit or n >= budget:
                continue
            bx, by = b.pos.x, b.pos.y + BRAZIER_FLAME_Y - 4
            if not (ox - 100 <= bx <= ox + VIEW[0] + 100 and oy - 100 <= by <= oy + VIEW[1] + 100):
                continue
            for k in range(FAR_EMBER_SLOTS):
                life = FAR_EMBER_LIFE[0] + (FAR_EMBER_LIFE[1] - FAR_EMBER_LIFE[0]) * \
                    _hash(self.seed, i, k, 71)
                u = t / life + _hash(self.seed, i, k, 72)
                cyc = int(u)
                age = u - cyc
                rng_ = FAR_EMBER_RANGE[0] + (FAR_EMBER_RANGE[1] - FAR_EMBER_RANGE[0]) * \
                    _hash(i, k, cyc, 73)
                ang = -math.pi / 2 + (_hash(i, k, cyc, 74) - 0.5) * 2.2
                x = bx + math.cos(ang) * rng_ * age + math.sin(age * 7.0 + k) * 3.0
                y = by + math.sin(ang) * rng_ * age * 0.7 - 10.0 * age
                px, py = int(x) - ox, int(y) - oy
                if not (0 <= px < VIEW[0] and 0 <= py < VIEW[1]):
                    continue
                if visible is not None and (int(x) // TILE, int(y) // TILE) not in visible:
                    continue
                c = CRACK_EMBER_COLORS[min(2, int(age * 3))]
                if age > 0.85 and int(t * 12 + k) % 2:
                    continue            # blikkar áður en hún slokknar
                layer.fill(c, (px, py, 1, 1))
                n += 1
        return n

    # ── Öll biome ────────────────────────────────
    def _draw_dust(self, layer, alpha, ox, oy, visible, budget):
        if self._oil() <= 0 or self.run.player.dead:
            return 0
        t = self.t
        lx, ly = self._lamp_pos(alpha)
        r = self.run.player.lantern.visual_radius()
        B = DUST_BOX
        x0, y0 = lx - B / 2, ly - B / 2
        n = 0
        for bx, by, vx, vy, sway_p, ph in self.dust:
            if n >= budget:
                break
            x = (bx * B + vx * t - x0) % B + x0
            y = (by * B + vy * t - y0) % B + y0
            x += math.sin(t * 2 * math.pi / sway_p + ph * 6.283) * 2.0
            dx, dy = x - lx, y - ly
            f = _falloff(dx * dx + dy * dy, r)
            if f < DUST_MIN_LIGHT:
                continue
            if visible is not None and (int(x) // TILE, int(y) // TILE) not in visible:
                continue
            k = int(DUST_LEVEL * f * 4 + 0.5) / 4.0
            if k <= 0:
                continue
            layer.fill(_scale(DUST_COLOR, k), (int(x) - ox, int(y) - oy, 1, 1))
            n += 1
        return n


BIOME_IDS = {"hraun": 1, "is": 2, "hellir": 3}

ADDON = AtmosphereAddon
