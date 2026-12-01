"""v3 · V30: Tónlist II — lögin sjö, Boss-ástönd, minni og forsmíði, stingerarnir níu.

Nóturnar eru bornar saman við efnisskjalið (`tools/v3/efni_V30.md`) sjálft: python-
kubbarnir þar eru keyrðir og töflu stingeranna lesin, svo lag eða stef sem vantar eða
víkur frá skjalinu fellir `test_every_track_has_notes` með nafni sínu.
"""

import math
import os
import re
import statistics
import time
import types
import gc

import pygame
import pytest

from solhvorf.audio import analysis, music, policy, sounds
from solhvorf.audio import music_instruments as mi
from solhvorf.audio import music_tracks as mt
from solhvorf.audio.audio import AudioManager
from solhvorf.config import AUDIO, BIOMES, BOSSES, FIXED_DT, WORLD
from solhvorf.content.packs import v30_stingers
from solhvorf.core.events import EventBus

SR = AUDIO["sample_rate"]
CLIP = AUDIO["clip"]
FS = 32768.0
FRAME = FIXED_DT
CH = policy.STEM_CHANNELS
DEFAULT = {"master_volume": 0.8, "sfx_volume": 0.5, "music_volume": 0.6, "muted": False}
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
EFNI = os.path.join(ROOT, "tools", "v3", "efni_V30.md")

NEW_TRACKS = ("badstofa", "is", "hellir", "boss_natttroll", "boss_jolakottur",
              "boss_gryla", "dogun")
BOSS_IDS = ("natttroll", "jolakottur", "gryla")
# Taflan í PLAN-V3.md V30: (mode, beats, bpm, sýni í takti, taktar, steps)
TABLE = {
    "badstofa": ("dorian", 3, 54, 73500, 8, 12),
    "is": ("lydian", 4, 60, 88200, 8, 16),
    "hellir": ("locrian", 4, 48, 110250, 6, 16),
    "boss_natttroll": ("phrygian", 4, 96, 55125, 8, 16),
    "boss_jolakottur": ("moll_hf", 4, 80, 66150, 8, 12),
    "boss_gryla": ("locrian", 4, 108, 49000, 12, 16),
    "dogun": ("lydian", 4, 60, 88200, 8, 16),
}
STEM_BARS = {
    "badstofa": {"eldur": 1, "raul": 8},
    "is": {"bordun": 1, "lag": 8, "tvisongur": 8, "slagverk": 2},
    "hellir": {"bordun": 1, "lag": 6, "tvisongur": 6, "slagverk": 2},
    "dogun": {"bordun": 1, "lag": 8, "tvisongur": 8, "langspil": 8},
}
for _b in ("boss_natttroll", "boss_jolakottur"):
    STEM_BARS[_b] = {"bordun": 1, "ostinato": 2, "lag": 8, "tvisongur": 8,
                     "slagverk_1": 2, "slagverk_2": 2, "slagverk_3": 2}
STEM_BARS["boss_gryla"] = {"bordun": 1, "ostinato": 2, "lag": 12, "tvisongur": 12,
                           "slagverk_1": 2, "slagverk_2": 2, "slagverk_3": 2}
STEMS = [(tid, name) for tid in NEW_TRACKS for name in mt.all_stem_names(tid)]
STING_IDS = ("sting_sigur", "sting_daudi", "sting_run", "sting_haed", "sting_innsigli",
             "sting_afrek", "sting_boss_natttroll", "sting_boss_jolakottur",
             "sting_boss_gryla")
STING_SECONDS = {"sting_sigur": 4.0, "sting_daudi": 3.6, "sting_run": 1.2,
                 "sting_haed": 2.0, "sting_innsigli": 0.8, "sting_afrek": 1.0,
                 "sting_boss_natttroll": 2.0, "sting_boss_jolakottur": 2.0,
                 "sting_boss_gryla": 2.0}


# ── Hjálparföll ───────────────────────────────────
@pytest.fixture(scope="module")
def built():
    return {tid: music.build_track(tid) for tid in NEW_TRACKS + ("valmynd", "hraun")}


@pytest.fixture(scope="module")
def perc(built):
    return {tid: music.build_perc(tid) for tid in NEW_TRACKS}


def _samples(built, perc, tid, name):
    return built[tid].get(name) if name in built[tid] else perc[tid][name]


def _manager(settings=None):
    a = AudioManager(events=EventBus(), settings=dict(DEFAULT, **(settings or {})))
    assert a.init() is True
    pygame.mixer.stop()
    assert a.load_all() == len(sounds.ALL_IDS)
    return a


def _emit(a, event, **data):
    a.events.emit(event, **data)
    a.events.flush()


def _frames(a, n, dt=FRAME):
    for _ in range(n):
        a.update(dt)


def _install(a, built, *tids):
    for tid in tids:
        a.player.install(tid, built[tid])


def _ms_frames(ms):
    return int(math.ceil(ms / 1000.0 / FRAME))


def _efni_namespace():
    """Python-kubbar efnisskjalsins keyrðir með föllum og föstum music_tracks."""
    assert os.path.exists(EFNI), "efnisskjalið tools/v3/efni_V30.md vantar"
    text = open(EFNI, encoding="utf-8").read()
    ns = {"_up": mt._up, "FIFTH": mt.FIFTH, "S": mt.STERK, "V": mt.VEIK,
          "VALMYND_LAG": mt.VALMYND_LAG}
    for block in re.findall(r"```python\n(.*?)```", text, re.S):
        exec(block, ns)                                   # noqa: S102 (gögn úr repo)
    return text, ns


def _efni_stingers(text):
    out = {}
    for line in text.splitlines():
        m = re.match(r"\|\s*`(sting_\w+)`\s*\|\s*([\d,]+)\s*\|\s*(\d+)\s*\|(.*)", line)
        if not m:
            continue
        notes = [(a, int(b), int(c), int(d)) for a, b, c, d in
                 re.findall(r'\("(\w+)", (-?\d+), (\d+), (\d+)\)', m.group(4))]
        out[m.group(1)] = (float(m.group(2).replace(",", ".")), int(m.group(3)), notes)
    return out


# ── Gögn laganna ──────────────────────────────────
def test_track_table():
    for tid, (mode, beats, bpm, bar, bars, steps) in TABLE.items():
        t = mt.TRACKS[tid]
        assert (t["mode"], t["beats"], t["bpm"], t["bars"], t["steps"]) == (
            mode, beats, bpm, bars, steps), tid
        assert mt.bar_samples(tid) == bar and mt.bar_is_whole(tid), tid
        assert SR * 60 * beats / bpm == bar
        assert {n: mt.stem_bars(tid, n) for n in mt.all_stem_names(tid)} == STEM_BARS[tid]
        assert len(mt.stem_names(tid)) <= len(CH), tid
    assert mt.track_seconds("badstofa") == pytest.approx(26.667, abs=0.001)
    assert mt.track_seconds("is") == pytest.approx(32.0)
    assert mt.track_seconds("hellir") == pytest.approx(30.0)
    assert mt.track_seconds("boss_natttroll") == pytest.approx(20.0)
    assert mt.track_seconds("boss_jolakottur") == pytest.approx(24.0)
    assert mt.track_seconds("boss_gryla") == pytest.approx(26.667, abs=0.001)
    # stofnar lagsins og slagverk Boss-laga
    for tid in ("boss_natttroll", "boss_jolakottur", "boss_gryla"):
        assert mt.stem_names(tid) == ("bordun", "ostinato", "lag", "tvisongur")
        assert mt.perc_names(tid) == ("slagverk_1", "slagverk_2", "slagverk_3")
    assert mt.TRACKS["badstofa"]["stems"]["eldur"]["inst"] == mi.SNARK
    assert mt.TRACKS["is"]["stems"]["lag"]["inst"] == mi.KLUKKA
    assert mt.TRACKS["is"]["stems"]["bordun"]["midis"] == (36, 43)
    assert mt.TRACKS["hellir"]["stems"]["bordun"]["midis"] == (35, 41)
    # dogun: stofnar valmynd óbreyttir + langspil áttund ofar
    for name in ("bordun", "lag", "tvisongur"):
        assert mt.TRACKS["dogun"]["stems"][name] is mt.TRACKS["valmynd"]["stems"][name]
    assert mt.TRACKS["dogun"]["stems"]["langspil"]["inst"] == mi.LANGSPIL


def test_maps_and_no_fallback():
    assert music.BIOME_TRACKS == {1: "hraun", 2: "is", 3: "hellir"}
    assert music.BOSS_TRACKS == {"natttroll": "boss_natttroll",
                                 "jolakottur": "boss_jolakottur", "gryla": "boss_gryla"}
    assert not hasattr(music, "TRACK_FALLBACK")
    assert [cfg["boss"] for cfg in BIOMES.values()] == [
        music.BIOME_BOSSES[i] for i in (1, 2, 3)]
    for tid in NEW_TRACKS + ("valmynd", "hraun"):
        assert tid in mt.TRACKS
        assert tid not in sounds.ALL_IDS and tid not in sounds.RECIPES
    assert music.track_drone_id("boss_natttroll") == "drone_hraun"
    assert music.track_drone_id("boss_jolakottur") == "drone_is"
    assert music.track_drone_id("boss_gryla") == "drone_hellir"
    assert music.track_drone_id("is") == "drone_is"
    assert music.track_drone_id("badstofa") is None and music.track_drone_id("dogun") is None


def test_every_track_has_notes():
    text, ns = _efni_namespace()
    names = {
        "badstofa": {"raul": "BADSTOFA_RAUL"},
        "is": {"lag": "IS_LAG", "tvisongur": "IS_TVISONGUR", "slagverk": "IS_SLAGVERK"},
        "hellir": {"lag": "HELLIR_LAG", "tvisongur": "HELLIR_TVISONGUR",
                   "slagverk": "HELLIR_SLAGVERK"},
        "dogun": {"langspil": "DOGUN_LANGSPIL"},
    }
    for boss, key in (("boss_natttroll", "NATTTROLL"), ("boss_jolakottur", "JOLAKOTTUR"),
                      ("boss_gryla", "GRYLA")):
        names[boss] = {"ostinato": f"{key}_OSTINATO", "lag": f"{key}_LAG",
                       "tvisongur": f"{key}_TVISONGUR",
                       **{f"slagverk_{i}": f"{key}_SLAGVERK_{i}" for i in (1, 2, 3)}}
    for tid, stems in names.items():
        for stem, const in stems.items():
            assert const in ns, f"{tid}.{stem}: {const} vantar í efnisskjalið"
            bars = mt.stem_spec(tid, stem)["bars"]
            assert any(bars), f"{tid}.{stem}: engar nótur"
            assert bars == ns[const], f"{tid}.{stem} víkur frá {const} í efnisskjalinu"
            assert getattr(mt, const) == ns[const], const
    for tid in NEW_TRACKS:
        assert mt.note_count(tid) > 0, f"{tid}: engar nótur"
    table = _efni_stingers(text)
    assert set(table) == set(STING_IDS), sorted(set(STING_IDS) ^ set(table))
    for sid in STING_IDS:
        seconds, bpm, notes = table[sid]
        recipe = sounds.RECIPES[sid]
        assert notes, f"{sid}: engar nótur"
        assert recipe["music"]["notes"] == notes, f"{sid} víkur frá efnisskjalinu"
        assert recipe["music"]["bpm"] == bpm and recipe["seconds"] == seconds, sid
        assert seconds == STING_SECONDS[sid]


def test_note_midi_examples():
    # hellir: stökkið B–F (1 → 5 í lókrískri: B2 47 → F3 53)
    first = [mt.note_midi("hellir", "lag", n) for n in mt.HELLIR_LAG[0]]
    assert first == [47, 53]
    # tvísöngur Grýluhellis endar á grunntóni áttund neðar (B1)
    last = mt.TRACKS["hellir"]["stems"]["tvisongur"]["bars"][-1][-1]
    assert mt.note_midi("hellir", "tvisongur", last) == 35
    # Jólakötturinn: hækkuð ferund (F#) í C moll
    ost = [mt.note_midi("boss_jolakottur", "ostinato", n) for n in mt.JOLAKOTTUR_OSTINATO[1]]
    assert ost[:3] == [48, 51, 54]
    # Nátttröllið: 1 1 b2 1 í A frýgískri
    nt = [mt.note_midi("boss_natttroll", "ostinato", n) for n in mt.NATTTROLL_OSTINATO[0]]
    assert nt == [45, 45, 46, 45]
    # Grýla: þrep −1 = sjöunda þrep fyrir neðan grunntón (A1 33 í B lókrískri)
    gr = [mt.note_midi("boss_gryla", "ostinato", n) for n in mt.GRYLA_OSTINATO[1]]
    assert gr[5] == 33
    # dogun: leiðarstefið áttund ofar (D5 = 74)
    assert mt.note_midi("dogun", "langspil", mt.DOGUN_LANGSPIL[0][0]) == 74


# ── Sýnin: viðmið V15 fyrir hvert lag ─────────────
def test_stem_lengths_divide_track(built, perc):
    for tid, name in STEMS:
        s = _samples(built, perc, tid, name)
        assert len(s) == mt.stem_samples(tid, name), (tid, name)
        assert mt.track_samples(tid) % len(s) == 0, (tid, name)
    for tid in NEW_TRACKS:
        assert set(built[tid]) == set(mt.stem_names(tid))
        assert set(perc[tid]) == set(mt.perc_names(tid))


def test_loop_seams_under_5_percent(built, perc):
    for tid, name in STEMS:
        assert music.seam_jump(_samples(built, perc, tid, name)) < music.SEAM_MAX, (tid, name)


def test_no_clipped_samples(built, perc):
    for tid, name in STEMS:
        s = _samples(built, perc, tid, name)
        assert sum(1 for v in s if abs(v) >= CLIP) == 0, (tid, name)
        vol = mt.stem_spec(tid, name)["vol"]
        assert max(abs(v) for v in s) == pytest.approx(vol * CLIP, abs=2), (tid, name)


@pytest.mark.slow
def test_stems_above_300_hz(built, perc):
    assert music.BASS_STEMS == frozenset({"bordun", "eldur"})
    for tid, name in STEMS:
        s = _samples(built, perc, tid, name)
        m = analysis.measure(s, loop=True)
        assert m["clipped"] == 0
        assert music.stem_checks(name, m, music.seam_jump(s)) == [], (tid, name)
        if name not in music.BASS_STEMS:
            assert m["above_300"] >= analysis.ABOVE_300_MIN, (tid, name, m["above_300"])


def test_state_mix_with_drone_under_0_dbfs(built):
    for tid in NEW_TRACKS:
        for state in music.track_states(tid):
            acc = music.state_mix(tid, state, pcm=built[tid])
            peak = max(abs(v) for v in acc)
            assert peak < FS, (tid, state, analysis.db(peak / FS))


def test_music_sits_under_sfx(built):
    """Eins og V15 (hraun í bardaga): hvert ástand laga svæða og Boss-laga, með drón
    hæðarinnar á sjálfgildum stillinga, er ≤ 4 dB undir flokki tíðra brellna."""
    from solhvorf.audio.dump import default_mix
    master, _sfx, music_vol = default_mix()
    for tid in ("is", "hellir", "boss_natttroll", "boss_jolakottur", "boss_gryla"):
        for state in music.track_states(tid):
            acc = music.state_mix(tid, state, pcm=built[tid], music=master * music_vol)
            m = analysis.measure(acc)
            assert m["dba50"] <= analysis.CLASSES["tid"] - 4.0, (tid, state, m["dba50"])


def test_badstofa_8_db_lower(built):
    bad = analysis.measure(music.state_mix("badstofa", "hvild", pcm=built["badstofa"],
                                           drone=None))["dba50"]
    ref = analysis.measure(music.state_mix("valmynd", "valmynd", pcm=built["valmynd"],
                                           drone=None))["dba50"]
    assert ref - bad == pytest.approx(8.0, abs=1.0), (ref, bad)


def test_builder_steps():
    for tid in NEW_TRACKS:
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
        assert set(b.pcm) == set(mt.stem_names(tid)) and set(b.perc) == set(mt.perc_names(tid))
        assert mi.cache_size() == 0


def test_same_track_same_samples(built, perc):
    for tid in NEW_TRACKS:
        b = music.MusicBuilder(tid)
        b.run()
        assert b.pcm == built[tid] and b.perc == perc[tid], tid


def test_snark_is_seeded_and_seamless():
    a = mi.snark(1.0)
    assert a == mi.snark(1.0, 11) and a != mi.snark(1.0, 12)
    assert max(abs(v) for v in a) == pytest.approx(1.0)
    assert len(a) == SR
    m = analysis.measure(list(a), loop=True)
    assert m["above_300"] > 0.9                      # band-pass smellir
    # sjálfgildi bordúns og hljóðfæra eru óbreytt frá V15
    assert mi.bordun(4.0, (38, 45)) == mi.bordun(4.0, (38, 45), 2, 0.28)
    assert mi.langspil(57, 1.0) == mi.run_steps(mi.langspil_steps(57, 1.0))


# ── Ástönd ─────────────────────────────────────────
def test_boss_state_gains():
    g = music.stem_gains
    for tid in ("boss_natttroll", "boss_jolakottur", "boss_gryla"):
        assert g(tid, "fasi1") == {"bordun": 1.0, "ostinato": 1.0, "lag": 0.0,
                                   "tvisongur": 0.0, "slagverk": 1.0}
        assert g(tid, "fasi2") == {"bordun": 1.0, "ostinato": 1.0, "lag": 1.0,
                                   "tvisongur": 0.0, "slagverk": 1.0}
        assert g(tid, "fasi3") == {"bordun": 1.0, "ostinato": 1.0, "lag": 1.0,
                                   "tvisongur": 0.8, "slagverk": 1.0}
        assert set(g(tid, "lok").values()) == {0.0}
        # yfirlögin gilda líka í Boss-bardaga
        assert g(tid, "fasi3", low=True) == {"bordun": 1.0, "ostinato": 1.0, "lag": 0.25,
                                             "tvisongur": 0.0, "slagverk": 1.0}
        assert g(tid, "fasi2", dark=True) == {"bordun": 0.6, "ostinato": 0.0, "lag": 0.0,
                                              "tvisongur": 0.0, "slagverk": 0.0}
        assert music.mix_gains(tid, "fasi2")["slagverk_2"] == 1.0
        assert music.track_states(tid) == ("fasi1", "fasi2", "fasi3")
        assert music.start_state(tid) == "fasi1"
    assert g("badstofa", "hvild") == {"eldur": 1.0, "raul": 1.0}
    assert g("dogun", "valmynd") == {"bordun": 1.0, "lag": 1.0, "tvisongur": 1.0,
                                     "langspil": 1.0}
    assert music.start_state("badstofa") == "hvild" and music.start_state("dogun") == "valmynd"
    assert music.start_state("is") == music.start_state("hellir") == "konnun"
    # V15 óbreytt
    assert g("valmynd", "hvild") == {"bordun": 1.0, "lag": 0.5, "tvisongur": 0.0}
    assert g("hraun", "bardagi") == {"bordun": 1.0, "lag": 1.0, "tvisongur": 0.6,
                                     "slagverk": 1.0}


def test_badstofa_is_own_track(built):
    a = _manager()
    try:
        _install(a, built, "badstofa")
        a.set_track("badstofa")
        _frames(a, 3)
        p = a.player
        assert p.want == "badstofa" and p.playing == "badstofa" and p.state == "hvild"
        assert [pygame.mixer.Channel(c).get_busy() for c in CH] == [True, True, False, False]
    finally:
        a.stop()


def _boss_fight(a, built, boss_id="natttroll", floor=1):
    tid = music.BOSS_TRACKS[boss_id]
    area = music.BIOME_TRACKS[floor]
    _install(a, built, area, tid)
    _emit(a, "floor_entered", biome=floor)
    _frames(a, 60)
    assert a.player.playing == area
    _emit(a, "boss_started", boss_id=boss_id, max_hp=100)
    return tid


def test_boss_track_takes_over_after_intro(built):
    a = _manager()
    try:
        tid = _boss_fight(a, built)
        p = a.player
        intro = BOSSES["natttroll"]["intro_ms"]
        assert a._boss_on is False                      # boss_layer fer ekki af stað
        assert a.counts.get("boss_intro") == 1
        assert p.base_state == "lok" and p.playing == "hraun"   # hraun dofnar í innkomu
        _frames(a, _ms_frames(intro) - 2)
        assert p.playing == "hraun" and p.want == "hraun"
        _frames(a, 4)
        assert p.playing == tid and a.track == tid and p.state == "fasi1"
        assert p.owns_perc_channel()
        ch1 = pygame.mixer.Channel(policy.BOSS_CHANNEL)
        stems = p.loaded[tid]
        assert ch1.get_sound() is stems["slagverk_1"]
        assert ch1.get_queue() is stems["slagverk_1"]
        for i, name in enumerate(mt.stem_names(tid)):
            assert pygame.mixer.Channel(CH[i]).get_sound() is stems[name]
        _frames(a, 60)
        mv = DEFAULT["music_volume"] * DEFAULT["master_volume"]
        assert ch1.get_volume() == pytest.approx(mv, abs=0.02)
        # fasar
        _emit(a, "boss_phase", boss_id="natttroll", phase=2)
        _frames(a, 1)
        assert p.state == "fasi2" and ch1.get_queue() is stems["slagverk_2"]
        _emit(a, "boss_phase", boss_id="natttroll", phase=3)
        _frames(a, 1)
        assert p.state == "fasi3" and ch1.get_queue() is stems["slagverk_3"]
        _frames(a, 120)
        assert p.gains == pytest.approx(music.stem_gains(tid, "fasi3"))
        # lýsisyfirlög gilda í Boss-bardaga
        _emit(a, "oil_changed", oil=10)
        assert p.state == "lagt"
        _emit(a, "oil_changed", oil=80)
        # Bossinn deyr: allt í 0 á 1 s, drónið eitt þar til floor_entered
        _emit(a, "boss_defeated", boss_id="natttroll", no_hit=False, oil_left=10)
        assert p.state == "lok"
        _frames(a, _ms_frames(1000) + 2)
        assert set(p.gains.values()) == {0.0}
        assert ch1.get_volume() == pytest.approx(0.0, abs=0.01)
        assert a.music == "drone_hraun"
        _emit(a, "room_cleared", index=9, seal=False, gate=False)
        assert p.state == "lok"
        _install(a, built, "is")
        _emit(a, "floor_entered", biome=2)
        _frames(a, 2)
        assert p.playing == "is" and p.state == "konnun" and not p.owns_perc_channel()
    finally:
        a.stop()


def test_boss_layer_when_track_not_ready(built):
    a = _manager()
    try:
        _install(a, built, "hraun")
        _emit(a, "floor_entered", biome=1)
        _frames(a, 30)
        assert not a.player.is_ready("boss_natttroll")
        _emit(a, "boss_started", boss_id="natttroll", max_hp=100)
        assert a._boss_on is True and a.music_state == "bardagi" and a.track == "hraun"
        ch1 = pygame.mixer.Channel(policy.BOSS_CHANNEL)
        assert ch1.get_sound() is a.sounds["boss_layer"]
        # lagið verður tilbúið í miðjum bardaga: boss_layer heldur allan bardagann
        _install(a, built, "boss_natttroll")
        _frames(a, _ms_frames(BOSSES["natttroll"]["intro_ms"]) + 60)
        assert a.track == "hraun" and a.player.playing == "hraun"
        assert ch1.get_sound() is a.sounds["boss_layer"]
        _emit(a, "boss_phase", boss_id="natttroll", phase=2)
        assert a.music_state == "bardagi"
    finally:
        a.stop()


def test_boss_phases_switch_percussion_on_bar(built):
    """Á alvöru sal: boss_phase 2 → næsti stofn í Channel(1).get_queue() er slagverk_2."""
    from pygame.math import Vector2
    from solhvorf.config import TILE
    from solhvorf.game import Game
    from solhvorf.states.run import RunState

    def tile_px(t):
        return Vector2((t[0] + 0.5) * TILE, (t[1] + 0.5) * TILE)

    game = Game(headless=True, audio=True)
    a = game.audio
    try:
        assert a.enabled and a.player is not None
        pygame.mixer.stop()
        assert a.load_all() == len(sounds.ALL_IDS)
        game.stack.switch(RunState(game), seed=WORLD["fallback_seed"])
        run = game.stack.top
        _install(a, built, "hraun", "boss_natttroll")
        phases = []
        game.events.subscribe("boss_phase", lambda **d: phases.append(d.get("phase")))
        game.step_frame(FIXED_DT, [])
        run.ctx.seals = 4
        for g in run.boss_gates:
            g.open()
        run._gates_changed()
        floor = run.floor
        tiles = [t for t in floor.boss_room.interior_tiles() if not floor.is_wall(*t)]
        gate = run.boss_gates[0].pos
        pos = tile_px(min(tiles, key=lambda t: (tile_px(t) - gate).length_squared()))
        run.player.pos = Vector2(pos)
        run.player.prev_pos = Vector2(pos)
        run.player.iframes_ms = 1e9
        n = 0
        while run.boss is None and n < 30:
            game.step_frame(FIXED_DT, [])
            n += 1
        assert run.boss is not None and run.ctx.boss_fight
        p = a.player
        for _ in range(_ms_frames(BOSSES["natttroll"]["intro_ms"]) + 10):
            run.player.iframes_ms = 1e9
            game.step_frame(FIXED_DT, [])
        assert p.playing == "boss_natttroll" and p.state == "fasi1"
        assert a.counts.get("sting_boss_natttroll") == 1
        ch1 = pygame.mixer.Channel(policy.BOSS_CHANNEL)
        stems = p.loaded["boss_natttroll"]
        assert ch1.get_queue() is stems["slagverk_1"]
        boss = run.boss
        boss.hp = boss.thresholds()[0]
        n = 0
        while 2 not in phases and n < 120:
            run.player.iframes_ms = 1e9
            game.step_frame(FIXED_DT, [])
            n += 1
        assert 2 in phases, phases
        assert p.state == "fasi2"
        assert ch1.get_queue() is stems["slagverk_2"]
        assert a._boss_on is False
    finally:
        a.stop()


# ── Minni og forsmíði ─────────────────────────────
class _FakeSound:
    def __init__(self, n):
        self.n = n

    def get_length(self):
        return self.n / SR


class _FakeBuilder:
    def __init__(self, tid):
        self.track_id = tid
        self.sounds = {n: _FakeSound(mt.stem_samples(tid, n)) for n in mt.stem_names(tid)}
        self.perc_sounds = {n: _FakeSound(mt.stem_samples(tid, n))
                            for n in mt.perc_names(tid)}


def test_max_three_tracks_loaded():
    assert music.MAX_LOADED == 3 and music.MAX_LOADED_BYTES == 10_000_000
    p = music.MusicPlayer(types.SimpleNamespace(clock_ms=0.0))
    peak = [0]

    def finish_queue():
        while p.queue:
            tid = p.queue.pop(0)
            p.builder = _FakeBuilder(tid)
            p._finish_build()
            assert len(p.loaded) <= music.MAX_LOADED, list(p.loaded)
            assert p.loaded_bytes() <= music.MAX_LOADED_BYTES, (list(p.loaded),
                                                                p.loaded_bytes())
            peak[0] = max(peak[0], p.loaded_bytes())
            assert p.loaded_bytes() == sum(mt.track_bytes(t) for t in p.loaded)

    def play(tid):
        p.set_track(tid)
        finish_queue()
        assert tid in p.loaded
        p.playing = tid

    p.set_track("valmynd")
    finish_queue()                                     # BUILD_ORDER
    assert list(p.loaded) == ["valmynd", "badstofa", "hraun"]
    play("badstofa")
    for floor in (1, 2, 3):
        play(music.BIOME_TRACKS[floor])
        p.prefetch(music.FLOOR_PREFETCH[floor])
        finish_queue()
        boss = music.BOSS_TRACKS[music.BIOME_BOSSES[floor]]
        assert boss in p.loaded
        if floor < 3:
            assert music.BIOME_TRACKS[floor + 1] in p.loaded
        play(boss)
        p.prefetch(music.BOSS_PREFETCH.get(boss, ()))
        finish_queue()
    assert "dogun" in p.loaded
    play("dogun")
    assert peak[0] <= 10_000_000
    # minni laganna (töflugildi V30, bæti; slagverk Boss-laga meðtalið)
    assert mt.track_bytes("is") == 3_351_600
    assert mt.track_bytes("hellir") == 3_307_500
    assert mt.track_bytes("badstofa") == 1_323_000


def test_loaded_bytes_real_sounds(built):
    a = _manager()
    try:
        _install(a, built, "hellir", "boss_gryla")
        assert a.player.loaded_bytes() == mt.track_bytes("hellir") + mt.track_bytes("boss_gryla")
    finally:
        a.stop()


def test_prefetch_order():
    assert music.BUILD_ORDER == ("valmynd", "badstofa", "hraun")
    assert music.FLOOR_PREFETCH == {1: ("boss_natttroll", "is"),
                                    2: ("boss_jolakottur", "hellir"), 3: ("boss_gryla",)}
    a = _manager()
    try:
        p = a.player
        assert p.queue == ["valmynd", "badstofa", "hraun"]
        _emit(a, "floor_entered", biome=1)
        assert p.queue == ["hraun", "boss_natttroll", "is"]
        _emit(a, "floor_entered", biome=2)
        assert p.queue == ["is", "boss_jolakottur", "hellir"]
        _emit(a, "floor_entered", biome=3)
        assert p.queue == ["hellir", "boss_gryla"]
        # smíði sem er hafin á lagi utan áætlunar víkur
        a.set_track("valmynd")
        _frames(a, 5)
        assert p.builder is not None and p.builder.track_id == "valmynd"
        _emit(a, "floor_entered", biome=1)
        assert p.builder is None and p.queue == ["hraun", "boss_natttroll", "is"]
        assert mi.cache_size() == 0
    finally:
        a.stop()


def test_gryla_track_prefetches_dogun(built):
    a = _manager()
    try:
        _boss_fight(a, built, "gryla", 3)
        _frames(a, _ms_frames(BOSSES["gryla"]["intro_ms"]) + 2)
        p = a.player
        assert p.playing == "boss_gryla"
        assert p.queue == ["dogun"] or (p.builder is not None
                                        and p.builder.track_id == "dogun")
    finally:
        a.stop()


def test_dogun_reuses_valmynd_stems(built):
    a = _manager()
    try:
        _install(a, built, "valmynd")
        p = a.player
        reuse = p._reuse("dogun")
        assert set(reuse) == {"bordun", "lag", "tvisongur"}
        b = music.MusicBuilder("dogun", make_sound=p._make_sound, reuse=reuse)
        b.run()
        assert set(b.pcm) == {"langspil"}
        for name in ("bordun", "lag", "tvisongur"):
            assert b.sounds[name] is p.loaded["valmynd"][name]
    finally:
        a.stop()


# ── Stingers ──────────────────────────────────────
def test_stinger_ids_and_recipes():
    assert v30_stingers.STING_IDS == STING_IDS
    i = sounds.SOUND_IDS.index(STING_IDS[0])                        # X31 (V37): raddir á eftir
    assert tuple(sounds.SOUND_IDS[i:i + len(STING_IDS)]) == STING_IDS
    assert not any(sounds.is_loop(s) for s in STING_IDS)
    for sid in ("victory", "game_over", "seal", "rune"):
        assert sid in sounds.SOUND_IDS                  # prófin festa listann
    for sid in STING_IDS:
        r = sounds.RECIPES[sid]
        assert r["layers"] == [] and "music" in r
        assert r["seconds"] == STING_SECONDS[sid]
        assert len(sounds.build(sid)) == int(SR * STING_SECONDS[sid])
        assert analysis.class_of(sid) in analysis.CLASSES
        assert policy.priority_of(sid) in (2, 3)


def test_stingers_pass_checks():
    metrics = analysis.measure_all()
    bad = {sid: analysis.checks(sid, metrics) for sid in STING_IDS}
    assert {sid: f for sid, f in bad.items() if f} == {}
    for sid in STING_IDS:
        s = sounds.build(sid)
        assert max(abs(v) for v in s) < CLIP and s[-1] == 0


@pytest.mark.parametrize("event,data,sid", [
    ("run_ended", {"result": "victory"}, "sting_sigur"),
    ("run_ended", {"result": "death"}, "sting_daudi"),
    ("room_cleared", {"index": 3, "seals": 1, "seal": True, "gate": False}, "sting_innsigli"),
    ("achievement_unlocked", {"achievement_id": "first_light"}, "sting_afrek"),
])
def test_stinger_events_play_exactly_one(event, data, sid):
    a = _manager()
    try:
        _emit(a, event, **data)
        assert a.counts == {sid: 1}
    finally:
        a.stop()


def test_seal_with_gate_keeps_gate_open():
    a = _manager()
    try:
        _emit(a, "room_cleared", index=3, seals=4, seal=True, gate=True)
        assert a.counts == {"gate_open": 1}
    finally:
        a.stop()


def test_sting_run_next_update():
    a = _manager()
    try:
        _emit(a, "run_started", weapon="atgeir", seed=1)
        assert a.counts == {}
        _frames(a, 1)
        assert a.counts == {"sting_run": 1}
        _frames(a, 120)
        assert a.counts == {"sting_run": 1}
    finally:
        a.stop()


def test_sting_haed_after_700_ms_from_floor_2():
    a = _manager()
    try:
        _emit(a, "run_started", weapon="atgeir", seed=1)
        _emit(a, "floor_entered", biome=1)
        _frames(a, 120)
        assert "sting_haed" not in a.counts             # 1. hæð: ekkert
        for biome, n in ((2, 1), (3, 2)):
            _emit(a, "floor_entered", biome=biome)
            assert a.counts.get("descend") == n
            _frames(a, int(0.65 / FRAME))
            assert a.counts.get("sting_haed", 0) == n - 1
            _frames(a, int(0.1 / FRAME) + 1)
            assert a.counts.get("sting_haed") == n
            _frames(a, 120)
    finally:
        a.stop()


@pytest.mark.parametrize("boss_id", BOSS_IDS)
def test_sting_boss_on_time(boss_id):
    a = _manager()
    try:
        _emit(a, "boss_started", boss_id=boss_id, max_hp=100)
        assert a.counts == {"boss_intro": 1}
        due = BOSSES[boss_id]["intro_ms"] - 2000
        _frames(a, int(due / 1000.0 / FRAME) - 1)
        assert f"sting_boss_{boss_id}" not in a.counts
        _frames(a, 2)
        assert a.counts.get(f"sting_boss_{boss_id}") == 1
        # stefið endar þegar bardaginn hefst
        assert due + STING_SECONDS[f"sting_boss_{boss_id}"] * 1000 == BOSSES[boss_id]["intro_ms"]
    finally:
        a.stop()


def test_delayed_cleared_by_stop_and_run_ended():
    a = _manager()
    try:
        _emit(a, "boss_started", boss_id="gryla", max_hp=100)
        assert a.pending()
        _emit(a, "run_ended", result="death")
        assert a.pending() == []
        _emit(a, "run_started", weapon="atgeir", seed=1)
        _emit(a, "floor_entered", biome=1)
        _emit(a, "floor_entered", biome=2)
        assert a.pending()
        a.stop()
        assert a.pending() == []
        _frames(a, 120)
        assert "sting_haed" not in a.counts and "sting_run" not in a.counts
    finally:
        a.stop()


def test_dogun_after_victory(built):
    a = _manager()
    try:
        _install(a, built, "hraun", "dogun")
        _emit(a, "floor_entered", biome=1)
        _frames(a, 60)
        _emit(a, "run_ended", result="victory", time_s=10.0)
        assert a.counts.get("sting_sigur") == 1 and "victory" not in a.counts
        _frames(a, int(3.9 / FRAME))
        assert a.track != "dogun"
        _frames(a, int(0.1 / FRAME) + 2)
        assert a.track == "dogun"
        _frames(a, 3)
        assert a.player.playing == "dogun" and a.player.state == "valmynd"
        # dauði: ekkert svar
        _emit(a, "floor_entered", biome=1)
        _frames(a, 60)
        _emit(a, "run_ended", result="death", time_s=10.0)
        _frames(a, int(5.0 / FRAME))
        assert a.track == "hraun" and a.music_state == "lok"
        # baðstofan á undan dogun: dogun fellur niður
        _emit(a, "run_ended", result="victory", time_s=10.0)
        _frames(a, 30)
        a.set_track("badstofa")
        _frames(a, int(5.0 / FRAME))
        assert a.track == "badstofa"
    finally:
        a.stop()


def test_build_all_time():
    best = None
    for _ in range(2):
        sounds.clear_cache()
        t = time.perf_counter()
        out = sounds.build_all()
        dt = time.perf_counter() - t
        best = dt if best is None else min(best, dt)
        assert set(STING_IDS) <= set(out)
    assert best <= 1.5, round(best, 3)


def test_pack_and_audio_modules_import_no_pygame():
    import subprocess
    import sys
    code = ("import sys; from solhvorf import content; content.ensure_loaded(); "
            "from solhvorf.content.packs import v30_stingers; "
            "from solhvorf.audio import sounds, music, music_instruments, analysis; "
            "sounds.build('sting_run'); print('pygame' in sys.modules)")
    out = subprocess.run([sys.executable, "-c", code], cwd=ROOT, capture_output=True,
                         text=True, timeout=120)
    assert out.returncode == 0, out.stderr
    assert out.stdout.strip() == "False"
