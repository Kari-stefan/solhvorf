"""P30 · mjúkt myrkur: sjónlínumaskinn mjúkur í rúmi og tíma, rökfræðin óbreytt."""

import pygame
import pytest
from pygame.math import Vector2

from solhvorf.config import FIXED_DT, SOFTLIGHT, TILE, VIEW, WORLD
from solhvorf.render import lighting
from solhvorf.render.lighting import LightMap
from solhvorf.world.floor import Floor, T_FLOOR, T_WALL
from solhvorf.world.fov import Fov

AMBIENT = (74, 66, 98)
HALF = tuple(int(c * 0.5) for c in AMBIENT)
FOV_R = 12


def small_floor():
    """30 × 20 tiles; lóðréttur veggur í x = 15 frá y = 2 til 17 (eins og test_light)."""
    f = Floor(30, 20)
    f.fill_rect(1, 1, 28, 18, T_FLOOR)
    f.fill_rect(15, 2, 1, 16, T_WALL)
    return f


def white():
    s = pygame.Surface(VIEW)
    s.fill((255, 255, 255))
    return s


def applied(lm, offset=(0, 0)):
    s = white()
    lm.apply(s, offset)
    return s


def px(s, wx, wy, offset=(0, 0)):
    return tuple(s.get_at((int(wx - offset[0]), int(wy - offset[1]))))[:3]


def close(a, b, tol=2):
    return all(abs(x - y) <= tol for x, y in zip(a, b))


def lum(c):
    return sum(c)


# ── Miðja hvers tile er eins og í kubbaútgáfunni ─────────────
@pytest.mark.parametrize("offset", [(0, 0), (-7, 13), (37, 21)])
def test_tile_centers_exact(offset):
    f = small_floor()
    visible = Fov.compute(f, 8, 10, FOV_R)
    seen = set(visible) | {(x, y) for x in range(18, 24) for y in range(3, 8)} | {(20, 12)}
    lm = LightMap(shadows="tile")
    lm.set_visibility(f, visible, seen)
    lm.begin(AMBIENT)
    s = applied(lm, offset)
    counts = {"vis": 0, "seen": 0, "dark": 0}
    for ty in range(f.h):
        for tx in range(f.w):
            cx, cy = tx * TILE + TILE // 2, ty * TILE + TILE // 2
            if not (2 <= cx - offset[0] < VIEW[0] - 2 and 2 <= cy - offset[1] < VIEW[1] - 2):
                continue
            if (tx, ty) in visible:
                want, kind = AMBIENT, "vis"
            elif (tx, ty) in seen:
                want, kind = HALF, "seen"
            else:
                want, kind = (0, 0, 0), "dark"
            counts[kind] += 1
            for dx in (-2, 0, 2):           # miðjan og næsta nágrenni hennar
                for dy in (-2, 0, 2):
                    assert px(s, cx + dx, cy + dy, offset) == want, (tx, ty, dx, dy, kind)
    assert all(n > 3 for n in counts.values()), counts


def _edge_row(s, x0, x1, y):
    return [lum(px(s, x, y)) for x in range(x0, x1 + 1)]


def test_visible_unseen_edge_is_soft_and_monotone():
    f = small_floor()
    lm = LightMap(shadows="tile")
    visible = {(x, y) for x in range(0, 10) for y in range(0, 20)}
    lm.set_visibility(f, visible, set(visible))
    lm.begin(AMBIENT)
    s = applied(lm)
    y = 10 * TILE + 8
    row = _edge_row(s, 9 * TILE + 8, 10 * TILE + 8, y)     # miðja tile 9 -> miðja tile 10
    assert row[0] == lum(AMBIENT) and row[-1] == 0
    assert all(a >= b for a, b in zip(row, row[1:])), row   # einhalla
    assert len(set(row) - {row[0], row[-1]}) >= 4, row      # minnst 4 millistig
    # Áður: eitt stökk á tile-brúninni.
    assert row.count(lum(AMBIENT)) < 9 and row.count(0) < 9


def test_visible_seen_edge_no_streak():
    f = small_floor()
    lm = LightMap(shadows="tile")
    visible = {(x, y) for x in range(0, 10) for y in range(0, 20)}
    seen = {(x, y) for x in range(0, 30) for y in range(0, 20)}
    lm.set_visibility(f, visible, seen)
    lm.begin(AMBIENT)
    s = applied(lm)
    for y in (10 * TILE + 8, 10 * TILE + 3, 10 * TILE + 15):
        cols = [px(s, x, y) for x in range(9 * TILE + 8, 10 * TILE + 9)]
        assert cols[0] == AMBIENT and close(cols[-1], HALF)
        for c in cols:          # aldrei undir hálfu ambient né yfir ambient (engin rák)
            assert all(h - 1 <= v <= a for v, h, a in zip(c, HALF, AMBIENT)), cols
        ls = [lum(c) for c in cols]
        assert all(a >= b for a, b in zip(ls, ls[1:])), ls
        assert len(set(ls)) >= 6


def test_corner_is_rounded():
    """Horn sýnilegs svæðis: skáhallt út frá horninu dofnar birtan smám saman (að séðu
    svæði og að óséðu)."""
    f = small_floor()
    visible = {(x, y) for x in range(0, 10) for y in range(0, 10)}
    allt = {(x, y) for x in range(30) for y in range(20)}
    for seen, low, steps in ((allt, lum(HALF), 6), (set(visible), 0, 3)):
        lm = LightMap(shadows="tile")
        lm.set_visibility(f, visible, seen)
        lm.begin(AMBIENT)
        s = applied(lm)
        diag = [lum(px(s, 10 * TILE + d, 10 * TILE + d)) for d in range(-8, 8)]
        assert diag[0] == lum(AMBIENT) and abs(diag[-1] - low) <= 3
        assert len(set(diag)) >= steps + 2, diag
        assert all(a >= b for a, b in zip(diag, diag[1:])), diag


# ── Dofnun með fjarlægð ───────────────────────────────────────
def test_sight_falloff_with_distance():
    f = small_floor()
    visible = {(x, y) for x in range(1, 29) for y in range(1, 19)}
    player = (2 * TILE + 8, 10 * TILE + 8)
    r = FOV_R * TILE

    def shot(sight):
        lm = LightMap(shadows="tile")
        lm.set_visibility(f, visible, set(visible))
        if sight:
            lm.set_sight(player, r)
        lm.begin(AMBIENT)
        return applied(lm)

    s = shot(True)
    assert px(s, 3 * TILE + 8, 10 * TILE + 8) == AMBIENT             # nærri Sunnu
    assert px(s, 2 * TILE + 8, 14 * TILE + 8) == AMBIENT             # 4 tiles < 60 %
    assert close(px(s, 14 * TILE + 8, 10 * TILE + 8), HALF)          # við sjónradíusinn
    assert close(px(s, 20 * TILE + 8, 10 * TILE + 8), HALF)          # handan hans
    mid = px(s, 10 * TILE + 8, 10 * TILE + 8)                        # 8 tiles: á milli
    assert lum(HALF) < lum(mid) < lum(AMBIENT)
    ls = [lum(px(s, x, 10 * TILE + 8)) for x in range(2 * TILE + 8, 15 * TILE)]
    assert all(a >= b for a, b in zip(ls, ls[1:]))                   # einhalla, enginn hringur
    plain = shot(False)
    for tx in (3, 10, 14, 20):
        assert px(plain, tx * TILE + 8, 10 * TILE + 8) == AMBIENT    # án stillingar: eins og áður
    lm = LightMap(shadows="tile")
    lm.set_visibility(f, visible, set(visible))
    lm.set_sight(player, r)
    lm.set_sight(None, None)                                         # Boss-salur: engin dofnun
    lm.begin(AMBIENT)
    assert px(applied(lm), 14 * TILE + 8, 10 * TILE + 8) == AMBIENT


# ── Tími ─────────────────────────────────────────────────────
def test_visibility_without_update_is_immediate():
    f = small_floor()
    lm = LightMap(shadows="tile")
    a = {(x, 10) for x in range(2, 6)}
    lm.set_visibility(f, a, set(a))
    b = a | {(6, 10)}
    lm.set_visibility(f, b, set(b))
    lm.begin(AMBIENT)
    assert px(applied(lm), 6 * TILE + 8, 10 * TILE + 8) == AMBIENT
    assert not lm.fading


def test_visibility_fades_over_time():
    f = small_floor()
    lm = LightMap(shadows="tile")
    lm.update(0.0)                          # leikurinn færir tímann fram
    a = {(x, y) for x in range(2, 6) for y in range(8, 13)}
    lm.set_visibility(f, a, set(a))         # fyrsta sjónlína: smellur strax
    assert not lm.fading
    lm.begin(AMBIENT)
    assert px(applied(lm), 3 * TILE + 8, 10 * TILE + 8) == AMBIENT
    b = a | {(6, y) for y in range(8, 13)}
    lm.set_visibility(f, b, set(b))
    assert lm.fading
    assert px(applied(lm), 6 * TILE + 8, 10 * TILE + 8) == (0, 0, 0)
    fade = SOFTLIGHT["fade_ms"] / 1000.0
    lm.update(fade / 2)
    half_way = px(applied(lm), 6 * TILE + 8, 10 * TILE + 8)
    assert 0.35 * lum(AMBIENT) <= lum(half_way) <= 0.65 * lum(AMBIENT), half_way
    lm.update(fade / 2 + 0.001)
    assert not lm.fading
    assert px(applied(lm), 6 * TILE + 8, 10 * TILE + 8) == AMBIENT
    # Tile sem fer úr sjónlínu dofnar niður í „séð“ (hálft ambient), ekki í svart.
    c = b - {(2, y) for y in range(8, 13)}
    lm.set_visibility(f, c, set(b))
    lm.update(fade / 2)
    mid = px(applied(lm), 2 * TILE + 8, 10 * TILE + 8)
    assert lum(HALF) < lum(mid) < lum(AMBIENT)
    lm.update(fade)
    assert close(px(applied(lm), 2 * TILE + 8, 10 * TILE + 8), HALF)


def test_snap_and_clear_skip_fade():
    f = small_floor()
    lm = LightMap(shadows="tile")
    lm.update(0.0)
    a = {(3, 10)}
    lm.set_visibility(f, a, a)
    b = {(20, 10)}
    lm.set_visibility(f, b, a | b, snap=True)
    assert not lm.fading
    lm.clear_visibility()
    lm.set_visibility(f, a, a)
    assert not lm.fading
    lm.begin(AMBIENT)
    assert px(applied(lm), 3 * TILE + 8, 10 * TILE + 8) == AMBIENT
    lm.set_visibility(small_floor(), b, b)          # ný hæð: smellur
    assert not lm.fading


# ── Klippt ljós eldstæðis ────────────────────────────────────
def test_clipped_brazier_light_soft_edge():
    f = small_floor()
    lm = LightMap()
    tiles = frozenset(Fov.compute(f, 13, 10, FOV_R))
    lm.begin((0, 0, 0))
    light = lm.add_light((13 * TILE + 8, 10 * TILE + 8), 64, (255, 150, 90),
                         kind="brazier", tiles=tiles)
    img = lm._clipped_image(light, 64)
    left = 13 * TILE + 8 - 64

    def at(wx, wy):
        return lum(tuple(img.get_at((wx - left, wy - (10 * TILE + 8 - 64))))[:3])

    assert (16, 10) not in tiles and (15, 10) in tiles
    for dx in (-2, 0, 2):
        for dy in (-2, 0, 2):
            assert at(16 * TILE + 8 + dx, 10 * TILE + 8 + dy) == 0      # á bak við vegg
    raw = lm.radial(64, (255, 150, 90))
    for dx in (-2, 0, 2):
        wx = 15 * TILE + 8 + dx
        assert at(wx, 10 * TILE + 8) == lum(tuple(raw.get_at((wx - left, 64)))[:3])
    row = [at(x, 10 * TILE + 8) for x in range(15 * TILE + 8, 16 * TILE + 9)]
    assert all(a >= b for a, b in zip(row, row[1:]))
    assert len(set(row)) >= 6                                       # mjúk brún


# ── Afköst: engin ný Surface á göngu ─────────────────────────
def _new_game():
    from solhvorf.game import Game
    return Game(headless=True, save_path=None, audio=False)


def _walk_run(game):
    from solhvorf.scenes import base
    from solhvorf.scenes.p30_softlight import WALK_DOOR, WALK_ROOM, _corridor_path
    base.veteran(game)
    run = base.new_run(game)
    base.protect(run)
    path, _ = _corridor_path(run, base.room_of(run, "combat", index=WALK_ROOM), WALK_DOOR)
    base.put_player(run, Vector2((path[0][0] + 0.5) * TILE, (path[0][1] + 0.5) * TILE))
    return run


def _walk(game, frames, start=0):
    from solhvorf.scenes import base
    keys = ("s", "w")
    for i in range(start, start + frames):
        if i % 40 == 0:
            if i:
                base.key_up(game, keys[(i // 40 - 1) % 2])
            base.key_down(game, keys[(i // 40) % 2])
        game.step_frame(FIXED_DT, [])


def test_no_new_surfaces_while_walking(monkeypatch):
    game = _new_game()
    try:
        run = _walk_run(game)
        _walk(game, 300)
        lm = run.lightmap
        assert lm._timed
        count = {"n": 0, "on": False}
        Real = pygame.Surface

        class Counted(Real):
            def __init__(self, *a, **k):
                if count["on"]:
                    count["n"] += 1
                super().__init__(*a, **k)

        monkeypatch.setattr(pygame, "Surface", Counted)
        for name in ("scale", "smoothscale", "box_blur"):
            f = getattr(pygame.transform, name, None)
            if f is None:       # X27: box_blur er aðeins í pygame-ce; leikurinn kallar ekki á það
                continue

            def w(*a, _f=f, _n=name, **k):
                if count["on"] and len(a) < 3 and "dest_surface" not in k:
                    count["n"] += 1
                return _f(*a, **k)
            monkeypatch.setattr(pygame.transform, name, w)
        for meth in ("render", "update", "set_visibility", "soft_visibility_inner"):
            f = getattr(lm, meth)

            def wrapped(*a, _f=f, **k):
                count["on"] = True
                try:
                    return _f(*a, **k)
                finally:
                    count["on"] = False
            monkeypatch.setattr(lm, meth, wrapped)
        p0 = Vector2(run.player.pos)
        fades = []
        orig_update = lm.update

        def upd(dt):
            fades.append(lm.fading)
            return orig_update(dt)
        monkeypatch.setattr(lm, "update", upd)
        _walk(game, 300, start=300)
        monkeypatch.undo()
        assert (run.player.pos - p0).length() > 0 or any(fades)
        assert any(fades), "sjónlínan breyttist aldrei á göngunni"
        assert count["n"] == 0
    finally:
        monkeypatch.undo()
        game.close()


# ── RunState ─────────────────────────────────────────────────
@pytest.fixture
def run_game():
    from solhvorf.states.run import RunState
    game = _new_game()
    game.stack.switch(RunState(game), seed=WORLD["fallback_seed"])
    yield game
    game.close()


def test_run_feeds_lightmap(run_game):
    run = run_game.stack.top
    for _ in range(3):
        run_game.step_frame(FIXED_DT, [])
    lm = run.lightmap
    assert lm._timed
    assert lm._sight_r == WORLD["fov_tiles"] * TILE and lm._sight_w > 0
    assert not lm.fading
    # Ný hæð: engin dofnun úr gamla ástandinu.
    run.ctx.biome_index = 2
    run.load_floor()
    assert not lm.fading
    # clear_visibility og ný sjónlína: smellur.
    lm.clear_visibility()
    run._last_tile = None
    run._update_sight()
    assert not lm.fading and lm.has_visibility
    # Sunna færð langt (put_player, F5): smellur. Eitt skref: dofnar.
    from solhvorf.scenes import base
    room = next(r for r in run.floor.rooms if r is not run.floor.start_room
                and r.type != "boss")
    base.put_player(run, base.open_tile_center(run, room.center_px(), room))
    assert not lm.fading
    tx, ty = run.floor.tile_at(run.player.pos)
    step = next((tx + dx, ty + dy) for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1))
                if run.floor.is_floor_tile(tx + dx, ty + dy)
                and not run.floor.is_wall(tx + dx, ty + dy))
    run.player.pos = Vector2((step[0] + 0.5) * TILE, (step[1] + 0.5) * TILE)
    run._last_tile = None
    run._update_sight()
    assert lm.fading


def test_logic_unchanged_by_fade(run_game):
    """is_lit og sjónlínan (run.visible, floor.seen) eru óháð dofnuninni."""
    run = run_game.stack.top
    run_game.step_frame(FIXED_DT, [])
    lm = run.lightmap
    vis = set(run.visible)
    assert lm._vis_ref is run.visible
    lm.update(0.001)
    assert set(run.visible) == vis
    assert lm.is_lit(run.player.pos)


def _smoke_trace(steps):
    from solhvorf.game import Game
    from solhvorf.states.run import RunState
    game = Game(headless=True, save_path=None, audio=False)
    log = []
    emit = game.events.emit

    def rec(event, **data):
        log.append(event)
        return emit(event, **data)

    game.events.emit = rec
    assert game.run(smoke_steps=steps) == 0
    run = next((s for s in reversed(game.stack.states) if isinstance(s, RunState)), None)
    pos = None if run is None else (round(run.player.pos.x, 3), round(run.player.pos.y, 3))
    return log, pos


def test_smoke_600_reproducible():
    a = _smoke_trace(600)
    b = _smoke_trace(600)
    assert a == b
    assert a[0]


def test_sight_ring_cache_bounded():
    lm = LightMap()
    for r in range(10, 30):
        lm._ring(r)
    assert len(lm._rings) <= lighting.SIGHT_RING_CACHE_MAX
