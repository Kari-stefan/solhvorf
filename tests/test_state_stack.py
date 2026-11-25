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


@pytest.fixture
def test_room_game(game):
    from solhvorf.states.run import RunState
    game.stack.switch(RunState(game), seed=WORLD["fallback_seed"], test_room=True)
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


def test_run_state_interior_is_20_by_12(test_room_game):
    run = test_room_game.stack.top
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


def test_run_state_player_moves_right_and_stays_inside(test_room_game):
    run = test_room_game.stack.top
    p = run.player
    x0 = p.pos.x
    test_room_game.step_frame(FIXED_DT, [kdown("d")])
    for _ in range(29):
        test_room_game.step_frame(FIXED_DT, [])
    assert p.pos.x > x0 + 30
    for _ in range(570):
        test_room_game.step_frame(FIXED_DT, [])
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


# ── M2-2: alvöru hæð, sjónlína, Props, minimap og F6 ───────────────

from solhvorf.world.biome import Biome  # noqa: E402
from solhvorf.world.floor import T_FLOOR, T_ICE  # noqa: E402


def _stairs(run):
    from solhvorf.entities.props import Stairs
    found = [p for p in run.props if isinstance(p, Stairs)]
    assert len(found) == 1
    return found[0]


def _gates(run):
    from solhvorf.entities.props import Gate
    return [p for p in run.props if isinstance(p, Gate)]


def _rgb(hex_color):
    c = pygame.Color(hex_color)
    return (c.r, c.g, c.b)


def test_new_run_builds_80_by_48_floor_with_10_rooms(run_game):
    run = run_game.stack.top
    floor = run.floor
    assert (floor.w, floor.h) == (WORLD["floor_w"], WORLD["floor_h"]) == (80, 48)
    assert len(floor.rooms) == WORLD["rooms"] == 10
    assert floor.biome == 1
    assert run.ctx.biome_index == 1
    assert floor.surface is not None
    assert floor.surface.get_size() == (80 * TILE, 48 * TILE)
    assert floor.room_at(run.player.pos) is floor.start_room
    assert run.player.pos == pygame.math.Vector2(floor.start_room.center_px())
    assert run.player in run.entities
    assert all(p in run.entities for p in run.props)


def test_same_seed_same_floor(game):
    from solhvorf.states.run import RunState
    a = RunState(game)
    a.enter(seed=1234)
    b = RunState(game)
    b.enter(seed=1234)
    assert a.floor.tiles == b.floor.tiles
    c = RunState(game)
    c.enter(seed=1235)
    assert c.floor.tiles != a.floor.tiles


def test_sight_after_enter(run_game):
    run = run_game.stack.top
    floor = run.floor
    assert run.visible
    assert run.visible <= floor.seen
    assert floor.start_room.state == "active"
    assert floor.boss_room.state == "unseen"
    assert floor.boss_room.center_tile() not in floor.seen
    assert run.flow.value(*floor.tile_at(run.player.pos)) == 0


def test_seen_never_shrinks_while_walking(run_game):
    run = run_game.stack.top
    floor = run.floor
    prev = set(floor.seen)
    tiles = {floor.tile_at(run.player.pos)}
    run_game.step_frame(FIXED_DT, [kdown("d"), kdown("s")])
    for i in range(240):
        if i == 120:
            run_game.step_frame(FIXED_DT, [kup("d"), kdown("a")])
        else:
            run_game.step_frame(FIXED_DT, [])
        assert prev <= floor.seen
        assert run.visible <= floor.seen
        prev = set(floor.seen)
        tiles.add(floor.tile_at(run.player.pos))
    assert len(tiles) > 3          # Sunna fór á ný tile


def test_stairs_next_floor_through_biomes_then_menu(run_game):
    from solhvorf.states.main_menu import MainMenuState
    run = run_game.stack.top
    first_floor = run.floor
    run.next_floor()
    assert run.floor is first_floor       # aldrei skipt í miðri uppfærslu
    run_game.step_frame(FIXED_DT, [])
    assert run.ctx.biome_index == 2
    floor2 = run.floor
    assert floor2 is not first_floor
    assert floor2.biome == 2
    assert any(T_ICE in row for row in floor2.tiles)
    assert floor2.room_at(run.player.pos) is floor2.start_room
    assert run.visible <= floor2.seen
    assert floor2.boss_room.center_tile() not in floor2.seen
    assert floor2.boss_room.state == "unseen"
    run.next_floor()
    run_game.step_frame(FIXED_DT, [])
    assert run.ctx.biome_index == 3
    assert run.floor.biome == 3
    run.next_floor()
    run_game.step_frame(FIXED_DT, [])
    assert isinstance(run_game.stack.top, MainMenuState)


def test_new_floor_seen_is_reset(run_game):
    run = run_game.stack.top
    # Gengið um 1. hæð svo seen stækki.
    run_game.step_frame(FIXED_DT, [kdown("d")])
    for _ in range(90):
        run_game.step_frame(FIXED_DT, [])
    run_game.step_frame(FIXED_DT, [kup("d")])
    run.next_floor()
    run_game.step_frame(FIXED_DT, [])
    floor2 = run.floor
    assert floor2.seen == run.visible     # aðeins það sem sést frá byrjun


def test_e_at_stairs_goes_to_next_floor(run_game):
    from solhvorf.config import PLAYER
    run = run_game.stack.top
    stairs = _stairs(run)
    assert stairs.prompt_key == "stairs"
    # Utan 22 px: ekkert skotmark og E gerir ekkert.
    run.player.pos = stairs.pos + pygame.math.Vector2(PLAYER["interact_radius"] + 6, 0)
    run_game.step_frame(FIXED_DT, [])
    assert run.player.target_prop is None
    run_game.step_frame(FIXED_DT, [kdown("e")])
    run_game.step_frame(FIXED_DT, [kup("e")])
    assert run.ctx.biome_index == 1
    for _ in range(20):                    # input buffer rennur út
        run_game.step_frame(FIXED_DT, [])
    # Innan 22 px: stiginn er skotmark og E fer niður.
    run.player.pos = stairs.pos + pygame.math.Vector2(PLAYER["interact_radius"] - 4, 0)
    run_game.step_frame(FIXED_DT, [])
    assert run.player.target_prop is stairs
    run_game.step_frame(FIXED_DT, [kdown("e")])
    assert run.ctx.biome_index == 2
    assert run.floor.biome == 2
    assert run.player.target_prop is not stairs


def test_gates_open_after_load_and_close_blocks(run_game):
    from solhvorf.world.fov import Fov
    run = run_game.stack.top
    floor = run.floor
    gates = _gates(run)
    assert gates
    assert all(not g.closed for g in gates)
    assert not floor.blocked
    assert sum(g.kind == "gate" for g in gates) == 1
    boss_gate = next(g for g in gates if g.kind == "gate")
    assert sorted(boss_gate.tiles) == sorted(floor.boss_room.doors[0])
    expected_doors = sum(len(r.doors) for r in floor.rooms if r.type in ("combat", "elite"))
    assert sum(g.kind == "door" for g in gates) == expected_doors

    g = boss_gate
    room = floor.boss_room
    (ax, ay), (bx, by) = g.tiles
    if ay == by:     # dyr hlið við hlið: gengið lóðrétt í gegn
        d = (0, 1) if room.contains_tile(ax, ay + 1) else (0, -1)
    else:
        d = (1, 0) if room.contains_tile(ax + 1, ay) else (-1, 0)
    inside = (ax + d[0], ay + d[1])
    outside = (ax - d[0], ay - d[1])
    radius = WORLD["fov_tiles"]
    assert room.contains_tile(*inside)
    assert floor.is_floor_tile(*outside) and not floor.is_wall(*outside)
    assert outside in Fov.compute(floor, *inside, radius)

    g.close()
    assert g.closed
    for t in g.tiles:
        assert t in floor.blocked
        assert floor.is_wall(*t)
    assert outside not in Fov.compute(floor, *inside, radius)
    g.open()
    assert not g.closed
    assert not floor.blocked
    assert not any(floor.is_wall(*t) for t in g.tiles)
    assert outside in Fov.compute(floor, *inside, radius)


def test_gate_pos_is_center_and_closed_gate_draws_bars():
    from solhvorf.config import PALETTE
    from solhvorf.entities.props import Gate
    from solhvorf.world.floor import Floor, T_DOOR
    f = Floor(10, 10)
    f.fill_rect(1, 1, 8, 8, T_FLOOR)
    f.tiles[4][3] = T_DOOR
    f.tiles[4][4] = T_DOOR
    g = Gate(f, [(3, 4), (4, 4)], kind="gate", closed=True)
    assert g.pos == pygame.math.Vector2(4 * TILE, 4.5 * TILE)
    assert f.blocked == {(3, 4), (4, 4)}
    bar, beam = _rgb(PALETTE["s"]), _rgb(PALETTE["y"])
    assert bar == _rgb("#B9BED0") and beam == _rgb("#FFD166")

    def door_colors(gate):
        surf = pygame.Surface((160, 160))
        surf.fill((0, 0, 0))
        gate.draw(surf, (0, 0), 1.0)
        return {tuple(surf.get_at((x, y)))[:3]
                for y in range(4 * TILE, 5 * TILE) for x in range(3 * TILE, 5 * TILE)}

    colors = door_colors(g)
    assert bar in colors and beam in colors
    d = Gate(f, [(3, 4), (4, 4)], kind="door", closed=True)
    colors = door_colors(d)
    assert bar in colors and beam not in colors
    d.open()
    g.open()
    assert not f.blocked
    assert door_colors(g) == {(0, 0, 0)}


def test_f6_toggles_reveal_only_with_debug(run_game, monkeypatch):
    from solhvorf import config
    run = run_game.stack.top
    monkeypatch.setattr(config, "DEBUG", False)
    tap(run_game, "f6")
    assert run.reveal_all is False
    monkeypatch.setattr(config, "DEBUG", True)
    tap(run_game, "f6")
    assert run.reveal_all is True
    for _ in range(3):
        run_game.step_frame(FIXED_DT, [])
    tap(run_game, "f6")
    assert run.reveal_all is False


def test_drawing_real_floor_tab_reveal_and_pause(run_game, monkeypatch):
    from solhvorf import config
    from solhvorf.states.pause import PauseState
    from solhvorf.ui import layout
    run = run_game.stack.top
    run_game.step_frame(FIXED_DT, [kdown("d")])
    for _ in range(20):
        run_game.step_frame(FIXED_DT, [])
    # Tab haldið: dimma + stórt kort; leikurinn heldur áfram.
    t = run.time_s
    run_game.step_frame(FIXED_DT, [kdown("tab")])
    for _ in range(5):
        run_game.step_frame(FIXED_DT, [])
    assert run.time_s > t
    run_game.step_frame(FIXED_DT, [kup("tab")])
    # F6 í debug-ham
    monkeypatch.setattr(config, "DEBUG", True)
    tap(run_game, "f6")
    assert run.reveal_all
    for _ in range(5):
        run_game.step_frame(FIXED_DT, [])
    # Pása með stóra kortinu
    tap(run_game, "escape")
    assert isinstance(run_game.stack.top, PauseState)
    for _ in range(5):
        run_game.step_frame(FIXED_DT, [])
    panel = pygame.Rect(layout.PAUSE["panel_map"]["rect"])
    region = run_game.screen.subsurface(panel.inflate(-8, -8))
    colors = {tuple(region.get_at((x, y)))[:3]
              for y in range(0, region.get_height(), 2)
              for x in range(0, region.get_width(), 2)}
    assert len(colors) > 2          # meira en spjaldið eitt


def test_tab_map_draws_large_map(run_game):
    from solhvorf.config import UI
    run = run_game.stack.top
    run_game.step_frame(FIXED_DT, [])
    before = pygame.image.tobytes(run_game.screen, "RGB")
    run_game.step_frame(FIXED_DT, [kdown("tab")])
    after = pygame.image.tobytes(run_game.screen, "RGB")
    assert before != after
    # Núverandi herbergi (byrjun) fyllt í sínum lit, 8 px á tile, miðjað á skjánum.
    from solhvorf.ui.layout import ROOM_COLORS, TAB_MAP_SCALE
    floor = run.floor
    ox = (WINDOW[0] - floor.w * TAB_MAP_SCALE) // 2
    oy = (WINDOW[1] - floor.h * TAB_MAP_SCALE) // 2
    r = floor.start_room
    probe = (ox + r.x * TAB_MAP_SCALE + 2, oy + r.y * TAB_MAP_SCALE + 2)
    assert tuple(run_game.screen.get_at(probe))[:3] == tuple(pygame.Color(ROOM_COLORS["start"]).lerp(pygame.Color(UI["panel"]), 0.5))[:3]


def _minimap_room_probe(floor, mm, player_pos, room):
    """Skjápunktur á efri brún herbergis í litla kortinu (eða None)."""
    from solhvorf.ui.layout import MINIMAP_SCALE
    frame = mm.small_rect()
    inner = frame.inflate(-4, -4)
    vx, vy = mm.small_view_offset(floor, player_pos)
    base_x, base_y = frame.x - vx, frame.y - vy
    y = base_y + room.y * MINIMAP_SCALE
    for tx in range(room.w):
        x = base_x + (room.x + tx) * MINIMAP_SCALE
        if inner.collidepoint(x, y):
            return (x, y)
    return None


def test_minimap_hides_unseen_rooms_and_stays_in_frame(run_game):
    from solhvorf.config import UI
    from solhvorf.ui.layout import HUD, ROOM_COLORS
    from solhvorf.ui.minimap import Minimap
    run = run_game.stack.top
    floor = run.floor
    mm = Minimap(run_game.assets)
    ppos = run.player.pos
    room = probe = None
    for r in floor.rooms:
        if r.state == "unseen":
            probe = _minimap_room_probe(floor, mm, ppos, r)
            if probe is not None:
                room = r
                break
    assert room is not None

    sentinel = (1, 2, 3)
    frame = pygame.Rect(HUD["minimap"]["rect"])
    assert frame == pygame.Rect(1032, 32, 216, 132)
    for reveal in (False, True):
        surf = pygame.Surface(WINDOW)
        surf.fill(sentinel)
        mm.draw_small(surf, floor, ppos, reveal_all=reveal)
        got = tuple(surf.get_at(probe))[:3]
        if reveal:
            assert got == _rgb(ROOM_COLORS[room.type])
        else:
            assert got == _rgb(UI["panel"])
        # Enginn pixill utan rammans breytist.
        outside = surf.copy()
        outside.fill(sentinel, frame)
        assert pygame.transform.average_color(outside)[:3] == sentinel
        mask = pygame.mask.from_threshold(outside, sentinel, (1, 1, 1, 255))
        assert mask.count() == WINDOW[0] * WINDOW[1]
    # Byrjunarherbergið (núverandi) er fyllt í sínum lit.
    sp = _minimap_room_probe(floor, mm, ppos, floor.start_room)
    assert tuple(surf.get_at((sp[0] + 3, sp[1] + 3)))[:3] == tuple(pygame.Color(ROOM_COLORS["start"]).lerp(pygame.Color(UI["panel"]), 0.5))[:3]


def test_room_colors_never_danger():
    from solhvorf.config import ROOM_TYPES, UI
    from solhvorf.ui.layout import ROOM_COLORS
    assert set(ROOM_COLORS) == set(ROOM_TYPES)
    assert UI["danger"].upper() not in {c.upper() for c in ROOM_COLORS.values()}


def test_fog_black_unexplored_and_lit_near_player(run_game):
    run = run_game.stack.top
    floor = run.floor
    run_game.step_frame(FIXED_DT, [])
    world = run_game.renderer.world
    ox, oy = run.camera.offset(1.0)
    view_w, view_h = world.get_size()
    ptx, pty = floor.tile_at(run.player.pos)
    unseen = lit = None
    for ty in range(floor.h):
        for tx in range(floor.w):
            sx, sy = tx * TILE + TILE // 2 - ox, ty * TILE + TILE // 2 - oy
            if not (0 <= sx < view_w and 0 <= sy < view_h):
                continue
            drawn = floor.surface.get_at((tx * TILE + TILE // 2,
                                          ty * TILE + TILE // 2))[:3] != (0, 0, 0)
            if unseen is None and (tx, ty) not in floor.seen and drawn:
                unseen = (sx, sy)
            if (lit is None and (tx, ty) in run.visible and floor.is_floor_tile(tx, ty)
                    and abs(tx - ptx) + abs(ty - pty) >= 3):
                lit = (sx, sy)
    assert lit is not None and unseen is not None
    assert tuple(world.get_at(lit))[:3] != (0, 0, 0)
    assert tuple(world.get_at(unseen))[:3] == (0, 0, 0)


def test_renderer_fog_handles_offsets_outside_floor(game):
    from solhvorf.core.camera import Camera
    from solhvorf.world.floor import Floor
    f = Floor(10, 6)
    f.fill_rect(1, 1, 8, 4, T_FLOOR)
    game.assets.floor_surface(f, Biome.get(1))
    r = game.renderer
    screen = pygame.Surface(WINDOW)
    cam = Camera()
    cam.set_bounds(f.w * TILE, f.h * TILE)      # minni en sýnin: neikvæð hliðrun
    cam.follow((0, 0))
    cam.snap()
    # Engin þoka áður en set_visibility er kallað fyrir hæðina.
    r.draw_world(screen, f, [], cam, 1.0)
    ox, oy = cam.offset(1.0)
    assert ox < 0 and oy < 0
    far = (5 * TILE + 8 - ox, 2 * TILE + 8 - oy)
    assert r.world.get_at(far)[:3] != (0, 0, 0)

    r.set_visibility(f, {(2, 2)}, {(2, 2), (3, 2)})
    cam.trauma = 1.0                            # hristingur
    cam.time = 0.37
    r.draw_world(screen, f, [], cam, 1.0)
    ox, oy = cam.offset(1.0)
    vis = r.world.get_at((2 * TILE + 8 - ox, 2 * TILE + 8 - oy))[:3]
    seen = r.world.get_at((3 * TILE + 8 - ox, 2 * TILE + 8 - oy))[:3]
    dark = r.world.get_at((5 * TILE + 8 - ox, 2 * TILE + 8 - oy))[:3]
    assert vis != (0, 0, 0)
    assert seen != (0, 0, 0)
    assert sum(seen) < sum(vis)
    assert dark == (0, 0, 0)
    # Stór jákvæð hliðrun út fyrir hæðina veldur ekki villu.
    cam.trauma = 0.0
    cam.pos.update(2000, 2000)
    cam.snap()
    r.draw_world(screen, f, [], cam, 1.0)
    # fog=False: engin þoka
    cam.follow((0, 0))
    cam.snap()
    r.draw_world(screen, f, [], cam, 1.0, fog=False)
    ox, oy = cam.offset(1.0)
    assert r.world.get_at((5 * TILE + 8 - ox, 2 * TILE + 8 - oy))[:3] != (0, 0, 0)


def test_test_room_has_no_fog_minimap_or_stairs(test_room_game):
    run = test_room_game.stack.top
    assert run.props == []
    assert not test_room_game.renderer.has_fog_for(run.floor)
    for _ in range(3):
        test_room_game.step_frame(FIXED_DT, [])


def test_debug_info_has_floor_seed_and_biome(run_game):
    run = run_game.stack.top
    text = " ".join(run.debug_info())
    assert str(run.floor.seed) in text
    assert str(run.floor.attempts) in text
    assert "Hraunhellar" in text
    tap(run_game, "f3")
    run_game.step_frame(FIXED_DT, [])


def test_strings_for_m2():
    from solhvorf import strings
    assert strings.PROMPTS["stairs"] == "[E] Niður á næstu hæð"
    assert strings.HUD["floor_label"].format(n=1, biome="Hraunhellar") == "1. hæð · Hraunhellar"
    assert set(strings.ROOM_TYPES) == {"start", "combat", "elite", "chest", "rune",
                                       "merchant", "boss"}
    assert strings.ROOM_TYPES["boss"] == "Boss-salur"
