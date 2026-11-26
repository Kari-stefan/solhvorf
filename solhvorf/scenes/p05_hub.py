"""Senur P05: baðstofan (áfangi 2).

hub_full   ný vistun: ekkert keypt, aðeins Atgeir; Sunna við upphafsstað.
hub_rich   allar flíkur keyptar og öll vopn opin, Sax valið; Sunna hjá Ömmu.
hub_strip  6 rammar (12 skref á milli) af svæðinu kringum Ömmu og eldinn, ×3.
"""

from pygame.math import Vector2

from ..config import GARMENTS, WEAPONS
from . import scene
from .base import place, step, veteran

# Svæðið kringum Ömmu og eldinn í heimshnitum sýnarinnar (640 × 360); herbergið
# (320 × 192) er miðjað: heimur (x, y) er á (x + 160, y + 84).
STRIP_RECT = (200, 128, 176, 88)


def _open(game, garments=None, weapons=None, selected=None):
    veteran(game, achievements=False)
    meta = game.save_data["meta"]
    if garments is not None:
        meta["garments"].update(garments)
    if weapons is not None:
        meta["weapons_unlocked"] = list(weapons)
    if selected is not None:
        meta["selected_weapon"] = selected
    game.meta.silver = 0
    game.open_hub()
    game.fx.clear()
    return game.stack.top


@scene("hub_full", steps=90)
def hub_full(game):
    """Baðstofan með nýrri vistun: ekkert keypt, aðeins Atgeir á rekkanum."""
    _open(game)


@scene("hub_rich", steps=90)
def hub_rich(game):
    """Allar flíkur keyptar og öll vopn opin, Sax valið; Sunna stendur hjá Ömmu
    (hún lítur upp)."""
    meta = game.save_data["meta"]
    meta["bosses_defeated"].update(natttroll=1, jolakottur=1, gryla=1)
    hub = _open(game, garments={g: len(cfg["costs"]) for g, cfg in GARMENTS.items()},
                weapons=list(WEAPONS), selected="sax")
    place(hub.player, hub.amma.pos + Vector2(18, 6))
    step(game, 1)


@scene("hub_strip", steps=60, strip=dict(frames=6, every=12, rect=STRIP_RECT, scale=3))
def hub_strip(game):
    """Ræma: Amma prjónar, eldurinn logar og kötturinn andar (Sunna til hliðar)."""
    hub = _open(game)
    place(hub.player, hub.player.pos + Vector2(80, 0))
