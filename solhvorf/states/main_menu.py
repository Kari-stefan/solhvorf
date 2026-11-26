"""MainMenuState: aðalvalmynd (kafli 14, „Skjár: Aðalvalmynd“).

Bakgrunnurinn (næturhiminn, norðurljós, fjallið og hellisop með hlýrri
glætu) er teiknaður einu sinni í kóða og blit-aður í hverjum ramma.
"""

import math
import random

import pygame

from .. import strings
from ..config import COLORS, PALETTE, TITLE, UI, VERSION, WINDOW
from ..ui import layout
from ..ui.widgets import Button, button_list_input, draw_text_spec, focus_first
from .base import GameState

L = layout.MAIN_MENU
STORY_LINE_MS = 2000         # sagan: ein lína í einu, 2000 ms hver (kafli 14)

# ── Bakgrunnur (útlit, ekki spilunartölur) ──
SKY_HORIZON_COLOR = PALETTE["B"]
SKY_HORIZON_MIX = 0.45       # hve langt himinninn nær í átt að sjóndeildarlit
STAR_SEED = 1221
STAR_COUNT = 140
STAR_MAX_Y = 0.62            # hlutfall skjáhæðar
STAR_COLORS = (COLORS["text_dim"], COLORS["silver"], COLORS["text"])
# Norðurljós: (litur, grunn-y, sveifla, bylgjulengd px, fasi, þykkt, alpha)
AURORA_BANDS = (
    (COLORS["ok"], 130, 34, 520, 0.0, 10, 70),
    (COLORS["ok"], 185, 26, 380, 1.7, 8, 60),
    (COLORS["ice"], 95, 22, 610, 3.1, 8, 45),
    (PALETTE["e"], 220, 18, 300, 4.2, 6, 50),
)
AURORA_STEP_PX = 2
AURORA_FADE_LAYERS = 8
AURORA_RISE = 6               # hve hátt tjaldið nær (× þykkt per lag)
MOUNTAIN_COLOR = PALETTE["k"]
MOUNTAIN_RIDGE_COLOR = PALETTE["x"]
MOUNTAIN_BACK_COLOR = COLORS["panel"]
MOUNTAIN_BACK = ((0, 520), (140, 440), (260, 470), (420, 360), (560, 420),
                 (760, 330), (980, 420), (1120, 380), (1280, 450))
MOUNTAIN = ((0, 600), (180, 520), (320, 555), (520, 430), (640, 380),
            (720, 330), (800, 360), (930, 300), (1060, 410), (1180, 470),
            (1280, 500))
CAVE_CENTER = (1010, 600)
CAVE_SIZE = (96, 84)          # breidd og hæð bogans
CAVE_COLOR = PALETTE["N"]
CAVE_INNER_COLOR = COLORS["lamp"]
CAVE_GROUND_COLOR = COLORS["fire"]
CAVE_GLOW_RADIUS = 190
CAVE_GLOW_STEPS = 24
CAVE_GLOW_MAX_ALPHA = 150     # alpha í miðju; fellur út á við
CAVE_GLOW_FALLOFF = 1.6
CAVE_GLOW_OUTER = COLORS["fire"]
CAVE_GLOW_INNER = COLORS["lamp"]


def _lerp_color(a, b, t):
    ca, cb = pygame.Color(a), pygame.Color(b)
    return ca.lerp(cb, max(0.0, min(1.0, t)))


def draw_mountains(surf):
    """Fjöllin: fjarlægur hryggur og fjallið sjálft sem skuggamynd (líka á sigurskjá)."""
    w, h = surf.get_size()
    pygame.draw.polygon(surf, pygame.Color(MOUNTAIN_BACK_COLOR),
                        list(MOUNTAIN_BACK) + [(w, h), (0, h)])
    pygame.draw.polygon(surf, pygame.Color(MOUNTAIN_COLOR),
                        list(MOUNTAIN) + [(w, h), (0, h)])
    pygame.draw.lines(surf, pygame.Color(MOUNTAIN_RIDGE_COLOR), False, MOUNTAIN, 2)


def build_background(size=WINDOW):
    w, h = size
    surf = pygame.Surface(size)

    # Himinn: halli frá bg í dökkbláan við sjóndeildarhring.
    for y in range(h):
        c = _lerp_color(COLORS["bg"], SKY_HORIZON_COLOR, (y / h) * SKY_HORIZON_MIX)
        pygame.draw.line(surf, c, (0, y), (w - 1, y))

    # Stjörnur.
    rng = random.Random(STAR_SEED)
    for _ in range(STAR_COUNT):
        x = rng.randrange(w)
        y = rng.randrange(int(h * STAR_MAX_Y))
        c = pygame.Color(rng.choice(STAR_COLORS))
        s = 2 if rng.random() < 0.15 else 1
        surf.fill(c, (x, y, s, s))

    # Norðurljós: hálfgegnsæ tjöld, skörp að neðan og dofna upp á við.
    # Hvert tjald fær eigin Surface (fill skiptir um pixla, blandar ekki)
    # og er svo blandað yfir himininn.
    for color, base_y, amp, wavelength, phase, thick, alpha in AURORA_BANDS:
        c = pygame.Color(color)
        band = pygame.Surface(size, pygame.SRCALPHA)
        for layer in reversed(range(AURORA_FADE_LAYERS)):
            grow = layer * thick * AURORA_RISE // AURORA_FADE_LAYERS
            a = alpha * (AURORA_FADE_LAYERS - layer) // AURORA_FADE_LAYERS
            for x in range(0, w, AURORA_STEP_PX):
                k = 2 * math.pi * x / wavelength + phase
                y = base_y + amp * math.sin(k) + amp * 0.4 * math.sin(2.3 * k)
                band.fill((c.r, c.g, c.b, a),
                          (x, int(y) - grow, AURORA_STEP_PX, thick + grow))
        surf.blit(band, (0, 0))

    draw_mountains(surf)

    # Hellisop með hlýrri glætu: mjúkur geislahalli og bogi.
    cx, cy = CAVE_CENTER
    cw, ch = CAVE_SIZE
    ground_y = cy + ch // 2
    glow = pygame.Surface(size, pygame.SRCALPHA)
    for i in range(CAVE_GLOW_STEPS):
        t = i / (CAVE_GLOW_STEPS - 1)
        radius = int(CAVE_GLOW_RADIUS * (1.0 - t)) + 1
        c = _lerp_color(CAVE_GLOW_OUTER, CAVE_GLOW_INNER, t)
        a = int(CAVE_GLOW_MAX_ALPHA * t ** CAVE_GLOW_FALLOFF)
        pygame.draw.circle(glow, (c.r, c.g, c.b, a), (cx, ground_y), radius)
    surf.blit(glow, (0, 0))
    arch = pygame.Rect(0, 0, cw, ch * 2)
    arch.midtop = (cx, ground_y - ch)
    inner = arch.inflate(-cw // 3, -ch // 2)
    inner.bottom = arch.bottom
    surf.set_clip((0, 0, w, ground_y))   # neðri helmingur bogans er í jörðinni
    pygame.draw.ellipse(surf, pygame.Color(CAVE_COLOR), arch)
    pygame.draw.ellipse(surf, pygame.Color(CAVE_INNER_COLOR), inner)
    surf.set_clip(None)
    pygame.draw.line(surf, pygame.Color(CAVE_GROUND_COLOR),
                     (cx - CAVE_GLOW_RADIUS // 2, ground_y),
                     (cx + CAVE_GLOW_RADIUS // 2, ground_y), 2)
    return surf


class MainMenuState(GameState):
    def __init__(self, game=None):
        super().__init__(game)
        self.buttons = []
        self.story_ms = 0.0
        self._mouse = None
        self._bg = None

    @property
    def story_index(self):
        return int(self.story_ms // STORY_LINE_MS) % len(strings.STORY)

    def enter(self, **kwargs):
        M = strings.MENU
        self.buttons = [
            Button(L["btn_play"]["rect"], M["play"], self._play),
            Button(L["btn_ach"]["rect"], M["achievements"], self._achievements),
            Button(L["btn_stats"]["rect"], M["stats"], self._stats),
            Button(L["btn_settings"]["rect"], M["settings"], self._settings),
            Button(L["btn_quit"]["rect"], M["quit"], self._quit),
        ]
        focus_first(self.buttons)
        self.story_ms = 0.0
        self._mouse = tuple(self.game.input.mouse_pos) if self.game else None
        audio = getattr(self.game, "audio", None)
        if audio is not None:
            audio.set_music(None)       # aðalvalmyndin er án tónlistar

    # ── Aðgerðir ──────────────────────────────────
    def _play(self):
        self.game.open_hub()            # „Byrja“ → baðstofan (kafli 21)

    def _achievements(self):
        from .achievements import AchievementsState
        self.game.stack.push(AchievementsState(self.game))

    def _stats(self):
        from .stats import StatsState
        self.game.stack.push(StatsState(self.game))

    def _settings(self):
        from .settings import SettingsState
        self.game.stack.push(SettingsState(self.game))

    def _quit(self):
        self.game.quit()

    # ── Inntak og uppfærsla ───────────────────────
    def handle_input(self, inp):
        self._mouse = button_list_input(self.buttons, inp, self._mouse, game=self.game)

    def update(self, dt):
        self.story_ms += dt * 1000.0

    # ── Teikning ──────────────────────────────────
    def draw(self, surf, alpha):
        if self._bg is None:
            self._bg = build_background(surf.get_size())
        surf.blit(self._bg, (0, 0))
        assets = self.game.assets
        draw_text_spec(surf, assets, TITLE, L["title"], UI["text"])
        draw_text_spec(surf, assets, strings.STORY[self.story_index],
                       L["story"], UI["text"])
        for b in self.buttons:
            b.draw(surf, assets)
        draw_text_spec(surf, assets, strings.MENU["silver"].format(n=self.game.meta.silver),
                       L["silver"], COLORS["silver"])
        draw_text_spec(surf, assets, strings.MENU["version"].format(v=VERSION),
                       L["version"], UI["text_dim"])
