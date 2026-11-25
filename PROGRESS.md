# PROGRESS: SÓLHVÖRF

Minni sjálfvirku keyrslunnar. Lesið í upphafi lotu og eftir hverja samþjöppun samhengis.

## Lokaskýrsla

*Skrifuð þegar M9 er lokið eða keyrslan stöðvast samkvæmt reglu 11 í CLAUDE.md.*

## Staða

| Milestone | Heiti | Staða |
|---|---|---|
| M1 | Grunnur | lokið |
| M2 | Kort | í vinnslu |
| M3 | Ljós | ekki byrjað |
| M4 | Bardagi | ekki byrjað |
| M5 | Rúnir og sérherbergi | ekki byrjað |
| M6 | Fyrsti Boss og heil hæð | ekki byrjað |
| M7 | Biome 2 og 3 | ekki byrjað |
| M8 | Meta, vopn og vistun | ekki byrjað |
| M9 | Hljóð, achievements og fínpússun | ekki byrjað |

## Næsta skref

M1 er lokið (commit „M1: Grunnur“, tag `m1`). M2 · Kort er skipt í tvö verk sem `coder` vinnur í röð:

1. **M2-1 Rökfræði kortsins:** `core/rng.py` (mix_seed), Biome, Room, Floor (heill), FloorGenerator, Fov, FlowField, RunContext; test_generator.py, test_fov.py, test_flow_field.py.
2. **M2-2 Samþætting og teikning:** Prop, Stairs, Gate, Minimap, sjónlínumaski í Renderer, útlit dyra/sprungna/svells/beina, RunState með alvöru hæð, Tab-kort, F6, stórt kort í pásu.

Svo hliðið (regla 8), commit „M2: Kort“, tag `m2`, push.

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
