"""Uppskriftir hljóðanna 29 og lykknanna 4 (kafli 17), sem gögn.

Hver uppskrift: {"seconds": lengd, "vol": vol, "layers": [lag, …]}. Lag:
- "kind": "sine" | "square" | "saw" | "triangle" | "noise"
- "f0", "f1": tíðni og lokatíðni sveips (Hz); "seconds": lengd lagsins (sjálfgefið
  lengd hljóðsins); "at": hvenær lagið byrjar (s)
- "amp": hlutur lagsins í blöndunni (summa laganna ≤ 1, svo vol ráði styrknum)
- "attack_ms" (5), "decay" (True), "release_ms" (0), "decay_power" (1: línulegt)
- "filter": (tegund, tíðni[, lokatíðni]); síað lag er stillt á hæsta útslag 1
- "lfo": (tíðni Hz, dýpt) amplitude-LFO; "loop": samskeytalaust noise (lykkjur)
- "count", "every": lagið endurtekið count sinnum með every s millibili
- V16: "harmonics" [(k, styrkur[, fasi]), …] (yfirtónar miðað við grunntón 1,0; fasi í
  sveiflum), "decay": "exp" með "tau_ms", "sweep": "exp", "vibrato" (Hz, cent)
Uppskrift (V16): "echo" (s, endurgjöf, styrkur), "seed" (slembifræ noise; sjálfgefið
Synth.DEFAULT_SEED) og "ceiling" (þak mjúku klemmunnar sem hlutfall af AUDIO["clip"]).

„X% noise“ í töflunni: noise-lag með amp X og tónninn fær afganginn. Tvö lög án
hlutfalls skipta jafnt. Lengdir sem kafli 17 gefur ekki beint eru ákvarðanir
aðallotunnar (verklýsing M9-1, liður 2).

v3 · V16 (endurblöndun): `SFX_GAIN` margfaldar vol allra id í SOUND_IDS við smíði (ekki
styrk rásar); lykkjurnar fá það ekki. vol hvers hljóðs er stillt svo A-vegið RMS
háværasta 50 ms glugga (analysis.dba50, eftir SFX_GAIN) lendi í styrkflokki þess
(analysis.CLASSES, ± 2 dB), og hvert hljóð nema drónin hefur ≥ 30% orku yfir 300 Hz.

v3 · V22 (efnisskráin og tilbrigði):
- `SOUND_IDS`, `LOOP_IDS` og `ALL_IDS` eru grunnlistarnir (`BASE_SOUND_IDS`,
  `BASE_LOOP_IDS`) + hljóðin sem efnispakkar skrá (`content.REGISTRY.sound_ids`, í
  skráningarröð; lykkja ef uppskriftin hefur `"loop": True`), reiknað þegar lesið er
  (`__getattr__` á einingastigi), því þessi eining er flutt inn í miðri skráningu.
  Innan einingarinnar eru föllin `sound_ids()`, `loop_ids()` og `all_ids()` notuð.
- `VARIANTS` (og lykillinn `"variants"` í uppskrift): tilbrigði k af n eru
  `render(uppskrift, pitch=2^(d/12), seed=VARIANT_SEED + k)` með d = −1,5 + 3k / (n − 1)
  hálftónar (`build_variants`), með vol jafnað svo dBA50 verði það sama og grunnhljóðsins;
  `step` fær auk þess síutíðni hvers biome (`STEP_LP_HZ`). Tilbrigðin fara aldrei í
  `build_all()` (AudioManager.load smíðar þau).
- `content.ensure_loaded()` er kallað NEÐST í einingunni (sjá þar).

v3 · V30 (stingers): uppskrift með lyklinum `"music"` ({"bpm", "notes": [(hljóðfæri,
skref, midi, lengd), …]}) er smíðuð með `music_instruments.render_notes` (toppur
vol × SFX_GAIN × clip), ekki Synth; `"layers"` er þá tómur listi.
"""

import time

from ..config import AUDIO, MUSIC_LOOP_S
from .synth import Synth

BASE_SOUND_IDS = (
    "ui_move", "ui_select", "ui_back", "swing", "hit", "crit", "throw", "enemy_die",
    "player_hurt", "dash", "flare", "ignite", "snuff", "oil", "silver",
    "low_oil", "steal", "shadow", "telegraph", "rune", "door_lock", "room_clear",
    "explosion", "petrify", "boss_intro", "boss_phase", "boss_die", "victory", "game_over",
)
BASE_LOOP_IDS = ("drone_hraun", "drone_is", "drone_hellir", "boss_layer")
DRONES = {1: "drone_hraun", 2: "drone_is", 3: "drone_hellir"}

SFX_GAIN = 0.7                       # V16: × vol allra id í SOUND_IDS við smíði

# ── V22 · tilbrigði (B5) ───────────────────────────
# Fjöldi tilbrigða per id; lykillinn "variants" í uppskrift gengur framar (efnisskráin).
# Atgeir er sjálfgefið vopn og fær swing_atgeir, svo það fær líka tilbrigði (viðbót ritara).
VARIANTS = {"swing": 4, "hit": 4, "dash": 3, "enemy_die": 3, "throw": 3, "telegraph": 2,
            "step": 4, "sling": 4, "clink": 3,
            "swing_atgeir": 4, "swing_stafur": 3, "hit_boss": 3}
VARIANT_SEED = 1234                  # tilbrigði k: seed = VARIANT_SEED + k
VARIANT_SPREAD_ST = 1.5              # d jafndreift á −1,5 … +1,5 hálftónum
SEMITONES_PER_OCTAVE = 12.0
LEVEL_MATCH_DB = 0.05                # tilbrigði jöfnuð að dBA50 grunnhljóðsins (± þetta)
# Fótatak: low-pass síutíðni eftir biome (síðasta floor_entered); baðstofan notar 1.
STEP_ID = "step"
STEP_LP_HZ = {1: 900, 2: 2500, 3: 500}
STEP_HUB_BIOME = 1

# Síutíðnir sem kafli 17 nefnir ekki (aðeins „low-pass“ / „noise-hat“).
IGNITE_LP_HZ = 900
SNUFF_LP_HZ = 700
SNUFF_DECAY_POWER = 3.0              # „dofnar hratt“
EXPLOSION_LP_HZ = (1200, 200)
HUM_LP_HZ = 300                      # suð í drone_hraun
HAT_HP_HZ = 4000                     # noise-hat í boss_layer
DRONE_IS_LFO_DEPTH = 0.6
# V16: drónin fá yfirtóna (toppur +1,4 til +2,2 dB við sama vol); vol 0,35 → 0,27 heldur
# toppnum undir því sem var (−10,4 / −10,8 / −10,7 dBFS) en A-vegið hækkar um 2,3–2,5 dB.
DRONE_VOL = 0.27
LOOP = {"attack_ms": 0, "decay": False}    # lykkjur: ekkert envelope (samskeytalausar)

# ── V16 · endurblöndun ─────────────────────────────
# Yfirtónar 2, 3 og 4 á −10, −14 og −18 dB á drónum, í kósínusfasa (0,25 sveifla):
# útslagið er í hámarki við samskeytin, svo skrefið s[-1] → s[0] helst undir 5% af toppi
# (test_loop_seams_are_small); í sínusfasa fer drone_is í 6,9%.
DRONE_HARMONIC_PHASE = 0.25
DRONE_HARMONICS = tuple((k, 10 ** (db / 20), DRONE_HARMONIC_PHASE)
                        for k, db in ((2, -10), (3, -14), (4, -18)))
# game_over: yfirtónar 2 og 3 í hlutföllunum 0,5 / 0,3 / 0,2 ná aðeins 9% orku yfir
# 300 Hz; 4, 5 og 6 bætast við svo öll þrjú þrepin heyrist. Fasi 0,5 (formerki −) á 3, 5
# og 6 lækkar topp/RMS bylgjunnar úr 7,7 í 3,7 dB.
GAME_OVER_HARMONICS = ((2, 0.8), (3, 0.7, 0.5), (4, 0.6), (5, 0.45, 0.5), (6, 0.35, 0.5))
SHADOW_SAW_LP_HZ = 900
SHADOW_BREATH_HP_HZ = 2000           # andardráttur: high-pass noise
SHADOW_BREATH_LFO = (3.0, 0.7)       # 3 Hz
SHADOW_SWELL_MS = 800                # Skuggabaldur rís úr myrkrinu …
SHADOW_RELEASE_MS = 400              # … og hverfur aftur
HIT_CLICK_HP_HZ = 3000               # 15 ms smellur
HIT_CLICK_S = 0.015
HIT_TAU_MS = 20
ENEMY_DIE_SWELL_MS = 50              # dauðinn kemur á eftir högginu
EXPLOSION_BP_HZ = 1500
EXPLOSION_BP_S = 0.06                # brestur fyrstu 60 ms
EXPLOSION_BP_RELEASE_MS = 20
EXPLOSION_BOOM_MS = 100              # drunurnar (low-pass noise og sínus) koma á eftir
PETRIFY_BP_HZ = (2000, 800)          # grjótbrestur
PETRIFY_BP_S = 0.3
BOSS_PHASE_LP_HZ = (1200, 300)
BOSS_PHASE_SWELL_MS = 200
BOSS_INTRO_LP_HZ = (300, 2000)       # low-pass sem opnast
BOSS_DIE_SWELL_MS = 150
BOSS_LAYER_PULSE_LP_HZ = 1500
BOSS_LAYER_THUMP_TAU_MS = 25
BOSS_LAYER_KNOCK_TAU_MS = 15


def _ceil_db(dbfs):
    """Þak uppskriftar ("ceiling", hlutfall af AUDIO["clip"]) gefið sem toppur í dBFS."""
    return 10 ** (dbfs / 20) * 32768 / AUDIO["clip"]


# Þak (mjúk klemma, Synth.to_int16) á háværum brellum sem hljóma saman í verstu
# blöndunum (analysis.WORST_MIXES): 8 dB yfir dBA50 hljóðsins, svo stöku toppar noise
# leggist ekki saman yfir 0 dBFS.
CEIL_HOGG = _ceil_db(-10.5)
CEIL_MEIDSL = _ceil_db(-6.5)
CEIL_STORIR = _ceil_db(-5.5)
CEIL_UMBUN = _ceil_db(-11.5)
# boss_intro: sögin þrjú (55, 110, 165 Hz) eru í sama fasa og toppar þeirra leggjast saman.
CEIL_INTRO = _ceil_db(-2.5)


def _l(kind, f0=0.0, f1=None, **kw):
    layer = {"kind": kind, "f0": f0}
    if f1 is not None:
        layer["f1"] = f1
    layer.update(kw)
    return layer


def _noise(**kw):
    return _l("noise", **kw)


L = MUSIC_LOOP_S
_BI = {"seconds": 2.1, "attack_ms": 1800, "decay": False, "release_ms": 300}
_SH = {"attack_ms": SHADOW_SWELL_MS, "decay": False, "release_ms": SHADOW_RELEASE_MS}

# vol: stillt svo dBA50 (eftir SFX_GAIN) lendi í flokki (analysis.CLASSES); "seed": eigið
# slembifræ hvers hljóðs með noise, svo noise tveggja hljóða leggist ekki saman í fasa.
RECIPES = {
    # ── Hljóðbrellur (kafli 17, fyrri tafla) ──
    "ui_move": {"seconds": 0.04, "vol": 0.224, "layers": [_l("square", 660)]},
    "ui_select": {"seconds": 0.09, "vol": 0.152, "layers": [_l("square", 660, 990)]},
    "ui_back": {"seconds": 0.09, "vol": 0.197, "layers": [_l("square", 520, 330)]},
    "swing": {"seconds": 0.12, "vol": 0.273, "seed": 101,
              "layers": [_noise(filter=("bandpass", 1800, 600))]},
    "hit": {"seconds": 0.06, "vol": 1.124, "seed": 102, "ceiling": CEIL_HOGG,
            "layers": [_noise(seconds=0.05, amp=0.6),
                       _l("triangle", 330, 140, seconds=0.06, amp=0.3, sweep="exp",
                          decay="exp", tau_ms=HIT_TAU_MS, attack_ms=1),
                       _noise(seconds=HIT_CLICK_S, amp=0.1, attack_ms=0,
                              filter=("highpass", HIT_CLICK_HP_HZ))]},
    "crit": {"seconds": 0.08, "vol": 0.984, "seed": 103, "ceiling": CEIL_HOGG,
             "layers": [_noise(seconds=0.05, amp=0.35),
                        _l("triangle", 220, 110, seconds=0.06, amp=0.35),
                        _l("sine", 1320, 1760, seconds=0.08, amp=0.3)]},
    "throw": {"seconds": 0.12, "vol": 0.441, "seed": 104,
              "layers": [_l("triangle", 880, 220, amp=0.8), _noise(amp=0.2)]},
    "enemy_die": {"seconds": 0.22, "vol": 1.053, "seed": 105, "ceiling": CEIL_HOGG,
                  "layers": [_l("saw", 300, 60, amp=0.7, attack_ms=ENEMY_DIE_SWELL_MS),
                             _noise(amp=0.3, attack_ms=ENEMY_DIE_SWELL_MS)]},
    "player_hurt": {"seconds": 0.26, "vol": 1.272, "seed": 106, "ceiling": CEIL_MEIDSL,
                    "layers": [_l("square", 180, 70, amp=0.3), _noise(amp=0.45),
                               _l("triangle", 660, 330, seconds=0.12, amp=0.25)]},
    "dash": {"seconds": 0.14, "vol": 0.333, "seed": 107,
             "layers": [_noise(filter=("highpass", 600, 3000))]},
    "flare": {"seconds": 0.40, "vol": 0.596, "seed": 108, "ceiling": CEIL_UMBUN,
              "layers": [_noise(seconds=0.08, amp=0.5),
                         _l("sine", 880, 220, seconds=0.40, amp=0.5)]},
    "ignite": {"seconds": 0.25, "vol": 0.809, "seed": 109,
               "layers": [_noise(seconds=0.25, amp=0.5, filter=("lowpass", IGNITE_LP_HZ)),
                          _l("sine", 330, 660, seconds=0.20, amp=0.5)]},
    "snuff": {"seconds": 0.30, "vol": 0.734, "seed": 110,
              "layers": [_noise(filter=("lowpass", SNUFF_LP_HZ),
                                decay_power=SNUFF_DECAY_POWER)]},
    "oil": {"seconds": 0.12, "vol": 0.365, "layers": [_l("sine", 880, 1320)]},
    "silver": {"seconds": 0.14, "vol": 0.478,
               "layers": [_l("sine", 1760, seconds=0.05, count=2, every=0.09)]},
    # ── Hljóðbrellur (kafli 17, seinni tafla) ──
    "low_oil": {"seconds": 0.24, "vol": 1.512,
                "layers": [_l("triangle", 440, seconds=0.08, amp=0.65, count=2, every=0.08),
                           _l("sine", 220, seconds=0.08, amp=0.35, count=2, every=0.08),
                           _l("triangle", 440, 330, seconds=0.08, amp=0.65, at=0.16),
                           _l("sine", 220, 165, seconds=0.08, amp=0.35, at=0.16)]},
    "steal": {"seconds": 0.18, "vol": 0.636, "layers": [_l("saw", 660, 220)]},
    "shadow": {"seconds": 1.5, "vol": 1.391, "seed": 111,
               "layers": [_l("sine", 55, amp=0.08, **_SH), _l("sine", 58, amp=0.08, **_SH),
                          _l("saw", 110, amp=0.2, filter=("lowpass", SHADOW_SAW_LP_HZ),
                             **_SH),
                          _l("saw", 116, amp=0.2, filter=("lowpass", SHADOW_SAW_LP_HZ),
                             **_SH),
                          _l("sine", 220, amp=0.12, **_SH), _l("sine", 233, amp=0.12, **_SH),
                          _noise(amp=0.45, filter=("highpass", SHADOW_BREATH_HP_HZ),
                                 lfo=SHADOW_BREATH_LFO, **_SH)]},
    "telegraph": {"seconds": 0.18, "vol": 0.499,
                  "layers": [_l("square", 440, seconds=0.06, count=2, every=0.12)]},
    "rune": {"seconds": 0.5, "vol": 0.729,
             "layers": [_l("sine", 440, amp=1 / 3), _l("sine", 554, amp=1 / 3),
                        _l("sine", 659, amp=1 / 3)]},
    "door_lock": {"seconds": 0.15, "vol": 0.733, "seed": 112,
                  "layers": [_noise(seconds=0.15, amp=0.5),
                             _l("sine", 110, seconds=0.12, amp=0.5)]},
    "room_clear": {"seconds": 0.24, "vol": 0.420,
                   "layers": [_l("sine", 523, seconds=0.12),
                              _l("sine", 784, seconds=0.12, at=0.12)]},
    "explosion": {"seconds": 0.4, "vol": 1.775, "seed": 113, "ceiling": CEIL_STORIR,
                  "layers": [_noise(amp=0.25, attack_ms=EXPLOSION_BOOM_MS,
                                    filter=("lowpass",) + EXPLOSION_LP_HZ),
                             _l("sine", 60, 30, amp=0.08, attack_ms=EXPLOSION_BOOM_MS),
                             _noise(seconds=EXPLOSION_BP_S, amp=0.67, attack_ms=2, decay=False,
                                    release_ms=EXPLOSION_BP_RELEASE_MS,
                                    filter=("bandpass", EXPLOSION_BP_HZ))]},
    "petrify": {"seconds": 0.8, "vol": 1.270, "seed": 114,
                "layers": [_noise(seconds=0.6, amp=0.55),
                           _l("sine", 140, 50, seconds=0.8, amp=0.2),
                           _noise(seconds=PETRIFY_BP_S, amp=0.3,
                                  filter=("bandpass",) + PETRIFY_BP_HZ)]},
    "boss_intro": {"seconds": 2.1, "vol": 2.456, "seed": 115, "ceiling": CEIL_INTRO,
                   "layers": [_l("saw", 55, amp=0.04, **_BI),
                              _l("saw", 110, amp=0.42, filter=("lowpass",) + BOSS_INTRO_LP_HZ,
                                 **_BI),
                              _l("saw", 165, amp=0.42, filter=("lowpass",) + BOSS_INTRO_LP_HZ,
                                 **_BI),
                              _noise(seconds=0.3, at=1.8, amp=0.5)]},
    "boss_phase": {"seconds": 0.8, "vol": 2.065, "seed": 116, "ceiling": CEIL_STORIR,
                   "layers": [_l("sine", 80, 40, amp=0.25, attack_ms=BOSS_PHASE_SWELL_MS),
                              _noise(amp=0.4, attack_ms=BOSS_PHASE_SWELL_MS),
                              _l("saw", 160, 80, amp=0.35, attack_ms=BOSS_PHASE_SWELL_MS,
                                 filter=("lowpass",) + BOSS_PHASE_LP_HZ)]},
    "boss_die": {"seconds": 1.5, "vol": 1.535, "seed": 117, "ceiling": CEIL_STORIR,
                 "layers": [_noise(amp=0.5, attack_ms=BOSS_DIE_SWELL_MS),
                            _l("sine", 220, 27.5, amp=0.5, attack_ms=BOSS_DIE_SWELL_MS)]},
    "victory": {"seconds": 2.0, "vol": 1.824,
                "layers": [_l("sine", f, amp=0.25, attack_ms=600) for f in (262, 330, 392, 523)]},
    "game_over": {"seconds": 1.2, "vol": 1.925,
                  "layers": [_l("sine", 220, seconds=0.4, amp=0.3,
                                harmonics=GAME_OVER_HARMONICS),
                             _l("sine", 110, seconds=0.4, at=0.4, amp=0.3,
                                harmonics=GAME_OVER_HARMONICS),
                             _l("sine", 55, seconds=0.4, at=0.8, amp=0.3,
                                harmonics=GAME_OVER_HARMONICS)]},
    # ── Lykkjur (8 s, allar tíðnir heil margfeldi af 0.125 Hz) ──
    "drone_hraun": {"seconds": L, "vol": DRONE_VOL,
                    "layers": [_l("sine", 55, amp=0.3, harmonics=DRONE_HARMONICS, **LOOP),
                               _l("sine", 82.375, amp=0.3, harmonics=DRONE_HARMONICS, **LOOP),
                               _l("sine", 55.375, amp=0.3, harmonics=DRONE_HARMONICS, **LOOP),
                               _noise(amp=0.1, loop=True, filter=("lowpass", HUM_LP_HZ))]},
    "drone_is": {"seconds": L, "vol": DRONE_VOL,
                 "layers": [_l("sine", f, amp=1 / 3, lfo=(0.25, DRONE_IS_LFO_DEPTH),
                               harmonics=DRONE_HARMONICS, **LOOP)
                            for f in (65.375, 98, 130.75)]},
    "drone_hellir": {"seconds": L, "vol": DRONE_VOL,
                     "layers": [_l("sine", 61.75, amp=0.25, harmonics=DRONE_HARMONICS, **LOOP),
                                _l("sine", 87.25, amp=0.25, harmonics=DRONE_HARMONICS, **LOOP),
                                _l("sine", 123.5, amp=0.25, harmonics=DRONE_HARMONICS, **LOOP),
                                _l("sine", 55, seconds=0.4, amp=0.25, count=7, every=1.25,
                                   harmonics=DRONE_HARMONICS)]},
    # boss_layer: 55 Hz-slagið styttist (veldisfall) og fær saw 220 Hz og 440 Hz-bank á
    # milli slaga svo 35% orkunnar fari yfir 300 Hz (var 7%); vol 0,30 → 0,40 heldur
    # A-vega styrknum (dBA50 −27,7 → −27,6).
    "boss_layer": {"seconds": L, "vol": 0.40, "seed": 118,
                   "layers": [_l("square", 55, seconds=0.125, amp=0.3, decay="exp",
                                 tau_ms=BOSS_LAYER_THUMP_TAU_MS, count=32, every=0.25),
                              _noise(seconds=0.03, amp=0.35, count=16, every=0.5,
                                     filter=("highpass", HAT_HP_HZ)),
                              _l("saw", 220, seconds=0.06, amp=0.35, count=32, every=0.25,
                                 filter=("lowpass", BOSS_LAYER_PULSE_LP_HZ)),
                              _l("square", 440, seconds=0.04, amp=0.6, decay="exp",
                                 tau_ms=BOSS_LAYER_KNOCK_TAU_MS, count=16, every=0.5,
                                 at=0.25)]},
}

_cache = {}
_variant_cache = {}                  # (id, biome) → tuple af array('h') (V22)
# (fjöldi skráðra id, brellur, lykkjur, SOUND_IDS, LOOP_IDS, ALL_IDS, mengi lykkna)
_ids_memo = [None, (), (), (), (), (), frozenset()]


# ── V22 · listarnir: grunnurinn + efnisskráin ─────
def _memo():
    """Listarnir reiknaðir upp á nýtt aðeins ef fleiri hljóð hafa verið skráð."""
    from .. import content
    ids = content.REGISTRY.sound_ids
    if _ids_memo[0] != len(ids):
        loops = tuple(i for i in ids if (RECIPES.get(i) or {}).get("loop"))
        sfx = tuple(i for i in ids if i not in loops)
        sound_all = BASE_SOUND_IDS + sfx
        loop_all = BASE_LOOP_IDS + loops
        _ids_memo[:] = [len(ids), sfx, loops, sound_all, loop_all, sound_all + loop_all,
                        frozenset(loop_all)]
    return _ids_memo


def sound_ids():
    """Brellurnar: BASE_SOUND_IDS + brellur efnisskrárinnar í skráningarröð."""
    return _memo()[3]


def loop_ids():
    """Lykkjurnar: BASE_LOOP_IDS + lykkjur efnisskrárinnar (uppskrift með "loop")."""
    return _memo()[4]


def all_ids():
    """sound_ids() + loop_ids()."""
    return _memo()[5]


def is_loop(sound_id):
    return sound_id in _memo()[6]


def __getattr__(name):
    """SOUND_IDS, LOOP_IDS og ALL_IDS reiknuð þegar þau eru lesin (V22)."""
    if name == "SOUND_IDS":
        return sound_ids()
    if name == "LOOP_IDS":
        return loop_ids()
    if name == "ALL_IDS":
        return all_ids()
    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")


def duration_s(sound_id):
    return RECIPES[sound_id]["seconds"]


def sample_count(sound_id):
    return int(AUDIO["sample_rate"] * duration_s(sound_id))


def recipe_for_build(sound_id):
    """Uppskriftin sem build() reiknar: vol × SFX_GAIN fyrir id í SOUND_IDS (V16);
    lykkjur og önnur id óbreytt."""
    recipe = RECIPES[sound_id]
    if sound_id in sound_ids():
        return dict(recipe, vol=recipe["vol"] * SFX_GAIN)
    return recipe


def build(sound_id):
    """Sýni hljóðsins sem array('h'); reiknað einu sinni í hverri keyrslu (skyndiminni).
    Slembifræið er "seed" uppskriftarinnar ef hún hefur það, annars DEFAULT_SEED."""
    samples = _cache.get(sound_id)
    if samples is None:
        recipe = recipe_for_build(sound_id)
        if "music" in recipe:                       # v3 · V30: stef úr nótum
            from .music_instruments import render_notes
            samples = render_notes(recipe)
        else:
            samples = Synth().render(recipe)
        _cache[sound_id] = samples
    return samples


def build_all(progress=None):
    """Öll hljóðin í ALL_IDS (grunnurinn og efnisskráin): {id: array('h')}.
    progress(i, n, sound_id) eftir hvert hljóð. Tilbrigði (V22) eru ekki smíðuð hér."""
    out = {}
    ids = all_ids()
    n = len(ids)
    for i, sid in enumerate(ids):
        out[sid] = build(sid)
        if progress is not None:
            progress(i + 1, n, sid)
    return out


def clear_cache():
    _cache.clear()
    _variant_cache.clear()


def timings():
    """(id, sekúndur) fyrir hvert hljóð með tómt skyndiminni (mælingar)."""
    clear_cache()
    out = []
    for sid in all_ids():
        t = time.perf_counter()
        build(sid)
        out.append((sid, time.perf_counter() - t))
    return out


# ── V22 · tilbrigði (B5) ──────────────────────────
def variant_count(sound_id):
    """Fjöldi tilbrigða: lykillinn "variants" í uppskrift, svo VARIANTS; 0 ef hljóðið er
    ekki til eða hefur engin (1 tilbrigði = ekkert val, telst 0)."""
    recipe = RECIPES.get(sound_id)
    if recipe is None:
        return 0
    n = int(recipe.get("variants", VARIANTS.get(sound_id, 0)))
    return n if n > 1 else 0


def variant_pitch(k, n):
    """Tónhæð tilbrigðis k af n: 2^(d/12), d = −1,5 + 3k / (n − 1) hálftónar."""
    d = -VARIANT_SPREAD_ST + 2.0 * VARIANT_SPREAD_ST * k / (n - 1)
    return 2.0 ** (d / SEMITONES_PER_OCTAVE)


def biome_recipe(sound_id, biome):
    """Uppskrift `step` með low-pass síu biome (STEP_LP_HZ); önnur id (og óþekkt biome)
    eins og recipe_for_build. Styrkurinn er jafnaður í build_variants."""
    recipe = recipe_for_build(sound_id)
    if sound_id != STEP_ID or biome not in STEP_LP_HZ:
        return recipe
    hz = STEP_LP_HZ[biome]
    layers = []
    for layer in recipe["layers"]:
        filt = layer.get("filter")
        if filt is not None and filt[0] == "lowpass":
            layer = dict(layer, filter=("lowpass", hz))
        layers.append(layer)
    return dict(recipe, layers=layers)


def variant_level(samples):
    """Styrkur sem tilbrigði eru jöfnuð að: dBA50 (analysis.measure; A-vegið RMS
    háværasta 50 ms glugga), sami mælikvarði og styrkflokkarnir."""
    from . import analysis           # hér, ekki efst: analysis flytur inn sounds
    return analysis.measure(samples)["dba50"]


def _render_variant(recipe, k, n, ref_db):
    """Tilbrigði k af n; styrkurinn jafnaður (vol × hlutfall) svo dBA50 verði ref_db:
    noise með öðru fræi hefur annað hlutfall topps og RMS (síað lag er stillt á topp 1) og
    tónhæðin færir rófið undir A-vegunina, svo tilbrigði yrðu annars allt að 2 dB
    misjöfn. Ákvarðað, ekki slembið."""
    pitch, seed = variant_pitch(k, n), VARIANT_SEED + k
    samples = Synth().render(recipe, pitch=pitch, seed=seed)
    diff_db = ref_db - variant_level(samples)
    if abs(diff_db) <= LEVEL_MATCH_DB:
        return samples
    gain = 10.0 ** (diff_db / 20.0)
    return Synth().render(dict(recipe, vol=recipe["vol"] * gain), pitch=pitch, seed=seed)


def build_variants(sound_id, biome=None):
    """Tilbrigðin (tuple af array('h'), öll jafnlöng grunnhljóðinu og jafnhá því í dBA50,
    líka fótatak við aðra síu); () ef engin. `biome` gildir aðeins um `step` (None =
    STEP_HUB_BIOME). Reiknað einu sinni (skyndiminni)."""
    if sound_id == STEP_ID and biome is None:
        biome = STEP_HUB_BIOME
    elif sound_id != STEP_ID:
        biome = None
    key = (sound_id, biome)
    out = _variant_cache.get(key)
    if out is None:
        n = variant_count(sound_id)
        if n:
            recipe = biome_recipe(sound_id, biome)
            ref_db = variant_level(build(sound_id))
            out = tuple(_render_variant(recipe, k, n, ref_db) for k in range(n))
        else:
            out = ()
        _variant_cache[key] = out
    return out


# Efnisskráin (G2.1): kallað NEÐST, þegar RECIPES og föllin eru til, svo pakki sem skráir
# hljóð (reg.sound skrifar í RECIPES) geti flutt þessa einingu inn. Skilar strax ef
# hleðslan er þegar í gangi (þessi eining flutt inn úr pakka).
from .. import content as _content  # noqa: E402

_content.ensure_loaded()
