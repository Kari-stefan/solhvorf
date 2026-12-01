"""EpilogueState (v3 · V36): eftirmálinn eftir fyrsta sigur og Þrettándinn, sannur endir.

`EpilogueState(game, variant)`:

- "sol" (fyrsti sigur): sólarupprás sigurskjásins í bakgrunni (sólin komin upp), línurnar
  sex í `strings.EPILOGUE` 3 s hver, svo kreditlistinn (`strings.CREDITS`) í 7 s: 25 s
  alls.
- "threttandinn" (sigur á Skammdegi 13): nóttin sigurskjásins, brenna á hlaðinu og
  sveinarnir þrettán ganga upp fjallið sem skuggamyndir, einn á sekúndu fresti (gridin
  sveina sem eru til; hinir eru sömu grid speglað), og línurnar átta í
  `strings.THRETTANDINN` 3 s hver: 26 s alls.

Esc eða Enter sleppa; í lokin (eða við slepp) fer leikurinn í baðstofuna (`game.open_hub`).
`enter` skráir endinn í `story.endings` (einu sinni, `meta/story.mark_ending`) og vistar.
VictoryState kallar á þetta aðeins þegar `game.gating` er á. Allar myndir (línurnar með
útlínu, kreditlistinn, skuggamyndirnar, eldurinn) eru teiknaðar einu sinni í cache.
"""

import pygame

from .. import strings
from ..config import COLORS, PALETTE, UI
from ..meta import story
from .base import GameState
from .main_menu import MOUNTAIN, _ridge_y
from .victory import SUNRISE_MS, VictoryState

SOL, THRETTANDINN = story.ENDING_SOL, story.ENDING_THRETTANDINN
LINE_MS = 3000                  # hver lína 3 s
LINE_FADE_MS = 450
CREDITS_MS = 7000               # kreditlistinn um 7 s
TAIL_MS = 2000                  # Þrettándinn: síðasta myndin stendur 2 s eftir línurnar
TEXT_SIZE = 28                  # stort ×2 (letur V13)
TEXT_POS = (640, 180)
TEXT_COLOR = UI["text"]
OUTLINE = COLORS["bg"]
OUTLINE_PX = 2
_OFFSETS = tuple((dx, dy) for dx in (-1, 0, 1) for dy in (-1, 0, 1) if dx or dy)
CREDITS_TOP = 150
CREDITS_PITCH = 40
CREDITS_TITLE_SIZE = 44          # stort ×4: fyrsta línan
CREDITS_SIZE = 22
CREDITS_FADE_MS = 600
CREDITS_SHADE = (0, 0, 0, 120)
CREDITS_SHADE_RECT = (240, 110, 800, 300)

# ── Þrettándinn: brennan og sveinarnir ──
SVEINAR = (                     # (sprite, spegla) í þeirri röð sem þeir halda heim
    ("ketkrokur", True),        # Stekkjarstaur
    ("gluggagaegir", True),     # Giljagaur
    ("stufur", False),
    ("stufur", True),           # Þvörusleikir
    ("hurdaskellir", True),     # Pottaskefill
    ("skyrgamur", True),        # Askasleikir
    ("hurdaskellir", False),
    ("skyrgamur", False),
    ("bjugnakraekir", False),
    ("gluggagaegir", False),
    ("gattathefur", False),
    ("ketkrokur", False),
    ("kertasnikir", False),     # síðastur
)
SVEINN_SCALE = 2
SVEINN_START_MS = 2000          # sá fyrsti leggur af stað þegar bálið logar
SVEINN_EVERY_MS = 1000          # einn af öðrum
SVEINN_WALK_MS = 11000          # upp á tindinn
SVEINN_PATH = (300, 720)        # x: frá hlíðinni upp á tind fremsta fjallsins
SVEINN_COLOR = (12, 10, 18)    # nær svart: skuggamynd við næturhimininn
SVEINN_RIM = (120, 60, 34)      # bjarmi brennunnar á vinstri brún
BONFIRE_POS = (404, 688)        # miðja neðst (skjá-px), á hlaðinu
BONFIRE_FRAMES = 4
BONFIRE_FRAME_MS = 110
BONFIRE_CELL = 6
BONFIRE_GLOW = (COLORS["fire"], 120, 110)  # litur, radíus, alpha
FIRE_COLORS = (PALETTE["Y"], COLORS["focus"], COLORS["fire"], PALETTE["r"])
LOG_COLOR = PALETTE["N"]


def line_alpha(ms_in_line, length=LINE_MS, fade=LINE_FADE_MS):
    k = min(ms_in_line / fade, (length - ms_in_line) / fade, 1.0)
    return max(0, min(255, int(255 * k)))


def _soft_glow(color, radius, alpha):
    from .achievements import soft_glow
    return soft_glow(color, radius, alpha)


class EpilogueState(GameState):
    is_overlay = False

    def __init__(self, game=None, variant=SOL):
        super().__init__(game)
        self.variant = variant if variant in (SOL, THRETTANDINN) else SOL
        self.t_ms = 0.0
        self.done = False
        self._bg = None
        self._lines = {}
        self._credits = None
        self._shade = None
        self._sveinar = None
        self._fire = None
        self._glow = None

    # ── Efnið ─────────────────────────────────────
    def lines(self):
        return story.table_lines("THRETTANDINN" if self.variant == THRETTANDINN else "EPILOGUE")

    def credits(self):
        return story.table_lines("CREDITS") if self.variant == SOL else []

    def lines_ms(self):
        return len(self.lines()) * LINE_MS

    def total_ms(self):
        """Lengd eftirmálans: sol 6 × 3 + 7 = 25 s; threttandinn 8 × 3 + 2 = 26 s."""
        tail = CREDITS_MS if self.variant == SOL else TAIL_MS
        return self.lines_ms() + tail

    def current_line(self):
        """(nr., ms inn í línuna) eða None (kreditlisti / lokin)."""
        i = int(self.t_ms // LINE_MS)
        if i >= len(self.lines()):
            return None
        return i, self.t_ms - i * LINE_MS

    def showing_credits(self):
        return self.variant == SOL and self.t_ms >= self.lines_ms()

    # ── Líftími ───────────────────────────────────
    def enter(self, **kwargs):
        self.t_ms = 0.0
        self.done = False
        save = getattr(self.game, "save_data", None)
        if story.mark_ending(save, self.variant) and hasattr(self.game, "save"):
            self.game.save()

    def finish(self):
        if self.done:
            return
        self.done = True
        self.game.open_hub()

    def handle_input(self, inp):
        if inp.pressed("pause") or inp.pressed("confirm"):
            self.finish()

    def update(self, dt):
        self.t_ms += dt * 1000.0
        bg = self._background()
        bg.anim_ms += dt * 1000.0
        if self.t_ms >= self.total_ms():
            self.finish()

    # ── Myndir (cache) ────────────────────────────
    def _background(self):
        if self._bg is None:
            bg = VictoryState(self.game)
            bg.elapsed_ms = SUNRISE_MS if self.variant == SOL else 0.0
            bg.anim_ms = SUNRISE_MS if self.variant == SOL else 0.0
            self._bg = bg
        return self._bg

    def _outlined(self, text, size, color):
        font = self.game.assets.font(size)
        dark = font.render(text, False, pygame.Color(OUTLINE))
        top = font.render(text, False, pygame.Color(color))
        w, h = top.get_width() + 2 * OUTLINE_PX, top.get_height() + 2 * OUTLINE_PX
        img = pygame.Surface((w, h), pygame.SRCALPHA)
        img.fill((0, 0, 0, 0))
        for dx, dy in _OFFSETS:
            img.blit(dark, (OUTLINE_PX + dx * OUTLINE_PX, OUTLINE_PX + dy * OUTLINE_PX))
        img.blit(top, (OUTLINE_PX, OUTLINE_PX))
        return img

    def line_image(self, i):
        img = self._lines.get(i)
        if img is None:
            img = self._outlined(self.lines()[i], TEXT_SIZE, TEXT_COLOR)
            self._lines[i] = img
        return img

    def credits_image(self):
        if self._credits is None:
            items = self.credits()
            imgs = [self._outlined(t, CREDITS_TITLE_SIZE if k == 0 else CREDITS_SIZE,
                                   COLORS["focus"] if k == 0 else TEXT_COLOR)
                    for k, t in enumerate(items)]
            w = max((im.get_width() for im in imgs), default=1)
            pitch = [CREDITS_PITCH + (24 if k == 0 else 0) for k in range(len(imgs))]
            h = sum(pitch[:-1]) + (imgs[-1].get_height() if imgs else 1)
            img = pygame.Surface((w, h), pygame.SRCALPHA)
            img.fill((0, 0, 0, 0))
            y = 0
            for k, im in enumerate(imgs):
                img.blit(im, ((w - im.get_width()) // 2, y))
                y += pitch[k]
            self._credits = img
            shade = pygame.Surface(CREDITS_SHADE_RECT[2:], pygame.SRCALPHA)
            shade.fill(CREDITS_SHADE)
            self._shade = shade
        return self._credits

    def sveinn_images(self):
        """Skuggamyndir sveinanna (ein á svein): fylling og bjarmi brennunnar vinstra
        megin, á 2 px neti."""
        if self._sveinar is None:
            assets = self.game.assets
            out = []
            for name, flip in SVEINAR:
                src = assets.sprite(name, outline=False)
                if flip:
                    src = pygame.transform.flip(src, True, False)
                w, h = src.get_size()
                img = pygame.Surface((w * SVEINN_SCALE, h * SVEINN_SCALE), pygame.SRCALPHA)
                img.fill((0, 0, 0, 0))
                body, rim = pygame.Color(SVEINN_COLOR), pygame.Color(SVEINN_RIM)
                for y in range(h):
                    for x in range(w):
                        if src.get_at((x, y)).a == 0:
                            continue
                        left = x == 0 or src.get_at((x - 1, y)).a == 0
                        img.fill(rim if left else body,
                                 (x * SVEINN_SCALE, y * SVEINN_SCALE, SVEINN_SCALE, SVEINN_SCALE))
                out.append(img)
            self._sveinar = out
        return self._sveinar

    def fire_frames(self):
        if self._fire is None:
            frames = []
            cell = BONFIRE_CELL
            for f in range(BONFIRE_FRAMES):
                cols, rows = 9, 10
                img = pygame.Surface((cols * cell, rows * cell + 3 * cell), pygame.SRCALPHA)
                img.fill((0, 0, 0, 0))
                for x in range(cols):
                    d = abs(x - cols // 2)
                    height = rows - 2 * d - ((x * 7 + f * 3) % 3)
                    for k in range(max(0, height)):
                        y = rows - 1 - k
                        band = min(len(FIRE_COLORS) - 1, (k * len(FIRE_COLORS)) // max(1, height)
                                   + (1 if d > 2 else 0))
                        color = FIRE_COLORS[len(FIRE_COLORS) - 1 - band] if k < 2 else FIRE_COLORS[band]
                        img.fill(pygame.Color(color), (x * cell, y * cell, cell, cell))
                log = pygame.Color(LOG_COLOR)
                img.fill(log, (0, rows * cell, cols * cell, cell))
                img.fill(log, (cell, rows * cell + cell, (cols - 2) * cell, cell))
                frames.append(img)
            self._fire = frames
            self._glow = _soft_glow(*BONFIRE_GLOW)
        return self._fire

    # ── Teikning ──────────────────────────────────
    def draw(self, surf, alpha):
        bg = self._background()
        bg.draw_background(surf)
        if self.variant == THRETTANDINN:
            self._draw_sveinar(surf)
            self._draw_bonfire(surf)
        cur = self.current_line()
        if cur is not None:
            i, ms = cur
            img = self.line_image(i)
            img.set_alpha(line_alpha(ms))
            surf.blit(img, img.get_rect(center=TEXT_POS))
        elif self.showing_credits():
            img = self.credits_image()
            ms = self.t_ms - self.lines_ms()
            a = line_alpha(ms, CREDITS_MS, CREDITS_FADE_MS)
            self._shade.set_alpha(a)
            surf.blit(self._shade, CREDITS_SHADE_RECT[:2])
            img.set_alpha(a)
            surf.blit(img, img.get_rect(midtop=(TEXT_POS[0], CREDITS_TOP)))

    def sveinn_positions(self):
        """[(nr., x, y fóta)] sveinanna sem eru á leiðinni núna."""
        out = []
        x0, x1 = SVEINN_PATH
        for i in range(len(SVEINAR)):
            start = SVEINN_START_MS + i * SVEINN_EVERY_MS
            k = (self.t_ms - start) / SVEINN_WALK_MS
            if k < 0 or k >= 1:
                continue
            x = x0 + (x1 - x0) * k
            y = _ridge_y(MOUNTAIN, x)
            out.append((i, int(x) // 2 * 2, int(y) // 2 * 2))
        return out

    def _draw_sveinar(self, surf):
        imgs = self.sveinn_images()
        step = int(self.t_ms // 250)
        for i, x, y in self.sveinn_positions():
            img = imgs[i]
            bob = 2 if (step + i) % 2 else 0
            surf.blit(img, (x - img.get_width() // 2, y - img.get_height() + 2 - bob))

    def _draw_bonfire(self, surf):
        frames = self.fire_frames()
        img = frames[int(self.t_ms // BONFIRE_FRAME_MS) % len(frames)]
        cx, bottom = BONFIRE_POS
        glow = self._glow
        surf.blit(glow, glow.get_rect(center=(cx, bottom - img.get_height() // 2)))
        surf.blit(img, (cx - img.get_width() // 2, bottom - img.get_height()))


__all__ = ["EpilogueState", "LINE_MS", "CREDITS_MS", "line_alpha"]
