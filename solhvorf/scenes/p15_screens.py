"""Senur P15: rúnaval, búð Huldukonunnar og pása (áfangi 2).

cards_strip       rúnaval opnast: spjöldin koma inn hvert á eftir öðru (8 rammar, 3 skref
                  á milli, allur skjárinn í hálfri stærð).
cards_full        rúnaval með einu spjaldi af hverri rarity; fókus á Magnaðri rún.
cards_two         rúnasteinn: 2 spjöld.
cards_pick_strip  rún valin með [2] (6 rammar): skjárinn lokast í sama skrefi og valið.
shop_full         búðin með 45 silfur og 4 líf af 6: rúnin (60) er ekki á færi.
shop_strip        búðin opnast (4 rammar).
pause_full        pása með 5 rúnir og hálfkannað kort.
pause_empty       pása án rúna í byrjun runs.
"""

import pygame
from pygame.math import Vector2

from . import scene
from .base import (_key_event, new_run, open_tile_center, protect, put_player, room_of, step, tap,
                   veteran)

FULL_SCREEN = (0, 0, 640, 360)      # heimshnit: allur skjárinn
HALF = 1                            # scale=1: ræman í hálfri stærð skjásins
SETTLE_STEPS = 20
FULL_OFFER = ("ur", "madur", "kaun")         # algeng, Mögnuð, sjaldgæf
TWO_OFFER = ("tyr", "sol")
PAUSE_RUNES = ("sol", "kaun", "vegvisir", "tyr", "bjarkan")
SHOP_SILVER = 45
SHOP_HP_LOSS = 2
PICK_AT_STEP = 5                    # [2] ýtt í 5. skrefi ræmunnar


def _key_at(game, at_step, name):
    """Lykli `name` ýtt niður í skrefi númer at_step héðan í frá (og sleppt í því næsta)."""
    orig = game.step_frame
    count = [0]

    def wrapped(frame_dt, events):
        count[0] += 1
        events = list(events)
        if count[0] == at_step:
            events.append(_key_event(pygame.KEYDOWN, name))
        elif count[0] == at_step + 1:
            events.append(_key_event(pygame.KEYUP, name))
        return orig(frame_dt, events)

    game.step_frame = wrapped


def _run(game):
    veteran(game)
    run = new_run(game)
    protect(run)
    step(game, SETTLE_STEPS)
    return run


@scene("cards_strip", steps=1, strip=dict(frames=8, every=3, rect=FULL_SCREEN, scale=HALF))
def cards_strip(game):
    """Rúnaval opnast (eins og eftir Boss): spjöldin snúast inn hvert á eftir öðru."""
    run = _run(game)
    run.open_rune_choice(3, source="boss", can_skip=False, offer=list(FULL_OFFER))


@scene("cards_full", steps=40)
def cards_full(game):
    """Eitt spjald af hverri rarity; fókus færður á Magnaða rún (miðjuspjaldið)."""
    run = _run(game)
    run.open_rune_choice(3, offer=list(FULL_OFFER))
    step(game, 2)
    tap(game, "d")


@scene("cards_two", steps=36)
def cards_two(game):
    """Rúnasteinn: tvö spjöld."""
    run = _run(game)
    run.open_rune_choice(2, offer=list(TWO_OFFER))


@scene("cards_pick_strip", steps=30, strip=dict(frames=6, every=2, rect=FULL_SCREEN,
                                                 scale=HALF))
def cards_pick_strip(game):
    """Spjöldin komin inn; [2] ýtt í 5. skrefi ræmunnar: valið og lokun í sama skrefi."""
    run = _run(game)
    run.open_rune_choice(3, offer=list(FULL_OFFER))
    _key_at(game, 30 + PICK_AT_STEP, "2")


def _shop(game, silver=SHOP_SILVER, hp_loss=SHOP_HP_LOSS):
    veteran(game)
    run = new_run(game)
    protect(run)
    run.ctx.silver = silver
    run._emit("silver_changed", silver=silver)
    if hp_loss:
        run.player.hp = run.player.max_hp - hp_loss
        run._emit("hp_changed", hp=run.player.hp, max_hp=run.player.max_hp)
    npc = next(p for p in run.props if getattr(p, "kind", None) == "merchant")
    put_player(run, open_tile_center(run, npc.pos + Vector2(0, 18)))
    step(game, 10)
    return run


@scene("shop_full", steps=40)
def shop_full(game):
    """Búðin: 45 silfur, 4 líf af 6; lýsisflaska og hjarta á færi, rúnin ekki."""
    _shop(game)
    tap(game, "e")


@scene("shop_strip", steps=1, strip=dict(frames=4, every=3, rect=FULL_SCREEN, scale=HALF))
def shop_strip(game):
    """Búðin opnast."""
    _shop(game)
    _key_at(game, 1, "e")


def _pause(game, runes, explore):
    veteran(game)
    run = new_run(game)
    protect(run)
    for rid in runes:
        run.take_rune(rid)
    protect(run)
    if explore:
        for _ in range(4):
            run.debug_skip_room()
            step(game, 14)
        put_player(run, open_tile_center(run, room_of(run, "chest").center_px()))
        run.player.pos += Vector2(0, 20)
        run.player.prev_pos = Vector2(run.player.pos)
    step(game, 20)
    tap(game, "escape")


@scene("pause_full", steps=20)
def pause_full(game):
    """Pása: 5 rúnir (ein Mögnuð) og hálfkannað kort."""
    _pause(game, PAUSE_RUNES, explore=True)


@scene("pause_empty", steps=20)
def pause_empty(game):
    """Pása í byrjun runs: engar rúnir, aðeins byrjunarherbergið á kortinu."""
    _pause(game, (), explore=False)
