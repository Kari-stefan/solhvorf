"""Rúnatáknin (kafli 10 og 23, `RUNE_GLYPHS`): teikniföll.

Hver færsla í RUNE_GLYPHS er strik (x1, y1, x2, y2) á hnitaneti sem er 4
einingar á breidd og 6 á hæð.

`draw_glyph` er hreint teiknifall án ástands (búð, pása). P15 bætir við
stóru, glóandi táknunum á rúnaspjöldum, í búð og pásu:
`draw_glyph_bold` (þykk strik með rúnnuðum samskeytum og ljósari kjarna),
`glyph_image` (táknið sem mynd, í cache) og `glyph_glow` (bjarmi
táknsins sem mynd, í cache; kallandinn lætur hann púlsa með set_alpha).

v3 · V13: `draw_glyph_px` teiknar táknið með ferningspenna á 2 px neti viðmótsins
(HUD), og `glyph_glow` er þrepaður bjarmi (widgets.stepped_glow) í stað smoothscale.
`draw_glyph` er óbreytt (próf festa það).
"""

import pygame

from ..config import RARITY_COLORS, RUNE_GLYPHS, RUNES
from .widgets import GLOW_ALPHAS, PX, snap, stepped_glow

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


def _line_cells(c0, c1):
    """Reitir á línu milli reitanna c0 og c1 (Bresenham), báðir endar með."""
    x0, y0 = c0
    x1, y1 = c1
    dx, dy = abs(x1 - x0), -abs(y1 - y0)
    sx = 1 if x0 < x1 else -1
    sy = 1 if y0 < y1 else -1
    err = dx + dy
    out = []
    while True:
        out.append((x0, y0))
        if x0 == x1 and y0 == y1:
            return out
        e2 = 2 * err
        if e2 >= dy:
            err += dy
            x0 += sx
        if e2 <= dx:
            err += dx
            y0 += sy


def draw_glyph_px(surf, rune_id, rect, color, pen=PX, unit=None):
    """v3 · V13: rúnin í `rect` með ferningspenna (`pen` × `pen` px) á `pen` px neti.

    Einingin er heil tala reita (`unit`, sjálfgefið sú stærsta sem kemst fyrir); táknið
    (4 × 6 einingar, endapunktar með) er miðjað í rect á netinu og klippt við rect.
    Skilar rammanum sem táknið fyllir.
    """
    rect = pygame.Rect(rect)
    pen = max(1, int(pen))
    if unit is None:
        unit = int(min((rect.w // pen - 1) / GRID_W, (rect.h // pen - 1) / GRID_H))
    unit = max(1, int(unit))
    gw, gh = (GRID_W * unit + 1) * pen, (GRID_H * unit + 1) * pen
    ox = (rect.x + (rect.w - gw) // 2) // pen * pen
    oy = (rect.y + (rect.h - gh) // 2) // pen * pen
    color = pygame.Color(color)
    old_clip = surf.get_clip()
    surf.set_clip(rect.clip(old_clip))
    try:
        cells = set()
        for x1, y1, x2, y2 in RUNE_GLYPHS[rune_id]:
            c0 = (int(round(x1 * unit)), int(round(y1 * unit)))
            c1 = (int(round(x2 * unit)), int(round(y2 * unit)))
            cells.update(_line_cells(c0, c1))
        for cx, cy in cells:
            surf.fill(color, (ox + cx * pen, oy + cy * pen, pen, pen))
    finally:
        surf.set_clip(old_clip)
    return pygame.Rect(ox, oy, gw, gh)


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


def glow_steps(pad):
    """V13: þrjú þrep bjarmans (px út frá striki), jafnt dreifð að `pad`, á 2 px neti."""
    n = len(GLOW_ALPHAS)
    return tuple(max(PX, snap(pad * (i + 1) / n)) for i in range(n))


def glyph_glow(rune_id, size, color, width=6, unit=None, spread=10, strength=2):
    """Bjarmi táknsins í `color` (cache).

    Myndin er size + 2 × glow_pad(spread) á hvorn veg; táknið sjálft situr í
    (glow_pad, glow_pad). v3 · V13: bjarminn er þrepaður (widgets.stepped_glow, þrjú
    þrep út að glow_pad, alpha GLOW_ALPHAS) í stað smoothscale; `strength` er hunsað.
    """
    key = (rune_id, tuple(size), tuple(pygame.Color(color)), width, unit, spread, strength)
    img = _GLOW_CACHE.get(key)
    if img is not None:
        return img
    pad = glow_pad(spread)
    w, h = size
    c = pygame.Color(color)
    base = pygame.Surface((w, h), pygame.SRCALPHA)
    base.fill((c.r, c.g, c.b, 0))
    _stroke(base, c, _segments(rune_id, pygame.Rect(0, 0, w, h), unit), width)
    img = stepped_glow(base, c, pad, steps=glow_steps(pad))
    return _cache_put(_GLOW_CACHE, key, img)
