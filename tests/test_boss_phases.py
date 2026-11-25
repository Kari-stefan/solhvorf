"""Bossar (kafli 12; kafli 27, test_boss_phases.py): Boss-lotan og Nátttröllið.

Handgerður salur (Floor 30 × 20 með 26 × 16 gólfi), gervi-`world` eins og í
test_enemies.py, raunverulegur EventBus (atburðir afhentir í lok skrefs) og
raunverulegt LightMap svo `is_lit(kinds=...)` sé prófað eins og í leiknum.
"""

import math
import random
from types import SimpleNamespace

import pygame
import pytest
from pygame.math import Vector2

from solhvorf.combat.collision import CollisionSystem
from solhvorf.config import BOSSES, FIXED_DT, FLARE, LAMP, SILVER, TILE, WORLD
from solhvorf.core.events import EventBus
from solhvorf.entities.bosses import BOSS_CLASSES, Boss, Natttroll
from solhvorf.entities.player import Player
from solhvorf.entities.props import Brazier
from solhvorf.render.lighting import LightMap
from solhvorf.world.floor import T_FLOOR, Floor

CFG = BOSSES["natttroll"]
PAT = CFG["patterns"]
STEP_MS = FIXED_DT * 1000.0

HALL = (2, 2, 26, 16)                       # (tx, ty, w, h) gólfsins
LEFT, TOP = HALL[0] * TILE, HALL[1] * TILE
RIGHT, BOTTOM = (HALL[0] + HALL[2]) * TILE, (HALL[1] + HALL[3]) * TILE
CY = 10 * TILE                              # miðlína salarins (y)


def steps_for(ms):
    return int(round(ms / STEP_MS))


class RecBus(EventBus):
    """EventBus sem skráir líka alla atburði sem eru sendir."""

    def __init__(self):
        super().__init__()
        self.events = []

    def emit(self, event, **data):
        self.events.append((event, data))
        super().emit(event, **data)

    def of(self, name):
        return [d for e, d in self.events if e == name]


def make_hall():
    f = Floor(30, 20)
    f.fill_rect(*HALL, T_FLOOR)
    return f


def make_world(player_pos=(300, CY), seed=1, lamp=True):
    floor = make_hall()
    bus = RecBus()
    player = Player(Vector2(player_pos), floor, bus=bus)
    player.lantern.drain_mult = 0.0
    lm = LightMap()
    lm.begin((0, 0, 0))
    if lamp:
        # Lampinn lýsir allan salinn (óvinir í ljósi; telur ekki í Dögum uppi).
        lm.add_light((RIGHT / 2, BOTTOM / 2), 1000, LAMP["color"], kind="lamp")
    world = SimpleNamespace(
        floor=floor, player=player, flow=None, lightmap=lm,
        visible={(x, y) for y in range(floor.h) for x in range(floor.w)}, bus=bus,
        rng=random.Random(seed), collision=CollisionSystem(floor, bus),
        pickups=[], braziers=[], see_all=False)

    def spawn_pickup(kind, pos, amount):
        world.pickups.append((kind, Vector2(pos), amount))

    world.spawn_pickup = spawn_pickup
    world.spawn_projectile = lambda **kw: None
    return world


def make_troll(world, pos=(120, CY), intro=False):
    t = Natttroll(world, Vector2(pos))
    if not intro:
        t.skip_intro()
    return t


def step(world, boss, n=1, player=True):
    """Eitt skref í röð kafla 22: Sunna, Boss, árásarform, EventBus."""
    for _ in range(n):
        if player:
            world.player.update(FIXED_DT)
        if boss.alive:
            boss.update(FIXED_DT)
        world.collision.update_attacks(FIXED_DT, world.player)
        world.bus.flush()


def force(boss, pattern):
    """Byrjar mynstrið strax (telegraph)."""
    boss.pattern = pattern
    boss.last_pattern = pattern
    boss.fsm.set_state("telegraph")


def count_state(world, boss, state, limit=2000):
    n = 0
    while boss.fsm.state == state and n < limit:
        step(world, boss)
        n += 1
    return n


# ── Þröskuldar og phases ──────────────────────────
def test_thresholds_and_hp():
    t = make_troll(make_world())
    assert t.max_hp == t.hp == 900
    assert t.thresholds() == (540, 225)
    assert t.source_id == t.enemy_id == "natttroll"
    assert isinstance(t, Boss) and BOSS_CLASSES["natttroll"] is Natttroll


def test_phase_1_at_541():
    world = make_world()
    t = make_troll(world)
    t.hp = 541
    step(world, t, steps_for(CFG["idle_ms"][0]) + 5)
    assert t.phase == 1
    assert t.fsm.state != "transition"
    assert world.bus.of("boss_phase") == []


def test_phase_2_at_540_from_idle():
    world = make_world()
    t = make_troll(world)
    t.hp = 540
    step(world, t)
    assert t.fsm.state == "transition"
    assert t.phase == 2
    step(world, t, 5)
    assert world.bus.of("boss_phase") == [{"boss_id": "natttroll", "phase": 2}]


def test_phase_3_at_225_from_phase_2():
    world = make_world()
    t = make_troll(world)
    t.phase = 2
    t.hp = 225
    step(world, t)
    assert t.fsm.state == "transition" and t.phase == 3
    assert [e["phase"] for e in world.bus.of("boss_phase")] == [3]


def test_phase_1_straight_to_3_in_one_transition():
    world = make_world()
    t = make_troll(world)
    t.hp = 200
    step(world, t)
    assert t.phase == 3
    step(world, t, steps_for(CFG["transition_ms"]) + steps_for(CFG["idle_ms"][2]) + 10)
    assert [e["phase"] for e in world.bus.of("boss_phase")] == [3]


def test_invulnerable_in_transition_then_takes_damage():
    world = make_world()
    t = make_troll(world)
    t.hp = 540
    step(world, t)
    assert t.fsm.state == "transition"
    n = steps_for(CFG["transition_ms"])
    for _ in range(n - 1):
        assert t.invulnerable
        assert t.take_damage(10) is False
        assert world.collision.deal_damage(t, 10) == 0
        assert t.hp == 540
        step(world, t)
    assert t.fsm.state == "transition"
    step(world, t)
    assert t.fsm.state == "idle"
    assert not t.invulnerable
    assert t.take_damage(10) is True
    assert t.hp == 530


def test_invulnerable_during_intro():
    world = make_world()
    t = make_troll(world, intro=True)
    t.play_intro()
    assert t.fsm.state == "intro"
    n = steps_for(CFG["intro_ms"])
    pos = Vector2(t.pos)
    for _ in range(n - 1):
        assert t.take_damage(50) is False
        step(world, t)
    assert t.hp == 900
    assert t.pos == pos                         # kyrr í innkomu
    step(world, t)
    assert t.fsm.state == "idle"
    assert t.take_damage(50) is True


def test_skip_intro_goes_to_idle():
    t = make_troll(make_world(), intro=True)
    assert t.fsm.state == "intro"
    t.skip_intro()
    assert t.fsm.state == "idle"


def test_transition_waits_for_pattern():
    world = make_world()
    t = make_troll(world)
    force(t, "slam")
    step(world, t, 3)
    t.hp = 500                                  # undir þröskuldi í telegraph
    states = []
    for _ in range(200):
        step(world, t)
        if not states or states[-1] != t.fsm.state:
            states.append(t.fsm.state)
        if t.fsm.state == "transition":
            break
    assert states == ["telegraph", "active", "transition"]
    assert t.phase == 2


def test_transition_waits_in_active_too():
    world = make_world()
    t = make_troll(world)
    force(t, "boulders")
    step(world, t, steps_for(PAT["boulders"]["tele"]) + 2)
    assert t.fsm.state == "active"
    t.hp = 300
    count_state(world, t, "active")
    assert t.fsm.state == "transition" and t.phase == 2


def test_transition_cancels_telegraphing_attacks():
    world = make_world()
    t = make_troll(world)
    force(t, "boulders")
    step(world, t)
    assert len(world.collision.attacks) == 3
    t.hp = 500
    t.start_transition()
    assert world.collision.attacks == []


# ── Mynsturval ────────────────────────────────────
@pytest.mark.parametrize("phase", [1, 2, 3])
def test_choose_pattern_never_repeats_and_uses_phase_patterns(phase):
    t = make_troll(make_world(seed=7))
    t.phase = phase
    seq = [t.choose_pattern() for _ in range(2000)]
    assert all(a != b for a, b in zip(seq, seq[1:]))
    weights = CFG["weights"][phase - 1]
    assert set(seq) == set(weights)
    counts = {k: seq.count(k) for k in weights}
    if phase == 1:
        assert "roar" not in seq
        assert counts["slam"] == max(counts.values())
    if phase == 2:
        assert counts["slam"] == max(counts.values())
        assert counts["roar"] < counts["charge"]
    if phase == 3:
        assert counts["roar"] == min(counts.values())


def test_choose_pattern_same_seed_same_sequence():
    a = make_troll(make_world(seed=11))
    b = make_troll(make_world(seed=11))
    assert [a.choose_pattern() for _ in range(300)] == [b.choose_pattern() for _ in range(300)]


def test_idle_picks_pattern_and_never_repeats_in_loop():
    world = make_world(player_pos=(400, CY))
    t = make_troll(world)
    world.player.iframes_ms = 1e9               # Sunna lifir lotuna af
    pats = []
    prev = t.fsm.state
    for _ in range(4000):
        step(world, t)
        if t.fsm.state == "telegraph" and prev != "telegraph":
            pats.append(t.pattern)
        prev = t.fsm.state
    assert len(pats) >= 5
    assert all(a != b for a, b in zip(pats, pats[1:]))
    assert "roar" not in pats


# ── Lotan: tímar ──────────────────────────────────
def test_idle_800_ms_in_phase_1():
    world = make_world()
    t = make_troll(world)
    assert count_state(world, t, "idle") == steps_for(800)
    assert t.fsm.state == "telegraph"


def test_idle_400_ms_in_phase_3():
    world = make_world()
    t = make_troll(world)
    t.phase = 3
    t.hp = 200
    t.skip_intro()
    assert count_state(world, t, "idle") == steps_for(400)
    assert t.fsm.state == "telegraph"


@pytest.mark.parametrize("pattern", ["slam", "boulders"])
def test_pattern_phase_durations(pattern):
    world = make_world(player_pos=(400, CY))
    world.player.iframes_ms = 1e9
    t = make_troll(world)
    force(t, pattern)
    p = PAT[pattern]
    assert count_state(world, t, "telegraph") == steps_for(p["tele"])
    assert t.fsm.state == "active"
    assert count_state(world, t, "active") == steps_for(p["active"])
    assert t.fsm.state == "recover"
    pos = Vector2(t.pos)
    assert count_state(world, t, "recover") == steps_for(p["recover"])
    assert t.pos == pos                         # kyrr í recover
    assert t.fsm.state == "idle"


# ── Jarðhögg ──────────────────────────────────────
def test_slam_hits_standing_player_for_2_after_700_ms():
    world = make_world()
    t = make_troll(world)
    hp0 = world.player.hp
    force(t, "slam")
    hit_step = None
    for i in range(1, 80):
        step(world, t)
        if world.player.hp != hp0:
            hit_step = i
            break
    assert hit_step == steps_for(700)
    assert world.player.hp == hp0 - 2
    a = world.bus.of("player_hit")
    assert a and a[0]["source_id"] == "natttroll"


def test_slam_misses_if_player_moved_60_px():
    world = make_world()
    t = make_troll(world, pos=(100, CY))
    hp0 = world.player.hp
    force(t, "slam")
    step(world, t, 20)
    world.player.pos += Vector2(0, 60)
    world.player.prev_pos = Vector2(world.player.pos)
    step(world, t, 60)
    assert world.player.hp == hp0


def test_slam_double_in_phase_2_on_new_position():
    world = make_world()
    t = make_troll(world, pos=(100, CY))
    t.phase = 2
    force(t, "slam")
    step(world, t)
    first = list(world.collision.attacks)
    assert len(first) == 1
    p0 = Vector2(first[0].center)
    world.player.pos = Vector2(300, CY + 80)
    world.player.prev_pos = Vector2(world.player.pos)
    second = None
    for _ in range(40):
        step(world, t)
        new = [a for a in world.collision.attacks if a is not first[0]]
        if new:
            second = new[0]
            break
    assert second is not None
    assert first[0].time_ms - second.time_ms == pytest.approx(400, abs=1e-6)
    assert second.telegraph_ms == 700 and second.radius == 40 and second.damage == 2
    assert Vector2(second.center) == Vector2(300, CY + 80) != p0
    # Recover byrjar þegar seinna höggið er búið.
    count_state(world, t, "telegraph")
    assert t.fsm.state == "active"
    n = count_state(world, t, "active")
    assert n == steps_for(150 + 400)
    assert t.fsm.state == "recover"


def test_slam_single_in_phase_1():
    world = make_world()
    t = make_troll(world)
    force(t, "slam")
    made = set()
    for _ in range(steps_for(850)):
        step(world, t)
        made |= {id(a) for a in world.collision.attacks}
    assert len(made) == 1


# ── Grjótkast ─────────────────────────────────────
@pytest.mark.parametrize("phase,count", [(1, 3), (2, 3), (3, 6)])
def test_boulders_count_spread_and_shape(phase, count):
    world = make_world(player_pos=(240, CY))
    t = make_troll(world, pos=(80, CY))
    t.phase = phase
    force(t, "boulders")
    step(world, t)
    attacks = world.collision.attacks
    assert len(attacks) == count
    floor = world.floor
    for a in attacks:
        d = (Vector2(a.center) - world.player.pos).length()
        assert 60 - 1e-6 <= d <= 120 + 1e-6
        tx, ty = floor.tile_at(a.center)
        assert floor.is_floor_tile(tx, ty) and not floor.is_wall(tx, ty)
        assert a.shape == "circle" and a.radius == 20 and a.damage == 1
        assert a.telegraph_ms == 800 and a.active_ms == 400
        assert a.source_id == "natttroll"


def test_boulders_near_wall_retry_onto_floor():
    world = make_world(player_pos=(LEFT + 10, TOP + 10))
    t = make_troll(world, pos=(300, CY))
    t.phase = 3
    for _ in range(20):
        force(t, "boulders")
        step(world, t)
        for a in world.collision.attacks:
            tx, ty = world.floor.tile_at(a.center)
            assert world.floor.is_floor_tile(tx, ty)
        world.collision.attacks.clear()


# ── Áhlaup ────────────────────────────────────────
def charge_world(player_pos=(300, CY), lamp=True):
    world = make_world(player_pos=player_pos, lamp=lamp)
    t = make_troll(world, pos=(180, CY))
    return world, t


def test_charge_direction_locks_at_telegraph_start():
    world, t = charge_world()
    force(t, "charge")
    step(world, t)
    assert t.charge_dir == Vector2(1, 0)
    world.player.pos = Vector2(180, CY + 100)
    world.player.prev_pos = Vector2(world.player.pos)
    step(world, t, 10)
    assert t.charge_dir == Vector2(1, 0)


def test_charge_warning_does_not_hurt_or_dodge():
    world, t = charge_world(player_pos=(260, CY))
    hp0 = world.player.hp
    force(t, "charge")
    step(world, t)
    assert t.warning is not None and t.warning.shape == "segment"
    assert t.warning.width == 36
    assert world.collision.attacks == []
    assert t.warning.p1.x == pytest.approx(RIGHT, abs=0.5)
    # Sunna stendur á strikinu allan telegraph-tímann, líka í i-frames.
    world.player.iframes_ms = 0
    step(world, t, steps_for(600) - 2)
    assert t.fsm.state == "telegraph"
    assert world.player.hp == hp0
    assert world.bus.of("iframe_dodge") == []


def test_charge_speed_stops_at_wall_and_daze_1500():
    world, t = charge_world(player_pos=(300, CY))
    world.player.iframes_ms = 1e9
    force(t, "charge")
    count_state(world, t, "telegraph")
    assert t.fsm.state == "active"
    xs = [t.pos.x]
    while t.fsm.state == "active":
        step(world, t)
        xs.append(t.pos.x)
    deltas = [b - a for a, b in zip(xs, xs[1:])]
    for d in deltas[:-1]:
        assert d == pytest.approx(4.0, abs=0.1)
    assert t.pos.x + t.radius == pytest.approx(RIGHT, abs=0.05)
    assert t.pos.y == pytest.approx(CY)
    assert t.fsm.state == "recover" and t.dazed
    pos = Vector2(t.pos)
    n = count_state(world, t, "recover")
    assert n == steps_for(1500)
    assert t.pos == pos
    assert not t.dazed and t.vulnerable_mult == 1.0


def test_charge_hits_player_once_for_2():
    world, t = charge_world(player_pos=(300, CY))
    p = world.player
    hp0 = p.hp
    force(t, "charge")
    for _ in range(steps_for(600 + 1200) + 5):
        step(world, t)
        p.iframes_ms = 0.0                  # i-frames hindra ekki annað högg: reglan gerir það
    assert p.hp == hp0 - 2
    assert len(world.bus.of("player_hit")) == 1


def test_charge_in_iframes_dodges_once():
    world, t = charge_world(player_pos=(300, CY))
    p = world.player
    hp0 = p.hp
    p.iframes_ms = 1e9
    force(t, "charge")
    step(world, t, steps_for(600 + 1200) + 5)
    assert p.hp == hp0
    assert world.bus.of("iframe_dodge") == [{"source_id": "natttroll"}]


def test_charge_ends_after_1200_ms_without_wall():
    world = make_world(player_pos=(400, CY))
    # Langur salur: bætum við gólfi svo veggurinn sé > 1200 ms × 240 px/s í burtu.
    floor = Floor(400, 20)
    floor.fill_rect(2, 2, 396, 16, T_FLOOR)
    world.floor = floor
    world.collision = CollisionSystem(floor, world.bus)
    world.player.floor = floor
    t = Natttroll(world, Vector2(100, CY))
    t.skip_intro()
    world.player.iframes_ms = 1e9
    force(t, "charge")
    count_state(world, t, "telegraph")
    x0 = t.pos.x
    n = count_state(world, t, "active")
    assert n == steps_for(1200)
    assert t.pos.x - x0 == pytest.approx(240 * 1.2, abs=0.5)


# ── Dagar uppi ────────────────────────────────────
def dazed_troll(kind=None, lamp=True):
    """Tröll sem hleypur á hægri vegginn og er vankað; ljós af tegund `kind` þar."""
    world, t = charge_world(player_pos=(300, CY), lamp=lamp)
    world.player.iframes_ms = 1e9
    if kind is not None:
        world.lightmap.add_light((RIGHT - 24, CY), 64, (255, 255, 255), kind=kind)
    force(t, "charge")
    while t.fsm.state != "recover":
        step(world, t)
    step(world, t)
    return world, t


@pytest.mark.parametrize("kind", ["brazier", "flare"])
def test_daybreak_double_damage_and_longer_daze(kind):
    world, t = dazed_troll(kind)
    assert t.daybreak and t.vulnerable_mult == 2.0
    assert world.collision.deal_damage(t, 12) == 24
    assert t.hp == 900 - 24
    n = 1 + count_state(world, t, "recover")
    assert n == steps_for(2500)
    assert world.bus.of("daybreak") == [{"boss_id": "natttroll"}]
    assert t.vulnerable_mult == 1.0 and not t.daybreak
    assert world.collision.deal_damage(t, 12) == 12


def test_daybreak_not_from_lamp_alone():
    world, t = dazed_troll(None, lamp=True)
    assert not t.daybreak and t.vulnerable_mult == 1.0
    assert world.collision.deal_damage(t, 12) == 12
    n = 1 + count_state(world, t, "recover")
    assert n == steps_for(1500)
    assert world.bus.of("daybreak") == []


def test_daybreak_not_outside_daze():
    world = make_world()
    world.lightmap.add_light((120, CY), 64, (255, 255, 255), kind="brazier")
    t = make_troll(world, pos=(120, CY))
    step(world, t)
    assert t.fsm.state == "idle"
    assert world.collision.deal_damage(t, 12) == 12
    assert world.bus.of("daybreak") == []


def test_daybreak_with_real_brazier():
    world, t = charge_world(player_pos=(300, CY), lamp=True)
    world.player.iframes_ms = 1e9
    b = Brazier((RIGHT - 24, CY - 24), world.floor, bus=world.bus, lit=True)
    world.braziers.append(b)
    world.lightmap.add_light(b.pos, b.light_radius, LAMP["brazier_color"], kind="brazier",
                             tiles=b.light_tiles)
    force(t, "charge")
    while t.fsm.state != "recover":
        step(world, t)
    step(world, t)
    assert t.daybreak
    # Tröllið verður grátt á DAYBREAK_GRAY_MS.
    assert t.gray_fraction() < 0.2
    step(world, t, steps_for(400) + 1)
    assert t.gray_fraction() == 1.0


# ── Öskur ─────────────────────────────────────────
def test_roar_snuffs_braziers_and_pushes_40():
    world = make_world(player_pos=(300, CY))
    t = make_troll(world, pos=(200, CY))
    t.phase = 2
    bs = [Brazier((80, 60), world.floor, bus=world.bus, lit=True),
          Brazier((400, 250), world.floor, bus=world.bus, lit=True),
          Brazier((400, 60), world.floor, bus=world.bus, lit=False)]
    world.braziers.extend(bs)
    hp0 = world.player.hp
    force(t, "roar")
    step(world, t)
    assert t.warning is not None and t.warning.damage == 0
    step(world, t, steps_for(500) - 2)
    assert all(b.lit for b in bs[:2])
    assert world.player.pos.x == pytest.approx(300)
    step(world, t)
    assert t.fsm.state == "active"
    assert not any(b.lit for b in bs)
    step(world, t, 12)
    assert world.player.pos.x - 300 == pytest.approx(40, abs=1)
    assert world.player.pos.y == pytest.approx(CY)
    assert world.player.hp == hp0
    assert world.bus.of("player_hit") == []
    assert len([e for e in world.bus.of("brazier_changed") if not e["lit"]]) == 2


# ── Bossar hunsa Blossa, slow, fear og knockback ──
def test_flare_slow_fear_knockback_ignored():
    world = make_world()
    t = make_troll(world)
    state = t.fsm.state
    t.on_flare()
    t.slow(0.5, 3000)
    t.fear(3000)
    t.stun(3000)
    assert not t.stunned and t.slows == [] and t.fear_ms == 0
    assert t.fsm.state == state
    t.play_intro()                              # kyrr í innkomu
    pos = Vector2(t.pos)
    t.apply_knockback(Vector2(50, 0))
    step(world, t, 10)
    assert t.pos == pos


def test_melee_knockback_does_not_move_boss():
    world = make_world()
    t = make_troll(world)
    t.fsm.set_state("recover")
    t.pattern = "slam"
    t.recover_ms = 5000
    pos = Vector2(t.pos)
    assert world.collision.deal_damage(t, 5, knockback=Vector2(30, 0)) == 5
    step(world, t, 10)
    assert t.pos == pos


# ── Dauði ─────────────────────────────────────────
def test_death_events_silver_and_fade():
    world = make_world()
    t = make_troll(world)
    t.hp = 5
    oil = world.player.lantern.oil
    assert world.collision.deal_damage(t, 10) == 10
    assert t.hp == 0 and t.dead and t.fsm.state == "death"
    step(world, t)
    defeated = world.bus.of("boss_defeated")
    assert defeated == [{"boss_id": "natttroll", "no_hit": True, "oil_left": oil}]
    killed = world.bus.of("enemy_killed")
    assert len(killed) == 1 and killed[0]["enemy_id"] == "natttroll"
    assert killed[0]["elite"] is False
    assert [(k, a) for k, _, a in world.pickups] == [("silver", SILVER["boss"][0])]
    assert world.pickups[0][2] == 40
    assert t.take_damage(10) is False
    step(world, t, steps_for(CFG["death_ms"]) - 2)
    assert t.alive
    step(world, t)
    assert not t.alive
    assert len(world.bus.of("boss_defeated")) == 1


def test_death_no_hit_false_after_player_hit():
    world = make_world()
    t = make_troll(world)
    world.player.take_damage(1, "lava")
    step(world, t)
    assert t.hit_taken
    t.hp = 1
    world.collision.deal_damage(t, 3)
    step(world, t)
    assert world.bus.of("boss_defeated")[0]["no_hit"] is False


def test_death_removes_attacks():
    world = make_world()
    t = make_troll(world)
    force(t, "boulders")
    step(world, t)
    assert world.collision.attacks
    t.hp = 1
    world.collision.deal_damage(t, 3)
    assert world.collision.attacks == []


def test_boss_hp_event_on_every_hit():
    world = make_world()
    t = make_troll(world)
    for dmg in (10, 7, 3):
        world.collision.deal_damage(t, dmg)
    step(world, t)
    assert [e["hp"] for e in world.bus.of("boss_hp")] == [890, 883, 880]
    assert all(e["max_hp"] == 900 and e["boss_id"] == "natttroll"
               for e in world.bus.of("boss_hp"))


# ── Hraði ─────────────────────────────────────────
def test_phase_3_idle_walk_speed_50_in_light():
    world = make_world(player_pos=(400, CY))
    t = make_troll(world, pos=(100, CY))
    t.phase = 3
    t.hp = 200
    t.skip_intro()
    x0 = t.pos.x
    step(world, t, 12)
    assert t.fsm.state == "idle"
    assert (t.pos.x - x0) / (12 * FIXED_DT) == pytest.approx(50.0, abs=0.01)


def test_phase_1_idle_walk_speed_40_in_light():
    world = make_world(player_pos=(400, CY))
    t = make_troll(world, pos=(100, CY))
    x0 = t.pos.x
    step(world, t, 12)
    assert (t.pos.x - x0) / (12 * FIXED_DT) == pytest.approx(40.0, abs=0.01)


# ── Teikning ──────────────────────────────────────
def test_transition_blinks_white():
    from solhvorf.entities.entity import Entity
    from solhvorf.render.assets import AssetFactory
    Entity.assets = Entity.assets or AssetFactory()
    world = make_world()
    t = make_troll(world)
    t.hp = 500
    step(world, t)
    whites = set()
    for _ in range(30):
        whites.add(t.transition_white())
        step(world, t)
    assert whites == {True, False}


def test_boss_in_runstate_updates_and_draws_600_frames():
    from solhvorf.game import Game
    from solhvorf.states.run import RunState
    game = Game(headless=True)
    game.stack.switch(RunState(game), seed=WORLD["fallback_seed"])
    run = game.stack.top
    hall = run.floor.boss_room
    center = Vector2(hall.center_px())
    run.player.pos = center + Vector2(0, 48)
    run.player.prev_pos = Vector2(run.player.pos)
    run.player.iframes_ms = 1e9
    run._last_tile = None
    boss = run.spawn_boss("natttroll", center - Vector2(0, 48))
    assert run.boss is boss and boss.fsm.state == "intro"
    seen = set()
    order = ["slam", "boulders", "charge", "roar"]
    for i in range(600):
        if boss.fsm.state == "idle" and i > steps_for(CFG["intro_ms"]) and order:
            force(boss, order.pop(0))
        if boss.pattern:
            seen.add(boss.pattern)
        run.player.iframes_ms = 1e9
        game.step_frame(FIXED_DT, [])
    assert boss in run.enemies
    assert seen == {"slam", "boulders", "charge", "roar"}
    assert game.screen.get_size() == (1280, 720)


# ── M6-2: í RunState (Boss-salurinn í leiknum) ────
def _run_in_hall():
    from solhvorf.game import Game
    from solhvorf.states.run import RunState
    game = Game(headless=True)
    game.stack.switch(RunState(game), seed=WORLD["fallback_seed"])
    run = game.stack.top
    run._debug_boss()
    run.player.iframes_ms = 1e9
    game.step_frame(FIXED_DT, [])
    boss = run.boss
    assert isinstance(boss, Natttroll) and run.ctx.boss_fight
    boss.skip_intro()
    return game, run, boss


def _swing_at(game, run, boss):
    """Ein sveifla Atgeirs (LMB) beint á tröllið; skilar damage."""
    from solhvorf.config import SCALE
    ox, oy = run.camera.offset()
    target = (int((boss.pos.x - ox) * SCALE), int((boss.pos.y - oy) * SCALE))
    hp = boss.hp
    game.step_frame(FIXED_DT, [pygame.event.Event(pygame.MOUSEMOTION, pos=target, rel=(0, 0),
                                                  buttons=(0, 0, 0)),
                               pygame.event.Event(pygame.MOUSEBUTTONDOWN, pos=target, button=1)])
    game.step_frame(FIXED_DT, [pygame.event.Event(pygame.MOUSEBUTTONUP, pos=target, button=1)])
    return hp - boss.hp


def _place_pair(run, boss, troll_pos, gap=24):
    boss.pos = Vector2(troll_pos)
    boss.prev_pos = Vector2(boss.pos)
    run.player.pos = boss.pos - Vector2(gap, 0)
    run.player.prev_pos = Vector2(run.player.pos)


def test_atgeir_hits_troll_12_in_idle_in_runstate():
    game, run, boss = _run_in_hall()
    hall = run.floor.boss_room
    _place_pair(run, boss, Vector2(hall.center_px()) + Vector2(0, 32))
    game.step_frame(FIXED_DT, [])
    assert boss.fsm.state == "idle"
    _place_pair(run, boss, Vector2(hall.center_px()) + Vector2(0, 32))
    assert _swing_at(game, run, boss) == 12


def test_atgeir_hits_troll_24_on_daybreak_at_lit_brazier_in_runstate():
    game, run, boss = _run_in_hall()
    floor = run.floor
    hall = floor.boss_room
    braziers = [b for b in run.braziers if hall.contains_tile(*floor.tile_at(b.pos))]
    assert len(braziers) == 4
    b = braziers[0]
    b.ignite()
    for _ in range(steps_for(400)):
        game.step_frame(FIXED_DT, [])
    assert b.light_radius == LAMP["brazier_radius"]
    toward_center = Vector2(hall.center_px()) - b.pos
    troll_pos = b.pos + Vector2(24 if toward_center.x > 0 else -24, 0)
    _place_pair(run, boss, troll_pos)
    if toward_center.x <= 0:
        run.player.pos = boss.pos + Vector2(24, 0)
        run.player.prev_pos = Vector2(run.player.pos)
    # Tröllið vankað eftir Áhlaup (recover á charge) við logandi eldstæði.
    boss.pattern = boss.last_pattern = "charge"
    boss.recover_ms = 5000.0
    boss.fsm.set_state("recover")
    game.step_frame(FIXED_DT, [])
    assert boss.dazed and boss.daybreak and boss.vulnerable_mult == 2.0
    while run.hit_stop_ms > 0:                  # Dagar uppi: hit stop úr FEEL
        game.step_frame(FIXED_DT, [])
    assert boss.daybreak
    assert _swing_at(game, run, boss) == 24
