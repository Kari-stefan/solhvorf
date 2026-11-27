"""Efnispakkar v3 (V03; PLAN-V3.md kafli 4): hver eining hér skráir efni eins pakka.

Reglurnar:

- Eitt skráarnafn per pakka: `v<nn>_<heiti>.py` (t.d. `v10_regluspjold.py`). Nöfn sem
  byrja á „_“ eru ekki hlaðin.
- Eitt fall: `register(reg)`, sem `content.load_all()` kallar á einu sinni, í
  stafrófsröð eininganna. `reg` er `content.Registry`: `reg.enemy`, `reg.weapon`,
  `reg.rune`, `reg.boss`, `reg.achievement`, `reg.sound`, `reg.strings`,
  `reg.sprites`, `reg.config` og `reg.save_default`. Tvítekið auðkenni eða lykill
  kastar `ValueError`; efni sem er til í leiknum er ekki flutt hingað.
- Pakki flytur aðeins inn `solhvorf.config`, `solhvorf.strings`, `solhvorf.sprites`,
  `solhvorf.entities.*`, `solhvorf.combat.*`, `solhvorf.runes.*`, `solhvorf.render.*`,
  `solhvorf.audio.synth`, `pygame` og staðalsafnið. ALDREI `solhvorf.game`,
  `solhvorf.meta.*` né `solhvorf.states.*`: þær reikna afleidda fasta við innflutning
  og verða að sjá allt skráð efni (`tests/test_v03_content.py` les innflutninginn).
- Ekkert gerist við innflutning einingarinnar annað en skilgreiningar: öll skráning fer
  fram í `register(reg)`.
"""
