# SÓLHVÖRF

*The longest night.* A top-down action roguelike built on Icelandic folklore, written in Python with pygame.

It is the winter solstice. Sunna walks down through three floors of caves with an oil lamp, because the sun has not come back. What the lamp does not light she cannot see, and the things in the dark can still see her.

Everything you see and hear is made in code. The repository holds no image files and no sound files: sprites are text grids, sounds and music are synthesised at start-up. The only libraries are pygame (the game) and pytest (the tests).

The game's text is in Icelandic. This is version 3.0.0; [`README.is.md`](README.is.md) is this file in Icelandic.

## Install

You need Python 3.12 or 3.13 and ordinary pygame 2.6.1.

```
python -m venv .venv
.venv\Scripts\python -m pip install -r requirements.txt
```

On macOS and Linux the interpreter is `.venv/bin/python`.

pygame 2.6.1 has no ready-made wheels for Python 3.14. On 3.14, install pygame-ce 2.5.8 instead (`pip install pygame-ce==2.5.8`); the game runs unchanged on either. Do not install both in the same environment: they unpack into the same `pygame` folder and overwrite each other.

## Play

```
.venv\Scripts\python main.py
```

`python -m solhvorf` does the same, and after `pip install .` the command is `solhvorf`.

The game opens a 1280 × 720 window (F11 toggles fullscreen). "Byrja" in the main menu takes you to the baðstofa, the home between runs; the door at the top starts a run. F1 in the main menu shows the version, where your save lives and the third-party licences.

### Controls

Every action can be rebound, for keyboard, mouse and controller, under Stillingar → Stýring. These are the defaults:

<!-- keys -->
| Action | Keyboard and mouse | Controller |
|---|---|---|
| Move up | W / Up | ↑ / LS ↑ (menu) |
| Move down | S / Down | ↓ / LS ↓ (menu) |
| Move left | A / Left | ← / LS ← (menu) |
| Move right | D / Right | → / LS → (menu) |
| Attack | Left click | RT |
| Special attack | Right click | LT / Y |
| Dash | Space | A / LB |
| Flare (Blossi) | Q | B / RB |
| Use / talk | E | X |
| Map | Tab | Back |
| Pause / back | Esc | Start / B (menu) |
| Confirm | Enter / Space | A (menu) |
| Previous tab | Q | LB (menu) |
| Next tab | E | RB (menu) |
| Pick card 1 | 1 | – |
| Pick card 2 | 2 | – |
| Pick card 3 | 3 | – |
| Pick card 4 | 4 | – |
| Play again | R | – |
| About the game | F1 | – |
| Fullscreen | F11 | – |
| Mute | M | – |
<!-- /keys -->

With a controller you move with the left stick and aim with the right stick; "(menu)" marks buttons that only apply in menus.

## What is in the game

- **Light is the core.** The lamp burns oil. An unlit enemy is only a pair of eyes; lit braziers, the flare (Blossi) and oil you find keep the dark back. At zero oil the Shadow comes.
- **Three floors, generated from a seed:** Hraunhellar (lava caves), Íshellar (ice caves) and Grýluhellir. Each floor has ten rooms: four fights, and a merchant, a rune stone, a chest and other special rooms.
- **Five bosses.** Nátttröllið, Jólakötturinn and Grýla close the three floors; Djákninn á Myrká and Lagarfljótsormurinn can take the place of the first two once you have beaten the originals.
- **Seven weapons, 36 runes, six galdrastafir.** Every enemy attack has a warning before it lands, red always means danger, and enemies deal 1 or 2 damage.
- **More than 25 creatures from the folk tales**, each built on one trait from its story, with a rule card the first time you meet it and an entry in the Sagnakver (108 entries to collect).
- **The baðstofa:** Amma sells garments (permanent upgrades), offers a packed lunch for the next run and has a word about how the last one went; the weapon chest, the candles (seed entry), the spinning wheel (wool colours for Sunna) and the Sagnakver are there too.
- **Skammdegi:** 13 difficulty levels on top of the base game, opened one at a time by winning.
- **34 achievements, ten folklore events with a choice, an opening sequence and an ending** that changes with what you have done.
- **Controller support** with rumble and button prompts that follow the device you last touched.

`DESIGN.md` (in Icelandic) is the design document and the source of truth about the game; its appendices list everything that was added after the first version, with numbers.

## Your save, logs and replays

The game keeps its data in a per-user folder, wherever it is started from:

| System | Folder |
|---|---|
| Windows | `%APPDATA%\Solhvorf` |
| macOS | `~/Library/Application Support/Solhvorf` |
| Linux | `~/.local/share/solhvorf` (or `$XDG_DATA_HOME/solhvorf`) |

- `save.json`: progress, settings and statistics. It is written atomically and a damaged file is set aside, not deleted.
- `logs/runs.jsonl`: one line per run (weapon, time, what killed you). `logs/crash-*.txt`: a report if the game ever crashes.
- `replays/`: every run is recorded as a small file of inputs that plays back exactly. Turn it off under Stillingar → Leikur → "Skrá spilun".

Set the environment variable `SOLHVORF_HOME` to use another folder. Nothing is sent anywhere.

## Command line

| Switch | What it does |
|---|---|
| `--practice SPEC` | Practice outside your save: `boss=gryla`, `floor=2`, `weapon=bogi`, `runes=…`, `seed=…`, `fresh`. Nothing is saved |
| `--replay FILE` | Plays a recorded run back (`--headless` checks it without a window) |
| `--skammdegi N` | Starts runs at Skammdegi level N |
| `--selfcheck` | Checks the installation without opening a window and prints a short report |
| `--smoke N` | No window: a bot plays N steps with a fixed seed and exits with 0, or 1 and a traceback |
| `--play` | No window: an honest bot (it sees only what a player sees) plays whole runs and reports the results |
| `--scenes DIR` | Draws named scenes with a fixed seed into `DIR`, one image per scene |
| `--benchmark --headless` | Load test: 150 enemies, 100 projectiles and 1500 particles for 10 s; fails above 16.6 ms per frame. `--audio` adds the mixer and music |
| `--audio-dump DIR` | Writes every sound and music track to WAV files with measurements |

```
.venv\Scripts\python main.py --practice boss=gryla
.venv\Scripts\python main.py --selfcheck
.venv\Scripts\python main.py --smoke 1800 --screenshot build/screens/smoke.png
```

[`PLAYTEST.md`](PLAYTEST.md) is a one-hour play test in five sessions, with the questions the numbers in the game are still waiting on.

## Tests

```
.venv\Scripts\python -m pip install -r requirements-dev.txt
.venv\Scripts\python tools/run_tests.py --jobs 3
```

About 5000 tests, around 20 minutes with three processes; `--fast` leaves out the long simulations. The tests never touch your save: they run with `SOLHVORF_HOME` pointed into `build/`.

## The repository

| Path | What it is |
|---|---|
| `main.py`, `solhvorf/` | The game. `solhvorf/content/packs/` holds content registered through the content registry: creatures, weapons, runes, bosses, sounds, text |
| `tests/` | The tests; `tests/expected_counts.py` is the one place where counts are fixed |
| `tools/` | Test runner, balance measurements, fuzzing and measurement scripts |
| `DESIGN.md` | The design document (Icelandic) |
| `PROGRESS.md`, `PLAN-V3.md`, `POLISH.md` | How the game was built: status, decisions, and the plans for versions 3 and 2 |
| `CHANGELOG.md` | What changed in each version |
| `honnunarskjal.pdf` | The visual mock-up the look started from |
| `SOLHVORF-honnunarskjal.pdf` | An eleven-page description of the game as it was in version 2 |

## Licences

The game uses pygame (LGPL 2.1) and, through it, SDL (zlib). [`THIRD-PARTY-NOTICES.txt`](THIRD-PARTY-NOTICES.txt) lists the libraries and the folklore sources. No licence has been chosen for the game's own code yet.
