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


# ══ M8-2: Sax, Slöngva og Galdrastafur ═══════════
from solhvorf.combat.weapons import Galdrastafur, Sax, Slongva  # noqa: E402
from solhvorf.config import FLARE, PLAYER  # noqa: E402

SAX = WEAPONS["sax"]
SLONGVA = WEAPONS["slongva"]
STAFUR = WEAPONS["stafur"]
MS = FIXED_DT * 1000


class Stats:
    """Gervi-stat_source: bætir föstum gildum við base (eins og StatRune "add")."""

    def __init__(self, **add):
        self.add = add

    def stat(self, name, base):
        return base + self.add.get(name, 0.0)


def wsetup(cls, player_x=20 * TILE + 8, floor=None, oil=50.0, stats=None):
    world, player, _ = setup(player_x=player_x, floor=floor, oil=oil)
    if stats is not None:
        player.stat_source = stats
    weapon = cls(player, world)
    player.equip(weapon)
    world.stat = player.stat
    return world, player, weapon


def tough(world, pos, radius=None):
    d = place(world, pos, radius=radius)
    d.hp = d.max_hp = 1000
    return d


def dealt_to(world, target):
    return [e["amount"] for e in world.bus.of("damage_dealt") if e["target"] is target]


def fly(world, projectiles, enemies, player, steps=200):
    n = 0
    while any(p.alive for p in projectiles) and n < steps:
        world.collision.rebuild(enemies)
        world.collision.step_projectiles([p for p in projectiles if p.alive], enemies,
                                         player, FIXED_DT)
        n += 1
    return n


def heading(p):
    return math.degrees(math.atan2(p.velocity.y, p.velocity.x))


# ── Sax ───────────────────────────────────────────
def test_sax_combo_8_8_14_then_restarts():
    world, player, weapon = wsetup(Sax)
    d = tough(world, at(player, 0, 15))
    for _ in range(4):
        assert swing(world, weapon, [d])
        weapon.update(SAX["lmb"]["interval_ms"] / 1000)
    assert dealt_to(world, d) == [8, 8, 14, 8]


def test_sax_combo_resets_after_500_ms():
    world, player, weapon = wsetup(Sax)
    d = tough(world, at(player, 0, 15))
    assert swing(world, weapon, [d])
    weapon.update(0.3)
    assert swing(world, weapon, [d])                     # 300 ms: annað högg
    weapon.update((SAX["lmb"]["combo_window_ms"] + 20) / 1000)
    assert swing(world, weapon, [d])                     # 520 ms: aftur fyrsta
    assert dealt_to(world, d) == [8, 8, 8]


def test_sax_interval_240_when_held():
    world, player, weapon = wsetup(Sax)
    steps = []
    for i in range(60):
        if weapon.primary(pressed=(i == 0), held=True, dt=FIXED_DT):
            steps.append(i)
        player.update(FIXED_DT)
    for a, b in zip(steps, steps[1:]):
        gap = (b - a) * MS
        assert SAX["lmb"]["interval_ms"] <= gap < SAX["lmb"]["interval_ms"] + MS
    assert len(steps) == 4                               # 240 ms = 15 skref
    assert world.bus.of("attack_used")[0] == {"slot": "lmb", "cooldown_ms": 240}


@pytest.mark.parametrize("deg,hit", [(39, True), (-39, True), (41, False), (-41, False)])
def test_sax_arc_80(deg, hit):
    world, player, weapon = wsetup(Sax)
    d = place(world, at(player, deg, 15), radius=0)
    swing(world, weapon, [d])
    assert (d.hp < 24) is hit


def test_sax_range_22_and_oil_once_per_hit():
    world, player, weapon = wsetup(Sax, oil=50.0)
    r = 6
    inside = [place(world, at(player, a, SAX["lmb"]["range"] + r - 0.5), radius=r)
              for a in (-20, 0, 20)]
    swing(world, weapon, inside)
    assert [d.hp for d in inside] == [16, 16, 16]
    assert player.lantern.oil == pytest.approx(51.0)
    world, player, weapon = wsetup(Sax, oil=50.0)
    outside = place(world, at(player, 0, SAX["lmb"]["range"] + r + 0.5), radius=r)
    swing(world, weapon, [outside])
    assert outside.hp == 24 and player.lantern.oil == pytest.approx(50.0)


def test_sax_swing_breaks_barrel():
    world, player, weapon = wsetup(Sax)
    barrel = Barrel(at(player, 0, 15), bus=world.bus)
    world.props.append(barrel)
    swing(world, weapon, [])
    assert not barrel.alive
    assert len(world.bus.of("weapon_swing")) == 1


def test_sax_knife_throw_three_in_fan():
    world, player, weapon = wsetup(Sax, player_x=4 * TILE, oil=50.0)
    assert weapon.secondary(pressed=True, dt=FIXED_DT)
    assert player.lantern.oil == pytest.approx(50.0 - SAX["rmb"]["cost"])
    ps = world.projectiles
    assert len(ps) == 3
    angles = sorted(heading(p) for p in ps)
    for got, want in zip(angles, (-12, 0, 12)):
        assert got == pytest.approx(want, abs=0.5)
    for p in ps:
        assert p.damage == 7 and p.velocity.length() == pytest.approx(300)
        assert p.max_range == 160 and p.pierce == 1 and p.sprite == "w_sax"
        assert p.owner == "player" and p.radius == 3
    fly(world, ps, [], player)
    assert all(p.traveled == pytest.approx(160) for p in ps)
    assert world.bus.of("attack_used") == [{"slot": "rmb", "cooldown_ms": 600}]


def test_sax_knife_cooldown_600_and_stops_at_first_enemy():
    world, player, weapon = wsetup(Sax, player_x=4 * TILE, oil=50.0)
    assert weapon.secondary(pressed=True, dt=FIXED_DT)
    assert not weapon.secondary(pressed=True, dt=FIXED_DT)
    weapon.update(0.58)
    assert not weapon.secondary(pressed=True, dt=FIXED_DT)
    weapon.update(0.02)
    mid = min(world.projectiles, key=lambda p: abs(heading(p)))
    ds = [tough(world, at(player, 0, d)) for d in (40, 80)]
    fly(world, [mid], ds, player)
    assert dealt_to(world, ds[0]) == [7] and dealt_to(world, ds[1]) == []
    assert not mid.alive
    assert weapon.secondary(pressed=True, dt=FIXED_DT)


def test_sax_dash_cooldown_720_and_504_with_logur():
    from tests.test_runes import rune_world
    world, player, weapon = wsetup(Sax)
    assert player.dash()
    assert player.dash_cooldown_ms == pytest.approx(720.0)
    world, player, _, manager = rune_world()
    player.equip(Sax(player, world))
    manager.take("logur")
    assert player.dash()
    assert player.dash_cooldown_ms == pytest.approx(PLAYER["dash_cooldown_ms"] * 0.7 * 0.8)
    assert player.dash_cooldown_ms == pytest.approx(504.0)


# ── Slöngva ───────────────────────────────────────
def test_slongva_stone_9_damage_no_oil_no_swing():
    world, player, weapon = wsetup(Slongva, player_x=4 * TILE, oil=50.0)
    ahead = place(world, at(player, 0, 60))
    beside = place(world, at(player, 90, 10))            # upp við Sunnu, ekki í skotlínu
    world.collision.rebuild([ahead, beside])
    assert weapon.primary(pressed=True, held=False, dt=FIXED_DT)
    assert beside.hp == 24 and ahead.hp == 24             # engin sveifla
    p = world.projectiles[0]
    assert p.velocity.length() == pytest.approx(280) and p.max_range == 190
    assert p.pierce == 1 and p.radius == 3 and p.owner == "player"
    fly(world, [p], [ahead, beside], player)
    assert ahead.hp == 24 - 9 and beside.hp == 24
    assert player.lantern.oil == pytest.approx(50.0)
    assert world.bus.of("weapon_swing") == []


def test_slongva_stone_range_190_and_interval_380_held():
    world, player, weapon = wsetup(Slongva, player_x=4 * TILE)
    steps = []
    for i in range(60):
        if weapon.primary(pressed=False, held=True, dt=FIXED_DT):
            steps.append(i)
        player.update(FIXED_DT)
    assert len(steps) == 3
    for a, b in zip(steps, steps[1:]):
        gap = (b - a) * MS
        assert SLONGVA["lmb"]["interval_ms"] <= gap < SLONGVA["lmb"]["interval_ms"] + MS
    p = world.projectiles[0]
    fly(world, [p], [], player)
    assert p.traveled == pytest.approx(190)


def test_glodarsteinn_costs_12_blast_28():
    world, player, weapon = wsetup(Slongva, player_x=4 * TILE, oil=50.0)
    a = tough(world, at(player, 0, 60))
    near = tough(world, a.pos + Vector2(0, 20))
    far = tough(world, a.pos + Vector2(0, 40))
    assert weapon.secondary(pressed=True, dt=FIXED_DT)
    assert player.lantern.oil == pytest.approx(50.0 - 12)
    p = world.projectiles[0]
    assert p.velocity.length() == pytest.approx(240) and p.radius == 4
    fly(world, [p], [a, near, far], player)
    assert not p.alive
    assert dealt_to(world, a) == [26]                    # aðeins einu sinni
    assert dealt_to(world, near) == [26]
    assert dealt_to(world, far) == []
    ex = world.bus.of("projectile_exploded")
    assert len(ex) == 1 and ex[0]["radius"] == 28 and ex[0]["light_ms"] == 1000
    assert ex[0]["pos"].distance_to(a.pos) <= p.radius + a.radius   # þar sem skotið hitti
    assert world.bus.of("attack_used") == [{"slot": "rmb", "cooldown_ms": 1200}]


def test_glodarsteinn_explodes_at_wall():
    floor = make_floor(wall_col=10)                      # veggur x = 160–176
    world, player, weapon = wsetup(Slongva, player_x=4 * TILE, floor=floor)
    d = tough(world, (150, CY + 14))                     # nálægt veggnum, ekki í skotlínu
    assert weapon.secondary(pressed=True, dt=FIXED_DT)
    p = world.projectiles[0]
    fly(world, [p], [d], player)
    ex = world.bus.of("projectile_exploded")
    assert len(ex) == 1 and ex[0]["pos"].x == pytest.approx(160, abs=0.5)
    assert dealt_to(world, d) == [26]
    assert p.traveled < 200


def test_glodarsteinn_explodes_at_full_range_and_cooldown_1200():
    world, player, weapon = wsetup(Slongva, player_x=4 * TILE, oil=50.0)
    assert weapon.secondary(pressed=True, dt=FIXED_DT)
    p = world.projectiles[0]
    end = player.pos + Vector2(200, 0)
    d = tough(world, end + Vector2(0, 15))
    fly(world, [p], [d], player)
    assert p.traveled == pytest.approx(200)
    ex = world.bus.of("projectile_exploded")
    assert len(ex) == 1 and ex[0]["pos"].distance_to(end) < 0.5
    assert dealt_to(world, d) == [26]
    assert not weapon.secondary(pressed=True, dt=FIXED_DT)
    weapon.update(1.18)
    assert not weapon.secondary(pressed=True, dt=FIXED_DT)
    weapon.update(0.02)
    assert weapon.secondary(pressed=True, dt=FIXED_DT)


def _drop_rate(cls, seed=1234, n=2000):
    world, player, weapon = wsetup(cls, player_x=300)
    world.rng.seed(seed)
    drops = 0
    for _ in range(n):
        world.pickups = []
        d = Draugur(world, (100, CY))
        d.take_damage(1000)
        if any(kind == "oil" for kind, _, _ in world.pickups):
            drops += 1
    return drops / n


def test_slongva_oil_drops_30_percent_atgeir_20():
    assert abs(_drop_rate(Slongva) - SLONGVA["drop_chance"]) <= 0.03
    assert abs(_drop_rate(Atgeir) - LAMP["drop_chance"]) <= 0.03


# ── Galdrastafur ──────────────────────────────────
def test_ljosblik_gives_2_oil_once_7_damage():
    world, player, weapon = wsetup(Galdrastafur, oil=50.0)
    ds = [place(world, at(player, a, 25)) for a in (-20, 0, 20)]
    swing(world, weapon, ds)
    assert [d.hp for d in ds] == [17, 17, 17]
    assert player.lantern.oil == pytest.approx(52.0)
    assert world.bus.of("attack_used") == [{"slot": "lmb", "cooldown_ms": 300}]


@pytest.mark.parametrize("deg,dist,hit", [(29, 20, True), (-29, 20, True), (31, 20, False),
                                          (-31, 20, False), (0, 35.5, True), (0, 36.5, False)])
def test_ljosblik_arc_60_range_36(deg, dist, hit):
    world, player, weapon = wsetup(Galdrastafur)
    d = place(world, at(player, deg, dist), radius=0)
    swing(world, weapon, [d])
    assert (d.hp < 24) is hit


def test_ljosblik_interval_300_and_light_blue_arc():
    import pygame
    from solhvorf.config import PALETTE
    world, player, weapon = wsetup(Galdrastafur)
    steps = []
    for i in range(60):
        if weapon.primary(pressed=False, held=True, dt=FIXED_DT):
            steps.append(i)
        player.update(FIXED_DT)
    for a, b in zip(steps, steps[1:]):
        assert 300 <= (b - a) * MS < 300 + MS
    assert len(steps) == 4
    weapon.primary_cd_ms = 0.0
    swing(world, weapon, [])
    surf = pygame.Surface((640, 360))
    cam = (player.pos.x - 320, player.pos.y - 180)
    weapon.draw_emissive(surf, cam)
    c = pygame.Color(PALETTE["c"])
    x = round(player.pos.x - cam[0] + STAFUR["lmb"]["range"] - 1)
    y = round(player.pos.y - cam[1])
    assert tuple(surf.get_at((x, y)))[:3] == (c.r, c.g, c.b)


def test_ljosor_pierces_three_and_lights():
    world, player, weapon = wsetup(Galdrastafur, player_x=4 * TILE, oil=50.0)
    ds = [tough(world, at(player, 0, d)) for d in (40, 80, 120, 160)]
    assert weapon.secondary(pressed=True, dt=FIXED_DT)
    assert player.lantern.oil == pytest.approx(40.0)
    p = world.projectiles[0]
    assert p.light_radius == 30 and p.velocity.length() == pytest.approx(200)
    assert p.max_range == 240 and p.pierce == 3
    fly(world, [p], ds, player)
    assert [dealt_to(world, d) for d in ds] == [[24], [24], [24], []]
    assert not p.alive
    assert p.traveled < 130


def test_ljosor_range_240_and_cooldown_800():
    world, player, weapon = wsetup(Galdrastafur, player_x=4 * TILE, oil=50.0)
    assert weapon.secondary(pressed=True, dt=FIXED_DT)
    p = world.projectiles[0]
    fly(world, [p], [], player)
    assert p.traveled == pytest.approx(240)
    weapon.update(0.78)
    assert not weapon.secondary(pressed=True, dt=FIXED_DT)
    weapon.update(0.02)
    assert weapon.secondary(pressed=True, dt=FIXED_DT)
    assert world.bus.of("attack_used")[0] == {"slot": "rmb", "cooldown_ms": 800}


def test_ljosor_drawn_as_light_blue_streak():
    import pygame
    from solhvorf.config import PALETTE
    world, player, weapon = wsetup(Galdrastafur, oil=50.0)
    weapon.secondary(pressed=True, dt=FIXED_DT)
    p = world.projectiles[0]
    surf = pygame.Surface((100, 100))
    p.prev_pos = Vector2(p.pos)
    cam = (round(p.pos.x) - 50, round(p.pos.y) - 50)
    p.draw_emissive(surf, cam, 1.0)
    c = pygame.Color(PALETTE["c"])
    assert tuple(surf.get_at((50, 50)))[:3] == (c.r, c.g, c.b)
    assert tuple(surf.get_at((45, 50)))[:3] == (c.r, c.g, c.b)   # strik aftur úr


def test_galdrastafur_flare_costs_20_atgeir_25_oss_10():
    from tests.test_runes import rune_world
    world, player, weapon = wsetup(Galdrastafur, oil=100.0)
    assert player.flare_cost == 20
    assert player.flare()
    assert player.lantern.oil == pytest.approx(80.0)
    world, player, weapon = wsetup(Atgeir, oil=100.0)
    assert player.flare_cost == FLARE["cost"] == 25
    world, player, _, manager = rune_world(oil=100.0)
    player.equip(Galdrastafur(player, world))
    manager.take("oss")
    assert player.flare_cost == 10
    assert player.flare()
    assert player.lantern.oil == pytest.approx(90.0)


# ── Öll vopnin ────────────────────────────────────
@pytest.mark.parametrize("wid", ["atgeir", "sax", "slongva", "stafur"])
def test_special_without_oil_does_nothing(wid):
    cost = WEAPONS[wid]["rmb"]["cost"]
    world, player, weapon = wsetup(WEAPON_CLASSES[wid], oil=cost - 0.5)
    assert not weapon.secondary(pressed=True, dt=FIXED_DT)
    assert world.projectiles == []
    assert player.lantern.oil == pytest.approx(cost - 0.5)
    assert weapon.secondary_cd_ms == 0.0
    assert world.bus.of("attack_used") == []


def test_tyr_applies_to_sax_and_ljosblik_not_stone_or_specials():
    tyr = Stats(melee_bonus=0.2)
    world, player, weapon = wsetup(Sax, player_x=4 * TILE, oil=50.0, stats=tyr)
    d = tough(world, at(player, 0, 15))
    swing(world, weapon, [d])
    assert dealt_to(world, d) == [10]                    # 8 × 1.2 = 9.6 → 10
    weapon.secondary(pressed=True, dt=FIXED_DT)
    assert all(p.bonus == 0.0 for p in world.projectiles)

    world, player, weapon = wsetup(Galdrastafur, player_x=4 * TILE, oil=50.0, stats=tyr)
    d = tough(world, at(player, 0, 20))
    swing(world, weapon, [d])
    assert dealt_to(world, d) == [8]                     # 7 × 1.2 = 8.4 → 8
    weapon.secondary(pressed=True, dt=FIXED_DT)
    assert world.projectiles[0].bonus == 0.0

    world, player, weapon = wsetup(Slongva, player_x=4 * TILE, oil=50.0, stats=tyr)
    d = tough(world, at(player, 0, 60))
    weapon.primary(pressed=True, held=False, dt=FIXED_DT)
    fly(world, list(world.projectiles), [d], player)
    assert dealt_to(world, d) == [9]


def test_damage_bonus_applies_to_everything():
    vett = Stats(damage_bonus=0.12)                      # Vettlingar level 3
    world, player, weapon = wsetup(Sax, player_x=4 * TILE, oil=50.0, stats=vett)
    d = tough(world, at(player, 0, 15))
    swing(world, weapon, [d])
    assert dealt_to(world, d) == [9]                     # 8 × 1.12 = 8.96 → 9
    weapon.secondary(pressed=True, dt=FIXED_DT)
    assert all(p.bonus == pytest.approx(0.12) for p in world.projectiles)

    world, player, weapon = wsetup(Slongva, player_x=4 * TILE, oil=50.0, stats=vett)
    d = tough(world, at(player, 0, 60))
    weapon.primary(pressed=True, held=False, dt=FIXED_DT)
    fly(world, list(world.projectiles), [d], player)
    assert dealt_to(world, d) == [10]                    # 9 × 1.12 = 10.08 → 10
    weapon.secondary(pressed=True, dt=FIXED_DT)
    assert world.projectiles[-1].bonus == pytest.approx(0.12)

    world, player, weapon = wsetup(Galdrastafur, oil=50.0, stats=vett)
    d = tough(world, at(player, 0, 20))
    swing(world, weapon, [d])
    assert dealt_to(world, d) == [8]                     # 7 × 1.12 = 7.84 → 8


def test_weapon_classes_has_all_four():
    assert set(WEAPON_CLASSES) == set(WEAPONS)
    for wid, cls in WEAPON_CLASSES.items():
        assert cls.__name__ == WEAPONS[wid]["cls"]
        assert cls.weapon_id == wid and issubclass(cls, Weapon)


def test_weapons_inherit_directly_from_weapon():
    import inspect

    from solhvorf.combat import weapons as mod
    for cls in (Atgeir, Sax, Slongva, Galdrastafur):
        assert cls.__bases__ == (Weapon,)
    defined = {name for name, obj in vars(mod).items()
               if inspect.isclass(obj) and obj.__module__ == mod.__name__}
    assert defined == {"Weapon", "Atgeir", "Sax", "Slongva", "Galdrastafur"}
