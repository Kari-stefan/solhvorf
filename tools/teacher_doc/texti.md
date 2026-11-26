// Texti hönnunarskjals fyrir kennara. Sniðið er í SNID.md. Engar tölur eru slegnar hér inn:
// þær koma úr innsetningum sem forritið leysir úr config.py, strings.py, kóðanum og git.

@@ meta
title: SÓLHVÖRF
subtitle: Lengsta nóttin
doc: Hönnunarskjal
literals: M1 M9 m9 p1 p6 v2 v2.1 5.2 5.5

// ── Verur: þjóðsagan og reglan ──────────────────────────────

@@ creature draugur
saga: Uppvakningur sem þolir illa birtu.
regla: Svífur beint að þér og slær. Utan ljóss tekur hann aðeins hálft damage, svo þú vilt berjast við hann inni í hringnum. Blossi brennir hann.

@@ creature tilberi
saga: Galdravera úr rifbeini og ull, send til að stela frá nágrönnunum.
regla: Meiðir aldrei. Skýst að þér, stelur lýsi úr lampanum og flýr út í myrkrið. Náirðu honum á flóttanum færðu meira til baka en hann tók.

@@ creature utilegumadur
saga: Sekur maður sem lifir á fjöllum og kastar grjóti að ferðalöngum.
regla: Heldur fjarlægð og miðar: rauð brotalína sem verður heil rétt áður en steinninn flýgur. Línan segir þér hvert á ekki að standa.

@@ creature utburdur
saga: Barn sem var borið út og gengur aftur. Vælið hans boðar illt og ærir menn.
regla: Vælið dofnar ljósið. Fölblár hringur varar við (hann er ekki rauður, því vælið meiðir ekki) og lampinn logar dauft um stund. Það sem kemur á meðan meiðir.

@@ creature nykur
saga: Grár hestur úr vötnum með öfuga hófa.
regla: Krafsar og æðir svo beint áfram þar til hann rekst á vegg. Þar er hann vankaður og tekur aukið damage. Hann rennur ekki á svellinu, en það gerir þú.

@@ creature skoffin
saga: Afkvæmi refs og kattar. Augnaráðið drepur.
regla: Situr kyrrt og horfir. Miðunarlínan fylgir þér, læsist og verður að geisla. Blossi blindar það um stund.

@@ creature skotta
saga: Ættardraugur með skotthúfu sem fylgir fólki og gerir því óleik.
regla: Meiðir aldrei en leggur Kuldaský þar sem þú stendur: skýið sýgur lýsi úr lampanum og hægir á þér. Komirðu of nálægt hverfur hún og birtist annars staðar.

@@ creature skuggabaldur
saga: Afkvæmi kattar og tófu, vera úr myrkrinu sjálfu.
regla: Birtist aðeins þegar lýsið er búið. Eltir þig í gegnum veggi og verður ekki drepinn. Hann hverfur um leið og lampinn fær lýsi.

@@ creature stufur
saga: Minnsti jólasveinninn.
regla: Kemur alltaf þrír saman og hleypur í sikksakk: lítill, hraður og erfitt að hitta. Breið sveifla er svarið.

@@ creature hurdaskellir
saga: Jólasveinninn sem skellir hurðum svo allt nötrar.
regla: Lyftir höndunum og skellir: höggbylgja breiðist út í hring og slekkur á eldstæðum í kring. Á eftir stendur hann kyrr og varnarlaus.

@@ creature ketkrokur
saga: Jólasveinninn sem krækir sér í kjöt með löngum krók.
regla: Miðar króknum eftir rauðri línu og skýtur. Krókurinn meiðir ekki, en hitti hann dregur hann þig til sín og þá slær hann.

@@ creature kertasnikir
saga: Jólasveinninn sem eltir kertin.
regla: Kemur aðeins í bardaganum við Grýlu. Hleypur að næsta logandi eldstæði og slekkur á því; logi ekkert stelur hann lýsi eins og Tilberi.

@@ creature gluggagaegir
saga: Jólasveinninn sem gægist á glugga þegar enginn sér til.
regla: Hreyfist aðeins þegar enginn sér hann. Hann er stytta meðan hann er í ljósi og þú snýrð að honum, en læðist á bak við þig um leið og þú lítur undan.

@@ creature sending
saga: Draugur sem galdramaður vekur upp og sendir á óvin sinn.
regla: Fer í gegnum veggi og eltir þig hvert sem er. Miðar eftir rauðri línu og stingur sér. Eitt högg dugar á hana.

@@ creature haugbui
saga: Fornmaður sem liggur í haugi sínum og ver fé sitt.
regla: Rís þegar kistan við hauginn er opnuð. Hann fer aldrei langt frá haugnum og læknast ef þú hörfar. Blossi slekkur haugaeldinn.

@@ creature thorgeirsboli
saga: Uppvakinn, fleginn boli sem dregur húðina á eftir sér.
regla: Valfrjáls áskorun: togaðu í húðina og hann kemur. Húðin skilur eftir slóð sem hægir á þér, og hlaupi hann á vegg vankast hann og tekur tvöfalt damage.

@@ creature natttroll
saga: Tröll sem verður að steini ef dagsbirtan nær því. Í sögunni um nátttröllið á glugganum tefur stúlkan það þar til birtir.
regla: Dagar uppi. Hlaupi tröllið á vegg er það vankað; sé það þá innan ljóss frá Blossa eða logandi eldstæði tekur það tvöfalt damage og er vankað lengur. Ljósið er vopnið.
fasar: Hrammur, grjótkast og áhlaup; frá öðrum fasa öskur sem hrindir þér frá.

@@ creature jolakottur
saga: Köttur Grýlu sem tekur þá sem fá enga nýja flík fyrir jólin.
regla: Ósýnilegur utan ljóss: þar sjást aðeins gulu augun. Logandi eldstæði taka frá honum felustaðina, og innan ljóss er hann lengur að jafna sig eftir árás.
fasar: Stökk og klór; svo hvæs, og í þriðja fasa slekkur hann sjálfur á eldstæðum.

@@ creature gryla
saga: Tröllkona í fjöllunum, móðir jólasveinanna, sem ber óþekk börn heim í poka.
regla: Myrkrið. Í þriðja fasa slekkur hún á öllum eldstæðum, helmingar ljóshringinn þinn og tekur ekkert damage fyrr en öll fjögur loga aftur. Þá er hún vönkuð og tekur tvöfalt damage.
fasar: Pokasveifla og ausur; svo stapp og jólasveinar sem hún kallar til; loks Myrkrið.

// ── Forsíða ─────────────────────────────────────────────

@@ page cover
hero: scene=doc_showcase crop=300,225,700,382
lead: Top-down action roguelike úr íslenskri þjóðtrú, þar sem ljósið er allt í senn: sjónin þín, skotfærin þín og klukkan.
lineup: draugur,nykur,hurdaskellir,haugbui,natttroll,jolakottur,gryla
fields: Nafn, Áfangi

// ── Hugmyndin ───────────────────────────────────────────

@@ page kafli="Hugmyndin"
# Hugmyndin

Á vetrarsólhvörfum kemur sólin ekki upp. Grýla bar hana heim í pokanum sínum og faldi hana neðst í hellinum. Þú ert **Sunna**, vinnukona á bænum undir fjallinu, og átt síðasta lampann sem logar enn. Lampinn lýsir upp hring í kringum þig. Utan hans sérðu ekkert nema augu.

SÓLHVÖRF er top-down action roguelike fyrir einn spilara. Hvert run er þrjár hæðir sem verða til úr seed í hvert skipti, og hver hæð endar á Boss úr þjóðsögunum: Nátttröllinu, Jólakettinum og Grýlu sjálfri. Lýsið í lampanum brennur stöðugt, ljóshringurinn minnkar með því og verurnar verða hraðari í myrkri. Þegar þú deyrð byrjarðu upp á nýtt, en silfrið sem þú safnaðir fer til Ömmu, sem prjónar á þig flíkur fyrir næstu ferð.

::: figure scene=doc_hud
Bardagaherbergi í Hraunhellum. Sunna stendur í ljóshring lampans og rautt er alltaf viðvörun um árás sem er á leiðinni. Uppi til vinstri eru líf, lýsi, silfur og galdrastafur; uppi til hægri kortið; niðri árásir, Blossi og Dash, innsiglin og rúnirnar sem hún ber.
:::

## Þrjár hönnunarstoðir

Hugmynd sem styður enga þeirra á ekki heima í leiknum.

::: table
| Stoð | Hvað hún þýðir |
|---|---|
| Ljósið er allt | Eitt kerfi stjórnar því hvað þú sérð, hversu hættulegar verurnar eru og hvað þú hefur efni á. Lýsið fer í að sjá, í sérárásir, í Blossa og í eldstæði, og það er aldrei nóg af því. |
| Sanngjarnt en erfitt | Hver einasta árás sýnir viðvörun fyrst (telegraph) og rautt þýðir alltaf hætta. Þegar þú deyrð er það út af eigin ákvörðun, aldrei út af einhverju sem þú gast ekki séð. |
| Verurnar eru reglurnar | Hver vera heldur einu einkenni úr þjóðsögunum og það einkenni er reglan hennar í leiknum. Ef þú þekkir söguna veistu hvernig á að vinna veruna. |
:::

::: stats
{{n.biomes}} | hæðir
{{n.enemies}} | verur
{{n.bosses}} | Bossar
{{n.weapons}} | vopn
{{n.runes}} | rúnir
{{n.staves}} | galdrastafir
{{n.achievements}} | achievements
:::

// ── Sagan og lykkjurnar ─────────────────────────────────

@@ page kafli="Sagan og lykkjurnar"
# Sagan og lykkjurnar

Sagan er sögð með umhverfinu og nokkrum textalínum. Engin samtöl og ekkert langt intro: titilskjárinn segir alla forsöguna í þremur setningum. Stemningin er drungaleg og stór en ekki hryllingur: verurnar eru ógnvekjandi í myrkri og svolítið broslegar í birtu, eins og í þjóðsögunum.

::: figures cols=3 h=16
sprite=sunna scale=6 | **Sunna.** Vinnukona með rauða húfu, lopapeysu og síðasta lampann. Hún segir ekkert; lampinn talar fyrir hana.
sprite=amma scale=6 | **Amma.** Situr við eldinn og prjónar. Hún tekur silfur og gefur flíkur sem endast milli runs.
sprite=huldukona scale=6 | **Huldukonan.** Býr í steininum, ein á hverri hæð, og selur lýsi, hjarta eða rún fyrir silfur.
:::

## Core loop: ein hæð

::: flow
KANNA | myrkrið felur hæðina, lampinn sýnir hana
BERJAST | hurðir læsast þar til allt er dautt
SAFNA | lýsi, silfur og hjörtu
BOSS | hliðið opnast þegar innsiglin eru brotin
VELJA | ein rún af þremur
NIÐUR | næsta hæð, meiri pressa
:::

Hver hæð hefur {{cfg.WORLD.rooms}} herbergi. Fjögur þeirra eru bardagaherbergi, og hvert hreinsað bardagaherbergi brýtur eitt innsigli á hliðinu að Boss-salnum. Hin eru valfrjáls: Elite, kista, rúnasteinn og búð Huldukonunnar kosta tíma og lýsi en gefa hjörtu, silfur og rúnir. Lýsið brennur á meðan, svo hver krókur er ákvörðun. Óvinir koma í bylgjum eftir threat-budget sem vex með hverri hæð, mest {{cfg.WAVES.max_alive}} á lífi í einu, og hver bylgja boðar komu sína í {{cfg.WAVES.telegraph_ms | s}} s áður en hún birtist.

## Meta loop: milli runs

::: flow
BAÐSTOFAN | Amma, vopnakistan og dyrnar út í nóttina
VOPN | eitt af fjórum
RUN | þrjár hæðir, þrír Bossar
SILFUR | lagt inn við dauða og sigur
AMMA PRJÓNAR | varanlegar flíkur
:::

::: cols 56/44
Silfur er eini gjaldmiðillinn. Í runinu má eyða því hjá Huldukonunni; það sem eftir er leggst inn hjá Ömmu þegar runinu lýkur. Valið er því alltaf: styrkja þetta run eða það næsta. Allt sem hægt er að kaupa kostar samtals {{n.meta_cost}} silfur.

::: table garments
:::
::: col
::: figure scene=hub_rich crop=300,110,680,470
Baðstofan. Hver keypt flík og hvert opið vopn sést í herberginu. Flíkurnar gefa svolítið forskot en gera leikinn ekki auðveldan.
:::
:::

// ── Ljóskerfið ──────────────────────────────────────────

@@ page kafli="Ljóskerfið"
# Ljóskerfið

Þetta er kerfið sem gerir SÓLHVÖRF öðruvísi en aðra dungeon-leiki. Lampinn geymir mest {{cfg.LAMP.max_oil}} **lýsi** og það brennur stöðugt, {{cfg.LAMP.drain_per_s}} á sekúndu: fullur lampi endist í {{= cfg.LAMP.max_oil / cfg.LAMP.drain_per_s | int}} sekúndur. Ljóshringurinn fylgir lýsinu, frá {{cfg.LAMP.radius_max}} px radíus með fullan lampa niður í {{cfg.LAMP.radius_min}} px þegar hann er tómur. Ein spurning, „er þessi punktur í ljósi?“, er notuð alls staðar: við teikningu, í gervigreind óvina og í rúnum.

::: figures cols=3
scene=doc_light_100 crop=410,265,460,345 | **Fullur lampi.** Allt herbergið sést og allir óvinir með.
scene=doc_light_45 crop=410,265,460,345 | **Tæplega hálfur.** Sama herbergi, sömu óvinir: þeir fjarlægari eru orðnir augu í myrkrinu.
scene=doc_light_0 crop=410,265,460,345 | **Tómur.** Hringurinn er í lágmarki og nánast allt er augu.
:::

::: cols 50/50
## Hvað myrkrið gerir

- Óvinir utan ljóss eru {{cfg.LAMP.dark_speed_mult | pct_more}} hraðari, og af þeim eru aðeins augun teiknuð.
- Draugur tekur hálft damage í myrkri, Jólakötturinn er ósýnilegur og Nátttröllið dagar ekki uppi.
- Viðvaranir sem byrja utan sjónlínu sjást ekki. Sá sem sparar ljósið borgar með upplýsingum.

>! Þegar lýsið klárast virkar Blossi ekki. Eftir {{cfg.LAMP.shadow_delay_ms | s}} sekúndur birtist **Skuggabaldur**: hann eltir þig í gegnum veggi og verður ekki drepinn. Hann hverfur um leið og lampinn fær lýsi.

## Blossi og eldstæði

**Blossi** er neyðarhemillinn: ljóssprenging með {{cfg.FLARE.radius}} px radíus sem vankar alla óvini í {{cfg.FLARE.stun_ms | s}} s, en kostar {{cfg.FLARE.cost}} lýsi. **Eldstæði** kostar minna og logar áfram: það er ljós sem þú skilur eftir þig. Á þriðju hæð logar ekkert eldstæði þegar þú kemur, svo þar borgar þú fyrir hvert ljós. Blossi á sér líka reglu fyrir hverja veru: hann brennir Draug, blindar Skoffín, sýnir Jólaköttinn í myrkrinu og lætur vankað Nátttröll daga uppi.

> Valið er alltaf það sama: eyða ljósi til að vinna bardagann núna, eða spara það til að sjá á eftir.
::: col
## Lýsið er gjaldmiðill

::: table oil
:::

Tæknilega er ljósið ein mynd (lightmap) sem er margfölduð yfir heiminn í hverjum ramma. Það sem ljós hefur aldrei snert er svart, það sem þú hefur séð áður er hálfdimmt, og sjónlínan ræður hvert ljósið nær: það fer ekki í gegnum veggi.
:::

// ── Vopn, rúnir og galdrastafir ─────────────────────────

@@ page kafli="Vopn og rúnir"
# Vopn, rúnir og galdrastafir

Hvert vopn hefur grunnárás (vinstri músarhnappur) og sérárás sem kostar lýsi (hægri). Vopnið ræður því hvernig runið spilast, frá Saxi upp við óvininn til Slöngvu sem heldur fjarlægð en sveltir lampann.

::: table weapons style=0
:::

## Rúnir

Rúnir eru power-ups runsins. Eftir hvern Boss velurðu eina af {{cfg.RUNE_OFFERS.boss}}, rúnasteinn býður {{cfg.RUNE_OFFERS.rune_stone}} og Huldukonan selur {{cfg.RUNE_OFFERS.merchant}}. Nöfn og merking flestra koma úr íslenska rúnakvæðinu; litur táknsins sýnir rarity.

::: cols 50/50
::: table runes half=1 rarity=0
:::
::: col
::: table runes half=2 rarity=0
:::
:::

## Galdrastafir

::: cols 56/44
::: table staves
:::
::: col
Nýr flokkur við hlið rúnanna, úr galdrabókinni Rauðskinnu. Blað liggur eftir þegar Elite hæðarinnar, Haugbúi eða Þorgeirsboli fellur, og þú velur annan af tveimur stöfum. Áhrifin endast út runið.
:::

// ── Verur ───────────────────────────────────────────────

@@ page kafli="Verurnar"
# Verurnar eru reglurnar

Hver vera heldur einu einkenni úr þjóðtrúnni, og það einkenni er reglan hennar í leiknum. Stóra myndin sýnir veruna í ljósi; sú litla sýnir það eina sem sést af henni utan ljóss. Allar árásir hafa viðvörun, og engin vera gerir meira en tvö damage.

::: cards ids=draugur,tilberi,utilegumadur,utburdur,nykur,skoffin,skotta,skuggabaldur cols=2
:::

@@ page kafli="Verurnar"
# Jólasveinar og sérverur

Á þriðju hæð taka synir Grýlu við. Verurnar fjórar neðst eru ekki í bylgjum bardagaherbergjanna: þær bíða í hornum, við kistur og á göngum, og sumar velur leikmaðurinn sjálfur að vekja.

::: cards ids=stufur,hurdaskellir,ketkrokur,kertasnikir,gluggagaegir,sending,haugbui,thorgeirsboli cols=2
:::

// ── Bossar ──────────────────────────────────────────────

@@ page kafli="Bossar"
# Bossar

Hver hæð endar á Boss í eigin sal þar sem myndavélin læsist. Allir þrír hafa þrjá fasa eftir HP, velja árásarmynstur eftir vægi (aldrei sama tvisvar í röð) og eru ósæranlegir meðan skipt er um fasa. Eftir hverja árás stendur Boss kyrr og opinn um stund: það er glugginn sem leikmaðurinn lærir að bíða eftir. Hver þeirra prófar það sem hæðin kenndi og á sér eina kjarnareglu beint úr þjóðsögunni.

::: boss id=natttroll scene=boss_natttroll_stone crop=195,55,895,580
:::

::: boss id=jolakottur scene=boss_jolakottur_dark crop=195,55,895,580
:::

::: boss id=gryla scene=boss_gryla_dark crop=195,55,895,580
:::

// ── Biomes og kortagerð ─────────────────────────────────

@@ page kafli="Hæðir og kortagerð"
# Þrjár hæðir, aldrei eins

::: figures cols=3
scene=fight_b1 crop=400,240,560,420 | **Hraunhellar.** Fjólugrátt stuðlaberg og glóandi sprungur. Hlýjasta hæðin: hér lærirðu á lampann.
scene=fight_b2 crop=360,300,560,420 | **Íshellar.** Á svellinu rennurðu. Hér stjórnar þú ekki lengur hverju skrefi.
scene=fight_b3 crop=380,130,560,420 | **Grýluhellir.** Mosi, bein og pottar, og ekkert eldstæði logar fyrir fram.
:::

::: table biomes
:::

## Kortagerðin

Hver hæð er {{cfg.WORLD.floor_w}} × {{cfg.WORLD.floor_h}} tiles og verður til úr seed. Sama seed gefur alltaf sömu hæð, sem gerir kortagerðina prófanlega.

::: cols 50/50
- Hæðinni er skipt í reiti með BSP og eitt herbergi sett í hvern, svo þau skarast aldrei. Boss-salurinn er alltaf {{cfg.WORLD.hall.0}} × {{cfg.WORLD.hall.1}} tiles.
- Aðliggjandi reitir eru tengdir með spanning tree og fáeinum aukatengingum, svo hringleiðir verði til. Gangar og dyr eru {{cfg.WORLD.door_w}} tiles á breidd.
- Byrjunin er það herbergi sem er fjærst Boss-salnum; sérherbergin fara í botnlanga.
- Hæðin er svo prófuð: fjögur bardagaherbergi, allt gólf tengt og hverjar dyr réttar. Standist hún ekki er reynt aftur með næsta seed.
::: col
::: table rooms
:::
:::

::: figures cols=3 caption="Stóra kortið í leiknum á fyrstu hæð með þremur ólíkum seeds: sömu reglur, aldrei sama kortið."
scene=doc_map_a crop=312,160,656,400
scene=doc_map_b crop=312,160,656,400
scene=doc_map_c crop=312,160,656,400
:::

// ── Útlit, viðmót og hljóð ──────────────────────────────

@@ page kafli="Útlit, viðmót og hljóð"
# Útlit, viðmót og hljóð

## Allt er búið til í kóða

Leikurinn hefur engar mynda- eða hljóðskrár. Hver vera er textagrid í kóðanum þar sem hver stafur vísar í lit í {{n.palette}} lita palettu, {{n.sprites_all}} grid alls, og hreyfimyndirnar verða til úr sömu gridum. Heimurinn er teiknaður í {{cfg.VIEW.0}} × {{cfg.VIEW.1}} og stækkaður {{cfg.SCALE | x}}, svo hver pixill er skarpur; viðmótið er teiknað ofan á í fullri upplausn.

::: palette
:::

## Viðmót

Allt sem skiptir máli í bardaga er í hornum skjásins og segir eitt í einu. Valmyndirnar hafa einn stíl og skýran fókus, og þeim má öllum stjórna með lyklaborði.

::: figures cols=3
scene=cards_full crop=160,40,960,600 | **Rúnaval.** Ein af þremur eftir hvern Boss; ramminn sýnir rarity.
scene=shop_full crop=40,40,1010,631 | **Huldukonan.** Það sem silfrið dugar ekki fyrir er yfirstrikað.
scene=pause_full crop=440,135,784,490 | **Pása.** Kort hæðarinnar með sérherbergjum í lit.
:::

::: cols 50/50
## Hljóð

{{n.sounds}} hljóðbrellur og {{n.loops}} lykkjur eru reiknaðar úr bylgjuformum þegar leikurinn ræsist, með {{cfg.AUDIO.sample_rate}} sýnum á sekúndu. Leikurinn virkar án hljóðs: hvert hljóðmerki á sér sjónrænt merki líka.
::: col
## Game feel

Hvert högg er atburður: örstutt hit stop, screen shake, neistar og damage-tala. {{n.particles}} agnaforskriftir og ummerki sem sitja eftir á gólfinu. Öllum hristingi má slökkva á.
:::

## Á leiðinni

::: figures cols=3
scene=ev_alfasteinn_panel crop=200,60,900,563 | **Atburðir.** {{n.events}} atburðir úr þjóðtrú með vali og verði, hér Álfasteinn; auk þess fundir við Fylgju og Óskastein.
scene=mood_glodagos crop=280,70,800,500 | **Bragur.** Eitt bardagaherbergi á hæð fær brag: Hrunhættu, Skafrenning eða Glóðagos.
scene=victory_full crop=64,0,1152,720 | **Sigur.** Þegar Grýla fellur kemur sólin upp yfir bænum.
:::

// ── Arkitektúr ──────────────────────────────────────────

@@ page kafli="Arkitektúr"
# Arkitektúr og tæknilegar ákvarðanir

Leikurinn er skrifaður í Python {{m.python}} með pygame-ce {{m.pygame}} og engu öðru safni: {{n.lines}} línur í {{n.modules}} einingum og {{n.classes}} klösum, auk {{n.lines_tests}} lína af prófum. Hver vera, hvert vopn og hver skjár er einn klasi.

::: table code
:::

::: flow
INPUT | lyklar og mús verða aðgerðir
SUNNA | hreyfing, árásir, lampinn brennur
VERUR | hver með sína stöðuvél
ÁREKSTRAR | veggir, árásir, skot
LJÓS | sjónlína og lightmap
TEIKNING | heimur, ljós, viðmót
:::

::: table
| Ákvörðun | Hvað hún þýðir | Hvers vegna |
|---|---|---|
| Fixed timestep | Rökfræðin gengur alltaf í {{cfg.FPS}} jöfnum skrefum á sekúndu, óháð því hve lengi ramminn var í teikningu. | Hreyfing, cooldown og árekstrar eru eins á öllum vélum og prófanleg án glugga. |
| State stack | Hver skjár er state. Pása, rúnaval og búð leggjast ofan á runið án þess að það viti af því. | Skjáir eru sjálfstæðir og runið þarf enga sérstaka pásurökfræði. |
| Gögn aðskilin frá kóða | Öll gildi sem stýra spilun eru í `config.py`, allur texti í `strings.py`, öll grafík í `sprites.py`. | Jafnvægi er stillt á einum stað, og þetta skjal les tölurnar sínar þaðan. |
| Ljós sem lightmap | Sjónlína með shadowcasting; leiðarval óvina með flow field sem er aðeins endurreiknað þegar Sunna fer á nýtt tile. | Eitt kerfi þjónar teikningu, gervigreind og reglum, og kostar lítið. |
| Atburðir í stað tenginga | Kerfin tala saman um EventBus: HUD, hljóð, achievements og tölfræði hlusta. | Ný kerfi bætast við án þess að breyta þeim gömlu. |
| Viðbætur | {{n.addons}} sjálfstæðar einingar (áhrif, andrúmsloft, atburðir, bragur) sem leikurinn finnur sjálfur og má slökkva á. | Hverja viðbót má taka út án þess að annað brotni. |
| Allt teiknað einu sinni | Sprites, ljós og gólf fara í cache; skot, agnir og tölur koma úr object pool. | {{cfg.FPS}} FPS: álagsprófið mælist {{m.benchmark_ms}} ms á ramma (mörk {{m.benchmark_limit_ms}} ms). |
| Örugg vistun | Ein JSON-skrá, skrifuð í bráðabirgðaskrá fyrst. Skemmd skrá er lögð til hliðar og leikurinn byrjar með sjálfgildum. | Leikurinn ræsist alltaf. |
:::

// ── Smíði og prófanir ───────────────────────────────────

@@ page kafli="Smíði og prófanir"
# Smíði og prófanir

**Hönnunarskjalið kom fyrst.** `DESIGN.md`, {{n.design_lines}} línur, lýsti leiknum í smáatriðum áður en nokkur kóði var skrifaður: reglum, tölum, klösum og prófunum. **Kóðann skrifuðu gervigreindar-agentar, ekki manneskja.** Í Claude Code skipulagði ein aðallota (Claude Fable 5.2) verkið, skrifaði verklýsingar, fór yfir og tók ákvarðanir; `coder`-agentar (Claude Opus 5.5) skrifuðu allan kóða og öll próf eftir verklýsingunum. Smíðin stóð frá {{git.first_date}} til {{git.last_date}}, í {{n.commits}} commitum, og keyrslan sem smíðaði leikinn var sjálfvirk: enginn samþykkti skref né prófaði á meðan. Hlutverk manneskjunnar var að leggja til hönnunarskjalið, fyrirmælin og markmiðin. Textinn í þessu skjali er líka skrifaður af aðallotunni, og skjalið er sett saman af forriti sem tekur skjámyndirnar úr leiknum og les tölurnar úr kóðanum.

::: cols 52/48
::: timeline
M1–M9 | Áfangi eitt: leikurinn eftir skjalinu | Níu milestones: grunnur, kort, ljós, bardagi, rúnir, fyrsti Boss, hæðirnar þrjár, meta og vistun, hljóð. Hvert endaði á hliði: öll próf græn, sjálfspilandi bot keyrir án villu, commit og tag.
p1–p6 | Áfangi tvö: útlit, tilfinning, efni | Sex bylgjur þar sem þrír til fimm agentar unnu samhliða, hver að sínum verkpakka og engir tveir í sömu skrá. Við bættust hreyfimyndir, dýpt og bjarmi, Boss-bardagar sem atriði, nýjar verur, atburðir, bragur og galdrastafir. Fyrir- og eftir-myndir af sömu senum voru bornar saman eftir hverja bylgju.
v2.1 | Eftir fyrstu spilun | Höfundur spilaði leikinn og bað um mýkra myrkur; ljósakerfið var lagað með sama vinnulagi. Alls {{n.packages}} verkpakkar, enginn tekinn til baka, og {{n.decisions}} ákvarðanir skráðar með rökum.
:::
::: col
::: chart tests
Fjöldi sjálfvirkra prófa við hvert hlið.
:::
:::

## Prófað án þess að nokkur sæti við leikinn

::: cols 64/36
- **{{n.tests}} sjálfvirk próf** (pytest) í {{n.test_files}} skrám festa reglur leiksins: kortagerð, ljós, bardaga, hverja veru, hvern Boss, vistun og viðmót. Ekkert próf var veikt til að koma breytingu í gegn.
- **Sjálfspilandi bot** (`--smoke`) spilar leikinn án glugga í tugþúsundir skrefa. Löng keyrsla verður að hefja og sigra alla þrjá Bossa, og sama skrefatala gefur alltaf sömu atburðarás.
- **Senur** (`--scenes`): {{n.scenes}} nafngreindar skjámyndir með föstum seed, bornar saman fyrir og eftir hverja breytingu. Myndirnar í þessu skjali eru þessar senur.
- **Álagspróf** (`--benchmark`) heldur leiknum undir {{m.benchmark_limit_ms}} ms á ramma; nú mælist hann {{m.benchmark_ms}} ms.
::: col
::: figure smoke=700
Rammi úr `--smoke`: botinn mætir Nátttröllinu. Rauði flöturinn er viðvörun um áhlaup.
:::
:::

>! **Hvað er prófað af manneskju.** Eftir sjálfvirku keyrsluna spilaði höfundur leikinn og lét laga ljósakerfið: myrkrið, sem var teiknað í hörðum kubbum, er nú mjúkt. Skipulögð prófun hefur þó ekki farið fram. Jafnvægi (lýsi, lengd Boss-bardaga og hve gjafmilt nýja efnið er) er aðeins mælt með bot, sem spilar ekki eins og maður, og hraðinn er aðeins mældur á einni vél. Nokkrar smáveilur eru þekktar og skráðar í `PROGRESS.md`, til dæmis áhrif tveggja galdrastafa sem leggjast saman öðruvísi en ætlað var.
