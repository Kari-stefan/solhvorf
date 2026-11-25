"""Props: kyrrstæðir hlutir í heiminum (kafli 20, „Entities og hlutir“).

M2: Prop (grunnklasi), Stairs (stigi niður) og Gate (hlið Boss-salar og
hurðir bardagaherbergja). Eldstæði og tunnur koma í M3.
"""

import pygame
from pygame.math import Vector2

from ..config import PALETTE, TILE
from .entity import Entity

# ── Fastar úr kafla 15 („Tiles, ljós og lög“), ekki í config.py ──
BAR_COLOR = PALETTE["s"]         # rimlar: #B9BED0
GATE_BEAM_COLOR = PALETTE["y"]   # slá hliðs: #FFD166
BAR_W = 2                        # breidd rimla í px
BAR_SPACING = 4                  # rimill á 4 px fresti
BAR_OFFSET = 1                   # fyrsti rimill 1 px frá brún tile
BEAM_H = 2                       # hæð þverslár í px

PROP_RADIUS = TILE / 2           # sprite (16 × 16) miðjað um pos


class Prop(Entity):
    """Kyrrstæður hlutur sem má nota með E: interact(player)."""

    prompt_key = None            # lykill í strings.PROMPTS; None = ekki hægt að nota

    def __init__(self, pos, radius=PROP_RADIUS, sprite=None):
        super().__init__(pos, radius=radius, sprite=sprite)

    def interact(self, player):
        pass

    def draw(self, surf, cam, alpha):
        # Props hoppa ekki og hafa engan skugga.
        if not self.sprite or Entity.assets is None:
            return
        sx, sy = self.screen_pos(cam, alpha)
        img = self.sprite_image()
        surf.blit(img, self.sprite_topleft(img, sx, sy))


class Stairs(Prop):
    """Stigi niður á næstu hæð."""

    prompt_key = "stairs"

    def __init__(self, pos, on_use=None):
        super().__init__(pos, sprite="stigi")
        self.on_use = on_use

    def interact(self, player):
        if self.on_use is not None:
            self.on_use()


class Gate(Prop):
    """Hlið Boss-salar (kind "gate") eða hurð bardagaherbergis (kind "door").

    Lokað hlið setur dyra-tile-in tvö í `floor.blocked`, sem stöðvar
    hreyfingu, sjónlínu og FlowField (þau lesa öll `floor.is_wall`).
    """

    def __init__(self, floor, tiles, kind="door", closed=False):
        self.floor = floor
        self.tiles = [tuple(t) for t in tiles]
        self.kind = kind
        cx = sum(tx for tx, _ in self.tiles) / len(self.tiles)
        cy = sum(ty for _, ty in self.tiles) / len(self.tiles)
        pos = Vector2((cx + 0.5) * TILE, (cy + 0.5) * TILE)
        super().__init__(pos)
        self.closed = False
        if closed:
            self.close()

    def close(self):
        self.closed = True
        self.floor.blocked.update(self.tiles)

    def open(self):
        self.closed = False
        self.floor.blocked.difference_update(self.tiles)

    def draw(self, surf, cam, alpha):
        if not self.closed:
            return                   # opið: dyra-tile-ið sést í gólfmyndinni
        bar = pygame.Color(BAR_COLOR)
        beam = pygame.Color(GATE_BEAM_COLOR)
        for tx, ty in self.tiles:
            px = tx * TILE - cam[0]
            py = ty * TILE - cam[1]
            for x in range(BAR_OFFSET, TILE, BAR_SPACING):
                surf.fill(bar, (px + x, py, BAR_W, TILE))
            if self.kind == "gate":
                surf.fill(beam, (px, py + (TILE - BEAM_H) // 2, TILE, BEAM_H))
