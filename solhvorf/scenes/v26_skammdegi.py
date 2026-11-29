"""Senur V26 · Skammdegi: spjald kertanna, kertin í glugganum og lína pásunnar.

v26_kertin_panel   spjaldið „Kertin“ opið: Skammdegi 1–7 opið, 6 sigruð, stig 3 valið.
v26_kertin_room    baðstofan eftir 6 sigruð stig: sex af þrettán kertum loga í glugganum og
                   Sunna stendur við „[E] Kertin“.
v26_pause_line     pása á Skammdegi 3: línan „… · Skammdegi 3“ undir hnöppunum.
"""

from pygame.math import Vector2

from ..hub_features import SLOTS
from . import scene
from .base import new_run, place, protect, step, tap, veteran

OPEN = 7
BEST = {"atgeir": 6, "sax": 4, "slongva": 2}     # 6 stig sigruð (með Atgeir)
SELECTED = 3
PAUSE_LEVEL = 3


def _skammdegi(game, open_=OPEN, selected=SELECTED, best=None):
    game.save_data["meta"]["skammdegi"] = {"open": open_, "selected": selected,
                                           "best": dict(BEST if best is None else best)}


def _hub(game):
    veteran(game, achievements=False)
    game.meta.silver = 180
    meta = game.save_data["meta"]
    meta["weapons_unlocked"] = ["atgeir", "sax", "slongva"]
    meta["selected_weapon"] = "atgeir"
    _skammdegi(game)
    game.open_hub()
    game.fx.clear()
    return game.stack.top


@scene("v26_kertin_panel", steps=6)
def v26_kertin_panel(game):
    """Spjaldið „Kertin“: 13 kerti, sex loga, 1–7 opin, stig 3 valið."""
    hub = _hub(game)
    place(hub.player, Vector2(SLOTS["kertin"]["pos"]) + Vector2(0, 8))
    step(game, 2)
    tap(game, "e")


@scene("v26_kertin_room", steps=60)
def v26_kertin_room(game):
    """Baðstofan eftir sex sigruð stig: sex kerti loga í glugganum; [E] Kertin."""
    hub = _hub(game)
    place(hub.player, Vector2(SLOTS["kertin"]["pos"]) + Vector2(0, 8))
    step(game, 2)


@scene("v26_pause_line", steps=3)
def v26_pause_line(game):
    """Pása á Skammdegi 3: „1. hæð · … · seed … · Skammdegi 3“."""
    veteran(game)
    _skammdegi(game, open_=PAUSE_LEVEL, selected=PAUSE_LEVEL, best={})
    run = new_run(game)
    protect(run)
    step(game, 20)
    tap(game, "escape")
