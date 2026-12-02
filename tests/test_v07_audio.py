"""v3 · V07: hljóðstjórn — rásaval, forgangur, hreinsun _plays, endurræsing lykkna,
samlagning í sama ramma, gates_closed og talning (beðið / spilað / fellt)."""

import ast
import inspect
import re
import time

import pygame
import pytest
from pygame.math import Vector2

from solhvorf import strings
from solhvorf.audio import audio as audio_mod
from solhvorf.audio import policy, sounds
from solhvorf.audio.audio import AudioManager
from solhvorf.config import AUDIO, TILE, WORLD
from solhvorf.core.events import EventBus

FRAME = 1 / 60
RESERVED = policy.RESERVED_CHANNELS
LONG3 = ("shadow", "boss_intro", "boss_die", "victory", "game_over", "boss_phase")
DEFAULT = {"master_volume": 0.8, "sfx_volume": 0.5, "music_volume": 0.6, "muted": False}


def _manager(settings=None):
    a = AudioManager(events=EventBus(), settings=dict(DEFAULT, **(settings or {})))
    assert a.init() is True
    pygame.mixer.stop()                  # ekkert úr fyrri prófum á rásunum
    assert a.load_all() == len(sounds.ALL_IDS)
    return a


@pytest.fixture
def audio():
    a = _manager()
    yield a
    a.stop()


def _mv(a):
    s = a.settings
    return s["music_volume"] * s["master_volume"]


def _sv(a):
    s = a.settings
    return s["sfx_volume"] * s["master_volume"]


def _ch(i):
    return pygame.mixer.Channel(i)


def _frames(a, n, dt=FRAME):
    for _ in range(n):
        a.update(dt)


def _floor(a, biome=1, frames=60):
    a.events.emit("floor_entered", biome=biome)
    a.events.flush()
    _frames(a, frames)


# ── Uppsetning ────────────────────────────────────
def test_policy_reserves_eight_channels_and_sfx_get_sixteen(audio):
    assert policy.RESERVED_CHANNELS == 9                 # v3 · V45: rás 8 = eldstæði
    assert audio_mod.RESERVED_CHANNELS == 9
    assert (audio_mod.MUSIC_CHANNEL, audio_mod.BOSS_CHANNEL) == (0, 1)
    assert pygame.mixer.get_num_channels() == policy.mixer_channels() == 25
    assert pygame.mixer.get_num_channels() - RESERVED == 16


def test_priority_table_and_limits():
    p3 = {"player_hurt", "low_oil", "telegraph", "shadow", "steal", "boss_intro",
          "boss_phase", "boss_die", "victory", "game_over"}
    p2 = {"hit", "crit", "enemy_die", "explosion", "flare", "petrify", "rune", "door_lock",
          "room_clear"}
    p1 = {"swing", "dash", "throw", "oil", "silver", "ignite", "snuff", "ui_move",
          "ui_select", "ui_back"}
    # v3 · V22 (ákvörðun L, nýtt vænt gildi): grunnhljóðin 29; forgangur og mörk nýju
    # hljóðanna eru prófuð í tests/test_v22_sounds.py
    assert p3 | p2 | p1 == set(sounds.BASE_SOUND_IDS)
    for ids, p in ((p3, 3), (p2, 2), (p1, 1)):
        for sid in ids:
            assert policy.priority_of(sid) == p
    for sid in sounds.BASE_SOUND_IDS:
        assert policy.limits_of(sid) == (AUDIO["retrigger_ms"], AUDIO["max_same_sound"])
    assert policy.limits_of("hit") == (40.0, 3)


def test_recipe_keys_override_policy(monkeypatch):
    recipe = dict(sounds.RECIPES["hit"], priority=0, retrigger_ms=120, max_same=1)
    monkeypatch.setitem(sounds.RECIPES, "hit", recipe)
    assert policy.priority_of("hit") == 0
    assert policy.limits_of("hit") == (120.0, 1)
    monkeypatch.setitem(policy.LIMITS, "swing", {"max_same": 2})
    assert policy.limits_of("swing") == (AUDIO["retrigger_ms"], 2)


# ── Villa 1–4 ─────────────────────────────────────
def test_sfx_never_on_reserved_channel(audio):
    _floor(audio, 1, 30)
    audio.set_boss_layer(True, 3200)
    ids = ("swing", "hit", "enemy_die", "dash", "telegraph", "player_hurt", "throw", "oil",
           "silver", "rune")
    played = 0
    for k in range(30):
        if audio.play(ids[k % len(ids)]):
            played += 1
            assert audio.last_channel.id >= RESERVED
        if k % len(ids) == len(ids) - 1:
            audio.update(0.05)
    assert played >= 16
    assert all(e[1].id >= RESERVED for e in audio._plays)
    assert _ch(0).get_sound() is audio.sounds["drone_hraun"]
    assert _ch(1).get_sound() is audio.sounds["boss_layer"]


def test_boss_intro_survives_boss_layer(audio):
    _floor(audio, 1, 60)
    audio.events.emit("boss_started", boss_id="natttroll", max_hp=100)
    audio.events.flush()
    assert audio.counts.get("boss_intro") == 1
    ch = audio.last_channel
    assert ch.id >= RESERVED
    assert ch.get_sound() is audio.sounds["boss_intro"]
    boss = _ch(1)
    assert boss.get_sound() is audio.sounds["boss_layer"]
    assert boss.get_volume() == pytest.approx(0.0, abs=0.01)
    assert _ch(0).get_sound() is audio.sounds["drone_hraun"]
    _frames(audio, 60)                                 # 1,0 s
    assert ch.get_busy() and ch.get_sound() is audio.sounds["boss_intro"]
    _frames(audio, 36)                                 # 1600 ms af 3200 ms innkomu
    assert boss.get_volume() == pytest.approx(_mv(audio) / 2, abs=0.03)


def test_boss_layer_obeys_music_slider():
    a = _manager({"music_volume": 0.0, "sfx_volume": 1.0})
    try:
        _floor(a, 1, 30)
        a.events.emit("boss_started", boss_id="natttroll", max_hp=100)
        a.events.flush()
        assert _ch(1).get_sound() is a.sounds["boss_layer"]
        assert _ch(1).get_volume() == pytest.approx(0.0, abs=0.01)
        extra = ("hit", "swing", "player_hurt", "telegraph", "enemy_die")
        for k in range(150):                           # 2,5 s
            if k % 10 == 0:
                a.play(extra[(k // 10) % len(extra)])
            a.update(FRAME)
            assert _ch(1).get_volume() == pytest.approx(0.0, abs=0.01)
            assert _ch(0).get_volume() == pytest.approx(0.0, abs=0.01)
    finally:
        a.stop()


def test_drone_fades_in_after_menu_sound(audio):
    assert audio.play("ui_select") is True
    assert audio.last_channel.id >= RESERVED
    _frames(audio, 30)                                 # baðstofan: ekkert drón
    audio.events.emit("floor_entered", biome=1)
    audio.events.flush()
    audio.update(FRAME)
    ch0 = _ch(0)
    assert ch0.get_sound() is audio.sounds["drone_hraun"]
    assert ch0.get_volume() <= 0.05
    _frames(audio, 29)                                 # 30 rammar = 500 ms fade
    assert ch0.get_volume() == pytest.approx(_mv(audio), abs=0.02)


def test_drone_survives_channel_exhaustion(audio):
    _floor(audio, 2, 40)
    ids = ("shadow", "boss_intro", "boss_die", "victory", "game_over", "petrify", "boss_phase")
    for k in range(40):                                # 40 löng hljóð á 50 ms fresti
        if audio.play(ids[k % len(ids)]):
            assert audio.last_channel.id >= RESERVED
        audio.update(0.05)
    _frames(audio, 60)                                 # 1 s síðar
    assert _ch(0).get_busy()
    assert _ch(0).get_sound() is audio.sounds["drone_is"]
    assert _ch(0).get_volume() == pytest.approx(_mv(audio), abs=0.02)


def test_update_restarts_silenced_loops(audio):
    _floor(audio, 1, 40)
    audio.set_boss_layer(True, 1000)
    _frames(audio, 30)
    gain = audio._boss_gain
    _ch(0).stop()
    _ch(1).play(audio.sounds["hit"])                   # rás 1 spilar annað hljóð
    audio.update(FRAME)
    assert _ch(0).get_busy() and _ch(0).get_sound() is audio.sounds["drone_hraun"]
    assert _ch(0).get_volume() == pytest.approx(_mv(audio), abs=0.02)
    assert _ch(1).get_sound() is audio.sounds["boss_layer"]
    assert audio._boss_gain >= gain
    assert _ch(1).get_volume() == pytest.approx(_mv(audio) * audio._boss_gain, abs=0.02)


def test_untracked_busy_channel_is_reused_before_stealing(audio):
    """Brella sem leiktíminn telur lokið (færslan farin) en rásin spilar enn í
    rauntíma: rásin er notuð, ekkert tekið af dróninu og engu sleppt."""
    _floor(audio, 1, 40)
    snd = audio.sounds["victory"]
    for i in range(RESERVED, pygame.mixer.get_num_channels()):
        _ch(i).play(snd)                               # 16 rásir uppteknar, utan _plays
    assert audio.play("petrify") is True
    assert audio.last_channel.id >= RESERVED
    assert _ch(0).get_sound() is audio.sounds["drone_hraun"]
    assert "petrify" not in audio.dropped


def test_priority_steal_and_drop(audio):
    n_sfx = pygame.mixer.get_num_channels() - RESERVED
    while len(audio._plays) < n_sfx:                   # 16 brellur með forgang 3
        for sid in LONG3:
            if len(audio._plays) < n_sfx:
                assert audio.play(sid) is True
        audio.update(0.05)
    assert len(audio._plays) == n_sfx
    # Lægri forgangur en allt sem spilar: sleppt og talið.
    assert audio.play("swing") is False
    assert audio.play("hit") is False
    assert audio.dropped["swing"] == {"priority": 1}
    assert audio.dropped["hit"] == {"priority": 1}
    # Jafn forgangur: stolið frá elstu brellunni.
    oldest = audio._plays[0]
    assert audio.play("player_hurt") is True
    assert audio.last_channel.id == oldest[1].id
    assert oldest not in audio._plays
    assert audio._plays[-1][0] == "player_hurt"
    assert len(audio._plays) == n_sfx

    # Lægsti forgangur fer fyrst, þótt hann sé ekki elstur.
    audio.stop()
    audio.update(0.05)
    order = []
    while len(order) < n_sfx:
        for sid in LONG3:
            if len(order) == 5:
                assert audio.play("swing") is True
                order.append(("swing", audio.last_channel.id))
            if len(order) < n_sfx:
                assert audio.play(sid) is True
                order.append((sid, audio.last_channel.id))
        audio.update(0.05)
    swing_ch = dict(order)["swing"]
    assert audio.play("crit") is True                  # forgangur 2 > 1
    assert audio.last_channel.id == swing_ch
    assert audio.play("throw") is False                # 1 < allt sem spilar
    assert audio.dropped["throw"] == {"priority": 1}
    first_crit = audio.last_channel.id
    audio.update(0.05)
    assert audio.play("enemy_die") is True             # jafn lægsta forgangi (crit, 2)
    assert audio.last_channel.id == first_crit
    assert all(e[1].id >= RESERVED for e in audio._plays)


def test_same_frame_boost(audio):
    assert audio.play("enemy_die") is True
    ch = audio.last_channel
    for _ in range(5):
        assert audio.play("enemy_die") is False
    assert audio.counts["enemy_die"] == 1
    assert audio.requests["enemy_die"] == 6
    assert audio.dropped["enemy_die"] == {"retrigger": 5}
    want = min(1.0, _sv(audio) * 10 ** (6 / 20))       # +7,5 dB beðið, mest +6 dB
    assert ch.get_volume() == pytest.approx(want, abs=0.02)
    audio.update(FRAME)                                # hækkunin geymist í gain
    assert ch.get_volume() == pytest.approx(want, abs=0.02)
    assert audio._plays[-1][4] == pytest.approx(10 ** (6 / 20))


def test_same_frame_boost_one_step_and_clamp():
    a = _manager({"master_volume": 1.0, "sfx_volume": 0.5})
    try:
        assert a.play("hit") is True
        ch = a.last_channel
        assert a.play("hit") is False
        assert ch.get_volume() == pytest.approx(0.5 * 10 ** (1.5 / 20), abs=0.02)
        a.apply_settings({"sfx_volume": 1.0})
        for _ in range(4):
            a.play("hit")
        assert a.counts["hit"] == 1
        assert ch.get_volume() == pytest.approx(1.0, abs=0.01)   # aldrei yfir 1,0
        a.update(FRAME)
        assert ch.get_volume() == pytest.approx(1.0, abs=0.01)
    finally:
        a.stop()


def test_plays_cleaned_in_update(audio):
    assert audio.play("hit") is True                   # 0,06 s
    assert audio.play("shadow") is True                # 1,5 s
    assert audio.play("rune") is True                  # 0,5 s
    for entry in audio._plays:
        sid, ch, end, snd, gain = entry
        assert snd is audio.sounds[sid] and ch.get_sound() is snd
        assert end == pytest.approx(audio.clock_ms + snd.get_length() * 1000.0)
        assert gain == 1.0 and ch.id >= RESERVED
    audio.update(0.1)                                  # tími hit liðinn
    ids = [e[0] for e in audio._plays]
    assert "hit" not in ids and "shadow" in ids and "rune" in ids
    shadow = next(e for e in audio._plays if e[0] == "shadow")
    shadow[1].stop()                                   # rásin laus
    audio.update(FRAME)
    assert [e[0] for e in audio._plays] == ["rune"]
    rune = audio._plays[0]
    rune[1].play(audio.sounds["victory"])              # rásin spilar annað hljóð
    audio.update(FRAME)
    assert audio._plays == []


def test_refresh_volumes_never_touches_reserved_channels(audio):
    _floor(audio, 1, 40)
    audio._plays.append(("hit", _ch(0), audio.clock_ms + 1e6, audio.sounds["drone_hraun"],
                         1.0))
    audio._refresh_volumes()
    assert _ch(0).get_volume() == pytest.approx(_mv(audio), abs=0.02)


def test_play_has_one_positional_parameter(audio):
    params = list(inspect.signature(AudioManager.play).parameters.values())[1:]
    assert len(params) == 1
    assert params[0].kind is inspect.Parameter.POSITIONAL_OR_KEYWORD
    assert params[0].default is inspect.Parameter.empty
    tree = ast.parse(inspect.getsource(audio_mod))
    calls = [n for n in ast.walk(tree) if isinstance(n, ast.Call)
             and isinstance(n.func, ast.Attribute) and n.func.attr == "play"
             and isinstance(n.func.value, ast.Name) and n.func.value.id == "self"]
    assert calls
    for call in calls:
        assert len(call.args) == 1 and not call.keywords
    # Eins og _m9_record_play: play skipt út á tilvikinu, atburðir fara þangað.
    seen = []
    real = audio.play
    audio.play = lambda sound_id: seen.append(sound_id) or real(sound_id)
    audio.events.emit("room_cleared")
    audio.events.emit("run_ended", result="death")
    audio.events.flush()
    assert seen == ["room_clear", "sting_daudi"]          # ── V30 ── (var game_over)


def test_muted_counts_as_dropped(audio):
    audio.apply_settings({"muted": True})
    assert audio.play("hit") is False
    assert audio.requests["hit"] == 1 and audio.dropped["hit"] == {"muted": 1}
    assert "hit" not in audio.counts
    assert audio.play("nope") is False and "nope" not in audio.requests
    assert audio.play("drone_hraun") is False and "drone_hraun" not in audio.requests


def test_max_same_counts_as_dropped(audio):
    for _ in range(3):
        assert audio.play("shadow") is True
        audio.update(0.05)
    assert audio.play("shadow") is False
    assert audio.dropped["shadow"] == {"max_same": 1}
    assert audio.requests["shadow"] == 4 and audio.counts["shadow"] == 3


def test_gates_closed_plays_door_lock_once(audio):
    # v3 · V22 (ákvörðun L, nýtt vænt gildi): hlið Boss-salarins skella í lás með eigin
    # hljóði, gate_slam, í stað door_lock
    audio.events.emit("gates_closed", boss_id="natttroll")
    audio.events.flush()
    assert audio.counts == {"gate_slam": 1}


# ── Alvöru hæð: Boss-salur ────────────────────────
def _tile_px(t):
    return Vector2((t[0] + 0.5) * TILE, (t[1] + 0.5) * TILE)


def _gate_tile(run):
    floor = run.floor
    tiles = [t for t in floor.boss_room.interior_tiles() if not floor.is_wall(*t)]
    g = run.boss_gates[0].pos
    return min(tiles, key=lambda t: (_tile_px(t) - g).length_squared())


def test_gates_closed_on_real_boss_hall():
    from solhvorf.config import FIXED_DT
    from solhvorf.game import Game
    from solhvorf.states.run import RunState
    game = Game(headless=True, audio=True)
    try:
        assert game.audio.load_all() == len(sounds.ALL_IDS)
        game.stack.switch(RunState(game), seed=WORLD["fallback_seed"])
        run = game.stack.top
        log = []
        game.events.subscribe("gates_closed", lambda **d: log.append(d))
        game.step_frame(FIXED_DT, [])
        before = game.audio.counts.get("gate_slam", 0)     # V22 (L): í stað door_lock
        run.ctx.seals = 4
        for g in run.boss_gates:
            g.open()
        run._gates_changed()
        pos = _tile_px(_gate_tile(run))
        run.player.pos = Vector2(pos)
        run.player.prev_pos = Vector2(pos)
        run.player.iframes_ms = 1e9
        for _ in range(3):
            game.step_frame(FIXED_DT, [])
        assert run.boss is not None and run.ctx.boss_fight
        assert len(log) == 1
        assert game.audio.counts.get("gate_slam", 0) - before == 1
        assert game.audio.counts.get("boss_intro") == 1
    finally:
        game.audio.stop()


# ── Talning og skýrsla ────────────────────────────
@pytest.fixture(scope="module")
def smoke_game():
    from solhvorf.game import Game
    game = Game(headless=True, audio=True)
    assert game.run(smoke_steps=1500) == 0
    return game


def _line_regex():
    fmt = strings.SMOKE_REPORT.get("sound_line", audio_mod.SOUND_LINE)
    pat = re.escape(fmt)
    for key, rx in (("id", r"(?P<id>\w+)"), ("asked", r"(?P<asked>\d+)"),
                    ("played", r"(?P<played>\d+)"), ("dropped", r"(?P<dropped>\d+)")):
        pat = pat.replace(re.escape("{" + key + "}"), rx)
    return re.compile("^" + pat + "$")


def test_report_lines(smoke_game):
    a = smoke_game.audio
    assert a.enabled and a.requests
    lines = a.report_lines()
    rx = _line_regex()
    parsed = [rx.match(line) for line in lines]
    assert all(parsed), lines
    ids = [m["id"] for m in parsed]
    assert ids == [sid for sid in sounds.ALL_IDS if sid in a.requests]
    for m in parsed:
        sid = m["id"]
        asked, played, dropped = int(m["asked"]), int(m["played"]), int(m["dropped"])
        assert asked == played + dropped
        assert asked == a.requests[sid]
        assert played == a.counts.get(sid, 0)
    for sid, n in a.requests.items():
        assert n == a.counts.get(sid, 0) + sum(a.dropped.get(sid, {}).values())
        assert set(a.dropped.get(sid, {})) <= set(audio_mod.DROP_REASONS)
    assert not any("priority" in d for d in a.dropped.values())
    assert AudioManager(enabled=False).report_lines() == []


def test_smoke_report_ends_with_sound_lines(smoke_game):
    """Bíður samsetningar (game.py: audio.report_lines() aftast í smoke_report_lines)."""
    lines = smoke_game.smoke_report_lines()
    sound = smoke_game.audio.report_lines()
    assert sound and lines[-len(sound):] == sound


def test_update_cost():
    a = _manager({"sfx_volume": 1.0})
    try:
        a.set_music("drone_hraun")
        a.set_boss_layer(True, 3200)
        for _ in range(2):
            for sid in ("shadow", "boss_intro", "boss_die", "victory", "game_over"):
                assert a.play(sid) is True
            a.update(0.05)
        assert len(a._plays) == 10
        n = 10000
        t = time.perf_counter()
        for _ in range(n):
            a.update(0.00001)
        mean_ms = (time.perf_counter() - t) / n * 1000.0
        assert len(a._plays) == 10
        assert mean_ms < 0.1
    finally:
        a.stop()
