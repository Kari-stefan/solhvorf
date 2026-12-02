"""LightMap: ljós, sjónlínumaski og lag 2 (kafli 15, „Tiles, ljós og lög“).

Lightmap er Surface í stærð sýnarinnar (640 × 360), fyllt með ambient biome;
fyrir hvert ljós er geislamynd lögð ofan á með BLEND_RGB_ADD. Styrkur fellur
sem (1 − (d / r)²)^1.6. Síðan sjónlínumaskinn: tiles í sjónlínu halda sínu,
tiles utan sjónlínu fá hálft ambient ef þau hafa sést, annars svart. Loks er
lightmap margfaldað yfir heiminn með BLEND_RGB_MULT.

`is_lit(pos)` (kafli 8): punktur sem er innan radíuss frá ljósi og í sjónlínu
frá því. Það virkar án þess að neitt sé teiknað.

Áfangi 2 · P30 (mjúkt myrkur; aðeins teikning, rökfræðin er óbreytt):
- Maskarnir (1 px á tile) eru mýktir í rúmi: skalaðir í 4 px reiti, 3 × 3 reita
  box og svo skalaðir mjúkt (línulega) upp í heimspixla. Miðja hvers tile (pixlar
  6–10) heldur nákvæmlega sínu gildi; brúnin er halli yfir um 12 px og horn rúnnast.
  Sýnilegi og séði maskinn fá sama kjarna, svo summan helst á mörkum þeirra.
- Í tíma: eftir að `update(dt)` hefur verið kallað renna maskarnir úr gamla
  ástandinu í það nýja á SOFTLIGHT["fade_ms"]; án þess (og fyrsta sjónlína, ný hæð,
  eftir clear_visibility eða snap=True) tekur set_visibility gildi strax.
- Með fjarlægð (valfrjálst, `set_sight`): ambient sýnilegra tiles fer úr fullu
  (innan sight_full × radíus) niður í hálft við sjónradíusinn, svo sýnilegt og séð
  renni saman þar og enginn hringur fylgi Sunnu.

v3 · V14 (sléttir skuggar; aðeins teikning, rökfræðin er óbreytt):
- Tvær leiðir: `LightMap(shadows=None)` → DEFAULT_SHADOWS = "geo". `shadow_mode` er valda
  leiðin og `last_mode` sú sem síðasta `render` teiknaði. "tile" er varaleiðin: teikning
  P30 óbreytt. Í "geo" kemur sýnilegi maskinn úr render/geo_light.py (skuggar frá
  veggjalínum frá auganu, `set_eye`) og minnið úr könnunarminni í pixlum; tile-maskarnir
  eru áfram reiknaðir (varaleiðin, harða klippingin og `fading` nota þá). Með sjónlínu en
  án auga kastar `render` RuntimeError: engin þögul varaleið.
"""

import math

import pygame

from ..config import SOFTLIGHT, TILE, VIEW
from .geo_light import GeoShadows

BLACK = (0, 0, 0)
WHITE = (255, 255, 255)

# ── V14: leiðir skugganna ──
SHADOW_MODES = ("geo", "tile")
DEFAULT_SHADOWS = "geo"             # leikurinn, headless, --smoke, --scenes og --benchmark
NO_EYE_ERROR = "geo-skuggar þurfa set_eye(); varaleiðin er LightMap(shadows='tile')"
SIGHT_DISC_PAD = TILE // 2          # skífan nær hálft tile út fyrir sjónradíusinn: Fov
                                    # telur tile sýnilegt ef MIÐJA þess er innan radíussins

# ── Fastar úr kafla 15, ekki í config.py ──
FALLOFF_EXP = 1.6                   # styrkur = (1 − (d / r)²)^1.6
SEEN_AMBIENT_FRACTION = 0.5         # tiles sem hafa sést: hálft ambient

# Ljós sem telja í is_lit; "crack" og "rune" eru aðeins útlit.
LIT_KINDS = ("lamp", "brazier", "flare", "projectile")

# Grunnmynd geisla: teiknuð einu sinni per lit með sammiðja hringjum og svo
# skölluð í þann radíus sem þarf (útfærsluatriði, ekki spilunartala).
BASE_RADIUS = 128
BASE_CACHE_MAX = 32                 # fjöldi grunnmynda (ein á lit) í cache
RADIAL_CACHE_MAX = 512              # fjöldi skalaðra mynda í cache
CLIPPED_CACHE_MAX = 128             # fjöldi klipptra mynda (kyrrstæð ljós)

# ── P30: mjúki maskinn ──
CELL = SOFTLIGHT["cell_px"]         # px á reit (4): TILE // CELL reitir á tile
SUB = TILE // CELL                  # reitir á tile (4)
CELL_SHIFT = CELL // 2              # pixill x í mjúku myndinni = heimspixill x + 2
THIRD = (85, 85, 85)                # 255 / 3: þrír hlutar leggjast saman í 255
INNER_CUT = (127, 127, 127)         # soft_visibility_inner: 2 × (mjúkt − 127)
KNOWN_CUT = (64, 64, 64)            # þekkta svæðið: 4/3 × (mjúkt − 64): nær mest 2 px út
SIGHT_RING_CACHE_MAX = 4            # gráar fjarlægðarmyndir (ein á radíus)


def falloff(d, r):
    """Styrkur geisla í fjarlægð d frá ljósi með radíus r (0..1)."""
    if r <= 0 or d >= r:
        return 0.0
    return (1.0 - (d / r) ** 2) ** FALLOFF_EXP


def sight_falloff(d, r, full=SOFTLIGHT["sight_full"]):
    """Hlutur ambient umfram hálft í fjarlægð d frá Sunnu (1 innan full × r, 0 við r)."""
    if r <= 0 or d >= r:
        return 0.0
    inner = full * r
    if d <= inner:
        return 1.0
    x = (d - inner) / (r - inner)
    return 1.0 - x * x * (3.0 - 2.0 * x)


def _view_tiles(view):
    # Fjöldi tiles sem sýnin getur snert (+1 vegna hliðrunar sem er ekki deilanleg með TILE)
    return (math.ceil(view[0] / TILE) + 1, math.ceil(view[1] / TILE) + 1)


def soft_size(tiles_w, tiles_h):
    """Stærð mjúku myndarinnar fyrir glugga sem er tiles_w × tiles_h tiles."""
    return (CELL * (tiles_w * SUB - 1), CELL * (tiles_h * SUB - 1))


class SoftBuffers:
    """Fletir sem mýking glugga af tiles þarf (búnir til einu sinni og endurnýttir)."""

    def __init__(self, tiles_w, tiles_h):
        self.tiles = (tiles_w, tiles_h)
        mid = (tiles_w * SUB, tiles_h * SUB)
        self.window = pygame.Surface(self.tiles)
        self.mid = pygame.Surface(mid)
        self.tmp = pygame.Surface(mid)

    def soften(self, out):
        """self.window (1 px á tile) -> out (soft_size): nearest í reiti, 3 × 3 box
        (sama kjarni á alla maska) og línuleg skölun upp. Reitur c fellur á pixil
        CELL × c í out, sem er heimspixill CELL × c + CELL_SHIFT miðað við gluggann."""
        mid, tmp = self.mid, self.tmp
        pygame.transform.scale(self.window, mid.get_size(), mid)
        add, mult = pygame.BLEND_RGB_ADD, pygame.BLEND_RGB_MULT
        mid.fill(THIRD, special_flags=mult)
        tmp.blit(mid, (0, 0))
        tmp.blit(mid, (-1, 0), special_flags=add)
        tmp.blit(mid, (1, 0), special_flags=add)
        tmp.fill(THIRD, special_flags=mult)
        mid.blit(tmp, (0, 0))
        mid.blit(tmp, (0, -1), special_flags=add)
        mid.blit(tmp, (0, 1), special_flags=add)
        pygame.transform.smoothscale(mid, out.get_size(), out)
        return out


class Light:
    __slots__ = ("x", "y", "radius", "color", "kind", "tiles")

    def __init__(self, pos, radius, color, kind, tiles):
        self.x = float(pos[0])
        self.y = float(pos[1])
        self.radius = float(radius)
        self.color = tuple(int(c) for c in color[:3])
        self.kind = kind
        self.tiles = tiles


class LightMap:
    def __init__(self, view=VIEW, shadows=None):
        self.view = tuple(view)
        mode = DEFAULT_SHADOWS if shadows is None else shadows
        if mode not in SHADOW_MODES:
            raise ValueError(f"óþekkt skuggaleið: {mode!r}")
        self.shadow_mode = mode         # V14: "geo" (sjálfgefið) eða "tile" (varaleiðin)
        self.last_mode = None           # leiðin sem síðasta render teiknaði
        self._eye = None                # set_eye: heimshnit augans (geo)
        self._geo = GeoShadows(self.view) if mode == "geo" else None
        self._vis_ver = 0               # hækkar við hvert set_visibility
        self._clipped_geo = {}          # (radíus, litur, x, y) -> (tiles, veggir, Surface)
        self._geo_inner = pygame.Surface(self.view) if mode == "geo" else None
        self.surface = pygame.Surface(self.view)
        self.ambient = BLACK
        self.lights = []

        # Sjónlínumaskar, 1 px á tile (floor.w × floor.h). _vis_mask/_seen_mask eru
        # markmiðið (síðasta set_visibility); _cur_* það sem er teiknað (rennur að
        # markmiðinu á fade_ms) og _from_* staðan þegar sjónlínan breyttist síðast.
        self._vis_mask = None
        self._seen_mask = None          # hefur sést en er utan sjónlínu
        self._vis_ref = None            # mengið sem vis_mask var byggður úr
        self.floor = None
        self._tile_bufs = None          # (stærð, {nafn: Surface}) endurnýtt milli hæða
        self._cur_vis = self._cur_seen = None
        self._from_vis = self._from_seen = None
        self._fade_t = 1.0
        self._timed = False             # update(dt) hefur verið kallað
        self._mask_ver = 0              # hækkar þegar _cur_* breytist
        self._known_ver = 0             # hækkar þegar séð ∪ sýnilegt (markmiðið) breytist
        self._seen_obj = None
        self._seen_len = -1

        vt = _view_tiles(self.view)
        self._soft = SoftBuffers(vt[0] + 2, vt[1] + 2)      # 1 tile spássía allan hringinn
        size = soft_size(vt[0] + 2, vt[1] + 2)
        self._soft_vis = pygame.Surface(size)
        self._soft_seen = pygame.Surface(size)
        self._soft_known = pygame.Surface(size)
        self._soft_inner = pygame.Surface(size)
        self._soft_tmp = pygame.Surface(size)
        self._soft_hard = pygame.Surface(((vt[0] + 2) * TILE, (vt[1] + 2) * TILE))
        self._vis_key = None
        self._seen_key = None
        self._inner_key = None
        self._known_key = None

        # Dofnun með fjarlægð (set_sight): miðja, radíus og vægi (0 = engin dofnun).
        self._sight_pos = None
        self._sight_r = 0
        self._sight_w = 0.0
        self._sight_target = 0.0
        self._rings = {}                # radíus -> grá fjarlægðarmynd (255 = fullt ambient)
        self._ring_tint = None          # litaða myndin sem er lögð við
        self._ring_key = None

        self._bases = {}                # litur -> grunnmynd
        self._radial = {}               # (radíus, litur) -> Surface
        self._clipped = {}              # (radíus, litur, x, y) -> (tiles, Surface)

    # ── Sjónlína ──────────────────────────────────
    def _tile_surfaces(self, size):
        bufs = self._tile_bufs
        if bufs is None or bufs[0] != size:
            names = ("vis", "seen", "cur_vis", "cur_seen", "from_vis", "from_seen", "tmp")
            bufs = (size, {n: pygame.Surface(size) for n in names})
            self._tile_bufs = bufs
        return bufs[1]

    def set_visibility(self, floor, visible, seen, snap=False):
        """Endurbyggir maskana; kallað aðeins þegar sjónlína breytist. Eftir update(dt)
        renna maskarnir í nýja ástandið á fade_ms nema snap=True, fyrsta sjónlína eða
        ný hæð (þá strax, eins og án update)."""
        size = (floor.w, floor.h)
        fresh = (self._vis_mask is None or self.floor is not floor
                 or self._vis_mask.get_size() != size)
        bufs = self._tile_surfaces(size)
        snap = snap or fresh or not self._timed
        if fresh or seen is not self._seen_obj or len(seen) != self._seen_len:
            self._known_ver += 1            # ný tiles hafa sést: þekkta svæðið breytist
        self._seen_obj, self._seen_len = seen, len(seen)
        if not snap:
            # Gamla ástandið (eins og það er teiknað núna) er upphaf dofnunarinnar.
            bufs["from_vis"].blit(self._cur_vis, (0, 0))
            bufs["from_seen"].blit(self._cur_seen, (0, 0))
        vis, seen_mask = bufs["vis"], bufs["seen"]
        vis.fill(BLACK)
        seen_mask.fill(BLACK)
        w, h = size
        set_seen = seen_mask.set_at
        for tx, ty in seen:
            if 0 <= tx < w and 0 <= ty < h and (tx, ty) not in visible:
                set_seen((tx, ty), WHITE)
        set_vis = vis.set_at
        for tx, ty in visible:
            if 0 <= tx < w and 0 <= ty < h:
                set_vis((tx, ty), WHITE)
        self._vis_mask, self._seen_mask = vis, seen_mask
        self._cur_vis, self._cur_seen = bufs["cur_vis"], bufs["cur_seen"]
        self._from_vis, self._from_seen = bufs["from_vis"], bufs["from_seen"]
        self._vis_ref = visible
        self.floor = floor
        if snap:
            self._fade_t = 1.0
        else:
            self._fade_t = 0.0
        self._blend()
        self._vis_ver += 1
        geo = self._geo
        if geo is not None:
            # V14: geo-maskinn breytist strax (engin dofnun); ný hæð tæmir minnið.
            if fresh or geo.floor is not floor:
                geo.set_floor(floor)
            geo.set_visibility(visible, seen)

    def set_eye(self, pos):
        """V14: auga sjónlínunnar (heimshnit, staða Sunnu sem er teiknuð). None: ekkert."""
        self._eye = None if pos is None else (float(pos[0]), float(pos[1]))

    def clear_visibility(self):
        if self._geo is not None:
            self._geo.clear()           # V14: könnunarminnið tæmt (ný hæð)
        self._vis_mask = None
        self._seen_mask = None
        self._vis_ref = None
        self.floor = None
        self._cur_vis = self._cur_seen = None
        self._from_vis = self._from_seen = None
        self._fade_t = 1.0
        self._vis_key = self._seen_key = self._inner_key = self._known_key = None
        self._seen_obj, self._seen_len = None, -1
        self._mask_ver += 1
        self._known_ver += 1

    @property
    def has_visibility(self):
        return self._vis_mask is not None

    @property
    def fading(self):
        return self._vis_mask is not None and self._fade_t < 1.0

    def update(self, dt):
        """Færir dofnun sjónlínunnar (og fjarlægðarinnar) fram um dt sekúndur
        (óskalaður tími). Eftir fyrsta kallið renna nýjar sjónlínur mjúklega."""
        self._timed = True
        ms = dt * 1000.0
        if self._vis_mask is not None and self._fade_t < 1.0:
            self._fade_t = min(1.0, self._fade_t + ms / max(1.0, SOFTLIGHT["fade_ms"]))
            self._blend()
        if self._sight_w != self._sight_target:
            step = ms / max(1.0, SOFTLIGHT["sight_fade_ms"])
            if self._sight_w < self._sight_target:
                self._sight_w = min(self._sight_target, self._sight_w + step)
            else:
                self._sight_w = max(self._sight_target, self._sight_w - step)

    def _blend(self):
        """_cur = _from × (1 − t) + markmið × t (t með mjúkri byrjun og enda)."""
        t = self._fade_t
        self._mask_ver += 1
        if t >= 1.0:
            self._cur_vis.blit(self._vis_mask, (0, 0))
            self._cur_seen.blit(self._seen_mask, (0, 0))
            return
        e = t * t * (3.0 - 2.0 * t)
        b = int(round(255 * e))
        a = 255 - b
        tmp = self._tile_bufs[1]["tmp"]
        mult, add = pygame.BLEND_RGB_MULT, pygame.BLEND_RGB_ADD
        for cur, frm, to in ((self._cur_vis, self._from_vis, self._vis_mask),
                             (self._cur_seen, self._from_seen, self._seen_mask)):
            cur.blit(frm, (0, 0))
            cur.fill((a, a, a), special_flags=mult)
            tmp.blit(to, (0, 0))
            tmp.fill((b, b, b), special_flags=mult)
            cur.blit(tmp, (0, 0), special_flags=add)

    # ── Dofnun með fjarlægð ────────────────────────
    def set_sight(self, pos, radius):
        """Miðja (heimshnit, staða Sunnu) og radíus (px) sjónar. radius=None: engin
        dofnun (Boss-salur, og sjálfgefið). Án update(dt) tekur breytingin gildi strax."""
        if pos is None or not radius:
            self._sight_target = 0.0
        else:
            self._sight_pos = (float(pos[0]), float(pos[1]))
            self._sight_r = int(round(radius))
            self._sight_target = 1.0
        if not self._timed:
            self._sight_w = self._sight_target

    def _ring(self, r):
        ring = self._rings.get(r)
        if ring is None:
            if len(self._rings) >= SIGHT_RING_CACHE_MAX:
                self._rings.clear()
            ring = pygame.Surface((2 * r, 2 * r))
            ring.fill(BLACK)
            for rr in range(r, 0, -1):
                v = int(round(255 * sight_falloff(rr - 0.5, r)))
                if v:
                    pygame.draw.circle(ring, (v, v, v), (r, r), rr)
            self._rings[r] = ring
        return ring

    def _sight_layer(self, half, w):
        """Litaða fjarlægðarmyndin: (ambient − hálft) × fjarlægðarhlutur × w."""
        r = self._sight_r
        diff = tuple(int(round((a - h) * w)) for a, h in zip(self.ambient, half))
        key = (r, diff)
        tint = self._ring_tint
        if tint is None or tint.get_width() != 2 * r:
            tint = self._ring_tint = pygame.Surface((2 * r, 2 * r))
            self._ring_key = None
        if self._ring_key != key:
            tint.blit(self._ring(r), (0, 0))
            tint.fill(diff, special_flags=pygame.BLEND_RGB_MULT)
            self._ring_key = key
        return tint, diff

    # ── Ljósalisti ────────────────────────────────
    def begin(self, ambient):
        self.ambient = tuple(int(c) for c in ambient[:3])
        self.lights = []

    def add_light(self, pos, radius, color, kind="lamp", tiles=None):
        light = Light(pos, radius, color, kind, tiles)
        self.lights.append(light)
        return light

    def is_lit(self, pos, kinds=LIT_KINDS):
        px, py = float(pos[0]), float(pos[1])
        tile = (int(px // TILE), int(py // TILE))
        for light in self.lights:
            if light.kind not in kinds:
                continue
            dx, dy = px - light.x, py - light.y
            if dx * dx + dy * dy > light.radius * light.radius:
                continue
            if light.tiles is None or tile in light.tiles:
                return True
        return False

    # ── Geislamyndir ──────────────────────────────
    def _base(self, color):
        base = self._bases.get(color)
        if base is None:
            while len(self._bases) >= BASE_CACHE_MAX:    # V50: elsta fer fyrst
                self._bases.pop(next(iter(self._bases)))
            size = 2 * BASE_RADIUS
            base = pygame.Surface((size, size))
            base.fill(BLACK)
            c = (BASE_RADIUS, BASE_RADIUS)
            for ring in range(BASE_RADIUS, 0, -1):
                f = falloff(ring - 0.5, BASE_RADIUS)
                col = tuple(int(round(ch * f)) for ch in color)
                pygame.draw.circle(base, col, c, ring)
            self._bases[color] = base
        return base

    def radial(self, radius, color):
        """Geislamynd (2r × 2r) í cache eftir (radíus, litur); radíus í heilum px."""
        r = max(1, int(round(radius)))
        color = tuple(int(ch) for ch in color[:3])
        key = (r, color)
        img = self._radial.get(key)
        if img is None:
            while len(self._radial) >= RADIAL_CACHE_MAX:  # V50: elsta fer fyrst
                self._radial.pop(next(iter(self._radial)))
            img = pygame.transform.smoothscale(self._base(color), (2 * r, 2 * r))
            self._radial[key] = img
        return img

    def _clipped_image(self, light, r):
        """Geislamynd klippt við light.tiles (tile utan mengisins svört), með mjúkri
        brún (sama mýking og sjónlínumaskinn: miðja hvers tile helst nákvæm)."""
        rx, ry = int(round(light.x)), int(round(light.y))
        key = (r, light.color, rx, ry)
        entry = self._clipped.get(key)
        if entry is not None and entry[0] is light.tiles:
            return entry[1]
        img = self.radial(r, light.color).copy()
        left, top = rx - r, ry - r
        # Tiles sem myndin snertir, með 1 tile spássíu (mýkingin nær inn í næsta tile).
        tx0, ty0 = left // TILE - 1, top // TILE - 1
        tx1, ty1 = (rx + r) // TILE + 1, (ry + r) // TILE + 1
        nw, nh = tx1 - tx0 + 1, ty1 - ty0 + 1
        soft = SoftBuffers(nw, nh)
        small = soft.window
        small.fill(BLACK)
        tiles = light.tiles
        for ty in range(ty0, ty1 + 1):
            for tx in range(tx0, tx1 + 1):
                if (tx, ty) in tiles:
                    small.set_at((tx - tx0, ty - ty0), WHITE)
        smooth = soft.soften(pygame.Surface(soft_size(nw, nh)))
        mask = pygame.Surface(img.get_size())
        mask.fill(BLACK)
        mask.blit(smooth, (tx0 * TILE + CELL_SHIFT - left, ty0 * TILE + CELL_SHIFT - top))
        img.blit(mask, (0, 0), special_flags=pygame.BLEND_RGB_MULT)
        if len(self._clipped) >= CLIPPED_CACHE_MAX:
            self._clipped.clear()
        self._clipped[key] = (tiles, img)       # tilvísun í mengið fylgir færslunni
        return img

    # ── Mjúkir maskar ─────────────────────────────
    def _fill_window(self, mask, tx0, ty0):
        window = self._soft.window
        window.fill(BLACK)
        window.blit(mask, (1 - tx0, 1 - ty0))

    def _soften_mask(self, mask, tx0, ty0, out):
        """Sker út glugga masks (1 tile spássía) og mýkir hann í out."""
        self._fill_window(mask, tx0, ty0)
        return self._soft.soften(out)

    def _soft_pos(self, ox, oy):
        tx0, ty0 = ox // TILE, oy // TILE
        return tx0, ty0, ((tx0 - 1) * TILE + CELL_SHIFT - ox,
                          (ty0 - 1) * TILE + CELL_SHIFT - oy)

    def soft_visibility(self, offset):
        """Mjúki sjónlínumaskinn (hvítt = í sjónlínu) og staðan sem hann er blittaður á
        í sýninni (lightmap og viðbætur nota sama maskann). None án sjónlínu.
        Endurbyggður aðeins þegar sjónlína, dofnun eða tile-hliðrun breytist."""
        if self._vis_mask is None:
            return None
        ox, oy = int(offset[0]), int(offset[1])
        tx0, ty0, pos = self._soft_pos(ox, oy)
        key = (tx0, ty0, self._mask_ver)
        if self._vis_key != key:
            self._soften_mask(self._cur_vis, tx0, ty0, self._soft_vis)
            self._vis_key = key
        return self._soft_vis, pos

    def soft_visibility_inner(self, offset):
        """Mjúkur maski sem er núll utan sýnilegra tiles: hallinn liggur allur INNAN
        sjónlínunnar (frá brún tile inn að miðju þess). Fyrir glóandi áhrif sem mega
        ekki ná út fyrir sjónlínuna (viðbætur). Sama skyndiminni og soft_visibility.

        V14, "geo": sýnilegi geo-maskinn × harði tile-maskinn sýnilegra tiles (í stærð
        sýnarinnar, blittaður í (0, 0)): ekkert utan sýnilegra tiles."""
        if self.shadow_mode == "geo":
            return self._geo_visibility_inner(offset)
        got = self.soft_visibility(offset)
        if got is None:
            return None
        key = self._vis_key
        if self._inner_key != key:
            # 2 × max(0, mjúkt − 127): hálfgildið á brún tile verður 0, miðjan 255.
            inner, tmp, hard = self._soft_inner, self._soft_tmp, self._soft_hard
            inner.blit(self._soft_vis, (0, 0))
            inner.fill(INNER_CUT, special_flags=pygame.BLEND_RGB_SUB)
            tmp.blit(inner, (0, 0))
            inner.blit(tmp, (0, 0), special_flags=pygame.BLEND_RGB_ADD)
            # Harði maskinn (nearest) á sömu hnitum: ekkert utan sýnilegra tiles.
            self._fill_window(self._cur_vis, key[0], key[1])
            pygame.transform.scale(self._soft.window, hard.get_size(), hard)
            inner.blit(hard, (-CELL_SHIFT, -CELL_SHIFT), special_flags=pygame.BLEND_RGB_MULT)
            self._inner_key = key
        return self._soft_inner, got[1]

    def _soft_known_inner(self, ox, oy):
        """Þekkt svæði (sýnilegt ∪ séð), mýkt að mestu INN á við: óséð tile haldast
        svört nema mest 2 px við brún sína og hallinn liggur annars innan þekktu tiles
        (miðjan helst 255).
        Byggt úr markmiðinu (þekkta svæðið stækkar aðeins innan hæðar), svo dofnunin í
        tíma kemur öll úr sýnilega og séða maskanum."""
        tx0, ty0, pos = self._soft_pos(ox, oy)
        key = (tx0, ty0, self._known_ver)
        if self._known_key != key:
            self._fill_window(self._vis_mask, tx0, ty0)
            self._soft.window.blit(self._seen_mask, (1 - tx0, 1 - ty0),
                                   special_flags=pygame.BLEND_RGB_ADD)
            known, tmp = self._soft_known, self._soft_tmp
            self._soft.soften(known)
            known.fill(KNOWN_CUT, special_flags=pygame.BLEND_RGB_SUB)
            tmp.blit(known, (0, 0))
            tmp.fill(THIRD, special_flags=pygame.BLEND_RGB_MULT)
            known.blit(tmp, (0, 0), special_flags=pygame.BLEND_RGB_ADD)
            self._known_key = key
        return self._soft_known, pos

    def _soft_seen_tinted(self, ox, oy, half):
        tx0, ty0, pos = self._soft_pos(ox, oy)
        key = (tx0, ty0, self._mask_ver, half)
        if self._seen_key != key:
            out = self._soften_mask(self._cur_seen, tx0, ty0, self._soft_seen)
            out.fill(half, special_flags=pygame.BLEND_RGB_MULT)
            self._seen_key = key
        return self._soft_seen, pos

    # ── V14: geo-leiðin ───────────────────────────
    def _clipped_image_geo(self, light, r):
        """Geislamynd klippt með skuggum frá ljósinu sjálfu (sama aðferð og sjónlínan frá
        auganu, gerð einu sinni og geymd eins og _clipped_image). Byggð upp á nýtt ef
        light.tiles er nýr hlutur eða veggirnir breytast (hlið opnast eða lokast)."""
        geo = self._geo
        walls = geo.ensure_walls()
        rx, ry = int(round(light.x)), int(round(light.y))
        key = (r, light.color, rx, ry)
        entry = self._clipped_geo.get(key)
        if entry is not None and entry[0] is light.tiles and entry[1] is walls:
            return entry[2]
        img = self.radial(r, light.color).copy()
        mask = geo.light_mask((rx, ry), r, light.tiles)
        img.blit(mask, (0, 0), special_flags=pygame.BLEND_RGB_MULT)
        if len(self._clipped_geo) >= CLIPPED_CACHE_MAX:
            self._clipped_geo.clear()
        self._clipped_geo[key] = (light.tiles, walls, img)
        return img

    def _sight_disc(self):
        """Radíus skífunnar (px) sem sýnilegi geo-maskinn er klipptur við; 0 = engin
        (Boss-salur, eða set_sight ekki kallað)."""
        if self._sight_target > 0.0 and self._sight_r > 0:
            return self._sight_r + SIGHT_DISC_PAD
        return 0

    def _geo_mask(self, ox, oy):
        if self._eye is None:
            raise RuntimeError(NO_EYE_ERROR)
        return self._geo.mask(self._eye, (ox, oy), self._vis_ref, self._sight_disc(),
                              vis_ver=self._vis_ver)

    def _geo_visibility_inner(self, offset):
        if self._vis_mask is None:
            return None
        ox, oy = int(offset[0]), int(offset[1])
        vis, pos = self._geo_mask(ox, oy)
        tx0, ty0, _ = self._soft_pos(ox, oy)
        key = ("geo", self._geo.mask_ver, ox, oy, self._vis_ver)
        inner = self._geo_inner
        if inner is None:
            inner = self._geo_inner = pygame.Surface(self.view)
        if self._inner_key != key:
            hard = self._soft_hard
            inner.fill(BLACK)
            inner.blit(vis, pos)
            # Harði maskinn sýnilegra tiles (markmiðið, eins og geo-maskinn: strax).
            self._fill_window(self._vis_mask, tx0, ty0)
            pygame.transform.scale(self._soft.window, hard.get_size(), hard)
            inner.blit(hard, ((tx0 - 1) * TILE - ox, (ty0 - 1) * TILE - oy),
                       special_flags=pygame.BLEND_RGB_MULT)
            self._inner_key = key
        return inner, (0, 0)

    # ── Teikning ──────────────────────────────────
    def render(self, offset):
        """Teiknar lightmap (ambient + ljós + sjónlínumaski) í self.surface.
        V14: leiðin er self.shadow_mode ("geo" eða "tile"); last_mode skráir hana."""
        ox, oy = int(offset[0]), int(offset[1])
        self.last_mode = self.shadow_mode
        if self.shadow_mode == "geo":
            return self._render_geo(ox, oy)
        return self._render_tile(ox, oy)

    def _base_and_lights(self, ox, oy, half, geo):
        """Ambient (með dofnun set_sight) og ljósin í self.surface (sama í báðum leiðum;
        klippt ljós með eigin tile-mengi fá geo-klippingu í geo-leiðinni)."""
        lm = self.surface
        vw, vh = self.view
        add = pygame.BLEND_RGB_ADD
        w = self._sight_w
        if w > 0.0 and self._sight_pos is not None and self._sight_r > 0 \
                and self._vis_mask is not None:
            # Ambient dofnar með fjarlægð frá Sunnu: hálft + (ambient − hálft) × f(d).
            tint, diff = self._sight_layer(half, w)
            base = tuple(a - d for a, d in zip(self.ambient, diff))
            lm.fill(base)
            r = self._sight_r
            sx, sy = self._sight_pos
            lm.blit(tint, (int(round(sx)) - r - ox, int(round(sy)) - r - oy),
                    special_flags=add)
        else:
            lm.fill(self.ambient)
        geo_clip = geo and self.floor is not None
        for light in self.lights:
            r = int(round(light.radius))
            if r < 1:
                continue
            cx, cy = int(round(light.x)) - ox, int(round(light.y)) - oy
            if cx + r < 0 or cy + r < 0 or cx - r >= vw or cy - r >= vh:
                continue
            if light.tiles is None or light.tiles is self._vis_ref:
                # Sjónlínumaskinn klippir ljós sem nær sömu tiles og Sunna sér.
                img = self.radial(r, light.color)
            elif geo_clip:
                img = self._clipped_image_geo(light, r)
            else:
                img = self._clipped_image(light, r)
            lm.blit(img, (cx - r, cy - r), special_flags=add)
        return lm

    def _render_tile(self, ox, oy):
        """Varaleiðin (P30 óbreytt): mjúkir tile-maskar."""
        half = tuple(int(c * SEEN_AMBIENT_FRACTION) for c in self.ambient)
        lm = self._base_and_lights(ox, oy, half, geo=False)
        add = pygame.BLEND_RGB_ADD
        if self._vis_mask is not None:
            vis, pos = self.soft_visibility((ox, oy))
            lm.blit(vis, pos, special_flags=pygame.BLEND_RGB_MULT)
            seen, pos = self._soft_seen_tinted(ox, oy, half)
            lm.blit(seen, pos, special_flags=add)
            known, pos = self._soft_known_inner(ox, oy)
            lm.blit(known, pos, special_flags=pygame.BLEND_RGB_MULT)
        return lm

    def _render_geo(self, ox, oy):
        """(ambient, dofnun, ljós) × sýnilegt-geo + hálft ambient × (minni − sýnilegt-geo),
        margfaldað með þekkta svæðinu (óséð tile svört nema mest 2 px við brún)."""
        if self._vis_mask is not None and self._eye is None:
            raise RuntimeError(NO_EYE_ERROR)
        half = tuple(int(c * SEEN_AMBIENT_FRACTION) for c in self.ambient)
        lm = self._base_and_lights(ox, oy, half, geo=True)
        if self._vis_mask is not None:
            vis, pos = self._geo_mask(ox, oy)
            lm.blit(vis, pos, special_flags=pygame.BLEND_RGB_MULT)
            lm.blit(self._geo.rest(half), pos, special_flags=pygame.BLEND_RGB_ADD)
            known, kpos = self._soft_known_inner(ox, oy)
            lm.blit(known, kpos, special_flags=pygame.BLEND_RGB_MULT)
        return lm

    def apply(self, surf, offset):
        """Teiknar lightmap og margfaldar yfir surf (lag 2)."""
        lm = self.render(offset)
        surf.blit(lm, (0, 0), special_flags=pygame.BLEND_RGB_MULT)
