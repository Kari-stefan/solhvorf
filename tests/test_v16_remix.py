"""v3 · V16: endurblöndun hljóða — styrkflokkar, heyranleiki, blöndur og viðbætur Synth.

Mælingarnar koma úr `solhvorf.audio.analysis` (V07): dBA50 = A-vegið RMS háværasta 50 ms
glugga, `above_300` = hlutfall orku yfir 300 Hz, `similarity` = róf × umslag × lengd.
"""

import math
import time
from array import array

import pytest

from solhvorf.audio import analysis, sounds
from solhvorf.audio.audio import AudioManager
from solhvorf.audio.dump import default_mix
from solhvorf.audio.synth import (DEFAULT_SEED, SOFT_KNEE, SOFT_TOP, Synth, soft_clip)
from solhvorf.config import AUDIO
from solhvorf.core.events import EventBus

SR = AUDIO["sample_rate"]
CLIP = AUDIO["clip"]
BUILD_ALL_MAX_S = 1.0
DEFAULT_GAINS = (0.8, 1.0, 0.6)          # master, sfx, music (sjálfgildi vistunar)


def zero_crossings(samples):
    n = 0
    for a, b in zip(samples, samples[1:]):
        if (a < 0 <= b) or (a >= 0 > b):
            n += 1
    return n


@pytest.fixture(scope="module")
def metrics():
    sounds.clear_cache()
    analysis._cache.clear()
    return analysis.measure_all()


# ── Hljóðin ───────────────────────────────────────
@pytest.mark.parametrize("sid", sounds.ALL_IDS)
def test_no_clipped_samples(metrics, sid):
    assert metrics[sid]["clipped"] == 0
    assert max(abs(v) for v in sounds.build(sid)) < CLIP


@pytest.mark.parametrize("sid", sounds.SOUND_IDS)
def test_class_levels(metrics, sid):
    cls = analysis.class_of(sid)
    assert cls in analysis.CLASSES
    diff = metrics[sid]["dba50"] - analysis.CLASSES[cls]
    assert abs(diff) <= analysis.CLASS_TOL_DB, (sid, cls, round(diff, 2))


@pytest.mark.parametrize("sid", [s for s in sounds.ALL_IDS if s not in analysis.BASS_LAYERS])
def test_audible_above_300_hz(metrics, sid):
    assert metrics[sid]["above_300"] >= analysis.ABOVE_300_MIN, (
        sid, round(metrics[sid]["above_300"] * 100, 1))


@pytest.mark.parametrize("sid", sounds.SOUND_IDS)
def test_last_sample_under_2_percent(metrics, sid):
    assert metrics[sid]["last_rel"] <= analysis.LAST_REL_MAX


def test_no_two_sounds_too_similar(metrics):
    ids = list(sounds.SOUND_IDS)
    worst = (0.0, None, None)
    for i, a in enumerate(ids):
        for b in ids[i + 1:]:
            sim = analysis.similarity(metrics[a], metrics[b])
            worst = max(worst, (sim, a, b))
    assert worst[0] <= analysis.SIMILARITY_MAX, worst


def test_checks_all_ok(metrics):
    """Sama og --audio-dump sýnir: „í lagi“ á öllum 33."""
    bad = {sid: analysis.checks(sid, metrics) for sid in sounds.ALL_IDS}
    assert {sid: f for sid, f in bad.items() if f} == {}


def test_worst_mixes_under_0_dbfs():
    assert default_mix() == DEFAULT_GAINS
    for name in analysis.WORST_MIXES:
        peak, clipped = analysis.mixdown(name, *DEFAULT_GAINS)
        assert peak < 0.0, (name, round(peak, 2))
        assert clipped == 0.0


def test_hierarchy_hit_over_swing_ui_under_boss(metrics):
    """Markmið B3: högg heyrist meira en sveifla, valmyndarsmellur langt undir dauða
    Boss, og Skuggabaldur og lágt lýsi heyrast."""
    d = {sid: metrics[sid]["dba50"] for sid in sounds.SOUND_IDS}
    assert d["hit"] > d["swing"] + 3.0
    assert d["boss_die"] > d["ui_select"] + 8.0
    for sid in ("shadow", "low_oil", "game_over", "telegraph"):
        assert metrics[sid]["above_300"] >= analysis.ABOVE_300_MIN
        assert d[sid] > d["ui_select"] + 4.0


def test_noise_seeds_are_distinct():
    """Hver brella með noise hefur eigið fræ, svo noise tveggja hljóða leggist ekki saman
    í fasa í blöndu."""
    seeds = {}
    for sid in sounds.ALL_IDS:
        r = sounds.RECIPES[sid]
        if any(ly["kind"] == "noise" for ly in r["layers"]) and sid in sounds.SOUND_IDS:
            assert "seed" in r, sid
            seeds.setdefault(r["seed"], []).append(sid)
    assert all(len(v) == 1 for v in seeds.values()), seeds


def test_sfx_gain_in_samples_not_channel():
    assert sounds.SFX_GAIN == 0.7
    for sid in ("hit", "swing", "shadow", "ui_select"):
        r = sounds.RECIPES[sid]
        sounds._cache.pop(sid, None)
        assert sounds.build(sid) == Synth().render(dict(r, vol=r["vol"] * sounds.SFX_GAIN))
        assert sounds.recipe_for_build(sid)["vol"] == pytest.approx(r["vol"] * 0.7)
    for sid in sounds.LOOP_IDS:
        assert sounds.recipe_for_build(sid) is sounds.RECIPES[sid]
        sounds._cache.pop(sid, None)
        assert sounds.build(sid) == Synth().render(sounds.RECIPES[sid])
    # Styrkur rásar er áfram sfx × master (SFX_GAIN fer ekki í rásina).
    a = AudioManager(events=EventBus(), settings={"master_volume": 0.8, "sfx_volume": 0.5,
                                                  "music_volume": 0.6, "muted": False})
    assert a.init() is True
    try:
        assert a.load_all() == len(sounds.ALL_IDS)
        assert a.play("swing")
        assert a.last_channel.get_volume() == pytest.approx(0.5 * 0.8, abs=0.02)
    finally:
        a.stop()


def test_build_all_time():
    best = None
    for _ in range(3):
        sounds.clear_cache()
        t = time.perf_counter()
        out = sounds.build_all()
        dt = time.perf_counter() - t
        best = dt if best is None else min(best, dt)
        assert len(out) == len(sounds.ALL_IDS)
    assert best <= BUILD_ALL_MAX_S, round(best, 3)


# ── Synth: sjálfgildin gefa sama úttak og áður ────
def _n(**kw):
    return dict({"kind": "noise", "f0": 0.0}, **kw)


def _t(kind, f0, f1=None, **kw):
    d = {"kind": kind, "f0": f0}
    if f1 is not None:
        d["f1"] = f1
    d.update(kw)
    return d


_LOOP = {"attack_ms": 0, "decay": False}
# Uppskriftir úr sounds.py fyrir V16 og fingraför sýnanna sem Synth fyrir V16 gaf:
# (lengd, Σ s, Σ |s|, Σ s × (i mod 7)).
OLD_RECIPES = {
    "hit": ({"seconds": 0.06, "vol": 0.50,
             "layers": [_n(seconds=0.05, amp=0.5),
                        _t("triangle", 220, 110, seconds=0.06, amp=0.5)]},
            (1323, 108082, 2780104, 493517)),
    "swing": ({"seconds": 0.12, "vol": 0.35, "layers": [_n(filter=("bandpass", 1800, 600))]},
              (2646, -859, 4586585, 48563)),
    "shadow": ({"seconds": 1.5, "vol": 0.60,
                "layers": [_t("sine", 55, amp=0.5), _t("sine", 58, amp=0.5)]},
               (33075, 609746, 118482534, 1829669)),
    "snuff": ({"seconds": 0.30, "vol": 0.40,
               "layers": [_n(filter=("lowpass", 700), decay_power=3.0)]},
              (6615, 926225, 6866243, 2601512)),
    "explosion": ({"seconds": 0.4, "vol": 0.60,
                   "layers": [_n(amp=0.6, filter=("lowpass", 1200, 200)),
                              _t("sine", 60, 30, amp=0.4)]},
                  (8820, 1128243, 23202141, 3136285)),
    "silver": ({"seconds": 0.14, "vol": 0.30,
                "layers": [_t("sine", 1760, seconds=0.05, count=2, every=0.09)]},
               (3087, -504, 5601228, -1519)),
    "drone_is": ({"seconds": 8, "vol": 0.35,
                  "layers": [_t("sine", f, amp=1 / 3, lfo=(0.25, 0.6), **_LOOP)
                             for f in (65.375, 98, 130.75)]},
                 (176400, 0, 426653306, 163)),
    "boss_layer": ({"seconds": 8, "vol": 0.30,
                    "layers": [_t("square", 55, seconds=0.125, amp=0.8, count=32, every=0.25),
                               _n(seconds=0.03, amp=0.2, count=16, every=0.5,
                                  filter=("highpass", 4000))]},
                   (176400, 11282816, 299660576, 34526768)),
}


def _fingerprint(s):
    return (len(s), sum(s), sum(abs(v) for v in s), sum(v * (i % 7) for i, v in enumerate(s)))


@pytest.mark.parametrize("sid", list(OLD_RECIPES))
def test_old_recipes_render_as_before_v16(sid):
    recipe, ref = OLD_RECIPES[sid]
    got = _fingerprint(Synth().render(recipe))
    assert got[0] == ref[0]
    tol = 16 + 1e-5 * ref[2]
    for g, r in zip(got[1:], ref[1:]):
        assert abs(g - r) <= tol, (sid, got, ref)


@pytest.mark.parametrize("sid", sounds.ALL_IDS)
def test_new_synth_options_default_to_old_output(sid):
    r = sounds.recipe_for_build(sid)
    assert Synth().render(r) == Synth().render(r, pitch=1.0, seed=None)


def _hard_clip(acc, volume):
    k = volume * CLIP
    return array("h", [CLIP if v > CLIP else (-CLIP if v < -CLIP else int(v))
                       for v in (x * k for x in acc)])


def test_mix_below_knee_equals_hard_clip():
    syn = Synth()
    a = syn.wave("saw", 330, 110, seconds=0.2, volume=0.5)
    b = syn.wave("noise", seconds=0.15, volume=0.4)
    acc = syn._sum([a, (0.03, b)])
    top = max(abs(v) for v in acc)
    vol = SOFT_KNEE / top * (1.0 - 1e-9)     # toppur rétt undir 0,9 × clip
    assert syn.mix([a, (0.03, b)], volume=vol) == _hard_clip(acc, vol)
    assert syn.mix([a, (0.03, b)], volume=vol * 0.5) == _hard_clip(acc, vol * 0.5)


def test_soft_clip_continuous_and_exact():
    c = float(CLIP)
    knee, top = SOFT_KNEE * c, SOFT_TOP * c
    for v in (0.0, 1.0, -1.0, 0.5 * c, -0.5 * c, knee, -knee):
        assert soft_clip(v, CLIP) == v
    for v in (top, -top, 1.2 * c, -3.0 * c, 10.0 * c):
        assert soft_clip(v, CLIP) == math.copysign(c, v)
    # samfellt við báða enda og vaxandi á milli
    eps = 1e-6 * c
    assert soft_clip(knee + eps, CLIP) == pytest.approx(knee + eps, abs=1e-6 * c)
    assert soft_clip(top - eps, CLIP) == pytest.approx(c, abs=1e-6 * c)
    xs = [knee + (top - knee) * i / 200 for i in range(201)]
    ys = [soft_clip(x, CLIP) for x in xs]
    assert all(b > a for a, b in zip(ys, ys[1:-1]))
    assert all(y <= c for y in ys)
    # halli 1 við hnéð og 0 við toppinn
    h = 1e-4 * c
    assert (soft_clip(knee + h, CLIP) - soft_clip(knee, CLIP)) / h == pytest.approx(1.0, abs=1e-3)
    assert (soft_clip(top, CLIP) - soft_clip(top - h, CLIP)) / h == pytest.approx(0.0, abs=1e-3)
    # samhverft
    for x in xs:
        assert soft_clip(-x, CLIP) == -soft_clip(x, CLIP)
    # full yfirkeyrsla nær ± clip nákvæmlega; hálf yfirkeyrsla klemmist mjúkt (< clip)
    syn = Synth()
    sq = syn.wave("square", 220, seconds=0.1, attack_ms=0, decay=False)
    out = syn.mix([sq, sq, sq], volume=1.0)
    assert max(out) == CLIP and min(out) == -CLIP
    out = syn.mix([sq], volume=1.0)
    assert max(out) == int(soft_clip(c, CLIP)) < CLIP


def test_ceiling_bounds_peak():
    r = {"seconds": 0.2, "vol": 1.0, "ceiling": 0.5, "layers": [_n()]}
    s = Synth().render(r)
    assert max(abs(v) for v in s) <= 0.5 * CLIP
    plain = Synth().render(dict(r, ceiling=1.0))
    assert plain == Synth().render({k: v for k, v in r.items() if k != "ceiling"})


def test_render_pitch_keeps_length_and_shifts_frequency():
    r = {"seconds": 1.0, "vol": 0.5, "layers": [_t("sine", 440, attack_ms=0, decay=False)]}
    base = Synth().render(r)
    semitone = 2 ** (1 / 12)
    up = Synth().render(r, pitch=semitone)
    assert len(up) == len(base) == SR
    ratio = zero_crossings(up) / zero_crossings(base)
    assert ratio == pytest.approx(semitone, rel=0.01)
    # pitch færir líka síur (noise-hljóð breytast) en lengdin helst
    noisy = sounds.RECIPES["swing"]
    assert len(Synth().render(noisy, pitch=1.5)) == len(Synth().render(noisy))
    assert Synth().render(noisy, pitch=1.5) != Synth().render(noisy)


def test_render_seed():
    r = {"seconds": 0.1, "vol": 0.5, "layers": [_n()]}
    assert Synth().render(r) == Synth().render(r, seed=DEFAULT_SEED)
    assert Synth().render(r, seed=7) != Synth().render(r)
    assert Synth().render(r, seed=7) == Synth().render(dict(r, seed=7))
    assert Synth().render(dict(r, seed=7), seed=8) == Synth().render(r, seed=8)


# ── Synth: nýju lyklarnir ─────────────────────────
def _goertzel_power(samples, f):
    w = 2.0 * math.pi * f / SR
    c = 2.0 * math.cos(w)
    s1 = s2 = 0.0
    for x in samples:
        s1, s2 = x + c * s1 - s2, s1
    return s1 * s1 + s2 * s2 - c * s1 * s2


def test_harmonics_add_overtones_with_same_envelope():
    syn = Synth()
    base = syn.wave("sine", 200, seconds=0.5, attack_ms=0, decay=False)
    rich = syn.wave("sine", 200, seconds=0.5, attack_ms=0, decay=False,
                    harmonics=((2, 0.5), (3, 0.25)))
    want = [math.sin(2 * math.pi * 200 * i / SR) + 0.5 * math.sin(2 * math.pi * 400 * i / SR)
            + 0.25 * math.sin(2 * math.pi * 600 * i / SR) for i in range(len(base))]
    assert max(abs(a - b) for a, b in zip(rich, want)) < 1e-7
    p1, p2 = _goertzel_power(rich, 200), _goertzel_power(rich, 400)
    assert p2 / p1 == pytest.approx(0.25, rel=0.05)
    assert _goertzel_power(base, 400) < 1e-6 * _goertzel_power(base, 200)
    # sama umslag: rich / base-hlutfall umslagsins í byrjun og lok
    env_a = syn.wave("sine", 200, seconds=0.2, harmonics=((2, 0.5),))
    assert abs(env_a[0]) < 1e-9 and abs(env_a[-1]) < 1e-3
    # kósínusfasi (0,25): útslag í hámarki við t = 0
    cos2 = syn.wave("sine", 100, seconds=0.1, attack_ms=0, decay=False,
                    harmonics=((2, 0.5, 0.25),))
    assert cos2[0] == pytest.approx(0.5, abs=1e-9)
    # yfirtónn ofan við Nyquist fellur burt
    hi = syn.wave("sine", 4000, seconds=0.1, attack_ms=0, decay=False, harmonics=((3, 0.5),))
    plain = syn.wave("sine", 4000, seconds=0.1, attack_ms=0, decay=False)
    assert max(abs(a - b) for a, b in zip(hi, plain)) < 1e-9


def test_harmonics_fast_path_matches_general_path():
    syn = Synth()
    harm = [(2, 0.316, 0.25), (3, 0.2, 0.75), (4, 0.126, 0.0)]
    n = 5000
    fast = syn._sine_harmonics_fast(82.375, n, harm, 0.3)
    ph = syn._phases(82.375, None, n)
    slow = syn._shape("sine", ph)
    for k, s, p in harm:
        hk = syn._shape("sine", [q * k + p for q in ph])
        slow = [o + s * h for o, h in zip(slow, hk)]
    assert max(abs(a - 0.3 * b) for a, b in zip(fast, slow)) < 1e-9
    # og fyrir saw (almenna leiðin) leggjast yfirtónar líka við
    saw = syn.wave("saw", 110, seconds=0.1, attack_ms=0, decay=False, harmonics=((2, 0.5),))
    assert len(saw) == int(SR * 0.1)


def test_decay_exp_reaches_zero_and_follows_tau():
    syn = Synth()
    n = SR // 2
    env = syn.envelope(n, attack_ms=0, decay="exp", tau_ms=50)
    assert env[0] == pytest.approx(1.0)
    assert env[-1] == pytest.approx(0.0, abs=1e-12)
    assert all(b <= a for a, b in zip(env, env[1:]))
    i_tau = int(SR * 0.05)
    end = math.exp(-(n - 1) / (SR * 0.05))
    assert env[i_tau] == pytest.approx((math.exp(-1) - end) / (1 - end), rel=1e-3)
    w = syn.wave("triangle", 330, 140, seconds=0.06, decay="exp", tau_ms=20, sweep="exp")
    assert len(w) == int(SR * 0.06) and abs(w[-1]) < 1e-9


def test_sweep_exp_is_geometric():
    syn = Synth()
    n = SR
    lin = syn._phase_list(200, 800, n, "linear")
    exp = syn._phase_list(200, 800, n, "exp")
    mid = n // 2
    f_lin = (lin[mid + 1] - lin[mid]) * SR
    f_exp = (exp[mid + 1] - exp[mid]) * SR
    assert f_lin == pytest.approx(500, rel=0.01)
    assert f_exp == pytest.approx(400, rel=0.01)          # √(200 × 800)
    assert (exp[1] - exp[0]) * SR == pytest.approx(200, rel=0.01)
    assert (exp[-1] - exp[-2]) * SR == pytest.approx(800, rel=0.01)
    assert lin == syn._phases(200, 800, n)
    with pytest.raises(ValueError):
        syn._phase_list(0, 800, n, "exp")


def test_vibrato_modulates_frequency():
    syn = Synth()
    n = SR
    ph = syn._phase_list(440, None, n, None, (5.0, 50.0))
    inc = [(b - a) * SR for a, b in zip(ph, ph[1:])]
    lo, hi = 440 * 2 ** (-50 / 1200), 440 * 2 ** (50 / 1200)
    assert min(inc) == pytest.approx(lo, rel=1e-3)
    assert max(inc) == pytest.approx(hi, rel=1e-3)
    w = syn.wave("sine", 440, seconds=1.0, attack_ms=0, decay=False, vibrato=(5.0, 50.0))
    assert abs(zero_crossings(w) - 880) <= 4


def test_echo_repeats_with_feedback():
    syn = Synth()
    x = [0.0] * 1000
    x[0] = 1.0
    y = syn.echo(x, 100 / SR, 0.5, 0.4)
    assert len(y) == len(x)
    assert y[0] == 1.0 and y[100] == pytest.approx(0.4) and y[200] == pytest.approx(0.2)
    assert y[300] == pytest.approx(0.1) and y[50] == 0.0
    r = {"seconds": 0.3, "vol": 0.5, "echo": (0.1, 0.5, 0.5),
         "layers": [_t("sine", 880, seconds=0.05)]}
    s = Synth().render(r)
    assert len(s) == int(SR * 0.3)
    i = int(SR * 0.1)
    assert max(abs(v) for v in s[i:i + int(SR * 0.05)]) > 0.3 * max(abs(v) for v in s)


def test_loop_drones_have_harmonics_and_small_seams(metrics):
    for sid in analysis.BASS_LAYERS:
        s = sounds.build(sid)
        assert metrics[sid]["seam_rel"] < analysis.SEAM_REL_MAX
        assert abs(s[0] - s[-1]) < 0.05 * max(abs(v) for v in s)
        for ly in sounds.RECIPES[sid]["layers"]:
            if ly["kind"] == "sine":
                assert [h[0] for h in ly["harmonics"]] == [2, 3, 4]
                for f in (ly["f0"],) + tuple(ly["f0"] * h[0] for h in ly["harmonics"]):
                    assert (f / 0.125).is_integer()
