# tests/test_p09_camera.py: myndavél og þungi (áfangi 2, P09): framsýn og bakslag
import types

import pygame
import pytest
from pygame.math import Vector2

from solhvorf import addons
from solhvorf.addons import camfeel
from solhvorf.addons.camfeel import CamFeelAddon, look_target
from solhvorf.config import FIXED_DT, SCALE, VIEW, WORLD
from solhvorf.core import camera as camera_mod
from solhvorf.core.camera import LOOK_MAX_PX, Camera

WORLD_W, WORLD_H = 3000, 2000
CENTER = Vector2(1500, 1000)


@pytest.fixture(autouse=True)
def _reset_select():
    addons.select(None)
    yield
    addons.select(None)


def big_camera(target=CENTER):
    cam = Camera()
    cam.set_bounds(WORLD_W, WORLD_H)
    cam.follow(target)
    cam.snap()
    return cam


def base_offset(cam):
    """offset() eins og hún var fyrir P09 (án framsýnar og bakslags)."""
    sx, sy = cam.shake()
    return int(round(cam.pos.x + sx)), int(round(cam.pos.y + sy))


def settle(cam, look, steps):
    out = []
    for _ in range(steps):
        cam.set_look(look)
        cam.update(FIXED_DT)
        cam.follow(CENTER)
        out.append(cam.offset())
    return out


# ── Sjálfgildi ────────────────────────────────────
def test_defaults_offset_unchanged():
    cam = big_camera()
    assert cam.look == Vector2(0, 0) and cam.kick_vec == Vector2(0, 0)
    for i in range(40):
        if i == 5:
            cam.add_trauma(0.8)
        cam.update(FIXED_DT)
        cam.follow(CENTER + Vector2(i * 3, -i))
        assert cam.offset() == base_offset(cam)
        assert cam.offset(0.5) == cam.offset(0.5)


def test_defaults_outside_bounds_pos_not_clamped():
    """Staða sem leikur eða próf setur beint helst óklemmd þegar framsýnin er 0."""
    cam = Camera()
    cam.pos = Vector2(-50, 9999)
    cam.prev_pos = Vector2(cam.pos)
    assert cam.offset() == (-50, 9999)


# ── Framsýn ───────────────────────────────────────
def test_look_ahead_settles_right_within_limit_and_stays():
    cam = big_camera()
    base = cam.offset()
    target = look_target(CENTER + Vector2(200, 0), CENTER)
    offs = settle(cam, target, 60)                    # 1 s
    dx = offs[-1][0] - base[0]
    assert 0 < dx <= LOOK_MAX_PX
    assert offs[-1][1] == base[1]
    more = settle(cam, target, 30)
    assert len(set(more)) == 1 and more[0] == offs[-1]


def test_look_ahead_is_smooth():
    cam = big_camera()
    offs = settle(cam, look_target(CENTER + Vector2(200, 0), CENTER), 60)
    steps = [b[0] - a[0] for a, b in zip(offs, offs[1:])]
    assert all(0 <= s <= 3 for s in steps)          # ekkert stökk
    assert offs[0][0] - cam.pos.x < LOOK_MAX_PX - 5  # byrjar ekki strax á markinu


def test_look_zero_when_aim_on_player():
    cam = big_camera()
    base = cam.offset()
    offs = settle(cam, look_target(CENTER, CENTER), 60)
    assert set(offs) == {base}
    assert look_target(CENTER, CENTER) == Vector2(0, 0)


def test_look_starts_at_zero_after_snap():
    cam = big_camera()
    settle(cam, look_target(CENTER + Vector2(200, 0), CENTER), 60)
    assert cam.look.x > 0
    cam.follow(CENTER + Vector2(-400, 100))
    cam.snap()
    assert cam.look == Vector2(0, 0)
    assert cam.offset() == (int(round(cam.pos.x)), int(round(cam.pos.y)))


def test_no_look_when_locked():
    cam = big_camera()
    rect = (1000, 800, 1200, 600)          # stærra en skjárinn: klemmun ein hindrar ekki
    cam.lock(rect)
    cam.follow(CENTER)
    cam.snap()
    base = cam.offset()
    offs = settle(cam, look_target(CENTER + Vector2(200, 120), CENTER), 60)
    assert set(offs) == {base}


def test_no_look_when_area_smaller_than_view():
    cam = Camera()
    cam.set_bounds(VIEW[0] - 40, VIEW[1] - 40)
    cam.follow((300, 160))
    cam.snap()
    base = cam.offset()
    for _ in range(60):
        cam.set_look((24, 24))
        cam.update(FIXED_DT)
        assert cam.offset() == base


def test_look_clamped_to_world_bounds():
    cam = Camera()
    cam.set_bounds(WORLD_W, WORLD_H)
    for corner, look in (((WORLD_W - 5, WORLD_H - 5), (24, 24)), ((3, 3), (-24, -24)),
                         ((WORLD_W - 5, 4), (24, -24))):
        cam.follow(corner)
        cam.snap()
        for _ in range(90):
            cam.set_look(look)
            cam.update(FIXED_DT)
            ox, oy = cam.offset()
            assert 0 <= ox <= WORLD_W - VIEW[0]
            assert 0 <= oy <= WORLD_H - VIEW[1]


def test_look_max_clamped():
    cam = big_camera()
    settle(cam, look_target(CENTER + Vector2(5000, 5000), CENTER), 120)
    assert cam.look.length() == pytest.approx(LOOK_MAX_PX, abs=1e-6)


# ── Bakslag ───────────────────────────────────────
def test_kick_shifts_and_is_gone_within_300ms():
    cam = big_camera()
    base = cam.offset()
    cam.kick((4, 0))
    assert cam.offset()[0] - base[0] == 4
    cam.update(FIXED_DT)
    first = cam.offset()[0] - base[0]
    assert 0 < first < 4
    for _ in range(18):                    # 300 ms
        cam.update(FIXED_DT)
    assert cam.kick_vec == Vector2(0, 0)
    assert cam.offset() == base


def test_kicks_do_not_stack_past_largest():
    cam = big_camera()
    for _ in range(5):
        cam.kick((3, 0))
    assert cam.kick_vec.length() == pytest.approx(3.0)
    cam.kick((100, 0))
    assert cam.kick_vec.length() <= camera_mod.KICK_MAX_PX + 1e-9


def test_shake_scale_zero_removes_kick_and_shake_but_keeps_look():
    cam = big_camera()
    cam.shake_scale = 0.0
    base = cam.offset()
    cam.add_trauma(1.0)
    cam.kick((5, -5))
    assert cam.offset() == base
    offs = settle(cam, look_target(CENTER + Vector2(200, 0), CENTER), 60)
    assert offs[-1][0] > base[0]           # framsýnin helst
    cam.kick((5, 5))
    cam.add_trauma(1.0)
    look_only = (int(round(cam.pos.x + cam.look.x)), int(round(cam.pos.y + cam.look.y)))
    assert cam.offset() == look_only


def test_shake_scale_scales_kick():
    cam = big_camera()
    cam.shake_scale = 0.5
    base = cam.offset()
    cam.kick((4, 0))
    assert cam.offset()[0] - base[0] == 2


def test_reproducible_offsets():
    def run_once():
        cam = big_camera()
        out = []
        for i in range(120):
            if i % 17 == 3:
                cam.kick((3, -2))
            if i == 40:
                cam.add_trauma(0.6)
            aim = CENTER + Vector2(200 if i < 60 else -150, 80 if i % 50 < 25 else -40)
            cam.set_look(look_target(aim, CENTER))
            cam.update(FIXED_DT)
            cam.follow(CENTER)
            out.append((cam.offset(), cam.offset(0.37)))
        return out
    assert run_once() == run_once()


# ── Viðbótin í RunState ───────────────────────────
def make_game():
    from solhvorf.game import Game
    return Game(headless=True, save_path=None, audio=False)


def start_run(classes=(CamFeelAddon,), **kwargs):
    from solhvorf.states.run import RunState
    game = make_game()
    kwargs.setdefault("seed", WORLD["fallback_seed"])
    game.stack.switch(RunState(game), addon_classes=list(classes), **kwargs)
    return game, game.stack.top


def test_discover_finds_camfeel():
    found = addons.discover()
    assert CamFeelAddon in found
    assert addons.addon_name(CamFeelAddon) == "camfeel"
    assert camfeel.ADDON is CamFeelAddon


def test_listeners_removed_on_exit():
    game, run = start_run(test_room=True)
    addon = run.addons.get("camfeel")
    bus = game.events
    events = ("damage_dealt", "player_hit", "dash_used", "projectile_exploded",
              "enemy_killed", "boss_phase", "boss_defeated")
    for ev in events:
        assert any(o is addon for _, o in bus._listeners.get(ev, ()))
    run.addons.on_exit()
    for ev in events:
        assert not any(o is addon for _, o in bus._listeners.get(ev, ()))
    game.close()


def test_damage_dealt_kicks_from_sunna_toward_target():
    game, run = start_run(test_room=True)
    p = run.player.pos
    target = types.SimpleNamespace(pos=p + Vector2(0, 40))
    game.events.emit("damage_dealt", amount=3, crit=False, source=run.player,
                     pos=Vector2(target.pos), target=target, melee=True)
    game.events.flush()
    k = run.camera.kick_vec
    assert k.y == pytest.approx(camfeel.KICK_HIT_PX) and k.x == pytest.approx(0)
    run.camera.snap()
    game.events.emit("damage_dealt", amount=6, crit=True, source=run.player,
                     pos=p + Vector2(-30, 0), target=target, melee=True)
    game.events.flush()
    assert run.camera.kick_vec.x == pytest.approx(-camfeel.KICK_CRIT_PX)
    game.close()


def test_damage_to_sunna_gives_no_hit_kick():
    game, run = start_run(test_room=True)
    game.events.emit("damage_dealt", amount=1, crit=False, source=None,
                     pos=Vector2(run.player.pos) + Vector2(10, 0), target=run.player,
                     melee=True)
    game.events.flush()
    assert run.camera.kick_vec == Vector2(0, 0)
    game.close()


def test_player_hit_kicks_away_from_attacker():
    game, run = start_run(test_room=True)
    player = run.player
    player.iframes_ms = 0.0
    attacker = types.SimpleNamespace(pos=player.pos + Vector2(-30, 0), source_id="draugur")
    assert player.take_damage(1, attacker)
    game.events.flush()
    k = run.camera.kick_vec
    assert k.x == pytest.approx(camfeel.KICK_HURT_PX) and abs(k.y) < 1e-6
    game.close()


def test_dash_kicks_in_dash_direction():
    game, run = start_run(test_room=True)
    player = run.player
    player.aim = player.pos + Vector2(0, -50)
    player.move_input = Vector2(0, -1)
    player.dash_cooldown_ms = 0.0
    player.dash()
    game.events.flush()
    d = Vector2(player.dash_dir)
    k = run.camera.kick_vec
    assert k.length() == pytest.approx(camfeel.KICK_DASH_PX)
    assert k.normalize().dot(d.normalize()) == pytest.approx(1.0)
    game.close()


def test_blast_elite_and_boss_kicks():
    game, run = start_run(test_room=True)
    p = Vector2(run.player.pos)
    game.events.emit("projectile_exploded", pos=p + Vector2(20, 0), radius=30)
    game.events.flush()
    assert run.camera.kick_vec.x == pytest.approx(-camfeel.KICK_BLAST_PX)
    run.camera.snap()
    game.events.emit("enemy_killed", enemy_id="draugur", elite=False, pos=p + Vector2(0, 9))
    game.events.flush()
    assert run.camera.kick_vec == Vector2(0, 0)
    game.events.emit("enemy_killed", enemy_id="draugur", elite=True, pos=p + Vector2(0, 9))
    game.events.flush()
    assert run.camera.kick_vec.y == pytest.approx(-camfeel.KICK_BLAST_PX)
    run.camera.snap()
    game.events.emit("boss_phase", boss_id="natttroll", phase=2)
    game.events.flush()
    assert run.camera.kick_vec.length() == pytest.approx(camfeel.KICK_BOSS_PX)
    game.close()


def test_mouse_aim_hits_point_under_cursor_and_is_stable():
    game, run = start_run()
    run.player.iframes_ms = 1e9
    mouse = (VIEW[0] * SCALE // 2 + 220, VIEW[1] * SCALE // 2 - 90)
    game.input.mouse_pos = mouse
    start = Vector2(run.player.pos)
    for _ in range(90):
        game.step_frame(FIXED_DT, [])
    assert run.player.pos == start
    assert run.camera.look.length() > 1.0           # framsýnin er í gangi
    aims, offs = [], []
    for _ in range(30):
        game.step_frame(FIXED_DT, [])
        aims.append(Vector2(run.player.aim))
        offs.append(run.camera.offset())
    assert len(set(offs)) == 1
    assert all(a == aims[0] for a in aims)
    ox, oy = offs[0]
    sx, sy = (aims[0].x - ox) * SCALE, (aims[0].y - oy) * SCALE
    assert abs(sx - mouse[0]) <= 1 * SCALE and abs(sy - mouse[1]) <= 1 * SCALE
    game.close()


def test_run_without_mouse_aim_on_player_camera_unchanged():
    """Með miðun á Sunnu (byrjun) er staða myndavélar sú sama og án viðbótarinnar."""
    game_a, run_a = start_run(classes=(CamFeelAddon,), test_room=True)
    game_b, run_b = start_run(classes=(), test_room=True)
    for run in (run_a, run_b):
        run.player.aim = Vector2(run.player.pos)
    assert run_a.camera.offset() == run_b.camera.offset()
    game_a.close()
    game_b.close()
