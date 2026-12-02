# SÓLHVÖRF · mannleg prófun (60 mínútur)

Allar tölur í leiknum hafa hingað til verið stilltar eftir botum. Þetta skjal er klukkustund af mældri spilun sem gerir þær tölur marktækar: þú spilar, svarar stuttum spurningum með tölu eða já/nei, og sendir svörin ásamt skránum sem leikurinn skrifar sjálfur.

Ekkert sem þú gerir hér snertir vistunina þína: `--practice` les hana (flíkur, vopn, stillingar) en skrifar aldrei í hana. Efst á skjánum stendur „Æfing · ekkert vistast“.

## Áður en þú byrjar

- Python 3.12 eða 3.13 og `pip install -r requirements.txt` (venjulegt `pygame`). Leikurinn keyrir líka á pygame-ce.
- Ræstu úr möppu verkefnisins. Á Windows: `.venv\Scripts\python -m solhvorf …`; annars `python -m solhvorf …`.
- Hafðu F3 í huga: það sýnir FPS (lota 5).
- Gott er að hugsa upphátt og skrifa strax; ekki laga svörin eftir á.

| Lota | Hvað | Tími | Skipun |
|---|---|---|---|
| 1 | Fyrsta run án leiðbeininga | 20 mín. | `python -m solhvorf --practice fresh` |
| 2 | Vopnin sjö | 15 mín. | `python -m solhvorf --practice floor=1,weapon=<id>` |
| 3 | Bossarnir fimm | 15 mín. | `python -m solhvorf --practice boss=<id>` |
| 4 | Hljóð | 5 mín. | venjulegt run |
| 5 | Vél og gluggi | 5 mín. | venjulegt run |

Auðkenni vopna: `atgeir`, `sax`, `slongva`, `stafur`, `rimmugygur`, `bogi`, `fotbitur`. Auðkenni Bossa: `natttroll`, `jolakottur`, `gryla`, `djakni`, `ormur`.

---

## Lota 1 · Fyrsta run án leiðbeininga (20 mín.)

`python -m solhvorf --practice fresh` byrjar á nýrri vistun í minni, eins og nýr leikmaður sér leikinn. Spilaðu eins mörg run og tíminn leyfir. Lestu ekkert um leikinn á meðan.

1. Eftir hve margar mínútur skildirðu hvað lýsið gerir (að það er bæði ljósið og það sem sérárásir kosta)? Svar: ___ mín.
2. Skildirðu að Skuggabaldur verður ekki veginn og hverfur þegar þú nærð í lýsi? Já / nei. Ef já: eftir hve mörg skipti? ___
3. Hvað drap þig í fyrsta runinu, og fannst þér það þér að kenna? Hvað: ___ · Mér að kenna: já / nei
4. Sást upphafsatriðið (fjórar myndir) og sagði það þér hvað á að gera? Já / nei
5. Vildirðu strax annað run? 1 (alls ekki) – 5 (strax): ___

## Lota 2 · Vopnin (15 mín., um tvær mínútur á vopn)

`python -m solhvorf --practice floor=1,weapon=<id>` fyrir hvert vopnanna sjö. Hreinsaðu eitt eða tvö bardagaherbergi með hverju.

| Vopn | Þyngd höggs 1–5 | Skildirðu sérárásina (hægri smellur)? já / nei | Gagnslaust? já / nei |
|---|---|---|---|
| Atgeir | | | |
| Sax | | | |
| Slöngva | | | |
| Galdrastafur | | | |
| Rimmugýgur | | | |
| Bogi | | | |
| Fótbítur | | | |

1. Hvaða vopn myndirðu velja í alvöru runi? ___
2. Er eitthvert vopn augljóslega best? Já / nei · Hvert: ___
3. Fótbítur ver á réttu augnabliki: tókst þér það? Já / nei · Í hve mörgum tilraunum af tíu: ___

## Lota 3 · Bossarnir (15 mín., hver þrisvar)

`python -m solhvorf --practice boss=<id>` setur þig beint í salinn með fullt líf og lýsi. Deyirðu byrjar sami bardagi aftur.

| Boss | Dauðar af eigin mistökum (af þremur) | Lengd: of stutt / hæfileg / of löng | Skildirðu regluna án þess að lesa spjaldið? já / nei |
|---|---|---|---|
| Nátttröllið (dagar uppi í ljósi) | | | |
| Jólakötturinn (sést aðeins í ljósi) | | | |
| Grýla (Myrkrið; eldstæðin fjögur) | | | |
| Djákninn á Myrká (klukkan) | | | |
| Lagarfljótsormurinn (skugginn undir ísnum) | | | |

1. Sjást augu Jólakattarins í myrkri? 1 (alls ekki) – 5 (alltaf): ___
2. Sjást rauðar viðvaranir í Myrkri Grýlu? 1–5: ___
3. Fannstu klukku Djáknans án leiðbeininga? Já / nei
4. Sást skuggi Ormsins undir ísnum þar sem ljós féll? 1–5: ___ · Sást höfuðið í vökinni? 1–5: ___
5. Stellingar Bossanna (hnefar á lofti, hnipur, stökk): sástu á líkamanum hvað var að koma, eða aðeins á rauðu viðvöruninni? Líkaminn / viðvörunin / hvort tveggja

## Lota 4 · Hljóð (5 mín., venjulegt run með heyrnartól)

1. Styrkur tónlistar miðað við brellur: 1 (of lág) – 3 (hæfileg) – 5 (of há): ___
2. Þreytir eitthvert hljóð eða lag? Já / nei · Hvað: ___
3. Heyrist högg sem hittir betur en sveifla sem missir? Já / nei
4. Heyrirðu úr hvaða átt óvinur býr sig til árásar (hljóðið færist til vinstri og hægri)? Já / nei
5. Heyrirðu Skuggabaldur nálgast áður en þú sérð hann? Já / nei

## Lota 5 · Vél og gluggi (5 mín.)

1. FPS með F3 í hörðum bardaga (lægsta tala sem þú sérð): ___
2. Virkar F11 (fullscreen) í miðjum bardaga, og til baka? Já / nei
3. Pásar leikurinn við Alt+Tab og heldur áfram þegar þú kemur aftur? Já / nei
4. Er myndin skörp (engir óskýrir pixlar) í glugga og í fullscreen? Já / nei
5. Ef þú átt stýripinna: tengdu hann og spilaðu eitt herbergi. Virkar hreyfing og miðun? Já / nei · Skipta takkamerkin á skjánum yfir í hnappa pinnans? Já / nei · Finnurðu titring við högg? Já / nei · Pásar leikurinn þegar þú tekur pinnann úr sambandi? Já / nei

---

## Ef tími er eftir: það sem aðeins manneskja getur metið

Þetta safnaðist úr öllum pökkum v3. Svaraðu því sem þú rekst á; allt hér er valfrjálst.

- **Texti.** Allur texti í v3 er skrifaður af gervigreind: línur Ömmu, regluspjöld, Sagnakverið (108 færslur), atburðir, eftirmálinn. Er málfarið rétt og þjóðtrúin rétt með farin? Merktu við færslur sem eru rangar eða stirðar. Listi yfir alla strengi: `build/release/textar.md` (búinn til með `python tools/export_texts.py`).
- **Baðstofan.** Segir Amma eitthvað sem á við þegar þú kemur heim? Finnurðu Sagnakverið, nestið og rokkinn án leiðbeininga? Er blaðran fyrir einhverju?
- **Nýju verurnar og Elite-afbrigðin.** Er Mývatns-Skotta sanngjörn (hún tæmir lampann)? Skiljast Finngálkn og Gáttaþefur af borðanum einum? Stoppa breiðar verur við mynni þröngra ganga?
- **Atburðir.** Eru Gráskinna (kostar hámarkslíf) og Nykurinn við tjörnina (flytur þig eða steypir þér í vatnið) val sem þú vilt taka?
- **Krossgötur og Skammdegi.** Eru kvaðirnar sanngjarnar? Er Skammdegi 1–3 áskorun sem þú vilt reyna?
- **Útlit.** Stellingar vera á fullum hraða (sést skref Stúfs? er ljósa brúnin of björt eða ósýnileg á hvítum verum?); merkið í aðalvalmyndinni; flökt í skuggabrún á göngu; spjaldið milli hæða (of langt?).
- **Venjulegt pygame.** Leikurinn var þróaður á pygame-ce og lagaður að venjulegu pygame án þess að hægt væri að keyra það á þróunarvélinni eftir bylgju 6. Keyrðu `python -m solhvorf --selfcheck` (segir hvort safnið er í notkun) og segðu frá öllu sem hegðar sér undarlega: hljóð sem þagnar, F11, valmyndir sem hökta.

## Skrár til að senda

Leikurinn skráir hvert run á þessari vél og sendir ekkert. Sendu með svörunum:

- þetta skjal útfyllt;
- spilunarskrána: `%APPDATA%\Solhvorf\logs\runs.jsonl`;
- endurspilanir: möppuna `%APPDATA%\Solhvorf\replays\` (mest 20 skrár; hver er eitt run sem má spila aftur skref fyrir skref);
- villuskýrslur, ef einhverjar: `%APPDATA%\Solhvorf\logs\crash-*.txt`.

Hafirðu sett `SOLHVORF_HOME` er mappan sú sem þú valdir í stað `%APPDATA%\Solhvorf`. Slökkt er á skráningunni í Stillingum („Skrá spilun“) eða með `SOLHVORF_NO_RECORD=1`.

## Hvað verður um svörin

- Spilunarskráin er borin saman við botinn (`python tools/playlog.py compare`), og færnistig botsins stillt þannig að „byrjandi“, „meðal“ og „góður“ spili eins og fólk.
- Tölur sem bíða mannlegrar spilunar eru þá ákveðnar: bruni lampans (`LAMP["drain_per_s"]`), lengd Boss-bardaga, líf Þorgeirsbola, væl Útburðar og tillögurnar sex um jafnvægi úr áfanga 2. Engin tala úr eldri útgáfu breytist fyrr en minnst fimm mannleg run eru í skránni.
- Textar sem þú merkir eru lagaðir.
