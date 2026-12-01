"""Miðunarör (v3 · V40, skref 2): með stýripinna sést 5 × 5 ör 20 px frá Sunnu í
miðunarátt, á emissive-laginu, án sléttunar. 16 áttir eru bakaðar einu sinni (cache á
klasanum); án pinna teiknar viðbótin ekkert.
"""

import math

import pygame

from ..config import PALETTE
from ..core import pad as _pad
from . import Addon

ARROW_COLOR = PALETTE["Y"]          # ljós, ekki rauð (rautt = hætta)
ARROW_SIZE = 5
# Örin til hægri (0°) í 5 × 5: oddur í miðju hægra megin
ARROW_GRID = (
    "#....",
    ".##..",
    "..###",
    ".##..",
    "#....",
)


def _bake(index, dirs):
    """Örin snúin um index × 360 / dirs gráður (næsti pixill, engin sléttun)."""
    surf = pygame.Surface((ARROW_SIZE, ARROW_SIZE))
    surf.fill((0, 0, 0))
    color = pygame.Color(ARROW_COLOR)
    a = 2 * math.pi * index / dirs
    ca, sa = math.cos(a), math.sin(a)
    c = (ARROW_SIZE - 1) / 2
    for y in range(ARROW_SIZE):
        for x in range(ARROW_SIZE):
            # sýnataka aftur á bak: hvaða pixill grunngridsins lendir hér
            dx, dy = x - c, y - c
            sx = round(c + dx * ca - dy * sa)
            sy = round(c + dx * sa + dy * ca)
            if 0 <= sx < ARROW_SIZE and 0 <= sy < ARROW_SIZE and ARROW_GRID[sy][sx] == "#":
                surf.set_at((x, y), color)
    return surf


class AimArrowAddon(Addon):
    order = 160
    _cache = {}                     # átt -> Surface (16 áttir, bakaðar einu sinni)

    @classmethod
    def arrow(cls, index):
        dirs = int(_pad.spec("arrow_dirs"))
        index %= dirs
        img = cls._cache.get(index)
        if img is None:
            img = cls._cache[index] = _bake(index, dirs)
        return img

    def _state(self):
        run = self.run
        game = getattr(run, "game", None)
        inp = getattr(game, "input", None)
        player = getattr(run, "player", None)
        if inp is None or player is None or getattr(inp, "device", "kbm") != "pad":
            return None
        if getattr(player, "dead", False):
            return None
        d = pygame.math.Vector2(player.aim) - player.pos
        if d.length_squared() <= 0:
            return None
        return player, d.normalize()

    def draw_emissive(self, surf, cam, alpha):
        state = self._state()
        if state is None:
            return
        player, d = state
        dirs = int(_pad.spec("arrow_dirs"))
        ang = math.atan2(-d.y, d.x)
        index = int(round(ang / (2 * math.pi) * dirs)) % dirs
        img = self.arrow(index)
        tip = player.pos + d * _pad.spec("arrow_dist")
        x = int(round(tip.x - cam[0])) - ARROW_SIZE // 2
        y = int(round(tip.y - cam[1])) - ARROW_SIZE // 2
        surf.blit(img, (x, y), special_flags=pygame.BLEND_RGB_ADD)


ADDON = AimArrowAddon
