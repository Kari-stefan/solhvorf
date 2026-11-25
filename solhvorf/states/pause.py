"""PauseState: overlay sem frystir RunState (kafli 14, „Skjár: Pása og kort“).

Rúnalistinn (M5) og stóra kortið (M2) eru tóm spjöld í M1.
"""

import pygame

from .. import strings
from ..config import UI, WINDOW
from ..core.input import BUFFERED_ACTIONS
from ..ui import layout
from ..ui.widgets import (Button, button_list_input, draw_panel,
                          draw_text_spec, focus_first)
from .base import GameState

L = layout.PAUSE
SECONDS_PER_MINUTE = 60
FLOOR_NUMBER_M1 = 1          # eina hæðin í M1; kortagerð kemur í M2


def format_time(seconds):
    total = int(seconds)
    return f"{total // SECONDS_PER_MINUTE:02d}:{total % SECONDS_PER_MINUTE:02d}"


class PauseState(GameState):
    is_overlay = True

    def __init__(self, game=None):
        super().__init__(game)
        self.run = None
        self.buttons = []
        self._mouse = None
        self._dim = None

    def enter(self, run=None, **kwargs):
        self.run = run
        P = strings.PAUSE
        self.buttons = [
            Button(L["btn_resume"]["rect"], P["resume"], self._resume),
            Button(L["btn_settings"]["rect"], P["settings"], enabled=False),
            Button(L["btn_abandon"]["rect"], P["abandon"], self._to_menu),
            Button(L["btn_menu"]["rect"], P["menu"], self._to_menu),
        ]
        focus_first(self.buttons)
        self._mouse = tuple(self.game.input.mouse_pos) if self.game else None

    def exit(self):
        if self.game is not None:
            for action in BUFFERED_ACTIONS:
                self.game.input.consume(action)

    # ── Aðgerðir ──────────────────────────────────
    def _resume(self):
        self.game.stack.pop()

    def _to_menu(self):
        from .main_menu import MainMenuState
        self.game.stack.pop()
        self.game.stack.switch(MainMenuState(self.game))

    # ── Inntak ────────────────────────────────────
    def handle_input(self, inp):
        if inp.pressed("pause"):
            self._resume()
            return
        self._mouse = button_list_input(self.buttons, inp, self._mouse)

    # ── Teikning ──────────────────────────────────
    def draw(self, surf, alpha):
        if self._dim is None:
            self._dim = pygame.Surface(WINDOW, pygame.SRCALPHA)
            self._dim.fill((0, 0, 0, layout.DIM_ALPHA))
        surf.blit(self._dim, (0, 0))

        assets = self.game.assets
        for key in ("panel_runes", "panel_menu", "panel_map"):
            draw_panel(surf, L[key]["rect"])
        draw_text_spec(surf, assets, strings.PAUSE["title"], L["title"], UI["text"])
        for b in self.buttons:
            b.draw(surf, assets)

        run = self.run
        time_s = run.time_s if run is not None else 0.0
        seed = run.seed if run is not None else 0
        info = strings.PAUSE["run_info"].format(
            floor=FLOOR_NUMBER_M1, time=format_time(time_s), seed=seed)
        draw_text_spec(surf, assets, info, L["run_info"], UI["text_dim"])
