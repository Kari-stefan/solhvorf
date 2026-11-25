"""StateStack: enter/exit-röð, aðeins efsta state uppfært, overlay-teikning."""

from solhvorf.core.state_stack import StateStack
from solhvorf.states.base import GameState


class Fake(GameState):
    def __init__(self, name, log, overlay=False):
        super().__init__(None)
        self.name = name
        self.log = log
        self.is_overlay = overlay
        self.kwargs = None

    def enter(self, **kwargs):
        self.kwargs = kwargs
        self.log.append(("enter", self.name))

    def exit(self):
        self.log.append(("exit", self.name))

    def handle_input(self, inp):
        self.log.append(("input", self.name))

    def update(self, dt):
        self.log.append(("update", self.name))

    def draw(self, surf, alpha):
        self.log.append(("draw", self.name))


def make(*specs):
    log = []
    stack = StateStack()
    states = [Fake(n, log, overlay=o) for n, o in specs]
    return stack, states, log


def test_push_calls_enter_with_kwargs_and_no_exit_below():
    stack, (a, b), log = make(("a", False), ("b", True))
    stack.push(a)
    stack.push(b, seed=7, floor=2)
    assert log == [("enter", "a"), ("enter", "b")]
    assert b.kwargs == {"seed": 7, "floor": 2}
    assert stack.top is b
    assert len(stack) == 2


def test_pop_calls_exit_and_returns_state():
    stack, (a, b), log = make(("a", False), ("b", True))
    stack.push(a)
    stack.push(b)
    log.clear()
    assert stack.pop() is b
    assert log == [("exit", "b")]
    assert stack.top is a


def test_switch_exits_top_then_enters_new():
    stack, (a, b, c), log = make(("a", False), ("b", False), ("c", False))
    stack.push(a)
    stack.push(b)
    log.clear()
    stack.switch(c, x=1)
    assert log == [("exit", "b"), ("enter", "c")]
    assert c.kwargs == {"x": 1}
    assert stack.states == [a, c]


def test_switch_on_empty_stack_only_enters():
    stack, (a,), log = make(("a", False))
    stack.switch(a)
    assert log == [("enter", "a")]
    assert stack.top is a


def test_only_top_gets_update_and_input():
    stack, (a, b), log = make(("a", False), ("b", True))
    stack.push(a)
    stack.push(b)
    log.clear()
    stack.update(1 / 60)
    stack.handle_input(object())
    assert log == [("update", "b"), ("input", "b")]


def test_overlay_draws_state_below_first():
    stack, (a, b), log = make(("a", False), ("b", True))
    stack.push(a)
    stack.push(b)
    log.clear()
    stack.draw(None, 1.0)
    assert log == [("draw", "a"), ("draw", "b")]


def test_state_below_non_overlay_not_drawn():
    stack, (a, b), log = make(("a", False), ("b", False))
    stack.push(a)
    stack.push(b)
    log.clear()
    stack.draw(None, 1.0)
    assert log == [("draw", "b")]


def test_two_overlays_draw_from_bottom_visible():
    stack, states, log = make(
        ("menu", False), ("run", False), ("pause", True), ("settings", True)
    )
    for s in states:
        stack.push(s)
    log.clear()
    stack.draw(None, 0.5)
    assert log == [("draw", "run"), ("draw", "pause"), ("draw", "settings")]


def test_pop_empty_returns_none():
    stack = StateStack()
    assert stack.pop() is None
    assert stack.top is None
    assert len(stack) == 0


def test_clear_exits_top_down():
    stack, states, log = make(("a", False), ("b", True), ("c", True))
    for s in states:
        stack.push(s)
    log.clear()
    stack.clear()
    assert log == [("exit", "c"), ("exit", "b"), ("exit", "a")]
    assert len(stack) == 0


def test_empty_stack_update_draw_input_noop():
    stack = StateStack()
    stack.update(1 / 60)
    stack.handle_input(None)
    stack.draw(None, 1.0)


def test_gamestate_defaults():
    s = GameState()
    assert s.is_overlay is False
    assert s.game is None
    s.enter(a=1)
    s.exit()
    s.handle_input(None)
    s.update(0.1)
    s.draw(None, 1.0)


# ── M1-3: Game, valmyndir, RunState, pása og smoke ─────────────────

import pygame  # noqa: E402
import pytest  # noqa: E402

from solhvorf.config import (FIXED_DT, KEYS, MAX_STEPS_PER_FRAME,  # noqa: E402
                             TILE, WINDOW, WORLD)
from solhvorf.world.floor import T_WALL  # noqa: E402


def _key(name):
    return pygame.key.key_code(name)


def kdown(name):
    return pygame.event.Event(pygame.KEYDOWN, key=_key(name), mod=0, unicode="", scancode=0)


def kup(name):
    return pygame.event.Event(pygame.KEYUP, key=_key(name), mod=0, unicode="", scancode=0)


def tap(game, name):
    game.step_frame(FIXED_DT, [kdown(name)])
    game.step_frame(FIXED_DT, [kup(name)])


@pytest.fixture
def game():
    from solhvorf.game import Game
    return Game(headless=True)


@pytest.fixture
def menu_game(game):
    from solhvorf.states.main_menu import MainMenuState
    game.stack.switch(MainMenuState(game))
    return game


@pytest.fixture
def run_game(game):
    from solhvorf.states.run import RunState
    game.stack.switch(RunState(game), seed=WORLD["fallback_seed"])
    return game


def test_game_screen_is_window_size(game):
    assert game.screen.get_size() == WINDOW
    assert game.running is True
    assert game.show_fps is False


def test_main_menu_enter_frames_and_draw(menu_game):
    from solhvorf.states.main_menu import MainMenuState
    for _ in range(10):
        menu_game.step_frame(FIXED_DT, [])
    menu = menu_game.stack.top
    assert isinstance(menu, MainMenuState)
    assert menu.buttons[0].focused
    assert menu.buttons[0].label == "Byrja"
    assert sum(b.focused for b in menu.buttons) == 1


def test_main_menu_story_cycles_every_2000_ms(menu_game):
    menu = menu_game.stack.top
    assert menu.story_index == 0
    for _ in range(121):
        menu_game.step_frame(FIXED_DT, [])
    assert menu.story_index == 1


def test_main_menu_enter_switches_to_run(menu_game):
    from solhvorf.states.run import RunState
    tap(menu_game, KEYS["confirm"][0])
    assert len(menu_game.stack) == 1
    assert isinstance(menu_game.stack.top, RunState)
    assert menu_game.stack.top.seed == WORLD["fallback_seed"]


def test_main_menu_s_skips_disabled_and_enter_quits(menu_game):
    menu = menu_game.stack.top
    assert [b.enabled for b in menu.buttons] == [True, False, False, False, True]
    tap(menu_game, "s")
    assert menu.buttons[4].focused
    assert not menu.buttons[0].focused
    tap(menu_game, "w")
    assert menu.buttons[0].focused
    tap(menu_game, "s")
    tap(menu_game, "return")
    assert menu_game.running is False


def test_main_menu_mouse_click_activates_button(menu_game):
    from solhvorf.states.run import RunState
    menu = menu_game.stack.top
    pos = menu.buttons[0].rect.center
    menu_game.step_frame(FIXED_DT, [
        pygame.event.Event(pygame.MOUSEMOTION, pos=pos, rel=(0, 0), buttons=(0, 0, 0)),
        pygame.event.Event(pygame.MOUSEBUTTONDOWN, pos=pos, button=1),
    ])
    assert isinstance(menu_game.stack.top, RunState)


def test_disabled_button_never_focused_or_activated():
    from solhvorf.ui.widgets import Button, set_focus
    hits = []
    b = Button((0, 0, 10, 10), "x", lambda: hits.append(1), enabled=False)
    assert set_focus([b], 0) is False
    assert not b.focused
    b.activate()
    assert hits == []


def test_run_state_interior_is_20_by_12(run_game):
    run = run_game.stack.top
    floor = run.floor
    assert (floor.w, floor.h) == (24, 16)
    cells = [(x, y) for y in range(floor.h) for x in range(floor.w) if not floor.is_wall(x, y)]
    xs = [x for x, _ in cells]
    ys = [y for _, y in cells]
    assert (min(xs), max(xs), min(ys), max(ys)) == (2, 21, 2, 13)
    assert max(xs) - min(xs) + 1 == 20
    assert max(ys) - min(ys) + 1 == 12
    # 2 tiles af vegg allt í kring
    for y in range(floor.h):
        for x in range(floor.w):
            if x < 2 or x > 21 or y < 2 or y > 13:
                assert floor.tiles[y][x] == T_WALL
    # þrjár 2 × 2 súlur = 12 vegg-tiles inni í herberginu
    inner_walls = sum(floor.tiles[y][x] == T_WALL for y in range(2, 14) for x in range(2, 22))
    assert inner_walls == 12
    assert floor.surface is not None
    # Sunna byrjar í miðjunni og á gólfi
    p = run.player
    assert not floor.is_wall(int(p.pos.x // TILE), int(p.pos.y // TILE))
    assert p.pos.x == pytest.approx(12 * TILE)
    assert p.pos.y == pytest.approx(8 * TILE)


def test_run_state_player_moves_right_and_stays_inside(run_game):
    run = run_game.stack.top
    p = run.player
    x0 = p.pos.x
    run_game.step_frame(FIXED_DT, [kdown("d")])
    for _ in range(29):
        run_game.step_frame(FIXED_DT, [])
    assert p.pos.x > x0 + 30
    for _ in range(570):
        run_game.step_frame(FIXED_DT, [])
    assert p.pos.x <= 22 * TILE - p.radius + 1e-6
    assert p.pos.x > 21 * TILE
    assert 2 * TILE <= p.pos.y <= 14 * TILE
    assert run.time_s == pytest.approx(600 * FIXED_DT)


def test_esc_pushes_pause_overlay_and_freezes_run(run_game):
    from solhvorf.states.pause import PauseState
    run = run_game.stack.top
    run_game.step_frame(FIXED_DT, [kdown("d")])
    tap(run_game, "escape")
    assert len(run_game.stack) == 2
    assert isinstance(run_game.stack.top, PauseState)
    assert run_game.stack.top.is_overlay
    t = run.time_s
    pos = run.player.pos.copy()
    for _ in range(30):
        run_game.step_frame(FIXED_DT, [])
    assert run.time_s == t
    assert run.player.pos == pos
    tap(run_game, "escape")
    assert len(run_game.stack) == 1
    assert run_game.stack.top is run
    run_game.step_frame(FIXED_DT, [])
    assert run.time_s > t


def test_pause_main_menu_button_returns_to_menu(run_game):
    from solhvorf.states.main_menu import MainMenuState
    tap(run_game, "escape")
    pause = run_game.stack.top
    assert pause.buttons[0].focused
    assert not pause.buttons[1].enabled
    tap(run_game, "s")
    tap(run_game, "s")
    assert pause.buttons[3].focused
    tap(run_game, "return")
    assert len(run_game.stack) == 1
    assert isinstance(run_game.stack.top, MainMenuState)


def test_pause_abandon_button_returns_to_menu(run_game):
    from solhvorf.states.main_menu import MainMenuState
    tap(run_game, "escape")
    tap(run_game, "s")
    assert run_game.stack.top.buttons[2].focused
    tap(run_game, "return")
    assert len(run_game.stack) == 1
    assert isinstance(run_game.stack.top, MainMenuState)


def test_pause_resume_button_pops(run_game):
    tap(run_game, "escape")
    assert len(run_game.stack) == 2
    tap(run_game, "return")
    assert len(run_game.stack) == 1


class _Counter(GameState):
    def __init__(self):
        super().__init__(None)
        self.updates = 0

    def update(self, dt):
        assert dt == FIXED_DT
        self.updates += 1


def test_step_frame_fixed_dt_runs_one_update(game):
    c = _Counter()
    game.stack.push(c)
    game.step_frame(FIXED_DT, [])
    assert c.updates == 1
    for _ in range(10):
        game.step_frame(FIXED_DT, [])
    assert c.updates == 11


def test_step_frame_long_frame_capped_at_max_steps(game):
    c = _Counter()
    game.stack.push(c)
    game.step_frame(1.0, [])
    assert c.updates == MAX_STEPS_PER_FRAME == 5


def test_step_frame_empty_stack_stops_and_quit_event(game):
    game.step_frame(FIXED_DT, [])
    assert game.running is False
    game.running = True
    game.stack.push(_Counter())
    game.step_frame(FIXED_DT, [pygame.event.Event(pygame.QUIT)])
    assert game.running is False


def test_f3_toggles_fps_overlay(run_game):
    tap(run_game, "f3")
    assert run_game.show_fps is True
    run_game.step_frame(FIXED_DT, [])
    tap(run_game, "f3")
    assert run_game.show_fps is False


def test_space_on_start_does_not_dash(menu_game):
    from solhvorf.states.run import RunState
    menu_game.step_frame(FIXED_DT, [kdown("space")])
    run = menu_game.stack.top
    assert isinstance(run, RunState)
    assert run.player.state != "dash"
    menu_game.step_frame(FIXED_DT, [kup("space")])
    assert run.player.state != "dash"
    assert run.player.can_dash()


def test_smoke_run_returns_zero(game):
    assert game.run(smoke_steps=300) == 0


def test_smoke_screenshot_saved(game, tmp_path):
    path = tmp_path / "shots" / "s.png"
    assert game.run(smoke_steps=60, screenshot=path) == 0
    img = pygame.image.load(str(path))
    assert img.get_size() == (1280, 720)


def test_smoke_bot_is_deterministic():
    from solhvorf.smoke import SmokeBot

    def trace(seed):
        bot = SmokeBot(seed)
        return [[(e.type, dict(e.dict)) for e in bot.events(i)] for i in range(400)]

    a = trace(WORLD["fallback_seed"])
    assert a == trace(WORLD["fallback_seed"])
    assert sum(len(x) for x in a) > 0


def test_smoke_bot_never_presses_forbidden_keys():
    from solhvorf.smoke import SmokeBot
    forbidden = {_key("escape"), _key("tab")} | {_key("f%d" % i) for i in range(1, 13)}
    bot = SmokeBot(1)
    types = set()
    for i in range(3000):
        for e in bot.events(i):
            types.add(e.type)
            if e.type in (pygame.KEYDOWN, pygame.KEYUP):
                assert e.key not in forbidden
    assert {pygame.KEYDOWN, pygame.KEYUP, pygame.MOUSEMOTION,
            pygame.MOUSEBUTTONDOWN, pygame.MOUSEBUTTONUP} <= types
