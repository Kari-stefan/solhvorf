"""Efnispakki V22 · Hljóð fyrir það sem þegir (PLAN-V3.md, V22; úttekt b, B4).

27 nýjar brellur og ein lykkja (`heartbeat`), skráð með `reg.sound(id, uppskrift,
events=…)` í röð töflunnar. `audio/sounds.py` bætir þeim aftan við grunnlistana
(`SOUND_IDS` 29 → 56, `LOOP_IDS` 4 → 5) og `AudioManager` tengir `events` (atburður,
sía) við hljóðið. Hljóð sem eru valin eftir gögnum atburðar (sveiflur, sérárásir,
innsigli og hlið, högg á Boss) hafa engan atburð hér: `audio.SOUND_RESOLVERS` velur þau
úr grunnlínum `EVENT_SOUNDS`, svo atburður spili nákvæmlega eitt hljóð. `descend`,
`heartbeat`, `pause_in` og `pause_out` spila hlustendur AudioManager og PauseState.

Lyklar uppskriftar umfram sounds.py: `"class"` (styrkflokkur, `analysis.CLASSES`),
`"priority"` og `"retrigger_ms"` (`policy`), `"bass"` (undanþegið 300 Hz-reglu
`analysis.checks`) og `"loop"` (lykkja, fer í `LOOP_IDS`). Uppskriftir, lengdir og vol
eru úr B4; vol er stillt svo dBA50 lendi í flokknum (± 2 dB) og frávik frá B4 eru merkt
„frávik“ hér að neðan (G2.29). Hvert hljóð með noise hefur eigið `"seed"` (201 …).

Engin pygame: aðeins config (tölur) er flutt inn.
"""

from ...config import AUDIO, MUSIC_LOOP_S

# ── Flokkar og forgangur (viðbót ritara, PLAN-V3.md V22) ──
UI, TID, HOGG, VIDVORUN, STORIR, UMBUN, HEIMUR, SMATT = (
    "ui", "tid", "hogg", "vidvorun", "storir", "umbun", "heimur", "smatt")

# ── Tölur sem B4 nefnir ekki (ákvarðanir coder V22) ──
KNIFE_HP_HZ = 2500           # „high-pass smellir“ Hnífakasts
KNIFE_CLICK_S = 0.025
KNIFE_EVERY_S = 0.035        # „35 ms bil“ milli upphafa smellanna
EMBER_LP_HZ = 1200           # snark Glóðarsteins
EMBER_AT_S = 0.05            # snarkið tekur við af `sling`
DODGE_HP_HZ = 3000
SPAWN_HP_HZ = 2000
GATE_RUMBLE_LP_HZ = 300
DESCEND_STEP_LP_HZ = 800
DESCEND_STEP_S = 0.12
BARREL_CLICK_S = 0.015
HIT_CLICK_HP_HZ = 3000       # eins og `hit` (sounds.HIT_CLICK_HP_HZ)
HIT_TAU_MS = 20
HEART_BEAT_S = 0.15          # hvor dynkur hjartsláttar
HEART_TAU_MS = 45
HEART_THUMPS_S = (0.0, 0.28)   # tveir dynkir í hverri sveiflu (B4)
HEART_PERIOD_S = 1.0           # ein sveifla = 1,0 s (B4)

# ── Frávik frá B4 svo analysis.checks standist (G2.29; skráð í skýrslu V22) ──
# heartbeat: 1,0 s sveifla B4 endurtekin 8 sinnum, svo lykkjan sé MUSIC_LOOP_S (8 s) eins og
# hinar fjórar (tests/test_audio.py::test_sound_lengths_in_samples: hver lykkja í LOOP_IDS
# er 176400 sýni). Hljómar eins í lykkju; minni 353 kB í stað 44 kB.
HEART_CYCLES = int(round(MUSIC_LOOP_S / HEART_PERIOD_S))
# lightbolt: sínus 880 → 1760 líktist `oil` (880 → 1320) 0,89; tíðnin + 20%.
LIGHTBOLT_HZ = (1056, 2112)
# pause_in: 660 → 440 og pause_out 440 → 660 eru eins í rófi og umslagi (líkindi 1,00);
# pause_in + 20%, pause_out óbreytt.
PAUSE_IN_HZ = (792, 528)
# ui_deny: square 220 Hz hefur aðeins 19% orku yfir 300 Hz (grunntónninn ber 81%);
# áttundaryfirtónn (440 Hz) bætist við.
UI_DENY_HARMONICS = ((2, 0.6),)


def _ceil_db(dbfs):
    """Þak uppskriftar ("ceiling") gefið sem toppur í dBFS (eins og sounds._ceil_db)."""
    return 10 ** (dbfs / 20) * 32768 / AUDIO["clip"]


# Þak mjúku klemmunnar (sounds.py: CEIL_*) á háværum hljóðum með noise- eða bassatoppum.
CEIL_VIDVORUN = _ceil_db(-4.0)   # lamp_out: 120 ms noise-toppar
CEIL_GATE = _ceil_db(-2.0)       # gate_open: tónarnir bera styrkinn (sbr. sounds.CEIL_INTRO)
CEIL_SLAM = _ceil_db(-3.5)       # gate_slam: noise og bassi saman
CEIL_HIT_BOSS = _ceil_db(-3.0)   # hit_boss: bassinn þarf meira rými en `hit` (−10,5)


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


# `swing` (sounds.py) og `sling` hér: grunnur `swing_sax3` og `ember`.
_SWING = _noise(filter=("bandpass", 1800, 600))
_SLING = [_noise(seconds=0.07, amp=0.5, filter=("highpass", 800, 2500)),
          _l("triangle", 500, 250, seconds=0.04, amp=0.5)]
# `hit` (sounds.py): grunnur `hit_boss`, sömu lög og hlutföll.
_HIT = [_noise(seconds=0.05, amp=0.6),
        _l("triangle", 330, 140, seconds=0.06, amp=0.3, sweep="exp", decay="exp",
           tau_ms=HIT_TAU_MS, attack_ms=1),
        _noise(seconds=0.015, amp=0.1, attack_ms=0, filter=("highpass", HIT_CLICK_HP_HZ))]
_BOOM_HARMONICS = ((2, 0.6), (3, 0.4), (4, 0.25))
# Hlutur bassalaga í blöndu (B4 gefur ekki hlutföll): bassinn heyrist ekki í
# fartölvuhátölurum, svo hann fær minni hlut en tónarnir og noise yfir 300 Hz (≥ 30% orku
# yfir 300 Hz, analysis.ABOVE_300_MIN).
BOOM_AMP = {"hit_boss": 0.2, "gate_open": 0.1, "gate_slam": 0.25, "descend": 0.2}
# hit_boss: „sínus 90 → 55 Hz með yfirtónum“; yfirtónar upp í 8 (720 → 440 Hz) svo höggið
# heyrist í fartölvu (≥ 30% orku yfir 300 Hz).
_BOSS_HARMONICS = ((2, 0.7), (3, 0.6), (4, 0.5), (5, 0.45), (6, 0.4), (7, 0.35), (8, 0.3))
GATE_SLAM_LP_HZ = 720        # frávik: B4 600 Hz + 20% (300 Hz-reglan)
_RUNE_UP = (880, 1108, 1318)             # `rune`-hljómurinn (440, 554, 659) áttund ofar
# 60 + 120 + 180 Hz (B4) og frávik: yfirtónar 360–600 Hz, því
# tests/test_v16_remix.py::test_audible_above_300_hz krefst ≥ 30% orku yfir 300 Hz af
# öllu nema drónunum þremur (analysis.BASS_LAYERS); "bass": True dugir aðeins checks().
_HEART_HARMONICS = ((2, 1.0), (3, 1.0), (6, 0.7), (7, 0.7), (8, 0.6), (9, 0.5), (10, 0.4))

SOUNDS = (
    # id, uppskrift, atburðir (atburður, sía)
    ("lamp_out", _r(0.6, 1.70, [
        _l("triangle", 440, 110, amp=0.5, filter=("lowpass", 2000, 200)),
        _noise(seconds=0.12, amp=0.5)], VIDVORUN, 3, seed=201, ceiling=CEIL_VIDVORUN),
     (("oil_empty", None),)),
    ("immune", _r(0.15, 0.855, [
        _l("square", 1245, seconds=0.07, amp=0.35),
        _l("square", 1320, seconds=0.07, amp=0.35),
        _l("sine", 196, seconds=0.12, amp=0.3)], HOGG, 2),
     ()),                                        # damage_blocked: grunnlína EVENT_SOUNDS
    ("sling", _r(0.08, 0.675, list(_SLING), TID, 1, seed=203),
     (("weapon_shot", None),)),
    ("swing_atgeir", _r(0.16, 0.40, [_noise(filter=("bandpass", 1200, 400))], TID, 1,
                        seed=204), ()),
    ("swing_sax3", _r(0.12, 0.60, [
        dict(_SWING, amp=0.5),
        _l("triangle", 330, 165, seconds=0.08, amp=0.5)], TID, 1, seed=205), ()),
    ("swing_stafur", _r(0.09, 0.38, [
        _noise(amp=0.5, filter=("bandpass", 3000, 1500)),
        _l("sine", 1320, 1760, amp=0.5)], TID, 1, seed=206), ()),
    ("knives", _r(0.12, 0.51, [
        _noise(seconds=KNIFE_CLICK_S, count=3, every=KNIFE_EVERY_S,
               filter=("highpass", KNIFE_HP_HZ))], TID, 1, seed=207), ()),
    ("ember", _r(0.20, 0.85, [
        dict(ly, amp=ly["amp"] * 0.5) for ly in _SLING] + [
        _noise(seconds=0.15, at=EMBER_AT_S, amp=0.5, filter=("lowpass", EMBER_LP_HZ))],
        TID, 1, seed=208), ()),
    ("lightbolt", _r(0.12, 0.27, [
        _l("sine", LIGHTBOLT_HZ[0], LIGHTBOLT_HZ[1], amp=0.8), _noise(amp=0.2)], TID, 1, seed=209), ()),
    ("clink", _r(0.03, 0.34, [
        _l("triangle", 2200, 1400, seconds=0.03, amp=0.5),
        _noise(seconds=0.015, amp=0.5)], SMATT, 0, seed=210, retrigger_ms=60),
     (("projectile_hit_wall", None),)),
    ("hit_boss", _r(0.12, 1.6, list(_HIT) + [
        _l("sine", 90, 55, seconds=0.12, amp=BOOM_AMP["hit_boss"],
           harmonics=_BOSS_HARMONICS)],
        HOGG, 2, seed=211, ceiling=CEIL_HIT_BOSS), ()),
    ("dodge", _r(0.06, 0.74, [
        _l("sine", 1568, 2093, seconds=0.06, amp=0.5),
        _noise(seconds=0.05, amp=0.5, filter=("highpass", DODGE_HP_HZ))],
        UMBUN, 1, seed=212, retrigger_ms=150),
     (("iframe_dodge", None),)),
    ("heart", _r(0.30, 0.54, [
        _l("sine", 392, seconds=0.09), _l("sine", 523, seconds=0.09, at=0.09),
        _l("sine", 659, seconds=0.09, at=0.18)], UMBUN, 1),
     (("healed", None),)),
    ("revive", _r(0.90, 1.50, [
        _noise(seconds=0.3, amp=0.5, attack_ms=280, decay=False, release_ms=20)] + [
        _l("sine", f, seconds=0.6, at=0.3, amp=0.5 / 3) for f in _RUNE_UP],
        STORIR, 3, seed=214),
     (("player_revived", None),)),
    ("step", _r(0.03, 0.525, [
        _noise(seconds=0.03, amp=0.5, filter=("lowpass", 900)),
        _l("sine", 110, 70, seconds=0.025, amp=0.5)], SMATT, 0, seed=215),
     (("player_step", None),)),
    ("ready", _r(0.035, 0.165, [_l("sine", 1320)], SMATT, 0),
     (("cooldown_ready", None),)),
    ("barrel", _r(0.25, 0.40, [
        _noise(seconds=BARREL_CLICK_S, amp=0.7, count=2, every=0.03,
               filter=("bandpass", 700)),
        _l("sine", 180, 90, seconds=0.12, amp=0.3),
        _l("sine", 880, 1320, seconds=0.12, at=0.13)], UMBUN, 1, seed=217), ()),
    ("chest", _r(0.60, 0.267, [
        _l("saw", 90, 140, seconds=0.2, lfo=(30.0, 0.8)),
        _l("sine", 1760, seconds=0.2, at=0.2), _l("sine", 2093, seconds=0.2, at=0.3),
        _l("sine", 2637, seconds=0.2, at=0.4)], UMBUN, 1), ()),
    ("seal", _r(0.45, 0.83, [
        _noise(seconds=0.08, amp=0.4)] + [
        _l("sine", f, amp=0.2) for f in (523, 784, 1046)], UMBUN, 2, seed=219), ()),
    ("gate_open", _r(1.2, 2.0, [
        _l("sine", 55, 110, amp=BOOM_AMP["gate_open"], harmonics=_BOOM_HARMONICS,
           attack_ms=100),
        _noise(amp=0.1, filter=("lowpass", GATE_RUMBLE_LP_HZ), attack_ms=100),
        _l("sine", 392, amp=0.35, attack_ms=300), _l("sine", 587, amp=0.35, attack_ms=300)],
        STORIR, 3, seed=220, ceiling=CEIL_GATE), ()),
    ("gate_slam", _r(0.30, 2.4, [
        _noise(seconds=0.25, amp=0.8, filter=("lowpass", GATE_SLAM_LP_HZ)),
        _l("sine", 70, 40, amp=BOOM_AMP["gate_slam"], harmonics=_BOOM_HARMONICS)],
        STORIR, 3, seed=221, ceiling=CEIL_SLAM), ()),   # gates_closed: grunnlína
    ("descend", _r(0.70, 0.96, [
        _noise(seconds=DESCEND_STEP_S, amp=0.8, count=4, every=0.18,
               filter=("lowpass", DESCEND_STEP_LP_HZ)),
        _l("sine", 220, 110, amp=BOOM_AMP["descend"])], HEIMUR, 2, seed=222), ()),
    ("spawn", _r(0.18, 1.03, [
        _noise(amp=0.6, attack_ms=160, decay=False, release_ms=20,
               filter=("highpass", SPAWN_HP_HZ)),
        _l("sine", 220, 330, amp=0.4)], HEIMUR, 2, seed=223, retrigger_ms=120),
     (("enemy_spawned", None),)),
    ("buy", _r(0.25, 0.35, [
        _l("sine", 2093, seconds=0.11), _l("sine", 1568, seconds=0.11, at=0.07),
        _l("sine", 1319, seconds=0.11, at=0.14),
        _noise(seconds=0.02, amp=0.3)], UMBUN, 1, seed=224),
     (("purchase", None),)),
    ("ui_deny", _r(0.12, 0.30, [
        _l("square", 220, seconds=0.045, count=2, every=0.07,
           harmonics=UI_DENY_HARMONICS)], UI, 1),
     (("purchase_failed", None),)),
    ("pause_in", _r(0.06, 0.29, [_l("sine", PAUSE_IN_HZ[0], PAUSE_IN_HZ[1])], UI, 1), ()),
    ("pause_out", _r(0.06, 0.34, [_l("sine", 440, 660)], UI, 1), ()),
    ("heartbeat", {"seconds": MUSIC_LOOP_S, "vol": 0.35, "loop": True, "bass": True,
                   "layers": [_l("sine", 60, seconds=HEART_BEAT_S, at=at, amp=1 / 3,
                                 attack_ms=3, decay="exp", tau_ms=HEART_TAU_MS,
                                 harmonics=_HEART_HARMONICS, count=HEART_CYCLES,
                                 every=HEART_PERIOD_S)
                              for at in HEART_THUMPS_S]},
     ()),
)
SOUND_ORDER = tuple(sid for sid, _recipe, _events in SOUNDS)


def register(reg):
    for sid, recipe, events in SOUNDS:
        reg.sound(sid, recipe, events=events)
