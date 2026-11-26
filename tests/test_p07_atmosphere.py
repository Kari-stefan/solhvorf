# tests/test_p07_atmosphere.py: P07 · ljós og andrúmsloft (POLISH.md U3)
import ast
import inspect

import pygame
import pytest
from pygame.math import Vector2

from solhvorf import addons
from solhvorf.addons import addon_name, discover
from solhvorf.addons import atmosphere
from solhvorf.addons.atmosphere import MAX_HALOS, MAX_PARTICLES, AtmosphereAddon, snow_pos
from solhvorf.config import FIXED_DT, TILE, VIEW, WORLD
from solhvorf.world.floor import T_CRACK, T_FLOOR

SEED = WORLD["fallback_seed"]


@pytest.fixture(autouse=True)
def _reset_select():
    addons.select(None)
    yield
    addons.select(None)


def start_run(biome=1, test_room=False, classes=(AtmosphereAddon,), seed=SEED):
    from solhvorf.game import Game
    from solhvorf.states.run import RunState
    game = Game(headless=True, save_path=None, audio=False)
    run = RunState(game)
    game.stack.switch(run, seed=seed, biome_index=biome, test_room=test_room,
                      addon_classes=classes)
    run.player.iframes_ms = 1e9
    run.player.lantern.drain_mult = 0.0
    return game, run


def atmo(run):
    return run.addons.get("atmosphere")


def put_player(run, pos):
    p = run.player
    p.pos = Vector2(pos)
    p.prev_pos = Vector2(pos)
    run._last_tile = None
    run._update_sight()
    run.camera.follow(p.pos)
    run.camera.snap()


def set_oil(run, oil):
    lamp = run.player.lantern
    lamp.oil = float(oil)


def draw(game, run):
    run.particles.clear()
    run.draw(game.screen, 1.0)
    return atmo(run).layer if atmo(run) is not None else None


def lum(c):
    return c[0] + c[1] + c[2]


def region_sum(surf, cx, cy, r0, r1, exclude=()):
    """Summa birtu (r+g+b) í hring/kraga r0 ≤ d < r1 um (cx, cy) á skjánum."""
    total = 0
    w, h = surf.get_size()
    for y in range(int(cy - r1), int(cy + r1) + 1):
        for x in range(int(cx - r1), int(cx + r1) + 1):
            if not (0 <= x < w and 0 <= y < h):
                continue
            d2 = (x - cx) ** 2 + (y - cy) ** 2
            if not (r0 * r0 <= d2 < r1 * r1):
                continue
            if any((x - ex) ** 2 + (y - ey) ** 2 < er * er for ex, ey, er in exclude):
                continue
            total += lum(tuple(surf.get_at((x, y)))[:3])
    return total


def nonblack_pixels(surf):
    data = pygame.image.tobytes(surf, "RGB")
    w = surf.get_width()
    out = []
    for i in range(0, len(data), 3):
        if data[i] or data[i + 1] or data[i + 2]:
            p = i // 3
            out.append((p % w, p // w))
    return out


def room_near_brazier(run):
    """(eldstæði, staða Sunnu) þar sem eldstæðið er sýnilegt um 3 tiles frá Sunnu."""
    floor = run.floor
    for b in run.braziers:
        btx, bty = floor.tile_at(b.pos)
        for dx, dy in ((0, 3), (3, 0), (-3, 0), (0, -3), (2, 2), (-2, 2)):
            tx, ty = btx + dx, bty + dy
            if floor.in_bounds(tx, ty) and floor.tiles[ty][tx] == T_FLOOR:
                pos = ((tx + 0.5) * TILE, (ty + 0.5) * TILE)
                put_player(run, pos)
                if (btx, bty) in run.visible:
                    return b, pos
    raise AssertionError("ekkert eldstæði fannst")


# ── Viðbótin ─────────────────────────────────────
def test_discovered_and_named_atmosphere():
    classes = discover()
    assert AtmosphereAddon in classes
    assert addon_name(AtmosphereAddon) == "atmosphere"
    assert atmosphere.ADDON is AtmosphereAddon


def test_nothing_drawn_in_test_room():
    game_a, run_a = start_run(test_room=True, classes=())
    game_b, run_b = start_run(test_room=True)
    for _ in range(20):
        run_a.update(FIXED_DT)
        run_b.update(FIXED_DT)
    run_a.particles.clear()
    run_b.particles.clear()
    run_a.draw(game_a.screen, 1.0)
    run_b.draw(game_b.screen, 1.0)
    a = pygame.image.tobytes(game_a.renderer.world, "RGB")
    b = pygame.image.tobytes(game_b.renderer.world, "RGB")
    assert a == b
    game_a.close()
    game_b.close()


def test_uses_own_rng_not_run_rng():
    tree = ast.parse(inspect.getsource(atmosphere))
    attrs = {n.attr for n in ast.walk(tree) if isinstance(n, ast.Attribute)}
    names = {n.id for n in ast.walk(tree) if isinstance(n, ast.Name)}
    assert "rng" not in attrs                       # hvorki run.rng né annað .rng
    assert "particles" not in attrs and "ParticleSystem" not in names
    game, run = start_run(biome=1)
    state = run.rng.getstate()
    addon = atmo(run)
    for _ in range(30):
        addon.update(FIXED_DT)
        run.particles.clear()
        run.draw(game.screen, 1.0)
    assert run.rng.getstate() == state
    game.close()


# ── Bjarmi ───────────────────────────────────────
def test_lit_brazier_adds_glow_unlit_does_not():
    game, run = start_run(biome=1)
    b, pos = room_near_brazier(run)
    ox, oy = run.camera.offset(1.0)
    bx, by = b.pos.x - ox, b.pos.y - oy
    lx, ly = pos[0] - ox, pos[1] - oy
    excl = ((lx, ly, 34),)
    if not b.lit:
        b.ignite()
    for _ in range(30):
        run.update(FIXED_DT)
    lit = region_sum(draw(game, run), bx, by - 4, 10, 34, excl)
    b.snuff()
    run.update(FIXED_DT)
    dark = region_sum(draw(game, run), bx, by - 4, 10, 34, excl)
    assert lit > 4 * max(1, dark)
    assert dark < lit * 0.1
    game.close()


def test_lamp_halo_shrinks_with_oil():
    game, run = start_run(biome=3)          # Grýluhellir: ekkert eldstæði kveikt í byrjun
    for b in run.braziers:
        if b.lit:
            b.snuff()
    sums = []
    for oil in (100, 30, 0):
        set_oil(run, oil)
        run.update(FIXED_DT)
        layer = draw(game, run)
        ox, oy = run.camera.offset(1.0)
        lx, ly = atmo(run)._lamp_pos(1.0)
        sums.append(region_sum(layer, lx - ox, ly - oy, 0, 40))
    s100, s30, s0 = sums
    assert s100 > s30 > s0
    assert s0 < 0.05 * s100
    game.close()


def test_halo_and_particle_limits():
    game, run = start_run(biome=1)
    p = run.player.pos
    for i in range(60):
        run.spawn_pickup("oil", (p.x + (i % 10) * 4 - 20, p.y + (i // 10) * 4 - 12), 1)
    run._remove_dead()
    run.update(FIXED_DT)
    draw(game, run)
    addon = atmo(run)
    assert addon.counts["halos"] == MAX_HALOS
    assert addon.counts["particles"] <= MAX_PARTICLES
    game.close()


# ── Myrkrið heldur merkingu sinni ─────────────────
def test_unseen_tiles_stay_black_and_no_glow_outside_visible():
    """Óséð tile eru svört í renderer.world nema það sem leikurinn sjálfur teiknar þar
    (logi eldstæðis á emissive-laginu): viðbótin breytir engum pixli þeirra."""
    for biome in (1, 2, 3):
        worlds = []
        for classes in ((), (AtmosphereAddon,)):
            game, run = start_run(biome=biome, classes=classes)
            for b in run.braziers:
                if not b.lit:
                    b.ignite()              # öll eldstæði loga, líka handan veggja
            for _ in range(40):
                run.update(FIXED_DT)
            layer = draw(game, run)
            worlds.append(game.renderer.world.copy())
            if classes:
                break
            game.close()
        bare, world = worlds
        ox, oy = run.camera.offset(1.0)
        floor = run.floor
        unseen = black = 0
        for sy in range(0, VIEW[1], 2):
            for sx in range(0, VIEW[0], 2):
                tx, ty = (sx + ox) // TILE, (sy + oy) // TILE
                if (tx, ty) not in floor.seen:
                    unseen += 1
                    c = tuple(world.get_at((sx, sy)))[:3]
                    assert c == tuple(bare.get_at((sx, sy)))[:3], (biome, tx, ty)
                    black += c == (0, 0, 0)
        assert unseen > 0 and black > 0.97 * unseen
        pix = nonblack_pixels(layer)
        assert pix, biome
        for x, y in pix:
            assert ((x + ox) // TILE, (y + oy) // TILE) in run.visible, (biome, x, y)
        game.close()


def test_ambient_and_light_cache_unchanged():
    out = []
    for classes in ((), (AtmosphereAddon,)):
        game, run = start_run(biome=1, classes=classes)
        for _ in range(30):
            run.update(FIXED_DT)
            run.draw(game.screen, 1.0)
        lm = run.lightmap
        out.append((lm.ambient, len(lm._bases), [l.kind for l in lm.lights]))
        game.close()
    assert out[0] == out[1]
    assert out[1][1] <= 16


# ── Biome ────────────────────────────────────────
def _crack_view(run):
    floor = run.floor
    for ty in range(floor.h):
        for tx in range(floor.w):
            if floor.tiles[ty][tx] != T_CRACK:
                continue
            for dx, dy in ((3, 0), (-3, 0), (0, 3), (0, -3), (3, 3), (-3, 3)):
                ptx, pty = tx + dx, ty + dy
                if floor.in_bounds(ptx, pty) and floor.tiles[pty][ptx] == T_FLOOR:
                    put_player(run, ((ptx + 0.5) * TILE, (pty + 0.5) * TILE))
                    if (tx, ty) in run.visible:
                        return tx, ty
    raise AssertionError("engin sprunga")


def _warm(c):
    return c[0] >= 40 and c[0] > c[2] + 25


def test_biome1_cracks_glow_more_than_elsewhere():
    game, run = start_run(biome=1)
    for b in run.braziers:
        if b.lit:
            b.snuff()
    _crack_view(run)
    ox, oy = run.camera.offset(1.0)
    floor = run.floor
    cracks = [((tx + 0.5) * TILE - ox, (ty + 0.5) * TILE - oy)
              for ty in range(floor.h) for tx in range(floor.w)
              if floor.tiles[ty][tx] == T_CRACK and (tx, ty) in run.visible]
    assert cracks
    lx, ly = atmo(run)._lamp_pos(1.0)
    lamp = (lx - ox, ly - oy)
    near = [0, 0]
    far = [0, 0]
    for k in range(4):
        for _ in range(20):
            run.update(FIXED_DT)
        layer = draw(game, run)
        for sy in range(0, VIEW[1], 2):
            for sx in range(0, VIEW[0], 2):
                if ((sx + ox) // TILE, (sy + oy) // TILE) not in run.visible:
                    continue
                if (sx - lamp[0]) ** 2 + (sy - lamp[1]) ** 2 < 50 ** 2:
                    continue
                dmin = min((sx - cx) ** 2 + (sy - cy) ** 2 for cx, cy in cracks)
                c = tuple(layer.get_at((sx, sy)))[:3]
                bucket = near if dmin < 12 ** 2 else far if dmin > 40 ** 2 else None
                if bucket is None:
                    continue
                bucket[1] += 1
                if _warm(c):
                    bucket[0] += 1
    assert near[1] > 0 and far[1] > 0
    assert near[0] / near[1] > 5 * (far[0] / far[1]) + 0.05
    game.close()


def test_biome2_snow_falls():
    game, run = start_run(biome=2)
    addon = atmo(run)
    assert len(addon.snow) > 0
    down = 0
    for flake in addon.snow:
        x0, y0 = snow_pos(flake, 1.0, 0, 0)
        x1, y1 = snow_pos(flake, 1.1, 0, 0)
        if y1 > y0:
            down += 1
    assert down >= 0.9 * len(addon.snow)
    for _ in range(10):
        run.update(FIXED_DT)
    layer = draw(game, run)
    assert addon.counts["particles"] > 10
    # Snjór: ljósir, bláhvítir pixlar á laginu
    pix = nonblack_pixels(layer)
    cold = [p for p in pix if (lambda c: c[2] >= c[0] and c[2] > 40)(
        tuple(layer.get_at(p))[:3])]
    assert len(cold) > 10
    game.close()


def test_biome3_ash_and_soot():
    game, run = start_run(biome=3)
    addon = atmo(run)
    for _ in range(10):
        run.update(FIXED_DT)
    layer = draw(game, run)
    assert addon.counts["over"] > 0                 # dökkt sót á heiminum
    pix = nonblack_pixels(layer)
    grey = [p for p in pix if (lambda c: abs(c[0] - c[1]) < 16 and abs(c[1] - c[2]) < 16
                               and c[0] > 10)(tuple(layer.get_at(p))[:3])]
    assert len(grey) > 5
    game.close()


@pytest.mark.parametrize("biome", [1, 2, 3])
def test_frames_differ_over_time_and_repeat_exactly(biome):
    def frames(n_a, n_b):
        game, run = start_run(biome=biome)
        for _ in range(n_a):
            run.update(FIXED_DT)
        a = pygame.image.tobytes(draw(game, run), "RGB")
        for _ in range(n_b):
            run.update(FIXED_DT)
        b = pygame.image.tobytes(draw(game, run), "RGB")
        game.close()
        return a, b

    a1, b1 = frames(10, 30)
    a2, b2 = frames(10, 30)
    assert a1 != b1
    assert a1 == a2 and b1 == b2


def test_no_new_surfaces_in_steady_state():
    game, run = start_run(biome=1)
    for _ in range(150):
        run.update(FIXED_DT)
        draw(game, run)
    before = atmosphere.alloc_count()
    layer = atmo(run).layer
    for _ in range(90):
        run.update(FIXED_DT)
        draw(game, run)
    assert atmosphere.alloc_count() == before
    assert atmo(run).layer is layer
    game.close()


def test_low_oil_flickers_and_soots():
    game, run = start_run(biome=1)
    set_oil(run, 8)
    addon = atmo(run)
    kipps = 0
    levels = set()
    soot = 0
    for _ in range(240):
        run.update(FIXED_DT)
        draw(game, run)
        lv, kipp = addon._low_state()
        kipps += kipp
        levels.add(lv)
        soot += addon.counts.get("over", 0)
    assert kipps > 0 and len(levels) >= 3
    assert soot > 0
    set_oil(run, 60)
    assert addon._low_state() == (1.0, False)
    game.close()
