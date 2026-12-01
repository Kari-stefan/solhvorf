"""PixelFont: pixel-letur leiksins (v3 · V13) með sama viðmót og pygame.font.Font.

`PixelFont(face, scale)` teiknar stafina í `ui/font_data.py` (`"stort"` eða `"smatt"`)
þannig að hver pixill letursins verður `scale` × `scale` skjápixlar. Kóðinn notar það
eins og pygame-letur (`assets.font(n)`):

- `size(text)` → (scale × (summa breidda + gap × (n − 1)), scale × cell); engin kerning.
- `render(text, antialias, color, background=None)`: `antialias` er hunsað. Ein mynd á
  hvern lykil `(face, scale, text, rgba, bakgrunnur)` í SAMEIGINLEGU skyndiminni fyrir
  allt letur (mest `CACHE_MAX`; sú sem lengst hefur ekki verið notuð fer fyrst).
  `pygame.Color`, tuple og hex-strengur sama litar gefa sama lykil. Kallandi má EKKI
  breyta myndinni sem er skilað (t.d. `set_alpha`): hún er sameiginleg; afritið hana
  (`.copy()`) einu sinni í eigið skyndiminni ef þess þarf.
- `get_height()` = scale × cell; `get_linesize()` = scale × (cell + 1).

Óþekktur stafur verður 1 px breiður kassi (hæð hástafa).

v3 · V40: `render` og `size` senda textann fyrst í `ui/keylabels.render` (takkaheitin
fylgja bindingunni og tækinu); cache-lykillinn er textinn EFTIR skiptinguna. Með
sjálfgefnum tökkum og lyklaborði er textinn óbreyttur.
"""

from collections import OrderedDict

import pygame

from . import keylabels
from .font_data import FACES

CACHE_MAX = 512                 # myndir texta í sameiginlega skyndiminninu
UNKNOWN_W = 1                   # breidd kassans sem kemur í stað óþekkts stafs
WHITE = (255, 255, 255, 255)

_CACHE = OrderedDict()          # (face, scale, text, rgba, bg) -> Surface
_GLYPHS = {}                    # (face, scale, stafur) -> hvít mynd stafsins (alpha)


def cache_size():
    return len(_CACHE)


def clear_cache():
    _CACHE.clear()
    _GLYPHS.clear()


def _rgba(color):
    c = pygame.Color(color)
    return (c.r, c.g, c.b, c.a)


DESCENT = 2                     # raðir lághluta í báðum letrum (undir grunnlínu)


def _unknown_grid(data):
    """1 px breiður kassi í hæð hástafa, á grunnlínunni."""
    cell, cap = data["cell"], data["cap"]
    top = max(0, cell - DESCENT - cap)
    return ["#" * UNKNOWN_W if top <= r < top + cap else "." * UNKNOWN_W
            for r in range(cell)]


class PixelFont:
    """Pixel-letur `face` ("stort"/"smatt") skalað um heiltöluna `scale`."""

    def __init__(self, face, scale):
        if face not in FACES:
            raise ValueError(f"óþekkt letur: {face!r}")
        self.face = face
        self.scale = int(scale)
        if self.scale < 1:
            raise ValueError(f"scale verður að vera ≥ 1, fékk {scale!r}")
        self.data = FACES[face]
        self.cell = self.data["cell"]
        self.gap = self.data["gap"]
        self._glyphs = self.data["glyphs"]
        self._unknown = _unknown_grid(self.data)

    def __repr__(self):
        return f"PixelFont({self.face!r}, {self.scale})"

    # ── Mál ────────────────────────────────────────
    def grid(self, ch):
        """Grid stafsins (kassinn ef stafurinn er ekki til)."""
        return self._glyphs.get(ch, self._unknown)

    def has_glyph(self, ch):
        return ch in self._glyphs

    def glyph_width(self, ch):
        return len(self.grid(ch)[0])

    def text_width_px(self, text):
        """Breidd textans í pixlum letursins (án skölunar)."""
        if not text:
            return 0
        return sum(len(self.grid(ch)[0]) for ch in text) + self.gap * (len(text) - 1)

    def size(self, text):
        text = keylabels.render(str(text))          # ── V40 ──
        return (self.scale * self.text_width_px(text), self.scale * self.cell)

    def get_height(self):
        return self.scale * self.cell

    def get_linesize(self):
        return self.scale * (self.cell + 1)

    # ── Teikning ───────────────────────────────────
    def _glyph(self, ch):
        key = (self.face, self.scale, ch)
        img = _GLYPHS.get(key)
        if img is None:
            grid = self.grid(ch)
            s = self.scale
            img = pygame.Surface((len(grid[0]) * s, self.cell * s), pygame.SRCALPHA)
            img.fill((0, 0, 0, 0))
            for y, row in enumerate(grid):
                x = 0
                n = len(row)
                while x < n:            # samfelldar blekraðir í einni fyllingu
                    if row[x] != "#":
                        x += 1
                        continue
                    x0 = x
                    while x < n and row[x] == "#":
                        x += 1
                    img.fill(WHITE, (x0 * s, y * s, (x - x0) * s, s))
            _GLYPHS[key] = img
        return img

    def render(self, text, antialias=False, color=(255, 255, 255), background=None):
        text = keylabels.render(str(text))          # ── V40 ── á undan cache
        rgba = _rgba(color)
        bg = None if background is None else _rgba(background)
        key = (self.face, self.scale, text, rgba, bg)
        img = _CACHE.get(key)
        if img is not None:
            _CACHE.move_to_end(key)
            return img
        w, h = self.size(text)
        img = pygame.Surface((w, h), pygame.SRCALPHA)
        img.fill((0, 0, 0, 0))
        x = 0
        step = self.gap * self.scale
        for ch in text:
            g = self._glyph(ch)
            img.blit(g, (x, 0))
            x += g.get_width() + step
        if rgba != WHITE:
            img.fill(rgba, special_flags=pygame.BLEND_RGBA_MULT)
        if bg is not None:
            out = pygame.Surface((w, h))
            out.fill(bg[:3])
            out.blit(img, (0, 0))
            img = out
        while len(_CACHE) >= CACHE_MAX:
            _CACHE.popitem(last=False)
        _CACHE[key] = img
        return img
