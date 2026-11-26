# Hönnunarskjal fyrir kennara: snið og viðmót

Þessi skrá er samningurinn milli þeirra sem smíða `tools/build_teacher_doc.py`. Aðallotan á hana og `texti.md`; `coder`-agentar eiga einingarnar. Ef eitthvað hér er óframkvæmanlegt: útfærðu næsta skynsamlega kost og segðu frá í skýrslunni, ekki breyta þessari skrá.

## 1. Hvað verður til

| Skrá | Hvað | Í git |
|---|---|---|
| `build/SOLHVORF-honnunarskjal.html` | Ein sjálfstæð HTML-skrá: allt CSS inni í henni, allar myndir sem `data:`-URI (base64). Engar ytri skrár, engin ytri letur, ekkert JavaScript sem þarf til að lesa hana. | nei (`build/`) |
| `SOLHVORF-honnunarskjal.pdf` | Prentað úr HTML-inu með Chrome eða Edge í headless-ham: A4, mest 12 síður með forsíðu. | já |
| `build/teacher_doc/report.txt` | Skýrsla smíðinnar (kafli 6). | nei |
| `build/teacher_doc/pages/NN.png` | Hver síða PDF-skjalsins sem mynd, til yfirferðar. | nei |
| `build/teacher_doc/shots/`, `cache/`, `profile/` | Skjámyndir, skyndiminni, prófíll vafrans. | nei |

Ef hvorki Chrome né Edge finnst, eða prentunin bregst: HTML-ið er afritað í rótina sem `SOLHVORF-honnunarskjal.html`, forritið segir frá því og skilar 2.

Forritið notar AÐEINS staðalsafn Python og pygame-ce. Það má ræsa önnur forrit sem eru þegar til (`main.py` leiksins, `git`, `pytest` úr `.venv`, Chrome/Edge, `powershell`) sem undirferli, alltaf með tímamörkum, og verður að virka (með færri tölum) ef `git` eða `pytest` vantar. Ekkert er skrifað utan verkefnismöppunnar: vafrinn fær `--user-data-dir` inni í `build/teacher_doc/profile/`. `save/` er aldrei lesin né skrifuð.

## 2. Skipanalína

```
.venv/Scripts/python tools/build_teacher_doc.py [rofar]
```

| Rofi | Áhrif |
|---|---|
| (enginn) | Les `tools/teacher_doc/texti.md`, tekur skjámyndir sem vantar, býr til HTML, prentar PDF, býr til síðumyndir og skýrslu. Skilar 0 ef allt stenst (kafli 6), annars 1 (eða 2: ekkert PDF). |
| `--fresh` | Tekur ALLAR skjámyndir og mælingar upp á nýtt (hunsar skyndiminni). Lokasmíðin er keyrð svona. |
| `--draft` | Hröð uppkastssmíði: notar skyndiminni, sleppir mælingum sem taka tíma (benchmark, pytest) og notar síðustu gildi úr skyndiminni eða „–“; vantar mynd → grár kassi með nafni hennar. Merkt „UPPKAST“ í fæti hverrar síðu. |
| `--no-pdf` | Aðeins HTML og skýrsla. |
| `--text SKRÁ` | Annar texti en `texti.md` (fyrir próf). |

## 3. `texti.md`: sniðið

UTF-8, línumiðað. Skráin skiptist í kafla sem byrja á línu `@@ …`. Línur sem byrja á `//` eru athugasemdir og hverfa.

### 3.1 Kaflar

```
@@ meta
title: SÓLHVÖRF
subtitle: Lengsta nóttin
doc: Hönnunarskjal
literals: M1 M9 v2 A4          ← orð með tölustöfum sem MÁ slá inn (kafli 5)

@@ creature draugur            ← texti veruspjalds; id er lykill í ENEMIES eða BOSSES
saga: Uppvakningur sem þolir illa birtu.
regla: Tekur hálft damage utan ljóss …
fasar: …                       ← aðeins Bossar (valfrjálst)

@@ page cover                  ← forsíðan (nákvæmlega ein, fyrst)
hero: scene=menu
…

@@ page kafli="Ljósið"         ← ný A4-síða; `kafli` birtist í haus síðunnar
# Fyrirsögn
…
```

Síður eru númeraðar sjálfkrafa (forsíðan er síða 1 en sýnir hvorki haus, fót né númer). Hver `@@ page` er NÁKVÆMLEGA ein A4-síða: efni sem kemst ekki fyrir er villa (kafli 6), ekki ný síða.

Forsíðan (`@@ page cover`) notar lyklana `hero:` (myndvísun, kafli 3.4), `lead:` (ein til tvær setningar) og `fields:` (kommuaðskilin heiti auðra lína, t.d. `Nafn, Áfangi`); titlar koma úr `@@ meta`. Neðst á forsíðu: dagsetning smíðinnar, útgáfa leiksins (`git describe --tags`) og ein lína um að skjalið sé búið til úr leiknum sjálfum.

### 3.2 Texti innan síðu

| Ritháttur | Merking |
|---|---|
| `# X` | Kaflafyrirsögn (ein á síðu, efst; má sleppa) |
| `## X`, `### X` | Undirfyrirsagnir |
| Auð lína | Skil milli málsgreina |
| `- x` / `1. x` | Listi |
| `> x` | Áherslukassi (lykilregla); `>! x` hættukassi (rauður jaðar) |
| `**x**`, `*x*` | Feitletrað, skáletrað |
| `` `x` `` | Heiti úr kóða (jafnbreitt letur, stutt) |
| `{{…}}` | Tala eða texti sem forritið setur inn (kafli 4) |
| `\{`, `\*`, `\|` | Bókstaflegt tákn |

### 3.3 Einingar

Eining byrjar á línu `::: nafn lyklar=gildi …` og endar á línu `:::`. Gildi með bilum fara í gæsalappir. Óþekkt eining eða óþekktur lykill er villa.

| Eining | Innihald | Hvað hún teiknar |
|---|---|---|
| `::: figure <myndvísun> [w=100%]` | Myndatexti (ein málsgrein, rithátturinn úr 3.2) | Ein mynd með myndatexta. `w` er breidd í % af dálki. |
| `::: figures cols=N [h=mm]` | Ein lína á mynd: `<myndvísun> \| myndatexti` | Röð mynda í N dálkum, sama hæð, myndatexti undir hverri |
| `::: table <nafn> [lyklar]` | Valfrjáls myndatexti | Tafla sem `facts.table(nafn, **lyklar)` býr til úr gögnum leiksins (kafli 4.3) |
| `::: table` | Markdown-tafla (`\| a \| b \|`, önnur lína `\|---\|`) | Handskrifuð tafla; `{{…}}` leyft í hólfum |
| `::: cards ids=a,b,c cols=N` | – | Veruspjöld: mynd verunnar (bæði í ljósi og, lítil, eins og hún sést utan ljóss), nafn, tölur (`facts.creature_stats`), `saga` og `regla` úr `@@ creature` |
| `::: boss id=x <myndvísun>` | – | Stórt spjald: mynd Bossins, skjámynd, upphafslína hans úr leiknum, tölur, `saga`, `regla`, `fasar` |
| `::: flow` | Ein lína á skref: `HEITI \| skýring` | Lárétt flæðirit: kassar með örvum á milli |
| `::: stats` | Ein lína á tölu: `{{…}} \| heiti` | Ræma af stórum tölum með heiti undir |
| `::: timeline` | Ein lína á lið: `merki \| heiti \| texti` | Tímalína (lóðrétt, þétt) |
| `::: chart <nafn>` | Valfrjáls myndatexti | Súlurit sem `facts.chart(nafn)` skilar gögnum í (teiknað með HTML/CSS eða inline SVG) |
| `::: palette` | Valfrjáls myndatexti | Litir leiksins sem reitir (úr `creatures.palette()`) |
| `::: cols 60/40` … `::: col` … `:::` | Aðrar einingar og texti | Tveir dálkar í gefnum hlutföllum; `::: col` skilur á milli |

Einingar mega vera inni í `cols` en hreiðrast ekki að öðru leyti.

### 3.4 Myndvísun

| Vísun | Mynd | Hver býr hana til |
|---|---|---|
| `scene=NAFN` | Skjámynd af senu `NAFN` úr `python main.py --scenes` | `shots.scene` |
| `smoke=N` | Síðasti rammi `python main.py --smoke N --screenshot` | `shots.smoke` |
| `sprite=NAFN` | Sprite úr `SPRITES` eða `EXTRA_SPRITES`, teiknað með kóða leiksins | `creatures.sprite` |
| `creature=ID` | Vera eftir lykli í `ENEMIES`/`BOSSES` | `creatures.creature` |
| `weapon=ID`, `garment=ID`, `rune=ID`, `stave=ID` | Tákn vopns, flíkur, rúnar, galdrastafs | `creatures.*` |

Aukalyklar á eftir vísun: `crop=x,y,w,h` (í pixlum upprunalegu myndarinnar), `scale=N` (sprites: heiltölustækkun), `frame=1` (dökkur rammi utan um).

## 4. Tölur og gögn (`facts`)

**Regla:** allar tölur í skjalinu koma frá forritinu. `texti.md` inniheldur engar tölur nema í `{{…}}` eða á `literals`-listanum.

### 4.1 `{{…}}`

| Form | Dæmi | Gildi |
|---|---|---|
| `cfg.NAFN.lykill…` | `{{cfg.LAMP.max_oil}}`, `{{cfg.SILVER.boss.0}}`, `{{cfg.WAVES.budgets.1.0}}` | Gildi úr `solhvorf/config.py`; punktur fer inn í dict (líka heiltölulykla), lista og tuple |
| `str.NAFN.lykill…` | `{{str.STORY.0}}`, `{{str.BOSS_LINES.gryla}}` | Texti úr `solhvorf/strings.py`, orðrétt |
| `n.heiti` | `{{n.tests}}` | Talið (kafli 4.2) |
| `m.heiti` | `{{m.benchmark_ms}}` | Mælt við smíði (kafli 4.2) |
| `= segð` | `{{= cfg.LAMP.max_oil / cfg.LAMP.drain_per_s}}` | Reikningur: aðeins tölur, `+ - * / ( )` og formin að ofan. Ekkert `eval`: þáttað með `ast` og aðeins þessir hnútar leyfðir |
| `… \| snið` | `{{cfg.LAMP.dark_speed_mult \| pct_more}}` | Snið: `int`, `1` / `2` (aukastafir), `pct` (0.2 → „20%“), `pct_more` (1.25 → „25%“), `pct_less` (0.85 → „15%“), `s` (ms → sekúndur, „1,5“), `range` (tuple/listi (a, b) → „a–b“), `list` (a, b, c → „a / b / c“), `x` (2 → „×2“) |

Tölur eru sniðnar á íslensku: komma í aukastöfum (0,4), punktur í þúsundum frá fimm stöfum (12.345), heiltölur án aukastafa (20, ekki 20,0). Óþekkt heiti eða snið er VILLA með línunúmeri í `texti.md`; ekkert er sett inn autt.

### 4.2 Talið og mælt

`facts.py` skjalfestir í docstring og í `report.txt` NÁKVÆMLEGA hvernig hver tala er fengin. Lágmark:

| Heiti | Hvernig |
|---|---|
| `n.tests` | Fjöldi prófa sem `python -m pytest --collect-only -q` finnur (undirferli; `–` ef pytest vantar) |
| `n.test_functions`, `n.test_files` | Talið með `ast` í `tests/` |
| `n.modules`, `n.classes`, `n.functions` | `.py` skrár, `ClassDef` og `FunctionDef` í `solhvorf/` og `main.py`, með `ast` |
| `n.lines`, `n.lines_code`, `n.lines_tests` | Línur alls og línur sem eru hvorki auðar né athugasemd, í `solhvorf/` + `main.py`; línur í `tests/` |
| `n.sprites`, `n.extra_sprites`, `n.sprites_all` | Lyklar í `SPRITES`, `EXTRA_SPRITES` |
| `n.enemies`, `n.enemy_classes`, `n.bosses`, `n.weapons`, `n.runes`, `n.staves`, `n.garments`, `n.garment_levels`, `n.achievements`, `n.particles`, `n.room_types`, `n.biomes`, `n.events`, `n.encounters`, `n.moods`, `n.palette` | Úr `config.py` (og einingunum sem skilgreina þau) |
| `n.sounds`, `n.loops` | `SOUND_IDS`, `LOOP_IDS` í hljóðeiningunni |
| `n.addons`, `n.scenes`, `n.states` | `addons.discover()`, skráðar senur, state-klasar í `solhvorf/states/` |
| `n.all_garments_cost`, `n.all_weapons_cost`, `n.meta_cost` | Summur úr `GARMENTS` og `WEAPONS` |
| `n.commits`, `n.milestones`, `n.waves`, `n.packages`, `git.first_date`, `git.last_date`, `git.describe` | Úr `git` (`rev-list --count`, tags `m*`, tags `p*`, commit sem byrja á `P<nn>:`); dagsetningar á forminu „25. nóvember 2026“ |
| `n.decisions_1`, `n.decisions_2` | Raðir í ákvarðanatöflunum tveimur í `PROGRESS.md` |
| `n.design_lines` | Línur í `DESIGN.md` |
| `m.benchmark_ms`, `m.benchmark_p95_ms`, `m.benchmark_limit_ms` | Miðgildi þriggja keyrslna af `python main.py --benchmark --headless` við smíði (úttakið þáttað); mörkin úr kóðanum |
| `m.smoke_steps`, `m.smoke_ok` | `--smoke`-keyrslan sem `shots.smoke` tók skjámyndina úr |
| `m.build_date`, `m.python`, `m.pygame` | Dagsetning smíðar og útgáfur |

Fleiri heiti má bæta við; listi allra heita með gildum fer í `report.txt`.

### 4.3 Töflur og súlurit

`facts.table(nafn, **lyklar)` skilar `{"columns": [str], "rows": [[hólf]], "align": ["l"|"r"|"c"], "widths": [% eða None], "note": str|None}`. Hólf er strengur (rithátturinn úr 3.2 leyfður) eða `{"img": "<myndvísun>", "text": str}`. Öll heiti og lýsingar koma úr `strings.py`, allar tölur úr `config.py`. Lágmark:

| Nafn | Raðir | Dálkar (um það bil) |
|---|---|---|
| `weapons` | 4 | tákn, nafn, stíll (`WEAPON_STYLES`), grunnárás (damage, bil milli högga, drægi), sérárás (damage, kostar lýsi), verð, skilyrði |
| `runes` | 18 | tákn, nafn, merking, rarity, áhrif (`strings.RUNES`) |
| `garments` | 6 | tákn, nafn, áhrif á level, level, verð |
| `staves` | 6 | tákn, nafn, áhrif (`STAVE_TEXT`) |
| `bosses` | 3 | nafn, hæð, HP, fasaskipti (þröskuldar í %), fjöldi mynstra, silfur |
| `events` | 5 + 2 | nafn, kostir (heiti úr `EVENT_TEXT`), kostnaður |
| `moods` | 3 | nafn, biome, viðvörun (ms), bil, damage á Sunnu / óvini |
| `biomes` | 3 | nafn, Boss, budget bardagaherbergja, óvinir í pool (nöfn), sérkenni úr config (sprungur, svell, engin eldstæði loga) |
| `oil` | ~9 | hvaðan lýsi kemur og í hvað það fer (LAMP, FLARE, CHEST, MERCHANT, WEAPONS rmb kostnaður) |
| `rooms` | 7 | herbergjategund (`strings.ROOM_TYPES`), fjöldi á hæð, eldstæði |
| `numbers` | – | „leikurinn í tölum“: heiti og tala úr `n.*` (lykill `keys=a,b,c` velur) |
| `gates` | 9 + 6 | milestone eða bylgja, heiti, fjöldi prófa við hliðið (þáttað úr `PROGRESS.md`: „hlið staðið: N próf“ og „Hlið: N próf“) |
| `code` | – | mappa í `solhvorf/`, hlutverk (ein lína, úr docstring pakkans eða `README.md`-töflunni), einingar, klasar, línur |

`facts.chart("tests")` skilar `{"labels": ["M1", …, "p6"], "values": [195, …], "unit": "próf"}` (sömu gögn og `gates`). `facts.creature_stats(id)` skilar `{"name": str, "kind": "óvinur"|"sérvera"|"Boss"|…, "where": "1. hæð"…, "stats": [("HP", "24"), ("Hraði", "48"), ("Damage", "1")]}`: aðeins það sem á við veruna og er í config (óendanlegt HP Skuggabaldurs er „ódrepandi“).

`facts.resolve(segð) -> str`, `facts.all_values() -> dict` og `facts.literal_numbers(texti, leyfd) -> list[(lína, orð)]` (kafli 5).

## 5. Sannleikspróf

Smíðin FELLUR (skilakóði 1; `--draft` varar aðeins við) ef:

1. `texti.md` inniheldur tölustaf utan `{{…}}` sem er ekki í orði á `literals`-listanum (leit eftir að einingalínur `::: …`, myndvísanir og `@@`-línur hafa verið teknar frá: `crop=`, `cols=`, `w=` o.s.frv. teljast ekki). Töluorð skrifuð með bókstöfum („þrjár hæðir“) eru leyfð.
2. `{{…}}` leysist ekki.
3. Mynd vantar eða myndvísun er óþekkt.
4. `@@ creature` vantar fyrir veru í `cards`/`boss`, eða vera í `ENEMIES`/`BOSSES` kemur hvergi fyrir í skjalinu.

## 6. Umbrot, prentun og skýrsla

- **Síða:** hver `@@ page` er `<section class="page">` sem er nákvæmlega 210 × 297 mm með `overflow: hidden` og síðuskilum á eftir; `@page { size: A4; margin: 0 }`; `print-color-adjust: exact` svo dökki grunnurinn prentist. Sama CSS á skjá og í prentun (engar `@media print`-reglur sem breyta umbroti).
- **Haus og fótur** á öllum síðum nema forsíðu: haus með heiti leiksins og `kafli` síðunnar; fótur með síðunúmeri („3 / 12“) og heiti skjalsins.
- **Letur:** meginmál minnst 10.5 pt; töflur og myndatextar minnst 9 pt. Aðeins letur sem er á Windows (t.d. Segoe UI, Bahnschrift, Consolas) með almennum varaleturgerðum; PDF-ið fellir letrið inn.
- **Útlit:** dökkur grunnur og litir úr `config.COLORS` og `PALETTE` (lesnir úr config við smíði, ekki slegnir inn): grunnur `bg`, spjöld `panel`/`panel_hi`, línur `line`, texti `text`/`text_dim`, áhersla `focus` (gull), `lamp`, hætta `danger` (aðeins fyrir hættu, eins og í leiknum). Pixel-list er aldrei mýkt: `image-rendering: pixelated` og heiltölustækkun. Skýrt fyrirsagnastigveldi, samræmdar töflur (ein töflugerð), rúnnun og skraut í anda viðmóts leiksins (tvöfaldur rammi, gyllt skrautlína undir fyrirsögn).
- **Mæling:** eftir smíði HTML keyrir forritið vafrann einu sinni með `--dump-dom` á mælieintak (sama HTML auk lítils skrifts sem skrifar fyllingu hverrar síðu í DOM): fyrir hverja síðu hæð efnis / hæð sem er til. Yfir 100% (texti skerst) er VILLA; undir 80% er VIÐVÖRUN („hálftóm“). Mælieintakið fer aðeins í `build/teacher_doc/`; skilaskráin inniheldur ekkert skrift.
- **Prentun:** `--headless=new --print-to-pdf=… --no-pdf-header-footer`, Chrome fyrst, svo Edge. Eftir prentun: PDF-ið er lesið (staðalsafn) og síðufjöldi (mest 12) og síðustærð (A4) staðfest.
- **Síðumyndir:** hver síða PDF-skjalsins í `build/teacher_doc/pages/NN.png` (um 1240 px á breidd). Reyndu í þessari röð og notaðu það fyrsta sem virkar: (a) innbyggða PDF-teiknarann í Windows (`Windows.Data.Pdf` úr `powershell.exe`, skrifta skrifuð í `build/teacher_doc/`); (b) annað sem er þegar á vélinni; (c) skjámynd vafrans af hverri síðu HTML-skjalsins (`--screenshot` á stakar síður). Skýrslan segir hvor leiðin var notuð; (c) er merkt „úr HTML, ekki PDF“.
- **`report.txt`:** vafri og útgáfa; síðufjöldi og stærð PDF; fylling hverrar síðu; allar villur og viðvaranir með línunúmerum; listi mynda (vísun, stærð í px og kB); öll `{{…}}` sem voru notuð með gildum; allar tölur `n.*` og `m.*` með aðferð; orð af `literals`-listanum sem komu fyrir.

## 7. Einingar og eigendur

| Skrá | Eigandi | Viðmót |
|---|---|---|
| `tools/teacher_doc/SNID.md`, `tools/teacher_doc/texti.md` | aðallota | – |
| `tools/build_teacher_doc.py`, `tools/teacher_doc/__init__.py`, `content.py`, `layout.py`, `pdf.py`, `tests/test_teacher_doc.py` | D1 · umbrot | `main(argv) -> int` |
| `tools/teacher_doc/facts.py`, `tests/test_teacher_doc_facts.py` | D2 · staðreyndir | kafli 4 |
| `tools/teacher_doc/shots.py`, ný senueining í `solhvorf/scenes/` ef senu vantar | D3 · skjámyndir | sjá neðar |
| `tools/teacher_doc/creatures.py`, `tests/test_teacher_doc_creatures.py` | D4 · verur | sjá neðar |

```python
# shots.py  (allt skilar PNG sem bytes)
def ensure(names: list[str], smoke_steps: list[int] = (), fresh: bool = False) -> None
    # tekur ALLAR myndir sem vantar í EINU undirferli fyrir senur (`main.py --scenes DIR --scene A --scene B …`)
    # og einu á hverja smoke-keyrslu; skyndiminni í build/teacher_doc/shots/ (lykill: nafn + git HEAD + mtime solhvorf/)
def scene(name: str, crop: tuple | None = None, width: int | None = None) -> bytes
def smoke(steps: int, crop: tuple | None = None, width: int | None = None) -> bytes
def available() -> set[str]            # nöfn sena sem eru til (án þess að teikna)
def smoke_info(steps: int) -> dict     # {"steps": N, "ok": bool, "seconds": float}

# creatures.py  (allt skilar PNG sem bytes; gegnsær bakgrunnur nema annað sé tekið fram)
def sprite(name: str, scale: int = 6, flip: bool = False) -> bytes
def creature(enemy_id: str, scale: int = 6) -> bytes        # eins og veran sést í ljósi
def creature_dark(enemy_id: str, scale: int = 6) -> bytes   # eins og hún sést utan ljóss: aðeins augun (teiknað með kóða leiksins)
def weapon(weapon_id: str, scale: int = 6) -> bytes
def garment(garment_id: str, scale: int = 4) -> bytes
def rune(rune_id: str, size: int = 48) -> bytes             # tákn rúnar í lit rarity, teiknað með kóða leiksins
def stave(stave_id: str, size: int = 48) -> bytes
def palette() -> list[dict]                                 # [{"char": "k", "hex": "#…", "name": …}] úr PALETTE, og COLORS
def ids() -> dict[str, list[str]]                           # hvaða id eru til í hverjum flokki
```

`width` minnkar mynd (aldrei stækkar); skjámyndir eru að hámarki 1280 px á breidd. Allar einingar flytja pygame inn með `SDL_VIDEODRIVER=dummy` og `SDL_AUDIODRIVER=dummy` og opna engan glugga.

## 8. Það sem bættist við í yfirferð

Útfært eftir fyrstu yfirferð síðnanna; gildir til viðbótar við kaflana að ofan.

| Hvað | Hvar | Lýsing |
|---|---|---|
| `lineup: id,id,…` | `@@ page cover` | Röð vera á forsíðu (`creatures.lineup`), í stærstu heiltölustækkun sem kemst fyrir |
| `caption="…"` | `::: figures` | Einn sameiginlegur myndatexti og eitt myndnúmer fyrir alla röðina; línurnar mega þá vera myndvísun ein |
| `half=1\|2`, `rarity=0` | `::: table runes` | Fyrri eða seinni helmingur raðanna; án Rarity-dálks |
| `style=0`, `icons=0` | `::: table weapons` og töflur með táknum | Án Stíll-dálks; án táknadálks |
| `dir=v\|h`, `h=` | `::: chart` | Stefna og hæð súlurits |
| Myndnúmer | allar myndir | Aðeins skjámyndir og rit fá „Mynd N“; sprites fá ekki númer |
| Aukabil | síður undir 95% | Dreift jafnt milli eininga (mest 6 mm á bil, aldrei á eftir fyrirsögn) upp að 98,5% |
| `--draft` | skipanalína | Prentar í `build/teacher_doc/SOLHVORF-honnunarskjal-UPPKAST.pdf`, aldrei yfir skilaskrána |
| `creatures.lineup`, `anim_strip`, `has_eyes`; `elite=True` | `creatures.py` | Aukaföll umfram kafla 7 |
| `facts.record_smoke`, `n.decisions`, `n.doc_tests` o.fl. | `facts.py` | Öll heiti með aðferð eru talin upp í `build/teacher_doc/report.txt` |
