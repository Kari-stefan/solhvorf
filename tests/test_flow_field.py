"""FlowField (kafli 13 og 27)."""

from solhvorf.world.floor import FLOOR_TILES, Floor, T_FLOOR, T_WALL
from solhvorf.world.flow import FlowField
from solhvorf.world.generator import FloorGenerator


def maze():
    f = Floor(20, 12)
    f.fill_rect(1, 1, 18, 10, T_FLOOR)
    f.fill_rect(6, 1, 1, 8, T_WALL)          # veggur sem þarf að ganga fram hjá
    f.fill_rect(12, 3, 1, 8, T_WALL)
    return f


def test_origin_is_zero_and_walls_minus_one():
    f = maze()
    ff = FlowField()
    ff.compute(f, 2, 2)
    assert ff.value(2, 2) == 0
    assert ff.value(3, 2) == 1 and ff.value(2, 3) == 1
    assert ff.value(0, 0) == -1 and ff.value(6, 4) == -1
    assert ff.value(-1, 5) == -1 and ff.value(100, 5) == -1
    assert ff.next_step(2, 2) == (2, 2)


def test_next_step_descends_by_one():
    f = maze()
    ff = FlowField()
    ff.compute(f, 2, 2)
    pos = (17, 9)
    v = ff.value(*pos)
    assert v > 0
    steps = 0
    while ff.value(*pos) > 0:
        nxt = ff.next_step(*pos)
        assert abs(nxt[0] - pos[0]) + abs(nxt[1] - pos[1]) == 1
        assert ff.value(*nxt) == ff.value(*pos) - 1
        pos = nxt
        steps += 1
    assert pos == (2, 2) and steps == v


def test_unreachable_is_minus_one():
    f = Floor(10, 5)
    f.fill_rect(1, 1, 3, 3, T_FLOOR)
    f.fill_rect(6, 1, 3, 3, T_FLOOR)
    ff = FlowField()
    ff.compute(f, 2, 2)
    assert ff.value(7, 2) == -1
    assert ff.next_step(7, 2) == (7, 2)


def test_blocked_counts_as_wall():
    f = Floor(10, 3)
    f.fill_rect(1, 1, 8, 1, T_FLOOR)
    f.blocked.add((5, 1))
    ff = FlowField()
    ff.compute(f, 1, 1)
    assert ff.value(5, 1) == -1 and ff.value(7, 1) == -1


def test_generated_floor_all_reachable():
    gen = FloorGenerator()
    for seed in (1, 2, 3):
        f = gen.generate(seed, 1)
        tx, ty = f.start_room.center_tile()
        ff = FlowField()
        ff.compute(f, tx, ty)
        for y in range(f.h):
            for x in range(f.w):
                if f.tiles[y][x] in FLOOR_TILES:
                    assert ff.value(x, y) >= 0
                else:
                    assert ff.value(x, y) == -1
        bx, by = f.boss_room.center_tile()
        pos = (bx, by)
        while ff.value(*pos) > 0:
            nxt = ff.next_step(*pos)
            assert ff.value(*nxt) == ff.value(*pos) - 1
            pos = nxt
        assert pos == (tx, ty)
