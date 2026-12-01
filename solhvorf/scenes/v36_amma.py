"""Senur V36 · Amma talar, heimkoman, eftirmáli og sannur endir. Hlið á efni eru á
(meta.unlocks.install), eins og leikmaður sér leikinn; vistun í minni og föst klukka.

v36_hub_amma_line          Sunna gengur að Ömmu (hægra megin við hana): blaðran með
                           almennri línu og sama lína neðst í spjaldinu er ekki opið.
v36_hub_after_death        baðstofan strax eftir dauða af völdum Skuggabaldurs: lengsta
                           línan (3 línur) yfir Ömmu; Sunna á upphafsstað.
v36_hub_dawn_window        heimsóknin eftir sigur: morgunroði í glugganum, jólastjarnan
                           (Þrettándinn) og sex smákerti V26 loga.
v36_epilogue_sol           eftirmálinn eftir fyrsta sigur, önnur línan.
v36_epilogue_threttandinn  Þrettándinn: brennan á hlaðinu og sveinarnir á leið upp fjallið.
v36_title_year1            aðalvalmyndin eftir fyrsta sigur: lína úr STORY_AFTER.
"""

from pygame.math import Vector2

from ..config import FIXED_DT
from ..meta import story
from . import scene
from .base import _menu, fixed_clock, place, step, veteran

SILVER_LOW = 12                         # ekkert kaupanlegt: blaðran sýnir ekki kaup


def _gated(game):
    from ..meta.unlocks import install
    fixed_clock(game)
    return install(game, gating=True)


def _played(game, runs=6, won=0, said=("first_visit", "first_death", "fall_natttroll")):
    """Reynd vistun: run að baki, söguáfangar sagðir, lítið silfur."""
    veteran(game, achievements=False)
    _gated(game)
    data = game.save_data
    data["stats"].update(runs_started=runs, runs_won=won)
    data["meta"]["silver"] = SILVER_LOW
    st = story.ensure_story(data)
    st["said"] = list(said)
    return data


def _history(data, result, killed_by=None, weapon="atgeir", biome=2):
    data["run_history"].insert(0, {
        "date": "2026-12-21T16:42:10", "weapon": weapon, "result": result,
        "biome_reached": biome, "rooms_cleared": 6, "time_s": 600.0, "kills": 30,
        "silver": 40, "runes": [], "seed": 20261221,
        "killed_by": killed_by if result == "death" else None})
    data["stats"]["runs_by_weapon"] = {weapon: 4}


def _hub(game):
    game.open_hub()
    game.fx.clear()
    return game.stack.top


@scene("v36_hub_amma_line", steps=30)
def v36_hub_amma_line(game):
    """Sunna kemur að Ömmu: blaðran (almenn lína) yfir Ömmu; Sunna hægra megin."""
    _played(game, runs=7)               # engin run-saga: almenn lína nr. 7
    hub = _hub(game)
    place(hub.player, hub.amma.pos + Vector2(18, 6))
    step(game, 2)


@scene("v36_hub_after_death", steps=40)
def v36_hub_after_death(game):
    """Strax eftir dauða af völdum Skuggabaldurs (fyrsta sinn): lengsta línan."""
    data = _played(game, runs=4)
    _history(data, "death", killed_by="skuggabaldur")
    data["stats"]["deaths_by_source"] = {"skuggabaldur": 1, "draugur": 2}
    story.on_run_ended(game, result="death")
    _hub(game)


@scene("v36_hub_dawn_window", steps=40)
def v36_hub_dawn_window(game):
    """Eftir sigur: morgunroði í glugganum, jólastjarnan og sex kerti V26 loga."""
    data = _played(game, runs=20, won=3,
                   said=story.MILESTONES)
    _history(data, "victory", biome=3)
    data["meta"]["skammdegi"] = {"open": 7, "selected": 0,
                                 "best": {"atgeir": 6, "sax": 4}}
    story.ensure_story(data)["endings"] = ["sol", "threttandinn"]
    story.on_run_ended(game, result="victory")
    hub = _hub(game)
    place(hub.player, Vector2(200, 96))
    step(game, 2)


def _epilogue(game, variant, t_ms):
    from ..states.epilogue import EpilogueState
    data = _played(game, runs=3, won=1)
    state = EpilogueState(game, variant)
    game.stack.switch(state)
    game.fx.clear()
    steps = int(t_ms / 1000.0 / FIXED_DT)
    step(game, steps)
    return data


@scene("v36_epilogue_sol", steps=2)
def v36_epilogue_sol(game):
    """Eftirmálinn eftir fyrsta sigur: önnur línan yfir sólinni (4,5 s inn)."""
    _epilogue(game, "sol", 4500)


@scene("v36_epilogue_threttandinn", steps=2)
def v36_epilogue_threttandinn(game):
    """Þrettándinn 10,5 s inn: brennan, sveinarnir á leið upp og fjórða línan."""
    _epilogue(game, "threttandinn", 10500)


@scene("v36_title_year1", steps=2)
def v36_title_year1(game):
    """Aðalvalmyndin eftir fyrsta sigur: fyrsta lína STORY_AFTER."""
    from .. import strings
    from ..states.main_menu import STORY_LINE_MS
    _gated(game)
    data = game.save_data
    data["stats"]["runs_won"] = 1
    story.sync_year(data)
    menu = _menu(game)
    menu.story_ms = len(strings.STORY) * STORY_LINE_MS + STORY_LINE_MS / 2
