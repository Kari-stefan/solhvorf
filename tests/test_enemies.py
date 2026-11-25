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
from solhvorf.entities.enemies import (ENEMY_CLASSES, Draugur, Skuggabaldur, Tilberi,
                                       Utilegumadur)
from solhvorf.entities.entity import Entity
from solhvorf.entities.player import Player
from solhvorf.entities.projectile import Projectile
from solhvorf.render.assets import AssetFactory
from solhvorf.world.floor import T_FLOOR, T_WALL, Floor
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
        projectiles=[], pickups=[], see_all=False)

    def spawn_projectile(**kwargs):
        p = Projectile().reset(**kwargs)
        world.projectiles.append(p)
        return p

    def spawn_pickup(kind, pos, amount):
        world.pickups.append((kind, Vector2(pos), amount))

    world.spawn_projectile = spawn_projectile
    world.spawn_pickup = spawn_pickup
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
