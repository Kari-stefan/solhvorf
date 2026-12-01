"""V38 · Sagnakver (PLAN-V3.md, V38): efni pakkans.

Allir textar eru ORÐRÉTT úr `tools/v3/efni_V38.md` (aðallotan skrifar þá; notandinn les yfir
í lokin). Textar sem eru þegar til í leiknum standa hér sem tilvísanir (`=spjald`,
`=effect`, `=origin`, `=style`, `=stig`) og `meta/codex.py` les þá úr kóðanum við teikningu,
svo þeir séu alltaf þeir sömu.

Einingin flytur hvorki inn pygame né `solhvorf.meta` (X17, SAMEIGINLEGT.md 1. liður): skráin
(`catalog_keys`), þrepin (`progress`), hlustendurnir og `check` afreksins `codex_full` eru
hrein Python-rökfræði hér, og `meta/codex.py` flytur hana inn. Efnisskráin sem pakkinn
skráir sig í (`reg`) er geymd í `_STATE` svo hlustendurnir og `check` sjái allt skráð efni.

- `strings.CODEX["<kind>:<id>"] = {"lore", "rule", "story"}` (Séð, Þekkt, Sagan).
- `strings.CODEX_UI`, `strings.CODEX_NAMES` (nöfn sem eru ekki til í töflu: Sunna, Amma og
  Huldukonan úr DESIGN.md, Galdraveður og Krossgötur), `strings.PROMPTS["sagnakver"]`.
- Vistun: `meta.codex = {"seen": [], "new": [], "counts": {}}` (klemmt). Þrep er reiknað
  við lestur úr `stats` og `meta` sem eru til; `counts` geymir það sem vantar (rúnir,
  stafir, atburðir, bragir, Elite-dráp eftir afbrigði, birtingar Skuggabaldurs, kaup hjá
  Huldukonunni, afbrigði herbergja, Krossgötur). `tiers` (búið til við fyrstu notkun) man
  hæsta þrep hverrar færslu sem hefur verið tilkynnt, svo færsla sem nær nýju þrepi fari í
  `new` þar til hún er opnuð í kverinu.
- Afrekið `codex_full` (34.): `check` skilar 1 þegar öll þrep allra færslna hafa náðst.
- Sprite `v38_kver`: kverið á gólfinu í baðstofunni (`hub_features/sagnakver.py`).
"""

import weakref

from ...config import PALETTE

# ── Tilvísanir í texta sem eru til (efnisskjalið, „Hvernig taflan er lesin“) ──
REF_CARD = "=spjald"
REF_EFFECT = "=effect"
REF_ORIGIN = "=origin"
REF_STYLE = "=style"
REF_STIG = "=stig"
REFS = (REF_CARD, REF_EFFECT, REF_ORIGIN, REF_STYLE, REF_STIG)
TEXT_FIELDS = ("lore", "rule", "story")

# ── Verur (`enemy:`): (Séð, Þekkt, Sagan) ──
ENEMY_TEXTS = {
    "draugur": (
        "Uppvakningur sem þolir illa birtu.", REF_CARD,
        "Draugar voru þeir sem lágu ekki kyrrir í gröfinni: afturgöngur sem gengu sjálfar, "
        "eða uppvakningar sem galdramenn vöktu upp og sendu á aðra. Þeir voru sterkastir í "
        "skammdeginu og fóru um í myrkri. Ljós, vígð mold og kirkjuklukkur héldu þeim frá "
        "bæjum."),
    "tilberi": (
        "Galdravera úr rifbeini og ull, send til að stela.", REF_CARD,
        "Kona sem vildi eignast tilbera stal rifbeini úr kirkjugarði á hvítasunnumorgun, "
        "vafði það grárri ull og bar það á brjósti sér. Tilberinn saug mjólk úr ám og kúm "
        "nágrannanna og ældi henni í strokk móður sinnar. Úr því varð tilberasmjör."),
    "utilegumadur": (
        "Sekur maður sem lifir á fjöllum og kastar grjóti að ferðalöngum.", REF_CARD,
        "Útilegumenn voru sekir menn sem flúðu í óbyggðir og lifðu þar á sauðaþjófnaði. "
        "Sögurnar segja frá huldum dölum inni á öræfum þar sem þeir bjuggu í friði fyrir "
        "byggðamönnum. Frægust voru Fjalla-Eyvindur og Halla, sem lifðu í útlegð í tuttugu "
        "ár."),
    "utburdur": (
        "Barn sem var borið út óskírt og vælir í vindinum.", REF_CARD,
        "Útburður er barn sem var borið út og skilið eftir til að deyja, óskírt og "
        "nafnlaust. Hann skríður á öðru hné og öðrum olnboga og vælir sárast á undan vondum "
        "veðrum. Einn kvað á glugga móður sinnar: „Móðir mín í kví, kví, kvíddu ekki því, "
        "því; ég skal ljá þér duluna mína að dansa í.“"),
    "nykur": (
        "Grár hestur úr vötnum með öfuga hófa.", REF_CARD,
        "Nykurinn býr í vötnum og kemur á land sem grár hestur, en hófarnir snúa öfugt. Sá "
        "sem sest á bak festist við hann og nykurinn hleypur með hann beint út í vatnið. "
        "Hann þolir ekki að heyra nafn sitt: þá fælist hann og hverfur. Þegar ísa brestur á "
        "vetrum er sagt að nykurinn hneggi."),
    "skoffin": (
        "Afkvæmi refs og kattar; augnaráðið drepur.", REF_CARD,
        "Skoffín er afkvæmi refs og kattar, og er kötturinn móðirin. Allt sem það lítur á "
        "deyr samstundis. Það verður aðeins unnið með því að það sjái sjálft sig í spegli, "
        "eða með silfurhnappi sem skotið er úr byssu."),
    "skotta": (
        "Ættardraugur með skotthúfu sem fylgir fólki og gerir því óleik.", REF_CARD,
        "Skottur voru kvendraugar sem galdramenn vöktu upp og sendu á óvini sína, og þær "
        "fylgdu síðan ættinni í níu liði. Nafnið fá þær af húfunni: skotthúfan sneri öfugt "
        "og skúfurinn lafði aftur á bakið eins og skott. Þær drápu fé, hræddu fólk og komu á "
        "bæi á undan þeim sem þær fylgdu."),
    "stufur": (
        "Minnsti jólasveinninn.", REF_CARD,
        "Stúfur er þriðji jólasveinninn og kemur til byggða 14. desember. Hann er minnstur "
        "þeirra bræðra og hét áður Pönnuskefill, því hann krækti sér í pönnurnar og skóf úr "
        "þeim agnirnar sem brunnu við."),
    "hurdaskellir": (
        "Jólasveinninn sem skellir hurðum svo allt nötrar.", REF_CARD,
        "Hurðaskellir er sjöundi jólasveinninn og kemur 18. desember. Hann skellir hurðum um "
        "nætur svo enginn fær sofið á bænum, og honum þykir ekkert að því þótt marri í "
        "hjörunum."),
    "ketkrokur": (
        "Jólasveinninn sem krækir sér í kjöt með löngum krók.", REF_CARD,
        "Ketkrókur er tólfti jólasveinninn og kemur á Þorláksmessu. Hann rak langan krók "
        "niður um eldhússtrompinn og krækti sér í hangikjötslæri sem hékk í rótinni."),
    "kertasnikir": (
        "Jólasveinninn sem eltir kertin.", REF_CARD,
        "Kertasníkir er þrettándi og síðasti jólasveinninn og kemur á aðfangadag. Hann elti "
        "börnin til að ná af þeim jólakertunum, sem voru úr tólg og því æt. Þegar hann er "
        "farinn aftur til fjalla á þrettándanum eru jólin úti."),
    "skuggabaldur": (
        "Afkvæmi kattar og tófu; vera úr myrkrinu.", REF_CARD,
        "Skuggabaldur er afkvæmi kattar og tófu, og er tófan móðirin. Hann leggst á fé bænda "
        "og engin byssa vinnur á honum. Þegar einn var loks unninn bað hann þess í "
        "andarslitrunum að kettinum á Bollastöðum yrði sagt að skuggabaldur hefði verið "
        "stunginn í dag. Þegar það var sagt á bænum stökk kötturinn á manninn og drap hann."),
    "sending": (
        "Draugur sem galdramaður vekur upp og sendir á óvin sinn.", REF_CARD,
        "Sending var uppvakningur sem galdramaður magnaði og sendi til að drepa tiltekinn "
        "mann. Hún gat komið sem maður, dýr, fluga eða gufa og fann þann sem hún var send á "
        "hvar sem hann faldi sig. Sá sem kunni meira fyrir sér gat snúið henni við og sent "
        "hana aftur á þann sem vakti hana upp."),
    "haugbui": (
        "Dauður fornmaður sem vakir yfir fé sínu í haugnum.", REF_CARD,
        "Haugbúi er fornmaður sem var heygður með vopnum sínum og fé og lifir áfram í "
        "haugnum. Yfir haugnum logar stundum blár eldur sem vísar á gullið. Grettir sterki "
        "braust í haug Kárs gamla, glímdi við haugbúann og hafði þaðan saxið góða."),
    "gluggagaegir": (
        "Jólasveinninn sem gægist á glugga.", REF_CARD,
        "Gluggagægir er tíundi jólasveinninn og kemur 21. desember. Hann lagðist á gluggana "
        "og gægðist inn til að sjá hvað væri þar inni sem hann gæti hnuplað síðar."),
    "thorgeirsboli": (
        "Hálffleginn kálfur sem galdramaður magnaði og dregur húðina á eftir sér.", REF_CARD,
        "Þorgeir Stefánsson, sem kallaður var Galdra-Geiri, vakti bolann upp norður í "
        "Fnjóskadal til að hefna sín á konu sem vildi hann ekki. Kálfurinn var fleginn aftur "
        "á malir og dregur húðina á eftir sér á halanum. Boli fylgdi síðan Þorgeiri og ætt "
        "hans og sást víða um Norðurland."),
    "afturganga": (
        "Dauður maður sem fær ekki frið í gröf sinni og gengur aftur.", REF_CARD,
        "Afturganga er sá sem gengur aftur af sjálfsdáðum: af heift, af ást, eða vegna "
        "peninga sem hann gróf í jörð. Fépúkar gengu aftur til að sitja á fé sínu og "
        "ástfangnir til að sækja þann sem þeir unnu. Ráðið var að finna hvað hélt þeim og "
        "leysa það, eða kveða þá niður."),
    "hverafugl": (
        "Fugl sem syndir á sjóðandi hverum og hverfur ofan í þá.", REF_CARD,
        "Hverafuglar sáust synda á sjóðandi hverum, dökkir og á stærð við litlar endur. "
        "Þegar komið var að þeim stungu þeir sér í hverinn og komu ekki upp aftur. Sumir "
        "sögðu að þeir væru sálir dauðra, og að þeir soðnuðu aðeins í köldu vatni."),
    "svipur": (
        "Mynd af manni sem birtist augnablik og hverfur aftur.", REF_CARD,
        "Svipur er mynd manns sem birtist snöggt og hverfur, oftast rétt áður en fréttin "
        "berst af láti hans. Skyggnir menn sáu svipi dauðra og feigra. Svipur gerir sjaldan "
        "mein, en sá sem sér hann veit að eitthvað hefur gerst."),
    "skeljaskrimsli": (
        "Skrímsli úr sjónum, alþakið skeljum sem hringlar í.", REF_CARD,
        "Skeljaskrímslið kemur úr sjó á land í skammdeginu, helst í dimmviðri. Það er á "
        "stærð við vetrung, með skeljar um allan skrokkinn, og það hringlar í þeim þegar það "
        "gengur. Hvorki högg né blý beit á skeljarnar; menn skutu á það silfurhnöppum."),
    "bjugnakraekir": (
        "Jólasveinninn sem klifrar upp í rjáfur og krækir í bjúgu.", REF_CARD,
        "Bjúgnakrækir er níundi jólasveinninn og kemur 20. desember. Hann var fimur að "
        "klifra, hentist upp í rjáfrin og sat þar á bita í sóti og reyk og át bjúgun sem "
        "héngu í eldhúsinu."),
    "skyrgamur": (
        "Jólasveinninn sem hámar í sig skyrið.", REF_CARD,
        "Skyrgámur er áttundi jólasveinninn og kemur 19. desember. Hann braut hlemminn ofan "
        "af skyrsánum og hámaði í sig þar til hann stóð á blístri."),
}

# ── Elite (`elite:`) ──
ELITE_TEXTS = {
    "mori": (
        "Karldraugur í mórauðri peysu sem fylgir ætt mann fram af manni.",
        "Tveir draugar fylgja honum og rísa aftur meðan hann lifir. Felldu Móra sjálfan.",
        "Mórar voru karldraugar og fengu nafn af mórauðri peysunni. Frægastur er "
        "Írafells-Móri: drengur sem varð úti og galdramaður vakti upp áður en hann var alveg "
        "dauður, svo hann þurfti mat og rúm eins og lifandi maður. Hann fylgdi ættinni í "
        "níu liði."),
    "eyvindur": (
        "Frægasti útilegumaður Íslands, þjófur og hagleiksmaður.",
        "Hann kastar þremur steinum í einu og stekkur til hliðar eftir hvert kast.",
        "Eyvindur Jónsson lagðist út um miðja átjándu öld og lifði í óbyggðum í um tuttugu "
        "ár með Höllu konu sinni. Hann var fóthvatur, syndur sem selur og svo hagur að hann "
        "fléttaði körfur sem héldu vatni. Rústir af bælum þeirra standa enn á Hveravöllum."),
    "tilberamodir": (
        "Konan sem bjó tilberann til og elur hann á blóði sínu.", REF_CARD,
        "Tilberamóðirin ól tilberann á blóði úr vörtu innan á læri sér. Þegar hún eltist og "
        "gat ekki lengur fætt hann sendi hún hann á fjall að tína saman öll lambaspörð á "
        "þremur afréttum. Tilberinn sprakk á því verki, og þannig losnaði hún við hann."),
    "vatnanykur": (
        "Nykur úr djúpu vatni, stærri og grárri en hinir.",
        "Áhlaup sem hittir ber þig með sér að veggnum. Dash losar þig.",
        "Börn settust eitt af öðru á bak gráum hesti við vatn, og bakið lengdist við hvert "
        "barn sem bættist við. Eitt þeirra sagði: „Ég nenni ekki á bak.“ Þá fældist hesturinn "
        "og hljóp í vatnið, því nennir er annað nafn nykursins og hann þolir ekki að heyra "
        "það."),
    "myvatnsskotta": (
        "Kvendraugur sem galdramaður við Mývatn vakti upp og sendi á óvin sinn.",
        "Kuldaskýið eltir þig. Hún hverfur þegar þú nálgast, en aðeins á tveggja sekúndna "
        "fresti: eltu hana strax aftur.",
        "Galdramaður við Mývatn drap förustúlku, vakti hana upp og sendi á óvin sinn. Skotta "
        "fylgdi síðan ætt hans og gerði óskunda um alla sveitina: drap fé, ærði fólk og sást "
        "sitja á bæjarburstum. Hún er talin með mögnuðustu draugum á Norðurlandi."),
    "finngalkn": (
        "Kynjaskepna, að hálfu dýr; síðar nafn á afkvæmi kattar og tófu.",
        "Augnaráðið sópar yfir gólfið. Það þolir ekki að sjá spegilmynd sína.",
        "Finngálkn í fornum sögum er skepna með mannshöfuð og dýrsbúk, klær og hala. Síðar "
        "var nafnið haft um afkvæmi kattar og tófu, sem ekkert vopn bítur á nema silfur."),
    "leppaludi": (
        "Bóndi Grýlu, latur og liggur í bælinu.",
        "Hann skellir tvisvar og hvílir sig svo. Sláðu meðan hann hvílist: þá tekur hann "
        "tvöfalt.",
        "Leppalúði er þriðji maður Grýlu og faðir jólasveinanna. Hann er sagður latur og "
        "liggur mest í hellinum hjá kerlingu sinni. Í þulunum er hann þó jafn hungraður í "
        "óþekk börn og hún."),
    "giljagaur": (
        "Jólasveinninn sem felur sig í giljum og skýst í fjósið.",
        "Hann felur sig í gili og stekkur fram. Lýstu á gilið eða sláðu hann rétt eftir "
        "stökkið.",
        "Giljagaur er annar jólasveinninn og kemur 13. desember. Hann faldi sig í giljum þar "
        "til færi gafst, skaust þá í fjósið og fleytti froðuna ofan af mjólkurfötunum."),
    "gattathefur": (
        "Jólasveinninn með stóra nefið sem finnur lykt af laufabrauði langt að.", REF_CARD,
        "Gáttaþefur er ellefti jólasveinninn og kemur 22. desember. Hann hefur afar stórt nef "
        "og fann ilminn af laufabrauðinu upp á heiðar. Þá rann hann á lyktina heim að bæ."),
}

# ── Bossar (`boss:`) ──
BOSS_TEXTS = {
    "natttroll": (
        "Tröll sem verður að steini ef dagsbirtan nær því. Í sögunni um nátttröllið á "
        "glugganum tefur stúlkan það þar til birtir.", REF_CARD,
        "Stúlka sat ein heima á jólanótt þegar komið var á gluggann og kveðið: „Fögur þykir "
        "mér hönd þín, snör mín en snarpa, og dillidó.“ Hún svaraði vísu fyrir vísu alla "
        "nóttina. Loks kvað hún: „Dagur er í austri. Stattu og vertu að steini, en engum þó "
        "að meini.“ Um morguninn stóð steinn á stéttinni."),
    "jolakottur": (
        "Köttur Grýlu sem tekur þá sem fá enga nýja flík fyrir jólin.", REF_CARD,
        "Jólakötturinn fór um sveitir á jólanótt og tók þá sem höfðu enga nýja flík fengið, "
        "eða át að minnsta kosti jólamatinn þeirra: það hét að fara í jólaköttinn. Því "
        "kepptist fólk við að ljúka ullarvinnunni fyrir jól, og þeir sem voru duglegir "
        "fengu flík að launum."),
    "gryla": (
        "Tröllkona í fjöllunum, móðir jólasveinanna, sem ber óþekk börn heim í poka.",
        REF_CARD,
        "Grýla er nefnd þegar á þrettándu öld og var þá sögð hafa fimmtán hala. Hún býr í "
        "fjöllunum með Leppalúða, jólasveinunum og jólakettinum og fer til byggða um jólin að "
        "sækja óþekk börn í pokann sinn. Hún hefur oft verið sögð dauð, en hún lifnar við í "
        "hvert sinn sem börn fara að óhlýðnast."),
    "djakni": (
        "Dauður djákni sem reið til unnustu sinnar á jólanótt.", REF_CARD,
        "Djákninn á Myrká drukknaði í Hörgá á leið til Guðrúnar, unnustu sinnar. Á "
        "aðfangadagskvöld kom hann samt ríðandi að sækja hana, og þegar tunglið skein á "
        "hnakkann á honum sá hún í bera hauskúpuna. „Máninn líður, dauðinn ríður,“ kvað "
        "hann, og kallaði hana Garúnu, því draugur getur ekki nefnt guðs nafn. Við "
        "sáluhliðið hringdi hún klukkunni, og þá steyptist hann í opna gröf."),
    "ormur": (
        "Ormur sem óx á gulli og liggur í Lagarfljóti.", REF_CARD,
        "Stúlka við Lagarfljót lagði lyngorm á gullhring í öskju, því þá átti gullið að "
        "vaxa. Ormurinn óx svo að askjan sprakk, og í skelfingu kastaði hún öllu saman í "
        "Fljótið. Þar varð hann að ógurlegum ormi sem spjó eitri á land, þar til tveir Finnar "
        "bundu hann við botninn, á haus og sporði. Þegar kryppurnar sjást upp úr vatninu "
        "boðar það ill tíðindi."),
}

# ── Atburðir og fundir (`event:` og `encounter:`); lykillinn er öll færslan ──
EVENT_TEXTS = {
    "event:alfasteinn": (
        "Steinn sem huldufólk býr í og ekki má hrófla við.",
        "Gjöf á steininn launar sig. Sá sem ber á hann fær óvini yfir sig.",
        "Álfar og huldufólk búa í steinum og hólum, og sá sem braut álfastein eða sló álfhól "
        "missti fé sitt eða heilsu. Enn í dag eru vegir á Íslandi lagðir í sveig fram hjá "
        "slíkum steinum."),
    "event:haugaeldur": (
        "Blár logi sem brennur yfir fólgnu fé.",
        "Þar sem eldurinn logar er fé í jörðu. Sá sem grefur getur vakið þann sem á það.",
        "Haugaeldur, eða vafurlogi, sést brenna á nóttunni yfir haugum og stöðum þar sem fé "
        "er fólgið. Sá sem gróf eftir fénu mátti ekki líta um öxl, því þá sýndist honum "
        "bærinn standa í björtu báli. Hlypi hann til að bjarga var holan fallin saman þegar "
        "hann kom aftur."),
    "event:krummi": (
        "Hrafninn veit meira en aðrir fuglar og man þeim sem gefur honum.",
        "Gefðu honum bita og hann sýnir þér alla hæðina.",
        "„Guð launar fyrir hrafninn,“ segir máltækið. Stúlka sem alltaf gaf bæjarhrafninum "
        "elti hann einn morgun upp í brekku, þar sem hann lét eins og hann hefði fundið "
        "eitthvað. Rétt á meðan féll skriða á bæinn, og hún ein komst lífs af."),
    "event:dvergasteinn": (
        "Steinn þar sem dvergar búa og smíða.",
        "Dvergarnir brýna vopnið fyrir silfur.",
        "Dvergar búa í steinum og eru mestir smiðir allra vætta: þeir smíðuðu hamar Þórs og "
        "spjót Óðins. Sá sem gerði dvergi greiða fékk grip að launum sem brást aldrei. Á "
        "Seyðisfirði stendur Dvergasteinn, sem sagt er að hafi siglt yfir fjörðinn á eftir "
        "kirkjunni þegar hún var flutt."),
    "event:draugaljos": (
        "Ljós sem svífur í myrkrinu og enginn heldur á.",
        "Sá sem eltir ljósið finnur eitthvað, en ekki alltaf það sem hann vildi.",
        "Draugaljós eða hrævareldar eru dauf ljós sem sjást svífa yfir mýrum og "
        "kirkjugörðum. Þeir sem eltu þau villtust af leið, því ljósið hörfar alltaf jafn "
        "langt undan."),
    "encounter:fylgja": (
        "Hverjum manni fylgir fylgja, oftast í dýrslíki.",
        "Réttu henni höndina og hún fylgir þér út hæðina. Gefðu henni bita og hún fylgir "
        "þér út runið.",
        "Fylgja fylgir hverjum manni frá fæðingu og fer oftast á undan honum. Hún er í líki "
        "dýrs sem lýsir skapi mannsins: refur fylgir slægum manni, björn hraustum. Skyggnir "
        "menn sáu fylgjuna koma á bæ á undan gestinum."),
    "encounter:oskasteinn": (
        "Steinn sem veitir eina ósk þeim sem finnur hann.",
        "Ein ósk, og hún rætist strax.",
        "Óskasteinar finnast aðeins á Jónsmessunótt. Þá fljóta náttúrusteinar upp í tjörn "
        "uppi á Tindastóli, og hver þeirra hefur sína náttúru: óskasteinn, lausnarsteinn og "
        "hulinhjálmssteinn."),
    "event:dys": (
        "Grjóthrúga yfir þeim sem fékk ekki leg í vígðri mold.",
        "Steinn í dysina tryggir næstu verðlaun. Sá sem rýfur hana fær silfur og þann dauða "
        "á eftir sér.",
        "Sakamenn, galdramenn og þeir sem fyrirfóru sér voru dysjaðir utan kirkjugarðs, oft "
        "við alfaraveg. Hver sem fór þar hjá í fyrsta sinn átti að kasta steini í dysina, "
        "annars gekk ferðin illa. Þannig stækkuðu dysjarnar með hverri kynslóð og sá dauði "
        "lá kyrr."),
    "event:tilberasmjor": (
        "Smjör strokkað úr mjólk sem tilberi stal.",
        "Sá sem borðar það ber meira lýsi, en tilberar sækja að honum út hæðina. Krossmark "
        "breytir því í lýsi.",
        "Tilberasmjör lítur út eins og annað smjör, en sé gert krossmark yfir því eða rist á "
        "það smjörhnútur springur það í froðu eða molnar. Þess vegna ristu konur kross í "
        "smjörið sitt áður en þær seldu það."),
    "event:nykurtjorn": (
        "Tjörn þar sem grár hestur stendur á bakkanum.",
        "Á baki hans kemstu að Boss-salnum, eða í tjörnina. Nafnið fælir hann.",
        "Við mörg vötn á Íslandi er sagt frá gráum hesti sem stóð á bakkanum, spakur og "
        "fallegur. Sá sem lagði á hann beisli eða settist á bak var fastur og hesturinn hljóp "
        "með hann í vatnið. Ráðið var að líta á hófana áður en sest var á bak."),
    "event:baeli": (
        "Skúti á fjöllum þar sem útilegumenn hafast við.",
        "Þeir gefa þér að borða en geta rænt þig. Sá sem stelur úr pottinum þarf að berjast.",
        "Byggðamenn sem villtust á fjöllum sögðust stundum hafa komið í dali sem enginn "
        "vissi af, þar sem útilegumenn bjuggu með fé sitt. Sumum var tekið vel og fylgt til "
        "byggða gegn loforði um þögn. Aðrir sáust aldrei aftur."),
    "event:graskinna": (
        "Galdrabók í gráu skinni sem geymd var á biskupsstólunum.",
        "Lesturinn gefur galdrastaf en kostar hámarkslíf út runið. Bruninn gefur lýsi.",
        "Gráskinna lá á Hólum og önnur í Skálholti. Fyrri hlutinn var ritaður venjulegu "
        "letri og kenndi meinlausan galdur, glímugaldur og lófalist. Seinni hlutinn var með "
        "villuletri og kenndi svartagaldur, og þeir sem lásu hann seldu sig um leið."),
    "encounter:saemundur": (
        "Lærðasti maður Íslands, sem nam í Svartaskóla og lék á Kölska.",
        "Veðmál við Kölska tvöfaldar silfrið þitt eða tekur það allt. Ráð Sæmundar kostar "
        "silfur og sýnir hæðina.",
        "Sæmundur fróði nam í Svartaskóla, þar sem Kölski átti að hirða þann sem síðastur "
        "gekk út. Sæmundur gekk síðastur, en Kölski greip aðeins kápuna hans. Heim til "
        "Íslands reið hann á Kölska í selslíki og sló hann í hausinn með Saltaranum þegar "
        "landið sást, svo selurinn sökk og Sæmundur synti í land."),
    "encounter:marbendill": (
        "Maður úr sjónum sem dreginn var á færi.",
        "Fyrir silfur sýnir hann þér kistuna, Elite-herbergið og það sem falið er.",
        "Bóndi dró marbendil á færi og fór með hann heim. Þrisvar hló marbendill á leiðinni: "
        "þegar bóndi sparkaði í hundinn sem fagnaði honum, þegar hann hrasaði um þúfu og "
        "bölvaði henni, og þegar hann faðmaði konu sína. Skýringuna fékk bóndi gegn því að "
        "sleppa honum: hundurinn unni honum en konan sveik hann, og undir þúfunni lá gull."),
    "encounter:huldufolk": (
        "Fólkið sem býr í hólum og steinum og sést aðeins þegar það vill.",
        "Stattu grafkyrr meðan lestin fer hjá og þú færð rún. Minnsta hreyfing og þú færð "
        "ekkert.",
        "Á nýársnótt flytur huldufólkið búferlum. Sá sem sat þá á krossgötum sá það koma úr "
        "öllum áttum, og það bauð honum gull, klæði og mat til að fá hann til að tala. Fúsi "
        "sat lengi og þagði, en stóðst ekki flotið og sagði: „Sjaldan hef ég flotinu "
        "neitað.“ Þá hvarf allt saman og hann varð aldrei samur."),
}

# ── Bragur og Galdraveður (`mood:`) ──
MOOD_TEXTS = {
    "hrun": (
        "Í hellum losnar grjót úr loftinu þegar fjallið hreyfir sig.",
        "Dropasteinar falla þar sem rauði hringurinn sést. Stattu ekki undir þeim.",
        "Hraunhellar verða til þegar hraun rennur undan storknaðri skorpu, og þakið er "
        "misþykkt. Menn sem leituðu skjóls í hellum sögðu að tröllin hristu fjallið þegar "
        "hrundi úr loftinu."),
    "skafrenningur": (
        "Lausamjöll sem vindurinn rekur með jörðu svo ekki sér út úr augum.",
        "Vindurinn ber allt með sér, líka þig. Reiknaðu með honum.",
        "Í skafrenningi urðu menn úti milli bæja þótt stutt væri að fara. Ráðið var að grafa "
        "sig í fönn og bíða, því sá sem hélt áfram gekk í hringi. Margar afturgöngur "
        "sagnanna eru menn sem urðu úti í slíku veðri."),
    "glodagos": (
        "Jörðin opnast og spýr glóð þar sem eldur býr undir.",
        "Glóðin gýs þar sem rauði hringurinn sést. Farðu af honum.",
        "Í Skaftáreldum 1783 opnaðist jörðin á langri sprungu og hraunið rann til byggða. "
        "Séra Jón Steingrímsson söng eldmessuna á Kirkjubæjarklaustri meðan hraunið stefndi "
        "á kirkjuna, og það stöðvaðist skammt frá."),
    "galdravedur": (
        "Veður sem galdramaður magnar og sendir á óvin sinn.",
        "Veðrið skellur á í göngunum milli bardaga, á 2. og 3. hæð, og eitthvað kemur með "
        "því.",
        "Galdramenn gátu gert gerningaveður: storm, þoku eða hríð sem skall á úr heiðskíru "
        "lofti og elti einn mann eða eitt skip. Slíku veðri fylgdi oft sending, og það lægði "
        "jafn snöggt og það kom þegar verkinu var lokið."),
}

# ── Rúnir (`rune:`; allar nema bandrúnir): (Séð, Sagan); Þekkt er alltaf =effect ──
RUNE_TEXTS = {
    "fe": ("„Fé er frænda róg og flæðar viti.“ Svo segir rúnakvæðið.",
           "Fé er fyrsta rún rúnaraðarinnar og merkti upphaflega búfé, því í því lá "
           "auðurinn. Kvæðið varar við: auður vekur deilur með frændum. Gull er þar kallað "
           "flæðar viti, eldur hafsins."),
    "ur": ("„Úr er skýja grátur og skára þverrir.“",
           "Úr er úði eða súld: fíngerð rigning sem spillir heyinu og hirðirinn hatar. Í "
           "eldri rúnaröðinni var rúnin kennd við úruxann, villinautið mikla."),
    "thurs": ("„Þurs er kvenna kvöl og kletta búi.“",
              "Þurs er jötunn eða tröll sem býr í klettum. Í Skírnismálum hótar Skírnir "
              "Gerði því að rista henni þurs og þrjá stafi: ergi, æði og óþola. Rúnin þótti "
              "því hættuleg."),
    "oss": ("„Óss er aldingautur og Ásgarðs jöfur.“",
            "Óss merkir ás, og hér er átt við Óðin sjálfan, höfðingja Ásgarðs. Óðinn hékk "
            "níu nætur á vindga meiði til að nema rúnirnar."),
    "reid": ("„Reið er sitjandi sæla og snúðug ferð.“",
             "Reið er ferð á hestbaki: sæla þess sem situr en erfiði hestsins, eins og "
             "kvæðið segir. Þegar Þór ekur reið sinni yfir himininn heyrast þrumur."),
    "kaun": ("„Kaun er barna böl og bardaga för.“",
             "Kaun er sár eða kýli. Í fornensku rúnaröðinni heitir sama rún kyndill, og "
             "sárið svíður eins og eldur."),
    "hagall": ("„Hagall er kaldakorn og krapadrífa.“",
               "Hagall er hagl: kaldasta korn sem fellur af himni. Kvæðið kallar það snáka "
               "sótt, því ormar þola ekki kulda. Við rúnina er kennd önnur ætt "
               "rúnaraðarinnar, Hagalsætt."),
    "naud": ("„Nauð er þýjar þrá og þungur kostur.“",
             "Nauð er neyð og þvingun, hlutskipti ambáttarinnar. Í Sigurdrífumálum er Sigurði "
             "kennt að merkja nauð á nögl sér, svo hann verði ekki svikinn í drykk."),
    "iss": ("„Íss er árbörkur og unnar þak.“",
            "Ísinn er börkur árinnar og þak öldunnar, segir kvæðið, og feigra manna fár, því "
            "hann svíkur þann sem treystir honum. Rúnin er eitt beint strik, einfaldasta rún "
            "raðarinnar."),
    "ar": ("„Ár er gumna góði og gott sumar.“",
           "Ár merkir árferði og uppskeru. Blótað var til árs og friðar, og konungur sem "
           "færði þjóð sinni ekki gott ár var stundum sjálfur blótaður."),
    "sol": ("„Sól er skýja skjöldur og skínandi röðull.“",
            "Sólin er skjöldur skýjanna og dauði íssins. Í goðafræðinni ekur Sól vagni yfir "
            "himininn og úlfurinn Sköll eltir hana. Í ragnarökum nær hann henni."),
    "tyr": ("„Týr er einhendur ás og úlfs leifar.“",
            "Týr lagði hönd sína í gin Fenrisúlfs að veði meðan æsir bundu hann, og missti "
            "hana. Sigurdrífa kennir að rista sigrúnir á hjalt sverðsins og nefna tvisvar "
            "Tý."),
    "bjarkan": ("„Bjarkan er laufgað lim og lítið tré.“",
                "Bjarkan er björkin, eina tréð sem myndaði skóga á Íslandi við landnám. "
                "Rúnin er kennd við vor, vöxt og ungviði."),
    "madur": ("„Maður er manns gaman og moldar auki.“",
              "Fyrri hlutinn stendur líka í Hávamálum: maður er manns gaman. Kvæðið bætir "
              "við að hann sé moldar auki, því til moldar hverfur hann aftur."),
    "logur": ("„Lögur er vellandi vatn og víður ketill.“",
              "Lögur er vatn, haf og foss. Sigurdrífa kennir brimrúnir sem ristar eru á stafn "
              "og stýri til að bjarga skipum á sundi."),
    "yr": ("„Ýr er bendur bogi og brotgjarnt járn.“",
           "Ýr er ýviðurinn, sem bestu bogarnir voru gerðir úr, og því merkir orðið líka "
           "boga. Hún er síðasta rún yngri rúnaraðarinnar. Ullur, bogaásinn, býr á Ýdölum."),
    "aegishjalmur": ("Galdrastafur sem vekur ótta hjá óvinum þess sem ber hann.",
                     "Fáfnir bar ægishjálm þar sem hann lá á gullinu, og enginn þorði nærri "
                     "honum. Í galdrabókum er stafurinn átta armar út frá miðju og skal bera "
                     "hann milli augnanna."),
    "vegvisir": ("Galdrastafur sem vísar veginn í hríð og myrkri.",
                 "Í handriti frá nítjándu öld segir að sá sem beri þennan staf villist hvorki "
                 "í hríðum né vondu veðri, þótt hann sé ókunnugur. Stafurinn er átta armar og "
                 "hver með sitt merki."),
    "jor": ("Rún hestsins úr eldri rúnaröðinni.",
            "Jór er gamalt orð um hest. Í eldri rúnaröðinni, sem hafði tuttugu og fjórar "
            "rúnir, átti hesturinn sína rún, en hún féll niður þegar rúnunum fækkaði í "
            "sextán. Óðinn reið Sleipni, sem hafði átta fætur."),
    "vend": ("Rún gleðinnar úr eldri rúnaröðinni.",
             "Rúnin merkir gleði eða unað. Engilsaxar notuðu hana líka sem bókstaf. Hún féll "
             "niður á Norðurlöndum þegar rúnunum fækkaði."),
    "ing": ("Rún Freys, sem hét líka Yngvi.",
            "Ing eða Yngvi er annað nafn Freys, guðs árs og frjósemi. Af honum töldu "
            "Ynglingar, konungar Svía, sig komna."),
    "gjof": ("Rún gjafarinnar, tvö strik í kross.",
             "„Ey sér til gildis gjöf,“ segir í Hávamálum: gjöf krefst alltaf endurgjalds. "
             "Rúnin er tvö strik í kross, eins og tvær hendur sem mætast."),
    "elgur": ("Varnarrún með þrjá arma upp.",
              "Rúnin er kennd við elginn og horn hans, eða við hönd sem lyft er til varnar. "
              "Hún er aðeins í eldri rúnaröðinni."),
    "perd": ("Dularfyllsta rúnin: enginn veit með vissu hvað nafnið merkir.",
             "Nafn rúnarinnar er aðeins þekkt úr fornensku rúnakvæði, þar sem hún er skemmtun "
             "manna í ölsal. Sumir halda að hún sé teningabikar, aðrir tafl. Hún stendur því "
             "fyrir það sem er hulið."),
    "odal": ("Rún ættaróðalsins.",
             "Óðal er jörð sem gengið hefur í arf í ættinni mann fram af manni og verður ekki "
             "seld úr henni. Rúnin stendur við enda eldri rúnaraðarinnar."),
    "dagur": ("Rún dagsins og birtunnar.",
              "Dagur er sonur Nætur og ríður Skinfaxa yfir himininn, og fax hestsins lýsir "
              "loft og jörð. Rúnin stendur við enda eldri rúnaraðarinnar, við hlið óðals."),
}

# ── Galdrastafir (`stave:`): Sagan; Séð er =origin og Þekkt =effect ──
STAVE_STORIES = {
    "kaupaloki": "Kaupaloki er stafur úr íslenskum galdrakverum. Hann átti að rista á "
                 "beykispjald og bera á brjósti sér, og þá gengu kaup og sölur þeim í vil sem "
                 "bar hann.",
    "veidistafur": "Fiskimenn ristu aflastafi á vaðsteina, öngla eða sjálfan bátinn. Aflinn "
                   "réð því hvort heimilið lifði veturinn, og því voru veiðistafir meðal "
                   "algengustu galdrastafa.",
    "ginfaxi": "Ginfaxi er glímustafur og var hafður undir tánum í vinstri skó, en félagi "
               "hans Gapaldur undir hælnum í þeim hægri. Þá féll glímumaðurinn ekki.",
    "rosahringur": "Rosahringur minni er varnarstafur úr galdrakverum: hringur með stöfum "
                   "innan í, ristur gegn óvinum, sendingum og illum öndum. Nafnið er dregið "
                   "af rosabaugnum um tunglið.",
    "thjofastafur": "Þjófastafi notuðu menn til að komast að því hver hefði stolið frá þeim. "
                    "Stafurinn var ristur í botn á trogi með vatni, og þá átti mynd þjófsins "
                    "að birtast í vatninu.",
    "draumstafur": "Draumstafur var ristur á silfur eða hvítt skinn á Jónsmessunótt og "
                   "lagður undir höfuðið. Þá dreymdi mann það sem hann vildi vita.",
}

# ── Vopn (`weapon:`): (Séð, Sagan); Þekkt er alltaf =style ──
WEAPON_TEXTS = {
    "atgeir": ("Vopn Gunnars á Hlíðarenda, bæði til höggs og lags.",
               "Gunnar á Hlíðarenda vann atgeirinn af víkingi og bar hann síðan alla ævi. "
               "Atgeirinn söng hátt áður en hann varð manns bani, og þá vissi Gunnar hvað í "
               "vændum var."),
    "sax": ("Stutt, eineggjað sverð.",
            "Grettir sterki hafði saxið Kársnaut úr haugi Kárs gamla og skildi það aldrei við "
            "sig. Þegar hann var veginn í Drangey héldu dauðir fingurnir svo fast um "
            "meðalkaflann að höggva varð höndina af til að ná því."),
    "slongva": ("Ól og steinn: vopn smalans.",
                "Slöngvan er elsta skotvopnið og þarf ekkert nema ól og stein úr fjörunni. Í "
                "fornum sögum er henni beitt í sjóorrustum, og útilegumenn sagnanna kasta "
                "grjóti af sömu list."),
    "stafur": ("Stafur sem galdrastafir eru ristir á.",
               "Völvur fornaldar báru staf, og af honum er nafn þeirra dregið: völva merkir "
               "stafberi. Galdramenn síðari alda ristu stafi sína á tré og báru á sér, og á "
               "galdraöld voru menn brenndir fyrir minna."),
    "rimmugygur": ("Öxi Skarphéðins Njálssonar.",
                   "Skarphéðinn Njálsson bar öxina Rimmugýgi, og nafnið merkir "
                   "orrustutröllkona. Á Markarfljóti renndi hann sér fótskriðu á ísnum fram "
                   "hjá óvinum sínum og hjó Þráin Sigfússon í höfuðið svo jaxlarnir féllu á "
                   "ísinn."),
    "bogi": ("Vopn Gunnars á Hlíðarenda í síðustu vörn hans.",
             "Gunnar varðist einn í skála sínum með boganum þar til strengurinn var höggvinn í "
             "sundur. Hann bað Hallgerði um tvo lokka úr hári hennar í nýjan streng. Hún "
             "minnti hann á kinnhestinn sem hann hafði gefið henni og neitaði."),
    "fotbitur": ("Sverðið sem lagt var á að yrði ættinni að bana.",
                 "Þuríður Ólafsdóttir tók sverðið Fótbít af Geirmundi gný þegar hann yfirgaf "
                 "hana, og hann mælti svo um að það yrði þeim manni að bana sem mestur skaði "
                 "væri að í ætt hennar. Bolli Þorleiksson fékk sverðið, og með því vá hann "
                 "Kjartan Ólafsson, fóstbróður sinn."),
}

# ── Fólk og staðir (`person:`, `place:`, `variant:`) ──
FOLK_TEXTS = {
    "person:sunna": (
        "Vinnukona með rauða húfu, lopapeysu og síðasta lampann. Hún segir ekkert; lampinn "
        "talar fyrir hana.",
        "Sex líf, Dash og Blossi. Lýsið er ljósið hennar.",
        "Á hverjum bæ var einhver sem gekk síðastur til náða og gætti þess að ljósið dæi "
        "ekki, oft yngsta vinnukonan. Sunna ber nafn sólarinnar, sem hverfur í skammdeginu og "
        "snýr aftur á vetrarsólhvörfum. Þetta árið kom hún ekki aftur, og því fór Sunna að "
        "sækja hana."),
    "person:amma": (
        "Situr við eldinn og prjónar. Hún tekur silfur og gefur flíkur sem endast milli "
        "runs. Enginn fer í jólaköttinn á hennar vakt.",
        "Flíkurnar sem hún prjónar fylgja þér í hvert run.",
        "Á kvöldvökunni sat fólkið í baðstofunni við eitt ljós: konur spunnu og prjónuðu, "
        "karlar kembdu, og einn las sögur eða kvað rímur. Fyrir jól var keppst við, því hver "
        "heimilismaður átti að fá nýja flík."),
    "person:huldukona": (
        "Býr í steininum. Ein á hverri hæð, í bláum kjól, og selur lýsi, hjarta eða rún fyrir "
        "silfur.",
        "Hún tekur aðeins silfrið sem þú hefur safnað í þessu runi.",
        "Huldufólk er sagt komið af þeim börnum Evu sem hún faldi fyrir Guði, því þau voru "
        "óþvegin. „Það sem á að vera hulið fyrir mér skal vera hulið fyrir mönnum,“ sagði "
        "hann. Sá sem hjálpar huldukonu í neyð fær það ríkulega launað."),
    "place:hraunhellar": (
        "Hellar sem urðu til þegar hraun rann undan storknaðri skorpu.",
        "Fyrsta hæðin. Varastu glóandi sprungurnar. Innst bíður Nátttröllið, eða Djákninn.",
        "Í Surtshelli, stærsta hraunhelli landsins, bjuggu Hellismenn, átján útilegumenn sem "
        "rændu fé bænda þar til þeir voru sviknir og drepnir. Hellirinn er kenndur við Surt, "
        "eldjötuninn sem brennir heiminn í ragnarökum."),
    "place:ishellar": (
        "Hellar undir jöklinum þar sem svellið liggur allt árið.",
        "Önnur hæðin. Á svellinu rennurðu lengra en þú ætlar. Innst bíður Jólakötturinn, "
        "eða Ormurinn.",
        "Sagt var að tröll og útilegumenn byggju í dölum inni í jöklunum, og Bárður "
        "Snæfellsás gekk sjálfur í jökulinn og gerðist landvættur. Þeir sem týndust á jökli "
        "komu stundum fram áratugum síðar, þar sem skriðjökullinn skilaði þeim."),
    "place:gryluhellir": (
        "Hellir Grýlu og Leppalúða, þar sem potturinn stendur á hlóðum.",
        "Þriðja hæðin. Jólasveinarnir verja móður sína. Innst bíður Grýla.",
        "Margir staðir á Íslandi eru kenndir við Grýlu og hver sveit átti sinn Grýluhelli. "
        "Þar sýður hún í potti sínum það sem hún ber heim í pokanum, og þar sofa "
        "jólasveinarnir til 12. desember, þegar sá fyrsti leggur af stað til byggða."),
    "variant:blotsteinn": (
        "Steinn með skál, þar sem blótað var til heilla í heiðni.",
        "Ein fórn: tvö líf fyrir rún, lýsi fyrir Rauðskinnublað eða silfur fyrir nýtt "
        "hjarta.",
        "Í heiðni var blótað við steina, og á blótsteini stóð hlautbollinn með blóði "
        "fórnardýrsins. Eftir kristnitöku mátti enn blóta á laun, en ekki ef vottum varð við "
        "komið."),
    "variant:leyniherbergi": (
        "Afhellir bak við sprunginn vegg.",
        "Sprungan glitrar í ljósi eldstæðis eða Blossa. Blossi eða þrjú högg opna vegginn.",
        "Útilegumenn og þjófar földu fé sitt í afhellum og hlóðu fyrir munnann. Um allt land "
        "eru sögur af kistum sem liggja enn í slíkum fylgsnum, því sá sem faldi sagði engum "
        "frá áður en hann dó."),
    "variant:alagablettur": (
        "Blettur sem ekki má slá né hrófla við.",
        "Rjúfðu álögin eftir bardagann og bölvuð bylgja kemur. Sá sem stenst hana fær laun.",
        "Á mörgum bæjum er blettur í túninu sem aldrei má slá. Bóndinn sem sló hann samt "
        "missti bestu kúna sína, barn sitt eða vitið, og því létu menn blettinn standa "
        "óhreyfðan öld fram af öld."),
    "place:krossgotur": (
        "Þar sem fjórir vegir mætast og sést til fjögurra kirkna.",
        "Milli hæða bjóða álfarnir gjöf með kvöð. Sá sem þegir fær eitt líf.",
        "Á nýársnótt mátti sitja úti á krossgötum. Þá komu álfar úr öllum áttum og buðu gull "
        "og gersemar, en sá sem svaraði eða þáði varð vitstola. Sá sem þagði til dögunar "
        "sagði: „Guði sé lof, nú er dagur um allt loft.“ Þá hurfu álfarnir en gersemarnar "
        "urðu eftir."),
}

# ── Jólasveinar (`sveinn:<n>`; aðeins þeir sem eiga enga færslu sem vera eða Elite):
#    (Séð, Sagan); Þekkt er alltaf =stig; nafnið er SKAMMDEGI_TEXT[n]["name"] ──
SVEINN_TEXTS = {
    1: ("Fyrsti jólasveinninn, stirður eins og tré.",
        "Stekkjarstaur kemur fyrstur til byggða, 12. desember. Hann laumaðist í fjárhúsin og "
        "vildi sjúga ærnar, en hann hafði staurfætur og gat ekki beygt sig, svo það gekk "
        "illa."),
    4: ("Jólasveinninn mjói sem sleikir þvöruna.",
        "Þvörusleikir er fjórði jólasveinninn og kemur 15. desember. Hann er mjór eins og "
        "girðingarstaur og beið þess að eldabuskan brygði sér frá. Þá greip hann þvöruna úr "
        "pottinum og sleikti hana."),
    5: ("Jólasveinninn sem skefur pottana að innan.",
        "Pottaskefill er fimmti jólasveinninn og kemur 16. desember. Þegar börnin fengu "
        "skófirnar úr pottinum barði hann að dyrum, og meðan þau hlupu til dyra skóf hann "
        "pottinn sjálfur."),
    6: ("Jólasveinninn sem bíður undir rúminu eftir öskunum.",
        "Askasleikir er sjötti jólasveinninn og kemur 17. desember. Fólk át úr öskum með loki "
        "og setti þá á gólfið fyrir hund og kött. Þá skaust hann undan rúminu og sleikti "
        "askana á undan þeim."),
}

# ── Viðmótið (efnisskjalið, „Viðmót“) ──
CATEGORIES = ("verur", "elite", "bossar", "atburdir", "bragur", "runir", "stafir", "vopn",
              "folk", "sveinar")
CODEX_UI = {
    "title": "Sagnakver",
    "hint": "[W/S] velja · [A/D] flokkur · [Esc] loka",
    "summary": "{n} / {total} · {pct}%",
    "unknown": "???",
    "tiers": ("Í þjóðtrúnni", "Í leiknum", "Sagan"),
    "categories": {
        "verur": "Verur",
        "elite": "Elite",
        "bossar": "Bossar",
        "atburdir": "Atburðir og fundir",
        "bragur": "Bragur og Galdraveður",
        "runir": "Rúnir",
        "stafir": "Galdrastafir",
        "vopn": "Vopn",
        "folk": "Fólk og staðir",
        "sveinar": "Jólasveinar",
    },
    "counters": {
        "kills": "Dráp: {n} / {m}",
        "wins": "Sigrar: {n} / {m}",
        "appearances": "Birtingar: {n} / {m}",
        "choices": "Val: {n} / {m}",
        "fights": "Bardagar: {n} / {m}",
        "runs": "Run: {n} / {m}",
        "buys": "Kaup: {n} / {m}",
    },
    "stig": "Skammdegi {n}: {change}",
}
# Nöfn færslna sem eiga ekkert nafn í töflu leiksins: Sunna, Amma og Huldukonan úr
# DESIGN.md (kafli „Persónur“), Galdraveður úr flokksheiti efnisskjalsins og Krossgötur úr
# titli CROSSROADS (KROSSGÖTUR).
CODEX_NAMES = {
    "person:sunna": "Sunna",
    "person:amma": "Amma",
    "person:huldukona": "Huldukonan",
    "mood:galdravedur": "Galdraveður",
    "place:krossgotur": "Krossgötur",
}
PROMPTS_TEXT = {"sagnakver": "[E] Sagnakverið"}

# ── Afrekið (heiti, skilyrði og tákn úr töflu V21) ──
ACHIEVEMENT_ID = "codex_full"
ACHIEVEMENT = (ACHIEVEMENT_ID, "Sagnakverið fullt", "Fylltu Sagnakverið.")
ACHIEVEMENT_ICON = ("sprite", "hub_hilla", PALETTE["y"])

# ── Kverið á gólfinu í baðstofunni (sprite; sama snið og hub_askur) ──
SPRITES = {
    "v38_kver": dict(eye="#FFFFFF", grid=[
        ".NNNNNNN.",
        "NRRRRRRRN",
        "NRRyyyRRN",
        "NRRRRRRRN",
        "NwwwwwwwN",
        ".NNNNNNN.",
    ]),
}

# ── Skráin: fastar færslur (pakkalýsingin, tafla V38) ──
FIXED_ENEMIES = ("draugur", "tilberi", "utilegumadur", "utburdur", "nykur", "skoffin",
                 "skotta", "stufur", "hurdaskellir", "ketkrokur", "kertasnikir",
                 "skuggabaldur", "sending", "haugbui", "gluggagaegir", "thorgeirsboli")
FIXED_ELITES = ("mori", "vatnanykur", "leppaludi")
FIXED_BOSSES = ("natttroll", "jolakottur", "gryla")
FIXED_EVENTS = (("event", "alfasteinn"), ("event", "haugaeldur"), ("event", "krummi"),
                ("event", "dvergasteinn"), ("event", "draugaljos"),
                ("encounter", "fylgja"), ("encounter", "oskasteinn"))
FIXED_MOODS = ("hrun", "skafrenningur", "glodagos", "galdravedur")
PERSONS = ("sunna", "amma", "huldukona")
PLACES = {"hraunhellar": 1, "ishellar": 2, "gryluhellir": 3}     # place → hæð
BIOME_PLACES = {"hraun": "hraunhellar", "is": "ishellar", "hellir": "gryluhellir"}
CROSSROADS_KEY = "place:krossgotur"
EVENT_KINDS = ("event", "encounter")
CATEGORY_OF = {"enemy": "verur", "elite": "elite", "boss": "bossar", "event": "atburdir",
               "encounter": "atburdir", "mood": "bragur", "rune": "runir", "stave": "stafir",
               "weapon": "vopn", "person": "folk", "place": "folk", "variant": "folk",
               "sveinn": "sveinar"}
BAND = "band"

# ── Þrepin: (teljari, Þekkt við, Sagan við) eftir tegund; undantekningar eftir lykli ──
THRESHOLDS = {
    "enemy": ("kills", 1, 10),
    "elite": ("kills", 1, 3),
    "boss": ("wins", 1, 3),
    "event": ("choices", 1, 3),
    "encounter": ("choices", 1, 3),
    "mood": ("fights", 1, 3),
    "rune": ("choices", 1, 3),
    "stave": ("choices", 1, 3),
    "weapon": ("runs", 1, 3),
    "place": ("wins", 1, 3),
    "variant": ("appearances", 1, 3),       # ákvörðun ritara (pakkalýsingin þegir)
}
KEY_THRESHOLDS = {
    "enemy:skuggabaldur": ("appearances", 1, 5),
    "person:sunna": ("runs", 1, 10),
    "person:amma": ("buys", 1, 10),
    "person:huldukona": ("buys", 1, 5),
    CROSSROADS_KEY: ("choices", 1, 3),       # ákvörðun ritara
}
MAX_TIER = 3
MERCHANT_KINDS = ("flask", "heart", "rune")   # kaup hjá Huldukonunni (states/merchant.py)
SAVE_PATH = ("meta", "codex")
SEEN, NEW, COUNTS, TIERS = "seen", "new", "counts", "tiers"
GAME_FLOOR_ATTR = "_v38_rooms"               # (vísir á hæð, mengi herbergja sem hafa talist)
GAME_CROSS_ATTR = "_v38_cross"               # (vísir á viðbót Krossgatna, fjöldi vala talinn)
# Minni (bylgja 8): eigindin geyma `weakref.ref`, ekki hæðina né viðbótina sjálfa (viðbótin
# vísar í runið, svo leikurinn hélt dauðu runi lifandi), og eru hreinsuð við `run_ended`.


def _weak(obj):
    """Vísir sem heldur `obj` ekki lifandi (strangur vísir aðeins ef hluturinn leyfir ekki weakref)."""
    try:
        return weakref.ref(obj)
    except TypeError:
        return lambda: obj


def _alive(ref):
    """Hluturinn sem vísirinn bendir á, eða None (dauður, eða ekki vísir)."""
    return ref() if callable(ref) else None


def _forget(game):
    """run_ended: hvorki hæð né viðbót runsins lifir í eigindum leiksins."""
    for attr in (GAME_FLOOR_ATTR, GAME_CROSS_ATTR):
        try:
            if attr in vars(game):
                delattr(game, attr)
        except (AttributeError, TypeError):
            pass

_STATE = {"reg": None, "cache": None}


# ── Vistunin ──────────────────────────────────────
def default_value():
    return {SEEN: [], NEW: [], COUNTS: {}}


def _int(value):
    if isinstance(value, bool) or not isinstance(value, (int, float)) or value != value:
        return 0
    try:
        return max(0, int(value))
    except (OverflowError, ValueError):
        return 0


def clamp_save(value):
    """meta.codex: seen og new listar af strengjum (tvítekningar burt), counts {str: int ≥ 0},
    tiers {str: 0–3} ef til; aðrir lyklar haldast."""
    out = dict(value) if isinstance(value, dict) else default_value()
    for key in (SEEN, NEW):
        raw = out.get(key)
        items = raw if isinstance(raw, list) else []
        out[key] = list(dict.fromkeys(x for x in items if isinstance(x, str)))
    raw = out.get(COUNTS)
    out[COUNTS] = ({k: _int(v) for k, v in raw.items() if isinstance(k, str)}
                   if isinstance(raw, dict) else {})
    if TIERS in out:
        raw = out.get(TIERS)
        out[TIERS] = ({k: min(MAX_TIER, _int(v)) for k, v in raw.items() if isinstance(k, str)}
                      if isinstance(raw, dict) else {})
    return out


def _dict(value):
    return value if isinstance(value, dict) else {}


def codex_of(save, create=False):
    """meta.codex vistunarinnar (búið til ef create og það vantar); None ef ekki til."""
    if not isinstance(save, dict):
        return None
    meta = save.get("meta")
    if not isinstance(meta, dict):
        if not create:
            return None
        meta = save["meta"] = {}
    cx = meta.get("codex")
    if not isinstance(cx, dict):
        if not create:
            return None
        cx = meta["codex"] = default_value()
    if create:
        for key in (SEEN, NEW):
            if not isinstance(cx.get(key), list):
                cx[key] = []
        for key in (COUNTS, TIERS):
            if not isinstance(cx.get(key), dict):
                cx[key] = {}
    return cx


# ── Skráin (catalog) ──────────────────────────────
def _tables(reg):
    targets = getattr(reg, "targets", None)
    return getattr(targets, "config", None), getattr(targets, "strings", None)


def _entries(reg, kind):
    return [ident for k, ident, *_ in getattr(reg, "entries", ()) if k == kind]


def _threat(cfg):
    return cfg.get("threat") if isinstance(cfg, dict) else None


def catalog_keys(reg):
    """[(lykill, flokkur)] í röð kversins: föstu færslurnar og ein færsla fyrir hverja
    skráningu efnisskrárinnar af tegundunum enemy, elite, boss, event/encounter, variant;
    rúnir (ekki bandrúnir), stafir og vopn úr töflunum; Krossgötur ef V24 er til;
    jólasveinar Skammdegis sem eiga enga færslu sem vera eða Elite."""
    config, _ = _tables(reg)
    elites_cfg = _dict(getattr(config, "ELITE_VARIANTS", None))
    enemies = _dict(getattr(config, "ENEMIES", None))
    out, seen = [], set()

    def add(kind, ident, cat=None):
        key = f"{kind}:{ident}"
        if key not in seen:
            seen.add(key)
            out.append((key, cat or CATEGORY_OF[kind]))

    for eid in FIXED_ENEMIES:
        add("enemy", eid)
    for eid in _entries(reg, "enemy"):
        if eid in elites_cfg and _threat(enemies.get(eid)) == 0:
            continue                    # vera sem er líka Elite fær AÐEINS Elite-færslu
        add("enemy", eid)
    order = list(elites_cfg)
    elites = list(dict.fromkeys(list(FIXED_ELITES) + _entries(reg, "elite")))
    first = {v: i for i, v in enumerate(elites)}
    elites.sort(key=lambda v: (order.index(v) if v in order else len(order), first[v]))
    for vid in elites:
        add("elite", vid)
    for bid in list(FIXED_BOSSES) + _entries(reg, "boss"):
        add("boss", bid)
    for kind, ident in FIXED_EVENTS:
        add(kind, ident)
    for kind, ident, *_ in getattr(reg, "entries", ()):
        if kind in EVENT_KINDS:
            add(kind, ident)
    for mid in FIXED_MOODS:
        add("mood", mid)
    for rid, rc in _dict(getattr(config, "RUNES", None)).items():
        if _dict(rc).get("rarity") != BAND:
            add("rune", rid)
    for sid in _dict(getattr(config, "STAVES", None)).get("order", ()):
        add("stave", sid)
    for wid in _dict(getattr(config, "WEAPONS", None)):
        add("weapon", wid)
    for pid in PERSONS:
        add("person", pid)
    for place in PLACES:
        add("place", place)
    for vid in _entries(reg, "variant"):
        add("variant", vid)
    if getattr(config, "CROSSROADS", None) is not None:
        add("place", "krossgotur")
    for n, lvl in sorted(_dict(_dict(getattr(config, "SKAMMDEGI", None)).get("levels")).items()):
        sid = _dict(lvl).get("sveinn")
        if f"enemy:{sid}" in seen or f"elite:{sid}" in seen:
            continue                    # á færslu sem vera eða Elite: =stig bætist þar við
        add("sveinn", str(n))
    return out


def _cache_key(reg):
    config, _ = _tables(reg)
    sizes = tuple(len(_dict(getattr(config, name, None)))
                  for name in ("RUNES", "WEAPONS", "ENEMIES", "ELITE_VARIANTS", "STAVES",
                               "SKAMMDEGI", "BOSSES"))
    return (id(reg), len(getattr(reg, "entries", ())), sizes,
            getattr(config, "CROSSROADS", None) is not None)


def catalog_index(reg):
    """(listi lykla og flokka, mengi lykla), í cache eftir stöðu efnisskrárinnar."""
    cache = _STATE.get("cache")
    key = _cache_key(reg)
    if cache is None or cache[0] != key:
        keys = catalog_keys(reg)
        cache = (key, keys, frozenset(k for k, _ in keys))
        _STATE["cache"] = cache
    return cache[1], cache[2]


def split_key(key):
    kind, _, ident = key.partition(":")
    return kind, ident


# ── Þrepin ────────────────────────────────────────
def _stat_count(save, table, ident):
    return _int(_dict(_dict(_dict(save).get("stats")).get(table)).get(ident))


def _meta(save):
    return _dict(_dict(save).get("meta"))


def boss_wins(save, boss_id):
    return max(_stat_count(save, "bosses_defeated", boss_id),
               _int(_dict(_meta(save).get("bosses_defeated")).get(boss_id)))


def _sveinn_level(config, sid):
    for n, lvl in _dict(_dict(getattr(config, "SKAMMDEGI", None)).get("levels")).items():
        if _dict(lvl).get("sveinn") == sid:
            return n
    return None


def sveinn_level(reg, sid):
    """Stig Skammdegis sem jólasveinninn sid á (None: enginn)."""
    config, _ = _tables(reg)
    return _sveinn_level(config, sid)


def _skammdegi(save):
    return _dict(_meta(save).get("skammdegi"))


def skammdegi_open(save):
    return _int(_skammdegi(save).get("open"))


def _skammdegi_best(save):
    return max((_int(v) for v in _dict(_skammdegi(save).get("best")).values()), default=0)


def _skammdegi_runs(save, n):
    history = _dict(save).get("run_history")
    if not isinstance(history, list):
        return 0
    return sum(1 for e in history if isinstance(e, dict) and _int(e.get("skammdegi")) >= n)


def thresholds(key):
    kind, _ = split_key(key)
    return KEY_THRESHOLDS.get(key) or THRESHOLDS.get(kind)


def _value(save, key, reg):
    """(séð án teljara, tala teljarans) færslunnar úr stats, meta og counts."""
    kind, ident = split_key(key)
    cx = codex_of(save) or {}
    counts = _dict(cx.get(COUNTS))
    config, _ = _tables(reg)
    if kind == "enemy":
        deaths = _stat_count(save, "deaths_by_source", ident)
        if key == "enemy:skuggabaldur":
            return deaths >= 1, _int(counts.get(key))
        kills = _stat_count(save, "kills_by_enemy", ident)
        return deaths >= 1, kills
    if kind == "elite":
        n = _int(counts.get(key))
        base = _dict(_dict(getattr(config, "ELITE_VARIANTS", None)).get(ident)).get("base")
        if base == ident:               # eigin vera (Tilberamóðir, Gáttaþefur): eldri vistun
            n = max(n, _stat_count(save, "kills_by_enemy", ident))
        return False, n
    if kind == "boss":
        return _stat_count(save, "deaths_by_source", ident) >= 1, boss_wins(save, ident)
    if kind == "weapon":
        unlocked = _meta(save).get("weapons_unlocked")
        seen = isinstance(unlocked, list) and ident in unlocked
        return seen, _stat_count(save, "runs_by_weapon", ident)
    if key == "person:sunna":
        return True, _int(_dict(_dict(save).get("stats")).get("runs_started"))
    if key == "person:amma":
        garments = _dict(_meta(save).get("garments"))
        return True, sum(_int(v) for v in garments.values())
    if kind == "place" and ident in PLACES:
        floor = PLACES[ident]
        highest = _int(_dict(_dict(save).get("stats")).get("highest_biome"))
        bosses = _dict(getattr(config, "BOSSES", None))
        wins = sum(boss_wins(save, b) for b, c in bosses.items() if _dict(c).get("biome") == floor)
        return highest >= floor, wins
    return False, _int(counts.get(key))


def progress(save, key, reg):
    """(þrep 0–3, teljari) færslunnar: teljari = (heiti, n, m) næsta þreps (á efsta þrepi
    (heiti, m, m) með mark Sögunnar), None ef óséð."""
    cx = codex_of(save) or {}
    seen_list = cx.get(SEEN) if isinstance(cx.get(SEEN), list) else ()
    kind, ident = split_key(key)
    if kind == "sveinn":
        n = int(ident) if ident.isdigit() else 0
        if n < 1:
            return 0, None
        runs = _skammdegi_runs(save, n)
        if _skammdegi_best(save) >= n:
            return MAX_TIER, ("wins", 1, 1)
        if runs >= 1:
            return 2, ("wins", 0, 1)
        if skammdegi_open(save) >= n or key in seen_list:
            return 1, ("runs", runs, 1)
        return 0, None
    spec = thresholds(key)
    if spec is None:
        return 0, None
    label, known, story = spec
    seen_extra, n = _value(save, key, reg)
    if n >= story:
        return MAX_TIER, (label, story, story)       # fullt: „Dráp: 10 / 10“
    if n >= known:
        return 2, (label, n, story)
    if seen_extra or key in seen_list or n >= 1:
        return 1, (label, n, known)
    return 0, None


def tier(save, key, reg):
    return progress(save, key, reg)[0]


def totals(save, reg):
    """(náð þrep, 3 × færslur, prósenta niður á heila tölu)."""
    keys, _ = catalog_index(reg)
    got = sum(tier(save, k, reg) for k, _ in keys)
    total = MAX_TIER * len(keys)
    pct = (100 * got) // total if total else 0
    return got, total, pct


def full(save, reg):
    keys, _ = catalog_index(reg)
    return bool(keys) and all(tier(save, k, reg) >= MAX_TIER for k, _ in keys)


def check_full(save):
    """check afreksins codex_full: 1 þegar hlutfallið er 100%, annars 0."""
    reg = _STATE.get("reg")
    if reg is None or not isinstance(save, dict):
        return 0
    return 1 if full(save, reg) else 0


# ── Hlustendur (fn(game, **gögn)): aðeins vistunin breytist, aldrei leikurinn ──
def _save(game):
    save = getattr(game, "save_data", None)
    return save if isinstance(save, dict) else None


def _touch(save, keys):
    """Færsla sem nær nýju þrepi fer í new (þar til hún er opnuð í kverinu)."""
    reg = _STATE.get("reg")
    if reg is None:
        return
    _, known = catalog_index(reg)
    cx = None
    for key in keys:
        if key not in known:
            continue
        if cx is None:
            cx = codex_of(save, create=True)
        now = tier(save, key, reg)
        if now > _int(cx[TIERS].get(key)):
            cx[TIERS][key] = now
            if key not in cx[NEW]:
                cx[NEW].append(key)


def _in_catalog(key):
    reg = _STATE.get("reg")
    return reg is not None and key in catalog_index(reg)[1]


def _bump(save, key, n=1):
    if not _in_catalog(key):
        return False
    cx = codex_of(save, create=True)
    cx[COUNTS][key] = _int(cx[COUNTS].get(key)) + n
    return True


def _see(save, key):
    if not _in_catalog(key):
        return False
    cx = codex_of(save, create=True)
    if key not in cx[SEEN]:
        cx[SEEN].append(key)
    return True


def _run_of(game):
    stack = getattr(game, "stack", None)
    for state in reversed(list(getattr(stack, "states", ()) or ())):
        if callable(getattr(state, "floor_elite", None)):
            return state
    return None


def _sveinar(reg):
    keys, _ = catalog_index(reg)
    return [k for k, cat in keys if cat == "sveinar"]


def _sveinn_keys(reg):
    """Allar færslur sem Skammdegi hefur áhrif á: sveinar og verur/Elite með stig."""
    config, _ = _tables(reg)
    out = _sveinar(reg)
    for lvl in _dict(_dict(getattr(config, "SKAMMDEGI", None)).get("levels")).values():
        sid = _dict(lvl).get("sveinn")
        out += [f"enemy:{sid}", f"elite:{sid}"]
    return out


def on_enemy_killed(game, enemy_id=None, elite=False, variant=None, **_):
    save = _save(game)
    if save is None:
        return
    keys = [f"enemy:{enemy_id}"]
    if elite and variant:
        key = f"elite:{variant}"
        _bump(save, key)
        keys.append(key)
    _touch(save, keys)


def on_player_hit(game, source_id=None, **_):
    save = _save(game)
    if save is None or not isinstance(source_id, str):
        return
    keys = [f"enemy:{source_id}", f"boss:{source_id}"]
    for key in keys:
        _see(save, key)
    _touch(save, keys)


def on_shadow_appeared(game, **_):
    save = _save(game)
    if save is None:
        return
    key = "enemy:skuggabaldur"
    _see(save, key)
    _bump(save, key)
    _touch(save, [key])


def on_room_entered(game, room_type=None, index=None, **_):
    save = _save(game)
    if save is None:
        return
    keys = []
    run = _run_of(game)
    if room_type == "elite" and run is not None:
        vid = run.floor_elite()
        if isinstance(vid, str):
            keys.append(f"elite:{vid}")
            _see(save, keys[-1])
    if room_type == "merchant":
        keys.append("person:huldukona")
        _see(save, keys[-1])
    floor = getattr(run, "floor", None) if run is not None else None
    if floor is not None and isinstance(index, int):
        room = next((r for r in getattr(floor, "rooms", ()) or ()
                     if getattr(r, "index", None) == index), None)
        vid = getattr(room, "variant", None) if room is not None else None
        if isinstance(vid, str):
            mark = getattr(game, GAME_FLOOR_ATTR, None)
            if mark is None or _alive(mark[0]) is not floor:
                mark = (_weak(floor), set())
                try:
                    setattr(game, GAME_FLOOR_ATTR, mark)
                except (AttributeError, TypeError):
                    pass
            if index not in mark[1]:
                mark[1].add(index)
                key = f"variant:{vid}"
                _see(save, key)
                _bump(save, key)
                keys.append(key)
    _touch(save, keys)


def on_secret_opened(game, **_):
    save = _save(game)
    if save is None:
        return
    key = "variant:leyniherbergi"
    _see(save, key)
    _bump(save, key)
    _touch(save, [key])


def on_boss_started(game, boss_id=None, **_):
    save = _save(game)
    if save is None:
        return
    key = f"boss:{boss_id}"
    _see(save, key)
    _touch(save, [key])


def on_boss_defeated(game, boss_id=None, **_):
    save = _save(game)
    reg = _STATE.get("reg")
    if save is None or reg is None:
        return
    config, _ = _tables(reg)
    keys = [f"boss:{boss_id}"]
    floor = _dict(_dict(getattr(config, "BOSSES", None)).get(boss_id)).get("biome")
    keys += [f"place:{p}" for p, f in PLACES.items() if f == floor]
    keys += _sveinn_keys(reg)           # V26 skráði sigur á stiginu á undan (stafrófsröð)
    _touch(save, keys)


def on_counted(prefix, field):
    """Hlustandi sem telur `prefix:<gildi field>` (rune_taken, stave_taken, mood_started)."""
    def listener(game, **data):
        save = _save(game)
        ident = data.get(field)
        if save is None or not isinstance(ident, str):
            return
        key = f"{prefix}:{ident}"
        _see(save, key)
        _bump(save, key)
        _touch(save, [key])
    return listener


def on_event_met(game, event_id=None, option=None, **_):
    save = _save(game)
    if save is None or not isinstance(event_id, str):
        return
    key = event_id if ":" in event_id else f"event:{event_id}"
    _see(save, key)
    _bump(save, key)
    _touch(save, [key])


def on_run_started(game, weapon=None, **_):
    save = _save(game)
    if save is None:
        return
    _touch(save, [f"weapon:{weapon}", "person:sunna"])


def on_purchase(game, kind=None, id=None, **_):   # noqa: A002 (nafn atburðargagnanna)
    save = _save(game)
    if save is None:
        return
    if kind == "garment":
        _touch(save, ["person:amma"])
    elif kind == "weapon":
        _touch(save, [f"weapon:{id}"])
    elif kind in MERCHANT_KINDS:
        key = "person:huldukona"
        _see(save, key)
        _bump(save, key)
        _touch(save, [key])


def on_floor_entered(game, biome=None, **_):
    save = _save(game)
    if save is None:
        return
    keys = []
    place = BIOME_PLACES.get(biome) if isinstance(biome, str) else None
    if place is None and isinstance(biome, int) and not isinstance(biome, bool):
        place = next((p for p, f in PLACES.items() if f == biome), None)
    if place is not None:
        keys.append(f"place:{place}")
    keys += _crossroads(game, save)
    _touch(save, keys)


def _crossroads(game, save):
    """Krossgötur: val (líka þögn) sem viðbót V24 hefur skráð í runinu og er ótalið."""
    run = _run_of(game)
    host = getattr(run, "addons", None) if run is not None else None
    for addon in list(getattr(host, "addons", ()) or ()):
        if type(addon).__name__ != "CrossroadsAddon":
            continue
        history = getattr(addon, "history", None)
        if not isinstance(history, list):
            return []
        mark = getattr(game, GAME_CROSS_ATTR, None)
        done = mark[1] if mark is not None and _alive(mark[0]) is addon else 0
        fresh = len(history) - done
        try:
            setattr(game, GAME_CROSS_ATTR, (_weak(addon), len(history)))
        except (AttributeError, TypeError):
            pass
        if fresh > 0:
            _see(save, CROSSROADS_KEY)
            _bump(save, CROSSROADS_KEY, fresh)
            return [CROSSROADS_KEY]
        return []
    return []


def on_progress(game, **_):
    """run_ended og unlocks_announced: Skammdegi (opið, run á stigi, sigrað) og vopn."""
    save = _save(game)
    reg = _STATE.get("reg")
    if save is None or reg is None:
        return
    _touch(save, _sveinn_keys(reg))


def on_run_ended(game, **data):
    """run_ended: gleymir hæð og Krossgötum runsins (minni), svo eins og on_progress."""
    _forget(game)
    on_progress(game, **data)


LISTENERS = (
    ("enemy_killed", on_enemy_killed),
    ("player_hit", on_player_hit),
    ("shadow_appeared", on_shadow_appeared),
    ("room_entered", on_room_entered),
    ("secret_opened", on_secret_opened),
    ("boss_started", on_boss_started),
    ("boss_defeated", on_boss_defeated),
    ("event_met", on_event_met),
    ("mood_started", on_counted("mood", "mood_id")),
    ("rune_taken", on_counted("rune", "rune_id")),
    ("stave_taken", on_counted("stave", "stave_id")),
    ("run_started", on_run_started),
    ("purchase", on_purchase),
    ("floor_entered", on_floor_entered),
    ("run_ended", on_run_ended),
    ("unlocks_announced", on_progress),
)


# ── Textarnir eins og pakkinn skráir þá ───────────
def _texts(lore, rule, story):
    return {"lore": lore, "rule": rule, "story": story}


def codex_strings():
    """strings.CODEX: lykill → {"lore", "rule", "story"} (tilvísanir standa sem =…)."""
    out = {}
    for eid, t in ENEMY_TEXTS.items():
        out[f"enemy:{eid}"] = _texts(*t)
    for vid, t in ELITE_TEXTS.items():
        out[f"elite:{vid}"] = _texts(*t)
    for bid, t in BOSS_TEXTS.items():
        out[f"boss:{bid}"] = _texts(*t)
    for key, t in EVENT_TEXTS.items():
        out[key] = _texts(*t)
    for mid, t in MOOD_TEXTS.items():
        out[f"mood:{mid}"] = _texts(*t)
    for rid, (lore, story) in RUNE_TEXTS.items():
        out[f"rune:{rid}"] = _texts(lore, REF_EFFECT, story)
    for sid, story in STAVE_STORIES.items():
        out[f"stave:{sid}"] = _texts(REF_ORIGIN, REF_EFFECT, story)
    for wid, (lore, story) in WEAPON_TEXTS.items():
        out[f"weapon:{wid}"] = _texts(lore, REF_STYLE, story)
    for key, t in FOLK_TEXTS.items():
        out[key] = _texts(*t)
    for n, (lore, story) in SVEINN_TEXTS.items():
        out[f"sveinn:{n}"] = _texts(lore, REF_STIG, story)
    return out


def register(reg):
    _STATE["reg"] = reg
    _STATE["cache"] = None
    reg.strings("CODEX", codex_strings())
    reg.strings("CODEX_UI", dict(CODEX_UI))
    reg.strings("CODEX_NAMES", dict(CODEX_NAMES))
    reg.strings("PROMPTS", dict(PROMPTS_TEXT))
    reg.sprites(dict(SPRITES))
    reg.save_default(SAVE_PATH, default_value(), clamp=clamp_save)
    aid, name, text = ACHIEVEMENT
    reg.achievement(aid, name, text, check_full, target=1, icon=ACHIEVEMENT_ICON)
    for event, fn in LISTENERS:
        reg.listener(event, fn)
