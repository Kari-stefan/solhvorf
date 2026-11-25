"""Minimap: kort yfir herbergi sem hafa sést (kafli 14, HUD-eining 4, og
„Skjár: Pása og kort“).

Lítið kort í HUD (3 px á tile) sem fylgir Sunnu, og stórt kort í pásu
(4 px á tile) og meðan Tab er haldið (8 px á tile). Má flytja inn úr
world/ og config, ekki úr states/.
"""

import pygame

from ..config import COLORS, TILE, UI
from .layout import HUD, MINIMAP_SCALE, ROOM_COLORS
from .widgets import BORDER_PX, draw_panel

ROOM_OUTLINE_PX = 1
CURRENT_FILL_DIM = 0.5          # fylling núverandi herbergis: litur tegundar blandaður til hálfs við spjaldið
DOT_MIN_PX = 3                  # punktur Sunnu er minnst 3 × 3 px
DOT_BORDER_PX = 1               # dökk brún um punktinn svo hann sjáist á fylltu herbergi


def _room_color(room):
    return pygame.Color(ROOM_COLORS.get(room.type, UI["text_dim"]))


def _room_visible(room, reveal_all):
    return reveal_all or room.state != "unseen"


class Minimap:
    def __init__(self, assets):
        self.assets = assets
        self._tiles_cache_key = None
        self._tiles_cache = None

    # ── Hjálparföll ───────────────────────────────
    @staticmethod
    def small_rect():
        return pygame.Rect(HUD["minimap"]["rect"])

    @staticmethod
    def small_view_offset(floor, player_pos, scale=MINIMAP_SCALE):
        """Hliðrun (px í kortinu) efra vinstra horns sýnar litla kortsins.

        Sunna er í miðju, klemmt við jaðra hæðar. Ef hæðin er minni en
        ramminn er hún miðjuð.
        """
        rect = Minimap.small_rect()
        map_w, map_h = floor.w * scale, floor.h * scale

        def axis(center, size, view):
            if size <= view:
                return (size - view) / 2
            return max(0, min(size - view, center - view / 2))

        px = player_pos[0] / TILE * scale
        py = player_pos[1] / TILE * scale
        return int(round(axis(px, map_w, rect.w))), int(round(axis(py, map_h, rect.h)))

    @staticmethod
    def _draw_rooms(surf, floor, player_pos, ox, oy, scale, reveal_all):
        current = floor.room_at(player_pos) if player_pos is not None else None
        for room in floor.rooms:
            if not _room_visible(room, reveal_all):
                continue
            r = pygame.Rect(ox + room.x * scale, oy + room.y * scale,
                            room.w * scale, room.h * scale)
            color = _room_color(room)
            if room is current:     # dempuð fylling eins og á mynd 1; útlínan í lit tegundar
                pygame.draw.rect(surf, color.lerp(pygame.Color(UI["panel"]), CURRENT_FILL_DIM), r)
            pygame.draw.rect(surf, color, r, ROOM_OUTLINE_PX)

    @staticmethod
    def _draw_dot(surf, player_pos, ox, oy, scale):
        if player_pos is None:
            return
        size = max(DOT_MIN_PX, scale)
        cx = ox + int(player_pos[0] / TILE * scale)
        cy = oy + int(player_pos[1] / TILE * scale)
        dot = pygame.Rect(0, 0, size, size)
        dot.center = (cx, cy)
        pygame.draw.rect(surf, pygame.Color(COLORS["bg"]),
                         dot.inflate(2 * DOT_BORDER_PX, 2 * DOT_BORDER_PX))
        pygame.draw.rect(surf, pygame.Color(COLORS["lamp"]), dot)

    # ── Lítið kort (HUD-eining 4) ─────────────────
    def draw_small(self, surf, floor, player_pos, reveal_all=False):
        rect = self.small_rect()
        draw_panel(surf, rect)
        if floor is None:
            return
        inner = rect.inflate(-2 * BORDER_PX, -2 * BORDER_PX)
        vx, vy = self.small_view_offset(floor, player_pos)
        ox, oy = rect.x - vx, rect.y - vy
        old_clip = surf.get_clip()
        surf.set_clip(inner.clip(old_clip) if old_clip else inner)
        try:
            self._draw_rooms(surf, floor, player_pos, ox, oy, MINIMAP_SCALE, reveal_all)
            self._draw_dot(surf, player_pos, ox, oy, MINIMAP_SCALE)
        finally:
            surf.set_clip(old_clip)

    # ── Stórt kort (pása og Tab) ──────────────────
    def _tiles_layer(self, floor, scale, reveal_all):
        """Gólf-tile sem hafa sést (eða öll), fyllt dimmum lit; í cache.

        `floor.seen` stækkar aðeins, svo stærð þess dugar sem lykill.
        """
        key = (id(floor), scale, bool(reveal_all), len(floor.seen))
        if key == self._tiles_cache_key and self._tiles_cache is not None:
            return self._tiles_cache
        layer = pygame.Surface((floor.w * scale, floor.h * scale), pygame.SRCALPHA)
        layer.fill((0, 0, 0, 0))
        color = pygame.Color(UI["line"])
        if reveal_all:
            tiles = ((tx, ty) for ty in range(floor.h) for tx in range(floor.w))
        else:
            tiles = floor.seen
        for tx, ty in tiles:
            if floor.is_floor_tile(tx, ty):
                layer.fill(color, (tx * scale, ty * scale, scale, scale))
        self._tiles_cache_key = key
        self._tiles_cache = layer
        return layer

    def draw_large(self, surf, rect, floor, player_pos, scale, reveal_all=False):
        if floor is None:
            return
        rect = pygame.Rect(rect)
        map_w, map_h = floor.w * scale, floor.h * scale
        ox = rect.x + (rect.w - map_w) // 2
        oy = rect.y + (rect.h - map_h) // 2
        surf.blit(self._tiles_layer(floor, scale, reveal_all), (ox, oy))
        self._draw_rooms(surf, floor, player_pos, ox, oy, scale, reveal_all)
        self._draw_dot(surf, player_pos, ox, oy, scale)

