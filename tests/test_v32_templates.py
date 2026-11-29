# tests/test_v32_templates.py: V32 · sniðmát bardagaherbergja (world/templates.py)
import hashlib

import pytest
from pygame.math import Vector2

from solhvorf import content
from solhvorf.config import FIXED_DT, TILE
from solhvorf.world import templates as T
from solhvorf.world.floor import T_DOOR, T_WALL
from solhvorf.world.generator import FloorGenerator

content.ensure_loaded()

PIN_SEEDS = (1, 2, 3, 20261221, 777)
# sha256 af FloorGenerator-útkomunni (tiles, herbergi, dyr, súlur, eldstæði, tunnur) fyrir
# PIN_SEEDS × 3 hæðir, reiknað úr ósnertum generator.py (HEAD fyrir V32).
GENERATOR_SHA = "ebf7c683a82eacaa68aff27a4dc81e5f07b4f2219224eea892912f28ec2f3d2f"
RULE_SEEDS = range(1, 1001)
FLOORS = (1, 2, 3)


def _digest(floors):
    h = hashlib.sha256()
    for f in floors:
        h.update(bytes(t for row in f.tiles for t in row))
        h.update(repr([(r.index, r.type, r.x, r.y, r.w, r.h, sorted(r.doors), r.pillars,
                        r.braziers) for r in f.rooms]).encode())
        h.update(repr(f.barrels).encode())
    return h.hexdigest()


def test_generator_output_unchanged():
    floors = [FloorGenerator().generate(s, n) for s in PIN_SEEDS for n in FLOORS]
    assert _digest(floors) == GENERATOR_SHA
    # Sniðmátin breyta afriti, ekki því sem generator skilar næst
    for s in PIN_SEEDS[:2]:
        for n in FLOORS:
            T.apply(FloorGenerator().generate(s, n), s, n)
    floors = [FloorGenerator().generate(s, n) for s in PIN_SEEDS for n in FLOORS]
    assert _digest(floors) == GENERATOR_SHA


@pytest.fixture(scope="module")
def applied():
    """1000 seeds × 3 hæðir: (seed, n, upprunaleg hæð, hæð með sniðmátum)."""
    out = []
    for s in RULE_SEEDS:
        for n in FLOORS:
            base = FloorGenerator().generate(s, n)
            floor = FloorGenerator().generate(s, n)
            T.apply(floor, s, n)
            out.append((s, n, base, floor))
    return out


def test_templates_rules_1000_seeds(applied):
    bad = []
    for s, n, base, floor in applied:
        by_index = {r.index: r for r in base.rooms}
        changed = [(tx, ty) for ty in range(floor.h) for tx in range(floor.w)
                   if floor.tiles[ty][tx] != base.tiles[ty][tx]]
        for room in floor.rooms:
            old = by_index[room.index]
            if room.template is None:
                continue
            assert room.type == "combat", (s, n, room)
            protected = T.protected_tiles(base, old, center=room.template != "holmur")
            new = [t for t in changed if room.contains_tile(*t)]
            if not new:
                bad.append((s, n, room.index, "no_walls"))
            for tx, ty in new:
                if floor.tiles[ty][tx] != T_WALL or base.tiles[ty][tx] in (T_WALL, T_DOOR):
                    bad.append((s, n, room.index, "tile", (tx, ty)))
            errs = T.check(floor, room, protected=protected, new_walls=new)
            if errs:
                bad.append((s, n, room.index, room.template, errs))
        # Aðeins tiles bardagaherbergja með sniðmát breytast
        for tx, ty in changed:
            room = next((r for r in floor.rooms if r.contains_tile(tx, ty)), None)
            if room is None or room.template is None:
                bad.append((s, n, "outside", (tx, ty)))
        # Súlur kortagerðarinnar haldast
        for room in floor.rooms:
            for px, py in room.pillars:
                for t in ((px, py), (px + 1, py), (px, py + 1), (px + 1, py + 1)):
                    if floor.tiles[t[1]][t[0]] != T_WALL:
                        bad.append((s, n, room.index, "pillar", t))
    assert not bad, bad[:8]


def test_check_rules_are_strict():
    """Reglurnar sjálfar: lokað skarð, lokaðar dyr og of fá gólf-tiles falla."""
    floor = FloorGenerator().generate(5, 1)
    room = next(r for r in floor.rooms if r.type == "combat")
    cfg = T.config()
    # Veggur þvert yfir allt herbergið: ótengt
    f2 = FloorGenerator().generate(5, 1)
    r2 = next(r for r in f2.rooms if r.index == room.index)
    mid = r2.x + r2.w // 2 + 2
    for ty in range(r2.y, r2.y + r2.h):
        f2.tiles[ty][mid] = T_WALL
    assert T.check(f2, r2)
    # Of fá gólf-tiles
    f3 = FloorGenerator().generate(5, 1)
    r3 = next(r for r in f3.rooms if r.index == room.index)
    cx, cy = r3.center_tile()
    left = [(tx, ty) for tx, ty in r3.interior_tiles()
            if f3.tiles[ty][tx] != T_WALL and abs(tx - cx) > 1]
    for tx, ty in left[: max(0, len(left) - int(cfg["min_floor"]) + 10)]:
        f3.tiles[ty][tx] = T_WALL
    assert T.check(f3, r3)


def test_only_combat_rooms_get_templates(applied):
    for s, n, base, floor in applied:
        for room in floor.rooms:
            if room.type != "combat":
                assert room.template is None and room.anchor is None
                for tx, ty in room.interior_tiles():
                    assert floor.tiles[ty][tx] == base.tiles[ty][tx]


def test_same_seed_same_templates():
    for s in (3, 99, 512):
        for n in FLOORS:
            a, b = FloorGenerator().generate(s, n), FloorGenerator().generate(s, n)
            assert T.apply(a, s, n) == T.apply(b, s, n)
            assert a.tiles == b.tiles
            assert [r.anchor for r in a.rooms] == [r.anchor for r in b.rooms]


def test_every_template_used(applied):
    used = {r.template for _, _, _, f in applied for r in f.rooms if r.template}
    assert used == set(T.TEMPLATE_IDS)


def test_template_chance(applied):
    combat = [r for _, _, _, f in applied for r in f.rooms if r.type == "combat"]
    share = sum(1 for r in combat if r.template) / len(combat)
    assert share <= float(T.config()["chance"]) + 0.02
    assert share >= float(T.config()["chance"]) - 0.10     # sum herbergi standast ekkert


def test_holmur_sets_anchor_outside_rock():
    found = 0
    for s in range(1, 60):
        floor = FloorGenerator().generate(s, 1)
        T.apply(floor, s, 1, force="holmur")
        for room in floor.rooms:
            if room.template != "holmur":
                continue
            found += 1
            ax, ay = room.anchor
            assert floor.tiles[ay][ax] != T_WALL
            assert room.center_tile() == (ax, ay)
            assert room.center_px() == ((ax + 0.5) * TILE, (ay + 0.5) * TILE)
            cx, cy = room.x + room.w // 2, room.y + room.h // 2
            assert floor.tiles[cy][cx] == T_WALL            # kletturinn í miðjunni
    assert found > 20


def test_new_static_objects_not_in_walls():
    """Sama snið og test_p27_balance: atburður, fundur, haugur, Gluggagægir og húð
    Þorgeirsbola lenda aldrei á vegg (sniðmát) né dyrum, eftir sniðmát."""
    from solhvorf.addons import boli as boli_mod
    from solhvorf.addons import haunts as haunts_mod
    from solhvorf.world import events as ev
    bad = []
    for s in range(1, 81):
        for n in FLOORS:
            floor = FloorGenerator().generate(s, n)
            T.apply(floor, s, n)
            objs = {}
            haug = haunts_mod.plan_haug(floor, s, n)
            if haug is not None:
                objs["haug"] = haunts_mod.haug_tiles(floor, haug)
            spot = ev.find_spot(floor, s, n)
            main_room = main_tile = None
            if spot is not None:
                main_room, main_tile = spot
                objs["event"] = [main_tile]
            if ev.pick_encounter(s, n) is not None:
                es = ev.find_encounter_spot(floor, s, n, exclude_room=main_room,
                                            avoid=(main_tile,) if main_tile else ())
                if es is not None:
                    objs["encounter"] = [es[1]]
            hide = boli_mod.plan_hide(floor, s, n)
            if hide is not None:
                objs["boli_hide"] = [tuple(t) for t in hide["tiles"]]
            glugg = haunts_mod.plan_glugg(floor, s, n)
            if glugg is not None:
                objs["gluggagaegir"] = [floor.tile_at(glugg)]
            doors = {tuple(t) for r in floor.rooms for d in r.doors for t in d}
            for name, tiles in objs.items():
                for tx, ty in tiles:
                    if floor.tiles[ty][tx] == T_WALL or (tx, ty) in doors:
                        bad.append((s, n, name, (tx, ty)))
    assert not bad, bad[:10]


def test_layout_time_under_30ms():
    import time
    worst = 0.0
    for s in range(1, 40):
        for n in FLOORS:
            floor = FloorGenerator().generate(s, n)
            t0 = time.perf_counter()
            T.apply(floor, s, n)
            from solhvorf.world import variants as wv
            wv.apply(floor, s, n)
            worst = max(worst, time.perf_counter() - t0)
    assert worst * 1000.0 < 30.0


# ── Á alvöru hæð (RunState) ─────────────────────────
@pytest.fixture
def game():
    from solhvorf.game import Game
    return Game(headless=True)


def _forced(game, force, biome=1, seeds=range(1, 40), want=None):
    from solhvorf.scenes.base import new_run
    for s in seeds:
        run = new_run(game, biome=biome, seed=s)
        run.layout_force = force
        run.load_floor()
        if want is None or want(run):
            return run
    raise AssertionError("engin hæð fannst")


def test_flowfield_through_threngsli(game):
    from solhvorf.scenes.base import add_enemy, protect, put_player

    def has(run):
        return any(r.template == "threngsli" for r in run.floor.rooms)

    run = _forced(game, {"templates": "threngsli"}, want=has)
    room = next(r for r in run.floor.rooms if r.template == "threngsli")
    room.state = "cleared"              # enginn bardagi hefst
    protect(run, oil=100)
    floor = run.floor
    horizontal = room.w >= room.h
    m = (room.x + room.w // 2) if horizontal else (room.y + room.h // 2)

    def side_tile(sign):
        cands = []
        for tx, ty in room.interior_tiles():
            if floor.tiles[ty][tx] == T_WALL:
                continue
            d = (tx - m) if horizontal else (ty - m)
            if d * sign >= 3:
                cands.append((abs(d), tx, ty))
        cands.sort()
        # Sem næst stubbnum, sem lengst frá skarðinu (frá vegg)
        c = room.center_tile()
        best = max(cands[:40], key=lambda t: abs((t[2] - c[1]) if horizontal else (t[1] - c[0])))
        return best[1], best[2]

    px, py = side_tile(-1)
    ex, ey = side_tile(1)
    put_player(run, Vector2((px + 0.5) * TILE, (py + 0.5) * TILE))
    enemy = add_enemy(run, "draugur", Vector2((ex + 0.5) * TILE, (ey + 0.5) * TILE), room=room,
                      state="chase")
    run._flush_spawn_queue()
    start = (enemy.pos - run.player.pos).length()
    reached = False
    for _ in range(int(10.0 / FIXED_DT)):
        game.step_frame(FIXED_DT, [])
        protect(run)
        if (enemy.pos - run.player.pos).length() <= 2 * TILE:
            reached = True
            break
    assert reached, (start, (enemy.pos - run.player.pos).length())


def test_reward_lands_on_anchor_in_holmur(game):
    def has(run):
        return any(r.template == "holmur" for r in run.floor.rooms)

    run = _forced(game, {"templates": "holmur"}, want=has)
    room = next(r for r in run.floor.rooms if r.template == "holmur")
    class Always:
        def random(self):
            return 0.0

        def choice(self, seq):
            return seq[0]

    run.rng = Always()
    pickup = run.roll_reward(room, 3)
    assert pickup is not None
    ax, ay = room.anchor
    assert run.floor.tile_at(pickup.pos) == (ax, ay)
    assert run.floor.tiles[ay][ax] != T_WALL


def test_no_templates_on_new_save(game):
    from solhvorf.scenes.base import new_run
    run = new_run(game, biome=1, seed=7)
    base = FloorGenerator().generate(7, 1)
    assert run.floor.tiles == base.tiles
    assert all(r.template is None and r.variant is None for r in run.floor.rooms)


# ── samsetning bylgju 6 (ákvörðun V32 A): Súlnagöng ──
def test_sulnagong_rows_one_tile_from_center():
    from types import SimpleNamespace
    cfg = T.config()["sulnagong"]
    for w, h in ((20, 13), (11, 8), (14, 11), (8, 16)):
        room = SimpleNamespace(x=10, y=20, w=w, h=h)
        pieces, _ = T._sulnagong(room, None, cfg)
        horizontal = w >= h
        s = h if horizontal else w
        rows = {(min(t[1] for t in p) - room.y) if horizontal else
                (min(t[0] for t in p) - room.x) for p in pieces}
        assert rows == {s // 3 - 1, s - s // 3 - 1}, (w, h)


def test_sulnagong_at_least_4_pillars():
    cfg = T.config()["sulnagong"]
    assert cfg["min_pillars"] == 4
    found = 0
    for s in range(1, 80):
        for n in FLOORS:
            floor = FloorGenerator().generate(s, n)
            T.apply(floor, s, n, force="sulnagong")
            for room in floor.rooms:
                if room.template != "sulnagong":
                    continue
                found += 1
                pieces, _ = T._sulnagong(room, None, cfg)
                built = [p for p in pieces if p and all(
                    room.contains_tile(*t) and floor.tiles[t[1]][t[0]] == T_WALL for t in p)]
                assert len(built) >= 4, (s, n, room.index)
                assert not T.check(floor, room)
    assert found > 50


# ── samsetning bylgju 6 (ákvörðun V32 B): Kross ──
def test_kross_brazier_reachable_from_center():
    """Eldstæði í skoti Kross: reitur við hliðina er gólf og tengdur miðjunni."""
    found = 0
    for s in range(1, 120):
        for n in FLOORS:
            floor = FloorGenerator().generate(s, n)
            T.apply(floor, s, n, force="kross")
            for room in floor.rooms:
                if room.template != "kross" or not room.braziers:
                    continue
                interior = {(x, y) for x, y in room.interior_tiles()
                            if floor.tiles[y][x] != T_WALL}
                comp = T._component(T.target_tile(room), interior)
                for bx, by in room.braziers:
                    found += 1
                    side = [(bx + dx, by + dy) for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1))]
                    assert any(t in comp for t in side), (s, n, room.index, (bx, by))
    assert found > 20
