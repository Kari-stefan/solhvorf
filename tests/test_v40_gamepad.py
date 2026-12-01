"""V40 · Stýripinni og endurkortlagning takka, skref 2: stýripinni (PLAN-V3.md, V40).

Enginn pinni er tengdur vélinni og headless notar dummy-rekil: allt er prófað með
gerviatburðum (`CONTROLLERAXISMOTION`, `CONTROLLERBUTTONDOWN` …) og gervi-`Controller`.

Bíða búta í `solhvorf/game.py` (samsetning): `input.menu_mode` stillt eftir efsta skjá,
`pad.dispatch_focus_lost(game)` eftir inntak rammans, `input.bus = game.events` og `Rumble`.
Prófin hér setja þetta upp sjálf (menu_mode, bus, dispatch_focus_lost, Rumble).
"""

from types import SimpleNamespace

import pygame
import pytest
from pygame.math import Vector2

from solhvorf import strings
from solhvorf.config import FIXED_DT, WORLD
from solhvorf.core import pad
from solhvorf.core.events import EventBus

IID = 7
MS = FIXED_DT * 1000.0


# ── Hjálparföll ───────────────────────────────────
def axis(a, v, iid=IID):
    return pygame.event.Event(pad.AXIS_MOTION, instance_id=iid, axis=a,
                              value=int(round(v * 32767)))


def button(name, down=True, iid=IID):
    return pygame.event.Event(pad.BUTTON_DOWN if down else pad.BUTTON_UP, instance_id=iid,
                              button=pad.BUTTON_CODES[name])


def removed(iid=IID):
    return pygame.event.Event(pad.DEVICE_REMOVED, instance_id=iid)


def feed(im, *events):
    im.begin_frame()
    for ev in events:
        im.process_event(ev)


class FakeController:
    def __init__(self, index=0):
        self.index = index
        self.calls = []
        self.closed = False

    def rumble(self, low, high, ms):
        self.calls.append((round(low, 3), round(high, 3), ms))
        return True

    def quit(self):
        self.closed = True


@pytest.fixture(autouse=True)
def _restore_labels():
    from solhvorf.core.input import InputManager
    from solhvorf.ui import keylabels
    yield
    InputManager()
    keylabels.clear_cache()


@pytest.fixture
def im():
    from solhvorf.core.input import InputManager
    return InputManager()


@pytest.fixture
def game():
    from solhvorf.game import Game
    g = Game(headless=True, audio=False)
    g.input.bus = g.events                       # bútur í game.py (samsetning)
    yield g
    g.close()


def _steps(game, n, events=()):
    for i in range(n):
        game.step_frame(FIXED_DT, list(events) if i == 0 else [])


def _run(game):
    from solhvorf.states.run import RunState
    game.stack.switch(RunState(game), seed=WORLD["fallback_seed"])
    _steps(game, 3)
    return game.stack.top


# ── Hreyfing ──────────────────────────────────────
def test_stick_move_vector_unit_and_deadzone(im):
    assert im.deadzone == 0.25
    feed(im, axis(pad.AXIS_LX, 0.2))
    assert im.move_vector() == Vector2(0, 0)
    assert im.device == "kbm"                    # innan dauðsvæðis: ekkert skipti
    feed(im, axis(pad.AXIS_LX, 0.4))
    assert im.device == "pad"
    assert im.move_vector() == Vector2(1, 0)     # alltaf fullur hraði
    feed(im, axis(pad.AXIS_LX, 0.3), axis(pad.AXIS_LY, 0.3))
    v = im.move_vector()
    assert v.length() == pytest.approx(1.0) and v.x == pytest.approx(v.y)
    # Lyklaborð ef hreyfilykill er niðri
    feed(im, pygame.event.Event(pygame.KEYDOWN, key=pygame.K_a, mod=0, unicode="", scancode=0))
    assert im.move_vector() == Vector2(-1, 0) and im.device == "kbm"
    # Krossinn í leik: hreyfilykill
    feed(im, pygame.event.Event(pygame.KEYUP, key=pygame.K_a, mod=0, unicode="", scancode=0),
         axis(pad.AXIS_LX, 0.0), axis(pad.AXIS_LY, 0.0), button("dpad_up"))
    assert im.pressed("move_up") and im.move_vector() == Vector2(0, -1)
    # Dauðsvæðið úr vistuninni
    im.apply_controls({"deadzone": 0.40})
    assert im.deadzone == 0.40
    feed(im, button("dpad_up", False), axis(pad.AXIS_LX, 0.35))
    assert im.move_vector() == Vector2(0, 0)


def test_rt_primary_lt_secondary_and_buttons_in_game(im):
    feed(im, axis(pad.AXIS_RT, 0.8))
    assert im.pressed("primary") and im.held("primary") and im.buffered("primary")
    feed(im, axis(pad.AXIS_RT, 0.1))
    assert im.released("primary") and not im.held("primary")
    feed(im, axis(pad.AXIS_LT, 0.9))
    assert im.pressed("secondary")
    feed(im, button("y"))
    assert im.held("secondary")
    for name, action in (("a", "dash"), ("lb", "dash"), ("b", "flare"), ("rb", "flare"),
                         ("x", "interact"), ("back", "map"), ("start", "pause")):
        feed(im, button(name))
        assert im.pressed(action), name
        feed(im, button(name, False))
        assert im.released(action), name
    feed(im, button("a"))
    assert im.pressed("dash") and not im.pressed("confirm")


def test_a_confirms_and_b_backs_in_menu(im):
    im.menu_mode = True
    feed(im, button("a"))
    assert im.pressed("confirm") and not im.pressed("dash")
    feed(im, button("a", False), button("b"))
    assert im.pressed("pause") and not im.pressed("flare")
    feed(im, button("b", False), button("lb"))
    assert im.pressed("tab_prev")
    feed(im, button("lb", False), button("rb"))
    assert im.pressed("tab_next")
    feed(im, button("rb", False), button("start"))
    assert im.pressed("pause")
    # Hnappur sem var haldið þegar hamurinn skiptir virkar ekki í hinum
    feed(im, button("start", False), button("a"))
    im.menu_mode = False
    feed(im)
    assert not im.held("dash") and not im.held("confirm")


def _press_times(im, frames):
    """ms frá upphafi þegar move_down fór niður (FIXED_DT-rammar)."""
    times = []
    for i in range(frames):
        if i:
            feed(im)
        if im.pressed("move_down"):
            times.append(round(i * MS))
        im.update(FIXED_DT)
    return times


@pytest.mark.parametrize("source", ["dpad", "stick"])
def test_menu_repeat_350_then_120(im, source):
    im.menu_mode = True
    feed(im, button("dpad_down") if source == "dpad" else axis(pad.AXIS_LY, 0.6))
    times = _press_times(im, 60)
    assert times[0] == 0
    assert 350 <= times[1] < 350 + MS + 1
    gaps = [b - a for a, b in zip(times[1:], times[2:])]
    assert gaps and all(abs(g - 120) <= MS for g in gaps)
    assert len(times) == 1 + 1 + int((1000 - times[1]) // 120)
    # Sleppt: engin endurtekning
    feed(im, button("dpad_down", False) if source == "dpad" else axis(pad.AXIS_LY, 0.0))
    im.update(FIXED_DT)
    assert _press_times(im, 40) == []


def test_stick_threshold_in_menu_not_in_game(im):
    im.menu_mode = True
    feed(im, axis(pad.AXIS_LY, 0.4))
    assert not im.pressed("move_down")
    feed(im, axis(pad.AXIS_LY, 0.6))
    assert im.pressed("move_down")
    feed(im, axis(pad.AXIS_LY, 0.0))
    im.menu_mode = False
    feed(im, axis(pad.AXIS_LY, 0.6))
    assert not im.pressed("move_down") and not im.held("move_down")
    assert im.move_vector() == Vector2(0, 1)


# ── Miðun ─────────────────────────────────────────
def test_aim_world_with_origin(im):
    origin = Vector2(100, 50)
    cam = (10, 20)
    im.mouse_pos = (640, 360)
    mouse = Vector2(640 / 2 + 10, 360 / 2 + 20)
    assert im.aim_world(cam) == mouse
    assert im.aim_world(cam, origin) == mouse     # lyklaborð og mús: óbreytt
    feed(im, button("x"))                         # pinni í notkun
    assert im.device == "pad"
    assert im.aim_world(cam, origin, facing=-1) == origin + Vector2(-72, 0)   # snúningur
    assert im.aim_world(cam, origin, facing=1) == origin + Vector2(72, 0)
    feed(im, axis(pad.AXIS_LY, -0.9))
    im.move_vector()
    assert im.aim_world(cam, origin) == origin + Vector2(0, -72)   # síðasta hreyfiátt
    feed(im, axis(pad.AXIS_RX, 1.0))
    aim = im.aim_world(cam, origin)
    assert (aim - origin).length() == pytest.approx(72)
    assert aim == origin + Vector2(72, 0)
    feed(im, axis(pad.AXIS_RX, 0.2))              # innan dauðsvæðis miðunar (0,30)
    assert im.aim_world(cam, origin) == origin + Vector2(0, -72)


def _enemy(x, y, lit=True, dead=False):
    return SimpleNamespace(pos=Vector2(x, y), lit=lit, dead=dead)


def test_aim_assist_picks_lit_enemy_within_25_deg_and_140_px():
    import math
    origin = Vector2(0, 0)
    d = Vector2(1, 0)
    near20 = _enemy(100 * math.cos(math.radians(20)), 100 * math.sin(math.radians(20)))
    near10 = _enemy(130 * math.cos(math.radians(10)), -130 * math.sin(math.radians(10)))
    dark = _enemy(90, 1, lit=False)
    far = _enemy(150, 0)
    wide = _enemy(50 * math.cos(math.radians(30)), 50 * math.sin(math.radians(30)))
    dead = _enemy(60, 0, dead=True)
    assert pad.assist_target(origin, d, [near20, near10, dark, far, wide, dead]) is near10
    assert pad.assist_target(origin, d, [near20, dark]) is near20
    assert pad.assist_target(origin, d, [dark]) is None             # óupplýstur: ekki
    assert pad.assist_target(origin, d, [far, wide, dead]) is None
    player = SimpleNamespace(pos=Vector2(origin), aim=Vector2(72, 0))
    assert pad.assist_aim(player, [near20, dark]) == near20.pos
    assert pad.assist_aim(player, [dark]) is None


def test_aim_assist_in_run(game, monkeypatch):
    """RunState kallar á aðstoðina á eftir aim_world, aðeins með pinna og aim_assist."""
    from solhvorf.states import run as run_mod
    run = _run(game)
    inp = game.input
    calls = []
    spot = Vector2(1, 2)

    def fake(player, enemies, boss=None):
        calls.append((Vector2(player.aim), enemies is run.enemies, boss is run.boss))
        return spot
    monkeypatch.setattr(run_mod, "assist_aim", fake)
    _steps(game, 1)
    assert calls == []                               # lyklaborð og mús: engin aðstoð
    _steps(game, 1, [button("x")])
    _steps(game, 1, [button("x", False), axis(pad.AXIS_RX, 1.0)])
    assert inp.device == "pad"
    assert calls and calls[-1] == (run.player.pos + Vector2(72, 0), True, True)
    assert run.player.aim == spot
    inp.aim_assist = False
    n = len(calls)
    _steps(game, 1)
    assert len(calls) == n and run.player.aim == run.player.pos + Vector2(72, 0)


# ── Tæki og merki ─────────────────────────────────
def test_device_switch_and_labels(game):
    from solhvorf.ui import keylabels
    seen = []
    game.events.subscribe("input_device_changed", lambda **d: seen.append(d["device"]))
    inp = game.input
    assert keylabels.render(strings.PROMPTS["chest"]) == "[E] Opna kistu"
    _steps(game, 1, [button("x")])
    assert inp.device == "pad"
    assert keylabels.render(strings.PROMPTS["chest"]) == "[X] Opna kistu"
    assert keylabels.label("primary", upper=True) == "RT"
    assert keylabels.label("dash", upper=True) == "A"
    assert keylabels.label("secondary", upper=True) == "LT"
    assert keylabels.label("flare", upper=True) == "B"
    inp.menu_mode = False
    assert keylabels.render("[Esc] loka") == "[Start] loka"
    inp.menu_mode = True
    assert keylabels.render("[Esc] loka") == "[B] loka"
    assert keylabels.render("[Enter] Halda áfram") == "[A] Halda áfram"
    assert keylabels.render("WASD: hreyfa") == "LS: hreyfa"
    # Músarhreyfing yfir 2 px: aftur lyklaborð og mús
    pos = inp.mouse_pos
    _steps(game, 1, [pygame.event.Event(pygame.MOUSEMOTION, pos=(pos[0] + 2, pos[1]),
                                        rel=(2, 0), buttons=(0, 0, 0))])
    assert inp.device == "pad"
    _steps(game, 1, [pygame.event.Event(pygame.MOUSEMOTION, pos=(pos[0] + 6, pos[1]),
                                        rel=(4, 0), buttons=(0, 0, 0))])
    assert inp.device == "kbm"
    assert keylabels.render(strings.PROMPTS["chest"]) == "[E] Opna kistu"
    game.events.flush()
    assert seen == ["pad", "kbm"]


def test_hud_draws_pad_labels(game):
    from solhvorf.ui.layout import HUD, SLOT_LABEL_GAP
    _run(game)
    x, y, w, h = HUD["slot_lmb"]["rect"]
    area = pygame.Rect(x - 4, y + h, w + 8, 2 * SLOT_LABEL_GAP)

    def px():
        return pygame.image.tobytes(game.screen.subsurface(area), "RGB")
    before = px()
    _steps(game, 1, [button("x")])
    _steps(game, 1, [button("x", False)])
    assert px() != before                         # „RT“ í stað músartáknsins


# ── Aftenging og tenging ──────────────────────────
def test_disconnect_in_run_pauses(game):
    from solhvorf.states.pause import PauseState
    run = _run(game)
    inp = game.input
    _steps(game, 1, [button("a"), axis(pad.AXIS_LX, 0.9)])
    assert inp.device == "pad" and inp.held("dash")
    # Annar pinni aftengist: ekkert gerist
    _steps(game, 1, [removed(IID + 1)])
    assert not inp.focus_lost and game.stack.top is run
    _steps(game, 1, [removed()])
    assert not inp.held("dash")
    assert inp.move_vector() == Vector2(0, 0) and inp.device == "kbm"
    # Bútur í game.py kallar á þetta á eftir inntaki rammans (þá er fáninn þegar felldur)
    assert pad.dispatch_focus_lost(game) or not inp.focus_lost
    assert isinstance(game.stack.top, PauseState)
    assert not inp.focus_lost and not pad.dispatch_focus_lost(game)
    _steps(game, 2)                               # engin villa


def test_controller_added_opens_and_rows(game, monkeypatch):
    fake = SimpleNamespace(init=lambda: None, Controller=FakeController)
    monkeypatch.setattr(pad, "_controller", fake)
    monkeypatch.setitem(pad._STATE, "init", False)
    inp = game.input
    _steps(game, 1, [pygame.event.Event(pad.DEVICE_ADDED, device_index=0)])
    assert isinstance(inp.pad, FakeController) and inp.pad_connected
    # Flipinn „Stýring“: þrjár línur pinnans á undan „Sjálfgefnir takkar“
    from solhvorf.states.main_menu import MainMenuState
    from solhvorf.states.settings import CONTROLS_TAB, SettingsState
    game.stack.switch(MainMenuState(game))
    _steps(game, 2)
    s = SettingsState(game)
    game.stack.push(s)
    _steps(game, 2)
    s._set_tab(CONTROLS_TAB)
    items = s.ctrl_items()
    assert items[11:] == ["vibration", "aim_assist", "deadzone", "reset_controls"]
    s.ctrl_focus = 11
    s.change_pad_setting("vibration", -1)
    assert game.save_data["controls"]["vibration"] == pytest.approx(0.95)
    assert inp.vibration == pytest.approx(0.95)
    s.change_pad_setting("aim_assist")
    assert game.save_data["controls"]["aim_assist"] is False and inp.aim_assist is False
    for _ in range(10):
        s.change_pad_setting("deadzone", 1)
    assert game.save_data["controls"]["deadzone"] == pytest.approx(0.40)
    for _ in range(10):
        s.change_pad_setting("deadzone", -1)
    assert game.save_data["controls"]["deadzone"] == pytest.approx(0.10)
    assert inp.deadzone == pytest.approx(0.10)
    game.screen.fill((0, 0, 0))
    s.ctrl_scroll = s.ctrl_max_scroll()
    s.draw(game.screen, 0.0)
    # Aftenging utan runs: pinninn lokaður, ekkert brotnar
    fake_pad = inp.pad
    _steps(game, 1, [button("a")])
    _steps(game, 1, [removed()])
    assert fake_pad.closed and inp.pad is None and not inp.pad_connected
    assert s.ctrl_items()[11:] == ["reset_controls"]


def test_no_pygame_controller_module(im, monkeypatch):
    monkeypatch.setattr(pad, "_controller", None)
    monkeypatch.setitem(pad._STATE, "init", False)
    assert pad.init() is False and pad.open_controller(0) is None
    feed(im, pygame.event.Event(pad.DEVICE_ADDED, device_index=0))
    assert im.pad is None
    feed(im, button("a"))
    assert im.pressed("dash")


# ── Titringur ─────────────────────────────────────
def test_no_rumble_without_pad(im):
    from solhvorf.core.rumble import Rumble
    bus = EventBus()
    r = Rumble(bus, im)
    fake = FakeController()
    bus.emit("player_hit", amount=1, source_id="draugur")
    bus.flush()
    assert r.played == [] and fake.calls == []
    im.pad = fake                                  # tengdur en lyklaborð í notkun
    bus.emit("player_hit", amount=1, source_id="draugur")
    bus.flush()
    assert fake.calls == []
    feed(im, button("a"))                          # pinni í notkun
    for event in ("player_hit", "boss_phase", "flare_used"):
        bus.emit(event)
    bus.flush()
    assert fake.calls == [(0.6, 0.6, 180), (0.8, 0.8, 300), (0.3, 0.3, 120)]
    im.vibration = 0.5
    bus.emit("player_hit")
    bus.flush()
    assert fake.calls[-1] == (0.3, 0.3, 180)
    im.vibration = 0.0
    bus.emit("player_hit")
    bus.flush()
    assert len(fake.calls) == 4
    r.close()
    im.vibration = 1.0
    bus.emit("player_hit")
    bus.flush()
    assert len(fake.calls) == 4


# ── Miðunarör ─────────────────────────────────────
def test_aim_arrow_baked_and_only_with_pad(game):
    from solhvorf.addons.aim_arrow import ARROW_SIZE, AimArrowAddon
    right = AimArrowAddon.arrow(0)
    up = AimArrowAddon.arrow(4)
    assert right.get_size() == (ARROW_SIZE, ARROW_SIZE)
    assert right.get_at((4, 2))[:3] != (0, 0, 0) and right.get_at((0, 2))[:3] == (0, 0, 0)
    assert up.get_at((2, 0))[:3] != (0, 0, 0) and up.get_at((2, 4))[:3] == (0, 0, 0)
    for i in range(16):
        assert AimArrowAddon.arrow(i) is AimArrowAddon.arrow(i + 16)
    assert len(AimArrowAddon._cache) == 16
    run = _run(game)
    addon = next(a for a in run.addons.addons if isinstance(a, AimArrowAddon))
    calls = []

    class Spy:
        def blit(self, *a, **k):
            calls.append(a)
    addon.draw_emissive(Spy(), run.camera.offset(1.0), 1.0)
    assert calls == []                              # án pinna: ekkert
    _steps(game, 1, [button("x")])
    _steps(game, 1, [button("x", False), axis(pad.AXIS_RX, -1.0)])
    addon.draw_emissive(Spy(), run.camera.offset(1.0), 1.0)
    assert len(calls) == 1 and calls[0][0] is AimArrowAddon.arrow(8)    # til vinstri
