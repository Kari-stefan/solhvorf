"""Senur P04 (áfangi 2): aðalvalmyndin á hreyfingu og stíll viðmótsins.

- `menu_anim_strip`: aðalvalmyndin í 6 römmum með 40 skrefa bili (allur skjárinn).
- `menu_intro_strip`: fyrstu 60 skrefin eftir opnun (hnapparnir koma inn).
- `ui_kit`: spjald, spjald í fókus, hnappar (venjulegur, í fókus, óvirkur), sleði og
  rofar hlið við hlið á dökkum grunni.
"""

import pygame

from .. import strings
from ..config import COLORS
from ..states.base import GameState
from ..ui.widgets import Button, Slider, Toggle, draw_panel
from . import scene
from .base import _menu

# ── ui_kit: uppröðun (skjáhnit 1280 × 720) ──
KIT_PANELS = ((80, 60, 340, 220), (460, 60, 340, 220))      # venjulegt, í fókus
KIT_BUTTONS = ((860, 70, 320, 52), (860, 140, 320, 52), (860, 210, 320, 52))
KIT_ROWS = ((80, 340, 776, 40), (80, 392, 776, 40), (80, 444, 776, 40),
            (80, 496, 776, 40))
KIT_SMALL = ((900, 340, 60, 60), (980, 340, 34, 40), (900, 430, 244, 22))  # HUD-stærðir


class _UiKitState(GameState):
    """Sýnir widgetin í öllum stöðum (aðeins teikning)."""

    def enter(self, **kwargs):
        M, S = strings.MENU, strings.SETTINGS
        self.buttons = [Button(KIT_BUTTONS[0], M["play"]),
                        Button(KIT_BUTTONS[1], M["settings"]),
                        Button(KIT_BUTTONS[2], M["quit"], enabled=False)]
        self.buttons[1].focused = True
        self.rows = [Slider(KIT_ROWS[0], S["master_volume"], 80),
                     Slider(KIT_ROWS[1], S["music_volume"], 35),
                     Toggle(KIT_ROWS[2], S["vsync"], True),
                     Toggle(KIT_ROWS[3], S["muted"], False)]
        self.rows[1].focused = True
        self.rows[2].focused = False

    def draw(self, surf, alpha):
        surf.fill(pygame.Color(COLORS["bg"]))
        draw_panel(surf, KIT_PANELS[0])
        draw_panel(surf, KIT_PANELS[1], focused=True)
        assets = self.game.assets
        for b in self.buttons:
            b.draw(surf, assets)
        for r in self.rows:
            r.draw(surf, assets)
        for rect in KIT_SMALL:
            draw_panel(surf, rect)


@scene("menu_anim_strip", steps=60,
       strip=dict(frames=6, every=40, rect=(0, 0, 640, 360), scale=1))
def menu_anim_strip(game):
    """Aðalvalmyndin í 6 römmum með 40 skrefa bili (norðurljós, stjörnur, snjór)."""
    _menu(game)


@scene("menu_intro_strip", steps=1,
       strip=dict(frames=7, every=10, rect=(200, 140, 240, 190), scale=2))
def menu_intro_strip(game):
    """Fyrstu 60 skrefin eftir opnun: hnapparnir koma inn hver á eftir öðrum."""
    _menu(game)


@scene("ui_kit", steps=2)
def ui_kit(game):
    """Widgetin hlið við hlið: spjöld, hnappar (venjulegur, í fókus, óvirkur), sleðar og
    rofar, og HUD-stærðir (einfalt útlit)."""
    game.stack.switch(_UiKitState(game))
