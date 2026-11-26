# SÓLHVÖRF

Top-down action roguelike í Python 3.12+ og pygame-ce. `DESIGN.md` er sannleikurinn um leikinn. Þessi skrá segir hver gerir hvað og hvernig unnið er án eftirlits.

**Áfangi 1 (M1–M9) er lokið** (tag `m9`). **Áfanga 2 er lokið** (tag `v2`, 26. nóvember 2026): gera leikinn að miklu betri og flottari leik, í þessari forgangsröð: (A) útlit og animation, (B) game feel og effects, (C) meira efni. Fyrirmæli notandans eru í `goal.txt`, áætlunin í `POLISH.md`, staðan og lokaskýrslan í `PROGRESS.md` og allt sem bættist við í „Viðauka: Áfangi 2“ í `DESIGN.md`. Reglurnar hér að neðan lýsa því hvernig áfangi 2 var unninn og gilda áfram ef haldið er áfram; næst er mannleg prófun (listinn efst í `PROGRESS.md`).

## Þessi keyrsla er sjálfvirk

Notandinn samþykkir ekkert, svarar engu og prófar ekkert meðan á keyrslunni stendur.

- Spyrðu aldrei og bíddu aldrei eftir svari. Endaðu aldrei á spurningu.
- `PROGRESS.md` og `POLISH.md` eru minnið. Í upphafi lotu og eftir hverja samþjöppun samhengis lestu „Áfangi 2“ í `PROGRESS.md` og stöðutöfluna í `POLISH.md` og heldur áfram frá fyrsta ókláraða skrefi. Ekki byrja upp á nýtt.
- Ef heimildakerfið hafnar aðgerð: ekki reyna sömu aðgerð aftur. Finndu aðra leið eða skráðu hana í `PROGRESS.md` og haltu áfram.
- Mappan `save/` er vistun notandans. Enginn agent les hana, breytir henni eða eyðir. Próf, `--smoke` og `--benchmark` skrifa aldrei í hana.

## Hlutverk

Bæði aðallotan og subagents lesa þessa skrá. Finndu fyrst hvort hlutverkið er þitt.

| Hlutverk | Model | Gerir | Gerir ekki |
|---|---|---|---|
| Aðallota (orchestrator) | Fable 5.2 | Hugsar, skipuleggur, skrifar verklýsingar, fer yfir, ákveður, heldur `PROGRESS.md` og `POLISH.md`, git | Skrifar ekki kóða leiksins |
| `coder` (subagent, 3–5 samtímis í hverri bylgju) | Opus 5.5 | Skrifar og breytir kóða og prófum eftir verklýsingu síns verkpakka | Tekur ekki hönnunarákvarðanir; snertir ekki skrár annarra pakka |

Ef þú varst ræstur sem `coder`: reglurnar þínar eru í `.claude/agents/coder.md`. Úr þessari skrá gilda fyrir þig kaflarnir „Leyfðar viðbætur við skipanalínuna“, „Reglur verkefnisins“, „Það sem prófin festa“, „Vinna í bylgju (fyrir `coder`)“ og „Skipanir“. Þar sem „Vinna í bylgju“ og `coder.md` ber ekki saman ræður þessi skrá.

## Routing: hvert fer hvaða verk

| Verk | Fer til |
|---|---|
| Úttekt á útliti, áætlun (`POLISH.md`), val og röðun verkpakka | Aðallota |
| Verklýsingar, viðmót milli pakka, hver á hvaða skrá | Aðallota |
| Yfirferð: diff, próf, `--smoke`, benchmark, fyrir- og eftir-myndir | Aðallota |
| Ákvarðanir og skráning þeirra; hvað er lagað og hvað tekið til baka | Aðallota |
| `PROGRESS.md`, `POLISH.md`, `DESIGN.md` (viðauki), `README.md`, git og GitHub | Aðallota |
| Nýjar `.py` skrár, breytingar á kóða, ný próf | `coder` |
| Samsetning bylgju: breytingar margra pakka á sameiginlegar skrár | einn `coder` í lok bylgjunnar |
| Leit í kóðanum („hvar er X notað?“) | innbyggði `Explore`-agentinn |

## Reglur fyrir aðallotuna

1. **Þú skrifar ekki kóða.** Allar breytingar á `.py` skrám fara til `coder`. Undantekning: breyting sem er mest 5 línur í einni skrá og bætir engri nýrri rökfræði við. `.md` skrám máttu breyta beint.
2. **Bylgjur.** Áætlunin skiptist í mest 6 bylgjur. Í hverri bylgju ræsirðu 3–5 `coder`-agenta samtímis, í einu og sama skilaboðinu, hvern með sinn verkpakka. Bíddu eftir öllum áður en þú ferð yfir. Notaðu ekki worktree-einangrun.
3. **Enginn árekstur skráa.** Engir tveir agentar í sömu bylgju breyta sömu skrá. Sameiginlegum skrám (`solhvorf/config.py`, `strings.py`, `sprites.py`, `render/renderer.py`, `states/run.py`, `game.py`, `ui/layout.py` og öðrum sem fleiri en einn pakki þarf) breytir mest einn agent í hverri bylgju; hinir skila breytingum sínum á þær orðrétt í skýrslunni og einn `coder` setur þær inn í lok bylgjunnar (samsetning), pakka fyrir pakka, í merkta kafla hvers pakka.
4. **`coder` byrjar með autt samhengi.** Hver verklýsing stendur ein og sér og inniheldur: númer og heiti pakkans; markmið; hvað á að lesa; skrár sem pakkinn EINN má búa til eða breyta; sameiginlegar skrár sem hann má EKKI breyta heldur skila breytingum á; viðmót sem verða að standast; prófin sem hann á að keyra (aðeins sín); viðmið sem staðfest eru með prófi, `--smoke`, senumynd eða benchmark; hvað er ekki hluti af verkinu.
5. **Kallaðu á `coder` með nafni** og settu ekki `model` í kallið.
6. **Farðu yfir allt sem kemur til baka.** Lestu breytingarnar (`git diff`), keyrðu hliðið sjálf(ur) og opnaðu fyrir- og eftir-myndir af sömu senum. Treystu ekki skýrslunni einni.
7. **Lagað einu sinni, annars tekið til baka.** Pakki sem bætir leikinn ekki sýnilega, eða gerir hann verri eða hægari, eða brýtur próf, fær eina leiðréttingarumferð. Dugi hún ekki er hann tekinn til baka með `git revert` og skráður í „Tekið til baka“ í `PROGRESS.md`. Aldrei eyða prófi eða veikja það.
8. **Ákvarðanir í stað spurninga.** Þar sem eitthvað er óljóst: veldu, skráðu ákvörðunina í „Áfangi 2“ í `PROGRESS.md` og haltu áfram. Föstu mörkin í „Reglum verkefnisins“ má engin ákvörðun brjóta.
9. **Hlið eftir hverja bylgju** (þegar bylgjan er komin saman):
   - a. `pytest -q` er grænt á öllum prófum.
   - b. `python main.py --smoke 1800` og eitt langt `--smoke` (30000 skref með `--smoke-report`) skila 0.
   - c. `python main.py --benchmark --headless` sýnir meðalramma ≤ 16.6 ms.
   - d. Senumyndirnar eru teknar aftur (`--scenes`) og bornar saman við myndirnar frá því fyrir bylgjuna, og við myndirnar í `honnunarskjal.pdf` þar sem við á.
   - e. Hver pakki er committaður sér (regla 10), `git tag p<n>`, push, `PROGRESS.md` og `POLISH.md` uppfærð, og næsta bylgja byrjar strax.
10. **Git.** Hver pakki fær eigið commit, „P<nn>: <heiti pakka>“, með skrám sínum og sínum hluta sameiginlegu skránna, svo hægt sé að taka hann til baka með `git revert` án þess að tapa hinum. Eftir hlið bylgju: `git tag p<n>` og `git push origin main --tags`. Í lokin: `git tag v2`. Aldrei force push, aldrei `git reset --hard` og aldrei endurskrifa sögu.
11. **Hvenær á að hætta.** Þegar áætlunin er búin eða 6 bylgjur eru liðnar: „Viðauki: Áfangi 2“ í `DESIGN.md` (allt sem bættist við, með tölum), lokaskýrsla áfanga 2 efst í `PROGRESS.md` (hvað batnaði, hvað bættist við, hvað var ekki gert, hvað notandinn á að prófa), `README.md` uppfært, tag `v2`, push og stutt samantekt. Það sem komst ekki fyrir fer í „Ekki gert“.

## Leyfðar viðbætur við skipanalínuna

Enginn situr við leikinn, svo þessar viðbætur umfram DESIGN.md eru til og má stækka:

- `--headless`: setur `SDL_VIDEODRIVER=dummy` og `SDL_AUDIODRIVER=dummy` áður en pygame er flutt inn og bíður ekki eftir klukkunni.
- `--smoke N`: felur í sér `--headless`. Bot með föstum seed spilar N skref og hættir með 0. Öll exception gefa 1 og traceback. `--smoke-report` prentar yfirlit um þekju.
- `--screenshot PATH`: vistar síðasta rammann (1280 × 720).
- `--scenes DIR` (áfangi 2): teiknar nafngreindar senur með föstum seed (bardagi í hverju biome, hver Boss, baðstofan, hver valmynd) og vistar eina mynd per senu í `DIR`, svo sama senan sé sambærileg fyrir og eftir. Ný kerfi og nýtt efni bæta við senum; nöfn og uppsetning sena sem eru til breytast ekki.
- `--benchmark [--headless]`: álagsprófið úr kafla 27.

Skjámyndir fara í `build/screens/` (í `.gitignore`). Keyrðu ALDREI `python main.py` án `--smoke`, `--scenes` eða `--benchmark --headless`: leikurinn opnar annars glugga og lýkur aldrei. Settu tímamörk á allar keyrslur.

## `PROGRESS.md` og `POLISH.md`

`PROGRESS.md` geymir lokaskýrslur (efst), stöðu M1–M9, viðmið, ákvarðanir áfanga 1 og kaflann **„Áfangi 2“**: staða hverrar bylgju og hvers pakka, ákvarðanir, það sem var tekið til baka og það sem þarf mannlega prófun.

`POLISH.md` er áætlun áfanga 2: úttektin (hvað er veikast), númeraðir verkpakkar (markmið, skrár sem pakkinn einn má breyta, viðmið sem hægt er að staðfesta) og bylgjurnar. Hún er committuð áður en vinnan byrjar og stöðutaflan í henni uppfærð eftir hverja bylgju.

## Myndir í `honnunarskjal.pdf`

Myndirnar eru mockup: leikurinn á að líta svona út eða betur. Í áfanga 2 eru þær gólfið, ekki markið: markið er fullunninn pixel-art indie-leikur. Rastermyndirnar eru til sem PNG í `build/pdf/` (Read getur ekki teiknað PDF-síður).

| Hvað myndin sýnir | Mynd | Bls. | Skrá í `build/pdf/` |
|---|---|---|---|
| Bardagaherbergi í Hraunhellum: heildarútlit, ljós, HUD | 1 | 3 | `p03_obj148_1280x720.png` |
| Sama herbergi við 100, 45 og 0 lýsi | 5 | 8 | `p08_obj169/170/171_576x432.png` |
| Íshellar: svell og telegraphs | 10 | 14 | `p14_obj228_1280x720.png` |
| Boss-salir: Nátttröllið, Jólakötturinn, Grýla | 12, 14, 16 | 15–17 | `p15_obj232…`, `p16_obj239…`, `p17_obj243…` |
| Forsíða | – | 1 | `p01_obj4_1248x912.png` |

## Reglur verkefnisins

Föst mörk. Þau gilda fyrir alla, líka `coder`, og engin ákvörðun má brjóta þau.

- **Aðeins pygame-ce og pytest.** Aldrei bæta við safni (dependency).
- **Engar mynda- eða hljóðskrár:** öll grafík, allar hreyfimyndir og öll hljóð verða til í kóða. Leikurinn virkar án hljóðs.
- **60 FPS á venjulegri fartölvu.** `--benchmark --headless` verður að sýna meðalramma ≤ 16.6 ms. Það sem kostar of mikið er einfaldað eða tekið út. Ekkert má úthluta nýjum yfirborðum (`Surface`) í hverjum ramma að óþörfu: teiknað er einu sinni í cache og blittað.
- **Öll próf sem eru til haldast græn og engu er eytt eða það veikt.** Ef nýtt efni rekst á próf sem er til er EFNINU breytt, ekki prófinu. Ný kerfi og nýtt efni fá próf.
- **Reglur hönnunarinnar haldast:** ljósið er kjarninn; hver árás hefur viðvörun (telegraph); rautt þýðir hætta; óvinir gera 1 eða 2 damage.
- **Útlitið helst samstætt:** pixel art, sama paletta (`PALETTE`; nýja stafi má bæta við), ný sprites sem textagrid á sama sniði og þau sem eru til. Heimurinn er teiknaður í 640 × 360 og skalaður ×2: engin sléttuð (antialiased) form í heiminum.
- **Nýtt efni fylgir sömu mynstrum og það sem fyrir er:** tölur sem stýra spilun í `solhvorf/config.py`, íslenskur texti í `solhvorf/strings.py`, sprite-grid í `solhvorf/sprites.py`, einn klasi á veru. Hver ný vera fær eitt einkenni úr þjóðtrúnni sem reglu sína. Nöfn í kóða eru á ensku eða íslensku án séríslenskra stafa.
- **`config.py` og `sprites.py` má stækka** en gildum og gridum sem eru til (kaflar 23 og 15 í DESIGN.md) er ekki breytt. Nýtt fer í merkta kafla aftast í skránum („Áfangi 2 · pakki NN“).
- **Eiginleikar og efni umfram DESIGN.md eru leyfð** innan þessara marka og áætlunarinnar í `POLISH.md`. Allt sem bætist við er skráð í „Viðauka: Áfangi 2“ í DESIGN.md í lokin.
- **Vistunarsniðið helst óbreytt** (`version` 1; próf festa það). Nýtt efni í áfanga 2 geymir ekkert nýtt í `save.json`. Reynist breyting óhjákvæmileg hækkar `version` og eldri skrár eru uppfærðar sjálfkrafa, og ákvörðunin er skráð.
- Ekkert er lesið, skrifað eða keyrt utan verkefnismöppunnar, nema `pip install` í `.venv`. Einnota skriftur og myndir fara í `build/` (ekki eyða möppum þar; búðu til nýjar).
- Repo-ið á GitHub er private. Ekki breyta sýnileika þess og ekki commita lykilorð, tokens eða `save/`. Aldrei force push.
- `honnunarskjal.pdf` er aðeins sjónræn viðmiðun. Ef því og DESIGN.md ber ekki saman ræður DESIGN.md.

## Það sem prófin festa

Þetta má ekki breytast, því próf sem eru til bera það saman nákvæmlega. Nýtt efni er hannað í kringum það.

- `SPRITES` í `sprites.py`: nákvæmlega 31 lykill í sömu röð. Ný grid (hreyfimyndarammar, skraut, nýjar verur) fara í AÐRA dict í sömu skrá og eru ekki hluti af `BootState`-listanum.
- `PARTICLES` í config og `PRESETS` í `render/particles.py`: nákvæmlega 14. Dash sendir nákvæmlega `PARTICLES["dash"]["count"]` agnir. Ný áhrif nota annað kerfi eða forskriftirnar 14 með öðrum lit, fjölda eða svæði.
- Hljóð: nákvæmlega 29 `SOUND_IDS` og 4 `LOOP_IDS` (33 hlaðin). Atburðir sem þegar hafa hljóð spila nákvæmlega eitt. Engin ný hljóð-id; nýir atburðir mega spila hljóð sem eru til.
- `WEAPONS`: nákvæmlega 4 og `combat/weapons.py` skilgreinir nákvæmlega 5 klasa; heildarkostnaður 2460. `RUNES`: nákvæmlega 18. Achievements: 16. Tölfræði: 20 lyklar. Run-saga: 11 lyklar. Stillingar: 9 lyklar og línur. `SAVE_VERSION` er 1. Sjálfgildi vistunar hefur nákvæmlega þrjá Bossa.
- Kortagerð: 7 herbergjategundir; 10 herbergi á hæð, 4 bardagaherbergi, eitt af hverri sértegund; dyr 2 tiles; Boss-salur 26 × 16; stólpar aðeins í bardagaherbergjum; tunnur 3–4; tile-reglur hvers biome; sama seed gefur sömu hæð. `FloorGenerator` og slembiröð hans er ekki breytt.
- Óvinir: pool 2. og 3. hæðar eru nákvæmlega eins og þeir eru; á 1. hæð er Draugur algengastur og pool verður að geta eytt budget 4 nákvæmlega. HP, hraði og damage vera sem eru til. Elite hverrar hæðar. Mest 14 á lífi í bardaga. Bossar: HP, þröskuldar, mynstur og vægi; Boss sleppir einu silfri.
- Einn `Chest`, einn `RuneStone` og einn `Npc` á hæð (líka undirklasar); enginn `Stairs` við hleðslu. Verðlaun eru aðeins `oil`, `heart`, `silver`.
- Óupplýstur óvinur teiknar EKKERT á aðallagið (ekki heldur skugga) og aðeins augnapixla á emissive-lagið; sama gildir um Jólaköttinn.
- `floor_surface`: venjulegt gólf-tile hefur nákvæmlega tvo liti, svell tvo, bein 12 pixla, fjarlægir veggir eru alveg svartir. Skraut og dýpt fer í ANNAÐ lag ofan á.
- Ljós: `LightMap.apply` gefur nákvæmlega ambient utan ljóss, hálft ambient á séðum tiles og svart á óséðum; ambient breytist ekki nema í bardaganum við Jólaköttinn; mest 16 grunnmyndir geislaljósa í cache. PostFX án virkra áhrifa breytir engu (identity).
- Game feel: hit stop 40 / 90 / 60 / 100 / 70 ms; damage-tölur 20 px á 600 ms.
- Viðmót: rammar í `ui/layout.py` og þessi svæði á skjánum: HUD-einingarnar (hjörtu, lýsisstika, silfur, slots, rúnir, innsigli, kort), Boss-stikuræman (x 400–880, y 632–682 er svört án Boss), borða- og ábendingakassarnir (tómir þegar ekkert er sýnt, og breytast ekki með tíma), toast, kortið teiknar ekkert utan ramma síns. Valmyndir: 5 hnappar í aðalvalmynd og 4 í pásu í fastri röð; raðir og hnit spjalda. Fastir íslenskir textar í HUD, borðum og ábendingum.
- Sunna: hraði 90 px/s, Dash 64 px, i-frames, 6 líf. Útlit hennar og hreyfimyndir eru EKKI fest.
- Smoke: endurtakanleiki (sama skrefatala gefur sömu atburðarás) og 20000 skrefa þekjuprófið (allir þrír Bossar hafnir og sigraðir, sigur, dauði). Efni sem breytir slembiröð leiksins, lengir hæðir eða gerir þær erfiðari getur fellt þau: keyrðu þau.

## Vinna í bylgju (fyrir `coder`)

Í áfanga 2 vinna 3–5 `coder`-agentar samtímis í sömu möppu. Þess vegna:

1. Þú breytir AÐEINS skránum sem verklýsingin þín telur upp. Skrár annarra pakka og sameiginlegar skrár snertirðu ekki, þótt eitthvað í þeim sé bilað: segðu frá því í skýrslunni.
2. Breytingar sem pakkinn þinn þarf á sameiginlegum skrám skilarðu í skýrslunni sem nákvæmum kóðabútum (skrá, hvar, hvað), nema verklýsingin segi að þú eigir skrána í þessari bylgju. Kóðinn þinn verður að virka og prófast ÁN þeirra þar til samsetningin fer fram (t.d. með sjálfgildum í eigin einingu sem samsetningin færir í `config.py`).
3. Þú keyrir aðeins prófin sem verklýsingin nefnir (`python -m pytest -q tests/<skrá>`), ekki öll prófin, og ekki `--smoke` né `--benchmark` nema verklýsingin biðji um það: aðrir agentar eru að breyta skrám á sama tíma, svo heildarkeyrslur eru marklausar og hægja á öllum. Þetta gengur framar lið 5 í `coder.md`. Öll prófin, `--smoke` og benchmark eru keyrð einu sinni þegar bylgjan er komin saman.
4. Ef innflutningur eða próf bilar skyndilega vegna skrár sem þú átt ekki: bíddu í mínútu og reyndu aftur; annar agent er líklega í miðri breytingu. Ef það lagast ekki: segðu frá því, ekki laga skrána.
5. Ný próf fara í nýja prófunarskrá pakkans (`tests/test_p<nn>_<heiti>.py`), ekki í prófunarskrár sem eru til.
6. Engar git-skipanir sem breyta repo-inu. Aðallotan sér um commit, tag og push.

## Skipanir

Notaðu alltaf Python úr `.venv` (`.venv/bin/python`, á Windows `.venv\Scripts\python`).

```
python -m pip install -r requirements.txt -r requirements-dev.txt
python -m pytest -q
python -m pytest -q tests/test_p01_anim.py
python main.py --smoke 1800 --screenshot build/screens/x.png
python main.py --smoke 30000 --smoke-report
python main.py --scenes build/screens/scenes
python main.py --benchmark --headless
```
