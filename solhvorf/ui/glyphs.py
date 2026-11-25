"""Rúnatáknin (kafli 10 og 23, `RUNE_GLYPHS`): hreint teiknifall, ekkert ástand.

Hver færsla í RUNE_GLYPHS er strik (x1, y1, x2, y2) á hnitaneti sem er 4
einingar á breidd og 6 á hæð.
"""

import pygame

from ..config import RARITY_COLORS, RUNE_GLYPHS, RUNES

GRID_W = 4                  # hnitanetið: 4 einingar á breidd
GRID_H = 6                  # og 6 á hæð


def rarity_color(rune_id):
    """Litur rarity rúnarinnar (RARITY_COLORS) sem pygame.Color."""
    return pygame.Color(RARITY_COLORS[RUNES[rune_id]["rarity"]])


def draw_glyph(surf, rune_id, rect, color, width=2, unit=None):
    """Teiknar rúnina í `rect` með `pygame.draw.line` í `color` og `width`.

    Einingin er min(rect.w / 4, rect.h / 6) (eða `unit` ef gefin) og táknið er
    miðjað í rect. Teikningin er klippt við rect, svo ekkert lendir utan hans.
    Skilar rammanum sem táknið fyllir.
    """
    rect = pygame.Rect(rect)
    if unit is None:
        unit = min(rect.w / GRID_W, rect.h / GRID_H)
    gw, gh = GRID_W * unit, GRID_H * unit
    ox = rect.x + (rect.w - gw) / 2
    oy = rect.y + (rect.h - gh) / 2
    color = pygame.Color(color)
    old_clip = surf.get_clip()
    surf.set_clip(rect.clip(old_clip))
    try:
        for x1, y1, x2, y2 in RUNE_GLYPHS[rune_id]:
            pygame.draw.line(surf, color, (ox + x1 * unit, oy + y1 * unit),
                             (ox + x2 * unit, oy + y2 * unit), width)
    finally:
        surf.set_clip(old_clip)
    return pygame.Rect(round(ox), round(oy), round(gw), round(gh))
