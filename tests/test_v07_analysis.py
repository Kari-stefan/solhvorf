"""v3 · V07: analysis.py (mælingar án eyrna) og --audio-dump (dump.py).

Mælingarnar eru prófaðar á gervimerkjum, ekki á hljóðum leiksins (V16 breytir þeim)."""

import json
import math
import os
import random
import subprocess
import sys
import wave
from array import array

import pytest

from solhvorf.audio import analysis, dump, sounds
from solhvorf.config import AUDIO

SR = AUDIO["sample_rate"]
CLIP = AUDIO["clip"]
ROOT = dump.ROOT


def sine(f, seconds=0.5, amp=10000.0, decay=False):
    n = int(SR * seconds)
    w = 2.0 * math.pi * f / SR
    out = []
    for i in range(n):
        env = (1.0 - i / (n - 1)) if decay else 1.0
        out.append(int(amp * env * math.sin(w * i)))
    return array("h", out)


def loop_sine(k, seconds=1.0, amp=5000.0):
    """Sínus með k heilum sveiflum yfir n − 1 sýni: s[0] == s[-1] == 0 (samskeytalaus)."""
    n = int(SR * seconds)
    w = 2.0 * math.pi * k / (n - 1)
    return array("h", [int(amp * math.sin(w * i)) for i in range(n)])


def noise(seconds=0.3, amp=8000.0, seed=7):
    rng = random.Random(seed)
    n = int(SR * seconds)
    return array("h", [int(amp * (1.0 - i / n) * (rng.random() * 2 - 1)) for i in range(n)])


# ── Mælingar á gervimerkjum ───────────────────────
def test_a_weighting_zero_at_1khz():
    m = analysis.measure(sine(1000))
    assert m["a_corr_db"] == pytest.approx(0.0, abs=0.3)
    assert m["dba50"] == pytest.approx(m["rms50_dbfs"], abs=0.3)
    assert m["f_dom"] == pytest.approx(1000.0, abs=5.0)
    assert analysis.a_weight(1000.0) == pytest.approx(1.0, abs=0.01)


def test_50hz_sine_is_below_100hz():
    m = analysis.measure(sine(50, seconds=1.0))
    assert m["bands"][0] >= 0.99
    assert m["above_300"] < 0.01
    assert len(m["bands"]) == 5 and sum(m["bands"]) == pytest.approx(1.0, abs=0.01)
    assert m["f_dom"] == pytest.approx(50.0, abs=2.0)


def test_levels_of_known_sine():
    m = analysis.measure(sine(1000, amp=16384.0))
    assert m["peak_dbfs"] == pytest.approx(20 * math.log10(0.5), abs=0.15)
    assert m["rms_dbfs"] == pytest.approx(20 * math.log10(0.5 / math.sqrt(2)), abs=0.1)
    assert m["rms50_dbfs"] == pytest.approx(m["rms_dbfs"], abs=0.1)
    assert m["seconds"] == pytest.approx(0.5)
    assert m["clipped"] == 0


def test_clipped_square_counts_clipped_samples():
    n = int(SR * 0.2)
    period = SR // 220
    raw = [40000 if (i % period) < period // 2 else -40000 for i in range(n)]
    sq = array("h", [max(-CLIP, min(CLIP, v)) for v in raw])
    m = analysis.measure(sq)
    assert m["clipped"] > 0
    assert m["clipped"] == n


def test_last_rel_and_loop_seam():
    decayed = analysis.measure(sine(440, decay=True))
    assert decayed["last_rel"] <= 0.02
    cut = analysis.measure(sine(437, seconds=0.1013))
    assert cut["last_rel"] > 0.02
    loop = analysis.measure(loop_sine(1000), loop=True)
    assert "seam_rel" in loop and loop["seam_rel"] < 0.05
    slow = analysis.measure(sine(20, seconds=1.0), loop=True)
    assert slow["seam_rel"] < 0.05
    seam = analysis.measure(sine(440, seconds=1.0), loop=True)   # skref 2π·440/SR
    assert seam["seam_rel"] > 0.05
    assert "seam_rel" not in decayed


def test_similarity_self_is_one():
    x = noise()
    assert analysis.similarity(x, x) == pytest.approx(1.0, abs=1e-9)
    m = analysis.measure(x)
    assert analysis.similarity(m, m) == pytest.approx(1.0, abs=1e-9)
    y = sine(55, seconds=1.5, decay=True)
    assert analysis.similarity(x, y) < analysis.SIMILARITY_MAX
    assert 0.0 <= analysis.similarity(x, y) <= 1.0


def test_classes_and_tables():
    assert analysis.CLASSES == {
        "ui": -24.0, "tid": -22.0, "hogg": -17.0, "vidvorun": -16.0, "meidsl": -13.0,
        "storir": -12.0, "umbun": -18.0, "heimur": -19.0, "stef": -16.0,
        "smatt": -28.0, "umhverfi": -32.0}
    assert analysis.CLASS_TOL_DB == 2.0
    # v3 · V22 (nýtt vænt gildi, sama og ákvörðun L): taflan er grunnhljóðin 29; flokkar
    # nýju hljóðanna eru í uppskriftum þeirra (tests/test_v22_sounds.py)
    assert set(analysis.SOUND_CLASS) == set(sounds.BASE_SOUND_IDS)
    assert set(analysis.SOUND_CLASS.values()) <= set(analysis.CLASSES)
    assert analysis.BASS_LAYERS == {"drone_hraun", "drone_is", "drone_hellir"}
    assert len(analysis.WORST_MIXES) == 6
    for parts in analysis.WORST_MIXES.values():
        assert all(sid in sounds.ALL_IDS for sid, _ in parts)
    for sid in sounds.LOOP_IDS:
        assert analysis.class_of(sid) is None


def test_class_and_bass_keys_in_recipe(monkeypatch):
    monkeypatch.setitem(sounds.RECIPES, "hit", dict(sounds.RECIPES["hit"], **{"class": "smatt"}))
    assert analysis.class_of("hit") == "smatt"
    monkeypatch.setitem(sounds.RECIPES, "swing", dict(sounds.RECIPES["swing"], bass=True))
    assert analysis.is_bass("swing") and analysis.is_bass("drone_is")
    assert not analysis.is_bass("boss_layer")


def test_checks_rules_on_synthetic(monkeypatch):
    good = analysis.measure(sine(1000, decay=True))
    monkeypatch.setitem(analysis.CLASSES, "prof", good["dba50"])
    for sid in ("x", "lag", "bassi", "lykkja"):
        monkeypatch.setitem(analysis.SOUND_CLASS, sid, "prof")
    metrics = {"x": good}
    assert analysis.checks("x", metrics) == []
    # síðasta sýni, flokkur og 300 Hz
    metrics["lag"] = analysis.measure(sine(60, seconds=0.1013, amp=3000.0))
    fails = analysis.checks("lag", metrics)
    assert any("300" in f for f in fails)
    assert any("flokkur" in f for f in fails)
    assert any("síðasta" in f for f in fails)
    # líkindi: sama merki tvisvar
    metrics["afrit"] = good
    monkeypatch.setitem(analysis.SOUND_CLASS, "afrit", "prof")
    assert any("afrit" in f for f in analysis.checks("x", metrics))
    del metrics["afrit"]
    # lykkja: hvorki flokkur, lengd né líkindi; aðeins klipping, samskeyti og 300 Hz
    monkeypatch.setattr(sounds, "LOOP_IDS", sounds.LOOP_IDS + ("lykkja",))
    metrics["lykkja"] = analysis.measure(loop_sine(1000, amp=500.0), loop=True)
    metrics["lykkja2"] = metrics["lykkja"]
    assert analysis.checks("lykkja", metrics) == []
    metrics["lykkja"] = analysis.measure(sine(60, seconds=1.0), loop=True)
    fails = analysis.checks("lykkja", metrics)
    assert len(fails) == 1 and "300" in fails[0]
    metrics["lykkja"] = analysis.measure(sine(440, seconds=1.0), loop=True)
    fails = analysis.checks("lykkja", metrics)
    assert len(fails) == 1 and "samskeyti" in fails[0]


def test_mixdown_returns_peak_and_clip_ratio():
    for name in analysis.WORST_MIXES:
        peak, clipped = analysis.mixdown(name, 0.8, 1.0, 0.6)
        assert -120.0 < peak < 20.0 and 0.0 <= clipped <= 1.0
        assert analysis.mixdown(name, 0.0, 1.0, 1.0) == (analysis.DB_FLOOR, 0.0)
        assert len(analysis.mix_samples(name, 0.8, 1.0, 0.6)) == int(SR * analysis.MIX_SECONDS)


def test_analysis_and_dump_import_no_pygame():
    code = ("import sys; from solhvorf.audio import analysis, dump, policy; "
            "print('pygame' in sys.modules)")
    out = subprocess.run([sys.executable, "-c", code], cwd=ROOT, capture_output=True,
                         text=True, timeout=60)
    assert out.returncode == 0, out.stderr
    assert out.stdout.strip() == "False"


# ── --audio-dump ──────────────────────────────────
@pytest.fixture(scope="module")
def dumped(tmp_path_factory):
    out = tmp_path_factory.mktemp("audio_dump") / "d"
    assert dump.main(["--audio-dump", str(out)]) == 0
    return out


def _read_wav(path):
    with wave.open(str(path), "rb") as w:
        params = (w.getnchannels(), w.getsampwidth(), w.getframerate(), w.getnframes())
        data = array("h")
        data.frombytes(w.readframes(w.getnframes()))
    if sys.byteorder == "big":
        data.byteswap()
    return params, data


def test_audio_dump_writes_wav_and_metrics(dumped):
    for sid in sounds.ALL_IDS:
        (ch, width, rate, frames), data = _read_wav(dumped / f"{sid}.wav")
        assert (ch, width, rate) == (1, 2, 22050)
        assert frames == sounds.sample_count(sid)
        assert data == sounds.build(sid)
    lines = (dumped / "metrics.txt").read_text(encoding="utf-8").splitlines()
    rows = [line for line in lines if line and not line.startswith("#")]
    assert len(rows) == len(sounds.ALL_IDS)
    for sid, row in zip(sounds.ALL_IDS, rows):
        assert row.split()[0] == sid
    data = json.loads((dumped / "metrics.json").read_text(encoding="utf-8"))
    assert list(data["sounds"]) == list(sounds.ALL_IDS)
    for sid, row in data["sounds"].items():
        assert row["ok"] == (row["checks"] == [])
        assert row["ok"] == rows[list(sounds.ALL_IDS).index(sid)].endswith(dump.TEXT["ok"])
    mixes = sorted(p.name for p in dumped.glob("mix_*.wav"))
    assert mixes == sorted(f"mix_{n}.wav" for n in analysis.WORST_MIXES)
    for name in mixes:
        (ch, width, rate, frames), _ = _read_wav(dumped / name)
        assert (ch, width, rate, frames) == (1, 2, 22050, int(SR * analysis.MIX_SECONDS))
    mix_txt = (dumped / "mixes.txt").read_text(encoding="utf-8")
    assert sum(1 for line in mix_txt.splitlines() if "dBFS," in line) == 12
    assert set(data["mixes"]) == {"defaults", "all_one"}


def test_forbidden_save_path(tmp_path, monkeypatch):
    # Hreint fall á raunverulegu slóðinni (ekkert skrifað).
    assert dump.forbidden(os.path.join(ROOT, "save"))
    assert dump.forbidden(os.path.join(ROOT, "save", "v07"))
    assert dump.forbidden(os.path.join(ROOT, "save", "a", "b") + os.sep)
    assert not dump.forbidden(os.path.join(ROOT, "build", "audio", "v07"))
    assert not dump.forbidden(os.path.join(ROOT, "saves"))
    assert not dump.forbidden(os.path.join(ROOT, "build", "save"))
    assert not dump.forbidden(tmp_path)
    # main neitar og skrifar ekkert (verkefnisrót færð í tmp; dump má ekki keyra).
    fake_root = tmp_path / "verkefni"
    monkeypatch.setattr(dump, "ROOT", str(fake_root))

    def no_dump(out_dir):
        raise AssertionError("dump keyrt á bannaðri slóð")
    monkeypatch.setattr(dump, "dump", no_dump)
    target = fake_root / "save" / "v07"
    assert dump.forbidden(target)
    assert dump.main(["--audio-dump", str(target)]) == 1
    assert not (fake_root / "save").exists()


def test_dump_returns_1_on_error(tmp_path, monkeypatch):
    def boom(out_dir):
        raise RuntimeError("bilun")
    monkeypatch.setattr(dump, "dump", boom)
    assert dump.main(["--audio-dump", str(tmp_path / "x")]) == 1


def test_main_audio_dump_returns_0(tmp_path):
    """Bíður samsetningar (main.py: --audio-dump vísar á dump.main á undan argparse)."""
    import main
    out = tmp_path / "m"
    try:
        code = main.main(["--audio-dump", str(out)])
    except SystemExit as exc:            # argparse þekkir ekki rofann
        code = exc.code
    assert code == 0
    assert (out / "metrics.txt").exists()
