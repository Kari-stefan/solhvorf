"""P31: Skuggastökk Jólakattarins helst í Boss-salnum.

Alvöru bardagi á 2. hæð (`boss_hall`): logandi eldstæði utan salarins (upphafs-
herbergið logar frá byrjun) hafa engin áhrif á Skuggastökk. Gerviheimur án salar
(test_bosses.py) heldur gömlu hegðuninni: öll logandi eldstæði.
"""

import pytest
from pygame.math import Vector2

from solhvorf.config import BOSSES, TILE
from solhvorf.entities.entity import Entity
from solhvorf.entities.props import Brazier
from solhvorf.render.assets import AssetFactory
from solhvorf.scenes import _new_game
from solhvorf.scenes.base import (boss_hall, force_pattern, hall_center, protect,
                                  put_player, step)

from test_boss_phases import CY, RIGHT, BOTTOM, make_world
from test_bosses import make_cat

CFG = BOSSES["jolakottur"]


@pytest.fixture(autouse=True)
def _assets():
    Entity.assets = Entity.assets or AssetFactory()


def in_hall(run, pos):
    floor = run.floor
    return floor.boss_room.contains_tile(*floor.tile_at(pos))


def low_hp(boss):
    """hp undir neðri þröskuldi (3. fasi) en yfir 0."""
    return max(1, int(boss.max_hp * 0.2))


def setup(n_outside=0):
    game = _new_game()
    run, boss = boss_hall(game, biome=2, weapon="sax", skip=True)
    put_player(run, hall_center(run))
    protect(run)
    hall = run.hall_braziers()
    hall_ids = set(map(id, hall))
    outside = [b for b in run.braziers if id(b) not in hall_ids]
    c = hall_center(run)
    outside.sort(key=lambda b: -(b.pos - c).length())     # fjærst salnum fyrst
    for b in outside[:n_outside]:
        b.ignite()
    return game, run, boss, hall, outside


def to_phase_3(game, run, boss, limit=2000):
    """hp niður; stígur þar til kötturinn er í 3. fasa og í hléi."""
    boss.hp = low_hp(boss)
    for _ in range(limit):
        if boss.phase == 3 and boss.fsm.state == "idle":
            return
        protect(run)
        boss.hp = max(min(boss.hp, low_hp(boss)), 1)
        step(game, 1)
    raise AssertionError("kötturinn komst ekki í 3. fasa í hléi")


def run_snuff(game, run, boss, limit=600):
    force_pattern(boss, "snuff")
    for _ in range(limit):
        protect(run)
        step(game, 1)
        if boss.fsm.state == "active":
            return
    raise AssertionError("Skuggastökk varð aldrei virkt")


# a ───────────────────────────────────────────────
def test_outside_lit_braziers_do_not_enable_snuff():
    game, run, boss, hall, outside = setup(n_outside=0)
    lit_outside = [b for b in outside if b.lit]
    assert lit_outside, "upphafsherbergið á að loga frá byrjun á 2. hæð"
    assert not any(b.lit for b in hall)
    to_phase_3(game, run, boss)
    boss.snuff_cd_ms = 0.0
    assert boss.lit_braziers() == []
    assert boss.can_use("snuff") is False
    boss.last_pattern = None
    assert "snuff" not in [boss.choose_pattern() for _ in range(500)]


# b ───────────────────────────────────────────────
def test_forced_snuff_lands_in_hall_and_snuffs_hall_brazier():
    game, run, boss, hall, outside = setup(n_outside=1)
    target = hall[0]
    target.ignite()
    lit_outside = [b for b in outside if b.lit]
    assert len(lit_outside) >= 2                     # upphafsherbergið + það fjærsta
    to_phase_3(game, run, boss)
    assert boss.lit_braziers() == [target]
    assert boss.can_use("snuff") is (boss.snuff_cd_ms <= 0)
    run_snuff(game, run, boss)
    assert in_hall(run, boss.pos)
    assert (boss.pos - target.pos).length() <= TILE + 1
    assert not target.lit
    assert all(b.lit for b in lit_outside)


# c ───────────────────────────────────────────────
def test_snuff_picks_hall_brazier_farthest_from_sunna():
    game, run, boss, hall, outside = setup(n_outside=2)
    put_player(run, hall_center(run) + Vector2(3 * TILE, 2 * TILE))   # engin jöfn fjarlægð
    protect(run)
    p = run.player.pos
    by_dist = sorted(hall, key=lambda b: (b.pos - p).length_squared())
    near, far = by_dist[0], by_dist[-1]
    near.ignite()
    far.ignite()
    to_phase_3(game, run, boss)
    p = Vector2(run.player.pos)
    expect = max((near, far), key=lambda b: (b.pos - p).length_squared())
    other = near if expect is far else far
    assert abs((expect.pos - p).length() - (other.pos - p).length()) > TILE
    run_snuff(game, run, boss)
    assert in_hall(run, boss.pos)
    assert (boss.pos - expect.pos).length() <= TILE + 1
    assert not expect.lit and other.lit


# d ───────────────────────────────────────────────
def test_long_phase_3_cat_never_leaves_hall():
    game, run, boss, hall, outside = setup(n_outside=2)
    assert len(hall) == 4
    for b in hall:
        b.ignite()
    to_phase_3(game, run, boss)
    force_pattern(boss, "snuff")
    snuffs = 0
    prev = None
    for _ in range(1800):
        protect(run)
        boss.hp = max(min(boss.hp, low_hp(boss)), 1)
        step(game, 1)
        assert in_hall(run, boss.pos), f"kötturinn utan salar: {boss.pos}"
        st = (boss.fsm.state, boss.pattern)
        if st == ("active", "snuff") and st != prev:
            snuffs += 1
        prev = st
    assert snuffs >= 1
    assert all(b.lit for b in outside[:2])


# e ───────────────────────────────────────────────
def test_fake_world_without_hall_uses_all_lit_braziers():
    world = make_world(player_pos=(100, CY), lamp=False)
    assert getattr(world.floor, "boss_room", None) is None
    near = Brazier((80, CY - 40), world.floor, bus=world.bus, lit=True)
    far = Brazier((RIGHT - 4 * TILE, BOTTOM - 4 * TILE), world.floor, bus=world.bus, lit=True)
    dark = Brazier((200, CY), world.floor, bus=world.bus, lit=False)
    world.braziers.extend([near, far, dark])
    c = make_cat(world, pos=(240, CY))
    assert c.lit_braziers() == [near, far]
