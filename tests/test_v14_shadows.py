"""V14 · sléttir skuggar: geo-leiðin er sjálfgefin, skuggar fylgja veggjum og súlum og
könnunarminnið er í pixlum. Rökfræðin (Fov, run.visible, floor.seen, is_lit) er óbreytt."""

import math
import random

import pygame
import pytest
from pygame.math import Vector2

from solhvorf.config import FIXED_DT, TILE, VIEW, WORLD
from solhvorf.render import geo_light, lighting
from solhvorf.render.geo_light import GEO, GeoWalls
from solhvorf.render.lighting import LightMap
from solhvorf.world.floor import Floor, T_FLOOR, T_WALL
from solhvorf.world.fov import Fov

AMBIENT = (74, 66, 98)
HALF = tuple(int(c * 0.5) for c in AMBIENT)
FOV_R = 12
WALL_RECT = (15 * TILE, 2 * TILE, 16 * TILE, 18 * TILE)       # veggurinn í small_floor


def small_floor():
    """30 × 20 tiles; lóðréttur veggur í x = 15 frá y = 2 til 17 (eins og test_light)."""
    f = Floor(30, 20)
    f.fill_rect(1, 1, 28, 18, T_FLOOR)
    f.fill_rect(15, 2, 1, 16, T_WALL)
    return f


def open_floor(w=40, h=30, pillar=None):
    f = Floor(w, h)
    f.fill_rect(1, 1, w - 2, h - 2, T_FLOOR)
    if pillar is not None:
        f.fill_rect(pillar[0], pillar[1], 2, 2, T_WALL)
    return f


def center(tx, ty):
    return ((tx + 0.5) * TILE, (ty + 0.5) * TILE)


def all_tiles(f):
    return {(x, y) for y in range(f.h) for x in range(f.w)}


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


def geo_lightmap(f, eye_tile, seen=None, eye=None, radius=FOV_R, sight=False):
    lm = LightMap()
    visible = Fov.compute(f, eye_tile[0], eye_tile[1], radius)
    lm.set_visibility(f, visible, set(visible) if seen is None else seen)
    e = center(*eye_tile) if eye is None else eye
    if sight:
        lm.set_sight(e, FOV_R * TILE)
    lm.set_eye(e)
    lm.begin(AMBIENT)
    return lm, visible


def seg_hits_rect(ex, ey, x, y, r):
    """Sker strikið (ex, ey) → (x, y) lokaða rétthyrninginn r = (x0, y0, x1, y1)?"""
    x0, y0, x1, y1 = r
    t0, t1 = 0.0, 1.0
    dx, dy = x - ex, y - ey
    for p, q in ((-dx, ex - x0), (dx, x1 - ex), (-dy, ey - y0), (dy, y1 - ey)):
        if p == 0:
            if q < 0:
                return False
        else:
            t = q / p
            if p < 0:
                t0 = max(t0, t)
            else:
                t1 = min(t1, t)
    return t0 <= t1


def rect_dist(x, y, r):
    dx = max(r[0] - x, 0, x - r[2])
    dy = max(r[1] - y, 0, y - r[3])
    return math.hypot(dx, dy)


def ray_dist(x, y, ox, oy, dx, dy):
    """Fjarlægð punkts frá hálflínu sem byrjar í (ox, oy) með stefnu (dx, dy)."""
    n = math.hypot(dx, dy)
    dx, dy = dx / n, dy / n
    t = max(0.0, (x - ox) * dx + (y - oy) * dy)
    return math.hypot(x - ox - t * dx, y - oy - t * dy)


def silhouette(ex, ey, r):
    """Útlínuhorn rétthyrningsins r séð frá auganu (minnsta og stærsta horn)."""
    x0, y0, x1, y1 = r
    cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
    base = math.atan2(cy - ey, cx - ex)

    def ang(c):
        a = math.atan2(c[1] - ey, c[0] - ex) - base
        return (a + math.pi) % (2 * math.pi) - math.pi
    cs = [(x0, y0), (x1, y0), (x0, y1), (x1, y1)]
    return min(cs, key=ang), max(cs, key=ang)


def edge_dist(x, y, eye, r):
    """Fjarlægð punkts frá skuggabrún rétthyrningsins r (geislarnir og veggurinn)."""
    (ax, ay), (bx, by) = silhouette(eye[0], eye[1], r)
    return min(rect_dist(x, y, r),
               ray_dist(x, y, ax, ay, ax - eye[0], ay - eye[1]),
               ray_dist(x, y, bx, by, bx - eye[0], by - eye[1]))


def _new_game():
    from solhvorf.game import Game
    return Game(headless=True, save_path=None, audio=False)


def _run_game(biome=1):
    from solhvorf.states.run import RunState
    game = _new_game()
    game.stack.switch(RunState(game), seed=WORLD["fallback_seed"], biome_index=biome)
    return game, game.stack.top


def all_black(surf):
    w, h = surf.get_size()
    return pygame.mask.from_threshold(surf, (0, 0, 0), (1, 1, 1, 255)).count() == w * h


# ── Sjálfgefna leiðin ────────────────────────────────────────
def test_geo_is_default_everywhere(monkeypatch):
    from solhvorf import scenes
    from solhvorf.game import Game
    from solhvorf.states.run import RunState
    assert lighting.DEFAULT_SHADOWS == "geo"
    assert LightMap().shadow_mode == "geo"
    assert LightMap(shadows="tile").shadow_mode == "tile"
    assert LightMap().last_mode is None
    with pytest.raises(ValueError):
        LightMap(shadows="kubbar")
    modes = []
    real = LightMap.render

    def rec(self, offset):
        out = real(self, offset)
        modes.append(self.last_mode)
        return out
    monkeypatch.setattr(LightMap, "render", rec)

    # Rammi í RunState
    game, run = _run_game()
    try:
        game.step_frame(FIXED_DT, [])
        assert run.lightmap.shadow_mode == "geo" and run.lightmap.last_mode == "geo"
    finally:
        game.close()
    # Senan fight_b1
    scenes.discover()
    game = scenes._new_game()
    try:
        scenes.SCENES["fight_b1"].func(game)
        game.step_frame(FIXED_DT, [])
        run = next(s for s in game.stack.states if isinstance(s, RunState))
        assert run.lightmap.last_mode == "geo"
    finally:
        game.close()
    # --smoke 300
    modes.clear()
    assert Game(headless=True, save_path=None, audio=False).run(smoke_steps=300) == 0
    assert modes and set(modes) == {"geo"}
    # --benchmark (setup_benchmark)
    modes.clear()
    game = Game(headless=True, save_path=None, audio=False)
    try:
        game.run_benchmark(frames=2, warmup=1)
        run = next(s for s in game.stack.states if isinstance(s, RunState))
        assert run.benchmark and run.lightmap.last_mode == "geo"
        assert modes and set(modes) == {"geo"}
    finally:
        game.close()


def test_geo_without_eye_raises():
    f = small_floor()
    lm = LightMap()
    visible = Fov.compute(f, 8, 10, FOV_R)
    lm.set_visibility(f, visible, set(visible))
    lm.begin(AMBIENT)
    with pytest.raises(RuntimeError, match="set_eye"):
        lm.render((0, 0))
    with pytest.raises(RuntimeError, match="shadows='tile'"):
        lm.soft_visibility_inner((0, 0))
    # Án sjónlínu (t.d. baðstofan) þarf ekkert auga; varaleiðin þarf það aldrei.
    bare = LightMap()
    bare.begin(AMBIENT)
    assert px(applied(bare), 40, 40) == AMBIENT and bare.last_mode == "geo"
    tile = LightMap(shadows="tile")
    tile.set_visibility(f, visible, set(visible))
    tile.begin(AMBIENT)
    applied(tile)
    assert tile.last_mode == "tile"


# ── Gildi ────────────────────────────────────────────────────
def test_geo_point_values():
    """Veggur x = 15, auga í (8, 10): óhindraðir punktar ≥ 4 px frá skuggabrún eru
    nákvæmlega ambient; miðja stimplaðs séðs tile hálft ±2; aldrei séð svart."""
    f = small_floor()
    unseen = {(x, y) for x in range(20, 25) for y in range(11, 15)}
    seen = all_tiles(f) - unseen
    eye = center(8, 10)
    lm, visible = geo_lightmap(f, (8, 10), seen=seen)
    assert (20, 5) not in visible and (20, 5) in seen
    s = applied(lm)
    floor_rect = (TILE, TILE, 29 * TILE, 19 * TILE)
    n = 0
    for y in range(TILE + 4, 19 * TILE - 4, 3):
        for x in range(TILE + 4, 29 * TILE - 4, 3):
            cx, cy = x + 0.5, y + 0.5
            if seg_hits_rect(eye[0], eye[1], cx, cy, WALL_RECT):
                continue
            if edge_dist(cx, cy, eye, WALL_RECT) < 4:
                continue
            if min(cx - floor_rect[0], floor_rect[2] - cx, cy - floor_rect[1],
                   floor_rect[3] - cy) < 4:
                continue                    # útveggir hæðarinnar
            assert px(s, x, y) == AMBIENT, (x, y)
            n += 1
    assert n > 3000
    assert close(px(s, *center(20, 5)), HALF)                   # stimplað séð tile
    for dx in (-5, 0, 5):
        for dy in (-5, 0, 5):
            cx, cy = center(22, 12)
            assert px(s, cx + dx, cy + dy) == (0, 0, 0)         # aldrei séð


def test_geo_memory_half_ambient():
    """Svæði sem var lýst frá A og fer í skugga þegar augað færist í B: hálft ±2 (úr
    könnunarminninu í pixlum, ekki stimpluðum tiles)."""
    f = small_floor()
    a, b = (20, 10), (8, 10)
    lm = LightMap()
    vis_a = Fov.compute(f, *a, FOV_R)
    seen = set(vis_a)
    lm.set_visibility(f, vis_a, seen)
    lm.set_eye(center(*a))
    lm.begin(AMBIENT)
    applied(lm)
    vis_b = Fov.compute(f, *b, FOV_R)
    seen |= vis_b
    lm.set_visibility(f, vis_b, seen)
    lm.set_eye(center(*b))
    lm.begin(AMBIENT)
    s = applied(lm)
    n = 0
    for tx in range(18, 27):
        for ty in range(4, 16):
            cx, cy = center(tx, ty)
            if (tx, ty) not in vis_a or (tx, ty) in vis_b:
                continue
            if edge_dist(cx, cy, center(*b), WALL_RECT) < 12:
                continue
            assert lm._geo.value_at(cx, cy, memory=True) == 255
            assert close(px(s, cx, cy), HALF), (tx, ty, px(s, cx, cy))
            n += 1
    assert n >= 20


def test_geo_edge_monotone():
    """Brún súluskugga: einhalla frá ambient niður í hálft (séð), ≥ 3 millistig."""
    f = open_floor(30, 20, pillar=(14, 9))
    rect = (14 * TILE, 9 * TILE, 16 * TILE, 11 * TILE)
    lm, _ = geo_lightmap(f, (8, 14), seen=all_tiles(f))
    eye = center(8, 14)
    s = applied(lm)
    for corner in silhouette(eye[0], eye[1], rect):
        dx, dy = corner[0] - eye[0], corner[1] - eye[1]
        L = math.hypot(dx, dy)
        dx, dy = dx / L, dy / L
        p0 = (corner[0] + 64 * dx, corner[1] + 64 * dy)
        # Hornrétt á geislann, frá skuggahliðinni (miðja súlunnar) yfir á ljóshliðina.
        n = (-dy, dx)
        mid = ((rect[0] + rect[2]) / 2, (rect[1] + rect[3]) / 2)
        if (mid[0] - corner[0]) * n[0] + (mid[1] - corner[1]) * n[1] > 0:
            n = (dy, -dx)
        row = [lum(px(s, p0[0] + t * n[0], p0[1] + t * n[1])) for t in range(-14, 15)]
        assert abs(row[0] - lum(HALF)) <= 3 and row[-1] == lum(AMBIENT), row
        assert all(a <= b for a, b in zip(row, row[1:])), row
        assert len(set(row) - {row[0], row[-1]}) >= 3, row


def test_shadow_turns_with_eye():
    """Augað færist 32 px til hliðar: þyngdarpunktur skuggans bak við 2 × 2 súlu snýst
    ≥ 20° hinum megin."""
    f = open_floor(40, 30, pillar=(19, 13))
    pc = (20 * TILE, 14 * TILE)
    rect = (19 * TILE, 13 * TILE, 21 * TILE, 15 * TILE)

    def centroid(eye):
        lm, _ = geo_lightmap(f, (int(eye[0] // TILE), int(eye[1] // TILE)), eye=eye,
                             radius=30)
        lm.render((pc[0] - VIEW[0] // 2, pc[1] - VIEW[1] // 2))
        sx = sy = n = 0
        for y in range(pc[1] - 120, pc[1] + 121, 2):
            for x in range(pc[0] - 120, pc[0] + 121, 2):
                if math.hypot(x - pc[0], y - pc[1]) > 120 or rect_dist(x, y, rect) < 3:
                    continue
                if lm._geo.value_at(x, y) < 128:
                    sx, sy, n = sx + x, sy + y, n + 1
        assert n > 200
        return math.degrees(math.atan2(sy / n - pc[1], sx / n - pc[0])), sx / n

    a1, x1 = centroid((pc[0], pc[1] + 64))
    a2, x2 = centroid((pc[0] + 32, pc[1] + 64))
    assert abs(a1 + 90) < 3                 # beint upp frá auganu fyrir neðan
    assert x2 < x1                          # augað til hægri: skugginn til vinstri
    assert abs(a2 - a1) >= 20


# ── Þekkt og sýnilegt ────────────────────────────────────────
@pytest.mark.parametrize("biome", [1, 2, 3])
def test_unseen_tiles_black_geo(biome):
    """Pixlar tiles utan séðs ∪ sýnilegs, > 2 px frá brún, eru svartir: geo-leiðin lýsir
    ekkert utan þekkta svæðisins (_soft_known_inner, P30, óbreytt og eins í báðum leiðum,
    er margfaldað á síðast). Þekkta svæðið sjálft nær á stöku stað aðeins lengra en 2 px
    inn í óséð tile (í innhornum þess), eins og í varaleiðinni; þar má pixill vera dimmur
    en aldrei bjartari en hálft ambient."""
    game, run = _run_game(biome)
    try:
        for _ in range(5):
            game.step_frame(FIXED_DT, [])
        run.draw(game.screen, 1.0)
        lm = run.lightmap
        assert lm.last_mode == "geo"
        ox, oy = (int(v) for v in run.camera.offset(1.0))
        known_tiles = run.floor.seen | run.visible
        known, kpos = lm._soft_known_inner(ox, oy)
        half = sum(int(c * 0.5) for c in lm.ambient)
        n = black = 0
        surf = lm.surface
        for sy in range(0, VIEW[1], 2):
            for sx in range(0, VIEW[0], 2):
                wx, wy = sx + ox, sy + oy
                if (wx // TILE, wy // TILE) in known_tiles:
                    continue
                c = surf.get_at((sx, sy))[:3]
                if known.get_at((sx - kpos[0], sy - kpos[1]))[0] == 0:
                    assert c == (0, 0, 0), (wx // TILE, wy // TILE)
                if not (3 <= wx % TILE <= 12 and 3 <= wy % TILE <= 12):
                    continue
                n += 1
                black += c == (0, 0, 0)
                assert sum(c) <= half + 3, (wx // TILE, wy // TILE, c)
        assert n > 100 and black >= 0.97 * n, (black, n)
    finally:
        game.close()


def test_inner_mask_only_on_visible_tiles():
    game, run = _run_game(1)
    try:
        for _ in range(5):
            game.step_frame(FIXED_DT, [])
        run.draw(game.screen, 1.0)
        lm = run.lightmap
        ox, oy = (int(v) for v in run.camera.offset(1.0))
        inner, pos = lm.soft_visibility_inner((ox, oy))
        assert pos == (0, 0) and inner.get_size() == VIEW
        lit = 0
        for sy in range(0, VIEW[1], 2):
            for sx in range(0, VIEW[0], 2):
                if inner.get_at((sx, sy))[:3] != (0, 0, 0):
                    lit += 1
                    tile = ((sx + ox) // TILE, (sy + oy) // TILE)
                    assert tile in run.visible, tile
        assert lit > 1000
        assert lm.soft_visibility_inner((ox, oy))[0] is inner       # úr skyndiminni
    finally:
        game.close()


# ── Klippt ljós ──────────────────────────────────────────────
def test_clipped_geo_cached_and_clipped():
    f = small_floor()
    lm = LightMap()
    seen = all_tiles(f)
    lm.set_visibility(f, seen, seen)
    tiles = frozenset(Fov.compute(f, 13, 10, FOV_R))
    lm.begin((0, 0, 0))
    light = lm.add_light(center(13, 10), 64, (255, 150, 90), kind="brazier", tiles=tiles)
    img = lm._clipped_image_geo(light, 64)
    assert lm._clipped_image_geo(light, 64) is img
    lx, ly = center(13, 10)
    for dx in (-3, 0, 3):
        for dy in (-3, 0, 3):
            bx, by = center(16, 10)
            assert img.get_at((int(bx - lx) + 64 + dx, int(by - ly) + 64 + dy))[:3] == (0, 0, 0)
    assert img.get_at((64, 64))[:3] == lm.radial(64, (255, 150, 90)).get_at((64, 64))[:3]
    # Veggurinn sjálfur (sýnilegt vegg-tile) er lýstur.
    wx, wy = center(15, 10)
    assert img.get_at((int(wx - lx) + 64, int(wy - ly) + 64))[:3] != (0, 0, 0)
    # Nýtt mengi: endurbyggt. Hlið lokast (veggirnir breytast): endurbyggt.
    light2 = lm.add_light(center(13, 10), 64, (255, 150, 90), kind="brazier",
                          tiles=frozenset(set(tiles)))
    img2 = lm._clipped_image_geo(light2, 64)
    assert img2 is not img
    f.blocked.add((11, 10))
    assert lm._clipped_image_geo(light2, 64) is not img2
    # Í render: eldstæði með eigin mengi fer geo-leiðina.
    lm.set_eye(center(8, 10))
    lm.begin(AMBIENT)
    lm.add_light(center(13, 10), 64, (255, 150, 90), kind="brazier", tiles=tiles)
    lm.render((0, 0))
    assert any(e[0] is tiles for e in lm._clipped_geo.values())
    assert not lm._clipped


# ── Samræmi við Fov ──────────────────────────────────────────
def test_mismatch_under_5_percent():
    """3 seeds × 3 biome, 60 staðir hvert: hlutfall Fov-sýnilegra gólf-tiles með miðju
    þar sem geo-maskinn < 128 er < 5 %."""
    from solhvorf.world.generator import FloorGenerator
    total = bad = 0
    for seed in (WORLD["fallback_seed"], 1234, 98765):
        for biome in (1, 2, 3):
            f = FloorGenerator().generate(seed, biome)
            rng = random.Random(seed * 10 + biome)
            spots = [(x, y) for y in range(f.h) for x in range(f.w)
                     if f.is_floor_tile(x, y) and not f.is_wall(x, y)]
            lm = LightMap()
            for tx, ty in rng.sample(spots, 60):
                eye = center(tx, ty)
                visible = Fov.compute(f, tx, ty, FOV_R)
                lm.set_visibility(f, visible, visible, snap=True)
                lm.set_sight(eye, FOV_R * TILE)
                lm.set_eye(eye)
                lm.begin(AMBIENT)
                off = (int(eye[0]) - VIEW[0] // 2, int(eye[1]) - VIEW[1] // 2)
                lm.render(off)
                for vx, vy in visible:
                    if f.is_wall(vx, vy):
                        continue
                    cx, cy = center(vx, vy)
                    if not (0 <= cx - off[0] < VIEW[0] and 0 <= cy - off[1] < VIEW[1]):
                        continue
                    total += 1
                    if lm._geo.value_at(cx, cy) < 128:
                        bad += 1
    assert total > 20000
    assert bad / total < 0.05, (bad, total)


@pytest.mark.slow                   # 2 × 1800 smoke-skref
def test_logic_identical_geo_vs_tile(monkeypatch):
    """Atburðaskrá og lokastaða Sunnu eftir --smoke 1800 eins með báðum leiðum."""
    from solhvorf.game import Game
    from solhvorf.states.run import RunState

    def trace(mode):
        monkeypatch.setattr(lighting, "DEFAULT_SHADOWS", mode)
        game = Game(headless=True, save_path=None, audio=False)
        log = []
        emit = game.events.emit

        def rec(event, **data):
            log.append(event)
            return emit(event, **data)
        game.events.emit = rec
        assert game.run(smoke_steps=1800) == 0
        run = next((s for s in reversed(game.stack.states) if isinstance(s, RunState)), None)
        pos = None if run is None else (round(run.player.pos.x, 3), round(run.player.pos.y, 3))
        last = None if run is None else run.lightmap.shadow_mode
        return log, pos, last

    geo = trace("geo")
    tile = trace("tile")
    assert geo[2] in ("geo", None) and tile[2] in ("tile", None)
    assert geo[0] and geo[:2] == tile[:2]


# ── Minnið og breytingar ─────────────────────────────────────
def test_memory_cleared_on_new_floor():
    game, run = _run_game(1)
    try:
        for _ in range(5):
            game.step_frame(FIXED_DT, [])
        lm = run.lightmap
        mem = lm._geo.memory.surface
        assert not all_black(mem)
        run.ctx.biome_index = 2
        run.load_floor()
        assert lm._geo.floor is run.floor
        assert all_black(lm._geo.memory.surface)
        game.step_frame(FIXED_DT, [])
        assert not all_black(lm._geo.memory.surface)
        lm.clear_visibility()
        assert all_black(lm._geo.memory.surface)
    finally:
        game.close()


def test_geo_door_open_and_teleport():
    """Tvíburi P30-prófanna um dofnun og smell fyrir geo: hlið opnast → skugginn horfinn
    strax; Sunna flutt 200 px → maskinn frá nýja auganu strax; snap=True → engin
    millistig; minnið óbreytt milli ramma án nýrrar sýnar; clear_visibility tæmir það."""
    f = small_floor()
    f.fill_rect(15, 9, 1, 2, T_FLOOR)               # op í veggnum ...
    f.blocked.update({(15, 9), (15, 10)})           # ... lokað með hliði
    lm = LightMap()
    lm.update(0.0)                                  # leikurinn færir tímann fram
    a = (8, 10)
    vis = Fov.compute(f, *a, FOV_R)
    seen = set(vis)
    lm.set_visibility(f, vis, seen)
    lm.set_eye(center(*a))
    lm.begin(AMBIENT)
    beyond = center(18, 10)
    assert px(applied(lm), *beyond) == (0, 0, 0)
    # Hliðið opnast: sjónlínan endurreiknuð (eins og _gates_changed) og skugginn horfinn
    # í næsta ramma, þótt tile-maskarnir séu að dofna.
    f.blocked.clear()
    vis = Fov.compute(f, *a, FOV_R)
    seen |= vis
    lm.set_visibility(f, vis, seen)
    assert lm.fading
    lm.begin(AMBIENT)
    assert px(applied(lm), *beyond) == AMBIENT
    # Minnið óbreytt milli ramma án nýrrar sýnar (líka þótt myndavélin hreyfist lítið).
    mem = lm._geo.memory.surface
    before = pygame.image.tobytes(mem, "RGB")
    applied(lm)
    applied(lm, (3, -2))
    assert pygame.image.tobytes(mem, "RGB") == before
    # Sunna flutt 200 px (snap): maskinn frá nýja auganu strax, eins og í nýju LightMap.
    eye_b = (center(*a)[0] + 200, center(*a)[1])
    b = (int(eye_b[0] // TILE), int(eye_b[1] // TILE))
    vis_b = Fov.compute(f, *b, FOV_R)
    seen |= vis_b
    lm.set_visibility(f, vis_b, seen, snap=True)
    lm.set_eye(eye_b)
    lm.begin(AMBIENT)
    applied(lm)
    fresh = LightMap()
    fresh.set_visibility(f, vis_b, set(vis_b))
    fresh.set_eye(eye_b)
    fresh.begin(AMBIENT)
    applied(fresh)
    assert lm._geo.anchor == fresh._geo.anchor
    assert pygame.image.tobytes(lm._geo.vis_full, "RGB") == \
        pygame.image.tobytes(fresh._geo.vis_full, "RGB")
    # Það sem var lýst frá fyrra auganu og er nú á bak við vegginn: hálft (minnið).
    assert close(px(applied(lm), *center(4, 4)), HALF)
    lm.clear_visibility()
    assert all_black(lm._geo.memory.surface)


# ── Veggir ───────────────────────────────────────────────────
def test_walls_merged_and_rebuilt_on_blocked():
    f = small_floor()
    walls = GeoWalls.build(f)
    left = [ln for ln in walls.lines[geo_light.LEFT] if ln[0] == 15 * TILE]
    right = [ln for ln in walls.lines[geo_light.RIGHT] if ln[0] == 16 * TILE]
    # Hliðar veggsins eru ein lína hvor (16 tiles sameinuð), endarnir úthorn.
    assert [ln[1:3] for ln in left] == [(2 * TILE, 18 * TILE)]
    assert [ln[1:3] for ln in right] == [(2 * TILE, 18 * TILE)]
    assert left[0][3:] == (False, False)
    # Innhorn: efri útveggurinn mætir vinstri útveggnum.
    top = [ln for ln in walls.lines[geo_light.DOWN] if ln[0] == TILE]
    assert top and top[0][1] == TILE and top[0][3] is True
    assert walls.count() == 4 + 4               # útveggir (4) og fjórar hliðar veggsins
    # LightMap byggir línurnar aftur þegar floor.blocked breytist.
    lm, _ = geo_lightmap(f, (8, 10))
    lm.render((0, 0))
    first = lm._geo.walls
    lm.render((0, 0))
    assert lm._geo.walls is first
    f.blocked.add((5, 5))
    lm.render((0, 0))
    assert lm._geo.walls is not first and lm._geo.walls.blocked == frozenset({(5, 5)})


def test_geo_constants_and_scenes():
    assert GEO == {"shadow_res": 2, "penumbra_px": 4, "wall_inset_px": 2}
    from solhvorf import scenes
    scenes.discover()
    for name in ("v14_pillar_walk_strip", "v14_tile_fight_b2", "v14_tile_soft_brazier"):
        assert name in scenes.SCENES
