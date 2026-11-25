"""Fov (kafli 13 og 27)."""

import random

import pytest

from solhvorf.config import WORLD
from solhvorf.world.floor import FLOOR_TILES, Floor, T_FLOOR, T_WALL
from solhvorf.world.fov import Fov
from solhvorf.world.generator import FloorGenerator

R = WORLD["fov_tiles"]


def open_floor(w=30, h=30):
    f = Floor(w, h)
    f.fill_rect(1, 1, w - 2, h - 2, T_FLOOR)
    return f


def test_origin_and_straight_line_visible():
    f = open_floor()
    vis = Fov.compute(f, 15, 15, R)
    assert (15, 15) in vis
    for d in range(1, R + 1):
        assert (15 + d, 15) in vis
        assert (15, 15 - d) in vis
    assert (15 + 5, 15 + 5) in vis


def test_wall_blocks_sight():
    f = open_floor()
    f.fill_rect(10, 5, 1, 20, T_WALL)            # lóðréttur veggur x = 10
    vis = Fov.compute(f, 15, 15, R)
    assert (10, 15) in vis                       # veggurinn sjálfur sést
    for x in range(4, 10):
        assert (x, 15) not in vis                # tile á bak við vegg
    assert (8, 14) not in vis


def test_nothing_outside_radius():
    f = open_floor(40, 40)
    vis = Fov.compute(f, 20, 20, R)
    assert vis
    for x, y in vis:
        assert (x - 20) ** 2 + (y - 20) ** 2 <= R * R
    assert (20 + R + 1, 20) not in vis


def test_blocked_stops_sight():
    f = open_floor()
    assert (5, 15) in Fov.compute(f, 15, 15, R)
    for y in range(1, 29):
        f.blocked.add((10, y))
    vis = Fov.compute(f, 15, 15, R)
    assert (5, 15) not in vis
    assert (10, 15) in vis


def test_walls_bounding_room_visible():
    f = Floor(20, 14)
    f.fill_rect(2, 2, 12, 8, T_FLOOR)
    vis = Fov.compute(f, 7, 5, R)
    assert (1, 5) in vis and (14, 5) in vis and (7, 1) in vis and (7, 10) in vis
    assert all(f.tiles[y][x] in FLOOR_TILES or f.tiles[y][x] == T_WALL for x, y in vis)


@pytest.fixture(scope="module")
def gen_floor():
    return FloorGenerator().generate(7, 1)


def test_symmetry_on_generated_floor(gen_floor):
    f = gen_floor
    tiles = [(x, y) for y in range(f.h) for x in range(f.w) if f.tiles[y][x] in FLOOR_TILES]
    rng = random.Random(3)
    sample = rng.sample(tiles, 250)
    cache = {}

    def fov(t):
        if t not in cache:
            cache[t] = Fov.compute(f, t[0], t[1], R)
        return cache[t]

    checked = 0
    for a in sample:
        for b in fov(a):
            if f.tiles[b[1]][b[0]] in FLOOR_TILES:
                assert a in fov(b), (a, b)
                checked += 1
    assert checked > 1000
    # og öfugt: ef B sér ekki A þá sér A ekki B (fyrir handahófspör)
    for _ in range(500):
        a, b = rng.choice(sample), rng.choice(sample)
        assert (b in fov(a)) == (a in fov(b))
