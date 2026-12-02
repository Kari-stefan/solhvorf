"""V46 · Bergmassi í óséðu (PLAN-V3.md, V46, liður 5): myrkrið verður staður en ekki tóm.

Þar sem `LightMap.surface` er nákvæmlega svart eftir `apply` (tile sem hafa aldrei sést)
leggst 64 × 64 bergmynstur í tveimur litum, `#0B0C12` og lit biome (hraun (20, 13, 12), ís
(12, 16, 24), hellir (16, 15, 24); hæsta litrás ≤ 24), ADD á emissive-lagið (lag 3). Þar er
heimurinn svartur (lightmap × hvað sem er = 0), svo útkoman er mynstrið sjálft; pixlar þar
sem lightmap > 0 fá 0 og breytast ekki. `LightMap.apply` er óbreytt.

- Parallax 0,5: mynstrið hliðrast um myndavél × 0,5 (dýpra en heimurinn).
- Dekking út að jöðrum sýnar í 4 dither-þrepum (fast í skjáhnitum, `edge_keep`): fullt
  inni, svo 3/4, 1/2 og 1/4 pixla (Bayer 2 × 2) og svart yst við jaðarinn (undir
  HUD-einingunum í hornunum, sem eru því á svörtu eins og áður).
- Mynstrið er búið til einu sinni per hæð úr eigin slembi (`detail.bake_seed` ^ salt).
- Engin ný Surface í hverjum ramma: vinnuflöturinn og dekkingarmyndin eru sameiginleg
  öllum eintökum (ein á stærð, eins og heilskjásmyndir `render/fx.py`), mynstrið 64 × 64.
  Í hverjum ramma: 77 blit mynstursins í vinnuflötinn, lightmap með colorkey svart blittað
  ofan á (afritar aðeins pixla sem eru ekki svartir) og dregið frá aftur (þeir verða 0),
  dekkingin margfölduð og loks ADD á emissive-lagið. (Í stað `pygame.mask.from_threshold`
  og `Mask.to_surface`, sem kostuðu um 0,65 ms á ramma; þetta kostar um 0,15 ms og gefur
  sömu pixla.)
- Ekkert í prufuherbergi, með `reveal_all` (engin lightmap) né áður en lightmap er til.
"""

import math
import random

import pygame

from . import Addon
from .detail import bake_seed

PATTERN = 64                            # mynstrið er PATTERN × PATTERN px
PARALLAX = 0.5                          # hliðrun = myndavél × 0,5
DARK = (11, 12, 18)                     # #0B0C12 (COLORS["bg"])
BIOME_COLORS = {"hraun": (20, 13, 12), "is": (12, 16, 24), "hellir": (16, 15, 24)}
BIOME_BY_INDEX = {1: "hraun", 2: "is", 3: "hellir"}
MAX_CHANNEL = 24                        # hæsta litrás bergmassans
VOID_SALT = 0x0B0C12
STONES = 13                             # steinar í mynstrinu (Voronoi á kleinuhring)
SEAM = 1.6                              # px: munur fjarlægða sem verður að rifu (dökkt)
SPECKLE_ONE_IN = 23                     # dökkir dílar inni í steinum
# Dekking út að jöðrum sýnar: p-norm fjarlægð frá miðju (0 í miðju, 1 við miðju jaðars) og
# mörk þrepanna; þrep k (0–4) heldur (4 − k) af hverjum 4 pixlum (Bayer 2 × 2).
EDGE_P = 3.0
EDGE_BANDS = (0.72, 0.81, 0.88, 0.95)
_BAYER = ((0, 2), (3, 1))
BLACK = (0, 0, 0)
WHITE = (255, 255, 255)

SHARED_MAX = 8                          # V50: þak á _SHARED (ein stærð í leik)


class _FifoCache(dict):
    """V50: dict með þaki; ný færsla í fullt skyndiminni ýtir þeirri elstu út (myndirnar
    eru hrein föll af lyklinum og verða til aftur eins)."""

    def __init__(self, cap):
        super().__init__()
        self.cap = cap

    def __setitem__(self, key, value):
        if key not in self:
            while len(self) >= self.cap:
                del self[next(iter(self))]
        super().__setitem__(key, value)


_SHARED = _FifoCache(SHARED_MAX)       # ("work" | "edge", stærð) -> Surface


def edge_level(x, y, w, h):
    """Dekkingarþrep (0–4) pixils (x, y) í fleti w × h: 0 inni (fullt), 4 yst (svart)."""
    nx = abs((x + 0.5) / w * 2.0 - 1.0)
    ny = abs((y + 0.5) / h * 2.0 - 1.0)
    d = (nx ** EDGE_P + ny ** EDGE_P) ** (1.0 / EDGE_P)
    level = 0
    for t in EDGE_BANDS:
        if d >= t:
            level += 1
    return level


def edge_keep(x, y, w, h):
    """Helst pixillinn (x, y) eftir dekkingu út að jöðrum (4 dither-þrep)? Þrepið er
    reiknað fyrir 2 × 2 reitinn sem pixillinn er í."""
    bx = min(x - x % 2 + 1, w - 1)
    by = min(y - y % 2 + 1, h - 1)
    return _BAYER[y % 2][x % 2] < 4 - edge_level(bx, by, w, h)


def _edge_surface(size):
    """Hvít/svört dekkingarmynd (hvítt = helst), sameiginleg; margfölduð á vinnuflötinn."""
    img = _SHARED.get(("edge", size))
    if img is None:
        w, h = size
        img = pygame.Surface(size)
        img.fill(WHITE)
        # Þrepið er reiknað á 2 × 2 reitum (Bayer-reitnum); aðeins pixlar sem falla eru
        # settir (sama útkoma og edge_keep).
        for y0 in range(0, h, 2):
            for x0 in range(0, w, 2):
                level = edge_level(min(x0 + 1, w - 1), min(y0 + 1, h - 1), w, h)
                if level == 0:
                    continue
                for y in range(y0, min(y0 + 2, h)):
                    for x in range(x0, min(x0 + 2, w)):
                        if _BAYER[y % 2][x % 2] >= 4 - level:
                            img.set_at((x, y), BLACK)
        _SHARED[("edge", size)] = img
    return img


def _work_surface(size):
    img = _SHARED.get(("work", size))
    if img is None:
        img = pygame.Surface(size)
        _SHARED[("work", size)] = img
    return img


def biome_color(biome_id):
    return BIOME_COLORS.get(biome_id, BIOME_COLORS["hellir"])


def build_pattern(seed, color):
    """64 × 64 bergmynstur í tveimur litum (DARK og `color`), flísast óaðfinnanlega:
    steinar (Voronoi á kleinuhring) í `color`, rifur og dílar í DARK."""
    rng = random.Random(seed)
    n = PATTERN
    pts = [(rng.uniform(0, n), rng.uniform(0, n)) for _ in range(STONES)]
    img = pygame.Surface((n, n))
    img.fill(color)
    for y in range(n):
        for x in range(n):
            best = second = 1e9
            for px, py in pts:
                dx = abs(x + 0.5 - px)
                dy = abs(y + 0.5 - py)
                dx = min(dx, n - dx)
                dy = min(dy, n - dy)
                d = (dx * dx + dy * dy) ** 0.5
                if d < best:
                    best, second = d, best
                elif d < second:
                    second = d
            if second - best < SEAM or rng.randrange(SPECKLE_ONE_IN) == 0:
                img.set_at((x, y), DARK)
    return img


class VoidAddon(Addon):
    order = 58

    def __init__(self, run):
        super().__init__(run)
        self._pattern = None
        self._key = None

    def on_floor(self):
        self._pattern = None
        self._key = None

    def on_exit(self):
        self._pattern = None
        self._key = None

    def _active(self):
        run = self.run
        if getattr(run, "test_room", False) or getattr(run, "reveal_all", False):
            return False
        return getattr(run, "lightmap", None) is not None and getattr(run, "floor", None) \
            is not None

    def pattern(self):
        """Mynstur hæðarinnar (búið til einu sinni per hæð)."""
        ctx = getattr(self.run, "ctx", None)
        seed = int(getattr(ctx, "seed", 0) or 0)
        bi = int(getattr(ctx, "biome_index", 1) or 1)
        bid = getattr(getattr(ctx, "biome", None), "id", None) or BIOME_BY_INDEX.get(bi)
        key = (seed, bi, bid)
        if self._pattern is None or self._key != key:
            self._pattern = build_pattern(bake_seed(seed, bi) ^ VOID_SALT, biome_color(bid))
            self._key = key
        return self._pattern

    def draw_emissive(self, surf, cam, alpha):
        if not self._active():
            return
        lm = self.run.lightmap.surface
        size = surf.get_size()
        if lm.get_size() != size:
            return
        self.pattern()
        work = _work_surface(size)
        # Parallax: skjápixill (x, y) sýnir mynstrið í ((x + sx) mod 64, (y + sy) mod 64)
        sx = math.floor(cam[0] * PARALLAX) % PATTERN
        sy = math.floor(cam[1] * PARALLAX) % PATTERN
        pat = self._pattern
        rows = size[1] // PATTERN + 2
        cols = size[0] // PATTERN + 2
        work.blits([(pat, (tx * PATTERN - sx, ty * PATTERN - sy))
                    for ty in range(rows) for tx in range(cols)], doreturn=False)
        # Pixlar þar sem lightmap > 0 verða 0: afritaðir (colorkey svart) og dregnir frá.
        old = lm.get_colorkey()
        lm.set_colorkey(BLACK)
        try:
            work.blit(lm, (0, 0))
        finally:
            lm.set_colorkey(old)
        work.blit(lm, (0, 0), special_flags=pygame.BLEND_RGB_SUB)
        work.blit(_edge_surface(size), (0, 0), special_flags=pygame.BLEND_RGB_MULT)
        surf.blit(work, (0, 0), special_flags=pygame.BLEND_RGB_ADD)


ADDON = VoidAddon
