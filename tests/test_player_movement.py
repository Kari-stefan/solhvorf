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
