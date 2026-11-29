"""Senur V28 · Þrjú ný vopn (PLAN-V3.md, V28).

weapon_rimmugygur_strip  Rimmugýgur hlaðinn (haldið ≥ 500 ms) og sleppt: Hringhögg á tvo
                         Drauga, hringurinn þenst út.
weapon_bogi_strip        Bogi dreginn til fulls: mið-línan lengist og verður gyllt.
weapon_fotbitur_strip    Fótbítur ber af sér: skjöldurinn framan við Sunnu meðan Draugur
                         ræðst á.
chest_seven              Vopnakistan með öll sjö vopnin, skrunað niður (fókus á Fótbít).
"""

import pygame
from pygame.math import Vector2

from ..config import FIXED_DT, WEAPONS
from . import scene
from .base import (TEST_CENTER, _hub, _walk_to, add_enemy, aim, new_run, protect, step, tap,
                   veteran)

STRIP_RECT = (TEST_CENTER[0] - 48, TEST_CENTER[1] - 32, 96, 64)


def _press(game, button):
    game.input.process_event(pygame.event.Event(pygame.MOUSEBUTTONDOWN,
                                                pos=game.input.mouse_pos, button=button))


def _release(game, button):
    game.input.process_event(pygame.event.Event(pygame.MOUSEBUTTONUP,
                                                pos=game.input.mouse_pos, button=button))


def _run(game, weapon):
    veteran(game)
    run = new_run(game, weapon=weapon, test_room=True)
    protect(run, oil=90)
    step(game, 4)
    return run


@scene("weapon_rimmugygur_strip", steps=1,
       strip=dict(frames=8, every=2, rect=STRIP_RECT))
def weapon_rimmugygur_strip(game):
    """Rimmugýgur: haldið í charge_ms + 2 skref, sleppt; Hringhögg á tvo Drauga."""
    run = _run(game, "rimmugygur")
    p = run.player
    for dx, dy in ((26, -8), (-24, 10)):
        add_enemy(run, "draugur", p.pos + Vector2(dx, dy))
    aim(game, run, p.pos + Vector2(60, 0))
    _press(game, 1)
    hold = int(WEAPONS["rimmugygur"]["lmb"]["charge_ms"] / (FIXED_DT * 1000.0)) + 2
    step(game, hold)
    _release(game, 1)


@scene("weapon_bogi_strip", steps=1,
       strip=dict(frames=8, every=6, rect=STRIP_RECT))
def weapon_bogi_strip(game):
    """Bogi: LMB haldið frá fyrsta ramma ræmunnar (dráttur 0 → 700 ms og lengra)."""
    run = _run(game, "bogi")
    aim(game, run, run.player.pos + Vector2(80, -20))
    _press(game, 1)


@scene("weapon_fotbitur_strip", steps=1,
       strip=dict(frames=8, every=3, rect=STRIP_RECT))
def weapon_fotbitur_strip(game):
    """Fótbítur: Bera af sér (RMB) með Draug við hlið; skjöldurinn sést í glugganum."""
    run = _run(game, "fotbitur")
    p = run.player
    add_enemy(run, "draugur", p.pos + Vector2(20, 0))
    aim(game, run, p.pos + Vector2(60, 0))
    _press(game, 3)
    _release(game, 3)


@scene("chest_seven", steps=4)
def chest_seven(game):
    """Vopnakistan: öll sjö vopn opin, Atgeir valinn, fókus á síðasta vopni (skrunað)."""
    hub = _hub(game, silver=500)
    meta = game.save_data["meta"]
    meta["weapons_unlocked"] = ["atgeir", "sax", "slongva", "stafur", "rimmugygur", "bogi"]
    meta["selected_weapon"] = "atgeir"
    meta["bosses_defeated"].update(natttroll=2, jolakottur=1, gryla=0)
    _walk_to(game, hub, hub.chest, (-16, 8))
    tap(game, "e")
    for _ in range(len(WEAPONS) - 1):
        tap(game, "s")
