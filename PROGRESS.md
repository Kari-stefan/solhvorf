# PROGRESS: SÓLHVÖRF

Minni sjálfvirku keyrslunnar. Lesið í upphafi lotu og eftir hverja samþjöppun samhengis.

## Lokaskýrsla

*Skrifuð þegar M9 er lokið eða keyrslan stöðvast samkvæmt reglu 11 í CLAUDE.md.*

## Staða

| Milestone | Heiti | Staða |
|---|---|---|
| M1 | Grunnur | lokið |
| M2 | Kort | lokið |
| M3 | Ljós | í vinnslu |
| M4 | Bardagi | ekki byrjað |
| M5 | Rúnir og sérherbergi | ekki byrjað |
| M6 | Fyrsti Boss og heil hæð | ekki byrjað |
| M7 | Biome 2 og 3 | ekki byrjað |
| M8 | Meta, vopn og vistun | ekki byrjað |
| M9 | Hljóð, achievements og fínpússun | ekki byrjað |

## Næsta skref

M1 og M2 eru lokið (tags `m1`, `m2`). M3 · Ljós er skipt í þrjú verk sem `coder` vinnur í röð:

1. **M3-1 Lampi og lightmap:** EventBus, Lantern, LightMap (tekur við sjónlínumaskanum úr Renderer), emissive-lag, sprunguljós; test_lantern.py, test_light.py.
2. **M3-2 Eldstæði, tunnur, pickups, Blossi og agnir:** Brazier, Barrel, Pickup, ParticleSystem, Blossi (ljós, kostnaður, cooldown), F7.
3. **M3-3 HUD og PostFX:** HUD (hjörtu, lýsismælir, silfur, slots, borði, ábending; tekur við minimap og hæðarheiti úr RunState), PostFX (blossar, fade, vignette við lágt lýsi).

Svo hliðið (regla 8), commit „M3: Ljós“, tag `m3`, push. Viðmiðunarmyndir fyrir M3: `build/pdf/p08_obj169/170/171_576x432.png` (mynd 5: 100, 45 og 0 lýsi) og `build/pdf/p03_obj148_1280x720.png` (mynd 1 og 22: HUD).

## Viðmið

`[x]` staðfest sjálfvirkt (próf eða smoke) · `[m]` þarf mannlega prófun · `[ ]` stenst ekki.
Viðmið hvers milestone eru skráð hér þegar það fer í gegnum hliðið (regla 8 í CLAUDE.md).

### M1 · Grunnur (hlið staðið: 195 próf græn, `--smoke 1800` skilar 0, skjámynd `build/screens/m1.png`)

- `[x]` „Byrja“ fer í prufuherbergi (20 × 12 tiles), Esc opnar pásu og lokar henni aftur: `test_main_menu_enter_switches_to_run`, `test_run_state_interior_is_20_by_12`, `test_esc_pushes_pause_overlay_and_freezes_run`, `test_pause_resume_button_pops` (test_state_stack.py).
- `[m]` `python main.py` opnar 1280 × 720 glugga: aðeins prófað án glugga (`test_game_screen_is_window_size`, smoke). **Skoða:** að glugginn opnist, valmyndin líti út eins og `build/screens/m1_menu.png` og að músin virki á hnöppunum.
- `[x]` Sunna er teiknuð úr sprite-gridinu, með útlínu, og speglast eftir hreyfiátt: `test_outline_added` og `test_flip_is_mirror` í test_assets.py (öll 31 sprite), `test_facing_and_prev_pos`, `test_renderer_draws_player_after_dash`; sést á smoke-skjámyndinni.
- `[m]` Útlit Sunnu og herbergisins í leiknum. **Skoða:** bera saman við mynd 1 á bls. 3 í `honnunarskjal.pdf` (Sunna, veggir með stuðlabergsbrún, gólfblettir). Ljós, HUD og óvinir koma í M3 og M4.
- `[x]` Sunna nær 90 px/s, fer aldrei yfir það á ská og kemst ekki í gegnum veggi: `test_speed_straight_one_second`, `test_speed_diagonal_one_second_never_faster`, `test_walk_into_wall_never_passes`, `test_diagonal_into_wall_slides`, `test_move_circle_big_delta_does_not_tunnel`, `test_run_state_player_moves_right_and_stays_inside`.
- `[x]` Dash er nákvæmlega 64 px á 160 ms og næsti Dash í boði 900 ms síðar: `test_dash_distance_with_move_direction`, `test_dash_distance_standing_with_aim`, `test_dash_duration`, `test_dash_into_wall_stops_at_wall`, `test_dash_iframes`, `test_dash_cooldown_from_start`.
- `[m]` F11 skiptir í fullscreen og til baka; F3 sýnir FPS sem helst í 60. F3-rofinn er prófaður (`test_f3_toggles_fps_overlay`), en fullscreen og raunveruleg rammatíðni þurfa alvöru glugga. **Skoða:** F11 tvisvar og F3 í prufuherberginu.
- `[x]` `pytest` grænt: test_state_stack.py, test_player_movement.py, test_assets.py (195 próf).

### M2 · Kort (hlið staðið: 250 próf græn, `--smoke 1800` skilar 0, skjámynd `build/screens/m2.png`)

- `[x]` Nýtt run býr til 80 × 48 hæð með 10 herbergjum; sama seed gefur sömu hæð: `test_new_run_builds_80_by_48_floor_with_10_rooms`, `test_same_seed_same_floor` (test_state_stack.py og test_generator.py).
- `[x]` Í 1000 seeds eru allar hæðir tengdar, með nákvæmlega 4 bardagaherbergi og eitt af hverri sértegund, og hverjar dyr 2 tiles: `test_size_and_room_types`, `test_all_floor_connected`, `test_doors`, `test_start_far_from_boss`, `test_corridors_only_touch_their_rooms`, `test_elite_is_optional`, `test_fallback_never_used` (test_generator.py). Aðallota mældi að auki 1800 önnur seeds í öllum biome.
- `[x]` Myndavélin fylgir Sunnu og fer aldrei út fyrir hæðina: `test_camera_never_leaves_80x48_floor` (test_player_movement.py).
- `[x]` Aðeins tiles í sjónlínu eru sýnd; það sem hefur sést áður er dimmt; ókannað er svart: `test_sight_after_enter`, `test_seen_never_shrinks_while_walking`, `test_fog_black_unexplored_and_lit_near_player`, `test_wall_blocks_sight`, `test_symmetry_on_generated_floor`; sést á `build/screens/m2.png`.
- `[x]` Minimap í HUD sýnir aðeins herbergi sem hafa sést; Tab sýnir stóra kortið: `test_minimap_hides_unseen_rooms_and_stays_in_frame`, `test_tab_map_draws_large_map`.
- `[x]` F6 (debug) sýnir alla hæðina og tegund hvers herbergis: `test_f6_toggles_reveal_only_with_debug`; sést á `build/screens/m2_f6.png`.
- `[m]` Útlit hæðar, þoku og korta í alvöru glugga. **Skoða:** ganga um 1. hæð, halda Tab, fara í pásu (stóra kortið hægra megin). Til að prófa F6 þarf `DEBUG = True` í `solhvorf/config.py`. Kort af heilli hæð er á mynd 19 (bls. 19) og biome-litir á mynd 18 (bls. 18) í `honnunarskjal.pdf`; þær eru vektormyndir sem aðallotan gat ekki skoðað (ákvörðun #1), svo litir Íshella og Grýluhellis eru aðeins bornir saman við töfluna í kafla 13.
- `[x]` `pytest` grænt: test_generator.py, test_fov.py, test_flow_field.py (250 próf alls).
- Athugasemd: í M2 og M3 er hliðið að Boss-sal opið og stiginn stendur í salnum (ákvörðun #16), svo hægt er að ganga allar þrjár hæðirnar. Sunna rennur ekki enn á svelli (M7).

## Ákvarðanir

| # | M | Hvað var óljóst | Hvað var valið | Hvers vegna | Kafli |
|---|---|---|---|---|---|
| 1 | öll | `Read` getur ekki teiknað síður úr `honnunarskjal.pdf` (pdftoppm vantar) og ekkert má setja upp utan verkefnisins. | Rastermyndirnar níu (forsíða, myndir 1, 5, 10, 12, 14, 16) eru dregnar úr PDF-skránni með zlib og pygame í `build/pdf/` (ekki í git). Vektormyndirnar (7, 8, 18, 19, 22–28) er ekki hægt að skoða; töflur DESIGN.md með sömu gildum eru notaðar í staðinn. Verklýsingar vísa í `build/pdf/*.png` í stað síðunúmera. | Eina leiðin innan fastra marka. Mynd 22 (HUD) notar sömu rastermynd og mynd 1. | 14, 15 |
| 2 | M1 | Flæðiritið í kafla 22 margfaldar accumulator með `time_scale`, en taflan um `RunState.update` segir að particles, Camera og PostFX haldi áfram í hit stop (þá fengi `update` ekkert kall). | `Game` stígur alltaf `FIXED_DT` í rauntíma; `RunState` margfaldar leikjahlutann (skref 2–7) með `time_scale` og keyrir skref 8 óskalað. | Uppfyllir bæði kafla 16 og töfluna í kafla 22 með minnstu breytingu. | 16, 22 |
| 3 | M1 | HubState, SettingsState, AchievementsState og StatsState verða ekki til fyrr en í M8/M9. | „Byrja“ fer beint í `RunState` og „Hætta í runi“ í aðalvalmynd þar til M8. Hnappar á skjái sem eru ekki til eru sýndir gráir og óvirkir. | Kafli 26 segir að „Byrja“ fari í prufuherbergi í M1. | 21, 26 |
| 4 | M1 | M1 þarf prufuherbergi og veggjaárekstur, en `Floor` er M2-klasi og `CollisionSystem` M4-klasi. | `Floor` verður til í lágmarksmynd í M1 (tiles, `is_wall`, `surface`) og fallið `move_circle` í `combat/collision.py`. Klasarnir klárast í M2 og M4. | Minnsta leiðin til að uppfylla „kemst ekki í gegnum veggi“ í M1 án þess að skrifa kóða sem er hent. | 20, 24, 26 |
| 5 | M1 | Hvar smoke-botinn á heima; hann er ekki í klasaritinu. | `solhvorf/smoke.py`, hluti af leyfðu `--smoke`-viðbótinni í CLAUDE.md. Hann býr til gervi-events sem fara í gegnum `InputManager`. | Prófar sömu inntaksleið og alvöru leikur. | CLAUDE.md |
| 6 | M1 | Telst 900 ms Dash cooldown frá upphafi eða lokum Dash? | Frá upphafi. | „Næsti Dash er í boði 900 ms síðar“ (kafli 26, M1). | 8, 26 |
| 7 | M1 | Hvar hitbox situr miðað við sprite („miðjaður við fætur“). | `pos` er miðja hitbox-hringsins; sprite er teiknað með neðri brún í `pos.y + radius`, miðjað í x. Sama regla fyrir allar verur. | Einföld regla sem setur hringinn við fæturna á 16, 24 og 48 px sprites. | 8 |
| 8 | M1 | Debug-takkar (F3, F5–F10) eru ekki í `KEYS` og kafli 23 má ekki breytast. | Skilgreindir sem fasti í `core/input.py`. | `InputManager` er eini staðurinn sem les lykla. | 7, 23, 27 |
| 9 | M1 | Sumar tölur í DESIGN.md eru ekki í kafla 23 (t.d. hreyfitaflan í kafla 15: 400 ms, 150 ms; eftirmyndir Dash 120 → 0 á 220 ms). | Nafngreindir fastar efst í einingunni sem notar þá, með tilvísun í kaflann. `config.py` er ekki breytt. | Kafli 23 fer óbreyttur í config.py. | 15, 16, 23 |
| 11 | M1 | Kafli 14 segir að (x, y) sé „akkerispunktur texta“ en ekki hvar á textanum. | Miðjaður texti er miðjaður um (x, y) lárétt og lóðrétt; hægrijafnaður hefur hægri brún í x og vinstrijafnaður vinstri brún, báðir miðjaðir lóðrétt um y. Hnappatexti er í stærð 24. | Einfaldasta samræmda reglan; wireframes (vektor) er ekki hægt að skoða, sjá #1. | 14 |
| 12 | M1 | Hvað gerist við afgang síðasta Dash-skrefsins (160 ms er 9.6 skref). | Dash fer nákvæmlega 64 px; afgangur skrefsins (um 6.7 ms) fer í venjulega göngu ef hreyfitakka er haldið. | Mýkri hreyfing; innan ± 1 px í prófinu. | 8 |
| 14 | M2 | Skref 6 í kortagerðinni: hvað ef botnlangar eru færri en fjórir, og „fjærstu fyrst“ miðað við hvað? | Sérherbergin (Elite, kista, rúnasteinn, Huldukonan, í þeirri röð) fara fyrst í botnlanga, raðað eftir graf-fjarlægð frá byrjun, fjærstu fyrst; ef botnlangar duga ekki fá þau fjærstu herbergin sem eftir eru. Elite-herbergið er aldrei skurðpunktur í grafinu (alltaf valfrjálst); annars er hæðinni hafnað. *Endurskoðað í M2-1:* ströng regla („aðeins botnlangar“) gekk aldrei upp í mælingu (0 af 1350 gröfum höfðu fjóra botnlanga). Um 30% sérherbergja lenda í botnlanga; kista, rúnasteinn og Huldukonan geta legið á aðalleið. | Næsta túlkun við skjalið sem skilar hæð; kafli 13 segir Elite valfrjálst. | 13 |
| 15 | M2 | `fallback_seed` er aðeins tryggt gilt í frumgerð höfundar, ekki í okkar útfærslu. | Eftir 200 misheppnaðar tilraunir byrjar leitin aftur frá `mix_seed(fallback_seed, biome)` og heldur áfram þar til hæð finnst. | Leikurinn má aldrei standa uppi án hæðar. | 13 |
| 16 | M2 | Hliðið krefst innsigla (M4) og stiginn birtist þegar Boss deyr (M6), en hvorugt er til í M2. | Í M2 og M3 er hliðið opið og stiginn stendur í miðjum Boss-sal; frá M4 þarf fjögur innsigli og frá M6 birtist stiginn þegar Boss deyr. Stiginn á 3. hæð fer í aðalvalmynd þar til VictoryState kemur í M7. | Þannig er hægt að ganga allar þrjár hæðirnar strax í M2. | 13, 26 |
| 17 | M2 | Hvað lokað hlið eða læst hurð stöðvar. | Lokað `Gate` stöðvar hreyfingu, sjónlínu og FlowField (tiles þess fara í `Floor.blocked`). | Ein regla á einum stað. | 13, 20 |
| 18 | M2 | Minimap er 216 × 132 með 3 px á tile, en hæðin er 80 × 48 tiles (240 × 144 px); litir herbergjategunda og stærð Tab-kortsins eru ekki gefin. | Minimap fylgir Sunnu, klemmt við jaðra hæðar og klippt við rammann. Litir: byrjun `text`, bardagi `text_dim`, Elite #F08A3C, kista `focus`, rúnasteinn `ok`, Huldukonan #3E6FB5, Boss #8A5CC2 (ekkert rautt: það er frátekið fyrir hættu). Tab-kortið er 8 px á tile, miðjað, yfir dimmu. | Næst töflunni í kafla 14 án þess að klippa herbergi af. | 14 |
| 19 | M2 | LightMap kemur í M3, en M2 á að sýna aðeins það sem er í sjónlínu. | Sjónlínumaski með 1 px á tile (í sjónlínu: full birta; séð áður: hálf; ókannað: svart) er margfaldaður yfir heiminn. LightMap tekur við honum í M3. | Uppfyllir viðmið M2 án þess að teikna tile fyrir tile í hverjum ramma. | 13, 15 |
| 20 | M2 | Smáatriði sem kafli 13 gefur ekki: nágrannar í FlowField, samhverfa í Fov, hvar sprungur, svell og bein lenda. | FlowField er BFS með 4 nágrönnum. Fov notar samhverfa shadowcasting. Sprungur (1 af hverjum 41), svell (reitir 5 × 4 þar sem (bx + by) mod 3 = 0) og bein (skraut, 1 af hverjum 30) eru aðeins á gólfi inni í herbergjum; engar sprungur í byrjunarherbergi. | Prófin í kafla 27 krefjast samhverfu og „lækkar um 1“. | 13, 27 |
| 21 | M2 | Bókstafleg kortagerð hafnaði of mörgu: 80 tilraunir að meðaltali og varahæðin notuð í 6% tilvika (skjalið: 13.3 og aldrei). | BSP klýfur stærsta reitinn sem hægt er að kljúfa, þvert á lengri hlið ef það gengur, annars á hinum ásnum. Báðar L-stefnur gangs eru reyndar áður en tenging er gefin upp á bátinn; spanning tree sleppir brún sem á engan gildan gang og tekur þá næstu. Tveir gangar mega deila dyrum (dyr eru samt alltaf nákvæmlega 2 tiles). Mælt á 3000 + 1800 seeds: 1.9 tilraunir að meðaltali, mest 10, varaleið aldrei notuð, 1.8 ms á hæð. | Engin regla kafla 13 er veikt; annars væru 6% hæða sama hæðin. | 13 |
| 22 | M2 | Hvernig núverandi herbergi er „fyllt“ á minimap. | Fyllingin er litur tegundar blandaður til hálfs við lit spjaldsins; útlínan í lit tegundar. | Mynd 1 sýnir dempaða gráa fyllingu; óblandaður litur byrjunarherbergis var skjannahvítur. | 14 |
| 13 | M1 | Hvað verður um afgang í accumulator þegar 5 skrefa hámarkinu er náð; hvað smoke gerir ef botinn velur „Hætta“. | Afganginum er hent (accumulator = 0). Smoke ræsir `RunState` aftur með sama seed og heldur áfram upp í N skref. | „Afgangi er hent“ (kafli 22); smoke á alltaf að keyra N skref. | 22, CLAUDE.md |
| 10 | M1 | Númer tile-tegunda eru hvergi skilgreind. | Í `world/floor.py`: `T_WALL = 0`, `T_FLOOR = 1`, `T_DOOR = 2`, `T_CRACK = 3`, `T_ICE = 4`, `T_BONES = 5`. Allt utan hæðar telst veggur. Ekkert sér „tóm“-tile: teikningin sleppir veggjum sem eru fjær gólfi en 2 tiles. | Þetta eru auðkenni, ekki tölur sem stýra spilun. | 13, 15 |

## Þekkt vandamál

| # | Lýsing | Hvað var reynt |
|---|---|---|

## Umhverfi

- Windows 11, Git Bash. Python 3.14.6 í `.venv` (`.venv/Scripts/python`); DESIGN.md biður um 3.12+.
- pygame-ce 2.5.8 og pytest 9.2.0 (pip sótti líka colorama, iniconfig, packaging, pluggy og pygments sem pytest þarf).
- git 2.54.0, nafn og netfang stillt.
- GitHub CLI 2.105.0 er innskráð en ekki á PATH í Git Bash: kallað með fullri slóð, `"/c/Program Files/GitHub CLI/gh.exe"`.
- Engu var sleppt í uppsetningunni.
- DESIGN.md var lesið í heild. Sprite-gridin í kafla 15 (línur 1264–2033) eru hrá gögn sem `coder` afritar óbreytt; aðallotan fór yfir sniðið og heitin 31, ekki hverja línu.
