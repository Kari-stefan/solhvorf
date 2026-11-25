"""Lantern og EventBus (kafli 8, 20 og 27)."""

import pytest
from pygame.math import Vector2

from solhvorf.config import FIXED_DT, LAMP
from solhvorf.core.events import EventBus
from solhvorf.entities.lantern import Lantern, light_radius


class Recorder:
    def __init__(self, bus, *events):
        self.log = []
        for ev in events:
            bus.subscribe(ev, self._make(ev))

    def _make(self, ev):
        def fn(**data):
            self.log.append((ev, data))
        return fn

    def names(self):
        return [ev for ev, _ in self.log]

    def of(self, ev):
        return [data for e, data in self.log if e == ev]


def run_for(lantern, seconds):
    for _ in range(int(round(seconds / FIXED_DT))):
        lantern.update(FIXED_DT)


# ── light_radius og radíus ───────────────────────
def test_light_radius_values():
    assert light_radius(100) == 120.0
    assert light_radius(45) == 76.0
    assert light_radius(0) == 40.0


def test_starts_full_and_radius_matches():
    lamp = Lantern()
    assert lamp.oil == LAMP["start_oil"] == 100
    assert lamp.radius() == 120.0
    assert not lamp.low and not lamp.empty


def test_light_mult_scales_radius():
    lamp = Lantern()
    lamp.oil = 45
    lamp.light_mult = 1.2
    assert lamp.radius() == pytest.approx(76.0 * 1.2)


def test_visual_radius_flickers_within_bounds_and_radius_does_not():
    lamp = Lantern()
    lamp.drain_mult = 0.0
    seen = set()
    base = lamp.radius()
    for _ in range(600):
        lamp.update(FIXED_DT)
        assert lamp.radius() == base
        vr = lamp.visual_radius()
        assert abs(vr - base) <= LAMP["flicker_px"]
        seen.add(vr)
    assert len(seen) > 1                        # flöktir í raun


def test_visual_radius_is_deterministic():
    a, b = Lantern(), Lantern()
    for _ in range(300):
        a.update(FIXED_DT)
        b.update(FIXED_DT)
        assert a.visual_radius() == b.visual_radius()


def test_visual_radius_constant_within_flicker_interval():
    lamp = Lantern()
    lamp.drain_mult = 0.0
    steps = int(LAMP["flicker_ms"] / 1000.0 / FIXED_DT)
    lamp.time_ms = 0.0
    first = lamp.visual_radius()
    lamp.time_ms = LAMP["flicker_ms"] - 1
    assert lamp.visual_radius() == first
    assert steps >= 1


# ── Bruni ────────────────────────────────────────
def test_burns_04_per_second():
    lamp = Lantern()
    for _ in range(600):
        lamp.update(FIXED_DT)
    assert lamp.oil == pytest.approx(96.0, abs=1e-6)


def test_full_lamp_lasts_250_seconds():
    lamp = Lantern()
    steps = 0
    while lamp.oil > 0 and steps < 20000:
        lamp.update(FIXED_DT)
        steps += 1
    assert abs(steps - 250 / FIXED_DT) <= 1
    assert lamp.empty


def test_drain_mult_halves_burn():
    lamp = Lantern()
    lamp.drain_mult = 0.5
    run_for(lamp, 10)
    assert lamp.oil == pytest.approx(98.0, abs=1e-6)


def test_oil_never_below_zero_or_above_max():
    lamp = Lantern()
    run_for(lamp, 400)
    assert lamp.oil == 0.0
    lamp.update(FIXED_DT)
    assert lamp.oil == 0.0
    added = lamp.gain(1000)
    assert lamp.oil == LAMP["max_oil"]
    assert added == LAMP["max_oil"]


def test_gain_returns_amount_added():
    lamp = Lantern()
    lamp.oil = 90.0
    assert lamp.gain(30, "barrel") == pytest.approx(10.0)
    assert lamp.oil == 100.0
    assert lamp.gain(5) == 0.0
    lamp.oil = 50.0
    assert lamp.gain(6) == pytest.approx(6.0)
    assert lamp.oil == pytest.approx(56.0)


def test_spend():
    lamp = Lantern()
    lamp.oil = 20.0
    assert lamp.spend(25) is False
    assert lamp.oil == 20.0
    assert lamp.spend(12) is True
    assert lamp.oil == pytest.approx(8.0)
    assert lamp.spend(8) is True
    assert lamp.oil == 0.0
    assert lamp.spend(1) is False
    assert lamp.oil == 0.0


# ── Atburðir ─────────────────────────────────────
def test_oil_changed_on_gain_and_spend():
    bus = EventBus()
    lamp = Lantern(bus)
    rec = Recorder(bus, "oil_changed")
    lamp.spend(12, "special")
    lamp.gain(30, "barrel")
    lamp.spend(500)                     # dugar ekki: enginn atburður
    lamp.gain(5)                        # fullt: enginn atburður
    assert rec.log == []                # ekkert afhent fyrr en flush
    bus.flush()
    changed = rec.of("oil_changed")
    assert len(changed) == 2
    assert changed[0]["delta"] == pytest.approx(-12)
    assert changed[0]["reason"] == "special"
    assert changed[0]["oil"] == pytest.approx(88)
    assert changed[1]["delta"] == pytest.approx(12)
    assert changed[1]["reason"] == "barrel"
    assert changed[1]["oil"] == pytest.approx(100)


def test_oil_changed_on_burn_when_integer_changes():
    bus = EventBus()
    lamp = Lantern(bus)
    rec = Recorder(bus, "oil_changed")
    run_for(lamp, 10)                   # 100 → 96: fjórar heiltölur
    bus.flush()
    burns = rec.of("oil_changed")
    assert len(burns) == 4
    assert all(d["reason"] == "burn" for d in burns)
    # delta er bruni frá síðasta atburði: summan nær að lýsi síðasta atburðar.
    assert sum(d["delta"] for d in burns) == pytest.approx(burns[-1]["oil"] - 100, abs=1e-6)
    assert [int(d["oil"]) for d in burns] == [99, 98, 97, 96]


def test_oil_low_once_and_rearms():
    bus = EventBus()
    lamp = Lantern(bus)
    rec = Recorder(bus, "oil_low")
    lamp.oil = 20.5
    run_for(lamp, 3)                    # fer undir 20
    run_for(lamp, 3)
    bus.flush()
    assert rec.names() == ["oil_low"]
    lamp.gain(10)                       # upp fyrir 20
    bus.flush()
    assert rec.names() == ["oil_low"]
    lamp.spend(15)                      # niður á ný
    bus.flush()
    assert rec.names() == ["oil_low", "oil_low"]


def test_oil_empty_once_at_zero():
    bus = EventBus()
    lamp = Lantern(bus)
    rec = Recorder(bus, "oil_empty")
    lamp.oil = 0.5
    run_for(lamp, 5)
    bus.flush()
    assert rec.names() == ["oil_empty"]
    lamp.gain(1)
    lamp.spend(1)
    bus.flush()
    assert rec.names() == ["oil_empty", "oil_empty"]


# ── EventBus ─────────────────────────────────────
def test_eventbus_emit_waits_for_flush_and_keeps_order():
    bus = EventBus()
    log = []
    bus.subscribe("a", lambda **d: log.append(("a", d)))
    bus.subscribe("b", lambda **d: log.append(("b", d)))
    bus.emit("a", n=1)
    bus.emit("b", n=2)
    bus.emit("a", n=3)
    assert log == []
    bus.flush()
    assert log == [("a", {"n": 1}), ("b", {"n": 2}), ("a", {"n": 3})]
    bus.flush()
    assert len(log) == 3


def test_eventbus_events_from_listener_delivered_same_flush():
    bus = EventBus()
    log = []

    def on_a(**d):
        log.append("a")
        bus.emit("b")

    bus.subscribe("a", on_a)
    bus.subscribe("b", lambda **d: log.append("b"))
    bus.emit("a")
    bus.emit("c")
    bus.flush()
    assert log == ["a", "b"]
    assert bus.pending == 0


def test_eventbus_infinite_chain_is_bounded():
    bus = EventBus()

    def loop(**d):
        bus.emit("x")

    bus.subscribe("x", loop)
    bus.emit("x")
    bus.flush()
    assert bus.pending == 0


def test_eventbus_unsubscribe_and_owner():
    bus = EventBus()
    log = []
    owner = object()
    fa = lambda **d: log.append("a")      # noqa: E731
    fb = lambda **d: log.append("b")      # noqa: E731
    fc = lambda **d: log.append("c")      # noqa: E731
    bus.subscribe("e", fa)
    bus.subscribe("e", fb, owner=owner)
    bus.subscribe("f", fc, owner=owner)
    bus.unsubscribe("e", fa)
    bus.emit("e")
    bus.emit("f")
    bus.flush()
    assert log == ["b", "c"]
    bus.unsubscribe_owner(owner)
    bus.emit("e")
    bus.emit("f")
    bus.flush()
    assert log == ["b", "c"]


def test_eventbus_clear_drops_queue():
    bus = EventBus()
    log = []
    bus.subscribe("e", lambda **d: log.append(d))
    bus.emit("e", x=1)
    bus.clear()
    bus.flush()
    assert log == []


# ── Player ───────────────────────────────────────
def test_player_has_lantern_and_update_burns():
    from solhvorf.entities.player import Player
    from solhvorf.world.floor import Floor, T_FLOOR
    f = Floor(10, 10)
    f.fill_rect(1, 1, 8, 8, T_FLOOR)
    p = Player(Vector2(80, 80), f)
    assert isinstance(p.lantern, Lantern)
    for _ in range(600):
        p.update(FIXED_DT)
    assert p.lantern.oil == pytest.approx(96.0, abs=1e-6)

    bus = EventBus()
    p2 = Player(Vector2(80, 80), f, bus=bus)
    assert p2.lantern.bus is bus


# ── Tunna (M3-2) ─────────────────────────────────
def _floor():
    from solhvorf.world.floor import Floor, T_FLOOR
    f = Floor(10, 10)
    f.fill_rect(1, 1, 8, 8, T_FLOOR)
    return f


def _player(bus=None, oil=100.0):
    from solhvorf.entities.player import Player
    p = Player(Vector2(80, 80), _floor(), bus=bus)
    p.lantern.oil = float(oil)
    p.lantern.drain_mult = 0.0
    return p


def test_barrel_gives_30_oil_and_disappears():
    from solhvorf.entities.props import Barrel
    bus = EventBus()
    rec = Recorder(bus, "barrel_opened")
    p = _player(oil=50)
    barrel = Barrel(Vector2(90, 80), bus=bus)
    assert barrel.prompt_key == "barrel"
    barrel.interact(p)
    assert p.lantern.oil == 80 == 50 + LAMP["barrel_oil"]
    assert barrel.alive is False
    bus.flush()
    assert len(rec.of("barrel_opened")) == 1
    assert tuple(rec.of("barrel_opened")[0]["pos"]) == (90, 80)

    full = _player(oil=90)
    Barrel(Vector2(90, 80)).interact(full)
    assert full.lantern.oil == 100


# ── Blossi ───────────────────────────────────────
from solhvorf.config import FLARE  # noqa: E402


def test_flare_costs_25_and_has_cooldown():
    bus = EventBus()
    rec = Recorder(bus, "flare_used")
    p = _player(bus=bus, oil=100)
    assert p.can_flare()
    assert p.flare() is True
    assert p.lantern.oil == 75 == 100 - FLARE["cost"]
    assert p.flare_cooldown_ms == FLARE["cooldown_ms"] == 3000
    bus.flush()
    used = rec.of("flare_used")
    assert len(used) == 1 and tuple(used[0]["pos"]) == (80, 80)
    assert used[0]["cooldown_ms"] == 3000

    steps = int(round(3.0 / FIXED_DT))
    for _ in range(steps - 1):
        p.update(FIXED_DT)
        assert p.flare() is False
    assert p.lantern.oil == 75
    p.update(FIXED_DT)
    assert p.can_flare()
    assert p.flare() is True
    assert p.lantern.oil == 50


def test_flare_needs_oil():
    p = _player(oil=24)
    assert not p.can_flare()
    assert p.flare() is False
    assert p.lantern.oil == 24 and p.flare_cooldown_ms == 0
    p.lantern.oil = 0.0
    assert not p.can_flare()
    p.lantern.oil = 25.0
    assert p.can_flare()


def _run_game():
    from solhvorf.config import WORLD
    from solhvorf.game import Game
    from solhvorf.states.run import RunState
    game = Game(headless=True)
    game.stack.switch(RunState(game), seed=WORLD["fallback_seed"])
    return game


def _key_event(etype, name):
    import pygame
    return pygame.event.Event(etype, key=pygame.key.key_code(name), mod=0,
                              unicode="", scancode=0)


def test_q_flare_lights_70_px_for_400_ms():
    import math

    import pygame

    from solhvorf.config import TILE
    game = _run_game()
    run = game.stack.top
    for b in run.braziers:
        b.snuff()
    lamp = run.player.lantern
    lamp.oil = 30.0
    lamp.drain_mult = 0.0
    game.step_frame(FIXED_DT, [])
    p = run.player.pos
    target = None
    for k in range(16):
        a = 2 * math.pi * k / 16
        pt = (p.x + 70 * math.cos(a), p.y + 70 * math.sin(a))
        tile = (int(pt[0] // TILE), int(pt[1] // TILE))
        if tile in run.visible and not run.floor.is_wall(*tile):
            target = pt
            break
    assert target is not None
    assert not run.lightmap.is_lit(target)

    game.step_frame(FIXED_DT, [_key_event(pygame.KEYDOWN, "q")])
    assert lamp.oil == 5.0
    assert run.flares
    lit_frames = 0
    for i in range(int(round(0.4 / FIXED_DT))):
        game.step_frame(FIXED_DT, [] if i else [_key_event(pygame.KEYUP, "q")])
        run._collect_lights()
        if run.lightmap.is_lit(target):
            lit_frames += 1
    assert lit_frames >= int(round(0.4 / FIXED_DT)) - 2
    for _ in range(3):
        game.step_frame(FIXED_DT, [])
    run._collect_lights()
    assert not run.flares
    assert not run.lightmap.is_lit(target)
