# Changelog

What changed in each version of SÓLHVÖRF. The newest version is first. `PROGRESS.md` has the full record, with measurements and decisions; `DESIGN.md` describes the game itself.

## 3.0.0 · 2 December 2026

Fifty work packages in eleven waves (tags `v2.3`, `v3-b1` to `v3-b10`, `v3-alpha`, `v3-beta`, `v3`). Saves from earlier versions are upgraded automatically, and the original file is kept as `save.v1.bak.json`.

### Sturdier

- A run can no longer get stuck: creatures stay inside their room, a watchdog rescues a fight that cannot end, and invariants are checked on every step of the automated runs.
- A memory leak that grew to 800 MB in long sessions is gone; memory now stays under 250 MB after 45 000 steps.
- The save moved to a per-user folder (`%APPDATA%\Solhvorf` on Windows) with atomic writes, a backup, and a visible message if anything goes wrong. A damaged save is set aside, never deleted.
- A crash writes a report to `logs/crash-*.txt`, banks the silver from the run in progress, and shows a window that says where the report is.
- The window scales cleanly on high-DPI screens, pauses when it loses focus, and has an icon and a crosshair.
- Runs with plain `pip install pygame` (2.6.1) as well as pygame-ce 2.5.8.
- `pip install .`, `python -m solhvorf` and `--selfcheck`.

### Deeper

- **Weapons:** four became seven (Rimmugýgur, Bogi, Fótbítur).
- **Runes:** 18 became 36, eight of them old runes and ten bind runes that combine two effects.
- **Bosses:** two alternates, Djákninn á Myrká and Lagarfljótsormurinn, can replace the first two; all five have drawn animation frames and voices.
- **Creatures:** six new ones, and elites went from three to nine named variants, each with its own rule.
- **Skammdegi:** 13 difficulty levels, opened by winning.
- **Krossgötur:** between floors the elves offer a gift that comes with a burden for the next floor, or you can stay silent.
- **Rooms** with shape and variants instead of plain rectangles.
- **Achievements:** 16 became 34, and achievements now open content.
- **Events:** five more folklore events with a choice, and three rare encounters.
- **Amma talks:** she has a line for how the last run went, and there is an epilogue after the first win and a true ending.
- **Sagnakver:** a lore book with 108 entries, filled in as you meet things.
- **Nesti and wool colours:** Amma offers two of five lunches before each run, and the spinning wheel dyes Sunna's hat and sweater.
- **Seeds and replays:** type a seed at the candles; every run is recorded and plays back exactly with `--replay`.

### More finished

- A pixel font and one interface system for every screen; all text sits on a 2 px grid.
- Sunna faces three directions and holds her weapon; creatures and bosses have drawn frames in place of stretched sprites.
- Smooth shadows, a rock texture where nothing has been seen yet, and a frame around the baðstofa.
- An opening sequence in four pictures, a card and an iris between floors, an iris closing on the lamp at death, and a sunrise alone on the screen at victory.
- **Music:** tracks for the menu, the baðstofa, each floor, the three original bosses and the sunrise, with short stingers for big moments. **Sound:** 29 sounds became 87, remixed to measured loudness, with variations, voices for creatures and bosses, ambience for each floor, ducking under big moments, and stereo positioning (with a mono setting).
- Guidance: hints with priorities, a rule card the first time you meet each creature, and feedback when something does not work.
- An end screen that explains what killed you and what to try next.
- Menus and settings in tabs, including accessibility settings (screen flash, clearer warnings, mono sound).
- Controller support with rumble, and rebinding of every action for keyboard, mouse and controller.
- Damage numbers in the pixel font, eight new particle effects, and a camera that settles on the middle of small rooms.
- `--practice` for practising one boss, floor or weapon outside your save, and `PLAYTEST.md` for a one-hour play test.
- "Um leikinn" (F1 in the main menu): version, folders and licences.

### For development

- A content registry: creatures, weapons, runes, bosses, sounds and text are registered from packs in `solhvorf/content/packs/`.
- An honest bot (`--play`) that sees only what a player sees, used to measure balance; `tools/balance.py` checks target values after every wave.
- Fuzzing over many seeds, boss sieges, a memory-growth check and before-and-after scene images in the gate after each wave.
- The tests grew from about 2600 to about 5000, with counts fixed in one file, `tests/expected_counts.py`.

### Not in this version

- No Windows executable and no release archive.
- The numbers that steer difficulty in the base game are unchanged from version 2: they wait for play by people (`PLAYTEST.md`).

## 2.3 · 26 November 2026

The first wave of version 3, tagged on its own: creatures can no longer leave their room, the leak and the watchdog, and quick fixes to the look.

## 2.2 · 26 November 2026

- Fixed: Jólakötturinn could jump to a brazier outside the boss hall in its third phase and vanish from the fight.

## 2.1 · 26 November 2026

- Soft darkness: the line-of-sight mask has soft, rounded edges instead of 16 px blocks.

## 2.0 · 26 November 2026

The polish phase (`POLISH.md`), tag `v2`: animation for every creature, walls with a face and detailed floors, glow and particles for hits, kills, Dash and the flare, rooms that remember a fight, bosses as set pieces, folklore events with a choice, and a new look for every screen.

## 1.0 · 26 November 2026

The first complete game (`DESIGN.md`), tag `m9`: three floors, three bosses, four weapons, 18 runes, the baðstofa, 16 achievements, and all graphics and sound made in code.
