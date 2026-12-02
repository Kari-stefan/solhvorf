"""V14 · sléttir skuggar: sjónlínumaski sem fylgir veggjum og súlum, ekki reitanetinu.

Aðeins teikning. Rökfræðin (`Fov`, `run.visible`, `floor.seen`, `is_lit`, `Light.tiles`)
er óbreytt; LightMap (render/lighting.py) notar þetta í stað mjúku tile-maskanna þegar
`shadow_mode == "geo"` (sjálfgefið).

- `GeoWalls.build(floor)`: brúnir ógegnsærra tiles (`floor.is_wall`, sama regla og
  `Fov`, svo lokuð hlið varpa skugga) sameinaðar í langar láréttar og lóðréttar línur,
  einu sinni á hæð; endurbyggt þegar `frozenset(floor.blocked)` breytist. Hver lína er
  mörk veggs og opins svæðis og veit hvoru megin veggurinn er.
- `GeoShadows.mask(eye, offset, visible, radius)`: hálf upplausn (2 px á pixil),
  forúthlutaðir fletir. Hvítt, svo fyrir hverja línu innan sjónradíuss sem augað sér
  framan á (opna hliðin snýr að auganu, veggurinn frá því) svartur skuggi varpaður frá
  línunni út fyrir gluggann. Skugginn byrjar `wall_inset_px` inni í veggnum (fremstu
  2 px veggjarins haldast lýstir og mýkingin dekkir ekki gólfið fyrir framan hann).
  Geislarnir liggja um raunveruleg horn veggjanna: rúmfræðin er nákvæm. Vegg-tiles í
  `visible` eru lýst eftir harða tile-maskanum (engar sagtennur meðfram veggjum), skífa
  sjónradíussins margfölduð á, og loks mýkt um `penumbra_px` (smoothscale niður í 4 px
  reiti og upp í fulla upplausn). Svo mýkingin dekki ekki það sem sést eru hliðar skugga
  við útlínuhorn færðar EDGE_SHIFT px inn í skuggann (hálfskugginn liggur innan hans);
  hliðar sem tveir skuggar deila (innhorn, hornið milli tveggja flata sem augað sér) eru
  færðar OVERLAP px út, svo engin ljósrák verði milli þeirra.
- `GeoMemory`: könnunarminni hæðarinnar í pixlum (8 px á tile). Sýnilegi maskinn er
  lagður í það með BLEND_RGB_MAX í hvert sinn sem hann er reiknaður; tiles sem bætast
  í `seen` án þess að vera sýnileg eru stimpluð heil, og líka tiles sýnar sem var aldrei
  teiknuð (Sunna flutt áður en rammi var teiknaður). Dofnar aldrei; tæmt á nýrri hæð.

Maskinn er reiknaður aftur aðeins þegar (round(x), round(y)) augans, sýnilega mengið,
`floor.blocked` eða sjónradíusinn breytist, eða myndavélin fer út fyrir spássíu gluggans.
"""

import math

import pygame

from ..config import TILE, VIEW
from ..core.pgcompat import fill_clipped  # V50: rect klipptur (X27)

# Fastar pakkans (ekki í config.py): upplausn skuggans, breidd hálfskuggans og hve langt
# inni í vegg skugginn byrjar (heimspixlar).
GEO = {"shadow_res": 2, "penumbra_px": 4, "wall_inset_px": 2}

RES = GEO["shadow_res"]
PEN = GEO["penumbra_px"]
INSET = GEO["wall_inset_px"]
MEM_TILE = TILE // RES              # pixlar á tile í könnunarminninu (8)

BLACK = (0, 0, 0)
WHITE = (255, 255, 255)

# Útfærsluatriði (ekki spilunartölur)
WINDOW_MARGIN = 32                  # heimspixlar umhverfis sýnina í glugga maskans
REUSE_BORDER = 8                    # spássía sem verður að vera eftir þegar gluggi er endurnýttur
FAR_PAD = 8                         # skugginn nær svo langt út fyrir gluggann
FAR_CLAMP = 1_000_000               # hámark hnita í marghyrningi (C int)
# Hálfskugginn (smoothscale niður í PEN px reiti og upp) nær um PEN + 2 px hvoru megin
# brúnar og fylling marghyrninga bætir um 1 px við skuggann. Hliðar skugga við útlínuhorn
# eru færðar EDGE_SHIFT px inn í hann, svo hálfskugginn liggi innan skuggans: punktur með
# óhindraða sjónlínu ≥ 4 px frá skuggabrún fær fullt ljós.
EDGE_SHIFT = PEN + 1
OVERLAP = RES                       # hliðar sem tveir skuggar deila færðar svo langt út (px)
DISC_CACHE_MAX = 4
LIGHT_PAD = 8                       # spássía umhverfis klippt ljós (mýkingin)

# Tegundir lína: hvoru megin veggurinn er (opna hliðin snýr að auganu ef ...)
UP = 0          # lárétt lína y = c, veggur fyrir neðan:  framhlið ef auga y < c
DOWN = 1        # lárétt lína y = c, veggur fyrir ofan:   framhlið ef auga y > c
LEFT = 2        # lóðrétt lína x = c, veggur til hægri:   framhlið ef auga x < c
RIGHT = 3       # lóðrétt lína x = c, veggur til vinstri: framhlið ef auga x > c


def _round_up(n, k):
    return -(-int(n) // k) * k


def _even_floor(n):
    n = int(math.floor(n))
    return n - (n % 2)


class GeoWalls:
    """Línur veggja hæðar: `lines[kind]` er listi af (c, a0, a1, k0, k1) í heimspixlum:
    c er fasti ássins, a0 < a1 meðfram línunni og k0/k1 segja hvort hornið við endann er
    innhorn (veggurinn heldur áfram þvert á línuna) eða úthorn (veggurinn endar)."""

    __slots__ = ("lines", "blocked", "size")

    def __init__(self, lines, blocked, size):
        self.lines = lines
        self.blocked = blocked
        self.size = size

    @classmethod
    def build(cls, floor):
        w, h = floor.w, floor.h
        is_wall = floor.is_wall
        op = [[is_wall(x, y) for x in range(w)] for y in range(h)]

        def wall(x, y):
            return not (0 <= x < w and 0 <= y < h) or op[y][x]

        lines = ([], [], [], [])
        full = [True] * w
        # Láréttar línur: mörk raða y − 1 og y (utan hæðar telst veggur).
        for y in range(h + 1):
            above = op[y - 1] if y > 0 else full
            below = op[y] if y < h else full
            kind, start = None, 0
            for x in range(w + 1):
                if x < w:
                    a, b = above[x], below[x]
                    k = UP if (b and not a) else (DOWN if (a and not b) else None)
                else:
                    k = None
                if k is not kind:
                    if kind is not None:
                        row = y if kind == UP else y - 1      # röð veggjarins
                        lines[kind].append((y * TILE, start * TILE, x * TILE,
                                            wall(start - 1, row), wall(x, row)))
                    kind, start = k, x
        # Lóðréttar línur: mörk dálka x − 1 og x.
        for x in range(w + 1):
            kind, start = None, 0
            for y in range(h + 1):
                if y < h:
                    r = op[y]
                    a = r[x - 1] if x > 0 else True
                    b = r[x] if x < w else True
                    k = LEFT if (b and not a) else (RIGHT if (a and not b) else None)
                else:
                    k = None
                if k is not kind:
                    if kind is not None:
                        col = x if kind == LEFT else x - 1    # dálkur veggjarins
                        lines[kind].append((x * TILE, start * TILE, y * TILE,
                                            wall(col, start - 1), wall(col, y)))
                    kind, start = k, y
        return cls(lines, frozenset(floor.blocked), (w, h))

    def count(self):
        return sum(len(lst) for lst in self.lines)


def _front(kind, c, ex, ey):
    """Snýr opna hlið línunnar að auganu (og veggurinn frá því)?"""
    if kind == UP:
        return ey < c
    if kind == DOWN:
        return ey > c
    if kind == LEFT:
        return ex < c
    return ex > c


def _shadow_poly(kind, c, a0, a1, k0, k1, ex, ey, bounds, inset, shift):
    """Skuggi línunnar frá auganu, í heimshnitum: fleygurinn milli geislanna gegnum enda
    línunnar, út fyrir `bounds` (x0, y0, x1, y1), að frádregnum fyrstu `inset` px
    veggjarins fyrir aftan línuna (skugginn byrjar inni í veggnum). Við útlínuhorn
    (úthorn þar sem hliðarflöturinn snýr frá auganu) er hlið fleygsins hliðrað `shift` px
    inn í skuggann; annars ekki, svo skuggar samliggjandi lína lokast í horninu.
    Skilar lista af punktum eða None."""
    x_lo, y_lo, x_hi, y_hi = bounds
    # (u, v): u meðfram línunni, v hornrétt og vex frá auganu inn í vegginn.
    if kind == UP:
        eu, ev, vc, vfar = ex, ey, c, y_hi + FAR_PAD
    elif kind == DOWN:
        eu, ev, vc, vfar = ex, -ey, -c, -y_lo + FAR_PAD
    elif kind == LEFT:
        eu, ev, vc, vfar = ey, ex, c, x_hi + FAR_PAD
    else:
        eu, ev, vc, vfar = ey, -ex, -c, -x_lo + FAR_PAD
    dv = vc - ev
    if dv <= 0:
        return None
    vn = vc + inset
    if vn >= vfar:
        return None
    du0, du1 = a0 - eu, a1 - eu
    ka, kb = du0 / dv, du1 / dv
    # Hliðrun hliðanna hornrétt á geislann: inn í skuggann við útlínuhorn (úthorn þar sem
    # hliðarflöturinn snýr frá auganu), annars út á við (geisli sem tveir fleygar deila:
    # skörun svo námundun pixla skilji ekki eftir ljósrák á milli þeirra).
    d0 = shift if (not k0 and du0 <= 0) else -OVERLAP
    d1 = shift if (not k1 and du1 >= 0) else -OVERLAP
    n = d0 / math.hypot(du0, dv)
    s0 = (dv * n, -du0 * n)
    n = d1 / math.hypot(du1, dv)
    s1 = (-dv * n, du1 * n)
    pts = []
    ln = eu + ka * (vn - ev)
    if ln < a0:
        pts.append((a0 + s0[0], vc + s0[1]))
        pts.append((a0, vn))
    else:
        pts.append((ln + s0[0], vn + s0[1]))
    rn = eu + kb * (vn - ev)
    if rn > a1:
        pts.append((a1, vn))
        pts.append((a1 + s1[0], vc + s1[1]))
    else:
        pts.append((rn + s1[0], vn + s1[1]))
    rf = eu + kb * (vfar - ev) + s1[0]
    lf = eu + ka * (vfar - ev) + s0[0]
    pts.append((max(-FAR_CLAMP, min(FAR_CLAMP, rf)), vfar + s1[1]))
    pts.append((max(-FAR_CLAMP, min(FAR_CLAMP, lf)), vfar + s0[1]))
    if kind == UP:
        return pts
    if kind == DOWN:
        return [(u, -v) for u, v in pts]
    if kind == LEFT:
        return [(v, u) for u, v in pts]
    return [(-v, u) for u, v in pts]


def _near(kind, c, a0, a1, ex, ey, r2):
    """Er lína innan r (r2 = r²) frá auganu?"""
    if kind <= DOWN:
        du = a0 - ex if ex < a0 else (ex - a1 if ex > a1 else 0)
        dv = c - ey
    else:
        du = a0 - ey if ey < a0 else (ey - a1 if ey > a1 else 0)
        dv = c - ex
    return du * du + dv * dv <= r2


def _in_box(kind, c, a0, a1, bounds):
    x_lo, y_lo, x_hi, y_hi = bounds
    if kind <= DOWN:
        return y_lo <= c <= y_hi and a1 >= x_lo and a0 <= x_hi
    return x_lo <= c <= x_hi and a1 >= y_lo and a0 <= y_hi


def cast_shadows(surf, walls, eye, origin, bounds, radius=0, inset=None, shift=None):
    """Teiknar skugga allra lína (innan `radius` ef > 0) frá `eye` svarta á `surf` (hálf
    upplausn; pixill (i, j) er heimspixill origin + RES × (i, j)). Skilar fjölda."""
    ex, ey = eye
    if inset is None:
        inset = INSET
    if shift is None:
        shift = EDGE_SHIFT
    # pygame.draw.polygon styttir hnit í heiltölur og fyllir að báðum brúnum meðtöldum;
    # pixill i nær yfir [i, i + 1), svo hnitin eru námunduð að næstu pixilmiðju.
    ax, ay = origin[0] + RES * 0.5, origin[1] + RES * 0.5
    s = 1.0 / RES
    inside = bounds[0] <= ex <= bounds[2] and bounds[1] <= ey <= bounds[3]
    r2 = radius * radius
    poly = pygame.draw.polygon
    n = 0
    for kind, lst in enumerate(walls.lines):
        for c, a0, a1, k0, k1 in lst:
            if not _front(kind, c, ex, ey):
                continue
            if radius and not _near(kind, c, a0, a1, ex, ey, r2):
                continue
            if inside and not _in_box(kind, c, a0, a1, bounds):
                continue        # skuggi línu utan gluggans nær ekki inn í hann
            pts = _shadow_poly(kind, c, a0, a1, k0, k1, ex, ey, bounds, inset, shift)
            if pts is None:
                continue
            poly(surf, BLACK, [(round((x - ax) * s), round((y - ay) * s)) for x, y in pts])
            n += 1
    return n


class GeoMemory:
    """Könnunarminni hæðarinnar í hálfri upplausn (hvítt = hefur sést)."""

    def __init__(self):
        self.surface = None
        self.size = None

    def reset(self, floor):
        size = (floor.w * MEM_TILE, floor.h * MEM_TILE)
        if self.surface is None or self.surface.get_size() != size:
            self.surface = pygame.Surface(size)
        self.surface.fill(BLACK)
        self.size = (floor.w, floor.h)

    def clear(self):
        if self.surface is not None:
            self.surface.fill(BLACK)

    def stamp(self, tiles):
        """Heil tiles stimpluð í minnið (t.d. sýnd á annan hátt en með sjónlínu)."""
        surf = self.surface
        if surf is None:
            return
        w, h = self.size
        fill = surf.fill
        for tx, ty in tiles:
            if 0 <= tx < w and 0 <= ty < h:
                fill(WHITE, (tx * MEM_TILE, ty * MEM_TILE, MEM_TILE, MEM_TILE))

    def add(self, small, ax, ay):
        if self.surface is not None:
            self.surface.blit(small, (ax // RES, ay // RES), special_flags=pygame.BLEND_RGB_MAX)

    def window(self, out, ax, ay):
        out.fill(BLACK)
        if self.surface is not None:
            out.blit(self.surface, (-(ax // RES), -(ay // RES)))
        return out


class GeoShadows:
    """Sýnilegi geo-maskinn og minnið, í glugga sem nær WINDOW_MARGIN px út fyrir sýnina.

    Eftir `mask(...)`: `vis_full` (sýnilegt, mýkt) og `mem_full` (minni, mýkt) eru í
    fullri heimsupplausn; `pos(offset)` er staðan sem þeir eru blittaðir á í sýninni."""

    def __init__(self, view=VIEW):
        self.view = (int(view[0]), int(view[1]))
        step = RES * PEN
        self.win = (_round_up(self.view[0] + 2 * WINDOW_MARGIN, step),
                    _round_up(self.view[1] + 2 * WINDOW_MARGIN, step))
        self._bufs = None
        self.memory = GeoMemory()
        self.floor = None
        self.walls = None
        self._known = set()             # tiles sem minnið hefur fengið (sýnileg eða stimpluð)
        self._pending = set()           # ný sýnileg tiles sem bíða næsta maska
        self._vis_walls = None          # 1 px á tile: sýnileg vegg-tiles
        self._vis_walls_key = None
        self._discs = {}
        self.anchor = None
        self.key = None
        self.mask_ver = 0
        self.polys = 0                  # fjöldi skugga í síðasta útreikningi
        self._rest_key = None

    # ── Fletir ─────────────────────────────────────
    def _buffers(self):
        b = self._bufs
        if b is None:
            w, h = self.win
            small = (w // RES, h // RES)
            tw, th = w // TILE + 2, h // TILE + 2
            b = self._bufs = {
                "small": pygame.Surface(small),
                "small_tmp": pygame.Surface(small),
                "tiny": pygame.Surface((w // PEN, h // PEN)),
                "vis": pygame.Surface((w, h)),
                "mem": pygame.Surface((w, h)),
                "rest": pygame.Surface((w, h)),
                "wall_win": pygame.Surface((tw, th)),
                "wall_big": pygame.Surface((tw * MEM_TILE, th * MEM_TILE)),
            }
        return b

    @property
    def vis_full(self):
        return self._buffers()["vis"]

    @property
    def mem_full(self):
        return self._buffers()["mem"]

    def pos(self, offset):
        return (self.anchor[0] - int(offset[0]), self.anchor[1] - int(offset[1]))

    def value_at(self, x, y, memory=False):
        """Gildi (0–255) mýkta sýnilega maskans (eða minnisins) í heimspixli (x, y);
        None utan gluggans. Fyrir próf og mælingar."""
        if self.anchor is None:
            return None
        surf = self._buffers()["mem" if memory else "vis"]
        px, py = int(x) - self.anchor[0], int(y) - self.anchor[1]
        if not (0 <= px < surf.get_width() and 0 <= py < surf.get_height()):
            return None
        return surf.get_at((px, py))[0]

    # ── Hæð, veggir og sjónlína ───────────────────
    def set_floor(self, floor):
        """Ný hæð (eða fyrsta sjónlína eftir clear): minnið tæmt og veggir byggðir."""
        self.floor = floor
        self.memory.reset(floor)
        self._known = set()
        self._pending = set()
        self.walls = None
        self.ensure_walls()
        if self._vis_walls is None or self._vis_walls.get_size() != (floor.w, floor.h):
            self._vis_walls = pygame.Surface((floor.w, floor.h))
        self._vis_walls_key = None
        self.key = None

    def ensure_walls(self):
        floor = self.floor
        if floor is None:
            return None
        blocked = frozenset(floor.blocked)
        walls = self.walls
        if walls is None or walls.blocked != blocked or walls.size != (floor.w, floor.h):
            walls = self.walls = GeoWalls.build(floor)
            self._vis_walls_key = None
        return walls

    def set_visibility(self, visible, seen):
        """Tiles sem hafa bæst í `seen` án þess að vera í `visible` eru stimpluð heil.
        Ný tiles í `visible` bíða næsta útreiknings maskans og fá lögun sjónlínunnar. Ef
        sjónlínan breytist aftur áður en maskinn er reiknaður (Sunna flutt áður en rammi
        er teiknaður, tvö skref í ramma) var sýnin sem þau sáust í aldrei teiknuð: þá eru
        þau stimpluð heil, svo ekkert sem hefur sést gleymist."""
        pending = self._pending
        if pending:
            self.memory.stamp(pending)
            self._known |= pending
            pending.clear()
        known = self._known
        new = seen - known if isinstance(seen, (set, frozenset)) else set(seen) - known
        if new:
            stamp = [t for t in new if t not in visible]
            if stamp:
                self.memory.stamp(stamp)
                known.update(stamp)
            pending.update(t for t in new if t in visible)

    def _resolve_pending(self):
        """Maskinn er reiknaður með núverandi sýn: nýju tiles hennar fá lögun hans."""
        if self._pending:
            self._known |= self._pending
            self._pending.clear()

    def clear(self):
        self.memory.clear()
        self.floor = None
        self.walls = None
        self._known = set()
        self._pending = set()
        self._vis_walls_key = None
        self.key = None
        self.anchor = None

    def _update_vis_walls(self, visible, ver):
        key = (ver, self.walls)
        if self._vis_walls_key == key:
            return
        surf = self._vis_walls
        surf.fill(BLACK)
        floor = self.floor
        w, h = floor.w, floor.h
        is_wall = floor.is_wall
        set_at = surf.set_at
        for tx, ty in visible:
            if 0 <= tx < w and 0 <= ty < h and is_wall(tx, ty):
                set_at((tx, ty), WHITE)
        self._vis_walls_key = key

    def _disc(self, radius):
        rr = int(math.ceil(radius / RES))
        d = self._discs.get(rr)
        if d is None:
            if len(self._discs) >= DISC_CACHE_MAX:
                self._discs.clear()
            d = pygame.Surface((2 * rr + 2, 2 * rr + 2))
            d.fill(BLACK)
            pygame.draw.circle(d, WHITE, (rr + 1, rr + 1), rr)
            self._discs[rr] = d
        return d, rr + 1

    # ── Maskinn ────────────────────────────────────
    def _anchor_ok(self, ox, oy):
        a = self.anchor
        if a is None:
            return False
        ax, ay = a
        w, h = self.win
        vw, vh = self.view
        return (ax <= ox - REUSE_BORDER and ay <= oy - REUSE_BORDER
                and ax + w >= ox + vw + REUSE_BORDER and ay + h >= oy + vh + REUSE_BORDER)

    def mask(self, eye, offset, visible, radius=0, vis_ver=None):
        """Sýnilegi geo-maskinn (vis_full) og staðan sem hann er blittaður á í sýninni.
        Reiknaður aftur aðeins ef auga (heilir px), sýnilegt mengi, veggir, radíus eða
        gluggi breytist; þá fer hann líka í minnið."""
        b = self._buffers()
        ox, oy = int(offset[0]), int(offset[1])
        ex, ey = int(round(eye[0])), int(round(eye[1]))
        walls = self.ensure_walls()
        radius = int(radius or 0)
        # vis_ver: teljari LightMap (hækkar við hvert set_visibility). Án hans er mengið
        # sjálft lykillinn (frozenset), ekki id() þess, sem getur endurnýst.
        ver = frozenset(visible) if vis_ver is None else vis_ver
        key = (ex, ey, ver, walls, radius)
        if key == self.key and self._anchor_ok(ox, oy):
            return b["vis"], self.pos((ox, oy))
        if not self._anchor_ok(ox, oy):
            self.anchor = (_even_floor(ox - WINDOW_MARGIN), _even_floor(oy - WINDOW_MARGIN))
        ax, ay = self.anchor
        w, h = self.win
        bounds = (ax, ay, ax + w, ay + h)
        small = b["small"]
        small.fill(WHITE)
        self.polys = cast_shadows(small, walls, (ex, ey), (ax, ay), bounds, radius)
        # Sýnileg vegg-tiles lýst eftir harða tile-maskanum.
        self._update_vis_walls(visible, ver)
        tx0, ty0 = ax // TILE, ay // TILE
        win, big = b["wall_win"], b["wall_big"]
        win.fill(BLACK)
        win.blit(self._vis_walls, (-tx0, -ty0))
        pygame.transform.scale(win, big.get_size(), big)
        small.blit(big, ((tx0 * TILE - ax) // RES, (ty0 * TILE - ay) // RES),
                   special_flags=pygame.BLEND_RGB_MAX)
        # Skífa sjónradíussins.
        if radius:
            disc, c = self._disc(radius)
            tmp = b["small_tmp"]
            tmp.fill(BLACK)
            tmp.blit(disc, ((ex - ax) // RES - c, (ey - ay) // RES - c))
            small.blit(tmp, (0, 0), special_flags=pygame.BLEND_RGB_MULT)
        self._resolve_pending()
        self.memory.add(small, ax, ay)
        self._soften(small, b["vis"])
        self._soften(self.memory.window(b["small_tmp"], ax, ay), b["mem"])
        self.key = key
        self.mask_ver += 1
        return b["vis"], self.pos((ox, oy))

    def _soften(self, src, out):
        """Hálfskuggi: smoothscale niður í PEN px reiti og upp í fulla upplausn."""
        tiny = self._buffers()["tiny"]
        pygame.transform.smoothscale(src, tiny.get_size(), tiny)
        pygame.transform.smoothscale(tiny, out.get_size(), out)
        return out

    def rest(self, half):
        """(minni − sýnilegt) × hálft ambient, í fullri upplausn (sama staða og vis_full)."""
        b = self._buffers()
        key = (self.mask_ver, half)
        rest = b["rest"]
        if self._rest_key != key:
            rest.blit(b["mem"], (0, 0))
            rest.blit(b["vis"], (0, 0), special_flags=pygame.BLEND_RGB_SUB)
            rest.fill(half, special_flags=pygame.BLEND_RGB_MULT)
            self._rest_key = key
        return rest

    # ── Klippt ljós (eldstæði, Blossar) ───────────
    def light_mask(self, center, r, tiles):
        """Maski (2r × 2r, hvítt = lýst) fyrir kyrrt ljós í `center` með radíus r: sama
        aðferð og sjónlínan frá auganu, gerð einu sinni (kallandinn geymir útkomuna).
        Vegg-tiles í `tiles` eru lýst."""
        walls = self.ensure_walls()
        cx, cy = int(round(center[0])), int(round(center[1]))
        left, top = cx - r, cy - r
        ax, ay = _even_floor(left - LIGHT_PAD), _even_floor(top - LIGHT_PAD)
        step = RES * PEN
        w = _round_up(cx + r + LIGHT_PAD - ax, step)
        h = _round_up(cy + r + LIGHT_PAD - ay, step)
        small = pygame.Surface((w // RES, h // RES))
        small.fill(WHITE)
        cast_shadows(small, walls, (cx, cy), (ax, ay), (ax, ay, ax + w, ay + h), r + TILE)
        floor = self.floor
        if tiles:
            for tx, ty in tiles:
                x, y = tx * TILE, ty * TILE
                if ax - TILE < x < ax + w and ay - TILE < y < ay + h and floor.is_wall(tx, ty):
                    fill_clipped(small, WHITE, ((x - ax) // RES, (y - ay) // RES, MEM_TILE, MEM_TILE))
        tiny = pygame.Surface((w // PEN, h // PEN))
        full = pygame.Surface((w, h))
        pygame.transform.smoothscale(small, tiny.get_size(), tiny)
        pygame.transform.smoothscale(tiny, (w, h), full)
        out = pygame.Surface((2 * r, 2 * r))
        out.fill(BLACK)
        out.blit(full, (ax - left, ay - top))
        return out


__all__ = ["GEO", "GeoWalls", "GeoShadows", "GeoMemory", "cast_shadows"]
