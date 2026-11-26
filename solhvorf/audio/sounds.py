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

„X% noise“ í töflunni: noise-lag með amp X og tónninn fær afganginn. Tvö lög án
hlutfalls skipta jafnt. Lengdir sem kafli 17 gefur ekki beint eru ákvarðanir
aðallotunnar (verklýsing M9-1, liður 2).
"""

import time

from ..config import AUDIO, MUSIC_LOOP_S
from .synth import Synth

SOUND_IDS = (
    "ui_move", "ui_select", "ui_back", "swing", "hit", "crit", "throw", "enemy_die",
    "player_hurt", "dash", "flare", "ignite", "snuff", "oil", "silver",
    "low_oil", "steal", "shadow", "telegraph", "rune", "door_lock", "room_clear",
    "explosion", "petrify", "boss_intro", "boss_phase", "boss_die", "victory", "game_over",
)
LOOP_IDS = ("drone_hraun", "drone_is", "drone_hellir", "boss_layer")
ALL_IDS = SOUND_IDS + LOOP_IDS
DRONES = {1: "drone_hraun", 2: "drone_is", 3: "drone_hellir"}

# Síutíðnir sem kafli 17 nefnir ekki (aðeins „low-pass“ / „noise-hat“).
IGNITE_LP_HZ = 900
SNUFF_LP_HZ = 700
SNUFF_DECAY_POWER = 3.0              # „dofnar hratt“
EXPLOSION_LP_HZ = (1200, 200)
HUM_LP_HZ = 300                      # suð í drone_hraun
HAT_HP_HZ = 4000                     # noise-hat í boss_layer
DRONE_IS_LFO_DEPTH = 0.6
LOOP = {"attack_ms": 0, "decay": False}    # lykkjur: ekkert envelope (samskeytalausar)


def _l(kind, f0=0.0, f1=None, **kw):
    layer = {"kind": kind, "f0": f0}
    if f1 is not None:
        layer["f1"] = f1
    layer.update(kw)
    return layer


def _noise(**kw):
    return _l("noise", **kw)


L = MUSIC_LOOP_S

RECIPES = {
    # ── Hljóðbrellur (kafli 17, fyrri tafla) ──
    "ui_move": {"seconds": 0.04, "vol": 0.25, "layers": [_l("square", 660)]},
    "ui_select": {"seconds": 0.09, "vol": 0.30, "layers": [_l("square", 660, 990)]},
    "ui_back": {"seconds": 0.09, "vol": 0.30, "layers": [_l("square", 520, 330)]},
    "swing": {"seconds": 0.12, "vol": 0.35,
              "layers": [_noise(filter=("bandpass", 1800, 600))]},
    "hit": {"seconds": 0.06, "vol": 0.50,
            "layers": [_noise(seconds=0.05, amp=0.5),
                       _l("triangle", 220, 110, seconds=0.06, amp=0.5)]},
    "crit": {"seconds": 0.08, "vol": 0.55,
             "layers": [_noise(seconds=0.05, amp=0.35),
                        _l("triangle", 220, 110, seconds=0.06, amp=0.35),
                        _l("sine", 1320, 1760, seconds=0.08, amp=0.3)]},
    "throw": {"seconds": 0.12, "vol": 0.45,
              "layers": [_l("triangle", 880, 220, amp=0.8), _noise(amp=0.2)]},
    "enemy_die": {"seconds": 0.22, "vol": 0.45,
                  "layers": [_l("saw", 300, 60, amp=0.7), _noise(amp=0.3)]},
    "player_hurt": {"seconds": 0.26, "vol": 0.60,
                    "layers": [_l("square", 180, 70, amp=0.6), _noise(amp=0.4)]},
    "dash": {"seconds": 0.14, "vol": 0.40,
             "layers": [_noise(filter=("highpass", 600, 3000))]},
    "flare": {"seconds": 0.40, "vol": 0.60,
              "layers": [_noise(seconds=0.08, amp=0.5),
                         _l("sine", 880, 220, seconds=0.40, amp=0.5)]},
    "ignite": {"seconds": 0.25, "vol": 0.45,
               "layers": [_noise(seconds=0.25, amp=0.5, filter=("lowpass", IGNITE_LP_HZ)),
                          _l("sine", 330, 660, seconds=0.20, amp=0.5)]},
    "snuff": {"seconds": 0.30, "vol": 0.40,
              "layers": [_noise(filter=("lowpass", SNUFF_LP_HZ),
                                decay_power=SNUFF_DECAY_POWER)]},
    "oil": {"seconds": 0.12, "vol": 0.35, "layers": [_l("sine", 880, 1320)]},
    "silver": {"seconds": 0.14, "vol": 0.30,
               "layers": [_l("sine", 1760, seconds=0.05, count=2, every=0.09)]},
    # ── Hljóðbrellur (kafli 17, seinni tafla) ──
    "low_oil": {"seconds": 0.24, "vol": 0.50,
                "layers": [_l("sine", 220, seconds=0.08, count=3, every=0.08)]},
    "steal": {"seconds": 0.18, "vol": 0.45, "layers": [_l("saw", 660, 220)]},
    "shadow": {"seconds": 1.5, "vol": 0.60,
               "layers": [_l("sine", 55, amp=0.5), _l("sine", 58, amp=0.5)]},
    "telegraph": {"seconds": 0.18, "vol": 0.25,
                  "layers": [_l("square", 440, seconds=0.06, count=2, every=0.12)]},
    "rune": {"seconds": 0.5, "vol": 0.45,
             "layers": [_l("sine", 440, amp=1 / 3), _l("sine", 554, amp=1 / 3),
                        _l("sine", 659, amp=1 / 3)]},
    "door_lock": {"seconds": 0.15, "vol": 0.50,
                  "layers": [_noise(seconds=0.15, amp=0.5),
                             _l("sine", 110, seconds=0.12, amp=0.5)]},
    "room_clear": {"seconds": 0.24, "vol": 0.40,
                   "layers": [_l("sine", 523, seconds=0.12),
                              _l("sine", 784, seconds=0.12, at=0.12)]},
    "explosion": {"seconds": 0.4, "vol": 0.60,
                  "layers": [_noise(amp=0.6, filter=("lowpass",) + EXPLOSION_LP_HZ),
                             _l("sine", 60, 30, amp=0.4)]},
    "petrify": {"seconds": 0.8, "vol": 0.65,
                "layers": [_noise(seconds=0.6, amp=0.5),
                           _l("sine", 140, 50, seconds=0.8, amp=0.5)]},
    "boss_intro": {"seconds": 2.1, "vol": 0.70,
                   "layers": [_l("saw", 55, seconds=2.1, amp=0.6, attack_ms=1800,
                                 decay=False, release_ms=300),
                              _noise(seconds=0.3, at=1.8, amp=0.4)]},
    "boss_phase": {"seconds": 0.8, "vol": 0.65,
                   "layers": [_l("sine", 80, 40, amp=0.7), _noise(amp=0.3)]},
    "boss_die": {"seconds": 1.5, "vol": 0.70,
                 "layers": [_noise(amp=0.5), _l("sine", 220, 27.5, amp=0.5)]},
    "victory": {"seconds": 2.0, "vol": 0.50,
                "layers": [_l("sine", f, amp=0.25, attack_ms=600) for f in (262, 330, 392, 523)]},
    "game_over": {"seconds": 1.2, "vol": 0.50,
                  "layers": [_l("sine", 220, seconds=0.4),
                             _l("sine", 110, seconds=0.4, at=0.4),
                             _l("sine", 55, seconds=0.4, at=0.8)]},
    # ── Lykkjur (8 s, allar tíðnir heil margfeldi af 0.125 Hz) ──
    "drone_hraun": {"seconds": L, "vol": 0.35,
                    "layers": [_l("sine", 55, amp=0.3, **LOOP),
                               _l("sine", 82.375, amp=0.3, **LOOP),
                               _l("sine", 55.375, amp=0.3, **LOOP),
                               _noise(amp=0.1, loop=True, filter=("lowpass", HUM_LP_HZ))]},
    "drone_is": {"seconds": L, "vol": 0.35,
                 "layers": [_l("sine", f, amp=1 / 3, lfo=(0.25, DRONE_IS_LFO_DEPTH), **LOOP)
                            for f in (65.375, 98, 130.75)]},
    "drone_hellir": {"seconds": L, "vol": 0.35,
                     "layers": [_l("sine", 61.75, amp=0.25, **LOOP),
                                _l("sine", 87.25, amp=0.25, **LOOP),
                                _l("sine", 123.5, amp=0.25, **LOOP),
                                _l("sine", 55, seconds=0.4, amp=0.25, count=7, every=1.25)]},
    "boss_layer": {"seconds": L, "vol": 0.30,
                   "layers": [_l("square", 55, seconds=0.125, amp=0.8, count=32, every=0.25),
                              _noise(seconds=0.03, amp=0.2, count=16, every=0.5,
                                     filter=("highpass", HAT_HP_HZ))]},
}

_cache = {}


def duration_s(sound_id):
    return RECIPES[sound_id]["seconds"]


def sample_count(sound_id):
    return int(AUDIO["sample_rate"] * duration_s(sound_id))


def build(sound_id):
    """Sýni hljóðsins sem array('h'); reiknað einu sinni í hverri keyrslu (skyndiminni)."""
    samples = _cache.get(sound_id)
    if samples is None:
        samples = Synth().render(RECIPES[sound_id])
        _cache[sound_id] = samples
    return samples


def build_all(progress=None):
    """Öll 33 hljóðin: {id: array('h')}. progress(i, n, sound_id) eftir hvert hljóð."""
    out = {}
    n = len(ALL_IDS)
    for i, sid in enumerate(ALL_IDS):
        out[sid] = build(sid)
        if progress is not None:
            progress(i + 1, n, sid)
    return out


def clear_cache():
    _cache.clear()


def timings():
    """(id, sekúndur) fyrir hvert hljóð með tómt skyndiminni (mælingar)."""
    clear_cache()
    out = []
    for sid in ALL_IDS:
        t = time.perf_counter()
        build(sid)
        out.append((sid, time.perf_counter() - t))
    return out
