"""LightMap: is_lit, apply, geislamyndir (kafli 8, 15 og 27)."""

import pygame
import pytest

from solhvorf.config import LAMP, TILE, VIEW
from solhvorf.render.lighting import LightMap, falloff
from solhvorf.world.floor import Floor, T_FLOOR, T_WALL
from solhvorf.world.fov import Fov

AMBIENT = (74, 66, 98)
FOV_R = 12


def small_floor():
    """30 × 20 tiles; lóðréttur veggur í x = 15 frá y = 2 til 17."""
    f = Floor(30, 20)
    f.fill_rect(1, 1, 28, 18, T_FLOOR)
    f.fill_rect(15, 2, 1, 16, T_WALL)
    return f


def center(tx, ty):
    return ((tx + 0.5) * TILE, (ty + 0.5) * TILE)


def white_surface():
    s = pygame.Surface(VIEW)
    s.fill((255, 255, 255))
    return s


# ── is_lit ───────────────────────────────────────
def test_is_lit_radius_and_wall():
    f = small_floor()
    lm = LightMap()
    lm.begin(AMBIENT)
    src = (12, 10)
    tiles = frozenset(Fov.compute(f, *src, FOV_R))
    lm.add_light(center(*src), 64, LAMP["color"], kind="lamp", tiles=tiles)
    assert lm.is_lit(center(13, 10))                    # innan radíuss, í sjónlínu
    assert lm.is_lit(center(*src))
    assert not lm.is_lit(center(3, 10))                 # utan radíuss (144 px)
    behind = center(17, 10)                             # 80 px... á bak við vegg
    lm2 = LightMap()
    lm2.begin(AMBIENT)
    lm2.add_light(center(*src), 100, LAMP["color"], tiles=tiles)
    assert (17, 10) not in tiles
    assert not lm2.is_lit(behind)                       # innan radíuss en á bak við vegg
    assert lm2.is_lit(center(9, 10))


def test_no_lights_means_nothing_lit():
    lm = LightMap()
    lm.begin(AMBIENT)
    assert not lm.is_lit((100, 100))
    lm.add_light((100, 100), 50, LAMP["color"])
    assert lm.is_lit((100, 100))
    lm.begin(AMBIENT)                                   # nýr listi: ljósið horfið
    assert not lm.is_lit((100, 100))


def test_crack_light_does_not_count():
    lm = LightMap()
    lm.begin(AMBIENT)
    lm.add_light((100, 100), 20, (150, 70, 20), kind="crack")
    assert not lm.is_lit((100, 100))
    assert lm.is_lit((100, 100), kinds=("crack",))


def test_tiles_none_does_not_limit():
    f = small_floor()
    lm = LightMap()
    lm.begin(AMBIENT)
    lm.add_light(center(14, 10), 64, LAMP["color"], kind="brazier", tiles=None)
    assert lm.is_lit(center(16, 10))                    # hinum megin veggjar


# ── Geislamyndir ─────────────────────────────────
def test_falloff_shape():
    assert falloff(0, 50) == 1.0
    assert falloff(50, 50) == 0.0
    assert falloff(60, 50) == 0.0
    assert falloff(10, 50) > falloff(40, 50) > 0


def test_radial_center_brighter_than_edge_and_cached():
    lm = LightMap()
    img = lm.radial(40, LAMP["color"])
    assert img.get_size() == (80, 80)
    c = img.get_at((40, 40))[:3]
    edge = img.get_at((40 + 36, 40))[:3]
    assert sum(c) > sum(edge)
    assert c[0] > 200
    for corner in ((0, 0), (79, 0), (0, 79), (79, 79), (6, 6)):
        assert img.get_at(corner)[:3] == (0, 0, 0)       # utan radíuss bætist ekkert við
    assert lm.radial(40, LAMP["color"]) is img
    assert lm.radial(40.2, LAMP["color"]) is img
    assert lm.radial(41, LAMP["color"]) is not img


def test_clipped_light_is_cached_and_clipped():
    f = small_floor()
    lm = LightMap()
    seen = {(x, y) for x in range(f.w) for y in range(f.h)}
    lm.set_visibility(f, seen, seen)
    tiles = frozenset(Fov.compute(f, 13, 10, FOV_R))
    lm.begin((0, 0, 0))
    light = lm.add_light(center(13, 10), 64, (255, 150, 90), kind="brazier", tiles=tiles)
    img = lm._clipped_image(light, 64)
    assert lm._clipped_image(light, 64) is img
    # Tile (16, 10) er á bak við vegginn: svart í klipptu myndinni.
    lx, ly = center(13, 10)
    bx, by = center(16, 10)
    assert img.get_at((int(bx - lx) + 64, int(by - ly) + 64))[:3] == (0, 0, 0)
    assert img.get_at((64, 64))[:3] != (0, 0, 0)
    # Nýtt mengi: endurbyggt.
    light2 = lm.add_light(center(13, 10), 64, (255, 150, 90), kind="brazier",
                          tiles=frozenset(set(tiles)))
    assert lm._clipped_image(light2, 64) is not img


# ── apply ────────────────────────────────────────
def _setup(f, src, radius=64):
    lm = LightMap()
    visible = Fov.compute(f, *src, FOV_R)
    seen = set(visible)
    lm.set_visibility(f, visible, seen)
    lm.set_eye(center(*src))
    lm.begin(AMBIENT)
    lm.add_light(center(*src), radius, LAMP["color"], kind="lamp", tiles=visible)
    return lm, visible, seen


def test_apply_light_brighter_near_source():
    f = small_floor()
    src = (8, 10)
    lm, _, _ = _setup(f, src, radius=48)
    s = white_surface()
    lm.apply(s, (0, 0))
    near = s.get_at((int(center(*src)[0]), int(center(*src)[1])))[:3]
    far = s.get_at((int(center(2, 10)[0]), int(center(2, 10)[1])))[:3]
    assert sum(near) > sum(far)
    assert far == AMBIENT                               # í sjónlínu, utan ljóss: ambient


def test_apply_seen_half_ambient_unseen_black():
    f = small_floor()
    src = (8, 10)
    lm = LightMap()
    visible = Fov.compute(f, *src, FOV_R)
    seen = set(visible) | {(20, 5)}
    assert (20, 5) not in visible
    lm.set_visibility(f, visible, seen)
    lm.set_eye(center(*src))
    lm.begin(AMBIENT)
    lm.add_light(center(*src), 64, LAMP["color"], tiles=visible)
    s = white_surface()
    lm.apply(s, (0, 0))
    half = tuple(c // 2 for c in AMBIENT)
    got = s.get_at((int(center(20, 5)[0]), int(center(20, 5)[1])))[:3]
    assert all(abs(a - b) <= 2 for a, b in zip(got, half))
    unseen = s.get_at((int(center(22, 12)[0]), int(center(22, 12)[1])))[:3]
    assert (22, 12) not in seen
    assert unseen == (0, 0, 0)


def test_light_outside_player_sight_not_seen():
    f = small_floor()
    src = (8, 10)
    lm = LightMap()
    visible = Fov.compute(f, *src, FOV_R)
    seen = set(visible) | {(22, 10)}
    lm.set_visibility(f, visible, seen)
    lm.set_eye(center(*src))
    lm.begin(AMBIENT)
    lm.add_light(center(22, 10), 40, (255, 150, 90), kind="brazier", tiles=None)
    s = white_surface()
    lm.apply(s, (0, 0))
    half = tuple(c // 2 for c in AMBIENT)
    got = s.get_at((int(center(22, 10)[0]), int(center(22, 10)[1])))[:3]
    assert all(abs(a - b) <= 2 for a, b in zip(got, half))
    dark = s.get_at((int(center(23, 10)[0]), int(center(23, 10)[1])))[:3]
    assert dark == (0, 0, 0)


@pytest.mark.parametrize("offset", [(-200, -150), (5000, 5000), (-7, 13), (300, -40)])
def test_apply_offsets_outside_floor(offset):
    f = small_floor()
    lm, _, _ = _setup(f, (8, 10))
    s = white_surface()
    lm.apply(s, offset)
    if offset == (5000, 5000):
        assert s.get_at((10, 10))[:3] == (0, 0, 0)


def test_apply_without_visibility_has_ambient_everywhere():
    lm = LightMap()
    lm.begin(AMBIENT)
    s = white_surface()
    lm.apply(s, (0, 0))
    assert s.get_at((5, 5))[:3] == AMBIENT
    lm.set_visibility(small_floor(), {(1, 1)}, {(1, 1)})
    lm.clear_visibility()
    assert not lm.has_visibility


# ── Brazier (M3-2) ───────────────────────────────
from pygame.math import Vector2  # noqa: E402

from solhvorf.config import FIXED_DT, WORLD  # noqa: E402
from solhvorf.core.events import EventBus  # noqa: E402
from solhvorf.entities.props import BRAZIER_GROW_MS, Brazier  # noqa: E402


def _brazier_lights(braziers):
    lm = LightMap()
    lm.begin(AMBIENT)
    for b in braziers:
        if b.lit and b.light_radius > 0:
            lm.add_light(b.pos, b.light_radius, LAMP["brazier_color"],
                         kind="brazier", tiles=b.light_tiles)
    return lm


def _step(entity, ms):
    for _ in range(int(round(ms / (FIXED_DT * 1000)))):
        entity.update(FIXED_DT)


class _Lamp:
    def __init__(self, oil):
        from solhvorf.entities.lantern import Lantern
        self.lantern = Lantern()
        self.lantern.oil = float(oil)


def test_brazier_lights_only_in_sight_after_ignite():
    f = small_floor()
    b = Brazier(center(13, 10), f)
    assert not b.lit and b.light_radius == 0
    near, behind = center(13, 8), center(16, 10)        # 32 px og 48 px frá eldstæðinu
    assert not _brazier_lights([b]).is_lit(near)
    b.ignite()
    _step(b, BRAZIER_GROW_MS)
    lm = _brazier_lights([b])
    assert b.light_radius == LAMP["brazier_radius"] == 64
    assert lm.is_lit(near)
    assert lm.is_lit(center(10, 10))
    assert (16, 10) not in b.light_tiles
    assert not lm.is_lit(behind)                        # innan 64 px en á bak við vegg
    assert not lm.is_lit(center(13, 15))                # 80 px: utan radíuss
    b.snuff()
    assert not b.lit and b.light_radius == 0
    assert not _brazier_lights([b]).is_lit(near)


def test_brazier_light_grows_over_300_ms():
    f = small_floor()
    b = Brazier(center(5, 5), f)
    b.ignite()
    assert b.light_radius == 0
    _step(b, BRAZIER_GROW_MS / 2)
    assert b.light_radius == pytest.approx(32, abs=1.5)
    _step(b, BRAZIER_GROW_MS / 2)
    assert b.light_radius == 64
    _step(b, 500)
    assert b.light_radius == 64


def test_brazier_light_tiles_radius_and_identity():
    f = small_floor()
    b = Brazier(center(5, 10), f)
    b.ignite()
    tiles = b.light_tiles
    assert isinstance(tiles, frozenset)
    assert tiles == frozenset(Fov.compute(f, 5, 10, Brazier.sight_tiles()))
    assert Brazier.sight_tiles() == 5                   # ceil(64 / 16) + 1
    assert (5, 7) in tiles
    f.blocked.add((5, 9))                               # lokað hlið beint fyrir ofan
    b.refresh_sight()
    assert b.light_tiles is not tiles                   # nýr hlutur (LightMap ber saman með is)
    assert (5, 7) not in b.light_tiles                  # á bak við lokaða hliðið


def test_brazier_interact_costs_10_and_events():
    f = small_floor()
    bus = EventBus()
    log = []
    bus.subscribe("brazier_changed", lambda **d: log.append(d))
    b = Brazier(center(5, 5), f, bus=bus)
    assert b.prompt_key == "brazier"
    poor = _Lamp(9.5)
    b.interact(poor)
    assert not b.lit and poor.lantern.oil == 9.5
    rich = _Lamp(50)
    b.interact(rich)
    assert b.lit and rich.lantern.oil == 40
    assert b.prompt_key is None
    b.interact(rich)                                    # logar þegar: ekkert dregið
    assert rich.lantern.oil == 40
    bus.flush()
    assert len(log) == 1 and log[0]["lit"] is True
    assert tuple(log[0]["pos"]) == center(5, 5)
    b.snuff()
    bus.flush()
    assert log[-1]["lit"] is False and len(log) == 2


def test_brazier_created_lit_is_full_and_silent():
    f = small_floor()
    bus = EventBus()
    log = []
    bus.subscribe("brazier_changed", lambda **d: log.append(d))
    b = Brazier(center(5, 5), f, bus=bus, lit=True)
    assert b.lit and b.light_radius == 64 and b.light_tiles
    bus.flush()
    assert log == []


# ── Eldstæði í RunState ──────────────────────────
@pytest.fixture
def run_game():
    from solhvorf.game import Game
    from solhvorf.states.run import RunState
    game = Game(headless=True)
    game.stack.switch(RunState(game), seed=WORLD["fallback_seed"])
    return game


def test_run_braziers_and_barrels_per_floor(run_game):
    from solhvorf.entities.props import Barrel
    run = run_game.stack.top
    floor = run.floor
    braziers = [p for p in run.props if isinstance(p, Brazier)]
    barrels = [p for p in run.props if isinstance(p, Barrel)]
    assert len(braziers) == sum(len(r.braziers) for r in floor.rooms) == len(run.braziers)
    assert len(barrels) == len(floor.barrels) == len(run.barrels)
    assert all(b in run.entities for b in braziers + barrels)
    start = floor.start_room
    assert start.braziers
    for b in braziers:
        assert b.lit == (floor.room_at(b.pos) is start)

    run.ctx.biome_index = 3
    run.load_floor()
    assert run.ctx.biome.prelit is False
    assert run.braziers and not any(b.lit for b in run.braziers)
    assert len(run.braziers) == sum(len(r.braziers) for r in run.floor.rooms)


def test_run_all_lit_braziers_count_for_is_lit(run_game):
    run = run_game.stack.top
    far = [b for b in run.braziers if not b.lit][-1]
    far.ignite()
    for _ in range(30):
        run_game.step_frame(FIXED_DT, [])
    run._collect_lights()                       # sami listi og update byggir
    assert run.lightmap.is_lit(far.pos)
    far.snuff()
    run._collect_lights()
    assert not run.lightmap.is_lit(far.pos)


def test_run_lit_brazier_pixel_brighter_than_unlit(run_game):
    from solhvorf.config import SCALE
    run = run_game.stack.top
    b = [b for b in run.braziers if b.lit][0]
    run.player.lantern.light_mult = 0.0         # lampinn lýsir (nánast) ekkert: Sunna „fjarri“
    run.player.lantern.drain_mult = 0.0
    pos = (b.pos.x, b.pos.y + TILE)             # gólfið beint fyrir neðan eldstæðið
    assert run.floor.tile_at(Vector2(pos)) in run.visible

    def brightness():
        run_game.step_frame(FIXED_DT, [])
        ox, oy = run.camera.offset(1.0)
        sx, sy = int((pos[0] - ox) * SCALE), int((pos[1] - oy) * SCALE)
        return sum(run_game.screen.get_at((sx, sy))[:3])

    lit = brightness()
    b.snuff()
    run.particles.clear()
    dark = brightness()
    assert lit > dark + 30
    b.ignite()
    for _ in range(20):
        run_game.step_frame(FIXED_DT, [])
    assert brightness() > dark + 30


# ── Skyndiminni: Blossi sem dofnar (M3-3) ────────
def test_flare_fade_bounded_base_cache(run_game):
    from solhvorf.config import FIXED_DT, FLARE
    run = run_game.stack.top
    lamp = run.player.lantern
    lamp.drain_mult = 0.0
    counts = []
    steps = int(FLARE["cooldown_ms"] / 1000.0 / FIXED_DT) + 2
    for _ in range(5):
        lamp.oil = 100.0
        run.player.flare_cooldown_ms = 0.0
        assert run.player.flare()
        for _ in range(steps):          # Blossinn dofnar til enda (400 ms) og cooldown líður
            run_game.step_frame(FIXED_DT, [])
        assert run.flares == []
        counts.append(len(run.lightmap._bases))
    assert max(counts) <= 16
    assert counts[1] == counts[4]
