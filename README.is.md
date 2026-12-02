# SÓLHVÖRF

*Lengsta nóttin.* Top-down action roguelike úr íslenskri þjóðtrú, skrifaður í Python með pygame.

Það eru vetrarsólhvörf. Sunna gengur með lýsislampa niður þrjár hæðir af hellum, því sólin kom ekki aftur. Það sem lampinn lýsir ekki sér hún ekki, en það sem býr í myrkrinu sér hana.

Allt sem sést og heyrist verður til í kóða. Í repo-inu eru engar myndaskrár og engar hljóðskrár: sprites eru textagrid, og hljóð og tónlist eru smíðuð við ræsingu. Einu söfnin eru pygame (leikurinn) og pytest (prófin).

Þetta er útgáfa 3.0.0. [`README.md`](README.md) er þessi skrá á ensku.

## Uppsetning

Það þarf Python 3.12 eða 3.13 og venjulegt pygame 2.6.1.

```
python -m venv .venv
.venv\Scripts\python -m pip install -r requirements.txt
```

Á macOS og Linux er Python í `.venv/bin/python`.

pygame 2.6.1 hefur engar tilbúnar wheel-skrár fyrir Python 3.14. Á 3.14 er pygame-ce 2.5.8 sett upp í staðinn (`pip install pygame-ce==2.5.8`); leikurinn keyrir óbreyttur á hvoru sem er. Settu ekki bæði upp í sama umhverfi: þau fara í sömu `pygame`-möppuna og skrifa yfir hvort annað.

## Keyrsla

```
.venv\Scripts\python main.py
```

`python -m solhvorf` gerir það sama, og eftir `pip install .` heitir skipunin `solhvorf`.

Leikurinn opnar 1280 × 720 glugga (F11 skiptir í fullan skjá). „Byrja“ í aðalvalmyndinni fer í baðstofuna, heimilið milli runa; dyrnar efst hefja run. F1 í aðalvalmyndinni sýnir útgáfuna, hvar vistunin er og leyfi þriðju aðila.

### Stýring

Hverri aðgerð má breyta, fyrir lyklaborð, mús og stýripinna, undir Stillingar → Stýring. Þetta eru sjálfgildin:

<!-- keys -->
| Aðgerð | Lyklaborð og mús | Stýripinni |
|---|---|---|
| Upp | W / Upp | ↑ / LS ↑ (valmynd) |
| Niður | S / Niður | ↓ / LS ↓ (valmynd) |
| Vinstri | A / Vinstri | ← / LS ← (valmynd) |
| Hægri | D / Hægri | → / LS → (valmynd) |
| Árás | Vinstri smellur | RT |
| Sérárás | Hægri smellur | LT / Y |
| Dash | Bil | A / LB |
| Blossi | Q | B / RB |
| Nota | E | X |
| Kort | Tab | Back |
| Pása | Esc | Start / B (valmynd) |
| Staðfesta | Enter / Bil | A (valmynd) |
| Fyrri flipi | Q | LB (valmynd) |
| Næsti flipi | E | RB (valmynd) |
| Velja spjald 1 | 1 | – |
| Velja spjald 2 | 2 | – |
| Velja spjald 3 | 3 | – |
| Velja spjald 4 | 4 | – |
| Aftur út í nóttina | R | – |
| Um leikinn | F1 | – |
| Fullscreen | F11 | – |
| Hljóð af | M | – |
<!-- /keys -->

Með stýripinna er gengið með vinstri pinna og miðað með þeim hægri; „(valmynd)“ merkir hnappa sem gilda aðeins í valmyndum.

## Það sem er í leiknum

- **Ljósið er kjarninn.** Lampinn brennir lýsi. Óupplýstur óvinur er aðeins augu; logandi eldstæði, Blossinn og lýsi sem þú finnur halda myrkrinu frá. Þegar lýsið klárast kemur Skugginn.
- **Þrjár hæðir, búnar til úr seed:** Hraunhellar, Íshellar og Grýluhellir. Á hverri hæð eru tíu herbergi: fjórir bardagar, og kaupmaður, rúnasteinn, kista og önnur sérherbergi.
- **Fimm Bossar.** Nátttröllið, Jólakötturinn og Grýla loka hæðunum þremur; Djákninn á Myrká og Lagarfljótsormurinn geta komið í stað tveggja þeirra fyrstu þegar þú hefur sigrað þá upprunalegu.
- **Sjö vopn, 36 rúnir, sex galdrastafir.** Hver árás óvinar hefur viðvörun áður en hún lendir, rautt þýðir alltaf hætta, og óvinir gera 1 eða 2 damage.
- **Yfir 25 verur úr þjóðsögunum**, hver byggð á einu einkenni úr sögu sinni, með regluspjaldi í fyrsta sinn sem þú mætir henni og færslu í Sagnakverinu (108 færslur til að safna).
- **Baðstofan:** Amma selur flíkur (varanlegt forskot), býður nesti fyrir næsta run og segir sitt um hvernig það síðasta fór; þar eru líka vopnakistan, kertin (seed-innsláttur), rokkurinn (ullarlitir á Sunnu) og Sagnakverið.
- **Skammdegi:** 13 erfiðleikastig ofan á grunnleikinn, opnuð eitt í einu með sigri.
- **34 afrek, tíu atburðir úr þjóðtrú með vali, upphafsatriði og endir** sem breytist með því sem þú hefur gert.
- **Stýripinni** með titringi og takkaheitum sem fylgja tækinu sem þú snertir síðast.

`DESIGN.md` er hönnunarskjalið og sannleikurinn um leikinn; viðaukarnir aftast í því telja upp allt sem bættist við eftir fyrstu útgáfu, með tölum.

## Vistun, skrár og endurspilun

Leikurinn geymir gögnin sín í notendamöppu, sama hvaðan hann er ræstur:

| Kerfi | Mappa |
|---|---|
| Windows | `%APPDATA%\Solhvorf` |
| macOS | `~/Library/Application Support/Solhvorf` |
| Linux | `~/.local/share/solhvorf` (eða `$XDG_DATA_HOME/solhvorf`) |

- `save.json`: framvinda, stillingar og tölfræði. Skráin er skrifuð í heilu lagi, og skemmd skrá er lögð til hliðar en ekki eytt.
- `logs/runs.jsonl`: ein lína á hvert run (vopn, tími, hvað felldi þig). `logs/crash-*.txt`: skýrsla ef leikurinn hrynur.
- `replays/`: hvert run er tekið upp í litla skrá með inntakinu og spilast nákvæmlega eins aftur. Slökkt er á því undir Stillingar → Leikur → „Skrá spilun“.

Umhverfisbreytan `SOLHVORF_HOME` velur aðra möppu. Ekkert er sent neitt.

## Skipanalínan

| Rofi | Hvað hann gerir |
|---|---|
| `--practice SPEC` | Æfing utan vistunar: `boss=gryla`, `floor=2`, `weapon=bogi`, `runes=…`, `seed=…`, `fresh`. Ekkert vistast |
| `--replay SKRÁ` | Spilar upptekið run aftur (`--headless` sannreynir það án glugga) |
| `--skammdegi N` | Byrjar run á Skammdegisstigi N |
| `--selfcheck` | Athugar uppsetninguna án þess að opna glugga og prentar stutta skýrslu |
| `--smoke N` | Án glugga: bot spilar N skref með föstum seed og hættir með 0, eða 1 og traceback |
| `--play` | Án glugga: heiðarlegur bot (sér aðeins það sem leikmaður sér) spilar heil run og segir frá úrslitum |
| `--scenes DIR` | Teiknar nafngreindar senur með föstum seed í `DIR`, eina mynd á senu |
| `--benchmark --headless` | Álagspróf: 150 óvinir, 100 skot og 1500 agnir í 10 s; fellur yfir 16.6 ms á ramma. `--audio` bætir við mixer og tónlist |
| `--audio-dump DIR` | Skrifar hvert hljóð og hvert lag í WAV-skrár með mælingum |

```
.venv\Scripts\python main.py --practice boss=gryla
.venv\Scripts\python main.py --selfcheck
.venv\Scripts\python main.py --smoke 1800 --screenshot build/screens/smoke.png
```

[`PLAYTEST.md`](PLAYTEST.md) er klukkutíma prófun í fimm lotum, með spurningunum sem tölurnar í leiknum bíða enn eftir.

## Próf

```
.venv\Scripts\python -m pip install -r requirements-dev.txt
.venv\Scripts\python tools/run_tests.py --jobs 3
```

Um 5000 próf, um 20 mínútur með þremur ferlum; `--fast` sleppir löngu hermunum. Prófin snerta aldrei vistunina þína: þau keyra með `SOLHVORF_HOME` inni í `build/`.

## Skipulag

| Slóð | Hvað það er |
|---|---|
| `main.py` | Ræsir leikinn og les rofana |
| `solhvorf/config.py` | Öll föst gildi leiksins (kafli 23 í `DESIGN.md`) |
| `solhvorf/sprites.py` | Sprite-grid (kafli 15) |
| `solhvorf/strings.py` | Allur íslenskur texti grunnleiksins |
| `solhvorf/core/` | Leikjalykkjan í kring: state-stafli, inntak og stýripinni, atburðir, myndavél, slóðir vistunar, villuskrá, endurspilun |
| `solhvorf/states/` | Skjáirnir: hleðsla, aðalvalmynd, baðstofa, run, pása, rúnaval, búð, lokaskjáir, stillingar, afrek, tölfræði, Sagnakver |
| `solhvorf/world/` | Kortagerð, sjónlína, leiðarval, óvinabylgjur, val Bossa, Skammdegi |
| `solhvorf/entities/` | Sunna, lampinn, óvinir, Bossar, skot, hlutir |
| `solhvorf/combat/` | Árekstrar, damage, vopn |
| `solhvorf/runes/` | Rúnirnar og rúnastjórinn |
| `solhvorf/render/` | Sprites, teikning, ljós, agnir, skjááhrif, skipti milli skjáa |
| `solhvorf/ui/` | HUD, kort, pixel-letur, hnappar, sleðar, rammar |
| `solhvorf/audio/` | Hljóðgervill, uppskriftir hljóða, tónlist, hljóðstjórn |
| `solhvorf/meta/` | Vistun, flíkur og vopn, afrek, tölfræði, opnanir, saga |
| `solhvorf/addons/` | Viðbætur: sjálfstæðar einingar sem leikurinn finnur sjálfur (áhrif, bjarmi og loft, ummerki, skraut hæða, atriði Bossa, atburðir) |
| `solhvorf/content/` | Efnisskráin og pakkar hennar: verur, vopn, rúnir, Bossar, hljóð og textar útgáfu 3 |
| `solhvorf/hub_features/` | Það sem bættist við í baðstofunni: kertin, glugginn, rokkurinn, nestið, Sagnakverið |
| `solhvorf/sim/` | Heiðarlegi botinn og mælingar hans (`--play`) |
| `solhvorf/scenes/` | Nafngreindar senur fyrir `--scenes` |
| `tests/` | Prófin; `tests/expected_counts.py` er eini staðurinn þar sem fjöldi er festur |
| `tools/` | Prófakeyrsla, jafnvægismælingar, fuzz og mæliskriftur |
| `DESIGN.md` | Hönnunarskjalið |
| `PROGRESS.md` | Hvernig leikurinn var smíðaður: staða, mælingar og ákvarðanir |
| `PLAN-V3.md` | Áætlun útgáfu 3 |
| `POLISH.md` | Saga útgáfu 2 |
| `CHANGELOG.md` | Hvað breyttist í hverri útgáfu |
| `honnunarskjal.pdf` | Sjónræna fyrirmyndin sem útlitið byrjaði á |
| `SOLHVORF-honnunarskjal.pdf` | Ellefu síðna lýsing á leiknum eins og hann var í útgáfu 2 |

## Leyfi

Leikurinn notar pygame (LGPL 2.1) og, gegnum það, SDL (zlib). [`THIRD-PARTY-NOTICES.txt`](THIRD-PARTY-NOTICES.txt) telur upp söfnin og heimildir þjóðsagnanna. Ekkert leyfi hefur enn verið valið fyrir kóða leiksins sjálfs.
