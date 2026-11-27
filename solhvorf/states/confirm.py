"""ConfirmState: staðfesting sem yfirlag (v3 · V20).

`ConfirmState(game, title, body, yes, no, on_yes)` (eða sömu nöfn í `enter`): fyrirsögn,
texti og tveir hnappar, „Nei“ fyrst og í fókus. Enter virkjar hnappinn í fókus, A/D og
W/S færa fókus, músin eins og í öðrum hnappalistum. Esc og hægri smellur = Nei. Nei
lokar yfirlaginu (það sem var undir tekur aftur við); Já lokar því og kallar svo á
`on_yes()`.

Pásan („Hætta í runi“ og „Aðalvalmynd“) notar `ask_end_run(game, run, on_yes)`: spyr ef
runið er komið af stað (`ctx.time_s ≥ ENDSCREEN["confirm_time_s"]` eða
`ctx.rooms_cleared ≥ ENDSCREEN["confirm_rooms"]`; ekki eftir hæð) og skilar True; annars
False og kallandinn heldur áfram strax. Silfrið í textanum er það sama og
`RunState.abandon` leggur inn: `int(ctx.silver × SILVER["kept_on_death"])`.

Kyrr lög (dimma, spjald, fyrirsögn og texti) eru teiknuð einu sinni í cache.
"""

import pygame

from .. import config, strings
from ..config import SILVER, UI, WINDOW
from ..core.input import BUFFERED_ACTIONS
from ..ui import layout
from ..ui.widgets import (UI_BACK, UI_MOVE, Button, blit_panel, button_list_input,
                          focus_first, focused_index, play_ui, set_focus)
from .base import GameState

L = layout.CONFIRM
DIM_TINT = (6, 12, 34)              # sami blær og dimma pásunnar


def wrap_lines(font, text, max_w):
    """Textinn brotinn í línur sem eru mest max_w px (orð sem er lengra fær eigin línu)."""
    lines, line = [], ""
    for word in str(text).split():
        test = f"{line} {word}" if line else word
        if line and font.size(test)[0] > max_w:
            lines.append(line)
            line = word
        else:
            line = test
    if line:
        lines.append(line)
    return lines


def needs_confirm(run):
    """Er runið komið af stað (tími eða hreinsuð herbergi)? Ekki eftir hæð."""
    ctx = getattr(run, "ctx", None)
    if ctx is None:
        return False
    E = config.ENDSCREEN
    return (float(getattr(ctx, "time_s", 0.0)) >= E["confirm_time_s"]
            or int(getattr(ctx, "rooms_cleared", 0)) >= E["confirm_rooms"])


def kept_silver_of(run):
    """Silfrið sem „Hætta í runi“ leggur inn (sama og RunState.abandon)."""
    ctx = getattr(run, "ctx", None)
    silver = getattr(ctx, "silver", 0) if ctx is not None else 0
    return int(silver * SILVER["kept_on_death"])


def ask_end_run(game, run, on_yes):
    """Opnar ConfirmState („Hætta í runi?“) ef runið er komið af stað og skilar True;
    annars False (ekkert opnað, kallandinn heldur áfram)."""
    if game is None or not needs_confirm(run):
        return False
    C = strings.CONFIRM
    game.stack.push(ConfirmState(game), title=C["abandon_title"],
                    body=C["abandon_body"].format(n=kept_silver_of(run)),
                    yes=C["yes"], no=C["no"], on_yes=on_yes)
    return True


class ConfirmState(GameState):
    is_overlay = True

    def __init__(self, game=None, title="", body="", yes="", no="", on_yes=None):
        super().__init__(game)
        self.title = title
        self.body = body
        self.yes = yes
        self.no = no
        self.on_yes = on_yes
        self.buttons = []
        self.done = False
        self._mouse = None
        self._layer = None

    # ── Líftími ───────────────────────────────────
    def enter(self, title=None, body=None, yes=None, no=None, on_yes=None, **kwargs):
        if title is not None:
            self.title = title
        if body is not None:
            self.body = body
        if yes is not None:
            self.yes = yes
        if no is not None:
            self.no = no
        if on_yes is not None:
            self.on_yes = on_yes
        self.done = False
        self._layer = None
        self.buttons = [
            Button(L["btn_no"]["rect"], self.no, self._no),
            Button(L["btn_yes"]["rect"], self.yes, self._yes),
        ]
        focus_first(self.buttons)
        self._mouse = tuple(self.game.input.mouse_pos) if self.game else None

    def exit(self):
        if self.game is not None:
            for action in BUFFERED_ACTIONS:
                self.game.input.consume(action)

    # ── Aðgerðir ──────────────────────────────────
    def _no(self):
        if self.done:
            return
        self.done = True
        self.game.stack.pop()

    def _yes(self):
        if self.done:
            return
        self.done = True
        self.game.stack.pop()
        if self.on_yes is not None:
            self.on_yes()

    # ── Inntak ────────────────────────────────────
    def handle_input(self, inp):
        if self.done:
            return
        if inp.pressed("pause") or inp.pressed("secondary"):
            play_ui(self.game, UI_BACK)
            self._no()
            return
        i = focused_index(self.buttons)
        if inp.pressed("move_left") and i > 0:
            set_focus(self.buttons, i - 1)
        if inp.pressed("move_right") and 0 <= i < len(self.buttons) - 1:
            set_focus(self.buttons, i + 1)
        if focused_index(self.buttons) != i:
            play_ui(self.game, UI_MOVE)
        self._mouse = button_list_input(self.buttons, inp, self._mouse, game=self.game)

    def body_lines(self):
        b = L["body"]
        return wrap_lines(self.game.assets.font(b["size"]), self.body, b["wrap"])

    # ── Teikning ──────────────────────────────────
    def _build_layer(self):
        """Dimma, spjald, fyrirsögn og texti: ein mynd, teiknuð einu sinni."""
        assets = self.game.assets
        layer = pygame.Surface(WINDOW, pygame.SRCALPHA)
        layer.fill((*DIM_TINT, L["dim_alpha"]))
        blit_panel(layer, L["panel"]["rect"])
        t = L["title"]
        img = assets.font(t["size"]).render(self.title, True, pygame.Color(UI["text"]))
        layer.blit(img, img.get_rect(center=t["pos"]))
        b = L["body"]
        font = assets.font(b["size"])
        for n, line in enumerate(self.body_lines()):
            img = font.render(line, True, pygame.Color(UI["text"]))
            r = img.get_rect(midtop=(WINDOW[0] // 2, b["top"] + n * b["line_h"]))
            r.x -= r.x % 2
            layer.blit(img, r)
        return layer

    def draw(self, surf, alpha):
        if self._layer is None:
            self._layer = self._build_layer()
        surf.blit(self._layer, (0, 0))
        for b in self.buttons:
            b.draw(surf, self.game.assets)


__all__ = ["ConfirmState", "ask_end_run", "needs_confirm", "kept_silver_of", "wrap_lines"]
