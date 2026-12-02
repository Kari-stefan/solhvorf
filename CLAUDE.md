# SÓLHVÖRF

Top-down action roguelike í Python 3.12+ og pygame (venjulegt `pygame` 2.6.1; kóðinn keyrir líka á pygame-ce 2.5.8, X27). `DESIGN.md` er sannleikurinn um leikinn. Þessi skrá segir hver gerir hvað og hvernig unnið er án eftirlits.

**Áföngum 1 og 2 er lokið** (tög `m9` og `v2`, síðan `v2.1` og `v2.2`; `POLISH.md` er saga áfanga 2). **v3 er lokið** (tag `v3`, útgáfa 3.0.0, 2. desember 2026) eftir `PLAN-V3.md`: 50 pakkar (V01–V50) í 11 bylgjum (0–10) og áföngum A „Traustur“ (0–4, `v3-alpha`), B „Djúpur“ (5–7, `v3-beta`) og C „Fágaður“ (8–10, `v3`). Keyrslan var sjálfvirk og án stoppa frá bylgju 0 til 10, enginn `.exe` og ekkert afhent (svör notanda, 10. kafli `PLAN-V3.md`). Sagan er í kaflanum „## v3 (í gangi)“ í `PROGRESS.md` og lokaskýrslan efst í sömu skrá.

**Sjálfvirku keyrslunni lauk með bylgju 10.** Kaflinn „Þessi keyrsla er sjálfvirk“ og reglur aðallotunnar hér að neðan lýsa því hvernig hún var unnin; fyrirmælin um að spyrja aldrei og stoppa aldrei giltu meðan hún stóð. Ný vinna bíður fyrirmæla notandans. Föstu mörkin („Reglur verkefnisins“), „Álag á tölvuna“, friðhelgi vistunar notandans og „Það sem prófin festa“ gilda áfram.

## Þessi keyrsla er sjálfvirk

Notandinn samþykkir ekkert, svarar engu og prófar ekkert meðan á keyrslunni stendur.

- Spyrðu aldrei og bíddu aldrei eftir svari. Endaðu aldrei á spurningu.
- Í upphafi lotu og eftir hverja samþjöppun samhengis lestu „## v3 (í gangi)“ í `PROGRESS.md` (tafla: pakki, bylgja, staða, commit, tag) og heldur áfram frá fyrsta ókláraða pakka. Ekki byrja upp á nýtt. `PLAN-V3.md` er áætlun, ekki staða, og breytist aðeins við ákvörðun sem er skráð í „v3“.
- Lotan endar aðeins þegar bylgja 10 er búin (regla 11).
- Ef heimildakerfið hafnar aðgerð: ekki reyna sömu aðgerð aftur. Finndu aðra leið eða skráðu hana í `PROGRESS.md` og haltu áfram.
- Mappan `save/` er vistun notandans. Enginn agent les hana, breytir henni eða eyðir. Próf, `--smoke` og `--benchmark` skrifa aldrei í hana. Notendamappan (`%APPDATA%\Solhvorf`, eða sú sem notandinn setur með `SOLHVORF_HOME`) er LÍKA vistun notandans: enginn agent skrifar í hana né les `save.json` þar, en aðallotan má LESA `logs/runs.jsonl`, `logs/crash-*.txt` og `replays/`. Aðeins leikurinn afritar `save/save.json` þangað, einu sinni, þegar notandinn ræsir hann í glugga (V08); `save/` er aldrei færð né breytt.

## Álag á tölvuna

Tölva notandans ofhitnaði 29. nóvember 2026 og slökkti á sér í miðri bylgju 5. Orð hans: „Dont make the agents and all of that use too much computer resources and overheat my pc“. Þetta gengur framar hraða keyrslunnar og gildir fyrir alla, líka `coder`:

- **Mest 3 þung Python-ferli samtímis í heild** (próf, `--smoke`, `--play`, `--benchmark`, tól). Tölvan hefur 16 þræði; þetta er um fimmtungur.
- Aðallotan: mest 3 `coder` samtímis; hliðið keyrir í einni röð, aldrei meðan `coder`-agentar eru að keyra próf, og aldrei tvö hlið í einu. `tools/run_tests.py --jobs 3`, `tools/fuzz.py --jobs 3`, `tools/balance.py … --jobs 3`: sjálfgildi tólanna (6, allir kjarnar, kjarnar − 2) eru of há og alltaf er gefið `--jobs`.
- `coder`: eitt Python-ferli í einu, í forgrunni, með tímamörkum. Engar bakgrunnskeyrslur og ekkert samhliða. Prófin sín keyrir hann þegar verkið er tilbúið, ekki eftir hverja smábreytingu. Ný tól sem keyra mörg ferli fá sjálfgefið `--jobs 2`, aldrei `os.cpu_count()`.
- Stórar mælingar sem eru ekki í hliðinu (stóra taflan í V27, 100 seeds á reit) eru keyrðar með `--jobs 3` eða minnkaðar; standist tíminn ekki eru þær skráðar sem „Ekki gert“ frekar en að hækka álagið.

## Hlutverk

Bæði aðallotan og subagents lesa þessa skrá. Finndu fyrst hvort hlutverkið er þitt.

| Hlutverk | Model | Gerir | Gerir ekki |
|---|---|---|---|
| Aðallota (orchestrator) | Fable 5.2 | Hugsar, skipuleggur, skrifar verklýsingar, fer yfir, ákveður, heldur `PROGRESS.md` og `POLISH.md`, git | Skrifar ekki kóða leiksins |
| `coder` (subagent, mest 3 samtímis) | Opus 5.5 | Skrifar og breytir kóða og prófum eftir verklýsingu síns verkpakka | Tekur ekki hönnunarákvarðanir; snertir ekki skrár annarra pakka |

Ef þú varst ræstur sem `coder`: reglurnar þínar eru í `.claude/agents/coder.md`. Úr þessari skrá gilda fyrir þig kaflarnir „Leyfðar viðbætur við skipanalínuna“, „Reglur verkefnisins“, „Það sem prófin festa“, „Vinna í bylgju (fyrir `coder`)“ og „Skipanir“. Þar sem „Vinna í bylgju“ og `coder.md` ber ekki saman ræður þessi skrá.

## Routing: hvert fer hvaða verk

| Verk | Fer til |
|---|---|
| Úttekt, áætlun (`PLAN-V3.md`), val og röðun verkpakka | Aðallota |
| Verklýsingar, viðmót milli pakka, hver á hvaða skrá | Aðallota |
| Textar sem `coder` skrifar ekki (`tools/v3/efni_V<nn>.md`); gildi í `tests/expected_counts.py` | Aðallota |
| Yfirferð: diff, próf, `--smoke`, benchmark, fyrir- og eftir-myndir | Aðallota |
| Ákvarðanir og skráning þeirra; hvað er lagað og hvað tekið til baka | Aðallota |
| `PROGRESS.md`, `PLAN-V3.md` (skráðar ákvarðanir), `DESIGN.md` (viðauki), `README.md`, git og GitHub | Aðallota |
| Nýjar `.py` skrár, breytingar á kóða, ný próf | `coder` |
| Samsetning bylgju: breytingar margra pakka á sameiginlegar skrár | einn `coder` í lok bylgjunnar |
| Leit í kóðanum („hvar er X notað?“) | innbyggði `Explore`-agentinn |

## Reglur fyrir aðallotuna

1. **Þú skrifar ekki kóða.** Allar breytingar á `.py` skrám fara til `coder`. Undantekningar: breyting sem er mest 5 línur í einni skrá og bætir engri nýrri rökfræði við; og gildi (ekki rökfræði) í talnaskránni `tests/expected_counts.py`, án línumarka (regla 10). `.md` skrám máttu breyta beint.
2. **Bylgjur.** Áætlunin hefur 11 bylgjur (0–10, 5. kafli `PLAN-V3.md`). Í hverri bylgju ræsirðu mest 3 `coder`-agenta samtímis (kaflinn „Álag á tölvuna“), í einu og sama skilaboðinu, hvern með sinn verkpakka; bylgja með 4–5 pökkum fer í tveimur hollum (3 + rest), og seinna hollið byrjar þegar það fyrra hefur skilað. Bíddu eftir öllum áður en þú ferð yfir. Notaðu ekki worktree-einangrun.
3. **Enginn árekstur skráa.** Engir tveir agentar í sömu bylgju breyta sömu skrá. Sameiginlegum skrám (`solhvorf/config.py`, `strings.py`, `sprites.py`, `render/renderer.py`, `states/run.py`, `game.py`, `ui/layout.py` og öðrum sem fleiri en einn pakki þarf) breytir aðeins eigandinn í bylgjunni (eigenda- og kóðabútatöflurnar í 5. kafla `PLAN-V3.md`); hinir skila breytingum sínum orðrétt í skýrslunni. Eigandinn setur aðeins inn búta sem pakkalýsingin skilgreinir orðrétt; alla aðra setur einn `coder` inn í lok bylgjunnar (samsetning), pakka fyrir pakka, í merkta kafla (`# ── V<nn> ──`). Frá bylgju 2 skráir pakki gögn (verur, vopn, rúnir, Bossa, afrek, hljóð, strengi, sprites, config, vistunarlykla) aðeins gegnum efnisskrána (V03), í `solhvorf/content/packs/v<nn>_<heiti>.py`.
4. **`coder` byrjar með autt samhengi.** Hver verklýsing er skrifuð upp úr pakkalýsingunni (6. kafli `PLAN-V3.md`), stendur ein og sér og inniheldur: númer og heiti pakkans; markmið; hvað á að lesa; skrár sem pakkinn EINN má búa til eða breyta; sameiginlegar skrár sem hann má EKKI breyta heldur skila breytingum á; viðmót sem verða að standast; prófin sem hann á að keyra (aðeins sín) og próf sem breyta væntu gildi; viðmið sem staðfest eru með prófi, `--smoke`, senumynd eða benchmark; hvað er ekki hluti af verkinu. Texta sem `coder` skrifar ekki (nótur, línur Ömmu, regluspjöld, Sagnakver, atburðir) skrifar aðallotan í `tools/v3/efni_V<nn>.md` og committar fyrst.
5. **Kallaðu á `coder` með nafni** og settu ekki `model` í kallið.
6. **Farðu yfir allt sem kemur til baka.** Lestu breytingarnar (`git diff`), keyrðu hliðið sjálf(ur) og opnaðu fyrir- og eftir-myndir af sömu senum. Treystu ekki skýrslunni einni.
7. **Lagað einu sinni, annars tekið til baka.** Pakki sem bætir leikinn ekki sýnilega, eða gerir hann verri eða hægari, eða brýtur próf, fær eina leiðréttingarumferð. Dugi hún ekki er hann tekinn til baka með `git revert` (ásamt talnaskrár-commiti sínu) og skráður í „Tekið til baka“ í `PROGRESS.md`. Aldrei eyða prófi eða veikja það. Pakki á listanum „aldrei skorið“ (9. kafli `PLAN-V3.md`) fær tvær umferðir og er ekki tekinn til baka; fallið er skráð og verður viðvörun í síðari hliðum. Fall prófs sem er til, invariant-brot og festa verða þó aldrei viðvörun: aðallotan sendir þá fleiri leiðréttingarumferðir (eða tekur út þann hluta pakkans sem veldur fallinu) þar til hliðið stenst, og heldur svo áfram. Notandinn bað um að keyrslan stoppaði aldrei. Falli `--play` AÐEINS á fjölda sigra eftir endurkeyrslu og leiðréttingu er það mæling, ekki revert. Skurður fer eftir 9. kafla.
8. **Ákvarðanir í stað spurninga.** Þar sem eitthvað er óljóst: veldu, skráðu ákvörðunina í „v3 (í gangi)“ í `PROGRESS.md` og haltu áfram. Föstu mörkin í „Reglum verkefnisins“ má engin ákvörðun brjóta.
9. **Hlið eftir hverja bylgju** (þegar bylgjan er komin saman): listinn „Hliðið eftir hverja bylgju“ í 5. kafla `PLAN-V3.md`, með skipunum, tölum og frá hvaða bylgju hver liður gildir, án `.exe`-liðarins. Í stuttu máli:
   - a. Öll próf græn (frá bylgju 1 með `tools/run_tests.py`).
   - b. `--smoke 1800` og `--smoke 30000 --smoke-report --invariants` skila 0: engin brot í `raise`-ham, engin festa.
   - c. Fuzz yfir 20 seeds og umsátur allra Bossa (`--smoke-siege`): hver Boss notar öll mynstur og fellur af damage í öllum fösum.
   - d. `--play --runs-per-weapon 4`: minnst einn sigur á hvert vopn (frá bylgju 3; frá bylgju 5 líka `--veteran` og `tools/balance.py gate`).
   - e. `--smoke 30000 --fresh` skilar 0 (frá bylgju 4).
   - f. `--benchmark --headless`: meðalrammi ≤ 16.6 ms; frá bylgju 3 líka með `--audio` (99. hundraðshluti ≤ 25 ms).
   - g. Minni eftir 45000 smoke-skref undir 250 MB (`tools/v3/memgrowth.py`).
   - h. Senumyndir (`--scenes`) bornar saman við myndirnar frá því fyrir bylgjuna og við `honnunarskjal.pdf` þar sem við á.
   - i. Commit (regla 10), tag, push, „v3 (í gangi)“ uppfært, og næsta bylgja byrjar strax.
10. **Git.** Hver pakki fær eigið commit, „V<nn>: <heiti pakka>“, með skrám sínum og sínum hluta sameiginlegu skránna (úr millistigunum í `build/integration/v3-b<n>/<skref>/`), svo hægt sé að taka hann til baka með `git revert` án þess að tapa hinum; ekkert gagnvirkt git. Breyting hans á talnaskránni fer í næsta commit, „V<nn>: talnaskrá“, með ástæðunni. Eftir hlið bylgju n: `git tag v3-b<n>` (bylgja 0: `v2.3`; bylgjur 4, 7 og 10 líka `v3-alpha`, `v3-beta` og `v3`) og `git push origin main --tags`. Aldrei force push, aldrei `git reset --hard` og aldrei endurskrifa sögu.
11. **Hvenær á að hætta.** Þegar bylgja 10 er búin (V50): „Viðauki: v3“ í `DESIGN.md` (allt sem bættist við, með tölum), lokaskýrsla v3 efst í `PROGRESS.md` (hvað batnaði, hvað bættist við, hvað var ekki gert, hvað notandinn á að prófa), `README.md` uppfært, tag `v3`, push og stutt samantekt. Það sem komst ekki fyrir fer í „Ekki gert“.

## Leyfðar viðbætur við skipanalínuna

Enginn situr við leikinn, svo þessar viðbætur umfram DESIGN.md eru til og má stækka:

- `--headless`: setur `SDL_VIDEODRIVER=dummy` og `SDL_AUDIODRIVER=dummy` áður en pygame er flutt inn og bíður ekki eftir klukkunni.
- `--smoke N`: felur í sér `--headless`. Bot með föstum seed spilar N skref og hættir með 0. Öll exception gefa 1 og traceback. `--smoke-report` prentar yfirlit um þekju.
- `--screenshot PATH`: vistar síðasta rammann (1280 × 720).
- `--scenes DIR` (áfangi 2): teiknar nafngreindar senur með föstum seed (bardagi í hverju biome, hver Boss, baðstofan, hver valmynd) og vistar eina mynd per senu í `DIR`, svo sama senan sé sambærileg fyrir og eftir. Ný kerfi og nýtt efni bæta við senum; nöfn og uppsetning sena sem eru til breytast ekki.
- `--benchmark [--headless] [--audio]`: álagsprófið úr kafla 27; `--audio` (V15): mixer og tónlist virk.
- v3: `--invariants`, `--smoke-seed`, `--smoke-siege` og `--smoke-nodraw` (V06); `--play` með `--skill`, `--weapon`, `--garments`, `--seed-base`, `--play-report`, `--min-wins`, `--runs-per-weapon` og `--veteran` (V17) og `--boss` (V34); `--fresh` (V21); `--skammdegi N` (V26); `--audio-dump` (V07); `--selfcheck` og `--report PATH` (V31); `--practice` (V49); `--replay` (V44); `python -m solhvorf` (V31).
- Umhverfisbreytur: `SOLHVORF_HOME` (V08), `SOLHVORF_CRASH_TEST` (V18, aðeins í glugga), `SOLHVORF_NO_RECORD` (V44), `SOLHVORF_OVERRIDES` (V47).

Skjámyndir fara í `build/screens/` (í `.gitignore`). Keyrðu ALDREI `python main.py` (né `python -m solhvorf`) án `--smoke`, `--scenes`, `--benchmark --headless` (líka með `--audio`) eða headless-rofanna `--selfcheck`, `--audio-dump`, `--play` og `--replay … --headless`: leikurinn opnar annars glugga og lýkur aldrei. Settu tímamörk á allar keyrslur.

## `PROGRESS.md` og `PLAN-V3.md`

`PROGRESS.md` geymir lokaskýrslur (efst), sögu M1–M9 og áfanga 2 og kaflann **„## v3 (í gangi)“**: töfluna, ákvarðanir v3, það sem var tekið til baka, viðvaranir hliða og það sem þarf mannlega prófun.

`PLAN-V3.md`: ákvarðanir (3. kafli), sameiginleg tækni (4.), bylgjur, eigendur og hlið (5.), pakkar (6.), talnaskrá (7.), skurður (9.), svör notanda (10.). `POLISH.md` breytist ekki.

## Myndir í `honnunarskjal.pdf`

Myndirnar eru mockup: leikurinn á að líta svona út eða betur. Í áfanga 2 eru þær gólfið, ekki markið: markið er fullunninn pixel-art indie-leikur. Rastermyndirnar eru til sem PNG í `build/pdf/` (Read getur ekki teiknað PDF-síður). Senur nýrra pakka heita `solhvorf/scenes/v<nn>_<heiti>.py`.

| Hvað myndin sýnir | Mynd | Bls. | Skrá í `build/pdf/` |
|---|---|---|---|
| Bardagaherbergi í Hraunhellum: heildarútlit, ljós, HUD | 1 | 3 | `p03_obj148_1280x720.png` |
| Sama herbergi við 100, 45 og 0 lýsi | 5 | 8 | `p08_obj169/170/171_576x432.png` |
| Íshellar: svell og telegraphs | 10 | 14 | `p14_obj228_1280x720.png` |
| Boss-salir: Nátttröllið, Jólakötturinn, Grýla | 12, 14, 16 | 15–17 | `p15_obj232…`, `p16_obj239…`, `p17_obj243…` |
| Forsíða | – | 1 | `p01_obj4_1248x912.png` |

## Reglur verkefnisins

Föst mörk. Þau gilda fyrir alla, líka `coder`, og engin ákvörðun má brjóta þau.

- **Aðeins pygame og pytest.** `requirements.txt` er venjulegt `pygame==2.6.1` (ósk notanda 30. nóvember 2026: „normal pip install pygame not any special pygame-ce“, X27), og leikurinn keyrir líka óbreyttur á pygame-ce 2.5.8. API sem er aðeins í pygame-ce má aðeins nota ef `solhvorf/core/pgcompat.py` fyllir í það á venjulegu pygame; `pgcompat` fyllir aðeins í það sem vantar og breytir aldrei pygame-ce. Aldrei bæta við safni (dependency). `setuptools` í `pyproject.toml` (V31) er aðeins smíðabakendi fyrir `pip install .`, ekki keyrt í hliðinu. Enginn `.exe` í v3 (ekkert PyInstaller).
- **Engar mynda- eða hljóðskrár:** öll grafík, allar hreyfimyndir og öll hljóð verða til í kóða. Leikurinn virkar án hljóðs.
- **60 FPS á venjulegri fartölvu.** `--benchmark --headless` verður að sýna meðalramma ≤ 16.6 ms. Það sem kostar of mikið er einfaldað eða tekið út. Ekkert má úthluta nýjum yfirborðum (`Surface`) í hverjum ramma að óþörfu: teiknað er einu sinni í cache og blittað.
- **Öll próf sem eru til haldast græn og engu er eytt eða það veikt.** Hvenær vænt gildi má breytast stendur í „Það sem prófin festa“; annars er EFNINU breytt, ekki prófinu. Ný kerfi og nýtt efni fá próf.
- **Reglur hönnunarinnar haldast:** ljósið er kjarninn; hver árás hefur viðvörun (telegraph); rautt þýðir hætta; óvinir gera 1 eða 2 damage.
- **Útlitið helst samstætt:** pixel art, sama paletta (`PALETTE`; nýja stafi má bæta við), ný sprites sem textagrid á sama sniði og þau sem eru til. Heimurinn er teiknaður í 640 × 360 og skalaður ×2: engin sléttuð (antialiased) form í heiminum. Frá bylgju 3 líka í viðmótinu: allur texti í pixel-letri V13 á 2 px neti.
- **Nýtt efni fylgir sömu mynstrum og það sem fyrir er:** tölur sem stýra spilun í `config`, íslenskur texti í `strings`, sprite-grid á sniði `sprites.py`, einn klasi á veru (frá bylgju 2 skráð með `reg.config`, `reg.strings`, `reg.sprites` …). Hver ný vera fær eitt einkenni úr þjóðtrúnni sem reglu sína, og hver ný vera og Boss regluspjald (`card=(titill, lína)`, V10). Nöfn í kóða eru á ensku eða íslensku án séríslenskra stafa.
- **`config.py`, `strings.py` og `sprites.py`:** nýtt fer í efnisskrána (í bylgjum 0 og 1 í merktan kafla aftast, `# ── V<nn> ──`). Gildum og gridum sem eru til (kaflar 23 og 15 í DESIGN.md) er aðeins breytt þar sem `PLAN-V3.md` segir (t.d. `VERSION` og `SAVE_VERSION`); sjálfgefið `fullscreen` í vistun helst `False`, og tölur sem stýra spilun í v2 bíða mannlegrar spilunar (S7).
- **Eiginleikar og efni umfram DESIGN.md eru leyfð** innan þessara marka og `PLAN-V3.md`, líka ný hljóð-id, vopn, rúnir, Bossar og afrek. Allt sem bætist við er skráð í „Viðauka: v3“ í DESIGN.md í lokin.
- **Vistunin fer í `version` 2, einu sinni** (V08), með sjálfvirkri uppfærslu og afriti (`save.v1.bak.json`). Nýir lyklar með `reg.save_default`, lagfæringar eldri vistana með `reg.save_upgrade`; engin önnur útgáfuhækkun, og eftir bylgju 2 breytir enginn pakki `meta/save.py`.
- Ekkert er lesið, skrifað eða keyrt utan verkefnismöppunnar, nema `pip install` í `.venv`. Það gildir um agenta, próf, `--smoke`, `--scenes`, `--benchmark` og `--selfcheck` (headless vistar í minni; próf setja `SOLHVORF_HOME` á `build/test_home/<pid>`). Undantekningar: lestur aðallotunnar í notendamöppunni (að ofan), og leikurinn sjálfur þegar notandinn keyrir hann. Einnota skriftur og myndir fara í `build/` (ekki eyða möppum þar; búðu til nýjar).
- Repo-ið á GitHub er private. Ekki breyta sýnileika þess og ekki commita lykilorð, tokens eða `save/`. Aldrei force push. Engin Release og engin zip-skrá. Enginn agent setur nafn notandans neins staðar.
- `honnunarskjal.pdf` er aðeins sjónræn viðmiðun. Ef því og DESIGN.md ber ekki saman ræður DESIGN.md. Hönnunarskjal kennarans (`SOLHVORF-honnunarskjal.pdf`, `tools/teacher_doc/`) er ekki snert í v3 (nema lágmarkslínur í `facts.py` svo prófin haldist græn: V23 og V25, X16) og er ekki í hliðinu.

## Það sem prófin festa

Prófin bera saman nákvæmlega, og tvennt er ólíkt:

### Hegðun sem á að haldast

Þetta má ekki breytast (sjá þó lokamálsgrein kaflans). Nýtt efni er hannað í kringum það. Undantekning: Skammdegi á stigi ≥ 1 (V26) breytir budget, pool, HP Bossa og hraða í myrkri; föstu reglurnar gilda á stigi 0, sem er allt sem prófin sem eru til keyra.

- `SPRITES` í `sprites.py`: nákvæmlega 31 lykill í sömu röð. Ný grid (hreyfimyndarammar, skraut, nýjar verur) fara í `EXTRA_SPRITES` (frá bylgju 2 gegnum efnisskrána) og eru ekki hluti af `BootState`-listanum.
- Dash sendir nákvæmlega `PARTICLES["dash"]["count"]` agnir.
- Hljóð: atburðir sem þegar hafa hljóð spila nákvæmlega eitt. Smíði allra hljóða við ræsingu tekur undir 3 s (tónlist er ekki smíðuð við ræsingu).
- `combat/weapons.py` skilgreinir sömu fimm klasa; ný vopn eru í eigin einingu.
- Kortagerð: 7 herbergjategundir; 10 herbergi á hæð, 4 bardagaherbergi, eitt af hverri sértegund; dyr 2 tiles; Boss-salur 26 × 16; stólpar aðeins í bardagaherbergjum; tunnur 3–4; tile-reglur hvers biome; sama seed gefur sömu hæð. `FloorGenerator` og slembiröð hans er ekki breytt.
- Óvinir: á 1. hæð er Draugur algengastur og pool verður að geta eytt budget 4 nákvæmlega. HP, hraði og damage vera sem eru til. Elite hverrar hæðar. Mest 14 á lífi í bardaga. Bossarnir þrír: HP, þröskuldar, mynstur og vægi; Boss sleppir einu silfri.
- Einn `Chest`, einn `RuneStone` og einn `Npc` á hæð (líka undirklasar); enginn `Stairs` við hleðslu. Verðlaun eru aðeins `oil`, `heart`, `silver`.
- Óupplýstur óvinur teiknar EKKERT á aðallagið (ekki heldur skugga) og aðeins augnapixla á emissive-lagið; sama gildir um Jólaköttinn.
- `floor_surface`: venjulegt gólf-tile hefur nákvæmlega tvo liti, svell tvo, bein 12 pixla, fjarlægir veggir eru alveg svartir. Skraut og dýpt fer í ANNAÐ lag ofan á.
- Ljós: `LightMap.apply` gefur nákvæmlega ambient utan ljóss, hálft ambient á séðum tiles og svart á óséðum; ambient breytist ekki nema í bardaganum við Jólaköttinn; mest 16 grunnmyndir geislaljósa í cache. PostFX án virkra áhrifa breytir engu (identity).
- Game feel: hit stop 40 / 90 / 60 / 100 / 70 ms; damage-tölur 20 px á 600 ms.
- Viðmót: rammar í `ui/layout.py` og þessi svæði á skjánum: HUD-einingarnar (hjörtu, lýsisstika, silfur, slots, rúnir, innsigli, kort), Boss-stikuræman (x 400–880, y 632–682 er svört án Boss), borða- og ábendingakassarnir (tómir þegar ekkert er sýnt, og breytast ekki með tíma), toast, kortið teiknar ekkert utan ramma síns. Valmyndir: 5 hnappar í aðalvalmynd og 4 í pásu í fastri röð; raðir og hnit spjalda. Fastir íslenskir textar í HUD, borðum og ábendingum.
- Sunna: hraði 90 px/s, Dash 64 px, i-frames, 6 líf. Útlit hennar og hreyfimyndir eru EKKI fest.
- Smoke: endurtakanleiki (sama skrefatala gefur sömu atburðarás) og 20000 skrefa þekjuprófið (allir þrír Bossar hafnir og sigraðir, sigur, dauði); hlið á efni eru AF í `--smoke` (S5). Efni sem breytir slembiröð leiksins, lengir hæðir eða gerir þær erfiðari getur fellt þau: keyrðu þau.

### Fjöldi og snið sem breytast aðeins í talnaskránni

Frá V05 (bylgja 1) eru tölurnar sem próf festa um fjölda og snið í `tests/expected_counts.py` (7.1 í `PLAN-V3.md`); prófin bera áfram saman nákvæmlega en lesa töluna þaðan. Aðeins aðallotan breytir skránni, þegar hönnunin breytist samkvæmt áætluninni, í commiti „V<nn>: talnaskrá“ beint á eftir commiti pakkans. Lyklarnir (gildin standa í skránni):

- Breytast í v3: `mixer_channels`, `mixer_format`, `save_version`, `achievements`, `achievement_ids`, `settings_defaults`, `sounds`, `sound_ids`, `loops`, `loop_ids`, `runes`, `runes_half`, `weapons`, `total_cost`, `pools`, `boss_ids`, `events`, `history_keys`, `particles`, `addon_names`.
- Óbreyttir: `sprites` (31), `stat_keys`, `staves`, `garment_levels`, `garment_cost`, `biomes`, `room_types`, `rooms`, `combat_rooms`, `menu_buttons`, `pause_buttons`, `minimap_icon_rooms`, `settings`.
- `test_migrate_0_to_1_function` stendur óbreytt og les ekki úr talnaskránni.

**Vænt gildi hegðunarprófs** má aðeins breytast þegar pakki breytir hegðuninni berum orðum og nefnir prófið, gamla og nýja gildið og ástæðuna í pakkalýsingunni („Próf sem breyta væntu gildi“). `coder` pakkans breytir prófinu sjálfu, í commiti pakkans, og það er nefnt í commit-skilaboðunum. Öll önnur próf: EFNINU er breytt, ekki prófinu. Aldrei eytt, aldrei `skip`/`xfail`, aldrei „að minnsta kosti“ í stað nákvæms samanburðar.

## Vinna í bylgju (fyrir `coder`)

Í v3 vinna allt að 3 `coder`-agentar samtímis í sömu möppu. Þess vegna:

1. Þú breytir AÐEINS skránum sem verklýsingin þín telur upp. Skrár annarra pakka og sameiginlegar skrár snertirðu ekki, þótt eitthvað í þeim sé bilað: segðu frá því í skýrslunni.
2. Breytingar sem pakkinn þinn þarf á sameiginlegum skrám skilarðu í skýrslunni sem nákvæmum kóðabútum (skrá, hvar, hvað), nema verklýsingin segi að þú eigir skrána í þessari bylgju. Kóðinn þinn verður að virka og prófast ÁN þeirra þar til samsetningin fer fram (t.d. með sjálfgildum í eigin einingu sem samsetningin færir í `config.py`). Próf sem þurfa bútana merkirðu í skýrslunni; þau eru keyrð eftir samsetningu.
3. Þú keyrir aðeins prófunarskrá pakkans og prófin sem verklýsingin nefnir (`python -m pytest -q <skrár>`), ekki öll prófin, og ekki `--smoke` né `--benchmark` nema verklýsingin biðji um það: aðrir agentar eru að breyta skrám á sama tíma, svo heildarkeyrslur eru marklausar og hægja á öllum. `tools/run_tests.py --fast` keyrir aðeins samsetningar-`coder` í lok bylgju. Öll prófin, `--smoke` og benchmark eru keyrð einu sinni þegar bylgjan er komin saman.
4. Ef innflutningur eða próf bilar skyndilega vegna skrár sem þú átt ekki: bíddu í mínútu og reyndu aftur; annar agent er líklega í miðri breytingu. Ef það lagast ekki: segðu frá því, ekki laga skrána.
5. Ný próf fara í nýja prófunarskrá pakkans (`tests/test_v<nn>_<heiti>.py`), ekki í prófunarskrár sem eru til; senur í `solhvorf/scenes/v<nn>_<heiti>.py`; efni (frá bylgju 2) í `solhvorf/content/packs/v<nn>_<heiti>.py`. Væntu gildi prófs sem er til breytirðu aðeins ef verklýsingin nefnir það undir „Próf sem breyta væntu gildi“, og `tests/expected_counts.py` aldrei eftir V05.
6. Engar git-skipanir sem breyta repo-inu. Aðallotan sér um commit, tag og push.
7. Samsetningar-`coder` setur bútana inn pakka fyrir pakka, hvern í merktan kafla (`# ── V<nn> ──`), og afritar sameiginlegu skrárnar eftir hvern pakka í `build/integration/v3-b<n>/<skref>/`.

## Skipanir

Notaðu alltaf Python úr `.venv` (`.venv/bin/python`, á Windows `.venv\Scripts\python`).

```
python -m pip install -r requirements.txt -r requirements-dev.txt
python -m pytest -q tests/test_v<nn>_<heiti>.py
python tools/run_tests.py --jobs 3 [--fast]
python main.py --smoke 1800 --screenshot build/screens/x.png
python main.py --smoke 30000 --smoke-report --invariants
python tools/fuzz.py --seeds 20 --steps 6000 --jobs 3
python main.py --smoke 36000 --smoke-siege --smoke-report --invariants
python main.py --play --runs-per-weapon 4 --skill godur --weapon all --garments all --min-wins 1 --play-report
python tools/balance.py gate --jobs 3
python main.py --smoke 30000 --fresh
python tools/v3/memgrowth.py
python main.py --scenes build/screens/scenes
python main.py --benchmark --headless [--audio]
python -m solhvorf --selfcheck
```
