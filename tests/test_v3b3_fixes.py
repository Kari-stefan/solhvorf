"""Samsetning bylgju 3 (v3): villurnar sem heiðarlegi botinn (V17) fann, F og G.

F. Vera sem stendur í dyrum bardagaherbergis þegar hurðirnar læsast lokast ekki inni í
   veggnum (invariant I04): hún fer á næsta lausa gólf-tile, innan herbergisins ef hún
   tilheyrir bardaganum, annars utan þess (`RoomFightMixin._free_enemies_from_gates`).
G. Tunna salarins (í miðjum sal; próf festa það) og stiginn eftir fall Bossins eru ekki á
   sama stað: stiginn víkur minnst 2 tiles (`BossHallMixin._hall_stairs_pos`), svo E velji
   tunnuna þegar Sunna stendur við hana.
"""

import pytest
from pygame.math import Vector2

from solhvorf.combat.collision import circle_hits_wall
from solhvorf.config import TILE
from solhvorf.entities.props import Stairs
from solhvorf.scenes import _new_game
from solhvorf.scenes.base import (add_enemy, begin_fight, boss_hall, hall_center, new_run,
                                  open_tile_center, place, put_player, step)
from solhvorf.states.run_boss import HALL_STAIRS_CLEAR_TILES
from solhvorf.states.rune_choice import RuneChoiceState


def _tile_center(t):
    return Vector2((t[0] + 0.5) * TILE, (t[1] + 0.5) * TILE)


# ── F: vera í dyrum þegar hurðirnar læsast ────────
def _door_repro():
    """Endurgerð V17: Gluggagægir á dyra-tile bardagaherbergis, Sunna gengur inn."""
    game = _new_game()
    run = new_run(game, biome=3, seed=1001)
    room = [x for x in run.floor.rooms if x.type == "combat"][0]
    door = room.doors[0][0]
    enemy = run.spawn_enemy("gluggagaegir", _tile_center(door))
    run._flush_spawn_queue()
    put_player(run, open_tile_center(run, room.center_px(), room))
    for _ in range(60):
        if run.director.active:
            break
        step(game)
    return game, run, room, door, enemy


def test_f_enemy_in_doorway_not_locked_in_wall():
    game, run, room, door, enemy = _door_repro()
    floor = run.floor
    assert run.director.active
    gates = run.room_gates[room.index]
    assert all(g.closed for g in gates)
    closing = {t for g in gates for t in g.tiles}
    assert door in closing
    assert enemy.alive
    tile = floor.tile_at(enemy.pos)
    assert not floor.is_wall(*tile), tile
    # Veran tilheyrir ekki bardaganum: hún fer út úr herberginu, á laust gólf-tile
    assert enemy not in run.director.enemies
    assert not room.contains_tile(*tile)
    assert floor.is_floor_tile(*tile) and tile not in closing
    assert not circle_hits_wall(floor.is_wall, enemy.pos.x, enemy.pos.y, enemy.radius)
    # Næsta lausa tile: mest 2 tiles frá dyrunum
    assert (enemy.pos - _tile_center(door)).length() <= 2 * TILE
    # Veggurinn heldur henni úti næstu skref (I04 brotnar ekki)
    for _ in range(30):
        step(game)
        if enemy.alive:
            assert not floor.is_wall(*floor.tile_at(enemy.pos))


def test_f_same_setup_same_position():
    a = _door_repro()[4].pos
    b = _door_repro()[4].pos
    assert a == b


def test_f_fight_enemy_goes_inside_room():
    game = _new_game()
    run = new_run(game, biome=1)
    room = [x for x in run.floor.rooms if x.type == "combat"][0]
    director = begin_fight(game, run, room)
    assert director.active
    gates = run.room_gates[room.index]
    for g in gates:
        g.open()
    door = room.doors[0][0]
    enemy = add_enemy(run, "draugur", _tile_center(door), director=director)
    assert enemy in director.enemies
    run._close_gates(room, gates)
    floor = run.floor
    tile = floor.tile_at(enemy.pos)
    assert room.contains_tile(*tile)
    assert not floor.is_wall(*tile)
    assert not circle_hits_wall(floor.is_wall, enemy.pos.x, enemy.pos.y, enemy.radius)


def test_f_enemy_clear_of_door_not_moved():
    game = _new_game()
    run = new_run(game, biome=1)
    room = [x for x in run.floor.rooms if x.type == "combat"][0]
    director = begin_fight(game, run, room)
    gates = run.room_gates[room.index]
    for g in gates:
        g.open()
    enemy = add_enemy(run, "draugur", room.center_px(), room=room, director=director)
    before = Vector2(enemy.pos)
    run._close_gates(room, gates)
    assert enemy.pos == before


def test_f_wall_walkers_not_moved():
    """Skuggabaldur fer gegnum veggi (EXEMPT_IDS): hann er látinn vera."""
    game = _new_game()
    run = new_run(game, biome=1)
    room = [x for x in run.floor.rooms if x.type == "combat"][0]
    director = begin_fight(game, run, room)
    gates = run.room_gates[room.index]
    for g in gates:
        g.open()
    door = room.doors[0][0]
    shadow = add_enemy(run, "skuggabaldur", _tile_center(door))
    before = Vector2(shadow.pos)
    run._close_gates(room, gates)
    assert shadow.pos == before
    assert director.active


# ── G: tunna salarins og stiginn ──────────────────
def _boss_falls(game, run, boss, limit=900):
    boss.take_damage(boss.hp)
    n = 0
    while not isinstance(game.stack.top, RuneChoiceState) and n < limit:
        step(game)
        n += 1
    assert isinstance(game.stack.top, RuneChoiceState)
    return [p for p in run.props if isinstance(p, Stairs) and p.alive]


def _stairs_with_barrel():
    game = _new_game()
    run, boss = boss_hall(game)
    barrel = run._spawn_hall_barrel()
    assert barrel.pos == hall_center(run)
    stairs = _boss_falls(game, run, boss)
    return game, run, barrel, stairs


def test_g_stairs_make_room_for_hall_barrel():
    game, run, barrel, stairs = _stairs_with_barrel()
    floor = run.floor
    hall = floor.boss_room
    assert barrel.alive and barrel.pos == hall_center(run)     # tunnan óbreytt í miðjunni
    assert len(stairs) == 1
    s = stairs[0]
    clear = HALL_STAIRS_CLEAR_TILES * TILE
    assert HALL_STAIRS_CLEAR_TILES == 2
    assert (s.pos - barrel.pos).length() >= clear
    assert (s.pos - hall_center(run)).length() >= clear
    tile = floor.tile_at(s.pos)
    assert hall.contains_tile(*tile) and floor.is_floor_tile(*tile)
    assert not floor.is_wall(*tile)
    assert s.pos == _tile_center(tile)
    others = [p for p in run.props if p.alive and p is not s]
    assert all(floor.tile_at(p.pos) != tile for p in others)
    # Sunna við tunnuna: E velur tunnuna; við stigann: stigann
    place(run.player, barrel.pos)
    assert run._nearest_prop() is barrel
    place(run.player, s.pos)
    assert run._nearest_prop() is s


def test_g_stairs_position_is_fixed():
    a = _stairs_with_barrel()[3][0].pos
    b = _stairs_with_barrel()[3][0].pos
    assert a == b


def test_g_stairs_at_center_without_barrel():
    game = _new_game()
    run, boss = boss_hall(game)
    assert not any(b.alive and (b.pos - hall_center(run)).length() < 2 * TILE
                   for b in run.barrels)
    stairs = _boss_falls(game, run, boss)
    assert len(stairs) == 1 and stairs[0].pos == hall_center(run)


# ── Smoke með invariants: ekkert I04 ──────────────
@pytest.mark.slow
def test_smoke_6000_invariants_no_i04():
    from solhvorf.game import Game
    game = Game(headless=True, save_path=None, audio=False)
    assert game.run(smoke_steps=6000, invariants=True) == 0
    inv = game.invariants
    assert inv.raised == []
    assert "I04" not in inv.counts, inv.collected[:5]
