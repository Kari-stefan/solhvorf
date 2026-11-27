"""v3 · V22 (B5): tilbrigði í tíðum hljóðum — ólík, jafnlöng og jafnhá, ákvörðuð, aldrei
sama tvisvar í röð, ekki í `audio.sounds`, og `max_same` telur öll tilbrigði sama id."""

import math

import pygame
import pytest

from solhvorf.audio import analysis, sounds
from solhvorf.audio.audio import VARIANT_RNG_SEED, AudioManager
from solhvorf.config import AUDIO
from solhvorf.core.events import EventBus

from expected_counts import EXPECTED

LEVEL_TOL_DB = 1.0
CORR_MAX = 0.9
PLAN_VARIANTS = {"swing": 4, "hit": 4, "dash": 3, "enemy_die": 3, "throw": 3, "telegraph": 2,
                 "step": 4, "sling": 4, "clink": 3,
                 "swing_atgeir": 4, "swing_stafur": 3, "hit_boss": 3}


def _sets():
    """[(id, biome, tilbrigði)]: eitt sett per id, fótatak eitt per biome."""
    out = []
    for sid in sounds.VARIANTS:
        biomes = sorted(sounds.STEP_LP_HZ) if sid == sounds.STEP_ID else [None]
        for b in biomes:
            out.append((sid, b, sounds.build_variants(sid, b)))
    return out


def _corr(a, b):
    n = min(len(a), len(b))
    ma, mb = sum(a[:n]) / n, sum(b[:n]) / n
    num = sum((x - ma) * (y - mb) for x, y in zip(a[:n], b[:n]))
    da = math.sqrt(sum((x - ma) ** 2 for x in a[:n]))
    db = math.sqrt(sum((y - mb) ** 2 for y in b[:n]))
    return num / (da * db) if da and db else 0.0


def _manager():
    a = AudioManager(events=EventBus(), settings={"master_volume": 0.8, "sfx_volume": 0.5,
                                                  "music_volume": 0.6, "muted": False})
    assert a.init() is True
    pygame.mixer.stop()
    assert a.load_all() == len(sounds.ALL_IDS)
    return a


@pytest.fixture
def audio():
    a = _manager()
    yield a
    a.stop()


def test_variant_table():
    assert sounds.VARIANTS == PLAN_VARIANTS
    for sid, n in PLAN_VARIANTS.items():
        assert sounds.variant_count(sid) == n
    assert sounds.variant_count("shadow") == 0 and sounds.variant_count("nope") == 0
    assert sounds.STEP_LP_HZ == {1: 900, 2: 2500, 3: 500}
    for n in (2, 3, 4):
        d = [12 * math.log2(sounds.variant_pitch(k, n)) for k in range(n)]
        assert d[0] == pytest.approx(-1.5) and d[-1] == pytest.approx(1.5)
        assert all(b - a == pytest.approx(3.0 / (n - 1)) for a, b in zip(d, d[1:]))


def test_variants_differ_same_length_within_1_db():
    for sid, biome, variants in _sets():
        assert len(variants) == PLAN_VARIANTS[sid], sid
        n = len(sounds.build(sid))
        assert all(len(v) == n for v in variants), sid
        levels = [analysis.measure(v)["dba50"] for v in variants]
        assert max(levels) - min(levels) <= LEVEL_TOL_DB, (sid, biome, levels)
        for i in range(len(variants)):
            for j in range(i + 1, len(variants)):
                assert _corr(variants[i], variants[j]) < CORR_MAX, (sid, biome, i, j)
            assert max(abs(v) for v in variants[i]) < AUDIO["clip"]
    # Fótatakið hljómar ólíkt eftir biome (sían) en jafnhátt grunnhljóðinu
    a, b, c = (sounds.build_variants("step", k) for k in (1, 2, 3))
    assert a != b and b != c and a != c
    base = analysis.measure(sounds.build("step"))["dba50"]
    for v in a + b + c:
        assert analysis.measure(v)["dba50"] == pytest.approx(base, abs=LEVEL_TOL_DB)


def test_two_builds_give_same_variants():
    first = {(sid, b): v for sid, b, v in _sets()}
    sounds.clear_cache()
    again = {(sid, b): v for sid, b, v in _sets()}
    assert first == again
    assert sounds.build_variants("swing") is sounds.build_variants("swing")   # skyndiminni
    assert sounds.build_variants("shadow") == ()


def test_variants_not_in_sounds(audio):
    assert len(audio.sounds) == len(sounds.ALL_IDS)
    assert len(audio.sounds) == EXPECTED["sounds"] + EXPECTED["loops"]
    assert set(audio.variants) == set(PLAN_VARIANTS)
    for sid, options in audio.variants.items():
        assert len(options) == PLAN_VARIANTS[sid]
    assert set(audio.sounds) == set(sounds.ALL_IDS)
    assert set(sounds.build_all()) == set(sounds.ALL_IDS)     # build_all smíðar engin tilbrigði


def test_never_same_variant_twice_in_a_row(audio):
    options = audio.variants["swing"]
    seen = []
    for _ in range(20):
        assert audio.play("swing") is True
        snd = audio.last_channel.get_sound()
        assert snd in options and audio.sounds["swing"] is snd
        seen.append(options.index(snd))
        audio.update(0.05)
    assert all(a != b for a, b in zip(seen, seen[1:])), seen
    assert len(set(seen)) == len(options)
    assert audio.counts["swing"] == 20 and set(audio.counts) == {"swing"}
    assert len(audio.sounds) == len(sounds.ALL_IDS)
    # Sama röð í nýjum AudioManager (eigin random.Random(1234), ekki run.rng)
    b = _manager()
    try:
        again = []
        for _ in range(20):
            assert b.play("swing") is True
            again.append(b.variants["swing"].index(b.last_channel.get_sound()))
            b.update(0.05)
        assert again == seen
        assert VARIANT_RNG_SEED == 1234
    finally:
        b.stop()


def test_max_same_counts_all_variants(audio):
    sounds_played = []
    for _ in range(3):
        assert audio.play("enemy_die") is True
        sounds_played.append(audio.last_channel.get_sound())
        audio.update(0.041)
    assert all(a is not b for a, b in zip(sounds_played, sounds_played[1:]))
    assert all(s in audio.variants["enemy_die"] for s in sounds_played)
    assert audio._active("enemy_die") == 3                 # öll tilbrigðin telja á enemy_die
    assert audio.play("enemy_die") is False
    assert audio.dropped["enemy_die"] == {"max_same": 1}
    assert audio.counts["enemy_die"] == 3 and audio.requests["enemy_die"] == 4


def test_variant_volume_is_not_random(audio):
    for _ in range(6):
        assert audio.play("hit") is True
        assert audio.last_channel.get_volume() == pytest.approx(0.5 * 0.8, abs=0.02)
        audio.update(0.05)


def test_null_mode_has_no_variants():
    a = AudioManager(enabled=False)
    assert a.load_all() == 0 and a.variants == {}
    assert a.play("swing") is False
