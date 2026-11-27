"""Kortagerð (kafli 13 og 27): 1000 seeds í biome 1, auk hinna biome."""

import random
from collections import deque

import pytest

from solhvorf.config import TILE, WORLD
from solhvorf.core.rng import mix_seed
from solhvorf.world.biome import Biome
from solhvorf.world.floor import (
    FLOOR_TILES, Floor, T_BONES, T_CRACK, T_DOOR, T_FLOOR, T_ICE, T_WALL,
)
from solhvorf.world.generator import BOSS_BRAZIER_INSET, FloorGenerator
from solhvorf.world.run_context import RunContext

from expected_counts import EXPECTED

SEEDS = range(1000)
SPECIAL = ("start", "elite", "chest", "rune", "merchant", "boss")


@pytest.fixture(scope="module")
def floors():
    gen = FloorGenerator()
    return [gen.generate(s, 1) for s in SEEDS]


@pytest.fixture(scope="module")
def other_biomes():
    gen = FloorGenerator()
    out = {}
    for biome in (1, 2, 3):
        seeds = list(range(5000, 5050)) + [WORLD["fallback_seed"]]
        out[biome] = [gen.generate(s, biome) for s in seeds]
    return out


def floor_tiles(f):
    return {(x, y) for y in range(f.h) for x in range(f.w) if f.tiles[y][x] in FLOOR_TILES}


def graph_dist(f, src):
    dist = {src.index: 0}
    q = deque([src.index])
    while q:
        i = q.popleft()
        for j in f.rooms[i].connections:
            if j not in dist:
                dist[j] = dist[i] + 1
                q.append(j)
    return dist


def snapshot(f):
    return (
        [row[:] for row in f.tiles],
        [(r.index, r.x, r.y, r.w, r.h, r.cell, r.type, sorted(r.connections),
          r.doors, r.braziers, r.pillars) for r in f.rooms],
        list(f.barrels), sorted(f.connections), f.seed, f.attempts,
    )


# ── Stærð og tegundir ────────────────────────────
def test_size_and_room_types(floors):
    for f in floors:
        assert (f.w, f.h) == (WORLD["floor_w"], WORLD["floor_h"]) == (80, 48)
        assert len(f.tiles) == 48 and all(len(row) == 80 for row in f.tiles)
        assert len(f.rooms) == WORLD["rooms"] == EXPECTED["rooms"]
        types = [r.type for r in f.rooms]
        assert types.count("combat") == EXPECTED["combat_rooms"]
        for t in SPECIAL:
            assert types.count(t) == 1, (f.seed, t)
        assert f.start_room.type == "start" and f.boss_room.type == "boss"
        assert [r.index for r in f.rooms] == list(range(EXPECTED["rooms"]))
        assert all(r.state == "unseen" for r in f.rooms)


def test_all_floor_connected(floors):
    for f in floors:
        tiles = floor_tiles(f)
        start = f.start_room.center_tile()
        assert start in tiles
        seen = {start}
        stack = [start]
        while stack:
            x, y = stack.pop()
            for n in ((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)):
                if n in tiles and n not in seen:
                    seen.add(n)
                    stack.append(n)
        assert seen == tiles, f.seed


def test_doors(floors):
    for f in floors:
        for r in f.rooms:
            # gangar mega deila dyrum (ákvörðun aðallotu, M2-1)
            assert 1 <= len(r.doors) <= len(r.connections)
            for door in r.doors:
                assert len(door) == WORLD["door_w"] == 2
                (ax, ay), (bx, by) = door
                assert abs(ax - bx) + abs(ay - by) == 1
                for tx, ty in door:
                    assert f.tiles[ty][tx] == T_DOOR
                    # dyrnar liggja í veggjahringnum beint utan við innra gólfið
                    assert not r.contains_tile(tx, ty)
                    assert r.x - 1 <= tx <= r.x + r.w and r.y - 1 <= ty <= r.y + r.h
        boss = f.boss_room
        assert len(boss.doors) == 1 and len(boss.connections) == 1
        assert sum(1 for c in f.connections if boss.index in c) == 1


def test_connections_consistent(floors):
    for f in floors:
        pairs = set()
        for r in f.rooms:
            for j in r.connections:
                assert r.index in f.rooms[j].connections
                pairs.add(tuple(sorted((r.index, j))))
        assert pairs == {tuple(sorted(c)) for c in f.connections}
        # spanning tree (9) plús 1–2 aukatengingar
        assert 10 <= len(f.connections) <= 11


def test_start_far_from_boss(floors):
    for f in floors:
        dist = graph_dist(f, f.boss_room)
        assert len(dist) == 10
        assert dist[f.start_room.index] >= WORLD["min_start_boss_rooms"] >= 3
        assert dist[f.start_room.index] == max(dist.values())


def test_rooms_sizes_and_cells(floors):
    (min_w, min_h), (max_w, max_h) = WORLD["room_min"], WORLD["room_max"]
    for f in floors:
        for r in f.rooms:
            if r.type == "boss":
                assert (r.w, r.h) == WORLD["hall"] == (26, 16)
            else:
                assert min_w <= r.w <= max_w and min_h <= r.h <= max_h
            cx, cy, cw, ch = r.cell
            assert r.x >= cx + 1 and r.y >= cy + 1
            assert r.x + r.w <= cx + cw - 1 and r.y + r.h <= cy + ch - 1
            assert 0 <= cx and cx + cw <= f.w and 0 <= cy and cy + ch <= f.h
        rects = [(r.x, r.y, r.w, r.h) for r in f.rooms]
        for i, a in enumerate(rects):
            for b in rects[i + 1:]:
                assert (a[0] + a[2] <= b[0] or b[0] + b[2] <= a[0]
                        or a[1] + a[3] <= b[1] or b[1] + b[3] <= a[1])


def test_same_seed_same_floor(floors):
    gen = FloorGenerator()
    for s in range(0, 1000, 50):
        random.seed(12345 + s)
        a = gen.generate(s, 1)
        random.seed(999)
        random.random()
        b = gen.generate(s, 1)
        assert snapshot(a) == snapshot(b)
        assert snapshot(a) == snapshot(floors[s])


def test_decor(floors):
    lo, hi = WORLD["pillars"]
    blo, bhi = WORLD["barrels"]
    counts = WORLD["brazier_count"]
    for f in floors:
        assert blo <= len(f.barrels) <= bhi
        assert len(set(f.barrels)) == len(f.barrels)
        for tx, ty in f.barrels:
            room = f.room_at(((tx + 0.5) * TILE, (ty + 0.5) * TILE))
            assert room is not None and room.type != "boss"
            assert f.tiles[ty][tx] in FLOOR_TILES and f.tiles[ty][tx] != T_DOOR
            assert (tx, ty) not in room.braziers and (tx, ty) != room.center_tile()
        for r in f.rooms:
            if r.type == "combat":
                assert lo <= len(r.pillars) <= hi
                for px, py in r.pillars:
                    assert r.x + 2 <= px and px + 2 <= r.x + r.w - 2
                    assert r.y + 2 <= py and py + 2 <= r.y + r.h - 2
                    for dy in range(2):
                        for dx in range(2):
                            assert f.tiles[py + dy][px + dx] == T_WALL
                for i, (ax, ay) in enumerate(r.pillars):
                    for bx, by in r.pillars[i + 1:]:
                        assert abs(ax - bx) >= 3 or abs(ay - by) >= 3
            else:
                assert r.pillars == []
            assert len(r.braziers) == counts[r.type]
            assert len(set(r.braziers)) == len(r.braziers)
            for bx, by in r.braziers:
                assert r.contains_tile(bx, by)
                assert f.tiles[by][bx] in FLOOR_TILES
        boss = f.boss_room
        d = BOSS_BRAZIER_INSET
        assert d == 4
        assert set(boss.braziers) == {
            (boss.x + d, boss.y + d), (boss.x + boss.w - 1 - d, boss.y + d),
            (boss.x + boss.w - 1 - d, boss.y + boss.h - 1 - d),
            (boss.x + d, boss.y + boss.h - 1 - d),
        }


def _special_tiles(f, kind):
    return {(x, y) for y in range(f.h) for x in range(f.w) if f.tiles[y][x] == kind}


def _inside_rooms(f, tiles):
    return all(any(r.contains_tile(x, y) for r in f.rooms) for x, y in tiles)


def test_biome1_cracks(floors):
    total_cracks = 0
    for f in floors:
        cracks = _special_tiles(f, T_CRACK)
        total_cracks += len(cracks)
        assert not _special_tiles(f, T_ICE) and not _special_tiles(f, T_BONES)
        assert _inside_rooms(f, cracks)
        assert not any(f.start_room.contains_tile(x, y) for x, y in cracks)
        for r in f.rooms:
            assert r.center_tile() not in cracks
            assert not (set(r.braziers) & cracks)
        assert not (set(f.barrels) & cracks)
    assert total_cracks > 0


def test_all_biomes_valid(other_biomes):
    for biome, fl in other_biomes.items():
        for f in fl:
            assert f.biome == biome
            assert len(f.rooms) == EXPECTED["rooms"]
            assert [r.type for r in f.rooms].count("combat") == EXPECTED["combat_rooms"]
            assert len(f.boss_room.doors) == 1
        cracks = [_special_tiles(f, T_CRACK) for f in fl]
        ice = [_special_tiles(f, T_ICE) for f in fl]
        bones = [_special_tiles(f, T_BONES) for f in fl]
        for f, c, i, b in zip(fl, cracks, ice, bones):
            assert _inside_rooms(f, c | i | b)
        if biome == 1:
            assert any(cracks) and not any(ice) and not any(bones)
        elif biome == 2:
            assert any(ice) and not any(cracks) and not any(bones)
            bw, bh = Biome.get(2).rules["ice_block"]
            mod = Biome.get(2).rules["ice_mod"]
            for f, i in zip(fl, ice):
                assert all((x // bw + y // bh) % mod == 0 for x, y in i)
        else:
            assert any(bones) and not any(cracks) and not any(ice)


def test_fallback_seed_floor():
    gen = FloorGenerator()
    for biome in (1, 2, 3):
        f = gen.generate(WORLD["fallback_seed"], biome)
        assert len(f.rooms) == EXPECTED["rooms"] and f.attempts >= 1
        assert f.seed >= mix_seed(WORLD["fallback_seed"], biome)


def test_mix_seed():
    assert mix_seed(20261221, 1) == (20261221 * 1000003 + 10007) % 2 ** 32
    assert mix_seed(0, 3) == 3 * 10007


def test_floor_seed_and_attempts(floors):
    for s, f in zip(SEEDS, floors):
        assert f.attempts >= 1
        if f.attempts <= WORLD["max_tries"]:
            assert f.seed == mix_seed(s, 1) + f.attempts - 1


# ── Floor, RunContext, Biome ─────────────────────
def test_floor_helpers(floors):
    f = floors[0]
    room = f.start_room
    cx, cy = room.center_px()
    assert f.room_at((cx, cy)) is room
    assert f.tile_at((cx, cy)) == (int(cx // TILE), int(cy // TILE))
    assert f.tile_at((0, 0)) == (0, 0)
    assert f.tile_at((TILE * 3 + 15.9, TILE * 2)) == (3, 2)
    assert f.room_at((-50, -50)) is None
    assert f.rooms_of_type("combat") == [r for r in f.rooms if r.type == "combat"]
    assert f.rooms_of_type("boss") == [f.boss_room]
    tx, ty = room.center_tile()
    assert room.contains_tile(tx, ty)
    assert not f.is_wall(tx, ty)
    f.blocked.add((tx, ty))
    try:
        assert f.is_wall(tx, ty)
    finally:
        f.blocked.discard((tx, ty))
    assert not f.is_wall(tx, ty)
    assert f.is_wall(-1, 0) and f.is_wall(f.w, 0)


def test_floor_defaults():
    f = Floor(5, 4)
    assert f.biome == 0 and f.blocked == set() and f.barrels == []
    assert f.start_room is None and f.boss_room is None
    f.fill_rect(1, 1, 2, 2, T_FLOOR)
    assert not f.is_wall(1, 1) and f.is_wall(0, 0)
    assert f.room_at((20, 20)) is None


def test_run_context():
    ctx = RunContext(42)
    assert ctx.seed == 42 and ctx.weapon == "atgeir" and ctx.biome_index == 1
    assert ctx.silver == 0 and ctx.seals == 0 and ctx.runes == []
    assert ctx.biome.id == "hraun"
    ctx.seals = 3
    assert ctx.next_biome() is True
    assert ctx.biome_index == 2 and ctx.seals == 0 and ctx.biome.id == "is"
    assert ctx.next_biome() is True and ctx.biome.id == "hellir"
    ctx.seals = 2
    assert ctx.next_biome() is False
    assert ctx.biome_index == 3 and ctx.seals == 2


def test_biome_get():
    assert Biome.get(2).id == "is"
    assert Biome.get("hellir").prelit is False
    assert Biome.get("hraun").prelit is True
    assert Biome.get(2) is Biome.get("is")
    b = Biome.get(1)
    assert b.index == 1 and b.name == "Hraunhellar" and b.boss == "natttroll"
    assert b.budgets == [6, 7, 8, 9] and b.elite_budget == 4
    assert "draugur" in b.pool and b.rules["crack_one_in"] == 41
    assert Biome.get(3).index == 3


# ── Viðbætur úr leiðréttingu 1 (M2-1) ────────────
def _connected_without(f, removed):
    rest = [r.index for r in f.rooms if r.index != removed]
    seen = {rest[0]}
    stack = [rest[0]]
    while stack:
        i = stack.pop()
        for j in f.rooms[i].connections:
            if j != removed and j not in seen:
                seen.add(j)
                stack.append(j)
    return len(seen) == len(rest)


def test_elite_is_optional(floors):
    for f in floors:
        elite = f.rooms_of_type("elite")[0]
        assert _connected_without(f, elite.index), f.seed


def test_fallback_never_used(floors):
    for f in floors:
        assert f.attempts <= WORLD["max_tries"], f.seed


def _l_shapes(a, b):
    """Bæði L-laga gangaform (corridor_w á breidd) milli miðja a og b."""
    cw = WORLD["corridor_w"]
    (ax, ay), (bx, by) = a.center_tile(), b.center_tile()
    x0, x1, y0, y1 = min(ax, bx), max(ax, bx), min(ay, by), max(ay, by)

    def rect(x, y, w, h):
        return {(tx, ty) for ty in range(y, y + h) for tx in range(x, x + w)}

    return (rect(x0, ay, x1 - x0 + cw, cw) | rect(bx, y0, cw, y1 - y0 + cw),
            rect(ax, y0, cw, y1 - y0 + cw) | rect(x0, by, x1 - x0 + cw, cw))


def _zone(r):
    """Innra gólf og veggjahringur herbergis."""
    return {(tx, ty) for ty in range(r.y - 1, r.y + r.h + 1)
            for tx in range(r.x - 1, r.x + r.w + 1)}


def test_corridors_only_touch_their_rooms(floors):
    for f in floors:
        zones = [_zone(r) for r in f.rooms]
        inside = set()
        for r in f.rooms:
            inside |= {(tx, ty) for tx, ty in r.interior_tiles()}
        covered = set()
        for a_i, b_i in f.connections:
            a, b = f.rooms[a_i], f.rooms[b_i]
            others = set()
            for r in f.rooms:
                if r.index not in (a_i, b_i):
                    others |= zones[r.index]
            # minnst ein L-stefna er öll gólf og snertir ekkert annað herbergi
            good = [shape for shape in _l_shapes(a, b)
                    if all(f.tiles[y][x] in FLOOR_TILES for x, y in shape - inside)
                    and not (shape & others)]
            assert good, (f.seed, a_i, b_i)
            for shape in good:
                covered |= shape
        # ekkert gólf utan herbergja annað en gangar tenginganna
        for y in range(f.h):
            for x in range(f.w):
                if f.tiles[y][x] in FLOOR_TILES and (x, y) not in inside:
                    assert (x, y) in covered, (f.seed, x, y)
