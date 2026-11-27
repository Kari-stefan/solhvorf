"""Sameiginlegt fyrir tests/test_state_*.py: innflutningar, fastar, hjálparföll og fixtures.

Fært óbreytt og í sömu röð úr tests/test_state_stack.py (V05). Prófunarskrárnar nota
`from _state_helpers import *`; `__all__` aftast telur upp öll nöfnin, líka þau sem
byrja á `_`. Nafn sem er skilgreint tvisvar (`_floor3`, `_hold`) heldur seinni
skilgreiningunni, eins og í upprunalegu skránni. `ICE_IDS`, `CAVE_IDS` og `M84_KEYS`
leiðast af talnaskránni (tests/expected_counts.py).
"""

from solhvorf.core.state_stack import StateStack
from solhvorf.states.base import GameState

from expected_counts import EXPECTED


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


class _Counter(GameState):
    def __init__(self):
        super().__init__(None)
        self.updates = 0

    def update(self, dt):
        assert dt == FIXED_DT
        self.updates += 1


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


def _victory_stairs(run):
    """M6: stiginn birtist þegar Boss deyr; hér búinn til eins og leikurinn gerir."""
    from solhvorf.entities.props import Stairs
    run.ctx.bosses_defeated.append(run.ctx.biome.boss)
    stairs = Stairs(run.floor.boss_room.center_px(), on_use=run.next_floor)
    run.props.append(stairs)
    run.entities.append(stairs)
    return stairs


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


# ── ParticleSystem (M3-2) ────────────────────────
from solhvorf.config import PARTICLES, POOLS  # noqa: E402
from solhvorf.render.particles import PRESETS, ParticleSystem  # noqa: E402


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


# PostFX
def _gray():
    s = pygame.Surface(WINDOW)
    s.fill((100, 100, 100))
    return s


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


# ── Glóandi sprungur ──────────────────────────────
def _on_tile(run, tile):
    floor = run.floor
    tx, ty = floor.tile_at(run.player.pos)
    floor.tiles[ty][tx] = tile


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


def _shadows(run):
    return [e for e in run.enemies if e.enemy_id == "skuggabaldur"]


def _center_room(run):
    fc = Vector2(run.floor.w * TILE / 2, run.floor.h * TILE / 2)
    return min(run.floor.rooms, key=lambda r: (Vector2(r.center_px()) - fc).length())


def _other_room(run):
    for room in run.floor.rooms:
        if room is not run.floor.start_room and room.type not in ("combat", "elite"):
            return room
    raise AssertionError("ekkert annað herbergi")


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


def _hud_with_runes(game, runes):
    from solhvorf.ui.hud import HUD
    from solhvorf.ui.minimap import Minimap
    bus = EventBus()
    hud = HUD(game.assets, bus, Minimap(game.assets))
    hud.reset(6, 6, 100.0, 0, 1, "Hraunhellar", runes=runes)
    return hud, bus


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


def _card_changes_pixels(run):
    a = pygame.Surface(WINDOW)
    run.draw(a, 1.0)
    run._draw_boss_card = lambda surf: None
    b = pygame.Surface(WINDOW)
    run.draw(b, 1.0)
    del run._draw_boss_card
    return any(a.get_at((x, y)) != b.get_at((x, y))
               for x in range(600, 681, 2) for y in range(285, 316, 2))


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


# ── M7-1: Íshellar í RunState ─────────────────────
ICE_IDS = set(EXPECTED["pools"][2])


def _floor2(run_game):
    run = run_game.stack.top
    run._do_next_floor()
    run_game.fx.clear()
    assert run.ctx.biome_index == 2
    return run



# ── M7-2: Grýluhellir í RunState ──────────────────
CAVE_IDS = set(EXPECTED["pools"][3])


def _floor3(run_game):
    run = run_game.stack.top
    run._do_next_floor()
    run._do_next_floor()
    run_game.fx.clear()
    assert run.ctx.biome_index == 3
    return run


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


# ── M7-5: sigur og heilt run ──────────────────────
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


# ── M8-4: Stillingar (SettingsState, Slider, Toggle) ─────────────

from solhvorf.config import UI  # noqa: E402

M84_KEYS = EXPECTED["settings_rows"]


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


# ── M9-1: hljóð í Game, BootState, FEEL og valmyndum ─────────────

def _m9_audio_game(load=True):
    from solhvorf.game import Game
    game = Game(headless=True, audio=True)
    assert game.audio.enabled
    if load:
        assert game.audio.load_all() == EXPECTED["sounds"] + EXPECTED["loops"]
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


def _m92_unlock(game, *aids):
    for aid in aids:
        game.achievements.unlock(aid)
    game.events.flush()


def _m92_pixel(game, xy):
    return tuple(game.screen.get_at(xy))[:3]


def _rgb_of(c):
    return tuple(pygame.Color(c))[:3]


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


# ── M9-3: --benchmark (kafli 27, „Álagspróf“) ──
BENCH_KEYS = {"mean_ms", "p95_ms", "min_fps", "frames", "enemies", "projectiles", "particles"}


__all__ = [
    "StateStack",
    "GameState",
    "EXPECTED",
    "Fake",
    "make",
    "pygame",
    "pytest",
    "FIXED_DT",
    "KEYS",
    "MAX_STEPS_PER_FRAME",
    "TILE",
    "WINDOW",
    "WORLD",
    "T_WALL",
    "_key",
    "kdown",
    "kup",
    "tap",
    "game",
    "menu_game",
    "run_game",
    "test_room_game",
    "_Counter",
    "Biome",
    "T_FLOOR",
    "T_ICE",
    "_stairs",
    "_gates",
    "_rgb",
    "_victory_stairs",
    "_minimap_room_probe",
    "PARTICLES",
    "POOLS",
    "PRESETS",
    "ParticleSystem",
    "EventBus",
    "_hud",
    "_hud_surface",
    "_heart_px",
    "_gray",
    "Vector2",
    "_free_spots",
    "_mouse",
    "_screen_of",
    "_draugur_ahead",
    "_on_tile",
    "random",
    "ENEMIES",
    "LAMP",
    "TIMING",
    "WAVES",
    "MS_PER_STEP",
    "LOCK_STEPS",
    "TELEGRAPH_STEPS",
    "_steps",
    "_room_gates",
    "_open_tile_near_center",
    "_place",
    "_enter",
    "_living",
    "_clear_room",
    "_record",
    "_shadows",
    "_center_room",
    "_other_room",
    "_summary",
    "over_game",
    "MERCHANT",
    "RARITY_COLORS",
    "RUNES",
    "_props_of",
    "_go_to",
    "_stone",
    "_open_stone",
    "_merchant",
    "_Rec",
    "_hud_with_runes",
    "BOSSES",
    "FEEL",
    "HALL_BARREL_S",
    "SLOWMO",
    "VIEW",
    "BOSS_CFG",
    "INTRO_STEPS",
    "_tile_px",
    "_hall_tiles",
    "_gate_tile",
    "_gate_axis",
    "_enter_hall",
    "_run_stairs",
    "_hall_barrels",
    "_straight_line_outside_hall",
    "_card_changes_pixels",
    "_kill_boss_and_wait",
    "_smoke_trace",
    "ICE_IDS",
    "_floor2",
    "CAVE_IDS",
    "_floor3",
    "CAT_CFG",
    "_cat_fight",
    "_ambient",
    "game_top_is",
    "GRYLA_CFG",
    "_gryla_fight",
    "_darkness_now",
    "_victory_summary",
    "victory_game",
    "_near",
    "json",
    "os",
    "PLAYER",
    "SILVER",
    "_m8_game",
    "_m8_start",
    "_m8_die",
    "_disk",
    "_m8_weapon_game",
    "_open_dir",
    "COLORS",
    "GARMENTS",
    "HUB",
    "_hub_game",
    "_hub_at",
    "_hub_out",
    "_hub_open",
    "_hold",
    "_tile_center",
    "_walk_until",
    "UI",
    "M84_KEYS",
    "_m84_motion",
    "_m84_down",
    "_m84_up",
    "_m84_click",
    "_m84_menu_settings",
    "_m84_pause_settings",
    "_m84_focus",
    "_m9_audio_game",
    "_m9_record_play",
    "_m9_unlock_all",
    "m9_run_game",
    "_m9_boot",
    "_m9_run_boot",
    "_m92_run",
    "_m92_die",
    "_m92_full_save",
    "_m92_unlock",
    "_m92_pixel",
    "_rgb_of",
    "_m92_card_text_inside",
    "DIR_KEYS",
    "_door_dir",
    "_overlaps_blocked",
    "_free_directions",
    "_dash_moves",
    "_walk_into_hall",
    "_gated_doors",
    "_doorway_pos",
    "_fresh_run",
    "BENCH_KEYS",
]
