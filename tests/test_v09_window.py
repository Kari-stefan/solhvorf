"""v3 · V09 (PLAN-V3.md, V09): glugginn.

Hrein föll `core/window.py` (stærðir, skölun, vörpun músar, tákn og kross), headless-leiðin
óbreytt (`game.window is game.screen`), fókus og lágmörkun, Alt+Enter, og gluggaleiðin
með dummy-reklinum í sér ferli (`_windowed`), svo skjár prófanna breytist ekki.

Tvö próf eru samsetningarpróf: `test_focus_lost_pauses_run` stenst eftir kóðabút V09 í
`states/run.py` (`RunState.on_focus_lost`) og `test_created_new` eftir kóðabút V09 í
`meta/save.py` (`SaveManager.created_new`).
"""

import ast
import json
import os
import subprocess
import sys
import textwrap
from pathlib import Path

import pygame
import pytest

from solhvorf import content
from solhvorf.config import FIXED_DT, PALETTE, WINDOW, WORLD
from solhvorf.core import window as win
from solhvorf.core.input import InputManager
from solhvorf.sprites import EXTRA_SPRITES
from solhvorf.states.base import GameState

ROOT = Path(__file__).resolve().parents[1]
SUBPROCESS_TIMEOUT_S = 180
UI_CURSOR_ROWS = [
    ".....k.....", "....kWk....", "....kWk....", "....kWk....", ".kkk.k.kkk.",
    "kWWWk.kWWWk", ".kkk.k.kkk.", "....kWk....", "....kWk....", "....kWk....",
    ".....k.....",
]


# ── Hjálparföll ───────────────────────────────────
def _game(save_path=None):
    from solhvorf.game import Game
    return Game(headless=True, save_path=save_path, audio=False)


def _ev(etype, **data):
    return pygame.event.Event(etype, **data)


def _key(etype, key, mod=0):
    return pygame.event.Event(etype, key=key, mod=mod, unicode="", scancode=0)


def _audio_calls(monkeypatch, game):
    calls = []
    monkeypatch.setattr(game.audio, "pause", lambda: calls.append("pause"))
    monkeypatch.setattr(game.audio, "resume", lambda: calls.append("resume"))
    return calls


def _rgba(ch):
    c = pygame.Color(PALETTE[ch])
    return (c.r, c.g, c.b, 255)


class _Hooked(GameState):
    """Skjár með on_focus_lost (telur köll)."""

    def __init__(self, game):
        super().__init__(game)
        self.lost = 0

    def on_focus_lost(self):
        self.lost += 1


class _Painter(GameState):
    """Teiknar nýjan lit í hverjum ramma (telur teikningar)."""

    def __init__(self, game):
        super().__init__(game)
        self.draws = 0

    def draw(self, surf, alpha):
        self.draws += 1
        surf.fill(((self.draws * 37) % 256, (self.draws * 11) % 256, 90))


# ── Hrein föll ────────────────────────────────────
def test_present_rect():
    assert win.present_rect((1920, 1080)) == (3, pygame.Rect(0, 0, 1920, 1080))
    assert win.present_rect((1366, 768)) == (2, pygame.Rect(43, 24, 1280, 720))
    assert win.present_rect((1280, 720)) == (2, pygame.Rect(0, 0, 1280, 720))
    k, rect = win.present_rect((2560, 1440))
    assert k == 4 and rect == pygame.Rect(0, 0, 2560, 1440)
    k, rect = win.present_rect((3840, 2160))
    assert k == 6 and rect == pygame.Rect(0, 0, 3840, 2160)
    # afgangurinn er jafn beggja vegna (miðjað), kvarðinn aldrei undir 1
    k, rect = win.present_rect((2000, 1200))
    assert k == 3 and rect == pygame.Rect(40, 60, 1920, 1080)
    assert win.present_rect((500, 300))[0] == 1


def test_window_scale_and_start_fullscreen():
    assert win.VIEW_PX == (640, 360) and win.CHROME_PX == (16, 48)
    assert win.TASKBAR_PX == 48 and win.MIN_WINDOW_K == 2
    assert win.usable_area((2560, 1440)) == (2560, 1392)
    assert win.usable_area((1920, 1080)) == (1920, 1032)
    assert win.window_scale((2560, 1392)) == 3
    assert win.window_scale((1920, 1032)) == 2
    assert win.window_scale((800, 500)) == 1               # aldrei undir 1
    assert win.pick_start_fullscreen((1280, 672))
    assert win.pick_start_fullscreen((1366, 720))
    assert not win.pick_start_fullscreen((2560, 1392))
    assert not win.pick_start_fullscreen((1920, 1032))


def test_map_event():
    for size in ((1366, 768), (1920, 1080), (2560, 1440), (1280, 720)):
        _k, rect = win.present_rect(size)
        mid = win.map_event(_ev(pygame.MOUSEMOTION, pos=rect.center, rel=(3, 4),
                                buttons=(0, 0, 0)), rect)
        assert mid.type == pygame.MOUSEMOTION and mid.pos == (640, 360), size
        assert mid.rel == (3, 4)
        tl = win.map_event(_ev(pygame.MOUSEBUTTONDOWN, pos=rect.topleft, button=1), rect)
        assert tl.pos == (0, 0) and tl.button == 1
        br = win.map_event(_ev(pygame.MOUSEBUTTONUP, pos=(rect.right - 1, rect.bottom - 1),
                               button=3), rect)
        assert br.pos == (1279, 719) and br.button == 3
        # utan rammans: klemmt
        out_tl = win.map_event(_ev(pygame.MOUSEMOTION, pos=(rect.x - 30, rect.y - 30),
                                   rel=(0, 0), buttons=(0, 0, 0)), rect)
        assert out_tl.pos == (0, 0)
        out_br = win.map_event(_ev(pygame.MOUSEMOTION, pos=(rect.right + 50, rect.bottom + 9),
                                   rel=(0, 0), buttons=(0, 0, 0)), rect)
        assert out_br.pos == (1279, 719)
    # k = 1 (gluggi 1000 × 600, rammi 640 × 360 í (180, 120)): hver gluggapixill er 2 × 2
    _k, rect = win.present_rect((1000, 600))
    assert rect == pygame.Rect(180, 120, 640, 360)
    assert win.map_event(_ev(pygame.MOUSEMOTION, pos=(500, 300), rel=(0, 0),
                             buttons=(0, 0, 0)), rect).pos == (640, 360)
    assert win.map_event(_ev(pygame.MOUSEMOTION, pos=(819, 479), rel=(0, 0),
                             buttons=(0, 0, 0)), rect).pos == (1278, 718)
    assert win.map_event(_ev(pygame.MOUSEMOTION, pos=(5, 5), rel=(0, 0),
                             buttons=(0, 0, 0)), rect).pos == (0, 0)
    # 1366 × 768: x' = (x − 43) × 1280 // 1280
    _k, rect = win.present_rect((1366, 768))
    assert win.map_event(_ev(pygame.MOUSEMOTION, pos=(143, 124), rel=(0, 0),
                             buttons=(0, 0, 0)), rect).pos == (100, 100)
    # lyklaatburður og atburður án pos koma óbreyttir til baka
    key = _key(pygame.KEYDOWN, pygame.K_a)
    assert win.map_event(key, rect) is key
    wheel = _ev(pygame.MOUSEWHEEL, x=0, y=1)
    assert win.map_event(wheel, rect) is wheel


def test_icon():
    icon = win.make_icon()
    assert icon.get_size() == (32, 32)
    assert icon.get_flags() & pygame.SRCALPHA
    opaque = {tuple(icon.get_at((x, y))) for x in range(32) for y in range(32)
              if icon.get_at((x, y)).a > 0}
    assert len(opaque) > 3
    # luktin (9 × 12) í (3, 2) á 16 × 16 grunnmynd, sköluð ×2: í (6, 4) í tákninu
    grid = EXTRA_SPRITES["u_lukt"]["grid"]
    assert (len(grid[0]), len(grid)) == (9, 12)
    half = pygame.transform.scale(icon, (16, 16))
    for y in range(16):
        for x in range(16):
            gx, gy = x - 3, y - 2
            inside = 0 <= gx < 9 and 0 <= gy < 12
            ch = grid[gy][gx] if inside else "."
            got = tuple(half.get_at((x, y)))
            if ch == ".":
                assert got[3] == 0, (x, y)
            else:
                assert got == _rgba(ch), (x, y)
            # hver pixill grunnmyndarinnar er 2 × 2 reitur í tákninu
            for dy in (0, 1):
                for dx in (0, 1):
                    assert tuple(icon.get_at((2 * x + dx, 2 * y + dy))) == got


def test_cursor():
    assert content.REGISTRY.loaded
    assert EXTRA_SPRITES["ui_cursor"]["grid"] == UI_CURSOR_ROWS
    assert ("sprite", "ui_cursor", "v09_window") in content.REGISTRY.entries
    assert set("".join(UI_CURSOR_ROWS)) == {".", "W", "k"}
    assert [win.cursor_scale(k) for k in (2, 3, 4, 6)] == [2, 2, 3, 4]
    assert win.cursor_scale(1) == 1
    for s in (1, 2, 3, 4):
        surf = win.cursor_surface(s)
        assert surf.get_size() == (11 * s, 11 * s)
        hot = win.cursor_hotspot(s)
        assert hot == (5 * s + s // 2, 5 * s + s // 2)
        assert surf.get_at(hot).a == 0                      # gat í miðju
        assert tuple(surf.get_at((5 * s, 1 * s))) == _rgba("W")
        assert tuple(surf.get_at((5 * s, 0))) == _rgba("k")
        cursor = win.make_cursor(s)
        assert isinstance(cursor, pygame.cursors.Cursor) and cursor.type == "color"
        assert tuple(cursor.data[0]) == hot
        assert cursor.data[1].get_size() == (11 * s, 11 * s)


def test_input_minimized_releases_keys():
    im = InputManager()
    im.process_event(_key(pygame.KEYDOWN, pygame.K_a))
    im.process_event(_ev(pygame.MOUSEBUTTONDOWN, pos=(5, 5), button=1))
    assert im.held("move_left") and im.held("primary")
    im.process_event(_ev(pygame.WINDOWMINIMIZED))
    assert not im.held("move_left") and not im.held("primary")


def test_audio_pause_resume(monkeypatch):
    from solhvorf.audio.audio import AudioManager
    calls = []
    monkeypatch.setattr(pygame.mixer, "pause", lambda: calls.append("pause"))
    monkeypatch.setattr(pygame.mixer, "unpause", lambda: calls.append("unpause"))
    off = AudioManager(enabled=False)
    off.pause()
    off.resume()
    assert calls == []
    on = AudioManager(enabled=True)
    on.resume()                                 # ekkert án pause
    assert calls == []
    on.pause()
    on.resume()
    on.resume()
    assert calls == ["pause", "unpause"]


def test_paused_audio_starts_nothing():
    """Samsetning bylgju 2 (ákvörðun aðallotu): meðan pause() gildir fara play() og
    set_music ekki af stað; beiðni play() telst dropped[id]["muted"]; valin lykkja fer
    af stað í update() eftir resume()."""
    from solhvorf.audio import sounds
    from solhvorf.audio.audio import AudioManager, RESERVED_CHANNELS
    from solhvorf.core.events import EventBus
    frame = 1 / 60
    a = AudioManager(events=EventBus(), settings={"master_volume": 0.8, "sfx_volume": 0.5,
                                                  "music_volume": 0.6, "muted": False})
    assert a.init() is True
    pygame.mixer.stop()
    assert a.load_all() == len(sounds.ALL_IDS)
    n = pygame.mixer.get_num_channels()

    def busy():
        return [i for i in range(n) if pygame.mixer.Channel(i).get_busy()]

    try:
        a.pause()
        assert a.play("hit") is False and a.play("swing") is False
        assert a.requests == {"hit": 1, "swing": 1}
        assert a.dropped == {"hit": {"muted": 1}, "swing": {"muted": 1}}
        assert a.counts == {}
        a.events.emit("floor_entered", biome=1)          # set_music("drone_hraun")
        a.events.emit("room_cleared")                     # play("room_clear")
        a.events.flush()
        assert a.music == "drone_hraun" and a.dropped["room_clear"] == {"muted": 1}
        for _ in range(30):
            a.update(frame)
        assert busy() == [] and a._music_on is None
        a.resume()
        a.update(frame)
        assert a._music_on == "drone_hraun" and busy() == [0]
        assert a.play("hit") is True and a.last_channel.id >= RESERVED_CHANNELS
        assert a.counts == {"hit": 1}
        # Skipt um lykkju í bið: sú gamla dofnar, sú nýja fer ekki af stað fyrr en eftir
        # resume()
        a.pause()
        a.set_music("drone_is")
        for _ in range(60):
            a.update(frame)
        assert a._music_on is None and not pygame.mixer.Channel(0).get_busy()
        a.resume()
        a.update(frame)
        assert a._music_on == "drone_is" and pygame.mixer.Channel(0).get_busy()
        for sid, asked in a.requests.items():
            assert asked == a.counts.get(sid, 0) + sum(a.dropped.get(sid, {}).values())
    finally:
        a.resume()
        a.stop()


# ── Headless: óbreytt leið ────────────────────────
def test_headless_window_is_screen(monkeypatch):
    game = _game()
    try:
        assert game.window is game.screen
        assert game.screen.get_size() == WINDOW
        assert game.view_rect == pygame.Rect((0, 0), WINDOW) and game.view_k == 2

        def no_surface(*a, **k):
            raise AssertionError("present() bjó til Surface")
        monkeypatch.setattr(pygame, "Surface", no_surface)
        game.present()
        monkeypatch.undo()
        # músin er ekki vörpuð né klemmd í headless (botinn og prófin óbreytt)
        game.step_frame(FIXED_DT, [_ev(pygame.MOUSEMOTION, pos=(1500, -20), rel=(0, 0),
                                        buttons=(0, 0, 0))])
        assert game.input.mouse_pos == (1500, -20)
    finally:
        game.close()


def test_new_save_headless_keeps_fullscreen_default(tmp_path):
    path = tmp_path / "save.json"
    game = _game(path)
    try:
        assert game.settings["fullscreen"] is False
        assert json.loads(path.read_text(encoding="utf-8"))["settings"]["fullscreen"] is False
    finally:
        game.close()


# ── Fókus og lágmörkun ────────────────────────────
def test_focus_lost_pauses_run(monkeypatch):
    """Bíður samsetningar (states/run.py: RunState.on_focus_lost, kóðabútur V09)."""
    from solhvorf.states.pause import PauseState
    from solhvorf.states.run import RunState
    game = _game()
    try:
        run = RunState(game)
        game.stack.switch(run, seed=WORLD["fallback_seed"])
        game.step_frame(FIXED_DT, [])
        calls = _audio_calls(monkeypatch, game)
        assert run.player is not None and not run.player.dead
        game.step_frame(FIXED_DT, [_ev(pygame.WINDOWFOCUSLOST)])
        assert isinstance(game.stack.top, PauseState)
        assert game.stack.top.run is run and game.stack.states[-2] is run
        assert calls == ["pause"]
        game.step_frame(FIXED_DT, [_ev(pygame.WINDOWFOCUSGAINED)])
        assert calls == ["pause", "resume"]
        assert isinstance(game.stack.top, PauseState)     # pásan helst
        # pásan efst: annar fókusmissir gerir ekkert meira
        game.step_frame(FIXED_DT, [_ev(pygame.WINDOWFOCUSLOST)])
        assert len(game.stack) == 2
    finally:
        game.close()
    # Sunna dáin (_death_ms sett): engin pása
    game = _game()
    try:
        run = RunState(game)
        game.stack.switch(run, seed=WORLD["fallback_seed"])
        game.step_frame(FIXED_DT, [])
        run._death_ms = 0.0
        run.on_focus_lost()
        assert game.stack.top is run
    finally:
        game.close()


def test_focus_lost_ignored_elsewhere(monkeypatch):
    from solhvorf.states.main_menu import MainMenuState
    from solhvorf.states.pause import PauseState
    from solhvorf.states.run import RunState
    # aðalvalmynd
    game = _game()
    try:
        game.stack.switch(MainMenuState(game))
        game.step_frame(FIXED_DT, [])
        calls = _audio_calls(monkeypatch, game)
        top = game.stack.top
        game.step_frame(FIXED_DT, [_ev(pygame.WINDOWFOCUSLOST)])
        assert game.stack.top is top and len(game.stack) == 1
        assert calls == ["pause"]
    finally:
        game.close()
    # yfirlag (pása) efst í runi
    game = _game()
    try:
        run = RunState(game)
        game.stack.switch(run, seed=WORLD["fallback_seed"])
        game.stack.push(PauseState(game), run=run)
        game.step_frame(FIXED_DT, [])
        pause = game.stack.top
        game.step_frame(FIXED_DT, [_ev(pygame.WINDOWFOCUSLOST)])
        assert game.stack.top is pause and len(game.stack) == 2
    finally:
        game.close()
    # auto_pause False: run heldur áfram
    game = _game()
    try:
        run = RunState(game)
        game.stack.switch(run, seed=WORLD["fallback_seed"])
        game.step_frame(FIXED_DT, [])
        game.settings["auto_pause"] = False
        game.step_frame(FIXED_DT, [_ev(pygame.WINDOWFOCUSLOST)])
        assert game.stack.top is run
    finally:
        game.close()


def test_focus_hook_and_audio_settings(monkeypatch):
    game = _game()
    try:
        state = _Hooked(game)
        game.stack.switch(state)
        calls = _audio_calls(monkeypatch, game)
        game.step_frame(FIXED_DT, [_ev(pygame.WINDOWFOCUSLOST)])
        assert state.lost == 1 and calls == ["pause"]
        game.step_frame(FIXED_DT, [_ev(pygame.WINDOWFOCUSGAINED)])
        assert calls == ["pause", "resume"]
        game.step_frame(FIXED_DT, [_ev(pygame.WINDOWMINIMIZED)])
        assert state.lost == 2 and calls[-1] == "pause" and game._minimized
        game.step_frame(FIXED_DT, [_ev(pygame.WINDOWRESTORED)])
        assert calls[-1] == "resume" and not game._minimized
        # stillingarnar (V19 bætir línunum við; sjálfgildi True)
        game.settings["auto_pause"] = False
        game.settings["mute_unfocused"] = False
        n = len(calls)
        game.step_frame(FIXED_DT, [_ev(pygame.WINDOWFOCUSLOST)])
        assert state.lost == 2 and calls[n:] == []
    finally:
        game.close()


def test_minimized_skips_draw(monkeypatch):
    game = _game()
    try:
        painter = _Painter(game)
        game.stack.switch(painter)
        game.step_frame(FIXED_DT, [])
        game.step_frame(FIXED_DT, [_ev(pygame.WINDOWMINIMIZED)])
        assert game._minimized
        before = pygame.image.tobytes(game.screen, "RGB")
        draws = painter.draws
        flips = []
        monkeypatch.setattr(pygame.display, "flip", lambda: flips.append(1))
        for _ in range(20):
            game.step_frame(FIXED_DT, [])
        assert pygame.image.tobytes(game.screen, "RGB") == before
        assert painter.draws == draws and flips == []
        game.step_frame(FIXED_DT, [_ev(pygame.WINDOWRESTORED)])
        assert not game._minimized
        assert painter.draws == draws + 1 and flips == [1]
        assert pygame.image.tobytes(game.screen, "RGB") != before
        # WINDOWFOCUSGAINED tekur lágmörkunina líka af
        game.step_frame(FIXED_DT, [_ev(pygame.WINDOWMINIMIZED)])
        game.step_frame(FIXED_DT, [_ev(pygame.WINDOWFOCUSGAINED)])
        assert not game._minimized
    finally:
        game.close()


# ── Alt+Enter ─────────────────────────────────────
def test_alt_enter_toggles_fullscreen_only(tmp_path):
    from solhvorf.states.hub import HubState
    from solhvorf.states.main_menu import MainMenuState
    path = tmp_path / "save.json"
    game = _game(path)

    def disk():
        return json.loads(path.read_text(encoding="utf-8"))["settings"]["fullscreen"]
    try:
        menu = MainMenuState(game)
        game.stack.switch(menu)
        game.step_frame(FIXED_DT, [])
        assert game.settings["fullscreen"] is False
        game.step_frame(FIXED_DT, [_key(pygame.KEYDOWN, pygame.K_RETURN, pygame.KMOD_LALT)])
        assert not game.input.held("confirm")
        game.step_frame(FIXED_DT, [_key(pygame.KEYUP, pygame.K_RETURN, pygame.KMOD_LALT)])
        assert game.settings["fullscreen"] is True and disk() is True
        assert game.stack.top is menu and len(game.stack) == 1       # enginn hnappur
        assert game.screen.get_size() == WINDOW
        # hægri Alt og Enter á talnaborði víxla líka
        game.step_frame(FIXED_DT, [_key(pygame.KEYDOWN, pygame.K_KP_ENTER, pygame.KMOD_RALT)])
        game.step_frame(FIXED_DT, [_key(pygame.KEYUP, pygame.K_KP_ENTER, pygame.KMOD_RALT)])
        assert game.settings["fullscreen"] is False and disk() is False
        assert game.stack.top is menu
        # Enter án Alt virkjar hnappinn („Byrja“ → baðstofan)
        game.step_frame(FIXED_DT, [_key(pygame.KEYDOWN, pygame.K_RETURN)])
        game.step_frame(FIXED_DT, [_key(pygame.KEYUP, pygame.K_RETURN)])
        assert isinstance(game.stack.top, HubState)
        assert game.settings["fullscreen"] is False
    finally:
        game.close()


# ── Vistun: ný skrá ───────────────────────────────
def test_created_new(tmp_path, windowed):
    """Bíður samsetningar (meta/save.py: SaveManager.created_new, kóðabútur V09)."""
    from solhvorf.meta.save import SaveManager
    path = tmp_path / "save.json"
    saves = SaveManager(path)
    saves.load()
    assert saves.created_new is True
    saves.load()
    assert saves.created_new is False
    again = SaveManager(path)
    again.load()
    assert again.created_new is False
    memory = SaveManager(None)
    memory.load()
    assert memory.created_new is False
    # Ný vistun í glugga: fullscreen sett og vistað; sjálfgildið helst False
    assert windowed["new_save_fullscreen"] is True
    assert windowed["disk_fullscreen"] is True


# ── Gluggaleiðin (dummy-rekill, sér ferli) ────────
WINDOWED_SCRIPT = r"""
import json, os, sys
os.environ.pop("SDL_WINDOWS_DPI_AWARENESS", None)
import pygame
from solhvorf.config import FIXED_DT, WINDOW
from solhvorf.core.window import cursor_scale
from solhvorf.game import Game

save = sys.argv[1]
out = {}
game = Game(headless=False, save_path=save, audio=False)
out["dpi"] = os.environ.get("SDL_WINDOWS_DPI_AWARENESS")
out["window_is_screen"] = game.window is game.screen
out["screen_size"] = list(game.screen.get_size())
out["new_save_fullscreen"] = game.settings["fullscreen"]
with open(save, encoding="utf-8") as fh:
    out["disk_fullscreen"] = json.load(fh)["settings"]["fullscreen"]
out["desktop"] = list(pygame.display.get_desktop_sizes()[0])
out["start_fullscreen"] = game._start_fullscreen
out["fullscreen_on"] = game._fullscreen_on
out["start_window"] = list(game.window.get_size())
min_size_start = list(game._get_sdl_window().minimum_size)     # samsetning bylgju 2

# fullscreen af og á (Window.set_windowed / set_fullscreen)
game._apply_fullscreen(False)
out["windowed_size"] = list(game.window.get_size())
out["windowed_rect"] = list(game.view_rect)
game._apply_fullscreen(True)
out["fs_size"] = list(game.window.get_size())
out["fs_rect"] = list(game.view_rect)
min_size_fs = list(game._get_sdl_window().minimum_size)        # samsetning bylgju 2

# Alt+Enter: stillingin víxlast og Enter fer ekki í InputManager
before = game.settings["fullscreen"]
game.step_frame(FIXED_DT, [pygame.event.Event(pygame.KEYDOWN, key=pygame.K_RETURN,
                                              mod=pygame.KMOD_LALT, unicode="", scancode=0)])
out["alt_enter_flipped"] = game.settings["fullscreen"] is (not before)
out["alt_enter_confirm"] = game.input.held("confirm")
with open(save, encoding="utf-8") as fh:
    out["alt_enter_disk"] = json.load(fh)["settings"]["fullscreen"] is game.settings["fullscreen"]

# Mynstur á skjánum: 4 × 4 reitir 320 × 180 í ólíkum litum
def pattern():
    for j in range(4):
        for i in range(4):
            game.screen.fill((40 + 50 * i, 30 + 60 * j, 200 - 40 * i),
                             (320 * i, 180 * j, 320, 180))

made = []
real_surface = pygame.Surface
class Counting(real_surface):
    def __init__(self, *a, **k):
        made.append(1)
        super().__init__(*a, **k)

def resize(size):
    pygame.display.set_mode(size, pygame.RESIZABLE)
    game.step_frame(FIXED_DT, [pygame.event.Event(pygame.VIDEORESIZE, size=size,
                                                  w=size[0], h=size[1])])
    pattern()
    pygame.Surface = Counting
    try:
        game.present()
        game.present()
    finally:
        pygame.Surface = real_surface
    w = game.window
    r = game.view_rect
    centers = []
    for j in range(4):
        for i in range(4):
            sx, sy = 160 + 320 * i, 90 + 180 * j
            wx = r.x + sx * r.w // WINDOW[0]
            wy = r.y + sy * r.h // WINDOW[1]
            centers.append(tuple(w.get_at((wx, wy)))[:3] == tuple(game.screen.get_at((sx, sy)))[:3])
    corners = [tuple(w.get_at(p))[:3] for p in ((0, 0), (w.get_width() - 1, w.get_height() - 1))]
    exact = None
    if r.size == WINDOW:
        exact = (pygame.image.tobytes(w.subsurface(r), "RGB")
                 == pygame.image.tobytes(game.screen, "RGB"))
    return {"size": list(w.get_size()), "k": game.view_k, "rect": list(r),
            "centers": all(centers), "corners": corners, "exact": exact}

out["p1366"] = resize((1366, 768))
out["p1920"] = resize((1920, 1080))
out["p1000"] = resize((1000, 600))
out["present_surfaces"] = len(made)

# Mús í glugganum 1000 × 600 (rammi 640 × 360 í (180, 120)) → 1280 × 720
game.step_frame(FIXED_DT, [pygame.event.Event(pygame.MOUSEMOTION, pos=(500, 300),
                                              rel=(0, 0), buttons=(0, 0, 0))])
out["mouse_mid"] = list(game.input.mouse_pos)
game.step_frame(FIXED_DT, [pygame.event.Event(pygame.MOUSEBUTTONDOWN, pos=(999, 0),
                                              button=1)])
out["mouse_corner"] = list(game.input.mouse_pos)
game.step_frame(FIXED_DT, [pygame.event.Event(pygame.MOUSEBUTTONUP, pos=(999, 0),
                                              button=1)])

# Bendill: kross í baðstofunni án spjalds, ör annars og þegar crosshair er af
from solhvorf.states.hub import HubState
game.stack.switch(HubState(game))
game.step_frame(FIXED_DT, [])
out["cursor_hub"] = list(game._cursor_key)
out["cursor_scale"] = cursor_scale(game.view_k)
game.settings["crosshair"] = False
game.step_frame(FIXED_DT, [])
out["cursor_off"] = list(game._cursor_key)

# Lágmarkað: present og flip sleppt
flips = []
real_flip = pygame.display.flip
pygame.display.flip = lambda: flips.append(1)
game.step_frame(FIXED_DT, [pygame.event.Event(pygame.WINDOWMINIMIZED)])
game.step_frame(FIXED_DT, [])
out["minimized_flips"] = len(flips)
game.step_frame(FIXED_DT, [pygame.event.Event(pygame.WINDOWRESTORED)])
out["restored_flips"] = len(flips)
pygame.display.flip = real_flip

# Samsetning bylgju 2: minnsta stærð gluggans 640 × 360, líka eftir nýtt vsync
out["min_size_start"] = min_size_start
out["min_size_fs"] = min_size_fs
game._apply_vsync(not game._vsync_on)
sdl = game._get_sdl_window()
out["min_size_vsync"] = list(sdl.minimum_size)
sdl.size = (320, 200)
out["shrunk_size"] = list(sdl.size)
game.close()
pygame.quit()
print(json.dumps(out))
"""


@pytest.fixture(scope="module")
def windowed(tmp_path_factory):
    """Game í glugga með dummy-reklinum, í nýju ferli (skjár prófanna breytist ekki);
    vistun í tmp-möppu. Skilar athugununum sem JSON-dict."""
    tmp = tmp_path_factory.mktemp("v09_windowed")
    save = tmp / "save.json"
    env = dict(os.environ)
    env.update({"SDL_VIDEODRIVER": "dummy", "SDL_AUDIODRIVER": "dummy",
                "PYGAME_HIDE_SUPPORT_PROMPT": "1", "PYTHONIOENCODING": "utf-8"})
    env.setdefault("SOLHVORF_HOME", str(tmp / "home"))
    env.pop("SDL_WINDOWS_DPI_AWARENESS", None)
    env["PYTHONPATH"] = os.pathsep.join(p for p in (str(ROOT), env.get("PYTHONPATH")) if p)
    proc = subprocess.run([sys.executable, "-c", textwrap.dedent(WINDOWED_SCRIPT), str(save)],
                          cwd=ROOT, env=env, capture_output=True, text=True,
                          encoding="utf-8", timeout=SUBPROCESS_TIMEOUT_S)
    assert proc.returncode == 0, proc.stderr
    return json.loads(proc.stdout.strip().splitlines()[-1])


def test_windowed_game_dummy_driver(windowed):
    w = windowed
    assert w["dpi"] == "permonitorv2"
    assert w["window_is_screen"] is False and w["screen_size"] == list(WINDOW)
    # dummy-skjáborðið (1024 × 768): window_scale = 1 < 2 → ræst í fullscreen
    usable = win.usable_area(w["desktop"])
    assert w["start_fullscreen"] is win.pick_start_fullscreen(usable)
    k = win.window_scale(usable)
    assert w["windowed_size"] == [640 * k, 360 * k]
    assert w["windowed_rect"] == list(win.present_rect(w["windowed_size"])[1])
    assert w["fs_size"] == w["desktop"]
    assert w["fs_rect"] == list(win.present_rect(w["desktop"])[1])
    if w["start_fullscreen"]:
        assert w["fullscreen_on"] is True and w["start_window"] == w["desktop"]


def test_windowed_alt_enter(windowed):
    assert windowed["alt_enter_flipped"] is True
    assert windowed["alt_enter_confirm"] is False
    assert windowed["alt_enter_disk"] is True


def test_windowed_present_scales(windowed):
    p = windowed["p1366"]
    assert p["size"] == [1366, 768] and p["k"] == 2 and p["rect"] == [43, 24, 1280, 720]
    assert p["exact"] is True and p["centers"] is True
    assert p["corners"] == [[0, 0, 0], [0, 0, 0]]          # afgangurinn svartur
    p = windowed["p1920"]
    assert p["size"] == [1920, 1080] and p["k"] == 3 and p["rect"] == [0, 0, 1920, 1080]
    assert p["centers"] is True
    p = windowed["p1000"]
    assert p["size"] == [1000, 600] and p["k"] == 1 and p["rect"] == [180, 120, 640, 360]
    assert p["centers"] is True
    assert p["corners"] == [[0, 0, 0], [0, 0, 0]]
    assert windowed["present_surfaces"] == 0          # ekkert nýtt Surface í present()


def test_windowed_mouse_mapping(windowed):
    assert windowed["mouse_mid"] == [640, 360]
    assert windowed["mouse_corner"] == [1279, 0]


def test_windowed_cursor(windowed):
    assert windowed["cursor_hub"] == ["cross", windowed["cursor_scale"]]
    assert windowed["cursor_off"] == ["arrow", None]


def test_windowed_minimized_skips_flip(windowed):
    assert windowed["minimized_flips"] == 0
    assert windowed["restored_flips"] == 1


def test_windowed_minimum_size(windowed):
    """Samsetning bylgju 2 (ákvörðun aðallotu): glugginn verður ekki minni en
    640 × 360, frá ræsingu, eftir fullscreen af og á og eftir nýtt vsync (set_mode)."""
    from solhvorf import game as game_mod
    assert game_mod.MIN_WINDOW_SIZE == (640, 360) == win.VIEW_PX
    assert windowed["min_size_start"] == [640, 360]
    assert windowed["min_size_fs"] == [640, 360]
    assert windowed["min_size_vsync"] == [640, 360]
    assert windowed["shrunk_size"][0] >= 640 and windowed["shrunk_size"][1] >= 360


def test_headless_sets_no_minimum_size(monkeypatch):
    """Headless: enginn SDL-gluggi sóttur vegna minnstu stærðar."""
    game = _game()
    try:
        monkeypatch.setattr(game, "_get_sdl_window",
                            lambda: (_ for _ in ()).throw(AssertionError("sótt")))
        game._set_minimum_size()
    finally:
        game.close()


# ── main.py, efnispakkinn og senan ────────────────
def test_main_sets_dpi_awareness_first():
    tree = ast.parse((ROOT / "main.py").read_text(encoding="utf-8"))
    main = next(n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name == "main")
    first = main.body[0]
    assert isinstance(first, ast.Expr) and isinstance(first.value, ast.Call)
    call = first.value
    assert ast.unparse(call.func) == "os.environ.setdefault"
    assert [ast.literal_eval(a) for a in call.args] == ["SDL_WINDOWS_DPI_AWARENESS",
                                                         "permonitorv2"]


def test_window_scene_registered():
    from solhvorf import scenes
    found = scenes.discover()
    assert "window_icon_cursor" in found
    assert found["window_icon_cursor"].module == "solhvorf.scenes.v09_window"
