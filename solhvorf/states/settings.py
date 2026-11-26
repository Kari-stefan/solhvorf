"""SettingsState: stillingar (kafli 14, „Aðrir skjáir“; kafli 21 og 25).

Overlay í listaramma Ömmu: níu línur, 46 px hver (þrír sleðar fyrir hljóðstyrk,
fimm rofar og sleði fyrir screen shake). Hver breyting er skrifuð strax í
save_data["settings"], Game.apply_settings() beitir henni og Game.save() vistar;
vistað er aftur þegar skjánum er lokað (kafli 21).
"""

import pygame

from .. import strings
from ..config import UI, WINDOW
from ..core.input import BUFFERED_ACTIONS
from ..ui import layout
from ..ui.widgets import (UI_BACK, UI_MOVE, UI_SELECT, Slider, Toggle, draw_panel,
                          draw_text_spec, play_ui)
from .base import GameState

L = layout.SETTINGS
PERCENT = 100                # sleði 0–100 ↔ stilling 0.0–1.0

# (lykill í save_data["settings"], tegund línu) í þeirri röð sem línurnar birtast.
ROWS = (
    ("master_volume", Slider),
    ("sfx_volume", Slider),
    ("music_volume", Slider),
    ("muted", Toggle),
    ("fullscreen", Toggle),
    ("vsync", Toggle),
    ("damage_numbers", Toggle),
    ("show_fps", Toggle),
    ("screen_shake", Slider),
)


def row_rect(i):
    """Lína i (0..8): (252, 154 + i × 46), 776 × 40."""
    x, y, w, _ = L["list"]["rect"]
    pad = L["row_pad"]
    return pygame.Rect(x + pad, y + L["row_top"] + i * L["row_pitch"], w - 2 * pad,
                       L["row_h"])


def to_widget(kind, value):
    if kind is Slider:
        return int(round(float(value) * PERCENT))
    return bool(value)


def to_setting(kind, value):
    if kind is Slider:
        return value / PERCENT
    return bool(value)


class SettingsState(GameState):
    is_overlay = True

    def __init__(self, game=None):
        super().__init__(game)
        self.rows = []               # [(lykill, widget)]
        self.focus = 0
        self._mouse = None
        self._drag = None            # Slider sem verið er að draga
        self._dim = None

    # ── Líftími ───────────────────────────────────
    def enter(self, **kwargs):
        self.rows = []
        for i, (key, kind) in enumerate(ROWS):
            label = strings.SETTINGS[key]
            if kind is Slider:
                widget = Slider(row_rect(i), label)
            else:
                widget = Toggle(row_rect(i), label)
            self.rows.append((key, widget))
        self.focus = 0
        self._drag = None
        self._sync()
        self._mouse = tuple(self.game.input.mouse_pos) if self.game else None

    def exit(self):
        if self.game is not None:
            for action in BUFFERED_ACTIONS:
                self.game.input.consume(action)

    @property
    def settings(self):
        return self.game.settings

    @property
    def widgets(self):
        return [w for _, w in self.rows]

    @property
    def keys(self):
        return [k for k, _ in self.rows]

    def _sync(self):
        """Widgetin fylgja vistuninni (t.d. ef M eða F11 breytti stillingu)."""
        settings = self.settings
        for i, (key, widget) in enumerate(self.rows):
            value = to_widget(type(widget), settings[key])
            if isinstance(widget, Slider):
                if widget is not self._drag:
                    widget.set(value)
            else:
                widget.value = value
            widget.focused = i == self.focus

    # ── Breytingar ────────────────────────────────
    def commit(self, index):
        """Gildi línu index skrifað í stillingarnar, beitt strax og vistað strax."""
        key, widget = self.rows[index]
        value = to_setting(type(widget), widget.value)
        if self.settings.get(key) == value:
            return False
        self.settings[key] = value
        self.game.apply_settings()
        self.game.save()
        return True

    def change(self, index, direction):
        """A/D (direction −1/+1): sleði um eitt skref, rofi víxlast."""
        _, widget = self.rows[index]
        if isinstance(widget, Slider):
            widget.adjust(direction)
        else:
            widget.toggle()
        return self.commit(index)

    def _change_with_sound(self, index, direction):
        """A/D eða Enter: rofi → ui_select; sleði sem breytist → ui_move."""
        is_toggle = isinstance(self.rows[index][1], Toggle)
        changed = self.change(index, direction)
        if is_toggle:
            play_ui(self.game, UI_SELECT)
        elif changed:
            play_ui(self.game, UI_MOVE)
        return changed

    def close(self):
        self._drag = None
        self.game.save()             # kafli 21: vistast þegar skjánum er lokað
        self.game.stack.pop()

    # ── Inntak ────────────────────────────────────
    def handle_input(self, inp):
        if inp.pressed("pause"):
            play_ui(self.game, UI_BACK)
            self.close()
            return
        self._sync()
        n = len(self.rows)
        before = self.focus
        if inp.pressed("move_up"):
            self.focus = (self.focus - 1) % n
        if inp.pressed("move_down"):
            self.focus = (self.focus + 1) % n

        mouse = tuple(inp.mouse_pos)
        if self._mouse is not None and mouse != self._mouse and self._drag is None:
            for i in range(n):
                if row_rect(i).collidepoint(mouse):
                    self.focus = i
                    break
        self._mouse = mouse
        if self.focus != before:
            play_ui(self.game, UI_MOVE)

        if inp.pressed("primary"):
            for i, (_, widget) in enumerate(self.rows):
                if not widget.rect.collidepoint(mouse):
                    continue
                self.focus = i
                if isinstance(widget, Toggle):
                    play_ui(self.game, UI_SELECT)
                    widget.toggle()
                    self.commit(i)
                elif widget.hit_track(mouse):
                    self._drag = widget
                    widget.set_from_x(mouse[0])
                    self.commit(i)
                break
        elif self._drag is not None:
            if inp.held("primary"):
                self._drag.set_from_x(mouse[0])
                self.commit(self.widgets.index(self._drag))
            else:
                self._drag = None

        if inp.pressed("move_left"):
            self._change_with_sound(self.focus, -1)
        if inp.pressed("move_right"):
            self._change_with_sound(self.focus, 1)
        if inp.pressed("confirm") and isinstance(self.rows[self.focus][1], Toggle):
            self._change_with_sound(self.focus, 1)
        for i, (_, widget) in enumerate(self.rows):
            widget.focused = i == self.focus

    # ── Teikning ──────────────────────────────────
    def draw(self, surf, alpha):
        if self._dim is None:
            self._dim = pygame.Surface(WINDOW, pygame.SRCALPHA)
            self._dim.fill((0, 0, 0, layout.LIST_DIM_ALPHA))
        surf.blit(self._dim, (0, 0))
        self._sync()
        assets = self.game.assets
        S = strings.SETTINGS
        draw_text_spec(surf, assets, S["title"], L["title"], UI["text"])
        draw_panel(surf, L["list"]["rect"])
        for _, widget in self.rows:
            widget.draw(surf, assets)
        draw_text_spec(surf, assets, S["hint"], L["hint"], UI["text_dim"])
