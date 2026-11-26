# tests/test_p03_detail.py: P03 · dýpt og skraut hæða (POLISH.md U2)
import math
import time

import pygame
import pytest

from solhvorf import addons
from solhvorf.addons import addon_name, discover
from solhvorf.addons import detail
from solhvorf.addons.detail import DetailAddon, palette_for, RUNE_RING_R
from solhvorf.config import TILE, WORLD
from solhvorf.render.assets import AssetFactory, WALL_VISIBLE_TILES
from solhvorf.sprites import EXTRA_SPRITES
from solhvorf.world.floor import T_BONES, T_CRACK, T_DOOR, T_FLOOR, T_ICE, T_WALL

SEED = WORLD["fallback_seed"]
FLOOR_STD_MAX = 12.0            # staðalfrávik birtu á venjulegu gólfi (0–255): lágstemmt
BAKE_MS_MAX = 150.0


@pytest.fixture(autouse=True)
def _reset_select():
    addons.select(None)
    yield
    addons.select(None)


def start_run(seed=SEED, biome=1, test_room=False):
    from solhvorf.game import Game
    from solhvorf.states.run import RunState
    game = Game(headless=True, save_path=None, audio=False)
    run = RunState(game)
    game.stack.switch(run, seed=seed, biome_index=biome, test_room=test_room,
                      addon_classes=(DetailAddon,))
    return game, run


@pytest.fixture(scope="module")
def runs():
    """Ein hæð í hverju biome (sama seed), bökuð af detail."""
    out = {}
    games = []
    for b in (1, 2, 3):
        game, run = start_run(biome=b)
        games.append(game)
        out[b] = run
    yield out
    for g in games:
        g.close()


def rgb_bytes(surf):
    return pygame.image.tobytes(surf, "RGB")


def tile_pixels(surf, tx, ty, rows=range(TILE)):
    return [tuple(surf.get_at((tx * TILE + x, ty * TILE + y)))[:3]
            for y in rows for x in range(TILE)]


def lum(c):
    return 0.299 * c[0] + 0.587 * c[1] + 0.114 * c[2]


def mean_lum(px):
    return sum(lum(c) for c in px) / len(px)


def mean_color(px):
    n = len(px)
    return tuple(sum(c[i] for c in px) / n for i in range(3))


def is_floor(fl, tx, ty):
    return fl.in_bounds(tx, ty) and fl.tiles[ty][tx] != T_WALL


def face_tiles(fl):
    return [(tx, ty) for ty in range(fl.h - 1) for tx in range(fl.w)
            if fl.tiles[ty][tx] == T_WALL and is_floor(fl, tx, ty + 1)]


# ── Viðbótin ─────────────────────────────────────
def test_discovered_as_detail():
    classes = discover()
    assert DetailAddon in classes
    assert addon_name(DetailAddon) == "detail"
    assert detail.ADDON is DetailAddon


def test_grids_registered_in_extra_sprites():
    assert detail.GRIDS and all(name.startswith("d_") for name in detail.GRIDS)
    assets = AssetFactory()
    for name in detail.GRIDS:
        assert name in EXTRA_SPRITES
        img = assets.sprite(name)
        assert img.get_width() > 2 and img.get_height() > 2


# ── Endurtakanleiki ──────────────────────────────
def test_same_seed_same_image_different_seed_differs(runs):
    g2, r2 = start_run(biome=1)
    try:
        assert rgb_bytes(r2.floor_image) == rgb_bytes(runs[1].floor_image)
    finally:
        g2.close()
    g3, r3 = start_run(seed=SEED + 1, biome=1)
    try:
        assert rgb_bytes(r3.floor_image) != rgb_bytes(runs[1].floor_image)
    finally:
        g3.close()


def test_rebake_same_floor_identical(runs):
    run = runs[2]
    surf = run.floor.surface.copy()
    DetailAddon(run).bake_floor(surf)
    assert rgb_bytes(surf) == rgb_bytes(run.floor_image)


def test_does_not_use_run_rng(runs):
    run = runs[1]
    state = run.rng.getstate()
    DetailAddon(run).bake_floor(run.floor.surface.copy())
    assert run.rng.getstate() == state


# ── Það sem má ekki breytast ─────────────────────
def test_test_room_untouched():
    game, run = start_run(test_room=True)
    try:
        assert run.test_room
        assert rgb_bytes(run.floor_image) == rgb_bytes(run.floor.surface)
    finally:
        game.close()


def test_floor_surface_untouched_and_baked_differs(runs):
    for b, run in runs.items():
        fresh = AssetFactory().floor_surface(run.floor, run.ctx.biome)
        assert rgb_bytes(fresh) == rgb_bytes(run.floor.surface)
        assert rgb_bytes(run.floor_image) != rgb_bytes(run.floor.surface)


@pytest.mark.parametrize("biome", (1, 2, 3))
def test_hazard_and_door_tiles_untouched(runs, biome):
    run = runs[biome]
    fl = run.floor
    kinds = {T_DOOR: 0, T_CRACK: 0, T_ICE: 0, T_BONES: 0}
    for ty in range(fl.h):
        for tx in range(fl.w):
            t = fl.tiles[ty][tx]
            if t in kinds:
                kinds[t] += 1
                rect = (tx * TILE, ty * TILE, TILE, TILE)
                a = rgb_bytes(fl.surface.subsurface(rect))
                b = rgb_bytes(run.floor_image.subsurface(rect))
                assert a == b, (tx, ty, t)
    assert kinds[T_DOOR] > 0
    hazard = {1: T_CRACK, 2: T_ICE, 3: T_BONES}[biome]
    assert kinds[hazard] > 0


@pytest.mark.parametrize("biome", (1, 2, 3))
def test_far_walls_stay_black(runs, biome):
    run = runs[biome]
    black = (0, 0, 0, 255)
    thr = (1, 1, 1, 255)
    orig_black = pygame.mask.from_threshold(run.floor.surface, black, thr)
    new_black = pygame.mask.from_threshold(run.floor_image, black, thr)
    lost = orig_black.copy()
    lost.erase(new_black, (0, 0))
    assert lost.count() == 0
    assert orig_black.count() > 0
    # og ekkert teiknað á tile utan sýnilega beltisins
    fl = run.floor
    r = WALL_VISIBLE_TILES
    for ty in range(fl.h):
        for tx in range(fl.w):
            near = any(is_floor(fl, tx + dx, ty + dy)
                       for dy in range(-r, r + 1) for dx in range(-r, r + 1))
            if not near:
                assert set(tile_pixels(run.floor_image, tx, ty, rows=(0, 8, 15))) == {(0, 0, 0)}


def test_gameplay_unchanged_by_bake(runs):
    run = runs[1]
    fl = run.floor
    tiles = [row[:] for row in fl.tiles]
    blocked = set(fl.blocked)
    props = list(run.props)
    positions = [tuple(p.pos) for p in props]
    DetailAddon(run).bake_floor(fl.surface.copy())
    assert fl.tiles == tiles
    assert fl.blocked == blocked
    assert run.props == props
    assert [tuple(p.pos) for p in run.props] == positions


# ── Veggir og skuggar ────────────────────────────
@pytest.mark.parametrize("biome", (1, 2, 3))
def test_wall_faces_have_depth(runs, biome):
    run = runs[biome]
    fl = run.floor
    faces = face_tiles(fl)
    assert faces
    differ = 0
    for tx, ty in faces:
        top = tile_pixels(run.floor_image, tx, ty, rows=range(0, 6))
        bottom = tile_pixels(run.floor_image, tx, ty, rows=range(10, 16))
        if mean_color(top) != mean_color(bottom) and len(set(top + bottom)) >= 3:
            differ += 1
    assert differ / len(faces) > 0.95


@pytest.mark.parametrize("biome", (1, 2, 3))
def test_floor_next_to_wall_darker_than_room_middle(runs, biome):
    run = runs[biome]
    fl = run.floor
    near, middle = [], []
    for room in fl.rooms:
        for tx, ty in room.interior_tiles():
            if fl.tiles[ty][tx] != T_FLOOR:
                continue
            if not is_floor(fl, tx, ty - 1):
                near.append(mean_lum(tile_pixels(run.floor_image, tx, ty, rows=range(0, 4))))
            elif all(is_floor(fl, tx + dx, ty + dy)
                     for dy in range(-3, 4) for dx in range(-3, 4)):
                middle.append(mean_lum(tile_pixels(run.floor_image, tx, ty, rows=range(0, 4))))
    assert near and middle
    assert sum(near) / len(near) < sum(middle) / len(middle) - 3


def test_each_biome_has_own_wall_palette(runs):
    means = {}
    for b, run in runs.items():
        px = []
        for tx, ty in face_tiles(run.floor):
            px.extend(tile_pixels(run.floor_image, tx, ty, rows=range(2, 14)))
        means[b] = mean_color(px)
    for a, b in ((1, 2), (1, 3), (2, 3)):
        d = math.dist(means[a], means[b])
        assert d > 20, (a, b, means[a], means[b])


# ── Sérherbergi ──────────────────────────────────
def _restored(fl, x, y):
    tx, ty = int(x // TILE), int(y // TILE)
    return fl.tiles[ty][tx] in (T_DOOR, T_CRACK, T_ICE, T_BONES)


@pytest.mark.parametrize("biome", (1, 2, 3))
def test_rune_room_has_carved_ring_around_stone(runs, biome):
    run = runs[biome]
    fl = run.floor
    room = next(r for r in fl.rooms if r.type == "rune")
    from solhvorf.entities.props import RuneStone
    stone = next(p for p in run.props if isinstance(p, RuneStone))
    assert fl.room_at(stone.pos) is room
    groove = palette_for(run.ctx.biome)["c"]
    cx, cy = int(stone.pos.x), int(stone.pos.y) + 2
    r = RUNE_RING_R[1]
    hits = total = 0
    for i in range(96):
        a = 2 * math.pi * i / 96
        x, y = cx + round(math.cos(a) * r), cy + round(math.sin(a) * r)
        if _restored(fl, x, y):
            continue
        total += 1
        near = {tuple(run.floor_image.get_at((x + dx, y + dy)))[:3]
                for dx in (-1, 0, 1) for dy in (-1, 0, 1)}
        hits += groove in near
    assert total > 30
    assert hits / total > 0.8


def test_boss_hall_has_emblem_in_middle(runs):
    run = runs[1]
    fl = run.floor
    hall = fl.boss_room
    cx, cy = (int(v) for v in hall.center_px())
    changed = total = 0
    for y in range(cy - 40, cy + 41, 2):
        for x in range(cx - 40, cx + 41, 2):
            if _restored(fl, x, y):
                continue
            total += 1
            changed += fl.surface.get_at((x, y)) != run.floor_image.get_at((x, y))
    assert total > 300
    assert changed / total > 0.5
    groove = palette_for(run.ctx.biome)["c"]
    ring = sum(1 for i in range(64)
               if groove in {tuple(run.floor_image.get_at(
                   (cx + round(math.cos(2 * math.pi * i / 64) * 56) + dx,
                    cy + round(math.sin(2 * math.pi * i / 64) * 56) + dy)))[:3]
                   for dx in (-1, 0, 1) for dy in (-1, 0, 1)})
    assert ring > 40


# ── Lágstemmd áferð ──────────────────────────────
@pytest.mark.parametrize("biome", (1, 2, 3))
def test_floor_texture_is_low_key(runs, biome):
    run = runs[biome]
    fl = run.floor
    vals = []
    for room in fl.rooms:
        for tx, ty in room.interior_tiles():
            if fl.tiles[ty][tx] != T_FLOOR:
                continue
            if any(not is_floor(fl, tx + dx, ty + dy) for dy in (-1, 0, 1) for dx in (-1, 0, 1)):
                continue
            for y in range(0, TILE, 2):
                for x in range(0, TILE, 2):
                    vals.append(lum(run.floor_image.get_at((tx * TILE + x, ty * TILE + y))))
    m = sum(vals) / len(vals)
    sd = math.sqrt(sum((v - m) ** 2 for v in vals) / len(vals))
    assert sd <= FLOOR_STD_MAX
    base = mean_lum([tuple(pygame.Color(run.ctx.biome.floor))[:3]])
    assert abs(m - base) < 8          # meðalbirta gólfsins nánast óbreytt


# ── Afköst ───────────────────────────────────────
def test_bake_under_150_ms(runs):
    for run in runs.values():
        best = math.inf
        for _ in range(3):
            surf = run.floor.surface.copy()
            t0 = time.perf_counter()
            DetailAddon(run).bake_floor(surf)
            best = min(best, (time.perf_counter() - t0) * 1000.0)
        assert best < BAKE_MS_MAX, best


def test_no_per_frame_hooks():
    for hook in ("draw_floor", "draw_over", "draw_emissive", "draw_screen", "update",
                 "update_always"):
        assert hook not in vars(DetailAddon)
