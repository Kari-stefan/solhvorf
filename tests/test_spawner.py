"""WaveDirector (kafli 5, mynd 3; kafli 11, „Hvernig herbergi eru fyllt“; kafli 27).

Hrein rökfræði: gervi-`world` með floor, player og spawn_enemy. Fast seed og
mörg seeds í lykkju.
"""

import random
from collections import Counter
from types import SimpleNamespace

from pygame.math import Vector2

from solhvorf.config import ENEMIES, FIXED_DT, TILE, WAVES
from solhvorf.world.floor import T_FLOOR, T_WALL, Floor
from solhvorf.world.room import Room
from solhvorf.world.spawner import (WaveDirector, available, expand, plan_purchases,
                                    plan_waves, split_budget)

POOLS = WAVES["pools"]
CAPS = WAVES["caps"]
ROOM = (3, 3, 20, 12)                # (x, y, w, h) innra gólfs í tiles
PILLAR = (10, 7)                     # 2 × 2 súla
BLOCKED = (15, 12)                   # tile í floor.blocked
TELEGRAPH_STEPS = round(WAVES["telegraph_ms"] / (FIXED_DT * 1000))   # 48


def threat(ids):
    return sum(ENEMIES[i]["threat"] for i in ids)


# ── Gervi-heimur ──────────────────────────────────
class FakeEnemy:
    def __init__(self, enemy_id, pos, elite):
        self.enemy_id = enemy_id
        self.pos = Vector2(pos)
        self.elite = elite
        self.alive = True
        self.dead = False

    def kill(self):
        self.dead = True


class FakeWorld:
    def __init__(self, player_tile=(5, 5), biome=1):
        floor = Floor(ROOM[0] + ROOM[2] + 3, ROOM[1] + ROOM[3] + 3)
        floor.fill_rect(*ROOM, T_FLOOR)
        floor.fill_rect(PILLAR[0], PILLAR[1], 2, 2, T_WALL)
        floor.blocked.add(BLOCKED)
        floor.biome = biome
        room = Room(0, *ROOM, cell=(0, 0, floor.w, floor.h))
        floor.rooms = [room]
        self.floor = floor
        self.room = room
        tx, ty = player_tile
        self.player = SimpleNamespace(pos=Vector2((tx + 0.5) * TILE, (ty + 0.5) * TILE))
        self.spawned = []           # (enemy, skref)
        self.step = 0

    def spawn_enemy(self, enemy_id, pos, elite=False):
        e = FakeEnemy(enemy_id, pos, elite)
        self.spawned.append((e, self.step))
        return e


def run(director, world, steps, kill_each=False):
    for _ in range(steps):
        world.step += 1
        director.update(FIXED_DT)
        if kill_each:
            for e in director.enemies:
                e.kill()


def alive(director):
    return [e for e in director.enemies if e.alive and not e.dead]


# ── plan_purchases ────────────────────────────────
def test_plan_purchases_budget_caps_pool_and_nothing_left():
    for biome, pool in POOLS.items():
        for budget in range(4, 18):
            for seed in range(200):
                counts = {}
                ids = plan_purchases(budget, pool, CAPS, random.Random(seed), counts)
                assert threat(ids) <= budget
                assert set(ids) <= set(pool)
                creatures = Counter(expand(ids))
                assert creatures == Counter(counts)
                for enemy_id, n in creatures.items():
                    if enemy_id in CAPS:
                        assert n <= CAPS[enemy_id], (biome, budget, seed, enemy_id)
                # Ekkert til viðbótar kemst fyrir (afgangur < ódýrasta tegund í boði).
                assert available(budget - threat(ids), pool, CAPS, counts) == []


def test_stufur_cap_counts_creatures():
    for seed in range(50):
        ids = plan_purchases(100, {"stufur": 1}, CAPS, random.Random(seed))
        assert ids == ["stufur", "stufur"]
        assert len(expand(ids)) == CAPS["stufur"] == 6


def test_draugur_most_common_in_biome_1():
    total = Counter()
    for seed in range(300):
        for budget in WAVES["budgets"][1]:
            total.update(expand(plan_purchases(budget, POOLS[1], CAPS, random.Random(seed))))
    assert total.most_common(1)[0][0] == "draugur"


def test_same_seed_same_purchases():
    a = plan_purchases(12, POOLS[2], CAPS, random.Random(7))
    b = plan_purchases(12, POOLS[2], CAPS, random.Random(7))
    assert a == b


# ── Waves ─────────────────────────────────────────
def test_budget_9_one_wave_10_two_waves_6_and_4():
    assert split_budget(9) == [9]
    assert split_budget(10) == [6, 4]
    for seed in range(100):
        assert len(plan_waves(9, POOLS[1], CAPS, random.Random(seed))) == 1
        waves = plan_waves(10, POOLS[1], CAPS, random.Random(seed))
        assert len(waves) == 2
        assert threat(waves[0]) <= 6 and threat(waves[1]) <= 4


def test_waves_share_caps_across_room():
    for seed in range(200):
        waves = plan_waves(17, POOLS[3], CAPS, random.Random(seed))
        creatures = Counter(e for w in waves for e in w)
        for enemy_id, n in creatures.items():
            if enemy_id in CAPS:
                assert n <= CAPS[enemy_id]


def test_stufur_gives_three_creatures_per_purchase():
    assert plan_purchases(2, {"stufur": 1}, CAPS, random.Random(1)) == ["stufur"]
    assert plan_waves(2, {"stufur": 1}, CAPS, random.Random(1)) == [["stufur"] * 3]
    world = FakeWorld()
    d = WaveDirector(world)
    d.start(world.room, 2, random.Random(1), pool={"stufur": 1})
    assert [p[0] for p in d.pending] == ["stufur"] * 3


# ── WaveDirector ──────────────────────────────────
def test_spawn_never_closer_than_96_px_and_on_room_floor():
    for seed in range(60):
        rng = random.Random(seed)
        tile = (rng.randrange(ROOM[0], ROOM[0] + ROOM[2]),
                rng.randrange(ROOM[1], ROOM[1] + ROOM[3]))
        world = FakeWorld(player_tile=tile)
        d = WaveDirector(world)
        d.start(world.room, 17, random.Random(seed), elite_id="draugur",
                pool={"draugur": 1, "tilberi": 1})
        seen = []                   # færslur sem hafa verið mældar (haldið lifandi)
        for _ in range(3000):
            for entry in d.pending:
                if any(entry is s for s in seen):
                    continue
                seen.append(entry)
                pos = entry[1]
                assert (pos - world.player.pos).length() >= WAVES["min_spawn_dist"]
                tx, ty = int(pos.x // TILE), int(pos.y // TILE)
                assert world.room.contains_tile(tx, ty)
                assert world.floor.tiles[ty][tx] == T_FLOOR
                assert not world.floor.is_wall(tx, ty)
                assert (tx, ty) != BLOCKED
            run(d, world, 1, kill_each=True)
            if d.cleared:
                break
        assert d.cleared
        assert len(seen) == len(d.enemies)


def test_farthest_tile_if_room_too_small():
    world = FakeWorld()
    d = WaveDirector(world)
    d.start(world.room, 1, random.Random(1), pool={"draugur": 1})
    # Herbergi með einu tile nálægt Sunnu: það er valið (fjærst).
    d._tiles = [(5, 6), (6, 5)]
    pos = d.choose_spawn()
    assert (int(pos.x // TILE), int(pos.y // TILE)) in d._tiles


def test_each_spawn_waits_exactly_800_ms():
    world = FakeWorld()
    d = WaveDirector(world)
    d.start(world.room, 6, random.Random(3), pool=POOLS[1])
    n = len(d.pending)
    assert n > 0 and world.spawned == []
    run(d, world, TELEGRAPH_STEPS - 1)
    assert world.spawned == []                   # 783 ms: ekki enn
    run(d, world, 1)
    assert len(world.spawned) == n               # 800 ms
    assert all(step == TELEGRAPH_STEPS for _, step in world.spawned)
    assert d.pending == []


def test_never_more_than_14_alive():
    world = FakeWorld()
    d = WaveDirector(world)
    d.start(world.room, 40, random.Random(5), pool={"draugur": 1}, caps={})
    assert sum(len(w) for w in d.waves) + len(d.pending) == 40
    peak = 0
    for i in range(6000):
        run(d, world, 1)
        n = len(alive(d))
        peak = max(peak, n)
        assert n <= WAVES["max_alive"]
        if i % 20 == 0 and alive(d):
            alive(d)[0].kill()
        if d.cleared:
            break
    assert peak == WAVES["max_alive"]
    assert d.cleared and len(d.enemies) == 40


def test_next_wave_when_two_or_fewer_alive():
    world = FakeWorld()
    d = WaveDirector(world)
    d.start(world.room, 10, random.Random(2), pool={"draugur": 1})
    assert len(d.pending) == 6 and len(d.waves) == 1 and len(d.waves[0]) == 4
    run(d, world, TELEGRAPH_STEPS)
    assert len(alive(d)) == 6
    for e in alive(d)[:3]:
        e.kill()
    run(d, world, 30)
    assert d.pending == [] and len(d.waves) == 1       # 3 lifa: bíður
    alive(d)[0].kill()
    run(d, world, 1)
    assert len(d.pending) == 4 and d.waves == []       # 2 lifa: næsta wave


def test_next_wave_after_12_s_otherwise():
    world = FakeWorld()
    d = WaveDirector(world)
    d.start(world.room, 10, random.Random(2), pool={"draugur": 1})
    run(d, world, TELEGRAPH_STEPS)
    assert len(alive(d)) == 6 and d.pending == []
    steps_11_9 = round(11.9 / FIXED_DT)
    run(d, world, steps_11_9)
    assert d.pending == []
    run(d, world, round(0.2 / FIXED_DT))
    assert len(d.pending) == 4


def test_cleared_only_when_all_dead():
    world = FakeWorld()
    d = WaveDirector(world)
    d.start(world.room, 6, random.Random(4), pool=POOLS[1])
    assert d.active and not d.cleared
    run(d, world, TELEGRAPH_STEPS)
    enemies = alive(d)
    assert enemies
    for e in enemies[:-1]:
        e.kill()
    run(d, world, 5)
    assert not d.cleared and d.active
    enemies[-1].alive = False            # t.d. Tilberi sem hvarf með lýsið
    run(d, world, 1)
    assert d.cleared and not d.active


def test_elite_in_first_wave_outside_budget():
    for seed in range(50):
        world = FakeWorld()
        d = WaveDirector(world)
        d.start(world.room, 4, random.Random(seed), elite_id="draugur", pool=POOLS[1])
        elites = [p for p in d.pending if p[3]]
        assert len(elites) == 1 and elites[0][0] == "draugur"
        others = [p[0] for p in d.pending if not p[3]]
        assert threat(others) <= 4
        # Budget 4 er fullnýtt án Elite (ódýrasta tegund kostar 1).
        assert threat(others) == 4
        run(d, world, TELEGRAPH_STEPS)
        assert sum(1 for e, _ in world.spawned if e.elite) == 1
