"""P03 · Dýpt og skraut hæða (POLISH.md U2): bakað einu sinni per hæð í bake_floor.

Allt er teiknað á afrit gólfmyndarinnar (run.floor_image); floor.surface og
AssetFactory.floor_surface eru ósnert. Engin spilun breytist: ekkert skraut fær
árekstur og floor.tiles, floor.blocked og props eru aðeins lesin.

Röð bökunar:
  1. gólf: grunnlitur, hellur með samskeytum (P24a; ís: rispur og snjór, mold:
     kögglar og fjalir), troðnar slóðir undir samskeytunum
  2. gólfskraut eftir biome (í klösum) og hrúgur upp við veggi
  3. sérkenni herbergja (rúnahringur, ábreiður, klóför, merki Boss-salar ...)
  4. mjúkur skuggi á gólfi við veggi (BLEND_RGB_MULT)
  5. veggir: toppar með klettaáferð, dökkri skör og ljósri brún gólfmegin (P24a);
     framhliðar (stuðlaberg, ísblokkir, hleðsla) ná upp á tile fyrir ofan (P24a)
  6. skraut á veggjum og í hornum, hlutir upp við norðurvegg
  7. hættu- og dyra-tile fá aftur upprunalega pixla; utan beltisins er svart

Slembi: eigin random.Random úr run.ctx.seed og númeri hæðar (ALDREI run.rng).
Litir eru úr litum biome og PALETTE, dekktir eða lýstir í þrepum.
"""

import math
import random

import pygame

from ..config import OUTLINE, PALETTE, TILE
from ..render.assets import BONE_COLOR, CRACK_COLOR, ICE_GLINT_COLOR, WALL_VISIBLE_TILES
from ..sprites import EXTRA_SPRITES
from ..world.floor import T_BONES, T_CRACK, T_DOOR, T_FLOOR, T_ICE, T_WALL
from . import Addon
from ..core.pgcompat import fill_clipped  # V50: rect klipptur (X27)

# ══ Sjónrænir fastar ════════════════════════════════
DETAIL_SEED_SALT = 0x5D3E7A11
DETAIL_SEED_MUL = 1000003
DETAIL_FLOOR_MUL = 7919

RESTORED_TILES = (T_DOOR, T_CRACK, T_ICE, T_BONES)   # ósnert: sömu pixlar og floor.surface

# Skuggi á gólfi við veggi: margföldunarstuðlar per px, dekkst næst veggnum.
SHADOW_NORTH = (0.62, 0.74, 0.85, 0.93)     # undir framhlið (4 px)
SHADOW_SIDE = (0.80, 0.91)                  # vinstri/hægri veggur (2 px)
SHADOW_SOUTH = (0.88,)                      # veggur fyrir neðan (1 px)
ICE_TAPER = (0.25, 0.5, 0.75)               # P24a: styrkur norðurskugga næst svelli (px 0, 1, 2)

# V12 · Hrímbrún meðfram svelli: á gólf-tile sem liggur að svelli, 2–4 px inn á gólfið;
# dýptin breytist um ±1 px á 2–4 px fresti. 1 px næst svellinu í ICE_RIM_EDGE, annars
# ICE_RIM_COLOR (litir: viðbót ritara). Útihorn flekanna fá 2 × 2 hrímblett á ská.
# Skraut fer í ANNAÐ lag ofan á gólfið: brúnin er bökuð einu sinni per hæð í eigið lag
# (DetailAddon.ice_rim, colorkey svart) og run.floor_image er óbreytt; atmosphere
# leggur lagið á heiminn í draw_floor.
ICE_RIM_DEPTH = (2, 4)
ICE_RIM_RUN = (2, 4)
ICE_RIM_EDGE = PALETTE["c"]                 # #7FD3E8
ICE_RIM_COLOR = PALETTE["s"]                # #B9BED0
ICE_RIM_KEY = (0, 0, 0)                     # gegnsætt í laginu (brúnin er aldrei svört)
ICE_RIM_SALT = 0x1CE12

# Suð (mjúkt, þröskuldað) fyrir rof í troðnum slóðum. Stóru gólfblettirnir (felulitir)
# eru horfnir í P24a: í þeirra stað koma hellur (SLABS).
LIGHT_NOISE_CELL = 16
NOISE_BLOCK = 1             # suð í 1 px (2 = grófari blokkir)
GRAIN_PER_TILE = 3          # stakir 1 px dílar (d/l) per gólf-tile: kornótt áferð
LIGHT_BLOT_MIX = 0.10       # light1 = blanda gólfs og veggjar

# P24a · Hellugólf: óreglulegar hellur í múrsteinsröð (punktanet með hnikum).
# cw/rh: bil punkta (hellan er 2 × cw á breidd), jx/jy: hnik punkta, hdrop: líkur á
# að lárétt samskeyti vanti (hellur renna saman), vkeep/vextra: lóðrétt samskeyti,
# part: hluti hvers samskeytis sem er teiknaður (1.0 = allt; mold: rofnar sprungur),
# tones: (litur, líkur) á hellu í öðrum tón, hi: litur brúnar við samskeyti.
SLABS = {
    1: dict(cw=13, rh=12, jx=3, jy=2, hdrop=0.16, vkeep=0.92, vextra=0.10, part=1.0,
            tones=(("d", 0.14), ("lt", 0.10)), hi="hi"),
    2: dict(cw=24, rh=19, jx=6, jy=4, hdrop=0.30, vkeep=0.70, vextra=0.04, part=1.0,
            tones=(("d", 0.16), ("lt", 0.10)), hi="f"),
    3: dict(cw=26, rh=20, jx=7, jy=6, hdrop=0.45, vkeep=0.60, vextra=0.0, part=0.6,
            tones=(), hi="l"),
}
SLAB_HI_MIX = 0.30          # ljós brún við samskeyti: blanda gólfs og veggjar
SLAB_TONE_MIX = 0.12        # ljósari hellur
ICE_SCRATCH_PER_TILE = 0.30  # rispuhópar á ís (per gólf-tile)
ICE_SNOW_CHANCE = 0.22       # snjór í lægð við samskeyti (per punkt)
MUD_CLODS_PER_TILE = 2       # moldarkögglar per gólf-tile
MUD_PLANKS = (1, 3)          # fjalir per herbergi (min, max)

# P24a · Toppar veggja: samfelld klettaáferð (TOPTEX_SIZE px, endurtekin) margfölduð
# eftir fjarlægð frá gólfi; brún gólfmegin: dökk skör, ljós brún, ljós klettur.
TOPTEX_SIZE = 96
TOPTEX_SEED = 0x70F7E7
TOPTEX_DENSITY = 15         # einn steinn á hverja 15 px² áferðar
TOPTEX_BOULDERS = 0.15      # hlutfall stærri steina
TOP_FADE_K = 0.028          # birta = 1 − k · fjarlægð (px) frá gólfi ...
TOP_FADE_MIN = 0.40         # ... en aldrei dekkra en þetta
TOP_VARIANTS = 4            # afbrigði brúnar (hnik)
FACE_EXT = 10               # framhlið nær EXT px upp á vegg-tile fyrir ofan
# margföldun efst í hárri framhlið (efst → niður); síðustu 4 línurnar eru á framhliðar-tile
FACE_FADE = (0.42, 0.48, 0.54, 0.60, 0.66, 0.71, 0.76, 0.80, 0.84, 0.87,
             0.90, 0.93, 0.96, 0.98)

# Klasar gólfskrauts (suð sótt í miðju tile)
CLUSTER_CELL = 56
CLUSTER_HIGH = (0.20, 0.55)  # (efsta þekja suðs, líkur á skrauti) í miðjum klasa
CLUSTER_MID = (0.45, 0.10)
CLUSTER_LOW = 0.025
CORRIDOR_DECAL_MULT = 0.5

# Troðnar slóðir
PATH_CORE_W = 6             # breidd kjarnans í herbergjum (px)
PATH_EDGE_W = 10            # breidd dithered jaðars
PATH_KEEP = 0.78            # hlutfall slóðar sem helst (hitt rofið: blettótt)
CORRIDOR_ERODE_PX = 10      # slóð ganga: gangurinn (32 px) minnkaður um 10 px á hvorri hlið
PATH_MIX = 0.16             # slóð = blanda gólfs og veggjar (lítill munur í birtu)
PATH_WOBBLE_STEP = 12       # hliðarhnik slóðar á 12 px fresti
PATH_WOBBLE_PX = 2

# Hrúgur upp við veggi (líkur per gólf-tile sem snertir vegg)
WALL_PILE_CHANCE = {1: 0.22, 2: 0.38, 3: 0.16}

# Skraut á framhliðum (líkur per framhliðar-tile)
FACE_DECOR = {
    1: (("drip", 0.10), ("seep", 0.07), ("crack", 0.09), ("root", 0.05), ("torch", 0.035)),
    2: (("icicle", 0.40), ("crack", 0.06), ("torch", 0.03)),
    3: (("chain", 0.08), ("root", 0.08), ("drip", 0.05), ("crack", 0.06), ("torch", 0.04)),
}
WEB_CHANCE = {1: 0.45, 2: 0.25, 3: 0.6}
POST_EVERY = 5              # timburstoð í Grýluhelli: um það bil fimmta hvert framhliðar-tile
WALL_OBJECTS = {            # hlutir sem standa á gólfi upp við norðurvegg
    1: (("stalagmite", 4), ("rubble", 3), ("urn", 1), ("staves", 1)),
    2: (("crystal", 4), ("stalagmite", 2), ("rubble", 2)),
    3: (("crate", 3), ("sack", 3), ("staves", 2), ("urn", 2), ("boneheap", 2)),
}
WALL_OBJECT_ROOMS = ("combat", "elite", "chest", "rune", "merchant", "start")
WALL_OBJECT_MAX = 2         # mest per herbergi
WALL_OBJECT_SPACING = 3     # tiles á milli
DOOR_CLEARANCE = 2          # tiles frá dyrum (Chebyshev) án hluta

# Sérkenni herbergja
RUNE_RING_R = (22, 34)      # innri og ytri hringur (px) um rúnasteininn
RUNE_GLYPH_R = 28
RUNE_GLYPHS = 8
BOSS_EMBLEM_R = (16, 46, 56)  # innri hringur, sólargeislar enda, ytri hringur
BOSS_RAYS = 16
CHEST_RUG = (44, 30)
MERCHANT_RUG = (64, 40)
FEATURE_CLEAR_R = {"rune": 40, "chest": 34, "merchant": 42, "boss": 62}
STAIR_FAN_TILES = 3
STAIR_INSET = 3             # P24a: opið nær yfir 2 tiles nema 3 px karma hvorum megin
STAIR_STEPS = 4
STAIR_TINT = (28, 34, 50)   # kalt ljós (ADD) efst í geislanum á gólfinu
WEB_R = (10, 13)            # P24a: radíus vefja (px)
WEB_SPOKES = (0.10, 0.62, 1.05, 1.47)   # horn geislaþráða (rad, 0 = lárétt út frá horni)
WEB_RINGS = (0.38, 0.68, 0.96)          # þverþræðir (hlutfall af radíus)
COLD_COLOR = "#B9BED0"      # kalt loft úr uppganginum (PALETTE "s")
COLD_MIX = 0.16

# Litir (hex) sem eru ekki litir biome; aðrir eru úr PALETTE
FROST_COLOR = ICE_GLINT_COLOR
STRAW_COLOR = PALETTE["t"]
STRAW_DARK = PALETTE["T"]
WOOD_COLOR = PALETTE["n"]
WOOD_DARK = PALETTE["N"]
TURF_COLOR = PALETTE["U"]
TURF_LIGHT = PALETTE["u"]
RUG_RED = PALETTE["R"]
RUG_PURPLE = PALETTE["P"]
RUG_LIGHT = PALETTE["t"]
COIN_COLOR = PALETTE["y"]
WEB_COLOR = PALETTE["g"]
WHITE = (255, 255, 255)
BLACK = (0, 0, 0)

# ══ Sprite-grid pakkans eru í sprites.py (kafli P03 í EXTRA_SPRITES) ══
GRIDS = {name: data for name, data in EXTRA_SPRITES.items() if name.startswith("d_")}
GRID_OUTLINE = {"d_urn", "d_jar", "d_crate", "d_sack", "d_staves", "d_torch", "d_crystal"}

# ══ Stimplar með hlutverkastöfum (litir reiknaðir eftir biome) ══
# Gólf: d dökkt, D dekkra, s sót, l ljóst, L ljósara, g glóð (dauf), G glóð,
#       f hrím, F hrím (bjart), y hálmur, Y hálmur (bjart), b bein, B bein (bjart),
#       w viður, m mold, c rúnarista
# Klettar: r brún, h ljós flötur, v flötur, o dökkur flötur, e rifa
STAMPS = {
    "frost_rose": [
        "...F...",
        ".f.f.f.",
        "..fFf..",
        "FfFFFfF",
        "..fFf..",
        ".f.f.f.",
        "...F...",
    ],
    "crystal_small": [
        ".F...",
        ".Ff.F",
        "fFf.f",
        "fff.f",
    ],
    "bone": [
        "B....B",
        ".bBBb.",
        "B....B",
    ],
    "skull": [
        ".BBB.",
        "BDBDB",
        ".BbB.",
        "..b..",
    ],
    "boneheap": [
        "...B.B....",
        "..bBBbB.B.",
        ".BbDBBbBb.",
        "BbBBbBDbBB",
        "bbDbbBbbDb",
        ".DDDDDDDD.",
    ],
    "stalagmite": [
        "....r....",
        "....rh...",
        "...rhv...",
        "...rhve..",
        "...rhvo..",
        "..rhhvoe.",
        "..rhvvoe.",
        "..rhvvooe",
        ".rhhvvooe",
        ".rhvvvooe",
        "rhhvvvooe",
        "rhvvvoooe",
        "eeeeeeeee",
    ],
    "rubble": [
        "....rr.......",
        "...rhhv......",
        "..rhhvvo..rr.",
        ".rrhvvooerhve",
        "rhhvhvoeerhoe",
        "rhvvvooeehvoe",
        ".eeeeeeeeeee.",
    ],
    "stump": [
        "....r.r....",
        "..rrhrhr.r.",
        ".rhhrhhhrh.",
        ".ehhhhhhhoe",
        ".rhvvvvvooe",
        ".rhvhvvvooe",
        ".rhvhvvooee",
        ".rhvhvvvooe",
        ".rhvvvvvooe",
        ".rhvhvvooee",
        ".rhvhvvvooe",
        "rrhvvvvvooe",
        "rhhvvvvoooe",
        "rhvvvvvoooe",
        ".eeeeeeeee.",
    ],
}

RUNE_GLYPH_STAMPS = (
    ["c..", "cc.", "c.c", "c..", "c.."],   # ᚠ
    ["c.c", "cc.", "c..", "cc.", "c.c"],
    ["ccc", "c.c", "c.c", "c.c", "c.c"],   # ᚢ
    [".c.", "c.c", ".c.", ".c.", ".c."],
    ["c..", "cc.", "c.c", "cc.", "c.."],   # ᚦ
    ["c.c", "c.c", "ccc", "c.c", "c.c"],
    [".c.", "ccc", ".c.", ".c.", ".c."],   # ᛏ
    ["c.c", ".c.", "c.c", ".c.", "c.c"],
)


def _rgb(c):
    col = pygame.Color(c)
    return (col.r, col.g, col.b)


def _mix(a, b, t):
    return tuple(int(round(a[i] + (b[i] - a[i]) * t)) for i in range(3))


def _shade(a, k):
    return tuple(max(0, min(255, int(round(v * k)))) for v in a)


def _check_grid(name, grid):
    w = len(grid[0])
    if any(len(row) != w for row in grid):
        raise ValueError(f"ójafnar raðir í {name}")


for _n, _d in GRIDS.items():
    _check_grid(_n, _d["grid"])
for _n, _g in STAMPS.items():
    _check_grid(_n, _g)


def bake_seed(seed, floor_no):
    """Seed slembiraðar bökunarinnar (eigin röð; óháð run.rng)."""
    return ((int(seed) * DETAIL_SEED_MUL + int(floor_no) * DETAIL_FLOOR_MUL)
            ^ DETAIL_SEED_SALT) & 0xFFFFFFFFFFFF


def palette_for(biome):
    """Litir bökunarinnar fyrir Biome-hlut: þrep úr litum biome og PALETTE."""
    F = _rgb(biome.floor)
    F2 = _rgb(biome.floor2)
    W = _rgb(biome.wall)
    E = _rgb(biome.edge)
    A = _rgb(biome.accent)
    frost = _rgb(FROST_COLOR)
    bone = _rgb(BONE_COLOR)
    glow = _rgb(CRACK_COLOR)
    straw = _rgb(STRAW_COLOR)
    wood = _rgb(WOOD_COLOR)
    mud = _rgb(WOOD_DARK)
    idx = biome.index
    pal = {
        "floor": F, "floor2": F2,
        "d": F2, "D": _shade(F2, 0.86), "s": _shade(F, 0.74),
        "l": _mix(F, W, LIGHT_BLOT_MIX), "L": _mix(F, W, 0.24),
        "path": _mix(F, W, PATH_MIX),
        "g": _mix(F, glow, 0.30), "G": _mix(F, glow, 0.62),
        "f": _mix(F, frost, 0.22), "F": _mix(F, frost, 0.48),
        "y": _mix(F, straw, 0.38), "Y": _mix(F, straw, 0.62),
        "b": _mix(F, bone, 0.40), "B": _mix(F, bone, 0.66),
        "w": _mix(F, wood, 0.55), "m": _mix(F, mud, 0.35),
        "c": _mix(_shade(F2, 0.80), A, 0.22),
        "accent": A,
        # veggir
        "top": _mix(E, W, 0.06), "top2": _mix(E, W, 0.20), "topd": _shade(E, 0.70),
        "rim": _mix(W, WHITE, 0.22), "fh": W, "fv": _mix(W, E, 0.36),
        "fo": _mix(W, E, 0.60), "seam": _shade(E, 0.84), "base": _shade(E, 0.62),
        "glow": glow, "glow_dim": _mix(_mix(W, E, 0.6), glow, 0.55),
        "frost": frost, "frost_dim": _mix(W, frost, 0.5),
        "turf": _rgb(TURF_COLOR), "turf_l": _rgb(TURF_LIGHT), "turf_d": _shade(_rgb(TURF_COLOR), 0.72),
        "wood": wood, "wood_d": mud, "root": _mix(mud, E, 0.35),
        "web": _mix(_rgb(WEB_COLOR), W, 0.35),
        "cold": _mix(F, _rgb(COLD_COLOR), COLD_MIX), "cold2": _mix(F, _rgb(COLD_COLOR), COLD_MIX * 2),
        "hole": _rgb(PALETTE["k"]),
        # P24a: hellugólf
        "hi": _mix(F, W, SLAB_HI_MIX), "lt": _mix(F, W, SLAB_TONE_MIX),
        "plank": _mix(F, wood, 0.62), "plank_hi": _mix(_mix(F, wood, 0.62), straw, 0.30),
        "plank_d": _mix(_shade(F, 0.70), mud, 0.45),
        # P24a: klettaáferð á toppum veggja
        "tex_lo": _shade(E, 0.80), "tex_base": _mix(E, W, 0.22),
        "tex_a": _mix(E, W, 0.36), "tex_b": _mix(E, W, 0.50), "tex_hi": _mix(E, W, 0.70),
        # P24a: uppgangur
        "stair_light": _mix(_rgb(COLD_COLOR), WHITE, 0.35),
        "web_hi": _mix(_rgb(WEB_COLOR), WHITE, 0.45),
    }
    if idx == 2:
        # ís: framhlið bjartari í toppinn, toppar veggja með hrími
        pal["top2"] = _mix(pal["top"], frost, 0.18)
    # klettar (stalagmít, grjót, súlubrot) í litum veggjarins
    pal["r"] = pal["rim"]
    pal["h"] = pal["fh"]
    pal["v"] = pal["fv"]
    pal["o"] = pal["fo"]
    pal["e"] = pal["seam"]
    return pal


_SPRITE_CACHE = {}


def _grid_surface(grid, colors, outline=None):
    """Surface (SRCALPHA) úr grid; `colors` er stafur -> rgb. `outline`: 1 px útlína."""
    h, w = len(grid), len(grid[0])
    pad = 1 if outline else 0
    surf = pygame.Surface((w + 2 * pad, h + 2 * pad), pygame.SRCALPHA)
    surf.fill((0, 0, 0, 0))
    solid = set()
    for y, row in enumerate(grid):
        for x, ch in enumerate(row):
            if ch == "." or ch not in colors:
                continue
            surf.set_at((x + pad, y + pad), colors[ch])
            solid.add((x, y))
    if outline:
        for (x, y) in list(solid):
            for nx, ny in ((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)):
                if (nx, ny) not in solid:
                    surf.set_at((nx + pad, ny + pad), outline)
    return surf


def grid_sprite(name, flip=False):
    """Grid úr GRIDS teiknað með PALETTE (útlína ef í GRID_OUTLINE); í cache."""
    key = ("grid", name, flip)
    img = _SPRITE_CACHE.get(key)
    if img is None:
        colors = {ch: _rgb(c) for ch, c in PALETTE.items()}
        outline = _rgb(OUTLINE) if name in GRID_OUTLINE else None
        img = _grid_surface(GRIDS[name]["grid"], colors, outline)
        if flip:
            img = pygame.transform.flip(img, True, False)
        _SPRITE_CACHE[key] = img
    return img


def stamp_sprite(name, pal, key, outline=False, flip=False):
    """Stimpill úr STAMPS (hlutverkastafir) í litum `pal`; `key` auðkennir paletuna."""
    ck = ("stamp", name, key, outline, flip)
    img = _SPRITE_CACHE.get(ck)
    if img is None:
        grid = STAMPS[name] if isinstance(name, str) else name
        img = _grid_surface(grid, pal, _rgb(OUTLINE) if outline else None)
        if flip:
            img = pygame.transform.flip(img, True, False)
        _SPRITE_CACHE[ck] = img
    return img


def _wobbles():
    tables = _SPRITE_CACHE.get("wobbles")
    if tables is None:
        rnd = random.Random(TOPTEX_SEED ^ 0x5A5A)
        tables = []
        for _ in range(TOP_VARIANTS):
            w = rnd.randint(0, 2)
            row = []
            for _ in range(TILE):
                w = max(0, min(2, w + rnd.choice((-1, 0, 0, 1))))
                row.append(w)
            tables.append(row)
        _SPRITE_CACHE["wobbles"] = tables
    return tables


def top_texture(pal, bi, pkey):
    """Samfelld klettaáferð toppa (TOPTEX_SIZE px, endurtekin án samskeyta), í cache.
    Eigin slembiröð (ekki bökunarinnar), svo cache breyti aldrei mynd hæðar."""
    ck = ("toptex", pkey)
    img = _SPRITE_CACHE.get(ck)
    if img is not None:
        return img
    S = TOPTEX_SIZE
    rnd = random.Random(TOPTEX_SEED + bi)
    img = pygame.Surface((S, S), depth=32)
    img.fill(pal["tex_lo"])

    def wfill(c, x, y, w, h):
        if w <= 0 or h <= 0:
            return
        for ox in (0, -S):
            for oy in (0, -S):
                fill_clipped(img, c, (x + ox, y + oy, w, h))

    bodies = (pal["tex_base"], pal["tex_a"], pal["tex_a"], pal["tex_b"])
    extra = []
    if bi == 2:
        extra = [(pal["frost_dim"], _mix(pal["frost_dim"], pal["frost"], 0.5))] * 2
    elif bi == 3:
        extra = [(pal["turf_d"], pal["turf"]), (pal["turf"], pal["turf_l"])]
    for _ in range(S * S // TOPTEX_DENSITY):
        x, y = rnd.randrange(S), rnd.randrange(S)
        if rnd.random() < TOPTEX_BOULDERS:
            w, h = rnd.randint(6, 9), rnd.randint(5, 7)
        else:
            w, h = rnd.randint(3, 6), rnd.randint(3, 5)
        if extra and rnd.random() < 0.22:
            body, hi = rnd.choice(extra)
        else:
            body = rnd.choice(bodies)
            hi = pal["tex_hi"] if body != pal["tex_base"] else pal["tex_b"]
        wfill(body, x + 1, y, w - 2, h)
        wfill(body, x, y + 1, w, h - 2)
        wfill(hi, x + 1, y, w - 2, 1)
        wfill(hi, x, y + 1, 1, h - 3)
        wfill(pal["tex_lo"], x + 1, y + h - 1, w - 2, 1)
        wfill(pal["tex_lo"], x + w - 1, y + 1, 1, h - 2)
    _SPRITE_CACHE[ck] = img
    return img


def top_pieces(pal, pkey, key, v):
    """(margföldun, brún) fyrir topp-tile: key = gólf í (N, V, A, NV, NA, SV, SA).
    Birta fellur með fjarlægð frá gólfi; brún gólfmegin: skör, ljós brún, ljós klettur."""
    ck = ("toppc", pkey, key, v)
    hit = _SPRITE_CACHE.get(ck)
    if hit is not None:
        return hit
    offs = ((0, -1), (-1, 0), (1, 0), (-1, -1), (1, -1), (-1, 1), (1, 1))
    rects = [(dx * TILE, dy * TILE) for (dx, dy), on in zip(offs, key) if on]
    mult = pygame.Surface((TILE, TILE), depth=32)
    if not rects:
        g = int(round(255 * TOP_FADE_MIN))
        mult.fill((g, g, g))
        hit = (mult, None)
        _SPRITE_CACHE[ck] = hit
        return hit
    band = pygame.Surface((TILE, TILE), pygame.SRCALPHA)
    band.fill((0, 0, 0, 0))
    wob = _wobbles()[v]
    cols = (pal["base"], pal["rim"], pal["fh"], pal["fv"])
    for py in range(TILE):
        for px in range(TILE):
            cx, cy = px + 0.5, py + 0.5
            best, t = 1e9, 0
            for rx, ry in rects:
                dx = max(rx - cx, 0.0, cx - (rx + TILE))
                dy = max(ry - cy, 0.0, cy - (ry + TILE))
                d = math.hypot(dx, dy)
                if d < best:
                    best, t = d, (py if dx > dy else px)
            f = max(TOP_FADE_MIN, 1.0 - TOP_FADE_K * best)
            g = int(round(255 * f))
            mult.set_at((px, py), (g, g, g))
            w = wob[t]
            if best < 1:
                band.set_at((px, py), cols[0])
            elif best < 2:
                band.set_at((px, py), cols[1])
            elif best < 3 + w:
                band.set_at((px, py), cols[2])
            elif best < 4 + w:
                band.set_at((px, py), cols[3])
    hit = (mult, band)
    _SPRITE_CACHE[ck] = hit
    return hit


def face_fade_strip():
    img = _SPRITE_CACHE.get("face_fade")
    if img is None:
        img = pygame.Surface((TILE, len(FACE_FADE)), depth=32)
        for i, f in enumerate(FACE_FADE):
            g = int(round(255 * f))
            img.fill((g, g, g), (0, i, TILE, 1))
        _SPRITE_CACHE["face_fade"] = img
    return img


def stair_tread_colors(pal):
    """Litir þrepanna í uppganginum, neðst → efst (lýsast upp á við)."""
    return [_mix(pal["fv"], pal["stair_light"], 0.22 + 0.62 * k / max(1, STAIR_STEPS - 1))
            for k in range(STAIR_STEPS)]


def stair_fan(ow):
    """Kaldur ljósgeisli frá uppganginum (ADD-lag): breikkar og dofnar í þrepum."""
    ck = ("stair_fan", ow)
    img = _SPRITE_CACHE.get(ck)
    if img is None:
        length = STAIR_FAN_TILES * TILE
        width = ow + 2 * (length // 3) + 2
        img = pygame.Surface((width, length), depth=32)
        img.fill(BLACK)
        cx = width // 2
        for r in range(length):
            band = 4 - (r * 4) // length                # 4 … 1
            k = band / 4.0
            hw = (ow - 4) // 2 + r // 3
            core = int(hw * 0.6)
            outer = tuple(int(c * k * 0.5) for c in STAIR_TINT)
            inner = tuple(int(c * k) for c in STAIR_TINT)
            img.fill(outer, (cx - hw, r, 2 * hw, 1))
            img.fill(inner, (cx - core, r, 2 * core, 1))
        _SPRITE_CACHE[ck] = img
    return img


# ══ Bökun ══════════════════════════════════════════
class _Baker:
    def __init__(self, run, surf):
        self.run = run
        self.surf = surf
        floor = run.floor
        self.floor = floor
        self.tiles = floor.tiles
        self.fw, self.fh = floor.w, floor.h
        self.size = (floor.w * TILE, floor.h * TILE)
        ctx = run.ctx
        self.biome = ctx.biome
        self.bi = int(ctx.biome_index)
        self.rng = random.Random(bake_seed(ctx.seed, self.bi))
        self.pal = palette_for(self.biome)
        self.pkey = (self.bi, self.biome.id)
        self.orig = floor.surface

        tiles = self.tiles
        self.room_of = {}
        for room in floor.rooms:
            for t in room.interior_tiles():
                self.room_of[t] = room
        self.door_tiles = sorted((tx, ty) for ty, row in enumerate(tiles)
                                 for tx, t in enumerate(row) if t == T_DOOR)
        r = WALL_VISIBLE_TILES
        drawable = set()
        floor_set = set()
        for ty, row in enumerate(tiles):
            for tx, t in enumerate(row):
                if t != T_WALL:
                    floor_set.add((tx, ty))
                    for dy in range(-r, r + 1):
                        for dx in range(-r, r + 1):
                            x, y = tx + dx, ty + dy
                            if 0 <= x < self.fw and 0 <= y < self.fh:
                                drawable.add((x, y))
        self.floor_set = floor_set
        self.floor_list = sorted(floor_set, key=lambda t: (t[1], t[0]))
        self._quant = {}
        self._samples = {}
        self.drawable = drawable
        self.walls = sorted((t for t in drawable if t not in floor_set),
                            key=lambda t: (t[1], t[0]))
        near_door = set()
        for dx0, dy0 in self.door_tiles:
            for dy in range(-DOOR_CLEARANCE, DOOR_CLEARANCE + 1):
                for dx in range(-DOOR_CLEARANCE, DOOR_CLEARANCE + 1):
                    near_door.add((dx0 + dx, dy0 + dy))
        self.near_door = near_door
        busy = set()
        for prop in run.props:
            pos = getattr(prop, "pos", None)
            if pos is None:
                continue
            tx, ty = int(pos[0] // TILE), int(pos[1] // TILE)
            for dy in (-1, 0, 1):
                for dx in (-1, 0, 1):
                    busy.add((tx + dx, ty + dy))
        for room in floor.rooms:
            cx, cy = room.center_tile()
            for dy in (-1, 0, 1):
                for dx in (-1, 0, 1):
                    busy.add((cx + dx, cy + dy))
        self.busy = busy
        self.stairs = None          # (tx, ty) vinstra tile uppgangsins (P24a)
        self.rim = None             # V12: (hrímbrúnarlag, gólfið á eftir skugga) eða None
        self.clear_zones = []       # (cx, cy, r) px: ekkert tilviljunarskraut
        for room in floor.rooms:
            rr = FEATURE_CLEAR_R.get(room.type)
            if rr:
                cx, cy = room.center_px()
                self.clear_zones.append((cx, cy, rr))

    # ── hjálparföll ──
    def isf(self, tx, ty):
        return (tx, ty) in self.floor_set

    def is_regular(self, tx, ty):
        return 0 <= tx < self.fw and 0 <= ty < self.fh and self.tiles[ty][tx] == T_FLOOR

    def is_face(self, tx, ty):
        return (tx, ty) in self.drawable and (tx, ty) not in self.floor_set \
            and self.isf(tx, ty + 1)

    def px(self, x, y, color):
        self.surf.fill(color, (x, y, 1, 1))

    def in_clear_zone(self, x, y):
        for cx, cy, r in self.clear_zones:
            if (x - cx) ** 2 + (y - cy) ** 2 < r * r:
                return True
        return False

    def tile_mask(self, pred):
        """Pixlamaski (Mask) yfir tiles þar sem pred(tx, ty, tile) er satt."""
        small = pygame.Surface((self.fw, self.fh), depth=32)
        small.fill(BLACK)
        for ty, row in enumerate(self.tiles):
            for tx, t in enumerate(row):
                if pred(tx, ty, t):
                    small.set_at((tx, ty), WHITE)
        big = pygame.transform.scale(small, self.size)
        return pygame.mask.from_threshold(big, (255, 255, 255, 255), (2, 2, 2, 255))

    def noise(self, cell):
        """Mjúkt gildasuð 0..255 í stærð hæðarinnar, í 2 px blokkum (pixel art)."""
        w, h = self.size
        sw, sh = w // cell + 2, h // cell + 2
        small = pygame.Surface((sw, sh), depth=32)
        rnd = self.rng.randrange
        for y in range(sh):
            for x in range(sw):
                v = rnd(256)
                small.set_at((x, y), (v, v, v))
        # Tvíliða stækkun gefur tígullaga bletti; stækkun, smækkun (meðaltal) og aftur
        # stækkun mýkir þá í ávalar klessur.
        b = NOISE_BLOCK
        mid = pygame.transform.smoothscale(small, (max(1, w // 4), max(1, h // 4)))
        blur = pygame.transform.smoothscale(mid, (max(1, sw * 2), max(1, sh * 2)))
        out = pygame.transform.smoothscale(blur, (w // b, h // b))
        return out if b == 1 else pygame.transform.scale(out, (w, h))

    def top_value(self, noise, frac):
        """Suðgildi v þannig að um `frac` af gólfinu hefur gildi >= v (úr sýni í
        miðju hvers gólf-tile; deterministic)."""
        key = (id(noise), frac)
        v = self._quant.get(key)
        if v is None:
            vals = self._samples.get(id(noise))
            if vals is None:
                get = noise.get_at
                vals = sorted(get((tx * TILE + 7, ty * TILE + 9))[0]
                              for (tx, ty) in self.floor_list)
                self._samples[id(noise)] = vals
            i = min(len(vals) - 1, max(0, int(round(len(vals) * (1.0 - frac)))))
            v = vals[i]
            self._quant[key] = v
        return v

    @staticmethod
    def mask_at_least(noise, v):
        t = max(1, 256 - int(v))
        return pygame.mask.from_threshold(noise, (255, 255, 255, 255), (t, t, t, 255))

    def checker(self):
        tile = pygame.Surface((TILE, TILE), depth=32)
        tile.fill(BLACK)
        for y in range(TILE):
            for x in range(TILE):
                if (x + y) % 2 == 0:
                    tile.set_at((x, y), WHITE)
        big = pygame.Surface(self.size, depth=32)
        for ty in range(self.fh):
            for tx in range(self.fw):
                big.blit(tile, (tx * TILE, ty * TILE))
        return pygame.mask.from_threshold(big, (255, 255, 255, 255), (2, 2, 2, 255))

    def paint(self, mask, color):
        mask.to_surface(self.surf, setcolor=color, unsetcolor=None)

    # ── aðalröð ──
    def bake(self):
        self.floor_base()
        self.paths()            # slóðir undir samskeytunum: slitnar hellur
        self.flush_layer()
        self.decals()
        self.wall_piles()
        self.room_features()
        rim = self.ice_rim_layer()      # V12: hrímbrún í eigið lag (eigið slembi)
        self.shadows()
        if rim is not None:
            self.shadows(target=rim)    # sami skuggi við veggi og á gólfinu
            # gólfið strax á eftir skugganum: það sem er teiknað síðar (veggir, hlutir,
            # sýningar Bossa) hylur brúnina (DetailAddon.on_floor)
            self.rim = (rim, self.surf.copy())
        self.wall_tiles()
        self.face_decor()
        self.corner_webs()
        self.wall_objects()
        self.start_stairs()
        self.boss_fragments()
        self.restore()

    # ── 1. gólf ──
    def floor_base(self):
        pal = self.pal
        self.regular = self.tile_mask(lambda tx, ty, t: t == T_FLOOR)
        self.check = self.checker()
        self.paint(self.regular, pal["floor"])
        # P24a: hellur með samskeytum í stað skýjaðra bletta (felulita)
        self.slabs(SLABS[self.bi])
        if self.bi == 2:
            self.ice_scratches()
        elif self.bi == 3:
            self.mud_clods()
            self.planks()
        n2 = self.noise(LIGHT_NOISE_CELL)
        self.patch_noise = n2
        rnd = self.rng.randrange
        dcol, lcol = pal["d"], pal["l"]
        fill = self.surf.fill
        for (tx, ty) in self.floor_list:
            if self.tiles[ty][tx] != T_FLOOR:
                continue
            x, y = tx * TILE, ty * TILE
            for _ in range(GRAIN_PER_TILE):
                v = rnd(TILE * TILE * 2)
                fill(dcol if v & 1 else lcol, (x + (v >> 1) % TILE, y + (v >> 1) // TILE, 1, 1))
        self.cluster = self.noise(CLUSTER_CELL)
        self.family = self.noise(CLUSTER_CELL * 2)

    # ── 1b. hellugólf (P24a) ──
    def new_layer(self):
        """Autt lag (svart = ekkert) sem flush_layer leggur aðeins á venjulegt gólf."""
        layer = pygame.Surface(self.size, depth=32)
        layer.fill(BLACK)
        self.layer = layer
        return layer

    def flush_layer(self):
        layer = self.layer
        reg = self.regular.to_surface(setcolor=WHITE, unsetcolor=BLACK)
        layer.blit(reg, (0, 0), special_flags=pygame.BLEND_RGB_MULT)
        layer.set_colorkey(BLACK)
        self.surf.blit(layer, (0, 0))
        self.layer = None

    def slabs(self, cfg):
        """Hellur í múrsteinsröð úr punktaneti með hnikum: samskeyti 1 px (dökk) með
        ljósri brún, stöku hella í öðrum tón. Teiknað á lag sem nær aðeins á gólf."""
        rng = self.rng
        rnd = rng.random
        pal = self.pal
        layer = self.new_layer()
        w, h = self.size
        cw, rh, jx, jy = cfg["cw"], cfg["rh"], cfg["jx"], cfg["jy"]
        cols, rows = w // cw + 3, h // rh + 3
        pts = [[((i - 1) * cw + int(rnd() * (2 * jx + 1)) - jx,
                 (j - 1) * rh + int(rnd() * (2 * jy + 1)) - jy) for i in range(cols)]
               for j in range(rows)]
        draw = self.drawable

        def near(p):
            return (p[0] // TILE, p[1] // TILE) in draw

        hdrop, vkeep, vextra, part = cfg["hdrop"], cfg["vkeep"], cfg["vextra"], cfg["part"]
        segs = []                       # (a, b, lárétt)
        for j in range(rows):
            row = pts[j]
            for i in range(cols - 1):
                if rnd() < hdrop:
                    continue
                a, b = row[i], row[i + 1]
                if near(a) or near(b):
                    segs.append((a, b, True))
        tones = cfg["tones"]
        poly = pygame.draw.polygon
        for j in range(rows - 1):
            joints = [i for i in range(cols)
                      if rnd() < (vkeep if (i + j) % 2 == 0 else vextra)]
            top, bot = pts[j], pts[j + 1]
            for i in joints:
                a, b = top[i], bot[i]
                if near(a) or near(b):
                    segs.append((a, b, False))
            toned = False               # tvær tónhellur hlið við hlið renna ekki saman
            for i0, i1 in zip(joints, joints[1:]):
                r = rnd()
                was = toned
                toned = False
                for key, p in tones:
                    if r < p:
                        if not was and (near(top[i0]) or near(bot[i1])):
                            poly(layer, pal[key], top[i0:i1 + 1] + bot[i0:i1 + 1][::-1])
                            toned = True
                        break
                    r -= p
        if part < 1.0:
            cut = []
            for a, b, horiz in segs:
                t0 = rnd() * (1.0 - part)
                t1 = t0 + part
                cut.append(((int(a[0] + (b[0] - a[0]) * t0), int(a[1] + (b[1] - a[1]) * t0)),
                            (int(a[0] + (b[0] - a[0]) * t1), int(a[1] + (b[1] - a[1]) * t1)),
                            horiz))
            segs = cut
        line = pygame.draw.line
        hi, joint = pal[cfg["hi"]], pal["D"]
        for a, b, horiz in segs:
            if horiz:
                line(layer, hi, (a[0], a[1] + 1), (b[0], b[1] + 1))
            else:
                line(layer, hi, (a[0] + 1, a[1]), (b[0] + 1, b[1]))
        for a, b, _ in segs:
            line(layer, joint, a, b)
        self.slab_pts = pts

    def ice_scratches(self):
        """Ís: fínar rispur í hópum og snjór í lægðum við samskeyti."""
        rng = self.rng
        pal = self.pal
        layer = self.layer
        line = pygame.draw.line
        dirs = ((5, 0), (5, 2), (4, 3), (5, -2), (4, -3), (3, 4))
        for (tx, ty) in self.floor_list:
            if self.tiles[ty][tx] != T_FLOOR or rng.random() >= ICE_SCRATCH_PER_TILE:
                continue
            x, y = tx * TILE + rng.randint(0, 15), ty * TILE + rng.randint(0, 15)
            dx, dy = rng.choice(dirs)
            k = rng.uniform(1.0, 1.8)
            col = pal["f"] if rng.random() < 0.6 else pal["l"]
            for n in range(rng.randint(1, 3)):
                ox, oy = (n * 2, 0) if abs(dy) > abs(dx) else (0, n * 2)
                line(layer, col, (x + ox, y + oy), (x + ox + int(dx * k), y + oy + int(dy * k)))
        draw = self.floor_set
        for row in self.slab_pts:
            for (px_, py_) in row:
                if (px_ // TILE, py_ // TILE) not in draw or rng.random() >= ICE_SNOW_CHANCE:
                    continue
                w = rng.randint(3, 6)
                layer.fill(pal["F"], (px_ - w // 2 + 1, py_ + 1, max(1, w - 2), 1))
                layer.fill(pal["f"], (px_ - w // 2, py_ + 2, w, 1))
                layer.fill(pal["f"], (px_ - w // 2 + 1, py_ + 3, max(1, w - 3), 1))

    def mud_clods(self):
        """Troðin mold: smáir kögglar (ljós toppur, dökkur skuggi) og för."""
        rng = self.rng
        pal = self.pal
        fill = self.layer.fill
        for (tx, ty) in self.floor_list:
            if self.tiles[ty][tx] != T_FLOOR:
                continue
            x, y = tx * TILE, ty * TILE
            for _ in range(MUD_CLODS_PER_TILE):
                px_, py_ = x + rng.randint(0, 14), y + rng.randint(0, 14)
                w = rng.choice((1, 2, 2, 3))
                fill(pal["hi"] if rng.random() < 0.5 else pal["l"], (px_, py_, w, 1))
                fill(pal["D"], (px_, py_ + 1, w, 1))

    def planks(self):
        """Fjalir lagðar á moldina hér og þar (2–4 borð, endar óreglulegir, naglar)."""
        rng = self.rng
        pal = self.pal
        fill = self.layer.fill
        for room in self.floor.rooms:
            if room.type == "boss":
                continue
            for _ in range(rng.randint(*MUD_PLANKS)):
                n = rng.randint(2, 4)
                length = rng.randint(18, 32)
                vertical = rng.random() < 0.35
                bw, bh = (n * 4, length) if vertical else (length, n * 4)
                x = room.x * TILE + rng.randint(2, max(3, room.w * TILE - bw - 2))
                y = room.y * TILE + rng.randint(2, max(3, room.h * TILE - bh - 2))
                tiles = {(xx // TILE, yy // TILE) for xx in (x, x + bw - 1, x + bw // 2)
                         for yy in (y, y + bh - 1, y + bh // 2)}
                if any(not self.is_regular(*t) or t in self.busy or t in self.near_door
                       for t in tiles) or self.in_clear_zone(x + bw // 2, y + bh // 2):
                    continue
                for k in range(n):
                    a = rng.randint(-2, 2)
                    ln = length - rng.randint(0, 4)
                    if vertical:
                        bx, by = x + k * 4, y + a + 2
                        fill(pal["plank"], (bx, by, 3, ln))
                        fill(pal["plank_hi"], (bx, by, 1, ln))
                        fill(pal["plank_d"], (bx + 3, by, 1, ln))
                        fill(pal["plank_d"], (bx + 1, by + 2, 1, 1))
                        fill(pal["plank_d"], (bx + 1, by + ln - 3, 1, 1))
                    else:
                        bx, by = x + a + 2, y + k * 4
                        fill(pal["plank"], (bx, by, ln, 3))
                        fill(pal["plank_hi"], (bx, by, ln, 1))
                        fill(pal["plank_d"], (bx, by + 3, ln, 1))
                        fill(pal["plank_d"], (bx + 2, by + 1, 1, 1))
                        fill(pal["plank_d"], (bx + ln - 3, by + 1, 1, 1))

    def paths(self):
        pal = self.pal
        w, h = self.size
        core = pygame.Surface(self.size, depth=32)
        edge = pygame.Surface(self.size, depth=32)
        core.fill(BLACK)
        edge.fill(BLACK)
        for room in self.floor.rooms:
            if room.type == "boss":
                continue
            cx, cy = room.center_px()
            cx, cy = int(cx), int(cy)
            for door in room.doors:
                (ax, ay), (bx, by) = door
                dx = (ax + bx + 1) * TILE // 2
                dy = (ay + by + 1) * TILE // 2
                if ay < room.y or ay >= room.y + room.h:      # norður/suður: lóðrétt fyrst
                    pts = [(dx, dy), (dx, cy), (cx, cy)]
                else:
                    pts = [(dx, dy), (cx, dy), (cx, cy)]
                pts = self.wobble(pts)
                for surf, width in ((edge, PATH_EDGE_W), (core, PATH_CORE_W)):
                    pygame.draw.lines(surf, WHITE, False, pts, width)
                    for p in pts:
                        pygame.draw.circle(surf, WHITE, p, width // 2)
        core_m = pygame.mask.from_threshold(core, (255, 255, 255, 255), (2, 2, 2, 255))
        edge_m = pygame.mask.from_threshold(edge, (255, 255, 255, 255), (2, 2, 2, 255))
        # Gangar: gangurinn sjálfur minnkaður (erosion) svo mjó slóð verði eftir.
        corr = self.tile_mask(lambda tx, ty, t: t != T_WALL and (tx, ty) not in self.room_of)
        k = CORRIDOR_ERODE_PX
        inv = corr.copy()
        inv.invert()
        kern = pygame.mask.Mask((2 * k + 1, 2 * k + 1), fill=True)
        grown = inv.convolve(kern, None, (-k, -k))
        grown.invert()
        corr_core = pygame.mask.Mask(self.size)
        corr_core.draw(grown, (0, 0))
        core_m.draw(corr_core, (0, 0))
        edge_m.erase(core_m, (0, 0))
        edge_m = edge_m.overlap_mask(self.check, (0, 0))
        patch = self.mask_at_least(self.patch_noise, self.top_value(self.patch_noise, PATH_KEEP))
        core_m = core_m.overlap_mask(patch, (0, 0))
        core_m.draw(edge_m.overlap_mask(patch, (0, 0)), (0, 0))
        self.paint(core_m.overlap_mask(self.regular, (0, 0)), pal["path"])

    def wobble(self, pts, step=PATH_WOBBLE_STEP, amp=PATH_WOBBLE_PX):
        """Brotin lína með hliðarhnikum á `step` px fresti (slóðin er ekki reglustrikuð)."""
        rng = self.rng
        out = [pts[0]]
        for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
            length = max(abs(x1 - x0), abs(y1 - y0))
            n = max(1, length // step)
            horiz = abs(x1 - x0) >= abs(y1 - y0)
            for i in range(1, n + 1):
                t = i / n
                x = int(round(x0 + (x1 - x0) * t))
                y = int(round(y0 + (y1 - y0) * t))
                if i < n:
                    j = rng.randint(-amp, amp)
                    x, y = (x, y + j) if horiz else (x + j, y)
                out.append((x, y))
        return out

    # ── 2. gólfskraut ──
    def decals(self):
        rng = self.rng
        hi_q, hi_p = CLUSTER_HIGH
        mid_q, mid_p = CLUSTER_MID
        hi_v = self.top_value(self.cluster, hi_q)
        mid_v = self.top_value(self.cluster, mid_q)
        fam_v = self.top_value(self.family, 0.5)
        for ty in range(self.fh):
            row = self.tiles[ty]
            for tx in range(self.fw):
                if row[tx] != T_FLOOR:
                    continue
                cxp, cyp = tx * TILE + 8, ty * TILE + 8
                n = self.cluster.get_at((cxp, cyp))[0]
                p = hi_p if n >= hi_v else mid_p if n >= mid_v else CLUSTER_LOW
                room = self.room_of.get((tx, ty))
                if room is None:
                    p *= CORRIDOR_DECAL_MULT
                if rng.random() >= p:
                    continue
                if self.in_clear_zone(cxp, cyp):
                    continue
                fam = 0 if self.family.get_at((cxp, cyp))[0] < fam_v else 1
                self.decal(tx * TILE, ty * TILE, fam, room)

    def decal(self, x, y, fam, room):
        rng = self.rng
        bi = self.bi
        ox, oy = x + rng.randint(1, 8), y + rng.randint(1, 9)
        if bi == 1:
            if fam == 0:
                if rng.random() < 0.55:
                    self.slab_cracks(ox, oy)
                else:
                    self.pebbles(x, y, rng.randint(3, 6))
            else:
                if rng.random() < 0.5:
                    self.soot(ox + 3, oy + 3, rng.randint(3, 5))
                else:
                    self.ember_crack(ox, oy)
        elif bi == 2:
            if fam == 0:
                if rng.random() < 0.6:
                    self.dither_blot(ox + 3, oy + 3, rng.randint(3, 6), "f")
                else:
                    self.stamp("frost_rose", ox, oy)
            else:
                if rng.random() < 0.55:
                    self.stamp("crystal_small", ox, oy, flip=rng.random() < 0.5)
                else:
                    self.pebbles(x, y, rng.randint(2, 5), light="F")
        else:
            if fam == 0:
                if rng.random() < 0.65:
                    self.straw(ox + 2, oy + 2, rng.randint(3, 6))
                else:
                    self.chips(x, y, rng.randint(2, 4))
            else:
                roll = rng.random()
                if roll < 0.45:
                    self.blot(ox + 2, oy + 2, rng.randint(3, 5), "m", "d")
                elif roll < 0.75:
                    self.soot(ox + 3, oy + 3, rng.randint(3, 4))
                elif roll < 0.92:
                    self.stamp("bone", ox, oy + 2, flip=rng.random() < 0.5)
                else:
                    self.stamp("skull", ox, oy)

    def stamp(self, name, x, y, flip=False, outline=False):
        img = stamp_sprite(name, self.pal, self.pkey, outline=outline, flip=flip)
        self.surf.blit(img, (x, y))
        return img

    def carved_crack(self, x, y, length):
        """Ristuð sprunga: dökk lína með ljósum pixli fyrir neðan."""
        rng = self.rng
        pal = self.pal
        pts = []
        cx, cy = x, y
        for _ in range(length):
            pts.append((cx, cy))
            cx += 1
            r = rng.random()
            if r < 0.3:
                cy += 1
            elif r < 0.55:
                cy -= 1
        for px_, py_ in pts:
            self.px(px_, py_ + 1, pal["l"])
        for px_, py_ in pts:
            self.px(px_, py_, pal["D"])
        if length > 7 and rng.random() < 0.6:        # grein
            bx, by = pts[length // 2]
            for i in range(1, rng.randint(3, 5)):
                self.px(bx + (i if rng.random() < 0.5 else 0), by + i, pal["D"])

    def slab_cracks(self, x, y):
        """Sprungin hella: tvær til þrjár ristur út frá sama punkti."""
        rng = self.rng
        pal = self.pal
        dirs = rng.sample(((1, 0), (-1, 0), (0, 1), (1, 1), (-1, 1)), rng.randint(2, 3))
        for ddx, ddy in dirs:
            cx, cy = x, y
            for _ in range(rng.randint(5, 10)):
                self.px(cx, cy + 1, pal["l"])
                self.px(cx, cy, pal["D"])
                if ddx and ddy:
                    cx += ddx if rng.random() < 0.7 else 0
                    cy += ddy if rng.random() < 0.7 else 0
                elif ddx:
                    cx += ddx
                    cy += rng.choice((0, 0, 0, 1, -1))
                else:
                    cy += ddy
                    cx += rng.choice((0, 0, 0, 1, -1))
    def ember_crack(self, x, y):
        rng = self.rng
        pal = self.pal
        length = rng.randint(5, 9)
        cy = y
        for i in range(length):
            self.px(x + i, cy, pal["D"])
            if rng.random() < 0.35:
                cy += rng.choice((-1, 1))
        gx = x + rng.randint(1, length - 2)
        self.px(gx, cy if gx >= x + length - 1 else y, pal["g"])
        mid = x + length // 2
        self.px(mid, y, pal["g"])
        if rng.random() < 0.5:
            self.px(mid + 1, y, pal["G"])

    def pebbles(self, x, y, n, light="L"):
        rng = self.rng
        pal = self.pal
        for _ in range(n):
            px_, py_ = x + rng.randint(1, 13), y + rng.randint(1, 13)
            w = rng.choice((1, 1, 2))
            self.surf.fill(pal["D"], (px_, py_ + 1, w, 1))
            self.surf.fill(pal[light], (px_, py_, w, 1))

    def blot(self, x, y, r, inner, outer):
        rng = self.rng
        pal = self.pal
        for _ in range(3):
            ox, oy = rng.randint(-r, r), rng.randint(-1, 1)
            pygame.draw.circle(self.surf, pal[outer], (x + ox, y + oy), r)
        pygame.draw.circle(self.surf, pal[inner], (x, y), max(1, r - 1))

    def soot(self, x, y, r):
        """Sótblettur: dithered jaðar og þéttari miðja (ekki kringlótt hola)."""
        self.dither_blot(x, y, r, "d")
        self.dither_blot(x + 1, y, max(1, r - 2), "s")
        self.dither_blot(x, y + 1, max(1, r - 2), "s")

    def dither_blot(self, x, y, r, key):
        color = self.pal[key]
        for dy in range(-r, r + 1):
            for dx in range(-r - 2, r + 3):
                if (x + dx + y + dy) % 2:
                    continue
                if (dx * dx) / ((r + 2) ** 2) + (dy * dy) / (r * r) <= 1.0:
                    self.px(x + dx, y + dy, color)

    def straw(self, x, y, n):
        rng = self.rng
        pal = self.pal
        for _ in range(n):
            sx, sy = x + rng.randint(-4, 4), y + rng.randint(-3, 3)
            length = rng.randint(2, 4)
            dx, dy = rng.choice(((1, 0), (1, 1), (1, -1)))
            col = pal["Y"] if rng.random() < 0.35 else pal["y"]
            for i in range(length):
                self.px(sx + dx * i, sy + dy * i, col)

    def chips(self, x, y, n):
        rng = self.rng
        pal = self.pal
        for _ in range(n):
            px_, py_ = x + rng.randint(1, 13), y + rng.randint(2, 13)
            self.surf.fill(pal["w"], (px_, py_, 2, 1))
            self.px(px_, py_ + 1, pal["D"])

    def wall_piles(self):
        """Hrúgur upp við veggi: skriða (1), snjóskaflar (2), hálmur og bein (3)."""
        rng = self.rng
        chance = WALL_PILE_CHANCE[self.bi]
        for ty in range(self.fh):
            for tx in range(self.fw):
                if not self.is_regular(tx, ty):
                    continue
                north = not self.isf(tx, ty - 1)
                west = not self.isf(tx - 1, ty)
                east = not self.isf(tx + 1, ty)
                if not (north or west or east):
                    continue
                if rng.random() >= chance:
                    continue
                x, y = tx * TILE, ty * TILE
                if self.in_clear_zone(x + 8, y + 8):
                    continue
                if self.bi == 2:
                    self.snowdrift(x, y, north, west, east)
                elif self.bi == 1:
                    self.pebbles(x, y if north else y + 2, rng.randint(4, 7))
                else:
                    if north and (tx, ty) not in self.near_door and rng.random() < 0.25 \
                            and (tx, ty) not in self.busy:
                        self.stamp("boneheap", x + rng.randint(0, 5), y)
                    else:
                        self.straw(x + 8, y + (3 if north else 8), rng.randint(3, 5))

    def snowdrift(self, x, y, north, west, east):
        """Snjóskafl: óreglulegt belti af hrími upp við vegginn."""
        rng = self.rng
        pal = self.pal
        if north:
            depth = rng.randint(2, 4)
            for i in range(TILE):
                depth = max(1, min(6, depth + rng.choice((-1, 0, 0, 1))))
                self.surf.fill(pal["f"], (x + i, y, 1, depth))
                self.px(x + i, y + depth, pal["F"] if i % 3 else pal["f"])
        side = [(west, 0, 1), (east, TILE - 1, -1)]
        for on, x0, step in side:
            if not on:
                continue
            depth = rng.randint(1, 3)
            for j in range(TILE):
                depth = max(1, min(4, depth + rng.choice((-1, 0, 0, 1))))
                for k in range(depth):
                    self.px(x + x0 + step * k, y + j, pal["f"])

    # ── 2b. hrímbrún meðfram svelli (V12) ──
    def is_ice(self, tx, ty):
        return 0 <= tx < self.fw and 0 <= ty < self.fh and self.tiles[ty][tx] == T_ICE

    def ice_rim_layer(self):
        """Lag í stærð hæðarinnar (svart = gegnsætt) með hrímbrún á hverju gólf-tile
        (T_FLOOR) sem liggur að svelli: 2–4 px inn á gólfið meðfram sameiginlegu
        brúninni, dýptin breytist um ±1 px á 2–4 px fresti (slembiganga eftir allri
        brúninni, líka yfir mörk tiles). 1 px næst svellinu í ICE_RIM_EDGE, annars
        ICE_RIM_COLOR. Útihorn flekanna fá 2 × 2 hrímblett á ská. Ekkert er teiknað á
        gólfmyndina sjálfa. Eigið random.Random, aldrei self.rng: önnur bökun helst
        eins. None ef hæðin hefur ekkert svell."""
        tiles = self.tiles
        if not any(T_ICE in row for row in tiles):
            return None
        rng = random.Random(bake_seed(self.run.ctx.seed, self.bi) ^ ICE_RIM_SALT)
        edge_c, body_c = _rgb(ICE_RIM_EDGE), _rgb(ICE_RIM_COLOR)
        fw, fh = self.fw, self.fh
        layer = pygame.Surface(self.size)
        layer.fill(ICE_RIM_KEY)
        fill = layer.fill
        # (dx, dy): átt frá gólf-tile að svellinu
        for dx, dy in ((0, -1), (0, 1), (-1, 0), (1, 0)):
            horizontal = dy != 0
            lines = range(fh) if horizontal else range(fw)
            span = fw if horizontal else fh
            for a in lines:
                b = 0
                while b < span:
                    tx, ty = (b, a) if horizontal else (a, b)
                    if not (tiles[ty][tx] == T_FLOOR and self.is_ice(tx + dx, ty + dy)):
                        b += 1
                        continue
                    start = b
                    while b < span:
                        tx, ty = (b, a) if horizontal else (a, b)
                        if not (tiles[ty][tx] == T_FLOOR and self.is_ice(tx + dx, ty + dy)):
                            break
                        b += 1
                    depths = self.rim_depths(rng, (b - start) * TILE)
                    for i, d in enumerate(depths):
                        p = start * TILE + i
                        if horizontal:
                            if dy < 0:          # svellið fyrir ofan: brúnin efst í tile-inu
                                y0 = a * TILE
                                fill(edge_c, (p, y0, 1, 1))
                                fill(body_c, (p, y0 + 1, 1, d - 1))
                            else:               # svellið fyrir neðan: neðst í tile-inu
                                y1 = a * TILE + TILE - 1
                                fill(edge_c, (p, y1, 1, 1))
                                fill(body_c, (p, y1 - d + 1, 1, d - 1))
                        else:
                            if dx < 0:          # svellið til vinstri
                                x0 = a * TILE
                                fill(edge_c, (x0, p, 1, 1))
                                fill(body_c, (x0 + 1, p, d - 1, 1))
                            else:               # svellið til hægri
                                x1 = a * TILE + TILE - 1
                                fill(edge_c, (x1, p, 1, 1))
                                fill(body_c, (x1 - d + 1, p, d - 1, 1))
        # útihorn flekanna: 2 × 2 hrímblettur á gólf-tile á ská við hornið
        for ty in range(fh):
            for tx in range(fw):
                if tiles[ty][tx] != T_ICE:
                    continue
                for sx, sy in ((-1, -1), (1, -1), (-1, 1), (1, 1)):
                    nx, ny = tx + sx, ty + sy
                    if not (0 <= nx < fw and 0 <= ny < fh) or tiles[ny][nx] != T_FLOOR:
                        continue
                    if self.is_ice(nx, ty) or self.is_ice(tx, ny):
                        continue
                    x0 = nx * TILE + (0 if sx > 0 else TILE - 2)
                    y0 = ny * TILE + (0 if sy > 0 else TILE - 2)
                    fill(body_c, (x0, y0, 2, 2))
                    fill(edge_c, (x0 + (0 if sx > 0 else 1), y0 + (0 if sy > 0 else 1), 1, 1))
        return layer

    @staticmethod
    def rim_depths(rng, length):
        """Dýpt hrímbrúnar (px) fyrir hvern pixil brúnar af lengd `length`: byrjar í
        2–4 og breytist um ±1 (innan 2–4) á 2–4 px fresti."""
        lo, hi = ICE_RIM_DEPTH
        d = rng.randint(lo, hi)
        left = rng.randint(*ICE_RIM_RUN)
        out = []
        for _ in range(length):
            out.append(d)
            left -= 1
            if left <= 0:
                if d <= lo:
                    d += 1
                elif d >= hi:
                    d -= 1
                else:
                    d += rng.choice((-1, 1))
                left = rng.randint(*ICE_RIM_RUN)
        return out

    # ── 3. sérkenni herbergja ──
    def room_features(self):
        for room in self.floor.rooms:
            kind = room.type
            if kind == "rune":
                self.rune_ring(room)
            elif kind == "chest":
                self.chest_room(room)
            elif kind == "merchant":
                self.merchant_room(room)
            elif kind == "elite":
                self.elite_room(room)
            elif kind == "boss":
                self.boss_emblem(room)

    def groove_circle(self, c, r, color, light):
        cx, cy = c
        pygame.draw.circle(self.surf, light, (cx, cy + 1), r, 1)
        pygame.draw.circle(self.surf, color, (cx, cy), r, 1)

    def rune_ring(self, room):
        pal = self.pal
        cx, cy = room.center_px()
        c = (int(cx), int(cy) + 2)
        r_in, r_out = RUNE_RING_R
        pygame.draw.circle(self.surf, pal["floor"], c, r_out + 3)     # sópað gólf
        self.groove_circle(c, r_out, pal["c"], pal["l"])
        self.groove_circle(c, r_in, pal["c"], pal["l"])
        glyph_col = _mix(pal["c"], pal["accent"], 0.25)
        colors = {"c": glyph_col}
        start = self.rng.randrange(len(RUNE_GLYPH_STAMPS))
        for i in range(RUNE_GLYPHS):
            a = 2 * math.pi * i / RUNE_GLYPHS - math.pi / 2
            gx = c[0] + int(round(math.cos(a) * RUNE_GLYPH_R)) - 1
            gy = c[1] + int(round(math.sin(a) * RUNE_GLYPH_R)) - 2
            g = RUNE_GLYPH_STAMPS[(start + i) % len(RUNE_GLYPH_STAMPS)]
            img = _SPRITE_CACHE.get(("glyph", start + i, self.pkey))
            if img is None:
                img = _grid_surface(g, colors)
                _SPRITE_CACHE[("glyph", start + i, self.pkey)] = img
            self.surf.blit(img, (gx, gy))
        # fjórir ristir geislar frá innri hring að steininum
        for i in range(4):
            a = math.pi / 4 + i * math.pi / 2
            for d in range(10, r_in - 1, 2):
                self.px(c[0] + int(round(math.cos(a) * d)), c[1] + int(round(math.sin(a) * d)),
                        pal["c"])

    def rug(self, cx, cy, size, base, border, pattern, worn=True):
        rng = self.rng
        w, h = size
        x0, y0 = cx - w // 2, cy - h // 2
        s = self.surf
        s.fill(border, (x0, y0, w, h))
        s.fill(base, (x0 + 2, y0 + 2, w - 4, h - 4))
        s.fill(_shade(border, 0.8), (x0, y0 + h - 1, w, 1))
        # mynstur: tíglar í röðum
        for row_y in range(y0 + 5, y0 + h - 5, 6):
            for col_x in range(x0 + 6, x0 + w - 6, 8):
                for d in range(3):
                    self.px(col_x + d, row_y + d, pattern)
                    self.px(col_x + d, row_y - d, pattern)
                    self.px(col_x + 6 - d, row_y + d, pattern)
                    self.px(col_x + 6 - d, row_y - d, pattern)
        # kögur á styttri endum
        for yy in range(y0 + 1, y0 + h - 1, 2):
            self.px(x0 - 1, yy, border)
            self.px(x0 + w, yy, border)
        if worn:            # slitið horn og göt
            fl = self.pal["floor"]
            corner = rng.choice(((x0, y0), (x0 + w - 6, y0), (x0, y0 + h - 5), (x0 + w - 6, y0 + h - 5)))
            for dy in range(5):
                for dx in range(6):
                    if (dx + dy) % 2 == 0 and rng.random() < 0.7:
                        self.px(corner[0] + dx, corner[1] + dy, fl)
            for _ in range(4):
                self.px(x0 + rng.randint(3, w - 4), y0 + rng.randint(3, h - 4), _shade(base, 0.8))

    def chest_room(self, room):
        pal = self.pal
        rng = self.rng
        cx, cy = room.center_px()
        cx, cy = int(cx), int(cy)
        F = pal["floor"]
        self.rug(cx, cy + 4, CHEST_RUG, _mix(F, _rgb(RUG_RED), 0.45),
                 _mix(F, _rgb(STRAW_DARK), 0.5), _mix(F, _rgb(RUG_LIGHT), 0.42))
        for _ in range(16):         # hálmur kringum kistuna
            a = rng.random() * 2 * math.pi
            d = rng.randint(22, 36)
            self.straw(cx + int(math.cos(a) * d), cy + int(math.sin(a) * d * 0.8), 2)
        coin = _mix(F, _rgb(COIN_COLOR), 0.7)
        coin_d = _mix(F, _rgb(COIN_COLOR), 0.35)
        for _ in range(7):          # dreifð mynt
            a = rng.random() * 2 * math.pi
            d = rng.randint(14, 30)
            x, y = cx + int(math.cos(a) * d), cy + 6 + int(math.sin(a) * d * 0.7)
            self.surf.fill(coin, (x, y, 2, 1))
            self.surf.fill(coin_d, (x, y + 1, 2, 1))

    def merchant_room(self, room):
        pal = self.pal
        rng = self.rng
        cx, cy = room.center_px()
        cx, cy = int(cx), int(cy)
        F = pal["floor"]
        self.rug(cx, cy + 2, MERCHANT_RUG, _mix(F, _rgb(RUG_PURPLE), 0.55),
                 _mix(F, _rgb(RUG_RED), 0.5), _mix(F, _rgb(RUG_LIGHT), 0.45), worn=False)
        # varningur á ábreiðunni og við hana
        w, h = MERCHANT_RUG
        wares = (("d_urn", -w // 2 + 4, -h // 2 + 3), ("d_jar", -w // 2 + 13, -h // 2 + 6),
                 ("d_sack", w // 2 - 13, -h // 2 + 2), ("d_jar", w // 2 - 20, -h // 2 + 8),
                 ("d_urn", w // 2 - 6, h // 2 - 14), ("d_crate", -w // 2 + 2, h // 2 - 12))
        for name, ox, oy in wares:
            img = grid_sprite(name, flip=rng.random() < 0.5)
            self.surf.blit(img, (cx + ox, cy + 2 + oy))

    def elite_room(self, room):
        rng = self.rng
        pal = self.pal
        cx, cy = room.center_px()
        for _ in range(rng.randint(4, 6)):         # klóför
            x = int(cx + rng.randint(-room.w * 6, room.w * 6))
            y = int(cy + rng.randint(-room.h * 6, room.h * 6))
            if not self.is_regular(x // TILE, y // TILE):
                continue
            slope = rng.choice((-1, 1))
            length = rng.randint(8, 12)
            for k in range(3):
                for i in range(length):
                    px_ = x + k * 3 + (i * slope) // 2
                    py_ = y + i
                    self.px(px_, py_ + 1, pal["l"])
                    self.px(px_, py_, pal["s"])
        for _ in range(rng.randint(3, 5)):         # sótblettir og bein
            x = int(cx + rng.randint(-room.w * 6, room.w * 6))
            y = int(cy + rng.randint(-room.h * 6, room.h * 6))
            self.soot(x, y, rng.randint(4, 6))
            self.stamp("bone", x + rng.randint(-8, 4), y + rng.randint(-6, 4),
                       flip=rng.random() < 0.5)
        for _ in range(2):
            x = int(cx + rng.randint(-room.w * 5, room.w * 5))
            y = int(cy + rng.randint(-room.h * 5, room.h * 5))
            self.stamp("skull", x, y)

    def boss_emblem(self, room):
        pal = self.pal
        cx, cy = room.center_px()
        c = (int(cx), int(cy))
        r_in, r_ray, r_out = BOSS_EMBLEM_R
        groove, light = pal["c"], pal["l"]
        self.groove_circle(c, r_out, groove, light)
        self.groove_circle(c, r_out - 5, groove, light)
        self.groove_circle(c, r_in, groove, light)
        # sólargeislar
        for i in range(BOSS_RAYS):
            a = 2 * math.pi * i / BOSS_RAYS
            long = i % 2 == 0
            end = r_ray if long else r_ray - 12
            for d in range(r_in + 3, end):
                x = c[0] + int(round(math.cos(a) * d))
                y = c[1] + int(round(math.sin(a) * d))
                self.px(x, y + 1, light)
                self.px(x, y, groove)
        # rúnir milli hringanna tveggja
        colors = {"c": _mix(groove, pal["accent"], 0.2)}
        for i in range(12):
            a = 2 * math.pi * (i + 0.5) / 12
            g = RUNE_GLYPH_STAMPS[i % len(RUNE_GLYPH_STAMPS)]
            img = _SPRITE_CACHE.get(("glyph_b", i, self.pkey))
            if img is None:
                img = _grid_surface(g, colors)
                _SPRITE_CACHE[("glyph_b", i, self.pkey)] = img
            r = r_out - 2.5
            self.surf.blit(img, (c[0] + int(round(math.cos(a) * r)) - 1,
                                 c[1] + int(round(math.sin(a) * r)) - 2))
        pygame.draw.circle(self.surf, pal["d"], c, r_in - 3)
        self.groove_circle(c, 6, groove, light)

    # ── 4. skuggar ──
    def shadows(self, target=None):
        """Mjúkur skuggi við veggi (BLEND_RGB_MULT) á gólfmyndina, eða á `target`
        (V12: hrímbrúnarlagið fær sama skugga; svart helst svart)."""
        strips = {}

        def strip(key, w, h, values, vertical):
            img = strips.get(key)
            if img is None:
                img = pygame.Surface((w, h), depth=32)
                for i, v in enumerate(values):
                    g = int(round(255 * v))
                    if vertical:
                        img.fill((g, g, g), (0, i, w, 1))
                    else:
                        img.fill((g, g, g), (i, 0, 1, h))
                strips[key] = img
            return img

        n = strip("n", TILE, len(SHADOW_NORTH), SHADOW_NORTH, True)
        tapers = {}

        def north_taper(left, right):
            """Norðurskuggi sem fjarar út að svelli við hlið (svellið er endurheimt
            óskyggt; skilin verða mjúk á nágrannanum, svell-pixlarnir ósnertir)."""
            key = (left, right)
            img = tapers.get(key)
            if img is None:
                img = n.copy()
                for i, k in enumerate(ICE_TAPER):
                    for on, col in ((left, i), (right, TILE - 1 - i)):
                        if not on:
                            continue
                        for j, v in enumerate(SHADOW_NORTH):
                            g = int(round(255 * (1.0 - (1.0 - v) * k)))
                            img.set_at((col, j), (g, g, g))
                tapers[key] = img
            return img

        def ice_shadowed(tx, ty):
            return 0 <= ty < self.fh and 0 <= tx < self.fw and self.tiles[ty][tx] == T_ICE                 and not self.isf(tx, ty - 1)

        so = strip("s", TILE, len(SHADOW_SOUTH), tuple(reversed(SHADOW_SOUTH)), True)
        w_ = strip("w", len(SHADOW_SIDE), TILE, SHADOW_SIDE, False)
        e_ = strip("e", len(SHADOW_SIDE), TILE, tuple(reversed(SHADOW_SIDE)), False)
        mult = pygame.BLEND_RGB_MULT
        blit = (self.surf if target is None else target).blit
        for (tx, ty) in sorted(self.floor_set, key=lambda t: (t[1], t[0])):
            x, y = tx * TILE, ty * TILE
            if not self.isf(tx, ty - 1):
                left, right = ice_shadowed(tx - 1, ty), ice_shadowed(tx + 1, ty)
                img = north_taper(left, right) if (left or right) else n
                blit(img, (x, y), special_flags=mult)
            if not self.isf(tx, ty + 1):
                blit(so, (x, y + TILE - len(SHADOW_SOUTH)), special_flags=mult)
            if not self.isf(tx - 1, ty):
                blit(w_, (x, y), special_flags=mult)
            if not self.isf(tx + 1, ty):
                blit(e_, (x + TILE - len(SHADOW_SIDE), y), special_flags=mult)

    # ── 5. veggir ──
    def wall_tiles(self):
        self.faces = []
        self.toptex = top_texture(self.pal, self.bi, self.pkey)
        for (tx, ty) in self.walls:
            if self.isf(tx, ty + 1):
                self.face(tx, ty)
                self.faces.append((tx, ty))
            else:
                self.top(tx, ty)

    def top(self, tx, ty):
        """Toppur veggjar (P24a): samfelld klettaáferð, birta eftir fjarlægð frá gólfi,
        og gólfmegin dökk skör, ljós brún og ljós klettur (afbrigði með hnikum)."""
        isf = self.isf
        key = (isf(tx, ty - 1), isf(tx - 1, ty), isf(tx + 1, ty),
               isf(tx - 1, ty - 1), isf(tx + 1, ty - 1), isf(tx - 1, ty + 1), isf(tx + 1, ty + 1))
        v = self.rng.randrange(TOP_VARIANTS)
        mult, band = top_pieces(self.pal, self.pkey, key, v)
        x, y = tx * TILE, ty * TILE
        S = TOPTEX_SIZE
        s = self.surf
        s.blit(self.toptex, (x, y), (x % S, y % S, TILE, TILE))
        s.blit(mult, (x, y), special_flags=pygame.BLEND_RGB_MULT)
        if band is not None:
            s.blit(band, (x, y))

    def can_extend(self, tx, ty):
        """Framhlið nær upp á tile fyrir ofan ef það er toppur án gólfs við hlið."""
        up = (tx, ty - 1)
        if up not in self.drawable or up in self.floor_set:
            return False
        return not (self.isf(tx - 1, ty - 1) or self.isf(tx + 1, ty - 1) or self.isf(tx, ty - 2))

    def face(self, tx, ty):
        x, y = tx * TILE, ty * TILE
        tall = self.can_extend(tx, ty)
        h = TILE + (FACE_EXT if tall else 0)
        y0 = y + TILE - h
        if self.bi == 1:
            self.face_basalt(tx, ty, x, y0, h)
        elif self.bi == 2:
            self.face_ice(tx, ty, x, y0, h)
        else:
            self.face_stone(tx, ty, x, y0, h)
        pal = self.pal
        s = self.surf
        if tall:            # hærri brúnin dökknar upp á við (fjær ljósinu)
            s.blit(face_fade_strip(), (x, y0), special_flags=pygame.BLEND_RGB_MULT)
        if self.isf(tx - 1, ty):
            s.fill(pal["fh"], (x, y + 1, 1, TILE - 1))
        if self.isf(tx + 1, ty):
            s.fill(pal["seam"], (x + TILE - 1, y + 1, 1, TILE - 1))
        if self.isf(tx, ty - 1):
            s.fill(pal["rim"], (x, y, TILE, 1))

    def face_basalt(self, tx, ty, x, y, h):
        """Stuðlaberg: lóðréttir stuðlar 3–5 px með ljósa vinstri brún og misháa toppa."""
        rng = self.rng
        pal = self.pal
        s = self.surf
        s.fill(pal["top"], (x, y, TILE, 2))
        cx = 0
        while cx < TILE:
            w = rng.randint(4, 6)
            if TILE - cx - w < 3:
                w = TILE - cx
            cap = rng.randint(1, 2)
            s.fill(pal["top2"], (x + cx, y, w, cap))
            s.fill(pal["rim"], (x + cx, y + cap, w, 1))
            s.fill(pal["fv"], (x + cx, y + cap + 1, w, h - cap - 1))
            s.fill(pal["fh"], (x + cx, y + cap + 1, 1, h - cap - 1))
            s.fill(pal["seam"], (x + cx + w - 1, y + cap, 1, h - cap))
            for _ in range(1 if h <= TILE else 2):
                if rng.random() < 0.3:                  # þverbrot í stuðli
                    jy = rng.randint(cap + 4, h - 5)
                    s.fill(pal["seam"], (x + cx, y + jy, w - 1, 1))
                    s.fill(pal["fh"], (x + cx, y + jy + 1, w - 1, 1))
            if w >= 4 and rng.random() < 0.4:
                s.fill(pal["fo"], (x + cx + w - 2, y + cap + 2, 1, h - cap - 4))
            cx += w
        s.fill(pal["fo"], (x, y + h - 3, TILE, 1))
        s.fill(pal["base"], (x, y + h - 2, TILE, 2))

    def face_ice(self, tx, ty, x, y, h):
        """Ísblokkir í lögum, ljós efri og vinstri brún, hrím efst."""
        rng = self.rng
        pal = self.pal
        s = self.surf
        s.fill(pal["fv"], (x, y, TILE, h))
        courses = []
        cy = 2
        while cy < h - 1:
            courses.append((cy, min(5, h - cy)))
            cy += 5
        last = len(courses) - 1
        for i, (cy, ch) in enumerate(courses):
            bx = -rng.randint(0, 5)
            while bx < TILE:
                bw = rng.randint(5, 8)
                x0, x1 = max(0, bx), min(TILE, bx + bw)
                if x1 > x0:
                    body = pal["fo"] if i == last else pal["fv"]
                    s.fill(body, (x + x0, y + cy, x1 - x0, ch))
                    s.fill(pal["fh"], (x + x0, y + cy, x1 - x0, 1))
                    if bx >= 0:
                        s.fill(pal["fh"], (x + x0, y + cy, 1, ch))
                    s.fill(pal["seam"], (x + x0, y + cy + ch - 1, x1 - x0, 1))
                    if bx + bw <= TILE:
                        s.fill(pal["seam"], (x + x1 - 1, y + cy, 1, ch))
                    if rng.random() < 0.3 and x1 - x0 >= 4 and ch >= 4:
                        gx = x + x0 + 1 + rng.randint(0, max(0, x1 - x0 - 4))
                        self.px(gx + 1, y + cy + 1, pal["frost"])
                        self.px(gx + 2, y + cy + 2, pal["frost_dim"])
                bx += bw
        # hrím efst og dropar
        s.fill(pal["frost"], (x, y, TILE, 1))
        s.fill(pal["frost_dim"], (x, y + 1, TILE, 1))
        for i in range(TILE):
            if rng.random() < 0.3:
                s.fill(pal["frost_dim"], (x + i, y + 2, 1, rng.randint(1, 2)))
        s.fill(pal["base"], (x, y + h - 1, TILE, 1))

    def face_stone(self, tx, ty, x, y, h):
        """Hlaðið grjót með torfi efst og timburstoðum."""
        rng = self.rng
        pal = self.pal
        s = self.surf
        s.fill(pal["seam"], (x, y, TILE, h))
        courses = []
        cy = 3
        while cy < h - 1:
            courses.append((cy, min(4, h - cy)))
            cy += 4
        last = len(courses) - 1
        for i, (cy, ch) in enumerate(courses):
            bx = -rng.randint(0, 4)
            while bx < TILE:
                bw = rng.randint(4, 7)
                x0, x1 = max(0, bx + 1), min(TILE, bx + bw)
                if x1 > x0:
                    body = rng.choice((pal["fv"], pal["fv"], pal["fo"], pal["fh"]))
                    if i == last:
                        body = _mix(body, pal["seam"], 0.3)
                    s.fill(body, (x + x0, y + cy, x1 - x0, ch - 1))
                    s.fill(pal["fh"] if body != pal["fh"] else pal["rim"],
                           (x + x0, y + cy, x1 - x0, 1))
                    if bx + 1 >= 0:
                        self.px(x + x0, y + cy, pal["seam"])
                    if bx + bw <= TILE:
                        self.px(x + x1 - 1, y + cy + ch - 2, pal["seam"])
                bx += bw
        s.fill(pal["base"], (x, y + h - 1, TILE, 1))
        # torf efst
        s.fill(pal["turf_d"], (x, y, TILE, 3))
        s.fill(pal["turf"], (x, y, TILE, 2))
        for i in range(TILE):
            r = rng.random()
            if r < 0.4:
                self.px(x + i, y, pal["turf_l"])
            if r > 0.75:
                s.fill(pal["turf_d"], (x + i, y + 3, 1, rng.randint(1, 3)))
        # timburstoð
        if (tx * 7 + ty * 3 + self.bi) % POST_EVERY == 0 and not self.isf(tx - 1, ty) \
                and not self.isf(tx + 1, ty):
            px0 = x + 6
            s.fill(pal["wood_d"], (px0 - 1, y, 5, h))
            s.fill(pal["wood"], (px0, y, 3, h))
            s.fill(_mix(pal["wood"], WHITE, 0.15), (px0, y, 1, h))
            s.fill(pal["wood_d"], (px0 - 2, y + 1, 7, 2))
            s.fill(pal["wood"], (px0 - 2, y + 1, 7, 1))
            self.px(px0 + 1, y + h - 11, pal["wood_d"])
            self.px(px0 + 1, y + h - 5, pal["wood_d"])

    # ── 6. skraut á veggjum ──
    def face_decor(self):
        rng = self.rng
        table = FACE_DECOR[self.bi]
        last = None
        for (tx, ty) in self.faces:
            if last is not None and last[1] == ty and tx - last[0] < 2:
                continue
            if (tx, ty + 1) in self.near_door and self.tiles[ty + 1][tx] == T_DOOR:
                continue
            for kind, p in table:
                if rng.random() < p:
                    getattr(self, "fd_" + kind)(tx, ty, tx * TILE, ty * TILE)
                    last = (tx, ty)
                    break

    def fd_drip(self, tx, ty, x, y):
        """Dropasteinar sem hanga úr brúninni."""
        rng = self.rng
        pal = self.pal
        for _ in range(rng.randint(1, 3)):
            dx = rng.randint(1, 13)
            ln = rng.randint(3, 6)
            for i in range(ln):
                w = 2 if i < ln // 2 else 1
                self.surf.fill(pal["fo"], (x + dx, y + 2 + i, w, 1))
                self.px(x + dx, y + 2 + i, pal["fh"])

    def fd_seep(self, tx, ty, x, y):
        """Hraunseytl: glóandi rák niður framhliðina og dauf glóð á gólfinu."""
        rng = self.rng
        pal = self.pal
        dx = rng.randint(3, 12)
        cx = x + dx
        for yy in range(y + rng.randint(3, 7), y + TILE):
            self.px(cx, yy, pal["glow_dim"])
            if rng.random() < 0.25:
                cx += rng.choice((-1, 1))
        self.px(cx, y + TILE - 1, pal["glow"])
        self.px(cx, y + TILE, pal["G"])
        self.px(cx + 1, y + TILE, pal["g"])
        self.px(cx - 1, y + TILE + 1, pal["g"])

    def fd_crack(self, tx, ty, x, y):
        rng = self.rng
        pal = self.pal
        cx = x + rng.randint(3, 12)
        for yy in range(y + 3, y + rng.randint(9, 14)):
            self.px(cx + 1, yy, pal["fh"])
            self.px(cx, yy, pal["base"])
            if rng.random() < 0.4:
                cx += rng.choice((-1, 1))

    def fd_root(self, tx, ty, x, y):
        rng = self.rng
        pal = self.pal
        for _ in range(rng.randint(1, 2)):
            cx = x + rng.randint(2, 13)
            for yy in range(y + 1, y + rng.randint(8, 15)):
                self.px(cx, yy, pal["root"])
                if rng.random() < 0.35:
                    cx += rng.choice((-1, 1))
                    self.px(cx, yy, pal["root"])

    def fd_torch(self, tx, ty, x, y):
        img = grid_sprite("d_torch")
        self.surf.blit(img, (x + (TILE - img.get_width()) // 2, y + 3))

    def fd_icicle(self, tx, ty, x, y):
        """Grýlukerti sem hanga niður af framhliðinni yfir gólfið."""
        rng = self.rng
        pal = self.pal
        for _ in range(rng.randint(1, 3)):
            dx = rng.randint(1, 13)
            ln = rng.randint(3, 7)
            for i in range(ln):
                yy = y + TILE - 2 + i
                if i < ln - 2:
                    self.surf.fill(pal["frost_dim"], (x + dx, yy, 2, 1))
                    self.px(x + dx, yy, pal["frost"])
                else:
                    self.px(x + dx, yy, pal["frost_dim"])

    def fd_chain(self, tx, ty, x, y):
        img = grid_sprite("d_chain")
        self.surf.blit(img, (x + self.rng.randint(3, 11), y + 2))

    def corner_webs(self):
        """P24a: kóngulóarvefir í hornum þar sem norðurveggur mætir hliðarvegg: ljósir
        þræðir sem geisla út frá horninu og þverþræðir á milli (sjást á dökkri framhlið)."""
        rng = self.rng
        p = WEB_CHANCE[self.bi]
        for (tx, ty) in self.faces:
            fx, fy = tx, ty + 1          # gólf-tile undir framhlið
            if self.tiles[fy][fx] == T_DOOR:
                continue
            x, y = fx * TILE, fy * TILE
            if not self.isf(fx - 1, fy) and rng.random() < p:
                self.web(x, y - TILE + 1, 1)
            if not self.isf(fx + 1, fy) and rng.random() < p:
                self.web(x + TILE - 1, y - TILE + 1, -1)

    def web(self, cx, cy, sx):
        """Vefur með miðju í horni (cx, cy); sx = 1 út til hægri, −1 til vinstri."""
        rng = self.rng
        pal = self.pal
        thread = pal["web_hi"]
        cross = pal["web"]
        r = rng.randint(WEB_R[0], WEB_R[1])
        spokes = WEB_SPOKES
        for rr in WEB_RINGS:
            pts = [(cx + sx * int(round(math.cos(a) * r * rr)), cy + int(round(math.sin(a) * r * rr)))
                   for a in spokes]
            pygame.draw.lines(self.surf, cross, False, pts)
        for a in spokes:
            pygame.draw.line(self.surf, thread, (cx, cy),
                             (cx + sx * int(round(math.cos(a) * r)), cy + int(round(math.sin(a) * r))))

    def eligible_north(self, room):
        out = []
        ty = room.y
        for tx in range(room.x, room.x + room.w):
            if not self.is_regular(tx, ty) or self.isf(tx, ty - 1):
                continue
            if (tx, ty) in self.near_door or (tx, ty) in self.busy:
                continue
            if self.in_clear_zone(tx * TILE + 8, ty * TILE + 8):
                continue
            out.append(tx)
        return out

    def wall_objects(self):
        rng = self.rng
        table = WALL_OBJECTS[self.bi]
        names = [n for n, _ in table]
        weights = [w for _, w in table]
        for room in self.floor.rooms:
            if room.type not in WALL_OBJECT_ROOMS:
                continue
            cand = self.eligible_north(room)
            rng.shuffle(cand)
            placed = []
            want = rng.randint(1, WALL_OBJECT_MAX)
            for tx in cand:
                if len(placed) >= want:
                    break
                if any(abs(tx - q) < WALL_OBJECT_SPACING for q in placed):
                    continue
                name = rng.choices(names, weights)[0]
                self.wall_object(name, tx, room.y)
                placed.append(tx)

    def wall_object(self, name, tx, ty):
        rng = self.rng
        flip = rng.random() < 0.5
        if name in STAMPS:
            img = stamp_sprite(name, self.pal, self.pkey, outline=name != "boneheap", flip=flip)
        else:
            img = grid_sprite("d_" + name, flip=flip)
        w, h = img.get_size()
        x = tx * TILE + (TILE - w) // 2 + rng.randint(-2, 2)
        bottom = ty * TILE + rng.randint(7, 10)        # stendur á gólfinu, fast við vegginn
        self.cast_shadow(x, bottom, w)
        self.surf.blit(img, (x, bottom - h))

    def cast_shadow(self, x, bottom, w):
        """P24a: skuggi á gólfi undir hlut (hægra megin og niður, ljós að ofan til vinstri)."""
        pal = self.pal
        pygame.draw.ellipse(self.surf, pal["s"], (x + 1, bottom - 3, w + 2, 5))
        pygame.draw.ellipse(self.surf, _shade(pal["s"], 0.85), (x + 2, bottom - 2, w - 1, 3))

    def start_stairs(self):
        """Byrjunarherbergi (P24a): breiður uppgangur (2 tiles) í norðurvegg; þrep sem
        lýsast upp á við að köldu ljósi og kaldur ljósgeisli niður á gólfið."""
        room = self.floor.start_room
        if room is None:
            return
        pal = self.pal
        s = self.surf
        ty = room.y - 1
        cands = []
        for tx in range(room.x, room.x + room.w - 1):
            if all(self.is_face(tx + k, ty) and (tx + k, ty + 1) not in self.near_door
                   and (tx + k, ty + 1) not in self.busy for k in (0, 1)):
                cands.append(tx)
        if not cands:
            self.stairs = None
            return
        mid = room.x + room.w // 2 - 1
        tx = min(cands, key=lambda t: (abs(t - mid), t))
        self.stairs = (tx, ty)
        x, y = tx * TILE, ty * TILE
        ox, ow = x + STAIR_INSET, 2 * TILE - 2 * STAIR_INSET
        light, hole = pal["stair_light"], pal["hole"]
        # op: dimmt, ljós efst
        s.fill(hole, (ox, y + 2, ow, TILE - 2))
        s.fill(light, (ox + 2, y + 2, ow - 4, 2))
        s.fill(_mix(light, hole, 0.35), (ox + 1, y + 4, ow - 2, 1))
        # þrep: tröppur (ljós efri flötur) og uppstig, lýsast upp á við og mjókka
        for k, tread in enumerate(stair_tread_colors(pal)):
            tread_y = y + TILE - 3 - 3 * k
            inset = k
            riser = _mix(hole, tread, 0.45)
            s.fill(tread, (ox + inset, tread_y, ow - 2 * inset, 1))
            s.fill(riser, (ox + inset, tread_y + 1, ow - 2 * inset, 2))
            s.fill(_shade(riser, 0.7), (ox + ow - inset - 2, tread_y + 1, 2, 2))
        # karmar og bogi úr steinum
        s.fill(pal["rim"], (ox - 2, y + 2, 1, TILE - 2))
        s.fill(pal["fh"], (ox - 1, y + 2, 1, TILE - 2))
        s.fill(pal["fo"], (ox + ow, y + 2, 1, TILE - 2))
        s.fill(pal["seam"], (ox + ow + 1, y + 2, 1, TILE - 2))
        s.fill(pal["rim"], (ox - 2, y, ow + 4, 1))
        s.fill(pal["fh"], (ox - 2, y + 1, ow + 4, 1))
        for i in range(ox + 1, ox + ow, 5):
            self.px(i, y + 1, pal["seam"])
        # neðsta þrepið stendur út á gólfið
        fy = y + TILE
        s.fill(_mix(pal["rim"], light, 0.25), (ox - 1, fy, ow + 2, 1))
        s.fill(pal["fv"], (ox - 1, fy + 1, ow + 2, 2))
        s.fill(pal["seam"], (ox - 1, fy + 3, ow + 2, 1))
        # kaldur ljósgeisli niður á gólfið (ADD, í þrepum; samskeytin sjást í gegn)
        fan = stair_fan(ow)
        fx0 = ox + ow // 2 - fan.get_width() // 2
        fy0 = fy + 4
        fw, fh = fan.get_size()
        for gy in range(fy0 // TILE, (fy0 + fh - 1) // TILE + 1):
            for gx in range(fx0 // TILE, (fx0 + fw - 1) // TILE + 1):
                if not self.is_regular(gx, gy):
                    continue
                r = pygame.Rect(gx * TILE, gy * TILE, TILE, TILE).clip((fx0, fy0, fw, fh))
                if r.w and r.h:
                    s.blit(fan, r.topleft, (r.x - fx0, r.y - fy0, r.w, r.h),
                           special_flags=pygame.BLEND_RGB_ADD)

    def boss_fragments(self):
        """Boss-salur: súlubrot og grjót við veggi."""
        hall = self.floor.boss_room
        if hall is None:
            return
        rng = self.rng
        cands = self.eligible_north(hall)
        rng.shuffle(cands)
        placed = []
        for tx in cands:
            if len(placed) >= 4:
                break
            if any(abs(tx - q) < 4 for q in placed):
                continue
            self.wall_object("stump" if len(placed) % 2 == 0 else "rubble", tx, hall.y)
            placed.append(tx)
        for side_x in (hall.x, hall.x + hall.w - 1):
            for _ in range(2):
                ty = rng.randint(hall.y + 2, hall.y + hall.h - 3)
                if (side_x, ty) in self.near_door or (side_x, ty) in self.busy \
                        or not self.is_regular(side_x, ty):
                    continue
                img = stamp_sprite("rubble", self.pal, self.pkey, outline=True,
                                   flip=side_x != hall.x)
                x = side_x * TILE + (0 if side_x == hall.x else TILE - img.get_width())
                self.cast_shadow(x, ty * TILE + 4 + img.get_height(), img.get_width())
                self.surf.blit(img, (x, ty * TILE + 4))

    # ── 7. endurheimt ──
    def restore(self):
        s = self.surf
        orig = self.orig
        for ty, row in enumerate(self.tiles):
            for tx, t in enumerate(row):
                if t in RESTORED_TILES:
                    r = (tx * TILE, ty * TILE, TILE, TILE)
                    s.blit(orig, r[:2], r)
        draw = self.drawable
        for (tx, ty) in draw:
            for dy in (-1, 0, 1):
                for dx in (-1, 0, 1):
                    n = (tx + dx, ty + dy)
                    if n not in draw and 0 <= n[0] < self.fw and 0 <= n[1] < self.fh:
                        s.fill(BLACK, (n[0] * TILE, n[1] * TILE, TILE, TILE))


def changed_mask(a, b):
    """Mask pixla þar sem RGB myndanna a og b (sömu stærðar) er ólíkt."""
    d = a.copy()
    d.blit(b, (0, 0), special_flags=pygame.BLEND_RGB_SUB)
    e = b.copy()
    e.blit(a, (0, 0), special_flags=pygame.BLEND_RGB_SUB)
    d.blit(e, (0, 0), special_flags=pygame.BLEND_RGB_ADD)
    m = pygame.mask.from_threshold(d, BLACK, (1, 1, 1, 255))
    m.invert()
    return m


class DetailAddon(Addon):
    """Dýpt og skraut hæða (P03): bakað einu sinni per hæð; ekkert per ramma.

    V12: hrímbrúnin meðfram svelli er í eigin lagi, `ice_rim` (Surface í stærð hæðarinnar,
    colorkey svart, eða None), sem á við hæðina `rim_floor`; run.floor_image er óbreytt.
    Lagið er klárað í on_floor (á eftir bake_floor allra viðbóta): þar sem eitthvað var
    teiknað á gólfið á eftir skugganum (veggir, hlutir, salir Bossa) hverfur brúnin."""
    order = 20
    ice_rim = None
    rim_floor = None
    _rim_raw = None

    def bake_floor(self, surf):
        self.ice_rim = None
        self.rim_floor = None
        self._rim_raw = None
        run = self.run
        if run.test_room or run.floor is None or surf is None:
            return
        baker = _Baker(run, surf)
        baker.bake()
        self.stairs = baker.stairs
        if baker.rim is not None:
            self._rim_raw = (baker.rim[0], baker.rim[1], surf, run.floor)

    def on_floor(self):
        self.after_bake()

    def after_bake(self):
        """Hrímbrúnin kláruð á eftir bake_floor allra viðbóta: í on_floor, eða (V50, A3)
        þegar bökun gólfmyndar fer í næsta ramma á eftir on_floor (run._run_split)."""
        raw = self._rim_raw
        self._rim_raw = None
        if raw is None:
            return
        rim, ref, surf, floor = raw
        if floor is not self.run.floor:
            return
        if surf.get_size() == ref.get_size():
            changed_mask(ref, surf).to_surface(rim, setcolor=ICE_RIM_KEY, unsetcolor=None)
        rim.set_colorkey(ICE_RIM_KEY, pygame.RLEACCEL)
        self.ice_rim = rim
        self.rim_floor = floor


ADDON = DetailAddon
