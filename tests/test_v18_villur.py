# tests/test_v18_villur.py: V18 · villuskrá, villugluggi og björgun (PLAN-V3.md V18)
#
# Öll próf: SOLHVORF_HOME í tmp_path og pygame.display.message_box skipt út (glugginn má
# aldrei birtast í prófum). main.main kallar á pygame.quit() í finally; því er skipt út
# hér svo pygame lotunnar (conftest) haldist.
import datetime
import glob
import io
import json
import logging
import os
import platform
import sys
from types import SimpleNamespace

import pygame
import pytest

from solhvorf import addons, config
from solhvorf.addons import Addon, AddonHost
from solhvorf.config import FIXED_DT, TITLE, WORLD
from solhvorf.core import crash, paths
from solhvorf.core.events import EventBus


# ── Umgjörð ──────────────────────────────────────
@pytest.fixture
def home(tmp_path, monkeypatch):
    path = tmp_path / "home"
    monkeypatch.setenv(paths.ENV_HOME, str(path))
    monkeypatch.delenv(crash.ENV_CRASH_TEST, raising=False)
    return path


@pytest.fixture(autouse=True)
def boxes(monkeypatch):
    """Hvert kall á message_box skráð í stað glugga."""
    calls = []

    def box(title, message, message_type="info", **kw):
        calls.append({"title": title, "message": message, "type": message_type, **kw})
        return 0

    monkeypatch.setattr(pygame.display, "message_box", box)
    yield calls


@pytest.fixture(autouse=True)
def _clean():
    addons.select(None)
    yield
    crash.uninstall_logging()
    addons.select(None)


def _game(save_path=None):
    from solhvorf.game import Game
    return Game(headless=True, save_path=save_path, audio=False)


def _windowed(game):
    """Gluggi (líkt eftir; enginn gluggi opnast): villuglugginn birtist aðeins utan
    headless (ákvörðun aðallotu í samsetningu bylgju 4)."""
    game.headless = False
    game.window = game.screen
    return game


def _run(game, classes=(), **kw):
    from solhvorf.states.run import RunState
    kw.setdefault("seed", WORLD["fallback_seed"])
    game.stack.switch(RunState(game), addon_classes=list(classes), **kw)
    return game.stack.top


def _reports(home):
    """Villuskýrslurnar (crash-ÁÁÁÁMMDD-HHMMSS[-n].txt) í log-möppunni."""
    return sorted(p for p in glob.glob(os.path.join(str(home), "logs", "crash-*.txt"))
                  if crash.CRASH_RE.match(os.path.basename(p)))


def _read(path):
    with open(path, encoding="utf-8") as fh:
        return fh.read()


def _boom(*_a, **_k):
    raise RuntimeError("prófvilla")


# ── handle_crash ─────────────────────────────────
def test_crash_saves_full_silver_and_writes_report(home, boxes, monkeypatch):
    from solhvorf.states.run import RunState
    monkeypatch.setitem(config.SILVER, "kept_on_death", 0.5)
    monkeypatch.setattr(crash, "install_logging", lambda game: None)
    game = _game(paths.save_file())
    assert game.meta.silver == 0
    game.start_run()
    run = game.stack.top
    assert isinstance(run, RunState)
    run.ctx.silver = 50
    seed = run.ctx.seed
    monkeypatch.setattr(RunState, "update", _boom)
    _windowed(game)                         # glugginn birtist aðeins utan headless

    assert game.play(max_frames=10) == 1

    reports = _reports(home)
    assert len(reports) == 1
    text = _read(reports[0])
    assert "prófvilla" in text and str(seed) in text
    with open(paths.save_file(), encoding="utf-8") as fh:
        disk = json.load(fh)
    assert disk["meta"]["silver"] == 50                     # óskert, ekki 50 × 0,5
    assert disk["run_history"][0]["result"] == "abandoned"
    assert len(boxes) == 1
    box = boxes[0]
    assert box["title"] == TITLE == "SÓLHVÖRF"
    assert box["type"] == "error"
    assert reports[0] in box["message"]
    assert "Silfrið þitt var vistað" in box["message"]


def test_crash_report_sections_and_home_hidden(home):
    game = _game()
    run = _run(game)
    game.events.emit("room_cleared", room_id=3, leynd="leyndarmal-4711")
    home_dir = os.path.expanduser("~")
    secret = os.path.join(home_dir, "leyndo", "x.py")
    try:
        raise RuntimeError("bilun í " + secret)
    except RuntimeError as exc:
        error = exc
    text = crash.report_text(game, error)
    assert text == crash.report_text(game, error)          # hreint fall

    heads = [crash.SECTION_HEAD.format(name=s) for s in crash.REPORT_SECTIONS]
    assert [s for s in crash.REPORT_SECTIONS] == [
        "Traceback", "Útgáfa", "Python", "pygame", "SDL", "Kerfi", "Seed", "Hæð",
        "Staflinn", "Síðustu atburðir", "Viðbætur", "Stillingar"]
    where = [text.index(h + "\n") for h in heads]
    assert where == sorted(where)
    assert home_dir.lower() not in text.lower()
    assert os.path.join("~", "leyndo", "x.py") in text
    assert "RuntimeError: bilun í" in text
    assert config.VERSION in text and platform.python_version() in text
    assert str(pygame.version.ver) in text
    section = lambda name: text.split(crash.SECTION_HEAD.format(name=name) + "\n", 1)[1] \
        .split("\n\n", 1)[0]
    assert section("Seed") == str(run.ctx.seed)
    assert section("Hæð") == str(run.ctx.biome_index)
    assert "RunState" in section("Staflinn").splitlines()
    events = section("Síðustu atburðir").splitlines()
    assert "room_cleared: leynd, room_id" in events
    assert "leyndarmal-4711" not in text                    # engin gildi
    assert len(events) <= crash.RECENT_MAX
    assert section("Viðbætur").splitlines() == ["virkar: -", "óvirkar: -"]
    assert "master_volume: " in section("Stillingar")

    bare = crash.report_text(None, error)
    for name in ("Traceback", "Útgáfa", "Python", "pygame", "SDL", "Kerfi"):
        assert crash.SECTION_HEAD.format(name=name) + "\n" in bare
    for name in ("Seed", "Hæð", "Staflinn", "Síðustu atburðir", "Viðbætur", "Stillingar"):
        assert crash.SECTION_HEAD.format(name=name) not in bare
    assert home_dir.lower() not in bare.lower()


def test_crash_report_addons_active_and_disabled(home):
    game = _game()
    run = _run(game, classes=[BrokenOver])
    run.addons.guard = True
    run.draw(game.screen, 1.0)
    text = crash.report_text(game, RuntimeError("x"))
    assert "virkar: -" in text and "óvirkar: test_v18_villur" in text


def test_crash_keeps_ten_newest(home, boxes, monkeypatch):
    stamps = iter(datetime.datetime(2026, 11, 27, 12, 0, i) for i in range(12))
    monkeypatch.setattr(crash, "_now", lambda: next(stamps))
    logs = os.path.join(str(home), "logs")
    os.makedirs(logs)
    for other in ("solhvorf.log", "crash-minnispunktar.txt"):
        with open(os.path.join(logs, other), "w", encoding="utf-8") as fh:
            fh.write("x")
    for i in range(12):
        assert crash.handle_crash(None, RuntimeError(f"hrun {i}")) == 1
    names = sorted(os.path.basename(p) for p in _reports(home))
    assert names == [f"crash-20261127-1200{i:02d}.txt" for i in range(2, 12)]
    assert "hrun 11" in _read(os.path.join(logs, names[-1]))
    assert os.path.exists(os.path.join(logs, "solhvorf.log"))
    assert os.path.exists(os.path.join(logs, "crash-minnispunktar.txt"))
    assert len(boxes) == 12
    assert all("Villa kom upp við ræsingu leiksins" in b["message"] for b in boxes)


def test_crash_same_second_gets_suffix(home, monkeypatch):
    stamp = datetime.datetime(2026, 11, 27, 9, 30, 0)
    monkeypatch.setattr(crash, "_now", lambda: stamp)
    a = crash.write_report("a")
    b = crash.write_report("b")
    assert os.path.basename(a) == "crash-20261127-093000.txt"
    assert os.path.basename(b) == "crash-20261127-093000-2.txt"
    assert _read(a) == "a" and _read(b) == "b"


def test_crash_close_fails_message(home, boxes, monkeypatch):
    game = _windowed(_game())

    def broken_close(full_silver=False):
        raise RuntimeError("lokun brást")

    monkeypatch.setattr(game, "close", broken_close)
    assert crash.handle_crash(game, RuntimeError("prófvilla")) == 1
    (report,) = _reports(home)
    assert "Ekki tókst að vista silfrið" in boxes[0]["message"]
    assert report in boxes[0]["message"]

    # Vistun á disk sem bregst (close skilar False): sami texti.
    game2 = _windowed(_game())
    monkeypatch.setattr(game2.saves, "save", lambda data: False)
    assert crash.handle_crash(game2, RuntimeError("prófvilla")) == 1
    assert "Ekki tókst að vista silfrið" in boxes[1]["message"]


def test_crash_no_report_message(home, boxes, monkeypatch):
    def no_disk(text):
        raise OSError("diskurinn fullur")

    monkeypatch.setattr(crash, "write_report", no_disk)
    game = _windowed(_game())
    assert crash.handle_crash(game, RuntimeError("prófvilla")) == 1
    message = boxes[0]["message"]
    assert "Silfrið þitt var vistað" in message
    assert "Villuskýrsla: Ekki tókst að skrifa villuskýrslu." in message


def test_crash_message_box_failure_ignored(home, monkeypatch):
    def broken_box(*a, **k):
        raise pygame.error("enginn gluggi")

    monkeypatch.setattr(pygame.display, "message_box", broken_box)
    assert crash.handle_crash(None, RuntimeError("prófvilla")) == 1
    assert len(_reports(home)) == 1


def test_crash_headless_no_box_but_report_and_stderr(home, boxes, monkeypatch, capsys):
    """Ákvörðun aðallotu (samsetning bylgju 4): headless leikur sýnir engan glugga;
    skýrslan er samt skrifuð, silfrið vistað og villan prentuð á stderr."""
    from solhvorf.states.run import RunState
    game = _game(paths.save_file())
    assert game.headless
    game.start_run()
    game.stack.top.ctx.silver = 12
    monkeypatch.setattr(RunState, "update", _boom)
    assert game.play(max_frames=10) == 1
    assert boxes == []
    (report,) = _reports(home)
    assert "prófvilla" in _read(report)
    err = capsys.readouterr().err
    assert "Traceback" in err and "prófvilla" in err and report in err
    with open(paths.save_file(), encoding="utf-8") as fh:
        disk = json.load(fh)
    assert disk["meta"]["silver"] == 12
    assert disk["run_history"][0]["result"] == "abandoned"
    # Án leiks (ræsing) birtist glugginn áfram.
    assert crash.handle_crash(None, RuntimeError("ræsivilla")) == 1
    assert len(boxes) == 1 and boxes[0]["type"] == "error"


def test_crash_logged(home, caplog):
    caplog.set_level(logging.ERROR, logger=crash.LOGGER_NAME)
    crash.handle_crash(None, RuntimeError("prófvilla"))
    records = [r for r in caplog.records if r.name == crash.LOGGER_NAME]
    assert len(records) == 1 and records[0].exc_info is not None
    assert _reports(home)[0] in records[0].getMessage()


def test_crash_test_env(home, boxes, monkeypatch):
    assert crash.crash_test_seconds({}) is None
    assert crash.crash_test_seconds({crash.ENV_CRASH_TEST: ""}) is None
    assert crash.crash_test_seconds({crash.ENV_CRASH_TEST: "abc"}) is None
    assert crash.crash_test_seconds({crash.ENV_CRASH_TEST: "2.5"}) == 2.5
    assert crash.crash_test_seconds({crash.ENV_CRASH_TEST: "-1"}) == 0.0
    monkeypatch.setenv(crash.ENV_CRASH_TEST, "0")
    monkeypatch.setattr(crash, "install_logging", lambda game: None)
    game = _windowed(_game())
    assert game.play(max_frames=5) == 1
    (report,) = _reports(home)
    assert crash.CRASH_TEST_MESSAGE == "prófun á villuglugga"
    assert crash.CRASH_TEST_MESSAGE in _read(report)
    assert len(boxes) == 1


def test_play_normal_end_returns_0_and_closes(home, boxes, monkeypatch):
    game = _game()
    monkeypatch.setattr(pygame.event, "get", lambda *a, **k: [pygame.event.Event(pygame.QUIT)])
    assert game.play(max_frames=50) == 0
    assert game._closed and boxes == [] and _reports(home) == []
    assert game.addon_guard is True


# ── main.py ──────────────────────────────────────
@pytest.fixture
def main_mod(monkeypatch):
    import main
    monkeypatch.setattr(pygame, "quit", lambda: None)       # pygame lotunnar helst
    monkeypatch.setenv("SDL_WINDOWS_DPI_AWARENESS",
                       os.environ.get("SDL_WINDOWS_DPI_AWARENESS", "permonitorv2"))
    return main


def test_startup_crash_without_game(home, boxes, monkeypatch, main_mod):
    from solhvorf import game as game_mod

    def broken_init(self, *a, **k):
        raise RuntimeError("ræsivilla")

    monkeypatch.setattr(game_mod.Game, "__init__", broken_init)
    assert main_mod.main([]) == 1
    (report,) = _reports(home)
    text = _read(report)
    assert "ræsivilla" in text and crash.SECTION_HEAD.format(name="Seed") not in text
    assert len(boxes) == 1
    assert boxes[0]["type"] == "error" and boxes[0]["title"] == TITLE
    assert "Villa kom upp við ræsingu leiksins" in boxes[0]["message"]
    assert report in boxes[0]["message"]


def test_smoke_error_still_returns_1(home, boxes, monkeypatch, main_mod, capsys):
    from solhvorf.states.run import RunState
    monkeypatch.setattr(RunState, "update", _boom)
    assert main_mod.main(["--smoke", "30"]) == 1
    err = capsys.readouterr().err
    assert "Traceback" in err and "prófvilla" in err
    assert boxes == []
    assert not home.exists() or os.listdir(home) == []


def test_headless_writes_no_log(home, boxes, main_mod):
    before = list(logging.getLogger(crash.LOGGER_NAME).handlers)
    assert main_mod.main(["--smoke", "30"]) == 0
    assert not home.exists() or os.listdir(home) == []
    assert logging.getLogger(crash.LOGGER_NAME).handlers == before
    assert boxes == []


def test_stream_reconfigure_tolerates_none(monkeypatch):
    import main
    monkeypatch.setattr(sys, "stdout", None)
    monkeypatch.setattr(sys, "stderr", None)
    main.reconfigure_streams()                              # kastar ekki
    monkeypatch.setattr(sys, "stdout", io.StringIO())       # ekkert reconfigure-vandamál
    main.reconfigure_streams()
    raw = io.BytesIO()
    stream = io.TextIOWrapper(raw, encoding="cp1250", errors="strict")
    monkeypatch.setattr(sys, "stderr", stream)
    main.reconfigure_streams()
    stream.write("þ")                                       # ekki til í cp1250
    stream.flush()
    assert raw.getvalue() == b"?"


# ── install_logging ──────────────────────────────
def test_install_logging_header(home, monkeypatch):
    enabled = []
    monkeypatch.setattr(crash, "faulthandler", SimpleNamespace(
        enable=lambda file=None, all_threads=False: enabled.append(file),
        disable=lambda: None))
    game = _game(paths.save_file())
    handler = crash.install_logging(game)
    assert handler is not None
    logger = logging.getLogger(crash.LOGGER_NAME)
    assert logger.propagate is False and logger.level == logging.INFO
    assert handler in logger.handlers
    assert handler.maxBytes == 262144 and handler.backupCount == 3
    logging.getLogger("solhvorf.save").warning("vistun prófuð")    # V08 lendir hér
    handler.flush()
    log_file = os.path.join(paths.log_dir(), crash.LOG_NAME)
    text = _read(log_file)
    lines = text.splitlines()
    for label, value in (("útgáfa", config.VERSION),
                         ("Python", platform.python_version()),
                         ("pygame", str(pygame.version.ver)),
                         ("SDL", ".".join(str(n) for n in pygame.get_sdl_version())),
                         ("kerfi", platform.platform())):
        assert any(line.endswith(f"{label}: {value}") for line in lines), label
    assert any(": skjár: [" in line for line in lines)
    assert any(": vistun: " in line and line.endswith("save.json") for line in lines)
    assert any(line.endswith("hljóð: óvirkt") for line in lines)
    assert os.path.expanduser("~").lower() not in text.lower()
    assert "vistun prófuð" in text
    assert len(enabled) == 1 and enabled[0].name.endswith(crash.FAULTS_NAME)

    crash.uninstall_logging()
    assert handler not in logger.handlers
    assert logger.propagate is True and enabled[0].closed


def test_install_logging_folder_fails(tmp_path, monkeypatch):
    blocker = tmp_path / "skra"
    blocker.write_text("x", encoding="utf-8")
    monkeypatch.setenv(paths.ENV_HOME, str(blocker / "undir"))
    logger = logging.getLogger(crash.LOGGER_NAME)
    before = list(logger.handlers)
    assert crash.install_logging(_game()) is None
    assert logger.handlers == before and logger.propagate is True


def test_play_installs_logging_only_in_window(home, monkeypatch):
    calls = []
    monkeypatch.setattr(crash, "install_logging", lambda game: calls.append(game))
    monkeypatch.setattr(pygame.event, "get", lambda *a, **k: [pygame.event.Event(pygame.QUIT)])
    game = _game()
    assert game.play(max_frames=3) == 0
    assert calls == []
    game2 = _game()
    game2.headless = False                  # gluggi (líkt eftir; enginn gluggi opnast)
    game2.window = game2.screen
    assert game2.play(max_frames=3) == 0
    assert calls == [game2]


# ── Viðbætur í varnarham ─────────────────────────
class BrokenOver(Addon):
    def draw_over(self, surf, cam, alpha):
        raise RuntimeError("teikning bilaði")


class BrokenUpdate(Addon):
    def update(self, dt):
        raise RuntimeError("uppfærsla bilaði")

    def draw_over(self, surf, cam, alpha):
        pass


class BrokenStat(Addon):
    def modify_stat(self, name, value):
        raise RuntimeError("tala bilaði")


class Fine(Addon):
    calls = 0

    def draw_over(self, surf, cam, alpha):
        type(self).calls += 1


def _gone(host, addon_cls):
    return all(not isinstance(getattr(f, "__self__", None), addon_cls)
               for fs in host._hooks.values() for f in fs)


def test_addon_guard_disables_broken_addon(caplog):
    caplog.set_level(logging.ERROR, logger="solhvorf.addons")
    game = _game()
    game.addon_guard = True
    run = _run(game, classes=[BrokenOver])
    host = run.addons
    assert host.guard is True
    assert host.get("test_v18_villur") is not None
    for _ in range(60):
        game.step_frame(FIXED_DT, [])
    assert host.disabled == ["test_v18_villur"]
    assert _gone(host, BrokenOver)
    assert host.get("test_v18_villur") is None and len(host) == 0
    records = [r for r in caplog.records if r.name == "solhvorf.addons"]
    assert len(records) == 1 and records[0].exc_info is not None
    assert ("text", "Sjónræn viðbót óvirk", "test_v18_villur") in game.toasts


def test_addon_guard_gameplay_hook_toast(caplog):
    caplog.set_level(logging.ERROR, logger="solhvorf.addons")
    game = _game()
    game.addon_guard = True
    run = _run(game, classes=[BrokenUpdate])
    for _ in range(10):
        game.step_frame(FIXED_DT, [])
    assert run.addons.disabled == ["test_v18_villur"]
    assert _gone(run.addons, BrokenUpdate)
    assert ("text", "Viðbót óvirk", "test_v18_villur") in game.toasts
    assert len([r for r in caplog.records if r.name == "solhvorf.addons"]) == 1


def test_addon_guard_modify_stat_returns_value_and_others_continue():
    game = _game()
    run = _run(game)
    Fine.calls = 0
    host = AddonHost(run, classes=[BrokenStat, Fine], guard=True)
    assert host.modify_stat("speed_mult", 1.25) == 1.25
    assert host.disabled == ["test_v18_villur"]
    assert ("text", "Viðbót óvirk", "test_v18_villur") in game.toasts
    host.draw_over(game.screen, (0, 0), 1.0)
    assert Fine.calls == 1                      # hin viðbótin heldur áfram


def test_is_visual():
    assert addons.is_visual(BrokenOver(None))
    assert not addons.is_visual(BrokenUpdate(None))      # update: spilun
    assert not addons.is_visual(BrokenStat(None))
    assert addons.VISUAL_HOOKS == {"add_lights", "bake_floor", "draw_floor", "draw_over",
                                   "draw_emissive", "draw_screen"}


def test_addon_guard_off_by_default():
    game = _game()
    assert game.addon_guard is False
    run = _run(game, classes=[BrokenOver])
    assert run.addons.guard is False
    with pytest.raises(RuntimeError, match="teikning bilaði"):
        run.draw(game.screen, 1.0)
    assert run.addons.disabled == []
    assert AddonHost(None).guard is False
    assert AddonHost(SimpleNamespace(game=None), classes=()).guard is False
    assert AddonHost(SimpleNamespace(game=SimpleNamespace(addon_guard=True)),
                     classes=()).guard is True
    assert AddonHost(SimpleNamespace(game=SimpleNamespace(addon_guard=True)), classes=(),
                     guard=False).guard is False


# ── EventBus.recent ──────────────────────────────
def test_eventbus_recent_64():
    bus = EventBus()
    got = []
    bus.subscribe("e99", lambda **d: got.append(d))
    for i in range(100):
        bus.emit(f"e{i}", b=i, a="leyndarmal")
    assert len(bus.recent) == 64
    recent = list(bus.recent)
    assert recent[0] == ("e36", ("a", "b")) and recent[-1] == ("e99", ("a", "b"))
    assert all(keys == ("a", "b") for _, keys in recent)
    assert "leyndarmal" not in repr(recent)
    assert bus.flush() == 100 and got == [{"b": 99, "a": "leyndarmal"}]
    bus.emit("tomur")
    assert bus.recent[-1] == ("tomur", ())
