"""Senur V44 · seed-innsláttur.

hub_kertin_seed    spjaldið „Kertin“ opið (Skammdegi 1–7 opið, stig 3 valið) og seed 20261221
                   slegið inn í línuna „Seed“ neðst; „Síðasta seed“ sýnir seed síðasta runs.
v44_seed_panel     Skammdegi lokað og eitt run að baki: eigið spjald „[E] Seed“ með línunum
                   tveimur og 12345 slegið inn.
"""

from pygame.math import Vector2

from ..hub_features import SLOTS
from . import scene
from .base import place, step, tap, veteran

TYPED = "20261221"
LAST_SEED = 1977
OPEN = 7
SELECTED = 3
BEST = {"atgeir": 6, "sax": 4, "slongva": 2}


def _history(game, seed=LAST_SEED):
    game.save_data["run_history"][:] = [{
        "date": "2026-12-20T21:42:33", "weapon": "atgeir", "result": "death",
        "biome_reached": 1, "rooms_cleared": 3, "time_s": 312.4, "kills": 17, "silver": 41,
        "runes": [], "seed": seed, "killed_by": "draugur"}]


def _hub(game, open_):
    veteran(game, achievements=False)
    game.meta.silver = 180
    meta = game.save_data["meta"]
    meta["weapons_unlocked"] = ["atgeir", "sax", "slongva"]
    meta["selected_weapon"] = "atgeir"
    meta["skammdegi"] = {"open": open_, "selected": SELECTED if open_ else 0,
                         "best": dict(BEST) if open_ else {}}
    _history(game)
    game.open_hub()
    game.fx.clear()
    return game.stack.top


def _type(game, text):
    for ch in text:
        tap(game, ch)


@scene("hub_kertin_seed", steps=6)
def hub_kertin_seed(game):
    """Spjald Kertanna með innslegnu seed 20261221 í línunni „Seed“."""
    hub = _hub(game, OPEN)
    place(hub.player, Vector2(SLOTS["kertin"]["pos"]) + Vector2(0, 8))
    step(game, 2)
    tap(game, "e")
    _type(game, TYPED)


@scene("v44_seed_panel", steps=6)
def v44_seed_panel(game):
    """Skammdegi lokað, eitt run að baki: eigið spjald með „Seed“ og „Síðasta seed“."""
    hub = _hub(game, 0)
    place(hub.player, Vector2(SLOTS["kertin"]["pos"]) + Vector2(0, 8))
    step(game, 2)
    tap(game, "e")
    _type(game, "12345")
