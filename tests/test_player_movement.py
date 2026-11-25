"""Hreyfing Sunnu, Dash, veggir og InputManager (kafli 7, 8, 24 og 27)."""

import math

import pygame
import pytest
from pygame.math import Vector2

from solhvorf.combat.collision import circle_hits_wall, move_circle
from solhvorf.config import FIXED_DT, PLAYER, TILE
from solhvorf.core.input import InputManager
from solhvorf.entities.player import Player
from solhvorf.world.floor import T_FLOOR, T_WALL, Floor

W, H = 20, 12


def make_floor():
    f = Floor(W, H)
    f.fill_rect(1, 1, W - 2, H - 2, T_FLOOR)
    return f


def center_of(tx, ty):
    return Vector2(tx * TILE + TILE / 2, ty * TILE + TILE / 2)


def make_player(pos=None):
    f = make_floor()
    return Player(pos if pos is not None else center_of(W // 2, H // 2), f), f


def step(p, n=1):
    for _ in range(n):
        p.update(FIXED_DT)


# ── Ganga ─────────────────────────────────────────
def test_speed_straight_one_second():
    p, _ = make_player(center_of(3, 6))
    start = Vector2(p.pos)
    p.move_input = Vector2(1, 0)
    step(p, 60)
    assert (p.pos - start).length() == pytest.approx(PLAYER["speed"], abs=0.5)


def test_speed_diagonal_one_second_never_faster():
    p, _ = make_player(center_of(4, 3))
    start = Vector2(p.pos)
    p.move_input = Vector2(1, 1)
    for _ in range(60):
        before = Vector2(p.pos)
        p.update(FIXED_DT)
        per_step = (p.pos - before).length() / FIXED_DT
        assert per_step <= PLAYER["speed"] + 1e-6
        assert p.velocity.length() <= PLAYER["speed"] + 1e-6
    assert (p.pos - start).length() == pytest.approx(PLAYER["speed"], abs=0.5)


# ── Dash ──────────────────────────────────────────
def run_dash(p):
    start = Vector2(p.pos)
    assert p.dash()
    steps = 0
    while p.state == "dash":
        p.update(FIXED_DT)
        steps += 1
        assert steps < 100
    return start, steps


def test_dash_distance_with_move_direction():
    p, _ = make_player(center_of(3, 6))
    p.move_input = Vector2(1, 0)
    start = Vector2(p.pos)
    assert p.dash()
    p.move_input = Vector2(0, 0)
    steps = 0
    while p.state == "dash":
        p.update(FIXED_DT)
        steps += 1
    assert (p.pos - start).length() == pytest.approx(PLAYER["dash_distance"], abs=1)
    assert p.pos.x > start.x


def test_dash_ignores_move_input_while_dashing():
    p, _ = make_player(center_of(3, 6))
    p.move_input = Vector2(1, 0)
    start = Vector2(p.pos)
    p.dash()
    p.move_input = Vector2(0, 1)
    step(p)
    assert p.pos.y == pytest.approx(start.y)
    assert p.pos.x > start.x


def test_dash_distance_standing_with_aim():
    p, _ = make_player(center_of(10, 3))
    p.move_input = Vector2(0, 0)
    p.aim = p.pos + Vector2(0, 50)
    start, _ = run_dash(p)
    d = p.pos - start
    assert d.length() == pytest.approx(PLAYER["dash_distance"], abs=1)
    assert d.y > 0 and abs(d.x) < 1e-6


def test_dash_duration():
    p, _ = make_player(center_of(3, 6))
    p.move_input = Vector2(1, 0)
    _, steps = run_dash(p)
    expected = PLAYER["dash_ms"] / (FIXED_DT * 1000)
    assert abs(steps - expected) <= 1


def test_dash_into_wall_stops_at_wall():
    p, f = make_player(center_of(16, 6))
    p.move_input = Vector2(1, 0)
    run_dash(p)
    wall_left = (W - 1) * TILE
    gap = wall_left - (p.pos.x + p.radius)
    assert 0 <= gap < 1
    assert not circle_hits_wall(f.is_wall, p.pos.x, p.pos.y, p.radius)


# ── I-frames og cooldown ──────────────────────────
def test_dash_iframes():
    p, _ = make_player()
    p.move_input = Vector2(1, 0)
    assert not p.invulnerable
    p.dash()
    assert p.invulnerable
    t = 0.0
    while True:
        p.update(FIXED_DT)
        t += FIXED_DT * 1000
        if t < PLAYER["dash_iframes_ms"] - 1e-6:
            assert p.invulnerable, t
        elif t >= PLAYER["dash_iframes_ms"]:
            assert not p.invulnerable, t
        if t > PLAYER["dash_iframes_ms"] + 50:
            break


def test_dash_cooldown_from_start():
    p, _ = make_player(center_of(3, 6))
    p.move_input = Vector2(0, 0)
    p.aim = p.pos + Vector2(1, 0)
    assert p.dash()
    t = 0.0
    while t < PLAYER["dash_cooldown_ms"] - 1e-6:
        assert not p.dash(), t
        p.update(FIXED_DT)
        t += FIXED_DT * 1000
        p.aim = p.pos + Vector2(1, 0)
    assert p.dash()


# ── Veggir ────────────────────────────────────────
def test_walk_into_wall_never_passes():
    p, f = make_player(center_of(17, 6))
    p.move_input = Vector2(1, 0)
    for _ in range(120):
        p.update(FIXED_DT)
        assert not circle_hits_wall(f.is_wall, p.pos.x, p.pos.y, p.radius)
        assert p.pos.x + p.radius <= (W - 1) * TILE + 1e-6
    gap = (W - 1) * TILE - (p.pos.x + p.radius)
    assert 0 <= gap <= 0.01


def test_diagonal_into_wall_slides():
    p, f = make_player(center_of(10, 2))
    p.move_input = Vector2(1, -1)
    start = Vector2(p.pos)
    step(p, 120)
    assert p.pos.y - p.radius == pytest.approx(TILE, abs=0.01)
    assert p.pos.x > start.x + 50
    assert not circle_hits_wall(f.is_wall, p.pos.x, p.pos.y, p.radius)


def test_facing_and_prev_pos():
    p, _ = make_player()
    p.move_input = Vector2(-1, 0)
    step(p)
    assert p.facing == -1
    p.move_input = Vector2(0, 1)
    step(p)
    assert p.facing == -1
    p.move_input = Vector2(1, 0)
    before = Vector2(p.pos)
    step(p)
    assert p.facing == 1
    assert p.prev_pos == before
    assert p.prev_pos is not p.pos


def test_move_circle_big_delta_does_not_tunnel():
    f = Floor(10, 3)
    f.fill_rect(0, 0, 10, 3, T_FLOOR)
    f.fill_rect(5, 0, 1, 3, T_WALL)
    pos = Vector2(2 * TILE, 1.5 * TILE)
    new, hit_x, hit_y = move_circle(f.is_wall, pos, 5, Vector2(200, 0))
    assert hit_x and not hit_y
    assert new.x + 5 <= 5 * TILE + 1e-6
    assert 5 * TILE - (new.x + 5) <= 0.01
    assert not circle_hits_wall(f.is_wall, new.x, new.y, 5)


def test_move_circle_free_move():
    f = make_floor()
    pos = center_of(5, 5)
    new, hx, hy = move_circle(f.is_wall, pos, 5, Vector2(3, -2))
    assert (hx, hy) == (False, False)
    assert new == pos + Vector2(3, -2)


# ── InputManager ──────────────────────────────────
def key(t, name):
    return pygame.event.Event(t, key=pygame.key.key_code(name), mod=0)


def test_input_held_pressed_released():
    im = InputManager()
    im.begin_frame()
    im.process_event(key(pygame.KEYDOWN, "w"))
    assert im.held("move_up") and im.pressed("move_up")
    im.begin_frame()
    assert im.held("move_up") and not im.pressed("move_up")
    im.process_event(key(pygame.KEYUP, "w"))
    assert not im.held("move_up") and im.released("move_up")
    im.begin_frame()
    assert not im.released("move_up")


def test_input_buffer_dash():
    im = InputManager()
    im.begin_frame()
    im.process_event(key(pygame.KEYDOWN, "space"))
    assert im.buffered("dash")
    t = 0.0
    while t + FIXED_DT * 1000 < PLAYER["input_buffer_ms"]:
        im.update(FIXED_DT)
        t += FIXED_DT * 1000
        assert im.buffered("dash"), t
    im.update(FIXED_DT)
    assert not im.buffered("dash")


def test_input_consume():
    im = InputManager()
    im.process_event(key(pygame.KEYDOWN, "q"))
    assert im.buffered("flare")
    im.consume("flare")
    assert not im.buffered("flare")


def test_input_move_vector_diagonal():
    im = InputManager()
    assert im.move_vector() == Vector2(0, 0)
    im.process_event(key(pygame.KEYDOWN, "d"))
    im.process_event(key(pygame.KEYDOWN, "s"))
    v = im.move_vector()
    assert v.length() == pytest.approx(1.0)
    assert v.x > 0 and v.y > 0


def test_input_mouse_buttons():
    im = InputManager()
    im.process_event(pygame.event.Event(pygame.MOUSEBUTTONDOWN, button=1, pos=(10, 20)))
    assert im.held("primary") and im.pressed("primary") and im.buffered("primary")
    im.process_event(pygame.event.Event(pygame.MOUSEBUTTONDOWN, button=3, pos=(10, 20)))
    assert im.held("secondary") and im.buffered("secondary")
    im.process_event(pygame.event.Event(pygame.MOUSEBUTTONUP, button=1, pos=(10, 20)))
    assert not im.held("primary") and im.released("primary")
    assert im.mouse_pos == (10, 20)


def test_input_aim_world():
    im = InputManager()
    im.process_event(pygame.event.Event(pygame.MOUSEMOTION, pos=(640, 360), rel=(0, 0), buttons=(0, 0, 0)))
    assert im.aim_world((100, 50)) == Vector2(420, 230)


def test_input_space_is_dash_and_confirm():
    im = InputManager()
    im.begin_frame()
    im.process_event(key(pygame.KEYDOWN, "space"))
    assert im.pressed("dash") and im.pressed("confirm")
    assert im.held("dash") and im.held("confirm")


def test_input_focus_lost_and_reset():
    im = InputManager()
    im.process_event(key(pygame.KEYDOWN, "a"))
    im.process_event(pygame.event.Event(pygame.WINDOWFOCUSLOST))
    assert not im.held("move_left")
    im.process_event(key(pygame.KEYDOWN, "e"))
    im.process_event(pygame.event.Event(pygame.KEYDOWN, key=pygame.K_LSHIFT, mod=0))
    assert im.shift_held()
    im.reset()
    assert not im.held("interact") and not im.buffered("interact") and not im.shift_held()


def test_input_debug_key():
    im = InputManager()
    im.process_event(key(pygame.KEYDOWN, "f3"))
    assert im.pressed("debug_fps")


# ── Teikning (reykpróf: lög 0, 1 og 4 keyra án villu) ──
def test_renderer_draws_player_after_dash():
    from solhvorf.config import VIEW, WINDOW
    from solhvorf.core.camera import Camera
    from solhvorf.entities.entity import Entity
    from solhvorf.render.assets import AssetFactory
    from solhvorf.render.renderer import Renderer
    from solhvorf.world.biome import Biome

    assets = AssetFactory()
    Entity.assets = assets
    try:
        p, f = make_player(center_of(4, 6))
        assets.floor_surface(f, Biome.get("hraun"))
        p.move_input = Vector2(-1, 0)
        p.dash()
        step(p, 5)
        assert p.afterimages
        cam = Camera(VIEW)
        cam.set_bounds(f.w * TILE, f.h * TILE)
        cam.follow(p.pos)
        cam.snap()
        screen = pygame.Surface(WINDOW)
        r = Renderer(assets)
        r.draw_world(screen, f, [p], cam, 0.5)
        assert r.world.get_size() == VIEW
        ox, oy = cam.offset(0.5)
        sx, sy = round(p.pos.x) - ox, round(p.pos.y) - oy
        # Sunna er teiknuð: punktur rétt fyrir ofan fætur er ekki gólflitur.
        floor_px = r.world.get_at((sx, sy + 20 if sy + 20 < VIEW[1] else sy - 20))
        assert any(r.world.get_at((sx + dx, sy + dy)) != floor_px
                   for dx in range(-6, 7) for dy in range(-10, 5))
    finally:
        Entity.assets = None


# ── Myndavél á alvöru hæð (M2) ───────────────────
def test_camera_never_leaves_80x48_floor():
    from solhvorf.config import VIEW, WORLD
    from solhvorf.core.camera import Camera
    fw, fh = WORLD["floor_w"] * TILE, WORLD["floor_h"] * TILE
    assert (fw, fh) == (1280, 768)
    cam = Camera(VIEW)
    cam.set_bounds(fw, fh)
    targets = [(0, 0), (fw, 0), (0, fh), (fw, fh), (fw / 2, fh / 2),
               (-100, -100), (fw + 100, fh + 100)]
    for t in targets:
        cam.follow(t)
        cam.snap()
        ox, oy = cam.offset()
        assert 0 <= ox <= 1280 - 640
        assert 0 <= oy <= 768 - 360
    cam.follow((0, 0))
    assert cam.offset() == (0, 0)
    cam.follow((fw, fh))
    assert cam.offset() == (640, 408)


# ── Pickup og segull (M3-2) ──────────────────────
from solhvorf.config import TIMING  # noqa: E402
from solhvorf.core.events import EventBus  # noqa: E402
from solhvorf.entities.pickup import Pickup  # noqa: E402


class _Target:
    def __init__(self, pos):
        self.pos = Vector2(pos)
        self.alive = True


def _taken_log(bus):
    log = []
    bus.subscribe("pickup_taken", lambda **d: log.append(d))
    return log


def test_pickup_magnet_pulls_at_240_px_s():
    target = _Target((100, 100))
    pk = Pickup("oil", (100 + 38, 100), 6, target=target)
    last = (pk.pos - target.pos).length()
    step_px = PLAYER["magnet_speed"] * FIXED_DT
    assert step_px == pytest.approx(4.0)
    while pk.alive:
        pk.update(FIXED_DT)
        d = (pk.pos - target.pos).length()
        if not pk.alive:
            break
        assert last - d == pytest.approx(4.0, abs=0.01)
        last = d
    assert last <= PLAYER["pickup_radius"] + 4.0 + 1e-6


def test_pickup_outside_magnet_does_not_move():
    target = _Target((100, 100))
    pk = Pickup("silver", (100 + PLAYER["magnet_radius"] + 1, 100), 3, target=target)
    start = Vector2(pk.pos)
    for _ in range(30):
        pk.update(FIXED_DT)
    assert pk.pos == start and pk.alive


def test_pickup_taken_within_14_px_sends_event():
    bus = EventBus()
    log = _taken_log(bus)
    target = _Target((100, 100))
    pk = Pickup("silver", (100 + PLAYER["pickup_radius"], 100), 5, target=target, bus=bus)
    pk.update(FIXED_DT)
    assert pk.alive is False
    bus.flush()
    assert len(log) == 1
    assert log[0]["kind"] == "silver" and log[0]["amount"] == 5
    assert tuple(log[0]["pos"]) == (114, 100)


def test_pickup_expires_after_10_s_without_event():
    bus = EventBus()
    log = _taken_log(bus)
    target = _Target((500, 500))
    pk = Pickup("heart", (100, 100), 2, target=target, bus=bus)
    assert pk.life_ms == TIMING["pickup_life_ms"] == 10000
    steps = int(round(10.0 / FIXED_DT))
    for _ in range(steps - 1):
        pk.update(FIXED_DT)
    assert pk.alive
    pk.update(FIXED_DT)
    pk.update(FIXED_DT)
    assert not pk.alive
    bus.flush()
    assert log == []


def test_pickup_reset_reuses_object():
    pk = Pickup("oil", (0, 0), 6)
    pk.alive = False
    target = _Target((10, 10))
    pk.reset("silver", (50, 60), 4, target)
    assert pk.alive and pk.kind == "silver" and pk.sprite == "silfur"
    assert pk.pos == Vector2(50, 60) and pk.amount == 4 and pk.target is target
    assert pk.life_ms == TIMING["pickup_life_ms"]


def test_dash_sends_dash_used():
    bus = EventBus()
    log = []
    bus.subscribe("dash_used", lambda **d: log.append(d))
    f = make_floor()
    p = Player(center_of(W // 2, H // 2), f, bus=bus)
    p.move_input = Vector2(1, 0)
    assert p.dash()
    bus.flush()
    assert len(log) == 1 and log[0]["cooldown_ms"] == PLAYER["dash_cooldown_ms"]


def test_player_hp_and_heal():
    p, _ = make_player()
    assert p.hp == p.max_hp == PLAYER["max_hp"] == 6
    p.hp = 3
    assert p.heal(2) == 2 and p.hp == 5
    assert p.heal(5) == 1 and p.hp == 6


# ── Pickups í RunState ───────────────────────────
@pytest.fixture
def run_game():
    from solhvorf.config import WORLD
    from solhvorf.game import Game
    from solhvorf.states.run import RunState
    game = Game(headless=True)
    game.stack.switch(RunState(game), seed=WORLD["fallback_seed"])
    return game


def _frames(game, n):
    for _ in range(n):
        game.step_frame(FIXED_DT, [])


def test_run_spawn_pickups_apply_effects(run_game):
    run = run_game.stack.top
    player = run.player
    player.lantern.drain_mult = 0.0
    player.lantern.oil = 50.0
    pk = run.spawn_pickup("oil", player.pos + Vector2(20, 0), 6)
    assert pk in run.pickups and pk in run.entities and pk.target is player
    _frames(run_game, 5)
    assert player.lantern.oil == 56.0
    assert pk not in run.pickups and pk not in run.entities

    silver = run.ctx.silver
    run.spawn_pickup("silver", player.pos + Vector2(0, 10), 7)
    _frames(run_game, 3)
    assert run.ctx.silver == silver + 7

    player.hp = 4
    run.spawn_pickup("heart", player.pos, 2)
    run.spawn_pickup("heart", player.pos, 2)
    _frames(run_game, 3)
    assert player.hp == player.max_hp == 6


def test_run_pickup_pool_limit(run_game):
    from solhvorf.config import POOLS
    run = run_game.stack.top
    far = run.player.pos + Vector2(200, 0)
    first = run.spawn_pickup("silver", far, 1)
    for _ in range(POOLS["pickups"]):
        run.spawn_pickup("silver", far, 1)
    assert len(run.pickups) == POOLS["pickups"] == 64
    assert first not in run.pickups and not first.alive
    assert first not in run.entities


def test_run_barrel_e_gives_oil(run_game):
    run = run_game.stack.top
    player = run.player
    player.lantern.drain_mult = 0.0
    player.lantern.oil = 40.0
    barrel = run.barrels[0]
    player.pos = Vector2(barrel.pos) + Vector2(10, 0)
    player.prev_pos = Vector2(player.pos)
    run_game.step_frame(FIXED_DT, [pygame.event.Event(
        pygame.KEYDOWN, key=pygame.key.key_code("e"), mod=0, unicode="", scancode=0)])
    assert player.lantern.oil == 70.0
    assert barrel not in run.props and barrel not in run.barrels
    assert barrel not in run.entities
    assert run.particles.count > 0


# ── M4-1: Sunna tekur damage (Actor), i-frames, knockback og dauði ──
class _Rec:
    def __init__(self):
        self.events = []

    def emit(self, event, **data):
        self.events.append((event, data))

    def of(self, name):
        return [d for e, d in self.events if e == name]


class _Src:
    def __init__(self, pos, source_id="draugur"):
        self.pos = Vector2(pos)
        self.source_id = source_id


def _hurt_player():
    bus = _Rec()
    f = make_floor()
    p = Player(center_of(W // 2, H // 2), f, bus=bus)
    return p, bus


def test_take_damage_hp_iframes_knockback_events():
    p, bus = _hurt_player()
    start = Vector2(p.pos)
    src = _Src(start + Vector2(-20, 0))
    assert p.take_damage(1, src)
    assert p.hp == PLAYER["max_hp"] - 1
    assert p.iframes_ms == PLAYER["iframes_ms"] == 800
    assert p.invulnerable
    assert bus.of("player_hit") == [{"amount": 1, "source_id": "draugur"}]
    assert bus.of("hp_changed") == [{"hp": p.hp, "max_hp": p.max_hp}]
    # Knockback 14 px beint frá source á um 100 ms (6 skref).
    step(p, 6)
    moved = p.pos - start
    assert moved.length() == pytest.approx(PLAYER["hurt_knockback_px"], abs=1)
    assert moved.x > 0 and abs(moved.y) < 1e-6
    step(p, 6)
    assert (p.pos - start).length() == pytest.approx(PLAYER["hurt_knockback_px"], abs=1)
    # Annað högg innan i-frames skilar False.
    assert not p.take_damage(1, src)
    assert p.hp == PLAYER["max_hp"] - 1
    assert len(bus.of("player_hit")) == 1


def test_iframes_last_800_ms_after_hit():
    p, _ = _hurt_player()
    assert p.take_damage(1, "lava")
    step(p, 47)                         # 783 ms
    assert not p.take_damage(1, "lava")
    step(p, 1)                          # 800 ms
    assert p.take_damage(1, "lava")
    assert p.hp == PLAYER["max_hp"] - 2


def test_string_source_id_and_no_knockback():
    p, bus = _hurt_player()
    start = Vector2(p.pos)
    assert p.take_damage(1, "lava")
    step(p, 10)
    assert p.pos == start
    assert bus.of("player_hit")[0]["source_id"] == "lava"


def test_no_damage_in_dash_iframes():
    p, bus = _hurt_player()
    p.move_input = Vector2(1, 0)
    assert p.dash()
    step(p, 2)
    assert not p.take_damage(1, _Src(p.pos + Vector2(-10, 0)))
    assert p.hp == PLAYER["max_hp"]
    assert bus.of("player_hit") == []


def test_hurt_blinks_but_dash_iframes_do_not():
    p, _ = _hurt_player()
    p.move_input = Vector2(1, 0)
    p.dash()
    seen = set()
    for _ in range(10):
        step(p)
        seen.add(p.hurt_blink_hidden)
    assert seen == {False}
    for _ in range(60):
        step(p)
    p.move_input = Vector2(0, 0)
    assert p.take_damage(1, "lava")
    seen = set()
    for _ in range(40):
        step(p)
        seen.add(p.hurt_blink_hidden)
    assert seen == {True, False}
    step(p, 60)
    assert not p.hurt_blink_hidden


def test_death_sends_player_died_once_and_stands_still():
    p, bus = _hurt_player()
    p.hp = 1
    assert p.take_damage(2, _Src(p.pos + Vector2(0, -10), "tilberi"))
    assert p.hp == 0
    assert p.dead and p.state == "dead"
    assert bus.of("player_died") == [{"source_id": "tilberi"}]
    p.iframes_ms = 0.0
    assert not p.take_damage(1, "lava")
    assert len(bus.of("player_died")) == 1
    pos = Vector2(p.pos)
    p.move_input = Vector2(1, 1)
    assert not p.dash()
    assert not p.flare()
    step(p, 30)
    assert p.pos == pos
    assert not p.moving


def test_hp_never_below_zero():
    p, _ = _hurt_player()
    assert p.take_damage(99, "lava")
    assert p.hp == 0


def test_knockback_stops_at_wall():
    bus = _Rec()
    f = make_floor()
    # Sunna rétt við vinstri vegginn (x = 16); högg frá hægri ýtir henni að honum.
    p = Player(Vector2(TILE + PLAYER["radius"] + 3, center_of(2, 5).y), f, bus=bus)
    assert p.take_damage(1, _Src(p.pos + Vector2(10, 0)))
    step(p, 12)
    assert p.pos.x == pytest.approx(TILE + PLAYER["radius"], abs=0.01)
    assert not circle_hits_wall(f.is_wall, p.pos.x, p.pos.y, p.radius)


def test_run_player_hit_flash_trauma_particles(run_game):
    from solhvorf.config import FEEL
    from solhvorf.strings import FEEL_KEYS
    run = run_game.stack.top
    player = run.player
    before = run.particles.count
    trauma0 = run.camera.trauma
    assert player.take_damage(1, "lava")
    run_game.step_frame(FIXED_DT, [])
    assert run.fx.flash_alpha() > 0
    assert run.particles.count > before
    assert run.camera.trauma > trauma0
    assert FEEL[FEEL_KEYS["player_hurt"]]["particles"] == "hurt"


def test_run_dead_player_does_not_crash(run_game):
    run = run_game.stack.top
    run.player.hp = 1
    assert run.player.take_damage(1, "lava")
    pos = Vector2(run.player.pos)
    for _ in range(30):
        run_game.step_frame(FIXED_DT, [pygame.event.Event(
            pygame.KEYDOWN, key=pygame.K_SPACE, mod=0, unicode=" ", scancode=0)])
    assert run.player.dead
    assert run.player.pos == pos


def test_run_spawn_projectile_and_release(run_game):
    from solhvorf.config import POOLS
    run = run_game.stack.top
    player = run.player
    shots = [run.spawn_projectile(pos=player.pos + Vector2(30, 0), velocity=(0, 0),
                                  damage=1, owner="enemy", radius=2, max_range=100)
             for _ in range(POOLS["projectiles"])]
    assert all(s is not None for s in shots)
    assert run.projectiles.created == 256
    extra = run.spawn_projectile(pos=player.pos, velocity=(100, 0), damage=1,
                                 owner="player", radius=2, max_range=50)
    assert extra is shots[0]                    # elsta skot óvinar endurnýtt
    assert extra.owner == "player"
    assert run.projectiles.created == 256
    for s in run.projectiles.active:
        s.alive = False
    run_game.step_frame(FIXED_DT, [])
    assert run.projectiles.active == []


# ── Svell (kafli 13, Íshellar): Sunna rennur á T_ICE ───────────────
from solhvorf.world.floor import T_ICE  # noqa: E402


def make_ice_player(pos=None):
    f = Floor(W, H)
    f.fill_rect(1, 1, W - 2, H - 2, T_ICE)
    return Player(pos if pos is not None else center_of(3, 6), f), f


def test_ice_does_not_reach_full_speed_at_once():
    p, _ = make_ice_player()
    p.move_input = Vector2(1, 0)
    step(p, 5)
    assert p.velocity.length() < 0.5 * PLAYER["speed"]
    step(p, 55)
    assert p.velocity.length() > 0.95 * PLAYER["speed"]


def test_ice_acceleration_10_percent_per_60th():
    p, _ = make_ice_player()
    p.move_input = Vector2(1, 0)
    step(p)
    assert p.velocity.length() == pytest.approx(PLAYER["speed"] * PLAYER["ice_accel"])


def test_ice_slides_after_release():
    p, _ = make_ice_player(center_of(2, 6))
    p.move_input = Vector2(1, 0)
    step(p, 60)
    p.move_input = Vector2(0, 0)
    step(p, 10)
    assert p.velocity.length() > 0.2 * PLAYER["speed"]          # rennur áfram
    step(p, 80)
    assert p.velocity.length() < 0.01 * PLAYER["speed"]         # nánast kyrr


def test_ice_independent_of_dt():
    a, _ = make_ice_player()
    b, _ = make_ice_player()
    a.move_input = b.move_input = Vector2(1, 0)
    step(a, 20)
    for _ in range(10):
        b.update(2 * FIXED_DT)
    assert b.ice_vel.length() == pytest.approx(a.ice_vel.length(), rel=1e-6)


def test_normal_floor_stops_same_step():
    p, _ = make_player(center_of(3, 6))
    p.move_input = Vector2(1, 0)
    step(p, 30)
    p.move_input = Vector2(0, 0)
    before = Vector2(p.pos)
    step(p)
    assert p.pos == before and p.velocity.length() == 0


def test_dash_on_ice_is_64_px_then_slides():
    p, _ = make_ice_player()
    p.move_input = Vector2(1, 0)
    start = Vector2(p.pos)
    assert p.dash()
    p.move_input = Vector2(0, 0)
    while p.state == "dash":
        p.update(FIXED_DT)
    assert (p.pos - start).length() == pytest.approx(PLAYER["dash_distance"], abs=1)
    # Gönguhraði í Dash-stefnu (afgangur síðasta skrefsins rennur þegar á svelli).
    assert 0.9 * PLAYER["speed"] < p.ice_vel.x <= PLAYER["speed"]
    assert p.ice_vel.y == 0
    before = Vector2(p.pos)
    step(p)
    assert p.pos.x > before.x                                    # rennur þaðan


def test_wall_stops_on_ice():
    p, _ = make_ice_player(center_of(W - 4, 6))
    p.move_input = Vector2(1, 0)
    step(p, 90)
    assert p.pos.x + p.radius <= (W - 1) * TILE + 1e-6
    assert p.ice_vel.x == 0
    p.move_input = Vector2(0, 0)
    before = Vector2(p.pos)
    step(p, 5)
    assert p.pos == before


def test_leaving_ice_normal_control_at_once():
    f = make_floor()
    f.fill_rect(1, 1, 5, H - 2, T_ICE)                # svell í dálkum 1–5
    p = Player(center_of(5, 6), f)
    p.move_input = Vector2(1, 0)
    step(p, 30)
    assert f.tiles[6][f.tile_at(p.pos)[0]] != T_ICE
    p.move_input = Vector2(0, 0)
    before = Vector2(p.pos)
    step(p)
    assert p.pos == before


def test_player_slow_affects_walk_not_dash():
    p, _ = make_player(center_of(3, 6))
    p.slow(0.2, 1000)
    p.slow(0.1, 1000)
    p.move_input = Vector2(1, 0)
    step(p)
    assert p.velocity.length() == pytest.approx(72)
    start = Vector2(p.pos)
    assert p.dash()
    while p.state == "dash":
        p.update(FIXED_DT)
    assert (p.pos - start).length() == pytest.approx(PLAYER["dash_distance"], abs=1)


def test_player_slow_expires():
    p, _ = make_player(center_of(3, 6))
    p.slow(0.5, 100)
    p.move_input = Vector2(1, 0)
    step(p, 7)
    step(p)
    assert p.velocity.length() == pytest.approx(PLAYER["speed"])


def test_place_resets_slide_and_slow():
    p, f = make_ice_player()
    p.move_input = Vector2(1, 0)
    p.slow(0.5, 10000)
    step(p, 30)
    p.place(center_of(5, 5), f)
    assert p.ice_vel.length() == 0 and p.slows == []



# ── M7-2: staðan "hooked" (mynd 6, Ketkrókur) ─────
class _HookSource:
    alive = True
    dead = False


def _hooked_player():
    p, f = make_player(center_of(8, 6))
    src = _HookSource()
    assert p.hook(src)
    return p, f, src


def test_hook_sets_hooked_and_ignores_move_dash_flare_attack():
    from types import SimpleNamespace
    from solhvorf.combat.weapons import Atgeir
    p, _, src = _hooked_player()
    assert p.state == "hooked" and p.hooked_by is src
    start = Vector2(p.pos)
    p.move_input = Vector2(1, 0)
    step(p, 30)
    assert p.pos == start and p.state == "hooked"
    assert not p.can_dash() and not p.dash()
    assert p.state == "hooked"
    p.lantern.oil = 100.0
    assert not p.can_flare() and not p.flare()
    assert p.lantern.oil == 100.0
    p.begin_attack()
    assert p.state == "hooked"
    weapon = Atgeir(p, SimpleNamespace(collision=None, bus=None, props=[], rng=None))
    p.equip(weapon)
    assert not weapon.primary(pressed=True, held=False, dt=FIXED_DT)
    assert not weapon.secondary(pressed=True, dt=FIXED_DT)


def test_release_hook_roots_400_ms_then_move():
    p, _, _ = _hooked_player()
    p.release_hook(400)
    p.move_input = Vector2(1, 0)
    start = Vector2(p.pos)
    for _ in range(23):
        step(p)
        assert p.state == "hooked" and p.pos == start
    p.move_input = Vector2(0, 0)
    step(p)
    assert p.state == "move" and p.hooked_by is None
    p.move_input = Vector2(1, 0)
    step(p)
    assert p.pos.x > start.x
    assert p.dash()


def test_release_hook_zero_frees_at_once():
    p, _, _ = _hooked_player()
    p.release_hook(400)
    step(p, 3)
    p.release_hook(0)
    assert p.state == "move"


def test_hook_does_nothing_in_iframes_or_dead():
    p, _ = make_player(center_of(8, 6))
    p.iframes_ms = 200.0
    assert not p.hook(_HookSource())
    assert p.state == "move" and p.hooked_by is None
    p, _ = make_player(center_of(8, 6))
    p.take_damage(100)
    assert p.dead
    assert not p.hook(_HookSource())
    assert p.state == "dead"


def test_place_releases_hook():
    p, f, _ = _hooked_player()
    p.place(center_of(4, 4), f)
    assert p.state == "move" and p.hooked_by is None and p.hook_root_ms is None


def test_hooked_player_takes_damage():
    p, _, _ = _hooked_player()
    assert p.take_damage(1, "test")
    assert p.hp == PLAYER["max_hp"] - 1
    assert p.state == "hooked"


def test_death_releases_hook():
    p, _, _ = _hooked_player()
    p.take_damage(100)
    assert p.dead and p.state == "dead" and p.hooked_by is None


def test_hook_released_if_source_gone():
    p, _, src = _hooked_player()
    src.dead = True
    step(p)
    assert p.state == "move"
