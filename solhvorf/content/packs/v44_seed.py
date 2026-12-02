"""V44 · Seed-innsláttur, endurspilun og spilunarskrá (PLAN-V3.md, V44): efni pakkans.

- Strengir (orðrétt úr pakkalýsingunni): `SEED_UI` (línurnar „Seed“ og „Síðasta seed“, „Enter:
  byrja run með þessu seed“, „Seed er tala frá 1 upp í 2147483647.“ og „endurspilun {name}“ í
  seed-línu lokaskjásins), `PROMPTS["seed"]` („[E] Seed“, eiginleiki baðstofunnar
  `hub_features/seed.py`) og `SETTINGS["record"]` („Skrá spilun“). `REPLAY_CLI`: skilaboð
  `--replay` (tæknileg; samin í V44, sjá skýrslu).
- `config.REPLAY`: snið og fjöldi endurspilunarskráa (`core/replay.py` les).
- `config.SETTINGS_ROWS_EXTRA["record"]`: rofinn „Skrá spilun“ (leið V19; `states/settings.py`
  breytist ekki). Flipinn er `RECORD_TAB` (sjá skýrslu V44: „almennt“ er fullt, níu línur).
- Vistun: `settings.record = True` (`reg.save_default`). Slökkt: hvorki endurspilun né lína í
  `runs.jsonl`.

Flytur hvorki inn pygame né annað úr leiknum (X17).
"""

SEED_UI = {
    "seed": "Seed",
    "last_seed": "Síðasta seed",
    "hint": "Enter: byrja run með þessu seed",
    "range": "Seed er tala frá 1 upp í 2147483647.",   # viðbót ritara
    "replay": "endurspilun {name}",                     # viðbót ritara (seed-lína lokaskjás)
}
PROMPTS_TEXT = {"seed": "[E] Seed"}
SETTINGS_TEXT = {"record": "Skrá spilun"}

# Skilaboð `--replay` (core/replay.py; tæknileg, prentuð á stdout)
REPLAY_CLI = {
    "file": "endurspilun: {name}",
    "bad": "endurspilun: skráin er skemmd eða ekki endurspilunarskrá ({why})",
    "version": "endurspilun: skráin er úr útgáfu {got}, leikurinn er {want}",
    "content": "endurspilun: efni leiksins er annað en þegar skráin var tekin upp "
               "(content_hash {got}, leikurinn {want})",
    "result": "result: {want} -> {got}",
    "sha": "events_sha1: {want} -> {got}",
    "steps": "skref: {n}",
    "until": "stöðvað eftir {n} skref (--until); events_sha1 hingað til: {sha}",
    "error": "villa í endurspilun: {exc}",
    "ok": "endurspilun: sama niðurstaða (0)",
    "mismatch": "endurspilun: VÍKUR FRÁ (2)",
    "missing": "endurspilun: skráin finnst ekki ({path})",
    "aborted": "endurspilun: glugganum lokað",
}

RECORD_KEY = "record"
RECORD_TAB = "leikur"
RECORD_ROW = {"tab": RECORD_TAB, "kind": "toggle", "label": SETTINGS_TEXT["record"]}

REPLAY = {
    "format": 1,            # snið skrárinnar (haus: "format")
    "keep": 20,             # mest þetta margar .replay-skrár; elstu eytt
    "dir": "replays",       # <user_dir()>/replays
    "suffix": ".replay",
    "seed_digits": 10,      # mest 10 tölustafir í seed-línunni
}


def register(reg):
    reg.strings("SEED_UI", dict(SEED_UI))
    reg.strings("PROMPTS", dict(PROMPTS_TEXT))
    reg.strings("SETTINGS", dict(SETTINGS_TEXT))
    reg.strings("REPLAY_CLI", dict(REPLAY_CLI))
    reg.config("REPLAY", dict(REPLAY))
    reg.config("SETTINGS_ROWS_EXTRA", {RECORD_KEY: dict(RECORD_ROW)})
    reg.save_default(("settings", RECORD_KEY), True)
