"""Vopn (kafli 9; kafli 27): Weapon, Atgeir (sveifla og kast) og easing-föll.

Notar gervi-`world` úr tests/test_enemies.py (types.SimpleNamespace).
"""

import math

import pytest
from pygame.math import Vector2

from solhvorf.combat.weapons import WEAPON_CLASSES, Atgeir, Weapon
from solhvorf.config import FIXED_DT, LAMP, TILE, WEAPONS
from solhvorf.core import easing
from solhvorf.entities.actor import Actor
from solhvorf.entities.enemies import Draugur
from solhvorf.entities.props import Barrel
from solhvorf.world.floor import T_WALL
from tests.test_enemies import CY, make_floor, make_world

LMB = WEAPONS["atgeir"]["lmb"]
RMB = WEAPONS["atgeir"]["rmb"]


def setup(player_x=20 * TILE + 8, floor=None, lit=True, oil=50.0):
    world = make_world(player_x=player_x, floor=floor, lit=lit)
    world.props = []
    player = world.player
    player.lantern.oil = oil
    weapon = Atgeir(player, world)
    player.equip(weapon)
    aim(player, 0.0)
    return world, player, weapon


def aim(player, deg):
    a = math.radians(deg)
    player.aim = player.pos + Vector2(math.cos(a), math.sin(a)) * 100


def place(world, pos, radius=None, lit=True):
    d = Draugur(world, Vector2(pos))
    d.lit = lit
    if radius is not None:
        d.radius = radius
    return d


def at(player, deg, dist):
    a = math.radians(deg)
    return player.pos + Vector2(math.cos(a), math.sin(a)) * dist


def swing(world, weapon, enemies):
    world.collision.rebuild(enemies)
    return weapon.primary(pressed=True, held=False, dt=FIXED_DT)


# ── Grunnatriði ───────────────────────────────────
def test_weapon_classes_and_cfg():
    assert WEAPON_CLASSES["atgeir"] is Atgeir
    assert issubclass(Atgeir, Weapon)
    world, player, weapon = setup()
    assert weapon.cfg is WEAPONS["atgeir"]
    assert player.weapon is weapon and weapon.owner is player
    assert weapon.damage_bonus(True) == 0.0 and weapon.damage_bonus(False) == 0.0
    assert weapon.crit() is False


def test_aim_angle():
    world, player, weapon = setup()
    aim(player, 90)
    assert weapon.aim_angle() == pytest.approx(90)
    aim(player, -135)
    assert weapon.aim_angle() == pytest.approx(-135)


# ── Sveifla ───────────────────────────────────────
def test_swing_12_in_light_6_in_dark_and_two_kill():
    world, player, weapon = setup()
    d = place(world, at(player, 0, 20))
    assert swing(world, weapon, [d])
    assert d.hp == 24 - 12

    world2, player2, weapon2 = setup(lit=False)
    dark = place(world2, at(player2, 0, 20), lit=False)
    assert swing(world2, weapon2, [dark])
    assert dark.hp == 24 - 6

    weapon.primary_cd_ms = 0.0
    assert swing(world, weapon, [d])
    assert d.hp == 0 and d.dead


@pytest.mark.parametrize("deg,hit", [(54, True), (-54, True), (56, False), (-56, False)])
def test_swing_arc_is_110(deg, hit):
    world, player, weapon = setup()
    d = place(world, at(player, deg, 25), radius=0)
    swing(world, weapon, [d])
    assert (d.hp < 24) is hit


def test_swing_range_30_plus_radius():
    world, player, weapon = setup()
    r = 6
    inside = place(world, at(player, 0, LMB["range"] + r - 0.5), radius=r)
    swing(world, weapon, [inside])
    assert inside.hp == 12
    world, player, weapon = setup()
    outside = place(world, at(player, 0, LMB["range"] + r + 0.5), radius=r)
    swing(world, weapon, [outside])
    assert outside.hp == 24


def test_swing_blocked_by_wall():
    floor = make_floor(wall_col=21)          # veggur x = 336–352
    world, player, weapon = setup(player_x=330, floor=floor)
    d = place(world, (358, CY), radius=0)    # 28 px frá Sunnu, handan veggjarins
    assert floor.tiles[int(CY // TILE)][21] == T_WALL
    swing(world, weapon, [d])
    assert d.hp == 24


def test_swing_hits_all_in_arc_and_oil_once():
    world, player, weapon = setup(oil=50.0)
    ds = [place(world, at(player, a, 20)) for a in (-30, 0, 30)]
    swing(world, weapon, ds)
    assert [d.hp for d in ds] == [12, 12, 12]
    assert player.lantern.oil == pytest.approx(50.0 + LMB["oil"])
    swings = world.bus.of("weapon_swing")
    assert len(swings) == 1 and swings[0]["hit"] is True


def test_swing_miss_gives_no_oil():
    world, player, weapon = setup(oil=50.0)
    d = place(world, at(player, 180, 20))
    assert swing(world, weapon, [d])
    assert d.hp == 24
    assert player.lantern.oil == pytest.approx(50.0)
    assert world.bus.of("weapon_swing")[0]["hit"] is False


def test_swing_knockback_10px_in_100ms():
    world, player, weapon = setup()
    d = place(world, at(player, 0, 20))
    p0 = Vector2(d.pos)
    swing(world, weapon, [d])
    for _ in range(6):                        # 100 ms
        Actor.update(d, FIXED_DT)
    moved = d.pos - p0
    assert moved.length() == pytest.approx(LMB["knockback_px"], abs=1)
    assert moved.x > 0                        # frá Sunnu


def test_swing_interval_420_when_held():
    world, player, weapon = setup()
    steps = []
    for i in range(60):                       # 1 s með LMB haldið
        ok = weapon.primary(pressed=(i == 0), held=True, dt=FIXED_DT)
        if ok:
            steps.append(i)
        else:
            assert weapon.primary_cd_ms > 0
        player.update(FIXED_DT)
    assert len(steps) == 3 and steps[0] == 0
    for a, b in zip(steps, steps[1:]):
        gap_ms = (b - a) * FIXED_DT * 1000
        assert LMB["interval_ms"] <= gap_ms < LMB["interval_ms"] + FIXED_DT * 1000
    assert not weapon.primary(pressed=False, held=False, dt=FIXED_DT)


def test_swing_breaks_barrel():
    world, player, weapon = setup(oil=50.0)
    barrel = Barrel(at(player, 0, 20), bus=world.bus)
    world.props.append(barrel)
    swing(world, weapon, [])
    assert not barrel.alive
    assert player.lantern.oil == pytest.approx(50.0 + LAMP["barrel_oil"])
    assert len(world.bus.of("barrel_opened")) == 1


def test_swing_attack_state_and_dead_cannot_attack():
    world, player, weapon = setup()
    swing(world, weapon, [])
    assert player.state == "attack"
    for _ in range(8):                        # 133 ms > 120 ms
        player.update(FIXED_DT)
    assert player.state == "move"
    player.die()
    weapon.primary_cd_ms = 0.0
    assert not weapon.primary(pressed=True, held=True, dt=FIXED_DT)
    assert not weapon.secondary(pressed=True, dt=FIXED_DT)


def test_attack_state_does_not_lock_movement_and_dash_cancels():
    world, player, weapon = setup()
    swing(world, weapon, [])
    player.move_input = Vector2(1, 0)
    x0 = player.pos.x
    player.update(FIXED_DT)
    assert player.pos.x > x0
    assert player.state == "attack"
    assert player.dash()
    assert player.state == "dash"


def test_attack_used_lmb():
    world, player, weapon = setup()
    swing(world, weapon, [])
    used = world.bus.of("attack_used")
    assert used == [{"slot": "lmb", "cooldown_ms": LMB["interval_ms"]}]


def test_swing_draws_cream_arc():
    import pygame
    from solhvorf.config import PALETTE
    world, player, weapon = setup()
    surf = pygame.Surface((640, 360))
    cam = (player.pos.x - 320, player.pos.y - 180)
    weapon.draw_emissive(surf, cam)
    assert pygame.mask.from_threshold(surf, (0, 0, 0), (1, 1, 1, 255)).count() == 640 * 360
    swing(world, weapon, [])
    weapon.draw_emissive(surf, cam)
    cream = pygame.Color(PALETTE["w"])
    x = round(player.pos.x - cam[0] + LMB["range"] - 1)
    y = round(player.pos.y - cam[1])
    assert tuple(surf.get_at((x, y)))[:3] == (cream.r, cream.g, cream.b)
    weapon.update(0.13)                       # > 120 ms: horfin
    assert weapon.swing_fraction() == 0.0


# ── Atgeirskast ───────────────────────────────────
def test_throw_costs_8_and_flies_260_for_220():
    world, player, weapon = setup(player_x=4 * TILE, oil=50.0)   # 220 px af gólfi fram undan
    assert weapon.secondary(pressed=True, dt=FIXED_DT)
    assert player.lantern.oil == pytest.approx(50.0 - RMB["cost"])
    assert len(world.projectiles) == 1
    p = world.projectiles[0]
    assert p.velocity.length() == pytest.approx(RMB["speed"])
    assert p.velocity.x > 0 and p.owner == "player" and p.pierce == RMB["pierce"]
    assert p.sprite == "w_atgeir" and p.source is player
    steps = 0
    while p.alive and steps < 200:
        world.collision.step_projectiles([p], [], player, FIXED_DT)
        steps += 1
    assert p.traveled == pytest.approx(RMB["range"])
    assert steps == math.ceil(RMB["range"] / (RMB["speed"] * FIXED_DT))
    assert world.bus.of("attack_used") == [{"slot": "rmb", "cooldown_ms": RMB["cooldown_ms"]}]


def test_throw_pierces_three_draugar():
    world, player, weapon = setup(player_x=4 * TILE, oil=50.0)
    ds = [place(world, at(player, 0, d)) for d in (40, 80, 120)]
    assert weapon.secondary(pressed=True, dt=FIXED_DT)
    p = world.projectiles[0]
    for _ in range(60):
        if not p.alive:
            break
        world.collision.rebuild(ds)
        world.collision.step_projectiles([p], ds, player, FIXED_DT)
    assert [d.hp for d in ds] == [24 - RMB["damage"]] * 3


def test_throw_cooldown_900():
    world, player, weapon = setup(oil=50.0)
    assert weapon.secondary(pressed=True, dt=FIXED_DT)
    assert not weapon.secondary(pressed=True, dt=FIXED_DT)
    weapon.update((RMB["cooldown_ms"] - 20) / 1000)
    assert not weapon.secondary(pressed=True, dt=FIXED_DT)
    weapon.update(0.02)
    assert weapon.secondary(pressed=True, dt=FIXED_DT)
    assert len(world.projectiles) == 2


def test_throw_without_oil_does_nothing():
    world, player, weapon = setup(oil=7.0)
    assert not weapon.secondary(pressed=True, dt=FIXED_DT)
    assert world.projectiles == []
    assert player.lantern.oil == pytest.approx(7.0)
    assert weapon.secondary_cd_ms == 0.0
    assert world.bus.of("attack_used") == []


# ── Easing ────────────────────────────────────────
def test_ease_out_cubic():
    f = easing.ease_out_cubic
    assert f(0) == 0 and f(1) == 1
    vals = [f(i / 20) for i in range(21)]
    assert all(b > a for a, b in zip(vals, vals[1:]))
    assert f(-0.5) == 0 and f(1.5) == 1
    assert f(0.5) == pytest.approx(0.875)


@pytest.mark.parametrize("fn", ["linear", "ease_in_cubic", "ease_in_out_cubic"])
def test_other_easings_clamped(fn):
    f = getattr(easing, fn)
    assert f(0) == 0 and f(1) == 1
    assert f(-1) == 0 and f(2) == 1
    assert 0 < f(0.5) < 1


# ── Skot með sprite snúið í flugstefnu (M4-4) ──
def test_projectile_sprite_rotated_to_heading():
    import pygame
    from solhvorf.entities import projectile as proj_mod
    from solhvorf.entities.entity import Entity
    from solhvorf.entities.projectile import Projectile, rotation_step
    from solhvorf.render.assets import AssetFactory

    # w_atgeir vísar upp til hægri (45°) í gridinu: flug upp til hægri = enginn snúningur.
    assert rotation_step(Vector2(1, -1), "w_atgeir") == 0
    assert rotation_step(Vector2(1, 0), "w_atgeir") == 315
    assert rotation_step(Vector2(0, 1), "w_atgeir") == 225
    assert rotation_step(Vector2(1, 0), None) == 0
    old = Entity.assets
    Entity.assets = AssetFactory()
    try:
        p = Projectile()
        kw = dict(damage=1, owner="player", radius=3, max_range=100, sprite="w_atgeir")
        p.reset((50, 50), (200, 0), **kw)
        right = p.sprite_image()
        p.reset((50, 50), (0, 200), **kw)
        down = p.sprite_image()
        assert pygame.image.tobytes(right, "RGBA") != pygame.image.tobytes(down, "RGBA")
        assert p.sprite_image() is down                  # í cache
        assert proj_mod.rotated_sprite(Entity.assets, "w_atgeir", 0) is \
            Entity.assets.sprite("w_atgeir")
        surf = pygame.Surface((100, 100), pygame.SRCALPHA)
        p.draw_emissive(surf, (0, 0), 1.0)
        assert surf.get_bounding_rect().w > 0
    finally:
        Entity.assets = old
