"""FloatTexts (v3 · V10, E2.1 og E2.4): orð og tölur sem svífa upp í heiminum.

„Ósæranlegur“ yfir veru sem höggið hafði engin áhrif á og „−25“/„+30“ frá Sunnu þegar
lýsið breytist um 6 eða meira í einu. Sama hreyfing og damage-tölur (kafli 16): byrjar
`float_lift_px` yfir staðnum, rís `float_rise_px` heims-px á `float_ms` (ease-out) og
dofnar í lokin (ease-in). Eigið pool með `float_pool` færslum (POOLS["damage_numbers"]
óbreytt); fullt pool endurnýtir elstu færsluna. Myndirnar eru í cache eftir (texti,
stærð, litur): teiknað einu sinni, blittað svo. Texti án sléttunar, með dökkri útlínu.
"""

import pygame
from pygame.math import Vector2

from ..config import OUTLINE, SCALE
from ..core.easing import ease_in_cubic, ease_out_cubic
from ..core.pool import ObjectPool
from . import G

MS_PER_S = 1000.0
ALPHA_MAX = 255
IMAGE_CACHE_MAX = 64
OUTLINE_PX = SCALE                  # útlínan er einn heimspixill (2 px á skjánum)
_OFFSETS = tuple((dx * OUTLINE_PX, dy * OUTLINE_PX)
                 for dx, dy in ((-1, 0), (1, 0), (0, -1), (0, 1)))


class FloatText:
    """Ein færsla í poolinu: texti, staður (heims-px), stærð, litur og aldur (ms)."""

    def __init__(self):
        self.text = ""
        self.pos = Vector2(0, 0)
        self.size = 18
        self.color = "#FFFFFF"
        self.age_ms = 0.0
        self.alive = False

    def reset(self, text, pos, color, size):
        self.text = str(text)
        self.pos = Vector2(pos)
        self.color = color
        self.size = int(size)
        self.age_ms = 0.0
        self.alive = True
        return self

    @property
    def t(self):
        return min(1.0, self.age_ms / G("float_ms"))

    @property
    def rise(self):
        return G("float_rise_px") * ease_out_cubic(self.t)

    @property
    def alpha(self):
        return max(0, int(round(ALPHA_MAX * (1.0 - ease_in_cubic(self.t)))))

    def world_pos(self):
        return Vector2(self.pos.x, self.pos.y - G("float_lift_px") - self.rise)


class FloatTexts:
    def __init__(self, assets):
        self.assets = assets
        self.pool = ObjectPool(FloatText, G("float_pool"))
        self._cache = {}

    @property
    def count(self):
        return len(self.pool.active)

    @property
    def entries(self):
        return list(self.pool.active)

    def spawn(self, text, pos, color, size=None):
        entry = self.pool.acquire(steal=lambda e: True)
        if entry is None:
            return None
        return entry.reset(text, pos, color, G("float_size") if size is None else size)

    def update(self, dt):
        """Rauntími (eins og damage-tölur): heldur áfram í hit stop."""
        ms = dt * MS_PER_S
        life = G("float_ms")
        for entry in self.pool.active:
            entry.age_ms += ms
            if entry.age_ms >= life:
                entry.alive = False
        self.pool.release_dead()

    def clear(self):
        for entry in self.pool.active:
            entry.alive = False
        self.pool.release_dead()

    def image(self, text, size, color):
        key = (text, int(size), color)
        img = self._cache.get(key)
        if img is not None:
            return img
        if len(self._cache) >= IMAGE_CACHE_MAX:
            self._cache.clear()
        font = self.assets.font(int(size))
        body = font.render(text, False, pygame.Color(color))
        edge = font.render(text, False, pygame.Color(OUTLINE))
        w, h = body.get_size()
        pad = OUTLINE_PX
        img = pygame.Surface((w + 2 * pad, h + 2 * pad), pygame.SRCALPHA)
        img.fill((0, 0, 0, 0))
        for ox, oy in _OFFSETS:
            img.blit(edge, (pad + ox, pad + oy))
        img.blit(body, (pad, pad))
        self._cache[key] = img
        return img

    @staticmethod
    def screen_pos(entry, cam):
        wp = entry.world_pos()
        return ((wp.x - cam[0]) * SCALE, (wp.y - cam[1]) * SCALE)

    def draw(self, surf, cam):
        if self.assets is None:
            return
        for entry in self.pool.active:
            a = entry.alpha
            if a <= 0:
                continue
            img = self.image(entry.text, entry.size, entry.color)
            x, y = self.screen_pos(entry, cam)
            rect = img.get_rect(center=(round(x), round(y)))
            if a < ALPHA_MAX:
                img.set_alpha(a)
                surf.blit(img, rect)
                img.set_alpha(None)
            else:
                surf.blit(img, rect)
