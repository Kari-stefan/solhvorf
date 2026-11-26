"""GameOverState: yfirlit eftir dauða (kafli 14, „Skjár: Game over og sigur“; kafli 21).

Ekki overlay. `enter(summary=...)` sendir `run_ended` nákvæmlega einu sinni
(MetaProgression leggur silfrið inn og Game vistar). „Í baðstofuna“ byrjar
baðstofuna (`game.open_hub()`, kafli 21).

VictoryState (states/victory.py) erfir rammann: textarnir, tölurnar, run_ended og
bakgrunnurinn eru í aðskildum aðferðum sem hann yfirskrifar.
"""

import pygame

from .. import strings
from ..config import COLORS, SILVER, UI
from ..ui import layout
from ..ui.widgets import (UI_MOVE, Button, button_list_input, draw_panel, draw_text,
                          draw_text_spec, focus_first, focused_index, play_ui, set_focus)
from .base import GameState

L = layout.GAME_OVER
SECONDS_PER_MINUTE = 60


def format_time(seconds):
    total = int(seconds)
    return f"{total // SECONDS_PER_MINUTE:02d}:{total % SECONDS_PER_MINUTE:02d}"


def kept_silver(silver):
    """Silfur sem er lagt inn eftir dauða: int(silver × SILVER["kept_on_death"])."""
    return int(silver * SILVER["kept_on_death"])


class GameOverState(GameState):
    is_overlay = False
    cause_color = UI["text_dim"]       # VictoryState: ljósari (á björtum himni)

    def __init__(self, game=None):
        super().__init__(game)
        self.summary = {}
        self.buttons = []
        self._mouse = None
        self._ended_sent = False

    # ── Líftími ───────────────────────────────────
    def enter(self, summary=None, **kwargs):
        self.summary = dict(summary or {})
        G = strings.GAME_OVER
        self.buttons = [
            Button(L["btn_hub"]["rect"], G["btn_hub"], self._to_hub),
            Button(L["btn_menu"]["rect"], G["btn_menu"], self._to_menu),
        ]
        focus_first(self.buttons)
        self._mouse = tuple(self.game.input.mouse_pos) if self.game else None
        if not self._ended_sent and self.game is not None:
            self._ended_sent = True
            self.game.events.emit("run_ended", **self.run_ended_data())

    def run_ended_data(self):
        """Gögn run_ended (result, time_s, silver, biome); biome er hæðin sem náðist (1–3)."""
        s = self.summary
        return {"result": s.get("result", "death"), "time_s": s.get("time_s", 0.0),
                "silver": self.silver_amount(), "biome": s.get("biome_index", 1)}

    def silver_amount(self):
        """Silfrið sem er lagt inn (Game over: int(silver × kept_on_death))."""
        return kept_silver(self.summary.get("silver", 0))

    # ── Textar ────────────────────────────────────
    def title_text(self):
        return strings.GAME_OVER["title"]

    def cause_text(self):
        s = self.summary
        biome = strings.BIOME_NAMES_DATIVE.get(s.get("biome"), "")
        killer = strings.ENEMY_NAMES.get(s.get("killed_by"))
        if killer:
            return strings.GAME_OVER["cause"].format(biome=biome, killer=killer)
        return strings.GAME_OVER["cause_biome"].format(biome=biome)

    def silver_text(self):
        return strings.GAME_OVER["silver"].format(n=self.silver_amount())

    def seed_text(self):
        """„seed 20261221“ (kafli 13: seed sést á lokaskjá)."""
        return strings.GAME_OVER["seed"].format(seed=self.summary.get("seed", ""))

    def stat_rows(self):
        """Fimm línur (heiti, gildi): Tími, Hæð, Kills, Damage, Rúnir."""
        G = strings.GAME_OVER
        s = self.summary
        biome_name = strings.BIOME_NAMES.get(s.get("biome"), "")
        return [
            (G["time"], format_time(s.get("time_s", 0.0))),
            (G["floor"], G["floor_value"].format(n=s.get("biome_index", 1), biome=biome_name)),
            (G["kills"], str(s.get("kills", 0))),
            (G["damage"], str(s.get("damage_dealt", 0))),
            (G["runes"], str(len(s.get("runes", ())))),
        ]

    # ── Aðgerðir ──────────────────────────────────
    def _to_hub(self):
        self.game.open_hub()

    def _to_menu(self):
        from .main_menu import MainMenuState
        self.game.fade()
        self.game.stack.switch(MainMenuState(self.game))

    # ── Inntak og uppfærsla ───────────────────────
    def handle_input(self, inp):
        # A/D færa fókus milli hnappanna tveggja (W/S gera það í button_list_input).
        i = focused_index(self.buttons)
        if inp.pressed("move_left") and i > 0:
            set_focus(self.buttons, i - 1)
        if inp.pressed("move_right") and 0 <= i < len(self.buttons) - 1:
            set_focus(self.buttons, i + 1)
        if focused_index(self.buttons) != i:
            play_ui(self.game, UI_MOVE)
        self._mouse = button_list_input(self.buttons, inp, self._mouse, game=self.game)

    def update(self, dt):
        if self.game is not None:
            self.game.events.flush()

    # ── Teikning ──────────────────────────────────
    def draw_background(self, surf):
        surf.fill(pygame.Color(COLORS["bg"]))

    def draw_heading(self, surf, text, spec, color):
        """Titill og orsök (beint á bakgrunninn); VictoryState bætir við útlínu."""
        draw_text_spec(surf, self.game.assets, text, spec, color)

    def draw(self, surf, alpha):
        self.draw_background(surf)
        assets = self.game.assets
        self.draw_heading(surf, self.title_text(), L["title"], UI["text"])
        self.draw_heading(surf, self.cause_text(), L["cause"], self.cause_color)

        spec = L["stats"]
        rect = pygame.Rect(spec["rect"])
        draw_panel(surf, rect)
        rows = self.stat_rows()
        row_h = rect.h / layout.GAME_OVER_STATS_ROWS
        pad = layout.GAME_OVER_STATS_PAD
        for n, (label, value) in enumerate(rows):
            y = int(rect.y + row_h * (n + 0.5))
            draw_text(surf, assets, label, (rect.x + pad, y), spec["size"], UI["text_dim"], "left")
            draw_text(surf, assets, value, (rect.right - pad, y), spec["size"], UI["text"], "right")

        self.draw_heading(surf, self.silver_text(), L["silver"], COLORS["focus"])
        self.draw_heading(surf, self.seed_text(), L["seed"], UI["text_dim"])
        # L["ach"]: ný achievements koma í M9.
        for b in self.buttons:
            b.draw(surf, assets)
