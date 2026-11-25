"""Renderer: teiknar heiminn í lögum (kafli 15, laga-taflan).

Lag 0 gólf og veggir, lag 1 verur raðaðar eftir y, (lög 2–3 í M3),
lag 4 skölun 640 × 360 → 1280 × 720. Lög 5–7 teikna game states sjálf.

M2: sjónlínumaski (1 px á tile) margfaldaður yfir heiminn. Hann færist
yfir í LightMap í M3 og er því hafður í afmörkuðum föllum hér.
"""

import math

import pygame

from ..config import TILE, VIEW, WINDOW

BLACK = (0, 0, 0)

# ── Sjónlínumaski (kafli 13 og 15), ekki í config.py ──
FOG_VISIBLE = (255, 255, 255)       # í sjónlínu: full birta
FOG_SEEN_LEVEL = 128                # sést áður: hálf birta
FOG_SEEN = (FOG_SEEN_LEVEL,) * 3
FOG_UNSEEN = BLACK                  # ókannað: svart
# Fjöldi tiles sem sýnin getur snert (+1 vegna hliðrunar sem er ekki deilanleg með TILE)
FOG_VIEW_TILES = (math.ceil(VIEW[0] / TILE) + 1, math.ceil(VIEW[1] / TILE) + 1)


class Renderer:
    def __init__(self, assets):
        self.assets = assets
        self.world = pygame.Surface(VIEW)
        self._fog_mask = None           # 1 px á tile (floor.w × floor.h)
        self._fog_floor = None          # hæðin sem maskinn tilheyrir
        self._fog_window = pygame.Surface(FOG_VIEW_TILES)
        self._fog_scaled = pygame.Surface(
            (FOG_VIEW_TILES[0] * TILE, FOG_VIEW_TILES[1] * TILE))

    # ── Sjónlína ──────────────────────────────────
    def set_visibility(self, floor, visible, seen):
        """Endurbyggir maskann; kallað aðeins þegar sjónlína breytist."""
        mask = self._fog_mask
        if mask is None or mask.get_size() != (floor.w, floor.h):
            mask = pygame.Surface((floor.w, floor.h))
            self._fog_mask = mask
        mask.fill(FOG_UNSEEN)
        w, h = floor.w, floor.h
        set_at = mask.set_at
        for tx, ty in seen:
            if 0 <= tx < w and 0 <= ty < h:
                set_at((tx, ty), FOG_SEEN)
        for tx, ty in visible:
            if 0 <= tx < w and 0 <= ty < h:
                set_at((tx, ty), FOG_VISIBLE)
        self._fog_floor = floor

    def clear_visibility(self):
        self._fog_mask = None
        self._fog_floor = None

    def has_fog_for(self, floor):
        return floor is not None and self._fog_floor is floor

    def _apply_fog(self, world, ox, oy):
        """Sker út þann hluta maskans sem sýnin nær yfir, skalar ×TILE og
        margfaldar yfir heiminn. Það sem er utan hæðar verður svart."""
        tx0 = ox // TILE
        ty0 = oy // TILE
        window = self._fog_window
        window.fill(FOG_UNSEEN)
        window.blit(self._fog_mask, (-tx0, -ty0))
        pygame.transform.scale(window, self._fog_scaled.get_size(), self._fog_scaled)
        world.blit(self._fog_scaled, (tx0 * TILE - ox, ty0 * TILE - oy),
                   special_flags=pygame.BLEND_RGB_MULT)

    # ── Heimurinn ─────────────────────────────────
    def draw_world(self, screen, floor, entities, camera, alpha, fog=True):
        world = self.world
        ox, oy = camera.offset(alpha)
        cam = (ox, oy)

        # Lag 0: gólf og veggir, eitt blit.
        world.fill(BLACK)
        if floor is not None and floor.surface is not None:
            world.blit(floor.surface, (-ox, -oy))

        # Lag 1: hlutir og verur, raðað eftir y.
        alive = sorted((e for e in entities if e.alive), key=lambda e: e.pos.y)
        for e in alive:
            e.draw(world, cam, alpha)

        # Lag 2 (lightmap, BLEND_RGB_MULT) kemur í M3.
        # Lag 3 (emissive, BLEND_RGB_ADD) kemur í M3; þangað til teikna verur
        # emissive-lagið sitt beint hér.
        for e in alive:
            e.draw_emissive(world, cam, alpha)

        # Sjónlínumaski (M2; verður hluti af LightMap í M3).
        if fog and self.has_fog_for(floor):
            self._apply_fog(world, ox, oy)

        # Lag 4: skölun ×2 (nearest).
        pygame.transform.scale(world, WINDOW, screen)
