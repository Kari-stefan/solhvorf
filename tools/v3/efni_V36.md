# Efni V36 · Amma talar, heimkoman, eftirmáli og sannur endir

Textar sem aðallotan skrifar; `coder` setur þá inn ORÐRÉTT í `solhvorf/content/packs/v36_amma.py` og próf pakkans fellur á lykil sem vantar. Línurnar sem pakkalýsingin gefur orðrétt (`PLAN-V3.md`, V36, „Orðréttu línurnar“) eru endurteknar hér svo skjalið sé heilt; beri á milli ræður pakkalýsingin.

Allar línur eru í rödd Ömmu og skrifaðar af gervigreind; notandinn les þær yfir í lokin (málfar og þjóðtrú).

**Ef lína rúmast ekki í blöðrunni** (300 px, 2 línur): blaðran má verða 3 línur fyrir þá línu; breiddin 300 px stendur. Ekki stytta texta. Rúmist lína ekki í 3 línum, teldu hana upp í skýrslunni með mældri breidd.

## 1 · Söguáfangar (`AMMA_LINES[lykill]`, sagðir einu sinni, í þessari röð)

| Lykill | Lína |
|---|---|
| `first_visit` | Farðu varlega, Sunna mín. Þetta er síðasti lampinn. |
| `first_death` | Komdu inn í hlýjuna, Sunna mín. Silfrið þitt dugar í prjónana mína. |
| `fall_natttroll` | Tröllið dagaði uppi. Nú stendur það sem steinn uns næsta nótt vekur það. |
| `fall_jolakottur` | Kötturinn hvarf í skuggann. Sá sem á nýja flík þarf ekki að óttast hann. |
| `fall_djakni` | Klukkurnar sendu djáknann aftur í gröfina. Guðrún getur sofið í nótt. |
| `first_gryla` | Þú sást hana þá. Hún óttast aðeins ljósið: láttu eldana fjóra loga. |
| `win_1` | Sólin kom upp. En Grýla deyr aldrei alveg, og hún á þrettán syni. |
| `win_2` | Tvisvar hefur þú sótt sólina. Fjallið man eftir þér núna, Sunna mín. |
| `win_3` | Þriðja sólin, Sunna mín. Næsta vetur vakna sveinar Grýlu fyrr. |
| `first_skammdegi` | Þú kveiktir á kerti í glugganum. Þá vita sveinarnir að þú kemur. |
| `all_garments` | Nú á ég ekkert garn eftir, og þú ert klædd frá hvirfli til ilja. |
| `all_weapons` | Kistan er tóm og hendurnar þínar fullar. Veldu það sem hæfir nóttinni. |
| `threttandinn` | Þrettán kerti, þrettán sveinar. Nú halda þeir heim og jólin eru úti. |

## 2 · Kaup

| Lykill | Lína |
|---|---|
| `afford_garment` | Ég á garn í {flík}. Komdu og talaðu við mig. |
| `new_weapon` | Það er eitthvað nýtt í vopnakistunni. |

`{flík}` er nafn flíkurinnar í þolfalli með litlum staf (`GARMENT_NAMES_ACC`, ákvörðun X28):

| id | `{flík}` |
|---|---|
| `vettlingar` | vettlinga |
| `hufa` | húfu |
| `skor` | sauðskinnsskó |
| `sokkar` | sokka |
| `trefill` | trefil |
| `peysa` | lopapeysu |

## 3a · Hvað drap (`killed_by:<id>`, tvær línur til skiptis; lína 1 þegar `deaths_by_source[id] % 2 == 1`, annars lína 2)

| id | Lína 1 | Lína 2 |
|---|---|---|
| `draugur` | Draugar þola illa ljós. Í myrkri bítur vopnið þitt bara hálft á þá. | Hleyptu draugnum ekki út úr ljósinu, barnið mitt. Þar er hann veikastur. |
| `utilegumadur` | Útilegumenn kasta grjóti úr fjarska. Stattu bak við stólpa þegar hann miðar. | Hann kastar þegar línan er heil. Stígðu til hliðar og hlauptu svo að honum. |
| `nykur` | Nykurinn hleypur beint og getur ekki beygt. Láttu hann renna á vegg. | Stattu aldrei fyrir nykri. Víktu, og sláðu meðan hann er vankaður. |
| `skoffin` | Augnaráð skoffíns drepur. Blindaðu það með Blossa áður en það horfir. | Horfðu ekki í augun á skoffíni. Stökktu þvert á línuna sem það dregur. |
| `stufur` | Stúfarnir eru smáir en þrír saman. Láttu þá hópast og sláðu þá alla í einu. | Einn stúfur er lítið mál. Það eru hinir tveir sem bíta í hælana. |
| `hurdaskellir` | Hurðaskellir skellir svo húsið nötrar. Stökktu í gegnum bylgjuna. | Eftir skellinn stendur hann móður. Þá er lag að slá hann. |
| `ketkrokur` | Ketkrókur krækir í þig með stönginni. Stökktu þvert á rauðu línuna. | Láttu hann ekki draga þig til sín, Sunna mín. Krókurinn fer bara beint. |
| `skuggabaldur` | Skuggabaldur verður ekki veginn. Hann kemur þegar lampinn tæmist og fer þegar hann fær lýsi. | Hann beið eftir að lampinn tæmdist. Finndu lýsi, þá hverfur hann aftur. |
| `natttroll` | Nátttröll þola ekki dagsbirtu. Vankaðu það og kveiktu ljós: þá verður það að steini. | Láttu tröllið hlaupa á vegg. Vankað tröll dagar uppi í ljósi elds eða Blossa. |
| `jolakottur` | Þú sérð bara augun í honum. Kveiktu eldana í salnum, þá sérðu hann allan. | Jólakötturinn slekkur eldana þína. Kveiktu þá aftur, annars sérðu hann ekki. |
| `gryla` | Þegar hún slekkur ljósin bítur ekkert á hana fyrr en öll fjögur loga. | Grýla kallar á sveinana sína þegar hún þreytist. Láttu þá ekki umkringja þig. |
| `lava` | Glóandi hraunið brennir í gegnum skó. Gakktu í kringum það, barnið mitt. | Hraunið lýsir fallega en það drepur. Horfðu niður fyrir fæturna á þér. |
| `utburdur` | Útburðurinn vælir og lampinn dofnar. Felldu hann áður en myrkrið nær þér. | Væl útburðar meiðir ekki sjálft. Það er myrkrið á eftir sem er hættulegt. |
| `sending` | Sending fer í gegnum veggi og finnur þig alltaf. En eitt högg dugar á hana. | Flýðu ekki sendingu, hún eltir. Snúðu þér við og sláðu hana einu sinni. |
| `haugbui` | Haugbúinn fer aldrei langt frá haugnum. Farðu framhjá ef þú þarft ekki féð. | Haugaeldurinn gefur honum afl. Blossi slekkur eldinn um stund. |
| `gluggagaegir` | Gluggagægir stendur kyrr meðan þú horfir á hann í ljósi. Snúðu aldrei baki við. | Hann færir sig þegar þú lítur undan. Hafðu augun á honum og lampann á lofti. |
| `dropasteinn` | Þegar loftið er laust sýnir rauður hringur hvar steinninn lendir. Farðu undan. | Stattu aldrei kyrr undir lausu lofti, barnið mitt. Steinarnir bíða ekki. |
| `glodagos` | Gígarnir gjósa til skiptis og rauði hringurinn kemur fyrst. Fylgstu með þeim. | Jörðin varar við áður en hún gýs. Rautt þýðir að þú átt að fara. |
| `thorgeirsboli` | Þorgeirsboli dregur húðina á eftir sér. Slóðin hægir á þér; Blossi brennir hana. | Láttu bolann hlaupa á vegg eins og nykurinn. Hann sér ekkert fyrir bræði. |

## 3b · Hvað drap, upptök v3 (sama regla)

| id | Lína 1 | Lína 2 |
|---|---|---|
| `tilberamodir` | Tilberamóðirin situr kyrr og lætur aðra stela. Felldu tilberana á heimleiðinni. | Þýfið læknar hana. Náðu tilberunum áður en þeir komast heim til hennar. |
| `gattathefur` | Gáttaþefur finnur lyktina og sogar þig til sín. Stökktu burt áður en hann bítur. | Hann hefur langt nef og stuttar tennur. Vertu ekki fyrir framan nefið á honum. |
| `afturganga` | Afturgangan rís aftur úr myrkri mold. Felldu hana í ljósi elds eða Blossa. | Sá sem deyr í ljósi liggur kyrr. Mundu það þegar þú fellir afturgöngu. |
| `hverafugl` | Hverafuglar synda í glóandi sprungum. Sláðu þá meðan þeir eru uppi. | Hann kemur upp úr annarri sprungu en hann fór niður í. Fylgstu með þeim öllum. |
| `svipur` | Svipur sést aðeins í svip. Bíddu eftir honum og sláðu um leið og hann birtist. | Hann hverfur og kemur aftur við hlið þér. Stattu ekki kyrr meðan hann er horfinn. |
| `skeljaskrimsli` | Skeljarnar hlífa því að framan. Komdu aftan að því eða vankaðu það með Blossa. | Hlustaðu eftir hringlinu í skeljunum. Það snýr sér hægt: hlauptu í kringum það. |
| `bjugnakraekir` | Bjúgnakrækir hangir í rjáfrinu. Þegar skugginn á gólfinu stækkar dettur hann. | Þú nærð ekki til hans uppi. Forðastu skuggann og sláðu þegar hann lendir. |
| `skyrgamur` | Skyrgámur kastar skyri þangað sem þú stendur. Stattu ekki í pollinum. | Í skyrinu ertu sein á þér, barnið mitt. Gakktu í kringum pollana. |
| `djakni` | Djákninn er dauður og hálfónæmur fyrir höggum. Hringdu kirkjuklukkunni. | Klukkan þegir í myrkri. Haltu eldinum við hana logandi og hringdu svo. |

Finni prófið `test_killed_by_line_for_every_lethal_source` upptök sem vantar hér (t.d. auðkenni Elite-afbrigðis eða nýrrar hættu): ekki skrifa línu sjálfur; teldu upptökin upp í skýrslunni og láttu þau nota línur grunnveru sinnar ef hún er til (afbrigði V25 hafa `base` í `ELITE_VARIANTS`), annars almenna línu.

## 3c · Hætt (`abandoned`, tvær til skiptis)

1. Þú snerir við í tæka tíð. Það er engin skömm að koma heim, Sunna mín.
2. Nóttin bíður til morguns. Hvíldu þig og reyndu aftur.

## 3d · Sigur sem er ekki söguáfangi (`victory`, lína nr. `runs_won % 4`)

0. Sólin kom upp eina ferðina enn. Sestu, ég á heitt á könnunni.
1. Þú ert orðin vön fjallinu. En það venst aldrei þér, mundu það.
2. Enn eitt árið fær sína sól. Ég prjóna á meðan þú hvílir þig.
3. Grýla sefur fram á næsta vetur. Það er þér að þakka, barnið mitt.

## 3e · Fyrsta lokna run með vopni (`weapon:<id>`)

| id | Lína |
|---|---|
| `atgeir` | Atgeirinn er langur og seinn. Haltu óvinunum frá þér með honum. |
| `sax` | Saxið er stutt og snöggt. Þú verður að þora nær með það í hendi. |
| `slongva` | Slöngvan nær langt en ver þig ekki. Hafðu alltaf bil á milli. |
| `stafur` | Galdrastafurinn fyllir lampann þegar hann hittir. Sláðu oft með honum. |
| `rimmugygur` | Rimmugýgur er þung öxi. Hladdu höggið og láttu hana um verkið. |
| `bogi` | Dragðu bogann til fulls áður en þú sleppir. Örvar kvikna við eldstæði. |
| `fotbitur` | Fótbítur ver þig ef þú lyftir honum á réttu augnabliki. Æfðu það. |

## 4 · Almennt (`general`, lína nr. `runs_started % 12`)

0. Mundu: tómur lampi kallar á Skuggabaldur.
1. Kveiktu á eldstæðunum, barnið mitt. Þau loga þótt lampinn dofni.
2. Það sem þú sérð ekki er fljótara en þú heldur.
3. Tilberinn stelur og hleypur. Náðu honum strax, þá færðu meira en hann tók.
4. Rautt á gólfinu þýðir hætta. Farðu af því áður en það fyllist.
5. Lýsið er bæði líf þitt og gjaldmiðill. Eyddu því ekki í óþarfa.
6. Blossinn lýsir upp það sem felur sig. En hann kostar lýsi.
7. Tunnurnar í hellunum geyma lýsi. Brjóttu þær áður en lampinn tæmist.
8. Rúnirnar á steinunum eru eldri en bærinn okkar. Veldu þær sem hæfa vopninu.
9. Huldukonan selur dýrt en svíkur engan. Geymdu silfur handa henni.
10. Fjögur innsigli halda salnum lokuðum. Hreinsaðu herbergin til að brjóta þau.
11. Silfrið kemur heim með þér þótt ljósið slokkni. Ég prjóna úr því.

## 5 · Titilskjár eftir sigur (`STORY_AFTER`, bætast við `STORY` þegar `story.year ≥ 1`)

1. Sólin kom upp. Svo lengdi nóttina aftur.
2. Á hverjum vetri sofnar sólin í fjallinu.
3. Og á hverjum vetri fer einhver að sækja hana.

## 6 · Eftirmáli (`EPILOGUE`, sex línur, 3 s hver) og kreditlisti (`CREDITS`)

1. Sunna leysti hnútinn á pokanum.
2. Sólin reis upp úr hellinum og yfir fjallið.
3. Lengsta nóttin var liðin.
4. Í baðstofunni slökkti Amma á kertinu og lagði frá sér prjónana.
5. En Grýla deyr aldrei alveg.
6. Og að ári lengir nóttina á ný.

Kreditlisti (engin nöfn fólks; notandinn hafnaði nafni):

1. SÓLHVÖRF · 2026
2. Öll grafík, hljóð og tónlist verða til í kóða.
3. Verurnar eru úr íslenskri þjóðtrú.
4. Íslenzkar þjóðsögur og ævintýri · Jón Árnason, 1862–1864
5. Jólin koma · Jóhannes úr Kötlum, 1932
6. Takk fyrir að spila.

## 7 · Þrettándinn (`THRETTANDINN`, átta línur)

1. Á þrettándanum brann bálið á hlaðinu.
2. Sveinarnir þrettán gengu til fjalla, einn af öðrum.
3. Enginn þeirra leit um öxl.
4. Kertasníkir fór síðastur og skildi eftir eitt kerti.
5. Amma setti það í gluggann.
6. Jólin voru úti og dagurinn lengdist um hænufet.
7. Sunna hengdi lampann á snagann við dyrnar.
8. Hann logar enn.

## 8 · Fyrsta heimsókn (lína undir silfrinu)

Dyrnar út í nóttina eru efst í stofunni.

## Opnun

`reg.unlock("decor", "jolastjarna", "threttandinn", "Jólastjarna")`.
