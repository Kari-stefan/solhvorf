"""V19 · Valmyndir og stillingar (PLAN-V3.md, pakki V19).

Próf sem bíða samsetningar bylgju 4 (kóðabútar V19 í skrár annarra pakka):
- `test_list_screens_close_with_mouse_only[achievements|amma|weapons-*]`: Loka-hnappur
  og hægri smellur í `states/achievements.py` og `states/hub.py` (V21 á skrárnar).
- `test_clear_and_steady_telegraphs`: `combat/collision.py` (`set_telegraph_style`) og
  blikkstaðirnir (m.a. `states/run_parts.py`).
- `test_apply_settings_sets_flash_and_telegraph_style`: `Game.apply_settings` (V18 á
  `game.py`).
"""

import os
import re
from types import SimpleNamespace

import pygame
import pytest
from pygame.math import Vector2

from solhvorf import config, strings
from solhvorf.config import FIXED_DT, KEYS, WINDOW, WORLD

from expected_counts import EXPECTED

NEW_DEFAULTS = {"hints": True, "auto_pause": True, "crosshair": True, "mute_unfocused": True,
                "flash": 1.0, "clear_warnings": False, "telegraph_blink": True,
                "record": True,                                 # v3 · V44: „Skrá spilun“
                "mono": False}                                  # v3 · V45: „Einóma“
LEIKUR = ["hints", "auto_pause", "crosshair", "mute_unfocused"]
ADGENGI = ["flash", "clear_warnings", "telegraph_blink"]
HOLD_FRAMES_2000 = 120          # 2000 ms í FIXED_DT-skrefum (1/60 s)
HOLD_FRAMES_1900 = 114


# ── Hjálparföll ───────────────────────────────────
def _key(etype, name):
    return pygame.event.Event(etype, key=pygame.key.key_code(name), mod=0, unicode="",
                              scancode=0)


def _step(game, events=()):
    game.step_frame(FIXED_DT, list(events))


def _steps(game, n):
    for _ in range(n):
        _step(game)


def tap(game, name):
    _step(game, [_key(pygame.KEYDOWN, name)])
    _step(game, [_key(pygame.KEYUP, name)])


def hold_key(game, name, frames):
    """Lykli haldið niðri í `frames` römmum (KEYDOWN í þeim fyrsta) og sleppt í næsta."""
    _step(game, [_key(pygame.KEYDOWN, name)])
    _steps(game, frames - 1)
    _step(game, [_key(pygame.KEYUP, name)])


def motion(game, pos):
    _step(game, [pygame.event.Event(pygame.MOUSEMOTION, pos=pos, rel=(0, 0),
                                    buttons=(0, 0, 0))])


def click(game, pos, button=1):
    motion(game, pos)
    _step(game, [pygame.event.Event(pygame.MOUSEBUTTONDOWN, pos=pos, button=button)])
    _step(game, [pygame.event.Event(pygame.MOUSEBUTTONUP, pos=pos, button=button)])


def wheel(game, y):
    _step(game, [pygame.event.Event(pygame.MOUSEWHEEL, x=0, y=y, flipped=False)])


def new_game(path=None):
    from solhvorf.game import Game
    if path is None:
        return Game(headless=True, audio=False)
    return Game(headless=True, save_path=path, audio=False)


def menu_game(path=None):
    from solhvorf.states.main_menu import MainMenuState
    game = new_game(path)
    game.stack.switch(MainMenuState(game))
    _steps(game, 2)
    return game


def open_settings(game, context="menu"):
    from solhvorf.states.settings import SettingsState
    state = SettingsState(game, context=context)
    game.stack.push(state)
    _steps(game, 2)
    return state


def run_game():
    from solhvorf.states.run import RunState
    game = new_game()
    game.stack.switch(RunState(game), seed=WORLD["fallback_seed"])
    _steps(game, 2)
    return game


def home_path(*parts):
    """Slóð í notendamöppu prófanna (build/test_home/<pid>, conftest V08); aldrei save/."""
    base = os.environ["SOLHVORF_HOME"]
    assert os.path.normcase(os.path.abspath(base)).startswith(
        os.path.normcase(os.path.abspath(os.path.join(os.path.dirname(__file__), "..",
                                                      "build"))))
    path = os.path.join(base, *parts)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    return path


@pytest.fixture
def flash_restore():
    from solhvorf.render import fx
    yield fx
    fx.set_flash_scale(1.0)


@pytest.fixture
def style_restore():
    from solhvorf.combat import collision
    yield collision
    setter = getattr(collision, "set_telegraph_style", None)
    if setter is not None:
        setter(clear=False, blink=True)


# ── Stillingarnar sjö og vistunin ─────────────────
def test_new_settings_defaults_registered():
    from solhvorf.meta.save import default_save
    s = default_save()["settings"]
    assert len(s) == len(EXPECTED["settings_rows"]) + len(NEW_DEFAULTS)
    for key, value in NEW_DEFAULTS.items():
        assert s[key] == value and type(s[key]) is type(value), key
    for key in EXPECTED["settings_rows"]:
        assert key in s


def test_old_save_gets_new_defaults(tmp_path):
    import json
    from solhvorf.meta.save import SaveManager, default_save
    old = default_save()
    for key in NEW_DEFAULTS:
        del old["settings"][key]
    old["settings"]["master_volume"] = 0.4
    path = tmp_path / "save.json"
    path.write_text(json.dumps(old), encoding="utf-8")
    data = SaveManager(str(path)).load()
    for key, value in NEW_DEFAULTS.items():
        assert data["settings"][key] == value, key
    assert data["settings"]["master_volume"] == 0.4
    # Ógild gildi klemmd: tala utan marka, röng tegund.
    old["settings"].update(flash=3.5, hints="já", clear_warnings=1)
    path.write_text(json.dumps(old), encoding="utf-8")
    data = SaveManager(str(path)).load()
    assert data["settings"]["flash"] == 1.0
    assert data["settings"]["hints"] is True
    assert data["settings"]["clear_warnings"] is False
    old["settings"]["flash"] = -2
    path.write_text(json.dumps(old), encoding="utf-8")
    assert SaveManager(str(path)).load()["settings"]["flash"] == 0.0


# ── Örvatakkar ────────────────────────────────────
def test_arrows_are_extra_bindings():
    from solhvorf.core.input import EXTRA_BINDINGS, InputManager
    assert KEYS["move_up"] == ["w"] and KEYS["move_down"] == ["s"]
    assert KEYS["move_left"] == ["a"] and KEYS["move_right"] == ["d"]
    assert EXTRA_BINDINGS == {"move_up": ["up"], "move_down": ["down"],
                              "move_left": ["left"], "move_right": ["right"]}
    inp = InputManager()
    for action, names in EXTRA_BINDINGS.items():
        inp.begin_frame()
        inp.process_event(_key(pygame.KEYDOWN, names[0]))
        assert inp.pressed(action) and inp.held(action), action
        inp.begin_frame()
        inp.process_event(_key(pygame.KEYUP, names[0]))
        assert inp.released(action) and not inp.held(action), action
    inp.begin_frame()
    inp.process_event(_key(pygame.KEYDOWN, "up"))
    assert inp.move_vector() == Vector2(0, -1)
    inp.process_event(_key(pygame.KEYDOWN, "w"))
    inp.process_event(_key(pygame.KEYUP, "up"))
    assert inp.held("move_up")                      # W heldur aðgerðinni
    # Q og E skipta um flipa (nýjar aðgerðir; Blossi og E halda sínu)
    assert KEYS["tab_prev"] == ["q"] and KEYS["tab_next"] == ["e"]
    assert KEYS["flare"] == ["q"] and KEYS["interact"] == ["e"]


def test_menus_with_arrows_only():
    from solhvorf.states.game_over import GameOverState
    from solhvorf.states.pause import PauseState
    from solhvorf.states.settings import SettingsState
    from solhvorf.states.victory import VictoryState
    from solhvorf.ui.widgets import focused_index
    # Aðalvalmynd → Stillingar
    game = menu_game()
    menu = game.stack.top
    for _ in range(3):
        tap(game, "down")
    assert focused_index(menu.buttons) == 3
    tap(game, "up")
    tap(game, "down")
    tap(game, "return")
    settings = game.stack.top
    assert isinstance(settings, SettingsState) and settings.focus == 0
    tap(game, "down")
    assert settings.focus == 1
    tap(game, "up")
    before = game.settings["master_volume"]
    tap(game, "right")
    assert game.settings["master_volume"] == pytest.approx(before + 0.05)
    tap(game, "left")
    assert game.settings["master_volume"] == pytest.approx(before)
    tap(game, "escape")
    assert game.stack.top is menu
    # Pása
    game = run_game()
    tap(game, "escape")
    pause = game.stack.top
    assert isinstance(pause, PauseState)
    tap(game, "down")
    assert focused_index(pause.buttons) == 1
    tap(game, "up")
    assert focused_index(pause.buttons) == 0
    # Lokaskjáir: vinstri/hægri ör færa fókus milli hnappanna
    for cls, result in ((GameOverState, "death"), (VictoryState, "victory")):
        game = new_game()
        summary = {"result": result, "biome_index": 1, "biome": "hraun", "time_s": 125.0,
                   "kills": 12, "damage_dealt": 340, "rooms_cleared": 2, "runes": [],
                   "silver": 131, "seed": 42, "weapon": "atgeir",
                   "killed_by": "draugur" if result == "death" else None}
        game.stack.switch(cls(game), summary=summary)
        _steps(game, 3)
        state = game.stack.top
        start = focused_index(state.buttons)
        tap(game, "right")
        moved = focused_index(state.buttons)
        assert moved != start, cls.__name__
        tap(game, "left")
        assert focused_index(state.buttons) == start, cls.__name__


# ── Flipar ────────────────────────────────────────
def test_tabs_q_e_and_click():
    from solhvorf.states.settings import TAB_IDS, row_rect
    from solhvorf.ui.widgets import Button, Slider, Toggle
    game = menu_game()
    s = open_settings(game)
    assert TAB_IDS == ("almennt", "leikur", "adgengi", "leidarvisir", "styring")   # X33: V40
    assert s.tab == "almennt" and s.keys == EXPECTED["settings_rows"]
    for i, w in enumerate(s.widgets):
        assert w.rect == row_rect(i)
    tap(game, "e")
    assert s.tab == "leikur"
    assert s.keys == LEIKUR + ["record", "reset_save"]          # v3 · V44 (X36): „Skrá spilun“
    assert [type(w) for w in s.widgets[:4]] == [Toggle] * 4
    assert isinstance(s.widgets[5], Button)
    assert [w.rect for w in s.widgets[:4]] == [row_rect(i) for i in range(4)]
    assert [w.value for w in s.widgets[:4]] == [True] * 4
    tap(game, "e")
    assert s.tab == "adgengi" and s.keys == ADGENGI + ["mono"]      # v3 · V45: „Einóma“
    assert [type(w) for w in s.widgets] == [Slider, Toggle, Toggle, Toggle]
    assert [w.value for w in s.widgets] == [100, False, True, False]
    tap(game, "e")
    assert s.tab == "leidarvisir" and s.rows == []
    tap(game, "e")
    tap(game, "e")                                      # X33: V40 („Stýring“)
    assert s.tab == "almennt"
    tap(game, "q")
    assert s.tab == "styring"                           # X33: V40 (Q úr fyrsta flipa fer á þann síðasta)
    click(game, s.tabs.tab_rect(2).center)
    assert s.tab == "adgengi"
    click(game, s.tabs.tab_rect(0).center)
    assert s.tab == "almennt" and s.keys == EXPECTED["settings_rows"]
    # Úr pásu: engin eyðing vistunar
    game = run_game()
    s = open_settings(game, context="pause")
    tap(game, "e")
    assert s.tab == "leikur" and s.keys == LEIKUR + ["record"]  # v3 · V44 (X36)
    s.open_reset()
    assert not s.reset_open


def test_pause_settings_button_opens_pause_context():
    from solhvorf.states.settings import SettingsState
    game = run_game()
    tap(game, "escape")
    tap(game, "s")
    tap(game, "return")
    s = game.stack.top
    assert isinstance(s, SettingsState) and s.context == "pause"


def test_new_toggles_save_and_flash_slider():
    game = menu_game()
    s = open_settings(game)
    tap(game, "e")
    tap(game, "return")                          # Ábendingar af
    assert game.settings["hints"] is False
    tap(game, "d")
    assert game.settings["hints"] is True
    tap(game, "e")
    for _ in range(4):
        tap(game, "a")
    assert game.settings["flash"] == pytest.approx(0.8)
    assert s.widgets[0].value == 80


def test_settings_rows_extra_from_config(monkeypatch):
    extra = {"v19_test_row": {"tab": "adgengi", "kind": "toggle", "label": "Prófunarlína"}}
    monkeypatch.setattr(config, "SETTINGS_ROWS_EXTRA", extra, raising=False)
    game = menu_game()
    game.settings["v19_test_row"] = True
    s = open_settings(game)
    tap(game, "e")
    tap(game, "e")
    assert s.keys == ADGENGI + ["v19_test_row"]
    assert s.widgets[-1].label == "Prófunarlína" and s.widgets[-1].value is True
    _steps(game, 2)                                     # teiknað án forskoðunar: ekkert kast


def test_new_rows_draw_and_preview(flash_restore):
    from solhvorf.states.settings import PREVIEW_PAD
    game = menu_game()
    s = open_settings(game)
    tap(game, "e")
    tap(game, "e")
    s.update(10.0)
    rect = s.preview_rect().inflate(-2 * PREVIEW_PAD, -2 * PREVIEW_PAD)

    def shot(age_ms):
        s.age_ms = age_ms
        s.draw(game.screen, 1.0)
        return pygame.image.tobytes(game.screen.subsurface(rect), "RGB")

    full = sum(shot(0.0))                # Skjáleiftur 100 %: hvítt leiftur í byrjun lotu
    game.settings["flash"] = 0.5
    half = sum(shot(0.0))
    game.settings["flash"] = 0.0
    off = sum(shot(0.0))
    assert full > half > off             # leiftrið fylgir sleðanum; 0 % teiknar ekkert
    # Skýrari viðvaranir: forskoðunin breytist með rofanum
    tap(game, "s")
    s.update(10.0)
    a = shot(500.0)
    game.settings["clear_warnings"] = True
    b = shot(500.0)
    assert a != b
    # Viðvaranir blikka: á → tvær myndir 1/16 s á milli ólíkar; af → eins
    tap(game, "s")
    s.update(10.0)
    half = 1000.0 / (2 * config.TIMING["telegraph_blink_hz"])
    assert shot(10.0) != shot(10.0 + half)
    game.settings["telegraph_blink"] = False
    assert shot(10.0) == shot(10.0 + half)


# ── Skjáleiftur ───────────────────────────────────
def _flash_pixel(fx_mod, scale):
    fx_mod.set_flash_scale(scale)
    post = fx_mod.PostFX()
    post.flash("#FFFFFF", 200, 100)
    surf = pygame.Surface(WINDOW)
    surf.fill((0, 0, 0))
    post.draw(surf)
    return tuple(surf.get_at((640, 360)))[:3]


def test_flash_zero_draws_nothing(flash_restore):
    fx = flash_restore
    assert _flash_pixel(fx, 0.0) == (0, 0, 0)
    post = fx.PostFX()
    post.flash("#FFFFFF", 200, 100)
    assert post.flash_alpha() == 0.0
    # Hvíta bylgjan við dauða Boss (addons/boss_frame.py) fylgir sama gildi.
    from solhvorf.addons.boss_frame import BossFrameAddon
    run = SimpleNamespace(camera=SimpleNamespace(offset=lambda: (0, 0)), game=None, bus=None)
    addon = BossFrameAddon(run)
    boss = SimpleNamespace(pos=Vector2(200, 120), radius=6, sprite="")
    surf = pygame.Surface(WINDOW)
    surf.fill((0, 0, 0))
    addon._draw_wave(surf, boss, 0.3)
    assert pygame.image.tobytes(surf, "RGB") == bytes(3 * WINDOW[0] * WINDOW[1])
    fx.set_flash_scale(1.0)
    addon._draw_wave(surf, boss, 0.3)
    assert pygame.image.tobytes(surf, "RGB") != bytes(3 * WINDOW[0] * WINDOW[1])


def test_flash_half_alpha(flash_restore):
    fx = flash_restore
    full = _flash_pixel(fx, 1.0)
    half = _flash_pixel(fx, 0.5)
    assert full[0] == pytest.approx(200, abs=2)
    assert half[0] == pytest.approx(100, abs=2)
    # Sameiginlegt öllum eintökum: fx.flash_scale = k á einu breytir öllum.
    a, b = fx.PostFX(), fx.PostFX()
    a.flash_scale = 0.25
    assert b.flash_scale == 0.25 == fx.flash_scale()
    fx.set_flash_scale("ógilt")
    assert fx.flash_scale() == 1.0
    fx.set_flash_scale(7)
    assert fx.flash_scale() == 1.0


# ── Viðvaranir (bíður samsetningar: combat/collision.py og blikkstaðir) ──
def _red_white(surf):
    red = tuple(pygame.Color(config.COLORS["danger"]))[:3]
    data = pygame.image.tobytes(surf, "RGB")
    px = [tuple(data[i:i + 3]) for i in range(0, len(data), 3)]
    return sum(1 for p in px if p == red), sum(1 for p in px if p == (255, 255, 255))


def test_clear_and_steady_telegraphs(style_restore):
    from solhvorf.combat.collision import Attack
    from solhvorf.states.run_parts import SpawnWarnings
    collision = style_restore
    assert hasattr(collision, "set_telegraph_style"), "bíður samsetningar (collision.py)"

    def attack_img(f=0.0):
        atk = Attack("circle", 1, 1000, 100, center=(60, 60), radius=20)
        atk.time_ms = 1000 * f
        surf = pygame.Surface((120, 120))
        surf.fill((0, 0, 0))
        atk.draw_emissive(surf, (0, 0))
        return surf

    collision.set_telegraph_style(clear=False, blink=True)
    red1, white1 = _red_white(attack_img())
    assert white1 == 0 and red1 > 0
    collision.set_telegraph_style(clear=True, blink=True)
    red2, white2 = _red_white(attack_img())
    assert white2 > 0                                   # hvít 1 px innri lína
    assert red2 >= 1.6 * red1                           # 2 px útlína í stað 1 px
    # Kjarninn 50 % í stað 35 %; áfram rautt
    danger = pygame.Color(config.COLORS["danger"])
    core = attack_img(0.9).get_at((60, 60))[:3]
    assert tuple(core) == tuple(int(c * 0.5) for c in danger[:3])
    collision.set_telegraph_style(clear=False, blink=True)
    core = attack_img(0.9).get_at((60, 60))[:3]
    assert tuple(core) == tuple(int(c * collision.TELEGRAPH_CORE_DIM) for c in danger[:3])

    # Blikk: hringur þar sem óvinur birtist, á t og t + 1/16 s
    total = float(config.WAVES["telegraph_ms"])
    half = 1000.0 / (2 * config.TIMING["telegraph_blink_hz"])

    def spawn_img(ms_left):
        run = SimpleNamespace(director=SimpleNamespace(pending=[(None, Vector2(60, 60), ms_left,
                                                                  None)]),
                              see_all=True, floor=None, visible=set())
        surf = pygame.Surface((120, 120))
        surf.fill((0, 0, 0))
        SpawnWarnings(run).draw_emissive(surf, (0, 0))
        return pygame.image.tobytes(surf, "RGB")

    t = total - 10.0
    collision.set_telegraph_style(clear=False, blink=True)
    assert spawn_img(t) != spawn_img(t - half)
    collision.set_telegraph_style(clear=False, blink=False)
    assert spawn_img(t) == spawn_img(t - half)
    assert collision.telegraph_blink_on(0.0) and collision.telegraph_blink_on(half)


def _rw_counts(surf, inner=(255, 255, 255)):
    red = tuple(pygame.Color(config.COLORS["danger"]))[:3]
    data = pygame.image.tobytes(surf, "RGB")
    px = [tuple(data[i:i + 3]) for i in range(0, len(data), 3)]
    return sum(1 for p in px if p == red), sum(1 for p in px if p == inner)


def test_clear_warnings_reach_rings_outside_collision(style_restore):
    """Ákvörðun J (samsetning bylgju 4): „Skýrari viðvaranir“ ná líka til viðvörunar-
    hringjanna utan collision.py: spawn-staðir bylgna (SpawnWarnings), Þorgeirsboli,
    Haugbúi og Galdraveður: 2 px útlína og hvít 1 px innri lína; áfram rautt. Venjulegi
    stíllinn teiknar nákvæmlega það sama og áður (1 px hringur)."""
    from solhvorf.addons.boli import RING_PX, BoliAddon
    from solhvorf.addons.galdravedur import SPAWN_RING_RADIUS as GV_R, GaldravedurAddon
    from solhvorf.addons.haunts import SPAWN_RING_PX, Haunts
    from solhvorf.states.run_parts import SPAWN_RING_RADIUS, SpawnWarnings
    collision = style_restore
    new_game()                               # Entity.assets (logi Haugbúa)
    danger = pygame.Color(config.COLORS["danger"])
    c = Vector2(60, 60)

    def img(draw):
        surf = pygame.Surface((120, 120))
        surf.fill((0, 0, 0))
        draw(surf)
        return surf

    # Hjálparfallið: venjulegur stíll == 1 px hringur
    collision.set_telegraph_style(clear=False, blink=True)
    ref = img(lambda s: pygame.draw.circle(s, danger, (60, 60), 7, 1))
    got = img(lambda s: collision.draw_telegraph_ring(s, danger, (60, 60), 7))
    assert pygame.image.tobytes(ref, "RGB") == pygame.image.tobytes(got, "RGB")

    total_gv = float(config.GALDRAVEDUR["telegraph_ms"])
    sites = {
        "spawn": (SPAWN_RING_RADIUS, lambda s: SpawnWarnings(SimpleNamespace(
            director=SimpleNamespace(pending=[(None, c, float(config.WAVES["telegraph_ms"]),
                                               None)]),
            see_all=True, floor=None, visible=set())).draw_emissive(s, (0, 0))),
        "boli": (RING_PX, lambda s: BoliAddon.draw_emissive(SimpleNamespace(
            hide=SimpleNamespace(state="cold", pos=Vector2(-50, -50)), state="arriving",
            corner=c, _seen=lambda p: True, arrive_ms=0.0), s, (0, 0), 1.0)),
        "haugbui": (SPAWN_RING_PX, lambda s: Haunts.draw_emissive(SimpleNamespace(
            run=SimpleNamespace(enemies=[]), haug={"home": c}, haug_state="rising",
            _seen=lambda p: True, rise_ms=0.0, t_ms=0.0,
            flame_pos=lambda: Vector2(-50, -50)), s, (0, 0), 1.0)),
        "galdravedur": (GV_R, lambda s: GaldravedurAddon.draw_emissive(SimpleNamespace(
            pending=[(c, total_gv)], gust_ms=None, streaks=[]), s, (0, 0), 1.0)),
    }
    for name, (radius, draw) in sites.items():
        collision.set_telegraph_style(clear=False, blink=True)
        plain = img(draw)
        ring = img(lambda s: pygame.draw.circle(s, danger, (60, 60), radius, 1))
        red1, white1 = _rw_counts(plain)
        assert red1 == _rw_counts(ring)[0] > 0, name           # óbreytt: 1 px rauður hringur
        collision.set_telegraph_style(clear=True, blink=True)
        red2, white2 = _rw_counts(img(draw))
        assert white2 > white1, name                            # hvít innri lína
        assert red2 >= 1.6 * red1, name                         # 2 px útlína; áfram rautt


def test_flash_zero_no_white_glow_kill_and_phase(flash_restore):
    """Ákvörðun I (samsetning bylgju 4): Skjáleiftur nær til ALLRA hvítra ljóma
    addons/boss_frame.py: ljómans og hringsins við banahögg (_draw_kill) og ljómans við
    fasaskipti (_draw_phase_flash). Með flash = 0 teiknast enginn hvítur ljómi."""
    from solhvorf.addons import boss_frame as bf
    fx = flash_restore
    run = SimpleNamespace(camera=SimpleNamespace(offset=lambda: (0, 0)), game=None, bus=None)
    addon = bf.BossFrameAddon(run)
    boss = SimpleNamespace(pos=Vector2(200, 120), radius=6, sprite="")
    black = bytes(3 * WINDOW[0] * WINDOW[1])

    def kill_img(t_ms):
        addon._kill_pos = (200.0, 112.0)
        addon._kill_ms = t_ms
        surf = pygame.Surface(WINDOW)
        surf.fill((0, 0, 0))
        addon._draw_kill(surf)
        return pygame.image.tobytes(surf, "RGB")

    def phase_img():
        addon._phase_ms = bf.PHASE_FLASH_DELAY_MS + 10.0
        surf = pygame.Surface(WINDOW)
        surf.fill((0, 0, 0))
        addon._draw_phase_flash(surf, boss)
        return pygame.image.tobytes(surf, "RGB")

    fx.set_flash_scale(0.0)
    for t in (0.0, 40.0, bf.KILL_FLASH_MS + 40.0):          # ljómi og hringur; hringur
        assert kill_img(t) == black, t
    assert phase_img() == black
    fx.set_flash_scale(1.0)
    for t in (0.0, 40.0, bf.KILL_FLASH_MS + 40.0):
        assert kill_img(t) != black, t
    assert phase_img() != black
    # Hálft Skjáleiftur: daufari ljómi en fullt
    full = sum(kill_img(40.0))
    fx.set_flash_scale(0.5)
    half = sum(kill_img(40.0))
    assert 0 < half < full


def test_settings_hint_names_tabs(monkeypatch):
    """Ákvörðun K (samsetning bylgju 4): ábendingalína Stillinga nefnir flipana
    („[Q/E] flipar“); textinn kemur úr efnispakka V19 og rúmast í listanum."""
    from solhvorf.states import settings as settings_mod
    seen = []
    real = settings_mod.Chrome

    def spy(assets, title, title_spec, hint, *a, **k):
        seen.append(hint)
        return real(assets, title, title_spec, hint, *a, **k)

    monkeypatch.setattr(settings_mod, "Chrome", spy)
    game = menu_game()
    open_settings(game)
    assert seen and seen[-1] == strings.SETTINGS["hint_tabs"]
    hint = seen[-1]
    assert "[Q/E] flipar" in hint and hint.endswith("[Esc] eða hægri smellur: loka")
    assert strings.SETTINGS["hint"].endswith("[Esc] eða hægri smellur: loka")
    spec = settings_mod.L["hint"]
    width = game.assets.font(spec["size"]).size(hint)[0]
    assert width <= settings_mod.L["list"]["rect"][2]


def test_apply_settings_sets_flash_and_telegraph_style(flash_restore, style_restore):
    """Bíður samsetningar (Game.apply_settings í game.py)."""
    from solhvorf.render.fx import flash_scale
    game = new_game()
    game.settings.update(flash=0.0, clear_warnings=True, telegraph_blink=False)
    game.apply_settings()
    assert flash_scale() == 0.0
    style = style_restore.TELEGRAPH_STYLE
    assert style["line_px"] == 2 and style["blink"] is False
    game.settings.update(flash=1.0, clear_warnings=False, telegraph_blink=True)
    game.apply_settings()
    assert flash_scale() == 1.0 and style_restore.TELEGRAPH_STYLE["line_px"] == 1


# ── Eyðing vistunar ───────────────────────────────
def _fill_progress(game):
    data = game.save_data
    meta = data["meta"]
    meta["silver"] = 777
    meta["garments"].update(vettlingar=3, hufa=2)
    meta["weapons_unlocked"][:] = ["atgeir", "sax", "slongva"]
    meta["selected_weapon"] = "sax"
    meta["bosses_defeated"]["natttroll"] = 2
    meta["hints_seen"].extend(["move", "g:oil"])
    for entry in list(data["achievements"].values())[:3]:
        entry.update(unlocked=True, date="2026-12-01T20:00:00", progress=1)
    data["stats"].update(runs_started=9, total_kills=321, best_time_s=900.0)
    data["stats"]["kills_by_enemy"]["draugur"] = 40
    data["run_history"].append({"date": "2026-12-01T20:00:00", "weapon": "sax",
                                "result": "death", "biome_reached": 2, "rooms_cleared": 3,
                                "time_s": 400.0, "kills": 30, "silver": 50, "runes": [],
                                "seed": 1, "killed_by": "draugur"})
    game.settings.update(master_volume=0.3, hints=False, flash=0.4)
    game.save()


def test_reset_hold_2000_ms():
    import json
    from solhvorf.meta.save import default_save
    from solhvorf.states.main_menu import MainMenuState
    from solhvorf.states.settings import SettingsState
    path = home_path("v19_reset", "save.json")
    game = menu_game(path)
    _fill_progress(game)
    settings_before = dict(game.settings)
    meta_ref, stats_ref = game.save_data["meta"], game.save_data["stats"]
    history_ref, ach_ref = game.save_data["run_history"], game.save_data["achievements"]
    snapshot = json.dumps(game.save_data, sort_keys=True)
    s = open_settings(game)
    tap(game, "e")
    while s.keys[s.focus] != "reset_save":
        tap(game, "s")
    tap(game, "return")
    assert s.reset_open
    # Sleppt við 1900 ms: ekkert gerist og stikan tæmist
    hold_key(game, "return", HOLD_FRAMES_1900)
    assert s.reset_open and s.hold.progress == 0.0
    assert json.dumps(game.save_data, sort_keys=True) == snapshot
    # Esc hættir við (Stillingar haldast opnar)
    tap(game, "escape")
    assert not s.reset_open and game.stack.top is s
    # Haldið í 2000 ms: allt nema stillingarnar fer í sjálfgildi
    tap(game, "return")
    assert s.reset_open
    hold_key(game, "return", HOLD_FRAMES_2000)
    assert len(game.stack) == 1 and isinstance(game.stack.top, MainMenuState)
    assert not any(isinstance(x, SettingsState) for x in game.stack.states)
    fresh = default_save()
    data = game.save_data
    for key in ("meta", "achievements", "stats", "run_history"):
        assert data[key] == fresh[key], key
    assert data["settings"] == settings_before
    assert game.meta.silver == 0
    # Á staðnum: sömu hlutir (MetaProgression, StatsTracker, AchievementManager)
    assert data["meta"] is meta_ref and data["stats"] is stats_ref
    assert data["run_history"] is history_ref and data["achievements"] is ach_ref
    disk = json.loads(open(path, encoding="utf-8").read())
    assert disk["meta"]["silver"] == 0 and disk["run_history"] == []
    assert disk["settings"]["master_volume"] == 0.3 and disk["settings"]["hints"] is False


def test_reset_mouse_hold_and_right_click_cancels():
    path = home_path("v19_reset_mouse", "save.json")
    game = menu_game(path)
    _fill_progress(game)
    s = open_settings(game)
    tap(game, "e")
    click(game, s.widgets[-1].rect.center)          # „Eyða vistun“
    assert s.reset_open
    click(game, (100, 100), button=3)               # hægri smellur: hætt við
    assert not s.reset_open and game.stack.top is s
    s.open_reset()
    pos = s.hold.rect.center
    motion(game, pos)
    _step(game, [pygame.event.Event(pygame.MOUSEBUTTONDOWN, pos=pos, button=1)])
    _steps(game, HOLD_FRAMES_2000 - 1)
    assert game.meta.silver == 0 and len(game.stack) == 1


# ── Listaskjáirnir sex: mús ein ───────────────────
def _open_list_screen(name):
    """(game, skjárinn, staflinn áður en hann opnaðist, fall sem segir hvort hann er opinn)."""
    from solhvorf.states.achievements import AchievementsState
    from solhvorf.states.merchant import MerchantState
    from solhvorf.states.stats import StatsState
    if name in ("settings", "achievements", "stats"):
        game = menu_game()
        before = list(game.stack.states)
        cls = {"achievements": AchievementsState, "stats": StatsState}.get(name)
        if cls is None:
            state = open_settings(game)
        else:
            state = cls(game)
            game.stack.push(state)
            _steps(game, 2)
        return game, state, before, lambda: state in game.stack.states
    if name in ("amma", "weapons"):
        from solhvorf.states.hub import HubState
        game = new_game()
        game.stack.switch(HubState(game))
        _steps(game, 2)
        hub = game.stack.top
        before = list(game.stack.states)
        (hub._open_amma if name == "amma" else hub._open_weapons)()
        _steps(game, 2)
        assert hub.panel == name
        return game, hub, before, lambda: hub.panel == name
    game = run_game()
    run = game.stack.top
    before = list(game.stack.states)
    state = MerchantState(game)
    game.stack.push(state, run=run)
    _steps(game, 2)
    return game, state, before, lambda: state in game.stack.states


@pytest.mark.parametrize("how", ["button", "right_click"])
@pytest.mark.parametrize("name", ["settings", "achievements", "stats", "amma", "weapons",
                                  "merchant"])
def test_list_screens_close_with_mouse_only(name, how):
    from solhvorf.ui.widgets import list_close_rect
    game, state, before, is_open = _open_list_screen(name)
    assert is_open()
    if how == "button":
        click(game, list_close_rect().center)
    else:
        click(game, (60, 360), button=3)
    assert not is_open(), name
    assert game.stack.states == before, name


def test_close_button_outside_list_and_hint_texts():
    from solhvorf.ui import layout
    from solhvorf.ui.widgets import CloseButton, list_close_rect, settings_tabs_rect
    r = list_close_rect()
    assert r == pygame.Rect(944, 108, 96, 32)
    lst = pygame.Rect(240, 150, 800, 414)
    assert not r.colliderect(lst)
    tabs = settings_tabs_rect()
    assert tabs == pygame.Rect(240, 114, 696, 30) and not tabs.colliderect(r)
    assert tabs.right <= r.left
    assert CloseButton().label == "Loka"
    for table in ("AMMA", "WEAPON_CHEST", "MERCHANT", "SETTINGS", "ACHIEVEMENTS_SCREEN",
                  "STATS_SCREEN"):
        hint = getattr(strings, table)["hint"]
        assert hint.endswith("[Esc] eða hægri smellur: loka"), table
    for spec in (getattr(layout, "LIST_CLOSE", None), getattr(layout, "SETTINGS_TABS", None)):
        assert spec is None or pygame.Rect(spec) in (r, tabs)


def test_pause_keeps_escape_only():
    """Pásan lokast ekki með hægri smelli (SmokeBot ýtir á RMB)."""
    from solhvorf.states.pause import PauseState
    game = run_game()
    tap(game, "escape")
    pause = game.stack.top
    assert isinstance(pause, PauseState)
    click(game, (60, 360), button=3)
    assert game.stack.top is pause


# ── Músarhjól ─────────────────────────────────────
def test_wheel_scrolls_stats():
    from solhvorf.core.input import InputManager
    from solhvorf.states.stats import StatsState
    inp = InputManager()
    inp.begin_frame()
    inp.process_event(pygame.event.Event(pygame.MOUSEWHEEL, x=0, y=-2, flipped=False))
    assert inp.wheel == -2
    inp.begin_frame()
    assert inp.wheel == 0
    game = menu_game()
    game.save_data["run_history"][:] = [
        {"date": "2026-12-01T20:00:00", "weapon": "atgeir", "result": "death",
         "biome_reached": 1, "rooms_cleared": 1, "time_s": 60.0 + i, "kills": i,
         "silver": i, "runes": [], "seed": i, "killed_by": "draugur"} for i in range(20)]
    state = StatsState(game)
    game.stack.push(state)
    _steps(game, 2)
    assert state.scroll == 0
    wheel(game, -1)
    assert state.scroll == 1
    wheel(game, -3)
    assert state.scroll == 4
    wheel(game, 2)
    assert state.scroll == 2
    for _ in range(30):
        wheel(game, -1)
    assert state.scroll == state.max_scroll()
    wheel(game, 99)
    assert state.scroll == 0


def test_guide_tab_lists_seen_cards_and_scrolls():
    from solhvorf import guide
    from solhvorf.states.settings import seen_cards
    game = menu_game()
    seen = game.meta.meta["hints_seen"]
    s = open_settings(game)
    for _ in range(3):
        tap(game, "e")
    assert s.tab == "leidarvisir"
    assert s.guide_ids() == []
    _steps(game, 1)                                    # tómur: textinn teiknast
    ids = [cid for cid in guide.card_ids() if guide.card_text(cid) is not None]
    order = list(reversed(ids))
    seen.extend(["move", "attack"] + [guide.SEEN_PREFIX + c for c in order]
                + ["g:low_oil:2", "g:floor:1"])
    assert s.guide_ids() == order                      # röð fyrstu birtingar
    assert seen_cards(["g:low_oil:1", "g:low_oil:3", "g:oil"]) == ["low_oil", "oil"]
    _steps(game, 1)
    vis = s.guide_visible_rows()
    assert vis == 9
    tap(game, "s")
    assert s.guide_scroll == 1
    wheel(game, -2)
    assert s.guide_scroll == 3
    wheel(game, 10)
    assert s.guide_scroll == 0
    for _ in range(len(order) + 5):
        tap(game, "s")
    assert s.guide_scroll == len(order) - vis
    _steps(game, 1)


# ── Hljóð sleðanna (B10) ──────────────────────────
class FakeAudio:
    def __init__(self, sounds=(), music=None, track=None):
        self.sounds = {sid: object() for sid in sounds}
        self.music = music
        self.track = track
        self.played = []
        self.enabled = True

    def play(self, sound_id):
        self.played.append(sound_id)
        return True

    def __getattr__(self, name):
        if name.startswith("__"):
            raise AttributeError(name)
        return lambda *a, **k: None


def test_slider_sounds():
    game = menu_game()
    s = open_settings(game)
    game.audio = FakeAudio()
    tap(game, "s")                                     # Hljóðbrellur
    game.settings["sfx_volume"] = 0.5
    tap(game, "d")
    assert game.audio.played[-1] == "hit"
    tap(game, "s")                                     # Tónlist
    tap(game, "a")
    assert game.audio.played[-1] == "ui_move"          # sting_run er ekki til
    game.audio = FakeAudio(sounds=("sting_run",))
    tap(game, "a")
    assert game.audio.played[-1] == "sting_run"
    game.audio = FakeAudio(sounds=("sting_run",), track="valmynd")
    tap(game, "a")
    assert game.audio.played[-1] == "ui_move"          # tónlist í gangi
    tap(game, "w")
    tap(game, "w")                                     # Heild: áfram ui_move
    tap(game, "a")
    assert game.audio.played[-1] == "ui_move"
    assert s.keys[s.focus] == "master_volume"


# ── Textar (E5, liðir 5–6) ────────────────────────
DEV_UNITS = (re.compile(r"\bms\b"), re.compile(r"\bpx\b"), re.compile("i-frames"))


def test_rune_texts_without_dev_units():
    texts = {
        "hagall": strings.RUNES["hagall"]["effect"],
        "iss": strings.RUNES["iss"]["effect"],
        "aegishjalmur": strings.RUNES["aegishjalmur"]["effect"],
        "dancer": strings.ACHIEVEMENTS["dancer"]["condition"],
        "iframe_dodges": strings.STATS_LABELS["iframe_dodges"],
    }
    assert texts == {
        "hagall": "Dash skilur eftir haglél þar sem þú stóðst: 12 damage á alla sem eru "
                  "alveg við.",
        "iss": "Melee-högg hægja á óvinum um 30% í eina og hálfa sekúndu.",
        "aegishjalmur": "Eftir Blossa flýja óvinir í kring í þrjár sekúndur og Blossi er "
                        "fyrr tilbúinn aftur.",
        "dancer": "Dash-aðu í gegnum 100 árásir án þess að meiðast (samtals).",
        "iframe_dodges": "Árásir sem þú Dash-aðir í gegnum",
    }
    for key, text in texts.items():
        for pat in DEV_UNITS:
            assert not pat.search(text), (key, text)


def test_pause_rune_effects_two_lines_no_ellipsis():
    from solhvorf.config import RUNES
    from solhvorf.states.pause import (ELLIPSIS, RUNE_EFFECT_POS, PauseState,
                                       rune_effect_lines, rune_effect_widths)
    from solhvorf.ui import layout
    game = run_game()
    R = layout.PAUSE_RUNES
    panel = pygame.Rect(layout.PAUSE["panel_runes"]["rect"])
    font = game.assets.font(R["effect"]["size"])
    widths = rune_effect_widths()
    assert len(RUNES) == EXPECTED["runes"]
    for rid in RUNES:
        effect = strings.RUNES[rid]["effect"]
        lines = rune_effect_lines(font, effect)
        assert 1 <= len(lines) <= 2, rid
        assert " ".join(lines) == effect, rid           # ekkert stytt, ekkert „…“
        assert not any(ELLIPSIS in ln for ln in lines), rid
        for (dx, _), w, ln in zip(RUNE_EFFECT_POS, widths, lines):
            assert font.size(ln)[0] <= w, (rid, ln)
            assert panel.x + dx + font.size(ln)[0] <= panel.right - R["pad_right"], rid
    # Allar línur hverrar rúnar rúmast í línuhæðinni og listinn í spjaldinu
    bottom = R["first_row_dy"] + R["max"] * R["row_h"]
    assert bottom <= panel.h
    last_dy = RUNE_EFFECT_POS[-1][1]
    assert last_dy + font.get_height() // 2 <= R["row_h"]
    # Pásan teiknar sömu línur (8 rúnir, lengstu textarnir)
    run = game.stack.top
    for rid in ("hagall", "madur", "aegishjalmur", "yr", "vegvisir", "iss", "naud", "thurs"):
        run.take_rune(rid)
    tap(game, "escape")
    pause = game.stack.top
    assert isinstance(pause, PauseState)
    rows = pause.rune_rows()
    assert len(rows) == 8
    for rid, name, lines in rows:
        assert " ".join(lines) == strings.RUNES[rid]["effect"]
    _steps(game, 3)


# ── Afköst: engin ný mynd per ramma í nýju flipunum ──
@pytest.mark.parametrize("tabs", [1, 2, 3])
def test_new_tabs_no_new_surface_per_frame(tabs, monkeypatch):
    from solhvorf.scenes.base import veteran
    game = menu_game()
    veteran(game, achievements=False)
    s = open_settings(game)
    for _ in range(tabs):
        tap(game, "e")
    for _ in range(40):
        s.update(FIXED_DT)
        s.draw(game.screen, 1.0)
    count = [0]
    real = pygame.Surface

    class Counting(real):
        def __init__(self, *a, **k):
            count[0] += 1
            super().__init__(*a, **k)

    monkeypatch.setattr(pygame, "Surface", Counting)
    for fname in ("scale", "smoothscale", "rotate", "flip", "rotozoom"):
        fn = getattr(pygame.transform, fname)

        def wrapped(*a, _fn=fn, **k):
            count[0] += 1
            return _fn(*a, **k)

        monkeypatch.setattr(pygame.transform, fname, wrapped)
    for _ in range(20):
        s.update(FIXED_DT)
        s.draw(game.screen, 1.0)
    assert count[0] == 0


# ── Senur ─────────────────────────────────────────
V19_SCENES = ("settings_tab_leikur", "settings_tab_adgengi", "settings_tab_leidarvisir",
              "settings_reset_confirm", "stats_close")


def test_v19_scenes_exist_and_draw():
    from solhvorf import scenes
    from solhvorf.states.settings import SettingsState
    found = scenes.discover()
    for name in V19_SCENES:
        assert name in found, name
    for name in V19_SCENES:
        sc = found[name]
        game = scenes._new_game()
        sc.func(game)
        for _ in range(sc.steps):
            game.step_frame(FIXED_DT, [])
        top = game.stack.top
        if name.startswith("settings"):
            assert isinstance(top, SettingsState)
        if name == "settings_reset_confirm":
            assert top.reset_open and 0.4 < top.hold.progress < 0.6
        if name == "stats_close":
            assert top.close_button.focused
        small = pygame.transform.scale(game.screen, (64, 36))
        colors = {tuple(small.get_at((x, y)))[:3] for x in range(64) for y in range(36)}
        assert len(colors) > 8, name
        game.close()


def test_settings_scene_rows_unchanged():
    """Senan `settings` (fyrsti flipi): línurnar níu á sömu hnitum; flipastikan og „Loka“
    eru nýjar (utan listans)."""
    from solhvorf import scenes
    from solhvorf.states.settings import row_rect
    scenes.discover()
    sc = scenes.SCENES["settings"]
    game = scenes._new_game()
    sc.func(game)
    for _ in range(sc.steps):
        game.step_frame(FIXED_DT, [])
    s = game.stack.top
    assert s.tab == "almennt" and s.keys == EXPECTED["settings_rows"]
    for i, w in enumerate(s.widgets):
        assert w.rect == row_rect(i)
    assert s.tabs.index == 0 and s.close_button.rect == pygame.Rect(944, 108, 96, 32)
    game.close()
