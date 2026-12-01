"""Senur V40 (stýring og endurkortlagning takka).

controls       Stillingar úr aðalvalmynd, flipinn „Stýring“: Nota hefur verið færð á F
               (með Enter á reitnum og F), og annar reitur Dash bíður eftir takka
               („Ýttu á takka …“).
controls_pad   Sami flipi með stýripinna tengdan (gervi-Controller), skrunað neðst:
               Titringur, Miðunaraðstoð, Dauðsvæði og „Sjálfgefnir takkar“; merkin í
               ábendingalínunni fylgja pinnanum ([↑/↓], [B]).
pad_hud        Run með stýripinna í notkun: merki reitanna (RT, LT, B, A) og miðunarörin
               20 px frá Sunnu til hægri og upp.
"""

import pygame

from . import scene
from .base import _menu, new_run, protect, step, tap

SETTLE = 10
CONTROLS_TABS = 4               # E fjórum sinnum: Almennt → … → Stýring


def _controls(game):
    menu = _menu(game)
    step(game, SETTLE)
    menu._settings()
    for _ in range(CONTROLS_TABS):
        tap(game, "e")
    return game.stack.top


def _focus(game, top, action, slot):
    from ..states.settings import controls_actions
    index = controls_actions().index(action)
    while top.ctrl_focus != index:
        tap(game, "s")
    tap(game, "d" if slot else "a")


@scene("controls", steps=3)
def controls(game):
    """Flipinn „Stýring“ með einni endurbindingu (Nota → F) og „Ýttu á takka …“."""
    top = _controls(game)
    _focus(game, top, "interact", 0)
    tap(game, "return")
    tap(game, "f")
    _focus(game, top, "dash", 1)
    tap(game, "return")


class _FakeController:
    """Gervi-pinni (enginn pinni er tengdur vélinni)."""

    def rumble(self, *_a):
        return True

    def quit(self):
        pass


def _pad_event(kind, **kw):
    from ..core import pad
    return pygame.event.Event(getattr(pad, kind), instance_id=1, **kw)


def _button(name, down=True):
    from ..core import pad
    return _pad_event("BUTTON_DOWN" if down else "BUTTON_UP", button=pad.BUTTON_CODES[name])


@scene("controls_pad", steps=3)
def controls_pad(game):
    """Flipinn „Stýring“ með pinna tengdan, skrunað neðst (línur pinnans)."""
    inp = game.input
    inp.pad = _FakeController()
    inp.pad_connected = True
    top = _controls(game)
    step(game, 1, [_button("x")])
    step(game, 1, [_button("x", False)])
    inp.menu_mode = True
    top.ctrl_focus = top.ctrl_items().index("aim_assist")
    top._ctrl_show_focus()


@scene("pad_hud", steps=3)
def pad_hud(game):
    """Run með pinna í notkun: merki reitanna og miðunarörin."""
    from ..core import pad
    run = new_run(game)
    protect(run)
    step(game, SETTLE)
    step(game, 1, [_button("x")])
    step(game, 1, [_button("x", False), _pad_event("AXIS_MOTION", axis=pad.AXIS_RX, value=23000),
                   _pad_event("AXIS_MOTION", axis=pad.AXIS_RY, value=-23000)])
