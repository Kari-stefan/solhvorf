"""v3 · V45: staðsett hljóð (B8) — play_at, hlustandinn, pan, mono og steríó-mixer.

Prófin setja AUDIO["channels"] = 2 sjálf (monkeypatch) þar sem steríó þarf, svo þau
standast bæði fyrir og eftir að config.py fer í steríó (kóðabútur V45). Í lokin fær
mixerinn aftur sniðið sem config segir.

`test_telegraph_of_unlit_enemy_left_pans_left` þarf kóðabúta V45 í
`entities/enemies/base.py` (emit_telegraph sendir pos) og `states/run.py`
(audio.set_listener í hverjum ramma).
"""

import pytest
import pygame
from pygame.math import Vector2

from solhvorf.audio import policy, sounds
from solhvorf.audio.audio import AudioManager, RESERVED_CHANNELS, mixer_format
from solhvorf.config import AUDIO, FIXED_DT, WORLD
from solhvorf.core.events import EventBus

FRAME = 1 / 60
SETTINGS = {"master_volume": 0.8, "sfx_volume": 0.5, "music_volume": 0.6, "muted": False}
SV = 0.5 * 0.8
TOL = 0.02
CONFIG_FORMAT = mixer_format()          # snið config.py (fyrir monkeypatch)
LISTENER = (320.0, 180.0)               # Sunna á miðjum skjá; miðja myndavélar sú sama
LOAD = ("telegraph", "hit", "swing", "ui_move", "crit", "throw", "player_hurt",
        "v_skuggabaldur", "heartbeat", "tg_spirit")


def _restore_mixer():
    pygame.mixer.quit()
    pygame.mixer.init(CONFIG_FORMAT[0], CONFIG_FORMAT[1], CONFIG_FORMAT[2], AUDIO["buffer"],
                      allowedchanges=0)


def _manager(settings=None):
    a = AudioManager(events=EventBus(), settings=dict(SETTINGS, **(settings or {})))
    assert a.init() is True
    pygame.mixer.stop()
    for sid in LOAD:
        assert a.load(sid, sounds.build(sid))
    a.set_listener(LISTENER, LISTENER)
    return a


@pytest.fixture
def stereo(monkeypatch):
    monkeypatch.setitem(AUDIO, "channels", 2)
    a = _manager()
    assert pygame.mixer.get_init()[2] == 2
    yield a
    a.stop()
    _restore_mixer()


@pytest.fixture
def mono_mixer(monkeypatch):
    monkeypatch.setitem(AUDIO, "channels", 1)
    a = _manager()
    assert pygame.mixer.get_init()[2] == 1
    yield a
    a.stop()
    _restore_mixer()


def _play_at(a, sid, pos):
    a.update(0.2)                                    # retrigger og hreinsun
    assert a.play_at(sid, pos) is True
    return a.channel_pan(a.last_channel)


def _expected(pos):
    dx, dy = pos[0] - LISTENER[0], pos[1] - LISTENER[1]
    d = (dx * dx + dy * dy) ** 0.5
    if d <= 160:
        g = 1.0
    elif d >= 480:
        g = 0.35
    else:
        g = 1.0 - 0.65 * (d - 160) / 320
    p = max(-0.8, min(0.8, dx / 320))
    return g * min(1.0, 1.0 - p), g * min(1.0, 1.0 + p)


# ── Lögmálið ──────────────────────────────────────
def test_policy_numbers():
    assert (policy.PAN_WIDTH_PX, policy.PAN_MAX) == (320.0, 0.8)
    assert (policy.NEAR_PX, policy.FAR_PX, policy.FAR_GAIN) == (160.0, 480.0, 0.35)
    assert policy.distance_gain(0) == 1.0 and policy.distance_gain(160) == 1.0
    assert policy.distance_gain(480) == pytest.approx(0.35)
    assert policy.distance_gain(2000) == pytest.approx(0.35)
    assert policy.distance_gain(320) == pytest.approx(0.675)
    assert policy.pan_of(0, 320) == -0.8 and policy.pan_of(640, 320) == 0.8
    assert policy.pan_of(480, 320) == pytest.approx(0.5)
    # (1,0; 0,2) við fullt pan: hlutfallið 0,20 (tools/v3/stereo_test.txt)
    l, r = policy.stereo_gains((0, 180), (0, 180), (320, 180))
    assert (l, r) == (pytest.approx(1.0), pytest.approx(0.2))
    assert policy.stereo_gains((0, 180), (0, 180), (320, 180), mono=True) == (1.0, 1.0)


@pytest.mark.parametrize("name,pos", [
    ("vinstri brún", (0.0, 180.0)),
    ("hægri brún", (640.0, 180.0)),
    ("miðja", (320.0, 180.0)),
    ("480 px frá Sunnu", (320.0, 660.0)),
])
def test_left_right_for_four_positions(stereo, name, pos):
    want = _expected(pos)
    got = _play_at(stereo, "hit", pos)
    assert got == (pytest.approx(want[0], abs=TOL), pytest.approx(want[1], abs=TOL)), name
    if name == "vinstri brún":
        assert got[0] > got[1] and got[1] == pytest.approx(0.2 * got[0], abs=TOL)
    if name == "hægri brún":
        assert got[1] > got[0]
    if name == "miðja":
        assert got == (1.0, 1.0)
    if name == "480 px frá Sunnu":
        assert got == (pytest.approx(0.35, abs=TOL), pytest.approx(0.35, abs=TOL))


def test_mono_setting_gives_equal_left_and_right(stereo):
    stereo.apply_settings({"mono": True})
    assert stereo.settings["mono"] is True
    for pos in ((0.0, 180.0), (640.0, 180.0), (320.0, 660.0)):
        l, r = _play_at(stereo, "hit", pos)
        assert l == r
        assert l == pytest.approx(_expected((LISTENER[0], LISTENER[1] + abs(
            Vector2(pos).distance_to(LISTENER))))[0], abs=TOL)
    # mono-rásin fær eitt gildi: get_volume() = sfx × master × fjarlægð
    assert stereo.last_channel.get_volume() == pytest.approx(SV * 0.35, abs=TOL)


def test_mono_mixer_never_pans(mono_mixer):
    l, r = _play_at(mono_mixer, "hit", (0.0, 180.0))
    assert l == r == pytest.approx(policy.distance_gain(320), abs=TOL)
    assert mono_mixer.last_channel.get_volume() == pytest.approx(SV * l, abs=TOL)


def test_play_without_pos_keeps_one_volume(stereo):
    stereo.update(0.2)
    assert stereo.play("swing") is True
    ch = stereo.last_channel
    assert stereo.channel_pan(ch) is None
    assert ch.get_volume() == pytest.approx(SV, abs=TOL)
    stereo.update(FRAME)
    assert ch.get_volume() == pytest.approx(SV, abs=TOL)
    # sama rás endurnýtt án pos: pan fer af henni
    _play_at(stereo, "hit", (0.0, 180.0))
    panned = stereo.last_channel
    pygame.mixer.stop()
    stereo.update(0.2)
    assert stereo.play("crit") is True
    if stereo.last_channel.id == panned.id:
        assert stereo.channel_pan(panned) is None
    assert stereo.last_channel.get_volume() == pytest.approx(SV, abs=TOL)


def test_refresh_keeps_left_right_of_positioned_channel(stereo):
    pan = _play_at(stereo, "telegraph", (40.0, 180.0))
    cid = stereo.last_channel.id
    for _ in range(3):
        stereo.update(FRAME)
    assert stereo.channel_pan(cid) == pan
    stereo.apply_settings({"master_volume": 0.4})     # _refresh_volumes
    assert stereo.channel_pan(cid) == pan


def test_play_at_goes_through_play(stereo):
    calls = []
    real = stereo.play

    def play(sound_id):                               # eins og _m9_record_play
        calls.append(sound_id)
        return real(sound_id)

    stereo.play = play
    stereo.update(0.2)
    assert stereo.play_at("hit", (10.0, 10.0)) is True
    assert stereo.play_at("swing", None) is True
    assert calls == ["hit", "swing"]
    assert stereo.counts == {"hit": 1, "swing": 1}
    assert stereo.channel_pan(stereo.last_channel) is None      # swing: ekkert pos
    assert stereo._next_pos is None


def test_event_with_pos_is_positioned(stereo):
    """Handföng EVENT_SOUNDS nota play_at þegar gögn atburðar hafa pos (telegraph)."""
    stereo.events.emit("telegraph", source_id="nope", pos=Vector2(0, 180))
    stereo.events.flush()
    assert stereo.counts == {"telegraph": 1}
    l, r = stereo.channel_pan(stereo.last_channel)
    assert l > r
    stereo.update(0.2)
    stereo.events.emit("telegraph", source_id="nope")             # án pos: eitt gildi
    stereo.events.flush()
    assert stereo.counts == {"telegraph": 2}
    assert stereo.channel_pan(stereo.last_channel) is None


def test_no_listener_means_no_position(stereo):
    stereo.set_listener(None)
    stereo.update(0.2)
    assert stereo.play_at("hit", (0.0, 0.0)) is True
    assert stereo.channel_pan(stereo.last_channel) is None
    assert stereo.last_channel.get_volume() == pytest.approx(SV, abs=TOL)


def test_growl_pans_toward_skuggabaldur(stereo):
    stereo.set_shadow(100.0, pos=(100.0, 180.0))          # vinstra megin við miðju
    for _ in range(20):
        stereo.update(FRAME)
    loop = stereo._loops[policy.HEART_CHANNEL]
    assert loop["id"] == "v_skuggabaldur"
    l, r = loop["pan"]
    assert l > r and l == pytest.approx(1.0)
    stereo.set_shadow(100.0)                               # án pos: pan fer
    assert "pan" not in stereo._loops[policy.HEART_CHANNEL]
    stereo.set_shadow(None)


def test_stereo_sound_has_same_length(stereo):
    for sid in ("hit", "heartbeat"):
        n = len(sounds.build(sid))
        assert stereo.sounds[sid].get_length() == pytest.approx(n / AUDIO["sample_rate"])


def test_reserved_channels_and_sfx_keep_sixteen(stereo):
    assert RESERVED_CHANNELS == policy.RESERVED_CHANNELS == 9
    assert policy.FIRE_CHANNEL == 8 and policy.AMBIENT_CHANNEL == 6
    assert pygame.mixer.get_num_channels() == policy.mixer_channels() == 25
    assert pygame.mixer.get_num_channels() - RESERVED_CHANNELS == 16
    for _ in range(20):
        stereo.update(0.05)
        stereo.play_at("hit", (0.0, 0.0))
        assert stereo.last_channel is None or stereo.last_channel.id >= RESERVED_CHANNELS


def test_null_mode_never_raises():
    a = AudioManager(enabled=False)
    a.set_listener((1, 2), (3, 4))
    assert a.play_at("hit", (0, 0)) is False
    a.set_fire_distance(10)
    a.set_shadow(50, pos=(1, 1))
    assert a.channel_pan(0) is None


# ── Í alvöru herbergi (þarf kóðabúta V45 í base.py og run.py) ──
def test_telegraph_of_unlit_enemy_left_pans_left(monkeypatch):
    from solhvorf.game import Game
    from solhvorf.states.run import RunState
    monkeypatch.setitem(AUDIO, "channels", 2)
    game = Game(headless=True, audio=True)
    try:
        assert game.audio.load_all() == len(sounds.ALL_IDS)
        assert pygame.mixer.get_init()[2] == 2
        game.stack.switch(RunState(game), seed=WORLD["fallback_seed"])
        run = game.stack.top
        game.step_frame(FIXED_DT, [])
        cam = run.camera                               # vinstra megin á skjánum
        left = Vector2(cam.pos.x + cam.view[0] / 2 - 200, run.player.pos.y)
        d = run.spawn_enemy("draugur", left)
        game.step_frame(FIXED_DT, [])                  # hlustandinn: Sunna og myndavélin
        d.pos = Vector2(left)
        d.lit = False
        game.audio.update(0.5)
        d.emit_telegraph()
        game.events.flush()
        tg = [e for e in game.audio._plays if e[0].startswith("tg_") or e[0] == "telegraph"]
        assert tg, "telegraph spilaði ekkert hljóð"
        pan = game.audio.channel_pan(tg[-1][1])
        assert pan is not None, "telegraph án pos (kóðabútar V45 í base.py og run.py)"
        assert pan[0] > pan[1]
    finally:
        game.audio.stop()
        _restore_mixer()
