"""PauseState: overlay sem frystir RunState (kafli 14, „Skjár: Pása og kort“).

Rúnalistinn (M5): tákn, nafn og áhrif hverrar rúnar runsins (mest 8 línur);
stóra kortið (M2) er 4 px á tile.
"""

import pygame

from .. import strings
from ..config import RARITY_COLORS, RUNES, UI, WINDOW
from ..core.input import BUFFERED_ACTIONS
from ..ui import layout
from ..ui.glyphs import draw_glyph
from ..ui.widgets import (UI_BACK, Button, button_list_input, draw_panel, draw_text,
                          draw_text_spec, focus_first, play_ui)
from .base import GameState

L = layout.PAUSE
SECONDS_PER_MINUTE = 60
DEFAULT_FLOOR_NUMBER = 1     # ef ekkert run fylgir
ELLIPSIS = "…"


def fit_text(font, text, max_w):
    """Textinn óbreyttur ef hann kemst fyrir í max_w px, annars styttur með „…“."""
    if font.size(text)[0] <= max_w:
        return text
    while text and font.size(text + ELLIPSIS)[0] > max_w:
        text = text[:-1]
    return text.rstrip() + ELLIPSIS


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
            Button(L["btn_settings"]["rect"], P["settings"], self._settings),
            Button(L["btn_abandon"]["rect"], P["abandon"], self._abandon),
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

    def _settings(self):
        from .settings import SettingsState
        self.game.stack.push(SettingsState(self.game))

    def _run_state(self):
        """Runið undir pásunni (self.run, annars RunState í staflanum)."""
        if self.run is not None:
            return self.run
        from .run import RunState
        for state in reversed(self.game.stack.states):
            if isinstance(state, RunState):
                return state
        return None

    def _end_run(self):
        """Runið endar sem "abandoned": silfrið lagt inn (RunState.abandon)."""
        run = self._run_state()
        if run is not None:
            run.abandon()

    def _abandon(self):
        """„Hætta í runi“ → baðstofan (kafli 21)."""
        self._end_run()
        self.game.stack.pop()
        self.game.open_hub()

    def _to_menu(self):
        from .main_menu import MainMenuState
        self._end_run()
        self.game.fade()
        self.game.stack.pop()
        self.game.stack.switch(MainMenuState(self.game))

    # ── Inntak ────────────────────────────────────
    def handle_input(self, inp):
        if inp.pressed("pause"):
            play_ui(self.game, UI_BACK)
            self._resume()
            return
        self._mouse = button_list_input(self.buttons, inp, self._mouse, game=self.game)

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
        self._draw_runes(surf, run)
        self._draw_map(surf, run)
        time_s = run.time_s if run is not None else 0.0
        seed = run.seed if run is not None else 0
        ctx = getattr(run, "ctx", None)
        floor_n = ctx.biome_index if ctx is not None else DEFAULT_FLOOR_NUMBER
        info = strings.PAUSE["run_info"].format(
            floor=floor_n, time=format_time(time_s), seed=seed)
        draw_text_spec(surf, assets, info, L["run_info"], UI["text_dim"])

    def _draw_runes(self, surf, run):
        """panel_runes: fyrirsögn „Rúnir“ og ein lína á rún (tákn, nafn, áhrif)."""
        R = layout.PAUSE_RUNES
        assets = self.game.assets
        panel = pygame.Rect(L["panel_runes"]["rect"])
        h = R["header"]
        draw_text(surf, assets, strings.PAUSE["runes"], (panel.x + h["dx"], panel.y + h["dy"]),
                  h["size"], UI["text"], "left")
        ctx = getattr(run, "ctx", None)
        runes = list(ctx.runes) if ctx is not None else []
        g, n, e = R["glyph"], R["name"], R["effect"]
        gw, gh = g["size"]
        effect_font = assets.font(e["size"])
        max_w = panel.right - R["pad_right"] - (panel.x + e["dx"])
        for i, rid in enumerate(runes[-R["max"]:]):
            top = panel.y + R["first_row_dy"] + i * R["row_h"]
            color = RARITY_COLORS[RUNES[rid]["rarity"]]
            box = pygame.Rect(panel.x + g["dx"], top + (R["row_h"] - gh) // 2, gw, gh)
            draw_glyph(surf, rid, box, color, g["width"])
            info = strings.RUNES[rid]
            draw_text(surf, assets, info["name"], (panel.x + n["dx"], top + n["dy"]), n["size"],
                      UI["text"], "left")
            draw_text(surf, assets, fit_text(effect_font, info["effect"], max_w),
                      (panel.x + e["dx"], top + e["dy"]), e["size"], UI["text_dim"], "left")

    def _draw_map(self, surf, run):
        """Stóra kortið í panel_map (4 px á tile), ef runið hefur hæð með herbergjum."""
        floor = getattr(run, "floor", None)
        minimap = getattr(run, "minimap", None)
        if floor is None or not floor.rooms or minimap is None:
            return
        minimap.draw_large(surf, L["panel_map"]["rect"], floor, run.player.pos,
                           layout.PAUSE_MAP_SCALE, run.map_reveal)
