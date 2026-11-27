"""Lögin (v3 · V15, PLAN-V3.md V15 og B1): nótur, tóntegundir og stofnar.

Hrein gögn og reikningur úr þeim; hvorki pygame né sýni. `music.py` smíðar lögin úr
þessu með hljóðfærunum í `music_instruments.py`.

    TRACKS = {id: {"bpm", "beats", "steps": 16, "bars", "mode",
                   "stems": {heiti: {"inst", "root_midi" eða "midis", "bars", "vol",
                                     "echo"}}}}

- `bars` lagsins er lengd lykkjunnar í töktum; `bars` stofns er listi takta, hver
  taktur listi nótna, og lengd stofnsins er `len(bars)` taktar (deilir lengd lagsins).
- Nóta laglínu: `(skref, þrep, lengd)` eða `(skref, þrep, lengd, hálftónar)`; skref og
  lengd í sextándupörtum takts (`steps` = 16), þrep 0 = grunntónn, 7 = áttund ofar:
  midi = root_midi + 12 × (þrep // 7) + MODES[mode][þrep % 7] + hálftónar.
- Nóta trommu: `(skref, STERK)` eða `(skref, VEIK)`.
- Bordún hefur engar nótur (`bars` = [[]], einn taktur) en `midis` (grunntónn og
  fimmund).
- `vol`: toppur stofnsins sem hlutfall af `AUDIO["clip"]` eftir smíði.
- `echo`: (seinkun í s, endurgjöf, styrkur fyrsta bergmáls) eða ekkert.

Lengd takts `SR × 60 / bpm × beats` er heil tala sýna (88200 og 73500), svo stofnarnir
lykkjast sýnisamstillt.
"""

from ..config import AUDIO

SR = AUDIO["sample_rate"]
SECONDS_PER_MINUTE = 60

MODES = {
    "lydian": (0, 2, 4, 6, 7, 9, 11),
    "dorian": (0, 2, 3, 5, 7, 9, 10),
    "phrygian": (0, 1, 3, 5, 7, 8, 10),
    "locrian": (0, 1, 3, 5, 6, 8, 10),
    "moll_hf": (0, 2, 3, 6, 7, 8, 11),
}
DEGREES = 7                         # þrep í áttund
OCTAVE = 12                         # hálftónar í áttund
FIFTH = 7                           # hálftónar: hrein fimmund (tvísöngur)
STERK, VEIK = True, False           # tromma: sterkt eða veikt slag


def _up(bars, semis):
    """Sömu nótur `semis` hálftónum ofar (fjórða gildið)."""
    return [[(s, d, ln, semis) for s, d, ln in bar] for bar in bars]


# ── valmynd: leiðarstefið (B1), D lýdísk, 60 BPM ──
# 1(8) 5(8) | #4(4) 5(12) | 6(4) 5(4) 3(8) | 2(4) 1(12), taktar 1–4 og aftur 5–8
VALMYND_STEF = [
    [(0, 0, 8), (8, 4, 8)],
    [(0, 3, 4), (4, 4, 12)],
    [(0, 5, 4), (4, 4, 4), (8, 2, 8)],
    [(0, 1, 4), (4, 0, 12)],
]
VALMYND_LAG = VALMYND_STEF + VALMYND_STEF
# Tvísöngur: taktar 1–4 þögn, 5–7 = lag + fimmund, taktur 8 endar á grunntóni áttund
# ofar (regla B1).
VALMYND_TVISONGUR = ([[], [], [], []] + _up(VALMYND_LAG[4:7], FIFTH)
                     + [[(0, 1, 4, FIFTH), (4, 7, 12)]])

# ── hraun: Hraunhellar, A dórísk, 72 BPM (frumgerðin tools/v3/music_proto.py:186–204) ──
HRAUN_LAG = [
    [(0, 4, 4), (4, 4, 2), (6, 3, 2), (8, 4, 4), (12, 6, 2), (14, 4, 2)],
    [(0, 3, 4), (4, 2, 2), (6, 3, 2), (8, 4, 8)],
    [(0, 4, 4), (4, 6, 2), (6, 7, 2), (8, 6, 4), (12, 4, 2), (14, 3, 2)],
    [(0, 2, 2), (2, 3, 2), (4, 4, 4), (8, 0, 8)],
    [(0, 7, 6), (6, 6, 2), (8, 5, 4), (12, 4, 4)],
    [(0, 6, 4), (4, 5, 2), (6, 4, 2), (8, 3, 8)],
    [(0, 4, 4), (4, 3, 2), (6, 2, 2), (8, 1, 4), (12, 2, 2), (14, 3, 2)],
    [(0, 4, 4), (4, 3, 4), (8, 0, 8)],
]
HRAUN_TVISONGUR = ([[], [], [], [(8, 4, 8)]] + _up(HRAUN_LAG[4:7], FIFTH)
                   + [[(0, 8, 4), (4, 7, 4), (8, 7, 8)]])
HRAUN_SLAGVERK = [
    [(0, STERK), (6, VEIK), (8, STERK), (12, VEIK), (14, VEIK)],
    [(0, STERK), (4, VEIK), (8, STERK), (10, VEIK), (12, STERK)],
]

# Samsetning bylgju 3: `vol` allra stofna × 0,9 (var 0,30 / 0,42 / 0,34 / 0,45), svo
# tónlistin í bardaga með drónu hæðarinnar sé ≤ −26 dBA50 (test_music_sits_under_sfx).
TRACKS = {
    "valmynd": {
        "bpm": 60, "beats": 4, "steps": 16, "bars": 8, "mode": "lydian",
        "stems": {
            "bordun": {"inst": "bordun", "midis": (38, 45), "bars": [[]], "vol": 0.27},
            "lag": {"inst": "kvaedarodd", "root_midi": 62, "bars": VALMYND_LAG,
                    "vol": 0.378, "echo": (0.5, 0.25, 0.20)},
            "tvisongur": {"inst": "kvaedarodd", "root_midi": 62, "bars": VALMYND_TVISONGUR,
                          "vol": 0.306, "echo": (0.5, 0.25, 0.20)},
        },
    },
    "hraun": {
        "bpm": 72, "beats": 4, "steps": 16, "bars": 8, "mode": "dorian",
        "stems": {
            "bordun": {"inst": "bordun", "midis": (45, 52), "bars": [[]], "vol": 0.27},
            "lag": {"inst": "langspil", "root_midi": 57, "bars": HRAUN_LAG, "vol": 0.378,
                    "echo": (0.4167, 0.33, 0.28)},
            "tvisongur": {"inst": "kvaedarodd", "root_midi": 57, "bars": HRAUN_TVISONGUR,
                          "vol": 0.306, "echo": (0.4167, 0.33, 0.22)},
            "slagverk": {"inst": "tromma", "bars": HRAUN_SLAGVERK, "vol": 0.405},
        },
    },
}


# ── Reikningur ──────────────────────────────────
def bar_samples(track_id):
    """Lengd takts í sýnum (heil tala: SR × 60 / bpm × beats)."""
    t = TRACKS[track_id]
    return SR * SECONDS_PER_MINUTE * t["beats"] // t["bpm"]


def bar_is_whole(track_id):
    """True ef SR × 60 × beats deilist með bpm (takturinn er heil tala sýna)."""
    t = TRACKS[track_id]
    return (SR * SECONDS_PER_MINUTE * t["beats"]) % t["bpm"] == 0


def step_samples(track_id):
    """Lengd sextándaparts (skrefs) í sýnum; þarf ekki að vera heil tala."""
    return bar_samples(track_id) / TRACKS[track_id]["steps"]


def track_samples(track_id):
    """Lengd lykkju lagsins í sýnum."""
    return bar_samples(track_id) * TRACKS[track_id]["bars"]


def track_seconds(track_id):
    return track_samples(track_id) / SR


def stem_bars(track_id, stem):
    return len(TRACKS[track_id]["stems"][stem]["bars"])


def stem_samples(track_id, stem):
    return bar_samples(track_id) * stem_bars(track_id, stem)


def stem_names(track_id):
    return tuple(TRACKS[track_id]["stems"])


def note_midi(track_id, stem, note):
    """midi nótu (skref, þrep, lengd[, hálftónar]) í stofninum."""
    t = TRACKS[track_id]
    spec = t["stems"][stem]
    degree = note[1]
    semis = note[3] if len(note) > 3 else 0
    scale = MODES[t["mode"]]
    return (spec["root_midi"] + OCTAVE * (degree // DEGREES) + scale[degree % DEGREES]
            + semis)


def note_count(track_id):
    """Fjöldi nótna (og trommuslaga) í öllum stofnum lagsins."""
    return sum(len(bar) for spec in TRACKS[track_id]["stems"].values()
               for bar in spec["bars"])
