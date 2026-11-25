"""StateMachine (kafli 20; kafli 27). Prófin um Draug og Stunned bætast við í M4-2."""

import pytest
from pygame.math import Vector2

from solhvorf.config import FIXED_DT
from solhvorf.core.fsm import StateMachine


def test_set_state_resets_time():
    fsm = StateMachine(initial="a")
    fsm.add("a")
    for _ in range(10):
        fsm.update(FIXED_DT)
    assert fsm.time_ms == pytest.approx(10 * 1000 / 60)
    fsm.set_state("b")
    assert fsm.time_ms == 0.0
    assert fsm.state == "b"


def test_set_same_state_resets_time_and_reenters():
    log = []
    fsm = StateMachine()
    fsm.add("a", enter=lambda: log.append("enter"), exit=lambda: log.append("exit"))
    fsm.set_state("a")
    fsm.update(FIXED_DT)
    fsm.set_state("a")
    assert fsm.time_ms == 0.0
    assert log == ["enter", "exit", "enter"]


def test_enter_exit_order():
    log = []
    fsm = StateMachine()
    fsm.add("a", enter=lambda: log.append("enter a"), exit=lambda: log.append("exit a"))
    fsm.add("b", enter=lambda: log.append("enter b"), exit=lambda: log.append("exit b"))
    fsm.set_state("a")
    fsm.set_state("b")
    fsm.set_state("a")
    assert log == ["enter a", "exit a", "enter b", "exit b", "enter a"]


def test_update_calls_current_state_and_advances_time():
    calls = []
    fsm = StateMachine()
    fsm.add("a", update=lambda dt: calls.append(("a", dt, fsm.time_ms)))
    fsm.add("b", update=lambda dt: calls.append(("b", dt, fsm.time_ms)))
    fsm.set_state("a")
    fsm.update(FIXED_DT)
    fsm.update(FIXED_DT)
    fsm.set_state("b")
    fsm.update(FIXED_DT)
    assert [c[0] for c in calls] == ["a", "a", "b"]
    assert all(c[1] == FIXED_DT for c in calls)
    # Tíminn hækkar áður en stöðufallið er kallað.
    assert calls[0][2] == pytest.approx(1000 / 60)
    assert calls[1][2] == pytest.approx(2000 / 60)
    assert calls[2][2] == pytest.approx(1000 / 60)


class Owner:
    def __init__(self):
        self.log = []

    def enter_idle(self):
        self.log.append("enter idle")

    def state_idle(self, dt):
        self.log.append("idle")

    def exit_idle(self):
        self.log.append("exit idle")

    def state_chase(self, dt):
        self.log.append("chase")


def test_owner_methods_used_when_state_not_added():
    owner = Owner()
    fsm = StateMachine(owner, initial="idle")
    fsm.update(FIXED_DT)
    fsm.set_state("chase")      # enter_chase er ekki til: ekkert gerist
    fsm.update(FIXED_DT)
    assert owner.log == ["enter idle", "idle", "exit idle", "chase"]


def test_added_state_overrides_owner_methods():
    owner = Owner()
    fsm = StateMachine(owner)
    fsm.add("idle", update=lambda dt: owner.log.append("added"))
    fsm.set_state("idle")
    fsm.update(FIXED_DT)
    assert owner.log == ["added"]


def test_elapsed_350_after_exactly_21_steps():
    fsm = StateMachine(initial="windup")
    for _ in range(20):
        fsm.update(FIXED_DT)
    assert not fsm.elapsed(350)
    fsm.update(FIXED_DT)
    assert fsm.elapsed(350)


def test_is_in():
    fsm = StateMachine(initial="chase")
    assert fsm.is_in("chase")
    assert fsm.is_in("idle", "chase")
    assert not fsm.is_in("windup", "recover")


# ── M4-2: Draugur og Stunned (mynd 9) ─────────────
from tests.test_enemies import CY, make_world, step  # noqa: E402
from solhvorf.config import FLARE  # noqa: E402
from solhvorf.entities.enemies import Draugur  # noqa: E402


def _draugur_near_player():
    world = make_world(player_x=110)
    d = Draugur(world, (100, CY))
    d.fsm.set_state("chase")
    return world, d


def test_draugur_chase_to_windup_within_18_px():
    world = make_world(player_x=100 + 30)
    d = Draugur(world, (100, CY))
    d.fsm.set_state("chase")
    states = []
    for _ in range(30):
        step(world, [d])
        states.append((d.fsm.state, d.dist_to(world.player)))
        if d.fsm.state == "windup":
            break
    assert states[-1][0] == "windup"
    assert all(s == "chase" for s, _ in states[:-1])
    assert states[-1][1] <= 18 + 1e-6
    assert all(dist > 18 for _, dist in states[:-2])


def test_draugur_windup_attack_recover_chase_timing():
    world, d = _draugur_near_player()
    step(world, [d])
    assert d.fsm.state == "windup"
    step(world, [d], 20)
    assert d.fsm.state == "windup"
    step(world, [d])                    # 21 skref = 350 ms
    assert d.fsm.state == "attack"
    step(world, [d], 5)
    assert d.fsm.state == "attack"
    step(world, [d])                    # 100 ms
    assert d.fsm.state == "recover"
    world.player.pos = Vector2(300, CY)     # svo hann fari ekki strax aftur í windup
    step(world, [d], 29)
    assert d.fsm.state == "recover"
    step(world, [d])                    # 500 ms
    assert d.fsm.state == "chase"


@pytest.mark.parametrize("start_steps,state", [(0, "chase"), (3, "windup"), (28, "recover")])
def test_stunned_overrides_any_state(start_steps, state):
    world = make_world(player_x=300)
    d = Draugur(world, (100, CY))
    d.fsm.set_state(state)
    if state == "windup":
        step(world, [d], start_steps)
        assert world.collision.attacks           # árás í aðdraganda
    d.stun(FLARE["stun_ms"])
    step(world, [d])
    assert d.fsm.state == "stunned"
    assert world.collision.attacks == []         # fellur niður
    step(world, [d], 88)
    assert d.fsm.state == "stunned"
    step(world, [d])                             # 90 skref = 1500 ms
    assert d.fsm.state == "chase"


def test_flare_stuns_from_windup_and_cancels_attack():
    world, d = _draugur_near_player()
    step(world, [d], 10)
    assert d.fsm.state == "windup" and len(world.collision.attacks) == 1
    d.on_flare()
    step(world, [d])
    assert d.fsm.state == "stunned"
    assert world.collision.attacks == []
    assert world.player.hp == 6
