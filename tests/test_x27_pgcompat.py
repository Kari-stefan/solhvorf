"""X27: SÓLHVÖRF á upstream pygame (2.6.1) og pygame-ce (2.5.8) — solhvorf/core/pgcompat.py.

Prófin keyra á hvoru sem er uppsett og bera saman nákvæmlega; þar sem pygame-ce hefur API
sjálft (message_box, Window, Channel.id) er sama athugun gerð á því sem það skilar."""

import json
import os
import subprocess
import sys
from pathlib import Path

import pygame
import pytest

from solhvorf.audio import policy, sounds
from solhvorf.audio.audio import RESERVED_CHANNELS, AudioManager
from solhvorf.core import pgcompat
from solhvorf.core.events import EventBus

CE = bool(getattr(pygame, "IS_CE", False))
ROOT = Path(__file__).resolve().parents[1]
DEFAULT = {"master_volume": 0.8, "sfx_volume": 0.5, "music_volume": 0.6, "muted": False}


# ── Hvaða pygame ──────────────────────────────────
def test_dist_name():
    assert pgcompat.IS_CE is CE
    assert pgcompat.DIST_NAME == ("pygame-ce" if CE else "pygame")


# ── install() ─────────────────────────────────────
def test_filled_after_import():
    import pygame._sdl2.video as video
    assert hasattr(pygame.display, "message_box")
    assert callable(pygame.display.message_box)
    if CE:      # pygame-ce: upprunalegi klasinn, óbreyttur
        assert pygame.Window is video.Window
    else:       # upstream: undirklasi með minimum_size
        assert pygame.Window is pgcompat.Window
        assert pygame.Window.__mro__[1] is video.Window
    assert callable(pygame.Window.from_display_module)
    assert pygame.WINDOWPOS_CENTERED == video.WINDOWPOS_CENTERED
    assert isinstance(pygame.WINDOWPOS_CENTERED, int)


def test_install_never_overwrites(monkeypatch):
    sentinel = object()
    monkeypatch.setattr(pygame.display, "message_box", sentinel)
    window, centered = pygame.Window, pygame.WINDOWPOS_CENTERED
    pgcompat.install()
    assert pygame.display.message_box is sentinel
    assert pygame.Window is window
    assert pygame.WINDOWPOS_CENTERED == centered


def test_install_idempotent(monkeypatch):
    sentinel = object()
    monkeypatch.setattr(pygame.display, "message_box", sentinel)
    before = (pygame.display.message_box, pygame.Window, pygame.WINDOWPOS_CENTERED)
    for _ in range(3):
        pgcompat.install()
        assert (pygame.display.message_box, pygame.Window,
                pygame.WINDOWPOS_CENTERED) == before


def test_install_fills_only_what_is_missing(monkeypatch):
    import pygame._sdl2
    import pygame._sdl2.video as video
    monkeypatch.delattr(pygame, "Window")
    monkeypatch.delattr(pygame, "WINDOWPOS_CENTERED")
    monkeypatch.delattr(pygame.display, "message_box")
    pgcompat.install()
    assert pygame.Window is pgcompat.Window
    assert pygame.Window.__mro__[1] is video.Window
    assert isinstance(vars(pygame.Window)["minimum_size"], property)
    assert pygame.WINDOWPOS_CENTERED == video.WINDOWPOS_CENTERED
    if hasattr(pygame._sdl2, "messagebox"):         # upstream
        assert pygame.display.message_box is pgcompat.message_box
    else:                                           # pygame-ce: ekkert til að vefja
        assert not hasattr(pygame.display, "message_box")


# ── Window.minimum_size ───────────────────────────
# Gluggar eru búnir til í sér ferli: nýr gluggi sendir glugga- og fókusatburði í biðröð
# prófaferlisins (Game.play les þá síðar), og upstream from_display_module() skráir
# hlutinn í SDL-glugga conftest.
WINDOW_SCRIPT = r"""
import gc, json
import pygame
from solhvorf.core import pgcompat
pygame.init()
pygame.display.set_mode((64, 48))
out = {"window_module": pygame.Window.__module__}
disp = pygame.Window.from_display_module()
out["display_is_window"] = type(disp) is pygame.Window
lib = None if pgcompat.IS_CE else pgcompat._sdl()
out["sdl_found"] = lib is not None
out["sdl_ptr"] = bool(lib.SDL_GetWindowFromID(disp.id)) if lib is not None else None
win = pygame.Window("x27", size=(800, 600))
try:
    win.minimum_size = (320, 200)
    out["min1"] = list(win.minimum_size)
    win.size = (100, 100)
    out["size1"] = list(win.size)
    win.minimum_size = (640, 360)
    out["min2"], out["size2"] = list(win.minimum_size), list(win.size)
    try:
        win.minimum_size = (-1, 10)
        out["negative"] = "ok"
    except ValueError:
        out["negative"] = "ValueError"
    out["min3"] = list(win.minimum_size)
    out["error"] = None
except AttributeError:
    out["error"] = "AttributeError"
    out["hasattr"] = hasattr(win, "minimum_size")
win.destroy()
# upstream: hluturinn úr from_display_module hverfur; næsti gluggaatburður má ekki hrynja
del disp
gc.collect()
junk = [bytearray(64) for _ in range(20000)]
pygame.display.set_mode((200, 150))
out["events_after_drop"] = len(pygame.event.get())
pygame.quit()
print(json.dumps(out))
"""


@pytest.fixture(scope="module")
def window_probe():
    env = dict(os.environ, SDL_VIDEODRIVER="dummy", SDL_AUDIODRIVER="dummy",
               PYGAME_HIDE_SUPPORT_PROMPT="1")
    out = subprocess.run([sys.executable, "-c", WINDOW_SCRIPT], cwd=ROOT, env=env,
                         timeout=120, capture_output=True, text=True)
    assert out.returncode == 0, (out.returncode, out.stderr[-2000:])
    return json.loads(out.stdout.strip().splitlines()[-1])


def test_window_class():
    """pygame-ce: pygame.Window er upprunalegi klasinn (eigið minimum_size); upstream:
    pgcompat.Window, undirklasi pygame._sdl2.video.Window."""
    import pygame._sdl2.video as video
    if CE:
        assert pygame.Window is video.Window
        assert pygame.Window.__module__ != pgcompat.__name__
        assert "minimum_size" in dir(pygame.Window)
    else:
        assert pygame.Window is pgcompat.Window
        assert pygame.Window.__mro__[1] is video.Window
        assert isinstance(vars(pygame.Window)["minimum_size"], property)


def test_window_probe_class(window_probe):
    assert window_probe["display_is_window"] is True
    if CE:
        assert window_probe["window_module"] != pgcompat.__name__
        assert window_probe["sdl_found"] is False and window_probe["sdl_ptr"] is None
    else:
        assert window_probe["window_module"] == pgcompat.__name__
        # Linux upstream: libSDL2 pygame finnst í /proc/self/maps, sama SDL-tilvik
        assert window_probe["sdl_found"] is True and window_probe["sdl_ptr"] is True


def test_minimum_size_set_and_read(window_probe):
    """Nýr gluggi með dummy-reklinum: minimum_size sett og lesið og glugginn verður ekki
    minni (pygame-ce: eigið minimum_size). Upstream án libSDL2: AttributeError."""
    p = window_probe
    if not CE and not p["sdl_found"]:
        assert p["error"] == "AttributeError" and p["hasattr"] is False
        return
    assert p["error"] is None
    assert p["min1"] == [320, 200] and p["size1"] == [320, 200]
    assert p["min2"] == [640, 360] and p["size2"] == [640, 360]
    assert p["negative"] == "ValueError" and p["min3"] == [640, 360]


def test_display_window_dropped_no_crash(window_probe):
    """Upstream: from_display_module() hluturinn geymdur (_DISPLAY_WINDOW), svo
    gluggaatburður eftir að tilvísunin hverfur hrynur ekki (ferlið skilaði 0)."""
    assert window_probe["events_after_drop"] >= 1


def test_minimum_size_attribute_error_without_sdl(monkeypatch):
    """Ekkert libSDL2 (None í geymslunni) eða enginn SDL-gluggi (NULL): AttributeError.
    Á gervihlut með .id (enginn gluggi búinn til)."""
    import types
    import pygame._sdl2.video as video
    prop = vars(pgcompat._window_class(video.Window))["minimum_size"]
    fake = types.SimpleNamespace(id=4242)
    monkeypatch.setitem(pgcompat._SDL_CACHE, "lib", None)
    with pytest.raises(AttributeError):
        prop.fget(fake)
    with pytest.raises(AttributeError):
        prop.fset(fake, (320, 200))

    class NoWindow:
        calls = []

        @staticmethod
        def SDL_GetWindowFromID(i):
            NoWindow.calls.append(i)
            return None
    monkeypatch.setitem(pgcompat._SDL_CACHE, "lib", NoWindow)
    with pytest.raises(AttributeError):
        prop.fget(fake)
    with pytest.raises(AttributeError):
        prop.fset(fake, (320, 200))
    assert NoWindow.calls == [4242, 4242]


def test_sdl_lookup_once(monkeypatch):
    calls = []
    monkeypatch.setattr(pgcompat, "_SDL_CACHE", {})
    monkeypatch.setattr(pgcompat, "_load_sdl", lambda: calls.append(1) or "lib")
    assert [pgcompat._sdl() for _ in range(3)] == ["lib"] * 3
    assert calls == [1]


def test_sdl_lookup_lazy_not_at_import():
    """Innflutningur (og install) leitar ekki að libSDL2; það gerist fyrst við minimum_size."""
    code = ("import solhvorf.core.pgcompat as p, pygame; "
            "print(sorted(p._SDL_CACHE), pygame.Window.__name__)")
    env = dict(os.environ, SDL_VIDEODRIVER="dummy", SDL_AUDIODRIVER="dummy")
    out = subprocess.run([sys.executable, "-c", code], cwd=ROOT, env=env, timeout=60,
                         capture_output=True, text=True)
    assert out.returncode == 0, out.stderr
    assert out.stdout.strip() == "[] Window"


# ── message_box → pygame._sdl2.messagebox ─────────
@pytest.fixture
def sdl2_calls(monkeypatch):
    """pygame._sdl2.messagebox skipt út fyrir skráningu (enginn gluggi)."""
    import pygame._sdl2
    calls = []

    def fake(title, message, **kw):
        calls.append((title, message, kw))
        return 7
    monkeypatch.setattr(pygame._sdl2, "messagebox", fake, raising=False)
    return calls


@pytest.mark.parametrize("kind", pgcompat.MESSAGE_TYPES)
def test_message_box_flags(sdl2_calls, kind):
    assert pgcompat.message_box("T", "M", message_type=kind) == 7
    (title, message, kw), = sdl2_calls
    assert (title, message) == ("T", "M")
    assert kw == {"window": None, "info": kind == "info", "warn": kind == "warn",
                  "error": kind == "error", "buttons": ("OK",), "return_button": 0,
                  "escape_button": -1}


def test_message_box_error_like_crash_py(sdl2_calls, monkeypatch):
    """Kallið í core/crash.py (message_type="error") fer á messagebox með error=True. Á
    upstream er það pygame.display.message_box sjálft, eins og install() setur það (conftest
    V18 hefur skipt því út í hverju prófi); á pygame-ce sama athugun á shim-inu."""
    if CE:
        box = pgcompat.message_box
    else:
        monkeypatch.delattr(pygame.display, "message_box")
        pgcompat.install()
        box = pygame.display.message_box
        assert box is pgcompat.message_box
    assert box("SÓLHVÖRF", "villa", message_type="error") == 7
    (title, message, kw), = sdl2_calls
    assert (title, message) == ("SÓLHVÖRF", "villa")
    assert (kw["error"], kw["info"], kw["warn"]) == (True, False, False)


def test_message_box_ce_semantics(sdl2_calls):
    """message=None: titillinn; neikvæðir vísar telja aftan frá; escape_button=None: -1."""
    pgcompat.message_box("T", None, buttons=["Já", "Nei", "Hætta"], return_button=-1,
                         escape_button=-2)
    (title, message, kw), = sdl2_calls
    assert (title, message) == ("T", "T")
    assert kw["buttons"] == ("Já", "Nei", "Hætta")
    assert (kw["return_button"], kw["escape_button"]) == (2, 1)
    with pytest.raises(ValueError):
        pgcompat.message_box("T", "M", message_type="villa")
    assert len(sdl2_calls) == 1


# ── Rásir með .id ─────────────────────────────────
@pytest.fixture
def audio():
    a = AudioManager(events=EventBus(), settings=dict(DEFAULT))
    assert a.init() is True
    pygame.mixer.stop()
    assert a.load_all() == len(sounds.ALL_IDS)
    yield a
    a.stop()


def test_channel_ids(audio):
    n = pygame.mixer.get_num_channels()
    assert n == policy.mixer_channels()
    for i in range(RESERVED_CHANNELS, n):
        ch = pgcompat.channel(i)
        assert ch.id == i
        if CE:
            assert type(ch) is pygame.mixer.Channel
        else:
            assert type(ch) is pgcompat.IdChannel
    with pytest.raises(IndexError):
        pgcompat.channel(n)


def test_channel_forwards_to_same_channel(audio):
    i = RESERVED_CHANNELS + 3
    snd, other = audio.sounds["hit"], audio.sounds["crit"]
    ch = pgcompat.channel(i)
    raw = pygame.mixer.Channel(i)
    assert not ch.get_busy()
    ch.play(snd)
    assert ch.get_busy() and raw.get_busy()
    assert ch.get_sound() is snd and raw.get_sound() is snd
    ch.set_volume(0.25)
    assert raw.get_volume() == pytest.approx(0.25, abs=0.01)
    raw.set_volume(0.75)
    assert ch.get_volume() == pytest.approx(0.75, abs=0.01)
    ch.stop()
    assert not ch.get_busy() and not raw.get_busy()
    assert ch.get_sound() is None and raw.get_sound() is None
    ch.play(snd)
    ch.queue(other)
    assert ch.get_queue() is other and raw.get_queue() is other
    assert ch.get_sound() is snd
    ch.fadeout(10)
    ch.stop()
    ch.stop()
    assert ch.get_busy() is raw.get_busy() is False
    assert ch.get_sound() is raw.get_sound()


def test_channel_identity_like_ce(audio):
    """Jöfnuður eftir hlut, eins og pygame.mixer.Channel í pygame-ce."""
    a, b = pgcompat.channel(RESERVED_CHANNELS), pgcompat.channel(RESERVED_CHANNELS)
    assert a is not b and a != b
    assert a.id == b.id == RESERVED_CHANNELS


def test_audio_manager_plays_with_channel_id(audio):
    assert audio.play("hit") is True
    assert audio.enabled is True
    assert audio.disabled_reason is None
    assert audio.last_channel.id >= RESERVED_CHANNELS
    assert audio.last_channel.get_sound() is audio.sounds["hit"]
    assert all(e[1].id >= RESERVED_CHANNELS for e in audio._plays)
    audio.update(1 / 60)
    assert audio.enabled is True


# ── --selfcheck ───────────────────────────────────
def test_selfcheck_line_names_dist(monkeypatch, tmp_path):
    import solhvorf.__main__ as cli
    monkeypatch.setenv("SOLHVORF_HOME", str(tmp_path / "home"))
    lines, failed = cli.selfcheck_lines()
    assert failed == []
    (line,) = [ln for ln in lines if " · SDL " in ln]
    sdl = ".".join(str(n) for n in pygame.get_sdl_version())
    assert line == f"{pgcompat.DIST_NAME}: {pygame.version.ver} · SDL {sdl}"
    assert line.startswith(f"{pgcompat.DIST_NAME}: ")
