# PROGRESS: SÓLHVÖRF

Minni sjálfvirku keyrslunnar. Lesið í upphafi lotu og eftir hverja samþjöppun samhengis.

## Lokaskýrsla

*Skrifuð þegar M9 er lokið eða keyrslan stöðvast samkvæmt reglu 11 í CLAUDE.md.*

## Staða

| Milestone | Heiti | Staða |
|---|---|---|
| M1 | Grunnur | lokið |
| M2 | Kort | lokið |
| M3 | Ljós | lokið |
| M4 | Bardagi | í vinnslu |
| M5 | Rúnir og sérherbergi | ekki byrjað |
| M6 | Fyrsti Boss og heil hæð | ekki byrjað |
| M7 | Biome 2 og 3 | ekki byrjað |
| M8 | Meta, vopn og vistun | ekki byrjað |
| M9 | Hljóð, achievements og fínpússun | ekki byrjað |

## Næsta skref

M1, M2 og M3 eru lokið (tags `m1`, `m2`, `m3`). M4 · Bardagi er skipt í fjögur verk sem `coder` vinnur í röð:

1. **M4-1 Kjarni og damage:** StateMachine, ObjectPool, SpatialHash, `compute_damage`, Actor (Player erfir frá honum: damage, i-frames 800 ms, knockback, dauði), árásarform og CollisionSystem, Projectile; test_damage.py, test_fsm.py (almenni hlutinn), test_collision.py, test_pool.py.
2. **M4-2 Óvinir:** Enemy, Draugur, Tilberi, Utilegumadur, Skuggabaldur; er-í-ljósi, +25% hraði og aðeins augu í myrkri, telegraphs; test_fsm.py (Draugur).
3. **M4-3 Atgeir og bardagi í leiknum:** Weapon, Atgeir, DamageNumbers, hit stop og `time_scale` í RunState (ákvörðun #2), FEEL-áhrif, drops, tunnur brotna, sprungur meiða, Blossi vankar.
4. **M4-4 Herbergi og Game over:** WaveDirector, læsing hurða, innsigli og hlið (ákvörðun #16: hliðið lokast nú þar til 4 innsigli eru brotin), Skuggabaldur eftir 8 s án lýsis, GameOverState, F5/F8, verur sofa utan herbergis Sunnu; test_spawner.py.

Svo hliðið (regla 8), commit „M4: Bardagi“, tag `m4`, push. Viðmiðunarmyndir: `build/pdf/p03_obj148_1280x720.png` (mynd 1: sveifla, damage-tala, rauð miðunarlína, augu í myrkri) og `build/pdf/p08_obj171_576x432.png` (augu utan ljóss).

Athugasemd til M4: vera sem byrjar inni í vegg festist á þeim ás í `move_circle`; hurðir mega því aðeins lokast þegar Sunna er komin inn á innra gólf herbergis.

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

### M3 · Ljós (hlið staðið: 341 próf græn, `--smoke 1800` skilar 0, skjámynd `build/screens/m3.png`)

- `[x]` Ljósradíus er 120 px við 100 lýsi, 76 px við 45 og 40 px við 0: `test_light_radius_values`, `test_starts_full_and_radius_matches` (test_lantern.py).
- `[x]` Skjárinn lítur út eins og mynd 5 (viðmiðið segir „mynd 6“, sjá ákvörðun #24): aðallota tók sýni úr mockup-myndunum og leiknum við 100 og 0 lýsi; gólf fjarri lampa er (24, 19, 37) í báðum og gólf 60 px frá Sunnu (62, 46, 59) á móti (65, 48, 60). Myndir: `build/screens/m3_1_oil100.png`, `m3_1_oil45.png`, `m3_1_oil0.png`.
- `[m]` Sama viðmið í alvöru glugga. **Skoða:** bera 1. hæð saman við mynd 5 á bls. 8 í `honnunarskjal.pdf` (hlýr hringur, dimmt fjólublátt umhverfi, glóandi sprungur). Með `DEBUG = True` í config.py breytir F7 lýsinu um +10 og Shift + F7 um −10.
- `[x]` Lýsi brennur 0.4 á sekúndu: `test_burns_04_per_second`, `test_full_lamp_lasts_250_seconds`. Lýsismælirinn blikkar undir 20: `test_hud_oil_bar`; borðinn „Lýsið er að klárast.“: `test_hud_banner_low_and_empty`.
- `[ ]` „Hljóðið heyrist einu sinni“ stenst ekki enn: ekkert hljóð er til fyrr en í M9. Atburðurinn `oil_low` er sendur nákvæmlega einu sinni (`test_oil_low_once_and_rearms`) og hljóðið `low_oil` tengist honum í M9.
- `[x]` Eldstæði kviknar með E fyrir 10 lýsi og lýsir 64 px; ljós fer ekki í gegnum veggi: `test_brazier_interact_costs_10_and_events`, `test_brazier_light_grows_over_300_ms`, `test_brazier_lights_only_in_sight_after_ignite`, `test_clipped_light_is_cached_and_clipped`, `test_run_lit_brazier_pixel_brighter_than_unlit` (test_light.py).
- `[x]` `is_lit()` skilar réttu innan radíuss, utan hans og á bak við vegg: `test_is_lit_radius_and_wall`, `test_no_lights_means_nothing_lit`, `test_run_all_lit_braziers_count_for_is_lit`.
- `[x]` Tunna gefur 30 lýsi; pickups sogast að Sunnu innan 40 px: `test_barrel_gives_30_oil_and_disappears`, `test_pickup_magnet_pulls_at_240_px_s`, `test_pickup_outside_magnet_does_not_move`, `test_pickup_taken_within_14_px_sends_event`, `test_run_spawn_pickups_apply_effects`.
- `[x]` F7 (debug) breytir lýsi um ±10: `test_f7_debug_oil`.
- `[x]` `pytest` grænt: test_lantern.py, test_light.py (341 próf alls).
- `[m]` HUD í alvöru glugga. **Skoða:** bera saman við mynd 22 á bls. 21 (einingar 1–9, 13 og 14; rúnir, innsigli og Boss-stika koma í M4–M6). Athugið að RMB-slotið sýnir „8“ en mockup-myndin „-8“ (mínusinn var ólæsilegur ofan á tákninu).
- Athugasemd: Blossi (Q) er kominn með ljós, kostnað og cooldown (ákvörðun #26); hann vankar ekki óvini fyrr en í M4. Pickups verða ekki til í leiknum fyrr en óvinir sleppa þeim í M4.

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
| 23 | M3 | `EventBus` er M4-klasi í kafla 20, en Lantern, Brazier og HUD (M3) tala saman í gegnum hann. | `EventBus` verður til í M3 (`core/events.py`), með `subscribe(event, fn, owner=None)` og `unsubscribe_owner(owner)` svo hlustendur runs hverfi þegar runið endar. | HUD á að hlusta á atburði en ekki spyrja leikinn í hverjum ramma (kafli 14). | 14, 20 |
| 24 | M3 | Viðmið M3 vísar í „mynd 6“, sem er stöðurit leikmanns. | Átt er við mynd 5 (sama herbergi við 100, 45 og 0 lýsi). | Taflan í CLAUDE.md og myndatextinn í kafla 8. | 8, 26 |
| 25 | M3 | Hvaða ljós telja í `is_lit` og hvernig ljós stöðvast við veggi. | `is_lit` telur lampann, logandi eldstæði og Blossa (síðar Ljósör og Glóðarstein). Glóandi sprungur og rúnasteinn eru aðeins útlit. Lampinn notar sjónlínu Sunnu; hvert kyrrstætt ljós á sína eigin sjónlínu (Fov frá sínu tile) og geislamynd þess er klippt við hana. `LightMap.apply(surf, offset)` fær sjónlínuna í gegnum `set_visibility` í stað þess að fá `visible` og `seen` í hverjum ramma. | „Í ljósi er punktur sem er innan radíuss frá ljósi og í sjónlínu frá því“ (kafli 8); maskinn er aðeins endurbyggður þegar sjónlína breytist. | 8, 15, 20 |
| 26 | M3 | Í hvaða milestone Blossi verður til (hvorki nefndur í M3 né M4). | Ljós, kostnaður, cooldown og útlit Blossa koma í M3; áhrif á óvini (vank o.fl.) og hit stop í M4. | Kafli 8: ljóskerfið á að vera tilbúið og skemmtilegt áður en fyrsti óvinurinn er forritaður. | 8, 26 |
| 27 | M3 | Atburðir sem vantar í töfluna í kafla 20 (HUD má ekki spyrja um stöðu; hljóð við lágt lýsi kemur í M9). | Viðbótaratburðir: `oil_low` og `oil_empty` (einu sinni þegar farið er undir 20 og í 0), `dash_used` (með `cooldown_ms`); `flare_used` fær líka `cooldown_ms`. HUD keyrir eigin niðurtalningu fyrir slots. Hljóðið `low_oil` tengist `oil_low` í M9. | Tölfræðin `dashes` þarf hvort eð er Dash-atburð. | 14, 18, 20 |
| 28 | M3 | Lyklar `FEEL` í config eru íslenskur texti („Blossi“, „Eldstæði kviknar“), en íslenskur texti má ekki vera í kóða utan strings.py. | `strings.FEEL_KEYS` varpar enskum heitum (flare, ignite, …) á lyklana; kóðinn notar `FEEL[strings.FEEL_KEYS["flare"]]`. | Kafli 23 fer óbreyttur í config.py. | 16, 23 |
| 29 | M3 | Litlir einkahjálparklasar utan klasanna 93 (`Light`-færslan í lighting.py, undantekningin `_Reject` í generator.py). | Leyfðir sem útfærsluatriði innan einingar; þeir eru ekki hluti af arkitektúrnum. | Klasaritið lýsir arkitektúr, ekki hverri gagnafærslu. | 20 |
| 30 | M3 | Kafli 13 segir að reykur 3. hæðar stígi „frá eldstæðum“, en þar logar ekkert eldstæði í byrjun; keilubreidd og fall sumra agnaforskrifta er ekki gefið. | Ambient-agnir dreifast um alla sýnina í öllum biome (hraun: upp 12 px/s; ís: á ská niður 20 px/s; hellir: upp 8 px/s). Ógefin gildi (dash 90° keila, petrify 120° niður, pickup 60° að marki, boss_death í þremur 50 agna bylgjum) eru nafngreindir fastar í particles.py. | „Aðeins innan skjás“ (kafli 16) gildir um ambient; annars sæist enginn reykur á 3. hæð. | 13, 16 |
| 31 | M3 | Hvernig fade milli skjáa (250 ms í svart og til baka) fer saman við fixed timestep og próf. | Fade er eingöngu sjónrænt: skipt er um state strax og `PostFX` teiknar mynd af gamla skjánum sem dofnar í svart og svo svart sem dofnar burt. `Game` á eitt `PostFX` fyrir fade; `RunState` annað fyrir blossa og vignette. Vignette við lágt lýsi er í `danger`-lit og vex línulega frá 20 lýsi niður í 0. | Rökfræðin bíður aldrei eftir teikningu; rautt er leyft fyrir lágt lýsi (kafli 14). | 14, 15 |
| 32 | M3 | Hve sterkt vignette við lágt lýsi á að vera (ekki í skjalinu). | Dauft: mesta alpha 70 við jaðar og byrjar við 75% frá miðju. | Mynd 5 sýnir hreina mynd jafnvel við 0 lýsi; fyrri útgáfa (alpha 120 frá 60%) lagði rauða móðu yfir hálfan skjáinn við 13 lýsi. | 14, 15 |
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
