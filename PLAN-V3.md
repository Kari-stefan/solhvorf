# PLAN-V3.md · Úr skólaverkefni í fullbúinn leik

Áætlun um þriðja áfanga SÓLHVARFA. Hún er skrifuð 26. nóvember 2026 við `v2.2` og er AÐEINS áætlun: engum kóða leiksins hefur verið breytt og framkvæmd hefst ekki fyrr en þú segir til. Sjö úttektar-agentar skoðuðu hver sitt svið samhliða (útlit, hljóð, efni, progression, fyrsta upplifun, jafnvægi og prófun, tækni); aðallotan bar tillögur þeirra saman, valdi og raðaði. Úttektirnar sjálfar (um 400 KB, með mælingum og einnota skriftum) eru á þróunarvélinni í `build/v3/` og eru ekki í git; allt sem þarf til að framkvæma áætlunina stendur hér, og skriftur úr úttektinni sem pakkar nota sem viðmið eða afrita (t.d. `memgrowth.py`, `music_proto.py`, `economy_sim.py`) eru afritaðar í `tools/v3/` og committaðar í bylgju 0 (V02).

**Mælikvarðinn** (þín skilgreining): sá sem sest við leikinn í fyrsta sinn á að skilja hann án leiðbeininga, vilja spila annað run strax, sjá nýja hluti í tíunda runi og aldrei hugsa „þetta er frumgerð“ út af útliti, hljóði, valmyndum eða villum.

## Efnisyfirlit

1. Sýn
2. Stöðumat: það sem úttektin fann
3. Stórar ákvarðanir
4. Tækni sem pakkarnir deila
5. Bylgjur
6. Verkpakkar V01–V50
7. Próf sem festa fjölda
8. Jafnvægi án manneskju
9. Áhætta og hvað er skorið fyrst
10. Ákvarðanir sem þú þarft að taka

Viðauki A: Breytingar á `CLAUDE.md` fyrir v3

## 1. Sýn

Þegar áætluninni lýkur er SÓLHVÖRF leikur sem þú tvísmellir á. Hann opnast í fullum skjá með skörpum pixlum, eigin letri og tónlist; Sunna snýr sér að bendlinum með vopnið í hendi og myrkrið í kringum hana er slétt, ekki kubbað. Fyrsta runið kennir sig sjálft: ábending birtist þegar hennar er þörf og hverfur þegar þú hefur gert hlutinn, hver ný vera kynnir reglu sína á spjaldi, og þegar eitthvað virkar ekki segir leikurinn hvers vegna. Þegar þú deyrð sérðu hvað drap þig, hvað opnaðist og hvað er næst, og einn takki sendir þig aftur út í nóttina. Fyrstu fimmtán runin opna nýtt efni eitt af öðru: rúnir sem vinna saman, þrjú ný vopn, sex nýjar verur, Elite með reglu, Krossgötur milli hæða og tvo varabossa. Eftir fyrsta sigur tekur Skammdegið við, erfiðleikastig þar sem hver jólasveinn bætir við einni reglu. Amma talar um það sem gerðist í síðasta runi, Sagnakverið fyllist, og silfrið skiptir alltaf máli. Undir þessu er öryggisnet sem leikurinn hefur ekki í dag: enginn bardagi getur fest, villa lokar ekki glugganum orðalaust og étur ekki silfrið, og við hvert hlið fellur hver Boss af damage í öllum fösum og bot sem spilar heiðarlega vinnur run með hverju vopni.

**Viljandi EKKI með:**

- Netspilun og multiplayer (mörk verkefnisins).
- Vistun í miðju runi („Halda áfram“): run er 15–20 mínútur, og silfri er bjargað við hrun (V18). Stór pakki sem snertir aðalvalmynd, vistun og hvert kerfi sem á ástand í runi. Segðu til ef þú vilt það; þá bætist pakki við.
- Handsmíðuð kennsluhæð: leiðsögnin er í leiknum sjálfum (V10, V20).
- „Nótt dagsins“ og stigalistar; dagleg smámarkmið (Bónir Ömmu).
- Nýtt biome, fjórða hæðin og val milli leiða: varabossar, sniðmát herbergja og óvættaval gefa fjölbreytnina fyrir minna.
- Enska sem annað tungumál í leiknum (README verður á ensku, V48): 433 strengir, og hvert nýtt textasafn tvöfaldast; skiptir aðeins máli ef leikurinn á að ná út fyrir Ísland. Segðu til ef þú vilt það; þá bætist pakki við.
- Vefútgáfa, pakkar fyrir macOS og Linux (leikurinn keyrir þar úr kóða) og undirritun `.exe`.

## 2. Stöðumat: það sem úttektin fann

Sjö agentar lásu kóðann, `PROGRESS.md`, `POLISH.md` og `DESIGN.md`, skoðuðu senumyndirnar og mældu þar sem hægt var. Hér er það sem þeir fundu, svið fyrir svið: staðreyndir með tilvísun í skrá, senumynd (í `build/screens/scenes/p30_post/`) eða mælingu. Tillögurnar eru ekki hér; þær eru orðnar að pökkunum í 6. kafla.

Fimm niðurstöður ráða mestu um áætlunina:

1. **Tvær villur sem leikmaður getur lent í eru í leiknum í dag.** Skotta getur stokkið út úr læstu bardagaherbergi á 2. og 3. hæð og þá klárast bardaginn aldrei (í 36 af 48 herbergjum við fyrsta Blink þegar Sunna stendur í miðju; `solhvorf/entities/enemies/skotta.py:55–71`). Og deyi Sunna meðan Boss lifir lekur allt runið í minni, um 80 MB í hvert sinn (`solhvorf/entities/bosses/base.py:66–68`). Hvorug var gripin af 2583 prófum.
2. **Sjálfvirka spilunin spilar ekki leikinn.** Í 30 000 skrefum af `--smoke` voru 60 af 70 drápum og öll 11 Boss-drápin bein dráp; enginn Boss fór úr fyrsta fasa og 7 af 13 Boss-mynstrum keyrðu aldrei. Þess vegna lifðu villan í Jólakettinum og villan í Skottu.
3. **Leikurinn klárast á einu kvöldi.** Eitt sigur-run sýnir 48 af 59 hlutum sem hægt er að uppgötva; í tíunda runi sér leikmaður að meðaltali 0,01–0,74 nýja hluti eftir því hve vel hann spilar (99% líkur á engu nýju hjá þeim sem vinnur alltaf). Allt er keypt eftir 3–11 run, oftast fyrir fyrsta sigur, og ekkert breytist eftir sigur.
4. **Leikurinn útskýrir sig ekki og þegir þegar eitthvað virkar ekki.** Fyrstu ábendingarnar birtast 5–10 sekúndum eftir að fyrsti bardaginn hefst og segja aðeins hvaða takki; högg á Skuggabaldur gefur hvorki tölu, neista né hljóð.
5. **Fyrsta sýn segir „frumgerð“.** Lítill gluggi sem skalast ekki, sjálfgefið letur með bilgalla, pygame-snákurinn sem gluggatákn, Sunna sem eitt kyrrt grid án vopns í hendi, og engin tónlist sem heyrist í fartölvuhátölurum.

### 2.1 Útlit, animation og effects

Senumyndir eru í `build/screens/scenes/p30_post/` (staða `v2.2`); tölur úr `build/v3/uttekt_a.md` og skriftum hennar í `build/v3/a/tools/`.

**Það sem er til og stendur**

- Gólf og veggir eftir biome (stuðlaberg, ísblokkir, grjót og timbur), bökuð einu sinni per hæð (`render/assets.py:179`, `addons/detail.py:1909`), eru komin langt fram úr mockup-myndunum: `detail_b1.png`, `detail_b2.png`, `detail_b3.png` á móti `build/pdf/p03_obj148_1280x720.png`.
- Viðvaranir eru samræmd emissive-form í `#FF3B4E` og lesast vel: `enemy_windup_strip_strip.png`, `j_hiss.png`, `g_stomp_strip_strip.png`. Dash (`sunna_dash_strip_strip.png`), dauði vera (`kill_strip_strip.png`) og Boss-sýningarnar (`boss_natttroll_intro.png`, `frame_intro_strip_strip.png`) standast samanburð við litla indie-leiki.
- Game feel: hit stop 40/70/90/60/100/120/250/600 ms (`config.py:636`), shake mest 6 px (`config.py:632`), framsýn mest 24 px, 14 agnaforskriftir (`config.py:693`, `render/particles.py:35–50`), slow motion við dauða Boss. Rammi 1,23–2,17 ms í venjulegum senum; `LightMap.apply` 0,19–0,24 ms.

**Það sem vantar**

- Sunna er eitt 16 × 16 grid (`sprites.py:8–25`) sem `render/anim.py` (`_build` `:326–386`, `walk_cycle` `:396–399`) hliðrar um 1 px: göngurammarnir munar 1 px í fótum og lampa (`sunna_anim_strip_strip.png`, `walk_strip_strip.png`).
- Vopnið er hvergi í hendi: sveiflan er hvítur marghyrningsbogi (`combat/weapons.py:195–215`) og Sunna er sama myndin með öll fjögur vopnin (`weapon_atgeir.png`, `weapon_sax.png`, `weapon_slongva.png`, `weapon_stafur.png`).
- Sunna snýr aðeins vinstri eða hægri, eftir hreyfingu en ekki miðun (`entities/player.py:318–322`); dauðinn er sama myndin snúin 45° og 90° (`player.py:430–437`, `death_b1.png`).
- Sunna er gulhvít klessa í eigin lampaljósi: bjarmi lampans er lagður við (ADD) ofan á hana (`addons/atmosphere.py:811–814`, `:910–912`, `:754`): `fight_b1.png`, `elite_b1.png`, `detail_b1.png`, `detail_b3.png`.
- Bossarnir eiga eitt 48 × 48 grid hver og „anda“ með 0–2 tvöfölduðum röðum (`boss_idle_strip_strip.png`, `n_slam_strip_strip.png`, `j_pounce_strip_strip.png`, `g_sack.png`); gangandi verur skipta um fót um 1 px (`enemies_walk_strip_strip.png`); árás veru er teygja, ekki stelling.
- Dökkar verur renna saman við gólfið utan lampans: sama útlína `#0B0C12` á allt (`OUTLINE`, `config.py:819`), engin ljós brún (`fight_b2.png`, Nykurinn vinstra megin við súluna).
- Letrið er `pygame.font.Font(None, size)` (`render/assets.py:174`), teiknað með antialias (`ui/widgets.py:76`), með kerning-galla („ekki“ 35 px á móti 31 px summu stafa): `gameover_full.png` („LJÓSIÐ SLOK KNAÐI“), `menu.png`, `rune_choice.png`, `hub.png`, `doc_hud.png`. Áhrifatexti rúnar er í stærð 18 (hástafir 9 px; `ui/layout.py:62`), lýsingar í búð líka (`:77`).
- Pixlastærðir blandast á sama skjá: `victory_full.png` (ský 4 px, bær og fólk 3 px `states/victory.py:128, 139`, rammar 2 px, slétt sól og texti), `menu.png` (slétt norðurljós, titill með smoothscale-bjarma), `doc_hud.png` (sprites ×3, rammar ×2, kort og rúnalínur ×1), rúnatákn með smoothscale-bjarma (`ui/glyphs.py:149`).
- Skuggarnir fylgja reitanetinu („rúnnaðir ferningar“): sjónlínan er tile-reiknuð (`world/fov.py`) og maskinn mýktur í 4 px reitum (`render/lighting.py:96–112`): `fight_b1.png`, `fight_b2.png`, `soft_brazier.png`, `mood_hrun.png`. Frumgerð rúmfræðilegra skugga: 0,95–2,0 ms óbestuð á móti 0,5–0,76 ms nú (`build/v3/a/img/ljos_samanburdur.png`); 3,1% sýnilegra gólf-tiles hafa miðju í rúmfræðilegum skugga.
- Svell les sem skákborð: hornréttir fletir 5 × 4 tiles í einum lit (`config.py:63`, `render/assets.py:274`): `boss_jolakottur.png`, `j_hall.png`, `footprints_b2.png`, `atmo_b2.png`.
- Tveir stílar á bjarma: sléttur lightmap undir þrepuðum bjarma `atmosphere` (`detail_b1.png`); geisli dauða Nátttröllsins dofnar samfellt (`addons/show_natttroll.py:255–269`, `n_death_strip_strip.png`), geisli Grýlu er dithered (`g_death_strip_strip.png`, `g_dazed.png`).
- Ambient-agnir (12/s) verða til yfir allri sýninni, líka í óséðu myrkri (`states/run.py:2155`): `fight_b1.png`, `fight_b2.png`, `start_b1.png`.
- 71–77% skjásins er svart í venjulegu herbergi (ekki-svart: `fight_b1` 28%, `fight_b2` 23%, `fight_b3` 25%, `start_b1` 26%, `corridor_b1` 27%; Boss-salir 59–60%; `hub.png` 32%); Sunna er 4,4% af skjáhæð.
- Sagan er þrjár textalínur (`strings.py:4–8`) sem skiptast á 2000 ms fresti (`states/main_menu.py:29`); öll skipti eru sama fade (250 ms, `game.py:496`; stigi 800 ms, `states/run.py:880`; dauði 1500 ms); yfirlit sigurskjásins, 600 × 250 (`ui/layout.py:138`), hylur sólarupprásina (`victory_full.png`).
- Damage-tölur eru 7 px háar (`DMG_NUM`, `config.py:689`) og helminguð tala í myrkri lítur eins út og önnur; venjulegur óvinur deyr með 0 ms hit stop.
- Glugginn: `pygame.SCALED` (`game.py:72`) gefur 1280 × 720 glugga (×1) á 2560 × 1440 skjá; ferlið er DPI-óvitandi (mælt).

### 2.2 Hljóð og tónlist

Staðan við `v2.2`. Mælt án hljóðkorts með skriftum í `build/v3/b/` (FFT í hreinu Python; raunverulegt úttak mixersins tekið upp með `SDL_AUDIODRIVER=disk`); ekkert hefur verið heyrt.

**Það sem er til**

- Hljóðgervill í hreinu Python: fimm bylgjuform, línulegt sveip, eitt umslag, einpóla síur, amplitude-LFO og hörð klemma (`solhvorf/audio/synth.py`, 239 línur). 29 brellur og 4 lykkjur sem gögn (`audio/sounds.py:23–29, 58–147`); öll 33 smíðuð á 0,47 s og taka 2,04 MB.
- `AudioManager` (`audio/audio.py`, 349 línur): 22050 Hz, 16 bita, mono, 16 rásir (`config.py:786–791`); rás 0 drón, rás 1 Boss-lag (`audio.py:16–18`); 17 atburðir í `EVENT_SOUNDS` (`:31–49`) og 11 í `FEEL` (`config.py:636–684`); null-hamur ef mixerinn bregst. `update()` kostar 1,3 µs á ramma (`update_cost.py`).
- Í 30 000 skrefa smoke spiluðust 25 af 29 brellum (1353 spilanir af 1423 beiðnum, 70 felldar á 40 ms reglunni); aldrei `crit`, `snuff`, `petrify` né `boss_phase` (`smoke_analysis.txt`).
- Fjórar hljóðstillingar af níu í Stillingum og takkinn `M` (`states/settings.py:39–49`, `game.py:47–48`).

**Það sem vantar**

- **Engin tónlist.** Drónin þrjú eru hreinir sínusar á 55–131 Hz með 100% orkunnar undir 300 Hz (`sounds.py:130–146`), A-vegið −42 til −45 dB með sjálfgildum, 21–24 dB undir `swing`. Aðalvalmynd og baðstofa eru þöglar af ásetningi (`states/main_menu.py:554`, `states/hub.py:1016`).
- **Þrjár villur í hljóðstjórn**, allar af því að `find_channel(True)` (`audio.py:196`) virðir ekki `set_reserved(2)` (`:110`) og `_plays` er aðeins hreinsað í `play()` (`:166–178`): `boss_intro` klippist í 10 af 13 Boss-innkomum (`boss_intro_estimate.py`); Boss-lagið fær styrk brellna og dofnar ekki inn (`boss_intro_capture.txt`); drónið byrjar á 1,00 í stað 0,30 í 90 ramma (`channel_test.txt` kafli 5). Auk þess getur drónið horfið þegar 16 rásir eru uppteknar (kafli 6). 56% brellna lenda á rás 0 eða 1.
- **Lykilhljóð heyrast ekki í fartölvu:** `shadow` er 100% undir 100 Hz og −37,1 dBA (eina hljóðmerkið um Skuggabald); `low_oil` −23,3 dBA, 8 dB undir smelli í valmynd; tveir af þremur tónum `game_over` varla heyranlegir (`sounds_metrics.txt`).
- **Styrkjafnvægið er öfugt:** 22 dB A-vegið bil; `ui_select` (−15,0) jafnhátt og `boss_die` (−15,1); `hit` 4,4 dB undir `swing`, sem er 570 af 1353 spilunum. Samlagning við Boss-augnablik klemmist um +2,2 til +2,5 dBFS með sjálfgildum og +5,3 dBFS með alla sleða í 100%.
- **Einsleitni:** 26 af 29 brellum með sama umslag (meðallíkindi umslags 0,90); engin tilbrigði (sama `swing` 570 sinnum sýni fyrir sýni); ein viðvörun (`telegraph`, tvö 440 Hz píp) fyrir 16 tegundir vera og þrjá Bossa.
- **Þögn þar sem eitthvað gerist:** grunnárás Slöngvunnar (`combat/weapons.py:334–345`), lampinn slokknar (`entities/lantern.py:127`), högg á Skuggabald (`entities/enemies/skuggabaldur.py:27–28`), skot í vegg (`combat/collision.py:550`, 284 í smoke), Dash í gegnum árás (`:486`), hlið Boss-salar lokast (`states/run.py:1040`), hjarta tekið (próf festir þögnina), árásir Bossa nema viðvörunin (`entities/bosses/base.py:242`); baulið sem borðinn lofar er `telegraph` (`addons/boli.py:278–283`).
- **Ekkert pan, engin fjarlægð, engin ducking:** mono mixer (`config.py:787`) og `EVENT_SOUNDS` hendir `pos` (`audio.py:325–330`); í pásu og þegar glugginn missir fókus heldur hljóðið áfram (`core/input.py:102–103`).
- **Enginn mælir:** `--benchmark` keyrir án hljóðs (`main.py:76`) og `--smoke-report` gefur tvær samtölur um hljóð (`game.py:483–486`).
- **Það sem tónlist þarf er mælt og stenst mörkin:** frumgerð býr til 26,7 s lag í fjórum stofnum á 0,46 s og 2,79 MB (`music_proto.txt`); tvær lykkjur af ólíkri lengd haldast samstilltar upp á sýni (`loop_sync_test.txt`, 7 af 7) og `Channel.queue()` er samskeytalaust (`queue_test.txt`, 40 af 40). Hljóðin eins og þau eru og frumgerðin bíða hlustunar í `build/v3/b/wav/` (43 skrár).
- **Próf festa** fjöldann 33 á átta stöðum, snið mixersins `(22050, -16, 1)` og 16 rásir (`tests/test_audio.py`, `tests/test_state_stack.py:5484–5864`).

### 2.3 Efni og fjölbreytni milli runs

- **59 hlutir má uppgötva í runi** (3 biomes, 3 Bossar, 3 Elite, 10 verur í bylgjum, 5 sérverur, 5 atburðir, 2 fundir, 3 bragir, Galdraveður, 18 rúnir og 6 stafir boðnir). Eitt sigur-run sýnir 48 þeirra (82%); allt hefur sést eftir 4,9 heil run að meðaltali (miðgildi 4, 90%: 7) (`build/v3/c/maeling_2_efni.txt`, `ferill.json`).
- **Í tíunda runi sér leikmaður sem vinnur alltaf 0,01 nýjan hlut** (99,3% líkur á engu nýju); á lærdómsferli 0,16 (84,8%); slakur 0,74 (46,5%) (Monte Carlo yfir 4000 ferla, sama skrá).
- **Bossarnir eru fastir:** einn per hæð úr `BIOMES[…]["boss"]` (`solhvorf/config.py:47–73`), lesinn í `states/run.py:955–963` (`hall_boss_id`); sömu þrír í sömu röð eru 38% af tíma aðalleiðarinnar (93 + 117 + 142 s af 15:28 í tímaáætlun DESIGN.md, kafla 13). Senur `boss_natttroll.png`, `boss_jolakottur.png`, `boss_gryla.png`.
- **Elite er fastur og án reglu:** einn per hæð (`ELITE["names"]`, `config.py:441–450`, valinn í `states/run.py:1267`); eini munurinn er HP × 2,2, stærð × 1,25, gyllt útlína, 15 silfur og hjarta (`entities/enemies/base.py:61–73`, `95–98`, `289–292`). Sena `elite_b1.png`.
- **Pool hæðanna er þunnt og endurnýtt:** 4 / 5 / 6 tegundir (`config.py:458–472`, `930`), þar af 4 / 3 / 3 eigin verur hæðarinnar; á 2. hæð eru 48,5% vera af 1. hæð. Draugur og Stúfur eru 46% allra vera í runi (20,0 + 18,0 af 82,5); hver vera pool-sins sést á sinni hæð í nær hverju runi (`plan_waves` yfir 20 000 hæðir per biome, `maeling_2_efni.txt`).
- **Rúnirnar 18 leggjast saman en vinna ekki saman** (`config.py:177–250`): 11 breyta einni tölu (10 `StatRune` og Kaun), 3 eru þægindi, aðeins 4 breyta því sem gerist í bardaga (`runes/special.py`); engin vísar í aðra. Haglið fær hvorki bónus né crit (`runes/special.py:71`).
- **Rarity er nær flatt:** vægi 60 / 30 / 10 (`config.py:170–172`) og jafnt innan rarity (`runes/manager.py:21–45`) gefur 6,67% / 5,00% / 3,33% per rún í sæti; mögnuð rún er boðin í 79% heilla runs (`RuneManager.offer` yfir 40 000 run).
- **Tilboð þekkja ekki vopnið:** með Slöngvu eru Týr og Íss boðnar að meðaltali 1,36 sinnum í heilu runi og gera ekkert (`build/v3/c/maeling_5_smatt.txt`).
- **Þrjú af fjórum vopnum eru bogasveifla og allar fjórar sérárásir skot** (`config.py:107–167`, `combat/weapons.py:241–392`); ekkert vopn hefur hleðslu, vörn eða hreyfingu. dmg/s 28,6 / 41,7 / 23,7 / 23,3. Vopnakistan fyllist af fjórum línum (`ui/layout.py:101–113`, sena `chest_full.png`).
- **Herbergi hafa eina lögun:** rétthyrningur 11–20 × 8–13 tiles (60 stærðir) með 1–4 súlum 2 × 2 í bardagaherbergjum (`world/generator.py:159–175`, `441–467`); 10 herbergi í sömu tegundaskiptingu á hverri hæð (`world/generator.py:368–394`). Sena `doc_map_a.png`.
- **Leiðin er að mestu línuleg:** byrjunarherbergið hefur eina útgönguleið á 73,0% hæða, aðeins eitt bardagaherbergi má taka fyrst á 73,1%; rúnasteinn liggur í leiðinni á 63,3% og Huldukonan á 58,9%; aðeins Elite-herbergið er raunverulegur krókur (2,35 herbergjaskipti, `maeling_1_kort.txt`, `maeling_4_krokar.txt`).
- **Budget fer eftir röð, ekki herbergi:** 6/7/8/9, 10–13, 14–17 (`states/run.py:1269–1271`).
- **Atburðir hafa ekki kostnað:** 5 atburðir og 2 fundir (`config.py:860–903`, `1115–1149`), einn atburður á hæð og aldrei sá sami tvisvar (`world/events.py:99–104`); af 20 kostum eru 12 jákvæðir að væntigildi, 7 gera ekkert eða eru „láta eiga sig“ og 1 er hrein refsing (`build/balance/census.json`, `economy.option_values`).
- **Bragur er fastur per biome:** `MOODS["biome_mood"]` (`config.py:988`): Hraunhellar eru alltaf Hrunhætta.
- **Meta klárast snemma:** allt kostar 2460 silfur (`meta/progression.py:147–151`); sigur-run skilar 783 silfri, svo allt er keypt eftir 3,1 sigur-run eða 9,0 run sem enda á miðri 2. hæð (`census.json`, `economy.summary.typical`).
- **Spá, ekki mæling:** með öllu efni tillagnanna opnu frá byrjun yrðu líkur á engu nýju í tíunda runi 65% (vinnur alltaf) og 20% (lærdómsferill); í fimmtánda runi 67–81% hvort sem efnið opnast eða ekki (`maeling_3_tillogur.txt`).

### 2.4 Progression og endurspilun

- **Það sem geymist milli runs** er silfur hjá Ömmu, flíkur (6 flíkur, 17 level), vopn (4), sigraðir Bossar (3 lyklar), séðar innkomur og ábendingar, 9 stillingar, 16 achievements, 20 tölur og run-saga (mest 20 færslur × 11 lyklar), allt í einni skrá með `version` 1 (`solhvorf/meta/save.py:31-90`, `meta/stats.py:19-20`).
- **Runið sjálft geymist ekki.** Að loka leiknum eða hætta í pásu endar runið sem `abandoned` og silfrið leggst inn að fullu (`states/run.py:1357-1372`, `SILVER["kept_on_death"]` = 1,0 í `config.py:339-343`); silfur Ömmu fer aldrei með í run (`world/run_context.py:14`).
- **20 kaup, 2460 silfur alls** (`MetaProgression.total_cost()`, `meta/progression.py:147-151`). Aðeins Slöngva og Galdrastafur bíða Boss (`meta/progression.py:105-107`); ekkert er bundið við Grýlu eða sigur.
- **Allt er keypt fyrir fyrsta sigur.** Hermir með raunverulegum `MetaProgression` (`build/v3/d/economy_sim.py`): allt keypt eftir 11. run hjá byrjanda, 6. hjá vönum og 3. hjá þeim sem vinnur alltaf; byrjandi og vanur hafa keypt allt áður en þeir sigra Grýlu. Sigur-run skilar 783 silfri (`build/balance/census.json`; hönnunin gerði ráð fyrir um 500, `DESIGN.md:272`), og eftir það um 1000 silfri per sigur sem ekkert er hægt að kaupa fyrir.
- **Ekkert breytist eftir sigur.** Utan Tölfræði les enginn skjár `stats.runs_won` né `meta.bosses_defeated["gryla"]`; baðstofan og aðalvalmyndin eru sama mynd pixel fyrir pixel fyrir nýja vistun og vistun með 5 sigra (`build/v3/d/probe_hub_ny.png` og `probe_hub_5_sigrar.png`, `probe_menu_ny.png` og `probe_menu_5_sigrar.png`). Aðalvalmyndin segir áfram „Á lengstu nótt ársins kom sólin ekki upp.“ (`strings.STORY`); enginn eftirmáli, kreditlisti né nýtt stig (`victory_full.png`).
- **Achievements opna ekkert.** 16 achievements (`meta/achievements.py:34-51`, `achievements.png`) gefa dagsetningu, toast í 3 s og vistun (`game.py:170-175`); 5 koma af sjálfu sér á aðalleiðinni og 2 tvítelja kaup. Botinn í `--smoke 30000` (13 run, 3 sigrar) opnar 7 af 16 án þess að reyna (`build/v3/d/smoke_30000_report.txt`).
- **Reiturinn fyrir ný achievements á lokaskjá var aldrei útfærður:** `ach` í (640, 580) er í `ui/layout.py:140`, en `states/game_over.py:481` segir „ný achievements koma í M9“.
- **Tölfræðin er listi** (20 lyklar, `stats_full.png`); eina metið er `best_time_s`, engin met per vopn og ekkert „þú ert nálægt X“.
- **Eitt erfiðleikastig.** Engin af 9 stillingum varðar erfiðleika eða aðstoð (`meta/save.py:53-63`). Fullkeypt gefur mest +12% damage, 15% hægari bruna, 15% styttra Dash cooldown, +9% hraða og tvö líf.
- **Amma segir ekki orð.** Ábendingin er „[E] Tala við Ömmu“ (`strings.py:154`) en E opnar búðarspjaldið beint (`states/hub.py:1046-1047`); `strings.AMMA` er titill, silfur, „Fullt“ og takkar (`strings.py:212-217`, `hub_amma.png`).
- **Frásögnin er þrjár línur á titilskjá, ein lína per Boss og „Grýla er fallin.“** (`strings.STORY`, `strings.BOSS_LINES`, `strings.VICTORY`). Besti textinn er í atburðum P16 og P21 (14 línur, t.d. `strings.py:544`).
- **Seed sést en er ónothæft:** nýtt úr `SystemRandom` í hvert run (`game.py:489-494`), sýnt í pásu, á Game over og sigurskjá og geymt í run-sögu, en hvergi hægt að slá það inn; ekkert daily.
- **Frá lokaskjá í næsta run eru þrjú skref:** fimm línur, silfur og tveir hnappar (`states/game_over.py:231-234`, `270-281`, `game_over.png`), svo „Í baðstofuna“, 8 tiles að dyrunum og E. Ekkert um hvað opnaðist, hvað er næst eða hvað drap umfram nafnið.
- **Allt efni er opið í fyrsta runi:** 18 rúnir, 6 galdrastafir, 5 atburðir, 2 fundir, 3 bragir og allar verur; ekkert hlið er til í kóðanum.
- **Baðstofan sýnir framvinduna** (flíkur á snúru og snögum, vopn á rekka, `states/hub.py:740-769`; `hub_full.png`, `hub_weapons.png`) en hefur aðeins þrjá nothæfa hluti (Amma, vopnakista, dyr; `states/hub.py:991`), og `states/hub.py` er 1675 línur án viðbótakerfis.

### 2.5 Fyrsta upplifun

Staðan við `v2.2`, lesin úr kóðanum, mæld með hermun án glugga (skriftur og úttak í `build/v3/e/`) og séð á senumyndum í `build/screens/scenes/p30_post/`. Enginn gluggi var opnaður.

**Það sem er til**

- **Hratt í bardaga:** frá „Byrja“ í fyrsta bardaga um 5 s og þrjár aðgerðir (Enter, W haldið, E); næsta herbergi við upphafsherbergið er bardagaherbergi í 300 af 300 seeds, stysta leið miðgildi 12 tiles = 2,1 s (`build/v3/e/measure.txt`). Ræsing um 1,1 s við 60 FPS (`states/boot.py:50–58`, `boot_time.txt`).
- **Stutt frá dauða í nýtt run:** 164 skref = 2,73 s og þrír takkar; 6,2 s ef beðið er eftir hnöppunum (`death_loop.txt`, A5–A6).
- **Inntak á einum stað:** `InputManager` er atburðadrifinn og aðgerðamiðaður (`core/input.py`); miðun er `mús / 2 + myndavél` (`input.py:141–144`) á tveimur stöðum (`states/run.py:2035`, `states/hub.py:1185`).
- **Stillingar taka gildi og vistast strax,** níu línur með lifandi forskoðun (`states/settings.py:39–49`, mynd `settings.png`); F11, F3 og M virka alls staðar (`game.py:47–48`).
- **Læsileiki í bardaga:** Sunna er alltaf í miðju ljóshringsins; viðvaranir eru rauð 1 px útlína með 35% kjarna sem blikkar 8 sinnum á sekúndu og sjást á dökku gólfi og við lítið lýsi (`combat/collision.py:201–202`, `config.py:761`; myndir `fight_b1.png`, `lowoil_b1.png`, `dark_b1.png`).
- **Allur leikmannstexti er í `strings.py`:** 433 strengir og 1461 orð sem leikmaður sér, 54 fyrir þróun (`measure.txt`).

**Það sem vantar**

- **Kennslan kemur of seint:** sex ábendingar í FIFO-röð, 4000 ms hver (`ui/hud.py:391–400`, `config.py:759`); „LMB: árás“ birtist 4,8–10,4 s eftir að hurðir fyrsta bardagans læsast (8 seeds, `hint_timeline.txt`). Ábending er merkt séð þegar hún fer í röðina (`run.py:1399`).
- **Margt er aldrei útskýrt:** sérárás, kort, innsigli, hvaðan lýsi kemur, hvað myrkrið gerir, að Skuggabaldur er ódrepandi, og „Mótleikur“ hverrar veru (DESIGN.md kafli 11) stendur hvergi í leiknum. Ábendingarnar segja hvaða takki, aldrei hvers vegna (`strings.py:161–168`).
- **Leikurinn þegir þegar eitthvað virkar ekki:** högg á Skuggabaldur gefur hvorki tölu, neista né hljóð (`entities/enemies/skuggabaldur.py:27–28`, `combat/collision.py:459–460`); Q án lýsis og E við eldstæði án lýsis gera ekkert (`entities/player.py:167–171`, `entities/props.py:146–150`). Hann birtist auk þess án texta; borðinn „Eitthvað hreyfist í myrkrinu.“ kemur 8 s áður (`hud.py:427–428`).
- **Inntak lekur milli skjáa:** Bil er bæði `dash` og `confirm` (`config.py:798, 801`); sá sem hamrar á Bil við dauða sér dauðaskjáinn í 10 ramma (167 ms), og Bil eða LMB í fyrsta ramma rúnavals eftir Boss velur rún óséða (`death_loop.txt`, B og C1–C2; `states/rune_choice.py:461–493`).
- **Dauðinn kennir ekkert:** orsökin er ein grá lína, „Í Íshellum · Nykur“ (`states/game_over.py:255–261`, mynd `gameover_full.png`); reiturinn `ach` er skilgreindur en aldrei teiknaður (`ui/layout.py:140`, `game_over.py:481`); hnapparnir virka áður en þeir sjást (birtast við 3100 ms, `game_over.py:34–41`).
- **Mús ein dugar ekki í valmyndum:** Stillingar, Achievements og Tölfræði lokast aðeins með Esc (`settings.py:229–233`, `achievements.py:512–515`, `stats.py:249–259`); hvorki örvatakkar, músarhjól, stýripinni né endurkortlagning (`joystick`/`controller` kemur hvergi fyrir í `solhvorf/`); „Hætta í runi“ endar runið án staðfestingar (`states/pause.py:136–147`).
- **Glugginn segir „frumgerð“:** `pygame.SCALED` 1280 × 720 (`game.py:72`), aðeins `set_caption` og ekkert tákn (`game.py:76`), kerfisörin í stað miðunarkross, og fókusmissir sleppir aðeins tökkum: leikurinn pásar ekki (`core/input.py:102–103`).
- **Smáatriði:** „v1.0“ í aðalvalmynd (`config.py:11`); einingar forritara í rúnatexta, „12 damage á alla innan 24 px“, „í 1500 ms“ (`strings.py:313–333`, mynd `rune_choice.png`) og „i-frames“ (`strings.py:407, 443`); stytting með „…“ í rúnalista pásunnar (`pause.py:285`, mynd `pause_full.png`); ábendingalínan hefur engan grunn; borðar lifa 1,2 s óháð lengd og nýr eyðir þeim sem er (`hud.py:402–405`, `config.py:757`); `BANNERS["death"]` og `["victory"]` eru hvergi notaðir (`strings.py:73–74`).

### 2.6 Jafnvægi og prófun

- **Botinn í `--smoke` les ekkert ástand.** `solhvorf/smoke.py` (133 línur) er slembigjafi inntaks: hreyfitökkum skipt á 20–60 skrefa fresti, árás með 4% líkum á skref, Dash 1,2% (`solhvorf/smoke.py:19–28`); F-takkar og Tab aldrei (`tests/test_state_stack.py::test_smoke_bot_never_presses_forbidden_keys`).
- **Framvindan kemur frá stýringunni, ekki botinum.** `Game.run` kallar á `smoke_tick()` á 450 skrefa fresti (`solhvorf/game.py:31`, `:225`). Boss-hamur flytur Sunnu í salinn og drepur allt með `die()` (`solhvorf/states/run.py:1465–1484`, `:1449–1458`); könnunarhamur drepur allt og flytur hana í næsta herbergi (`run.py:1490–1513`).
- **Eitt seed.** Hvert smoke-run notar `WORLD["fallback_seed"]` = 20261221 (`game.py:489–494`): sömu þrjár hæðir í hvert sinn.
- **Mæling á 30 000 skrefum** (`build/v3/f/smoke_probe.json`): 13 run, 9 dauðsföll, 3 sigrar; 60 af 70 drápum (86%) og öll 11 Boss-drápin bein, með Boss-HP 97,8–100%; damage botsins á Bossa 134 af 14 700 HP (0,9%); enginn Boss úr 1. fasa; 7 af 13 Boss-mynstrum keyrðu aldrei; 4 af 16 verum birtust aldrei; sex skjáir opnuðust aldrei; `crit`, `snuff`, `petrify` og `boss_phase` heyrðust aldrei.
- **Endurtakanleiki og hraði eru til staðar.** Sama sha1 atburðarásar í þremur ferlum með ólíkt `PYTHONHASHSEED` (`build/v3/f/trace_hash.py`); án teikningar sama sha1 yfir 6000 skref á 0,23 ms á skref í stað 2,25 ms, 9,8 sinnum hraðara (`build/v3/f/nodraw_equiv.py`).
- **Eini botinn sem berst er utan git.** `build/balance/probe.py` (1306 línur) les `collision.attacks` með 250 ms viðbragði (`probe.py:41`, `:452–471`) og finnur leiðir með Dijkstra (`:333–360`), en kann aðeins Atgeir (`:93`). Á 1. hæð: 0 dauðsföll, 0 líf töpuð, bardagaherbergi á 6,3–7,2 s (áætlun 26 s, `DESIGN.md:971`), lýsi við stigann 95–100 (viðmið 40–70, `DESIGN.md:359`).
- **„Festa“ hans á 2. og 3. hæð var villa í leiknum.** `Skotta.blink_spot()` velur stað 140 px frá Sunnu án þess að athuga herbergið og tekur stað án sjónlínu ef enginn annar finnst (`solhvorf/entities/enemies/skotta.py:55–71`); verur í öðru herbergi sofa (`run.py:1309–1314`). Mælt: Skotta fer út í 36 af 48 bardagaherbergjum við fyrsta Blink (`build/v3/f/skotta_escape.py`); 31 af 36 föstum runum P27 voru hún (`build/v3/f/stuck_classify.py`). Engin önnur af níu verum fór út (`build/v3/f/escape_fuzz.txt`).
- **Það sem skiptir leikmann máli er ómælt.** Ekkert sigurhlutfall, engin heiðarleg spilun á 2. og 3. hæð, ekkert run með Sax, Slöngvu né Galdrastaf; sex talnatillögur P27 og `LAMP["drain_per_s"]` bíða (`PROGRESS.md`, „Þarf mannlega prófun (áfangi 2)“).
- **Meta-lykkjan er stutt.** Allt í baðstofunni kostar 2460 (`tests/test_progression.py::test_total_cost_is_2460`), allt silfur helst við dauða (`SILVER["kept_on_death"]` = 1,0, `solhvorf/config.py:341`) og sigur-run gefur 609–783 (`build/balance/census.py`).
- **Prófin.** 58 skrár og 2583 próf (`build/v3/f/collect_counts.txt`); `tests/test_state_stack.py` er 6512 línur og 345 próf. Reglur vera og Bossa eru festar í gerviheimi án herbergja (`HALL = (2, 2, 26, 16)`, `tests/test_boss_phases.py:29`); `tests/test_p31_cat_hall.py` er eina skráin sem prófar reglu Boss gagnvart öðrum herbergjum hæðar. 16 smoke-próf keyra samtals 80 090 skref, öll á sömu atburðarás.
- **Prófatíminn.** Um 9 mínútur; próf sem keyra `--smoke` tóku um 268 s (42%) og `tests/test_scenes.py` 110 s (17%) af 636 mældum sekúndum (`build/v3/f/dur_*.txt`).
- **Engin endurspilun.** Lokaskjárinn sýnir seed (`solhvorf/states/game_over.py:266–268`), en það er hvorki hægt að slá það inn né endurspila run, og engin skrá er til um mannlega spilun.
- **Þekkt og ólagað af sama tagi.** Öskur Nátttröllsins slekkur á öllum logandi eldstæðum hæðarinnar, líka utan salar (`solhvorf/entities/bosses/natttroll.py:515–518`).

### 2.7 Tækni

Mælt á `v2.2` (Windows 11, 16 rökkjarnar, Python 3.14.6, pygame-ce 2.5.8, SDL 2.32.10, skjár 2560 × 1440 við 100%), meðan sex aðrir agentar keyrðu á sömu vél; hrágögn í `build/v3/g/`.

**Það sem er til**

- Afköst eru ekki vandamál: `--benchmark --headless` 7,27 ms meðalrammi (5,6–5,9 ms í ró), p95 9,62 ms (`bench1.txt`); `--smoke` 9000 skref 2,77 ms að meðaltali, p50 2,34 ms (`frametimes.txt`). Engin ný `Surface` í stöðugum bardaga og cache með þaki (`tests/test_p26_perf.py`).
- Ræsing um 1,5 s að aðalvalmynd; `BootState` hleður eitt atriði per update (`states/boot.py:80–88`), 31 sprite og 33 hljóð á 0,43 s headless.
- Lykkjan þolir stór `dt`: klemmt við 0,25 s og mest 5 skref per ramma (`game.py:130`, `:150–156`).
- Vistun er atomic (`save.tmp` + `os.replace`, `meta/save.py:263–285`), skemmd skrá fer í `save.corrupt.json` (`:253–261`), `deep_merge` og `clamp` verja gegn röngum tegundum, migration-grind er til (`MIGRATIONS`, `:120`). Headless vistar aðeins í minni (`game.py:61–62`).
- Ekkert hljóðkort → null-hamur og leikurinn spilast (`audio/audio.py:96–114`; mælt, `errors_probe.txt`).
- Ekkert Windows-bundið í `solhvorf/` (grep); allar 216 `.py` skrár verkefnisins þáttast með málfræði Python 3.12 (`syntax312.py`), en aðeins 3.14 er uppsett, svo 3.12 og 3.13 eru óprófaðar í keyrslu. pygame-ce fylgir hook fyrir PyInstaller (`.venv/Lib/site-packages/pygame/__pyinstaller/hook-pygame.py`).

**Það sem vantar**

- **Minnisleki:** Boss gerist áskrifandi að `player_hit` (`entities/bosses/base.py:66–68`) og afskráir sig aðeins í `die()` (`:148`); `RunState.exit()` afskráir ekki verurnar (`states/run.py:516–523`). Hvert dauðsfall í Boss-bardaga heldur heilu runi á lífi (um 80 MB): 147 MB → 803 MB á 45 000 skrefum, lifandi `RunState` 1 → 4 (`memgrowth.txt`, `memgrowth3.txt`, `leakwho2.txt`). Ekkert próf grípur það.
- **Hik:** verstu rammar 160 og 131 ms við hæðaskipti (`RunState.load_floor` + `bake_floor`), 31–38 ms inn í baðstofu og á sigurskjá (`frametimes.txt`). Dýrasta stakt kerfi: `addons/boss_frame.py:654 _draw_gray`, 5,7 ms per ramma í Boss-innkomu og fasaskiptum (`smoke_prof_stats.txt`).
- **Gluggi:** `set_mode((1280, 720), pygame.SCALED)` (`game.py:72–75`) gefur ×1 á 2560 × 1440; ferlið er ekki DPI-meðvitað (`GetProcessDpiAwareness` = 0; 2 með `SDL_WINDOWS_DPI_AWARENESS=permonitorv2`, `display_probe.txt`, `display_probe_dpi.txt`); `pygame.display.set_icon` hvergi kallað (pygame-snákurinn); fókusmissir sleppir aðeins tökkum (`core/input.py:102`), leikurinn pásar ekki.
- **Vistun:** slóðin er afstæð við vinnumöppuna (`SAVE_PATH = "save/save.json"`, `config.py:13`); ekkert `fsync`, ekkert `save.bak.json`; skrá úr nýrri útgáfu er lesin og yfirskrifuð; `last_error` les enginn (grep): með óskrifanlega slóð spilast leikurinn og `save()` skilar `False` án þess að neitt sjáist (`errors_probe.txt`).
- **Villur:** `main.py:66–70` prentar traceback og skilar 1 án `Game.close()`, engin `logging`, enginn gluggi; mælt: villa í miðju runi með 50 silfur → 0 silfur og tóm run-saga á diski (`errors_probe.txt`). Villa í einni af 16 viðbótum fellir leikinn (`addons/__init__.py:9`, fest af `tests/test_p01_addons.py::test_addon_errors_propagate`).
- **Útgáfa og pökkun:** `VERSION = "1.0"` (`config.py:11`) birtist sem „v1.0“ í aðalvalmynd (`menu.png`) þótt repo-ið sé á `v2.2`; ekkert `pyproject.toml`, `solhvorf/__main__.py`, `LICENSE`, „Um leikinn“ né CI; `README.md` gerir ráð fyrir Python, `venv` og `pip`. Enginn getur keyrt leikinn án Python.
- **Kóði og próf:** `states/run.py` er einn klasi, 2249 línur og um 130 aðferðir; `tests/test_state_stack.py` 246 KB með 345 próf og 288 s keyrslu; þrjár prófunarskrár taka um 80% af prófatímanum (`durations_state_stack.txt`, `dur_test_scenes.txt`, `dur_test_p26_perf.txt`). Efnisskrár eru miðlægar (`ENEMY_CLASSES`, `WEAPON_CLASSES` í `combat/weapons.py:392`, töflur í `config.py`, `strings.py`, `sprites.py`): hver efnispakki áfanga 2 snerti 4–6 sameiginlegar skrár.
- **Sjálfvirk prófun:** `--smoke` drepur Bossa með `debug_boss_step()` (`states/run.py:1465–1484`) á 450 skrefa fresti og inntakið er slembið (`smoke.py`), svo enginn Boss lifir heilt mynstur í prófun.

## 3. Stórar ákvarðanir

Fyrir hverja: hvaða kostir komu til greina, hvað var valið og hvers vegna. Úttektirnar skiluðu 68 tillögum; 50 pakkar standa eftir, sumir samsettir úr tveimur eða þremur tillögum sem sögðu það sama frá ólíkum sviðum.

**S1 · Gæði eða efni fyrst?**
Kostir: (a) nýtt efni strax, því það er sýnilegast; (b) gæði og innviðir fyrst, efni svo; (c) hvort tveggja í hverri bylgju.
Valið: (b). Bylgjur 0–4 eru villur, öryggisnet, gluggi, leiðsögn, letur, skuggar, tónlist og opnunarkerfi; efnið kemur í bylgjum 5–8.
Hvers vegna: allt sem þú hefur sagt eftir spilun er villur, skýrleiki og útlit. Líkan efnisúttektarinnar sýnir auk þess að nýtt efni sem er allt opið frá byrjun er uppurið í fimmta runi (65% líkur á engu nýju í tíunda runi); það þarf að opnast í röð, og það kerfi þarf að vera til á undan efninu.

**S2 · Hvernig bæta þrír til fimm agentar við efni samhliða?**
Kostir: (a) eins og í áfanga 2: einn agent setur breytingar allra á sameiginlegar skrár saman í lok bylgju; (b) efnisskrá þar sem hver pakki á eina einingu sem leikurinn finnur sjálfur; (c) flytja allt efni sem er til í nýja uppbyggingu.
Valið: (b), `solhvorf/content/packs/` (V03). Efni sem er til er ekki flutt.
Hvers vegna: í áfanga 2 snerti hver efnispakki 4–6 sameiginlegar skrár og þurfti akkeris-commit á undan og samsetningu á eftir. (c) er áhætta án ávinnings fyrir leikmann.

**S3 · Próf sem festa fjölda.**
Kostir: (a) hver pakki breytir tölunni í prófinu sem hann rekst á; (b) prófin telja ekki lengur nákvæmlega (t.d. „að minnsta kosti 4 vopn“); (c) ein talnaskrá sem prófin lesa, og aðeins aðallotan breytir.
Valið: (c), `tests/expected_counts.py` (V05).
Hvers vegna: (a) lætur fimm agenta breyta sömu línu og gerir óvart breytingu ósýnilega; (b) veikir prófin. Með (c) er hver talnabreyting ein lína í einni skrá, í eigin commiti aðallotunnar beint á eftir commiti pakkans („V<nn>: talnaskrá“), svo `git revert` taki bæði.

**S4 · Opnanir: afrek eða tölfræðiskilyrði?**
Kostir: (a) afrek opna efni, 16 → 34 (progression-úttektin); (b) sérstök opnunarröð með skilyrðum úr tölfræði sem þegar er vistuð (efnisúttektin); (c) allt keypt fyrir silfur.
Valið: (a) og (b) sameinuð í einn pakka (V21). Leikmaðurinn sér EINN lista (afrek, hvert sýnir hvað það opnar); skilyrðin eru reiknuð úr tölfræði sem er þegar til; mest tvær opnanir eru tilkynntar per run; það sem opnaðist kemur örugglega fyrir í næsta runi. Vistun með minnst eitt run fær allt sem var til í `v2.2` opið.
Hvers vegna: tveir listar væru ringulreið, og (c) klárast á einu kvöldi eins og kaupin gera í dag (allt keypt eftir 3–11 run).

**S5 · Það sem prófin sjá á að vera það sem leikmaðurinn sér.**
Kostir: (a) nýju kerfin (hlið á efni, leiðsögn, nýir skuggar) eru af í prófum og `--smoke`, svo ekkert sem er til breytist; (b) þau eru á alls staðar og öll próf sem rekast á þau fá ný vænt gildi; (c) blanda.
Valið: (c). Hlið á efni eru af í `--smoke` (próf festa atburðarás þess) en nýr rofi `--fresh` og próf með `gating=True` keyra leikinn eins og nýr leikmaður sér hann, og hliðið eftir hverja bylgju keyrir hvort tveggja. Nýju skuggarnir (V14) eru sjálfgefnir alls staðar, líka headless.
Hvers vegna: bæði villan í Jólakettinum og villan í Skottu lifðu af 2500 próf vegna þess að leikurinn sem prófin sáu var ekki sá sem þú spilaðir.

**S6 · Hvernig er leikurinn spilaður án manneskju?**
Kostir: (a) bæta botinn í `--smoke`; (b) nýr bot við hliðina, `--smoke` óbreytt; (c) aðeins invariant-athuganir.
Valið: þrjú lög. (1) `--smoke` óbreytt, en með invariant-athugunum og nýjum ham, „umsátur“, þar sem Bossar lifa alla fasa (V06). (2) Heiðarlegur bot í `solhvorf/sim/` sem les viðvaranir og klárar hæðir, fjögur vopn og þrjú færnistig (V17). (3) Mælingar og markgildi (V27).
Hvers vegna: próf festa atburðarás `--smoke`, svo (a) myndi fella þau öll. Í dag eru 60 af 70 drápum botsins bein dráp og enginn Boss fer úr fyrsta fasa.

**S7 · Hver breytir tölum leiksins?**
Kostir: (a) botinn stillir allt eftir markgildum; (b) engu er breytt án manneskju; (c) botinn stillir nýtt efni, eldri tölur bíða mældrar mannlegrar spilunar.
Valið: (c).
Hvers vegna: í áfanga 2 tapaði botinn engu lífi, og festa sem var villa í leiknum var skráð sem vangeta botsins. Spilunarskráin (frá bylgju 5, V27) og `PLAYTEST.md` (V49) safna gögnum um þína spilun, og eftir v3 breytir lota „v3.1“ tölum úr v2 eftir þeim (10. kafli).

**S8 · Glugginn.**
Kostir: (a) halda `pygame.SCALED` og laga DPI; (b) eigin heiltöluskölun af 640 × 360; (c) stækkanlegur gluggi með brotaskölun.
Valið: (b) (V09), með DPI-vitund, gluggatákni, fullscreen sem sjálfgildi í nýrri vistun og pásu þegar glugginn missir fókus.
Hvers vegna: (a) gefur ×1 af 1280 × 720 á bæði 1080p og 1440p, þ.e. lítinn glugga eða loðna mynd; 640 × 360 sinnum þrír er nákvæmlega 1080p. (c) gefur ójafna pixla.

**S9 · Letur og viðmót.**
Kostir: (a) halda `freesansbold` og laga bil; (b) pixel-letur teiknað í kóða, allt viðmót á 2 px neti.
Valið: (b) (V13). V13 á allt viðmótið ein í sinni bylgju og kemur á undan öllum pökkum sem breyta skjám.
Hvers vegna: sléttað kerfisletur ofan á pixel art er stærsta „frumgerðar“-merkið í viðmótinu (á Game over stendur „LJÓSIÐ SLOK KNAÐI“), og með heiltöluskölun verður það ójafnt nema það sé á sama neti og heimurinn.

**S10 · Skuggar.**
Kostir: (a) láta P30 duga (mjúkar brúnir sem fylgja reitanetinu); (b) rúmfræðilegur skuggamaski og könnunarminni í pixlum.
Valið: (b) (V14), sjálfgefið alls staðar; reitaleiðin lifir sem varaleið til samanburðar. Rökfræði ljóssins breytist ekki.
Hvers vegna: þetta er eina sjónræna kvörtun þín, og frumgerð úttektarinnar kostar 0,5–1,3 ms til viðbótar af 16,6.

**S11 · Tónlist.**
Kostir: (a) engin tónlist, betri drón; (b) tónlist búin til í kóða: sequencer og fimm hljóðfæri, stofnar reiknaðir fyrirfram.
Valið: (b) í tveimur skrefum: V15 smíðar kerfið og tvö lög; V30 hin sjö og stingers, eftir að þú hefur hlustað.
Hvers vegna: „tónlistin“ í dag er þrír sínusar undir 131 Hz, sem heyrast ekki í fartölvuhátölurum. Enginn agent heyrir, svo þú þarft að dæma lögin tvö áður en hin eru samin. Svarir þú ekki á stoppinu gildir tillagan og V30 er smíðaður eftir reglum V15.

**S12 · Erfiðleikastig.**
Kostir: (a) létt, venjulegt, erfitt; (b) Skammdegi 1–10; (c) Skammdegi 1–13, einn jólasveinn og ein regla per stig.
Valið: (c) (V26). Öll þrettán stigin eru smíðuð í bylgju 5; stig 7–13 fara aðeins út ef skurðarröðin í 9. kafla nær lið 8.
Hvers vegna: sveinarnir eru þrettán og átta þeirra eru ónotaðir í leiknum; ein regla per stig fylgir stoðinni „verurnar eru reglurnar“. (a) segir leikmanninum ekkert nýtt.

**S13 · Vistun í miðju runi („Halda áfram“).**
Kostir: (a) mynd af runinu vistuð við hver hæðaskil; (b) ekki með.
Valið: (b). Það er í „Viljandi EKKI með“ í 1. kafla: segðu til ef þú vilt það; þá bætist pakki við.
Hvers vegna: tvær úttektir lögðu þetta til og báðar settu það í „skorið fyrst“. Það er stórt, snertir aðalvalmynd, vistun og hvert kerfi sem á ástand í runi, run er 15–20 mínútur, og silfri er bjargað við hrun (V18).

**S14 · Annað sem er ekki með, þótt úttektirnar hafi lagt það til.**
Handsmíðuð kennsluhæð: leiðsögnin í V10 og dauðaskjárinn í V20 kenna leikinn í leiknum sjálfum. „Nótt dagsins“ og Bónir Ömmu: skila minna en þau kosta. Varabiome (Hrunakirkja) og val milli leiða: dýrast af öllu efninu og háð þremur öðrum pökkum. Enska í leiknum: 433 strengir og háð markhópi; hún er í „Viljandi EKKI með“ (1. kafli), og README verður á ensku (V48).

**S15 · Pökkun.**
Kostir: PyInstaller (onedir eða onefile), Nuitka, cx_Freeze, Briefcase, embeddable Python með zip, pygbag (vefur).
Valið: PyInstaller onedir, zippað (V31), í bylgju 6 svo þú fáir `.exe` til að prófa á fartölvunni áður en efnisbylgjunum lýkur. Tólið er utan leiksins og fer í sér-venv: ákvörðun þín (nr. 4).
Hvers vegna: eina þroskaða leiðin með pygame-ce (hook fylgir safninu), þarf engan C-þýðanda, og onedir fær færri rangar vírusviðvaranir en onefile.

**S16 · Fyrsta run nýrrar vistunar.**
Kostir: (a) allt nýtt efni sem er opið birtist strax; (b) fyrsta runið er kjarninn eins og í dag, og það sem velur á milli kosta (Krossgötur, Elite-afbrigði, óvættaval, sniðmát herbergja, varabossar, nýir atburðir) byrjar í öðru runi.
Valið: (b) (ritari efnisins lagði það til; `world/variety.py`, V25). Eitt frávik: reglur sjálfgefnu Elite-anna þriggja (Móri, Vatnanykur, Leppalúði; V25) gilda frá fyrsta runi, því það eru Elite-in sem nýr leikmaður mætir hvort sem er.
Hvers vegna: fyrsta runið er kennslan, og fleiri kostir þar drekkja henni. Auk þess festa um tuttugu próf hegðun nýrrar vistunar (hvaða Elite, hvaða pool, hvar kistan er); með (a) þyrfti að breyta þeim, sem 7. kafli leyfir ekki. `--smoke` fær allt þetta frá öðru runi, og `--fresh` sýnir það eins og nýr leikmaður sér það. Heiðarlegi botinn byrjar hvert run á nýrri vistun, svo hliðið keyrir hann líka með `--veteran` (vistun með einu loknu runi) frá bylgju 5; annars spilaði hann aldrei efnið sem velur á milli kosta.

## 4. Tækni sem pakkarnir deila

Sex atriði gera 3–5 `coder`-agentum kleift að vinna samhliða án þess að rekast á. Flest verða til í bylgju 1 og 2 og gilda um alla pakka eftir það.

**Efnisskráin (V03).** `solhvorf/content/__init__.py` hefur klasann `Registry` og `load_all()`, sem finnur einingarnar í `solhvorf/content/packs/` (í stafrófsröð, með `pkgutil` eins og viðbæturnar) og kallar á `register(reg)` í hverri. `load_all()` keyrir einu sinni, áður en nokkur eining les töflurnar (hvar og hvernig stendur í V03). Efnispakki á eina einingu, `solhvorf/content/packs/v<nn>_<heiti>.py`, og skráir þar verur, vopn, rúnir, Bossa, afrek, hljóð, strengi, sprites, config-gildi og vistunarlykla. Skráningin skrifar í töflurnar sem eru til (`config.ENEMIES`, `ENEMY_CLASSES`, `strings`, `EXTRA_SPRITES`, …) og kastar `ValueError` ef auðkenni eða lykill er þegar til. Hver skráning tekur `unlock=None`: auðkenni afreksins sem opnar efnið (framfylgt frá V21). `reg.enemy` og `reg.boss` taka líka `card=(titill, lína)`, regluspjaldið sem V10 sýnir þegar veran eða Bossinn birtist fyrst; skráning án `card` kastar `ValueError`, og aðallotan skrifar textana (ákvörðun 8). Efni sem er til í dag er ekki flutt.

**Talnaskráin (V05).** `tests/expected_counts.py` geymir væntu gildin sem próf festa (vopn, rúnir, afrek, hljóð, agnir, Bossar, útgáfa vistunar og fleira; fullur listi í 7. kafla). Prófin bera áfram saman nákvæmlega, en lesa töluna þaðan. Aðeins aðallotan breytir skránni (undantekning frá reglu 1 í `CLAUDE.md`, viðauki A): eitt commit per pakka, „V<nn>: talnaskrá“, beint á eftir commiti pakkans, með ástæðunni. Sé pakkinn tekinn til baka er talnaskrár-commit hans tekið til baka í sama skrefi.

**Vistun (V08).** `version` 2 er eina útgáfuhækkunin í áætluninni. Nýir lyklar eru skráðir með `reg.save_default(slóð, gildi)`, þar sem slóðin er tuple, t.d. `("settings", "mono")`; `deep_merge` fyllir þá inn í eldri skrár án nýrrar útgáfu, svo enginn pakki eftir bylgju 2 breytir `meta/save.py`. Vistunin flyst í notendamöppu (`%APPDATA%\Solhvorf` á Windows); mappan `save/` í verkefninu er afrituð þangað einu sinni og er sjálf aldrei færð né breytt. Próf og tól setja `SOLHVORF_HOME` á `build/test_home/<pid>` (innan verkefnismöppunnar) og lesa aldrei `save/`.

**Eigendur sameiginlegra skráa.** Engir tveir pakkar í sömu bylgju breyta sömu skrá. Kjarnaskrár sem fleiri en einn pakki þarf í sömu bylgju eiga einn eiganda (taflan í 5. kafla); hinir skila breytingunni sem nákvæmum kóðabút (taflan yfir kóðabúta í 5. kafla sýnir hver sendir og hver tekur við). Eigandinn setur aðeins inn bút sem pakkalýsingin skilgreinir orðrétt (viðmót og kóði í 6. kafla), og sá bútur fylgir commiti eigandans. Alla aðra búta setur samsetningar-`coder` inn eftir að allir pakkar bylgjunnar hafa skilað: pakka fyrir pakka, hvern í merktan kafla (`# ── V<nn> ──`), og eftir hvern pakka afritar hann sameiginlegu skrárnar í `build/integration/v3-b<n>/<skref>/` (sama aðferð og í áfanga 2, `POLISH.md`). Þannig commitar aðallotan hvern pakka sér með sínum línum, og `git revert` á einum pakka tekur aðeins hans; ekkert gagnvirkt git. Í pakkalýsingunum eru slíkar skrár merktar „sameiginlegar“.

**Tölur sem leggjast saman.** `RunState.base_stat` beitir flíkum, svo rúnum, svo viðbótum (`states/run.py:566–572` við `v2.2`). „a → b“ í töflum pakkanna þýðir margföldun (b/a) nema `set` sé skrifað. Skammdegi (V26) breytir GRUNNGILDI tölu, ekki með `modify_stat`: `RunState.base_stat` kallar fyrst á `skammdegi.value(stig, nafn, base)` og beitir svo flíkum, rúnum og viðbótum, svo rúnir eins og Ing og Perð leggjast ofan á Skammdegi. Viðbætur sem breyta sama pool (`modify_stat("fight_pool")`) keyra í föstu `order`: óvættaval V29 (`v29_verur`, `order = 80`) á undan Skammdegi (`skammdegi`, `order = 90`), svo Skammdegi bætir Stúfi við eftir valið. Invariant I10 ber verur bardagans saman við raunverulegt pool hans eftir krókana, ekki við `run.fight_pool()`.

**Nöfn.** Commit: „V<nn>: <heiti>“ og „V<nn>: talnaskrá“. Próf: `tests/test_v<nn>_<heiti>.py`. Senur: `solhvorf/scenes/v<nn>_<heiti>.py`. Viðbætur með sjónræn lög: `solhvorf/addons/`. Tag eftir hlið bylgju n: `v3-b<n>` (bylgja 0: `v2.3`). Bylgjur 4, 7 og 10 fá bæði `v3-b4`, `v3-b7` og `v3-b10` og áfangatögin `v3-alpha`, `v3-beta` og `v3`.

**Áður en bylgja 0 hefst** uppfærir aðallotan `CLAUDE.md` fyrir v3 (listinn yfir reglurnar sem breytast er í viðauka A): kaflinn „Það sem prófin festa“ skiptist í „hegðun sem á að haldast“ og „fjöldi sem breytist í talnaskránni“; vistunarsniðið má fara í `version` 2; ný hljóð-id, vopn, rúnir, Bossar og afrek eru leyfð; nýir rofar bætast við „Leyfðar viðbætur við skipanalínuna“: `--invariants`, `--smoke-seed`, `--smoke-siege`, `--smoke-nodraw`, `--play` (með `--play-report`, `--min-wins`, `--runs-per-weapon`, `--veteran` og `--boss`), `--fresh`, `--skammdegi`, `--audio-dump`, `--benchmark … --audio`, `--selfcheck`, `--report`, `--practice` og `--replay` (fullur listi með umhverfisbreytum í viðauka A, lið 11); hliðið fær nýju skrefin.

## 5. Bylgjur

Ellefu bylgjur (0–10), 50 pakkar, þrír til fimm `coder`-agentar samtímis í hverri bylgju. Leikurinn er betri og spilanlegur eftir hverja bylgju, og áætlunin skiptist í þrjá áfanga sem hver um sig er útgáfa sem má hætta við:

- **Áfangi A, „Traustur“ (bylgjur 0–4, 22 pakkar, tag `v3-alpha`):** leikurinn sem er til, án festu og þagnar, í réttum glugga, með leiðsögn, eigin letri, sléttum skuggum, tónlist, lokaskjá og opnunum.
- **Áfangi B, „Djúpur“ (bylgjur 5–7, 14 pakkar, tag `v3-beta`):** nýtt efni sem opnast í röð, Skammdegi, fyrri varabossinn, og `.exe` sem aðrir geta keyrt.
- **Áfangi C, „Fágaður“ (bylgjur 8–10, 14 pakkar, tag `v3`):** seinni varabossinn, Sagnakver, stýripinni, saga í myndum, jafnvægi nýja efnisins, útgáfa.

Sé ákvörðun 2 A eða B lýkur keyrslan með útgáfubylgju á eftir bylgju 4 eða 7: V48 (án ensks README) og lokahliðið úr V50 (B1, B2, B4, B5, B7 og B9, og með B líka B3, lokasmíð `.exe`). Tagið verður þá `v3-alpha` eða `v3-beta` í stað `v3`.

| Bylgja | Pakkar (stærð) | Eftir bylgjuna |
|---|---|---|
| **0 · Bráðalagfæringar** (`v2.3`) | V01 Herbergisreglan (S) · V02 Lekinn og varðhundurinn (M) · V12 Skyndilagfæringar á útliti (S) | Enginn bardagi getur fest: Skotta fer ekki út úr læstu herbergi, og bardagi án framvindu leysist sjálfur. Minnið vex ekki milli runs. Sunna er ekki lengur gulhvít klessa í eigin lampaljósi, svellið í sal Jólakattarins les ekki sem skákborð, og aðalvalmyndin sýnir „v2.3“. Annars er þetta leikurinn eins og hann er. Skriftur úttektarinnar sem pakkar nota fara í `tools/v3/` (V02), og sé ákvörðun 1 já fær kennarinn nýja zip-skrá |
| **1 · Grunnur** | V03 Efnisskrá (M) · V04 Skipting `run.py` (M) · V05 Prófainnviðir (M) · V06 Invariants, mörg seeds og umsátur (L) · V07 Hljóðstjórn lagfærð (M) | Ekkert nýtt að sjá, en þrennt að heyra (Boss-innkoman klippist ekki lengur). Hliðið grípur villur af tagi Jólakattarins og Skottu, hver Boss lifir alla fasa í prófun, og öll prófin keyra á um tveimur mínútum |
| **2 · Fyrsta sýn** | V08 Vistun v2 (M) · V09 Glugginn (M) · V10 Leiðsögn og svörun (M) · V11 Sunna lifnar við (L) | Leikurinn fyllir skjáinn með skörpum pixlum og eigin tákni og pásar við Alt+Tab. Ábendingar koma þegar þeirra er þörf, regluspjald útskýrir Skuggabaldur, og Sunna snýr sér að bendlinum með vopnið í hendi |
| **3 · Mynd og hljóð** | V13 Pixel-letur og viðmótskerfi (L) · V14 Sléttir skuggar (L) · V15 Tónlist I (L) · V16 Endurblöndun hljóða (M) · V17 Heiðarlegur bot (L) | Allt viðmót í eigin letri á sama neti og heimurinn; skuggar fylgja veggjum, ekki reitum; tónlist í valmynd og á fyrstu hæð; högg heyrast betur en sveiflur. Bot klárar hæðir heiðarlega |
| **4 · Skjáirnir og ástæðan til að spila aftur** (`v3-alpha`) | V18 Villur drepa ekki hljóðlaust (M) · V19 Valmyndir og stillingar (M) · V20 Lokaskjár (M) · V21 Opnanir (L) · V22 Hljóð fyrir það sem þegir (M) | Dauðaskjárinn segir hvað drap þig og hvað er næst, einn takki byrjar nýtt run, afrek opna efni, valmyndir virka með mús og örvum, og villa vistar silfrið og skrifar skýrslu í stað þess að loka glugganum |
| **5 · Efni I: build og ákvarðanir** | V23 Rúnir og bandrúnir (L) · V24 Krossgötur (M) · V25 Elite-afbrigði (M) · V26 Skammdegi (L) · V27 Mælingar og markgildi (M) | Rúnir vinna saman, val milli hæða hefur kostnað, hver Elite hefur reglu, og eftir sigur opnast Skammdegi með þrettán stigum. Sigurhlutfall botsins per vopn og færnistig er mælt við hvert hlið, og spilunarskráin geymir hvert run sem þú spilar |
| **6 · Efni II: nýtt að sjá** | V28 Þrjú ný vopn (L) · V29 Sex nýjar verur og óvættaval (L) · V30 Tónlist II (L) · V31 Pökkun (M) · V32 Herbergi með lögun (L) | Sjö vopn með ólíkan leikstíl, nýjar verur sem skiptast á milli runs, herbergi með lögun, lag á hverri hæð og í hverjum Boss-bardaga, og `SOLHVORF.exe` sem keyrir án Python |
| **7 · Stórt efni og saga** (`v3-beta`) | V33 Bossar teiknaðir (L) · V34 Djákninn á Myrká (L) · V36 Amma talar og endirinn (L) · V37 Raddir vera og Bossa (L) | Bossarnir hreyfast, Djákninn getur komið í stað Nátttröllsins, Amma bregst við síðasta runi, leikurinn hefur eftirmála og sannan endi, og hver vera hefur sína rödd |
| **8 · Dýpt og stjórntæki** | V35 Lagarfljótsormurinn (L) · V38 Sagnakver (L) · V39 Atburðir og fundir (M) · V40 Stýripinni og endurkortlagning (L) · V42 Verur teiknaðar (L) | Annar varaboss (Ormurinn í stað Jólakattarins), Sagnakverið fyllist af því sem þú hefur séð, verurnar hreyfast, og leikinn má spila með stýripinna |
| **9 · Fínpússun** | V41 Saga í myndum (M) · V43 Nesti og ullarlitir (M) · V44 Seed, endurspilun og spilunarskrá (M) · V45 Umhverfishljóð og staðsett hljóð (M) · V46 Game feel II og minna svart (M) | Sagan er sögð í myndum, silfur skiptir máli eftir að allt er keypt, seed má slá inn, og villu sem þú lendir í má endurspila |
| **10 · Útgáfa** (`v3`) | V47 Jafnvægi nýja efnisins (M) · V48 Útgáfuumgjörð (S) · V49 Mannleg prófun (S) · V50 Lokayfirferð og útgáfa (M) | Nýja efnið stillt eftir markgildum, útgáfa 3.0.0 með „Um leikinn“, ensku README, prófunarleiðbeiningum og lokasmíð `.exe` |

### Eigendur sameiginlegra skráa

Taflan sýnir hvaða pakki á hverja kjarnaskrá í hverri bylgju (búin til vélrænt úr skráalistum pakkanna; slóðir afstæðar við `solhvorf/` nema `main.py` og `pyproject.toml`). Aðeins eigandinn breytir skránni í bylgjunni; aðrir pakkar sömu bylgju skila breytingum sínum á hana sem kóðabút. Eigandinn setur aðeins inn búta sem pakkalýsingin skilgreinir orðrétt; alla aðra búta, og búta á skrá sem enginn á í bylgjunni, setur samsetningar-`coder` inn eftir að allir pakkar bylgjunnar hafa skilað (4. kafli). Engin skrá hefur tvo eigendur í sömu bylgju.

| Skrá | 0 | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 | 9 | 10 |
|---|---|---|---|---|---|---|---|---|---|---|---|
| `config.py` | V02 |  | V08 |  |  |  | V31 |  | V40 |  |  |
| `strings.py` | V02 | V06 |  | V13 | V19 |  |  |  |  |  |  |
| `__init__.py` |  |  |  |  |  |  | V31 |  |  |  |  |
| `__main__.py` |  |  |  |  |  |  | V31 |  |  | V44 |  |
| `main.py` |  | V06 | V09 | V17 | V18 |  | V31 |  |  |  |  |
| `game.py` | V02 | V06 | V09 | V15 | V18 |  |  |  | V40 | V44 |  |
| `core/events.py` | V02 |  |  |  | V18 |  |  |  |  |  |  |
| `core/input.py` |  |  | V09 |  | V19 |  |  |  | V40 |  |  |
| `states/run.py` | V02 | V04 | V10 | V14 | V20 |  | V32 | V34 | V40 | V41 |  |
| `states/run_boss.py` |  | V04 |  |  |  |  |  | V34 |  |  |  |
| `states/run_rooms.py` |  | V04 | V10 |  |  | V25 |  |  |  |  |  |
| `states/run_feel.py` |  | V04 | V10 |  |  |  |  |  |  | V46 |  |
| `states/hub.py` |  |  |  | V13 | V21 |  | V28 |  | V40 | V46 |  |
| `render/assets.py` |  |  |  | V13 |  |  |  |  |  |  |  |
| `render/lighting.py` |  |  |  | V14 |  |  |  |  |  |  |  |
| `ui/layout.py` |  |  | V10 | V13 | V20 |  | V28 |  | V38 | V41 |  |
| `ui/hud.py` |  |  | V10 | V13 |  |  |  |  | V40 | V46 |  |
| `meta/save.py` |  |  | V08 |  |  |  |  |  |  |  |  |
| `content/__init__.py` |  | V03 | V08 |  | V21 |  |  |  |  |  |  |
| `audio/audio.py` |  | V07 | V09 | V15 | V22 |  | V30 | V37 |  | V45 |  |
| `audio/sounds.py` |  |  |  | V16 | V22 |  | V30 |  |  |  |  |
| `addons/__init__.py` |  |  |  |  | V18 |  |  |  |  |  |  |
| `entities/enemies/base.py` |  | V06 |  |  |  |  |  | V37 | V42 |  |  |
| `entities/bosses/base.py` |  |  |  |  |  |  |  | V33 |  |  |  |
| `pyproject.toml` |  | V05 |  |  |  |  | V31 |  |  |  |  |

Skrár sem fá kóðabút: hver sendir, hver tekur við. Taflan er búin til vélrænt úr S-línum pakkanna og nær líka yfir skrár utan kjarnans hér að ofan; „samsetning“ þýðir að enginn pakki bylgjunnar á skrána.

| Bylgja | Skrá | Sendir kóðabút | Tekur við |
|---|---|---|---|
| 0 | `config.py` | V01 | V02 |
| 0 | `states/run.py` | V01, V12 | V02 |
| 1 | `main.py` | V07 | V06 |
| 1 | `config.py` | V07 | samsetning |
| 1 | `game.py` | V03, V07 | V06 |
| 1 | `states/run.py` | V07 | V04 |
| 1 | `strings.py` | V07 | V06 |
| 1 | `tests/conftest.py` | V03 | samsetning |
| 2 | `addons/atmosphere.py` | V11 | samsetning |
| 2 | `audio/audio.py` | V10 | V09 |
| 2 | `game.py` | V08 | V09 |
| 2 | `meta/save.py` | V09 | V08 |
| 2 | `states/run.py` | V09 | V10 |
| 2 | `ui/hud.py` | V08 | V10 |
| 3 | `main.py` | V15 | V17 |
| 3 | `states/hub.py` | V15 | V13 |
| 3 | `states/main_menu.py` | V15 | V13 |
| 3 | `states/pause.py` | V15 | V13 |
| 4 | `main.py` | V21 | V18 |
| 4 | `audio/audio.py` | V18 | V22 |
| 4 | `combat/collision.py` | V19 | samsetning |
| 4 | `game.py` | V19, V21 | V18 |
| 4 | `states/achievements.py` | V19 | V21 |
| 4 | `states/game_over.py` | V21 | V20 |
| 4 | `states/hub.py` | V19, V20, V22 | V21 |
| 4 | `states/merchant.py` | V22 | V19 |
| 4 | `states/pause.py` | V20, V22 | V19 |
| 4 | `states/run.py` | V18, V22 | V20 |
| 4 | `states/run_feel.py` | V22 | samsetning |
| 4 | `states/run_rooms.py` | V22 | samsetning |
| 4 | `states/victory.py` | V21 | V20 |
| 4 | `ui/hud.py` | V21 | samsetning |
| 4 | `ui/layout.py` | V19, V21 | V20 |
| 5 | `main.py` | V26 | samsetning |
| 5 | `addons/haunts.py` | V26 | samsetning |
| 5 | `entities/bosses/base.py` | V26 | samsetning |
| 5 | `entities/enemies/base.py` | V25, V26 | samsetning |
| 5 | `entities/player.py` | V23 | samsetning |
| 5 | `entities/props.py` | V24 | V23 |
| 5 | `game.py` | V27 | samsetning |
| 5 | `qa/invariants.py` | V26 | samsetning |
| 5 | `states/merchant.py` | V26 | V24 |
| 5 | `states/pause.py` | V26 | samsetning |
| 5 | `states/run.py` | V23, V25, V26 | samsetning |
| 5 | `states/run_feel.py` | V26 | samsetning |
| 5 | `states/run_rooms.py` | V23, V24, V26 | V25 |
| 5 | `states/stats.py` | V26 | samsetning |
| 5 | `ui/layout.py` | V23 | samsetning |
| 5 | `world/spawner.py` | V26 | samsetning |
| 6 | `entities/player.py` | V32 | V28 |
| 6 | `game.py` | V28 | samsetning |
| 6 | `qa/invariants.py` | V32 | samsetning |
| 6 | `qa/siege.py` | V28 | samsetning |
| 6 | `sim/bot.py` | V28 | samsetning |
| 6 | `strings.py` | V28 | samsetning |
| 6 | `tests/test_state_m9.py` | V30 | samsetning |
| 7 | `addons/show_jolakottur.py` | V34 | V33 |
| 7 | `addons/show_natttroll.py` | V34 | V33 |
| 7 | `entities/bosses/base.py` | V37 | V33 |
| 7 | `qa/siege.py` | V34 | samsetning |
| 7 | `sim/harness.py` | V34 | samsetning |
| 7 | `sim/play.py` | V34 | samsetning |
| 7 | `states/run.py` | V37 | V34 |
| 7 | `states/run_feel.py` | V37 | samsetning |
| 7 | `states/run_rooms.py` | V37 | samsetning |
| 7 | `tests/test_state_m9.py` | V37 | samsetning |
| 8 | `addons/events.py` | V38 | V39 |
| 8 | `addons/galdravedur.py` | V38 | samsetning |
| 8 | `addons/moods.py` | V38 | samsetning |
| 8 | `addons/staves.py` | V38 | samsetning |
| 9 | `config.py` | V45 | samsetning |
| 9 | `core/input.py` | V44 | samsetning |
| 9 | `entities/enemies/base.py` | V45 | samsetning |
| 9 | `game.py` | V41 | V44 |
| 9 | `meta/stats.py` | V44 | samsetning |
| 9 | `render/assets.py` | V43 | samsetning |
| 9 | `render/fx.py` | V41 | V46 |
| 9 | `states/game_over.py` | V44 | V41 |
| 9 | `states/hub.py` | V41 | V46 |
| 9 | `states/run.py` | V45 | V41 |
| 9 | `states/run_feel.py` | V45 | V46 |
| 9 | `tests/test_state_m9.py` | V45 | samsetning |
| 10 | `__main__.py` | V49 | samsetning |
| 10 | `content/__init__.py` | V47 | samsetning |
| 10 | `game.py` | V49 | samsetning |
| 10 | `sim/harness.py` | V49 | V47 |
| 10 | `states/run_boss.py` | V49 | samsetning |

### Áður en bylgja hefst

1. Hafi stopp verið á undan les aðallotan fyrst kaflann „Svör notanda (bylgja n)“ efst í `PROGRESS.md` og skráir hvert svar sem ákvörðun; auð svarlína þýðir að tillagan gildir.
2. Efni sem pakkar bylgjunnar þurfa en `coder` skrifar ekki (nótur laga, línur Ömmu, regluspjöld, textar Sagnakvers, línur atburða) skrifar aðallotan í `tools/v3/efni_V<nn>.md` og committar áður en `coder` er kallaður. Pakkinn les þaðan, og próf hans fellur á færslu sem vantar.
3. Aðallotan skrifar verklýsingu handa hverjum `coder` upp úr pakkanum (6. kafli) og ræsir alla pakka bylgjunnar samtímis.

### Hliðið eftir hverja bylgju

Aðallotan keyrir það sjálf þegar bylgjan er komin saman. Bylgja sem stenst ekki fær eina leiðréttingarumferð; pakki sem stenst þá ekki er tekinn til baka með `git revert` og skráður í `PROGRESS.md`. Pakki á listanum „aldrei skorið“ (9. kafli) fær tvær leiðréttingarumferðir. Standist hann þá ekki er hann EKKI tekinn til baka: aðallotan skráir fallið í `PROGRESS.md`, liðurinn sem féll verður viðvörun í síðari hliðum og vinnan heldur áfram. Fall prófs sem er til, invariant-brot og festa verða þó aldrei viðvörun: standist slíkur pakki þau ekki eftir tvær umferðir er bylgjan stöðvuð. „Bylgjan stöðvuð“ merkir að lotan skrifar stöðuna efst í `PROGRESS.md`, pushar og endar eins og á stoppi; næsta lota byrjar þar.

1. Öll próf græn (frá bylgju 1 með `tools/run_tests.py`, sem keyrir ÖLL prófin samhliða).
2. `python main.py --smoke 1800` skilar 0.
3. `python main.py --smoke 30000 --smoke-report --invariants` skilar 0 (frá bylgju 1): ekkert brot á reglu í `raise`-ham, enginn Boss utan salar, engin vera föst, enginn bardagi án framvindu. Brot á reglu í `collect`-ham fella ekki hliðið; þau eru talin í skýrslunni og skráð í `PROGRESS.md`. Aðallotan færir reglu í `raise` þegar hún hefur verið hrein í heila bylgju (V06), og I03 (Sunna ekki í vegg) fer í `raise` í upphafi bylgju 5, þegar nýjar þvingaðar hreyfingar bætast við (ýtt, dregið, borið).
4. Fuzz yfir 20 seeds (`tools/fuzz.py --seeds 20 --steps 6000`) og umsátur allra Bossa (`--smoke <12 000 × B> --smoke-siege --smoke-report --invariants`, þar sem B er fjöldi Bossa í `BOSSES`: 36 000 skref til og með bylgju 6, 48 000 í bylgju 7 og 60 000 frá bylgju 8): hver Boss notar öll mynstur sín og fellur af damage í öllum fösum (frá bylgju 1).
5. `python main.py --play --runs-per-weapon 4 --skill godur --weapon all --garments all --min-wins 1 --play-report` (4 run á vopn: 16 með fjórum vopnum, 28 með sjö frá bylgju 6): heiðarlegi botinn vinnur minnst eitt run með hverju vopni (frá bylgju 3). Frá bylgju 5 er keyrt bæði á nýrri vistun og með `--veteran` (vistun með einu loknu runi, svo það sem velur á milli kosta sé virkt, S16), og krafan á við bæði; auk þess skilar `tools/balance.py gate` töflunni yfir sigurhlutfall (8.5). Falli AÐEINS sigrafjöldinn er keyrt einu sinni enn með öðrum seeds (`--seed-base 1100`); falli hann aftur fær bylgjan leiðréttingarumferð (tvær ef pakkinn er á listanum „aldrei skorið“), og standist hún ekki er fallið skráð í `PROGRESS.md` sem mæling og krafan verður viðvörun, ekki revert. Föst run, brot, `watchdog` og `error` fella alltaf.
6. `python main.py --smoke 30000 --fresh` skilar 0: leikurinn eins og nýr leikmaður sér hann, með hliðum á efni (frá bylgju 4).
7. `python main.py --benchmark --headless`: meðalrammi ≤ 16,6 ms. Frá bylgju 3 líka `python main.py --benchmark --headless --audio` (mixer með dummy-rekli, tónlist virk og lög smíðuð í keyrslunni): meðalrammi ≤ 16,6 ms og 99. hundraðshluti ≤ 25 ms.
8. Minni eftir 45 000 smoke-skref undir 250 MB, mælt með `tools/v3/memgrowth.py` (frá bylgju 0; nú 803 MB).
9. Senumyndir teknar og bornar saman við myndirnar frá því fyrir bylgjuna; aðallotan skoðar ræmur allra pakka sem teikna. Hönnunarskjal kennarans er ekki í hliðinu (7.3).
10. Hver pakki committaður sér („V<nn>: <heiti>“), og breyting hans á talnaskránni í næsta commiti („V<nn>: talnaskrá“); tag (bylgjur 4, 7 og 10 fá líka áfangatagið), push, kaflinn „v3“ í `PROGRESS.md` uppfærður.
11. Frá bylgju 6, ef ákvörðun 4 er já: `python tools/build_exe.py` skilar 0 (`--selfcheck` og `--smoke 1800` á `.exe`).

### Þar sem þú kemur að (ef þú samþykkir ákvörðun 3)

Á hverju stoppi skrifar aðallotan kaflann „Svör notanda (bylgja n)“ efst í `PROGRESS.md`: spurningarnar, auðar svarlínur og fullar slóðir skránna sem þú átt að hlusta á eða spila. Hún pushar og lýkur lotunni án þess að bíða. Þú fyllir línurnar út og ræsir næstu lotu, sem les kaflann fyrst; auð lína þýðir að tillagan gildir.

Ný vistun: `set SOLHVORF_HOME=%TEMP%\solhvorf_ny` á undan `.venv\Scripts\python main.py` (í cmd). Án þess opnast þín eigin vistun, og leikurinn ræsist í fullscreen aðeins þegar engin vistun finnst (V08, V09). Sé fartölvan önnur vél en þróunarvélin: `git clone`, `python -m venv .venv` og `.venv\Scripts\python -m pip install -r requirements.txt` (skipanirnar standa líka í `PROGRESS.md`).

| Hvenær | Hvað | Hvernig | Tími |
|---|---|---|---|
| Eftir bylgju 2 | Opna leikinn á fartölvunni: er myndin skörp, fyllir hún skjáinn, virkar Alt+Tab? Hlusta á frumgerð tónlistarinnar og hljóðin eins og þau eru: er stíllinn réttur áður en bylgja 3 semur lögin? | Ný vistun við fyrstu ræsingu. Frumgerðin er í `build/v3/b/wav/` á þróunarvélinni; hljóðin skrifar aðallotan með `--audio-dump build/audio/stopp2` og skráir slóðirnar í `PROGRESS.md` | 25 mín |
| Eftir bylgju 4 (`v3-alpha`) | Spila tvö run frá nýrri vistun og eitt á eigin vistun; hlusta á lögin tvö | Ný vistun eins og eftir bylgju 2; eigin vistun án `SOLHVORF_HOME`. Lögin: `--audio-dump build/audio/stopp4`, slóðirnar í `PROGRESS.md` | 30 mín |
| Eftir bylgju 7 (`v3-beta`) | Keyra `.exe` á vél án Python; spila með nýja efninu | `dist/SOLHVORF-<útgáfa>-win64.zip` (slóðin í `PROGRESS.md`) afþjappað á vélinni og `SOLHVORF.exe` ræst; sé ákvörðun 4 nei, úr kóða eins og eftir bylgju 2 | 30–60 mín |
| Eftir bylgju 10 | Fara eftir `PLAYTEST.md` | `PLAYTEST.md` í rót verkefnisins; lokasmíðin `dist/SOLHVORF-3.0.0-win64.zip` | 60 mín |

## 6. Verkpakkar V01–V50

Hver pakki hefur sama snið: markmið, nákvæmlega hvað verður til, skrár, próf sem fá nýtt vænt gildi, viðmið sem hægt er að staðfesta án manneskju, hvað er ekki með og hvað er skorið fyrst innan pakkans. Aðallotan skrifar verklýsingu handa `coder` upp úr pakkanum þegar bylgjan hefst.

Í skráalistunum: „nýjar“ eru skrár sem pakkinn býr til; „breyttar“ eru skrár sem pakkinn á einn í sinni bylgju; „sameiginlegar“ eru skrár sem annar pakki á í bylgjunni, og breytingunni er þá skilað sem kóðabút (eigandinn setur aðeins inn búta sem pakkalýsingin skilgreinir orðrétt, samsetningar-`coder` hina; 4. kafli). Merkið „(viðbót ritara)“ þýðir að talan eða hegðunin er ekki úr úttektinni heldur fyllt í eyðu; „(ósannreynt)“ að tilvísunin var ekki sannreynd í kóðanum. „Próf sem breyta væntu gildi“ nefnir hvert próf sem pakkinn breytir: prófið, gamla og nýja gildið og ástæðuna (7. kafli). Eftir V05 (bylgja 1) merkir `test_state_stack.py::X` prófið X í þeirri `tests/test_state_*.py` sem forskeyti þess vísar á (V05): `test_m6_` í `test_state_m6.py`, `test_m7_` í `test_state_m7.py`, `test_m8_` í `test_state_m8.py`, `test_m9`, `test_m92_` og `test_m93_` í `test_state_m9.py`, önnur í `test_state_core.py`. Skriftur úr úttektinni sem pakkar vísa í eru í `tools/v3/` (V02), og texti sem aðallotan skrifar í `tools/v3/efni_V<nn>.md` (5. kafli).

Reglur sem gilda um alla pakka og eru ekki endurteknar: mörk verkefnisins (aðeins pygame-ce, engar mynda- né hljóðskrár, 60 FPS, stoðirnar þrjár, hver árás með viðvörun, rautt þýðir hætta, óvinir gera 1 eða 2 damage, pixel art og sama paletta); nýtt efni fer í efnisskrána frá bylgju 2, og hver ný vera og Boss skráir regluspjald (`card=`, 4. kafli); reglur vera og Bossa eru prófaðar á alvöru hæð; próf sem festir fjölda breytist aðeins í talnaskránni, og próf sem festir hegðun aðeins þar sem pakkinn nefnir það undir „Próf sem breyta væntu gildi“; próf á stillanlegum tölum nýs efnis lesa þær úr config-töflu pakkans (t.d. `CROSSROADS[...]`, `SKAMMDEGI[...]`), ekki bókstaf, svo V47 breyti engu prófi, og aðeins reglur hönnunarinnar (1 eða 2 damage, viðvörun á undan árás) eru bókstafir; texti sem leikmaður sér er á íslensku.

## 6.0 · Bylgja 0 · Bráðalagfæringar (`v2.3`)

### V01 · Herbergisreglan: Skotta, allar verur, Öskur Nátttröllsins

**Bylgja 0 · stærð S · úr: F1 · þarf á undan: ekkert**

**Markmið.** Bardagaherbergi á 2. og 3. hæð klárast alltaf: Skotta blikkar ekki lengur út úr læstu herbergi (nú í 36 af 48 herbergjum, 75%, og leikmaðurinn er fastur), og vera bardaga sem lendir samt utan herbergisins kemur til baka á 1,5 s. Öskur Nátttröllsins slekkur aðeins í salnum, ekki á eldstæðum sem leikmaðurinn borgaði fyrir annars staðar. Þjónar „aldrei frumgerð“: leikur má aldrei festa leikmann (ákvörðun #65).

**Hvað verður til.**

- **(a) `Skotta.blink_spot()`** (`entities/enemies/skotta.py:55–71`):
  - Gerviheimur (`floor is None` eða `not floor.rooms`): hegðun óbreytt (140 px, sjónlína fyrst, varaleið án sjónlínu), svo prófin í `tests/test_enemies.py` standa.
  - Alvöru hæð: `target = floor.room_at(player.pos)`. Staður er samþykktur aðeins ef `_free_spot(pos)`, `has_los(self._is_wall, pos, p.pos)` og, ef `target is not None`, `floor.room_at(pos) is target` (Sunna á gangi: aðeins staðir með sjónlínu). Varaleiðin án sjónlínu (`fallback`, `:69–71`) fellur út.
  - Hringir: fyrst `cfg["blink_dist"]` (140), svo `BLINK_FALLBACK_DISTS = (120, 100, 80)` (fasti í `skotta.py` við hlið `BLINK_TRIES`); 16 áttir í hverjum hring frá sama upphafshorni, svo `world.rng` er dregið einu sinni á kall eins og nú.
  - Enginn staður: `blink_spot()` skilar `None`, ekkert Blink og `blink_cd_ms` byrjar ekki. Nýr fasti `BLINK_RETRY_MS = 250` og teljari `blink_retry_ms`: eftir misheppnaða leit er ekki leitað aftur fyrr en eftir 250 ms, svo slembiröð runsins sé ekki dregin í hverjum ramma (viðbót ritara).
- **(b) Öryggisnet:** ný eining `solhvorf/world/confinement.py`, klasinn `ConfinementNet(run)`:
  - `EXEMPT_IDS = ("sending", "skuggabaldur")`; `reset()` (kallað við hverja nýja hæð); `update(dt)`; `relocate(enemy) -> bool`.
  - `update(dt)` gerir ekkert nema `run.director.active`. Fyrir hverja lifandi veru í `director.enemies` (ekki í `EXEMPT_IDS`) sem er utan `director.room` (`floor.room_at(e.pos) is not director.room`) safnast leiktími; fari hann yfir `FIGHT["stray_ms"]` = 1500 er `relocate(e)` kallað. Teljarinn núllast þegar veran er aftur inni og öllum er hent þegar bardaganum lýkur.
  - `relocate(enemy)`: innri tiles `director.room` þar sem `not circle_hits_wall(floor.is_wall, cx, cy, enemy.radius)` og fjarlægð að Sunnu ≥ `WAVES["min_spawn_dist"]` (96); valið tile er það sem er NÆST verunni; sé ekkert nógu langt frá Sunnu: það sem er fjærst henni (sama regla og `WaveDirector.choose_spawn`). Engin `run.rng` notuð. Veran fær `pos` og `prev_pos` á miðju tile, `cancel_attack()` og `fsm.set_state(enemy.chase_state)` (viðbót ritara: engin árás heldur áfram af gamla staðnum). Agnir á báðum stöðum eins og í Blink (`"dash"`, litir `BLINK_COLORS`, 10 agnir, fastarnir úr `skotta.py`). Atburðurinn `enemy_returned` (`enemy_id`, `room`=index, `from_pos`, `to_pos`) er sendur einu sinni á flutning.
  - Þar til samsetningin fer fram les einingin `getattr(config, "FIGHT", {"stray_ms": 1500})`.
- **(c) `RunState._awake`** (`run.py:1309–1314`): á undan herbergjaathuguninni: `if self.director.active and enemy in self.director.enemies: return True` (verur virks bardaga sofa aldrei).
- **(d) Öskur** (`natttroll.py:515–518`, `enter_active_roar`): eldstæðin koma úr `world.hall_braziers()` ef það er kallanlegt, annars `world.braziers` (sama mynstur og `Gryla.hall_braziers`, `gryla.py:99–103`). Gerviheimur prófanna hefur ekki `hall_braziers`, svo `test_roar_snuffs_braziers_and_pushes_40` stendur.
- Tenging í `run.py` (S-lína, V02 á skrána): `self.confinement = ConfinementNet(self)` í `__init__`, `reset()` í `_reset_floor_objects`, `self.confinement.update(dt)` í `_update_rooms` innan `if director.active:` á undan `director.update(dt)`, liður (c), og `self.watchdog.relocate = self.confinement.relocate` (krókur varðhundsins í V02). Búturinn er orðréttur hér, en hann vísar í einingar V01 og V02 sem verða til samtímis, svo samsetningar-`coder` setur hann inn í merktan kafla (`# ── V01 ──`) eftir að V01, V02 og V12 hafa skilað (G1.3); sama um `FIGHT` í `config.py`.

**Skrár.**

<!-- skrar
B solhvorf/entities/enemies/skotta.py
B solhvorf/entities/bosses/natttroll.py
N solhvorf/world/confinement.py
N tests/test_v01_confinement.py
S solhvorf/states/run.py :: ConfinementNet búið til, reset og update í _update_rooms; _awake vekur verur virks bardaga; watchdog.relocate tengt
S solhvorf/config.py :: nýr kafli aftast „v3 · V01“: FIGHT = {"stray_ms": 1500}
-->

- Nýjar: `solhvorf/world/confinement.py`, `tests/test_v01_confinement.py`.
- Breyttar (pakkinn á þær í bylgjunni): `solhvorf/entities/enemies/skotta.py`, `solhvorf/entities/bosses/natttroll.py`.
- Sameiginlegar (breytingu skilað sem kóðabút): `solhvorf/states/run.py` (V02 á hana; fjórar til sex línur), `solhvorf/config.py` (V02 á hana í bylgju 0; `FIGHT`). Báðar settar inn af samsetningar-`coder` (G1.3).

**Próf sem breyta væntu gildi.** Engin. `tests/test_enemies.py::test_skotta_blinks_140_from_player_and_cooldown_4000` (og hin sjö Skottu-prófin) og `tests/test_boss_phases.py::test_roar_snuffs_braziers_and_pushes_40` nota gerviheim og standa óbreytt.

**Viðmið.**

- `tests/test_v01_confinement.py`:
  - `test_skotta_never_leaves_fight_room_real_floors` (slow): seeds 1–12 × 2. og 3. hæð × öll bardagaherbergi; bardagi hafinn með `scenes.base.begin_fight`, Skotta 40 px frá Sunnu sem stendur í miðju, 600 skref: `floor.room_at(skotta.pos) is room` í hverju skrefi og `enemy_returned` aldrei sent (nú fer hún út í 75% herbergja).
  - `test_pool_creatures_stay_in_fight_room` (slow): hver vera í `WAVES["pools"][b]` fyrir b = 1, 2, 3, í 6 bardagaherbergjum á hæð (2 seeds × 3 fyrstu), Sunna gengur ferning í 20 s og `scenes.base.protect(run)` er kallað í hverju skrefi (svo hún deyi ekki og bardaginn endi): engin vera utan herbergis, `enemy_returned` aldrei sent (eftir `tools/v3/escape_fuzz.py`, afriti V02 af `build/v3/f/`).
  - `test_blink_rings_140_120_100_80`: `_free_spot` takmarkað (monkeypatch) við 100 px hringinn: Skotta lendir 100 ± 2 px frá Sunnu, í sama herbergi.
  - `test_no_spot_no_blink_no_cooldown`: enginn staður: `try_blink()` er `False`, `blink_cd_ms == 0`, og `blink_spot` er ekki kallað aftur innan 250 ms.
  - `test_net_returns_stray_after_1500_ms`: Draugur úr `director.enemies` settur á gang; `net.update` í skrefum: enn úti eftir 1500 ms − 1 skref, inni eftir 1500 ms, ≥ 96 px frá Sunnu, eitt `enemy_returned`; `run.rng.getstate()` óbreytt; Sending og Skuggabaldur ekki fluttar.
  - `test_roar_snuffs_only_hall_braziers_real_floor`: `scenes.base.boss_hall(biome=1)`, eitt logandi eldstæði í salnum og eitt utan hans, `force_pattern(troll, "roar")`: aðeins eldstæðið í salnum slokknar.
  - `test_fight_member_in_other_room_is_awake` (samsetningarpróf: stenst eftir S-línuna í `run.py`; `coder` V01 skrifar það, samsetningin keyrir það).
- `.venv/Scripts/python tools/v3/skotta_escape.py 6` (afrit V02 af `build/v3/f/skotta_escape.py`): 0 af 48 herbergjum (nú 36).
- `--smoke 1800` og `--smoke 30000 --smoke-report` skila 0; `test_state_stack.py::test_m6_smoke_6000_steps_covers_fights_and_is_deterministic` og `::test_m7_5_smoke_20000_covers_all_bosses_victory_and_death` græn.
- Þarf mannlega prófun: líður Blink Skottu eins í litlum herbergjum (styttri hringir), og sést flutningur netsins sem villa eða sem eðlilegt Blink.

**Ekki hluti af pakkanum.** Varðhundurinn og `logs/` (V02), invariants og fuzz (V06), synir Grýlu og grjót Nátttröllsins gagnvart veggjum (prófað í V06), Sendingar gegnum veggi.

**Skorið fyrst innan pakkans.** Liður (c) (netið í (b) grípur sofandi verur hvort sem er), svo `test_pool_creatures_stay_in_fight_room` niður í 1 seed.

### V02 · Lekinn og varðhundurinn

**Bylgja 0 · stærð M · úr: G4 + F2 · þarf á undan: ekkert**

**Markmið.** Kvöld með mörgum runum helst hratt: dauði í Boss-bardaga lekur ekki lengur heilu `RunState` (um 80 MB; 147 → 803 MB á 45 000 smoke-skrefum). Bardagi sem getur ekki klárast af óþekktri ástæðu kostar leikmanninn mest 40 s, ekki runið. Þjónar „aldrei frumgerð“ og „vilja annað run strax“.

**Hvað verður til.**

- **Lekinn (G4).** Orsök: `Boss.__init__` gerist áskrifandi að `player_hit` (`entities/bosses/base.py:66–68`) og afskráir sig aðeins í `die()` (`:148`); `RunState.exit()` (`run.py:516–523`) afskráir aðeins sjálft sig.
  - `EventBus.scope()` (`core/events.py`) skilar `EventScope`: meðan hann er opinn skráir `subscribe()` hverja færslu (event, fn, owner) í hann; `close()` fjarlægir nákvæmlega þær færslur (eftir auðkenni fn og owner), aðrar standa; má hreiðra; `close()` tvisvar gerir ekkert. Nýtt `EventBus.listener_count()` (fjöldi færslna alls).
  - `RunState.enter`: fyrsta verk er `self._event_scope = self.game.events.scope()` (ef `game` er til). `RunState.exit`: á eftir `addons.on_exit()`, `rune_manager.clear()` og `hud.close()` kemur `self._event_scope.close()`, svo núverandi `unsubscribe_owner(self)` og `events.clear()`, svo `gc.collect()`.
  - `gc.collect()` líka í lok `RunState.load_floor` (fade felur 10–40 ms). Bæði köllin aðeins ef `game is not None and (not game.headless or game.smoke)` (viðbót ritara: þúsundir prófa sem búa til run, líka án `game`, borga það ekki; lekaprófin kalla sjálf á `gc.collect()`).
  - `Game.run` (smoke): `last_hub` verður `weakref.ref` í stað sterkrar tilvísunar (`game.py:219–230`); `hub_visits` telur eins og áður.
  - `--smoke-report` fær tvær línur (`strings.SMOKE_REPORT`): `"live_runs": "Lifandi RunState: {runs} · hlustendur: {listeners}"` (talið eftir `gc.collect()` þegar skýrslan er gerð) og `"watchdog": "inngrip varðhunds: {n}"` (viðbót ritara; hliðið krefst 0).
- **Varðhundurinn (F2).** Ný eining `solhvorf/world/watchdog.py`, klasinn `FightWatchdog(run)`: `bind(bus)` (kallað úr `RunState._subscribe`, svo áskriftin lendir í scope runsins), `reset()` (ný hæð), `update(dt)` (úr `_update_rooms` á eftir `_check_boss_fight()`), krókurinn `relocate = None` (V01 tengir `ConfinementNet.relocate` við samsetningu; þangað til er flutningi sleppt).
  - `config.WATCHDOG = {"check_ms": 1000, "warn_s": 20, "resolve_s": 40, "boss_lost_s": 15, "boss_margin_px": 16}` (tölurnar úr F2; heitin `check_ms`, `boss_lost_s`, `boss_margin_px` viðbót ritara). Nýr kafli aftast í `config.py`; þar fer líka `FIGHT` úr V01.
  - Framvinda (núllstillir klukkuna): atburðirnir `damage_dealt`, `player_hit`, `enemy_killed`, `boss_phase`, `iframe_dodge`, `doors_locked`, `boss_started`, og þegar `len(director.enemies)` hækkar (vera birtist; enginn atburður er til fyrir það). Klukkan er leiktími: hún gengur aðeins þegar `RunState.update` keyrir, svo pása stöðvar hana.
  - Bardagaherbergi (`director.active`), athugað á `check_ms` fresti: eftir `warn_s` án framvindu er `relocate(e)` kallað á hverja lifandi veru bardagans utan `director.room` og allar lifandi verur bardagans merktar á litla kortinu; atburður `watchdog` með `kind="warn"`. Eftir `resolve_s`: `director.pending = []`, `director.waves = []`, og hver lifandi vera bardagans HVERFUR án herfangs: `alive = False` (ekki `die()`), ekkert `enemy_killed` (tölfræði, afrek og „hvað drap“ telja hana ekki), ekkert loot. Þegar herbergið er þá tómt (`director.alive_count() == 0`) kemur `room_cleared` samt eftir venjulegu leiðinni (`_finish_fight`: innsigli, hlið og verðlaun herbergisins); borðinn `BANNERS["watchdog"] = "Eitthvað flýr út í myrkrið."` birtist; `kind="resolve"`. Merkin hverfa þegar bardaganum lýkur.
  - Boss (`ctx.boss_fight` og Bossinn lifir): tími safnast meðan hann er utan `hall_rect_px()` stækkaðs um `boss_margin_px`, EÐA óskynjanlegur (`not boss.seen() or getattr(boss, "hidden", False)`). Eftir `boss_lost_s`: `boss.pos` og `prev_pos` = `floor.boss_room.center_px()`, `kind="boss_return"`, tíminn núllast. Bossinn er aldrei drepinn sjálfkrafa.
  - Hvert inngrip: atburðurinn `watchdog` (`kind`, `enemy_id`, `biome`, `seed`), og AÐEINS ef `not game.headless`: ein lína í `<rót verkefnis>/logs/watchdog.log` (rótin fundin út frá `__file__`, ekki vinnumöppu; UTF-8; `"{ISO-tími} {kind} {enemy_id} biome={biome} seed={seed}"`; `OSError` við skrif er hunsuð). Aldrei í `save/`. `logs/` bætist í `.gitignore`. (V18 færir skrána í `log_dir()`.)
  - Kortið: `Minimap.marks` (listi af heimshnitum, sjálfgefið tómur), teiknaðir 2 × 2 px punktar í `COLORS["danger"]` í `draw_small`, innan klippingar rammans. Varðhundurinn uppfærir `run.hud.minimap.marks` á `check_ms` fresti meðan merkt er.
- **Útgáfunúmer (G1.9):** `config.VERSION` `"1.0"` → `"2.3"` (`config.py:11`, ein lína; aðalvalmyndin sýnir `MENU["version"]` = „v{v}“, `main_menu.py:628`). Sannreynt: ekkert próf né tól festir textann.
- **Skriftur úttektarinnar í git (G1.11):** skrárnar sem pakkalýsingarnar keyra eða afrita kóða úr eru afritaðar ÓBREYTTAR í `tools/v3/`, nema slóðir sem skriftan reiknar út frá eigin staðsetningu (`HERE`, `__file__`): rót verkefnisins er reiknuð upp á nýtt, og inntak og úttak sem lá við hlið skriftunnar (t.d. `sounds_metrics.txt`, `cap/boss_intro.raw`, `smoke_plays.json`, `wav/`, `death_loop.txt`) er lesið og skrifað í sömu möppu undir `build/v3/` og áður, aldrei í `tools/` né `save/`; innbyrðis innflutningur (`music_proto.py` flytur inn `analyze_sounds`) helst, því báðar eru í `tools/v3/`. Skrárnar: `build/v3/g/memgrowth.py`, `build/v3/f/skotta_escape.py`, `build/v3/f/escape_fuzz.py`, `build/v3/f/nodraw_equiv.py`, `build/v3/f/trace_hash.py`, `build/v3/b/analyze_sounds.py`, `build/v3/b/channel_test.py`, `build/v3/b/boss_intro_capture.py`, `build/v3/b/boss_intro_estimate.py`, `build/v3/b/music_proto.py`, `build/v3/e/death_loop.py`, `build/v3/d/economy_sim.py`, `build/v3/g/frametimes.py`, `build/balance/probe.py` og `build/balance/census.py` (þá líka `build/balance/census.json`, sem `economy_sim.py` les, sem `tools/v3/census.json`). Myndir, WAV og mæliúttök (`*.txt`, `*.png`, `*.wav`) eru ekki afrituð: þau eru heimildir, ekki verkfæri. Pakkarnir vísa í `tools/v3/<skrá>`.
- Kóðabútar V01 (`run.py`: ConfinementNet, `_awake`, `watchdog.relocate`; `config.py`: `FIGHT`) og V12 (`run.py`: `accept=self._ambient_ok` í `_update_particles`) eru orðréttir í pakkalýsingum þeirra, en vísa í einingar sem verða til samtímis; samsetningar-`coder` setur þá inn eftir að V01, V02 og V12 hafa skilað, hvern í merktan kafla (`# ── V01 ──`, `# ── V12 ──`) (G1.3, G1.10). V02 setur þá ekki inn sjálfur.

**Skrár.**

<!-- skrar
B solhvorf/states/run.py
B solhvorf/core/events.py
B solhvorf/game.py
B solhvorf/strings.py
B solhvorf/config.py
B solhvorf/ui/minimap.py
B .gitignore
N solhvorf/world/watchdog.py
N tests/test_v02_leaks.py
N tests/test_v02_watchdog.py
N tools/v3/memgrowth.py
N tools/v3/skotta_escape.py
N tools/v3/escape_fuzz.py
N tools/v3/nodraw_equiv.py
N tools/v3/trace_hash.py
N tools/v3/analyze_sounds.py
N tools/v3/channel_test.py
N tools/v3/boss_intro_capture.py
N tools/v3/boss_intro_estimate.py
N tools/v3/music_proto.py
N tools/v3/death_loop.py
N tools/v3/economy_sim.py
N tools/v3/frametimes.py
N tools/v3/probe.py
N tools/v3/census.py
N tools/v3/census.json
N tools/v3/queue_test.txt
N tools/v3/stereo_test.txt
N tools/v3/keytext.txt
N tools/v3/frametimes.txt
N tools/v3/smoke_prof_stats.txt
N tools/v3/memgrowth3.txt
-->

- Nýjar: `solhvorf/world/watchdog.py`, `tests/test_v02_leaks.py`, `tests/test_v02_watchdog.py` og skrárnar 16 í `tools/v3/` (afrit úr `build/v3/` og `build/balance/`, G1.11).
- Breyttar (pakkinn á þær í bylgjunni): `solhvorf/states/run.py`, `solhvorf/core/events.py`, `solhvorf/game.py`, `solhvorf/strings.py`, `solhvorf/config.py` (ekki í eigendatöflu bylgju 0; ritari úthlutar V02; líka `VERSION`), `solhvorf/ui/minimap.py`, `.gitignore`.
- Sameiginlegar (breytingu skilað sem kóðabút): engar. Bútar V01 og V12 í skrár V02 fara til samsetningar (sjá að ofan).

**Próf sem breyta væntu gildi.** Engin. Ný lína í `--smoke-report` brýtur ekkert: prófin sem lesa skýrsluna (`test_state_stack.py::test_m8_smoke_report_counts_runs_per_weapon`, `::test_m8_4_smoke_modes_and_boss_steps`, `::test_m8_3_smoke_passes_through_hub`) leita að línum með `in`. Ekkert próf festir lykla `BANNERS`.

**Viðmið.**

- `tests/test_v02_leaks.py`: `test_death_in_boss_fight_frees_run[natttroll|jolakottur|gryla]` (run → Boss-bardagi → Sunna drepin → lokaskjár → baðstofa → `gc.collect()`: `weakref` á `RunState` er dautt og `listener_count()` er sá sami og fyrir runið); `test_abandon_in_boss_fight_frees_run[…]` (sama eftir `abandon()`); `test_scope_removes_only_its_subscriptions` (hreiðraðir scopes, `close()` tvisvar, áskriftir utan scope standa); `test_smoke_20000_at_most_one_live_runstate` (slow).
- `tests/test_v02_watchdog.py`: `test_warn_at_20s_resolve_at_40s` (vera sett utan herbergis, `relocate` skipt út fyrir upptöku: kallað við 20 s, merki á kortinu, við 40 s eru verurnar horfnar (`alive` ósatt), `room_cleared` sent, borðinn „Eitthvað flýr út í myrkrið.“ sést, tveir `watchdog`-atburðir); `test_resolved_creatures_vanish_without_loot` (`monkeypatch` `WAVES["reward_chance"] = 0`, svo `roll_reward` dragi ekkert; við 40 s: ekkert `enemy_killed`, ekkert `drop_loot` frá horfnu verunum (enginn nýr `Pickup` á stöðu veru), `stats["total_kills"]` óbreytt; innsigli herbergisins brotið og verðlaun herbergisins (`roll_reward`, `run.py:1297–1307`) koma eins og eftir venjulegan bardaga); `test_never_fires_when_player_is_hit` (Sunna kyrr og barin í 60 s, HP fyllt á sekúndu fresti: 0 inngrip); `test_boss_outside_hall_returns_after_15s`; `test_pause_stops_clock`; `test_headless_writes_no_log`; `test_window_writes_one_line` (slóð skrárinnar í `tmp_path`).
- `--smoke 1800` og `--smoke 30000 --smoke-report` skila 0; skýrslan sýnir „inngrip varðhunds: 0“ og „Lifandi RunState: 1“ (eða 0).
- `.venv/Scripts/python tools/v3/memgrowth.py 45000 3000`: undir 250 MB í lokin (nú 803 MB). Hver skrá í `tools/v3/` keyrir úr rót verkefnisins (`--help` eða sama skipun og í pakkanum sem vísar í hana) og skrifar ekkert utan `build/`.
- `test_state_stack.py::test_m6_smoke_6000_steps_covers_fights_and_is_deterministic` og `::test_m7_5_smoke_20000_covers_all_bosses_victory_and_death` græn (`gc.collect()` og scope breyta ekki slembiröð); benchmark ≤ 16,6 ms (ekkert `gc.collect()` í bardaga); heildartími `pytest -q` skráður fyrir og eftir.
- Þarf mannlega prófun: eru 20 s og 40 s hæfileg og skilst borðinn; lítur flutningur Bossins illa út.

**Ekki hluti af pakkanum.** Villuskrá og hrun (V18), invariants (V06), herbergisreglan og flutningurinn sjálfur (V01), log í notendamöppu (V08/V18), `gc.freeze()`.

**Skorið fyrst innan pakkans.** Merkin á kortinu (og þar með `ui/minimap.py`), svo `logs/watchdog.log`, svo Boss-hlutinn (I05 og I12 í V06 grípa hann í prófum).

### V12 · Skyndilagfæringar á útliti

**Bylgja 0 · stærð S · úr: A9 (liðir 1–4) · þarf á undan: ekkert**

**Markmið.** Tvennt sem sést á nær hverri mynd hverfur: Sunna er ekki gulhvít klessa í eigin lampaljósi og svellið í sal Jólakattarins les ekki sem skákborð. Auk þess svífa engir deplar í óséðu myrkri og geislar hafa einn stíl. Þjónar „aldrei frumgerð“.

**Hvað verður til.** Einn liður per lagfæringu.

1. **Sunna ekki yfirlýst.** `solhvorf/addons/atmosphere.py`, í `_draw_emissive_layer` (`:726–754`) strax á eftir `self._draw_halos(layer, halos, ox, oy)` (`:735`) og á undan `_draw_flames`/`_draw_lamp` (`:737–738`): bjarmalagið er margfaldað (`BLEND_RGB_MULT`) með skuggamynd rammans sem Sunna er teiknuð í, á sömu stöðu og `Player.draw` notar (`entities/player.py:480–488`: `anim.frame(p.sprite_image(), p.anim_pose(), p.anim_geometry())`, `sprite_topleft`, `ox`/`oy`, `dx`/`dy`). Innan skuggamyndarinnar er margfaldarinn `SUNNA_HALO_KEEP = 64` (25% af bjarmanum eftir; viðbót ritara), utan hennar 255. Skuggamyndin er búin til einu sinni per rammamynd (`WeakKeyDictionary`, mest 128 færslur). Logi lampans og ryk eru teiknuð á eftir og haldast. Virkar óbreytt með römmum V11 í bylgju 2 (sama API; prófið á því, `test_halo_hole_follows_v11_frames`, er í V11, G1.10). Valið úr A9: gat í bjarmann, ekki að teikna Sunnu aftur ofan á.
2. **Engar agnir í óséðu.** `solhvorf/render/particles.py:118–190`: `emit`, `_emit_now` og `emit_rate` fá valfrjálsan `accept=None` (fall `(x, y) -> bool`); ögn sem `accept` hafnar verður ekki til, en slembitölurnar hennar (`:160–176`) eru dregnar eins, svo slembiröð agnakerfisins er sú sama með og án síunar. `solhvorf/states/run.py:2155–2156` (`_update_particles`, verður áfram í `run.py` eftir V04): `ps.emit_rate("ambient", …, accept=self._ambient_ok)` með `_ambient_ok(x, y) = (int(x) // TILE, int(y) // TILE) in self.floor.seen`.
3. **Svell með óreglulegri brún.** `solhvorf/addons/detail.py:1909` (`bake_floor`): á hvert `T_FLOOR`-tile sem liggur að `T_ICE` teiknar bökunin hrímbrún 2–4 px inn á gólf-tile-ið meðfram sameiginlegu brúninni; dýptin breytist um ±1 px á 2–4 px fresti (eigið `random.Random(bake_seed(...))`, `:283`, aldrei `run.rng`); 1 px næst svellinu í `PALETTE["c"]` (#7FD3E8), annars `PALETTE["s"]` (#B9BED0) (litir: viðbót ritara); útihorn flekanna fá 2 × 2 hrímblett á ská. `RESTORED_TILES` (`:38`) og endurheimtin (`:1893`) haldast: pixlar svell-tiles eru óbreyttir (tveir litir `floor_surface`). Glampar `_draw_glints` (`atmosphere.py:1054–1081`): helmingur glampanna fær miðju á brún svellflekans, svo glampinn liggi yfir hana (viðbót ritara; emissive-lag, ekki bakað).
4. **Einn stíll á geislum.** Ný eining `solhvorf/render/dither.py`: `BAYER4` og `quantize(v, x, y, levels=8)` (v 0–1 → eitt af 8 þrepum með 4 × 4 Bayer-dither, sama regla og `_shape` í `atmosphere.py:251–290`). `solhvorf/addons/show_natttroll.py:240–269` (`_beam`, geisli „Dagar uppi“ og „dawn“): samfelldi `fade` (`:259`) og checker-rendurnar (`:265–268`) víkja fyrir `quantize`. `solhvorf/addons/show_gryla.py:234–243`: `BEAM_LEVELS` 7 → 8 og sama fall í stað eigin `BAYER4`. Bjarmi `atmosphere` er óbreyttur: hann er þegar 8 þrep með Bayer-dither (P24b) og `tests/test_p24b_followup.py` festir ≥ `HALO_BANDS` (8) þrep. (Frávik frá A9, sem sagði „3 þrep, engin checker-rönd“: það félli á því prófi, svo einn stíll er 8 þrep með Bayer-dither, sá sem bjarminn hefur.)

**Skrár.**

<!-- skrar
B solhvorf/addons/atmosphere.py
B solhvorf/addons/detail.py
B solhvorf/addons/show_natttroll.py
B solhvorf/addons/show_gryla.py
B solhvorf/render/particles.py
N solhvorf/render/dither.py
N solhvorf/scenes/v12_fixes.py
N tests/test_v12_fixes.py
S solhvorf/states/run.py :: _update_particles sendir accept=self._ambient_ok í emit_rate("ambient", …) (V02 á skrána í bylgju 0)
-->

- Nýjar: `solhvorf/render/dither.py`, `solhvorf/scenes/v12_fixes.py`, `tests/test_v12_fixes.py`.
- Breyttar (pakkinn á þær í bylgjunni): `addons/atmosphere.py`, `addons/detail.py`, `addons/show_natttroll.py`, `addons/show_gryla.py`, `render/particles.py` (enginn annar pakki bylgju 0 snertir þær).
- Sameiginlegar (breytingu skilað sem kóðabút): `states/run.py:2155–2156` og nýja aðferðin `_ambient_ok` (V02 á skrána í bylgju 0, G1.10). Búturinn er orðréttur í lið 2, en þarf `accept` úr `render/particles.py`, svo samsetningar-`coder` setur hann inn eftir að V01, V02 og V12 hafa skilað (G1.3).

**Próf sem breyta væntu gildi.** Engin. `tests/test_p07_atmosphere.py::test_lamp_halo_shrinks_with_oil` mælir bjarmann í 0–40 px hring um lampann; gatið minnkar allar þrjár mælingarnar í sama hlutfalli og á að standast. Standist það ekki hækkar `SUNNA_HALO_KEEP`, prófið breytist ekki. `tests/test_p03_detail.py::test_hazard_and_door_tiles_untouched` stendur (hrímið er á gólf-tiles).

**Viðmið.**

- `tests/test_v12_fixes.py`: `test_sunna_not_overlit` (biome 1, fullt lýsi: mælt á bjarmalaginu EINU, strax á eftir margföldun (`_draw_halos` + gat), á undan `_draw_flames` og `_draw_lamp`, því logi og ljómi lampans eru teiknuð inni í skuggamyndinni (`atmosphere.py:737–738`; G2.25): birtusumman innan skuggamyndar Sunnu ≤ 30% af summunni með `SUNNA_HALO_KEEP = 255`, og bæti utan skuggamyndarinnar eins) · `test_ambient_only_on_seen_tiles` (600 skref í `fight_b1`-uppstillingu: hver ambient-ögn verður til á tile í `floor.seen`) · `test_accept_keeps_particle_rng` (`ps.rng.getstate()` eins eftir sömu köll með og án `accept`) · `test_ice_rim_irregular` (biome 2: hver svellbrún ≥ 32 px hefur ≥ 2 ólíkar dýptir í {2, 3, 4}; pixlar svell-tiles = `floor_surface`) · `test_beams_use_8_levels` (G2.24; fyrir fast k: mengi ólíkra RGB-gilda í geislamyndinni ⊆ 8 þrep. Nátttröllið: `_beam(kind, k)` ⊆ {`_shade(PALE_GOLD, BEAM[kind]["base"] · k · i / 7)` : i = 0 … 7}, við k ∈ {0,3; 0,7; 1,0} og bæði `kind`. Grýla: geislamynd hvers þreps `_beam_images()` ⊆ {`_shade(BEAM_COLOR, i / 7)` : i = 0 … 7}, við framvindu dauðans 0,3, 0,7 og 1,0).
- Samsetningarpróf (stenst eftir bút V12 í `run.py`): `test_ambient_only_on_seen_tiles`.
- `python -m pytest -q tests/test_v12_fixes.py tests/test_p07_atmosphere.py tests/test_p24b_followup.py tests/test_p03_detail.py tests/test_p11_natttroll.py tests/test_p13_gryla.py`.
- Senur fyrir og eftir: `fight_b1`, `elite_b1`, `detail_b1`, `detail_b3`, `boss_jolakottur`, `j_hall`, `footprints_b2`, `atmo_b2`, `n_death_strip`, `g_death_strip`, `g_dazed`. Nýjar: `v12_sunna_lamp_strip` (Sunna gengur í eigin lampaljósi, ×4) og `v12_ice_edges` (svellbrúnir í sal Jólakattarins).
- Þarf mannlega prófun: hvort 25% bjarma á Sunnu er rétt jafnvægi (of dimm eða enn of björt).

**Ekki hluti af pakkanum.** A9 lið 5 (kerning-gallinn): V13 skiptir um letur í bylgju 3, svo bráðabirgðalausn í `ui/widgets.py` væri hent strax. A9 lið 6 (yfirlit sigurskjásins af sólinni): fellur inn í V41 (bylgja 9), á eftir V20. Verur sem eru yfirlýstar við eldstæði; lögun lightmap (V14); nýjar agnir (V46).

**Skorið fyrst innan pakkans.** Liður 4 (geislar), svo glamparnir í lið 3. Aldrei skorið: liður 1 og hrímbrúnin í lið 3.

## 6.1 · Bylgja 1 · Grunnur

### V03 · Efnisskrá (`solhvorf/content/`)

**Bylgja 1 · stærð M · úr: G7a · þarf á undan: ekkert**

**Markmið.** 3–5 agentar geta bætt við verum, vopnum, rúnum, Bossum, afrekum og hljóðum samtímis án þess að snerta sameiginlega skrá: hver efnispakki á eina einingu sem skráir allt sitt. Engin sýnileg breyting fyrir leikmanninn; forsenda þess að „nýtt í tíunda runi“ komist inn án samsetningarflöskuhálsins úr áfanga 2 (4–6 sameiginlegar skrár per pakka).

**Hvað verður til.**

- `solhvorf/content/__init__.py`: klasinn `Registry`, eintakið `REGISTRY` og föllin `load_all(modules=None, reg=None)` og `ensure_loaded(modules=None)`.
- `load_all()` finnur einingarnar í `solhvorf/content/packs/` með `pkgutil.iter_modules` (eins og `addons._package_modules`, `addons/__init__.py:76–80`; nöfn sem byrja á `_` sleppt), í stafrófsröð, flytur hverja inn og kallar á `register(reg)` einu sinni. Eining án `register` → `ValueError`. Villur eru ekki gleyptar. Annað kall með sama `reg` gerir ekkert og skilar `[]`. `modules` (aðeins próf): listi af `(nafn, eining)` í stað möppunnar, eins og `addons.discover(modules=…)`.
- **`load_all()` er EKKI kallað í `solhvorf/__init__.py`** (G2.1: `import solhvorf.runes` og `import solhvorf.entities.enemies` flytja inn pygame, og `main.py:15` flytur inn `solhvorf.strings` áður en `SDL_VIDEODRIVER` er sett, `main.py:45–49`). Það er kallað einu sinni, í `ensure_loaded()` (`load_all(modules, REGISTRY)`; flaggið er sett ÁÐUR en pakkarnir eru hlaðnir, svo kall úr einingu sem pakki flytur inn skilar strax). `ensure_loaded()` er kallað efst í hverri einingu sem reiknar afleidda fasta úr efnistöflum eða les skrána: fyrsta skipun `game.py` á eftir `import pygame`, á undan öðrum innflutningum leiksins (svo `SMOKE_WEAPON_CYCLE = tuple(WEAPONS)`, `game.py:33`, og `WEAPON_COUNT`, `meta/achievements.py:20`, sjái allt efni; S-lína, V06 á skrána), `scenes/__init__.py` (B), `tests/conftest.py` á eftir umhverfisbreytunum (S-lína, V05 á prófin; öll próf sjá þá skráð efni), og síðar `meta/save.py` (V08, `_registry()`) og `audio/sounds.py` (V22, þegar hljóð úr skránni bætast við). `tools/` sem les efnistöflur kallar á það sjálft.
- `Registry(targets=None)`: `targets` er hlutur með töflurnar sem eiginleika; sjálfgefið `_RealTargets`, sem flytur raunverulegu einingarnar inn LETILEGA við fyrstu skráningu (`importlib`). Próf senda `SimpleNamespace` með nýjum dict.
- Aðferðirnar (allar taka `unlock=None`, auðkenni afreks sem opnar efnið, geymt í `reg.unlocks[(tegund, id)]`; framfylgt frá V21). Hver kastar `ValueError` ef id er þegar til í einhverri markatöflunni (líka efni sem er til, t.d. `"draugur"`, `"atgeir"`, `"fe"`), og athugar ALLAR töflur áður en skrifað er, svo misheppnuð skráning skilur ekkert eftir (viðbót ritara):

| Aðferð | Skrifar í |
|---|---|
| `enemy(id, cls, config, name, card, sprites=None, anim=None, pools=None)` | `config.ENEMIES[id]`, `entities.enemies.ENEMY_CLASSES[id]`, `strings.ENEMY_NAMES[id]`; `card` = `(titill, lína)` regluspjaldsins í `reg.cards[("enemy", id)]` (V10 sýnir það; `None` eða vantar → `ValueError`, G1.14); `sprites` ({nafn: grid}) í `sprites.EXTRA_SPRITES`; `anim` (stíll, t.d. `"hover"`) í `render.anim.STYLES[id]`; `pools` ({hæð: vægi}) í `config.WAVES["pools"][hæð][id]` |
| `weapon(id, cls, config, name, style, requirement)` | `config.WEAPONS[id]`, `combat.weapons.WEAPON_CLASSES[id]`, `strings.WEAPON_NAMES[id]`, `strings.WEAPON_STYLES[id]`, `strings.WEAPON_REQUIREMENTS[id]` (ef `requirement` er ekki `None`) |
| `rune(id, cls, config, glyph, name, text)` | `config.RUNES[id]` (`config["cls"]` = `cls.__name__`), `runes.RUNE_CLASSES[cls.__name__]` (ef ekki til), `config.RUNE_GLYPHS[id]`, `strings.RUNES[id] = {"name": name, **text}` (`text` = `{"meaning", "effect"}`) |
| `boss(id, cls, config, lines, card)` | `config.BOSSES[id]`, `entities.bosses.BOSS_CLASSES[id]`, `strings.BOSS_LINES[id]`; `card` í `reg.cards[("boss", id)]` (vantar → `ValueError`). Nafn Bossins fer í `ENEMY_NAMES` með `reg.strings` |
| `achievement(id, name, text, check)` | `strings.ACHIEVEMENTS[id] = {"name": name, "condition": text}`; `check` og röðin í `reg.achievements` (V21 tengir við `AchievementManager` og vistun) |
| `sound(id, recipe, events=())` | `audio.sounds.RECIPES[id]`; id í `reg.sound_ids`, `events` í `reg.sound_events` (fyrsti pakki sem bætir við hljóði, V22, lætur `AudioManager` og `BootState` hlaða þau) |
| `strings(table, entries)` | `strings.<table>[lykill] = …` aðeins fyrir NÝJA lykla; ný tafla verður til ef hún er ekki til; lykill sem er þegar til í töflunni → `ValueError` (G2.44: texta sem er til breytir eigandi `strings.py` beint) |
| `sprites(entries)` | `sprites.EXTRA_SPRITES` (`ValueError` ef nafnið er í `SPRITES` eða `EXTRA_SPRITES`) |
| `config(table, entries)` | `config.<table>`: ný tafla ef hún er ekki til, annars aðeins nýir lyklar; lykill sem er til → `ValueError` (G2.44) |
| `save_default(path, value)` | aðeins `reg.save_defaults`: listi af `(tuple slóðar, gildi)`, t.d. `(("meta", "seen"), [])`. `path` er tuple, eða strengur sem er lykill á EFSTA stigi (`"controls"` → `("controls",)`); punktur er EKKI aðskilnaður, og strengur með „.“ kastar `ValueError` (G3.42). V08 tengir hann við `default_save()` og `deep_merge` í bylgju 2 |

- `reg.entries`: listi af `(tegund, id, pakki)` í skráningarröð; `reg.packs`: nöfn eininga sem voru hlaðnar (fyrir `--selfcheck` í V31); `reg.cards`: `{(tegund, id): (titill, lína)}` (G1.14).
- `solhvorf/content/packs/__init__.py`: tómur pakki með docstring sem segir reglurnar: eitt skráarnafn per pakka, `v<nn>_<heiti>.py`, eitt fall `register(reg)`; pakki flytur aðeins inn `solhvorf.config`, `strings`, `sprites`, `entities.*`, `combat.*`, `runes.*`, `render.*`, `audio.synth`, `pygame` og staðalsafnið; ALDREI `solhvorf.game`, `meta.*`, `states.*` (þær reikna afleidda fasta við innflutning).
- Efni sem er til er EKKI flutt í skrána.

**Skrár.**

<!-- skrar
N solhvorf/content/__init__.py
N solhvorf/content/packs/__init__.py
B solhvorf/scenes/__init__.py :: content.ensure_loaded() efst
N tests/test_v03_content.py
S solhvorf/game.py :: from . import content; content.ensure_loaded() á eftir import pygame, á undan öðrum innflutningum leiksins
S tests/conftest.py :: from solhvorf import content; content.ensure_loaded() á eftir umhverfisbreytunum
-->

- Nýjar: `solhvorf/content/__init__.py`, `solhvorf/content/packs/__init__.py`, `tests/test_v03_content.py`.
- Breyttar (pakkinn á þær í bylgjunni): `solhvorf/scenes/__init__.py` (ein lína; enginn annar pakki bylgju 1 snertir hana). `solhvorf/__init__.py` breytist ekki.
- Sameiginlegar (breytingu skilað sem kóðabút): `solhvorf/game.py` (V06) og `tests/conftest.py` (V05); tvær línur hvor, settar inn af samsetningar-`coder` (G1.3). Skráin skrifar í töflur annarra eininga þegar hún keyrir, en breytir engri skrá þeirra.

**Próf sem breyta væntu gildi.** Engin (engir pakkar eru til; allar töflur eru óbreyttar).

**Viðmið.**

- `tests/test_v03_content.py`:
  - `test_registry_writes_all_tables`: gervipakki skráir veru og Boss (með `card`), vopn, rún, afrek, hljóð, strengi, sprite, config-töflu og `save_default` í `Registry(targets=SimpleNamespace(…))`; hver færsla er í réttri töflu, `reg.cards` geymir spjöldin og `reg.unlocks` geymir `None` sjálfgefið og gefið gildi.
  - `test_duplicate_id_raises_and_writes_nothing[enemy|weapon|rune|boss|sound|sprite|strings|config]`: tvítekið id eða lykill og id sem er til í leiknum → `ValueError`, og engin tafla breyttist.
  - `test_enemy_and_boss_without_card_raise` (G1.14).
  - `test_save_default_path_forms`: `("a", "b")` og `"controls"` → `("controls",)` geymd; `"settings.mono"` → `ValueError` (G3.42).
  - `test_load_all_alphabetical_and_once`: `modules=[("b", …), ("a", …)]` → `register` kallað í röðinni a, b; annað kall gerir ekkert; `ensure_loaded()` tvisvar hleður einu sinni, og kall innan úr `register` skilar strax.
  - `test_pack_without_register_raises`.
  - `test_import_strings_and_config_does_not_import_pygame` (undirferli): `import solhvorf, solhvorf.config, solhvorf.strings` → hvorki `"pygame"` né nokkur `solhvorf.content.packs.*` í `sys.modules` (G2.1).
  - `test_content_registered_before_game_import_is_seen` (undirferli): `content.ensure_loaded(modules=[("gervi", eining)])` skráir vopn áður en `solhvorf.game` er flutt inn → vopnið er í `game.SMOKE_WEAPON_CYCLE`; og í öðru undirferli hleður `import solhvorf.game` eitt og sér `content/packs/` (`REGISTRY.packs` == einingarnar í möppunni).
  - `test_packs_import_only_allowed_modules`: AST-yfirferð allra eininga í `solhvorf/content/packs/` (stenst án pakka; ver þá sem koma).
- `--smoke 1800` skilar 0 og `--scenes` gefur sömu myndir (engin breyting); `main.py --headless` setur enn `SDL_VIDEODRIVER` áður en skjárinn er ræstur (umhverfisbreytur eru lesnar við `pygame.init()`).

**Ekki hluti af pakkanum.** Að flytja efni sem er til; að framfylgja `unlock` (V21); tenging `save_defaults` við vistun (V08); að `AudioManager` og `BootState` hlaði skráð hljóð (V22); tenging afreka við `AchievementManager` (V21); `--selfcheck` (V31).

**Skorið fyrst innan pakkans.** `boss()` (fyrsti notandi er V34 í bylgju 7), svo AST-prófið á innflutningi pakka. Aldrei skorið: `ensure_loaded()` og staðirnir sem kalla á það.

### V04 · Skipting `states/run.py` í mixin-klasa (engin breyting á hegðun)

**Bylgja 1 · stærð M · úr: G7b · þarf á undan: V01, V02, V12**

**Markmið.** `states/run.py` (103 KB, 2249 línur, einn klasi með um 130 aðferðum) er skráin sem nær hver pakki þarf að lesa og margir að breyta. Eftir skiptinguna geta Boss-pakkar, herbergjapakkar og game-feel-pakkar átt hver sína einingu. Engin breyting fyrir leikmanninn; þjónar framkvæmd allra síðari bylgna.

**Hvað verður til.**

- Vélræn færsla, ekkert endurskrifað: sömu heiti aðferða og eiginda, sama röð innan hverrar einingar, sömu docstrings og athugasemdir, sömu `@staticmethod`/`@property`, sömu letilegu innflutningar inni í aðferðum. Unnið á `run.py` eins og hún er eftir bylgju 0 (V01 og V02 bættu við `_update_rooms`, `_awake`, `enter`, `exit`, `load_floor`; V12 við `_update_particles` og nýju aðferðina `_ambient_ok`, sem haldast í `run.py`); aðferðirnar eru fundnar eftir NAFNI, ekki línunúmerum.
- `class RunState(BossHallMixin, RoomFightMixin, RunDebugMixin, RunFeelMixin, GameState)`. Mixin-klasarnir hafa hvorki `__init__` né eigin gögn; allt ástand er áfram sett í `RunState.__init__`.

| Ný eining | Klasi | Aðferðir (úr kafla í `run.py`) |
|---|---|---|
| `states/run_boss.py` | `BossHallMixin` | „Boss-salur“ (`:954–1156`): `hall_boss_id`, `in_boss_hall`, `hall_braziers`, `hall_rect_px`, `boss_spawn_pos`, `intro_time_ms`, `boss_card_visible`, `ambient_mult`, `_check_boss_fight`, `_start_boss_fight`, `_hall_barrel_alive`, `_spawn_hall_barrel`, `_update_boss_fight`, `_drop_rock`, `_finish_boss_fight`, `_try_skip_intro` |
| `states/run_rooms.py` | `RoomFightMixin` | „Bardagaherbergi“ og „Skuggabaldur“ (`:1157–1347`): `_close_gates`, `_free_from_gates`, `_gates_changed`, `_update_rooms`, `fight_pool`, `_start_fight`, `_finish_fight`, `roll_reward`, `_awake`, `_update_shadow`, `_shadow_spawn_pos`, `_on_oil_empty`, `_dismiss_shadow` |
| `states/run_debug.py` | `RunDebugMixin` | „Debug“ og „Álagspróf“ (`:1443–1654`): `_open_tiles`, `_debug_kill_all`, `debug_skip_room`, `debug_boss_step`, `stairs`, `_debug_skip_room`, `_debug_boss`, `_debug_spawn`, `setup_benchmark`, `_bench_keep_player`, `benchmark_fill` |
| `states/run_feel.py` | `RunFeelMixin` | „Hit stop“, „Game feel“ og „Hlustendur“ (`:1655–1838`): `time_scale`, `hit_stop`, `slow_motion`, `_feel`, `_apply_feel`, `_on_player_hit`, `_hurt_direction`, `_on_hp_fx`, `_on_enemy_killed`, `_on_damage_dealt`, `_on_boss_phase`, `_on_boss_defeated`, `_on_daybreak`, `_on_flare_used`, `_on_projectile_exploded`, `_on_oil_changed`, `_on_brazier_changed`, `_on_dash_used`, `_on_barrel_opened`, `_on_chest_opened`, `_on_pickup_taken` |
| `states/run_parts.py` | (engin) | allir fastar á einingastigi (`:77–180`), hjálparföllin `ambient_drift`, `vignette_strength`, `sight_radius_tiles`, `apply_zones`, `build_test_floor` (`:355`) og klasarnir `ActiveFlare`, `ActiveBlast`, `Zone`, `SpawnWarnings` (`:183–362`) (viðbót ritara: mixin-einingarnar þurfa þá, og innflutningur úr `run.py` væri hringtenging) |

- Verður ÁFRAM í `run.py` (frávik frá sviðum G7b, viðbót ritara):
  - `_draw_boss_card`: tvö próf skipta `solhvorf.states.run.draw_text` út með `monkeypatch` og lesa textana (`test_state_stack.py::test_m7_3_name_card_text_and_timing`, `::test_m7_4_name_card_3500_to_4500`); flytjist aðferðin les hún sitt eigið `draw_text` og prófin falla. Fer í „Teikning“.
  - `_emit` og `_banner` (almenn hjálparföll sem allar einingarnar nota).
  - Líftími, rúnir, hæðir, Huldukona, dauði, ábendingar, inntak, uppfærsla, teikning og `debug_info`.
- `run.py` flytur inn og endurútflytur öll nöfn úr `run_parts.py` og mixin-klasana, svo hvert nafn sem var til á einingastigi `run.py` sé það áfram (sami hlutur): `RunState`, `Zone`, `apply_zones`, `ActiveFlare` (próf), `BENCH_ENEMY_IDS`, `BENCH_MIN_PLAYER_DIST` (próf), `BOSS_CARD_MS` (`addons/boss_frame.py:506`), `build_test_floor` og öll hin.
- `run.py` fer úr 103 KB í um 55 KB (G7b áætlaði 45 KB; mælt: kaflarnir fjórir eru um 34 000 stafir og fastar og hjálparklasar um 13 000).

**Skrár.**

<!-- skrar
B solhvorf/states/run.py
N solhvorf/states/run_boss.py
N solhvorf/states/run_rooms.py
N solhvorf/states/run_debug.py
N solhvorf/states/run_feel.py
N solhvorf/states/run_parts.py
N tests/test_v04_split.py
-->

- Nýjar: `solhvorf/states/run_boss.py`, `run_rooms.py`, `run_debug.py`, `run_feel.py`, `run_parts.py`, `tests/test_v04_split.py`.
- Breyttar (pakkinn á þær í bylgjunni): `solhvorf/states/run.py`.
- Sameiginlegar (breytingu skilað sem kóðabút): engar. V04 setur enga búta annarra inn: S-lína V07 (`_start_boss_fight` sendir `gates_closed`) og krókar sem V06 kann að skila fara til samsetningar-`coder` eftir að allir hafa skilað, og hann setur þær inn í `states/run_boss.py` (og aðrar einingar skiptingarinnar) eftir skiptinguna, í merktan kafla (G1.3, G2.11).

**Próf sem breyta væntu gildi.** Engin. Ekkert próf breytist (V05 á prófin í bylgjunni).

**Viðmið.**

- `tests/test_v04_split.py`: `test_runstate_bases_in_order` (`RunState.__bases__` nákvæmlega eins og að ofan); `test_methods_unchanged` (mengi allra aðferða og eiginda sem `RunState` hafði fyrir skiptingu, skráð af `coder` úr óskiptri skrá og skrifað orðrétt í prófið, er HLUTMENGI aðferða og eiginda `RunState` eftir hana: allar eru enn til, svo síðari pakkar mega bæta við án þess að prófið falli; og hver þeirra er skilgreind í einingunni sem taflan segir); `test_old_module_names_still_exported` (listi allra nafna á einingastigi gömlu `run.py`, skrifaður orðrétt: hvert er til í `solhvorf.states.run`); `test_mixins_stateless` (enginn `__init__`, engin gögn á klasastigi); `test_draw_boss_card_stays_in_run_module` (`RunState._draw_boss_card.__module__ == "solhvorf.states.run"`).
- Stærð `run.py` er mæld (bæti) fyrir og eftir og skráð hér í viðmiðum V04 (markið um 55 KB, undir 60 KB); hún er EKKI próf, því síðari pakkar bæta við `run.py`.
- `coder` keyrir: `tests/test_v04_split.py`, `tests/test_p11_natttroll.py`, `tests/test_p12_jolakottur.py`, `tests/test_p13_gryla.py`, `tests/test_p31_cat_hall.py`, `tests/test_spawner.py` og `--smoke 1800` (ekki `test_state_stack.py`, sem V05 skiptir í sömu bylgju).
- Í hliði bylgjunnar: öll próf græn með sama fjölda; `--smoke 30000 --smoke-report` gefur ORÐRÉTT sömu línur og fyrir skiptinguna, að frátöldum línum sem INNIHALDA „hljóð“ (V07 bætir við línum sem byrja á „hljóð “ og breytir línunni „ólík hljóð spiluð: {n} (spilanir alls: {total})“, `strings.py:137`, með `door_lock` og nýju rásavali í sömu bylgju; G2.11); `--scenes` og `--scenes-compare` sýna 0 breyttar senur; benchmark innan ±5% af mælingunni fyrir.

**Ekki hluti af pakkanum.** Að endurskrifa, endurnefna eða sameina aðferðir; að skipta `update`, `_update_game` eða `draw`; breytingar á prófum; ný virkni.

**Skorið fyrst innan pakkans.** `run_feel.py` og `run_debug.py` (aðferðirnar haldast í `run.py`); `run_boss.py` og `run_rooms.py` skila mestu, því þær eru það sem Boss- og herbergjapakkar síðari bylgna þurfa.

### V05 · Prófainnviðir: skipting `test_state_stack.py`, `expected_counts.py`, samhliða hlið, `slow`

**Bylgja 1 · stærð M · úr: G7c + G7d + F8 (a, e) + F10 · þarf á undan: ekkert**

**Markmið.** Hliðið eftir hverja bylgju fer úr um 9 mínútum í um 2, `coder` getur keyrt hröð próf meðan á bylgju stendur, og pakki sem bætir við vopni breytir einni línu í einni skrá í stað 5–12 prófunarskráa annarra. Ekkert próf veikist: sama fjöldi, sömu fullyrðingar, nákvæm jafngildi. Þjónar framkvæmd allra síðari bylgna.

**Hvað verður til.**

- **Skipting (G7c).** `tests/test_state_stack.py` (246 KB, 337 föll, 345 próf) verður `tests/test_state_core.py` (öll án forskeytis), `test_state_m6.py`, `test_state_m7.py`, `test_state_m8.py`, `test_state_m9.py` (eftir forskeytunum `test_m6_` … `test_m9`, líka `test_m92_`/`test_m93_`), og `tests/_state_helpers.py` með öllu sem er ekki próf: innflutningum (líka þeim í miðri skrá, t.d. `from solhvorf.config import COLORS, GARMENTS, HUB`), föstum (`MS_PER_STEP`, `ICE_IDS`, `M84_KEYS`, …), hjálparföllum (`tap`, `_steps`, `_m8_game`, `_minimap_room_probe`, `_rgb`, …) og fixtures (`game`, `menu_game`, `run_game`, `test_room_game`, `over_game`, `victory_game`, `m9_run_game`), með `__all__` sem telur upp öll nöfnin (líka þau sem byrja á `_`). Nýju skrárnar: `from _state_helpers import *`. Prófin halda innbyrðis röð sinni. Gamla skráin hverfur. `tests/test_p10_hud.py:420` og `tests/test_runes.py:551` (`from tests.test_state_stack import _minimap_room_probe, _rgb`) fá `from _state_helpers import …`.
- **Talnaskráin (F10 + G7a, ákvörðun S3).** `tests/expected_counts.py`: ein dict, `EXPECTED`, gildi nú. Prófin sem talin eru upp lesa gildið þaðan; EINA breytingin í þeim er að bókstafleg tala eða listi verður `EXPECTED["…"]` (heiti prófa eins og `test_all_18_runes_have_classes` standa). Aðeins aðallotan breytir skránni eftir þetta. `test_state_stack.py::x` hér að neðan er prófið í nýju skránni sinni.

| Lykill | Gildi | Próf sem lesa hann |
|---|---|---|
| `weapons` | 4 | `test_achievements.py::test_table_order_and_targets` (markgildi `collector` og `master`), `::test_collector_on_last_weapon_purchase` (framvinda N − 1 og N), `::test_master_four_weapons_any_listener_order` (`weapons[:N-1]` og `weapons[N-1]` með `N = EXPECTED["weapons"]`, sama fullyrðing; framvinda N − 1 og N), `::test_master_without_stats_tracker_uses_run_weapon` (`list(WEAPONS)[:N-1]`, `[N-1]` og framvinda N − 1); `test_state_stack.py::test_m8_3_weapon_chest_buy_select_and_save` |
| `total_cost` | 2460 | `test_progression.py::test_total_cost_is_2460`, `::test_all_garments_full_match_section_6` |
| `garment_levels`, `garment_cost` | 17, 1710 | `test_state_stack.py::test_m8_3_all_17_levels_cost_1710`; `test_achievements.py::test_table_order_and_targets` (`knitting` 17) |
| `runes` | 18 | `test_runes.py::test_all_18_runes_have_classes`; `test_p15_screens.py::test_all_18_card_texts_fit_inside_card`; `test_state_stack.py::test_offer_with_one_left_shows_one_card_and_none_opens_nothing` |
| `runes_half` | 9 | `test_teacher_doc_facts.py::test_runes_half`, `::test_runes_rarity_and_combined` (`_check_table(t2, 9)`) |
| `staves` | 6 | `test_p20_staves.py::test_stave_data_shape`, `::test_hud_icons_below_silver_and_no_overlap`, `::test_drop_page_api_and_five_six_owned`; `test_p27_balance.py::test_six_staves_have_text_and_glyph` |
| `achievements` | 16 | `test_save.py::test_new_install_creates_default_file`; `test_state_stack.py::test_m92_achievements_screen_empty_and_full`; `test_p25_screens.py::test_sixteen_distinct_icons` |
| `stat_keys` | 20 | `test_stats.py::test_properties_are_save_data`; `test_state_stack.py::test_m92_stats_screen_empty_full_and_scroll`; `test_p25_screens.py::test_stats_all_twenty_texts_drawn_and_scroll_clamps` (textarnir; saga með 20 er `RUN_HISTORY_MAX` og stendur) |
| `history_keys` | 11 | `test_stats.py::test_history_entry_keys_and_values` |
| `settings` | 9 | `test_state_stack.py::test_m8_4_nine_rows_in_order_with_saved_values`; `test_p25_screens.py::test_settings_rows_unchanged_and_preview_reacts` |
| `save_version` | 1 | `test_save.py::test_default_save_matches_section_25`, `::test_new_install_creates_default_file`, `::test_version_0_migrated_to_1`, `::test_save_leaves_no_tmp_and_writes_utf8`; `test_state_stack.py::test_m8_headless_game_is_memory_only` (EKKI `test_save.py::test_migrate_0_to_1_function`, `test_save.py:178`: fallið sjálft skilar 1) |
| `sounds`, `loops` | 29, 4 | 33 = summan á hverjum stað: `test_audio.py::test_build_all_under_3_seconds` (`len(out) == 33`, `:186`), `::test_build_all_progress_callback` (`== 33` tvisvar, `:193`), fixture `audio` (`a.load_all() == 33`, `:248`), `::test_init_sets_mixer_format` (`len(audio.sounds) == 33`, `:256`); `test_state_stack.py::_m9_audio_game` (`game.audio.load_all() == 33`, `:5489`; fer í `tests/_state_helpers.py`), `::test_m9_boot_builds_33_sounds_under_3_s`, `::test_m9_smoke_with_audio_plays_sounds` (G2.14) |
| `mixer_channels` | 16 | `test_audio.py::test_init_sets_mixer_format` (`get_num_channels()`, `:255`; V07 breytir í 24) |
| `mixer_format` | `(22050, -16, 1)` | `test_audio.py::test_init_sets_mixer_format` (`pygame.mixer.get_init()`, `:254`); `test_state_stack.py::test_m9_game_audio_flags` (`:5529`, sama fullyrðing) |
| `particles` | 14 | `test_state_stack.py::test_particle_presets_cover_all_14` |
| `sprites` | 31 | `test_assets.py::test_all_31_sprites_exist_in_order`; `test_p01_addons.py::test_sprites_list_unchanged`; `test_p17_enemies.py::test_sprites_count_unchanged_and_new_sprites_distinct`; `test_p18_enemies.py::test_grids_in_extra_sprites_with_palette_letters`; `test_p22_boli.py::test_grids_in_extra_sprites_with_palette_letters` |
| `biomes` | 3 | `test_state_stack.py::test_stairs_next_floor_through_biomes_then_victory`; `test_p19_moods.py::test_biome_moods_are_the_three` |
| `room_types`, `rooms`, `combat_rooms` | 7, 10, 4 | `test_state_stack.py::test_strings_for_m2`, `::test_new_run_builds_80_by_48_floor_with_10_rooms`; `test_generator.py::test_size_and_room_types`, `::test_all_biomes_valid`, `::test_fallback_seed_floor`; `test_p29_teacher_doc.py::test_maps_differ_and_show_whole_floor` |
| `minimap_icon_rooms` | 5 | `test_p10_hud.py::test_minimap_icons_only_on_seen_special_rooms` |
| `menu_buttons`, `pause_buttons` | 5, 4 | `test_state_stack.py::test_main_menu_s_skips_disabled_and_enter_quits`, `::test_m8_4_main_menu_opens_settings_overlay_and_esc_closes`; `test_p04_menu.py::test_menu_moves_but_buttons_and_title_stay`, `::test_buttons_slide_in_and_end_on_layout`; `test_p15_screens.py::test_pause_four_buttons_in_order` |
| `events` | 5 | `test_p16_events.py::test_all_five_events_over_200_seeds_and_no_repeat_in_run` |
| `sound_ids`, `loop_ids` | listarnir `SOUNDS_17`, `LOOPS_17` | `test_audio.py` (efst í skránni; `::test_sound_ids_are_exactly_chapter_17`, `::test_every_sound_valid`) |
| `achievement_ids`, `stat_key_names` | mengin `ACHIEVEMENTS_16`, `STAT_KEYS` | `test_save.py` (skilgreind efst í skránni): `ACHIEVEMENTS_16` lesið af `::test_default_save_matches_section_25`, `::test_new_install_creates_default_file` (líka `len(...) == 16`, sem verður `len(EXPECTED["achievement_ids"])`) og `::test_version_0_migrated_to_1`; `STAT_KEYS` af `::test_default_save_matches_section_25` og `::test_new_install_creates_default_file` |
| `settings_defaults`, `settings_rows` | dict í `test_default_save_matches_section_25`; `M84_KEYS` | `test_save.py`; `test_state_stack.py` (M8-4 prófin) |
| `boss_ids` | `("natttroll", "jolakottur", "gryla")` | `test_save.py::test_default_save_matches_section_25` (`bosses_defeated`) |
| `pools` | `{2: {…5 verur}, 3: {…6 verur}}` | `test_state_stack.py::test_m7_floor2_pool_is_complete`; `test_p17_enemies.py::test_pool_1_has_utburdur_and_others_unchanged`; föstu `ICE_IDS` og `CAVE_IDS` í `tests/_state_helpers.py` leiðast af `EXPECTED["pools"]` (`set(EXPECTED["pools"][2])`, `set(EXPECTED["pools"][3])`), svo líka `::test_m7_floor2_fight_spawns_only_pool`, `::test_m7_floor2_elite_is_vatnanykur`, `::test_m7_2_fight_pool_is_config_pool_on_all_floors`, `::test_m7_2_floor3_fight_spawns_pool_and_stufar_in_threes`, `::test_m7_2_floor3_elite_is_leppaludi` |
| `addon_names` | `ALL` (16 nöfn) | `test_p26_perf.py` (`ALL`, lína 407) |

- **`slow`-merkið (G7d, F8 e).** `pyproject.toml` (aðeins `[tool.pytest.ini_options]`): `testpaths = ["tests"]` (viðbót ritara: svo skriftur í `build/` safnist aldrei) og `markers = ["slow: langt próf (smoke ≥ 3000 skref, senur, afköst)"]`. Merkt: `test_state_stack.py::test_m6_smoke_6000_steps_covers_fights_and_is_deterministic`, `::test_m7_5_smoke_20000_covers_all_bosses_victory_and_death`, `::test_m8_3_smoke_passes_through_hub` (9000), `::test_m8_4_smoke_3000_returns_zero`, `::test_m92_smoke_6000_has_history`; `test_p16_events.py::test_smoke_6000_with_events`; `test_p19_moods.py::test_smoke_6000_returns_zero`; `test_p20_staves.py::test_smoke_6000`; `test_p21_events.py::test_smoke_6000`; `test_p12_jolakottur.py::test_dark_cat_nothing_on_main_layer_only_near_eyes_on_emissive`; öll `tests/test_p26_perf.py` (`pytestmark`); öll í `tests/test_scenes.py` nema `test_discover_finds_all_scenes` og `test_duplicate_name_is_rejected`.
- **Samhliða keyrsla (G7d, F8 a).** `tools/run_tests.py [--jobs N] [--fast] [--measure] [-- pytest-rofar]`: skiptir `tests/test_*.py` í N hópa (sjálfgefið `min(6, os.cpu_count())`) eftir töflu `FILE_SECONDS` í skriftunni (upphafsgildi úr `build/v3/f/dur_*.txt` og `build/v3/g/dur*.txt`; óþekkt skrá 5 s; lengsta-fyrst-gráðug skipting); keyrir hvern hóp sem `sys.executable -m pytest -q -p no:cacheprovider --basetemp=build/run_tests/tmp<i>` úr rót verkefnisins; úttak hvers hóps í `build/run_tests/g<i>.log`; prentar per hóp fjölda og tíma, samtals og veggtíma; skilar 1 ef einhver hópur fellur EÐA ef samanlagður fjöldi prófa er annar en `pytest --collect-only -q` gefur. `--fast` bætir við `-m "not slow"`. `--measure` prentar nýja `FILE_SECONDS`-töflu til að líma inn. Ekkert nýtt safn (ekki `pytest-xdist`).

**Skrár.**

<!-- skrar
N tests/test_state_core.py
N tests/test_state_m6.py
N tests/test_state_m7.py
N tests/test_state_m8.py
N tests/test_state_m9.py
N tests/_state_helpers.py
N tests/expected_counts.py
N tests/test_v05_infra.py
N tools/run_tests.py
N pyproject.toml
B tests/test_state_stack.py
B tests/test_p10_hud.py
B tests/test_runes.py
B tests/test_achievements.py
B tests/test_progression.py
B tests/test_teacher_doc_facts.py
B tests/test_p15_screens.py
B tests/test_p20_staves.py
B tests/test_p27_balance.py
B tests/test_save.py
B tests/test_p25_screens.py
B tests/test_stats.py
B tests/test_audio.py
B tests/test_assets.py
B tests/test_p01_addons.py
B tests/test_p17_enemies.py
B tests/test_p18_enemies.py
B tests/test_p22_boli.py
B tests/test_p19_moods.py
B tests/test_generator.py
B tests/test_p29_teacher_doc.py
B tests/test_p04_menu.py
B tests/test_p16_events.py
B tests/test_p26_perf.py
B tests/test_p21_events.py
B tests/test_p12_jolakottur.py
B tests/test_scenes.py
-->

- Nýjar: skrárnar fimm `tests/test_state_*.py`, `tests/_state_helpers.py`, `tests/expected_counts.py`, `tests/test_v05_infra.py`, `tools/run_tests.py`, `pyproject.toml`.
- Breyttar (pakkinn á þær í bylgjunni): `tests/test_state_stack.py` (eytt eftir færslu) og prófunarskrárnar í töflunni og slow-listanum, eingöngu vélrænt. `tests/test_weapons.py` breytist ekki: `::test_weapons_inherit_directly_from_weapon` ber saman MENGI nafna (`test_weapons.py:773–775`), ekki fjölda, svo enginn lykill `weapon_classes` er í talnaskránni (G2.33).
- Sameiginlegar (breytingu skilað sem kóðabút): engar. Kóðabútur V03 í `tests/conftest.py` (`content.ensure_loaded()`) fer til samsetningar (G1.3).

**Próf sem breyta væntu gildi.** Engin: sömu gildi, aðeins uppruni þeirra færist í `tests/expected_counts.py`.

**Viðmið.**

- `pytest --collect-only -q`: 2583 próf + ný próf bylgjunnar; listinn yfir heiti prófa (án skráarnafns, með breytum) úr fimm nýju skránum er nákvæmlega sá sami og úr `test_state_stack.py` fyrir skiptingu (345). `coder` vistar listann fyrir og eftir í `build/v05/` og ber saman.
- `git diff` á prófunum sýnir aðeins: færðan kóða, innflutninga, `EXPECTED["…"]` í stað bókstafs og `@pytest.mark.slow`.
- `tests/test_v05_infra.py`: `test_split_is_deterministic_and_complete` (hver prófunarskrá í nákvæmlega einum hópi; sama inntak gefur sömu hópa); `test_slow_marker_registered` (`pytest --markers` nefnir `slow`); `test_fast_collects_fewer` (`-m "not slow"` safnar færri prófum en heildin, og engu sem er á slow-listanum).
- `tools/run_tests.py --jobs 6` grænt; veggtími skráður (markið um 2 mínútur á 16 kjörnum í ró); `--fast` skráð (markið um 1 mínúta).

**Ekki hluti af pakkanum.** F8 (b) `draw`-rofi (í V06 fyrir fuzz), F8 (c) sameiginleg smoke-niðurstaða og (d) sameiginleg senuteikning (breyta því hvernig próf fá niðurstöðu sína); smoke, benchmark og `--play` í skriftunni (hliðið keyrir þau sér); breyting á nokkru gildi.

**Skorið fyrst innan pakkans.** Listarnir í talnaskránni (`sound_ids` til `addon_names`; tölurnar standa), svo `--measure`.

### V06 · Invariants, mörg seeds og umsátur

**Bylgja 1 · stærð L · úr: F3 + G6 · þarf á undan: V01, V02**

**Markmið.** Sjálfvirka prófunin FELLUR þegar Boss er utan salar, vera er í vegg eða utan læsts herbergis, leikmaður er lokaður inni, eða minni lekur: netið sem hefði gripið bæði P31 og Skottu. Bossar lifa í fyrsta sinn alla fasa í sjálfvirkri prófun (nú hefur enginn Boss komist úr 1. fasa og 7 af 13 mynstrum hafa aldrei keyrt), og `--smoke` sér fleiri kort en þau þrjú úr `fallback_seed`. Þjónar „aldrei frumgerð“.

**Hvað verður til.**

- `solhvorf/qa/invariants.py`: hreinar athuganir `check_<id>(game, run, state) -> list[Violation]` (breyta engu; `Violation(id, msg)`), og klasinn `Invariants(game, modes=None)` sem heldur teljurum, gerist áskrifandi að `game.events` ÁÐUR en fyrsta run hefst (utan scope runsins úr V02) og keyrir athuganirnar eftir hvert skref í `--smoke` (ekki í venjulegum leik). `MODES` (dict id → `"raise"`/`"collect"`) er sjálfgefinn hamur hverrar reglu; aðallotan færir reglu í `"raise"` þegar hún hefur verið hrein í heila bylgju, og I03 fer í `"raise"` frá bylgju 5 hvort sem er (þvingaðar hreyfingar nýju veranna, G3.30). Í hliði fellur aðeins brot í `raise`-ham; söfnuð brot eru talin í skýrslunni og skráð í `PROGRESS.md` (G2.27). Undanþegin veggreglum: `WALL_EXEMPT_IDS = ("sending", "skuggabaldur")` (G6 nefnir eiginleikann `ghost`, sem er ekki til).
- Reglurnar (F3 I01–I17 og G6 1–9 sameinaðar; uppruni í sviga):

| Id | Regla | Hamur | Tíðni |
|---|---|---|---|
| I01 | 0 ≤ lýsi ≤ `max_oil` (F3 I01, G6 6) | raise | skref |
| I02 | 0 ≤ HP ≤ `max_hp` ≤ `hp_cap`; silfur ≥ 0; engin NaN (F3 I02, G6 6) | raise | skref |
| I03 | Sunna innan korts og ekki í vegg; allar stöður `math.isfinite` (F3 I03, G6 1) | collect | skref |
| I04 | lifandi vera innan korts og ekki á vegg-tile, nema `WALL_EXEMPT_IDS` (F3 I04, G6 1) | collect | skref |
| I05 | Boss innan `hall_rect_px()` + 16 px meðan `ctx.boss_fight` (F3 I05, G6 2; P31) | raise | skref |
| I06 | vera virks bardaga í herbergi bardagans; mest 90 skref samfellt utan (F3 I06) | raise | skref |
| I07 | virkur bardagi án framvindu í 20 s leiktíma; framvinda = sömu atburðir og varðhundur V02 (F3 I07) | collect | skref |
| I08 | engin árás án viðvörunar: `player_hit` frá `source_id` S krefst þess að S hafi sent `telegraph`, eða átt `Attack` í telegraph-ástandi í `collision.attacks`, 250–5000 ms á undan; undanþegið `skuggabaldur`, `lava` (F3 I08; efri mörkin 5000 ms viðbót ritara) | collect | atburður |
| I09 | `player_hit.amount` er 1 eða 2 (F3 I09) | raise | atburður |
| I10 | lifandi verur bardaga ≤ `WAVES["max_alive"]`; hver er í `run.director.pool` (raunverulegt pool bardagans EFTIR krókum viðbóta, sem `WaveDirector.start` geymir; ekki `run.fight_pool()`) eða er elite (F3 I10, G6 5; G3.2) | raise | skref |
| I11 | vera ekki ósnertanleg samfellt > 10 s, nema Skuggabaldur, Boss í innkomu eða fasaskiptum og Grýla `shielded` (F3 I11; Grýla viðbót ritara) | collect | skref |
| I12 | Boss skynjanlegur (`seen()` og ekki `hidden`) minnst einu sinni á 12 s (F3 I12) | collect | skref |
| I13 | eftir `room_cleared` eru allar hurðir herbergisins opnar; við `doors_locked` er Sunna inni og laus (#65); bardagi virkur ⇔ `room_gates` bardaga- og Elite-herbergis læst. Nær ekki til `boss_gates`: í Boss-sal eru hliðin lokuð án þess að `director.active` sé satt (`run.py:1040`; G2.27) (F3 I13, G6 7) | collect | atburður + 60 skref |
| I14 | einn `Chest`, einn `RuneStone`, einn `Npc` á hæð; enginn `Stairs` fyrr en Boss fellur (F3 I14) | raise | `floor_entered` + 60 skref |
| I15 | `RunState` undir hverju yfirlagi; dýpt staflans ≤ 3 (F3 I15) | raise | skref |
| I16 | Boss-ræman (x 400–880, y 632–682) svört án Boss; borða- og ábendingakassar tómir þegar ekkert sést; aðeins með teikningu (F3 I16) | collect | 600 skref |
| I17 | `watchdog` og `enemy_returned` aldrei send (F3 I17) | raise | atburður |
| I18 | umsátur: Boss-bardagi virkur, Bossinn ekki `invulnerable`, HP óbreytt í 45 s: „Boss óaðgengilegur“ (G6 3) | raise | skref |
| I19 | enginn bardagi virkur: BFS um gólf frá tile Sunnu nær minnst einum dyrum eða stiga (G6 4) | collect | 60 skref |
| I20 | við `run_started`: eftir `gc.collect()` er mest 1 `RunState` á lífi og `events.listener_count()` (V02) ≤ grunnlína + 8; grunnlína = `listener_count()` við fyrsta `run_started` keyrslunnar, þegar Invariants og hlustendur `Game` eru skráðir (G6 8; lekinn; G2.28) | raise | atburður |
| I21 | `json.dumps(game.save_data)` tekst við `run_ended` (G6 9) | raise | atburður |

- Rofar (`main.py`, strengir í `strings.CLI`): `--invariants` (með `--smoke`), `--smoke-seed S` (seed allra runa OG botsins; sjálfgefið áfram `WORLD["fallback_seed"]`, svo próf sem eru til breytast ekki), `--smoke-siege`, `--smoke-nodraw` (heiti viðbót ritara). `Game.run(smoke_steps, screenshot=None, invariants=False, siege=False, seed=None, draw=True)`; sjálfgildin gefa nákvæmlega sömu hegðun og nú.
- `Game.advance_logic(events, frame_dt=FIXED_DT)` (sama form og F4 og V17 gera ráð fyrir; V44 bætir við `steps`): fyrri hluti `Game._advance` (`game.py:128–158`, inntak, uppfærslur, `audio.update`) dreginn út ÓBREYTTUR og skilar fjölda skrefa; `_advance(frame_dt, events)` kallar á hann og teiknar svo. `draw=False` notar aðeins `advance_logic` (úr F3 b og F4; V17 notar sama fall).
- Brot í `raise`-ham: smoke hættir, prentar `"BROT {id} í skrefi {step} (seed {seed}, hæð {biome}): {msg}"` og `Game.run` skilar 1. `--smoke-report` fær `"invariants: {n} brot safnað ({ids})"`.
- **Umsátur** (`"siege"` í kóða, „umsátur“ í texta; aðeins með `--smoke-siege`, svo `SMOKE_MODES` og `test_state_stack.py::test_m8_4_smoke_modes_and_boss_steps` haldast, ráðlagður kostur G6). `solhvorf/qa/siege.py`: `SiegeBot(seed)` (músin á Bossinum, LMB haldið, RMB á 90 skrefa fresti, Dash með líkum 0,01 úr eigin `Random`, heldur fjarlægð eftir vopni `SIEGE_RANGE_PX = {"atgeir": 26, "sax": 18, "slongva": 140, "stafur": 30}` ± 8 px, miðgildi prófíla F4; Esc aðeins á yfirlögum; aldrei F-takkar; `SIEGE_RELEASE_MS = {}` (vopn → ms): sé vopnið í töflunni er LMB sleppt í eitt skref á þeim fresti, svo vopn sem slá „á slepptu“ hleypi af. Taflan er tóm í V06; V28 bætir Rimmugýg og Boga við, G3.3) og `SiegeDirector`: í hverju runi er farið beint í salinn (`debug_boss_step()` → `"hall"`); meðan Boss-bardagi stendur er hann EKKI drepinn fyrr en eftir `SIEGE_MAX_S = 180` s leiktíma (G6), svo `debug_boss_step()`; Sunna ósæranleg (`iframes_ms` ≥ 1000 í hverju skrefi) og lýsi ≥ 50; öll eldstæði salarins kveikt þegar bardaginn hefst og á 30 s fresti; hafi fasinn ekki breyst á 60 s er HP sett á þröskuld næsta fasa + 1 svo næsta högg botsins klári fasaskiptin eftir venjulegu leiðinni (síðustu fjögur atriðin viðbót ritara: annars nást Skuggastökk, Myrkur og 3. fasi ekki). Mynstrin eru lesin af `run.boss.pattern` í hverju skrefi. Skýrslan: `"umsátur ({boss}): hæsti fasi {n}, mynstur {used}/{total}"` og `"VIÐVÖRUN: ónotað mynstur ({boss}): {names}"`.
- `tools/fuzz.py --seeds 20 --steps 6000 --jobs N [--seed-base 1]`: keyrir `main.py --smoke … --smoke-seed S --invariants --smoke-nodraw` í undirferlum, prentar fyrsta brot hvers seed og skilar 1 ef eitthvert brást.
- **`Enemy.threat_shapes() -> list[Attack]`** (F3; V17 notar það í `perception.py`): viðvaranir verunnar sem eru EKKI í `run.collision.attacks`. Sjálfgefið í `entities/enemies/base.py`: `[self.warning]` ef `getattr(self, "warning", None)` er til og ekki í `collision.attacks`, annars `[]`; það nær yfir áhlaup Nátttröllsins, Nykurs og Þorgeirsbola (`"segment"`, `natttroll.py:439`, `nykur.py:66`, `thorgeirsboli.py:447`), hringi Grýlu og Hurðaskellis og Kuldaský Skottu. `Jolakottur.threat_shapes()` bætir við Stökkinu meðan `pounce_aiming()` eða áhlaupið stendur: `Attack("segment", damage=0, …)` úr `pounce_line()` (`jolakottur.py:348`). (Almenna sjálfgildið í stað fimm sérútfærslna F3 er viðbót ritara.) I08 notar `telegraph`-atburði (nær allar verur og Bossar senda þá með `emit_telegraph`), `Attack` í telegraph-ástandi og `threat_shapes()`.
- `WaveDirector.start` (`world/spawner.py:123–143`) geymir pool bardagans: `self.pool = dict(pool)` á undan `plan_waves`, og `reset()` setur `self.pool = {}` (tvær línur; I10 les það). V21 setur krókinn `fight_pool` á undan þessari línu, svo `self.pool` sé alltaf pool EFTIR króka.
- Ekkert í `states/run*.py` þarf að breytast; finni `coder` krók sem vantar þar er honum skilað sem kóðabút, og samsetningar-`coder` setur hann inn eftir skiptingu V04 (G1.3).
- Kóðabútar V07 í skrár V06 (`main.py`: `--audio-dump`; `game.py`: `audio.report_lines()` aftast í `smoke_report_lines`; `strings.py`: `CLI["audio_dump"]` og `SMOKE_REPORT["sound_line"]`) fara til samsetningar-`coder` eftir að V06 og V07 hafa skilað, í merktan kafla (`# ── V07 ──`); sama um kóðabút V03 í `game.py` (`content.ensure_loaded()`). V06 setur þá ekki inn sjálfur (G1.3, G2.31).

**Skrár.**

<!-- skrar
N solhvorf/qa/__init__.py
N solhvorf/qa/invariants.py
N solhvorf/qa/siege.py
N tools/fuzz.py
B solhvorf/game.py
B main.py
B solhvorf/strings.py
B solhvorf/entities/enemies/base.py
B solhvorf/entities/bosses/jolakottur.py
B solhvorf/world/spawner.py :: WaveDirector.start geymir self.pool (pool eftir króka)
N tests/test_v06_invariants.py
N tests/test_v06_scenarios.py
N tests/test_v06_siege.py
-->

- Nýjar: `solhvorf/qa/__init__.py`, `solhvorf/qa/invariants.py`, `solhvorf/qa/siege.py`, `tools/fuzz.py`, `tests/test_v06_invariants.py`, `tests/test_v06_scenarios.py`, `tests/test_v06_siege.py`.
- Breyttar (pakkinn á þær í bylgjunni): `solhvorf/game.py`, `main.py`, `solhvorf/strings.py` (`CLI`, `SMOKE_REPORT`), `solhvorf/entities/enemies/base.py` og `solhvorf/entities/bosses/jolakottur.py` (`threat_shapes`) og `solhvorf/world/spawner.py` (`self.pool`); ekki í eigendatöflu bylgju 1, enginn annar pakki bylgjunnar snertir þær.
- Sameiginlegar (breytingu skilað sem kóðabút): engar (`states/run*.py` á V04; ekkert þarf þar). Bútar V03 og V07 í skrár V06 fara til samsetningar (sjá að ofan).

**Próf sem breyta væntu gildi.** Engin. `test_state_stack.py::test_m6_smoke_6000_steps_covers_fights_and_is_deterministic`, `::test_m7_5_smoke_20000_covers_all_bosses_victory_and_death` og `::test_smoke_bot_is_deterministic` standa, því sjálfgefið `--smoke` er óbreytt.

**Viðmið.**

- `tests/test_v06_invariants.py`: `test_threat_shapes_cover_charges` (Nátttröll, Nykur, Þorgeirsboli og Jólaköttur í telegraph áhlaups í alvöru sal eða herbergi: `threat_shapes()` skilar `"segment"` með `damage == 0`; Draugur í bið skilar `[]`); `test_rule_catches_violation[I01…I21]` (hvert brot sett upp viljandi í alvöru runi með `scenes.base`: Boss færður úr salnum, vera sett á vegg eða á gang í 91 skref, `player_hit` með `amount=3`, dyr læstar án bardaga, `watchdog` sendur, gömlu `RunState` haldið á lífi, `set()` í `save_data` o.s.frv.; rétt id í brotinu); `test_clean_smoke_600_has_no_violations`; `test_invariants_do_not_change_trace` (slow: sha1 atburðarásar 3000 skrefa eins með og án `--invariants`); `test_nodraw_same_trace` (slow: með og án teikningar, eftir `tools/v3/nodraw_equiv.py`, afriti V02); `test_smoke_seed_default_unchanged_and_other_seed_differs`; `test_raise_returns_1_and_prints_line`; `test_cli_flags_parse`.
- `tests/test_v06_scenarios.py` (slow, F3 c): hver vera í pool hverrar hæðar (15 tilvik) í 2 alvöru bardagaherbergjum × 3 seeds, 20 s, Sunna gengur og er varin (`protect`): 0 brot á I03–I06, I11, I12, I17. Hver Boss í alvöru sal (`boss_hall`): hver fasi þvingaður með HP og hvert af 13 mynstrum með `force_pattern`, 60 s hvert: 0 brot á I03, I05, I11, I12.
- `tests/test_v06_siege.py` (slow): umsátur um Nátttröllið (1. run) nær 3. fasa og keyrir `slam`, `boulders`, `charge` og `roar` án brota.
- Í hliði bylgjunnar: `--smoke 30000 --smoke-report --invariants` skilar 0; `tools/fuzz.py --seeds 20 --steps 6000` skilar 0; `--smoke 12000×B --smoke-siege --smoke-report --invariants`, þar sem B er fjöldi Bossa í `BOSSES` (36 000 með þremur, 48 000 með Djáknanum eftir V34, 60 000 með Orminum eftir V35; G1.31) skilar 0, og skýrslan sýnir hæsta fasa 3 hjá öllum Bossum og öll mynstur hvers (nú 13 af 13); `--smoke 6000` með og án `--invariants`: aukakostnaður á skref skráður (markið undir 0,02 ms, F3).
- Raunverulegt brot sem finnst í leiknum er skráð sem niðurstaða; reglan er hvorki veikt né færð í `collect` til að standast.

**Ekki hluti af pakkanum.** Heiðarlegur bot og `perception.py` (V17); varðhundurinn og netið sjálft (V01, V02); breytingar á `SmokeBot`, `SMOKE_MODES` eða `smoke_tick` án nýju rofanna; uppfærsla „Leyfðar viðbætur við skipanalínuna“ í `CLAUDE.md` (aðallotan).

**Skorið fyrst innan pakkans.** I08 og I16, svo Boss-hluti `test_v06_scenarios.py` (umsátrið nær yfir hann), svo `--smoke-nodraw` (fuzz keyrir þá með teikningu, um 4 × hægar). Aldrei skorið: `advance_logic` og `threat_shapes()` (V17 í bylgju 3 byggir á báðum og á ekki `game.py` né `entities/`).

### V07 · Hljóðstjórn lagfærð og mælanleg (`--audio-dump`)

**Bylgja 1 · stærð M · úr: B2 + B9 · þarf á undan: ekkert**

**Markmið.** Boss-innkoman heyrist í heild (í dag klippist `boss_intro` í 10 af 13 innkomum), Boss-lagið og drónið dofna inn og hlýða tónlistarsleðanum, drónið hverfur aldrei, og 14 óvinir sem deyja í einu heyrast sem eitt stærra högg. Hvert hljóð verður mælanlegt án eyrna, svo V15, V16, V22, V30, V37 og V45 hafi tölur að standast. Þjónar „aldrei frumgerð“: hljóð sem klippist eða hlýðir ekki sleða er það sem leikmaður tekur eftir.

**Hvað verður til.**

- **Villurnar fjórar**, allar í `solhvorf/audio/audio.py`, mældar í `build/v3/b/`, hver með próf í `tests/test_v07_audio.py`:

| # | Villa | Orsök (skrá:lína) | Mæling | Próf |
|---|---|---|---|---|
| 1 | `boss_intro` klippist strax | `find_channel(True)` (`audio.py:196`) virðir ekki `set_reserved(2)` (`:110`); drónið er á rás 0 svo `boss_intro` lendir á rás 1, og `set_boss_layer` ræsir Boss-lagið á rás 1 (`:261`) strax á eftir, því hlustandi `EVENT_SOUNDS` er skráður á undan `_on_boss_started` (`:317–323`) | `channel_test.txt` kafli 3; 10 af 13 innkomum í smoke (`boss_intro_estimate.py`) | `test_boss_intro_survives_boss_layer` |
| 2 | Boss-lagið fylgir sleða brellna og dofnar ekki inn | `_refresh_volumes` (`:147–156`) setur styrk brellna á allar rásir í `_plays` EFTIR styrk dróns og Boss-lags; `_plays` er aðeins hreinsað í `play()` (`_active`, `:166–178`), svo færslan `("boss_intro", rás 1)` lifir í 2,1 s | `boss_intro_capture.txt`: jafnt −19 til −23 dBFS frá fyrstu 250 ms í stað −13,4 og svo −26 | `test_boss_layer_obeys_music_slider` |
| 3 | Drónið byrjar á styrk brellna og án fade | síðasta hljóð baðstofunnar (t.d. `ui_select`) lenti á rás 0 og færsla þess situr í `_plays` | `channel_test.txt` kafli 5: rás 0 á 1,00 í 90 ramma eftir `floor_entered` í stað 0,30 | `test_drone_fades_in_after_menu_sound` |
| 4 | Drónið getur horfið | þegar 16 rásir eru uppteknar tekur `find_channel(True)` elstu rásina (rás 0); `_music_on` er enn sett svo lykkjan er ekki ræst aftur fyrr en á næstu hæð | `channel_test.txt` kafli 6 | `test_drone_survives_channel_exhaustion` |

- **Rásaval** `AudioManager._pick_channel(priority)` kemur í stað `find_channel(True)`: fyrsta lausa rás á bilinu `RESERVED_CHANNELS … n − 1`; sé engin laus er stolið frá brellu með lægstan forgang, elstu fyrst (færslan fer úr `_plays`); aldrei frá rás undir `RESERVED_CHANNELS`. Sé lægsti forgangur sem spilar JAFN forgangi nýja hljóðsins er stolið frá elstu brellunni með þann forgang; hafi nýja hljóðið lægri forgang en allt sem spilar er því sleppt og talið í `dropped[id]["priority"]` (G2.18).
- **Fráteknar rásir** `RESERVED_CHANNELS` 2 → 8: 0 drón, 1 Boss-lag, 2–5 tónlistarstofnar (V15), 6 umhverfi (V45), 7 hjartsláttur og Skuggabaldur (V22, V37). `AUDIO["mixer_channels"]` 16 → 24, svo brellur fá 16 rásir (8–23) í stað 14. `set_reserved(8)`.
- `_plays` er hreinsað í hverju `update()` (færsla fer þegar tíminn er liðinn, rásin er laus eða spilar annað hljóð). Færslurnar eru `(id, rás, endar_ms, Sound, gain)`; `_refresh_volumes` setur styrk rásar `sv × gain` (sv = sfx × master eins og nú), svo hækkun í sama ramma (hér að neðan) geymist í `gain` og þurrkast ekki út í næsta ramma (G2.18). `_refresh_volumes` snertir aldrei rás undir `RESERVED_CHANNELS` gegnum `_plays`. Sé `_music_on` sett en rás 0 spilar ekki lykkjuna ræsir `update()` hana aftur með sama gain; sama fyrir Boss-lagið á rás 1.
- **Ný eining `solhvorf/audio/policy.py`:** `RESERVED_CHANNELS = 8`; `PRIORITY`: 3 = `player_hurt`, `low_oil`, `telegraph`, `shadow`, `steal`, `boss_intro`, `boss_phase`, `boss_die`, `victory`, `game_over`; 2 = `hit`, `crit`, `enemy_die`, `explosion`, `flare`, `petrify`, `rune`, `door_lock`, `room_clear`; 1 = `swing`, `dash`, `throw`, `oil`, `silver`, `ignite`, `snuff`, `ui_move`, `ui_select`, `ui_back`; 0 = frátekið fyrir fótatak og `clink` (V22). Sæti `steal`, `victory`, `game_over`, `rune`, `door_lock`, `room_clear`, `ignite` og `snuff` eru viðbót ritara (B2 nefnir þau ekki). `priority_of(id)` og `limits_of(id)` lesa fyrst lyklana `"priority"`, `"retrigger_ms"` og `"max_same"` úr uppskriftinni í `sounds.RECIPES` (svo hljóð úr efnisskránni beri sín gildi), svo töfluna, svo sjálfgildin `AUDIO["retrigger_ms"]` (40) og `AUDIO["max_same_sound"]` (3).
- **Samlagning í sama ramma:** beiðni sem fellur á `retrigger_ms` hækkar `gain` þess eintaks sem er í gangi um 1,5 dB, mest +6 dB og styrkur rásar aldrei yfir 1,0; `play` skilar áfram `False` og `counts` breytist ekki. Fellur ekki undir `max_same`.
- **Hlið Boss-salar:** `_start_boss_fight` (`states/run.py:1038`) sendir nýjan atburð `gates_closed`; `EVENT_SOUNDS` fær línuna `("gates_closed", None, "door_lock")` (V22 skiptir í `gate_slam`).
- **Viðmót sem helst:** `play(sound_id)` hefur áfram EINA stöðubreytu og er kölluð með einni breytu innan einingarinnar, því `_m9_record_play` (`tests/test_state_stack.py:5493`; eftir V05 í `tests/_state_helpers.py`) setur `play(sound_id)` í stað `game.audio.play`. Ný gögn fara aldrei sem lykilorðsbreytur í `play` (V45 fær `play_at`).
- **Talning:** `AudioManager.requests[id]`, `counts[id]` (spilað, eins og nú) og `dropped[id][ástæða]` með ástæðunum `retrigger`, `max_same`, `priority`, `muted`. `report_lines()` skilar einni línu per id sem var beðið um, í röð `sounds.ALL_IDS`, með `SMOKE_REPORT["sound_line"]` = „hljóð {id}: beðið {asked}, spilað {played}, fellt {dropped}“ (snið `build/v3/b/smoke_analysis.txt`); null-hamur skilar `[]`.
- **`solhvorf/audio/analysis.py`** (hreint Python, ekkert pygame; FFT, Hann-gluggi, A-vegun og líkindi flutt úr `tools/v3/analyze_sounds.py:39–98, 215–220, 338–341, 369–386`, afriti V02 af `build/v3/b/`): `measure(samples, loop=False) -> dict` með `seconds`, `peak_dbfs`, `rms_dbfs`, `dba50` (A-vegið RMS í háværasta 50 ms glugga), `clipped` (sýni á ± `AUDIO["clip"]`), `bands` (hlutföll < 100, 100–300, 300–1000, 1000–3000, > 3000 Hz), `above_300`, `f_dom`, `last_rel`, og `seam_rel` fyrir lykkjur; `similarity(a, b)` = róf × umslag × lengdarhlutfall; `CLASSES` = níu styrkflokkar úr töflu B3 (sjá V16) auk `smatt` −28 og `umhverfi` −32 (viðbót ritara, fyrir V22 og V45), allir ± 2 dB; `SOUND_CLASS` fyrir hljóðin 29; lykillinn `"class"` í uppskrift gengur framar; `BASS_LAYERS = {"drone_hraun", "drone_is", "drone_hellir"}` og lykillinn `"bass": True` (undanþegin 300 Hz reglunni); `WORST_MIXES`: blöndurnar sex (bardagi, meiðsl, Elite deyr, Boss-fasi, Boss deyr, Blossi í hóp) og `mixdown(name, master, sfx, music) -> (toppur dBFS, hlutfall klemmt)`; `checks(id) -> [str]`: brellur: engin klipping, flokkur ± 2 dB, ≥ 30% orku yfir 300 Hz nema bassalag, síðasta sýni ≤ 2% af toppi, líkindi ≤ 0,85 við öll önnur. Lykkjur (`LOOP_IDS`, t.d. `drone_*` og `boss_layer`) eru undanþegnar flokkareglunni og lengdarreglunni: fyrir þær gildir aðeins engin klipping, samskeyti `seam_rel` < 5% og 300 Hz-reglan (nema `BASS_LAYERS`) (G2.19).
- **`--audio-dump DIR`** í `solhvorf/audio/dump.py` (`main(argv) -> int`; `main.py` vísar þangað á undan argparse, eins og `--play` í V17): `DIR/<id>.wav` fyrir hvert id í `sounds.ALL_IDS` (mono, 16 bita, 22050 Hz, með `wave` úr staðalsafninu); `DIR/mix_<blanda>.wav` (sex, 1,0 s, sjálfgildi); `DIR/metrics.txt` (ein lína per id: id, flokkur, s, toppur dBFS, RMS dBFS, dBA50, klemmd sýni, % < 100 / 100–300 / > 300 Hz, ráðandi tíðni, „í lagi“ eða listi yfir það sem fellur) og sama í `metrics.json`; `DIR/mixes.txt` (sex blöndur með sjálfgildum og með allt á 1,0). Les aldrei hljóðskrá. Neitar slóð sem er `save/` eða undir henni og skilar 1 áður en nokkuð er skrifað (hreint fall `forbidden(path)`). Skilar 0 þótt viðmið falli (prófin dæma), 1 við exception. Hvorki gluggi né pygame.

**Skrár.**

<!-- skrar
N solhvorf/audio/policy.py
N solhvorf/audio/analysis.py
N solhvorf/audio/dump.py
N tests/test_v07_audio.py
N tests/test_v07_analysis.py
B solhvorf/audio/audio.py
S main.py :: --audio-dump vísar á solhvorf.audio.dump.main á undan argparse
S solhvorf/game.py :: smoke_report_lines bætir audio.report_lines() aftast
S solhvorf/strings.py :: CLI["audio_dump"] og SMOKE_REPORT["sound_line"]
S solhvorf/states/run.py :: _start_boss_fight sendir gates_closed
S solhvorf/config.py :: AUDIO["mixer_channels"] 16 -> 24
T tests/expected_counts.py :: mixer_channels 16 -> 24
-->

- Nýjar: `solhvorf/audio/policy.py`, `analysis.py`, `dump.py`; `tests/test_v07_audio.py`, `tests/test_v07_analysis.py`.
- Breyttar (pakkinn á þær í bylgjunni): `solhvorf/audio/audio.py` (V07 á `audio/*` í bylgju 1).
- Sameiginlegar (breytingu skilað sem kóðabút): `main.py`, `solhvorf/game.py`, `solhvorf/strings.py` (V06 á þær); `solhvorf/states/run.py` (V04 á hana; eftir skiptinguna er `_start_boss_fight` í `states/run_boss.py`); `solhvorf/config.py` (enginn eigandi í bylgju 1). Allir bútarnir fara til samsetningar-`coder` eftir að bylgjan hefur skilað (G1.3, G2.11); `gates_closed` fer í `states/run_boss.py`.

**Próf sem breyta væntu gildi.** `tests/test_audio.py::test_init_sets_mixer_format`: `get_num_channels()` 16 → 24 (brellur fá 16 rásir utan átta frátekinna). Standast óbreytt: `::test_retrigger_40ms` og `::test_max_three_same_sound` (sjálfgildin 40 og 3), `::test_set_music_and_crossfade`, `::test_boss_layer_fades_in_over_intro`, `::test_boss_started_fades_in_boss_layer_and_defeat_fades_out`, `::test_sfx_channel_volume`, `::test_event_sounds` (fær sjálfkrafa tilvik fyrir `gates_closed`).

**Viðmið.**

- `tests/test_v07_audio.py`: `test_sfx_never_on_reserved_channel` (drón og Boss-lag í gangi, 30 brellur: hver `last_channel.id ≥ 8`); `test_boss_intro_survives_boss_layer` (drón í gangi, `boss_started`: rásin sem fékk `boss_intro` spilar það enn eftir 1,0 s; rás 1 spilar `boss_layer` á styrk 0 ± 0,01 strax og á music × master / 2 ± 0,03 eftir 1600 ms); `test_boss_layer_obeys_music_slider` (Tónlist 0: rás 1 á 0 í hverjum ramma fyrstu 2,5 s, líka eftir brellur); `test_drone_fades_in_after_menu_sound` (`ui_select` án dróns, svo `floor_entered`: rás 0 ≤ 0,05 eftir 1 ramma og music × master ± 0,02 eftir 30 ramma); `test_drone_survives_channel_exhaustion` (40 löng hljóð á 50 ms fresti: rás 0 spilar enn drónið 1 s síðar); `test_priority_steal_and_drop`; `test_same_frame_boost` (6 × `enemy_die` í sama ramma: `counts["enemy_die"] == 1`, styrkur rásar sfx × master × 10^(6/20), klemmt við 1,0); `test_plays_cleaned_in_update`; `test_play_has_one_positional_parameter`; `test_gates_closed_on_real_boss_hall` (alvöru hæð, sal náð: `door_lock` einu sinni); `test_report_lines` (`Game.run(smoke_steps=1500)` með hljóði: beðið = spilað + fellt fyrir hvert id); `test_update_cost` (10 000 × `update` með drón, Boss-lagi og 10 brellum: meðaltal < 0,1 ms; mælt nú 1,3 µs).
- `tests/test_v07_analysis.py`, á gervimerkjum en ekki hljóðum leiksins (V16 breytir þeim): 1 kHz sínus gefur A-leiðréttingu 0 ± 0,3 dB; 50 Hz sínus ≥ 99% undir 100 Hz; klemmdur ferhyrningur `clipped > 0`; `similarity(x, x) == 1`; `test_audio_dump_writes_wav_and_metrics(tmp_path)` (`len(sounds.ALL_IDS)` WAV með réttum sýnafjölda, 22050 Hz, mono; ein lína per id í `metrics.txt`; sex `mix_*.wav`); `test_forbidden_save_path`; `test_main_audio_dump_returns_0`.
- `python main.py --audio-dump build/audio/v07` skilar 0 á undir 10 s, og `metrics.txt` sýnir það sem kafli 2 í úttektinni taldi upp (`shadow`, `low_oil`, `game_over` með 0% yfir 300 Hz; `ui_select` 9 dB yfir sínum flokki).
- Aðallotan keyrir `tools/v3/channel_test.py` og `tools/v3/boss_intro_capture.py` (afrit V02 af `build/v3/b/`) aftur: kaflar 3, 5 og 6 sýna rétta hegðun, og mælt RMS hvers 250 ms glugga eftir `boss_started` er innan 3 dB frá væntu.
- `--smoke 30000 --smoke-report --invariants` skilar 0; línurnar sem voru fyrir eru óbreyttar (nýju línurnar byrja á „hljóð “ og koma aftast); ekkert fellt vegna `priority`.
- Þarf mannlega prófun: við stoppið eftir bylgju 2, á fartölvunni, 2 mínútur: ganga inn í sal Nátttröllsins með Tónlist á 0 (Boss-púlsinn á ekki að heyrast) og svo á 60% (drunurnar í `boss_intro` rísa í um 2 s og púlsinn dofnar inn á um 3 s).

**Ekki hluti af pakkanum.** Ný hljóð og breyttar uppskriftir (V16, V22), tónlist (V15), pan, fjarlægð og ducking (V45), stillingar (V19), `--benchmark` með hljóði (`test_update_cost` kemur í staðinn), texti kafla 17 í DESIGN.md (aðallotan).

**Skorið fyrst innan pakkans.** Hækkun styrks í sama ramma; skipting `dropped` eftir ástæðu (ein tala dugar); `mix_*.wav`. Aldrei skorið: rásavalið, hreinsun `_plays`, endurræsing dróns og `--audio-dump` með `metrics.txt`.

## 6.2 · Bylgja 2 · Fyrsta sýn

### V08 · Vistun v2: slóðir, uppfærsla, afrit, sýnileg mistök

**Bylgja 2 · stærð M · úr: G3 + D0 (vistunarhlutinn) · þarf á undan: V03, V05**

**Markmið.** Framvindan týnist aldrei og leikmaðurinn veit alltaf hvar hún er: leikurinn vistar í notendamöppu óháð því hvaðan hann er ræstur, tekur eldri vistun með sér án þess að snerta hana, á afrit þegar skrá skemmist og segir frá þegar vistun bregst. Þjónar „aldrei frumgerð“ (týnd framvinda er versta villa leiks) og er forsenda V18, V21, V31 og allra pakka sem bæta við vistunarlyklum.

**Hvað verður til.**

1. `solhvorf/core/paths.py` (flytur ekki inn pygame; les `config.SAVE_PATH`):
   - `app_dir()`: `os.path.dirname(sys.executable)` ef `getattr(sys, "frozen", False)`, annars rót verkefnisins (mappan fyrir ofan `solhvorf/`).
   - `user_dir()`, í þessari röð: `SOLHVORF_HOME` ef sett; `<app_dir>/save` ef `<app_dir>/portable.txt` er til; Windows `%APPDATA%\Solhvorf` (vanti `APPDATA`: `~\AppData\Roaming\Solhvorf`); macOS `~/Library/Application Support/Solhvorf`; annars `$XDG_DATA_HOME/solhvorf` (sjálfgefið `~/.local/share/solhvorf`). Býr ekki til möppuna.
   - `save_file()` = `user_dir()/save.json`; `log_dir()` = `user_dir()/logs` (V18 skrifar þangað).
   - `legacy_saves()`: `<app_dir>/<SAVE_PATH>` og `<cwd>/<SAVE_PATH>`, án tvítekninga og án `save_file()` sjálfrar (portable-hamur). Skilar `[]` ef `SOLHVORF_HOME` er sett (próf og tól), svo próf sem búa til `Game` í glugga (V09, V18) lesi aldrei `save/` notandans (G2.12).
   - `import_legacy_save()`: sé `save_file()` ekki til en eitthvað í `legacy_saves()`: `shutil.copy2` yfir í `save_file()` (mappan búin til), skilar upprunaslóðinni; annars `None`. Upprunaskráin er AÐEINS lesin. `OSError` → `None` og viðvörun í log.
   - `game_save_path(headless)`: `None` ef headless (vistun í minni eins og nú, `game.py:61–62`); annars `import_legacy_save()` og svo `save_file()`.
2. `meta/save.py`, útgáfa og uppfærsla: `SAVE_VERSION = 2` (`config.py:14`), `_DEFAULT_SAVE["version"]` 1 → 2. `migrate_1_to_2(data)` er hreint: `out = dict(data)`, `out["version"] = 2`, `out["upgrades"] = []`. `MIGRATIONS = {0: migrate_0_to_1, 1: migrate_1_to_2}`. `migrate_0_to_1` stendur óbreytt (frávik frá G3, sem vildi frysta v1-sjálfgildin: `tests/test_save.py::test_migrate_0_to_1_function` fullyrðir `out["settings"] == default_save()["settings"]` og félli um leið og stillingar bætast við; `deep_merge` við núverandi sjálfgildi kemur hvort eð er á eftir). Engir aðrir lyklar bætast við hér: þeir koma úr skráningum annarra pakka.
   - **Afrekin úr skránni (G2.2):** efst í `meta/save.py` er `content.ensure_loaded()` kallað (V03); `_ACHIEVEMENT_IDS` = grunnidin 16 (`_BASE_ACHIEVEMENT_IDS`, óbreytt röð) + id `REGISTRY.achievements` í skráningarröð, reiknað við innflutning, og `_DEFAULT_SAVE["achievements"]` byggt úr því. Nafnið `_ACHIEVEMENT_IDS` helst (próf og `meta/achievements.py` flytja það inn). Með tímabundna `Registry` í `_registry()` fær `default_save()["achievements"]` afrek hennar.
3. Tenging við efnisskrána (svo enginn pakki eftir bylgju 2 snerti `meta/save.py`). V03 skilar `reg.save_default(path, value)` sem safnar aðeins í `reg.save_defaults` (`(tuple slóðar, gildi)`); V08 bætir við í `solhvorf/content/__init__.py`:
   - `save_default(path, value, clamp=None)`: `path` eins og í V03: tuple (`("meta", "unlocks")`, `("achievements", "<id>")`) eða strengur sem er lykill á EFSTA stigi (`"controls"`); punktur er EKKI aðskilnaður og strengur með „.“ kastar `ValueError` (G3.42); geymt sem tuple. `ValueError` líka ef slóðin er þegar skráð eða `json.dumps(value)` bregst; `clamp` geymt í `reg.save_clamps[slóð]`. Snið `reg.save_defaults` helst eins og V03 skilgreinir það.
   - `save_upgrade(uid, fn)` (viðbót ritara): `fn(data)` lagar eldri vistun EINU SINNI (t.d. V21: „vistun með minnst eitt run fær allt sem var til í `v2.2` opið“); `ValueError` ef `uid` er til; listi `reg.save_upgrades`. Án þessa getur síðari pakki ekki lagað vistun sem var þegar uppfærð í `version` 2 (notandinn ræsir leikinn eftir bylgju 2).
   - `meta/save.py` les `content.REGISTRY` letilega, við hvert kall, í gegnum `_registry()` (próf skipta því út fyrir tímabundna `Registry`); pakkar flytja aldrei inn `meta.*` (regla V03). `default_save()`: djúpt afrit af `_DEFAULT_SAVE`, skráð sjálfgildi á slóðum sínum og `"upgrades": [öll skráð uid]` (ný vistun þarf enga uppfærslu). `ValueError` ef skráð slóð er þegar í kafla 25, foreldri hennar er ekki dict, eða hún byrjar á `version` eða `upgrades`.
   - `load()`, á eftir `deep_merge`: hver skráð uppfærsla sem er ekki í `data["upgrades"]` keyrir og bætist í listann. Uppfærsla sem kastar er sleppt (ekki merkt; reynd næst) og `last_error` sett: kast má aldrei senda vistun í `save.corrupt.json`.
   - `clamp()`: skráð gildi með aðra JSON-tegund en sjálfgildið (dict, list, str, bool, tala; sjálfgildi `None` leyfir allt) fær sjálfgildið; svo `reg.save_clamps[slóð](value)` ef til (kast → sjálfgildi).
4. Afrit og öryggi í `SaveManager`:
   - `save.bak.json`: fyrsta vel heppnaða `save()` hvers `SaveManager` afritar þá `save.json` sem er á diski (ef til) á undan skrifunum; seinni vistanir sömu keyrslu snerta afritið ekki.
   - `save.v<n>.bak.json` (hér `save.v1.bak.json`): hafi `load()` uppfært úr útgáfu n, er upprunalega skráin afrituð á undan fyrstu skrifum; aldrei yfirskrifað. Mistakist afritið heldur vistunin áfram.
   - Skemmd `save.json` (ógilt JSON, ekki dict, tegundavilla): `save.corrupt.json` eins og nú (`save.py:253–261`), svo er `save.bak.json` reynd sömu leið (migrate, merge, upgrades, clamp) og skrifuð sem `save.json`; sjálfgildi aðeins ef afritið er líka ónothæft.
   - `version` > 2: afrit í `save.v<n>.newer.json` ef það er ekki til (viðbót ritara: annars eyðir önnur ræsing hreina afritinu); gögnin fara í gegnum `deep_merge` og `clamp`, óþekktir lyklar og `version` haldast.
   - `fh.flush(); os.fsync(fh.fileno())` á undan `os.replace` (`save.py:273–275`).
   - `SaveManager.notices`: listi af `(lykill, dict)` sem `load()` fyllir: `("from_backup", {})`, `("corrupt", {})`, `("newer", {"name": "save.v3.newer.json"})`.
5. Sýnileg mistök. `Game` (kóðabútur): `save_path = paths.game_save_path(self.headless)` þegar `save_path` er ekki gefið; `Game.notify(key, **fmt)` setur `("text", strings.TOAST[key + "_title"], strings.TOAST[key + "_body"].format(**fmt))` í `self.toasts`; hver færsla í `self.saves.notices` fer í `notify` eftir að `self.toasts` er til (`game.py:110`); bregðist `Game.save()` með slóð: viðvörun í `logging.getLogger("solhvorf.save")` og, einu sinni í keyrslu, `notify("save_failed", folder=<mappa skráarinnar>)`. `draw_toast` (kóðabútur): `("text", titill, lína)` teiknast í stað „Achievement opnað“ og nafns, rammi í `UI["danger"]`; of löng lína stytt frá vinstri með „…“ að `toast_rect().w − 20` px. Log-línur eru tæknilegar og standa í kóða eins og villuboð gera nú (`scenes/__init__.py:73`).
6. `solhvorf/content/packs/v08_vistun.py` skráir í `TOAST` (`reg.strings`):

| Lykill | `_title` | `_body` |
|---|---|---|
| `save_failed` | Ekki tókst að vista | `{folder}` (G3: „Ekki tókst að vista: <mappa>“) |
| `from_backup` | Vistunin var skemmd | Síðasta afrit var hlaðið (viðbót ritara) |
| `corrupt` | Vistunin var skemmd | Byrjað upp á nýtt · save.corrupt.json geymd (viðbót ritara) |
| `newer` | Vistun úr nýrri útgáfu | Afrit: `{name}` (viðbót ritara) |

**Skrár.**

<!-- skrar
N solhvorf/core/paths.py
N solhvorf/content/packs/v08_vistun.py
N tests/test_v08_vistun.py
B solhvorf/meta/save.py
B solhvorf/config.py
B solhvorf/content/__init__.py
S solhvorf/game.py :: save_path úr paths.game_save_path, Game.notify, notices í toasts, toast þegar vistun bregst
S solhvorf/ui/hud.py :: draw_toast teiknar ("text", titill, lína) með ramma í UI["danger"]
B tests/conftest.py :: SOLHVORF_HOME = build/test_home/<pid> við innflutning; session-fixture fjarlægir þá möppu eina í lokin
T tests/expected_counts.py :: save_version 1 -> 2
-->

- Nýjar: `solhvorf/core/paths.py`, `solhvorf/content/packs/v08_vistun.py`, `tests/test_v08_vistun.py`.
- Breyttar (pakkinn á þær í bylgjunni): `solhvorf/meta/save.py`, `solhvorf/config.py` (`SAVE_VERSION`; `SAVE_PATH` helst sem nafn eldri slóðar), `solhvorf/content/__init__.py` (`save_default` fær `clamp`, ný `save_upgrade`; enginn annar á skrána í bylgju 2), `tests/conftest.py` (`SOLHVORF_HOME` á `build/test_home/<pid>`, innan verkefnismöppunnar (G2.47); `pid` svo samhliða hópar `tools/run_tests.py` rekist ekki á; session-fixture fjarlægir aðeins möppuna sem hún bjó til; enginn annar pakki bylgju 2 snertir skrána).
- Sameiginlegar (breytingu skilað sem kóðabút): `solhvorf/game.py` (V09), `solhvorf/ui/hud.py` (V10). Kóðabútur V09 í `meta/save.py`: `SaveManager.created_new`, satt aðeins þegar `load()` fann enga vistun (hvorki í notendamöppu né eldri `save/`); `Game` (V09) setur fullscreen í glugga þegar það er satt. `_DEFAULT_SAVE["settings"]["fullscreen"]` helst `False` og `default_save()` breytist ekki vegna þess. Allir þrír bútarnir fara til samsetningar-`coder` eftir að bylgjan hefur skilað (G1.3).

**Próf sem breyta væntu gildi.** `version` 1 → 2 af því að sniðið hækkar einu sinni í v3 (talnaskráin, lykill `save_version`): `tests/test_save.py::test_default_save_matches_section_25`, `::test_new_install_creates_default_file`, `::test_version_0_migrated_to_1` (heitið stendur), `::test_save_leaves_no_tmp_and_writes_utf8`, `tests/test_state_m8.py::test_m8_headless_game_is_memory_only` (var í `test_state_stack.py:4149`; V05 skiptir skránni). Standa ÓBREYTT og lesa EKKI úr talnaskránni: `test_migrate_0_to_1_function` (fallið skilar enn 1), `test_deep_merge_fills_missing_keys`, `test_deep_merge_keeps_unknown_keys`, `test_wrong_types_never_crash`, `test_corrupt_file_renamed_and_defaults_written`, `test_save_replaces_existing_file` (`listdir == ["save.json"]` helst: fyrsta vistunin þar er í `load()` á tómri möppu, svo ekkert afrit verður til).

**Viðmið.**

- `tests/test_v08_vistun.py`: `test_user_dir_order` (`SOLHVORF_HOME` > `portable.txt` > kerfi; `monkeypatch` á `sys.platform`, `APPDATA`, `XDG_DATA_HOME`); `test_app_dir_frozen` (`sys.frozen`, `sys.executable` í `tmp_path`); `test_legacy_save_copied_once_never_modified` (`monkeypatch.delenv("SOLHVORF_HOME")`, `app_dir` og `APPDATA` í `tmp_path`; afrit til, `mtime_ns`, stærð og bæti upprunans óbreytt, annað kall skilar `None`); `test_v1_to_v2_keeps_everything` (föst v1-gögn úr kafla 25 með framvindu: silfur, flíkur, vopn, achievements og run-saga óbreytt; `save.v1.bak.json` bæti-fyrir-bæti eins og upprunalega skráin og óbreytt eftir aðra vistun); `test_v1_without_progress_equals_default` (`{"version": 1}` og kafla-25-skráin verða nákvæmlega `default_save()` með ÖLLUM skráningum `content.load_all()`: verndar síðari pakka sjálfkrafa); `test_v0_to_v2`; `test_newer_version_copied_and_kept`; `test_corrupt_falls_back_to_bak`; `test_bak_written_once_per_manager`; `test_save_default_and_upgrade` (`_registry()` skilar tímabundinni `Registry`: sjálfgildi fyllt, röng tegund → sjálfgildi, `clamp` keyrt, tvítekning og slóð í kafla 25 → `ValueError`, uppfærsla keyrir einu sinni og aldrei á nýrri vistun, uppfærsla sem kastar skemmir ekkert); `test_string_path_is_top_level_key` (`"controls"` = `("controls",)`; `"settings.mono"` → `ValueError`); `test_registered_achievements_in_default_save` (afrek skráð í tímabundna `Registry` fær `{"unlocked": False, "date": None, "progress": 0}` aftast í `default_save()["achievements"]`); `test_fsync_called`; `test_registered_values_roundtrip` (`default_save()` → vista → lesa = eins); `test_legacy_saves_empty_with_home` (`SOLHVORF_HOME` sett → `legacy_saves() == []`); `test_tests_never_read_project_save` (með `SOLHVORF_HOME` úr `conftest.py`: `Game(headless=False)` á dummy-rekli, vistun og lokun kalla hvorki `open`, `shutil.copy2` né `os.stat` á slóð undir `<app_dir>/save` (`monkeypatch` skráir slóðirnar); prófið sjálft snertir `save/` ekki, CLAUDE.md, G2.12).
- Eftir samsetningu (þurfa kóðabútana): `test_failed_save_toasts_once` (`Game(headless=True, save_path=<mappa>)`, tvær vistanir → eitt `("text", "Ekki tókst að vista", …)`); `test_headless_never_touches_user_dir` (`APPDATA` og `SOLHVORF_HOME` í `tmp_path`, `Game(headless=True)` og vistun → mappan tóm).
- `--smoke 30000 --smoke-report` gefur sömu línur og fyrir pakkann; `--scenes-compare` sýnir 0 breyttar senur. `save/` er hvorki lesin né stimpluð í hliðinu (CLAUDE.md); vörnin er `test_tests_never_read_project_save` og `legacy_saves() == []` með `SOLHVORF_HOME`.
- Þarf mannlega prófun: fyrsta ræsing í glugga eftir bylgju 2: framvindan er öll til staðar, `%APPDATA%\Solhvorf\save.json` og `save.v1.bak.json` eru til, `save/save.json` er óbreytt; með `SOLHVORF_HOME` á skrifvarða möppu birtist rauða tilkynningin einu sinni.

**Ekki hluti af pakkanum.** Hlið á efni, `--fresh` og `HubFeature` (V21). Lyklar annarra pakka (þeir skrá sína með `reg.save_default` / `reg.save_upgrade`): stillingar 9 → 16 (V19), `controls` (V40), `meta.unlocks` (V21), `meta.skammdegi` og nýir lyklar run-sögu (V26) o.s.frv. Vistun í miðju runi (S13). Lás gegn tveimur eintökum á sömu vistun. Log-skrá og `install_logging()` (V18; hér aðeins `logging.getLogger`). Slóð vistunar í „Um leikinn“ (V48). Kafli 25 í `DESIGN.md` (aðallotan).

**Skorið fyrst innan pakkans.** Tilkynningarnar `from_backup`, `corrupt` og `newer` (hegðunin stendur, `save_failed` stendur); `portable.txt`; macOS- og Linux-greinarnar (Windows og `SOLHVORF_HOME` standa). Aldrei skorið: notendamappan og afritun eldri vistunar, `version` 2, `reg.save_default` / `reg.save_upgrade` tengd við `default_save()` og `load()`, `save.bak.json`, `fsync`.

### V09 · Glugginn: skölun, DPI, tákn, fullscreen, pása við fókusmissi, miðunarkross

**Bylgja 2 · stærð M · úr: A4, G2, E5 (liðir 1–3) · þarf á undan: V03, V04, V07**

**Markmið.** Fyrstu fimm sekúndurnar segja ekki lengur „frumgerð“: leikurinn fyllir skjáinn með jöfnum pixlum (×3 á 1080p, ×4 á 1440p), er skarpur á fartölvu með 150% skölun, hefur eigið tákn og miðunarkross, og Alt+Tab í bardaga pásar leikinn í stað þess að drepa Sunnu. Þjónar „aldrei frumgerð“.

**Hvað verður til.**

- **DPI.** `os.environ.setdefault("SDL_WINDOWS_DPI_AWARENESS", "permonitorv2")` efst í `main()` í `main.py` (áður en `pygame` er flutt inn) og í `Game.__init__` á undan `pygame.init()` þegar ekki er headless (svo `python -m solhvorf`, V31, fái það líka). Mælt í G2: awareness 0 → 2. SDL les vísinn við `display.init()`.
- **`solhvorf/core/window.py`** (hrein föll, prófanleg án glugga; fastar hér, ekki spilunartölur):
  - `VIEW_PX = (640, 360)`, `CHROME_PX = (16, 48)` (rammi og titilrönd), `TASKBAR_PX = 48`, `MIN_WINDOW_K = 2` (viðbót ritara: pygame-ce 2.5.8 hefur ekkert API fyrir nýtanlegt svæði skjáborðs; staðfest í `display.pyi`).
  - `usable_area(desktop) -> (w, h − TASKBAR_PX)`.
  - `window_scale(usable, chrome=CHROME_PX) -> k = max(1, min((uw − cw) // 640, (uh − ch) // 360))`.
  - `pick_start_fullscreen(usable, chrome=CHROME_PX) -> window_scale(usable, chrome) < MIN_WINDOW_K`.
  - `present_rect(size) -> (k, Rect)`: `k = max(1, min(w // 640, h // 360))`, rammi 640k × 360k miðjaður, afgangurinn svartur. 1920 × 1080 → (3, (0, 0, 1920, 1080)); 1366 × 768 → (2, (43, 24, 1280, 720)); 2560 × 1440 → k = 4; 3840 × 2160 → k = 6.
  - `map_event(ev, rect) -> Event`: músaratburður (`MOUSEMOTION`, `MOUSEBUTTONDOWN/UP`) fær `pos` í 1280 × 720: `x' = (x − rect.x) × 1280 // rect.w`, klemmt í 0–1279 (y eins, 0–719); annar atburður kemur óbreyttur til baka.
  - `make_icon() -> Surface` 32 × 32 `SRCALPHA`: 16 × 16 grunnmynd með `EXTRA_SPRITES["u_lukt"]` (9 × 12, `sprites.py:2709`) í (3, 2), sköluð ×2 (lampinn í (6, 4); sléttar hliðranir svo helmingun V31 í 16 × 16 sé nákvæm). Litir úr `PALETTE`, engin `convert()` (kallað á undan `set_mode`).
  - Gridið `ui_cursor` (11 × 11, stafir úr `PALETTE`: `W` hvítt, `k` = `OUTLINE`; gat í miðju; viðbót ritara eftir E5) er skráð með `reg.sprites({"ui_cursor": …})` í `solhvorf/content/packs/v09_window.py` (regla verkefnisins um grid, G2.40), ekki sem fasti í `core/window.py`:
    `.....k.....` · `....kWk....` · `....kWk....` · `....kWk....` · `.kkk.k.kkk.` · `kWWWk.kWWWk` · `.kkk.k.kkk.` · `....kWk....` · `....kWk....` · `....kWk....` · `.....k.....`
  - `cursor_scale(k) = k // 2 + 1` (k 2 → 2, 3 → 2, 4 → 3, 6 → 4) og `make_cursor(scale) -> pygame.cursors.Cursor((5s + s // 2, 5s + s // 2), yfirborð)`, teiknað úr `EXTRA_SPRITES["ui_cursor"]` (viðbót ritara).
- **`Game`** (`game.py`):
  - `self.window` er birtiflöturinn; `self.screen` er áfram 1280 × 720 og allt teiknar á hann. Headless: `set_mode(WINDOW)` óbreytt og `self.window is self.screen`.
  - Ræsing í glugga: `pygame.display.set_icon(make_icon())` á undan `set_mode`; `desktop = get_desktop_sizes()[0]`; `k = window_scale(usable_area(desktop))`; `set_mode((640k, 360k), pygame.RESIZABLE, vsync=…)` (vsync=0 ef villa; vsync þarf ekki `SCALED` frá 2.2.0, docstring 2.5.8); `self.screen = pygame.Surface(WINDOW).convert()`. Fullscreen ef stillingin segir það EÐA `pick_start_fullscreen` (stillingin er ekki yfirskrifuð).
  - **Ný vistun:** sé `self.saves.created_new` og ekki headless: `settings["fullscreen"] = True` og vistað, á undan `apply_settings()`. Sjálfgildið í `_DEFAULT_SAVE` helst `False` (frávik frá G2, sem setti það á `True`: það felldi `tests/test_save.py::test_default_save_matches_section_25` (`settings_defaults`), `tests/test_state_m8.py::test_m8_4_nine_rows_in_order_with_saved_values` (`values[4]` er `False`) og `::test_m8_4_f11_and_fullscreen_row_headless` (F11 á að gefa `True`)).
  - `present()`: headless ekkert. Annars: sé stærð gluggans önnur en síðast er `present_rect` reiknað, glugginn fylltur svörtu einu sinni og `self._target = window.subsurface(rect)` geymt; svo `pygame.transform.scale(self.screen, rect.size, self._target)` (k = 2 og 1280 × 720: `blit`). Ekkert nýtt `Surface` í ramma. `step_frame`: `_advance` → `present()` → `flip()`.
  - `_apply_fullscreen(on)`: `pygame.Window.from_display_module()` (geymt): `set_fullscreen(desktop=True)` / `set_windowed()`, stærð (640k, 360k) með `window_scale` og `position = pygame.WINDOWPOS_CENTERED`; svo `self.window = display.get_surface()`. `pygame.error` → fyrra ástand helst. `_apply_vsync`: `set_mode(núverandi stærð, RESIZABLE, vsync)` og fullscreen sett aftur ef það var á.
  - Í `_advance`, á undan `InputManager`: músaratburðir fara um `map_event`; `KEYDOWN` Enter með `getattr(ev, "mod", 0) & KMOD_ALT` → `toggle_setting("fullscreen")` og atburðurinn fer EKKI í `InputManager` (Enter staðfestir ekki); `VIDEORESIZE`/`WINDOWSIZECHANGED` → `present_rect` aftur.
  - **Fókus:** `WINDOWFOCUSLOST` eða `WINDOWMINIMIZED` → ef `settings.get("mute_unfocused", True)`: `audio.pause()`; ef `settings.get("auto_pause", True)`: `stack.top.on_focus_lost()` ef til. `WINDOWFOCUSGAINED`/`WINDOWRESTORED` → `audio.resume()`. Lyklunum er sleppt eins og nú (`input.py:102`).
  - **Lágmörkun:** `self._minimized` (á við `WINDOWMINIMIZED`, af við `WINDOWRESTORED`/`WINDOWFOCUSGAINED`); meðan á: engin teikning, `present` né `flip`, og `clock.tick(10)` í `run()`.
  - **Bendill:** `_update_cursor()` einu sinni á ramma (ekki headless): kross ef `stack.top` er `RunState` eða `HubState` með `panel is None` og `settings.get("crosshair", True)`; annars `pygame.SYSTEM_CURSOR_ARROW`. Sett aðeins þegar tegund eða k breytist.
- **`AudioManager.pause()` / `resume()`** (`audio/audio.py`): `pygame.mixer.pause()` / `unpause()`; `resume` gerir aðeins eitthvað eftir `pause`; null-hamur: ekkert.
- **`RunState.on_focus_lost()`** (kóðabútur í skrá V10; samsetning): ef `game.stack.top is self`, `self._death_ms is None` og Sunna lifir: `push(PauseState(game), run=self)` eins og Esc (`run.py:1841–1843`).
- **`SaveManager.created_new`** (kóðabútur í skrá V08; samsetning): `True` aðeins þegar `load()` fann enga skrá (greinin `FileNotFoundError`, `save.py:232`), þ.e. hvorki í notendamöppu né eldri `save/` sem V08 afritar.
- Kóðabútar annarra í skrár V09 (V08 í `game.py`: vistunarslóð, `notify`; V10 í `audio.py`: fjórar línur í `EVENT_SOUNDS`) og bútar V09 í skrár annarra (`on_focus_lost` í `run.py`, `created_new` í `meta/save.py`) fara til samsetningar-`coder` eftir að bylgjan hefur skilað, hver í merktan kafla (G1.3). V09 setur enga þeirra inn sjálfur.
- Próf sem búa til `Game` í glugga (dummy-rekill) keyra með `SOLHVORF_HOME` úr `tests/conftest.py` (V08), svo `legacy_saves()` er tómt og `save/` aldrei lesin (G2.12).

**Skrár.**

<!-- skrar
N solhvorf/core/window.py
N solhvorf/content/packs/v09_window.py
N tests/test_v09_window.py
N solhvorf/scenes/v09_window.py
B solhvorf/game.py
B main.py
B solhvorf/core/input.py
B solhvorf/audio/audio.py
S solhvorf/states/run.py :: RunState.on_focus_lost() opnar PauseState (V10 á skrána)
S solhvorf/meta/save.py :: SaveManager.created_new (V08 á skrána)
-->

- Nýjar: `solhvorf/core/window.py`, `solhvorf/content/packs/v09_window.py` (gridið `ui_cursor`), `tests/test_v09_window.py`, `solhvorf/scenes/v09_window.py`.
- Breyttar (pakkinn á þær í bylgjunni): `solhvorf/game.py`, `main.py`, `solhvorf/core/input.py` (`WINDOWMINIMIZED` sleppir lyklum eins og `WINDOWFOCUSLOST`; vörpun músar er í `Game`, svo upptaka V44 fái hnit í 1280 × 720), `solhvorf/audio/audio.py` (aðeins `pause`/`resume` og kóðabútur V10).
- Sameiginlegar (breytingu skilað sem kóðabút): `solhvorf/states/run.py` (V10), `solhvorf/meta/save.py` (V08).

**Próf sem breyta væntu gildi.** Engin. `tests/test_v04_split.py::test_methods_unchanged` stendur óbreytt með `on_focus_lost` (það athugar að gamla mengið sé hlutmengi, V04).

**Viðmið.**

- `tests/test_v09_window.py`: `test_present_rect` (tölurnar fjórar að ofan og 1280 × 720 → (2, (0, 0, 1280, 720))); `test_window_scale_and_start_fullscreen` (`window_scale((2560, 1392)) == 3`, `((1920, 1032)) == 2`; `pick_start_fullscreen((1280, 672))` og `((1366, 720))` satt, `((2560, 1392))` ósatt); `test_map_event` (miðja rammans → (640, 360), horn → (0, 0) og (1279, 719), utan rammans klemmt, lyklaatburður óbreyttur); `test_icon` (32 × 32, fleiri en 3 ógagnsæir litir, helmingun gefur `u_lukt` óbreytt); `test_cursor` (11s × 11s, miðjupixill gagnsær, `cursor_scale` gildin); `test_headless_window_is_screen` (`game.window is game.screen`, `WINDOW`, `present()` býr ekki til `Surface`: monkeypatch); `test_focus_lost_pauses_run` (`RunState` efst og Sunna lifandi → `PauseState`; yfirlag efst, aðalvalmynd, `_death_ms` sett eða `auto_pause` `False` → ekkert; gerviaudio fær `pause` einu sinni og `resume` við `WINDOWFOCUSGAINED`); `test_alt_enter_toggles_fullscreen_only` (í aðalvalmynd: stillingin víxlast og vistast, enginn hnappur virkjast; Enter án Alt virkjar); `test_created_new` (`SaveManager(tmp).load()` → `True`, aftur → `False`); `test_minimized_skips_draw` (skjárinn bæti fyrir bæti óbreyttur meðan lágmarkað).
- Standa óbreytt: `tests/test_state_core.py::test_game_screen_is_window_size`, `tests/test_state_m8.py::test_m8_4_f11_and_fullscreen_row_headless`, `::test_m8_4_vsync_row_headless` (skrár V05), `tests/test_player_movement.py::test_input_aim_world`, `::test_input_focus_lost_and_reset`.
- `--smoke 1800` og endurtakanleikaprófin óbreytt (botinn sendir aldrei fókus- né Alt-atburði); `--scenes-compare` 0 breyttar senur utan nýju senunnar `window_icon_cursor` (táknið ×8 og krossinn í kvörðum 1–4 á dökkum grunni, til yfirferðar); benchmark óbreytt (headless).
- Þarf mannlega prófun (stoppið eftir bylgju 2): fartölva 1080p með 125% og 150%: skörp mynd, fullur skjár, allt HUD sést; Alt+Tab pásar og þaggar; Alt+Enter og F11; tákn í verkstiku; stærð og sýnileiki krossins; 1440p skjár notandans: gluggi 1920 × 1080; dráttur á gluggabrún.

**Ekki hluti af pakkanum.** `pygame.SCALED`; brotaskölun eða mjúk skölun; stillingin „Skölun“ (A4: aðeins sjálfvirkt); línurnar `auto_pause`, `crosshair` og `mute_unfocused` í Stillingum (V19; V09 les þær með sjálfgildi `True`); útgáfunúmer (V48); hrunskrá (V18); `solhvorf/__main__.py` og tákn `.exe` (V31); fleiri en einn skjár (alltaf skjár 0); stýripinni (V40).

**Skorið fyrst innan pakkans.** `RESIZABLE` (fastur gluggi af stærð `window_scale`); `clock.tick(10)` við lágmörkun; kvarði krossins eftir k (fastur ×2); senan. Aldrei skorið: DPI, táknið, eigin skölun og pása við fókusmissi.

### V10 · Leiðsögn og svörun: ábendingar með forgangi, regluspjöld, „virkar ekki“-svörun

**Bylgja 2 · stærð M · úr: E1 (liðir 1–8), E2 · þarf á undan: V03, V04**

**Markmið.** Leikmaðurinn skilur leikinn án leiðbeininga: takkinn birtist þegar hans er þörf („LMB: árás“ innan 0,3 s frá læsingu hurða í stað 4,8–10,4 s), hver regla og hver vera er útskýrð í einni línu við fyrstu kynni, og leikurinn svarar alltaf þegar eitthvað virkar ekki. Svarar beint spurningu notandans um Skuggabaldur. Þjónar „skilja án leiðbeininga“.

**Hvað verður til.**

- **Ábendingar (`ui/hud.py`).** `HUD.hint(text, urgent=False, hold_ms=None)`: sjálfgefið óbreytt (FIFO, `TIMING["hint_ms"]`). `urgent=True`: ábendingin verður `hint_text` STRAX og sú sem var sýnd dofnar út á 300 ms á sama stað (víxldofnun), svo `hint_seen` og `hint_text` standast strax. `HUD.dismiss_hint(text)`: sýnd ábending dofnar á 300 ms, í biðröð er henni eytt. „Séð“ er áfram merkt þegar hún fer í röðina (`run.py:1399`; frávik frá E1.2, sem vildi merkja þegar hún birtist: `test_m8_3_hints_first_run_once` fullyrðir `hint_seen("dash")` og `hint_seen("attack")` strax eftir að þær fara í röðina; af sömu ástæðu tekur `urgent=True` við STRAX í stað þess að bíða 300 ms). Dökkur grunnur undir ábendingalínunni: `UI["panel"]`, alpha 200, 12 px spássía, aðeins meðan ábending sést, mynd í cache per texta. `HUD.banner(text, ms=None)`: `None` = `TIMING["room_banner_ms"]` eins og nú.
- **Kveikjur (`states/run.py`).** `attack` fer með `urgent=True`. Hverfa þegar hluturinn er gerður: `move` eftir 48 px göngu (viðbót ritara), `dash` við `dash_used`, `attack` við fyrsta `attack_used(slot="lmb")` (sveifla eða skot, `weapons.py:179`, `:344`), `barrel` við `barrel_opened`, `brazier` við `brazier_changed(lit=True)`, `flare` við `flare_used`, `secondary` við `attack_used(slot="rmb")`, `map` þegar Tab er ýtt. Nýjar: `HINTS["secondary"] = "RMB: sérárás ({cost} lýsi)"` eftir þrjú högg Sunnu sem hitta ef lýsi ≥ 30 (`cost` = `round(weapon.special_cost())`); `HINTS["map"] = "Tab: kort"` þegar Sunna hefur gengið inn í þriðja ólíka herbergið. Borðarnir `addons/moods.py:204`, `galdravedur.py:202`, `haunts.py:269` og `boli.py:278` fá `ms=2400`.
- **Gólfmerking.** Í upphafsherbergi 1. hæðar þriggja fyrstu runa (talið með `g:floor:1`–`g:floor:3` í `meta.hints_seen`): „W A S D“, músartákn (7 × 10 grid, viðbót ritara) og „Bil“ í röð 32 px fyrir neðan upphafsstað Sunnu, 56 px á milli, `PALETTE["g"]` alpha 90, án sléttunar, bakað í `run.floor_image` á eftir `addons.bake_floor` (`run.py:802`), aldrei í `floor.surface`.
- **Regluspjöld (`solhvorf/guide/`).** `GuideDirector(run)` (`director.py`) er búinn til í `RunState.enter`, ekki sem viðbót (fjöldi viðbóta helst). Hlustar á `oil_changed`, `oil_low`, `oil_empty`, `shadow_appeared`, `player_hit`, `telegraph_hit` (nýr, sendur í `combat/collision.py:487` þegar `Attack` meiðir Sunnu), `room_entered`, `room_cleared`, `brazier_changed`, `flare_used`, `pickup_taken`, `boss_started`; skoðar verur og hluti á `GUIDE["scan_ms"]` = 250 ms fresti. `GuideCard` (`card.py`): rammi `layout.HUD["guide"] = (392, 124, 496, 56)`, beint undir borðareitnum (y 76–116); vinstra megin mynd (sprite ×2), titill 22 px `UI["focus"]`, lína 18 px `UI["text"]`; lína sem kemst ekki í 428 px brotnar í tvær 16 px línur og ramminn verður 74 px hár (viðbót ritara: fimm línur úttektarinnar eru 76–79 stafir, ekki „mest 74“). Rennur inn á 180 ms, sést 6000 ms, dofnar á 300 ms; `ui_move` spilast; tímar líða aðeins í uppfærslu runs. Eitt spjald í einu; minnst 10 000 ms frá því síðasta spjald fór að dofna; mest 8 venjuleg spjöld í runi; bið mest 3 og spjald sem hefur beðið 20 s fellur út ómerkt (viðbót ritara). ★ birtist alltaf strax (venjulegt spjald dofnar). Boss-spjöld teljast ekki með í 8 og bíða ekki eftir 10 s (viðbót ritara). „Séð“: `g:<id>` í `meta.hints_seen` þegar spjaldið birtist; `low_oil` notar `g:low_oil:1`–`:3`. `settings.get("hints", True)` `False` (lína V19): engar takkaábendingar og engin spjöld nema ★.
- **Spjöld vera og Bossa úr efnisskránni (G1.14):** `guide.card_text(key) -> {"title", "line"}`: `GUIDE_TEXT[key]` ef til, annars úr `content.REGISTRY.cards` (`("enemy", id)` → `e:<id>`, `("boss", id)` → `b:<id>`; titill og lína eins og pakkinn skráði þau), lesið letilega við hvert kall svo pakkar sem hlaðast á eftir `v10_guide` séu með. `GuideDirector`, Leiðarvísir V19 og ráð V20 lesa spjöld vera og Bossa aðeins gegnum `card_text`. Skuggabaldur hefur spjaldið `shadow`.
- **Textarnir 36** (`GUIDE_TEXT[id] = {"title", "line"}` í efnisskránni; orðrétt úr E1; ★ = áríðandi):

| Auðkenni | Hvenær | Mynd | Titill | Lína |
|---|---|---|---|---|
| `oil` | lýsi fer fyrst undir 70 | `u_lukt` | Lýsið er ljósið þitt | Það brennur án afláts. Því minna lýsi, því minni ljóshringur. |
| `oil_get` | lýsi fer fyrst undir 45 | `tunna` | Lýsi fæst víða | Úr tunnum, úr föllnum óvinum og eitt fyrir hvert högg sem hittir. |
| `telegraph` | fyrsta `telegraph_hit` | (rauður hringur) | Rautt þýðir hætta | Rautt á gólfinu sýnir hvar höggið lendir. Farðu af því. |
| `dash_safe` | annað `player_hit` | `sunna` | Dash ver þig | Meðan á Dash stendur særir ekkert þig. Farðu beint í gegnum höggið. |
| `dark` | vakandi óvinur utan ljóss innan 160 px í 1 s | augu Draugs | Augu í myrkrinu | Utan ljóssins eru óvinir fljótari og þú sérð aðeins augun. |
| `brazier_lit` | fyrsta eldstæði kveikt | `eldstaedi_lit` | Eldstæðið logar áfram | Það lýsir herbergið þótt lampinn þinn dofni. |
| `flare_what` | fyrsti Blossi | `u_lukt` | Blossi | Vankar alla í kring um stund og sýnir það sem felur sig. |
| `low_oil` ★ | `oil_low` (fyrstu 3 skipti) | `u_lukt` | Lýsið er að klárast | Finndu tunnu eða sláðu óvin. Tómur lampi kallar á Skuggabaldur. |
| `empty` ★ | `oil_empty` (alltaf) | `u_lukt` | Lampinn er tómur | Náðu í lýsi strax. Eftir átta sekúndur kemur Skuggabaldur. |
| `shadow` ★ | `shadow_appeared` (alltaf) | `skuggabaldur` | Skuggabaldur | Hann verður ekki drepinn. Náðu í lýsi og hann hverfur um leið. |
| `seal` | fyrsta „Innsigli brotið.“ | – | Innsigli brotið | Hreinsaðu fjögur bardagaherbergi og hliðið að Boss-salnum opnast. |
| `gate` | fyrsta „Hliðið er opið.“ | – | Hliðið er opið | Boss-salurinn er rauði reiturinn á kortinu. Haltu Tab til að sjá það. |
| `elite` | fyrst gengið inn í Elite-herbergi | `draugur` (elite) | Elite | Sterkur óvinur með gyllta útlínu. Hann skilur eftir hjarta og Rauðskinnublað. |
| `rune` | rúnasteinn fyrst innan 60 px | `runasteinn` | Rúnasteinn | Veldu eina rún. Hún fylgir þér út þetta run. |
| `merchant` | Huldukonan fyrst innan 60 px | `huldukona` | Huldukonan | Hún selur lýsi, líf og rún fyrir silfrið sem þú hefur safnað í þessu runi. |
| `silver` | fyrsta silfrið tekið upp | `silfur` | Silfur | Það fer heim með þér þótt ljósið slokkni. Amma prjónar úr því flíkur. |
| `stairs` | stigi fyrst innan 60 px | `stigi` | Stiginn | Líf og lýsi fylgja þér niður á næstu hæð. |
| `stave` | Rauðskinnuval opnast fyrst | – | Rauðskinnublað | Galdrastafur sem gildir út þetta run. Veldu annan af tveimur. |
| `e:draugur` | fyrst séð í ljósi (á líka við hinar 14) | sprite verunnar | `ENEMY_NAMES[id]` | Í myrkri tekur hann hálft damage. Haltu honum inni í ljósinu. |
| `e:tilberi` | 〃 | 〃 | 〃 | Hann stelur lýsi og flýr. Dreptu hann á flóttanum og þú færð meira til baka. |
| `e:utilegumadur` | 〃 | 〃 | 〃 | Hann kastar þegar línan verður heil. Stígðu til hliðar eða bak við stólpa. |
| `e:utburdur` | 〃 | 〃 | 〃 | Vælið dofnar lampann um stund en meiðir ekki. |
| `e:nykur` | 〃 | 〃 | 〃 | Hann æðir beint áfram. Láttu hann hlaupa á vegg: þá er hann vankaður. |
| `e:skoffin` | 〃 | 〃 | 〃 | Dash-aðu þvert á línuna eða blindaðu það með Blossa. |
| `e:skotta` | 〃 | 〃 | 〃 | Kuldaskýið étur lýsi. Farðu strax út úr því. |
| `e:stufur` | 〃 | 〃 | 〃 | Þeir koma þrír saman. Láttu þá hópast og taktu þá í einni sveiflu. |
| `e:hurdaskellir` | 〃 | 〃 | 〃 | Dash-aðu í gegnum bylgjuna og sláðu meðan hann jafnar sig. |
| `e:ketkrokur` | 〃 | 〃 | 〃 | Krókurinn dregur þig til hans. Dash-aðu þvert á rauðu línuna. |
| `e:kertasnikir` | 〃 | 〃 | 〃 | Hann slekkur á eldstæðunum. Stöðvaðu hann áður en hann nær loganum. |
| `e:sending` | 〃 | 〃 | 〃 | Hún fer í gegnum veggi og finnur þig alltaf. Eitt högg dugar. |
| `e:haugbui` | 〃 | 〃 | 〃 | Hann fer aldrei langt frá haugnum sínum. Blossi slekkur haugaeldinn. |
| `e:gluggagaegir` | 〃 | 〃 | 〃 | Hann hreyfist ekki meðan þú horfir á hann í ljósi. Snúðu aldrei baki við honum. |
| `e:thorgeirsboli` | 〃 | 〃 | 〃 | Láttu hann hlaupa á vegg. Húðslóðin hægir á þér; Blossi brennir hana. |
| `b:natttroll` | þegar `boss.fsm.state` fer úr `"intro"`, í hverjum bardaga meðan `meta.bosses_defeated[id] == 0` | sprite Bossins | `ENEMY_NAMES[id]` | Láttu það hlaupa á vegg. Vankað tröll dagar uppi í ljósi Blossa eða eldstæðis. |
| `b:jolakottur` | 〃 | 〃 | 〃 | Hann sést aðeins í ljósi. Kveiktu á eldstæðunum. Blossi sýnir hann um stund. |
| `b:gryla` | 〃 | 〃 | 〃 | Þegar Myrkrið skellur á særist hún ekki fyrr en öll fjögur eldstæðin loga. |

- **Svörun (E2).**
  1. `CollisionSystem.deal_damage` (`collision.py:459`): skili `take_damage` `False` er `damage_blocked(target, pos, source)` sent; `damage_dealt` ALDREI. `RunState` sýnir svörunina aðeins ef veran er teiknuð á aðallagið (óupplýst vera og Jólakötturinn í myrkri fá ekkert, regla óupplýstra vera): grár neisti (`particles.emit("hit", pos, count=4, color=PALETTE["s"])`) og orðið „Ósæranlegur“ (18 px, `UI["text_dim"]`, 20 px á 600 ms eins og damage-tölur), mest einu sinni á 1200 ms per veru. Þorgeirsboli hefur þegar `_clang` (P28) og fær aðeins orðið (viðbót ritara).
  2. Q með of lítið lýsi eða í cooldown (`pressed("flare")` og ekki `can_flare()`, `run.py:2048`): `flare_denied`; Blossareiturinn hristist 4 px í 150 ms og lýsismælirinn blikkar í `UI["text_dim"]` í 200 ms. RMB án lýsis (`weapon.secondary_cd_ms <= 0` og `oil < special_cost()`): `special_denied`, RMB-reiturinn hristist eins.
  3. `Brazier.interact` (`props.py:146–150`): bregðist `spend` er `brazier_denied(pos, cost)` sent; [E]-ábendingin verður `UI["text_dim"]` í 600 ms með `PROMPTS["brazier_poor"] = "Of lítið lýsi ({cost})"`, og hristist eins.
  - Regla liða 2 og 3: neitun er sýnd í `UI["text_dim"]` með hristingi; rautt (`COLORS["danger"]`) aðeins þegar lýsi < `LAMP["low_oil"]` (20), því rautt þýðir hætta (G2.41).
  4. Breytist lýsi um 6 eða meira í einu (`oil_changed`) svífur „−25“ eða „+30“ upp frá Sunnu í `COLORS["focus"]`, sama hreyfing og damage-tölur.
  5. Meðan Skuggabaldur er á ferli púlsar tómur lýsismælirinn og næsta tunna blikkar á kortinu (`TIMING["low_oil_blink_hz"]` = 3).
  6. `BANNERS["shadow_gone"] = "Skuggabaldur hörfar undan ljósinu."` þegar hann hverfur (`_dismiss_shadow`, `run_rooms.py` eftir V04).
  7. Hljóð (kóðabútur í skrá V09; samsetning): `("damage_blocked", None, "ui_back")`, `("flare_denied", None, "ui_back")`, `("special_denied", None, "ui_back")`, `("brazier_denied", None, "ui_back")` í `EVENT_SOUNDS`. Engin ný hljóð-id (V22 getur beint þeim í eigin hljóð).
  8. `FloatTexts` (`guide/float_text.py`): eigið pool með 8 færslum (`POOLS["damage_numbers"]` 40 óbreytt), myndir í cache eftir (texti, stærð, lit).
- **Svarið við „why can't I kill Skuggabaldur?“:** ★-spjaldið `empty` átta sekúndum áður, ★-spjaldið `shadow` í hvert sinn sem hann birtist, „Ósæranlegur“ með gráum neista og hljóði við hvert högg, tómur mælir sem púlsar og tunna sem blikkar á kortinu, og borðinn „Skuggabaldur hörfar undan ljósinu.“ þegar lýsið rekur hann burt. Ráð á dauðaskjá kemur í V20.
- Tölur leiðsagnarinnar í `config.GUIDE` (efnisskráin): allar tölur hér að ofan. Ekkert í `solhvorf/guide/` notar `run.rng`. `run.py` stækkar sem minnst (stærðin er mæld í V04, ekki próf): rökfræðin er í `solhvorf/guide/`.

**Skrár.**

<!-- skrar
N solhvorf/guide/__init__.py
N solhvorf/guide/director.py
N solhvorf/guide/card.py
N solhvorf/guide/float_text.py
N solhvorf/guide/floor_marks.py
N solhvorf/content/packs/v10_guide.py
N solhvorf/scenes/v10_guide.py
N tests/test_v10_guide.py
N tests/test_v10_feedback.py
B solhvorf/states/run.py
B solhvorf/states/run_rooms.py :: _update_shadow, _dismiss_shadow (borðinn shadow_gone)
B solhvorf/states/run_feel.py :: _on_oil_changed (lýsistölur við Sunnu), aðeins ef aðferðin sem breytist er þar
B solhvorf/ui/hud.py
B solhvorf/ui/minimap.py
B solhvorf/ui/layout.py
B solhvorf/combat/collision.py
B solhvorf/entities/props.py
B solhvorf/scenes/base.py
B solhvorf/addons/moods.py
B solhvorf/addons/galdravedur.py
B solhvorf/addons/haunts.py
B solhvorf/addons/boli.py
S solhvorf/audio/audio.py :: fjórar línur í EVENT_SOUNDS (V09 á skrána)
-->

- Nýjar: `solhvorf/guide/` (`__init__`, `director`, `card`, `float_text`, `floor_marks`), `solhvorf/content/packs/v10_guide.py` (`GUIDE_TEXT`, tvær `HINTS`, `BANNERS["shadow_gone"]`, `PROMPTS["brazier_poor"]`, `config.GUIDE`), senur og próf.
- Breyttar (pakkinn á þær í bylgjunni): `states/run.py` og `run_*.py` V04 þar sem aðferðirnar eru, `ui/hud.py`, `ui/minimap.py`, `ui/layout.py` (`HUD["guide"]`), `combat/collision.py`, `entities/props.py`, `scenes/base.py` (`ALL_HINTS` nær yfir öll ný id, `g:*` og `g:floor:*`, svo senur „reynds leikmanns“ haldist), fjórar viðbætur (ein lína hver). Kóðabútar V08 í `ui/hud.py` (`draw_toast` með `("text", titill, lína)`) og V09 í `run.py` (`on_focus_lost`) fara til samsetningar-`coder` eftir að bylgjan hefur skilað (G1.3); bútur V12 í `run.py` kom í bylgju 0 (G1.10).
- Sameiginlegar (breytingu skilað sem kóðabút): `solhvorf/audio/audio.py` (V09).

**Próf sem breyta væntu gildi.** Engin. Keyra þarf: `tests/test_state_m8.py::test_m8_3_hints_first_run_once`, `::test_m8_3_hint_texts_and_queue`, `::test_m8_3_hint_drawn_at_640_530`, `::test_m8_3_barrel_and_brazier_hints_within_60_px`; `tests/test_state_core.py::test_hud_banner_low_and_empty`, `::test_killing_all_opens_doors_breaks_seal_and_banner`, `::test_four_seals_open_gate_not_three`; `tests/test_p10_hud.py::test_banner_and_hint_boxes_empty_and_still`, `::test_hint_fades_in_and_out`, `::test_banner_slides_in_and_out_then_blank`; prófin um Skuggabaldur í `test_enemies.py` og `test_collision.py`; `test_p26_perf.py`. `test_v04_split.py::test_methods_unchanged` stendur (það athugar hlutmengi, V04).

**Viðmið.**

- `tests/test_v10_guide.py`: `test_attack_hint_within_20_steps_of_doors_locked` (ný vistun, líka þegar önnur ábending sést); `test_hint_dismissed_by_action` (árás, Dash); `test_hint_panel_only_with_hint`; `test_each_card_once_at_trigger` (allar 18 reglur á ALVÖRU hæð); `test_shadow_card_every_time` og `test_low_oil_three_times`; `test_one_card_at_a_time_gap_and_cap` (10 s, 8 í runi, ★ strax); `test_creature_card_in_real_room` (Draugur í ljósi í bardagaherbergi 1. hæðar → `e:draugur`; utan ljóss → ekkert); `test_boss_card_until_first_win` (Jólakötturinn í alvöru sal); `test_all_36_texts_fit_card`; `test_every_enemy_and_boss_has_card` (G1.14: hver lykill í `config.ENEMIES` nema `skuggabaldur` hefur `card_text("e:<id>")` og hver í `config.BOSSES` `card_text("b:<id>")`, og textinn rúmast í spjaldinu; gildir sjálfkrafa um verur og Bossa síðari pakka); `test_hints_off_keeps_only_urgent`; `test_guide_never_uses_run_rng` (`run.rng.getstate()` eins með og án leiðsagnar eftir sömu skref); `test_floor_marks_three_runs_not_in_floor_surface`; `test_banner_ms`.
- `tests/test_v10_feedback.py`: `test_hit_on_skuggabaldur_blocked_not_dealt`; `test_blocked_word_rate_limited`; `test_unseen_jolakottur_shows_nothing` (aðallagið eins og án svörunar); `test_flare_denied_with_10_oil`; `test_special_denied`; `test_brazier_denied_prompt_dim_600_ms` (`UI["text_dim"]` við lýsi ≥ 20, `COLORS["danger"]` aðeins undir `LAMP["low_oil"]`); `test_oil_delta_float` (±6 og meira, ekki minna); `test_shadow_gone_banner`; `test_minimap_barrel_blinks_while_shadow`.
- `--smoke 30000 --smoke-report --invariants` skilar 0 og endurtakanleikaprófin standa (ný vistun í smoke: spjöldin birtast, breyta engu í spilun). Senur: `guide_shadow`, `guide_first_fight`, `guide_boss_jolakottur`, `feedback_blocked` (ræma). Senur með nýja vistun breytast (t.d. `start_b1`: grunnur undir ábendingu og gólfmerking); aðrar óbreyttar. Benchmark óbreytt.
- Þarf mannlega prófun: eru spjöldin of mörg eða of fá í fyrsta runi, lestími 6 s, læsileiki ábendingar á björtu gólfi, skilur nýr leikmaður Skuggabaldur.

**Ekki hluti af pakkanum.** Línan „Ábendingar“ í Stillingum og flipinn „Leiðarvísir“ (V19); ráð á dauðaskjá (V20); heimkoman hjá Ömmu (V36); kennsluhæð (S14); ný hljóð-id (V22); takkamerki eftir bindingum (V40); borðar í röð (E5 liður 9: `test_four_seals_open_gate_not_three` væntir „Hliðið er opið.“ strax á eftir „Innsigli brotið.“); textar spjalda fyrir verur og Bossa annarra pakka (hver þeirra skráir sitt `card=` með `reg.enemy`/`reg.boss`; aðallotan skrifar textana í verklýsingu, ákvörðun notanda um texta).

**Skorið fyrst innan pakkans.** Gólfmerkingin; lýsistölur við Sunnu (E2.4); púls mælis og blikk tunnu (E2.5); spjöld vera sem birtast fyrst á 2. og 3. hæð; löngu borðarnir. Aldrei skorið: forgangur `attack`, spjöldin `shadow`, `empty`, `low_oil` og `damage_blocked`-svörunin.

### V11 · Sunna lifnar við: þrjár stefnur, vopn í hendi

**Bylgja 2 · stærð L · úr: A1 · þarf á undan: V03, V12**

**Markmið.** Persónan sem leikmaðurinn horfir á allan tímann snýr að bendlinum (fram, bak, hlið), heldur á vopninu sem hún slær með og gengur í teiknuðum römmum í stað einnar myndar sem hliðrast um 1 px. Hvert hún slær sést á vopninu sjálfu. Þjónar „aldrei frumgerð“ og „skilja án leiðbeininga“.

**Hvað verður til.**

- 42 grid skráð með `reg.sprites({...})` í `solhvorf/content/packs/v11_sunna.py` (fara í `EXTRA_SPRITES`; nýtt efni fer í efnisskrána frá bylgju 2, G2.5), sama snið og `sunna` (`dict(eye="#FFFFFF", grid=[…])`). `solhvorf/sprites.py` breytist ekki. `sunna_*`: 16 × 16, aðeins stafir sem `sunna` notar auk `.`, augu `k` eins og í `sunna` (enginn `*`), nákvæmlega einn `Y`-pixill (logi lampans) í hverjum ramma nema `sunna_death_3`. `SPRITES` er áfram 31.

| Grid | Stærð | Sýnir |
|---|---|---|
| `sunna_d_idle_0`, `sunna_d_idle_1` | 16 × 16 | snýr fram (eins og `sunna`); `_1`: axlir og trefill 1 px ofar (andardráttur) |
| `sunna_u_idle_0`, `sunna_u_idle_1` | 16 × 16 | snýr baki í: húfa, hár og bak, ekkert andlit; lampinn sést við hliðina |
| `sunna_s_idle_0`, `sunna_s_idle_1` | 16 × 16 | á hlið, horfir til hægri (speglað til vinstri) |
| `sunna_{d,u,s}_walk_0` … `_3` (12) | 16 × 16 | snerting · vinstri fótur fram · snerting · hægri fótur fram; lampinn sveiflast 1 px |
| `sunna_{d,u,s}_atk_0` (3) | 16 × 16 | vopnahöndin rétt fram í miðunarátt |
| `sunna_{d,u,s}_atk_1` (3) | 16 × 16 | eftirfylgd: höndin komin yfir, búkurinn snúinn með |
| `sunna_d_dash`, `sunna_u_dash`, `sunna_s_dash` | 16 × 16 | hallar fram, fætur saman, trefillinn aftur |
| `sunna_hurt` | 16 × 16 | kiknar aftur á bak, augun lokuð |
| `sunna_flare_0`, `sunna_flare_1` | 16 × 16 | lampinn á lofti yfir höfði; `_1` hærra |
| `sunna_death_0`, `_1`, `_2`, `_3` | 16 × 16 | kiknar · fellur fram · liggur, lampinn við höndina · lampinn hefur oltið 4 px frá og er slokknaður |
| `hw_atgeir_e`, `hw_atgeir_ne` | 22 × 5, 16 × 16 | atgeir sem vísar í austur og norðaustur |
| `hw_sax_e`, `hw_sax_ne` | 10 × 5, 8 × 8 (viðbót ritara) | sax |
| `hw_slongva_e`, `hw_slongva_ne` | 10 × 5, 8 × 8 (viðbót ritara) | ól og pungur með steini |
| `hw_stafur_e`, `hw_stafur_ne` | 18 × 5, 13 × 13 (viðbót ritara) | galdrastafur; oddurinn er `*` með `eye="#7FD3E8"` (`PALETTE["c"]`) |

- **Stefna.** `Player.look` (`"d"`, `"u"`, `"s"`) og `Player.look_flip` reiknað í hverju `update` úr `aim − pos`: `|dx| ≥ |dy|` → `s`, annars `u` ef `dy < 0`, annars `d`; `look_flip = dx < 0`, og þegar `dx == 0` ræður `facing`. `Player.facing` er óbreytt (sjálfgefin Dash-stefna; `test_player_movement.py::test_facing_and_prev_pos`, Gluggagægir les það).
- **Rammaval** `Player.frame_name()`: dauði `sunna_death_0` (0–`DEATH_BUCKLE_MS` 100), `_1` (–`DEATH_TILT_MS` 200), `_2` (–`DEATH_FADE_FROM_MS` 500), `_3` eftir það (snúningur `rot` hættir; `death_alpha` óbreytt) · Dash `sunna_<look>_dash` · `hit_flash_ms > 0` `sunna_hurt` · fyrstu 240 ms eftir Blossa `sunna_flare_0` (0–120), `_1` (viðbót ritara) · árás (`ATTACK_STATE_MS` 120) `atk_0` fyrstu 60 ms, `atk_1` til 120 · ganga `walk_<int(anim_dist // 6) % 4>` · kyrr `idle_0`/`idle_1`, skipt á 800 ms fresti. Vanti grid er `sunna` notað (svo skref 1 virki).
- **Ofan á rammann** (`anim_pose`): Dash-teygja, kremja við högg, framstökk árásar (3 → 2 → 1 px) og titringur í `hooked` haldast. Í göngu verða `lift`, `spread` og `lamp` 0 (rammarnir bera skrefin); `dy` og `lean` haldast. Í kyrrstöðu fellur `breath_dh` út (rammarnir anda).
- **Vopn í hendi**, ný eining `solhvorf/render/handheld.py` (les aðeins `weapon.weapon_id`, `cfg`, `swing_ms`, `swing_angle`, `aim_angle()`, `primary_cd_ms`, `secondary_cd_ms`; `combat/weapons.py` óbreytt): átta áttir (0 = austur, réttsælis á skjá) úr `_e` og `_ne` með `pygame.transform.rotate` í 90° skrefum og `flip`, nákvæmir pixlar, í cache við fyrstu notkun. Grip: `_e` (0, h // 2), `_ne` (0, h − 1). Handarakkeri í gridi (viðbót ritara): `d` (3, 10), `u` (12, 10), `s` (9, 10), x speglast. Áttin er sú af átta sem er næst miðun; í sveiflu (`swing_ms` 0–120) miðun − arc/2, miðun, miðun + arc/2 við 0, 40 og 80 ms (`cfg["lmb"]["arc"]`: Atgeir 110, Sax 80, Stafur 60). Atgeir: höndin tóm meðan `secondary_cd_ms > 0` eftir kast (900 ms). Slöngva: skiptir milli áttar k og k + 1 á 60 ms fresti meðan `primary_cd_ms > 0`. Galdrastafur: `*`-oddurinn teiknaður á emissive í `Player.draw_emissive`. Vopnið er teiknað á bak við líkamann þegar `look == "u"`, annars framan við. Hvíti sveiflubogi `weapons.py:195–215` helst. Vopn sem á ekki `hw_<id>_e` er ekki teiknað (V28 bætir við sínum).
- `render/anim.py`: `FRAMESETS: dict[str, dict]` (grunnnafn → {lykill stöðu: tuple grid-nafna}) og `pick(name, key, i)` sem skilar grunnnafninu ef settið vantar. `FRAMESETS["sunna"]` fyllt hér; V33 og V42 fylla sín sett úr efnispökkum sínum.
- `Player.sprite_image()` og `Player.anim_geometry()` (yfirskrifuð í `player.py`) nota `frame_name()` og `look_flip`; eftirmyndir Dash geyma rammanafn og speglun. `Player.lamp_offset()` skilar (dx, dy) `Y`-pixilsins í teiknuðum ramma miðað við `round(render_pos)` (cache eftir rammamynd), eða `None`.

**Skrár.**

<!-- skrar
N solhvorf/content/packs/v11_sunna.py
B solhvorf/render/anim.py
B solhvorf/entities/player.py
N solhvorf/render/handheld.py
N solhvorf/scenes/v11_sunna.py
N tests/test_v11_sunna.py
B tests/test_p02_anim.py
S solhvorf/addons/atmosphere.py :: _lamp_pos_now notar p.lamp_offset() þegar það skilar gildi (enginn eigandi í bylgju 2; samsetning)
-->

- Nýjar: `solhvorf/content/packs/v11_sunna.py` (gridin 42), `solhvorf/render/handheld.py`, `solhvorf/scenes/v11_sunna.py`, `tests/test_v11_sunna.py`.
- Breyttar (pakkinn á þær í bylgjunni): `solhvorf/render/anim.py`, `solhvorf/entities/player.py`, `tests/test_p02_anim.py` (eitt próf, sjá að neðan).
- Sameiginlegar (breytingu skilað sem kóðabút): `solhvorf/addons/atmosphere.py:532–537` (`_lamp_pos_now`): `off = p.lamp_offset()`; sé það ekki `None` er staðan `round(rp) + off`, annars núverandi reikningur með `LAMP_OFFSET` og `facing`. V12 átti skrána í bylgju 0; í bylgju 2 á hana enginn, svo samsetningar-`coder` setur bútinn inn (G1.10, G1.3).

**Próf sem breyta væntu gildi.** `tests/test_p02_anim.py::test_sunna_walk_cycle_alternates_feet_and_has_3_images`: nú `len(set(frames)) >= 3` og `pose.lift` Sunnu til skiptis −1/1 → `len(set(frames)) >= 4` og `p.frame_name()` fer `sunna_s_walk_0, 1, 2, 3` í röð eftir vegalengd. Lift-fullyrðingarnar (`test_p02_anim.py:81–84`: −1 og 1 koma fyrir og skiptast á) færast á `anim.locomotion("walk", True, d, 0)` fyrir d = 0, 1, …, 40 px, svo vélin sem verur nota haldist prófuð (G2.4); prófið á fótbandinu (lift ±1 tæmir neðstu röð annars helmings) helst og er keyrt á `assets.sprite("sunna")` með `anim.geometry(assets, "sunna")` (sama mynd og prófið notar nú). `coder` V11 gerir breytinguna í prófinu sjálfu og hún er nefnd í commit pakkans (G2.4). Hvers vegna: hreyfimyndir Sunnu eru ekki festar (`CLAUDE.md`); skrefin eru teiknuð en ekki búin til með `lift`. Fullyrðingin er strangari (4 í stað 3, röð ramma). Önnur próf standa: `::test_sunna_dash_stretches_attack_lunges_hit_squashes` (teygja, framstökk og kremja haldast), `::test_walk_cycle_follows_distance_not_time`, `::test_no_new_surface_per_frame_in_steady_state`, `::test_cache_is_bounded_and_stops_growing` (≤ 600), `tests/test_p24b_followup.py::test_lamp_flame_follows_hand_in_all_walk_phases` (með kóðabútnum).

**Viðmið.**

- **Röð innan pakkans (gridin eru teiknuð blind).** Skref 1, eitt `coder`-kall: `FRAMESETS`, `look`, `frame_name()`, `handheld.py` og AÐEINS `sunna_s_walk_0..3`, `hw_atgeir_e`, `hw_atgeir_ne` og senan `v11_sunna_probe_strip` (Sunna gengur til hægri með Atgeir og slær einu sinni). `coder` hættir og skilar. Aðallotan opnar `v11_sunna_probe_strip_strip.png` og ber saman við `sunna_anim_strip_strip.png` og `weapon_atgeir.png` (í `build/screens/scenes/p30_post/`); samþykkir eða sendir eina leiðréttingu (raðir og pixlar). Skref 2: hin 36 gridin, allar senur og próf. Regla fyrir bæði skref: hver rammi er afrit af grunnramma stefnunnar (`sunna` fyrir `d`, `sunna_u_idle_0` og `sunna_s_idle_0` teiknuð fyrst) og aðeins raðirnar sem breytast eru endurteiknaðar.
- Senur (`solhvorf/scenes/v11_sunna.py`, ræmur ×4): `v11_sunna_probe_strip`, `v11_sunna_dirs_strip` (átta miðunaráttir, kyrr), `v11_sunna_walk_d_strip`, `v11_sunna_walk_u_strip`, `v11_sunna_walk_s_strip`, `v11_sunna_attack_atgeir_strip`, `v11_sunna_attack_sax_strip`, `v11_sunna_attack_slongva_strip`, `v11_sunna_attack_stafur_strip`, `v11_sunna_death_strip`, og heil mynd `v11_sunna_fight_b1` (uppstilling `fight_b1`, miðað upp til vinstri).
- `tests/test_v11_sunna.py`: `test_42_grids_shape_and_palette` · `test_one_lamp_pixel_per_frame` (0 í `sunna_death_3`) · `test_head_rows_shared_in_walk` (raðir 0–7 allra `walk`-ramma stefnu = raðir 0–7 `idle_0` hennar) · `test_look_from_aim` (5 tilvik að ofan, líka `aim == pos`) · `test_four_walk_frames_in_order_per_look` · `test_attack_and_death_frame_timing` · `test_weapon_pixels_within_16_px_each_weapon` (öll fjögur; Atgeir tómhentur eftir kast þar til `secondary_cd_ms == 0`) · `test_weapon_behind_body_when_up` · `test_eight_directions_exact_pixels` (sami fjöldi ógegnsærra pixla í e/n/s/w og í ne/nw/se/sw; myndirnar eru nákvæmar snúningar) · `test_swing_three_steps` · `test_staff_tip_one_emissive_pixel` · `test_lamp_offset_matches_drawn_lamp` (allar stefnur, báðar speglanir) · `test_halo_hole_follows_v11_frames` (samsetningarpróf, flutt úr V12, G1.10: gat V12 í bjarmanum fylgir `p.sprite_image()` í göngu, árás og Dash; stenst eftir að kóðabúturinn í `atmosphere.py` er kominn inn) · `test_grids_registered_not_in_sprites_py` (gridin 42 eru í `EXTRA_SPRITES` gegnum `REGISTRY`, `SPRITES` er óbreytt) · `test_no_new_surface_after_warmup` (600 rammar ganga og árásir með hverju vopni, svo 600 án nýrrar Surface).
- `python -m pytest -q tests/test_v11_sunna.py tests/test_p02_anim.py tests/test_player_movement.py tests/test_weapons.py tests/test_p24b_followup.py tests/test_v12_fixes.py` (tvö síðustu og `test_halo_hole_follows_v11_frames` með kóðabútnum, keyrð við samsetningu); benchmark óbreytt innan ±0,2 ms.
- Þarf mannlega prófun: göngulotan og sveiflan á 60 FPS; hvort vopnið les sem vopn í 32 px hæð; hvort bakstefnan ruglar þegar Sunna gengur niður en miðar upp.

**Ekki hluti af pakkanum.** Rammar vera og Bossa (V33, V42); að Sunna sé yfirlýst af eigin lampa (V12 lið 1, sem vinnur á hvaða ramma sem er); miðunarkross (V09); vopn V28 (koma með eigin `hw_`-grid á sama sniði); breyting á `combat/weapons.py` eða spilun.

**Skorið fyrst innan pakkans.** `sunna_flare_0/1` og `sunna_death_0..3` (núverandi kremja og snúningur haldast), svo `atk_1` (atk_0 í 120 ms), svo snúningur Slöngvu og glói stafsins. Aldrei skorið: stefnur eftir miðun, vopn í hendi og fjórir göngurammar per stefnu.

## 6.3 · Bylgja 3 · Mynd og hljóð

### V13 · Pixel-letur og eitt viðmótskerfi

**Bylgja 3 · stærð L · úr: A2 · þarf á undan: V05, V08, V10**

**Markmið.** Hver einasti skjár hættir að líta út eins og pygame-verkefni: allur texti er í eigin pixel-letri á sama 2 px neti og heimurinn, kerning-gallinn („LJÓSIÐ SLOK KNAÐI“) hverfur og textinn sem ræður vali leikmanns (rúnir, búð, atburðir) verður læsilegur. Þjónar „aldrei frumgerð“ og „skilja án leiðbeininga“. V13 á `ui/*`, leturhluta `render/assets.py` og textateikningu skjáanna í `states/` í bylgjunni og er á undan V19, V20 og V21.

**Hvað verður til.**

- `solhvorf/ui/font_data.py`: tvö letur sem textagrid (`#` blek, `.` autt; breidd = lengd raðar), `STORT` og `SMATT`, hvort dict með `cell`, `cap`, `x`, `space`, `gap` og `glyphs`:

| Letur | Reitur (raðir) | Hástafir | Lágstafir | Broddar / lághluti | Breidd | Bil |
|---|---|---|---|---|---|---|
| `STORT` | 11 | 7 | 5 | 2 / 2 | i 1, l 2, m og w 5, flestir 4 | 1 px; orðabil 3 (viðbót ritara) |
| `SMATT` (þéttar töflur) | 9 | 5 | 4 | 2 / 2 (viðbót ritara) | i 1, l 1, m og w 5, flestir 3 (viðbót ritara) | 1 px; orðabil 2 |

- Stafir í báðum: A–Z, a–z, ÁÐÉÍÓÚÝÞÆÖ, áðéíóúýþæö, 0–9 og `. , : ; ! ? ' " - – + % / ( ) [ ] · × … ← → ↑ ↓ #`, auk `„ “ − < > _` sem `strings.py` notar (viðbót ritara: talið úr gildum `strings.py`); fjöldinn ræðst af `test_every_displayed_char_in_both_fonts` (G2.39).
- `solhvorf/ui/pixelfont.py`: `PixelFont(face, scale)` með sama viðmót og `pygame.font.Font` sem kóðinn notar (43 köll á `assets.font(…)` standa): `size(text)` → (scale × (summa breidda + bil), scale × `cell`); `render(text, antialias, color, background=None)` (antialias hunsað; ein Surface per lykil í cache, sameiginlegt fyrir allt letur, mest 512, elsta fer); `get_height()` = scale × `cell`; `get_linesize()` = scale × (`cell` + 1). Lykill skyndiminnisins (G2.10): `(face, scale, text, tuple(color)[:4], None if background is None else tuple(background))`, því kallendur senda `pygame.Color` (`ui/widgets.py:76` og um 20 staðir), sem er óhakkanlegt (sannreynt: `TypeError: unhashable type`), og „Silfur“ í stærð 18 og 44 má ekki rekast á. `render` skilar mynd úr cache sem kallandi má EKKI breyta; staðirnir þrír sem breyta henni (`set_alpha` í `ui/hud.py:686–704`, `states/game_over.py:374`, `states/event.py:451`) fá `.copy()` einu sinni í eigin cache (ekki í hverjum ramma). Engin kerning: breiddartaflan ein ræður. Óþekktur stafur: 1 px breiður kassi (prófin krefjast þess að enginn sé til).
- `AssetFactory.font(size)` (`render/assets.py:171–176`) skilar `PixelFont` eftir bili (stærðirnar sem kóðinn notar: 14, 16, 18, 20, 22, 24, 26, 28, 30, 32, 36, 44, 72, 120): ≤ 18 → `SMATT` ×2 (hástafir 10 px; nú 8–9) · 19–34 → `STORT` ×2 (14 px; nú 11–16) · 35–60 → `STORT` ×4 (28 px; nú 17–22) · 61–100 → `STORT` ×6 (42 px; nú 36) · ≥ 101 → `STORT` ×8. Aðeins jafnir margfaldarar, svo hver pixill letursins sé heill reitur á 2 px netinu og haldist nákvæmur í ×1,5 skölun V09 (frávik frá A2, sem nefndi bæði „allir pixlar á 2 px netinu“ og ×3 og ×5: ×3 og ×5 verða ójafnir í ×1,5 skölun, og S9 „allt viðmót á sama neti“ ræður. Afleiðing: titlar í stærð 36 og 44 fá 28 px hástafi). Nýtt: `AssetFactory.pixel_font(face, scale)` (`"stort"`/`"smatt"`; V46 notar það fyrir damage-tölur).
- `ui/widgets.py:74` `draw_text`: efra vinstra horn námundað að sléttum tölum. `glow_text` (`:95–122`): smoothscale-bjarminn víkur fyrir þrepuðum bjarma, 3 þrep, 2/4/6 px út, alpha 96/56/24 (viðbót ritara: tölur).
- **Merki leiksins** `logo_solhvorf`: „SÓLHVÖRF“ sem grid, 11 raðir, mest 64 dálkar, teiknað ×8 á `layout.MAIN_MENU["title"]["pos"]` (640, 150) í stað `glow_text` í stærð 120. Stafirnir í `w` (#F4EFE2 = `UI["text"]`); Ó-ið er sólin í búri (`y`, `o`, `Y` bak við rimla í `x`); bjarmi í þremur þrepum á bak við stafina, aldrei ofan á þeim.
- **HUD á 2 px neti** (`ui/hud.py`, sömu rammar í `ui/layout.py`): lýsisstika með 2 px ramma, loga við enda fyllingar (`hud_oil_flame`, 4 × 6) og ljósri efri brún (ein UI-pixlaröð `#FFF1B8`) · Boss-stika með skrautramma (sömu hornhnútar og spjöld, `ui/widgets.py:_build_panel`) og fasamerkjum (tígull 2 UI-pixla breiður) í stað hvítra strika · slots með hornhnútum · takkamerki sem grid: `hud_key_lmb`, `hud_key_rmb` (mús, 7 × 10), `hud_key_q` (9 × 9), `hud_key_bil` (17 × 9) · Dash-táknið sem grid `hud_dash` (10 × 8) í stað tveggja sléttra þríhyrninga · rúnatákn úr `RUNE_GLYPHS` með 2 px ferningspenna og þrepuðum bjarma í stað smoothscale (`ui/glyphs.py:127–154`) · kort með fylltum herbergjum og 2 px brún (`ui/minimap.py`). Stærðir gridanna: viðbót ritara. Gridin (merki og HUD) eru skráð í `solhvorf/content/packs/v13_ui.py` (`reg.sprites`).
- Áhrifatexti rúnaspjalda (`layout.RUNE_CHOICE["effect"]`, `layout.py:62`), lýsingar í búð (`MERCHANT["desc"]`, `:77`) og texti atburðaspjalda (`states/event.py:48` `LORE_SIZE`) fara í `STORT` ×2 (stærð 22; 9 → 14 px). Regla: `line_h` ≥ hæð letursins + 2.
- Toast V08 helst á forminu `("text", titill, lína)` með ramma í `UI["danger"]`.
- **Regla þegar texti kemst ekki fyrir:** textinn víkur (styttri strengur, línuskipting, `SMATT` í stað `STORT`) eða ramminn (tala í `layout.py` sem ekkert próf festir), aldrei prófið. Rammi sem próf festir (t.d. `HUD`-einingar, spjöld rúnavals, raðir Stillinga) hreyfist ekki.

**Skrár.**

<!-- skrar
N solhvorf/ui/font_data.py
N solhvorf/ui/pixelfont.py
N solhvorf/content/packs/v13_ui.py
N solhvorf/scenes/v13_ui.py
N tests/test_v13_pixelfont.py
B solhvorf/render/assets.py
B solhvorf/ui/widgets.py
B solhvorf/ui/hud.py
B solhvorf/ui/minimap.py
B solhvorf/ui/glyphs.py
B solhvorf/ui/layout.py
B solhvorf/states/main_menu.py
B solhvorf/states/hub.py
B solhvorf/states/pause.py
B solhvorf/states/event.py
B solhvorf/states/game_over.py :: aðeins .copy() í eigin cache á undan set_alpha (lína 374)
B solhvorf/states/stave_choice.py
B solhvorf/strings.py
B tests/test_assets.py
-->

- Nýjar: `ui/font_data.py`, `ui/pixelfont.py`, `content/packs/v13_ui.py`, `scenes/v13_ui.py`, `tests/test_v13_pixelfont.py`.
- Breyttar (pakkinn á þær í bylgjunni): `render/assets.py` (aðeins `font` og `pixel_font`), `ui/widgets.py`, `ui/hud.py`, `ui/minimap.py`, `ui/glyphs.py`, `ui/layout.py`, `states/main_menu.py` (merkið), `states/hub.py` og `states/pause.py` (texti sem flæðir út), `states/event.py` og `states/stave_choice.py` (stærðir og línubil), `states/game_over.py` (`.copy()` á undan `set_alpha`), aðrir skjáir í `states/` aðeins ef texti flæðir út, `strings.py` (aðeins styttingar texta sem ekkert próf festir), `tests/test_assets.py` (eitt próf). `states/run.py` breytist ekki (`draw_text` þar fær nýja letrið sjálfkrafa); þurfi þess er það kóðabútur sem samsetningin setur inn (V14 á skrána).
- Sameiginlegar (breytingu skilað sem kóðabút): engar. Kóðabútar V15 í `states/main_menu.py:554`, `states/hub.py:1016` og `states/pause.py` (`set_track`, `duck_pause`) kalla á föll sem V15 smíðar í sömu bylgju, svo samsetningar-`coder` setur þá inn eftir að V13 og V15 hafa skilað (G1.3); V13 setur þá ekki inn sjálfur.

**Próf sem breyta væntu gildi.** `tests/test_assets.py::test_font_cached` (`:170`): `isinstance(assets.font(18), pygame.font.Font)` → `isinstance(assets.font(18), PixelFont)`; hvers vegna: letrið er ekki lengur pygame-letur. `assets.font(18) is assets.font(18)` stendur. `coder` V13 gerir breytinguna í prófinu og nefnir hana í commit (G2.4).

**Próf sem gætu fallið (textinn eða ramminn víkur).** Mæling ritara: `AssetFactory.font` skipt út fyrir letur sem er 45% breiðara og 65% hærra en freesansbold (nálgun á `SMATT` ×2 og `STORT` ×2) og prófin keyrð. Féll: `tests/test_p20_staves.py::test_texts_from_stave_text_and_fit_on_page` (draumstafur, „hverri nýrri hæð.“ fer út af síðunni; þegar við 25% breiðara) → síðutexti í `SMATT` eða þéttara línubil í `stave_choice.py`, eða styttri `STAVE_TEXT`. Féll vegna þess að mælingarletrið hafði ekki cache: `tests/test_p25_screens.py::test_no_new_surface_per_frame_in_steady_state[settings|hub_amma|chest_full]` → `render` VERÐUR að nota cache. Stóðust í mælingunni en eru næst mörkum: `test_p15_screens.py::test_all_18_card_texts_fit_inside_card`, `::test_all_18_merchant_and_pause_texts_fit` (fara í stærð 22), `test_p16_events.py::test_texts_fit_panel` og `test_p21_events.py::test_texts_fit_panel` (2–5 línur, `DIVIDER_Y`, titill ≤ `PANEL.w`), `test_p25_screens.py::test_no_card_text_outside_card[ach_full|ach_empty]`, `::test_stats_all_twenty_texts_drawn_and_scroll_clamps`, `test_state_m9.py::test_m92_menu_opens_achievements_and_stats_overlays`, `::test_m92_achievements_screen_empty_and_full`, `::test_m92_stats_screen_empty_full_and_scroll`, `::test_m92_wrap_text_ellipsis_stays_inside`, `test_state_core.py::test_pause_draws_rune_list`, `::test_damage_number_crit_and_pool` (crit hærri en venjuleg: 20 → `STORT` ×2, 14 → `SMATT` ×2), `test_p14_bossframe.py::test_no_new_surface_per_frame_and_fast` (< 3 ms). Pixlapróf HUD sem teikningin verður að virða: `test_state_core.py::test_hud_oil_bar` (`COLORS["focus"]` í (x + 10, cy) við 50 lýsi, ekki við x + 3w/4; `COLORS["danger"]` í (x + 6, cy) við 10 lýsi, blikkar á 1/3 s), `::test_hud_hearts`, `::test_hud_rune_cells` (34 × 40, y 648), `::test_hud_layout_has_all_units`, `::test_hud_banner_low_and_empty`, `test_state_m6.py::test_m6_boss_bar_hud` (`COLORS["heart"]` í 0,75w á miðlínu; pixill í `UI["text"]` á x hvers þröskuldar á miðlínu; nafnið í `UI["text"]` innan x 560–720, y 636–656; ræman x 400–880, y 632–682 svört án Boss), `test_p10_hud.py::test_boss_bar_fills_from_left_then_static`, `::test_banner_and_hint_boxes_empty_and_still`, `::test_boss_strip_black_right_after_defeat`, `::test_banner_slides_in_and_out_then_blank`. Valmynd: `test_p04_menu.py::test_menu_moves_but_buttons_and_title_stay` (> 200 sýni á 2 px neti í lit `UI["text"]` innan (640 ± 220, 150 ± 40), eins ±3 milli ramma), `::test_focused_button_has_arrows_beside_text`, `::test_boot_bar_pixels_unchanged`.

**Viðmið.**

- **Röð innan pakkans (um 280 stafir teiknaðir blint).** Skref 1: `font_data.py`, `pixelfont.py` og senan `v13_font_sheet` (öll tákn beggja leturgerða ×2 og ×4, og „LJÓSIÐ SLOKKNAÐI“, „ekki“, „Hraunhellar“, „Silfur“, „damage“, „Grýluhellir“); `coder` skilar. Aðallotan ber hana saman við `build/v3/a/img/font_default_x2.png` og samþykkir eða sendir eina leiðréttingu. Skref 2: `assets.font` skipt yfir og öll textapróf að ofan keyrð og löguð eftir reglunni. Skref 3: merki, HUD og tákn.
- `tests/test_v13_pixelfont.py`: `test_every_displayed_char_in_both_fonts` (öll gildi í `solhvorf.strings` og strengjum efnisskrárinnar, `{…}` fjarlægt) · `test_glyph_grids_well_formed` (`cell` raðir, jöfn breidd, aðeins `#`/`.`, breiddir i, l, m, w eins og taflan) · `test_no_kerning_gap` (í `assets.font(22)` (`STORT` ×2) og `assets.font(18)` (`SMATT` ×2): `size("ekki")[0]` = 2 × (summa breidda + 3); sama fyrir „SLOKKNAÐI“; G2.39) · `test_render_cached_and_bounded` (sami strengur, letur og litur → sama Surface; `pygame.Color` og tuple gefa sama lykil; „Silfur“ í stærð 18 og 44 → ólíkar myndir; 600 ólíkir → cache ≤ 512) · `test_render_result_not_mutated_by_callers` (G2.10: eftir að HUD, Game over og atburðaspjald hafa teiknað með alpha er `get_alpha()` myndarinnar í cache óbreytt) · `test_size_mapping_even_scales` (allar 14 stærðirnar) · `test_text_blits_on_2px_grid` (`draw_text` skilar rect með sléttum x og y) · `test_hud_on_2px_grid` (G2.3: `_hud_surface(hud)` úr `tests/_state_helpers.py` (V05; `HUD.draw` á auðan 1280 × 720 flöt eftir `hud.reset(6, 6, 100.0, 0, 1, "Hraunhellar")`, auk Boss-stiku og rúna): allur texti, rammar, lýsisstika, Boss-stika og kort á 2 px neti, þ.e. hver 2 × 2 reitur á sléttum hnitum er einn litur. Sprite-reitir með `HUD_SPRITE_SCALE` = 3 (`ui/layout.py:212`: hjörtu, silfur, tákn í slots) eru undanskildir og haldast ×3, því `_heart_px` (`r.x + gx * 3 + 1`) og rammar HUD eru festir) · `test_logo_text_color_and_glow_behind`.
- Senur fyrir og eftir: `ui_kit`, `menu`, `rune_choice`, `cards_full`, `shop_full`, `pause_full`, `stats_full`, `ach_full`, `settings`, `stave_page`, `gameover_full`, `victory_full`, `doc_hud`, `hud_strip`, `toast`, `ev_alfasteinn_panel`; nýjar `v13_font_sheet`, `v13_logo`, `v13_hud_states` (fullt/tómt lýsi, Boss-stika, rúnir).
- Benchmark: óbreytt innan ±0,3 ms (allt úr cache).
- Þarf mannlega prófun: læsileiki `SMATT` ×2 á 1080p og 1440p; hvort merkið stendur undir því að vera merki leiksins.

**Ekki hluti af pakkanum.** Damage-tölur (V46); nýir skjáir og hnappar (V19, V20); merkimiðar úttektartóls `--scenes` (`scenes/__init__.py:165–167`); enska.

**Skorið fyrst innan pakkans.** HUD-táknin (takkamerki, Dash-grid, rúnapenni), svo kortið, svo þrepaður bjarmi `glow_text` utan merkisins. Aldrei skorið: bæði letrin, vörpun stærða og merkið.

### V14 · Sléttir skuggar

**Bylgja 3 · stærð L · úr: A3 · þarf á undan: V04, V05**

**Markmið.** Eina útlitsatriðið sem notandinn hefur nefnt berum orðum („pixelated darkness“): skuggar fylgja veggjum og súlum, ekki reitum, og snúast samfellt þegar Sunna gengur; svæði sem hún hefur séð opnast í lögun sjónlínunnar, ekki í 16 px ferningum. Ljósið verður það sem hönnunin segir að það sé: kjarninn. Þjónar „aldrei frumgerð“.

**Hvað verður til.**

- **Tvær leiðir, ein sjálfgefin (S5, S10).** `LightMap(view=VIEW, shadows=None)`; `None` → `lighting.DEFAULT_SHADOWS = "geo"`. Eigindin `LightMap.shadow_mode` (`"geo"` eða `"tile"`) er valda leiðin, sett í `__init__` (G2.26). `shadows="tile"` er varaleiðin: núverandi teikning P30 óbreytt, til samanburðar. Engin önnur leið velur `"tile"`: leikurinn, headless, `--smoke`, `--scenes` og `--benchmark` teikna allir með `"geo"`. `LightMap.last_mode` (`"geo"`, `"tile"` eða `None`) er sett í hverju `render` svo próf sjái hvaða leið var teiknuð. Í `"geo"` með sjónlínu en án auga kastar `render` `RuntimeError("geo-skuggar þurfa set_eye(); varaleiðin er LightMap(shadows='tile')")`: engin þögul varaleið.
- `LightMap.set_eye(pos)` (heimshnit). `states/run.py:2174` (`draw`, verður áfram í `run.py` eftir V04): `lightmap.set_eye(self.player.render_pos(alpha))` við hlið `set_sight`. Maskinn er endurreiknaður aðeins þegar `(round(x), round(y))` augans, sýnilega mengið eða `floor.blocked` breytist.
- Ný eining `solhvorf/render/geo_light.py`, fastar `GEO = {"shadow_res": 2, "penumbra_px": 4, "wall_inset_px": 2}` (í einingunni, ekki í `config.py`; viðbót ritara: `wall_inset_px`):
  - `GeoWalls.build(floor)`: brúnir ógegnsærra tiles (`floor.is_wall`, sama regla og `Fov`, svo lokuð hlið varpa skugga) sameinaðar í langar láréttar og lóðréttar línur, einu sinni per hæð; endurbyggt þegar `frozenset(floor.blocked)` breytist.
  - `GeoShadows.mask(eye, offset, visible)`: í forúthlutaðri Surface í hálfri upplausn (320 × 180): hvítt, svo fyrir hverja línu innan sjónradíuss sem snýr FRÁ auganu svartur skuggaferhyrningur varpaður frá henni út fyrir sýnina (`pygame.draw.polygon`); skugginn byrjar `wall_inset_px` inni í vegg-tile, svo fremsta vegg-tile helst lýst; vegg-tiles í `visible` eru lýst eftir harða tile-maskanum (engar sagtennur meðfram veggjum); skífa sjónradíussins (`WORLD["fov_tiles"]` = 12 tiles) margfölduð á; mýkt um `penumbra_px` (smoothscale niður og upp í forúthlutaða Surface) og skalað í 640 × 360.
  - `GeoMemory`: könnunarminni í pixlum, Surface í hálfri upplausn hæðarinnar (8 px per tile, t.d. 640 × 384 fyrir 80 × 48 tiles); sýnilegi maskinn er lagður í það með `BLEND_RGB_MAX` í hverjum ramma. `stamp(tiles)` málar heil tiles: tiles sem bætast í `seen` án þess að vera í `visible` (t.d. sýnd á annan hátt) eru stimpluð í `set_visibility`. `clear()` í `clear_visibility` (ný hæð). `floor.seen` (rökfræðin, kortið) er óbreytt.
- `render` í `"geo"` er sama samsetning og nú með nýju mönkunum: (ambient, fjarlægðardofnun `set_sight`, ljós) × sýnilegt-geo + hálft ambient × max(0, minni − sýnilegt-geo), margfaldað með `_soft_known_inner` (óséð tile svört nema mest 2 px við brún, eins og nú). Kyrr ljós með eigin tile-mengi: `_clipped_image_geo(light, r)` (sama aðferð, einu sinni, í cache eins og `_clipped_image`). `_clipped_image` (tile) stendur óbreytt.
- `soft_visibility_inner(offset)` í `"geo"`: sýnilegt-geo × harði tile-maskinn sýnilegra tiles, svo glóð `atmosphere` (`_apply_mask`, `atmosphere.py:756–778`) nær aldrei út fyrir sýnileg tiles; `atmosphere.py` breytist ekki.
- Tile-maskarnir (`_vis_mask`, `_cur_*`, dofnun, `fading`) eru áfram reiknaðir í `"geo"` (varaleiðin, harða klippingin og `fading` nota þá).
- **Hegðun geo-leiðarinnar við breytingar (G2.26):** sýnilegi geo-maskinn breytist STRAX (engin dofnun milli ramma), hvort sem hlið opnast (`floor.blocked` breytist og `GeoWalls` er endurbyggt), Sunna er flutt (teleport, nýtt auga) eða Blossi breytir sýninni; `GeoMemory` dofnar aldrei; við `set_visibility(..., snap=True)` er ekkert lagt á milli gamla og nýja ástandsins; `clear_visibility` tæmir `GeoMemory`.
- **Rökfræðin breytist ekki:** `Fov.compute`, `run.visible`, `floor.seen`, `is_lit`, `Light.tiles` og hvað óvinir sjá eru ósnert; aðeins teikningin.

**Skrár.**

<!-- skrar
N solhvorf/render/geo_light.py
B solhvorf/render/lighting.py
B solhvorf/states/run.py
N solhvorf/scenes/v14_shadows.py
N tests/test_v14_shadows.py
B tests/test_light.py
B tests/test_p30_softlight.py
B tests/test_state_core.py
-->

- Nýjar: `render/geo_light.py`, `scenes/v14_shadows.py`, `tests/test_v14_shadows.py`.
- Breyttar (pakkinn á þær í bylgjunni): `render/lighting.py`, `states/run.py` (aðeins línan í `draw`), og þrjár prófunarskrár (aðeins val leiðar eða auga, sjá að neðan).
- Sameiginlegar (breytingu skilað sem kóðabút): engar.

**Próf sem breyta væntu gildi.** Engin gildi breytast; tvenns konar breyting á uppsetningu, ein lína hvert (`coder` V14 gerir hana í prófunum sjálfum og nefnir hana í commit, G2.4):

- **Velja varaleiðina berum orðum** (`LightMap()` → `LightMap(shadows="tile")`): `tests/test_p30_softlight.py::test_tile_centers_exact[3 hliðranir]`, `::test_visible_unseen_edge_is_soft_and_monotone`, `::test_visible_seen_edge_no_streak`, `::test_corner_is_rounded`, `::test_sight_falloff_with_distance`, `::test_visibility_without_update_is_immediate`, `::test_visibility_fades_over_time`, `::test_snap_and_clear_skip_fade`, og `tests/test_state_core.py::test_renderer_fog_handles_offsets_outside_floor`. Hvers vegna það veikir þau ekki: þau nota handsmíðuð `visible`-mengi sem engin rúmfræði gefur (allt gólf sýnilegt, ræmur, eitt tile) og fullyrðingar um miðjur og brúnir TILES; þau prófa varaleiðina nákvæmlega eins og áður, og leiðin sem leikmaðurinn sér fær tvíbura í `tests/test_v14_shadows.py`.
- **Geo-leiðin með auga** (bætt við `lm.set_eye(center(*src))`, fullyrðingar og gildi óbreytt): `tests/test_light.py::test_apply_light_brighter_near_source`, `::test_apply_seen_half_ambient_unseen_black`, `::test_light_outside_player_sight_not_seen`, `::test_apply_offsets_outside_floor[4 hliðranir]` (í `_setup`). Hvers vegna það veikir þau ekki: `visible` kemur úr `Fov` frá sama punkti og augað, og fasta reglan (ambient í beinni sjónlínu utan ljóss, hálft ambient ±2 á séðu tile, svart á óséðu) er nú prófuð á því sem leikmaðurinn sér.
- Standa óbreytt (og keyra geo í gegnum `RunState`): `test_p30_softlight.py::test_clipped_brazier_light_soft_edge` og `test_light.py::test_clipped_light_is_cached_and_clipped` (kalla á `_clipped_image` með nafni), `::test_no_new_surfaces_while_walking`, `::test_run_feeds_lightmap`, `::test_logic_unchanged_by_fade`, `::test_smoke_600_reproducible`, `test_light.py::test_run_lit_brazier_pixel_brighter_than_unlit`, `::test_flare_fade_bounded_base_cache` (≤ 16 grunnmyndir), `test_p07_atmosphere.py::test_unseen_tiles_stay_black_and_no_glow_outside_visible`, `::test_ambient_and_light_cache_unchanged`.

**Viðmið.**

- `tests/test_v14_shadows.py`: `test_geo_is_default_everywhere` (`LightMap().shadow_mode == "geo"`; `last_mode == "geo"` eftir ramma í `RunState`, eftir senuna `fight_b1`, eftir `game.run(smoke_steps=300)` og eftir `setup_benchmark`) · `test_geo_without_eye_raises` · `test_geo_point_values` (veggur x = 15, auga í (8, 10): punktar með óhindraða línu og ≥ 4 px frá skuggabrún nákvæmlega ambient; miðja stimplaðs séðs tile hálft ±2; aldrei séð svart) · `test_geo_memory_half_ambient` (svæði sem var lýst og fer í skugga þegar augað færist er hálft ±2) · `test_geo_edge_monotone` (brún súluskugga einhalla, ≥ 3 millistig) · `test_shadow_turns_with_eye` (augað færist 32 px til hliðar: þyngdarpunktur skuggans bak við 2 × 2 súlu snýst ≥ 20° hinum megin) · `test_unseen_tiles_black_geo` (pixlar tiles utan séðs ∪ sýnilegs, > 2 px frá brún, svartir) · `test_inner_mask_only_on_visible_tiles` · `test_clipped_geo_cached_and_clipped` · `test_mismatch_under_5_percent` (3 seeds × 3 biome, 60 staðir hvert: hlutfall `Fov`-sýnilegra gólf-tiles með miðju þar sem geo-maskinn < 128 er < 5%; mælt 3,1% án `wall_inset_px`) · `test_logic_identical_geo_vs_tile` (`game.run(smoke_steps=1800)`: atburðaskrá og lokastaða Sunnu eins með `DEFAULT_SHADOWS` `"geo"` og `"tile"`) · `test_memory_cleared_on_new_floor` · `test_geo_door_open_and_teleport` (tvíburi `test_visibility_fades_over_time` og `test_snap_and_clear_skip_fade` fyrir geo, G2.26: hlið opnast → skuggi lokaða hliðsins horfinn í næsta ramma; Sunna flutt 200 px → maskinn frá nýja auganu í næsta ramma; `snap=True` → engin millistig; `GeoMemory` óbreytt milli ramma án nýrrar sýnar; `clear_visibility` tæmir það).
- Senur fyrir og eftir: `soft_edges`, `soft_brazier`, `soft_ring`, `soft_walk_strip`, `fight_b1`, `fight_b2`, `fight_b3`, `mood_hrun`, `dark_b1`, `boss_gryla_dark`; nýjar `v14_pillar_walk_strip` (Sunna gengur fram hjá súlu, skugginn snýst) og `v14_tile_fight_b2`, `v14_tile_soft_brazier` (sömu uppstillingar með `shadows="tile"`: varaleiðin hlið við hlið). Viðmiðsmynd frumgerðar: `build/v3/a/img/ljos_samanburdur.png`.
- Afköst: `LightMap.render` + `set_eye` að meðaltali ≤ 1,0 ms í göngu í `fight_b1` (skráð í skýrslu `coder`, ekki próf); benchmark ≤ 16,6 ms í hliði.
- Þarf mannlega prófun: hvort skuggabrúnin titrar í göngu (hálf upplausn, 1 px skref); hvort verur sem verða augu ein við súlur trufla.

**Ekki hluti af pakkanum.** Stilling „Skuggar: einfaldir“ (nýr stillingalykill; V19 ræður); breyting á `Fov`, `is_lit` eða skynjun botsins; merking `run.visible` (mengi tiles úr `Fov`, `states/run.py:1896`) breytist ekki, hvorki tegund né innihald, því heiðarlegi botinn (V17, `sim/perception.py`) byggir á henni; bergáferð í óséðu (V46); breyting á `addons/atmosphere.py`.

**Skorið fyrst innan pakkans.** `_clipped_image_geo` (eldstæði halda tile-klippingu), svo sameining brúna (brún per vegg-tile ef afköst leyfa). Aldrei skorið: geo-maskinn OG könnunarminnið í pixlum (frumgerðin sýndi að maskinn einn breytir myndinni nánast ekkert).

### V15 · Tónlist I: kerfið og tvö lög

**Bylgja 3 · stærð L · úr: B1 (fyrri hluti) · þarf á undan: V03, V05, V07**

**Markmið.** Aðalvalmyndin og 1. hæð fá tónlist sem heyrist í fartölvuhátölurum: leiðarstef leiksins í valmynd og langspilslag í Hraunhellum, sem þéttist í bardaga, þynnist þegar lýsið er lágt og þagnar þegar lampinn slokknar (ljósið heyrist). Í dag er „tónlistin“ þrír sínusar á 55–131 Hz (100% orku undir 300 Hz) og valmyndin þögul. Þjónar „aldrei frumgerð“; kerfið er smíðað fyrir öll níu lögin, en aðeins tvö eru samin svo notandinn geti dæmt þau áður en V30 semur hin sjö (S11).

**Forsenda (G1.4).** Svar notandans við frumgerðinni (`build/v3/b/wav/`, hlustað á stoppinu eftir bylgju 2) er lesið úr kaflanum „Svör notanda (bylgja 2)“ efst í `PROGRESS.md` áður en verklýsing V15 er skrifuð. Sé svarlínan auð gildir „já“ (lögin tvö eins og hér að neðan) og það er skráð í `PROGRESS.md`; biðji notandinn um breytingu skrifar aðallotan hana inn í verklýsinguna.

**Hvað verður til.**

- **`solhvorf/audio/music_instruments.py`** (hreint Python, bylgjutafla með yfirtónum flísalögð í lengd nótunnar, skyndiminni per (hljóðfæri, midi, lengd); flutt úr `tools/v3/music_proto.py:43–176` (afriti V02 af `build/v3/b/`); notar EKKI nýju föll `synth.py`, sem V16 á í sömu bylgju):
  - `langspil(midi, s)`: yfirtónar 1–12 með styrk 1/k^1,15, tveir strengir með 7 centa mun (× 1,004), innkoma 4 ms, veldisfall τ = 0,45 + 0,25 × s, 250 ms hali.
  - `kvaedarodd(midi, s)`: yfirtónar (1; 0,55; 0,75; 0,5; 0,22; 0,12; 0,06), innkoma 70 ms, tremolo 5 Hz með dýpt 0,12, útslökkvun 120 ms.
  - `klukka(midi, s)` (fyrir `is` í V30): hlutatónar 1; 2,76; 5,4 með styrk 1; 0,5; 0,25, veldisfall τ = 0,9 s.
  - `tromma(sterk)`: sínus 95 → 50 Hz (veik: 140 → 90) + low-pass noise (900 / 1800 Hz) úr `random.Random(7)`, 220 ms, fall í öðru veldi, AUK 15 ms high-pass smells svo stofninn hafi ≥ 30% orku yfir 300 Hz (frumgerðin: 91,5% undir 200 Hz).
  - `bordun(s, midis)`: grunntónn og fimmund með yfirtónum 1–6 (1,0; 0,6; 0,5; 0,3; 0,2; 0,12), tíðnir heil margfeldi af 1/lengd (samskeytalaust), tvö bogastrok á takt (styrkur 0,72 − 0,28 cos, þ.e. 0,44–1,0).
  - `bergmal(sýni, seinkun_s, endurgjöf, styrkur)`: þrjú bergmál vafin um lykkjuna.
- **`solhvorf/audio/music_tracks.py`:** `TRACKS = {id: {"bpm", "beats", "steps": 16, "bars", "mode", "stems": {heiti: {"inst", "root_midi" eða "midis", "bars": [[(skref, þrep, lengd[, hálftónar]), …], …], "vol", "echo"}}}}`. Þrep 0 = grunntónn, 7 = áttund ofar; midi = `root_midi + 12 × (þrep // 7) + MODES[mode][þrep % 7]` + hálftónar (valkvætt fjórða gildi). `MODES`: `lydian` (0, 2, 4, 6, 7, 9, 11), `dorian` (0, 2, 3, 5, 7, 9, 10), `phrygian` (0, 1, 3, 5, 7, 8, 10), `locrian` (0, 1, 3, 5, 6, 8, 10), `moll_hf` (0, 2, 3, 6, 7, 8, 11). Lengd takts `22050 × 60 / bpm × beats` er heil tala sýna. Lögin tvö:

| id | Hvar | Tóntegund | BPM | Taktur | Lykkja | Stofnar (taktar · hljóðfæri · vol) | Minni |
|---|---|---|---|---|---|---|---|
| `valmynd` | aðalvalmynd (og baðstofa þar til V30) | D lýdísk | 60, 4/4 | 88200 sýni, 4,0 s | 8 taktar, 32,0 s | `bordun` 1 · D2 + A2 (38, 45) · 0,30; `lag` 8 · kvæðarödd, rót D4 (62) · 0,42; `tvisongur` 8 · kvæðarödd · 0,34 | 3,0 MB |
| `hraun` | Hraunhellar | A dórísk | 72, 4/4 | 73500 sýni, 3,33 s | 8 taktar, 26,7 s | `bordun` 1 · A2 + E3 (45, 52) · 0,30; `lag` 8 · langspil, rót A3 (57) · 0,42; `tvisongur` 8 · kvæðarödd · 0,34; `slagverk` 2 · tromma · 0,45 | 2,79 MB |

  - `valmynd`, `lag` (leiðarstefið, B1: `1(8) 5(8) | #4(4) 5(12) | 6(4) 5(4) 3(8) | 2(4) 1(12)`), taktar 1–4 og aftur 5–8: [(0, 0, 8), (8, 4, 8)], [(0, 3, 4), (4, 4, 12)], [(0, 5, 4), (4, 4, 4), (8, 2, 8)], [(0, 1, 4), (4, 0, 12)]. `tvisongur`: taktar 1–4 þögn, 5–7 sömu nótur og `lag` + 7 hálftónar, taktur 8 [(0, 1, 4, 7), (4, 7, 12)] (endar á grunntóni áttund ofar, regla B1). Bergmál á `lag` og `tvisongur` (0,5 s; 0,25; 0,20). Vol og bergmál `valmynd` eru viðbót ritara.
  - `hraun`, nótu fyrir nótu úr `tools/v3/music_proto.py:186–204` (65 nótur), í þrepum: `lag` [(0,4,4),(4,4,2),(6,3,2),(8,4,4),(12,6,2),(14,4,2)], [(0,3,4),(4,2,2),(6,3,2),(8,4,8)], [(0,4,4),(4,6,2),(6,7,2),(8,6,4),(12,4,2),(14,3,2)], [(0,2,2),(2,3,2),(4,4,4),(8,0,8)], [(0,7,6),(6,6,2),(8,5,4),(12,4,4)], [(0,6,4),(4,5,2),(6,4,2),(8,3,8)], [(0,4,4),(4,3,2),(6,2,2),(8,1,4),(12,2,2),(14,3,2)], [(0,4,4),(4,3,4),(8,0,8)]; `tvisongur` taktar 1–3 þögn, 4 [(8,4,8)], 5–7 = `lag` + 7 hálftónar, 8 [(0,8,4),(4,7,4),(8,7,8)]; `slagverk` [(0, sterk), (6, veik), (8, sterk), (12, veik), (14, veik)], [(0, sterk), (4, veik), (8, sterk), (10, veik), (12, sterk)]. Bergmál: `lag` (0,4167 s; 0,33; 0,28), `tvisongur` (0,4167 s; 0,33; 0,22).
- **`solhvorf/audio/music.py`:** `MusicBuilder(track_id)`, generator sem skilar sér eftir hverja nótu og eftir hverja 4096 sýna sneið í bordún, bergmáli og umbreytingu í `array('h')` (viðbót ritara: ein bergmálsumferð tók 100 ms í frumgerðinni, svo „eftir hverja umferð“ dugar ekki fyrir 2 ms). `MusicPlayer(audio)`: hver stofn er eitt `Sound` (ekki í `audio.sounds`) á eigin rás, `STEM_CHANNELS = (2, 3, 4, 5)`, `loops=-1`; allir stofnar lags ræstir í sömu lykkju þegar ALLT lagið er tilbúið (sýnisamstillt, `build/v3/b/queue_test.txt` 40 af 40). Smíði: mest `BUILD_MS_PER_FRAME = 2.0` ms á ramma, en 6,0 ms meðan beðið er eftir laginu sem á að hljóma og ekkert lag hljómar (viðbót ritara: aðalvalmynd við ræsingu); röð `valmynd` frá fyrsta `update` eftir `init`, svo `hraun`; mest `MAX_LOADED = 3` lög í minni. Engin þráðavinnsla, aldrei `run.rng` (eigin `random.Random(fast)`), ekkert smíðað í null-ham. `BIOME_TRACKS = {1: "hraun", 2: "is", 3: "hellir"}`, `BOSS_TRACKS = {}` (V30); lag sem er ekki til þagnar (aðeins drón). `TRACK_FALLBACK = {"badstofa": ("valmynd", "hvild")}` (viðbót ritara; V30 tekur út).
- **Ástand** (styrkur hvers stofns eltir markgildi línulega á 1,5 s; `lok` á 1,0 s):

| Ástand | Kveikja | bordun | lag | tvisongur | slagverk |
|---|---|---|---|---|---|
| `valmynd` (viðbót ritara) | `set_track("valmynd")` | 1,0 | 1,0 | 1,0 | – |
| `hvild` (viðbót ritara) | `set_track("badstofa")` meðan fallback gildir | 1,0 | 0,5 | 0 | – |
| `konnun` | `floor_entered`, `room_cleared` | 1,0 | 0,7 | 0 | 0 |
| `bardagi` | `doors_locked`; `boss_started` meðan ekkert Boss-lag er til | 1,0 | 1,0 | 0,6 | 1,0 |
| `lagt` (yfirlag) | `oil_changed` með lýsi < `LAMP["low_oil"]` (20) | 1,0 | mest 0,25 | 0 | óbreytt |
| `myrkur` (yfirlag) | lýsi 0 (`oil_empty`) þar til `oil_changed` > 0 | 0,6 | 0 | 0 | 0 |
| `pasa` (margfaldari) | `duck_pause(True)` | × 0,4 (líka drón og Boss-lag) | | | |
| `lok` | `boss_defeated`, `run_ended` | allt í 0 | | | |

  Á lögum svæða spilar önnur hver umferð lykkjunnar `lag` á 0 (B1). Boss-bardagi í V15: `hraun` í `bardagi` og gamla `boss_layer` á rás 1 eins og nú. Gömlu drónin halda áfram á rás 0 sem bassalag (`set_music` og `audio.music` óbreytt).
- **`AudioManager`:** `self.player = MusicPlayer(self)` (aðeins virkt); `track` (id eða `None`); `set_track(id)`: lagið er borið saman EFTIR `TRACK_FALLBACK` (`"badstofa"` → `"valmynd"`); sama lag → aðeins ástandið breytist (`valmynd` → `hvild`), lagið er ekki endurræst; annað lag → skiptin eru í röð: gamla lagið dofnar út á 0,75 s og stöðvast, svo ræsist nýja lagið og dofnar inn á 0,75 s, svo aldrei eru fleiri en 4 stofnar í gangi á rásum 2–5 (`valmynd` 3 + `hraun` 4 = 7 í krossdofnun; G2.7); `duck_pause(on)`; `update` kallar `player.update(dt)`; `_refresh_volumes` gefur stofnum music × master × gain × pása; `muted` þaggar stofna; `stop()` stöðvar og núllstillir spilarann. Stofnar fara ALDREI gegnum `play()`.
- **`--audio-dump`** skrifar líka `DIR/music/<lag>_<stofn>.wav` (ein lengd stofns), `DIR/music/<lag>_<ástand>.wav` (blanda yfir eina lengd lagsins með drón hæðarinnar á music × master = 1, fyrir hvert ástand sem lagið hefur) og `DIR/music/metrics.txt` (lengd, toppur, RMS, dBA50, % yfir 300 Hz, klemmd sýni, samskeyti).
- **`--benchmark --headless --audio` (G1.6):** álagsprófið með mixer á dummy-rekli, `MusicPlayer` virkum og lögunum smíðuðum í keyrslunni (smíðin, 2 ms á ramma, er mæld). `main.py` (kóðabútur): rofinn `--audio` (aðeins með `--benchmark`) býr til `Game(headless=headless, save_path=None, audio=True)`, kallar `game.run_benchmark(frame_times=listi)`, prentar línurnar fimm og sjöttu línuna `BENCHMARK["p99"]` = „99. hundraðshlutamark: {ms:.2f} ms“, og skilar 1 ef meðalrammi > 16,6 ms eða 99. hundraðshluti > `BENCH_P99_LIMIT_MS` = 25,0 ms. `Game.run_benchmark(frames=600, warmup=60, frame_times=None)` (`game.py`): sé listi gefinn fær hann ms hvers talins ramma; lyklar niðurstöðunnar eru óbreyttir (`test_m93_run_benchmark_short` ber þá saman). Án `--audio` er allt óbreytt (`test_m93_main_benchmark_prints_five_lines`: fimm línur, hljóð óvirkt). Strengirnir `BENCHMARK["p99"]` og `CLI["audio"]` = „--benchmark með hljóði: tónlist virk og lög smíðuð í keyrslunni“ fara í `solhvorf/content/packs/v15_tonlist.py` (`reg.strings`).

**Skrár.**

<!-- skrar
N solhvorf/audio/music.py
N solhvorf/audio/music_instruments.py
N solhvorf/audio/music_tracks.py
N tests/test_v15_music.py
N solhvorf/content/packs/v15_tonlist.py
B solhvorf/audio/audio.py
B solhvorf/audio/dump.py
B solhvorf/game.py :: aðeins run_benchmark(…, frame_times=None) og BENCH_P99_LIMIT_MS
B tests/test_state_m9.py :: test_m9_menu_and_hub_have_no_music fær fullyrðinguna audio.track == "badstofa"
S main.py :: --audio með --benchmark: Game(audio=True), sjötta línan p99, skilakóði eftir meðaltali og p99 (V17 á skrána)
S solhvorf/states/main_menu.py :: audio.set_track("valmynd") á eftir set_music(None) (lína 554)
S solhvorf/states/hub.py :: audio.set_track("badstofa") á eftir set_music(None) (lína 1016)
S solhvorf/states/pause.py :: enter kallar audio.duck_pause(True), exit audio.duck_pause(False)
-->

- Nýjar: `solhvorf/audio/music.py`, `music_instruments.py`, `music_tracks.py`; `solhvorf/content/packs/v15_tonlist.py` (strengirnir tveir); `tests/test_v15_music.py`.
- Breyttar (pakkinn á þær í bylgjunni): `solhvorf/audio/audio.py`; `solhvorf/audio/dump.py` (frá V07; enginn annar pakki bylgju 3 snertir hana); `solhvorf/game.py` (aðeins `run_benchmark`; enginn eigandi í bylgju 3); `tests/test_state_m9.py` (eitt próf, sjá að neðan; enginn annar pakki bylgju 3 snertir hana).
- Sameiginlegar (breytingu skilað sem kóðabút): `main.py` (V17), `states/main_menu.py`, `states/hub.py`, `states/pause.py` (V13 á skjáina í bylgju 3). Bútarnir kalla á föll sem V15 smíðar, svo samsetningar-`coder` setur þá inn eftir að bylgjan hefur skilað (G1.3).

**Próf sem breyta væntu gildi.** `tests/test_state_m9.py::test_m9_menu_and_hub_have_no_music` (`test_state_stack.py:5784`; G2.13, G2.4): nú fullyrðir það þögn í baðstofu (`audio.music is None`); fullyrðingin um drónið helst og við bætist `audio.track == "badstofa"`. Hvers vegna: tónlist í valmynd og baðstofu er hönnunarbreyting v3 (S11), og prófið á að fullyrða hana í stað þess að standast af því einu að drónið helst `None`. `coder` V15 gerir breytinguna í prófinu og nefnir hana í commit; prófið er samsetningarpróf (stenst eftir bútinn í `hub.py`). Annars engin: lögin fara hvorki í `sounds.ALL_IDS`, `audio.sounds` né `build_all()`, svo 3 s mörkin í `tests/test_audio.py::test_build_all_under_3_seconds` og `tests/test_state_m9.py::test_m9_boot_builds_33_sounds_under_3_s` standa og talan 33 helst; `test_m9_feel_boss_phase_petrify_boss_die` (`calls == ["boss_phase"]`) stenst því stofnar fara ekki gegnum `play`; `tests/test_state_m9.py::test_m9_m_key_mutes` og `tests/test_audio.py::test_muted_blocks_sfx_and_silences_music` standast og nýtt próf bætir stofnarásum við.

**Viðmið.**

- `tests/test_v15_music.py`: `test_bar_lengths_are_whole_samples` (88200, 73500); `test_stem_lengths_divide_track`; `test_loop_seams_under_5_percent`; `test_stems_above_300_hz` (hver stofn nema `bordun` ≥ 30% orku yfir 300 Hz, `analysis.measure`); `test_no_clipped_samples`; `test_state_mix_with_drone_under_0_dbfs` (hvert ástand + drón hæðarinnar á music × master = 1,0: toppur < 0 dBFS); `test_music_sits_under_sfx` (blanda `bardagi` með sjálfgildum 0,6 × 0,8: dBA50 ≤ −26, þ.e. 4 dB undir flokknum `tid`; viðbót ritara; þessi tvö eru samsetningarpróf, sjá næsta lið); `test_track_switch_never_needs_more_than_4_channels` (valmynd → run og run → baðstofa: í hverjum ramma spila mest 4 af rásum 2–5, og `set_track("badstofa")` á eftir `"valmynd"` endurræsir ekki lagið, G2.7); `test_builder_steps` (miðgildi skrefs ≤ 2 ms, hæsta ≤ 5 ms); `test_same_track_same_samples`; `test_tracks_not_in_sounds`; `test_stems_start_together` (allir stofnar ræstir í sama `update`); `test_states_follow_events` (á alvöru 1. hæð: `floor_entered` → `hraun`/`konnun`; hurðir læstar í bardagaherbergi → `bardagi`; lýsi 15 → `lagt`; lýsi 0 → `myrkur`; hreinsað → `konnun`); `test_menu_valmynd_hub_fallback` (`MainMenuState` → `track == "valmynd"`; `HubState` → `track == "badstofa"` spilað sem `valmynd`/`hvild`); `test_valmynd_ready_within_300_frames` (frá `BootState`); `test_mute_and_pause_silence_stems` (M: rásir 2–5 á 0; pása: × 0,4 ± 0,02); `test_stems_never_via_play`; `test_null_mode_builds_nothing`; `test_update_cost` (meðan lag er í smíðum og annað hljómar: hvert `update` ≤ 2,5 ms í 95% ramma; lag í gangi án smíði: meðaltal ≤ 0,1 ms).
- Samsetningarpróf (G2.20): `test_state_mix_with_drone_under_0_dbfs` og `test_music_sits_under_sfx` mæla tónlist með drónum og flokkum brellna, sem V16 breytir í sömu bylgju. Í eigin keyrslu notar `coder` V15 fast drónmerki (−18 dBFS sínus 55 Hz) í stað drónanna; með raunverulegu drónunum eru prófin keyrð í hliði bylgju 3 eftir að V15 og V16 eru komnir saman.
- `python main.py --audio-dump build/audio/v15` skilar 0 og skrifar `music/`; `metrics.txt` án athugasemda fyrir stofnana sjö.
- `--smoke 30000 --smoke-report --invariants`, endurtakanleikaprófið og 20000 skrefa þekjuprófið standast (tónlistin snertir ekki slembiröð leiksins); `--benchmark --headless` óbreytt (án hljóðs); `python main.py --benchmark --headless --audio` skilar 0: meðalrammi ≤ 16,6 ms og 99. hundraðshluti ≤ 25 ms (nýr liður í hliðinu frá bylgju 3, G1.6). `test_benchmark_audio_flag` (`run_benchmark` skipt út: með `--audio` er `Game` búinn til með hljóði og sex línur prentaðar; skilakóði 1 við p99 26 ms og meðaltal 10 ms).
- Þarf mannlega prófun (forsenda V30, ákvörðun S11): á fartölvuhátölurum, um 3 mínútur: `build/audio/v15/music/valmynd_valmynd.wav` (32 s), `hraun_konnun.wav`, `hraun_bardagi.wav`, `hraun_lagt.wav` og `hraun_myrkur.wav` (26,7 s hver), borið saman við frumgerðina `build/v3/b/wav/proto_hraun_blanda_bardagi.wav` (á vél notandans; WAV-skrár fara ekki í git); svo 5 mínútur í leiknum við stoppið eftir bylgju 4 (aðalvalmynd og 1. hæð). Svar notandans (já, nei eða hvað á að breytast) er skráð í `PROGRESS.md` áður en V30 hefst.

**Ekki hluti af pakkanum.** Hin lögin sjö, Boss-lög, fasar, `dogun` og stingers (V30); `badstofa` sem eigið lag (V30); ducking og umhverfi (V45); stillingar (V19); lög á stiku `BootState` (lögin eru smíðuð í bakgrunni svo `boot.py` og prófin tvö standi).

**Skorið fyrst innan pakkans.** Pása × 0,4 (S-línan í `pause.py`); önnur hver umferð án `lag`; `klukka` flyst í V30. Aldrei skorið: `valmynd` og `hraun`, ástöndin `konnun`, `bardagi`, `lagt` og `myrkur`, smíði í sneiðum og `--audio-dump` laganna.

### V16 · Endurblöndun hljóða

**Bylgja 3 · stærð M · úr: B3 · þarf á undan: V07**

**Markmið.** Högg sem lendir hljómar þyngra en sveifla sem missir marks, viðvaranir heyrast, Skuggabaldur og lágt lýsi heyrast í fartölvuhátölurum, og valmyndarsmellur er ekki jafnhár og dauði Boss. Í dag er A-vegið bil milli brellna 22 dB í öfugri röð (`ui_select` −15,0 dBA = `boss_die` −15,1; `hit` 4,4 dB undir `swing`), `shadow` er 100% undir 100 Hz og blöndun Boss-augnabliks klemmist um +2,2 til +2,5 dBFS með sjálfgildum. Þjónar „skilja án leiðbeininga“ (það sem skiptir máli heyrist mest) og „aldrei frumgerð“.

**Hvað verður til.**

- **Viðbætur við `Synth`** (`solhvorf/audio/synth.py`), hver með sjálfgildi sem gefur nákvæmlega sama úttak og nú: á lagi `"harmonics": [(k, styrkur), …]` (yfirtónar með sama umslagi og sveip); `"decay": "exp"` með `"tau_ms"`; `"sweep": "exp"` (tíðnisveip í veldisfalli); `"vibrato": (Hz, cent)`; á uppskrift `"echo": (s, endurgjöf, styrkur)`; `render(recipe, pitch=1.0, seed=None)` (tíðnir × pitch, lengd óbreytt; `seed=None` = `DEFAULT_SEED`; fyrir tilbrigði í V22).
- **Mjúk klemma í `mix`:** óbreytt upp að 0,9 × clip; fyrir 0,9 × clip < |v| < 1,05 × clip: ± (0,9 + 0,1 × (1,5u − 0,5u³)) × clip með u = (|v| − 0,9 × clip) / (0,15 × clip) (samfelld, halli 1 við 0,9 og 0 við 1,05; viðbót ritara: B3 segir aðeins „þriðja stigs ferill ofan við 0,9 × clip“); ofar ± clip nákvæmlega.
- **`SFX_GAIN = 0.7`** í `sounds.py` (í stað `AUDIO["sfx_gain"]` í `config.py`, sem enginn á í bylgju 3): margfaldar `vol` allra id í `SOUND_IDS` við smíði, ekki styrk rásar, svo `test_sfx_channel_volume` standi. Lykkjurnar fá það ekki.
- **Styrkflokkar** (`analysis.CLASSES` úr V07; dBA50 = A-vegið RMS háværasta 50 ms glugga eftir `SFX_GAIN`, ± 2 dB; mælt nú úr töflu 1.2 í úttektinni):

| Flokkur | Mark | Hljóð (dBA50 nú) |
|---|---|---|
| `ui` | −24 | `ui_move` −20,0 · `ui_select` −15,0 · `ui_back` −17,3 |
| `tid` (tíð hreyfing) | −22 | `swing` −19,4 · `dash` −18,4 · `throw` −18,8 |
| `hogg` | −17 | `hit` −23,8 · `crit` −20,2 · `enemy_die` −20,3 |
| `vidvorun` | −16 | `telegraph` −20,4 · `low_oil` −23,3 · `shadow` −37,1 · `steal` −15,9 |
| `meidsl` | −13 | `player_hurt` −16,6 |
| `storir` (stórir atburðir) | −12 | `explosion` −20,7 · `petrify` −17,9 · `boss_phase` −20,3 · `boss_die` −15,1 · `boss_intro` −22,6 |
| `umbun` | −18 | `oil` −15,3 · `silver` −18,9 · `rune` −19,1 · `room_clear` −15,3 · `ignite` −19,4 · `flare` −16,2 |
| `heimur` | −19 | `snuff` −20,4 · `door_lock` −19,3 |
| `stef` | −16 | `victory` −24,1 · `game_over` −28,9 |

- **Heyranleiki:** hvert hljóð hefur ≥ 30% orkunnar yfir 300 Hz nema drónin þrjú (`analysis.BASS_LAYERS`). Fellur nú: `shadow` 0%, `game_over` 0%, `low_oil` 0%, `boss_layer` 7%, `boss_phase` 11%, `boss_intro` 11%, `petrify` 25%, `explosion` 26%, `player_hurt` 29%.
- **Uppskriftir** (lengdir óbreyttar, því `test_sound_durations` og `test_sound_lengths_in_samples` festa þær; `vol` hvers hljóðs stillt svo það lendi í flokki sínum):
  - `shadow`: 55 + 58 Hz áfram sem undirlag (amp 0,5) + saw 110 og 116 Hz gegnum low-pass 900 Hz (0,25) + sínus 220 og 233 Hz (0,15) + high-pass noise með 3 Hz LFO sem andardráttur (0,1).
  - `low_oil`: triangle 440 Hz + sínus 220 Hz; þriðji tónninn fellur 440 → 330 Hz.
  - `game_over`: hver tónn fær yfirtóna 2 og 3 (0,5 / 0,3 / 0,2) svo öll þrjú þrepin heyrist.
  - `boss_phase`: + saw 160 → 80 Hz gegnum low-pass 1200 → 300 Hz.
  - `boss_intro`: + saw 110 og 165 Hz með low-pass sem opnast 300 → 2000 Hz.
  - `explosion`: + band-pass noise við 1500 Hz fyrstu 60 ms.
  - `hit`: + 15 ms high-pass smellur, triangle 330 → 140 Hz, veldisfall.
  - Drónin: yfirtónar 2, 3 og 4 á −10, −14 og −18 dB (enn heil margfeldi af 0,125 Hz, svo samskeytin haldist).
  - Viðbót ritara (B3 nefnir þau í heyranleikalistanum en gefur ekki uppskrift; annað sem stenst viðmiðin er jafngott): `boss_layer`: noise-hat amp 0,2 → 0,35 og square 220 Hz, 0,06 s á hverju slagi gegnum low-pass 1500 Hz (amp 0,2); `petrify`: + band-pass noise 2000 → 800 Hz (amp 0,2, grjótbrestur); `player_hurt`: + triangle 660 → 330 Hz, 0,12 s (amp 0,15).

**Skrár.**

<!-- skrar
N tests/test_v16_remix.py
B solhvorf/audio/synth.py
B solhvorf/audio/sounds.py
-->

- Nýjar: `tests/test_v16_remix.py`.
- Breyttar (pakkinn á þær í bylgjunni): `solhvorf/audio/synth.py`, `solhvorf/audio/sounds.py`.
- Sameiginlegar (breytingu skilað sem kóðabút): engar.

**Próf sem breyta væntu gildi.** Engin. Verða að standast óbreytt: `tests/test_audio.py::test_sound_durations` og `::test_sound_lengths_in_samples` (lengdir), `::test_louder_vol_gives_higher_peak` (`boss_die` > `ui_move`, `petrify` > `telegraph`, sem flokkarnir halda), `::test_synth_mix_returns_clipped_int16_array` (`max(out) == CLIP`: mjúka klemman nær ± clip nákvæmlega við fulla yfirkeyrslu), `::test_loop_seams_are_small`, `::test_every_sound_valid` (toppur > 1000), `::test_two_builds_give_same_samples`, `::test_sfx_channel_volume` og `tests/test_state_m9.py::test_m9_settings_master_slider_changes_volume_now` (styrkur rásar = sfx × master; skrá V05), og `tests/test_audio.py::test_build_all_under_3_seconds` (`test_audio.py:178`).

**Viðmið.**

- `tests/test_v16_remix.py` (allt með `analysis` úr V07): `test_no_clipped_samples` (öll `ALL_IDS`); `test_class_levels` (parametrað yfir `SOUND_IDS`: dBA50 innan ± 2 dB frá marki flokks); `test_audible_above_300_hz` (allt nema drónin þrjú); `test_last_sample_under_2_percent` (brellur); `test_no_two_sounds_too_similar` (≤ 0,85; mest nú 0,76, `swing` ~ `dash`); `test_worst_mixes_under_0_dbfs` (blöndurnar sex með sjálfgildum 0,8 / 1,0 / 0,6: toppur < 0 dBFS; nú +2,2, +2,5 og +0,3 í þremur); `test_new_synth_options_default_to_old_output` (fyrir hverja af 33 uppskriftum: `render(r) == render(r, pitch=1.0, seed=None)`, og `mix` á merki með toppi ≤ 0,9 × clip gefur sömu sýni og hörð klemma); `test_soft_clip_continuous_and_exact`; `test_render_pitch_keeps_length_and_shifts_frequency` (pitch 2^(1/12) á 440 Hz sínus: núllþveranir × 1,059 ± 1%); `test_sfx_gain_in_samples_not_channel`; `test_build_all_time` (`build_all()` ≤ 1,0 s á þessari vél; mælt nú 0,47 s).
- `python main.py --audio-dump build/audio/v16` skilar 0 og `metrics.txt` hefur „í lagi“ á öllum 33 (lykkjurnar fjórar eftir reglu lykkna í V07: klipping, samskeyti `seam_rel` < 5% og 300 Hz-reglan nema `BASS_LAYERS`; enginn flokkur, G2.19); `mixes.txt` sýnir líka töluna með allt á 1,0 (skráð, ekki krafa; nú +5,3 dBFS).
- `--smoke 30000 --smoke-report --invariants` skilar 0 með sömu atburðarás (uppskriftir snerta ekki slembiröð leiksins).
- Þarf mannlega prófun: á fartölvuhátölurum, um 5 mínútur: `build/audio/v16/hit.wav`, `swing.wav`, `crit.wav`, `player_hurt.wav`, `shadow.wav` (1,5 s), `low_oil.wav`, `game_over.wav` (1,2 s), `boss_intro.wav` (2,1 s), `boss_phase.wav`, `drone_hraun.wav` (8 s) og `mix_*.wav` (sex, 1 s hver), hvert borið saman við `build/v3/b/wav/nu_<id>.wav` (á vél notandans; WAV-skrár fara ekki í git). Spurt: hljómar högg þyngra en sveifla, heyrist Skuggabaldur og er hann ógnandi, er eitthvað skerandi.

**Ekki hluti af pakkanum.** Ný hljóð-id og tilbrigði (V22); tónlist (V15, sem notar ekki nýju föll `Synth` í sömu bylgju); staðsetning og ducking (V45); texti kafla 17 í DESIGN.md (aðallotan).

**Skorið fyrst innan pakkans.** `vibrato` (engin uppskrift í áætluninni þarf það; `echo` helst, því `amb_hellir` í V45 notar það); viðbót ritara á `petrify` og `player_hurt` (þau eru 1–5 prósentustig frá markinu). Aldrei skorið: styrkflokkarnir, heyranleiki `shadow`, `low_oil` og `game_over`, `render(pitch, seed)` (V22 þarf það) og blöndurnar sex undir 0 dBFS.

### V17 · Heiðarlegur bot (`solhvorf/sim/`, `--play`)

**Bylgja 3 · stærð L · úr: F4 · þarf á undan: V01, V02, V03, V05, V06**

**Markmið.** Í fyrsta sinn spilar vél leikinn eins og leikmaður: hún les aðeins það sem sést, forðast viðvaranir, berst við hvern Boss gegnum alla fasa og klárar hæðirnar með hverju vopni. Leikmaðurinn hittir þá aldrei Boss eða veru sem hagar sér öðruvísi en prófin sáu („aldrei frumgerð“): frá bylgju 3 er hver regla keyrð í alvöru bardaga við hvert hlið, og festa sem botinn lendir í er flokkuð sem möguleg villa í leiknum, ekki sem vangeta botsins (lærdómur Skottu).

**Hvað verður til.**

- `solhvorf/sim/` (byggt á `tools/v3/probe.py`, afriti V02 af `build/balance/probe.py`, 1306 línur). Leikurinn flytur hann aldrei inn nema `--play`, endurspilun eða spilunarskrá (V27, V44) eða próf biðji um það (G3.36).
- `harness.py`: `Sim(seed, weapon, skill, biome=1, garments="none", start="run", audio=True, max_minutes=40, veteran=False)`. Býr til `Game(headless=True, save_path=None, audio=audio)` (hljóð á dummy-rekli eins og `--smoke`), byrjar run beint án baðstofu eins og `new_run` (`solhvorf/scenes/base.py:152`) og stígur með `Game.advance_logic(events)` (V06): engin teikning, engin veggklukka. `garments="all"`: hver flík á hámarki í vistuninni í minni. `veteran=True` (G1.5): vistunin í minni fær eitt lokið run áður en keyrslan hefst (`stats.runs_started` = 1 og ein færsla í `run_history` með `result` `"death"` á 1. hæð, eins og `StatsTracker` skráir hana), svo það sem velur á milli kosta eftir fyrsta run (`variety_on`, V25) sé virkt; hliðin á efni fylgja `gating` eins og í headless. `start="hall"` (aðeins próf): Boss-salurinn eftir F10-leiðinni (`RunState._debug_boss`, `run.py:1515`) við uppsetningu. `Sim.run() -> dict` (JSON-línan hér að neðan).
- `perception.py`: `snapshot(run, skill) -> Snapshot` (frosið, aðeins lesið): Sunna (staða, HP, lýsi, cooldown vopns, Dash og Blossa, i-frames); verur á tiles í `run.visible`, upplýstar með stöðu, gerð, FSM-ástandi og HP-hlutfalli, óupplýstar aðeins með stöðu augna; hættur úr `enemy.threat_shapes()` (V06) og `run.collision.attacks` (`Attack`, `solhvorf/combat/collision.py:206`: lögun og ms þar til virk), `warning` áhlaupsvera (Nátttröll, Jólaköttur, Nykur, Þorgeirsboli), skot óvina (`run.projectiles.active`), sprungur og Skuggabaldur; eldstæði, tunnur, pickups, kista, rúnasteinn, Huldukona, atburðir, stigi, hurðir og herbergi sem eftir eru. Ekkert sem sést ekki á skjánum (engin slembiröð, ekkert utan `run.visible`).
- `bot.py`: `Bot(skill, weapon, rng)` með `decide(snapshot) -> Action` (hreyfing í 8 áttir, mið, LMB, RMB, Dash, Blossi, E, val 1–3, Esc). `Action.to_events(camera)` gefur sömu pygame-atburði og lyklaborð og mús: fyrsti lykill hverrar aðgerðar í `config.KEYS`, mús í 1280 × 720 hnitum (viðbót ritara: lyklar úr `KEYS` svo endurkortlagning V40 brjóti ekkert). Lög í forgangsröð:
  1. lifa: út úr hættusvæði gangandi ef tíminn dugar, annars Dash í gegn (i-frames 180 ms); Blossi ef 3 verur eða fleiri eru innan 80 px eða Skuggabaldur eltir og lýsi dugar;
  2. berjast: skotmark (Tilberi með feng fyrst, svo skyttur, svo næsta vera), fjarlægð eftir vopni;
  3. lýsi: tunna þegar lýsi < 60; eldstæði alltaf gegn Nátttröllinu í 3. fasa, Jólakettinum og Grýlu í Myrkrinu, annars ef lýsi ≥ 50 og bardaginn hefur staðið yfir 10 s;
  4. kanna: næsta ókláraða herbergi eftir Dijkstra yfir tiles (`probe.py:333–360`), svo salurinn, svo stiginn;
  5. yfirlög (`policy.py`): rúnaval, búð, atburðir og stafir eftir forgangstöflu, sjálfgefið eftir `rarity` og þörf (líf fyrst ef HP ≤ 2). Óþekkt yfirlag (efni síðari bylgna): takki `1`, Enter, Esc eftir 2 s, og `unknown_overlay` talið (viðbót ritara).
- Vopnaprófílar: Atgeir heldur 22–28 px og kastar á skyttur og Tilbera; Sax ≤ 20 px, klárar combo, Dash oftar; Slöngva heldur 110–170 px, hörfar, Glóðarsteinn á hópa; Galdrastafur 28–34 px, Ljósör á línu, Blossi ódýrari.
- Færnistig, `SKILLS` í `bot.py` (upphafsgildi; V44 og V49 bera þau saman við mannlega spilun):

| | `byrjandi` | `medal` | `godur` |
|---|---|---|---|
| Viðbragðstími · ákvörðun endurmetin á | 450 ms · 250 ms | 280 ms · 150 ms | 180 ms · 100 ms |
| Skekkja í miði (staðalfrávik) | 25° | 12° | 5° |
| Tekur ekki eftir viðvörun · heldur áfram að ráðast á í viðvörun | 25% · 50% | 10% · 25% | 3% · 5% |
| Dash | aðeins í neyð, gleymir honum í 40% tilvika | til að forðast | líka í gegnum árásir |
| Blossi · eldstæði | aldrei · aldrei | þegar umkringdur · aðeins í Boss-sal | líka til að rota og sýna Jólaköttinn · þegar það borgar sig |
| Sér óupplýstar verur (augu) | nei | staðsetningu | staðsetningu og stefnu |

- Endurtakanleiki: `random.Random(mix_seed(seed, 97 + 16 · i_skill + i_weapon))` (`solhvorf/core/rng.py`; vísar í `SKILLS` og `WEAPONS`; viðbót ritara, því `mix_seed` tekur tvær tölur), ótengt slembi leiksins; tími talinn í skrefum.
- Festa: 60 s leiktíma án framvindu (damage gefið, nýtt herbergi, herbergi hreinsað, pickup, ný hæð) endar runið sem `stuck` með `stuck_reason`: `vera_utan_herbergis`, `boss_utan_salar`, `engin_leid` (Dijkstra nær hvorki ókláruðu herbergi, sal né stiga), `yfirlag` (sama yfirlag efst í 10 s) eða `botinn` (viðbót ritara: 60 s og flokkarnir). Yfir `max_minutes` leiktíma: `timeout`. Invariants V06 keyra í `collect`-ham á 10 skrefa fresti; `watchdog`-atburðir (V02) og `enemy_returned`-atburðir (öryggisnet V01) eru taldir.
- Rofinn: `main.py` fær eina línu, `if "--play" in argv: return solhvorf.sim.play.main(argv)` (V31 flytur hana með `main` í `solhvorf/__main__.py`), og allir `--play`-rofar búa í `play.py` (viðbót ritara: svo V27, V47 og V49 þurfi ekki `main.py`): `python main.py --play [N] [--runs-per-weapon K] [--skill byrjandi|medal|godur|all] [--weapon <id>|all] [--seed-base 1000] [--biome 1] [--garments none|all] [--veteran] [--jobs J] [--min-wins K] [--play-report] [--play-out SKRÁ] [--no-audio]`. `--runs-per-weapon K` (G1.1): N = K × nW × nS, þ.e. K run á hvert (vopn, færnistig), og N má þá sleppa (sé hvort tveggja gefið ræður K); svo hvert vopn fái jafn mörg run þótt vopnunum fjölgi (16 run með fjórum vopnum, 28 með sjö). Run k: vopn `W[k % nW]`, færnistig `S[(k // nW) % nS]`, seed `seed_base + k // (nW · nS)` (sömu seeds á hvert vopn). `--veteran`: hvert run með `Sim(..., veteran=True)`. Hvert run í eigin ferli (`ProcessPoolExecutor(max_tasks_per_child=1)`; `SDL_VIDEODRIVER` og `SDL_AUDIODRIVER` = `dummy` sett áður en pygame er flutt inn). Sjálfgefið `godur`, `all`, `none`, `jobs = max(1, cpu − 2)`. Skilakóði 1 ef run fékk invariant-brot, `watchdog`, `stuck`, `error`, `debug_calls > 0` eða vopn færri sigra en `--min-wins`.
- JSON-lína á run (`format` 1): `seed, weapon, skill, biome_start, garments, result` (`victory | death | stuck | timeout | error`), `stuck_reason, biome_reached, steps, time_s, bosses {id: {phase_max, defeated, damage}}, hp_lost, kills, sounds {snuff, petrify, boss_phase, crit}, invariants, watchdog, enemy_returned, unknown_overlay, debug_calls, events_sha1, wall_s`. `events_sha1`: sha1 yfir (skref, heiti, gögn) allra atburða á `EventBus`, eins og `tools/v3/trace_hash.py` (afrit V02 af `build/v3/f/`).
- `--play-report`: ein lína á (vopn, færnistig), t.d. „atgeir · godur: 4 run · 3 sigrar · 1 dauði · 0 föst · Bossar felldir 4/4/3 · 3. fasi 4/4/3“. Strengirnir (hjálpartextar rofanna og skýrslulínurnar) fara í `CLI` með `reg.strings("CLI", …)` í `solhvorf/content/packs/v17_sim.py`.

**Skrár.**

<!-- skrar
N solhvorf/sim/__init__.py
N solhvorf/sim/harness.py
N solhvorf/sim/perception.py
N solhvorf/sim/bot.py
N solhvorf/sim/policy.py
N solhvorf/sim/play.py
N solhvorf/content/packs/v17_sim.py
N tests/test_v17_bot.py
B main.py :: --play vísar á solhvorf.sim.play.main
-->

- Nýjar: `solhvorf/sim/__init__.py`, `harness.py`, `perception.py`, `bot.py`, `policy.py`, `play.py`; `solhvorf/content/packs/v17_sim.py`; `tests/test_v17_bot.py`.
- Breyttar (pakkinn á þær í bylgjunni): `main.py` (ein lína).
- Sameiginlegar (breytingu skilað sem kóðabút): engar. `Game.advance_logic` og `threat_shapes()` koma úr V06, sem sker þau aldrei; vanti þau samt skilar V17 `S solhvorf/game.py :: Game.advance_logic` (enginn á `game.py` í bylgju 3 nema V15, sem breytir aðeins `run_benchmark`) og skynjunin les hætturnar sjálf úr `warning` veranna. Kóðabútur V15 í `main.py` (`--audio` með `--benchmark`) fer til samsetningar-`coder` eftir að bylgjan hefur skilað (G1.3, G1.6); V17 setur hann ekki inn sjálfur.

**Próf sem breyta væntu gildi.** Engin. `SmokeBot`, `smoke_tick` og öll smoke-próf (viðauki A.7 í úttekt f) eru ósnert.

**Viðmið.**

- `tests/test_v17_bot.py`: `test_advance_logic_matches_step_frame_with_bot` (botinn í sal Nátttröllsins 3000 skref og á 1. hæð frá upphafi 6000 skref: sama `events_sha1` með og án teikningar) · `test_same_run_same_line_in_two_processes` (sama lína nema `wall_s`) · `test_snapshot_shows_only_what_is_visible` (vera á óséðu tile vantar; óupplýst vera er aðeins augu hjá `medal`, vantar hjá `byrjandi`) · `test_no_debug_calls_and_no_f_keys` (allar `debug_*`/`_debug_*`-aðferðir `RunState` taldar: 0 eftir uppsetningu; enginn F-takki né Tab; `config.DEBUG is False`) · `test_each_weapon_clears_real_fight_room` (hvert vopn, `godur`, fyrsta bardagaherbergi 1. hæðar, seed 1000: hreinsað á 60 s með mest 3 líf töpuð) · `test_dodges_draugur_in_real_room` (`godur` gegn einum Draugi í 20 s: mest 1 líf) · `test_escaped_creature_is_flagged` (Skotta látin lenda utan herbergis: `enemy_returned + watchdog ≥ 1`, því öryggisnet V01 flytur hana inn eftir 1500 ms og sendir `enemy_returned` áður en varðhundurinn nær 20 s; skilakóði 1 (invariant I17 V06); með netið og varðhundinn óvirka: `stuck`/`vera_utan_herbergis`) · `test_bosses_all_phases_by_damage` (`slow`; `godur`, allar flíkur, `start="hall"` á hæð 1, 2 og 3: hver Boss nær 3. fasa og fellur á 5 mín. leiktíma).
- Hlið frá bylgju 3: `python main.py --play --runs-per-weapon 4 --skill godur --weapon all --garments all --min-wins 1 --play-report` (G1.1) skilar 0: minnst einn sigur á vopn, 0 föst, 0 brot, 0 `watchdog`, 0 `error`; `snuff`, `petrify` og `boss_phase` > 0 samanlagt. Frá bylgju 5 er sama skipun líka keyrð með `--veteran`, og krafan á við báðar (G1.5). Falli AÐEINS `--min-wins` er keyrt einu sinni enn með `--seed-base 1100`; falli það aftur er það skráð sem mæling í `PROGRESS.md`, ekki fall pakkans né revert. Hliðið fellur á föstum runum, invariant-brotum, `watchdog` og `error` (G2.32).
- `test_runs_per_weapon_and_veteran` (`--runs-per-weapon 2` með tvö vopn og eitt færnistig gefur 4 run, 2 á hvert vopn með sömu seeds; `Sim(veteran=True)` byrjar með `stats.runs_started == 1` og einni færslu í `run_history`).
- Hraði: `--play 1 --weapon atgeir` (seed 1000) undir 40 s á þróunarvélinni; botinn bætir mest 0,15 ms á skref ofan á hermunina (0,23 ms) (viðbót ritara).
- `--smoke 1800` og `--smoke 30000 --smoke-report` gefa sömu línur og fyrir pakkann.

**Ekki hluti af pakkanum.** Breytingar á `--smoke`; mælingar, markgildi, kaup í baðstofu og `--fresh` með `--play` (V27); endurspilun (V44); breyting á nokkurri tölu leiksins (S7).

**Skorið fyrst innan pakkans.** (1) Yfirlög, atburðir og stafir: botinn velur fyrsta kost; (2) færnistigið `byrjandi`; (3) Galdrastafur og Sax. Ekki skorið: að hver Boss falli af damage botsins í öllum fösum í hliðinu, og flokkun festu.

## 6.4 · Bylgja 4 · Skjáirnir og ástæðan til að spila aftur (`v3-alpha`)

### V18 · Villur drepa ekki hljóðlaust: villuskrá, gluggi, björgun

**Bylgja 4 · stærð M · úr: G5 · þarf á undan: V02, V03, V08**

**Markmið.** Þegar villa kemur upp í leik leikmannsins lokast glugginn ekki orðalaust: leikmaðurinn fær glugga sem segir hvað gerðist og hvar skýrslan er, silfur runsins er lagt inn og vistað, og sjónræn viðbót sem bilar slekkur á sér í stað þess að fella bardagann. Í dag tapast silfrið og ekkert er skráð (mælt: 50 silfur í runi → 0 á diski, run-saga tóm, `build/v3/g/errors_probe.txt`). Þjónar „aldrei frumgerð út af villum“ og er forsenda þess að `.exe` án console (V31) sé dreifanleg.

**Hvað verður til.**

1. `solhvorf/core/crash.py`:
   - `install_logging(game)`: logger `"solhvorf"`, stig INFO, `propagate = False`, `RotatingFileHandler(paths.log_dir() / "solhvorf.log", maxBytes=262144, backupCount=3, encoding="utf-8")`. Haus, ein lína hver: útgáfa (`config.VERSION`), Python (`platform.python_version()`), pygame (`pygame.version.ver`), SDL (`pygame.get_sdl_version()`), kerfi (`platform.platform()`), skjár (`pygame.display.get_desktop_sizes()`), slóð vistunar (`game.saves.path`), hljóð (virkt eða óvirkt og `audio.disabled_reason`). Vistunarvillur V08 (`"solhvorf.save"`) lenda þar sjálfkrafa. `faulthandler.enable()` í `log_dir()/faults.txt` (viðbót ritara: hrun í SDL er annars líka hljóðlaust). Kallað AÐEINS úr `Game.play()` og aðeins ef `not game.headless`; headless skrifar engan log (villuskýrsla `handle_crash` er skrifuð hvort sem er, svo prófin nái til hennar). Mistakist að búa til möppuna: enginn handler, leikurinn heldur áfram.
   - `report_text(game, exc) -> str` (hreint fall): kaflar í þessari röð: Traceback, Útgáfa, Python, pygame, SDL, Kerfi, Seed, Hæð (`ctx.biome_index`), Staflinn (heiti klasa), Síðustu atburðir (mest 64, `heiti: lykill, lykill`), Viðbætur (virkar og óvirkar), Stillingar (`game.settings`). `os.path.expanduser("~")` er skipt út fyrir `~` alls staðar (viðbót ritara: skýrslan er gerð til að senda áfram). Með `game=None`: aðeins Traceback, útgáfur og kerfi.
   - `handle_crash(game, exc) -> int`: (1) skrifar `crash-<ÁÁÁÁMMDD-HHMMSS>.txt` (UTF-8) í `log_dir()` og heldur 10 nýjustu `crash-*.txt`; (2) `game.close(full_silver=True)` í `try` (runið endar `abandoned` með ÓSKERTU silfri, því villan er leiksins, og er vistað); (3) `pygame.display.message_box(config.TITLE, texti, message_type="error")` í `try`; (4) færsla í log; skilar 1.
2. Textar gluggans, `reg.strings("CRASH", …)` í `solhvorf/content/packs/v18_villur.py`:

| Lykill | Texti |
|---|---|
| `saved` | Villa kom upp og leiknum var lokað. Silfrið þitt var vistað.\nVilluskýrsla: {path} (G5, orðrétt) |
| `not_saved` | Villa kom upp og leiknum var lokað. Ekki tókst að vista silfrið.\nVilluskýrsla: {path} (viðbót ritara) |
| `startup` | Villa kom upp við ræsingu leiksins.\nVilluskýrsla: {path} (viðbót ritara) |
| `no_report` | Ekki tókst að skrifa villuskýrslu. (kemur í stað `{path}`; viðbót ritara) |

   Og í `TOAST`: `addon_off_visual_title` „Sjónræn viðbót óvirk“ (G5), `addon_off_title` „Viðbót óvirk“ (viðbót ritara), `_body` beggja `{name}`.
3. `Game` (`game.py`): lykkja leikmannsins (`game.py:205–209`) verður `Game.play(max_frames=None)`: setur `BootState` aðeins ef staflinn er tómur, kallar `install_logging(self)` (ekki headless), setur `self.addon_guard = True` og keyrir lykkjuna í `try/except Exception as exc: return crash.handle_crash(self, exc)`; eðlileg lok: `close()` og 0. `Game.run(smoke_steps=None)` kallar á `play()`; smoke-leiðin er ÓBREYTT (traceback á stderr, 1). `self.addon_guard = False` í `__init__`. `Game.close(full_silver=False)` sendir rofann í `end_on_close`. Umhverfisbreytan `SOLHVORF_CRASH_TEST=<s>`, lesin aðeins í `play()`, kastar `RuntimeError("prófun á villuglugga")` eftir s sekúndur (viðbót ritara: svo notandinn geti séð gluggann í `.exe`).
4. `main.py`: í upphafi `sys.stdout` og `sys.stderr` `reconfigure(errors="replace")` þar sem þau eru til (íslenskir stafir í `--smoke-report` fella annars keyrslu með aðra kóðasíðu, t.d. cp1250, þegar úttaki er beint í skrá); villa við að búa til `Game` í glugga → `crash.handle_crash(None, exc)` og 1. Takist ekki að flytja inn `crash` fer traceback á stderr eins og nú. `--smoke`, `--scenes` og `--benchmark` óbreytt.
5. `addons/__init__.py`: `AddonHost(run, classes=None, guard=None)`; `None` → `run.game.addon_guard` (ósatt ef enginn `game`). `guard=False`: krókarnir nákvæmlega eins og nú. `guard=True`: hvert kall í `try`; kast → viðbótin tekin úr ÖLLUM krókum það sem eftir er runs, nafnið í `self.disabled`, ein færsla `logging.getLogger("solhvorf.addons").exception(...)`, og `run.game.notify("addon_off_visual" | "addon_off", name=…)`: „sjónræn“ ef viðbótin yfirskrifar aðeins `add_lights`, `bake_floor`, `draw_floor`, `draw_over`, `draw_emissive`, `draw_screen` (viðbót ritara: `staves`, `boli`, `events` og `galdravedur` hafa áhrif á spilun). `modify_stat` sem kastar skilar gildinu óbreyttu. Lína 9 í docstring uppfærð.
6. `core/events.py`: `EventBus.recent = deque(maxlen=64)`; `emit()` bætir við `(event, tuple(sorted(data)))`: heiti og lyklar, engin gildi. Röð og afhending óbreytt.
7. `states/run.py` (kóðabútur): `abandon(self, full_silver=False)`: silfur `ctx.silver` ef `full_silver`, annars `int(ctx.silver * SILVER["kept_on_death"])` eins og nú (`run.py:1369`; gildið er 1,0 í dag, `config.py:341`, en loforðið í glugganum á ekki að hanga á því); `end_on_close(self, full_silver=False)` sendir rofann áfram. Dauðagreinin (`kept_silver`) óbreytt.
8. `audio/audio.py` (kóðabútur): `AudioManager.disabled_reason`: `None`, `"format"` (`audio.py:106`) eða `repr(exc)` (`:111`, `:121`); `_disable(reason=None)`.
9. `world/watchdog.py` (V02): línan um hvert inngrip fer í `paths.log_dir()/watchdog.log` í stað `<rót verkefnis>/logs/watchdog.log` (V02 boðaði þennan flutning); áfram aðeins í glugga.

**Skrár.**

<!-- skrar
N solhvorf/core/crash.py
N solhvorf/content/packs/v18_villur.py
N tests/test_v18_villur.py
B solhvorf/game.py
B main.py
B solhvorf/addons/__init__.py
B solhvorf/core/events.py
B solhvorf/world/watchdog.py
S solhvorf/states/run.py :: abandon og end_on_close fá full_silver=False
S solhvorf/audio/audio.py :: AudioManager.disabled_reason og _disable(reason=None)
-->

- Nýjar: `solhvorf/core/crash.py`, `solhvorf/content/packs/v18_villur.py`, `tests/test_v18_villur.py`.
- Breyttar (pakkinn á þær í bylgjunni): `solhvorf/game.py`, `main.py`, `solhvorf/addons/__init__.py`, `solhvorf/core/events.py`, `solhvorf/world/watchdog.py` (ein lína; ekki í eigendatöflu bylgju 4).
- Sameiginlegar (breytingu skilað sem kóðabút): `solhvorf/states/run.py` (V20 á hana í bylgju 4; G2.36), `solhvorf/audio/audio.py` (V22). Báðir bútarnir fara til samsetningar-`coder` eftir að bylgjan hefur skilað (G1.3).
- Kóðabútar annarra í skrár V18 fara líka til samsetningar (G1.3, G2.31): V19 í `game.py` (`apply_settings` beitir `flash` og viðvörunarstíl; `Game.reset_save()`), V21 í `game.py` (`Game(gating=None)`, `UnlockManager`, `content.attach(self)`, ein lína í `smoke_report_lines`) og `main.py` (`--fresh`). Röðin í `Game.__init__` (`game.py:107–115`) verður: `StatsTracker` → `AchievementManager` → `UnlockManager` (V21) → `content.attach(self)` (V21) → `subscribe("run_ended", self._save_on_event)`, svo allt sé komið inn þegar vistað er.

**Próf sem breyta væntu gildi.** Engin. `tests/test_p01_addons.py::test_addon_errors_propagate` stendur óbreytt (leikur prófsins hefur `addon_guard = False`, svo `guard` er ósatt). Smoke-prófin standa, því smoke-leiðin breytist ekki.

**Viðmið.**

- `tests/test_v18_villur.py` (allt með `SOLHVORF_HOME` í `tmp_path` og `message_box` skipt út með `monkeypatch`): `test_crash_saves_full_silver_and_writes_report` (run með 50 silfur, `SILVER["kept_on_death"]` = 0,5, `RunState.update` kastar `RuntimeError("prófvilla")`, `game.play(max_frames=10)` skilar 1; einn `crash-*.txt` með „prófvilla“ og seed; á diski `meta.silver == 50` og `run_history[0]["result"] == "abandoned"`; gluggi einu sinni, titill „SÓLHVÖRF“, `message_type="error"`, texti með slóð skýrslunnar); `test_crash_report_sections_and_home_hidden`; `test_crash_keeps_ten_newest` (12 hrun → 10 skrár, tvær elstu farnar); `test_crash_close_fails_message` („Ekki tókst að vista silfrið“); `test_startup_crash_without_game` (`main.main([])` með `Game.__init__` sem kastar → 1, gluggi, skýrsla); `test_smoke_error_still_returns_1` (`main.main(["--smoke", "30"])` → 1, traceback á stderr, enginn gluggi, engin skrá); `test_addon_guard_disables_broken_addon` (`draw_over` kastar, 60 rammar án exception, viðbótin horfin úr öllum krókum, ein log-færsla, toast „Sjónræn viðbót óvirk“); `test_addon_guard_gameplay_hook_toast` (`update` kastar → „Viðbót óvirk“); `test_addon_guard_off_by_default`; `test_eventbus_recent_64` (100 atburðir → 64, engin gildi geymd); `test_headless_writes_no_log` (`--smoke`-keyrsla skilur `SOLHVORF_HOME` eftir tóma); `test_install_logging_header`; `test_stream_reconfigure_tolerates_none`.
- `--smoke 30000 --smoke-report --invariants` gefur sömu línur og fyrir pakkann; benchmark innan 0,2 ms frá fyrra gildi (hringur atburða).
- Þarf mannlega prófun: `SOLHVORF_CRASH_TEST=20` í glugga og í `.exe` eftir V31: glugginn birtist, skýrslan er í `%APPDATA%\Solhvorf\logs`, silfrið er á sínum stað eftir endurræsingu.

**Ekki hluti af pakkanum.** Villa við innflutning `solhvorf` sjálfs (áður en `crash` er til taks, t.d. biluð eining í `content/packs/` eða eining sem vantar í `.exe`): aðeins traceback; `--selfcheck` í smíðahliði V31 grípur það. Vörn fyrir aðra hluti en viðbætur (state-skjáir, verur). Sending skýrslna (ekkert net). Vistun í miðju runi (S13). Að sýna log-möppuna í leiknum (V48, „Um leikinn“).

**Skorið fyrst innan pakkans.** `faulthandler`, `disabled_reason`, `SOLHVORF_CRASH_TEST`, útskipting heimamöppu og hreinsun umfram 10 skrár. Aldrei skorið: villuskýrslan, glugginn, óskert silfur vistað, `guard` á viðbótum og óbreytt smoke-leið.

### V19 · Valmyndir og stillingar

**Bylgja 4 · stærð M · úr: E4, B10, E5 (liðir 5–6) · þarf á undan: V08, V09, V10, V13**

**Markmið.** Valmyndirnar virka eins og í fullbúnum leik: mús ein kemst inn og út úr öllum listaskjám, örvatakkar virka alls staðar, Stillingar fá flipa með nýjum stillingum (leiðsögn, gluggi, aðgengi) og leiðarvísi yfir spjöldin sem hafa birst, og hægt er að eyða vistun í leiknum. Þjónar „aldrei frumgerð“.

**Hvað verður til.**

- **Örvatakkar (G2.6).** `core/input.py`: `EXTRA_BINDINGS = {"move_up": ["up"], "move_down": ["down"], "move_left": ["left"], "move_right": ["right"]}`, bætt aftan við bindingarnar úr `KEYS` í `InputManager.__init__` (`core/input.py:32`), á eftir þeim; `KEYS` sjálft og `KEYS[...][0]` óbreytt, svo `--smoke` og V17 nota áfram W/A/S/D (`reg.config` bætir aðeins við nýjum lyklum, svo efnisskráin getur ekki lengt lista sem er til). Virka í öllum valmyndum og í leiknum.
- **Til baka með mús á listaskjánum sex** (Stillingar, Achievements, Tölfræði, Amma, Vopnakistan, Huldukonan): hægri smellur (`pressed("secondary")`) jafngildir Esc, og hnappurinn „Loka“ (`widgets.CloseButton`, 96 × 32 í `layout.LIST_CLOSE = (944, 108, 96, 32)`, utan listarammans 240–1040 × 150–564) lokar. Pása, rúnaval, atburðir og Rauðskinna halda Esc einu (frávik frá E4: `SmokeBot` ýtir á RMB í 4% skrefa, svo RMB þar breytti atburðarás `--smoke`). Á Huldukonunni og spjöldum Ömmu og Vopnakistu, sem `--smoke` nær líka, BREYTA hægri smellur og „Loka“ atburðarás `--smoke`: botinn smellir á hnappa 1 og 3 hvar sem músin er, óháð yfirlagi (`smoke.py:108–114`, `MOUSE_BUTTONS = (1, 3)`). Það er tekið gilt (G2.23): endurtakanleika- og 20 000 skrefa þekjuprófin eru keyrð í hliðinu og breytingin skráð. Neðsta lína skjánna sex: „[Esc] loka“ → „[Esc] eða hægri smellur: loka“ (`strings.py:216, 225, 360, 366, 424, 465`).
- **Músarhjól.** `InputManager.wheel` (summa `MOUSEWHEEL.y` í ramma, núllstillt í `begin_frame`); ein lína per hak í Tölfræði og Leiðarvísi.
- **Flipar í Stillingum.** Flipastika `layout.SETTINGS_TABS = (240, 114, 696, 30)` (viðbót ritara: E4 gaf 800 px breidd, sem skarast við „Loka“); fliparnir „Almennt“ · „Leikur“ · „Aðgengi“ · „Leiðarvísir“ (V40 bætir „Stýring“ við aftast). Q/E (nýjar aðgerðir `tab_prev = ["q"]`, `tab_next = ["e"]` í `KEYS` um efnisskrána) eða smellur skiptir. `SettingsState.tab` er virki flipinn og `SettingsState.rows` línur hans; „Almennt“ er línurnar níu sem eru til, í sömu röð, á sömu hnitum (`row_rect(i)`), og nýju fliparnir nota sömu `row_rect`. Opnaðar úr pásu: `SettingsState(game, context="pause")`.
- **Nýju stillingarnar sjö** (skráðar með `reg.save_default(("settings", "<lykill>"), gildi)` í `solhvorf/content/packs/v19_menus.py`; G3.42):

| Flipi | Heiti í línu | Lykill | Tegund | Sjálfgildi | Hvað hún gerir |
|---|---|---|---|---|---|
| Leikur | Ábendingar | `hints` | rofi | `True` | Af: engar takkaábendingar og engin regluspjöld nema ★ (V10 les) |
| Leikur | Pása þegar glugginn missir fókus | `auto_pause` | rofi | `True` | Alt+Tab í runi opnar pásu (V09 les) |
| Leikur | Miðunarkross | `crosshair` | rofi | `True` | kross í runi og baðstofu, annars ör (V09 les) |
| Leikur | Þagna utan glugga | `mute_unfocused` | rofi | `True` | hljóðið pásast við fókusmissi (V09 les; B10) |
| Aðgengi | Skjáleiftur | `flash` | sleði 0–100% | `1.0` | margfaldar alpha í `PostFX.flash` (Blossi, fasaskipti Boss, högg) og hvítu bylgjunni við dauða Boss (`addons/boss_frame.py:449–482`); 0% slekkur |
| Aðgengi | Skýrari viðvaranir | `clear_warnings` | rofi | `False` | útlína viðvarana 2 px í stað 1 px (`TELEGRAPH_LINE_PX`) með hvítri 1 px innri línu, kjarni 50% í stað 35% (`TELEGRAPH_CORE_DIM`); áfram rautt |
| Aðgengi | Viðvaranir blikka | `telegraph_blink` | rofi | `True` | Af: viðvaranir stöðugar (ekkert 8 Hz blikk, `TIMING["telegraph_blink_hz"]`) |

- Neðst á „Leikur“, aðeins þegar opnað úr aðalvalmynd: hnappurinn „Eyða vistun“ → spjald „Eyða allri vistun?“ / „Silfur, flíkur, vopn, achievements og tölfræði hverfa. Þetta verður ekki tekið til baka.“ / „Haltu Enter í 2 sekúndur til að eyða · [Esc] hætta við“. Enter (eða vinstri músarhnappur á hnappinum, viðbót ritara) haldið 2000 ms fyllir stiku; sleppt fyrr: ekkert. Svo `game.reset_save()` (stillingarnar haldast) og aðalvalmyndin opnuð upp á nýtt (`stack.clear()` + `MainMenuState`).
- **Leiðarvísir:** spjöldin sem hafa birst (V10: `g:<id>` í `meta.hints_seen`, í röð fyrstu birtingar; textinn úr `guide.card_text`, svo spjöld vera síðari pakka komi með): mynd ×2, titill 22 px og lína 16 px í hverri línu (46 px); W/S og hjól skruna. Tómur: „Hér safnast spjöldin sem þú hefur séð.“ (viðbót ritara).
- **Forskoðun:** `_pv_flash` (skjár sem blikkar eftir sleðanum), `_pv_clear_warnings` og `_pv_telegraph_blink` (rauður hringur í báðum stílum); hinar nýju línurnar sýna tómt spjald (`getattr` með sjálfgildi).
- **Línur síðari pakka:** `settings.py` les líka `config.SETTINGS_ROWS_EXTRA` ({lykill: {"tab", "kind", "label"}}, skráð með `reg.config`), svo pakki bæti við línu án þess að snerta `settings.py` (viðbót ritara; V45 skráir `mono` þannig).
- **B10:** sleðinn Hljóðbrellur spilar `hit` í stað `ui_move`; sleðinn Tónlist spilar `sting_run` ef það id er til í `audio.sounds` (kemur með V30) og engin tónlist er í gangi, annars `ui_move` (viðbót ritara: `sting_run` er ekki til í bylgju 4). `mono` (B10) fer í V45, því hann þarf steríó úr B8.
- **Beiting stillinga** (kóðabútur í `Game.apply_settings`, skrá V18; samsetning): `self.fx.flash_scale = float(settings["flash"])`; `collision.set_telegraph_style(clear=…, blink=…)`. `PostFX.flash` margfaldar alpha með `flash_scale`; `boss_frame` les sama gildi.
- **Textar (E5, liðir 5–6)**, orðrétt í `strings.py`: Hagall „Dash skilur eftir haglél þar sem þú stóðst: 12 damage á alla sem eru alveg við.“; Íss „Melee-högg hægja á óvinum um 30% í eina og hálfa sekúndu.“; Ægishjálmur „Eftir Blossa flýja óvinir í kring í þrjár sekúndur og Blossi er fyrr tilbúinn aftur.“; Dansari (`strings.py:407`) „Dash-aðu í gegnum 100 árásir án þess að meiðast (samtals).“; `iframe_dodges` (`strings.py:443`) „Árásir sem þú Dash-aðir í gegnum“. Rúnalisti pásunnar brýtur áhrifin í tvær 16 px línur í stað „…“ (`pause.py:285`); `fit_text` stendur (próf kallar á það).

**Skrár.**

<!-- skrar
N solhvorf/content/packs/v19_menus.py
N solhvorf/scenes/v19_menus.py
N tests/test_v19_menus.py
B solhvorf/states/settings.py
B solhvorf/states/stats.py
B solhvorf/states/pause.py
B solhvorf/states/merchant.py
B solhvorf/ui/widgets.py
B solhvorf/core/input.py
B solhvorf/render/fx.py
B solhvorf/addons/boss_frame.py
B solhvorf/strings.py
S solhvorf/states/achievements.py :: Loka-hnappur og hægri smellur loka (V21 á skrána)
S solhvorf/states/hub.py :: Loka-hnappur og hægri smellur á spjöldum Ömmu og Vopnakistu (V21 á skrána)
S solhvorf/ui/layout.py :: SETTINGS_TABS og LIST_CLOSE (V20 á skrána)
S solhvorf/game.py :: apply_settings beitir flash og viðvörunarstíl; Game.reset_save() (V18 á skrána)
S solhvorf/combat/collision.py :: set_telegraph_style(clear, blink) og stíll viðvarana (enginn eigandi í bylgju 4; samsetning)
T tests/expected_counts.py :: settings_defaults 9 lyklar -> 16 lyklar
-->

- Nýjar: `solhvorf/content/packs/v19_menus.py` (sjálfgildin sjö, heiti lína og flipa, textar eyðingar og leiðarvísis, `KEYS`-viðbætur), `solhvorf/scenes/v19_menus.py`, `tests/test_v19_menus.py`.
- Breyttar (pakkinn á þær í bylgjunni): `states/settings.py`, `states/stats.py`, `states/pause.py`, `states/merchant.py`, `ui/widgets.py` (`CloseButton`, `TabBar`, `HoldButton`), `core/input.py` (`wheel`), `render/fx.py` (`flash_scale`), `addons/boss_frame.py` (ein lína), `strings.py` (aðeins textarnir að ofan), `core/input.py` (`wheel` og `EXTRA_BINDINGS`). Kóðabútar V22 í `states/pause.py` og `states/merchant.py` og V20 í `states/pause.py` fara til samsetningar-`coder` eftir að bylgjan hefur skilað (G1.3); V19 setur þá ekki inn sjálfur.
- Sameiginlegar (breytingu skilað sem kóðabút, allar settar inn af samsetningunni, G1.3): `states/achievements.py`, `states/hub.py` (V21), `ui/layout.py` (V20), `game.py` (V18), `combat/collision.py` (enginn eigandi í bylgju 4: `TELEGRAPH_LINE_PX` og `TELEGRAPH_CORE_DIM` lesin úr einingarbreytu sem `set_telegraph_style` setur, blikkið slökkt með `blink=False`). `reset_save()`: hver efsti lykill nema `settings` og `version` hreinsaður Á STAÐNUM úr `default_save()` (dict `.clear()` + `.update()`, listi `[:]`), svo `MetaProgression`, `StatsTracker` og `AchievementManager` haldi tilvísunum sínum; svo vistað.

**Próf sem breyta væntu gildi.** `tests/test_save.py::test_default_save_matches_section_25`: `d["settings"]` fer úr 9 lyklum í 16 (níu gömlu með sömu gildum og `hints`, `auto_pause`, `crosshair`, `mute_unfocused` `True`, `flash` `1.0`, `clear_warnings` `False`, `telegraph_blink` `True`); lykillinn í talnaskránni er `settings_defaults` (dict, V05). Lykillinn `settings` (9) og `settings_rows` (`M84_KEYS`) standa, því `test_m8_4_nine_rows_in_order_with_saved_values` og `tests/test_p25_screens.py::test_settings_rows_unchanged_and_preview_reacts` lesa línur fyrsta flipans. `tools/teacher_doc/facts.py:815` (`n.settings`) gefur 16 við næstu smíði skjalsins.

**Viðmið.**

- `tests/test_v19_menus.py`: `test_list_screens_close_with_mouse_only[6 skjáir]` (smellur á „Loka“ og hægri smellur; staflinn eins og áður en skjárinn opnaðist); `test_menus_with_arrows_only` (aðalvalmynd, pása, Stillingar, lokaskjáir); `test_arrows_are_extra_bindings` (`KEYS` óbreytt; örvar virkja `move_*` í `InputManager`); `test_tabs_q_e_and_click` (`rows` „Almennt“ = níu gömlu, „Leikur“ fjórar + eyðing úr aðalvalmynd, engin eyðing úr pásu); `test_flash_zero_draws_nothing` og `test_flash_half_alpha`; `test_clear_and_steady_telegraphs` (2 px útlína og hvít innri lína; `telegraph_blink` `False` → sama mynd á t og t + 1/16 s); `test_old_save_gets_new_defaults`; `test_reset_hold_2000_ms` (silfur, flíkur, vopn, achievements, tölfræði og run-saga að sjálfgildi, `settings` óbreytt; sleppt við 1900 ms → ekkert; Esc hættir við); `test_wheel_scrolls_stats`; `test_slider_sounds` (gerviaudio: `hit`; `ui_move` án `sting_run`); `test_rune_texts_without_dev_units` (engin „ms“, „px“, „i-frames“ í textunum fimm); `test_pause_rune_effects_two_lines_no_ellipsis` (allar 18).
- Standa óbreytt (keyra): `tests/test_state_m8.py::test_m8_4_*`, `tests/test_state_m9.py::test_m93_list_overlays_dim_main_menu`, `tests/test_p15_screens.py` (þ.m.t. `::test_all_18_merchant_and_pause_texts_fit`), `tests/test_p25_screens.py`, `tests/test_runes.py:765` (Týr), endurtakanleika- og 20 000 skrefa þekjupróf `--smoke` (örvar og hjól snerta ekki botinn; RMB og „Loka“ á Huldukonu og spjöldum baðstofunnar breyta atburðarásinni, sem prófin þola því hún er endurtakanleg, G2.23).
- `--smoke 30000 --smoke-report --invariants` og `--smoke 30000 --fresh` skila 0. Senur: `settings_tab_leikur`, `settings_tab_adgengi`, `settings_tab_leidarvisir`, `settings_reset_confirm`, `stats_close`; `settings` (fyrsti flipi) breytist aðeins um flipastikuna og „Loka“.
- Þarf mannlega prófun: eru 2 px viðvaranir greinilegri fyrir litblinda; líður Skjáleiftur 0% eðlilega; skilst eyðingin.

**Ekki hluti af pakkanum.** Flipinn „Stýring“, endurkortlagning og stýripinni (V40); tungumál (S14; enska er ekki með í v3); textastærð (E4 liður 6); `mono` (V45 skráir lykil og línu um `SETTINGS_ROWS_EXTRA`; `settings_defaults` 16 → 17 þar); `RESIZABLE` og sjálfvirk pása sjálf (V09); útgáfunúmer og „Um leikinn“ (V48); hnapparnir fimm í aðalvalmynd og fjórir í pásu (óbreyttir); staðfesting í pásu (V20).

**Skorið fyrst innan pakkans.** Forskoðun nýju línanna; textarnir úr E5 (liðir 5–6); hægri smellur („Loka“ dugar fyrir mús); `mute_unfocused`; „Viðvaranir blikka“. Aldrei skorið: „Loka“ á skjánum sex, örvatakkar, fliparnir, `hints`, `auto_pause`, `flash`, eyðing vistunar.

### V20 · Lokaskjár sem kennir og selur næsta run

**Bylgja 4 · stærð M · úr: D1, E3 (liðir 1–6) · þarf á undan: V02, V03, V10, V13**

**Markmið.** Hver dauði endar á skýringu og ástæðu til að fara strax aftur: dauðaskjárinn sýnir hvað drap Sunnu og ráð gegn því, hvað er næst (kaup hjá Ömmu, næsta afrek) og hvað var nýtt í runinu, og einn takki byrjar nýtt run. Inntak lekur ekki lengur: sá sem hamrar á Bil sér dauðaskjáinn og velur ekki rún óséða. Þjónar „vilja annað run strax“.

**Hvað verður til.**

Á Game over og sigurskjá (`VictoryState` erfir `GameOverState`); titill, orsakarlína, línurnar fimm og silfrið óbreytt.

- **„Aftur út í nóttina“ og R.** Þriðji hnappur aftast: `layout.GAME_OVER["btn_hub"] = (270, 620, 220, 52)`, `["btn_menu"] = (530, 620, 220, 52)`, `["btn_again"] = (790, 620, 220, 52)` (voru 400 og 660, `layout.py:141–142`). Fókus byrjar á „Í baðstofuna“. `KEYS["again"] = ["r"]` (efnisskráin). Hnappurinn og R kalla á `game.start_run()`: nýtt seed, vistaða vopnið, engin baðstofa. R virkar frá fyrsta ramma.
- **Mynd af banamanni.** Sprite `killed_by` vinstra megin við orsakarlínuna (640, 214), ef nafnið er í `SPRITES` eða `EXTRA_SPRITES`; annars engin mynd. Myndin rúmast í 48 × 48 px reit: kvarði = `48 // max(w, h)` (verur 16 px ×3, Bossar 48 px ×1), miðjuð lóðrétt á orsakarlínuna, hægri brún 12 px vinstra megin við texta línunnar, svo hún fari hvorki yfir titilinn (y 150) né töfluna (y 250) (G2.30). Línan og staður hennar óbreytt.
- **Spjaldið „RÁÐ ÖMMU“** (aðeins Game over): (960, 250, 280, 250), samhverft spjaldinu „NÆST“ (viðbót ritara: D1 setti ráðið í „NÆST“, E3 í reitinn `ach`; hvort tveggja kemst ekki fyrir). Ein lína, brotin í 18 px línur. Fyrsta skilyrði sem á við (E3, orðrétt; forskeytið „Ráð: “ víkur fyrir fyrirsögninni):

| Röð | Skilyrði | Texti |
|---|---|---|
| 1 | `killed_by == "skuggabaldur"` | Skuggabaldur verður ekki drepinn. Hann hverfur um leið og lampinn fær lýsi. |
| 2 | `summary["oil"] == 0` | Lampinn var tómur. Í myrkri eru óvinir fljótari og þú sérð ekki höggin koma. |
| 3 | `summary["killer_lit"] is False` | {nafn} var utan ljóssins. Kveiktu á eldstæði eða notaðu Blossa áður en þú berst. |
| 4 | vera eða Boss | `guide.card_text("e:<id>")["line"]` eða `card_text("b:<id>")["line"]` (V10; nær líka yfir verur og Bossa sem pakkar skrá með `card=`, G1.14) |
| 4 | `lava` | Glóandi sprungur brenna þann sem stendur á þeim. Gakktu yfir, ekki eftir þeim. |
| 4 | `dropasteinn` | Rauði hringurinn sýnir hvar steinninn lendir. Haltu þér á hreyfingu. |
| 4 | `glodagos` | Gígarnir gjósa til skiptis. Rauður hringur kemur alltaf á undan. |
| – | ekkert á við (óþekkt id) | spjaldið ekki teiknað |

- **Spjaldið „NÆST“** (40, 250, 280, 250): mest þrjár línur úr hreinu falli `meta/next_goals.py::next_goals(save_data) -> list[(texti, litur)]`: (a) „Þú hefur efni á: {nafn} ({verð})“ í `UI["ok"]` fyrir ódýrustu kaupin sem silfrið dugar fyrir (næsta level flíkur eða vopn í Vopnakistu, verð úr `GARMENTS`/`WEAPONS`), annars „Vantar {n} silfur í {nafn}“ fyrir ódýrustu næstu kaup; (b) ólæsta afrekið sem er hlutfallslega næst marki: „{nafn} {n} / {N}“, og „: opnar {efni}“ á eftir ef V21 skilar `unlock_of(aid)` (sjálfgildi: ekkert); (c) `register_goal(fn)` svo síðari pakkar (V26: næsta Skammdegi) bæti við línu; tómt í V20. `affordable(save_data) -> bool` fylgir. Ekkert keypt eftir og öll afrek komin: tómur listi, spjaldið ekki teiknað.
- **„Nýtt“ í reitnum `ach` (640, 580)**, 18 px: „Nýtt: “ og mest þrjú atriði með „ · “ á milli, í þessari röð: opnanir runsins (`game.unlocks.last_announced` undir fyrirsögninni „Nýtt í næsta runi“, kóðabútur V21; án V21 ekkert), afrek sem opnuðust („{nafn} opnað“), ný met („Lengst náð: {n}. hæð“, „Besti tími {mm:ss}“), annars afrekið sem færðist mest („Dansari 63 → 71 / 100“). Ekkert: reiturinn tómur.
- **Gögn runsins** (`RunState.summary()`, `run.py:1419`): nýir lyklar `oil` (lýsi við dauða), `killer_lit` (`source.lit` banamanns, `None` fyrir hættur), `hits` (síðustu 5 `player_hit`: `source_id`, `amount`, lýsi þá), `ach_start` ({id: (unlocked, progress)} við upphaf runs) og `best_start` (`highest_biome`, `best_time_s` við upphaf). Lokaskjárinn þolir að þá vanti (próf búa til `summary` sjálf).
- **Varnartími.** Game over og sigur: Bil (`dash`) og vinstri smellur gera ekkert fyrstu 1500 ms (staðbundinn inntaksproxy sem svarar `pressed("confirm")` neitandi ef `pressed("dash")` er satt, og `pressed("primary")` neitandi); Enter, W/S, A/D og R virka frá fyrsta ramma. Rúnaval eftir Boss: `open_rune_choice` sendir `source` áfram (`run.py:841`) og `RuneChoiceState.enter(source="rune_stone")`; við `source == "boss"` gera Bil og vinstri smellur ekkert fyrstu 500 ms og fókusramminn kviknar fyrst þá; Enter, 1/2/3 og A/D virka frá fyrsta ramma.
- **Staðfesting í pásu** (`solhvorf/states/confirm.py`, `ConfirmState(title, body, yes, no, on_yes)`, yfirlag): „Hætta í runi“ og „Aðalvalmynd“ spyrja ef `run.ctx.time_s ≥ 30` eða `run.ctx.rooms_cleared ≥ 1` (ekki eftir hæð: `test_pause_to_menu_and_stairs_start_fade` hættir á 2. hæð). Titill „Hætta í runi?“, texti „Silfrið sem þú hefur safnað ({n}) leggst inn. Runið byrjar ekki aftur þar sem frá var horfið.“ (n = `int(ctx.silver × SILVER["kept_on_death"])`, sama og `abandon` leggur inn), hnappar „Nei, halda áfram“ (í fókus) og „Já, hætta“. Esc og hægri smellur = Nei. Kallið í `pause.py:136–147` er kóðabútur í skrá V19 (samsetning).
- **Glóð Ömmu** (D1 liður 5, kóðabútur í skrá V21; samsetning): Amma glóir bjartar (`GLOW_COLORS["amma"]`, `hub.py:139`, ×1,5; viðbót ritara) í baðstofunni þegar `affordable(save_data)`.
- Strengir í `solhvorf/content/packs/v20_endscreen.py`: `GAME_OVER["btn_again"]` „Aftur út í nóttina“, `["advice_title"]` „RÁÐ ÖMMU“, `["next_title"]` „NÆST“, `["new"]` „Nýtt: {items}“, línurnar í (a)–(b) og „Nýtt“, `DEATH_TIPS` (taflan) og `CONFIRM`. Allt teiknað með letri og viðmótskerfi V13, myndir í cache.

**Skrár.**

<!-- skrar
N solhvorf/meta/next_goals.py
N solhvorf/states/confirm.py
N solhvorf/content/packs/v20_endscreen.py
N solhvorf/scenes/v20_endscreen.py
N tests/test_v20_endscreen.py
B solhvorf/states/game_over.py
B solhvorf/states/victory.py
B solhvorf/ui/layout.py
B solhvorf/states/rune_choice.py
B solhvorf/states/run.py
S solhvorf/states/pause.py :: _abandon og _to_menu opna ConfirmState þegar þarf (V19 á skrána)
S solhvorf/states/hub.py :: glóð Ömmu eftir next_goals.affordable (V21 á skrána)
-->

- Nýjar: `meta/next_goals.py`, `states/confirm.py`, efnispakkinn, senur og próf.
- Breyttar (pakkinn á þær í bylgjunni): `states/game_over.py`, `states/victory.py`, `ui/layout.py` (`GAME_OVER`), `states/rune_choice.py` (enginn annar í bylgju 4), `states/run.py` (`summary`, `open_rune_choice`; enginn eigandi í eigendatöflu bylgju 4, V20 tekur hana). Kóðabútar annarra í skrár V20 fara til samsetningar-`coder` eftir að bylgjan hefur skilað, hver í merktan kafla (G1.3): V18 (`abandon` og `end_on_close` með `full_silver`) og V22 (`spawn_enemy` sendir `enemy_spawned`) í `run.py`, V19 (`SETTINGS_TABS`, `LIST_CLOSE`) í `ui/layout.py`, V21 (opnanir í „Nýtt“) í `game_over.py` og `victory.py`.
- Sameiginlegar (breytingu skilað sem kóðabút): `states/pause.py` (V19), `states/hub.py` (V21); samsetning (G1.3).

**Próf sem breyta væntu gildi.** Engin. Hnit hnappanna standa í `DESIGN.md:1094–1095` en ekkert próf ber þau saman (leit). Standa óbreytt og eru keyrð (í `tests/test_state_core.py`, `test_state_m7.py` og `test_state_m8.py` eftir forskeyti, skrár V05): `test_game_over_texts_and_draw`, `::test_game_over_enter_starts_new_run`, `::test_game_over_d_and_enter_goes_to_menu`, `::test_m7_5_victory_d_and_enter_goes_to_menu`, `::test_m7_5_victory_enter_starts_run_on_floor_1`, `::test_m8_3_game_over_and_victory_go_to_hub`, `::test_death_game_over_after_1500_ms_with_summary` (lyklar bornir saman einn og einn), `::test_choice_mouse_click_picks_card` (rúnasteinn), pásuprófin fimm um „Hætta í runi“ og „Aðalvalmynd“ (hætt innan 30 s, ekkert herbergi hreinsað), `tests/test_p14_bossframe.py::test_game_over_rows_come_in_and_buttons_work_immediately`, `::test_victory_buttons_work_immediately` (Enter og D), `::test_no_new_surface_per_frame_and_fast`, `::test_victory_same_steps_same_image`, `tests/test_p15_screens.py::test_pick_works_in_first_frame`, `::test_pause_four_buttons_in_order`.

**Viðmið.**

- `tests/test_v20_endscreen.py`: `test_space_first_frame_does_nothing[game_over|victory]`; `test_click_guard_1500_ms` (smellur á „Í baðstofuna“ við 1000 ms: ekkert; við 1600 ms: baðstofan); `test_boss_rune_choice_guard` (Bil og smellur á miðspjald í fyrsta ramma: engin rún; við 500 ms velur smellur; Enter og 1 virka strax); `test_r_starts_run_same_weapon_new_seed`; `test_three_buttons_and_focus`; `test_killer_sprite_fits_48_px` (Draugur ×3 og Nátttröllið ×1: myndin innan 48 × 48 reitsins, hægri brún 12 px frá orsakarlínunni, skarast hvorki við titil né töflu); `test_advice_for_all_22_sources` (hvert id í `strings.ENEMY_NAMES` fær ráð sem rúmast í spjaldinu); `test_advice_priority` (Skuggabaldur > tómur lampi > utan ljóss > lína); `test_next_goals_five_saves` (ný vistun, nóg silfur, allt keypt, afrek nærri marki, allt búið → `[]`); `test_new_line_records_and_achievements`; `test_confirm_after_30_s` („Hætta í runi“ → `ConfirmState`, Enter á „Nei“ → pásan og runið lifir; „Já“ → baðstofan og silfrið lagt inn einu sinni); `test_no_confirm_early`.
- `tools/v3/death_loop.py` (afrit V02 af `build/v3/e/`; hluti B): Game over sést í minnst 90 ramma þegar hamrað er á Bil (nú 10).
- `--smoke 30000 --smoke-report --invariants`, `--smoke 30000 --fresh` og endurtakanleika- og þekjuprófin skila 0 (varnartíminn seinkar smellum botsins í rúnavali eftir Boss; atburðarásin breytist en er endurtakanleg). Senur: `game_over_next`, `victory_next`, `gameover_tip_shadow`, `pause_confirm`, `rune_choice_guard`; `game_over`, `victory` og `victory_full` breyta um útlit (nöfn og uppsetning óbreytt).
- Þarf mannlega prófun: skilst ráðið, freistar „NÆST“, er 1500 ms varnartími of langur.

**Ekki hluti af pakkanum.** Heimkoman hjá Ömmu, talblaðra og fyrsta heimsókn (E3 liðir 7–8: V36); línur Ömmu úr D4 (V36 getur skipt út textum ráðsins); opnanirnar sjálfar (V21); Skammdegi í „NÆST“ (V26 skráir línu); `hits` í run-sögu (11 lyklar standa); Bil sem staðfestir alls staðar (V40).

**Skorið fyrst innan pakkans.** Glóð Ömmu; mynd banamanns; „Nýtt“ (afrek sem færðist mest); lína (b) í „NÆST“. Aldrei skorið: varnartíminn, R og þriðji hnappurinn, „RÁÐ ÖMMU“, staðfestingin í pásu.

### V21 · Opnanir: afrek opna efni

**Bylgja 4 · stærð L · úr: C1 + D2 + D0 (hlið á efni og `HubFeature`) · þarf á undan: V03, V05, V06, V08, V13**

**Markmið.** Ný vistun byrjar með kjarnann og efnið birtist í skömmtum: hvert afrek segir hvað það opnar, mest tvær opnanir eru tilkynntar í lok runs og það sem opnaðist kemur örugglega fyrir í næsta runi. Þjónar „sjá nýja hluti í tíunda runi“ og „vilja annað run strax“; gerir afrek að kerfi í stað lista (ákvörðun S4). Pakkinn smíðar líka `HubFeature`, sem V26, V36, V38 og V43 byggja á.

**Hvað verður til.**

- **Leikmannshamur (S5).** `Game(..., gating=None)`: `None` = á nema í headless (sama regla og vistun í minni, `game.py:59-63`); `--smoke` án `--fresh` = af; `--smoke N --fresh` = á með tóma vistun í minni (`--fresh` án `--smoke` gerir ekkert, viðbót ritara). Gildið er `game.gating`; V36 og V43 nota sama flagg. Með `gating=False` kalla allar síur á sömu föll með sömu slembiköllum og nú (próf hér að neðan).
- **`meta/unlocks.py`** (hreinar töflur og föll, flytur ekki inn pygame):
  - `BASE_UNLOCKS`: `(kind, id) → afrek` fyrir efni úr `v2.2` sem er læst í NÝRRI vistun (dálkurinn „til í dag“ í töflunni). Efni v3 bætist við úr efnisskránni (`unlock=`). Efni sem er í hvorugri töflu er alltaf opið. Orðrétt (G2.16; auðkenni sannreynd í `config.RUNES`, `ENEMIES`, `STAVES["order"]`, `EVENTS` (`config.py:861`), `EVENTS_P21["order"]` (`:1116`) og `MOODS["biome_mood"]` (`:988`)):

| (kind, id) | Afrek |
|---|---|
| `("enemy", "thorgeirsboli")` | `daybreak` |
| `("encounter", "oskasteinn")` | `new_clothes` |
| `("stave", "rosahringur")` | `untouched` |
| `("rune", "aegishjalmur")` | `in_the_dark` |
| `("stave", "thjofastafur")` | `thief_caught` |
| `("rune", "madur")` | `perseverance` |
| `("enemy", "utburdur")` | `first_night` |
| `("stave", "ginfaxi")` | `draugar10` |
| `("event", "draugaljos")` | `flares10` |
| `("mood", "hrun")`, `("mood", "skafrenningur")`, `("mood", "glodagos")` | `weather` |
| `("event", "haugaeldur")`, `("haunt", "haugbui")` | `treasure` |
| `("rune", "hagall")` | `dodge25` |
| `("encounter", "fylgja")` | `fylgja5` |
| `("rune", "naud")` | `near_death` |
| `("stave", "draumstafur")` | `rooms40` |
| `("rune", "yr")` | `sling` |
| `("rune", "vegvisir")` | `floor3` |

  - Kaupaloki og Veiðistafur (tveir fyrstu í `STAVES["order"]`, `config.py:1039`) eru í hvorugri töflu og því opnir frá fyrsta runi: ný vistun byrjar með minnst tvo galdrastafi opna, svo Elite skilur alltaf eftir Rauðskinnublað með tveimur kostum (`STAVES["offer"]` = 2) eins og í `v2.2` og spjald V10 `elite` er rétt (G2.15).
  - `UnlockGate`: `is_open(kind, id)`, `allowed(kind, ids) → list` (heldur röð), `fresh(kind) → tuple`; `gate_of(obj)` skilar gátt leiksins eða gátt sem opnar allt (hlutur án `game`, próf sem smíða `RuneManager()` beint). `unlock_of(aid) → str` (nöfn hlutanna, „“ ef engir) er fallið sem spjald V20 „NÆST“ kallar á.
  - `UnlockManager(events, save_data, achievements, gating, toast=None)`, `game.unlocks`. Hlustar á `run_ended` og `achievement_unlocked`. Í `run_ended` (á eftir StatsTracker og AchievementManager): (1) `unlocks_next` tæmt; (2) allir hlutir opinna afreka sem eru hvorki í `unlocks` né `unlocks_new` fara aftast í `unlocks_new` (í röð afrekatöflunnar); (3) hlutir fyrstu TVEGGJA afreka í `unlocks_new` fara í `unlocks` og `unlocks_next`; `last_announced` = listi (mest 2) af `{aid, items: [(kind, id, nafn)]}`; toast „Nýtt í fjallinu: {items}“ fyrir hvort. Gildir um öll úrslit, líka `abandoned`. Með `gating=False` gerist ekkert af þessu og `last_announced == []`.
  - Eldri vistun, einu sinni: `reg.save_upgrade("v21_open_v22", fn)` (V08; keyrir aldrei á nýrri vistun): vistun með `stats.runs_started ≥ 1` fær alla lykla `BASE_UNLOCKS` í `meta.unlocks` án tilkynningar, og afrek með `check` sem þegar er uppfyllt fá `unlocked`, `date` og `progress` beint í vistunina, hljóðlaust (engin `achievement_unlocked`, enginn toast). Ný vistun fær ekkert. Hlutir v3 sem opin afrek eiga fara í `unlocks_new` eins og annað (tilkynntir tveir og tveir).
- **15 ný afrek (16 → 31)**, skráð í `solhvorf/content/packs/v21_opnanir.py` með `reg.achievement(id, name, text, check, target, icon)`. `check(save) → int` er hreint fall af vistuninni (stats, meta, run-saga) og er metið í `AchievementManager._on_run_ended` og `_on_purchase`; afrekið opnast þegar `check ≥ target`. Afrekin 16 sem eru til halda kveikjum sínum. Afrek er skráð af pakkanum sem smíðar kerfið sem `check` les (G1.7): `skammdegi3` („Þrír til byggða“) og `threttandinn` („Þrettándinn“) skráir V26 (31 → 33), `codex_full` („Sagnakverið fullt“) V38 (33 → 34); `natttroll2` er hér, því skilyrðið er mælanlegt frá bylgju 4 (opnunin bíður V34). `ACHIEVEMENTS` í `meta/achievements.py` fær skráðu afrekin með `target` aftast, í skráningarröð, ÁÐUR en fullyrðingin á `:52` (`tuple(ACHIEVEMENTS) == _ACHIEVEMENT_IDS`) keyrir; `_ACHIEVEMENT_IDS` er reiknað í `meta/save.py` úr sömu skrá (V08, G2.2), svo `test_achievements.py::test_table_order_and_targets` stenst óbreytt. Taflan er ÖLL listinn eftir V21 (nöfn úr `strings.py` þar sem til; ný nöfn og skilyrði orðrétt):

| # | id | Heiti | Skilyrði (texti · `check`) | Opnar: til í dag | Opnar: síðar (pakki) |
|---|---|---|---|---|---|
| 1 | `first_light` | Fyrsta ljósið | (til) | – | Dys (V39) |
| 2 | `daybreak` | Dagaði uppi | (til; kauprétturinn á Slöngvu helst) | Þorgeirsboli | Hverafugl (V29) |
| 3 | `new_clothes` | Í nýrri flík | (til) | Óskasteinn | Lagarfljótsormurinn (V35) |
| 4 | `solstice` | Sólhvörf | (til) | – | Skammdegi (V26), Dagur (V23), Gáttaþefur (V25) |
| 5 | `untouched` | Ósnert | (til) | Rosahringur minni | Finngálkn (V25) |
| 6 | `in_the_dark` | Í myrkrinu | (til) | Ægishjálmur | Perð (V23) |
| 7 | `last_drop` | Síðasti dropinn | (til) | – | Tilberasmjör (V39) |
| 8 | `thief_caught` | Þjófurinn gripinn | (til) | Þjófastafur | Tilberamóðir (V25) |
| 9 | `stone_garden` | Steingarður | (til) | – | laus reitur |
| 10 | `collector` | Vopnasafnari | (til) | – | Marbendill (V39) |
| 11 | `master` | Meistari allra vopna | (til) | – | Sæmundur fróði (V39) |
| 12 | `before_dawn` | Fyrir sólarupprás | (til) | – | laus reitur |
| 13 | `rune_master` | Rúnameistari | (til) | – | Vend, Gjöf (V23) |
| 14 | `knitting` | Prjónaskapur | (til) | – | Skeljaskrímsli (V29), Mývatns-Skotta (V25) |
| 15 | `dancer` | Dansari | (til) | – | Huldufólk á faraldsfæti (V39), Skyrgámur (V29) |
| 16 | `perseverance` | Þrautseigja | (til) | Maður | Gráskinna (V39) |
| 17 | `first_night` | Fyrsta nóttin | Ljúktu einu runi. · `runs_started` / 1 | Útburður | Fjalla-Eyvindur (V25) |
| 18 | `draugar10` | Draugar kveðnir niður | Dreptu 10 Drauga (samtals). · `kills_by_enemy.draugur` / 10 | Ginfaxi | Afturganga (V29) |
| 19 | `flares10` | Ljós í myrkri | Notaðu Blossa 10 sinnum (samtals). · `flares` / 10 | Draugaljós | Leyniherbergi (V32) |
| 20 | `weather` | Veðrabrigði | Ljúktu 3 runum. · `runs_started` / 3 | Hrunhætta, Skafrenningur, Glóðagos | Álagablettur (V32) |
| 21 | `treasure` | Fé í jörðu | Leggðu inn 250 silfur hjá Ömmu (samtals). · `total_silver` / 250 | Haugaeldur, Haugbúi | – |
| 22 | `dodge25` | Fimir fætur | Dash-aðu í gegnum 25 árásir án þess að meiðast (samtals). · `iframe_dodges` / 25 | Hagall | Jór (V23) |
| 23 | `fylgja5` | Hverjum fylgir sitt | Ljúktu 5 runum. · `runs_started` / 5 | Fylgja | Blótsteinn (V32) |
| 24 | `near_death` | Í nauðum | Misstu 40 hjörtu (samtals). · `hearts_lost` / 40 | Nauð | Elgur (V23) |
| 25 | `rooms40` | Kunnug í fjallinu | Hreinsaðu 40 herbergi (samtals). · Σ `run_history[].rooms_cleared` / 40 | Draumstafur | Nykurinn við tjörnina (V39) |
| 26 | `sling` | Steinn í slöngvu | Kauptu Slöngvu. · `"slongva" in meta.weapons_unlocked` / 1 | Ýr | Útilegumannabæli (V39) |
| 27 | `floor3` | Í helli Grýlu | Komdu á 3. hæð. · `highest_biome` / 3 | Vegvísir | Bjúgnakrækir (V29), Giljagaur (V25) |
| 28 | `flikur8` | Góður kaupandi | Kauptu 8 level af flíkum hjá Ömmu. · Σ `meta.garments` / 8 | – | Nesti Ömmu (V43), Óðal (V23) |
| 29 | `boli_slain` | Bolinn felldur | Felldu Þorgeirsbola. · `kills_by_enemy.thorgeirsboli` / 1 | – | Svipur (V29), Krossgötur: kvaðir 4–5 (V24) |
| 30 | `braziers50` | Eldvörður | Kveiktu á 50 eldstæðum (samtals). · `braziers_lit` / 50 | – | Ing (V23) |
| 31 | `natttroll2` | Dagaði aftur uppi | Sigraðu Nátttröllið tvisvar. · `meta.bosses_defeated.natttroll` / 2 | – | Djákninn á Myrká (V34) |

  Afrek 32–34 (`skammdegi3`, `threttandinn`, `codex_full`) með nöfnum, skilyrðum og „opnar síðar“ (laus reitur; ullarlitur V43 og jólastjarna V36; ullarlitur V43) eru í V26 og V38. Lyklar sem vantar í vistunina telja 0. „Síðar“: reiturinn er frátekinn; opnunin virkjast þegar pakkinn skráir efnið með `unlock="<id>"`; þangað til sýnir spjaldið enga „Opnar“-línu fyrir það. „Laus reitur“: ekkert efni enn. Kvaðir 4–5 eru `brothaett` og `gustur` (sömu og V24 merkir). Auðkenni efnisins (dálkur „síðar“): Dys `event:dys`, Hverafugl `enemy:hverafugl`, Lagarfljótsormurinn `boss:ormur`, Dagur `rune:dagur`, Gáttaþefur `elite:gattathefur`, Finngálkn `elite:finngalkn`, Perð `rune:perd`, Tilberamóðir `elite:tilberamodir`, Vend `rune:vend`, Gjöf `rune:gjof`, Skeljaskrímsli `enemy:skeljaskrimsli`, Mývatns-Skotta `elite:myvatnsskotta`, Skyrgámur `enemy:skyrgamur`, Fjalla-Eyvindur `elite:eyvindur`, Afturganga `enemy:afturganga` (G3.39), Leyniherbergi `variant:leyniherbergi`, Álagablettur `variant:alagablettur`, Jór `rune:jor`, Blótsteinn `variant:blotsteinn`, Elgur `rune:elgur`, Bjúgnakrækir `enemy:bjugnakraekir`, Giljagaur `elite:giljagaur`, Óðal `rune:odal`, Svipur `enemy:svipur`, kvaðirnar `kvod:brothaett` og `kvod:gustur`, Ing `rune:ing`, Djákninn `boss:djakni`, Ormurinn `boss:ormur`; V39: Dys `event:dys`, Tilberasmjör `event:tilberasmjor`, Nykurinn við tjörnina `event:nykurtjorn`, Útilegumannabæli `event:baeli`, Gráskinna `event:graskinna`, Sæmundur fróði `encounter:saemundur`, Marbendill `encounter:marbendill`, Huldufólk á faraldsfæti `encounter:huldufolk`.
- **Tákn nýju afrekanna** (`ACH_ICONS`, mynd þess sem opnast; tvær nýjar tegundir, `("rune", id, litur)` með `ui/glyphs.glyph_image` og `("stave", id, litur)` með `addons/staves.stave_glyph_image`): 17 `utburdur` · 18 stafur `ginfaxi` · 19 `e_draugaljos_0` · 20 `m_rock` · 21 `haugbui` · 22 rún `hagall` · 23 `f_tofa_0` · 24 rún `naud` · 25 stafur `draumstafur` · 26 rún `yr` · 27 rún `vegvisir` · 28 `hub_askur` · 29 `thorgeirsboli` · 30 `eldstaedi` · 31 `natttroll` (tákn 32–34, `hub_kerti`, `kertasnikir` og `hub_hilla`, fylgja afrekunum í V26 og V38). Litur ljómans: rún `rarity_color(id)`, stafur `PALETTE["e"]`, annað `PALETTE["y"]` (viðbót ritara). Öll 31 tákn ólík.
- **Hlið á efni sem er til**, og „nýopnað gengur fyrir“ (hlutir í `fresh`), í skrám sem pakkinn á:

| kind | Hlið | Nýopnað gengur fyrir | Skrá |
|---|---|---|---|
| `rune` | `RuneManager.offer(count, rng, allowed=None)`: læstar rúnir úr lausum lista; sami fjöldi slembikalla | fyrsta tilboð runs með ≥ 2 sætum: rúnin í sæti 0 | `runes/manager.py` |
| `stave` | `world/staves.remaining(owned, allowed=None)` og `offer(...)`; ekkert opið: ekkert blað fellur (`addons/staves.py:309`) | fyrsta blað runs býður nýju stafina fyrst | `world/staves.py`, `addons/staves.py` |
| `event` | `pick_event(seed, n, allowed=None, fresh=())`: röðin stokkuð úr opnum atburðum | nýr atburður verður atburður 1. hæðar | `world/events.py`, `addons/events.py` |
| `encounter` | `encounter_plan(seed, floors, allowed=None, fresh=())` | nýr fundur á 1. hæð, líkurnar hunsaðar | sömu |
| `mood` | `pick_mood(seed, n, floor, allowed=None, fresh=())`: læstur bragur gefur `(None, None)` | líkurnar hunsaðar á hæð bragsins | `world/moods.py`, `addons/moods.py` |
| `enemy` (í bylgjum) | `WaveDirector.start`: læstar verur úr pool | fyrsta kaup fyrstu bylgju fyrsta bardaga hæðar | `world/spawner.py` |
| `enemy` (`thorgeirsboli`) | engin húð ef læst | `plan_hide(..., force=True)` á 2. hæð | `addons/boli.py` |
| `haunt` (`haugbui`) | `plan_haug`: enginn haugur ef læst | haugur á 1. hæð, líkurnar hunsaðar | `addons/haunts.py` |

  Tegundir fyrir síðari pakka (þeir beita gáttinni sjálfir): `elite`, `boss`, `variant`, `kvod`, `system`, `look`, `decor`.
- **Krókar í `WaveDirector.start`** fyrir síðari pakka (gildi óbreytt án viðbótar): `pool = addons.modify_stat("fight_pool", dict(pool))`, `budget = addons.modify_stat("fight_budget", budget)` (aðeins þegar `elite_id is None`) og `self.next_alive = addons.modify_stat("next_wave_alive", WAVES["next_wave_alive"])`, lesið í `update` í stað `WAVES["next_wave_alive"]` (`world/spawner.py:208`). Krókurinn `fight_pool` kemur á undan `self.pool = dict(pool)` (V06), svo invariant I10 beri saman við pool EFTIR króka (G3.2). Viðbætur keyra `modify_stat` í röð `(order, nafn)` (`addons/__init__.py:96`); röð þeirra sem breyta pool er föst: `v29_verur` (óvættaval, `order` 80) á undan `skammdegi` (`order` 90), svo Skammdegi bæti Stúfi við eftir valið (G3.5). V24 og V26 nota krókana og þurfa ekki að snerta `states/run*.py`.
- **Efnisskráin** (`solhvorf/content/__init__.py`; skráning `unlock=` sjá neðar): `reg.achievement(..., check=None, target=None, icon=None)` (skráir líka sjálfgildið `("achievements", id)`); `reg.achievement_check(aid, fn)` (síðari pakki setur `check` á afrek sem er þegar skráð; V26 og V38 skrá sín afrek sjálf, G1.7); `reg.listener(event, fn)` og `content.attach(game)`: hlustendur `fn(game, **data)` tengdir í `Game.__init__` á eftir UnlockManager og á undan vistunarhlustandanum (V26, V36, V38, V43 nota).
- **Afrekaskjárinn**: `len(ACHIEVEMENTS)` spjöld (31 eftir V21, 34 eftir V38), 4 dálkar × `ceil(n / 4)` raðir (8, síðar 9), 4 sýnilegar; W/S, örvar og músarhjól fletta um eina röð (`scroll` 0 til `ceil(n / 4) − 4`, klemmt; 0–4, síðar 0–5); `card_rect(i)` óbreytt (hnit við `scroll` 0) og teiknað hliðrað um `−106 × scroll` og klippt við listann; teljarinn „{n} / {total}“ sýnir fjöldann. Ný lína á spjaldi undir skilyrðinu (skilyrðið mest 2 línur): „Opnar: {items}“ (læst), „Bíður: {items}“ (opið, ekki tilkynnt), „Opnaði: {items}“ (tilkynnt), stytt með `fit_text`; engin lína án verðlauna. Ábending neðst: „[W/S] skruna · [Esc] loka“ (sama og Tölfræði).
- **Lokaskjáir (V20):** `game.unlocks.last_announced` er tilbúið eftir fyrsta `flush` á eftir `run_ended`; reitur V20 „Nýtt“ (D1 liður 2) sýnir það fremst undir fyrirsögninni „Nýtt í næsta runi“.
- **`HubFeature`** (`solhvorf/hub_features/__init__.py`, sama mynstur og `addons/`): hver eining flytur út `FEATURE`; `discover()` raðar eftir `(order, nafni)`; `HubState(game, features=None)` (próf). Krókar: `active()`, `props() → [HubProp]`, `room_key()` (bætist í `HubRoom.progress_key()`), `bake_room(surf, assets)`, `add_lights(lm)`, `update(dt)`, `draw_over`, `draw_emissive`, `draw_screen(surf)`, og spjald: `panel_id`, `handle_panel_input(inp)`, `draw_panel(surf)`, `draw_panel_overlay(panel_id, surf)` (ofan á spjöld „amma“ og „weapons“), `on_panel_open/close()`. `hub.open_panel(panel_id)` er opinbert. Engin eining fylgir pakkanum: baðstofan er bæti fyrir bæti óbreytt.
- **Reitir í baðstofunni** (`SLOTS` í `solhvorf/hub_features/__init__.py`, heimshnit í px; viðbót við lagfæringu): fastir staðir fyrir hluti `HubFeature` sem koma síðar, svo pakkarnir velji ekki eigin hnit. Staður með [E] er `HubProp.pos` (`HUB["interact_radius"]` 22). Allir [E]-staðir eru minnst 20 px hver frá öðrum og frá því sem er til: Amma (72, 72), vopnakistan (248, 72), dyrnar (168, 24), eldstæðið (168, 104), upphafsstaður Sunnu (168, 152) (`tile_center(HUB[...])`). Húsbúnaðurinn er aðeins útlit án áreksturs (`states/hub.py:17`), svo hver staður er á gólfi sem Sunna nær (miðja hennar innan x 21–299, y 21–171; gólfið x 16–304, y 16–176). Hnit húsbúnaðar í `states/hub.py:80–108` eru efra vinstra horn myndar.

| Reitur | Pakki | Staður | Hvað |
|---|---|---|---|
| `kertin` | V26 | (297, 106), [E] | sunnan við kertisenda borðsins (`TABLE_POS` (279, 84), 24 × 14; `CANDLE_POS` (296, 85)); smákertin þrettán eru teiknuð í reitnum `gluggi`, ekki á borðinu |
| `nesti` | V43 | (270, 88), [E] | vestan við borðið, við askinn (`ASKUR_POS` (283, 86), 7 × 6); 27 px frá vopnakistunni, 32 px frá `kertin` |
| `bogull` | V43 | efra vinstra horn (290, 88), mest 5 × 5 px | böggull nestis á borðinu milli asks (x 283–289) og kertis (x 296–298); aðeins teikning |
| `rokkur` | V43 | (27, 28), [E] | við rokkinn (`ROKKUR_POS` (19, 17), 16 × 19) |
| `sagnakver` | V38 | (50, 24), [E] | á gólfinu undir hægri hluta hillunnar (`SHELF_POS` (22, −13), 34 × 22); 23 px frá `rokkur`, 53 px frá Ömmu |
| `hilla` | V38 | hillan sjálf, x 22–56, y −13–9 | glóð hillunnar meðan nýtt er í kverinu; aðeins teikning |
| `bladra` | V36 | neðri brún 4 px ofan við höfuð Ömmu, miðjuð á x 72, klemmd innan x 16–304 | talblaðra Ömmu; aðeins teikning, enginn [E]-staður (E við Ömmu opnar áfram spjaldið) |
| `gluggi` | V36, V26 | `WINDOW_POS` (82, −14), 28 × 18 | morgunroði og jólastjarna (V36, `draw_emissive`) og kertin þrettán í neðstu röð gluggans (V26); aðeins teikning |

  Pakkarnir V26, V36, V38 og V43 vísa í reitina með nafni (`SLOTS["kertin"]` o.s.frv.) og velja engin eigin hnit. Prófið `test_slots_apart_and_reachable`: allir [E]-staðir og staðirnir fimm sem eru til eru minnst 20 px hver frá öðrum, og hver [E]-staður er á `T_FLOOR` innan sviðsins sem miðja Sunnu nær.
- **Vistun** (`reg.save_default` með tuple-slóðum, G3.42): `("meta", "unlocks")` `[]`, `("meta", "unlocks_new")` `[]`, `("meta", "unlocks_next")` `[]` (lyklar „kind:id“); 15 ný afrek í `achievements` (`reg.achievement` skráir `("achievements", id)` með `{"unlocked": False, "date": None, "progress": 0}`, og `_ACHIEVEMENT_IDS` í V08 tekur þau með); uppfærslan `v21_open_v22`. Rangar tegundir verða tómir listar.
- **Strengir** (efnisskrá): `UNLOCK_TEXT = {"toast": "Nýtt í fjallinu: {items}", "next_run": "Nýtt í næsta runi", "opens": "Opnar: {items}", "waiting": "Bíður: {items}", "opened": "Opnaði: {items}"}`, `TOAST["unlock_title"] = "Nýtt í fjallinu"`, nöfn og skilyrði afrekanna 18, `CLI["fresh"]`, `SMOKE_REPORT["unlocks"] = "opnanir: {open} opnar · {waiting} bíða"`.
- **Toast tilkynningarinnar** fer í biðröð V08 sem `("unlock", TOAST["unlock_title"], nöfnin)`, teiknað eins og toast afreks (rammi `UI["ok"]`, ekki `UI["danger"]` sem V08 notar fyrir villur): rautt þýðir hætta.
- **Skráning efnis:** `reg.unlocks[(kind, id)]` úr V03 er lesið og framfylgt; nýtt `reg.unlock(kind, id, aid, name)` fyrir tegundir án eigin skráningarfalls (`variant`, `kvod`, `system`, `look`, `decor`); nafnið sem sést kemur úr töflum `strings` sem eru til eða úr `name`.

**Skrár.**

<!-- skrar
N solhvorf/meta/unlocks.py
N solhvorf/hub_features/__init__.py
N solhvorf/content/packs/v21_opnanir.py
N solhvorf/scenes/v21_opnanir.py
N tests/test_v21_opnanir.py
N tests/test_v21_hub_features.py
B solhvorf/meta/achievements.py
B solhvorf/states/achievements.py
B solhvorf/content/__init__.py
B solhvorf/states/hub.py
B solhvorf/runes/manager.py
B solhvorf/world/staves.py
B solhvorf/world/events.py
B solhvorf/world/moods.py
B solhvorf/world/spawner.py
B solhvorf/addons/boli.py
B solhvorf/addons/haunts.py
B solhvorf/addons/events.py
B solhvorf/addons/moods.py
B solhvorf/addons/staves.py
S solhvorf/game.py :: Game(gating=None); self.unlocks = UnlockManager(...) og content.attach(self) á undan subscribe("run_ended", self._save_on_event); ein lína í smoke_report_lines
S main.py :: rofinn --fresh (Game(gating=True) með --smoke)
S solhvorf/ui/layout.py :: ACHIEVEMENTS fær "rows_visible": 4, "opens": {"dy": 66, "size": 16} og cond mest 2 línur
S solhvorf/ui/hud.py :: draw_toast teiknar ("unlock", titill, lína) með ramma í UI["ok"] (enginn eigandi í bylgju 4; samsetning)
S solhvorf/states/game_over.py :: reitur V20 „Nýtt“ sýnir fyrst game.unlocks.last_announced
S solhvorf/states/victory.py :: sama og game_over.py
T tests/expected_counts.py :: achievements 16 -> 31
T tests/expected_counts.py :: achievement_ids 16 id -> 31 id
-->

- Nýjar: `meta/unlocks.py`, `hub_features/__init__.py`, efnispakkinn, sena og tvær prófunarskrár.
- Breyttar (pakkinn á þær í bylgjunni): afrekin og skjár þeirra, efnisskráin, baðstofan (krókar `HubFeature`), og síurnar í rúnum, stöfum, atburðum, brag, bylgjum, Þorgeirsbola og Haugbúa. Kóðabútar annarra í skrár V21 fara til samsetningar-`coder` eftir að bylgjan hefur skilað, hver í merktan kafla (G1.3): V19 (Loka-hnappar í `states/achievements.py` og `states/hub.py`), V20 (glóð Ömmu í `states/hub.py`) og V22 (`purchase_failed` og hljóð kaupa í `states/hub.py`).
- Sameiginlegar (allar settar inn af samsetningunni, G1.3): `game.py` og `main.py` (V18), `ui/layout.py`, `states/game_over.py` og `states/victory.py` (V20), `ui/hud.py` (toast; enginn eigandi í bylgju 4, G1.12).

**Próf sem breyta væntu gildi.** `tests/test_state_m9.py::test_m92_achievements_screen_empty_and_full` (skrá V05; `count() == len(ACHIEVEMENTS) == 16` → 31) og `tests/test_p25_screens.py::test_sixteen_distinct_icons` (`len(seen) == 16` → 31) lesa `achievements`. Mengið `ACHIEVEMENTS_16` í `tests/test_save.py` (`::test_default_save_matches_section_25`, `::test_new_install_creates_default_file` með `len(...) == 16`, `::test_version_0_migrated_to_1`) er lykillinn `achievement_ids` í talnaskránni (V05) og fær 15 ný id: 16 → 31 id (aðallotan; V26 og V38 bæta við 32–34). Standast óbreytt: `tests/test_achievements.py::test_table_order_and_targets` (röð og mörk), `tests/test_p25_screens.py::test_no_card_text_outside_card` (nú yfir 31 spjald), `::test_open_card_brighter_than_locked_and_bar_follows_progress` (spjöld 0–14 sjást við `scroll` 0), öll próf rúna, stafa, atburða og brags (headless: hliðin af).

**Viðmið.**

- `tests/test_v21_opnanir.py`: `test_new_save_never_offers_locked_rune` (1000 tilboð, `gating=True`); `test_gating_off_is_identical` (`offer`, `pick_event`, `encounter_plan`, `pick_mood`, `plan_haug`, `plan_hide`, `plan_waves` yfir 200 seeds gefa sama og án gáttar); `test_each_achievement_opens_its_items` (hver lína töflunnar); `test_at_most_two_announcements_per_run` (sex afrek í einu: 2 + 2 + 2); `test_fresh_items_guaranteed_next_run` (ein útgáfa per röð hliðatöflunnar, á alvöru hæð); `test_old_save_gets_v22_content_open` (`runs_started = 1`: allt í `BASE_UNLOCKS` opið, engin tilkynning, afrek með uppfyllt `check` opin án `achievement_unlocked`); `test_new_save_opens_nothing`; `test_checks_are_pure` (sama vistun gefur sama gildi, ekkert breytist); `test_every_registered_achievement_reachable` (G1.7: fyrir hvert afrek í `reg.achievements` nær `check` `target` á „fullri“ vistun: `default_save()` með ÖLLUM skráðum sjálfgildum, hver tala í `stats` og `meta` 10⁶, hver teljara-dict (`kills_by_enemy`, `bosses_defeated` í `stats` og `meta`) með alla lykla `config.ENEMIES` og `BOSSES` á 10⁶, `meta.weapons_unlocked = list(WEAPONS)`, hver flík á hámarki og `run_history` 20 færslur með `rooms_cleared` 10. Afrek sem les lykil sem enginn hlaðinn pakki skráir, t.d. `meta.skammdegi`, fellur, svo það fari í pakkann sem smíðar kerfið); `test_pacing_beginner_path` (G2.46; 15 run með föstum tölum per run: 10 dráp, þar af 5 Draugar, 3 eldstæði, 2 Blossar, 3 forðanir með Dash, 8 hjörtu, 3 herbergi; silfur lagt inn í runi 1–15: 57, 57, 62, 124, 124, 291, 291, 315, 456, 456, 679, 679, 679, 849, 1018; Bossar felldir í runinu: enginn í 1–5, Nátttröllið í 6–10, Nátttröllið og Jólakötturinn í 11–14, allir þrír í 15 (sigur); hæsta hæð 1, 2 og 3 í sömu skömmtum; eftir hvert run er keypt ódýrast fyrst þar til ekkert dugar, eins og `buy_all_affordable` í `tools/v3/economy_sim.py` (byrjandinn þar, eytt 0 hjá Huldukonu); minnst 1 og mest 2 tilkynningar í hverju runi 1–15); `test_registry_unlock_gates_new_content` (gervipakki skráir veru með `unlock="first_night"`); `test_screen_scroll_and_opens_line`.
- `tests/test_v21_hub_features.py`: eining með hlut og spjaldi: E opnar, Esc lokar, `draw_panel` aðeins þegar opið, `room_key` sem breytist bakar herbergið aftur, engin ný `Surface` í kyrrstöðu, teikning undir 3 ms; án eininga eru senurnar `hub*` bæti fyrir bæti eins og fyrir pakkann; `test_slots_apart_and_reachable` (reitirnir í töflunni).
- `python main.py --smoke 30000 --fresh --smoke-report` skilar 0 og línan „opnanir: …“ sýnir minnst 10 opnar; `--smoke 30000 --smoke-report --invariants` skilar 0 með óbreyttri atburðarás leiksins (`run.rng`, dráp, herbergi, Bossar, run-saga); línurnar „achievements opnuð“ og „ólík hljóð spiluð“ mega breytast, því nýju afrekin eru metin líka þegar hliðin eru af og hvert sem opnast sendir `achievement_unlocked` (hljóðið `rune`, vistun, toast), og breytingin er skráð (G2.17).
- Senur `v21_ach_top`, `v21_ach_bottom` (`scroll` í hámarki), `v21_unlock_gameover`, `v21_unlock_victory`; benchmark óbreytt.
- Þarf mannlega prófun (stoppið eftir bylgju 4, G1.7): tvö run frá nýrri vistun og eitt á eigin vistun; eru fyrstu runin of fátækleg eða opnast of mikið of hratt (áhætta 1 í úttekt d), og er eigin vistunin með allt sem var til í `v2.2` opið.

**Ekki hluti af pakkanum.** Efnið sem frátekni reitirnir opna (V23–V43); vistunargrindin og `version` 2 (V08); lokaskjárinn sjálfur (V20); hlutir í baðstofunni (V26, V36, V38, V43); ný hljóð (opnun spilar `ui_select`, sem er til).

**Skorið fyrst innan pakkans.** (1) „Nýopnað gengur fyrir“ fyrir brag, Haugbúa og Þorgeirsbola (rúnir, stafir, atburðir, fundir og verur halda því); (2) toast-tilkynningin (lokaskjár og afrekaskjár sýna opnanir samt); (3) skrunstikan (W/S og hjólið duga).

### V22 · Hljóð fyrir það sem þegir, með tilbrigðum

**Bylgja 4 · stærð M · úr: B4 + B5 · þarf á undan: V03, V05, V07, V10, V16**

**Markmið.** Það sem gerist í leiknum heyrist: grunnárás Slöngvunnar, lampi sem slokknar, högg sem meiðir ekki (svar við „Why can't I kill Skuggabaldur?“ í eyranu), hlið Boss-salar, innsigli, hjörtu, kaup sem mistakast. Í dag er um þriðjungur atburða þögull og `swing` spilast 570 sinnum í röð sýni fyrir sýni. Þjónar „skilja án leiðbeininga“ (leikurinn svarar) og „aldrei frumgerð“ (endurtekið eins hljóð).

**Hvað verður til.**

- **27 ný id í `SOUND_IDS` og 1 lykkja**, skráð í `solhvorf/content/packs/v22_hljod.py` með `reg.sound(id, recipe, events=…)` (V03); lyklarnir `"class"`, `"priority"`, `"retrigger_ms"`, `"bass"` í uppskrift eru lesnir af `policy` og `analysis` (V07). Uppskriftir, lengdir og vol orðrétt úr B4; flokkur og forgangur eru viðbót ritara. Falli orðrétt uppskrift á `analysis.checks` (t.d. líkindi `swing_sax3` við `swing` eða `ember` við `sling` > 0,85) má `coder` breyta síu eða tíðni um mest 20% og `vol` frjálst; lengdir breytast ekki og breytingin er skráð í skýrslunni (G2.29). Röð í `SOUND_IDS`: eins og í töflunni, aftan við hin 29.

| id | Hvenær | Uppskrift | s | vol | Flokkur | Forg. |
|---|---|---|---|---|---|---|
| `lamp_out` | `oil_empty` (`entities/lantern.py:127`) | triangle 440 → 110 Hz gegnum low-pass 2000 → 200 Hz + 120 ms noise | 0,6 | 0,55 | vidvorun | 3 |
| `immune` | `damage_blocked` (V10, `combat/collision.py:459`; í stað `ui_back`) | square 1245 + 1320 Hz, 70 ms + sínus 196 Hz, 120 ms | 0,15 | 0,40 | hogg | 2 |
| `sling` | nýr `weapon_shot(weapon, pos)` úr `Slongva.primary` (`combat/weapons.py:334–345`) | high-pass noise 800 → 2500 Hz, 70 ms + triangle 500 → 250 Hz, 40 ms | 0,08 | 0,35 | tid | 1 |
| `swing_atgeir` | `weapon_swing` með `weapon="atgeir"` | band-pass noise 1200 → 400 Hz | 0,16 | 0,38 | tid | 1 |
| `swing_sax3` | `weapon_swing` með `weapon="sax"`, `combo=2` (þriðja högg) | `swing` + triangle 330 → 165 Hz, 80 ms | 0,12 | 0,40 | tid | 1 |
| `swing_stafur` | `weapon_swing` með `weapon="stafur"` | band-pass noise 3000 → 1500 Hz + sínus 1320 → 1760 Hz | 0,09 | 0,32 | tid | 1 |
| `knives` | `attack_used` rmb, `weapon="sax"` | þrír 25 ms high-pass smellir með 35 ms bili | 0,12 | 0,40 | tid | 1 |
| `ember` | `attack_used` rmb, `weapon="slongva"` | `sling` + low-pass noise snark 150 ms | 0,20 | 0,42 | tid | 1 |
| `lightbolt` | `attack_used` rmb, `weapon="stafur"` | sínus 880 → 1760 Hz + 20% noise | 0,12 | 0,40 | tid | 1 |
| `clink` | `projectile_hit_wall` (`combat/collision.py:550`); `retrigger_ms` 60 | triangle 2200 → 1400 Hz, 30 ms + noise 15 ms | 0,03 | 0,18 | smatt | 0 |
| `hit_boss` | `damage_dealt` á Boss (FEEL `melee_hit` með `target`) | `hit` + sínus 90 → 55 Hz með yfirtónum, 120 ms | 0,12 | 0,55 | hogg | 2 |
| `dodge` | `iframe_dodge` (`combat/collision.py:486`); `retrigger_ms` 150 | sínus 1568 → 2093 Hz, 60 ms + high-pass noise 50 ms | 0,06 | 0,25 | umbun | 1 |
| `heart` | nýr `healed(amount)` úr `Player.heal` (`entities/player.py:225–231`) þegar hp hækkar | sínus 392, 523, 659 Hz í röð, 90 ms hver | 0,30 | 0,40 | umbun | 1 |
| `revive` | `player_revived` (`runes/special.py:149`) | noise sem rís 300 ms + `rune`-hljómurinn áttund ofar | 0,90 | 0,50 | storir | 3 |
| `step` | nýr `player_step` á 22 px fresti, ekki í Dash né dauð; síutíðni eftir biome 900 / 2500 / 500 Hz | low-pass noise 30 ms + sínus 110 → 70 Hz, 25 ms | 0,03 | 0,10 | smatt | 0 |
| `ready` | nýr `cooldown_ready(slot)` þegar Blossi (`"flare"`) eða sérárás (`"rmb"`) er tilbúin, ef biðin var ≥ 1000 ms (viðbót ritara) | sínus 1320 Hz | 0,035 | 0,15 | smatt | 0 |
| `barrel` | `barrel_opened` (í stað `oil`) | tveir band-pass smellir við 700 Hz + sínus 180 → 90 Hz, svo `oil`-pípið sem hali | 0,25 | 0,40 | umbun | 1 |
| `chest` | `chest_opened` (í stað `silver`) | saw 90 → 140 Hz með 30 Hz LFO, 200 ms, svo sínus 1760, 2093, 2637 Hz | 0,60 | 0,40 | umbun | 1 |
| `seal` | `room_cleared` með `seal=True` | noise 80 ms + sínus 523, 784, 1046 Hz | 0,45 | 0,45 | umbun | 2 |
| `gate_open` | `room_cleared` með `gate=True` (fjórða innsiglið) | sínus 55 → 110 Hz með yfirtónum + low-pass rumble + 392 og 587 Hz | 1,2 | 0,60 | storir | 3 |
| `gate_slam` | `gates_closed` (V07; í stað `door_lock`) | low-pass noise 600 Hz, 250 ms + sínus 70 → 40 Hz með yfirtónum | 0,30 | 0,65 | storir | 3 |
| `descend` | `floor_entered` á 2. hæð runs og síðar (sjá „Hlustendur“ að neðan; ekki lína í `EVENT_SOUNDS`) | fjögur low-pass noise skref (0; 0,18; 0,36; 0,54 s) + sínus 220 → 110 Hz | 0,70 | 0,40 | heimur | 2 |
| `spawn` | nýr `enemy_spawned(enemy_id, pos)` úr `RunState.spawn_enemy` (`states/run.py:906`), ekki Skuggabaldur; `retrigger_ms` 120 | high-pass noise sem rís 180 ms + sínus 220 → 330 Hz | 0,18 | 0,25 | heimur | 2 |
| `buy` | `purchase` (`meta/progression.py:98, 120`, `states/merchant.py:214`) | sínus 2093, 1568, 1319 Hz + 20 ms noise | 0,25 | 0,35 | umbun | 1 |
| `ui_deny` | nýr `purchase_failed`; `flare_denied`, `special_denied`, `brazier_denied` (V10; í stað `ui_back`) | square 220 Hz, tvö 45 ms píp | 0,12 | 0,28 | ui | 1 |
| `pause_in`, `pause_out` | `PauseState.enter`; `PauseState.exit` (í stað `ui_back` á Esc, `states/pause.py:152`) | sínus 660 → 440 Hz; sínus 440 → 660 Hz | 0,06 | 0,20 | ui | 1 |
| `heartbeat` (lykkja) | meðan `hp_changed` gefur hp == 1 og Sunna lifir; rás 7, dofnar inn og út á 200 ms (viðbót ritara; sjá „Hlustendur“) | tveir dynkir (60 + 120 + 180 Hz) við 0 og 0,28 s | 1,0 | 0,35 | `"bass": True` | – |

- **Hlustendur `AudioManager` (G2.21):** `_on_run_started` núllstillir `_floors_in_run`; `_on_floor_entered` hækkar hann og spilar `descend` ef hann er ≥ 2. `_on_hp_changed`: hp == 1 og Sunna lifandi → `set_loop(7, "heartbeat", fade_ms=200)`, annars dofnar rás 7 út á 200 ms; `player_died` og `run_ended` stöðva lykkjuna strax.

- **Val eftir gögnum atburðar** (`audio.SOUND_RESOLVERS` og opinbert `AudioManager.resolve(sound_id, **gögn) -> id`; án gagna kemur grunn-id, svo `test_event_sounds` standist): `swing` → `swing_atgeir` / `swing_sax3` / `swing_stafur` eftir `weapon` og `combo`; `throw` → `knives` / `ember` / `lightbolt` eftir `weapon` (Atgeir heldur `throw`); `room_clear` → `gate_open` ef `gate`, annars `seal` ef `seal`; `hit` → `hit_boss` ef `target` er Boss. Línum `EVENT_SOUNDS` breytt: `barrel_opened` → `barrel`, `chest_opened` → `chest`, `gates_closed` → `gate_slam`, og fjórum línum V10: `damage_blocked` → `immune`, `flare_denied`, `special_denied` og `brazier_denied` → `ui_deny`.
- **Tenging efnisskrár** (V03 lætur V22 hana eftir): `sounds.SOUND_IDS`, `LOOP_IDS` og `ALL_IDS` eru grunnlistarnir + `REGISTRY.sound_ids` í skráningarröð (lykkja ef `recipe.get("loop")`), reiknað þegar lesið er (t.d. `__getattr__` á einingastigi), því `sounds.py` er flutt inn í miðri skráningu; `content.ensure_loaded()` er kallað efst í `sounds.py` (G2.1; skilar strax ef hleðslan er þegar í gangi); `AudioManager._subscribe` bætir `REGISTRY.sound_events` (`(atburður, sía)` per id) við `EVENT_SOUNDS`. `tests/test_audio.py::test_event_sounds` parametrar yfir fastann `EVENT_SOUNDS` við söfnun og sér því ekki nýju línurnar; þær eru prófaðar í `test_v22_sounds.py::test_registry_event_sounds` (sama fullyrðing, parametrað yfir `REGISTRY.sound_events`; G2.22). `BootState` og `load_all` fylgja `ALL_IDS`, svo `states/boot.py` og `solhvorf/content/__init__.py` (V21) breytast ekki.
- **Atburðir í kóða:** `weapon_swing` fær `weapon=` og (Sax) `combo=` (`weapons.py:180`); `attack_used` rmb fær `weapon=` (`_end_special`, `weapons.py:134–137`); `weapon_shot` í `Slongva.primary`; `cooldown_ready` í `Player` (Blossi) og `Weapon` (sérárás); `healed` og `player_step` í `entities/player.py`; `room_cleared` fær `seal=` og `gate=`; `enemy_spawned` í `spawn_enemy`; `purchase_failed(kind, id)` þar sem kaup mistakast í Huldukonu (`merchant.py:250–253`: `ui_select` fyrir kaup fellur út) og í baðstofu. Baðstofan (G2.9): `_panel_input` (`states/hub.py:1156–1168`) spilar `UI_SELECT` við hverja virkjun línu ÁÐUR en kaupin fara fram; þegar virkjaða línan er kaup (lína hjá Ömmu; vopn í Vopnakistu sem er ekki keypt) spilar hún EKKI `ui_select`: kaup → `purchase` → `buy`, mistekin → `purchase_failed` → `ui_deny`; val á vopni sem er til spilar áfram `ui_select`. Svo atburður spilar nákvæmlega eitt hljóð. `_apply_feel` sendir gögnin (`target`, `enemy_id`) í `audio.resolve` áður en `play` er kallað; `play(sound_id)` heldur einni breytu (V07).
- **Tilbrigði (B5):** `VARIANTS = {"swing": 4, "hit": 4, "dash": 3, "enemy_die": 3, "throw": 3, "telegraph": 2, "step": 4, "sling": 4, "clink": 3}` í `sounds.py`, auk `"swing_atgeir": 4, "swing_stafur": 3, "hit_boss": 3` (viðbót ritara: Atgeir er sjálfgefið vopn og fær nú `swing_atgeir`, svo algengasta hljóðið væri annars án tilbrigða); lykillinn `"variants"` í uppskrift gildir fyrir hljóð úr efnisskránni. Tilbrigði k af n: `render(recipe, pitch=2^(d/12), seed=1234 + k)` (V16) með d = −1,5 + 3k / (n − 1) hálftónar; `step` × 3 síutíðnir (`STEP_LP_HZ = {1: 900, 2: 2500, 3: 500}`, valið eftir síðasta `floor_entered`; baðstofan notar 900). Geymd í `audio.variants[id]`, EKKI í `audio.sounds`; smíðuð í `AudioManager.load`. `play` velur með eigin `random.Random(1234)` og aldrei sama tilbrigði tvisvar í röð; `counts`, `_plays` og `max_same` telja á grunn-id; enginn slembinn styrkur. Minni um +0,35 MB, smíði um +0,1 s.

**Skrár.**

<!-- skrar
N solhvorf/content/packs/v22_hljod.py
N tests/test_v22_sounds.py
N tests/test_v22_variants.py
B solhvorf/audio/audio.py
B solhvorf/audio/sounds.py
B solhvorf/combat/weapons.py
B solhvorf/entities/player.py
S solhvorf/states/run.py :: spawn_enemy sendir enemy_spawned (ekki Skuggabaldur)
S solhvorf/states/run_rooms.py :: room_cleared fær seal= og gate=
S solhvorf/states/run_feel.py :: _apply_feel(…, **gögn) spilar audio.resolve(feel["sound"], **gögn); _on_damage_dealt sendir target=, _on_enemy_killed sendir enemy_id=
S solhvorf/states/merchant.py :: _select spilar ekki ui_select; mistekin kaup senda purchase_failed
S solhvorf/states/hub.py :: _panel_input spilar ekki UI_SELECT þegar virkjuð lína er kaup (Amma; vopn sem er ekki keypt); mistekin kaup senda purchase_failed
S solhvorf/states/pause.py :: play_ui pause_in í enter og pause_out í exit; ui_back á Esc (lína 152) fellur út
B tests/test_state_m9.py :: "swing" in calls -> "swing_atgeir"; counts ui_back -> pause_out
T tests/expected_counts.py :: sounds 29 -> 56
T tests/expected_counts.py :: loops 4 -> 5
T tests/expected_counts.py :: sound_ids 29 id -> 56 id
T tests/expected_counts.py :: loop_ids 4 id -> 5 id
-->

- Nýjar: `solhvorf/content/packs/v22_hljod.py`, `tests/test_v22_sounds.py`, `tests/test_v22_variants.py`.
- Breyttar (pakkinn á þær í bylgjunni): `solhvorf/audio/audio.py`, `solhvorf/audio/sounds.py`, `solhvorf/combat/weapons.py`, `solhvorf/entities/player.py`, `tests/test_state_m9.py` (tvö próf, sjá að neðan; `coder` V22 gerir breytinguna og nefnir hana í commit, G2.4) (enginn annar pakki bylgju 4 á þær). V22 breytir ekki `combat/collision.py`: atburðirnir sem hann hlustar á þar (`iframe_dodge`, `projectile_hit_wall`, `damage_blocked`) eru til eða koma frá V10.
- Sameiginlegar (breytingu skilað sem kóðabút): `states/run.py` (V20), `states/run_rooms.py` og `states/run_feel.py` (skrár V04; enginn eigandi í bylgju 4), `states/merchant.py` og `states/pause.py` (V19), `states/hub.py` (V21). Kóðabútar annarra í skrár V22 (V18: `disabled_reason` í `audio.py`) og bútar V22 fara allir til samsetningar-`coder` eftir að bylgjan hefur skilað (G1.3).

**Próf sem breyta væntu gildi.** `tests/test_state_m9.py::test_m9_feel_melee_hit_plays_hit_once` (nú `test_state_stack.py:5638`): `"swing" in calls` → `"swing_atgeir" in calls` (sjálfgefna vopnið fær eigin sveiflu). `::test_m9_pause_esc_plays_ui_back` (`:5793`): `counts.get("ui_back") == 1` → `counts.get("pause_out") == 1`. Talnaskráin: `sounds` 29 → 56 og `sound_ids` (listinn `SOUNDS_17`) fær nýju 27 aftast í röð töflunnar; `loops` 4 → 5 og `loop_ids` fær `heartbeat`; hlaðin 33 → 61 (`sounds` + `loops`) á stöðunum átta: `tests/test_audio.py::test_sound_ids_are_exactly_chapter_17`, `::test_build_all_under_3_seconds`, `::test_build_all_progress_callback`, fixture `audio` og `::test_init_sets_mixer_format` (`len(audio.sounds)`); `tests/_state_helpers.py::_m9_audio_game` (V05, G2.14); `tests/test_state_m9.py::test_m9_boot_builds_33_sounds_under_3_s` (`len(SPRITES) + 33` og `len(sounds)`), `::test_m9_smoke_with_audio_plays_sounds` (33 tvisvar). Standast óbreytt: `test_audio.py::test_event_sounds` (breyttu grunnlínurnar fylgja; nýju línurnar úr skránni eru prófaðar í `test_registry_event_sounds`, G2.22), `::test_event_filters_do_not_match_other_values` (`sling` og `heart` koma úr NÝJUM atburðum), `::test_two_builds_give_same_samples`, `::test_sfx_channel_volume`, `::test_max_three_same_sound`, og `test_m9_feel_crit_enemy_die_dash_flare_ignite` (Draugur heldur `enemy_die` þar til V37).

**Viðmið.**

- `tests/test_v22_sounds.py`: `test_new_events_play_exactly_one` (parametrað yfir nýju línurnar); `test_resolvers` (öll vopn og `combo`, `seal`/`gate`, Boss eða ekki); `test_real_floor_sounds` (alvöru 1. hæð: Slöngva LMB → `sling` og `attack_used` lmb áfram hljóðlaus; lýsi í 0 → `lamp_out`; skot í vegg → `clink`; `heal(2)` → `heart`; 100 px ganga → 4 × `step` og ekkert í Dash; inn í Boss-sal → `gate_slam`; fjórða innsiglið → `gate_open`; stigi → `descend` einu sinni, og ekkert `descend` á 1. hæð); `test_skuggabaldur_hit_plays_immune` (alvöru hæð); `test_failed_purchase_denies` (Huldukona án silfurs: `ui_deny`, ekkert `ui_select`, ekkert `buy`); `test_amma_purchase_plays_exactly_one` (G2.9: kaup hjá Ömmu með nóg silfur → `buy` eitt; án silfurs → `ui_deny` eitt; ekkert `ui_select` í hvorugu; val á keyptu vopni í Vopnakistu → `ui_select` eitt; samsetningarpróf, stenst eftir bútinn í `hub.py`); `test_registry_event_sounds` (G2.22); `test_descend_and_heartbeat_listeners` (G2.21: `descend` aðeins á 2. hæð og síðar, núllstillt við `run_started`; `heartbeat` stöðvast við `player_died` og `run_ended`); `test_heartbeat_on_one_life` (rás 7 spilar `heartbeat` við hp 1, þögn við hp 2); `test_new_sounds_pass_checks` (hvert nýtt id: `analysis.checks` tómt; blöndurnar sex enn undir 0 dBFS); `test_ids_appended_in_order`.
- `tests/test_v22_variants.py`: tilbrigði ólík (fylgni < 0,9), jafnlöng og innan ± 1 dB hvert af öðru; 20 spilanir í röð gefa aldrei sama tilbrigði tvisvar í röð; tvær smíðar gefa sömu sýni; `len(audio.sounds) == sounds + loops`; `max_same` telur öll tilbrigði sama id.
- `--smoke 30000 --smoke-report --invariants`: `sling`, `lamp_out`, `clink`, `dodge`, `step`, `spawn`, `barrel`, `chest`, `seal`, `gate_open`, `gate_slam` og `descend` spiluð > 0. Endurtakanleika- og 20000 skrefa þekjuprófið standast (nýju atburðirnir snerta ekki `run.rng`). `--smoke 30000 --fresh` skilar 0.
- `python main.py --audio-dump build/audio/v22`: `metrics.txt` „í lagi“ á öllum 61.
- Þarf mannlega prófun: `build/audio/v22/` nýju 28 WAV-skrárnar (samtals um 9 s, `heartbeat.wav` 1 s) á fartölvuhátölurum, 3 mínútur; og í tveimur til þremur runs við stoppið eftir bylgju 4: er `step` of hátt eða þreytandi, segir `immune` „þetta meiðir ekki“.

**Ekki hluti af pakkanum.** Raddir vera og Bossa (V37); stingers og tónlist (V30); umhverfi, pan og ducking (V45); stillingar (V19); að `BootState` hlaði fleiri hljóð í hverju skrefi (ræsing lengist um tæpa hálfa sekúndu).

**Skorið fyrst innan pakkans.** `step` og `ready`; `pause_in`/`pause_out` (og þá breytist `test_m9_pause_esc_plays_ui_back` ekki); `spawn`; tilbrigði umfram `swing_atgeir`, `swing` og `hit`. Aldrei skorið: `lamp_out`, `immune`, `sling`, `hit_boss`, `gate_slam`, `gate_open`, `heartbeat` og tilbrigði algengustu hljóðanna.

## 6.5 · Bylgja 5 · Efni I: build og ákvarðanir

### V23 · Rúnir 18 → 26 og tíu bandrúnir

**Bylgja 5 · stærð L · úr: C2 · þarf á undan: V03, V21**

**Markmið.** Build verður samsetning, ekki summa: hver ný rún breytir því sem gerist í bardaga, og bandrún (tvær rúnir ristar saman) er boðin þeim sem á báða foreldra, svo leikmaður eltir eitthvað innan runs („mig vantar Kaun í Sólbruna“). Þjónar „vilja annað run strax“ og „nýtt í tíunda runi“ (bandrúnirnar eru langi halinn).

**Hvað verður til.**

- `solhvorf/content/packs/v23_runir.py` skráir með `reg.rune(...)` 18 færslur í `RUNES`, `RUNE_CLASSES`, `RUNE_GLYPHS` og `strings.RUNES`: **bandrúnirnar tíu fyrst, svo fornrúnirnar átta**, svo síðasti lykill `RUNES` sé venjuleg rún (`dagur`; tvö próf taka allar nema síðustu og vænta hennar í tilboði). Bandrúnir fá `rarity: "band"`, sem er EKKI í `RARITY_WEIGHTS` og því aldrei dregin í venjulegu tilboði. Nýtt: `RARITY_COLORS["band"] = "#C792EA"`, `PALETTE["v"] = "#C792EA"`, `RUNE_NEEDS = {"tyr": "melee", "iss": "melee"}`, `BANDRUNES = {"slot_chance": 0.5, "salt": 0xBA4D}`, `strings.BANDRUNE = {"rarity": "Bandrún", "meaning": "{a} + {b}"}`. `strings.RARITY_NAMES` helst með þrjá lykla (próf festir það). Frávik frá úttekt: bandrúnir eru í `RUNES` (36 lyklar), ekki sér töflu; þá virka HUD, pása, Huldukonan og táknteikning án breytinga, og kennaraskjalið með einni línu í `tools/teacher_doc/facts.py` (`_t_runes` les `s.RARITY_NAMES[...]` beint, `facts.py:1027`, og fengi annars `KeyError` á `"band"`).
- Í töflunum þýðir „a → b“ margföldun (b/a) nema `set` eða `+` sé skrifað (4. kafli). Rúnir leggjast ofan á grunngildi Skammdegis (V26), svo `set` gildir á öllum stigum.
- 18 klasar í `solhvorf/runes/v23_runir.py`; tölur í `RUNES[id]`. Rúnir með `tick(dt)` eru kallaðar af viðbótinni `addons/v23_runir.py` (`update`), ekki af `run.py`.

| id | Nafn (merking) | Rarity | Áhrif (tölur) | `effect` orðrétt | Tákn (`RUNE_GLYPHS`) | `unlock` |
|---|---|---|---|---|---|---|
| `jor` | Jór (hestur) | common | `dash_used` → `speed_mult` +0,35 í 1200 ms | Eftir Dash: +35% hraði í 1,2 s. | (0,6,0,0) (0,0,2,2.5) (2,2.5,4,0) (4,0,4,6) | `dodge25` |
| `vend` | Vend (gleði) | common | `enemy_killed` → +1 stig, `damage_bonus` +0,06 per stig, mest 5; öll stig falla eftir 3000 ms án dráps | Hvert dráp: +6% damage, mest +30%. Fellur niður eftir 3 s án dráps. | (1,0,1,6) (1,0,3.5,1.5) (3.5,1.5,1,3) | `rune_master` |
| `ing` | Ing (frjósemi) | common | `reward_chance` `set` 1,0 | Hreinsað bardagaherbergi gefur alltaf verðlaun. | (2,0,4,3) (4,3,2,6) (2,6,0,3) (0,3,2,0) | `braziers50` |
| `gjof` | Gjöf (gjöf) | rare | tilboð steins 2 → 3, Boss 3 → 4; Huldukonan óbreytt | Rúnasteinar og Bossar bjóða einni rún fleira. | (0,0,4,6) (4,0,0,6) | `rune_master` |
| `elgur` | Elgur (vörn) | rare | `player_hit` → óvinir innan 48 px: bakslag 40 px (`move_circle`, stöðvast við vegg og læstar dyr) og `stun(800)` (Boss aðeins bakslag 0); `iframes_ms` +400 (800 → 1200) | Þegar þú meiðist hrökkva nálægir óvinir frá og vankast. Lengri i-frames. | (2,0,2,6) (2,4,0,1.5) (2,4,4,1.5) | `near_death` |
| `perd` | Perð (leynd) | rare | lýsi ≤ 30: `damage_bonus` +0,35, `speed_mult` +0,10; `shadow_delay_ms` 8000 → 12000 | Við 30 lýsi eða minna: +35% damage og +10% hraði. Skuggabaldur bíður lengur. | (0.5,0,0.5,6) (0.5,0,2,1.5) (2,1.5,3.5,0) (0.5,6,2,4.5) (2,4.5,3.5,6) | `in_the_dark` |
| `odal` | Óðal (arfur) | rare | `damage_bonus` + 0,01 × ⌊silfur/10⌋, mest 0,30 | +1% damage fyrir hver 10 silfur sem þú berð, mest +30%. | (2,0,4,2.5) (2,0,0,2.5) (0,2.5,3.5,6) (4,2.5,0.5,6) | `flikur8` |
| `dagur` | Dagur (dagur) | mighty | `brazier_cost` `set` 5; `brazier_changed(lit=True)` → óvinir innan 64 px: 20 damage og `stun(1200)` (Boss: damage, ekkert vank) | Eldstæði kosta 5 lýsi og særa og vanka óvini í ljósi sínu þegar þau kvikna. | (0,0,0,6) (4,0,4,6) (0,0,4,6) (4,0,0,6) | `solstice` |

| id | Nafn | Foreldrar | Áhrif (tölur) | `effect` orðrétt |
|---|---|---|---|---|
| `midnaetursol` | Miðnætursól | Sól + Úr | `lantern.min_radius_frac = 0.6` meðan lýsi > 0 | Ljós lampans fer aldrei undir 60% meðan lýsi er eftir. |
| `hrimhagl` | Hrímhagl | Hagall + Íss | `hail_radius` 24 → 36; óvinir í haglinu `stun(1200)` (Boss: `slow(0.5, 1200)`) | Haglélið stækkar og frystir óvini í 1,2 s. |
| `berserksgangur` | Berserksgangur | Týr + Nauð | `need_hp` `set` 4; meðan Nauð gildir `melee_interval_mult` × 0,85 | Nauð gildir við 4 líf eða minna og þú slærð 15% hraðar á meðan. |
| `skelfir` | Skelfir | Óss + Ægishjálmur | óttaslegnir óvinir (`feared`) taka × 1,5; `flare_cost` `set` 10 | Óttaslegnir óvinir taka +50% damage. Blossi kostar 10 lýsi. |
| `gandreid` | Gandreið | Reið + Lögur | hver óvinur sem slóð Dash-ins (64 px) snertir tekur 10 damage, einu sinni per Dash | Dash fer í gegnum óvini og gerir 10 damage á hvern. |
| `gnaegd` | Gnægð | Fé + Bjarkan | `barrel_opened` → silfur-pickup 5–8 (eigin slembiröð); `chest_opened` → +20 lýsi (tvöfalt) | Tunnur gefa líka silfur og kistur tvöfalt lýsi. |
| `solbruni` | Sólbruni | Sól + Kaun | óvinir innan `lantern.radius()`: 1 damage á 500 ms fresti (án bónusa og crit; ekki Skuggabaldur) | Óvinir í ljósi lampans taka 2 damage á sekúndu. |
| `jotunmodur` | Jötunmóður | Þurs + Ár | `harvest_heal` `set` 4; `harvest_oil` `set` 20 | Ár læknar 4 líf og gefur 20 lýsi. |
| `banaskot` | Banaskot | Kaun + Ýr | `special_crit_chance` → max(gildi, 0,5) | Sérárásir hafa 50% líkur á crit. |
| `dagrenning` | Dagrenning | Dagur + Óss | `flare_used` → öll slökkt eldstæði innan 80 px kvikna ókeypis | Blossi kveikir á öllum eldstæðum í kringum þig án kostnaðar. |

- Bandrún: `meaning` = `"{a} + {b}"` með nöfnum foreldra; tákn = línur beggja foreldra í sömu röð (Hrímhagl hefur línur Hagals, því Íss er stafurinn einn: liturinn greinir þær); `unlock=None` (foreldrarnir eru hliðið).
- **`RuneManager.offer(count, rng, allowed=None, source=None)`** (`allowed` og forgangur nýopnaðrar rúnar í sæti 0 eru úr V21), í þessari röð: (1) hlið og forgangur V21; (2) `RUNE_NEEDS`: Týr og Íss sleppt ef vopnið hefur enga melee-grunnárás (`"arc" not in WEAPONS[wid]["lmb"]`: Slöngva, síðar Bogi); (3) venjulegur dráttur eins og nú; (4) Gjöf: `count` + 1 ef `source in ("rune_stone", "boss")`; (5) bandrúnarsæti, aðeins steinn og Boss: ef Sunna á báða foreldra einhverrar bandrúnar sem hún á ekki dregur eigin slembiröð `Random(mix_seed(seed, hæð) ^ salt ^ n)` (n = teljari tilboða í runinu) með líkum 0,5 hvort ein þeirra (jafnar líkur) komi í sæti 0 (sæti 1 ef sæti 0 er forgangsrún V21); sé venjulega tilboðið tómt fyllir bandrún það alltaf (viðbót ritara). Án `world` og án nýju reglnanna eru köllin á `rng` nákvæmlega eins og nú.
- Krókar í kóða sem er til (sjálfgildi = gildið í dag): `Weapon._swing` margfaldar bil með `stat("melee_interval_mult", 1.0)`; `Weapon.crit(special=False)` les `special_crit_chance` (grunnur `crit_chance`) í öllum fjórum sérárásum; `Brazier.interact` les `stat("brazier_cost", …)`; `HailRune`, `NeedRune`, `HarvestRune` lesa `hail_radius`, `need_hp`, `harvest_heal`, `harvest_oil` gegnum `world.stat` (gerviheimur án `stat`: grunngildið); `Lantern.min_radius_frac = 0.0`; `CollisionSystem.damage_mods` (listi falla `fn(target) -> margfaldari`, tómur sjálfgefið) margfaldast við `vulnerable` í `deal_damage`; `RuneChoiceState` og `_t_runes` í `tools/teacher_doc/facts.py`: nafn rarity úr `strings.RARITY_NAMES.get(r, strings.BANDRUNE["rarity"])`; `card_x[4]` fyrir fjögur spjöld; `Player.take_damage` (`entities/player.py:240–241` og `:252–253`) setur `iframes_ms` og `hurt_ms` á `self.stat("iframes_ms", PLAYER["iframes_ms"])` og blikkið (`:94`) reiknar frá sama gildi (geymt í `self._hurt_total_ms`), svo Elgur lengir i-frames í raun.

**Skrár.**

<!-- skrar
N solhvorf/content/packs/v23_runir.py
N solhvorf/runes/v23_runir.py
N solhvorf/addons/v23_runir.py
N solhvorf/scenes/v23_runir.py
N tests/test_v23_runir.py
B solhvorf/runes/manager.py
B solhvorf/runes/special.py
B solhvorf/combat/weapons.py
B solhvorf/combat/collision.py
B solhvorf/entities/lantern.py
B solhvorf/entities/props.py
B solhvorf/states/rune_choice.py
B tools/teacher_doc/facts.py :: _t_runes les strings.RARITY_NAMES.get(r, strings.BANDRUNE["rarity"])
S solhvorf/ui/layout.py :: RUNE_CHOICE["card_x"][4] = (10, 330, 650, 970)
S solhvorf/states/run.py :: open_rune_choice sendir source=source áfram í offer
S solhvorf/states/run_rooms.py :: roll_reward: if rng.random() >= self.stat("reward_chance", WAVES["reward_chance"]); _update_shadow: if self._shadow_ms >= self.stat("shadow_delay_ms", LAMP["shadow_delay_ms"]) - _TIMER_EPS_MS
S solhvorf/entities/player.py :: take_damage setur iframes_ms og hurt_ms = self.stat("iframes_ms", PLAYER["iframes_ms"]); hurt_blink_hidden reiknar frá sama gildi
T tests/expected_counts.py :: runes 18 -> 36
T tests/expected_counts.py :: runes_half 9 -> 18
T tests/expected_counts.py :: addon_names (listinn eftir bylgju 4) -> + "v23_runir"
-->

- Nýjar: efniseiningin, klasarnir, tick-viðbótin, senurnar og prófin.
- Breyttar (pakkinn á þær í bylgjunni): `runes/manager.py`, `runes/special.py`, `combat/weapons.py`, `combat/collision.py`, `entities/lantern.py`, `entities/props.py` (setur líka inn orðréttan kóðabút V24 í `Chest.interact`; aðrir bútar í skrár V23 fara til samsetningar), `states/rune_choice.py`, `tools/teacher_doc/facts.py` (ein lína).
- Sameiginlegar (kóðabút skilað): `ui/layout.py` (ein lína), `states/run.py` (ein lína), `states/run_rooms.py` (tvær orðréttar línur; V25 á skrána og setur þær inn; V24 skilar sömu `shadow_delay_ms`-línu), `entities/player.py` (þrjár línur; enginn eigandi í bylgju 5: samsetning).

**Próf sem breyta væntu gildi.**
- `tests/test_runes.py::test_all_18_runes_have_classes`, `tests/test_p15_screens.py::test_all_18_card_texts_fit_inside_card`, `tests/test_state_stack.py::test_offer_with_one_left_shows_one_card_and_none_opens_nothing` (`len(run.ctx.runes)`): 18 → 36, því 8 fornrúnir og 10 bandrúnir bætast í `RUNES`. Mengi `StatRune` helst.
- `tests/test_teacher_doc_facts.py::test_runes_half` (9 + 9 → 18 + 18) og `::test_runes_rarity_and_combined` (`_check_table(t2, 9)` → 18): rúnataflan í kennaraskjalinu tvöfaldast, og bandrúnir fá „Bandrún“ í dálkinn Rarity (breytingin í `facts.py`). `tests/test_p26_perf.py::test_inapplicable_addons_draw_nothing` (`ALL`, lykill `addon_names`): + `"v23_runir"`.
- Standast óbreytt: `test_rarity_distribution_60_30_10` (band er ekki í vægi), `test_strings_runes_and_rarity_names`, `test_offer_with_17_taken_gives_one` (skráningarröðin), `test_draw_glyph_*` (öll tákn innan 4 × 6).

**Viðmið.**
- `tests/test_v23_runir.py`: `test_registration_order_and_band_never_drawn` (10 000 tilboð án foreldra: engin bandrún); `test_bandrune_slot_rate` (foreldrar átt: 0,5 ± 0,05 yfir 2000 tilboðum; aldrei hjá Huldukonu; mest ein per tilboð); `test_offer_skips_melee_runes_without_melee` (Slöngva: Týr og Íss aldrei í 2000 tilboðum; Atgeir: boðnar); `test_offer_unchanged_without_new_rules` (sama röð og afrit af reikniriti v2.2 með sama `rng`); eitt próf per rún og bandrún með tölunum í töflunum og að áhrifin hverfi í `on_remove`; `test_gjof_four_boss_cards_fit_screen`; Dagur, Sólbruni og Hrímhagl prófuð á ALVÖRU hæð (eldstæði í alvöru herbergi, 600 rammar); `test_elgur_iframes_1200_and_blink` (`player_hit` með Elg: i-frames og blikk 1200 ms; án Elgs 800); `test_elgur_push_never_through_wall_or_locked_door` (ALVÖRU hæð: verur við læstar dyr og í horni bardagaherbergis, 200 endurtekningar: staða veru aldrei á vegg-tile og alltaf í sama herbergi); `test_ing_set_beats_lower_base` (grunngildi 0,15 eins og Skammdegi 4: Ing gefur samt verðlaun eftir hvert herbergi). Próf á stillanlegum tölum lesa þær úr `RUNES[id]` og `BANDRUNES` (ekki bókstaf), svo stilling V47 breytir engu prófi; aðeins reglur (1 eða 2 damage, viðvörun ≥ 400 ms, líkur 0–1) eru bókstafir.
- `python main.py --smoke 30000 --smoke-report --invariants` og `--smoke 30000 --fresh` skila 0; 20 000 skrefa þekjuprófið stenst.
- Senur `rune_choice_bandrun`, `rune_choice_four`, `runes_26_sheet` (öll 36 tákn í lit sínum); benchmark ≤ 16,6 ms með Sólbruna og 14 óvinum.
- Þarf mannlega prófun: jafnvægi Sólbruna, Skelfis og Dags; hvort bandrúnartáknin lesast í HUD.

**Ekki hluti af pakkanum.** Opnanirnar og tilkynning þeirra (V21); hljóð; HUD-útlit (rúnareitirnir átta duga, bandrún telst rún); stilling talna eftir bot (V47).

**Skorið fyrst innan pakkans.** Gjöf (eina rúnin sem þarf fjögur spjöld) og bandrúnirnar Miðnætursól, Skelfir og Banaskot: þá fellur breytingin á `entities/lantern.py`, `combat/collision.py` og `crit` niður og sjö bandrúnir standa eftir.

### V24 · Krossgötur

**Bylgja 5 · stærð M · úr: C3 · þarf á undan: V03, V21**

**Markmið.** Fyrsta ákvörðunin í leiknum með varanlegum kostnaði: milli hæða velur leikmaður gjöf sem fylgir kvöð á næstu hæð, eða að þegja. Tvær hæðir í sama runi verða ólíkar og val milli afls og áhættu bætist við („vilja annað run strax“, „nýtt í tíunda runi“: 6 × 7 = 42 samsetningar).

**Hvað verður til.**

- **Hvenær:** þegar Sunna notar stigann eftir Boss 1. og 2. hæðar (á eftir rúnavalinu; ekki eftir Grýlu) opnast `CrossroadsState` í stað hæðaskiptanna. Viðbótin `addons/v24_krossgotur.py` vefur `on_use` stigans (`run.stairs()`, athugað í `update`), svo `run.next_floor()` sem próf og smoke kalla beint á skiptir áfram um hæð í einu skrefi. **Regla fyrsta runs** (viðbót ritara, sama regla í V25, V29, V32, V34, V35): Krossgötur koma aðeins ef vistunin á minnst eitt lokið run (`save_data["run_history"]` ekki tómt); próf sem nota nýja vistun og ganga niður stigann (`test_m6_stairs_after_victory_lead_to_floor_2`) haldast þá óbreytt. Smoke fær Krossgötur frá öðru runi.
- **Spilin:** tvö spil, hvort með einni gjöf og einni kvöð, dregin úr opnum gjöfum og kvöðum (`gate_of(game).allowed("kvod", ids)`, V21; kvaðirnar tvær skráðar með `reg.unlock("kvod", id, "boli_slain", nafn)`) með eigin slembiröð `Random(mix_seed(seed, hæð) ^ CROSSROADS["salt"])`, `salt = 0xC055`; spilin tvö hafa ólíka gjöf og ólíka kvöð. Þriðji kosturinn er alltaf „Þegja til dögunar“. Lokist yfirlagið án vals (Esc, eða smoke-tikkið poppar það) gildir „Þegja“ og hæðaskiptin fara fram.
- **Kvöðin** gildir út NÆSTU hæð og hverfur við hæðina þar á eftir. Hún sést sem tákn (6 × 6 grid teiknað ×2, 12 × 12 á skjá, á 2 px neti V13, með `draw_screen` viðbótarinnar) undir galdrastöfunum í HUD og sem borði í byrjun hæðar: `"Kvöð: {name}. {text}"` (`hud.banner`).

| Gjöf | Nafn | Áhrif | Texti á spjaldi (orðréttur) | `unlock` |
|---|---|---|---|---|
| `hjarta` | Hjartagull | +2 hámarkslíf (mest `PLAYER["hp_cap"]` 10) og full lækning, strax | +2 hámarkslíf og full lækning. | None |
| `run` | Kefli álfanna | `open_rune_choice(3, source="crossroads", can_skip=False)` strax; hæðaskiptin á eftir | Veldu eina rún af þremur strax. | None |
| `blad` | Álfablað | Rauðskinnublað við fætur Sunnu í byrjun næstu hæðar (`staves.drop_page(pos)`) | Blað úr Rauðskinnu bíður þín á næstu hæð. | None |
| `silfur` | Álfagull | +60 silfur (`ctx.silver`, `silver_changed`) | +60 silfur. | None |
| `lysi` | Lýsiskútur | Lampinn fylltur strax; `barrel_oil` +15 á næstu hæð | Lampinn fylltur og tunnur gefa +15 lýsi á næstu hæð. | None |
| `afl` | Álfastál | `damage_bonus` +0,20 á næstu hæð | +20% damage á næstu hæð. | None |

| Kvöð (næsta hæð) | Nafn | Áhrif | Texti (orðréttur) | `unlock` |
|---|---|---|---|---|
| `nattmyrkur` | Náttmyrkur | `drain_mult` × 1,5 | Lýsið brennur 50% hraðar. | None |
| `mannfagnadur` | Mannfagnaður | `fight_budget` +3 í hverju venjulegu bardagaherbergi (krókur V21 í `WaveDirector.start`, aðeins án Elite) | Fleiri óvinir í hverjum bardaga. | None |
| `villuljos` | Villuljós | `Minimap.blind = True`: kortið (lítið, Tab og pása) sýnir aðeins rammann; Vegvísir og Draumstafur óvirk | Kortið sýnir ekkert á þessari hæð. | None |
| `brothaett` | Brothætt | `max_hp` −2 í byrjun hæðar (minnst 2; líf klemmt án `player_hit`), +2 aftur í byrjun þeirrar næstu (engin lækning) | −2 hámarkslíf á þessari hæð. | `boli_slain` |
| `gustur` | Gustur | Eldstæði sem kviknar á hæðinni slokknar (`snuff()`) 20 000 ms síðar | Eldstæði slokkna 20 sekúndum eftir að þú kveikir. | `boli_slain` |
| `tollur` | Tollur | `merchant_price_mult` × 2 (allar vörur Huldukonunnar); `chest_silver_mult` 0 | Huldukonan tvöfaldar verð og kistan gefur ekkert silfur. | None |
| `eltur` | Eltur | `shadow_delay_ms` × 0,5 (8000 → 4000; með Perð V23 × 1,5: 6000); lýsi lækkað í 60 í byrjun hæðar ef það er meira | Skuggabaldur kemur fyrr og lampinn byrjar í 60. | None |

- Frávik: kvöðin `skammdegi` úr úttektinni heitir `nattmyrkur` / „Náttmyrkur“, því Skammdegi er heiti erfiðleikastiganna (V26). Gjafirnar `run` og `blad` heita „Kefli álfanna“ og „Álfablað“ (viðbót við lagfæringu), svo þær heiti ekki það sama og nestið Rúnakefli og Rauðskinnublað (V43) í Sagnakveri, tölfræði og textalista. Kvaðir 4–5 í röð úttektarinnar (`brothaett`, `gustur`) eru þær sem opnast (C1, færsla 8).
- **„Þegja til dögunar“:** engin gjöf, engin kvöð, +1 líf (`player.heal(1)`). Texti: „Þú situr kyrr og svarar engu. +1 líf.“
- **Skjárinn** `states/crossroads.py`, sama snið og `states/event.py` (yfirlag ofan á RunState, `can_open_overlay`): titill „KROSSGÖTUR“; lína „Álfarnir koma úr öllum áttum. Sá sem þiggur geldur þess.“; tvö spjöld (gjöf efst í gulllit, kvöð neðst í `UI["text_dim"]`, aldrei rautt: kvöð er ekki árás); þriðji hnappur „Þegja til dögunar“; ábending „[1] [2] velja · [3] þegja · [Esc] þegja“. Allir textar viðbót ritara nema heitin í úttektinni.
- Tölurnar í `CROSSROADS` í efnisskránni (`gifts`, `curses` með tölunum að ofan, `salt`, `curse_icon_pos`); textarnir í `strings.CROSSROADS`; tákn kvaðanna sjö (6 × 6, teiknuð ×2) og álfsins (16 × 16) í `EXTRA_SPRITES`. „a → b“ í töflunum þýðir margföldun (b/a) nema `set` eða `+` sé skrifað (4. kafli).

**Skrár.**

<!-- skrar
N solhvorf/content/packs/v24_krossgotur.py
N solhvorf/world/crossroads.py
N solhvorf/addons/v24_krossgotur.py
N solhvorf/states/crossroads.py
N solhvorf/scenes/v24_krossgotur.py
N tests/test_v24_krossgotur.py
B solhvorf/states/merchant.py
B solhvorf/ui/minimap.py
S solhvorf/states/run_rooms.py :: _update_shadow: if self._shadow_ms >= self.stat("shadow_delay_ms", LAMP["shadow_delay_ms"]) - _TIMER_EPS_MS (sama lína og V23)
S solhvorf/entities/props.py :: Chest.interact: silver = round(silver * player.stat("chest_silver_mult", 1.0)) (V23 setur inn)
T tests/expected_counts.py :: addon_names + "v23_runir" -> + "v24_krossgotur"
-->

- Nýjar: `world/crossroads.py` (hrein gögn og dráttur: `draw_cards(seed, biome_index, open_gifts, open_curses) -> [(gift, curse), (gift, curse)]`), viðbótin (beitir gjöf og kvöð með `modify_stat` og `on_floor`, vefur stigann, teiknar táknið), skjárinn, sena og próf.
- Breyttar (pakkinn á þær í bylgjunni): `states/merchant.py` (`cost()` skilar `int(MERCHANT[kind]["cost"] * run.stat("merchant_price_mult", 1.0) + 0.5)`; sami lykill og Skammdegi 9 í V26; V24 setur líka inn orðréttan kóðabút V26 um `heart_heal` í `buy` og `heart_desc`), `ui/minimap.py` (`blind`).
- Sameiginlegar (kóðabút skilað): `states/run_rooms.py` (ein orðrétt lína; V25 á skrána og setur hana inn), `entities/props.py` (ein orðrétt lína; V23 á skrána og setur hana inn).

**Próf sem breyta væntu gildi.** `tests/test_p26_perf.py::test_inapplicable_addons_draw_nothing` (`addon_names`): + `"v24_krossgotur"`. Standast óbreytt: `tests/test_state_stack.py::test_budget_follows_walking_order_not_index` (6/7/8/9 án kvaðar), allar prófanir sem kalla á `run.next_floor()` eða `run._do_next_floor()` og `test_m6_stairs_after_victory_lead_to_floor_2` (ný vistun: engar Krossgötur).

**Viðmið.**
- `tests/test_v24_krossgotur.py`: `test_draw_cards_deterministic_and_distinct` (sama seed og hæð → sömu spil; 1000 seeds: gjafir og kvaðir spjaldanna tveggja ólíkar; öll 6 og 7 koma fyrir); `test_locked_curses_never_drawn_with_gating` (`gating=True`, ný vistun: aldrei `brothaett` né `gustur` í 1000 dráttum); eitt próf per gjöf og per kvöð á ALVÖRU hæð: gildir á næstu hæð og er horfið á hæðinni þar á eftir (t.d. `mannfagnadur` valin eftir Boss 1: budget 2. hæðar 10/11/12/13 → 13/14/15/16 og 3. hæðar óbreytt 14/15/16/17; `tollur`: lýsisflaska kostar 40); `test_first_run_has_no_crossroads` (ný vistun: stiginn skiptir um hæð); `test_stairs_open_crossroads_after_one_finished_run`; `test_closing_without_choice_is_silence` (Esc og `stack.pop()`: +1 líf og hæðaskipti); `test_no_crossroads_after_gryla`; `test_tollur_and_skammdegi_share_price_key` (`merchant_price_mult` × 2 og × 1,25: lýsisflaska 20 → 50, hjarta 30 → 75, námundað `int(x + 0,5)`); `test_brothaett_is_not_a_hit` (engin `player_hit`, `hearts_lost` óbreytt); `test_curse_icon_6x6_on_2px_grid`.
- Próf á stillanlegum tölum lesa þær úr `CROSSROADS[...]` (ekki bókstaf), svo stilling V47 breytir engu prófi; aðeins reglur eru bókstafir.
- `python main.py --smoke 30000 --smoke-report --invariants` og `--smoke 30000 --fresh` skila 0; 20 000 skrefa þekjuprófið stenst.
- Senur `crossroads_cards` (spjöldin og „Þegja“) og `crossroads_hud` (tákn kvaðar undir stöfunum og borðinn).
- Þarf mannlega prófun: hvort kvaðirnar `nattmyrkur` og `eltur` ofan á bruna lampans eru sanngjarnar; hvort val milli spjaldanna er raunverulegt.

**Ekki hluti af pakkanum.** Opnun kvaðanna (V21 framfylgir `unlock`); nýtt hljóð (yfirlagið notar UI-hljóðin sem eru til); jafnvægisstilling (V47).

**Skorið fyrst innan pakkans.** Kvaðirnar `villuljos` og `tollur` (einu sem þurfa breytingu á skrám sem eru til, `ui/minimap.py`, `states/merchant.py` og `entities/props.py`); þá eru fimm kvaðir og 30 samsetningar.

### V25 · Elite-afbrigði með reglu (3 → 9)

**Bylgja 5 · stærð M · úr: C5 · þarf á undan: V03, V21**

**Markmið.** Elite hættir að vera stærri útgáfa af veru sem leikmaður hefur drepið tíu sinnum: hver hæð á þrjá nafngreinda Elite, hver með eina reglu úr sögunni og borða sem segir hana þegar hurðirnar læsast. Lagar að Elite brýtur stoð 3 („verurnar eru reglurnar“) og gefur 27 samsetningar Elite í runi í stað einnar („nýtt í tíunda runi“, „skilja án leiðbeininga“).

**Hvað verður til.**

| Hæð | id | Nafn | Grunnur (`enemy_id`) | Regla (tölur) | Borði orðréttur | `unlock` |
|---|---|---|---|---|---|---|
| 1 | `mori` | Móri (til) | Draugur | Fylgja ættarinnar: tveir Draugar koma með honum (fylgdarmenn, sjá að neðan); hvor rís aftur 6000 ms eftir dauða (800 ms spawn-viðvörun) meðan Móri lifir; þegar Móri fellur hverfa þeir | Móri · draugarnir rísa meðan hann stendur | None (sjálfgildi) |
| 1 | `eyvindur` | Fjalla-Eyvindur | Útilegumaður | Eftir hvert kast stekkur hann 70 px til hliðar (lóðrétt á Sunnu, aldrei í vegg); kastar 3 steinum í 20° blævæng (viðvörun 600 ms eins og nú) | Fjalla-Eyvindur · fóthvatastur allra | `first_night` |
| 1 | `tilberamodir` | Tilberamóðir | ný, kyrrstæð, HP 70, radíus 8 | Sendir Tilbera á 5000 ms fresti (fylgdarmenn, mest 2 á lífi; hverfa þegar hún fellur); Tilberi sem kemst til hennar með stolið lýsi læknar hana um 20. Slær frá sér innan 30 px: hringur r 28, 600 ms, 1 dmg | Tilberamóðir · tilberarnir færa henni þýfið | `thief_caught` |
| 2 | `vatnanykur` | Vatnanykur (til) | Nykur | Sá sem snertir hann festist: áhlaup sem hittir ber Sunnu með sér að veggnum (2 dmg eins og nú; hreyfingin með `move_circle`, stöðvast við vegg og læstar dyr og aldrei út úr herberginu); Dash losar | Vatnanykur · sá sem snertir hann festist | None (sjálfgildi) |
| 2 | `myvatnsskotta` | Mývatns-Skotta | Skotta | Kuldaskýið eltir Sunnu á 20 px/s meðan það lifir; `blink_cd_ms` 4000 → 2000 | Mývatns-Skotta · kuldinn eltir þig | `knitting` |
| 2 | `finngalkn` | Finngálkn | Skoffín | Augnaráðið sópar 40° á 600 ms (viðvörun: rauður geiri, 900 ms). Blossi innan 80 px meðan það miðar: vankað 2000 ms og 40 damage | Finngálkn · þolir ekki spegilmynd sína | `untouched` |
| 3 | `leppaludi` | Leppalúði (til) | Hurðaskellir | Latur: skellir tvisvar (400 ms á milli, með 400 ms hringviðvörun; radíus 56, svo 76), hvílir 2000 ms og tekur × 2 damage á meðan | Leppalúði · latur eftir tvö skelli | None (sjálfgildi) |
| 3 | `giljagaur` | Giljagaur | Stúfur (`hp_mult` 4) | Felur sig í gili og laumast að (einkenni hans í þjóðsögunni; V26 stig 2 notar sama einkenni): meðan hann stendur kyrr á gólf-tile við vegg eða súlu sem ljós lampans nær ekki til er hann ósýnilegur (teiknar ekkert, ekki heldur augu) og ósæranlegur, mest 6000 ms í senn (I11, V06). Komi Sunna innan 96 px, lýsi lampinn á gilið eða líði 6000 ms kemur hann fram: 700 ms viðvörun (rauður hringur r 22 þar sem Sunna stóð), stekkur og bítur (1 dmg); svo sýnilegur og særanlegur í 2500 ms og hleypur í næsta gil utan ljóss, mest 160 px (viðbót við lagfæringu: tölurnar) | Giljagaur · hann leynist í gilinu og stekkur fram (viðbót við lagfæringu) | `floor3` |
| 3 | `gattathefur` | Gáttaþefur | ný, HP 60, hraði 45, radíus 7 | Innsog í 60° geira, 90 px (700 ms, EKKI rautt, meiðir ekki) dregur Sunnu 60 px að honum (`move_circle`, stöðvast við vegg og læstar dyr); svo bit: hringur r 24, 400 ms, 2 dmg | Gáttaþefur · þefar þig uppi | `solstice` |

- Allir: HP × `ELITE_VARIANTS[id]["hp_mult"]` (sjálfgildi 2,2 eins og `ELITE["hp_mult"]`, sem er óbreytt; Giljagaur 4), stærð × 1,25, gyllt útlína, 15 silfur, hjarta og Rauðskinnublað eins og nú. Borðarnir eru viðbót ritara nema borði Móra (úr úttekt).
- **Fylgdarmenn** (Draugar Móra, Tilberar Tilberamóður): EKKI í `director.enemies` né budget; skráðir í `ctx.escorts`, spawnaðir með `run.spawn_enemy` og merktir `extra = True` (invariant I10 undanskilur þá, V26). Þegar Elite-veran fellur, eða herbergið er hreinsað, hverfa þeir án herfangs eins og verur varðhundsins (V02: `alive = False`, ekkert `enemy_killed`, ekkert loot).
- **Regluspjöld:** Tilberamóðir og Gáttaþefur eru skráð með `reg.enemy(..., card=(titill, lína))` (V03, V10); textann skrifar aðallotan í efnisskjal pakkans (ákvörðun notanda um texta).
- **Klasar:** einn klasi á Elite. Afbrigði veru sem er til er undirklasi hennar og HELDUR `enemy_id` grunnverunnar (svo `cfg`, sprite, tölfræðin `kills_by_enemy` og próf sem lesa `enemy_id == "draugur"` standast) og fær `variant_id`; tölur reglunnar í `ELITE_VARIANTS[variant_id]`. Tilberamóðir og Gáttaþefur eru nýjar verur skráðar með `reg.enemy(...)` (`threat` 0, í engu pool, `biome` 1 og 3) með eigið grid (24 × 24 og 16 × 16 í `EXTRA_SPRITES`); hinir nota grid grunnverunnar. `ELITE_CLASSES = {variant_id: klasi}` er sér tafla, ekki í `ENEMY_CLASSES`.
- **Spawn:** `RunState.spawn_enemy(enemy_id, pos, elite)` notar `ELITE_CLASSES[enemy_id]` þegar `elite` og `enemy_id` er afbrigði, annars `ENEMY_CLASSES` eins og nú (próf sem spawna `"draugur"` með `elite=True` fá áfram grunnklasann).
- **Val:** `solhvorf/world/variety.py` (nýtt, notað líka af V29, V32, V34, V35): `variety_on(game)` er satt þegar vistunin á minnst eitt lokið run (`run_history` ekki tómt); `pick(seed, hæð, salt, kostir, vægi=None)` dregur með `Random(mix_seed(seed, hæð) ^ salt)`. `RunState.floor_elite()` skilar afbrigði hæðarinnar, reiknað einu sinni í `load_floor` og geymt í `ctx`: sjálfgildið (`mori`, `vatnanykur`, `leppaludi`) nema `variety_on`; þá jafnt úr sjálfgildinu og opnum afbrigðum hæðarinnar (`gate_of(game).allowed("elite", ids)`, V21; `salt = 0xE117E`), og nýopnað afbrigði (`fresh("elite")`) gengur fyrir. Afbrigðin sex eru skráð með `reg.unlock("elite", id, afrek, nafn)` (líka Tilberamóðir og Gáttaþefur, sem `reg.enemy` skráir með `unlock=None`). Regla sjálfgildanna þriggja gildir alltaf, líka í fyrsta runi (frávik frá S16, skráð: reglur sjálfgefnu Elite-anna þriggja gilda frá fyrsta runi, svo Elite brjóti ekki stoð 3 í fyrstu kynnum).
- **Dráp:** `enemy_killed` fær `variant=getattr(self, "variant_id", None)` (`entities/enemies/base.py:271`), svo tölfræði og Sagnakver (V38) geti talið dráp á hverju afbrigði.
- `_start_fight`: `elite_id = self.floor_elite()` í stað `ELITE["names"][hæð][0]`. Budget Elite-herbergis óbreytt (4 / 6 / 8).
- Borðinn: viðbótin `addons/v25_elite.py` hlustar á `doors_locked`; sé herbergið Elite-herbergi: `run.hud.banner(texti)` úr `strings.ELITE_VARIANTS`. Borðinn hverfur strax þegar Elite-veran fellur, hafi hann ekki runnið út (`hud.banner_text = None` ef textinn er borði hennar; viðbót við lagfæringu), svo hreinsun herbergisins sýnir aldrei borða Elite óháð tímasetningu.
- Rauðskinnublað (`addons/staves.py`): blaðið fellur þegar `elite` og `enemy_id` er `ELITE["names"][hæð][0]` EÐA grunnvera afbrigðis hæðarinnar (`ELITE_VARIANTS[floor_elite()]["base"]`). `ELITE["names"]` helst óbreytt.

**Skrár.**

<!-- skrar
N solhvorf/content/packs/v25_elite.py
N solhvorf/entities/enemies/v25_elites.py
N solhvorf/entities/enemies/tilberamodir.py
N solhvorf/entities/enemies/gattathefur.py
N solhvorf/world/variety.py
N solhvorf/addons/v25_elite.py
N solhvorf/scenes/v25_elite.py
N tests/test_v25_elite.py
B solhvorf/states/run_rooms.py
B solhvorf/addons/staves.py
S solhvorf/states/run.py :: spawn_enemy velur ELITE_CLASSES[enemy_id] þegar elite og enemy_id er afbrigði; load_floor reiknar ctx-gildi floor_elite()
S solhvorf/entities/enemies/base.py :: enemy_killed fær variant=getattr(self, "variant_id", None)
T tests/expected_counts.py :: addon_names + "v24_krossgotur" -> + "v25_elite"
-->

- Nýjar: efniseiningin, níu klasar (sjö undirklasar í `v25_elites.py`, tvær nýjar verur), `world/variety.py`, borðaviðbótin, sena, próf.
- Breyttar (pakkinn á þær í bylgjunni): `states/run_rooms.py` (V25 á skrána í bylgju 5 og setur sjálfur inn orðréttu línurnar tvær frá V23, V24 og V26: `reward_chance` og `shadow_delay_ms`), `addons/staves.py`.
- Sameiginlegar (kóðabút skilað): `states/run.py` (tvær línur), `entities/enemies/base.py` (ein lína; enginn eigandi í bylgju 5: samsetning).

**Próf sem breyta væntu gildi.** `tests/test_p26_perf.py::test_inapplicable_addons_draw_nothing` (`addon_names`): + `"v25_elite"`. Standast óbreytt: `tests/test_state_stack.py::test_elite_room_spawns_mori_and_breaks_no_seal` (`enemy_id == "draugur"`, HP 53, budget 4; fylgdarmennirnir eru ekki í `director.enemies`, svo summa `threat` er óbreytt, og borðinn er horfinn þegar Móri fellur, svo `banner_text` er það sama fyrir og eftir hreinsun), `::test_m7_floor2_elite_is_vatnanykur` (HP 132), `::test_m7_2_floor3_elite_is_leppaludi` (HP 242), `tests/test_p20_staves.py` (les `ELITE["names"][hæð][0]`), `tests/test_spawner.py::test_elite_in_first_wave_outside_budget`, próf í `tests/test_enemies.py` sem smíða `elite=True` beint á grunnklasann.

**Viðmið.**
- `tests/test_v25_elite.py`: `test_new_save_gets_the_three_defaults` (ný vistun: Móri, Vatnanykur, Leppalúði á 1000 seeds); `test_selection_uniform_when_variety_on` (eitt lokið run, allt opið: hvert afbrigði 1/3 ± 0,05 yfir 3000 seeds per hæð); `test_locked_variants_never_with_gating` (`gating=True`, ekkert opið: aðeins sjálfgildin); eitt próf per reglu í ALVÖRU Elite-herbergi á ALVÖRU hæð (afbrigðið þvingað með `ctx`), t.d. fylgdarmaður Móra rís eftir 6000 ms en ekki eftir dauða Móra, Gáttaþefur dregur Sunnu 60 px ± 2, Leppalúði tekur × 2 í hvíldinni; `test_giljagaur_hidden_untargetable_until_jump` (í gili utan ljóss: engin teikning, `take_damage` hafnað; fram eftir mest 6000 ms eða þegar Sunna er innan 96 px; lampaljós á gilinu kallar hann fram); `test_escorts_vanish_with_elite` (Móri og Tilberamóðir: fylgdarmenn ekki í `director.enemies`, hverfa án herfangs þegar Elite fellur); `test_mori_banner_once_and_gone_before_clear` (borðinn einu sinni við læsingu og horfinn þegar Móri fellur); `test_<hreyfing>_never_through_wall_or_locked_door` fyrir burð Vatnanykurs, innsog Gáttaþefs og stökk Fjalla-Eyvindar (ALVÖRU hæð, Sunna eða veran við læstar dyr og í horni, 200 endurtekningar: staða aldrei á vegg-tile og alltaf í sama herbergi); `test_killed_carries_variant` (`enemy_killed` ber `variant`); `test_new_elites_have_cards` (Tilberamóðir og Gáttaþefur hafa `card`); `test_page_drops_for_every_variant`; `test_variant_damage_1_or_2_and_warnings_400` (öll `damage`- og viðvörunargildi í `ELITE_VARIANTS` og nýju verunum); `test_unlit_new_elites_draw_only_eyes`. Próf á stillanlegum tölum lesa þær úr `ELITE_VARIANTS[id]` (ekki bókstaf), svo stilling V47 breytir engu prófi; aðeins reglur (1 eða 2 damage, viðvörun ≥ 400 ms) eru bókstafir.
- `python main.py --smoke 30000 --smoke-report --invariants` og `--smoke 30000 --fresh` skila 0; 20 000 skrefa þekjuprófið stenst; enginn Elite fer úr herbergi sínu (invariant V06).
- Senur `elite_sheet` (öll níu hlið við hlið, upplýst og óupplýst) og `elite_banner` (borði Móra við læsingu).
- Þarf mannlega prófun: hvort Finngálkn (spegilmynd) og Gáttaþefur (innsog) skiljast af borðanum einum.

**Ekki hluti af pakkanum.** Teiknaðir hreyfirammar (V42); ný hljóð; opnanirnar sjálfar (V21); Elite á Boss-hæðum eða í atburðum.

**Skorið fyrst innan pakkans.** Tilberamóðir og Gáttaþefur (einu Elite sem eru nýjar verur með eigið grid); sjö standa eftir, tveir á 1. og 3. hæð og þrír á 2. hæð.

### V26 · Skammdegi (stig 1–6; 7–13 skorið fyrst)

**Bylgja 5 · stærð L · úr: D3 · þarf á undan: V04, V21**

**Markmið.** Eftir fyrsta sigur opnast Skammdegi: erfiðleikastig þar sem hvert stig bætir EINNI reglu ofan á þær fyrri og hver regla er einkenni eins jólasveins (stoð 3). Sá sem er góður fær ástæðu til að halda áfram eftir sigur, og silfur og vopnaval verða aftur ákvörðun. Þjónar „nýtt í tíunda runi“ og „vilja annað run strax“ (ákvörðun S12).

**Hvað verður til.**

- **Stigin 13** (orðrétt úr D3), öll smíðuð í bylgju 5 (`max_level` 13); stig 7–13 fara aðeins út ef skurðarröð 9. kafla nær lið 8. Engin regla tekur viðvörun af árás eða bætir við damage sem sést ekki. Stig n gildir um öll stig ≥ n.
- **Röð talna:** reglur sem eru tölur breyta GRUNNGILDINU: `RunState.base_stat(name, base)` kallar fyrst `base = skammdegi.value(self.skammdegi_level, name, base)` og beitir svo flíkum, rúnum og viðbótum eins og nú (`states/run.py:566–572`), svo rúnir og stafir leggjast ofan á (Ing `set` 1,0 gefur alltaf verðlaun líka á stigi 4; Bjarkan setur áfram 45). „Nú → þá“ er grunngildið fyrir og eftir. Budget, pool og næsta bylgja fara um króka V21 í `WaveDirector.start` (`addons.modify_stat`), sem eru ekki gegnum `base_stat`.

| Stig | Jólasveinn | Regla | Nú → þá | Útfært með | Skorið |
|---|---|---|---|---|---|
| 1 | Stekkjarstaur (stirður í fótum) | Dash er lengur að hlaðast | cooldown ×1,15 (900 → 1035 ms) | grunngildi `dash_cd_mult` 1,0 → 1,15 | nei |
| 2 | Giljagaur (felur sig í giljum; sama einkenni og Elite-afbrigðið í V25) | fleiri bíða í fyrirsát | budget +1 í hverju bardagaherbergi (6–9 → 7–10, 10–13 → 11–14, 14–17 → 15–18) | `modify_stat("fight_budget")` +1 (krókur V21; ekki Elite) | nei |
| 3 | Stúfur | Stúfar um allt fjall | Stúfur (þrír saman) bætist í pool 1. og 2. hæðar með vægi 2 | `modify_stat("fight_pool")` (krókur V21), á eftir óvættavali V29 | nei |
| 4 | Þvörusleikir | minna eftir í pottinum | verðlaun eftir herbergi 30% → 15% | grunngildi `reward_chance` × 0,5 | nei |
| 5 | Pottaskefill | skafið innan úr tunnunum | lýsistunna 30 → 20 (Bjarkan setur áfram 45) | grunngildi `barrel_oil` × 2/3 | nei |
| 6 | Askasleikir | tómir askar | hjörtu lækna 1 í stað 2 (verðlaun, Elite, Huldukonan) | grunngildi `heart_heal` → `max(1, gildi // 2)` | nei |
| 7 | Hurðaskellir | hurðir skella fyrr | næsta bylgja þegar ≤ 4 lifa (var ≤ 2) | `modify_stat("next_wave_alive")` → 4 (krókur V21) | við skurð #8 |
| 8 | Skyrgámur | saddir og sælir | Bossar +20% HP (900 / 1250 / 1750 → 1080 / 1500 / 2100) | grunngildi `boss_hp_mult` 1,0 → 1,2 (lesið í `entities/bosses/base.py`) | við skurð #8 |
| 9 | Bjúgnakrækir | krækt úr búrinu | Huldukonan 25% dýrari (20 / 30 / 60 → 25 / 38 / 75) | grunngildi `merchant_price_mult` 1,0 → 1,25 (sami lykill og Tollur V24); námundun í `cost()` V24 (`int(x + 0,5)`) | við skurð #8 |
| 10 | Gluggagægir | gægist á alla glugga | Gluggagægir getur birst á öllum hæðum (var aðeins á 3.) | `plan_glugg` sleppir hæðarskilyrðinu (`addons/haunts.py:140`) | við skurð #8 |
| 11 | Gáttaþefur | finnur lyktina | óvinir í myrkri 40% hraðari (var 25%) | grunngildi `dark_speed_mult` 1,25 → 1,40 (`entities/enemies/base.py:116` les það gegnum `stat`) | við skurð #8 |
| 12 | Ketkrókur | krækir í bitann | lýsi fellur úr óvinum í 12% tilvika (var 20%) | grunngildi `drop_chance` × 0,6 | við skurð #8 |
| 13 | Kertasníkir | eltir kertin | Kertasníkir kemur í alla Boss-bardaga: sá fyrsti eftir 20 s, svo á 25 s fresti, einn í einu | viðbótin kallar á `run.spawn_enemy("kertasnikir", …)` rétt innan við hlið salarins (`extra = True`) | við skurð #8 |

- **Gögn** (efnisskrá, `solhvorf/content/packs/v26_skammdegi.py`): `SKAMMDEGI = {"max_level": 13, "silver_per_level": 0.05, "levels": {1: {...}, …}}` með tölum töflunnar (`max_level` fer í 6 aðeins ef 7–13 eru skorin); strengir `SKAMMDEGI_TEXT[n] = {"name", "epithet", "rule", "change"}` úr töflunni; `PROMPTS["kertin"] = "[E] Kertin"`; `PAUSE["run_info_skammdegi"] = " · Skammdegi {n}"`; `reg.unlock("system", "skammdegi", "solstice", "Skammdegi")`.
- **Afrekin tvö** (pakkinn smíðar kerfið sem `check` les, svo hann skráir þau; V21 skráir 31), með `reg.achievement(id, name, text, check, target, icon)` í þessari röð (32. og 33. afrek, á eftir V21 í hleðsluröð): `skammdegi3` · „Þrír til byggða“ · „Sigraðu Skammdegi 3.“ · `max(meta.skammdegi.best.values(), default=0)` / 3 · tákn `hub_kerti`; `threttandinn` · „Þrettándinn“ · „Sigraðu Skammdegi 13.“ · sama `check` / 13 · tákn `kertasnikir` (heiti, skilyrði og tákn úr töflu V21). `threttandinn` er aðeins skráð þegar `max_level == 13`, svo hvert skráð afrek geti náð `target` (próf V21).
- **`world/skammdegi.py`** (hreint): `level(save) → int` (`meta.skammdegi.selected`, 0 ef kerfið er læst eða lykillinn vantar), `value(level, key, base)`: grunngildi stigsins fyrir tölulyklana í töflunni (og `silver_mult`: + 0,05 × stig, stig 13: +65%); á stigi 0 og fyrir alla aðra lykla skilar það `base` óbreyttu. `RunState.skammdegi_level` er reiknað einu sinni við upphaf runs.
- **`addons/skammdegi.py`** (`order = 90`, föst: á eftir óvættavali V29, `order = 80`, svo Stúfur bætist við EFTIR valið): `modify_stat` aðeins fyrir krókana þrjá (`fight_budget`, `fight_pool`, `next_wave_alive`). Stig 13: teljari í Boss-bardaga (`boss_started` / `boss_defeated`), mest einn lifandi Kertasníkir frá viðbótinni.
- **Raunverulegt pool:** `WaveDirector.start` geymir pool EFTIR króka í `self.pool`, og invariant I10 (V06) ber lifandi verur saman við `run.director.pool` í stað `run.fight_pool()` og undanskilur Elite og verur með `extra = True` (fylgdarmenn V25, Kertasníkir stigs 13, aukaverur V32 og V39), svo `--skammdegi 3` og hærra stöðvist ekki á I10.
- **Opnun og framvinda.** Vistun: `reg.save_default(("meta", "skammdegi"), {"open": 0, "selected": 0, "best": {}})` (`best`: vopn → hæsta stig sigrað). `open` verður 1 þegar V21 tilkynnir `system:skammdegi` (eða strax við sigur ef hliðin eru af); sigur á stigi `selected == open < max_level` hækkar `open` um 1; sigur á stigi ≥ 1 setur `best[vopn] = max(...)`. Sigur er skráður þegar Grýla fellur (`boss_defeated`, `boss_id == "gryla"`), Á UNDAN `run_ended`, svo afrekin `skammdegi3` og `threttandinn` sjá nýja `best` í sama runi (viðbót ritara). Hlustandi `reg.listener("run_ended", …)` (V21) bætir `"skammdegi": n` við nýjustu færslu run-sögunnar þegar n ≥ 1 (færslur á stigi 0 halda 11 lyklum, viðbót ritara). Klemmt: `open` 0–`max_level`, `selected ≤ open`. Ekkert breytist við hleðslu, svo vistanir og senur haldast eins fram að næsta runi.
- **Kertin í baðstofunni** (`hub_features/kertin.py`): hlutur á reitnum `SLOTS["kertin"]` (V21: [E]-staður sunnan við kertisenda borðsins við austurvegginn, þar sem kertið stendur nú), með „[E] Kertin“; virkur aðeins þegar `open ≥ 1` (seed-lína V44 notar sama reit með eigin `HubFeature` eftir fyrsta lokið run meðan `open == 0`; á tómri vistun er baðstofan óbreytt). Í glugganum (`SLOTS["gluggi"]`, 28 px breiður) standa `max_level` (13) smákerti í röð, 1 px hvert með 1 px bili (25 px), í sama lit og kertið sem er til (`hub.py:945-948`), og jafnmörg loga og hæsta stig sem hefur verið sigrað (`max(best)`); sýnilegt langtímamarkmið, og kerti í glugga á jólanótt. Borðið er of lítið fyrir þau ásamt aski V43. Spjaldið (rammi Ömmu, `layout.AMMA`): `max_level` kerti í röð (logandi = sigrað), A/D velur 0 til `open`, valið vistast strax; texti valins stigs: „Stig {n} · {name}“, reglan, „{change}“ og „Laun: +{pct}% silfur“; stig 0: „Venjuleg nótt“ (viðbót ritara). Tvær neðstu línur spjaldsins eru auðar fyrir seed-innslátt V44. Dyrnar byrja run strax eins og nú, með síðasta vali.
- **Vopnakistan** sýnir hæsta stig hvers vopns („Skammdegi {n}“ hægra megin í línunni, `weapon_row_rect(i)`) gegnum `draw_panel_overlay("weapons", …)`.
- **Í runi:** lína pásunnar fær „ · Skammdegi n“ á stigi ≥ 1; HUD er ósnert. Tölfræðin sýnir stigið í úrslitadálki run-sögunnar („Sigur · 3“).
- **Smoke:** `--smoke` notar stig 0. Nýr rofi `--skammdegi N` með `--smoke`: vistunin í minni fær `open = selected = N` áður en keyrslan hefst.

**Skrár.**

<!-- skrar
N solhvorf/content/packs/v26_skammdegi.py
N solhvorf/world/skammdegi.py
N solhvorf/addons/skammdegi.py
N solhvorf/hub_features/kertin.py
N solhvorf/scenes/v26_skammdegi.py
N tests/test_v26_skammdegi.py
S solhvorf/states/run.py :: base_stat byrjar á base = skammdegi.value(self.skammdegi_level, name, base); skammdegi_level reiknað við upphaf runs
S solhvorf/states/run_rooms.py :: roll_reward: if rng.random() >= self.stat("reward_chance", WAVES["reward_chance"]) (sama lína og V23; V25 setur inn)
S solhvorf/states/run_feel.py :: hjarta sem er tekið upp læknar int(self.stat("heart_heal", amount))
S solhvorf/states/merchant.py :: buy: player.heal(int(run.stat("heart_heal", MERCHANT["heart"]["hp"]))); heart_desc sýnir sama gildi (V24 setur inn)
S solhvorf/states/pause.py :: run_info fær PAUSE["run_info_skammdegi"] á stigi ≥ 1
S solhvorf/states/stats.py :: úrslitadálkurinn fær „ · {n}“ þegar færslan hefur skammdegi ≥ 1
S solhvorf/world/spawner.py :: WaveDirector.start geymir pool eftir króka í self.pool
S solhvorf/qa/invariants.py :: I10 ber saman við run.director.pool og undanskilur Elite og extra = True
S solhvorf/entities/bosses/base.py :: max_hp = int(round(cfg["hp"] * world.stat("boss_hp_mult", 1.0)))
S solhvorf/entities/enemies/base.py :: myrkurhraði les world.stat("dark_speed_mult", LAMP["dark_speed_mult"]) (:116)
S solhvorf/addons/haunts.py :: plan_glugg sleppir hæðarskilyrðinu á Skammdegi 10 (:140)
S main.py :: rofinn --skammdegi N (aðeins með --smoke)
T tests/expected_counts.py :: addon_names + "v25_elite" -> + "skammdegi"
T tests/expected_counts.py :: achievements 31 -> 33
T tests/expected_counts.py :: achievement_ids 31 id -> 33 id
-->

- Nýjar: efnispakkinn (með afrekunum tveimur), hreina einingin, viðbótin, eiginleiki baðstofunnar, sena og próf.
- Breyttar (pakkinn á þær í bylgjunni): engar skrár sem eru til.
- Sameiginlegar (kóðabút skilað): `states/run.py`, `states/run_feel.py`, `states/pause.py`, `states/stats.py`, `world/spawner.py`, `qa/invariants.py`, `entities/bosses/base.py`, `entities/enemies/base.py`, `addons/haunts.py`, `main.py` (enginn eigandi í bylgju 5: samsetning); `states/run_rooms.py` (orðrétt lína; V25 setur inn) og `states/merchant.py` (orðréttar línur; V24 setur inn). Línurnar fyrir stig 7–13 (`boss_hp_mult`, `dark_speed_mult`, `plan_glugg`) eru merktar svo þær falli út með stigunum.

**Próf sem breyta væntu gildi.** `tests/test_p26_perf.py::test_inapplicable_addons_draw_nothing[test_room]` (`addon_names`): + `"skammdegi"` (ný viðbót `addons/skammdegi.py`; hún teiknar ekkert í prufuherbergi). Talnaskráin: `achievements` og `achievement_ids` 31 → 33 (`skammdegi3`, `threttandinn` aftast); prófin sem lesa lyklana (skjár afreka, ólík tákn, röð og markgildi) ná yfir afrekin tvö án annarrar breytingar. Engin T-lína fyrir `history_keys`: lykillinn `skammdegi` fer aðeins í færslur á stigi ≥ 1, svo væntanleg færsla prófsins (stig 0, 11 lyklar) breytist ekki. Annars engin: á stigi 0 eru pool 2. og 3. hæðar, budget, HP Bossa, verð, „mest 14 á lífi“ og 11 lyklar run-sögu óbreytt; föstu prófin gilda EKKI á stigi ≥ 1 og nýju prófin segja það berum orðum í docstring. `tests/test_p15_screens.py::test_pause_four_buttons_in_order` er ósnert (aðeins textinn breytist, og aðeins á stigi ≥ 1). `tests/test_stats.py::test_history_entry_keys_and_values` stenst (stig 0).

**Viðmið.**

- `tests/test_v26_skammdegi.py`: `test_level_0_is_identity` (öll `value(0, k, b) == b`; `stat` með og án viðbótar eins); eitt próf per reglu 1–6 á ALVÖRU hæð (gildið á stigi n−1 og n, og að það safnast): `test_rule_1_dash_cd` (1035 ms), `test_rule_2_budget_plus_one` (fyrsta bardagaherbergi 1. hæðar: 7; Elite-herbergi óbreytt), `test_rule_3_stufur_in_pools_1_2` (ekki á stigi 2; pool 3. hæðar óbreytt), `test_rule_4_reward_half` (15% yfir 2000 herbergjum með föstu seed, ±2 prósentustig), `test_rule_5_barrel_oil` (20, og 30 með Bjarkan), `test_rule_6_heart_heal_one` (verðlaun, Elite-hjarta og Huldukonan); eitt próf per reglu 7–13 á sama sniði (`test_rule_7_next_wave_at_4` … `test_rule_13_kertasnikir_in_boss_fight`: fyrsti eftir 20 s, svo á 25 s fresti, mest einn); `test_runes_stack_on_base` (stig 4 og Ing: verðlaun eftir hvert herbergi; stig 5 og Bjarkan: tunna 45; stig 9: hjarta hjá Huldukonunni 30 → 38 með `cost()` V24); `test_i10_uses_director_pool` (stig 3 á ALVÖRU 1. hæð, `--invariants` í `raise`-ham: Stúfar í bardaga brjóta ekki I10); `test_addon_order_90`; `test_achievements_skammdegi3_and_threttandinn` (skráð í þessari röð á eftir afrekum V21; `check` nær `target` eftir sigur á stigi 3 og 13; `threttandinn` ekki skráð með `max_level` 6); `test_silver_bonus_per_level`; `test_victory_opens_next_and_records_best`; `test_history_tag_only_above_0`; `test_candles_match_best` (`max_level` stjakar, jafnmargir logandi og `max(best)`); `test_panel_selects_0_to_open`; `test_hub_unchanged_when_closed` (senurnar `hub*` bæti fyrir bæti). Próf á stillanlegum tölum lesa þær úr `SKAMMDEGI["levels"]` (ekki bókstaf), svo stilling V47 breytir engu prófi; aðeins reglur (1 eða 2 damage, viðvörun ≥ 400 ms) eru bókstafir.
- `python main.py --smoke 30000 --smoke-report --invariants`: sama atburðarás og fyrir pakkann; `--smoke 30000 --skammdegi 6` og `--smoke 30000 --skammdegi 13` skila 0.
- Senur `v26_kertin_panel`, `v26_kertin_room` (6 stig sigruð), `v26_pause_line`; benchmark óbreytt. Tölurnar eru upphafsgildi: sigurhlutfall botsins per stig er mælt í V47 (`--skammdegi N` í harness); hlið bylgju 5 keyrir aðeins `--smoke 30000 --skammdegi 13` (og 6). Engin tala breytist án þeirrar mælingar og mannlegrar spilunar (S7).
- Þarf mannlega prófun: er stig 1–3 merkjanlegt en sanngjarnt; les leikmaðurinn regluna á spjaldinu.

**Ekki hluti af pakkanum.** Nótt dagsins og seed-innsláttur (S14, V44); Þrettándinn sem sannur endir (V36); ný hljóð; breyting á tölum sem eru til á stigi 0.

**Skorið fyrst innan pakkans.** Stig 7–13, aðeins ef skurðarröð 9. kafla nær lið 8 (í þessari röð aftan frá: 13, 10, 8, 9, 11, 7, 12; þá `max_level` 6, sex kerti, `threttandinn` ekki skráð og S-línurnar þrjár falla út), svo dálkurinn í Tölfræði, svo vopnakistumerkið. Stig 1–6, spjaldið, kertin og `skammdegi3` standa.

### V27 · Mælingar og markgildi jafnvægis

**Bylgja 5 · stærð M · úr: F5 + F7 (spilunarskráin) · þarf á undan: V02, V06, V08, V17, V18, V21**

**Markmið.** Fyrsta talan um hvort leikurinn er of léttur eða of þungur, og fyrsti mælikvarðinn á ljósið, kjarna hönnunarinnar. Leikmaðurinn finnur það óbeint: frá bylgju 5 er hvert hlið með töflu yfir sigurhlutfall, lýsi og dauðaorsakir á hvert vopn og færnistig, svo nýtt efni bylgna 5–8 verði hvorki ráðandi né gagnslaust, og mælt er hve mörg run þarf til að opna og kaupa allt („vilja annað run strax“, „nýtt í tíunda runi“). Frá sama tíma skrifar hvert run notandans eina línu með sömu mælikvörðum, svo spilun hans á stoppunum eftir bylgju 7 og 10 sé mæld (S7).

**Hvað verður til.**

- `solhvorf/core/metrics.py` (í `core/`, ekki `sim/`, svo leikurinn geti notað hana án þess að flytja inn `solhvorf/sim/`, V17): `RunMetrics(bus)` hlustar á `EventBus` (`run_started`, `floor_entered`, `room_entered`, `doors_locked`, `room_cleared`, `boss_started`, `boss_phase`, `boss_defeated`, `player_hit`, `player_died`, `damage_dealt`, `enemy_killed`, `dash_used`, `flare_used`, `brazier_changed`, `barrel_opened`, `oil_empty`, `shadow_appeared`, `rune_taken`, `purchase`, `run_ended`; öll send í dag) og `sample(run)`, sem harness kallar á 60 skrefa fresti. `to_dict()` bætir við JSON-línu V17:
  - úrslit; hæð og herbergi við dauða; **dauðaorsök**: `source_id` síðasta `player_hit` og, sé uppruninn Bossinn, `boss.pattern` á þeirri stundu (viðbót ritara: hvernig „hvaða árás“ er fundin);
  - tími á hæð, á hvert bardagaherbergi (`doors_locked` til `room_cleared`) og á Boss, með og án innkomu;
  - líf töpuð eftir uppruna og eftir herbergi; damage gefið eftir veru;
  - **lýsisferill**: sýni á sekúndu, tími í 0, fjöldi skipta í 0, hvort Skuggabaldur birtist, lýsi við hvern stiga;
  - notkun Dash, Blossa, eldstæða og tunna; rúnir og stafir sem buðust og voru valdir; silfur við lok; kaup.
- `solhvorf/sim/harness.py`: `Sim(..., runes=(), gating=None, metrics=True)` (`RunMetrics` úr `solhvorf/core/metrics.py`). `runes`: rúnir gefnar við upphaf runs eins og þær væru valdar í rúnavali (þvinguð rún). `gating=True`: hlið V21 á (`Game(gating=True)`), eins og nýr leikmaður sér leikinn. `play.py` fær rofann `--fresh` (sama merking og `--smoke --fresh`); `--veteran` (V17: eitt lokið run í vistuninni í minni, `variety_on` satt) er sent áfram í `tools/balance.py`.
- **Spilunarskrá** (`solhvorf/core/playlog.py`; færð hingað úr V44 svo spilun notandans á stoppum bylgju 7 og 10 sé skráð): við lok hvers runs í leið leikmannsins (`Game.play()`, V18) bætist ein JSON-lína við `<log_dir()>/runs.jsonl` (`solhvorf/core/paths.py`, V08) með `RunMetrics.to_dict()` auk `source: "human"`, `mode` (`"normal"` þar til V44 bætir við `"seed"`) og `reaction_ms`: miðgildi tímans frá því viðvörun (`Attack` í telegraph eða `warning`) birtist á sýnilegu tile innan 120 px frá Sunnu að fyrstu breytingu á inntaki (viðbót ritara: 120 px). Mest 1000 línur; elstu fara. `Game(record=None)`: `None` = skráin er á AÐEINS í `Game.play()` (aldrei headless, `--smoke`, `--play`, `--benchmark` né próf); próf senda `record=True`. `SOLHVORF_NO_RECORD=1` slekkur á henni. Allt er á vél notandans; ekkert er sent.
- `tools/playlog.py summary <runs.jsonl>` og `compare <runs.jsonl> build/balance/v3/<tafla>.jsonl` (færð hingað úr V44): fyrir viðbragðstíma, líf töpuð á bardagaherbergi, tíma á herbergi, lýsi við stigann og sigurhlutfall, hvaða færnistig botsins er næst manneskjunni.
- `tools/balance.py` (keyrir `solhvorf.sim` í undirferlum eins og `play.py`; úttak í `build/balance/v3/`):
  - `run --skills all --weapons all --seeds 100 --seed-base 5000 --garments none|all [--rune ID] [--fresh|--veteran] --jobs J --out <nafn>.jsonl`;
  - `report SKRÁ... --out <nafn>.md`: tafla á reit (vopn × færnistig) með hverjum mælikvarða, markgildi og „✓“ eða „utan“, og staðalskekkju sigurhlutfalls (um 4,6 stig við 100 run);
  - `campaign --skill medal|all --runs 40 --seed-base 9000 [--fresh]` (viðbót ritara: útfærsla mælingarinnar „run til að kaupa allt“): run í röð á sömu vistun í minni; eftir hvert run kaupir botinn ódýrasta hlutinn sem hann hefur efni á, aftur og aftur (`MetaProgression.can_buy_garment`, `buy_garment`, `can_buy_weapon`, `buy_weapon`, `solhvorf/meta/progression.py:86–120`) og velur síðasta keypta vopnið; skráir runið þar sem allt er keypt og, með `--fresh`, þar sem allt er opnað og hve mörg ný atriði (opnun, ný vera, rún, atburður, afbrigði sem birtist í fyrsta sinn) hvert run sýnir;
  - `runes --skill medal --seeds 100`: hver rún þvinguð á sömu seeds á móti engri rún (pöruð hönnun);
  - `gate`: litla taflan hér að neðan, með skilakóða.
- Markgildi (`TARGETS` í `tools/balance.py`; **upphafstölur**, hvert þeirra þarf staðfestingu manneskju, sjá spilunarskrána hér og `PLAYTEST.md` í V49):

| Mælikvarði | byrjandi | meðal | góður |
|---|---|---|---|
| Sigurhlutfall án flíka | 0–3% | 8–15% | 35–50% |
| Sigurhlutfall með allar flíkur | 5–10% | 20–35% | 60–75% |
| Fellir Nátttröllið | 30–45% | 75–90% | ≥ 95% |
| Lýsi við stigann á 1. hæð (miðgildi) | 25–55 | 40–70 | 55–85 |
| Run þar sem lýsið fer í 0 minnst einu sinni | 40–60% | 15–30% | < 10% |
| Líf töpuð í bardagaherbergi á 1. / 2. / 3. hæð (meðal) | – | 0,5 / 1,0 / 1,5 | – |

- Fyrir `medal` auk þess: bardagaherbergi 21–31 s / 27–41 s / 34–50 s og Boss 75–110 s / 95–140 s / 115–170 s (áætlun `DESIGN.md:971–973` ± 20%); sigur-run 15–20 mínútur; engin ein dauðaorsök yfir 30% dauðsfalla; hver vera í pool á minnst 2% af töpuðu lífi sinnar hæðar og engin yfir 35%; munur á sigurhlutfalli milli vopna mest 10 prósentustig; engin rún breytir sigurhlutfalli um meira en +15 stig né minna en +1; **15–25 run til að kaupa allt** (nú um 4 sigrar); 10–15 run til að opna allt sem afrekin opna, nema afrek Skammdegis og Sagnakversins, sem eru langtímamarkmið (`campaign --fresh`); líkur á engu nýju í 10. runi (`campaign --fresh --skill all`, þrjár gerðir leikmanna): ≤ 20%, skráð í töflu hvers hliðs frá bylgju 5.
- **Litla taflan** (`tools/balance.py gate`, í hliði hverrar bylgju frá 5): öll vopn × 3 færnistig × 4 seeds án flíka (48 run með fjórum vopnum, um 1 mínúta á 12 kjörnum; 84 með sjö, um 2 mínútur), keyrð bæði með `--fresh` og `--veteran` (svo efni sem velur á milli kosta frá öðru runi sé spilað), og `--play 4 --skill medal --weapon atgeir --fresh`. Víð mörk: 0 brot á invariants, 0 `watchdog`, 0 `stuck`. `byrjandi` án flíka: mest 12,5% sigra; `godur` með öllum flíkum (úr `--play`-keyrslu hliðsins, V17): minnst 12,5% (hlutföll, ekki fjöldi). Fall á þessum tveimur, og gildi utan markgilda, er viðvörun sem er skráð í töflunni og `PROGRESS.md`, ekki fall hliðsins, og botinum er ekki breytt til að standast þau. Taflan vistast í `build/balance/v3/b<n>.md`.
- **Stóra taflan**: 100 seeds á reit, um 20 mínútur með fjórum vopnum og 35–60 mínútur með sjö (tvöfalt með og án flíka); keyrð eftir bylgju 5, við `v3-beta` og við `v3`, og niðurstaðan skráð í `PROGRESS.md`. Ekki hluti af hliðinu.

**Skrár.**

<!-- skrar
N solhvorf/core/metrics.py
N solhvorf/core/playlog.py
N tools/balance.py
N tools/playlog.py
N tests/test_v27_metrics.py
N tests/test_v27_playlog.py
B solhvorf/sim/harness.py :: runes, gating og mælingar
B solhvorf/sim/play.py :: --fresh, --veteran áfram og mælingar í JSON-línu
S solhvorf/game.py :: Game(record=None); Game.play() tengir RunMetrics og core.playlog við hvert run og skrifar línuna við run_ended
-->

- Nýjar: `solhvorf/core/metrics.py`, `solhvorf/core/playlog.py`, `tools/balance.py`, `tools/playlog.py`, tvær prófunarskrár.
- Breyttar (pakkinn á þær í bylgjunni): `solhvorf/sim/harness.py`, `solhvorf/sim/play.py` (búnar til í V17; enginn annar pakki bylgju 5 snertir `solhvorf/sim/`).
- Sameiginlegar (breytingu skilað sem kóðabút): `solhvorf/game.py` (um 8 línur; enginn eigandi í bylgju 5: samsetning).

**Próf sem breyta væntu gildi.** Engin. Mælingin breytir engri tölu: tölur úr v2 breytast ekki eftir bot (S7), og nýtt efni er stillt í V47.

**Viðmið.**

- `tests/test_v27_metrics.py`: `test_same_seed_weapon_skill_same_line` (sama lína nema `wall_s`) · `test_metrics_from_scripted_events` (tilbúin atburðarás á gervi-`EventBus`: tími á herbergi, líf eftir uppruna, dauðaorsök með mynstri Boss, skipti í 0 lýsi) · `test_oil_sampled_once_per_second` · `test_report_flags_out_of_range` · `test_forced_rune_owned_from_start` · `test_campaign_buys_cheapest_first_and_counts_runs` · `test_fresh_hides_locked_content` (`gating=True`: efni sem er læst í nýrri vistun birtist ekki í runinu) · `test_campaign_counts_new_things_per_run`.
- `tests/test_v27_playlog.py`: `test_one_line_per_human_run` (`Game(record=True)`, stutt run að dauða: ein lína með mælikvörðum, `source == "human"`, `mode == "normal"`, `reaction_ms`) · `test_no_playlog_headless_smoke_play_or_tests` (`record=None`) · `test_no_record_env` · `test_keeps_newest_1000_lines` · `test_game_does_not_import_sim` (`Game.play()`-leiðin flytur ekki inn `solhvorf.sim`) · `test_playlog_summary_and_compare`.
- `python tools/balance.py gate` skilar 0 eftir bylgju 5 og `build/balance/v3/b5.md` er til; hver mælikvarði í töflunni hefur gildi á hverjum reit.
- Stóra taflan keyrð einu sinni í pakkanum; `report` skilar töflu þar sem hvert markgildi er merkt.
- Þarf mannlega prófun: markgildin sjálf (eru 35–50% sigur hjá „góðum“ og 40–70 lýsi við stigann rétt fyrir þennan leik?); metið með spilunarskránni (`runs.jsonl` frá stoppunum) og `PLAYTEST.md` (V49).

**Ekki hluti af pakkanum.** Breyting á nokkurri tölu leiksins; sweep (V47); mælingar á Skammdegi (V26 er í sömu bylgju; mælt í V47); seed-innsláttur, endurspilun og nafn endurspilunarskrár í línunni (V44).

**Skorið fyrst innan pakkans.** (1) `campaign`; (2) `runes`; (3) `tools/playlog.py compare`; (4) lýsissýni á sekúndu (lýsi við stigann og tími í 0 haldast). Ekki skorið: sigurhlutfall, dauðaorsök, líf eftir uppruna, litla taflan í hliðinu og línan í `runs.jsonl`.

## 6.6 · Bylgja 6 · Efni II: nýtt að sjá

### V28 · Þrjú ný vopn: Rimmugýgur, Bogi, Fótbítur

**Bylgja 6 · stærð L · úr: C4 · þarf á undan: V03, V06, V11, V13, V17, V21**

**Markmið.** Vopnið er eina valið fyrir run og á að breyta leikstíl, ekki tölum: hleðsla og hreyfing (Rimmugýgur), dráttur og staðsetning við eldstæði (Bogi), vörn á réttu augnabliki (Fótbítur). Þrjár nýjar ástæður til að byrja aftur, og 1200 silfur í viðbót lengja líf silfursins úr um 3 sigrum í um 5 („vilja annað run strax“, „nýtt í tíunda runi“).

**Hvað verður til.**

| | **Rimmugýgur** `rimmugygur` (öxi Skarphéðins) | **Bogi** `bogi` (bogi Gunnars) | **Fótbítur** `fotbitur` (sverð og skjöldur) |
|---|---|---|---|
| Klasi / verð / `requires` | `Rimmugygur` / 300 / `"natttroll"` (Boss 1. hæðar) | `Bogi` / 400 / `"jolakottur"` (Boss 2. hæðar) | `Fotbitur` / 500 / `"gryla"` (Grýla) |
| LMB | Högg á slepptu: 16 dmg, 130°, 32 px, 560 ms, knockback 14, +1 lýsi (28,6 dmg/s) | Dregið skot á slepptu: haldið 0–700 ms; línulega damage 6 → 22, hraði 240 → 380 px/s, drægni 160 → 300 px; fulldregið (700 ms) fer í gegnum 2; minnst 250 ms milli skota; `speed_mult` × 0,7 meðan dregið er; fulldregið skot sem hittir: +1 lýsi | Sveifla: 10 dmg, 90°, 26 px, 340 ms, knockback 6, +1 lýsi (29,4 dmg/s) |
| LMB haldið | **Hringhögg** ef haldið ≥ 500 ms (`speed_mult` × 0,6 meðan hlaðið er): 30 dmg, 360°, 38 px, knockback 22, +2 lýsi, svo 700 ms bið | – | – |
| RMB | **Skrið**: 10 lýsi, cooldown 1400 ms; Sunna rennur 96 px á 260 ms í miðunarátt (i-frames 180 ms), 22 dmg á hvern óvin innan 14 px frá slóðinni (einu sinni); byrji hún á svelli: 160 px | **Örvadrífa**: 12 lýsi, cooldown 1100 ms; 5 örvar í 40° blævæng, 8 dmg, 180 px, 300 px/s (viðbót ritara) | **Bera af sér**: 4 lýsi, cooldown 1100 ms; 280 ms gluggi. EITT högg í glugganum meiðir ekki og lokar glugganum; árásarmaðurinn (ekki Boss) vankast 1200 ms og tekur × 2 damage á meðan; skot óvinar innan 10 px kastast til baka (eigandi Sunna, 14 dmg); +8 lýsi. Á móti Boss: ekkert vank, en næsta sveifla innan 1500 ms gerir × 2 |
| Passive | `dash_cd_mult` × 1,15 | **Glóðarör**: ör sem flýgur innan 16 px frá logandi eldstæði kviknar: damage × 1,5 og `light_radius` 30 | – |
| Stoð | Svellið í Íshellum verður vopn | Að kveikja á eldstæði verður sóknarákvörðun | Verðlaunar að lesa viðvaranir |

- `solhvorf/content/packs/v28_vopn.py` skráir vopnin þrjú með `reg.weapon(id, cls, config, name, style, requirement)` í röðinni að ofan, á eftir þeim fjórum sem eru til: `WEAPONS`, `WEAPON_CLASSES`, `strings.WEAPON_NAMES`, `WEAPON_STYLES`, `WEAPON_REQUIREMENTS`. Klasarnir í nýrri einingu `solhvorf/combat/v28_vopn.py`, hver beint undirklasi `Weapon` (svo `combat/weapons.py` skilgreinir áfram nákvæmlega fimm klasa). Bogi hefur ekkert `arc` í `lmb`: V23 býður honum því ekki Tý né Íss.
- Textar (orðréttir; viðbót ritara): nöfn „Rimmugýgur“, „Bogi“, „Fótbítur“; stíll „Þungi: hlaðið hringhögg og skrið á svelli.“, „Drægni: dregið skot og örvar sem kvikna við eldstæði.“, „Vörn: berðu af þér á réttu augnabliki.“; skilyrði „Nátttröllið sigrað einu sinni“, „Jólakötturinn sigraður einu sinni“, „Grýla sigruð einu sinni“.
- **Skilyrði sem „Boss hæðar n“:** `MetaProgression.weapon_requirement_met` les `requires` sem Boss-id og leyfir kaup ef EINHVER Boss sömu hæðar (`BOSSES[b]["biome"] == BOSSES[req]["biome"]`) hefur `bosses_defeated[b] ≥ 1`. Gildin `"natttroll"` og `"jolakottur"` hjá Slöngvu og Galdrastaf breytast ekki; varabossar V34/V35 uppfylla þau sjálfkrafa.
- **Sunna** (`entities/player.py`): `guard_hook` við hlið `revive_hook` (`take_damage` skilar False ef hann skilar True); `slide(direction, distance_px, ms, iframes_ms)`: hreyfing eins og Dash en með eigin vegalengd og tíma, sendir EKKI `dash_used` (Hagall og Gandreið bregðast ekki við Skriði). Hægingin í hleðslu og drætti fer gegnum `modify_stat("speed_mult")` vopnsins.
- Glóðarör og endurkast eru í vopninu sjálfu (`update` skoðar eigin örvar og skot óvina í `world.projectiles`; eiginleikarnir `damage`, `light_radius`, `owner`, `velocity` eru breytanlegir), svo `entities/projectile.py` er óbreytt. × 2 á vankaðan árásarmann notar `CollisionSystem.damage_mods` (V23).
- **Vopnakistan** (`states/hub.py`, `ui/layout.py`): sjö línur, fjórar sýnilegar í sömu hnitum og nú (`weapon_row_rect(i)` = (252, 162 + 103 i, 776, 85) fyrir i = 0–3); W/S og músarhjól skruna svo fókusinn sjáist; ▲ og ▼ (pixel-örvar á sama 2 px neti) ofan og neðan við listann þegar meira er til. Rekkinn (`states/hub.py:88–90`, `RACK_X = (221, 279)`) sýnir sjö vopn í tveimur hæðum, því táknin eru 12–13 px breið: vopnin fjögur á `RACK_Y` með `RACK_CENTERS = (228, 242, 256, 270)` óbreyttu, og nýju þrjú á `RACK_Y + 14` með `RACK_CENTERS_2 = (235, 249, 263)`; önnur hilla teiknuð eins og sú sem er til (`hub.py:709–715`).
- Grid (16 × 16 í `EXTRA_SPRITES`): `w_rimmugygur`, `w_bogi`, `w_fotbitur` (tákn í kistu og á rekka), `w_or` (ör), `w_skjoldur`.
- **Vopn í hendi Sunnu** á sniði V11 (sjá pk_V11: `_e` vísar í austur með grip (0, h // 2), `_ne` í norðaustur með grip (0, h − 1); átta áttir með snúningi og speglun í `render/handheld.py`), skráð í `EXTRA_SPRITES` úr efniseiningunni: `hw_rimmugygur_e` 16 × 7 og `hw_rimmugygur_ne` 12 × 12 (skaft og breitt blað), `hw_bogi_e` 7 × 15 og `hw_bogi_ne` 12 × 12 (boginn þvert á miðunarátt), `hw_fotbitur_e` 14 × 5 og `hw_fotbitur_ne` 10 × 10 (sverðið; skjöldurinn sést ekki í hendi) (stærðir: viðbót við lagfæringu, á sama hátt og V11 valdi stærðir Sax og Stafs). Án þessara sex grida teiknar `render/handheld.py` ekkert vopn í hendi hennar. Bogi hefur ekkert `arc` í `lmb`, svo hann er ekki sveiflaður heldur fylgir miðun. Slóð Skriðs og hringur Hringhöggs teiknuð af `addons/v28_vopn.py` (`draw_emissive`).
- Afrekin `collector` og `master` miðast við `len(WEAPONS)` (`WEAPON_COUNT` í `meta/achievements.py`): 7. Skilyrðistextarnir verða „Opnaðu öll 7 vopn.“ og „Kláraðu run með hverju vopnanna sjö.“
- `--smoke` notar sjálfkrafa öll sjö (`SMOKE_WEAPON_CYCLE = tuple(WEAPONS)`, `game.py:33`). Varaleið ef 20 000 skrefa þekjuprófið fellur: `SMOKE_WEAPON_CYCLE = SMOKE_BASE_WEAPONS + nýju vopnin þrjú`, þar sem `SMOKE_BASE_WEAPONS` eru gömlu fjögur í tvöfaldri lotu (8 run) á undan nýju þremur; `coder` keyrir `test_m7_5_smoke_20000_covers_all_bosses_victory_and_death` og skráir hvort varaleiðin þurfti.
- **Botinn** (V28 á `solhvorf/sim/policy.py` í bylgju 6): `WEAPON_PROFILES` fær vopnin þrjú á sniði prófíla V17: Rimmugýgur heldur 20–28 px, heldur LMB 520 ms þegar ≥ 2 verur eru innan 38 px, annars 120 ms, og notar Skrið á svelli; Bogi heldur 120–200 px og dregur 700 ms nema vera sé innan 60 px (þá stutt skot og hörfar), skýtur helst framhjá logandi eldstæði; Fótbítur heldur ≤ 24 px og notar RMB þegar hætta úr `perception` verður virk innan 200 ms. Hafi V17 sett prófílana í `bot.py` les `bot.py` þá úr `policy.WEAPON_PROFILES` (ein lína, S).
- **Umsátur** (V06): `SiegeBot` heldur LMB niðri allt umsátrið, en Rimmugýgur og Bogi slá og skjóta á slepptu; hann sleppir því LMB í eitt skref á `SIEGE_RELEASE_MS = {"rimmugygur": 600, "bogi": 720}` fresti (annars haldið eins og nú), svo umsátrið prófi aðalárás nýju vopnanna og Bossinn falli af damage innan `SIEGE_MAX_S`.

**Skrár.**

<!-- skrar
N solhvorf/content/packs/v28_vopn.py
N solhvorf/combat/v28_vopn.py
N solhvorf/addons/v28_vopn.py
N solhvorf/scenes/v28_vopn.py
N tests/test_v28_vopn.py
B solhvorf/entities/player.py
B solhvorf/meta/progression.py
B solhvorf/states/hub.py
B solhvorf/ui/layout.py
B solhvorf/sim/policy.py :: WEAPON_PROFILES fyrir rimmugygur, bogi og fotbitur
S solhvorf/sim/bot.py :: les vopnaprófíla úr policy.WEAPON_PROFILES (aðeins ef V17 hafði þá í bot.py)
S solhvorf/strings.py :: ACHIEVEMENTS["collector"]["condition"] og ["master"]["condition"] (7 vopn)
S solhvorf/qa/siege.py :: SIEGE_RANGE_PX fær "rimmugygur": 28, "bogi": 140, "fotbitur": 22 (viðbót ritara); SIEGE_RELEASE_MS = {"rimmugygur": 600, "bogi": 720}: LMB sleppt í eitt skref á þeim fresti
S solhvorf/game.py :: SMOKE_WEAPON_CYCLE (aðeins varaleiðin, ef þekjuprófið fellur)
T tests/expected_counts.py :: total_cost 2460 -> 3660
T tests/expected_counts.py :: weapons 4 -> 7
T tests/expected_counts.py :: addon_names + "skammdegi" -> + "v28_vopn"
-->

- Nýjar: efniseiningin, klasarnir þrír, teikniviðbótin, senur, próf.
- Breyttar (pakkinn á þær í bylgjunni): `entities/player.py`, `meta/progression.py`, `states/hub.py`, `ui/layout.py`, `solhvorf/sim/policy.py` (enginn annar pakki bylgju 6 snertir `solhvorf/sim/`).
- Sameiginlegar (kóðabút skilað; enginn eigandi í bylgju 6: samsetning): `strings.py` (tveir skilyrðistextar afreka sem eru til), `qa/siege.py` (fjarlægð og sleppingar umsáturs per vopn, V06), `sim/bot.py` (ein lína, ef þarf), `game.py` (aðeins varaleiðin).

**Próf sem breyta væntu gildi.**
- `tests/test_progression.py::test_total_cost_is_2460` og `::test_all_garments_full_match_section_6` (talan 2460): 2460 → 3660, því vopnin kosta 1200 í viðbót.
- `tests/test_achievements.py::test_table_order_and_targets` (`collector`, `master`): 4 → 7; `::test_collector_on_last_weapon_purchase` (framvinda 3 → 6 og 4 → 7), `::test_master_four_weapons_any_listener_order` (`weapons[:N-1]` og `weapons[N-1]`, N = 4 → 7; framvinda 3 → 6 og 4 → 7) og `::test_master_without_stats_tracker_uses_run_weapon` (`list(WEAPONS)[:N-1]` og `[N-1]`; framvinda 3 → 6): öll fjögur lesa lykilinn `weapons` úr talnaskránni (V05), svo T-línan `weapons 4 -> 7` breytir þeim öllum. `tests/test_p26_perf.py::test_inapplicable_addons_draw_nothing` (`addon_names`): + `"v28_vopn"`.
- `tests/test_state_stack.py::test_m8_3_weapon_chest_buy_select_and_save` (`hub.row_count()`): 4 → 7.
- Standast óbreytt: `tests/test_weapons.py::test_weapons_inherit_directly_from_weapon` (fimm klasar í `combat/weapons.py`), `::test_weapon_classes_has_all_four`, `tests/test_progression.py::test_slongva_requires_natttroll`, `::test_stafur_requires_jolakottur`, `tests/test_p25_screens.py::test_weapon_rows_locked_condition_mini_and_selected_gold` (fyrstu fjórar línurnar), `tests/test_p05_hub.py::test_unlocked_weapons_shown_at_chest`.

**Viðmið.**
- `tests/test_v28_vopn.py`: eitt próf per tölu í töflunni á sama sniði og `tests/test_weapons.py` (damage, horn, drægni, bil, lýsi); `test_rimmugygur_charge_threshold` (499 ms → venjulegt högg, 500 ms → Hringhögg); `test_skrid_distance_96_and_160_on_ice` (± 2 px, á ALVÖRU hæð 2 við svell); `test_skrid_never_through_wall_or_locked_door` (ALVÖRU hæð 2: Sunna við læstar dyr og í horni á svelli, 200 Skrið í ólíkar áttir: staða aldrei á vegg-tile og alltaf í sama herbergi); `test_rack_two_rows_no_overlap` (ógegnsæir pixlar táknanna sjö á rekkanum skarast ekki); `test_bogi_draw_interpolates` (0, 350, 700 ms); `test_glodaror_ignites_near_lit_brazier_only` (alvöru eldstæði); `test_parry_blocks_exactly_one_hit_inside_window` (högg 1 ms fyrir, í og 1 ms eftir 280 ms glugga; tvö högg í glugganum: annað meiðir); `test_parry_boss_no_stun_double_next_swing`; `test_requirement_any_boss_of_floor` (gervi-Boss á 1. hæð uppfyllir Slöngvu og Rimmugýg); `test_chest_scrolls_seven_rows` (W/S og hjól; fókus alltaf sýnilegur); `test_handheld_grids_for_new_weapons` (`hw_<id>_e` og `hw_<id>_ne` til fyrir vopnin þrjú, aðeins stafir úr `PALETTE`; `handheld` teiknar ógegnsæja pixla innan 16 px frá hönd Sunnu í öllum átta áttum, eins og `test_weapon_pixels_within_16_px_each_weapon` í V11).
- `test_bot_profiles_for_new_weapons` (`WEAPON_PROFILES` hefur öll sjö vopn; Rimmugýgur heldur 520 ms við tvær verur innan 38 px; Bogi dregur 700 ms án veru innan 60 px; Fótbítur ber af sér innan 200 ms frá virkri hættu). Próf á stillanlegum tölum lesa þær úr `WEAPONS[id]` (ekki bókstaf), svo stilling V47 breytir engu prófi; aðeins reglur eru bókstafir.
- `python main.py --smoke 30000 --smoke-report --invariants` skilar 0 og öll sjö vopn eru notuð; 20 000 skrefa þekjuprófið stenst (annars varaleiðin að ofan).
- `--play` (V17): hliðið frá bylgju 6 er `python main.py --play --runs-per-weapon 4 --weapon all --skill godur --garments all --min-wins 1` (28 run), keyrt bæði nýtt og `--veteran`; og fyrir hvert nýju vopnanna `python main.py --play --weapon <nýtt> --runs-per-weapon 12 --skill godur --garments all --min-wins 1` skilar 0.
- Umsátur: `--smoke 36000 --smoke-siege --smoke-seed S`, með S valið (og skráð) svo Rimmugýgur og Bogi fái hvor minnst eitt umsátur: hver Boss fellur af damage í öllum fösum.
- Ræmur `weapon_rimmugygur_strip`, `weapon_bogi_strip`, `weapon_fotbitur_strip`; sena `chest_seven` (skrunað niður).
- Þarf mannlega prófun: 280 ms gluggi Fótbíts (of þröngur eða of víður); tilfinning dráttar og hleðslu; hvort Skrið á svelli er stjórnanlegt.

**Ekki hluti af pakkanum.** Ný hljóð-id (nýju vopnin nota `swing`, `hit` og skothljóðin sem eru til); jafnvægisstilling (V47); teiknaðir hreyfirammar Sunnu með vopnunum umfram grid V11.

**Skorið fyrst innan pakkans.** Fótbítur (áhættumestur: snertir hvernig Sunna tekur damage, og eina ástæðan fyrir `guard_hook`); þá 2460 → 3160, sex vopn og 24 run í `--play`-hliðinu.

### V29 · Sex nýjar verur og óvættaval

**Bylgja 6 · stærð L · úr: C7 · þarf á undan: V03, V21, V25**

**Markmið.** Hver hæð fær tvær nýjar verur með eina reglu hvor, og frá öðru runi velur „óvættaval“ hvaða verur hæðin notar, svo hæðir eru ólíkar milli runs („engir Útilegumenn í þetta sinn, en Hverafuglar í hverri sprungu“). Hlutdeild Draugs og Stúfs (46% allra vera) lækkar og endurnýttar verur 2. hæðar víkja oftar („nýtt í tíunda runi“).

**Hvað verður til.**

| Vera (`id`, klasi) | Hæð | Þjóðsagan í einni línu (viðbót ritara) | Reglan | `unlock` |
|---|---|---|---|---|
| Afturganga (`afturganga`, `Afturganga`) | 1 | Sá sem fær ekki ró í gröf sinni gengur aftur og rís á ný þar sem myrkrið er. (viðbót við lagfæringu: nafnið og línan, svo veran ruglist ekki við Draug, sem DESIGN.md kallar uppvakning) | Rís einu sinni, 2500 ms eftir dauða, með hálf líf (800 ms viðvörun, ekki rauð: moldin bólgnar), NEMA hann falli á tile í ljósi eldstæðis eða Blossa (lampinn telur ekki, eins og hjá Nátttröllinu) | `draugar10` |
| Hverafugl (`hverafugl`, `Hverafugl`) | 1 | Fuglar synda í sjóðandi hverum og sjást aðeins þegar þeir koma upp. | Er aðeins til í glóandi sprungum (`T_CRACK`): stingur sér á 2500 ms fresti og kemur upp úr annarri sprungu innan 160 px frá Sunnu; uppi í 1200 ms og spýr sjóðandi vatni; í kafi ósnertanlegur og teiknar ekkert. Kaupist ekki í herbergi með færri en 2 sprungu-tiles | `daybreak` |
| Svipur (`svipur`, `Svipur`) | 2 | Svipur sést aðeins í svip og er horfinn áður en augað nær honum. | Sýnilegur og særanlegur í 2000 ms, horfinn í 2000 ms; birtist við Sunnu (16–28 px frá henni) með höggi | `boli_slain` |
| Skeljaskrímsli (`skeljaskrimsli`, `Skeljaskrimsli`) | 2 | Brynjað skeljum sem hringla þegar það gengur á land á vetrarnóttum. | Högg framan á það gera nákvæmlega 1 damage; aftan frá (innan ±100° frá bakinu) og meðan það er vankað af Blossa fullt damage | `knitting` |
| Bjúgnakrækir (`bjugnakraekir`, `Bjugnakraekir`) | 3 | Jólasveinn sem faldi sig uppi í rjáfri og krækti í bjúgun. | Hangir í rjáfrinu: ósnertanlegur uppi (sést aðeins sem skuggi á gólfinu, færist á 40 px/s yfir Sunnu); á 3500 ms fresti lætur hann sig falla (skugginn vex), er niðri í 2000 ms og klifrar upp á 400 ms | `floor3` |
| Skyrgámur (`skyrgamur`, `Skyrgamur`) | 3 | Jólasveinn sem braut lokið af skyrsánum og hámaði í sig skyrið. | Kastar skyri í boga á staðinn þar sem Sunna stendur (60–150 px, 2600 ms milli kasta); pollurinn (`run.add_zone`, r 24, 4000 ms) hægir um 35% | `dancer` |

| Vera | HP | Hraði | Dmg | Telegraph | Radíus / stærð | Threat | Vægi í pool | Hámark | Silfur |
|---|---|---|---|---|---|---|---|---|---|
| Afturganga | 20 | 42 | 1 | hringur r 18, 400 ms | 6 / 16 | 2 | 2 | 3 | 2–3 |
| Hverafugl | 18 | 0 | 1 | lína 110 px, 500 ms | 5 / 16 | 2 | 2 | 2 | 2–3 |
| Svipur | 26 | 65 | 1 | hringur r 16 þar sem hann birtist, 500 ms | 6 / 16 | 2 | 2 | 2 | 3–4 |
| Skeljaskrímsli | 70 | 36 | 2 | 120° bogi, 26 px, 700 ms | 9 / 24 | 3 | 2 | 2 | 4–6 |
| Bjúgnakrækir | 45 | 40 (uppi) | 1 | hringur r 20, 700 ms | 6 / 16 | 3 | 2 | 2 | 3–5 |
| Skyrgámur | 80 | 34 | 1 | hringur r 22 þar sem skyrið lendir, 700 ms | 9 / 24 | 3 | 2 | 2 | 4–6 |

Radíus, stærð, hraði Bjúgnakræks, tímar Hverafugls, Bjúgnakræks og Skyrgáms og fjarlægð Svips eru viðbót ritara. Hver vera er ein eining í `solhvorf/entities/enemies/`, skráð með `reg.enemy(id, cls, config, name, sprites, anim, pools, card=(titill, lína))` (regluspjald V10, V03; textann skrifar aðallotan í efnisskjal pakkans, ákvörðun notanda um texta): grid 16 × 16 eða 24 × 24 í `EXTRA_SPRITES` (gangur og högg), hreyfistíll (`"hover"` fyrir Svip og Bjúgnakræki, `"heavy"` fyrir Skeljaskrímsli og Skyrgám, `"walk"` annars), og nöfn í `strings.ENEMY_NAMES`. Óupplýst vera teiknar ekkert á aðallagið og aðeins augnapixla á emissive-lagið (Hverafugl í kafi og Svipur horfinn: ekki einu sinni augu).

- **Pool:** `WAVES["pools"]` stækkar (`pools=` í `reg.enemy`): 1. hæð + `afturganga` 2, `hverafugl` 2 (Draugur áfram 5 og einn með hæsta vægi); 2. hæð + `svipur` 2, `skeljaskrimsli` 2; 3. hæð + `bjugnakraekir` 2, `skyrgamur` 2. Hámörkin í töflunni: `register` skrifar `config.WAVES["caps"].setdefault(id, n)` fyrir hverja veru og kastar `ValueError` ef lykillinn er þegar til (`reg.enemy` tekur ekki hámark og `reg.config` bætir aðeins við lyklum á efsta stigi). Herbergisregla: `cls.can_spawn_in(room, floor)` (Hverafugl: ≥ 2 sprungu-tiles).
- **Óvættaval** (`solhvorf/world/rotation.py`, `ROTATION = {"signature": {1: "draugur", 2: "nykur", 3: "stufur"}, "others": {1: 3, 2: 4, 3: 4}, "salt": 0x0E77A}`): `RunState.fight_pool()` er óbreytt. Viðbótin `addons/v29_verur.py` (`order = 80`, föst: á undan Skammdegi V26, `order = 90`, svo Stúfur Skammdegis 3 bætist við EFTIR valið og detti ekki út) beitir valinu og herbergisreglunni í króki V21 `modify_stat("fight_pool", pool)` í `WaveDirector.start` (herbergið úr `run._fight_room`, sett á undan `director.start`), svo pakkinn snertir hvorki `states/run*.py` né `world/spawner.py`; I10 les pool bardagans eftir krókana (`director.pool`, V26). Án `variety_on(game)` (V25: minnst eitt lokið run) skilar krókurinn pool óbreyttu nema herbergisreglunni; annars einkennisveru hæðarinnar og 3 / 4 / 4 aðrar opnar verur, dregnar án endurtekningar með `Random(mix_seed(seed, 0) ^ salt)` fyrir allt runið í einu, vægi úr config. Úrval sem getur ekki eytt hverju budget hæðarinnar nákvæmlega með `plan_purchases` er dregið aftur (mest 20 sinnum, svo fullt pool); budget er þá talið eftir króka `fight_budget` (grunnur 6–17 og Elite 4 / 6 / 8, auk mest +4 frá Mannfagnaði V24 og Skammdegi 2 V26: öll budget 4–21; viðbót við lagfæringu). Nýopnuð vera (forgangur V21) er alltaf í úrvali hæðar sinnar og fyrsta bardagaherbergið kaupir hana fyrst. Samsetningar úrvals með allt opið: C(5,3) × C(6,4) × C(7,4) = 10 × 15 × 35 = 5250.
- **Borði** í byrjun hæðar þegar óvættaval er virkt (`addons/v29_verur.py`, `hud.banner`): „Á kreiki í nótt: {nöfn}“ (verurnar utan einkennisverunnar, „, “ á milli og „ og “ á undan þeirri síðustu; viðbót ritara).

**Skrár.**

<!-- skrar
N solhvorf/content/packs/v29_verur.py
N solhvorf/entities/enemies/afturganga.py
N solhvorf/entities/enemies/hverafugl.py
N solhvorf/entities/enemies/svipur.py
N solhvorf/entities/enemies/skeljaskrimsli.py
N solhvorf/entities/enemies/bjugnakraekir.py
N solhvorf/entities/enemies/skyrgamur.py
N solhvorf/world/rotation.py
N solhvorf/addons/v29_verur.py
N solhvorf/scenes/v29_verur.py
N tests/test_v29_verur.py
T tests/expected_counts.py :: pools {2: 5 verur, 3: 6 verur} -> {2: + svipur 2, skeljaskrimsli 2; 3: + bjugnakraekir 2, skyrgamur 2}
T tests/expected_counts.py :: addon_names + "v28_vopn" -> + "v29_verur"
-->

- Nýjar: efniseiningin, sex verur, `world/rotation.py`, borðaviðbótin, senur, próf.
- Breyttar: engar (krókar V21 í `WaveDirector.start` duga; fyrsta kaup nýopnaðrar veru er í V21).
- Sameiginlegar: engar.

**Próf sem breyta væntu gildi.**
- `tests/test_p17_enemies.py::test_pool_1_has_utburdur_and_others_unchanged` og `tests/test_state_stack.py::test_m7_floor2_pool_is_complete`: pool 2. hæðar 5 → 7 tegundir og 3. hæðar 6 → 8 (gildin að ofan), því hönnunin breytist: hver hæð fær tvær eigin verur.
- `tests/test_p26_perf.py::test_inapplicable_addons_draw_nothing` (`addon_names`): + `"v29_verur"`.
- `tests/test_state_stack.py` mengin `ICE_IDS` og `CAVE_IDS` (í `test_m7_floor2_pool_is_complete`, `::test_m7_floor2_fight_spawns_only_pool`, `::test_m7_floor2_elite_is_vatnanykur`, `::test_m7_2_fight_pool_is_config_pool_on_all_floors`, `::test_m7_2_floor3_fight_spawns_pool_and_stufar_in_threes`, `::test_m7_2_floor3_elite_is_leppaludi`): + nýju verurnar tvær; mengin eru föst í `tests/_state_helpers.py` (V05) og verða að leiðast af `pools` í talnaskránni.
- Standast ÓBREYTT: `tests/test_state_stack.py::test_m7_2_fight_pool_is_config_pool_on_all_floors` (`fight_pool() == WAVES["pools"][n]`: ný vistun, ekkert óvættaval), `tests/test_p27_balance.py::test_pool_1_draugur_has_highest_weight` (Draugur 5, næst 3), `tests/test_spawner.py::test_draugur_most_common_in_biome_1`, `tests/test_p17_enemies.py::test_draugur_most_common_and_budget_4_exact` (Draugur og Tilberi hafa threat 1), `tests/test_p27_balance.py::test_pools_2_and_3_have_no_new_creature` (listinn þar er P17–P22 verurnar fimm).

**Viðmið.**
- `tests/test_v29_verur.py`: eitt próf per reglu á ALVÖRU hæð í alvöru bardagaherbergi (Afturganga rís í myrkri en ekki við eldstæði; Hverafugl kemur aðeins upp úr sprungu og aldrei utan herbergisins; Skeljaskrímsli: framan 1, aftan fullt; Bjúgnakrækir ósnertanlegur uppi; Skyrgámur hægir um 35% í pollinum; Svipur særanlegur aðeins sýnilegur); `test_new_creatures_damage_1_or_2_and_warn_400` (sömu reglur og `tests/test_p27_balance.py` yfir verurnar sex); `test_unlit_new_creatures_draw_only_eyes`; `test_rotation_signature_always_and_sizes` (5000 seeds: 4 / 5 / 5 tegundir, einkennisveran alltaf með, hvert budget eyðist nákvæmlega); `test_rotation_off_on_new_save`; `test_locked_creatures_never_spawn_with_gating`; `test_no_creature_leaves_room` (600 rammar per veru, herbergisreglan V01); `test_every_new_creature_has_card`; `test_caps_written_and_existing_key_raises`; `test_rotation_runs_before_skammdegi` (`order` 80 < 90: á Skammdegi 3 með óvættavali er Stúfur alltaf í pool 1. og 2. hæðar; I10 brotnar ekki með `--invariants`). Próf á stillanlegum tölum lesa þær úr `ENEMIES[id]`, `WAVES["pools"]` og `ROTATION` (ekki bókstaf), svo stilling V47 breytir engu prófi; aðeins reglur (1 eða 2 damage, viðvörun ≥ 400 ms) eru bókstafir.
- `tests/test_state_stack.py::test_m6_smoke_6000_steps_covers_fights_and_is_deterministic` og 20 000 skrefa þekjuprófið standast (atburðarásin breytist, endurtakanleikinn helst); `python main.py --smoke 30000 --smoke-report --invariants` og `--smoke 30000 --fresh` skila 0.
- Senur `new_creatures_v29_sheet`, `enemy_windup_strip_v29` (viðvörun hverrar veru), `rotation_banner`.
- Benchmark ≤ 16,6 ms (14 á lífi, þar af 6 nýjar).
- Þarf mannlega prófun: hvort Svipur og Bjúgnakrækir lesast sem sanngjarnir; hvort reglan um ljós eldstæðis hjá Afturgöngu skilst.

**Ekki hluti af pakkanum.** Elite úr nýju verunum; teiknaðir hreyfirammar (V42); raddir (V37); breyting á pool 1. hæðar umfram verurnar tvær.

**Skorið fyrst innan pakkans.** Verur 3. hæðar (Bjúgnakrækir, Skyrgámur), svo 2. hæðar; óvættavalið og verur 1. hæðar standa (1. hæðina sjá allir leikmenn í hverju runi).

### V30 · Tónlist II: hin lögin og stingers

**Bylgja 6 · stærð L · úr: B1 (seinni hluti) · þarf á undan: V15, V22**

**Markmið.** Hver hæð, baðstofan, hver Boss-bardagi og sigurinn fá sitt lag, og stóru augnablikin (run hefst, ný hæð, innsigli, afrek, sigur, dauði, Boss birtist) fá stutt stef sem tengir þau leiðarstefinu. Boss-lögin þéttast eftir fösum. Þjónar „vilja annað run strax“ (dauðastefið fær ekkert svar, sigurstefið leysist upp í leiðarstefið) og „aldrei frumgerð“.

**Hvað verður til.**

- **Forsenda (S11):** notandinn hefur hlustað á lögin tvö úr V15 (`build/audio/v15/music/`) og frumgerðina (`tools/v3/music_proto.py`, sem skrifar wav-skrárnar í `build/v3/b/wav/`) og svarað í kaflanum „Svör notanda (bylgja n)“ efst í `PROGRESS.md`. Sé svarið nei breytir aðallotan hljóðfærum og reglum V15 eftir athugasemdunum ÁÐUR en pakkinn hefst. Sé ekkert svar komið þegar bylgja 6 hefst, eða hafi notandinn hafnað stoppunum, gildir „já“: pakkinn er smíðaður eftir reglum V15 óbreyttum, það er skráð í `PROGRESS.md`, og athugasemd sem kemur síðar fer í leiðréttingarumferð V50 (A1). Keyrslan bíður aldrei.
- **Lögin sjö** í `solhvorf/audio/music_tracks.py` (snið, hljóðfæri og ástöndin úr V15; tölur orðrétt úr B1). Laglínurnar út fyrir upphafsstefin skrifar aðallotan í efnisskjal pakkans (5. kafli, áður en bylgjan hefst; próf pakkans fellur á lag sem vantar), nótu fyrir nótu eins og `hraun` (`tools/v3/music_proto.py:186–204`), eftir reglu B1: B-hluti er A-hlutinn með fylgirödd í hreinni fimmund (tvísöngur) og síðasti tónn er grunntónn; allt frumsamið í stíl þjóðlaga, ekkert þekkt lag (lagið við kvæðið um Jólaköttinn er höfundarréttarvarið). `coder` semur ekki.

| id | Hvar | Tóntegund | BPM | Taktur (sýni / s) | Lykkja | Stofnar (lengd í töktum) | Minni |
|---|---|---|---|---|---|---|---|
| `badstofa` | Baðstofan | A dórísk, 3/4 | 54 | 73500 / 3,33 | 8 taktar, 26,7 s | `eldur`: snark (1), `raul`: Amma raular 4 takta og þegir 4 (8); 8 dB lægra en önnur lög | 1,3 MB |
| `is` | Íshellar | C lýdísk | 60 | 88200 / 4,0 | 8 taktar, 32,0 s | `bordun` C2 + G2 með 0,25 Hz LFO (1), `lag`: klukka, strjált, langt bergmál (8), `tvisongur` lágt (8), `slagverk` (2) | 3,4 MB |
| `hellir` | Grýluhellir | B lókrísk, B–F áberandi | 48 | 110250 / 5,0 | 6 taktar, 30,0 s | `bordun` B1 + F2 (1), `lag`: djúp kvæðarödd (6), `tvisongur` fimmund NEÐAR (6), `slagverk`: stapp annað hvert slag (2) | 3,3 MB |
| `boss_natttroll` | Nátttröllið | A frýgísk | 96 | 55125 / 2,5 | 8 taktar, 20,0 s | `bordun`-púls (1), `ostinato`: lágt langspil 1 1 b2 1 / 1 1 5 4 (2), `lag` (8), `slagverk_1/2/3` (2 hver) | 1,9 MB |
| `boss_jolakottur` | Jólakötturinn | C moll með hækkaðri ferund (C D Eb F# G Ab B), 12/8 | 80 punkteraðar | 66150 / 3,0 | 8 taktar, 24,0 s | `bordun` (1), `ostinato` í þríólum 1 b3 5 / 1 b3 #4 (2), `lag`: fallandi litlar tvíundir 8–7–8–7 (8), `slagverk_1/2/3` (2 hver) | 2,3 MB |
| `boss_gryla` | Grýla | B lókrísk | 108 | 49000 / 2,22 | 12 taktar, 26,7 s | `bordun` (1), `ostinato` (2), kór: tvær raddir í fimmundum 1 1 b2 1 / 3 b2 1 7 (12; `lag` og `tvisongur`), `slagverk_1/2/3` (2 hver) | 2,1 MB |
| `dogun` | Sigurskjár | D lýdísk | 60 | 88200 / 4,0 | 8 taktar | stofnar `valmynd` + `langspil` áttund ofar (8) | +1,4 MB |

  `eldur` er nýja fallið `snark(s, seed)` í `music_instruments.py` (viðbót ritara: band-pass noise-smellir á tímum úr `random.Random(11)`; V45 endurnýtir það í `amb_badstofa`); `raul` er kvæðarödd. `BIOME_TRACKS` fær `is` og `hellir`, `BOSS_TRACKS = {"natttroll": "boss_natttroll", "jolakottur": "boss_jolakottur", "gryla": "boss_gryla"}`; `TRACK_FALLBACK` úr V15 fellur út.
- **Boss-ástönd** (viðbót við töflu V15; `ostinato` 1,0 í öllum fösum er viðbót ritara):

| Fasi (atburður) | bordun | ostinato | lag | tvisongur | slagverk |
|---|---|---|---|---|---|
| 1 (`boss_started`, eftir innkomu) | 1,0 | 1,0 | 0 | 0 | `slagverk_1` |
| 2 (`boss_phase` phase=2) | 1,0 | 1,0 | 1,0 | 0 | `slagverk_2` |
| 3 (`boss_phase` phase=3) | 1,0 | 1,0 | 1,0 | 0,8 | `slagverk_3` |
| `boss_defeated`, `run_ended` | allt í 0 á 1 s; drónið eitt þar til `floor_entered` | | | | |

  Rásir Boss-lags: `bordun`, `ostinato`, `lag`, `tvisongur` á 2–5 og slagverkið á rás 1, sem gamla `boss_layer` víkur af. Slagverksstofn er spilaður með `loops=0` og `MusicPlayer.update` setur næsta stofn þess fasa sem gildir í `Channel.queue()` þegar biðröðin er tóm (samskeytalaust, mælt í `tools/v3/queue_test.txt`), svo fasaskipti verða á tveggja takta mörkum. Boss-lagið tekur aðeins við ef það var tilbúið við `boss_started`; annars spilar `boss_layer` allan bardagann eins og í V15 (viðbót ritara). Lýsisyfirlögin `lagt` og `myrkur` gilda líka í Boss-bardaga.
- **Minni og smíði:** mest `MAX_LOADED = 3` lög (núverandi svæði, Boss þess, næsta lag; LRU), mest um 9 MB. Röð: `badstofa` og `hraun` í valmynd og baðstofu, svo Boss hæðarinnar og næsta svæði meðan hæðin er spiluð; 2 ms á ramma eins og í V15.
- **Níu stingers** (ný id í `SOUND_IDS`, smíðuð við ræsingu eins og aðrar brellur, alls um 0,9 MB og 0,15 s), skráð í `solhvorf/content/packs/v30_stingers.py`. Uppskrift `{"seconds", "vol", "class", "music": {"bpm", "notes": [(hljóðfæri, skref, midi, lengd), …]}}`; `sounds.build` sendir slíkar uppskriftir í `music_instruments.render_notes`.

| id | s | Hvenær | Nótur | Flokkur |
|---|---|---|---|---|
| `sting_sigur` | 4,0 | `run_ended` victory (í stað `victory`) | D E F# G# A upp í tvísöng, endar á opinni fimmund (`music_proto.py:332–333`) | stef |
| `sting_daudi` | 3,6 | `run_ended` death (í stað `game_over`) | A G F E niður, staldrar við B + F og fær ekkert svar (`:335–336`) | stef |
| `sting_run` | 1,2 | `run_started` | fimmund og áttund á langspil (`:338`) | stef |
| `sting_haed` | 2,0 | `floor_entered` á 2. hæð runs og síðar, seinkað um 700 ms í `AudioManager._delayed` (á eftir fótatakinu `descend`, V22) | efnisskjal pakkans | stef |
| `sting_innsigli` | 0,8 | `room_cleared` með `seal=True` (í stað `seal`) | efnisskjal pakkans | umbun |
| `sting_afrek` | 1,0 | `achievement_unlocked` (í stað `rune`) | efnisskjal pakkans | umbun |
| `sting_boss_natttroll`, `sting_boss_jolakottur`, `sting_boss_gryla` | 2,0 hvert | `BOSSES[id]["intro_ms"]` − 2000 ms eftir `boss_started`, svo það endi þegar bardaginn hefst; `boss_intro` helst við `boss_started` (viðbót ritara) | upphaf ostinatos Bossins, hægt | stef |

  `victory` og `game_over` eru áfram í `SOUND_IDS` (prófin festa listann) en atburðirnir spila stingerana. Eftir `sting_sigur` (4,0 s) hefst `dogun`. Seinkaðar spilanir eru í `AudioManager._delayed` (klukka `update`), hreinsaðar við `stop()` og `run_ended`.

**Skrár.**

<!-- skrar
N solhvorf/content/packs/v30_stingers.py
N tests/test_v30_music.py
B solhvorf/audio/audio.py
B solhvorf/audio/music.py
B solhvorf/audio/music_tracks.py
B solhvorf/audio/music_instruments.py
B solhvorf/audio/sounds.py
B tests/test_audio.py
S tests/test_state_m9.py :: test_m92_real_run_brazier_unlocks_first_light_and_sound: "rune" -> "sting_afrek"
T tests/expected_counts.py :: sounds 56 -> 65
T tests/expected_counts.py :: sound_ids 56 id -> 65 id
-->

- Nýjar: `solhvorf/content/packs/v30_stingers.py`, `tests/test_v30_music.py`.
- Breyttar (pakkinn á þær í bylgjunni): `solhvorf/audio/audio.py`, `music.py`, `music_tracks.py`, `music_instruments.py`, `sounds.py` (`render_notes`-leiðin); `tests/test_audio.py` (tvö gildi). Enginn annar pakki bylgju 6 snertir `audio/*` (V28 notar hljóð sem eru til; V29 skráir engin).
- Sameiginlegar (breytingu skilað sem kóðabút): `tests/test_state_m9.py`.

**Próf sem breyta væntu gildi.** `tests/test_audio.py::test_run_ended_victory_and_music_fades`: `counts.get("victory") == 1` → `counts.get("sting_sigur") == 1`. `::test_run_ended_death_plays_game_over`: `"game_over"` → `"sting_daudi"`. `tests/test_state_m9.py::test_m92_real_run_brazier_unlocks_first_light_and_sound`: `"rune" in calls` → `"sting_afrek" in calls`. Talnaskráin: `sounds` 56 → 65 og stingerarnir níu aftast í `sound_ids`, hlaðin 61 → 70. Standast óbreytt: `test_event_sounds` (línan `achievement_unlocked` fylgir), `test_boss_started_fades_in_boss_layer_and_defeat_fades_out` (ekkert Boss-lag tilbúið í prófinu, svo `boss_layer` spilar), `test_m9_feel_boss_phase_petrify_boss_die` (fasaskipti fara ekki gegnum `play`), `test_m9_menu_and_hub_have_no_music` (`audio.music is None`), 3 s prófin tvö (lögin eru ekki í `build_all()`; stingerarnir eru það).

**Viðmið.**

- `tests/test_v30_music.py`: öll viðmið V15 fyrir hvert lag (heil tala sýna í takti, stofnar ganga upp í lengd lagsins, samskeyti < 5%, ≥ 30% yfir 300 Hz nema `bordun` og `eldur`, engin klipping, hvert ástand + drón < 0 dBFS, smíðaskref miðgildi ≤ 2 ms, sama lag gefur sömu sýni); `test_badstofa_8_db_lower` (dBA50 blöndu 8 ± 1 dB undir `valmynd`); `test_boss_phases_switch_percussion_on_bar` (á alvöru sal: `boss_phase` 2 → næsti stofn í `Channel(1).get_queue()` er `slagverk_2`); `test_max_three_tracks_loaded` (minni stofna ≤ 10 MB); `test_prefetch_order`; `test_stingers` (hvert af níu: `analysis.checks` tómt; atburðurinn í töflunni spilar það einu sinni; `sting_boss_<id>` á réttum tíma; `sting_haed` 700 ms eftir `floor_entered` á 2. og 3. hæð, aldrei á 1.); `test_every_track_has_notes` (hvert lag og stinger hefur nótur úr efnisskjalinu; tómt fellir prófið með nafni sínu); `test_dogun_after_victory` (4,0 s eftir `run_ended` victory: `track == "dogun"`); `test_build_all_time` (`build_all()` ≤ 1,5 s á þessari vél).
- `--smoke 30000 --smoke-report --invariants` og `--smoke 20000 --smoke-siege` (umsátur, V06): stingerarnir sem atburðarásin nær spilast > 0; endurtakanleiki og 20000 skrefa þekjuprófið standast.
- `python main.py --audio-dump build/audio/v30` skilar 0; `music/metrics.txt` og `metrics.txt` án athugasemda.
- Þarf mannlega prófun: á fartölvuhátölurum, um 10 mínútur: `build/audio/v30/music/<lag>_<ástand>.wav` fyrir lögin sjö (20–32 s hvert, um 3 mínútur), Boss-lögin í fösum 1, 2 og 3 (`boss_<id>_fasi1.wav` …, um 3,5 mínútur) og stingerarnir níu (`sting_*.wav`, samtals um 18 s); svo í leiknum við stoppið eftir bylgju 7 (eitt run að Grýlu).

**Ekki hluti af pakkanum.** Kerfið sjálft (V15); ducking tónlistar undir stingerum og umhverfi (V45); lög fyrir varabossa (V34, V35 fá `boss_layer` þar til lag er samið); stillingarnar (V19).

**Skorið fyrst innan pakkans.** Eitt Boss-lag í þremur tóntegundum í stað þriggja laga (B1); einn slagverksstofn fyrir alla fasa; `dogun`; `sting_haed`. Aldrei skorið: `is`, `hellir`, `badstofa`, `sting_sigur`, `sting_daudi` og `sting_run`.

### V31 · Pökkun: `pyproject.toml`, `python -m solhvorf`, PyInstaller, `--selfcheck`

**Bylgja 6 · stærð M · úr: G1 · þarf á undan: V03, V05, V08, V09, V18**

**Markmið.** Leikinn má keyra án Python: `SOLHVORF.exe` í zip-skrá sem tvísmellt er á, með eigin tákni, vistun í notendamöppu og villuskýrslu. Þeir sem hafa Python ræsa hann með `python -m solhvorf` úr hvaða möppu sem er. Án þessa kemst leikurinn ekki út fyrir þróunarvélina; þjónar „aldrei frumgerð“ og gefur notandanum `.exe` til prófunar á fartölvu eftir bylgju 7. **Háð ákvörðun notanda um PyInstaller** (PyInstaller í sér-venv `.venv-build`, aldrei í `requirements.txt`). Sé svarið nei skilar pakkinn aðeins liðum 1–3; `packaging/`, `tools/build_exe.py`, `requirements-build.txt` og `THIRD-PARTY-NOTICES.txt` falla út.

**Hvað verður til.**

1. **Eitt útgáfunúmer.** `solhvorf/_version.py`: `__version__ = "3.0.0b1"` (viðbót ritara: G1 nefnir `"3.0.0"`, en það gildi setur V48 við útgáfu; „b1“ er fyrsta beta-smíðin). `solhvorf/__init__.py`: `from ._version import __version__` sem fyrsta lína (`_version.py` flytur ekkert inn, svo `import solhvorf` flytur hvorki inn pygame né efnispakka; efnisskráin hleðst í `content.ensure_loaded()`, V03). `config.py:11`: `VERSION = "1.0"` → `from ._version import __version__ as VERSION`. Aðalvalmyndin sýnir þá „v3.0.0b1“ í stað „v1.0“ (`states/main_menu.py:628`).
2. **`python -m solhvorf`.** `solhvorf/__main__.py` fær `main`, `parse_args`, `apply_addon_args`, `run_benchmark`, `run_scenes` og allt sem fyrri pakkar bættu í `main.py` (V06, V07, V09, V17, V18, V21 o.fl.), orðrétt, með algildum innflutningi (`solhvorf.…`) og `prog="solhvorf"`; endar á `if __name__ == "__main__": sys.exit(main())`. `main.py` verður: docstring, `import sys`, `from solhvorf.__main__ import apply_addon_args, main, parse_args, run_benchmark, run_scenes  # noqa: F401` og sama `__main__`-lína (prófin kalla á `main.main`, `main.parse_args` og `main.apply_addon_args`: `tests/test_p01_addons.py:466–473`, `tests/test_scenes.py:239`, `:248`).
3. **`pyproject.toml`** (V05 bjó skrána til með pytest-stillingum; þær standa óbreyttar). Bætt við: `[build-system] requires = ["setuptools>=69"]`, `build-backend = "setuptools.build_meta"`; `[project] name = "solhvorf"`, `dynamic = ["version"]`, `requires-python = ">=3.12"`, `dependencies = ["pygame-ce==2.5.8"]`; `[project.scripts] solhvorf = "solhvorf.__main__:main"`; `[tool.setuptools.dynamic] version = {attr = "solhvorf._version.__version__"}`; `[tool.setuptools.packages.find] include = ["solhvorf*"]`. `requirements.txt` helst óbreytt.
4. **`--selfcheck`** (ný viðbót við skipanalínuna; headless, skrifar ekkert): prentar línurnar hér að neðan og skilar 1 ef `__version__ != config.VERSION`, ef `addons.discover()`, `scenes.discover()` eða `sounds.ALL_IDS` er tómt, ef eining í `solhvorf/content/packs/` kastar við innflutning, eða ef `pygame.font.Font(None, 16).render("ÞÆÐÖ", …)` bregst. Grípur að `pkgutil`-leitin (`addons/__init__.py:77`, `scenes/__init__.py:82`) virki í frystri útgáfu. Strengir í `CLI` (`solhvorf/content/packs/v31_pakkun.py`, `reg.strings`):

| Lykill | Texti |
|---|---|
| `selfcheck` | athugar uppsetninguna (útgáfu, viðbætur, senur, efnispakka, letur) og hættir; 1 ef eitthvað vantar |
| `report` | skrifar líka úttak --smoke-report, --selfcheck og --benchmark í PATH |
| `sc_version` / `sc_mode` | útgáfa: {v} / keyrsla: {mode} (`frosin` eða `úr kóða`) |
| `sc_python` / `sc_pygame` | python: {v} / pygame-ce: {v} · SDL {sdl} |
| `sc_save` | vistun: {path} (`paths.save_file()`, ekkert búið til) |
| `sc_addons` / `sc_scenes` / `sc_packs` / `sc_sounds` | viðbætur: {n} / senur: {n} / efnispakkar: {n} ({names}) (`content.REGISTRY.packs`, V03) / hljóð-id: {n} |
| `sc_font` | letur: {state} (`í lagi` eða `VANTAR`) |
| `sc_ok` / `sc_fail` | Sjálfsprófun: í lagi / Sjálfsprófun: FELLUR ({what}) |

5. **`--report PATH`** (viðbót ritara): sömu línur og prentast (og traceback ef villa kemur upp) eru líka skrifaðar í PATH, UTF-8. Ástæða: með `console=False` er `sys.stdout` líklega `None` í `.exe` (ósannreynt hvort pípur frá `subprocess` berast), svo smíðahliðið les skrána.
6. **`packaging/solhvorf.spec`:** `Analysis(["main.py"], hiddenimports=collect_submodules("solhvorf"), excludes=["tkinter", "unittest", "pydoc", "pygame.tests", "pygame.docs", "pygame.examples"])`; `EXE(name="SOLHVORF", console=False, upx=False, icon="build/pack/icon.ico", version="build/pack/version.txt")` (`upx=False`: viðbót ritara, UPX eykur rangar vírusviðvaranir); `COLLECT(name="SOLHVORF")` (onedir). Hook pygame-ce (`.venv/Lib/site-packages/pygame/__pyinstaller/hook-pygame.py`) tekur DLL-skrárnar og `freesansbold.ttf`.
7. **`tools/build_exe.py`** (aðeins staðalsafn og pygame; föll prófanleg án PyInstaller): `make_ico(dest)`: `base = pygame.transform.scale(core.window.make_icon(), (16, 16))` (táknið úr V09 er 16 px grid ×2), myndir ×1, ×2, ×3, ×16 = 16, 32, 48, 256 px, hver sem PNG (`pygame.image.save` í `BytesIO`), ICO-haus `struct.pack("<HHH", 0, 1, 4)` og færslur `"<BBBBHHII"` (breidd 0 = 256) → `build/pack/icon.ico`. `write_version_file(dest, version)`: VSVersionInfo með `FileVersion` (3, 0, 0, 0), `ProductName` og `FileDescription` „SÓLHVÖRF“, `OriginalFilename` „SOLHVORF.exe“, `LegalCopyright` „Allur réttur áskilinn“ (tillaga við ákvörðun notanda um dreifingu og leyfi). Svo í röð: (1) tákn og útgáfuskrá; (2) `.venv-build/Scripts/python -m PyInstaller packaging/solhvorf.spec --noconfirm --clean --distpath dist --workpath build/pack/work` (vanti `.venv-build`: leiðbeiningar prentaðar og skilakóði 2); (3) í `dist/SOLHVORF/`: `THIRD-PARTY-NOTICES.txt`, `LICENSE` ef til, `licenses/LGPL-2.1.txt` úr `pygame/docs/generated/LGPL.txt` í `.venv-build` (skráin er til í `.venv`), `licenses/Python-LICENSE.txt` úr `sys.base_prefix/LICENSE.txt` (ósannreynt að hún sé til) og `LESTU.txt` (viðbót ritara; texti aðallotunnar: tvísmella, SmartScreen „More info → Run anyway“, hvar vistunin er); (4) **hlið**: `SOLHVORF.exe --selfcheck --report build/pack/selfcheck_exe.txt` skilar 0 og línurnar eru þær sömu og úr `python -m solhvorf --selfcheck` nema `keyrsla:`; `SOLHVORF.exe --smoke 1800 --smoke-report --report build/pack/smoke_exe.txt` skilar 0 og skýrslan er sú sama og úr kóða (smoke er endurtakanlegt); tímamörk 120 s hvort; (5) `dist/SOLHVORF-<__version__>-win64.zip` (mappan `SOLHVORF/`, ZIP_DEFLATED); stærð og sha256 prentuð. Skilakóðar: 0 í lagi, 1 hlið fellur, 2 tól vantar.
8. `requirements-build.txt`: ein lína, `pyinstaller==6.15.0` (fyrsta útgáfa með Python 3.14; aðallotan má festa nýrri þegar `.venv-build` er búið til með `python -m venv .venv-build` og `pip install -r requirements.txt -r requirements-build.txt`). `.gitignore`: `dist/`, `.venv-build/`.
9. `THIRD-PARTY-NOTICES.txt` (texti aðallotunnar): pygame-ce 2.5.8 (LGPL-2.1, slóð á frumkóða, safnaskrárnar má skipta út í onedir-möppunni), SDL2 og SDL2_mixer/_image/_ttf (zlib, textinn í heild), Python (PSF), `freesansbold.ttf` (GNU FreeFont, GPL með leturundanþágu), og hinar DLL-skrárnar sem hook pygame-ce tekur með (freetype, libpng, libjpeg, libtiff, libwebp, libogg, libopus, libxmp, portmidi, wavpack): heiti, leyfi og slóð.

**Skrár.**

<!-- skrar
N solhvorf/__main__.py
N solhvorf/_version.py
N solhvorf/content/packs/v31_pakkun.py
N packaging/solhvorf.spec
N tools/build_exe.py
N requirements-build.txt
N THIRD-PARTY-NOTICES.txt
N tests/test_v31_pakkun.py
B pyproject.toml
B main.py
B solhvorf/__init__.py
B solhvorf/config.py
B .gitignore
-->

- Nýjar: sjá blokkina (`THIRD-PARTY-NOTICES.txt` og `LESTU.txt`-textinn eru skrifaðir af aðallotunni).
- Breyttar (pakkinn á þær í bylgjunni): `pyproject.toml`, `main.py`, `solhvorf/__init__.py`, `solhvorf/config.py` (ein lína), `.gitignore`. Efnispakkar bylgju 6 snerta engar þeirra.
- Sameiginlegar (breytingu skilað sem kóðabút): engar. `README.md` (keyrsla úr kóða, `python -m solhvorf`, smíði `.exe`) uppfærir aðallotan.

**Próf sem breyta væntu gildi.** Engin. Prófin kalla á `main.main` o.fl., sem `main.py` flytur áfram. Senan `menu` breytist („v1.0“ → „v3.0.0b1“); ekkert próf festir textann (`grep VERSION tests/`: aðeins `SAVE_VERSION`).

**Viðmið.**

- `tests/test_v31_pakkun.py`: `test_python_m_solhvorf_smoke` (`[sys.executable, "-m", "solhvorf", "--smoke", "60"]` í undirferli úr rót verkefnisins skilar 0, tímamörk 120 s); `test_main_py_reexports` (`main.main is solhvorf.__main__.main`); `test_version_single_source` (`solhvorf.__version__ == config.VERSION`, PEP 440: `^\d+\.\d+\.\d+((a|b|rc)\d+)?$`); `test_pyproject` (`tomllib`: nafn, `requires-python`, `dependencies` eins og `requirements.txt`, inngangspunktur, pytest-stillingar V05 enn til); `test_requirements_untouched` (`requirements.txt` er aðeins `pygame-ce==2.5.8`; `requirements-build.txt` ein `pyinstaller==`-lína); `test_selfcheck_ok` (0; `viðbætur: {len(addons.discover())}` ≥ 16, `senur:` ≥ 46, `Sjálfsprófun: í lagi`; `SOLHVORF_HOME` tóm á eftir); `test_selfcheck_fails_without_addons` (`addons.discover` → `[]` gefur 1 og „FELLUR“); `test_report_writes_same_lines`; `test_make_ico` (haus `00 00 01 00 04 00`, stærðir 16, 32, 48, 0, hver mynd byrjar á `\x89PNG`, 256 px myndin hefur sömu liti og 16 px); `test_version_file`; `test_spec_settings` (`console=False`, `upx=False`, `name="SOLHVORF"`, `collect_submodules("solhvorf")`, `excludes`); `test_build_exe_without_venv_returns_2`.
- Smíðin (ef ákvörðunin um PyInstaller er já): `python tools/build_exe.py` skilar 0; mappan `dist/SOLHVORF/` ≤ 45 MB og zip ≤ 25 MB (áætlað 28–35 og 13–16 MB; mörkin eru viðbót ritara); `--smoke 1800` á `.exe` tekur mest 1,5 × tímann úr kóða.
- Þarf mannlega prófun: á Windows-vél án Python: afþjappa, tvísmella; SmartScreen-viðvörunin og „Run anyway“; leikurinn opnast í fullum skjá með tákninu, vistar í `%APPDATA%\Solhvorf`; `SOLHVORF_CRASH_TEST=20` (V18) sýnir villugluggann; Windows Defender fjarlægir ekkert.

**Ekki hluti af pakkanum.** Undirritun `.exe` (kostar, ákvörðun notanda), onefile, Nuitka, cx_Freeze, pygbag, pakkar fyrir macOS og Linux (leikurinn keyrir þar úr kóða), uppsetningarforrit, sjálfvirk uppfærsla, CI. Útgáfa á GitHub Release og lokasmíð `3.0.0` (V50). Útgáfunúmerið `3.0.0`, enska README og leyfisákvörðun (V48).

**Skorið fyrst innan pakkans.** Útgáfuskráin (`version=`), `LESTU.txt`, 48 og 256 px í tákninu (16 og 32 standa), stærðar- og tímamörkin. Aldrei skorið: `python -m solhvorf`, `--selfcheck`, eitt útgáfunúmer, og (ef ákvörðunin um PyInstaller er já) onedir-smíðin með hliðinu í lið 7.

### V32 · Herbergi með lögun og afbrigði

**Bylgja 6 · stærð L · úr: C8 · þarf á undan: V03, V21, V25, V26**

**Markmið.** Bardagaherbergi hætta að vera tómir rétthyrningar: lögun (göng, þrengsli, hólmi) breytir því hvernig bardagi er spilaður, og þrjú afbrigði sérherbergja bæta við ákvörðunum með kostnaði. Þjónar „aldrei frumgerð“ og „vilja annað run strax“.

**Hvað verður til.**

- **Hvar sniðmátin koma:** `FloorGenerator` og slembiröð hans eru ÓSNERT. Í `RunState.load_floor`, strax á eftir `FloorGenerator().generate(seed, hæð)` og á undan öllu öðru (sprungulista, `floor_surface`, props), kallar leikurinn á `world/templates.py::apply(floor, seed, hæð)` og svo `world/variants.py::apply(floor, seed, hæð, open_ids)`. Bæði eru hrein föll með eigin slembiröð (`Random(mix_seed(seed, hæð) ^ salt ^ room.index)`, `salt = 0x7E3A` og `0x7A21`). `templates.apply` breytir aðeins `floor.tiles` innan herbergja með `room.type == "combat"` (ekki `"elite"`; T_FLOOR, T_CRACK, T_ICE, T_BONES → T_WALL) og `room.template`, `room.anchor`. `variants.apply` breytir `room.variant` og `floor.secrets`, og má breyta `T_WALL → T_FLOOR` utan herbergja AÐEINS á reitum leyniherbergis (skráðir í `floor.secrets[i].tiles`, auk eins veggreits opsins). Regla fyrsta runs (V25: `variety_on`): á vistun án lokins runs er hvorugt kallað, svo próf sem nota nýja vistun sjá hæðina eins og nú.
- **Sjö sniðmát** (`TEMPLATES`, rúmfræðin er viðbót ritara; hnit innan innra gólfs herbergis, w × h = 11–20 × 8–13):

| id | Nafn | Lögun |
|---|---|---|
| `sulnagong` | Súlnagöng | Tvær raðir af 2 × 2 súlum eftir lengri ás, í ⌊s/3⌋ og s − ⌊s/3⌋ − 2 á styttri ásnum (s = lengd hans); súla á 4 tiles fresti, 2 tiles frá veggjum |
| `hringur` | Hringur | Sex 2 × 2 súlur jafndreifðar á sporbaug um miðju, radíusar (w/2 − 3, h/2 − 3) tiles |
| `threngsli` | Þrengsli | Tveir 1 tile þykkir veggstubbar þvert á lengri ásinn í miðju hans, frá báðum veggjum, með 3 tiles skarði í miðjunni |
| `kross` | Kross | Hornin fjögur fyllt, 3 × 2 tiles hvert: herbergið verður plús |
| `holmur` | Hólmur | Einn 4 × 3 klettur í miðju; `room.anchor` = næsta gólf-tile við miðjuna utan klettsins (verðlaun falla þar) |
| `rustir` | Rústir | 6–9 stakir 1 × 1 steinar á slembnum gólf-tiles, minnst 2 tiles (Chebyshev) á milli |
| `vinkill` | Vinkill | Einn fjórðungur ((⌊w/2⌋ − 1) × (⌊h/2⌋ − 1), í horni) fylltur, aðeins fjórðungur án dyra á sínum veggjum: herbergið verður L |

- **Reglur** (öllum fylgt, annars næsta sniðmát í stokkaðri röð, og standist ekkert er herbergið óbreytt): hvert bardagaherbergi fær sniðmát með líkum 0,85 (viðbót ritara), jafnar líkur á milli; súlur kortagerðarinnar haldast; engin ný veggur á dyra-tile, á tveimur tiles innan við hverjar dyr, á eldstæði, á tunnu né á 3 × 3 miðju (nema Hólmur, sem setur `anchor`); allar dyr og miðja (eða `anchor`) tengjast (flood fill); allar leiðir minnst 2 tiles breiðar (2 × 2 fótspor kemst milli allra dyra); minnst 60 gólf-tiles eftir. `Room.center_tile()` og `center_px()` skila `anchor` ef hann er settur, annars miðju eins og nú. Bragur, atburðir, gígar, staðsetning vera og `FlowField` lesa tiles og laga sig sjálf; `addons/detail.py` bakar nýju veggina eins og súlur.
- **Afbrigði** (`room.variant`; `room.type` og talningin 7 tegundir / 10 herbergi / 4 bardagaherbergi haldast; skráð með `reg.unlock("variant", id, afrek, nafn)` og síuð með `gate_of(game).allowed("variant", ids)`, V21), skorin fyrst innan pakkans:
  - **Blótsteinn** (`blotsteinn`, afbrigði kistuherbergis á 25% hæða, `unlock` `fylgja5`): í stað `Chest` stendur `Altar` (nýr Prop) í miðju herbergisins. E opnar `states/altar.py` (sama snið og `states/event.py`), EIN fórn: 2 líf → rúnaval úr 3 (aðeins ef líf ≥ 3); 40 lýsi → Rauðskinnublað; 50 silfur → +2 hámarkslíf (mest 10). Líf sem er fórnað fer með `player.pay_hp(2, "blotsteinn")`: `hp = max(1, hp − n)`, `hp_changed`, ekkert `player_hit`, engar i-frames, ekki talið í `hearts_lost` (viðbót við lagfæringu: minnst 1), svo Rosahringur, Kleinur V43 og afrekið `near_death` bregðist ekki við. Enginn haugur Haugbúa við blótstein. Textar: „Blótsteinn“, „[E] Færa fórn“, kostir „Fórna 2 lífum“, „Fórna 40 lýsi“, „Fórna 50 silfri“, „Ganga burt“ (viðbót ritara).
  - **Álagablettur** (`alagablettur`, í einu bardagaherbergi á 40% hæða, ekki því sem hefur atburð, fund, brag eða húð Þorgeirsbola; `unlock` `weather`): blettur á gólfinu sem ekki má slá. Þegar herbergið er hreinsað: „[E] Rjúfa álögin“; `RunState.start_curse_fight(room, budget, curse)` (`states/run.py`): `room.state = "cursed"`, hurðir læsast, `director.start(...)` með budget herbergisins, og í lokin `room_cleared(cursed=True)` og `room.state = "cleared"`; invariant I13 undanskilur `"cursed"`. Bölvaða bylgjan kemur með einum af þremur álögum (eigin slembiröð): *í myrkri* (`light_mult` × 0,6 og eldstæði herbergisins slokkna), *tvöfalt* (budget × 1,5 í einni bylgju), *á tíma* (45 s; eftir það tvær Sendingar á 5 s fresti, með 800 ms spawn-viðvörun gegnum `director`, mest 4 Sendingar á lífi í senn og innan „mest 14 á lífi“, merktar `extra = True` svo I10 undanskilji þær, V26). Umbun: hjarta (2 líf), 25–35 silfur og 50% líkur á Rauðskinnublaði.
  - **Leyniherbergi** (`leyniherbergi`, 35% hæða, `unlock` `flares10`): 5 × 4 tiles grafið í fast berg með eins tile vegg að gangi eða herbergi, snertir ekkert annað (geymt í `floor.secrets`, ekki `floor.rooms`). Sprunginn veggur (`SecretWall`) glitrar aðeins í ljósi eldstæðis eða Blossa; Blossi innan 80 px eða þrjú högg opna hann (vegg-tile → gólf, gólfmyndin bökuð aftur einu sinni). Inni eitt af (vægi): 60 silfur (40), hjarta og 30 lýsi (30), rúnaval úr 2 (20), huldukona sem gefur staf (10; `StaveGift(Prop)` í `entities/props.py`, EKKI `Npc`, svo „einn `Npc` á hæð“ (I14, `test_p21_events.py:138`) standist). Fylgjan (P21) bendir á vegginn innan 130 px; kortið sýnir leyniherbergið eftir að það opnast.

**Skrár.**

<!-- skrar
N solhvorf/content/packs/v32_herbergi.py
N solhvorf/world/templates.py
N solhvorf/world/variants.py
N solhvorf/addons/v32_herbergi.py
N solhvorf/states/altar.py
N solhvorf/scenes/v32_herbergi.py
N tests/test_v32_templates.py
N tests/test_v32_variants.py
B solhvorf/states/run.py
B solhvorf/world/room.py
B solhvorf/entities/props.py
B solhvorf/ui/minimap.py
B solhvorf/addons/haunts.py
B solhvorf/addons/detail.py
S solhvorf/qa/invariants.py :: I14 telur Altar sem kistu hæðarinnar (afbrigðið blotsteinn); I13 undanskilur room.state == "cursed"
S solhvorf/entities/player.py :: pay_hp(n, reason): hp = max(1, hp - n), emit hp_changed; ekkert player_hit, engar i-frames (V28 á skrána og setur inn)
T tests/expected_counts.py :: addon_names + "v29_verur" -> + "v32_herbergi"
-->

- Nýjar: efniseiningin, `world/templates.py`, `world/variants.py`, viðbótin (álagablettur, glit leyniveggjar, endurbökun), `states/altar.py`, sena, tvær prófunarskrár.
- Breyttar (pakkinn á þær í bylgjunni): `states/run.py` (`load_floor` kallar á föllin tvö; `_special_props` býr til `Altar` í stað `Chest` í afbrigðinu; `start_curse_fight`), `world/room.py` (`anchor`, `template`, `variant`), `entities/props.py` (`Altar`, `SecretWall`, `StaveGift`), `ui/minimap.py` (leyniherbergi), `addons/haunts.py` (enginn haugur við blótstein), `addons/detail.py` (aðeins ef 1 × 1 steinar teiknast ekki rétt sem veggur).
- Sameiginlegar (kóðabút skilað): `qa/invariants.py` (I14 í V06: „einn `Chest`“ verður „einn `Chest` eða einn `Altar`“; I13 undanskilur bölvað herbergi; enginn eigandi í bylgju 6: samsetning), `entities/player.py` (`pay_hp`, orðrétt; V28 á skrána og setur hana inn).

**Próf sem breyta væntu gildi.** `tests/test_p26_perf.py::test_inapplicable_addons_draw_nothing` (`addon_names`): + `"v32_herbergi"`. Standast óbreytt: `tests/test_generator.py::test_size_and_room_types`, `::test_decor` og öll próf kortagerðarinnar (hún er ósnert), `tests/test_state_stack.py::test_floor_has_chest_rune_stone_and_merchant_in_room_centers` (ný vistun: engin afbrigði), próf sem ganga inn í bardagaherbergi á `fallback_seed` (engin sniðmát á nýrri vistun).

**Viðmið.**
- `tests/test_v32_templates.py`: `test_generator_output_unchanged` (`FloorGenerator` gefur sömu tiles og fyrir pakkann); `test_templates_rules_1000_seeds` (1000 seeds × 3 hæðir: hvert herbergi tengt, 2 tiles leiðir milli allra dyra, ≥ 60 gólf-tiles, enginn nýr veggur á vernduðum tile, aðeins bardagaherbergi); `test_same_seed_same_templates`; `test_every_template_used` (hvert sjö kemur fyrir á 1000 seeds); `test_flowfield_through_threngsli` (vera nær Sunnu gegnum skarðið á innan við 10 s á ALVÖRU hæð); `test_reward_lands_on_anchor_in_holmur`; `test_new_static_objects_not_in_walls` (sama snið og `tests/test_p27_balance.py::test_static_new_objects_not_on_props_or_each_other`, eftir sniðmát).
- `tests/test_v32_variants.py`: tíðni 25 / 40 / 35% ± 5 yfir 2000 seeds; Blótsteinn: hver fórn einu sinni og aðeins ein; `test_sacrifice_is_not_a_hit` (engin `player_hit`, engar i-frames, `hearts_lost` óbreytt, Rosahringur kviknar ekki); Álagablettur: hvert álag og umbunin á alvöru hæð, `test_curse_fight_state_and_doors` (`"cursed"` → læstar hurðir → `room_cleared(cursed=True)` → opnar; I13 brotnar ekki), `test_curse_sendings_warned_and_capped` (800 ms viðvörun, mest 4 í senn); Leyniherbergi: aldrei í öðru herbergi, opnast af Blossa innan 80 px og eftir þrjú högg, ekki fyrr; `test_secret_tiles_only_change_outside_rooms` (utan herbergja breytast aðeins reitir í `floor.secrets[i].tiles`); `test_secret_gift_is_not_npc`; `test_templates_only_in_combat_rooms` (Elite-herbergi óbreytt); `test_no_variants_on_new_save`. Próf á stillanlegum tölum lesa þær úr `TEMPLATES` og config-töflu afbrigðanna (ekki bókstaf); aðeins reglur eru bókstafir.
- `tests/test_state_stack.py::test_m6_smoke_6000_steps_covers_fights_and_is_deterministic` og 20 000 skrefa þekjuprófið standast; `python main.py --smoke 30000 --smoke-report --invariants` og `--smoke 30000 --fresh` skila 0 (invariant „vera föst í vegg“ grípur sniðmát sem lokar veru inni).
- Senur `room_templates_sheet` (sjö herbergi, hvert með sínu sniðmáti), `blotsteinn`, `alagablettur`, `leyniherbergi`.
- Benchmark ≤ 16,6 ms; bökun hæðar með sniðmátum einu sinni (mæld í `load_floor`, < 30 ms).
- Þarf mannlega prófun: hvort Þrengsli og Vinkill eru skemmtileg eða aðeins þröng; hvort leyniveggurinn sést nógu vel í ljósi.

**Ekki hluti af pakkanum.** Annar bragur per biome (tillaga 8c); breyting á kortagerðinni sjálfri, fjölda herbergja eða gangum; val milli leiða.

**Skorið fyrst innan pakkans.** Afbrigðin þrjú: fyrst Leyniherbergi, svo Álagablettur, svo Blótsteinn (sjá skurðarröð ákvarðana). Án þeirra falla `states/altar.py`, `entities/props.py`, `ui/minimap.py` og `addons/haunts.py` út og sniðmátin sjö standa ein.

## 6.7 · Bylgja 7 · Stórt efni og saga (`v3-beta`)

### V33 · Bossarnir þrír fá teiknaða ramma

**Bylgja 7 · stærð L · úr: A5 (Bossar, 20 grid) · þarf á undan: V03, V06, V11**

**Markmið.** Stærstu verur leiksins (96 px á skjá) hreyfa sig sjálfar: Nátttröllið lyftir hrammi og skellir honum niður, Jólakötturinn hniprar sig og stekkur, Grýla sveiflar pokanum með handleggjunum. Líkaminn segir hvað er að koma, ásamt viðvöruninni sem er til. Þjónar „aldrei frumgerð“ og „skilja án leiðbeininga“.

**Hvað verður til.**

- 20 grid, 48 × 48, skráð í `solhvorf/content/packs/v33_bossar.py` (`reg.sprites`). Hvert er afrit af grunngridi Bossins (`natttroll`, `jolakottur`, `gryla` í `SPRITES`) þar sem aðeins raðirnar sem breytast eru endurteiknaðar: sama `eye`, sami fjöldi `*`-pixla, aðeins stafir sem grunngridið notar auk `.`.
- Rammasettin fara í `anim.FRAMESETS` (tafla V11 í `render/anim.py`), fyllt í `register(reg)` pakkans. Ramminn er valinn eftir FSM-stöðu (`intro`, `idle`, `telegraph`, `active`, `recover`, `transition`, `dazed`, dauði) og `self.pattern`; tímar, form, tölur og atburðir árása eru óbreyttir. Hreyfingin sem er til (andardráttur, hnipur í aðdraganda, teygja í árás, kremja við högg, titringur) leggst áfram ofan á rammann.

| Boss | Grid | Notað þegar (viðbót ritara: vörpunin) |
|---|---|---|
| Nátttröllið | `natttroll_step_0`, `natttroll_step_1` | ganga: `int(anim_dist // 9) % 4` → grunnur, `step_0`, grunnur, `step_1` |
| | `natttroll_slam_up` | `telegraph` Jarðhöggs eftir `SLAM_RISE_FROM` (0,55) hluta aðdragandans (`natttroll.py:46`); áður grunnur með hnipri |
| | `natttroll_slam_down` | `active` Jarðhöggs og fyrstu 140 ms `recover` |
| | `natttroll_throw` | `telegraph` Grjótkasts (hrammur aftur með stein) |
| | `natttroll_charge` | `telegraph` og `active` Áhlaups (höfuðið niður, hallar fram) |
| | `natttroll_roar` | `telegraph` og `active` Öskurs (ginið opið) |
| Jólakötturinn | `jolakottur_walk_0`, `_walk_1` | ganga (5 px skref): grunnur, `walk_0`, grunnur, `walk_1` |
| | `jolakottur_crouch` | `telegraph` Stökks og Skuggastökks (`snuff`); fyrstu 140 ms `recover` þeirra |
| | `jolakottur_leap` | `active` Stökks og Skuggastökks |
| | `jolakottur_claw` | `telegraph` og `active` Klórs |
| | `jolakottur_hiss` | `telegraph` og `active` Íshvæss |
| Grýla | `gryla_walk_0`, `gryla_walk_1` | ganga (9 px skref): grunnur, `walk_0`, grunnur, `walk_1` |
| | `gryla_sack_back` | `telegraph` Pokasveiflu |
| | `gryla_sack_swing` | `active` Pokasveiflu og fyrstu 140 ms `recover`; pokinn sjálfur er áfram áhrif `show_gryla` (`_draw_sack_trail`, `addons/show_gryla.py:1512–1554`), ramminn sýnir handleggi og reipi |
| | `gryla_ladle` | `telegraph` og `active` Sleifakasts |
| | `gryla_stomp_up`, `gryla_stomp_down` | `telegraph` og `active` Stapps |

- Grunngridið helst í: `intro`, `transition`, dauða, „Dagar uppi“ (steinninn), Köllum á syni og Myrkrinu; vönkuð Grýla notar `g_gryla_dazed` eins og nú.
- `Boss.frame_name()` í `entities/bosses/base.py` (fallið skilar grunnnafninu ef settið eða gridið vantar); `sprite_image()` (`base.py:381–383`) og `anim_geometry()` nota það. `self.sprite` er áfram grunnnafnið (prófin lesa það).

**Skrár.**

<!-- skrar
N solhvorf/content/packs/v33_bossar.py
N solhvorf/scenes/v33_bossar.py
N tests/test_v33_bossar.py
B solhvorf/entities/bosses/base.py
B solhvorf/entities/bosses/natttroll.py
B solhvorf/entities/bosses/jolakottur.py
B solhvorf/entities/bosses/gryla.py
B solhvorf/addons/show_natttroll.py
B solhvorf/addons/show_jolakottur.py
B tests/test_p11_natttroll.py
B tests/test_p12_jolakottur.py
-->

- Nýjar: `content/packs/v33_bossar.py`, `scenes/v33_bossar.py`, `tests/test_v33_bossar.py`.
- Breyttar (pakkinn á þær í bylgjunni): `entities/bosses/base.py` (`frame_name`, `sprite_image`, `anim_geometry`; setur sjálfur inn orðrétta línu V37 efst í `enter_active`: `self._emit("boss_attack", boss_id=self.boss_id, pattern=self.pattern)`), `natttroll.py` (`sprite_image` `:688`, `draw` `:727–742`, augu í `draw_emissive` `:792`), `jolakottur.py` (`fur_image` `:119–140` fær nafn rammans, `sprite_image` `:563–575`, augu `:599`), `gryla.py` (`sprite_image` `:347–351`, myndir innkomu og dauða `:423`, `:452`, augu í `draw_emissive` `:509–`), `addons/show_natttroll.py` og `addons/show_jolakottur.py` (V33 á þær í bylgju 7 en breytir aðeins einni orðréttri línu V34 í hvorri: `_active` les `run.floor_boss() == BOSS_ID`, `show_natttroll.py:866` og `show_jolakottur.py:571`; innkoma og dauði teiknast áfram úr grunngridinu), og eitt próf í hvorri prófunarskrá.
- Sameiginlegar (breytingu skilað sem kóðabút): engar. `render/anim.py` breytist ekki (settin fara í `FRAMESETS` úr pakkanum).

**Próf sem breyta væntu gildi.** Væntingin fylgir ramma stöðunnar (A5):

- `tests/test_p11_natttroll.py::test_daybreak_beam_and_stone_spreads_then_normal` (`:296`): eftir að vankinu lýkur er `sprite_image()` borin saman við `assets.sprite(boss.sprite, …)` → `assets.sprite(boss.frame_name(), …)`. Hvers vegna: tröllið er þá í stöðu sem hefur eigin ramma; fullyrðingin (engin steinskel eftir, teikningin eins og venjuleg teikning stöðunnar) helst. `:272` (meðan á vankinu stendur) er óbreytt: „Dagar uppi“ notar grunngridið.
- `tests/test_p12_jolakottur.py::test_lit_cat_uses_gloss_toward_light` (`:280`): `fur_image(…, "jolakottur", …)` → `fur_image(…, c.frame_name(), …)` ef kötturinn gengur eftir skrefið; `coder` skráir hvort þurfti.
- Standa: `tests/test_p02_anim.py::test_boss_breathes`, `::test_boss_telegraph_crouches_and_active_expands` (hnipur leggst áfram ofan á), `::test_jolakottur_outside_light_draws_nothing` og augnaprófin (`:416–491`, sami augnlitur), `tests/test_p12_jolakottur.py::test_dark_cat_nothing_on_main_layer_only_near_eyes_on_emissive`, `tests/test_p13_gryla.py` (g_-gridin óbreytt).

**Viðmið.**

- **Röð innan pakkans (48 × 48 stellingar teiknaðar blint).** Skref 1, eitt `coder`-kall: `frame_name()`, `FRAMESETS`-skráningin og AÐEINS `natttroll_slam_up` og senan `v33_probe_slam_strip` (Jarðhögg frá aðdraganda til hvíldar). `coder` hættir og skilar. Aðallotan ber `v33_probe_slam_strip_strip.png` saman við `n_slam_strip_strip.png` og `boss_idle_strip_strip.png` (`build/screens/scenes/p30_post/`) og samþykkir eða sendir eina leiðréttingu. Skref 2: hin sex grid Nátttröllsins og `v33_natttroll_frames_strip`; aðallotan skoðar. Skref 3: Jólakötturinn og Grýla.
- `tests/test_v33_bossar.py`: `test_20_grids_shape_letters_and_eyes` · `test_walk_frames_share_upper_rows` (raðir 0–27 göngu- og skrefaramma = grunngridsins) · `test_frame_follows_state[natttroll|jolakottur|gryla]` (hvert mynstur þvingað í ALVÖRU sal, `scenes.base.boss_hall`; ramminn í hverri stöðu eins og taflan) · `test_three_grids_per_attack_cycle` (aðdragandi → árás → hvíld notar ≥ 3 ólík grid) · `test_unlit_cat_frames_only_eyes` (hver rammi kattarins utan ljóss: ekkert á aðallagi, aðeins augnapixlar á emissive) · `test_daybreak_and_intro_use_base_grid` · `test_no_new_surface_after_warmup` (umsátur V06, 600 rammar per Boss) · `test_logic_unchanged` (`game.run(smoke_steps=1800)`: sama atburðaskrá með tóm og full rammasett).
- Hliðið: umsátur allra Bossa (V06) og `--smoke 30000 --smoke-report --invariants` skila 0 (aðeins teikning breytist).
- Senur fyrir og eftir: `boss_idle_strip`, `n_slam_strip`, `n_roar`, `n_boulders`, `j_pounce_strip`, `j_claw`, `j_hiss`, `g_stomp_strip`, `g_sack`, `g_ladles`, `g_dazed`, `boss_natttroll`, `boss_jolakottur`, `boss_gryla`; nýjar `v33_probe_slam_strip`, `v33_natttroll_frames_strip`, `v33_jolakottur_frames_strip`, `v33_gryla_frames_strip`, `v33_walk_strip` (Bossarnir þrír ganga).
- Þarf mannlega prófun: hvort stellingarnar lesast á 60 FPS með viðvörununum (sést árásin fyrr á líkamanum en á rauða forminu?).

**Ekki hluti af pakkanum.** Varabossar V34 og V35 (geta fyllt `FRAMESETS` úr eigin pökkum á sama sniði); raddir (V37); breyting á tímum, mynstrum, vægi eða þröskuldum; ný grid fyrir innkomu eða dauða.

**Skorið fyrst innan pakkans.** Gönguramminn (`step`, `walk`: 6 grid), svo `natttroll_throw` og `jolakottur_hiss`. Aldrei skorið: aðdraganda- og árásarrammar Jarðhöggs, Stökks og Pokasveiflu.

### V34 · Varaboss: Djákninn á Myrká

**Bylgja 7 · stærð L · úr: C6 (fyrri) · þarf á undan: V03, V06, V10, V17, V21, V25, V28**

**Markmið.** 38% af runinu er sami Boss-bardaginn í hvert sinn; Djákninn getur komið í stað Nátttröllsins á 1. hæð, sem allir leikmenn ná. Reglan er hlutur í salnum (klukkan), svo leikmaður sem les salinn vinnur: „nýtt í tíunda runi“ og „skilja án leiðbeininga“. Pakkinn smíðar líka almennt val varabossa sem V35 notar.

**Hvað verður til.**

- **Djákninn** (`BOSSES["djakni"]`, klasi `Djakni` í `entities/bosses/djakni.py`, skráður með `reg.boss(..., card=(titill, lína))`; regluspjald V10, textann skrifar aðallotan í efnisskjal pakkans): HP 850, radíus 14, hraði 95, þröskuldar (0,6; 0,25), innkoma 3400 ms, `transition_ms` 1500, `death_ms` 2500, `idle_ms` [800, 700, 500], `speed_mult` [1,0; 1,1; 1,2] (síðustu fjögur viðbót ritara). Sleppir silfri 1. hæðar (`SILVER["boss"][0]`). `HALL_BARREL_S["djakni"] = 30`.
- **Nafnið:** `reg.boss` skrifar ekki `ENEMY_NAMES` (V03), en Boss-stikan (`ui/hud.py:552`), nafnspjaldið (`states/run.py:1151`), `addons/boss_frame.py:553` og orsakarlínan á Game over (`states/game_over.py:258`) lesa nafnið þaðan; því `reg.strings("ENEMY_NAMES", {"djakni": "Djákninn á Myrká"})`.
- **Regla: klukkan.** Djákninn er genginn aftur og tekur alltaf hálft damage (`vulnerable_mult` 0,5). Í salnum hangir kirkjuklukka (`Bell`, nýr Prop, 1 tile innan við eldstæðið fjærst hliðinu; salurinn hefur fjögur eldstæði í hornum). Haldi Sunna E í 500 ms við klukkuna (innan `PLAYER["interact_radius"]`) og logi eldstæðið við hana, hringir hún: Djákninn fellur af baki, vankaður 2600 ms og tekur × 2 damage á meðan; svo 9000 ms þar til hringja má aftur (3. fasi 7000 ms). Ábending „[E] Hringja klukkunni (haltu)“; slökkt eldstæði: „Klukkan þegir í myrkri“ (viðbót ritara). Sagan endar eins: klukknahringingin bjargaði Guðrúnu.

| Mynstur | tele / active / recover (ms) | Damage | Lýsing |
|---|---|---|---|
| `reid` Reið | 650 / 1400 / 900 | 2 | Línuviðvörun þvert yfir salinn, 28 px breið; hann ríður hana á 300 px/s; 1 / 2 / 3 í röð eftir fasa, 450 ms á milli (hver með eigin 650 ms viðvörun) |
| `krumla` Krumla | 500 / 150 / 700 | 1 | 100° bogi, 46 px; dregur Sunnu 36 px að honum (`move_circle`, stöðvast við vegg og hlið salarins) |
| `grafir` Opnar grafir | 900 / 150 / 600 | 1 | 3 / 4 / 6 hringir r 22 við Sunnu; gröfin situr eftir í 5000 ms og hægir um 30% (`add_zone`, ekki rautt eftir höggið) |
| `mani` Máninn hverfur | 800 / 0 / 500 | 0 | Frá 2. fasa, 14 000 ms á milli (3. fasi 12 000 ms): hann slekkur á eldstæðinu við klukkuna. Viðvörun: loginn flöktir og máninn dofnar, ekki rautt |

- Vægi (viðbót ritara): 1. fasi `{reid 3, krumla 4, grafir 3}`; 2. fasi `{reid 4, krumla 3, grafir 3, mani 2}`; 3. fasi `{reid 4, krumla 3, grafir 4, mani 2}`; `mani` aðeins þegar cooldown er liðinn (eins og `snuff` Jólakattarins). recover-tímar Reiðar, Krumlu og Grafa, active-tímar og vægin eru viðbót ritara.
- **Innkoma** (`addons/show_djakni.py`, 3400 ms): Djákninn ríður inn á gráum hesti gegnum hliðið, nemur staðar í miðjum sal og kallar orðrétt: «Máninn líður, dauðinn ríður. Garún, Garún!» Innkoman fylgir sama ferli og hinir Bossarnir (`play_intro`, sleppt með Bili ef hann hefur sést). Grid: Djákninn á hesti 32 × 32, fallinn 32 × 16, klukka 16 × 16 í `EXTRA_SPRITES`; hreyfistíll `"trot"`.
- **Almennt val varabossa** (`solhvorf/world/boss_select.py`, nýtt): varaboss er hver Boss í `BOSSES` með lykilinn `"alt_floor"` (Djákninn: `"alt_floor": 1`; V35 skráir Orminn með `2`, svo engin sameiginleg tafla þarf). `select(game, ctx, hæð)` er reiknað einu sinni í `load_floor` og geymt í `ctx.floor_boss[hæð]`; `RunState.floor_boss()` skilar því og `hall_boss_id()` les það í stað `ctx.biome.boss`. Varaboss kemur til greina aðeins ef (a) hann er opinn (`gate_of(game).is_open("boss", id)`, V21), (b) `variety_on(game)` (V25) og (c) upprunalegi Bossinn hefur `meta["bosses_defeated"][id] ≥ 1`; þá 50 / 50 með `Random(mix_seed(seed, hæð) ^ 0xB055)`, en sá sem sjaldnar hefur verið sigraður fær 65%. Nýopnaður varaboss (`fresh("boss")`) kemur örugglega í næsta runi. `ctx.forced_boss = {hæð: id}` þvingar (próf, umsátur V06, debug); heiðarlegi botinn (V17) fær það með nýrri færibreytu `Sim(..., boss=None)` (gefin: `ctx.forced_boss = {biome: boss}` við uppsetningu) og rofanum `--boss ID` í `solhvorf/sim/play.py` (kóðabútar, sjá Skrár). `prepare_hall(floor)` á Boss-klasanum (sjálfgefið ekkert) er kallað í `load_floor` á undan `floor_surface` (Ormurinn notar það).
- Atriði Nátttröllsins og Jólakattarins virkja sig eftir `run.floor_boss() == BOSS_ID` í stað `biome.boss == BOSS_ID` (`addons/show_natttroll.py:866`, `addons/show_jolakottur.py:571`), svo þau baka ekki sal sinn þegar varaboss er í honum.
- **Vistun:** `reg.save_default(("meta", "bosses_defeated", "djakni"), 0)`; `deep_merge` fyllir eldri skrár. Vopnaskilyrði („Boss hæðar n“) eru þegar í V28: sigur á Djáknanum uppfyllir skilyrði Slöngvu og Rimmugýgs.
- `--smoke-report` telur Djáknann sjálfkrafa (`game.py:451` notar `.get`). Í `--smoke` kemur hann eftir að botinn hefur sigrað Nátttröllið (smoke-vistunin á þá lokið run og hliðin eru af).
- `unlock` = `natttroll2` (Nátttröllið sigrað 2×).

**Skrár.**

<!-- skrar
N solhvorf/content/packs/v34_djakni.py
N solhvorf/entities/bosses/djakni.py
N solhvorf/world/boss_select.py
N solhvorf/addons/show_djakni.py
N solhvorf/scenes/v34_djakni.py
N tests/test_v34_djakni.py
B solhvorf/states/run_boss.py
B solhvorf/states/run.py
S solhvorf/addons/show_natttroll.py :: _active les run.floor_boss() == BOSS_ID
S solhvorf/addons/show_jolakottur.py :: _active les run.floor_boss() == BOSS_ID
S solhvorf/qa/siege.py :: SiegeDirector setur ctx.forced_boss svo hver Boss í BOSSES, líka varabossar, fái eitt umsátur
S solhvorf/sim/harness.py :: Sim(..., boss=None) setur ctx.forced_boss = {biome: boss} við uppsetningu
S solhvorf/sim/play.py :: --boss ID sent í Sim
T tests/expected_counts.py :: boss_ids ("natttroll", "jolakottur", "gryla") -> + "djakni"
T tests/expected_counts.py :: addon_names + "v32_herbergi" -> + "show_djakni"
-->

- Nýjar: efniseiningin, Bossinn, valið, atriðið, sena, próf.
- Breyttar (pakkinn á þær í bylgjunni): `states/run_boss.py` (`hall_boss_id`, `floor_boss`), `states/run.py` (`load_floor` reiknar valið og kallar `prepare_hall`).
- Sameiginlegar (kóðabút skilað): ein orðrétt lína í hvoru atriði (V33 á skrárnar í bylgjunni og setur hana inn) og í `qa/siege.py` (V06; enginn eigandi: samsetning); `sim/harness.py` og `sim/play.py` (um 5 línur; enginn eigandi í bylgju 7: samsetning). Kóðabútur V37 á `states/run.py`, sem V34 á í bylgjunni, er ekki orðréttur og fer til samsetningar.

**Próf sem breyta væntu gildi.**
- `tests/test_save.py::test_default_save_matches_section_25` (`boss_ids`): `meta["bosses_defeated"]` þrír lyklar → fjórir (`djakni: 0`), því Bossunum fjölgar. `tests/test_p26_perf.py::test_inapplicable_addons_draw_nothing` (`addon_names`): + `"show_djakni"`.
- Standast óbreytt: `tests/test_progression.py::test_slongva_requires_natttroll`; `tests/test_state_stack.py::test_m7_5_smoke_20000_covers_all_bosses_victory_and_death` (fullyrðir hlutmengi; Nátttröllið er sigrað áður en Djákninn kemur til greina); próf sem vænta `ctx.bosses_defeated == ["natttroll"]` í alvöru runi (ný vistun gefur upprunalega Bossinn); `tests/test_boss_phases.py` og `tests/test_bosses.py` (Bossarnir þrír ósnertir).

**Viðmið.**
- `tests/test_v34_djakni.py`, allt í ALVÖRU sal á ALVÖRU 1. hæð: `test_half_damage_except_after_bell` (100 damage → 50; eftir hringingu 200 í 2600 ms, svo 50); `test_bell_needs_lit_brazier_and_500_ms` (499 ms ekkert; slökkt eldstæði ekkert; cooldown 9000 / 7000 ms); `test_mani_snuffs_bell_brazier_from_phase_2`; eitt próf per mynstur með tölunum í töflunni (viðvörun sést allan tele-tímann, damage aðeins í active); `test_phases_at_60_and_25_percent`; `test_never_leaves_hall` (3. fasi, 60 s, hver rammi innan `boss_room`); `test_selection_rules` (ný vistun: alltaf Nátttröllið; ósigrað Nátttröll: aldrei Djákninn; 50 / 50 ± 0,05 og 65 / 35 ± 0,05 yfir 4000 seeds; `gating=True` og læstur: aldrei); `test_show_natttroll_inactive_when_djakni`; `test_default_save_has_djakni_key`; `test_boss_name_in_hud_and_card` („Djákninn á Myrká“ á Boss-stiku, nafnspjaldi og orsakarlínu Game over); `test_krumla_never_through_wall_or_gate` (ALVÖRU salur: Sunna við lokað hlið og í horni, 200 Krumlur: staða aldrei á vegg-tile og alltaf í salnum); `test_djakni_has_card`. Próf á stillanlegum tölum lesa þær úr `BOSSES["djakni"]` (ekki bókstaf); aðeins reglur (1 eða 2 damage, viðvörun ≥ 400 ms) eru bókstafir.
- Umsátur (V06): `--smoke 12000×B --smoke-siege`, þar sem B er fjöldi Bossa í `BOSSES` (36 000 með þremur, 48 000 eftir V34, 60 000 eftir V35), með Djáknanum: notar öll fjögur mynstur, fellur af damage í öllum þremur fösum, og invariant „Boss utan salar“ brotnar aldrei; fuzz yfir 20 seeds.
- `--play` (V17): `python main.py --play 7 --boss djakni --biome 1 --skill godur --garments all` skilar 0 og hvert run (eitt á vopn) endar (sigur eða dauði) innan 180 s án invariant-brots.
- `python main.py --smoke 30000 --smoke-report --invariants` (Djákninn hafinn og sigraður minnst einu sinni) og `--smoke 30000 --fresh` skila 0.
- Senur og ræmur `boss_djakni`, `boss_djakni_bell` (fallinn af baki), `boss_djakni_intro`, `djakni_patterns_strip`.
- Benchmark ≤ 16,6 ms með atriðið í gangi (atriði hinna kosta 0,34–0,67 ms).
- Þarf mannlega prófun: hvort leikmaður finnur klukkuna án leiðbeininga (borði V10 við fyrstu kynni); hvort hálft damage gerir bardagann langdreginn án klukkunnar.

**Ekki hluti af pakkanum.** Lagarfljótsormurinn (V35); raddir (V37); teiknaðir rammar umfram gridin (V33/V42); varabiome (S14).

**Skorið fyrst innan pakkans.** Máninn hverfur (fjórða mynstrið) og innkoman á hesti (Djákninn gengur inn og segir línuna); reglan, hin þrjú mynstrin og valið standa.

### V36 · Amma talar, heimkoman, eftirmáli og sannur endir

**Bylgja 7 · stærð L · úr: D4 + E3 (heimkoman, liðir 7–8) · þarf á undan: V13, V20, V21, V26**

**Markmið.** Baðstofan verður staður sem maður vill koma á: Amma segir eina línu þegar Sunna kemur heim, bregst við því sem drap hana (og kennir þannig reglu verunnar), minnir á það sem silfrið dugar í, og sigurinn fær merkingu: eftirmáli eftir fyrsta sigur, árin líða, og Þrettándinn er sannur endir eftir Skammdegi 13. Þjónar „vilja annað run strax“ og „aldrei frumgerð“.

**Hvað verður til.**

- **Val línunnar** er hreint fall, `meta/story.py::amma_line(save_data) → (key, text)`, í þessari forgangsröð: (1) ósagður söguáfangi sem á við, í föstu röð töflunnar; (2) kaup: eitthvað varð kaupanlegt síðan síðast (flík sem silfrið dugar í, nýtt vopn sem skilyrðið og silfrið leyfa) og hefur ekki verið nefnt (`story.mentioned`); (3) viðbragð við `run_history[0]`; (4) almenn lína nr. `stats.runs_started % 12`. Kallandinn skráir söguáfanga í `story.said` og kaup í `story.mentioned` þegar blaðran birtist. Breytir engu sjálft.
- **Flokkarnir** (orðréttar línur úr úttektunum; hinar skrifar aðallotan í efnisskjal pakkans, 5. kafli, áður en bylgjan hefst; próf pakkans fellur á lykil sem vantar):

| Flokkur | Lyklar og skilyrði | Fjöldi | Til orðrétt | Vantar |
|---|---|---|---|---|
| 1 Söguáfangar (einu sinni) | `first_visit` (engin run), `first_death`, `fall_natttroll`, `fall_jolakottur`, `fall_djakni` (fyrsti sigur á hverjum; `fall_djakni` aðeins ef V34 er með; `fall_ormur` skráir V35 sjálfur), `first_gryla` (fyrsti Boss-bardagi við Grýlu sem tapast), `win_1`, `win_2`, `win_3`, `first_skammdegi` (fyrsta run á stigi ≥ 1), `all_garments`, `all_weapons`, `threttandinn` | 13 | 3 | 10 |
| 2 Kaup (E3) | `afford_garment` (með `{flík}`), `new_weapon`; gyllt merki yfir Ömmu eða vopnakistunni þar til spjaldið hefur verið opnað | 2 | 2 | 0 |
| 3a Hvað drap | `killed_by:<id>`, 2 línur per upptök sem geta drepið, til skiptis eftir `deaths_by_source[id] % 2`. Upptök v2.2 (19): draugur, utilegumadur, nykur, skoffin, stufur, hurdaskellir, ketkrokur, skuggabaldur, natttroll, jolakottur, gryla, lava, utburdur, sending, haugbui, gluggagaegir, dropasteinn, glodagos, thorgeirsboli | 38 | 3 | 35 |
| 3b Hvað drap (v3) | sama, fyrir hvert nýtt upptök í `ENEMY_NAMES` frá V25, V29, V32 og V34 (í efnispakka V36); pakkar sem koma síðar (V35) skrá sínar línur sjálfir með `reg.strings("AMMA_LINES", …)` | 2 per upptök | 0 | allar |
| 3c Hætt | `abandoned`, 2 til skiptis | 2 | 0 | 2 |
| 3d Sigur | sigur sem er ekki söguáfangi, `runs_won % 4` | 4 | 0 | 4 |
| 3e Vopn | kemur í stað 3a–3d þegar runið var fyrsta lokna run með vopninu (`runs_by_weapon[w] == 1`); ein per vopn (4 + 3 úr V28) | 7 | 0 | 7 |
| 4 Almennt | til skiptis | 12 | 4 | 8 |
| 5 Titilskjár eftir sigur | bætast við söguna í aðalvalmynd þegar `story.year ≥ 1` | 3 | 1 | 2 |
| 6 Eftirmáli | sex línur yfir sólarupprásinni, svo kreditlisti (leikur, saga, heimildir þjóðsagnanna; nafn höfundar aðeins ef notandinn velur það í ákvörðuninni um nafn, annars „SÓLHVÖRF · 2026“) | 6 + listi | 0 | 6 + listi |
| 7 Þrettándinn | átta línur | 8 | 0 | 8 |
| 8 Fyrsta heimsókn | lína undir silfrinu þar til Sunna hefur gengið 60 px | 1 | 1 | 0 |

- **Orðréttu línurnar:**
  - `first_visit`: „Farðu varlega, Sunna mín. Þetta er síðasti lampinn.“
  - `first_death`: „Komdu inn í hlýjuna, Sunna mín. Silfrið þitt dugar í prjónana mína.“
  - `win_1`: „Sólin kom upp. En Grýla deyr aldrei alveg, og hún á þrettán syni.“
  - `afford_garment`: „Ég á garn í {flík}. Komdu og talaðu við mig.“ · `new_weapon`: „Það er eitthvað nýtt í vopnakistunni.“
  - `killed_by:skuggabaldur`: „Skuggabaldur verður ekki veginn. Hann kemur þegar lampinn tæmist og fer þegar hann fær lýsi.“ · `killed_by:jolakottur`: „Þú sérð bara augun í honum. Kveiktu eldana í salnum, þá sérðu hann allan.“ · `killed_by:gryla`: „Þegar hún slekkur ljósin bítur ekkert á hana fyrr en öll fjögur loga.“
  - Almennt: „Mundu: tómur lampi kallar á Skuggabaldur.“ · „Kveiktu á eldstæðunum, barnið mitt. Þau loga þótt lampinn dofni.“ · „Það sem þú sérð ekki er fljótara en þú heldur.“ · „Tilberinn stelur og hleypur. Náðu honum strax, þá færðu meira en hann tók.“ (Tilberi, Skotta og Kertasníkir gera 0 damage og eru aldrei `killed_by`, svo lína D4 um Tilberann fer hingað; viðbót ritara.)
  - Titilskjár: „Sólin kom upp. Svo lengdi nóttina aftur.“
  - Fyrsta heimsókn: „Dyrnar út í nóttina eru efst í stofunni.“
  - Línur 3a eru í rödd Ömmu og segja regluna úr þjóðtrúnni (kennsla); ráðin á dauðaskjánum eru texti V20 og standa sér.
- **Blaðran** (`hub_features/amma_talar.py`): talblaðra yfir Ömmu á reitnum `SLOTS["bladra"]` (V21) í 5 s (E3; D4 sagði 4 s), blokkar ekkert, mest 300 px breið og 2 línur í letri V13; birtist þegar baðstofan opnast eftir run og í fyrstu heimsókn, og aftur (sama lína) þegar Sunna kemur innan `HUB["interact_radius"]` frá Ömmu, mest einu sinni á 5 s. Sama lína neðst í spjaldinu „Amma prjónar“ (y = 588) gegnum `draw_panel_overlay("amma", …)`. Textamyndir í cache (ein per línu). E opnar áfram spjaldið. Línan undir silfrinu (flokkur 8) gegnum `draw_screen`.
- **Árin líða.** `story.year = stats.runs_won`, uppfært við hvert `run_ended` og við fyrstu hleðslu. Eftir sigur skín morgunroði í glugga baðstofunnar í þeirri heimsókn í stað norðurljósa (`hub_features/gluggi.py`, `draw_emissive` á reitnum `SLOTS["gluggi"]`, V21). Aðalvalmyndin lætur söguna ganga í gegnum `STORY + STORY_AFTER` þegar `year ≥ 1`; annars óbreytt.
- **Eftirmáli** (`states/epilogue.py`, `EpilogueState(variant)`): `"sol"` eftir fyrsta sigur: „Í baðstofuna“ á sigurskjá fer í eftirmálann og hann í `HubState`; sólarupprás sigurskjásins í bakgrunni, línurnar sex 3 s hver, svo kreditlistinn um 7 s (um 25 s alls); Esc eða Enter sleppa; `story.endings` fær `"sol"`, einu sinni.
- **Þrettándinn, sannur endir:** sigur á Skammdegi 13 (`max(meta.skammdegi.best) ≥ 13`) gefur `EpilogueState("threttandinn")`: brenna á hlaðinu, sveinarnir þrettán ganga upp fjallið einn af öðrum sem skuggamyndir (1 s á milli; skuggamyndir úr gridum sveina sem eru til: `stufur`, `ketkrokur`, `hurdaskellir`, `kertasnikir`, `gluggagaegir`, og þeirra sem V25 og V29 bæta við; hinir eru litabrigði), línurnar átta; `story.endings` fær `"threttandinn"`, og jólastjarna logar í glugganum til frambúðar (`gluggi.py`). Afrekið `threttandinn` (skráð í V26) opnar hana: efnispakkinn skráir `reg.unlock("decor", "jolastjarna", "threttandinn", "Jólastjarna")`, svo spjald afreksins sýni „Opnar“-línuna (tafla V21).
- **Leikmannshamur:** blaðra, merki, lína undir silfri og eftirmáli eru aðeins virk þegar `game.gating` (V21) er á. Headless og `--smoke` eru því óbreytt; `--smoke --fresh` og próf með `gating=True` sýna allt (smoke-stýringin hreinsar staflann sjálf þegar ekkert run er í honum).
- **Gögn** (efnisskrá, `v36_amma.py`): `AMMA_LINES` (lyklarnir að ofan; `reg.strings` býr töfluna til, svo pakki sem hleðst á undan, t.d. V35, getur bætt í hana), `STORY_AFTER`, `EPILOGUE`, `CREDITS`, `THRETTANDINN`; vistun `reg.save_default(("meta", "story"), {"said": [], "mentioned": [], "year": 0, "endings": []})` (`mentioned` er viðbót ritara); `reg.unlock("decor", "jolastjarna", …)` að ofan.

**Skrár.**

<!-- skrar
N solhvorf/meta/story.py
N solhvorf/states/epilogue.py
N solhvorf/hub_features/amma_talar.py
N solhvorf/hub_features/gluggi.py
N solhvorf/content/packs/v36_amma.py
N solhvorf/scenes/v36_amma.py
N tests/test_v36_amma.py
B solhvorf/states/victory.py
B solhvorf/states/main_menu.py
-->

- Nýjar: `meta/story.py`, `states/epilogue.py`, tveir eiginleikar baðstofunnar, efnispakkinn, sena og próf.
- Breyttar (pakkinn á þær í bylgjunni): `states/victory.py` (leiðin í eftirmálann), `states/main_menu.py` (sögulínurnar eftir sigur).
- Sameiginlegar: engar.

**Próf sem breyta væntu gildi.** Engin. `tests/test_state_stack.py::test_m8_3_game_over_and_victory_go_to_hub` og `::test_m7_5_victory_enter_starts_run_on_floor_1` standast, því eftirmálinn kemur aðeins með `game.gating`. `::test_main_menu_story_cycles_every_2000_ms` festir aðeins skiptin. `tests/test_p05_hub.py::test_no_new_surfaces_in_steady_state`, `::test_hub_draw_under_3_ms` og `tests/test_p25_screens.py::test_hub_room_without_panel_never_touches_panel_drawing` standast (blaðran er ofan á herberginu, úr cache).

**Viðmið.**

- `tests/test_v36_amma.py`: `test_killed_by_line_for_every_lethal_source` (hvert upptök í `ENEMY_NAMES` með damage > 0 eða hættu fær línu úr 3a/3b; falli það nefnir það upptökin sem vantar, svo pakki sem bætir við upptökum síðar skrái sínar línur); `test_threttandinn_card_shows_star` (spjald afreksins sýnir „Opnar: Jólastjarna“); `test_milestone_said_once`; `test_priority_order` (áfangi > kaup > viðbragð > almennt); `test_purchase_line_only_when_new`; `test_every_line_fits_bubble` (allar línur í 2 línum á 300 px); `test_bubble_cached_no_new_surfaces_and_under_3ms` (`gating=True`); `test_epilogue_once_after_first_victory_and_skippable` (sigur → Enter → `EpilogueState` → Esc → `HubState`; annar sigur fer beint í baðstofuna); `test_year_follows_wins_and_title_lines`; `test_dawn_window_only_that_visit`; `test_threttandinn_on_level_13_win` (sleppt ef V26 hefur ekki stig 13).
- `python main.py --smoke 30000 --fresh` skilar 0; `--smoke 30000 --smoke-report --invariants` óbreytt atburðarás.
- Senur `v36_hub_amma_line`, `v36_hub_after_death`, `v36_hub_dawn_window`, `v36_epilogue_sol`, `v36_epilogue_threttandinn`, `v36_title_year1`.
- Þarf mannlega prófun: málfar og þjóðtrú allra lína (notandinn les yfir í lokin, ákvörðun notanda um texta); lengd eftirmálans.

**Ekki hluti af pakkanum.** Ráðin á dauðaskjánum og „Aftur út í nóttina“ (V20); Bónir Ömmu (S14); raddir (V37); Skammdegi sjálft (V26).

**Skorið fyrst innan pakkans.** (1) Þrettándinn (fellur sjálfkrafa ef stig 7–13 í V26 eru skorin); (2) línur 3b verða ein per upptök; (3) kreditlistinn styttist í þrjár línur. Blaðran, flokkar 1–4 og eftirmálinn standa.

### V37 · Raddir vera og Bossa

**Bylgja 7 · stærð L · úr: B6 · þarf á undan: V16, V22, V25, V29**

**Markmið.** Verur þekkjast á hljóði: í myrkrinu, þar sem óupplýst vera sést aðeins á augunum, segir viðvörunin hver á í hlut, Útburðurinn vælir, Hurðaskellir skellir og Þorgeirsboli baular þegar borðinn segir það. Skuggabaldur heyrist nálgast áður en hann sést og urrar nær eftir því sem hann kemur nær. Í dag deila 16 tegundir vera og þrír Bossar einu `telegraph`-pípi (tvö 440 Hz square-píp). Þjónar „skilja án leiðbeininga“ og stoðinni um ljósið (myrkrið verður hlustunarleikur).

**Hvað verður til.**

- **21 nýtt id í `SOUND_IDS` og 1 lykkja**, skráð í `solhvorf/content/packs/v37_raddir.py` með `reg.sound`; flokkar (`analysis.CLASSES`), forgangur, lengdir sem B6 gefur ekki og þrjár uppskriftir eru viðbót ritara (merkt *). `vol` er stillt svo hljóðið lendi í flokki sínum.

| id | Hvenær | Uppskrift | s | Flokkur | Forg. |
|---|---|---|---|---|---|
| `tg_spirit` | `telegraph` frá anda (tafla að neðan) | haus + sínus 660 → 440 Hz með 12 Hz LFO og andardrætti | 0,22 | vidvorun | 3 |
| `tg_brute` | `telegraph` frá þursa | haus + saw 110 → 82 Hz gegnum low-pass | 0,25 | vidvorun | 3 |
| `tg_beast` | `telegraph` frá skepnu | haus + band-pass noise við 500 Hz + triangle 180 → 240 Hz | 0,22* | vidvorun | 3 |
| `tg_ranged` | `telegraph` frá skyttu | haus + triangle 330 → 660 Hz | 0,18 | vidvorun | 3 |
| `tg_thief` | `telegraph` frá þjófi | haus + tvö 1320 Hz tikk | 0,16* | vidvorun | 3 |
| `tg_boss` | `telegraph` frá hvaða id sem er í `BOSSES` (líka V34, V35) | haus + saw 82 → 55 Hz + tvö 440 Hz píp | 0,30 | vidvorun | 3 |
| `v_utburdur` | `enemy_alerted` utburdur | væl: sínus 880 → 1320 → 700 Hz með 7 Hz LFO | 0,60 | heimur | 2 |
| `v_hurdaskellir` | `enemy_alerted` hurdaskellir | skellur: low-pass noise 800 Hz með falli í 3. veldi + sínus 90 Hz með yfirtónum | 0,35* | heimur | 2 |
| `v_nykur` | `enemy_alerted` nykur | triangle 500 → 900 → 300 Hz + vatnsniður | 0,40 | heimur | 2 |
| `v_thorgeirsboli` | `enemy_alerted` thorgeirsboli: borðinn „Þú heyrir baul í myrkrinu.“ (`strings.py:754`) | baul: saw 98 → 73 Hz gegnum low-pass 600 Hz með 9 Hz LFO | 0,90 | heimur | 2 |
| `v_haugbui` | `enemy_alerted` haugbui | noise low-pass 200 Hz + 49, 98, 147 Hz | 0,70 | heimur | 2 |
| `v_tilberi` | `enemy_alerted` tilberi | band-pass noise 1500 → 400 Hz tvisvar | 0,30* | heimur | 2 |
| `shadow_warn` | nýr `shadow_near` þegar 8 s niðurtalningin byrjar (`states/run.py:1338–1340` og `:764`); stöðvað á 200 ms ef lýsi fæst | lágir púlsar sem þéttast: fjórir 2 s kaflar við 0, 2, 4, 6 s með styrk 0,4 / 0,6 / 0,8 / 1,0 og 2 / 3 / 4 / 6 púlsum*; sínus 55 Hz + saw 110 Hz gegnum low-pass 600 Hz + 220 Hz yfirtónn* | 8,0* | vidvorun | 3 |
| `die_spirit` | FEEL `enemy_die` fyrir anda | high-pass noise sem fjarar + sínus 880 → 1760 Hz | 0,30* | hogg | 2 |
| `die_beast` | FEEL `enemy_die` fyrir skepnur | *band-pass noise 600 → 200 Hz + triangle 300 → 120 Hz | 0,25* | hogg | 2 |
| `slam` | `boss_attack` natttroll.slam og gryla.stomp | sínus 70 → 35 Hz með yfirtónum + low-pass noise | 0,25 | hogg | 2 |
| `rock` | `boss_attack` natttroll.boulders (grjótkast) | *band-pass noise 900 → 300 Hz + sínus 120 → 60 Hz með yfirtónum | 0,30* | hogg | 2 |
| `pounce` | `boss_attack` jolakottur.pounce (stökk) | hvæs: high-pass noise 3000 → 6000 Hz | 0,20 | hogg | 2 |
| `shadow_jump` | `boss_attack` jolakottur.snuff (Skuggastökk) | *high-pass noise 2000 → 600 Hz + sínus 440 → 110 Hz | 0,35* | hogg | 2 |
| `darkness` | `boss_attack` gryla.darkness (Myrkrið) | saw-klasi 300 → 150 Hz | 0,80 | storir | 3 |
| `cackle` | FEEL `boss_phase` með `boss_id="gryla"` (í stað `boss_phase`) | fimm fallandi square-píp 660 → 440 Hz | 0,50* | storir | 3 |
| `v_skuggabaldur` (lykkja) | meðan Skuggabaldur er til; rás 7 | urr: saw 55 Hz gegnum low-pass 500 Hz með 6 Hz LFO; styrkur 0,2 í 300 px og 1,0 í 40 px, línulegt á milli, × sfx × master | 2,0 | (lykkja) | – |

- **Hausinn:** fyrstu 60 ms allra sex `tg_*` eru sama lagið, square 440 Hz í 60 ms (fyrra píp `telegraph`; viðbót ritara: B6 segir aðeins „sameiginlegur athygli-smellur“), svo reglan „hver árás hefur viðvörun“ haldist sem eitt lært merki; halinn byrjar við 0,06 s. `tg_*` fá 2 tilbrigði hvert (eins og `telegraph`).
- **Flokkun** í `solhvorf/audio/voices.py`: `ENEMY_VOICE` = andi: `draugur`, `skotta`, `sending`, `utburdur`; þurs: `haugbui`, `hurdaskellir`, `ketkrokur`, `stufur`; skepna: `nykur`, `skoffin`, `thorgeirsboli`; skytta: `utilegumadur`, `gluggagaegir`; þjófur: `tilberi`, `kertasnikir` (B6). Verur V29 (viðbót ritara): `afturganga` og `svipur` andi, `hverafugl` og `skeljaskrimsli` skepna, `bjugnakraekir` þjófur, `skyrgamur` skytta. Nýju Elite-verurnar V25 (skráðar með `reg.enemy`, svo þær eru í `config.ENEMIES`): `tilberamodir` þjófur, `gattathefur` skepna (viðbót við lagfæringu). Elite-afbrigði V25 halda `enemy_id` grunnverunnar og fá flokk hennar sjálfkrafa; id sem er ekki í töflunni fær flokk fyrsta grunnklasa síns sem er í henni, annars `telegraph`; `telegraph` án `source_id` gefur áfram `telegraph`. `DIE_CLASS`: andi → `die_spirit`, skepna → `die_beast`, annað `enemy_die`; Elite áfram `explosion`. `VOICE_SIGNATURE`: id → `v_*` (sex að ofan); `retrigger_ms` 5000 í uppskrift hvers `v_*` (mest einu sinni á 5 s per tegund). `BOSS_ATTACK_SOUNDS` eins og í töflunni; önnur mynstur (natttroll charge og roar, jolakottur claw og hiss, gryla sack, ladles og summon) fá ekkert eigið hljóð.
- **Atburðir:** `enemy_alerted(enemy_id, pos)` í `Enemy.state_idle` þegar `sees_player()` (`entities/enemies/base.py:295–297`) og í `on_hurt` úr idle (`:257–259`), einu sinni per veru; `addons/boli.py:282–283`: `telegraph` við komu Bolans verður `enemy_alerted(enemy_id="thorgeirsboli")` (áhlaupið heldur `telegraph`, sem `tests/test_p22_boli.py:544` festir); `boss_attack(boss_id, pattern)` í `Boss.enter_active` (`entities/bosses/base.py:259`, orðrétt lína: `self._emit("boss_attack", boss_id=self.boss_id, pattern=self.pattern)` efst í fallinu; V33 setur hana inn); `shadow_near(ms)` þar sem niðurtalningin byrjar (`_on_oil_empty` í `states/run_rooms.py`, V04, og endurræsingin í `load_floor`, `states/run.py:762–763`); `RunState` kallar `audio.set_shadow(fjarlægð_px eða None)` í hverjum ramma; `_on_boss_phase` sendir `boss_id` í `audio.resolve`. Meðan `v_skuggabaldur` hljómar á rás 7 þegir `heartbeat` (viðbót ritara: báðir eiga rás 7, V07). Ekkert notar `run.rng`.

**Skrár.**

<!-- skrar
N solhvorf/content/packs/v37_raddir.py
N solhvorf/audio/voices.py
N tests/test_v37_voices.py
B solhvorf/audio/audio.py
B solhvorf/entities/enemies/base.py
B solhvorf/addons/boli.py
S solhvorf/entities/bosses/base.py :: enter_active: self._emit("boss_attack", boss_id=self.boss_id, pattern=self.pattern) (orðrétt; V33 setur inn)
S solhvorf/states/run_rooms.py :: _on_oil_empty sendir shadow_near(ms) þegar niðurtalningin byrjar
S solhvorf/states/run.py :: load_floor (endurræsing niðurtalningar) sendir shadow_near; update kallar audio.set_shadow(fjarlægð_px eða None)
S solhvorf/states/run_feel.py :: _on_boss_phase sendir boss_id í audio.resolve
S tests/test_state_m9.py :: test_m9_feel_crit_enemy_die_dash_flare_ignite: ["enemy_die"] -> ["die_spirit"]
T tests/expected_counts.py :: sounds 65 -> 86
T tests/expected_counts.py :: loops 5 -> 6
T tests/expected_counts.py :: sound_ids 65 id -> 86 id
T tests/expected_counts.py :: loop_ids 5 id -> 6 id
-->

- Nýjar: `solhvorf/content/packs/v37_raddir.py`, `solhvorf/audio/voices.py`, `tests/test_v37_voices.py`.
- Breyttar (pakkinn á þær í bylgjunni): `solhvorf/audio/audio.py`, `solhvorf/entities/enemies/base.py`, `solhvorf/addons/boli.py`.
- Sameiginlegar (breytingu skilað sem kóðabút): `entities/bosses/base.py` (V33 á hana og setur orðréttu línuna inn), `states/run.py` (V34 á hana; búturinn fer til samsetningar), `states/run_rooms.py` og `states/run_feel.py` (enginn eigandi í bylgju 7: samsetning), `tests/test_state_m9.py`.

**Próf sem breyta væntu gildi.** `tests/test_state_m9.py::test_m9_feel_crit_enemy_die_dash_flare_ignite` (nú `test_state_stack.py:5663–5665`): `calls == ["enemy_die"]` fyrir Draug → `["die_spirit"]` (Draugur er andi). Talnaskráin: `sounds` 65 → 86 og `loops` 5 → 6 (nýju id aftast í `sound_ids` og `loop_ids` í röð töflunnar), hlaðin 70 → 92. Standast óbreytt: `test_m9_telegraph_event_on_draugur_windup` og `::test_m9_telegraph_event_on_boss_telegraph` (festa atburðinn, ekki hljóðið), `test_audio.py::test_event_sounds` (`telegraph` án `source_id`), `test_m9_feel_boss_phase_petrify_boss_die` (Nátttröllið heldur `boss_phase`), `tests/test_p22_boli.py`.

**Viðmið.**

- `tests/test_v37_voices.py`: `test_every_enemy_has_voice` (hvert id í `config.ENEMIES` nema `skuggabaldur` fær `tg_*`, ekki `telegraph`; hvert id í `BOSSES` fær `tg_boss`; vera án flokks fellir prófið með nafni sínu, svo síðari pakkar bæti sér í `ENEMY_VOICE`); `test_tg_share_60_ms_head` (fyrstu 1323 sýni allra sex eins); `test_real_room_windups` (alvöru bardagaherbergi á 1., 2. og 3. hæð: windup Draugs → `tg_spirit`, Stúfs → `tg_brute`, Nykurs → `tg_beast`; Boss í alvöru sal → `tg_boss`); `test_alert_once_per_5_s` (tveir Útburðir sjá Sunnu innan 5 s: eitt `v_utburdur`); `test_boli_bellows_on_banner` (alvöru 2. hæð: borðinn birtist og `v_thorgeirsboli` spilast, ekkert `telegraph` á sama augnabliki); `test_shadow_warn_and_growl` (lýsi 0 → `shadow_warn`; lýsi fæst innan 8 s → rásin þögnar á 200 ms; Skuggabaldur í 300 px → styrkur rásar 7 = 0,2 × sfx × master ± 0,02, í 40 px = 1,0 × sfx × master; `heartbeat` þegir á meðan); `test_die_by_class` (Draugur `die_spirit`, Nykur `die_beast`, Stúfur `enemy_die`, Elite `explosion`); `test_boss_attack_sounds` (hvert mynstur í töflunni einu sinni, hin ekkert; Grýla í fasa 2 → `cackle` og ekkert `boss_phase`); `test_new_sounds_pass_checks` (`analysis.checks` tómt fyrir öll 22; `tg_*` mega vera 0,90 lík innbyrðis vegna hausins, viðbót ritara; `v_skuggabaldur` ≥ 30% yfir 300 Hz, svo hækka má síuna); `test_ids_appended_in_order`.
- `--smoke 30000 --smoke-report --invariants`: `tg_spirit`, `tg_brute`, `tg_beast`, `die_spirit` og minnst þrjú `v_*` spiluð > 0. `--smoke 20000 --smoke-siege` (umsátur, V06): `slam`, `rock`, `pounce`, `shadow_jump`, `darkness` og `cackle` > 0. Endurtakanleiki og 20000 skrefa þekjuprófið standast (nýir atburðir snerta ekki `run.rng`).
- `python main.py --audio-dump build/audio/v37`: „í lagi“ á öllum; blöndurnar sex undir 0 dBFS.
- Þarf mannlega prófun: `build/audio/v37/tg_*.wav` (sex, samtals 1,3 s), `v_*.wav` (sex, 3,3 s), `shadow_warn.wav` (8 s), `v_skuggabaldur.wav` (2 s), `die_*.wav` og Boss-hljóðin sex, um 3 mínútur: þekkjast flokkarnir sex í sundur, heyrist sameiginlegi hausinn sem „viðvörun“; svo eitt run í myrkri við stoppið eftir bylgju 7.

**Ekki hluti af pakkanum.** Staðsetning og pan (V45); raddir og árásarhljóð varabossanna umfram `tg_boss` (V34, V35 skrá sín eigin ef þeir vilja); nýjar verur; breytingar á hegðun vera.

**Skorið fyrst innan pakkans.** Árásarhljóð Bossa (sex); `die_beast`; `v_haugbui`, `v_nykur`, `v_tilberi`. Aldrei skorið: `v_thorgeirsboli` (úttektin, kafli 4), og `shadow_warn`, `v_skuggabaldur` og `tg_*` með sameiginlegum haus (viðbót ritara: Skuggabaldur er kvörtun notandans).

## 6.8 · Bylgja 8 · Dýpt og stjórntæki

### V35 · Varaboss: Lagarfljótsormurinn

**Bylgja 8 · stærð L · úr: C6 (seinni) · þarf á undan: V03, V06, V10, V17, V21, V25, V28, V34, V36**

**Markmið.** Ormurinn getur komið í stað Jólakattarins á 2. hæð: fjórar útgáfur af leiðinni að Grýlu í stað einnar. Reglan er ljósið sjálft (skugginn undir ísnum sést aðeins þar sem ljós fellur), svo stoð 1 verður Boss-bardagi: „nýtt í tíunda runi“, „skilja án leiðbeininga“.

**Hvað verður til.**

- **Ormurinn** (`BOSSES["ormur"]`, klasi `Ormur` í `entities/bosses/ormur.py`, skráður með `reg.boss(..., card=(titill, lína))`, `"alt_floor": 2`; regluspjald V10; nafnið með `reg.strings("ENEMY_NAMES", {"ormur": "Lagarfljótsormurinn"})`, því `reg.boss` skrifar ekki `ENEMY_NAMES` en Boss-stikan, nafnspjaldið, `boss_frame` og Game over lesa það þaðan; Ömmu-línur með `reg.strings("AMMA_LINES", {"killed_by:ormur": [tvær línur], "fall_ormur": lína})`, svo próf V36 á línu fyrir hvert banvænt upptak standist; spjaldið og línurnar skrifar aðallotan í efnisskjal pakkans): HP 1150; skotmarkið er höfuðið (radíus 12); hraði 70 px/s undir ísnum; þröskuldar (0,6; 0,25), innkoma 3600 ms, `transition_ms` 1500, `death_ms` 2500, `idle_ms` [900, 700, 500], `speed_mult` [1,0; 1,1; 1,2] (hraði, þröskuldar, tímar og innkoma eru viðbót ritara). Sleppir silfri 2. hæðar. `HALL_BARREL_S["ormur"] = 30`.
- **Salurinn:** `Ormur.prepare_hall(floor)` (kallað af almenna valinu í V34 í `load_floor`, á undan `floor_surface`) gerir miðju salarins, 14 × 8 tiles, að svelli (`T_ICE`): ísinn á fljótinu. Ormurinn fer aldrei út fyrir ísinn (og því aldrei úr salnum). Ambient salarins breytist ekki (próf festa að það gerist aðeins hjá Jólakettinum).
- **Regla: skugginn undir ísnum.** Ormurinn er undir ísnum og sést aðeins þar sem ljós fellur á ísinn (lampi, eldstæði, Blossi): `Ormur.lit` = staður hans upplýstur. Óupplýstur teiknar hann ekkert á aðallagið (í kafi ekki heldur augu); höfuð uppi og óupplýst: aðeins augnapixlar á emissive-laginu. Þegar öll fjögur eldstæði salarins loga telst allur ísinn upplýstur fyrir hann (viðbót ritara: annars ná 64 px eldstæðanna í hornunum ekki að miðjunni), og þá sést hvert hann syndir og hvar höfuðið kemur upp. Viðvaranir (rauðar) sjást alltaf, upplýstar eða ekki.
- **Damage:** í kafi tekur hann ekkert (svörun „Ósæranlegur“ úr V10); kryppur upp úr ísnum (meðan `kryppur` er virkt) taka fjórðung; höfuðið uppi tekur fullt. Kryppurnar eru `OrmHump(Entity)` (í `ormur.py`) í `run.enemies` meðan mynstrið stendur: `radius` 18, `vulnerable_mult` 0,25 og `damage_proxy = boss`, svo `take_damage(amount, source)` sendir upphæðina á Orminn; `combat/collision.py` er óbreytt (hún finnur skotmörk í `run.enemies`, `states/run.py:2038`, og kallar `take_damage`). Kryppa teiknar ekkert sjálf (Ormurinn teiknar þær), sendir ekki `enemy_killed`, telst ekki í „mest 14 á lífi“ og er fjarlægð í lok mynstursins (viðbót við lagfæringu).

| Mynstur | tele / active / recover (ms) | Damage | Höfuð uppi | Lýsing |
|---|---|---|---|---|
| `kryppur` Kryppurnar | 800 / 150 / 1800 · 1500 · 1200 (eftir fasa) | 1 | recover | 3 / 4 / 5 rauðir hringir r 18 í línu frá honum að Sunnu (36 px á milli); í recover stendur höfuðið upp úr við enda línunnar og tekur fullt damage |
| `eitur` Eitrið | 600 / 300 / 700 | 1 | tele, active og recover | 3 / 5 / 5 skot í 50° blævæng, 150 px/s, drægni 220 px; þar sem skot lendir: pollur r 20 í 3000 ms sem tekur 6 lýsi á sekúndu (`add_zone(drain=6)`) |
| `spordur` Sporðaköst | 600 / 200 / 800 | 2 | nei | 160° bogi, 60 px; 30 px bakslag (`move_circle`, stöðvast við vegg og hlið; á svelli rennur Sunna lengra, en aldrei í vegg né út úr salnum) |
| `vok` Vök | 1000 / 6000 / 600 | 1 | active (í vökinni) | Aðeins 3. fasi, minnst 10 000 ms á milli: rauð útlína 6 × 4 tiles á ísnum (miðja á Sunnu, klemmd inn á ísinn); svo er það opið vatn í 6000 ms og ófært (`floor.blocked`) og höfuðið stendur upp úr vökinni; standi Sunna þar þegar vökin opnast: 1 damage og hún færð á næsta ís-tile utan vakarinnar |

- Vægi (viðbót ritara): 1. og 2. fasi `{kryppur 4, eitur 3, spordur 3}`; 3. fasi `{kryppur 4, eitur 3, spordur 3, vok 2}`. Drægni Eitursins, bil kryppna, cooldown Vakar og active/recover-tímar utan kryppna eru viðbót ritara.
- **Höfuðið kemur upp:** hafi höfuðið ekki verið uppi í 4000 ms velur Ormurinn næst aðeins `kryppur` eða `eitur` (með vægi þeirra), svo mest 8000 ms líði milli þess sem hægt er að særa hann að fullu (innkoma og fasaskipti ekki talin; viðbót við lagfæringu), og I11 og I18 (V06) brotni ekki.
- **Innkoma** (`addons/show_ormur.py`, 3600 ms): ísinn brestur með drunum, kryppurnar rísa ein af annarri í ljósi lampans og höfuðið lyftist upp úr vök í miðjum sal; borði: „Lagarfljótsormurinn“ (viðbót ritara). Atriðið bakar ísinn (sprungur, dökkur straumur undir) einu sinni í `bake_floor` og gerir ekkert nema `run.floor_boss() == "ormur"`. Grid: höfuð 24 × 24, kryppa 16 × 16, skuggi undir ís (tveir tónar) 32 × 16 í `EXTRA_SPRITES`; hreyfistíll `"hover"`.
- **Val:** almenna valið í V34 (`world/boss_select.py`): Ormurinn kemur til greina þegar hann er opinn (`reg.boss(..., unlock="new_clothes")`: Jólakötturinn sigraður í flík, V21), `variety_on` og Jólakötturinn hefur verið sigraður minnst einu sinni; 50 / 50, 65% til þess sem sjaldnar hefur verið sigraður. V34 er kominn á undan (bylgja 7), svo valið, `prepare_hall`-krókurinn og `ctx.forced_boss` (umsátur, próf, senur) eru til þegar V35 byrjar.
- **Vistun:** `reg.save_default(("meta", "bosses_defeated", "ormur"), 0)`. Sigur á Orminum uppfyllir skilyrði Galdrastafs og Boga (V28: „Boss hæðar n“).

**Skrár.**

<!-- skrar
N solhvorf/content/packs/v35_ormur.py
N solhvorf/entities/bosses/ormur.py
N solhvorf/addons/show_ormur.py
N solhvorf/scenes/v35_ormur.py
N tests/test_v35_ormur.py
T tests/expected_counts.py :: boss_ids + "djakni" -> + "ormur"
T tests/expected_counts.py :: addon_names + "show_djakni" -> + "show_ormur"
-->

- Nýjar: efniseiningin, Bossinn (með kryppunum og `prepare_hall`), atriðið, sena, próf.
- Breyttar: engar (valið, `prepare_hall`-krókurinn og virkni atriða eftir `floor_boss()` eru í V34).
- Sameiginlegar: engar.

**Próf sem breyta væntu gildi.**
- `tests/test_save.py::test_default_save_matches_section_25` (`boss_ids`): `meta["bosses_defeated"]` fjórir lyklar → fimm (`ormur: 0`). `tests/test_p26_perf.py::test_inapplicable_addons_draw_nothing` (`addon_names`): + `"show_ormur"`.
- Standast óbreytt: `tests/test_progression.py::test_stafur_requires_jolakottur`; `tests/test_p12_jolakottur.py` og `tests/test_p31_cat_hall.py` (salur Jólakattarins ósnertur á nýrri vistun); próf sem festa ambient (aðeins Jólakötturinn breytir því); 20 000 skrefa þekjuprófið (fullyrðir hlutmengi).

**Viðmið.**
- `tests/test_v35_ormur.py`, allt í ALVÖRU sal á ALVÖRU 2. hæð með `ctx.forced_boss`: `test_prepare_hall_ices_center_14x8`; `test_never_leaves_ice` (allir fasar, 60 s í 3. fasa); `test_damage_submerged_hump_head` (0 / × 0,25 / fullt); `test_unlit_draws_nothing_lit_draws_shadow` (aðallag og emissive-lag eins og prófin fyrir Jólaköttinn); `test_all_four_braziers_light_whole_ice`; eitt próf per mynstur (viðvörun allan tele-tímann, damage aðeins í active; Vök ófær í 6000 ms og 1 damage sé Sunna í henni); `test_phases_at_60_and_25_percent`; `test_ambient_unchanged_in_ormur_hall`; `test_selection_needs_jolakottur_defeated`; `test_head_up_at_least_every_8_s` (120 s í hverjum fasa, mynstur eftir vægi: bil milli þess sem höfuðið er uppi ≤ 8000 ms); `test_hump_hit_damages_boss_quarter` (högg á kryppu: Ormurinn missir × 0,25; engin `enemy_killed`); `test_spordur_never_through_wall_or_gate` (Sunna á svelli við lokað hlið og í horni, 200 Sporðaköst: staða aldrei á vegg-tile, alltaf í salnum); `test_boss_name_in_hud_and_card` („Lagarfljótsormurinn“); `test_ormur_has_card_and_amma_lines`. Próf á stillanlegum tölum lesa þær úr `BOSSES["ormur"]` (ekki bókstaf); aðeins reglur eru bókstafir.
- Umsátur (V06, `--smoke 60000 --smoke-siege`: 12 000 × fimm Bossar; V34 lætur umsátrið ná yfir alla Bossa í `BOSSES`) með Orminum: notar öll fjögur mynstur, fellur af damage í öllum þremur fösum (höfuðið uppi), invariant „Boss utan salar“ brotnar aldrei; fuzz yfir 20 seeds.
- `--play` (V17, með `--boss` úr V34): `python main.py --play 7 --boss ormur --biome 2 --skill godur --garments all` skilar 0 og hvert run (eitt á vopn) endar innan 240 s án invariant-brots.
- `python main.py --smoke 30000 --smoke-report --invariants` og `--smoke 30000 --fresh` skila 0.
- Senur og ræmur `boss_ormur` (óupplýst: aðeins viðvaranir sjást), `boss_ormur_lit` (öll eldstæði logandi), `boss_ormur_vok`, `ormur_patterns_strip`.
- Benchmark ≤ 16,6 ms með atriðið og fjögur eldstæði í gangi.
- Þarf mannlega prófun: hvort skugginn undir ísnum lesast; hvort bardaginn er sanngjarn í myrkri áður en eldstæðin eru kveikt.

**Ekki hluti af pakkanum.** Almenna valið og krókarnir í `load_floor` og atriðum (V34); raddir (V37); breyting á Jólakettinum eða sal hans.

**Skorið fyrst innan pakkans.** Vök (fjórða mynstrið og eina sem breytir `floor.blocked`) og kryppurnar sem sér skotmörk (þá taka kryppurnar ekkert damage og aðeins höfuðið er skotmark).

### V38 · Sagnakver

**Bylgja 8 · stærð L · úr: D5 · þarf á undan: V10, V21, V25, V26**

**Markmið.** Þjóðtrúin, sérstaða leiksins, verður sýnileg: bók á hillunni í baðstofunni fyllist af því sem Sunna hefur séð, segir reglu hverrar veru (stoð 3: „ef þú þekkir söguna veistu hvernig á að vinna veruna“) og geymir þjóðsöguna þegar nógu oft hefur verið barist. Óséðar færslur sjást sem skuggamynd og „???“, svo leikmaður veit að meira er til. Þjónar „nýtt í tíunda runi“ (söfnun) og „skilja án leiðbeininga“.

**Hvað verður til.**

- **Færslurnar úr `v2.2` (67)** og þrepin þrjú. **Séð**: nafn, mynd, ein lína „í þjóðtrúnni“. **Þekkt**: reglan í leiknum í einni setningu. **Sagan**: þjóðsagan í 3–4 setningum og teljarar.

| Flokkur | Fjöldi | Færslur (`<kind>:<id>`) | Séð | Þekkt | Sagan |
|---|---|---|---|---|---|
| Verur | 16 | `enemy:` draugur, tilberi, utilegumadur, utburdur, nykur, skoffin, skotta, stufur, hurdaskellir, ketkrokur, kertasnikir, skuggabaldur, sending, haugbui, gluggagaegir, thorgeirsboli | `enemy_killed` eða `player_hit(source_id)`; Skuggabaldur `shadow_appeared` | 1 dráp (Skuggabaldur: 1 birting) | 10 dráp (Skuggabaldur: 5 birtingar; viðbót ritara) |
| Elite | 3 | `elite:` mori, vatnanykur, leppaludi | `room_entered` í Elite-herbergi hæðarinnar | 1 dráp | 3 dráp |
| Bossar | 3 | `boss:` natttroll, jolakottur, gryla | `boss_started` | 1 sigur | 3 sigrar |
| Atburðir og fundir | 7 | `event:` alfasteinn, haugaeldur, krummi, dvergasteinn, draugaljos; `encounter:` fylgja, oskasteinn | `event_met` (nýtt) | 1 val | 3 val |
| Bragur og Galdraveður | 4 | `mood:` hrun, skafrenningur, glodagos, galdravedur | `mood_started` (nýtt, viðbót ritara) | 1 bardagi | 3 bardagar |
| Rúnir | 18 | `rune:` allar í `RUNES` | `rune_taken` | 1 val | 3 val |
| Galdrastafir | 6 | `stave:` allir í `STAVES["order"]` | `stave_taken` (nýtt) | 1 val | 3 val |
| Vopn | 4 | `weapon:` atgeir, sax, slongva, stafur | í `meta.weapons_unlocked` | 1 run (`run_started(weapon)`) | 3 run |
| Fólk og staðir | 6 | `person:` sunna, amma, huldukona; `place:` hraunhellar, ishellar, gryluhellir (viðbót ritara: D5 nefnir ekki hverjar) | Sunna og Amma frá byrjun; Huldukonan við fyrstu búð; hæð við `floor_entered` | Sunna 1 run; Amma 1 kaup; Huldukonan 1 kaup; hæð: Boss hennar sigraður | Sunna 10 run; Amma 10 kaup; Huldukonan 5 kaup; hæð: 3 sigrar á Boss hennar |

- **Jólasveinar Skammdegis (V26):** einn á færslu, `sveinn:<n>`, flokkurinn „Jólasveinar“. Sveinn sem á þegar færslu sem vera eða Elite (Stúfur, Ketkrókur, Hurðaskellir, Kertasníkir, Gluggagægir; Giljagaur, Gáttaþefur ef V25 skráði þá; Bjúgnakrækir, Skyrgámur ef V29 skráði þá) fær ekki aðra; texti hans nefnir stigið. Eftir standa minnst Stekkjarstaur, Þvörusleikir, Pottaskefill og Askasleikir (4–8 færslur). Séð: stigið opið; Þekkt: run á stiginu; Sagan: stigið sigrað.
- **Nýtt efni v3 fær færslu sjálfkrafa.** `meta/codex.py::catalog()` = fasta taflan að ofan + ein færsla fyrir hverja skráningu efnisskrárinnar af tegundunum `enemy` → Verur, `elite` → Elite, `boss` → Bossar, `rune` → Rúnir, `stave` → Galdrastafir, `event`/`encounter` → Atburðir og fundir, `weapon` → Vopn, `variant` → Fólk og staðir, og ein færsla `place:krossgotur` ef V24 er til; þrep eftir flokknum. Mynd: sprite eða tákn skráningarinnar. Textinn er `strings.CODEX["<kind>:<id>"] = {"lore", "rule", "story"}`, skráður af pakka efnisins með `reg.strings("CODEX", {...})`. Fyrir efni sem er til við upphaf bylgju 8 (V23, V24, V25, V28, V29, V32, V34, og V35 og V39 í sömu bylgju) skráir ÞESSI pakki textana í `v38_sagnakver.py` (aðallotan skrifar þá í efnisskjal pakkans, 5. kafli, eftir pakkalýsingum þeirra); pakkar eftir bylgju 8 skrá sína sjálfir. Færsla án texta fellir prófið hér að neðan.
- **Afleiddar færslur** (reglur `catalog()`): `rune` aðeins með `rarity != "band"` (bandrúnir fá ekki eigin færslu; viðbót ritara); `elite` úr skráningum `reg.unlock` með `kind == "elite"` (V21) auk sjálfgildanna þriggja; vera sem er líka Elite (`threat == 0` og í `ELITE_VARIANTS`, t.d. Tilberamóðir og Gáttaþefur) fær AÐEINS Elite-færslu, ekki aðra undir Verum.
- **Textar sem eru til orðrétt:** Séð fyrir 14 (dálkurinn „Í þjóðtrúnni“, `DESIGN.md:146-159`: 11 verur og 3 Bossar) og fyrir Sunnu, Ömmu og Huldukonuna (`DESIGN.md:136-140`); Þekkt fyrir 16 verur og 3 Bossa (regluspjöld E1, texti V10; Skuggabaldur: spjaldið `shadow`). Allt annað, og öll Sögu-þrepin (0 til), skrifar aðallotan í efnisskjal pakkans áður en bylgjan hefst; um 3 textar per færslu.
- **Teljarar og „séð“.** Vistun: `reg.save_default(("meta", "codex"), {"seen": [], "new": [], "counts": {}})`. Dráp, sigrar á Bossum, dauðaorsakir, vopn og hæðir koma úr `stats` og `meta` sem eru til (`kills_by_enemy`, `bosses_defeated`, `deaths_by_source`, `runs_by_weapon`, `weapons_unlocked`, `highest_biome`), svo eldri vistanir þurfa enga uppfærslu: þrep er reiknað við lestur. `counts` geymir það sem vantar: rúnir, stafir, atburðir, bragir, Elite-dráp (`counts["elite:<variant>"]` úr `enemy_killed(elite=True, variant=…)`, V25; afbrigði halda `enemy_id` grunnverunnar, svo `kills_by_enemy` greinir þau ekki), kaup hjá Ömmu og Huldukonunni. Hlustendur með `reg.listener` (V21). Færsla sem nær nýju þrepi fer í `new` þar til hún er opnuð í kverinu.
- **Nýir atburðir á EventBus:** `stave_taken(stave_id)` þegar stafur er valinn, `event_met(event_id, option)` þegar kostur atburðar eða fundar er valinn, `mood_started(mood_id)` þegar bardagi með brag hefst og þegar Galdraveður skellur á.
- **Baðstofan** (`hub_features/sagnakver.py`): hlutur á reitnum `SLOTS["sagnakver"]` (V21: á gólfinu undir hillunni, minnst 20 px frá reitnum `rokkur` V43) með „[E] Sagnakverið“ (`PROMPTS["sagnakver"]`); hillan (reiturinn `hilla`) glóir (sama glóð og `GLOW_COLORS`) meðan `new` er ekki tómt. E opnar `CodexState`. Ekkert í aðalvalmynd (sjötti hnappur myndi breyta tveimur prófum).
- **`CodexState`** (`states/codex.py`, yfirlag): sami listarammi og Achievements og Tölfræði (`(240, 150, 800, 414)`); vinstri helmingur: flokkar sem fyrirsagnir og færslur undir (W/S velja, A/D hoppa milli flokka, skrun eins og Tölfræði), nýjar merktar með gylltum punkti; hægri helmingur: mynd ×6 (skuggamynd í `LOCKED_ICON` ef óséð), nafn („???“ ef óséð), textar þrepanna sem náðst hafa, og teljari næsta þreps („Dráp: 7 / 10“). Efst: „{n} / {total} · {pct}%“, þar sem hlutfallið er náð þrep / (3 × færslur). Hint: „[W/S] velja · [A/D] flokkur · [Esc] loka“ (viðbót ritara). Textar og myndir í cache.
- **`codex_full`** (34. afrekið; pakkinn smíðar kerfið sem `check` les og skráir því afrekið sjálft, V21 skráir það ekki): `reg.achievement("codex_full", "Sagnakverið fullt", "Fylltu Sagnakverið.", check, target=1, icon="hub_hilla")` (heiti, skilyrði og tákn úr töflu V21); `check` skilar 1 þegar hlutfallið er 100%. Laun þess eru ullarlitur V43.

**Skrár.**

<!-- skrar
N solhvorf/meta/codex.py
N solhvorf/states/codex.py
N solhvorf/hub_features/sagnakver.py
N solhvorf/content/packs/v38_sagnakver.py
N solhvorf/scenes/v38_sagnakver.py
N tests/test_v38_sagnakver.py
S solhvorf/addons/staves.py :: emit("stave_taken", stave_id=...) þegar stafur er valinn
S solhvorf/addons/events.py :: emit("event_met", event_id=..., option=...) þegar kostur er valinn (V39 á skrána í bylgjunni)
S solhvorf/addons/moods.py :: emit("mood_started", mood_id=...) þegar bardagi með brag hefst
S solhvorf/addons/galdravedur.py :: emit("mood_started", mood_id="galdravedur") þegar veðrið skellur á
B solhvorf/ui/layout.py :: CODEX: listi, dálkar, mynd ×6 og textareitir
T tests/expected_counts.py :: achievements 33 -> 34
T tests/expected_counts.py :: achievement_ids 33 id -> 34 id
-->

- Nýjar: `meta/codex.py`, `states/codex.py`, eiginleiki baðstofunnar, efnispakkinn (textar, hlustendur og afrekið `codex_full`), sena og próf.
- Breyttar (pakkinn á þær í bylgjunni): `ui/layout.py` (rammi `CODEX`; enginn annar pakki bylgju 8 á hana eftir að V41 færðist í bylgju 9).
- Sameiginlegar (ein lína hver): `addons/staves.py`, `addons/events.py`, `addons/moods.py`, `addons/galdravedur.py`.

**Próf sem breyta væntu gildi.** Aðeins talnaskráin: `achievements` og `achievement_ids` 33 → 34 (`codex_full` aftast); prófin sem lesa lyklana ná yfir það án annarrar breytingar. Annars engin, því kverið er aðeins í baðstofunni: `tests/test_state_stack.py::test_main_menu_s_skips_disabled_and_enter_quits` og `::test_m8_4_main_menu_opens_settings_overlay_and_esc_closes` (fimm hnappar) standast. `tests/test_p05_hub.py` og senurnar `hub*` standast á tómri vistun (hillan glóir ekki).

**Viðmið.**

- `tests/test_v38_sagnakver.py`: `test_every_entry_has_name_image_and_three_texts` (yfir alla `catalog()`, líka afleiddar færslur); `test_tiers_follow_counters` (eitt dæmi per flokk: 0 → Séð → Þekkt → Sagan við rétta tölu); `test_old_save_tiers_from_stats` (vistun með `kills_by_enemy` en tómt `meta.codex` sýnir rétt þrep); `test_unseen_is_silhouette_and_question_marks`; `test_new_entry_glows_shelf_until_opened`; `test_registry_content_gets_entry` (gervipakki skráir veru; færslan birtist í Verum); `test_no_text_outside_frame` (allar færslur, öll þrep); `test_codex_draw_under_3_ms_and_no_new_surfaces`; `test_codex_full_registered_and_check_at_100_percent` (34. afrekið, á eftir afrekum V21 og V26; `check` 0 → 1 við 100%); `test_new_events_fire_on_real_floor` (alvöru 1. hæð með `force_event`, Rauðskinnublaði og þvinguðum brag: `stave_taken`, `event_met` og `mood_started` send nákvæmlega einu sinni hvert, og færslan fer úr óséðri í Séð); `test_derived_entries_rules` (engin bandrún; Tilberamóðir aðeins undir Elite); `test_elite_kills_counted_per_variant`.
- `python main.py --smoke 30000 --smoke-report --invariants`: sama atburðarás (nýju atburðirnir hafa enga hlustendur sem breyta leiknum).
- Senur `v38_codex_empty`, `v38_codex_full`, `v38_codex_creature_story`, `v38_hub_shelf_glow`.
- Þarf mannlega prófun: málfar og þjóðtrú textanna (notandinn les yfir, ákvörðun notanda um texta).

**Ekki hluti af pakkanum.** Leiðarvísir regluspjalda í Stillingum (V10/V19); sjötti hnappur í aðalvalmynd; hljóð fyrir kverið (`ui_move` og `ui_select` sem eru til).

**Skorið fyrst innan pakkans.** Sögu-þrepið: textarnir (þá sýnir þrep 3 aðeins teljarana); svo afleiddu færslurnar fyrir `variant` og Krossgötur; svo flokkurinn „Fólk og staðir“. Skráin, þrep 1–2 og skjárinn standa.

### V39 · Fimm atburðir og þrír sjaldgæfir fundir

**Bylgja 8 · stærð M · úr: C9 · þarf á undan: V03, V21, V25, V26, V29, V32**

**Markmið.** Atburðirnir fá það sem núverandi vantar: kost sem kostar eitthvað varanlegt eða ber áhættu. Með tíu atburðum og þremur á run eru um 12% líkur á nýjum atburði í tíunda runi í stað 0%, og sjaldgæfu fundirnir þrír (um 6% runs hver) eru „nýtt í tíunda runi“.

**Hvað verður til.**

| Atburður (id, titill, ábending) | Kostur (id: texti orðréttur) | Áhrif | `unlock` |
|---|---|---|---|
| `dys` · Dys · „[E] Skoða dysina“ | `kasta`: Kasta steini í dysina | Ókeypis: næstu verðlaun hreinsaðs bardagaherbergis eru örugg (`reward_chance` `set` 1,0 þar til ein verðlaun hafa fallið, líka á Skammdegi 4) | `first_light` |
| | `rjufa`: Rjúfa dysina | +50 silfur; Afturganga sem Elite rís við dysina eftir 800 ms viðvörun (Draugur sem Elite ef `afturganga` er ekki til) | |
| `tilberasmjor` · Tilberasmjör · „[E] Skoða smjörið“ | `borda`: Borða smjörið | Hámarkslýsi 100 → 120 út runið (`lantern.max_oil`; lýsið hækkar ekki strax); einn Tilberi bætist við fyrstu bylgju hvers bardagaherbergis hæðarinnar, utan budget (`extra = True`, svo I10 undanskilji hann þar sem `tilberi` er ekki í pool, t.d. á 3. hæð; V26) | `last_drop` |
| | `krossa`: Gera krossmark yfir það | Smjörið molnar: +20 lýsi | |
| `nykurtjorn` · Nykurinn við tjörnina · „[E] Nálgast gráa hestinn“ | `setjast`: Setjast á bak | 50%: Sunna flutt á gólf-tile rétt utan við hlið Boss-salarins (fade 400 ms); 50%: hann steypir sér í tjörnina: −1 líf (`player.pay_hp(1, "nykurtjorn")`, V32: ekkert `player_hit`, minnst 1 líf eftir), −20 lýsi, og Sunna verður eftir | `rooms40` |
| | `nefna`: Nefna hann á nafn | Hann fælist: +10 silfur | |
| `baeli` · Útilegumannabæli · „[E] Ganga að eldinum“ | `borda`: Borða með þeim | Læknar 2 líf; 40%: þeir ræna 30 silfri (mest það sem Sunna ber) | `sling` |
| | `stela`: Stela úr pottinum | Læknar 1 líf; tveir Útilegumenn ráðast á (800 ms spawn-viðvörun, utan budget, `extra = True`) | |
| `graskinna` · Gráskinna · „[E] Opna bókina“ | `lesa`: Lesa | Val úr tveimur galdrastöfum (`StaveChoiceState`); hámarkslíf −2 út runið (minnst 2) | `perseverance` |
| | `brenna`: Brenna hana | +15 lýsi | |

| Sjaldgæfur fundur (id, titill, ábending) | Kostur (id: texti) | Áhrif | `unlock` |
|---|---|---|---|
| `saemundur` · Sæmundur fróði · „[E] Tala við Sæmund“ | `vedja`: Veðja við Kölska | 50 / 50 (eigin slembiröð): silfrið sem Sunna ber tvöfaldast, eða Kölski hirðir það allt (væntigildi 0, eins og sagan) | `master` |
| | `rad`: Kaupa ráð fyrir 10 silfur | −10 silfur; kort hæðarinnar sýnt (eins og Krummi) | |
| `marbendill` · Marbendill · „[E] Tala við marbendilinn“ | `borga`: Gefa honum 15 silfur | Hann hlær þrisvar (borði); kortið sýnir kistuherbergið, Elite-herbergið og leyniherbergi hæðarinnar (V32 `floor.secrets`, ef til) | `collector` |
| | `leave`: Láta hann eiga sig | Ekkert (viðbót ritara: ókeypis kostur þarf) | |
| `huldufolk` · Huldufólk á faraldsfæti · „[E] Hlusta“ | `kyrr`: Standa kyrr og þegja | Lestin fer hjá í 4000 ms; hreyfi Sunna sig ekki (staða breytist ≤ 1 px, engin árás, Dash né Blossi): ein rún (`open_rune_choice(1, source="encounter", can_skip=False)`); annars ekkert | `dancer` |
| | `leave`: Ganga burt | Ekkert (viðbót ritara) | |

- Kostir eru úr úttektinni; titlar, ábendingar, `leave`-kostirnir og nákvæm útfærsla (fade, „mest það sem Sunna ber“, staðsetning flutnings) eru viðbót ritara. Tvær lýsingarlínur (`lines`) og niðurstöðulínur (`results`) hvers atburðar og fundar, á sama sniði og `EVENT_TEXT`, skrifar aðallotan í efnisskjal pakkans áður en bylgjan hefst (5. kafli); próf pakkans fellur á texta sem vantar.
- **Gögn:** fimm atburðir skráðir í `EVENTS` (sama snið: `options` og ein tafla per kost; kostnaður í `cost_silver`/`cost_oil`, svo varnarpróf P27 lesi þá) og ný röð `EVENTS["order_v39"]` í röðinni að ofan (`reg.config` bætir aðeins við nýjum lyklum); `world/events.py`: `EVENT_IDS = tuple(EVENTS["order"]) + tuple(EVENTS.get("order_v39", ()))` (5 → 10). `unlock` eftir töflu V21 (`event` og `encounter`). Sjaldgæfu fundirnir eru í `EVENTS_P21` (nýir lyklar) og nýrri röð `EVENTS_P21["rare_order"]`, EKKI í `EVENTS_P21["order"]`: `ENCOUNTER_IDS` helst `("fylgja", "oskasteinn")`. `world/events.py` fær `RARE_IDS = tuple(EVENTS_P21["rare_order"])`, og `ALL_IDS` og `PROMPT_KEYS` ná yfir þá.
- **Dráttur:** `pick_event(seed, n, allowed=None, fresh=())` er úr V21 (sama reiknirit; `allowed=None` = `EVENT_IDS`). Viðbótin `addons/events.py` sendir `allowed` = upprunalegu fimm nema `variety_on(game)` (V25); þá opnu atburðina af tíu (`gate_of(game).allowed("event", EVENT_IDS)`). Ný vistun sér því nákvæmlega sömu atburði og nú. Sjaldgæfur fundur: í byrjun runs dregur `Random(mix_seed(seed, 0) ^ 0x5A3E)` með líkum 0,18 einn af þremur opnum (`allowed("encounter", RARE_IDS)`; jafnar líkur, um 6% hver); hann kemur í stað fyrsta fundar í `encounter_plan(seed, ...)`, eða á slembna hæð 1–3 ef planið er tómt. Aðeins þegar `variety_on`; `encounter_plan` sjálft breytist ekki.
- **Hlutir í heiminum:** eitt grid per atburð og fund (16 × 16 eða 24 × 24 í `EXTRA_SPRITES`), sama staðsetningarregla (`find_spot`, `find_encounter_spot`), dauft ljós `EVENTS["light_radius"]`. Lestin í `huldufolk` er sex smáar verur (8 × 12) sem ganga yfir herbergið á 4000 ms, aðeins útlit.

**Skrár.**

<!-- skrar
N solhvorf/content/packs/v39_atburdir.py
N solhvorf/addons/v39_atburdir.py
N solhvorf/scenes/v39_atburdir.py
N tests/test_v39_atburdir.py
B solhvorf/world/events.py
B solhvorf/addons/events.py
B solhvorf/states/event.py
B solhvorf/entities/lantern.py
B solhvorf/ui/minimap.py
T tests/expected_counts.py :: events 5 -> 10
T tests/expected_counts.py :: addon_names + "show_ormur" -> + "v39_atburdir"
-->

- Nýjar: efniseiningin, viðbótin (áhrif sem endast út hæð eða run: hámarkslýsi, aukatilberi, örugg verðlaun, flutningur, lestin), sena, próf.
- Breyttar (pakkinn á þær í bylgjunni): `world/events.py` (`resolve` fyrir nýju kostina, `EVENT_IDS` með `order_v39`, `RARE_IDS` í `ALL_IDS` og `PROMPT_KEYS`), `addons/events.py` (beitir niðurstöðunum, velur `ids`, setur sjaldgæfan fund), `states/event.py` (ef spjaldið þarf fleiri línur), `entities/lantern.py` (`max_oil` sem eiginleiki, sjálfgildi `LAMP["max_oil"]`), `ui/minimap.py` (sýning Marbendils).
- Sameiginlegar: engar.

**Próf sem breyta væntu gildi.**
- `tests/test_p16_events.py::test_all_five_events_over_200_seeds_and_no_repeat_in_run` (`events`): 5 → 10, því fimm atburðir bætast við (200 seeds duga: hver um 10% á 1. hæð); parametrað `::test_unaffordable_options_disabled` les `EVENT_IDS` og nær sjálfkrafa yfir tíu. `tests/test_p26_perf.py::test_inapplicable_addons_draw_nothing` (`addon_names`): + `"v39_atburdir"`.
- Standast óbreytt: `tests/test_p21_events.py` (`set(ENCOUNTER_IDS) == {"fylgja", "oskasteinn"}`; sjaldgæfir fundir eru sér röð), `::test_both_encounters_appear_over_300_seeds_once_per_run`, `tests/test_p16_events.py::test_one_event_per_floor_in_combat_room_on_free_floor` og `::test_run_rng_untouched_and_special_props_unchanged` (ný vistun: sömu fimm), `tests/test_p27_balance.py::test_free_option_always_exists`, `::test_paid_option_returns_less_silver_than_it_costs` (ráð Sæmundar og Marbendill skila engu silfri), `::test_event_options_have_their_tables`, `::test_each_event_at_most_once_per_run` (ná nú yfir nýju atburðina og fundina).

**Viðmið.**
- `tests/test_v39_atburdir.py`: eitt próf per kost á ALVÖRU hæð með `force_event` (og nýju `force_encounter`), með tölunum í töflunum (t.d. `borda` í Tilberasmjöri: `max_oil == 120` á næstu hæð og einn Tilberi í viðbót í fyrstu bylgju hvers bardagaherbergis hæðarinnar; `setjast`: 50 / 50 ± 0,08 yfir 400 seeds og flutningur á gólf-tile utan salar); `test_new_save_sees_the_original_five` (1000 seeds); `test_rare_encounter_rate` (18% ± 3 yfir 3000 seeds með `variety_on`; aldrei tveir í runi; aldrei á nýrri vistun); `test_huldufolk_moving_gives_nothing` (1 px hreyfing á 3999 ms → ekkert); `test_saemundur_double_or_nothing` (silfur 0 → 0; 100 → 200 eða 0); `test_nykur_fall_is_not_a_hit` (ekkert `player_hit`, `hearts_lost` óbreytt, 1 líf eftir minnst); `test_extra_creatures_pass_i10` (Tilberasmjör á ALVÖRU 3. hæð og Útilegumannabæli með `--invariants` í `raise`-ham); `test_every_event_has_lines_and_results`; talning yfir 500 seeds eins og `tools/v3/census.py`: enginn kostur skilar meira silfri að væntigildi en hann kostar. Próf á stillanlegum tölum lesa þær úr `EVENTS` og `EVENTS_P21` (ekki bókstaf); aðeins reglur eru bókstafir.
- `python main.py --smoke 30000 --smoke-report --invariants` og `--smoke 30000 --fresh` skila 0.
- Senur `ev_<id>_panel` og `ev_<id>_world` fyrir alla átta (t.d. `ev_dys_panel`, `ev_huldufolk_world`).
- Þarf mannlega prófun: hvort Gráskinna (varanlegt líf) og Nykurinn (flutningur) eru val sem leikmaður vill taka; textarnir.

**Ekki hluti af pakkanum.** Ný hljóð-id (nota hljóð atburða sem eru til); breyting á atburðunum fimm sem eru til; texti Sagnakvers um atburðina (V38).

**Skorið fyrst innan pakkans.** Sjaldgæfu fundirnir þrír (og breytingin á `ui/minimap.py`); atburðirnir fimm standa. Þar á eftir `nykurtjorn` (eini sem flytur Sunnu).

### V40 · Stýripinni og endurkortlagning takka

**Bylgja 8 · stærð L · úr: G8, E6, E7 · þarf á undan: V08, V09, V10, V13, V19, V20**

**Markmið.** Leikinn má spila með Xbox-, PlayStation- eða Switch-stýripinna, og hverjum takka má breyta; takkaheitin í textum leiksins fylgja bindingunni og tækinu. Twin-stick leikur án stýripinna fælir stóran hóp, og endurkortlagning er aðgengismál. Þjónar „aldrei frumgerð“. Einn pakki í tveimur skrefum: skref 1 er sjálfstætt og committað fyrst.

**Hvað verður til.**

*Skref 1 · Inntakslag v2 og endurkortlagning*

- **`InputManager`** (`core/input.py`): öll inntök í einni töflu `self._bind: {(tegund, kóði): [aðgerðir]}`; `_actions_for` er uppfletting. Tegundir: `"k"` lykill, `"m"` mús, `"c"` hnappur stýripinna, `"t"` gikkur (`"lt"`/`"rt"`). Ný föll: `rebind(action, name, slot=0)`, `reset_bindings()`, `bindings() -> {aðgerð: [nöfn]}`, `load_bindings(controls)`, `typed_keys() -> [nöfn]` (hrá lyklainntök rammans; notað hér við töku og af V44). Nöfn: `pygame.key.name` (`"w"`, `"space"`) og `"mouse1"`–`"mouse5"`.
- **Ellefu aðgerðir má færa, tveir lyklar á hverja** (sjálfgildi = `KEYS` með örvum V19 og músinni):

| Aðgerð | Heiti í línu | Sjálfgefið |
|---|---|---|
| `move_up` / `move_down` / `move_left` / `move_right` | Upp / Niður / Vinstri / Hægri | W / S / A / D og örvarnar |
| `primary` | Árás | Vinstri smellur |
| `secondary` | Sérárás | Hægri smellur |
| `dash` | Dash | Bil |
| `flare` | Blossi | Q |
| `interact` | Nota | E |
| `map` | Kort | Tab |
| `pause` | Pása | Esc |

  Ekki færanlegar: `confirm`, `fullscreen`, `mute`, `pick_1`–`pick_3`, `tab_prev`/`tab_next`, `again`, debug. Lykill sem er bundinn annarri færanlegri aðgerð víxlast við hana (sú fær gamla lykilinn í sama sæti).
- **Vistun:** `reg.save_default(("controls",), {"keys": {}, "pad": {}, "vibration": 1.0, "aim_assist": True, "deadzone": 0.25})` (slóðin er tuple eins og í V03) (efsti lykill eins og G8, svo `settings_defaults` haldist 16 lyklar; viðbót ritara: eitt dict fyrir E7-stillingarnar þrjár). `keys` geymir aðeins breyttar aðgerðir; `load_bindings` hunsar óþekkta aðgerð, annað en lista eða óþekkt nafn og notar sjálfgildið (skemmd vistun fellir ekkert).
- **Bil staðfestir ekki lengur alls staðar** (E6 liður 3): `KEYS["confirm"]` `["return", "space"]` → `["return"]` (`config.py:801`). Ný afleidd aðgerð `menu_confirm` = `confirm` + lyklar `dash`; `widgets.button_list_input(..., confirm="menu_confirm")` sem sjálfgildi (aðalvalmynd, pása) og `Toggle` í Stillingum; lokaskjáir senda `confirm="confirm"`; rúnaval, Rauðskinna og atburðir lesa `confirm` beint og fá ekki Bil.
- **Takkamerki** `solhvorf/ui/keylabels.py`: `label(action, device=None, upper=False)` og `render(text)`. `render` skiptir út við teikningu, í `PixelFont.render` (V13, `ui/pixelfont.py`; allur texti fer þar um, líka þau 43 köll sem nota `assets.font(…)` beint) á undan cache, og aðeins á táknunum hér og forskeytum í upphafi strengs: „[E]“ → `interact`, „[Esc]“ → `pause`, „[Enter]“ → `confirm`, „[W/S]“ → `move_up`/`move_down`, „[A/D]“ → `move_left`/`move_right`, og forskeytin „WASD:“ (fjórar áttir), „LMB:“, „RMB:“, „Bil:“, „E:“, „Q:“, „Tab:“; merkin undir reitunum fjórum (`strings.py:87–90`, „LMB“, „RMB“, „Q“, „BIL“ með `upper=True`). Strengirnir í `strings.py` breytast ekki; með lyklaborði og sjálfgefnum tökkum er úttakið stafrétt eins (49 strengir, `tools/v3/keytext.txt`). Heiti: Bil, Enter, Esc, Tab, Shift, LMB / RMB / MMB / M4 / M5 í texta og „Vinstri smellur“ / „Hægri smellur“ á flipanum, Upp / Niður / Vinstri / Hægri, „Örvar“ ef áttirnar fjórar eru örvarnar, stakir stafir í hástöfum (viðbót ritara: heitin önnur en E6 nefnir).
- **Flipinn „Stýring“** (fimmti flipi V19): línur aðgerðanna ellefu með tveimur reitum hver; Enter eða smellur á reit → „Ýttu á takka …“; næsti `KEYDOWN` eða `MOUSEBUTTONDOWN` (ekki hjól) bindur; Esc hættir við. Neðst „Sjálfgefnir takkar“. Með stýripinna tengdan bætast við Titringur (sleði), Miðunaraðstoð (rofi), Dauðsvæði (sleði 10–40%). Fleiri en 9 línur: W/S og hjól skruna. Flipinn er um leið yfirlit takkanna í leiknum.

*Skref 2 · Stýripinni*

- **`solhvorf/core/pad.py`** (`pygame._sdl2.controller`, staðlað skipulag SDL; staðfest í 2.5.8): `controller.init()` í `InputManager` (í `try`; dummy-rekill: enginn pinni). `CONTROLLERDEVICEADDED` opnar `Controller(device_index)`; `CONTROLLERDEVICEREMOVED` á virka pinnanum sleppir öllum inntökum hans og setur `focus_lost` (fáni V09), svo runið pásast; `CONTROLLERAXISMOTION` (gildi / 32767) og `CONTROLLERBUTTONDOWN/UP` → inntök `"c"` og `"t"` (gikkur yfir 0,5).
- **Sjálfgefið skipulag** (tvær töflur: leikur og valmynd; `Game` setur `input.menu_mode = True` nema `RunState` eða `HubState` án spjalds sé efst, sama regla og bendill V09):

| Aðgerð | Í leik | Í valmynd |
|---|---|---|
| Hreyfing / val | vinstri pinni (dauðsvæði `controls.deadzone`, alltaf fullur hraði) eða stefnukross | pinni eða kross: `move_*` við 0,5, endurtekið eftir 350 ms og svo á 120 ms fresti |
| Miðun | hægri pinni (dauðsvæði 0,30) | – |
| Árás | RT | – |
| Sérárás | LT eða Y | – |
| Dash | A eða LB | A: `confirm` |
| Blossi | B eða RB | B: `pause` (til baka) |
| Nota | X | X |
| Kort (haldið) | Back / Select | – |
| Pása | Start | Start |
| Flipar | – | LB / RB: `tab_prev` / `tab_next` |

  (Frávik: E7 setti líka árás á X; X er hér aðeins „Nota“. G8 setti rún 1/2/3 á LB/X/RB; í rúnavali er valið með krossi og A.)
- **`move_vector()`**: lyklaborð ef einhver hreyfilykill er niðri, annars einingarvigur pinnans (90 px/s helst, fest).
- **`aim_world(camera_offset, origin=None)`**: mús óbreytt (`test_input_aim_world`). Pinni og `origin`: `origin + átt × 72 px`; átt = hægri pinni, annars síðasta hreyfiátt, annars snúningur Sunnu. Kallstaðirnir senda `player.pos` (`states/run.py:2035`, `states/hub.py:1185`).
- **Tæki** `input.device` `"kbm"`/`"pad"` eftir síðasta inntaki (músarhreyfing yfir 2 px eða lykill → kbm; hnappur eða ás utan dauðsvæðis → pad); `input_device_changed(device)` á `game.events`. Bendillinn falinn meðan pinni er í notkun. Merki fylgja: „[E]“ → „[X]“, „LMB“ → „RT“, „BIL“ → „A“, „[Esc]“ → „[B]“ í valmynd og „[Start]“ í leik; einlit (stafur í ramma), aldrei rauð B.
- **Miðunarör** `addons/aim_arrow.py`: með pinna, 5 × 5 ör 20 px frá Sunnu í miðunarátt, 16 áttir bakaðar í cache, á emissive-lagið, án sléttunar.
- **Miðunaraðstoð** (`controls.aim_assist`): upplýstur óvinur innan 25° frá áttinni og innan 140 px → miðið á hann (minnsta horn); í `RunState` á eftir `aim_world`.
- **Titringur** `core/rumble.py`: `player_hit` (0,6 í 180 ms), `boss_phase` (0,8 í 300 ms), `flare_used` (0,3 í 120 ms), × `controls.vibration`, aðeins með pinna (`Controller.rumble`).

**Skrár.**

<!-- skrar
N solhvorf/ui/keylabels.py
N solhvorf/core/pad.py
N solhvorf/core/rumble.py
N solhvorf/addons/aim_arrow.py
N solhvorf/content/packs/v40_controls.py
N solhvorf/scenes/v40_controls.py
N tests/test_v40_rebind.py
N tests/test_v40_gamepad.py
B solhvorf/core/input.py
B solhvorf/config.py
B solhvorf/states/settings.py
B solhvorf/ui/widgets.py
B solhvorf/ui/pixelfont.py
B solhvorf/ui/hud.py
B solhvorf/states/run.py
B solhvorf/states/hub.py
B solhvorf/states/game_over.py
B tests/test_player_movement.py
B solhvorf/game.py :: input.bus, input.menu_mode, falinn bendill með pinna, Rumble búinn til
T tests/expected_counts.py :: addon_names + "v39_atburdir" -> + "aim_arrow"
-->

- Nýjar: `ui/keylabels.py`, `core/pad.py`, `core/rumble.py`, `addons/aim_arrow.py`, `content/packs/v40_controls.py` (`controls`, heiti aðgerða og lykla, textar flipans, `"Ýttu á takka …"`, `"Sjálfgefnir takkar"`), senan `controls` og próf.
- Breyttar (pakkinn á þær í bylgjunni): `core/input.py`, `config.py` (aðeins `KEYS["confirm"]`), `states/settings.py` (flipinn), `ui/widgets.py` (`menu_confirm`), `ui/pixelfont.py` (`render` á undan cache; cache-lykillinn er textinn EFTIR skiptingu), `ui/hud.py` (merki reita), `states/run.py` og `states/hub.py` (ein lína hvor um `origin`; `run.py` líka aðstoðin), `states/game_over.py` (`confirm="confirm"`), `tests/test_player_movement.py` (eitt próf, sjá að neðan), `solhvorf/game.py` (`input.bus`, `input.menu_mode`, falinn bendill, `Rumble`; enginn annar pakki bylgju 8 á hana eftir að V41 færðist í bylgju 9).
- Sameiginlegar (breytingu skilað sem kóðabút): engar.

**Próf sem breyta væntu gildi.** `tests/test_player_movement.py::test_input_space_is_dash_and_confirm`: Bil gefur `dash` og `confirm` → Bil gefur `dash` og `menu_confirm`, ekki `confirm` (hönnunin: Dash staðfestir ekki á lokaskjám og valskjám). `tests/test_p26_perf.py::test_inapplicable_addons_draw_nothing` (listinn `ALL`, lykill `addon_names`): + `"aim_arrow"`. Standa: `test_space_on_start_does_not_dash` (Bil opnar baðstofuna um `menu_confirm`), `test_input_aim_world`, prófin sem lesa `strings.PROMPTS` hrátt (`tests/test_p05_hub.py:214`, `test_p16_events.py:226–227`, `test_p20_staves.py:753`, `test_p21_events.py:105`), `hint_text()` rúnavals orðrétt (`test_state_*.py`, áður `test_state_stack.py:2433–2503`), `KEYS["confirm"][0]` (`"return"`) í `test_p14_bossframe.py`.

**Viðmið.**

- `tests/test_v40_rebind.py`: `test_rebind_moves_action`; `test_rebind_swaps_on_collision`; `test_mouse_button_bindable`; `test_bindings_saved_and_loaded`; `test_corrupt_controls_fall_back` (`"keys": 5`, óþekkt aðgerð, of margir lyklar); `test_render_identical_with_defaults` (allir strengir í `strings` sem innihalda tákn: `render(s) == s`); `test_render_follows_rebinding` (`interact` → F: „[E] Taka lýsi“ verður „[F] Taka lýsi“); `test_capture_esc_cancels`; `test_space_not_confirm_on_end_screens` (Bil á Game over eftir 1500 ms gerir ekkert; Enter virkar).
- `tests/test_v40_gamepad.py` (gerviatburðir `CONTROLLER*`): pinni → `move_vector` einingarvigur og dauðsvæði; RT → `pressed("primary")`; A í leik → `dash`, í valmynd → `confirm`; kross í valmynd endurtekur við 350/120 ms; `aim_world` með `origin` = 72 px í átt pinnans; `device` skiptir og ábendingin verður „[X] Opna kistu“; aftenging í runi → `PauseState`; aðstoðin velur upplýstan óvin innan 25° og 140 px, ekki óupplýstan; engin `rumble` án pinna.
- `--smoke 30000 --smoke-report --invariants`, `--smoke 30000 --fresh` og endurtakanleika- og þekjuprófin skila 0 (botinn sendir aðeins lykla og mús úr `KEYS[...][0]`; Bil staðfestir ekki lengur á lokaskjám og í valskjám, svo atburðarásin breytist en er endurtakanleg; kóði pinnans snertir ekki slembiröð). Sena `controls` (flipinn með einni endurbindingu og „Ýttu á takka …“). Benchmark óbreytt.
- Þarf mannlega prófun með raunverulegum Xbox- og PlayStation-pinna (enginn tengdur vélinni, `joystick count: 0`): dauðsvæði og rek, hnappaskipulag, miðunarör og aðstoð, titringur, tenging og aftenging í miðjum leik.

**Ekki hluti af pakkanum.** Snertiskjár; fleiri en einn pinni samtímis (sá sem síðast var notaður gildir); sérsniðin hnappaskipulag stýripinna í viðmóti (`controls.pad` geymt en ekki sýnt; viðbót ritara); tungumál; takkamerki í myndum (engin til).

**Skorið fyrst innan pakkans.** Titringur (`core/rumble.py`, línan og `vibration`); miðunaraðstoð (`aim_assist`); Bil sem staðfestir ekki alls staðar (þá breytast engin próf utan `addon_names`); miðunarörin (hægri pinni og síðasta átt standa). Aldrei skorið: endurkortlagningin, `render()` sem gefur óbreyttan texta með sjálfgildum, hreyfing og miðun með pinna, pása við aftengingu.

### V42 · Verur fá teiknaða ramma

**Bylgja 8 · stærð L · úr: A5 (verur, 51 grid) + nýju verurnar (24 grid) · þarf á undan: V03, V11, V25, V29**

**Markmið.** Verurnar stíga skref, lyfta hendi eða opna ginið fyrir árás og hafa sérstaka árásarstellingu, í stað þess að ein mynd teygist og hniprist; dökkar verur fá ljósa brún í lampaljósi svo þær renni ekki saman við gólfið. Þjónar „aldrei frumgerð“ og „skilja án leiðbeininga“ (líkaminn segir hvað er að koma, ásamt viðvöruninni).

**Hvað verður til.**

- Þrjú grid á hverja af 16 tegundum `ENEMIES` úr v2.2 og Leppalúða (51), auk sex vera V29 (18) og Tilberamóður og Gáttaþefs úr V25 (6), 75 alls, svo nýjustu verurnar líti ekki út eins og frumgerð í tíunda runi; skráð í `solhvorf/content/packs/v42_verur.py` (`reg.sprites`): `<id>_w1` (seinni göngurammi), `<id>_tele` (aðdragandi: önnur útlína en í hvíld) og `<id>_atk` (árás). Hvert er afrit af grunngridinu þar sem aðeins raðirnar sem breytast eru endurteiknaðar: sama stærð og `eye`, sami fjöldi `*`-pixla, aðeins stafir grunngridsins auk `.`. Stellingarnar (viðbót ritara: úr reglu hverrar veru í kóðanum):

| Vera (stærð) | `_w1` | `_tele` | `_atk` |
|---|---|---|---|
| `utilegumadur` (16 × 16) | hitt skrefið | miðar: höndin upp að auga | höndin fram eftir skot |
| `draugur` (16 × 16) | faldurinn í hinni bylgjunni | hendur upp, munnur opinn | hendur fram |
| `tilberi` (16 × 16) | bolurinn dreginn saman | hniprar sig | teygður fram |
| `utburdur` (16 × 16) | á hinu hné og olnboga | lyftir höfði, ginið opið (vælir) | réttir hönd fram |
| `haugbui` (24 × 24) | hitt þunga skrefið | vopnið upp yfir höfuð | vopnið niður |
| `skuggabaldur` (16 × 16) | hinir fæturnir | kryppa, eyrun aftur | stekkur, ginið opið |
| `sending` (16 × 16) | vængirnir í hinni stöðu | dregur sig saman | þýtur fram, mjórri |
| `nykur` (24 × 24) | hinir fæturnir | krafsar, framfótur á lofti | áhlaup, höfuðið niður |
| `skoffin` (16 × 16) | augnlokin hálfdregin | augun stór, fiðrið upp | horfir fram |
| `skotta` (16 × 16) | faldurinn í hinni bylgjunni | hendur upp, skottið hringar sig | hendur fram (Kuldaský) |
| `thorgeirsboli` (32 × 24) | hinir fæturnir | krafsar, skinnið dregst | áhlaup, hornin fram |
| `stufur` (16 × 16) | hitt skrefið | hniprar sig | stingur fram |
| `hurdaskellir` (24 × 24) | hitt þunga skrefið | hendurnar upp | hendurnar skella niður |
| `ketkrokur` (16 × 16) | hitt skrefið | krókurinn upp | krókurinn fram |
| `gluggagaegir` (16 × 24) | hitt skrefið | höfuðið fram (gægist) | grípur fram |
| `kertasnikir` (16 × 16) | hitt skrefið | teygir sig að loganum | blæs |
| `leppaludi` (24 × 24) | hitt skrefið | kylfan upp | kylfan niður |
| `afturganga` (16 × 16, V29) | hitt skrefið, haltrar | réttir úr sér, hendur upp | grípur fram |
| `hverafugl` (16 × 16, V29) | vængirnir í hinni stöðu | hálsinn aftur, goggurinn opinn | spýr fram |
| `svipur` (16 × 16, V29) | faldurinn í hinni bylgjunni | dregur sig saman þar sem hann birtist | slær fram |
| `skeljaskrimsli` (24 × 24, V29) | hitt þunga skrefið | skeljarnar rísa, klóin aftur | klóin fram |
| `bjugnakraekir` (16 × 16, V29) | sveiflast á króknum | sleppir takinu | lendir, krókurinn niður |
| `skyrgamur` (24 × 24, V29) | hitt þunga skrefið | askurinn upp yfir höfuð | kastar fram |
| `tilberamodir` (24 × 24, V25) | bolurinn bólgnar (kyrrstæð: andar) | hniprar sig | slær frá sér |
| `gattathefur` (16 × 16, V25) | hitt skrefið | nefið upp, dregur að sér loftið | bítur fram |

  Stellingar átta síðustu línanna: viðbót við lagfæringu. Tilberamóðir situr kyrr og notar `_w1` eins og Skoffín.

- **Rammaval** `Enemy.frame_name()` (`entities/enemies/base.py`; grunnnafnið ef grid vantar), sett í `anim.FRAMESETS` úr pakkanum (viðbót ritara: vörpunin): á ferð `_w1` þegar `int(anim_dist // STRIDE_PX[stíll]) % 2 == 1`, svífandi verur (`HOVER`) eftir tíma, `int(anim_ms // 220) % 2`, Skoffín (situr kyrrt) `_w1` í 200 ms á 1600 ms fresti · `WINDUP_STATES` (`base.py:32`) → `_tele` · `ATTACK_STATES` og `RECOIL_STATES` (`:33–34`) → `_atk` · fyrstu 140 ms `recover` → `_atk` · vankaður, flótti, spawn og dauði → grunngridið. Þegar veran á ramma verða `lift` og `spread` 0 í göngu (rammarnir bera skrefin); annað (hopp, halli, bylgja faldsins, hnipur og titringur í aðdraganda, teygja í árás, kremja við högg) leggst áfram ofan á. `self.sprite` er áfram grunnnafnið.
- **Ljós brún:** upplýst vera (`self.lit`), ekki Elite (gull-útlínan helst), fær útlínupixla (`OUTLINE` #0B0C12) efst og á þeirri hlið sem snýr að lampa Sunnu (`sign(lampi.x − x)`) litaða `PALETTE["g"]` (#8B90A3), einn pixill. Mynd per (rammamynd, hlið) í cache, mest 256 færslur (viðbót ritara). Augnapixlar óbreyttir. Óupplýst vera teiknar áfram ekkert á aðallagið.

**Skrár.**

<!-- skrar
N solhvorf/content/packs/v42_verur.py
N solhvorf/scenes/v42_verur.py
N tests/test_v42_verur.py
B solhvorf/entities/enemies/base.py
B solhvorf/entities/enemies/skoffin.py
B solhvorf/entities/enemies/thorgeirsboli.py
B solhvorf/entities/enemies/afturganga.py :: aðeins ef einingin teiknar sjálf: self.frame_name() í stað self.sprite
B solhvorf/entities/enemies/hverafugl.py :: sama
B solhvorf/entities/enemies/svipur.py :: sama
B solhvorf/entities/enemies/skeljaskrimsli.py :: sama
B solhvorf/entities/enemies/bjugnakraekir.py :: sama
B solhvorf/entities/enemies/skyrgamur.py :: sama
B solhvorf/entities/enemies/tilberamodir.py :: sama
B solhvorf/entities/enemies/gattathefur.py :: sama
-->

- Nýjar: `content/packs/v42_verur.py`, `scenes/v42_verur.py`, `tests/test_v42_verur.py`.
- Breyttar (pakkinn á þær í bylgjunni): `entities/enemies/base.py` (`frame_name`; `sprite_image` `:411–413`; hvíta blikkið og `body_only` í `draw` `:490–513`; augu í `draw_emissive` `:515–528`; `anim_geometry` með nafni rammans; ljósa brúnin), `skoffin.py` (eigin augu `:155` og `draw` `:163–172`), `thorgeirsboli.py` (`sprite_image` `:709`, `draw` `:721`; skuggamyndin utan herbergis heldur cache, `tests/test_p28_fixes.py::test_shadow_sprite_only_when_outside`). Aðrar verur teikna augu í gegnum `base.py` og breytast ekki; einingar nýju veranna átta (V25, V29) breytast aðeins ef þær teikna sjálfar (ein lína hver: `self.frame_name()`).
- Sameiginlegar (breytingu skilað sem kóðabút): engar. `render/anim.py` breytist ekki.

**Próf sem breyta væntu gildi.** Engin. Standa og eru keyrð: `tests/test_p02_anim.py::test_windup_is_lower_than_idle` (hnipur leggst ofan á `_tele`, svo hæð myndarinnar lækkar áfram), `::test_unlit_enemy_draws_nothing_and_only_eyes` og `::test_lit_eyes_follow_body` (hver rammi ber `*`; augu og líkami úr sama ramma), `::test_cache_is_bounded_and_stops_growing` (≤ 600 eftir blandaða hreyfingu; fari cache yfir fækkar stöðuafbrigðum, prófið breytist ekki), `::test_no_new_surface_per_frame_in_steady_state`, `tests/test_enemies.py::test_elite_sprite_is_bigger` (og `h.sprite == "leppaludi"`), `tests/test_p17_enemies.py`, `tests/test_p18_enemies.py`, `tests/test_p22_boli.py`, `tests/test_p28_fixes.py`.

**Viðmið.**

- **Röð innan pakkans (75 grid teiknuð blint).** Skref 1, eitt `coder`-kall: `frame_name()`, ljósa brúnin og AÐEINS gridin þrjú fyrir Útilegumann og senan `v42_probe_utilegumadur_strip` (gengur, miðar, skýtur). `coder` hættir og skilar. Aðallotan ber hana saman við `enemies_walk_strip_strip.png` og `enemy_windup_strip_strip.png` (`build/screens/scenes/p30_post/`) og samþykkir eða sendir eina leiðréttingu. Skref 2: hinar verur 1. hæðar og allra hæða (Draugur, Tilberi, Útburður, Haugbúi, Skuggabaldur, Sending: 18 grid) og `v42_b1_frames_strip`; aðallotan skoðar. Skref 3: verur 2. og 3. hæðar, Kertasníkir og Leppalúði (30 grid) og `v42_b23_frames_strip`. Skref 4: verur V29 og V25 (24 grid) og `v42_v3_frames_strip`.
- `tests/test_v42_verur.py`: `test_75_grids_shape_letters_and_eyes` · `test_tele_outline_differs_from_idle` (≥ 6 ógegnsæir pixlar ólíkir, hver tegund) · `test_three_grids_per_attack_cycle[25 tegundir]` (á ALVÖRU hæð í bardagaherbergi biome verunnar: aðdragandi → árás → hvíld notar ≥ 3 ólík grid) · `test_unlit_frames_only_eyes[25 tegundir]` (hver rammi utan ljóss: ekkert á aðallagi, aðeins augnapixlar á emissive) · `test_rim_only_when_lit_not_eyes_not_elite` · `test_logic_unchanged` (`game.run(smoke_steps=1800)`: sama atburðaskrá með tóm og full rammasett) · `test_no_new_surface_after_warmup`.
- Senur fyrir og eftir: `enemies_walk_strip`, `enemy_windup_strip`, `enemy_strip`, `new_enemies_sheet`, `p18_sheet`, `boli_sheet`, `fight_b1`, `fight_b2`, `fight_b3`, `elite_b1`; `new_creatures_v29_sheet`, `elite_sheet`; nýjar `v42_probe_utilegumadur_strip`, `v42_b1_frames_strip`, `v42_b23_frames_strip`, `v42_v3_frames_strip`, `v42_rim_b2` (Nykur, Skotta og Skuggabaldur á dökku gólfi í lampaljósi).
- `--smoke 30000 --smoke-report --invariants` skilar 0 (aðeins teikning).
- Þarf mannlega prófun: hvort aðdragandinn sést fyrr á líkamanum en á viðvöruninni; hvort brúnin er of björt á ljósum verum.

**Ekki hluti af pakkanum.** Bossar og varabossar (V33, V34, V35); ný hljóð eða raddir; breyting á tímum, formum eða damage.

**Skorið fyrst innan pakkans.** Skref 4: rammar vera V29 og V25 (24 grid). Svo skref 3: verur 2. og 3. hæðar, Kertasníkir og Leppalúði (30 grid). Svo `_w1` svífandi vera. Aldrei skorið: rammakerfið, ljósa brúnin og `_tele` og `_atk` veranna sjö í skrefum 1–2 (14 grid).

## 6.9 · Bylgja 9 · Fínpússun

### V41 · Saga í myndum, skipti og endir

**Bylgja 9 · stærð M · úr: A6 · þarf á undan: V11, V13, V20, V21, V36, V40 (mjúkt: án V40 sleppir upphafsatriðið hnappi stýripinna)**

**Markmið.** Fyrstu 30 sekúndurnar og síðustu 10: nýr leikmaður sér hver Sunna er, hvað lampinn er og hvers vegna hún fer niður; hver ný hæð segir „þú ert komin dýpra“; dauðinn lokast á lampann og sólarupprásin í sigri fær allan skjáinn. Þjónar „skilja án leiðbeininga“ og „aldrei frumgerð“.

**Hvað verður til.**

1. **Upphafsatriði** `solhvorf/states/intro.py`, `IntroState`: fjórar myndir í 1280 × 720, 3,5 s hver (14 s), 300 ms skipti gegnum svart í 4 dither-þrepum (viðbót ritara); hvaða takki, smellur eða hnappur stýripinna sem er (`CONTROLLERBUTTONDOWN`, V40; án V40 aðeins takki og smellur) sleppir öllu atriðinu. Texti í `STORT` ×2 neðst, miðjaður:

| Mynd | Hvað sést | Texti |
|---|---|---|
| 1 | bærinn undir norðurljósum, sólin kemur ekki upp (`main_menu.build_background` og `_draw_animated_background`, `f_baer`) | „Á lengstu nótt ársins kom sólin ekki upp.“ (`strings.STORY[0]`) |
| 2 | skuggamynd Grýlu á fjallsbrún (`gryla` í `x`/`k`, ×4) með glóandi poka (`g_sack`) | „Grýla bar hana heim í pokanum sínum.“ (`STORY[1]`) |
| 3 | baðstofan: Amma réttir Sunnu lampann (gridin `hub_*`, `amma`, `sunna_d_idle_0`, ×4) | „Þú átt síðasta lampann sem logar enn.“ (`STORY[2]`) |
| 4 | Sunna við hellisopið, bakið í okkur (`main_menu._cave`, `sunna_u_idle_0` ×4) | „Farðu niður og sæktu hana.“ (viðbót ritara; aðallotan yfirfer í verklýsingu) |

   - Sýnt sjálfkrafa þegar `stats["runs_started"] == 0` og `game.gating` er satt (V21: satt í venjulegum leik og `--fresh`, ósatt í `--smoke` og prófum); ekkert nýtt í vistun. Ræst úr `BootState` (`states/boot.py:95–97`) í stað `MainMenuState`, og atriðið skiptir svo í aðalvalmyndina. Aldrei eftir „Byrja“.
2. **Milli hæða** (`states/run.py:880`, `_do_next_floor`): `self.game.fade(TIMING["stair_fade_ms"], iris=…, card=…)`. `PostFX.start_fade(snapshot, ms, iris=None, card=None, slide=None)` í `render/fx.py:252` geymir aðeins færibreyturnar, og `PostFX.draw` lætur nýju eininguna `solhvorf/render/transitions.py` (klasi `Transition`, V41) teikna fade-ið þegar `iris`, `card` eða `slide` er gefið; annars er alpha-fade óbreytt (krókarnir í `fx.py` eru kóðabútur, því V46 á skrána í bylgju 9). Ferlið: 0–300 ms lokast iris á Sunnu (miðja á skjástöðu hennar; radíus úr 760 px í 0 í 2 px þrepum; hringur teiknaður á forúthlutaðan maska); 300–1100 ms spjald á svörtu; 1100–1400 ms opnast iris á nýju hæðinni um nýja stöðu Sunnu; eftir það ekkert. `fading` er satt til 2 × `ms` eins og nú og `_fade_ms` er 800 (`TIMING["stair_fade_ms"]` óbreytt). Rökfræðin bíður ekki: aðeins teikning, svo `--smoke` gefur sömu atburðarás.
   - Spjaldið: „2. hæð“ (`f"{n}. hæð"`) í `STORT` ×4 og heiti hæðar í hástöfum úr `strings.BIOME_NAMES` („ÍSHELLAR“) í `STORT` ×6 (A6: ×5; V13 leyfir aðeins jafna margfaldara); ein lína um hæðina í `STORT` ×2 (viðbót ritara, aðallotan yfirfer): 1. „Hraunið man enn eldinn.“ · 2. „Kuldinn étur ljósið.“ · 3. „Hér býr hún.“; merki hæðar ×4: ný grid 32 × 32 `emblem_hraun` (glóandi sprunga í stuðlabergi), `emblem_is` (grýlukerti), `emblem_hellir` (pottur yfir eldi) (viðbót ritara: myndefni). 1. hæð fær sama spjald í upphafi runs (viðbót ritara).
3. **Dauði** (`states/run.py:1355`, `_on_player_died`): `self.fx.fade_out(TIMING["game_over_fade_ms"], iris=…)` (`PostFX.fade_out(ms, iris=None)`, teiknað af `transitions.py`): í stað fade lokast iris á lampann (`Player.lamp_offset()`, V11). `fade_out_alpha()` skilar sama ferli og nú (0 í upphafi, 100–160 við 750 ms, < 255 við 1483 ms, 255 við 1500 ms); radíus iris = (1 − alpha / 255) × 760 px í 2 px þrepum.
   - **Game over:** sprite þess sem drap ×6 við hliðina á orsakarlínu V20: `killed_by` → grunn-sprite úr `ENEMIES`/`BOSSES` (Elite 3. hæðar `leppaludi`), margfaldari `min(6, 144 // hæð gridsins)` (Bossar ×3; viðbót ritara); upptök án sprite (t.d. `"lava"`) fá enga mynd. Í cache.
4. **Sigur** (`states/victory.py`, útgáfa V20 og V36): sólarupprásin ein á skjánum fyrstu 4 s. `REVEAL_VICTORY` (`victory.py:152–158`) verður orðrétt (nú í sviga): `"title": (4000, 300)` (1700, 900), `"cause": (4100, 300)` (2500, 500), `"panel": (4000, 280)` (3800, 280), `"rows": (4300, 170, 280)` (3950, 170, 300), `"silver": (5500, 900)` (5000, 900), `"buttons": (5800, 100, 300)` (5300, 100, 300); allar fimm raðir eru komnar við 4300 + 4 × 280 = 5420 ms og silfrið talið við 6400 ms, innan 7000 ms prófsins. Yfirlitið rennur svo inn frá hægri brún á 300 ms í 2 px þrepum og endar í hægri þriðjungi, x 853–1253, y 140–600 (viðbót ritara: utan punktanna sem `test_victory_corners_and_sky_layers` les, (900, 24) og hornanna); Sunna og Amma ×4 á hlaðinu (nú ×3, `PEOPLE_SCALE`, `victory.py:139`). Leiðin í eftirmála V36 er óbreytt.
5. **Milli valmyndaskjáa:** 120 ms rennsli (`UI_SLIDE_MS = 120`, viðbót ritara: í `render/transitions.py`) í stað 250 ms fade: `Game.slide(direction)` kallar `fx.start_fade(snapshot, 120, slide=direction)`; gamla myndin rennur út í 2 px þrepum yfir lifandi nýju myndina. Á við `boot.py:96`, `game.py:362` (`open_hub`), `game_over.py:312`, `pause.py:145`, `hub.py:1070`. Ekki inn í run (`game.py:382`), ekki stigi og ekki dauði. `Game.fade` (250 ms) er áfram til.
- Nýir strengir (línan í mynd 4, línurnar þrjár, „{n}. hæð“) og gridin þrjú skráð í `solhvorf/content/packs/v41_saga.py` (`reg.strings`, `reg.sprites`).

**Skrár.**

<!-- skrar
N solhvorf/states/intro.py
N solhvorf/render/transitions.py
N solhvorf/content/packs/v41_saga.py
N solhvorf/scenes/v41_saga.py
N tests/test_v41_saga.py
B solhvorf/states/run.py
B solhvorf/states/game_over.py
B solhvorf/states/boot.py
B solhvorf/states/victory.py
B solhvorf/states/pause.py
B solhvorf/ui/layout.py
S solhvorf/render/fx.py :: start_fade(snapshot, ms, iris=None, card=None, slide=None) og fade_out(ms, iris=None) geyma færibreytur; draw kallar transitions þegar þær eru gefnar (V46 á skrána)
S solhvorf/game.py :: fade(ms, iris=None, card=None) og slide(direction); open_hub notar slide (V44 á skrána)
S solhvorf/states/hub.py :: _to_menu notar game.slide (V46 á skrána)
-->

- Nýjar: `states/intro.py`, `render/transitions.py` (`Transition`: iris á forúthlutuðum maska, spjald milli hæða, rennsli og `UI_SLIDE_MS`), `content/packs/v41_saga.py`, `scenes/v41_saga.py`, `tests/test_v41_saga.py`.
- Breyttar (pakkinn á þær í bylgjunni): `states/run.py` (`_do_next_floor` sendir iris og spjald í `game.fade`, spjald 1. hæðar í upphafi runs, `_on_player_died` sendir iris á lampann í `fx.fade_out`; kóðabútur V45 í skrána fer til samsetningar, því hann er ekki orðréttur), `states/game_over.py` (sprite þess sem drap ×6 við orsakarlínu, `_to_menu` notar `game.slide`; kóðabútur V44, nafn endurspilunarskrár í seed-línu, fer til samsetningar), `states/boot.py`, `states/victory.py`, `states/pause.py` (ein lína), `ui/layout.py` (rammi yfirlits sigurs).
- Sameiginlegar (breytingu skilað sem kóðabút): `render/fx.py` (krókarnir í `PostFX`, um 10 línur; V46 á skrána), `game.py` (`fade`, `slide`; V44 á skrána), `states/hub.py` (ein lína; V46 á skrána). V40 (bylgja 8) er kominn á undan, svo V41 byggir á útgáfu hans af `run.py`, `game_over.py`, `hub.py` og `game.py`; enginn kóðabútur fer til V40.

**Próf sem breyta væntu gildi.** Engin. Standa óbreytt og eru keyrð: `tests/test_state_core.py::test_pause_to_menu_and_stairs_start_fade` (`fading` og `_fade_ms == 800`), `::test_death_fade_grows_to_black` (sama alpha-ferli), `::test_postfx_start_fade`, `::test_game_fade_does_not_block_menu_start` (`fading` í rennsli), `::test_main_menu_enter_switches_to_run`, `tests/test_state_m9.py::test_m9_boot_progress_and_main_menu`, `::test_m9_boot_builds_33_sounds_under_3_s` (atriðið kemur aðeins með `game.gating`), `tests/test_p04_menu.py::test_enter_works_on_first_frame`, `tests/test_p14_bossframe.py::test_victory_summary_rows_one_by_one_and_silver_counts` (fyrsta röð ≥ 3500 ms; allar 5 fyrir 7000 ms: 4300 + 4 × 280), `::test_victory_corners_and_sky_layers`, `::test_victory_same_steps_same_image`, `::test_no_new_surface_per_frame_and_fast[victory|game_over]`, `::test_game_over_rows_come_in_and_buttons_work_immediately`. Aðalvalmyndin heldur 5 hnöppum.

**Viðmið.**

- `tests/test_v41_saga.py`: `test_intro_only_first_run_with_gating` (gating og `runs_started == 0` → `IntroState` eftir boot, svo aðalvalmynd eftir 14 s; `runs_started == 1` eða án gating → aðalvalmynd strax) · `test_intro_any_key_or_click_skips` · `test_intro_texts` (fjórir textar, þrír orðrétt úr `STORY`) · `test_stairs_iris_card_timeline` (150 ms: iris hálfluktur; 700 ms: textapixlar spjaldsins í miðju; 1500 ms: ekkert spjald; `run.time_s` vex meðan spjaldið sést) · `test_card_does_not_change_events` (`game.run(smoke_steps=1800)`: sama atburðaskrá með og án spjalds) · `test_death_iris_on_lamp` (1000 ms: svart utan hrings, miðja ±2 px frá lampanum) · `test_killer_sprite[draugur|natttroll|lava]` · `test_victory_sun_alone_then_panel_right` (yfirlit = allt sem teiknað er nema himinn, sól og fólk; engir pixlar yfirlits fyrir 4000 ms; svo innan x ≥ 853) · `test_reveal_victory_table` (gildin sex orðrétt) · `test_menu_slide_120_ms` · `test_no_new_surfaces_intro_and_card` (eftir upphitun).
- `--smoke 30000 --smoke-report --invariants` og `--smoke 30000 --fresh` skila 0 (í `--fresh` sleppir botinn atriðinu með takka).
- Senur fyrir og eftir: `victory_full`, `sunrise_strip`, `gameover_full`, `death_strip`, `menu`, `stairs_b1`; nýjar `v41_intro_strip`, `v41_floor_card_strip`, `v41_death_iris_strip`, `v41_sunrise_strip`, `v41_gameover_killer`.
- Þarf mannlega prófun: lengd atriðisins (14 s) og hvort myndirnar fjórar segja söguna án texta; hvort spjaldið milli hæða er of langt (1,4 s).

**Ekki hluti af pakkanum.** Kennsla fyrsta runs (V10); eftirmáli og sannur endir (V36); tónlist atriðisins (spilar lag valmyndar V15); enska; breyting á tímum `TIMING`.

**Skorið fyrst innan pakkans.** Rennslið milli valmynda og mynd þess sem drap á Game over (A6), svo spjald 1. hæðar. Aldrei skorið: upphafsatriðið, spjaldið milli hæða og óhindruð sólarupprás.

### V43 · Nesti og ullarlitir (silfur skiptir alltaf máli)

**Bylgja 9 · stærð M · úr: D7 · þarf á undan: V11, V21, V26, V38**

**Markmið.** Silfur hefur tilgang eftir að allt er keypt: Amma býður nesti fyrir næsta run (ákvörðun fyrir hvert run) og rokkurinn litar ull í húfu og peysu Sunnu (langtímamarkmið án áhrifa á spilun). Valið „þetta run eða það næsta“ (`DESIGN.md:274`) lifir eftir 11. run. Þjónar „vilja annað run strax“.

**Hvað verður til.**

- **Nesti Ömmu** (`hub_features/nesti.py`), á reitnum `SLOTS["nesti"]` (V21: við askinn á borðinu), „[E] Nesti Ömmu“ (viðbót ritara). Opnast með afrekinu `flikur8` (V21, `reg.unlock("system", "nesti", "flikur8", "Nesti Ömmu")`; D7 nefndi `merchant5`, sem V21 breytti); með hliðin af er það virkt eftir 3 lokin run (varaleið D7), svo baðstofan á tómri vistun er óbreytt. Mest eitt nesti per run; það er notað í byrjun næsta runs hvernig sem það fer. Amma býður tvennt af fimm í hverri heimsókn, ráðið af fjölda runa: `random.Random(NESTI["seed_salt"] ^ stats.runs_started).sample(röð, 2)`, svo ekki er hægt að stokka með því að ganga út og inn.

| id | Nesti | Verð | Áhrif |
|---|---|---|---|
| `lysisflaska` | Lýsisflaska | 30 | lampinn fær 40 lýsi sjálfkrafa þegar lýsið fer fyrst undir 20 |
| `kleinur` | Kleinur | 40 | fyrsta höggið í runinu meiðir ekki |
| `vasapeningar` | Vasapeningar | 50 | byrjar runið með 30 silfur |
| `runakefli` | Rúnakefli | 70 | byrjar með eina algenga rún (sést við kaupin) |
| `raudskinnublad` | Rauðskinnublað | 90 | byrjar með eitt blað (val um tvo galdrastafi í byrjunarherberginu) |

- **Útfærsla nestis** (`addons/nesti.py`, les og tæmir `meta.nesti` í `on_enter`): Lýsisflaska hlustar á `oil_changed` og kallar einu sinni á `player.lantern.gain(40, "nesti")`; Kleinur endurgjalda fyrsta högg runsins eins og Rosahringur gerir (`addons/staves.py:554-565`, og sama leið fyrir banahögg); Vasapeningar: `ctx.silver += 30` og `silver_changed`; Rúnakefli: `run.take_rune(rún)`; rúnin er valin við kaupin úr algengum rúnum sem gátt V21 leyfir, með `Random(NESTI["seed_salt"] ^ 0x5E ^ runs_started)`, sýnd á spjaldinu og geymd í `meta.nesti_rune`; Rauðskinnublað: `run.addons.get("staves").drop_page(pos)` í byrjunarherbergi 1. hæðar (aðeins ef gáttin leyfir minnst tvo stafi; annars er það ekki boðið, viðbót ritara).
- **Spjaldið:** tvær línur (mynd, nafn, áhrif, verð); Enter kaupir, silfrið fer af `meta.silver`, vistað strax; eftir kaup: „Í malnum: {nafn}“ og ekkert annað boðið fyrr en eftir næsta run. Of lítið silfur: verðið dauft (`UI["text_dim"]`) eins og læst kaup hjá Ömmu (viðbót ritara). Keypt nesti sést sem lítill böggull við askinn á reitnum `SLOTS["bogull"]` (V21; bakað, `room_key` breytist).
- **Litir á ull** (`hub_features/rokkur.py`), á reitnum `SLOTS["rokkur"]` (V21: við rokkinn), „[E] Rokkurinn“ (viðbót ritara): litur á húfu og peysu Sunnu, aðeins útlit, sést í runi og baðstofu. Fimm til sölu, tveir aðeins sem laun. Nöfn, stafir og tveir litir per flík eru viðbót ritara; aðeins stafir sem eru til í `PALETTE` (enginn nýr stafur):

| id | Heiti | Verð | Húfa (r, R) | Peysa (b, B) |
|---|---|---|---|---|
| `raud` | Rauð húfa (sjálfgildi) | – | r, R | b, B |
| `morautt` | Mórautt | 200 | n, N | t, T |
| `gratt` | Grátt | 300 | g, G | s, g |
| `graent` | Grænt | 400 | e, E | u, U |
| `fjolublatt` | Fjólublátt | 500 | p, P | m, p |
| `gullid` | Gullið | 600 | y, t | t, T |
| `hvitt` | Hvítt (laun: `threttandinn`) | – | w, s | w, s |
| `saudsvart` | Sauðsvart (laun: `codex_full`) | – | x, k | x, K |

  Samtals 2000 silfur. Launalitirnir eru skráðir með `unlock="threttandinn"` (afrekið skráir V26) og `unlock="codex_full"` (V38); hliðið er V21. Þeir sýna „Opnast með: {afrek}“ þar til þá.
- **Litbrigðin** (`render/looks.py`): stafavörpun á ALLA ramma Sunnu: `sunna` og öll 34 grid `sunna_*` úr V11 (kyrr, ganga, árás, Dash, högg, Blossi og dauði í öllum stefnum; ekki vopnagridin `hw_*`), eitt cache per lit og ramma, búið til við fyrstu notkun, aldrei í hverjum ramma. Vörpunin breytir AÐEINS stöfunum í töflunni (r/R á húfu, b/B á peysu); hvítu munstrin (`w`) haldast. `sunna` í `v2.2` notar `r` í húfu og `b` í peysu (`R` og `B` koma ekki fyrir; sannreynt í `sprites.py`), og V11 notar aðeins stafi sem `sunna` notar; stafirnir eru samt lesnir úr gridunum. `AssetFactory.sprite` skilar litbrigðinu fyrir ramma Sunnu þegar litur annar en `raud` er valinn. `SPRITES` (31 lykill) er ósnert.
- **Gögn** (efnisskrá, `v43_nesti.py`): `NESTI` (taflan, `seed_salt`, `oil_below` 20, `oil_gain` 40, `start_silver` 30), `LOOKS` (taflan), strengir (nöfn, áhrif orðrétt úr töflunni, hint spjaldanna), vistun `reg.save_default(("meta", "nesti"), None)`, `reg.save_default(("meta", "nesti_rune"), None)` (viðbót ritara) og `reg.save_default(("meta", "looks"), {"owned": ["raud"], "selected": "raud"})`. Klemmt: `nesti` þekkt id eða `None`; `selected` í `owned`, annars `raud`.
- **Hagkerfið:** heildin sem silfur getur farið í hækkar um 2000 (litirnir) auk nestis í hverju runi; `MetaProgression.total_cost()` er áfram „flíkur og vopn“.

**Skrár.**

<!-- skrar
N solhvorf/content/packs/v43_nesti.py
N solhvorf/hub_features/nesti.py
N solhvorf/hub_features/rokkur.py
N solhvorf/addons/nesti.py
T tests/expected_counts.py :: addon_names + "aim_arrow" -> + "nesti"
N solhvorf/render/looks.py
N solhvorf/scenes/v43_nesti.py
N tests/test_v43_nesti.py
S solhvorf/render/assets.py :: sprite(name) skilar looks.variant(name, valinn litur) fyrir ramma Sunnu
-->

- Nýjar: efnispakkinn, tveir eiginleikar baðstofunnar, viðbótin, litbrigðin, sena og próf.
- Breyttar (pakkinn á þær í bylgjunni): engar skrár sem eru til.
- Sameiginlegar: `render/assets.py` (ein grein í `sprite`; enginn pakki bylgju 9 á hana, svo samsetningin setur bútinn inn).

**Próf sem breyta væntu gildi.** Engin. `tests/test_progression.py::test_total_cost_is_2460` er óbreytt af þessum pakka (litirnir eru taldir sér; V28 breytir tölunni). `tests/test_p05_hub.py::test_hub_draws_empty_and_full` og senurnar `hub*` standast (nestið er óvirkt á tómri vistun og rokkurinn teiknar ekkert nýtt).

**Viðmið.**

- `tests/test_v43_nesti.py`: `test_offer_depends_only_on_runs` (út og inn gefur sama tilboð; næsta run annað); `test_one_nesti_per_run_and_consumed_once` (notað í byrjun næsta runs, `meta.nesti` tómt eftir það, líka eftir dauða); `test_no_effect_without_nesti` (run með og án viðbótarinnar eins); eitt próf per nesti á alvöru hæð (`test_flask_at_20`, `test_kleinur_first_hit_only`, `test_vasapeningar_30`, `test_runakefli_shown_rune_taken`, `test_raudskinnublad_page_in_start_room`); `test_locked_until_flikur8` (`gating=True`); `test_look_changes_only_mapped_letters` (yfir `sunna` og öll 34 grid `sunna_*`: allir aðrir pixlar eins, og hver rammi með húfu eða peysu breytist í hverjum lit nema `raud`); `test_buy_select_and_reward_looks_locked`; `test_look_cache_no_new_surfaces`.
- `python main.py --smoke 30000 --smoke-report --invariants`: sama atburðarás (ekkert nesti í smoke); `--smoke 30000 --fresh` skilar 0.
- Senur `v43_nesti_panel`, `v43_rokkur_panel`, `v43_sunna_looks` (Sunna í öllum átta litum, baðstofa og run); benchmark óbreytt.
- Þarf mannlega prófun: eru litirnir fallegir á Sunnu; eru verð nestis í réttu hlutfalli við silfur per run (um 57–783).

**Ekki hluti af pakkanum.** Bónir Ömmu (S14); nýjar flíkur eða vopn; litir á öðru en húfu og peysu; ný sprite-grid.

**Skorið fyrst innan pakkans.** (1) Launalitirnir tveir; (2) böggullinn við askinn; (3) Rauðskinnublað og Rúnakefli úr nestinu (þrjú eftir). Nestið og litirnir fimm standa.

### V44 · Seed-innsláttur, endurspilun og spilunarskrá

**Bylgja 9 · stærð M · úr: D9 (án Nætur dagsins) + F7 (endurspilun; spilunarskráin er í V27) · þarf á undan: V02, V08, V17, V18, V19, V20, V21, V26, V27, V31, V40 (mjúkt: án hans les pakkinn hrá lyklainntök beint úr `core/input.py`)**

**Markmið.** Leikmaðurinn getur slegið inn seed, sem lokaskjárinn sýnir þegar, og spilað sömu nótt aftur eða sent hana öðrum. Hver villa sem hann lendir í verður skrá sem má senda og endurspila að skrefinu (P31 hefði fundist á mínútum í stað sérsmíðaðrar hermunar), og línan sem hvert run hans skrifar í spilunarskrá V27 vísar á endurspilunina. Þjónar „aldrei frumgerð“.

**Hvað verður til.**

- **Seed-innsláttur** (D9) í spjaldinu „Kertin“ (`solhvorf/hub_features/kertin.py`, V26):
  - Lína „Seed“ undir kertunum: 1–10 tölustafir (efri röð og talnaborð), Backspace eyðir, Enter byrjar run strax með því seed. Tómt svið: dyrnar ráða og seed er slembið. Utan 1–2147483647 (`SEED_MIN`, `SEED_MAX`, `solhvorf/game.py:30`) er hafnað með „Seed er tala frá 1 upp í 2147483647.“ (viðbót ritara).
  - Lína „Síðasta seed“: Enter fyllir inn `run_history[0]["seed"]`; óvirk ef sagan er tóm.
  - Hvenær: meðan Skammdegi er lokað (`open == 0`) opnast seed-línurnar með eigin `HubFeature` V44 (`hub_features/seed.py`, „[E] Seed“) á sama reit, `SLOTS["kertin"]`, og aðeins eftir fyrsta lokið run (`run_history` ekki tómt); á tómri vistun er baðstofan óbreytt (`test_hub_unchanged_when_closed`, V26, stendur). Frá `open ≥ 1` eru línurnar tvær neðst í spjaldi Kertanna (V26), og eiginleiki V44 er óvirkur. Innslegið seed gildir eitt run.
  - Tölustafir 4–0 hafa enga aðgerð í `KEYS`, og 1–3 eru `pick_1`–`pick_3` (`config.py:802–803`), sem baðstofan notar ekki; spjaldið les tölustafina hráa úr `typed_keys()` (V40) og hunsar aðgerðirnar meðan það er opið. Án V40: `typed_keys()` í `solhvorf/core/input.py` (S).
  - `Game.start_run(biome_index=None, seed=None, mode="normal")`: seed gefið → `mode="seed"`. `run_ended` ber `mode`; HVER færsla run-sögunnar fær lykilinn `mode` (`"normal"`, `"seed"`, og `"practice"` í V49; `"normal"` þegar atburðurinn ber ekkert `mode`), svo færslan hefur 12 lykla í stað 11 (`HISTORY_KEYS` í `solhvorf/meta/stats.py:19–20` fær `"mode"`); allt telur nema `best_time_s`, sem uppfærist aðeins í `"normal"` (`solhvorf/meta/stats.py:152–166`). Eldri færslur án `mode` eru lesnar sem `"normal"` (engin uppfærsla vistunar; V08 bætir ekki `mode` við).
  - Strengir í `solhvorf/content/packs/v44_seed.py`, orðrétt: „Seed“, „Síðasta seed“ (D9), „Enter: byrja run með þessu seed“, „Seed er tala frá 1 upp í 2147483647.“, „endurspilun {name}“ (viðbót ritara).
- **Endurspilun** (`solhvorf/core/replay.py`; í `core/`, ekki `sim/`, svo leikurinn flytji aldrei inn `solhvorf/sim/`, V17):
  - `Recorder` tekur upp hvert run í leið leikmannsins eftir sömu reglu og spilunarskrá V27: `Game(record=None)` = á AÐEINS í `Game.play()` (V18; aldrei headless, `--smoke`, `--play`, `--benchmark` né próf), próf senda `record=True`; frá `run_started` til `run_ended`. Haus: `format` 1; `version` (`solhvorf.__version__`, V31); `content_hash` = sha1 yfir allar töflur í `config` og auðkenni efnisskrárinnar (viðbót ritara: útgáfunúmerið breytist ekki þegar tala breytist milli smíða); seed, upphafshæð, vopn, `mode`, virkar viðbætur, og afrit af `save_data` við upphaf runs (viðbót ritara: nær yfir flíkur, `intros_seen`, `hints_seen`, opnanir, Skammdegi, nesti og stillingar sem snerta spilun).
  - Ein færsla á hvern ramma með inntaki EÐA öðrum skrefafjölda en 1: (rammanúmer, skref, atburðir). Skráð á ramma því `Game._advance` vinnur inntak einu sinni á ramma og keyrir svo 0–5 skref (`game.py:146–156`). Atburðir eins og `advance_logic` fær þá (mús í 1280 × 720 eftir vörpun V09): `KEYDOWN`/`KEYUP` (key), `MOUSEBUTTONDOWN`/`MOUSEBUTTONUP` (button, pos), `MOUSEMOTION` (pos), `WINDOWFOCUSLOST`. Fyrsta færslan er afgangur rammans þar sem runið byrjaði.
  - Lok: `result` og `events_sha1` (aðferð V17). JSON þjappað með `zlib` í `<user_dir()>/replays/ÁÁÁÁMMDD-HHMMSS_<seed>_<result>.replay` (`solhvorf/core/paths.py`, V08; ekki `save/`). Skrifað við lok runs, við hrun (í `except`-grein `Game.play()`, á undan `crash.handle_crash` úr V18) og við inngrip varðhundsins (`watchdog`, V02: `..._watchdog.replay`, runið heldur áfram). Mest 20 skrár; elstu eytt.
  - `Game.advance_logic(events, steps=None)`: `steps` gefið → nákvæmlega svo mörg skref (endurspilun), annars uppsöfnun eins og nú.
  - Rofinn: `solhvorf/__main__.py` (þangað fluttist `main` í V31; `main.py` flytur hann aðeins áfram) fær `if "--replay" in argv: return solhvorf.core.replay.main(argv)`; `python main.py --replay SKRÁ [--headless] [--until SKREF] [--screenshot PATH]`. Í glugga sýnt á rauntíma; headless án teikningar og síðasti ramminn teiknaður fyrir `--screenshot`. Skilakóði 0 ef `result` og `events_sha1` passa, 2 ef þau víkja frá, 3 fyrir skemmda skrá eða annan `version` eða `content_hash`, alltaf með skýrum skilaboðum og án traceback (viðbót ritara: kóðarnir).
  - Lokaskjárinn: seed-línan (`GameOverState.seed_text`, `solhvorf/states/game_over.py:266–268`) fær nafn skrárinnar, „seed 20261221 · endurspilun 20261221-214233_20261221_death.replay“ (viðbót ritara: sama lína, enginn nýr reitur í `ui/layout.py`).
- **Spilunarskráin** (V27, `solhvorf/core/playlog.py`): línan fær lykilinn `replay` (nafn endurspilunarskrárinnar) og `mode` getur nú verið `"seed"`.
- **Ákveðið (friðhelgi):** upptaka og spilunarskrá eru sjálfgefið á, aðeins á vél notandans; ekkert er sent. „Um leikinn“ (V48) sýnir möppuna. Ný lína „Skrá spilun“ (rofi, sjálfgildi `True`, flipinn „Almennt“) í `config.SETTINGS_ROWS_EXTRA` (`reg.config`, leiðin úr V19, svo `states/settings.py` breytist ekki) og `reg.save_default(("settings", "record"), True)`; slökkt: hvorki endurspilun né lína í `runs.jsonl`. `SOLHVORF_NO_RECORD=1` slekkur líka á hvoru tveggja.
- `.gitignore`: `replays/` (flytjanlegur hamur V08 getur sett `user_dir()` í verkefnismöppuna; `logs/` bætti V02 við).

**Skrár.**

<!-- skrar
N solhvorf/core/replay.py
N solhvorf/hub_features/seed.py
N solhvorf/content/packs/v44_seed.py
N solhvorf/scenes/v44_seed.py
N tests/test_v44_replay.py
N tests/test_v44_seed.py
B solhvorf/game.py :: start_run(seed, mode), advance_logic(steps), Recorder í Game.play og við hrun (record=None úr V27)
B solhvorf/__main__.py :: --replay vísar á solhvorf.core.replay.main
B solhvorf/hub_features/kertin.py :: línurnar Seed og Síðasta seed
B solhvorf/core/playlog.py :: lykillinn replay í línunni; record-stillingin
B .gitignore :: replays/
S solhvorf/states/game_over.py :: nafn endurspilunarskrár í seed-línu (V41 á skrána í bylgju 9)
S solhvorf/meta/stats.py :: mode í hverri færslu run-sögu; best_time_s aðeins í mode normal
S solhvorf/core/input.py :: typed_keys() ef V40 bætti ekki við hráu lyklainntaki
T tests/expected_counts.py :: history_keys 11 -> 12
T tests/expected_counts.py :: settings_defaults 16 lyklar -> 17 lyklar
-->

- Nýjar: `solhvorf/core/replay.py`, `solhvorf/hub_features/seed.py`, `solhvorf/content/packs/v44_seed.py`, `solhvorf/scenes/v44_seed.py`, `tests/test_v44_replay.py`, `tests/test_v44_seed.py`.
- Breyttar (pakkinn á þær í bylgjunni): `solhvorf/game.py` (kóðabútur V41, `fade(ms, iris, card)` og `slide`, fer til samsetningar, því hann er ekki orðréttur), `solhvorf/__main__.py`, `solhvorf/hub_features/kertin.py`, `solhvorf/core/playlog.py` (V27), `.gitignore`.
- Sameiginlegar (breytingu skilað sem kóðabút): `solhvorf/states/game_over.py` (2–4 línur í `seed_text`; V41 á skrána í bylgju 9; samsetning), `solhvorf/meta/stats.py` (3–5 línur), `solhvorf/core/input.py` (aðeins ef V40 skilaði ekki hráu inntaki).

**Próf sem breyta væntu gildi.** `tests/test_stats.py::test_history_entry_keys_and_values`: `len(e) == 11` (lykill `history_keys`) 11 → 12 og væntanlega orðabókin `{"date": …, "killed_by": "jolakottur"}` fær `"mode": "normal"` (12 lyklar); `set(e) == set(HISTORY_KEYS)` stendur, því `HISTORY_KEYS` fær `"mode"`. Hvers vegna: run-sagan segir nú hvernig runið var byrjað (D9). V26 bætir engum lykli við á stigi 0, svo hann breytir ekki tölunni. `tests/test_save.py::test_default_save_matches_section_25`: `settings_defaults` 16 → 17 lyklar (`record` `True`; V45 fer svo 17 → 18). `tests/test_state_stack.py::test_new_seed_and_fallback_and_start_events` stendur óbreytt (sjálfgefna leiðin er óbreytt).

**Viðmið.**

- `tests/test_v44_replay.py`: `test_smoke_3000_recorded_and_replayed_same_sha1` (í nýju ferli) · `test_play_run_replayed_same_end_state` (úrslit, hæð, líf, lýsi, silfur) · `test_variable_frame_dt_replays_exactly` (hermdur gluggaleikur með 0–5 skrefum á ramma; viðbót ritara, svarar „ósannreyndu“ í 5. kafla úttektar f) · `test_corrupt_or_foreign_file_exit_3_with_message` · `test_no_recording_in_headless_smoke_or_tests` · `test_keeps_newest_20` · `test_written_on_crash_and_watchdog` · `test_runs_jsonl_line_names_replay` · `test_record_setting_off_writes_nothing` (`settings.record` `False`: hvorki skrá í `replays/` né lína í `runs.jsonl`) · `test_game_does_not_import_sim`.
- `tests/test_v44_seed.py`: `test_typed_seed_starts_run_with_that_seed` (2, 0, 2, 6, 1, 2, 2, 1, Enter í alvöru `HubState` → `run.seed == 20261221`, `mode == "seed"`) · `test_backspace_and_ten_digit_limit` · `test_out_of_range_rejected` · `test_last_seed_fills_from_history` · `test_same_seed_twice_same_floor_and_offers` · `test_seed_run_keeps_best_time` · `test_seed_feature_only_after_first_run_while_closed` (tóm vistun: enginn [E]-staður; eitt lokið run og `open == 0`: „[E] Seed“; `open ≥ 1`: línurnar í spjaldi Kertanna) · `test_hub_unchanged_when_closed` (V26) stendur.
- Sena `hub_kertin_seed` (spjaldið með innslegnu seed) í `solhvorf/scenes/v44_seed.py`.
- `--smoke 1800` og `--smoke 30000 --smoke-report` gefa sömu línur og fyrir pakkann (upptakan er af).
- Þarf mannlega prófun: að skrá úr glugga notandans (VSync, breytilegt rammabil) endurspilist með sama sha1.

**Ekki hluti af pakkanum.** Nótt dagsins og stig dagsins (S14); stigalisti; sjálfvirk sending skráa; vistun í miðju runi (S13); nýir lyklar í `save.json` aðrir en `mode` í run-sögu og `settings.record`; spilunarskráin sjálf og `tools/playlog.py` (V27).

**Skorið fyrst innan pakkans.** (1) Skráin við inngrip varðhundsins; (2) „Síðasta seed“; (3) seed-línan á tómu Skammdegi (`hub_features/seed.py`; þá aðeins í spjaldi Kertanna). Ekki skorið: seed-innslátturinn, endurspilun með sama sha1 og rofinn „Skrá spilun“.

### V45 · Umhverfishljóð, ducking og staðsett hljóð

**Bylgja 9 · stærð M · úr: B7 + B8 · þarf á undan: V09, V15, V19, V22, V30, V37**

**Markmið.** Heimurinn hættir að vera þögull milli bardaga (brella er í gangi aðeins 41% leiktímans): hraun bullar, ísinn brestur, dropar falla í Grýluhelli og eldurinn snarkar þegar Sunna stendur við logandi eldstæði. Stóru augnablikin heyrast ofan á tónlistinni, og leikmaður heyrir úr hvaða átt óupplýstur óvinur býr sig til árásar. Þjónar stoðinni um ljósið (eldstæði heyrast, viðvaranir úr myrkri hafa átt) og „aldrei frumgerð“.

**Hvað verður til.**

- **Fimm lykkjur** (ný id í `LOOP_IDS`), skráðar í `solhvorf/content/packs/v45_umhverfi.py` með `reg.sound`; uppskriftir úr B7, flokkur `umhverfi` (−32 dBA ± 2, V07; viðbót ritara: „10 dB undir brellum“ = 10 dB undir flokknum `tid`). Tímar stakra atvika (bubblur, brestir, dropar) koma úr `random.Random(fast seed)` við smíði, svo lykkjan er eins í hverri keyrslu; samskeyti < 5% af toppi.

| id | Hvar | Uppskrift | s | Rás |
|---|---|---|---|---|
| `amb_hraun` | Hraunhellar | low-pass noise 250 Hz + stakar bubblur: sínus 80 → 160 Hz; + high-pass noise 2000 Hz amp 0,15 (viðbót ritara: annars er lykkjan öll undir 300 Hz) | 8,0 | 6 |
| `amb_is` | Íshellar | band-pass noise 400 → 900 Hz með hægum LFO + stakir ísbrestir | 8,0 | 6 |
| `amb_hellir` | Grýluhellir | dropar: sínus 1800 → 1200 Hz, 30 ms, á óreglulegum tímum með bergmáli (`echo` úr V16) | 8,0 | 6 |
| `amb_badstofa` | Baðstofan | snark í eldi: `music_instruments.snark` (sami stofn og `eldur` í `badstofa`, V30) | 8,0 | 6 |
| `amb_eldur` | næsta logandi eldstæði | 2 s snark; styrkur 1,0 við eldstæðið, línulegt í 0 við 120 px (viðbót ritara: B7 gefur aðeins 0 utan 120 px) | 2,0 | 8 |

  `RESERVED_CHANNELS` 8 → 9 (rás 8 = `amb_eldur`, svo það hljómi samtímis lykkju svæðisins á rás 6) og `AUDIO["mixer_channels"]` 24 → 25, svo brellur halda 16 rásum (viðbót ritara). Umhverfið fylgir `sfx_volume` × `master_volume` (viðbót ritara); skipt um lykkju á 1,5 s eftir `floor_entered` og `set_track("badstofa")`; þögn í aðalvalmynd. `RunState` kallar `audio.set_fire_distance(px eða None)` í hverjum ramma (næsta logandi eldstæði).
- **Ducking:** `sting_sigur`, `sting_daudi`, `sting_run`, `sting_haed`, `sting_innsigli`, `sting_afrek`, `player_hurt`, `boss_phase` og `lamp_out` lækka tónlist (rásir 0–5) og umhverfi (6, 8) um 6 dB í lengd hljóðsins + 300 ms, með 50 ms rampi (viðbót ritara). EKKI `sting_boss_*`: þeir leiða inn í Boss-lagið og annars félli `tests/test_audio.py::test_boss_started_fades_in_boss_layer_and_defeat_fades_out` (rás 1 væri hálf við lok innkomu). Rás 7 (hjartsláttur, Skuggabaldur) fer ekki niður. Pása × 0,4 (V15) nær líka til umhverfisins.
- **Glugginn missir fókus:** `pause()`/`resume()` V09 (kallað ef `mute_unfocused`, sjálfgildi `True`, línan er í V19) fá 200 ms fade: allt dofnar á 200 ms áður en `pygame.mixer.pause()` og kemur aftur á 200 ms eftir `unpause()`.
- **Stillingin `mono`** (B10): `reg.save_default(("settings", "mono"), False)` (slóðin er tuple eins og í V03) og lína „Einóma“ (rofi, flipinn „Aðgengi“; flipinn er viðbót ritara) í `config.SETTINGS_ROWS_EXTRA` með `reg.config` (leiðin sem V19 býr til), svo `states/settings.py` breytist ekki.
- **Staðsett hljóð (B8):** `AudioManager.play_at(sound_id, pos)` setur staðsetningu og kallar `self.play(sound_id)`, svo `play(sound_id)` haldi einni breytu (V07) og `_m9_record_play` sjái öll köll. Hlustandi: `RunState` kallar `audio.set_listener(sunna_pos, miðja_myndavélar)` í hverjum ramma. Pan = (x − miðja x) / 320 px, klemmt við ± 0,8; styrkur 1,0 innan 160 px frá Sunnu, línulegt í 0,35 við 480 px; rásin fær `set_volume(v × min(1, 1 − pan), v × min(1, 1 + pan))` (viðbót ritara: línulegt pan-lögmál; mælt í `tools/v3/stereo_test.txt`: (1,0; 0,2) gefur hlutfallið 0,20). Hljóð án `pos` (UI, Sunna sjálf) fá eitt gildi eins og nú. `settings["mono"]` (sjálfgildi `False`, B10) slekkur á pan. `_refresh_volumes` heldur (l, r) hverrar staðsettrar rásar.
- **Hvað fær staðsetningu:** handföng `EVENT_SOUNDS` og V37 nota `play_at` þegar gögn atburðar hafa `pos` (`telegraph`, `enemy_alerted`, `projectile_hit_wall`, `projectile_exploded`, `enemy_spawned`, `brazier_changed`, `boss_attack`); `_apply_feel` notar `play_at` þegar `pos` er gefið og atburðurinn er ekki Sunnu sjálfrar (`enemy_die`, `elite_die`, `melee_hit`, `crit`, `ignite`, `boss_phase`, `boss_die`); `v_skuggabaldur` á rás 7 fær pan eftir stefnu Skuggabaldurs. `Enemy.emit_telegraph` (`entities/enemies/base.py:303–305`) sendir `pos=Vector2(self.pos)` (Boss erfir).
- **Steríó:** `AUDIO["channels"]` 1 → 2; `sounds.build` skilar áfram mono og `AudioManager.load` víxlar sýnum í steríó (mælt 3,2 ms fyrir öll 33); stofnar tónlistar líka. Minni hljóðs alls ≤ 40 MB (viðbót ritara; um tvöfalt nú).

**Skrár.**

<!-- skrar
N solhvorf/content/packs/v45_umhverfi.py
N tests/test_v45_ambience.py
N tests/test_v45_positional.py
B solhvorf/audio/audio.py
B solhvorf/audio/policy.py
B solhvorf/audio/music.py
S solhvorf/config.py :: AUDIO["channels"] 1 -> 2 og AUDIO["mixer_channels"] 24 -> 25
S solhvorf/states/run.py :: audio.set_listener(...) og audio.set_fire_distance(...) í hverjum ramma
S solhvorf/states/run_feel.py :: _apply_feel notar audio.play_at(sound, pos) þegar pos er gefið
S solhvorf/entities/enemies/base.py :: emit_telegraph sendir pos
S tests/test_state_m9.py :: pos í gögnum telegraph í tveimur prófum
T tests/expected_counts.py :: loops 6 -> 11
T tests/expected_counts.py :: loop_ids 6 id -> 11 id
T tests/expected_counts.py :: mixer_channels 24 -> 25
T tests/expected_counts.py :: mixer_format (22050, -16, 1) -> (22050, -16, 2)
T tests/expected_counts.py :: settings_defaults 17 lyklar -> 18 lyklar
-->

- Nýjar: `solhvorf/content/packs/v45_umhverfi.py`, `tests/test_v45_ambience.py`, `tests/test_v45_positional.py`.
- Breyttar (pakkinn á þær í bylgjunni): `solhvorf/audio/audio.py`, `policy.py`, `music.py` (enginn annar pakki bylgju 9 snertir `audio/*`).
- Sameiginlegar (breytingu skilað sem kóðabút): `solhvorf/config.py`, `states/run.py`, `states/run_feel.py`, `entities/enemies/base.py` (V41, V43, V44 og V46 vinna í sömu bylgju; V41 á `states/run.py` og V46 á `states/run_feel.py`), `tests/test_state_m9.py`.

**Próf sem breyta væntu gildi.** `tests/test_audio.py::test_init_sets_mixer_format`: `(22050, -16, 1)` → `(22050, -16, 2)` og `get_num_channels()` 24 → 25. `tests/test_state_m9.py::test_m9_game_audio_flags`: `(22050, -16, 1)` → `(22050, -16, 2)` (bæði prófin lesa lykilinn `mixer_format` úr talnaskránni, V05). `tests/test_save.py::test_default_save_matches_section_25`: `settings_defaults` 17 → 18 lyklar (`mono` `False`; V44 í sömu bylgju fer 16 → 17 með `record`). `::test_m9_telegraph_event_on_draugur_windup` og `::test_m9_telegraph_event_on_boss_telegraph`: gögn atburðarins `{"source_id": …}` → `{"source_id": …, "pos": …}`; prófin bera saman `source_id` eins og áður og fullyrða að `pos` sé staða verunnar (hönnunin breytist: viðvörun hefur átt). Talnaskráin: `LOOP_IDS` 6 → 11, hlaðin 92 → 97. Standast óbreytt: `test_audio.py::test_sfx_channel_volume` og `test_m9_settings_master_slider_changes_volume_now` (`play` án `pos`), `::test_every_sound_valid` og `::test_sound_lengths_in_samples` (mono úr `build`; aðeins gömlu lykkjurnar fjórar), `::test_set_music_and_crossfade`, `test_m9_m_key_mutes` (rás 0 > 0,1 þótt `sting_run` dúkki hana).

**Viðmið.**

- `tests/test_v45_positional.py`: `(l, r)` fyrir fjórar stöður (vinstri brún, hægri brún, miðja, 480 px frá Sunnu) innan ± 0,02; `mono` gefur l == r; `play` án `pos` gefur `get_volume()` = sfx × master; `play_at` fer gegnum `play` (skráð af `_m9_record_play`); telegraph óupplýstrar veru vinstra megin í alvöru herbergi gefur l > r.
- `tests/test_v45_ambience.py`: `floor_entered` 1/2/3 → rás 6 spilar `amb_hraun`/`amb_is`/`amb_hellir`; baðstofa → `amb_badstofa`; logandi eldstæði í 30 px → rás 8 > 0, í 130 px → 0; ducking: `player_hurt` lækkar rás 0 og 6 um 6 ± 0,5 dB í 0,26 + 0,3 s og þær ná fyrra gildi á 100 ms eftir það; `sting_boss_natttroll` dúkkar ekkert; pása × 0,4 á rás 6; fókusmissir með `mute_unfocused` → allt á 0 eftir 200 ms; lykkjurnar fimm: samskeyti < 5%, `analysis.checks` tómt; minni ≤ 40 MB.
- `--smoke 30000 --smoke-report --invariants` skilar 0 með steríó-mixer; endurtakanleiki og 20000 skrefa þekjuprófið standast; `python main.py --audio-dump build/audio/v45` „í lagi“ á öllum 97.
- Þarf mannlega prófun: `build/audio/v45/amb_*.wav` (fjórar 8 s og ein 2 s, um 1 mínúta) á fartölvuhátölurum; svo ein hæð með heyrnartólum, 5 mínútur: heyrist úr hvaða átt óvinur í myrkri býr sig til árásar, dúkkar tónlistin þegar Sunna meiðist, er umhverfið of hátt.

**Ekki hluti af pakkanum.** Línan `mute_unfocused` (V19); ný brelluhljóð; tónlist (V15, V30); bergmál eftir lögun herbergis.

**Skorið fyrst innan pakkans.** `amb_eldur` (og þá helst rás 8 laus og `mixer_channels` 24); fade við fókusmissi (pásan úr V09 dugar); pan á `v_skuggabaldur`. Aldrei skorið: lykkjur svæðanna þriggja, ducking undir `player_hurt` og `lamp_out`, og pan á `telegraph`.

### V46 · Game feel II og minna svart

**Bylgja 9 · stærð M · úr: A8 + A7 · þarf á undan: V03, V04, V05, V13, V14**

**Markmið.** Högg lesast betur: tölur í pixel-letri sem spretta, leggjast saman á sömu veru og sýna regluna „helmingur í myrkri“ (grá tala með tungli); síðasta dráp herbergis fær augnablik. Myrkrið verður staður en ekki tóm: bergáferð þar sem ekkert hefur sést, baðstofan er ekki eyja í svörtu, og myndavélin dreifir svarta svæðinu jafnt. Þjónar „skilja án leiðbeininga“ og „aldrei frumgerð“.

**Hvað verður til.**

1. **Damage-tölur** (`render/fx.py:365–490`, `DamageNumbers`): letur `assets.pixel_font("stort", 2)`, crit `("stort", 4)` (A8: crit ×3; V13 leyfir aðeins jafna margfaldara). `DMG_NUM` (`config.py:689–690`) óbreytt; `size` og `crit_size` standa sem eigindi tölunnar. Spretta: fyrstu 80 ms einum margfaldara stærri (×4, crit ×6), svo ×2 (crit ×4) (A8: 1,4× → 1,0×, sem er ekki á 2 px neti). Talan hliðrast 4 px frá höggstefnu. Högg á veru utan ljóss (`target.lit is False`): talan í `PALETTE["g"]` (#8B90A3) með tunglmerki `dmg_moon` (grid 5 × 5) vinstra megin. `spawn(amount, pos, crit=False, key=None, dark=False, direction=None)`: með `key` (veran) og tölu með sama `key` yngri en 250 ms bætist upphæðin við, crit ef annað hvort er crit og líftíminn byrjar aftur; án `key` engin samlagning. Ris 20 px á 600 ms og pool 40 óbreytt. `states/run_feel.py` `_on_damage_dealt`: `spawn(amount, pos, crit, key=target, dark=…, direction=…)`.
2. **`PARTICLES` 14 → 22.** Gildin skráð með `reg.config("PARTICLES", {…})` í `solhvorf/content/packs/v46_feel.py`; forskriftirnar í `PRESETS` (`render/particles.py:35–50`, nýr merktur kafli); kveikjur í `addons/vfx.py` (hlustendur). Tölur og kveikjur: viðbót ritara (nöfnin úr A8). Rautt er ekki notað.

| Lykill | count | speed | life_ms | size | `PRESETS` | Kveikja |
|---|---|---|---|---|---|---|
| `dust_step` | 4 | (10, 40) | (250, 450) | 2 | spread 140, direction (0, −1), drag 4.0, litur gólfs biome | þungt skref (Nátttröll, Grýla, Haugbúi, Hurðaskellir, Leppalúði, Þorgeirsboli); dyr opnast í biome 1 |
| `spark_wall` | 5 | (60, 140) | (120, 260) | 1 | spread 120, `#FFD166`, `#F4EFE2` | `projectile_hit_wall` |
| `snow_puff` | 10 | (20, 70) | (400, 700) | 2 | spread 360, drag 3.0, rise 6, `#F4EFE2`, `#B9BED0` | dyr opnast í biome 2 |
| `ash_puff` | 10 | (15, 60) | (500, 900) | 2 | spread 360, drag 3.0, rise −8, `#555A6E`, `#8B90A3` | dyr opnast í biome 3 |
| `ecto` | `"6/s"` | (4, 12) | (400, 800) | 1 | spread 360, rise −10, `#7FD3E8` | upplýst svífandi vera á ferð (Draugur, Skotta, Sending); aldrei óupplýst |
| `bone_chip` | 6 | (50, 120) | (300, 550) | 1 | spread 360, rise 40, `#F4EFE2`, `#B9BED0` | `enemy_killed`: Draugur, Útburður, Haugbúi |
| `coin_burst` | 6 | (60, 120) | (500, 800) | 2 | spread 90, `home=True` (mark: heimsstaða silfurtáknsins `layout.HUD["silver"]`), `#FFD166` | `pickup_taken` með `kind == "silver"` (count = min(8, amount)) |
| `heal` | 10 | (10, 30) | (500, 800) | 1 | spread 360, rise −24, `#FFF1B8`, `#F4EFE2` | `hp_changed` þegar `hp` hækkar |

   - Dash sendir áfram nákvæmlega `PARTICLES["dash"]["count"]` agnir: engin ný ögn á Dash.
3. **Síðasta dráp herbergis:** `room_cleared` → `run.slow_motion(0.3, 150)` (er til í `run_feel.py`) nema slow motion sé þegar virkt; við hverjar dyr herbergisins rykgusa (`dust_step`/`snow_puff`/`ash_puff` eftir biome, 10 agnir). Gyllta bylgjan helst; hit stop `FEEL` óbreytt (venjulegur óvinur 0).
4. **Lítið lýsi:** við `oil_low` dregst lýsisstikan (`ui/hud.py`) saman um 2 px á hæð í 80 ms og aftur á 80 ms (einn kippur), og lampinn hóstar: `ember` með `count=6` úr lampanum (forskrift sem er til, annar fjöldi).
5. **Bergmassi í óséðu:** ný viðbót `solhvorf/addons/void.py` (`draw_emissive`, ADD á svart): þar sem `LightMap.surface` er nákvæmlega svart eftir `apply` er lagt 64 × 64 mynstur í tveimur litum, `#0B0C12` og lit biome (viðbót ritara: hraun (20, 13, 12), ís (12, 16, 24), hellir (16, 15, 24); hæsta litrás ≤ 24), með parallax 0,5 (hliðrun = myndavél × 0,5) og dekkingu út að jöðrum sýnar í 4 dither-þrepum. Mynstrið búið til einu sinni per hæð úr eigin slembi (`bake_seed`); maskinn með `pygame.mask.from_threshold` í forúthlutaða Surface. `LightMap.apply` óbreytt. Ekkert í prufuherbergi.
6. **Baðstofan:** A7 lagði til ×3 (1008 × 678); það brýtur föstu regluna „heimurinn skalaður ×2“ og yrði ójafnt (4,5 px) í ×1,5 skölun V09, svo í staðinn (frávik frá A7, af þessum tveimur ástæðum): svarta svæðið umhverfis herbergið (`states/hub.py`, `ROOM_PAD` `:64`) fær torfvegg og timburþil út að jöðrum skjás, tveir litir (viðbót ritara: (24, 19, 13) og (18, 14, 10)) með sömu dekkingu og lið 5, teiknað einu sinni í cache. Heimshnit Ömmu, kistu, dyra, eldstæðis og Sunnu óbreytt.
7. **Myndavélin að miðju herbergis** (`addons/camfeel.py:22–29`): þegar Sunna er í herbergi sem er minna en sýnin á ás er mark myndavélarinnar á þeim ás 0,5 × Sunna + 0,5 × miðja herbergis; framsýn (mest 24 px) og bakslag leggjast ofan á eins og nú; í göngum og prufuherbergi fylgir hún Sunnu eins og nú.

**Skrár.**

<!-- skrar
N solhvorf/content/packs/v46_feel.py
N solhvorf/addons/void.py
N solhvorf/scenes/v46_feel.py
N tests/test_v46_feel.py
B solhvorf/render/fx.py
B solhvorf/render/particles.py
B solhvorf/addons/vfx.py
B solhvorf/addons/camfeel.py
B solhvorf/ui/hud.py
B solhvorf/states/hub.py
B solhvorf/states/run_feel.py
T tests/expected_counts.py :: particles 14 -> 22
T tests/expected_counts.py :: addon_names + "nesti" -> + "void"
-->

- Nýjar: `content/packs/v46_feel.py` (8 færslur `PARTICLES`, grid `dmg_moon`), `addons/void.py`, `scenes/v46_feel.py`, `tests/test_v46_feel.py`.
- Breyttar (pakkinn á þær í bylgjunni): `render/fx.py` (`DamageNumbers`; kóðabútur V41, krókar iris, spjalds og rennslis í `PostFX.start_fade`, `fade_out` og `draw`, fer til samsetningar), `render/particles.py`, `addons/vfx.py`, `addons/camfeel.py`, `ui/hud.py` (kippurinn), `states/hub.py` (umgjörðin; kóðabútur V41, `_to_menu` notar `game.slide`, fer til samsetningar), `states/run_feel.py` (`_on_damage_dealt`; kóðabútur V45 í `_apply_feel` fer til samsetningar).
- Sameiginlegar (breytingu skilað sem kóðabút): engar.

**Próf sem breyta væntu gildi.** `tests/test_state_core.py::test_particle_presets_cover_all_14`: `len(PRESETS) == EXPECTED["particles"]`, lykill `particles` 14 → 22 (í `tests/expected_counts.py`, aðallotan); `set(PRESETS) == set(PARTICLES)` stendur. Hvers vegna: átta nýjar forskriftir (hönnunin breytist). `tests/test_p26_perf.py::test_inapplicable_addons_draw_nothing[test_room]`: lykill `addon_names` fær `"void"` (ný viðbót; hún teiknar ekkert í prufuherbergi og fer ekki í aðra lista `NOT_APPLICABLE`). Standa og eru keyrð: `::test_particles_emit_count_and_capacity`, `::test_run_flare_feel_and_dash_particles` (Dash), `::test_damage_number_crit_and_pool` (41 tala á (0, 0) án `key`: 40, `created == 40`), `::test_damage_number_rises_20_and_dies_after_600`, `::test_damage_number_draw_changes_pixels_over_enemy`, `::test_player_hit_makes_no_number`; `tests/test_p07_atmosphere.py::test_unseen_tiles_stay_black_and_no_glow_outside_visible` (bergáferðin er eigin viðbót, ekki í prófinu; A7 gerði ráð fyrir „hæsta litrás ≤ 24“ sem þarf þá ekki); `tests/test_p05_hub.py` (öll); `tests/test_p09_camera.py` (öll, líka `::test_run_without_mouse_aim_on_player_camera_unchanged` í prufuherbergi og `::test_mouse_aim_hits_point_under_cursor_and_is_stable`).

**Viðmið.**

- `tests/test_v46_feel.py`: `test_dark_hit_gray_with_moon` · `test_hits_on_same_target_merge_within_250_ms` (og ekki eftir 250 ms; ekki án `key`) · `test_number_pop_then_settle_on_2px_grid` · `test_22_presets_and_triggers` (hver nýju átta verður til við kveikju sína á ALVÖRU hæð) · `test_ecto_never_from_unlit_creature` · `test_dash_still_exact_count` · `test_last_kill_slowmo_150_ms_and_door_dust` · `test_low_oil_bar_twitch_once` · `test_void_only_where_lightmap_black` (pixlar þar sem lightmap > 0 eru eins með og án `void`) · `test_void_max_channel_24_and_parallax` · `test_black_share_fight_b1` (hlutfall alsvartra pixla í `fight_b1` fer úr um 72% í ≤ 35%; viðbót ritara) · `test_hub_surround_and_positions_unchanged` · `test_camera_pulls_to_room_center` (mark á miðju herbergis ± framsýn; mús hittir enn punktinn undir bendlinum) · `test_no_new_surfaces_steady_state` (tölur, bergmassi, umgjörð).
- `--smoke 30000 --smoke-report --invariants`, `--smoke 30000 --fresh`, og prófin `tests/test_state_m6.py::test_m6_smoke_6000_steps_covers_fights_and_is_deterministic` og `tests/test_state_m7.py::test_m7_5_smoke_20000_covers_all_bosses_victory_and_death` keyrð af `coder`: slow motion og myndavélin breyta tímalínu slembibotsins (endurtakanleg, en þekjan þarf að halda). Benchmark: +≤ 0,2 ms.
- Senur fyrir og eftir: `hit_strip`, `crit_strip`, `kill_strip`, `loot_strip`, `lowoil_b1`, `lamp_low_strip`, `fight_b1`, `fight_b2`, `fight_b3`, `start_b1`, `corridor_b1`, `chest_room`, `hub`, `hub_full`, `camera_look_strip`; nýjar `v46_numbers_strip`, `v46_last_kill_strip`, `v46_void_b1`, `v46_void_b2`, `v46_void_b3`, `v46_hub_surround`.
- Þarf mannlega prófun: hvort 150 ms hægagangur finnst sem augnablik eða hik; hvort parallax bergmassans truflar.

**Ekki hluti af pakkanum.** Baðstofan ×3 (sjá lið 6); breyting á hit stop gildum, `DMG_NUM` eða ljósrökfræði; ný hljóð; að endursmíða áhrif `vfx` sem eru til með nýju forskriftunum.

**Skorið fyrst innan pakkans.** Myndavélin (liður 7), svo umgjörð baðstofunnar, svo `ecto` og `bone_chip`. Aldrei skorið: tölurnar (liður 1) og bergmassinn (liður 5).

## 6.10 · Bylgja 10 · Útgáfa (`v3`)

### V47 · Jafnvægi nýja efnisins (sweep)

**Bylgja 10 · stærð M · úr: F6 · þarf á undan: V03, V17, V23, V24, V25, V26, V27, V28, V29, V32, V34, V35, V39**

**Markmið.** Nýja efnið (vopnin þrjú, nýju verurnar, Elite-afbrigðin, rúnir og bandrúnir, Krossgötur, Skammdegi, varabossarnir, atburðir, fundir og herbergi) er stillt eftir mældum markgildum áður en notandinn spilar það, svo enginn nýr kostur verði ráðandi né gagnslaus: „nýtt í tíunda runi“ skiptir aðeins máli ef nýja efnið breytir runinu. Tölur sem voru til í v2 breytast ekki (S7).

**Hvað verður til.**

- `solhvorf/sim/overrides.py`: `parse_set("TAFLA.lykill.undirlykill=v1,v2,v3")` → (slóð, gildi); slóðin vísar í dict í `solhvorf.config` eða töflu sem efnisskráin skrifaði í. `apply(spec)`: óþekkt slóð er `KeyError` með slóðinni; gildi af annarri tegund en það sem fyrir er (int, float, listi af sömu lengd) er `TypeError` (viðbót ritara). `origin(slóð) -> "v2" | "v<nn>"`: pakkinn sem skráði gildið.
- Í `solhvorf/content/__init__.py` (S): fremst í `load_all()` er tekið afrit af öllum slóðum í `config` (það sem var til áður en nokkur pakki skráði sig er `"v2"`; annað fær pakkann úr `reg.entries`, V03). `reg.tune(slóð, gildi, ástæða)` breytir gildi sem pakki v3 skráði og kastar `ValueError("S7: tala úr v2 breytist ekki eftir bot")` fyrir slóð með `origin == "v2"` (viðbót ritara). Undirferli fá yfirskriftir í umhverfisbreytunni `SOLHVORF_OVERRIDES` (JSON) áður en nokkuð er flutt inn úr `solhvorf`; `load_all()` beitir þeim tvisvar, fremst (slóðir úr v2, áður en `_RealTargets` flytur inn leikjaeiningar sem afrita gildi við innflutning) og aftast (slóðir sem pakkar skráðu).
- `solhvorf/content/packs/v47_jafnvaegi.py`: EINI staðurinn sem V47 breytir tölum á, ein `reg.tune(...)` lína á tölu með ástæðu (mælikvarði, fyrir, eftir). Hleðst á eftir pökkunum sem hann stillir (stafrófsröð). `git revert` á V47 skilar sjálfgildum pakkanna.
- `tools/balance.py sweep --set SLÓÐ=v1,v2,... [--set …] --skill medal|all --weapons all --seeds 60 --seed-base 7000 [--garments none|all] [--skammdegi N] --jobs J --out build/balance/v3/sweep_<nafn>.jsonl`, alltaf með `--veteran` (V17: eitt lokið run í vistuninni í minni), því efni sem velur á milli kosta (Elite-afbrigði, óvættaval, sniðmát, varabossar, nýir atburðir, Krossgötur) birtist aðeins frá öðru runi:
  - sömu seeds fyrir öll gildi (pöruð hönnun: munur upp á 5 stig sést með um 300 runum á gildi í stað 1300);
  - tafla: hver mælikvarði V27 á hvert gildi, pöruð breyting frá núverandi gildi með 95% bili, og merkt hvaða gildi lenda innan markgilda;
  - slóð með `origin == "v2"` (t.d. `LAMP.drain_per_s`) má mæla, en hún er merkt „aðeins mæling (S7)“ og fer aldrei í tillögu;
  - `--propose` skrifar `build/balance/v3/tillogur_v47.md`: fyrir hverja slóð gildið sem færir flesta mælikvarða inn í markgildi hjá minnst tveimur færnistigum (regla F6) án þess að færa annan út, eða „óbreytt“.
- `--skammdegi N` í `harness.py` og `tools/balance.py`: runið á Skammdegi-stigi N, sömu leið og `--smoke --skammdegi N` í V26.
- Markgildi nýja efnisins (bætast við `TARGETS` í V27; `medal` nema annað sé sagt; viðbót ritara nema þar sem F5 er nefnt):

| Efni (pakki) | Stillt | Markgildi |
|---|---|---|
| Vopnin þrjú (V28) | damage og bil grunnárásar og sérárásar; verð | sigurhlutfall hvers vopns mest 10 stig frá meðaltali vopnanna fjögurra (F5); 15–25 run til að kaupa allt (F5) |
| Nýjar verur (V29) | HP, hraði, vægi í pool (damage helst 1 eða 2) | hver á 2–35% af töpuðu lífi sinnar hæðar; engin dauðaorsök yfir 30% (F5) |
| Elite-afbrigði (V25) | `ELITE_VARIANTS.<id>.hp_mult` og tölur reglunnar (`ELITE["hp_mult"]` er úr v2 og breytist ekki) | líf töpuð í Elite-herbergi 1–2 × meðaltal bardagaherbergja sömu hæðar |
| Rúnir og bandrúnir (V23) | tölur hverrar rúnar | þvinguð rún: +1 til +15 stig í sigurhlutfalli (F5); bandrún +3 til +20 |
| Krossgötur (V24) | stærð gjafar og kvaðar hvers spils | ekkert spil breytir sigurhlutfalli um meira en ±8 stig miðað við að þegja |
| Skammdegi 1–13 (V26) | gildi reglu hvers stigs | sigurhlutfall `godur` með allar flíkur fellur einhalla, 2–8 stig á stig; stig 6 ≥ 20%, stig 13 ≥ 5% |
| Varabossarnir (V34, V35) | HP og tímar mynstra | lengd innan Boss-markgilda hæðarinnar (75–110 / 95–140 / 115–170 s, F5); „fellir“ mest 10 stig frá Bossinum sem hann leysir af |
| Atburðir, fundir (V39) og herbergi (V32) | verð og laun | silfur og lýsi á run innan ±15% frá runum án þeirra |

- Röð og tími (viðbót ritara): fyrst stóra taflan með öllu nýja efninu (öll vopn × 3 færnistig × 100 seeds, um 35 mínútur); svo sweep aðeins á slóðum sem tengjast mælikvarða utan markgilda, eitt stak í senn í röð töflunnar, 5 gildi (núverandi × 0,8 / 0,9 / 1,0 / 1,1 / 1,2, heiltölur námundaðar) × öll vopn × 60 seeds; mest 8 sweep, um 3 klst. vélartíma. Það sem kemst ekki fyrir fer í „Ekki gert“.
- Ákvörðun: botinn leggur til, aðallotan ákveður og skráir í `PROGRESS.md`; tala fer í `v47_jafnvaegi.py` aðeins samkvæmt reglunni í `--propose`. Nýtt efni þarf ekki staðfestingu manneskju (S7, frávik frá F6); tölur úr v2 bíða V49.

**Skrár.**

<!-- skrar
N solhvorf/sim/overrides.py
N solhvorf/content/packs/v47_jafnvaegi.py
N tests/test_v47_overrides.py
B tools/balance.py :: sweep, --propose, --skammdegi og markgildi nýja efnisins
B solhvorf/sim/harness.py :: skammdegi og yfirskriftir í undirferli
S solhvorf/content/__init__.py :: uppruni slóða, reg.tune og yfirskriftir fremst og aftast í load_all
-->

- Nýjar: `solhvorf/sim/overrides.py`, `solhvorf/content/packs/v47_jafnvaegi.py`, `tests/test_v47_overrides.py`.
- Breyttar (pakkinn á þær í bylgjunni): `tools/balance.py`, `solhvorf/sim/harness.py` (V47 á hana í bylgju 10; kóðabútur V49, `practice=SPEC`, fer til samsetningar eftir að allir hafa skilað).
- Sameiginlegar (breytingu skilað sem kóðabút): `solhvorf/content/__init__.py` (um 15 línur; enginn pakki bylgju 10 á hana, svo samsetningin setur hann inn).

**Próf sem breyta væntu gildi.** Engin. Próf pakka V23–V39 á stillanlegum tölum lesa þær úr config-töflu pakkans (`RUNES[...]`, `CROSSROADS[...]`, `ELITE_VARIANTS[...]`, `SKAMMDEGI[...]` o.s.frv.), ekki bókstaf, svo `reg.tune` breytir engu prófi; hver breyting er nefnd í commit-skilaboðum með línunni úr `tillogur_v47.md`. Próf sem festa reglu (damage 1 eða 2, viðvörun ≥ 400 ms, líkur 0–1: `tests/test_p27_balance.py`) og öll próf á tölum úr v2 breytast ekki.

**Viðmið.**

- `tests/test_v47_overrides.py`: `test_override_takes_effect_in_sim` (ein slóð af hverri gerð: HP veru, damage vopns, tala rúnar, gildi Skammdegis; Sim-runið notar yfirskriftina) · `test_unknown_path_is_error` · `test_wrong_type_is_error` · `test_origin_v2_and_v3` (`LAMP.drain_per_s` → `"v2"`, tala skráð af V28 → `"v28"`) · `test_tune_refuses_v2_path` · `test_v2_values_identical_with_and_without_v47_pack` (allar töflur sem voru til í v2.2 eru eins) · `test_same_seeds_for_every_value`.
- `python tools/balance.py sweep --set LAMP.drain_per_s=0.4,0.5,0.6 --skill medal --weapons atgeir --seeds 30`: lýsi við stigann á 1. hæð fellur einhalla með hærri bruna (F6; aðeins mæling).
- Stóra taflan fyrir og eftir í `build/balance/v3/v47_fyrir.md` og `v47_eftir.md`: færri mælikvarðar nýja efnisins utan markgilda, og enginn sem var innan bils fer út.
- Litla taflan (V27) og `python main.py --play --runs-per-weapon 4 --skill godur --weapon all --garments all --min-wins 1` (V17; 28 run með sjö vopnum), bæði nýtt og `--veteran`, standast eftir stillinguna.
- Þarf mannlega prófun: hvort nýja efnið er skemmtilegt, ekki aðeins jafnt (V49).

**Ekki hluti af pakkanum.** Tölur úr v2 (`LAMP`, budget hæða, HP Bossanna þriggja, verð flíka, sex tillögur P27): þær bíða mannlegrar spilunar (V49). Nesti og ullarlitir (V43; mælt í V50). Breytingar á reglum eða hegðun efnis: aðeins tölur.

**Skorið fyrst innan pakkans.** (1) Atburðir, fundir og herbergi; (2) Skammdegi 7–13; (3) Krossgötur. Ekki skorið: vopnin þrjú og varabossarnir (mest áhrif á sigurhlutfall) og S7-reglan í `reg.tune`.

### V48 · Útgáfuumgjörð: útgáfunúmer, „Um leikinn“, leyfi, enskt README

**Bylgja 10 · stærð S · úr: G9 · þarf á undan: V08, V13, V18, V19, V27, V31, V44**

**Markmið.** Leikurinn segir rétt til um sig: aðalvalmyndin sýnir „v3.0.0“ (ekki „v1.0“ eins og í dag, `config.py:11`, sena `menu`), „Um leikinn“ segir hvað leikurinn er, úr hverju hann er gerður og hvar vistunin og villuskýrslurnar eru, og sá sem fær zip-skrána eða opnar repo-ið getur lesið leiðbeiningar á ensku. Þjónar „aldrei frumgerð“. Reglurnar í `CLAUDE.md` sem v3 breytir eru EKKI hér: þær eru í viðauka A og aðallotan setur þær inn áður en bylgja 0 hefst.

**Hvað verður til.**

1. **Útgáfunúmer.** `solhvorf/_version.py` (V31): `"3.0.0b1"` → `"3.0.0"`. Það gildi birtist í aðalvalmynd, „Um leikinn“, villuskýrslum (V18), `--selfcheck` og nafni zip-skrárinnar (V31, V50).
2. **„Um leikinn“** (`solhvorf/states/about.py`, `AboutState`): yfirlag yfir aðalvalmyndinni í sama stíl og Stillingar (dimmt lag, spjald, pixel-letur V13, lokast eins og hin yfirlögin eftir V19). Opnast með F1 (`reg.config("KEYS", {"about": ["f1"]})`) eða smelli á útgáfutextann neðst til vinstri (`states/main_menu.py:628`); hnapparnir fimm og röð þeirra haldast. Við útgáfutextann bætist „[F1] Um leikinn“. Textinn er teiknaður einu sinni í cache við `enter()`; slóðir sem komast ekki fyrir eru styttar frá vinstri með „…“. Strengir í `ABOUT` (`solhvorf/content/packs/v48_um.py`, `reg.strings`), í þessari röð:

| Lykill | Texti |
|---|---|
| `title` | SÓLHVÖRF (`config.TITLE`) |
| `subtitle` | Lengsta nóttin (úr `README.md`; viðbót ritara) |
| `version` | Útgáfa {v} |
| `author` | Höfundur: {name} (`{name}` = `ABOUT["author_name"]`; tómt sjálfgefið og línunni þá sleppt: tillagan í ákvörðun notanda um nafn er ekkert nafn, aðeins „SÓLHVÖRF · 2026“ (`made_year`); nafn fer inn aðeins ef notandinn velur það og það fylgir svarinu) |
| `made_year` | SÓLHVÖRF · 2026 (ákvörðun notanda um nafn) |
| `folklore` | Byggt á íslenskri þjóðtrú (G9, orðrétt) |
| `tech` | Python {py} · pygame-ce {pg} · SDL {sdl} |
| `made` | Öll grafík og öll hljóð eru búin til í kóða (úr `README.md`; viðbót ritara) |
| `licenses` | Leyfi þriðju aðila: THIRD-PARTY-NOTICES.txt |
| `save` / `logs` | Vistun: {path} / Villuskýrslur og spilunarskrá: {path} (`paths.user_dir()`, `paths.log_dir()`; `runs.jsonl` V27 er í `log_dir()`) |
| `replays` | Endurspilanir: {path} (`paths.user_dir()/replays`, V44) |
| `record` | Spilun er skráð á þessari vél og aldrei send. Slökkt í Stillingum: „Skrá spilun“. (viðbót við lagfæringu; V44) |
| `hint` | [Esc] loka (eins og `strings.py:424`) |
| `menu_hint` | [F1] Um leikinn |

3. **Leyfi** (ákvörðun notanda um dreifingu og leyfi: private / itch / opið, þar sem opið = opinbert repo og MIT). Tillagan: engin `LICENSE`; `README.md` segir „All rights reserved“ og vísar á `THIRD-PARTY-NOTICES.txt` (V31), sem fylgir `.exe` í öllum tilvikum. Velji notandinn opið leyfi (t.d. MIT) skrifar aðallotan `LICENSE` (ár 2026, nafn höfundar) og `LegalCopyright` í `tools/build_exe.py` breytist.
4. **README.** `README.md` á ensku: hvað leikurinn er (2–3 setningar), niðurhal (zip úr Release, SmartScreen), takkar, keyrsla úr kóða (`python -m solhvorf`), smíði `.exe`, prófun, leyfi. Íslenski textinn sem er til færist í `README.is.md` og er uppfærður; tenglar á milli efst í báðum. Takkataflan er búin til úr `config.KEYS`: `tools/readme_keys.py --lang en|is` prentar Markdown-töflu (heiti aðgerða í tveimur orðabókum í tólinu) sem stendur milli `<!-- keys -->` og `<!-- /keys -->` í hvorri skrá, svo hún úreldist ekki. Textana skrifar aðallotan; `coder` skrifar tólið og prófið.
5. **`CHANGELOG.md`** (aðallotan): 1.0 = `m9`, 2.0 = `v2`, 2.1, 2.2, 3.0.0 (pakkar V01–V50 í flokkum).

**Skrár.**

<!-- skrar
N solhvorf/states/about.py
N solhvorf/content/packs/v48_um.py
N solhvorf/scenes/v48_um.py
N tools/readme_keys.py
N tests/test_v48_utgafa.py
N README.is.md
N CHANGELOG.md
B solhvorf/_version.py
B solhvorf/states/main_menu.py
B README.md
-->

- Nýjar: `solhvorf/states/about.py`, `solhvorf/content/packs/v48_um.py`, `solhvorf/scenes/v48_um.py` (sena `about`), `tools/readme_keys.py`, `tests/test_v48_utgafa.py`; `README.is.md`, `CHANGELOG.md` (og `LICENSE` ef notandinn velur opið leyfi) skrifar aðallotan.
- Breyttar (pakkinn á þær í bylgjunni): `solhvorf/_version.py`, `solhvorf/states/main_menu.py` (F1, smellur á útgáfutexta, „[F1] Um leikinn“), `README.md` (aðallotan).
- Sameiginlegar (breytingu skilað sem kóðabút): engar.

**Próf sem breyta væntu gildi.** Engin. „Um leikinn“ er ekki sjötti hnappurinn, svo prófin sem festa fimm hnappa aðalvalmyndar í fastri röð standa (`tests/test_state_stack.py::test_main_menu_s_skips_disabled_and_enter_quits` og samsvarandi eftir skiptingu V05). Senan `menu` breytist (útgáfa og „[F1] Um leikinn“); `--smoke` snertir ekki aðalvalmyndina og botinn ýtir aldrei á F1 (`smoke.py` notar fasta lista aðgerða).

**Viðmið.**

- `tests/test_v48_utgafa.py`: `test_version_is_3_0_0` (`solhvorf.__version__ == "3.0.0" == config.VERSION`); `test_f1_opens_about_and_esc_closes` (F1 → `AboutState` efst; Esc → aðalvalmyndin efst, fimm hnappar í sömu röð); `test_click_version_text_opens_about`; `test_about_lines` (útgáfa, „Byggt á íslenskri þjóðtrú“, „SÓLHVÖRF · 2026“, línan um skráningu spilunar, mappa endurspilana, útgáfur Python, pygame-ce og SDL, `paths.user_dir()` og `paths.log_dir()`, „THIRD-PARTY-NOTICES.txt“; engin höfundarlína þegar nafnið er tómt); `test_about_no_new_surfaces_steady` (60 rammar eftir fyrsta, engin ný `Surface`, eins og `tests/test_p26_perf.py`); `test_readme_keys_match_config` (taflan í `README.md` og `README.is.md` er nákvæmlega úttak tólsins; hver aðgerð í `KEYS` á heiti á báðum málum).
- Sena `about` (ný); senan `menu` sýnir „v3.0.0 · [F1] Um leikinn“.
- Þarf mannlega prófun: yfirlestur enska README og „Um leikinn“; nafn höfundar.

**Ekki hluti af pakkanum.** Reglur `CLAUDE.md` og `.claude/agents/coder.md` fyrir v3 (viðauki A, aðallotan á undan bylgju 0). Enska í leiknum (í „Viljandi EKKI með“, 10. kafli: segðu til ef þú vilt hana; þá bætist pakki við). Að gera repo-ið opinbert eða birta á itch.io (ákvörðun notanda um dreifingu og leyfi; aðallotan framkvæmir svarið, ekki `coder`). Lokasmíð, Release og tag `v3` (V50).

**Skorið fyrst innan pakkans.** Smellur á útgáfutextann (F1 stendur), `README.is.md` sem sér skrá (íslenskan má standa neðst í `README.md`), `CHANGELOG.md`. Aldrei skorið: rétt útgáfunúmer og enskt README.

### V49 · Mannleg prófun: `PLAYTEST.md`, `--practice`

**Bylgja 10 · stærð S · úr: F9 · þarf á undan: V04, V08, V17, V18, V21, V27, V31, V44**

**Markmið.** Ein klukkustund af mældri mannlegri spilun gerir allar bot-tölurnar marktækar. Notandinn fær skjal sem segir nákvæmlega hvað hann á að spila og hverju hann svarar, og rofa sem setur hann beint í hvern Boss-bardaga eða í fyrsta run nýs leikmanns án þess að snerta vistunina hans. Svörin og skrárnar stilla færnistig botsins og ráða tölunum sem bíða (S7).

**Hvað verður til.**

- `--practice SPEC` í `solhvorf/practice.py`; `solhvorf/__main__.py` (V31) fær `if "--practice" in argv: return solhvorf.practice.main(argv)`; virkar eins með `SOLHVORF.exe --practice …`. SPEC er `lykill=gildi` aðskilið með kommum:
  - `boss=<id>` (F9): hver Boss í `BOSS_CLASSES` (`natttroll`, `jolakottur`, `gryla` og varabossarnir); run á hæð Bossins, fyrri Bossar taldir sigraðir, Sunna í salinn eftir F10-leiðinni (`RunState._debug_boss`, `solhvorf/states/run.py:1515`) með fullt líf og lýsi; innkoman spiluð;
  - `floor=1|2|3`, `weapon=<id>` (keypt eða ekki), `runes=N` (N rúnir dregnar eftir seed við upphaf; sjálfgefið 0), `seed=<n>` (viðbót ritara: allir fjórir);
  - `fresh` (viðbót ritara): ný vistun í minni (`default_save()`, hlið V21 á) og aðalvalmyndin: fyrsta run nýs leikmanns;
  - óþekktur lykill eða gildi: skilaboð og skilakóði 2.
- **Aðeins utan vistunar:** vistunin er lesin (flíkur, vopn, stillingar), svo er `game.saves = SaveManager(None)` eins og `--benchmark` gerir (`solhvorf/game.py:249`): ekkert er skrifað í vistun, tölfræði né afrek. Upptaka (V44) og `runs.jsonl` (V27) eru á, með `mode: "practice"`.
- **Endurtekning:** í æfingu byrjar `Game.start_run()` sömu æfingu aftur (Game over → „Aftur út í nóttina“ eða R; pásan → „Hætta í runi“ → dyrnar). Falli Bossinn opnast sigurskjárinn í stað stigans (`_finish_boss_fight`, `run.py:1108–1127`, sem V04 færði í `solhvorf/states/run_boss.py`). Lína efst á skjánum, orðrétt: „Æfing · ekkert vistast“ (viðbót ritara), í `solhvorf/content/packs/v49_practice.py`.
- `Game.play(max_frames=None, after_boot=None)` (lykkja leikmannsins úr V18): eftir `BootState` er kallað á `after_boot(game)` í stað aðalvalmyndar, svo æfing fái villuskrá og björgun V18.
- `--play N --practice SPEC` (viðbót ritara): heiðarlegi botinn (V17) í sömu uppsetningu, `Sim(..., practice=SPEC)`, svo æfingaleiðin sé prófuð án manneskju.
- **`PLAYTEST.md`** í rótinni (aðallotan skrifar, ekki `coder`): 60 mínútur í fimm lotum (áætlunin gerir ráð fyrir 60 mínútum eftir bylgju 10; F9 nefndi 45), hver með 3–5 spurningum sem svarað er með tölu eða já/nei:
  1. **Fyrsta run án leiðbeininga** (20 mín., `--practice fresh`), hugsað upphátt: eftir hve margar mínútur skildirðu hvað lýsið gerir? Skildirðu að Skuggabaldur verður ekki veginn? Hvað drap þig? Vildirðu strax annað run (1–5)?
  2. **Vopnin** (15 mín., `--practice floor=1,weapon=<id>`, um 2 mínútur á vopn): þyngd höggs 1–5 á vopn; er eitthvert gagnslaust?
  3. **Bossarnir** (15 mín., `--practice boss=<id>`, hver þrisvar): dóstu af eigin mistökum (já/nei á hvern dauða)? Lengd bardagans: of stutt, hæfileg eða of löng? Sjást augu Jólakattarins (1–5)? Sjást rauðar viðvaranir í Myrkri Grýlu (1–5)?
  4. **Hljóð** (5 mín.): styrkur tónlistar (1–5); þreytir eitthvað; heyrist högg betur en sveifla?
  5. **Vél og gluggi** (5 mín.): FPS með F3 í hörðum bardaga (tala); virkar F11 í bardaga, ræsing í fullscreen og pása við Alt+Tab; er myndin skörp (já/nei)?
  - Skrár til að senda: útfyllt `PLAYTEST.md`, `runs.jsonl` og mappan `replays/`, með fullum slóðum (t.d. `%APPDATA%\Solhvorf\logs\runs.jsonl`).
  - Hvað verður um svörin: aðallotan keyrir `tools/playlog.py compare` (V27), stillir `SKILLS` í `solhvorf/sim/bot.py` að þeim og ákveður tölurnar sem bíða (`LAMP["drain_per_s"]` 0,4 eða 0,45–0,6, lengd Boss-bardaga, 220 HP Þorgeirsbola, 55% og 3 s í væli Útburðar, sex tillögur P27), og skráir í `PROGRESS.md`. Engin tala úr v2 breytist fyrr en minnst fimm mannleg run eru í skránni (áhætta í 4. kafla úttektar f).
  - Orðréttan texta spurninganna skrifar aðallotan; hér eru uppbyggingin og dæmin.

**Skrár.**

<!-- skrar
N PLAYTEST.md
N solhvorf/practice.py
N solhvorf/content/packs/v49_practice.py
N tests/test_v49_practice.py
S solhvorf/sim/harness.py :: practice=SPEC í Sim (V47 á skrána í bylgju 10)
B solhvorf/sim/play.py :: --practice með --play
S solhvorf/__main__.py :: --practice vísar á solhvorf.practice.main
S solhvorf/game.py :: Game.play(after_boot) og start_run endurtekur æfingu
S solhvorf/states/run_boss.py :: sigurskjár í stað stiga þegar Boss fellur í æfingu
-->

- Nýjar: `PLAYTEST.md` (aðallotan), `solhvorf/practice.py`, `solhvorf/content/packs/v49_practice.py`, `tests/test_v49_practice.py`.
- Breyttar (pakkinn á þær í bylgjunni): `solhvorf/sim/play.py`.
- Sameiginlegar (breytingu skilað sem kóðabút): `solhvorf/sim/harness.py` (`practice=SPEC` í `Sim`; V47 á skrána í bylgju 10; búturinn fer til samsetningar), `solhvorf/__main__.py` (1 lína), `solhvorf/game.py` (um 6 línur), `solhvorf/states/run_boss.py` (2 línur).

**Próf sem breyta væntu gildi.** Engin.

**Viðmið.**

- `tests/test_v49_practice.py`: `test_parse_spec_and_errors` · `test_boss_practice_starts_fight_in_real_hall` (hver Boss: eftir innkomu er `ctx.boss_fight` satt, rétti Bossinn, Sunna í salnum með fullt líf) · `test_nothing_written_to_save` (vistun í `tmp_path`: sama sha1 skrárinnar fyrir og eftir æfingu með dauða og sigri) · `test_death_restarts_same_practice` · `test_boss_defeat_opens_victory_not_stairs` · `test_fresh_is_default_save_with_gating` · `test_practice_marked_in_runs_jsonl`.
- `python main.py --play 3 --practice boss=jolakottur --skill godur --garments all` skilar 0 og Jólakötturinn fellur í minnst einu runi af þremur.
- `PLAYTEST.md` er til með fimm lotum, 3–5 spurningum í hverri og fullum slóðum skránna. Agentar keyra `--practice` aðeins með `--play` (annars opnast gluggi).
- Þarf mannlega prófun: allt skjalið; það er tilgangur pakkans.

**Ekki hluti af pakkanum.** Kennsluhæð (E9, S14); breytingar á tölum (þær koma EFTIR prófunina, samkvæmt S7); stigalisti; sending skráa.

**Skorið fyrst innan pakkans.** (1) `--play --practice`; (2) `runes=N` og `seed=`; (3) `floor=` (lota 2 notar þá venjulegt run). Ekki skorið: `PLAYTEST.md`, `boss=` og `fresh`.

### V50 · Lokayfirferð og útgáfa

**Bylgja 10 · stærð M · úr: (nýtt: það sem hliðin, botinn og fuzz fundu; afkastaatriði úr úttekt g; lokasmíð `.exe`) · þarf á undan: V02, V06, V17, V27, V31, V44**

**Markmið.** Útgáfa 3.0.0 fer út án þekktrar villu sem leikmaður getur lent í: allt sem hliðin, invariants, fuzz og botinn fundu og er enn opið er lagað eða skráð með ástæðu, síðustu hiktopparnir úr úttekt g eru farnir, minnið er mælt eftir langa setu, og `SOLHVORF-3.0.0-win64.zip` er smíðuð með tóli V31 og hefur staðist hlið sitt. Þjónar „aldrei frumgerð út af villum“ og lokar áætluninni.

**Hvað verður til.** Gátlisti í tveimur hlutum. **Hluti A** er verk `coder` og keyrir samhliða V47, V48 og V49. **Hluti B** keyrir aðallotan eftir að bylgja 10 er komin saman; hann er lokahlið v3 og byggir á niðurstöðum V47 (tölurnar í `v47_jafnvaegi.py` og stóra taflan `build/balance/v3/v47_eftir.md`), sem er í sömu bylgju og því ekki „á undan“. Hver liður hefur mælanlegt viðmið; liður sem stenst ekki eftir eina leiðréttingarumferð fer í „Ekki gert“ í lokaskýrslunni með tölunni sem mældist.

| # | Hluti A: lagfæringar (`coder`) | Viðmið |
|---|---|---|
| A1 | Opnir listar: „Opið“ í kafla v3 í `PROGRESS.md`; viðvaranir invariants og umsáturs („ónotað mynstur“, V06) í síðustu þremur hliðum; fuzz-seeds sem féllu; reitir `--play`-fylkisins sem kláruðust ekki (V17, V27); villur í spilunarskrá notanda (V27) og endurspilunum hans (V44); athugasemdir notanda um tónlist sem bárust eftir að V30 var smíðaður | Mest 12 atriði, hvert með prófi sem fellur á undan lagfæringunni; afgangurinn fer í „Ekki gert“ með ástæðu. Aðallotan raðar listanum og skrifar hann orðrétt í verklýsinguna |
| A2 | `addons/boss_frame.py:654 _draw_gray`: grátónun alls 1280 × 720 skjásins í hverjum ramma Boss-innkomu og fasaskipta, 5,7 ms per ramma í 276 römmum (mælt undir álagi, `tools/v3/smoke_prof_stats.txt`) | Mest 0,4 × tími gömlu leiðarinnar, sem prófið geymir sjálft (afrit af `_draw_gray` úr `v2.2` í prófunarskránni), mælt í sama prófi (hlutfall, svo álag á vélinni skekki ekki). Leið (viðbót ritara): grátónun og blöndun á 640 × 360 (heimurinn er ×2 með nearest, svo heimspixlar verða nákvæmlega eins), svo skalað upp og blittað án alfa |
| A3 | Hik við hæðaskipti: rammar 160 og 131 ms (`RunState.load_floor` + `bake_floor`, `tools/v3/frametimes.txt`), auk `gc.collect()` sem V02 bætti þar við | Lengsti rammi í `--smoke 9000` ≤ 100 ms og enginn rammi > 33 ms utan fade (mælt með `tools/v3/frametimes.py`). Leið: hleðsla, bake og `gc.collect()` hver í sínum ramma undir fade. `FloorGenerator` og slembiröð hans óbreytt (`test_generator.py` festir) |
| A4 | Inn í baðstofu og á sigurskjá: 31–38 ms rammar (smíði cache) | ≤ 25 ms; cache smíðað í `BootState` eða yfir fade-ramma; ræsing að aðalvalmynd helst undir 3 s |
| A5 | Cache-þök: einingacache 25–47 MB í v2.2 (`states/game_over._GO_CACHE` 9 MB, `states/victory._SHARED` 9 MB, `states/main_menu._LAYERS` 7 MB, `addons/show_gryla._CACHE` 5 MB; `tools/v3/memgrowth3.txt`) og það sem v3 bætti við (letur V13, tónlist V15 og V30, rammar V33 og V42) | Hvert nýtt cache hefur þak sem próf festir, eins og `tests/test_p26_perf.py` gerir nú; samtala einingacache eftir að allir skjáir og allir Bossar hafa sést ≤ 60 MB (viðbót ritara) |
| A6 | Textar til yfirlestrar (ákvörðun notanda um texta): `tools/export_texts.py` skrifar alla strengi sem leikmaður sér (töflurnar í `strings` eftir `content.load_all()`), flokkaða eftir töflu og lykli, í `build/release/textar.md` | Hver tafla og hver lykill kemur fram einu sinni; prófið ber fjöldann saman við töflurnar |

| # | Hluti B: lokahlið (aðallotan) | Viðmið |
|---|---|---|
| B1 | Hliðið í heild (allir liðir hliðsins í 5. kafla) | Öll próf græn (`tools/run_tests.py`); `--smoke 1800`; `--smoke 30000 --smoke-report --invariants`; fuzz 20 seeds og umsátur allra Bossa; `--play`-fylkið; `--smoke 30000 --fresh`: allt skilar 0. Benchmark ≤ 16,6 ms, talan skráð. Senur bornar saman við `v3-b9` |
| B2 | Minni | `tools/v3/memgrowth.py 45000 3000` (V02) < 250 MB í lokin (v2.2: 803 MB); mest 1 lifandi `RunState` eftir `gc.collect()`; eftir `--play`-fylkið með öllum vopnum < 300 MB (viðbót ritara) |
| B3 | Lokasmíð með tóli V31 | `python tools/build_exe.py` skilar 0 (þar með `--selfcheck` og `--smoke 1800` á `.exe`); `SOLHVORF.exe --smoke 30000 --smoke-report --invariants --report …` skilar 0 og sömu skýrslu og úr kóða; `dist/SOLHVORF-3.0.0-win64.zip` til; stærð og sha256 í `PROGRESS.md` |
| B4 | Útgáfunúmerið | „3.0.0“ í senu `menu`, senu `about` (V48), `--selfcheck`, nafni zip-skrárinnar og villuskýrslu `tests/test_v18_villur.py` |
| B5 | Vistun | `tests/test_v08_vistun.py` grænt á afriti í `tmp_path` (v1 → v2 heldur allri framvindu); hliðið snertir hvorki `save/save.json` né les lýsigögn hennar (`os.stat` er EKKI kallað á `save/`), og `git status --porcelain -- save/` er tómt |
| B6 | Hönnunarskjal kennarans | `SOLHVORF-honnunarskjal.pdf` í rótinni er skjalið sem var skilað og helst óbreytt í v3. `tools/build_teacher_doc.py` smíðar v3-útgáfu í `build/teacher_doc/SOLHVORF-honnunarskjal-v3.pdf` og skilar 0; texti í `tools/teacher_doc/texti.md` lagaður þar sem efni flæðir yfir síðu. Hönnunarskjalið er ekki liður í hliðum bylgnanna |
| B7 | Skjöl | „Viðauki: v3“ í `DESIGN.md` (allt sem bættist við, með tölum); lokaskýrsla v3 efst í `PROGRESS.md` (hvað batnaði, hvað bættist við, hvað var ekki gert, hvað notandinn prófar); `README.md`, `README.is.md`, `CHANGELOG.md` (V48) og `PLAYTEST.md` (V49) vísa á sömu útgáfu |
| B8 | Mannleg prófun | „Þarf mannlega prófun“ úr öllum 50 pökkum sameinað í `PLAYTEST.md` (V49); `build/release/textar.md` (A6) afhent til yfirlestrar |
| B9 | Git og dreifing | Hver pakki sitt commit, `git tag v3`, push án force; GitHub Release `v3` í private repo með zip-skránni og kafla `CHANGELOG.md` sem lýsingu (`gh release create`), ef ákvörðun notanda um dreifingu og leyfi leyfir Release; `dist/` og `.venv-build/` ekki í git; sýnileiki repo óbreyttur |

**Skrár.**

<!-- skrar
B solhvorf/addons/boss_frame.py
N tools/export_texts.py
N tests/test_v50_lokayfirferd.py
-->

- Nýjar: `tools/export_texts.py`, `tests/test_v50_lokayfirferd.py`.
- Breyttar (pakkinn á þær í bylgjunni): `solhvorf/addons/boss_frame.py` (A2). Aðrar skrár ráðast af því sem A1, A3, A4 og A5 finna (líklega `states/run.py`, `states/boot.py`, `states/hub.py`, `states/victory.py`); aðallotan úthlutar þeim í verklýsingunni og aðeins skrám sem V47, V48 og V49 eiga ekki í bylgju 10.
- Sameiginlegar (breytingu skilað sem kóðabút): ráðast af A1; skjölin í hluta B skrifar aðallotan sjálf.

**Próf sem breyta væntu gildi.** Engin fyrirfram. Lagfæring í A1 sem breytir hegðun sem próf festir fylgir reglunni í 7. kafla (EFNINU breytt, ekki prófinu; talnaskráin aðeins af aðallotunni).

**Viðmið.**

- `tests/test_v50_lokayfirferd.py`: `test_draw_gray_cost` (hlutfallið í A2); `test_draw_gray_world_pixels_exact` (á fleti úr 2 × 2 kubbum gefur nýja leiðin nákvæmlega sömu pixla og afritið af þeirri gömlu, líka á svæðunum sem halda lit um Boss og Sunnu); `test_floor_change_split_frames` (`load_floor`, `bake_floor` og `gc.collect` kölluð í sitt hvorum rammanum; sama seed gefur sömu hæð og áður); `test_export_texts_covers_tables`; próf hvers þaks í A5.
- Allir liðir B1–B9 skráðir í `PROGRESS.md` með tölunum sem mældust.
- Þarf mannlega prófun: `PLAYTEST.md` í heild á fartölvu notanda; `.exe` á vél án Python; yfirlestur `build/release/textar.md`.

**Ekki hluti af pakkanum.** Nýtt efni eða nýir eiginleikar. Tölur úr v2 breytast ekki (S7) nema spilunarskrá notanda (V27) eða `PLAYTEST.md` sýni mælda ástæðu. Undirritun `.exe`, opnun repo, aðrar dreifileiðir (ákvarðanir notanda).

**Skorið fyrst innan pakkans.** A4, A5, A6 (textalistann má taka saman í höndunum), svo A3 (hikið er falið í fade). Aldrei skorið: A1, B1, B2, B3, B5 og B9.

## 7. Próf sem festa fjölda

Í áfanga 2 komust ný vopn, rúnir, Bossar, hljóð og afrek ekki inn, því próf festa tölurnar og vistunarsniðið. Í v3 breytast sumar þeirra. Reglan:

- **Leyft:** að breyta væntu gildi prófs sem festir FJÖLDA eða SNIÐ af því að hönnunin breyttist (t.d. vopn 4 → 7 þegar þrjú vopn bætast við). Breytingin er gerð í `tests/expected_counts.py` af aðallotunni, í eigin commiti per pakka („V<nn>: talnaskrá“, beint á eftir commiti pakkans), og commit-skilaboðin nefna pakkann og ástæðuna. Sé pakkinn tekinn til baka fer talnaskrár-commit hans sömu leið í sama skrefi.
- **Leyft líka:** að breyta væntu gildi prófs sem festir HEGÐUN, þegar pakki breytir þeirri hegðun berum orðum og nefnir prófið, gamla og nýja gildið og ástæðuna undir „Próf sem breyta væntu gildi“ (t.d. tónlist í valmynd og baðstofu í V15, Bil staðfestir ekki lengur á lokaskjám í V40). Breytingin er gerð í prófinu sjálfu, í commiti pakkans.
- **Ekki leyft:** að eyða prófi, gera nákvæman samanburð að „að minnsta kosti“, sleppa prófi (`skip`, `xfail`) eða breyta prófi svo það hætti að fullyrða það sem það fullyrti, til að koma breytingu í gegn. Rekist nýtt efni á próf sem festir hegðun sem pakkinn nefnir ekki, er EFNINU breytt.
- **Vistunarsniðið** fer í `version` 2 einu sinni (V08), með sjálfvirkri uppfærslu eldri skráa og afriti af upprunalegu skránni. Próf sem festa `version == 1` fá gildið 2; prófið á uppfærslu 0 → 1 stendur óbreytt og nýtt próf bætist við fyrir 1 → 2.

Eftir V05 (bylgja 1) er `tests/test_state_stack.py` skipt eftir forskeytum prófanna: `test_m6_` í `test_state_m6.py`, `test_m7_` í `test_state_m7.py`, `test_m8_` í `test_state_m8.py`, `test_m9`, `test_m92_` og `test_m93_` í `test_state_m9.py`, önnur í `test_state_core.py`. Þar sem áætlunin skrifar `test_state_stack.py::X` er átt við prófið X í nýju skránni sinni.

### 7.1 Talnaskráin

V05 býr til `tests/expected_counts.py` í bylgju 1 með núverandi gildum, og prófin sem eru talin upp hér lesa þaðan í stað þess að hafa töluna í sér. Það er eina breytingin á þeim prófum í bylgju 1, og hún breytir engu sem þau fullyrða: sama tala, sami nákvæmi samanburður. Eftir það breytist hver tala aðeins í línunni sinni í talnaskránni.

Lyklarnir sem breytast, í þeirri röð sem þeir breytast. Hvaða próf lesa hvern lykil er talið upp í V05; hver pakki nefnir prófin sem hann snertir.

| Lykill | Gildi nú | Eftir v3 | Pakki (bylgja) | Hvers vegna |
|---|---|---|---|---|
| `mixer_channels` | 16 | 24, svo 25 | V07 (1), V45 (9) | Fráteknar rásir fyrir Boss-lag, drón og tónlist; ein rás fyrir eld í umhverfishljóði |
| `save_version` | 1 | 2 | V08 (2) | Eina útgáfuhækkun vistunar; sjálfvirk uppfærsla og afrit |
| `achievements`, `achievement_ids` | 16 | 31, 33, 34 | V21 (4), V26 (5), V38 (8) | Afrek opna efni (S4). Hvert afrek er skráð af pakkanum sem smíðar kerfið sem það les: V21 skráir 15, V26 afrek Skammdegis (`skammdegi3`, `threttandinn`) og V38 afrek Sagnakversins (`codex_full`) |
| `settings_defaults` | 9 lyklar | 16, 17, 18 | V19 (4), V44 (9), V45 (9) | Nýjar stillingar (ábendingar, skjáleiftur, skýrari viðvaranir, sjálfvirk pása o.fl.); „Skrá spilun“ í V44; `mono` í V45. Raðirnar níu í fyrsta flipa (`settings`) haldast |
| `sounds`, `sound_ids` | 29 | 56, 65, 86 | V22 (4), V30 (6), V37 (7) | Hljóð fyrir það sem þegir, stingers, raddir vera og Bossa |
| `loops`, `loop_ids` | 4 | 5, 6, 11 | V22 (4), V37 (7), V45 (9) | Ný lykkja fyrir Skuggabaldur, raddlykkja, umhverfishljóð |
| `runes` | 18 | 36 | V23 (5) | Átta nýjar rúnir og tíu bandrúnir (bandrúnir eru í `RUNES` með sjaldgæfnina „band“ og dragast aldrei í venjulegu tilboði) |
| `runes_half` | 9 | 18 | V23 (5) | Rúnataflan í hönnunarskjali kennarans fylgir |
| `weapons` | 4 | 7 | V28 (6) | Rimmugýgur, Bogi, Fótbítur. Nýju klasarnir eru í eigin einingu, svo `combat/weapons.py` heldur sínum fimm (7.2) |
| `total_cost` | 2460 | 3660 | V28 (6) | Verð nýju vopnanna þriggja |
| `pools` | 2. hæð 5 verur, 3. hæð 6 | + 2 á hvorri | V29 (6) | Fjórar af sex nýjum verum fara í pool; Draugur er áfram algengastur á 1. hæð |
| `boss_ids` | 3 Bossar | 5 | V34 (7), V35 (8) | Varabossarnir Djákninn og Lagarfljótsormurinn bætast í `bosses_defeated` |
| `events` | 5 | 10 | V39 (8) | Fimm nýir atburðir (sjaldgæfu fundirnir þrír eru í eigin röð, svo fjöldi funda helst) |
| `history_keys` | 11 | 12 | V44 (9) | Lykillinn `mode` í hverri færslu run-sögu (Skammdegisstigið fer aðeins í færslur á stigi ≥ 1) |
| `mixer_format` | (22050, −16, 1) | (22050, −16, 2) | V45 (9) | Steríó fyrir staðsett hljóð |
| `particles` | 14 | 22 | V46 (9) | Átta nýjar agnaforskriftir; Dash sendir áfram nákvæmlega `PARTICLES["dash"]["count"]` |
| `addon_names` | 16 viðbætur | 29 | V23–V46 (5–9) | Hver efnispakki sem teiknar eða hlustar fær eigin viðbót (13 alls) |

Óbreytt þrátt fyrir allt nýja efnið: `sprites` (31: ný grid fara í `EXTRA_SPRITES` gegnum efnisskrána), `stat_keys` (20), `staves` (6), `garment_levels` og `garment_cost` (17, 1710), `biomes` (3), `room_types`, `rooms` og `combat_rooms` (7, 10, 4: sniðmát herbergja koma ofan á herbergin sem `FloorGenerator` býr til), `menu_buttons` og `pause_buttons` (5, 4), `minimap_icon_rooms` (5) og `settings` (9 raðir).

Auk þess breyta nokkrir pakkar væntu gildi hegðunarprófa af því að hönnunin breytist á annan hátt en í fjölda (7. kafli, annar liður). Dæmi: hreyfing Sunnu hefur fleiri ramma (V11); letrið er pixel-letur en ekki `pygame.font.Font` (V13); ljósprófin sem festa birtu í miðju reits velja reitaleiðina berum orðum, en hin fá auga og sömu fullyrðingar (V14); tónlist hljómar í valmynd og baðstofu, `test_m9_menu_and_hub_have_no_music` (V15); Atgeir fær eigið sveifluhljóð, `swing` → `swing_atgeir` (V22); stinger kemur í stað `victory`-hljóðsins (V30); Bossarnir hafa ramma (V33); Bil staðfestir ekki lengur á lokaskjám, í rúnavali, Rauðskinnu né atburðum (V40), en varnartíminn gegn óséðu vali er í V20. Hvert slíkt próf er nefnt orðrétt í sínum pakka undir „Próf sem breyta væntu gildi“, með gamla og nýja gildinu og ástæðu. Ekkert þeirra hættir að fullyrða það sem það fullyrti um hegðun sem helst.

### 7.2 Það sem helst óbreytt

Þessi próf festa hegðun eða tölur sem v3 á að halda. Ekkert í áætluninni breytir þeim; pakki sem rekst á þau lagar efnið sitt. Undantekning: Skammdegi á stigi ≥ 1 (V26) breytir budget, pool, HP Bossa og hraða í myrkri. Föstu reglurnar gilda á stigi 0, sem er allt sem prófin sem eru til keyra.

| Hvað | Próf (dæmi) | Gildi |
|---|---|---|
| Sunna: hraði, Dash, líf | `test_player_movement.py` | 90 px/s, 64 px, 6 líf |
| Óvinir gera 1 eða 2 damage; HP, hraði og damage vera sem eru til | `test_enemies.py`, `test_p17_enemies.py`, `test_p18_enemies.py` | óbreytt |
| HP, þröskuldar, mynstur og vægi Bossanna þriggja; Boss sleppir einu silfri | `test_boss_phases.py::test_thresholds_and_hp`, `test_bosses.py` | 900 / 1250 / 1750 |
| Elite hverrar hæðar sem er til | `test_state_m7.py::test_m7_floor2_elite_is_vatnanykur` o.fl. | Móri, Vatnanykur, Leppalúði |
| Kortagerð: `FloorGenerator` og slembiröð hans, 10 herbergi, 4 bardagaherbergi, Boss-salur 26 × 16, dyr 2 tiles, sama seed gefur sömu hæð | `test_generator.py` | óbreytt |
| Mest 14 á lífi; budget eyðist nákvæmlega; Draugur algengastur á 1. hæð | `test_spawner.py`, `test_p27_balance.py` | 14; vægi 5 |
| Einn `Chest`, einn `RuneStone` og einn `Npc` á hæð | `test_state_core.py::test_floor_has_chest_rune_stone_and_merchant_in_room_centers` | 1; 1; 1 |
| Óupplýstur óvinur teiknar ekkert á aðallagið | `test_light.py`, `test_p12_jolakottur.py` | óbreytt |
| Ljós: ambient utan ljóss, hálft á séðu, svart á óséðu; rökfræði `is_lit` | `test_light.py` | óbreytt (V14 breytir teikningunni, ekki rökfræðinni) |
| Game feel: hit stop 40 / 90 / 60 / 100 / 70 ms; damage-tölur 20 px á 600 ms | `test_state_core.py`, `test_p06_vfx.py` | óbreytt |
| Dash sendir `PARTICLES["dash"]["count"]` agnir | `test_state_core.py::test_run_flare_feel_and_dash_particles` | nákvæmlega |
| Verð og skilyrði vopna og flíka sem eru til | `test_progression.py` | t.d. Sax 150, Slöngva 250, Galdrastafur 350 |
| `combat/weapons.py` skilgreinir sömu fimm klasa; nýju vopnin eru í eigin einingu | `test_weapons.py::test_weapons_inherit_directly_from_weapon` | mengi nafnanna óbreytt (ber saman nöfn, ekki fjölda, og er ekki í talnaskránni) |
| `SPRITES` nákvæmlega 31 í sömu röð; ný grid fara í `EXTRA_SPRITES` gegnum efnisskrána | `test_assets.py::test_all_31_sprites_exist_in_order` | 31 |
| Smíði allra hljóða við ræsingu tekur undir 3 s | `test_state_m9.py::test_m9_boot_builds_33_sounds_under_3_s` (aðeins tímamörkin) | < 3 s (tónlist er ekki búin til við ræsingu); fjöldi, snið og rásir eru í talnaskránni (7.1) |
| Smoke: endurtakanleiki, þekja á 20 000 skrefum, inntak `SmokeBot` | `test_state_m6.py::test_m6_smoke_6000_…`, `test_state_m7.py::test_m7_5_smoke_20000_…`, `test_state_core.py::test_smoke_bot_is_deterministic` | óbreytt; hlið á efni eru af í `--smoke` (S5) |
| 46 senur áfanga 1 eru til með sömu nöfnum | `test_scenes.py::test_discover_finds_all_scenes` | 46 nöfn |
| Vistun notandans í `save/` er aldrei snert af prófum, `--smoke` né `--benchmark` | `test_scenes.py`, `test_p29_teacher_doc.py` | óbreytt, og styrkist í V08 (próf setja `SOLHVORF_HOME` á `build/test_home/<pid>`) |

### 7.3 Hönnunarskjal kennarans

`tools/build_teacher_doc.py` les tölurnar úr leiknum, svo skjalið fylgir sjálfkrafa (V23 lagar `tools/teacher_doc/facts.py` svo bandrúnir brjóti ekki rúnatöfluna), en sumt í því festir snið sem breytist: `tests/test_teacher_doc_facts.py::test_runes_half` (rúnataflan í tveimur helmingum, 9 + 9, verður 18 + 18 í talnaskránni við V23, því bandrúnirnar tíu eru í `RUNES` með sjaldgæfnina „band“), og síðurnar í `tools/teacher_doc/texti.md` eru fylltar 96–100%, svo sjö vopn og 36 rúnir flæða yfir síðuna sína. Skjalið er EKKI í hliðinu: mælingin á fyllingu síðna fer fram í PDF-skrefinu (`--no-pdf` sleppir henni), og það þarf Chrome eða Edge, sem er tól utan leiksins. PDF-ið í rótinni (`SOLHVORF-honnunarskjal.pdf`) er skjalið sem var skilað og helst óbreytt í v3. V50 smíðar v3-útgáfu í `build/teacher_doc/SOLHVORF-honnunarskjal-v3.pdf` og lagar `tools/teacher_doc/texti.md` (`.md`, engin breyting á kóða) svo hún standist.

## 8. Jafnvægi án manneskju

Þú baðst um að vita hvernig botinn verður nógu góður til að klára allar hæðir, hvað er mælt, og hvaða tölur þú þarft samt að prófa sjálfur. Tölurnar hér eru úr úttekt f (`build/v3/uttekt_f.md`).

### 8.1 Hvað er að í dag

- Botinn í `--smoke` (`solhvorf/smoke.py`) ýtir á handahófskennda takka og les ekkert. Framvindan kemur frá stýringunni í `solhvorf/game.py`, sem á 450 skrefa fresti flytur Sunnu og drepur verur og Bossa með `die()`.
- Í 30 000 skrefum voru 60 af 70 drápum (86%) og öll 11 Boss-drápin bein dráp. Bossinn hafði 97,8–100% af lífinu þegar hann „dó“, botinn tók samtals 0,9% af lífi Bossa, enginn Boss fór úr 1. fasa og 7 af 13 Boss-mynstrum keyrðu aldrei. Seed er alltaf það sama, svo aðeins þrjár hæðir hafa verið spilaðar sjálfvirkt.
- Eini botinn sem berst (`build/balance/probe.py`, utan git) kann aðeins Atgeir á 1. hæð og er ofurmannlegur: 0 líf töpuð, bardagaherbergi á 7 s í stað 26 s, lýsi við stigann 95–100 í stað 40–70.
- Á 2. og 3. hæð festist hann í 36 runum, og 31 þeirra voru villa í leiknum (Skotta stökk út úr læstu herbergi), skráð sem vangeta botsins. Sérstök mæling: Skotta fer út í 36 af 48 bardagaherbergjum við fyrsta Blink.
- Engin mæling er til á sigurhlutfalli, á 2. og 3. hæð, né á Sax, Slöngvu og Galdrastaf.

### 8.2 Þrjú lög (S6) og hver smíðar hvað

| Lag | Hvað | Pakki | Bylgja |
|---|---|---|---|
| 1 | `--smoke` óbreytt (próf festa atburðarás þess), með invariant-athugunum, fuzz yfir mörg seeds og „umsátri“ þar sem hver Boss lifir alla fasa. Undir því: herbergisreglan og varðhundurinn | V06 (V01, V02 á undan) | 0–1 |
| 2 | Heiðarlegur bot í `solhvorf/sim/`, rofinn `--play`, 4 vopn × 3 færnistig; prófílar nýju vopnanna þriggja | V17; V28 | 3; 6 |
| 3 | Mælingar og markgildi (`tools/balance.py`), litla taflan í hverju hliði, og spilunarskráin (`runs.jsonl`) | V27 | 5 |
| 3 | Sweep sem stillir aðeins NÝTT efni (S7) | V47 | 10 |
| Þú | Seed-innsláttur og endurspilun; `PLAYTEST.md` og `--practice` | V44, V49 | 9, 10 |

### 8.3 Hvernig botinn verður nógu góður

- **Skynjun.** Botinn sér aðeins það sem sést á skjánum: tiles í sjónlínu, óupplýstar verur sem augu, og viðvaranir með tímanum þar til þær verða virkar (árásarform, áhlaup, skot, sprungur). Hann les hvorki slembiröð né neitt utan sjónar.
- **Ákvarðanir.** Fimm lög í forgangsröð: lifa (ganga út úr viðvörun, annars Dash í gegn; Blossi þegar umkringdur), berjast (Tilberi fyrst, svo skyttur, svo næsta vera, í fjarlægð sem hentar vopninu), lýsi (tunnur undir 60; eldstæði gegn Nátttröllinu í 3. fasa, Jólakettinum og Myrkri Grýlu), kanna (stysta leið að næsta ókláraða herbergi), og yfirlög (rúnir, búð, atburðir, stafir). Hvert vopn hefur sinn prófíl; V28 bætir við prófílum nýju vopnanna (Rimmugýgur heldur og sleppir, Bogi dregur og sleppir, Fótbítur ber af sér á réttu augnabliki).
- **Færnistig.** `byrjandi`, `medal`, `godur`: viðbragð 450 / 280 / 180 ms, skekkja í miði 25° / 12° / 5°, tekur ekki eftir viðvörun í 25 / 10 / 3% tilvika. Stystu viðvaranir leiksins eru 250 ms (Stúfur), 300 ms (Ketkrókur) og 350 ms (Draugur), svo ekkert stiganna getur treyst á viðbragðið eitt: botinn verður að halda fjarlægð, eins og maður.
- **Vistun.** Hvert run byrjar á nýrri vistun í minni. Með `--veteran` fær vistunin eitt lokið run áður en keyrslan hefst, svo það sem velur á milli kosta (Elite-afbrigði, óvættaval, sniðmát herbergja, varabossar, nýir atburðir, Krossgötur) sé virkt eins og í öðru runi leikmanns (S16).
- **Endurtakanleiki.** Botinn hefur eigið slembi, ótengt leiknum, telur tíma í skrefum og keyrir hvert run í eigin ferli. Sama seed, vopn og færnistig gefa sömu niðurstöðu, upp á bæti.
- **Hraði.** Hermun án teikningar gefur sömu atburðarás og er 9,8 sinnum hraðari (0,23 ms á skref, um 70 × rauntími). Heilt run tekur 12–20 s. Stóra taflan, 100 seeds á reit, tekur um 20 mínútur á 12 kjörnum með fjórum vopnum (1200 run) og 35–60 mínútur með sjö (2100 run), tvöfalt ef hún er keyrð bæði með og án flíka.
- **Festa er grunuð villa.** Mínúta án framvindu endar runið og flokkast sjálfkrafa (vera utan herbergis, Boss utan salar, engin leið, yfirlag sem lokast ekki, eða botinn sjálfur). Hliðið krefst 0. Þannig hefði Skotta fundist í áfanga 2.

### 8.4 Hvað er mælt og markgildin

Á hvert run (V27): úrslit; hæð og herbergi við dauða; dauðaorsök (vera og árás); tími á hæð, á bardagaherbergi og á Boss; líf töpuð eftir uppruna; damage eftir veru; lýsisferill (sýni á sekúndu, tími í 0, hvort Skuggabaldur kom, lýsi við hvern stiga); notkun Dash, Blossa, eldstæða og tunna; rúnir og stafir; silfur og kaup. Sömu mælikvarðar fara í spilunarskrána fyrir hvert run sem þú spilar (V27).

| Mælikvarði | byrjandi | meðal | góður |
|---|---|---|---|
| Sigurhlutfall án flíka | 0–3% | 8–15% | 35–50% |
| Sigurhlutfall með allar flíkur | 5–10% | 20–35% | 60–75% |
| Fellir Nátttröllið | 30–45% | 75–90% | ≥ 95% |
| Lýsi við stigann á 1. hæð (miðgildi) | 25–55 | 40–70 | 55–85 |
| Run þar sem lýsið fer í 0 minnst einu sinni | 40–60% | 15–30% | < 10% |
| Líf töpuð í bardagaherbergi á 1. / 2. / 3. hæð | – | 0,5 / 1,0 / 1,5 | – |
| Bardagaherbergi á 1. / 2. / 3. hæð | – | 21–31 / 27–41 / 34–50 s | – |
| Boss á 1. / 2. / 3. hæð | – | 75–110 / 95–140 / 115–170 s | – |
| Líkur á engu nýju í 10. runi (`tools/balance.py campaign --fresh`) | ≤ 20% | ≤ 20% | ≤ 20% |

Auk þess hjá meðalbot: sigur-run á 15–20 mínútum; engin ein dauðaorsök yfir 30% dauðsfalla; hver vera á 2–35% af töpuðu lífi sinnar hæðar; mest 10 prósentustiga munur á sigurhlutfalli vopna; hver rún bætir sigurhlutfall um 1–15 stig; 15–25 run til að kaupa allt (nú um 4 sigrar) og 10–15 run til að opna allt sem afrekin opna, nema afrek Skammdegis og Sagnakversins, sem eru langtímamarkmið. Líkurnar á engu nýju í 10. runi eru skráðar í töflu hvers hliðs frá bylgju 5.

**Fyrirvari.** Markgildin eru upphafstölur, ekki staðreyndir. Botinn er ekki maður (botinn í áfanga 2 tapaði engu lífi), og staðalskekkja sigurhlutfalls við 100 run er um 4,6 stig. Gildin eru endurmetin þegar spilunarskráin hefur minnst fimm run frá þér. Nýtt efni er stillt eftir þeim (V47); engin tala sem var til í v2 breytist eftir bot (S7).

### 8.5 Hvað hliðið eftir hverja bylgju krefst af botinum

| Frá bylgju | Keyrt | Krafa |
|---|---|---|
| 0 | `--smoke 1800`, `--smoke 30000 --smoke-report`, 45 000 skref (`tools/v3/memgrowth.py`) | skilar 0; minni undir 250 MB |
| 1 | `--smoke 30000 --invariants`, fuzz yfir 20 seeds, umsátur allra Bossa (`--smoke <12 000 × B> --smoke-siege`, B = fjöldi Bossa: 36 000, 48 000, 60 000) | 0 brot á reglum í `raise`-ham (söfnuð brot skráð), 0 inngrip varðhundsins; hver Boss notar öll mynstur sín og fellur af damage í öllum fösum |
| 3 | `--play --runs-per-weapon 4 --skill godur --weapon all --garments all --min-wins 1` (16 run með fjórum vopnum, 28 með sjö frá bylgju 6) | minnst einn sigur á hvert vopn; 0 föst, 0 brot, 0 inngrip; `snuff`, `petrify` og `boss_phase` heyrast; eitt run endurtekið í öðru ferli gefur sama sha1 |
| 4 | `--smoke 30000 --fresh` | skilar 0 með hliðum á efni, eins og nýr leikmaður sér leikinn (S5) |
| 5 | `--play`-keyrslan frá bylgju 3 bæði á nýrri vistun og með `--veteran`; `tools/balance.py gate`: öll vopn × 3 færnistig × 4 seeds án flíka, og `--play --fresh` | krafan frá bylgju 3 á við báðar keyrslur; 0 brot, 0 föst. Byrjandi mest 12,5% sigra og góður minnst 12,5% (hlutföll, ekki fjöldi, svo krafan haldist þegar vopnin verða sjö); fall á þessum tveimur er viðvörun sem er skráð í `PROGRESS.md`, ekki fall hliðsins, og botinum er ekki breytt til að standast þau. Gildi utan markgilda eru viðvörun í töflunni (`build/balance/v3/b<n>.md`) |
| 5, `v3-beta`, `v3` | stóra taflan: 100 seeds á reit (um 20 mínútur með fjórum vopnum, 35–60 með sjö, tvöfalt með og án flíka) | skráð í `PROGRESS.md`; ekki hlið |

Falli krafa AÐEINS á fjölda sigra er keyrt einu sinni enn með öðrum seeds. Falli hún aftur fær bylgjan leiðréttingarumferð (tvær ef pakkinn er á listanum „aldrei skorið“, 9. kafli), og standist hún ekki er fallið skráð í `PROGRESS.md` sem mæling og krafan verður viðvörun í síðari hliðum; enginn pakki er tekinn til baka fyrir það eitt. Brot, festa og inngrip varðhundsins fella hliðið strax, og takist ekki að laga þau í pakka á listanum „aldrei skorið“ er bylgjan stöðvuð (5. kafli).

### 8.6 Það sem þú þarft samt að prófa sjálfur

Botinn les ástand leiksins, ekki skjáinn og ekki hátalarana.

1. **Glugginn og vélin:** skörp mynd, 60 FPS á fartölvunni (F3 í hörðum bardaga), F11 í bardaga, VSync, ræsing í fullscreen, Alt+Tab. *Eftir bylgju 2, og aftur með `.exe` eftir bylgju 7.*
2. **Hljóð og tónlist:** styrkur, blær, hvort drónið eða lögin þreyta. Enginn hefur heyrt neitt. *Fyrir bylgju 3 (frumgerðin), eftir bylgju 4 og eftir bylgju 7.*
3. **Læsileiki:** sjást rauðar viðvaranir í gegnum neista, bjarma, ösku og Myrkur Grýlu, og augu Jólakattarins? *Eftir bylgju 4 (nýtt letur og skuggar) og eftir bylgju 10 (teiknaðar verur).*
4. **Myrkrið:** eru nýju sléttu skuggarnir þægilegir á hreyfingu, og er of dimmt lengst frá Sunnu? *Eftir bylgju 4.*
5. **Skilningur án leiðbeininga:** að Skuggabaldur er ódrepandi og hverfur við lýsi, að horfa á Gluggagægi, að eldstæðin skipta máli gegn Grýlu, að fölblái hringur Útburðar meiðir ekki. *Eftir bylgju 4, úr nýrri vistun; aftur í lotu 1 í `PLAYTEST.md`.*
6. **Tilfinning:** þyngd höggs vopnanna, hit stop og knockback, Dash og 120 ms inntaksbiðminnið, svellið, framsýn myndavélar (24 px) og bakslag, screen shake. *Eftir bylgju 4; nýju vopnin þrjú eftir bylgju 7.*
7. **Sanngirni:** „dó ég af eigin mistökum?“, sérstaklega við stystu viðvaranirnar (Stúfur 250 ms, Ketkrókur 300, Draugur 350, Klór 400) og ±75° og 250 ms hjá Gluggagægi með mús. *Eftir bylgju 4, og í lotu 3 í `PLAYTEST.md`.*
8. **Bossarnir:** innkoma, fasaskipti, endir; er 3. fasi Jólakattarins sanngjarn þegar öll fjögur eldstæðin eru slökkt? *Eftir bylgju 4; Djákninn eftir bylgju 7, Ormurinn eftir bylgju 10.*
9. **Takt og löngun:** er 15–20 mínútna run hæfilegt, hvenær leiðist manni, vill maður strax annað run, eru rúnir, stafir og Krossgötur spennandi val? *Eftir bylgju 4 og eftir bylgju 7.*
10. **Tölurnar sem bíða:** `LAMP["drain_per_s"]` (0,4 eða 0,45–0,6), lengd Boss-bardaga, 220 HP Þorgeirsbola, 55% og 3 s í væli Útburðar, og sex tillögur P27 (Óskasteinn, Haugbúi, Kaupaloki, Dvergasteinn, baul bola, bruni lampans). *Eftir bylgju 10, með `PLAYTEST.md` og spilunarskránni, sem skráir run þín frá bylgju 5; ekkert breytist fyrr en fimm run frá þér eru skráð. Eftir v3 breytir lota „v3.1“ (ein bylgja, fullt hlið) tölum úr v2 og textum eftir svörum þínum og spilunarskránni.*
11. **Ómælt á 2. og 3. hæð í áfanga 2:** Skafrenningur, Galdraveður, Gluggagægir og Hrunhætta í löngum bardaga. *Eftir bylgju 4 (botinn mælir þau líka frá bylgju 5).*
12. **Stýripinni og endurkortlagning.** *Eftir bylgju 10, ef þú átt stýripinna.*
13. **Endurspilun:** endurspilast run úr þínum glugga eins og þú spilaðir það? *Eftir bylgju 10.*
14. **Málfar:** allur íslenskur texti er skrifaður af gervigreind; þú færð hann í einum lista. *Í lokin, eftir bylgju 10.*

## 9. Áhætta og hvað er skorið fyrst

| # | Hvað getur farið úrskeiðis | Líkur | Mótvægi |
|---|---|---|---|
| 1 | **Enginn agent sér né heyrir.** Um 130 ný sprite-grid og 270 stafir eru teiknuð sem texti, og níu lög eru samin af agentum sem heyra ekki. Þau geta staðist öll mæld viðmið og samt verið ljót | miklar | Byrjað á einu: Sunna á undan Bossum og verum (V11 → V33 → V42), eitt grid klárað og ræman skoðuð áður en hin eru teiknuð; tvö lög á undan sjö (V15 → V30) og þú hlustar á milli. Aðallotan skoðar senuræmur hvers pakka sem teiknar. Pakki sem bætir ekki myndina er tekinn til baka |
| 2 | **Villur sem prófin sjá ekki**, eins og í Jólakettinum og Skottu: regla sem aðeins er prófuð í gerviheimi, eða kerfi sem er af í prófun | miklar án mótvægis | Invariants, fuzz og umsátur í hverju hliði frá bylgju 1 (V06); varðhundur í leiknum sjálfum (V02); reglur vera og Bossa prófaðar á alvöru hæð; `--fresh` keyrir leikinn eins og nýr leikmaður sér hann (S5), og `--play --veteran` eins og í öðru runi (S16). Nýir Bossar (V34, V35) hafa reglu sem snýst um hlut í salnum, sömu tegund og villan í Jólakettinum: viðmið þeirra krefjast þess að þeir falli af damage í öllum fösum í umsátri |
| 3 | **Umfangið.** 50 pakkar, þar af 21 stór. Áfangi 2 var 28 pakkar í 6 bylgjum | miðlungs | Þrír áfangar sem hver er útgáfa (A, B, C); skurðarröðin hér að neðan; hver pakki nefnir hvað er skorið fyrst innan hans |
| 4 | **Bylgja 1 breytir innviðum undir 2583 prófum** (skipting `run.py`, skipting stærstu prófunarskrárinnar, efnisskrá) | miðlungs | Engin breyting á hegðun leyfð í V04 og V05: sami fjöldi prófa með sömu heitum, senumyndir eins bæti fyrir bæti, sama `--smoke-report`. Hvor pakki er einn um sínar skrár |
| 5 | **Pixel-letrið fellir próf á óþekktum stöðum** (próf mæla að texti komist fyrir í ramma) | miklar | Reglan er að textinn eða ramminn víkur, ekki prófið. V13 á allt viðmótið ein í bylgju 3; pakkar sem breyta skjám koma á eftir |
| 6 | **Tölur stilltar eftir bot sem er ekki maður** | miðlungs | S7: eldri tölur breytast ekki eftir bot. Þrjú færnistig í botinum; markgildin eru upphafstölur þar til spilunarskráin (V27, frá bylgju 5) hefur gögn um þig |
| 7 | **Það sem verður ekki prófað án glugga, tækis eða annarrar vélar:** skölun á 125–150% fartölvu, F11, stýripinni, `.exe` á vél án Python, vírusvarnir | vissa | Hvert þessara er lína „Þarf mannlega prófun“ í pakkanum og í töflunni yfir hvar þú kemur að (5. kafli). Hrein föll (útreikningur skölunar, vörpun músar, vörpun hnappa) eru prófuð sjálfvirkt |
| 8 | **Opnanir læsa efni sem leikmaður bjóst við**, eða nýr leikmaður fær of lítið í fyrstu runum | miðlungs | Vistun með minnst eitt run heldur öllu sem var til í `v2.2`. Kjarninn er opinn frá byrjun; mest tvær opnanir tilkynntar per run; heiðarlegi botinn mælir hve mörg run þarf til að opna allt (markgildi: 10–15, nema afrek Skammdegis og Sagnakversins) og líkurnar á engu nýju í 10. runi (markgildi: ≤ 20%) |
| 9 | **Um 280 textar um þjóðtrú** (línur Ömmu, Sagnakver, regluspjöld) eru skrifaðir af gervigreind | vissa | Aðallotan skrifar þá í `tools/v3/efni_V<nn>.md`, ekki `coder`; listi yfir alla texta er tekinn saman í lokin handa þér til yfirlestrar (ákvörðun 8) |
| 10 | **Afköst.** Skuggar (+0,5 til +1,3 ms), skölun gluggans (+0,5 til +0,8 ms), tónlist í minni, smíði laga og raddir í hreinu Python | litlar | Venjulegur rammi er 1,3–2,8 ms af 16,6. Benchmark í hverju hliði, og frá bylgju 3 líka með hljóði (`--benchmark --headless --audio`: meðalrammi ≤ 16,6 ms, 99. hundraðshluti ≤ 25 ms); lög eru ekki búin til við ræsingu (3 s mörk í tveimur prófum) |
| 11 | **Heiðarlegi botinn vinnur ekki með einhverju vopni**, t.d. nýju vopni sem prófíll botsins kann ekki á | miðlungs | Fjögur run á vopn (`--runs-per-weapon 4`) og endurkeyrsla með öðrum seeds áður en krafan fellur. Falli hún aftur fær bylgjan leiðréttingarumferð (tvær fyrir pakka á listanum „aldrei skorið“), og eftir það verður krafan viðvörun, skráð í `PROGRESS.md`, ekki revert (5. kafli). Botinum er ekki breytt til að standast markgildi (8.5) |

**Skurðarröð** (það sem er skorið fyrst er efst):

1. V46 Game feel II og minna svart
2. V43 Nesti og ullarlitir
3. V42 Verur fá teiknaða ramma
4. V41 Saga í myndum
5. V35 Lagarfljótsormurinn (seinni varabossinn)
6. V39 Atburðir og fundir
7. Seinni hluti V32 (Blótsteinn, Álagablettur, Leyniherbergi)
8. Stig 7–13 í V26 (Skammdegi); þá fara líka sanni endirinn, Þrettándinn (V36), afrekið sem honum fylgir og ullarliturinn hvítur (V43)
9. V45 Umhverfishljóð og staðsett hljóð
10. V37 Raddir vera og Bossa
11. V40 Stýripinni og endurkortlagning
12. Sögutextarnir í V38 (Sagnakverið sjálft stendur)
13. V29 Nýjar verur

Pakkar sem eru hvorki á skurðarlistanum né á listanum „aldrei skorið“ eru skornir á eftir lið 13, í öfugri bylgjuröð.

**Hvenær er skorið.** Skurður er virkjaður (a) þegar bylgja fellur í hliði eftir leiðréttingu og vandinn er í pakka á skurðarlistanum, eða (b) þegar þú skrifar „skera n“ í svör á stoppi. „Skorið fyrst innan pakkans“ í hverjum pakka gildir aðeins við (a) eða (b), eða þegar `coder` skilar pakkanum ókláruðum.

**Aldrei skorið:** V01–V10, V13, V17, V18, V20, V21, V23 og V25. Það eru villurnar, öryggisnetið, glugginn, leiðsögnin, letrið, botinn, lokaskjárinn, opnanirnar og sá hluti efnisins sem gerir hvert run ólíkt því síðasta. Opnanir án efnis eru tómar og efni án opnana er uppurið í fimmta runi, svo V21 og V23 fara saman. Pakki á þessum lista sem stenst ekki hlið fær tvær leiðréttingarumferðir og er ekki tekinn til baka; fallið verður viðvörun, nema það sé fall prófs sem er til, invariant-brot eða festa, en þá er bylgjan stöðvuð (5. kafli).

## 10. Ákvarðanir sem þú þarft að taka

**Svör notanda (26. nóvember 2026):** „samþykkt. Haltu áfram og kláraðu allt en ekki pæla í kennaranum eða að skila neitt og ekki stoppa neitt og ekki gera exe“. Þar með: 1 já, en ekkert afhent (engin zip-skrá); 2 C; 3 **nei**: engin stopp, keyrslan er sjálfvirk frá bylgju 0 til 10; 4 **nei**: enginn `.exe` (V31 smíðar `pyproject.toml`, `python -m solhvorf` og `--selfcheck`, en ekki PyInstaller, `tools/build_exe.py`, `.venv-build` né `requirements-build.txt`; liðurinn um `.exe` í hliðinu fellur út); 5 private, en engin Release (ekkert afhent); 6 ekkert nafn; 7 já; 8 drög; 9 Skammdegi. Hönnunarskjal kennarans er ekki snert í v3 (V50 smíðar enga v3-útgáfu þess).

Níu spurningar, hver með tillögu minni. Þú getur svarað með einu orði við hverja, eða „samþykkt“ við allar: þá gilda tillögurnar. Ekkert svar stöðvar sjálfvirku keyrsluna.

| # | Spurning | Tillaga mín | Svar |
|---|---|---|---|
| 1 | **Á að byrja á bylgju 0 strax og afhenda v2.3** (nýtt zip handa kennaranum), jafnvel þótt þú viljir hugsa þig um varðandi restina? Bylgja 0 lagar tvær villur sem úttektin fann í leiknum sem þú ert með núna, líka í zip-skránni handa kennaranum: Skotta getur stokkið út úr læstu bardagaherbergi á 2. og 3. hæð, og þá klárast bardaginn aldrei; og deyi Sunna meðan Boss lifir lekur allt runið í minni. Auk þess lagast tvennt í útliti (V12) | **Já** | já / nei |
| 2 | **Hve langt á að fara?** A = bylgjur 0–4 (traustur: 22 pakkar). B = bylgjur 0–7 (djúpur: 36 pakkar, nýtt efni, fyrri varabossinn og `.exe`). C = allt (50 pakkar). Með A eða B lýkur keyrslan með útgáfubylgju (V48 án ensks README og lokahliðið úr V50), og tagið verður `v3-alpha` eða `v3-beta` | **C**, með stoppunum í spurningu 3 | A / B / C |
| 3 | **Á keyrslan að stoppa svo þú getir spilað og hlustað?** Fjögur stopp, 25–60 mínútur hvert: eftir bylgju 2 (glugginn á fartölvunni, og hlusta á frumgerð tónlistarinnar áður en bylgja 3 semur lögin), eftir bylgju 4, eftir bylgju 7 og í lokin. Á hverju stoppi skrifar aðallotan spurningarnar efst í `PROGRESS.md` („Svör notanda“) með auðum svarlínum og slóðum skránna; þú fyllir út og ræsir næstu lotu, og auð lína þýðir að tillagan gildir. Án stoppa verður enginn dómur manneskju um útlit, hljóð né erfiðleika fyrr en allt er búið | **Já** | já / nei |
| 4 | **Má nota PyInstaller til að smíða `.exe`?** Tól utan leiksins, sett upp í sér-venv (`.venv-build`), aldrei í `requirements.txt`. Án þess þarf hver sem spilar að setja upp Python | **Já** | já / nei |
| 5 | **Dreifing og leyfi.** Tillagan („private“): zip-skrá sem þú sendir sjálfur, og útgáfa (Release) í repo-inu, sem helst private; engin leyfisskrá fyrir leikinn (öll réttindi áskilin), en leyfi pygame-ce, SDL og Python fylgja `.exe`. „itch“: sama, og zip-skráin er líka ætluð til birtingar á itch.io, sem þú birtir sjálfur. „opið“: repo-ið verður opinbert með MIT-leyfi | **private** | private / itch / opið |
| 6 | **Nafn í „Um leikinn“ og kreditlista eftirmálans?** Agentarnir setja ekki inn nafn þitt nema þú gefir það. Án nafns stendur aðeins „SÓLHVÖRF · 2026“ | **Ekkert nafn** | ekkert / nafn (nafnið fylgir svarinu) |
| 7 | **Stýripinni og endurkortlagning takka** (V40, stór pakki í bylgju 8)? Stýripinninn er prófaður með gerviatburðum; þú prófar hann sjálfur ef þú átt pinna (Xbox eða PlayStation). „aðeins takkar“: endurkortlagning án stýripinna. „nei“: V40 fellur út | **Já** | já / aðeins takkar / nei |
| 8 | **Textar um þjóðtrú.** Um 280 textar (línur Ömmu, Sagnakver, regluspjöld vera) verða skrifaðir af aðallotunni, ekki `coder`. „drög“: textarnir fara inn eins og þeir eru, þú færð þá í einum lista (`build/release/textar.md`, V50) og lest yfir eftir v3, og lotan v3.1 lagar það sem þú merkir. „samþykkt“: þú samþykkir textana fyrir fram og lest þá ekki yfir. Hvorugt stöðvar keyrsluna | **drög** | samþykkt / drög |
| 9 | **Erfiðleikastig sem Skammdegi 1–13**, einn jólasveinn og ein regla per stig, öll þrettán smíðuð í bylgju 5? Hinn kosturinn er létt, venjulegt og erfitt: þá verður V26 þrjú stig, og afrekin `skammdegi3` og `threttandinn`, sanni endirinn Þrettándinn (V36) og hvíti ullarliturinn (V43) falla út | **Skammdegi** | Skammdegi / þrjú stig |

Þetta er ákveðið án þess að spyrja, en þú getur snúið hverju við með einu orði:

- Tölur sem eru til í leiknum í dag breytast ekki eftir bot, aðeins eftir að þú hefur spilað (S7). Eftir v3 breytir lota „v3.1“ (ein bylgja, fullt hlið) tölum úr v2 og textum eftir svörum þínum og spilunarskránni.
- Vistunin flyst í `%APPDATA%\Solhvorf`, með afriti af þeirri sem þú átt og án þess að mappan `save/` sé snert (V08).
- Fyrsta run nýrrar vistunar er kjarninn eins og í dag; Krossgötur, Elite-afbrigði, óvættaval, sniðmát herbergja, varabossar og nýir atburðir byrja í öðru runi (S16). Reglur sjálfgefnu Elite-anna þriggja gilda þó frá fyrsta runi (V25).
- Spilunarskráin (frá bylgju 5, V27) og upptaka runs (V44) eru á sjálfgefið, aðeins á vélinni þinni; ekkert er sent, „Um leikinn“ sýnir möppuna, og lína í Stillingum slekkur á hvoru tveggja.
- Vera sem festist utan herbergis eða gerir bardaga óvinnanlegan hverfur eftir 40 s án herfangs, með borðanum „Eitthvað flýr út í myrkrið.“ (V02).
- Baðstofan helst í ×2 eins og allur heimurinn; tómið í kringum hana fyllist af torfvegg í stað þess að herbergið stækki (V46).
- Hönnunarskjalið sem þú skilaðir (`SOLHVORF-honnunarskjal.pdf` í rótinni) helst óbreytt í v3. V50 smíðar v3-útgáfu í `build/teacher_doc/SOLHVORF-honnunarskjal-v3.pdf` (smíðin notar Chrome eða Edge, eins og við v2), og hún er ekki hluti af hliðinu (7.3).
- Viljandi EKKI með (1. kafli): enska í leiknum og vistun í miðju runi. Segðu til ef þú vilt annað hvort; þá bætist pakki við.

## Viðauki A · Breytingar á `CLAUDE.md` og `.claude/agents/coder.md` fyrir v3

Aðallotan setur þetta inn áður en bylgja 0 hefst (4. kafli). Úr úttekt tæknisviðsins, aukið með því sem pakkarnir V01–V50 og ákvarðanirnar í 3. kafla krefjast. Hver lína: regla nú → regla í v3 → hvers vegna. Það sem er ekki nefnt hér stendur óbreytt.

### Inngangur, sjálfvirkni og minni

| # | Regla nú (`CLAUDE.md`) | Regla í v3 | Hvers vegna |
|---|---|---|---|
| 1 | „Áfanga 2 er lokið (tag `v2`) … næst er mannleg prófun“; vísað á `goal.txt`, `POLISH.md` | v3 er í gangi eftir `PLAN-V3.md`: 11 bylgjur (0–10), áfangar A „Traustur“ (0–4, `v3-alpha`), B „Djúpur“ (5–7, `v3-beta`), C „Fágaður“ (8–10, `v3`); tag eftir hlið bylgju n `v3-b<n>`, bylgja 0 `v2.3`; bylgjur 4, 7 og 10 fá líka áfangatagið. `POLISH.md` er saga áfanga 2 | Nýr áfangi; agentar lesa annars úrelta stöðu |
| 2 | „`PROGRESS.md` og `POLISH.md` eru minnið“: lesa „Áfangi 2“ og stöðutöflu `POLISH.md` | Minnið er kaflinn „v3“ í `PROGRESS.md`, með töflu (pakki, bylgja, staða, commit, tag); byrjað frá fyrsta ókláraða pakka. `PLAN-V3.md` breytist aðeins við ákvörðun sem er skráð í „v3“ | `POLISH.md` er lokið, og `PLAN-V3.md` er áætlun, ekki staða |
| 3 | „Spyrðu aldrei og bíddu aldrei eftir svari. Endaðu aldrei á spurningu“ | Stendur, NEMA á stoppunum sem notandinn samþykkti (ákvörðun 3: eftir bylgju 2, 4, 7 og 10): þá skrifar aðallotan stöðu, „hvað þú prófar“ og kaflann „Svör notanda (bylgja n)“ efst í `PROGRESS.md` (spurningarnar, auðar svarlínur og fullar slóðir skránna sem á að hlusta á eða spila), pushar og lýkur lotunni án þess að bíða. Notandinn fyllir línurnar út og ræsir næstu lotu, sem les kaflann FYRST og skráir svörin sem ákvarðanir; auð svarlína þýðir að tillagan gildir | Án stoppanna dæmir enginn útlit, hljóð né `.exe` fyrr en allt er búið; regla nú bannar stopp, og svarið þarf leið til næstu lotu |
| 4 | „Mappan `save/` er vistun notandans. Enginn agent les hana …“ | Stendur. Bætt við: notendamappan (`%APPDATA%\Solhvorf`, eða það sem `SOLHVORF_HOME` vísar á) er LÍKA vistun notandans; enginn agent skrifar í hana, og `save.json` þar er hvorki lesin né breytt. Undantekning: aðallotan má LESA spilunarskrána `logs/runs.jsonl`, villuskýrslurnar `logs/crash-*.txt` og upptökurnar í `replays/` (V27, V18, V44), en aldrei breyta þeim. LEIKURINN sjálfur afritar `save/save.json` þangað einu sinni þegar notandinn ræsir hann í glugga (V08); `save/` er aldrei færð né breytt | V08 flytur vistunina; sama vernd þarf á nýja staðnum, en v3.1 og V50 þurfa að lesa spilun notandans |

### Hlutverk, routing og reglur aðallotunnar

| # | Regla nú | Regla í v3 | Hvers vegna |
|---|---|---|---|
| 5 | Regla 2: „mest 6 bylgjur“, 3–5 `coder` samtímis | 11 bylgjur eftir `PLAN-V3.md`; 3–5 `coder` samtímis stendur (hver bylgja hefur 3–5 pakka) | Áætlunin hefur 50 pakka |
| 6 | Regla 3: sameiginlegum skrám breytir mest einn agent per bylgju; samsetning í lok bylgju | Stendur, en eigendur hverrar bylgju eru í töflunni í 5. kafla `PLAN-V3.md`. Frá bylgju 2 skráir pakki GÖGN (verur, vopn, rúnir, Bossa, afrek, hljóð, strengi, sprites, config-gildi, vistunarlykla) aðeins gegnum efnisskrána, í eigin einingu `solhvorf/content/packs/v<nn>_<heiti>.py` (V03). Breytingar á hegðun í kjarnaskrám fara eftir eigendatöflunni í 5. kafla. Eigandi skráar setur aðeins inn kóðabút sem pakkalýsingin skilgreinir orðrétt; alla aðra búta setur samsetningar-`coder` inn eftir að allir hafa skilað, hver í merktan kafla (`# ── V<nn> ──`) | Samsetningarskref áfanga 2 var flöskuhálsinn; agentar keyra samtímis, svo bútar annarra eru ekki til meðan eigandinn vinnur |
| 6a | Regla 7: „Lagað einu sinni, annars tekið til baka“ | Stendur, nema: pakki á listanum „aldrei skorið“ (9. kafli `PLAN-V3.md`) fær TVÆR leiðréttingarumferðir. Standist hann þá ekki er hann ekki tekinn til baka: fallið er skráð í `PROGRESS.md`, liðurinn verður viðvörun í síðari hliðum og vinnan heldur áfram. Fall prófs sem er til, invariant-brot og festa verða aldrei viðvörun: þá er bylgjan stöðvuð (lotan skrifar stöðuna efst í `PROGRESS.md`, pushar og endar eins og á stoppi). Falli `--play` AÐEINS á fjölda sigra eftir endurkeyrslu og leiðréttingu er það skráð sem mæling, ekki revert. Skurður fer eftir 9. kafla | Án þess gæti eitt fall tekið út botinn eða efnisskrána, sem margir síðari pakkar byggja á |
| 7 | Regla 9 (hlið): `pytest -q`, `--smoke 1800`, eitt langt `--smoke`, benchmark, senur | Liðirnir í 5. kafla `PLAN-V3.md`: öll próf með `tools/run_tests.py`; `--smoke 1800`; `--smoke 30000 --smoke-report --invariants`; fuzz 20 seeds og umsátur (`--smoke <12 000 × fjöldi Bossa> --smoke-siege`); `--play --runs-per-weapon 4` (frá bylgju 3; frá bylgju 5 líka með `--veteran`); `--smoke 30000 --fresh` (frá bylgju 4); benchmark ≤ 16,6 ms, og frá bylgju 3 líka `--benchmark --headless --audio` (99. hundraðshluti ≤ 25 ms); minni eftir 45 000 skref < 250 MB; senur; commit og tag; frá bylgju 6 `python tools/build_exe.py` ef ákvörðun 4 er já. Hönnunarskjal kennarans er ekki í hliðinu | Nýju öryggisnetin (V02, V05, V06, V17, V21, V31) gera ekkert nema hliðið keyri þau |
| 8 | Regla 10: commit „P<nn>: …“, `git tag p<n>`, í lokin `v2` | Commit „V<nn>: <heiti>“. Breyting á `tests/expected_counts.py` í eigin commiti per pakka, „V<nn>: talnaskrá“, beint á eftir commiti pakkans; þegar pakki er tekinn til baka er talnaskrár-commit hans tekið til baka í sama skrefi. Pakki fyrir pakka með millistigum sameiginlegra skráa (`build/integration/v3-b<n>/<skref>/`, eins og í áfanga 2), svo `git revert` á einum pakka taki aðeins hans línur; ekkert gagnvirkt git. Tag `v3-b<n>`; bylgjur 4, 7 og 10 fá líka `v3-alpha`, `v3-beta` og `v3`. Aldrei force push, `reset --hard` né endurskrifuð saga (stendur) | Nýtt nafnakerfi; talnaskráin þarf rekjanleika; `git add -p` er ekki í boði |
| 8a | Regla 1: „Þú skrifar ekki kóða“, undantekning mest 5 línur í einni skrá án nýrrar rökfræði | Stendur. Bætt við undantekningu: aðallotan breytir gildum (ekki rökfræði) í `tests/expected_counts.py` án línumarka, í commiti hvers pakka fyrir sig (#8) | Í bylgju 4 einni breytast níu lyklar talnaskrárinnar |
| 9 | Regla 11: hætt eftir 6 bylgjur; „Viðauki: Áfangi 2“ | Hætt þegar áætlun er búin eða notandinn stoppar á áfanga; „Viðauki: v3“ í `DESIGN.md`, lokaskýrsla v3 í `PROGRESS.md`, tag `v3` (V50). Sé ákvörðun 2 A eða B: útgáfubylgja með V48 (án ensks README) og lokahliðinu úr V50, tag `v3-alpha` eða `v3-beta` í stað `v3` | Nýr áfangi |
| 10 | Myndir í `honnunarskjal.pdf` | Stendur. Bætt við: senur nýrra pakka heita `solhvorf/scenes/v<nn>_<heiti>.py` | Nafnakerfi v3 |

### Leyfðar viðbætur við skipanalínuna og Skipanir

| # | Regla nú | Regla í v3 | Hvers vegna |
|---|---|---|---|
| 11 | Leyfð: `--headless`, `--smoke N`, `--smoke-report`, `--screenshot`, `--scenes`, `--benchmark` | Bætt við: `--invariants`, `--smoke-seed`, `--smoke-siege` og `--smoke-nodraw` (V06); `--play` (V17) með `--skill`, `--weapon`, `--garments`, `--seed-base`, `--play-report`, `--min-wins`, `--runs-per-weapon` og `--veteran` (V17) og `--boss` (V34); `--fresh` (V21); `--skammdegi N` (V26); `--audio-dump` (V07); `--audio` með `--benchmark` (V15); `--selfcheck` og `--report PATH` (V31); `--practice` (V49); `--replay` (V44); `python -m solhvorf` (V31). Umhverfisbreytur: `SOLHVORF_HOME` (V08), `SOLHVORF_CRASH_TEST` (V18, aðeins í glugga), `SOLHVORF_NO_RECORD` (V44), `SOLHVORF_OVERRIDES` (V47) | Nýir rofar sem pakkarnir búa til |
| 12 | „Keyrðu ALDREI `python main.py` án `--smoke`, `--scenes` eða `--benchmark --headless`“ | Sama, og leyfð eru líka `--benchmark --headless --audio` og headless-rofarnir `--selfcheck`, `--audio-dump`, `--play` og `--replay … --headless` (án `--headless` sýnir `--replay` endurspilunina í glugga). `SOLHVORF.exe` er aðeins keyrð af `tools/build_exe.py`, með `--smoke` eða `--selfcheck` | Annars opnast gluggi sem lýkur aldrei |
| 13 | Skipanir: `python -m pytest -q`, `--smoke`, `--scenes`, `--benchmark` | Bætt við: `python tools/run_tests.py [--jobs 6] [--fast]` (V05; `--fast` keyrir aðeins samsetningar-`coder` í lok bylgju), langa smoke með `--invariants`, `tools/fuzz.py` og umsátur (V06), `--play`-fylkið (V17), `tools/balance.py gate` (V27), mæling minnis með `tools/v3/memgrowth.py` (V02), `--benchmark --headless --audio` (V15), `python -m solhvorf --selfcheck`, `python tools/build_exe.py` (V31) | Hliðið og `coder` þurfa skipanirnar á einum stað |

### Reglur verkefnisins (föst mörk)

| # | Regla nú | Regla í v3 | Hvers vegna |
|---|---|---|---|
| 14 | „Aðeins pygame-ce og pytest. Aldrei bæta við safni“ | Óbreytt fyrir leikinn og prófin. Smíðatól (PyInstaller) fer AÐEINS í `requirements-build.txt` og sér-venv `.venv-build`, og aðeins ef notandinn samþykkir (ákvörðun 4). `pyproject.toml` nefnir `setuptools` sem smíðabakenda fyrir `pip install .`; það er ekki keyrt í hliðinu | V31 |
| 15 | „Öll próf sem eru til haldast græn og engu er eytt eða það veikt. Ef nýtt efni rekst á próf … er EFNINU breytt“ | Fjöldi og snið breytast aðeins í `tests/expected_counts.py`, af aðallotunni, þegar hönnunin breytist samkvæmt `PLAN-V3.md`. Vænt gildi prófs sem festir HEGÐUN má breytast þegar pakki breytir þeirri hegðun berum orðum og nefnir prófið, gildið og ástæðuna undir „Próf sem breyta væntu gildi“ (t.d. tónlist í valmynd í V15, Bil staðfestir ekki á lokaskjám í V40); `coder` pakkans gerir breytinguna í prófinu sjálfu, í commiti pakkans, og hún er nefnd í commit-skilaboðunum. Öll önnur hegðunarpróf: efninu breytt, ekki prófinu. Aldrei eytt, aldrei `skip`/`xfail`, aldrei „að minnsta kosti“ í stað nákvæms samanburðar | Án þess kemst ekkert nýtt vopn, rún, afrek né hljóð inn (S3), og `coder` sem les regluna nú hafnar hönnunarbreytingum sem áætlunin skilgreinir |
| 16 | „Vistunarsniðið helst óbreytt (`version` 1) … geymir ekkert nýtt í `save.json`“ | `version` 2, einu sinni (V08), með sjálfvirkri uppfærslu og afriti (`save.v1.bak.json`). Nýir lyklar með `reg.save_default`, lagfæringar eldri vistana með `reg.save_upgrade`; engin önnur útgáfuhækkun; enginn nema V08 breytir `meta/save.py` eftir bylgju 2 | D0, G3 |
| 17 | „`config.py` og `sprites.py` má stækka en gildum og gridum sem eru til er ekki breytt“ | Nýtt fer í efnisskrána, ekki í `config.py`, `strings.py` né `sprites.py`. Gildi sem eru til breytast aðeins þar sem `PLAN-V3.md` segir (t.d. `VERSION`, „2.3“ í bylgju 0, og `SAVE_VERSION`; sjálfgefið `fullscreen` í vistun helst `False`, því fullscreen við fyrstu ræsingu ræðst af því að engin vistun fannst, V08, V09); tölur sem stýra spilun í v2 bíða mældrar mannlegrar spilunar (S7) | S2, S7 |
| 18 | „Nýtt efni fylgir sömu mynstrum: tölur í `config.py`, texti í `strings.py`, sprite-grid í `sprites.py`“ | Sömu töflur, en skráð í gegnum `reg.config`, `reg.strings`, `reg.sprites` o.s.frv. úr einingu pakkans. Einn klasi á veru og eitt einkenni úr þjóðtrúnni standa, og hver ný vera og Boss skráir regluspjald (`card=(titill, lína)`, V03, V10) | V03, V10 |
| 19 | „Ekkert er lesið, skrifað eða keyrt utan verkefnismöppunnar, nema `pip install` í `.venv`“ | Fyrir agenta, próf, `--smoke`, `--scenes`, `--benchmark` og `--selfcheck`: óbreytt (headless = vistun í minni; prófin setja `SOLHVORF_HOME` á `build/test_home/<pid>`, innan verkefnismöppunnar, og lesa aldrei `save/`). Undantekning: aðallotan má LESA spilunarskrá, villuskýrslur og upptökur í notendamöppunni (#4). LEIKURINN vistar og skrifar villuskýrslur í notendamöppu þegar notandinn keyrir hann. `pip install` líka í `.venv-build` (ákvörðun 4). `tools/build_exe.py` má lesa leyfistexta úr `.venv-build` og `LICENSE.txt` í uppsetningu Python | V08, V18, V27, V31 |
| 20 | „Útlitið helst samstætt … engin sléttuð form í heiminum“ | Stendur, og frá bylgju 3 nær það líka til viðmótsins: allur texti í pixel-letri V13 á 2 px neti, ekkert sléttað letur | S9 |
| 21 | Repo private, ekki breyta sýnileika, ekki commita leyndarmál eða `save/` | Stendur. Bætt við: `dist/` og `.venv-build/` eru ekki commituð; Release í private repo aðeins ef notandinn samþykkir (ákvörðun 5) | V31, V50 |

### Það sem prófin festa

| # | Regla nú | Regla í v3 | Hvers vegna |
|---|---|---|---|
| 22 | Einn kafli, allt fast | Tveir kaflar. **Hegðun sem á að haldast** (stendur orðrétt, sbr. 7.2 í `PLAN-V3.md`): ljósreglur `LightMap.apply`, ambient aðeins breytilegt hjá Jólakettinum, óupplýstur óvinur teiknar ekkert á aðallagið, hit stop 40/90/60/100/70 ms, damage-tölur 20 px á 600 ms, Sunna 90 px/s, Dash 64 px, 6 líf, `FloorGenerator` og slembiröð hans, sama seed gefur sömu hæð, 10 herbergi og reglur kortagerðar, mest 14 á lífi, budget eyðist nákvæmlega, einn `Chest`/`RuneStone`/`Npc` á hæð, Boss sleppir einu silfri, HP/þröskuldar/mynstur Bossanna þriggja, HP/hraði/damage vera sem eru til, `floor_surface`, rammar og svæði `ui/layout.py`, 5 hnappar aðalvalmyndar og 4 í pásu, „atburður sem hefur hljóð spilar nákvæmlega eitt“, Dash sendir `PARTICLES["dash"]["count"]` agnir, `SPRITES` 31 í sömu röð, `combat/weapons.py` skilgreinir sömu fimm klasa, smíði hljóða við ræsingu undir 3 s, endurtakanleiki smoke og 20 000 skrefa þekjuprófið (hlið á efni AF í `--smoke`, S5). Undantekning: Skammdegi á stigi ≥ 1 (V26) breytir budget, pool, HP Bossa og hraða í myrkri; föstu reglurnar gilda á stigi 0, sem er allt sem prófin sem eru til keyra. **Fjöldi sem breytist í talnaskránni** (lyklar 7.1, gildi nú): `mixer_channels` 16, `mixer_format` (22050, −16, 1), `save_version` 1, `achievements` og `achievement_ids` 16, `settings_defaults` 9 lyklar, `sounds` og `sound_ids` 29, `loops` og `loop_ids` 4, `runes` 18, `runes_half` 9, `weapons` 4, `total_cost` 2460, `pools` (2. hæð 5 verur, 3. hæð 6), `boss_ids` 3, `events` 5, `history_keys` 11, `particles` 14, `addon_names` 16. **Fjöldi sem prófin festa áfram, í talnaskránni en óbreyttur:** `sprites` 31, `stat_keys` 20, `staves` 6, `garment_levels` og `garment_cost` 17 og 1710, `biomes` 3, `room_types`, `rooms` og `combat_rooms` 7, 10 og 4, `menu_buttons` og `pause_buttons` 5 og 4, `minimap_icon_rooms` 5, `settings` 9 raðir | G9 liður 3; S3 |
| 23 | „Engin ný hljóð-id; nýir atburðir mega spila hljóð sem eru til“ | Ný hljóð-id leyfð (`reg.sound`); fjöldinn í talnaskránni | B4, B6, V22, V37 |
| 24 | „Vistunarsniðið … `SAVE_VERSION` er 1. Sjálfgildi vistunar hefur nákvæmlega þrjá Bossa“ | `SAVE_VERSION` 2 (talnaskrá); `test_migrate_0_to_1_function` stendur óbreytt og les ekki úr talnaskránni. Bossar í sjálfgildi: `boss_ids` 3 → 5 (V34, V35) | V08, V34, V35 |

### Vinna í bylgju (fyrir `coder`) og `.claude/agents/coder.md`

| # | Regla nú | Regla í v3 | Hvers vegna |
|---|---|---|---|
| 25 | Liður 3: keyrðu aðeins prófin sem verklýsingin nefnir | Stendur: prófunarskrá pakkans og prófin sem pakkalýsingin nefnir (`python -m pytest -q <skrár>`); ekki fullt hlið. `tools/run_tests.py --fast` keyrir aðeins samsetningar-`coder` í lok bylgju | Fimm `coder` sem keyra öll hröðu prófin samtímis meðan hinir breyta skrám fá marklausar niðurstöður og hægja á öllum |
| 26 | Liður 5: ný próf í `tests/test_p<nn>_<heiti>.py` | `tests/test_v<nn>_<heiti>.py`; senur `solhvorf/scenes/v<nn>_<heiti>.py`; efni í `solhvorf/content/packs/v<nn>_<heiti>.py` | Nafnakerfi v3 |
| 27 | Liður 2: kóðinn virkar án kóðabútanna þar til samsetning fer fram | Stendur; próf sem þurfa kóðabútana eru merkt í skýrslunni og keyrð eftir samsetningu. Samsetningar-`coder` setur bútana inn pakka fyrir pakka, hvern í merktan kafla (`# ── V<nn> ──`), og afritar sameiginlegu skrárnar eftir hvern pakka í `build/integration/v3-b<n>/<skref>/` svo aðallotan geti committað hvern pakka sér | V08, V18 skila kóðabútum; commit per pakka (#8) |
| 28 | `coder.md` liður 5: „Keyrðu `python -m pytest -q` á öllum prófunum og `python main.py --smoke 600`“ | „Keyrðu prófunarskrá pakkans og prófin sem verklýsingin nefnir (`python -m pytest -q <skrár>`); `--smoke` aðeins ef verklýsingin biður um það“ | Stangast þegar á við „Vinna í bylgju“ lið 3 (G9 liður 11) |
| 29 | `coder.md` liður 1: „Kafli 23 er sannleikurinn um allar tölur og kafli 15 geymir sprite-gridin“ | Pakkalýsingin í `PLAN-V3.md` og verklýsingin eru sannleikurinn um nýtt efni; kaflar 23 og 15 um það sem er til | Nýtt efni er ekki í `DESIGN.md` fyrr en í lokin |
| 30 | `coder.md` liður 9: „Fylgdu köflunum „Leyfð viðbót: `--smoke`“ og „Reglur verkefnisins““ | Rétt kaflaheiti: „Leyfðar viðbætur við skipanalínuna“, „Reglur verkefnisins“, „Það sem prófin festa“, „Vinna í bylgju“ | Kaflinn „Leyfð viðbót: `--smoke`“ er ekki til í `CLAUDE.md` |
