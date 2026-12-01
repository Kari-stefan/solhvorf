# Efni V38 · Sagnakver

Textar sem aðallotan skrifar; `coder` setur þá inn ORÐRÉTT í `solhvorf/content/packs/v38_sagnakver.py` (`reg.strings("CODEX", {"<kind>:<id>": {"lore", "rule", "story"}})`), og `test_every_entry_has_name_image_and_three_texts` fellur á færslu sem vantar texta.

## Hvernig taflan er lesin

Hver færsla hefur þrjá texta: **Séð** (`lore`, ein lína „í þjóðtrúnni“), **Þekkt** (`rule`, reglan í leiknum) og **Sagan** (`story`, þjóðsagan í 2–4 setningum).

Þar sem textinn er ÞEGAR TIL í leiknum er hann ekki endurritaður hér heldur vísað í hann; `coder` les hann úr kóðanum svo hann sé alltaf sá sami:

| Tilvísun | Merking |
|---|---|
| `=spjald` | Lína regluspjaldsins: `strings.GUIDE_TEXT["e:<id>"]["line"]` eða `["b:<id>"]["line"]` (V10), annars `registry.cards[(tegund, id)][1]` (verur V25/V29, Bossar V34/V35). Vanti spjald: prófið fellur með nafni færslunnar. |
| `=effect` | Rúnir: `strings.RUNES[id]["effect"]`. Stafir: `strings.STAVE_TEXT[id]["effect"]` fyllt með sömu tölum og valskjár stafa sýnir (sama hjálparfall). |
| `=origin` | Stafir: `strings.STAVE_TEXT[id]["origin"]`. |
| `=style` | Vopn: `strings.WEAPON_STYLES[id]`. |
| `=stig` | Jólasveinar: `"Skammdegi {n}: {change}"` með `strings.SKAMMDEGI_TEXT[n]["change"]`. |

Reglur fyrir `coder`:
- Textarnir eru orðréttir. Rúmist texti ekki í reit sínum í `CodexState` (`test_no_text_outside_frame`): ekki stytta hann; minnkaðu ekki letrið heldur láttu textareitinn skruna eða brjóta línur, og segðu frá færslunni með mældri hæð.
- **Sannprófaðu hverja `rule`-línu sem stendur HÉR (ekki tilvísun) á móti kóðanum** (afbrigði Elite í `entities/enemies/v25_elites.py` og `config.ELITE_VARIANTS`, atburðir í `EVENTS`/`EVENTS_P21`, bragir í `MOODS`, afbrigði herbergja í `world/variants.py`, Krossgötur í `CROSSROADS`). Segi lína eitthvað sem leikurinn gerir ekki: breyttu henni EKKI; teldu hana upp í skýrslunni með því sem kóðinn gerir í raun, og aðallotan leiðréttir textann.
- Jólasveinn sem á færslu sem vera eða Elite (`stufur` 3, `hurdaskellir` 7, `skyrgamur` 8, `bjugnakraekir` 9, `gluggagaegir` 10, `ketkrokur` 12, `kertasnikir` 13, `elite:giljagaur` 2, `elite:gattathefur` 11) fær EKKI aðra færslu; undir `rule` hans bætist línan `=stig` þegar stigið er opið (sér lína, sami reitur).
- Færslur V35 (`boss:ormur`) og V39 (atburðirnir fimm og fundirnir þrír) eru hér þótt efnið komi í sömu bylgju: skráðu textana alla; færslan birtist í `catalog()` þegar efnið er skráð.
- Gæsalappir eru „ “ og tilvitnanir í fornt mál standa eins og þær eru ritaðar hér.

## Verur (`enemy:`)

| id | Séð | Þekkt | Sagan |
|---|---|---|---|
| `draugur` | Uppvakningur sem þolir illa birtu. | `=spjald` | Draugar voru þeir sem lágu ekki kyrrir í gröfinni: afturgöngur sem gengu sjálfar, eða uppvakningar sem galdramenn vöktu upp og sendu á aðra. Þeir voru sterkastir í skammdeginu og fóru um í myrkri. Ljós, vígð mold og kirkjuklukkur héldu þeim frá bæjum. |
| `tilberi` | Galdravera úr rifbeini og ull, send til að stela. | `=spjald` | Kona sem vildi eignast tilbera stal rifbeini úr kirkjugarði á hvítasunnumorgun, vafði það grárri ull og bar það á brjósti sér. Tilberinn saug mjólk úr ám og kúm nágrannanna og ældi henni í strokk móður sinnar. Úr því varð tilberasmjör. |
| `utilegumadur` | Sekur maður sem lifir á fjöllum og kastar grjóti að ferðalöngum. | `=spjald` | Útilegumenn voru sekir menn sem flúðu í óbyggðir og lifðu þar á sauðaþjófnaði. Sögurnar segja frá huldum dölum inni á öræfum þar sem þeir bjuggu í friði fyrir byggðamönnum. Frægust voru Fjalla-Eyvindur og Halla, sem lifðu í útlegð í tuttugu ár. |
| `utburdur` | Barn sem var borið út óskírt og vælir í vindinum. | `=spjald` | Útburður er barn sem var borið út og skilið eftir til að deyja, óskírt og nafnlaust. Hann skríður á öðru hné og öðrum olnboga og vælir sárast á undan vondum veðrum. Einn kvað á glugga móður sinnar: „Móðir mín í kví, kví, kvíddu ekki því, því; ég skal ljá þér duluna mína að dansa í.“ |
| `nykur` | Grár hestur úr vötnum með öfuga hófa. | `=spjald` | Nykurinn býr í vötnum og kemur á land sem grár hestur, en hófarnir snúa öfugt. Sá sem sest á bak festist við hann og nykurinn hleypur með hann beint út í vatnið. Hann þolir ekki að heyra nafn sitt: þá fælist hann og hverfur. Þegar ísa brestur á vetrum er sagt að nykurinn hneggi. |
| `skoffin` | Afkvæmi refs og kattar; augnaráðið drepur. | `=spjald` | Skoffín er afkvæmi refs og kattar, og er kötturinn móðirin. Allt sem það lítur á deyr samstundis. Það verður aðeins unnið með því að það sjái sjálft sig í spegli, eða með silfurhnappi sem skotið er úr byssu. |
| `skotta` | Ættardraugur með skotthúfu sem fylgir fólki og gerir því óleik. | `=spjald` | Skottur voru kvendraugar sem galdramenn vöktu upp og sendu á óvini sína, og þær fylgdu síðan ættinni í níu liði. Nafnið fá þær af húfunni: skotthúfan sneri öfugt og skúfurinn lafði aftur á bakið eins og skott. Þær drápu fé, hræddu fólk og komu á bæi á undan þeim sem þær fylgdu. |
| `stufur` | Minnsti jólasveinninn. | `=spjald` | Stúfur er þriðji jólasveinninn og kemur til byggða 14. desember. Hann er minnstur þeirra bræðra og hét áður Pönnuskefill, því hann krækti sér í pönnurnar og skóf úr þeim agnirnar sem brunnu við. |
| `hurdaskellir` | Jólasveinninn sem skellir hurðum svo allt nötrar. | `=spjald` | Hurðaskellir er sjöundi jólasveinninn og kemur 18. desember. Hann skellir hurðum um nætur svo enginn fær sofið á bænum, og honum þykir ekkert að því þótt marri í hjörunum. |
| `ketkrokur` | Jólasveinninn sem krækir sér í kjöt með löngum krók. | `=spjald` | Ketkrókur er tólfti jólasveinninn og kemur á Þorláksmessu. Hann rak langan krók niður um eldhússtrompinn og krækti sér í hangikjötslæri sem hékk í rótinni. |
| `kertasnikir` | Jólasveinninn sem eltir kertin. | `=spjald` | Kertasníkir er þrettándi og síðasti jólasveinninn og kemur á aðfangadag. Hann elti börnin til að ná af þeim jólakertunum, sem voru úr tólg og því æt. Þegar hann er farinn aftur til fjalla á þrettándanum eru jólin úti. |
| `skuggabaldur` | Afkvæmi kattar og tófu; vera úr myrkrinu. | `=spjald` (spjaldið `shadow`) | Skuggabaldur er afkvæmi kattar og tófu, og er tófan móðirin. Hann leggst á fé bænda og engin byssa vinnur á honum. Þegar einn var loks unninn bað hann þess í andarslitrunum að kettinum á Bollastöðum yrði sagt að skuggabaldur hefði verið stunginn í dag. Þegar það var sagt á bænum stökk kötturinn á manninn og drap hann. |
| `sending` | Draugur sem galdramaður vekur upp og sendir á óvin sinn. | `=spjald` | Sending var uppvakningur sem galdramaður magnaði og sendi til að drepa tiltekinn mann. Hún gat komið sem maður, dýr, fluga eða gufa og fann þann sem hún var send á hvar sem hann faldi sig. Sá sem kunni meira fyrir sér gat snúið henni við og sent hana aftur á þann sem vakti hana upp. |
| `haugbui` | Dauður fornmaður sem vakir yfir fé sínu í haugnum. | `=spjald` | Haugbúi er fornmaður sem var heygður með vopnum sínum og fé og lifir áfram í haugnum. Yfir haugnum logar stundum blár eldur sem vísar á gullið. Grettir sterki braust í haug Kárs gamla, glímdi við haugbúann og hafði þaðan saxið góða. |
| `gluggagaegir` | Jólasveinninn sem gægist á glugga. | `=spjald` | Gluggagægir er tíundi jólasveinninn og kemur 21. desember. Hann lagðist á gluggana og gægðist inn til að sjá hvað væri þar inni sem hann gæti hnuplað síðar. |
| `thorgeirsboli` | Hálffleginn kálfur sem galdramaður magnaði og dregur húðina á eftir sér. | `=spjald` | Þorgeir Stefánsson, sem kallaður var Galdra-Geiri, vakti bolann upp norður í Fnjóskadal til að hefna sín á konu sem vildi hann ekki. Kálfurinn var fleginn aftur á malir og dregur húðina á eftir sér á halanum. Boli fylgdi síðan Þorgeiri og ætt hans og sást víða um Norðurland. |
| `afturganga` | Dauður maður sem fær ekki frið í gröf sinni og gengur aftur. | `=spjald` | Afturganga er sá sem gengur aftur af sjálfsdáðum: af heift, af ást, eða vegna peninga sem hann gróf í jörð. Fépúkar gengu aftur til að sitja á fé sínu og ástfangnir til að sækja þann sem þeir unnu. Ráðið var að finna hvað hélt þeim og leysa það, eða kveða þá niður. |
| `hverafugl` | Fugl sem syndir á sjóðandi hverum og hverfur ofan í þá. | `=spjald` | Hverafuglar sáust synda á sjóðandi hverum, dökkir og á stærð við litlar endur. Þegar komið var að þeim stungu þeir sér í hverinn og komu ekki upp aftur. Sumir sögðu að þeir væru sálir dauðra, og að þeir soðnuðu aðeins í köldu vatni. |
| `svipur` | Mynd af manni sem birtist augnablik og hverfur aftur. | `=spjald` | Svipur er mynd manns sem birtist snöggt og hverfur, oftast rétt áður en fréttin berst af láti hans. Skyggnir menn sáu svipi dauðra og feigra. Svipur gerir sjaldan mein, en sá sem sér hann veit að eitthvað hefur gerst. |
| `skeljaskrimsli` | Skrímsli úr sjónum, alþakið skeljum sem hringlar í. | `=spjald` | Skeljaskrímslið kemur úr sjó á land í skammdeginu, helst í dimmviðri. Það er á stærð við vetrung, með skeljar um allan skrokkinn, og það hringlar í þeim þegar það gengur. Hvorki högg né blý beit á skeljarnar; menn skutu á það silfurhnöppum. |
| `bjugnakraekir` | Jólasveinninn sem klifrar upp í rjáfur og krækir í bjúgu. | `=spjald` | Bjúgnakrækir er níundi jólasveinninn og kemur 20. desember. Hann var fimur að klifra, hentist upp í rjáfrin og sat þar á bita í sóti og reyk og át bjúgun sem héngu í eldhúsinu. |
| `skyrgamur` | Jólasveinninn sem hámar í sig skyrið. | `=spjald` | Skyrgámur er áttundi jólasveinninn og kemur 19. desember. Hann braut hlemminn ofan af skyrsánum og hámaði í sig þar til hann stóð á blístri. |

## Elite (`elite:`)

| id | Séð | Þekkt | Sagan |
|---|---|---|---|
| `mori` | Karldraugur í mórauðri peysu sem fylgir ætt mann fram af manni. | Tveir draugar fylgja honum og rísa aftur meðan hann lifir. Felldu Móra sjálfan. | Mórar voru karldraugar og fengu nafn af mórauðri peysunni. Frægastur er Írafells-Móri: drengur sem varð úti og galdramaður vakti upp áður en hann var alveg dauður, svo hann þurfti mat og rúm eins og lifandi maður. Hann fylgdi ættinni í níu liði. |
| `eyvindur` | Frægasti útilegumaður Íslands, þjófur og hagleiksmaður. | Hann kastar þremur steinum í einu og stekkur til hliðar eftir hvert kast. | Eyvindur Jónsson lagðist út um miðja átjándu öld og lifði í óbyggðum í um tuttugu ár með Höllu konu sinni. Hann var fóthvatur, syndur sem selur og svo hagur að hann fléttaði körfur sem héldu vatni. Rústir af bælum þeirra standa enn á Hveravöllum. |
| `tilberamodir` | Konan sem bjó tilberann til og elur hann á blóði sínu. | `=spjald` | Tilberamóðirin ól tilberann á blóði úr vörtu innan á læri sér. Þegar hún eltist og gat ekki lengur fætt hann sendi hún hann á fjall að tína saman öll lambaspörð á þremur afréttum. Tilberinn sprakk á því verki, og þannig losnaði hún við hann. |
| `vatnanykur` | Nykur úr djúpu vatni, stærri og grárri en hinir. | Áhlaup sem hittir ber þig með sér að veggnum. Dash losar þig. | Börn settust eitt af öðru á bak gráum hesti við vatn, og bakið lengdist við hvert barn sem bættist við. Eitt þeirra sagði: „Ég nenni ekki á bak.“ Þá fældist hesturinn og hljóp í vatnið, því nennir er annað nafn nykursins og hann þolir ekki að heyra það. |
| `myvatnsskotta` | Kvendraugur sem galdramaður við Mývatn vakti upp og sendi á óvin sinn. | Kuldaskýið eltir þig. Hún hverfur þegar þú nálgast, en aðeins á tveggja sekúndna fresti: eltu hana strax aftur. | Galdramaður við Mývatn drap förustúlku, vakti hana upp og sendi á óvin sinn. Skotta fylgdi síðan ætt hans og gerði óskunda um alla sveitina: drap fé, ærði fólk og sást sitja á bæjarburstum. Hún er talin með mögnuðustu draugum á Norðurlandi. |
| `finngalkn` | Kynjaskepna, að hálfu dýr; síðar nafn á afkvæmi kattar og tófu. | Augnaráðið sópar yfir gólfið. Það þolir ekki að sjá spegilmynd sína. | Finngálkn í fornum sögum er skepna með mannshöfuð og dýrsbúk, klær og hala. Síðar var nafnið haft um afkvæmi kattar og tófu, sem ekkert vopn bítur á nema silfur. |
| `leppaludi` | Bóndi Grýlu, latur og liggur í bælinu. | Hann skellir tvisvar og hvílir sig svo. Sláðu meðan hann hvílist: þá tekur hann tvöfalt. | Leppalúði er þriðji maður Grýlu og faðir jólasveinanna. Hann er sagður latur og liggur mest í hellinum hjá kerlingu sinni. Í þulunum er hann þó jafn hungraður í óþekk börn og hún. |
| `giljagaur` | Jólasveinninn sem felur sig í giljum og skýst í fjósið. | Hann felur sig í gili og stekkur fram. Lýstu á gilið eða sláðu hann rétt eftir stökkið. | Giljagaur er annar jólasveinninn og kemur 13. desember. Hann faldi sig í giljum þar til færi gafst, skaust þá í fjósið og fleytti froðuna ofan af mjólkurfötunum. |
| `gattathefur` | Jólasveinninn með stóra nefið sem finnur lykt af laufabrauði langt að. | `=spjald` | Gáttaþefur er ellefti jólasveinninn og kemur 22. desember. Hann hefur afar stórt nef og fann ilminn af laufabrauðinu upp á heiðar. Þá rann hann á lyktina heim að bæ. |

## Bossar (`boss:`)

| id | Séð | Þekkt | Sagan |
|---|---|---|---|
| `natttroll` | Tröll sem verður að steini ef dagsbirtan nær því. Í sögunni um nátttröllið á glugganum tefur stúlkan það þar til birtir. | `=spjald` | Stúlka sat ein heima á jólanótt þegar komið var á gluggann og kveðið: „Fögur þykir mér hönd þín, snör mín en snarpa, og dillidó.“ Hún svaraði vísu fyrir vísu alla nóttina. Loks kvað hún: „Dagur er í austri. Stattu og vertu að steini, en engum þó að meini.“ Um morguninn stóð steinn á stéttinni. |
| `jolakottur` | Köttur Grýlu sem tekur þá sem fá enga nýja flík fyrir jólin. | `=spjald` | Jólakötturinn fór um sveitir á jólanótt og tók þá sem höfðu enga nýja flík fengið, eða át að minnsta kosti jólamatinn þeirra: það hét að fara í jólaköttinn. Því kepptist fólk við að ljúka ullarvinnunni fyrir jól, og þeir sem voru duglegir fengu flík að launum. |
| `gryla` | Tröllkona í fjöllunum, móðir jólasveinanna, sem ber óþekk börn heim í poka. | `=spjald` | Grýla er nefnd þegar á þrettándu öld og var þá sögð hafa fimmtán hala. Hún býr í fjöllunum með Leppalúða, jólasveinunum og jólakettinum og fer til byggða um jólin að sækja óþekk börn í pokann sinn. Hún hefur oft verið sögð dauð, en hún lifnar við í hvert sinn sem börn fara að óhlýðnast. |
| `djakni` | Dauður djákni sem reið til unnustu sinnar á jólanótt. | `=spjald` | Djákninn á Myrká drukknaði í Hörgá á leið til Guðrúnar, unnustu sinnar. Á aðfangadagskvöld kom hann samt ríðandi að sækja hana, og þegar tunglið skein á hnakkann á honum sá hún í bera hauskúpuna. „Máninn líður, dauðinn ríður,“ kvað hann, og kallaði hana Garúnu, því draugur getur ekki nefnt guðs nafn. Við sáluhliðið hringdi hún klukkunni, og þá steyptist hann í opna gröf. |
| `ormur` | Ormur sem óx á gulli og liggur í Lagarfljóti. | `=spjald` | Stúlka við Lagarfljót lagði lyngorm á gullhring í öskju, því þá átti gullið að vaxa. Ormurinn óx svo að askjan sprakk, og í skelfingu kastaði hún öllu saman í Fljótið. Þar varð hann að ógurlegum ormi sem spjó eitri á land, þar til tveir Finnar bundu hann við botninn, á haus og sporði. Þegar kryppurnar sjást upp úr vatninu boðar það ill tíðindi. |

## Atburðir og fundir (`event:` og `encounter:`)

| id | Séð | Þekkt | Sagan |
|---|---|---|---|
| `event:alfasteinn` | Steinn sem huldufólk býr í og ekki má hrófla við. | Gjöf á steininn launar sig. Sá sem ber á hann fær óvini yfir sig. | Álfar og huldufólk búa í steinum og hólum, og sá sem braut álfastein eða sló álfhól missti fé sitt eða heilsu. Enn í dag eru vegir á Íslandi lagðir í sveig fram hjá slíkum steinum. |
| `event:haugaeldur` | Blár logi sem brennur yfir fólgnu fé. | Þar sem eldurinn logar er fé í jörðu. Sá sem grefur getur vakið þann sem á það. | Haugaeldur, eða vafurlogi, sést brenna á nóttunni yfir haugum og stöðum þar sem fé er fólgið. Sá sem gróf eftir fénu mátti ekki líta um öxl, því þá sýndist honum bærinn standa í björtu báli. Hlypi hann til að bjarga var holan fallin saman þegar hann kom aftur. |
| `event:krummi` | Hrafninn veit meira en aðrir fuglar og man þeim sem gefur honum. | Gefðu honum bita og hann sýnir þér alla hæðina. | „Guð launar fyrir hrafninn,“ segir máltækið. Stúlka sem alltaf gaf bæjarhrafninum elti hann einn morgun upp í brekku, þar sem hann lét eins og hann hefði fundið eitthvað. Rétt á meðan féll skriða á bæinn, og hún ein komst lífs af. |
| `event:dvergasteinn` | Steinn þar sem dvergar búa og smíða. | Dvergarnir brýna vopnið fyrir silfur. | Dvergar búa í steinum og eru mestir smiðir allra vætta: þeir smíðuðu hamar Þórs og spjót Óðins. Sá sem gerði dvergi greiða fékk grip að launum sem brást aldrei. Á Seyðisfirði stendur Dvergasteinn, sem sagt er að hafi siglt yfir fjörðinn á eftir kirkjunni þegar hún var flutt. |
| `event:draugaljos` | Ljós sem svífur í myrkrinu og enginn heldur á. | Sá sem eltir ljósið finnur eitthvað, en ekki alltaf það sem hann vildi. | Draugaljós eða hrævareldar eru dauf ljós sem sjást svífa yfir mýrum og kirkjugörðum. Þeir sem eltu þau villtust af leið, því ljósið hörfar alltaf jafn langt undan. |
| `encounter:fylgja` | Hverjum manni fylgir fylgja, oftast í dýrslíki. | Réttu henni höndina og hún fylgir þér út hæðina. Gefðu henni bita og hún fylgir þér út runið. | Fylgja fylgir hverjum manni frá fæðingu og fer oftast á undan honum. Hún er í líki dýrs sem lýsir skapi mannsins: refur fylgir slægum manni, björn hraustum. Skyggnir menn sáu fylgjuna koma á bæ á undan gestinum. |
| `encounter:oskasteinn` | Steinn sem veitir eina ósk þeim sem finnur hann. | Ein ósk, og hún rætist strax. | Óskasteinar finnast aðeins á Jónsmessunótt. Þá fljóta náttúrusteinar upp í tjörn uppi á Tindastóli, og hver þeirra hefur sína náttúru: óskasteinn, lausnarsteinn og hulinhjálmssteinn. |
| `event:dys` | Grjóthrúga yfir þeim sem fékk ekki leg í vígðri mold. | Steinn í dysina tryggir næstu verðlaun. Sá sem rýfur hana fær silfur og þann dauða á eftir sér. | Sakamenn, galdramenn og þeir sem fyrirfóru sér voru dysjaðir utan kirkjugarðs, oft við alfaraveg. Hver sem fór þar hjá í fyrsta sinn átti að kasta steini í dysina, annars gekk ferðin illa. Þannig stækkuðu dysjarnar með hverri kynslóð og sá dauði lá kyrr. |
| `event:tilberasmjor` | Smjör strokkað úr mjólk sem tilberi stal. | Sá sem borðar það ber meira lýsi, en tilberar sækja að honum út hæðina. Krossmark breytir því í lýsi. | Tilberasmjör lítur út eins og annað smjör, en sé gert krossmark yfir því eða rist á það smjörhnútur springur það í froðu eða molnar. Þess vegna ristu konur kross í smjörið sitt áður en þær seldu það. |
| `event:nykurtjorn` | Tjörn þar sem grár hestur stendur á bakkanum. | Á baki hans kemstu að Boss-salnum, eða í tjörnina. Nafnið fælir hann. | Við mörg vötn á Íslandi er sagt frá gráum hesti sem stóð á bakkanum, spakur og fallegur. Sá sem lagði á hann beisli eða settist á bak var fastur og hesturinn hljóp með hann í vatnið. Ráðið var að líta á hófana áður en sest var á bak. |
| `event:baeli` | Skúti á fjöllum þar sem útilegumenn hafast við. | Þeir gefa þér að borða en geta rænt þig. Sá sem stelur úr pottinum þarf að berjast. | Byggðamenn sem villtust á fjöllum sögðust stundum hafa komið í dali sem enginn vissi af, þar sem útilegumenn bjuggu með fé sitt. Sumum var tekið vel og fylgt til byggða gegn loforði um þögn. Aðrir sáust aldrei aftur. |
| `event:graskinna` | Galdrabók í gráu skinni sem geymd var á biskupsstólunum. | Lesturinn gefur galdrastaf en kostar hámarkslíf út runið. Bruninn gefur lýsi. | Gráskinna lá á Hólum og önnur í Skálholti. Fyrri hlutinn var ritaður venjulegu letri og kenndi meinlausan galdur, glímugaldur og lófalist. Seinni hlutinn var með villuletri og kenndi svartagaldur, og þeir sem lásu hann seldu sig um leið. |
| `encounter:saemundur` | Lærðasti maður Íslands, sem nam í Svartaskóla og lék á Kölska. | Veðmál við Kölska tvöfaldar silfrið þitt eða tekur það allt. Ráð Sæmundar kostar silfur og sýnir hæðina. | Sæmundur fróði nam í Svartaskóla, þar sem Kölski átti að hirða þann sem síðastur gekk út. Sæmundur gekk síðastur, en Kölski greip aðeins kápuna hans. Heim til Íslands reið hann á Kölska í selslíki og sló hann í hausinn með Saltaranum þegar landið sást, svo selurinn sökk og Sæmundur synti í land. |
| `encounter:marbendill` | Maður úr sjónum sem dreginn var á færi. | Fyrir silfur sýnir hann þér kistuna, Elite-herbergið og það sem falið er. | Bóndi dró marbendil á færi og fór með hann heim. Þrisvar hló marbendill á leiðinni: þegar bóndi sparkaði í hundinn sem fagnaði honum, þegar hann hrasaði um þúfu og bölvaði henni, og þegar hann faðmaði konu sína. Skýringuna fékk bóndi gegn því að sleppa honum: hundurinn unni honum en konan sveik hann, og undir þúfunni lá gull. |
| `encounter:huldufolk` | Fólkið sem býr í hólum og steinum og sést aðeins þegar það vill. | Stattu grafkyrr meðan lestin fer hjá og þú færð rún. Minnsta hreyfing og þú færð ekkert. | Á nýársnótt flytur huldufólkið búferlum. Sá sem sat þá á krossgötum sá það koma úr öllum áttum, og það bauð honum gull, klæði og mat til að fá hann til að tala. Fúsi sat lengi og þagði, en stóðst ekki flotið og sagði: „Sjaldan hef ég flotinu neitað.“ Þá hvarf allt saman og hann varð aldrei samur. |

## Bragur og Galdraveður (`mood:`)

| id | Séð | Þekkt | Sagan |
|---|---|---|---|
| `hrun` | Í hellum losnar grjót úr loftinu þegar fjallið hreyfir sig. | Dropasteinar falla þar sem rauði hringurinn sést. Stattu ekki undir þeim. | Hraunhellar verða til þegar hraun rennur undan storknaðri skorpu, og þakið er misþykkt. Menn sem leituðu skjóls í hellum sögðu að tröllin hristu fjallið þegar hrundi úr loftinu. |
| `skafrenningur` | Lausamjöll sem vindurinn rekur með jörðu svo ekki sér út úr augum. | Vindurinn ber allt með sér, líka þig. Reiknaðu með honum. | Í skafrenningi urðu menn úti milli bæja þótt stutt væri að fara. Ráðið var að grafa sig í fönn og bíða, því sá sem hélt áfram gekk í hringi. Margar afturgöngur sagnanna eru menn sem urðu úti í slíku veðri. |
| `glodagos` | Jörðin opnast og spýr glóð þar sem eldur býr undir. | Glóðin gýs þar sem rauði hringurinn sést. Farðu af honum. | Í Skaftáreldum 1783 opnaðist jörðin á langri sprungu og hraunið rann til byggða. Séra Jón Steingrímsson söng eldmessuna á Kirkjubæjarklaustri meðan hraunið stefndi á kirkjuna, og það stöðvaðist skammt frá. |
| `galdravedur` | Veður sem galdramaður magnar og sendir á óvin sinn. | Veðrið skellur á í göngunum milli bardaga, á 2. og 3. hæð, og eitthvað kemur með því. | Galdramenn gátu gert gerningaveður: storm, þoku eða hríð sem skall á úr heiðskíru lofti og elti einn mann eða eitt skip. Slíku veðri fylgdi oft sending, og það lægði jafn snöggt og það kom þegar verkinu var lokið. |

## Rúnir (`rune:`; allar nema bandrúnir)

`Þekkt` er alltaf `=effect`.

| id | Séð | Sagan |
|---|---|---|
| `fe` | „Fé er frænda róg og flæðar viti.“ Svo segir rúnakvæðið. | Fé er fyrsta rún rúnaraðarinnar og merkti upphaflega búfé, því í því lá auðurinn. Kvæðið varar við: auður vekur deilur með frændum. Gull er þar kallað flæðar viti, eldur hafsins. |
| `ur` | „Úr er skýja grátur og skára þverrir.“ | Úr er úði eða súld: fíngerð rigning sem spillir heyinu og hirðirinn hatar. Í eldri rúnaröðinni var rúnin kennd við úruxann, villinautið mikla. |
| `thurs` | „Þurs er kvenna kvöl og kletta búi.“ | Þurs er jötunn eða tröll sem býr í klettum. Í Skírnismálum hótar Skírnir Gerði því að rista henni þurs og þrjá stafi: ergi, æði og óþola. Rúnin þótti því hættuleg. |
| `oss` | „Óss er aldingautur og Ásgarðs jöfur.“ | Óss merkir ás, og hér er átt við Óðin sjálfan, höfðingja Ásgarðs. Óðinn hékk níu nætur á vindga meiði til að nema rúnirnar. |
| `reid` | „Reið er sitjandi sæla og snúðug ferð.“ | Reið er ferð á hestbaki: sæla þess sem situr en erfiði hestsins, eins og kvæðið segir. Þegar Þór ekur reið sinni yfir himininn heyrast þrumur. |
| `kaun` | „Kaun er barna böl og bardaga för.“ | Kaun er sár eða kýli. Í fornensku rúnaröðinni heitir sama rún kyndill, og sárið svíður eins og eldur. |
| `hagall` | „Hagall er kaldakorn og krapadrífa.“ | Hagall er hagl: kaldasta korn sem fellur af himni. Kvæðið kallar það snáka sótt, því ormar þola ekki kulda. Við rúnina er kennd önnur ætt rúnaraðarinnar, Hagalsætt. |
| `naud` | „Nauð er þýjar þrá og þungur kostur.“ | Nauð er neyð og þvingun, hlutskipti ambáttarinnar. Í Sigurdrífumálum er Sigurði kennt að merkja nauð á nögl sér, svo hann verði ekki svikinn í drykk. |
| `iss` | „Íss er árbörkur og unnar þak.“ | Ísinn er börkur árinnar og þak öldunnar, segir kvæðið, og feigra manna fár, því hann svíkur þann sem treystir honum. Rúnin er eitt beint strik, einfaldasta rún raðarinnar. |
| `ar` | „Ár er gumna góði og gott sumar.“ | Ár merkir árferði og uppskeru. Blótað var til árs og friðar, og konungur sem færði þjóð sinni ekki gott ár var stundum sjálfur blótaður. |
| `sol` | „Sól er skýja skjöldur og skínandi röðull.“ | Sólin er skjöldur skýjanna og dauði íssins. Í goðafræðinni ekur Sól vagni yfir himininn og úlfurinn Sköll eltir hana. Í ragnarökum nær hann henni. |
| `tyr` | „Týr er einhendur ás og úlfs leifar.“ | Týr lagði hönd sína í gin Fenrisúlfs að veði meðan æsir bundu hann, og missti hana. Sigurdrífa kennir að rista sigrúnir á hjalt sverðsins og nefna tvisvar Tý. |
| `bjarkan` | „Bjarkan er laufgað lim og lítið tré.“ | Bjarkan er björkin, eina tréð sem myndaði skóga á Íslandi við landnám. Rúnin er kennd við vor, vöxt og ungviði. |
| `madur` | „Maður er manns gaman og moldar auki.“ | Fyrri hlutinn stendur líka í Hávamálum: maður er manns gaman. Kvæðið bætir við að hann sé moldar auki, því til moldar hverfur hann aftur. |
| `logur` | „Lögur er vellandi vatn og víður ketill.“ | Lögur er vatn, haf og foss. Sigurdrífa kennir brimrúnir sem ristar eru á stafn og stýri til að bjarga skipum á sundi. |
| `yr` | „Ýr er bendur bogi og brotgjarnt járn.“ | Ýr er ýviðurinn, sem bestu bogarnir voru gerðir úr, og því merkir orðið líka boga. Hún er síðasta rún yngri rúnaraðarinnar. Ullur, bogaásinn, býr á Ýdölum. |
| `aegishjalmur` | Galdrastafur sem vekur ótta hjá óvinum þess sem ber hann. | Fáfnir bar ægishjálm þar sem hann lá á gullinu, og enginn þorði nærri honum. Í galdrabókum er stafurinn átta armar út frá miðju og skal bera hann milli augnanna. |
| `vegvisir` | Galdrastafur sem vísar veginn í hríð og myrkri. | Í handriti frá nítjándu öld segir að sá sem beri þennan staf villist hvorki í hríðum né vondu veðri, þótt hann sé ókunnugur. Stafurinn er átta armar og hver með sitt merki. |
| `jor` | Rún hestsins úr eldri rúnaröðinni. | Jór er gamalt orð um hest. Í eldri rúnaröðinni, sem hafði tuttugu og fjórar rúnir, átti hesturinn sína rún, en hún féll niður þegar rúnunum fækkaði í sextán. Óðinn reið Sleipni, sem hafði átta fætur. |
| `vend` | Rún gleðinnar úr eldri rúnaröðinni. | Rúnin merkir gleði eða unað. Engilsaxar notuðu hana líka sem bókstaf. Hún féll niður á Norðurlöndum þegar rúnunum fækkaði. |
| `ing` | Rún Freys, sem hét líka Yngvi. | Ing eða Yngvi er annað nafn Freys, guðs árs og frjósemi. Af honum töldu Ynglingar, konungar Svía, sig komna. |
| `gjof` | Rún gjafarinnar, tvö strik í kross. | „Ey sér til gildis gjöf,“ segir í Hávamálum: gjöf krefst alltaf endurgjalds. Rúnin er tvö strik í kross, eins og tvær hendur sem mætast. |
| `elgur` | Varnarrún með þrjá arma upp. | Rúnin er kennd við elginn og horn hans, eða við hönd sem lyft er til varnar. Hún er aðeins í eldri rúnaröðinni. |
| `perd` | Dularfyllsta rúnin: enginn veit með vissu hvað nafnið merkir. | Nafn rúnarinnar er aðeins þekkt úr fornensku rúnakvæði, þar sem hún er skemmtun manna í ölsal. Sumir halda að hún sé teningabikar, aðrir tafl. Hún stendur því fyrir það sem er hulið. |
| `odal` | Rún ættaróðalsins. | Óðal er jörð sem gengið hefur í arf í ættinni mann fram af manni og verður ekki seld úr henni. Rúnin stendur við enda eldri rúnaraðarinnar. |
| `dagur` | Rún dagsins og birtunnar. | Dagur er sonur Nætur og ríður Skinfaxa yfir himininn, og fax hestsins lýsir loft og jörð. Rúnin stendur við enda eldri rúnaraðarinnar, við hlið óðals. |

Rún sem er í `catalog()` en ekki í þessari töflu (t.d. ný rún síðari pakka): prófið fellur með nafni hennar; pakki hennar skráir textann sjálfur.

## Galdrastafir (`stave:`)

`Séð` er alltaf `=origin` og `Þekkt` alltaf `=effect`.

| id | Sagan |
|---|---|
| `kaupaloki` | Kaupaloki er stafur úr íslenskum galdrakverum. Hann átti að rista á beykispjald og bera á brjósti sér, og þá gengu kaup og sölur þeim í vil sem bar hann. |
| `veidistafur` | Fiskimenn ristu aflastafi á vaðsteina, öngla eða sjálfan bátinn. Aflinn réð því hvort heimilið lifði veturinn, og því voru veiðistafir meðal algengustu galdrastafa. |
| `ginfaxi` | Ginfaxi er glímustafur og var hafður undir tánum í vinstri skó, en félagi hans Gapaldur undir hælnum í þeim hægri. Þá féll glímumaðurinn ekki. |
| `rosahringur` | Rosahringur minni er varnarstafur úr galdrakverum: hringur með stöfum innan í, ristur gegn óvinum, sendingum og illum öndum. Nafnið er dregið af rosabaugnum um tunglið. |
| `thjofastafur` | Þjófastafi notuðu menn til að komast að því hver hefði stolið frá þeim. Stafurinn var ristur í botn á trogi með vatni, og þá átti mynd þjófsins að birtast í vatninu. |
| `draumstafur` | Draumstafur var ristur á silfur eða hvítt skinn á Jónsmessunótt og lagður undir höfuðið. Þá dreymdi mann það sem hann vildi vita. |

## Vopn (`weapon:`)

`Þekkt` er alltaf `=style`.

| id | Séð | Sagan |
|---|---|---|
| `atgeir` | Vopn Gunnars á Hlíðarenda, bæði til höggs og lags. | Gunnar á Hlíðarenda vann atgeirinn af víkingi og bar hann síðan alla ævi. Atgeirinn söng hátt áður en hann varð manns bani, og þá vissi Gunnar hvað í vændum var. |
| `sax` | Stutt, eineggjað sverð. | Grettir sterki hafði saxið Kársnaut úr haugi Kárs gamla og skildi það aldrei við sig. Þegar hann var veginn í Drangey héldu dauðir fingurnir svo fast um meðalkaflann að höggva varð höndina af til að ná því. |
| `slongva` | Ól og steinn: vopn smalans. | Slöngvan er elsta skotvopnið og þarf ekkert nema ól og stein úr fjörunni. Í fornum sögum er henni beitt í sjóorrustum, og útilegumenn sagnanna kasta grjóti af sömu list. |
| `stafur` | Stafur sem galdrastafir eru ristir á. | Völvur fornaldar báru staf, og af honum er nafn þeirra dregið: völva merkir stafberi. Galdramenn síðari alda ristu stafi sína á tré og báru á sér, og á galdraöld voru menn brenndir fyrir minna. |
| `rimmugygur` | Öxi Skarphéðins Njálssonar. | Skarphéðinn Njálsson bar öxina Rimmugýgi, og nafnið merkir orrustutröllkona. Á Markarfljóti renndi hann sér fótskriðu á ísnum fram hjá óvinum sínum og hjó Þráin Sigfússon í höfuðið svo jaxlarnir féllu á ísinn. |
| `bogi` | Vopn Gunnars á Hlíðarenda í síðustu vörn hans. | Gunnar varðist einn í skála sínum með boganum þar til strengurinn var höggvinn í sundur. Hann bað Hallgerði um tvo lokka úr hári hennar í nýjan streng. Hún minnti hann á kinnhestinn sem hann hafði gefið henni og neitaði. |
| `fotbitur` | Sverðið sem lagt var á að yrði ættinni að bana. | Þuríður Ólafsdóttir tók sverðið Fótbít af Geirmundi gný þegar hann yfirgaf hana, og hann mælti svo um að það yrði þeim manni að bana sem mestur skaði væri að í ætt hennar. Bolli Þorleiksson fékk sverðið, og með því vá hann Kjartan Ólafsson, fóstbróður sinn. |

## Fólk og staðir (`person:`, `place:`, `variant:`)

| id | Séð | Þekkt | Sagan |
|---|---|---|---|
| `person:sunna` | Vinnukona með rauða húfu, lopapeysu og síðasta lampann. Hún segir ekkert; lampinn talar fyrir hana. | Sex líf, Dash og Blossi. Lýsið er ljósið hennar. | Á hverjum bæ var einhver sem gekk síðastur til náða og gætti þess að ljósið dæi ekki, oft yngsta vinnukonan. Sunna ber nafn sólarinnar, sem hverfur í skammdeginu og snýr aftur á vetrarsólhvörfum. Þetta árið kom hún ekki aftur, og því fór Sunna að sækja hana. |
| `person:amma` | Situr við eldinn og prjónar. Hún tekur silfur og gefur flíkur sem endast milli runs. Enginn fer í jólaköttinn á hennar vakt. | Flíkurnar sem hún prjónar fylgja þér í hvert run. | Á kvöldvökunni sat fólkið í baðstofunni við eitt ljós: konur spunnu og prjónuðu, karlar kembdu, og einn las sögur eða kvað rímur. Fyrir jól var keppst við, því hver heimilismaður átti að fá nýja flík. |
| `person:huldukona` | Býr í steininum. Ein á hverri hæð, í bláum kjól, og selur lýsi, hjarta eða rún fyrir silfur. | Hún tekur aðeins silfrið sem þú hefur safnað í þessu runi. | Huldufólk er sagt komið af þeim börnum Evu sem hún faldi fyrir Guði, því þau voru óþvegin. „Það sem á að vera hulið fyrir mér skal vera hulið fyrir mönnum,“ sagði hann. Sá sem hjálpar huldukonu í neyð fær það ríkulega launað. |
| `place:hraunhellar` | Hellar sem urðu til þegar hraun rann undan storknaðri skorpu. | Fyrsta hæðin. Varastu glóandi sprungurnar. Innst bíður Nátttröllið, eða Djákninn. | Í Surtshelli, stærsta hraunhelli landsins, bjuggu Hellismenn, átján útilegumenn sem rændu fé bænda þar til þeir voru sviknir og drepnir. Hellirinn er kenndur við Surt, eldjötuninn sem brennir heiminn í ragnarökum. |
| `place:ishellar` | Hellar undir jöklinum þar sem svellið liggur allt árið. | Önnur hæðin. Á svellinu rennurðu lengra en þú ætlar. Innst bíður Jólakötturinn, eða Ormurinn. | Sagt var að tröll og útilegumenn byggju í dölum inni í jöklunum, og Bárður Snæfellsás gekk sjálfur í jökulinn og gerðist landvættur. Þeir sem týndust á jökli komu stundum fram áratugum síðar, þar sem skriðjökullinn skilaði þeim. |
| `place:gryluhellir` | Hellir Grýlu og Leppalúða, þar sem potturinn stendur á hlóðum. | Þriðja hæðin. Jólasveinarnir verja móður sína. Innst bíður Grýla. | Margir staðir á Íslandi eru kenndir við Grýlu og hver sveit átti sinn Grýluhelli. Þar sýður hún í potti sínum það sem hún ber heim í pokanum, og þar sofa jólasveinarnir til 12. desember, þegar sá fyrsti leggur af stað til byggða. |
| `variant:blotsteinn` | Steinn með skál, þar sem blótað var til heilla í heiðni. | Ein fórn: tvö líf fyrir rún, lýsi fyrir Rauðskinnublað eða silfur fyrir nýtt hjarta. | Í heiðni var blótað við steina, og á blótsteini stóð hlautbollinn með blóði fórnardýrsins. Eftir kristnitöku mátti enn blóta á laun, en ekki ef vottum varð við komið. |
| `variant:leyniherbergi` | Afhellir bak við sprunginn vegg. | Sprungan glitrar í ljósi eldstæðis eða Blossa. Blossi eða þrjú högg opna vegginn. | Útilegumenn og þjófar földu fé sitt í afhellum og hlóðu fyrir munnann. Um allt land eru sögur af kistum sem liggja enn í slíkum fylgsnum, því sá sem faldi sagði engum frá áður en hann dó. |
| `variant:alagablettur` | Blettur sem ekki má slá né hrófla við. | Rjúfðu álögin eftir bardagann og bölvuð bylgja kemur. Sá sem stenst hana fær laun. | Á mörgum bæjum er blettur í túninu sem aldrei má slá. Bóndinn sem sló hann samt missti bestu kúna sína, barn sitt eða vitið, og því létu menn blettinn standa óhreyfðan öld fram af öld. |
| `place:krossgotur` | Þar sem fjórir vegir mætast og sést til fjögurra kirkna. | Milli hæða bjóða álfarnir gjöf með kvöð. Sá sem þegir fær eitt líf. | Á nýársnótt mátti sitja úti á krossgötum. Þá komu álfar úr öllum áttum og buðu gull og gersemar, en sá sem svaraði eða þáði varð vitstola. Sá sem þagði til dögunar sagði: „Guði sé lof, nú er dagur um allt loft.“ Þá hurfu álfarnir en gersemarnar urðu eftir. |

Afbrigði herbergis (`variant`) sem er í `catalog()` en ekki hér: prófið fellur með nafni þess.

## Jólasveinar (`sveinn:<n>`; aðeins þeir sem eiga enga færslu sem vera eða Elite)

`Þekkt` er alltaf `=stig`.

| id | Nafn | Séð | Sagan |
|---|---|---|---|
| `sveinn:1` | Stekkjarstaur | Fyrsti jólasveinninn, stirður eins og tré. | Stekkjarstaur kemur fyrstur til byggða, 12. desember. Hann laumaðist í fjárhúsin og vildi sjúga ærnar, en hann hafði staurfætur og gat ekki beygt sig, svo það gekk illa. |
| `sveinn:4` | Þvörusleikir | Jólasveinninn mjói sem sleikir þvöruna. | Þvörusleikir er fjórði jólasveinninn og kemur 15. desember. Hann er mjór eins og girðingarstaur og beið þess að eldabuskan brygði sér frá. Þá greip hann þvöruna úr pottinum og sleikti hana. |
| `sveinn:5` | Pottaskefill | Jólasveinninn sem skefur pottana að innan. | Pottaskefill er fimmti jólasveinninn og kemur 16. desember. Þegar börnin fengu skófirnar úr pottinum barði hann að dyrum, og meðan þau hlupu til dyra skóf hann pottinn sjálfur. |
| `sveinn:6` | Askasleikir | Jólasveinninn sem bíður undir rúminu eftir öskunum. | Askasleikir er sjötti jólasveinninn og kemur 17. desember. Fólk át úr öskum með loki og setti þá á gólfið fyrir hund og kött. Þá skaust hann undan rúminu og sleikti askana á undan þeim. |

## Viðmót (`strings.CODEX_UI`, eða sú tafla sem pakkinn velur)

| Lykill | Texti |
|---|---|
| titill | Sagnakver |
| ábending (`PROMPTS["sagnakver"]`) | [E] Sagnakverið |
| hint | [W/S] velja · [A/D] flokkur · [Esc] loka |
| yfirlit | {n} / {total} · {pct}% |
| óséð nafn | ??? |
| fyrirsagnir þrepa | Í þjóðtrúnni · Í leiknum · Sagan |
| flokkar | Verur · Elite · Bossar · Atburðir og fundir · Bragur og Galdraveður · Rúnir · Galdrastafir · Vopn · Fólk og staðir · Jólasveinar |
| teljarar | Dráp: {n} / {m} · Sigrar: {n} / {m} · Birtingar: {n} / {m} · Val: {n} / {m} · Bardagar: {n} / {m} · Run: {n} / {m} · Kaup: {n} / {m} |
| afrekið | Sagnakverið fullt · Fylltu Sagnakverið. |

## Heimildir textanna

Þjóðsögur Jóns Árnasonar (verur, Bossar, atburðir, fundir), íslenska rúnakvæðið og eddukvæði (rúnir), Njála, Laxdæla og Grettis saga (vopn), íslensk galdrakver (stafir). Textarnir eru endursagnir aðallotunnar (gervigreind) og þarf mannlegan yfirlestur á málfari og þjóðtrú; þeir eru taldir upp undir „Fyrir notandann að meta“ í `PROGRESS.md`.
