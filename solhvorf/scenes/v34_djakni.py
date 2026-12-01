"""Senur V34 (Djákninn á Myrká): salurinn í bardaga, fallinn af baki, innkoman og mynstrin.

Djákninn er þvingaður á 1. hæð með `forced_boss={1: "djakni"}` (RunState.enter), annars
sama uppsetning og senur hinna Bossanna (scenes/base.py: veteran, F10-leiðin inn í
salinn, föst seed).
"""

import itertools

from pygame.math import Vector2

from ..config import TILE
from . import scene
from .base import (SEED, force_pattern, hall_center, key_down, open_tile_center, protect,
                   put_player, step, veteran)

BOSS_ID = "djakni"
STRIP_CYCLE = ("krumla", "grafir", "mani", "reid")


def djakni_hall(game, skip=True, weapon="atgeir"):
    """Run á 1. hæð með Djáknann þvingaðan, Sunna inn í salinn (F10-leiðin) og bardaginn
    hafinn; skip=True sleppir innkomunni. Skilar (run, boss)."""
    from ..states.run import RunState
    veteran(game)
    run = RunState(game)
    game.stack.switch(run, seed=SEED, biome_index=1, weapon=weapon,
                      forced_boss={1: BOSS_ID})
    game.fx.clear()
    protect(run)
    run._debug_boss()
    step(game, 2)
    boss = run.boss
    if skip:
        boss.skip_intro()
        step(game, 1)
    protect(run)
    return run, boss


def light_bell(run):
    from ..entities.bosses.djakni import find_bell
    bell = find_bell(run)
    if bell is not None and not bell.brazier.lit:
        bell.brazier.ignite()
    return bell


def to_phase(game, run, boss, phase):
    """HP á þröskuld fasans og stigið þar til fasaskiptin eru búin."""
    t2, t3 = boss.thresholds()
    boss.hp = t2 if phase == 2 else t3
    for _ in range(400):
        protect(run)
        step(game)
        if boss.phase >= phase and boss.fsm.state not in ("transition", "intro"):
            break


@scene("boss_djakni", steps=1)
def boss_djakni(game):
    """Djákninn: opnar grafir hægja á Sunnu og línuviðvörun Reiðar þvert yfir salinn."""
    run, boss = djakni_hall(game)
    light_bell(run)
    c = hall_center(run)
    put_player(run, open_tile_center(run, c + Vector2(-3 * TILE, 0)))
    run.camera.lock(run.hall_rect_px())
    force_pattern(boss, "grafir")
    for _ in range(70):                 # grafirnar opnast (900 + 150 ms)
        protect(run)
        step(game)
    boss.pos = Vector2(c + Vector2(5 * TILE, -2 * TILE))
    boss.prev_pos = Vector2(boss.pos)
    force_pattern(boss, "reid")
    for _ in range(24):                 # miðri viðvörun Reiðar
        protect(run)
        step(game)


@scene("boss_djakni_bell", steps=1)
def boss_djakni_bell(game):
    """Sunna hringir klukkunni (E haldið): Djákninn fallinn af baki, klukkan sveiflast."""
    run, boss = djakni_hall(game)
    bell = light_bell(run)
    put_player(run, bell.pos + Vector2(-14, 8))
    run.camera.lock(run.hall_rect_px())
    boss.pos = Vector2(bell.pos + Vector2(-5 * TILE, 3 * TILE))
    boss.prev_pos = Vector2(boss.pos)
    boss.fsm.set_state("idle")
    key_down(game, "e")
    for _ in range(60):
        protect(run)
        step(game)
        if boss.dazed:
            break
    for _ in range(12):
        protect(run)
        step(game)


@scene("boss_djakni_intro", steps=4)
def boss_djakni_intro(game):
    """Innkoma Djáknans: hann hefur riðið inn og kallar; nafnspjaldið sýnilegt."""
    run, boss = djakni_hall(game, skip=False)
    for _ in range(400):
        protect(run)
        step(game)
        if run.boss_card_visible():
            break
    step(game, 20)


@scene("djakni_patterns", steps=10,
       strip=dict(frames=8, every=60, rect=(144, 52, 352, 256), scale=1))
def djakni_patterns(game):
    """Mynstrin fjögur í röð í 2. fasa: Krumla, Opnar grafir, Máninn hverfur, Reið."""
    run, boss = djakni_hall(game)
    light_bell(run)
    to_phase(game, run, boss, 2)
    c = hall_center(run)
    put_player(run, open_tile_center(run, c + Vector2(-2 * TILE, TILE)))
    run.camera.lock(run.hall_rect_px())
    cycle = itertools.cycle(STRIP_CYCLE)
    next(cycle)
    boss.choose_pattern = lambda: next(cycle)        # aðeins senan: föst röð mynstra
    boss.pos = Vector2(c + Vector2(2 * TILE, 0))
    boss.prev_pos = Vector2(boss.pos)
    force_pattern(boss, STRIP_CYCLE[0])
    protect(run)
