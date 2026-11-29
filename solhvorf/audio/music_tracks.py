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

v3 · V30 (lögin sjö; nótur orðrétt úr `tools/v3/efni_V30.md`):
- `steps` er fjöldi skrefa á takt: 16 nema `badstofa` (3/4, sextándupartar) og
  `boss_jolakottur` (12/8, áttundupartar), sem hafa 12.
- `"perc"` (Boss-lög): slagverksstofnar fasanna (`slagverk_1/2/3`), hver 2 taktar.
  Þeir eru ekki í `stems` (rásir 2–5 bera mest fjóra stofna); `MusicPlayer` spilar þá á
  rás 1 með `Channel.queue()`. `stem_spec`, `stem_bars` og `stem_samples` ná yfir hvort
  tveggja; `stem_names` eru aðeins `stems` og `perc_names` aðeins `perc`.
- Bordún: `"swells"` (bogastrok eða púlsar á lengdinni) og `"depth"` (dýpt) eru valkvæð.
- Tónhljóðfæri: `"tone"` (blær, `music_instruments.TONES`) er valkvætt.
- `snark` (`eldur` í baðstofunni) hefur engar nótur, aðeins `"seed"`.
- `"shares"` (`dogun`): (lag, stofnar) sem eru eins og stofnar annars lags; spilarinn
  endurnýtir þá ef hitt lagið er í minni.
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
S, V = STERK, VEIK                  # V30: rithátturinn í efni_V30.md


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

# ── V30 · laglínur (orðrétt úr tools/v3/efni_V30.md) ──────────────────────
# badstofa · A dórísk, 3/4, 54 BPM, 8 taktar, 12 skref á takt
BADSTOFA_RAUL = [
    [(0, 0, 4), (4, 2, 4), (8, 4, 4)],
    [(0, 4, 8), (8, 3, 4)],
    [(0, 2, 4), (4, 3, 4), (8, 1, 4)],
    [(0, 0, 12)],
    [], [], [], [],
]

# is · C lýdísk, 60 BPM, 8 taktar
IS_LAG = [
    [(0, 4, 8), (8, 7, 8)],
    [(0, 6, 4), (4, 4, 12)],
    [(0, 3, 8), (8, 4, 4), (12, 2, 4)],
    [(0, 1, 4), (4, 0, 12)],
    [(0, 4, 8), (8, 7, 8)],
    [(0, 6, 4), (4, 4, 12)],
    [(0, 3, 8), (8, 2, 8)],
    [(0, 1, 4), (4, 0, 12)],
]
IS_TVISONGUR = ([[], [], [], [(8, 4, 8)]] + _up(IS_LAG[4:7], FIFTH)
                + [[(0, 1, 4, FIFTH), (4, 7, 12)]])
IS_SLAGVERK = [
    [(0, S), (10, V)],
    [(0, S), (8, V), (14, V)],
]

# hellir · B lókrísk, 48 BPM, 6 taktar
HELLIR_LAG = [
    [(0, 0, 8), (8, 4, 8)],
    [(0, 3, 4), (4, 4, 4), (8, 1, 8)],
    [(0, 2, 4), (4, 1, 4), (8, 0, 8)],
    [(0, 0, 8), (8, 4, 8)],
    [(0, 5, 4), (4, 4, 4), (8, 1, 8)],
    [(0, 2, 4), (4, 1, 4), (8, 0, 8)],
]
HELLIR_TVISONGUR = ([[], [], [(8, 0, 8, -FIFTH)]] + _up(HELLIR_LAG[3:5], -FIFTH)
                    + [[(0, 2, 4, -FIFTH), (4, 1, 4, -FIFTH), (8, -7, 8)]])
HELLIR_SLAGVERK = [
    [(0, S), (8, S)],
    [(0, S), (8, S), (12, V)],
]

# boss_natttroll · A frýgísk, 96 BPM, 8 taktar
NATTTROLL_OSTINATO = [
    [(0, 0, 4), (4, 0, 4), (8, 1, 4), (12, 0, 4)],
    [(0, 0, 4), (4, 0, 4), (8, 4, 4), (12, 3, 4)],
]
NATTTROLL_LAG = [
    [(0, 0, 8), (8, 1, 4), (12, 0, 4)],
    [(0, 2, 4), (4, 1, 4), (8, 0, 8)],
    [(0, 4, 8), (8, 3, 4), (12, 2, 4)],
    [(0, 1, 8), (8, 0, 8)],
    [(0, 4, 4), (4, 5, 4), (8, 4, 8)],
    [(0, 3, 4), (4, 2, 4), (8, 1, 8)],
    [(0, 2, 4), (4, 1, 4), (8, 2, 4), (12, 1, 4)],
    [(0, 1, 4), (4, 0, 12)],
]
NATTTROLL_TVISONGUR = ([[], [], [], [(8, 4, 8)]] + _up(NATTTROLL_LAG[4:7], FIFTH)
                       + [[(0, 1, 4, FIFTH), (4, 7, 12)]])
NATTTROLL_SLAGVERK_1 = [
    [(0, S), (8, S)],
    [(0, S), (8, S), (12, V)],
]
NATTTROLL_SLAGVERK_2 = [
    [(0, S), (4, V), (8, S), (12, V)],
    [(0, S), (4, V), (8, S), (10, V), (12, S)],
]
NATTTROLL_SLAGVERK_3 = [
    [(0, S), (2, V), (4, S), (8, S), (10, V), (12, S), (14, V)],
    [(0, S), (2, V), (4, S), (6, V), (8, S), (10, V), (12, S), (14, S)],
]

# boss_jolakottur · C moll með hækkaðri ferund, 12/8, 80 punkteraðar, 12 skref á takt
JOLAKOTTUR_OSTINATO = [
    [(0, 0, 1), (1, 2, 1), (2, 4, 1), (3, 0, 1), (4, 2, 1), (5, 4, 1),
     (6, 0, 1), (7, 2, 1), (8, 4, 1), (9, 0, 1), (10, 2, 1), (11, 4, 1)],
    [(0, 0, 1), (1, 2, 1), (2, 3, 1), (3, 0, 1), (4, 2, 1), (5, 3, 1),
     (6, 0, 1), (7, 2, 1), (8, 3, 1), (9, 0, 1), (10, 2, 1), (11, 3, 1)],
]
JOLAKOTTUR_LAG = [
    [(0, 7, 3), (3, 6, 3), (6, 7, 3), (9, 6, 3)],
    [(0, 5, 6), (6, 4, 6)],
    [(0, 4, 3), (3, 3, 3), (6, 4, 3), (9, 3, 3)],
    [(0, 2, 6), (6, 1, 3), (9, 0, 3)],
    [(0, 7, 3), (3, 6, 3), (6, 7, 3), (9, 6, 3)],
    [(0, 5, 3), (3, 4, 3), (6, 5, 3), (9, 4, 3)],
    [(0, 4, 3), (3, 3, 3), (6, 2, 3), (9, 1, 3)],
    [(0, 2, 3), (3, 1, 3), (6, 0, 6)],
]
JOLAKOTTUR_TVISONGUR = ([[], [], [], [(6, 4, 6)]] + _up(JOLAKOTTUR_LAG[4:7], FIFTH)
                        + [[(0, 2, 3, FIFTH), (3, 1, 3, FIFTH), (6, 7, 6)]])
JOLAKOTTUR_SLAGVERK_1 = [
    [(0, S), (6, S)],
    [(0, S), (6, S), (9, V)],
]
JOLAKOTTUR_SLAGVERK_2 = [
    [(0, S), (3, V), (6, S), (9, V)],
    [(0, S), (3, V), (6, S), (9, V), (11, V)],
]
JOLAKOTTUR_SLAGVERK_3 = [
    [(0, S), (2, V), (3, S), (5, V), (6, S), (8, V), (9, S), (11, V)],
    [(0, S), (2, V), (3, S), (5, V), (6, S), (8, V), (9, S), (10, V), (11, V)],
]

# boss_gryla · B lókrísk, 108 BPM, 12 taktar
GRYLA_OSTINATO = [
    [(0, 0, 2), (2, 0, 2), (4, 0, 2), (6, 1, 2), (8, 0, 2), (10, 0, 2), (12, 4, 2), (14, 3, 2)],
    [(0, 0, 2), (2, 0, 2), (4, 0, 2), (6, 1, 2), (8, 0, 2), (10, -1, 2), (12, 0, 4)],
]
GRYLA_LAG = [
    [(0, 0, 4), (4, 0, 4), (8, 1, 4), (12, 0, 4)],
    [(0, 2, 4), (4, 1, 4), (8, 0, 4), (12, -1, 4)],
    [(0, 0, 4), (4, 0, 4), (8, 1, 4), (12, 0, 4)],
    [(0, 2, 4), (4, 1, 4), (8, 0, 8)],
    [(0, 4, 4), (4, 4, 4), (8, 5, 4), (12, 4, 4)],
    [(0, 3, 4), (4, 2, 4), (8, 1, 4), (12, 0, 4)],
    [(0, 4, 4), (4, 4, 4), (8, 5, 4), (12, 4, 4)],
    [(0, 3, 4), (4, 2, 4), (8, 1, 8)],
    [(0, 0, 4), (4, 0, 4), (8, 1, 4), (12, 0, 4)],
    [(0, 2, 4), (4, 1, 4), (8, 0, 4), (12, -1, 4)],
    [(0, 2, 4), (4, 3, 4), (8, 2, 4), (12, 1, 4)],
    [(0, 1, 4), (4, 0, 12)],
]
GRYLA_TVISONGUR = _up(GRYLA_LAG[0:11], FIFTH) + [[(0, 1, 4, FIFTH), (4, 7, 12)]]
GRYLA_SLAGVERK_1 = [
    [(0, S), (8, S)],
    [(0, S), (6, V), (8, S)],
]
GRYLA_SLAGVERK_2 = [
    [(0, S), (4, S), (8, S), (12, S)],
    [(0, S), (4, S), (8, S), (12, S), (14, V)],
]
GRYLA_SLAGVERK_3 = [
    [(0, S), (2, V), (4, S), (6, V), (8, S), (10, V), (12, S), (14, V)],
    [(0, S), (2, V), (4, S), (6, V), (8, S), (10, S), (12, S), (14, S)],
]

# dogun · D lýdísk, 60 BPM, 8 taktar: stofnar valmynd + langspil áttund ofar
DOGUN_LANGSPIL = [[(s, d + 7, ln) for s, d, ln in bar] for bar in VALMYND_LAG]

# Styrkur, bergmál og hljóðfæri sem efni_V30.md nefnir ekki: val ritara (V30), stillt
# eftir mælingum prófanna (tests/test_v30_music.py).
# badstofa er 8 dB lægri en önnur lög (test_badstofa_8_db_lower: dBA50 blöndunnar)
BADSTOFA_ELDUR_VOL = 0.20
BADSTOFA_RAUL_VOL = 0.31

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
    # ── V30 ──
    "badstofa": {
        "bpm": 54, "beats": 3, "steps": 12, "bars": 8, "mode": "dorian",
        "stems": {
            "eldur": {"inst": "snark", "seed": 11, "bars": [[]], "vol": BADSTOFA_ELDUR_VOL},
            "raul": {"inst": "kvaedarodd", "root_midi": 57, "bars": BADSTOFA_RAUL,
                     "vol": BADSTOFA_RAUL_VOL, "echo": (0.5556, 0.25, 0.18)},
        },
    },
    "is": {
        "bpm": 60, "beats": 4, "steps": 16, "bars": 8, "mode": "lydian",
        "stems": {
            "bordun": {"inst": "bordun", "midis": (36, 43), "swells": 1, "bars": [[]],
                       "vol": 0.27},
            "lag": {"inst": "klukka", "root_midi": 72, "bars": IS_LAG, "vol": 0.34,
                    "echo": (0.75, 0.45, 0.35)},
            "tvisongur": {"inst": "kvaedarodd", "root_midi": 48, "bars": IS_TVISONGUR,
                          "vol": 0.24, "echo": (0.75, 0.3, 0.2)},
            "slagverk": {"inst": "tromma", "bars": IS_SLAGVERK, "vol": 0.36},
        },
    },
    "hellir": {
        "bpm": 48, "beats": 4, "steps": 16, "bars": 6, "mode": "locrian",
        "stems": {
            "bordun": {"inst": "bordun", "midis": (35, 41), "bars": [[]], "vol": 0.27},
            "lag": {"inst": "kvaedarodd", "root_midi": 47, "tone": "djup",
                    "bars": HELLIR_LAG, "vol": 0.34, "echo": (0.625, 0.35, 0.25)},
            "tvisongur": {"inst": "kvaedarodd", "root_midi": 47, "tone": "djup",
                          "bars": HELLIR_TVISONGUR, "vol": 0.27,
                          "echo": (0.625, 0.35, 0.2)},
            "slagverk": {"inst": "tromma", "bars": HELLIR_SLAGVERK, "vol": 0.36},
        },
    },
    "boss_natttroll": {
        "bpm": 96, "beats": 4, "steps": 16, "bars": 8, "mode": "phrygian",
        "stems": {
            "bordun": {"inst": "bordun", "midis": (33, 40), "swells": 4, "depth": 0.4,
                       "bars": [[]], "vol": 0.27},
            "ostinato": {"inst": "langspil", "root_midi": 45, "tone": "djup",
                         "bars": NATTTROLL_OSTINATO, "vol": 0.26},
            "lag": {"inst": "kvaedarodd", "root_midi": 57, "bars": NATTTROLL_LAG,
                    "vol": 0.23, "echo": (0.3125, 0.3, 0.2)},
            "tvisongur": {"inst": "kvaedarodd", "root_midi": 57,
                          "bars": NATTTROLL_TVISONGUR, "vol": 0.19,
                          "echo": (0.3125, 0.3, 0.18)},
        },
        "perc": {
            "slagverk_1": {"inst": "tromma", "bars": NATTTROLL_SLAGVERK_1, "vol": 0.34},
            "slagverk_2": {"inst": "tromma", "bars": NATTTROLL_SLAGVERK_2, "vol": 0.34},
            "slagverk_3": {"inst": "tromma", "bars": NATTTROLL_SLAGVERK_3, "vol": 0.34},
        },
    },
    "boss_jolakottur": {
        "bpm": 80, "beats": 4, "steps": 12, "bars": 8, "mode": "moll_hf",
        "stems": {
            "bordun": {"inst": "bordun", "midis": (36, 43), "bars": [[]], "vol": 0.27},
            "ostinato": {"inst": "langspil", "root_midi": 48, "tone": "djup",
                         "bars": JOLAKOTTUR_OSTINATO, "vol": 0.26},
            "lag": {"inst": "klukka", "root_midi": 60, "bars": JOLAKOTTUR_LAG, "vol": 0.23,
                    "echo": (0.375, 0.35, 0.25)},
            "tvisongur": {"inst": "kvaedarodd", "root_midi": 60,
                          "bars": JOLAKOTTUR_TVISONGUR, "vol": 0.19,
                          "echo": (0.375, 0.3, 0.18)},
        },
        "perc": {
            "slagverk_1": {"inst": "tromma", "bars": JOLAKOTTUR_SLAGVERK_1, "vol": 0.34},
            "slagverk_2": {"inst": "tromma", "bars": JOLAKOTTUR_SLAGVERK_2, "vol": 0.34},
            "slagverk_3": {"inst": "tromma", "bars": JOLAKOTTUR_SLAGVERK_3, "vol": 0.34},
        },
    },
    "boss_gryla": {
        "bpm": 108, "beats": 4, "steps": 16, "bars": 12, "mode": "locrian",
        "stems": {
            "bordun": {"inst": "bordun", "midis": (35, 41), "bars": [[]], "vol": 0.27},
            "ostinato": {"inst": "langspil", "root_midi": 35, "tone": "djup",
                         "bars": GRYLA_OSTINATO, "vol": 0.28},
            "lag": {"inst": "kvaedarodd", "root_midi": 47, "tone": "djup",
                    "bars": GRYLA_LAG, "vol": 0.28, "echo": (0.2778, 0.3, 0.2)},
            "tvisongur": {"inst": "kvaedarodd", "root_midi": 47, "tone": "djup",
                          "bars": GRYLA_TVISONGUR, "vol": 0.24,
                          "echo": (0.2778, 0.3, 0.18)},
        },
        "perc": {
            "slagverk_1": {"inst": "tromma", "bars": GRYLA_SLAGVERK_1, "vol": 0.34},
            "slagverk_2": {"inst": "tromma", "bars": GRYLA_SLAGVERK_2, "vol": 0.34},
            "slagverk_3": {"inst": "tromma", "bars": GRYLA_SLAGVERK_3, "vol": 0.34},
        },
    },
}
# dogun: stofnar valmynd óbreyttir (sömu uppskriftir) + langspil áttund ofar
TRACKS["dogun"] = {
    "bpm": 60, "beats": 4, "steps": 16, "bars": 8, "mode": "lydian",
    "stems": dict(TRACKS["valmynd"]["stems"],
                  langspil={"inst": "langspil", "root_midi": 62, "bars": DOGUN_LANGSPIL,
                            "vol": 0.20, "echo": (0.5, 0.25, 0.20)}),
    "shares": ("valmynd", ("bordun", "lag", "tvisongur")),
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
    """Lengd skrefs í sýnum (sextándapartur; V30: 12 skref á takt í badstofa og
    boss_jolakottur); þarf ekki að vera heil tala."""
    return bar_samples(track_id) / TRACKS[track_id]["steps"]


def track_samples(track_id):
    """Lengd lykkju lagsins í sýnum."""
    return bar_samples(track_id) * TRACKS[track_id]["bars"]


def track_seconds(track_id):
    return track_samples(track_id) / SR


def stem_spec(track_id, stem):
    """Uppskrift stofns: úr `stems` eða (Boss-lög, V30) `perc`."""
    t = TRACKS[track_id]
    spec = t["stems"].get(stem)
    if spec is None:
        spec = t.get("perc", {})[stem]
    return spec


def stem_bars(track_id, stem):
    return len(stem_spec(track_id, stem)["bars"])


def stem_samples(track_id, stem):
    return bar_samples(track_id) * stem_bars(track_id, stem)


def stem_names(track_id):
    return tuple(TRACKS[track_id]["stems"])


def perc_names(track_id):
    """Slagverksstofnar fasanna (V30; tómt nema í Boss-lögum)."""
    return tuple(TRACKS[track_id].get("perc", ()))


def all_stem_names(track_id):
    return stem_names(track_id) + perc_names(track_id)


def track_bytes(track_id):
    """Minni allra stofna lagsins (16 bita sýni), líka slagverks (V30)."""
    return 2 * sum(stem_samples(track_id, n) for n in all_stem_names(track_id))


def note_midi(track_id, stem, note):
    """midi nótu (skref, þrep, lengd[, hálftónar]) í stofninum."""
    t = TRACKS[track_id]
    spec = stem_spec(track_id, stem)
    degree = note[1]
    semis = note[3] if len(note) > 3 else 0
    scale = MODES[t["mode"]]
    return (spec["root_midi"] + OCTAVE * (degree // DEGREES) + scale[degree % DEGREES]
            + semis)


def note_count(track_id):
    """Fjöldi nótna (og trommuslaga) í öllum stofnum lagsins."""
    t = TRACKS[track_id]
    specs = list(t["stems"].values()) + list(t.get("perc", {}).values())
    return sum(len(bar) for spec in specs for bar in spec["bars"])
