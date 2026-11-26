"""RuneChoiceState: val á rún af 1–3 spjöldum (kafli 14, „Skjár: Rúnaval“; kafli 21).

Overlay sem frystir RunState. `enter(run=..., offer=[id, ...], can_skip=True,
on_done=None)`. Val: `run.take_rune(id)`, pop og svo `on_done(id)` (None ef sleppt).
"""

import pygame

from .. import strings
from ..config import RARITY_COLORS, RUNES, UI, WINDOW
from ..core.input import BUFFERED_ACTIONS
from ..ui import layout
from ..ui.glyphs import draw_glyph
from ..ui.widgets import (BORDER_PX, UI_BACK, UI_MOVE, UI_SELECT, draw_text, draw_text_spec,
                          play_ui)
from .base import GameState

L = layout.RUNE_CHOICE
PICK_ACTIONS = ("pick_1", "pick_2", "pick_3")

# ── Spjöldin renna upp (kafli 14): fastar sem ekki eru í config.py ──
CARD_SLIDE_PX = 40          # spjald byrjar 40 px neðar
CARD_SLIDE_MS = 200         # og rennur upp (og birtist) á 200 ms
MS_PER_S = 1000.0


def wrap_text(font, text, max_w):
    """Brýtur texta í línur sem eru mest max_w px (orð sem er lengra fær eigin línu)."""
    lines = []
    line = ""
    for word in text.split():
        test = f"{line} {word}" if line else word
        if line and font.size(test)[0] > max_w:
            lines.append(line)
            line = word
        else:
            line = test
    if line:
        lines.append(line)
    return lines


def card_xs(n):
    """x efri vinstri horna n spjalda (1–3)."""
    return L["card_x"][max(1, min(3, n))][:n]


class RuneChoiceState(GameState):
    is_overlay = True

    def __init__(self, game=None):
        super().__init__(game)
        self.run = None
        self.offer = []
        self.can_skip = True
        self.on_done = None
        self.focus = 0
        self.age_ms = 0.0
        self.done = False
        self._mouse = None
        self._dim = None

    # ── Líftími ───────────────────────────────────
    def enter(self, run=None, offer=(), can_skip=True, on_done=None, **kwargs):
        self.run = run
        self.offer = list(offer)[:len(PICK_ACTIONS)]
        self.can_skip = bool(can_skip)
        self.on_done = on_done
        self.focus = 0
        self.age_ms = 0.0
        self.done = False
        self._mouse = tuple(self.game.input.mouse_pos) if self.game else None

    def exit(self):
        if self.game is not None:
            for action in BUFFERED_ACTIONS:
                self.game.input.consume(action)

    # ── Rammar ────────────────────────────────────
    def card_rects(self):
        w, h = L["card_size"]
        return [pygame.Rect(x, L["card_y"], w, h) for x in card_xs(len(self.offer))]

    def card_progress(self, i):
        """0 → 1: hversu langt spjald i er komið (byrjar i × card_stagger_ms)."""
        t = (self.age_ms - i * UI["card_stagger_ms"]) / CARD_SLIDE_MS
        return max(0.0, min(1.0, t))

    # ── Aðgerðir ──────────────────────────────────
    def choose(self, index):
        if self.done or not (0 <= index < len(self.offer)):
            return
        rune_id = self.offer[index]
        self.done = True
        play_ui(self.game, UI_SELECT)
        if self.run is not None:
            self.run.take_rune(rune_id)
        self.game.stack.pop()
        if self.on_done is not None:
            self.on_done(rune_id)

    def skip(self):
        if self.done or not self.can_skip:
            return
        self.done = True
        play_ui(self.game, UI_BACK)
        self.game.stack.pop()
        if self.on_done is not None:
            self.on_done(None)

    # ── Inntak og uppfærsla ───────────────────────
    def handle_input(self, inp):
        if self.done:
            return
        n = len(self.offer)
        for i, action in enumerate(PICK_ACTIONS[:n]):
            if inp.pressed(action):
                self.choose(i)
                return
        if inp.pressed("pause"):
            self.skip()
            return
        before = self.focus
        if inp.pressed("move_left") and n:
            self.focus = max(0, self.focus - 1)
        if inp.pressed("move_right") and n:
            self.focus = min(n - 1, self.focus + 1)
        mouse = tuple(inp.mouse_pos)
        rects = self.card_rects()
        if self._mouse is not None and mouse != self._mouse:
            for i, r in enumerate(rects):
                if r.collidepoint(mouse):
                    self.focus = i
                    break
        self._mouse = mouse
        if self.focus != before:
            play_ui(self.game, UI_MOVE)
        if inp.pressed("primary"):
            for i, r in enumerate(rects):
                if r.collidepoint(mouse):
                    self.choose(i)
                    return
        if inp.pressed("confirm") and n:
            self.choose(self.focus)

    def update(self, dt):
        self.age_ms += dt * MS_PER_S
        if self.game is not None:
            self.game.events.flush()

    # ── Teikning ──────────────────────────────────
    def hint_text(self):
        C = strings.RUNE_CHOICE
        picks = " ".join(C["pick"].format(n=i + 1) for i in range(len(self.offer)))
        text = picks + C["pick_suffix"]
        if self.can_skip:
            text += C["skip"]
        return text

    def draw(self, surf, alpha):
        if self._dim is None:
            self._dim = pygame.Surface(WINDOW, pygame.SRCALPHA)
            self._dim.fill((0, 0, 0, layout.DIM_ALPHA))
        surf.blit(self._dim, (0, 0))
        assets = self.game.assets
        draw_text_spec(surf, assets, strings.RUNE_CHOICE["title"], L["title"], UI["text"])
        for i, rect in enumerate(self.card_rects()):
            p = self.card_progress(i)
            if p <= 0:
                continue
            card = self._card_surface(self.offer[i], i == self.focus)
            if p < 1:
                card.set_alpha(int(round(255 * p)))
            surf.blit(card, (rect.x, rect.y + round(CARD_SLIDE_PX * (1.0 - p))))
        draw_text_spec(surf, assets, self.hint_text(), L["hint"], UI["text_dim"])

    def _card_surface(self, rune_id, focused):
        """Eitt spjald teiknað í eigin Surface (hnit miðað við spjaldið)."""
        assets = self.game.assets
        w, h = L["card_size"]
        y0 = L["card_y"]
        card = pygame.Surface((w, h), pygame.SRCALPHA)
        rect = card.get_rect()
        pygame.draw.rect(card, pygame.Color(UI["panel_hi"] if focused else UI["panel"]), rect)
        pygame.draw.rect(card, pygame.Color(UI["focus"] if focused else UI["line"]), rect,
                         BORDER_PX)
        cx = w // 2
        rarity = RUNES[rune_id]["rarity"]
        color = RARITY_COLORS[rarity]
        g = L["glyph"]
        gw, gh = g["size"]
        frame = pygame.Rect(cx - gw // 2, g["y"] - y0, gw, gh)
        draw_glyph(card, rune_id, frame, color, g["width"], unit=g["unit"])
        info = strings.RUNES[rune_id]
        draw_text(card, assets, info["name"], (cx, L["name"]["y"] - y0), L["name"]["size"],
                  UI["text"])
        draw_text(card, assets, strings.RUNE_CHOICE["meaning"].format(meaning=info["meaning"]),
                  (cx, L["meaning"]["y"] - y0), L["meaning"]["size"], UI["text_dim"])
        e = L["effect"]
        font = assets.font(e["size"])
        for n, line in enumerate(wrap_text(font, info["effect"], e["wrap"])):
            draw_text(card, assets, line, (cx, e["y"] - y0 + n * e["line_h"]), e["size"],
                      UI["text"])
        draw_text(card, assets, strings.RARITY_NAMES[rarity], (cx, L["rarity"]["y"] - y0),
                  L["rarity"]["size"], color)
        return card
