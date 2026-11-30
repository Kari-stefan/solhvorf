# SÓLHVÖRF

*Lengsta nóttin.* Top-down action roguelike úr íslenskri þjóðtrú, skrifaður í Python 3.12+ og pygame 2.6.1 (keyrir líka óbreyttur á pygame-ce 2.5.8). Sunna gengur með lýsislampa niður í þrjár hæðir (Hraunhella, Íshella og Grýluhelli), sigrar Nátttröllið, Jólaköttinn og Grýlu og sækir sólina aftur. Lýsið er bæði ljósið og gjaldmiðill árásanna: það brennur stöðugt og myrkrið gerir óvinina hættulegri.

Öll grafík og öll hljóð eru búin til í kóða; engar mynda- eða hljóðskrár fylgja. Einu söfnin eru pygame (leikurinn) og pytest (prófin).

`DESIGN.md` er hönnunarskjalið og sannleikurinn um leikinn; „Viðauki: Áfangi 2“ aftast í því lýsir öllu sem bættist við eftir fyrstu útgáfu. `PROGRESS.md` segir hvar smíðin stendur, hvaða ákvarðanir voru teknar og hvað þarf að prófa í höndunum. `POLISH.md` er áætlun og úttekt áfanga 2.

## Uppsetning

Það þarf Python 3.12 eða 3.13 og venjulegt `pygame` (2.6.1). pygame 2.6.1 hefur engar tilbúnar wheel-skrár fyrir Python 3.14, svo þar reynir `pip install pygame` að þýða úr frumkóða og fellur. Á Windows með fleiri en eina útgáfu Python: `py -3.13 -m venv .venv`.

```
python -m venv .venv
.venv\Scripts\python -m pip install -r requirements.txt -r requirements-dev.txt
```

Á macOS og Linux er Python í `.venv/bin/python`.

Var pygame-ce sett upp í `.venv` áður: fjarlægðu það fyrst (`.venv\Scripts\python -m pip uninstall -y pygame-ce`), því bæði söfnin setja upp sömu `pygame`-möppuna og skrifa yfir hvort annað. Leikurinn keyrir á hvoru tveggja; `--selfcheck` segir hvort er í notkun.

## Keyrsla

```
.venv\Scripts\python main.py
```

Leikurinn opnar 1280 × 720 glugga: hleðsluskjá, svo aðalvalmynd. „Byrja“ fer í baðstofuna, þar sem Amma selur flíkur (varanlegt forskot) og vopnakistan geymir vopnin fjögur. Dyrnar efst í baðstofunni liggja út í nóttina: þar hefst runið. Run tekur 15–20 mínútur og er ekki vistað í miðjum klíðum; silfrið sem þú safnar leggst inn þegar því lýkur.

| Rofi | Hvað hann gerir |
|---|---|
| `--smoke N` | Sjálfvirk keyrsla án glugga: bot spilar N skref og hættir með 0 (1 og traceback ef villa kemur upp) |
| `--smoke-report` | Með `--smoke`: prentar yfirlit (run, dauðsföll, sigrar, Bossar, hljóð, achievements) |
| `--screenshot PATH` | Vistar síðasta rammann (1280 × 720) |
| `--benchmark` | Álagspróf: 150 óvinir, 100 skot og 1500 agnir í 10 s; skilar 1 ef meðalrammi fer yfir 16.6 ms |
| `--headless` | Enginn gluggi og bíður ekki eftir klukkunni (með `--benchmark`) |
| `--scenes DIR` | Teiknar nafngreindar senur með föstum seed (valmyndir, bardagar, Bossar, nýtt efni) í `DIR`, með yfirlitsblöðum og ræmum; `--scene NAFN` velur stakar senur |
| `--scenes-compare A B UT` | Fyrir- og eftir-myndir af sömu senum hlið við hlið og listi yfir þær sem breyttust |
| `--no-addons`, `--addons A,B` | Slekkur á viðbótum áfanga 2 (eða velur stakar), til samanburðar og bilanaleitar |

```
.venv\Scripts\python main.py --smoke 1800 --screenshot build/screens/smoke.png
.venv\Scripts\python main.py --benchmark --headless
.venv\Scripts\python main.py --scenes build/screens/scenes/nu
```

## Það sem bættist við í áfanga 2

- **Útlit og hreyfing:** verur ganga, svífa, hnipra sig í aðdraganda og stökkva fram; hæðirnar hafa veggi með framhlið, hellugólf, skraut og sérkenni hvers herbergis; ljósið hefur bjarma, snjór fellur í Íshellum og glóð stígur úr hrauninu; aðalvalmyndin lifir og baðstofan er heimili með eldi, Ömmu sem prjónar og ketti.
- **Tilfinning:** högg, dráp, Dash og Blossi sjást (neistar, ryk, höggbylgjur); herbergi muna bardaga (sviðablettir, bein, spor í snjó); myndavélin horfir fram í miðunarátt; HUD bregst við (hjarta brotnar, stikur sýna hvað tapaðist).
- **Bossar sem atriði:** Nátttröllið dagar uppi í ljósgeisla og molnar; Jólakötturinn er augu og slóð í myrkrinu; Myrkur Grýlu skríður inn og sólin brýst út þegar hún fellur; sigurskjárinn er sólarupprás yfir bænum.
- **Meira að uppgötva:** atburðir úr þjóðtrú með vali (Álfasteinn, Haugaeldur, Krummi, Dvergasteinn, Draugaljós), fundir (Fylgja sem bendir á það sem leynist í myrkrinu, Óskasteinn), nýjar verur (Útburður, Sending, Haugbúi, Gluggagægir, Þorgeirsboli), bragur bardagaherbergja (Hrunhætta, Skafrenningur, Glóðagos) og galdrastafir úr Rauðskinnu (sex stafir með eina reglu hver).

Reglur hönnunarinnar haldast: ljósið er kjarninn, hver árás hefur viðvörun, rautt þýðir hætta og óvinir gera 1 eða 2 damage. Vopnin eru áfram fjögur og rúnirnar átján.

## Hönnunarskjal fyrir kennara

`SOLHVORF-honnunarskjal.pdf` (A4, 12 síður) lýsir leiknum eins og hann er: hugmynd og hönnunarstoðir, ljóskerfið, vopn og rúnir, allar verur og Bossar, kortagerð, útlit og hljóð, arkitektúr og hvernig leikurinn var smíðaður og prófaður. Skjalið er búið til af einu forriti, úr texta í `tools/teacher_doc/texti.md`, alvöru skjámyndum (`--scenes`, `--smoke`) og tölum sem forritið les úr `config.py` og kóðanum:

```
.venv\Scripts\python tools/build_teacher_doc.py            # um 10 s með skyndiminni
.venv\Scripts\python tools/build_teacher_doc.py --fresh    # allar skjámyndir og mælingar upp á nýtt
```

Forritið notar aðeins staðalsafn Python og pygame-ce og prentar PDF-ið með Chrome eða Edge í headless-ham. Smíðin fellur ef texti flæðir út af síðu, ef tala er slegin inn í textann í stað þess að vera lesin úr leiknum, eða ef mynd vantar. Skýrsla smíðinnar og mynd af hverri síðu lenda í `build/teacher_doc/`.

## Takkar

| Takki | Aðgerð |
|---|---|
| W A S D | Hreyfa |
| Mús | Miða |
| Vinstri músarhnappur | Árás |
| Hægri músarhnappur | Sérárás vopnsins (kostar lýsi) |
| Bil | Dash (ósæranleg augnablik) |
| Q | Blossi: vankar óvini í kring (25 lýsi) |
| E | Nota: lýsistunna, eldstæði (10 lýsi), kista, rúnasteinn, búð, stigi, dyr |
| Tab | Stórt kort meðan haldið er |
| Esc | Pása (kort og rúnir); lokar spjöldum og valmyndum |
| 1 / 2 / 3 | Velja rún í rúnavali |
| W / S, Enter, A / D | Valmyndir: velja, staðfesta, breyta sleða eða rofa |
| F11 | Fullscreen |
| M | Hljóð af og á |
| F3 | FPS, rammatími, fjöldi vera og seed |

Debug-takkarnir F5–F10 (sleppa herbergi, sýna hæðina, lýsi ±10, 150 draugar, rúnaval, Boss-salur) virka aðeins ef `DEBUG = True` í `solhvorf/config.py`.

## Vistun

Leikurinn vistar í `save/save.json` (silfur, flíkur, vopn, stillingar, achievements, tölfræði og síðustu 20 runs). Mappan er ekki í git. Eyddu henni til að byrja upp á nýtt. Skemmd skrá stöðvar ekki leikinn: hún er endurnefnd í `save.corrupt.json` og byrjað er með sjálfgildum.

Leikurinn virkar án hljóðs: ef hljóðkortið svarar ekki heldur hann áfram þögull.

## Prófanir

```
.venv\Scripts\python -m pytest -q
```

Prófin (um 2200 í `tests/`, um átta mínútur) nota engan glugga og ekkert hljóðkort og skrifa aldrei í `save/`. Stakur hópur: `.venv\Scripts\python -m pytest -q tests/test_p16_events.py`. Hvert milestone í `DESIGN.md` (kafli 26) á sér „Done when“-viðmið; `PROGRESS.md` segir hvaða próf staðfestir hvert þeirra og hvað þarf að skoða í höndunum.

## Skipulag

| Mappa eða skrá | Innihald |
|---|---|
| `main.py` | Ræsir leikinn og les rofana |
| `solhvorf/config.py` | Öll föst gildi leiksins (kafli 23 í `DESIGN.md`) |
| `solhvorf/sprites.py` | Sprite-grid (kafli 15) |
| `solhvorf/strings.py` | Allur íslenskur texti |
| `solhvorf/core/` | Leikjalykkjan í kring: state-stafli, inntak, atburðir, myndavél, pool |
| `solhvorf/states/` | Skjáirnir: hleðsla, aðalvalmynd, baðstofa, run, pása, rúnaval, búð, lokaskjáir, stillingar, achievements, tölfræði |
| `solhvorf/world/` | Kortagerð, sjónlína, leiðarval, óvinabylgjur |
| `solhvorf/entities/` | Sunna, lampinn, óvinir, Bossar, skot, hlutir |
| `solhvorf/combat/` | Árekstrar, damage, vopn |
| `solhvorf/runes/` | Rúnirnar átján |
| `solhvorf/render/` | Sprites, teikning, ljós, agnir, skjááhrif |
| `solhvorf/ui/` | HUD, kort, hnappar, sleðar, rammar |
| `solhvorf/audio/` | Hljóðgervill, uppskriftir hljóða, hljóðstjórn |
| `solhvorf/meta/` | Vistun, flíkur og vopn, achievements, tölfræði |
| `solhvorf/addons/` | Viðbætur áfanga 2: sjálfstæðar einingar sem leikurinn finnur sjálfur (áhrif, bjarmi og loft, ummerki, skraut hæða, atriði Bossa, atburðir, fylgja, bragur herbergja, galdrastafir) |
| `solhvorf/scenes/` | Nafngreindar senur fyrir `--scenes` |
| `tools/` | `build_teacher_doc.py` og einingar þess: hönnunarskjalið fyrir kennara |
| `tests/` | pytest-prófin |
