"""Rúnatáknin (kafli 10 og 23, `RUNE_GLYPHS`): teikniföll.

Hver færsla í RUNE_GLYPHS er strik (x1, y1, x2, y2) á hnitaneti sem er 4
einingar á breidd og 6 á hæð.

`draw_glyph` er hreint teiknifall án ástands (HUD, búð, pása). P15 bætir við
stóru, glóandi táknunum á rúnaspjöldum, í búð og pásu:
`draw_glyph_bold` (þykk strik með rúnnuðum samskeytum og ljósari kjarna),
`glyph_image` (táknið sem mynd, í cache) og `glyph_glow` (mjúkur bjarmi
táknsins sem mynd, í cache; kallandinn lætur hann púlsa með set_alpha).
"""

import pygame

from ..config import RARITY_COLORS, RUNE_GLYPHS, RUNES

GRID_W = 4                  # hnitanetið: 4 einingar á breidd
GRID_H = 6                  # og 6 á hæð

# ── P15: stór og glóandi tákn ─────────────────────
GLYPH_CACHE_MAX = 160       # mest svona margar myndir í hvorri cache (tæmt ef fer yfir)
GLOW_PAD_PER_SPREAD = 2     # bjarmamynd nær spread × 2 px út fyrir táknið
GLOW_EXTRA_WIDTH = 4        # bjarminn er teiknaður með þykkari strikum en táknið
CORE_WHITE = (255, 255, 255)

_IMAGE_CACHE = {}
_GLOW_CACHE = {}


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


def _segments(rune_id, rect, unit):
    rect = pygame.Rect(rect)
    if unit is None:
        unit = min(rect.w / GRID_W, rect.h / GRID_H)
    ox = rect.x + (rect.w - GRID_W * unit) / 2
    oy = rect.y + (rect.h - GRID_H * unit) / 2
    return [((ox + x1 * unit, oy + y1 * unit), (ox + x2 * unit, oy + y2 * unit))
            for x1, y1, x2, y2 in RUNE_GLYPHS[rune_id]]


def _stroke(surf, color, segs, width):
    """Strik með rúnnuðum endum (hringur á hverjum enda), svo samskeyti lokist."""
    r = max(1, width // 2)
    for a, b in segs:
        pygame.draw.line(surf, color, a, b, width)
    if width >= 3:
        for a, b in segs:
            for p in (a, b):
                pygame.draw.circle(surf, color, (round(p[0]), round(p[1])), r)


def draw_glyph_bold(surf, rune_id, rect, color, width=6, unit=None, core=0.55,
                    core_width=2):
    """Þykkt tákn: strik í `color` með rúnnuðum samskeytum og ljósari kjarna.

    Kjarninn (core_width px) er `color` blandaður `core` í átt að hvítu; ytri
    brún striksins er alltaf nákvæmlega `color`. core=0 sleppir kjarnanum.
    Klippt við rect eins og draw_glyph.
    """
    rect = pygame.Rect(rect)
    color = pygame.Color(color)
    segs = _segments(rune_id, rect, unit)
    old_clip = surf.get_clip()
    surf.set_clip(rect.clip(old_clip))
    try:
        _stroke(surf, color, segs, width)
        if core > 0 and core_width > 0 and core_width < width:
            light = color.lerp(CORE_WHITE, min(1.0, core))
            _stroke(surf, light, segs, core_width)
    finally:
        surf.set_clip(old_clip)


def _cache_put(cache, key, img):
    if len(cache) >= GLYPH_CACHE_MAX:
        cache.clear()
    cache[key] = img
    return img


def glyph_image(rune_id, size, color, width=6, unit=None, core=0.55, core_width=2):
    """Þykka táknið (draw_glyph_bold) á gegnsærri mynd af stærð `size` (cache)."""
    key = (rune_id, tuple(size), tuple(pygame.Color(color)), width, unit, core, core_width)
    img = _IMAGE_CACHE.get(key)
    if img is None:
        img = pygame.Surface(size, pygame.SRCALPHA)
        img.fill((0, 0, 0, 0))
        draw_glyph_bold(img, rune_id, img.get_rect(), color, width, unit, core, core_width)
        _cache_put(_IMAGE_CACHE, key, img)
    return img


def glow_pad(spread):
    """Hve langt bjarmamynd nær út fyrir rammann sem táknið er teiknað í."""
    return spread * GLOW_PAD_PER_SPREAD


def glyph_glow(rune_id, size, color, width=6, unit=None, spread=10, strength=2):
    """Mjúkur bjarmi táknsins í `color` (cache).

    Myndin er size + 2 × glow_pad(spread) á hvorn veg; táknið sjálft situr í
    (glow_pad, glow_pad). Bjarminn er táknið (með þykkari strikum) smækkað og
    stækkað aftur (óskýrt), lagt `strength` sinnum saman.
    """
    key = (rune_id, tuple(size), tuple(pygame.Color(color)), width, unit, spread, strength)
    img = _GLOW_CACHE.get(key)
    if img is not None:
        return img
    pad = glow_pad(spread)
    w, h = size
    out_size = (w + 2 * pad, h + 2 * pad)
    c = pygame.Color(color)
    base = pygame.Surface(out_size, pygame.SRCALPHA)
    base.fill((c.r, c.g, c.b, 0))      # gegnsætt í sama lit: óskýran dökknar ekki
    segs = _segments(rune_id, pygame.Rect(pad, pad, w, h), unit)
    _stroke(base, pygame.Color(color), segs, width + GLOW_EXTRA_WIDTH)
    img = pygame.Surface(out_size, pygame.SRCALPHA)
    img.fill((c.r, c.g, c.b, 0))
    for k in (max(2, spread // 2), max(3, spread)):
        small = pygame.transform.smoothscale(
            base, (max(1, out_size[0] // k), max(1, out_size[1] // k)))
        blur = pygame.transform.smoothscale(small, out_size)
        for _ in range(strength):
            img.blit(blur, (0, 0))
    return _cache_put(_GLOW_CACHE, key, img)
