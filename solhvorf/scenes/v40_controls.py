"""Senur V40 (stýring og endurkortlagning takka).

controls   Stillingar úr aðalvalmynd, flipinn „Stýring“: Nota hefur verið færð á F (með
           Enter á reitnum og F), og annar reitur Dash bíður eftir takka („Ýttu á takka …“).
"""

from . import scene
from .base import _menu, step, tap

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
