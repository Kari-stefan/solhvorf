"""Senur V48 · útgáfuumgjörð.

about   „Um leikinn“ opið yfir aðalvalmyndinni (F1 eftir 1 s): titill, útgáfa, þjóðtrúin,
        útgáfur Python / pygame / SDL, leyfi þriðju aðila, möppurnar og línan um skráningu
        spilunar. (Senan `menu` sýnir „v3.0.0 · [F1] Um leikinn“ neðst til vinstri.)

Möppurnar í senunni eru undir föstu `SOLHVORF_HOME` (SCENE_HOME) meðan yfirlagið opnast, svo
myndin sé eins á öllum vélum og sýni ekki notendamöppu vélarinnar. Slóðin er aðeins lesin
sem strengur: ekkert er búið til, lesið né skrifað á diski.
"""

import os

from . import scene
from .base import _menu, step, tap

SCENE_HOME = os.path.join(os.sep, "Leikir", "Solhvorf")
ENV_HOME = "SOLHVORF_HOME"


@scene("about", steps=30)
def about(game):
    """„Um leikinn“ opnað með F1 úr aðalvalmyndinni."""
    _menu(game)
    step(game, 60)
    old = os.environ.get(ENV_HOME)
    os.environ[ENV_HOME] = SCENE_HOME
    try:
        tap(game, "f1")                     # AboutState teiknar línurnar í enter()
    finally:
        if old is None:
            os.environ.pop(ENV_HOME, None)
        else:
            os.environ[ENV_HOME] = old
