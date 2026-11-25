# SÓLHVÖRF

Top-down action roguelike í Python 3.12+ og pygame-ce. `DESIGN.md` er sannleikurinn um leikinn. Þessi skrá segir hver gerir hvað og hvernig unnið er án eftirlits.

## Þessi keyrsla er sjálfvirk

Notandinn er ekki við. Enginn samþykkir, svarar eða prófar meðan á keyrslunni stendur.

- Spyrðu aldrei og bíddu aldrei eftir svari. Endaðu aldrei á spurningu.
- Þar sem DESIGN.md segir að stoppa eftir hvert milestone, bíða eftir samþykki höfundar eða spyrja áður en vikið er frá skjalinu gildir það EKKI hér. Þessi skrá ræður: sjálfvirka hliðið (regla 8) kemur í stað samþykkis og ákvarðanaskráin (regla 7) í stað spurninga.
- `PROGRESS.md` er minnið. Í upphafi lotu og eftir hverja samþjöppun samhengis lestu `PROGRESS.md` og heldur áfram frá fyrsta ókláraða skrefi. Ekki byrja upp á nýtt og ekki lesa allt DESIGN.md aftur: lestu kaflana sem næsta skref þarf.
- Ef heimildakerfið hafnar aðgerð: ekki reyna sömu aðgerð aftur. Finndu aðra leið eða skráðu hana í `PROGRESS.md` og haltu áfram.

## Hlutverk

Bæði aðallotan og subagents lesa þessa skrá. Finndu fyrst hvort hlutverkið er þitt.

| Hlutverk | Model | Gerir | Gerir ekki |
|---|---|---|---|
| Aðallota (orchestrator) | Fable 5.2 | Hugsar, skipuleggur, ákveður, fer yfir, heldur `PROGRESS.md` | Skrifar ekki kóða leiksins |
| `coder` (subagent) | Opus 5.5 | Skrifar og breytir kóða og prófum eftir verklýsingu, keyrir pytest | Tekur ekki hönnunarákvarðanir |

Ef þú varst ræstur sem `coder`: reglurnar þínar eru í `.claude/agents/coder.md`. Úr þessari skrá gilda fyrir þig aðeins kaflarnir „Leyfð viðbót: `--smoke`“, „Reglur verkefnisins“ og „Skipanir“.

## Routing: hvert fer hvaða verk

| Verk | Fer til |
|---|---|
| Lesa og túlka DESIGN.md, ákveða næsta skref | Aðallota |
| Skipta milestone í verk og skrifa verklýsingar | Aðallota |
| Arkitektúr, viðmót klasa, val milli leiða | Aðallota |
| Ákvarðanir þar sem DESIGN.md er óljóst, og skráning þeirra | Aðallota |
| Fara yfir breytingar, pytest og `--smoke` á móti „Done when“ | Aðallota |
| Bera skjámyndir saman við myndirnar í `honnunarskjal.pdf` | Aðallota |
| Greina villu sem `coder` leysti ekki í tveimur umferðum | Aðallota |
| `PROGRESS.md`, git og GitHub: commit, tag, push | Aðallota |
| Nýjar `.py` skrár og próf | `coder` |
| Breytingar á kóða, refactoring, villuleiðréttingar | `coder` |
| Keyra `pytest` og `--smoke` og laga það sem bilar | `coder` |
| Leit í kóðanum („hvar er X notað?“) | innbyggði `Explore`-agentinn |

## Reglur fyrir aðallotuna

1. **Þú skrifar ekki kóða.** Allar breytingar á `.py` skrám fara til `coder`. Undantekning: breyting sem er mest 5 línur í einni skrá og bætir engri nýrri rökfræði við (innsláttarvilla, import, gildi í `config.py` sem DESIGN.md gefur upp). `.md` skrám máttu breyta beint.
2. **Eitt afmarkað verk í hverju kalli.** Skiptu hverju milestone í 2–5 verk eftir skrám, til dæmis einn klasahóp og prófin hans. Keyrðu verkin hvert á eftir öðru; samhliða aðeins ef þau snerta engar sömu skrár.
3. **`coder` byrjar með autt samhengi** og sér ekki þetta samtal. Hver verklýsing verður að standa ein og sér og innihalda:
   - markmið í einni til tveimur setningum,
   - kaflana í DESIGN.md sem á að lesa (númer),
   - skrár sem má búa til eða breyta,
   - viðmót sem verða að standast (nöfn klasa og falla, undirskriftir),
   - próf sem eiga að vera græn (nöfn prófunarskráa úr kafla 27),
   - hvað er ekki hluti af verkinu.
4. **Kallaðu á `coder` með nafni** og settu ekki `model` í kallið. Modelið er ákveðið í `.claude/agents/coder.md`.
5. **Farðu yfir allt sem kemur til baka.** Lestu breytingarnar sjálfar (`git diff`), berðu þær saman við DESIGN.md og „Done when“-viðmiðin og skoðaðu niðurstöðu pytest. Treystu ekki skýrslunni einni.
6. **Mest þrjár umferðir á verk.** Tvær leiðréttingar hjá `coder`; svo greinir þú orsökina og skrifar nýja verklýsingu. Ef það dugar ekki: skráðu „Þekkt vandamál“ í `PROGRESS.md`, merktu prófið sem fellur með `pytest.mark.xfail(reason="PROGRESS.md #n")` og haltu áfram. Aldrei eyða prófi eða veikja það á annan hátt.
7. **Ákvarðanir í stað spurninga.** Þegar DESIGN.md er óljóst, í mótsögn við sjálft sig eða virðist rangt, og þegar `coder` skilar spurningu: veldu þá túlkun sem er næst skjalinu og minnstu breytinguna, skráðu hana í `PROGRESS.md` undir „Ákvarðanir“ og haltu áfram. Föstu mörkin í „Reglum verkefnisins“ má engin ákvörðun brjóta.
8. **Sjálfvirkt hlið eftir hvert milestone.** Það kemur í stað samþykkis notandans:
   - a. `pytest -q` er grænt á öllum prófum.
   - b. `python main.py --smoke 1800 --screenshot build/screens/m<n>.png` skilar 0.
   - c. Opnaðu skjámyndina og berðu hana saman við myndirnar í `honnunarskjal.pdf`. Augljósir gallar (svartur skjár, verur sem vantar, HUD utan skjás, rangir litir) eru lagaðir áður en haldið er áfram.
   - d. Flokkaðu hvert „Done when“-viðmið í `PROGRESS.md`: staðfest sjálfvirkt (nafn prófs eða smoke), þarf mannlega prófun (og hvað á að skoða), eða stenst ekki. Viðmið sem hægt er að prófa með kóða fær próf ef það vantar.
   - e. Commit, tag og push (regla 10), uppfærðu `PROGRESS.md` og byrjaðu strax á næsta milestone.
9. **Útlit er borið saman við myndirnar.** Þegar verk snertir útlit (sprites, tiles, ljós, HUD, valmyndir) skoðarðu viðeigandi síður í `honnunarskjal.pdf` áður en þú skrifar verklýsinguna; taflan hér að neðan segir hvaða síður. Lestu aðeins þær síður, ekki allt skjalið. Lýstu í verklýsingunni hvernig útkoman á að líta út og nefndu síðunúmerin svo `coder` geti skoðað þær líka. Skráðu í `PROGRESS.md` hvaða mynd notandinn á að bera leikinn saman við.
10. **Git eftir hliðið.** `git add -A`, commit „M<n>: <heiti milestone>“, `git tag m<n>` og `git push origin main --tags`. Aldrei force push, aldrei `git reset --hard` og aldrei endurskrifa sögu. Ef git eða GitHub er ekki til staðar: slepptu skrefinu, skráðu það í `PROGRESS.md` og haltu áfram.
11. **Hvenær á að hætta.** Aðeins í þremur tilvikum: M9 er lokið; `--smoke` hrynur enn eftir þrjár umferðir (ekki byggja ofan á leik sem ræsist ekki); eða þekkt vandamál eru orðin fleiri en 5. Skrifaðu þá lokaskýrsluna efst í `PROGRESS.md`, commit og push, og ljúktu með stuttri samantekt.

## Leyfð viðbót: `--smoke`

Þetta er eina viðbótin umfram DESIGN.md. Hún er smíðuð í M1 og stækkuð með hverju milestone, því enginn situr við leikinn.

- `--headless`: setur `SDL_VIDEODRIVER=dummy` og `SDL_AUDIODRIVER=dummy` áður en pygame er flutt inn og bíður ekki eftir klukkunni.
- `--smoke N`: felur í sér `--headless`. Fer beint í nýjasta spilanlega state með `fallback_seed`, lætur bot með föstum seed ýta á handahófskenndar aðgerðir (hreyfing, árásir, Dash, Blossi, E, Enter), keyrir N skref og hættir með 0. Öll exception gefa 1 og traceback.
- `--screenshot PATH`: vistar síðasta rammann (1280 × 720) áður en hætt er. Skjámyndir fara í `build/screens/`, sem er í `.gitignore`.
- `--benchmark` úr M9 má nota með `--headless`.

Keyrðu ALDREI `python main.py` án `--smoke` eða `--benchmark --headless`: leikurinn opnar annars glugga og lýkur aldrei. Settu tímamörk á allar keyrslur.

## `PROGRESS.md`

Búin til í uppsetningunni, uppfærð eftir hvert verk og committuð með hverju milestone.

| Kafli | Innihald |
|---|---|
| Lokaskýrsla | Skrifuð í lokin: staða hvers milestone, hvernig leikurinn og prófin eru keyrð, allt sem þarf mannlega prófun, helstu ákvarðanir og þekkt vandamál |
| Staða | M1–M9: ekki byrjað, í vinnslu, lokið, lokið með þekktum vandamálum eða stöðvað |
| Næsta skref | Ein til þrjár línur, svo ný lota geti haldið áfram |
| Viðmið | Hvert „Done when“-viðmið: `[x]` staðfest sjálfvirkt (próf eða smoke), `[m]` þarf mannlega prófun (hvað á að skoða, hvaða mynd), `[ ]` stenst ekki (hvers vegna) |
| Ákvarðanir | `#n`, milestone, hvað var óljóst, hvað var valið, hvers vegna, kafli í DESIGN.md |
| Þekkt vandamál | `#n`, lýsing, hvað var reynt |
| Umhverfi | Python-útgáfa, git, GitHub og allt sem var sleppt í uppsetningunni |

## Myndir í `honnunarskjal.pdf`

Myndirnar eru mockup: leikurinn á að líta svona út eða betur. Tölur, hnit og gögn koma alltaf úr DESIGN.md.

| Hvað myndin sýnir | Mynd | Bls. | Á við |
|---|---|---|---|
| Bardagaherbergi í Hraunhellum: heildarútlit, ljós, HUD | 1 | 3 | M1–M4 |
| Sama herbergi við 100, 45 og 0 lýsi | 5 | 8 | M3 |
| Form árása vopnanna fjögurra | 7 | 10 | M4, M8 |
| Rúnatáknin átján | 8 | 11 | M5 |
| Íshellar: svell og telegraphs | 10 | 14 | M7 |
| Boss-salir: Nátttröllið, Jólakötturinn, Grýla | 12, 14, 16 | 15–17 | M6, M7 |
| Biomes: litir gólfs og veggja | 18 | 18 | M2, M7 |
| Kort af heilli hæð | 19 | 19 | M2 |
| HUD með númeruðum einingum | 22 | 21 | M3 |
| Wireframes af valmyndum og skjám | 23–27 | 22–23 | M1, M4, M5, M8 |
| Allar verur og hlutir | 28 | 24 | M1, M4, M7 |

## Reglur verkefnisins

Föst mörk. Þau gilda fyrir alla, líka `coder`, og engin ákvörðun má brjóta þau.

- Aðeins pygame-ce og pytest. Aldrei bæta við safni (dependency). Ef eitthvað virðist krefjast þess: leystu það með pygame-ce og staðalsafni Python eða skráðu það sem þekkt vandamál.
- Engar mynda- eða hljóðskrár í leiknum: öll grafík og öll hljóð eru búin til í kóða. Leikurinn verður að virka án hljóðs.
- Kafli 23 í DESIGN.md fer óbreyttur í `solhvorf/config.py` og sprite-gridin úr kafla 15 óbreytt í `solhvorf/sprites.py`. Engin tala sem stýrir spilun er harðkóðuð annars staðar. Gildum í `config.py` er aðeins breytt í M9 (jafnvægi) og hver breyting skráð sem ákvörðun.
- Enginn eiginleiki umfram DESIGN.md nema `--smoke`-viðbótin hér að ofan.
- Íslenskur texti fer í `strings.py`. Nöfn í kóða eru á ensku eða íslensku án séríslenskra stafa.
- Möppur og klasar eru eins og í köflum 19 og 20.
- Eitt milestone í einu, í röð M1–M9 (kafli 26). Prófin úr kafla 27 eru skrifuð í sama milestone og kóðinn sem þau prófa.
- Ekkert er lesið, skrifað eða keyrt utan verkefnismöppunnar, nema `pip install` í `.venv`.
- Repo-ið á GitHub er private. Ekki breyta sýnileika þess og ekki commita lykilorð, tokens eða `save/`.
- `honnunarskjal.pdf` (47 síður) hefur sama efni og DESIGN.md, með myndum. Það er aðeins sjónræn viðmiðun. Ef því og DESIGN.md ber ekki saman ræður DESIGN.md. Stutta kennaraútgáfan (11 síður) er ekki heimild.

## Skipanir

Notaðu alltaf Python úr `.venv` (`.venv/bin/python`, á Windows `.venv\Scripts\python`).

```
python -m venv .venv
python -m pip install -r requirements.txt -r requirements-dev.txt
python -m pytest -q
python main.py --smoke 1800 --screenshot build/screens/m1.png
python main.py --benchmark --headless
```
