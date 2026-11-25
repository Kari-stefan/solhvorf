"""VictoryState: sólarupprás og yfirlit eftir sigur (kafli 4, „Endir“; kafli 14,
„Skjár: Game over og sigur“; kafli 21).

Sami rammi og GameOverState (erfir hann): titill, orsök, tölur, silfur, seed og
hnapparnir tveir. Bakgrunnurinn er fjallið úr aðalvalmyndinni og sól sem rís upp
fyrir það á SUNRISE_MS; himinninn fer úr COLORS["bg"] í COLORS["focus"] á sama
tíma. Textinn á himninum fær dökka útlínu svo hann sé læsilegur allan tímann.
`enter(summary=...)` sendir `run_ended(result="victory", ...)` nákvæmlega einu sinni.
"""

import pygame

from .. import strings
from ..config import COLORS, PALETTE, SILVER, UI
from ..ui.widgets import draw_text_spec
from .game_over import GameOverState
from .main_menu import SKY_HORIZON_COLOR, SKY_HORIZON_MIX, draw_mountains

SUNRISE_MS = 4000               # sólin rís og himinninn birtir á 4000 ms
SKY_START = COLORS["bg"]        # #0B0C12
SKY_END = COLORS["focus"]       # #FFD166
HORIZON_END = COLORS["fire"]    # sjóndeildarhringurinn verður appelsínugulur

# ── Sólin (útlit, ekki spilunartölur) ──
SUN_X = 1110                    # milli tinds fjallsins og hægri brúnar, utan spjaldsins
SUN_START_Y = 480               # falin bak við fjallið í byrjun
SUN_END_Y = 250                 # yfir fjallinu eftir SUNRISE_MS
SUN_RADIUS = 44
SUN_COLOR = PALETTE["Y"]        # #FFF1B8
SUN_RIM_COLOR = PALETTE["W"]
SUN_GLOW_COLOR = COLORS["lamp"]
SUN_GLOW_RADIUS = 160
SUN_GLOW_STEPS = 20
SUN_GLOW_MAX_ALPHA = 120
SUN_GLOW_FALLOFF = 1.8

# ── Texti á himninum ──
TEXT_OUTLINE_PX = 2               # stór texti (titillinn)
TEXT_OUTLINE_SMALL_PX = 1         # minni texti (orsök, silfur, seed)
TEXT_OUTLINE_BIG_SIZE = 48        # leturstærð sem fær breiðari útlínu
TEXT_OUTLINE_COLOR = COLORS["bg"]
_OUTLINE_OFFSETS = tuple((dx, dy) for dx in (-1, 0, 1) for dy in (-1, 0, 1) if dx or dy)


def victory_silver(silver):
    """Silfur sem er lagt inn eftir sigur: int(silver × kept_on_victory) + victory_bonus."""
    return int(silver * SILVER["kept_on_victory"]) + SILVER["victory_bonus"]


def sunrise_fraction(elapsed_ms):
    """0 → 1 á SUNRISE_MS (línulegt; himinninn)."""
    return max(0.0, min(1.0, elapsed_ms / SUNRISE_MS))


def sky_color(t):
    """Litur efst á himninum við hlutfall t (0: bg, 1: focus)."""
    return pygame.Color(SKY_START).lerp(pygame.Color(SKY_END), max(0.0, min(1.0, t)))


def sun_center(t):
    """Miðja sólarinnar; hægir á sér undir lokin (ease-out)."""
    e = 1.0 - (1.0 - max(0.0, min(1.0, t))) ** 2
    return (SUN_X, round(SUN_START_Y + (SUN_END_Y - SUN_START_Y) * e))


def _build_glow():
    size = 2 * SUN_GLOW_RADIUS + 1
    glow = pygame.Surface((size, size), pygame.SRCALPHA)
    c = pygame.Color(SUN_GLOW_COLOR)
    for i in range(SUN_GLOW_STEPS):
        f = i / (SUN_GLOW_STEPS - 1)
        radius = int(SUN_GLOW_RADIUS * (1.0 - f)) + 1
        a = int(SUN_GLOW_MAX_ALPHA * f ** SUN_GLOW_FALLOFF)
        pygame.draw.circle(glow, (c.r, c.g, c.b, a), (SUN_GLOW_RADIUS, SUN_GLOW_RADIUS), radius)
    return glow


def _build_mountains(size):
    surf = pygame.Surface(size, pygame.SRCALPHA)
    surf.fill((0, 0, 0, 0))
    draw_mountains(surf)
    return surf


class VictoryState(GameOverState):
    cause_color = UI["text"]
    def __init__(self, game=None):
        super().__init__(game)
        self.elapsed_ms = 0.0
        self._mountains = None
        self._glow = None

    def enter(self, summary=None, **kwargs):
        summary = dict(summary or {})
        summary["result"] = "victory"
        self.elapsed_ms = 0.0
        super().enter(summary=summary, **kwargs)

    # ── Tölur og textar ───────────────────────────
    def silver_amount(self):
        return victory_silver(self.summary.get("silver", 0))

    def run_ended_data(self):
        data = super().run_ended_data()
        data["result"] = "victory"
        data["biome"] = self.summary.get("biome_index", 3)
        return data

    def title_text(self):
        return strings.VICTORY["title"]

    def cause_text(self):
        return strings.VICTORY["cause"]

    @property
    def progress(self):
        return sunrise_fraction(self.elapsed_ms)

    # ── Uppfærsla ─────────────────────────────────
    def update(self, dt):
        self.elapsed_ms = min(SUNRISE_MS, self.elapsed_ms + dt * 1000.0)
        super().update(dt)

    # ── Teikning ──────────────────────────────────
    def draw_background(self, surf):
        w, h = surf.get_size()
        t = self.progress
        top = sky_color(t)
        horizon = pygame.Color(SKY_HORIZON_COLOR).lerp(pygame.Color(HORIZON_END), t)
        # Halli eftir dálki 1 × h sem er teygður í breidd skjásins.
        col = pygame.Surface((1, h))
        for y in range(h):
            col.set_at((0, y), top.lerp(horizon, (y / h) * SKY_HORIZON_MIX))
        surf.blit(pygame.transform.scale(col, (w, h)), (0, 0))

        if self._glow is None:
            self._glow = _build_glow()
        cx, cy = sun_center(t)
        surf.blit(self._glow, (cx - SUN_GLOW_RADIUS, cy - SUN_GLOW_RADIUS))
        pygame.draw.circle(surf, pygame.Color(SUN_COLOR), (cx, cy), SUN_RADIUS)
        pygame.draw.circle(surf, pygame.Color(SUN_RIM_COLOR), (cx, cy), SUN_RADIUS, 2)

        if self._mountains is None or self._mountains.get_size() != (w, h):
            self._mountains = _build_mountains((w, h))
        surf.blit(self._mountains, (0, 0))

    def draw_heading(self, surf, text, spec, color):
        """Texti með dökkri útlínu: læsilegur bæði á dimmum og gullnum himni."""
        assets = self.game.assets
        img = assets.font(spec["size"]).render(text, True, pygame.Color(TEXT_OUTLINE_COLOR))
        rect = img.get_rect()
        align = spec.get("align", "center")
        if align == "right":
            rect.midright = spec["pos"]
        elif align == "left":
            rect.midleft = spec["pos"]
        else:
            rect.center = spec["pos"]
        px = TEXT_OUTLINE_PX if spec["size"] >= TEXT_OUTLINE_BIG_SIZE else TEXT_OUTLINE_SMALL_PX
        for dx, dy in _OUTLINE_OFFSETS:
            surf.blit(img, (rect.x + dx * px, rect.y + dy * px))
        draw_text_spec(surf, assets, text, spec, color)


__all__ = ["VictoryState", "victory_silver", "SUNRISE_MS"]
