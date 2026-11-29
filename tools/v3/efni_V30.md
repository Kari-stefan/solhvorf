# Efni V30 · Tónlist II: laglínur og stingers

Nótur sem aðallotan skrifar; `coder` semur ekki og setur þær inn ORÐRÉTT í `solhvorf/audio/music_tracks.py` og `solhvorf/content/packs/v30_stingers.py`. `test_every_track_has_notes` fellur á lagi eða stefi sem vantar. Allt er frumsamið í stíl þjóðlaga (þröngt tónsvið, þrepagangur, tvísöngur í hreinum fimmundum); ekkert þekkt lag er notað.

Svar notanda um lögin úr V15 (S11): ekkert svar barst og notandinn hafnaði stoppunum, svo „já“ gildir: lögin eru smíðuð eftir reglum V15 óbreyttum (skráð í `PROGRESS.md`).

## Snið (það sama og `valmynd` og `hraun`)

- Nóta laglínu: `(skref, þrep, lengd)` eða `(skref, þrep, lengd, hálftónar)`; þrep 0 = grunntónn, 7 = áttund ofar, −1 = sjöunda þrep fyrir neðan grunntón (`note_midi` ræður við neikvæð þrep).
- Skref á takt (`steps`): 16 nema þar sem annað stendur. `badstofa` (3/4) hefur 12 skref á takt (sextándupartar; fjórðipartur = 4), `boss_jolakottur` (12/8) hefur 12 skref á takt (áttundupartar; punkteraður fjórðipartur = 3).
- Tromma: `(skref, STERK)` eða `(skref, VEIK)`; hér skrifað `S` og `V`.
- `_up(bars, n)` er fallið sem er til: sömu nótur `n` hálftónum ofar (neðar ef `n` er neikvætt). `FIFTH` = 7.
- Styrkur (`vol`), bergmál (`echo`) og hljóðfæri sem hér eru ekki nefnd: `coder` velur innan reglna V15 og mælinga prófanna (hvert ástand + drón < 0 dBFS, tónlist undir brellum).

## `badstofa` · A dórísk, 3/4, 54 BPM, 8 taktar, 12 skref á takt

`raul` (kvæðarödd, `root_midi` 57; Amma raular fjóra takta og þegir fjóra):

```python
BADSTOFA_RAUL = [
    [(0, 0, 4), (4, 2, 4), (8, 4, 4)],
    [(0, 4, 8), (8, 3, 4)],
    [(0, 2, 4), (4, 3, 4), (8, 1, 4)],
    [(0, 0, 12)],
    [], [], [], [],
]
```

`eldur`: `snark` (einn taktur, engar nótur).

## `is` · C lýdísk, 60 BPM, 8 taktar

`lag` (klukka, `root_midi` 72, langt bergmál):

```python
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
```

`tvisongur` (kvæðarödd, `root_midi` 48: lág rödd undir klukkunni, lágur styrkur):

```python
IS_TVISONGUR = ([[], [], [], [(8, 4, 8)]] + _up(IS_LAG[4:7], FIFTH)
                + [[(0, 1, 4, FIFTH), (4, 7, 12)]])
```

`slagverk` (2 taktar, strjált):

```python
IS_SLAGVERK = [
    [(0, S), (10, V)],
    [(0, S), (8, V), (14, V)],
]
```

`bordun`: `midis` (36, 43) með 0,25 Hz LFO.

## `hellir` · B lókrísk, 48 BPM, 6 taktar

`lag` (djúp kvæðarödd, `root_midi` 47; stökkið B–F er einkenni lagsins):

```python
HELLIR_LAG = [
    [(0, 0, 8), (8, 4, 8)],
    [(0, 3, 4), (4, 4, 4), (8, 1, 8)],
    [(0, 2, 4), (4, 1, 4), (8, 0, 8)],
    [(0, 0, 8), (8, 4, 8)],
    [(0, 5, 4), (4, 4, 4), (8, 1, 8)],
    [(0, 2, 4), (4, 1, 4), (8, 0, 8)],
]
```

`tvisongur` (kvæðarödd, `root_midi` 47, hrein fimmund NEÐAR; endar á grunntóni áttund neðar):

```python
HELLIR_TVISONGUR = ([[], [], [(8, 0, 8, -FIFTH)]] + _up(HELLIR_LAG[3:5], -FIFTH)
                    + [[(0, 2, 4, -FIFTH), (4, 1, 4, -FIFTH), (8, -7, 8)]])
```

`slagverk` (2 taktar, stapp annað hvert slag):

```python
HELLIR_SLAGVERK = [
    [(0, S), (8, S)],
    [(0, S), (8, S), (12, V)],
]
```

`bordun`: `midis` (35, 41) (B1 og F2).

## `boss_natttroll` · A frýgísk, 96 BPM, 8 taktar

`ostinato` (lágt langspil, `root_midi` 45; 1 1 b2 1 / 1 1 5 4):

```python
NATTTROLL_OSTINATO = [
    [(0, 0, 4), (4, 0, 4), (8, 1, 4), (12, 0, 4)],
    [(0, 0, 4), (4, 0, 4), (8, 4, 4), (12, 3, 4)],
]
```

`lag` (kvæðarödd, `root_midi` 57):

```python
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
```

Slagverk (2 taktar hvert, þéttist með fösum):

```python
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
```

`bordun`: `midis` (33, 40), púls á hverju slagi.

## `boss_jolakottur` · C moll með hækkaðri ferund (`moll_hf`), 12/8, 80 punkteraðar, 8 taktar, 12 skref á takt

`ostinato` (langspil, `root_midi` 48; þríólur 1 b3 5 / 1 b3 #4):

```python
JOLAKOTTUR_OSTINATO = [
    [(0, 0, 1), (1, 2, 1), (2, 4, 1), (3, 0, 1), (4, 2, 1), (5, 4, 1),
     (6, 0, 1), (7, 2, 1), (8, 4, 1), (9, 0, 1), (10, 2, 1), (11, 4, 1)],
    [(0, 0, 1), (1, 2, 1), (2, 3, 1), (3, 0, 1), (4, 2, 1), (5, 3, 1),
     (6, 0, 1), (7, 2, 1), (8, 3, 1), (9, 0, 1), (10, 2, 1), (11, 3, 1)],
]
```

`lag` (klukka, `root_midi` 60; fallandi litlar tvíundir 8–7, b6–5, 5–#4, b3–2):

```python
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
```

Slagverk (2 taktar hvert):

```python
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
```

`bordun`: `midis` (36, 43).

## `boss_gryla` · B lókrísk, 108 BPM, 12 taktar

`ostinato` (lágt langspil, `root_midi` 35):

```python
GRYLA_OSTINATO = [
    [(0, 0, 2), (2, 0, 2), (4, 0, 2), (6, 1, 2), (8, 0, 2), (10, 0, 2), (12, 4, 2), (14, 3, 2)],
    [(0, 0, 2), (2, 0, 2), (4, 0, 2), (6, 1, 2), (8, 0, 2), (10, -1, 2), (12, 0, 4)],
]
```

Kórinn: `lag` (kvæðarödd, `root_midi` 47; 1 1 b2 1 / 3 b2 1 7) og `tvisongur` (sama rödd hreinni fimmund ofar í öllum tólf töktum):

```python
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
```

Slagverk (2 taktar hvert):

```python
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
```

`bordun`: `midis` (35, 41).

## `dogun` · D lýdísk, 60 BPM, 8 taktar

Stofnar `valmynd` óbreyttir, auk `langspil` (langspil, `root_midi` 62) sem leikur leiðarstefið áttund ofar:

```python
DOGUN_LANGSPIL = [[(s, d + 7, ln) for s, d, ln in bar] for bar in VALMYND_LAG]
```

## Stingers (`notes`: `(hljóðfæri, skref, midi, lengd)`; skref = sextándupartur við `bpm`)

| id | s | bpm | Nótur |
|---|---|---|---|
| `sting_sigur` | 4,0 | 72 | `("langspil", 0, 62, 2)`, `("langspil", 2, 64, 2)`, `("langspil", 4, 66, 2)`, `("langspil", 6, 68, 2)`, `("langspil", 8, 69, 12)`, `("kvaedarodd", 0, 69, 2)`, `("kvaedarodd", 2, 71, 2)`, `("kvaedarodd", 4, 73, 2)`, `("kvaedarodd", 6, 75, 2)`, `("kvaedarodd", 8, 76, 12)`, `("kvaedarodd", 8, 62, 12)` (orðrétt úr `tools/v3/music_proto.py:332–333`) |
| `sting_daudi` | 3,6 | 60 | `("langspil", 0, 69, 3)`, `("langspil", 3, 67, 3)`, `("langspil", 6, 65, 3)`, `("langspil", 9, 64, 3)`, `("langspil", 12, 59, 10)`, `("kvaedarodd", 12, 65, 10)` (orðrétt úr `:335–336`) |
| `sting_run` | 1,2 | 90 | `("langspil", 0, 57, 1)`, `("langspil", 1, 64, 1)`, `("langspil", 2, 69, 6)` (orðrétt úr `:338`) |
| `sting_haed` | 2,0 | 60 | `("langspil", 0, 69, 2)`, `("langspil", 2, 68, 2)`, `("langspil", 4, 62, 4)`, `("kvaedarodd", 4, 50, 4)` (upphaf leiðarstefsins afturábak: 5, #4, 1, með djúpum grunntóni undir) |
| `sting_innsigli` | 0,8 | 150 | `("klukka", 0, 74, 1)`, `("klukka", 1, 81, 1)`, `("klukka", 2, 86, 6)` (fimmund og áttund á klukku) |
| `sting_afrek` | 1,0 | 120 | `("klukka", 0, 74, 2)`, `("klukka", 2, 81, 2)`, `("klukka", 4, 80, 1)`, `("klukka", 5, 81, 3)` (upphaf leiðarstefsins: 1, 5, #4, 5) |
| `sting_boss_natttroll` | 2,0 | 60 | `("langspil", 0, 45, 2)`, `("langspil", 2, 45, 2)`, `("langspil", 4, 46, 2)`, `("langspil", 6, 45, 2)` (ostinato 1 1 b2 1, hægt) |
| `sting_boss_jolakottur` | 2,0 | 90 | `("langspil", 0, 48, 2)`, `("langspil", 2, 51, 2)`, `("langspil", 4, 55, 2)`, `("langspil", 6, 48, 2)`, `("langspil", 8, 51, 2)`, `("langspil", 10, 54, 2)` (1 b3 5 / 1 b3 #4, hægt) |
| `sting_boss_gryla` | 2,0 | 60 | `("kvaedarodd", 0, 47, 2)`, `("kvaedarodd", 0, 54, 2)`, `("kvaedarodd", 2, 47, 2)`, `("kvaedarodd", 2, 54, 2)`, `("kvaedarodd", 4, 48, 2)`, `("kvaedarodd", 4, 55, 2)`, `("kvaedarodd", 6, 47, 2)`, `("kvaedarodd", 6, 54, 2)` (kórinn 1 1 b2 1 í fimmundum, hægt) |

Standist stef ekki `analysis.checks` (klipping, styrkflokkur, tíðnisvið): breyttu `vol` og flokki, ekki nótunum; dugi það ekki, segðu frá í skýrslunni.
