"""Senur V46 (game feel II og minna svart).

v46_numbers_strip    damage-tölur í pixel-letri: högg sem spretta og leggjast saman á sama
                     draug, og grá tala með tungli á draug utan ljóss (prufuherbergið).
v46_last_kill_strip  síðasta dráp herbergis (fight_b1): slow motion og rykgusa við dyr.
v46_void_b1 … b3     bergmassinn í óséðu á 1.–3. hæð (upphafsherbergið).
v46_hub_surround     baðstofan með torfvegg og timburþili út að jöðrum skjás.
"""

from pygame.math import Vector2

from ..config import TILE
from . import scene
from .base import FIGHT_ROOM_B1, new_run, protect, room_of, setup_fight_b1, step, veteran
from .p05_hub import _open
from .p06_vfx import CX, CY, _frame_on, _test_run

NUM_RECT = (CX - 70, CY - 46, 140, 70)


@scene("v46_numbers_strip", steps=1, strip=dict(frames=8, every=4, rect=NUM_RECT, scale=3))
def v46_numbers_strip(game):
    """Tvö högg á sama draug með 100 ms millibili (leggjast saman: 12 + 7 = 19, crit) og
    högg á draug utan ljóss (grá 6 með tungli)."""
    run = _test_run(game)
    p = Vector2(run.player.pos)
    from .base import add_enemy
    a = add_enemy(run, "draugur", p + Vector2(34, -6))
    b = add_enemy(run, "draugur", p + Vector2(-34, -6))
    for e in (a, b):
        e.hp = 999
    step(game, 2)
    b.lit = False
    dn = run.damage_numbers
    dn.spawn(12, Vector2(a.pos), key=a, direction=Vector2(1, 0))
    step(game, 6)
    dn.spawn(7, Vector2(a.pos), crit=True, key=a, direction=Vector2(1, 0))
    dn.spawn(6, Vector2(b.pos), key=b, dark=True, direction=Vector2(-1, 0))


@scene("v46_last_kill_strip", steps=1, strip=dict(frames=8, every=3, rect=(0, 0, 160, 100),
                                                  scale=3))
def v46_last_kill_strip(game):
    """fight_b1: allir óvinir felldir í einu → room_cleared, slow motion 150 ms og rykgusa
    við dyrnar sem eru næst Sunnu."""
    run, _ = setup_fight_b1(game)
    room = room_of(run, "combat", index=FIGHT_ROOM_B1)
    director = run.director
    for e in list(director.enemies):
        if e.alive and not e.dead:
            e.take_damage(10000)
    p = run.player.pos
    doors = [((sum(t[0] for t in g) / len(g) + 0.5) * TILE,
              (sum(t[1] for t in g) / len(g) + 0.5) * TILE) for g in room.doors if g]
    door = min(doors, key=lambda d: (Vector2(d) - p).length_squared())
    _frame_on("v46_last_kill_strip", run, door, 160, 100)


def _void(game, biome):
    veteran(game)
    run = new_run(game, biome=biome)
    protect(run)
    step(game, 30)


@scene("v46_void_b1", steps=2)
def v46_void_b1(game):
    """Bergmassinn í óséðu á 1. hæð (Hraunhellar)."""
    _void(game, 1)


@scene("v46_void_b2", steps=2)
def v46_void_b2(game):
    """Bergmassinn í óséðu á 2. hæð (Íshellar)."""
    _void(game, 2)


@scene("v46_void_b3", steps=2)
def v46_void_b3(game):
    """Bergmassinn í óséðu á 3. hæð (Grýluhellir)."""
    _void(game, 3)


@scene("v46_hub_surround", steps=30)
def v46_hub_surround(game):
    """Baðstofan: umgjörðin (torfveggur og timburþil) út að jöðrum skjás."""
    _open(game)
