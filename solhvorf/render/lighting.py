"""LightMap: ljós, sjónlínumaski og lag 2 (kafli 15, „Tiles, ljós og lög“).

Lightmap er Surface í stærð sýnarinnar (640 × 360), fyllt með ambient biome;
fyrir hvert ljós er geislamynd lögð ofan á með BLEND_RGB_ADD. Styrkur fellur
sem (1 − (d / r)²)^1.6. Síðan sjónlínumaskinn: tiles í sjónlínu halda sínu,
tiles utan sjónlínu fá hálft ambient ef þau hafa sést, annars svart. Loks er
lightmap margfaldað yfir heiminn með BLEND_RGB_MULT.

`is_lit(pos)` (kafli 8): punktur sem er innan radíuss frá ljósi og í sjónlínu
frá því. Það virkar án þess að neitt sé teiknað.
"""

import math

import pygame

from ..config import TILE, VIEW

BLACK = (0, 0, 0)
WHITE = (255, 255, 255)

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


def falloff(d, r):
    """Styrkur geisla í fjarlægð d frá ljósi með radíus r (0..1)."""
    if r <= 0 or d >= r:
        return 0.0
    return (1.0 - (d / r) ** 2) ** FALLOFF_EXP


def _view_tiles(view):
    # Fjöldi tiles sem sýnin getur snert (+1 vegna hliðrunar sem er ekki deilanleg með TILE)
    return (math.ceil(view[0] / TILE) + 1, math.ceil(view[1] / TILE) + 1)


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
    def __init__(self, view=VIEW):
        self.view = tuple(view)
        self.surface = pygame.Surface(self.view)
        self.ambient = BLACK
        self.lights = []

        # Sjónlínumaskar, 1 px á tile (floor.w × floor.h)
        self._vis_mask = None
        self._seen_mask = None          # hefur sést en er utan sjónlínu
        self._vis_ref = None            # mengið sem vis_mask var byggður úr
        self.floor = None

        vt = _view_tiles(self.view)
        self._window = pygame.Surface(vt)
        self._scaled = pygame.Surface((vt[0] * TILE, vt[1] * TILE))

        self._bases = {}                # litur -> grunnmynd
        self._radial = {}               # (radíus, litur) -> Surface
        self._clipped = {}              # (radíus, litur, x, y) -> (tiles, Surface)

    # ── Sjónlína ──────────────────────────────────
    def set_visibility(self, floor, visible, seen):
        """Endurbyggir maskana; kallað aðeins þegar sjónlína breytist."""
        size = (floor.w, floor.h)
        if self._vis_mask is None or self._vis_mask.get_size() != size:
            self._vis_mask = pygame.Surface(size)
            self._seen_mask = pygame.Surface(size)
        vis, seen_mask = self._vis_mask, self._seen_mask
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
        self._vis_ref = visible
        self.floor = floor

    def clear_visibility(self):
        self._vis_mask = None
        self._seen_mask = None
        self._vis_ref = None
        self.floor = None

    @property
    def has_visibility(self):
        return self._vis_mask is not None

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
            if len(self._bases) >= BASE_CACHE_MAX:
                self._bases.clear()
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
            if len(self._radial) >= RADIAL_CACHE_MAX:
                self._radial.clear()
            img = pygame.transform.smoothscale(self._base(color), (2 * r, 2 * r))
            self._radial[key] = img
        return img

    def _clipped_image(self, light, r):
        """Geislamynd klippt við light.tiles (tile utan mengisins svört)."""
        rx, ry = int(round(light.x)), int(round(light.y))
        key = (r, light.color, rx, ry)
        entry = self._clipped.get(key)
        if entry is not None and entry[0] is light.tiles:
            return entry[1]
        img = self.radial(r, light.color).copy()
        left, top = rx - r, ry - r
        tx0, ty0 = left // TILE, top // TILE
        tx1, ty1 = (rx + r) // TILE, (ry + r) // TILE
        nw, nh = tx1 - tx0 + 1, ty1 - ty0 + 1
        small = pygame.Surface((nw, nh))
        small.fill(BLACK)
        tiles = light.tiles
        for ty in range(ty0, ty1 + 1):
            for tx in range(tx0, tx1 + 1):
                if (tx, ty) in tiles:
                    small.set_at((tx - tx0, ty - ty0), WHITE)
        scaled = pygame.transform.scale(small, (nw * TILE, nh * TILE))
        mask = pygame.Surface(img.get_size())
        mask.fill(BLACK)
        mask.blit(scaled, (tx0 * TILE - left, ty0 * TILE - top))
        img.blit(mask, (0, 0), special_flags=pygame.BLEND_RGB_MULT)
        if len(self._clipped) >= CLIPPED_CACHE_MAX:
            self._clipped.clear()
        self._clipped[key] = (tiles, img)       # tilvísun í mengið fylgir færslunni
        return img

    # ── Teikning ──────────────────────────────────
    def _apply_mask(self, mask, ox, oy, flags, tint=None):
        """Sker út þann hluta masks sem sýnin nær yfir, skalar ×TILE og leggur
        yfir lightmap. Það sem er utan hæðar verður svart."""
        tx0, ty0 = ox // TILE, oy // TILE
        window = self._window
        window.fill(BLACK)
        window.blit(mask, (-tx0, -ty0))
        scaled = self._scaled
        pygame.transform.scale(window, scaled.get_size(), scaled)
        if tint is not None:
            scaled.fill(tint, special_flags=pygame.BLEND_RGB_MULT)
        self.surface.blit(scaled, (tx0 * TILE - ox, ty0 * TILE - oy), special_flags=flags)

    def render(self, offset):
        """Teiknar lightmap (ambient + ljós + sjónlínumaski) í self.surface."""
        ox, oy = int(offset[0]), int(offset[1])
        lm = self.surface
        vw, vh = self.view
        lm.fill(self.ambient)
        add = pygame.BLEND_RGB_ADD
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
            else:
                img = self._clipped_image(light, r)
            lm.blit(img, (cx - r, cy - r), special_flags=add)

        if self._vis_mask is not None:
            self._apply_mask(self._vis_mask, ox, oy, pygame.BLEND_RGB_MULT)
            half = tuple(int(c * SEEN_AMBIENT_FRACTION) for c in self.ambient)
            self._apply_mask(self._seen_mask, ox, oy, pygame.BLEND_RGB_ADD, tint=half)
        return lm

    def apply(self, surf, offset):
        """Teiknar lightmap og margfaldar yfir surf (lag 2)."""
        lm = self.render(offset)
        surf.blit(lm, (0, 0), special_flags=pygame.BLEND_RGB_MULT)
