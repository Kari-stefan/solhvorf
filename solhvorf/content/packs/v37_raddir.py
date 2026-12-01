"""Efnispakki V37 · Raddir vera og Bossa (PLAN-V3.md, V37; úttekt B6).

21 ný hljóð og ein lykkja, skráð með `reg.sound(id, uppskrift)` í röð töflunnar.
`audio/sounds.py` bætir þeim aftan við (`SOUND_IDS` 65 → 86, `LOOP_IDS` 5 → 6). Ekkert
þeirra hefur atburð hér: `AudioManager` velur þau úr gögnum atburða (`audio/voices.py`):
`telegraph(source_id)` → `tg_*`, FEEL `enemy_die(enemy_id)` → `die_*`, `enemy_alerted` →
`v_*`, `boss_attack(boss_id, pattern)` → árásarhljóð, FEEL `boss_phase(boss_id="gryla")` →
`cackle`, `shadow_near` → `shadow_warn`, og `set_shadow(fjarlægð)` → `v_skuggabaldur` á
rás 7. Svo spilar hver atburður áfram nákvæmlega eitt hljóð.

Sameiginlegi hausinn: fyrstu 60 ms (1323 sýni) allra sex `tg_*` eru sama lagið, square
440 Hz í 60 ms (fyrra píp `telegraph`), með sama vol og þaki; halinn byrjar við 0,06 s.
vol tg_* er því það sama og á `telegraph` og styrkur halans er stilltur með amp laganna.
Aðrar uppskriftir: vol stillt svo dBA50 lendi í flokki (`analysis.CLASSES`, ± 2 dB).
Hvert hljóð með noise hefur eigið `"seed"` (301 …).

Frávik frá töflu V37 (svo prófin sem eru til og `analysis.checks` standist):
- `v_skuggabaldur` er 8,0 s (1,0 s sveifla × 8; taflan: 2,0 s), því `tests/test_audio.py::
  test_sound_lengths_in_samples` krefst 176400 sýna af hverri lykkju í `loop_ids` (sama
  og heartbeat í V22). Urrið er sagað 55 Hz sem samlagning yfirtóna (í stað síu á saw),
  svo hver sveifla gangi upp og lykkjan sé samskeytalaus; yfirtónar upp í 14 bera
  ≥ 30% orkunnar yfir 300 Hz („hækka má síuna“, viðmið V37).
- `tg_*` fá EKKI 2 tilbrigði: `tests/test_v22_variants.py::test_variants_not_in_sounds`
  festir mengi hljóða með tilbrigði (`set(audio.variants) == PLAN_VARIANTS`).
- Bassahljóð (`v_haugbui`, `slam`, `rock`, `v_thorgeirsboli`, `shadow_warn`) fá yfirtóna svo
  ≥ 30% orkunnar sé yfir 300 Hz (`tests/test_v16_remix.py::test_audible_above_300_hz`).

Engin pygame: aðeins config (tölur) er flutt inn.
"""

from ...config import AUDIO

CLIP = AUDIO["clip"]
VIDVORUN, HEIMUR, HOGG, STORIR = "vidvorun", "heimur", "hogg", "storir"
TG_PRIORITY, VOICE_PRIORITY, HIT_PRIORITY, BIG_PRIORITY = 3, 2, 2, 3
VOICE_RETRIGGER_MS = 5000            # v_*: mest einu sinni á 5 s per tegund (voices.py)

# ── Sameiginlegi hausinn ──
HEAD_S = 0.06
HEAD_HZ = 440
TG_VOL = 0.499                        # sama og telegraph (sounds.py): hausinn = fyrra pípið
HEAD = {"kind": "square", "f0": HEAD_HZ, "seconds": HEAD_S}

# ── Tölur sem B6 nefnir ekki (ákvarðanir coder V37) ──
SPIRIT_BREATH_HP_HZ = 2000
BRUTE_LP_HZ = 2400
BRUTE_GRIT_HZ = 800                   # urg ofan á sögina (≥ 30% yfir 300 Hz)
BEAST_BP_HZ = 500
THIEF_TICK_S = 0.012
THIEF_TICK_EVERY_S = 0.04
BOSS_PIP_AT_S = 0.20                  # seinna píp tg_boss
UTBURDUR_PEAK_S = 0.25                # væl: 880 → 1320 Hz á 0,25 s, svo → 700 Hz
VOICE_XFADE_MS = 25
HURD_LP_HZ = 800
NYKUR_SPLIT_S = 0.15
NYKUR_WATER_LP_HZ = 1500
NYKUR_WATER_LFO = (11.0, 0.8)
BOLI_LP_HZ = 1400
BOLI_LFO = (9.0, 0.5)
HAUG_LP_HZ = 200
TILBERI_SUCK_S = 0.13
TILBERI_EVERY_S = 0.16
DIE_SPIRIT_HP_HZ = 2500
DIE_BEAST_BITE_HP_HZ = 1500         # stutt bit ofan á fallið (≥ 30% yfir 300 Hz)
SLAM_LP_HZ = 1600
ROCK_BP_HZ = (1400, 450)             # frávik: 900 → 300 líktist gate_slam (0,87)
ROCK_HIT_S = 0.12                     # grjót: tveir skellir
ROCK_EVERY_S = 0.18
POUNCE_HP_HZ = (3000, 6000)
JUMP_HP_HZ = (2000, 600)
DARKNESS_DETUNE = (1.0, 1.06, 0.94)  # saw-klasi: þrjár sagir
CACKLE_PIPS = 5
CACKLE_HZ = (660, 440)
CACKLE_PIP_S = 0.07
CACKLE_EVERY_S = 0.095

# shadow_warn: fjórir 2 s kaflar (styrkur, púlsar)
SHADOW_SECTIONS = ((0.4, 2), (0.6, 3), (0.8, 4), (1.0, 6))
SHADOW_SECTION_S = 2.0
SHADOW_PULSE_S = 0.24
SHADOW_LP_HZ = 1500

# v_skuggabaldur: urr (saw 55 Hz → yfirtónar), 6 Hz LFO, 2 s sveifla × 4 = 8 s
GROWL_HZ = 55
GROWL_PERIOD_S = 1.0                  # 55 Hz og 6 Hz ganga upp í 1 s (smíðað einu sinni)
GROWL_SECONDS = 8.0                   # MUSIC_LOOP_S (sjá frávik að ofan)
GROWL_LFO = (6.0, 0.7)
GROWL_HARMONICS = ((2, 0.70), (3, 0.50), (4, 0.40), (5, 0.35), (6, 0.5), (8, 0.55),
                   (10, 0.55), (12, 0.5), (14, 0.45))
# kósínusfasi (0,25 sveifla) á yfirtónum: samskeytin eru í hágildi, svo s[-1] ≈ s[0]
# (sounds.DRONE_HARMONIC_PHASE)
GROWL_HARMONICS = tuple((k, a, 0.25) for k, a in GROWL_HARMONICS)

BOOM_HARMONICS = ((2, 0.7), (3, 0.6), (4, 0.5), (5, 0.45), (6, 0.4), (7, 0.35), (8, 0.3))
SLAM_HARMONICS = BOOM_HARMONICS + ((10, 0.3), (12, 0.25), (14, 0.2))
# v_haugbui: 49, 98 og 147 Hz eru 1., 2. og 3. yfirtónn 49 Hz: eitt lag með yfirtónum
HAUG_HARMONICS = ((2, 1.0), (3, 0.8), (4, 0.5), (6, 0.5), (7, 0.7), (8, 0.7), (10, 0.65),
                  (12, 0.6), (14, 0.5))


def _ceil_db(dbfs, clip=CLIP):
    """Þak uppskriftar ("ceiling") gefið sem toppur í dBFS (eins og sounds._ceil_db)."""
    return 10 ** (dbfs / 20) * 32768 / clip


CEIL_BOOM = _ceil_db(-3.0)            # slam, rock: bassi og noise saman
CEIL_DARK = _ceil_db(-3.0)            # darkness: sagirnar þrjár leggjast saman


def _l(kind, f0=0.0, f1=None, **kw):
    layer = {"kind": kind, "f0": f0}
    if f1 is not None:
        layer["f1"] = f1
    layer.update(kw)
    return layer


def _noise(**kw):
    return _l("noise", **kw)


def _r(seconds, vol, layers, cls, priority, **kw):
    recipe = {"seconds": seconds, "vol": vol, "layers": layers, "class": cls,
              "priority": priority}
    recipe.update(kw)
    return recipe


def _tg(seconds, tail, **kw):
    """Viðvörun: hausinn (0–60 ms) + halinn (lög sem byrja við HEAD_S eða síðar)."""
    layers = [dict(HEAD)]
    for layer in tail:
        layer = dict(layer)
        layer["at"] = max(HEAD_S, layer.get("at", HEAD_S))
        layers.append(layer)
    return _r(seconds, TG_VOL, layers, VIDVORUN, TG_PRIORITY, **kw)


def _voice(seconds, vol, layers, **kw):
    return _r(seconds, vol, layers, HEIMUR, VOICE_PRIORITY,
              retrigger_ms=VOICE_RETRIGGER_MS, **kw)


def _shadow_layers():
    out = []
    for k, (strength, pulses) in enumerate(SHADOW_SECTIONS):
        at = k * SHADOW_SECTION_S
        every = SHADOW_SECTION_S / pulses
        common = {"seconds": SHADOW_PULSE_S, "at": at, "count": pulses, "every": every,
                  "attack_ms": 8, "decay": "exp", "tau_ms": 70}
        out.append(_l("sine", 55, amp=0.15 * strength, harmonics=((2, 0.5), (3, 0.3)),
                      **common))
        out.append(_l("saw", 110, amp=0.35 * strength, filter=("lowpass", SHADOW_LP_HZ),
                      **dict(common, decay=True, tau_ms=None)))
        out.append(_l("sine", 220, amp=0.5 * strength,
                      harmonics=((2, 0.8), (3, 0.6), (4, 0.5), (5, 0.5), (6, 0.4), (8, 0.3)),
                      **common))
    return out


def _cackle_layers():
    f0, f1 = CACKLE_HZ
    step = (f0 - f1) / (CACKLE_PIPS - 1)
    return [_l("square", f0 - step * k, f0 - step * k - step * 0.5, seconds=CACKLE_PIP_S,
               at=k * CACKLE_EVERY_S, amp=1.0) for k in range(CACKLE_PIPS)]


SOUNDS = (
    # ── Viðvaranir eftir flokki (sameiginlegur haus) ──
    ("tg_spirit", _tg(0.22, [
        _l("sine", 660, 440, seconds=0.16, amp=0.75, lfo=(12.0, 0.6)),
        _noise(seconds=0.16, amp=0.25, filter=("highpass", SPIRIT_BREATH_HP_HZ),
               attack_ms=40)], seed=301)),
    ("tg_brute", _tg(0.25, [
        _l("saw", 110, 82, seconds=0.19, amp=1.5, filter=("lowpass", BRUTE_LP_HZ)),
        _noise(seconds=0.12, amp=1.4, filter=("bandpass", BRUTE_GRIT_HZ))], seed=313)),
    ("tg_beast", _tg(0.24, [
        _noise(seconds=0.16, amp=1.5, filter=("bandpass", BEAST_BP_HZ)),
        _l("triangle", 180, 240, seconds=0.16, amp=1.5)], seed=302)),
    ("tg_ranged", _tg(0.18, [_l("triangle", 330, 660, seconds=0.12, amp=1.9)])),
    ("tg_thief", _tg(0.16, [
        _l("square", 1320, seconds=THIEF_TICK_S, amp=0.6, count=2,
           every=THIEF_TICK_EVERY_S, at=0.07, attack_ms=1)])),
    ("tg_boss", _tg(0.30, [
        _l("saw", 82, 55, seconds=0.24, amp=1.4),
        _l("square", HEAD_HZ, seconds=HEAD_S, amp=1.6, at=BOSS_PIP_AT_S)])),
    # ── Einkennishljóð (enemy_alerted) ──
    ("v_utburdur", _voice(0.60, 0.253, [
        _l("sine", 880, 1320, seconds=UTBURDUR_PEAK_S, lfo=(7.0, 0.5), attack_ms=30,
           decay=False, release_ms=VOICE_XFADE_MS),
        _l("sine", 1320, 700, seconds=0.60 - UTBURDUR_PEAK_S + 0.02,
           at=UTBURDUR_PEAK_S - 0.02, lfo=(7.0, 0.5), attack_ms=VOICE_XFADE_MS)])),
    ("v_hurdaskellir", _voice(0.35, 0.9, [
        _noise(amp=0.6, filter=("lowpass", HURD_LP_HZ), decay_power=3.0, attack_ms=1),
        _l("sine", 90, amp=0.4, harmonics=BOOM_HARMONICS, decay_power=2.0, attack_ms=1)],
        seed=303)),
    ("v_nykur", _voice(0.40, 0.56, [
        _l("triangle", 500, 900, seconds=NYKUR_SPLIT_S, amp=0.6, decay=False,
           release_ms=VOICE_XFADE_MS),
        _l("triangle", 900, 300, seconds=0.40 - NYKUR_SPLIT_S + 0.02, amp=0.6,
           at=NYKUR_SPLIT_S - 0.02, attack_ms=VOICE_XFADE_MS),
        _noise(amp=0.6, filter=("lowpass", NYKUR_WATER_LP_HZ), lfo=NYKUR_WATER_LFO)],
        seed=304)),
    ("v_thorgeirsboli", _voice(0.90, 1.14, [
        _l("saw", 98, 73, filter=("lowpass", BOLI_LP_HZ), lfo=BOLI_LFO, attack_ms=80,
           amp=0.6),
        _l("sine", 392, 292, amp=0.4, lfo=BOLI_LFO, attack_ms=80,
           harmonics=((2, 0.5), (3, 0.3)))])),
    ("v_haugbui", _voice(0.70, 0.41, [
        _noise(amp=0.3, filter=("lowpass", HAUG_LP_HZ), attack_ms=60),
        _l("sine", 49, amp=0.7, harmonics=HAUG_HARMONICS, attack_ms=60)], seed=305)),
    ("v_tilberi", _voice(0.30, 0.65, [
        _noise(seconds=TILBERI_SUCK_S, count=2, every=TILBERI_EVERY_S,
               filter=("bandpass", 1500, 400), attack_ms=20)], seed=306)),
    # ── Skuggabaldur nálgast ──
    ("shadow_warn", _r(8.0, 1.2, _shadow_layers(), VIDVORUN, TG_PRIORITY,
                        ceiling=CEIL_BOOM)),
    # ── Dauði eftir flokki ──
    ("die_spirit", _r(0.30, 0.6, [
        _noise(amp=0.5, filter=("highpass", DIE_SPIRIT_HP_HZ), decay_power=2.0),
        _l("sine", 880, 1760, amp=0.5)], HOGG, HIT_PRIORITY, seed=307)),
    ("die_beast", _r(0.25, 1.9, [
        _noise(amp=0.35, filter=("bandpass", 600, 200), decay_power=2.0),
        _l("triangle", 300, 120, amp=0.3, decay_power=2.0),
        _noise(seconds=0.07, amp=0.35, filter=("highpass", DIE_BEAST_BITE_HP_HZ))], HOGG, HIT_PRIORITY, seed=308)),
    # ── Árásarhljóð Bossa (boss_attack) ──
    ("slam", _r(0.25, 1.03, [
        _l("sine", 70, 35, amp=0.3, harmonics=SLAM_HARMONICS, attack_ms=2),
        _noise(amp=0.7, filter=("lowpass", SLAM_LP_HZ), decay_power=2.0, attack_ms=2)],
        HOGG, HIT_PRIORITY, seed=309, ceiling=CEIL_BOOM)),
    ("rock", _r(0.36, 0.90, [
        _noise(seconds=ROCK_HIT_S, count=2, every=ROCK_EVERY_S, amp=0.6,
               filter=("bandpass",) + ROCK_BP_HZ),
        _l("sine", 120, 60, amp=0.3, harmonics=BOOM_HARMONICS)],
        HOGG, HIT_PRIORITY, seed=310, ceiling=CEIL_BOOM)),
    ("pounce", _r(0.20, 0.67, [
        _noise(filter=("highpass",) + POUNCE_HP_HZ, attack_ms=30)],
        HOGG, HIT_PRIORITY, seed=311)),
    ("shadow_jump", _r(0.35, 0.93, [
        _noise(amp=0.5, filter=("highpass",) + JUMP_HP_HZ),
        _l("sine", 440, 110, amp=0.5)], HOGG, HIT_PRIORITY, seed=312)),
    ("darkness", _r(0.80, 2.1, [
        _l("saw", 300 * d, 150 * d, amp=1 / 3, attack_ms=60) for d in DARKNESS_DETUNE],
        STORIR, BIG_PRIORITY, ceiling=CEIL_DARK)),
    ("cackle", _r(0.50, 0.8, _cackle_layers(), STORIR, BIG_PRIORITY)),
    # ── Lykkja: urr Skuggabaldurs (rás 7) ──
    ("v_skuggabaldur", {
        "seconds": GROWL_SECONDS, "vol": 0.45, "loop": True,
        "layers": [_l("sine", GROWL_HZ, seconds=GROWL_PERIOD_S, amp=1 / 3,
                      harmonics=GROWL_HARMONICS, lfo=GROWL_LFO, attack_ms=0, decay=False,
                      count=int(round(GROWL_SECONDS / GROWL_PERIOD_S)),
                      every=GROWL_PERIOD_S)]}),
)
SOUND_ORDER = tuple(sid for sid, _recipe in SOUNDS)


def register(reg):
    for sid, recipe in SOUNDS:
        reg.sound(sid, recipe)
