"""v3 · V15: tónlistin — sequencer, hljóðfæri, lögin tvö, MusicPlayer og --benchmark --audio.

Samsetningarpróf (bíða kóðabúta V15 í skrám annarra):
- `test_menu_valmynd_hub_fallback`: `states/main_menu.py` og `states/hub.py` (set_track);
- `test_pause_state_ducks_music`: `states/pause.py` (duck_pause);
- `test_benchmark_audio_flag`: `main.py` (--audio með --benchmark);
- `test_state_mix_with_drone_under_0_dbfs[raun]` og `test_music_sits_under_sfx[raun]`:
  raunverulegu drónin og flokkar brellna sem V16 breytir í sömu bylgju (G2.20). Í eigin
  keyrslu V15 gildir `[fast]`: fast drónmerki, −18 dBFS sínus 55 Hz.
"""

import gc
import math
import statistics
import time

import pygame
import pytest

pytest.register_assert_rewrite("_state_helpers")

from _state_helpers import tap  # noqa: E402

from solhvorf.audio import analysis, music, policy, sounds  # noqa: E402
from solhvorf.audio import music_instruments as mi  # noqa: E402
from solhvorf.audio import music_tracks as mt  # noqa: E402
from solhvorf.audio.audio import AudioManager  # noqa: E402
from solhvorf.config import AUDIO, FIXED_DT, LAMP, WORLD  # noqa: E402
from solhvorf.core.events import EventBus  # noqa: E402

SR = AUDIO["sample_rate"]
CLIP = AUDIO["clip"]
FRAME = FIXED_DT
DEFAULT = {"master_volume": 0.8, "sfx_volume": 0.5, "music_volume": 0.6, "muted": False}
STEMS = [(tid, name) for tid in mt.TRACKS for name in mt.TRACKS[tid]["stems"]]
FIXED_DRONE_DBFS = -18.0
FIXED_DRONE_HZ = 55.0
FS = 32768.0
CH = policy.STEM_CHANNELS


# ── Hjálparföll ───────────────────────────────────
@pytest.fixture(scope="module")
def built():
    return {tid: music.build_track(tid) for tid in mt.TRACKS}


def _fixed_drone(n):
    amp = 10.0 ** (FIXED_DRONE_DBFS / 20.0) * FS
    w = 2.0 * math.pi * FIXED_DRONE_HZ / SR
    return [round(amp * math.sin(w * i)) for i in range(n)]


def _drone(tid, kind):
    """kind="fast": fast drónmerki (öll lög); "raun": drón hæðarinnar (None í valmynd)."""
    if kind == "fast":
        return _fixed_drone(mt.track_samples(tid))
    did = music.track_drone_id(tid)
    return sounds.build(did) if did is not None else None


def _manager(settings=None):
    a = AudioManager(events=EventBus(), settings=dict(DEFAULT, **(settings or {})))
    assert a.init() is True
    pygame.mixer.stop()
    return a


def _audio_game(load=False):
    from solhvorf.game import Game
    game = Game(headless=True, audio=True)
    assert game.audio.enabled and game.audio.player is not None
    pygame.mixer.stop()
    if load:
        assert game.audio.load_all() == len(sounds.ALL_IDS)
    return game


def _install(audio, built, *tids):
    for tid in tids:
        audio.player.install(tid, built[tid])


def _frames(a, n, dt=FRAME):
    for _ in range(n):
        a.update(dt)


def _steps(game, n):
    for _ in range(n):
        game.step_frame(FIXED_DT, [])


def _busy():
    return [c for c in CH if pygame.mixer.Channel(c).get_busy()]


def _owner_map(player):
    out = {}
    for tid, stems in player.loaded.items():
        for name, snd in stems.items():
            out[id(snd)] = (tid, name)
    return out


def _tracks_on_channels(player):
    owners = _owner_map(player)
    seen = set()
    for c in CH:
        ch = pygame.mixer.Channel(c)
        if ch.get_busy():
            snd = ch.get_sound()
            seen.add(owners.get(id(snd), ("?", "?"))[0])
    return seen


def _run(game):
    from solhvorf.states.run import RunState
    run = RunState(game)
    game.stack.switch(run, seed=WORLD["fallback_seed"])
    game.events.flush()
    return run


# ── Lögin: gögn og sýni ───────────────────────────
STEPS_PER_TRACK = {"badstofa": 12, "boss_jolakottur": 12}     # ── V30 ── annars 16


def test_bar_lengths_are_whole_samples():
    assert mt.bar_samples("valmynd") == 88200
    assert mt.bar_samples("hraun") == 73500
    for tid, t in mt.TRACKS.items():
        assert mt.bar_is_whole(tid)
        assert SR * 60 * t["beats"] / t["bpm"] == mt.bar_samples(tid)
        # ── V30 (X24) ── 12 skref á takt í 3/4 og 12/8 (var 16 fyrir öll lög)
        assert t["steps"] == STEPS_PER_TRACK.get(tid, 16) and t["mode"] in mt.MODES
    assert mt.track_seconds("valmynd") == pytest.approx(32.0)
    assert mt.track_seconds("hraun") == pytest.approx(26.667, abs=0.001)
    assert mt.note_count("hraun") == 65


def test_modes_and_note_midi():
    assert mt.MODES["lydian"] == (0, 2, 4, 6, 7, 9, 11)
    assert mt.MODES["dorian"] == (0, 2, 3, 5, 7, 9, 10)
    assert mt.MODES["phrygian"] == (0, 1, 3, 5, 7, 8, 10)
    assert mt.MODES["locrian"] == (0, 1, 3, 5, 6, 8, 10)
    assert mt.MODES["moll_hf"] == (0, 2, 3, 6, 7, 8, 11)
    # leiðarstefið: 1 5 | #4 5 | 6 5 3 | 2 1 í D lýdískri (D4 = 62)
    stef = [mt.note_midi("valmynd", "lag", n) for bar in mt.VALMYND_LAG[:4] for n in bar]
    assert stef == [62, 69, 68, 69, 71, 69, 66, 64, 62]
    # tvísöngur endar á grunntóni áttund ofar
    last = mt.TRACKS["valmynd"]["stems"]["tvisongur"]["bars"][-1][-1]
    assert mt.note_midi("valmynd", "tvisongur", last) == 74
    # hraun: frumgerðin nótu fyrir nótu (E4 E4 D4 E4 G4 E4 …)
    first = [mt.note_midi("hraun", "lag", n) for n in mt.HRAUN_LAG[0]]
    assert first == [64, 64, 62, 64, 67, 64]
    second = [mt.note_midi("hraun", "tvisongur", n)
              for n in mt.TRACKS["hraun"]["stems"]["tvisongur"]["bars"][-1]]
    assert second == [71, 69, 69]


def test_stem_lengths_divide_track(built):
    for tid, name in STEMS:
        pcm = built[tid][name]
        assert len(pcm) == mt.stem_samples(tid, name)
        assert mt.track_samples(tid) % len(pcm) == 0
        assert mt.TRACKS[tid]["bars"] % mt.stem_bars(tid, name) == 0
    for tid in mt.TRACKS:
        assert len(mt.TRACKS[tid]["stems"]) <= len(CH)


def test_seam_jump_detects_click():
    n = 22050
    smooth = [int(8000 * math.sin(2 * math.pi * 30 * i / n)) for i in range(n)]
    assert music.seam_jump(smooth) < 0.001
    ramp = [int(8000 * (i / n - 0.5)) for i in range(n)]   # sagartönn: brot í samskeytum
    assert music.seam_jump(ramp) > 0.9
    cut = [int(8000 * math.sin(2 * math.pi * 30.25 * i / n)) for i in range(n)]
    assert music.seam_jump(cut) > 0.5                  # sveiflan hættir í toppi


def test_loop_seams_under_5_percent(built):
    for tid, name in STEMS:
        assert music.seam_jump(built[tid][name]) < music.SEAM_MAX, (tid, name)


@pytest.mark.slow
def test_stems_above_300_hz(built):
    for tid, name in STEMS:
        m = analysis.measure(built[tid][name], loop=True)
        assert m["clipped"] == 0
        if name in music.BASS_STEMS:
            continue
        assert m["above_300"] >= 0.30, (tid, name, m["above_300"])
        assert music.stem_checks(name, m, music.seam_jump(built[tid][name])) == []


def test_no_clipped_samples(built):
    for tid, name in STEMS:
        pcm = built[tid][name]
        peak = max(abs(v) for v in pcm)
        assert sum(1 for v in pcm if abs(v) >= CLIP) == 0
        vol = mt.TRACKS[tid]["stems"][name]["vol"]
        assert peak == pytest.approx(vol * CLIP, abs=2)


@pytest.mark.parametrize("drone", ["fast", "raun"])
def test_state_mix_with_drone_under_0_dbfs(built, drone):
    for tid in mt.TRACKS:
        d = _drone(tid, drone)
        for state in music.track_states(tid):
            acc = music.state_mix(tid, state, pcm=built[tid], drone=d)
            peak = max(abs(v) for v in acc)
            assert peak < FS, (tid, state, analysis.db(peak / FS))


@pytest.mark.parametrize("drone", ["fast", "raun"])
def test_music_sits_under_sfx(built, drone):
    from solhvorf.audio.dump import default_mix
    master, _sfx, music_vol = default_mix()
    assert (master, music_vol) == (0.8, 0.6)
    acc = music.state_mix("hraun", "bardagi", pcm=built["hraun"],
                          drone=_drone("hraun", drone), music=master * music_vol)
    m = analysis.measure(acc)
    assert m["dba50"] <= analysis.CLASSES["tid"] - 4.0, m["dba50"]


def test_builder_steps():
    for tid in mt.TRACKS:
        mi.clear_cache()
        b = music.MusicBuilder(tid)
        steps = []
        perf = time.perf_counter
        was = gc.isenabled()
        gc.disable()
        try:
            while True:
                t0 = perf()
                done = b.step()
                steps.append((perf() - t0) * 1000.0)
                if done:
                    break
        finally:
            if was:
                gc.enable()
        assert statistics.median(steps) <= 2.0, (tid, statistics.median(steps))
        assert max(steps) <= 5.0, (tid, max(steps))
        assert set(b.pcm) == set(mt.TRACKS[tid]["stems"])
        assert mi.cache_size() == 0                     # skyndiminni tæmt í lokin


def test_same_track_same_samples(built):
    for tid in mt.TRACKS:
        a = music.build_track(tid, cache=False)
        b = music.build_track(tid, cache=False)
        assert list(a) == list(b) == list(built[tid])
        for name in a:
            assert a[name] == b[name] == built[tid][name]


def test_tracks_not_in_sounds():
    ids = set(sounds.ALL_IDS)
    for tid, t in mt.TRACKS.items():
        assert tid not in ids and tid not in sounds.RECIPES
        for name in t["stems"]:
            assert f"{tid}_{name}" not in ids and name not in ids
    assert set(sounds.build_all()) == ids
    a = _manager()
    try:
        assert a.load_all() == len(sounds.ALL_IDS)
        assert set(a.sounds) == ids
    finally:
        a.stop()


def test_instruments():
    s = mi.langspil(57, 1.0)
    assert len(s) == int(SR * 1.25) and max(abs(v) for v in s) <= 1.0 + 1e-9
    assert s[0] == 0.0 and s[-1] == 0.0
    v = mi.kvaedarodd(62, 0.5)
    assert len(v) == int(SR * 0.62) and v[0] == 0.0 and v[-1] == 0.0
    k = mi.klukka(76, 0.5)
    assert len(k) == int(SR * 1.5) and k[0] == 0.0 and k[-1] == 0.0
    for sterk in (True, False):
        d = mi.tromma(sterk)
        assert len(d) == int(SR * 0.22) and d[0] == 0.0
    assert mi.tromma(True) is mi.tromma(True)          # skyndiminni
    b = mi.bordun(4.0, (38, 45))
    assert len(b) == 88200 and max(abs(x) for x in b) == pytest.approx(1.0)
    assert music.seam_jump(b) == 0.0
    # bergmál: púls → bergmál eftir d, 2d og 3d með styrk wet, wet·fb og wet·fb²
    n, d = 10000, 1000
    imp = [0.0] * n
    imp[0] = 1.0
    e = mi.bergmal(imp, d / SR, 0.5, 0.2)
    assert e[0] == 1.0
    assert e[d] == pytest.approx(0.2) and e[2 * d] == pytest.approx(0.1)
    assert e[3 * d] == pytest.approx(0.05) and e[4 * d] == 0.0
    wrapped = mi.bergmal([0.0] * (n - 1) + [1.0], d / SR, 0.5, 0.2)
    assert wrapped[d - 1] == pytest.approx(0.2)        # vafið um lykkjuna


def test_state_gain_table():
    g = music.stem_gains
    assert g("valmynd", "valmynd") == {"bordun": 1.0, "lag": 1.0, "tvisongur": 1.0}
    assert g("valmynd", "hvild") == {"bordun": 1.0, "lag": 0.5, "tvisongur": 0.0}
    assert g("hraun", "konnun") == {"bordun": 1.0, "lag": 0.7, "tvisongur": 0.0,
                                    "slagverk": 0.0}
    assert g("hraun", "bardagi") == {"bordun": 1.0, "lag": 1.0, "tvisongur": 0.6,
                                     "slagverk": 1.0}
    assert g("hraun", "bardagi", low=True) == {"bordun": 1.0, "lag": 0.25,
                                               "tvisongur": 0.0, "slagverk": 1.0}
    assert g("hraun", "konnun", low=True)["slagverk"] == 0.0
    assert g("hraun", "bardagi", dark=True) == {"bordun": 0.6, "lag": 0.0,
                                                "tvisongur": 0.0, "slagverk": 0.0}
    assert set(g("hraun", "lok").values()) == {0.0}


def test_alt_gate_every_other_loop(built):
    a = _manager()
    try:
        _install(a, built, "hraun", "valmynd")
        a.set_track("hraun")
        _frames(a, 1)
        p = a.player
        assert p.playing == "hraun"
        length = mt.track_seconds("hraun")
        for pos, want in ((1.0, 1.0), (length * 0.5, 1.0), (length + 1.0, 0.0),
                          (length * 1.5, 0.0), (2 * length + 1.0, 1.0)):
            p.pos_s = pos
            assert p.alt_gate() == pytest.approx(want), pos
        p.pos_s = length - 0.01
        assert 0.0 < p.alt_gate() < 0.1                  # dofnar í lok umferðar
        a.set_track("valmynd")
        _frames(a, 120)
        assert p.playing == "valmynd"
        p.pos_s = mt.track_seconds("valmynd") * 1.5
        assert p.alt_gate() == 1.0                       # valmynd: alltaf lag
    finally:
        a.stop()


# ── Spilarinn ─────────────────────────────────────
def test_stems_start_together():
    a = _manager()
    try:
        a.set_track("valmynd")
        n = 0
        while a.player.playing is None and n < 2000:
            assert _busy() == []
            a.update(FRAME)
            n += 1
        assert a.player.playing == "valmynd"
        assert _busy() == list(CH[:3])                   # allir þrír í sama update
        stems = a.player.loaded["valmynd"]
        for i, name in enumerate(mt.stem_names("valmynd")):
            assert pygame.mixer.Channel(CH[i]).get_sound() is stems[name]
        assert a.player.starts == 1
        assert a.player.built[0] == "valmynd"
    finally:
        a.stop()


def test_track_switch_never_needs_more_than_4_channels(built):
    from solhvorf.states.hub import HubState
    game = _audio_game()
    a = game.audio
    p = a.player
    try:
        _install(a, built, "valmynd", "hraun", "badstofa")          # ── V30 ── eigið lag
        a.set_track("valmynd")                           # aðalvalmynd
        _steps(game, 60)
        assert p.playing == "valmynd" and p.starts == 1
        sounds_before = [pygame.mixer.Channel(c).get_sound() for c in CH[:3]]
        a.set_track("badstofa")                          # sama lag: ekki endurræst
        _steps(game, 30)
        assert p.playing == "valmynd" and p.starts == 1 and p.state == "hvild"
        assert [pygame.mixer.Channel(c).get_sound() for c in CH[:3]] == sounds_before
        a.set_track("valmynd")
        seen = []

        def watch(n):
            for _ in range(n):
                game.step_frame(FIXED_DT, [])
                tracks = _tracks_on_channels(p)
                assert len(_busy()) <= 4 and len(tracks) <= 1, tracks
                seen.append(next(iter(tracks)) if tracks else None)

        _run(game)                                       # valmynd → run (hraun)
        watch(150)
        assert p.playing == "hraun" and a.track == "hraun"
        assert seen[0] == "valmynd" and seen[-1] == "hraun"   # gamla út, svo nýja inn
        assert "valmynd" not in seen[seen.index("hraun"):]
        seen.clear()
        game.stack.switch(HubState(game))                # run → baðstofa
        a.set_track("badstofa")
        watch(150)
        assert p.playing == "badstofa" and p.state == "hvild"      # ── V30 ── (var valmynd)
        assert a.track == "badstofa"
    finally:
        a.stop()


def test_missing_track_is_silent(built):
    a = _manager()
    try:
        _install(a, built, "hraun")
        a.events.emit("floor_entered", biome=1)
        a.events.flush()
        _frames(a, 60)
        assert a.player.playing == "hraun"
        a.events.emit("floor_entered", biome=2)          # "is" er ekki til fyrr en V30
        a.events.flush()
        _frames(a, 60)
        assert a.track == "is" and a.player.playing is None and _busy() == []
    finally:
        a.stop()


def test_states_follow_events():
    from solhvorf.scenes.base import begin_fight, protect, room_of, set_oil
    game = _audio_game()
    a = game.audio
    p = a.player
    try:
        run = _run(game)
        assert a.track == "hraun" and p.want == "hraun" and a.music_state == "konnun"
        protect(run)
        room = room_of(run, "combat")
        director = begin_fight(game, run, room)
        game.events.flush()
        assert director.active and a.music_state == "bardagi"
        set_oil(run, 15)
        assert run.player.lantern.oil == pytest.approx(15) and a.music_state == "lagt"
        set_oil(run, 0)
        assert a.music_state == "myrkur"
        set_oil(run, LAMP["low_oil"] + 30)
        assert a.music_state == "bardagi"
        run._finish_fight()
        game.events.flush()
        assert a.music_state == "konnun"
        # Boss-bardagi í V15: hraun í bardagi (ekkert Boss-lag), lok þegar hann deyr
        game.events.emit("boss_started", boss_id="natttroll", max_hp=100)
        game.events.flush()
        assert a.music_state == "bardagi" and a.track == "hraun"
        game.events.emit("boss_defeated", boss_id="natttroll", no_hit=False, oil_left=10)
        game.events.flush()
        assert a.music_state == "lok"
        game.events.emit("floor_entered", biome=1)
        game.events.flush()
        assert a.music_state == "konnun"
        game.events.emit("run_ended", result="death", time_s=1.0)
        game.events.flush()
        assert a.music_state == "lok"
    finally:
        a.stop()


def test_gains_follow_state_linearly(built):
    a = _manager()
    try:
        _install(a, built, "hraun")
        a.events.emit("floor_entered", biome=1)
        a.events.flush()
        _frames(a, 120)
        p = a.player
        assert p.gains == pytest.approx(music.stem_gains("hraun", "konnun"))
        a.events.emit("doors_locked", index=1)
        a.events.flush()
        _frames(a, int(0.75 / FRAME))                     # hálf leið (1,5 s fyrir 0 → 1)
        assert p.gains["slagverk"] == pytest.approx(0.5, abs=0.03)
        _frames(a, int(0.8 / FRAME))
        assert p.gains == pytest.approx(music.stem_gains("hraun", "bardagi"))
        a.events.emit("boss_defeated", boss_id="natttroll")
        a.events.flush()
        _frames(a, int(1.0 / FRAME) + 2)                  # lok: allt í 0 á 1,0 s
        assert set(p.gains.values()) == {0.0}
    finally:
        a.stop()


def test_menu_valmynd_hub_fallback():
    """Bíður samsetningar (main_menu.py og hub.py: audio.set_track)."""
    from solhvorf.states.hub import HubState
    from solhvorf.states.main_menu import MainMenuState
    game = _audio_game()
    a = game.audio
    try:
        game.stack.switch(MainMenuState(game))
        assert a.track == "valmynd" and a.player.want == "valmynd"
        assert a.music_state == "valmynd"
        game.stack.switch(HubState(game))
        assert a.track == "badstofa" and a.player.want == "badstofa"     # ── V30 ──
        assert a.music_state == "hvild"
    finally:
        a.stop()


def test_valmynd_ready_within_300_frames():
    from solhvorf.states.boot import BootState
    game = _audio_game()
    a = game.audio
    try:
        boot = BootState(game)
        game.stack.switch(boot)
        n = 0
        while "valmynd" not in a.player.loaded and n < 300:
            game.step_frame(FIXED_DT, [])
            n += 1
        assert "valmynd" in a.player.loaded, n
        assert n <= 300
    finally:
        a.stop()


def test_mute_and_pause_silence_stems(built):
    game = _audio_game(load=True)
    a = game.audio
    try:
        _install(a, built, "valmynd")
        a.set_track("valmynd")
        a.set_music("drone_hraun")
        _steps(game, 90)
        mv = game.settings["music_volume"] * game.settings["master_volume"]
        vols = [pygame.mixer.Channel(c).get_volume() for c in CH[:3]]
        assert vols == pytest.approx([mv] * 3, abs=0.02)
        drone = pygame.mixer.Channel(policy.DRONE_CHANNEL).get_volume()
        assert drone == pytest.approx(mv, abs=0.02)
        tap(game, "m")
        assert game.settings["muted"] is True
        assert [pygame.mixer.Channel(c).get_volume() for c in CH] == pytest.approx(
            [0.0] * 4, abs=0.01)
        _steps(game, 5)
        assert [pygame.mixer.Channel(c).get_volume() for c in CH] == pytest.approx(
            [0.0] * 4, abs=0.01)
        tap(game, "m")
        assert game.settings["muted"] is False
        _steps(game, 2)
        assert [pygame.mixer.Channel(c).get_volume() for c in CH[:3]] == pytest.approx(
            vols, abs=0.02)
        a.duck_pause(True)
        _steps(game, 3)
        for c, v in zip(CH[:3], vols):
            assert pygame.mixer.Channel(c).get_volume() == pytest.approx(
                v * music.PAUSE_GAIN, abs=0.02)
        assert pygame.mixer.Channel(policy.DRONE_CHANNEL).get_volume() == pytest.approx(
            drone * music.PAUSE_GAIN, abs=0.02)
        a.duck_pause(False)
        _steps(game, 2)
        assert [pygame.mixer.Channel(c).get_volume() for c in CH[:3]] == pytest.approx(
            vols, abs=0.02)
    finally:
        a.stop()


def test_pause_state_ducks_music(built):
    """Bíður samsetningar (pause.py: duck_pause í enter og exit)."""
    from solhvorf.states.pause import PauseState
    game = _audio_game()
    a = game.audio
    try:
        run = _run(game)
        game.stack.push(PauseState(game), run=run)
        assert a._duck == pytest.approx(music.PAUSE_GAIN)
        game.stack.pop()
        assert a._duck == 1.0
    finally:
        a.stop()


def test_stems_never_via_play(built):
    from solhvorf.scenes.base import begin_fight, protect, room_of
    game = _audio_game(load=True)
    a = game.audio
    calls = []
    real = a.play

    def play(sound_id):
        calls.append(sound_id)
        return real(sound_id)

    a.play = play
    try:
        _install(a, built, "valmynd", "hraun")
        a.set_track("valmynd")
        _steps(game, 60)
        run = _run(game)
        protect(run)
        begin_fight(game, run, room_of(run, "combat"))
        _steps(game, 60)
        assert a.player.playing == "hraun"
        music_ids = set(mt.TRACKS) | {n for t in mt.TRACKS.values() for n in t["stems"]}
        music_ids |= {f"{tid}_{n}" for tid, n in STEMS}
        assert calls and not (set(calls) & music_ids)
        assert set(a.requests) <= set(sounds.ALL_IDS)
        stems = [s for d in a.player.loaded.values() for s in d.values()]
        assert not any(s is v for s in stems for v in a.sounds.values())
    finally:
        a.stop()


def test_null_mode_builds_nothing(monkeypatch):
    from solhvorf.game import Game
    made = []
    real = music.MusicBuilder

    class Counting(real):
        def __init__(self, *args, **kwargs):
            made.append(args[0])
            super().__init__(*args, **kwargs)

    monkeypatch.setattr(music, "MusicBuilder", Counting)
    off = AudioManager(enabled=False)
    assert off.player is None
    for _ in range(100):
        off.update(FRAME)
    off.set_track("valmynd")
    off.duck_pause(True)
    assert off.track is None and off.music_state is None
    game = Game(headless=True)                         # headless: null-hamur
    assert game.audio.enabled is False and game.audio.player is None
    _run(game)
    _steps(game, 60)
    assert made == []
    # mixerinn fæst ekki: null-hamur, ekkert smíðað
    monkeypatch.setattr(pygame.mixer, "get_init", lambda: None)
    monkeypatch.setattr(pygame.mixer, "quit", lambda: None)

    def boom(*a, **k):
        raise pygame.error("ekkert hljóðkort")
    monkeypatch.setattr(pygame.mixer, "init", boom)
    broken = AudioManager(events=EventBus(), settings=DEFAULT)
    assert broken.init() is False and broken.player is None
    broken.update(FRAME)
    assert made == []
    Counting("hraun")                                  # talningin sjálf virkar
    assert made == ["hraun"]


def test_update_cost(built):
    a = _manager()
    try:
        _install(a, built, "valmynd")
        a.set_track("valmynd")
        _frames(a, 60)
        p = a.player
        assert p.playing == "valmynd"
        assert p.builder is not None or p.queue == ["hraun"]
        times = []
        perf = time.perf_counter
        n = 0
        while "hraun" not in p.loaded and n < 5000:
            t0 = perf()
            a.update(FRAME)
            times.append((perf() - t0) * 1000.0)
            n += 1
        assert "hraun" in p.loaded and len(times) > 50
        times.sort()
        p95 = times[int(math.ceil(0.95 * len(times))) - 1]
        assert p95 <= 2.5, (p95, times[-5:])
        assert p.builder is None and not p.building()
        reps = 2000
        t0 = perf()
        for _ in range(reps):
            a.update(FRAME)
        mean_ms = (perf() - t0) / reps * 1000.0
        assert p.playing == "valmynd"
        assert mean_ms <= 0.1, mean_ms
    finally:
        a.stop()


def test_max_loaded_tracks(built):
    a = _manager()
    try:
        p = a.player
        _install(a, built, "valmynd", "hraun")
        for k in range(3):
            p.loaded[f"gervi{k}"] = {}
        p.builder = type("B", (), {"track_id": "gervi9", "sounds": {}})()
        p._finish_build()
        assert len(p.loaded) == music.MAX_LOADED
    finally:
        a.stop()


# ── --benchmark --headless --audio ───────────────
def _fake_benchmark(mean, p99, calls):
    def fake(self, frames=600, warmup=60, frame_times=None):
        calls.append((self.headless, self.saves.path, self.audio.enabled))
        if frame_times is not None:
            frame_times.extend([10.0] * 590 + [p99] * 10)
        return {"mean_ms": mean, "p95_ms": 12.1, "min_fps": 38.5, "frames": 600,
                "enemies": 150, "projectiles": 100, "particles": 1500}
    return fake


@pytest.mark.parametrize("mean,p99,code", [(10.0, 26.0, 1), (10.0, 20.0, 0),
                                           (17.0, 20.0, 1)])
def test_benchmark_audio_runner(monkeypatch, capsys, mean, p99, code):
    from solhvorf import strings
    from solhvorf.audio.music_bench import percentile, run_audio_benchmark
    from solhvorf.game import BENCH_P99_LIMIT_MS, Game
    assert BENCH_P99_LIMIT_MS == 25.0
    calls = []
    monkeypatch.setattr(Game, "run_benchmark", _fake_benchmark(mean, p99, calls))
    assert run_audio_benchmark(Game, True) == code
    assert calls == [(True, None, True)]                 # vistun í minni, hljóð virkt
    lines = capsys.readouterr().out.strip().splitlines()[-6:]
    assert lines[0] == "Álagspróf: 150 óvinir, 100 skot, 1500 agnir, 600 rammar"
    assert lines[1] == f"Meðalrammatími: {mean:.2f} ms"
    assert lines[5] == f"99. hundraðshlutamark: {p99:.2f} ms"
    assert lines[5] == strings.BENCHMARK["p99"].format(ms=p99)
    assert percentile([10.0] * 590 + [p99] * 10) == p99


def test_benchmark_audio_flag(monkeypatch, capsys):
    """Bíður samsetningar (main.py: --audio með --benchmark)."""
    import main as main_module
    from solhvorf.game import Game
    calls = []
    monkeypatch.setattr(Game, "run_benchmark", _fake_benchmark(10.0, 26.0, calls))
    assert main_module.main(["--benchmark", "--headless", "--audio"]) == 1
    assert calls == [(True, None, True)]
    lines = capsys.readouterr().out.strip().splitlines()[-6:]
    assert len(lines) == 6 and lines[-1] == "99. hundraðshlutamark: 26.00 ms"
    calls.clear()
    monkeypatch.setattr(Game, "run_benchmark", _fake_benchmark(10.0, 20.0, calls))
    assert main_module.main(["--benchmark", "--headless", "--audio"]) == 0


def test_content_strings():
    from solhvorf import strings
    assert strings.BENCHMARK["p99"] == "99. hundraðshlutamark: {ms:.2f} ms"
    assert strings.CLI["audio"] == ("--benchmark með hljóði: tónlist virk og lög smíðuð "
                                    "í keyrslunni")
    from solhvorf.audio import music_bench
    assert music_bench.P99_TEXT == strings.BENCHMARK["p99"]
    assert music_bench.CLI_HELP == strings.CLI["audio"]


def test_music_modules_import_no_pygame():
    import subprocess
    import sys
    from solhvorf.audio.dump import ROOT
    code = ("import sys; from solhvorf.audio import music, music_tracks, "
            "music_instruments, music_bench, dump; print('pygame' in sys.modules)")
    out = subprocess.run([sys.executable, "-c", code], cwd=ROOT, capture_output=True,
                         text=True, timeout=60)
    assert out.returncode == 0, out.stderr
    assert out.stdout.strip() == "False"


# ── --audio-dump DIR/music ────────────────────────
@pytest.mark.slow
def test_audio_dump_writes_music(tmp_path):
    import wave
    from solhvorf.audio import dump
    out = tmp_path / "d"
    assert dump.main(["--audio-dump", str(out)]) == 0
    mdir = out / "music"
    for tid, name in STEMS:
        with wave.open(str(mdir / f"{tid}_{name}.wav"), "rb") as w:
            assert (w.getnchannels(), w.getsampwidth(), w.getframerate()) == (1, 2, SR)
            assert w.getnframes() == mt.stem_samples(tid, name)
    for tid in mt.TRACKS:
        for state in music.track_states(tid):
            with wave.open(str(mdir / f"{tid}_{state}.wav"), "rb") as w:
                assert w.getnframes() == mt.track_samples(tid)
    lines = (mdir / "metrics.txt").read_text(encoding="utf-8").splitlines()
    rows = [line for line in lines if line and not line.startswith("#")]
    n_mix = sum(len(music.track_states(t)) for t in mt.TRACKS)
    assert len(rows) == len(STEMS) + n_mix
    for row, (tid, name) in zip(rows, STEMS):
        assert row.split()[0] == f"{tid}_{name}"
        assert row.endswith(dump.TEXT["ok"]), row        # stofnarnir sjö án athugasemda
