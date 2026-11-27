"""Rúnir (kafli 10; kafli 27): Rune, StatRune, sérrúnirnar átta og RuneManager.

Ein prófun (eða fleiri) á hverja af 18 rúnunum, tilboð, rarity-dreifing og
stat-röðin. Notar gervi-`world` úr tests/test_enemies.py með alvöru EventBus,
og RunState þar sem tengingin við leikinn skiptir máli.
"""

import random
from collections import Counter

import pygame
import pytest
from pygame.math import Vector2

from solhvorf.combat.weapons import Atgeir
from solhvorf.config import (FIXED_DT, FLARE, LAMP, PLAYER, RARITY_WEIGHTS, RUNES, SLOWMO, TILE,
                             WEAPONS, WINDOW, WORLD)
from solhvorf.core.events import EventBus
from solhvorf.entities.enemies import Draugur
from solhvorf.entities.player import Player
from solhvorf.entities.props import Barrel
from solhvorf.runes import (RUNE_CLASSES, CritRune, FrostRune, HailRune, HarvestRune,
                            NeedRune, ReviveRune, Rune, RuneManager, StatRune, TerrorRune,
                            WayfinderRune)
from tests.test_enemies import CY, make_world, step

from expected_counts import EXPECTED

LMB = WEAPONS["atgeir"]["lmb"]
RMB = WEAPONS["atgeir"]["rmb"]
STEPS_PER_S = round(1.0 / FIXED_DT)


# ── Hjálparföll ───────────────────────────────────
class Events:
    """Skráir atburði af EventBus."""

    def __init__(self, bus, *names):
        self.got = []
        for name in names:
            bus.subscribe(name, self._make(name), owner=self)

    def _make(self, name):
        def fn(**data):
            self.got.append((name, data))
        return fn

    def of(self, name):
        return [d for n, d in self.got if n == name]


def rune_world(player_x=20 * TILE, oil=50.0, seed=1):
    """Gervi-world með alvöru EventBus, RuneManager og Atgeir."""
    world = make_world(player_x=player_x, seed=seed)
    bus = EventBus()
    world.bus = bus
    world.collision.bus = bus
    player = world.player
    player.bus = bus
    player.lantern.bus = bus
    player.lantern.oil = float(oil)
    world.enemies = []
    world.props = []
    world.reveal_map = False
    world.slowmo_calls = []
    world.slow_motion = lambda scale, ms: world.slowmo_calls.append((scale, ms))
    manager = RuneManager(world, bus)
    world.manager = manager
    world.stat = manager.stat
    player.stat_source = manager
    weapon = Atgeir(player, world)
    player.equip(weapon)
    aim(player, 0.0)
    return world, player, weapon, manager


def aim(player, deg):
    d = Vector2(1, 0).rotate(deg)
    player.aim = player.pos + d * 100


def add_enemy(world, pos):
    d = Draugur(world, Vector2(pos))
    world.enemies.append(d)
    return d


def swing(world, weapon):
    world.collision.rebuild(world.enemies)
    weapon.primary_cd_ms = 0.0
    assert weapon.primary(pressed=True, held=False, dt=FIXED_DT)
    world.bus.flush()


def walk_one_second(player, direction=(1, 0)):
    player.move_input = Vector2(direction)
    x0 = Vector2(player.pos)
    for _ in range(STEPS_PER_S):
        player.update(FIXED_DT)
    player.move_input = Vector2(0, 0)
    return (player.pos - x0).length()


@pytest.fixture
def run_game():
    from solhvorf.game import Game
    from solhvorf.states.run import RunState
    game = Game(headless=True)
    game.stack.switch(RunState(game), seed=WORLD["fallback_seed"])
    return game


# ── Allar 18 ──────────────────────────────────────
def test_all_18_runes_have_classes():
    assert len(RUNES) == EXPECTED["runes"]
    for rune_id, cfg in RUNES.items():
        cls = RUNE_CLASSES[cfg["cls"]]
        assert issubclass(cls, Rune)
        rune = cls(rune_id)
        assert rune.id == rune_id and rune.cfg is cfg and rune.rarity == cfg["rarity"]
    stat_runes = [k for k, c in RUNES.items() if c["cls"] == "StatRune"]
    assert set(stat_runes) == {"fe", "ur", "thurs", "oss", "reid", "sol", "tyr", "bjarkan",
                               "logur", "yr"}
    assert RUNE_CLASSES["CritRune"] is CritRune and RUNE_CLASSES["HailRune"] is HailRune
    assert RUNE_CLASSES["NeedRune"] is NeedRune and RUNE_CLASSES["FrostRune"] is FrostRune
    assert RUNE_CLASSES["HarvestRune"] is HarvestRune
    assert RUNE_CLASSES["ReviveRune"] is ReviveRune
    assert RUNE_CLASSES["TerrorRune"] is TerrorRune
    assert RUNE_CLASSES["WayfinderRune"] is WayfinderRune
    assert RUNE_CLASSES["StatRune"] is StatRune


def test_all_runes_in_one_run(run_game):
    run = run_game.stack.top
    for rune_id in RUNES:
        run.take_rune(rune_id)
    assert run.ctx.runes == list(RUNES)
    for _ in range(120):
        run_game.step_frame(FIXED_DT, [])
    assert run.ctx.rune_manager.has("vegvisir")


# ── StatRune ──────────────────────────────────────
def test_fe_silver_plus_50_percent(run_game):
    run = run_game.stack.top
    run.take_rune("fe")
    before = run.ctx.silver
    run._on_pickup_taken(kind="silver", amount=10, pos=Vector2(run.player.pos))
    assert run.ctx.silver - before == 15


def test_ur_oil_burns_032_per_second(run_game):
    run = run_game.stack.top
    run.take_rune("ur")
    lamp = run.player.lantern
    assert lamp.drain_mult == pytest.approx(0.8)
    oil = lamp.oil
    lamp.update(1.0)
    assert oil - lamp.oil == pytest.approx(0.32)
    run.load_floor()                    # byrjun hæðar: lampinn fær töluna aftur
    assert run.player.lantern.drain_mult == pytest.approx(0.8)


def test_thurs_max_hp_plus_2_and_heals_2():
    world, player, weapon, manager = rune_world()
    player.hp = 3
    manager.take("thurs")
    assert player.max_hp == 8
    assert player.hp == 5
    world.bus.flush()


def test_thurs_never_above_hp_cap():
    world, player, weapon, manager = rune_world()
    player.max_hp = 9
    player.hp = 9
    manager.take("thurs")
    assert player.max_hp == PLAYER["hp_cap"] == 10
    assert player.hp == 10


def test_thurs_persists_to_next_floor(run_game):
    run = run_game.stack.top
    run.take_rune("thurs")
    assert run.player.max_hp == 8
    run.load_floor()
    assert run.player.max_hp == 8 and run.player.hp == 8


def test_oss_flare_costs_15():
    world, player, weapon, manager = rune_world(oil=100.0)
    manager.take("oss")
    assert player.flare()
    assert player.lantern.oil == pytest.approx(85.0)
    p2 = rune_world(oil=20.0)[1]        # 20 lýsi: Blossi án Óss er ekki hægt
    assert not p2.can_flare()
    p2.stat_source.take("oss")
    assert p2.can_flare()


def test_reid_speed_100_8_px_per_second():
    world, player, weapon, manager = rune_world(player_x=5 * TILE)
    manager.take("reid")
    assert walk_one_second(player) == pytest.approx(100.8, abs=0.01)


def test_sol_light_radius_144_at_full_oil(run_game):
    run = run_game.stack.top
    lamp = run.player.lantern
    lamp.oil = 100.0
    assert lamp.radius() == pytest.approx(120.0)
    run.take_rune("sol")
    assert lamp.radius() == pytest.approx(144.0)


def test_tyr_swing_14_throw_still_20():
    world, player, weapon, manager = rune_world()
    manager.take("tyr")
    d = add_enemy(world, player.pos + Vector2(20, 0))
    swing(world, weapon)
    assert d.hp == 24 - 14
    assert weapon.secondary(pressed=True, dt=FIXED_DT)
    assert world.projectiles[-1].damage == 20


def _throw_damage(world, player, weapon):
    rec = Events(world.bus, "damage_dealt")
    d = add_enemy(world, player.pos + Vector2(60, 0))
    weapon.secondary_cd_ms = 0.0
    assert weapon.secondary(pressed=True, dt=FIXED_DT)
    for _ in range(20):
        step(world, [d], player=False, projectiles=True)
    world.bus.flush()
    hits = [h for h in rec.of("damage_dealt") if h["target"] is d]
    assert len(hits) == 1 and hits[0]["melee"] is False
    return hits[0]


def test_naud_throw_does_26_at_2_hp():
    world, player, weapon, manager = rune_world()
    manager.take("naud")
    player.hp = 2
    assert _throw_damage(world, player, weapon)["amount"] == 26 == round(RMB["damage"] * 1.3)


def test_kaun_throw_crit_does_40(monkeypatch):
    world, player, weapon, manager = rune_world()
    manager.take("kaun")
    rune = manager.runes[0]
    monkeypatch.setattr(rune, "modify",
                        lambda name, value, w: 1.0 if name == "crit_chance" else value)
    hit = _throw_damage(world, player, weapon)
    assert hit["amount"] == 40 and hit["crit"] is True


def test_tyr_throw_still_20_through_collision():
    world, player, weapon, manager = rune_world()
    manager.take("tyr")
    assert _throw_damage(world, player, weapon)["amount"] == 20


def test_bjarkan_barrel_gives_45():
    world, player, weapon, manager = rune_world(oil=50.0)
    manager.take("bjarkan")
    Barrel(player.pos + Vector2(10, 0)).interact(player)
    assert player.lantern.oil == pytest.approx(95.0)


def test_logur_dash_cooldown_630():
    world, player, weapon, manager = rune_world()
    manager.take("logur")
    player.move_input = Vector2(1, 0)
    assert player.dash()
    assert player.dash_cooldown_ms == pytest.approx(630.0)


def test_yr_throw_costs_5_6_and_flies_325():
    world, player, weapon, manager = rune_world(oil=50.0)
    manager.take("yr")
    assert weapon.secondary(pressed=True, dt=FIXED_DT)
    assert player.lantern.oil == pytest.approx(50.0 - 5.6)
    assert world.projectiles[-1].velocity.length() == pytest.approx(325.0)


def test_yr_hud_shows_5_6(run_game):
    run = run_game.stack.top
    hud = run.hud
    assert hud.rmb_cost_text() == str(RMB["cost"])
    run.take_rune("yr")
    run_game.events.flush()
    assert hud.rmb_cost() == pytest.approx(5.6)
    assert hud.rmb_cost_text() == "5.6"


# ── Sérrúnir ──────────────────────────────────────
def test_kaun_crit_20_percent_over_10000_hits():
    world, player, weapon, manager = rune_world(seed=7)
    assert not any(weapon.crit() for _ in range(100))    # engar líkur án Kauns
    manager.take("kaun")
    crits = sum(1 for _ in range(10000) if weapon.crit())
    assert abs(crits / 10000 - 0.2) <= 0.02


def test_kaun_crit_does_24():
    world, player, weapon, manager = rune_world()
    manager.take("kaun")

    class AlwaysCrit(random.Random):
        def random(self):
            return 0.0

    world.rng = AlwaysCrit(1)
    rec = Events(world.bus, "damage_dealt")
    d = add_enemy(world, player.pos + Vector2(20, 0))
    swing(world, weapon)
    hit = rec.of("damage_dealt")
    assert hit[0]["amount"] == 24 and hit[0]["crit"] is True
    assert d.dead


def test_hagall_hits_only_near_dash_start():
    world, player, weapon, manager = rune_world(player_x=10 * TILE)
    manager.take("hagall")
    start = Vector2(player.pos)
    near = add_enemy(world, start + Vector2(0, -20))
    far = add_enemy(world, start + Vector2(-30, 0))
    end = add_enemy(world, start + Vector2(PLAYER["dash_distance"], 0))
    player.move_input = Vector2(1, 0)
    assert player.dash()
    player.move_input = Vector2(0, 0)
    for _ in range(round(PLAYER["dash_ms"] / 1000 / FIXED_DT) + 1):
        player.update(FIXED_DT)
    assert (player.pos - start).length() == pytest.approx(PLAYER["dash_distance"], abs=1.0)
    world.bus.flush()
    assert near.hp == 24 - RUNES["hagall"]["damage"]
    assert far.hp == 24
    assert end.hp == 24


def test_naud_bonus_at_2_hp():
    world, player, weapon, manager = rune_world(player_x=5 * TILE)
    manager.take("naud")
    player.hp = 2
    d = add_enemy(world, player.pos + Vector2(20, 0))
    swing(world, weapon)
    assert d.hp == 24 - 16
    assert walk_one_second(player) == pytest.approx(103.5, abs=0.01)


def test_naud_nothing_at_3_hp():
    world, player, weapon, manager = rune_world(player_x=5 * TILE)
    manager.take("naud")
    player.hp = 3
    d = add_enemy(world, player.pos + Vector2(20, 0))
    swing(world, weapon)
    assert d.hp == 24 - 12
    assert walk_one_second(player) == pytest.approx(90.0, abs=0.01)


def _chase_step_dx(world, d):
    x0 = d.pos.x
    step(world, [d], player=False)
    return d.pos.x - x0


def test_iss_melee_slows_30_percent_for_1500_ms():
    world, player, weapon, manager = rune_world()
    manager.take("iss")
    d = add_enemy(world, player.pos + Vector2(20, 0))
    swing(world, weapon)
    assert d.slow_mult == pytest.approx(0.7)
    # Óvinurinn færður langt frá og látinn elta: vegalengd á skref.
    d.pos = Vector2(4 * TILE, CY)
    d.prev_pos = Vector2(d.pos)
    d._kb_left_ms = 0.0
    d.fsm.set_state("chase")
    speed = d.speed
    slow_steps = round(RUNES["iss"]["ms"] / 1000 / FIXED_DT)      # 90
    for i in range(slow_steps):
        dx = _chase_step_dx(world, d)
        assert dx == pytest.approx(speed * 0.7 * FIXED_DT, rel=1e-6), i
    dx = _chase_step_dx(world, d)
    assert dx == pytest.approx(speed * FIXED_DT, rel=1e-6)
    assert d.slow_mult == 1.0


def test_iss_throw_does_not_slow():
    world, player, weapon, manager = rune_world()
    manager.take("iss")
    d = add_enemy(world, player.pos + Vector2(60, 0))
    assert weapon.secondary(pressed=True, dt=FIXED_DT)
    for _ in range(20):
        step(world, [d], player=False, projectiles=True)
    world.bus.flush()
    assert d.hp < 24
    assert d.slow_mult == 1.0 and not d.slows


def test_ar_heals_2_on_floor_entered():
    world, player, weapon, manager = rune_world()
    manager.take("ar")
    player.hp = 3
    world.bus.emit("floor_entered", biome="hraun")
    world.bus.flush()
    assert player.hp == 5
    player.hp = 5
    world.bus.emit("floor_entered", biome="hraun")
    world.bus.flush()
    assert player.hp == player.max_hp == 6


def test_madur_revives_once():
    world, player, weapon, manager = rune_world(oil=50.0)
    manager.take("madur")
    rec = Events(world.bus, "flare_used", "player_revived", "player_died")
    player.flare_cooldown_ms = 1000.0          # cooldown hunsað í ókeypis Blossa
    player.hp = 1
    assert player.take_damage(1, "lava")
    assert not player.dead
    assert player.hp == RUNES["madur"]["hp"] == 4
    assert player.invulnerable and player.hurt_ms > 0
    world.bus.flush()
    assert len(rec.of("flare_used")) == 1
    assert player.lantern.oil == pytest.approx(50.0)
    assert len(rec.of("player_revived")) == 1
    assert rec.of("player_died") == []
    assert world.slowmo_calls == [(SLOWMO["revive_scale"], SLOWMO["revive_ms"])] == [(0.5, 600)]
    # Annað banvænt högg drepur hana.
    player.iframes_ms = 0.0
    assert player.take_damage(4, "lava")
    assert player.dead
    world.bus.flush()
    assert len(rec.of("player_died")) == 1
    assert len(rec.of("player_revived")) == 1


def _next_floor(run_game):
    run = run_game.stack.top
    biome = run.ctx.biome_index
    run.next_floor()
    run_game.step_frame(FIXED_DT, [])
    assert run.ctx.biome_index == biome + 1
    return run


def test_madur_unused_hook_works_on_floor_2(run_game):
    run = run_game.stack.top
    run.take_rune("madur")
    run = _next_floor(run_game)
    player = run.player
    player.iframes_ms = 0.0
    player.hp = 1
    player.take_damage(1, "lava")
    assert not player.dead and player.hp == 4


def test_madur_used_on_floor_1_not_again_on_floor_2(run_game):
    run = run_game.stack.top
    run.take_rune("madur")
    player = run.player
    player.hp = 1
    player.take_damage(1, "lava")
    assert not player.dead and player.hp == 4
    run = _next_floor(run_game)
    assert run.player is player and player.revive_hook is None
    player.iframes_ms = 0.0
    player.take_damage(4, "lava")
    assert player.dead


def test_ar_heals_on_new_floor(run_game):
    run = run_game.stack.top
    run_game.events.flush()             # floor_entered 1. hæðar afhent áður en rúnin fæst
    run.take_rune("ar")
    run.player.hp = 3
    run = _next_floor(run_game)
    run_game.events.flush()
    assert run.player.hp == 5
    run.player.hp = run.player.max_hp
    run = _next_floor(run_game)
    run_game.events.flush()
    assert run.player.hp == run.player.max_hp == 6


def test_madur_in_runstate_slow_motion(run_game):
    run = run_game.stack.top
    run.take_rune("madur")
    run.player.hp = 1
    run.player.take_damage(1, "lava")
    assert not run.player.dead and run.player.hp == 4
    assert run.slowmo_scale == 0.5 and run.slowmo_ms == 600


def _emulate_flare_stun(world):
    """Eins og RunState._on_flare_used: óvinir innan FLARE["radius"] fá on_flare()."""
    def on_flare(pos, **_):
        for e in world.enemies:
            if e.alive and not e.dead and (e.pos - Vector2(pos)).length() <= FLARE["radius"]:
                e.on_flare()
    world.bus.subscribe("flare_used", on_flare)


def test_aegishjalmur_cooldown_2000():
    world, player, weapon, manager = rune_world(oil=100.0)
    manager.take("aegishjalmur")
    assert player.flare()
    assert player.flare_cooldown_ms == pytest.approx(2000.0)


def test_aegishjalmur_enemies_flee_3000_ms():
    world, player, weapon, manager = rune_world(oil=100.0)
    _emulate_flare_stun(world)
    manager.take("aegishjalmur")
    near = add_enemy(world, player.pos + Vector2(-50, 0))
    far = add_enemy(world, player.pos + Vector2(120, 0))
    assert player.flare()
    world.bus.flush()
    assert near.stunned and near.feared
    assert not far.feared and not far.stunned

    def dist():
        return (near.pos - player.pos).length()

    stun_steps = round(FLARE["stun_ms"] / 1000 / FIXED_DT)       # 90
    fear_steps = round(RUNES["aegishjalmur"]["flee_ms"] / 1000 / FIXED_DT)   # 180
    for _ in range(stun_steps):
        step(world, world.enemies, player=False)
    assert near.fsm.state == "fear"
    d0 = dist()
    assert d0 == pytest.approx(50.0, abs=1.0)
    for _ in range(fear_steps - stun_steps - 2):
        step(world, world.enemies, player=False)
        assert near.fsm.state == "fear"
        assert far.fsm.state != "fear"
    d1 = dist()
    assert d1 > d0 + 25                 # flýr eftir FlowField (fjærst Sunnu)
    for _ in range(4):
        step(world, world.enemies, player=False)
    assert not near.feared and near.fsm.state != "fear"
    d2 = dist()
    for _ in range(10):
        step(world, world.enemies, player=False)
    assert dist() < d2                  # eltir aftur


def test_vegvisir_sets_reveal_map():
    world, player, weapon, manager = rune_world()
    manager.take("vegvisir")
    assert world.reveal_map is True


def test_vegvisir_minimap_draws_unseen_room(run_game):
    from _state_helpers import _minimap_room_probe, _rgb
    from solhvorf.ui.layout import ROOM_COLORS
    run = run_game.stack.top
    floor = run.floor
    mm = run.minimap
    ppos = run.player.pos
    room = probe = None
    for r in floor.rooms:
        if r.state == "unseen":
            probe = _minimap_room_probe(floor, mm, ppos, r)
            if probe is not None:
                room = r
                break
    assert room is not None
    surf = pygame.Surface(WINDOW)
    run.draw(surf, 1.0)
    assert tuple(surf.get_at(probe))[:3] != _rgb(ROOM_COLORS[room.type])
    run.take_rune("vegvisir")
    assert run.reveal_map and not run.reveal_all
    surf = pygame.Surface(WINDOW)
    run.draw(surf, 1.0)
    assert room.state == "unseen"
    assert tuple(surf.get_at(probe))[:3] == _rgb(ROOM_COLORS[room.type])
    run.load_floor()                    # helst milli hæða
    assert run.reveal_map


# ── RuneManager ───────────────────────────────────
def test_offer_never_owned_never_duplicate_and_count():
    manager = RuneManager()
    rng = random.Random(3)
    for _ in range(200):
        offer = manager.offer(3, rng)
        assert len(offer) == 3 and len(set(offer)) == 3
    for rune_id in ("fe", "ur", "kaun", "madur", "sol"):
        manager.take(rune_id)
    for _ in range(500):
        offer = manager.offer(3, rng)
        assert len(offer) == 3 and len(set(offer)) == 3
        assert not set(offer) & set(manager.ids)
    assert len(manager.offer(2, rng)) == 2 and len(manager.offer(1, rng)) == 1
    assert manager.offer(0, rng) == []


def test_offer_with_17_taken_gives_one():
    manager = RuneManager()
    ids = list(RUNES)
    for rune_id in ids[:-1]:
        manager.take(rune_id)
    assert manager.offer(3, random.Random(1)) == [ids[-1]]
    manager.take(ids[-1])
    assert manager.offer(3, random.Random(1)) == []


def test_offer_same_seed_same_offer():
    a = [RuneManager().offer(3, random.Random(42)) for _ in range(2)]
    assert a[0] == a[1]
    rng1, rng2 = random.Random(9), random.Random(9)
    m = RuneManager()
    assert [m.offer(2, rng1) for _ in range(20)] == [m.offer(2, rng2) for _ in range(20)]


def test_rarity_distribution_60_30_10():
    manager = RuneManager()
    rng = random.Random(2024)
    n = 10000
    counts = Counter(RUNES[manager.offer(1, rng)[0]]["rarity"] for _ in range(n))
    total = sum(RARITY_WEIGHTS.values())
    for rarity, w in RARITY_WEIGHTS.items():
        assert abs(counts[rarity] / n - w / total) <= 0.02, rarity


def test_take_emits_rune_taken_has_and_duplicate_raises():
    bus = EventBus()
    rec = Events(bus, "rune_taken")
    manager = RuneManager(None, bus)
    assert not manager.has("fe")
    rune = manager.take("fe")
    assert isinstance(rune, StatRune)
    assert manager.has("fe") and manager.ids == ["fe"] and manager.runes == [rune]
    bus.flush()
    assert rec.of("rune_taken") == [{"rune_id": "fe"}]
    with pytest.raises(ValueError):
        manager.take("fe")
    with pytest.raises(ValueError):
        manager.take("ekki_til")


def test_stat_order_set_add_mul(monkeypatch):
    from solhvorf import config
    import solhvorf.runes.base as base
    fake = {
        "s1": {"cls": "StatRune", "rarity": "common", "stat": "x", "set": 100},
        "a1": {"cls": "StatRune", "rarity": "common", "stat": "x", "add": 0.5},
        "m1": {"cls": "StatRune", "rarity": "common", "stat": "x", "mul": 0.5},
        "a2": {"cls": "StatRune", "rarity": "common", "stat": "x", "add": 1.5},
        "s2": {"cls": "StatRune", "rarity": "common", "stat": "x", "set": 10},
    }
    runes = dict(config.RUNES, **fake)
    monkeypatch.setattr(base, "RUNES", runes)
    import solhvorf.runes.manager as manager_mod
    monkeypatch.setattr(manager_mod, "RUNES", runes)
    manager = RuneManager()
    assert manager.stat("x", 3.0) == 3.0
    for rune_id in ("m1", "a1", "s1", "a2", "s2"):
        manager.take(rune_id)
    # set: síðasta (10), add: +0.5 + 1.5, mul: × 0.5 → (10 + 2) × 0.5
    assert manager.stat("x", 3.0) == pytest.approx(6.0)


def test_stat_without_runes_returns_base():
    manager = RuneManager()
    assert manager.stat("silver_mult", 1.0) == 1.0
    assert manager.stat("flare_cost", FLARE["cost"]) == FLARE["cost"]
    world = make_world()
    player = world.player
    assert player.stat_source is None
    assert player.stat("speed_mult", 1.0) == 1.0
    assert player.stat("barrel_oil", LAMP["barrel_oil"]) == LAMP["barrel_oil"]


def test_clear_unsubscribes_special_runes():
    world, player, weapon, manager = rune_world()
    for rune_id in RUNES:
        manager.take(rune_id)
    bus = world.bus
    runes = list(manager.runes)
    owners = {o for items in bus._listeners.values() for _, o in items}
    assert any(r in owners for r in runes)
    manager.clear()
    owners = {o for items in bus._listeners.values() for _, o in items}
    assert not any(r in owners for r in runes)
    assert manager.runes == runes and manager.ids == list(RUNES)    # listinn helst
    assert player.revive_hook is None


def test_runstate_exit_clears_runes(run_game):
    run = run_game.stack.top
    run.take_rune("hagall")
    rune = run.ctx.rune_manager.runes[0]
    run.exit()
    owners = {o for items in run_game.events._listeners.values() for _, o in items}
    assert rune not in owners
    assert run.ctx.runes == ["hagall"]          # Game over og run-saga lesa listann eftir exit()


def test_runstate_player_stat_source(run_game):
    run = run_game.stack.top
    assert run.player.stat_source is run        # RunState.stat: flíkur fyrst, rúnir ofan á
    assert run.stat("speed_mult", 1.0) == 1.0
    run.take_rune("reid")
    assert run.stat("speed_mult", 1.0) == pytest.approx(1.12)
    assert run.player.walk_speed == pytest.approx(100.8)


# ── M5-2: rúnatákn, textar, tilboð sérherbergja og kista ──────────
from solhvorf.config import CHEST, RARITY_COLORS, RUNE_GLYPHS, RUNE_OFFERS  # noqa: E402


def _colored_pixels(surf, color):
    c = pygame.Color(color)
    w, h = surf.get_size()
    return [(x, y) for y in range(h) for x in range(w)
            if tuple(surf.get_at((x, y)))[:3] == (c.r, c.g, c.b)]


def test_draw_glyph_all_18_inside_rect_and_in_color():
    from solhvorf.ui.glyphs import draw_glyph
    assert set(RUNE_GLYPHS) == set(RUNES)
    rect = pygame.Rect(30, 20, 80, 120)
    for rune_id, cfg in RUNES.items():
        color = RARITY_COLORS[cfg["rarity"]]
        surf = pygame.Surface((160, 180))
        surf.fill((0, 0, 0))
        draw_glyph(surf, rune_id, rect, color, width=2)
        px = _colored_pixels(surf, color)
        assert px, rune_id
        # Allt sem var teiknað er í réttum lit og innan rect.
        w, h = surf.get_size()
        for y in range(h):
            for x in range(w):
                c = tuple(surf.get_at((x, y)))[:3]
                if c != (0, 0, 0):
                    assert rect.collidepoint(x, y), (rune_id, x, y)
                    assert c == tuple(pygame.Color(color))[:3], rune_id


def test_draw_glyph_iss_only_middle_column():
    from solhvorf.ui.glyphs import draw_glyph
    rect = pygame.Rect(0, 0, 40, 60)            # 10 px á einingu: miðdálkur í x = 20
    surf = pygame.Surface((40, 60))
    surf.fill((0, 0, 0))
    draw_glyph(surf, "iss", rect, "#FFFFFF", width=2)
    px = _colored_pixels(surf, "#FFFFFF")
    assert px
    assert {x for x, _ in px} <= {19, 20, 21}
    assert max(y for _, y in px) - min(y for _, y in px) >= 50   # nær alla leið niður


def test_draw_glyph_centered_and_unit():
    from solhvorf.ui.glyphs import draw_glyph
    surf = pygame.Surface((100, 140))
    surf.fill((0, 0, 0))
    r = draw_glyph(surf, "fe", pygame.Rect(0, 0, 100, 140), "#FFFFFF", width=4, unit=20)
    assert r == pygame.Rect(10, 10, 80, 120)
    r = draw_glyph(surf, "fe", pygame.Rect(0, 0, 100, 60), "#FFFFFF")
    assert r.h == 60 and r.w == 40 and r.x == 30   # eining = min(25, 10) = 10


def test_strings_runes_and_rarity_names():
    from solhvorf import strings
    assert set(strings.RUNES) == set(RUNES)
    for rune_id, info in strings.RUNES.items():
        assert info["name"] and info["meaning"] and info["effect"], rune_id
    assert strings.RUNES["tyr"] == {"name": "Týr", "meaning": "guðinn Týr",
                                    "effect": "+20% melee damage."}
    assert strings.RUNES["aegishjalmur"]["name"] == "Ægishjálmur"
    assert strings.RARITY_NAMES == {"common": "Algeng", "rare": "Sjaldgæf", "mighty": "Mögnuð"}
    assert strings.PROMPTS["chest"] == "[E] Opna kistu"
    assert strings.PROMPTS["rune_stone"] == "[E] Lesa rúnir"
    assert strings.PROMPTS["merchant"] == "[E] Versla"


def test_rune_offer_counts_and_never_owned(run_game):
    assert RUNE_OFFERS["rune_stone"] == 2 and RUNE_OFFERS["boss"] == 3
    assert RUNE_OFFERS["merchant"] == 1
    run = run_game.stack.top
    for rune_id in ("tyr", "sol", "fe", "madur"):
        run.take_rune(rune_id)
    rng = random.Random(5)
    for _ in range(300):
        stone = run.ctx.rune_manager.offer(RUNE_OFFERS["rune_stone"], rng)
        boss = run.ctx.rune_manager.offer(RUNE_OFFERS["boss"], rng)
        assert len(stone) == 2 and len(boss) == 3
        assert not (set(stone) | set(boss)) & set(run.ctx.runes)


def test_chest_emits_silver_20_30_and_oil_20_once():
    from solhvorf.entities.props import Chest
    assert CHEST == {"silver": (20, 30), "oil": 20}
    bus = EventBus()
    rec = Events(bus, "chest_opened")
    seen = set()
    for seed in range(200):
        chest = Chest((10, 10), bus=bus, rng=random.Random(seed))
        assert chest.prompt_key == "chest" and chest.sprite == "kista"
        chest.interact(None)
        chest.interact(None)                    # opnast aðeins einu sinni
        assert not chest.alive
    bus.flush()
    got = rec.of("chest_opened")
    assert len(got) == 200
    for d in got:
        assert 20 <= d["silver"] <= 30 and d["oil"] == 20
        seen.add(d["silver"])
    assert seen == set(range(20, 31))


def _chest(run):
    from solhvorf.entities.props import Chest
    return next(p for p in run.props if isinstance(p, Chest))


@pytest.mark.parametrize("with_fe", [False, True])
def test_chest_in_runstate_adds_silver_and_oil(run_game, with_fe):
    run = run_game.stack.top
    if with_fe:
        run.take_rune("fe")
    rec = Events(run_game.events, "chest_opened", "silver_changed")
    run_game.events.flush()
    run.ctx.silver = 7
    run.player.lantern.oil = 50.0
    chest = _chest(run)
    chest.interact(run.player)
    run_game.events.flush()
    silver = rec.of("chest_opened")[0]["silver"]
    mult = 1.5 if with_fe else 1.0
    assert run.ctx.silver == 7 + round(silver * mult)
    assert run.player.lantern.oil == pytest.approx(70.0)
    assert rec.of("silver_changed")[-1]["silver"] == run.ctx.silver
    chest.interact(run.player)                  # opnast ekki aftur
    run_game.events.flush()
    assert len(rec.of("chest_opened")) == 1
    run_game.step_frame(FIXED_DT, [])
    assert chest not in run.props and chest not in run.entities


# ── M7-2: Maður og krókur Ketkróks ────────────────
def test_madur_revives_hooked_player_with_free_flare_and_releases():
    from solhvorf.entities.enemies import Ketkrokur
    world, player, weapon, manager = rune_world(oil=50.0)
    manager.take("madur")
    rec = Events(world.bus, "flare_used", "player_revived", "player_died")
    k = Ketkrokur(world, (player.pos.x - 60, CY), biome_index=3)
    assert player.hook(k)
    player.lantern.oil = 50.0
    assert not player.flare()                       # venjulegur Blossi hunsaður
    player.hp = 1
    assert player.take_damage(1, "lava")
    assert not player.dead
    assert player.hp == RUNES["madur"]["hp"] == 4
    assert player.state == "move" and player.hooked_by is None
    world.bus.flush()
    assert len(rec.of("flare_used")) == 1
    assert len(rec.of("player_revived")) == 1
    assert rec.of("player_died") == []
