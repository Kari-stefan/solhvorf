"""PostFX: yfirlög í lagi 7 (kafli 15, „Tiles, ljós og lög“; kafli 20, „Teikning“).

- Blossi yfir skjáinn: litur með alpha sem dofnar línulega í 0 (kafli 16).
- Fade milli skjáa (kafli 14): gamla myndin dofnar í svart, svo dofnar svart
  burt. Eingöngu sjónrænt: skipt er um state strax og rökfræðin bíður ekki.
- Vignette við lágt lýsi: forteiknuð Surface sem dekkir jaðrana í
  COLORS["danger"]; miðjan er ósnert.

Allur tími er óskalaður (sekúndur inn í update). Má ekki flytja inn úr states/.
"""

import math

import pygame

from ..config import COLORS, WINDOW

MS_PER_S = 1000.0
ALPHA_MAX = 255
BLACK = (0, 0, 0)

# ── Vignette (útfærsluatriði, ekki spilunartölur) ──
VIGNETTE_MAX_ALPHA = 70         # mesta alpha við jaðar (strength 1); dauft, sbr. mynd 5
VIGNETTE_INNER = 0.75           # normaðri fjarlægð frá miðju þar sem dökknun byrjar
VIGNETTE_EXP = 1.6              # lögun: hve hratt dökknar út að jaðri
VIGNETTE_SHAPE_P = 3.0          # p-norm fjarlægðar (2 = sporbaugur, stærra = ferhyrndara)
VIGNETTE_GRID = (160, 90)       # reiknað í lítilli upplausn og smoothscale upp


def _build_vignette(size=WINDOW):
    gw, gh = VIGNETTE_GRID
    small = pygame.Surface((gw, gh), pygame.SRCALPHA)
    r, g, b = pygame.Color(COLORS["danger"])[:3]
    p = VIGNETTE_SHAPE_P
    span = 1.0 - VIGNETTE_INNER
    for y in range(gh):
        ny = abs((y + 0.5) / gh * 2.0 - 1.0)
        for x in range(gw):
            nx = abs((x + 0.5) / gw * 2.0 - 1.0)
            d = (nx ** p + ny ** p) ** (1.0 / p)
            t = (d - VIGNETTE_INNER) / span
            if t <= 0:
                a = 0
            else:
                a = int(round(VIGNETTE_MAX_ALPHA * min(1.0, t) ** VIGNETTE_EXP))
            small.set_at((x, y), (r, g, b, a))
    # Miðjan er 0 í litlu myndinni og helst 0 eftir skölun (aðeins brúnin blandast).
    return pygame.transform.smoothscale(small, size)


class PostFX:
    def __init__(self, size=WINDOW):
        self.size = tuple(size)
        # Blossi
        self._flash_color = None
        self._flash_alpha = 0.0
        self._flash_ms = 0.0
        self._flash_t = 0.0
        self._flash_surf = pygame.Surface(self.size)
        self._flash_fill = None
        # Fade
        self._fade_snapshot = None
        self._fade_ms = 0.0
        self._fade_t = 0.0
        self._black = pygame.Surface(self.size)
        self._black.fill(BLACK)
        # Vignette
        self._vignette = None
        self.vignette_strength = 0.0

    # ── Blossi ────────────────────────────────────
    def flash(self, color, alpha, ms):
        """Litur yfir allan skjáinn; alpha dofnar línulega í 0 á ms."""
        if ms <= 0 or alpha <= 0:
            return
        self._flash_color = tuple(pygame.Color(color))[:3]
        self._flash_alpha = float(alpha)
        self._flash_ms = float(ms)
        self._flash_t = 0.0

    def flash_alpha(self):
        if self._flash_color is None or self._flash_t >= self._flash_ms:
            return 0.0
        return self._flash_alpha * (1.0 - self._flash_t / self._flash_ms)

    # ── Fade ──────────────────────────────────────
    def start_fade(self, snapshot, ms):
        """Snapshot dofnar í svart á ms, svo dofnar svart burt á ms."""
        if ms <= 0:
            return
        self._fade_snapshot = snapshot
        self._fade_ms = float(ms)
        self._fade_t = 0.0

    @property
    def fading(self):
        return self._fade_ms > 0 and self._fade_t < 2 * self._fade_ms

    # ── Vignette ──────────────────────────────────
    def set_vignette(self, strength):
        self.vignette_strength = max(0.0, min(1.0, float(strength)))

    # ── Líftími ───────────────────────────────────
    def update(self, dt):
        ms = dt * MS_PER_S
        if self._flash_color is not None:
            self._flash_t += ms
            if self._flash_t >= self._flash_ms:
                self._flash_color = None
        if self._fade_ms > 0:
            self._fade_t += ms
            if self._fade_t >= 2 * self._fade_ms:
                self._fade_snapshot = None
                self._fade_ms = 0.0
                self._fade_t = 0.0

    def clear(self):
        self._flash_color = None
        self._fade_snapshot = None
        self._fade_ms = 0.0
        self._fade_t = 0.0
        self.vignette_strength = 0.0

    # ── Teikning (lag 7) ──────────────────────────
    def draw(self, surf):
        if self.vignette_strength > 0:
            if self._vignette is None:
                self._vignette = _build_vignette(self.size)
            a = int(round(ALPHA_MAX * self.vignette_strength))
            if a > 0:
                self._vignette.set_alpha(a)
                surf.blit(self._vignette, (0, 0))

        alpha = self.flash_alpha()
        if alpha > 0:
            if self._flash_fill != self._flash_color:
                self._flash_surf.fill(self._flash_color)
                self._flash_fill = self._flash_color
            a = int(round(alpha))
            if a > 0:
                self._flash_surf.set_alpha(a)
                surf.blit(self._flash_surf, (0, 0))

        if self.fading:
            ms, t = self._fade_ms, self._fade_t
            if t < ms:
                if self._fade_snapshot is not None:
                    surf.blit(self._fade_snapshot, (0, 0))
                a = int(round(ALPHA_MAX * t / ms))
            else:
                a = int(round(ALPHA_MAX * (1.0 - (t - ms) / ms)))
            a = max(0, min(ALPHA_MAX, a))
            if a > 0:
                self._black.set_alpha(a)
                surf.blit(self._black, (0, 0))
