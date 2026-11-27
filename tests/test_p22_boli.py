# tests/test_p22_boli.py: P22 · Þorgeirsboli (valfrjáls áskorun á 2. og 3. hæð)
import math
import random
from types import SimpleNamespace

import pygame
import pytest
from pygame.math import Vector2

from solhvorf import addons, strings
from solhvorf.combat.collision import CollisionSystem
from solhvorf.config import ENEMIES, FIXED_DT, FLARE, PALETTE, TILE, VIEW, WORLD
from solhvorf.entities.enemies import ENEMY_CLASSES
from solhvorf.entities.entity import Entity
from solhvorf.entities.player import Player
from solhvorf.render.assets import AssetFactory
from solhvorf.sprites import EXTRA_SPRITES, SPRITES
from solhvorf.world.floor import T_FLOOR, T_ICE, Floor
from solhvorf.world.flow import FlowField
from solhvorf.world.generator import FloorGenerator

from solhvorf.addons import boli as boli_mod
from solhvorf.addons.boli import (BOLI, BoliAddon, BoliHide, darkest_corner,
                                  largest_combat_room, plan_hide)
from solhvorf.entities.enemies.thorgeirsboli import Thorgeirsboli, TrailZone
from solhvorf.states.run import apply_zones

from expected_counts import EXPECTED

W, H = 40, 30
CENTER = Vector2(20 * TILE, 15 * TILE)
STEPS_PER_S = 60
BASE_KEYS = ("cls", "biome", "hp", "speed", "damage", "radius", "threat", "silver")
P22_SPRITES = ("thorgeirsboli", "b_hud", "b_hud_dregin")
SEEDS = range(300)
CFG = ENEMIES["thorgeirsboli"]


@pytest.fixture(autouse=True)
def _reset_select():
    addons.select(None)
    yield
    addons.select(None)


# ══ Gervi-heimur (eins og í test_p18_enemies) ═══════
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


def make_floor(ice=False):
    f = Floor(W, H)
    f.fill_rect(1, 1, W - 2, H - 2, T_ICE if ice else T_FLOOR)
    return f


def make_world(player_pos=CENTER + Vector2(100, 0), lit=True, seed=1, ice=False):
    floor = make_floor(ice)
    bus = Recorder()
    player = Player(Vector2(player_pos), floor, bus=bus)
    player.lantern.drain_mult = 0.0
    flow = FlowField()
    flow.compute(floor, *floor.tile_at(player.pos))
    world = SimpleNamespace(
        floor=floor, player=player, flow=flow, lightmap=FakeLight(lit),
        visible={(x, y) for y in range(H) for x in range(W)}, bus=bus,
        rng=random.Random(seed), collision=CollisionSystem(floor, bus),
        pickups=[], see_all=False, zones=[])

    def spawn_pickup(kind, pos, amount):
        world.pickups.append((kind, Vector2(pos), amount))

    world.spawn_pickup = spawn_pickup
    return world


def step(world, enemies, n=1, player=False, zones=False):
    for _ in range(n):
        if zones:
            world.zones[:] = [z for z in world.zones if z.alive]
            apply_zones(world.zones, world.player, FIXED_DT)
        if player:
            world.player.update(FIXED_DT)
        for e in enemies:
            if e.alive:
                e.update(FIXED_DT)
        world.collision.update_attacks(FIXED_DT, world.player)


def put(world, pos):
    world.player.pos = Vector2(pos)
    world.player.prev_pos = Vector2(pos)


def hold(boli):
    """Engin árás (cooldown og nálægð klemmd): aðeins hreyfing."""
    boli.charge_cd_ms = 1e12
    boli.near_ms = -1e12


# ══ Skráning, gögn og grid ══════════════════════════
def test_registered_when_addons_discovered():
    classes = addons.discover()
    assert BoliAddon in classes
    assert ENEMY_CLASSES["thorgeirsboli"] is Thorgeirsboli
    assert CFG["cls"] == Thorgeirsboli.__name__


def test_enemies_entry_has_base_keys_and_numbers():
    for k in BASE_KEYS:
        assert k in CFG, k
    assert CFG["damage"] in (1, 2) and CFG["roar_damage"] in (1, 2)
    assert CFG["threat"] == 0
    assert (CFG["hp"], CFG["speed"], CFG["radius"], CFG["silver"]) == (220, 60, 11, (40, 60))
    assert (CFG["windup_ms"], CFG["roar_windup_ms"], CFG["stun_ms"]) == (800, 700, 1200)
    assert CFG["stun_damage_mult"] == 2.0 and CFG["trail_slow"] == 0.4
    assert strings.ENEMY_NAMES["thorgeirsboli"] == "Þorgeirsboli"
    assert strings.PROMPTS["boli_hide"] == "[E] Toga í húðina"
    assert strings.BANNERS["boli"] == "Þú heyrir baul í myrkrinu."


def test_grids_in_extra_sprites_with_palette_letters():
    for name in P22_SPRITES:
        assert name in EXTRA_SPRITES and name not in SPRITES
        grid = EXTRA_SPRITES[name]["grid"]
        assert len({len(r) for r in grid}) == 1
        for row in grid:
            for ch in row:
                assert ch in PALETTE or ch in ".*", (name, ch)
    g = EXTRA_SPRITES["thorgeirsboli"]["grid"]
    assert (len(g[0]), len(g)) == (32, 24)
    assert "".join(g).count("*") >= 1
    assert "*" not in "".join(EXTRA_SPRITES["b_hud"]["grid"])
    assert len(SPRITES) == EXPECTED["sprites"]


def test_not_in_any_pool():
    from solhvorf.config import WAVES
    for pool in WAVES["pools"].values():
        assert "thorgeirsboli" not in pool


def test_hp_scales_by_floor():
    world = make_world()
    assert Thorgeirsboli(world, CENTER, biome_index=2).hp == 220
    assert Thorgeirsboli(world, CENTER, biome_index=3).hp == round(220 * 1.4)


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


def _nonblack(surf):
    mask = pygame.mask.from_threshold(surf, (0, 0, 0), (1, 1, 1, 255))
    return VIEW[0] * VIEW[1] - mask.count()


def test_draw_lit_and_dark(assets):
    world = make_world(player_pos=(300, 200))
    e = Thorgeirsboli(world, (120, 120))
    hold(e)
    step(world, [e], 10)
    s = _blank()
    e.draw(s, (0, 0), 1.0)
    assert _nonblack(s) > 200
    world.lightmap.lit = False
    step(world, [e])
    assert not e.lit
    s = _blank()
    e.draw(s, (0, 0), 1.0)
    assert _nonblack(s) == 0
    em = _blank()
    e.draw_emissive(em, (0, 0), 1.0)
    eye = pygame.Color(EXTRA_SPRITES["thorgeirsboli"]["eye"])
    n_eyes = pygame.mask.from_threshold(em, (eye.r, eye.g, eye.b), (1, 1, 1, 255)).count()
    assert n_eyes > 0 and _nonblack(em) == n_eyes


# ══ Hvar: hrein föll ════════════════════════════════
def _floors(biome, seeds=SEEDS):
    gen = FloorGenerator()
    for s in seeds:
        yield s, gen.generate(s, biome)


def test_never_on_floor_1():
    for s, floor in _floors(1, range(60)):
        assert plan_hide(floor, s, 1) is None
        assert plan_hide(floor, s, 1, force=True) is None


@pytest.mark.parametrize("biome", [2, 3])
def test_50_percent_in_largest_combat_room_on_floor_tiles(biome):
    hits = 0
    for s, floor in _floors(biome):
        plan = plan_hide(floor, s, biome)
        if plan is None:
            continue
        hits += 1
        room = plan["room"]
        assert room is largest_combat_room(floor) and room.type == "combat"
        assert all(r.w * r.h <= room.w * room.h for r in floor.rooms if r.type == "combat")
        for tx, ty in plan["tiles"]:
            assert room.contains_tile(tx, ty)
            assert floor.tiles[ty][tx] == T_FLOOR and not floor.is_wall(tx, ty)
            for door in room.doors:
                for dx, dy in door:
                    assert abs(tx - dx) + abs(ty - dy) >= BOLI["door_gap"]
            for bx, by in room.braziers:
                assert max(abs(tx - bx), abs(ty - by)) >= BOLI["feature_gap"]
        assert room.contains_tile(*floor.tile_at(plan["pos"]))
    assert abs(hits / len(SEEDS) - BOLI["chance"]) <= 0.08


def test_plan_deterministic():
    floor = FloorGenerator().generate(11, 2)
    assert plan_hide(floor, 11, 2) == plan_hide(floor, 11, 2)


def test_darkest_corner_is_far_from_lights():
    floor = FloorGenerator().generate(3, 2)
    room = largest_combat_room(floor)
    near = Vector2((room.x + 1.5) * TILE, (room.y + 1.5) * TILE)
    c = darkest_corner(floor, room, [near])
    assert room.contains_tile(*floor.tile_at(c))
    assert (c - near).length() > min(room.w, room.h) * TILE * 0.5


# ══ Í runi ══════════════════════════════════════════
def _make_game():
    from solhvorf.game import Game
    return Game(headless=True, save_path=None, audio=False)


def _start(seed, biome, classes, test_room=False):
    from solhvorf.states.run import RunState
    game = _make_game()
    run = RunState(game)
    game.stack.switch(run, seed=seed, biome_index=biome, weapon="atgeir",
                      addon_classes=classes, test_room=test_room)
    run.player.iframes_ms = 1e12
    run.player.lantern.drain_mult = 0.0
    return game, run


def _seed_with(biome, want=True):
    gen = FloorGenerator()
    for s in range(1000, 1400):
        if (plan_hide(gen.generate(s, biome), s, biome) is not None) == want:
            return s
    raise AssertionError("ekkert seed")


def _put(run, pos):
    run.player.pos = Vector2(pos)
    run.player.prev_pos = Vector2(run.player.pos)


def _frames(game, n):
    for _ in range(n):
        game.step_frame(FIXED_DT, [])


def _ready(seed=None, biome=2):
    """Run með húð; herbergið hreinsað og Sunna við húðina."""
    seed = _seed_with(biome) if seed is None else seed
    game, run = _start(seed, biome, [BoliAddon])
    addon = run.addons.get("boli")
    hide = addon.hide
    assert hide is not None
    hide.room.state = "cleared"
    _put(run, hide.pos + Vector2(0, 12))
    _frames(game, 1)
    return game, run, addon, hide


def test_none_in_test_room_and_floor_1():
    game, run = _start(WORLD["fallback_seed"], 2, [BoliAddon], test_room=True)
    assert run.addons.get("boli").hide is None
    game.close()
    game, run = _start(5, 1, [BoliAddon])
    assert run.addons.get("boli").hide is None
    assert not any(isinstance(p, BoliHide) for p in run.props)
    game.close()


def test_hide_in_run_matches_plan_and_inactive_until_cleared():
    seed = _seed_with(2)
    game, run = _start(seed, 2, [BoliAddon])
    addon = run.addons.get("boli")
    hide = addon.hide
    assert hide in run.props
    assert hide.room is largest_combat_room(run.floor)
    assert run.floor.tiles[int(hide.pos.y // TILE)][int(hide.pos.x // TILE)] == T_FLOOR
    _put(run, hide.pos + Vector2(0, 12))
    hide.room.state = "unseen"
    run.player.target_prop = run._nearest_prop()
    assert hide.prompt_key is None
    hide.interact(run.player)
    assert addon.state == "lying" and not addon.pull()
    hide.room.state = "cleared"
    _frames(game, 1)
    assert run.player.target_prop is hide
    assert run._prompt_text() == "[E] Toga í húðina"
    game.close()


def test_rng_untouched_by_addon():
    seed = _seed_with(2)
    states = []
    for classes in ([BoliAddon], []):
        game, run = _start(seed, 2, classes)
        states.append(run.rng.getstate())
        game.close()
    assert states[0] == states[1]


def test_pull_banner_warning_then_arrives_once_in_room_no_locks():
    game, run, addon, hide = _ready()
    gates = [g for gs in run.room_gates.values() for g in gs] + list(run.boss_gates)
    closed_before = [g.closed for g in gates]
    run.player.interact()
    assert addon.state == "arriving" and hide.prompt_key is None
    assert run.hud.banner_text == "Þú heyrir baul í myrkrinu."
    room = hide.room
    assert room.contains_tile(*run.floor.tile_at(addon.corner))
    arrive_steps = math.ceil(BOLI["arrive_ms"] / 1000 * STEPS_PER_S)
    _frames(game, arrive_steps - 2)
    assert not any(isinstance(e, Thorgeirsboli) for e in run.enemies + run.spawn_queue)
    _frames(game, 4)
    bolis = [e for e in run.enemies if isinstance(e, Thorgeirsboli)]
    assert len(bolis) == 1
    b = bolis[0]
    assert room.contains_tile(*run.floor.tile_at(b.pos))
    # Toga aftur gerir ekkert
    hide.interact(run.player)
    assert addon.pull() is False
    _frames(game, 120)
    assert len([e for e in run.enemies if isinstance(e, Thorgeirsboli)]) == 1
    assert [g.closed for g in gates] == closed_before
    assert not run.director.active and b not in run.director.enemies
    game.close()


def test_never_leaves_room_3000_steps_player_runs_in_and_out():
    game, run, addon, hide = _ready()
    room = hide.room
    run.player.interact()
    _frames(game, math.ceil(BOLI["arrive_ms"] / 1000 * STEPS_PER_S) + 2)
    b = addon.boli
    assert b is not None
    door = Vector2((room.doors[0][0][0] + 0.5) * TILE, (room.doors[0][0][1] + 0.5) * TILE)
    c = Vector2(room.center_px())
    out = door + (door - c).normalize() * 3 * TILE
    x0, y0, x1, y1 = b.room_rect
    seen_wait = False
    for i in range(3000):
        phase = (i // 500) % 3
        t = i / STEPS_PER_S
        if phase == 0:
            pos = c + Vector2(math.cos(t * 1.7), math.sin(t * 1.3)) * (min(room.w, room.h) * 5)
        elif phase == 1:
            f = min(1.0, (i % 500) / 120)
            pos = c + (out - c) * f
        else:
            pos = out
        if run.floor.is_wall(*run.floor.tile_at(pos)):
            pos = Vector2(run.player.pos)
        _put(run, pos)
        run.player.hp = run.player.max_hp
        game.step_frame(FIXED_DT, [])
        if b.fsm.state == "wait":
            seen_wait = True
        assert x0 <= b.pos.x <= x1 and y0 <= b.pos.y <= y1, (i, b.pos, b.fsm.state)
        assert room.contains_tile(*run.floor.tile_at(b.pos))
    assert seen_wait
    game.close()


def test_waits_and_heals_when_player_outside():
    world = make_world(player_pos=CENTER + Vector2(200, 0))
    from solhvorf.world.room import Room
    room = Room(0, 14, 10, 12, 10, (0, 0, 0, 0))
    b = Thorgeirsboli(world, Vector2(room.center_px()))
    b.bind_room(room)
    b.fsm.set_state("chase")
    b.hp = 100
    step(world, [b], 600)
    assert b.fsm.state == "wait"
    assert b.hp > 100
    x0, y0, x1, y1 = b.room_rect
    assert b.pos.x >= x1 - b.radius - 3.0      # stendur við brúnina næst henni
    put(world, Vector2(room.center_px()))
    step(world, [b], 2)
    assert b.fsm.state != "wait"


def test_vanishes_with_floor():
    game, run, addon, hide = _ready()
    run.player.interact()
    _frames(game, 90)
    assert any(isinstance(e, Thorgeirsboli) for e in run.enemies)
    run.ctx.next_biome()
    run.load_floor()
    assert not any(isinstance(e, Thorgeirsboli) for e in run.enemies + run.spawn_queue)
    assert not any(isinstance(z, TrailZone) for z in run.zones)
    game.close()


# ══ Húðslóðin ═══════════════════════════════════════
def test_trail_zones_while_moving_and_max():
    world = make_world(player_pos=CENTER + Vector2(300, 0))
    world.player.iframes_ms = 1e12
    b = Thorgeirsboli(world, CENTER - Vector2(200, 0))
    hold(b)
    b.fsm.set_state("chase")
    step(world, [b], 30)
    assert len(b.trail) >= 1
    assert all(isinstance(z, TrailZone) for z in world.zones)
    z = b.trail[0]
    assert z.radius == CFG["trail_radius"] and z.slow == CFG["trail_slow"]
    assert z.drain == 0.0 and z.ms == CFG["trail_ms"]
    # Kyrr: engin ný svæði; gömul hverfa eftir trail_ms
    b2 = Thorgeirsboli(world, CENTER + Vector2(0, 100))
    hold(b2)
    b2.fsm.set_state("stunned")
    b2.stun(1e9)
    step(world, [b2], 120)
    assert len(b2.trail) == 0
    # Hámark: hratt áhlaup um langan veg
    world2 = make_world(player_pos=CENTER + Vector2(300, 0))
    b3 = Thorgeirsboli(world2, CENTER - Vector2(250, 0))
    b3.charge_len = 600
    b3.charge_blocked = False
    b3.charge_dir = Vector2(1, 0)
    b3.fsm.set_state("charge")
    b3.charge_len = 600
    for _ in range(140):
        step(world2, [b3])
        assert len(b3.live_trail()) <= CFG["trail_max"]
    assert len(b3.live_trail()) == CFG["trail_max"]


def test_trail_slows_player_to_60_percent_no_damage():
    world = make_world(player_pos=CENTER)
    p = world.player
    p.move_input = Vector2(1, 0)
    step(world, [], 20, player=True, zones=True)
    x0 = p.pos.x
    step(world, [], 30, player=True, zones=True)
    free = (p.pos.x - x0) / 30
    # Löng slóð eftir allri leiðinni
    b = Thorgeirsboli(world, CENTER + Vector2(0, 200))
    hold(b)
    for i in range(CFG["trail_max"]):
        b.hide_pos = Vector2(p.pos.x - 10 + i * 8, p.pos.y)
        b._drop_trail()
    hp0 = p.hp
    step(world, [], 5, player=True, zones=True)
    x1 = p.pos.x
    step(world, [], 30, player=True, zones=True)
    slowed = (p.pos.x - x1) / 30
    assert slowed / free == pytest.approx(1.0 - CFG["trail_slow"], abs=0.03)
    assert p.hp == hp0


def test_flare_burns_trail_within_radius_and_does_not_stun():
    world = make_world(player_pos=CENTER)
    b = Thorgeirsboli(world, CENTER + Vector2(40, 0))
    hold(b)
    for i in range(20):
        b.hide_pos = CENTER + Vector2(-FLARE["radius"] - 60 + i * 12, 0)
        b._drop_trail()
    inside = [z for z in b.trail if (z.pos - CENTER).length() <= FLARE["radius"]]
    outside = [z for z in b.trail if (z.pos - CENTER).length() > FLARE["radius"]]
    assert inside and outside
    b.on_flare()
    assert not b.stunned and b.fsm.state != "stunned"
    assert all(not z.alive for z in inside)
    assert all(z.alive for z in outside)
    assert set(map(id, b.trail)) == set(map(id, outside))


def test_flare_used_event_burns_trail_in_run():
    game, run, addon, hide = _ready()
    run.player.interact()
    _frames(game, 90)
    b = addon.boli
    for i in range(6):
        b.hide_pos = run.player.pos + Vector2(-20 + i * 8, 4)
        b._drop_trail()
    assert any(isinstance(z, TrailZone) and z.alive for z in run.zones)
    run.bus.emit("flare_used", pos=Vector2(run.player.pos), cooldown_ms=0)
    run.game.events.flush() if hasattr(run.game, "events") else None
    near = [z for z in b.trail if (z.pos - run.player.pos).length() <= FLARE["radius"]]
    assert not near
    game.close()


# ══ Áhlaup ══════════════════════════════════════════
def _states(world, b, n, player=False):
    out = []
    for _ in range(n):
        step(world, [b], player=player)
        out.append(b.fsm.state)
    return out


def test_charge_800ms_line_warning_and_2_damage_on_still_player():
    world = make_world(player_pos=CENTER + Vector2(100, 0))
    b = Thorgeirsboli(world, CENTER)
    b.near_ms = -1e12
    b.charge_cd_ms = 0.0
    b.fsm.set_state("chase")
    step(world, [b])
    assert b.fsm.state == "windup"
    w = b.warning
    assert w is not None and w.shape == "segment"
    assert w.width == CFG["charge_width"]
    assert (w.p1 - w.p0).length() == pytest.approx(CFG["charge_len"], abs=0.5)
    assert any(d.get("source_id") == "thorgeirsboli" for d in world.bus.of("telegraph"))
    states = _states(world, b, 60)
    n_windup = 1 + states.index("charge")
    assert n_windup * 1000 / STEPS_PER_S == pytest.approx(CFG["windup_ms"], abs=17)
    _states(world, b, 60)
    assert world.player.hp == world.player.max_hp - CFG["damage"]


def test_charge_misses_if_player_steps_aside():
    world = make_world(player_pos=CENTER + Vector2(100, 0))
    b = Thorgeirsboli(world, CENTER)
    b.near_ms = -1e12
    b.charge_cd_ms = 0.0
    b.fsm.set_state("chase")
    step(world, [b])
    assert b.fsm.state == "windup"
    put(world, CENTER + Vector2(100, 40))          # víkur til hliðar
    _states(world, b, 120)
    assert world.player.hp == world.player.max_hp


def test_charge_into_wall_stuns_1200ms_and_double_damage():
    world = make_world(player_pos=Vector2(3 * TILE, CENTER.y))
    world.player.iframes_ms = 1e12
    b = Thorgeirsboli(world, Vector2(3 * TILE + 120, CENTER.y))
    b.near_ms = -1e12
    b.charge_cd_ms = 0.0
    b.fsm.set_state("chase")
    step(world, [b])
    assert b.fsm.state == "windup" and b.charge_blocked
    states = _states(world, b, 260)
    assert "stunned" in states
    i0 = states.index("stunned")
    run_len = next((i for i, s in enumerate(states[i0:]) if s != "stunned"), None)
    assert run_len is not None
    assert run_len * 1000 / STEPS_PER_S == pytest.approx(CFG["stun_ms"], abs=34)
    # Tvöfalt damage meðan hann er vankaður við vegg
    b2 = Thorgeirsboli(world, Vector2(3 * TILE + 120, CENTER.y))
    b2.near_ms = -1e12
    b2.charge_cd_ms = 0.0
    b2.fsm.set_state("chase")
    step(world, [b2])
    while b2.fsm.state != "stunned":
        step(world, [b2])
    hp0 = b2.hp
    assert world.collision.deal_damage(b2, 10) == 20
    assert b2.hp == hp0 - 20
    for _ in range(int(CFG["stun_ms"] / 1000 * STEPS_PER_S) + 4):
        step(world, [b2])
    assert world.collision.deal_damage(b2, 10) == 10


def test_flare_does_not_stun():
    world = make_world(player_pos=CENTER + Vector2(30, 0))
    b = Thorgeirsboli(world, CENTER)
    b.fsm.set_state("chase")
    b.on_flare()
    step(world, [b])
    assert not b.stunned and b.fsm.state != "stunned"


def test_ice_slides_further():
    def end_x(ice):
        world = make_world(player_pos=CENTER + Vector2(100, 0), ice=ice)
        world.player.iframes_ms = 1e12
        b = Thorgeirsboli(world, CENTER)
        b.near_ms = -1e12
        b.charge_cd_ms = 0.0
        b.fsm.set_state("chase")
        step(world, [b])
        for _ in range(200):
            step(world, [b])
            if b.fsm.state in ("recover", "stunned"):
                break
        return b.pos.x - CENTER.x
    assert end_x(False) == pytest.approx(CFG["charge_len"], abs=1.0)
    assert end_x(True) > CFG["charge_len"] + CFG["ice_slide_px"] * 0.9


# ══ Baul ════════════════════════════════════════════
def test_roar_only_after_near_time_then_circle_1_damage_and_push():
    world = make_world(player_pos=CENTER + Vector2(30, 0))
    b = Thorgeirsboli(world, CENTER)
    b.charge_cd_ms = 1e12
    b.fsm.set_state("chase")
    states, attack = [], None
    for _ in range(200):
        step(world, [b])
        states.append(b.fsm.state)
        if b.fsm.state == "telegraph" and attack is None:
            attack = b.attack
    first = states.index("telegraph")
    assert (first + 1) * 1000 / STEPS_PER_S == pytest.approx(CFG["roar_after_ms"], abs=34)
    a = attack
    assert a is not None and a.shape == "circle" and a.radius == CFG["roar_radius"]
    assert a.damage == CFG["roar_damage"] == 1
    tel = states[first:]
    n_tel = next(i for i, s in enumerate(tel) if s != "telegraph")
    assert n_tel * 1000 / STEPS_PER_S == pytest.approx(CFG["roar_windup_ms"], abs=34)
    world.player.update(FIXED_DT)


def test_roar_hits_for_1_and_pushes_away():
    world = make_world(player_pos=CENTER + Vector2(30, 0))
    p = world.player
    b = Thorgeirsboli(world, CENTER)
    b.charge_cd_ms = 1e12
    b.near_ms = CFG["roar_after_ms"]
    b.fsm.set_state("chase")
    step(world, [b])
    assert b.fsm.state == "telegraph"
    x0 = p.pos.x
    for _ in range(80):
        step(world, [b], player=True)
    assert p.hp == p.max_hp - 1
    assert p.pos.x - x0 >= CFG["roar_push_px"] * 0.8


def test_no_roar_if_player_keeps_distance():
    world = make_world(player_pos=CENTER + Vector2(CFG["roar_dist"] + 30, 0))
    b = Thorgeirsboli(world, CENTER)
    b.charge_cd_ms = 1e12
    b.fsm.set_state("chase")
    for _ in range(300):
        put(world, b.pos + Vector2(CFG["roar_dist"] + 30, 0))
        step(world, [b])
        assert b.fsm.state != "telegraph"


# ══ Dauði og verðlaun ═══════════════════════════════
class FakeStaves:
    def __init__(self):
        self.calls = []

    def drop_page(self, pos):
        self.calls.append(Vector2(pos))


def test_death_drops_one_silver_one_heart_and_page():
    world = make_world()
    staves = FakeStaves()
    world.addons = SimpleNamespace(get=lambda name: staves if name == "staves" else None)
    rng_state = world.rng.getstate()
    b = Thorgeirsboli(world, CENTER, biome_index=2)
    b.die()
    silver = [a for k, _, a in world.pickups if k == "silver"]
    hearts = [a for k, _, a in world.pickups if k == "heart"]
    assert len(silver) == 1 and 40 <= silver[0] <= 60
    assert hearts == [2]
    assert {k for k, _, _ in world.pickups} <= {"oil", "heart", "silver"}
    assert len(staves.calls) == 1 and staves.calls[0] == CENTER
    assert world.rng.getstate() == rng_state
    b.die()
    assert len(staves.calls) == 1


def _ready_with_staves(owned_all=False):
    """Run með húð og RAUNVERULEGU viðbótinni staves (samsetning bylgju 5)."""
    from solhvorf.addons.staves import StavesAddon, StavePage
    from solhvorf.world import staves as st
    seed = _seed_with(2)
    game, run = _start(seed, 2, [BoliAddon, StavesAddon])
    staves = run.addons.get("staves")
    if owned_all:
        for sid in st.STAVE_IDS:
            staves.take(sid)
    addon = run.addons.get("boli")
    hide = addon.hide
    hide.room.state = "cleared"
    _put(run, hide.pos + Vector2(0, 12))
    _frames(game, 1)
    run.player.interact()
    _frames(game, 90)
    pages = lambda: [p for p in run.props if isinstance(p, StavePage) and p.alive]  # noqa: E731
    return game, run, addon, pages, st


def test_death_in_run_with_staves_drops_one_page_near():
    game, run, addon, pages, st = _ready_with_staves()
    b = addon.boli
    assert b is not None and pages() == []
    pos = Vector2(b.pos)
    b.die()
    _frames(game, 5)
    ps = pages()
    assert len(ps) == 1
    assert (ps[0].pos - pos).length() <= TILE * (st.STAVES["page_search_tiles"] + 1)
    game.close()


def test_death_in_run_no_page_when_all_staves_owned():
    game, run, addon, pages, st = _ready_with_staves(owned_all=True)
    addon.boli.die()
    _frames(game, 5)
    assert pages() == []
    game.close()


def test_death_without_staves_addon_is_fine():
    world = make_world()
    b = Thorgeirsboli(world, CENTER, biome_index=2)
    b.die()
    world.addons = SimpleNamespace(get=lambda name: None)
    b2 = Thorgeirsboli(world, CENTER, biome_index=2)
    b2.die()
    assert len([k for k, _, _ in world.pickups if k == "silver"]) == 2


def test_death_in_run_leaves_cold_hide():
    game, run, addon, hide = _ready()
    run.player.interact()
    _frames(game, 90)
    b = addon.boli
    b.die()
    _frames(game, 30)
    assert addon.state == "done" and hide.state == "cold" and hide.prompt_key is None
    kinds = sorted(p.kind for p in run.pickups)
    assert kinds.count("silver") == 1 and kinds.count("heart") == 1
    assert not any(isinstance(z, TrailZone) and z.alive for z in run.zones)
    game.close()


# ══ Teikning í runi ═════════════════════════════════
def test_draw_in_run_no_crash_and_trail_not_red(assets):
    game, run, addon, hide = _ready()
    run.player.interact()
    _frames(game, 150)
    surf = pygame.Surface((1280, 720))
    run.draw(surf, 1.0)
    b = addon.boli
    for i in range(8):
        b.hide_pos = run.player.pos + Vector2(-30 + i * 8, 10)
        b._drop_trail()
    em = pygame.Surface(VIEW)
    em.fill((0, 0, 0))
    for z in b.trail:
        z.draw_emissive(em, (0, 0))
    assert _nonblack(em) == 0
    run.draw(surf, 1.0)
    game.close()


# ══ Tölur úr blokkunum stýra hegðun ═════════════════
def test_numbers_drive_behaviour(monkeypatch):
    monkeypatch.setitem(CFG, "charge_len", 90)
    world = make_world(player_pos=CENTER + Vector2(100, 0))
    b = Thorgeirsboli(world, CENTER)
    b.near_ms = -1e12
    b.charge_cd_ms = 0.0
    b.fsm.set_state("chase")
    step(world, [b])
    assert (b.warning.p1 - b.warning.p0).length() == pytest.approx(90, abs=0.5)

    monkeypatch.setitem(CFG, "trail_max", 5)
    world2 = make_world(player_pos=CENTER + Vector2(300, 0))
    b2 = Thorgeirsboli(world2, CENTER)
    for i in range(20):
        b2.hide_pos = CENTER + Vector2(i * 10, 0)
        b2._drop_trail()
    assert len(b2.live_trail()) == 5

    monkeypatch.setitem(BOLI, "chance", 1.0)
    floors = list(_floors(2, range(30)))
    assert sum(plan_hide(f, s, 2) is not None for s, f in floors) >= 28
    monkeypatch.setitem(BOLI, "chance", 0.0)
    assert all(plan_hide(f, s, 2) is None for s, f in floors)
