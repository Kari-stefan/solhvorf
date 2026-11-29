# Efni V29 · Sex nýjar verur og óvættaval

Textar sem aðallotan skrifar; `coder` setur þá inn ORÐRÉTT og próf pakkans fellur á færslu sem vantar.

## Regluspjöld (`card=(titill, lína)` í `reg.enemy`)

Sniðið er það sama og hjá verunum sem eru til (`solhvorf/content/packs/v10_guide.py`): hvað veran gerir, svo hvað leikmaðurinn gerir við því.

| id | Titill | Lína |
|---|---|---|
| `afturganga` | Afturganga | Hún rís aftur í myrkri. Felldu hana í ljósi eldstæðis eða Blossa. |
| `hverafugl` | Hverafugl | Hann kemur upp úr glóandi sprungum og spýr. Sláðu meðan hann er uppi. |
| `svipur` | Svipur | Hann hverfur og birtist við hlið þér með höggi. Sláðu meðan hann sést. |
| `skeljaskrimsli` | Skeljaskrímsli | Skelin ver það að framan. Komdu aftan að því eða vankaðu það með Blossa. |
| `bjugnakraekir` | Bjúgnakrækir | Hann hangir í rjáfrinu og lætur sig falla. Forðastu skuggann og sláðu svo. |
| `skyrgamur` | Skyrgámur | Hann kastar skyri sem hægir á þér. Stattu ekki í pollinum. |

Rúmist lína ekki á spjaldinu (`card_fits`, V10): ekki stytta hana sjálfur; segðu frá í skýrslunni með mældri breidd.

## Nöfn (`strings.ENEMY_NAMES`)

Afturganga, Hverafugl, Svipur, Skeljaskrímsli, Bjúgnakrækir, Skyrgámur.

## Borði óvættavalsins

- Snið borðans: `Á kreiki: {nöfn}` (nöfn veranna utan einkennisverunnar, `, ` á milli og ` og ` á undan þeirri síðustu). Fullur listinn stendur í pásu: `Á kreiki í nótt: {nöfn}` (ákvörðun eftir skil V29: 720 px borði lá ofan á lýsistölunni).
- Borðinn má ekki vera breiðari en 648 px í borðaletrinu (annars liggur hann ofan á lýsistölunni). Sé hann breiðari: taktu nöfn aftan af listanum þar til `Á kreiki: {nöfn} o.fl.` rúmast (þá `, ` á milli allra nafna og ekkert ` og `). Minnst eitt nafn er alltaf sýnt.
- Nýopnuð vera hæðarinnar (forgangur V21) stendur fremst í listanum, svo hún detti aldrei út við styttingu.
