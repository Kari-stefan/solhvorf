"""Heiðarlegi botinn (v3 · V17, PLAN-V3.md kafli 6.3 og 8): vél sem spilar eins og leikmaður.

Leikurinn flytur þessa möppu ALDREI inn nema `--play` (`solhvorf/sim/play.py`), endurspilun
eða spilunarskrá (V27, V44) eða próf biðji um það. Ekkert hér breytir leiknum: botinn les
aðeins það sem sést á skjánum (`perception.snapshot`) og gefur aðeins inntak sem leikmaður
gæti gefið (`bot.Action.to_events`: lyklar úr `config.KEYS` og mús í 1280 × 720).

- `harness.py`  `Sim(seed, weapon, skill, ...)`: eitt run án teikningar (`Game.advance_logic`),
  invariants V06 í collect-ham, festa flokkuð, JSON-lína (`Sim.run()`).
- `perception.py`  `snapshot(run, skill)`: frosin mynd af því sem leikmaður sér.
- `bot.py`  `Bot(skill, weapon, rng)`: lögin fimm (lifa, berjast, lýsi, kanna, yfirlög),
  færnistigin `SKILLS` og vopnaprófílar.
- `policy.py`  yfirlögin: rúnaval, búð Huldukonu, atburðir, stafir og óþekkt yfirlög.
- `play.py`  rofinn `--play` (allir `--play`-rofar), ferli á run og `--play-report`.

Þessi eining flytur ekkert inn (hvorki pygame né leikinn): `play.main` setur dummy-rekla
SDL áður en pygame er flutt inn.
"""
