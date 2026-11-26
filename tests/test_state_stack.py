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
    from solhvorf.states.hub import HubState
    from solhvorf.states.run import RunState
    tap(menu_game, KEYS["confirm"][0])
    assert len(menu_game.stack) == 1
    assert isinstance(menu_game.stack.top, HubState)          # M8-3: „Byrja“ → baðstofan
    _hub_out(menu_game)
    assert len(menu_game.stack) == 1
    assert isinstance(menu_game.stack.top, RunState)
    # M4-4: nýtt run fær nýtt seed úr game.new_seed() (ákvörðun #39).
    assert 1 <= menu_game.stack.top.seed <= 2 ** 31 - 1


def test_main_menu_s_skips_disabled_and_enter_quits(menu_game):
    menu = menu_game.stack.top
    # M9-2: allir hnappar virkir. Yfirhlaupið er prófað á sama hnappalista þar sem
    # Achievements og Tölfræði eru gerðir óvirkir í prófinu.
    assert [b.enabled for b in menu.buttons] == [True, True, True, True, True]
    menu.buttons[1].enabled = False
    menu.buttons[2].enabled = False
    tap(menu_game, "s")
    assert menu.buttons[3].focused
    assert not menu.buttons[0].focused
    tap(menu_game, "s")
    assert menu.buttons[4].focused
    tap(menu_game, "w")
    tap(menu_game, "w")
    assert menu.buttons[0].focused
    tap(menu_game, "s")
    tap(menu_game, "s")
    tap(menu_game, "return")
    assert menu_game.running is False


def test_main_menu_mouse_click_activates_button(menu_game):
    from solhvorf.states.hub import HubState
    menu = menu_game.stack.top
    pos = menu.buttons[0].rect.center
    menu_game.step_frame(FIXED_DT, [
        pygame.event.Event(pygame.MOUSEMOTION, pos=pos, rel=(0, 0), buttons=(0, 0, 0)),
        pygame.event.Event(pygame.MOUSEBUTTONDOWN, pos=pos, button=1),
    ])
    assert isinstance(menu_game.stack.top, HubState)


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
    assert pause.buttons[1].enabled             # M8-4: Stillingar virkur
    tap(run_game, "s")
    tap(run_game, "s")
    tap(run_game, "s")
    assert pause.buttons[3].focused
    tap(run_game, "return")
    assert len(run_game.stack) == 1
    assert isinstance(run_game.stack.top, MainMenuState)


def test_pause_abandon_button_returns_to_hub(run_game):
    from solhvorf.states.hub import HubState
    tap(run_game, "escape")
    tap(run_game, "s")
    tap(run_game, "s")                          # M8-4: Stillingar er nú á milli
    assert run_game.stack.top.buttons[2].focused
    tap(run_game, "return")
    assert len(run_game.stack) == 1
    assert isinstance(run_game.stack.top, HubState)            # M8-3: „Hætta í runi“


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
    from solhvorf.states.hub import HubState
    from solhvorf.states.run import RunState
    menu_game.step_frame(FIXED_DT, [kdown("space")])
    hub = menu_game.stack.top
    assert isinstance(hub, HubState)                           # M8-3: „Byrja“ → baðstofan
    assert hub.player.state != "dash"
    menu_game.step_frame(FIXED_DT, [kup("space")])
    assert hub.player.state != "dash"
    assert hub.player.can_dash()
    run = _hub_out(menu_game)
    assert isinstance(run, RunState)
    assert run.player.state != "dash" and run.player.can_dash()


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


def test_stairs_next_floor_through_biomes_then_victory(run_game):
    from solhvorf.states.victory import VictoryState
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
    assert isinstance(run_game.stack.top, VictoryState)


def test_stairs_keeps_same_sunna_hp_oil_runes_weapon(run_game):
    run = run_game.stack.top
    run.take_rune("thurs")
    run.take_rune("sol")
    player = run.player
    weapon = player.weapon
    lantern = player.lantern
    player.hp = 3
    lantern.oil = 40.0
    run.next_floor()
    run_game.step_frame(FIXED_DT, [])
    assert run.ctx.biome_index == 2
    assert run.player is player and player.weapon is weapon and player.lantern is lantern
    assert weapon.world is run and player.floor is run.floor
    assert player.hp == 3 and player.max_hp == 8
    assert lantern.oil == pytest.approx(40.0, abs=0.05)
    assert lantern.light_mult == pytest.approx(1.2)
    assert run.floor.room_at(player.pos) is run.floor.start_room
    assert run.floor.tile_at(player.pos) == run.floor.start_room.center_tile()
    assert run.hud.hp == 3 and run.hud.max_hp == 8
    assert run.hud.oil == pytest.approx(40.0, abs=0.05)


def test_empty_lamp_restarts_shadow_countdown_on_new_floor(run_game):
    run = run_game.stack.top
    run.player.lantern.spend(run.player.lantern.oil, "debug")
    run.next_floor()
    run_game.step_frame(FIXED_DT, [])
    assert run.ctx.biome_index == 2
    assert run.shadow is None and run._shadow_ms is not None
    assert run._shadow_ms < 100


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


def _victory_stairs(run):
    """M6: stiginn birtist þegar Boss deyr; hér búinn til eins og leikurinn gerir."""
    from solhvorf.entities.props import Stairs
    run.ctx.bosses_defeated.append(run.ctx.biome.boss)
    stairs = Stairs(run.floor.boss_room.center_px(), on_use=run.next_floor)
    run.props.append(stairs)
    run.entities.append(stairs)
    return stairs


def test_e_at_stairs_goes_to_next_floor(run_game):
    from solhvorf.config import PLAYER
    run = run_game.stack.top
    _victory_stairs(run)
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
    # M4-4: hliðið að Boss-sal er lokað í byrjun; hurðir bardagaherbergja opnar.
    assert all(not g.closed for g in gates if g.kind == "door")
    boss_gate = next(g for g in gates if g.kind == "gate")
    assert boss_gate.closed
    assert floor.blocked == set(boss_gate.tiles)
    boss_gate.open()
    assert not floor.blocked
    assert sum(g.kind == "gate" for g in gates) == 1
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
    from solhvorf.render.lighting import LightMap
    r = game.renderer
    lm = LightMap()
    lm.begin((255, 255, 255))                   # hvítt ambient: aðeins maskinn dekkir
    screen = pygame.Surface(WINDOW)
    cam = Camera()
    cam.set_bounds(f.w * TILE, f.h * TILE)      # minni en sýnin: neikvæð hliðrun
    cam.follow((0, 0))
    cam.snap()
    # Engin þoka áður en set_visibility er kallað fyrir hæðina.
    r.draw_world(screen, f, [], cam, 1.0, lightmap=lm)
    ox, oy = cam.offset(1.0)
    assert ox < 0 and oy < 0
    far = (5 * TILE + 8 - ox, 2 * TILE + 8 - oy)
    assert r.world.get_at(far)[:3] != (0, 0, 0)

    lm.set_visibility(f, {(2, 2)}, {(2, 2), (3, 2)})
    cam.trauma = 1.0                            # hristingur
    cam.time = 0.37
    r.draw_world(screen, f, [], cam, 1.0, lightmap=lm)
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
    r.draw_world(screen, f, [], cam, 1.0, lightmap=lm)
    # lightmap=None: full birta, engin þoka
    cam.follow((0, 0))
    cam.snap()
    r.draw_world(screen, f, [], cam, 1.0, lightmap=None)
    ox, oy = cam.offset(1.0)
    assert r.world.get_at((5 * TILE + 8 - ox, 2 * TILE + 8 - oy))[:3] != (0, 0, 0)


def test_test_room_has_no_fog_minimap_or_stairs(test_room_game):
    run = test_room_game.stack.top
    assert run.props == []
    assert not run.lightmap.has_visibility
    for _ in range(3):
        test_room_game.step_frame(FIXED_DT, [])
    # Prufuherbergið er teiknað í fullri birtu (lightmap=None).
    world = test_room_game.renderer.world
    ox, oy = run.camera.offset(1.0)
    tx, ty = 3, 3
    assert (world.get_at((tx * TILE + 8 - ox, ty * TILE + 8 - oy))[:3]
            == run.floor.surface.get_at((tx * TILE + 8, ty * TILE + 8))[:3])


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


# ── M3: lampi og lightmap ───────────────────────────────────────────────
def test_run_light_bright_near_player_dark_far_in_same_room(run_game):
    run = run_game.stack.top
    floor = run.floor
    run.player.lantern.oil = 0.0                # radíus 40 px
    run.player.lantern.drain_mult = 0.0
    run_game.step_frame(FIXED_DT, [])
    world = run_game.renderer.world
    ox, oy = run.camera.offset(1.0)
    p = run.player.pos
    room = floor.start_room
    near = (int(p.x) - ox, int(p.y) - oy - 12)   # rétt ofan við Sunnu (ekki sprite-ið)
    far = None
    best = 0
    for tx, ty in run.visible:
        if not (room.contains_tile(tx, ty) and floor.is_floor_tile(tx, ty)):
            continue
        cx, cy = (tx + 0.5) * TILE, (ty + 0.5) * TILE
        d = (cx - p.x) ** 2 + (cy - p.y) ** 2
        sx, sy = int(cx) - ox, int(cy) - oy
        if d > best and 0 <= sx < 640 and 0 <= sy < 360:
            best, far = d, (sx, sy)
    assert far is not None and best ** 0.5 > 60
    assert sum(world.get_at(near)[:3]) > sum(world.get_at(far)[:3])
    assert world.get_at(far)[:3] != (0, 0, 0)    # dimmt en ekki svart


def test_run_player_is_lit(run_game):
    run = run_game.stack.top
    assert run.lightmap.is_lit(run.player.pos)
    run_game.step_frame(FIXED_DT, [])
    assert run.lightmap.is_lit(run.player.pos)


def test_f7_debug_oil(run_game, monkeypatch):
    from solhvorf import config
    run = run_game.stack.top
    lamp = run.player.lantern
    lamp.drain_mult = 0.0
    lamp.oil = 50.0
    monkeypatch.setattr(config, "DEBUG", False)
    tap(run_game, "f7")
    assert lamp.oil == 50.0
    monkeypatch.setattr(config, "DEBUG", True)
    tap(run_game, "f7")
    assert lamp.oil == 60.0
    run_game.step_frame(FIXED_DT, [kdown("left shift")])
    tap(run_game, "f7")
    assert lamp.oil == 50.0
    lamp.oil = 4.0
    tap(run_game, "f7")                         # Shift enn haldið: 0, ekki undir
    assert lamp.oil == 0.0
    run_game.step_frame(FIXED_DT, [kup("left shift")])
    lamp.oil = 95.0
    tap(run_game, "f7")
    assert lamp.oil == 100.0


def test_run_flushes_events_and_exit_unsubscribes(run_game):
    from solhvorf.states.main_menu import MainMenuState
    run = run_game.stack.top
    log = []
    run_game.events.subscribe("oil_changed", lambda **d: log.append(d), owner=run)
    run.player.lantern.gain(0)                  # engin breyting
    run.player.lantern.spend(5, "special")
    assert log == []
    run_game.step_frame(FIXED_DT, [])
    assert log and log[0]["reason"] == "special"
    run_game.stack.switch(MainMenuState(run_game))
    assert run_game.events.listeners("oil_changed") == []
    assert run_game.events.pending == 0


# ── ParticleSystem (M3-2) ────────────────────────
from solhvorf.config import PARTICLES, POOLS  # noqa: E402
from solhvorf.render.particles import PRESETS, ParticleSystem  # noqa: E402


def test_particle_presets_cover_all_14():
    assert set(PRESETS) == set(PARTICLES)
    assert len(PRESETS) == 14


def test_particles_emit_count_and_capacity():
    ps = ParticleSystem()
    assert ps.capacity == POOLS["particles"] == 2000
    ps.emit("flare", (100, 100))
    assert ps.count == PARTICLES["flare"]["count"] == 40
    ps.emit("flare", (100, 100), count=5000)
    assert ps.count == 2000
    assert len(ps.x) == len(ps.life) == len(ps.color) == 2000


def test_particles_die_after_life():
    ps = ParticleSystem()
    for preset in ("hit", "crit", "dash", "flare", "ignite", "hurt", "pickup"):
        ps.emit(preset, (50, 50), direction=pygame.math.Vector2(1, 0), target=(80, 50))
    assert ps.count > 0
    for _ in range(int(round(2.0 / FIXED_DT))):
        ps.update(FIXED_DT)
    assert ps.count == 0


def test_particles_emit_rate_ember_10_per_s():
    ps = ParticleSystem()
    for _ in range(int(round(1.0 / FIXED_DT))):
        ps.emit_rate("ember", (0, 0), FIXED_DT)
    assert abs(ps.count - 10) <= 1


def test_particles_emit_rate_area_and_keys():
    ps = ParticleSystem()
    for _ in range(int(round(1.0 / FIXED_DT))):
        ps.emit_rate("ambient", (0, 0), FIXED_DT, color="#E6F5FF", area=(100, 200, 50, 40))
        ps.emit_rate("brazier", (0, 0), FIXED_DT, key="a")
        ps.emit_rate("brazier", (0, 0), FIXED_DT, key="b")
    assert ps.count == 12 + 8 + 8
    amb = [i for i, c in enumerate(ps.color) if c == (0xE6, 0xF5, 0xFF)]
    assert len(amb) == 12
    assert all(100 <= ps.x[i] <= 150 and 200 <= ps.y[i] <= 240 for i in amb)


def test_particles_same_seed_same_particles():
    def trace(seed):
        ps = ParticleSystem(seed=seed)
        ps.emit("death_big", (10, 20), color=["#FFFFFF", "#FFD166"])
        for _ in range(10):
            ps.update(FIXED_DT)
        return list(zip(ps.x, ps.y, ps.color))
    assert trace(7) == trace(7)
    assert trace(7) != trace(8)


def test_particles_cone_direction_and_rise():
    ps = ParticleSystem(seed=3)
    ps.emit("hit", (0, 0), direction=pygame.math.Vector2(1, 0))
    assert all(vx > 0 for vx in ps.vx)                  # 60° keila til hægri
    ps.clear()
    ps.emit("ignite", (0, 0))
    assert all(vy < 0 for vy in ps.vy)                  # upp á við
    ps.clear()
    ps.emit_rate("ember", (0, 0), 1.0)
    y0 = list(ps.y)
    for _ in range(20):
        ps.update(FIXED_DT)
    assert sum(ps.y) / ps.count < sum(y0) / len(y0)     # stíga upp


def test_particles_boss_death_three_waves():
    ps = ParticleSystem()
    ps.emit("boss_death", (0, 0))
    assert ps.count == 50
    ps.update(0.41)
    assert ps.emitted == 100
    ps.update(0.41)
    assert ps.emitted == 150


def test_particles_draw_changes_pixels():
    ps = ParticleSystem()
    surf = pygame.Surface((64, 64))
    surf.fill((0, 0, 0))
    ps.draw(surf, (0, 0))
    ps.emit("flare", (32, 32), count=1)
    ps.draw(surf, (0, 0))
    assert surf.get_at((32, 32))[:3] != (0, 0, 0)
    ps.emit("flare", (5000, 5000), count=10)            # utan skjás: engin villa
    ps.draw(surf, (0, 0))


# ── RunState með eldstæðum, Blossa, pickups og ögnum ──
def test_run_draws_with_braziers_flare_pickups_particles(run_game):
    from solhvorf.states.run import ActiveFlare
    run = run_game.stack.top
    for b in run.braziers[:4]:
        b.ignite()
    run.player.lantern.oil = 60.0
    assert run.player.flare()
    run.spawn_pickup("oil", run.player.pos + pygame.math.Vector2(30, 0), 6)
    run.spawn_pickup("silver", run.player.pos + pygame.math.Vector2(-60, 0), 2)
    run_game.step_frame(FIXED_DT, [])
    assert run.flares and isinstance(run.flares[0], ActiveFlare)
    for _ in range(10):
        run_game.step_frame(FIXED_DT, [])
    assert run.particles.count > 0
    run.draw(run_game.screen, 0.5)
    info = run.debug_info()
    assert any(str(run.particles.count) in line and "Agnir" in line for line in info)


def test_run_flare_feel_and_dash_particles(run_game):
    from solhvorf import strings
    from solhvorf.config import FEEL
    run = run_game.stack.top
    run.particles.clear()
    run.camera.trauma = 0.0
    assert run.player.flare()
    run_game.events.flush()
    assert run.camera.trauma == pytest.approx(FEEL[strings.FEEL_KEYS["flare"]]["trauma"])
    assert run.particles.count >= PARTICLES["flare"]["count"]
    before = run.particles.count
    run.player.move_input = pygame.math.Vector2(1, 0)
    assert run.player.dash()
    run_game.events.flush()
    assert run.particles.count == before + PARTICLES["dash"]["count"]


def test_brazier_prompt_text(run_game):
    from solhvorf import strings
    from solhvorf.config import LAMP
    assert strings.PROMPTS["brazier"].format(cost=LAMP["brazier_cost"]) == "[E] Kveikja (10 lýsi)"
    assert strings.PROMPTS["barrel"] == "[E] Taka lýsi"
    run = run_game.stack.top
    b = [b for b in run.braziers if not b.lit][0]
    run.player.pos = pygame.math.Vector2(b.pos) + pygame.math.Vector2(0, 12)
    run.player.prev_pos = pygame.math.Vector2(run.player.pos)
    run_game.step_frame(FIXED_DT, [])
    assert run.player.target_prop is b
    oil = run.player.lantern.oil
    tap(run_game, "e")
    assert b.lit
    assert run.player.lantern.oil < oil - 9.9


# ── HUD og PostFX (M3-3) ─────────────────────────
from solhvorf.core.events import EventBus  # noqa: E402


def _hud(game, bus=None):
    from solhvorf.ui.hud import HUD
    from solhvorf.ui.minimap import Minimap
    bus = bus if bus is not None else EventBus()
    hud = HUD(game.assets, bus, Minimap(game.assets))
    hud.reset(6, 6, 100.0, 0, 1, "Hraunhellar")
    return hud, bus


def _hud_surface(hud, prompt=None):
    surf = pygame.Surface(WINDOW)
    surf.fill((0, 0, 0))
    hud.draw(surf, None, (0, 0), 0.0, prompt=prompt)
    return surf


def _heart_px(i, gx, gy=8):
    """Skjápunktur í miðju grid-pixils (gx, gy) í hjarta i (sprite ×3)."""
    from solhvorf.ui.hud import heart_rect
    r = heart_rect(i)
    return (r.x + gx * 3 + 1, r.y + gy * 3 + 1)


def test_hud_layout_has_all_units():
    from solhvorf.ui.layout import HUD
    for key in ("hearts", "oil_bar", "silver", "minimap", "floor_label", "slot_lmb",
                "slot_rmb", "slot_flare", "slot_dash", "runes", "seals", "boss_bar",
                "banner", "prompt"):
        assert key in HUD
    assert HUD["hearts"]["pos"] == (24, 14) and HUD["hearts"]["size"] == (42, 48)
    assert HUD["oil_bar"]["rect"] == (32, 66, 244, 22)
    assert HUD["silver"]["rect"][:2] == (20, 84)
    assert [HUD[k]["rect"][:2] for k in ("slot_lmb", "slot_rmb", "slot_flare", "slot_dash")] \
        == [(32, 628), (100, 628), (168, 628), (236, 628)]
    assert HUD["banner"]["pos"] == (640, 96) and HUD["banner"]["size"] == 44
    assert HUD["runes"]["pos"] == (1248, 648) and HUD["seals"]["pos"] == (1248, 620)
    assert HUD["boss_bar"]["rect"] == (400, 664, 480, 18)


def test_hud_is_event_driven(game):
    from solhvorf.entities.lantern import Lantern
    from solhvorf.entities.player import Player
    from solhvorf.world.floor import Floor
    hud, bus = _hud(game)
    lantern = Lantern(bus)
    lantern.spend(30, "test")
    assert hud.oil == 100.0
    bus.flush()
    assert hud.oil == 70.0
    player = Player(pygame.math.Vector2(0, 0), Floor(4, 4), bus=bus)
    bus.flush()
    player.hp = 2
    player.heal(1)
    assert hud.hp == 6
    bus.flush()
    assert hud.hp == 3 and hud.max_hp == 6
    player.heal(0)                                  # engin breyting: enginn atburður
    assert bus.pending == 0
    bus.emit("silver_changed", silver=12)
    assert hud.silver == 0
    bus.flush()
    assert hud.silver == 12


def test_hud_hearts(game):
    from solhvorf.config import COLORS, UI
    heart = _rgb(COLORS["heart"])
    hud, _ = _hud(game)
    surf = _hud_surface(hud)
    for i in range(3):
        assert tuple(surf.get_at(_heart_px(i, 7)))[:3] == heart
    assert tuple(surf.get_at(_heart_px(3, 7)))[:3] != heart   # aðeins 3 hjörtu
    hud.hp = 5
    surf = _hud_surface(hud)
    assert tuple(surf.get_at(_heart_px(2, 5)))[:3] == heart    # vinstri helmingur
    assert tuple(surf.get_at(_heart_px(2, 10)))[:3] != heart   # hægri helmingur
    assert tuple(surf.get_at(_heart_px(1, 10)))[:3] == heart
    hud.hp = 2
    surf = _hud_surface(hud)
    assert tuple(surf.get_at(_heart_px(0, 7)))[:3] == heart
    for i in (1, 2):
        assert tuple(surf.get_at(_heart_px(i, 7)))[:3] == _rgb(UI["line"])
    hud.max_hp, hud.hp = 8, 8
    surf = _hud_surface(hud)
    assert all(tuple(surf.get_at(_heart_px(i, 7)))[:3] == heart for i in range(4))
    assert tuple(surf.get_at(_heart_px(4, 7)))[:3] != heart
    hud.max_hp, hud.hp = 20, 20
    surf = _hud_surface(hud)
    assert tuple(surf.get_at(_heart_px(4, 7)))[:3] == heart
    assert tuple(surf.get_at(_heart_px(5, 7)))[:3] != heart    # aldrei fleiri en 5


def test_hud_oil_bar(game):
    from solhvorf.config import COLORS
    from solhvorf.ui.layout import HUD
    x, y, w, h = HUD["oil_bar"]["rect"]
    cy = y + h // 2
    hud, _ = _hud(game)
    hud.oil = 50.0
    surf = _hud_surface(hud)
    assert tuple(surf.get_at((x + 10, cy)))[:3] == _rgb(COLORS["focus"])
    assert tuple(surf.get_at((x + w * 3 // 4, cy)))[:3] != _rgb(COLORS["focus"])
    num = pygame.Rect(x + w, y - 6, 60, h + 12)
    text50 = pygame.image.tobytes(surf.subsurface(num), "RGB")

    hud.oil = 10.0
    hud.time = 0.05                       # fyrri helmingur 1/3 s lotunnar: sýnilegt
    surf = _hud_surface(hud)
    assert tuple(surf.get_at((x + 6, cy)))[:3] == _rgb(COLORS["danger"])
    assert pygame.image.tobytes(surf.subsurface(num), "RGB") != text50
    hud.time = 0.05 + 1 / 6               # seinni helmingur: ósýnilegt
    surf = _hud_surface(hud)
    assert tuple(surf.get_at((x + 6, cy)))[:3] != _rgb(COLORS["danger"])
    hud.time = 0.05 + 1 / 3               # næsta lota: sýnilegt aftur
    surf = _hud_surface(hud)
    assert tuple(surf.get_at((x + 6, cy)))[:3] == _rgb(COLORS["danger"])


def test_hud_banner_low_and_empty(game):
    from solhvorf import strings
    from solhvorf.config import TIMING
    hud, bus = _hud(game)
    blank = _hud_surface(hud)
    box = pygame.Rect(440, 76, 400, 40)
    bus.emit("oil_low")
    bus.flush()
    assert hud.banner_text == strings.BANNERS["low_oil"]
    shown = _hud_surface(hud)
    assert (pygame.image.tobytes(shown.subsurface(box), "RGB")
            != pygame.image.tobytes(blank.subsurface(box), "RGB"))
    hud.update(TIMING["room_banner_ms"] / 1000.0 - 0.1)
    assert hud.banner_text is not None and 0 < hud.banner_alpha() < 255
    hud.update(0.11)
    assert hud.banner_text is None
    assert (pygame.image.tobytes(_hud_surface(hud).subsurface(box), "RGB")
            == pygame.image.tobytes(blank.subsurface(box), "RGB"))
    bus.emit("oil_empty")
    bus.flush()
    assert hud.banner_text == strings.BANNERS["no_oil"]


def test_hud_slot_cooldowns_and_rmb_cost(game):
    from solhvorf.config import COLORS
    from solhvorf.ui.layout import HUD
    hud, bus = _hud(game)
    bus.emit("flare_used", pos=(0, 0), cooldown_ms=3000)
    bus.emit("dash_used", cooldown_ms=900)
    bus.flush()
    assert hud.cooldown_fraction("flare") == pytest.approx(1.0)
    assert hud.cooldown_fraction("dash") == pytest.approx(1.0)
    hud.update(0.45)
    assert hud.cooldown_fraction("dash") == pytest.approx(0.5)
    hud.update(1.05)
    assert hud.cooldown_fraction("flare") == pytest.approx(0.5)
    assert hud.cooldown_fraction("dash") == 0.0
    flare = pygame.Rect(HUD["slot_flare"]["rect"])
    cooling = _hud_surface(hud)
    hud.update(1.5)
    assert hud.cooldown_fraction("flare") == 0.0
    ready = _hud_surface(hud)
    # Hulan þekur vinstri helminginn (síðasta hálfhring réttsælis frá toppi).
    left = (flare.x + 8, flare.centery + 8)
    right = (flare.right - 8, flare.centery + 8)
    assert sum(cooling.get_at(left)[:3]) <= sum(ready.get_at(left)[:3])
    assert cooling.get_at(right) == ready.get_at(right)
    assert (pygame.image.tobytes(cooling.subsurface(flare), "RGB")
            != pygame.image.tobytes(ready.subsurface(flare), "RGB"))

    rmb = pygame.Rect(HUD["slot_rmb"]["rect"])
    corner = pygame.Rect(rmb.centerx, rmb.y, rmb.w // 2, 20)

    def has(surf, color):
        c = _rgb(color)
        sub = surf.subsurface(corner)
        return any(tuple(sub.get_at((x, y)))[:3] == c
                   for y in range(sub.get_height()) for x in range(sub.get_width()))

    hud.oil = 7.9
    assert hud.rmb_cost_color() == COLORS["danger"]
    s = _hud_surface(hud)
    assert has(s, COLORS["danger"]) and not has(s, COLORS["focus"])
    hud.oil = 8.0
    assert hud.rmb_cost_color() == COLORS["focus"]
    s = _hud_surface(hud)
    assert has(s, COLORS["focus"]) and not has(s, COLORS["danger"])


def test_hud_prompt_and_close(game):
    hud, bus = _hud(game)
    box = pygame.Rect(440, 556, 400, 28)
    empty = pygame.image.tobytes(_hud_surface(hud).subsurface(box), "RGB")
    shown = pygame.image.tobytes(_hud_surface(hud, "[E] Taka lýsi").subsurface(box), "RGB")
    assert shown != empty
    assert set(empty) == {0}
    events = ("oil_changed", "oil_low", "oil_empty", "hp_changed", "silver_changed",
              "dash_used", "flare_used")
    assert all(bus.listeners(e) for e in events)
    hud.close()
    assert not any(bus.listeners(e) for e in events)


def test_run_hud_values_and_silver_pickup(run_game):
    run = run_game.stack.top
    hud = run.hud
    assert hud.hp == 6 and hud.max_hp == 6
    assert hud.oil == 100.0 and hud.silver == 0
    run.player.lantern.drain_mult = 0.0
    run.spawn_pickup("silver", run.player.pos, 3)
    for _ in range(5):
        run_game.step_frame(FIXED_DT, [])
    assert run.ctx.silver == 3
    assert hud.silver == 3


def test_run_tab_map_through_hud_and_exit_closes(run_game):
    from solhvorf.states.main_menu import MainMenuState
    run = run_game.stack.top
    calls = []
    orig = run.minimap.draw_large
    run.minimap.draw_large = lambda *a, **k: (calls.append(a), orig(*a, **k))
    run_game.step_frame(FIXED_DT, [])
    assert calls == []
    run_game.step_frame(FIXED_DT, [kdown("tab")])
    assert len(calls) == 1
    hud = run.hud
    run_game.stack.switch(MainMenuState(run_game))
    assert not any(owner is hud for lst in run_game.events._listeners.values()
                   for _, owner in lst)


def test_run_vignette_and_flare_flash(run_game):
    run = run_game.stack.top
    lamp = run.player.lantern
    assert run.fx.vignette_strength == 0.0
    lamp.spend(90, "test")
    run_game.events.flush()
    assert run.fx.vignette_strength == pytest.approx(0.5, abs=0.01)
    lamp.gain(40, "test")
    run_game.events.flush()
    assert run.fx.vignette_strength == 0.0
    assert run.fx.flash_alpha() == 0.0
    assert run.player.flare()
    run_game.events.flush()
    assert run.fx.flash_alpha() > 0
    assert run.fx._flash_color == (255, 255, 255)


# PostFX
def _gray():
    s = pygame.Surface(WINDOW)
    s.fill((100, 100, 100))
    return s


def test_postfx_flash_fades_linearly():
    from solhvorf.render.fx import PostFX
    fx = PostFX()
    fx.flash((255, 255, 255), 200, 100)
    s = _gray()
    fx.draw(s)
    start = s.get_at((640, 360))[0]
    assert start > 100
    fx.update(0.05)
    s = _gray()
    fx.draw(s)
    mid = s.get_at((640, 360))[0]
    assert abs(mid - (100 + (start - 100) / 2)) <= 2
    fx.update(0.05)
    s = _gray()
    fx.draw(s)
    assert s.get_at((640, 360))[:3] == (100, 100, 100)


def test_postfx_start_fade():
    from solhvorf.render.fx import PostFX
    fx = PostFX()
    snap = pygame.Surface(WINDOW)
    snap.fill((200, 50, 50))
    fx.start_fade(snap, 250)
    assert fx.fading
    s = _gray()
    fx.draw(s)
    assert s.get_at((10, 10))[:3] == (200, 50, 50)        # gamla myndin í byrjun
    fx.update(0.25)
    s = _gray()
    fx.draw(s)
    mask = pygame.mask.from_threshold(s, (0, 0, 0), (1, 1, 1, 255))
    assert mask.count() == WINDOW[0] * WINDOW[1]          # alsvart í miðju
    assert fx.fading
    fx.update(0.25)
    assert not fx.fading
    s = _gray()
    fx.draw(s)
    assert pygame.transform.average_color(s)[:3] == (100, 100, 100)


def test_postfx_vignette():
    from solhvorf.render.fx import PostFX
    fx = PostFX()
    fx.set_vignette(0.0)
    s = _gray()
    fx.draw(s)
    assert pygame.transform.average_color(s)[:3] == (100, 100, 100)
    fx.set_vignette(1.0)
    s = _gray()
    fx.draw(s)
    assert s.get_at((0, 0))[:3] != (100, 100, 100)
    assert s.get_at((WINDOW[0] - 1, WINDOW[1] - 1))[:3] != (100, 100, 100)
    assert s.get_at((640, 360))[:3] == (100, 100, 100)


def test_game_fade_does_not_block_menu_start(menu_game):
    from solhvorf.states.hub import HubState
    from solhvorf.states.run import RunState
    assert not menu_game.fx.fading
    tap(menu_game, KEYS["confirm"][0])
    assert isinstance(menu_game.stack.top, HubState)
    assert menu_game.fx.fading
    menu_game.fx.clear()
    _hub_out(menu_game)
    assert isinstance(menu_game.stack.top, RunState)
    assert menu_game.fx.fading


def test_pause_to_menu_and_stairs_start_fade(run_game):
    from solhvorf.config import TIMING
    from solhvorf.states.main_menu import MainMenuState
    run = run_game.stack.top
    run._do_next_floor()
    assert run.ctx.biome_index == 2
    assert run_game.fx.fading and run_game.fx._fade_ms == TIMING["stair_fade_ms"]
    run_game.fx.clear()
    tap(run_game, "escape")
    tap(run_game, "s")
    tap(run_game, "s")
    tap(run_game, "s")                          # M8-4: Stillingar er virkur
    tap(run_game, "return")
    assert isinstance(run_game.stack.top, MainMenuState)
    assert run_game.fx.fading


# ── M4-2: óvinir í RunState ───────────────────────
from pygame.math import Vector2  # noqa: E402


def _free_spots(run, n, min_d=24, max_d=70):
    """Gólf-px nálægt Sunnu (í byrjunarherberginu), án veggja."""
    floor = run.floor
    out = []
    p = run.player.pos
    for dy in range(-max_d, max_d + 1, 12):
        for dx in range(-max_d, max_d + 1, 12):
            pos = p + Vector2(dx, dy)
            d = (pos - p).length()
            if min_d <= d <= max_d and not floor.is_wall(*floor.tile_at(pos)):
                out.append(pos)
    assert len(out) >= n
    return out[:n]


def test_run_spawn_enemy_added_at_end_of_step(run_game):
    run = run_game.stack.top
    e = run.spawn_enemy("draugur", run.player.pos + Vector2(40, 0))
    assert e.world is run and e.max_hp == 24
    assert e in run.spawn_queue and e not in run.enemies
    run_game.step_frame(FIXED_DT, [])
    assert e in run.enemies and e in run.entities
    assert run.spawn_queue == []
    assert any("1" in line for line in run.debug_info() if "Óvinir" in line)


def test_run_many_enemies_update_and_draw_300_frames(run_game):
    run = run_game.stack.top
    ids = ["draugur", "tilberi", "utilegumadur", "skuggabaldur"]
    spots = _free_spots(run, 12)
    for i, pos in enumerate(spots):
        run.spawn_enemy(ids[i % len(ids)], pos, elite=(i == 0))
    for i in range(300):
        run_game.step_frame(FIXED_DT, [])
    assert any(e.enemy_id == "skuggabaldur" for e in run.enemies)
    run.draw(run_game.screen, 0.5)


def test_run_flare_stuns_draugur_within_80_only(run_game):
    run = run_game.stack.top
    p = Vector2(run.player.pos)
    near = run.spawn_enemy("draugur", p + Vector2(60, 0))
    far = run.spawn_enemy("draugur", p + Vector2(0, 100))
    run_game.step_frame(FIXED_DT, [])
    near.pos, far.pos = p + Vector2(60, 0), p + Vector2(0, 100)
    assert run.player.flare()
    run_game.step_frame(FIXED_DT, [])
    assert near.stunned and near.hp == 24 - 10
    assert not far.stunned and far.hp == 24


def test_run_dead_enemy_removed_and_kills_counted(run_game):
    run = run_game.stack.top
    e = run.spawn_enemy("draugur", run.player.pos + Vector2(40, 0))
    run_game.step_frame(FIXED_DT, [])
    n0 = run.particles.count
    e.take_damage(1000)
    run_game.step_frame(FIXED_DT, [])
    assert run.ctx.kills == 1
    assert run.particles.count > n0
    assert any(p.kind == "silver" for p in run.pickups)
    for _ in range(13):
        run_game.step_frame(FIXED_DT, [])
    assert e not in run.enemies and e not in run.entities


def test_run_rng_per_floor_is_deterministic(game):
    from solhvorf.states.run import RunState
    a = RunState(game)
    game.stack.switch(a, seed=1234)
    x = a.rng.random()
    b = RunState(game)
    game.stack.switch(b, seed=1234)
    assert b.rng.random() == x


def test_run_attack_telegraph_hidden_outside_visible(run_game):
    from solhvorf.combat.collision import Attack
    run = run_game.stack.top
    seen = run.collision.add_attack(Attack("circle", 1, 300, 100, center=run.player.pos,
                                           radius=10))
    hidden = run.collision.add_attack(Attack("circle", 1, 300, 100, center=(-100, -100),
                                             radius=10))
    fx = run._effects()
    assert seen in fx and hidden not in fx


# ── M4-3: vopn, hit stop, damage numbers og sprungur í RunState ──
def _mouse(etype, button, pos):
    return pygame.event.Event(etype, pos=(int(pos[0]), int(pos[1])), button=button)


def _screen_of(run, world_pos):
    from solhvorf.config import SCALE
    ox, oy = run.camera.offset()
    return ((world_pos[0] - ox) * SCALE, (world_pos[1] - oy) * SCALE)


def _draugur_ahead(run_game, dx=20):
    run = run_game.stack.top
    d = run.spawn_enemy("draugur", run.player.pos + Vector2(dx, 0))
    run_game.step_frame(FIXED_DT, [])
    d.pos = run.player.pos + Vector2(dx, 0)
    d.prev_pos = Vector2(d.pos)
    d.lit = True
    return run, d


def test_run_lmb_hits_draugur_and_gains_oil(run_game):
    run, d = _draugur_ahead(run_game)
    run.player.lantern.oil = 50.0
    target = _screen_of(run, d.pos)
    run_game.step_frame(FIXED_DT, [_mouse(pygame.MOUSEBUTTONDOWN, 1, target)])
    assert d.hp == 24 - 12
    assert run.player.lantern.oil == pytest.approx(51.0, abs=0.05)
    assert run.ctx.damage_dealt == 12
    assert run.damage_numbers.count == 1


def test_run_rmb_throws_and_costs_8(run_game):
    run = run_game.stack.top
    run.player.lantern.oil = 50.0
    target = _screen_of(run, run.player.pos + Vector2(60, 0))
    run_game.step_frame(FIXED_DT, [_mouse(pygame.MOUSEBUTTONDOWN, 3, target)])
    assert len(run.projectiles.active) == 1
    assert run.projectiles.active[0].owner == "player"
    assert run.player.lantern.oil == pytest.approx(42.0, abs=0.05)
    assert run.projectiles.active[0] in run._effects()


def test_run_hit_stop_freezes_game_but_not_particles(run_game):
    run, d = _draugur_ahead(run_game)
    target = _screen_of(run, d.pos)
    run_game.step_frame(FIXED_DT, [_mouse(pygame.MOUSEBUTTONDOWN, 1, target)])
    assert d.hp == 12
    assert run.hit_stop_ms == pytest.approx(40)
    assert run.time_scale == 0.0
    ps = run.particles

    def hit_age():
        return max(m - l for m, l in zip(ps.max_life, ps.life) if m <= 300)

    pos0, t0, age0 = Vector2(d.pos), run.ctx.time_s, hit_age()
    for i in range(2):
        run_game.step_frame(FIXED_DT, [])
        assert d.pos == pos0 and d.prev_pos == d.pos
        assert run.ctx.time_s == t0
        assert hit_age() == pytest.approx(age0 + (i + 1) * FIXED_DT * 1000, abs=0.01)
    run_game.step_frame(FIXED_DT, [])            # 40 ms búin: leikurinn heldur áfram
    assert run.hit_stop_ms == 0.0
    assert run.ctx.time_s > t0


def test_run_hit_particles_in_enemy_color(run_game):
    run, d = _draugur_ahead(run_game)
    run.particles.clear()
    run_game.step_frame(FIXED_DT, [_mouse(pygame.MOUSEBUTTONDOWN, 1, _screen_of(run, d.pos))])
    colors = set(run_game.assets.sprite_colors("draugur"))
    hit = [c for c, m in zip(run.particles.color, run.particles.max_life) if m <= 300]
    assert len(hit) >= 6 and all(tuple(c) in colors for c in hit)


def test_run_longer_hit_stop_wins(run_game):
    run = run_game.stack.top
    run.hit_stop(90)
    run.hit_stop(40)
    assert run.hit_stop_ms == 90
    run.hit_stop_ms = 0.0
    run.hit_stop(40)
    run.hit_stop(90)
    assert run.hit_stop_ms == 90


def test_run_feel_hit_stops_from_table(run_game):
    run = run_game.stack.top
    run.hit_stop_ms = 0.0
    run.player.take_damage(1, "lava")
    run_game.events.flush()
    assert run.hit_stop_ms == 90
    run.hit_stop_ms = 0.0
    run.player.lantern.oil = 100.0
    assert run.player.flare()
    run_game.events.flush()
    assert run.hit_stop_ms == 60
    run.hit_stop_ms = 0.0
    run_game.events.emit("enemy_killed", enemy_id="draugur", elite=True, pos=Vector2(0, 0))
    run_game.events.flush()
    assert run.hit_stop_ms == 100
    run.hit_stop_ms = 0.0
    run_game.events.emit("damage_dealt", amount=24, crit=True, source=run.player,
                         pos=Vector2(run.player.pos), target=None)
    run_game.events.flush()
    assert run.hit_stop_ms == 70


def test_run_slow_motion_halves_speed(test_room_game):
    run = test_room_game.stack.top
    test_room_game.step_frame(FIXED_DT, [kdown("d")])
    x0 = run.player.pos.x
    run.slow_motion(0.5, 600)
    assert run.time_scale == 0.5
    for _ in range(30):                              # 500 ms
        test_room_game.step_frame(FIXED_DT, [])
    assert run.player.pos.x - x0 == pytest.approx(90 * 0.5 * 0.5, abs=0.5)
    for _ in range(6):                               # 600 ms búin
        test_room_game.step_frame(FIXED_DT, [])
    assert run.time_scale == 1.0
    x1 = run.player.pos.x
    for _ in range(30):
        test_room_game.step_frame(FIXED_DT, [])
    assert run.player.pos.x - x1 == pytest.approx(45, abs=0.5)


# ── DamageNumbers ─────────────────────────────────
def test_damage_dealt_event_spawns_number(run_game):
    run = run_game.stack.top
    run_game.events.emit("damage_dealt", amount=12, crit=False, source=None,
                         pos=Vector2(run.player.pos), target=None)
    run_game.step_frame(FIXED_DT, [])
    assert run.damage_numbers.count == 1
    assert any("1" in line for line in run.debug_info() if "Damage" in line)


def test_damage_number_rises_20_and_dies_after_600(game):
    from solhvorf.render.fx import DamageNumbers
    dn = DamageNumbers(game.assets)
    num = dn.spawn(12, (100, 100))
    cam = (0, 0)
    y0 = dn.screen_pos(num, cam)[1]
    dn.update(0.3)
    assert 0 < num.rise < 20 and 0 < num.alpha < 255
    dn.update(0.2999)
    assert dn.count == 1
    assert num.rise == pytest.approx(20, abs=0.01)
    assert y0 - dn.screen_pos(num, cam)[1] == pytest.approx(40, abs=0.02)
    dn.update(0.0002)
    assert dn.count == 0


def test_damage_number_crit_and_pool(game):
    from solhvorf.config import COLORS, DMG_NUM, UI
    from solhvorf.render.fx import DamageNumbers
    dn = DamageNumbers(game.assets)
    plain = dn.spawn(12, (0, 0))
    crit = dn.spawn(24, (0, 0), crit=True)
    assert plain.color == UI["text"] and plain.size == DMG_NUM["size"]
    assert crit.color == COLORS["focus"] == "#FFD166" and crit.size == DMG_NUM["crit_size"]
    assert (dn.image(24, crit.size, crit.color).get_height()
            > dn.image(24, plain.size, plain.color).get_height())
    dn.clear()
    for i in range(1, 42):
        dn.spawn(i, (0, 0))
        assert dn.count <= DMG_NUM["pool"]
    assert dn.count == 40
    assert sorted(n.amount for n in dn.entries) == list(range(2, 42))
    assert dn.pool.created == 40


def test_player_hit_makes_no_number(run_game):
    run = run_game.stack.top
    run.player.take_damage(1, "lava")
    run_game.step_frame(FIXED_DT, [])
    assert run.damage_numbers.count == 0


def test_damage_number_draw_changes_pixels_over_enemy(run_game):
    run, d = _draugur_ahead(run_game)
    run_game.step_frame(FIXED_DT, [_mouse(pygame.MOUSEBUTTONDOWN, 1, _screen_of(run, d.pos))])
    assert run.damage_numbers.count == 1
    num = run.damage_numbers.entries[0]
    cam = run.camera.offset(1.0)
    x, y = run.damage_numbers.screen_pos(num, cam)
    box = pygame.Rect(0, 0, 40, 30)
    box.center = (round(x), round(y))
    surf = pygame.Surface(WINDOW)
    surf.fill((60, 60, 60))
    before = pygame.image.tobytes(surf.subsurface(box), "RGB")
    run.damage_numbers.draw(surf, cam)
    assert pygame.image.tobytes(surf.subsurface(box), "RGB") != before
    # Talan er yfir óvininum (hærra á skjá en miðja hans).
    assert y < (d.pos.y - cam[1]) * 2
    run.draw(run_game.screen, 1.0)


# ── Glóandi sprungur ──────────────────────────────
def _on_tile(run, tile):
    floor = run.floor
    tx, ty = floor.tile_at(run.player.pos)
    floor.tiles[ty][tx] = tile


def test_crack_hurts_after_600_ms(run_game):
    from solhvorf.world.floor import T_CRACK
    run = run_game.stack.top
    hp0 = run.player.hp
    _on_tile(run, T_CRACK)
    for _ in range(35):                              # 583 ms
        run_game.step_frame(FIXED_DT, [])
    assert run.player.hp == hp0
    run_game.step_frame(FIXED_DT, [])                # 600 ms
    assert run.player.hp == hp0 - 1


def test_crack_timer_restarts_when_stepping_off(run_game):
    from solhvorf.world.floor import T_CRACK
    run = run_game.stack.top
    hp0 = run.player.hp
    _on_tile(run, T_CRACK)
    for _ in range(30):
        run_game.step_frame(FIXED_DT, [])
    _on_tile(run, T_FLOOR)
    run_game.step_frame(FIXED_DT, [])
    _on_tile(run, T_CRACK)
    for _ in range(35):
        run_game.step_frame(FIXED_DT, [])
    assert run.player.hp == hp0
    run_game.step_frame(FIXED_DT, [])
    assert run.player.hp == hp0 - 1


def test_plain_floor_does_not_hurt(run_game):
    run = run_game.stack.top
    hp0 = run.player.hp
    _on_tile(run, T_FLOOR)
    for _ in range(100):
        run_game.step_frame(FIXED_DT, [])
    assert run.player.hp == hp0


# ── HUD og Blossi ─────────────────────────────────
def test_hud_attack_used_cooldowns(game):
    from solhvorf.ui.layout import HUD
    hud, bus = _hud(game)
    ready = _hud_surface(hud)
    bus.emit("attack_used", slot="lmb", cooldown_ms=420)
    bus.emit("attack_used", slot="rmb", cooldown_ms=900)
    bus.flush()
    assert hud.cooldown_fraction("lmb") == pytest.approx(1.0)
    assert hud.cooldown_fraction("rmb") == pytest.approx(1.0)
    cooling = _hud_surface(hud)
    for key in ("slot_lmb", "slot_rmb"):
        r = pygame.Rect(HUD[key]["rect"])
        assert (pygame.image.tobytes(cooling.subsurface(r), "RGB")
                != pygame.image.tobytes(ready.subsurface(r), "RGB"))
    hud.update(0.419)
    assert hud.cooldown_fraction("lmb") > 0
    hud.update(0.002)
    assert hud.cooldown_fraction("lmb") == 0.0
    assert hud.cooldown_fraction("rmb") > 0
    r = pygame.Rect(HUD["slot_lmb"]["rect"])
    assert (pygame.image.tobytes(_hud_surface(hud).subsurface(r), "RGB")
            == pygame.image.tobytes(ready.subsurface(r), "RGB"))


def test_flare_on_dark_draugur_does_10_and_emits_damage_dealt():
    from solhvorf.entities.enemies import Draugur
    from tests.test_enemies import make_world
    world = make_world(player_x=300, lit=False)
    d = Draugur(world, (100, 100))
    d.lit = False
    d.on_flare()
    assert d.hp == 24 - 10
    dealt = world.bus.of("damage_dealt")
    assert len(dealt) == 1 and dealt[0]["amount"] == 10
    assert dealt[0]["source"] is world.player


def test_smoke_bot_600_steps_with_enemies(run_game):
    from solhvorf.smoke import SmokeBot
    run = run_game.stack.top
    ids = ["draugur", "draugur", "tilberi", "utilegumadur"]
    for i, pos in enumerate(_free_spots(run, 6)):
        run.spawn_enemy(ids[i % len(ids)], pos)
    bot = SmokeBot(WORLD["fallback_seed"])
    for i in range(600):
        run_game.step_frame(FIXED_DT, bot.events(i))
        if run_game.stack.top is not run:
            break
    run_game.stack.top.draw(run_game.screen, 0.5)


# ── M4-4: bardagaherbergi, innsigli, Skuggabaldur, Game over, seed og debug ──
import random  # noqa: E402

from solhvorf.config import ENEMIES, LAMP, TIMING, WAVES  # noqa: E402

MS_PER_STEP = FIXED_DT * 1000
LOCK_STEPS = round(TIMING["door_lock_ms"] / MS_PER_STEP)        # 9
TELEGRAPH_STEPS = round(WAVES["telegraph_ms"] / MS_PER_STEP)    # 48


def _steps(game, n):
    for _ in range(n):
        game.step_frame(FIXED_DT, [])


def _room_gates(run, room):
    return run.room_gates[room.index]


def _open_tile_near_center(run, room):
    floor = run.floor
    cx, cy = room.center_px()
    tiles = [(tx, ty) for tx, ty in room.interior_tiles() if not floor.is_wall(tx, ty)]
    tx, ty = min(tiles, key=lambda t: ((t[0] + 0.5) * TILE - cx) ** 2
                 + ((t[1] + 0.5) * TILE - cy) ** 2)
    return Vector2((tx + 0.5) * TILE, (ty + 0.5) * TILE)


def _place(run, pos):
    run.player.pos = Vector2(pos)
    run.player.prev_pos = Vector2(pos)


def _enter(run, room):
    _place(run, _open_tile_near_center(run, room))
    run.player.iframes_ms = 1e9          # Sunna meiðist ekki í prófunum


def _living(run):
    return [e for e in run.director.enemies if e.alive and not e.dead]


def _clear_room(game, run, room, max_steps=4000):
    """Gengið inn í herbergið og hver óvinur drepinn um leið og hann birtist."""
    _enter(run, room)
    for _ in range(max_steps):
        game.step_frame(FIXED_DT, [])
        for e in _living(run):
            e.take_damage(10000)
        if room.state == "cleared":
            return
    raise AssertionError("herbergið hreinsaðist ekki")


def _record(game, *names):
    log = []
    for name in names:
        game.events.subscribe(name, lambda _n=name, **d: log.append((_n, d)))
    return log


def test_boss_gate_closed_and_combat_doors_open_after_load(run_game):
    run = run_game.stack.top
    floor = run.floor
    assert run.boss_gates and all(g.closed and g.kind == "gate" for g in run.boss_gates)
    for room in floor.rooms:
        if room.type in ("combat", "elite"):
            gates = _room_gates(run, room)
            assert len(gates) == len(room.doors)
            assert all(not g.closed for g in gates)
    assert floor.blocked == {t for g in run.boss_gates for t in g.tiles}


def test_combat_room_locks_after_150_ms_and_spawns_after_800(run_game):
    run = run_game.stack.top
    log = _record(run_game, "doors_locked", "room_entered")
    room = run.floor.rooms_of_type("combat")[0]
    gates = _room_gates(run, room)
    _enter(run, room)
    _steps(run_game, LOCK_STEPS - 1)
    assert not any(g.closed for g in gates)            # 133 ms: ekki enn
    assert not any(n == "doors_locked" for n, _ in log)
    _steps(run_game, 1)
    assert all(g.closed for g in gates)                # 150 ms
    _steps(run_game, 1)
    assert ("doors_locked", {"index": room.index}) in log
    assert ("room_entered", {"room_type": "combat", "index": room.index}) in log
    d = run.director
    assert d.active and d.room is room and d.pending
    assert run.enemies == []
    _steps(run_game, TELEGRAPH_STEPS - 2)
    assert not d.enemies                               # viðvörunin stendur enn
    _steps(run_game, 1)
    assert d.enemies and all(e in run.enemies for e in d.enemies)
    assert sum(e.threat for e in d.enemies if not e.elite) <= d.budget
    run.draw(run_game.screen, 0.5)                     # viðvörunarhringir og óvinir
    _steps(run_game, 30)
    assert all(g.closed for g in gates)                # meðan þeir lifa


def test_killing_all_opens_doors_breaks_seal_and_banner(run_game):
    run = run_game.stack.top
    log = _record(run_game, "room_cleared")
    room = run.floor.rooms_of_type("combat")[0]
    gates = _room_gates(run, room)
    _clear_room(run_game, run, room)
    assert not any(g.closed for g in gates)
    assert room.state == "cleared"
    assert run.ctx.seals == 1 and run.ctx.rooms_cleared == 1
    _steps(run_game, 1)
    assert log == [("room_cleared", {"index": room.index, "seals": 1})]
    assert run.hud.banner_text == "Innsigli brotið."
    assert run.hud.seals_text() == "Innsigli 1 / 4"
    run.draw(run_game.screen, 0.5)


def test_hud_shows_seals_zero_at_start(run_game):
    run = run_game.stack.top
    _steps(run_game, 1)
    assert run.hud.seals_text() == "Innsigli 0 / 4"


def test_budget_follows_walking_order_not_index(run_game):
    run = run_game.stack.top
    rooms = sorted(run.floor.rooms_of_type("combat"), key=lambda r: -r.index)
    budgets = []
    for room in rooms:
        _enter(run, room)
        _steps(run_game, LOCK_STEPS + 1)
        budgets.append(run.director.budget)
        _clear_room(run_game, run, room)
    assert budgets == WAVES["budgets"][1] == [6, 7, 8, 9]


def test_four_seals_open_gate_not_three(run_game):
    run = run_game.stack.top
    rooms = run.floor.rooms_of_type("combat")
    for room in rooms[:3]:
        _clear_room(run_game, run, room)
    assert all(g.closed for g in run.boss_gates)
    _steps(run_game, 1)
    assert run.hud.seals_text() == "Innsigli 3 / 4"
    _clear_room(run_game, run, rooms[3])
    assert not any(g.closed for g in run.boss_gates)
    assert run.hud.banner_text == "Hliðið er opið."
    _steps(run_game, 1)
    assert run.ctx.seals == 4
    assert run.hud.seals_text() is None                # innsiglalínan hverfur
    run.draw(run_game.screen, 0.5)


def test_elite_room_spawns_mori_and_breaks_no_seal(run_game):
    run = run_game.stack.top
    room = run.floor.rooms_of_type("elite")[0]
    _enter(run, room)
    _steps(run_game, LOCK_STEPS + 1 + TELEGRAPH_STEPS)
    d = run.director
    elites = [e for e in d.enemies if e.elite]
    assert len(elites) == 1
    mori = elites[0]
    assert mori.enemy_id == "draugur" and mori.max_hp == 53
    others = [e for e in d.enemies if not e.elite]
    assert sum(e.threat for e in others) <= 4 and d.budget == 4
    n0 = len(run.pickups)
    mori.take_damage(10000)
    _steps(run_game, 1)
    drops = run.pickups[n0:]
    assert any(p.kind == "heart" and p.amount == 2 for p in drops)
    assert any(p.kind == "silver" and p.amount == 15 for p in drops)
    banner = run.hud.banner_text
    _clear_room(run_game, run, room)
    assert room.state == "cleared"
    assert run.ctx.seals == 0 and run.ctx.rooms_cleared == 1
    assert run.hud.banner_text == banner               # enginn borði
    assert run.ctx.fights_started == 0


def test_cleared_room_does_not_restart(run_game):
    run = run_game.stack.top
    room = run.floor.rooms_of_type("combat")[0]
    _clear_room(run_game, run, room)
    _place(run, run.floor.start_room.center_px())
    _steps(run_game, 5)
    _enter(run, room)
    _steps(run_game, LOCK_STEPS + TELEGRAPH_STEPS + 10)
    assert not run.director.active
    assert not any(g.closed for g in _room_gates(run, room))
    assert run.ctx.fights_started == 1


def test_reward_about_30_percent(run_game):
    run = run_game.stack.top
    room = run.floor.rooms_of_type("combat")[0]
    hits = 0
    kinds = set()
    for seed in range(200):
        run.rng = random.Random(seed)
        p = run.roll_reward(room, 7)
        if p is not None:
            hits += 1
            kinds.add(p.kind)
            assert p.pos == Vector2(room.center_px())
            assert p.amount == {"oil": LAMP["drop_oil"], "heart": 2, "silver": 7}[p.kind]
    assert abs(hits / 200 - WAVES["reward_chance"]) <= 0.10
    assert kinds == {"oil", "heart", "silver"}


def _shadows(run):
    return [e for e in run.enemies if e.enemy_id == "skuggabaldur"]


def _center_room(run):
    fc = Vector2(run.floor.w * TILE / 2, run.floor.h * TILE / 2)
    return min(run.floor.rooms, key=lambda r: (Vector2(r.center_px()) - fc).length())


def test_shadow_appears_after_8000_ms_160_px_away(run_game):
    run = run_game.stack.top
    _place(run, _open_tile_near_center(run, _center_room(run)))
    run.player.iframes_ms = 1e9
    lantern = run.player.lantern
    lantern.spend(lantern.oil)
    assert lantern.oil == 0
    steps_7900 = round(7900 / MS_PER_STEP)
    _steps(run_game, steps_7900 + 1)                   # +1: atburðurinn afhentur
    assert _shadows(run) == []
    for _ in range(10):
        _steps(run_game, 1)
        if _shadows(run):
            break
    (s,) = _shadows(run)
    assert abs((s.pos - run.player.pos).length() - ENEMIES["skuggabaldur"]["spawn_dist"]) <= 1
    _steps(run_game, 900)
    assert len(_shadows(run)) == 1                     # aldrei fleiri en einn
    lantern.gain(10)
    _steps(run_game, 1)
    assert _shadows(run) == [] and not s.alive         # hverfur í sama skrefi


def test_shadow_not_if_oil_within_8_s(run_game):
    run = run_game.stack.top
    run.player.iframes_ms = 1e9
    lantern = run.player.lantern
    lantern.spend(lantern.oil)
    _steps(run_game, 300)
    lantern.gain(20)
    _steps(run_game, 400)
    assert _shadows(run) == []


def _other_room(run):
    for room in run.floor.rooms:
        if room is not run.floor.start_room and room.type not in ("combat", "elite"):
            return room
    raise AssertionError("ekkert annað herbergi")


def test_enemies_sleep_outside_sunna_room(run_game):
    run = run_game.stack.top
    run.player.iframes_ms = 1e9
    far_room = _other_room(run)
    far = run.spawn_enemy("draugur", _open_tile_near_center(run, far_room))
    near = run.spawn_enemy("draugur", _free_spots(run, 1, min_d=40, max_d=60)[0])
    _steps(run_game, 1)
    assert run.floor.room_at(far.pos) is far_room
    assert run.floor.room_at(near.pos) is run.floor.start_room
    far.fsm.set_state("chase")
    near.fsm.set_state("chase")
    p_far, p_near = Vector2(far.pos), Vector2(near.pos)
    _steps(run_game, 30)
    assert far.pos == p_far
    assert near.pos != p_near


def test_death_game_over_after_1500_ms_with_summary(run_game):
    from solhvorf.states.game_over import GameOverState
    from solhvorf.states.run import RunState
    run = run_game.stack.top
    log = _record(run_game, "run_ended")
    killer = run.spawn_enemy("draugur", _free_spots(run, 1, min_d=40, max_d=60)[0])
    _steps(run_game, 1)
    run.ctx.kills = 7
    run.ctx.damage_dealt = 250
    run.ctx.silver = 131
    run.player.iframes_ms = 0
    run.player.take_damage(1000, killer)
    assert run.player.dead
    _steps(run_game, 1)
    time_at_death = run.ctx.time_s
    steps = round(TIMING["game_over_fade_ms"] / MS_PER_STEP)     # 90
    _steps(run_game, steps - 1)
    assert isinstance(run_game.stack.top, RunState)              # 1483 ms: ekki enn
    _steps(run_game, 1)
    over = run_game.stack.top
    assert isinstance(over, GameOverState)
    s = over.summary
    assert s["result"] == "death"
    assert s["time_s"] == pytest.approx(time_at_death)
    assert s["kills"] == 7 and s["damage_dealt"] == 250 and s["silver"] == 131
    assert s["biome_index"] == 1 and s["biome"] == "hraun"
    assert s["seed"] == WORLD["fallback_seed"] and s["killed_by"] == "draugur"
    assert s["weapon"] == "atgeir" and s["runes"] == [] and s["rooms_cleared"] == 0
    _steps(run_game, 5)
    ended = [d for n, d in log if n == "run_ended"]
    assert len(ended) == 1
    assert ended[0]["result"] == "death" and ended[0]["silver"] == 131
    assert ended[0]["biome"] == 1                     # hæðin sem náðist (tala 1–3)
    assert ended[0]["time_s"] == pytest.approx(time_at_death)


def test_death_fade_grows_to_black(run_game):
    run = run_game.stack.top
    run.player.take_damage(1000, "lava")
    _steps(run_game, 1)
    assert run.fx.fade_out_alpha() == 0
    _steps(run_game, 45)
    assert 100 < run.fx.fade_out_alpha() < 160
    _steps(run_game, 44)
    assert run.fx.fade_out_alpha() < 255                # 1483 ms
    _steps(run_game, 1)
    assert run.fx.fade_out_alpha() == 255               # 1500 ms: alsvart og Game over


def _summary(**kw):
    s = {"result": "death", "biome_index": 1, "biome": "hraun", "time_s": 125.0,
         "kills": 12, "damage_dealt": 340, "rooms_cleared": 2, "runes": [], "silver": 131,
         "seed": 42, "weapon": "atgeir", "killed_by": "draugur"}
    s.update(kw)
    return s


@pytest.fixture
def over_game(game):
    from solhvorf.states.game_over import GameOverState
    game.stack.switch(GameOverState(game), summary=_summary())
    return game


def test_game_over_texts_and_draw(over_game):
    over = over_game.stack.top
    assert over.title_text() == "LJÓSIÐ SLOKKNAÐI"
    assert over.cause_text() == "Í Hraunhellum · Draugur"
    assert over.silver_text() == "+131 silfur lagt inn"
    rows = dict(over.stat_rows())
    assert rows == {"Tími": "02:05", "Hæð": "1. hæð · Hraunhellar", "Kills": "12",
                    "Damage": "340", "Rúnir": "0"}
    over_game.step_frame(FIXED_DT, [])
    over.draw(over_game.screen, 0.5)
    assert tuple(over_game.screen.get_at((5, 5)))[:3] == _rgb("#0B0C12")


def test_game_over_unknown_killer_shows_only_biome(game):
    from solhvorf.states.game_over import GameOverState
    over = GameOverState(game)
    game.stack.switch(over, summary=_summary(killed_by=None, biome="is"))
    assert over.cause_text() == "Í Íshellum"


def test_game_over_enter_starts_new_run(over_game):
    from solhvorf.states.hub import HubState
    from solhvorf.states.run import RunState
    tap(over_game, KEYS["confirm"][0])
    assert isinstance(over_game.stack.top, HubState)           # M8-3: „Í baðstofuna“
    top = _hub_out(over_game)
    assert isinstance(top, RunState) and len(over_game.stack) == 1
    assert 1 <= top.seed <= 2 ** 31 - 1


def test_game_over_d_and_enter_goes_to_menu(over_game):
    from solhvorf.states.main_menu import MainMenuState
    tap(over_game, KEYS["move_right"][0])
    tap(over_game, KEYS["confirm"][0])
    assert isinstance(over_game.stack.top, MainMenuState)


def test_new_seed_and_fallback_and_start_events(game):
    from solhvorf.states.run import RunState
    a, b = game.new_seed(), game.new_seed()
    assert a != b
    assert all(1 <= x <= 2 ** 31 - 1 for x in (a, b))
    log = _record(game, "run_started", "floor_entered")
    run = RunState(game)
    game.stack.switch(run)
    assert run.seed == WORLD["fallback_seed"]
    game.step_frame(FIXED_DT, [])
    assert ("run_started", {"weapon": "atgeir", "seed": WORLD["fallback_seed"]}) in log
    assert ("floor_entered", {"biome": "hraun"}) in log


def test_debug_f8_spawns_150_and_f5_skips_room(run_game, monkeypatch):
    from solhvorf import config
    run = run_game.stack.top
    run.player.iframes_ms = 1e9
    start = run.floor.start_room
    monkeypatch.setattr(config, "DEBUG", False)
    tap(run_game, "f8")
    tap(run_game, "f5")
    assert run.enemies == [] and run.floor.room_at(run.player.pos) is start
    monkeypatch.setattr(config, "DEBUG", True)
    tap(run_game, "f8")
    assert sum(e.enemy_id == "draugur" for e in run.enemies) == 150
    assert all(run.floor.room_at(e.pos) is start for e in run.enemies)
    for _ in range(60):
        run_game.step_frame(FIXED_DT, [])
    run.draw(run_game.screen, 0.5)
    rooms = sorted(run.floor.rooms, key=lambda r: r.index)
    expected = rooms[(rooms.index(start) + 1) % len(rooms)]
    tap(run_game, "f5")
    assert run.floor.room_at(run.player.pos) is expected


def test_smoke_1500_steps_returns_zero():
    from solhvorf.game import Game
    assert Game(headless=True).run(smoke_steps=1500) == 0


# ── M5-2: sérherbergi, rúnaval, Huldukonan, rúnir í HUD og pásu ─────
from solhvorf.config import MERCHANT, RARITY_COLORS, RUNES  # noqa: E402


def _props_of(run, cls_name):
    return [p for p in run.props if type(p).__name__ == cls_name]


def _go_to(run, prop):
    player = run.player
    player.pos = pygame.math.Vector2(prop.pos.x, prop.pos.y + 6)
    player.prev_pos = pygame.math.Vector2(player.pos)


def _stone(run):
    return _props_of(run, "RuneStone")[0]


def _open_stone(game):
    run = game.stack.top
    stone = _stone(run)
    _go_to(run, stone)
    tap(game, "e")
    return run, stone


def test_floor_has_chest_rune_stone_and_merchant_in_room_centers(run_game):
    from solhvorf.entities.props import Chest, Npc, RuneStone
    run = run_game.stack.top
    floor = run.floor
    for cls, room_type in ((Chest, "chest"), (RuneStone, "rune"), (Npc, "merchant")):
        found = [p for p in run.props if isinstance(p, cls)]
        assert len(found) == 1, room_type
        room = next(r for r in floor.rooms if r.type == room_type)
        assert tuple(found[0].pos) == room.center_px()
        assert found[0] in run.entities
    npc = _props_of(run, "Npc")[0]
    assert npc.kind == "merchant" and npc.sprite == "huldukona"
    assert npc.prompt_key == "merchant"
    stone = _stone(run)
    assert stone.sprite == "runasteinn" and stone.prompt_key == "rune_stone"
    run._collect_lights()
    lights = [lt for lt in run.lightmap.lights if lt.kind == "rune"]
    assert len(lights) == 1
    lt = lights[0]
    assert (lt.x, lt.y) == tuple(stone.pos) and lt.radius == 24
    assert lt.color == (40, 150, 100)
    assert not run.lightmap.is_lit(stone.pos)       # "rune" telur ekki í is_lit


def test_rune_stone_prompt_and_emissive(run_game):
    run = run_game.stack.top
    stone = _stone(run)
    _go_to(run, stone)
    run_game.step_frame(FIXED_DT, [])
    assert run.player.target_prop is stone
    assert run._prompt_text() == "[E] Lesa rúnir"
    surf = pygame.Surface((64, 64))
    surf.fill((0, 0, 0))
    stone.draw_emissive(surf, (stone.pos.x - 32, stone.pos.y - 32), 1.0)
    assert _rgb("#5FBF7A") in {tuple(surf.get_at((x, y)))[:3]
                               for x in range(64) for y in range(64)}


def test_e_at_rune_stone_opens_choice_and_pick_1_takes_first(run_game):
    from solhvorf.states.rune_choice import RuneChoiceState
    run, stone = _open_stone(run_game)
    top = run_game.stack.top
    assert isinstance(top, RuneChoiceState) and top.is_overlay
    assert len(top.offer) == 2 and len(top.card_rects()) == 2
    assert [r.x for r in top.card_rects()] == [330, 650]
    t = run.ctx.time_s
    for _ in range(10):
        run_game.step_frame(FIXED_DT, [])
    assert run.ctx.time_s == t                 # RunState frosið
    offer = list(top.offer)
    tap(run_game, "1")
    assert run_game.stack.top is run
    assert run.ctx.runes == [offer[0]]
    assert stone.used and stone.prompt_key is None
    run_game.step_frame(FIXED_DT, [])
    assert run.ctx.time_s > t
    tap(run_game, "e")                         # notaður steinn opnar ekkert
    assert run_game.stack.top is run


def test_esc_closes_choice_without_pick_and_same_offer_again(run_game):
    run, stone = _open_stone(run_game)
    offer = list(run_game.stack.top.offer)
    assert run_game.stack.top.hint_text() == "[1] [2] velja · [Esc] sleppa"
    tap(run_game, "escape")
    assert run_game.stack.top is run
    assert run.ctx.runes == [] and not stone.used
    assert stone.prompt_key == "rune_stone"
    tap(run_game, "e")
    assert run_game.stack.top is not run
    assert run_game.stack.top.offer == offer


def test_choice_closing_clears_buffer(run_game):
    run, stone = _open_stone(run_game)
    tap(run_game, "space")                     # confirm (og dash) velur fyrra spjaldið
    assert run_game.stack.top is run and len(run.ctx.runes) == 1
    assert not run_game.input.buffered("dash")
    assert not run_game.input.buffered("interact")


def test_f9_debug_opens_three_cards_and_d_enter_picks_second(run_game, monkeypatch):
    from solhvorf import config
    from solhvorf.states.rune_choice import RuneChoiceState
    run = run_game.stack.top
    monkeypatch.setattr(config, "DEBUG", False)
    tap(run_game, "f9")
    assert run_game.stack.top is run
    monkeypatch.setattr(config, "DEBUG", True)
    tap(run_game, "f9")
    top = run_game.stack.top
    assert isinstance(top, RuneChoiceState) and len(top.offer) == 3
    assert [r.x for r in top.card_rects()] == [170, 490, 810]
    assert top.hint_text() == "[1] [2] [3] velja · [Esc] sleppa"
    offer = list(top.offer)
    tap(run_game, "d")
    tap(run_game, "return")
    assert run_game.stack.top is run and run.ctx.runes == [offer[1]]


def test_choice_without_skip_ignores_esc(run_game):
    run = run_game.stack.top
    done = []
    offer = run.open_rune_choice(2, can_skip=False, on_done=done.append)
    top = run_game.stack.top
    assert top.offer == offer and top.hint_text() == "[1] [2] velja"
    tap(run_game, "escape")
    assert run_game.stack.top is top
    tap(run_game, "2")
    assert run_game.stack.top is run and run.ctx.runes == [offer[1]] and done == [offer[1]]


def test_choice_mouse_click_picks_card(run_game):
    run = run_game.stack.top
    offer = run.open_rune_choice(3)
    rect = run_game.stack.top.card_rects()[2]
    run_game.step_frame(FIXED_DT, [pygame.event.Event(pygame.MOUSEMOTION, pos=rect.center,
                                                      rel=(0, 0), buttons=(0, 0, 0))])
    assert run_game.stack.top.focus == 2
    run_game.step_frame(FIXED_DT, [pygame.event.Event(pygame.MOUSEBUTTONDOWN,
                                                      pos=rect.center, button=1)])
    assert run_game.stack.top is run and run.ctx.runes == [offer[2]]


def test_offer_with_one_left_shows_one_card_and_none_opens_nothing(run_game):
    run = run_game.stack.top
    ids = list(RUNES)
    for rune_id in ids[:-1]:
        run.take_rune(rune_id)
    _, stone = _open_stone(run_game)
    top = run_game.stack.top
    assert top is not run and top.offer == [ids[-1]]
    assert [r.x for r in top.card_rects()] == [490]
    assert top.hint_text() == "[1] velja · [Esc] sleppa"
    tap(run_game, "1")
    assert len(run.ctx.runes) == 18 and stone.used
    stone.used = False
    stone.offer = None
    tap(run_game, "e")
    assert run_game.stack.top is run
    assert run.open_rune_choice(3) is None and run_game.stack.top is run


def test_overlay_not_opened_when_dead_or_other_overlay(run_game):
    run = run_game.stack.top
    run.open_rune_choice(2)
    top = run_game.stack.top
    assert run.open_rune_choice(2) is None and run_game.stack.top is top
    tap(run_game, "escape")
    assert run_game.stack.top is run
    run._death_ms = 0.0
    assert run.open_rune_choice(2) is None and run_game.stack.top is run


def _merchant(game):
    run = game.stack.top
    npc = _props_of(run, "Npc")[0]
    _go_to(run, npc)
    tap(game, "e")
    return run, game.stack.top


class _Rec:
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


def test_merchant_buys_flask_heart_and_rune(run_game):
    from solhvorf.states.merchant import MerchantState
    run = run_game.stack.top
    rec = _Rec(run_game.events, "purchase", "silver_changed")
    run.ctx.silver = 100
    run.player.lantern.oil = 50.0
    run, shop = _merchant(run_game)
    assert isinstance(shop, MerchantState) and shop.is_overlay
    rune_id = run.merchant_rune
    assert rune_id is not None and rune_id in RUNES
    assert MERCHANT["flask"]["cost"] == 20 and MERCHANT["heart"]["cost"] == 30
    assert MERCHANT["rune"]["cost"] == 60
    t = run.ctx.time_s
    oil = run.player.lantern.oil                # lampinn brann meðan E var ýtt
    assert 49.0 < oil <= 50.0
    # Lýsisflaska: 20 silfur, +40 lýsi (klemmt við 100).
    tap(run_game, "return")
    assert run.ctx.silver == 80 and run.player.lantern.oil == pytest.approx(oil + 40.0)
    tap(run_game, "return")
    assert run.ctx.silver == 60 and run.player.lantern.oil == pytest.approx(100.0)
    # Hjarta: ekki hægt með fullt líf.
    tap(run_game, "s")
    assert shop.focus == 1
    assert run.player.hp == run.player.max_hp
    tap(run_game, "return")
    assert run.ctx.silver == 60
    run.player.hp = run.player.max_hp - 3
    tap(run_game, "return")
    assert run.ctx.silver == 30 and run.player.hp == run.player.max_hp - 1
    # Rún: 60 silfur, einu sinni.
    run.ctx.silver = 100
    tap(run_game, "s")
    assert shop.focus == 2 and shop.can_buy("rune")
    tap(run_game, "return")
    assert run.ctx.silver == 40 and rune_id in run.ctx.runes
    assert run.merchant_sold and not shop.can_buy("rune")
    tap(run_game, "return")
    assert run.ctx.silver == 40 and run.ctx.runes.count(rune_id) == 1
    run_game.step_frame(FIXED_DT, [])
    assert run.ctx.time_s == t                  # RunState frosið
    kinds = [d["kind"] for d in rec.of("purchase")]
    assert kinds == ["flask", "flask", "heart", "rune"]
    assert rec.of("purchase")[-1] == {"kind": "rune", "id": rune_id, "cost": 60}
    assert [d["silver"] for d in rec.of("silver_changed")] == [80, 60, 30, 40]
    assert run.hud.silver == 40
    shop.draw(run_game.screen, 0.0)
    tap(run_game, "escape")
    assert run_game.stack.top is run
    assert not run_game.input.buffered("interact")
    # Opnuð aftur á sömu hæð: sama rún, enn seld.
    _, shop2 = _merchant(run_game)
    assert run.merchant_rune == rune_id and not shop2.can_buy("rune")


def test_merchant_with_10_silver_buys_nothing(run_game):
    run = run_game.stack.top
    run.ctx.silver = 10
    run.player.hp = 2
    run.player.lantern.oil = 30.0
    run, shop = _merchant(run_game)
    for _ in range(3):
        tap(run_game, "return")
        tap(run_game, "s")
    assert run.ctx.silver == 10 and run.player.hp == 2
    assert run.player.lantern.oil == pytest.approx(30.0, abs=0.5) and run.ctx.runes == []
    assert not any(shop.can_buy(k) for k in ("flask", "heart", "rune"))
    tap(run_game, "escape")
    assert run_game.stack.top is run


def test_merchant_same_rune_on_reopen_and_new_if_owned(run_game):
    run, shop = _merchant(run_game)
    rune_id = run.merchant_rune
    tap(run_game, "escape")
    _merchant(run_game)
    assert run.merchant_rune == rune_id
    tap(run_game, "escape")
    run.take_rune(rune_id)                      # fékk hana annars staðar
    _merchant(run_game)
    assert run.merchant_rune is not None and run.merchant_rune != rune_id


def test_merchant_rows_and_mouse_focus(run_game):
    from solhvorf.states.merchant import row_rect
    run, shop = _merchant(run_game)
    assert row_rect(0) == pygame.Rect(252, 162, 776, 120)
    assert row_rect(2).bottom <= 150 + 414
    c = row_rect(1).center
    run_game.step_frame(FIXED_DT, [pygame.event.Event(pygame.MOUSEMOTION, pos=c, rel=(0, 0),
                                                      buttons=(0, 0, 0))])
    assert shop.focus == 1


def test_rune_choice_draws_1_2_3_cards_while_sliding(run_game):
    run = run_game.stack.top
    for offer in (["madur"], ["tyr", "sol"], ["sol", "tyr", "madur"]):
        run.open_rune_choice(len(offer), offer=offer)
        top = run_game.stack.top
        for _ in range(4):
            run_game.step_frame(FIXED_DT, [])
        assert 0 < top.card_progress(0) and top.card_progress(len(offer) - 1) < 1
        for _ in range(40):
            run_game.step_frame(FIXED_DT, [])
        assert all(top.card_progress(i) == 1 for i in range(len(offer)))
        screen = run_game.screen
        for i, rid in enumerate(offer):
            rect = top.card_rects()[i]
            frame = pygame.Rect(rect.centerx - 50, 215, 100, 140)
            color = _rgb(RARITY_COLORS[RUNES[rid]["rarity"]])
            assert any(tuple(screen.get_at((x, y)))[:3] == color
                       for x in range(frame.x, frame.right)
                       for y in range(frame.y, frame.bottom))
        tap(run_game, "escape")
        assert run_game.stack.top is run


def test_pause_draws_rune_list(run_game):
    from solhvorf.states.pause import PauseState, fit_text
    run = run_game.stack.top
    ids = list(RUNES)
    for n in (0, 3, 10):
        while len(run.ctx.runes) < n:
            run.take_rune(ids[len(run.ctx.runes)])
        run_game.stack.push(PauseState(run_game), run=run)
        run_game.step_frame(FIXED_DT, [])
        run_game.stack.pop()
    font = run_game.assets.font(16)
    text = "orð " * 100
    short = fit_text(font, text, 200)
    assert short.endswith("…") and font.size(short)[0] <= 200
    assert fit_text(font, "stutt", 200) == "stutt"


def _hud_with_runes(game, runes):
    from solhvorf.ui.hud import HUD
    from solhvorf.ui.minimap import Minimap
    bus = EventBus()
    hud = HUD(game.assets, bus, Minimap(game.assets))
    hud.reset(6, 6, 100.0, 0, 1, "Hraunhellar", runes=runes)
    return hud, bus


def test_hud_rune_cells(game):
    ids = list(RUNES)
    for n in (0, 3, 10):
        runes = ids[:n]
        hud, _ = _hud_with_runes(game, runes)
        cells = hud.rune_rects()
        assert len(cells) == min(n, 8)
        surf = _hud_surface(hud)
        if not n:
            continue
        assert [rid for rid, _ in cells] == runes[-8:]
        newest, rect = cells[-1]
        assert newest == runes[-1]
        assert rect.right == 1248 and rect.y == 648 and rect.size == (34, 40)
        assert all(r.y == 648 and r.size == (34, 40) for _, r in cells)
        assert [r.x for _, r in cells] == sorted(r.x for _, r in cells)
        color = _rgb(RARITY_COLORS[RUNES[newest]["rarity"]])
        inner = rect.inflate(-4, -4)
        assert any(tuple(surf.get_at((x, y)))[:3] == color
                   for x in range(inner.x, inner.right) for y in range(inner.y, inner.bottom))


def test_hud_rune_taken_after_flush(game):
    hud, bus = _hud_with_runes(game, None)
    assert hud.runes == []
    bus.emit("rune_taken", rune_id="tyr")
    assert hud.runes == []
    bus.flush()
    assert hud.runes == ["tyr"]
    assert len(hud.rune_rects()) == 1


def test_run_hud_gets_runes_on_new_floor(run_game):
    run = run_game.stack.top
    run.take_rune("sol")
    run_game.step_frame(FIXED_DT, [])
    assert run.hud.runes == ["sol"]
    run.next_floor()
    run_game.step_frame(FIXED_DT, [])
    assert run.ctx.biome_index == 2 and run.hud.runes == ["sol"]


def test_game_over_draws_seed_line(game):
    from solhvorf.config import COLORS
    from solhvorf.states.game_over import GameOverState
    state = GameOverState(game)
    game.stack.switch(state, summary={"seed": 20261221, "biome": "hraun", "biome_index": 1})
    assert state.seed_text() == "seed 20261221"
    surf = pygame.Surface(WINDOW)
    state.draw(surf, 0.0)
    bg = _rgb(COLORS["bg"])
    assert any(tuple(surf.get_at((x, y)))[:3] != bg for x in range(32, 140)
               for y in range(672, 690))


def test_smoke_bot_presses_esc_only_with_overlay():
    from solhvorf.smoke import SmokeBot
    esc = _key("escape")
    bot = SmokeBot(1)
    with_overlay = [e for i in range(2000) for e in bot.events(i, overlay=True)
                    if e.type == pygame.KEYDOWN]
    assert any(e.key == esc for e in with_overlay)


def test_smoke_closes_merchant_overlay(game):
    from solhvorf.states.merchant import MerchantState
    from solhvorf.states.run import RunState
    game.stack.switch(RunState(game), seed=WORLD["fallback_seed"])
    run = game.stack.top
    run._use_merchant()
    assert isinstance(game.stack.top, MerchantState)
    from solhvorf.smoke import SmokeBot
    bot = SmokeBot(WORLD["fallback_seed"])
    for i in range(2000):
        top = game.stack.top
        game.step_frame(FIXED_DT, bot.events(i, overlay=getattr(top, "is_overlay", False)))
        if game.stack.top is run:
            break
    assert game.stack.top is run


# ── M6-2: Boss-salurinn í leiknum ──────────────────────────────────
from solhvorf.config import BOSSES, FEEL, HALL_BARREL_S, SLOWMO, VIEW  # noqa: E402

BOSS_CFG = BOSSES["natttroll"]
INTRO_STEPS = round(BOSS_CFG["intro_ms"] / MS_PER_STEP)          # 192


def _tile_px(t):
    return Vector2((t[0] + 0.5) * TILE, (t[1] + 0.5) * TILE)


def _hall_tiles(run):
    floor = run.floor
    return [t for t in floor.boss_room.interior_tiles() if not floor.is_wall(*t)]


def _gate_tile(run):
    """Innra tile salarins næst hliðinu."""
    g = run.boss_gates[0].pos
    return min(_hall_tiles(run), key=lambda t: (_tile_px(t) - g).length_squared())


def _gate_axis(run):
    """(inni, úti, stefna inn) við hlið Boss-salar."""
    room = run.floor.boss_room
    (ax, ay), (bx, by) = run.boss_gates[0].tiles
    if ay == by:
        d = (0, 1) if room.contains_tile(ax, ay + 1) else (0, -1)
    else:
        d = (1, 0) if room.contains_tile(ax + 1, ay) else (-1, 0)
    return (ax + d[0], ay + d[1]), (ax - d[0], ay - d[1]), d


def _enter_hall(game, run, tile=None, steps=1):
    """Hliðið opnað (fjögur innsigli) og Sunna sett inn í salinn; bardaginn hefst."""
    run.ctx.seals = 4
    for g in run.boss_gates:
        g.open()
    run._gates_changed()
    _place(run, _tile_px(tile if tile is not None else _gate_tile(run)))
    run.player.iframes_ms = 1e9
    run.player.lantern.drain_mult = 0.0
    _steps(game, steps)
    return run.boss


def _run_stairs(run):
    from solhvorf.entities.props import Stairs
    return [p for p in run.props if isinstance(p, Stairs) and p.alive]


def _hall_barrels(run):
    hall = run.floor.boss_room
    return [b for b in run.barrels if b.alive and hall.contains_tile(*run.floor.tile_at(b.pos))]


def test_m6_no_stairs_and_no_boss_after_load(run_game):
    run = run_game.stack.top
    assert _run_stairs(run) == []
    assert run.boss is None and not run.ctx.boss_fight and run.ctx.bosses_defeated == []
    assert all(g.closed for g in run.boss_gates)


def test_m6_three_seals_gate_blocks_four_opens(run_game):
    run = run_game.stack.top
    rooms = run.floor.rooms_of_type("combat")
    for room in rooms[:3]:
        _clear_room(run_game, run, room)
    assert run.ctx.seals == 3
    gate = run.boss_gates[0]
    assert gate.closed and set(gate.tiles) <= run.floor.blocked
    # Sunna gengur beint á hliðið utan frá og kemst ekki inn.
    inside, outside, d = _gate_axis(run)
    _place(run, _tile_px(outside))
    key = {(0, 1): "s", (0, -1): "w", (1, 0): "d", (-1, 0): "a"}[d]
    run_game.step_frame(FIXED_DT, [kdown(key)])
    _steps(run_game, 60)
    run_game.step_frame(FIXED_DT, [kup(key)])
    assert not run.in_boss_hall() and run.boss is None
    _clear_room(run_game, run, rooms[3])
    assert run.ctx.seals == 4
    assert not gate.closed and not (set(gate.tiles) & run.floor.blocked)


def test_m6_entering_hall_starts_fight(run_game):
    from solhvorf.entities.bosses import Natttroll
    run = run_game.stack.top
    log = _record(run_game, "boss_started")
    boss = _enter_hall(run_game, run)
    assert isinstance(boss, Natttroll) and run.boss is boss
    assert run.ctx.boss_fight
    assert all(g.closed for g in run.boss_gates)
    assert set(run.boss_gates[0].tiles) <= run.floor.blocked
    assert log == [("boss_started", {"boss_id": "natttroll", "max_hp": 900,
                                     "thresholds": (540, 225)})]
    # Myndavélin læst við salinn (+1 tile af vegg) og salurinn miðjaður í sýninni.
    rect = run.hall_rect_px()
    assert run.camera.locked == rect
    assert run.camera.pos.x == pytest.approx(rect[0] + (rect[2] - VIEW[0]) / 2)
    assert run.camera.pos.y == pytest.approx(rect[1] + (rect[3] - VIEW[1]) / 2)
    cam = Vector2(run.camera.pos)
    # Bossinn er í intro í 3200 ms (192 skref), ósæranlegur, Sunna gengur um salinn.
    tiles = _hall_tiles(run)
    n = 0
    while boss.fsm.state == "intro" and n < 400:
        assert boss.take_damage(50) is False and boss.hp == 900
        if n % 40 == 0:
            _place(run, _tile_px(tiles[(n * 37) % len(tiles)]))
        run_game.step_frame(FIXED_DT, [])
        assert run.camera.pos == cam
        n += 1
    assert n == INTRO_STEPS
    assert boss.fsm.state == "idle"
    assert boss.take_damage(5) is True and boss.hp == 895


def test_m6_boss_spawn_pos_4_tiles_from_center_away_from_gate(run_game):
    run = run_game.stack.top
    boss = _enter_hall(run_game, run)
    hall = run.floor.boss_room
    center = Vector2(hall.center_px())
    gate = run.boss_gates[0].pos
    assert run.in_boss_hall(boss.pos)
    assert (boss.pos - center).length() == pytest.approx(4 * TILE)
    assert (boss.pos - gate).length() > (center - gate).length()


def _straight_line_outside_hall(floor, length=15):
    """(byrjun, endi) beinnar línu af `length` gólf-tiles utan Boss-salar."""
    hall = floor.boss_room

    def free(tx, ty):
        return (floor.is_floor_tile(tx, ty) and not floor.is_wall(tx, ty)
                and not hall.contains_tile(tx, ty))

    rooms = floor.rooms_of_type("combat") + [r for r in floor.rooms if r.type != "boss"]
    for room in rooms:
        for ty in range(room.y, room.y + room.h):
            for tx in range(room.x, room.x + room.w):
                if all(free(tx + k, ty) for k in range(length)):
                    return (tx, ty), (tx + length - 1, ty)
                if all(free(tx, ty + k) for k in range(length)):
                    return (tx, ty), (tx, ty + length - 1)
    for ty in range(floor.h):
        for tx in range(floor.w):
            if all(free(tx + k, ty) for k in range(length)):
                return (tx, ty), (tx + length - 1, ty)
            if all(free(tx, ty + k) for k in range(length)):
                return (tx, ty), (tx, ty + length - 1)
    return None


def test_m6_sight_covers_whole_hall_but_not_elsewhere(run_game):
    from solhvorf.world.fov import Fov
    run = run_game.stack.top
    floor = run.floor
    hall = floor.boss_room
    corners = [(hall.x, hall.y), (hall.x + hall.w - 1, hall.y + hall.h - 1)]
    _enter_hall(run_game, run, tile=corners[0])
    assert corners[0] in run.visible and corners[1] in run.visible
    assert all(t in run.visible for t in _hall_tiles(run))
    # Utan salarins: tile 14 tiles burt í beinni línu sést ekki (radíus fov_tiles).
    found = _straight_line_outside_hall(floor)
    assert found is not None
    start, end = found
    assert end in Fov.compute(floor, *start, 42)          # bein sjónlína er til staðar
    _place(run, _tile_px(start))
    _steps(run_game, 1)
    assert not run.in_boss_hall()
    assert end not in run.visible


def test_m6_intro_skip_only_after_seen(game):
    from solhvorf.states.run import RunState
    assert not game.meta.intro_seen("natttroll")
    assert game.save_data["meta"]["intros_seen"] == []
    game.stack.switch(RunState(game), seed=WORLD["fallback_seed"])
    run = game.stack.top
    boss = _enter_hall(game, run, steps=2)
    assert game.meta.intro_seen("natttroll")
    assert game.save_data["meta"]["intros_seen"] == ["natttroll"]
    log = _record(game, "dash_used")
    tap(game, "space")
    _steps(game, 2)
    assert boss.fsm.state == "intro"            # fyrsta sinn: ekki sleppt
    assert len(log) == 1                        # bilið gerði Dash
    # Nýtt run á sama game: bilið sleppir innkomunni og Sunna Dash-ar ekki.
    game.stack.switch(RunState(game), seed=WORLD["fallback_seed"])
    run = game.stack.top
    boss = _enter_hall(game, run, steps=2)
    assert boss.fsm.state == "intro"
    _steps(game, 40)
    log.clear()
    tap(game, "space")
    _steps(game, 2)
    assert boss.fsm.state != "intro"
    assert run.intro_time_ms() is None and not run.boss_card_visible()
    assert log == []
    assert run.player.state != "dash"


def _card_changes_pixels(run):
    a = pygame.Surface(WINDOW)
    run.draw(a, 1.0)
    run._draw_boss_card = lambda surf: None
    b = pygame.Surface(WINDOW)
    run.draw(b, 1.0)
    del run._draw_boss_card
    return any(a.get_at((x, y)) != b.get_at((x, y))
               for x in range(600, 681, 2) for y in range(285, 316, 2))


def test_m6_name_card_between_2200_and_3200_ms(run_game):
    run = run_game.stack.top
    _enter_hall(run_game, run)
    _steps(run_game, round(1000 / MS_PER_STEP))
    assert 950 < run.intro_time_ms() < 1050
    assert not run.boss_card_visible()
    assert not _card_changes_pixels(run)
    _steps(run_game, round(1700 / MS_PER_STEP))
    assert 2650 < run.intro_time_ms() < 2750
    assert run.boss_card_visible()
    assert _card_changes_pixels(run)
    _steps(run_game, round(700 / MS_PER_STEP))
    assert run.boss.fsm.state == "idle" and not run.boss_card_visible()


def test_m6_boss_bar_hud(game):
    from solhvorf.config import COLORS, UI
    hud, bus = _hud(game)
    bar = (400, 664, 480, 18)
    y = bar[1] + bar[3] // 2
    x75 = bar[0] + int(bar[2] * 0.75)

    def region_black(surf):
        return all(tuple(surf.get_at((x, yy)))[:3] == (0, 0, 0)
                   for x in range(bar[0], bar[0] + bar[2], 6) for yy in range(632, 682, 3))

    assert not hud.boss_bar_visible
    assert region_black(_hud_surface(hud))
    bus.emit("boss_started", boss_id="natttroll", max_hp=900, thresholds=(540, 225))
    bus.flush()
    assert hud.boss_bar_visible
    surf = _hud_surface(hud)
    heart, text = _rgb(COLORS["heart"]), _rgb(UI["text"])
    assert tuple(surf.get_at((x75, y)))[:3] == heart
    assert tuple(surf.get_at((bar[0] + int(bar[2] * 0.6), y)))[:3] == text      # 540 / 900
    assert tuple(surf.get_at((bar[0] + int(bar[2] * 0.25), y)))[:3] == text     # 225 / 900
    assert hud.boss_mark_xs() == [400 + 288, 400 + 120]
    # Nafnið fyrir ofan stikuna, miðjað um (640, 646).
    assert any(tuple(surf.get_at((x, yy)))[:3] == text
               for x in range(560, 721) for yy in range(636, 657))
    bus.emit("boss_hp", boss_id="natttroll", hp=450, max_hp=900)
    bus.flush()
    surf = _hud_surface(hud)
    assert tuple(surf.get_at((x75, y)))[:3] != heart
    assert tuple(surf.get_at((bar[0] + int(bar[2] * 0.4), y)))[:3] == heart
    bus.emit("boss_defeated", boss_id="natttroll", no_hit=False, oil_left=0)
    bus.flush()
    assert not hud.boss_bar_visible
    assert region_black(_hud_surface(hud))
    # reset í byrjun hæðar felur stikuna líka.
    bus.emit("boss_started", boss_id="natttroll", max_hp=900, thresholds=(540, 225))
    bus.flush()
    hud.reset(6, 6, 100.0, 0, 2, "Íshellar")
    assert not hud.boss_bar_visible


def test_m6_boss_bar_in_run(run_game):
    run = run_game.stack.top
    assert not run.hud.boss_bar_visible
    boss = _enter_hall(run_game, run)
    assert run.hud.boss_bar_visible and run.hud.boss_hp == 900
    boss.skip_intro()
    boss.take_damage(100)
    _steps(run_game, 1)
    assert run.hud.boss_hp == 800
    run.draw(run_game.screen, 1.0)


def test_m6_hall_barrel_every_30_s_if_none(run_game):
    run = run_game.stack.top
    assert HALL_BARREL_S["natttroll"] == 30
    period = round(HALL_BARREL_S["natttroll"] * 1000 / MS_PER_STEP)       # 1800
    _enter_hall(run_game, run)
    assert _hall_barrels(run) == []
    _steps(run_game, period - 6)
    assert _hall_barrels(run) == []
    _steps(run_game, 10)
    barrels = _hall_barrels(run)
    assert len(barrels) == 1
    center = Vector2(run.floor.boss_room.center_px())
    assert barrels[0].pos == center
    _steps(run_game, period + 60)                # meðan hún stendur kemur engin önnur
    assert _hall_barrels(run) == barrels
    barrels[0].interact(run.player)
    _steps(run_game, 1)
    assert _hall_barrels(run) == []
    _steps(run_game, period - 8)
    assert _hall_barrels(run) == []
    _steps(run_game, 10)
    assert len(_hall_barrels(run)) == 1


def _kill_boss_and_wait(game, run, boss, limit=600):
    """Drepur Bossinn og bíður þar til rúnavalið opnast (dauðafade búið)."""
    from solhvorf.states.rune_choice import RuneChoiceState
    boss.skip_intro()
    boss.take_damage(boss.hp)
    n = 0
    while not isinstance(game.stack.top, RuneChoiceState) and n < limit:
        game.step_frame(FIXED_DT, [])
        n += 1
    assert isinstance(game.stack.top, RuneChoiceState)
    return n


def test_m6_boss_death_opens_gate_stairs_and_rune_choice(run_game):
    from solhvorf.states.rune_choice import RuneChoiceState
    run = run_game.stack.top
    log = _record(run_game, "boss_defeated")
    boss = _enter_hall(run_game, run)
    assert BOSS_CFG["death_ms"] == 2500
    boss.skip_intro()
    boss.take_damage(boss.hp)
    assert boss.dead
    _steps(run_game, 1)
    assert [d["boss_id"] for _, d in log] == ["natttroll"]
    assert run.slowmo_scale == SLOWMO["boss_kill_scale"] == 0.3
    assert run.slowmo_ms > 0 and run.hit_stop_ms > 0
    assert run.ctx.boss_fight and all(g.closed for g in run.boss_gates)
    # Rauntími: hit stop (600) + slow motion (1200 ms á ×0.3) + afgangur dauðafade.
    hit = FEEL["Boss deyr"]["hit_stop_ms"]
    slow_ms = SLOWMO["boss_kill_ms"]
    real_ms = hit + slow_ms + (BOSS_CFG["death_ms"] - slow_ms * SLOWMO["boss_kill_scale"])
    expected = real_ms / MS_PER_STEP                                       # ≈ 236
    n = 1
    while not isinstance(run_game.stack.top, RuneChoiceState) and n < 600:
        if n < expected - 5:
            assert boss.alive and run.ctx.boss_fight
        run_game.step_frame(FIXED_DT, [])
        n += 1
    assert abs(n - expected) <= 5
    assert not boss.alive and not run.ctx.boss_fight
    assert not any(g.closed for g in run.boss_gates)
    assert not (set(run.boss_gates[0].tiles) & run.floor.blocked)
    assert run.camera.locked is None
    stairs = _run_stairs(run)
    assert len(stairs) == 1 and stairs[0].pos == Vector2(run.floor.boss_room.center_px())
    assert run.ctx.bosses_defeated == ["natttroll"]
    choice = run_game.stack.top
    assert isinstance(choice, RuneChoiceState)
    assert len(choice.offer) == 3 and len(choice.card_rects()) == 3
    assert not choice.can_skip
    tap(run_game, "escape")
    assert run_game.stack.top is choice
    rune = choice.offer[0]
    tap(run_game, "1")
    assert run_game.stack.top is run
    assert rune in run.ctx.runes


def test_m6_stairs_after_victory_lead_to_floor_2(run_game):
    from solhvorf.config import PLAYER
    from solhvorf.entities.bosses import BOSS_CLASSES
    run = run_game.stack.top
    boss = _enter_hall(run_game, run)
    _kill_boss_and_wait(run_game, run, boss)
    tap(run_game, "1")
    assert run_game.stack.top is run
    _steps(run_game, 20)
    stairs = _run_stairs(run)[0]
    _place(run, stairs.pos + Vector2(PLAYER["interact_radius"] - 4, 0))
    _steps(run_game, 1)
    run_game.step_frame(FIXED_DT, [kdown("e")])
    run_game.step_frame(FIXED_DT, [kup("e")])
    assert run.ctx.biome_index == 2
    assert all(g.closed for g in run.boss_gates)
    assert run.boss is None and not run.ctx.boss_fight
    # Allar hæðir hafa Boss-klasa: enginn stigi í salnum frá byrjun (M7-4).
    assert run.ctx.biome.boss in BOSS_CLASSES
    assert len(_run_stairs(run)) == 0


def test_m6_reentering_hall_after_victory_starts_nothing(run_game):
    run = run_game.stack.top
    boss = _enter_hall(run_game, run)
    _kill_boss_and_wait(run_game, run, boss)
    tap(run_game, "1")
    log = _record(run_game, "boss_started")
    inside, outside, _ = _gate_axis(run)
    _place(run, _tile_px(outside))
    _steps(run_game, 5)
    _place(run, _tile_px(inside))
    _steps(run_game, 5)
    _place(run, Vector2(run.floor.boss_room.center_px()) + Vector2(0, 40))
    _steps(run_game, 5)
    assert run.in_boss_hall()
    assert log == [] and run.boss is None and not run.ctx.boss_fight
    assert not any(g.closed for g in run.boss_gates)
    assert run.camera.locked is None


def test_m6_f10_jumps_to_hall_only_with_debug(run_game, monkeypatch):
    from solhvorf import config
    run = run_game.stack.top
    monkeypatch.setattr(config, "DEBUG", False)
    pos = Vector2(run.player.pos)
    tap(run_game, "f10")
    assert run.player.pos == pos and run.ctx.seals == 0 and run.boss is None
    monkeypatch.setattr(config, "DEBUG", True)
    tap(run_game, "f10")
    assert run.ctx.seals == 4
    assert run.in_boss_hall()
    assert run.floor.tile_at(run.player.pos) == _gate_tile(run)
    assert run.ctx.boss_fight and run.boss is not None
    assert all(g.closed for g in run.boss_gates)


def test_m6_f10_clears_active_fight(run_game, monkeypatch):
    from solhvorf import config
    run = run_game.stack.top
    room = run.floor.rooms_of_type("combat")[0]
    _enter(run, room)
    _steps(run_game, LOCK_STEPS + TELEGRAPH_STEPS + 2)
    assert run.director.active and _living(run)
    monkeypatch.setattr(config, "DEBUG", True)
    tap(run_game, "f10")
    assert not run.director.active
    assert not any(g.closed for g in _room_gates(run, room))
    assert run.ctx.boss_fight


def test_m6_f5_finishes_combat_room_first(run_game, monkeypatch):
    from solhvorf import config
    run = run_game.stack.top
    room = run.floor.rooms_of_type("combat")[0]
    _enter(run, room)
    _steps(run_game, LOCK_STEPS + TELEGRAPH_STEPS + 2)
    assert run.director.active and _living(run)
    monkeypatch.setattr(config, "DEBUG", True)
    tap(run_game, "f5")
    assert room.state == "cleared" and run.ctx.seals == 1
    assert not any(g.closed for g in _room_gates(run, room))
    assert run.floor.room_at(run.player.pos) is not room


def test_m6_f5_in_boss_fight_kills_boss_normally(run_game, monkeypatch):
    from solhvorf import config
    from solhvorf.states.rune_choice import RuneChoiceState
    run = run_game.stack.top
    boss = _enter_hall(run_game, run)
    monkeypatch.setattr(config, "DEBUG", True)
    tap(run_game, "f5")
    assert boss.dead and not run.in_boss_hall()
    for _ in range(400):
        if isinstance(run_game.stack.top, RuneChoiceState):
            break
        run.player.iframes_ms = 1e9
        run_game.step_frame(FIXED_DT, [])
    assert isinstance(run_game.stack.top, RuneChoiceState)
    assert run.ctx.bosses_defeated == ["natttroll"] and len(_run_stairs(run)) == 1


def test_m6_debug_info_shows_boss(run_game):
    run = run_game.stack.top
    _enter_hall(run_game, run, steps=2)
    lines = run.debug_info()
    assert any("Nátttröllið" in line and "900" in line and "phase 1" in line for line in lines)


def _smoke_trace(steps):
    from solhvorf.game import Game
    from solhvorf.states.run import RunState
    game = Game(headless=True)
    log = []
    emit = game.events.emit

    def rec(event, **data):
        log.append((event, data))
        return emit(event, **data)

    game.events.emit = rec
    assert game.run(smoke_steps=steps) == 0
    names = [type(s).__name__ for s in game.stack.states]
    run = next((s for s in reversed(game.stack.states) if isinstance(s, RunState)), None)
    if run is None:
        return log, names
    final = (names, run.ctx.kills, run.ctx.seals, run.ctx.biome_index,
             (round(run.player.pos.x, 3), round(run.player.pos.y, 3)))
    return log, final


def test_m6_smoke_6000_steps_covers_fights_and_is_deterministic():
    log, final = _smoke_trace(6000)
    assert any(e == "room_entered" and d["room_type"] == "combat" for e, d in log)
    assert any(e == "room_cleared" and d["seals"] >= 1 for e, d in log)
    assert any(e == "boss_started" for e, _ in log)          # botinn kemst í Boss-salinn
    log2, final2 = _smoke_trace(6000)
    assert final == final2
    assert [e for e, _ in log] == [e for e, _ in log2]


# ── M7-1: Íshellar í RunState ─────────────────────
ICE_IDS = {"nykur", "skoffin", "skotta", "draugur", "tilberi"}


def _floor2(run_game):
    run = run_game.stack.top
    run._do_next_floor()
    run_game.fx.clear()
    assert run.ctx.biome_index == 2
    return run


def test_m7_floor2_pool_is_complete(run_game):
    run = _floor2(run_game)
    pool = run.fight_pool()
    assert set(pool) == ICE_IDS
    assert pool == {"nykur": 3, "skoffin": 3, "skotta": 2, "draugur": 2, "tilberi": 1}


def test_m7_floor2_fight_spawns_only_pool(run_game):
    run = _floor2(run_game)
    seen = set()
    for room in run.floor.rooms_of_type("combat")[:2]:
        _enter(run, room)
        _steps(run_game, LOCK_STEPS + TELEGRAPH_STEPS + 2)
        d = run.director
        assert d.active and d.enemies
        seen |= {e.enemy_id for e in d.enemies}
        _clear_room(run_game, run, room)
    assert seen and seen <= ICE_IDS


def test_m7_floor2_elite_is_vatnanykur(run_game):
    run = _floor2(run_game)
    room = run.floor.rooms_of_type("elite")[0]
    _enter(run, room)
    _steps(run_game, LOCK_STEPS + 1 + TELEGRAPH_STEPS)
    elites = [e for e in run.director.enemies if e.elite]
    assert len(elites) == 1
    assert elites[0].enemy_id == "nykur" and elites[0].max_hp == 132
    assert all(e.enemy_id in ICE_IDS for e in run.director.enemies)


def test_m7_new_enemies_update_and_draw_600_frames(run_game):
    run = _floor2(run_game)
    room = run.floor.rooms_of_type("combat")[0]
    _place(run, _open_tile_near_center(run, room))
    run.player.iframes_ms = 1e9
    run.player.lantern.drain_mult = 0.0
    tiles = [t for t in room.interior_tiles()
             if run.floor.is_floor_tile(*t) and not run.floor.is_wall(*t)]
    rng = random.Random(7)
    for i in range(9):
        tx, ty = rng.choice(tiles)
        run.spawn_enemy(("nykur", "skoffin", "skotta")[i % 3],
                        ((tx + 0.5) * TILE, (ty + 0.5) * TILE), elite=(i == 0))
    run.add_zone("cold", Vector2(run.player.pos), 36, 4000, drain=6, slow=0.2)
    for i in range(600):
        if i % 150 == 10:
            run.player.lantern.gain(100, "test")
            run.player.flare_cooldown_ms = 0.0
            assert run.player.flare()
        run_game.step_frame(FIXED_DT, [])
        run.player.iframes_ms = 1e9
        if i % 20 == 0:
            run.draw(run_game.screen, 0.5)
    states = {e.fsm.state for e in run.enemies}
    assert states


def test_m7_zone_drains_and_slows_in_run(run_game):
    run = run_game.stack.top
    p = run.player
    p.lantern.drain_mult = 0.0
    run.add_zone("cold", Vector2(p.pos), 36, 4000, drain=6, slow=0.2)
    oil = p.lantern.oil
    _steps(run_game, 60)
    assert oil - p.lantern.oil == pytest.approx(6.0, abs=0.05)
    assert p.slow_mult == pytest.approx(0.8)
    _steps(run_game, 60 * 3 + 2)
    assert run.zones == []                          # 4000 ms


def test_m7_zones_cleared_on_new_floor(run_game):
    run = run_game.stack.top
    run.add_zone("cold", Vector2(run.player.pos), 36, 4000, drain=6, slow=0.2)
    assert run.zones
    run._do_next_floor()
    assert run.zones == []


def test_m7_zone_only_drawn_when_visible(run_game):
    run = run_game.stack.top
    near = run.add_zone("cold", Vector2(run.player.pos), 36, 4000)
    far = run.add_zone("cold", Vector2(-500, -500), 36, 4000)
    eff = run._effects()
    assert near in eff and far not in eff


def test_m7_f10_updates_hud_seals(run_game, monkeypatch):
    from solhvorf import config
    run = run_game.stack.top
    _steps(run_game, 1)
    assert run.hud.seals_text() == "Innsigli 0 / 4"
    monkeypatch.setattr(config, "DEBUG", True)
    tap(run_game, "f10")
    assert run.ctx.seals == 4
    assert run.hud.seals == 4
    assert run.hud.seals_text() is None             # innsiglalínan hverfur eins og við 4 / 4



# ── M7-2: Grýluhellir í RunState ──────────────────
CAVE_IDS = {"stufur", "hurdaskellir", "ketkrokur", "skoffin", "skotta", "utilegumadur"}


def _floor3(run_game):
    run = run_game.stack.top
    run._do_next_floor()
    run._do_next_floor()
    run_game.fx.clear()
    assert run.ctx.biome_index == 3
    return run


def test_m7_2_fight_pool_is_config_pool_on_all_floors(run_game):
    from solhvorf.config import WAVES as _WAVES
    run = run_game.stack.top
    for index in (1, 2, 3):
        if index > 1:
            run._do_next_floor()
        assert run.ctx.biome_index == index
        assert run.fight_pool() == _WAVES["pools"][index]
    assert set(run.fight_pool()) == CAVE_IDS


def test_m7_2_floor3_fight_spawns_pool_and_stufar_in_threes(run_game):
    run = _floor3(run_game)
    spawned = []
    orig = run.spawn_enemy

    def rec(enemy_id, pos, elite=False):
        spawned.append(enemy_id)
        return orig(enemy_id, pos, elite=elite)

    run.spawn_enemy = rec
    for room in run.floor.rooms_of_type("combat"):
        before = len(spawned)
        _clear_room(run_game, run, room)
        ids = spawned[before:]
        assert ids and set(ids) <= CAVE_IDS
        assert ids.count("stufur") % 3 == 0
    assert "stufur" in spawned


def test_m7_2_floor3_elite_is_leppaludi(run_game):
    run = _floor3(run_game)
    room = run.floor.rooms_of_type("elite")[0]
    _enter(run, room)
    _steps(run_game, LOCK_STEPS + 1 + TELEGRAPH_STEPS)
    elites = [e for e in run.director.enemies if e.elite]
    assert len(elites) == 1
    e = elites[0]
    assert e.enemy_id == "hurdaskellir" and e.sprite == "leppaludi" and e.max_hp == 242
    assert all(x.enemy_id in CAVE_IDS for x in run.director.enemies)


def test_m7_2_new_enemies_update_and_draw_600_frames(run_game):
    run = _floor3(run_game)
    room = run.floor.rooms_of_type("combat")[0]
    _place(run, _open_tile_near_center(run, room))
    run.player.lantern.drain_mult = 0.0
    tiles = [t for t in room.interior_tiles()
             if run.floor.is_floor_tile(*t) and not run.floor.is_wall(*t)]
    rng = random.Random(11)
    ids = ("stufur", "stufur", "stufur", "hurdaskellir", "ketkrokur", "kertasnikir",
           "ketkrokur", "hurdaskellir", "kertasnikir")
    for i, enemy_id in enumerate(ids):
        tx, ty = rng.choice(tiles)
        run.spawn_enemy(enemy_id, ((tx + 0.5) * TILE, (ty + 0.5) * TILE), elite=(i == 3))
    for b in run.braziers[:2]:
        b.ignite()
    states = set()
    for i in range(600):
        run_game.step_frame(FIXED_DT, [])
        if i % 20 == 0:
            run.draw(run_game.screen, 0.5)
        states |= {(e.enemy_id, e.fsm.state) for e in run.enemies}
    assert {s for _, s in states} - {"idle"}


# ── M7-3: Jólakötturinn í sal 2. hæðar ────────────
CAT_CFG = BOSSES["jolakottur"]


def _cat_fight(run_game, steps=1):
    run = _floor2(run_game)
    assert _run_stairs(run) == []                   # enginn stigi í salnum frá byrjun
    boss = _enter_hall(run_game, run, steps=steps)
    return run, boss


def _ambient(run):
    run._collect_lights()
    return run.lightmap.ambient


def test_m7_3_floor2_fight_starts_with_jolakottur(run_game):
    from solhvorf.entities.bosses import Jolakottur
    log = _record(run_game, "boss_started")
    run, boss = _cat_fight(run_game)
    assert isinstance(boss, Jolakottur) and run.boss is boss and run.ctx.boss_fight
    assert all(g.closed for g in run.boss_gates)
    assert run.camera.locked == run.hall_rect_px()
    assert log == [("boss_started", {"boss_id": "jolakottur", "max_hp": 1250,
                                     "thresholds": (750, 312)})]
    assert _run_stairs(run) == []
    _steps(run_game, 300)
    assert _run_stairs(run) == [] and boss.alive


def test_m7_3_name_card_text_and_timing(run_game, monkeypatch):
    from solhvorf import strings
    from solhvorf.states import run as run_mod
    run, boss = _cat_fight(run_game)
    _steps(run_game, round(2500 / MS_PER_STEP))
    assert 2450 < run.intro_time_ms() < 2550
    assert not run.boss_card_visible() and not _card_changes_pixels(run)
    _steps(run_game, round(200 / MS_PER_STEP))
    assert 2650 < run.intro_time_ms() < 2750
    assert run.boss_card_visible() and _card_changes_pixels(run)
    texts = []
    orig = run_mod.draw_text

    def rec(surf, assets, text, *a, **kw):
        texts.append(text)
        return orig(surf, assets, text, *a, **kw)

    monkeypatch.setattr(run_mod, "draw_text", rec)
    run._draw_boss_card(pygame.Surface(WINDOW))
    assert texts == [strings.ENEMY_NAMES["jolakottur"], strings.BOSS_LINES["jolakottur"]]
    assert texts == ["Jólakötturinn", "Þú ert ekki í nýrri flík."]
    monkeypatch.setattr(run_mod, "draw_text", orig)
    _steps(run_game, round(950 / MS_PER_STEP))
    assert boss.fsm.state == "idle" and not run.boss_card_visible()


def test_m7_3_natttroll_card_still_2200_to_3200(run_game):
    run = run_game.stack.top
    _enter_hall(run_game, run)
    _steps(run_game, round(2100 / MS_PER_STEP))
    assert not run.boss_card_visible()
    _steps(run_game, round(200 / MS_PER_STEP))
    assert run.boss_card_visible()
    _steps(run_game, round(850 / MS_PER_STEP))
    assert run.boss_card_visible()
    _steps(run_game, round(100 / MS_PER_STEP))
    assert not run.boss_card_visible() and run.boss.fsm.state == "idle"


def test_m7_3_ambient_halved_during_cat_fight(run_game):
    run = _floor2(run_game)
    full = tuple(run.ctx.biome.ambient[:3])
    assert _ambient(run) == full
    boss = _enter_hall(run_game, run, steps=1)
    half = tuple(c / 2 for c in full)
    mid = _ambient(run)
    assert all(h - 1 <= m <= f for m, h, f in zip(mid, half, full))
    _steps(run_game, round(400 / MS_PER_STEP))
    quarter = _ambient(run)
    assert all(abs(q - 0.75 * f) <= 1.5 for q, f in zip(quarter, full))
    _steps(run_game, round(400 / MS_PER_STEP))
    assert all(abs(a - h) <= 1 for a, h in zip(_ambient(run), half))
    boss.skip_intro()
    _steps(run_game, 120)
    assert all(abs(a - h) <= 1 for a, h in zip(_ambient(run), half))
    _kill_boss_and_wait(run_game, run, boss)
    assert _ambient(run) == full
    tap(run_game, "1")
    _steps(run_game, 5)
    assert _ambient(run) == full


def test_m7_3_natttroll_hall_not_dark(run_game):
    run = run_game.stack.top
    full = tuple(run.ctx.biome.ambient[:3])
    boss = _enter_hall(run_game, run)
    _steps(run_game, round(1000 / MS_PER_STEP))
    assert _ambient(run) == full
    boss.skip_intro()
    _steps(run_game, 30)
    assert _ambient(run) == full


def test_m7_3_cat_fight_1200_frames_with_flares_and_braziers(run_game):
    from solhvorf.states.rune_choice import RuneChoiceState
    run, boss = _cat_fight(run_game)
    run.player.iframes_ms = 0.0
    hall = run.floor.boss_room
    braziers = [b for b in run.braziers if hall.contains_tile(*run.floor.tile_at(b.pos))]
    assert len(braziers) == 4
    for b in braziers[:2]:
        b.ignite()
    patterns = set()
    for i in range(1200):
        if game_top_is(run_game, run):
            if i % 150 == 10:
                run.player.lantern.gain(100, "test")
                run.player.flare_cooldown_ms = 0.0
                run.player.flare()
            if i % 400 == 200:
                for b in braziers:
                    b.ignite()
            if run.player.hp <= 2 and not run.player.dead:
                run.player.heal(run.player.max_hp)
        run_game.step_frame(FIXED_DT, [])
        if boss.pattern:
            patterns.add(boss.pattern)
        if i % 20 == 0:
            run_game.stack.top.draw(run_game.screen, 0.5)
    assert patterns
    assert game_top_is(run_game, run) and not run.player.dead and boss.alive
    run.player.iframes_ms = 1e9
    _kill_boss_and_wait(run_game, run, boss)
    choice = run_game.stack.top
    assert isinstance(choice, RuneChoiceState) and len(choice.offer) == 3
    assert len(_run_stairs(run)) == 1
    assert run.ctx.bosses_defeated == ["jolakottur"]


def game_top_is(game, state):
    return game.stack.top is state


# ── M7-4: Grýla í sal 3. hæðar ────────────────────
GRYLA_CFG = BOSSES["gryla"]


def _floor3(run_game):
    run = _floor2(run_game)
    run._do_next_floor()
    run_game.fx.clear()
    assert run.ctx.biome_index == 3
    return run


def _gryla_fight(run_game, steps=1):
    run = _floor3(run_game)
    boss = _enter_hall(run_game, run, steps=steps)
    return run, boss


def _darkness_now(run_game, run, boss):
    """hp í phase 3: transition (2000 ms) og viðvörun (1000 ms) → Myrkrið."""
    boss.skip_intro()
    boss.hp = 577
    # Hit stop á phase-skiptunum (FEEL) frystir leikjahlutann í nokkra ramma.
    game_ms = GRYLA_CFG["transition_ms"] + GRYLA_CFG["patterns"]["darkness"]["tele"]
    n = 0
    while not boss.shielded and n < 400:
        _steps(run_game, 1)
        n += 1
    assert boss.shielded
    assert round(game_ms / MS_PER_STEP) <= n <= round(game_ms / MS_PER_STEP) + 40


def test_m7_4_no_stairs_on_any_floor_and_dim_reset(run_game):
    run = run_game.stack.top
    assert _run_stairs(run) == []
    run.player.lantern.dim = 0.5
    run._do_next_floor()
    assert run.ctx.biome_index == 2 and _run_stairs(run) == []
    assert run.player.lantern.dim == 1.0
    run.player.lantern.dim = 0.5
    run._do_next_floor()
    assert run.ctx.biome_index == 3 and _run_stairs(run) == []
    assert run.player.lantern.dim == 1.0
    run.player.lantern.dim = 0.5
    run.load_floor()
    assert run.player.lantern.dim == 1.0 and _run_stairs(run) == []
    assert len(run.hall_braziers()) == 4
    assert not any(b.lit for b in run.braziers)     # Grýluhellir: ekkert logar í byrjun


def test_m7_4_floor3_fight_starts_with_gryla(run_game):
    from solhvorf.entities.bosses import Gryla
    log = _record(run_game, "boss_started")
    run, boss = _gryla_fight(run_game)
    assert isinstance(boss, Gryla) and run.boss is boss and run.ctx.boss_fight
    assert all(g.closed for g in run.boss_gates)
    assert run.camera.locked == run.hall_rect_px()
    assert log == [("boss_started", {"boss_id": "gryla", "max_hp": 1750,
                                     "thresholds": (1155, 577)})]
    assert _run_stairs(run) == []


def test_m7_4_name_card_3500_to_4500(run_game, monkeypatch):
    from solhvorf import strings
    from solhvorf.states import run as run_mod
    run, boss = _gryla_fight(run_game)
    _steps(run_game, round(3400 / MS_PER_STEP))
    assert not run.boss_card_visible()
    _steps(run_game, round(200 / MS_PER_STEP))
    assert 3550 < run.intro_time_ms() < 3650
    assert run.boss_card_visible() and _card_changes_pixels(run)
    texts = []
    orig = run_mod.draw_text

    def rec(surf, assets, text, *a, **kw):
        texts.append(text)
        return orig(surf, assets, text, *a, **kw)

    monkeypatch.setattr(run_mod, "draw_text", rec)
    run._draw_boss_card(pygame.Surface(WINDOW))
    assert texts == ["Grýla", "Ég finn mannaþef í helli mínum."]
    assert texts[1] == strings.BOSS_LINES["gryla"]
    monkeypatch.setattr(run_mod, "draw_text", orig)
    _steps(run_game, round(850 / MS_PER_STEP))
    assert run.boss_card_visible()
    _steps(run_game, round(100 / MS_PER_STEP))
    assert boss.fsm.state == "idle" and not run.boss_card_visible()


def test_m7_4_hall_barrel_every_20_s(run_game):
    assert HALL_BARREL_S["gryla"] == 20
    period = round(HALL_BARREL_S["gryla"] * 1000 / MS_PER_STEP)          # 1200
    run, boss = _gryla_fight(run_game)
    boss.skip_intro()
    boss.hp = 1750
    assert _hall_barrels(run) == []
    _steps(run_game, period - round(1000 / MS_PER_STEP))               # 19 s
    assert _hall_barrels(run) == []
    _steps(run_game, round(1000 / MS_PER_STEP) + 5)
    barrels = _hall_barrels(run)
    assert len(barrels) == 1 and barrels[0].pos == Vector2(run.floor.boss_room.center_px())


def test_m7_4_hud_fixed_darkness_banner(run_game):
    from solhvorf.config import COLORS
    run = run_game.stack.top
    hud = run.hud
    bus = run_game.events
    yellow = _rgb(COLORS["focus"])

    def banner_yellow():
        surf = _hud_surface(hud)
        return any(tuple(surf.get_at((x, y)))[:3] == yellow
                   for x in range(380, 900) for y in range(80, 113))

    assert not banner_yellow()
    bus.emit("darkness_changed", active=True, lit=2, total=4)
    bus.flush()
    assert hud.darkness_text() == "Kveiktu á eldstæðunum!  2 / 4"
    assert banner_yellow()
    hud.banner("Innsigli brotið.")                  # venjulegur borði víkur fyrir fasta
    assert hud.darkness_text() is not None
    _steps(run_game, round(3000 / MS_PER_STEP))
    assert banner_yellow() and hud.darkness_text() == "Kveiktu á eldstæðunum!  2 / 4"
    bus.emit("darkness_changed", active=False, lit=4, total=4)
    bus.flush()
    assert hud.darkness_text() is None and not banner_yellow()
    bus.emit("darkness_changed", active=True, lit=0, total=4)
    bus.flush()
    hud.reset(6, 6, 100.0, 0, 3, "Grýluhellir")
    assert hud.darkness_text() is None


def test_m7_4_full_fight_daze_atgeir_24_then_victory(run_game):
    from solhvorf.states.victory import VictoryState
    from solhvorf.states.rune_choice import RuneChoiceState
    run, boss = _gryla_fight(run_game)
    log = _record(run_game, "darkness_changed")
    _darkness_now(run_game, run, boss)
    hall = run.hall_braziers()
    assert len(hall) == 4 and not any(b.lit for b in hall)
    assert run.player.lantern.dim == 0.5
    assert run.hud.darkness_text() is not None
    for b in hall:
        b.ignite()
    _steps(run_game, 1)
    assert boss.fsm.state == "dazed" and not boss.shielded
    assert run.player.lantern.dim == 1.0 and run.hud.darkness_text() is None
    assert [d["active"] for _, d in log][-1] is False
    # Sveifla Atgeirs (12) gerir 24 á vankaða Grýlu.
    _steps(run_game, 10)
    run.player.weapon.stat = lambda name, base=0.0: 0.0 if name == "crit_chance" else base
    _place(run, boss.pos + Vector2(-20, 0))
    _steps(run_game, 1)
    hp = boss.hp
    run_game.step_frame(FIXED_DT, [_mouse(pygame.MOUSEBUTTONDOWN, 1, _screen_of(run, boss.pos))])
    run_game.step_frame(FIXED_DT, [_mouse(pygame.MOUSEBUTTONUP, 1, _screen_of(run, boss.pos))])
    assert hp - boss.hp == 24
    # Dauði: ekkert rúnaval, enginn stigi, runið endar á sigurskjánum.
    boss.take_damage(boss.hp)
    assert boss.dead
    seen = []
    n = 0
    while not isinstance(run_game.stack.top, VictoryState) and n < 600:
        run_game.step_frame(FIXED_DT, [])
        seen.append(type(run_game.stack.top))
        n += 1
    assert isinstance(run_game.stack.top, VictoryState)
    assert RuneChoiceState not in seen
    assert run.ctx.bosses_defeated == ["gryla"]
    assert _run_stairs(run) == []
    assert run.player.lantern.dim == 1.0
    # Dauðafade (death_ms) var búið áður en runið endaði.
    assert n * MS_PER_STEP >= GRYLA_CFG["death_ms"] * SLOWMO["boss_kill_scale"]


def test_m7_4_sons_vanish_when_gryla_dies(run_game):
    run, boss = _gryla_fight(run_game)
    boss.skip_intro()
    s1 = run.spawn_enemy("kertasnikir", boss.pos + Vector2(30, 0))
    s2 = run.spawn_enemy("kertasnikir", boss.pos + Vector2(-30, 0))
    _steps(run_game, 2)
    assert s1 in run.enemies and s2 in run.enemies
    pickups = len(run.pickups)
    boss.take_damage(boss.hp)
    _steps(run_game, 1)
    assert not s1.alive and not s2.alive
    assert s1 not in run.enemies and s2 not in run.enemies
    assert all(p.kind == "silver" for p in run.pickups[pickups:])


def test_m7_4_fight_1500_frames_with_kertasnikir(run_game):
    run, boss = _gryla_fight(run_game)
    boss.skip_intro()
    boss.hp = 1000                                      # phase 2: Stapp og synirnir
    run.player.iframes_ms = 0.0
    hall = run.hall_braziers()
    patterns = set()
    for i in range(1500):
        if game_top_is(run_game, run):
            if i == 700:
                boss.hp = min(boss.hp, 577)              # phase 3: Myrkrið
            if i % 300 == 150:
                run.player.lantern.gain(100, "test")
                for b in hall[:2]:
                    b.ignite()
        run_game.step_frame(FIXED_DT, [])
        if boss.pattern:
            patterns.add(boss.pattern)
        if i % 20 == 0:
            run_game.stack.top.draw(run_game.screen, 0.5)
    assert {"sack", "ladles"} & patterns
    assert boss.phase == 3 and boss.darkness_started


# ── M7-5: sigur og heilt run ──────────────────────
def test_m7_5_run_enter_biome_index(game):
    from solhvorf.states.run import RunState
    run = RunState(game)
    game.stack.switch(run, seed=WORLD["fallback_seed"], biome_index=2)
    assert run.ctx.biome_index == 2 and run.floor.biome == 2
    assert run.ctx.biome.id == "is"
    run2 = RunState(game)
    game.stack.switch(run2, seed=WORLD["fallback_seed"])
    assert run2.ctx.biome_index == 1 and run2.floor.biome == 1


def test_m7_5_gryla_death_goes_to_victory(run_game):
    from solhvorf.config import SILVER
    from solhvorf.states.victory import VictoryState
    run, boss = _gryla_fight(run_game)
    run.ctx.silver = 77
    log = _record(run_game, "run_ended")
    boss.skip_intro()
    _steps(run_game, 2)
    boss.die()
    assert boss.dead
    n = 0
    while not isinstance(run_game.stack.top, VictoryState) and n < 600:
        run_game.step_frame(FIXED_DT, [])
        n += 1
    top = run_game.stack.top
    assert isinstance(top, VictoryState)
    assert n * MS_PER_STEP >= GRYLA_CFG["death_ms"] * SLOWMO["boss_kill_scale"]
    assert top.summary["result"] == "victory"
    assert top.summary["seed"] == run.ctx.seed and top.summary["biome_index"] == 3
    _steps(run_game, 30)
    assert len(log) == 1
    data = log[0][1]
    assert data["result"] == "victory" and data["biome"] == 3
    assert data["silver"] == int(77 * SILVER["kept_on_victory"]) + 50 == 127
    assert data["time_s"] == top.summary["time_s"]


def _victory_summary(**kw):
    s = dict(result="victory", biome_index=3, biome="hellir", killed_by=None)
    s.update(kw)
    return _summary(**s)


@pytest.fixture
def victory_game(game):
    from solhvorf.states.victory import VictoryState
    game.stack.switch(VictoryState(game), summary=_victory_summary())
    return game


def _near(c, ref, tol=3):
    ref = pygame.Color(ref)
    return all(abs(a - b) <= tol for a, b in zip(tuple(c)[:3], tuple(ref)[:3]))


def test_m7_5_victory_texts_sky_and_draw(victory_game):
    from solhvorf import strings
    from solhvorf.config import COLORS
    from solhvorf.states.victory import SUNRISE_MS
    v = victory_game.stack.top
    assert v.title_text() == strings.VICTORY["title"] == "SÓLIN KEMUR UPP"
    assert v.cause_text() == strings.VICTORY["cause"] == "Grýla er fallin."
    assert v.silver_text() == "+181 silfur lagt inn"          # int(131 × 1.0) + 50
    assert v.seed_text() == "seed 42"
    assert dict(v.stat_rows())["Hæð"] == "3. hæð · Grýluhellir"
    surf = pygame.Surface(WINDOW)
    v.draw(surf, 0.5)
    assert tuple(surf.get_at((0, 0)))[:3] == _rgb(COLORS["bg"])
    assert tuple(surf.get_at((WINDOW[0] - 1, 0)))[:3] == _rgb(COLORS["bg"])
    for _ in range(300):
        victory_game.step_frame(FIXED_DT, [])
    assert v.elapsed_ms >= SUNRISE_MS
    v.draw(surf, 0.5)
    assert _near(surf.get_at((0, 0)), "#FFD166")
    assert _near(surf.get_at((WINDOW[0] - 1, 0)), "#FFD166")


def test_m7_5_victory_sky_after_exactly_4000_ms(victory_game):
    from solhvorf.config import COLORS
    v = victory_game.stack.top
    surf = pygame.Surface(WINDOW)
    _steps(victory_game, round(2000 / MS_PER_STEP))
    v.draw(surf, 0.5)
    mid = surf.get_at((0, 0))
    assert not _near(mid, COLORS["bg"]) and not _near(mid, "#FFD166")
    _steps(victory_game, round(2000 / MS_PER_STEP))
    v.draw(surf, 0.5)
    assert _near(surf.get_at((0, 0)), "#FFD166")


def test_m7_5_victory_sun_rises_above_mountain(victory_game):
    from solhvorf.states.victory import SUN_RADIUS, sun_center
    v = victory_game.stack.top
    x0, y0 = sun_center(0.0)
    x1, y1 = sun_center(1.0)
    assert y1 < y0
    sun = _rgb("#FFF1B8")
    surf = pygame.Surface(WINDOW)
    v.draw(surf, 0.5)
    assert tuple(surf.get_at((x0, y0 - SUN_RADIUS // 2)))[:3] != sun   # bak við fjallið
    _steps(victory_game, 240)
    v.draw(surf, 0.5)
    assert tuple(surf.get_at((x1, y1)))[:3] == sun                      # yfir fjallinu


def test_m7_5_victory_seed_and_silver_drawn(victory_game, monkeypatch):
    v = victory_game.stack.top
    a = pygame.Surface(WINDOW)
    v.draw(a, 0.5)
    monkeypatch.setattr(v, "seed_text", lambda: "")
    monkeypatch.setattr(v, "silver_text", lambda: "")
    b = pygame.Surface(WINDOW)
    v.draw(b, 0.5)
    seed_box = [(x, y) for x in range(32, 140) for y in range(672, 689)]
    silver_box = [(x, y) for x in range(520, 760) for y in range(528, 553)]
    assert any(a.get_at(p) != b.get_at(p) for p in seed_box)
    assert any(a.get_at(p) != b.get_at(p) for p in silver_box)


def test_m7_5_victory_run_ended_once(game):
    from solhvorf.states.victory import VictoryState
    log = _record(game, "run_ended")
    v = VictoryState(game)
    game.stack.switch(v, summary=_victory_summary(silver=10))
    v.enter(summary=_victory_summary(silver=10))
    _steps(game, 5)
    assert len(log) == 1
    assert log[0][1] == {"result": "victory", "time_s": 125.0, "silver": 60, "biome": 3}


def test_m7_5_victory_enter_starts_run_on_floor_1(victory_game):
    from solhvorf.states.hub import HubState
    from solhvorf.states.run import RunState
    tap(victory_game, KEYS["confirm"][0])
    assert isinstance(victory_game.stack.top, HubState)        # M8-3: „Í baðstofuna“
    top = _hub_out(victory_game)
    assert isinstance(top, RunState) and len(victory_game.stack) == 1
    assert top.ctx.biome_index == 1
    assert 1 <= top.seed <= 2 ** 31 - 1


def test_m7_5_victory_d_and_enter_goes_to_menu(victory_game):
    from solhvorf.states.main_menu import MainMenuState
    tap(victory_game, KEYS["move_right"][0])
    tap(victory_game, KEYS["confirm"][0])
    assert isinstance(victory_game.stack.top, MainMenuState)


def test_m7_5_start_run_normal_and_smoke(game):
    from solhvorf.states.run import RunState
    game.start_run()
    top = game.stack.top
    assert isinstance(top, RunState) and top.ctx.biome_index == 1
    assert 1 <= top.seed <= 2 ** 31 - 1
    game.start_run()
    assert game.stack.top.ctx.biome_index == 1 and len(game.stack) == 1
    game.smoke = True
    floors = []
    for _ in range(4):
        game.start_run()
        top = game.stack.top
        assert top.seed == WORLD["fallback_seed"]
        floors.append(top.ctx.biome_index)
    assert floors == [1, 2, 3, 1]


def test_m7_5_menu_play_uses_open_hub(menu_game, monkeypatch):
    # M8-3: „Byrja“ fer í baðstofuna (game.open_hub); runið byrjar við dyrnar.
    calls = []
    monkeypatch.setattr(menu_game, "open_hub", lambda *a, **k: calls.append((a, k)))
    monkeypatch.setattr(menu_game, "start_run", lambda *a, **k: calls.append(("run", k)))
    tap(menu_game, KEYS["confirm"][0])
    assert calls == [((), {})]


def test_m7_5_game_over_hub_uses_open_hub(over_game, monkeypatch):
    calls = []
    monkeypatch.setattr(over_game, "open_hub", lambda *a, **k: calls.append((a, k)))
    monkeypatch.setattr(over_game, "start_run", lambda *a, **k: calls.append(("run", k)))
    tap(over_game, KEYS["confirm"][0])
    assert calls == [((), {})]


def test_m7_5_boss_bar_title_with_phase(run_game, monkeypatch):
    run = run_game.stack.top
    hud = run.hud
    bus = run_game.events
    bus.emit("boss_started", boss_id="natttroll", max_hp=900, thresholds=(450,))
    bus.flush()
    assert hud.boss_title() == "NÁTTTRÖLLIÐ · 1. fasi"
    bus.emit("boss_phase", boss_id="natttroll", phase=2)
    bus.flush()
    assert hud.boss_title() == "NÁTTTRÖLLIÐ · 2. fasi"
    bus.emit("boss_started", boss_id="gryla", max_hp=2200, thresholds=(1500, 700))
    bus.flush()
    assert hud.boss_title() == "GRÝLA · 1. fasi"
    bus.emit("boss_phase", boss_id="gryla", phase=3)
    bus.flush()
    assert hud.boss_title() == "GRÝLA · 3. fasi: Myrkrið"
    drawn = []
    orig = hud._blit_text

    def spy(surf, text, *a, **k):
        drawn.append(text)
        return orig(surf, text, *a, **k)

    monkeypatch.setattr(hud, "_blit_text", spy)
    _hud_surface(hud)
    assert "GRÝLA · 3. fasi: Myrkrið" in drawn
    bus.emit("boss_defeated", boss_id="gryla")
    bus.flush()
    assert hud.boss_title() is None


def test_m7_5_boss_room_color_is_heart():
    from solhvorf.config import COLORS
    from solhvorf.ui.layout import ROOM_COLORS
    assert ROOM_COLORS["boss"].upper() == COLORS["heart"].upper() == "#D8413A"
    assert COLORS["danger"].upper() not in {c.upper() for c in ROOM_COLORS.values()}


def test_m7_5_f5_uses_stairs_if_present(run_game, monkeypatch):
    from solhvorf import config
    from solhvorf.entities.props import Stairs
    run = run_game.stack.top
    monkeypatch.setattr(config, "DEBUG", True)
    stairs = Stairs(run.floor.start_room.center_px(), on_use=run.next_floor)
    run.props.append(stairs)
    run.entities.append(stairs)
    tap(run_game, "f5")
    assert run.ctx.biome_index == 2
    # Enginn stigi á nýju hæðinni: F5 færir aftur í næsta herbergi.
    start = run.floor.start_room
    rooms = sorted(run.floor.rooms, key=lambda r: r.index)
    expected = rooms[(rooms.index(start) + 1) % len(rooms)]
    run.player.iframes_ms = 1e9
    run.debug_skip_room()
    assert run.floor.room_at(run.player.pos) is expected and run.ctx.biome_index == 2


def test_m7_5_debug_skip_room_uses_stairs_after_boss(run_game):
    run = run_game.stack.top
    boss = _enter_hall(run_game, run, steps=2)
    boss.skip_intro()
    _steps(run_game, 2)
    boss.die()
    for _ in range(600):
        if _run_stairs(run):
            break
        run_game.step_frame(FIXED_DT, [])
    assert _run_stairs(run)
    while run_game.stack.top is not run:
        run_game.stack.pop()                       # rúnavalið lokað
    run.debug_skip_room()
    run_game.step_frame(FIXED_DT, [])
    assert run.ctx.biome_index == 2


def test_m7_5_smoke_20000_covers_all_bosses_victory_and_death():
    # M8-4: smoke-stýringin tryggir þekjuna með gerð sinni (Boss-hamur í oddatöluruni,
    # könnunarhamur í sléttum), ekki með heppinni slóð botsins.
    from solhvorf.game import Game
    game = Game(headless=True)
    log = []
    emit = game.events.emit

    def rec(event, **data):
        log.append((event, data))
        return emit(event, **data)

    game.events.emit = rec
    assert game.run(smoke_steps=20000) == 0
    started = {d["boss_id"] for e, d in log if e == "boss_started"}
    assert {"natttroll", "jolakottur", "gryla"} <= started
    results = [d["result"] for e, d in log if e == "run_ended"]
    assert "victory" in results and "death" in results
    defeated = {d["boss_id"] for e, d in log if e == "boss_defeated"}
    assert {"natttroll", "jolakottur", "gryla"} <= defeated
    stats = game.smoke_stats
    assert stats["hub_visits"] >= 1
    assert any(e == "room_cleared" for e, _ in log) and stats["rooms_cleared"] >= 1
    assert stats["mode_runs"]["boss"] >= 1 and stats["mode_runs"]["explore"] >= 1


# ── M8-1: vistun og meta progression í Game og RunState ─────────
import json  # noqa: E402
import os  # noqa: E402

from solhvorf.config import PLAYER, SILVER  # noqa: E402


def _m8_game(path=None, garments=None, silver=None):
    from solhvorf.game import Game
    game = Game(headless=True) if path is None else Game(headless=True, save_path=path)
    if garments:
        game.save_data["meta"]["garments"].update(garments)
    if silver is not None:
        game.meta.silver = silver
    return game


def _m8_start(game):
    from solhvorf.states.run import RunState
    game.stack.switch(RunState(game), seed=WORLD["fallback_seed"])
    return game.stack.top


def _m8_die(game, run, limit=400):
    from solhvorf.states.game_over import GameOverState
    run.player.iframes_ms = 0
    run.player.take_damage(1000)
    assert run.player.dead
    n = 0
    while not isinstance(game.stack.top, GameOverState) and n < limit:
        game.step_frame(FIXED_DT, [])
        n += 1
    assert isinstance(game.stack.top, GameOverState)
    _steps(game, 3)
    return game.stack.top


def _disk(path):
    return json.loads(path.read_text(encoding="utf-8"))


def test_m8_headless_game_is_memory_only(tmp_path, monkeypatch):
    from solhvorf.game import Game
    monkeypatch.chdir(tmp_path)
    game = Game(headless=True)
    assert game.saves.path is None
    assert game.save_data["version"] == 1 and game.meta.silver == 0
    game.save()
    assert os.listdir(tmp_path) == []
    path = tmp_path / "s" / "save.json"
    game2 = Game(headless=True, save_path=path)
    assert path.exists()
    assert game2.saves.path == os.fspath(path)


def test_m8_death_deposits_silver_and_saves(tmp_path):
    path = tmp_path / "save.json"
    game = _m8_game(path)
    run = _m8_start(game)
    run.ctx.silver = 40
    _m8_die(game, run)
    assert game.meta.silver == 40
    assert _disk(path)["meta"]["silver"] == 40
    game2 = _m8_game(path)                      # endurræsing
    assert game2.meta.silver == 40


def test_m8_death_run_ended_biome_is_number(game):
    run = _m8_start(game)
    log = _record(game, "run_ended")
    _m8_die(game, run)
    assert len(log) == 1
    data = log[0][1]
    assert data["result"] == "death" and data["biome"] == 1
    assert isinstance(data["biome"], int) and 1 <= data["biome"] <= 3


def test_m8_victory_deposits_silver_plus_50(tmp_path):
    from solhvorf.states.victory import VictoryState
    path = tmp_path / "save.json"
    game = _m8_game(path, silver=5)
    game.stack.switch(VictoryState(game), summary=_victory_summary(silver=10))
    _steps(game, 3)
    assert game.meta.silver == 5 + int(10 * SILVER["kept_on_victory"]) + SILVER["victory_bonus"]
    assert game.meta.silver == 65
    assert _disk(path)["meta"]["silver"] == 65


def test_m8_main_menu_shows_meta_silver(game, monkeypatch):
    from solhvorf.states import main_menu
    from solhvorf.states.main_menu import MainMenuState
    shown = []
    real = main_menu.draw_text_spec

    def spy(surf, assets, text, spec, color):
        shown.append(text)
        return real(surf, assets, text, spec, color)

    monkeypatch.setattr(main_menu, "draw_text_spec", spy)
    game.meta.silver = 321
    game.stack.switch(MainMenuState(game))
    game.step_frame(FIXED_DT, [])
    assert "Silfur: 321" in shown


def test_m8_peysa_level_1_starts_with_7_hp():
    game = _m8_game(garments={"peysa": 1})
    run = _m8_start(game)
    assert run.player.max_hp == 7 and run.player.hp == 7


def test_m8_default_start_hp_is_6(game):
    run = _m8_start(game)
    assert run.player.max_hp == run.player.hp == PLAYER["max_hp"] == 6


def test_m8_sokkar_level_3_walk_speed():
    run = _m8_start(_m8_game(garments={"sokkar": 3}))
    assert run.player.walk_speed == pytest.approx(98.1)


def test_m8_hufa_level_3_drain_and_ur_on_top():
    run = _m8_start(_m8_game(garments={"hufa": 3}))
    lantern = run.player.lantern
    assert LAMP["drain_per_s"] * lantern.drain_mult == pytest.approx(0.34)
    lantern.oil = 50.0
    lantern.update(1.0)
    assert 50.0 - lantern.oil == pytest.approx(0.34)
    run.take_rune("ur")                         # flíkur fyrst, rúnir ofan á
    assert LAMP["drain_per_s"] * lantern.drain_mult == pytest.approx(0.272)


def test_m8_vettlingar_level_3_swing_13():
    game = _m8_game(garments={"vettlingar": 3})
    _m8_start(game)
    run, d = _draugur_ahead(game)
    target = _screen_of(run, d.pos)
    game.step_frame(FIXED_DT, [_mouse(pygame.MOUSEBUTTONDOWN, 1, target)])
    assert d.hp == 24 - 13                      # 12 × 1.12 = 13.44 → 13
    assert run.ctx.damage_dealt == 13


def test_m8_trefill_level_3_silver_pickup():
    run = _m8_start(_m8_game(garments={"trefill": 3}))
    before = run.ctx.silver
    run._on_pickup_taken(kind="silver", amount=10, pos=Vector2(run.player.pos))
    assert run.ctx.silver - before == 13


def test_m8_skor_level_3_dash_cooldown():
    run = _m8_start(_m8_game(garments={"skor": 3}))
    assert run.player.dash()
    assert run.player.dash_cooldown_ms == pytest.approx(765.0)


def test_m8_purchase_mid_run_does_not_change_run():
    game = _m8_game(silver=10000)
    run = _m8_start(game)
    for gid in ("sokkar", "peysa", "hufa", "vettlingar", "skor", "trefill"):
        while game.meta.buy_garment(gid):
            pass
    _steps(game, 2)
    assert run.player.walk_speed == pytest.approx(PLAYER["speed"])
    assert run.player.max_hp == 6
    assert run.stat("drain_mult", 1.0) == 1.0 and run.stat("damage_bonus", 0.0) == 0.0
    assert run.stat("silver_mult", 1.0) == 1.0 and run.stat("dash_cd_mult", 1.0) == 1.0
    run2 = _m8_start(game)                      # næsta run fær flíkurnar
    assert run2.player.max_hp == 8
    assert run2.player.walk_speed == pytest.approx(98.1)


def test_m8_purchase_saves(tmp_path):
    path = tmp_path / "save.json"
    game = _m8_game(path, silver=100)
    assert game.meta.buy_garment("vettlingar")
    game.events.flush()
    on_disk = _disk(path)
    assert on_disk["meta"]["silver"] == 60
    assert on_disk["meta"]["garments"]["vettlingar"] == 1


def test_m8_quit_mid_run_abandons_once_and_saves(tmp_path):
    path = tmp_path / "save.json"
    game = _m8_game(path)
    run = _m8_start(game)
    run.ctx.silver = 33
    log = _record(game, "run_ended")
    _steps(game, 2)
    game.step_frame(FIXED_DT, [pygame.event.Event(pygame.QUIT)])
    assert game.running is False
    game.close()                                # lok Game.run
    game.close()
    assert [d["result"] for _, d in log] == ["abandoned"]
    data = log[0][1]
    assert data["silver"] == int(33 * SILVER["kept_on_death"]) and data["biome"] == 1
    assert data["time_s"] == pytest.approx(run.ctx.time_s)
    assert game.meta.silver == 33
    assert _disk(path)["meta"]["silver"] == 33
    assert run.abandon() is False               # aldrei sent aftur


def test_m8_quit_with_overlay_on_run_abandons(game):
    from solhvorf.states.pause import PauseState
    run = _m8_start(game)
    run.ctx.silver = 7
    game.stack.push(PauseState(game))
    log = _record(game, "run_ended")
    game.close()
    assert [d["result"] for _, d in log] == ["abandoned"]
    assert game.meta.silver == 7


def test_m8_quit_after_death_does_not_resend(game):
    run = _m8_start(game)
    run.ctx.silver = 20
    log = _record(game, "run_ended")
    _m8_die(game, run)
    game.close()
    assert [d["result"] for _, d in log] == ["death"]
    assert run.abandon() is False
    assert game.meta.silver == 20


def test_m8_quit_while_dying_sends_death_not_abandon(game):
    # M8-3: leik lokað á dauðafade sendir "death" (ekki "abandoned") einu sinni.
    run = _m8_start(game)
    run.ctx.silver = 12
    log = _record(game, "run_ended")
    run.player.iframes_ms = 0
    run.player.take_damage(1000)
    _steps(game, 2)
    game.close()
    assert [d["result"] for _, d in log] == ["death"]
    assert game.meta.silver == 12


def test_m8_run_normal_mode_saves_on_quit(tmp_path, monkeypatch):
    path = tmp_path / "save.json"
    game = _m8_game(path)
    game.meta.silver = 9
    monkeypatch.setattr(pygame.event, "get", lambda *a, **k: [pygame.event.Event(pygame.QUIT)])
    assert game.run() == 0
    assert _disk(path)["meta"]["silver"] == 9


def test_m8_smoke_run_writes_nothing_by_default(tmp_path, monkeypatch):
    from solhvorf.game import Game
    monkeypatch.chdir(tmp_path)
    game = Game(headless=True)
    log = _record(game, "run_ended")
    assert game.run(smoke_steps=30) == 0
    assert os.listdir(tmp_path) == []
    assert [d["result"] for _, d in log][-1] == "abandoned"


def test_m8_selected_weapon_sets_ctx_weapon(tmp_path, monkeypatch):
    from solhvorf.combat import weapons
    game = _m8_game()
    assert _m8_start(game).ctx.weapon == "atgeir"
    # Sax kemur í M8-2: hér nægir að vopnið úr vistuninni rati í ctx.weapon.
    monkeypatch.setitem(weapons.WEAPON_CLASSES, "sax", weapons.Atgeir)
    path = tmp_path / "save.json"
    d = json.loads(json.dumps(game.save_data))
    d["meta"]["weapons_unlocked"] = ["atgeir", "sax"]
    d["meta"]["selected_weapon"] = "sax"
    path.write_text(json.dumps(d), encoding="utf-8")
    game2 = _m8_game(path)
    assert game2.meta.selected_weapon == "sax"
    assert _m8_start(game2).ctx.weapon == "sax"


def test_m8_boss_defeated_counted_in_meta(game):
    game.events.emit("boss_defeated", boss_id="natttroll", no_hit=False, oil_left=10.0)
    game.events.flush()
    assert game.save_data["meta"]["bosses_defeated"]["natttroll"] == 1
    assert game.meta.weapon_requirement_met("slongva")


def test_m8_intro_seen_saved_and_skippable_after_restart(tmp_path):
    path = tmp_path / "save.json"
    game = _m8_game(path)
    run = _m8_start(game)
    _enter_hall(game, run, steps=2)
    assert game.meta.intro_seen("natttroll")
    assert run._intro_skippable is False
    game.close()                                # leiknum lokað: abandoned og vistað
    assert _disk(path)["meta"]["intros_seen"] == ["natttroll"]
    game2 = _m8_game(path)
    assert game2.meta.intro_seen("natttroll")
    run2 = _m8_start(game2)
    boss = _enter_hall(game2, run2, steps=2)
    assert run2._intro_skippable is True
    assert boss.fsm.state == "intro"
    tap(game2, "space")
    _steps(game2, 2)
    assert boss.fsm.state != "intro"            # sleppt með Bili


# ── M8-2: vopnin þrjú í RunState ──────────────────
def _m8_weapon_game(wid):
    game = _m8_game()
    unlocked = game.save_data["meta"]["weapons_unlocked"]
    if wid not in unlocked:
        unlocked.append(wid)
    assert game.meta.select_weapon(wid)
    return game


def _open_dir(run, length=120):
    """Stefna (einingarvigur) frá Sunnu með length px af gólfi fram undan."""
    from solhvorf.combat.collision import has_los
    p = run.player.pos
    for deg in range(0, 360, 15):
        d = Vector2(1, 0).rotate(deg)
        if has_los(run.floor.is_wall, p, p + d * length):
            return d
    raise AssertionError("ekkert opið gólf")


@pytest.mark.parametrize("wid,cls_name,cost", [("sax", "Sax", 6), ("slongva", "Slongva", 12),
                                               ("stafur", "Galdrastafur", 10)])
def test_m8_selected_weapon_equipped_hud_and_600_smoke_frames(wid, cls_name, cost):
    from solhvorf.smoke import SmokeBot
    game = _m8_weapon_game(wid)
    run = _m8_start(game)
    assert run.ctx.weapon == wid
    assert type(run.player.weapon).__name__ == cls_name
    assert run.player.weapon.weapon_id == wid
    _steps(game, 1)
    assert run.hud.weapon == wid
    assert run.hud.rmb_cost() == cost and run.hud.rmb_cost_text() == str(cost)
    ids = ["draugur", "draugur", "tilberi", "utilegumadur"]
    for i, pos in enumerate(_free_spots(run, 6)):
        run.spawn_enemy(ids[i % len(ids)], pos)
    bot = SmokeBot(WORLD["fallback_seed"])
    for i in range(600):
        game.step_frame(FIXED_DT, bot.events(i))
        if game.stack.top is not run:
            break
    game.stack.top.draw(game.screen, 0.5)


def test_m8_hud_slot_lmb_follows_weapon_interval():
    game = _m8_weapon_game("sax")
    run = _m8_start(game)
    _steps(game, 1)
    run.player.weapon.primary(pressed=True, held=False, dt=FIXED_DT)
    game.events.flush()
    assert run.hud.cooldown_fraction("lmb") == pytest.approx(1.0)
    assert run.hud.cooldowns["lmb"][1] == pytest.approx(240)


def test_m8_ljosor_lights_while_flying():
    game = _m8_weapon_game("stafur")
    run = _m8_start(game)
    _steps(game, 1)
    player = run.player
    d = _open_dir(run, 140)
    player.lantern.oil = 10.0
    player.aim = player.pos + d * 100
    assert player.weapon.secondary(pressed=True, dt=FIXED_DT)
    assert player.lantern.oil == pytest.approx(0.0)
    p = run.projectiles.active[-1]
    while p.alive and p.pos.distance_to(player.pos) < 80:
        _steps(game, 1)
    assert p.alive
    run._collect_lights()
    lights = [lt for lt in run.lightmap.lights if lt.kind == "projectile"]
    assert len(lights) == 1 and lights[0].radius == 30
    assert lights[0].color == (200, 220, 255)
    assert not run.lightmap.is_lit(p.pos, kinds=("lamp",))
    assert run.lightmap.is_lit(p.pos)
    n = 0
    while p.alive and n < 200:
        _steps(game, 1)
        n += 1
    assert not p.alive
    run._collect_lights()
    assert not [lt for lt in run.lightmap.lights if lt.kind == "projectile"]


def test_m8_glodarsteinn_blast_light_gone_after_1000_ms():
    game = _m8_weapon_game("slongva")
    run = _m8_start(game)
    _steps(game, 1)
    player = run.player
    player.lantern.oil = 50.0
    player.aim = player.pos + _open_dir(run, 60) * 100
    log = _record(game, "projectile_exploded")
    assert player.weapon.secondary(pressed=True, dt=FIXED_DT)
    n = 0
    while not log and n < 120:
        _steps(game, 1)
        n += 1
    assert len(log) == 1
    assert len(run.blasts) == 1
    pos = log[0][1]["pos"]
    run._collect_lights()
    lights = [lt for lt in run.lightmap.lights if lt.kind == "projectile"]
    assert len(lights) == 1 and lights[0].radius == 28
    assert lights[0].color == (255, 150, 90)
    assert run.lightmap.is_lit(pos, kinds=("projectile",))
    _steps(game, 30)                                # dofnar: helmingur eftir
    run._collect_lights()
    half = [lt for lt in run.lightmap.lights if lt.kind == "projectile"]
    assert len(half) == 1 and half[0].color[0] < 255
    _steps(game, 31)                                # > 1000 ms
    run._collect_lights()
    assert run.blasts == []
    assert not [lt for lt in run.lightmap.lights if lt.kind == "projectile"]


def test_m8_unknown_selected_weapon_gives_atgeir(monkeypatch):
    from solhvorf.combat.weapons import Atgeir
    game = _m8_game()
    monkeypatch.setattr(type(game.meta), "selected_weapon", property(lambda self: "boga"))
    run = _m8_start(game)
    assert isinstance(run.player.weapon, Atgeir)
    assert run.ctx.weapon == "atgeir"
    _steps(game, 2)
    assert run.hud.weapon == "atgeir"


def test_m8_smoke_weapon_cycles_between_runs(game):
    game.smoke = True
    weapons = []
    for _ in range(5):
        game.start_run()
        top = game.stack.top
        weapons.append(top.ctx.weapon)
        assert top.player.weapon.weapon_id == top.ctx.weapon
    assert weapons == ["atgeir", "sax", "slongva", "stafur", "atgeir"]


def test_m8_enter_weapon_overrides_saved_weapon():
    from solhvorf.combat.weapons import Sax
    from solhvorf.states.run import RunState
    game = _m8_game()
    assert game.meta.selected_weapon == "atgeir"
    game.stack.switch(RunState(game), seed=WORLD["fallback_seed"], weapon="sax")
    run = game.stack.top
    assert run.ctx.weapon == "sax" and isinstance(run.player.weapon, Sax)


def test_m8_normal_start_run_uses_saved_weapon():
    from solhvorf.combat.weapons import Galdrastafur
    game = _m8_weapon_game("stafur")
    for _ in range(2):
        game.start_run()
        run = game.stack.top
        assert run.ctx.weapon == "stafur" and isinstance(run.player.weapon, Galdrastafur)


def test_m8_smoke_report_counts_runs_per_weapon(game):
    game._track_smoke()
    game.smoke = True
    for _ in range(5):
        game.start_run()
        game.events.flush()
    lines = game.smoke_report_lines()
    from solhvorf import strings
    for wid, n in (("atgeir", 2), ("sax", 1), ("slongva", 1), ("stafur", 1)):
        assert strings.SMOKE_REPORT["weapon_runs"].format(weapon=wid, n=n) in lines


# ── M8-3: baðstofan (HubState), spjöldin, flæðið og ábendingar ──
from solhvorf.config import COLORS, GARMENTS, HUB  # noqa: E402


def _hub_game(path=None, silver=None):
    from solhvorf.states.hub import HubState
    game = _m8_game(path, silver=silver)
    game.stack.switch(HubState(game))
    return game, game.stack.top


def _hub_at(hub, pos):
    hub.player.pos = Vector2(pos)
    hub.player.prev_pos = Vector2(pos)


def _hub_out(game):
    """Sunna gengur að dyrunum í baðstofunni og ýtir á E; skilar efsta state."""
    from solhvorf.states.hub import HubState
    hub = game.stack.top
    assert isinstance(hub, HubState)
    _hub_at(hub, hub.door.pos)
    tap(game, "e")
    return game.stack.top


def _hub_open(game, hub, prop):
    _hub_at(hub, prop.pos + Vector2(0, 12))
    tap(game, "e")


def _hold(game, key, n):
    game.step_frame(FIXED_DT, [kdown(key)])
    _steps(game, n)
    game.step_frame(FIXED_DT, [kup(key)])


def _tile_center(t):
    return Vector2((t[0] + 0.5) * TILE, (t[1] + 0.5) * TILE)


def test_m8_3_menu_hub_door_and_esc(menu_game):
    from solhvorf.combat.weapons import Atgeir
    from solhvorf.states.hub import HubState
    from solhvorf.states.main_menu import MainMenuState
    from solhvorf.states.run import RunState
    tap(menu_game, "return")
    hub = menu_game.stack.top
    assert isinstance(hub, HubState) and len(menu_game.stack) == 1
    tap(menu_game, "escape")
    assert isinstance(menu_game.stack.top, MainMenuState)
    tap(menu_game, "return")
    run = _hub_out(menu_game)
    assert isinstance(run, RunState) and len(menu_game.stack) == 1
    assert run.ctx.biome_index == 1 and isinstance(run.player.weapon, Atgeir)
    assert run.ctx.weapon == menu_game.meta.selected_weapon == "atgeir"


def test_m8_3_hub_room_layout():
    from solhvorf.world.floor import T_DOOR
    game, hub = _hub_game()
    floor = hub.floor
    assert (floor.w, floor.h) == HUB["size_tiles"] == (20, 12)
    inner = {(x, y) for y in range(floor.h) for x in range(floor.w) if not floor.is_wall(x, y)}
    assert inner == {(x, y) for x in range(1, 19) for y in range(1, 11)}
    assert floor.tiles[1][10] == T_DOOR
    assert floor.tile_at(hub.player.pos) == HUB["player_spawn"] == (10, 9)
    assert hub.player.pos == _tile_center((10, 9))
    assert hub.amma.kind == "amma" and floor.tile_at(hub.amma.pos) == (4, 4)
    assert hub.chest.sprite == "kista" and floor.tile_at(hub.chest.pos) == (15, 4)
    assert floor.tile_at(hub.door.pos) == (10, 1)
    assert hub.hearth.lit and floor.tile_at(hub.hearth.pos) == (10, 6)
    assert hub.hearth.prompt_key is None                       # ekki hægt að slökkva né nota


def test_m8_3_hub_walls_hold_and_dash_works():
    game, hub = _hub_game()
    for key in ("w", "a", "s", "d"):
        _hold(game, key, 300)
        tap(game, "space")
        _steps(game, 20)
        tx, ty = hub.floor.tile_at(hub.player.pos)
        assert 1 <= tx <= 18 and 1 <= ty <= 10
    start = Vector2(hub.player.pos)
    _steps(game, 60)                                           # Dash cooldown búið
    game.step_frame(FIXED_DT, [kdown("w")])
    game.step_frame(FIXED_DT, [kdown("space")])
    assert hub.player.state == "dash"
    game.step_frame(FIXED_DT, [kup("space"), kup("w")])
    assert hub.player.pos != start


def test_m8_3_hub_oil_does_not_burn_no_flare_no_attack():
    game, hub = _hub_game()
    player = hub.player
    _steps(game, 600)                                          # 10 s
    assert player.lantern.oil == LAMP["start_oil"]
    log = _record(game, "flare_used", "attack_used")
    tap(game, "q")
    for button in (1, 3):
        pos = (700, 400)
        game.step_frame(FIXED_DT, [_mouse(pygame.MOUSEBUTTONDOWN, button, pos)])
        game.step_frame(FIXED_DT, [_mouse(pygame.MOUSEBUTTONUP, button, pos)])
    _steps(game, 5)
    assert log == [] and player.weapon is None
    assert player.flare_cooldown_ms == 0 and player.state != "attack"
    assert player.lantern.oil == LAMP["start_oil"]


def test_m8_3_hub_prompts_within_22_px():
    from solhvorf import strings
    game, hub = _hub_game()
    r = HUB["interact_radius"]
    assert r == 22
    for prop, key in ((hub.amma, "amma"), (hub.chest, "weapon_chest"), (hub.door, "door")):
        _hub_at(hub, prop.pos + Vector2(r - 0.5, 0))
        assert hub.prompt_text() == strings.PROMPTS[key]
        _hub_at(hub, prop.pos + Vector2(0, r - 0.5))
        assert hub.prompt_text() == strings.PROMPTS[key]
        _hub_at(hub, prop.pos + Vector2(r + 0.5, 0))
        assert hub.prompt_text() is None
    assert strings.PROMPTS["amma"] == "[E] Tala við Ömmu"
    assert strings.PROMPTS["weapon_chest"] == "[E] Opna vopnakistuna"
    assert strings.PROMPTS["door"] == "[E] Út í nóttina"
    _hub_at(hub, hub.hearth.pos)
    assert hub.prompt_text() is None
    _hub_at(hub, _tile_center(HUB["player_spawn"]))
    assert hub.prompt_text() is None


def test_m8_3_amma_buy_saves_and_panel_controls(tmp_path):
    path = tmp_path / "save.json"
    game, hub = _hub_game(path, silver=100)
    meta = game.meta
    log = _record(game, "purchase")
    _hub_open(game, hub, hub.amma)
    assert hub.panel == "amma" and hub.focus == 0
    tap(game, "return")
    assert meta.silver == 60 and meta.garment_level("vettlingar") == 1
    assert [d for _, d in log] == [{"kind": "garment", "id": "vettlingar", "cost": 40}]
    on_disk = _disk(path)
    assert on_disk["meta"]["silver"] == 60 and on_disk["meta"]["garments"]["vettlingar"] == 1
    tap(game, "return")                                        # 90 > 60: ekkert
    assert meta.silver == 60 and meta.garment_level("vettlingar") == 1 and len(log) == 1
    tap(game, "s")
    assert hub.focus == 1
    # Meðan spjaldið er opið hreyfist Sunna ekki.
    start = Vector2(hub.player.pos)
    _hold(game, "d", 30)
    assert hub.player.pos == start and hub.panel == "amma"
    tap(game, "escape")
    assert hub.panel is None
    _hold(game, "d", 30)
    assert hub.player.pos != start


def test_m8_3_amma_mouse_hover_and_click_buy():
    from solhvorf.states.hub import amma_buy_rect, amma_row_rect
    game, hub = _hub_game(silver=100)
    _hub_open(game, hub, hub.amma)
    row = amma_row_rect(3)
    game.step_frame(FIXED_DT, [pygame.event.Event(pygame.MOUSEMOTION, pos=(row.x + 30,
                                                                         row.centery),
                                                  rel=(0, 0), buttons=(0, 0, 0))])
    assert hub.focus == 3
    pos = (row.x + 30, row.centery)                            # utan hnappsins: ekkert keypt
    game.step_frame(FIXED_DT, [_mouse(pygame.MOUSEBUTTONDOWN, 1, pos)])
    game.step_frame(FIXED_DT, [_mouse(pygame.MOUSEBUTTONUP, 1, pos)])
    assert game.meta.silver == 100
    pos = amma_buy_rect(3).center
    game.step_frame(FIXED_DT, [_mouse(pygame.MOUSEBUTTONDOWN, 1, pos)])
    game.step_frame(FIXED_DT, [_mouse(pygame.MOUSEBUTTONUP, 1, pos)])
    assert game.meta.garment_level("sokkar") == 1 and game.meta.silver == 70


def test_m8_3_amma_peysa_full_after_two(monkeypatch):
    from solhvorf.states import hub as hub_mod
    game, hub = _hub_game(silver=1000)
    _hub_open(game, hub, hub.amma)
    tap(game, "w")                                             # efst → neðsta lína (Lopapeysa)
    assert hub.focus == 5
    tap(game, "return")
    tap(game, "return")
    assert game.meta.garment_level("peysa") == 2 == game.meta.garment_max("peysa")
    assert game.meta.silver == 1000 - 120 - 260
    drawn = []
    real = hub_mod.draw_text

    def spy(surf, assets, text, *a, **k):
        drawn.append(text)
        return real(surf, assets, text, *a, **k)

    monkeypatch.setattr(hub_mod, "draw_text", spy)
    hub.draw(game.screen, 1.0)
    assert "Fullt" in drawn and "Lopapeysa" in drawn and "+1 hámarkslíf á level" in drawn
    tap(game, "return")
    assert game.meta.silver == 620 and game.meta.garment_level("peysa") == 2


def test_m8_3_all_17_levels_cost_1710():
    total = sum(sum(cfg["costs"]) for cfg in GARMENTS.values())
    assert total == 1710 and sum(len(cfg["costs"]) for cfg in GARMENTS.values()) == 17
    game, hub = _hub_game(silver=1710)
    _hub_open(game, hub, hub.amma)
    for _ in range(6):
        for _ in range(3):
            tap(game, "return")
        tap(game, "s")
    meta = game.meta
    assert meta.silver == 0
    assert all(meta.garment_level(g) == meta.garment_max(g) for g in GARMENTS)


def test_m8_3_garments_apply_next_run_from_door():
    game, hub = _hub_game(silver=120)
    _hub_open(game, hub, hub.amma)
    tap(game, "w")
    tap(game, "return")
    assert game.meta.garment_level("peysa") == 1
    tap(game, "escape")
    run = _hub_out(game)
    assert run.player.max_hp == 7 and run.player.hp == 7


def test_m8_3_weapon_chest_buy_select_and_save(tmp_path):
    path = tmp_path / "save.json"
    game, hub = _hub_game(path, silver=1000)
    meta = game.meta
    _hub_open(game, hub, hub.chest)
    assert hub.panel == "weapons" and hub.row_count() == 4
    assert hub.weapon_status_text("atgeir")[0] == "Valið"
    assert hub.weapon_status_text("sax")[0] == "150"
    assert hub.weapon_status_text("slongva")[0] == "Nátttröllið sigrað einu sinni"
    assert hub.weapon_status_text("stafur")[0] == "Jólakötturinn sigraður einu sinni"
    tap(game, "s")
    tap(game, "s")
    assert hub.focus == 2
    tap(game, "return")                                        # skilyrðið ekki uppfyllt
    assert meta.silver == 1000 and not meta.weapon_unlocked("slongva")
    meta.boss_defeated("natttroll")
    assert hub.weapon_status_text("slongva")[0] == "250"
    tap(game, "return")
    assert meta.weapon_unlocked("slongva") and meta.selected_weapon == "slongva"
    assert meta.silver == 750
    assert hub.weapon_status_text("slongva")[0] == "Valið"
    assert hub.weapon_status_text("atgeir")[0] == "Velja"
    tap(game, "w")
    tap(game, "w")
    tap(game, "return")
    assert meta.selected_weapon == "atgeir"
    assert _disk(path)["meta"]["selected_weapon"] == "atgeir"
    tap(game, "s")
    tap(game, "s")
    tap(game, "return")
    assert _disk(path)["meta"]["selected_weapon"] == "slongva"
    assert "slongva" in _disk(path)["meta"]["weapons_unlocked"]
    tap(game, "escape")
    run = _hub_out(game)
    assert run.ctx.weapon == "slongva" and type(run.player.weapon).__name__ == "Slongva"


def test_m8_3_weapon_poor_price_is_dim():
    from solhvorf.config import UI
    game, hub = _hub_game(silver=100)
    assert hub.weapon_status_text("sax") == ("150", UI["text_dim"])
    game.meta.silver = 150
    assert hub.weapon_status_text("sax") == ("150", UI["text"])
    assert hub.weapon_status_text("atgeir") == ("Valið", COLORS["ok"])


def test_m8_3_pause_abandon_deposits_once_and_goes_to_hub(tmp_path):
    from solhvorf.states.hub import HubState
    path = tmp_path / "save.json"
    game = _m8_game(path)
    run = _m8_start(game)
    run.ctx.silver = 25
    log = _record(game, "run_ended")
    tap(game, "escape")
    tap(game, "s")
    tap(game, "s")                              # M8-4: Stillingar er virkur
    assert game.stack.top.buttons[2].focused
    tap(game, "return")
    assert isinstance(game.stack.top, HubState) and len(game.stack) == 1
    assert [d["result"] for _, d in log] == ["abandoned"]
    assert game.meta.silver == 25 and _disk(path)["meta"]["silver"] == 25
    _steps(game, 3)
    game.close()
    assert len(log) == 1 and game.meta.silver == 25


def test_m8_3_pause_main_menu_deposits():
    from solhvorf.states.main_menu import MainMenuState
    game = _m8_game()
    run = _m8_start(game)
    run.ctx.silver = 9
    log = _record(game, "run_ended")
    tap(game, "escape")
    tap(game, "s")
    tap(game, "s")
    tap(game, "s")                              # M8-4: Stillingar er virkur
    assert game.stack.top.buttons[3].focused
    tap(game, "return")
    assert isinstance(game.stack.top, MainMenuState)
    assert [d["result"] for _, d in log] == ["abandoned"] and game.meta.silver == 9


def test_m8_3_game_over_and_victory_go_to_hub():
    from solhvorf.states.hub import HubState
    from solhvorf.states.victory import VictoryState
    game = _m8_game()
    run = _m8_start(game)
    _m8_die(game, run)
    tap(game, "return")
    assert isinstance(game.stack.top, HubState)
    game.stack.switch(VictoryState(game), summary=_victory_summary())
    _steps(game, 2)
    tap(game, "return")
    assert isinstance(game.stack.top, HubState)


def test_m8_3_close_on_death_fade_sends_death_once(tmp_path):
    path = tmp_path / "save.json"
    game = _m8_game(path)
    run = _m8_start(game)
    run.ctx.silver = 31
    log = _record(game, "run_ended")
    run.player.iframes_ms = 0
    run.player.take_damage(1000)
    _steps(game, 10)
    assert run._death_ms is not None and game.stack.top is run
    game.close()
    game.close()
    assert [d["result"] for _, d in log] == ["death"]
    assert log[0][1]["silver"] == 31 and log[0][1]["biome"] == 1
    assert game.meta.silver == 31 and _disk(path)["meta"]["silver"] == 31
    assert run.end_on_close() is False


def test_m8_3_hub_draws_panels_and_focus_row():
    from solhvorf.states.hub import amma_row_rect, weapon_row_rect
    for silver in (0, 5000):
        game, hub = _hub_game(silver=silver)
        _steps(game, 5)
        hub.draw(game.screen, 0.5)
        _hub_open(game, hub, hub.amma)
        tap(game, "s")
        for _ in range(3):
            game.step_frame(FIXED_DT, [])
        r = amma_row_rect(hub.focus)
        assert tuple(game.screen.get_at((r.x, r.centery)))[:3] == _rgb(COLORS["focus"])
        assert tuple(game.screen.get_at((r.right - 1, r.y + 5)))[:3] == _rgb(COLORS["focus"])
        tap(game, "escape")
        if silver:
            game.meta.boss_defeated("natttroll")
            game.meta.buy_weapon("sax")
        _hub_open(game, hub, hub.chest)
        tap(game, "s")
        tap(game, "s")
        for _ in range(3):
            game.step_frame(FIXED_DT, [])
        r = weapon_row_rect(hub.focus)
        assert tuple(game.screen.get_at((r.x, r.centery)))[:3] == _rgb(COLORS["focus"])
        tap(game, "escape")
        _steps(game, 3)


def _walk_until(game, run, px, limit=600):
    """Sunna gengur fram og til baka (D/A í 30 skref í senn) þar til gengið er px."""
    keys = ("d", "a")
    n = 0
    while run._walked_px < px and n < limit:
        key = keys[(n // 30) % 2]
        game.step_frame(FIXED_DT, [kdown(key)])
        for _ in range(29):
            if run._walked_px >= px:
                break
            game.step_frame(FIXED_DT, [])
        game.step_frame(FIXED_DT, [kup(key)])
        n += 30


def test_m8_3_hints_first_run_once():
    from solhvorf import strings
    game = _m8_game()
    run = _m8_start(game)
    meta = game.meta
    hud = run.hud
    assert hud.hint_text == strings.HINTS["move"] == "WASD: hreyfa"
    assert meta.hint_seen("move")
    _steps(game, int(TIMING["hint_ms"] / (FIXED_DT * 1000)) + 1)
    assert hud.hint_text != "WASD: hreyfa"
    # „Bil: Dash“ eftir 100 px göngu samtals.
    run.player.iframes_ms = 1e9
    _walk_until(game, run, 50)
    assert 50 <= run._walked_px < 100 and not meta.hint_seen("dash")
    _walk_until(game, run, 100)
    assert run._walked_px >= 100 and meta.hint_seen("dash")
    assert strings.HINTS["dash"] in [hud.hint_text] + hud.hint_queue
    # „LMB: árás“ þegar fyrsti bardaginn hefst (hurðir læsast).
    room = next(r for r in run.floor.rooms if r.type == "combat")
    _enter(run, room)
    n = 0
    while not run.director.active and n < 60:
        game.step_frame(FIXED_DT, [])
        n += 1
    assert run.director.active and meta.hint_seen("attack")
    assert strings.HINTS["attack"] in [hud.hint_text] + hud.hint_queue
    # Næsta run á sama game: engin ábending endurtekin.
    seen = list(game.save_data["meta"]["hints_seen"])
    assert {"move", "dash", "attack"} <= set(seen)
    game.start_run()
    run2 = game.stack.top
    assert run2.hud.hint_text is None and run2.hud.hint_queue == []
    assert game.save_data["meta"]["hints_seen"] == seen


def test_m8_3_hint_texts_and_queue(game):
    from solhvorf import strings
    from solhvorf.ui.hud import HUD
    assert strings.HINTS["brazier"].format(cost=LAMP["brazier_cost"]) == "E: kveikja (10 lýsi)"
    assert strings.HINTS["flare"].format(cost=25) == "Q: Blossi (25 lýsi)"
    assert strings.HINTS["barrel"] == "E: taka lýsi" and strings.HINTS["attack"] == "LMB: árás"
    assert strings.HINTS["move"] == "WASD: hreyfa" and strings.HINTS["dash"] == "Bil: Dash"
    hud = HUD(game.assets, None, None)
    hud.hint("a")
    hud.hint("b")
    assert hud.hint_text == "a"
    for _ in range(240):
        hud.update(FIXED_DT)
    assert hud.hint_text == "b"
    for _ in range(240):
        hud.update(FIXED_DT)
    assert hud.hint_text is None


def test_m8_3_hint_drawn_at_640_530(game, monkeypatch):
    from solhvorf.ui.hud import HUD
    hud = HUD(game.assets, None, None)
    drawn = []
    real = hud._blit_text

    def spy(surf, text, pos, size, color, *a, **k):
        drawn.append((text, pos, size, color))
        return real(surf, text, pos, size, color, *a, **k)

    monkeypatch.setattr(hud, "_blit_text", spy)
    hud.hint("WASD: hreyfa")
    _hud_surface(hud)
    assert ("WASD: hreyfa", (640, 530), 24, COLORS["focus"]) in drawn


def test_m8_3_barrel_and_brazier_hints_within_60_px():
    from solhvorf import strings
    game = _m8_game()
    run = _m8_start(game)
    meta = game.meta
    run.player.iframes_ms = 1e9
    barrel = run.barrels[0]
    _place(run, barrel.pos + Vector2(80, 0))
    run._update_hints()
    assert not meta.hint_seen("barrel")
    _place(run, barrel.pos + Vector2(59, 0))
    run._update_hints()
    assert meta.hint_seen("barrel")
    unlit = [b for b in run.braziers if not b.lit]
    assert unlit
    _place(run, unlit[0].pos + Vector2(0, 59))
    run._update_hints()
    assert meta.hint_seen("brazier")
    assert strings.HINTS["brazier"].format(cost=10) in run.hud.hint_queue + [run.hud.hint_text]


def test_m8_3_smoke_passes_through_hub():
    from solhvorf import strings
    from solhvorf.game import Game
    from solhvorf.states import hub as hub_mod
    game = Game(headless=True)
    order = []
    real_enter = hub_mod.HubState.enter

    def enter(self, **kw):
        order.append("hub")
        return real_enter(self, **kw)

    hub_mod.HubState.enter = enter
    try:
        game.events.subscribe("run_started", lambda **_: order.append("run"))
        assert game.run(smoke_steps=9000) == 0
    finally:
        hub_mod.HubState.enter = real_enter
    assert "hub" in order
    assert "run" in order[order.index("hub"):]
    assert game.smoke_stats["hub_visits"] >= 1
    line = strings.SMOKE_REPORT["hub_visits"].format(n=game.smoke_stats["hub_visits"])
    assert line in game.smoke_report_lines()


# ── M8-4: Stillingar (SettingsState, Slider, Toggle) ─────────────

from solhvorf.config import UI  # noqa: E402

M84_KEYS = ["master_volume", "sfx_volume", "music_volume", "muted", "fullscreen", "vsync",
            "damage_numbers", "show_fps", "screen_shake"]


def _m84_motion(game, pos):
    game.step_frame(FIXED_DT, [pygame.event.Event(pygame.MOUSEMOTION, pos=pos, rel=(0, 0),
                                                  buttons=(0, 0, 0))])


def _m84_down(game, pos):
    game.step_frame(FIXED_DT, [pygame.event.Event(pygame.MOUSEBUTTONDOWN, pos=pos, button=1)])


def _m84_up(game, pos):
    game.step_frame(FIXED_DT, [pygame.event.Event(pygame.MOUSEBUTTONUP, pos=pos, button=1)])


def _m84_click(game, pos):
    _m84_motion(game, pos)
    _m84_down(game, pos)
    _m84_up(game, pos)


def _m84_menu_settings(path=None):
    """Aðalvalmynd → S × 3 → Enter: SettingsState ofan á (M9-2: Achievements og
    Tölfræði eru virkir á undan Stillingum)."""
    from solhvorf.states.main_menu import MainMenuState
    from solhvorf.states.settings import SettingsState
    game = _m8_game(path)
    game.stack.switch(MainMenuState(game))
    for _ in range(3):
        tap(game, "s")
    tap(game, "return")
    assert isinstance(game.stack.top, SettingsState)
    return game, game.stack.top


def _m84_pause_settings(game):
    """RunState → Esc → S → Enter: SettingsState ofan á pásunni."""
    from solhvorf.states.settings import SettingsState
    tap(game, "escape")
    tap(game, "s")
    tap(game, "return")
    assert isinstance(game.stack.top, SettingsState)
    return game.stack.top


def _m84_focus(game, settings, key):
    while settings.keys[settings.focus] != key:
        tap(game, "s")


def test_m8_4_slider_adjust_clamp_and_set_from_x():
    from solhvorf.ui.widgets import Slider
    s = Slider((252, 154, 776, 40), "Heild", value=80)
    s.adjust(+1)
    assert s.value == 85
    s.adjust(-1)
    s.adjust(-1)
    assert s.value == 75
    s.set(250)
    assert s.value == 100
    s.adjust(+1)
    assert s.value == 100
    s.set(-3)
    assert s.value == 0
    s.adjust(-1)
    assert s.value == 0
    track = s.track_rect()
    assert track.width > 0 and s.rect.contains(track)
    s.set_from_x(track.left)
    assert s.value == 0
    s.set_from_x(track.right - 1)
    assert s.value == 100
    s.set_from_x(track.right + 50)
    assert s.value == 100
    s.set_from_x(track.left - 50)
    assert s.value == 0
    s.set_from_x(track.centerx)
    assert abs(s.value - 50) <= 1


def test_m8_4_toggle_toggles():
    from solhvorf.ui.widgets import Toggle
    t = Toggle((0, 0, 776, 40), "FPS")
    assert t.value is False
    assert t.toggle() is True and t.value is True
    t.toggle()
    assert t.value is False


def test_m8_4_main_menu_opens_settings_overlay_and_esc_closes():
    from solhvorf.states.main_menu import MainMenuState
    game, settings = _m84_menu_settings()
    menu = game.stack.states[0]
    assert isinstance(menu, MainMenuState)
    assert [b.enabled for b in menu.buttons] == [True, True, True, True, True]   # M9-2
    assert len(game.stack) == 2 and settings.is_overlay
    _steps(game, 3)
    tap(game, "escape")
    assert len(game.stack) == 1 and game.stack.top is menu


def test_m8_4_pause_opens_settings_and_esc_closes_only_settings(run_game):
    from solhvorf.states.pause import PauseState
    run = run_game.stack.top
    tap(run_game, "escape")
    pause = run_game.stack.top
    tap(run_game, "s")
    assert pause.buttons[1].focused and pause.buttons[1].enabled
    tap(run_game, "return")
    assert len(run_game.stack) == 3
    assert run_game.stack.states[1] is pause and run_game.stack.states[0] is run
    t = run.time_s
    _steps(run_game, 20)
    assert run.time_s == t
    tap(run_game, "escape")
    assert len(run_game.stack) == 2 and isinstance(run_game.stack.top, PauseState)
    assert run.time_s == t


def test_m8_4_nine_rows_in_order_with_saved_values():
    from solhvorf.states.settings import row_rect
    from solhvorf.ui.widgets import Slider, Toggle
    game, settings = _m84_menu_settings()
    assert settings.keys == M84_KEYS
    kinds = [type(w) for w in settings.widgets]
    assert kinds == [Slider, Slider, Slider, Toggle, Toggle, Toggle, Toggle, Toggle, Slider]
    values = [w.value for w in settings.widgets]
    assert values == [80, 100, 60, False, False, True, True, False, 100]
    labels = [w.label for w in settings.widgets]
    assert labels == ["Heild", "Hljóðbrellur", "Tónlist", "Hljóð af", "Fullscreen", "VSync",
                      "Damage numbers", "FPS", "Screen shake"]
    lst = pygame.Rect(240, 150, 800, 414)
    for i in range(9):
        r = row_rect(i)
        assert r.size == (776, 40) and r.x == 252 and lst.contains(r)
        if i:
            assert r.y - row_rect(i - 1).y == 46
    assert settings.widgets[0].focused


def test_m8_4_d_on_master_volume_saves_immediately(tmp_path):
    path = tmp_path / "save.json"
    game, settings = _m84_menu_settings(path)
    tap(game, "d")
    assert abs(game.settings["master_volume"] - 0.85) < 1e-9
    assert abs(_disk(path)["settings"]["master_volume"] - 0.85) < 1e-9   # áður en lokað er
    tap(game, "a")
    tap(game, "a")
    assert abs(_disk(path)["settings"]["master_volume"] - 0.75) < 1e-9
    for _ in range(25):
        tap(game, "a")
    assert game.settings["master_volume"] == 0.0
    for _ in range(25):
        tap(game, "d")
    assert game.settings["master_volume"] == 1.0
    assert _disk(path)["settings"]["master_volume"] == 1.0


def test_m8_4_enter_on_fps_shows_fps_and_f3_toggles_setting(tmp_path):
    path = tmp_path / "save.json"
    game, settings = _m84_menu_settings(path)
    _m84_focus(game, settings, "show_fps")
    tap(game, "return")
    assert game.show_fps is True and game.settings["show_fps"] is True
    assert _disk(path)["settings"]["show_fps"] is True
    assert settings.widgets[7].value is True
    tap(game, "f3")
    assert game.show_fps is False and game.settings["show_fps"] is False
    assert _disk(path)["settings"]["show_fps"] is False
    game.step_frame(FIXED_DT, [])
    assert settings.widgets[7].value is False       # línan fylgir F3


def test_m8_4_screen_shake_zero_stops_camera_shake(run_game):
    run = run_game.stack.top
    settings = _m84_pause_settings(run_game)
    _m84_focus(run_game, settings, "screen_shake")
    for _ in range(20):
        tap(run_game, "a")
    assert run_game.settings["screen_shake"] == 0.0
    assert run.camera.shake_scale == 0.0
    run.camera.trauma = 1.0
    base = run.camera.offset()
    for _ in range(5):
        run.camera.time += 0.037
        assert run.camera.offset() == base
    for _ in range(20):
        tap(run_game, "d")
    assert run.camera.shake_scale == 1.0
    offsets = set()
    for _ in range(8):
        run.camera.time += 0.037
        offsets.add(run.camera.offset())
    assert len(offsets) > 1


def test_m8_4_screen_shake_applies_to_new_run_and_hub():
    from solhvorf.states.hub import HubState
    game = _m8_game()
    game.settings["screen_shake"] = 0.25
    run = _m8_start(game)
    assert run.camera.shake_scale == 0.25
    game.open_hub()
    hub = game.stack.top
    assert isinstance(hub, HubState) and hub.camera.shake_scale == 0.25
    game.settings["screen_shake"] = 0.5
    game.apply_settings()
    assert hub.camera.shake_scale == 0.5


def test_m8_4_damage_numbers_setting():
    game = _m8_game()
    run = _m8_start(game)
    pos = run.player.pos + Vector2(30, 0)
    game.settings["damage_numbers"] = False
    game.apply_settings()
    n = run.damage_numbers.count
    run._on_damage_dealt(5, pos=pos)
    assert run.damage_numbers.count == n
    game.settings["damage_numbers"] = True
    game.apply_settings()
    run._on_damage_dealt(5, pos=pos)
    assert run.damage_numbers.count == n + 1


def test_m8_4_mute_toggles_everywhere_and_emits(tmp_path):
    from solhvorf.states.main_menu import MainMenuState
    path = tmp_path / "save.json"
    game = _m8_game(path)
    log = _record(game, "settings_changed")
    game.stack.switch(MainMenuState(game))
    tap(game, "m")
    assert game.settings["muted"] is True and _disk(path)["settings"]["muted"] is True
    assert log[-1][1]["settings"]["muted"] is True
    assert isinstance(game.stack.top, MainMenuState) and len(game.stack) == 1
    _m8_start(game)
    tap(game, "m")
    assert game.settings["muted"] is False and _disk(path)["settings"]["muted"] is False
    assert log[-1][1]["settings"]["muted"] is False
    # „Hljóð af“ í stillingunum
    game.stack.switch(MainMenuState(game))
    for _ in range(3):                 # M9-2: Stillingar eru 4. hnappurinn
        tap(game, "s")
    tap(game, "return")
    settings = game.stack.top
    _m84_focus(game, settings, "muted")
    tap(game, "d")
    assert game.settings["muted"] is True and _disk(path)["settings"]["muted"] is True
    assert log[-1][1]["settings"]["muted"] is True
    tap(game, "m")                                   # M víxlar líka inni í stillingunum
    game.step_frame(FIXED_DT, [])
    assert game.settings["muted"] is False and settings.widgets[3].value is False


def test_m8_4_f11_and_fullscreen_row_headless(tmp_path):
    path = tmp_path / "save.json"
    game, settings = _m84_menu_settings(path)
    size = game.screen.get_size()
    tap(game, "f11")
    assert game.settings["fullscreen"] is True and _disk(path)["settings"]["fullscreen"] is True
    _m84_focus(game, settings, "fullscreen")
    tap(game, "return")
    assert game.settings["fullscreen"] is False
    assert _disk(path)["settings"]["fullscreen"] is False
    assert game.screen.get_size() == size


def test_m8_4_vsync_row_headless(tmp_path):
    path = tmp_path / "save.json"
    game, settings = _m84_menu_settings(path)
    screen = game.screen
    _m84_focus(game, settings, "vsync")
    tap(game, "d")
    assert game.settings["vsync"] is False and _disk(path)["settings"]["vsync"] is False
    tap(game, "a")
    assert game.settings["vsync"] is True and _disk(path)["settings"]["vsync"] is True
    assert game.screen is screen and game.screen.get_size() == WINDOW
    _steps(game, 2)


def test_m8_4_settings_persist_between_games(tmp_path):
    from solhvorf.game import Game
    path = tmp_path / "save.json"
    game, settings = _m84_menu_settings(path)
    tap(game, "d")
    _m84_focus(game, settings, "show_fps")
    tap(game, "return")
    tap(game, "escape")
    game.close()
    game2 = Game(headless=True, save_path=path)
    assert abs(game2.settings["master_volume"] - 0.85) < 1e-9
    assert game2.settings["show_fps"] is True and game2.show_fps is True


def test_m8_4_mouse_toggle_slider_and_hover_focus():
    game, settings = _m84_menu_settings()
    w = settings.widgets
    _m84_motion(game, w[2].rect.center)
    assert settings.focus == 2 and w[2].focused
    assert sum(x.focused for x in w) == 1
    _m84_click(game, w[7].switch_rect().center)
    assert game.settings["show_fps"] is True and game.show_fps is True
    _m84_click(game, w[7].rect.center)
    assert game.settings["show_fps"] is False
    _m84_click(game, w[0].track_rect().center)
    assert abs(w[0].value - 50) <= 3
    assert abs(game.settings["master_volume"] - w[0].value / 100) < 1e-9
    # Dráttur eftir brautinni
    track = w[1].track_rect()
    start = (track.left + 5, track.centery)
    _m84_motion(game, start)
    _m84_down(game, start)
    _m84_motion(game, (track.right - 1, track.centery))
    assert w[1].value == 100 and game.settings["sfx_volume"] == 1.0
    _m84_motion(game, (track.left, track.centery))
    assert w[1].value == 0 and game.settings["sfx_volume"] == 0.0
    _m84_up(game, (track.left, track.centery))
    _m84_motion(game, (track.centerx, track.centery))
    assert game.settings["sfx_volume"] == 0.0        # ekki lengur dregið


def test_m8_4_draw_from_menu_and_pause_with_focus_border(run_game):
    game, settings = _m84_menu_settings()
    _steps(game, 4)
    focus = pygame.Color(UI["focus"])[:3]
    r0, r1 = settings.widgets[0].rect, settings.widgets[1].rect
    assert tuple(game.screen.get_at((r0.left, r0.centery)))[:3] == focus
    assert tuple(game.screen.get_at((r1.left, r1.centery)))[:3] != focus
    s2 = _m84_pause_settings(run_game)
    tap(run_game, "s")
    tap(run_game, "s")
    _steps(run_game, 4)
    r = s2.widgets[2].rect
    assert tuple(run_game.screen.get_at((r.left, r.centery)))[:3] == focus
    assert tuple(run_game.screen.get_at((r.right - 1, r.top)))[:3] == focus


def test_m8_4_smoke_3000_returns_zero():
    from solhvorf.game import Game
    assert Game(headless=True).run(smoke_steps=3000) == 0


# ── M8-4 (leiðrétting 1): smoke-stýringin (Game.smoke_tick) ──────

def test_m8_4_smoke_tick_from_menu_with_settings_starts_run():
    from solhvorf.states.main_menu import MainMenuState
    from solhvorf.states.run import RunState
    from solhvorf.states.settings import SettingsState
    game = _m8_game()
    game.smoke = True
    game._track_smoke()
    game.stack.switch(MainMenuState(game))
    game.stack.push(SettingsState(game))
    assert game.smoke_tick() == "new_run"
    assert len(game.stack) == 1 and isinstance(game.stack.top, RunState)
    assert game.smoke_runs == 1 and game.smoke_mode() == "boss"
    assert game.stack.top.ctx.biome_index == 1


def test_m8_4_smoke_tick_leaves_pause_once_then_closes_it():
    from solhvorf.states.pause import PauseState
    game = _m8_game()
    game.smoke = True
    game._track_smoke()
    game.start_run()
    run = game.stack.top
    tap(game, "escape")
    pause = game.stack.top
    assert isinstance(pause, PauseState)
    assert game.smoke_tick() == "wait_overlay"
    assert game.stack.top is pause and len(game.stack) == 2
    assert game.smoke_tick() == "hall"              # run 1: Boss-hamur
    assert game.stack.top is run and len(game.stack) == 1


def test_m8_4_smoke_modes_and_boss_steps():
    from solhvorf.states.rune_choice import RuneChoiceState
    game = _m8_game()
    game.smoke = True
    game._track_smoke()
    assert [game.smoke_mode(n) for n in (1, 2, 3, 4)] == ["boss", "explore", "boss", "explore"]
    game.start_run()
    run = game.stack.top
    assert game.smoke_tick() == "hall"
    _steps(game, 3)
    assert run.ctx.boss_fight and run.boss is not None
    assert game.smoke_tick() == "kill"
    n = 0
    while not isinstance(game.stack.top, RuneChoiceState) and n < 2000:
        game.step_frame(FIXED_DT, [])
        n += 1
    assert isinstance(game.stack.top, RuneChoiceState)
    assert game.smoke_tick() == "wait_overlay"
    assert game.smoke_tick() == "stairs"            # rúnavalinu lokað og haldið áfram
    _steps(game, 2)
    assert run.ctx.biome_index == 2
    assert game.smoke_stats["mode_runs"] == {"boss": 1, "explore": 0}
    lines = game.smoke_report_lines()
    from solhvorf import strings
    assert strings.SMOKE_REPORT["mode_runs"]["boss"].format(n=1) in lines
    assert strings.SMOKE_REPORT["mode_runs"]["explore"].format(n=0) in lines
    game.start_run()
    assert game.smoke_mode() == "explore"
    assert game.smoke_tick() == "skip_room"


# ── M9-1: hljóð í Game, BootState, FEEL og valmyndum ─────────────

def _m9_audio_game(load=True):
    from solhvorf.game import Game
    game = Game(headless=True, audio=True)
    assert game.audio.enabled
    if load:
        assert game.audio.load_all() == 33
    return game


def _m9_record_play(game):
    """Skráir hvert kall á game.audio.play (og spilar áfram)."""
    calls = []
    real = game.audio.play

    def play(sound_id):
        calls.append(sound_id)
        return real(sound_id)

    game.audio.play = play
    return calls


def _m9_unlock_all(game):
    """Öll achievements opin fyrirfram: FEEL-prófin heyra þá aðeins sín hljóð
    (M9-2: opnun achievement spilar `rune`)."""
    for entry in game.save_data["achievements"].values():
        entry["unlocked"] = True


@pytest.fixture
def m9_run_game():
    from solhvorf.states.run import RunState
    game = _m9_audio_game()
    game.stack.switch(RunState(game), seed=WORLD["fallback_seed"])
    yield game
    game.audio.stop()


def test_m9_game_audio_flags():
    from solhvorf.audio.audio import AudioManager
    from solhvorf.game import Game
    g = Game(headless=True)
    assert isinstance(g.audio, AudioManager) and g.audio.enabled is False
    g2 = Game(headless=True, audio=True)
    assert g2.audio.enabled is True
    assert pygame.mixer.get_init() == (22050, -16, 1)
    g3 = Game(headless=True, audio=False)
    assert g3.audio.enabled is False


def _m9_boot(game):
    from solhvorf.states.boot import BootState
    boot = BootState(game)
    game.stack.switch(boot)
    return boot


def _m9_run_boot(game, boot, limit=500):
    n = 0
    while not boot.done and n < limit:
        game.step_frame(FIXED_DT, [])
        n += 1
    return n


def test_m9_boot_progress_and_main_menu(game):
    from solhvorf.sprites import SPRITES
    from solhvorf.states.main_menu import MainMenuState
    boot = _m9_boot(game)
    assert boot.progress == 0.0 and not boot.done
    assert len(boot.items) == len(SPRITES)              # null-hamur: engin hljóð
    seen = []
    while not boot.done:
        game.step_frame(FIXED_DT, [])
        seen.append(boot.progress)
    assert seen == sorted(seen) and seen[-1] == 1.0
    assert len(seen) == len(SPRITES)                    # eitt atriði í hverju update
    assert isinstance(game.stack.top, MainMenuState)
    assert boot.sound_build_s == 0.0 and game.audio.sounds == {}


def test_m9_boot_builds_33_sounds_under_3_s():
    from solhvorf.audio import sounds
    from solhvorf.sprites import SPRITES
    from solhvorf.states.main_menu import MainMenuState
    game = _m9_audio_game(load=False)
    sounds.clear_cache()
    boot = _m9_boot(game)
    assert len(boot.items) == len(SPRITES) + 33
    _m9_run_boot(game, boot)
    assert boot.done and isinstance(game.stack.top, MainMenuState)
    assert len(game.audio.sounds) == 33
    assert 0.0 < boot.sound_build_s < 3.0
    game.audio.stop()


def test_m9_boot_on_done_and_no_input(game):
    from solhvorf.states.boot import BootState
    done = []
    boot = BootState(game)
    game.stack.switch(boot, on_done=lambda: done.append(True))
    tap(game, "return")
    tap(game, "escape")
    _m9_run_boot(game, boot)
    assert done == [True] and game.stack.top is boot


def test_m9_boot_bar_drawn_and_fills(game):
    from solhvorf.config import COLORS, UI
    boot = _m9_boot(game)
    surf = pygame.Surface(WINDOW)
    boot.draw(surf, 0.0)
    x, y, w, h = 400, 400, 480, 12
    panel, line, fill = (pygame.Color(UI["panel"]), pygame.Color(UI["line"]),
                         pygame.Color(COLORS["focus"]))
    assert surf.get_at((x, y)) == line and surf.get_at((x + w - 1, y + h - 1)) == line
    assert surf.get_at((x + w, y + h // 2)) != line       # stikan er 480 × 12
    assert surf.get_at((x + w // 2, y + h)) != line
    assert surf.get_at((x + 10, y + h // 2)) == panel
    half = len(boot.items) // 2
    for _ in range(half):
        game.step_frame(FIXED_DT, [])
    assert 0.4 < boot.progress < 0.6
    boot.draw(surf, 0.0)
    assert surf.get_at((x + 10, y + h // 2)) == fill
    assert surf.get_at((x + int(w * 0.3), y + h // 2)) == fill
    assert surf.get_at((x + int(w * 0.9), y + h // 2)) == panel


def test_m9_run_uses_boot_first(monkeypatch):
    """Game.run() án smoke: BootState fyrst (lykkjan stöðvuð strax)."""
    from solhvorf.game import Game
    from solhvorf.states.boot import BootState
    game = Game(headless=True)
    seen = []

    def step(frame_dt, events):
        seen.append(type(game.stack.top).__name__)
        game.running = False

    monkeypatch.setattr(game, "step_frame", step)
    class _Clock:
        def tick(self, *_):
            return 16

        def get_fps(self):
            return 60.0

    monkeypatch.setattr(game, "clock", _Clock())
    assert game.run() == 0
    assert seen == [BootState.__name__]


# ── FEEL: hvert hljóð einu sinni per atburð ──
def test_m9_feel_melee_hit_plays_hit_once(m9_run_game):
    run, d = _draugur_ahead(m9_run_game)
    calls = _m9_record_play(m9_run_game)
    m9_run_game.step_frame(FIXED_DT, [_mouse(pygame.MOUSEBUTTONDOWN, 1, _screen_of(run, d.pos))])
    assert d.hp == 12
    assert calls.count("hit") == 1
    assert "swing" in calls
    assert m9_run_game.audio.counts.get("hit") == 1


def test_m9_feel_crit_enemy_die_dash_flare_ignite(m9_run_game):
    _m9_unlock_all(m9_run_game)
    run = m9_run_game.stack.top
    calls = _m9_record_play(m9_run_game)
    bus = m9_run_game.events
    run.player.take_damage(1, "lava")
    bus.flush()
    assert calls.count("player_hurt") == 1
    calls.clear()
    run.player.iframes_ms = 0.0
    bus.emit("damage_dealt", amount=24, crit=True, source=run.player,
             pos=Vector2(run.player.pos), target=None)
    bus.flush()
    assert calls == ["crit"]
    calls.clear()
    bus.emit("enemy_killed", enemy_id="draugur", elite=False, pos=Vector2(run.player.pos))
    bus.flush()
    assert calls == ["enemy_die"]
    calls.clear()
    bus.emit("enemy_killed", enemy_id="draugur", elite=True, pos=Vector2(run.player.pos))
    bus.flush()
    assert calls == ["explosion"]
    calls.clear()
    run.player.move_input = Vector2(1, 0)
    assert run.player.dash()
    bus.flush()
    assert calls == ["dash"]
    calls.clear()
    run.player.lantern.oil = 100.0
    assert run.player.flare()
    bus.flush()
    assert calls.count("flare") == 1
    calls.clear()
    b = run.braziers[0]
    bus.emit("brazier_changed", pos=Vector2(b.pos), lit=True)
    bus.flush()
    assert calls == ["ignite"]
    calls.clear()
    bus.emit("brazier_changed", pos=Vector2(b.pos), lit=False)
    bus.flush()
    assert calls == ["snuff"]


def test_m9_feel_boss_phase_petrify_boss_die(m9_run_game):
    _m9_unlock_all(m9_run_game)
    calls = _m9_record_play(m9_run_game)
    bus = m9_run_game.events
    bus.emit("boss_phase", boss_id="natttroll", phase=2)
    bus.flush()
    assert calls == ["boss_phase"]
    calls.clear()
    bus.emit("daybreak", boss_id="natttroll")
    bus.flush()
    assert calls == ["petrify"]
    calls.clear()
    bus.emit("boss_defeated", boss_id="natttroll", no_hit=False, oil_left=10)
    bus.flush()
    assert calls == ["boss_die"]


def test_m9_feel_without_audio_still_works(run_game):
    """Null-hamur: FEEL virkar óbreytt og ekkert kastar."""
    run = run_game.stack.top
    run.hit_stop_ms = 0.0
    run.player.lantern.oil = 100.0
    assert run.player.flare()
    run_game.events.flush()
    assert run.hit_stop_ms == 60
    assert run_game.audio.counts == {}


def test_m9_telegraph_event_on_draugur_windup(run_game):
    run, d = _draugur_ahead(run_game)
    log = _record(run_game, "telegraph")
    n = 0
    while d.fsm.state != "windup" and n < 300:
        d.pos = run.player.pos + Vector2(14, 0)
        d.prev_pos = Vector2(d.pos)
        run_game.step_frame(FIXED_DT, [])
        n += 1
    assert d.fsm.state == "windup"
    run_game.events.flush()
    assert ("telegraph", {"source_id": "draugur"}) in log


def test_m9_telegraph_event_on_boss_telegraph(run_game):
    run = run_game.stack.top
    boss = run.spawn_boss("natttroll", run.player.pos + Vector2(60, 0))
    log = _record(run_game, "telegraph")
    boss.pattern = boss.choose_pattern()
    boss.fsm.set_state("telegraph")
    run_game.events.flush()
    assert log == [("telegraph", {"source_id": "natttroll"})]


def test_m9_shadow_appeared_event(run_game):
    from solhvorf.config import LAMP
    run = run_game.stack.top
    log = _record(run_game, "shadow_appeared")
    run.player.lantern.spend(run.player.lantern.oil, "debug")
    run_game.step_frame(FIXED_DT, [])
    assert run._shadow_ms is not None
    run._shadow_ms = LAMP["shadow_delay_ms"] - 1.0
    run_game.step_frame(FIXED_DT, [])
    run_game.step_frame(FIXED_DT, [])
    assert run.shadow is not None
    assert len(log) == 1


def test_m9_shadow_plays_shadow_sound(m9_run_game):
    m9_run_game.events.emit("shadow_appeared")
    m9_run_game.events.flush()
    assert m9_run_game.audio.counts.get("shadow") == 1


# ── Valmyndir ──
def test_m9_menu_sounds_move_select_back():
    from solhvorf.states.main_menu import MainMenuState
    from solhvorf.states.settings import SettingsState
    game = _m9_audio_game()
    game.stack.switch(MainMenuState(game))
    counts = game.audio.counts
    tap(game, "s")
    assert counts.get("ui_move") == 1
    tap(game, "s")                      # M9-2: Stillingar eru 4. hnappurinn
    tap(game, "s")
    tap(game, "return")
    assert isinstance(game.stack.top, SettingsState)
    assert counts.get("ui_select") == 1
    _steps(game, 3)
    tap(game, "escape")
    assert isinstance(game.stack.top, MainMenuState)
    assert counts.get("ui_back") == 1
    game.audio.stop()


def test_m9_menu_and_hub_have_no_music(m9_run_game):
    from solhvorf.states.hub import HubState
    audio = m9_run_game.audio
    m9_run_game.events.flush()
    assert audio.music == "drone_hraun"                 # floor_entered 1. hæðar
    m9_run_game.stack.switch(HubState(m9_run_game))
    assert audio.music is None


def test_m9_pause_esc_plays_ui_back(m9_run_game):
    from solhvorf.states.pause import PauseState
    tap(m9_run_game, "escape")
    assert isinstance(m9_run_game.stack.top, PauseState)
    _steps(m9_run_game, 3)
    tap(m9_run_game, "s")
    assert m9_run_game.audio.counts.get("ui_move") == 1
    tap(m9_run_game, "escape")
    assert m9_run_game.audio.counts.get("ui_back") == 1


def test_m9_settings_master_slider_changes_volume_now():
    from solhvorf.states.main_menu import MainMenuState
    game = _m9_audio_game()
    game.stack.switch(MainMenuState(game))
    for _ in range(3):                  # M9-2: Stillingar eru 4. hnappurinn
        tap(game, "s")
    tap(game, "return")
    settings = game.stack.top
    assert settings.keys[settings.focus] == "master_volume"
    assert game.audio.play("shadow")
    ch = game.audio.last_channel
    s = game.settings
    assert ch.get_volume() == pytest.approx(s["sfx_volume"] * s["master_volume"], abs=0.02)
    before = s["master_volume"]
    tap(game, "a")
    assert s["master_volume"] == pytest.approx(before - 0.05)
    assert ch.get_volume() == pytest.approx(s["sfx_volume"] * s["master_volume"], abs=0.02)
    game.audio.stop()


def test_m9_m_key_mutes(m9_run_game):
    audio = m9_run_game.audio
    m9_run_game.events.flush()
    for _ in range(40):
        m9_run_game.step_frame(FIXED_DT, [])
    music = pygame.mixer.Channel(0)
    assert music.get_volume() > 0.1
    tap(m9_run_game, "m")
    assert m9_run_game.settings["muted"] is True
    assert music.get_volume() == pytest.approx(0.0, abs=0.01)
    assert audio.play("hit") is False
    tap(m9_run_game, "m")
    assert m9_run_game.settings["muted"] is False
    assert audio.play("hit") is True


# ── Smoke með hljóði ──
def test_m9_smoke_with_audio_plays_sounds():
    from solhvorf import strings
    from solhvorf.game import Game
    game = Game(headless=True, audio=True)
    assert game.run(smoke_steps=1500) == 0
    assert len(game.audio.sounds) == 33
    assert sum(game.audio.counts.values()) > 0
    assert strings.SMOKE_REPORT["sounds_loaded"].format(n=33) in game.smoke_report_lines()


def test_m9_smoke_when_mixer_fails(monkeypatch):
    from solhvorf import strings
    from solhvorf.game import Game

    def boom(*a, **k):
        raise pygame.error("ekkert hljóðkort")
    monkeypatch.setattr(pygame.mixer, "get_init", lambda: None)
    monkeypatch.setattr(pygame.mixer, "quit", lambda: None)
    monkeypatch.setattr(pygame.mixer, "init", boom)
    game = Game(headless=True, audio=True)
    assert game.audio.enabled is False
    assert game.run(smoke_steps=1500) == 0
    assert game.audio.enabled is False and game.audio.counts == {}
    assert strings.SMOKE_REPORT["sounds_loaded"].format(n=0) in game.smoke_report_lines()


# ── M9-2: achievements, tölfræði, toast og skjáirnir ─────────────

def _m92_run(game):
    from solhvorf.states.run import RunState
    game.stack.switch(RunState(game), seed=WORLD["fallback_seed"])
    game.events.flush()
    return game.stack.top


def _m92_die(game, run, source="lava"):
    from solhvorf.states.game_over import GameOverState
    run.player.iframes_ms = 0
    run.player.take_damage(1000, source)
    for _ in range(400):
        game.step_frame(FIXED_DT, [])
        if isinstance(game.stack.top, GameOverState):
            break
    assert isinstance(game.stack.top, GameOverState)
    _steps(game, 3)


def _m92_full_save(game):
    from solhvorf import strings
    from solhvorf.meta.achievements import ACHIEVEMENTS
    data = game.save_data
    for aid in ACHIEVEMENTS:
        data["achievements"][aid].update(unlocked=True, date="2026-12-21T16:42:10")
    s = data["stats"]
    s.update(runs_started=120, runs_won=14, total_kills=4821, total_silver=99999,
             playtime_s=123456.7, best_time_s=754.3, highest_biome=3, damage_dealt=987654,
             hearts_lost=1234, dashes=40000, iframe_dodges=777, dark_kills=999,
             braziers_lit=321, flares=210, oil_stolen_back=55)
    s["kills_by_enemy"] = {e: 100 + i for i, e in enumerate(strings.ENEMY_NAMES)}
    s["bosses_defeated"] = {"natttroll": 30, "jolakottur": 20, "gryla": 14}
    s["deaths_by_source"] = {"lava": 12, "gryla": 40, "draugur": 9, "skuggabaldur": 3}
    s["runs_by_weapon"] = {"atgeir": 50, "sax": 30, "slongva": 25, "stafur": 15}
    s["wins_by_weapon"] = {"atgeir": 5, "sax": 4, "slongva": 3, "stafur": 2}
    weapons = ("atgeir", "sax", "slongva", "stafur")
    results = ("victory", "death", "abandoned")
    data["run_history"] = [
        {"date": f"2026-12-{(i % 28) + 1:02d}T{i % 24:02d}:{(7 * i) % 60:02d}:10",
         "weapon": weapons[i % 4], "result": results[i % 3], "biome_reached": 1 + i % 3,
         "rooms_cleared": i, "time_s": 300.0 + 97 * i, "kills": 10 * i, "silver": 37 * i,
         "runes": ["fe"], "seed": i, "killed_by": "lava" if i % 3 == 1 else None}
        for i in range(20)]


def test_m92_game_has_managers_headless():
    from solhvorf.game import Game
    from solhvorf.meta.achievements import AchievementManager
    from solhvorf.meta.stats import StatsTracker
    game = Game(headless=True)
    assert isinstance(game.achievements, AchievementManager)
    assert isinstance(game.stats, StatsTracker)
    assert game.stats.stats is game.save_data["stats"]
    assert game.toasts == []


def test_m92_real_run_brazier_unlocks_first_light_and_sound():
    game = _m9_audio_game()
    calls = _m9_record_play(game)
    run = _m92_run(game)
    assert game.save_data["stats"]["runs_started"] == 1
    run.braziers[0].ignite()
    _steps(game, 1)
    assert game.achievements.unlocked("first_light")
    assert game.toasts == ["first_light"]
    assert "rune" in calls
    assert game.save_data["stats"]["braziers_lit"] == 1
    game.audio.stop()


def test_m92_real_death_adds_history_entry(game):
    run = _m92_run(game)
    _m92_die(game, run, "lava")
    h = game.stats.history
    assert len(h) == 1
    assert h[0]["result"] == "death" and h[0]["killed_by"] == "lava"
    assert h[0]["seed"] == WORLD["fallback_seed"] and h[0]["weapon"] == "atgeir"
    assert game.save_data["stats"]["deaths_by_source"] == {"lava": 1}


def test_m92_run_ended_saved_to_disk_with_stats(tmp_path):
    path = tmp_path / "save" / "save.json"
    game = _m8_game(path)
    run = _m92_run(game)
    _m92_die(game, run, "lava")
    disk = _disk(path)
    assert len(disk["run_history"]) == 1
    assert disk["run_history"][0]["result"] == "death"
    assert disk["stats"]["runs_started"] == 1
    assert disk["stats"]["deaths_by_source"] == {"lava": 1}


def test_m92_unlock_saved_immediately_and_survives_restart(tmp_path):
    from solhvorf.game import Game
    path = tmp_path / "save.json"
    game = _m8_game(path)
    game.events.emit("brazier_changed", pos=(0, 0), lit=True)
    game.events.flush()
    entry = _disk(path)["achievements"]["first_light"]
    assert entry["unlocked"] is True and entry["date"]
    game2 = Game(headless=True, save_path=path)
    assert game2.achievements.unlocked("first_light")
    assert game2.achievements.count() == 1


def test_m92_purchase_unlock_saved(tmp_path):
    from solhvorf.config import GARMENTS
    path = tmp_path / "save.json"
    game = _m8_game(path, silver=100000)
    for gid, cfg in GARMENTS.items():
        for _ in cfg["costs"]:
            assert game.meta.buy_garment(gid)
            game.events.flush()
    disk = _disk(path)
    assert disk["achievements"]["knitting"]["unlocked"] is True
    assert disk["achievements"]["knitting"]["progress"] == 17


def _m92_unlock(game, *aids):
    for aid in aids:
        game.achievements.unlock(aid)
    game.events.flush()


def _m92_pixel(game, xy):
    return tuple(game.screen.get_at(xy))[:3]


def _rgb_of(c):
    return tuple(pygame.Color(c))[:3]


def test_m92_toast_lasts_3000_ms_and_draws_on_top(menu_game):
    from solhvorf.config import UI
    _m92_unlock(menu_game, "first_light")
    assert menu_game.toasts == ["first_light"]
    step = 1 / 60
    frames = 0
    while frames * step * 1000 < 500:
        menu_game.step_frame(step, [])
        frames += 1
    # Rammi (440, 20, 400 × 56) í ok-lit; bakgrunnur panel.
    assert _m92_pixel(menu_game, (440, 48)) == _rgb_of(UI["ok"])
    assert _m92_pixel(menu_game, (839, 48)) == _rgb_of(UI["ok"])
    assert _m92_pixel(menu_game, (640, 20)) == _rgb_of(UI["ok"])
    assert _m92_pixel(menu_game, (640, 75)) == _rgb_of(UI["ok"])
    assert _m92_pixel(menu_game, (445, 70)) == _rgb_of(UI["panel"])
    while menu_game.toasts:
        menu_game.step_frame(step, [])
        frames += 1
        assert frames < 400
    assert frames * step * 1000 == pytest.approx(3000, abs=2 * step * 1000)
    menu_game.step_frame(step, [])
    assert _m92_pixel(menu_game, (440, 48)) != _rgb_of(UI["ok"])


def test_m92_two_toasts_in_sequence_6000_ms(menu_game):
    _m92_unlock(menu_game, "first_light", "daybreak")
    assert menu_game.toasts == ["first_light", "daybreak"]
    for _ in range(170):                       # 170 × 1/60 s ≈ 2833 ms
        menu_game.step_frame(1 / 60, [])
    assert menu_game.toasts[0] == "first_light"
    for _ in range(20):
        menu_game.step_frame(1 / 60, [])
    assert menu_game.toasts == ["daybreak"]
    for _ in range(170):
        menu_game.step_frame(1 / 60, [])
    assert menu_game.toasts == ["daybreak"]
    for _ in range(20):
        menu_game.step_frame(1 / 60, [])
    assert menu_game.toasts == []


def test_m92_toast_in_hub_and_during_pause(game):
    from solhvorf.config import UI
    from solhvorf.states.hub import HubState
    from solhvorf.states.pause import PauseState
    game.stack.switch(HubState(game))
    _m92_unlock(game, "dancer")
    for _ in range(20):
        game.step_frame(1 / 60, [])
    assert _m92_pixel(game, (440, 48)) == _rgb_of(UI["ok"])
    game.toasts.clear()
    run = _m92_run(game)
    tap(game, "escape")
    assert isinstance(game.stack.top, PauseState)
    _m92_unlock(game, "master")
    for _ in range(20):
        game.step_frame(1 / 60, [])
    assert _m92_pixel(game, (440, 48)) == _rgb_of(UI["ok"])
    for _ in range(200):                       # tíminn líður í pásu
        game.step_frame(1 / 60, [])
    assert game.toasts == []
    assert isinstance(game.stack.top, PauseState) and run is game.stack.states[0]


def test_m92_draw_toast_slide_and_fade():
    from solhvorf.ui.hud import toast_alpha, toast_offset
    assert toast_offset(0) < -50 and toast_offset(100) < 0 and toast_offset(200) == 0
    assert toast_alpha(0) == 255 and toast_alpha(2700) == 255
    assert 0 < toast_alpha(2850) < 255 and toast_alpha(3000) == 0


def test_m92_menu_opens_achievements_and_stats_overlays(menu_game):
    from solhvorf.states.achievements import AchievementsState
    from solhvorf.states.main_menu import MainMenuState
    from solhvorf.states.stats import StatsState
    menu = menu_game.stack.top
    tap(menu_game, "s")
    tap(menu_game, "return")
    assert isinstance(menu_game.stack.top, AchievementsState)
    assert len(menu_game.stack) == 2 and menu_game.stack.top.is_overlay
    _steps(menu_game, 2)
    tap(menu_game, "escape")
    assert len(menu_game.stack) == 1 and menu_game.stack.top is menu
    tap(menu_game, "s")
    tap(menu_game, "return")
    assert isinstance(menu_game.stack.top, StatsState) and len(menu_game.stack) == 2
    _steps(menu_game, 2)
    tap(menu_game, "escape")
    assert isinstance(menu_game.stack.top, MainMenuState) and len(menu_game.stack) == 1


def _m92_card_text_inside(game, state):
    from solhvorf.meta.achievements import ACHIEVEMENTS
    from solhvorf.states.achievements import card_rect
    for i, aid in enumerate(ACHIEVEMENTS):
        rect = card_rect(i)
        lines = state.card_lines(aid)
        assert lines[0][0]                                      # nafnið
        for text, pos, size, align in lines:
            img = game.assets.font(size).render(text, True, (255, 255, 255))
            r = img.get_rect()
            setattr(r, align, pos)
            assert rect.contains(r), (aid, text, r, rect)
    return True


def test_m92_achievements_screen_empty_and_full(game):
    from solhvorf.meta.achievements import ACHIEVEMENTS
    from solhvorf.states.achievements import AchievementsState, card_rect
    from solhvorf.states.main_menu import MainMenuState
    game.stack.switch(MainMenuState(game))
    state = AchievementsState(game)
    game.stack.push(state)
    _steps(game, 2)
    assert _m92_card_text_inside(game, state)
    assert state.footer("first_light") == ""
    assert state.footer("dancer") == "0 / 100"
    assert card_rect(5).topleft == (240 + 203, 150 + 106)
    assert card_rect(15).bottomright == (240 + 3 * 203 + 190, 150 + 3 * 106 + 96)
    # Full vistun: öll opin, dagsetning neðst.
    _m92_full_save(game)
    _steps(game, 2)
    assert game.achievements.count() == len(ACHIEVEMENTS) == 16
    assert state.footer("dancer") == "21.12.2026"
    assert _m92_card_text_inside(game, state)
    game.save_data["achievements"]["thief_caught"].update(unlocked=False, progress=3)
    assert state.footer("thief_caught") == "3 / 10"
    assert _m92_card_text_inside(game, state)
    _steps(game, 1)


def test_m92_wrap_text_ellipsis_stays_inside():
    from solhvorf.render.assets import AssetFactory
    from solhvorf.states.achievements import fit_text, wrap_text
    font = AssetFactory().font(16)
    text = "Dreptu 10 tilbera eða Kertasníka sem eru með stolið lýsi (samtals). " * 3
    lines = wrap_text(font, text, 120, 2)
    assert len(lines) == 2 and lines[-1].endswith("…")
    assert all(font.size(line)[0] <= 120 for line in lines)
    assert fit_text(font, "abc", 500) == "abc"
    assert font.size(fit_text(font, "x" * 200, 50))[0] <= 50


def test_m92_stats_screen_empty_full_and_scroll(game):
    from solhvorf.states.main_menu import MainMenuState
    from solhvorf.states.stats import STAT_KEYS, StatsState
    from solhvorf.ui import layout
    game.stack.switch(MainMenuState(game))
    state = StatsState(game)
    game.stack.push(state)
    _steps(game, 2)
    assert len(STAT_KEYS) == 20
    assert state.history_rows() == []
    lines = state.stat_lines()
    assert len(lines) == 20
    assert dict(lines)["Besti sigurtími"] == "–"
    assert dict(lines)["Lengst náð"] == "–"
    assert dict(lines)["Spilatími"] == "0:00:00"
    tap(game, "s")
    assert state.scroll == 0
    _m92_full_save(game)
    _steps(game, 2)
    lines = dict(state.stat_lines())
    assert lines["Spilatími"] == "34:17:36"
    assert lines["Besti sigurtími"] == "12:34"
    assert lines["Lengst náð"] == "Grýluhellir"
    assert lines["Bosses sigraðir (per Boss)"].startswith("Nátttröllið 30 · ")
    assert lines["Runs per vopn"].startswith("Atgeir 50 · Sax 30")
    # Ekkert fer út fyrir vinstri dálkinn.
    spec = layout.STATS["left"]
    font = game.assets.font(spec["size"])
    width = spec["x"][1] - spec["x"][0]
    for label, value in state.stat_lines():
        assert font.size(label)[0] + spec["gap"] + font.size(value)[0] <= width
    vis = state.visible_rows()
    assert 0 < vis < 20
    assert state.max_scroll() == 20 - vis
    assert len(state.history_rows()) == vis
    for _ in range(30):
        tap(game, "s")
    assert state.scroll == state.max_scroll()
    assert state.history_rows()[-1][0]["silver"] == str(37 * 19)     # elsta neðst
    for _ in range(30):
        tap(game, "w")
    assert state.scroll == 0
    cells, result = state.history_rows()[0]
    assert result == "victory" and cells["result"] == "Sigur"
    assert cells["date"] == "01.12. 00:00" and cells["floor"] == "1. hæð"
    assert len(game.stack) == 2
    tap(game, "escape")
    assert len(game.stack) == 1


def test_m92_smoke_6000_has_history():
    from solhvorf import strings
    from solhvorf.game import Game
    game = Game(headless=True)
    assert game.run(smoke_steps=6000) == 0
    assert len(game.stats.history) >= 1
    lines = game.smoke_report_lines()
    assert strings.SMOKE_REPORT["run_history"].format(n=len(game.stats.history)) in lines


# ── M9-3: Sunna festist ekki þegar hlið eða hurðir lokast ofan á henni ──
DIR_KEYS = {(0, 1): "s", (0, -1): "w", (1, 0): "d", (-1, 0): "a"}


def _door_dir(room, tiles):
    """Stefna inn í herbergið frá dyra-tile-unum (í hring herbergisins)."""
    ax, ay = tiles[0]
    if ax == room.x - 1:
        return (1, 0)
    if ax == room.x + room.w:
        return (-1, 0)
    if ay == room.y - 1:
        return (0, 1)
    return (0, -1)


def _overlaps_blocked(run):
    from solhvorf.combat.collision import circle_hits_wall
    p, blocked = run.player, run.floor.blocked
    return circle_hits_wall(lambda tx, ty: (tx, ty) in blocked, p.pos.x, p.pos.y, p.radius)


def _hold(game, key, n):
    game.step_frame(FIXED_DT, [kdown(key)])
    _steps(game, n - 1)
    game.step_frame(FIXED_DT, [kup(key)])


def _free_directions(game, run):
    """Fjöldi átta (af fjórum) sem Sunna hreyfist í; hún er sett aftur á sama stað."""
    n = 0
    for key in ("w", "a", "s", "d"):
        start = Vector2(run.player.pos)
        _hold(game, key, 12)
        if (run.player.pos - start).length() > 2.0:
            n += 1
        _place(run, start)
    return n


def _dash_moves(game, run, key):
    _steps(game, round(1000 / MS_PER_STEP))           # dash-cooldown liðinn
    start = Vector2(run.player.pos)
    game.step_frame(FIXED_DT, [kdown(key), kdown("space")])
    _steps(game, 12)
    game.step_frame(FIXED_DT, [kup(key), kup("space")])
    return (run.player.pos - start).length()


def _walk_into_hall(game, run):
    """Hliðið opið; Sunna gengur utan frá inn í salinn (lykillinn haldinn niðri)."""
    run.ctx.seals = 4
    for g in run.boss_gates:
        g.open()
    run._gates_changed()
    inside, outside, d = _gate_axis(run)
    _place(run, _tile_px(outside))
    run.player.iframes_ms = 1e9
    run.player.lantern.drain_mult = 0.0
    key = DIR_KEYS[d]
    game.step_frame(FIXED_DT, [kdown(key)])
    for _ in range(120):
        if run.ctx.boss_fight:
            break
        game.step_frame(FIXED_DT, [])
    game.step_frame(FIXED_DT, [kup(key)])
    assert run.ctx.boss_fight and all(g.closed for g in run.boss_gates)
    return d


@pytest.mark.parametrize("biome_index", [1, 2, 3])
def test_m93_walking_into_boss_hall_never_stuck(game, biome_index):
    from solhvorf.states.run import RunState
    game.stack.switch(RunState(game), seed=WORLD["fallback_seed"], biome_index=biome_index)
    run = game.stack.top
    d = _walk_into_hall(game, run)
    _steps(game, 2)
    assert not _overlaps_blocked(run)
    assert run.in_boss_hall()
    assert _free_directions(game, run) >= 3
    back = DIR_KEYS[(-d[0], -d[1])]
    inward = DIR_KEYS[d]
    assert _dash_moves(game, run, inward) > 20       # Dash virkar inn í salinn
    assert not _overlaps_blocked(run)
    _dash_moves(game, run, back)                     # aftur að hliðinu: stöðvast við það
    assert not _overlaps_blocked(run) and run.in_boss_hall()


def _gated_doors(run):
    """(herbergi, hlið, stefna inn) fyrir hurðir bardaga- og elite-herbergja."""
    out = []
    for room in run.floor.rooms:
        for gate in run.room_gates.get(room.index, ()):
            out.append((room, gate, _door_dir(room, gate.tiles)))
    return out


def _doorway_pos(room, gate, d, depth):
    """Miðja dyranna, `depth` px inn fyrir brún herbergisins (neikvætt = úti)."""
    cx = sum((tx + 0.5) * TILE for tx, _ in gate.tiles) / len(gate.tiles)
    cy = sum((ty + 0.5) * TILE for _, ty in gate.tiles) / len(gate.tiles)
    if d[0]:
        edge = room.x * TILE if d[0] > 0 else (room.x + room.w) * TILE
        return Vector2(edge + d[0] * depth, cy)
    edge = room.y * TILE if d[1] > 0 else (room.y + room.h) * TILE
    return Vector2(cx, edge + d[1] * depth)


def _fresh_run(game, seed=WORLD["fallback_seed"], biome_index=1):
    from solhvorf.states.run import RunState
    game.stack.switch(RunState(game), seed=seed, biome_index=biome_index)
    run = game.stack.top
    run.player.lantern.drain_mult = 0.0
    run.player.iframes_ms = 1e9
    return run


def test_m93_doors_cover_horizontal_and_vertical(game):
    dirs = set()
    for bi in (1, 2, 3):
        run = _fresh_run(game, biome_index=bi)
        dirs |= {d for _, _, d in _gated_doors(run)}
        dirs |= {_door_dir(run.floor.boss_room, g.tiles) for g in run.boss_gates}
    assert any(d[0] for d in dirs) and any(d[1] for d in dirs)


@pytest.mark.parametrize("biome_index", [1, 2, 3])
def test_m93_stopping_in_doorway_when_doors_lock(game, biome_index):
    run = _fresh_run(game, biome_index=biome_index)
    cases = [(room.index, gate.tiles, d) for room, gate, d in _gated_doors(run)]
    assert cases
    seen = set()
    for index, tiles, d in cases:
        if d in seen:
            continue
        seen.add(d)
        run = _fresh_run(game, biome_index=biome_index)
        room = next(r for r in run.floor.rooms if r.index == index)
        gate = next(g for g in run.room_gates[index] if g.tiles == tiles)
        # Miðjan rétt komin inn fyrir brúnina: hringurinn skarast við dyrnar.
        _place(run, _doorway_pos(room, gate, d, 1.0))
        _steps(game, LOCK_STEPS + 1)
        assert all(g.closed for g in run.room_gates[index])
        assert not _overlaps_blocked(run)
        assert room.contains_tile(*run.floor.tile_at(run.player.pos))
        assert _free_directions(game, run) >= 3


def test_m93_close_gates_moves_sunna_in_from_corridor(run_game):
    run = run_game.stack.top
    for room, gate, d in _gated_doors(run):
        gates = run.room_gates[room.index]
        before = _doorway_pos(room, gate, d, -TILE * 0.5)     # á dyra-tile-inu
        _place(run, before)
        run._close_gates(room, gates)
        assert not _overlaps_blocked(run)
        assert room.contains_tile(*run.floor.tile_at(run.player.pos))
        # Stysta leið: aðeins inn eftir stefnu dyranna, rétt inn fyrir brúnina.
        moved = run.player.pos - before
        assert moved.x * d[1] == pytest.approx(0) and moved.y * d[0] == pytest.approx(0)
        assert moved.x * d[0] + moved.y * d[1] > 0
        assert moved.length() <= TILE * 0.5 + run.player.radius + 0.5
        for g in gates:
            g.open()
        run._gates_changed()


def test_m93_stepping_back_out_is_never_locked_out(run_game):
    run = run_game.stack.top
    room, gate, d = _gated_doors(run)[0]
    gates = run.room_gates[room.index]
    _place(run, _doorway_pos(room, gate, d, TILE * 0.5))
    _steps(run_game, 2)                               # læsingin er byrjuð að telja
    back = DIR_KEYS[(-d[0], -d[1])]
    _hold(run_game, back, LOCK_STEPS + 20)            # út í ganginn innan 150 ms
    _steps(run_game, LOCK_STEPS + 2)
    inside = room.contains_tile(*run.floor.tile_at(run.player.pos))
    assert not (any(g.closed for g in gates) and not inside)
    assert not _overlaps_blocked(run)


def test_m93_normal_walk_in_is_not_moved(game, monkeypatch):
    from solhvorf.states.run import RunState

    def walk(patch):
        if patch:
            monkeypatch.setattr(RunState, "_free_from_gates", lambda self, room, gates: None)
        run = _fresh_run(game)
        room, gate, d = _gated_doors(run)[0]
        _place(run, _doorway_pos(room, gate, d, -TILE * 1.5))
        key = DIR_KEYS[d]
        game.step_frame(FIXED_DT, [kdown(key)])
        for _ in range(60):
            if any(g.closed for g in run.room_gates[room.index]):
                break
            game.step_frame(FIXED_DT, [])
        game.step_frame(FIXED_DT, [kup(key)])
        assert all(g.closed for g in run.room_gates[room.index])
        monkeypatch.undo()
        return Vector2(run.player.pos)

    assert walk(False) == walk(True)


# ── M9-3: --benchmark (kafli 27, „Álagspróf“) ──
BENCH_KEYS = {"mean_ms", "p95_ms", "min_fps", "frames", "enemies", "projectiles", "particles"}


def test_m93_run_benchmark_short(tmp_path):
    from collections import Counter
    from solhvorf.config import POOLS
    from solhvorf.game import Game
    from solhvorf.states.run import BENCH_ENEMY_IDS, RunState
    save = tmp_path / "save.json"
    game = Game(headless=True, save_path=save)

    def snapshot():
        return sorted((f.name, f.stat().st_mtime_ns, f.read_bytes()) for f in tmp_path.iterdir())

    before = snapshot()
    result = game.run_benchmark(frames=20, warmup=5)
    assert set(result) == BENCH_KEYS
    assert result["frames"] == 20
    assert result["enemies"] == 150
    assert result["projectiles"] == min(100, POOLS["projectiles"])
    assert result["particles"] == min(1500, POOLS["particles"])
    assert result["mean_ms"] > 0
    assert result["p95_ms"] >= result["mean_ms"] * 0.5
    assert result["min_fps"] > 0
    run = game.stack.top
    assert isinstance(run, RunState)
    assert run.player is not None and not run.player.dead and run._death_ms is None
    assert run.boss is None and not run.ctx.boss_fight
    assert not any(g.closed for g in run.boss_gates)
    assert run.in_boss_hall()
    counts = Counter(e.enemy_id for e in run.enemies if e.alive)
    assert set(counts) == set(BENCH_ENEMY_IDS) and len(BENCH_ENEMY_IDS) == 9
    assert sum(counts.values()) == 150
    assert all(n in (16, 17) for n in counts.values())
    game.close()
    assert snapshot() == before                       # ekkert skrifað á disk


def test_m93_benchmark_enemies_not_near_sunna(game):
    from solhvorf.states.run import BENCH_MIN_PLAYER_DIST, RunState
    game.stack.switch(RunState(game), seed=WORLD["fallback_seed"])
    run = game.stack.top
    run.setup_benchmark(150, 100, 1500)
    assert len(run.enemies) == 150
    assert all((e.pos - run.player.pos).length() >= BENCH_MIN_PLAYER_DIST
               for e in run.enemies)
    assert run.particles.count >= 1500
    assert sum(1 for p in run.projectiles.active if p.alive) >= 100


def test_m93_benchmark_exit_code_threshold():
    from solhvorf.game import BENCH_LIMIT_MS, benchmark_exit_code
    assert BENCH_LIMIT_MS == 16.6
    base = {"frames": 600, "p95_ms": 1.0, "min_fps": 60.0}
    assert benchmark_exit_code({**base, "mean_ms": 16.6}) == 0
    assert benchmark_exit_code({**base, "mean_ms": 16.61}) == 1
    assert benchmark_exit_code({**base, "mean_ms": 3.0}) == 0


@pytest.mark.parametrize("mean,code,verdict", [(9.84, 0, "STENST"), (17.2, 1, "FELLUR")])
def test_m93_main_benchmark_prints_five_lines(monkeypatch, capsys, mean, code, verdict):
    import main as main_module
    from solhvorf.game import Game
    calls = []

    def fake(self, frames=600, warmup=60):
        calls.append((self.headless, self.saves.path, self.audio.enabled))
        return {"mean_ms": mean, "p95_ms": 12.1, "min_fps": 61.3, "frames": 600,
                "enemies": 150, "projectiles": 100, "particles": 1500}

    monkeypatch.setattr(Game, "run_benchmark", fake)
    assert main_module.main(["--benchmark", "--headless"]) == code
    assert calls == [(True, None, False)]             # vistun í minni, hljóð óvirkt
    lines = capsys.readouterr().out.strip().splitlines()[-5:]
    assert lines == [
        "Álagspróf: 150 óvinir, 100 skot, 1500 agnir, 600 rammar",
        f"Meðalrammatími: {mean:.2f} ms",
        "95. hundraðshlutamark: 12.10 ms",
        "Lægsta FPS: 61.3",
        f"Niðurstaða: {verdict} (mörk 16.6 ms)",
    ]


# ── M9-3: dimmari yfirlög yfir aðalvalmynd ──
@pytest.mark.parametrize("module,cls", [("settings", "SettingsState"),
                                        ("achievements", "AchievementsState"),
                                        ("stats", "StatsState")])
def test_m93_list_overlays_dim_main_menu(menu_game, module, cls):
    import importlib
    from solhvorf.ui import layout
    assert layout.LIST_DIM_ALPHA == 232
    game = menu_game
    menu = game.stack.top
    game.screen.fill((0, 0, 0))
    menu.draw(game.screen, 1.0)
    probe = (60, 360)
    before = game.screen.get_at(probe)
    state_cls = getattr(importlib.import_module(f"solhvorf.states.{module}"), cls)
    game.stack.push(state_cls(game))
    game.screen.fill((0, 0, 0))
    game.stack.draw(game.screen, 1.0)
    after = game.screen.get_at(probe)
    for c0, c1 in zip(before[:3], after[:3]):
        assert c1 <= c0 * 0.10 + 3
