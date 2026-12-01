# Efni V35 · Varaboss: Lagarfljótsormurinn

Textar sem aðallotan skrifar; `coder` setur þá inn ORÐRÉTT og próf pakkans fellur á færslu sem vantar. Aðrir textar pakkans (borði innkomunnar) eru orðréttir í pakkalýsingunni.

## Regluspjald (`card=(titill, lína)` í `reg.boss`)

| id | Titill | Lína |
|---|---|---|
| `ormur` | Lagarfljótsormurinn | Hann syndir undir ísnum og sést aðeins þar sem ljós fellur. Sláðu höfuðið þegar það kemur upp. |

Sniðið er það sama og hjá Bossunum sem eru til (`BOSS_LINES` í `solhvorf/content/packs/v10_guide.py`, og `djakni` í `v34_djakni.py`). Rúmist línan ekki á spjaldinu (`card_fits`): ekki stytta hana; segðu frá í skýrslunni með mældri breidd.

## Nafn

`ENEMY_NAMES["ormur"]` = `Lagarfljótsormurinn` (eins og pakkalýsingin segir). Nafnið á Boss-stikunni („LAGARFLJÓTSORMURINN · 3. fasi“) og borðar sem nota það mega mest vera 648 px breiðir í borðaletrinu; mældu og segðu frá tölunni. Sé stikutextinn breiðari en 648 px: ekki stytta nafnið; segðu frá, aðallotan ákveður.

## Línur Ömmu (`reg.strings("AMMA_LINES", {...})`, snið V36: `fall_<boss>` er ein lína, `killed_by:<id>` tvær til skiptis)

| Lykill | Lína 1 | Lína 2 |
|---|---|---|
| `fall_ormur` | Ormurinn liggur aftur bundinn við botninn. Fljótið er kyrrt í nótt. | – |
| `killed_by:ormur` | Ormurinn syndir undir ísnum. Þú sérð skuggann af honum aðeins þar sem ljós fellur. | Kveiktu eldana fjóra við Fljótið. Þá sérðu hvar höfuðið kemur upp. |

Línurnar verða að rúmast í blöðru Ömmu (mest 3 línur á 280 px texta í letri V13, `tests/test_v36_amma.py::test_every_line_fits_bubble` nær yfir þær sjálfkrafa). Rúmist lína ekki: ekki breyta henni; segðu frá með mældri breidd og línufjölda.

## Ábending í salnum

Engin ný ábending: reglan stendur á regluspjaldinu, og viðvaranir Ormsins eru rauðar eins og allar aðrar.
