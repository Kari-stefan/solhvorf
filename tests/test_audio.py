"""M9-1: Synth, uppskriftirnar og AudioManager (kafli 17 og 27)."""

import time
from array import array

import pygame
import pytest

from solhvorf.audio import sounds
from solhvorf.audio.audio import EVENT_SOUNDS, AudioManager
from solhvorf.audio.synth import Synth
from solhvorf.config import AUDIO, MUSIC_LOOP_S
from solhvorf.core.events import EventBus

SR = AUDIO["sample_rate"]
CLIP = AUDIO["clip"]
FRAME = 1 / 60

SOUNDS_17 = ["ui_move", "ui_select", "ui_back", "swing", "hit", "crit", "throw", "enemy_die",
             "player_hurt", "dash", "flare", "ignite", "snuff", "oil", "silver", "low_oil",
             "steal", "shadow", "telegraph", "rune", "door_lock", "room_clear", "explosion",
             "petrify", "boss_intro", "boss_phase", "boss_die", "victory", "game_over"]
LOOPS_17 = ["drone_hraun", "drone_is", "drone_hellir", "boss_layer"]


def zero_crossings(samples):
    n = 0
    for a, b in zip(samples, samples[1:]):
        if (a < 0 <= b) or (a >= 0 > b):
            n += 1
    return n


def energy(samples):
    return sum(v * v for v in samples) / max(1, len(samples))


# ── Synth ─────────────────────────────────────────
@pytest.mark.parametrize("kind", ["sine", "square", "saw", "triangle", "noise"])
@pytest.mark.parametrize("seconds", [0.04, 0.1, 0.37, 1.0])
def test_synth_length_and_range(kind, seconds):
    s = Synth().wave(kind, 440, 220, seconds=seconds, volume=0.6)
    assert len(s) == int(SR * seconds)
    assert all(-0.6 - 1e-9 <= v <= 0.6 + 1e-9 for v in s)


def test_synth_sine_440_has_880_zero_crossings():
    s = Synth().wave("sine", 440, seconds=1.0, attack_ms=0, decay=False)
    assert abs(zero_crossings(s) - 880) <= 2


def test_synth_sweep_has_more_crossings_in_second_half():
    s = Synth().wave("sine", 220, 880, seconds=1.0, attack_ms=0, decay=False)
    half = len(s) // 2
    assert zero_crossings(s[half:]) > zero_crossings(s[:half]) * 1.5


def test_synth_square_two_values_without_envelope():
    s = Synth().wave("square", 660, seconds=0.2, volume=0.5, attack_ms=0, decay=False)
    assert set(s) == {0.5, -0.5}


def test_synth_attack_and_decay_start_and_end_near_zero():
    for kind in ("square", "saw", "triangle", "noise"):
        s = Synth().wave(kind, 330, seconds=0.2)
        assert abs(s[0]) < 1e-9
        assert abs(s[-1]) < 1e-3
        assert max(abs(v) for v in s) > 0.5


def test_synth_noise_is_repeatable():
    a = Synth().wave("noise", seconds=0.3)
    b = Synth().wave("noise", seconds=0.3)
    assert a == b
    assert a != Synth(seed=99).wave("noise", seconds=0.3)


def test_synth_lowpass_cuts_high_keeps_low():
    syn = Synth()
    high = syn.wave("sine", 4000, seconds=0.5, attack_ms=0, decay=False)
    low = syn.wave("sine", 50, seconds=0.5, attack_ms=0, decay=False)
    hf = syn.lowpass(high, 200)
    lf = syn.lowpass(low, 200)
    assert energy(hf) < energy(high) * 0.05
    assert energy(lf) > energy(low) * 0.8


def test_synth_highpass_and_bandpass():
    syn = Synth()
    low = syn.wave("sine", 50, seconds=0.5, attack_ms=0, decay=False)
    assert energy(syn.highpass(low, 2000)) < energy(low) * 0.05
    assert len(syn.bandpass(low, 1800, 600)) == len(low)
    assert len(syn.lowpass(low, 1200, 200)) == len(low)


def test_synth_mix_returns_clipped_int16_array():
    syn = Synth()
    a = syn.wave("square", 220, seconds=0.1, attack_ms=0, decay=False)
    out = syn.mix([a, (0.02, a), a], volume=1.0)
    assert isinstance(out, array) and out.typecode == "h"
    assert len(out) == int(SR * 0.02) + len(a)
    assert max(out) == CLIP and min(out) == -CLIP
    assert all(-CLIP <= v <= CLIP for v in out)


# ── sounds.py ─────────────────────────────────────
@pytest.fixture(scope="module")
def built():
    return sounds.build_all()


def test_sound_ids_are_exactly_chapter_17():
    assert list(sounds.SOUND_IDS) == SOUNDS_17
    assert list(sounds.LOOP_IDS) == LOOPS_17
    assert set(sounds.RECIPES) == set(SOUNDS_17) | set(LOOPS_17)
    assert sounds.DRONES == {1: "drone_hraun", 2: "drone_is", 3: "drone_hellir"}


@pytest.mark.parametrize("sid", SOUNDS_17 + LOOPS_17)
def test_every_sound_valid(built, sid):
    s = built[sid]
    assert isinstance(s, array) and s.typecode == "h"
    assert len(s) == int(22050 * sounds.duration_s(sid))
    assert all(-CLIP <= v <= CLIP for v in s)
    assert max(abs(v) for v in s) > 1000


@pytest.mark.parametrize("sid,seconds", [
    ("ui_move", 0.04), ("hit", 0.06), ("crit", 0.08), ("flare", 0.4), ("ignite", 0.25),
    ("silver", 0.14), ("low_oil", 0.24), ("telegraph", 0.18), ("door_lock", 0.15),
    ("room_clear", 0.24), ("explosion", 0.4), ("petrify", 0.8), ("boss_intro", 2.1),
    ("boss_die", 1.5), ("victory", 2.0), ("game_over", 1.2), ("shadow", 1.5),
])
def test_sound_durations(sid, seconds):
    assert sounds.duration_s(sid) == pytest.approx(seconds)


def test_sound_lengths_in_samples(built):
    assert len(built["ui_move"]) == 882
    assert len(built["shadow"]) == 33075
    for sid in LOOPS_17:
        assert len(built[sid]) == 176400 == int(SR * MUSIC_LOOP_S)


def test_two_builds_give_same_samples(built):
    sounds.clear_cache()
    for sid in ("hit", "swing", "drone_hraun", "boss_layer"):
        assert sounds.build(sid) == built[sid]
    # Óháð röð: hljóð búið til fyrst eða síðast er eins.
    sounds.clear_cache()
    first = sounds.build("snuff")
    sounds.clear_cache()
    sounds.build("dash")
    sounds.build("swing")
    sounds._cache.pop("snuff", None)
    assert sounds.build("snuff") == first


def test_cache_returns_same_object():
    a = sounds.build("oil")
    assert sounds.build("oil") is a


@pytest.mark.parametrize("sid", ["drone_hraun", "drone_is", "drone_hellir"])
def test_loop_seams_are_small(built, sid):
    s = built[sid]
    peak = max(abs(v) for v in s)
    assert abs(s[0] - s[-1]) < 0.05 * peak


def test_louder_vol_gives_higher_peak(built):
    def peak(sid):
        return max(abs(v) for v in built[sid])
    assert peak("boss_die") > peak("ui_move")
    assert peak("petrify") > peak("telegraph")


def test_build_all_under_3_seconds():
    best = None
    for _ in range(3):
        sounds.clear_cache()
        t = time.perf_counter()
        out = sounds.build_all()
        dt = time.perf_counter() - t
        best = dt if best is None else min(best, dt)
        assert len(out) == 33
    assert best < 3.0


def test_build_all_progress_callback():
    seen = []
    sounds.build_all(progress=lambda i, n, sid: seen.append((i, n, sid)))
    assert len(seen) == 33 and seen[-1][0] == seen[-1][1] == 33


# ── AudioManager: null-hamur ──────────────────────
def _exercise(audio):
    assert audio.play("hit") is False
    audio.set_music("drone_hraun")
    audio.set_music(None)
    audio.set_boss_layer(True, 3200)
    audio.set_boss_layer(False, 1000)
    audio.update(0.016)
    audio.apply_settings({"master_volume": 0.3, "muted": True})
    audio.load_all()
    audio.stop()
    assert audio.play("hit") is False


def test_null_mode_never_raises():
    audio = AudioManager(enabled=False)
    assert audio.enabled is False
    assert audio.init() is False
    _exercise(audio)
    assert audio.sounds == {} and audio.counts == {}


def test_null_mode_when_mixer_init_fails(monkeypatch):
    def boom(*a, **k):
        raise pygame.error("ekkert hljóðkort")
    monkeypatch.setattr(pygame.mixer, "get_init", lambda: None)
    monkeypatch.setattr(pygame.mixer, "quit", lambda: None)
    monkeypatch.setattr(pygame.mixer, "init", boom)
    audio = AudioManager(events=EventBus(), enabled=True)
    assert audio.init() is False
    assert audio.enabled is False
    _exercise(audio)


def test_null_mode_when_sound_fails(monkeypatch):
    audio = AudioManager(enabled=True)
    assert audio.init() is True

    def boom(*a, **k):
        raise pygame.error("Sound bilaði")
    monkeypatch.setattr(pygame.mixer, "Sound", boom)
    assert audio.load_all() == 0
    assert audio.enabled is False
    _exercise(audio)


# ── AudioManager: virkur (dummy-rekill) ───────────
@pytest.fixture
def audio():
    a = AudioManager(events=EventBus(), settings={"master_volume": 0.8, "sfx_volume": 0.5,
                                                  "music_volume": 0.6, "muted": False})
    assert a.init() is True
    assert a.load_all() == 33
    yield a
    a.stop()


def test_init_sets_mixer_format(audio):
    assert pygame.mixer.get_init() == (22050, -16, 1)
    assert pygame.mixer.get_num_channels() == 16
    assert len(audio.sounds) == 33


def test_play_counts_and_unknown(audio):
    assert audio.play("hit") is True
    assert audio.counts["hit"] == 1
    assert audio.play("nope") is False
    assert audio.play("drone_hraun") is False       # lykkjur eru ekki brellur


def test_retrigger_40ms(audio):
    assert audio.play("hit") is True
    assert audio.play("hit") is False
    audio.update(0.02)
    assert audio.play("hit") is False
    audio.update(0.02)                               # 40 ms liðnar
    assert audio.play("hit") is True
    assert audio.counts["hit"] == 2


def test_max_three_same_sound(audio):
    for _ in range(3):
        assert audio.play("shadow") is True
        audio.update(0.05)
    assert audio.play("shadow") is False
    assert audio.play("rune") is True               # annað hljóð má enn
    assert audio.counts["shadow"] == 3


def test_sfx_channel_volume(audio):
    assert audio.play("swing")
    ch = audio.last_channel
    assert ch.get_volume() == pytest.approx(0.5 * 0.8, abs=0.02)
    audio.apply_settings({"master_volume": 0.25})
    assert ch.get_volume() == pytest.approx(0.5 * 0.25, abs=0.02)


def test_muted_blocks_sfx_and_silences_music(audio):
    audio.set_music("drone_hraun")
    for _ in range(40):
        audio.update(FRAME)
    music = pygame.mixer.Channel(0)
    assert music.get_volume() == pytest.approx(0.6 * 0.8, abs=0.02)
    audio.apply_settings({"muted": True})
    assert audio.play("hit") is False
    assert music.get_volume() == pytest.approx(0.0, abs=0.01)
    assert music.get_busy()                           # lykkjan heldur áfram
    audio.apply_settings({"muted": False})
    assert music.get_volume() == pytest.approx(0.6 * 0.8, abs=0.02)
    assert audio.play("hit") is True


def test_set_music_and_crossfade(audio):
    ch = pygame.mixer.Channel(0)
    audio.set_music("drone_hraun")
    assert audio.music == "drone_hraun"
    assert ch.get_busy() and ch.get_sound() is audio.sounds["drone_hraun"]
    for _ in range(60):
        audio.update(FRAME)
    audio.set_music("drone_hraun")                    # sama lykkja: ekkert gerist
    assert ch.get_sound() is audio.sounds["drone_hraun"]
    audio.set_music("drone_is")
    assert audio.music == "drone_is"
    for _ in range(15):                               # 250 ms: gamla dofnar
        audio.update(FRAME)
    assert ch.get_sound() is audio.sounds["drone_hraun"]
    assert 0.0 < ch.get_volume() < 0.6 * 0.8
    for _ in range(45):                               # alls 1000 ms
        audio.update(FRAME)
    assert ch.get_sound() is audio.sounds["drone_is"]
    assert ch.get_volume() == pytest.approx(0.6 * 0.8, abs=0.02)


def test_set_music_none_fades_to_silence(audio):
    ch = pygame.mixer.Channel(0)
    audio.set_music("drone_hellir")
    for _ in range(40):
        audio.update(FRAME)
    audio.set_music(None)
    assert audio.music is None
    for _ in range(40):
        audio.update(FRAME)
    assert not ch.get_busy()


def test_boss_layer_fades_in_over_intro(audio):
    ch = pygame.mixer.Channel(1)
    full = 0.6 * 0.8
    audio.set_boss_layer(True, 3200)
    assert ch.get_busy() and ch.get_sound() is audio.sounds["boss_layer"]
    for _ in range(96):                               # 1600 ms
        audio.update(FRAME)
    assert ch.get_volume() == pytest.approx(full / 2, abs=0.03)
    for _ in range(96):                               # 3200 ms
        audio.update(FRAME)
    assert ch.get_volume() == pytest.approx(full, abs=0.02)
    audio.set_boss_layer(False, 1000)
    for _ in range(61):
        audio.update(FRAME)
    assert not ch.get_busy()


def test_settings_change_music_volume_immediately(audio):
    audio.set_music("drone_is")
    for _ in range(40):
        audio.update(FRAME)
    ch = pygame.mixer.Channel(0)
    audio.apply_settings({"music_volume": 0.3})
    assert ch.get_volume() == pytest.approx(0.3 * 0.8, abs=0.02)


def test_stop_silences_everything(audio):
    audio.set_music("drone_hraun")
    audio.set_boss_layer(True, 0)
    audio.play("shadow")
    audio.stop()
    assert not pygame.mixer.get_busy()
    assert audio.music is None


# ── Atburðir ──────────────────────────────────────
def _event_data(cond):
    data = {}
    if cond is not None:
        data[cond[0]] = cond[1]
    return data


@pytest.mark.parametrize("event,cond,sound_id", EVENT_SOUNDS)
def test_event_sounds(audio, event, cond, sound_id):
    bus = audio.events
    data = _event_data(cond)
    if event == "boss_started":
        data["boss_id"] = "natttroll"
    bus.emit(event, **data)
    bus.flush()
    assert audio.counts.get(sound_id, 0) == 1
    assert sum(audio.counts.values()) == 1


def test_event_filters_do_not_match_other_values(audio):
    bus = audio.events
    bus.emit("attack_used", slot="lmb")
    bus.emit("brazier_changed", lit=True)
    bus.emit("pickup_taken", kind="heart")
    bus.flush()
    assert sum(audio.counts.values()) == 0


def test_floor_entered_sets_drone(audio):
    bus = audio.events
    bus.emit("floor_entered", biome=2)
    bus.flush()
    assert audio.music == "drone_is"
    bus.emit("floor_entered", biome="hellir")         # RunState sendir id biome
    bus.flush()
    assert audio.music == "drone_hellir"


def test_run_ended_victory_and_music_fades(audio):
    bus = audio.events
    bus.emit("floor_entered", biome=1)
    bus.flush()
    for _ in range(40):
        audio.update(FRAME)
    bus.emit("run_ended", result="victory")
    bus.flush()
    assert audio.counts.get("victory") == 1
    assert audio.music is None
    for _ in range(61):
        audio.update(FRAME)
    assert not pygame.mixer.Channel(0).get_busy()


def test_run_ended_death_plays_game_over(audio):
    audio.events.emit("run_ended", result="death")
    audio.events.flush()
    assert audio.counts.get("game_over") == 1


def test_oil_low_plays_low_oil(audio):
    audio.events.emit("oil_low")
    audio.events.flush()
    assert audio.counts == {"low_oil": 1}


def test_boss_started_fades_in_boss_layer_and_defeat_fades_out(audio):
    bus = audio.events
    bus.emit("boss_started", boss_id="natttroll", max_hp=100)
    bus.flush()
    ch = pygame.mixer.Channel(1)
    assert ch.get_busy()
    for _ in range(int(3200 / 1000 * 60) + 1):
        audio.update(FRAME)
    assert ch.get_volume() == pytest.approx(0.6 * 0.8, abs=0.02)
    bus.emit("boss_defeated", boss_id="natttroll")
    bus.flush()
    for _ in range(61):
        audio.update(FRAME)
    assert not ch.get_busy()
