"""Senur V41 · Saga í myndum, skipti og endir. Hver ræma er fjórir rammar í 2 × 2 (hver
smækkaður um helming, nearest), svo myndin er 1280 × 720 eins og aðrar senur.

v41_intro_strip       upphafsatriðið: myndirnar fjórar á miðjum tíma sínum (1,75 / 5,25 /
                      8,75 / 12,25 s) með texta.
v41_floor_card_strip  stiginn af 1. hæð: iris hálfluktur á Sunnu (150 ms), spjald 2. hæðar
                      (700 ms), iris opnast á nýju hæðinni (1250 ms), ekkert (1500 ms).
v41_death_iris_strip  dauði í lava: iris lokast á lampann (300, 700, 1000, 1400 ms).
v41_sunrise_strip     sigurskjárinn: sólin ein (1000, 3900 ms), yfirlitið rennur inn
                      (4150 ms) og allt komið í hægri þriðjungi (7000 ms).
v41_gameover_killer   Game over eftir 3,3 s: banamaðurinn (Leppalúði, Elite 3. hæðar) við
                      orsakarlínuna.

Iris og spjald teiknast aðeins þegar krókar V41 eru komnir í render/fx.py (samsetning).
"""

import pygame

from ..config import FIXED_DT, WINDOW
from ..states.base import GameState
from . import scene
from .base import SEED, fixed_clock, new_run, protect, veteran

HALF = (WINDOW[0] // 2, WINDOW[1] // 2)
MS = FIXED_DT * 1000.0
STRIP_BG = (32, 32, 40)


class _Still(GameState):
    """Teiknar eina tilbúna mynd (ræmuna) á skjáinn."""

    def __init__(self, game, img):
        super().__init__(game)
        self.img = img

    def draw(self, surf, alpha):
        surf.blit(self.img, (0, 0))


def _sheet(frames):
    out = pygame.Surface(WINDOW)
    out.fill(STRIP_BG)
    for i, frame in enumerate(frames[:4]):
        small = pygame.transform.scale(frame, HALF)
        out.blit(small, ((i % 2) * HALF[0], (i // 2) * HALF[1]))
    return out


def _show(game, frames):
    game.fx.clear()
    game.stack.switch(_Still(game, _sheet(frames)))


def _steps_to(game, elapsed, target_ms):
    """Skref þar til `target_ms` er náð (frá `elapsed` ms); skilar nýja tímanum."""
    while elapsed + MS <= target_ms + 1e-6:
        game.step_frame(FIXED_DT, [])
        elapsed += MS
    return elapsed


def _capture(game, times):
    frames, t = [], 0.0
    for target in times:
        t = _steps_to(game, t, target)
        frames.append(game.screen.copy())
    return frames


@scene("v41_intro_strip", steps=1)
def v41_intro_strip(game):
    """Upphafsatriðið: myndirnar fjórar með texta."""
    from ..states.intro import IMAGE_MS, IntroState
    fixed_clock(game)
    intro = IntroState(game)
    game.stack.switch(intro)
    game.fx.clear()
    frames = []
    for i in range(4):
        intro.elapsed_ms = i * IMAGE_MS + IMAGE_MS / 2
        surf = pygame.Surface(WINDOW)
        intro.draw(surf, 0.0)
        frames.append(surf)
    _show(game, frames)


@scene("v41_floor_card_strip", steps=1)
def v41_floor_card_strip(game):
    """Stiginn af 1. hæð: iris, spjald 2. hæðar og iris á nýju hæðinni."""
    veteran(game)
    run = new_run(game, seed=SEED)
    protect(run)
    for _ in range(30):
        game.step_frame(FIXED_DT, [])
    run._do_next_floor()
    _show(game, _capture(game, (150, 700, 1250, 1500)))


@scene("v41_death_iris_strip", steps=1)
def v41_death_iris_strip(game):
    """Dauðinn: iris lokast á lampann."""
    veteran(game)
    run = new_run(game, seed=SEED)
    for _ in range(30):
        game.step_frame(FIXED_DT, [])
    run.player.take_damage(1000, "lava")
    _show(game, _capture(game, (300, 700, 1000, 1400)))


@scene("v41_sunrise_strip", steps=1)
def v41_sunrise_strip(game):
    """Sigurskjárinn: sólin ein á skjánum, svo yfirlitið í hægri þriðjungi."""
    from ..states.victory import VictoryState
    veteran(game)                       # öll afrek opin: engin toast yfir himninum
    v = VictoryState(game)
    game.stack.switch(v, summary={"result": "victory", "biome_index": 3, "biome": "hellir",
                                  "time_s": 1544.0, "kills": 87, "damage_dealt": 2940,
                                  "runes": ["glod", "vegvisir"], "silver": 131,
                                  "seed": 20261221})
    game.fx.clear()
    _show(game, _capture(game, (1000, 3900, 4150, 7000)))


@scene("v41_gameover_killer", steps=200)
def v41_gameover_killer(game):
    """Game over: Leppalúði (Elite 3. hæðar) við orsakarlínuna."""
    from ..states.game_over import GameOverState
    fixed_clock(game)
    over = GameOverState(game)
    game.stack.switch(over, summary={"result": "death", "biome_index": 3, "biome": "hellir",
                                     "time_s": 912.0, "kills": 54, "damage_dealt": 1810,
                                     "runes": ["glod"], "silver": 96, "seed": 20261221,
                                     "killed_by": "leppaludi"})
    game.fx.clear()
