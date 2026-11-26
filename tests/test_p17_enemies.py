# tests/test_p17_enemies.py: P17 · nýir óvinir I: Útburður, Sending og Galdraveður
import random
from collections import Counter
from types import SimpleNamespace

import pygame
import pytest
from pygame.math import Vector2

from solhvorf import addons, strings
from solhvorf.combat.collision import CollisionSystem
from solhvorf.config import COLORS, ENEMIES, LAMP, FIXED_DT, PALETTE, TILE, WAVES, WORLD
from solhvorf.entities.enemies import ENEMY_CLASSES, Sending, Utburdur
from solhvorf.entities.enemies import utburdur as ub
from solhvorf.entities.entity import Entity
from solhvorf.entities.lantern import Lantern
from solhvorf.entities.player import Player
from solhvorf.render.assets import AssetFactory
from solhvorf.sprites import EXTRA_SPRITES, SPRITES
from solhvorf.world.floor import T_FLOOR, T_WALL, Floor
from solhvorf.world.flow import FlowField
from solhvorf.world.spawner import expand, plan_purchases
from solhvorf.addons import galdravedur as gv
from solhvorf.addons.galdravedur import GALDRAVEDUR, GaldravedurAddon, decide, spawn_points

W, H = 30, 14
CY = 6 * TILE + TILE / 2
NEW = ("utburdur", "sending")
BASE_KEYS = ("cls", "biome", "hp", "speed", "damage", "radius", "threat", "silver", "size")
SEED = WORLD["fallback_seed"]


# ── Hjálparföll ───────────────────────────────────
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


@pytest.fixture(autouse=True)
def _assets():
    old = Entity.assets
    Entity.assets = AssetFactory()
    yield
    Entity.assets = old


def make_floor(wall_col=None):
    f = Floor(W, H)
    f.fill_rect(1, 1, W - 2, H - 2, T_FLOOR)
    if wall_col is not None:
        for ty in range(1, H - 1):
            f.tiles[ty][wall_col] = T_WALL
    return f


def make_world(player_x=20 * TILE, player_y=CY, floor=None, lit=True):
    floor = floor or make_floor()
    bus = Recorder()
    player = Player(Vector2(player_x, player_y), floor, bus=bus)
    player.lantern.drain_mult = 0.0
    flow = FlowField()
    flow.compute(floor, *floor.tile_at(player.pos))
    world = SimpleNamespace(
        floor=floor, player=player, flow=flow, lightmap=FakeLight(lit),
        visible={(x, y) for y in range(H) for x in range(W)}, bus=bus,
        rng=random.Random(1), collision=CollisionSystem(floor, bus),
        projectiles=[], pickups=[], see_all=False, zones=[])
    world.spawn_pickup = lambda kind, pos, amount: world.pickups.append((kind, pos, amount))
    return world


def step(world, enemies, n=1):
    for _ in range(n):
        world.player.update(FIXED_DT)
        for e in enemies:
            if e.alive:
                e.update(FIXED_DT)
        world.collision.update_attacks(FIXED_DT, world.player)


def steps_for(ms):
    return int(round(ms / (FIXED_DT * 1000.0)))


def layer(size=(160, 100)):
    s = pygame.Surface(size, pygame.SRCALPHA)
    s.fill((0, 0, 0, 0))
    return s


def count_px(surf):
    return pygame.mask.from_surface(surf, 1).count()


def colors(surf):
    w, h = surf.get_size()
    out = set()
    for y in range(h):
        for x in range(w):
            c = surf.get_at((x, y))
            if c.a and (c.r, c.g, c.b) != (0, 0, 0):
                out.add((c.r, c.g, c.b))
    return out


# ── Skráning, gögn og útlit ───────────────────────
@pytest.mark.parametrize("eid", NEW)
def test_registered_with_config_and_grid(eid):
    assert eid in ENEMY_CLASSES
    cfg = ENEMIES[eid]
    for k in BASE_KEYS:
        assert k in cfg
    assert cfg["cls"] == ENEMY_CLASSES[eid].__name__
    assert cfg["damage"] in (1, 2)
    assert eid in EXTRA_SPRITES and eid not in SPRITES
    grid = EXTRA_SPRITES[eid]["grid"]
    assert len(grid) == 16 and all(len(r) == 16 for r in grid)
    assert set("".join(grid)) <= set(PALETTE) | {".", "*"}
    assert "*" in "".join(grid)
    assert strings.ENEMY_NAMES[eid]


def test_sprites_count_unchanged_and_new_sprites_distinct():
    assert len(SPRITES) == 31
    grids = [EXTRA_SPRITES["utburdur"]["grid"], EXTRA_SPRITES["sending"]["grid"],
             SPRITES["draugur"]["grid"]]
    assert len({tuple(g) for g in grids}) == 3


@pytest.mark.parametrize("eid", NEW)
def test_draws_lit_and_nothing_unlit(eid):
    cam = (20 * TILE - 80, CY - 50)
    world = make_world(lit=True)
    e = ENEMY_CLASSES[eid](world, (20 * TILE - 40, CY))
    if hasattr(e, "wail_cd_ms"):
        e.wail_cd_ms = 1e9                  # ekkert væl: aðeins veran sjálf
    e.update(FIXED_DT)
    body, em = layer(), layer()
    e.draw(body, cam, 1.0)
    e.draw_emissive(em, cam, 1.0)
    assert count_px(body) > 20
    world.lightmap.lit = False
    e.update(FIXED_DT)
    body, em = layer(), layer()
    e.draw(body, cam, 1.0)
    e.draw_emissive(em, cam, 1.0)
    assert count_px(body) == 0
    eyes = "".join(EXTRA_SPRITES[eid]["grid"]).count("*")
    assert 0 < count_px(em) <= eyes


# ── Útburður ──────────────────────────────────────
def utburdur_world(dx=-60, lit=True):
    world = make_world(lit=lit)
    u = Utburdur(world, (world.player.pos.x + dx, CY))
    u.fsm.set_state("chase")
    return world, u


def run_wail(world, u):
    """Frá chase þar til vælið gellur (skilar fjölda skrefa)."""
    n = 0
    while u.wails == 0 and n < 200:
        step(world, [u])
        n += 1
    return n


def test_utburdur_wails_in_range_with_los():
    world, u = utburdur_world(dx=-90)
    step(world, [u])
    assert u.fsm.state == "windup" and u.kind == ub.KIND_WAIL
    assert world.bus.of("telegraph")
    # utan færis: skríður
    world2, u2 = utburdur_world(dx=-200)
    step(world2, [u2], 5)
    assert u2.fsm.state == "chase"
    # án sjónlínu: ekkert væl
    floor = make_floor(wall_col=17)
    world3 = make_world(floor=floor)
    u3 = Utburdur(world3, (world3.player.pos.x - 90, CY))
    u3.fsm.set_state("chase")
    step(world3, [u3])
    assert u3.kind != ub.KIND_WAIL


def test_wail_warning_is_not_danger_red():
    world, u = utburdur_world(dx=-60)
    step(world, [u], 10)
    assert u.warning is not None
    em = layer((320, 200))
    cam = (u.pos.x - 160, u.pos.y - 100)
    u.warning.draw_emissive(em, cam)
    cols = colors(em)
    assert cols
    danger = pygame.Color(COLORS["danger"])
    assert (danger.r, danger.g, danger.b) not in cols
    # ekkert rautt ráðandi: blátt > rautt í öllum pixlum viðvörunarinnar
    assert all(b >= r for r, g, b in cols)
    assert u.warning not in world.collision.attacks
    assert u.warning.damage == 0


def test_wail_dims_light_for_3000ms_and_keeps_oil():
    world, u = utburdur_world(dx=-60)
    lantern = world.player.lantern
    base = lantern.radius()
    oil = lantern.oil
    n = run_wail(world, u)
    assert n == steps_for(ENEMIES["utburdur"]["wail_windup_ms"]) + 1
    assert u.wail_hit
    mult = ENEMIES["utburdur"]["wail_light_mult"]
    assert lantern.radius() == pytest.approx(base * mult)
    assert lantern.radius() == pytest.approx(base * 0.55)
    assert lantern.oil == oil
    u.alive = False                         # ekkert annað væl
    step(world, [], steps_for(ENEMIES["utburdur"]["wail_ms"]) - 2)
    assert lantern.radius() == pytest.approx(base * mult)
    step(world, [], 3)
    assert lantern.radius() == pytest.approx(base)
    assert lantern.oil == oil
    assert ub.lantern_dim(lantern) == 1.0
    assert lantern.dims == []


def test_wail_outside_ring_or_iframes_no_effect():
    world, u = utburdur_world(dx=-100)      # innan væl-færis (110) en utan hrings (72)
    base = world.player.lantern.radius()
    step(world, [u])
    assert u.kind == ub.KIND_WAIL
    u.pos = Vector2(world.player.pos.x - 100, CY)
    world.player.pos = Vector2(u.pos.x + 100, CY)
    run_wail(world, u)
    assert not u.wail_hit
    assert world.player.lantern.radius() == pytest.approx(base)

    world, u = utburdur_world(dx=-50)
    base = world.player.lantern.radius()
    step(world, [u])
    world.player.iframes_ms = 5000
    run_wail(world, u)
    assert not u.wail_hit
    assert world.player.lantern.radius() == pytest.approx(base)
    assert world.bus.of("iframe_dodge")


def test_utburdur_bite_one_damage_after_400ms():
    world, u = utburdur_world(dx=-12)
    u.wail_cd_ms = 1e9
    hp = world.player.hp
    step(world, [u])
    assert u.fsm.state == "windup" and u.kind == ub.KIND_BITE
    step(world, [u])
    a = u.attack
    assert a is not None and a.telegraph_ms == ENEMIES["utburdur"]["windup_ms"] == 400
    step(world, [u], steps_for(400) - 3)
    assert world.player.hp == hp
    step(world, [u], 4)
    assert world.player.hp == hp - 1


def test_utburdur_flare_stuns_and_cancels_wail():
    world, u = utburdur_world(dx=-60)
    step(world, [u], 5)
    assert u.warning is not None
    u.on_flare()
    step(world, [u])
    assert u.fsm.state == "stunned"
    assert u.warning is None


def test_utburdur_dark_speed():
    world, u = utburdur_world(lit=False)
    u.update(FIXED_DT)
    assert u.speed == pytest.approx(ENEMIES["utburdur"]["speed"] * 1.25)


# ── Lantern.dim_for ───────────────────────────────
def _lamp(oil=100):
    lamp = Lantern()
    lamp.drain_mult = 0.0
    lamp.oil = float(oil)
    return lamp


def tick(lamp, ms):
    for _ in range(steps_for(ms)):
        lamp.update(FIXED_DT)


def test_dim_for_055_for_3000ms_then_full():
    lamp = _lamp()
    base = lamp.radius()
    lamp.dim_for(0.55, 3000)
    assert lamp.radius() == pytest.approx(base * 0.55)
    tick(lamp, 2950)
    assert lamp.radius() == pytest.approx(base * 0.55)
    tick(lamp, 100)
    assert lamp.radius() == pytest.approx(base)
    assert lamp.dims == []


def test_dim_for_does_not_stack():
    lamp = _lamp()
    base = lamp.radius()
    lamp.dim_for(0.55, 3000)
    lamp.dim_for(0.8, 3000)
    assert lamp.radius() == pytest.approx(base * 0.55)
    assert lamp.radius() != pytest.approx(base * 0.44)


def test_dim_for_on_top_of_light_mult_and_dim_keeps_oil():
    lamp = _lamp(60)
    lamp.light_mult = 1.2
    lamp.dim = 0.5
    base = lamp.radius()
    oil = lamp.oil
    lamp.dim_for(0.55, 1000)
    assert lamp.radius() == pytest.approx(base * 0.55)
    assert abs(lamp.visual_radius() - lamp.radius()) <= LAMP["flicker_px"]   # flökt ofan á
    assert lamp.oil == oil
    tick(lamp, 1100)
    assert lamp.radius() == pytest.approx(base)


@pytest.mark.parametrize("oil,radius", [(100, 120), (45, 76), (0, 40)])
def test_no_dim_same_radius(oil, radius):
    lamp = _lamp(oil)
    assert lamp.radius() == pytest.approx(radius)
    lamp.dim_for(0.5, 100)
    lamp.clear_dims()
    assert lamp.radius() == pytest.approx(radius)


# ── Sending ───────────────────────────────────────
def test_sending_passes_through_wall():
    floor = make_floor(wall_col=15)
    world = make_world(player_x=25 * TILE, floor=floor)
    s = Sending(world, (8 * TILE, CY))
    xs = []
    for _ in range(steps_for(4000)):
        step(world, [s])
        xs.append(s.pos.x)
        if s.pos.x > 16 * TILE:
            break
    assert any(floor.is_wall(*floor.tile_at(Vector2(x, CY))) for x in xs)
    assert s.pos.x > 16 * TILE


def test_sending_dies_to_one_damage():
    world = make_world()
    s = Sending(world, (100, CY))
    assert s.hp == 1
    world.collision.deal_damage(s, 1, source=world.player)
    assert s.dead


def _sending_at(dx=-40):
    world = make_world()
    s = Sending(world, (world.player.pos.x + dx, CY))
    return world, s


def test_sending_line_telegraph_then_lunge_hits_still_player():
    world, s = _sending_at()
    hp = world.player.hp
    step(world, [s])
    assert s.fsm.state == "windup"
    step(world, [s])
    a = s.attack
    assert a is not None and a.shape == "segment"
    assert a.telegraph_ms == ENEMIES["sending"]["windup_ms"] == 450
    assert (a.p1 - a.p0).length() == pytest.approx(ENEMIES["sending"]["lunge_px"])
    step(world, [s], steps_for(450) - 3)
    assert world.player.hp == hp
    step(world, [s], 4)
    assert world.player.hp == hp - 1


def test_sending_lunge_misses_player_who_moves():
    world, s = _sending_at()
    hp = world.player.hp
    step(world, [s], 3)
    world.player.pos = Vector2(world.player.pos.x, CY + 40)
    step(world, [s], steps_for(450 + 200))
    assert world.player.hp == hp


def test_sending_rests_600ms():
    world, s = _sending_at()
    world.player.iframes_ms = 1e9
    step(world, [s])
    n = 0
    while s.fsm.state != "recover" and n < 200:
        step(world, [s])
        n += 1
    assert s.fsm.state == "recover"
    step(world, [s], steps_for(600) - 2)
    assert s.fsm.state == "recover"
    step(world, [s], 3)
    assert s.fsm.state != "recover"


def test_sending_flare_stuns():
    world, s = _sending_at(-100)
    s.on_flare()
    step(world, [s])
    assert s.fsm.state == "stunned"


# ── Pool ──────────────────────────────────────────
def test_pool_1_has_utburdur_and_others_unchanged():
    assert "utburdur" in WAVES["pools"][1]
    assert WAVES["pools"][2] == {"nykur": 3, "skoffin": 3, "skotta": 2, "draugur": 2,
                                 "tilberi": 1}
    assert WAVES["pools"][3] == {"stufur": 3, "hurdaskellir": 2, "ketkrokur": 3,
                                 "skoffin": 1, "skotta": 1, "utilegumadur": 1}
    for pool in WAVES["pools"].values():
        assert "sending" not in pool


def test_draugur_most_common_and_budget_4_exact():
    total = Counter()
    for seed in range(300):
        for budget in WAVES["budgets"][1]:
            total.update(expand(plan_purchases(budget, WAVES["pools"][1], WAVES["caps"],
                                               random.Random(seed))))
        ids = plan_purchases(4, WAVES["pools"][1], WAVES["caps"], random.Random(seed))
        assert sum(ENEMIES[i]["threat"] for i in ids) == 4
    assert total.most_common(1)[0][0] == "draugur"
    assert total["utburdur"] > 0


# ── Galdraveður ───────────────────────────────────
def test_galdravedur_never_on_floor_1_or_test_room():
    for seed in range(300):
        assert not decide(seed, 1)[0]
        assert not decide(seed, 2, test_room=True)[0]
        assert not decide(seed, 3, test_room=True)[0]


@pytest.mark.parametrize("biome", (2, 3))
def test_galdravedur_frequency(biome):
    hits = sum(decide(seed, biome)[0] for seed in range(300))
    assert abs(hits / 300 - 0.6) <= 0.08


def test_spawn_points_three_at_140():
    pts = spawn_points(Vector2(500, 500), 30.0)
    assert len(pts) == 3
    for p in pts:
        assert (p - Vector2(500, 500)).length() == pytest.approx(140)


@pytest.fixture(autouse=True)
def _reset_select():
    addons.select(None)
    yield
    addons.select(None)


def start_run(biome=2, test_room=False, seed=SEED):
    from solhvorf.game import Game
    from solhvorf.states.run import RunState
    game = Game(headless=True, save_path=None, audio=False)
    run = RunState(game)
    game.stack.switch(run, seed=seed, biome_index=biome, test_room=test_room,
                      addon_classes=(GaldravedurAddon,))
    run.player.iframes_ms = 1e9
    run.player.lantern.drain_mult = 0.0
    return game, run


def corridor_pos(run):
    from solhvorf.scenes.base import _corridor_tile
    tile, _ = _corridor_tile(run, run.floor.start_room, steps_out=4)
    return Vector2((tile[0] + 0.5) * TILE, (tile[1] + 0.5) * TILE)


def put(run, pos):
    run.player.pos = Vector2(pos)
    run.player.prev_pos = Vector2(pos)


def run_steps(game, n):
    for _ in range(n):
        game.step_frame(FIXED_DT, [])


def test_galdravedur_only_in_corridor_after_two_cleared_rooms_once():
    game, run = start_run(2)
    try:
        g = run.addons.get("galdravedur")
        g.armed, g.fired = True, False
        rng_state = run.rng.getstate()
        run_steps(game, 3)                      # í byrjunarherbergi
        assert not g.fired
        combats = [r for r in run.floor.rooms if r.type == "combat"]
        put(run, corridor_pos(run))
        run_steps(game, 3)                      # gangur, 0 hreinsuð
        assert not g.fired
        combats[0].state = "cleared"
        run_steps(game, 3)                      # 1 hreinsað
        assert not g.fired
        combats[1].state = "cleared"
        center = Vector2(run.player.pos)
        run_steps(game, 1)
        assert g.fired and g.times == 1
        assert run.rng.getstate() == rng_state
        assert run.hud.banner_text == strings.BANNERS["galdravedur"]
        assert len(g.pending) == 3
        for pos, _ in g.pending:
            assert (pos - center).length() == pytest.approx(140, abs=TILE)
        run_steps(game, steps_for(GALDRAVEDUR["telegraph_ms"]) + 2)
        sendings = [e for e in run.enemies if e.enemy_id == "sending"]
        assert len(sendings) == 3
        assert not run.director.active
        # Fer inn í herbergi og aftur út: kemur ekki aftur á sömu hæð
        put(run, Vector2(run.floor.start_room.center_px()))
        run_steps(game, 3)
        put(run, corridor_pos(run))
        run_steps(game, 3)
        assert g.times == 1
    finally:
        game.close()


def test_boss_started_dissolves_sendings():
    game, run = start_run(2)
    try:
        g = run.addons.get("galdravedur")
        put(run, corridor_pos(run))
        p = Vector2(run.player.pos)
        for off in ((-60, 0), (60, 0), (0, -60)):
            run.spawn_enemy("sending", p + Vector2(off))
        g.pending = [[p + Vector2(0, 90), 500.0]]
        run_steps(game, 2)
        assert sum(1 for e in run.enemies if e.enemy_id == "sending" and not e.dead) == 3
        kills = game.save_data["stats"]["total_kills"]
        silver = [k for k in run.pickups if getattr(k, "kind", None) == "silver"]
        run.bus.emit("boss_started", boss_id="jolakottur", max_hp=1000)
        run_steps(game, 30)
        assert not [e for e in run.enemies if e.enemy_id == "sending" and e.alive]
        assert g.pending == []
        assert [k for k in run.pickups if getattr(k, "kind", None) == "silver"] == silver
        assert game.save_data["stats"]["total_kills"] == kills
    finally:
        game.close()


def test_banner_lasts_until_sendings_arrive():
    game, run = start_run(2)
    try:
        g = run.addons.get("galdravedur")
        g.armed, g.fired = True, False
        for r in [r for r in run.floor.rooms if r.type == "combat"][:2]:
            r.state = "cleared"
        put(run, corridor_pos(run))
        run_steps(game, 1)
        assert g.fired
        run_steps(game, steps_for(GALDRAVEDUR["telegraph_ms"]) + 2)
        assert [e for e in run.enemies if e.enemy_id == "sending"]
        assert run.hud.banner_text == strings.BANNERS["galdravedur"]
        assert run.hud.banner_alpha() == 255
    finally:
        game.close()


def test_galdravedur_not_armed_floor_1_and_test_room():
    for kwargs in ({"biome": 1}, {"biome": 2, "test_room": True}):
        game, run = start_run(**kwargs)
        try:
            g = run.addons.get("galdravedur")
            assert not g.armed
        finally:
            game.close()


def test_galdravedur_decision_does_not_touch_run_rng():
    game, run = start_run(2)
    try:
        g = run.addons.get("galdravedur")
        state = run.rng.getstate()
        g.on_floor()
        g.armed = True
        put(run, run.player.pos)
        g.fire()
        assert run.rng.getstate() == state
    finally:
        game.close()


# ── Tölur úr blokkunum (ekki harðkóðaðar) ─────────
def test_numbers_come_from_config(monkeypatch):
    monkeypatch.setitem(ENEMIES["utburdur"], "wail_light_mult", 0.3)
    world, u = utburdur_world(dx=-60)
    base = world.player.lantern.radius()
    run_wail(world, u)
    assert world.player.lantern.radius() == pytest.approx(base * 0.3)

    monkeypatch.setitem(GALDRAVEDUR, "dist", 100)
    monkeypatch.setitem(GALDRAVEDUR, "count", 4)
    pts = spawn_points(Vector2(500, 500), 0.0)
    assert len(pts) == 4
    assert all((p - Vector2(500, 500)).length() == pytest.approx(100) for p in pts)

    monkeypatch.setitem(ENEMIES["sending"], "lunge_px", 30)
    world, s = _sending_at()
    step(world, [s], 2)
    assert (s.attack.p1 - s.attack.p0).length() == pytest.approx(30)
