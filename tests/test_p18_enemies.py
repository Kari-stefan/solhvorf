# tests/test_p18_enemies.py: P18 · Nýir óvinir II: Haugbúi og Gluggagægir (fundir)
import math
import random
from types import SimpleNamespace

import pygame
import pytest
from pygame.math import Vector2

from solhvorf import addons, strings
from solhvorf.combat.collision import CollisionSystem
from solhvorf.config import FIXED_DT, FLARE, PALETTE, TILE, VIEW, WORLD
from solhvorf.entities.enemies import ENEMY_CLASSES
from solhvorf.entities.entity import Entity
from solhvorf.entities.player import Player
from solhvorf.render.assets import AssetFactory
from solhvorf.sprites import EXTRA_SPRITES, SPRITES
from solhvorf.world.floor import T_BONES, T_FLOOR, Floor
from solhvorf.world.flow import FlowField
from solhvorf.world.generator import FloorGenerator

from solhvorf.addons import haunts
from solhvorf.addons.haunts import HAUNTS, Haunts, plan_glugg, plan_haug
from solhvorf.config import ENEMIES
from solhvorf.entities.enemies.gluggagaegir import Gluggagaegir
from solhvorf.entities.enemies.haugbui import Haugbui

from expected_counts import EXPECTED

W, H = 40, 30
CENTER = Vector2(20 * TILE, 15 * TILE)
STEPS_PER_S = 60
BASE_KEYS = ("cls", "biome", "hp", "speed", "damage", "radius", "threat", "silver")
P18_SPRITES = ("haugbui", "gluggagaegir", "gluggagaegir_steinn", "h_haugur",
               "h_haugur_opinn", "h_logi_0", "h_logi_1", "h_logi_2")
SEEDS = range(300)


@pytest.fixture(autouse=True)
def _reset_select():
    addons.select(None)
    yield
    addons.select(None)


# ══ Gervi-heimur (eins og í test_enemies) ══════════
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


def make_floor():
    f = Floor(W, H)
    f.fill_rect(1, 1, W - 2, H - 2, T_FLOOR)
    return f


def make_world(player_pos=CENTER + Vector2(100, 0), lit=True, seed=1):
    floor = make_floor()
    bus = Recorder()
    player = Player(Vector2(player_pos), floor, bus=bus)
    player.lantern.drain_mult = 0.0
    flow = FlowField()
    flow.compute(floor, *floor.tile_at(player.pos))
    world = SimpleNamespace(
        floor=floor, player=player, flow=flow, lightmap=FakeLight(lit),
        visible={(x, y) for y in range(H) for x in range(W)}, bus=bus,
        rng=random.Random(seed), collision=CollisionSystem(floor, bus),
        pickups=[], see_all=False)

    def spawn_pickup(kind, pos, amount):
        world.pickups.append((kind, Vector2(pos), amount))

    world.spawn_pickup = spawn_pickup
    return world


def step(world, enemies, n=1, player=False):
    for _ in range(n):
        if player:
            world.player.update(FIXED_DT)
        for e in enemies:
            if e.alive:
                e.update(FIXED_DT)
        world.collision.update_attacks(FIXED_DT, world.player)


def put(world, pos):
    world.player.pos = Vector2(pos)
    world.player.prev_pos = Vector2(pos)


# ══ Skráning, gögn og grid ══════════════════════════
def test_registered_when_addons_discovered():
    classes = addons.discover()
    assert Haunts in classes
    assert ENEMY_CLASSES["haugbui"] is Haugbui
    assert ENEMY_CLASSES["gluggagaegir"] is Gluggagaegir


@pytest.mark.parametrize("eid", ["haugbui", "gluggagaegir"])
def test_enemies_entry_has_base_keys(eid):
    cfg = ENEMIES[eid]
    for k in BASE_KEYS:
        assert k in cfg, k
    assert cfg["damage"] in (1, 2)
    assert cfg["threat"] == 0
    assert eid in strings.ENEMY_NAMES


def test_numbers_from_spec():
    h, g = ENEMIES["haugbui"], ENEMIES["gluggagaegir"]
    assert (h["hp"], h["speed"], h["radius"], h["damage"], h["silver"]) == (90, 30, 9, 2, (20, 30))
    assert (h["windup_ms"], h["recover_ms"], h["flame_windup_ms"], h["flame_damage"]) == (900, 800, 800, 1)
    assert (g["hp"], g["radius"], g["damage"], g["silver"], g["windup_ms"]) == (40, 6, 1, (4, 8), 500)


def test_grids_in_extra_sprites_with_palette_letters():
    for name in P18_SPRITES:
        assert name in EXTRA_SPRITES and name not in SPRITES
        grid = EXTRA_SPRITES[name]["grid"]
        assert len({len(r) for r in grid}) == 1
        for row in grid:
            for ch in row:
                assert ch in PALETTE or ch in ".*", (name, ch)
    assert len(EXTRA_SPRITES["haugbui"]["grid"]) == 24
    assert len(EXTRA_SPRITES["haugbui"]["grid"][0]) == 24
    assert len(SPRITES) == EXPECTED["sprites"]


def test_not_in_any_pool():
    from solhvorf.config import WAVES
    for pool in WAVES["pools"].values():
        assert "haugbui" not in pool and "gluggagaegir" not in pool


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


@pytest.mark.parametrize("cls", [Haugbui, Gluggagaegir])
def test_draw_lit_and_dark(assets, cls):
    world = make_world(player_pos=(300, 200))
    e = cls(world, (120, 120))
    step(world, [e])
    s = _blank()
    e.draw(s, (0, 0), 1.0)
    assert _nonblack(s) > 30
    world.lightmap.lit = False
    step(world, [e])
    assert not e.lit
    s = _blank()
    e.draw(s, (0, 0), 1.0)
    assert _nonblack(s) == 0
    em = _blank()
    e.draw_emissive(em, (0, 0), 1.0)
    eye = pygame.Color(EXTRA_SPRITES[e.enemy_id]["eye"])
    n_eyes = pygame.mask.from_threshold(em, (eye.r, eye.g, eye.b), (1, 1, 1, 255)).count()
    assert n_eyes > 0 and _nonblack(em) == n_eyes


# ══ Haugbúi ═════════════════════════════════════════
def test_haugbui_hp_scales_by_floor():
    world = make_world()
    assert Haugbui(world, CENTER, biome_index=1).hp == 90
    assert Haugbui(world, CENTER, biome_index=2).hp == 126
    assert Haugbui(world, CENTER, biome_index=3).hp == round(90 * 1.4 * 1.4)


def test_haugbui_never_leaves_leash_3000_steps():
    """Sunna hleypur í hringi um hauginn, út fyrir tauminn og burt; Haugbúinn fer aldrei
    lengra en leash frá haugnum (og nær að jaðrinum)."""
    world = make_world(player_pos=CENTER + Vector2(40, 0))
    world.player.iframes_ms = 1e12
    h = Haugbui(world, CENTER)
    leash = ENEMIES["haugbui"]["leash"]
    far = 0.0
    for i in range(3000):
        t = i / STEPS_PER_S
        phase = (i // 600) % 3
        if phase == 0:            # hleypur í hringi, inn og út fyrir tauminn
            r = 50 + 120 * (0.5 + 0.5 * math.sin(t * 0.7))
            pos = CENTER + Vector2(math.cos(t * 1.3), math.sin(t * 1.3)) * r
        elif phase == 1:          # stendur rétt utan taumsins (innan return_dist)
            pos = CENTER + Vector2(-130, 20)
        else:                     # hleypur burt
            pos = CENTER + Vector2(1, 0.3) * min(260, (i % 600) * 0.6)
        pos.x = max(2 * TILE, min((W - 2) * TILE, pos.x))
        pos.y = max(2 * TILE, min((H - 2) * TILE, pos.y))
        put(world, pos)
        step(world, [h])
        d = (h.pos - h.home).length()
        assert d <= leash + 1e-6
        far = max(far, d)
    assert far > leash - 4


def test_haugbui_goes_home_and_heals_when_player_leaves():
    world = make_world(player_pos=CENTER + Vector2(60, 0))
    world.player.iframes_ms = 1e12
    h = Haugbui(world, CENTER)
    step(world, [h], 120)
    assert h.fsm.state in ("chase", "windup", "attack", "recover")
    assert (h.pos - h.home).length() > 5
    h.hp = 50
    put(world, CENTER + Vector2(ENEMIES["haugbui"]["return_dist"] + 60, 0))
    step(world, [h], 60)
    assert h.fsm.state == "home"
    step(world, [h], 600)
    assert (h.pos - h.home).length() <= ENEMIES["haugbui"]["home_eps"] + 1e-6
    assert h.hp > 50
    healed = h.hp
    step(world, [h], 600)
    assert h.hp > healed or h.hp == h.max_hp
    put(world, CENTER + Vector2(70, 0))
    step(world, [h], 3)
    assert h.fsm.state == "chase"


def _run_before(states, name, end, start=0):
    """Vísar fyrstu samfelldu runu stöðunnar `name` á bilinu [start, end)."""
    out = []
    for i in range(start, end):
        if states[i] == name:
            out.append(i)
        elif out:
            break
    return out


def _last_run(states, name, end):
    """Vísar síðustu samfelldu runu stöðunnar `name` á undan `end`."""
    out = []
    i = end - 1
    while i >= 0 and states[i] != name:
        i -= 1
    while i >= 0 and states[i] == name:
        out.insert(0, i)
        i -= 1
    return out


def test_haugbui_strike_900ms_windup_and_2_damage():
    world = make_world(player_pos=CENTER + Vector2(20, 0))
    h = Haugbui(world, CENTER)
    h.flame_cd_ms = 1e9
    h.fsm.set_state("chase")
    hp_log, states = [], []
    for _ in range(150):
        step(world, [h])
        hp_log.append(world.player.hp)
        states.append(h.fsm.state)
    first_hit = next(i for i, hp in enumerate(hp_log) if hp < 6)
    assert hp_log[first_hit] == 4
    windup = _run_before(states, "windup", first_hit)
    assert first_hit > windup[-1]
    assert (first_hit - windup[0] + 1) * 1000 / STEPS_PER_S == pytest.approx(900, abs=17)
    # Rauð hringviðvörun með radíus hit_range um hann í aðdragandanum
    world2 = make_world(player_pos=CENTER + Vector2(20, 0))
    h2 = Haugbui(world2, CENTER)
    h2.flame_cd_ms = 1e9
    h2.fsm.set_state("chase")
    step(world2, [h2], 3)
    a = world2.collision.attacks[0]
    assert a.phase == "telegraph" and a.shape == "circle"
    assert a.radius == ENEMIES["haugbui"]["hit_range"] and a.damage == 2
    # Hvíld (refsigluggi) eftir höggið
    rec = _run_before(states, "recover", len(states), start=first_hit)
    assert len(rec) == pytest.approx(ENEMIES["haugbui"]["recover_ms"] * STEPS_PER_S / 1000,
                                     abs=1)


def test_haugbui_flame_800ms_warning_then_1_damage():
    world = make_world(player_pos=CENTER + Vector2(80, 0))
    h = Haugbui(world, CENTER)
    h.flame_cd_ms = 0.0
    h.fsm.set_state("chase")
    target = Vector2(world.player.pos)
    step(world, [h])
    assert len(h.flames) == 1
    flame = h.flames[0]
    assert flame.attack.shape == "circle" and flame.attack.radius == 20
    assert flame.attack.center == target and flame.attack.damage == 1
    assert flame.attack.telegraph_ms == 800
    # Sunna stendur kyrr á lendingarstaðnum (Haugbúinn nær henni ekki á 800 ms)
    hp_log = []
    for _ in range(60):
        put(world, target)
        step(world, [h])
        hp_log.append(world.player.hp)
    first = next(i for i, hp in enumerate(hp_log) if hp < 6)
    assert (first + 2) * 1000 / STEPS_PER_S == pytest.approx(800, abs=17)
    assert world.player.hp == 5
    # Næsti logi ekki fyrr en eftir flame_cd_ms
    assert h.flame_cd_ms > 0


def test_haugbui_flare_does_not_stun_but_douses_flames():
    world = make_world(player_pos=CENTER + Vector2(80, 0))
    h = Haugbui(world, CENTER)
    h.flame_cd_ms = 0.0
    h.fsm.set_state("chase")
    step(world, [h], 5)
    assert len(h.live_flames()) == 1
    assert len(world.collision.attacks) == 1
    h.on_flare()
    assert h.stun_ms == 0 and not h.stunned
    assert h.live_flames() == []
    assert world.collision.attacks == []
    step(world, [h], 60)
    assert world.player.hp == 6


def test_flare_used_event_douses_all_haugbui_flames():
    world = make_world(player_pos=CENTER + Vector2(80, 0))
    h = Haugbui(world, CENTER)
    h.flame_cd_ms = 0.0
    h.fsm.set_state("chase")
    step(world, [h], 2)
    run = SimpleNamespace(enemies=[h], spawn_queue=[])
    addon = Haunts(run)
    addon._on_flare_used(pos=Vector2(world.player.pos) + Vector2(FLARE["radius"] + 40, 0))
    assert len(h.live_flames()) == 1          # utan Blossans
    addon._on_flare_used(pos=Vector2(world.player.pos))
    assert h.live_flames() == []


def test_haugbui_drops_one_silver_pickup_20_30():
    for seed in range(20):
        world = make_world(seed=seed)
        h = Haugbui(world, CENTER)
        h.take_damage(100000)
        silver = [a for kind, _, a in world.pickups if kind == "silver"]
        assert len(silver) == 1 and 20 <= silver[0] <= 30


# ══ Kistuherbergið ══════════════════════════════════
def _floors(biome):
    gen = FloorGenerator()
    for s in SEEDS:
        yield s, gen.generate(s, biome)


def test_haug_in_50_percent_of_chest_rooms():
    n = hits = 0
    for biome in (1, 2, 3):
        for s, floor in _floors(biome):
            n += 1
            plan = plan_haug(floor, s, biome)
            if plan is not None:
                hits += 1
                room = plan["room"]
                assert room.type == "chest"
                assert room.contains_tile(*floor.tile_at(plan["home"]))
                assert 0 < (plan["home"] - plan["chest"]).length() <= 3 * TILE
    assert abs(hits / n - HAUNTS["haug_chance"]) <= 0.08


def test_plans_are_deterministic():
    floor = FloorGenerator().generate(7, 3)
    assert plan_haug(floor, 7, 3) == plan_haug(floor, 7, 3)
    assert plan_glugg(floor, 7, 3) == plan_glugg(floor, 7, 3)


def _make_game():
    from solhvorf.game import Game
    return Game(headless=True, save_path=None, audio=False)


def _start(seed, biome, classes):
    from solhvorf.states.run import RunState
    game = _make_game()
    run = RunState(game)
    game.stack.switch(run, seed=seed, biome_index=biome, weapon="atgeir",
                      addon_classes=classes)
    run.player.iframes_ms = 1e12
    run.player.lantern.drain_mult = 0.0
    return game, run


def _seed_with(biome, want):
    gen = FloorGenerator()
    for s in range(1000, 1400):
        if (plan_haug(gen.generate(s, biome), s, biome) is not None) == want:
            return s
    raise AssertionError("ekkert seed")


def _chest(run):
    from solhvorf.entities.props import Chest
    return next(p for p in run.props if isinstance(p, Chest))


def _open_chest_and_run(game, run, steps):
    chest = _chest(run)
    run.player.pos = Vector2(chest.pos) + Vector2(0, 14)
    run.player.prev_pos = Vector2(run.player.pos)
    gates = [g for gs in run.room_gates.values() for g in gs] + list(run.boss_gates)
    closed_before = [g.closed for g in gates]
    silver0 = run.ctx.silver
    chest.interact(run.player)
    for _ in range(steps):
        game.step_frame(FIXED_DT, [])
    return run.ctx.silver - silver0, gates, closed_before


def test_chest_opened_wakes_haugbui_once():
    seed = _seed_with(1, True)
    game, run = _start(seed, 1, [Haunts])
    addon = run.addons.get("haunts")
    assert addon.haug_state == "sleeping"
    steps = int(HAUNTS["rise_ms"] / 1000 * STEPS_PER_S) + 4
    _, gates, closed_before = _open_chest_and_run(game, run, steps)
    assert run.hud.banner_text == strings.BANNERS["haugbui"] == "Haugbúinn vaknar."
    hb = [e for e in run.enemies if isinstance(e, Haugbui)]
    assert len(hb) == 1 and addon.haug_state == "risen"
    assert hb[0].home == addon.haug["home"]
    # Annað chest_opened vekur engan
    run.bus.emit("chest_opened", pos=Vector2(_chest_pos(addon)), silver=0, oil=0)
    for _ in range(steps):
        game.step_frame(FIXED_DT, [])
    assert len([e for e in run.enemies if isinstance(e, Haugbui)]) == 1
    # Engar hurðir læsast og enginn bardagi hefst
    assert [g.closed for g in gates] == closed_before
    assert not run.director.active
    assert hb[0] not in run.director.enemies
    game.close()


def _chest_pos(addon):
    return addon.haug["chest"]


def test_no_haug_no_haugbui():
    seed = _seed_with(1, False)
    game, run = _start(seed, 1, [Haunts])
    assert run.addons.get("haunts").haug is None
    _open_chest_and_run(game, run, 80)
    assert not any(isinstance(e, Haugbui) for e in run.enemies + run.spawn_queue)
    game.close()


def test_chest_contents_and_rng_same_with_and_without_addon():
    seed = _seed_with(1, True)
    results = []
    for classes in ([Haunts], []):
        game, run = _start(seed, 1, classes)
        state = run.rng.getstate()
        gained, _, _ = _open_chest_and_run(game, run, 2)
        results.append((state, gained))
        game.close()
    assert results[0] == results[1]


def test_haugbui_vanishes_with_floor():
    seed = _seed_with(1, True)
    game, run = _start(seed, 1, [Haunts])
    _open_chest_and_run(game, run, 80)
    assert any(isinstance(e, Haugbui) for e in run.enemies)
    run.ctx.next_biome()
    run.load_floor()
    assert not any(isinstance(e, Haugbui) for e in run.enemies + run.spawn_queue)
    game.close()


# ══ Gluggagægir ═════════════════════════════════════
def look(world, angle_deg, target):
    """Sunna miðar angle_deg gráður frá stefnunni að target (0 = beint á hann)."""
    p = world.player
    d = (Vector2(target) - p.pos)
    d = d.normalize() if d.length_squared() > 0 else Vector2(1, 0)
    p.aim = p.pos + d.rotate(angle_deg) * 50


def test_glugg_watched_in_light_is_statue_300_steps():
    world = make_world(player_pos=CENTER + Vector2(60, 0), lit=True)
    g = Gluggagaegir(world, CENTER)
    look(world, 0, g.pos)
    pos0 = Vector2(g.pos)
    step(world, [g], 2)
    assert g.fsm.state == "stalk" and g.frozen and g.watched
    for _ in range(300):
        step(world, [g])
        assert g.pos == pos0
    assert world.collision.attacks == [] and world.player.hp == 6
    assert g.sprite == "gluggagaegir_steinn"
    # Knockback hreyfir ekki styttuna
    g.apply_knockback(Vector2(20, 0))
    step(world, [g], 10)
    assert g.pos == pos0


def test_glugg_unseen_in_light_sneaks_55_after_250ms():
    world = make_world(player_pos=CENTER + Vector2(100, 0), lit=True)
    g = Gluggagaegir(world, CENTER)
    look(world, 0, g.pos)
    step(world, [g], 5)                     # séður: stytta, þíðutími fullur
    assert g.frozen
    look(world, 180, g.pos)
    unfreeze = ENEMIES["gluggagaegir"]["unfreeze_ms"]
    x0 = g.pos.x
    n_wait = int(unfreeze * STEPS_PER_S / 1000)
    step(world, [g], n_wait - 1)
    assert g.pos.x == x0                    # bíður unfreeze_ms
    assert not g.frozen and g.sneaking and g.sprite == "gluggagaegir"
    step(world, [g], 2)
    x1 = g.pos.x
    step(world, [g], STEPS_PER_S // 2)
    assert (g.pos.x - x1) * 2 == pytest.approx(ENEMIES["gluggagaegir"]["sneak_speed"], abs=2)
    assert ENEMIES["gluggagaegir"]["sneak_speed"] == 55


@pytest.mark.parametrize("angle,seen", [(74, True), (-74, True), (76, False), (-76, False),
                                        (0, True), (180, False)])
def test_glugg_see_angle_boundary(angle, seen):
    assert ENEMIES["gluggagaegir"]["see_half_angle"] == 75
    world = make_world(player_pos=CENTER + Vector2(80, 0), lit=True)
    g = Gluggagaegir(world, CENTER)
    look(world, angle, g.pos)
    step(world, [g])
    assert g.watched is seen and g.frozen is seen


def test_glugg_aim_on_self_uses_facing():
    world = make_world(player_pos=CENTER + Vector2(80, 0), lit=True)
    g = Gluggagaegir(world, CENTER)
    p = world.player
    p.aim = Vector2(p.pos)
    p.facing = -1                           # snýr til vinstri, að honum
    step(world, [g])
    assert g.watched
    p.facing = 1
    step(world, [g])
    assert not g.watched


def test_glugg_behind_her_in_light_windup_500ms_and_1_damage():
    world = make_world(player_pos=CENTER + Vector2(40, 0), lit=True)
    g = Gluggagaegir(world, CENTER)
    g.fsm.set_state("stalk")
    states, hp_log = [], []
    for _ in range(150):
        look(world, 180, g.pos)
        step(world, [g])
        states.append(g.fsm.state)
        hp_log.append(world.player.hp)
    first = next(i for i, hp in enumerate(hp_log) if hp < 6)
    assert hp_log[first] == 5
    windup = _last_run(states, "windup", first)
    assert first > windup[-1]
    assert (first - windup[0] + 1) * 1000 / STEPS_PER_S == pytest.approx(500, abs=17)
    tele = world.bus.of("telegraph")
    assert tele and tele[0]["source_id"] == "gluggagaegir"


def test_glugg_windup_cancelled_when_she_turns():
    world = make_world(player_pos=CENTER + Vector2(14, 0), lit=True)
    g = Gluggagaegir(world, CENTER)
    g.fsm.set_state("stalk")
    look(world, 180, g.pos)
    step(world, [g], 3)
    assert g.fsm.state == "windup" and len(world.collision.attacks) == 1
    # Viðvörunin nær fram fyrir hana (hún snýr baki í hann en sér hringinn)
    a = world.collision.attacks[0]
    assert a.radius >= (world.player.pos - g.pos).length()
    step(world, [g], 10)
    look(world, 0, g.pos)
    step(world, [g])
    assert g.fsm.state == "stalk" and g.frozen and world.collision.attacks == []
    for _ in range(120):
        look(world, 0, g.pos)
        step(world, [g])
    assert world.player.hp == 6


def test_glugg_no_windup_before_unfreeze():
    world = make_world(player_pos=CENTER + Vector2(14, 0), lit=True)
    g = Gluggagaegir(world, CENTER)
    g.fsm.set_state("stalk")
    look(world, 0, g.pos)
    step(world, [g], 3)
    look(world, 180, g.pos)
    n = int(ENEMIES["gluggagaegir"]["unfreeze_ms"] * STEPS_PER_S / 1000)
    step(world, [g], n - 1)
    assert g.fsm.state == "stalk"
    step(world, [g], 3)
    assert g.fsm.state == "windup"


def test_glugg_approaches_in_dark_and_hits_after_500ms():
    world = make_world(player_pos=CENTER + Vector2(100, 0), lit=False)
    g = Gluggagaegir(world, CENTER)
    look(world, 0, g.pos)                    # hún horfir á hann, en það er myrkur
    d0 = g.dist_to(world.player)
    step(world, [g], 20)
    assert g.dist_to(world.player) < d0 - 20
    assert g.sprite == "gluggagaegir"
    states, hp_log = [], []
    for _ in range(120):
        step(world, [g])
        states.append(g.fsm.state)
        hp_log.append(world.player.hp)
    first = next(i for i, hp in enumerate(hp_log) if hp < 6)
    assert hp_log[first] == 5
    windup = _last_run(states, "windup", first)
    assert first > windup[-1]
    assert (first - windup[0] + 1) * 1000 / STEPS_PER_S == pytest.approx(500, abs=17)


def test_glugg_light_and_gaze_during_windup_cancels():
    """Í myrkri í aðdraganda; ljós fellur á hann meðan hún horfir á hann: hættir við."""
    world = make_world(player_pos=CENTER + Vector2(14, 0), lit=False)
    g = Gluggagaegir(world, CENTER)
    look(world, 0, g.pos)
    g.fsm.set_state("stalk")
    step(world, [g], 3)
    assert g.fsm.state == "windup" and len(world.collision.attacks) == 1
    world.lightmap.lit = True
    step(world, [g])
    assert g.fsm.state == "stalk" and world.collision.attacks == []
    step(world, [g], 120)
    assert world.player.hp == 6


def test_glugg_hurts_still_player_in_real_run_full_oil():
    """Raunverulegt run á 3. hæð (raunverulegt ljós): Sunna stendur kyrr með fullt lýsi
    og miðar frá honum; hann læðist að henni og meiðir hana."""
    from solhvorf.scenes.base import aim
    game, run = _start(WORLD["fallback_seed"], 3, [])
    run.player.iframes_ms = 0.0
    start = run.floor.start_room
    c = Vector2(start.center_px())
    run.player.pos = Vector2(c)
    run.player.prev_pos = Vector2(c)
    run._last_tile = None
    run._update_sight()
    g = run.spawn_enemy("gluggagaegir", c + Vector2(-40, 0))
    run._flush_spawn_queue()
    hp0 = run.player.hp
    lit_seen = False
    for _ in range(400):
        aim(game, run, run.player.pos + Vector2(80, 0))
        game.step_frame(FIXED_DT, [])
        lit_seen = lit_seen or g.lit
        if run.player.hp < hp0:
            break
    assert run.player.lantern.oil > 90
    assert lit_seen and not g.watched
    assert run.player.hp == hp0 - 1
    game.close()


def test_glugg_flare_stuns_and_lights():
    world = make_world(lit=False)
    g = Gluggagaegir(world, CENTER)
    g.on_flare()
    assert g.stunned and g.lit


def test_glugg_sleeps_until_close():
    wake = ENEMIES["gluggagaegir"]["wake_dist"]
    world = make_world(player_pos=CENTER + Vector2(wake + 30, 0), lit=False)
    g = Gluggagaegir(world, CENTER)
    step(world, [g], 60)
    assert g.fsm.state == "idle" and (g.pos - CENTER).length() == 0
    put(world, CENTER + Vector2(wake - 10, 0))
    step(world, [g])
    assert g.fsm.state == "stalk"


def test_glugg_only_floor_3_one_70_percent():
    n3 = hits = 0
    for biome in (1, 2, 3):
        for s, floor in _floors(biome):
            pos = plan_glugg(floor, s, biome)
            if biome != 3:
                assert pos is None
                continue
            n3 += 1
            if pos is None:
                continue
            hits += 1
            assert isinstance(pos, Vector2)
            tx, ty = floor.tile_at(pos)
            assert floor.tiles[ty][tx] in (T_FLOOR, T_BONES)
            room = floor.room_at(pos)
            assert room is None or room.type == "combat"
    assert abs(hits / n3 - HAUNTS["glugg_chance"]) <= 0.08


def _seed_with_glugg():
    gen = FloorGenerator()
    for s in range(2000, 2200):
        if plan_glugg(gen.generate(s, 3), s, 3) is not None:
            return s
    raise AssertionError("ekkert seed")


def test_glugg_in_run_not_part_of_waves():
    seed = _seed_with_glugg()
    game, run = _start(seed, 3, [Haunts])
    game.step_frame(FIXED_DT, [])
    gl = [e for e in run.enemies if isinstance(e, Gluggagaegir)]
    assert len(gl) == 1
    g = gl[0]
    # Inn í bardagaherbergi: bylgjurnar fara í director; Gluggagægir ekki
    room = next(r for r in run.floor.rooms if r.type == "combat")
    run.player.pos = Vector2(room.center_px())
    run.player.prev_pos = Vector2(run.player.pos)
    for _ in range(60):
        game.step_frame(FIXED_DT, [])
        if run.director.active:
            break
    assert run.director.active
    assert g not in run.director.enemies
    for _ in range(600):
        run.director.pending = []
        for e in list(run.director.enemies):
            if e.alive and not e.dead:
                e.die()
        run.director.waves = []
        game.step_frame(FIXED_DT, [])
        if room.state == "cleared":
            break
    assert room.state == "cleared"
    assert g.alive and not g.dead
    game.close()


def test_no_glugg_in_test_room():
    from solhvorf.states.run import RunState
    game = _make_game()
    run = RunState(game)
    game.stack.switch(run, seed=WORLD["fallback_seed"], biome_index=3, test_room=True,
                      addon_classes=[Haunts])
    game.step_frame(FIXED_DT, [])
    assert not any(isinstance(e, (Gluggagaegir, Haugbui)) for e in run.enemies)
    game.close()


# ══ Tölur úr blokkunum stýra hegðun ══════════════════
def test_numbers_drive_behaviour(monkeypatch):
    monkeypatch.setitem(ENEMIES["haugbui"], "leash", 40)
    world = make_world(player_pos=CENTER + Vector2(110, 0))
    world.player.iframes_ms = 1e12
    h = Haugbui(world, CENTER)
    h.flame_cd_ms = 1e9
    h.fsm.set_state("chase")
    step(world, [h], 300)
    assert (h.pos - h.home).length() == pytest.approx(40, abs=1e-6)

    monkeypatch.setitem(ENEMIES["gluggagaegir"], "windup_ms", 250)
    world = make_world(player_pos=CENTER + Vector2(14, 0), lit=False)
    g = Gluggagaegir(world, CENTER)
    g.fsm.set_state("stalk")
    hp_log = []
    for _ in range(40):
        step(world, [g])
        hp_log.append(world.player.hp)
    first = next(i for i, hp in enumerate(hp_log) if hp < 6)
    assert first * 1000 / STEPS_PER_S == pytest.approx(250, abs=34)

    monkeypatch.setitem(HAUNTS, "haug_chance", 1.0)
    monkeypatch.setitem(HAUNTS, "glugg_chance", 0.0)
    plans = [plan_haug(f, s, 1) for s, f in zip(range(40), (FloorGenerator().generate(s, 1)
                                                            for s in range(40)))]
    assert sum(p is not None for p in plans) >= 36
    assert all(plan_glugg(FloorGenerator().generate(s, 3), s, 3) is None for s in range(40))


def test_see_angle_number_drives_behaviour(monkeypatch):
    world = make_world(player_pos=CENTER + Vector2(80, 0), lit=True)
    g = Gluggagaegir(world, CENTER)
    look(world, 30, g.pos)
    step(world, [g])
    assert g.watched
    monkeypatch.setitem(ENEMIES["gluggagaegir"], "see_half_angle", 10)
    step(world, [g])
    assert not g.watched
