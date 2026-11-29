# Efni V34 · Varaboss: Djákninn á Myrká

Textar sem aðallotan skrifar; `coder` setur þá inn ORÐRÉTT og próf pakkans fellur á færslu sem vantar. Aðrir textar pakkans (kall Djáknans, ábendingarnar við klukkuna) eru orðréttir í pakkalýsingunni.

## Regluspjald (`card=(titill, lína)` í `reg.boss`)

| id | Titill | Lína |
|---|---|---|
| `djakni` | Djákninn á Myrká | Hringdu klukkunni meðan eldstæðið við hana logar. Þá fellur hann af baki og særist. |

Sniðið er það sama og hjá Bossunum sem eru til (`BOSS_LINES` í `solhvorf/content/packs/v10_guide.py`). Rúmist línan ekki á spjaldinu (`card_fits`): ekki stytta hana; segðu frá í skýrslunni með mældri breidd.

## Nafn

`ENEMY_NAMES["djakni"]` = `Djákninn á Myrká` (eins og pakkalýsingin segir). Nafnið á Boss-stikunni og borðar sem nota það mega mest vera 648 px breiðir í borðaletrinu; mældu.

## Línur Ömmu um Djáknann

Standa í `tools/v3/efni_V36.md` (`fall_djakni` og `killed_by:djakni`) og eru skráðar af V36.
