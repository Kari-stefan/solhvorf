# tests/test_v05_infra.py: prófainnviðir (v3 · V05): skipting í hópa, slow-merkið og talnaskráin
import importlib.util
import os
import random
import re
import subprocess
import sys
from pathlib import Path

import pytest

from expected_counts import EXPECTED

ROOT = Path(__file__).resolve().parents[1]

# Prófin sem eru merkt `slow` (PLAN-V3.md, V05, og bylgja 0). (skrá, próf); próf None = öll
# próf skrárinnar, nema þau sem eru talin upp í SLOW_EXCEPT.
SLOW = [
    ("test_state_m6.py", "test_m6_smoke_6000_steps_covers_fights_and_is_deterministic"),
    ("test_state_m7.py", "test_m7_5_smoke_20000_covers_all_bosses_victory_and_death"),
    ("test_state_m8.py", "test_m8_3_smoke_passes_through_hub"),
    ("test_state_m8.py", "test_m8_4_smoke_3000_returns_zero"),
    ("test_state_m9.py", "test_m92_smoke_6000_has_history"),
    ("test_p16_events.py", "test_smoke_6000_with_events"),
    ("test_p19_moods.py", "test_smoke_6000_returns_zero"),
    ("test_p20_staves.py", "test_smoke_6000"),
    ("test_p21_events.py", "test_smoke_6000"),
    ("test_p12_jolakottur.py", "test_dark_cat_nothing_on_main_layer_only_near_eyes_on_emissive"),
    ("test_p26_perf.py", None),
    ("test_scenes.py", None),
    ("test_v01_confinement.py", "test_pool_creatures_stay_in_fight_room"),
    ("test_v01_confinement.py", "test_skotta_never_leaves_fight_room_real_floors"),
    ("test_v02_leaks.py", "test_smoke_20000_at_most_one_live_runstate"),
]
SLOW_EXCEPT = {("test_scenes.py", "test_discover_finds_all_scenes"),
               ("test_scenes.py", "test_duplicate_name_is_rejected")}


def _run_tests_module():
    spec = importlib.util.spec_from_file_location("v05_run_tests", ROOT / "tools" / "run_tests.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _pytest(*args):
    proc = subprocess.run([sys.executable, "-m", "pytest", "-p", "no:cacheprovider", *args],
                          cwd=ROOT, capture_output=True, text=True, encoding="utf-8",
                          errors="replace", timeout=600,
                          env={**os.environ, "PYTHONIOENCODING": "utf-8"})
    return proc


def _collected(*args):
    """(fjöldi, [nodeid]) úr `pytest --collect-only -q`."""
    proc = _pytest("--collect-only", "-q", *args)
    assert proc.returncode == 0, proc.stdout[-2000:] + proc.stderr[-2000:]
    ids = [ln.strip() for ln in proc.stdout.splitlines() if "::" in ln]
    m = re.search(r"(\d+)(?:/\d+)? tests? collected", proc.stdout)
    assert m, proc.stdout[-500:]
    return int(m.group(1)), ids


def _base(nodeid):
    """'tests/test_x.py::test_y[a-b]' → ('test_x.py', 'test_y')."""
    path, name = nodeid.split("::", 1)
    return Path(path).name, name.split("[", 1)[0]


def _is_slow(nodeid):
    f, name = _base(nodeid)
    if (f, name) in SLOW_EXCEPT:
        return False
    return any(f == sf and (sn is None or sn == name) for sf, sn in SLOW)


# ── Skiptingin í hópa ─────────────────────────────
def test_split_is_deterministic_and_complete():
    rt = _run_tests_module()
    files = rt.list_test_files()
    assert files and all(f.startswith("test_") and f.endswith(".py") for f in files)
    assert files == sorted(p.name for p in (ROOT / "tests").glob("test_*.py"))
    shuffled = list(files)
    random.Random(5).shuffle(shuffled)
    for fast in (False, True):
        seconds = rt.file_seconds(fast)
        for jobs in (1, 2, 3, 6, 16, 500):
            groups, loads = rt.split(files, jobs, seconds)
            assert 1 <= len(groups) <= min(jobs, len(files)) and len(loads) == len(groups)
            flat = [f for g in groups for f in g]
            assert sorted(flat) == files and len(flat) == len(set(flat))   # hver í einum hópi
            assert all(g and g == sorted(g) for g in groups)
            assert rt.split(files, jobs, seconds) == (groups, loads)       # sama inntak
            assert rt.split(shuffled, jobs, seconds) == (groups, loads)    # óháð röð
            est = [seconds.get(f, rt.DEFAULT_SECONDS) for f in files]
            for g, load in zip(groups, loads):
                assert load == pytest.approx(sum(seconds.get(f, rt.DEFAULT_SECONDS) for f in g))
            # Lengsta-fyrst-gráðug: enginn hópur fer yfir meðalálag + lengstu skrá.
            assert max(loads) <= sum(est) / len(groups) + max(est) + 1e-9
    # Ein skrá sem tekur 270 s fer í eigin hóp og hinar dreifast á hina.
    table = {"big.py": 270.0, **{f"s{i}.py": 10.0 for i in range(30)}}
    groups, loads = rt.split(table, 6, table)
    assert ["big.py"] in groups and max(loads) == 270.0
    assert rt.split([], 6, table) == ([], [])


def test_each_run_writes_to_own_folder(monkeypatch, tmp_path):
    """Ákvörðun N (samsetning bylgju 4): hver keyrsla skrifar log, junit og basetemp
    hópanna í eigin möppu, build/run_tests/<pid>/, svo tvær samtímis keyrslur skrifi ekki
    hvor yfir aðra."""
    rt = _run_tests_module()
    assert rt.run_dir() == ROOT / "build" / "run_tests" / str(os.getpid())
    assert rt.run_dir(101) != rt.run_dir(102)
    monkeypatch.setattr(rt, "OUT", tmp_path / "run_tests")
    monkeypatch.setattr(rt, "list_test_files", lambda: ["test_a.py", "test_b.py"])
    monkeypatch.setattr(rt, "collect_count", lambda extra, timeout=600: (0, None))
    seen = []

    class FakeProc:
        def __init__(self, cmd, cwd=None, env=None, stdout=None, stderr=None):
            seen.append((cmd, Path(stdout.name)))

        def wait(self, timeout=None):
            return 0

        def poll(self):
            return 0

        def kill(self):
            pass

    monkeypatch.setattr(rt.subprocess, "Popen", FakeProc)
    rt.main(["--jobs", "2"])
    own = tmp_path / "run_tests" / str(os.getpid())
    assert len(seen) == 2
    for i, (cmd, log) in enumerate(seen, start=1):
        assert log == own / f"g{i}.log"
        assert f"--basetemp={own / f'tmp{i}'}" in cmd
        assert f"--junitxml={own / f'g{i}.xml'}" in cmd
    assert not list((tmp_path / "run_tests").glob("g*.log"))      # ekkert í sameiginlegu


def test_split_unknown_file_counts_default_seconds():
    rt = _run_tests_module()
    groups, loads = rt.split(["test_zzz_nytt.py"], 6, {})
    assert groups == [["test_zzz_nytt.py"]] and loads == [rt.DEFAULT_SECONDS] == [5.0]


# ── slow-merkið ───────────────────────────────────
def test_slow_marker_registered():
    proc = _pytest("--markers")
    assert proc.returncode == 0, proc.stderr[-2000:]
    assert re.search(r"^@pytest\.mark\.slow:", proc.stdout, re.M), proc.stdout[:2000]


def test_fast_collects_fewer():
    full_n, full = _collected()
    fast_n, fast = _collected("-m", "not slow")
    assert len(full) == full_n and len(fast) == fast_n
    assert fast_n < full_n
    slow = [n for n in full if _is_slow(n)]
    assert slow and not [n for n in fast if _is_slow(n)]        # ekkert af slow-listanum
    assert set(fast) < set(full)
    for sf, sn in SLOW:                                         # hvert atriði listans er til
        assert any(_base(n)[0] == sf and (sn is None or _base(n)[1] == sn) for n in slow), (sf, sn)


# ── Talnaskráin ───────────────────────────────────
def test_expected_counts_lists_match_counts():
    E = EXPECTED
    assert E["sounds"] == len(E["sound_ids"]) == len(set(E["sound_ids"]))
    assert E["loops"] == len(E["loop_ids"]) == len(set(E["loop_ids"]))
    assert not set(E["sound_ids"]) & set(E["loop_ids"])
    assert E["achievements"] == len(E["achievement_ids"])
    assert E["stat_keys"] == len(E["stat_key_names"])
    assert E["settings"] == len(E["settings_rows"]) == len(set(E["settings_rows"]))
    assert set(E["settings_rows"]) <= set(E["settings_defaults"])
