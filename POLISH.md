# POLISH.md · Áætlun áfanga 2

Markmið (úr `goal.txt`), í forgangsröð: **(A)** útlit og animation, **(B)** game feel og effects, **(C)** meira efni. Reglur: `CLAUDE.md`. Staða og ákvarðanir: `PROGRESS.md`, „Áfangi 2“. Mest 6 bylgjur; 3–5 `coder`-agentar samtímis í hverri.

## 1. Úttekt (grunnlína `v1`)

Senumyndir: `python main.py --scenes build/screens/scenes/v1` (46 senur með föstum seed, yfirlitsblöð og ræmur). Bornar saman við mockup-myndirnar í `build/pdf/` og við það sem fullunninn pixel-art leikur lítur út fyrir að vera. Leikurinn stenst mockup-myndirnar nú þegar; þær eru frumgerð. Það sem er veikast, raðað eftir því hve mikið það dregur leikinn niður:

| # | Veikleiki | Sést í senum | Hvað vantar |
|---|---|---|---|
| U1 | **Engin hreyfing.** Sunna er eins í öllum 8 römmum gönguræmunnar (1 px hopp sést ekki); óvinir renna; árás óvinar er hringur og hvítt blikk; dauði er fade. | `walk_strip`, `enemy_strip`, `death_strip`, `swing_strip` | Göngulota, aðdragandi og stökk í árás, squash og stretch, dauðahreyfing; Bossar sem anda og stíga. |
| U2 | **Heimurinn er flatur og tómur.** Gólf er einn dökkur litur með daufum reitum; veggir eru þunnar útlínur; herbergi innihalda aðeins leikhluti; sérherbergi eru hlutur í tómum kassa; þrír fjórðu skjásins eru svartir. | `start_b1`, `fight_b1`–`b3`, `rune_room`, `chest_room`, `merchant_room`, `corridor_b1` | Veggir með framhlið og dýpt, skuggar við veggi, gólfskraut eftir biome, skraut á veggjum og í hornum, sérkenni hvers sérherbergis. |
| U3 | **Ljósið er einn mjúkur blettur.** Enginn bjarmi af logum, hraunsprungur varla glóa, engin stemning í myrkrinu, ekkert á hreyfingu í loftinu. | `fight_b1`, `lowoil_b1`, `dark_b1`, `boss_*` | Bjarmi (halo) á logum og lampa, lifandi logar, glóð og snjór í lofti, púls í hrauni, glampar á ís. |
| U4 | **Áhrif eru í lágmarki.** Sveifla er hvítur bogi; högg er tala; Dash er þrjár afritsmyndir; Blossi er hringur og punktar; dauði Boss er punktaský. | `fight_b1`, `flare_b1`, `dash_b1`, `boss_death`, `weapon_*` | Neistar, ryk, höggbylgjur, slóðir, brot, spor og ummerki sem sitja eftir. |
| U5 | **Bossar eru kyrrar myndir í tómum sal.** Innkoma er textaborði; salirnir þrír eru eins og stór herbergi; fasaskipti og dauði sjást varla. | `boss_natttroll_intro`, `boss_natttroll`, `boss_jolakottur`, `boss_gryla`, `boss_gryla_dark`, `boss_death` | Innkoma sem atriði, salur með sérkenni, sýnileg fasaskipti, dauði sem endir. |
| U6 | **Baðstofan er brúnn kassi** með þremur myndum. | `hub` | Húsgögn, eldur sem logar, Amma sem prjónar, hlýja. |
| U7 | **Valmyndir og spjöld eru sléttir rétthyrningar.** Aðalvalmyndin er fallegust en hreyfist ekki; rúnaspjöld, búð, pása, Game over og sigur eru töflur á dökkum fleti. | `menu`, `menu_strip`, `rune_choice`, `merchant`, `pause`, `game_over`, `victory` | Hreyfing í bakgrunni, rammar með skrauti, spjöld sem koma inn, sólarupprás sem er verðlaun. |
| U8 | **HUD er nytjahlutur.** Ekkert bregst við: hjarta hverfur bara, silfur hoppar í nýja tölu. | allar spilunarsenur | Viðbrögð við breytingum (án þess að breyta kyrrstöðuútliti sem próf festa). |
| U9 | **Lítið að uppgötva.** Hvert run hefur sömu 9 óvinategundir og sömu fjögur sérherbergi; ekkert óvænt gerist. | – | Nýir óvinir, atburðir úr þjóðtrú, afbrigði herbergja. |

Grunnlína afkasta: `--benchmark --headless` 4.80 ms meðalrammi (mörk 16.6 ms). Markmið áfanga 2: aldrei yfir 10 ms, svo svigrúm sé á hægari vélum.

## 2. Tækni sem pakkarnir deila

**Viðbætur (`solhvorf/addons/`).** Sjónræn kerfi eru sjálfstæðar einingar sem leikurinn finnur sjálfur, svo pakki er oftast aðeins nýjar skrár og hægt að taka hann til baka með því að eyða þeim. `P01` smíðar þetta; aðrir pakkar skrifa á móti viðmótinu:

```python
# solhvorf/addons/__init__.py
class Addon:
    order = 100                               # röð viðbóta (lægri fyrst; svo eftir nafni einingar)
    def __init__(self, run): self.run = run   # RunState: floor, biome, player, enemies, props, braziers, camera,
                                              # lightmap, particles, bus (EventBus), ctx, game (assets, audio), floor_image
    def on_enter(self): ...                   # í lok RunState.enter (skrá hlustendur með owner=self)
    def on_floor(self): ...                   # í lok hvers load_floor (ný hæð komin)
    def on_exit(self): ...                    # í RunState.exit (bus.unsubscribe_owner(self))
    def update(self, dt): ...                 # hvert leikskref, sköluð dt (stoppar í hit stop)
    def update_always(self, dt): ...          # hvert skref með rauntíma
    def modify_stat(self, name, value): return value   # síðast í stat-keðjunni á undan vopni
    def add_lights(self, lightmap): ...       # milli lightmap.begin og teikningar; aðeins kind utan LIT_KINDS
    def bake_floor(self, surf): ...           # einu sinni per hæð: teikna varanlegt á run.floor_image (afrit gólfmyndar)
    def draw_floor(self, surf, cam, alpha): ...      # eftir gólf, á undan verum (lýst af ljósi)
    def draw_over(self, surf, cam, alpha): ...       # eftir verum, á undan ljósi
    def draw_emissive(self, surf, cam, alpha): ...   # emissive-lag (ADD), á undan ögnum
    def draw_screen(self, surf): ...                 # 1280 × 720, eftir skölun, á undan HUD
ADDON = MinnAddon                             # hver eining í solhvorf/addons/ flytur út einn klasa undir nafninu ADDON
```

`cam` er `(ox, oy)` eins og í `Renderer`. Viðbætur nota ALDREI `run.rng` (slembiröð spilunar); þær búa til eigin `random.Random` úr `run.ctx.seed` og númeri hæðar. Þær úthluta ekki yfirborðum í hverjum ramma (cache). Þær mega ekki breyta spilun nema pakkinn sé efnispakki. `run.floor_image` er afrit gólfmyndarinnar sem `Renderer` teiknar í stað `floor.surface`; `floor.surface` og `AssetFactory.floor_surface` eru óbreytt.

**Aukasprites.** `EXTRA_SPRITES` í `sprites.py` (sama textasnið; stærðir frjálsar; `SPRITES` óbreytt). `AssetFactory.sprite(name, …, outline=True)` finnur nöfn í báðum. Meðan bylgja stendur geymir pakki sín grid í eigin einingu (`GRIDS = {...}`) og samsetningin færir þau í kafla pakkans í `sprites.py`.

**Senur.** Hver pakki bætir við senum fyrir sitt efni í nýrri skrá, `solhvorf/scenes/pNN_<heiti>.py`. Senur sem eru til breytast ekki.

**Sameiginlegar skrár og commit per pakka.** `config.py`, `strings.py` og `sprites.py` fá einn kafla per pakka, afmarkaðan með akkerislínum (`# ── Áfangi 2 · PNN ──`). Í lok bylgju setur einn `coder` (samsetning) fyrst inn akkeri allra pakka bylgjunnar og svo kafla hvers pakka í röð, og afritar eftir hvert skref sameiginlegu skrárnar í `build/integration/w<n>/<skref>/`, svo aðallotan geti committað hvern pakka sér með sínum hluta.

**Próf.** Hver pakki á `tests/test_pNN_<heiti>.py`. Prófunarskrár sem eru til eru ekki snertar.

## 3. Verkpakkar

Hver pakki: markmið · skrár sem hann EINN má breyta í sinni bylgju · viðmið (V) sem staðfest eru með prófi (P), senu (S) eða benchmark (B). Öll viðmið fela í sér: öll eldri próf græn og `--benchmark --headless` ≤ 16.6 ms.

### Bylgja 1 · Grunnur og stærstu sjónrænu stökkin (A)

**P01 · Undirstaða: viðbætur, teiknilög og aukasprites** (U2–U5 byggja á þessu)
Skrár: `solhvorf/addons/__init__.py`, `render/renderer.py`, `states/run.py`, `render/assets.py`, `sprites.py` (aðeins `EXTRA_SPRITES` og akkeri), `config.py` og `strings.py` (aðeins akkeri), `tests/test_p01_addons.py`.
V: viðmótið í kafla 2 nákvæmlega (P: röð króka, `discover`, `modify_stat`, `bake_floor` einu sinni per hæð; villa í viðbót er ekki gleypt heldur kemur fram, svo `--smoke` skili 1); án viðbóta eru ALLAR senur bæti-fyrir-bæti eins og `v1` (S: `--scenes-compare` sýnir 0 breyttar); benchmark innan 0.3 ms frá grunnlínu (B).

**P02 · Hreyfimyndir vera** (U1)
Skrár: `render/anim.py`, `entities/entity.py`, `entities/actor.py`, `entities/player.py`, `entities/enemies/base.py`, `entities/bosses/base.py`, `scenes/p02_anim.py`, `tests/test_p02_anim.py`.
Sunna: göngulota (fætur til skiptis), halli í hreyfiátt, teygja í Dash, framstökk í árás, kremja við högg. Óvinir, almennt eftir FSM-stöðu og hreyfistíl tegundar (svif, ganga, skrið, stökk): andardráttur, ganga, aðdragandi (hnipra sig, titra), árás (stökk fram), vankaður (riða), dauði (kremjast og leysast upp). Bossar: þungur andardráttur og skref. Augu fylgja líkamanum. Aðeins útlit: hitbox, staða og tímasetningar óbreytt.
V: í `walk_strip` eru minnst 4 ólíkir rammar af 8 og fætur skiptast á (P+S); `enemy_strip` sýnir aðdraganda og stökk (S); `death_strip` sýnir kremju (S); óupplýstur óvinur teiknar áfram ekkert og aðeins augu á emissive (P); engin ný yfirborð per ramma eftir upphitun (P: cache-stærð stöðug); B ≤ grunnlína + 1.5 ms.

**P03 · Dýpt og skraut hæða** (U2)
Skrár: `addons/detail.py`, `scenes/p03_detail.py`, `tests/test_p03_detail.py`.
Bakað einu sinni per hæð í `bake_floor`: veggir með framhlið (stuðlaberg í Hraunhellum, ísblokkir í Íshellum, hlaðið grjót og timbur í Grýluhelli), ljós brún efst og skuggi á gólfi undir vegg; gólfskraut í klösum eftir biome (sprungur, möl og glóð; hrím, snjóskaflar og ískristallar; hálmur, sót og bein); skraut á veggjum og í hornum sem ekki lokar leið (dropasteinar, rætur, kóngulóarvefir, keðjur og krókar, grýlukerti); sérkenni sérherbergja (rúnahringur ristur í gólf við rúnasteininn, hálmur og mynt við kistuna, ábreiða og varningur hjá Huldukonunni, klóför í Elite-herbergi, merki í Boss-sal). Endurtakanlegt eftir seed og hæð.
V: `fight_b1/b2/b3`, `start_b1`, `rune_room`, `chest_room`, `merchant_room`, `corridor_b1` sýna veggi með dýpt og skraut, og herbergin þrjú í `fight_*` eru greinilega hvert úr sínu biome (S); sama seed gefur sömu mynd (P); ekkert skraut á dyra-tile né þar sem það felur hættu (sprungur, svell) (P); prufuherbergið er óbreytt (P); bökun < 150 ms per hæð (P); B ≤ grunnlína + 0.3 ms.

**P04 · Aðalvalmynd og stíll viðmóts** (U7)
Skrár: `states/main_menu.py`, `ui/widgets.py`, `states/boot.py`, `scenes/p04_menu.py`, `tests/test_p04_menu.py`.
Norðurljós sem bylgjast, stjörnur sem tindra, snjór sem fellur, fjöll í lögum með móðu, sólarbjarmi sem púlsar, titill með bjarma og rúnaskrauti; hnappar og spjöld með ramma, hornskrauti og fókusbjarma (sama stíll á öllum skjám í gegnum `draw_panel` og `Button`); hnappur bregst við vali.
V: `menu_strip` sýnir hreyfingu milli ramma (P+S); `menu`, `settings`, `pause`, `rune_choice`, `merchant`, `hub_amma` sýna nýja stílinn (S); röð og hnit hnappa og öll pixlapróf valmynda standast (P); teikning aðalvalmyndar < 2.5 ms per ramma (P).

**P05 · Baðstofan** (U6)
Skrár: `states/hub.py`, `scenes/p05_hub.py`, `tests/test_p05_hub.py`.
Timburgólf og þiljaðir veggir, rúm með ábreiðu, rokkur, borð og kollar, hillur, gluggi með norðurljósum, eldstæði sem logar og varpar flöktandi birtu, Amma sem prjónar (hreyfing), köttur sem sefur við eldinn; hlutirnir þrír (Amma, kista, dyr) auðþekktir.
V: `hub` sýnir fullbúna baðstofu (S); ræma `hub_strip` sýnir eld og prjóna á hreyfingu (S+P); hnit Ömmu, kistu, dyra, elds og byrjunarstaðar og 22 px ábendingar óbreytt; Sunna kemst að öllu (P).

### Bylgja 2 · Ljós, áhrif og tilfinning (A og B)

**P06 · Áhrifakerfi (VFX)** (U4)
Skrár: `addons/vfx.py`, `scenes/p06_vfx.py`, `tests/test_p06_vfx.py`.
Atburðadrifin, pooluð áhrif (ekki agnakerfið): neistar og höggbylgja þegar árás hittir (stærri við crit), sveifluslóð vopna, ryk við Dash, lendingu og göngu, dauðaáhrif eftir tegund (reykur, brot, vofa sem leysist upp), spawn-hvirfill, glit þegar pickup er tekinn, hringur þegar eldstæði kviknar, höggbylgja Blossa, tunna sem brotnar, kista sem opnast (mynt sem þeytist), innsigli sem brotnar.
V: `fight_b1`, `flare_b1`, `dash_b1`, `weapon_*` og ný ræma `hit_strip` sýna áhrifin (S); hver atburður býr til rétt áhrif og fjöldi er aldrei yfir pool (P); ekkert teiknað þegar ekkert er í gangi (P); B ≤ + 1.0 ms.

**P07 · Ljós og andrúmsloft** (U3)
Skrár: `addons/atmosphere.py`, `scenes/p07_atmosphere.py`, `tests/test_p07_atmosphere.py`.
Bjarmi (halo) á lampa Sunnu, eldstæðum og skotum; lifandi logar; hraunsprungur sem púlsa og gefa frá sér glóð; snjókorn og ísglampar í Íshellum; sót og kertaljós í Grýluhelli; ryk í ljósinu; lampinn flöktir og sótar þegar lýsið er að klárast; þokuslæður við jaðar ljóssins.
V: `fight_b1/b2/b3`, `lowoil_b1`, `dark_b1`, `boss_*` sýna bjarma og loft á hreyfingu, og biome eru auðþekkt á andrúmsloftinu einu (S); ræma `atmo_strip` sýnir hreyfingu (S+P); ambient og `LightMap.apply` óbreytt (P); B ≤ + 1.0 ms.

**P08 · Spor og ummerki** (U4)
Skrár: `addons/decals.py`, `scenes/p08_decals.py`, `tests/test_p08_decals.py`.
Varanleg ummerki teiknuð á `run.floor_image` þegar atburður gerist: sviðablettir (Blossi, sprengingar), aska eða bein þar sem óvinur deyr, sprungur eftir hramm og grjót Nátttröllsins, klóför Jólakattarins, spor Sunnu í snjó (Íshellar) og sóti; brot úr tunnum og kistum.
V: ný sena `aftermath_b1` (herbergi eftir bardaga) er sýnilega „notað“ (S); hvert ummerki er teiknað einu sinni (P: enginn kostnaður per ramma, B ≤ + 0.1 ms); hámarksfjöldi virtur; hverfa með hæðinni (P).

**P09 · Myndavél og þungi** (U4)
Skrár: `core/camera.py`, `scenes/p09_camera.py`, `tests/test_p09_camera.py` (og krókur í `states/run.py` í gegnum samsetningu ef þarf).
Myndavél sem horfir örlítið fram á við í miðunarátt, mjúk eftirfylgd, bakslag í höggstefnu, kippur við Dash, hæg færsla að Boss í innkomu og til baka.
V: öll myndavélarpróf sem eru til standast (P); miðun músar hittir áfram rétt (P); ný próf á framsýn (mest 24 px) og bakslag; `screen_shake` stillingin skalar líka bakslag (P).

**P10 · HUD og skjááhrif** (U8)
Skrár: `ui/hud.py`, `ui/minimap.py`, `render/fx.py`, `scenes/p10_hud.py`, `tests/test_p10_hud.py`.
Hjarta sem brotnar þegar líf tapast, lýsisstika með draug (seinkuð lækkun) og glampa við áfyllingu, silfur sem telur upp, slot sem blikkar þegar það er tilbúið, rúna-slot sem smellur inn, Boss-stika með seinkuðum skaða og fyllingu í innkomu, borðar sem renna inn, innsigli sem brotnar; skjár: stefnuvísandi roði við högg, hjartsláttur á jaðri við 1 líf.
V: kyrrstöðuútlit allra festra svæða óbreytt (P: öll HUD-próf sem eru til); ræma `hud_strip` sýnir viðbrögð (S+P); PostFX án virkra áhrifa er identity (P).

### Bylgja 3 · Bossar sem sýning og skjáir leiksins (A og B)

**P11 · Nátttröllið sem atriði** (U5)
Skrár: `entities/bosses/natttroll.py` (aðeins teikning og áhrif; mynstur, tölur og tímar óbreytt), `addons/show_natttroll.py`, `scenes/p11_natttroll.py`, `tests/test_p11_natttroll.py`.
Salur: súlur og hrun í hornum, rifa í lofti. Innkoma: grjót hrynur, augu kvikna. Hrammur: höggbylgja og sprungur; grjót: vaxandi skuggi og ryk; áhlaup: rykslóð. Dagar uppi: steinn breiðist yfir hann í ljósgeisla. Fasaskipti: öskur sem bylgja. Dauði: molnar í grjóthrúgu sem situr eftir.

**P12 · Jólakötturinn sem atriði** (U5)
Skrár: `entities/bosses/jolakottur.py` (aðeins teikning og áhrif), `addons/show_jolakottur.py`, `scenes/p12_jolakottur.py`, `tests/test_p12_jolakottur.py`.
Salur: snjóskaflar, risaloppuför, grýlukerti. Augu sem skilja eftir slóð í myrkri; stökk sem strik; klór sem rífur gólfið; hvæs sem bylgja sem feykir snjó; eldstæði sem flökta þegar hann slekkur. Dauði: leysist upp í skafrenning.

**P13 · Grýla sem atriði** (U5)
Skrár: `entities/bosses/gryla.py` (aðeins teikning og áhrif), `addons/show_gryla.py`, `scenes/p13_gryla.py`, `tests/test_p13_gryla.py`.
Salur: pottur sem kraumar með grænum bjarma, pokar, bein. Pokinn sem sveiflast með boga; ausur sem þeytast með slóð; Myrkrið sem skríður inn frá jöðrum með fálmurum og hörfar þegar eldstæði kviknar; vönkuð: ljósið brýst inn. Dauði: sólargeisli brýtur þakið.

**P14 · Rammi Boss-bardaga og lokaskjáir** (U5, U7)
Skrár: `addons/boss_frame.py`, `states/victory.py`, `states/game_over.py`, `scenes/p14_bossframe.py`, `tests/test_p14_bossframe.py`.
Innkoma: svartar rendur (letterbox), nafnspjald með skrauti. Fasaskipti: frysting, hvítt leiftur og hringbylgja. Dauði Boss: röð sprenginga, ljós sem springur út. Sigur: sólarupprás í lögum (ský, geislar, fjöll sem lýsast, Sunna og Amma á hlaðinu); Game over: lampinn slokknar, reykur, yfirlit sem kemur inn lið fyrir lið.

**P15 · Rúnaval, búð og pása** (U7)
Skrár: `states/rune_choice.py`, `states/merchant.py`, `states/pause.py`, `ui/glyphs.py`, `scenes/p15_screens.py`, `tests/test_p15_screens.py`.
Rúnaspjöld sem snúast inn hvert af öðru, tákn sem glóir í lit rarity, rammi eftir rarity; valið spjald lyftist og hin hverfa; búð með Huldukonunni teiknaðri og varningi; pása með korti í ramma og rúnalista með táknum.

V (P11–P15): senurnar `boss_*`, `victory`, `game_over`, `rune_choice`, `merchant`, `pause` og nýjar ræmur (`intro_strip`, `phase_strip`, `bossdeath_strip`, `sunrise_strip`, `cards_strip`) sýna atriðin (S); öll Boss-próf (HP, mynstur, vægi, tímar, nafnspjaldstímar, texti) og skjápróf standast (P); B ≤ + 1.0 ms samtals.

### Bylgja 4 · Meira efni I (C)

**P16 · Atburðir úr þjóðtrú** (U9)
Skrár: `world/events.py`, `states/event.py`, `addons/events.py`, `scenes/p16_events.py`, `tests/test_p16_events.py`.
Einn atburður á hæð, á lausum stað í herbergi (eigin slembiröð), með valspjaldi (2–3 kostir): **Álfasteinn** (leggja silfur á steininn og fá blessun; ráðast á hann og fá bölvun), **Haugaeldur** (blár logi yfir haug: grafa eftir silfri og vekja kannski Haugbúa), **Krummi** (gefa hrafninum: hann sýnir kortið og launar seinna), **Dvergasteinn** (dvergur brýnir vopnið gegn silfri: +damage út hæðina), **Draugaljós** (elta hrævareld að felustað eða í fyrirsát).

**P17 · Nýir óvinir I: Útburður og Sending** (U9)
Skrár: `entities/enemies/utburdur.py`, `entities/enemies/sending.py`, `entities/enemies/__init__.py`, `scenes/p17_enemies.py`, `tests/test_p17_enemies.py`.
**Útburður** (1. hæð, í pool): skríður; vælið (hringur með viðvörun) gerir ekkert damage en dofnar lampann (minni radíus um stund). **Sending** (í atburðum og fyrirsátum): send af galdramanni og finnur þig alltaf: fer í gegnum veggi; deyr við eitt högg; 1 damage.

**P18 · Nýir óvinir II: Haugbúi og Gluggagægir** (U9)
Skrár: `entities/enemies/haugbui.py`, `entities/enemies/gluggagaegir.py`, `scenes/p18_enemies.py`, `tests/test_p18_enemies.py`.
**Haugbúi** (atburðurinn Haugaeldur og kistuherbergi): ver fé sitt og fer aldrei langt frá haugnum; þungt högg (2 damage) með löngum aðdraganda; mikið silfur. **Gluggagægir** (3. hæð, atburður): hreyfist aðeins þegar hann er utan ljóss.

**P19 · Herbergisbragur** (U9)
Skrár: `world/moods.py`, `addons/moods.py`, `scenes/p19_moods.py`, `tests/test_p19_moods.py`.
Sum bardagaherbergi fá sérkenni (eigin slembiröð, mest eitt á hæð í fyrstu): **Hrunhætta** (dropasteinar falla með viðvörun), **Glóðagos** (hraunsprungur gjósa með viðvörun), **Skafrenningur** (sjónsvið styttist í hviðum), **Kertaljós** (mörg lítil ljós sem óvinir slökkva).

V (P16–P19): hver ný vera hefur eina reglu úr þjóðtrú, gerir 1 eða 2 damage og hefur viðvörun (P); nýjar tölur í `config.py`, texti í `strings.py`, grid í `EXTRA_SPRITES` (P); pool 2 og 3, Elite og öll próf sem eru til óbreytt; `--smoke` 30000 skilar 0 og 20000 skrefa þekjuprófið stenst; nýjar senur sýna hvert atriði (S).

### Bylgja 5 · Meira efni II og eftirfylgni (C, og það sem hliðin leiða í ljós)

**P20 · Galdrastafir** (U9): nýr flokkur hluta í runi (ekki rúnir): 6 stafir með eina reglu hver, fást úr atburðum og hjá Haugbúa; sýndir í HUD utan festra svæða; í gegnum `modify_stat` og atburði. Skrár: `world/staves.py`, `addons/staves.py`, senur og próf.
**P21 · Fleiri atburðir og fylgja** (U9): **Fylgja** (dýr sem fylgir Sunnu út hæðina og varar við óvinum í myrkri), **Óskasteinn**, **Rauðskinna** (galdrabók: velja staf gegn líf). Skrár: nýjar einingar í `world/` og `addons/`.
**P22 · Þorgeirsboli** (U9): valfrjáls áskorun á 2. eða 3. hæð (heyrist baula): dregur húðina á eftir sér sem slóð sem hægir; áhlaup með viðvörun; verðlaun stafur. Skrár: `entities/enemies/thorgeirsboli.py`, viðbót, senur, próf.
**P23 · Hljóð fyrir nýtt efni og áhrif** (B): nýir atburðir fá hljóð sem eru til (engin ný id); Boss-lag og drón bregðast við fasaskiptum. Skrár: `audio/audio.py`.
**P24 · Lagfæringar úr hliðum bylgna 1–4**: það sem samanburðarmyndir sýna að sé enn veikt.

### Bylgja 6 · Fínpússun og samræming

*(Endurmetið fyrir bylgjuna, ákvörðun A12 í `PROGRESS.md`: P25 varð „skjáirnir sem eftir eru“, P26 mælir raunverulega spilun með öllum viðbótum óháð benchmark, og P28 varð lagfæringar eftir mælingu P27.)* **P25 · Samræming útlits**: yfirferð á öllum senum: litir, bil, læsileiki, hættur sjást alltaf gegnum áhrif (rautt er aldrei falið). **P26 · Afköst**: prófíll og fínstilling ef benchmark er yfir 10 ms. **P27 · Jafnvægi nýs efnis**: tíðni atburða, styrkur nýrra óvina, með bot-mælingu (`build/balance/probe.py`). **P28 · Það sem út af stendur** úr „Ekki gert“ ef tími vinnst til.

## 4. Bylgjur og staða

| Bylgja | Pakkar | Tag | Staða |
|---|---|---|---|
| 1 | P01, P02, P03, P04, P05 | `p1` | lokið: allir pakkar samþykktir; 1470 próf, benchmark 5.38 ms |
| 2 | P06, P07, P08, P09, P10 | `p2` | lokið: allir pakkar samþykktir; 1601 próf, benchmark 5.76 ms |
| 3 | P11, P12, P13, P14, P15 | `p3` | lokið: allir pakkar samþykktir; 1689 próf, benchmark 5.76 ms |
| 4 | P16, P17, P18, P19, P24a (eftirfylgni við P03: gólf og veggir) | `p4` | lokið: allir pakkar samþykktir (P17 og P18 eftir eina leiðréttingu); 1870 próf, benchmark 5.79 ms |
| 5 | P20, P21 (Fylgja og Óskasteinn), P22, P24b (eftirfylgni áhrifa og ljóss); P23 fellur niður | `p5` | lokið: allir pakkar samþykktir; 2019 próf, benchmark 5.88 ms |
| 6 | P25 (skjáirnir sem eftir eru), P26 (afköst), P27 (jafnvægi nýs efnis), P28 (lagfæringar eftir mælingu P27: fjórir gallar og laun Krumma) | `p6` | lokið: allir pakkar samþykktir (samsetning eftir eina leiðréttingu); 2183 próf, benchmark 5.71 ms |

**Áætluninni er lokið** (tag `v2`): sex bylgjur, 28 pakkar, enginn tekinn til baka. Lokaskýrslan er efst í `PROGRESS.md` og allt sem bættist við er í „Viðauka: Áfangi 2“ í `DESIGN.md`.

Pakkar í bylgjum 4–6 eru endurmetnir eftir hlið bylgju 3 (hvað er enn veikast á myndunum gengur fyrir nýju efni, því A og B eru ofar C); breytingar eru skráðar sem ákvarðanir í `PROGRESS.md`.

## 5. Ekki á dagskrá (og hvers vegna)

- **Ný vopn og nýjar rúnir:** próf festa nákvæmlega 4 vopn (og 5 klasa í `weapons.py`, heildarkostnað 2460) og 18 rúnir. Galdrastafir (P20) koma í staðinn sem nýr flokkur.
- **Ný achievements, ný hljóð, nýjar herbergjategundir, nýr Boss í aðalleið, nýjar stillingar:** fest af prófum (16, 33, 7, 3 Bossar í vistun, 9 stillingar).
- **Breytt vistunarsnið** (t.d. safn yfir verur sem hafa sést): `version` 1 er fest af prófum.
- **Hljóðmyndin sjálf:** enginn hefur heyrt hljóðin; án eyrna er ekki hægt að bæta þau af viti.
