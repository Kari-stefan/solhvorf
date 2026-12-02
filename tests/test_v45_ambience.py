"""v3 · V45: umhverfishljóð (fjórar lykkjur; amb_eldur skorið, snarkið á rás 8), klukka Djáknans, ducking og fókus-fade.

Prófin keyra AudioManager í steríó (AUDIO["channels"] = 2 með monkeypatch) og hlaða aðeins
hljóðin sem þau þurfa; smíði tónlistar er stöðvuð (MusicPlayer._build) svo prófin mæli
ekki tíma smíðarinnar. Í lokin fær mixerinn aftur sniðið sem config segir.
"""

import math

import pytest
import pygame
from pygame.math import Vector2

from solhvorf import config, strings
from solhvorf.audio import analysis, music, music_instruments as mi, policy, sounds
from solhvorf.audio.audio import AudioManager, mixer_format
from solhvorf.config import AUDIO, MUSIC_LOOP_S
from solhvorf.content.packs import v45_umhverfi as pack
from solhvorf.core.events import EventBus

SR = AUDIO["sample_rate"]
FRAME = 1 / 60
SETTINGS = {"master_volume": 0.8, "sfx_volume": 1.0, "music_volume": 0.6, "muted": False}
CONFIG_FORMAT = mixer_format()
AMB_IDS = ("amb_hraun", "amb_is", "amb_hellir", "amb_badstofa")
LOAD = AMB_IDS + ("drone_hraun", "drone_is", "drone_hellir", "boss_layer", "heartbeat",
                  "player_hurt", "sting_boss_natttroll", "hit", "kirkjuklukka", "swing")


def _restore_mixer():
    pygame.mixer.quit()
    pygame.mixer.init(CONFIG_FORMAT[0], CONFIG_FORMAT[1], CONFIG_FORMAT[2], AUDIO["buffer"],
                      allowedchanges=0)


@pytest.fixture
def amb(monkeypatch):
    monkeypatch.setitem(AUDIO, "channels", 2)
    a = AudioManager(events=EventBus(), settings=dict(SETTINGS))
    assert a.init() is True
    pygame.mixer.stop()
    monkeypatch.setattr(a.player, "_build", lambda dt: 0.0)    # engin smíði tónlistar
    for sid in LOAD:
        assert a.load(sid, sounds.build(sid))
    yield a
    a.stop()
    _restore_mixer()


def _frames(a, seconds):
    for _ in range(int(round(seconds / FRAME))):
        a.update(FRAME)


def _vol(ch_id):
    return pygame.mixer.Channel(ch_id).get_volume()


def _db(a, b):
    return 20.0 * math.log10(a / b)


def _floor(a, biome):
    a.events.emit("floor_entered", biome=biome)
    a.events.flush()


# ── Lykkjurnar fjórar og klukkan ────────────────────
def test_ids_and_order():
    assert pack.LOOP_ORDER == AMB_IDS
    i = sounds.LOOP_IDS.index("amb_hraun")
    assert tuple(sounds.LOOP_IDS[i:i + 4]) == AMB_IDS
    assert "amb_eldur" not in sounds.ALL_IDS                   # skurður V45
    assert all(sounds.is_loop(s) for s in AMB_IDS)
    assert "kirkjuklukka" in sounds.SOUND_IDS and not sounds.is_loop("kirkjuklukka")
    assert policy.AMB_BY_BIOME == {1: "amb_hraun", 2: "amb_is", 3: "amb_hellir"}
    assert (policy.AMB_HUB, policy.FIRE_ID) == ("amb_badstofa", "amb_badstofa")


@pytest.fixture(scope="module")
def metrics():
    return analysis.measure_all()


@pytest.mark.parametrize("sid", AMB_IDS)
def test_loops_seamless_and_in_class(metrics, sid):
    s = sounds.build(sid)
    assert len(s) == int(SR * MUSIC_LOOP_S) == 176400
    peak = max(abs(v) for v in s)
    assert abs(s[0] - s[-1]) < 0.05 * peak                   # samskeyti < 5% af toppi
    assert music.seam_jump(s) < music.SEAM_MAX
    assert analysis.checks(sid, metrics) == []
    assert analysis.class_of(sid) is None                     # lykkjur hafa engan flokk
    diff = metrics[sid]["dba50"] - analysis.CLASSES["umhverfi"]
    assert abs(diff) <= analysis.CLASS_TOL_DB, (sid, round(diff, 2))
    # 10 dB undir brellum: umhverfi = tid − 10
    assert analysis.CLASSES["umhverfi"] == analysis.CLASSES["tid"] - 10


def test_loops_are_deterministic():
    for sid in AMB_IDS:
        first = sounds.build(sid)
        sounds._cache.pop(sid, None)
        assert sounds.build(sid) == first


def test_bell_sound(metrics):
    s = sounds.build("kirkjuklukka")
    assert len(s) == int(SR * 1.6)
    assert analysis.class_of("kirkjuklukka") == "storir"
    assert analysis.checks("kirkjuklukka", metrics) == []
    assert policy.priority_of("kirkjuklukka") == 3


def test_snark_numbers_match_music_instruments():
    assert pack.SNARK_SEED == mi.SNARK_SEED
    assert pack.SNARK_RATE_HZ == mi.SNARK_RATE_HZ
    assert pack.SNARK_CLICK_S == mi.SNARK_CLICK_S and pack.SNARK_AMP == mi.SNARK_AMP
    assert pack.SNARK_TAU_MS == pytest.approx(mi.SNARK_TAU_S * 1000)
    clicks = pack.snark_clicks(MUSIC_LOOP_S)
    assert 30 <= len(clicks) <= 70                            # ≈ 6 á sekúndu
    assert all(t + s < MUSIC_LOOP_S for t, s, _a in clicks)


# ── Rás 6: lykkja svæðisins ───────────────────────
def test_floor_entered_picks_area_loop(amb):
    ch = pygame.mixer.Channel(policy.AMBIENT_CHANNEL)
    for biome, sid in ((1, "amb_hraun"), (2, "amb_is"), (3, "amb_hellir")):
        _floor(amb, biome)
        _frames(amb, 1.6)
        assert amb.ambient_on() == sid
        assert ch.get_busy() and ch.get_sound() is amb.sounds[sid], (biome, sid)
        assert _vol(policy.AMBIENT_CHANNEL) == pytest.approx(0.8, abs=0.02)   # sfx × master
    assert "amb_hraun" not in amb.requests and "amb_hraun" not in amb.counts


def test_switch_takes_one_and_a_half_seconds(amb):
    _floor(amb, 1)
    _frames(amb, 0.5)
    assert not pygame.mixer.Channel(policy.AMBIENT_CHANNEL).get_busy()    # þögn fyrst
    _frames(amb, 1.1)
    assert _vol(policy.AMBIENT_CHANNEL) == pytest.approx(0.8, abs=0.02)
    _floor(amb, 2)
    _frames(amb, 0.375)                                       # sú gamla hálfdofnuð
    assert 0.2 < _vol(policy.AMBIENT_CHANNEL) < 0.6
    _frames(amb, 1.2)
    assert pygame.mixer.Channel(policy.AMBIENT_CHANNEL).get_sound() is amb.sounds["amb_is"]
    assert _vol(policy.AMBIENT_CHANNEL) == pytest.approx(0.8, abs=0.02)


def test_hub_and_main_menu(amb):
    ch = pygame.mixer.Channel(policy.AMBIENT_CHANNEL)
    amb.set_track("badstofa")
    _frames(amb, 1.6)
    assert ch.get_sound() is amb.sounds["amb_badstofa"]
    amb.set_track("valmynd")                                  # aðalvalmynd: þögn
    _frames(amb, 1.0)
    assert amb.ambient_on() is None and not ch.get_busy()


# ── Rás 8: logandi eldstæði ───────────────────────
def test_fire_distance(amb):
    amb.set_fire_distance(30.0)
    _frames(amb, 0.3)
    v30 = _vol(policy.FIRE_CHANNEL)
    assert v30 > 0 and v30 == pytest.approx(0.8 * (1 - 30 / 120), abs=0.02)
    assert pygame.mixer.Channel(policy.FIRE_CHANNEL).get_sound() is amb.sounds["amb_badstofa"]
    amb.set_fire_distance(130.0)
    amb.update(FRAME)
    assert _vol(policy.FIRE_CHANNEL) == 0.0
    amb.set_fire_distance(0.0)
    amb.update(FRAME)
    assert _vol(policy.FIRE_CHANNEL) == pytest.approx(0.8, abs=0.02)
    # samtímis lykkju svæðisins
    _floor(amb, 1)
    _frames(amb, 1.6)
    assert pygame.mixer.Channel(policy.AMBIENT_CHANNEL).get_busy()
    assert pygame.mixer.Channel(policy.FIRE_CHANNEL).get_busy()
    amb.set_fire_distance(None)
    _frames(amb, 0.3)
    assert not pygame.mixer.Channel(policy.FIRE_CHANNEL).get_busy()
    assert policy.fire_gain(None) == 0.0 and policy.fire_gain(200) == 0.0


# ── Ducking ───────────────────────────────────────
def _steady(amb):
    _floor(amb, 1)                         # drone_hraun á rás 0, amb_hraun á rás 6
    _frames(amb, 2.0)
    v0, v6 = _vol(0), _vol(policy.AMBIENT_CHANNEL)
    assert v0 > 0.3 and v6 > 0.5
    return v0, v6


def test_player_hurt_ducks_music_and_ambience(amb):
    v0, v6 = _steady(amb)
    amb.set_loop(policy.HEART_CHANNEL, "heartbeat", 0.0)
    _frames(amb, 0.1)
    v7 = _vol(policy.HEART_CHANNEL)
    assert amb.play("player_hurt") is True
    length = sounds.duration_s("player_hurt")                 # 0,26 s
    assert length == pytest.approx(0.26)
    t = 0.0
    while t < length + 0.3 - 0.02:
        amb.update(FRAME)
        t += FRAME
        if t >= 0.06:                                         # eftir 50 ms rampinn
            assert _db(_vol(0), v0) == pytest.approx(-6.0, abs=0.5), t
            assert _db(_vol(policy.AMBIENT_CHANNEL), v6) == pytest.approx(-6.0, abs=0.5), t
            assert _vol(policy.HEART_CHANNEL) == pytest.approx(v7, abs=0.01)   # rás 7 ekki
    while t < length + 0.3 + 0.1:
        amb.update(FRAME)
        t += FRAME
    assert _vol(0) == pytest.approx(v0, abs=0.01)
    assert _vol(policy.AMBIENT_CHANNEL) == pytest.approx(v6, abs=0.01)


def test_boss_sting_does_not_duck(amb):
    v0, v6 = _steady(amb)
    assert amb.play("sting_boss_natttroll") is True
    for _ in range(20):
        amb.update(FRAME)
        assert _vol(0) == pytest.approx(v0, abs=0.01)
        assert _vol(policy.AMBIENT_CHANNEL) == pytest.approx(v6, abs=0.01)
    assert "sting_boss_natttroll" not in policy.DUCK_IDS
    assert {"player_hurt", "lamp_out", "boss_phase", "sting_sigur"} <= policy.DUCK_IDS


def test_pause_menu_lowers_ambience(amb):
    _v0, v6 = _steady(amb)
    amb.duck_pause(True)
    assert _vol(policy.AMBIENT_CHANNEL) == pytest.approx(v6 * music.PAUSE_GAIN, abs=0.01)
    amb.duck_pause(False)
    assert _vol(policy.AMBIENT_CHANNEL) == pytest.approx(v6, abs=0.01)


# ── Fókus ─────────────────────────────────────────
def test_focus_lost_fades_everything_then_pauses(amb, monkeypatch):
    calls = []
    real_pause, real_unpause = pygame.mixer.pause, pygame.mixer.unpause
    monkeypatch.setattr(pygame.mixer, "pause", lambda: (calls.append("pause"), real_pause()))
    monkeypatch.setattr(pygame.mixer, "unpause",
                        lambda: (calls.append("unpause"), real_unpause()))
    v0, v6 = _steady(amb)
    amb.set_fire_distance(0.0)
    _frames(amb, 0.3)
    assert amb.play("kirkjuklukka") is True          # 1,6 s: hljómar enn eftir 200 ms
    sfx = amb.last_channel.id
    amb.pause()                                       # Game._on_focus_lost (mute_unfocused)
    assert calls == []
    _frames(amb, 0.1)
    assert 0.0 < _vol(0) < v0 and calls == []
    assert amb.play("swing") is False                 # ekkert nýtt meðan pása gildir
    _frames(amb, 0.12)                                # 200 ms liðnar
    assert calls == ["pause"]
    for ch in (0, policy.AMBIENT_CHANNEL, policy.FIRE_CHANNEL, sfx):
        assert _vol(ch) == 0.0, ch
    amb.resume()
    assert calls == ["pause", "unpause"]
    _frames(amb, 0.25)
    assert _vol(0) == pytest.approx(v0, abs=0.01)
    assert _vol(policy.AMBIENT_CHANNEL) == pytest.approx(v6, abs=0.01)


# ── Klukka Djáknans ───────────────────────────────
def test_bell_rung_plays_kirkjuklukka(amb):
    calls = []
    real = amb.play

    def play(sound_id):
        calls.append(sound_id)
        return real(sound_id)

    amb.play = play
    amb.set_listener((320.0, 180.0), (320.0, 180.0))
    amb.events.emit("bell_rung", boss_id="djakni", pos=Vector2(100, 180), phase=1)
    amb.events.flush()
    assert calls == ["kirkjuklukka"]                  # nákvæmlega eitt hljóð
    assert amb.counts == {"kirkjuklukka": 1}
    l, r = amb.channel_pan(amb.last_channel)
    assert l > r                                      # Djákninn vinstra megin


# ── Minni og stilling ─────────────────────────────
def test_audio_memory_under_40_mb(monkeypatch):
    """Hljóð alls í steríó: brellur, lykkjur og tilbrigði í mixer + tónlist í minni
    (mest MAX_LOADED_BYTES af mono-sýnum, × 2 rásir) ≤ 40 MB."""
    monkeypatch.setitem(AUDIO, "channels", 2)
    a = AudioManager(events=EventBus(), settings=dict(SETTINGS))
    try:
        assert a.init() is True
        assert a.load_all() == len(sounds.ALL_IDS)
        snds = list(a.sounds.values())
        for group in a.variants.values():
            snds += group
        for group in a._step_sets.values():
            snds += group
        seen, total = set(), 0
        for s in snds:
            if id(s) in seen:
                continue
            seen.add(id(s))
            total += 2 * 2 * int(round(s.get_length() * SR))     # 16 bita × 2 rásir
        assert len(a.sounds["hit"].get_raw()) == 2 * 2 * len(sounds.build("hit"))
        total += 2 * music.MAX_LOADED_BYTES
        assert total <= 40 * 1024 * 1024, total / 1e6
    finally:
        a.stop()
        _restore_mixer()


def test_mono_setting_registered():
    from solhvorf.meta.save import default_save
    assert default_save()["settings"]["mono"] is False
    row = config.SETTINGS_ROWS_EXTRA["mono"]
    assert row == {"tab": "adgengi", "kind": "toggle", "label": "Einóma"}
    assert strings.SETTINGS["mono"] == "Einóma"
    assert AudioManager().settings["mono"] is False
