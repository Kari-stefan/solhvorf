# SÓLHVÖRF

*Lengsta nóttin.* Top-down action roguelike úr íslenskri þjóðtrú, skrifaður í Python 3.12+ og pygame-ce 2.5.8. Sunna gengur með lýsislampa niður í þrjár hæðir (Hraunhella, Íshella og Grýluhelli), sigrar Nátttröllið, Jólaköttinn og Grýlu og sækir sólina aftur. Lýsið er bæði ljósið og gjaldmiðill árásanna: það brennur stöðugt og myrkrið gerir óvinina hættulegri.

Öll grafík og öll hljóð eru búin til í kóða; engar mynda- eða hljóðskrár fylgja. Einu söfnin eru pygame-ce (leikurinn) og pytest (prófin).

`DESIGN.md` er hönnunarskjalið og sannleikurinn um leikinn. `PROGRESS.md` segir hvar smíðin stendur, hvaða ákvarðanir voru teknar og hvað þarf að prófa í höndunum.

## Uppsetning

Það þarf Python 3.12 eða nýrra.

```
python -m venv .venv
.venv\Scripts\python -m pip install -r requirements.txt -r requirements-dev.txt
```

Á macOS og Linux er Python í `.venv/bin/python`.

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

```
.venv\Scripts\python main.py --smoke 1800 --screenshot build/screens/smoke.png
.venv\Scripts\python main.py --benchmark --headless
```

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

Prófin (23 skrár í `tests/`, um tvær mínútur) nota engan glugga og ekkert hljóðkort og skrifa aldrei í `save/`. Hvert milestone í `DESIGN.md` (kafli 26) á sér „Done when“-viðmið; `PROGRESS.md` segir hvaða próf staðfestir hvert þeirra og hvað þarf að skoða í höndunum.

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
| `tests/` | pytest-prófin |
