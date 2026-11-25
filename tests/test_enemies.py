"""Óvinir (kafli 11; kafli 27): Draugur, Tilberi, Útilegumaður, Skuggabaldur, dauði og teikning.

Prófin nota lítið handgert Floor og gervi-`world` (types.SimpleNamespace).
"""

import random
from types import SimpleNamespace

import pygame
import pytest
from pygame.math import Vector2

from solhvorf.combat.collision import CollisionSystem
from solhvorf.config import ELITE, ENEMIES, FIXED_DT, FLARE, LAMP, TILE, VIEW
from solhvorf.entities.enemies import (ENEMY_CLASSES, Draugur, Nykur, Skoffin, Skotta,
                                       Skuggabaldur, Tilberi, Utilegumadur)
from solhvorf.entities.entity import Entity
from solhvorf.entities.player import Player
from solhvorf.entities.projectile import Projectile
from solhvorf.render.assets import AssetFactory
from solhvorf.states.run import Zone, apply_zones
from solhvorf.world.floor import T_FLOOR, T_ICE, T_WALL, Floor
from solhvorf.world.flow import FlowField

W, H = 30, 14
CY = 6 * TILE + TILE / 2            # miðja raðar 6
STEPS_PER_S = 60


class Recorder:
    def __init__(self):
        self.events = []

    def emit(self, event, **data):
        self.events.append((event, data))

    def of(self, name):
        return [d for e, d in self.events if e == name]


class FakeLight:
    def __init__(self, lit=True):
        self.lit = lit

    def is_lit(self, pos):
        return self.lit


def make_floor(wall_col=None, gap_rows=()):
    f = Floor(W, H)
    f.fill_rect(1, 1, W - 2, H - 2, T_FLOOR)
    if wall_col is not None:
        for ty in range(1, H - 1):
            if ty not in gap_rows:
                f.tiles[ty][wall_col] = T_WALL
    return f


def make_world(player_x=20 * TILE, player_y=CY, floor=None, lit=True, seed=1):
    floor = floor or make_floor()
    bus = Recorder()
    player = Player(Vector2(player_x, player_y), floor, bus=bus)
    player.lantern.drain_mult = 0.0
    flow = FlowField()
    flow.compute(floor, *floor.tile_at(player.pos))
    world = SimpleNamespace(
        floor=floor, player=player, flow=flow, lightmap=FakeLight(lit),
        visible={(x, y) for y in range(H) for x in range(W)}, bus=bus,
        rng=random.Random(seed), collision=CollisionSystem(floor, bus),
        projectiles=[], pickups=[], see_all=False, zones=[])

    def spawn_projectile(**kwargs):
        p = Projectile().reset(**kwargs)
        world.projectiles.append(p)
        return p

    def spawn_pickup(kind, pos, amount):
        world.pickups.append((kind, Vector2(pos), amount))

    def add_zone(kind, pos, radius, ms, drain=0.0, slow=0.0, source=None):
        z = Zone(kind, pos, radius, ms, drain=drain, slow=slow, source=source)
        world.zones.append(z)
        return z

    world.spawn_projectile = spawn_projectile
    world.spawn_pickup = spawn_pickup
    world.add_zone = add_zone
    return world


def step(world, enemies, n=1, player=True, projectiles=False):
    """Eitt skref í röð kafla 22: Sunna, óvinir, skot, árásarform."""
    for _ in range(n):
        if player:
            world.player.update(FIXED_DT)
        for e in enemies:
            if e.alive:
                e.update(FIXED_DT)
        if projectiles:
            world.collision.rebuild(enemies)
            world.collision.step_projectiles(
                [p for p in world.projectiles if p.alive], enemies, world.player, FIXED_DT)
        world.collision.update_attacks(FIXED_DT, world.player)
        zones = getattr(world, "zones", None)
        if zones:
            for z in zones:
                z.update(FIXED_DT)
            world.zones = [z for z in zones if z.alive]
            apply_zones(world.zones, world.player, FIXED_DT)


# ── HP eftir biome og Elite ───────────────────────
@pytest.mark.parametrize("enemy_id,biome,hp", [
    ("draugur", 1, 24), ("draugur", 2, 34), ("draugur", 3, 47),
    ("tilberi", 1, 12), ("tilberi", 2, 17),
    ("utilegumadur", 1, 30), ("utilegumadur", 3, 59),
])
def test_hp_by_biome(enemy_id, biome, hp):
    world = make_world()
    e = ENEMY_CLASSES[enemy_id](world, (100, CY), biome_index=biome)
    assert e.hp == e.max_hp == hp


def test_hp_none_biome_means_own_biome():
    e = Draugur(make_world(), (100, CY))
    assert e.hp == 24


def test_elite_draugur_hp_and_radius():
    world = make_world()
    normal = Draugur(world, (100, CY), biome_index=1)
    elite = Draugur(world, (100, CY), biome_index=1, elite=True)
    assert elite.hp == 53 == round(24 * ELITE["hp_mult"])
    assert elite.radius > normal.radius
    assert elite.radius == pytest.approx(ENEMIES["draugur"]["radius"] * ELITE["size_mult"])
    assert elite.elite and not normal.elite


def test_threat_and_source_id():
    world = make_world()
    assert Draugur(world, (100, CY)).threat == 1
    assert Utilegumadur(world, (100, CY)).threat == 2
    assert Skuggabaldur(world, (100, CY)).threat == 0
    assert Draugur(world, (100, CY)).source_id == "draugur"


# ── Draugur ───────────────────────────────────────
def test_draugur_idle_sees_player_then_chases():
    world = make_world(player_x=200)
    d = Draugur(world, (100, CY))
    assert d.fsm.state == "idle"
    step(world, [d])
    assert d.fsm.state == "chase"


def test_draugur_idle_does_not_see_through_wall():
    world = make_world(player_x=200, floor=make_floor(wall_col=9))
    d = Draugur(world, (100, CY))
    step(world, [d], 30)
    assert d.fsm.state == "idle"


def test_draugur_damage_wakes_idle():
    world = make_world(player_x=200, floor=make_floor(wall_col=9))
    d = Draugur(world, (100, CY))
    d.take_damage(1)
    assert d.fsm.state == "chase"


def test_draugur_hits_standing_player_once():
    world = make_world(player_x=110)
    d = Draugur(world, (100, CY))
    d.fsm.set_state("chase")
    hp_log = []
    states = []
    for _ in range(60):
        step(world, [d])
        hp_log.append(world.player.hp)
        states.append(d.fsm.state)
    assert world.player.hp == 5
    first_hit = next(i for i, hp in enumerate(hp_log) if hp < 6)
    # Ekkert damage fyrir lok Windup: höggið lendir í skrefinu sem Windup endar.
    windup_steps = [i for i, s in enumerate(states) if s == "windup"]
    assert first_hit > windup_steps[-1]
    assert (first_hit - windup_steps[0]) * 1000 / STEPS_PER_S >= 250


def test_draugur_misses_if_player_left_shape():
    world = make_world(player_x=110)
    d = Draugur(world, (100, CY))
    d.fsm.set_state("chase")
    step(world, [d], 5)
    assert d.fsm.state == "windup"
    assert len(world.collision.attacks) == 1
    world.player.pos = Vector2(160, CY)
    step(world, [d], 60)
    assert world.player.hp == 6


def test_draugur_dark_takes_half_damage():
    world = make_world(player_x=300, lit=False)
    d = Draugur(world, (100, CY))
    step(world, [d])
    assert not d.lit and d.dark_halved
    assert world.collision.deal_damage(d, 12) == 6
    world.lightmap.lit = True
    step(world, [d])
    assert d.lit and not d.dark_halved
    assert world.collision.deal_damage(d, 12) == 12


def test_draugur_on_flare_stuns_and_takes_10():
    world = make_world(player_x=300)
    d = Draugur(world, (100, CY))
    d.on_flare()
    assert d.stun_ms == FLARE["stun_ms"] == 1500
    assert d.hp == 24 - FLARE["draugur_damage"] == 14


# ── Hraði og leiðarval ───────────────────────────
@pytest.mark.parametrize("lit,expected", [(True, 48), (False, 60)])
def test_speed_dark_bonus(lit, expected):
    world = make_world(player_x=27 * TILE, lit=lit)
    d = Draugur(world, (3 * TILE, CY))
    d.fsm.set_state("chase")
    x0 = d.pos.x
    step(world, [d], STEPS_PER_S)
    assert d.pos.x - x0 == pytest.approx(expected, abs=1)
    assert expected == pytest.approx(ENEMIES["draugur"]["speed"]
                                     * (1 if lit else LAMP["dark_speed_mult"]))


def test_steer_straight_line_with_los():
    world = make_world(player_x=300, player_y=CY + 60)
    d = Draugur(world, (100, CY))
    d.fsm.set_state("chase")
    start = Vector2(d.pos)
    to_player = world.player.pos - start
    step(world, [d], 20)
    moved = d.pos - start
    assert moved.length() > 10
    assert to_player.angle_to(moved) == pytest.approx(0, abs=0.5)


def test_steer_flow_field_around_wall():
    floor = make_floor(wall_col=12, gap_rows=(11, 12))
    world = make_world(player_x=18 * TILE + 8, player_y=3 * TILE + 8, floor=floor)
    d = Draugur(world, (6 * TILE + 8, 3 * TILE + 8))
    assert not d.has_los(world.player)
    d.fsm.set_state("chase")
    reached = False
    for _ in range(20 * STEPS_PER_S):
        step(world, [d], player=False)
        if d.dist_to(world.player) <= ENEMIES["draugur"]["hit_range"]:
            reached = True
            break
    assert reached
    assert d.pos.x > 12 * TILE


# ── Tilberi ───────────────────────────────────────
def run_until_flee(world, t, max_steps=600):
    for _ in range(max_steps):
        step(world, [t])
        if t.fsm.state == "flee":
            return True
    return False


def test_tilberi_steals_15_and_flees():
    world = make_world(player_x=200)
    t = Tilberi(world, (100, CY))
    oil0 = world.player.lantern.oil
    assert run_until_flee(world, t)
    assert world.player.lantern.oil == pytest.approx(oil0 - 15)
    assert world.bus.of("oil_stolen") == [{"amount": 15}]
    assert t.has_loot
    assert world.player.hp == world.player.max_hp      # meiðir aldrei


def test_tilberi_no_steal_in_iframes():
    world = make_world(player_x=120)
    t = Tilberi(world, (100, CY))
    world.player.iframes_ms = 100000
    step(world, [t], 60)
    assert world.player.lantern.oil == pytest.approx(100)
    assert world.bus.of("oil_stolen") == []
    assert t.fsm.state == "chase"


def test_tilberi_only_steals_what_there_is():
    world = make_world(player_x=200)
    world.player.lantern.oil = 6.0
    t = Tilberi(world, (100, CY))
    assert run_until_flee(world, t)
    assert world.player.lantern.oil == pytest.approx(0)
    assert world.bus.of("oil_stolen") == [{"amount": 6}]


def test_tilberi_killed_while_fleeing_refunds_20():
    world = make_world(player_x=200)
    t = Tilberi(world, (100, CY))
    world.player.lantern.oil = 50.0
    assert run_until_flee(world, t)
    oil = world.player.lantern.oil
    assert oil == pytest.approx(35)
    step(world, [t], 10)
    t.take_damage(1000)
    assert world.player.lantern.oil == pytest.approx(oil + 20)
    killed = world.bus.of("enemy_killed")
    assert len(killed) == 1 and killed[0]["had_loot"] is True


def test_tilberi_vanishes_after_6000_ms_without_kill_event():
    world = make_world(player_x=200)
    t = Tilberi(world, (100, CY))
    assert run_until_flee(world, t)
    step(world, [t], 6 * STEPS_PER_S - 1)
    assert t.alive
    step(world, [t], 2)
    assert not t.alive
    assert world.bus.of("enemy_killed") == []
    assert world.pickups == []


def test_tilberi_distance_grows_while_fleeing():
    world = make_world(player_x=15 * TILE)
    t = Tilberi(world, (12 * TILE, CY))
    assert run_until_flee(world, t)
    d0 = t.dist_to(world.player)
    step(world, [t], STEPS_PER_S)
    d1 = t.dist_to(world.player)
    assert d1 > d0 + 50


# ── Útilegumaður ──────────────────────────────────
def test_utilegumadur_retreats_when_close():
    world = make_world(player_x=15 * TILE)
    u = Utilegumadur(world, (15 * TILE - 60, CY))
    u.fsm.set_state("reposition")
    d0 = u.dist_to(world.player)
    step(world, [u], 30)
    assert u.dist_to(world.player) > d0
    assert world.projectiles == []


def test_utilegumadur_approaches_when_far():
    world = make_world(player_x=25 * TILE)
    u = Utilegumadur(world, (25 * TILE - 200, CY))
    u.fsm.set_state("reposition")
    d0 = u.dist_to(world.player)
    step(world, [u], 30)
    assert u.dist_to(world.player) < d0


def test_utilegumadur_aims_600_ms_then_throws():
    world = make_world(player_x=20 * TILE)
    u = Utilegumadur(world, (20 * TILE - 120, CY))
    u.fsm.set_state("reposition")
    step(world, [u])
    assert u.fsm.state == "windup"
    step(world, [u], 35)
    assert world.projectiles == []
    step(world, [u])
    assert len(world.projectiles) == 1
    p = world.projectiles[0]
    assert p.owner == "enemy"
    assert p.velocity.length() == pytest.approx(200)
    assert p.damage == 1
    assert p.max_range == ENEMIES["utilegumadur"]["proj_range"]
    assert p.velocity.normalize().x == pytest.approx(1)


def test_utilegumadur_aim_locks_after_450_ms():
    world = make_world(player_x=20 * TILE)
    u = Utilegumadur(world, (20 * TILE - 120, CY))
    u.fsm.set_state("reposition")
    step(world, [u])                            # → windup
    step(world, [u], 27)                        # 450 ms: læst
    assert u.aim_locked
    locked = Vector2(u.aim_dir)
    world.player.pos = Vector2(world.player.pos.x, CY + 60)
    step(world, [u], 9)
    assert len(world.projectiles) == 1
    assert world.projectiles[0].velocity.normalize().angle_to(locked) == pytest.approx(0, abs=1e-6)


def test_utilegumadur_aim_follows_before_lock():
    world = make_world(player_x=20 * TILE)
    u = Utilegumadur(world, (20 * TILE - 120, CY))
    u.fsm.set_state("reposition")
    step(world, [u], 5)
    assert not u.aim_locked
    world.player.pos = Vector2(world.player.pos.x, CY + 60)
    step(world, [u])
    expected = (world.player.pos - u.pos).normalize()
    assert u.aim_dir.angle_to(expected) == pytest.approx(0, abs=1e-6)


def test_utilegumadur_cooldown_1800_ms():
    world = make_world(player_x=20 * TILE)
    u = Utilegumadur(world, (20 * TILE - 120, CY))
    u.fsm.set_state("reposition")
    throws = []
    for i in range(6 * STEPS_PER_S):
        n = len(world.projectiles)
        step(world, [u])
        if len(world.projectiles) > n:
            throws.append(i)
    assert len(throws) >= 3
    for a, b in zip(throws, throws[1:]):
        assert (b - a) * 1000 / STEPS_PER_S >= ENEMIES["utilegumadur"]["cooldown_ms"] - 1e-6


def test_utilegumadur_no_throw_without_los():
    world = make_world(player_x=20 * TILE, floor=make_floor(wall_col=17))
    u = Utilegumadur(world, (20 * TILE - 120, CY))
    u.fsm.set_state("reposition")
    step(world, [u], 3 * STEPS_PER_S)
    assert world.projectiles == []
    assert u.fsm.state == "reposition"


def test_utilegumadur_stone_hits_player():
    world = make_world(player_x=20 * TILE)
    u = Utilegumadur(world, (20 * TILE - 120, CY))
    u.fsm.set_state("reposition")
    step(world, [u], 90, projectiles=True)
    assert world.player.hp == 5


# ── Skuggabaldur ──────────────────────────────────
def test_skuggabaldur_immortal():
    world = make_world()
    s = Skuggabaldur(world, (100, CY))
    hp = s.hp
    assert s.take_damage(1000) is False
    assert world.collision.deal_damage(s, 1000) == 0
    assert s.hp == hp and not s.dead and s.alive
    s.on_flare()
    assert not s.stunned


def test_skuggabaldur_moves_through_wall_at_70():
    world = make_world(player_x=20 * TILE, floor=make_floor(wall_col=10), lit=False)
    s = Skuggabaldur(world, (6 * TILE, CY))
    x0 = s.pos.x
    step(world, [s], STEPS_PER_S)
    assert s.pos.x - x0 == pytest.approx(70, abs=1)        # enginn myrkursbónus
    step(world, [s], 2 * STEPS_PER_S)
    assert s.pos.x > 11 * TILE


def test_skuggabaldur_contact_hits_2_with_1500_ms_cooldown():
    world = make_world(player_x=200)
    world.player.max_hp = world.player.hp = 100
    s = Skuggabaldur(world, (190, CY))
    hits = []
    for i in range(4 * STEPS_PER_S):
        hp = world.player.hp
        step(world, [s])
        if world.player.hp < hp:
            assert hp - world.player.hp == 2
            hits.append(i)
    assert len(hits) >= 2
    for a, b in zip(hits, hits[1:]):
        assert (b - a) * 1000 / STEPS_PER_S >= 1500 - 1e-6


def test_skuggabaldur_flare_makes_him_flee_6000_ms():
    world = make_world(player_x=15 * TILE)
    world.player.max_hp = world.player.hp = 100
    s = Skuggabaldur(world, (15 * TILE - 30, CY))
    s.on_flare()
    d0 = s.dist_to(world.player)
    step(world, [s], 3 * STEPS_PER_S)
    d1 = s.dist_to(world.player)
    assert d1 > d0 + 100
    step(world, [s], 3 * STEPS_PER_S + 1)
    d2 = s.dist_to(world.player)
    step(world, [s], STEPS_PER_S)
    assert s.dist_to(world.player) < d2


# ── Dauði og loot ─────────────────────────────────
def test_death_event_fade_and_silver():
    world = make_world(player_x=300)
    d = Draugur(world, (100, CY))
    step(world, [d])
    d.take_damage(1000)
    d.take_damage(1000)
    killed = world.bus.of("enemy_killed")
    assert len(killed) == 1
    k = killed[0]
    assert k["enemy_id"] == "draugur" and k["elite"] is False
    assert k["lit"] is True and k["had_loot"] is False
    assert k["pos"] == Vector2(100, CY) or (k["pos"] - d.pos).length() < 1e-9
    silver = [a for kind, _, a in world.pickups if kind == "silver"]
    assert len(silver) == 1 and 1 <= silver[0] <= 2
    assert d.alive
    step(world, [d], 11)
    assert d.alive
    step(world, [d])
    assert not d.alive
    assert len(world.bus.of("enemy_killed")) == 1


def test_oil_drop_rate_20_percent():
    world = make_world(player_x=300, seed=1234)
    n = 2000
    drops = 0
    for _ in range(n):
        world.pickups = []
        d = Draugur(world, (100, CY))
        d.take_damage(1000)
        oil = [a for kind, _, a in world.pickups if kind == "oil"]
        if oil:
            assert oil == [LAMP["drop_oil"]]
            drops += 1
    assert abs(drops / n - LAMP["drop_chance"]) <= 0.03


def test_elite_drops_15_silver_and_heart():
    world = make_world(player_x=300)
    d = Draugur(world, (100, CY), elite=True)
    d.take_damage(1000)
    kinds = [(kind, a) for kind, _, a in world.pickups]
    assert ("silver", ELITE["silver"]) in kinds
    assert ("heart", 2) in kinds
    assert world.bus.of("enemy_killed")[0]["elite"] is True


def test_dead_enemy_attack_in_telegraph_removed():
    world = make_world(player_x=110)
    d = Draugur(world, (100, CY))
    d.fsm.set_state("chase")
    step(world, [d], 3)
    assert world.collision.attacks
    d.take_damage(1000)
    assert world.collision.attacks == []


# ── Teikning ──────────────────────────────────────
@pytest.fixture
def assets():
    old = Entity.assets
    Entity.assets = AssetFactory()
    yield Entity.assets
    Entity.assets = old


def _blank():
    s = pygame.Surface(VIEW)
    s.fill((0, 0, 0))
    return s


def _count_color(surf, rgb):
    mask = pygame.mask.from_threshold(surf, rgb, (1, 1, 1, 255))
    return mask.count()


def _nonblack(surf):
    mask = pygame.mask.from_threshold(surf, (0, 0, 0), (1, 1, 1, 255))
    return VIEW[0] * VIEW[1] - mask.count()


def test_draw_lit_visible_draws_sprite(assets):
    world = make_world(player_x=300)
    d = Draugur(world, (100, CY))
    step(world, [d])
    s = _blank()
    d.draw(s, (0, 0), 1.0)
    assert _nonblack(s) > 20


def test_draw_dark_only_eyes_in_emissive(assets):
    world = make_world(player_x=300, lit=False)
    d = Draugur(world, (100, CY))
    step(world, [d])
    assert not d.lit
    layer1 = _blank()
    d.draw(layer1, (0, 0), 1.0)
    assert _nonblack(layer1) == 0
    em = _blank()
    d.draw_emissive(em, (0, 0), 1.0)
    eye = pygame.Color("#7FD3E8")
    n_eyes = _count_color(em, (eye.r, eye.g, eye.b))
    assert n_eyes > 0
    assert _nonblack(em) == n_eyes


def test_draw_not_visible_draws_nothing(assets):
    world = make_world(player_x=300)
    d = Draugur(world, (100, CY))
    step(world, [d])
    world.visible = set()
    s = _blank()
    d.draw(s, (0, 0), 1.0)
    d.draw_emissive(s, (0, 0), 1.0)
    assert _nonblack(s) == 0


def test_skuggabaldur_eyes_visible_inside_wall(assets):
    world = make_world(player_x=300, floor=make_floor(wall_col=6), lit=False)
    s = Skuggabaldur(world, (6 * TILE + 8, CY))
    world.visible = set()
    step(world, [s])
    em = _blank()
    s.draw_emissive(em, (0, 0), 1.0)
    assert _nonblack(em) > 0


def test_windup_outline_blinks_white(assets):
    world = make_world(player_x=110)
    d = Draugur(world, (100, CY))
    d.fsm.set_state("chase")
    step(world, [d], 2)
    assert d.fsm.state == "windup" and d.outline_blink()
    s = _blank()
    d.draw(s, (0, 0), 1.0)
    assert _count_color(s, (255, 255, 255)) > 0


def test_utilegumadur_aim_line_drawn_in_danger(assets):
    world = make_world(player_x=20 * TILE)
    u = Utilegumadur(world, (20 * TILE - 120, CY))
    u.fsm.set_state("reposition")
    step(world, [u], 5)
    danger = pygame.Color("#FF3B4E")
    em = _blank()
    u.draw_emissive(em, (0, 0), 1.0)
    dashed = _count_color(em, (danger.r, danger.g, danger.b))
    step(world, [u], 25)
    assert u.aim_locked
    em = _blank()
    u.draw_emissive(em, (0, 0), 1.0)
    solid = _count_color(em, (danger.r, danger.g, danger.b))
    assert 0 < dashed < solid
    assert solid == pytest.approx(ENEMIES["utilegumadur"]["proj_range"], abs=3)


def test_elite_sprite_is_bigger(assets):
    world = make_world(player_x=300)
    d = Draugur(world, (100, CY), elite=True)
    assert d.sprite_image().get_width() > assets.sprite("draugur").get_width()


def test_sprite_colors_cached_rgb(assets):
    from solhvorf.config import PALETTE
    from solhvorf.sprites import SPRITES
    cols = assets.sprite_colors("draugur")
    used = {ch for row in SPRITES["draugur"]["grid"] for ch in row} - {".", "*"}
    expected = {tuple(pygame.Color(PALETTE[ch]))[:3] for ch in used}
    assert set(cols) == expected and len(cols) == len(expected)
    cols.append((1, 2, 3))                      # afrit: cache breytist ekki
    assert assets.sprite_colors("draugur") == [c for c in cols if c != (1, 2, 3)]



# ══ M7-1: Íshellar (kafli 11, Biome 2) ══════════════════════════════
from solhvorf.config import COLORS as _COLORS  # noqa: E402

COLORS_DANGER = _COLORS["danger"]
MS = 1000 / STEPS_PER_S
PLAYER_HP = 6


def run_until(world, enemies, cond, max_steps=2000):
    """Skref þar til cond() er satt; skilar fjölda skrefa."""
    for i in range(max_steps):
        if cond():
            return i
        step(world, enemies)
    raise AssertionError("ástand náðist ekki")


@pytest.mark.parametrize("enemy_id,biome,hp", [
    ("nykur", 2, 60), ("skoffin", 2, 30), ("skoffin", 3, 42),
    ("skotta", 2, 36), ("skotta", 3, 50),
])
def test_m7_hp_by_biome(enemy_id, biome, hp):
    e = ENEMY_CLASSES[enemy_id](make_world(), (100, CY), biome_index=biome)
    assert e.hp == e.max_hp == hp


def test_m7_elite_nykur_132_hp():
    e = Nykur(make_world(), (100, CY), biome_index=2, elite=True)
    assert e.hp == 132 and e.elite


def test_m7_enemy_classes_registered():
    assert ENEMY_CLASSES["nykur"] is Nykur
    assert ENEMY_CLASSES["skoffin"] is Skoffin
    assert ENEMY_CLASSES["skotta"] is Skotta


# ── Nykur ─────────────────────────────────────────
def _nykur(player_x=8 * TILE + 140, nykur_x=8 * TILE, floor=None):
    world = make_world(player_x=player_x, floor=floor)
    n = Nykur(world, (nykur_x, CY), biome_index=2)
    return world, n


def test_nykur_windup_within_150_with_los():
    world, n = _nykur()
    step(world, [n], 2)
    assert n.fsm.state == "windup"


def test_nykur_no_windup_beyond_150():
    world, n = _nykur(player_x=8 * TILE + 160)
    step(world, [n], 2)
    assert n.fsm.state == "chase"


def test_nykur_no_windup_without_los():
    floor = make_floor(wall_col=12, gap_rows=(1,))
    world, n = _nykur(player_x=14 * TILE, nykur_x=10 * TILE, floor=floor)
    n.fsm.set_state("chase")
    step(world, [n], 5)
    assert n.fsm.state == "chase"


def test_nykur_direction_locks_at_windup_start():
    world, n = _nykur()
    step(world, [n], 2)
    assert n.fsm.state == "windup"
    locked = Vector2(n.charge_dir)
    assert locked.x == pytest.approx(1)
    world.player.pos = Vector2(world.player.pos.x, CY + 60)      # Sunna færir sig
    run_until(world, [n], lambda: n.fsm.state == "charge")
    before = Vector2(n.pos)
    step(world, [n])
    moved = n.pos - before
    assert moved.y == pytest.approx(0, abs=1e-9) and moved.x > 0
    assert n.charge_dir == locked


def test_nykur_windup_600_ms_then_charges_280():
    world, n = _nykur()
    world.player.iframes_ms = 1e9
    step(world, [n], 2)
    assert n.fsm.state == "windup"
    step(world, [n], 35)
    assert n.fsm.state == "windup"
    step(world, [n])
    assert n.fsm.state == "charge"                  # 600 ms
    for _ in range(5):
        before = Vector2(n.pos)
        step(world, [n])
        assert (n.pos - before).length() == pytest.approx(280 / 60, abs=0.1)


def test_nykur_stops_at_wall_and_stuns_1200_ms():
    world, n = _nykur()
    world.player.iframes_ms = 1e9
    run_until(world, [n], lambda: n.fsm.state == "stunned")
    wall_x = (W - 1) * TILE
    assert n.pos.x + n.radius == pytest.approx(wall_x, abs=0.05)
    assert n.vulnerable_mult == 2.0
    step(world, [n], 66)                            # 1100 ms
    assert n.fsm.state == "stunned" and n.stunned
    step(world, [n], 6)                             # 1200 ms
    assert n.fsm.state == "chase" and not n.stunned
    assert n.vulnerable_mult == 1.0


def test_nykur_stun_not_1300_ms():
    world, n = _nykur()
    world.player.iframes_ms = 1e9
    run_until(world, [n], lambda: n.fsm.state == "stunned")
    step(world, [n], 78)                            # 1300 ms
    assert n.fsm.state != "stunned"


def test_nykur_takes_double_damage_only_while_wall_stunned():
    world, n = _nykur()
    world.player.iframes_ms = 1e9
    col = world.collision
    assert col.deal_damage(n, 12) == 12              # áður
    run_until(world, [n], lambda: n.fsm.state == "stunned")
    hp = n.hp
    assert col.deal_damage(n, 12) == 24              # vankaður við vegg
    assert n.hp == hp - 24
    step(world, [n], 73)
    assert not n.stunned
    assert col.deal_damage(n, 12) == 12              # eftir


def test_nykur_flare_stun_is_not_double():
    world, n = _nykur()
    n.on_flare()
    step(world, [n])
    assert n.fsm.state == "stunned"
    assert world.collision.deal_damage(n, 12) == 12


def test_nykur_hits_player_on_path_once_for_2():
    world, n = _nykur()
    p = world.player
    run_until(world, [n], lambda: n.fsm.state == "stunned")
    assert p.hp == PLAYER_HP - 2
    assert len(world.bus.of("player_hit")) == 1


def test_nykur_iframes_no_damage_one_dodge():
    world, n = _nykur()
    p = world.player
    step(world, [n], 2)
    p.iframes_ms = 1e9
    run_until(world, [n], lambda: n.fsm.state == "stunned")
    assert p.hp == PLAYER_HP
    assert len(world.bus.of("iframe_dodge")) == 1


def test_nykur_warning_does_not_hurt():
    world, n = _nykur()
    p = world.player
    step(world, [n], 2)
    assert n.warning is not None and n.warning.damage == 0
    assert n.warning not in world.collision.attacks
    assert n.warning.width == pytest.approx(2 * n.radius)
    for _ in range(35):
        step(world, [n])
        assert p.hp == PLAYER_HP
    assert world.bus.of("iframe_dodge") == []
    assert world.bus.of("player_hit") == []


def _ice_floor():
    f = Floor(W, H)
    f.fill_rect(1, 1, W - 2, H - 2, T_ICE)
    return f


def test_nykur_does_not_slide_on_ice():
    dists = []
    for floor in (make_floor(), _ice_floor()):
        world, n = _nykur(player_x=25 * TILE, nykur_x=3 * TILE, floor=floor)
        n.fsm.set_state("chase")
        start = Vector2(n.pos)
        step(world, [n], STEPS_PER_S)
        assert n.fsm.state == "chase"
        dists.append((n.pos - start).length())
    assert dists[0] == pytest.approx(45, abs=0.5)
    assert dists[1] == pytest.approx(dists[0], abs=1e-6)


# ── Skoffín ───────────────────────────────────────
def _skoffin(player_x=None, sk_x=4 * TILE, floor=None):
    player_x = sk_x + 150 if player_x is None else player_x
    world = make_world(player_x=player_x, floor=floor)
    s = Skoffin(world, (sk_x, CY), biome_index=2)
    return world, s


def _beams(world):
    return [a for a in world.collision.attacks if a.shape == "segment"]


def test_skoffin_never_moves():
    world, s = _skoffin()
    world.player.iframes_ms = 1e9
    start = Vector2(s.pos)
    step(world, [s], 5 * STEPS_PER_S)
    assert s.pos == start


def test_skoffin_aims_900_ms_then_fires_and_hits_still_player():
    world, s = _skoffin()
    step(world, [s])
    assert s.fsm.state == "windup"
    step(world, [s], 53)
    assert s.fsm.state == "windup" and world.player.hp == PLAYER_HP
    step(world, [s])                                # 900 ms
    assert s.fsm.state == "attack"
    beams = _beams(world)
    assert len(beams) == 1
    b = beams[0]
    assert b.damage == 1 and b.width == ENEMIES["skoffin"]["beam_width"]
    assert world.player.hp == PLAYER_HP - 1


def test_skoffin_line_locks_after_600_ms():
    world, s = _skoffin()
    step(world, [s])                                # → windup
    step(world, [s], 35)
    assert not s.aim_locked                         # 583 ms
    step(world, [s])
    assert s.aim_locked                             # 600 ms
    locked = Vector2(s.aim_dir)
    world.player.pos = Vector2(world.player.pos.x, CY + 30)      # út úr læstu línunni
    step(world, [s], 18)
    assert s.fsm.state == "attack"
    assert s.aim_dir == locked
    assert world.player.hp == PLAYER_HP


def test_skoffin_line_follows_before_lock():
    world, s = _skoffin()
    step(world, [s], 5)
    assert not s.aim_locked
    world.player.pos = Vector2(world.player.pos.x, CY + 30)
    step(world, [s])
    expected = (world.player.pos - s.pos).normalize()
    assert s.aim_dir.angle_to(expected) == pytest.approx(0, abs=1e-6)


def test_skoffin_cooldown_2200_ms():
    world, s = _skoffin()
    world.player.iframes_ms = 1e9
    shots = []
    for i in range(10 * STEPS_PER_S):
        n = len(_beams(world))
        step(world, [s])
        if len(_beams(world)) > n or (s.fsm.state == "attack" and s.fsm.time_ms < 1e-6):
            shots.append(i)
    shots = sorted(set(shots))
    assert len(shots) >= 3
    for a, b in zip(shots, shots[1:]):
        assert (b - a) * MS >= ENEMIES["skoffin"]["cooldown_ms"] - 1e-6


def test_skoffin_not_beyond_240():
    world, s = _skoffin(player_x=4 * TILE + 250)
    step(world, [s], 3 * STEPS_PER_S)
    assert s.fsm.state == "idle" and _beams(world) == []


def test_skoffin_not_without_los():
    world, s = _skoffin(player_x=4 * TILE + 150, floor=make_floor(wall_col=8))
    step(world, [s], 3 * STEPS_PER_S)
    assert s.fsm.state == "idle" and _beams(world) == []


def test_skoffin_beam_max_220():
    world, s = _skoffin(player_x=4 * TILE + 200)
    world.player.iframes_ms = 1e9
    run_until(world, [s], lambda: bool(_beams(world)))
    b = _beams(world)[0]
    assert (b.p1 - b.p0).length() == pytest.approx(220)


def test_skoffin_beam_stops_at_wall():
    world, s = _skoffin(sk_x=3 * TILE + 8, player_x=3 * TILE + 108,
                        floor=make_floor(wall_col=12))
    world.player.iframes_ms = 1e9
    run_until(world, [s], lambda: bool(_beams(world)))
    b = _beams(world)[0]
    assert b.p1.x == pytest.approx(12 * TILE, abs=1e-6)


def test_skoffin_flare_blinds_4000_ms_and_cancels_aim():
    world, s = _skoffin()
    world.player.iframes_ms = 1e9
    step(world, [s], 10)
    assert s.fsm.state == "windup"
    s.on_flare()
    assert s.fsm.state != "windup" and s.blinded
    for _ in range(int(4000 / MS) - 1):
        step(world, [s])
        assert _beams(world) == []
        assert s.fsm.state != "windup"
    run_until(world, [s], lambda: bool(_beams(world)), max_steps=200)
    assert not s.blinded


def test_skoffin_dash_iframes_dodge_beam():
    world, s = _skoffin()
    p = world.player
    step(world, [s], 54)
    assert s.fsm.state == "windup"
    p.iframes_ms = 200                              # eins og Dash-i-frames
    step(world, [s])
    assert _beams(world)
    assert p.hp == PLAYER_HP
    assert len(world.bus.of("iframe_dodge")) == 1


def test_skoffin_real_dash_dodges_beam():
    world, s = _skoffin()
    p = world.player
    step(world, [s], 54)
    assert s.fsm.state == "windup"
    p.move_input = Vector2(0, 1)
    assert p.dash()                                 # Dash á síðustu stundu
    p.move_input = Vector2(0, 0)
    step(world, [s])
    assert _beams(world)
    assert p.hp == PLAYER_HP
    assert len(world.bus.of("iframe_dodge")) == 1


# ── Skotta ────────────────────────────────────────
def _skotta(dist=130, floor=None):
    world = make_world(player_x=15 * TILE, floor=floor)
    s = Skotta(world, (15 * TILE - dist, CY), biome_index=2)
    s.fsm.set_state("reposition")
    return world, s


def test_skotta_keeps_100_160_from_far():
    world, s = _skotta(dist=200)
    run_until(world, [s], lambda: s.fsm.state == "windup", max_steps=600)
    assert 100 <= s.dist_to(world.player) <= 160


def test_skotta_keeps_100_160_from_close():
    world, s = _skotta(dist=75)
    run_until(world, [s], lambda: s.fsm.state == "windup", max_steps=600)
    assert 100 <= s.dist_to(world.player) <= 160


def test_skotta_cloud_after_700_ms_where_player_stood():
    world, s = _skotta()
    step(world, [s])
    assert s.fsm.state == "windup"
    stood = Vector2(world.player.pos)
    assert s.warning is not None and s.warning.damage == 0
    assert s.warning.radius == 36 and s.warning not in world.collision.attacks
    world.player.pos = Vector2(stood.x, stood.y + 50)            # Sunna færir sig
    step(world, [s], 41)
    assert world.zones == []
    step(world, [s])                                # 700 ms
    assert len(world.zones) == 1
    z = world.zones[0]
    assert z.kind == "cold" and z.radius == 36 and z.pos == stood
    assert z.drain == 6 and z.slow == pytest.approx(0.2) and z.source is s


def test_skotta_cloud_lives_4000_ms():
    world, s = _skotta()
    run_until(world, [s], lambda: bool(world.zones))
    z = world.zones[0]
    step(world, [], int(4000 / MS) - 2)
    assert z in world.zones
    step(world, [], 2)
    assert z not in world.zones


def test_skotta_cast_cooldown_3500_and_never_hurts():
    world, s = _skotta()
    p = world.player
    casts = []
    for i in range(12 * STEPS_PER_S):
        n = len(world.zones)
        step(world, [s])
        p.pos = Vector2(15 * TILE, CY)
        if len(world.zones) > n:
            casts.append(i)
    assert len(casts) >= 3
    for a, b in zip(casts, casts[1:]):
        assert (b - a) * MS >= ENEMIES["skotta"]["cooldown_ms"] - 1e-6
    assert p.hp == PLAYER_HP
    assert world.bus.of("player_hit") == []


def test_skotta_blinks_140_from_player_and_cooldown_4000():
    world, s = _skotta()
    p = world.player
    p.pos = s.pos + Vector2(40, 0)                  # innan 60 px
    step(world, [s])
    assert s.dist_to(p) == pytest.approx(140, abs=2)
    floor = world.floor
    tx, ty = floor.tile_at(s.pos)
    assert floor.is_floor_tile(tx, ty) and not floor.is_wall(tx, ty)
    assert s.invulnerable
    assert world.collision.deal_damage(s, 5) == 0   # ósnertanleg í 150 ms
    first = Vector2(s.pos)
    for _ in range(round(4000 / MS) - 1):
        p.pos = s.pos + Vector2(40, 0)
        step(world, [s])
        assert s.dist_to(first) < 30                # ekki aftur fyrr en eftir 4000 ms
    p.pos = s.pos + Vector2(40, 0)
    step(world, [s])                                # 4000 ms
    assert s.dist_to(p) == pytest.approx(140, abs=2)


def test_skotta_untouchable_only_150_ms():
    world, s = _skotta()
    world.player.pos = s.pos + Vector2(40, 0)
    step(world, [s])
    step(world, [s], 9)
    assert not s.invulnerable
    assert world.collision.deal_damage(s, 5) == 5


def test_skotta_blink_cancels_windup():
    world, s = _skotta()
    step(world, [s])
    assert s.fsm.state == "windup" and s.warning is not None
    world.player.pos = s.pos + Vector2(40, 0)
    step(world, [s])
    assert s.fsm.state == "reposition" and s.warning is None
    step(world, [s], 30)
    assert world.zones == []                        # Kuldaskýið féll niður


# ── Kuldaský og lampinn ───────────────────────────
def _cloud_world(cloud_at=None, clouds=1, radius=36):
    world = make_world(player_x=10 * TILE)
    p = world.player
    p.lantern.drain_mult = 1.0
    pos = Vector2(p.pos) if cloud_at is None else Vector2(cloud_at)
    for _ in range(clouds):
        world.add_zone(kind="cold", pos=pos, radius=radius, ms=60000, drain=6, slow=0.2)
    return world, p


def test_cloud_drains_6_per_s_extra():
    world, p = _cloud_world()
    oil = p.lantern.oil
    step(world, [], STEPS_PER_S)
    assert oil - p.lantern.oil == pytest.approx(6.4, abs=0.05)


def test_two_overlapping_clouds_still_6_per_s():
    world, p = _cloud_world(clouds=2)
    oil = p.lantern.oil
    step(world, [], STEPS_PER_S)
    assert oil - p.lantern.oil == pytest.approx(6.4, abs=0.05)


def test_outside_cloud_normal_drain_and_speed():
    world, p = _cloud_world(cloud_at=(3 * TILE, CY))
    oil = p.lantern.oil
    p.move_input = Vector2(1, 0)
    step(world, [], 2)
    assert p.velocity.length() == pytest.approx(90)
    step(world, [], STEPS_PER_S - 2)
    assert oil - p.lantern.oil == pytest.approx(0.4, abs=0.05)


def test_cloud_slows_walk_to_72():
    world, p = _cloud_world(radius=400)
    step(world, [])
    p.move_input = Vector2(1, 0)
    for _ in range(30):
        step(world, [])
        assert p.velocity.length() == pytest.approx(72)


def test_cloud_slow_does_not_slow_dash():
    world, p = _cloud_world(radius=400)
    step(world, [])
    p.move_input = Vector2(1, 0)
    start = Vector2(p.pos)
    assert p.dash()
    while p.state == "dash":
        step(world, [])
    assert (p.pos - start).length() >= PLAYER_DASH - 1


PLAYER_DASH = 64


def test_cloud_slow_ends_after_leaving():
    world, p = _cloud_world(radius=10)
    step(world, [])
    p.pos = p.pos + Vector2(100, 0)
    p.move_input = Vector2(1, 0)
    step(world, [], 3)
    assert p.velocity.length() == pytest.approx(90)


def test_lantern_boost_drain_doubles_2000_ms():
    lantern = Player(Vector2(100, 100), make_floor()).lantern
    lantern.boost_drain(2.0, 2000)
    oil = lantern.oil
    for _ in range(2 * STEPS_PER_S):
        lantern.update(FIXED_DT)
    assert oil - lantern.oil == pytest.approx(1.6, abs=1e-6)
    oil = lantern.oil
    for _ in range(STEPS_PER_S):
        lantern.update(FIXED_DT)
    assert oil - lantern.oil == pytest.approx(0.4, abs=1e-6)


# ── Teikning ──────────────────────────────────────
def test_m7_enemies_draw_with_telegraphs(assets):
    surf, em = _blank(), _blank()
    for cls in (Nykur, Skoffin, Skotta):
        world = make_world(player_x=8 * TILE + 120)
        e = cls(world, (8 * TILE, CY), biome_index=2)
        if cls is Skotta:
            e.fsm.set_state("reposition")
        step(world, [e], 3)
        assert e.fsm.state == "windup"
        e.draw(surf, (0, 0), 1.0)
        em.fill((0, 0, 0))
        e.draw_emissive(em, (0, 0), 1.0)
        assert _count_color(em, pygame.Color(COLORS_DANGER)[:3]) > 0


def test_nykur_stunned_draws_stars(assets):
    world, n = _nykur()
    world.player.iframes_ms = 1e9
    run_until(world, [n], lambda: n.fsm.state == "stunned")
    em = _blank()
    n.draw_emissive(em, (0, 0), 1.0)
    assert _nonblack(em)


def test_blinded_skoffin_has_no_eyes_in_emissive(assets):
    world, s = _skoffin()
    em = _blank()
    s.draw_emissive(em, (0, 0), 1.0)
    eye = pygame.Color("#FF3B4E")[:3]
    assert _count_color(em, eye) > 0
    s.on_flare()
    s.stun_ms = 0
    em.fill((0, 0, 0))
    s.draw_emissive(em, (0, 0), 1.0)
    assert _count_color(em, eye) == 0
    surf = _blank()
    s.draw(surf, (0, 0), 1.0)
    assert _count_color(surf, eye) == 0


def test_cloud_draws_red_ring_and_mist():
    em = _blank()
    z = Zone("cold", (100, 100), 36, 4000, drain=6, slow=0.2)
    z.draw_emissive(em, (0, 0))
    danger = pygame.Color(COLORS_DANGER)[:3]
    assert _count_color(em, danger) > 0
    assert any(tuple(em.get_at((x, 100)))[:3] == tuple(danger) for x in range(133, 138))
    inner = tuple(em.get_at((100 + 25, 100)))[:3]
    assert inner != (0, 0, 0) and inner != tuple(danger)        # móðan



# ══ M7-2: Grýluhellir (kafli 11, Biome 3) ═══════════════════════════
import math  # noqa: E402

from solhvorf.entities.enemies import (Hurdaskellir, Kertasnikir, Ketkrokur,  # noqa: E402
                                       Stufur)
from solhvorf.entities.props import Brazier  # noqa: E402


@pytest.mark.parametrize("cls,hp", [(Stufur, 10), (Hurdaskellir, 110), (Ketkrokur, 50),
                                    (Kertasnikir, 20)])
def test_m7_2_hp(cls, hp):
    e = cls(make_world(), (100, CY), biome_index=3)
    assert e.hp == e.max_hp == hp


def test_m7_2_elite_hurdaskellir_242_hp():
    e = Hurdaskellir(make_world(), (100, CY), biome_index=3, elite=True)
    assert e.hp == 242


def test_m7_2_enemy_classes_registered():
    assert ENEMY_CLASSES["stufur"] is Stufur
    assert ENEMY_CLASSES["hurdaskellir"] is Hurdaskellir
    assert ENEMY_CLASSES["ketkrokur"] is Ketkrokur
    assert ENEMY_CLASSES["kertasnikir"] is Kertasnikir


# ── Stúfur ────────────────────────────────────────
def _stufur(dist=10, seed=1):
    world = make_world(player_x=8 * TILE + dist, seed=seed)
    s = Stufur(world, (8 * TILE, CY), biome_index=3)
    s.fsm.set_state("chase")
    return world, s


def test_stufur_bites_after_250_ms_within_12_for_1():
    world, s = _stufur(dist=10)
    p = world.player
    step(world, [s])
    assert s.fsm.state == "windup"
    for _ in range(14):                             # < 250 ms
        step(world, [s])
        assert p.hp == PLAYER_HP
    step(world, [s], 2)                             # 250 ms
    assert p.hp == PLAYER_HP - 1
    assert len(world.bus.of("player_hit")) == 1


def test_stufur_no_windup_beyond_12():
    world, s = _stufur(dist=20)
    step(world, [s])
    assert s.fsm.state == "chase"


def test_stufur_recover_400_ms():
    world, s = _stufur(dist=10)
    world.player.iframes_ms = 1e9
    run_until(world, [s], lambda: s.fsm.state == "recover")
    step(world, [s], 23)
    assert s.fsm.state == "recover"
    step(world, [s])
    assert s.fsm.state != "recover"                 # 400 ms


def _zigzag_run(seed, dist=200, steps=2 * STEPS_PER_S):
    world, s = _stufur(dist=dist, seed=seed)
    world.player.iframes_ms = 1e9
    dev = 0.0
    reached = False
    for _ in range(steps):
        step(world, [s])
        dev = max(dev, abs(s.pos.y - CY))           # hornrétt á beinu línuna (x-ás)
        reached = reached or s.fsm.state == "windup"
    return dev, reached


@pytest.mark.parametrize("seed", range(6))
def test_stufur_zigzags_8_to_22_px_but_reaches_player(seed):
    dev, reached = _zigzag_run(seed)
    assert reached
    assert 8 <= dev <= 22


def test_stufur_direction_flips_every_500_ms():
    world, s = _stufur(dist=300)
    world.player.iframes_ms = 1e9
    s.zigzag_ms, s.zigzag_sign = 0.0, 1
    signs = []
    for _ in range(int(1.6 * STEPS_PER_S)):
        before = Vector2(s.pos)
        step(world, [s])
        signs.append(1 if s.pos.y > before.y else -1)
    flips = [i for i in range(1, len(signs)) if signs[i] != signs[i - 1]]
    assert len(flips) == 3
    assert [b - a for a, b in zip(flips, flips[1:])] == [30, 30]    # á 500 ms fresti
    # θ = asin(40 / 120): hliðarhraðinn 40 px/s gefur 20 px á hverjum 500 ms legg
    # miðað við stefnuna að Sunnu (hún snýst aðeins á meðan, svo færslan miðað við
    # upphaflegu línuna er aðeins minni).
    assert s.zigzag_angle(120) == pytest.approx(math.degrees(math.asin(40 / 120)))
    world, s = _stufur(dist=300)
    s.zigzag_ms, s.zigzag_sign = 0.0, 1
    y0 = s.pos.y
    step(world, [s], 29)
    assert 15 <= s.pos.y - y0 <= 20.5


def test_stufur_two_phases_differ_after_1_s():
    world, a = _stufur(dist=200)
    b = Stufur(world, (8 * TILE, CY), biome_index=3)
    b.fsm.set_state("chase")
    a.zigzag_ms, a.zigzag_sign = 0.0, 1
    b.zigzag_ms, b.zigzag_sign = 250.0, -1
    for _ in range(STEPS_PER_S):
        world.player.update(FIXED_DT)
        a.update(FIXED_DT)
        b.update(FIXED_DT)
    assert (a.pos - b.pos).length() > 1.0


def test_stufur_phase_from_rng():
    world = make_world()
    phases = {(round(e.zigzag_ms, 6), e.zigzag_sign)
              for e in (Stufur(world, (100, CY)) for _ in range(3))}
    assert len(phases) == 3


@pytest.mark.parametrize("lit,speed", [(True, 120), (False, 150)])
def test_stufur_speed_unchanged_by_zigzag(lit, speed):
    world = make_world(player_x=8 * TILE + 300, lit=lit)
    s = Stufur(world, (8 * TILE, CY), biome_index=3)
    s.fsm.set_state("chase")
    step(world, [s])
    for _ in range(60):
        before = Vector2(s.pos)
        step(world, [s])
        assert (s.pos - before).length() * STEPS_PER_S == pytest.approx(speed, abs=1)


def test_stufur_no_zigzag_without_los():
    floor = make_floor(wall_col=12, gap_rows=(1,))
    world = make_world(player_x=14 * TILE, floor=floor)
    s = Stufur(world, (10 * TILE, CY), biome_index=3)
    s.fsm.set_state("chase")
    t0, sign0 = s.zigzag_ms, s.zigzag_sign
    step(world, [s], 40)
    assert (s.zigzag_ms, s.zigzag_sign) == (t0, sign0)


# ── Hurðaskellir ──────────────────────────────────
def _hurdaskellir(dist=40, braziers=()):
    world = make_world(player_x=10 * TILE + dist)
    h = Hurdaskellir(world, (10 * TILE, CY), biome_index=3)
    world.braziers = list(braziers)
    return world, h


def test_hurdaskellir_windup_within_44():
    world, h = _hurdaskellir(dist=40)
    step(world, [h], 2)
    assert h.fsm.state == "windup"
    world, h = _hurdaskellir(dist=50)
    step(world, [h], 2)
    assert h.fsm.state == "chase"


def test_hurdaskellir_slams_after_800_ms_and_warning_does_not_hurt():
    world, h = _hurdaskellir(dist=40)
    p = world.player
    step(world, [h], 2)
    assert h.fsm.state == "windup"
    assert h.warning is not None and h.warning.damage == 0
    assert h.warning.radius == ENEMIES["hurdaskellir"]["wave_radius"]
    assert h.warning not in world.collision.attacks
    step(world, [h], 47)
    assert h.fsm.state == "windup" and p.hp == PLAYER_HP
    step(world, [h])
    assert h.fsm.state == "slam"                    # 800 ms


def _until_slam(world, h):
    h.fsm.set_state("windup")
    run_until(world, [h], lambda: h.fsm.state == "slam")


def test_hurdaskellir_ring_grows_0_to_56_in_300_ms():
    world, h = _hurdaskellir(dist=200)
    _until_slam(world, h)
    wave = h.wave
    assert wave.shape == "ring" and wave.radius == 0
    assert wave in world.collision.attacks
    radii = []
    while h.fsm.state == "slam":
        step(world, [h])
        if wave.phase == "active":
            radii.append((wave.time_ms, wave.radius))
    half = [r for t, r in radii if abs(t - 150) < 9]
    assert half and half[0] == pytest.approx(28, abs=2)
    assert max(r for _, r in radii) == pytest.approx(56, abs=4)
    assert all(r <= 56 for _, r in radii)
    assert all(b >= a for (_, a), (_, b) in zip(radii, radii[1:]))
    assert wave not in world.collision.attacks


def test_hurdaskellir_ring_hits_at_40_px_for_2_not_before():
    world, h = _hurdaskellir(dist=40)
    p = world.player
    _until_slam(world, h)
    hit_radius = None
    while h.fsm.state == "slam":
        step(world, [h])
        if p.hp < PLAYER_HP and hit_radius is None:
            hit_radius = h.wave.radius
    assert p.hp == PLAYER_HP - 2
    assert len(world.bus.of("player_hit")) == 1
    assert hit_radius >= 40 - 4 - p.radius - 1e-6     # ekki fyrr en gjörðin nær henni


def test_hurdaskellir_ring_misses_at_70_px():
    world, h = _hurdaskellir(dist=70)
    _until_slam(world, h)
    step(world, [h], 30)
    assert world.player.hp == PLAYER_HP
    assert world.bus.of("iframe_dodge") == []


def test_hurdaskellir_ring_iframes_one_dodge():
    world, h = _hurdaskellir(dist=40)
    world.player.iframes_ms = 1e9
    _until_slam(world, h)
    step(world, [h], 30)
    assert world.player.hp == PLAYER_HP
    dodges = world.bus.of("iframe_dodge")
    assert len(dodges) == 1 and dodges[0]["source_id"] == "hurdaskellir"


def test_hurdaskellir_snuffs_braziers_within_80():
    floor = make_floor()
    near = Brazier((10 * TILE - 60, CY), floor, lit=True)
    far = Brazier((10 * TILE - 100, CY), floor, lit=True)
    world, h = _hurdaskellir(dist=40, braziers=(near, far))
    world.player.iframes_ms = 1e9
    h.fsm.set_state("windup")
    step(world, [h], 47)
    assert near.lit and far.lit
    run_until(world, [h], lambda: h.fsm.state == "slam")
    assert not near.lit and far.lit


def test_hurdaskellir_recovers_still_1000_ms():
    world, h = _hurdaskellir(dist=40)
    world.player.iframes_ms = 1e9
    _until_slam(world, h)
    run_until(world, [h], lambda: h.fsm.state == "recover")
    pos = Vector2(h.pos)
    for _ in range(59):
        step(world, [h])
        assert h.fsm.state == "recover" and h.pos == pos
    assert world.collision.deal_damage(h, 12) == 12     # varnarlaus: venjulegt damage
    step(world, [h])
    assert h.fsm.state != "recover"                 # 1000 ms


# ── Ketkrókur ─────────────────────────────────────
def _ketkrokur(dist=120, k_x=8 * TILE, floor=None):
    world = make_world(player_x=k_x + dist, floor=floor)
    k = Ketkrokur(world, (k_x, CY), biome_index=3)
    k.fsm.set_state("chase")
    return world, k


def test_ketkrokur_aims_700_ms_within_150_with_los():
    world, k = _ketkrokur(dist=140)
    step(world, [k])
    assert k.fsm.state == "windup"
    step(world, [k], 41)
    assert k.fsm.state == "windup"
    step(world, [k])
    assert k.fsm.state == "hook"                    # 700 ms


def test_ketkrokur_no_windup_beyond_150_or_without_los():
    world, k = _ketkrokur(dist=170)
    step(world, [k])
    assert k.fsm.state == "chase"
    floor = make_floor(wall_col=12, gap_rows=(1,))
    world, k = _ketkrokur(dist=4 * TILE, k_x=10 * TILE + 8, floor=floor)
    step(world, [k], 3)
    assert k.fsm.state == "chase"


def _hook_and_dodge(world, k):
    """Sunna víkur af línunni um leið og stefnan læsist."""
    run_until(world, [k], lambda: k.fsm.state == "hook")
    world.player.pos = Vector2(world.player.pos.x, CY + 80)


def test_ketkrokur_hook_320_px_s_max_150():
    world, k = _ketkrokur(dist=140)
    _hook_and_dodge(world, k)
    dists = []
    while k.fsm.state == "hook":
        step(world, [k])
        dists.append(k.hook_dist)
    steps = [b - a for a, b in zip(dists, dists[1:-1])]
    assert steps and all(s == pytest.approx(320 / 60) for s in steps)
    assert max(dists) == pytest.approx(150)
    assert k.fsm.state == "recover"
    assert world.player.state == "move"


def test_ketkrokur_hook_stops_at_wall():
    wall_x = (W - 1) * TILE
    world, k = _ketkrokur(dist=60, k_x=wall_x - 100)
    _hook_and_dodge(world, k)
    tips = []
    while k.fsm.state == "hook":
        step(world, [k])
        tips.append(Vector2(k.hook_tip))
    assert max(t.x for t in tips) == pytest.approx(wall_x, abs=0.01)
    assert k.hook_max == pytest.approx(100, abs=0.01)


def test_ketkrokur_hit_pulls_roots_then_swings():
    world, k = _ketkrokur(dist=120)
    p = world.player
    run_until(world, [k], lambda: k.fsm.state == "pull")
    assert p.state == "hooked" and p.hooked_by is k
    assert p.hp == PLAYER_HP                        # krókurinn meiðir ekki
    stop = k.radius + p.radius + 2
    p.move_input = Vector2(1, 0)
    while p.hook_root_ms is None:
        before = Vector2(p.pos)
        gap = (k.pos - p.pos).length() - stop
        assert not p.dash()
        step(world, [k])
        moved = (p.pos - before).length()
        assert moved == pytest.approx(min(260 / 60, gap), abs=1e-3)
        assert p.pos.x < before.x                   # að honum, ekki eftir move_input
    assert (k.pos - p.pos).length() <= stop + 1e-3
    pos = Vector2(p.pos)
    for _ in range(23):
        step(world, [k])
        assert p.state == "hooked" and p.pos == pos
    p.move_input = Vector2(0, 0)
    step(world, [k])
    assert p.state == "move"                        # 400 ms
    assert k.fsm.state == "attack"
    for _ in range(17):                             # < 300 ms
        step(world, [k])
        assert p.hp == PLAYER_HP
    step(world, [k])                                # 300 ms
    assert p.hp == PLAYER_HP - 1
    run_until(world, [k], lambda: k.fsm.state == "recover")


def test_ketkrokur_swing_misses_if_player_walks_away():
    world, k = _ketkrokur(dist=120)
    p = world.player
    run_until(world, [k], lambda: k.fsm.state == "attack")
    p.move_input = Vector2(1, 0)
    run_until(world, [k], lambda: k.fsm.state == "recover")
    assert p.hp == PLAYER_HP


def test_ketkrokur_hook_misses_in_dash_iframes_one_dodge():
    world, k = _ketkrokur(dist=120)
    p = world.player
    run_until(world, [k], lambda: k.fsm.state == "hook")
    assert p.dash()                                 # Dash-i-frames
    p.dash_left_ms = 0.0                            # Sunna stendur kyrr á línunni
    p.state = "move"
    p.iframes_ms = 1e9
    run_until(world, [k], lambda: k.fsm.state != "hook")
    assert k.fsm.state == "recover"
    assert p.state == "move" and p.hooked_by is None
    dodges = world.bus.of("iframe_dodge")
    assert len(dodges) == 1 and dodges[0]["source_id"] == "ketkrokur"
    assert p.hp == PLAYER_HP


def test_ketkrokur_cooldown_3000_ms():
    world, k = _ketkrokur(dist=120)
    world.player.iframes_ms = 1e9
    starts = []
    prev = k.fsm.state
    for i in range(9 * STEPS_PER_S):
        step(world, [k])
        if k.fsm.state == "hook" and prev != "hook":
            starts.append(i)
        prev = k.fsm.state
    assert len(starts) >= 2
    for a, b in zip(starts, starts[1:]):
        assert (b - a) * MS >= 3000 - 1e-6


def test_ketkrokur_death_while_pulling_releases_same_step():
    world, k = _ketkrokur(dist=120)
    p = world.player
    run_until(world, [k], lambda: k.fsm.state == "pull")
    step(world, [k], 3)
    assert p.state == "hooked"
    world.collision.deal_damage(k, 1000)
    assert k.dead and p.state == "move" and p.hooked_by is None


def test_ketkrokur_stun_while_rooted_releases():
    world, k = _ketkrokur(dist=120)
    p = world.player
    run_until(world, [k], lambda: p.hook_root_ms is not None)
    k.on_flare()
    step(world, [k])
    assert p.state == "move"


def test_ketkrokur_draws_aim_line_and_chain(assets):
    from solhvorf.config import PALETTE
    world, k = _ketkrokur(dist=120)
    step(world, [k], 3)
    assert k.fsm.state == "windup"
    em = _blank()
    k.draw_emissive(em, (0, 0), 1.0)
    assert _count_color(em, pygame.Color(COLORS_DANGER)[:3]) >= 100
    run_until(world, [k], lambda: k.fsm.state == "hook")
    world.player.pos = Vector2(world.player.pos.x, CY + 80)
    step(world, [k], 10)
    em = _blank()
    k.draw_emissive(em, (0, 0), 1.0)
    assert _count_color(em, pygame.Color(PALETTE["s"])[:3]) >= 20


# ── Kertasníkir ───────────────────────────────────
def _kertasnikir(braziers=(), player_x=25 * TILE):
    world = make_world(player_x=player_x)
    k = Kertasnikir(world, (10 * TILE, CY))
    world.braziers = list(braziers)
    return world, k


def test_kertasnikir_is_tilberi():
    world, k = _kertasnikir()
    assert isinstance(k, Tilberi)
    assert k.threat == 0


def test_kertasnikir_runs_to_nearest_lit_and_snuffs_after_2000_ms():
    floor = make_floor()
    near = Brazier((6 * TILE, CY), floor, lit=True)
    other = Brazier((18 * TILE, CY), floor, lit=True)
    world, k = _kertasnikir(braziers=(other, near))
    run_until(world, [k], lambda: (k.pos - near.pos).length() <= 14)
    assert k.pos.x < 10 * TILE                      # fór að næsta (til vinstri)
    step(world, [k], 114)                           # 1900 ms
    assert near.lit
    step(world, [k], 6)                             # 2000 ms
    assert not near.lit and other.lit
    run_until(world, [k], lambda: (k.pos - other.pos).length() <= 14)
    step(world, [k], 120)
    assert not other.lit
    assert world.player.lantern.oil == pytest.approx(100)


def test_kertasnikir_picks_new_if_target_snuffed_elsewhere():
    floor = make_floor()
    near = Brazier((6 * TILE, CY), floor, lit=True)
    other = Brazier((18 * TILE, CY), floor, lit=True)
    world, k = _kertasnikir(braziers=(near, other))
    step(world, [k], 10)
    assert k.target_brazier is near
    near.snuff()
    step(world, [k], 2)
    assert k.target_brazier is other


def test_kertasnikir_steals_15_when_nothing_lit():
    floor = make_floor()
    dark = Brazier((6 * TILE, CY), floor, lit=False)
    world, k = _kertasnikir(braziers=(dark,), player_x=14 * TILE)
    oil0 = world.player.lantern.oil
    assert run_until_flee(world, k)
    assert world.player.lantern.oil == pytest.approx(oil0 - 15)
    assert k.has_loot
    d0 = k.dist_to(world.player)
    step(world, [k], 30)
    assert k.dist_to(world.player) > d0


def test_kertasnikir_death_gives_10_oil_without_loot():
    world, k = _kertasnikir()
    world.player.lantern.oil = 50.0
    k.take_damage(1000)
    assert world.player.lantern.oil == pytest.approx(60)
    assert [kind for kind, _, _ in world.pickups if kind == "silver"] == []
    killed = world.bus.of("enemy_killed")
    assert len(killed) == 1 and killed[0]["had_loot"] is False


def test_kertasnikir_death_with_loot_gives_only_10():
    world, k = _kertasnikir(player_x=14 * TILE)
    world.player.lantern.oil = 50.0
    assert run_until_flee(world, k)
    assert world.player.lantern.oil == pytest.approx(35)
    k.take_damage(1000)
    assert world.player.lantern.oil == pytest.approx(45)  # ekki 35 + 20 + 10
    killed = world.bus.of("enemy_killed")
    assert killed[0]["had_loot"] is True
    assert [kind for kind, _, _ in world.pickups if kind == "silver"] == []


# ── Elite og teikning ─────────────────────────────
def test_elite_hurdaskellir_uses_leppaludi_sprite(assets):
    world = make_world()
    h = Hurdaskellir(world, (100, CY), biome_index=3, elite=True)
    assert h.sprite == "leppaludi"
    assert Hurdaskellir(world, (100, CY), biome_index=3).sprite == "hurdaskellir"
    assert Draugur(world, (100, CY), elite=True).sprite == "draugur"
    assert h.sprite_image().get_width() > assets.sprite("leppaludi").get_width()


def test_hurdaskellir_warning_drawn(assets):
    world, h = _hurdaskellir(dist=40)
    step(world, [h], 10)
    em = _blank()
    h.draw_emissive(em, (0, 0), 1.0)
    assert _count_color(em, pygame.Color(COLORS_DANGER)[:3]) > 0


def test_nykur_warning_is_thin_line(assets):
    world, n = _nykur()
    step(world, [n], 2)
    assert n.fsm.state == "windup"
    em = _blank()
    n.draw_emissive(em, (0, 0), 1.0)
    danger = tuple(pygame.Color(COLORS_DANGER)[:3])
    wall_x = (W - 1) * TILE
    y = int(CY)
    xs = range(int(n.pos.x) + 16, wall_x - 2)
    on_line = sum(1 for x in xs if tuple(em.get_at((x, y)))[:3] == danger)
    assert on_line >= len(xs) - 2
    for dy in (-6, 6):
        assert all(tuple(em.get_at((x, y + dy)))[:3] != danger for x in xs)


def test_kertasnikir_in_hall_picks_hall_brazier_even_if_outside_one_is_nearer():
    from solhvorf.world.room import Room
    world, k = _kertasnikir()
    floor = world.floor
    hall = Room(0, 8, 1, 14, H - 2, (7, 0, 16, H), "boss")
    floor.rooms = [hall]
    outside = Brazier((6 * TILE, CY), floor, lit=True)      # 4 tiles frá honum, utan salar
    inside = Brazier((18 * TILE, CY), floor, lit=True)      # 8 tiles, í salnum
    world.braziers = [outside, inside]
    assert floor.room_at(k.pos) is hall
    assert k.lit_braziers() == [inside]
    step(world, [k], 10)
    assert k.target_brazier is inside
    run_until(world, [k], lambda: (k.pos - inside.pos).length() <= 14)
    assert k.pos.x > 10 * TILE                              # fór til hægri, ekki að hliðinu
    # Ekkert logandi í salnum: eins og Tilberi (velur ekki eldstæðið utan salar).
    inside.snuff()
    assert k.lit_braziers() == [] and k.nearest_lit() is None
    # Utan herbergis: öll logandi eldstæði.
    floor.rooms = []
    assert k.lit_braziers() == [outside]
