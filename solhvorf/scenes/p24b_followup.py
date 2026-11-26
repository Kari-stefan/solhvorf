"""Senur P24b (eftirfylgni áhrifa og ljóss, áfangi 2).

hurt_edge_strip  Sunna slegin frá vinstri: stefnuroðinn nær hámarki eftir rauða leiftrið
                 og er bjartastur vinstra megin (8 rammar, 4 skref á milli; vinstri helmingur
                 skjásins).
boss_kill_strip  Banahögg á Nátttröllið: hvítt leiftur og hringur strax (6 rammar, 3 skref
                 á milli, allur skjárinn í hálfri stærð).
lamp_walk_strip  Sunna gengur til hægri í fullu lýsi: loginn og bjarminn fylgja hendinni
                 (8 rammar, 2 skref á milli, stækkað × 4).
"""

from pygame.math import Vector2

from . import scene
from .base import (hurt, key_down, new_run, open_tile_center, protect, put_player, step,
                   veteran)
from .p10_hud import _hurt, _start, LEFT_OFFSET
from .p06_vfx import _frame_on
from .p14_bossframe import _fight

HALF_LEFT = (0, 0, 320, 180)
FULL = (0, 0, 640, 360)
TEST_CENTER = (320, 180)


@scene("hurt_edge_strip", steps=1, strip=dict(frames=8, every=4, rect=HALF_LEFT, scale=1))
def hurt_edge_strip(game):
    """Draugur slær Sunnu frá vinstri (sama uppsetning og hurt_fx)."""
    from .base import add_enemy, place, room_of
    run = _start(game)
    room = room_of(run, "start")
    enemy = add_enemy(run, "draugur", run.player.pos + LEFT_OFFSET, room=room)
    place(enemy, run.player.pos + LEFT_OFFSET)
    enemy.stun(1e9)
    step(game, 1)
    _hurt(run, 1, source=enemy)


@scene("boss_kill_strip", steps=1, strip=dict(frames=6, every=3, rect=FULL, scale=1))
def boss_kill_strip(game):
    """Nátttröllið fær banahögg: leiftur og hringur í heiminum strax."""
    run, boss = _fight(game)
    boss.hp = 1
    hurt(boss, run, 5)


@scene("lamp_walk_strip", steps=2,
       strip=dict(frames=8, every=2, rect=(TEST_CENTER[0] - 36, TEST_CENTER[1] - 22, 72, 40),
                  scale=4))
def lamp_walk_strip(game):
    """Sunna gengur til hægri í upphafsherberginu (myndavélin fylgir henni)."""
    veteran(game)
    run = new_run(game)
    protect(run, oil=100)
    start = open_tile_center(run, Vector2(run.floor.start_room.center_px()) + Vector2(-40, 0),
                             run.floor.start_room)
    put_player(run, start)
    step(game, 4)
    key_down(game, "d")
    step(game, 8)
    _frame_on("lamp_walk_strip", run, run.player.pos + Vector2(12, -4), 72, 40)
