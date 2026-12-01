"""P08 · Spor og ummerki (POLISH.md U4): varanleg ummerki á gólfi hæðarinnar.

Hvert ummerki er teiknað EINU SINNI beint á run.floor_image um leið og atburður
gerist (enginn kostnaður per ramma); floor.surface er ósnert. Ummerki eru hluti af
gólfinu: dekkri þrep (margföldun, BLEND_RGB_MULT) og daufir litir (alfa) ofan á
gólfið sem fyrir er, í pixlum, án sléttunar og án glóðar.

Klipping: ummerki fara aðeins á venjuleg gólf-tile (T_FLOOR). Á öllum öðrum tile-um
(veggir, dyr, glóandi sprungur, svell, bein) er ummerkið þurrkað út áður en það er
teiknað, svo pixlar þeirra haldast nákvæmlega eins.

Atburðir (EventBus) og eftirlit í update (aðeins lestur):
  enemy_killed        aska og sót / hrímblettur (draugar) / bein og tætlur (mannverur) /
                      rif og ull (Tilberi) / blautur blettur (Nykur); lýsispollur þar
                      sem þjófur með lýsi dó; sviðinn hringur undir Elite
  flare_used          stór, daufur sviðahringur með geislum
  projectile_exploded sótblettur með brotum (Glóðarsteinn)
  projectile_hit_wall lítil flís og rispa við vegginn
  barrel_opened       stafir, gjörð og lýsisblettur
  chest_opened        flísar og nokkrar daufar myntir
  player_hit          lítil dökk skella (enginn blóðpollur)
  boss_defeated       grjóthrúga (Nátttröllið) / stór sviðinn hringur
  dash_used           rák eftir Dash í Íshellum (dregin þegar Dash lýkur)
  árásir (update)     sprungur undan hrammi, grjótmulningur, klóför Jólakattarins,
                      hringsprungur eftir stapp Grýlu og bylgju Hurðaskellis
  áhlaup (update)     rákir eftir Nykur og Nátttröllið (frá upphafi til enda)
  spor (update)       fótspor Sunnu í Íshellum (ekki á svelli); dauf sótspor annars
                      fyrstu skrefin eftir sót eða ösku

Hámark: DECAL_MAX ummerki á hæð; þegar því er náð bætast smáummerki (spor, flísar,
skellur) ekki við en stór atburðaummerki koma áfram. Ný hæð byrjar hrein (on_floor).
Prufuherbergið fær engin ummerki. Slembi: eigin random.Random úr run.ctx.seed, hæð og
teljara (ALDREI run.rng).
"""

import math
import random

import pygame
from pygame.math import Vector2

from ..config import ENEMIES, PALETTE, TILE
from ..render.assets import BONE_COLOR, ICE_GLINT_COLOR
from ..world.floor import T_FLOOR, T_WALL
from . import Addon

# ══ Sjónrænir fastar ════════════════════════════════
DECAL_ORDER = 30                # á eftir detail (20), sem bakar gólfið
DECAL_MAX = 400                 # ummerki á hæð; eftir það aðeins stór atburðaummerki
DECAL_SEED_SALT = 0x0DECA108
DECAL_SEED_MUL = 1000003
DECAL_FLOOR_MUL = 7919
DECAL_COUNTER_MUL = 2654435761

# Ytri mörk hvers ummerkis frá miðju (px); prófin staðfesta að ekkert breytist utan þeirra.
BOUND = {
    "death": 18, "elite": 26, "flare": 40, "blast": 30, "chip": 6, "barrel": 14,
    "chest": 14, "hit": 5, "boss_end": 34, "slam_pad": 4, "rubble_pad": 6,
    "claw": 16, "stomp": 46, "wave": 24, "step": 5, "streak_pad": 4,
}

# Birtuskil: mest þetta frávik í meðalbirtu (0–255) breyttra pixla frá gólfinu undir.
MAX_LUM_DELTA = 32.0
HAFT_PX = 2                     # þynnt belti (px) kringum hættu- og dyra-tile

# Margföldunarþrep (1.0 = óbreytt): ummerki dekkja gólfið sem fyrir er.
K_FAINT = 0.92
K_LIGHT = 0.84
K_SOOT = 0.76
K_DARK = 0.66
K_DEEP = 0.56
# P24b: þak á dekkingu. Ummerki sem lenda hvert ofan á öðru dekkja ekki pixil niður
# fyrir K_FLOOR_MIN × birtu hreina gólfsins (eins og það var bakað, áður en ummerki komu).
K_FLOOR_MIN = 0.5

# Litir (alfa ofan á gólf; engin hættu-rauð)
ASH_COLOR = PALETTE["g"]
FROST_COLOR = ICE_GLINT_COLOR
BONE = BONE_COLOR
BONE_DIM = PALETTE["s"]
CLOTH = PALETTE["N"]
CLOTH_LIGHT = PALETTE["n"]
WOOL = PALETTE["w"]
WOOD = PALETTE["n"]
WOOD_DARK = PALETTE["N"]
WOOD_LIGHT = PALETTE["T"]
IRON = PALETTE["x"]
IRON_LIGHT = PALETTE["G"]
OIL = PALETTE["T"]
OIL_GLINT = PALETTE["t"]
COIN = PALETTE["T"]
COIN_LIGHT = PALETTE["t"]
WATER = PALETTE["c"]

A_ASH = 95
A_ASH_HI = 135
A_FROST_FILL = 30
A_FROST = 75
A_FROST_HI = 110
A_BONE = 150
A_CLOTH = 150
A_WOOL = 80
A_WOOD = 190
A_IRON = 170
A_OIL = 55
A_OIL_GLINT = 95
A_COIN = 170
A_ROCK = 200
A_RIM = 110
A_WATER = 55

# Dauði óvinar: tegund ummerkis eftir óvini (annað: aska og sót)
DEATH_KIND = {
    "draugur": "frost", "skotta": "frost", "skuggabaldur": "frost",
    "utilegumadur": "bones", "stufur": "bones", "ketkrokur": "bones",
    "kertasnikir": "bones", "hurdaskellir": "bones",
    "tilberi": "rib", "nykur": "wet", "skoffin": "ash",
}
OIL_THIEVES = ("tilberi", "kertasnikir")    # lýsispollur ef þeir dóu með lýsi
SKULL_CHANCE = 0.25             # P24b: hauskúpa sjaldgæf (annars kjálki)
DEATH_R = 7                     # grunnradíus (px) fyrir 16 px veru
ELITE_SCALE = 1.35
ELITE_RING_R = 17

# Blossi og sprengingar
FLARE_R = 34
FLARE_RAYS = 18
FLARE_CORE_R = 6
BLAST_SCALE = 0.55
BLAST_MAX_R = 20
BLAST_SHARDS = 10

# Árásir
SLAM_CORE = 0.22                # miðja hramms (hlutfall radíuss)
SLAM_CRACKS = 5
RUBBLE_STONES = 6
CLAW_LEN = 11
CLAW_GAP = 3
CLAW_AT = 0.6                   # hlutfall af range_px frá uppruna
STOMP_RINGS = (22, 38)
STOMP_RADIALS = 8
WAVE_RING = 14
WAVE_RADIALS = 5
BOSS_END_R = 26

# Áhlaup: brautir (rákir) hlutfall af breidd; Nátttröllið og Nykur
CHARGE_LANES = {"natttroll": (-0.28, 0.28), "nykur": (-0.25, 0.25)}
CHARGE_WIDTH = {"natttroll": 36, "nykur": 18}
CHARGE_END_TAPER = 8            # px í hvorum enda þar sem rákin þynnist

# Spor Sunnu
STEP_PX = 9.0                   # vegalengd milli spora
FOOT_DY = 5                     # fætur neðan við miðju Sunnu
FOOT_SPREAD = 2                 # vinstri/hægri frá miðlínu
TELEPORT_PX = 24.0              # stærra stökk í einu skrefi: ekki gengið (enginn slóði)
SNOW_BIOME = 2
K_SNOW = 0.72
A_SNOW_RIM = 105
# (u, v, tá?) frumur spors: u fram í göngustefnu, v til hliðar; FOOT_RIM: snjór fyrir framan
FOOT_CELLS = ((1, 0, 1), (1, 1, 1), (2, 0, 1), (2, 1, 1), (-1, 0, 0), (-1, 1, 0), (-2, 0, 0),
              (-2, 1, 0))
FOOT_RIM = ((3, 0), (3, 1))
# P24b: spor í snjó (u fram, v til hliðar; v speglast eftir fæti): (u, v, djúpt?)
SNOW_CELLS = ((1, 0, 1), (1, 1, 1), (2, 0, 1), (2, 1, 0), (3, 0, 0),
              (-1, 0, 1), (-1, 1, 1), (-2, 0, 0), (-2, 1, 0))
SNOW_RIM = ((4, 0), (3, 1), (-3, 0), (-3, 1), (1, -1), (2, -1), (-1, -1))
K_SNOW_DEEP = 0.62
SNOW_SHADOW = (92, 110, 140)            # blágrár skuggi í sporinu
A_SNOW_SHADOW = 120
SOOT_STEPS = 4                  # dauf sótspor eftir að gengið er í gegnum sót
K_SOOT_STEP = (0.95, 0.94, 0.93, 0.92)  # síðasta sporið daufast
DASH_K = 0.82
A_DASH_FROST = 70

SMALL_KINDS = ("step", "soot_step", "chip", "hit")


# ══ Litaföll ═══════════════════════════════════════
def _rgb(c):
    col = pygame.Color(c)
    return (col.r, col.g, col.b)


def _mix(a, b, t):
    return tuple(int(round(a[i] + (b[i] - a[i]) * t)) for i in range(3))


def decal_seed(seed, floor_no):
    return ((int(seed) * DECAL_SEED_MUL + int(floor_no) * DECAL_FLOOR_MUL)
            ^ DECAL_SEED_SALT) & 0xFFFFFFFFFFFF


def _kv(k):
    v = max(0, min(255, int(round(255 * k))))
    return (v, v, v)


_MASKS = []

# P26: strigar og vinnufletir endurnýttir eftir stærð, svo ummerki úthluti ekki nýjum
# Surface í hvert sinn (sama útkoma: hver flötur er fylltur eða skrifaður að fullu áður en
# hann er lesinn). Strigi sem er aldrei skilað er einfaldlega ekki endurnýttur.
POOL_SIZES_MAX = 96             # fjöldi ólíkra (tegund, w, h) í pottinum
POOL_PER_SIZE = 2               # lausir fletir af hverri stærð
_POOL = {}                      # (tegund, w, h) -> [Surface, ...]


def _take(kind, w, h):
    key = (kind, w, h)
    free = _POOL.get(key)
    if free:
        del _POOL[key]              # nýlega notað aftast (elsta stærðin víkur fyrst)
        _POOL[key] = free
        return free.pop()
    if kind == "col":
        return pygame.Surface((w, h), pygame.SRCALPHA)
    if kind == "mask":
        return pygame.Surface((w, h), pygame.SRCALPHA, 32)
    return pygame.Surface((w, h))


def _give(kind, surf):
    w, h = surf.get_size()
    key = (kind, w, h)
    free = _POOL.get(key)
    if free is None:
        if len(_POOL) >= POOL_SIZES_MAX:
            del _POOL[next(iter(_POOL))]
        free = _POOL[key] = []
    if len(free) < POOL_PER_SIZE and all(f is not surf for f in free):
        free.append(surf)


def pool_size():
    """Fjöldi lausra flata í pottinum (próf)."""
    return sum(len(v) for v in _POOL.values())


def _border_masks():
    """Skákborðsgrímur (TILE + 2·HAFT_PX) fyrir beltið kringum hættu- og dyra-tile:
    `mul` (hvítt á öðrum hverjum pixli, BLEND_RGB_MAX) og `col` (alfa 0 á sömu pixlum,
    BLEND_RGBA_MULT). Búnar til einu sinni."""
    if not _MASKS:
        n = TILE + 2 * HAFT_PX
        mx = pygame.Surface((n, n))
        mx.fill((0, 0, 0))
        mc = pygame.Surface((n, n), pygame.SRCALPHA)
        mc.fill((255, 255, 255, 255))
        for y in range(n):
            for x in range(n):
                if (x + y) % 2 == 0:
                    mx.set_at((x, y), (255, 255, 255))
                    mc.set_at((x, y), (0, 0, 0, 0))
        _MASKS.extend((mx, mc))
    return _MASKS


# ══ Strigi eins ummerkis ════════════════════════════
class _Canvas:
    """Tvö lög á afmörkuðu svæði (heimshnit): `mul` (hvítt = óbreytt, dekkra = dekkir)
    og `col` (litir með alfa). commit() þurrkar út öll tile sem eru ekki venjulegt gólf
    og teiknar svo á floor_image. Úthlutað aðeins þegar atburður gerist."""

    def __init__(self, x0, y0, x1, y1, size):
        fw, fh = size
        x0, y0 = max(0, int(math.floor(x0))), max(0, int(math.floor(y0)))
        x1, y1 = min(fw, int(math.ceil(x1)) + 1), min(fh, int(math.ceil(y1)) + 1)
        self.ox, self.oy = x0, y0
        self.w, self.h = max(0, x1 - x0), max(0, y1 - y0)
        self.empty = self.w <= 0 or self.h <= 0
        if self.empty:
            return
        self.mul = _take("mul", self.w, self.h)
        self.mul.fill((255, 255, 255))
        self.col = _take("col", self.w, self.h)
        self.col.fill((0, 0, 0, 0))

    def release(self):
        """Skilar flötunum í pottinn (striginn er ekki notaður eftir það)."""
        if self.empty or self.mul is None:
            return
        _give("mul", self.mul)
        _give("col", self.col)
        self.mul = self.col = None

    def _loc(self, x, y):
        lx, ly = int(math.floor(x)) - self.ox, int(math.floor(y)) - self.oy
        if 0 <= lx < self.w and 0 <= ly < self.h:
            return lx, ly
        return None

    # ── margföldun (dekkja) ──
    def dk(self, x, y, k):
        """Dekkir einn pixil (aldrei ljósara en það sem er komið)."""
        if self.empty:
            return
        p = self._loc(x, y)
        if p is None:
            return
        v = _kv(k)
        if v[0] < self.mul.get_at(p)[0]:
            self.mul.set_at(p, v)

    def disc(self, x, y, r, k):
        """Fylltur hringur í þrepi k (teiknaðu ljósari þrep á undan dekkri)."""
        if self.empty or r <= 0:
            return
        pygame.draw.circle(self.mul, _kv(k), (int(x) - self.ox, int(y) - self.oy),
                           max(1, int(round(r))))

    def ring(self, x, y, r, k, width=1):
        if self.empty or r <= 0:
            return
        pygame.draw.circle(self.mul, _kv(k), (int(x) - self.ox, int(y) - self.oy),
                           max(1, int(round(r))), width)

    # ── litir ──
    def px(self, x, y, color, a):
        if self.empty:
            return
        p = self._loc(x, y)
        if p is not None:
            self.col.set_at(p, (*color, int(a)))

    def col_disc(self, x, y, r, color, a):
        if self.empty or r <= 0:
            return
        pygame.draw.circle(self.col, (*color, int(a)), (int(x) - self.ox, int(y) - self.oy),
                           max(1, int(round(r))))

    # ── teikning á gólf ──
    def commit(self, image, tiles, fw, fh, pristine=None):
        if self.empty or image is None:
            return False
        tx0, ty0 = self.ox // TILE, self.oy // TILE
        tx1, ty1 = (self.ox + self.w - 1) // TILE, (self.oy + self.h - 1) // TILE
        white = (255, 255, 255)
        clear = (0, 0, 0, 0)
        any_floor = False
        cut = []
        for ty in range(ty0, ty1 + 1):
            row = tiles[ty] if 0 <= ty < fh else None
            for tx in range(tx0, tx1 + 1):
                t = row[tx] if row is not None and 0 <= tx < fw else T_WALL
                if t == T_FLOOR:
                    any_floor = True
                    continue
                cut.append((tx, ty, t))
        if not any_floor:
            return False
        # Hættu- og dyra-tile: ummerkið þynnist (dithered) á HAFT_PX px belti í kringum
        # þau svo klippingin verði ekki skarpur ferningur; tile-ið sjálft er ósnert.
        mx, mc = _border_masks()
        for tx, ty, t in cut:
            if t != T_WALL:
                pos = (tx * TILE - self.ox - HAFT_PX, ty * TILE - self.oy - HAFT_PX)
                self.mul.blit(mx, pos, special_flags=pygame.BLEND_RGB_MAX)
                self.col.blit(mc, pos, special_flags=pygame.BLEND_RGBA_MULT)
        # X27: rect klippt á strigann. Upstream pygame (2.6.1) Surface.fill færir neikvætt
        # x/y á 0 án þess að minnka breidd/hæð, svo tile sem nær út fyrir vinstri/efri brún
        # þurrkaði út allan strigann; pygame-ce klippir eins og hér (sömu pixlar þar).
        bounds = pygame.Rect(0, 0, self.w, self.h)
        for tx, ty, t in cut:
            r = pygame.Rect(tx * TILE - self.ox, ty * TILE - self.oy, TILE, TILE).clip(bounds)
            self.mul.fill(white, r)
            self.col.fill(clear, r)
        region = pygame.Rect(self.ox, self.oy, self.w, self.h)
        if pristine is not None and pristine.get_rect().contains(region) \
                and image.get_rect().contains(region):
            # P24b: þak á dekkingu (ummerki ofan á ummerki verða ekki biksvört).
            # Útkoman = max(núna × mul, min(hreint gólf × K_FLOOR_MIN, núna)), aðeins á
            # pixlum sem þetta ummerki dekkir; aldrei ljósara en það sem fyrir var.
            pooled = _plain_copy_ok(image) and _plain_copy_ok(pristine)
            w, h = self.w, self.h
            if pooled:          # P26: afrit svæðisins í endurnýttan flöt (sömu pixlar)
                cur = _take("img", w, h)
                cur.blit(image, (0, 0), region)
            else:
                cur = image.subsurface(region).copy()
            image.blit(self.mul, (self.ox, self.oy), special_flags=pygame.BLEND_RGB_MULT)
            if pooled:
                floor_min = _take("img", w, h)
                floor_min.blit(pristine, (0, 0), region)
            else:
                floor_min = pristine.subsurface(region).copy()
            floor_min.fill(_kv(K_FLOOR_MIN), special_flags=pygame.BLEND_RGB_MULT)
            floor_min.blit(cur, (0, 0), special_flags=pygame.BLEND_RGB_MIN)
            touched = pygame.mask.from_threshold(self.mul, white, (1, 1, 1, 255))
            touched.invert()
            if pooled:
                ts = touched.to_surface(_take("mask", w, h), setcolor=white,
                                        unsetcolor=(0, 0, 0))
            else:
                ts = touched.to_surface(setcolor=white, unsetcolor=(0, 0, 0))
            floor_min.blit(ts, (0, 0), special_flags=pygame.BLEND_RGB_MULT)
            image.blit(floor_min, (self.ox, self.oy), special_flags=pygame.BLEND_RGB_MAX)
            if pooled:
                _give("img", cur)
                _give("img", floor_min)
                _give("mask", ts)
        else:
            image.blit(self.mul, (self.ox, self.oy), special_flags=pygame.BLEND_RGB_MULT)
        image.blit(self.col, (self.ox, self.oy))
        return True


def _plain_copy_ok(img):
    """Er blit af img í nýjan sjálfgefinn flöt nákvæmt afrit (ekkert alfa, sama snið)?"""
    if (img.get_flags() & pygame.SRCALPHA or img.get_colorkey() is not None
            or img.get_alpha() is not None):
        return False
    probe = _take("img", 1, 1)
    same = probe.get_bitsize() == img.get_bitsize() and probe.get_masks() == img.get_masks()
    _give("img", probe)
    return same


# ══ Viðbótin ═══════════════════════════════════════
class DecalsAddon(Addon):
    """Spor og ummerki (P08): teiknuð einu sinni á run.floor_image við atburð."""
    order = DECAL_ORDER

    EVENTS = ("enemy_killed", "flare_used", "projectile_exploded", "projectile_hit_wall",
              "barrel_opened", "chest_opened", "player_hit", "boss_defeated", "dash_used")

    def __init__(self, run):
        super().__init__(run)
        self._bus = None
        self._clear()

    # ── líftími ──
    def _clear(self):
        self.active = False
        self.count = 0              # ummerki teiknuð á þessari hæð
        self.counter = 0            # teljari slembiraðar (líka ummerki sem var sleppt)
        self.small_skipped = 0
        self.base_seed = 0
        self.kinds = {}             # tegund -> fjöldi (próf og senur)
        self.soot_spots = []        # (x, y, r) sót og aska: dauf sótspor
        self.prints = []            # (x, y, side) spor sem voru teiknuð (próf og senur)
        self._seen = {}             # id(attack) -> attack sem hefur fengið ummerki
        self._charges = {}          # id(óvinar) -> (óvinur, upphafsstaður)
        self._last_pos = None
        self._acc = 0.0
        self._step_from = None
        self._side = 1
        self._soot_left = 0
        self._dash_from = None
        self._floor = None
        self._pristine = None       # P24b: afrit gólfmyndar áður en fyrsta ummerkið kom
        self.colors = {}

    def on_enter(self):
        bus = self.run.bus
        self._bus = bus
        if bus is None:
            return
        for ev in self.EVENTS:
            bus.subscribe(ev, getattr(self, f"_on_{ev}"), owner=self)

    def on_exit(self):
        if self._bus is not None:
            self._bus.unsubscribe_owner(self)
        self._bus = None
        self._clear()

    def on_floor(self):
        self._clear()
        run = self.run
        floor = run.floor
        if run.test_room or floor is None or run.floor_image is None:
            return
        self.active = True
        self._floor = floor
        ctx = run.ctx
        self.biome_index = int(ctx.biome_index)
        self.base_seed = decal_seed(ctx.seed, self.biome_index)
        biome = run.biome
        F = _rgb(biome.floor)
        W = _rgb(biome.wall)
        E = _rgb(biome.edge)
        self.colors = {
            "light": _mix(F, W, 0.55),          # brún sprungu (ljós rák)
            "rock": W, "rock_dark": E, "rock_light": _mix(W, (255, 255, 255), 0.25),
            "ash": _rgb(ASH_COLOR), "frost": _rgb(FROST_COLOR), "bone": _rgb(BONE),
            "bone_dim": _rgb(BONE_DIM), "cloth": _rgb(CLOTH), "cloth_l": _rgb(CLOTH_LIGHT),
            "wool": _rgb(WOOL), "wood": _rgb(WOOD), "wood_d": _rgb(WOOD_DARK),
            "wood_l": _rgb(WOOD_LIGHT), "iron": _rgb(IRON), "iron_l": _rgb(IRON_LIGHT),
            "oil": _rgb(OIL), "oil_glint": _rgb(OIL_GLINT), "coin": _rgb(COIN),
            "coin_l": _rgb(COIN_LIGHT), "water": _rgb(WATER),
        }
        player = run.player
        self._last_pos = Vector2(player.pos) if player is not None else None
        self._step_from = Vector2(self._last_pos) if self._last_pos is not None else None

    # ── grunnur ──
    def _begin(self, kind, x0, y0, x1, y1):
        """Nýr strigi og slembiröð; None ef ummerkinu er sleppt (hámark eða óvirkt)."""
        if not self.active:
            return None, None
        self.counter += 1
        if kind in SMALL_KINDS and self.count >= DECAL_MAX:
            self.small_skipped += 1
            return None, None
        floor = self._floor
        rng = random.Random((self.base_seed * DECAL_COUNTER_MUL + self.counter)
                            & 0xFFFFFFFFFFFF)
        cv = _Canvas(x0, y0, x1, y1, (floor.w * TILE, floor.h * TILE))
        if cv.empty:
            return None, None
        return cv, rng

    def _end(self, kind, cv):
        floor = self._floor
        image = self.run.floor_image
        if self._pristine is None and image is not None:
            self._pristine = image.copy()       # gólfið eins og það var bakað (P24b: þak)
        try:
            ok = cv.commit(image, floor.tiles, floor.w, floor.h, self._pristine)
        finally:
            cv.release()
        if ok:
            self.count += 1
            self.kinds[kind] = self.kinds.get(kind, 0) + 1
            return True
        return False

    def _box(self, kind, x, y, r):
        return self._begin(kind, x - r, y - r, x + r, y + r)

    # ── teikniföll (á striga) ──
    def _blot(self, cv, rng, x, y, r, k, lumps=4, edge=True):
        """Óreglulegur blettur: miðja + kekkir, dithered jaðar."""
        cv.disc(x, y, r * 0.7, k)
        for _ in range(lumps):
            a = rng.uniform(0, math.tau)
            d = rng.uniform(0.25, 0.5) * r
            cv.disc(x + math.cos(a) * d, y + math.sin(a) * d, r * rng.uniform(0.35, 0.55), k)
        if edge:
            n = int(r * 4)
            for _ in range(n):
                a = rng.uniform(0, math.tau)
                d = r * rng.uniform(0.75, 1.05)
                cv.dk(x + math.cos(a) * d, y + math.sin(a) * d, k)

    def _flecks(self, cv, rng, x, y, r, n, color, a):
        for _ in range(n):
            ang = rng.uniform(0, math.tau)
            d = r * math.sqrt(rng.random())
            cv.px(x + math.cos(ang) * d, y + math.sin(ang) * d, color, a)

    def _crack(self, cv, rng, x, y, ang, length, k=K_DARK, thick=0.4, branch=True,
               light=True):
        """Brotalína úr beinum bútum (3–6 px) með hnikum; tvöföld fyrstu `thick` hluta
        lengdarinnar, ljós brún undir. Greinist mest einu sinni."""
        base = ang
        lc = self.colors["light"]
        px, py = x, y
        done = 0.0
        branched = not branch
        while done < length:
            seg = rng.uniform(3, 6)
            ang = base + max(-0.7, min(0.7, ang - base + rng.uniform(-0.6, 0.6)))
            ca, sa = math.cos(ang), math.sin(ang)
            for _ in range(int(seg)):
                if done >= length:
                    break
                px += ca
                py += sa
                done += 1
                cv.dk(px, py, k)
                if done < length * thick:
                    cv.dk(px - sa, py + ca, k)
                if light and rng.random() < 0.5:
                    cv.px(px, py + 1, lc, A_RIM)
            if not branched and done > length * 0.35 and rng.random() < 0.4:
                branched = True
                self._crack(cv, rng, px, py, ang + rng.choice((-1, 1)) * rng.uniform(0.5, 0.9),
                            (length - done) * rng.uniform(0.5, 0.8), k, thick=0, branch=False,
                            light=light)

    def _arc(self, cv, rng, x, y, r, k, arcs=3, span=(0.9, 1.7)):
        """Hringsprunga: nokkrir bogar (ekki heill hringur) með hnikuðum radíus."""
        lc = self.colors["light"]
        a0 = rng.uniform(0, math.tau)
        for j in range(arcs):
            start = a0 + math.tau * j / arcs + rng.uniform(-0.3, 0.3)
            length = rng.uniform(*span)
            n = max(4, int(length * r))
            rr = float(r)
            for i in range(n):
                if i % 4 == 0:
                    rr = max(r - 2, min(r + 2, rr + rng.choice((-1, 0, 1))))
                a = start + length * i / n
                cx, cy = x + math.cos(a) * rr, y + math.sin(a) * rr
                cv.dk(cx, cy, k)
                if rng.random() < 0.5:
                    cv.px(cx, cy + 1, lc, A_RIM)

    def _pebble(self, cv, x, y, big=False):
        c = self.colors
        x, y = int(x), int(y)
        cv.px(x, y, c["rock_light"], A_ROCK)
        cv.px(x + 1, y, c["rock"], A_ROCK)
        cv.dk(x, y + 1, K_DARK)
        cv.dk(x + 1, y + 1, K_DARK)
        if big:
            cv.px(x - 1, y, c["rock"], A_ROCK)
            cv.px(x, y - 1, c["rock_light"], A_ROCK)
            cv.px(x + 2, y, c["rock_dark"], A_ROCK)
            cv.dk(x - 1, y + 1, K_DARK)
            cv.dk(x + 2, y + 1, K_DEEP)

    def _bone(self, cv, rng, x, y, length=7):
        """Leggur: skaft og tvöfaldir hnúðar í endum, skuggi undir (4 stefnur)."""
        c = self.colors
        dx, dy = rng.choice(((1, 0), (0, 1), (1, 1), (1, -1)))
        if dy == 0:
            nx, ny = 0, 1
        elif dx == 0:
            nx, ny = 1, 0
        else:
            nx, ny = 1, -dy
        h = length // 2
        for i in range(-h, h + 1):
            cv.dk(x + dx * i + nx, y + dy * i + ny + 1, K_SOOT)
        for i in range(-h, h + 1):
            cv.px(x + dx * i, y + dy * i, c["bone"], A_BONE)
        for e in (-h, h):
            ex, ey = x + dx * (e + (1 if e > 0 else -1)), y + dy * (e + (1 if e > 0 else -1))
            cv.px(ex + nx, ey + ny, c["bone_dim"], A_BONE)
            cv.px(ex - nx, ey - ny, c["bone_dim"], A_BONE)
            cv.px(x + dx * e + nx, y + dy * e + ny, c["bone"], A_BONE)
            cv.px(x + dx * e - nx, y + dy * e - ny, c["bone"], A_BONE)

    def _skull(self, cv, x, y):
        """Hauskúpa 5 × 4: augntóftir og kjálki, skuggi undir."""
        c = self.colors
        x, y = int(x), int(y)
        rows = (".bbb.", "bBbBb", "bbbbb", ".b.b.")
        for yy, row in enumerate(rows):
            for xx, ch in enumerate(row):
                if ch == ".":
                    continue
                cv.px(x + xx - 2, y + yy - 2, c["bone"] if ch == "b" else c["bone_dim"], A_BONE)
        cv.dk(x - 1, y - 1, K_DEEP)
        cv.dk(x + 1, y - 1, K_DEEP)
        for xx in range(-2, 3):
            cv.dk(x + xx, y + 2, K_SOOT)

    def _long_bone(self, cv, rng, x, y, ang, length):
        """Leggur í hvaða horni sem er: skaft með skugga og einum hnúð í hvorum enda
        (á sitt hvorri hlið, ekki tvöfaldur táknmyndarhnúður)."""
        c = self.colors
        ca, sa = math.cos(ang), math.sin(ang)
        h = length / 2.0
        pts = []
        for i in range(int(length) + 1):
            t = -h + i
            pts.append((round(x + ca * t), round(y + sa * t)))
        for px, py in pts:
            cv.dk(px, py + 1, K_SOOT)
        for j, (px, py) in enumerate(pts):
            cv.px(px, py, c["bone"] if 0 < j < len(pts) - 1 else c["bone_dim"], A_BONE)
        nx, ny = round(-sa), round(ca)
        (x0, y0), (x1, y1) = pts[0], pts[-1]
        cv.px(x0 + nx, y0 + ny, c["bone"], A_BONE)
        cv.px(x1 - nx, y1 - ny, c["bone"], A_BONE)

    def _rib(self, cv, rng, x, y):
        """Stakt rif: stuttur, boginn bogi (3–5 px) í handahófskenndri stefnu."""
        c = self.colors
        a0 = rng.uniform(0, math.tau)
        rr = rng.uniform(2.5, 3.5)
        n = rng.randint(3, 5)
        sweep = rng.choice((-1, 1)) * 0.45
        for i in range(n):
            a = a0 + sweep * i
            px, py = x + math.cos(a) * rr, y + math.sin(a) * rr * 0.8
            cv.dk(px, py + 1, K_LIGHT)
            cv.px(px, py, c["bone"] if i < n - 1 else c["bone_dim"], A_BONE)

    def _jaw(self, cv, rng, x, y):
        """Kjálki: lítið V/U (5 px) með tveimur tönnum."""
        c = self.colors
        x, y = int(x), int(y)
        flip = rng.choice((-1, 1))
        for dx, dy in ((-2, -1), (-1, 0), (0, 1), (1, 0), (2, -1)):
            cv.px(x + dx * flip, y + dy, c["bone"], A_BONE)
            cv.dk(x + dx * flip, y + dy + 1, K_SOOT)
        cv.px(x - flip, y - 1, c["bone_dim"], A_BONE)
        cv.px(x + flip, y - 1, c["bone_dim"], A_BONE)

    def _skull_side(self, cv, rng, x, y):
        """Hauskúpa á hlið (4 × 4, prófíll): ein augntóft, kjálki skakkur."""
        c = self.colors
        x, y = int(x), int(y)
        rows = (".bb.", "bbbb", "bbb.", ".b.b") if rng.random() < 0.5 else \
            (".bb.", "bbbb", ".bbb", "b.b.")
        flip = rng.random() < 0.5
        for yy, row in enumerate(rows):
            for xx, ch in enumerate(row):
                if ch == ".":
                    continue
                cx = x + ((3 - xx) if flip else xx) - 2
                cv.px(cx, y + yy - 2, c["bone"] if yy < 2 else c["bone_dim"], A_BONE)
        eye = x + ((3 - 2) if flip else 2) - 2
        cv.dk(eye, y - 1, K_DEEP)
        for xx in range(-2, 2):
            cv.dk(x + xx, y + 2, K_SOOT)

    def _plank(self, cv, rng, x, y, length):
        c = self.colors
        dx, dy = rng.choice(((1, 0), (0, 1), (1, 1), (1, -1)))
        nx, ny = (0, 1) if dx else (1, 0)
        for i in range(length):
            cv.px(x + dx * i, y + dy * i, c["wood_l"] if i == 0 else c["wood"], A_WOOD)
            cv.px(x + dx * i + nx, y + dy * i + ny, c["wood_d"], A_WOOD)
            cv.dk(x + dx * i + 2 * nx, y + dy * i + 2 * ny, K_SOOT)

    # ── dauði óvinar ──
    def _on_enemy_killed(self, enemy_id=None, elite=False, had_loot=False, pos=None, **_):
        if pos is None:
            return
        self.death(enemy_id, pos, elite=elite, had_loot=had_loot)

    def death(self, enemy_id, pos, elite=False, had_loot=False):
        x, y = float(pos[0]), float(pos[1])
        size = (ENEMIES.get(enemy_id) or {}).get("size", 16) or 16
        s = size / 16.0 * (ELITE_SCALE if elite else 1.0)
        bound = BOUND["elite"] if elite else BOUND["death"] * max(1.0, s)
        cv, rng = self._box("death", x, y, bound)
        if cv is None:
            return False
        kind = DEATH_KIND.get(enemy_id, "ash")
        r = DEATH_R * s
        if elite:
            self._scorch_ring(cv, rng, x, y, ELITE_RING_R)
        if kind == "frost":
            self._death_frost(cv, rng, x, y, r)
        elif kind == "bones":
            self._death_bones(cv, rng, x, y, r)
        elif kind == "rib":
            self._death_rib(cv, rng, x, y, r)
        elif kind == "wet":
            self._death_wet(cv, rng, x, y, r)
        else:
            self._death_ash(cv, rng, x, y, r)
        if had_loot and enemy_id in OIL_THIEVES:
            self._oil_puddle(cv, rng, x + rng.uniform(-2, 2), y + rng.uniform(1, 3), r * 0.9)
        ok = self._end(f"death_{kind}" + ("_elite" if elite else ""), cv)
        if ok and kind in ("ash", "bones"):
            self.soot_spots.append((x, y, r))
        return ok

    def _death_ash(self, cv, rng, x, y, r):
        """Aska og sótblettur: dökkur kjarni, ljósgráar flygsur í hrúgu og á víð og dreif."""
        self._blot(cv, rng, x, y, r, K_SOOT, lumps=5)
        self._blot(cv, rng, x, y, r * 0.55, K_DARK, lumps=3, edge=False)
        c = self.colors["ash"]
        self._flecks(cv, rng, x, y, r * 0.45, int(4 + r), c, A_ASH_HI)
        self._flecks(cv, rng, x, y, r * 1.1, int(6 + r), c, A_ASH)

    def _death_frost(self, cv, rng, x, y, r):
        """Draugar: fölur, hrímaður blettur (kekkjóttur), hrímnálar og kristallar."""
        c = self.colors["frost"]
        cv.col_disc(x, y, r * 0.6, c, A_FROST_FILL)
        for _ in range(4):
            a = rng.uniform(0, math.tau)
            d = rng.uniform(0.3, 0.55) * r
            cv.col_disc(x + math.cos(a) * d, y + math.sin(a) * d, r * rng.uniform(0.3, 0.5),
                        c, A_FROST_FILL)
        for i in range(6):          # hrímnálar út frá miðju
            a = math.tau * i / 6 + rng.uniform(-0.3, 0.3)
            for dd in range(int(r * 0.5), int(r * rng.uniform(0.9, 1.25))):
                if dd % 2 == 0:
                    cv.px(x + math.cos(a) * dd, y + math.sin(a) * dd, c, A_FROST)
        self._flecks(cv, rng, x, y, r * 0.8, int(3 + r), c, A_FROST)
        for _ in range(2):          # hrímkristallar (litlir krossar)
            a = rng.uniform(0, math.tau)
            d = rng.uniform(0, r * 0.5)
            cx, cy = int(x + math.cos(a) * d), int(y + math.sin(a) * d)
            cv.px(cx, cy, c, A_FROST_HI)
            for ox, oy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                cv.px(cx + ox, cy + oy, c, A_FROST)

    def _death_bones(self, cv, rng, x, y, r):
        """Mannverur: sótblettur, tveir til þrír leggir, hauskúpa og klæðistætlur."""
        self._blot(cv, rng, x, y, r * 0.9, K_LIGHT, lumps=4)
        c = self.colors
        for _ in range(4):          # tætlur: 2–3 px klæðisbútar
            a = rng.uniform(0, math.tau)
            d = rng.uniform(2, r)
            tx, ty = int(x + math.cos(a) * d), int(y + math.sin(a) * d)
            cv.px(tx, ty, c["cloth"], A_CLOTH)
            cv.px(tx + 1, ty, c["cloth_l"], A_CLOTH)
            if rng.random() < 0.5:
                cv.px(tx, ty + 1, c["cloth"], A_CLOTH)
        # P24b: beinin dreifð náttúrulega (ekki táknmynd): einn leggur á ská, stök rif,
        # kjálki; hauskúpan sjaldgæf og á hlið.
        a0 = rng.uniform(0, math.tau)
        d = rng.uniform(1, r * 0.5)
        self._long_bone(cv, rng, x + math.cos(a0) * d, y + math.sin(a0) * d,
                        rng.uniform(0, math.pi), rng.choice((6, 7)))
        for k in range(2 + (1 if r > DEATH_R else 0)):
            a = a0 + math.pi * (0.6 + 0.5 * k) + rng.uniform(-0.4, 0.4)
            dd = rng.uniform(r * 0.35, r * 0.9)
            self._rib(cv, rng, x + math.cos(a) * dd, y + math.sin(a) * dd)
        a = a0 + math.pi + rng.uniform(-0.6, 0.6)
        dd = rng.uniform(r * 0.2, r * 0.7)
        if rng.random() < SKULL_CHANCE:
            self._skull_side(cv, rng, x + math.cos(a) * dd, y + math.sin(a) * dd)
        else:
            self._jaw(cv, rng, x + math.cos(a) * dd, y + math.sin(a) * dd)

    def _death_rib(self, cv, rng, x, y, r):
        """Tilberi (rifbein vafið ull): bogið rif og ullarlagðar."""
        self._blot(cv, rng, x, y, r * 0.7, K_LIGHT, lumps=2)
        c = self.colors
        for _ in range(4):
            a = rng.uniform(0, math.tau)
            d = rng.uniform(2, r)
            wx, wy = int(x + math.cos(a) * d), int(y + math.sin(a) * d)
            for ox, oy in ((0, 0), (1, 0), (0, 1), (1, 1), (-1, 0)):
                if rng.random() < 0.8:
                    cv.px(wx + ox, wy + oy, c["wool"], A_WOOL)
        a0 = rng.uniform(0, math.tau)
        for i in range(11):
            a = a0 + i * 0.2
            bx, by = x + math.cos(a) * 5, y + math.sin(a) * 3.5
            cv.dk(bx, by + 1, K_SOOT)
            cv.px(bx, by, c["bone"], A_BONE)
        for i in (0, 10):           # endar rifsins
            a = a0 + i * 0.2
            cv.px(x + math.cos(a) * 5 + 1, y + math.sin(a) * 3.5, c["bone_dim"], A_BONE)

    def _death_wet(self, cv, rng, x, y, r):
        """Nykur: blautur blettur með vatnsgljáa á brúninni og nokkrum steinvölum."""
        self._blot(cv, rng, x, y, r, K_SOOT, lumps=5)
        self._blot(cv, rng, x + 1, y + 1, r * 0.5, K_DARK, lumps=2, edge=False)
        c = self.colors
        for _ in range(int(r * 2)):
            a = rng.uniform(math.pi, math.tau)      # gljái á efri brúninni
            d = r * rng.uniform(0.55, 0.85)
            cv.px(x + math.cos(a) * d, y + math.sin(a) * d, c["water"], A_WATER)
        for _ in range(3):
            a = rng.uniform(0, math.tau)
            d = rng.uniform(r * 0.6, r * 1.1)
            self._pebble(cv, x + math.cos(a) * d, y + math.sin(a) * d)

    def _oil_puddle(self, cv, rng, x, y, r):
        """Lýsispollur: dökkur, gulbrúnn, með tveimur daufum glömpum (ekki glóandi)."""
        self._blot(cv, rng, x, y, r, K_DARK, lumps=3)
        c = self.colors
        cv.col_disc(x, y, r * 0.7, c["oil"], A_OIL)
        for _ in range(2):
            gx = x + rng.uniform(-r * 0.4, r * 0.4)
            gy = y + rng.uniform(-r * 0.4, 0)
            cv.px(gx, gy, c["oil_glint"], A_OIL_GLINT)
            cv.px(gx + 1, gy, c["oil_glint"], A_OIL_GLINT // 2)

    def _scorch_ring(self, cv, rng, x, y, r, rays=10):
        """Sviðinn blettur undir Elite og Boss: daufur, kekkjóttur, geislar sem dofna út
        (engin skörp útlína: má ekki líkjast viðvörun)."""
        self._blot(cv, rng, x, y, r * 0.8, K_FAINT, lumps=6, edge=False)
        for i in range(rays):
            a = math.tau * i / rays + rng.uniform(-0.2, 0.2)
            end = r * rng.uniform(0.75, 1.1)
            for d in range(int(r * 0.3), int(end)):
                if (d + i) % 2 == 0 or d < r * 0.55:
                    cv.dk(x + math.cos(a) * d, y + math.sin(a) * d, K_LIGHT)
        for _ in range(int(r * 4)):
            a = rng.uniform(0, math.tau)
            d = r * rng.uniform(0.6, 1.0)
            cv.dk(x + math.cos(a) * d, y + math.sin(a) * d, K_FAINT)

    # ── Blossi og sprengingar ──
    def _on_flare_used(self, pos=None, **_):
        if pos is not None:
            self.flare(pos)

    def flare(self, pos):
        x, y = float(pos[0]), float(pos[1])
        cv, rng = self._box("flare", x, y, BOUND["flare"])
        if cv is None:
            return False
        r = FLARE_R
        # P24b: óreglulegt (ekki hjól): ójafn sviðinn flötur, mislangir geislar í
        # óreglulegum hornum (sumir greinast, sumir slitna), brotinn og hnikaður hringur
        # og sótflekkir.
        wob = [(rng.uniform(0, math.tau), rng.uniform(0.02, 0.05)) for _ in range(3)]
        lim = BOUND["flare"] - 2

        def rad(a):
            return min(lim, r * (1.0 + sum(w * math.sin((k + 2) * a + p)
                                           for k, (p, w) in enumerate(wob))))
        for _ in range(9):                      # ójafn, daufur sviðinn flötur
            a = rng.uniform(0, math.tau)
            d = rng.uniform(0.15, 0.55) * r
            cv.disc(x + math.cos(a) * d, y + math.sin(a) * d, r * rng.uniform(0.3, 0.5),
                    K_FAINT)
        cv.disc(x, y, r * 0.45, K_FAINT)
        n_rays = FLARE_RAYS - 2 + rng.randint(0, 4)
        a = rng.uniform(0, math.tau)
        for i in range(n_rays):
            a += math.tau / n_rays * rng.uniform(0.55, 1.45)
            end = min(lim, rad(a) * rng.choice((0.45, 0.6, 0.8, 0.95, 1.08, 1.15)))
            start = FLARE_CORE_R + rng.randint(1, 5)
            gap_at = rng.uniform(0.4, 0.8) * end if rng.random() < 0.4 else None
            bend = rng.uniform(-0.012, 0.012)
            for d in range(start, int(end)):
                if gap_at is not None and gap_at <= d < gap_at + rng.randint(2, 4):
                    continue
                aa = a + bend * d
                if (d + i) % 2 == 0 or d < end * 0.6:
                    cv.dk(x + math.cos(aa) * d, y + math.sin(aa) * d,
                          K_SOOT if d < end * 0.4 else K_LIGHT)
            if end > r * 0.7 and rng.random() < 0.5:       # grein
                b = a + rng.choice((-1, 1)) * rng.uniform(0.15, 0.3)
                for d in range(int(end * 0.55), int(end * 0.85)):
                    if d % 2 == 0:
                        cv.dk(x + math.cos(b) * d, y + math.sin(b) * d, K_LIGHT)
        # brotinn hringur: bogar af ólíkri lengd með bilum, radíus hnikast
        n = int(math.tau * r)
        i = 0
        while i < n:
            seg = rng.randint(6, 22)
            gap = rng.randint(2, 9)
            for j in range(i, min(n, i + seg)):
                a = math.tau * j / n
                rr = rad(a) + (j // 5 % 3 - 1) * 0.6
                cv.dk(x + math.cos(a) * rr, y + math.sin(a) * rr, K_SOOT)
                if j % 2 == 0 or rng.random() < 0.5:
                    cv.dk(x + math.cos(a) * (rr - 1), y + math.sin(a) * (rr - 1), K_LIGHT)
            i += seg + gap
        for _ in range(14):                     # sótflekkir á víð og dreif
            a = rng.uniform(0, math.tau)
            d = r * math.sqrt(rng.random()) * 0.95
            fx, fy = x + math.cos(a) * d, y + math.sin(a) * d
            cv.dk(fx, fy, K_SOOT)
            if rng.random() < 0.5:
                cv.dk(fx + 1, fy, K_LIGHT)
        self._blot(cv, rng, x, y, FLARE_CORE_R, K_SOOT, lumps=4)
        ok = self._end("flare", cv)
        if ok:
            self.soot_spots.append((x, y, FLARE_CORE_R + 2))
        return ok

    def _on_projectile_exploded(self, pos=None, radius=0, **_):
        if pos is not None:
            self.blast(pos, radius)

    def blast(self, pos, radius):
        x, y = float(pos[0]), float(pos[1])
        r = max(5.0, min(BLAST_MAX_R, float(radius) * BLAST_SCALE))
        cv, rng = self._box("blast", x, y, BOUND["blast"])
        if cv is None:
            return False
        self._blot(cv, rng, x, y, r, K_SOOT, lumps=5)
        self._blot(cv, rng, x, y, r * 0.5, K_DARK, lumps=3, edge=False)
        for i in range(6):          # stuttar geislarákir
            a = math.tau * i / 6 + rng.uniform(-0.3, 0.3)
            for d in range(int(r), int(r * 1.35)):
                cv.dk(x + math.cos(a) * d, y + math.sin(a) * d, K_LIGHT)
        for _ in range(BLAST_SHARDS):   # brot
            a = rng.uniform(0, math.tau)
            d = r * rng.uniform(0.6, 1.3)
            self._pebble(cv, x + math.cos(a) * d, y + math.sin(a) * d)
        self._flecks(cv, rng, x, y, r * 0.8, 6, self.colors["ash"], A_ASH)
        ok = self._end("blast", cv)
        if ok:
            self.soot_spots.append((x, y, r))
        return ok

    def _on_projectile_hit_wall(self, pos=None, **_):
        if pos is not None:
            self.chip(pos)

    def chip(self, pos):
        """Lítil flís við vegginn: færð á næsta gólf-pixil (skotið lenti á vegg-tile)."""
        if not self.active:
            return False
        x, y = self._nearest_floor_point(float(pos[0]), float(pos[1]))
        if x is None:
            return False
        cv, rng = self._box("chip", x, y, BOUND["chip"])
        if cv is None:
            return False
        c = self.colors
        for _ in range(3):
            cv.px(x + rng.randint(-2, 2), y + rng.randint(-2, 2), c["rock_light"], A_ROCK)
        for _ in range(2):
            cv.dk(x + rng.randint(-2, 2), y + rng.randint(-1, 2), K_DARK)
        a = rng.uniform(0, math.tau)
        for d in range(3):
            cv.dk(x + math.cos(a) * d, y + math.sin(a) * d, K_DEEP)
        return self._end("chip", cv)

    def _nearest_floor_point(self, x, y):
        floor = self._floor
        tx, ty = int(x // TILE), int(y // TILE)
        best = None
        for oy in (-1, 0, 1):
            for ox in (-1, 0, 1):
                nx, ny = tx + ox, ty + oy
                if not (0 <= nx < floor.w and 0 <= ny < floor.h):
                    continue
                if floor.tiles[ny][nx] != T_FLOOR:
                    continue
                px = min(max(x, nx * TILE + 2), nx * TILE + TILE - 3)
                py = min(max(y, ny * TILE + 2), ny * TILE + TILE - 3)
                d = (px - x) ** 2 + (py - y) ** 2
                if best is None or d < best[0]:
                    best = (d, px, py)
        if best is None:
            return None, None
        return best[1], best[2]

    # ── tunnur, kistur, högg ──
    def _on_barrel_opened(self, pos=None, **_):
        if pos is not None:
            self.barrel(pos)

    def barrel(self, pos):
        x, y = float(pos[0]), float(pos[1])
        cv, rng = self._box("barrel", x, y, BOUND["barrel"])
        if cv is None:
            return False
        c = self.colors
        self._blot(cv, rng, x, y + 1, 6, K_LIGHT, lumps=3)
        cv.col_disc(x, y + 1, 4, c["oil"], A_OIL)
        # gjörð (hálfur hringur) og stafir
        a0 = rng.uniform(0, math.tau)
        for i in range(14):
            a = a0 + i * 0.32
            hx, hy = x + math.cos(a) * 5, y + math.sin(a) * 4
            cv.px(hx, hy, c["iron_l"] if i % 4 == 0 else c["iron"], A_IRON)
        for _ in range(3):
            self._plank(cv, rng, int(x + rng.uniform(-8, 4)), int(y + rng.uniform(-7, 5)),
                        rng.randint(4, 6))
        return self._end("barrel", cv)

    def _on_chest_opened(self, pos=None, **_):
        if pos is not None:
            self.chest(pos)

    def chest(self, pos):
        x, y = float(pos[0]), float(pos[1])
        cv, rng = self._box("chest", x, y, BOUND["chest"])
        if cv is None:
            return False
        c = self.colors
        for _ in range(7):          # flísar
            a = rng.uniform(0, math.tau)
            d = rng.uniform(5, 11)
            fx, fy = int(x + math.cos(a) * d), int(y + math.sin(a) * d)
            cv.px(fx, fy, c["wood"], A_WOOD)
            if rng.random() < 0.5:
                cv.px(fx + 1, fy, c["wood_d"], A_WOOD)
            else:
                cv.px(fx, fy + 1, c["wood_d"], A_WOOD)
        for _ in range(rng.randint(3, 4)):     # daufar myntir (engin glampi)
            a = rng.uniform(0, math.tau)
            d = rng.uniform(6, 11)
            mx, my = int(x + math.cos(a) * d), int(y + math.sin(a) * d)
            cv.px(mx, my, c["coin_l"], A_COIN)
            cv.px(mx + 1, my, c["coin"], A_COIN)
            cv.dk(mx, my + 1, K_SOOT)
            cv.dk(mx + 1, my + 1, K_SOOT)
        return self._end("chest", cv)

    def _on_player_hit(self, **_):
        p = self.run.player
        if p is not None:
            self.hit(p.pos)

    def hit(self, pos):
        x, y = float(pos[0]), float(pos[1]) + FOOT_DY
        cv, rng = self._box("hit", x, y, BOUND["hit"])
        if cv is None:
            return False
        cv.disc(x, y, 1, K_LIGHT)
        for _ in range(5):
            cv.dk(x + rng.randint(-2, 2), y + rng.randint(-2, 2), K_DARK)
        return self._end("hit", cv)

    # ── Bossar ──
    def _on_boss_defeated(self, boss_id=None, **_):
        boss = self.run.boss
        if boss is not None:
            self.boss_end(boss_id or getattr(boss, "boss_id", None), boss.pos)

    def boss_end(self, boss_id, pos):
        x, y = float(pos[0]), float(pos[1])
        cv, rng = self._box("boss_end", x, y, BOUND["boss_end"])
        if cv is None:
            return False
        r = BOSS_END_R
        self._scorch_ring(cv, rng, x, y, r, rays=14)
        for i in range(6):
            self._crack(cv, rng, x, y, math.tau * i / 6 + rng.uniform(-0.3, 0.3),
                        r * rng.uniform(0.6, 0.95))
        if boss_id == "natttroll":      # tröllið varð að steini: grjóthrúga
            for _ in range(12):
                a = rng.uniform(0, math.tau)
                d = rng.uniform(0, r * 0.55)
                self._pebble(cv, x + math.cos(a) * d, y + math.sin(a) * d, big=True)
        else:
            self._blot(cv, rng, x, y, r * 0.35, K_SOOT, lumps=5)
            self._flecks(cv, rng, x, y, r * 0.5, 14, self.colors["ash"], A_ASH)
        return self._end("boss_end", cv)

    # ── árásir (eftirlit í update) ──
    def _watch_attacks(self):
        collision = self.run.collision
        attacks = getattr(collision, "attacks", None)
        seen = self._seen
        if not attacks:
            if seen:
                seen.clear()
            return
        live = {}
        for a in attacks:
            key = id(a)
            if seen.get(key) is a:
                live[key] = a
            elif a.phase == "active":
                live[key] = a
                self.attack(a)
        self._seen = live

    def attack(self, a):
        """Ummerki eftir árás sem var að verða virk (einu sinni per árás)."""
        sid = a.source_id
        src = a.source
        pattern = getattr(src, "pattern", None)
        if sid == "natttroll" and a.shape == "circle":
            if pattern == "boulders" or a.radius < 30:
                return self.rubble(a.center, a.radius)
            return self.slam(a.center, a.radius)
        if sid == "jolakottur" and a.shape == "sector" and pattern == "claw":
            return self.claw(a.origin, a.direction_deg, a.range_px)
        if sid == "gryla" and a.shape == "ring":
            return self.stomp(a.center)
        if sid == "hurdaskellir" and a.shape == "ring":
            return self.wave(a.center)
        return False

    def slam(self, pos, radius):
        """Hrammur: niðurbældur gígur, þykkar sprungur út að radíus árásarinnar, mulningur."""
        x, y = float(pos[0]), float(pos[1])
        R = float(radius)
        cv, rng = self._box("slam", x, y, R + BOUND["slam_pad"])
        if cv is None:
            return False
        core = R * SLAM_CORE
        self._blot(cv, rng, x, y, core * 1.7, K_LIGHT, lumps=5)
        self._blot(cv, rng, x, y, core, K_DARK, lumps=4)
        n = SLAM_CRACKS + int(R // 40)
        a0 = rng.uniform(0, math.tau)
        for i in range(n):
            a = a0 + math.tau * i / n + rng.uniform(-0.3, 0.3)
            sx, sy = x + math.cos(a) * core * 0.8, y + math.sin(a) * core * 0.8
            self._crack(cv, rng, sx, sy, a, R * rng.uniform(0.5, 0.92), k=K_DARK, thick=0.5)
        for i in range(6):
            a = rng.uniform(0, math.tau)
            d = rng.uniform(core * 0.6, core * 1.8)
            self._pebble(cv, x + math.cos(a) * d, y + math.sin(a) * d, big=i < 2)
        return self._end("slam", cv)

    def rubble(self, pos, radius):
        """Grjót lenti: brotinn steinn í hrúgu, stuttar sprungur og ryk."""
        x, y = float(pos[0]), float(pos[1])
        R = float(radius)
        cv, rng = self._box("rubble", x, y, R * 0.8 + BOUND["rubble_pad"])
        if cv is None:
            return False
        self._blot(cv, rng, x, y, R * 0.45, K_LIGHT, lumps=4)
        for i in range(3):
            a = rng.uniform(0, math.tau)
            self._crack(cv, rng, x, y, a, R * rng.uniform(0.4, 0.7), k=K_DARK, thick=0.3,
                        branch=False)
        for i in range(RUBBLE_STONES):
            a = rng.uniform(0, math.tau)
            d = rng.uniform(0, R * 0.5) if i >= 2 else rng.uniform(0, 2)
            self._pebble(cv, x + math.cos(a) * d, y + math.sin(a) * d, big=i < 3)
        return self._end("rubble", cv)

    def claw(self, origin, direction_deg, range_px):
        """Klóför Jólakattarins: þrjár samsíða, örlítið bognar rispur í stefnu höggsins."""
        a = math.radians(direction_deg)
        d = Vector2(math.cos(a), math.sin(a))
        c = Vector2(origin) + d * (float(range_px) * CLAW_AT)
        cv, rng = self._box("claw", c.x, c.y, BOUND["claw"])
        if cv is None:
            return False
        n = Vector2(-d.y, d.x)
        lc = self.colors["light"]
        bend = rng.uniform(-0.05, 0.05)
        for j in (-1, 0, 1):
            off = n * (j * CLAW_GAP) + d * (abs(j) * -1.0)
            length = CLAW_LEN - abs(j) * 2
            for i in range(length):
                t = i - length / 2
                p = c + off + d * t + n * (bend * t * t)
                cv.dk(p.x, p.y, K_DEEP if 1 < i < length - 2 else K_DARK)
                if 2 < i < length - 3:
                    cv.dk(p.x + n.x, p.y + n.y, K_LIGHT)
                if i % 2 == 0:
                    cv.px(p.x - n.x, p.y - n.y + 1, lc, A_RIM)
        return self._end("claw", cv)

    def _dust_ring(self, cv, rng, x, y, r, width, k, density=0.45):
        """Troðinn hringur (dithered): þrýstibylgja sem bældi gólfið, engin skörp lína."""
        n = int(math.tau * r * width * density)
        for _ in range(n):
            a = rng.uniform(0, math.tau)
            d = r + rng.uniform(-width / 2, width / 2)
            cv.dk(x + math.cos(a) * d, y + math.sin(a) * d, k)

    def stomp(self, pos):
        """Stapp Grýlu: bæld miðja, brotnar hringsprungur (stuttir bogar) og troðnir
        hringir, geislasprungur sem skera hringina."""
        x, y = float(pos[0]), float(pos[1])
        cv, rng = self._box("stomp", x, y, BOUND["stomp"])
        if cv is None:
            return False
        for r in STOMP_RINGS:
            self._dust_ring(cv, rng, x, y, r, 5, K_FAINT)
        self._blot(cv, rng, x, y, 8, K_LIGHT, lumps=4)
        self._blot(cv, rng, x, y, 4, K_SOOT, lumps=3)
        for r in STOMP_RINGS:
            self._arc(cv, rng, x, y, r, K_DARK, arcs=5, span=(0.25, 0.55))
        for i in range(STOMP_RADIALS):
            a = math.tau * i / STOMP_RADIALS + rng.uniform(-0.25, 0.25)
            r0 = rng.choice((4, STOMP_RINGS[0] - 4))
            self._crack(cv, rng, x + math.cos(a) * r0, y + math.sin(a) * r0, a,
                        rng.uniform(10, 18), k=K_DARK, thick=0.3, branch=False)
        return self._end("stomp", cv)

    def wave(self, pos):
        """Bylgja Hurðaskellis: troðinn hringur og stuttar geislasprungur frá miðju."""
        x, y = float(pos[0]), float(pos[1])
        cv, rng = self._box("wave", x, y, BOUND["wave"])
        if cv is None:
            return False
        self._dust_ring(cv, rng, x, y, WAVE_RING, 4, K_LIGHT)
        self._blot(cv, rng, x, y, 4, K_LIGHT, lumps=3)
        a0 = rng.uniform(0, math.tau)
        for i in range(WAVE_RADIALS):
            a = a0 + math.tau * i / WAVE_RADIALS + rng.uniform(-0.3, 0.3)
            self._crack(cv, rng, x + math.cos(a) * 3, y + math.sin(a) * 3, a,
                        rng.uniform(8, 16), k=K_DARK, thick=0.4, branch=False)
        return self._end("wave", cv)

    # ── áhlaup (eftirlit í update) ──
    @staticmethod
    def _charger(e):
        """Lykill þess sem æðir (natttroll / nykur) ef hann er í áhlaupi, annars None."""
        if getattr(e, "dead", False):
            return None
        bid = getattr(e, "boss_id", None)
        if bid == "natttroll":
            if getattr(e, "pattern", None) == "charge" and e.fsm.state == "active":
                return bid
            return None
        if getattr(e, "enemy_id", None) == "nykur" and e.fsm.state == "charge":
            return "nykur"
        return None

    def _watch_charges(self):
        run = self.run
        charges = self._charges
        for e in run.enemies:
            if getattr(e, "source_id", None) not in CHARGE_WIDTH and not charges:
                continue
            key = self._charger(e)
            st = charges.get(id(e))
            if key is not None:
                if st is None or st[0] is not e:
                    charges[id(e)] = (e, Vector2(e.pos), key)
            elif st is not None and st[0] is e:
                del charges[id(e)]
                self.streak(st[1], e.pos, st[2])
        if charges:
            alive = {id(e) for e in run.enemies}
            for k in [k for k, st in charges.items() if k not in alive]:
                e, p0, key = charges.pop(k)
                self.streak(p0, e.pos, key)

    def streak(self, p0, p1, who):
        """Rákir eftir áhlaup: djúpar rásir með ljósri brún og troðnu belti á milli."""
        p0, p1 = Vector2(p0), Vector2(p1)
        seg = p1 - p0
        L = seg.length()
        if L < 4:
            return False
        width = CHARGE_WIDTH.get(who, 18)
        pad = width / 2 + BOUND["streak_pad"]
        cv, rng = self._begin("streak", min(p0.x, p1.x) - pad, min(p0.y, p1.y) - pad,
                              max(p0.x, p1.x) + pad, max(p0.y, p1.y) + pad)
        if cv is None:
            return False
        d = seg / L
        n = Vector2(-d.y, d.x)
        lc = self.colors["light"]
        lanes = CHARGE_LANES.get(who, (-0.3, 0.3))
        span = (max(lanes) - min(lanes)) * width
        for i in range(int(L)):         # troðið belti: dauft, dithered
            taper = min(i, L - i) / CHARGE_END_TAPER
            for _ in range(int(span * 0.25)):
                if taper < 1 and rng.random() > taper:
                    continue
                o = rng.uniform(min(lanes), max(lanes)) * width
                p = p0 + d * i + n * o
                cv.dk(p.x, p.y, K_FAINT)
        for lane in lanes:
            off = lane * width
            jit = 0.0
            gap = 0
            outer = 1 if lane >= 0 else -1
            for i in range(int(L)):
                if i % 6 == 0:
                    jit = max(-1.5, min(1.5, jit + rng.uniform(-0.8, 0.8)))
                taper = min(i, L - i) / CHARGE_END_TAPER
                if gap > 0:
                    gap -= 1
                    continue
                if rng.random() < 0.025:
                    gap = rng.randint(2, 6)
                    continue
                if taper < 1 and rng.random() > taper:
                    continue
                p = p0 + d * i + n * (off + jit)
                cv.dk(p.x, p.y, K_DARK)
                if who == "natttroll" and taper >= 1:
                    cv.dk(p.x - n.x * outer, p.y - n.y * outer, K_SOOT)
                if rng.random() < 0.6:
                    q = p + n * outer
                    cv.px(q.x, q.y, lc, A_RIM)
        for _ in range(int(L // 20)):           # mulningur meðfram
            t = rng.uniform(0.05, 0.98)
            o = rng.uniform(-0.6, 0.6) * width
            p = p0 + seg * t + n * o
            self._pebble(cv, p.x, p.y)
        return self._end(f"streak_{who}", cv)

    # ── spor Sunnu (eftirlit í update) ──
    def _on_dash_used(self, pos=None, **_):
        if pos is not None and self.active:
            self._dash_from = Vector2(pos)

    def _watch_steps(self):
        p = self.run.player
        if p is None:
            return
        pos = p.pos
        last = self._last_pos
        if last is None:
            self._last_pos = Vector2(pos)
            self._step_from = Vector2(pos)
            return
        state = p.state
        if state == "dash" or p.dead:
            self._last_pos.update(pos)
            self._step_from = Vector2(pos)
            self._acc = 0.0
            return
        if self._dash_from is not None:
            start, self._dash_from = self._dash_from, None
            if self.biome_index == SNOW_BIOME:
                self.dash_streak(start, pos)
            self._step_from = Vector2(pos)
            self._last_pos.update(pos)
            self._acc = 0.0
            return
        dx, dy = pos.x - last.x, pos.y - last.y
        moved = math.hypot(dx, dy)
        if moved <= 1e-6:
            return
        last.update(pos)
        if moved > TELEPORT_PX or state not in ("move", "attack"):
            self._step_from = Vector2(pos)
            self._acc = 0.0
            return
        self._acc += moved
        if self._acc < STEP_PX:
            return
        self._acc -= STEP_PX
        d = Vector2(pos) - self._step_from
        self._step_from = Vector2(pos)
        if d.length_squared() <= 1e-9:
            return
        self._side = -self._side
        self.footprint(pos, d, self._side)

    def footprint(self, pos, direction, side):
        """Eitt spor (vinstri eða hægri) í göngustefnu. Í Íshellum alltaf (ekki á svelli);
        annars aðeins dauf sótspor fyrstu SOOT_STEPS skrefin eftir sót eða ösku."""
        if not self.active:
            return False
        d = Vector2(direction)
        d.normalize_ip()
        n = Vector2(-d.y, d.x)
        x = pos[0] + n.x * FOOT_SPREAD * side
        y = pos[1] + FOOT_DY + n.y * FOOT_SPREAD * side
        floor = self._floor
        tx, ty = int(x // TILE), int(y // TILE)
        if not (0 <= tx < floor.w and 0 <= ty < floor.h) or floor.tiles[ty][tx] != T_FLOOR:
            return False                # aldrei á svelli, dyrum eða hættu
        if self.biome_index == SNOW_BIOME:
            kind, k = "step", K_SNOW
        else:
            if self._in_soot(pos[0], pos[1] + FOOT_DY):
                self._soot_left = SOOT_STEPS
                return False            # í sótinu sjálfu sést sporið ekki
            if self._soot_left <= 0:
                return False
            self._soot_left -= 1
            kind, k = "soot_step", K_SOOT_STEP[SOOT_STEPS - 1 - self._soot_left]
        cv, rng = self._box(kind, x, y, BOUND["step"])
        if cv is None:
            return False
        # Sporið í hnitum göngunnar (u fram, v til hliðar): tá og hæll með bili á milli,
        # snjór sem ýttist fram fyrir tána.
        ix, iy = int(x), int(y)
        if kind == "step":
            # P24b: djúpt spor í snjó: blágrár skuggi í tá og skýrum hæl (bil á milli),
            # ljós brún (snjór sem ýttist upp) fyrir framan tána, aftan við hælinn og
            # meðfram útjaðrinum, svo slóðin lesist sem slóð en ekki hrím.
            fc = self.colors["frost"]

            def at(u, v):
                return round(x + d.x * u + n.x * v), round(y + d.y * u + n.y * v)
            for u, v in SNOW_RIM:
                cv.px(*at(u, v * side), fc, A_SNOW_RIM)
            for u, v, deep in SNOW_CELLS:
                px, py = at(u, v * side)
                cv.dk(px, py, K_SNOW_DEEP if deep else K_SNOW)
                cv.px(px, py, SNOW_SHADOW, A_SNOW_SHADOW if deep else A_SNOW_SHADOW // 2)
        else:
            heel_k = 1.0 - (1.0 - k) * 0.7
            for u, v, kk in FOOT_CELLS:
                px = x + d.x * u + n.x * v
                py = y + d.y * u + n.y * v
                cv.dk(round(px), round(py), k if kk else heel_k)
        if not self._end(kind, cv):
            return False
        self.prints.append((ix, iy, side))
        return True

    def _in_soot(self, x, y):
        for sx, sy, r in self.soot_spots:
            if (x - sx) ** 2 + (y - sy) ** 2 <= r * r:
                return True
        return False

    def dash_streak(self, p0, p1):
        """Rák eftir Dash í snjónum: tvær daufar brautir og hrímflísar meðfram."""
        p0 = Vector2(p0[0], p0[1] + FOOT_DY)
        p1 = Vector2(p1[0], p1[1] + FOOT_DY)
        seg = p1 - p0
        L = seg.length()
        if L < 4:
            return False
        pad = BOUND["streak_pad"]
        cv, rng = self._begin("dash", min(p0.x, p1.x) - pad, min(p0.y, p1.y) - pad,
                              max(p0.x, p1.x) + pad, max(p0.y, p1.y) + pad)
        if cv is None:
            return False
        d = seg / L
        n = Vector2(-d.y, d.x)
        fc = self.colors["frost"]
        for i in range(int(L)):
            taper = min(i, L - i) / CHARGE_END_TAPER
            if taper < 1 and rng.random() > taper:
                continue
            p = p0 + d * i
            for lane in (-1, 1):
                if rng.random() < 0.85:
                    cv.dk(p.x + n.x * lane, p.y + n.y * lane, DASH_K)
            if rng.random() < 0.25:
                o = rng.choice((-2, 2))
                cv.px(p.x + n.x * o, p.y + n.y * o, fc, A_DASH_FROST)
        return self._end("dash", cv)

    # ── skref ──
    def update(self, dt):
        if not self.active:
            return
        self._watch_attacks()
        self._watch_charges()
        self._watch_steps()


ADDON = DecalsAddon
