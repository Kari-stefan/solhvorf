"""Senur V24 · Krossgötur: skjárinn milli hæða og kvöðin í HUD á næstu hæð.

Vistun leikmanns sem hefur lokið einu runi (regla fyrsta runs: Krossgötur koma frá öðru
runi), föst seed og engin veggklukka.

crossroads_cards    Nátttröllið fellt, rúnaval valið, Sunna notar stigann: spjöldin tvö,
                    álfurinn milli þeirra og „Þegja til dögunar“; fókus á fyrra spjaldinu.
crossroads_hud      2. hæð með kvöðinni Náttmyrkri: borðinn „Kvöð: …“ og tákn kvaðarinnar
                    undir tveimur galdrastöfum í HUD.
"""

from pygame.math import Vector2

from . import scene
from .base import (hall_center, new_run, open_tile_center, place, protect, put_player, step,
                   tap, veteran)

HISTORY_ENTRY = {"date": "2026-12-20T20:00:00", "weapon": "atgeir", "result": "death",
                 "biome_reached": 1, "rooms_cleared": 3, "time_s": 412.0, "kills": 20,
                 "silver": 40, "runes": ["fe"], "seed": 7, "killed_by": "draugur"}
HUD_STAVES = ("kaupaloki", "veidistafur")
HUD_CARD = ("silfur", "nattmyrkur")


def _seasoned(game):
    """Reynd vistun með einu loknu runi (Krossgötur virkar)."""
    veteran(game)
    game.save_data["run_history"].append(dict(HISTORY_ENTRY))


@scene("crossroads_cards", steps=20)
def crossroads_cards(game):
    """Spjöldin tvö (gjöf í gulllit, kvöð dauf), álfurinn og „Þegja til dögunar“."""
    from ..entities.props import Stairs
    from ..states.rune_choice import RuneChoiceState
    _seasoned(game)
    run = new_run(game)
    protect(run)
    run._debug_boss()
    step(game, 3)
    boss = run.boss
    boss.skip_intro()
    step(game, 2)
    protect(run)
    c = hall_center(run)
    place(boss, c + Vector2(70, -50))
    put_player(run, c + Vector2(-70, 60))
    boss.die(run.player)
    for _ in range(400):
        step(game)
        top = game.stack.top
        if isinstance(top, RuneChoiceState):
            top.choose(0)
            break
    protect(run)
    step(game, 4)
    stairs = next(p for p in run.props if isinstance(p, Stairs) and p.alive)
    put_player(run, open_tile_center(run, stairs.pos + Vector2(10, 0)))
    step(game, 1)
    tap(game, "e")
    game.fx.clear()


@scene("crossroads_hud", steps=30)
def crossroads_hud(game):
    """2. hæð: borði kvaðarinnar og tákn hennar undir galdrastöfunum."""
    _seasoned(game)
    run = new_run(game)
    protect(run)
    staves = run.addons.get("staves")
    for sid in HUD_STAVES:
        staves.take(sid)
    step(game, 120)                                 # stafirnir komnir inn (bjarminn farinn)
    run.addons.get("v24_krossgotur").resolve([HUD_CARD], 0)
    step(game, 1)
    game.fx.clear()
    protect(run)
    step(game, 2)
