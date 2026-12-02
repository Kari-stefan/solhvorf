"""V44 · Endurspilun (`solhvorf/core/replay.py`, `Game.advance_logic(steps)`, `--replay`) og
lína spilunarskrárinnar (`core/playlog.py`: `replay`, `mode`, „Skrá spilun“).

Upptaka er af nema prófið sendi `record=True` sjálft; heimamappan er undirmappa
`SOLHVORF_HOME` prófanna (build/test_home/<pid>, tests/conftest.py), aldrei notendamappan.
"""

import json
import os
import random
import shutil
import subprocess
import sys
import zlib
from pathlib import Path

import pygame
import pytest

from solhvorf.config import FIXED_DT
from solhvorf.core import paths, playlog, replay

ROOT = Path(__file__).resolve().parents[1]
PY = sys.executable
FRAME_MS = 1000.0 / 60.0


@pytest.fixture
def home(monkeypatch, request):
    """Notendamappa prófsins: <SOLHVORF_HOME conftest>/v44_<próf> (innan build/)."""
    base = os.environ["SOLHVORF_HOME"]
    path = os.path.join(base, "v44_" + request.node.name.replace("[", "_").replace("]", ""))
    shutil.rmtree(path, ignore_errors=True)
    monkeypatch.setenv("SOLHVORF_HOME", path)
    monkeypatch.delenv(playlog.ENV_NO_RECORD, raising=False)
    yield path
    shutil.rmtree(path, ignore_errors=True)


class FakeClock:
    """Klukka Game.play() án biðar; on_frame(n) á undan ramma n (eins og test_v27)."""

    def __init__(self, on_frame=None, ms=FRAME_MS):
        self.frames = 0
        self.on_frame = on_frame
        self.ms = ms

    def tick(self, fps=0):
        self.frames += 1
        if self.on_frame is not None:
            self.on_frame(self.frames)
        return self.ms

    def get_fps(self):
        return 60.0


def _game(**kw):
    from solhvorf.game import Game
    return Game(headless=True, save_path=None, audio=False, **kw)


def _bot_events(bot, game, i):
    top = game.stack.top
    overlay = top is not None and (getattr(top, "is_overlay", False)
                                   or getattr(top, "panel", None) is not None)
    return bot.events(i, overlay=overlay)


def _record(seed=20261221, frames=900, dt=None, extra=None, draw=True):
    """Run með seed í „glugga“ (step_frame, teiknað) með SmokeBot-inntaki. Skilar
    (slóð skrárinnar, lokastaða, recorder)."""
    from solhvorf.smoke import SmokeBot
    game = _game(record=True)
    rec = replay.attach(game)
    assert rec is not None and game.replay_recorder is rec
    end = {}
    game.events.subscribe("run_ended", lambda **d: end.update(_end_state(game, d)))
    game.start_run(seed=seed)
    bot = SmokeBot(seed)
    for i in range(frames):
        events = list(_bot_events(bot, game, i))
        if extra is not None:
            events += extra(i)
        frame_dt = FIXED_DT if dt is None else dt(i)
        if draw:
            game.step_frame(frame_dt, events)
        else:
            game.advance_logic(events, frame_dt)
        if not rec.active:
            break
    game.close()
    assert rec.written, "engin skrá"
    return rec.written[-1], end, rec


def _end_state(game, data):
    from solhvorf.states.run import RunState
    run = next((s for s in reversed(game.stack.states) if isinstance(s, RunState)), None)
    out = {"result": data.get("result"), "biome": data.get("biome"),
           "silver": data.get("silver")}
    if run is not None and run.player is not None:
        out["hp"] = run.player.hp
        out["oil"] = round(float(run.player.lantern.oil), 4)
        out["run_silver"] = run.ctx.silver
        out["floor"] = run.ctx.biome_index
    return out


def _replay_in_process(path):
    """(skilakóði, línur, lokastaða) endurspilunar í þessu ferli."""
    lines = []
    data = replay.read(path)
    player = replay.Player(data, headless=True).setup()
    end = {}
    game = player.game
    game.events.subscribe("run_ended", lambda **d: end.update(_end_state(game, d)))
    player.play()
    player.finish()
    same = player.result == data["result"] and player.sha == data["events_sha1"]
    lines.append((player.result, player.sha))
    return (0 if same and player.error is None else 2), data, end


# ── Sama sha1 ─────────────────────────────────────
def test_smoke_3000_recorded_and_replayed_same_sha1(home):
    """3000 rammar smoke-botsins teknir upp í einu ferli og endurspilaðir í öðru
    (`main.py --replay SKRÁ --headless`): skilakóði 0 og sama events_sha1."""
    script = (
        "import os, sys\n"
        "sys.path.insert(0, %r)\n"
        "os.environ['SDL_VIDEODRIVER'] = 'dummy'; os.environ['SDL_AUDIODRIVER'] = 'dummy'\n"
        "from solhvorf.game import Game\n"
        "from solhvorf.config import FIXED_DT\n"
        "from solhvorf.core import replay\n"
        "from solhvorf.smoke import SmokeBot\n"
        "g = Game(headless=True, save_path=None, audio=False, record=True)\n"
        "rec = replay.attach(g)\n"
        "g.start_run(seed=31337)\n"
        "bot = SmokeBot(31337)\n"
        "for i in range(3000):\n"
        "    top = g.stack.top\n"
        "    ov = top is not None and (getattr(top, 'is_overlay', False) or "
        "getattr(top, 'panel', None) is not None)\n"
        "    g.step_frame(FIXED_DT, bot.events(i, overlay=ov))\n"
        "    if not rec.active: break\n"
        "g.close()\n"
        "print(rec.written[-1])\n" % str(ROOT))
    env = dict(os.environ, SOLHVORF_HOME=home)
    out = subprocess.run([PY, "-c", script], cwd=str(ROOT), env=env, capture_output=True,
                         text=True, timeout=300)
    assert out.returncode == 0, out.stderr[-2000:]
    path = out.stdout.strip().splitlines()[-1]
    assert os.path.isfile(path)
    data = replay.read(path)
    assert data["steps"] > 0 and data["seed"] == 31337 and data["mode"] == "seed"
    for _ in range(2):                      # sama skrá tvisvar: sama sha1
        res = subprocess.run([PY, "main.py", "--replay", path, "--headless"], cwd=str(ROOT),
                             env=env, capture_output=True, text=True, timeout=300,
                             encoding="utf-8", errors="replace")
        assert res.returncode == 0, res.stdout + res.stderr[-2000:]
        assert data["events_sha1"] in res.stdout
        assert "Traceback" not in res.stdout + res.stderr


def test_play_run_replayed_same_end_state(home):
    path, end, _rec = _record(seed=4242, frames=6000)
    code, data, end2 = _replay_in_process(path)
    assert code == 0
    assert end and end == end2               # úrslit, hæð, líf, lýsi, silfur
    assert data["result"] == end["result"]


def test_variable_frame_dt_replays_exactly(home):
    """Hermdur gluggaleikur: 0–5 skref á ramma (rammabil 0 til 5 × FIXED_DT, og meira:
    MAX_FRAME_DT klemmir)."""
    rng = random.Random(9)
    choices = (0.0, FIXED_DT * 0.4, FIXED_DT, FIXED_DT * 1.7, FIXED_DT * 2, FIXED_DT * 3,
               FIXED_DT * 5, FIXED_DT * 9, 0.5)
    path, end, rec = _record(seed=555, frames=2500, dt=lambda i: rng.choice(choices))
    data = replay.read(path)
    steps = {int(e[1]) for e in data["frames"]}
    assert 0 in steps and any(s > 1 for s in steps)
    assert max(steps) <= 5
    code, _data, end2 = _replay_in_process(path)
    assert code == 0 and end == end2


def test_controller_events_recorded_and_replayed(home):
    """V40: atburðir stýripinna (ás, hnappur, tenging) eru inntak og endurspilast."""
    from solhvorf.core import pad
    assert pad.AXIS_MOTION != -1                # til í pygame 2.6.1 og pygame-ce

    def extra(i):
        out = []
        if i == 5:
            out.append(pygame.event.Event(pad.DEVICE_ADDED, device_index=0))
        if i % 40 == 10:
            out.append(pygame.event.Event(pad.AXIS_MOTION, instance_id=0, axis=0,
                                          value=(i * 977) % 65535 - 32768))
        if i % 90 == 20:
            out.append(pygame.event.Event(pad.BUTTON_DOWN, instance_id=0,
                                          button=pad.BUTTON_CODES["a"]))
        if i % 90 == 24:
            out.append(pygame.event.Event(pad.BUTTON_UP, instance_id=0,
                                          button=pad.BUTTON_CODES["a"]))
        return out
    path, end, _rec = _record(seed=808, frames=1200, extra=extra)
    data = replay.read(path)
    codes = {item[0] for e in data["frames"] if e[2] for item in e[2]}
    assert {"ca", "cb", "cu", "cd"} <= codes
    code, _data, end2 = _replay_in_process(path)
    assert code == 0 and end == end2


def test_advance_logic_without_steps_unchanged():
    """Án `steps`: uppsöfnun eins og áður (0–5 skref, afgangi hent yfir 5)."""
    game = _game()
    game.start_run(seed=12)
    game.accumulator = 0.0
    assert game.advance_logic([], FIXED_DT * 0.5) == 0
    assert game.advance_logic([], FIXED_DT * 0.5) == 1
    game.accumulator = 0.0
    assert game.advance_logic([], FIXED_DT * 3) == 3
    game.accumulator = 0.0
    assert game.advance_logic([], 1.0) == 5 and game.accumulator == 0.0
    before = game.accumulator
    n0 = game.logic_steps
    assert game.advance_logic([], FIXED_DT, steps=4) == 4
    assert game.accumulator == before and game.logic_steps == n0 + 4
    assert game.replay_recorder is None
    game.close()


# ── Skemmd eða framandi skrá ──────────────────────
def _write_blob(folder, name, blob):
    os.makedirs(folder, exist_ok=True)
    path = os.path.join(folder, name)
    with open(path, "wb") as fh:
        fh.write(blob)
    return path


def test_corrupt_or_foreign_file_exit_3_with_message(home):
    path, _end, _rec = _record(seed=99, frames=200)
    good = replay.read(path)
    folder = os.path.join(home, "bad")
    cases = {
        "rusl.replay": b"\x00\x01ekki zlib",
        "json.replay": zlib.compress(b"[1, 2, 3]"),
        "texti.replay": zlib.compress(b"ekki json"),
        "vantar.replay": zlib.compress(json.dumps({"format": 1}).encode()),
        "utgafa.replay": zlib.compress(json.dumps(dict(good, version="0.0.1")).encode()),
        "efni.replay": zlib.compress(json.dumps(dict(good, content_hash="0" * 40)).encode()),
        "snid.replay": zlib.compress(json.dumps(dict(good, format=99)).encode()),
        "atburdur.replay": zlib.compress(json.dumps(
            dict(good, frames=[[0, 1, [["zz", 1]]]])).encode()),
    }
    for name, blob in cases.items():
        p = _write_blob(folder, name, blob)
        lines = []
        assert replay.replay_file(p, out=lines.append) == replay.EXIT_BAD, name
        assert lines and "endurspilun" in lines[-1], (name, lines)
    lines = []
    assert replay.replay_file(os.path.join(folder, "engin.replay"),
                              out=lines.append) == replay.EXIT_BAD
    # Í nýju ferli: skýr skilaboð, ekkert traceback
    res = subprocess.run([PY, "main.py", "--replay", os.path.join(folder, "rusl.replay"),
                          "--headless"], cwd=str(ROOT), capture_output=True, text=True,
                         timeout=120, encoding="utf-8", errors="replace",
                         env=dict(os.environ, SOLHVORF_HOME=home))
    assert res.returncode == 3
    assert "endurspilun" in res.stdout and "Traceback" not in res.stdout + res.stderr
    # Breytt skrá (annað sha1): skilakóði 2
    p = _write_blob(folder, "breytt.replay",
                    zlib.compress(json.dumps(dict(good, events_sha1="f" * 40)).encode()))
    lines = []
    assert replay.replay_file(p, out=lines.append) == replay.EXIT_MISMATCH


# ── Aldrei í headless, smoke né prófum ────────────
def test_no_recording_in_headless_smoke_or_tests(home):
    game = _game()                                  # record=None, headless
    assert replay.attach(game) is None and game.replay_recorder is None
    game.clock = FakeClock()
    game.start_run(seed=5)
    assert game.play(max_frames=30) == 0
    smoke = _game()
    assert smoke.run(smoke_steps=600, draw=False) == 0
    assert smoke.replay_recorder is None
    from solhvorf.sim.harness import Sim
    Sim(1000, "atgeir", "medal", max_minutes=0.2).run()
    assert not os.path.exists(replay.replay_dir())
    assert not os.path.exists(os.path.join(paths.user_dir(), "replays"))
    # SOLHVORF_NO_RECORD=1: ekki heldur með record=True
    os.environ[playlog.ENV_NO_RECORD] = "1"
    try:
        assert replay.attach(_game(record=True)) is None
    finally:
        del os.environ[playlog.ENV_NO_RECORD]


def test_keeps_newest_20(home, monkeypatch):
    stamps = iter("20261201-%06d" % i for i in range(100))
    monkeypatch.setattr(replay, "_stamp", lambda: next(stamps))
    written = [replay.write_file({"seed": i, "result": "death"}) for i in range(25)]
    files = replay.list_files()
    assert len(files) == 20 == replay.KEEP
    assert [os.path.basename(f) for f in files] == [os.path.basename(w) for w in written[5:]]
    assert os.path.basename(files[-1]) == "20261201-000024_24_death.replay"


def test_written_on_crash_and_watchdog(home, monkeypatch):
    from solhvorf.states.run import RunState
    # Varðhundurinn: skrá ..._watchdog.replay og upptakan heldur áfram
    game = _game(record=True)
    rec = replay.attach(game)
    game.start_run(seed=61)
    for _ in range(30):
        game.step_frame(FIXED_DT, [])
    game.stack.top._emit("watchdog", kind="test", enemy_id="draugur", biome=1, seed=61)
    game.step_frame(FIXED_DT, [])
    assert rec.active
    names = [os.path.basename(p) for p in rec.written]
    assert len(names) == 1 and names[0].endswith("_61_watchdog.replay")
    data = replay.read(rec.written[0])
    assert data["stop"] == {"event": "watchdog", "n": 1} and data["result"] == "watchdog"
    assert rec.last_name is None                     # lokaskjárinn bíður eftir lokum runs
    game.close()
    assert os.path.basename(rec.written[-1]).endswith("_61_abandoned.replay")
    # Hrun í Game.play(): skrá ..._crash.replay á undan villuskýrslunni
    game = _game(record=True)
    original = RunState.update
    calls = {"n": 0}

    def boom(self, dt):
        calls["n"] += 1
        if calls["n"] == 40:
            raise RuntimeError("prófun V44")
        return original(self, dt)
    monkeypatch.setattr(RunState, "update", boom)
    started = {}

    def on_frame(n):
        if n == 1:
            game.start_run(seed=62)
            started["rec"] = game.replay_recorder
    game.clock = FakeClock(on_frame)
    assert game.play(max_frames=200) == 1
    rec = started["rec"]
    crash_files = [p for p in rec.written if p.endswith("_62_crash.replay")]
    assert len(crash_files) == 1
    data = replay.read(crash_files[0])
    assert data["stop"] == {"event": "crash"} and data["result"] == "crash"
    assert data["frames_total"] >= 1


def test_runs_jsonl_line_names_replay(home):
    game = _game(record=True)

    def on_frame(n):
        if n == 1:
            game.start_run(seed=20261221)
        elif n == 25:
            run = game.stack.top
            run.player.iframes_ms = 0.0
            run.player.take_damage(run.player.hp, source="lava")
    game.clock = FakeClock(on_frame)
    assert game.play(max_frames=400) == 0
    lines = playlog.read_lines(playlog.log_path())
    assert len(lines) == 1
    line = lines[0]
    rec = game.replay_recorder
    assert line["mode"] == "seed" and line["seed"] == 20261221
    assert line["replay"] == os.path.basename(rec.written[-1]) == rec.last_name
    assert line["replay"].endswith("_20261221_death.replay")
    assert line["result"] == "death"
    # (Dauðinn hér er settur beint, ekki með inntaki, svo skráin er ekki endurspiluð.)
    data = replay.read(rec.written[-1])
    assert data["result"] == "death" and data["mode"] == "seed"


def test_record_setting_off_writes_nothing(home):
    game = _game(record=True)
    game.settings["record"] = False

    def on_frame(n):
        if n == 1:
            game.start_run(seed=7)
        elif n == 20:
            run = game.stack.top
            run.player.iframes_ms = 0.0
            run.player.take_damage(run.player.hp, source="lava")
    game.clock = FakeClock(on_frame)
    assert game.play(max_frames=300) == 0
    assert not os.path.exists(replay.replay_dir())
    assert not os.path.exists(playlog.log_path())


def test_game_does_not_import_sim(home):
    """Leikurinn (game.py, core/replay.py og --replay) flytur aldrei inn solhvorf.sim."""
    path, _end, _rec = _record(seed=3, frames=120)
    script = (
        "import os, sys\n"
        "sys.path.insert(0, %r)\n"
        "os.environ['SDL_VIDEODRIVER'] = 'dummy'; os.environ['SDL_AUDIODRIVER'] = 'dummy'\n"
        "from solhvorf.core import replay\n"
        "from solhvorf.game import Game\n"
        "g = Game(headless=True, save_path=None, audio=False, record=True)\n"
        "rec = replay.attach(g)\n"
        "g.start_run(seed=4)\n"
        "for _ in range(30): g.step_frame(1/60, [])\n"
        "g.close()\n"
        "code = replay.replay_file(%r, out=lambda s: None)\n"
        "bad = sorted(m for m in sys.modules if m == 'solhvorf.sim' or "
        "m.startswith('solhvorf.sim.'))\n"
        "print(code, bad)\n" % (str(ROOT), path))
    out = subprocess.run([PY, "-c", script], cwd=str(ROOT), capture_output=True, text=True,
                         timeout=300, env=dict(os.environ, SOLHVORF_HOME=home))
    assert out.returncode == 0, out.stderr[-2000:]
    assert out.stdout.strip().splitlines()[-1] == "0 []"
    import ast
    for rel in ("solhvorf/core/replay.py", "solhvorf/game.py", "solhvorf/core/playlog.py",
                "solhvorf/hub_features/seed.py"):
        tree = ast.parse((ROOT / rel).read_text(encoding="utf-8"))
        for node in ast.walk(tree):
            if isinstance(node, ast.ImportFrom):
                mod = "." * node.level + (node.module or "")
                names = [a.name for a in node.names]
                assert not mod.lstrip(".").startswith("sim") and "sim" not in names, (rel, mod)
                assert not mod.startswith("solhvorf.sim"), (rel, mod)
            elif isinstance(node, ast.Import):
                for a in node.names:
                    assert not a.name.startswith("solhvorf.sim"), (rel, a.name)


def test_file_format(home):
    """Haus, færslur og stærð (zlib-JSON)."""
    path, end, _rec = _record(seed=2026, frames=600)
    data = replay.read(path)
    name = os.path.basename(path)
    assert name.endswith("_2026_%s.replay" % data["result"])
    assert os.path.dirname(path) == replay.replay_dir()
    assert os.path.normcase(path).startswith(os.path.normcase(os.path.abspath(home)))
    for key in ("format", "version", "content_hash", "seed", "biome", "weapon", "mode",
                "addons", "save", "input", "frames", "frames_total", "steps", "result",
                "events_sha1", "stop", "run", "gating", "addon_guard", "addons_active"):
        assert key in data, key
    import solhvorf
    assert data["format"] == 1 and data["version"] == solhvorf.__version__
    assert data["content_hash"] == replay.content_hash()
    assert "pygame" not in json.dumps(data["content_hash"])
    assert data["frames"][0][0] == 0
    for n, steps, events in data["frames"]:
        assert 0 <= steps <= 5
        if events is not None:
            for item in events:
                assert all(isinstance(v, (int, str)) for v in item)
    assert os.path.getsize(path) < 200_000
