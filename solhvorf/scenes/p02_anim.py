"""Senur P02 (hreyfimyndir vera): ræmur sem sýna göngu, Dash, árás, hreyfistíla
óvina, aðdraganda og árás, og andardrátt og skref Bossa.

Senurnar nota prófunarherbergið (Sunna í miðjum skjá, TEST_CENTER) eða Boss-sal.
Þar sem óvinur á að ganga án þess að ráðast á fær hann sýnistöðu ("demo") í FSM
sinni: hann gengur fram og aftur á eigin hraða. Það breytir aðeins senunni.
"""

import math

from pygame.math import Vector2

from ..entities.enemies import ENEMY_CLASSES
from . import scene
from .base import (TEST_CENTER, add_enemy, aim, boss_hall, hall_center, key_down,
                   new_run, place, press_mouse, protect, put_player, step, tap, veteran)

DEMO_PERIOD_MS = 1400       # sýnistaða: fram og aftur á 1400 ms
DEMO_SPEED = 32             # allar tegundir ganga jafnhratt í sýningunni (Skoffín líka)
ROW_GAP = 28
TOP_GAP = 28                # bil milli óvina í enemies_walk_strip
ROW_DY = 34


def _demo_walk(enemy, speed=None, period=DEMO_PERIOD_MS, rest_ms=0.0):
    """Sýnistaða: veran gengur fram og aftur (lárétt) á hraðanum speed; fyrstu
    rest_ms stendur hún kyrr."""
    v = speed if speed is not None else DEMO_SPEED

    def update(dt):
        t = enemy.fsm.time_ms
        if t < rest_ms:
            return
        d = 1 if math.sin(2 * math.pi * (t - rest_ms) / period) >= 0 else -1
        enemy.move_dir(Vector2(d, 0), dt, v)

    enemy.fsm.add("demo", update=update)
    enemy.fsm.set_state("demo")


def _test_run(game):
    veteran(game)
    run = new_run(game, test_room=True)
    protect(run, oil=100)
    return run


@scene("sunna_anim_strip", steps=6,
       strip=dict(frames=12, every=3, rect=(TEST_CENTER[0] - 12, TEST_CENTER[1] - 16, 72, 28)))
def sunna_anim_strip(game):
    """Sunna gengur til hægri: 12 rammar með 3 skrefa bili, ×4."""
    _test_run(game)
    key_down(game, "d")


@scene("sunna_dash_strip", steps=1,
       strip=dict(frames=12, every=1, rect=(TEST_CENTER[0] + 4, TEST_CENTER[1] - 16, 100, 28)))
def sunna_dash_strip(game):
    """Dash til hægri frá byrjun til enda (og fyrstu skrefin á eftir)."""
    run = _test_run(game)
    key_down(game, "d")
    step(game, 10)
    run.player.dash_cooldown_ms = 0.0
    tap(game, "space", after=1)


@scene("sunna_attack_strip", steps=1,
       strip=dict(frames=10, every=1, rect=(TEST_CENTER[0] - 24, TEST_CENTER[1] - 20, 56, 36)))
def sunna_attack_strip(game):
    """Árás til hægri: framstökk og bakslag (ekkert inntak til hreyfingar)."""
    run = _test_run(game)
    step(game, 30)
    aim(game, run, run.player.pos + Vector2(60, 0))
    press_mouse(game, 1, game.input.mouse_pos)


@scene("enemies_walk_strip", steps=24,
       strip=dict(frames=8, every=5, rect=(TEST_CENTER[0] - 110, TEST_CENTER[1] - 60, 220, 110),
                  scale=3))
def enemies_walk_strip(game):
    """Ein vera af hverri tegund á göngu/svifi (sýnistaða), í tveimur röðum."""
    run = _test_run(game)
    p = run.player.pos
    ids = sorted(ENEMY_CLASSES)
    half = len(ids) // 2               # efri röðin styttri: stólparnir eru þar
    for i, eid in enumerate(ids):
        row, col = (0, i) if i < half else (1, i - half)
        n = half if row == 0 else len(ids) - half
        gap = TOP_GAP if row == 0 else ROW_GAP
        x = (col - (n - 1) / 2.0) * gap
        y = -ROW_DY if row == 0 else ROW_DY
        e = add_enemy(run, eid, p + Vector2(x, y))
        place(e, p + Vector2(x, y))
        _demo_walk(e)


@scene("enemy_windup_strip", steps=1,
       strip=dict(frames=12, every=3, rect=(TEST_CENTER[0] - 56, TEST_CENTER[1] - 22, 100, 40)))
def enemy_windup_strip(game):
    """Draugur (hægra megin) og Útilegumaður (vinstra megin) í aðdraganda og árás."""
    run = _test_run(game)
    p = run.player.pos
    dr = add_enemy(run, "draugur", p + Vector2(52, 0))
    ut = add_enemy(run, "utilegumadur", p + Vector2(-44, 0))
    place(dr, p + Vector2(52, 0))
    place(ut, p + Vector2(-44, 0))
    step(game, 16)
    place(dr, p + Vector2(16, 0))
    dr.fsm.set_state("windup")
    ut.fsm.set_state("windup")


@scene("boss_idle_strip", steps=1,
       strip=dict(frames=8, every=10, rect=(TEST_CENTER[0] - 48, TEST_CENTER[1] - 92, 96, 72)))
def boss_idle_strip(game):
    """Nátttröllið andar (fyrri hluti) og stígur svo þung skref (seinni hluti)."""
    run, boss = boss_hall(game)
    c = hall_center(run)
    put_player(run, c)
    place(boss, c + Vector2(-10, -48))
    _demo_walk(boss, speed=boss.cfg["speed"], period=4000, rest_ms=660)
    protect(run)
