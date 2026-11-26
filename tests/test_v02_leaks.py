"""V02 · Lekinn: RunState lifir ekki eftir runið (EventScope, gc.collect, weakref í smoke).

Orsökin (G4): Boss gerist áskrifandi að `player_hit` í `__init__` og afskráir sig aðeins í
`die()`, svo dauði Sunnu eða „Hætta í runi“ í Boss-bardaga hélt heilu RunState á lífi
gegnum game.events. RunState opnar nú EventScope í `enter` og lokar honum í `exit`.
"""

import gc
import weakref

import pytest

from solhvorf import strings
from solhvorf.core.events import EventBus, EventScope
from solhvorf.scenes import _new_game
from solhvorf.scenes.base import boss_hall, step, veteran
from solhvorf.states.game_over import GameOverState
from solhvorf.states.hub import HubState
from solhvorf.states.pause import PauseState
from solhvorf.states.run import RunState

BOSS_BIOMES = {"natttroll": 1, "jolakottur": 2, "gryla": 3}
DEATH_MAX_STEPS = 900               # dauðafade og leiðin á Game over (rúmlega)


def _live_runs():
    gc.collect()
    return sum(1 for o in gc.get_objects() if isinstance(o, RunState))


def _hub_game():
    """Nýr leikur í baðstofunni (vistun í minni); skilar (game, hlustendur í baðstofu)."""
    game = _new_game()
    veteran(game)
    game.open_hub()
    game.fx.clear()
    step(game, 2)
    assert isinstance(game.stack.top, HubState)
    return game, game.events.listener_count()


def _boss_fight(game, boss_id):
    run, boss = boss_hall(game, biome=BOSS_BIOMES[boss_id])
    assert run.ctx.boss_fight and boss.boss_id == boss_id and not boss.dead
    # Bossinn er áskrifandi meðan hann lifir (það sem hélt runinu á lífi)
    assert any(o is boss for fns in game.events._listeners.values() for _, o in fns)
    return run, boss


# ── EventScope ────────────────────────────────────
class _Owner:
    def __init__(self):
        self.calls = 0

    def on(self, **_):
        self.calls += 1


def test_scope_removes_only_its_subscriptions():
    bus = EventBus()
    keep = _Owner()
    keep_fn = keep.on                       # sama fallshlutur utan og innan scope

    def free_fn(**_):
        pass

    bus.subscribe("a", free_fn)
    bus.subscribe("a", keep_fn, owner=keep)
    assert bus.listener_count() == 2

    outer = bus.scope()
    assert isinstance(outer, EventScope)
    o1 = _Owner()
    bus.subscribe("a", o1.on, owner=o1)
    inner = bus.scope()
    o2 = _Owner()
    bus.subscribe("b", o2.on, owner=o2)
    bus.subscribe("a", keep_fn, owner=keep)     # sama fn og owner og utan scope: aðeins þessi fer
    bus.subscribe("a", free_fn)                 # án eiganda: víðvær, stendur
    assert bus.listener_count() == 6
    assert len(inner) == 2 and len(outer) == 3

    inner.close()
    assert inner.closed
    assert bus.listener_count() == 4
    assert bus.listeners("b") == []
    assert bus.listeners("a") == [free_fn, keep_fn, o1.on, free_fn]
    inner.close()                               # í annað sinn: ekkert
    assert bus.listener_count() == 4

    bus.subscribe("c", o2.on, owner=o2)         # ytra scope enn opið: skráð þar
    outer.close()
    assert bus.listener_count() == 3
    assert bus.listeners("a") == [free_fn, keep_fn, free_fn]
    assert bus.listeners("c") == []
    outer.close()
    assert bus.listener_count() == 3

    bus.subscribe("d", o1.on, owner=o1)         # ekkert scope opið: stendur
    assert bus.listener_count() == 4
    bus.emit("a")
    bus.emit("d")
    bus.flush()
    assert keep.calls == 1 and o1.calls == 1 and o2.calls == 0


def test_scope_closed_out_of_order_and_unsubscribed_entries():
    bus = EventBus()
    outer = bus.scope()
    a = _Owner()
    bus.subscribe("x", a.on, owner=a)
    inner = bus.scope()
    b = _Owner()
    bus.subscribe("x", b.on, owner=b)
    bus.unsubscribe_owner(a)                # þegar farin: close() hunsar hana
    outer.close()                           # ytra fyrst: b fer líka (skráð í bæði)
    assert bus.listener_count() == 0
    c = _Owner()
    bus.subscribe("x", c.on, owner=c)       # innra enn opið
    inner.close()
    assert bus.listener_count() == 0
    with bus.scope():
        bus.subscribe("y", c.on, owner=c)
        assert bus.listener_count() == 1
    assert bus.listener_count() == 0


def test_run_enter_opens_scope_and_exit_closes_it():
    game, base = _hub_game()
    run, boss = _boss_fight(game, "natttroll")
    assert run._event_scope is not None and not run._event_scope.closed
    assert game.events.listener_count() > base
    scope = run._event_scope
    game.open_hub()
    game.fx.clear()
    assert scope.closed and run._event_scope is None
    assert not any(o is boss or o is run
                   for fns in game.events._listeners.values() for _, o in fns)
    assert game.events.listener_count() == base


# ── Dauði og „Hætta í runi“ í Boss-bardaga ────────
@pytest.mark.parametrize("boss_id", list(BOSS_BIOMES))
def test_death_in_boss_fight_frees_run(boss_id):
    game, base = _hub_game()
    run, boss = _boss_fight(game, boss_id)
    player = run.player
    player.iframes_ms = 0.0
    assert player.take_damage(99, boss)
    del boss, player
    for _ in range(DEATH_MAX_STEPS):
        step(game)
        if isinstance(game.stack.top, GameOverState):
            break
    assert isinstance(game.stack.top, GameOverState)
    game.stack.top._to_hub()                # „Í baðstofuna“
    game.fx.clear()
    step(game, 2)
    assert isinstance(game.stack.top, HubState)
    ref = weakref.ref(run)
    del run
    gc.collect()
    assert ref() is None
    assert game.events.listener_count() == base
    assert _live_runs() == 0


@pytest.mark.parametrize("boss_id", list(BOSS_BIOMES))
def test_abandon_in_boss_fight_frees_run(boss_id):
    game, base = _hub_game()
    run, boss = _boss_fight(game, boss_id)
    del boss
    ended = []
    rec = _Owner()                          # upptaka með eiganda: fer með runinu
    game.events.subscribe("run_ended", lambda result=None, **_: ended.append(result),
                          owner=rec)
    game.stack.push(PauseState(game), run=run)
    game.stack.top._abandon()               # „Hætta í runi“: abandon() og baðstofan
    game.fx.clear()
    step(game, 2)
    assert ended == ["abandoned"]
    assert isinstance(game.stack.top, HubState)
    ref = weakref.ref(run)
    del run
    gc.collect()
    assert ref() is None
    assert game.events.listener_count() == base
    assert _live_runs() == 0


# ── gc.collect(): aðeins í glugga og smoke ─────────
def test_gc_collect_only_in_window_or_smoke(monkeypatch):
    import solhvorf.states.run as run_mod
    calls = []
    monkeypatch.setattr(run_mod.gc, "collect", lambda *a: calls.append(1) or 0)
    game = _new_game()
    run = RunState(game)
    game.stack.switch(run, biome_index=1)
    game.stack.clear()
    assert calls == []                      # headless án smoke: ekkert gc.collect()
    run_none = RunState(None)
    run_none.enter(biome_index=1, addon_classes=())
    run_none.exit()
    assert calls == []
    game.smoke = True
    run = RunState(game)
    game.stack.switch(run, biome_index=1)   # load_floor
    assert len(calls) == 1
    game.stack.clear()                      # exit
    assert len(calls) == 2
    game.smoke = False
    game.headless = False                   # gluggi (líkt eftir)
    game.stack.switch(RunState(game), biome_index=1)
    game.stack.clear()
    assert len(calls) == 4


# ── --smoke-report ────────────────────────────────
def test_smoke_report_has_live_runs_and_watchdog_lines():
    from solhvorf.game import live_run_states
    game = _new_game()
    game._track_smoke()
    game.smoke = True
    game.start_run()
    game.events.flush()
    lines = game.smoke_report_lines()
    R = strings.SMOKE_REPORT
    assert R["watchdog"].format(n=0) in lines
    live = live_run_states()
    assert live >= 1
    assert R["live_runs"].format(runs=live, listeners=game.events.listener_count()) in lines
    game.events.emit("watchdog", kind="warn", enemy_id="draugur", biome="hraun", seed=1)
    game.events.flush()
    assert R["watchdog"].format(n=1) in game.smoke_report_lines()


@pytest.mark.slow
def test_smoke_20000_at_most_one_live_runstate():
    from solhvorf.game import Game
    game = Game(headless=True)
    counts = []
    orig = game.step_frame
    n = [0]

    def counted(dt, events):
        r = orig(dt, events)
        n[0] += 1
        if n[0] % 2500 == 0:
            counts.append(_live_runs())
        return r

    game.step_frame = counted
    assert game.run(smoke_steps=20000) == 0
    assert len(counts) == 8
    assert max(counts) <= 1, counts
    assert _live_runs() <= 1
    R = strings.SMOKE_REPORT
    assert any(line.startswith(R["live_runs"].split("{")[0]) for line in game.smoke_report_lines())
