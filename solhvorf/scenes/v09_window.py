"""Sena V09 (glugginn): tákn gluggans og miðunarkrossinn, til yfirferðar.

window_icon_cursor: á dökkum grunni (PALETTE "K") er táknið (make_icon, 32 × 32)
stækkað ×8 vinstra megin, og við hlið þess í raunstærð og helmingað í 16 × 16 (eins og
V31 notar það). Hægra megin er krossinn (ui_cursor) í kvörðum 1–4, efri röðin á dökkum
grunni og neðri röðin á ljósum reit (PALETTE "g"), svo útlínan sjáist á báðum.
"""

import pygame

from ..config import PALETTE
from ..core.window import ICON_BASE, cursor_surface, make_icon
from ..states.base import GameState
from . import scene

BG = "K"                            # dökkur grunnur
LIGHT = "g"                         # ljós reitur undir neðri röð krossanna
ICON_ZOOM = 8
ICON_POS = (96, 232)                # táknið ×8 (256 × 256)
ICON_SMALL_POS = (384, 344)         # 32 × 32 og 16 × 16 til hægri við það
ICON_SMALL_GAP = 16
CURSOR_SCALES = (1, 2, 3, 4)
CURSOR_X0 = 600                     # miðja fyrsta krossins
CURSOR_DX = 140
CURSOR_ROWS_Y = (300, 460)          # miðjur raðanna (dökk, ljós)
LIGHT_PAD = 12                      # ljósi reiturinn nær svona langt út fyrir krossinn


class _WindowSheet(GameState):
    """Aðeins sena: teiknar blaðið sem var búið til einu sinni."""

    def enter(self, **kwargs):
        self._img = None

    def _build(self, size):
        img = pygame.Surface(size)
        img.fill(pygame.Color(PALETTE[BG]))
        icon = make_icon()
        w, h = icon.get_size()
        img.blit(pygame.transform.scale(icon, (w * ICON_ZOOM, h * ICON_ZOOM)), ICON_POS)
        img.blit(icon, ICON_SMALL_POS)
        half = pygame.transform.scale(icon, (ICON_BASE, ICON_BASE))
        img.blit(half, (ICON_SMALL_POS[0] + w + ICON_SMALL_GAP,
                        ICON_SMALL_POS[1] + (h - ICON_BASE) // 2))
        light = pygame.Color(PALETTE[LIGHT])
        for i, s in enumerate(CURSOR_SCALES):
            cross = cursor_surface(s)
            cx = CURSOR_X0 + i * CURSOR_DX
            for row, cy in enumerate(CURSOR_ROWS_Y):
                r = cross.get_rect(center=(cx, cy))
                if row == 1:
                    img.fill(light, r.inflate(2 * LIGHT_PAD, 2 * LIGHT_PAD))
                img.blit(cross, r)
        self._img = img

    def draw(self, surf, alpha):
        if self._img is None:
            self._build(surf.get_size())
        surf.blit(self._img, (0, 0))


@scene("window_icon_cursor", steps=2)
def window_icon_cursor(game):
    """Tákn gluggans (×8, ×1, 16 × 16) og krossinn í kvörðum 1–4."""
    game.stack.switch(_WindowSheet(game))
