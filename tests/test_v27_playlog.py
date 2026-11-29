"""V27 · Spilunarskráin (`solhvorf/core/playlog.py`, `tools/playlog.py`; PLAN-V3.md, V27).

Við lok hvers runs í lykkju leikmannsins (`Game.play()`) bætist ein JSON-lína við
`<log_dir()>/runs.jsonl`. Aldrei headless (`--smoke`, `--play`, `--benchmark`, próf) nema
`Game(record=True)`; `SOLHVORF_NO_RECORD=1` slekkur. Prófin nota notendamöppu í `build/`
(`SOLHVORF_HOME`, conftest V08), aldrei `save/` né `%APPDATA%`.

`Game(record=...)` og krókurinn í `Game.play()` koma í samsetningu bylgju 5 (kóðabútur V27 í
`solhvorf/game.py`); prófin sem keyra `Game.play()` með skránni á bíða hans.
"""

import importlib.util
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path
from types import SimpleNamespace

import pytest

from solhvorf.core import paths, playlog

ROOT = Path(__file__).resolve().parents[1]
FRAME_MS = 1000.0 / 60.0


@pytest.fixture
def home(monkeypatch, request):
    """Notendamappa prófsins: <SOLHVORF_HOME conftest>/v27_<próf> (innan build/)."""
    base = os.environ["SOLHVORF_HOME"]
    path = os.path.join(base, "v27_" + request.node.name.replace("[", "_").replace("]", ""))
    shutil.rmtree(path, ignore_errors=True)
    monkeypatch.setenv("SOLHVORF_HOME", path)
    monkeypatch.delenv(playlog.ENV_NO_RECORD, raising=False)
    yield path
    shutil.rmtree(path, ignore_errors=True)


class FakeClock:
    """Klukka Game.play() án biðar: 60 rammar á sekúndu; on_frame(n) á undan ramma n."""

    def __init__(self, on_frame=None):
        self.frames = 0
        self.on_frame = on_frame

    def tick(self, fps=0):
        self.frames += 1
        if self.on_frame is not None:
            self.on_frame(self.frames)
        return FRAME_MS

    def get_fps(self):
        return 60.0


def _play_to_death(game, kill_frame=10, max_frames=300, seed=4242):
    """Stutt run í lykkju leikmannsins: Sunna deyr í ramma kill_frame, svo Game over."""
    from solhvorf.states.run import RunState
    run = RunState(game)
    game.stack.switch(run, seed=seed, biome_index=1, weapon="atgeir")

    def on_frame(n):
        p = run.player
        if n == kill_frame and p is not None and not p.dead:
            p.iframes_ms = 0.0
            p.take_damage(p.hp, source="lava")

    game.clock = FakeClock(on_frame)
    code = game.play(max_frames=max_frames)
    return code, run


def _game(**kw):
    from solhvorf.game import Game
    return Game(headless=True, save_path=None, audio=False, **kw)


def _lines():
    return playlog.read_lines(playlog.log_path())


# ── Ein lína á run leikmannsins ───────────────────
def test_one_line_per_human_run(home):
    game = _game(record=True)
    code, run = _play_to_death(game)
    assert code == 0
    path = playlog.log_path()
    assert os.path.normcase(path).startswith(os.path.normcase(os.path.abspath(home)))
    lines = _lines()
    assert len(lines) == 1, lines
    line = lines[0]
    assert line["source"] == "human" and line["mode"] == "normal"
    assert "reaction_ms" in line and "reaction_n" in line
    assert line["result"] == "death" and line["weapon"] == "atgeir" and line["seed"] == 4242
    assert line["death"]["source"] == "lava" and line["death"]["b"] == 1
    assert line["hp"]["source"] == {"lava": 6} or line["hp"]["total"] >= 1
    assert line["floors"]["1"]["oil_in"] is not None
    for key in ("fights", "bosses", "oil", "use", "runes", "staves", "purchases", "dmg"):
        assert key in line
    assert line["mformat"] == 1 and line["format"] == 1
    # Annað run í sömu skrá: önnur lína aftast
    game2 = _game(record=True)
    _play_to_death(game2, seed=4243)
    lines = _lines()
    assert len(lines) == 2 and lines[1]["seed"] == 4243


# ── Aldrei headless (smoke, --play, benchmark, próf) ──
def test_no_playlog_headless_smoke_play_or_tests(home):
    from solhvorf.sim.harness import Sim
    game = _game()                                  # record=None (sjálfgefið), headless
    assert getattr(game, "record", None) is None
    assert playlog.enabled(game) is False
    _play_to_death(game)
    smoke = _game()
    assert smoke.run(smoke_steps=600, draw=False) == 0
    Sim(1000, "atgeir", "medal", max_minutes=0.3).run()
    bench = _game()
    bench.run_benchmark(frames=3, warmup=1)
    bench.close()
    assert not os.path.exists(playlog.log_path())
    assert not os.path.exists(os.path.join(paths.log_dir(), playlog.FILE_NAME))


def test_enabled_rules(monkeypatch):
    monkeypatch.delenv(playlog.ENV_NO_RECORD, raising=False)
    g = SimpleNamespace
    assert playlog.enabled(g(headless=False, record=None)) is True
    assert playlog.enabled(g(headless=True, record=None)) is False
    assert playlog.enabled(g(headless=True, record=True)) is True
    assert playlog.enabled(g(headless=False, record=False)) is False
    assert playlog.attach(g(headless=True, record=None)) is None
    monkeypatch.setenv(playlog.ENV_NO_RECORD, "1")
    assert playlog.enabled(g(headless=False, record=None)) is False
    assert playlog.enabled(g(headless=True, record=True)) is False


def test_no_record_env(home, monkeypatch):
    monkeypatch.setenv(playlog.ENV_NO_RECORD, "1")
    game = _game(record=True)
    assert playlog.enabled(game) is False
    _play_to_death(game)
    assert not os.path.exists(playlog.log_path())


# ── Mest 1000 línur; elstu fara ───────────────────
def test_keeps_newest_1000_lines(home):
    path = playlog.log_path()
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as fh:
        for i in range(playlog.MAX_LINES):
            fh.write(json.dumps({"i": i}) + "\n")
    assert playlog.MAX_LINES == 1000
    for i in range(playlog.MAX_LINES, playlog.MAX_LINES + 5):
        assert playlog.append_line(path, {"i": i})
    lines = playlog.read_lines(path)
    assert len(lines) == 1000
    assert lines[0]["i"] == 5 and lines[-1]["i"] == 1004
    assert [ln["i"] for ln in lines] == list(range(5, 1005))
    # Undir hámarki: bætt aftast
    small = os.path.join(home, "small.jsonl")
    for i in range(3):
        playlog.append_line(small, {"i": i}, max_lines=10)
    assert [ln["i"] for ln in playlog.read_lines(small)] == [0, 1, 2]
    for i in range(3, 12):
        playlog.append_line(small, {"i": i}, max_lines=10)
    assert [ln["i"] for ln in playlog.read_lines(small)] == list(range(2, 12))


# ── Leið leikmannsins flytur ekki inn botinn ──────
_CHILD = (
    "import os, sys\n"
    "os.environ['SDL_VIDEODRIVER'] = 'dummy'\n"
    "os.environ['SDL_AUDIODRIVER'] = 'dummy'\n"
    "sys.path.insert(0, os.getcwd())\n"
    "from solhvorf.game import Game\n"
    "from solhvorf.states.run import RunState\n"
    "class Clock:\n"
    "    def tick(self, fps=0):\n"
    "        return 1000.0 / 60.0\n"
    "    def get_fps(self):\n"
    "        return 60.0\n"
    "game = Game(headless=True, save_path=None, audio=False, record=True)\n"
    "run = RunState(game)\n"
    "game.stack.switch(run, seed=7, biome_index=1, weapon='atgeir')\n"
    "game.clock = Clock()\n"
    "code = game.play(max_frames=60)\n"
    "print('CODE', code)\n"
    "print('SIM', any(m.startswith('solhvorf.sim') for m in sys.modules))\n"
    "print('PLAYLOG', 'solhvorf.core.playlog' in sys.modules,"
    " 'solhvorf.core.metrics' in sys.modules)\n"
)


def test_game_does_not_import_sim(home):
    env = dict(os.environ, PYGAME_HIDE_SUPPORT_PROMPT="1")
    out = subprocess.run([sys.executable, "-c", _CHILD], cwd=ROOT, env=env, text=True,
                         capture_output=True, encoding="utf-8", timeout=300)
    assert out.returncode == 0, out.stderr[-2000:]
    assert "CODE 0" in out.stdout
    assert "SIM False" in out.stdout
    assert "PLAYLOG True True" in out.stdout
    lines = _lines()
    assert len(lines) == 1 and lines[0]["result"] == "abandoned"
    # Einingarnar sjálfar flytja hvorki inn botinn né pygame
    code = ("import sys, os\nsys.path.insert(0, os.getcwd())\n"
            "import solhvorf.core.playlog, solhvorf.core.metrics\n"
            "print('SIM', any(m.startswith('solhvorf.sim') for m in sys.modules))\n"
            "print('PYGAME', 'pygame' in sys.modules)\n")
    out = subprocess.run([sys.executable, "-c", code], cwd=ROOT, env=env, text=True,
                         capture_output=True, encoding="utf-8", timeout=120)
    assert out.returncode == 0, out.stderr[-2000:]
    assert "SIM False" in out.stdout and "PYGAME False" in out.stdout


# ── tools/playlog.py summary og compare ───────────
def _tool():
    spec = importlib.util.spec_from_file_location("v27_playlog_tool",
                                                  ROOT / "tools" / "playlog.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _m(result, reaction, fight_hp, fight_t, oil, extra=None):
    d = {"mformat": 1, "result": result, "time_s": 600.0, "reaction_ms": reaction,
         "biome_start": 1, "biome_reached": 2,
         "death": {"b": 1, "source": "draugur", "pattern": None} if result == "death" else None,
         "floors": {"1": {"t": 250.0, "oil_in": 100.0, "oil_stairs": oil}},
         "fights": [{"b": 1, "i": 2, "type": "combat", "t": fight_t, "hp": fight_hp,
                     "done": True}],
         "bosses": {}, "hp": {"total": fight_hp, "source": {}, "floor_source": {}},
         "oil": {"samples": [], "zero_s": 0.0, "zero_n": 0, "shadow": 0, "stairs": [oil]},
         "use": {"dash": 1, "flare": 0, "brazier": 0, "barrel": 1}, "seen": {}}
    d.update(extra or {})
    return d


def test_playlog_summary_and_compare(home):
    tool = _tool()
    human = [dict(_m("death", 300.0, 1, 24.0, 45.0), source="human", mode="normal",
                  date="2026-11-27T10:00:00"),
             dict(_m("death", 260.0, 0, 28.0, 55.0), source="human", mode="normal",
                  date="2026-11-27T10:30:00"),
             dict(_m("victory", 280.0, 1, 26.0, 50.0), source="human", mode="normal",
                  date="2026-11-27T11:00:00")]
    profile = {"byrjandi": (450.0, 3, 40.0, 20.0, "death"),
               "medal": (280.0, 1, 26.0, 50.0, "death"),
               "godur": (180.0, 0, 15.0, 80.0, "victory")}
    bot = []
    for skill, (react, hp, ft, oil, result) in profile.items():
        for seed in range(3):
            bot.append({"seed": seed, "weapon": "atgeir", "skill": skill, "result": result,
                        "garments": "none", "invariants": 0, "watchdog": 0, "debug_calls": 0,
                        "metrics": _m(result, react, hp, ft, oil)})
    runs_path = os.path.join(home, "runs.jsonl")
    table_path = os.path.join(home, "tafla.jsonl")
    os.makedirs(home, exist_ok=True)
    for path, rows in ((runs_path, human), (table_path, bot)):
        with open(path, "w", encoding="utf-8") as fh:
            for r in rows:
                fh.write(json.dumps(r, ensure_ascii=False) + "\n")
    text = "\n".join(tool.summary_lines(human))
    assert "3 run" in text and "33,3" in text and "280 ms" in text
    result = tool.compare(human, bot)
    assert result["nearest"] == "medal"
    assert result["distance"]["medal"] < result["distance"]["byrjandi"]
    assert result["distance"]["medal"] < result["distance"]["godur"]
    assert result["human"]["win_pct"] == pytest.approx(100.0 / 3)
    # Skipanalínan
    env = dict(os.environ, PYGAME_HIDE_SUPPORT_PROMPT="1", PYTHONIOENCODING="utf-8")
    for args, want in ((["summary", runs_path], "3 run"),
                       (["compare", runs_path, table_path], "Næst manneskjunni: medal")):
        out = subprocess.run([sys.executable, str(ROOT / "tools" / "playlog.py")] + args,
                             cwd=ROOT, env=env, text=True, capture_output=True,
                             encoding="utf-8", timeout=120)
        assert out.returncode == 0, out.stderr[-2000:]
        assert want in out.stdout, out.stdout
