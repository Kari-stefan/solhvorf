"""Efnispakki V45 · Umhverfishljóð, ducking og staðsett hljóð (PLAN-V3.md, V45; úttekt B7,
B8 og B10).

Fjórar lykkjur (`LOOP_IDS` 6 → 10) og eitt hljóð (`kirkjuklukka`, viðbót aðallotu: klukka
Djáknans), skráð með `reg.sound(id, uppskrift)`. `AudioManager` (`audio/audio.py`) spilar
lykkjurnar á fráteknum rásum: lykkja svæðisins á rás 6 (`floor_entered` 1/2/3 →
`amb_hraun` / `amb_is` / `amb_hellir`; `set_track("badstofa")` → `amb_badstofa`) og snarkið
`amb_badstofa` líka á rás 8 eftir fjarlægð næsta logandi eldstæðis (`set_fire_distance`).
`kirkjuklukka` spilast á `bell_rung` (V34), staðsett (`play_at`) þegar atburðurinn ber `pos`.

Skurður (röð pakkalýsingar, liður 1): `amb_eldur` er ekki sérstakt hljóð. Uppskrift þess
(2 s snark) og `amb_badstofa` (snark) eru sama hljóðið, og hver 8 s lykkja kostar ≈ 8–10 ms
í `sounds.build_all()` (umbreyting 176400 sýna í `Synth.to_int16`), sem fór annars yfir
1,0 s (`tests/test_v16_remix.py::test_build_all_time`). Rás 8 og eldstæðin haldast.

Lykkjurnar eru allar MUSIC_LOOP_S (8 s, 176400 sýni) því `tests/test_audio.py::
test_sound_lengths_in_samples` krefst þess af hverri lykkju í talnaskránni. Smíðatíminn er
hafður lítill með stuttum grunni sem er endurtekinn (`count`/`every` í Synth: lagið er
reiknað einu sinni og lagt niður mörgum sinnum) og stökum atvikum (bubblur, brestir,
dropar, smellir) sem eru stutt lög. Tímar atvika koma úr `random.Random(fast fræ)` við
innflutning, svo lykkjan er eins í hverri keyrslu.

Styrkur: lykkjurnar hafa engan `"class"` (lykkjur hafa engan flokk,
`tests/test_v07_analysis.py::test_classes_and_tables`); vol er stillt svo dBA50 lendi í
flokknum `umhverfi` (−32 dBA ± 2, `analysis.CLASSES`), sem `tests/test_v45_ambience.py`
mælir. Rásin fær sfx × master eins og brellur.

`amb_badstofa` er snark eins og `eldur` í laginu `badstofa` (V30,
`music_instruments.snark`): sömu tölur (SNARK_*) og sama slembiröð `random.Random(11)`
(sama röð kalla og `snark_steps`, svo smellirnir falla á sömu tíma, með sömu lengd og
styrk), fyrstu 2 s endurteknar × 4. Smellirnir eru smíðaðir í Synth (band-pass noise með
veldisfalli), því `sounds.build` smíðar lykkjur aðeins úr uppskriftum Synth
(`tests/test_v16_remix.py::test_sfx_gain_in_samples_not_channel`).

Stillingin `mono` (B10): `settings.mono = False` og rofinn „Einóma“ í flipanum „Aðgengi“
(`config.SETTINGS_ROWS_EXTRA`, leið V19; `states/settings.py` breytist ekki).

Flytur hvorki inn pygame né annað úr leiknum (X17): aðeins config og staðalsafnið.
"""

import random

from ...config import AUDIO, MUSIC_LOOP_S

SR = AUDIO["sample_rate"]
L = float(MUSIC_LOOP_S)
LOOP = {"attack_ms": 0, "decay": False}        # grunnur lykkju: ekkert umslag

AMB_HRAUN, AMB_IS, AMB_HELLIR = "amb_hraun", "amb_is", "amb_hellir"
AMB_BADSTOFA = "amb_badstofa"
BELL_ID = "kirkjuklukka"
BELL_EVENT = "bell_rung"
LOOP_ORDER = (AMB_HRAUN, AMB_IS, AMB_HELLIR, AMB_BADSTOFA)

# ── Tölur snarksins (sömu og music_instruments.SNARK_*, V30) ──
SNARK_SEED = 11
SNARK_RATE_HZ = 6.0
SNARK_CLICK_S = (0.004, 0.014)
SNARK_AMP = (0.2, 1.0)
SNARK_TAU_MS = 3.5
SNARK_BP_HZ = 2000             # Synth hefur eina síu á lag: band-pass um miðju 900–4500 Hz

# ── Tölur sem B7 nefnir ekki (ákvarðanir coder V45) ──
TILE_S = 1.0                   # grunnur endurtekinn: 1 s × 8
HRAUN_LP_HZ = 250
HRAUN_HP_HZ = 2000             # high-pass noise (viðbót ritara í töflunni) …
HRAUN_HP_AMP = 0.15            # … amp 0,15
# Hraunið „andar“: 1 Hz LFO á low-pass grunninum (gengur upp í 1 s grunninn). Án hans
# líktist lykkjan shadow_warn (V37, líka 8 s og bassi) 0,86 > 0,85 (analysis.checks).
HRAUN_LFO = (1.0, 0.5)
HRAUN_BUBBLES = 5               # á 4 s mynstri (× 2)
HRAUN_BUBBLE_S = 0.09
HRAUN_BUBBLE_HZ = (80, 160)
HRAUN_BUBBLE_AMP = 0.8
# „band-pass noise 400 → 900“: bandið 400–900 Hz, Synth band-pass hefur eina miðju, svo
# miðjan er √(400 × 900) = 600 Hz; hægur LFO á styrk sem gengur upp í grunninn.
IS_BP_HZ = 600
IS_TILE_S = 1.0
IS_LFO = (1.0, 0.4)            # 1 Hz: ein sveifla á 1 s grunni
IS_CRACKS = 3                  # á 4 s mynstri (× 2)
IS_CRACK_S = 0.05
IS_CRACK_AMP = 1.6
IS_CRACK_TAU_MS = 12
IS_CRACK_HP_HZ = 2500
HELLIR_DROPS = 5               # á 4 s mynstri (× 2)
HELLIR_DROP_S = 0.03
HELLIR_DROP_HZ = (1800, 1200)
HELLIR_ECHO = (0.19, 0.45, 0.55)   # (seinkun s, endurgjöf, styrkur), eins og Synth "echo"
HELLIR_TAPS = 3
# Atvik (bubblur, brestir, dropar) eru 4 s mynstur endurtekið × 2 (eins og grunnurinn 1 s ×
# 8): öll 8 s lykkjan er þá tvær eins helmingar og Synth.to_int16 umbreytir aðeins öðrum
# (V45, smíðatími). Atvikin endurtaka sig á 4 s fresti.
PATTERN_S = 4.0
PATTERN_N = int(round(MUSIC_LOOP_S / PATTERN_S))
EVENT_MARGIN_S = 0.05          # atvik byrja eftir 0,05 s og enda fyrir lok (samskeyti)
SNARK_TILE_S = 2.0             # 2 s snark (B7: amb_eldur) endurtekið × 4

# Fræ: noise Synth (uppskrift "seed", valið svo samskeytin séu < 2% af toppi) og tímar
# atvika (random.Random); hvert hljóð sitt
SEEDS = {AMB_HRAUN: 4502, AMB_IS: 4522, AMB_HELLIR: 4503, AMB_BADSTOFA: 4504,
         BELL_ID: 4506}
EVENT_SEEDS = {AMB_HRAUN: 4501, AMB_IS: 4512, AMB_HELLIR: 4503}
# vol: dBA50 lykknanna í flokknum umhverfi (−32 ± 2); klukkan í storir (−12 ± 2)
VOLS = {AMB_HRAUN: 0.117, AMB_IS: 0.0715, AMB_HELLIR: 0.0595, AMB_BADSTOFA: 0.254,
        BELL_ID: 1.0}

# ── kirkjuklukka: eitt högg með löngum eftirhljómi ──
BELL_S = 1.6
BELL_HZ = 220
BELL_PARTIALS_LOW = ((2, 3.0), (3, 2.4))     # 2,0 og 3,0 × 220 Hz
BELL_HUM_TAU_MS = 520
BELL_HUM_S = 1.2                              # grunnlagið (smíðatími: 1,6 → 1,2 s)
BELL_HIGH_S = (0.45, 0.25)                     # 2,4 og 4,2 × 220 Hz: styttri
BELL_HIGH_TAU_MS = (240, 140)
BELL_STRIKE_S = 0.02
BELL_STRIKE_HP_HZ = 3000
BELL_PRIORITY = 3


def _l(kind, f0=0.0, f1=None, **kw):
    layer = {"kind": kind, "f0": f0}
    if f1 is not None:
        layer["f1"] = f1
    layer.update(kw)
    return layer


def _noise(**kw):
    return _l("noise", **kw)


def _tile(layer, tile_s=TILE_S):
    """Grunnlag af lengd tile_s lagt niður L / tile_s sinnum (samskeytalaust)."""
    n = int(round(L / tile_s))
    return dict(layer, seconds=tile_s, count=n, every=tile_s)


def _times(seed, count, length_s, total=PATTERN_S, margin=EVENT_MARGIN_S):
    """count tímar (raðaðir) atvika af lengd length_s innan [margin, total − length_s −
    margin], úr random.Random(seed)."""
    rng = random.Random(seed)
    hi = total - length_s - margin
    return sorted(round(rng.uniform(margin, hi), 4) for _ in range(count))


def snark_clicks(seconds, seed=SNARK_SEED):
    """[(tími s, lengd s, styrkur)] smella eldsnarks á `seconds` s: sama röð kalla á
    random.Random(seed) og music_instruments.snark_steps (expovariate, lengd, styrkur, m
    sýni af noise), svo smellirnir falla á sömu tíma. Smellur sem næði út fyrir lokin er
    sleppt (snark vefur hann um lykkjuna; hér þarf samskeytin hrein)."""
    rng = random.Random(seed)
    out = []
    t = rng.expovariate(SNARK_RATE_HZ)
    while t < seconds:
        m = int(SR * rng.uniform(*SNARK_CLICK_S))
        amp = rng.uniform(*SNARK_AMP)
        for _ in range(m):
            rng.random()
        if t + m / SR < seconds - 1.0 / SR:
            out.append((round(t, 5), m / SR, amp))
        t += rng.expovariate(SNARK_RATE_HZ)
    return out


def _click_layers(clicks, count=1, every=0.0):
    return [_noise(seconds=s, at=t, amp=a, attack_ms=0, decay="exp", tau_ms=SNARK_TAU_MS,
                   filter=("bandpass", SNARK_BP_HZ), count=count, every=every)
            for t, s, a in clicks]


def _hraun():
    bubbles = [_l("sine", HRAUN_BUBBLE_HZ[0], HRAUN_BUBBLE_HZ[1], seconds=HRAUN_BUBBLE_S,
                  at=t, amp=HRAUN_BUBBLE_AMP, attack_ms=4, count=PATTERN_N, every=PATTERN_S)
               for t in _times(EVENT_SEEDS[AMB_HRAUN], HRAUN_BUBBLES, HRAUN_BUBBLE_S)]
    return {"seconds": L, "vol": VOLS[AMB_HRAUN], "loop": True, "seed": SEEDS[AMB_HRAUN],
            "layers": [_tile(_noise(loop=True, lfo=HRAUN_LFO, filter=("lowpass", HRAUN_LP_HZ))),
                       _tile(_noise(loop=True, amp=HRAUN_HP_AMP,
                                    filter=("highpass", HRAUN_HP_HZ)))]
            + bubbles}


def _is():
    cracks = [_noise(seconds=IS_CRACK_S, at=t, amp=IS_CRACK_AMP, attack_ms=0, decay="exp",
                     tau_ms=IS_CRACK_TAU_MS, filter=("highpass", IS_CRACK_HP_HZ),
                     count=PATTERN_N, every=PATTERN_S)
              for t in _times(EVENT_SEEDS[AMB_IS], IS_CRACKS, IS_CRACK_S)]
    return {"seconds": L, "vol": VOLS[AMB_IS], "loop": True, "seed": SEEDS[AMB_IS],
            "layers": [_tile(_noise(loop=True, lfo=IS_LFO, filter=("bandpass", IS_BP_HZ)),
                             IS_TILE_S)] + cracks}


def _hellir():
    """Dropar með bergmáli: Synth "echo" (V16) gefur y = x + styrkur × d, d[i] = x[i − D] +
    endurgjöf × d[i − D], þ.e. afrit á D, 2D, … með styrk styrkur × endurgjöf^(k − 1).
    Droparnir eru stuttir og stakir, svo afritin eru lögð niður sem lög (sömu sýni upp að
    HELLIR_TAPS afritum, án umferðar yfir öll 8 s)."""
    delay, feedback, level = HELLIR_ECHO
    tail = delay * HELLIR_TAPS
    layers = []
    for t in _times(EVENT_SEEDS[AMB_HELLIR], HELLIR_DROPS, HELLIR_DROP_S + tail):
        for k in range(HELLIR_TAPS + 1):
            amp = 1.0 if k == 0 else level * feedback ** (k - 1)
            layers.append(_l("sine", HELLIR_DROP_HZ[0], HELLIR_DROP_HZ[1],
                             seconds=HELLIR_DROP_S, at=round(t + k * delay, 5),
                             attack_ms=1, amp=amp, count=PATTERN_N, every=PATTERN_S))
    return {"seconds": L, "vol": VOLS[AMB_HELLIR], "loop": True,
            "seed": SEEDS[AMB_HELLIR], "layers": layers}


def _badstofa():
    """Snark: fyrstu 2 s stofnsins `eldur` í laginu badstofa (random.Random(SNARK_SEED),
    sömu smellir) endurteknar × 4 (smellirnir smíðaðir einu sinni, lagðir niður 4 sinnum).
    Sama lykkja hljómar á rás 6 í baðstofunni og á rás 8 við logandi eldstæði
    (policy.FIRE_ID; skurður V45: amb_eldur var sama uppskrift, 2 s snark)."""
    n = int(round(L / SNARK_TILE_S))
    return {"seconds": L, "vol": VOLS[AMB_BADSTOFA], "loop": True,
            "seed": SEEDS[AMB_BADSTOFA],
            "layers": _click_layers(snark_clicks(SNARK_TILE_S), count=n, every=SNARK_TILE_S)}


def _bell():
    """Grunntónn með heilu hlutatónunum 2,0 og 3,0 (eitt lag, hraðleið Synth), óhreinu
    hlutatónarnir 2,4 og 4,2 styttri og deyja fyrr, og stuttur high-pass smellur (höggið)."""
    return {"seconds": BELL_S, "vol": VOLS[BELL_ID], "class": "storir",
            "priority": BELL_PRIORITY, "seed": SEEDS[BELL_ID],
            "layers": [_l("sine", BELL_HZ, seconds=BELL_HUM_S, amp=0.15, attack_ms=2, decay="exp",
                          tau_ms=BELL_HUM_TAU_MS, harmonics=BELL_PARTIALS_LOW),
                       _l("sine", BELL_HZ * 2.4, seconds=BELL_HIGH_S[0], amp=0.35,
                          attack_ms=2, decay="exp", tau_ms=BELL_HIGH_TAU_MS[0]),
                       _l("sine", BELL_HZ * 4.2, seconds=BELL_HIGH_S[1], amp=0.3,
                          attack_ms=2, decay="exp", tau_ms=BELL_HIGH_TAU_MS[1]),
                       _noise(seconds=BELL_STRIKE_S, amp=0.15, attack_ms=0, decay="exp",
                              tau_ms=5, filter=("highpass", BELL_STRIKE_HP_HZ))]}


SOUNDS = (
    (AMB_HRAUN, _hraun(), ()),
    (AMB_IS, _is(), ()),
    (AMB_HELLIR, _hellir(), ()),
    (AMB_BADSTOFA, _badstofa(), ()),
    (BELL_ID, _bell(), ((BELL_EVENT, None),)),
)
SOUND_ORDER = tuple(sid for sid, _recipe, _events in SOUNDS)

# ── Stillingin mono (B10) ──
MONO_KEY = "mono"
MONO_TAB = "adgengi"
SETTINGS_TEXT = {MONO_KEY: "Einóma"}
MONO_ROW = {"tab": MONO_TAB, "kind": "toggle", "label": SETTINGS_TEXT[MONO_KEY]}


def register(reg):
    for sid, recipe, events in SOUNDS:
        reg.sound(sid, recipe, events=events)
    reg.strings("SETTINGS", dict(SETTINGS_TEXT))
    reg.config("SETTINGS_ROWS_EXTRA", {MONO_KEY: dict(MONO_ROW)})
    reg.save_default(("settings", MONO_KEY), False, clamp=bool)
