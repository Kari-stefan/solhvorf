# SÓLHVÖRF — hönnunarskjal

*Lengsta nóttin.* Top-down action roguelike úr íslenskri þjóðtrú, í Python 3.12+ og pygame 2.6.1 (keyrir líka á pygame-ce 2.5.8).

| | |
|---|---|
| **Nafn** | ______________________ |
| **Áfangi** | ______________________ |
| **Dagsetning** | 25. nóvember 2026 |
| **Útgáfa** | 2.0 |

> **Um þessa skrá.** DESIGN.md hefur sama efni og `honnunarskjal.pdf`. Myndrit eru í Mermaid. Myndir sem eru teiknaðar í PDF-útgáfunni (mockup-myndir úr pygame-ce, sprites, kort, wireframes) eru hér settar fram sem lýsing, töflur eða sprite-grid með sömu gildum. Forsíða PDF-útgáfunnar sýnir Sunnu með lampann í myrkum helli, augu allt í kring og Bossana þrjá í skugganum fyrir ofan titilinn.

## Efnisyfirlit

Kaflar 1 (forsíða) og 2 (efnisyfirlit) eru þessi síða.

**A. Yfirsýn**

- [3. Yfirlit](#3-yfirlit)
- [4. Saga og heimur](#4-saga-og-heimur)

**B. Spilun**

- [5. Core loop](#5-core-loop)
- [6. Meta loop](#6-meta-loop)
- [7. Stjórntæki](#7-stjórntæki)
- [8. Leikmaður og ljóskerfið](#8-leikmaður-og-ljóskerfið)
- [9. Vopn](#9-vopn)
- [10. Rúnir (power-ups)](#10-rúnir-power-ups)

**C. Efni**

- [11. Óvinir](#11-óvinir)
- [12. Bossar](#12-bossar)
- [13. Biomes og kortagerð](#13-biomes-og-kortagerð)

**D. Upplifun**

- [14. UI/HUD](#14-uihud)
- [15. Art direction](#15-art-direction)
- [16. Game feel](#16-game-feel)
- [17. Hljóðhönnun](#17-hljóðhönnun)
- [18. Achievements og tölfræði](#18-achievements-og-tölfræði)

**E. Tækni**

- [19. Möppu- og skráauppbygging](#19-möppu--og-skráauppbygging)
- [20. Klasarit](#20-klasarit)
- [21. Game state machine](#21-game-state-machine)
- [22. Game loop](#22-game-loop)
- [23. config.py](#23-configpy)
- [24. Collision-kerfi, entity-stjórnun og object pooling](#24-collision-kerfi-entity-stjórnun-og-object-pooling)
- [25. Vistunarsnið](#25-vistunarsnið)

**F. Framkvæmd**

- [26. Útfærsluáætlun](#26-útfærsluáætlun)
- [27. Prófanir](#27-prófanir)
- [28. Áhætta og forgangsröðun](#28-áhætta-og-forgangsröðun)
- [29. Viðauki: orðalisti](#29-viðauki-orðalisti)

**G. Viðauki: Áfangi 2**

- [30. Yfirlit áfanga 2](#30-yfirlit-áfanga-2)
- [31. Útlit og hreyfing (bylgja 1 og P24a)](#31-útlit-og-hreyfing-bylgja-1-og-p24a)
- [32. Ljós, áhrif og tilfinning (bylgja 2 og P24b)](#32-ljós-áhrif-og-tilfinning-bylgja-2-og-p24b)
- [33. Bossar sem atriði og skjáir (bylgja 3)](#33-bossar-sem-atriði-og-skjáir-bylgja-3)
- [34. Nýtt efni (bylgjur 4 og 5)](#34-nýtt-efni-bylgjur-4-og-5)
- [35. Skjáir, afköst og jafnvægi (bylgja 6)](#35-skjáir-afköst-og-jafnvægi-bylgja-6)
- [36. Mjúkt myrkur (P30, eftir v2)](#36-mjúkt-myrkur-p30-eftir-v2)
- [37. Skuggastökk helst í salnum (P31, eftir v2.1)](#37-skuggastökk-helst-í-salnum-p31-eftir-v21)

**H. Viðauki: v3**

- [38. Yfirlit v3](#38-yfirlit-v3)
- [39. Áfangi A: Traustur (bylgjur 0–4)](#39-áfangi-a-traustur-bylgjur-04)
- [40. Áfangi B: Djúpur (bylgjur 5–7)](#40-áfangi-b-djúpur-bylgjur-57)
- [41. Áfangi C: Fágaður (bylgjur 8–10)](#41-áfangi-c-fágaður-bylgjur-810)
- [42. Skipanalínan í v3](#42-skipanalínan-í-v3)
- [43. Skorið og ekki gert](#43-skorið-og-ekki-gert)

---

# A. Yfirsýn

*Hvað leikurinn er, fyrir hvern og hvaða saga er sögð.*

## 3. Yfirlit

SÓLHVÖRF er top-down action roguelike úr íslenskri þjóðtrú þar sem ljósið er allt í senn: sjónin þín, skotfærin þín og klukkan. Þegar lýsið klárast sérðu ekki lengur hvað er að elta þig.

| Tegund | Spilarar | Lengd runs | Tækni | Upplausn | Skrár |
|---|---|---|---|---|---|
| Top-down action roguelike með meta progression | Einn | 15:28–19:57 (15–20 mín.) | Python 3.12+, pygame 2.6.1 (líka pygame-ce 2.5.8), engin önnur söfn | 1280 × 720 rökræn; heimurinn er teiknaður í 640 × 360 og skalaður ×2; F11 fyrir fullscreen | Engar mynda- eða hljóðskrár: allt er búið til í kóða |

**Hugmyndin.** Á vetrarsólhvörfum kemur sólin ekki upp. Grýla bar hana heim í pokanum sínum og faldi hana neðst í hellinum sínum. Þú ert Sunna, vinnukona á bænum undir fjallinu, og átt síðasta lampann sem logar enn. Lampinn lýsir upp hring í kringum þig. Utan hans sérðu ekkert nema augu.

Hvert run er þrjár hæðir sem eru búnar til úr seed í hvert skipti: Hraunhellar, Íshellar og Grýluhellir. Hver hæð er stórt kort með tíu herbergjum og göngum sem þú kannar, og endar á Boss: Nátttröllinu, Jólakettinum og Grýlu sjálfri. Lýsið brennur stöðugt, ljóshringurinn minnkar með því og verurnar verða hraðari í myrkri. Á leiðinni velurðu rúnir sem breyta því hvernig þú spilar. Þegar þú deyrð byrjarðu upp á nýtt, en silfrið sem þú safnaðir fer til Ömmu sem prjónar á þig flíkur fyrir næstu ferð.

Mockup af leiknum í 1280 × 720: dimmt herbergi með fjólugráu gólfi, hlýr ljóshringur í kringum leikmann, HUD í hornum. Sjá kafla 14 fyrir nákvæm hnit.

*Mynd 1: Bardagaherbergi í Hraunhellum. Sunna í miðjum ljóshringnum sveiflar atgeir að draug (talan 12 er damage). Útilegumaður miðar (rauða brotalínan er viðvörun), tilberi nálgast, og tvö pör af augum bíða utan ljóssins. Uppi til vinstri: hjörtu, lýsismælir og silfur. Uppi til hægri: minimap.*

> **Um myndirnar.** Myndirnar af leiknum eru mockup, ekki skjáskot úr tilbúnum leik. Þær eru samt teiknaðar með pygame-ce 2.5.8 og nákvæmlega þeim aðferðum sem skjalið lýsir: sprites úr textagridum (kafli 15), hæðir úr kortagerðinni (kafli 13) og lightmap sem er margfaldað yfir heiminn (kafli 15). Aðferðirnar virka því og leikurinn á að líta svona út eða betur.

### Þrjár hönnunarstoðir

Allt í leiknum þarf að styðja að minnsta kosti eina af þessum þremur stoðum. Hugmynd sem styður enga þeirra á ekki heima í leiknum.

**1. Ljósið er allt.** Eitt kerfi stjórnar því hvað þú sérð, hversu hættulegar verurnar eru og hvað þú hefur efni á. Lýsið fer í að sjá, í skot, í Blossa og í að kveikja eldstæði, og það er aldrei nóg af því.

**2. Sanngjarnt en erfitt.** Hver einasta árás óvinar sýnir viðvörun fyrst (telegraph). Þegar þú deyrð er það út af eigin ákvörðunum, aldrei út af einhverju sem þú gast ekki séð.

**3. Verurnar eru reglurnar.** Hver vera heldur einu einkenni úr þjóðsögunum og það einkenni er reglan hennar í leiknum. Ef þú þekkir söguna veistu hvernig á að vinna veruna.

| Biomes og hæðir | Óvinir | Bossar | Vopn | Rúnir | Flíkur (meta) | Achievements | Óvinir í fullu runi |
|---|---|---|---|---|---|---|---|
| 3 | 9 + 2 sérverur | 3, hver með 3 phases | 4 | 18 | 6 flíkur, 17 level | 16 | um 95 |

### Fastar ákvarðanir og hvar þær eru útfærðar

| Ákvörðun | Útfærsla | Kafli |
|---|---|---|
| Roguelike með meta progression | Dauði endar runið; silfur fer til Ömmu sem prjónar varanlegar flíkur og vopn opnast | 5, 6 |
| Melee + ranged + Dash; vopn breytir spilun | Fjögur vopn, hvert með grunnárás (LMB) og sérárás sem kostar lýsi (RMB) | 8, 9 |
| 15–20 mínútna run, 3 biomes með Boss hvert | Tímaáætlun reiknuð úr herbergja-, óvina- og Boss-tölum: 15:28 til 19:57 | 12, 13 |
| Herbergi og kort búin til procedurally | 80 × 48 tile hæðir úr seed; frumgerð prófuð á 6000 hæðum | 13 |
| Dökkur heimur, mikið af particles, drungalegt og EPIC | Pixel-art verur, litað lightmap, glóandi augu í myrkri, 14 particle-forskriftir | 15, 16 |
| Öll grafík og öll hljóð búin til í kóða | Sprites sem textagrid í kóðanum, tiles teiknuð með fill, hljóð úr array-einingunni | 15, 17 |
| JSON-vistun, stillingar, achievements, tölfræði | Ein skrá, save/save.json, skrifuð á öruggan hátt | 18, 25 |
| 60 FPS með 150+ entities | Mæld frumgerð: 2.1 ms á ramma með 150 óvini, 100 skot og 1500 agnir | 24 |
| EKKI: daily seed, leaderboard, codex, netplay, multiplayer | Ekkert af þessu er í leiknum; sjá Won't í kafla 28 | 28 |

## 4. Saga og heimur

Sagan er sögð með umhverfinu og nokkrum textalínum. Engin samtöl og ekkert langt intro: leikmaður er kominn í baðstofuna innan tíu sekúndna.

**Sagan.** Lengsta nótt ársins tekur ekki enda. Í sveitinni undir fjallinu slokkna ljósin eitt af öðru og fólk segir að Grýla hafi borið sólina heim í pokanum sínum, svo jólin komi aldrei og það verði alltaf dimmt. Á bænum er einn lampi eftir sem logar. Sunna tekur hann og atgeirinn af veggnum og gengur inn í fjallið.

**Stemning.** Drungalegt og stórt, en ekki hryllingur. Verurnar eru ógnvekjandi í myrkri og svolítið broslegar í birtu, eins og í þjóðsögunum. Allur texti er á íslensku og stuttur.

**Endir.** Þegar Grýla fellur opnar Sunna pokann. Sigurskjárinn sýnir fjallið og sólina koma upp, ásamt tölum úr runinu.

**Sunna** (Leikmaðurinn; sprite `sunna`). Vinnukona með rauða húfu, lopapeysu og síðasta lampann. Hún segir ekkert; lampinn talar fyrir hana.

**Amma** (Baðstofan (meta); sprite `amma`). Situr við eldinn og prjónar. Hún tekur silfur og gefur flíkur sem endast milli runs. Enginn fer í jólaköttinn á hennar vakt.

**Huldukonan** (Kaupmaður í fjallinu; sprite `huldukona`). Býr í steininum. Ein á hverri hæð, í bláum kjól, og selur lýsi, hjarta eða rún fyrir silfur.

### Verurnar og þjóðtrúin

| Vera | Í þjóðtrúnni | Í leiknum |
|---|---|---|
| Draugur | Uppvakningur sem þolir illa birtu. | Svífur beint að þér og slær. |
| Tilberi | Galdravera úr rifbeini og ull, send til að stela. | Skýst að þér, stelur 15 lýsi við snertingu og flýr í 6000 ms. |
| Útilegumaður | Sekur maður sem lifir á fjöllum og kastar grjóti að ferðalöngum. | Heldur 90–140 px fjarlægð, miðar í 600 ms (rauð brotalína) og kastar steini á 200 px/s.. |
| Nykur | Grár hestur úr vötnum með öfuga hófa. | Krafsar í 600 ms og æðir svo beint á 280 px/s þar til hann rekst á vegg. |
| Skoffín | Afkvæmi refs og kattar; augnaráðið drepur. | Situr kyrrt. |
| Skotta | Ættardraugur með skotthúfu sem fylgir fólki og gerir því óleik. | Heldur 100–160 px fjarlægð og leggur Kuldaský (radíus 36 px, 4000 ms) þar sem þú stendur: skýið dregur 6 lýsi/s og hægir þig um 20%. |
| Stúfur | Minnsti jólasveinninn. | Kemur alltaf þrír saman (eitt kaup kostar 2 threat). |
| Hurðaskellir | Jólasveinninn sem skellir hurðum svo allt nötrar. | Lyftir höndunum í 800 ms og skellir: höggbylgja stækkar í 56 px á 300 ms. |
| Ketkrókur | Jólasveinninn sem krækir sér í kjöt með löngum krók. | Miðar króknum í 700 ms (rauð lína, 150 px) og skýtur honum á 320 px/s. |
| Skuggabaldur | Afkvæmi kattar og tófu; vera úr myrkrinu. | Birtist 8000 ms eftir að lýsið klárast, 160 px frá þér, og eltir þig í gegnum veggi. |
| Kertasníkir | Jólasveinninn sem eltir kertin. | Kemur aðeins í bardaganum við Grýlu. |
| Nátttröllið | Tröll sem verður að steini ef dagsbirtan nær því. Í sögunni um nátttröllið á glugganum tefur stúlkan það þar til birtir. | Dagar uppi: þegar tröllið er vankað (eftir Áhlaup á vegg) og er innan ljóss frá Blossa eða logandi eldstæði tekur það tvöfalt damage og er vankað 1000 ms lengur.. |
| Jólakötturinn | Köttur Grýlu sem tekur þá sem fá enga nýja flík fyrir jólin. | Ósýnilegur utan ljóss: aðeins gulu augun sjást. |
| Grýla | Tröllkona í fjöllunum, móðir jólasveinanna, sem ber óþekk börn heim í poka. | Myrkrið: í Phase 3 slekkur hún á öllum eldstæðum, helmingar ljósradíus þinn og tekur ekkert damage fyrr en öll fjögur loga. |

### Texti í leiknum

| Hvenær | Texti |
|---|---|
| Titilskjár | „Á lengstu nótt ársins kom sólin ekki upp.“ |
| Titilskjár | „Grýla bar hana heim í pokanum sínum.“ |
| Titilskjár | „Þú átt síðasta lampann sem logar enn.“ |
| Lýsi undir 20 | „Lýsið er að klárast.“ |
| Lýsi í 0 | „Eitthvað hreyfist í myrkrinu.“ |
| Herbergi hreinsað | „Innsigli brotið.“ |
| Öll fjögur innsigli | „Hliðið er opið.“ |
| Nátttröll vankað í ljósi | „Dagaði uppi.“ |
| Grýla, Phase 3 | „Kveiktu á eldstæðunum!“ |
| Dauði | „Ljósið slokknaði í {biome}.“ |
| Sigur | „Sólin kemur upp.“ |

---

# B. Spilun

*Lykkjurnar, stjórntækin, leikmaðurinn, ljósið, vopnin og rúnirnar.*

## 5. Core loop

Sama lykkjan þrisvar, alltaf með meiri pressu: kanna hæðina, hreinsa fjögur bardagaherbergi til að brjóta innsiglin á hliðinu, sigra Boss, velja rún og fara niður.

```mermaid
flowchart LR
    A["KANNA<br/>myrkrið felur hæðina,<br/>lampinn sýnir hana"] --> B["BERJAST<br/>herbergið læsist<br/>þar til allt er dautt"]
    B --> C["SAFNA<br/>lýsi, silfur, hjörtu"]
    C --> D{"4 innsigli<br/>brotin?"}
    D -- nei --> A
    D -- já --> E["BOSS<br/>hliðið opnast"]
    E --> G["VELJA<br/>ein rún af þremur"]
    G --> H["NIÐUR<br/>næsta hæð"]
    H --> A
```

*Mynd 2: Lykkja einnar hæðar. Fjögur brotin innsigli opna hliðið að Boss-salnum.*

```mermaid
flowchart LR
    A["Gengið inn"] --> B["Hurðir læsast<br/>150 ms"]
    B --> C["Telegraph<br/>800 ms"]
    C --> D["Wave spawnar"]
    D --> E{"Wave búin?<br/>≤ 2 á lífi eða 12 s"}
    E -- "fleiri waves" --> C
    E -- "allt dautt" --> F["Innsigli brotnar,<br/>hurðir opnast"]
    F --> G{"30% líkur"}
    G --> H["Verðlaun:<br/>lýsi, hjarta eða silfur"]
```

*Mynd 3: Lykkja eins bardagaherbergis.*

**Ein mínúta í leiknum**

1. **0 s.** Þú gengur inn í dimmt herbergi. Hurðin skellur í lás. Í jaðri ljóssins sérðu þrjú pör af augum.
2. **5 s.** Tveir draugar svífa inn í ljósið. Tvær sveiflur með atgeirnum og annar er dauður; lampinn fær 2 lýsi.
3. **12 s.** Tilberi skýst úr myrkrinu og lýsið dettur um 15. Þú eltir hann út úr ljósinu og nærð honum við vegginn: 20 til baka.
4. **20 s.** Útilegumaður miðar. Rauða línan verður heil og þú dash-ar þvert á hana.
5. **30 s.** Lýsið er komið í 31. Blossi myndi vanka alla þrjá sem eru eftir, en þá áttu 6 eftir og tvö herbergi í hliðið. Þú kveikir frekar á eldstæðinu í horninu fyrir 10.
6. **50 s.** Síðasti draugurinn deyr. „Innsigli brotið.“ Hurðirnar opnast og lýsisdropi liggur eftir á gólfinu.

**Hversu erfitt verður þetta**

| Hæð | Budget | Óvinir | Tími | Það sem þú lærir |
|---|---|---|---|---|
| 1 · Hraunhellar | 6–9 | um 28 | 4:13–5:33 | Að lýsið brennur, að halda óvinum í ljósinu og að lesa viðvaranir. |
| 2 · Íshellar | 10–13 | um 28 | 5:08–6:38 | Svell og áhlaup: staðsetning skiptir meira máli en hraði. |
| 3 · Grýluhellir | 14–17 | um 40 | 6:06–7:46 | Engin eldstæði loga fyrir fram: þú borgar fyrir hvert ljós. |

Budget er threat per bardagaherbergi (kafli 11). Erfiðleikinn vex með nýjum tegundum og samsetningum, ekki bara fleiri óvinum.

## 6. Meta loop

Milli runs ertu í **baðstofunni** (`HubState`): litlu herbergi, 20 × 12 tiles, með Ömmu við eldinn, vopnakistu og dyrum út í nóttina. Þú gengur að hlutunum og ýtir á E. Meta progression gefur fleiri valkosti og svolítið forskot, en gerir leikinn ekki auðveldan: allar flíkur samanlagt gefa +12% damage, +9% hraða og eitt hjarta.

```mermaid
flowchart LR
    A["Baðstofan"] --> B["Velja vopn<br/>úr vopnakistunni"]
    B --> C["RUN<br/>3 hæðir, 3 Bossar"]
    C -- "dauði" --> D["Game over<br/>silfur lagt inn"]
    C -- "Grýla sigruð" --> E["Sólarupprás<br/>silfur + 50 lagt inn"]
    D --> F["Amma prjónar:<br/>6 flíkur, 17 level"]
    E --> F
    F --> G["Ný vopn opnast:<br/>Sax, Slöngva, Galdrastafur"]
    G --> A
```

*Mynd 4: Meta-lykkjan. Bæði sigur og tap skila silfri til Ömmu.*

**Flíkur Ömmu** (varanlegar; taka gildi í byrjun næsta runs)

| Flík | Áhrif | Level | Verð í silfri |
|---|---|---|---|
| Vettlingar | +4% damage á level | 3 | 40 / 90 / 160 |
| Húfa | Lýsi brennur 5% hægar á level | 3 | 40 / 90 / 160 |
| Sauðskinnsskór | Dash cooldown 5% styttra á level | 3 | 40 / 90 / 160 |
| Sokkar | +3% hraði á level | 3 | 30 / 70 / 130 |
| Trefill | +10% silfur á level | 3 | 30 / 70 / 130 |
| Lopapeysa | +1 hámarkslíf á level | 2 | 120 / 260 |

**Vopn** (opnuð í vopnakistunni)

| Vopn | Verð | Skilyrði |
|---|---|---|
| Atgeir | ókeypis | ekkert |
| Sax | 150 | ekkert |
| Slöngva | 250 | Nátttröllið sigrað einu sinni |
| Galdrastafur | 350 | Jólakötturinn sigraður einu sinni |

Allt samanlagt kostar **2460 silfur**. Fullt sigur-run gefur um 500 silfur og run sem endar á 2. hæð um 180, svo allt opnast á 8–12 runum.

**Silfur** er eini gjaldmiðillinn. Það fellur úr óvinum (tölur í kafla 11), Elite gefur 15, kista 20–30 og Bossar 40 / 60 / 80. Í runinu geturðu eytt því hjá Huldukonunni; það sem þú átt þegar runið endar leggst inn hjá Ömmu. Valið er því alltaf: styrkja þetta run eða það næsta.

## 7. Stjórntæki

| Aðgerð | Lyklaborð + mús | Heiti í kóða | Athugasemd |
|---|---|---|---|
| Hreyfing | `W A S D` | `move` | 8 áttir, hraði alltaf 90 px/s (ská-hreyfing er normalíseruð). |
| Miðun | `Mús` | `aim` | Músarhnit í glugga eru deilt með 2 og myndavél bætt við til að fá heimshnit. |
| Grunnárás | `Vinstri músartakki` | `primary` | Má halda inni. Melee-högg gefa lýsi. |
| Sérárás | `Hægri músartakki` | `secondary` | Kostar lýsi. Sést á vopnatákni í HUD. |
| Dash | `Bil` | `dash` | 64 px á 160 ms í hreyfiátt (eða miðunarátt ef þú stendur kyrr). I-frames í 180 ms. |
| Blossi | `Q` | `flare` | Kostar 25 lýsi, cooldown 3000 ms. |
| Nota | `E` | `interact` | Eldstæði, tunna, kista, rúnasteinn, Huldukonan, stigi, Amma, vopnakista. |
| Kort | `Tab (haldið)` | `map` | Stórt kort yfir það sem þú hefur séð. Leikurinn stoppar ekki. |
| Pása | `Esc` | `pause` | Stoppar allt, líka lampann. |
| Fullscreen | `F11` | `fullscreen` | Vistast í stillingum. |
| Slökkva á hljóði | `M` | `mute` | Vistast í stillingum. |

**Input buffer.** Ef ýtt er á árás, Dash eða Blossa á meðan önnur aðgerð er í gangi er skipunin geymd í 120 ms og framkvæmd um leið og hægt er. **Miðun.** `world = mouse / 2 + camera`. **Valmyndir** virka bæði með W/S + Enter og með mús; hnappur í fókus fær ramma í #FFD166. Lyklar eru skilgreindir í `KEYS` í config.py og `InputManager` er eini staðurinn sem les þá.

## 8. Leikmaður og ljóskerfið

Þetta er kerfið sem gerir SÓLHVÖRF öðruvísi en aðra dungeon-leiki. Það á að vera tilbúið og skemmtilegt (M3) áður en fyrsti óvinurinn er forritaður.

**Sunna**

| Hvað | Gildi | Skýring |
|---|---|---|
| Líf | 6 (mest 10) | Sýnt sem hjörtu; hvert hjarta er 2 líf. |
| Hraði | 90 px/s | 5.6 tiles á sekúndu. |
| Hitbox | hringur, radíus 5 px | Minni en 16 × 16 sprite-ið, miðjaður við fætur. |
| I-frames eftir högg | 800 ms | Sprite-ið blikkar; Sunnu er ýtt 14 px frá. |
| Dash | 64 px á 160 ms | I-frames í 180 ms. Fer ekki í gegnum veggi. Cooldown 900 ms. |
| Pickups | segull 40 px | Sogast að á 240 px/s; teknir upp innan 14 px. |

**Lampinn** (`Lantern`)

- Geymir 0–100 **lýsi** (`oil`). Þú byrjar hvert run með 100.
- Lýsið brennur 0.4 á sekúndu, alltaf, nema í pásu og á valskjám. Fullur lampi endist í 250 s.
- Ljósradíus í px: `r = 40 + 80 × oil / 100`.
- Undir 20 lýsi blikkar mælirinn og hljóð heyrist einu sinni.
- Lampinn flöktir: radíus ± 2 px á 100 ms fresti. Það er aðeins útlit.
- **Í ljósi** (`is_lit`) er punktur sem er innan radíuss frá ljósi og í sjónlínu frá því. Þessi eina regla er notuð við teikningu, í AI og í rúnum.

Þrjár myndir af sama herbergi: við 100 lýsi (radíus 120 px) sést allt herbergið; við 45 lýsi (76 px) er óvinurinn kominn út í myrkrið; við 0 lýsi (40 px) sjást aðeins augu.

*Mynd 5: Sama herbergi með mismikið lýsi.*

**Hvað myrkrið gerir**

| Hver | Utan ljóss |
|---|---|
| Allir óvinir | +25% hraði. Aðeins augun eru teiknuð (emissive). |
| Draugur | Tekur hálft damage (minnst 1). |
| Jólakötturinn | Alveg ósýnilegur nema augun. |
| Nátttröllið | Dagar ekki uppi: enginn bónus þegar það er vankað. |
| Leikmaður | Sér ekki telegraphs sem byrja utan sjónlínu. |

> **Þegar lýsið klárast.** Radíusinn fer í 40 px og Blossi virkar ekki. Eftir 8 s birtist **Skuggabaldur** 160 px frá þér og eltir þig í gegnum veggi á 70 px/s (þú ferð 90). Hann gerir 2 damage og það er ekki hægt að drepa hann. Hann hverfur um leið og þú færð lýsi.

**Lýsi: hvaðan það kemur og í hvað það fer**

| Hvaðan / í hvað | Lýsi | Athugasemd |
|---|---|---|
| Melee-högg sem hittir | +1 | Einu sinni á sveiflu (Ljósblik +2). |
| Lýsistunna | +30 | 3–4 á hæð; E eða högg. |
| Dropi úr óvini | +6 | 20% líkur þegar óvinur deyr. |
| Tilberi drepinn með þýfi | +20 | Hann stal 15. |
| Lýsisflaska | +40 | 20 silfur hjá Huldukonunni. |
| Að sjá (sjálfkrafa) | −0.4 / s | Þess vegna þarftu að drífa þig. |
| Sérárás (RMB) | −6 til −12 | Eftir vopni (kafli 9). |
| Blossi | −25 | Sjá hér að neðan. |
| Kveikja á eldstæði | −10 | Ljós með 64 px radíus sem logar áfram. |

**Blossi** (`flare`): ljóssprenging með 80 px radíus. Kostar 25 lýsi, cooldown 3000 ms, lýsir í 400 ms.

| Hver | Áhrif Blossa |
|---|---|
| Allir óvinir í radíus | Vankaðir (Stunned) í 1500 ms. |
| Draugur | Tekur að auki 10 damage. |
| Skoffín | Blindað í 4000 ms: skýtur ekki. |
| Nátttröllið | Dagar uppi ef það er vankað (kafli 12). Annars engin áhrif. |
| Jólakötturinn | Sýnilegur í 3000 ms, líka utan ljóss. |
| Aðrir Bossar | Vankast ekki. |

> **Jafnvægisviðmið.** Leikmaður sem hreinsar alla 1. hæð á um 5:33 á að enda hana með 40–70 lýsi (dæmið til hægri endar í 57). Ef prufuspilun sýnir annað á að breyta `LAMP["drain_per_s"]`, ekki fjölda tunna.

**Lýsið á 1. hæð: dæmi**

| Hvað | Útreikningur | Lýsi |
|---|---|---|
| Í byrjun | fullur lampi | +100 |
| Lýsistunnur | 3 × 30 | +90 |
| Dropar úr óvinum | 28 óvinir × 20% × 6 | +34 |
| Melee-högg | 58 sveiflur sem hitta × 1 | +58 |
| Bruni | 333 s × 0.4 | −133 |
| Tilberi sleppur einu sinni |  | −15 |
| Tvö eldstæði kveikt | 2 × 10 | −20 |
| Einn Blossi |  | −25 |
| Fjögur Atgeirsköst | 4 × 8 | −32 |
| **Eftir við stigann** |  | **57** |

```mermaid
stateDiagram-v2
    direction LR
    [*] --> Move
    Move --> Attack: LMB eða RMB
    Attack --> Move: árás búin
    Move --> Dash: Bil, cooldown búið
    Attack --> Dash: Bil (hættir við árás)
    Dash --> Move: 160 ms
    Move --> Hooked: krókur Ketkróks hittir
    Hooked --> Move: 400 ms
    Move --> Dead: líf = 0
    Attack --> Dead: líf = 0
    Dead --> Move: rúnin Maður (einu sinni)
    Dead --> [*]
```

*Mynd 6: Stöður leikmanns. I-frames og cooldowns eru tímamælar, ekki stöður.*

## 9. Vopn

Þú ert með eitt vopn í hverju runi og velur það í vopnakistunni. Hvert vopn hefur **grunnárás** (LMB, ókeypis) og **sérárás** (RMB, kostar lýsi). Melee-grunnárásir gefa lýsi til baka, svo vopnið ræður því hvernig lampinn þinn lifir af. Hvert vopn er undirklasi af `Weapon` með sitt eigið `primary()` og `secondary()`.

| Vopn | Grunnárás (LMB) | Sérárás (RMB) | Passive | Leikstíll |
|---|---|---|---|---|
| **Atgeir** `Atgeir` | Sveifla: 12 damage, 110° bogi, 30 px, 420 ms á milli, +1 lýsi | Atgeirskast: 20 damage, **8 lýsi**, 260 px/s, 220 px, cooldown 900 ms; fer í gegnum alla | Sveiflan brýtur tunnur og hittir alla í boganum. | Jafnvægi: breið sveifla og kast sem fer í gegnum allt. |
| **Sax** `Sax` | Combo: 8 + 8 + 14 damage, 80° bogi, 22 px, 240 ms á milli, +1 lýsi | Hnífakast: 7 damage, **6 lýsi**, 300 px/s, 160 px, cooldown 600 ms; 3 skot í 24° blævæng | Dash cooldown 20% styttra. | Hraði: þriggja högga combo upp við óvininn. |
| **Slöngva** `Slongva` | Steinn: 9 damage, skot 280 px/s, 190 px, 380 ms á milli, +0 lýsi | Glóðarsteinn: 26 damage, **12 lýsi**, 240 px/s, 200 px, cooldown 1200 ms; springur, radíus 28 px | Engin melee-árás gefur lýsi, en lýsisdropar falla 30% í stað 20%. | Fjarlægð: öruggt en sveltir lampann. |
| **Galdrastafur** `Galdrastafur` | Ljósblik: 7 damage, 60° bogi, 36 px, 300 ms á milli, +2 lýsi | Ljósör: 24 damage, **10 lýsi**, 200 px/s, 240 px, cooldown 800 ms; fer í gegnum 3 óvini, lýsir 30 px | Blossi kostar 5 lýsi minna. | Ljós: stutt blik sem fyllir lampann og ljósör sem lýsir. |

Stærðir og drægni allra árása eru í töflunni hér að neðan.

*Mynd 7: Vopnin fjögur séð ofan frá. Gul svæði eru grunnárásir í réttum hlutföllum hvert við annað; bláar brotalínur eru sérárásir.*

**Reglur um damage**

1. Grunn-damage árásarinnar × (1 + bónusar). Bónusar leggjast saman: Vettlingar (+4% á level), Týr (+20% melee), Nauð (+30% við ≤ 2 líf).
2. Crit (rúnin Kaun, 20% líkur) tvöfaldar.
3. Varnarleysi margfaldar: vankaður Nykur ×2, Nátttröllið sem dagar uppi ×2, Grýla vönkuð ×2.
4. Draugur utan ljóss: niðurstaðan helminguð (námundað niður).
5. Damage er heil tala og aldrei minna en 1. Óvinir gera 1 eða 2 damage og það breytist aldrei: leikmaður á alltaf að geta reiknað hvað hann þolir mörg högg.

```python
# combat/damage.py: hrein föll, engin pygame-háð, prófuð í test_damage.py
def compute_damage(base, bonus=0.0, crit=False,
                   vulnerable=1.0, dark_draugur=False):
    d = int(base * (1 + bonus) * (2 if crit else 1)
            * vulnerable + 0.5)
    if dark_draugur:
        d //= 2
    return max(1, d)

compute_damage(12)                    # 12
compute_damage(12, bonus=0.2)         # 14
compute_damage(12, crit=True)         # 24
compute_damage(12, dark_draugur=True) # 6
compute_damage(12, vulnerable=2.0)    # 24
```

## 10. Rúnir (power-ups)

Rúnirnar eru það sem gerir hvert run öðruvísi en það síðasta. Sextán koma úr íslenska rúnakvæðinu og tvær eru galdrastafir. Hver rún fæst mest einu sinni í runi og gildir út runið.

**Hvar rúnir fást**

| Hvar | Tilboð | Í runi |
|---|---|---|
| Eftir Boss 1 og Boss 2 | 3 rúnir í boði, þú velur 1 | 2 |
| Rúnasteinn (einn á hæð) | 2 rúnir í boði, þú velur 1 | 3 |
| Huldukonan (ein á hæð) | 1 rún til sölu | 3 |

Í fullu runi færðu því 5–8 rúnir af 18. Vægi í drætti: algeng 60, sjaldgæf 30, mögnuð 10. Tilboð inniheldur aldrei rún sem þú átt og aldrei sömu rún tvisvar. Níu rúnir breyta bara einni tölu og nota klasann `StatRune`; hinar níu eru sér undirklasar af `Rune` sem hlusta á `EventBus`.

**Þrjár leiðir til að spila**

| Build | Rúnir | Af hverju það virkar |
|---|---|---|
| Ljósvörður | Sól, Úr, Bjarkan, Óss | Stór hringur og ódýr Blossi: óvinir eru sjaldan í myrkri og nátttröll daga uppi á færibandi. |
| Berserkur | Týr, Kaun, Nauð, Þurs | Sax eða Atgeir upp við óvininn. Nauð verðlaunar að vera nær dauða, Þurs gefur svigrúmið. |
| Hlaupari | Reið, Lögur, Hagall, Íss | Dash er vopnið: stutt cooldown, hagl í hverju stökki og hægir óvinir sem ná þér ekki. |

Hver rún er teiknuð úr 1–10 línum á 4 × 6 hnitaneti; línurnar eru í `RUNE_GLYPHS` í kafla 23.

*Mynd 8: Rúnirnar átján. Liturinn sýnir rarity: algeng (grá), sjaldgæf (blá), mögnuð (gyllt). Táknin eru teiknuð úr línum (`RUNE_GLYPHS` í config.py).*

| Rún | id | Rarity | Klasi | Áhrif |
|---|---|---|---|---|
| **Fé** (auður) | `fe` | Algeng | `StatRune` | +50% silfur úr öllu. |
| **Úr** (úði) | `ur` | Algeng | `StatRune` | Lýsi brennur 20% hægar. |
| **Þurs** (jötunn) | `thurs` | Sjaldgæf | `StatRune` | +2 hámarkslíf (eitt hjarta) og læknar 2 strax. |
| **Óss** (ás) | `oss` | Algeng | `StatRune` | Blossi kostar 15 lýsi í stað 25. |
| **Reið** (ferð) | `reid` | Algeng | `StatRune` | +12% hraði. |
| **Kaun** (sár) | `kaun` | Sjaldgæf | `CritRune` | 20% líkur á crit sem tvöfaldar damage. |
| **Hagall** (hagl) | `hagall` | Sjaldgæf | `HailRune` | Dash skilur eftir haglél: 12 damage á alla innan 24 px frá upphafsstað. |
| **Nauð** (neyð) | `naud` | Sjaldgæf | `NeedRune` | Við 2 líf eða minna: +30% damage og +15% hraði. |
| **Íss** (ís) | `iss` | Algeng | `FrostRune` | Melee-högg hægja á óvinum um 30% í 1500 ms. |
| **Ár** (gott ár) | `ar` | Algeng | `HarvestRune` | Læknar 2 líf í byrjun hverrar hæðar. |
| **Sól** (sól) | `sol` | Algeng | `StatRune` | Ljósradíus lampans +20%. |
| **Týr** (guðinn Týr) | `tyr` | Sjaldgæf | `StatRune` | +20% melee damage. |
| **Bjarkan** (björk) | `bjarkan` | Algeng | `StatRune` | Lýsistunnur gefa 45 lýsi í stað 30. |
| **Maður** (maður) | `madur` | Mögnuð | `ReviveRune` | Einu sinni í runi: í stað þess að deyja lifnarðu við með 4 líf og ókeypis Blossa. |
| **Lögur** (vatn) | `logur` | Algeng | `StatRune` | Dash cooldown 30% styttra. |
| **Ýr** (bogi) | `yr` | Sjaldgæf | `StatRune` | Sérárásir (RMB) kosta 30% minna lýsi og skot fljúga 25% hraðar. |
| **Ægishjálmur** (galdrastafur) | `aegishjalmur` | Mögnuð | `TerrorRune` | Eftir Blossa flýja óvinir innan 80 px í 3000 ms og Blossi cooldown er 2000 ms. |
| **Vegvísir** (galdrastafur) | `vegvisir` | Mögnuð | `WayfinderRune` | Kortið sýnir öll herbergi og tegund þeirra frá byrjun hæðar. |

---

# C. Efni

*Níu óvinir, þrír Bossar og kortagerðin sem býr til heiminn í hverju runi.*

## 11. Óvinir

Níu tegundir, þrjár í hverju biome, og tvær sérverur. Hver þeirra er einn klasi sem erfir frá `Enemy` og notar sömu state machine; munurinn á tegundum er hvaða stöður þær nota og með hvaða tölum.

| Óvinur | Klasi | Biome | Hlutverk | HP | Hraði | Damage | Threat | Silfur |
|---|---|---|---|---|---|---|---|---|
| **Draugur** | `Draugur` | 1 | Grunnóvinur | 24 | 48 px/s | 1 | 1 | 1–2 |
| **Tilberi** | `Tilberi` | 1 | Þjófur | 12 | 110 px/s | 0 | 1 | 2–3 |
| **Útilegumaður** | `Utilegumadur` | 1 | Skytta | 30 | 55 px/s | 1 | 2 | 2–3 |
| **Nykur** | `Nykur` | 2 | Áhlaup | 60 | 45 px/s | 2 | 3 | 4–6 |
| **Skoffín** | `Skoffin` | 2 | Augnaráð | 30 | 0 px/s | 1 | 2 | 2–4 |
| **Skotta** | `Skotta` | 2 | Kuldaský | 36 | 60 px/s | 0 | 3 | 3–5 |
| **Stúfur** | `Stufur` | 3 | Hópur | 10 | 120 px/s | 1 | 2 | 1–1 |
| **Hurðaskellir** | `Hurdaskellir` | 3 | Tankur | 110 | 38 px/s | 2 | 4 | 6–8 |
| **Ketkrókur** | `Ketkrokur` | 3 | Krókur | 50 | 50 px/s | 1 | 3 | 3–5 |

**Reglur sem gilda um alla óvini**

- **Telegraph á öllu.** Engin árás gerir damage nema Windup hafi sést fyrst, í minnst 250 ms. Rautt (#FF3B4E) á gólfinu þýðir alltaf „hér kemur damage“ og er aldrei notað í annað.
- **Í myrkri** eru þeir 25% hraðari og aðeins augun sjást.
- **Snerting meiðir ekki**, nema hjá Skuggabaldri. Aðeins hitbox árása gera damage.
- **Leiðarval:** bein lína að leikmanni ef sjónlína er til; annars næsta skref úr `FlowField`. Óvinir ýta hver öðrum í sundur á 60 px/s.
- **Dauði:** hverfur á 200 ms, sprite-ið springur í agnir, silfur fellur og lýsisdropi með 20% líkum.
- **Óvinir úr fyrra biome** fá ×1.4 HP fyrir hvert biome sem þeir eru komnir fram yfir sitt eigið.

**HP eftir biome**

| Óvinur | 1 | 2 | 3 |
|---|---|---|---|
| Draugur | 24 | 34 | – |
| Tilberi | 12 | 17 | – |
| Útilegumaður | 30 | – | 59 |
| Skoffín | – | 30 | 42 |
| Skotta | – | 36 | 50 |

**Elite.** Eitt Elite-herbergi er á hverri hæð með nafngreindum Elite: Móri (Draugur), Vatnanykur (Nykur), Leppalúði (Hurðaskellir). Elite hefur ×2.2 HP, er 25% stærri, með gyllta útlínu, og sleppir 15 silfri og hjarta.

```mermaid
stateDiagram-v2
    direction LR
    [*] --> Idle
    Idle --> Chase: sér leikmann
    Chase --> Windup: innan færis
    Windup --> Attack: viðvörun búin
    Attack --> Recover: árás búin
    Recover --> Chase: jafnar sig
    Chase --> Stunned: Blossi
    Windup --> Stunned: Blossi
    Recover --> Stunned: Blossi
    Stunned --> Chase: 1500 ms
    Chase --> Dead: HP = 0
    Recover --> Dead: HP = 0
    Stunned --> Dead: HP = 0
    Dead --> [*]
```

*Mynd 9: Sameiginleg state machine óvina. Hver tegund notar hluta af þessum stöðum og bætir við sínum eigin (sjá hvert spjald).*

### Biome 1: Hraunhellar

#### Draugur (`Draugur`)

**Hlutverk:** Grunnóvinur · **Sprite:** `draugur`, 16 × 16 px · **Biome:** 1

| HP | Hraði | Damage | Radíus | Threat | Silfur |
|---|---|---|---|---|---|
| 24 | 48 px/s | 1 | 6 px | 1 | 1–2 |

**Þjóðtrúin:** Uppvakningur sem þolir illa birtu.

**Reglan í leiknum:** Svífur beint að þér og slær. Í myrkri tekur hann aðeins hálft damage.

**Mótleikur:** Haltu honum inni í ljósinu, annars þarf tvöfalt fleiri högg.

**Stöður:** Idle → Chase → Windup → Attack → Recover

**Config:** `windup_ms = 350`, `hit_range = 18`, `recover_ms = 500`, `dark_damage_mult = 0.5`

#### Tilberi (`Tilberi`)

**Hlutverk:** Þjófur · **Sprite:** `tilberi`, 16 × 16 px · **Biome:** 1

| HP | Hraði | Damage | Radíus | Threat | Silfur |
|---|---|---|---|---|---|
| 12 | 110 px/s | 0 | 5 px | 1 | 2–3 |

**Þjóðtrúin:** Galdravera úr rifbeini og ull, send til að stela.

**Reglan í leiknum:** Skýst að þér, stelur 15 lýsi við snertingu og flýr í 6000 ms. Hverfur svo með lýsið.

**Mótleikur:** Dreptu hann á flóttanum: þá færðu 20 lýsi til baka.

**Stöður:** Idle → Chase → Steal → Flee → hverfur

**Config:** `steal_oil = 15`, `flee_ms = 6000`, `refund_oil = 20`, `flee_speed = 125`

#### Útilegumaður (`Utilegumadur`)

**Hlutverk:** Skytta · **Sprite:** `utilegumadur`, 16 × 16 px · **Biome:** 1

| HP | Hraði | Damage | Radíus | Threat | Silfur |
|---|---|---|---|---|---|
| 30 | 55 px/s | 1 | 6 px | 2 | 2–3 |

**Þjóðtrúin:** Sekur maður sem lifir á fjöllum og kastar grjóti að ferðalöngum.

**Reglan í leiknum:** Heldur 90–140 px fjarlægð, miðar í 600 ms (rauð brotalína) og kastar steini á 200 px/s.

**Mótleikur:** Stígðu til hliðar þegar línan verður heil, eða notaðu súlu sem skjól.

**Stöður:** Idle → Reposition → Windup → Attack → Recover

**Config:** `range_min = 90`, `range_max = 140`, `windup_ms = 600`, `lock_ms = 450`, `proj_speed = 200`, `proj_range = 260`, `cooldown_ms = 1800`, `flee_dist = 50`

### Biome 2: Íshellar

#### Nykur (`Nykur`)

**Hlutverk:** Áhlaup · **Sprite:** `nykur`, 24 × 24 px · **Biome:** 2

| HP | Hraði | Damage | Radíus | Threat | Silfur |
|---|---|---|---|---|---|
| 60 | 45 px/s | 2 | 9 px | 3 | 4–6 |

**Þjóðtrúin:** Grár hestur úr vötnum með öfuga hófa.

**Reglan í leiknum:** Krafsar í 600 ms og æðir svo beint á 280 px/s þar til hann rekst á vegg. Þá er hann vankaður í 1200 ms og tekur tvöfalt damage.

**Mótleikur:** Stattu við vegg og dash-aðu til hliðar á síðustu stundu.

**Stöður:** Idle → Chase → Windup → Charge → Stunned

**Config:** `windup_ms = 600`, `charge_speed = 280`, `stun_ms = 1200`, `stun_damage_mult = 2.0`, `trigger_dist = 150`

#### Skoffín (`Skoffin`)

**Hlutverk:** Augnaráð · **Sprite:** `skoffin`, 16 × 16 px · **Biome:** 2

| HP | Hraði | Damage | Radíus | Threat | Silfur |
|---|---|---|---|---|---|
| 30 | 0 px/s | 1 | 6 px | 2 | 2–4 |

**Þjóðtrúin:** Afkvæmi refs og kattar; augnaráðið drepur.

**Reglan í leiknum:** Situr kyrrt. Miðar í 900 ms (línan læsist eftir 600 ms) og skýtur augnaráði eftir línunni, allt að 220 px. Blossi blindar það í 4000 ms.

**Mótleikur:** Dash-aðu þvert á línuna eða blindaðu það með Blossa.

**Stöður:** Idle → Windup → Attack → Recover (Blinded)

**Config:** `windup_ms = 900`, `lock_ms = 600`, `beam_range = 220`, `beam_width = 6`, `cooldown_ms = 2200`, `sight = 240`

#### Skotta (`Skotta`)

**Hlutverk:** Kuldaský · **Sprite:** `skotta`, 16 × 16 px · **Biome:** 2

| HP | Hraði | Damage | Radíus | Threat | Silfur |
|---|---|---|---|---|---|
| 36 | 60 px/s | 0 | 6 px | 3 | 3–5 |

**Þjóðtrúin:** Ættardraugur með skotthúfu sem fylgir fólki og gerir því óleik.

**Reglan í leiknum:** Heldur 100–160 px fjarlægð og leggur Kuldaský (radíus 36 px, 4000 ms) þar sem þú stendur: skýið dregur 6 lýsi/s og hægir þig um 20%. Hverfur og birtist 140 px frá ef þú kemur innan 60 px.

**Mótleikur:** Farðu út úr skýinu strax og náðu henni rétt eftir að hún birtist aftur.

**Stöður:** Idle → Reposition → Windup → Cast → Recover (Blink)

**Config:** `range_min = 100`, `range_max = 160`, `windup_ms = 700`, `cloud_radius = 36`, `cloud_ms = 4000`, `cloud_drain = 6`, `cloud_slow = 0.2`, `cooldown_ms = 3500`, `blink_trigger = 60`, `blink_dist = 140`, `blink_cd_ms = 4000`

### Biome 3: Grýluhellir

#### Stúfur (`Stufur`)

**Hlutverk:** Hópur · **Sprite:** `stufur`, 16 × 16 px · **Biome:** 3

| HP | Hraði | Damage | Radíus | Threat | Silfur |
|---|---|---|---|---|---|
| 10 | 120 px/s | 1 | 4 px | 2 | 1–1 |

**Þjóðtrúin:** Minnsti jólasveinninn.

**Reglan í leiknum:** Kemur alltaf þrír saman (eitt kaup kostar 2 threat). Hlaupa í sikksakk og bíta eftir 250 ms viðvörun.

**Mótleikur:** Ein sveifla með Atgeir tekur þá alla ef þú lætur þá safnast saman.

**Stöður:** Idle → Chase → Windup → Attack → Recover

**Config:** `group = 3`, `windup_ms = 250`, `hit_range = 12`, `recover_ms = 400`, `zigzag_px = 20`, `zigzag_ms = 500`

#### Hurðaskellir (`Hurdaskellir`)

**Hlutverk:** Tankur · **Sprite:** `hurdaskellir`, 24 × 24 px · **Biome:** 3

| HP | Hraði | Damage | Radíus | Threat | Silfur |
|---|---|---|---|---|---|
| 110 | 38 px/s | 2 | 9 px | 4 | 6–8 |

**Þjóðtrúin:** Jólasveinninn sem skellir hurðum svo allt nötrar.

**Reglan í leiknum:** Lyftir höndunum í 800 ms og skellir: höggbylgja stækkar í 56 px á 300 ms. Skellurinn slekkur á eldstæðum innan 80 px. Varnarlaus í 1000 ms á eftir.

**Mótleikur:** Dash-aðu í gegnum bylgjuna og sláðu á meðan hann jafnar sig.

**Stöður:** Idle → Chase → Windup → Slam → Recover

**Config:** `windup_ms = 800`, `wave_radius = 56`, `wave_ms = 300`, `snuff_radius = 80`, `recover_ms = 1000`, `trigger_dist = 44`

#### Ketkrókur (`Ketkrokur`)

**Hlutverk:** Krókur · **Sprite:** `ketkrokur`, 16 × 16 px · **Biome:** 3

| HP | Hraði | Damage | Radíus | Threat | Silfur |
|---|---|---|---|---|---|
| 50 | 50 px/s | 1 | 6 px | 3 | 3–5 |

**Þjóðtrúin:** Jólasveinninn sem krækir sér í kjöt með löngum krók.

**Reglan í leiknum:** Miðar króknum í 700 ms (rauð lína, 150 px) og skýtur honum á 320 px/s. Ef hann hittir dregur hann þig að sér og þú ert fastur í 400 ms; svo slær hann.

**Mótleikur:** Dash gefur i-frames í gegnum krókinn. Stattu aldrei milli hans og Hurðaskellis.

**Stöður:** Idle → Chase → Windup → Hook → Pull → Attack → Recover

**Config:** `windup_ms = 700`, `hook_range = 150`, `hook_speed = 320`, `pull_speed = 260`, `root_ms = 400`, `swing_windup_ms = 300`, `cooldown_ms = 3000`

### Sérverur

#### Skuggabaldur (`Skuggabaldur`)

**Hlutverk:** Refsing myrkursins · **Sprite:** `skuggabaldur`, 16 × 16 px

| HP | Hraði | Damage | Radíus | Threat | Silfur |
|---|---|---|---|---|---|
| ∞ | 70 px/s | 2 | 6 px | – | – |

**Þjóðtrúin:** Afkvæmi kattar og tófu; vera úr myrkrinu.

**Reglan í leiknum:** Birtist 8000 ms eftir að lýsið klárast, 160 px frá þér, og eltir þig í gegnum veggi. Það er ekki hægt að drepa hann. Hverfur um leið og þú átt lýsi aftur.

**Config:** `spawn_dist = 160`, `hit_cooldown_ms = 1500`

#### Kertasníkir (`Kertasnikir`)

**Hlutverk:** Ljósþjófur Grýlu · **Sprite:** `kertasnikir`, 16 × 16 px

| HP | Hraði | Damage | Radíus | Threat | Silfur |
|---|---|---|---|---|---|
| 20 | 115 px/s | 0 | 5 px | – | – |

**Þjóðtrúin:** Jólasveinninn sem eltir kertin.

**Reglan í leiknum:** Kemur aðeins í bardaganum við Grýlu. Hleypur að næsta logandi eldstæði og slekkur á því eftir 2000 ms; ef ekkert logar stelur hann 15 lýsi eins og tilberi. Gefur 10 lýsi þegar hann deyr.

**Config:** `snuff_ms = 2000`, `steal_oil = 15`, `death_oil = 10`

**Dæmi um herbergi.** Hraunhellar (budget 8): 3 Draugar (3) + Tilberi (1) + 2 Útilegumenn (4). Íshellar (budget 12): Nykur (3) + Skotta (3) + 2 Skoffín (4) + 2 Draugar (2): Skoffínin halda þér á hreyfingu, skýið tekur af þér svæðið og Nykurinn refsar ef þú rennur á svellinu í beina línu. Grýluhellir (budget 16): Hurðaskellir (4) + 2 Ketkrókar (6) + 6 Stúfar (4) + Skoffín (2).

### Hvernig herbergi eru fyllt (`WaveDirector`)

1. Hvert bardagaherbergi fær **threat budget** eftir því hvar það er í röðinni á hæðinni (taflan til hægri).
2. Leikurinn „kaupir“ óvini úr pool biome eftir vægi þar til ekkert kemst lengur fyrir. Hámark per tegund í herbergi: Tilberi 2, Útilegumaður 3, Nykur 2, Skoffín 2, Skotta 2, Stúfur 6, Hurðaskellir 2, Ketkrókur 2.
3. Budget ≥ 10 skiptist í tvær **waves** (60% / 40%). Næsta wave kemur þegar ≤ 2 lifa eða 12 s eru liðnar.
4. Hver óvinur birtist á gólf-tile sem er minnst 96 px frá leikmanni, eftir 800 ms rauðan telegraph-hring.
5. Aldrei fleiri en 14 óvinir á lífi í einu.
6. Elite-herbergi: Elite hæðarinnar + óvinir fyrir aukabudget (4 / 6 / 8).

Mockup í 1280 × 720 af bardagaherbergi í Íshellum með svelli á gólfinu og snjókornum.

*Mynd 10: Íshellar: Nykur krafsar (heil rauð lína er áhlaupsstefnan), Skoffín miðar (brotalína), Skotta hefur lagt Kuldaský (rauði hringurinn) og draugur bíður í myrkrinu.*

| Biome | Budget herbergja 1–4 | Pool: tegund og vægi |
|---|---|---|
| 1 | 6 / 7 / 8 / 9 | Draugur 5 · Tilberi 2 · Útilegumaður 3 |
| 2 | 10 / 11 / 12 / 13 | Nykur 3 · Skoffín 3 · Skotta 2 · Draugur 2 · Tilberi 1 |
| 3 | 14 / 15 / 16 / 17 | Stúfur 3 · Hurðaskellir 2 · Ketkrókur 3 · Skoffín 1 · Skotta 1 · Útilegumaður 1 |

Með þessum tölum mætir leikmaður að meðaltali 28 + 28 + 40 = **95 óvinum** í fullu runi (hermt yfir 400 runs með sömu reglum).

## 12. Bossar

Hver hæð endar á Boss í eigin sal (26 × 16 tiles, einn skjár; myndavélin læsist). Allir Bossar erfa frá `Boss`: þrjú phases eftir HP-þröskuldum, vegið val á árásarmynstrum (aldrei sama tvisvar í röð) og ósæranleiki á meðan skipt er um phase. Hver Boss prófar það sem hæðin kenndi og á sér eina **kjarnareglu** sem kemur beint úr þjóðsögunni.

```mermaid
stateDiagram-v2
    direction LR
    [*] --> Intro
    Intro --> Idle: innkoma búin
    Idle --> Telegraph: velur pattern eftir vægi
    Telegraph --> Active: telegraph búið
    Active --> Recover: árás búin
    Recover --> Idle: hlé búið
    Idle --> Transition: HP undir þröskuldi
    Recover --> Transition: HP undir þröskuldi
    Transition --> Idle: ósæranlegur þar til búið
    Idle --> Death: HP = 0
    Recover --> Death: HP = 0
    Death --> [*]
```

*Mynd 11: Lota Boss. Recover er refsiglugginn: þá er Boss kyrr og opinn fyrir höggum.*

### Boss 1: Nátttröllið (`Natttroll`), Hraunhellar

| HP | Phase 2 | Phase 3 | Hitbox | Hraði | Innkoma | Transition | Áætlaður bardagi | Silfur |
|---|---|---|---|---|---|---|---|---|
| 900 | HP ≤ 540 (60%) | HP ≤ 225 (25%) | radíus 18 px | 40 px/s | 3200 ms | 1500 ms | 90 s | 40 |

**Í þjóðtrúnni:** Tröll sem verður að steini ef dagsbirtan nær því. Í sögunni um nátttröllið á glugganum tefur stúlkan það þar til birtir.

**Kjarnaregla:** Dagar uppi: þegar tröllið er vankað (eftir Áhlaup á vegg) og er innan ljóss frá Blossa eða logandi eldstæði tekur það tvöfalt damage og er vankað 1000 ms lengur.

**Útlit:** 48×48 px. Grár steinn með mosa á öxlum, gul augu, vígtennur og hnefar sem ná niður á gólf. Sprite: `natttroll`.

Mockup úr Boss-salnum, teiknað með pygame-ce.

*Mynd 12: Nátttröllið í Phase 1: Jarðhögg þar sem Sunna stendur og Grjótkast á tveimur blettum. Eldstæðið uppi til hægri logar: þangað á að draga Áhlaupið.*

**Salur:** Fjögur slökkt eldstæði, 4 tiles frá hverju horni. Ein lýsistunna birtist í miðjum sal á 30 s fresti ef engin er fyrir. **Innkoma (3200 ms):** 0–600 ms: hliðið skellur aftur. 600–2200 ms: salurinn nötrar (trauma 0.3) og grjót hrynur. 2200–3200 ms: nafnspjald. Fyrsta lína: „Dagur er í austri.“

| Pattern | id | Phase | Telegraph | Virk | Recover | Damage | Lýsing |
|---|---|---|---|---|---|---|---|
| **Jarðhögg** | `slam` | 1–3 | 700 | 150 | 900 | 2 | Rauður hringur (radíus 40 px) þar sem þú stendur. Phase 2: tvö í röð með 400 ms á milli. |
| **Grjótkast** | `boulders` | 1–3 | 800 | 400 | 700 | 1 | Þrír hnullungar lenda á merktum blettum (radíus 20 px), 60–120 px frá þér. Phase 3: sex. |
| **Áhlaup** | `charge` | 1–3 | 600 | 1200 | 1500 | 2 | Ör á gólfinu, svo hleypur það 240 px/s í beina línu að vegg. Recover er vank: þá virkar Dagar uppi. |
| **Öskur** | `roar` | 2–3 | 500 | 300 | 600 | 0 | Slekkur á öllum eldstæðum og ýtir þér 40 px frá. |

Sömu tímar og í dálkunum Telegraph, Virk og Recover í töflunni hér að ofan.

*Mynd 13: Tímalína patterns hjá Nátttröllinu í ms (fyrsta phase sem hvert pattern kemur fyrir í).*

| Phase | Vægi patterns | Hlé | Hvað breytist |
|---|---|---|---|
| 1 | Jarðhögg 4 · Grjótkast 3 · Áhlaup 3 | 800 ms | Grunnhegðun. |
| 2 | Jarðhögg 4 · Grjótkast 3 · Áhlaup 3 · Öskur 1 | 800 ms | Jarðhögg kemur tvisvar í röð. Öskur bætist við. |
| 3 | Jarðhögg 4 · Grjótkast 4 · Áhlaup 4 · Öskur 1 | 400 ms | Hraði +25%. Grjótkast með sex hnullunga. Hlé milli árása 400 ms í stað 800. |

### Boss 2: Jólakötturinn (`Jolakottur`), Íshellar

| HP | Phase 2 | Phase 3 | Hitbox | Hraði | Innkoma | Transition | Áætlaður bardagi | Silfur |
|---|---|---|---|---|---|---|---|---|
| 1250 | HP ≤ 750 (60%) | HP ≤ 312 (25%) | radíus 14 px | 120 px/s | 3600 ms | 1500 ms | 113 s | 60 |

**Í þjóðtrúnni:** Köttur Grýlu sem tekur þá sem fá enga nýja flík fyrir jólin.

**Kjarnaregla:** Ósýnilegur utan ljóss: aðeins gulu augun sjást. Logandi eldstæði taka frá honum felustaðina og innan ljóss er Recover 400 ms lengra.

**Útlit:** 48×48 px. Kolsvartur feldur, gul augu með svörtum rákum, bleikt trýni, vígtennur og hvítar klær. Sprite: `jolakottur`.

Mockup úr Boss-salnum, teiknað með pygame-ce.

*Mynd 14: Jólakötturinn: aðeins gulu augun sjást utan ljóssins. Brotalínan er Stökk á leiðinni; eitt eldstæði logar niðri til vinstri.*

**Salur:** Fjögur slökkt eldstæði og svell á þriðjungi gólfsins. Salurinn er dimmur: ambient er helmingað. **Innkoma (3600 ms):** 0–800 ms: hliðið skellur aftur og ljósið dofnar. 800–2600 ms: tvö gul augu opnast í myrkrinu og færast í hring. 2600–3600 ms: nafnspjald. Fyrsta lína: „Þú ert ekki í nýrri flík.“

| Pattern | id | Phase | Telegraph | Virk | Recover | Damage | Lýsing |
|---|---|---|---|---|---|---|---|
| **Stökk** | `pounce` | 1–3 | 500 | 350 | 1000 | 2 | Augun verða rauð, svo stekkur hann 160 px í beina línu. Phase 2: þrjú stökk með 400 ms á milli, Recover 1600 ms. Phase 3: fjögur. |
| **Klór** | `claw` | 1–3 | 400 | 200 | 700 | 1 | Þrír bogar (60° hver) fram fyrir hann, drægni 44 px. |
| **Íshvæs** | `hiss` | 2–3 | 700 | 1200 | 800 | 1 | Keila (50°, 120 px) sem hægir þig um 40% í 2000 ms og tvöfaldar bruna lampans á meðan. |
| **Skuggastökk** | `snuff` | 3 | 600 | 300 | 900 | 0 | Hverfur, birtist við logandi eldstæði og slekkur á því. Mest einu sinni á 12 s. |

Sömu tímar og í dálkunum Telegraph, Virk og Recover í töflunni hér að ofan.

*Mynd 15: Tímalína patterns hjá Jólakettinum í ms (fyrsta phase sem hvert pattern kemur fyrir í).*

| Phase | Vægi patterns | Hlé | Hvað breytist |
|---|---|---|---|
| 1 | Stökk 5 · Klór 3 | 900 ms | Gengur í hring 110–140 px frá þér og stekkur. |
| 2 | Stökk 5 · Klór 3 · Íshvæs 2 | 700 ms | Stökk í þriggja stökka keðju. Íshvæs bætist við. |
| 3 | Stökk 5 · Klór 3 · Íshvæs 2 · Skuggastökk 2 | 500 ms | Fjögurra stökka keðja. Skuggastökk slekkur á eldstæðum. |

### Boss 3: Grýla (`Gryla`), Grýluhellir

| HP | Phase 2 | Phase 3 | Hitbox | Hraði | Innkoma | Transition | Áætlaður bardagi | Silfur |
|---|---|---|---|---|---|---|---|---|
| 1750 | HP ≤ 1155 (66%) | HP ≤ 577 (33%) | radíus 18 px | 45 px/s | 4500 ms | 2000 ms | 138 s | 80 |

**Í þjóðtrúnni:** Tröllkona í fjöllunum, móðir jólasveinanna, sem ber óþekk börn heim í poka.

**Kjarnaregla:** Myrkrið: í Phase 3 slekkur hún á öllum eldstæðum, helmingar ljósradíus þinn og tekur ekkert damage fyrr en öll fjögur loga. Þá er hún vönkuð í 6000 ms og tekur tvöfalt damage.

**Útlit:** 48×48 px. Grágræn húð, hvít horn, grátt flókið hár, rauður kjóll með bættri svuntu, sleif í annarri hendi og pokinn með sólinni á öxlinni. Sprite: `gryla`.

Mockup úr Boss-salnum, teiknað með pygame-ce.

*Mynd 16: Grýla í Phase 3: tvö eldstæði af fjórum loga, Pokasveifla er á leiðinni og Kertasníkir hleypur að næsta loga. Ljósradíus Sunnu er helmingaður.*

**Salur:** Fjögur slökkt eldstæði. Lýsistunna birtist í miðjum sal á 20 s fresti ef engin er fyrir, svo Phase 3 getur aldrei læst þig úti. **Innkoma (4500 ms):** 0–800 ms: hliðið skellur aftur. 800–2800 ms: Grýla rís upp frá pottinum, pokinn glóir að innan. 2800–3500 ms: hún blæs á eldstæðin. 3500–4500 ms: nafnspjald. Fyrsta lína: „Ég finn mannaþef í helli mínum.“

| Pattern | id | Phase | Telegraph | Virk | Recover | Damage | Lýsing |
|---|---|---|---|---|---|---|---|
| **Pokasveifla** | `sack` | 1–3 | 600 | 200 | 800 | 2 | Rauður 140° bogi fram fyrir hana, drægni 52 px. |
| **Sleifakast** | `ladles` | 1–3 | 500 | 300 | 600 | 1 | Þrjár sleifar í 40° blævæng á 140 px/s. Phase 2 og 3: fimm sleifar í 80°. |
| **Stapp** | `stomp` | 2–3 | 700 | 1300 | 700 | 1 | Höggbylgja í hring sem stækkar um 90 px/s upp í 120 px. Dash-aðu í gegnum hana. |
| **Kallar á syni sína** | `summon` | 2–3 | 800 | 200 | 500 | 0 | Tveir Kertasníkir koma úr dyrunum. Mest fjórir í einu, mest einu sinni á 10 s. |
| **Myrkrið** | `darkness` | 3 | 1000 | 0 | 0 | 0 | Sjá kjarnareglu. Á 14 s fresti blæs hún á eitt logandi eldstæði. Eftir vankið byrjar lotan aftur. |

Sömu tímar og í dálkunum Telegraph, Virk og Recover í töflunni hér að ofan.

*Mynd 17: Tímalína patterns hjá Grýlu í ms (fyrsta phase sem hvert pattern kemur fyrir í).*

| Phase | Vægi patterns | Hlé | Hvað breytist |
|---|---|---|---|
| 1 | Pokasveifla 4 · Sleifakast 3 | 900 ms | Pokasveifla og Sleifakast. |
| 2 | Pokasveifla 4 · Sleifakast 3 · Stapp 2 · Kallar á syni sína 2 | 700 ms | Fimm sleifar. Stapp og Kertasníkir bætast við. |
| 3 | Pokasveifla 4 · Sleifakast 3 · Stapp 3 · Kallar á syni sína 2 | 600 ms | Myrkrið: ósæranleg þar til öll fjögur eldstæðin loga. |

**Sameiginlegar reglur Bossa.** Boss er ósæranlegur í innkomu og transition. Innkomu má sleppa með Bili ef Bossinn hefur sést áður (`intros_seen` í save.json). Blossi vankar ekki Bossa. Þegar Boss deyr: slow motion ×0.3 í 1200 ms, silfur fellur, rúnaval opnast (ekki eftir Grýlu) og stiginn birtist í miðjum sal.

## 13. Biomes og kortagerð

Litir og óvinir hvers biome eru í töflunni hér að neðan.

*Mynd 18: Biomes þrjú: gólf, veggir, óvinir hvers biome og Boss þess í litum sínum.*

| Biome | Gólf / gólf 2 | Veggur / brún | Ambient (RGB) | Sérregla | Particles | Stemning |
|---|---|---|---|---|---|---|
| **1 · Hraunhellar** | #544C63 #4B4459 | #75698A #3A3348 | 74, 66, 98 | Glóandi sprungur: lýsa 20 px og gera 1 damage ef þú stendur á þeim lengur en 600 ms. | Neistar sem svífa upp, 12 px/s | Fjólugrátt stuðlaberg og appelsínugul glóð. Hlýjasta og bjartasta hæðin: hér lærirðu á lampann. |
| **2 · Íshellar** | #4F7EA6 #46739A | #8FC3DC #2F5878 | 58, 78, 106 | Svell: á ljósbláum tiles er hröðun leikmanns 10% af venjulegri, svo hann rennur. Nykur rennur ekki. | Snjókorn sem falla á ská, 20 px/s | Blár ís og kaldur glampi. Hér stjórnar þú ekki lengur hverju skrefi. |
| **3 · Grýluhellir** | #4D5A52 #455148 | #6F7F72 #323C35 | 58, 72, 62 | Ekkert eldstæði logar þegar þú kemur, ekki heldur í byrjunarherberginu. Bein á gólfinu eru bara skraut. | Reykur sem stígur upp frá eldstæðum, 8 px/s | Grængrár mosi, bein og pottar. Dimmasta hæðin: hér kostar hvert ljós. |

### Hæðin

Hver hæð er **80 × 48 tiles** (1280 × 768 px) með **10 herbergjum** og göngum á milli. Skjárinn sýnir 40 × 22.5 tiles og myndavélin fylgir Sunnu. Aðeins það sem ljósið hefur snert sést á kortinu.

| Tegund | Heiti | Fjöldi | Hvað gerist þar |
|---|---|---|---|
| `start` | Byrjun | 1 | Kveikt eldstæði. Enginn óvinur. |
| `combat` | Bardagi | 4 | Hurðir læsast þegar þú gengur inn. Hreinsað herbergi brýtur eitt innsigli. |
| `elite` | Elite | 1 | Valfrjálst. Nafngreindur Elite og fylgdarlið; gefur hjarta og silfur. |
| `chest` | Kista | 1 | Valfrjálst. Kista með silfri og lýsi. |
| `rune` | Rúnasteinn | 1 | Valfrjálst. Tvær rúnir í boði, þú velur eina. |
| `merchant` | Huldukonan | 1 | Valfrjálst. Selur lýsi, hjarta og rún fyrir silfur. |
| `boss` | Boss-salur | 1 | Hliðið opnast þegar öll fjögur innsiglin eru brotin. |

**Innsigli.** Hliðið að Boss-salnum er læst með fjórum innsiglum. Hvert hreinsað bardagaherbergi brýtur eitt. Elite-herbergið, kistan, rúnasteinninn og Huldukonan eru valfrjáls: þau kosta tíma og lýsi en gefa hjarta, silfur og rúnir.

**Reikniritið** (`FloorGenerator.generate(seed)`)

1. Skipta hæðinni í 10 reiti: Boss-reitur 32 × 24, hliðarreitur 32 × 24 í tvennt og afgangurinn (48 × 48) í sjö með BSP. Alltaf er stærsti reiturinn klofinn þvert á lengri hlið; enginn reitur minni en 15 × 12.
2. Eitt herbergi í hvern reit, 11–20 × 8–13 tiles, með minnst 1 tile að brún reits. Boss-salur er alltaf 26 × 16. Öllu er speglað lárétt og lóðrétt af handahófi.
3. Tengja aðliggjandi reiti (sameiginleg brún ≥ 6 tiles) með spanning tree í handahófsröð, plús 1–2 aukatengingar svo hringleiðir verði til. Boss-salur fær nákvæmlega eina tengingu.
4. Grafa L-laga gang, 2 tiles á breidd, milli miðja herbergja.
5. Þar sem gangur mætir herbergisvegg verða til dyr. Hverjar dyr verða að vera nákvæmlega 2 tiles; annars er byrjað aftur.
6. Tegundir: byrjun er það herbergi sem er fjærst Boss-sal í grafi; Elite, kista, rúnasteinn og Huldukonan fara í botnlanga (fjærstu fyrst); rest er bardagi.
7. Prófun: byrjun ≥ 3 herbergi frá Boss, nákvæmlega 4 bardagaherbergi og allt gólf tengt (flood fill). Annars `seed + 1`, mest 200 tilraunir; eftir það er `fallback_seed` notað.
8. Skraut: 1–4 súlur (2 × 2) í bardagaherbergjum, eldstæði í hornum, 3–4 tunnur á hæð, sprungur eða svell eftir biome.

Kort af hæð: 10 herbergi tengd með 2 tiles breiðum göngum, Boss-salur 26 × 16 tiles öðrum megin. Tegundir herbergja eru í töflunni hér að neðan.

*Mynd 19: Alvöru úttak úr frumgerð kortagerðarinnar (`procgen.py`), seed 20261221, biome 1. Rammalitur sýnir tegund herbergis.*

```mermaid
flowchart TD
    S["seed = mix_seed(run_seed, biome) + tilraun"] --> A["1. Skipta 80 × 48 í 10 reiti:<br/>Boss-reitur 32 × 24, hliðarreitur í 2, afgangur í 7"]
    A --> B["2. Eitt herbergi í hvern reit;<br/>Boss-salur 26 × 16; spegla af handahófi"]
    B --> C["3. Tengja aðliggjandi reiti:<br/>spanning tree + 1–2 aukatengingar"]
    C --> D["4. Grafa L-laga ganga, 2 tiles á breidd"]
    D --> E{"5. Hverjar dyr 2 tiles?<br/>Boss-salur með eitt hlið?"}
    E -- nei --> S
    E -- já --> F["6. Tegundir: byrjun fjærst Boss,<br/>sérherbergi í botnlanga"]
    F --> G{"7. Byrjun ≥ 3 herbergi frá Boss?<br/>4 bardagaherbergi? Allt gólf tengt?"}
    G -- "nei (mest 200 tilraunir)" --> S
    G -- já --> H["8. Súlur, eldstæði, tunnur,<br/>sprungur eða svell"]
```

*Mynd 20: Kortagerðin í átta skrefum. Skref 5 og 7 hafna hæðinni og byrja aftur með næsta seed.*

**Mælt á frumgerðinni.** Reikniritið hér að ofan er til sem keyranlegur Python-kóði og var keyrt á 6000 hæðum: meðalfjöldi tilrauna 13.3, engin hæð þurfti varaleiðina, gólf-tiles að meðaltali 1725. Að búa til hæð tekur um 7 ms. Ganga eftir aðalleið (byrjun → fjögur bardagaherbergi → hlið) er að meðaltali 164 tiles og fullur hringur um öll herbergi 268 tiles.

**Seed.** `floor_seed = (run_seed × 1000003 + biome × 10007) mod 2³²`. Kortagerðin notar eigið `random.Random(floor_seed)`; bardagi og loot nota annað. Aldrei má nota alþjóðlega `random` né `hash()`. Seed runsins sést í pásu og á lokaskjá.

**Sjónlína og leiðarval.** `Fov` reiknar hvaða tiles sjást frá tile Sunnu með recursive shadowcasting (radíus 12 tiles, 0.24 ms). `FlowField` er BFS-fjarlægð frá tile Sunnu yfir alla hæðina (1.1 ms) og er endurreiknað þegar leikmaður fer á nýtt tile. Óvinur með sjónlínu fer beint; annars á þann nágranna sem hefur lægsta gildið. Stórir óvinir (24 × 24) nota sama svið, því gangar eru 2 tiles og dyr 2 tiles.

### Tímaáætlun runs

Sömu tölur og í töflunni hér að neðan.

*Mynd 21: Áætluð lengd hverrar hæðar. Aðalleiðin er það sem þarf til að klára; grái hlutinn er valfrjáls.*

| Biome | Bardagi (4 herbergi) | Ganga (aðalleið / allt) | Boss með innkomu | Elite | Sérherbergi | Aðalleið | Allt hreinsað |
|---|---|---|---|---|---|---|---|
| 1 · Hraunhellar | 4 × 26 s | 44 s / 71 s | 93 s | 32 s | 20 s | 4:13 | 5:33 |
| 2 · Íshellar | 4 × 34 s | 44 s / 71 s | 117 s | 42 s | 20 s | 5:08 | 6:38 |
| 3 · Grýluhellir | 4 × 42 s | 44 s / 71 s | 142 s | 52 s | 20 s | 6:06 | 7:46 |
| **Samtals** |  |  |  |  |  | **15:28** | **19:57** |

Ganga er mæld vegalengd × 16 px ÷ 90 px/s × 1.5 (leikmaður þekkir ekki kortið). Eftir hvern Boss fara 12 s í rúnaval og stiga. Þetta er útreikningur úr tölum skjalsins, ekki prufuspilun; M9 ber hann saman við raunveruleg runs.

---

# D. Upplifun

*Hvernig leikurinn lítur út, hljómar og finnst í höndunum.*

## 14. UI/HUD

**Meginreglur.** (1) Ljósið er aðalmælirinn: Sunna sér stöðu lampans á hringnum í kringum sig; HUD er lítið og úti í hornum. (2) Allt UI er teiknað í 1280 × 720 ofan á skalaða heiminn, svo texti er skarpur þótt heimurinn sé pixel art. (3) Texti notar `pygame.font.Font(None, stærð)`, sjálfgefna letrið sem fylgir pygame-ce og hefur alla íslenska stafi (staðfest á 2.5.8). Stærðir í notkun: 16, 18, 22, 24, 28, 36, 44, 72, 120. (4) Allar valmyndir virka með lyklaborði og mús; fókus fær ramma í #FFD166. (5) Rautt (#FF3B4E) þýðir alltaf hætta: telegraphs og lágt lýsi, ekkert annað.

HUD: hjörtu, lýsismælir og silfur uppi til vinstri; minimap uppi til hægri; vopn, sérárás, Blossi og Dash niðri til vinstri; rúnir og innsigli niðri til hægri.

*Mynd 22: HUD í 1280 × 720. Númerin vísa í töfluna. Einingar 12–14 sjást aðeins þegar við á; Boss-stikan sést á myndinni af Grýlu í kafla 12.*

| # | Eining | x, y | Stærð | Lýsing |
|---|---|---|---|---|
| 1 | `hearts` | 24, 14 | 42 × 48 hvert | Hjörtu: hvert er 2 líf; hálft hjarta er teiknað hálft. Tóm hjörtu grá. Mest 5. |
| 2 | `oil_bar` | 32, 66 | 244 × 22 | Lýsismælir, fylling #FFD166. Undir 20: #FF3B4E og blikkar 3 Hz. Tala til hægri (stærð 24). |
| 3 | `silver` | 20, 84 | 48 × 48 + tala | Silfur í þessu runi. |
| 4 | `minimap` | 1032, 32 | 216 × 132 | 3 px á tile. Aðeins herbergi sem hafa sést; núverandi herbergi fyllt. Litur eftir tegund. |
| 5 | `floor_label` | 1248, 172 | hægrijafnað | „1. hæð · Hraunhellar“ og run-tími mm:ss, stærð 22. |
| 6 | `slot_lmb` | 32, 628 | 60 × 60 | Grunnárás: vopnatákn; dökknar meðan cooldown líður. |
| 7 | `slot_rmb` | 100, 628 | 60 × 60 | Sérárás og lýsiskostnaður í horni; rautt ef lýsi dugar ekki. |
| 8 | `slot_flare` | 168, 628 | 60 × 60 | Blossi: cooldown fyllist réttsælis. |
| 9 | `slot_dash` | 236, 628 | 60 × 60 | Dash: cooldown fyllist réttsælis. |
| 10 | `runes` | 1248, 648 | 34 × 40 hver, hægrijafnað | Rúnir runsins í þeirri röð sem þær fengust, mest 8 sýndar. |
| 11 | `seals` | 1248, 620 | hægrijafnað | „Innsigli n / 4“, stærð 22. Hverfur þegar hliðið opnast. |
| 12 | `boss_bar` | 400, 664 | 480 × 18 | Aðeins í Boss-sal: nafn (stærð 28) yfir stikunni og strik við phase-þröskulda. |
| 13 | `banner` | 640, 96 | miðjað | Stuttur texti í 1200 ms (stærð 44): „Innsigli brotið.“, „Dagaði uppi.“ |
| 14 | `prompt` | 640, 570 | miðjað | [E]-ábending þegar hlutur er innan 22 px, stærð 24. |

HUD er `HUD`-klasinn og hlustar á `EventBus` (`oil_changed`, `player_hit`, `rune_taken`, `room_cleared`); hann spyr aldrei leikinn um stöðu í hverjum ramma. Hann hristist ekki með screen shake.

### Skjáir

### Skjár: Aðalvalmynd (`MainMenuState`)

Bakgrunnur: fjallið, norðurljós og hellisop, teiknað með kóða. Sagan birtist ein lína í einu (2000 ms hver).

| # | Eining | x, y | Stærð | Innihald |
|---|---|---|---|---|
| 1 | `title` | 640, 150 | texti, stærð 120, miðjað | SÓLHVÖRF |
| 2 | `story` | 640, 250 | texti, stærð 24, miðjað | Á lengstu nótt ársins kom sólin ekki upp. |
| 3 | `btn_play` | 480, 330 | 320 × 52 | Byrja (í fókus) |
| 4 | `btn_ach` | 480, 394 | 320 × 52 | Achievements |
| 5 | `btn_stats` | 480, 458 | 320 × 52 | Tölfræði |
| 6 | `btn_settings` | 480, 522 | 320 × 52 | Stillingar |
| 7 | `btn_quit` | 480, 586 | 320 × 52 | Hætta |
| 8 | `silver` | 1248, 680 | texti, stærð 22, hægrijafnað | Silfur: 412 |
| 9 | `version` | 32, 680 | texti, stærð 16 | v1.0 |

*Mynd 23: Wireframe af skjánum Aðalvalmynd. Hnit eru í 1280 × 720; (x, y) er efra vinstra horn ramma en akkerispunktur texta.*

### Skjár: Rúnaval (`RuneChoiceState`)

Overlay yfir RunState (dimma alpha 170). Spjöldin renna upp með 80 ms millibili. 1/2/3 eða A/D + Enter.

| # | Eining | x, y | Stærð | Innihald |
|---|---|---|---|---|
| 1 | `title` | 640, 110 | texti, stærð 44, miðjað | VELDU RÚN |
| 2 | `card_1` | 170, 180 | 300 × 380 | Sól |
| 3 | `card_2` | 490, 180 | 300 × 380 | Týr (í fókus) |
| 4 | `card_3` | 810, 180 | 300 × 380 | Íss |
| 5 | `glyph` | 590, 215 | 100 × 140 | rún, 20 px á einingu |
| 6 | `name` | 640, 385 | texti, stærð 22, miðjað | nafn + merking, stærð 28 |
| 7 | `effect` | 640, 430 | texti, stærð 18, miðjað | áhrif, stærð 18, brotin í 260 px |
| 8 | `rarity` | 640, 530 | texti, stærð 16, miðjað | rarity í lit, stærð 16 |
| 9 | `hint` | 640, 610 | texti, stærð 18, miðjað | [1] [2] [3] velja |

*Mynd 24: Wireframe af skjánum Rúnaval. Hnit eru í 1280 × 720; (x, y) er efra vinstra horn ramma en akkerispunktur texta.*

### Skjár: Amma prjónar (`HubState (spjald)`)

Opnast með E við Ömmu í baðstofunni. W/S velur línu, Enter kaupir. Kaup vistast strax.

| # | Eining | x, y | Stærð | Innihald |
|---|---|---|---|---|
| 1 | `title` | 640, 76 | texti, stærð 44, miðjað | AMMA PRJÓNAR |
| 2 | `silver` | 640, 118 | texti, stærð 24, miðjað | Silfur: 412 |
| 3 | `list` | 240, 150 | 800 × 414 | 6 línur, 69 px hver |
| 4 | `row` | 252, 162 | 776 × 60 | nafn · áhrif · level-punktar (í fókus) |
| 5 | `btn_buy` | 880, 172 | 140 × 40 | 90 |
| 6 | `amma` | 120, 300 | 96 × 96 | Amma ×6 |
| 7 | `hint` | 640, 612 | texti, stærð 18, miðjað | [W/S] velja · [Enter] kaupa · [Esc] loka |

*Mynd 25: Wireframe af skjánum Amma prjónar. Hnit eru í 1280 × 720; (x, y) er efra vinstra horn ramma en akkerispunktur texta.*

### Skjár: Pása og kort (`PauseState`)

Leikurinn frýs (líka lampinn). Dimma alpha 170 yfir run-myndinni.

| # | Eining | x, y | Stærð | Innihald |
|---|---|---|---|---|
| 1 | `panel_runes` | 60, 140 | 340 × 440 | Rúnir: glyph, nafn, áhrif |
| 2 | `panel_menu` | 440, 140 | 400 × 440 |  |
| 3 | `title` | 640, 200 | texti, stærð 44, miðjað | PÁSA |
| 4 | `btn_resume` | 480, 250 | 320 × 52 | Halda áfram (í fókus) |
| 5 | `btn_settings` | 480, 314 | 320 × 52 | Stillingar |
| 6 | `btn_abandon` | 480, 378 | 320 × 52 | Hætta í runi |
| 7 | `btn_menu` | 480, 442 | 320 × 52 | Aðalvalmynd |
| 8 | `panel_map` | 880, 140 | 340 × 440 | Stórt kort: 4 px á tile |
| 9 | `run_info` | 640, 548 | texti, stærð 16, miðjað | 2. hæð · 08:27 · seed 20261221 |

*Mynd 26: Wireframe af skjánum Pása og kort. Hnit eru í 1280 × 720; (x, y) er efra vinstra horn ramma en akkerispunktur texta.*

### Skjár: Game over og sigur (`GameOverState / VictoryState`)

Sami rammi fyrir báða skjái. Game over: skjárinn dofnar í svart á 1500 ms. Sigur: sólin rís yfir fjallið og liturinn fer úr #0B0C12 í #FFD166.

| # | Eining | x, y | Stærð | Innihald |
|---|---|---|---|---|
| 1 | `title` | 640, 150 | texti, stærð 72, miðjað | LJÓSIÐ SLOKKNAÐI |
| 2 | `cause` | 640, 214 | texti, stærð 22, miðjað | Í Íshellum · Jólakötturinn |
| 3 | `stats` | 340, 250 | 600 × 250 | Tími · Hæð · Kills · Damage · Rúnir |
| 4 | `silver` | 640, 540 | texti, stærð 36, miðjað | +131 silfur lagt inn |
| 5 | `ach` | 640, 580 | texti, stærð 18, miðjað | Ný achievements |
| 6 | `btn_hub` | 400, 620 | 220 × 52 | Í baðstofuna (í fókus) |
| 7 | `btn_menu` | 660, 620 | 220 × 52 | Aðalvalmynd |

*Mynd 27: Wireframe af skjánum Game over og sigur. Hnit eru í 1280 × 720; (x, y) er efra vinstra horn ramma en akkerispunktur texta.*

**Aðrir skjáir** nota sama listaramma og Amma (titill í y = 76, listi í 240, 150, 800 × 414, ábending í y = 612):

| Skjár | Klasi | Innihald listans | Stýring |
|---|---|---|---|
| Huldukonan | `MerchantState` | 3 línur, 138 px hver: Lýsisflaska (20), Hjarta (30), Rún (60, sýnd með tákni og áhrifum). Lína sem þú hefur ekki efni á er grá. | W/S, Enter, Esc |
| Vopnakistan | `HubState` (spjald) | 4 línur, 103 px hver: tákn ×4, nafn, leikstíll, verð eða „Valið“. Læst vopn sýnir skilyrðið. | W/S, Enter, Esc |
| Stillingar | `SettingsState` | 9 línur, 46 px hver: þrír sleðar (Heild, Hljóðbrellur, Tónlist), rofar (Hljóð af, Fullscreen, VSync, Damage numbers, FPS), sleði fyrir screen shake 0–100%. | W/S, A/D, Esc |
| Achievements | `AchievementsState` | 4 × 4 net af spjöldum (190 × 96): nafn, skilyrði, dagsetning. Læst spjöld eru grá; opin fá ramma í #5FBF7A. Teljari „n / 16“. | Esc |
| Tölfræði | `StatsState` | Vinstri helmingur: 20 heildartölur. Hægri: síðustu 20 runs (dagsetning, vopn, úrslit, hæð, tími, silfur). | W/S skrunar, Esc |
| Hleðsla | `BootState` | Titill og stika (480 × 12) sem fyllist meðan sprites og hljóð eru búin til. | – |

**Toast.** Achievement birtist efst fyrir miðju (440, 20, 400 × 56) í 3000 ms með hljóðinu `rune`. **Fade** milli skjáa: 250 ms í svart og til baka. **Ábendingar** í fyrsta runi (einu sinni hver, `hints_seen`): „WASD: hreyfa“, „LMB: árás“, „Bil: Dash“, „E: taka lýsi“, „E: kveikja (10 lýsi)“, „Q: Blossi (25 lýsi)“.

## 15. Art direction

Pixel-art verur í dimmum heimi sem ljósið mótar. Allt er teiknað með kóða: sprites úr textagridum, tiles með `fill`, ljós með lightmap.

- **Ein paletta.** 30 litir, hver með einn bókstaf. Sprites nota aðeins þessa liti, svo verurnar passa saman.
- **Útlína á öllu.** Hvert sprite fær 1 px útlínu í #0B0C12 sjálfkrafa, svo það sést bæði á ljósu og dökku gólfi.
- **Augun lifa í myrkrinu.** Augnapixlar (`*`) eru teiknaðir í emissive-laginu eftir lightmap. Þess vegna sérðu augu veru sem er utan ljóss.
- **Ljósið er hlýtt, heimurinn kaldur.** Lampinn er #FFC47C; ambient hvers biome er kalt og dimmt. Gólflitirnir eru ljósari en ætla mætti því lightmap dekkir allt sem er ekki í fullri birtu.
- **Rautt er hætta.** #FF3B4E er aðeins í telegraphs, lágu lýsi og augum hættulegustu veranna.

Yfirlitsmynd yfir öll 31 sprites. Gögnin sjálf eru í listanum „Sprite-gögn“ aftast í kaflanum.

*Mynd 28: Allar verur og hlutir leiksins, teiknuð úr sprite-gridunum aftast í þessum kafla. Venjulegar verur eru 16 × 16 px, stórar 24 × 24 og Bossar 48 × 48.*

**Sprite-snið.** Hvert sprite er listi af strengjum í `sprites.py`: einn stafur er einn pixill, `.` er gegnsætt og `*` er augnapixill (liturinn er `eye` sprite-sins). `AssetFactory` býr til úr hverju gridi, einu sinni í `BootState`:

1. **Grunnmynd** með 1 px útlínu á alla gegnsæja pixla sem snerta lit (4 áttir).
2. **Spegilmynd** (`pygame.transform.flip`) fyrir hina áttina.
3. **Hvíta útgáfu** fyrir hit flash (60 ms).
4. **Augnalag**: aðeins `*`-pixlarnir, fyrir emissive-lagið.
5. **Elite-útgáfu**: skalað ×1.25 með útlínu í #FFD166.

Grid sem er merkt *samhverft* geymir aðeins vinstri helming hverrar línu; hægri helmingurinn er spegilmynd. Listinn aftast í kaflanum sýnir öll grid í fullri breidd.

**Hreyfing án aukaramma.** Hvert sprite hefur einn ramma. Líf fæst með kóða:

| Staða | Hvernig |
|---|---|
| Kyrr | Færist 1 px upp og niður á 400 ms fresti. |
| Ganga | 1 px hopp á 150 ms fresti; speglað eftir hreyfiátt. |
| Windup | Útlínan blikkar hvít 8 sinnum á sekúndu. |
| Högg | Hvíta útgáfan í 60 ms. |
| Stunned | Þrjár 2 px stjörnur snúast yfir höfðinu. |
| Dash | Þrjár eftirmyndir, alpha 120 → 0 á 220 ms. |
| Dauði | Sprite-ið leysist upp í agnir í sínum eigin litum á 200 ms. |

```python
# sprites.py (brot)
SPRITES = {
  "sunna": dict(eye="#FFFFFF", grid=[
    "................",
    "....rrwwrr......",
    "...rrrrrrrr.....",
    "...wwwwwwww.....",
    "..thhhhhhhht....",
    "..thkhhhhkht....",
    "..thhhhhhhht....",
    "..tthhHHhhtt....",
    "...bbbbbbbb..n..",
    "..bbwbwwbwbboyo.",
    "..bbbbbbbbbhyYy.",
    "..hbbbbbbbb.oyo.",
    "...bbbbbbbb..n..",
    "...xxx..xxx.....",
    "...NNN..NNN.....",
    "................",
  ]),
}
```

### Paletta

| Stafur | Litur | Notkun |
|---|---|---|
| `k` | #0B0C12 | Nótt (útlína) |
| `K` | #1B1E2B | Dökkblár feldur |
| `x` | #2A2E3F | Skífugrár |
| `G` | #555A6E | Dökkgrár |
| `g` | #8B90A3 | Grár steinn |
| `s` | #B9BED0 | Ljósgrár |
| `w` | #F4EFE2 | Beinhvítur |
| `W` | #FFFFFF | Hvítur |
| `N` | #4A2F1D | Dökkbrúnn |
| `n` | #7A4E2D | Brúnn viður |
| `T` | #9A7848 | Dökk ull |
| `t` | #C9A26B | Ull |
| `H` | #C98F64 | Húð, skuggi |
| `h` | #E8B48A | Húð |
| `R` | #8E1F2B | Dökkrauður |

| Stafur | Litur | Notkun |
|---|---|---|
| `r` | #D8413A | Rauður |
| `o` | #F08A3C | Logi |
| `y` | #FFD166 | Gull / lýsi |
| `Y` | #FFF1B8 | Ljósgulur kjarni |
| `B` | #24385F | Dökkblár |
| `b` | #3E6FB5 | Blár |
| `C` | #3D9AB8 | Sægrænn |
| `c` | #7FD3E8 | Ís |
| `E` | #2E7D55 | Mosi |
| `e` | #5FBF7A | Grænn |
| `U` | #56705A | Tröllahúð, skuggi |
| `u` | #7F9A7A | Tröllahúð |
| `P` | #4A2F78 | Dökkfjólublár |
| `p` | #8A5CC2 | Fjólublár |
| `m` | #D86FA8 | Bleikur |

| Litur í UI og heimi | Hex | Notkun |
|---|---|---|
| `bg` | #0B0C12 | Bakgrunnur, útlína sprites |
| `panel` | #12141D | UI-spjöld |
| `panel_hi` | #1B1E2B | UI-spjald í fókus |
| `line` | #2A2E3F | Rammar |
| `text` | #F4EFE2 | Meginmál í UI |
| `text_dim` | #8B90A3 | Aukatexti |
| `focus` | #FFD166 | Fókus, lýsi, gull |
| `lamp` | #FFC47C | Ljós lampans |
| `fire` | #F08A3C | Logar, eldstæði |
| `danger` | #FF3B4E | Telegraphs, lágt lýsi: aldrei notað í annað |
| `heart` | #D8413A | Hjörtu |
| `silver` | #B9BED0 | Silfur |
| `ok` | #5FBF7A | Rúnasteinar, opnað achievement |
| `ice` | #7FD3E8 | Ís, augu drauga |

### Tiles, ljós og lög

**Tiles (16 × 16 px)** eru teiknuð í kóða þegar hæðin er búin til og hæðin öll geymd sem ein Surface (1280 × 768 px):

- **Gólf:** fyllt með gólflit; sjöunda hvert tile (eftir hash af hnitum) fær gólflit 2; einn 2 × 1 px blettur í gólflit 2 á hverju tile.
- **Veggur:** aðeins veggir innan 2 tiles frá gólfi eru teiknaðir (rest er svart). Fylltur með vegglit; ef gólf er beint fyrir neðan fær neðri 7 px brúnarlit með 1 px lóðréttum strikum á 4 px fresti (stuðlaberg).
- **Dyr:** gólf með 1 px þröskuldi í brúnarlit; læstar dyr fá rimla. **Hlið:** rimlar í #B9BED0 og slá í #FFD166.
- **Sprunga (biome 1):** fjögurra punkta brotalína í #E0752D, plús ljós með 20 px radíus. **Svell (biome 2):** #6FA6CB með 5 × 1 px glampa í #D6F0FA. **Bein (biome 3):** 8 px lárétt strik í #D9D4C3 með endum.

**Ljós.** Lightmap er 640 × 360 Surface sem er fyllt með ambient biome og svo er forteiknuð geislamynd lögð ofan á fyrir hvert ljós með `BLEND_RGB_ADD`. Styrkur geisla fellur sem `(1 − (d / r)²)^1.6`; myndir eru geymdar í cache eftir (radíus, litur). Tiles utan sjónlínu fá hálft ambient ef þau hafa sést, annars svart. Loks er lightmap margfaldað yfir heiminn með `BLEND_RGB_MULT`.

| Ljós | Radíus | Litur (RGB) |
|---|---|---|
| Lampinn | 40–120 px | 255, 196, 124 |
| Eldstæði | 64 px | 255, 150, 90 |
| Blossi (400 ms, dofnar) | 80 px | 255, 240, 200 |
| Ljósör Galdrastafs | 30 px | 200, 220, 255 |
| Glóðarsteinn (1000 ms) | 28 px | 255, 150, 90 |
| Glóandi sprunga | 20 px | 150, 70, 20 |
| Rúnasteinn | 24 px | 40, 150, 100 |

| Lag | Heiti | Innihald |
|---|---|---|
| 0 | Gólf og veggir | Hæðin er teiknuð einu sinni í Surface (1280 × 768 px); hver rammi er eitt blit. |
| 1 | Hlutir og verur | Raðað eftir y. Aðeins verur sem eru í ljósi; skuggi (ellipse) undir hverri. |
| 2 | Lightmap × (BLEND_RGB_MULT) | Ambient + öll ljós (ADD), tiles utan sjónlínu myrkvuð, margfaldað yfir lög 0–1. |
| 3 | Emissive + (BLEND_RGB_ADD) | Augu vera í myrkri, logar, telegraphs, skot, particles. |
| 4 | Skölun ×2 | 640 × 360 → 1280 × 720 með pygame.transform.scale (nearest). |
| 5 | World-UI | Damage numbers og [E]-ábendingar, í 1280 × 720. |
| 6 | HUD | Hjörtu, lýsismælir, silfur, minimap, vopn, rúnir, Boss-stika. Hristist ekki. |
| 7 | Yfirlög | Fade, rauður/hvítur blossi, pásudimma, valmyndir. |

```mermaid
flowchart LR
    A["Lög 0–1<br/>gólf, veggir, verur í ljósi"] --> M1(("× MULT"))
    B["Lightmap 640 × 360<br/>ambient + ljós (ADD)<br/>− tiles utan sjónlínu"] --> M1
    M1 --> P1(("+ ADD"))
    C["Lag 3: emissive<br/>augu, logar, telegraphs,<br/>skot, particles"] --> P1
    P1 --> S["Skölun ×2<br/>1280 × 720"]
    S --> U["Lög 5–7<br/>World-UI, HUD, yfirlög"]
```

*Mynd 29: Ljósakerfið í einni mynd: heimurinn er margfaldaður með lightmap og emissive-lagið lagt ofan á, svo augu og logar sjást í myrkri.*

### Sprite-gögn

Öll 31 sprites leiksins. Afritaðu gridin óbreytt í `sprites.py`. `eye` er litur `*`-pixlanna. Paletta stafanna er í töflunni hér að ofan og í `PALETTE` í config.py.

**`sunna`** (Sunna, 16 × 16, eye #FFFFFF)

```text
................
....rrwwrr......
...rrrrrrrr.....
...wwwwwwww.....
..thhhhhhhht....
..thkhhhhkht....
..thhhhhhhht....
..tthhHHhhtt....
...bbbbbbbb..n..
..bbwbwwbwbboyo.
..bbbbbbbbbhyYy.
..hbbbbbbbb.oyo.
...bbbbbbbb..n..
...xxx..xxx.....
...NNN..NNN.....
................
```

**`amma`** (Amma, 16 × 16, eye #FFFFFF)

```text
................
.....pppppp.....
....pppppppp....
...pphhhhhhpp...
...phkhhhhkhp...
...phhhhhhhhp...
...pphhHHhhpp...
....pphhhhpp....
...tttttttttt...
..tttttttttttt..
..thttwttwtthtg.
..ttttwwwwttttg.
...GGGGGGGGGG...
...GGGGGGGGGG...
...GGGGGGGGGG...
................
```

**`huldukona`** (Huldukonan, 16 × 16, eye #FFFFFF)

```text
................
.....yyyyyy.....
....yyyyyyyy....
....yhhhhhhy....
....yhkhhkhy....
....yhhhhhhy....
....yyhhhhyy....
...yybbbbbbyy...
...ybbbssbbby...
..hbbbbbbbbbbh..
...bbbbbbbbbb...
...bbbbbbbbbb...
..bbbbbbbbbbbb..
..bsbbsbbsbbsb..
..bbbbbbbbbbbb..
................
```

**`draugur`** (Draugur, 16 × 16, eye #7FD3E8)

```text
................
.....ssssss.....
....ssssssss....
...ssssssssss...
...ss**ss**ss...
...ss**ss**ss...
...ssssssssss...
...sssGGGGsss...
..ssssGGGGssss..
.ssssssssssssss.
.ss.ssssssss.ss.
.s..ssssssgg..s.
....sssssggg....
....sss.ss.gg...
....s...s...g...
................
```

**`tilberi`** (Tilberi, 16 × 16, eye #FFD166)

```text
................
................
................
................
................
....tttttttt....
..rttTttTttTtr..
.rR*tTttTttT*Rr.
.rRttttttttttRr.
..rttTttTttTtr..
....tttttttt....
................
................
................
................
................
```

**`utilegumadur`** (Útilegumaður, 16 × 16, eye #FFFFFF)

```text
................
.....NNNNNN.....
....NNNNNNNN....
....NhhhhhhN....
....hkhhhhkh....
....hhhhhhhh....
....nnnnnnnn....
.....nnnnnn.....
...EEEEnnEEEE...
..EEEEEEEEEEEE..
..hEEEEEEEEEEhg.
...EEEEEEEEEEgg.
...EEEEEEEEEE...
....xxx..xxx....
....NNN..NNN....
................
```

**`skoffin`** (Skoffín, 16 × 16, eye #FF3B4E)

```text
................
..o..........o..
..oo........oo..
..ooo......ooo..
..oooooooooooo..
..oooooooooooo..
..o**oooooo**o..
..o**oooooo**o..
..oooookkooooo..
...oooowwoooo...
....owwwwwwo....
...oowwwwwwoo...
...oowwwwwwoooo.
...oo.wwww.oooo.
...ww......ww.w.
................
```

**`skotta`** (Skotta, 16 × 16, eye #7FD3E8)

```text
................
......NNNN......
.....NNNNNNr....
....NsssssNr....
....s*ss*ssr....
....sssssss.....
.....sGGGs......
....BBBBBBBB....
...BBBBBBBBBB...
..sBBBBBBBBBBs..
...BBBBBBBBBB...
...BBBBBBBBBB...
..BBBBBBBBBBBB..
..BB.BBBBBB.BB..
......r..r......
................
```

**`stufur`** (Stúfur, 16 × 16, eye #FFFFFF)

```text
................
................
................
.........rrw....
......rrrr......
.....rrrrrr.....
....wwwwwwww....
....hkhhhhkh....
....hwwwwwwh....
.....wwwwww.....
....rrrwwrrr....
...hrrrrrrrrh...
....rrrrrrrr....
....NN....NN....
................
................
```

**`ketkrokur`** (Ketkrókur, 16 × 16, eye #FFFFFF)

```text
................
....rrrr....gg..
...rrrrrr..g..g.
...wwwwww.....g.
...hkhhkh....g..
...hhhhhh...n...
...wwwwww...n...
....wwww....n...
...EEEEEE...n...
..EEEEEEEEhhn...
..hEEEEEE...n...
...EEEEEE...n...
...EEEEEE...n...
...xx..xx...n...
...NN..NN...n...
................
```

**`kertasnikir`** (Kertasníkir, 16 × 16, eye #FFD166)

```text
................
.....rrrrr......
....rrrrrrr.....
....wwwwwww.....
....hkhhhkh..*..
....hhhhhhh..o..
....wwwwwww..w..
.....wwwww...w..
....rrrrrrr..w..
...rrrrrrrrrhw..
...hrrrrrrr.....
....rrrrrrr.....
....rrrrrrr.....
....xx...xx.....
....NN...NN.....
................
```

**`skuggabaldur`** (Skuggabaldur, 16 × 16, eye #FF3B4E)

```text
................
................
..P..........P..
..PP........PP..
..PPP......PPP..
..PPPPPPPPPPPP..
..P**PPPPPP**P..
..PPPPPPPPPPPP..
...PPPPppPPPP...
..PPPPPPPPPPPP..
.PPPPPPPPPPPPPP.
.PPPPPPPPPPPPPP.
.PP.PPPPPPPP.PP.
.P..PPP..PPP..P.
....P......P....
................
```

**`tunna`** (Tunna, 16 × 16, eye #FFFFFF)

```text
................
................
................
....nnnnnnnn....
...nnnnnnnnnn...
...GGGGGGGGGG...
...nNnnnnnnNn...
...nNnnyynnNn...
...nNnyyyynNn...
...nNnyyyynNn...
...nNnnyynnNn...
...GGGGGGGGGG...
...nnnnnnnnnn...
....nnnnnnnn....
................
................
```

**`eldstaedi`** (Eldstæði, 16 × 16, eye #FFFFFF)

```text
................
................
................
................
................
................
................
..GGGGGGGGGGGG..
..GggggggggggG..
...GggggggggG...
....GGGGGGGG....
......GGGG......
......GGGG......
.....GGGGGG.....
....GGGGGGGG....
................
```

**`eldstaedi_lit`** (Logandi, 16 × 16, eye #FFD166)

```text
................
.......oo.......
......oooo......
.....oo**oo.....
.....o****o.....
....oo****oo....
....o******o....
..GGrrorrorrGG..
..GggggggggggG..
...GggggggggG...
....GGGGGGGG....
......GGGG......
......GGGG......
.....GGGGGG.....
....GGGGGGGG....
................
```

**`kista`** (Kista, 16 × 16, eye #FFFFFF)

```text
................
................
................
................
................
..nnnnnnnnnnnn..
.nnNnnnnnnnnNnn.
.nNnnnnnnnnnnNn.
.yyyyyyyyyyyyyy.
.nnnnnnyynnnnnn.
.nnnnnnyynnnnnn.
.nNnnnnnnnnnnNn.
.nnnnnnnnnnnnnn.
.NNNNNNNNNNNNNN.
................
................
```

**`runasteinn`** (Rúnasteinn, 16 × 16, eye #5FBF7A)

```text
................
......gggg......
.....gggggg.....
....gggggggg....
....ggg*g*gg....
....ggg**ggg....
....ggg*g*gg....
....ggg**ggg....
....ggg*gggg....
....ggg*gggg....
....gggggggg....
...gggggggggg...
...gGggggggGg...
..EEgggggggEEE..
..EEEEEEEEEEEE..
................
```

**`stigi`** (Stigi, 16 × 16, eye #FFFFFF)

```text
................
................
................
..gggggggggggg..
..gkkkkkkkkkkg..
..gGGGGGGGGGGg..
..gkkkkkkkkkkg..
..gkGGGGGGGGkg..
..gkkkkkkkkkkg..
..gkkGGGGGGkkg..
..gkkkkkkkkkkg..
..gkkkGGGGkkkg..
..gggggggggggg..
................
................
................
```

**`hjarta`** (Hjarta, 16 × 16, eye #FFFFFF)

```text
................
................
................
................
................
....rrr..rrr....
...rrWrrrrrrr...
...rrrrrrrrrr...
...rrrrrrrrrr...
....rrrrrrrr....
.....rrrrrr.....
......rrrr......
.......rr.......
................
................
................
```

**`dropi`** (Dropi, 16 × 16, eye #FFFFFF)

```text
................
................
................
................
.......yy.......
.......yy.......
......yyyy......
.....yyyyyy.....
.....yYyyyy.....
.....yYyyyy.....
.....yyyyyy.....
......yyyy......
................
................
................
................
```

**`silfur`** (Silfur, 16 × 16, eye #FFFFFF)

```text
................
................
................
................
................
......ssss......
.....sWssss.....
.....sWsssg.....
.....sssssg.....
.....ssssgg.....
......gggg......
................
................
................
................
................
```

**`w_atgeir`** (Atgeir, 16 × 16, eye #FFFFFF)

```text
................
...........sss..
..........ssss..
.........sssss..
........ssss.s..
.......nsss.....
......nnss......
.....nn.s.......
....nn..........
...nn...........
..nn............
.nn.............
.n..............
................
................
................
```

**`w_sax`** (Sax, 16 × 16, eye #FFFFFF)

```text
................
............ss..
...........sss..
..........sss...
.........sss....
........sss.....
.......sss......
......sss.......
...y.sss........
....yss.........
....nyy.........
...nn..y........
..nn............
.nn.............
................
................
```

**`w_slongva`** (Slöngva, 16 × 16, eye #FFFFFF)

```text
................
..n..........n..
..n..........n..
..nn........nn..
...n........n...
...nn......nn...
....n......n....
....nn....nn....
.....n....n.....
.....tttttt.....
.....tggggt.....
......tggt......
.......tt.......
................
................
................
```

**`w_stafur`** (Galdrastafur, 16 × 16, eye #7FD3E8)

```text
................
..........*.....
.........***....
........**y**...
.........***....
.........n*.....
........nn......
.......nn.......
......nn........
.....nn.........
....nn..........
...nn...........
..nn............
.nn.............
................
................
```

**`nykur`** (Nykur, 24 × 24, eye #7FD3E8)

```text
........................
........................
................G.G.....
................GGGg....
..............CCgggggg..
.............CCCgg*gggg.
.............CCCggggggg.
............CCCCgggg.gG.
...........CCCCgggg.....
..GGgggggggCCCgggg......
.GGgggggggggggggg.......
.Ggggggggggggggg........
CGgggggggggggggg........
C.gggggggggggggg........
C.ggggGGGGGGgggg........
C..ggg......ggg.........
...gg.gg...gg.gg........
...gg.gg...gg.gg........
...gg.gg...gg.gg........
...GG.GG...GG.GG........
...kk.kk...kk.kk........
........................
........................
........................
```

**`hurdaskellir`** (Hurðaskellir, 24 × 24, eye #FFFFFF)

```text
........................
........rrrrrrrr........
......rrrrrrrrrrrr......
.....rrrrrrrrrrrrrr.....
.....wwwwwwwwwwwwww.....
.....hhhhhhhhhhhhhh.....
.....hhkkhhhhhhkkhh.....
.....hhhhhHHHHhhhhh.....
....wwwwwwwwwwwwwwww....
....wwwwwwwwwwwwwwww....
...nnwwwwwwwwwwwwwwnn...
..nnnnwwwwwwwwwwwwnnnn..
.nnnnnnnwwwnnwwwnnnnnnn.
.hhnnnnnnnnnnnnnnnnnnhh.
.hhnnnnnnnnnnnnnnnnnnhh.
.hh.nnnnnnnnnnnnnnnn.hh.
....nnnnnnnnnnnnnnnn....
....NNNNNNyyyyNNNNNN....
....nnnnn......nnnnn....
....xxxxx......xxxxx....
...kkkkkk......kkkkkk...
........................
........................
........................
```

**`leppaludi`** (Leppalúði, 24 × 24, eye #FFFFFF)

```text
........................
.......bbbbbbbbbb.......
......bbbbbbbbbbbb......
.....bbbbbbbbbbbbbb.....
....wwwwwwwwwwwwwwww....
....uuuuuuuuuuuuuuuu....
...uuuuuuuuuuuuuuuuuu...
...uuKKKuuuUUuuuKKKuu...
...uuuuuuUUUUUUuuuuuu...
...uuuuuuUUUUUUuuuuuu...
....uuuuuuUUUUuuuuuu....
....uuuRRRRRRRRRRuuu....
..TTTTuuuuuuuuuuuuTTTT..
.TTTTTTTTTTTTTTTTTTTTTT.
.uuTTTTTTTTTTTTTTTTTTuu.
.uuTTTnnTTTTTTTTnnTTTuu.
...TTTnnTTTTTTTTnnTTT...
...TTTTTTTTTTTTTTTTTT...
...TTTTTTTTTTTTTTTTTT...
....TTTTTTTTTTTTTTTT....
....uuuu........uuuu....
...uuuuu........uuuuu...
........................
........................
```

**`natttroll`** (Nátttröllið, 48 × 48, eye #FFB347)

```text
................................................
................................................
................................................
................................................
..................gggggggggggg..................
.................gggggggggggggg.................
................ggggssssssssgggg................
................gggssssssssssggg................
................gGGGGssssssGGGGg................
................gg**gssssssg**gg................
................gg**gsGGGGsg**gg................
................ggggggGGGGgggggg................
.......EEEE.....gggggGGGGGGggggg.....EEEE.......
.....EEgggggg...ggwgggGGGGgggwgg...ggggggEE.....
....EggggggggggggwwgRRRRRRRRgwwggggggggggggE....
...gggggggggggggggggRRRRRRRRggggggggggggggggg...
..ggggsssggggggggggggggggggggggggggggggsssgggg..
..gggssssggggggggggggggggggggggggggggggssssggg..
.ggggsssgggGggggggggsggggggsggggggggGgggsssgggg.
.gggggggggGGgggggggsssggggsssgggggggGGggggggggg.
.ggggggggGGggggggggssssggssssggggggggGGgggggggg.
.gggggggGG.gggggggggggggggggggggggggg.GGggggggg.
.ggggggGG..ggggGggggggggggggggggGgggg..GGgggggg.
.gggggGG...gggggGGggggggggggggGGggggg...GGggggg.
.gggggG....ggggggGggggggggggggGgggggg....Gggggg.
.gggggG....gggggggggggggggggggggggggg....Gggggg.
.gggggG....gggggggggGGGGGGGGggggggggg....Gggggg.
.ggggGG....gggggggggggggggggggggggggg....GGgggg.
.ggggG.....gggggggggggggggggggggggggg.....Ggggg.
.ggggG.....GGggggggggggggggggggggggGG.....Ggggg.
.ggggG......GGGGGGGGGGGGGGGGGGGGGGGG......Ggggg.
.ggggG......nnnnnnnnnnnnnnnnnnnnnnnn......Ggggg.
.gggggG.....nnnnnnnnnnnnnnnnnnnnnnnn.....Gggggg.
.ggggggG....nnnNnnnnnNnnnnNnnnnnNnnn....Ggggggg.
.ssggggG....ggggggg.nnnnnnnn.ggggggg....Gggggss.
.sggggggG...ggggggg..nnnnnn..ggggggg...Gggggggs.
.gggggggG...ggggggg..........ggggggg...Gggggggg.
.gggggggG...gggggGg..........gGggggg...Gggggggg.
.gggggggG...ggggGGg..........gGGgggg...Gggggggg.
.GgGgGggG...ggggggg..........ggggggg...GggGgGgG.
..GGGGGG....ggggggg..........ggggggg....GGGGGG..
............ggggggg..........ggggggg............
...........gggggggg..........gggggggg...........
..........ggggggggGg........gGgggggggg..........
..........GGGGGGGGGG........GGGGGGGGGG..........
................................................
................................................
................................................
```

**`jolakottur`** (Jólakötturinn, 48 × 48, eye #FFD166)

```text
................................................
................................................
......K..................................K......
......KK................................KK......
......KKK..............................KKK......
......KKKK.......KKKKKKKKKKKKKK.......KKKK......
......KKmKK...KKKKKKKKKKKKKKKKKKKK...KKmKK......
......KKmmKKKKKKKKKKKKKKKKKKKKKKKKKKKKmmKK......
......KKKmKKKKKKKKKKKKKKKKKKKKKKKKKKKKmKKK......
.....KKKKKKKKKKKKKKKKKKKKKKKKKKKKKKKKKKKKKK.....
.....KKKKKKKKKKKKKKKKKKKKKKKKKKKKKKKKKKKKKK.....
....KKKKKKKKKKKKKKKKKKKKKKKKKKKKKKKKKKKKKKKK....
....KKKKK******KKKKKKKKKKKKKKKKKK******KKKKK....
....KKKK***kk***KKKKKKKKKKKKKKKK***kk***KKKK....
....KKKK***kk***KKKKKKKKKKKKKKKK***kk***KKKK....
....KKKK***kk***KKKKKKKKKKKKKKKK***kk***KKKK....
....KKKKK******KKKKKKKKKKKKKKKKKK******KKKKK....
....KKKKKKKKKKKKKKKKKKKKKKKKKKKKKKKKKKKKKKKK....
..w.KKKKKKKKKKKKKKKKKmmmmmmKKKKKKKKKKKKKKKKK.w..
...wwKKKKKKKKKKKKKKKKKmmmmKKKKKKKKKKKKKKKKKww...
..w..KKKKKKKKKKKKKKKKkKKKKkKKKKKKKKKKKKKKKK..w..
...ww.KKKKKKKKKKKKkkkkKKKKkkkkKKKKKKKKKKKK.ww...
......KKKKKKKKKKKKwkRRRRRRRRkwKKKKKKKKKKKK......
.......KKKKKKKKKKKwkRRRRRRRRkwKKKKKKKKKKK.......
......KKKKKKKKKKKKKkkkkkkkkkkKKKKKKKKKKKKK......
.....KKKKKKKKKKKKKKKKKKKKKKKKKKKKKKKKKKKKKK.....
....KKKKKKKKKKKKKKKKKKKKKKKKKKKKKKKKKKKKKKKK....
...KKKKKKKKKKKKKKKKKKKxKKxKKKKKKKKKKKKKKKKKKK...
..KKKKKKKKKKKKKKKKKKxKxKKxKxKKKKKKKKKKKKKKKKKK..
..KKKKKKKKKKKKKKKKKKKxKKKKxKKKKKKKKKKKKKKKKKKK..
.KKKKKKKKKKKKKKKKKKKKKKKKKKKKKKKKKKKKKKKKKKKKKK.
.KKKKKKKKKKKKKKKKKKKKKKKKKKKKKKKKKKKKKKKKKKKKKK.
.KKKKKKKKKKKKKKKKKKKKKKKKKKKKKKKKKKKKKKKKKKKKKK.
.KKKKKKKKKKKKKKKKKKKKKKKKKKKKKKKKKKKKKKKKKKKKKK.
.KKKKKKKKKKKKKKKKKKKKKKKKKKKKKKKKKKKKKKKKKKKKKK.
.KKKKKKKKKKKKKK.KKKKKKKKKKKKKKKK.KKKKKKKKKKKKKK.
.KKKKKKKKKKKKK..KKKKKKKKKKKKKKKK..KKKKKKKKKKKKK.
.KKKKKKKKKKKKK..KKKKKKKKKKKKKKKK..KKKKKKKKKKKKK.
..KKKKKKKKKKKK..KKKKKKKKKKKKKKKK..KKKKKKKKKKKK..
..KKKKKKKKKKK...KKKKKKKKKKKKKKKK...KKKKKKKKKKK..
...KKKKKKKKK....KKKKKKKKKKKKKKKK....KKKKKKKKK...
....wKwKwK.....KKKKKKKKKKKKKKKKKK.....KwKwKw....
...............KwKKwKKwKKwKKwKKwK...............
................................................
................................................
................................................
................................................
................................................
```

**`gryla`** (Grýla, 48 × 48, eye #FF3B4E)

```text
................................................
..........w..........................w..........
..........ww........................ww..........
...........ww....gggggggggggggg....ww...........
...........www.gggggggggggggggggg.www...........
............wwggggggggggggggggggggww............
.............ggggguuuuuuuuuuuuggggg.............
............ggggguuuuuuuuuuuuuuggggg............
............gggguuuuuuuuuuuuuuuugggg............
...........gggguUUUUuuuuuuuuUUUUugggg...........
..nn.......ggguu**uuuuuUUuuuuu**uuggg...........
.nnnn......ggguu**uuuuUUUUuuuu**uuggg...........
.nnnn.....gggguuuuuuuUUUUUUuuuuuuugggg..........
..nn......ggguuuUuuuuUUUUUUuuuuUuuuggg..........
..n.......ggguuuuuuuuUUUUUUuuuuuuuuggg..........
..n.......gggguuuuuuuuUUUUuuuuuuuugggg..........
..n.......ggg.uuwRRRRRRRRRRRRRRwuu.ggg.tttt.....
..n......ggg..uuRRRRRwRRRRwRRRRRuu..gtttttttt...
..n......gg...uuuuuuuuuuuuuuuuuuuu..ttttTttttt..
..n.....ggg....uuuuuuuuuuuuuuuuuu..tttttttttttt.
..n.....gg...RRRRuuuuuuRRuuuuuuRRRRttTtttttttTt.
..n....gg..RRRRRRRRRRRRRRRRRRRRRRRRtttttttttttt.
..n.......RRRRRRRRRRRRRRRRRRRRRRRRRtttttTtttttt.
..n......RRRRRRRRRRRRRRRRRRRRRRRRRRtttttttttttt.
..n.....RRRRRRRRRRRRRRRRRRRRRRRRRRRRtttttttttt..
..n....RRRRRRRRRttttttttttttttttRRRRRtttTtttt...
..n...RRRRRRRRRRttttttttttttttttRRRRRRnnnnnn....
..n..uuRRRRRRRRRttttTttttttTttttRRRRRRRtttt.....
..n.uuuRRRRRRRRRttttttttttttttttRRRRRRRRRuuu....
..n.uuu.RRRRRRRRtttnnttttttnntttRRRRRRRR.uuu....
....uu..RRRRRRRRtttnnttttttnntttRRRRRRRR..uu....
........RRRRRRRRttttttttttttttttRRRRRRRR........
.......RRRRRRRRRttttttttttttttttRRRRRRRRR.......
.......RRRRRRRRRttttttttttttttttRRRRRRRRR.......
......RRRRRRRRRRttttTttttttTttttRRRRRRRRRR......
......RRRRRRRRRRttttttttttttttttRRRRRRRRRR......
.....RRRRRRRRRRRRttttttttttttttRRRRRRRRRRRR.....
.....RRRRRRRRRRRRRRRRRRRRRRRRRRRRRRRRRRRRRR.....
....RRRRRRRRRRRRRRRRRRRRRRRRRRRRRRRRRRRRRRRR....
....RRRRRRRRRRRRRRRRRRRRRRRRRRRRRRRRRRRRRRRR....
....RrRRrRRRrRRRRrRRRrRRRRrRRRrRRRRrRRRrRRrR....
...............uuuu..........uuuu...............
..............kkkkkk........kkkkkk..............
................................................
................................................
................................................
................................................
................................................
```

## 16. Game feel

Hvert högg á að finnast. Fimm verkfæri sjá um það og öll gildi eru í config.py, svo hægt er að stilla þau án þess að snerta kóða. Hægt er að lækka screen shake í 0 í stillingum.

| Atburður | Hit stop (ms) | Trauma | Particles | Hljóð | Annað |
|---|---|---|---|---|---|
| Melee-högg lendir | 40 | 0.12 | `hit` | `hit` | Hit flash: óvinur hvítur í 60 ms; hann færist um knockback vopnsins. |
| Crit | 70 | 0.2 | `crit` | `crit` | Damage number í stærð 26, #FFD166. |
| Óvinur deyr | 0 | 0.15 | `death` | `enemy_die` | Sprite-ið springur í agnir í sínum litum. |
| Elite deyr | 100 | 0.35 | `death_big` | `explosion` | Gyllt höggbylgja, radíus 60 px. |
| Leikmaður meiðist | 90 | 0.45 | `hurt` | `player_hurt` | Rauður blossi yfir skjáinn (alpha 70 → 0 á 200 ms); Sunna blikkar í i-frames. |
| Dash | 0 | 0 | `dash` | `dash` | Þrjár eftirmyndir af Sunnu, alpha 120 → 0 á 220 ms. |
| Blossi | 60 | 0.3 | `flare` | `flare` | Hvítur hringur stækkar í 80 px á 120 ms; ljós í 400 ms. |
| Eldstæði kviknar | 0 | 0.05 | `ignite` | `ignite` | Ljósið vex úr 0 í 64 px á 300 ms. |
| Nátttröll dagar uppi | 120 | 0.5 | `petrify` | `petrify` | Tröllið verður grátt á 400 ms; textinn „Dagaði uppi.“ |
| Boss skiptir um phase | 250 | 0.6 | `death_big` | `boss_phase` | Hvítur blossi (alpha 120 → 0 á 300 ms). |
| Boss deyr | 600 | 0.8 | `boss_death` | `boss_die` | Slow motion ×0.3 í 1200 ms. |

```python
# Screen shake (Camera)
trauma = min(1.0, trauma + event_trauma)   # hver atburður bætir við
offset = 6 * trauma**2 * noise(time * 28)  # px; noise skilar (x, y) í [-1, 1]
trauma = max(0.0, trauma - 1.8 * dt)       # dofnar
offset *= settings.screen_shake            # 0.0–1.0 úr stillingum
```

Hristingurinn er í öðru veldi af trauma, svo lítil högg rétt kitla skjáinn en stór högg hrista hann. Mesta hliðrun er 6 px í heims-px (12 px á skjá).

**Hit stop** frystir leikjauppfærsluna (`time_scale = 0`) í tilgreindan tíma; particles, screen shake og UI halda áfram. Ef nýtt hit stop kemur meðan annað er í gangi gildir það lengra. **Slow motion** setur `time_scale` í 0.3 í 1200 ms þegar Boss deyr og 0.5 í 600 ms þegar rúnin Maður lífgar Sunnu.

**Damage numbers** rísa 20 px á 600 ms og dofna með ease_out_cubic; stærð 14 (crit 20, #FFD166). Mest 40 í einu (pool). Damage sem Sunna tekur sýnir enga tölu: hjörtun segja það.

### Particle-forskriftir

| Preset | Atburður | Fjöldi | Hraði (px/s) | Líftími (ms) | Stærð | Litur | Dreifing |
|---|---|---|---|---|---|---|---|
| `hit` | Melee-högg lendir | 6 | 60–130 | 160–300 | 2 px | litur óvinar | 60° keila í höggstefnu |
| `crit` | Crit | 12 | 90–180 | 220–420 | 2 px | #FFD166 | 360° |
| `death` | Óvinur deyr | 16 | 40–150 | 300–600 | 2 px | litir sprite-sins | 360°, drag 2.5/s |
| `death_big` | Elite deyr, phase-skipti | 36 | 50–190 | 400–800 | 3 px | litir sprite-sins og #FFD166 | 360° |
| `dash` | Dash | 8 | 20–60 | 200–350 | 2 px | #FFC47C | aftur úr leikmanni |
| `flare` | Blossi | 40 | 120–260 | 250–500 | 2 px | #FFF0C8 | 360°, hratt drag 5/s |
| `ember` | Lampinn (stöðugt) | 10/s | 5–20 | 400–900 | 1 px | #FFC47C | stíga upp um 15 px/s |
| `brazier` | Logandi eldstæði (stöðugt) | 8/s | 5–15 | 500–900 | 1 px | #F08A3C | stíga upp um 10 px/s |
| `hurt` | Leikmaður meiðist | 14 | 70–160 | 300–500 | 2 px | #D8413A | 360° |
| `ignite` | Eldstæði kviknar | 20 | 30–110 | 300–600 | 2 px | #FFD166 | upp á við, 120° keila |
| `petrify` | Nátttröll dagar uppi | 30 | 20–80 | 500–900 | 2 px | #B9BED0 | falla niður |
| `pickup` | Lýsi eða silfur tekið upp | 6 | 30–80 | 200–350 | 1 px | #FFD166 eða #B9BED0 | sogast að leikmanni |
| `boss_death` | Boss deyr | 150 | 30–260 | 600–1600 | 3 px | litir sprite-sins og #FFFFFF | þrjár bylgjur með 400 ms millibili |
| `ambient` | Umhverfi hvers biome (stöðugt) | 12/s | 8–20 | 2000–4000 | 1 px | sjá kafla 13 | aðeins innan skjás |

Agnir eru ferningar teiknaðir í emissive-laginu, svo þær glóa í myrkri. Hraði margfaldast með `(1 − drag × dt)` í hverju skrefi (drag 2.5/s nema annað sé tekið fram) og alpha fellur línulega í 0. Mest 2000 agnir í einu; þegar poolið er fullt er nýjum ögnum sleppt.

## 17. Hljóðhönnun

Öll hljóð eru búin til með kóða þegar leikurinn ræsist (`BootState`); engar hljóðskrár eru til. `Synth` reiknar sýni í `array('h')` úr staðalsafni Python og `pygame.mixer.Sound(buffer=...)` býr til hljóð úr því. Það þarf ekkert numpy (staðfest á pygame-ce 2.5.8).

**Leikurinn virkar fullkomlega án hljóðs.** Ef `pygame.mixer.init()` bregst fer `AudioManager` í null-ham: `play()` og `set_music()` gera ekkert og kasta engu. Ekkert í leiknum má reiða sig á hljóð: hvert hljóðmerki á sér sjónrænt merki líka (stoð 2).

**Byggingareiningar í `Synth`:** bylgjuform sine, square, saw, triangle og noise (`random.Random(1234)`, svo hljóðin séu eins í hverri keyrslu). Tíðnisveip er línulegt í tíma með uppsöfnuðum fasa. Envelope: 5 ms attack og línulegt decay yfir lengd hljóðsins nema annað sé tekið fram. Low-pass er einpóla sía. Lög hljóðs eru lögð saman, margfölduð með vol og klemmd við ± 29490.

| Stilling | Gildi |
|---|---|
| Mixer | `pygame.mixer.pre_init(22050, -16, 1, 512)` |
| Rásir | 16: rás 0 drón, rás 1 Boss-lag, rásir 2–15 hljóðbrellur |
| Takmörk | Sama hljóð mest 3 sinnum samtímis og ekki oftar en á 40 ms fresti |
| Hljóðstyrkur | `vol hljóðs × sfx_volume × master_volume` (drón: `music_volume`) |

```python
def tone(f0, f1, seconds, volume=0.5):
    """Square-bylgja sem rennur frá f0 í f1 og dofnar."""
    n = int(22050 * seconds)
    buf, phase = array("h"), 0.0
    for i in range(n):
        t = i / n
        phase += (f0 + (f1 - f0) * t) / 22050
        s = 1.0 if phase % 1.0 < 0.5 else -1.0
        buf.append(int(29490 * volume * s * (1.0 - t)))
    return pygame.mixer.Sound(buffer=buf)
```

| id | Hvenær | Hvernig það er búið til |
|---|---|---|
| `ui_move` | Fókus færist í valmynd | Square 660 Hz, 40 ms, vol 0.25 |
| `ui_select` | Hnappur valinn | Square 660 → 990 Hz, 90 ms, vol 0.30 |
| `ui_back` | Til baka | Square 520 → 330 Hz, 90 ms, vol 0.30 |
| `swing` | Melee-sveifla | Noise í gegnum band-pass 1800 → 600 Hz, 120 ms, vol 0.35 |
| `hit` | Árás hittir óvin | Noise 50 ms + triangle 220 → 110 Hz, 60 ms, vol 0.50 |
| `crit` | Crit | Sama og hit + sine 1320 → 1760 Hz, 80 ms, vol 0.55 |
| `throw` | Sérárás (RMB) | Triangle 880 → 220 Hz, 120 ms, 20% noise, vol 0.45 |
| `enemy_die` | Óvinur deyr | Saw 300 → 60 Hz, 220 ms, 30% noise, vol 0.45 |
| `player_hurt` | Leikmaður missir líf | Square 180 → 70 Hz, 260 ms, 40% noise, vol 0.60 |
| `dash` | Dash | Noise high-pass 600 → 3000 Hz, 140 ms, vol 0.40 |
| `flare` | Blossi | Noise 80 ms + sine 880 → 220 Hz, 400 ms, vol 0.60 |
| `ignite` | Eldstæði kviknar | Noise low-pass 250 ms + sine 330 → 660 Hz, 200 ms, vol 0.45 |
| `snuff` | Eldstæði slokknar | Noise low-pass 300 ms, dofnar hratt, vol 0.40 |
| `oil` | Lýsi tekið upp | Sine 880 → 1320 Hz, 120 ms, vol 0.35 |
| `silver` | Silfur tekið upp | Sine 1760 Hz, 50 ms ×2 með 40 ms bili, vol 0.30 |

| id | Hvenær | Hvernig það er búið til |
|---|---|---|
| `low_oil` | Lýsi fer undir 20 | Þrír lágir tónar 220 Hz, 80 ms hver, vol 0.50 |
| `steal` | Tilberi eða Kertasníkir stelur | Saw 660 → 220 Hz, 180 ms, vol 0.45 |
| `shadow` | Skuggabaldur birtist | Sine 55 Hz + 58 Hz (sveifla), 1500 ms, vol 0.60 |
| `telegraph` | Windup óvinar eða Boss | Square 440 Hz, tvö 60 ms píp með 60 ms bili, vol 0.25 |
| `rune` | Rún valin | Þrír sine-tónar 440, 554, 659 Hz saman, 500 ms, vol 0.45 |
| `door_lock` | Hurðir læsast | Noise 150 ms + sine 110 Hz, 120 ms, vol 0.50 |
| `room_clear` | Herbergi hreinsað, innsigli brotnar | Sine 523 Hz og svo 784 Hz, 120 ms hvor, vol 0.40 |
| `explosion` | Glóðarsteinn, Elite deyr | Noise low-pass, 400 ms decay + sine 60 → 30 Hz, vol 0.60 |
| `petrify` | Nátttröll dagar uppi | Noise 600 ms decay + sine 140 → 50 Hz, 800 ms, vol 0.65 |
| `boss_intro` | Boss-innkoma | Saw 55 Hz drónn sem vex í 1800 ms + noise-högg í 300 ms, vol 0.70 |
| `boss_phase` | Boss skiptir um phase | Sine 80 → 40 Hz, 800 ms, 30% noise, vol 0.65 |
| `boss_die` | Boss deyr | Noise 1500 ms decay + sine 220 → 27.5 Hz á 1500 ms, vol 0.70 |
| `victory` | Sólin kemur upp | Sine-hljómur 262 + 330 + 392 + 523 Hz, 2000 ms, attack 600 ms, vol 0.50 |
| `game_over` | Ljósið slokknar | Sine 220, 110 og 55 Hz í þrepum, 400 ms hvert, vol 0.50 |

**Tónlist: drón.** Hvert biome á sér 8 sekúndna lykkju sem spilast endalaust. Allar tíðnir eru heil margfeldi af 0.125 Hz, svo hver bylgja lýkur heilum fjölda sveiflna á 8 s og lykkjan er samskeytalaus. Við biome-skipti er skipt milli dróna með 1000 ms crossfade. Boss-lagið dofnar inn á meðan innkoma Boss stendur og út þegar hann deyr.

| id | Hvar | Hvernig það er búið til |
|---|---|---|
| `drone_hraun` | Hraunhellar | Sine 55 + 82.375 + 55.375 Hz (hægur sláttur), 10% noise low-pass sem suð, vol 0.35 |
| `drone_is` | Íshellar | Sine 65.375 + 98 + 130.75 Hz, amplitude-LFO 0.25 Hz eins og vindur, vol 0.35 |
| `drone_hellir` | Grýluhellir | Sine 61.75 + 87.25 + 123.5 Hz (ómstríður), djúpur dynkur 55 Hz á 1250 ms fresti, vol 0.35 |
| `boss_layer` | Bætist ofan á drón í Boss-bardaga | Square 55 Hz í áttundapartsnótum á 120 BPM (125 ms á, 125 ms af) + 30 ms noise-hat á hverju slagi, vol 0.30 |

## 18. Achievements og tölfræði

`AchievementManager` og `StatsTracker` hlusta á `EventBus` og vita ekkert um leikinn að öðru leyti. Achievement opnast um leið og skilyrðið er uppfyllt, vistast strax og sýnir toast í 3000 ms.

| # | Achievement | id | Skilyrði |
|---|---|---|---|
| 1 | **Fyrsta ljósið** | `first_light` | Kveiktu á eldstæði. |
| 2 | **Dagaði uppi** | `daybreak` | Sigraðu Nátttröllið. |
| 3 | **Í nýrri flík** | `new_clothes` | Sigraðu Jólaköttinn eftir að hafa keypt að minnsta kosti eina flík hjá Ömmu. |
| 4 | **Sólhvörf** | `solstice` | Sigraðu Grýlu og kláraðu run. |
| 5 | **Ósnert** | `untouched` | Sigraðu Boss án þess að missa líf. |
| 6 | **Í myrkrinu** | `in_the_dark` | Dreptu 30 óvini sem eru utan ljóss í einu runi. |
| 7 | **Síðasti dropinn** | `last_drop` | Sigraðu Boss með 5 lýsi eða minna eftir. |
| 8 | **Þjófurinn gripinn** | `thief_caught` | Dreptu 10 tilbera eða Kertasníka sem eru með stolið lýsi (samtals). |

| # | Achievement | id | Skilyrði |
|---|---|---|---|
| 9 | **Steingarður** | `stone_garden` | Láttu Nátttröllið daga uppi þrisvar í sama bardaga. |
| 10 | **Vopnasafnari** | `collector` | Opnaðu öll 4 vopn. |
| 11 | **Meistari allra vopna** | `master` | Kláraðu run með hverju vopnanna fjögurra. |
| 12 | **Fyrir sólarupprás** | `before_dawn` | Kláraðu run á innan við 15:00. |
| 13 | **Rúnameistari** | `rune_master` | Vertu með 6 rúnir í einu runi. |
| 14 | **Prjónaskapur** | `knitting` | Kauptu öll level af öllum flíkum. |
| 15 | **Dansari** | `dancer` | Dash-aðu í gegnum 100 árásir með i-frames (samtals). |
| 16 | **Þrautseigja** | `perseverance` | Ljúktu 10 runum (sigur eða tap). |

| Lykill | Merking | Tegund |
|---|---|---|
| `runs_started` | Runs hafin | `int` |
| `runs_won` | Runs unnin | `int` |
| `total_kills` | Óvinir drepnir | `int` |
| `kills_by_enemy` | Kills per óvinategund | `dict[str, int]` |
| `bosses_defeated` | Bosses sigraðir (per Boss) | `dict[str, int]` |
| `deaths_by_source` | Dauðsföll per orsök | `dict[str, int]` |
| `total_silver` | Silfur samtals | `int` |
| `playtime_s` | Spilatími | `float` |
| `best_time_s` | Besti sigurtími | `float / null` |
| `highest_biome` | Lengst náð | `int 0–3` |

| Lykill | Merking | Tegund |
|---|---|---|
| `damage_dealt` | Damage gert | `int` |
| `hearts_lost` | Líf töpuð | `int` |
| `dashes` | Dash samtals | `int` |
| `iframe_dodges` | Árásir forðaðar með i-frames | `int` |
| `dark_kills` | Kills utan ljóss | `int` |
| `braziers_lit` | Eldstæði kveikt | `int` |
| `flares` | Blossar | `int` |
| `oil_stolen_back` | Þjófar gripnir | `int` |
| `runs_by_weapon` | Runs per vopn | `dict[str, int]` |
| `wins_by_weapon` | Sigrar per vopn | `dict[str, int]` |

**Run-saga** geymir síðustu 20 runs. Hver færsla: `date` (ISO 8601), `weapon`, `result` („victory“, „death“ eða „abandoned“), `biome_reached` (1–3), `rooms_cleared`, `time_s`, `kills`, `silver`, `runes` (listi af id), `seed` og `killed_by` (id óvinar eða Boss, eða `null`).

---

# E. Tækni

*Arkitektúrinn sem Claude Code útfærir: skrár, klasar, lykkjur, föst gildi, árekstrar og vistun.*

## 19. Möppu- og skráauppbygging

Verkefnið er einn Python-pakki, `solhvorf`, með einni skrá per klasa nema þar sem smáir, skyldir klasar deila skrá. Allur kóði, skrár og möppur heita á ensku eða íslensku án séríslenskra stafa; íslenskur texti er aðeins í `strings.py`.

```text
solhvorf/
├── main.py                    # ræsir Game; --benchmark
├── DESIGN.md
├── README.md
├── requirements.txt           # pygame==2.6.1
├── requirements-dev.txt       # pytest
├── solhvorf/
│   ├── __init__.py
│   ├── config.py                # ÖLL föst gildi (kafli 23)
│   ├── game.py                  # Game
│   ├── sprites.py               # sprite-grid (kafli 15)
│   ├── strings.py               # allur íslenskur texti
│   ├── core/
│   │   ├── camera.py            # Camera
│   │   ├── easing.py            # easing-föll
│   │   ├── events.py            # EventBus
│   │   ├── fsm.py               # StateMachine
│   │   ├── input.py             # InputManager
│   │   ├── pool.py              # ObjectPool
│   │   ├── rng.py               # mix_seed()
│   │   ├── spatial.py           # SpatialHash
│   │   ├── state_stack.py       # StateStack
│   ├── states/
│   │   ├── achievements.py      # AchievementsState
│   │   ├── base.py              # GameState
│   │   ├── boot.py              # BootState
│   │   ├── game_over.py         # GameOverState
│   │   ├── hub.py               # HubState
│   │   ├── main_menu.py         # MainMenuState
│   │   ├── merchant.py          # MerchantState
│   │   ├── pause.py             # PauseState
│   │   ├── run.py               # RunState
│   │   ├── rune_choice.py       # RuneChoiceState
│   │   ├── settings.py          # SettingsState
│   │   ├── stats.py             # StatsState
│   │   ├── victory.py           # VictoryState
│   ├── entities/
│   │   ├── actor.py             # Actor
│   │   ├── entity.py            # Entity
│   │   ├── lantern.py           # Lantern
│   │   ├── pickup.py            # Pickup
│   │   ├── player.py            # Player
│   │   ├── projectile.py        # Projectile
│   │   ├── props.py             # Prop, Brazier, Barrel,
│   │                            #   Chest, RuneStone, Npc,
│   │                            #   Stairs, Gate
│   │   ├── enemies/
│   │   │   ├── base.py          # Enemy
│   │   │   ├── draugur.py       # Draugur
│   │   │   ├── hurdaskellir.py  # Hurdaskellir
│   │   │   ├── kertasnikir.py   # Kertasnikir
│   │   │   ├── ketkrokur.py     # Ketkrokur
│   │   │   ├── nykur.py         # Nykur
│   │   │   ├── skoffin.py       # Skoffin
│   │   │   ├── skotta.py        # Skotta
│   │   │   ├── skuggabaldur.py  # Skuggabaldur
│   │   │   ├── stufur.py        # Stufur
│   │   │   ├── tilberi.py       # Tilberi
│   │   │   ├── utilegumadur.py  # Utilegumadur
│   │   ├── bosses/
│   │   │   ├── base.py          # Boss
│   │   │   ├── gryla.py         # Gryla
│   │   │   ├── jolakottur.py    # Jolakottur
│   │   │   ├── natttroll.py     # Natttroll
│   ├── combat/
│   │   ├── collision.py         # CollisionSystem
│   │   ├── damage.py            # compute_damage()
│   │   ├── weapons.py           # Weapon, Atgeir, Sax,
│   │                            #   Slongva, Galdrastafur
│   ├── runes/
│   │   ├── base.py              # Rune, StatRune
│   │   ├── manager.py           # RuneManager
│   │   ├── special.py           # CritRune, HailRune,
│   │                            #   NeedRune, FrostRune,
│   │                            #   HarvestRune,
│   │                            #   ReviveRune,
│   │                            #   TerrorRune,
│   │                            #   WayfinderRune
│   ├── world/
│   │   ├── biome.py             # Biome
│   │   ├── floor.py             # Floor
│   │   ├── flow.py              # FlowField
│   │   ├── fov.py               # Fov
│   │   ├── generator.py         # FloorGenerator
│   │   ├── room.py              # Room
│   │   ├── run_context.py       # RunContext
│   │   ├── spawner.py           # WaveDirector
│   ├── render/
│   │   ├── assets.py            # AssetFactory
│   │   ├── fx.py                # PostFX, DamageNumbers
│   │   ├── lighting.py          # LightMap
│   │   ├── particles.py         # ParticleSystem
│   │   ├── renderer.py          # Renderer
│   ├── ui/
│   │   ├── glyphs.py            # teiknar rúnir
│   │   ├── hud.py               # HUD
│   │   ├── layout.py            # rammar UI (kafli 14)
│   │   ├── minimap.py           # Minimap
│   │   ├── widgets.py           # Button, Slider, Toggle
│   ├── audio/
│   │   ├── audio.py             # AudioManager
│   │   ├── sounds.py            # uppskriftir (kafli 17)
│   │   ├── synth.py             # Synth
│   ├── meta/
│   │   ├── achievements.py      # AchievementManager
│   │   ├── progression.py       # MetaProgression
│   │   ├── save.py              # SaveManager
│   │   ├── stats.py             # StatsTracker
├── tests/
│   ├── conftest.py              # SDL dummy-reklar (enginn gluggi)
│   └── test_*.py                # 23 skrár, kafli 27
└── save/
    └── save.json                # verður til sjálfkrafa
```

**Reglur um tengsl milli eininga.** `core/` flytur ekkert inn úr öðrum möppum pakkans. `combat/damage.py`, `world/generator.py`, `world/fov.py`, `world/flow.py`, `runes/` og `meta/` mega ekki kalla á `pygame.display` né teikna: það eru hrein rökfræðiföll sem eru prófuð án glugga. `entities/`, `combat/`, `runes/` og `world/` flytja aldrei inn úr `states/` eða `ui/`; þau tala upp á við í gegnum `EventBus`.

## 20. Klasarit

Arkitektúrinn hefur **93 klasa** í 11 hópum. Erfðir eru notaðar þar sem hlutir eru sannarlega afbrigði af sama hlut (verur, vopn, rúnir, game states); annars er samsetning notuð (`Player` *á* `Lantern` og `Weapon`). Hönnunarmynstur í notkun: **State** (`StateStack`, `StateMachine`), **Observer** (`EventBus`), **Object Pool** (`ObjectPool`, `ParticleSystem`), **Template Method** (`Enemy.update()` kallar á stöðuföll undirklasa; `Weapon.primary()` og `secondary()`), **Strategy** (patterns Bossa sem gögn og föll) og **Factory** (`AssetFactory`, `FloorGenerator`).

```mermaid
classDiagram
    direction LR
    class Game
    class StateStack
    class InputManager
    class EventBus
    class StateMachine
    class ObjectPool
    class SpatialHash
    class Camera
    class GameState
    class BootState
    class MainMenuState
    class HubState
    class RunState
    class PauseState
    class RuneChoiceState
    class MerchantState
    class GameOverState
    class VictoryState
    class SettingsState
    class AchievementsState
    class StatsState
    GameState <|-- BootState
    GameState <|-- MainMenuState
    GameState <|-- HubState
    GameState <|-- RunState
    GameState <|-- PauseState
    GameState <|-- RuneChoiceState
    GameState <|-- MerchantState
    GameState <|-- GameOverState
    GameState <|-- VictoryState
    GameState <|-- SettingsState
    GameState <|-- AchievementsState
    GameState <|-- StatsState
    Game --> StateStack
    Game --> InputManager
    Game --> EventBus
    StateStack --> GameState
```

*Mynd 30: Klasakort: allir 93 klasarnir með erfðum. Talan við hvern hóp er fjöldi klasa.*

```mermaid
classDiagram
    direction LR
    class Entity
    class Actor
    class Player
    class Lantern
    class Projectile
    class Pickup
    class Prop
    class Brazier
    class Barrel
    class Chest
    class RuneStone
    class Npc
    class Stairs
    class Gate
    class Weapon
    class Atgeir
    class Sax
    class Slongva
    class Galdrastafur
    class CollisionSystem
    Entity <|-- Actor
    Actor <|-- Player
    Entity <|-- Projectile
    Entity <|-- Pickup
    Entity <|-- Prop
    Prop <|-- Brazier
    Prop <|-- Barrel
    Prop <|-- Chest
    Prop <|-- RuneStone
    Prop <|-- Npc
    Prop <|-- Stairs
    Prop <|-- Gate
    Weapon <|-- Atgeir
    Weapon <|-- Sax
    Weapon <|-- Slongva
    Weapon <|-- Galdrastafur
    Player --> Lantern
    Player --> Weapon
```

*Klasarit, framhald: entities og bardagi.*

```mermaid
classDiagram
    direction LR
    class Enemy
    class Draugur
    class Tilberi
    class Utilegumadur
    class Skuggabaldur
    class Nykur
    class Skoffin
    class Skotta
    class Stufur
    class Hurdaskellir
    class Ketkrokur
    class Kertasnikir
    class Boss
    class Natttroll
    class Jolakottur
    class Gryla
    class Actor
    Actor <|-- Enemy
    Enemy <|-- Draugur
    Enemy <|-- Tilberi
    Enemy <|-- Utilegumadur
    Enemy <|-- Skuggabaldur
    Enemy <|-- Nykur
    Enemy <|-- Skoffin
    Enemy <|-- Skotta
    Enemy <|-- Stufur
    Enemy <|-- Hurdaskellir
    Enemy <|-- Ketkrokur
    Tilberi <|-- Kertasnikir
    Enemy <|-- Boss
    Boss <|-- Natttroll
    Boss <|-- Jolakottur
    Boss <|-- Gryla
```

*Klasarit, framhald: óvinir og Bossar.*

```mermaid
classDiagram
    direction LR
    class Rune
    class StatRune
    class CritRune
    class HailRune
    class NeedRune
    class FrostRune
    class HarvestRune
    class ReviveRune
    class TerrorRune
    class WayfinderRune
    class RuneManager
    class Biome
    class Floor
    class Room
    class FloorGenerator
    class Fov
    class FlowField
    class WaveDirector
    class RunContext
    class Renderer
    class AssetFactory
    class LightMap
    class ParticleSystem
    class PostFX
    class DamageNumbers
    class Button
    class Slider
    class Toggle
    class HUD
    class Minimap
    class Synth
    class AudioManager
    class SaveManager
    class MetaProgression
    class AchievementManager
    class StatsTracker
    Rune <|-- StatRune
    Rune <|-- CritRune
    Rune <|-- HailRune
    Rune <|-- NeedRune
    Rune <|-- FrostRune
    Rune <|-- HarvestRune
    Rune <|-- ReviveRune
    Rune <|-- TerrorRune
    Rune <|-- WayfinderRune
    Floor --> Room
    FloorGenerator --> Floor
    RunContext --> RuneManager
    RuneManager --> Rune
    Renderer --> LightMap
    Renderer --> ParticleSystem
    Renderer --> AssetFactory
    LightMap --> Fov
    AudioManager --> Synth
    HUD --> Minimap
```

*Klasarit, framhald: rúnir, heimur, teikning, viðmót, hljóð og meta.*

### Ábyrgð hvers klasa

Dálkurinn M sýnir í hvaða milestone klasinn verður til (kafli 26). Skrá hvers klasa er í trénu í kafla 19.

| Kjarni (8) | M | Ábyrgð |
|---|---|---|
| `Game` | M1 | Á gluggann, klukkuna og fixed-timestep lykkjuna. Býr til þjónustur og keyrir StateStack. |
| `StateStack` | M1 | Stafli af GameState: push, pop, switch. Uppfærir efsta state og teiknar frá neðsta sýnilega. |
| `InputManager` | M1 | Þýðir lykla og mús í aðgerðir (move, aim, primary, secondary, dash, flare, interact) með 120 ms input buffer. |
| `EventBus` | M4 | Publish/subscribe. Atburðir fara í biðröð og eru afhentir í lok skrefs. |
| `StateMachine` | M4 | Almenn FSM fyrir verur: stöður sem föll, set_state(), tími í stöðu. |
| `ObjectPool` | M4 | Endurnýtir skot, pickups og damage numbers í stað þess að búa til nýja hluti í hverjum ramma. |
| `SpatialHash` | M4 | Grid með 32 px reitum sem finnur nágranna hratt fyrir collision. |
| `Camera` | M1 | Fylgir leikmanni, klemmd við jaðra hæðar, læsist í Boss-sal. Screen shake með trauma. |

| Game states (13) | M | Ábyrgð |
|---|---|---|
| `GameState` | M1 | Abstrakt grunnklasi: enter(), exit(), handle_input(), update(), draw() og flaggið is_overlay. |
| `BootState` ◁ `GameState` | M9 | Býr til öll sprites og hljóð og sýnir hleðslustiku. |
| `MainMenuState` ◁ `GameState` | M1 | Aðalvalmynd og sagan í þremur línum. |
| `HubState` ◁ `GameState` | M8 | Baðstofan: herbergi með Ömmu, vopnakistu og dyrum út í nóttina. |
| `RunState` ◁ `GameState` | M1 | Sjálfur leikurinn. Á RunContext, Floor, Player og öll run-kerfi. |
| `PauseState` ◁ `GameState` | M1 | Pása með stóru korti og rúnalista (overlay). |
| `RuneChoiceState` ◁ `GameState` | M5 | Val á rún af 2 eða 3 spjöldum (overlay). |
| `MerchantState` ◁ `GameState` | M5 | Búð Huldukonunnar (overlay). |
| `GameOverState` ◁ `GameState` | M4 | Yfirlit eftir dauða; leggur silfur inn. |
| `VictoryState` ◁ `GameState` | M7 | Sólarupprás og yfirlit eftir sigur. |
| `SettingsState` ◁ `GameState` | M8 | Stillingar (overlay). |
| `AchievementsState` ◁ `GameState` | M9 | Yfirlit yfir achievements (overlay). |
| `StatsState` ◁ `GameState` | M9 | Tölfræði og run-saga (overlay). |

| Entities og hlutir (14) | M | Ábyrgð |
|---|---|---|
| `Entity` | M1 | Staða, fyrri staða (fyrir interpolation), radíus, sprite, alive. update(), draw() og draw_emissive(). |
| `Actor` ◁ `Entity` | M4 | Líf, take_damage(), knockback, hit flash, stun. |
| `Player` ◁ `Actor` | M1 | Sunna: hreyfing, Dash, Blossi, virkt vopn. Á Lantern (samsetning). |
| `Lantern` | M3 | Lýsi 0–100, bruni, ljósradíus, spend() og gain(). |
| `Projectile` ◁ `Entity` | M4 | Pooled skot: hraði, damage, pierce, eigandi, líftími. |
| `Pickup` ◁ `Entity` | M3 | Lýsisdropi, silfur eða hjarta sem sogast að leikmanni. |
| `Prop` ◁ `Entity` | M2 | Kyrrstæður hlutur sem má nota með E: interact(player). |
| `Brazier` ◁ `Prop` | M3 | Eldstæði: kveikt fyrir 10 lýsi, gefur ljós, getur slokknað. |
| `Barrel` ◁ `Prop` | M3 | Lýsistunna: +30 lýsi, opnuð með E eða brotin með höggi. |
| `Chest` ◁ `Prop` | M5 | Kista með silfri og lýsi. |
| `RuneStone` ◁ `Prop` | M5 | Rúnasteinn: opnar RuneChoiceState með tveimur rúnum. |
| `Npc` ◁ `Prop` | M5 | Huldukonan og Amma: opna búð eða prjónaskjá. |
| `Stairs` ◁ `Prop` | M2 | Stigi niður á næstu hæð; birtist þegar Boss deyr. |
| `Gate` ◁ `Prop` | M2 | Hliðið að Boss-salnum og hurðir bardagaherbergja: lokað eða opið. |

| Óvinir og Bossar (16) | M | Ábyrgð |
|---|---|---|
| `Enemy` ◁ `Actor` | M4 | Grunnur óvina: StateMachine, tölur úr config, er-í-ljósi, Elite-breyting, sameiginlegar stöður (Idle, Chase, Windup, Recover, Stunned). |
| `Draugur` ◁ `Enemy` | M4 | Melee-óvinur sem tekur hálft damage í myrkri. |
| `Tilberi` ◁ `Enemy` | M4 | Stelur lýsi og flýr. |
| `Utilegumadur` ◁ `Enemy` | M4 | Heldur fjarlægð og kastar grjóti. |
| `Skuggabaldur` ◁ `Enemy` | M4 | Ódrepandi vera sem eltir leikmann þegar lýsið er búið. |
| `Nykur` ◁ `Enemy` | M7 | Áhlaup í beina línu, vankast við vegg. |
| `Skoffin` ◁ `Enemy` | M7 | Kyrrstæð skytta með augnaráð. |
| `Skotta` ◁ `Enemy` | M7 | Leggur kuldaský og hverfur. |
| `Stufur` ◁ `Enemy` | M7 | Lítill og hraður, kemur þrír saman. |
| `Hurdaskellir` ◁ `Enemy` | M7 | Tankur með höggbylgju sem slekkur á eldstæðum. |
| `Ketkrokur` ◁ `Enemy` | M7 | Dregur leikmann að sér með krók. |
| `Kertasnikir` ◁ `Tilberi` | M7 | Erfir þjófnaðinn frá Tilbera; slekkur fyrst á eldstæðum. |
| `Boss` ◁ `Enemy` | M6 | Phases eftir HP-þröskuldum, vegið val á patterns, innkoma og ósæranleiki í transition. |
| `Natttroll` ◁ `Boss` | M6 | Nátttröllið: Jarðhögg, Grjótkast, Áhlaup, Öskur og reglan Dagar uppi. |
| `Jolakottur` ◁ `Boss` | M7 | Jólakötturinn: ósýnilegur utan ljóss, stökk-keðjur. |
| `Gryla` ◁ `Boss` | M7 | Grýla: poki, sleifar, Kertasníkir og Myrkrið í Phase 3. |

| Bardagi (6) | M | Ábyrgð |
|---|---|---|
| `Weapon` | M4 | Abstrakt vopn: primary(), secondary(), cooldowns og lýsiskostnaður. |
| `Atgeir` ◁ `Weapon` | M4 | Breið sveifla og kast sem fer í gegnum óvini. |
| `Sax` ◁ `Weapon` | M8 | Þriggja högga combo og hnífakast. |
| `Slongva` ◁ `Weapon` | M8 | Steinar úr fjarlægð og sprengisteinn. |
| `Galdrastafur` ◁ `Weapon` | M8 | Ljósblik sem fyllir lampann og ljósör sem lýsir. |
| `CollisionSystem` | M4 | Hreyfing á móti veggjum og allir árekstrar hvers skrefs. |

| Rúnir (11) | M | Ábyrgð |
|---|---|---|
| `Rune` | M5 | Abstrakt rún: on_acquire(ctx) og áskriftir að EventBus. |
| `StatRune` ◁ `Rune` | M5 | Breytir einni tölu (add, mul eða set). Níu rúnir nota þennan klasa. |
| `CritRune` ◁ `Rune` | M5 | Kaun: crit-líkur. |
| `HailRune` ◁ `Rune` | M5 | Hagall: haglél við Dash. |
| `NeedRune` ◁ `Rune` | M5 | Nauð: bónus við lágt líf. |
| `FrostRune` ◁ `Rune` | M5 | Íss: melee hægir á óvinum. |
| `HarvestRune` ◁ `Rune` | M5 | Ár: læknar í byrjun hæðar. |
| `ReviveRune` ◁ `Rune` | M5 | Maður: lífgar leikmann einu sinni. |
| `TerrorRune` ◁ `Rune` | M5 | Ægishjálmur: óvinir flýja eftir Blossa. |
| `WayfinderRune` ◁ `Rune` | M5 | Vegvísir: sýnir kortið. |
| `RuneManager` | M5 | Dregur tilboð eftir rarity, heldur utan um rúnir runsins og reiknar breyttar tölur. |

| Heimur (8) | M | Ábyrgð |
|---|---|---|
| `Biome` | M2 | Gagnaklasi: litir, ambient, particles, óvinapool, budgets og sérregla. |
| `Floor` | M2 | Tile-grid hæðar, herbergi, tengingar, hvað hefur sést. Forteiknuð gólfmynd. |
| `Room` | M2 | Rétthyrningur, tegund, dyr, eldstæði, staða (óséð, virkt, hreinsað). |
| `FloorGenerator` | M2 | Býr til hæð úr seed: BSP, gangar, dyr, tegundir herbergja, skraut og prófun. |
| `Fov` | M2 | Recursive shadowcasting: hvaða tiles sjást frá einum punkti. |
| `FlowField` | M2 | BFS-fjarlægð frá tile leikmanns yfir alla hæðina; óvinir lesa næsta skref úr því. |
| `WaveDirector` | M4 | Skiptir threat budget í waves og spawnar óvini með telegraph. |
| `RunContext` | M2 | Staða runs: seed, biome, silfur, rúnir, innsigli, tími og tölur fyrir tölfræði. |

| Teikning (6) | M | Ábyrgð |
|---|---|---|
| `Renderer` | M1 | Teiknar lögin 0–7 í réttri röð og skalar heiminn ×2. |
| `AssetFactory` | M1 | Býr til Surface úr hverju sprite-gridi: útlína, speglun, hvít útgáfa, augnalag. Teiknar tiles. |
| `LightMap` | M3 | Lightmap: ambient, öll ljós (ADD), sjónlínumaski, margfaldað yfir heiminn. Svarar is_lit(). |
| `ParticleSystem` | M3 | 2000 agna pool í samsíða listum, teiknað með fill. |
| `PostFX` | M3 | Blossar yfir skjá, fade, vignette við lágt lýsi. |
| `DamageNumbers` | M4 | Pooled tölur sem rísa og dofna. |

| Viðmót (5) | M | Ábyrgð |
|---|---|---|
| `Button` | M1 | Hnappur með fókus og smelli. |
| `Slider` | M8 | Sleði 0–100. |
| `Toggle` | M8 | Rofi af/á. |
| `HUD` | M3 | Hjörtu, lýsismælir, silfur, vopn, rúnir, innsigli og Boss-stika. |
| `Minimap` | M2 | Kort yfir herbergi sem hafa sést; lítið í HUD og stórt í pásu. |

| Hljóð (2) | M | Ábyrgð |
|---|---|---|
| `Synth` | M9 | Býr til hljóðbylgjur úr uppskriftum með array-einingunni (ekkert numpy). |
| `AudioManager` | M9 | Spilar hljóð og drón; fer í null-ham ef mixer bregst. |

| Meta og vistun (4) | M | Ábyrgð |
|---|---|---|
| `SaveManager` | M8 | Les og skrifar save.json á öruggan hátt (temp-skrá og os.replace), með sjálfgildum og version. |
| `MetaProgression` | M8 | Silfur, flíkur Ömmu, opnun vopna og áhrif á byrjunartölur. |
| `AchievementManager` | M9 | Hlustar á EventBus og opnar achievements. |
| `StatsTracker` | M9 | Hlustar á EventBus og safnar heildartölum og run-sögu. |

### Helstu viðmót

| Klasi | Viðmót |
|---|---|
| `GameState` | `is_overlay: bool`, `enter(**kwargs)`, `exit()`, `handle_input(inp)`, `update(dt)`, `draw(surf, alpha)` |
| `StateStack` | `push(state)`, `pop()`, `switch(state)`, `update(dt)`, `draw(surf, alpha)` |
| `Entity` | `pos: Vector2`, `prev_pos`, `radius: float`, `sprite: str`, `alive: bool`, `update(dt)`, `draw(surf, cam, alpha)`, `draw_emissive(surf, cam, alpha)` |
| `Actor` | `hp: int`, `max_hp: int`, `take_damage(amount, source) -> bool`, `apply_knockback(vec)`, `stun(ms)` |
| `Player` | `lantern: Lantern`, `weapon: Weapon`, `dash()`, `flare()`, `interact()`, `iframes_ms: float` |
| `Lantern` | `oil: float`, `radius() -> float`, `spend(cost) -> bool`, `gain(amount, reason)`, `update(dt)` |
| `Enemy` | `fsm: StateMachine`, `threat: int`, `elite: bool`, `lit: bool`, `steer_to(target, dt)`, `has_los(target) -> bool`, `on_flare()` |
| `Boss` | `phase: int`, `invulnerable: bool`, `patterns: dict`, `choose_pattern() -> str`, `start_transition()`, `play_intro()` |
| `Weapon` | `owner: Player`, `primary(pressed, held, dt)`, `secondary(pressed, dt)`, `update(dt)`, `draw_emissive(surf, cam)` |
| `Rune` | `id: str`, `on_acquire(ctx)`, `on_remove(ctx)` |
| `RuneManager` | `offer(count, rng) -> list[str]`, `take(rune_id)`, `has(rune_id) -> bool`, `stat(name, base) -> float` |
| `FloorGenerator` | `generate(run_seed, biome) -> Floor` |
| `Floor` | `tiles: list[list[int]]`, `rooms: list[Room]`, `seen: set`, `is_wall(tx, ty) -> bool`, `room_at(pos) -> Room / None`, `surface: Surface` |
| `Fov` / `FlowField` | `Fov.compute(floor, tx, ty, radius) -> set[tuple]` · `FlowField.compute(floor, tx, ty)`, `FlowField.next_step(tx, ty) -> tuple` |
| `LightMap` | `begin(ambient)`, `add_light(pos, radius, color)`, `apply(surf, visible, seen)`, `is_lit(pos) -> bool` |
| `WaveDirector` | `start(room, budget, rng)`, `update(dt)`, `cleared: bool` |
| `EventBus` | `subscribe(event, fn)`, `emit(event, **data)`, `flush()` |
| `SaveManager` | `load() -> dict`, `save(data)` |
| `AudioManager` | `enabled: bool`, `play(sound_id)`, `set_music(loop_id)` |
| `AssetFactory` | `sprite(name, flip=False, white=False, eyes=False, elite=False) -> Surface`, `floor_surface(floor, biome) -> Surface` |

### Atburðir á EventBus

`emit()` setur atburð í biðröð; `flush()` í lok hvers skrefs afhendir þá í þeirri röð sem þeir voru sendir. Þannig breytist ekkert í miðri uppfærslu.

| Atburður | Gögn | Sendandi | Hlustendur |
|---|---|---|---|
| `run_started` | `weapon, seed` | `RunState` | StatsTracker |
| `floor_entered` | `biome` | `RunState` | AudioManager, RuneManager (Ár), Minimap |
| `room_entered` | `room_type, index` | `RunState` | WaveDirector, Minimap |
| `room_cleared` | `index, seals` | `WaveDirector` | RunState (hurðir, hlið), HUD, AudioManager |
| `enemy_killed` | `enemy_id, elite, lit, had_loot, pos` | `Enemy` | RunContext (silfur), StatsTracker, AchievementManager |
| `damage_dealt` | `amount, crit, source` | `CollisionSystem` | DamageNumbers, StatsTracker |
| `player_hit` | `amount, source_id` | `Player` | Camera, PostFX, AudioManager, StatsTracker |
| `iframe_dodge` | `source_id` | `CollisionSystem` | StatsTracker, AchievementManager |
| `oil_changed` | `oil, delta, reason` | `Lantern` | HUD, LightMap, RunState (Skuggabaldur) |
| `brazier_changed` | `pos, lit` | `Brazier` | LightMap, Boss, AchievementManager, StatsTracker |
| `flare_used` | `pos` | `Player` | Enemy (stun), RuneManager (Ægishjálmur), PostFX |
| `rune_taken` | `rune_id` | `RuneManager` | HUD, RunContext, AchievementManager |
| `boss_phase` | `boss_id, phase` | `Boss` | Camera, PostFX, AudioManager |
| `boss_defeated` | `boss_id, no_hit, oil_left` | `Boss` | MetaProgression, AchievementManager, StatsTracker |
| `player_died` | `source_id` | `Player` | RunState |
| `run_ended` | `result, time_s, silver, biome` | `RunState` | MetaProgression, StatsTracker, AchievementManager, SaveManager |
| `purchase` | `kind, id, cost` | `MetaProgression` | AchievementManager, SaveManager |
| `achievement_unlocked` | `achievement_id` | `AchievementManager` | HUD (toast), AudioManager, SaveManager |

## 21. Game state machine

Leikurinn er stafli af game states (`StateStack`). `switch` skiptir efsta state út, `push` leggur overlay ofan á (state undir frýs en er teiknað áfram) og `pop` tekur það af. Aðeins efsta state fær inntak og `update()`.

```mermaid
flowchart LR
    Boot["BootState"] --> Menu["MainMenuState"]
    Menu -- "Byrja" --> Hub["HubState"]
    Hub -- "dyrnar" --> Run["RunState"]
    Run -- "líf = 0" --> Over["GameOverState"]
    Run -- "Grýla deyr" --> Win["VictoryState"]
    Over --> Hub
    Win --> Hub
    Run -. "Esc (push)" .-> Pause(["PauseState"])
    Run -. "rúnasteinn, Boss deyr (push)" .-> Rune(["RuneChoiceState"])
    Run -. "Huldukonan (push)" .-> Shop(["MerchantState"])
    Menu -. "push" .-> Set(["SettingsState"])
    Menu -. "push" .-> Ach(["AchievementsState"])
    Menu -. "push" .-> Sta(["StatsState"])
    Pause -. "push" .-> Set
    Pause -- "Hætta í runi" --> Hub
```

*Mynd 31: Game states og skipti milli þeirra. Brotnir kassar eru overlay sem er lagt ofan á (push) og tekið af (pop).*

| State | Overlay | Hlutverk | Getur farið í |
|---|---|---|---|
| `BootState` | nei | Býr til sprites og hljóð; hleðslustika | MainMenuState |
| `MainMenuState` | nei | Aðalvalmynd | HubState, SettingsState, AchievementsState, StatsState, hætta |
| `HubState` | nei | Baðstofan: Amma, vopnakista, dyr | RunState, MainMenuState |
| `RunState` | nei | Runið sjálft | PauseState, RuneChoiceState, MerchantState, GameOverState, VictoryState |
| `PauseState` | já | Frystir RunState; kort og rúnir | RunState, SettingsState, HubState, MainMenuState |
| `RuneChoiceState` | já | 2 eða 3 spjöld; frystir RunState | RunState |
| `MerchantState` | já | Búð Huldukonunnar; frystir RunState | RunState |
| `GameOverState` | nei | Yfirlit; sendir run_ended (silfur lagt inn) | HubState, MainMenuState |
| `VictoryState` | nei | Sólarupprás og yfirlit; sendir run_ended | HubState, MainMenuState |
| `SettingsState` | já | Stillingar; vistast þegar skjánum er lokað | state-ið undir (pop) |
| `AchievementsState` | já | 16 spjöld í 4 × 4 neti | state-ið undir (pop) |
| `StatsState` | já | Heildartölur og síðustu 20 runs | state-ið undir (pop) |

Ef leiknum er lokað í miðju runi endar runið sem „abandoned“ og silfrið er lagt inn áður en forritið hættir. Run er ekki vistað í miðjum klíðum: run tekur 15–20 mínútur og roguelike á að klárast í einni setu.

## 22. Game loop

Leikurinn notar **fixed timestep**: rökfræðin er alltaf uppfærð í skrefum af `FIXED_DT = 1/60 s`, óháð því hvað ramminn tók langan tíma. Það gerir hreyfingu, cooldowns og árekstra eins á öllum vélum og prófanlega í pytest.

- Rammatími er klemmdur við 0.25 s (t.d. ef glugginn er dreginn til).
- Mest 5 skref eru tekin per ramma; afgangi er hent svo leikurinn lendi ekki í spíral.
- `time_scale` er 1, nema 0 í hit stop og 0.3–0.5 í slow motion. Particles, screen shake og UI nota óskalaðan tíma.
- Teiknað er með `alpha`: staða veru á skjá er `prev_pos + (pos − prev_pos) × alpha`.
- Glugginn: `pygame.display.set_mode((1280, 720), pygame.SCALED, vsync=1)`. Ef vsync fæst ekki (`pygame.error`) er reynt aftur með `vsync=0`. F11 kallar á `pygame.display.toggle_fullscreen()`.
- Heimurinn er teiknaður í 640 × 360 Surface og skalaður í 1280 × 720 með `pygame.transform.scale`; UI er teiknað beint í 1280 × 720 ofan á.

**Röð í `RunState.update(dt)`**

| # | Skref | Hvað gerist |
|---|---|---|
| 1 | Input | InputManager breytir lyklum og mús í aðgerðir; buffer telur niður. |
| 2 | Player | Hreyfing, Dash, árásir, Blossi, notkun (E). Lantern brennur. |
| 3 | Enemies og Boss | StateMachine hverrar veru; er-í-ljósi uppfært; WaveDirector spawnar. |
| 4 | Projectiles | Færð með swept test; líftími. |
| 5 | Collision | CollisionSystem: veggir, árásir á móti verum, skot, pickups. |
| 6 | Props og pickups | Eldstæði, tunnur, segull pickups. |
| 7 | Fov og FlowField | Aðeins endurreiknað ef Sunna fór á nýtt tile. |
| 8 | Particles, Camera, PostFX | Halda áfram í hit stop. |
| 9 | EventBus.flush() | Atburðir afhentir í þeirri röð sem þeir voru sendir. |
| 10 | Hreinsun | Dauðar verur fjarlægðar; pooled hlutum skilað. |

```mermaid
flowchart TD
    A["frame_dt = clock.tick(60) / 1000<br/>(klemmt við 0.25 s)"] --> B["Lesa events, uppfæra InputManager"]
    B --> C["accumulator += frame_dt × time_scale"]
    C --> D{"accumulator ≥ FIXED_DT<br/>og skref < 5?"}
    D -- já --> E["state.update(FIXED_DT)<br/>accumulator −= FIXED_DT"]
    E --> D
    D -- nei --> G["alpha = accumulator / FIXED_DT"]
    G --> H["state.draw(alpha): lög 0–7"]
    H --> I["pygame.display.flip()"]
    I --> A
```

*Mynd 32: Game loop með fixed timestep.*

## 23. config.py

Öll föst gildi leiksins eru í `solhvorf/config.py`: 819 línur. Skráin hér að neðan er mynduð úr sömu gögnum og allar töflur skjalsins og er gild Python-skrá sem á að afrita óbreytta. Enginn annar kóði má innihalda tölur sem stýra spilun, útliti eða tímasetningum. Fernt er gögn utan config: íslenskur texti (`strings.py`), sprite-grid (`sprites.py`, kafli 15), hljóðuppskriftir (`audio/sounds.py`, eftir töflunum í kafla 17) og rammar UI-eininga (`ui/layout.py`, eftir töflunum í kafla 14).

```python
"""SÓLHVÖRF: öll föst gildi leiksins.

Engin tala er harðkóðuð annars staðar í kóðanum.
Einingar: px, px/s, ms og gráður nema annað sé
tekið fram. Hnit eru í heims-px (640 × 360 sýn)
nema í UI (1280 × 720). Texti er í strings.py
og sprites í sprites.py."""

# ── Almennt ────────────────────────────────────────
TITLE = "SÓLHVÖRF"
VERSION = "1.0"
DEBUG = False
SAVE_PATH = "save/save.json"
SAVE_VERSION = 1
RUN_HISTORY_MAX = 20

# ── Skjár og lykkja ────────────────────────────────
WINDOW = (1280, 720)
VIEW = (640, 360)
SCALE = 2
FPS = 60
FIXED_DT = 1 / 60
MAX_STEPS_PER_FRAME = 5
MAX_FRAME_DT = 0.25

# ── Heimur og kortagerð ────────────────────────────
TILE = 16
WORLD = {
    "floor_w": 80, "floor_h": 48, "rooms": 10,
    "room_min": (11, 8), "room_max": (20, 13),
    "leaf_min": (15, 12), "hall": (26, 16),
    "corridor_w": 2, "door_w": 2, "max_tries": 200,
    "fallback_seed": 20261221, "pillars": (1, 4),
    "barrels": (3, 4),
    "brazier_count": {
        "start": 1, "combat": 2, "elite": 2,
        "chest": 1, "rune": 1, "merchant": 1,
        "boss": 4,
    },
    "min_start_boss_rooms": 3, "fov_tiles": 12,
}
SEED_MIX = (1000003, 10007, 4294967296)
ROOM_TYPES = [
    "start", "combat", "elite", "chest", "rune",
    "merchant", "boss",
]
BIOMES = {
    "hraun": {
        "boss": "natttroll", "floor": "#544C63",
        "floor2": "#4B4459", "wall": "#75698A",
        "edge": "#3A3348", "accent": "#F08A3C",
        "ambient": (74, 66, 98),
        "particle_color": "#FFA046", "prelit": 1,
        "crack_one_in": 41, "crack_light": 20,
        "crack_damage": 1, "crack_grace_ms": 600,
    },
    "is": {
        "boss": "jolakottur", "floor": "#4F7EA6",
        "floor2": "#46739A", "wall": "#8FC3DC",
        "edge": "#2F5878", "accent": "#7FD3E8",
        "ambient": (58, 78, 106),
        "particle_color": "#E6F5FF", "prelit": 1,
        "ice_block": (5, 4), "ice_mod": 3,
        "ice_accel": 0.1,
    },
    "hellir": {
        "boss": "gryla", "floor": "#4D5A52",
        "floor2": "#455148", "wall": "#6F7F72",
        "edge": "#323C35", "accent": "#5FBF7A",
        "ambient": (58, 72, 62),
        "particle_color": "#969F96", "prelit": 0,
    },
}

# ── Leikmaður, lampi, Blossi ───────────────────────
PLAYER = {
    "max_hp": 6, "hp_cap": 10, "speed": 90,
    "radius": 5, "iframes_ms": 800,
    "hurt_knockback_px": 14, "dash_distance": 64,
    "dash_ms": 160, "dash_iframes_ms": 180,
    "dash_cooldown_ms": 900, "input_buffer_ms": 120,
    "pickup_radius": 14, "magnet_radius": 40,
    "magnet_speed": 240, "interact_radius": 22,
    "ice_accel": 0.1, "lava_grace_ms": 600,
}
LAMP = {
    "max_oil": 100, "start_oil": 100,
    "drain_per_s": 0.4, "radius_min": 40,
    "radius_max": 120, "low_oil": 20,
    "flicker_px": 2, "flicker_ms": 100,
    "melee_gain": 1, "drop_chance": 0.2,
    "drop_oil": 6, "barrel_oil": 30,
    "brazier_cost": 10, "brazier_radius": 64,
    "dark_speed_mult": 1.25, "shadow_delay_ms": 8000,
    "color": (255, 196, 124),
    "brazier_color": (255, 150, 90),
}
FLARE = {
    "cost": 25, "radius": 80, "stun_ms": 1500,
    "cooldown_ms": 3000, "light_ms": 400,
    "draugur_damage": 10, "blind_ms": 4000,
    "shadow_flee_ms": 6000, "reveal_ms": 3000,
    "color": (255, 240, 200),
}

# ── Vopn ───────────────────────────────────────────
WEAPONS = {
    "atgeir": {
        "cls": "Atgeir", "cost": 0, "requires": None,
        "lmb": {
            "damage": 12, "interval_ms": 420,
            "arc": 110, "range": 30,
            "knockback_px": 10, "oil": 1,
        },
        "rmb": {
            "damage": 20, "cost": 8, "speed": 260,
            "range": 220, "pierce": 99, "radius": 4,
            "cooldown_ms": 900,
        },
    },
    "sax": {
        "cls": "Sax", "cost": 150, "requires": None,
        "lmb": {
            "damage": [8, 8, 14], "interval_ms": 240,
            "combo_window_ms": 500, "arc": 80,
            "range": 22, "knockback_px": 4, "oil": 1,
        },
        "rmb": {
            "damage": 7, "cost": 6, "count": 3,
            "spread": 24, "speed": 300, "range": 160,
            "pierce": 1, "radius": 3,
            "cooldown_ms": 600,
        },
        "dash_cooldown_mult": 0.8,
    },
    "slongva": {
        "cls": "Slongva", "cost": 250,
        "requires": "natttroll",
        "lmb": {
            "damage": 9, "interval_ms": 380,
            "speed": 280, "range": 190, "pierce": 1,
            "radius": 3, "oil": 0,
        },
        "rmb": {
            "damage": 26, "cost": 12, "speed": 240,
            "range": 200, "blast_radius": 28,
            "light_ms": 1000, "radius": 4,
            "cooldown_ms": 1200,
        },
        "drop_chance": 0.3,
    },
    "stafur": {
        "cls": "Galdrastafur", "cost": 350,
        "requires": "jolakottur",
        "lmb": {
            "damage": 7, "interval_ms": 300,
            "arc": 60, "range": 36,
            "knockback_px": 2, "oil": 2,
        },
        "rmb": {
            "damage": 24, "cost": 10, "speed": 200,
            "range": 240, "pierce": 3, "radius": 4,
            "light_radius": 30, "cooldown_ms": 800,
        },
        "flare_discount": 5,
    },
}

# ── Rúnir ──────────────────────────────────────────
RARITY_WEIGHTS = {
    "common": 60, "rare": 30, "mighty": 10,
}
RARITY_COLORS = {
    "common": "#B9BED0", "rare": "#7FD3E8",
    "mighty": "#FFD166",
}
RUNES = {
    "fe": {
        "cls": "StatRune", "rarity": "common",
        "stat": "silver_mult", "add": 0.5,
    },
    "ur": {
        "cls": "StatRune", "rarity": "common",
        "stat": "drain_mult", "mul": 0.8,
    },
    "thurs": {
        "cls": "StatRune", "rarity": "rare",
        "stat": "max_hp", "add": 2, "heal": 2,
    },
    "oss": {
        "cls": "StatRune", "rarity": "common",
        "stat": "flare_cost", "set": 15,
    },
    "reid": {
        "cls": "StatRune", "rarity": "common",
        "stat": "speed_mult", "add": 0.12,
    },
    "kaun": {
        "cls": "CritRune", "rarity": "rare",
        "chance": 0.2,
    },
    "hagall": {
        "cls": "HailRune", "rarity": "rare",
        "damage": 12, "radius": 24,
    },
    "naud": {
        "cls": "NeedRune", "rarity": "rare", "hp": 2,
        "damage": 0.3, "speed": 0.15,
    },
    "iss": {
        "cls": "FrostRune", "rarity": "common",
        "slow": 0.3, "ms": 1500,
    },
    "ar": {
        "cls": "HarvestRune", "rarity": "common",
        "heal": 2,
    },
    "sol": {
        "cls": "StatRune", "rarity": "common",
        "stat": "light_mult", "add": 0.2,
    },
    "tyr": {
        "cls": "StatRune", "rarity": "rare",
        "stat": "melee_bonus", "add": 0.2,
    },
    "bjarkan": {
        "cls": "StatRune", "rarity": "common",
        "stat": "barrel_oil", "set": 45,
    },
    "madur": {
        "cls": "ReviveRune", "rarity": "mighty",
        "hp": 4,
    },
    "logur": {
        "cls": "StatRune", "rarity": "common",
        "stat": "dash_cd_mult", "mul": 0.7,
    },
    "yr": {
        "cls": "StatRune", "rarity": "rare",
        "stat": "special_cost_mult", "mul": 0.7,
        "proj_speed": 0.25,
    },
    "aegishjalmur": {
        "cls": "TerrorRune", "rarity": "mighty",
        "flee_ms": 3000, "cooldown_ms": 2000,
    },
    "vegvisir": {
        "cls": "WayfinderRune", "rarity": "mighty",
    },
}
RUNE_OFFERS = {
    "boss": 3, "rune_stone": 2, "merchant": 1,
}
RUNE_GLYPHS = {
    "fe": [(1, 0, 1, 6), (1, 2, 4, 0), (1, 4, 4, 2)],
    "ur": [(1, 6, 1, 0), (1, 0, 4, 3), (4, 3, 4, 6)],
    "thurs": [
        (1, 0, 1, 6), (1, 2, 4, 3.5), (4, 3.5, 1, 5),
    ],
    "oss": [
        (2, 0, 2, 6), (0, 3, 4, 1), (0, 5, 4, 3),
    ],
    "reid": [
        (1, 0, 1, 6), (1, 0, 4, 1.5), (4, 1.5, 1, 3),
        (1, 3, 4, 6),
    ],
    "kaun": [(1, 0, 1, 6), (1, 3, 4, 0)],
    "hagall": [
        (2, 0, 2, 6), (0, 1.5, 4, 4.5),
        (4, 1.5, 0, 4.5),
    ],
    "naud": [(2, 0, 2, 6), (0.5, 2, 3.5, 4)],
    "iss": [(2, 0, 2, 6)],
    "ar": [(2, 0, 2, 6), (0.5, 4, 3.5, 2)],
    "sol": [
        (3, 0, 1, 2.5), (1, 2.5, 3, 3.5),
        (3, 3.5, 1, 6),
    ],
    "tyr": [
        (2, 0, 2, 6), (2, 0, 0, 2.5), (2, 0, 4, 2.5),
    ],
    "bjarkan": [
        (1, 0, 1, 6), (1, 0, 4, 1.5), (4, 1.5, 1, 3),
        (1, 3, 4, 4.5), (4, 4.5, 1, 6),
    ],
    "madur": [
        (2, 0, 2, 6), (2, 3, 0, 0), (2, 3, 4, 0),
    ],
    "logur": [(1, 0, 1, 6), (1, 0, 4, 2.5)],
    "yr": [(2, 0, 2, 6), (2, 3, 0, 6), (2, 3, 4, 6)],
    "aegishjalmur": [
        (2, 0, 2, 6), (0, 3, 4, 3), (0.5, 1, 3.5, 5),
        (3.5, 1, 0.5, 5), (1.3, 0.4, 2.7, 0.4),
        (1.3, 5.6, 2.7, 5.6), (0.2, 2.3, 0.2, 3.7),
        (3.8, 2.3, 3.8, 3.7),
    ],
    "vegvisir": [
        (2, 0, 2, 6), (0, 3, 4, 3), (0.5, 1, 3.5, 5),
        (3.5, 1, 0.5, 5), (1.3, 0.4, 2.7, 0.4),
        (0.2, 2.3, 0.2, 3.7), (2, 6, 1.3, 5.3),
        (2, 6, 2.7, 5.3), (4, 3, 3.4, 2.4),
        (4, 3, 3.4, 3.6),
    ],
}

# ── Meta progression og verð ───────────────────────
GARMENTS = {
    "vettlingar": {
        "costs": [40, 90, 160],
        "stat": "damage_bonus", "add": 0.04,
    },
    "hufa": {
        "costs": [40, 90, 160], "stat": "drain_mult",
        "add": -0.05,
    },
    "skor": {
        "costs": [40, 90, 160],
        "stat": "dash_cd_mult", "add": -0.05,
    },
    "sokkar": {
        "costs": [30, 70, 130], "stat": "speed_mult",
        "add": 0.03,
    },
    "trefill": {
        "costs": [30, 70, 130],
        "stat": "silver_mult", "add": 0.1,
    },
    "peysa": {
        "costs": [120, 260], "stat": "max_hp",
        "add": 1,
    },
}
MERCHANT = {
    "flask": {"cost": 20, "oil": 40},
    "heart": {"cost": 30, "hp": 2},
    "rune": {"cost": 60},
}
CHEST = {"silver": (20, 30), "oil": 20}
SILVER = {
    "elite": 15, "boss": [40, 60, 80],
    "kept_on_death": 1.0, "kept_on_victory": 1.0,
    "victory_bonus": 50,
}
HUB = {
    "size_tiles": (20, 12), "player_spawn": (10, 9),
    "amma": (4, 4), "weapon_chest": (15, 4),
    "door": (10, 1), "hearth": (10, 6),
    "interact_radius": 22,
}

# ── Óvinir ─────────────────────────────────────────
ENEMIES = {
    "draugur": {
        "cls": "Draugur", "biome": 1, "hp": 24,
        "speed": 48, "damage": 1, "radius": 6,
        "threat": 1, "silver": (1, 2), "size": 16,
        "windup_ms": 350, "hit_range": 18,
        "recover_ms": 500, "dark_damage_mult": 0.5,
    },
    "tilberi": {
        "cls": "Tilberi", "biome": 1, "hp": 12,
        "speed": 110, "damage": 0, "radius": 5,
        "threat": 1, "silver": (2, 3), "size": 16,
        "steal_oil": 15, "flee_ms": 6000,
        "refund_oil": 20, "flee_speed": 125,
    },
    "utilegumadur": {
        "cls": "Utilegumadur", "biome": 1, "hp": 30,
        "speed": 55, "damage": 1, "radius": 6,
        "threat": 2, "silver": (2, 3), "size": 16,
        "range_min": 90, "range_max": 140,
        "windup_ms": 600, "lock_ms": 450,
        "proj_speed": 200, "proj_range": 260,
        "cooldown_ms": 1800, "flee_dist": 50,
    },
    "nykur": {
        "cls": "Nykur", "biome": 2, "hp": 60,
        "speed": 45, "damage": 2, "radius": 9,
        "threat": 3, "silver": (4, 6), "size": 24,
        "windup_ms": 600, "charge_speed": 280,
        "stun_ms": 1200, "stun_damage_mult": 2.0,
        "trigger_dist": 150,
    },
    "skoffin": {
        "cls": "Skoffin", "biome": 2, "hp": 30,
        "speed": 0, "damage": 1, "radius": 6,
        "threat": 2, "silver": (2, 4), "size": 16,
        "windup_ms": 900, "lock_ms": 600,
        "beam_range": 220, "beam_width": 6,
        "cooldown_ms": 2200, "sight": 240,
    },
    "skotta": {
        "cls": "Skotta", "biome": 2, "hp": 36,
        "speed": 60, "damage": 0, "radius": 6,
        "threat": 3, "silver": (3, 5), "size": 16,
        "range_min": 100, "range_max": 160,
        "windup_ms": 700, "cloud_radius": 36,
        "cloud_ms": 4000, "cloud_drain": 6,
        "cloud_slow": 0.2, "cooldown_ms": 3500,
        "blink_trigger": 60, "blink_dist": 140,
        "blink_cd_ms": 4000,
    },
    "stufur": {
        "cls": "Stufur", "biome": 3, "hp": 10,
        "speed": 120, "damage": 1, "radius": 4,
        "threat": 2, "silver": (1, 1), "size": 16,
        "group": 3, "windup_ms": 250,
        "hit_range": 12, "recover_ms": 400,
        "zigzag_px": 20, "zigzag_ms": 500,
    },
    "hurdaskellir": {
        "cls": "Hurdaskellir", "biome": 3, "hp": 110,
        "speed": 38, "damage": 2, "radius": 9,
        "threat": 4, "silver": (6, 8), "size": 24,
        "windup_ms": 800, "wave_radius": 56,
        "wave_ms": 300, "snuff_radius": 80,
        "recover_ms": 1000, "trigger_dist": 44,
    },
    "ketkrokur": {
        "cls": "Ketkrokur", "biome": 3, "hp": 50,
        "speed": 50, "damage": 1, "radius": 6,
        "threat": 3, "silver": (3, 5), "size": 16,
        "windup_ms": 700, "hook_range": 150,
        "hook_speed": 320, "pull_speed": 260,
        "root_ms": 400, "swing_windup_ms": 300,
        "cooldown_ms": 3000,
    },
    "skuggabaldur": {
        "cls": "Skuggabaldur", "hp": None,
        "speed": 70, "damage": 2, "radius": 6,
        "size": 16, "spawn_dist": 160,
        "hit_cooldown_ms": 1500,
    },
    "kertasnikir": {
        "cls": "Kertasnikir", "hp": 20, "speed": 115,
        "damage": 0, "radius": 5, "size": 16,
        "snuff_ms": 2000, "steal_oil": 15,
        "death_oil": 10,
    },
}
ELITE = {
    "hp_mult": 2.2, "size_mult": 1.25,
    "damage_add": 0, "silver": 15,
    "heart_drop": True, "outline": "#FFD166",
    "names": {
        1: ("draugur", "Móri"),
        2: ("nykur", "Vatnanykur"),
        3: ("hurdaskellir", "Leppalúði"),
    },
}
BIOME_HP_STEP = 1.4
WAVES = {
    "budgets": {
        1: [6, 7, 8, 9], 2: [10, 11, 12, 13],
        3: [14, 15, 16, 17],
    },
    "elite_budget": {1: 4, 2: 6, 3: 8},
    "pools": {
        1: {
            "draugur": 5, "tilberi": 2,
            "utilegumadur": 3,
        },
        2: {
            "nykur": 3, "skoffin": 3, "skotta": 2,
            "draugur": 2, "tilberi": 1,
        },
        3: {
            "stufur": 3, "hurdaskellir": 2,
            "ketkrokur": 3, "skoffin": 1,
            "skotta": 1, "utilegumadur": 1,
        },
    },
    "caps": {
        "tilberi": 2, "utilegumadur": 3, "nykur": 2,
        "skoffin": 2, "skotta": 2, "stufur": 6,
        "hurdaskellir": 2, "ketkrokur": 2,
    },
    "split_at": 10, "split": (0.6, 0.4),
    "max_alive": 14, "telegraph_ms": 800,
    "min_spawn_dist": 96, "next_wave_alive": 2,
    "next_wave_timeout_ms": 12000,
    "reward_chance": 0.3,
}

# ── Bossar ─────────────────────────────────────────
BOSSES = {
    "natttroll": {
        "cls": "Natttroll", "biome": 1, "hp": 900,
        "radius": 18, "speed": 40,
        "thresholds": (0.6, 0.25), "intro_ms": 3200,
        "transition_ms": 1500, "death_ms": 2500,
        "idle_ms": [800, 800, 400],
        "speed_mult": [1.0, 1.0, 1.25],
        "patterns": {
            "slam": {
                "tele": 700, "active": 150,
                "recover": 900, "damage": 2,
                "radius": 40, "double_gap_ms": 400,
            },
            "boulders": {
                "tele": 800, "active": 400,
                "recover": 700, "damage": 1,
                "count": [3, 3, 6], "radius": 20,
                "spread": (60, 120),
            },
            "charge": {
                "tele": 600, "active": 1200,
                "recover": 1500, "damage": 2,
                "speed": 240, "width": 36,
                "daybreak_mult": 2.0,
                "daybreak_extra_ms": 1000,
            },
            "roar": {
                "tele": 500, "active": 300,
                "recover": 600, "damage": 0,
                "push_px": 40,
            },
        },
        "weights": [
            {"slam": 4, "boulders": 3, "charge": 3},
            {
                "slam": 4, "boulders": 3,
                "charge": 3, "roar": 1,
            },
            {
                "slam": 4, "boulders": 4,
                "charge": 4, "roar": 1,
            },
        ],
    },
    "jolakottur": {
        "cls": "Jolakottur", "biome": 2, "hp": 1250,
        "radius": 14, "speed": 120,
        "thresholds": (0.6, 0.25), "intro_ms": 3600,
        "transition_ms": 1500, "death_ms": 2500,
        "idle_ms": [900, 700, 500],
        "speed_mult": [1.0, 1.1, 1.2],
        "patterns": {
            "pounce": {
                "tele": 500, "active": 350,
                "recover": 1000, "damage": 2,
                "dist": 160, "chain": [1, 3, 4],
                "chain_gap_ms": 400,
                "chain_recover_ms": 1600,
                "lit_recover_extra_ms": 400,
            },
            "claw": {
                "tele": 400, "active": 200,
                "recover": 700, "damage": 1,
                "range": 44, "arcs": 3, "arc": 60,
            },
            "hiss": {
                "tele": 700, "active": 1200,
                "recover": 800, "damage": 1,
                "arc": 50, "range": 120, "slow": 0.4,
                "slow_ms": 2000, "drain_mult": 2.0,
            },
            "snuff": {
                "tele": 600, "active": 300,
                "recover": 900, "damage": 0,
                "cooldown_ms": 12000,
            },
        },
        "weights": [
            {"pounce": 5, "claw": 3},
            {"pounce": 5, "claw": 3, "hiss": 2},
            {
                "pounce": 5, "claw": 3, "hiss": 2,
                "snuff": 2,
            },
        ],
    },
    "gryla": {
        "cls": "Gryla", "biome": 3, "hp": 1750,
        "radius": 18, "speed": 45,
        "thresholds": (0.66, 0.33), "intro_ms": 4500,
        "transition_ms": 2000, "death_ms": 3500,
        "idle_ms": [900, 700, 600],
        "speed_mult": [1.0, 1.0, 1.1],
        "patterns": {
            "sack": {
                "tele": 600, "active": 200,
                "recover": 800, "damage": 2,
                "arc": 140, "range": 52,
            },
            "ladles": {
                "tele": 500, "active": 300,
                "recover": 600, "damage": 1,
                "count": [3, 5, 5],
                "spread": [40, 80, 80], "speed": 140,
                "range": 320,
            },
            "stomp": {
                "tele": 700, "active": 1300,
                "recover": 700, "damage": 1,
                "speed": 90, "max_radius": 120,
                "thickness": 6,
            },
            "summon": {
                "tele": 800, "active": 200,
                "recover": 500, "damage": 0,
                "count": 2, "max_alive": 4,
                "cooldown_ms": 10000,
            },
            "darkness": {
                "tele": 1000, "active": 0,
                "recover": 0, "damage": 0,
                "light_mult": 0.5,
                "snuff_every_ms": 14000,
                "stun_ms": 6000,
                "stun_damage_mult": 2.0,
            },
        },
        "weights": [
            {"sack": 4, "ladles": 3},
            {
                "sack": 4, "ladles": 3, "stomp": 2,
                "summon": 2,
            },
            {
                "sack": 4, "ladles": 3, "stomp": 3,
                "summon": 2,
            },
        ],
    },
}
HALL_BARREL_S = {
    "natttroll": 30, "jolakottur": 30, "gryla": 20,
}

# ── Game feel ──────────────────────────────────────
SHAKE = {
    "max_offset_px": 6, "decay_per_s": 1.8,
    "freq_hz": 28,
}
FEEL = {
    "Melee-högg lendir": {
        "hit_stop_ms": 40, "trauma": 0.12,
        "particles": "hit", "sound": "hit",
    },
    "Crit": {
        "hit_stop_ms": 70, "trauma": 0.2,
        "particles": "crit", "sound": "crit",
    },
    "Óvinur deyr": {
        "hit_stop_ms": 0, "trauma": 0.15,
        "particles": "death", "sound": "enemy_die",
    },
    "Elite deyr": {
        "hit_stop_ms": 100, "trauma": 0.35,
        "particles": "death_big",
        "sound": "explosion",
    },
    "Leikmaður meiðist": {
        "hit_stop_ms": 90, "trauma": 0.45,
        "particles": "hurt", "sound": "player_hurt",
    },
    "Dash": {
        "hit_stop_ms": 0, "trauma": 0.0,
        "particles": "dash", "sound": "dash",
    },
    "Blossi": {
        "hit_stop_ms": 60, "trauma": 0.3,
        "particles": "flare", "sound": "flare",
    },
    "Eldstæði kviknar": {
        "hit_stop_ms": 0, "trauma": 0.05,
        "particles": "ignite", "sound": "ignite",
    },
    "Nátttröll dagar uppi": {
        "hit_stop_ms": 120, "trauma": 0.5,
        "particles": "petrify", "sound": "petrify",
    },
    "Boss skiptir um phase": {
        "hit_stop_ms": 250, "trauma": 0.6,
        "particles": "death_big",
        "sound": "boss_phase",
    },
    "Boss deyr": {
        "hit_stop_ms": 600, "trauma": 0.8,
        "particles": "boss_death",
        "sound": "boss_die",
    },
}
SLOWMO = {
    "boss_kill_scale": 0.3, "boss_kill_ms": 1200,
    "revive_scale": 0.5, "revive_ms": 600,
}
DMG_NUM = {
    "size": 14, "crit_size": 20, "rise_px": 20,
    "life_ms": 600, "pool": 40,
}
PARTICLES = {
    "hit": {
        "count": 6, "speed": (60, 130),
        "life_ms": (160, 300), "size": 2,
    },
    "crit": {
        "count": 12, "speed": (90, 180),
        "life_ms": (220, 420), "size": 2,
    },
    "death": {
        "count": 16, "speed": (40, 150),
        "life_ms": (300, 600), "size": 2,
    },
    "death_big": {
        "count": 36, "speed": (50, 190),
        "life_ms": (400, 800), "size": 3,
    },
    "dash": {
        "count": 8, "speed": (20, 60),
        "life_ms": (200, 350), "size": 2,
    },
    "flare": {
        "count": 40, "speed": (120, 260),
        "life_ms": (250, 500), "size": 2,
    },
    "ember": {
        "count": "10/s", "speed": (5, 20),
        "life_ms": (400, 900), "size": 1,
    },
    "brazier": {
        "count": "8/s", "speed": (5, 15),
        "life_ms": (500, 900), "size": 1,
    },
    "hurt": {
        "count": 14, "speed": (70, 160),
        "life_ms": (300, 500), "size": 2,
    },
    "ignite": {
        "count": 20, "speed": (30, 110),
        "life_ms": (300, 600), "size": 2,
    },
    "petrify": {
        "count": 30, "speed": (20, 80),
        "life_ms": (500, 900), "size": 2,
    },
    "pickup": {
        "count": 6, "speed": (30, 80),
        "life_ms": (200, 350), "size": 1,
    },
    "boss_death": {
        "count": 150, "speed": (30, 260),
        "life_ms": (600, 1600), "size": 3,
    },
    "ambient": {
        "count": "12/s", "speed": (8, 20),
        "life_ms": (2000, 4000), "size": 1,
    },
}
POOLS = {
    "projectiles": 256, "particles": 2000,
    "damage_numbers": 40, "pickups": 64,
}
TIMING = {
    "hit_flash_ms": 60, "death_fade_ms": 200,
    "room_banner_ms": 1200, "door_lock_ms": 150,
    "low_oil_blink_hz": 3, "pickup_life_ms": 10000,
    "stair_fade_ms": 800, "hint_ms": 4000,
    "game_over_fade_ms": 1500,
    "telegraph_blink_hz": 8,
}

# ── Viðmót ─────────────────────────────────────────
FONT_SIZES = [16, 18, 22, 24, 28, 36, 44, 72, 120]
UI = {
    "margin": 32, "button": (320, 52),
    "focus": "#FFD166", "panel": "#12141D",
    "panel_hi": "#1B1E2B", "line": "#2A2E3F",
    "text": "#F4EFE2", "text_dim": "#8B90A3",
    "danger": "#FF3B4E", "ok": "#5FBF7A",
    "toast_ms": 3000, "card_stagger_ms": 80,
    "fade_ms": 250,
}
COLORS = {
    "bg": "#0B0C12", "panel": "#12141D",
    "panel_hi": "#1B1E2B", "line": "#2A2E3F",
    "text": "#F4EFE2", "text_dim": "#8B90A3",
    "focus": "#FFD166", "lamp": "#FFC47C",
    "fire": "#F08A3C", "danger": "#FF3B4E",
    "heart": "#D8413A", "silver": "#B9BED0",
    "ok": "#5FBF7A", "ice": "#7FD3E8",
}

# ── Hljóð ──────────────────────────────────────────
AUDIO = {
    "sample_rate": 22050, "bits": -16, "channels": 1,
    "buffer": 512, "mixer_channels": 16,
    "max_same_sound": 3, "retrigger_ms": 40,
    "clip": 29490,
}
MUSIC_LOOP_S = 8

# ── Takkar ─────────────────────────────────────────
KEYS = {
    "move_up": ["w"], "move_down": ["s"],
    "move_left": ["a"], "move_right": ["d"],
    "dash": ["space"], "flare": ["q"],
    "interact": ["e"], "map": ["tab"],
    "pause": ["escape"], "fullscreen": ["f11"],
    "mute": ["m"], "confirm": ["return", "space"],
    "pick_1": ["1"], "pick_2": ["2"],
    "pick_3": ["3"],
}

# ── Sprite-paletta ─────────────────────────────────
PALETTE = {
    "k": "#0B0C12", "K": "#1B1E2B", "x": "#2A2E3F",
    "G": "#555A6E", "g": "#8B90A3", "s": "#B9BED0",
    "w": "#F4EFE2", "W": "#FFFFFF", "N": "#4A2F1D",
    "n": "#7A4E2D", "T": "#9A7848", "t": "#C9A26B",
    "H": "#C98F64", "h": "#E8B48A", "R": "#8E1F2B",
    "r": "#D8413A", "o": "#F08A3C", "y": "#FFD166",
    "Y": "#FFF1B8", "B": "#24385F", "b": "#3E6FB5",
    "C": "#3D9AB8", "c": "#7FD3E8", "E": "#2E7D55",
    "e": "#5FBF7A", "U": "#56705A", "u": "#7F9A7A",
    "P": "#4A2F78", "p": "#8A5CC2", "m": "#D86FA8",
}
OUTLINE = "#0B0C12"
```

## 24. Collision-kerfi, entity-stjórnun og object pooling

**Form og próf.** Allar verur eru hringir; veggir eru tile-AABB. Árásir nota fjögur form: **geira** (sveiflur, Pokasveifla), **hring** (Jarðhögg, höggbylgjur, Blossi), **strik með breidd** (augnaráð, Áhlaup, krókur) og **gjörð** (Stapp: fjarlægð frá miðju innan þykktar).

| A | B | Próf | Áhrif |
|---|---|---|---|
| Sunna, óvinir | Veggir | Hringur á móti tile-AABB, x og y hvort fyrir sig | Stöðvast og rennur meðfram vegg. Áhlaup enda við vegg. |
| Óvinur | Óvinur | Hringur á móti hring | Ýtast í sundur á 60 px/s, ekkert damage. |
| Melee-geiri Sunnu | Óvinir, tunnur | Geirapróf, einu sinni per sveiflu | Damage, knockback, lýsi til Sunnu; tunna brotnar. |
| Skot Sunnu | Óvinir | Swept hringur | Damage; eyðist nema pierce sé eftir. |
| Öll skot | Veggir | DDA-ganga eftir tile-grid | Eyðist með fáeinum ögnum. |
| Árásarform óvina, skot | Sunna | Formpróf á virkum ramma | Damage; í i-frames ekkert damage og `iframe_dodge` sendur einu sinni per árás. |
| Sunna | Pickups | Fjarlægð ≤ 40 px | Sogast að á 240 px/s; tekið upp innan 14 px. |
| Sunna | Props | Fjarlægð ≤ 22 px | [E]-ábending birtist; E virkjar. |

**SpatialHash.** Reitastærð 32 px. Í hverju skrefi er gridið tæmt og óvinir og skot sett inn eftir umlykjandi ferningi. Fyrirspurn skilar verum í þeim reitum sem form árásarinnar snertir; nákvæma prófið er svo keyrt á þær.

**Entity-stjórnun.** `RunState` á lista per tegund (`enemies`, `projectiles`, `pickups`, `props`). Ekkert er fjarlægt eða bætt við í miðri ítrun: nýjar verur fara í `spawn_queue` sem er tæmd í lok skrefs, og dauðar (`alive == False`) eru síaðar út eftir collision-skrefið. Aðeins verur í herberginu sem Sunna er í (og göngunum við það) eru uppfærðar; hinar sofa.

```python
# geiri: skotmark með radíus r í fjarlægð d og hornmun a frá miðlínu
hit = d <= range + r and abs(a) <= arc / 2 + degrees(asin(min(1.0, r / d)))
# skot sem fer úr p0 í p1 í einu skrefi (swept): strikið p0→p1 á móti hring
hit = dist_point_segment(target.pos, p0, p1) <= proj.radius + target.radius
```

| Pool | Stærð | Þegar fullt | Útfærsla |
|---|---|---|---|
| Skot | 256 | Elsta skot óvinar er endurnýtt | `ObjectPool` af `Projectile`; `reset()` við úthlutun |
| Agnir | 2000 | Nýjum ögnum er sleppt | Samsíða listar (x, y, vx, vy, life, max_life, size, color) og teljari; ekki hlutir |
| Damage numbers | 40 | Elsta tala er endurnýtt | `ObjectPool`; texti teiknaður einu sinni í cache eftir (tala, stærð, litur) |
| Pickups | 64 | Elsti pickup hverfur | `ObjectPool` af `Pickup` |
| Sprites og geislamyndir | ótakmarkað cache | Á ekki við | `dict` með lykli (nafn, flip, white, ...) eða (radíus, litur) |

**Afkastaáætlun.** Ramminn hefur 16.6 ms. Höfundur mældi verstu hugsanlegu stöðu á pygame-ce 2.5.8 (SDL 2.32.10, software surfaces) með frumgerðinni sem teiknaði mockup-myndirnar: 150 óvinir, 100 skot, 1500 agnir, 6 ljós, sjónlínumaski og skölun ×2.

| Þáttur | Áætlun (ms) | Mæling höfundar |
|---|---|---|
| Rökfræði: 150 óvinir, collision með SpatialHash | 6.0 | Mælt í M9 með `--benchmark` |
| FlowField (aðeins þegar Sunna skiptir um tile) | 1.2 | 1.1 ms per endurreikning á 1725 tiles |
| Fov (aðeins þegar Sunna skiptir um tile) | 0.3 | 0.24 ms |
| Teikning: gólf, 150 sprites, lightmap, emissive, agnir | 2.5 | 2.1 ms samtals með skölun |
| Skölun ×2 í 1280 × 720 | 0.5 | 0.5 ms |
| UI og HUD | 1.0 | Mælt í M9 |
| **Samtals** | **11.5** | 5.1 ms til vara |

Gólfið má **ekki** teikna tile fyrir tile í hverjum ramma (mælt: 2.2 ms); hæðin er teiknuð einu sinni í eina Surface. Í venjulegum leik eru mest 14 óvinir á lífi; 150 er álagsprófið.

## 25. Vistunarsnið

Ein skrá, `save/save.json`, geymir meta progression, stillingar, achievements, tölfræði og run-sögu. Hér er skráin eins og hún lítur út við fyrstu keyrslu; þetta er jafnframt sjálfgildið.

```json
{
  "version": 1,
  "meta": {
    "silver": 0,
    "garments": {
      "vettlingar": 0,
      "hufa": 0,
      "skor": 0,
      "sokkar": 0,
      "trefill": 0,
      "peysa": 0
    },
    "weapons_unlocked": ["atgeir"],
    "selected_weapon": "atgeir",
    "bosses_defeated": {
      "natttroll": 0,
      "jolakottur": 0,
      "gryla": 0
    },
    "intros_seen": [],
    "hints_seen": []
  },
  "settings": {
    "master_volume": 0.8,
    "sfx_volume": 1.0,
    "music_volume": 0.6,
    "muted": false,
    "fullscreen": false,
    "vsync": true,
    "screen_shake": 1.0,
    "damage_numbers": true,
    "show_fps": false
  },
  "achievements": {
    "first_light": {
      "unlocked": false,
      "date": null,
      "progress": 0
    },
    "daybreak": {"unlocked": false, "date": null, "progress": 0},
    "new_clothes": {
      "unlocked": false,
      "date": null,
      "progress": 0
    },
    "solstice": {"unlocked": false, "date": null, "progress": 0},
    "untouched": {"unlocked": false, "date": null, "progress": 0},
    "in_the_dark": {
      "unlocked": false,
      "date": null,
      "progress": 0
    },
    "last_drop": {"unlocked": false, "date": null, "progress": 0},
    "thief_caught": {
      "unlocked": false,
      "date": null,
      "progress": 0
    },
    "stone_garden": {
      "unlocked": false,
      "date": null,
      "progress": 0
    },
    "collector": {"unlocked": false, "date": null, "progress": 0},
    "master": {"unlocked": false, "date": null, "progress": 0},
    "before_dawn": {
      "unlocked": false,
      "date": null,
      "progress": 0
    },
    "rune_master": {
      "unlocked": false,
      "date": null,
      "progress": 0
    },
    "knitting": {"unlocked": false, "date": null, "progress": 0},
    "dancer": {"unlocked": false, "date": null, "progress": 0},
    "perseverance": {
      "unlocked": false,
      "date": null,
      "progress": 0
    }
  },
  "stats": {
    "runs_started": 0,
    "runs_won": 0,
    "total_kills": 0,
    "kills_by_enemy": {},
    "bosses_defeated": {},
    "deaths_by_source": {},
    "total_silver": 0,
    "playtime_s": 0,
    "best_time_s": null,
    "highest_biome": 0,
    "damage_dealt": 0,
    "hearts_lost": 0,
    "dashes": 0,
    "iframe_dodges": 0,
    "dark_kills": 0,
    "braziers_lit": 0,
    "flares": 0,
    "oil_stolen_back": 0,
    "runs_by_weapon": {},
    "wins_by_weapon": {}
  },
  "run_history": []
}
```

```mermaid
flowchart LR
    A["Ræsing"] --> B{"save.json til?"}
    B -- nei --> D["Sjálfgildi"]
    B -- já --> C{"Gilt JSON?"}
    C -- nei --> R["Endurnefna í<br/>save.corrupt.json"] --> D
    C -- já --> V["Uppfæra version,<br/>fylla í lykla (deep merge)"]
    D --> W["Skrifa save.tmp,<br/>os.replace → save.json"]
    V --> OK["Vistun í minni"]
    W --> OK
```

*Mynd 33: Hleðsla vistunar. Skemmd skrá stöðvar aldrei leikinn.*

| Lykill | Skýring |
|---|---|
| `version` | Útgáfa sniðsins, nú 1 |
| `meta.silver` | Silfur til ráðstöfunar hjá Ömmu |
| `meta.garments` | Level hverrar flíkur (0–3, Lopapeysa 0–2) |
| `meta.weapons_unlocked` | Listi af id opinna vopna |
| `meta.bosses_defeated` | Fjöldi sigra per Boss; opnar vopn |
| `meta.intros_seen` | Boss-innkomur sem má sleppa |
| `meta.hints_seen` | Ábendingar sem hafa birst |
| `settings.*` | Hljóðstyrkur 0.0–1.0, rofar sem `bool` |
| `achievements.<id>` | `unlocked`, `date` (ISO 8601 eða `null`), `progress` (teljari) |
| `stats.*` | Sjá kafla 18 |
| `run_history` | Mest 20 færslur, nýjasta fremst |

**Reglur.** Skrifað er í `save.tmp` og svo `os.replace()` yfir `save.json`, þannig að skráin er aldrei hálfskrifuð. Allt er UTF-8. Vistað er þegar run endar, við kaup, þegar stillingum er lokað, þegar achievement opnast og þegar leiknum er lokað. Við hleðslu eru lyklar sem vantar fylltir með sjálfgildum (deep merge) og óþekktir lyklar látnir í friði. Gildi utan marka eru klemmd (hljóðstyrkur í 0–1, level í 0–hámark). Eldri `version` er uppfærð með einu falli per útgáfuskref; eina fallið núna er `migrate_0_to_1()`, sem tekur skrá án `version`-lykils, setur `version = 1` og fyllir í öll sjálfgildi.

**Dæmi um færslu í `run_history`:**

```json
{
  "date": "2026-12-21T16:42:10",
  "weapon": "atgeir",
  "result": "death",
  "biome_reached": 2,
  "rooms_cleared": 7,
  "time_s": 644.2,
  "kills": 49,
  "silver": 131,
  "runes": ["sol", "tyr", "reid"],
  "seed": 20261221,
  "killed_by": "jolakottur"
}
```

---

# F. Framkvæmd

*Í hvaða röð leikurinn er smíðaður, hvernig hann er prófaður og hvað fer fyrst ef tíminn þrýtur.*

## 26. Útfærsluáætlun

Níu milestones. **Hvert þeirra skilar spilanlegri útgáfu** og hefur „Done when“-viðmið sem hægt er að prófa. Claude Code vinnur eitt milestone í einu, keyrir leikinn og `pytest`, og stoppar til að sýna niðurstöðuna áður en það næsta byrjar. Ljósið (M3) kemur viljandi á undan bardaganum (M4): ef myrkrið er ekki spennandi eitt og sér bjarga óvinirnir því ekki.

Lengd hvers milestone er í fyrirsögn þess hér að neðan.

*Mynd 34: Milestones á tímalínu.*

### M1 · Grunnur (1 dagur)

**Markmið:** Gluggi, fixed-timestep lykkja, state-stafli og Sunna sem hleypur um prufuherbergi sem er skalað ×2.

**Nýir klasar (13):** `Game`, `StateStack`, `InputManager`, `Camera`, `GameState`, `MainMenuState`, `RunState`, `PauseState`, `Entity`, `Player`, `Renderer`, `AssetFactory`, `Button`

**Done when:**

- `python main.py` opnar 1280 × 720 glugga; „Byrja“ fer í prufuherbergi (20 × 12 tiles), Esc opnar pásu og lokar henni aftur.
- Sunna er teiknuð úr sprite-gridinu í kafla 15, með útlínu, og speglast eftir hreyfiátt.
- Sunna nær 90 px/s og fer aldrei yfir það á ská; hún kemst ekki í gegnum veggi.
- Dash færir hana nákvæmlega 64 px á 160 ms; næsti Dash er í boði 900 ms síðar.
- F11 skiptir í fullscreen og til baka; F3 sýnir FPS sem helst í 60.
- `pytest` grænt: test_state_stack.py, test_player_movement.py, test_assets.py.

### M2 · Kort (1.5 dagar)

**Markmið:** Hæðir úr seed: herbergi, gangar, dyr, sjónlína og minimap.

**Nýir klasar (11):** `Prop`, `Stairs`, `Gate`, `Biome`, `Floor`, `Room`, `FloorGenerator`, `Fov`, `FlowField`, `RunContext`, `Minimap`

**Done when:**

- Nýtt run býr til 80 × 48 hæð með 10 herbergjum; sama seed gefur sömu hæð.
- Í 1000 seeds eru allar hæðir tengdar, með nákvæmlega 4 bardagaherbergi og eitt af hverri sértegund, og hver dyr eru 2 tiles (test).
- Myndavélin fylgir Sunnu og fer aldrei út fyrir hæðina.
- Aðeins tiles í sjónlínu eru sýnd; það sem hefur sést áður er dimmt; ókannað er svart.
- Minimap í HUD sýnir aðeins herbergi sem hafa sést; Tab sýnir stóra kortið.
- F6 (debug) sýnir alla hæðina og tegund hvers herbergis.
- `pytest` grænt: test_generator.py, test_fov.py, test_flow_field.py.

### M3 · Ljós (1 dagur)

**Markmið:** Kjarnakerfið: lampinn, lightmap, eldstæði, tunnur og HUD.

**Nýir klasar (8):** `Lantern`, `Pickup`, `Brazier`, `Barrel`, `LightMap`, `ParticleSystem`, `PostFX`, `HUD`

**Done when:**

- Ljósradíus er 120 px við 100 lýsi, 76 px við 45 og 40 px við 0, og skjárinn lítur út eins og mynd 6.
- Lýsi brennur 0.4 á sekúndu; lýsismælirinn blikkar undir 20 og hljóðið heyrist einu sinni.
- Eldstæði kviknar með E fyrir 10 lýsi og lýsir 64 px; ljós fer ekki í gegnum veggi.
- `is_lit()` skilar réttu innan radíuss, utan hans og á bak við vegg (test).
- Tunna gefur 30 lýsi; pickups sogast að Sunnu innan 40 px.
- F7 (debug) breytir lýsi um ±10 til að skoða ljósið.
- `pytest` grænt: test_lantern.py, test_light.py.

### M4 · Bardagi (1.5 dagar)

**Markmið:** Fyrsta vopnið, þrír óvinir, damage-formúlur, waves og game over.

**Nýir klasar (17):** `EventBus`, `StateMachine`, `ObjectPool`, `SpatialHash`, `GameOverState`, `Actor`, `Projectile`, `Enemy`, `Draugur`, `Tilberi`, `Utilegumadur`, `Skuggabaldur`, `Weapon`, `Atgeir`, `CollisionSystem`, `WaveDirector`, `DamageNumbers`

**Done when:**

- Atgeir: sveifla gerir 12 damage í 110° boga og gefur 1 lýsi; kast kostar 8 lýsi og fer í gegnum alla óvini.
- Draugur fer í gegnum Chase → Windup (350 ms) → Attack → Recover (500 ms); í myrkri tekur hann 6 damage af 12.
- Tilberi stelur 15 lýsi og skilar 20 ef hann er drepinn á flóttanum.
- Óvinir utan ljóss eru 25% hraðari og aðeins augun eru teiknuð.
- Skuggabaldur birtist 8 s eftir að lýsið klárast og hverfur þegar lýsi fæst.
- Bardagaherbergi læsist, spawnar eftir budget með 800 ms telegraph og opnast þegar síðasti óvinur deyr; innsigli brotnar.
- Þegar líf fer í 0 opnast Game over með réttum tölum.
- F8 (debug) spawnar 150 drauga: FPS helst í 60.
- `pytest` grænt: test_damage.py, test_fsm.py, test_collision.py, test_pool.py, test_spawner.py.

### M5 · Rúnir og sérherbergi (1 dagur)

**Markmið:** Allar 18 rúnirnar, rúnasteinn, kista og Huldukonan.

**Nýir klasar (16):** `RuneChoiceState`, `MerchantState`, `Chest`, `RuneStone`, `Npc`, `Rune`, `StatRune`, `CritRune`, `HailRune`, `NeedRune`, `FrostRune`, `HarvestRune`, `ReviveRune`, `TerrorRune`, `WayfinderRune`, `RuneManager`

**Done when:**

- Rúnasteinn býður 2 rúnir, Boss-verðlaun 3; aldrei rún sem þú átt.
- Hver af 18 rúnunum breytir því sem taflan í kafla 10 segir (eitt test á rún).
- 10000 drættir gefa rarity-dreifingu innan ±2 prósentustiga frá 60 / 30 / 10.
- Huldukonan selur lýsisflösku (20), hjarta (30) og rún (60) og tekur silfur.
- Kista gefur 20–30 silfur og 20 lýsi.
- Maður lífgar Sunnu einu sinni með 4 líf og ókeypis Blossa.
- `pytest` grænt: test_runes.py.

### M6 · Fyrsti Boss og heil hæð (1 dagur)

**Markmið:** Hraunhellar frá byrjun að stiga: innsigli, hlið, Elite og Nátttröllið.

**Nýir klasar (2):** `Boss`, `Natttroll`

**Done when:**

- Hliðið opnast þegar fjögur innsigli eru brotin, ekki fyrr.
- Nátttröllið skiptir um phase við 60% og 25% HP og er ósæranlegt í 1500 ms á meðan.
- Áhlaup sem endar á vegg vankar það í 1500 ms; í ljósi frá Blossa eða eldstæði tekur það þá tvöfalt damage í 2500 ms.
- Innkoman tekur 3200 ms og má sleppa með Bili eftir fyrsta skiptið.
- Elite-herbergið hefur Móra með 2.2× HP og gyllta útlínu; hann sleppir hjarta.
- Eftir Boss: rúnaval og stigi; hæð 1 klárast á 4–7 mínútum.
- `pytest` grænt: test_boss_phases.py.

### M7 · Biome 2 og 3 (1.5 dagar)

**Markmið:** Sex óvinir, tveir Bossar, svell og sigurskjár: heilt run er spilanlegt.

**Nýir klasar (10):** `VictoryState`, `Nykur`, `Skoffin`, `Skotta`, `Stufur`, `Hurdaskellir`, `Ketkrokur`, `Kertasnikir`, `Jolakottur`, `Gryla`

**Done when:**

- Hægt er að klára run frá baðstofu að sólarupprás; fullt run tekur 15–20 mínútur.
- Nykur vankast í 1200 ms við vegg og tekur tvöfalt damage; hann rennur ekki á svelli en Sunna gerir það.
- Skoffín blindast í 4000 ms af Blossa; Skotta-ský dregur 6 lýsi/s.
- Hurðaskellir slekkur á eldstæðum innan 80 px; Ketkrókur dregur Sunnu að sér nema hún sé í i-frames.
- Jólakötturinn er ósýnilegur utan ljóss nema augun; í Phase 3 slekkur hann á eldstæðum.
- Grýla í Phase 3 tekur ekkert damage fyrr en fjögur eldstæði loga; þá er hún vönkuð í 6000 ms.
- Óvinir úr fyrri biome hafa 1.4× HP á hvert biome.
- `pytest` grænt: test_enemies.py, test_bosses.py.

### M8 · Meta, vopn og vistun (1 dagur)

**Markmið:** Baðstofan, Amma, hin þrjú vopnin, stillingar og save.json.

**Nýir klasar (9):** `HubState`, `SettingsState`, `Sax`, `Slongva`, `Galdrastafur`, `Slider`, `Toggle`, `SaveManager`, `MetaProgression`

**Done when:**

- Silfur leggst inn við dauða og sigur og er enn til staðar eftir endurræsingu.
- Amma selur 17 level af flíkum; hvert þeirra breytir byrjunartölu næsta runs.
- Sax, Slöngva og Galdrastafur haga sér samkvæmt töflunum í kafla 9; Slöngva og Galdrastafur krefjast sigurs á réttum Boss.
- Skemmd save.json er endurnefnd í save.corrupt.json og leikurinn byrjar með sjálfgildum.
- Stillingar vistast strax og taka gildi strax.
- `pytest` grænt: test_weapons.py, test_save.py, test_progression.py.

### M9 · Hljóð, achievements og fínpússun (1.5 dagar)

**Markmið:** Öll hljóð, tölfræði, achievements, jafnvægi og afköst.

**Nýir klasar (7):** `BootState`, `AchievementsState`, `StatsState`, `Synth`, `AudioManager`, `AchievementManager`, `StatsTracker`

**Done when:**

- Öll 29 hljóð og 4 lykkjur verða til í BootState á innan við 3 s.
- Leikurinn keyrir villulaust með `SDL_AUDIODRIVER=dummy` og þegar `pygame.mixer.init()` kastar villu.
- Öll 16 achievements opnast við sitt skilyrði og sýna toast í 3000 ms.
- Tölfræði og síðustu 20 runs vistast og birtast.
- `python main.py --benchmark` keyrir 150 óvini, 100 skot og 1500 agnir í 10 s með meðalramma ≤ 16.6 ms.
- Jafnvægi: þrjú prufu-runs enda 1. hæð með 40–70 lýsi án Blossa og Boss-bardagar eru innan ±20% af áætluðum tíma.
- README.md lýsir uppsetningu, keyrslu, tökkum og prófunum; `pytest` er grænt í heild.
- `pytest` grænt: test_audio.py, test_achievements.py, test_stats.py.

### Vinnulag í hverju milestone

- Lesa viðkomandi kafla í DESIGN.md og „Done when“-viðmiðin.
- Útfæra nýju klasana og prófin sem tilheyra milestone-inu.
- Keyra `python main.py` og `pytest`; laga þar til allt stenst.
- Fara yfir hvert viðmið og skrá hvað stenst.
- Stoppa og sýna niðurstöðuna. Næsta milestone byrjar ekki fyrr en höfundur samþykkir.
- Frávik frá skjalinu og ný söfn (dependencies) eru aldrei tekin upp án þess að spyrja fyrst.

Eftir M6 er til heill, lítill leikur (ein hæð með Boss); eftir M7 er allt runið spilanlegt.

## 27. Prófanir

Rökfræði sem er óháð grafík er prófuð með **pytest**: damage, ljósformúlur, kortagerð, sjónlína, leiðarval, spawn, rúnir, vistun, achievements. Prófin nota fastan seed og `FIXED_DT`, þannig að þau gefa sömu niðurstöðu í hvert sinn. Tölurnar í töflunni eru reiknaðar úr sömu gögnum og config.py.

```python
# tests/conftest.py: engin gluggi og ekkert hljóðkort þarf
import os
os.environ["SDL_VIDEODRIVER"] = "dummy"
os.environ["SDL_AUDIODRIVER"] = "dummy"
import pygame, pytest

@pytest.fixture(scope="session", autouse=True)
def _pygame():
    pygame.init()
    pygame.display.set_mode((1, 1))
    yield
    pygame.quit()
```

| Skrá | M | Hvað er prófað |
|---|---|---|
| `test_state_stack.py` | M1 | push, pop og switch kalla enter() og exit() í réttri röð; aðeins efsta state fær update(); overlay teiknar state undir sér. |
| `test_player_movement.py` | M1 | Hraði er 90 px/s eftir 1 s og eins á ská; Dash er 64 px (± 1 px); Dash í vegg stoppar við vegginn; i-frames í 180 ms. |
| `test_assets.py` | M1 | Hvert sprite-grid er ferningur af réttri stærð (16, 24 eða 48); aðeins stafir úr palettunni; útlína bætist við; spegluð útgáfa er spegilmynd. |
| `test_generator.py` | M2 | 1000 seeds: 10 herbergi, 4 bardagaherbergi, eitt af hverri sértegund; allt gólf tengt; hverjar dyr 2 tiles; Boss-salur með eitt hlið; byrjun ≥ 3 herbergi frá Boss; sama seed tvisvar gefur sömu tiles. |
| `test_fov.py` | M2 | Tile á bak við vegg sést ekki; tile í beinni línu sést; samhverfa: ef A sér B þá sér B A. |
| `test_flow_field.py` | M2 | Gildi á tile leikmanns er 0; hver nágranni á stystu leið lækkar um 1; veggir eru -1. |
| `test_lantern.py` | M3 | light_radius(100) == 120.0, light_radius(45) == 76.0, light_radius(0) == 40.0; bruni 0.4/s; lýsi fer aldrei undir 0 né yfir hámark; spend() skilar False ef lýsi dugar ekki. |
| `test_light.py` | M3 | is_lit: innan radíuss True, utan False, á bak við vegg False; slökkt eldstæði lýsir ekki. |
| `test_damage.py` | M4 | compute_damage(12) == 12; með bonus 0.2 == 14; crit == 24; draugur í myrkri == 6; vankaður Nykur (×2) == 24; aldrei minna en 1. |
| `test_fsm.py` | M4 | set_state() núllstillir tíma; Draugur fer Windup → Attack eftir 350 ms; Stunned yfirskrifar hvaða stöðu sem er. |
| `test_collision.py` | M4 | Hringur á móti tile-AABB; bogapróf á 54° og 56° við 110° sveiflu; skot á 280 px/s fer ekki í gegnum 16 px vegg (swept test). |
| `test_pool.py` | M4 | acquire() og release() endurnýta sama hlut; pool af stærð 256 býr aldrei til 257. hlutinn. |
| `test_spawner.py` | M4 | Summa threat er aldrei yfir budget; hámark per tegund virt; enginn spawn nær leikmanni en 96 px; aldrei fleiri en 14 á lífi. |
| `test_runes.py` | M5 | Ein prófun á hverja af 18 rúnunum; tilboð inniheldur aldrei rún sem leikmaður á; rarity-dreifing 60 / 30 / 10 (± 2). |
| `test_boss_phases.py` | M6 | Nátttröllið: phase 2 við HP ≤ 540, phase 3 við HP ≤ 225; ósæranlegt í transition; sama pattern aldrei tvisvar í röð; Dagar uppi tvöfaldar damage. |
| `test_enemies.py` | M7 | Nykur vankast við vegg; Skoffín blindast af Blossa; Skotta-ský dregur 6 lýsi/s; krókur hittir ekki í i-frames; draugur í biome 3 hefur 47 HP. |
| `test_bosses.py` | M7 | Jólakötturinn sést ekki utan ljóss; Grýla í Phase 3 tekur 0 damage með 3 eldstæði og tvöfalt með 4; tunna birtist á 20 s fresti. |
| `test_weapons.py` | M8 | Sax-combo 8 + 8 + 14; Slöngva gefur ekkert lýsi; Ljósblik gefur 2; Galdrastafur lækkar Blossa í 20; sérárás án lýsis gerist ekki. |
| `test_save.py` | M8 | Vista og lesa gefur sömu gögn; skemmd skrá → save.corrupt.json og sjálfgildi; lykla sem vantar fyllir deep merge; version 0 er uppfært í 1. |
| `test_progression.py` | M8 | Kaup draga rétt silfur; ekki hægt að kaupa án silfurs né yfir hámarks-level; Slöngva krefst sigurs á Nátttröllinu; heildarkostnaður er 2460. |
| `test_audio.py` | M9 | Synth skilar array af réttri lengd (22050 × sekúndur); öll gildi innan 16 bita; AudioManager í null-ham kastar aldrei. |
| `test_achievements.py` | M9 | Hvert achievement opnast við sinn atburð og aðeins einu sinni; „Í myrkrinu“ telur aðeins kills utan ljóss og núllstillist milli runs. |
| `test_stats.py` | M9 | Run-saga geymir mest 20 runs (elsta dettur út); best_time_s uppfærist aðeins við sigur. |

**Debug-takkar** virka aðeins þegar `config.DEBUG = True` (F3 virkar alltaf):

| Takki | Aðgerð |
|---|---|
| F3 | Sýna FPS, rammatíma, fjölda vera, skota og agna, seed (virkar alltaf) |
| F5 | Sleppa í næsta herbergi |
| F6 | Sýna alla hæðina |
| F7 | Lýsi +10 (Shift: −10) |
| F8 | Spawna 150 drauga (álagspróf) |
| F9 | Opna rúnaval |
| F10 | Hoppa í Boss-sal |

**Álagspróf:** `python main.py --benchmark` opnar Boss-sal, spawnar 150 óvini (jafnt úr öllum 9 tegundum), 100 skot og 1500 agnir, keyrir í 10 s og prentar meðalrammatíma, 95. hundraðshlutamark og lægsta FPS. Skilakóði er 1 ef meðaltalið fer yfir 16.6 ms.

**Handvirk yfirferð fyrir skil:** nýtt run á hreinni uppsetningu (engin `save/`-mappa); fullscreen í miðjum bardaga; hljóð af; eitt heilt run með hverju vopni; skemma `save.json` viljandi og ræsa.

## 28. Áhætta og forgangsröðun

| Áhætta | Líkur | Áhrif | Mótvægi |
|---|---|---|---|
| Pixel-art verurnar líta illa út í leiknum | Litlar | Mikil | Sprite-gridin eru í skjalinu og hafa þegar verið teiknuð (mynd í kafla 15); þau eru afrituð, ekki endursamin |
| Ljóskerfið er of hægt í hreinu Python | Litlar | Mikil | Mæld frumgerð: 2.1 ms á ramma í verstu stöðu; hæðin er ein forteiknuð Surface og geislamyndir í cache |
| Kortagerðin býr til ónothæfar hæðir | Litlar | Mikil | Frumgerð keyrð á 6000 hæðum án þess að nota varaleið; prófun í hverri kynslóð og `fallback_seed` |
| Lýsið er of knappt eða of rúmt | Miðlungs | Mikil | Dæmið í kafla 8, viðmið 40–70 lýsi eftir 1. hæð, öll gildi í config og F7 til að prófa |
| Umfang: 9 óvinir og 3 Bossar á 11 dögum | Miðlungs | Miðlungs | Hvert milestone er spilanlegt; MoSCoW segir hvað fer fyrst; óvinir deila stöðum úr `Enemy` |
| Myrkrið verður pirrandi frekar en spennandi | Miðlungs | Mikil | Explored svæði sjást dimmt, augu sjást alltaf, öll telegraphs eru emissive; Skuggabaldur fær 8 s viðvörun |
| Procedural hljóð hljóma illa | Miðlungs | Lítil | Leikurinn virkar án hljóðs; hljóð koma síðast (M9) og hvert þeirra er ein lína af gögnum |
| Vistun skemmist | Litlar | Miðlungs | `os.replace()`, afrit af skemmdri skrá, sjálfgildi, prófað í test_save.py |
| Munur milli véla (vsync, skjástærð) | Litlar | Miðlungs | `pygame.SCALED`, fixed timestep, fallback ef vsync bregst |

### MoSCoW

| Flokkur | Innihald |
|---|---|
| **Must** | Sunna með hjörtu, Dash og lampa. Lightmap með sjónlínu, eldstæði og Blossi. Kortagerð með innsiglum og hliði. Atgeir. Sex óvinir (biome 1 og 2) og Skuggabaldur. Nátttröllið og Jólakötturinn með þremur phases. 12 algengar og sjaldgæfar rúnir. Amma með þrjár flíkur. JSON-vistun. Aðalvalmynd, pása, game over. 60 FPS. pytest fyrir damage, ljós og kortagerð |
| **Should** | Grýluhellir með þremur óvinum, Kertasníki og Grýlu. Sax og Slöngva. Allar 18 rúnir. Rúnasteinn, kista, Huldukonan. Elite-herbergi. Allar sex flíkur. Procedural hljóð og drón. Achievements og tölfræði með skjám. Baðstofan sem herbergi. Minimap |
| **Could** | Galdrastafur. Boss-lag í tónlist. Ábendingar í fyrsta runi. Run-saga. `--benchmark`. Boss-innkomur með nafnspjaldi. Ambient particles per biome |
| **Won't** | Daily seed, leaderboard, codex, netspilun, multiplayer. Einnig: stýripinnar, endurkortlagning takka, vistun í miðju runi, fleiri en einn rammi per sprite, erfiðleikastig, önnur tungumál |

Ef tíminn þrýtur er skorið neðan frá: fyrst allt í Could, svo Should aftan frá. Tvær varaleiðir eru ákveðnar fyrir fram: ef baðstofan sem herbergi næst ekki verður hún valmynd með sömu tveimur spjöldum, og ef Grýluhellir næst ekki endar runið á Jólakettinum og sólin er í salnum hans. Leikurinn er þá tvær hæðir og um 10 mínútur.

## 29. Viðauki: orðalisti

Allur texti leiksins og skjalsins er á íslensku, leikjahugtök á ensku og öll kóðaheiti á ensku eða íslensku án séríslenskra stafa.

**Íslensk heiti og nöfn í kóða**

| Íslenska | Í kóða | Skýring |
|---|---|---|
| Lýsi | `oil` | Eldsneyti lampans: sjón og skotfæri |
| Lampi | `Lantern` | Ber lýsið; ræður ljósradíus |
| Blossi | `flare` | Ljóssprenging sem vankar |
| Eldstæði | `Brazier` | Kyrrstætt ljós sem þú kveikir á |
| Lýsistunna | `Barrel` | +30 lýsi |
| Silfur | `silver` | Gjaldmiðill, í runi og meta |
| Innsigli | `seals` | Fjögur; hreinsuð bardagaherbergi brjóta þau |
| Hlið | `Gate` | Lokar Boss-sal |
| Hæð | `Floor` | Eitt kort; ein per biome |
| Herbergi | `Room` | Rétthyrningur á hæð |
| Rún | `Rune` | Power-up sem gildir út runið |
| Flík | `garment` | Varanleg uppfærsla frá Ömmu |
| Baðstofan | `HubState` | Hub milli runs |
| Í ljósi | `is_lit` | Innan radíuss ljóss og í sjónlínu |
| Sjónlína | `Fov` | Hvaða tiles sjást |
| Dagar uppi | `daybreak` | Regla Nátttröllsins |

**Ensk leikjahugtök í skjalinu**

| Hugtak | Merking |
|---|---|
| Boss | Stór óvinur í lok biome |
| Dash | Snöggt stökk með i-frames |
| i-frames | Tími sem vera er ósnertanleg |
| cooldown | Biðtími þar til aðgerð er aftur í boði |
| telegraph | Sýnileg viðvörun áður en árás lendir |
| windup / recover | Aðdragandi árásar / hvíld eftir hana |
| hitbox | Svæði sem árekstrar eru prófaðir á |
| knockback | Hraði sem högg gefur skotmarki |
| crit | Critical hit, ×2 damage |
| threat budget | Summa threat-kostnaðar sem herbergi má spawna |
| wave | Hópur óvina sem spawnar saman |
| Elite | Sterkari, nafngreind útgáfa af óvini |
| lightmap | Mynd af ljósi sem er margfölduð yfir heiminn |
| emissive | Teiknað eftir lightmap; sést í myrkri |
| sprite | Mynd veru, hér úr textagridi |
| tile | 16 × 16 px reitur í hæðinni |
| fixed timestep | Uppfærsla í jöfnum skrefum óháð rammatíðni |
| seed | Upphafsgildi slembitölugjafa |
| run | Ein tilraun frá baðstofu að sigri eða dauða |
| meta progression | Það sem varðveitist milli runs |

**Nöfn í leik og í kóða**

| Nafn í leik | Klasi eða id |
|---|---|
| Draugur | `Draugur` |
| Tilberi | `Tilberi` |
| Útilegumaður | `Utilegumadur` |
| Nykur | `Nykur` |
| Skoffín | `Skoffin` |
| Skotta | `Skotta` |
| Stúfur | `Stufur` |
| Hurðaskellir | `Hurdaskellir` |
| Ketkrókur | `Ketkrokur` |
| Skuggabaldur | `Skuggabaldur` |
| Kertasníkir | `Kertasnikir` |
| Nátttröllið | `Natttroll` |
| Jólakötturinn | `Jolakottur` |
| Grýla | `Gryla` |
| Atgeir | `Atgeir` |
| Sax | `Sax` |
| Slöngva | `Slongva` |
| Galdrastafur | `Galdrastafur` |
| Hraunhellar | `hraun` |
| Íshellar | `is` |
| Grýluhellir | `hellir` |

---

# G. Viðauki: Áfangi 2

*Allt sem bættist við eftir M9, svo skjalið og leikurinn séu sammála. Kaflar 1–29 lýsa leiknum eins og hann var við tag `m9`; þessi viðauki lýsir því sem áfangi 2 lagði ofan á. Þar sem viðaukinn og eldri kaflar segja ólíkt um ÚTLIT ræður viðaukinn; reglur, tölur og gögn eldri kafla eru óbreytt nema annað sé tekið fram hér.*

## 30. Yfirlit áfanga 2

Markmið áfanga 2, í forgangsröð: (A) útlit og animation, (B) game feel og effects, (C) meira efni. Unnið í sex bylgjum samhliða verkpakka (`POLISH.md`); staða og ákvarðanir í `PROGRESS.md`.

**Í tölum** (við tag `v2`): 28 verkpakkar í 6 bylgjum, enginn tekinn til baka; 16 viðbætur í `solhvorf/addons/`; 136 grid í `EXTRA_SPRITES` (auk 31 í `SPRITES`); 239 nafngreindar senur fyrir `--scenes`; 2183 próf (1339 við `m9`), og engri prófunarskrá áfanga 1 var breytt; álagsprófið sýnir 5.71 ms meðalramma (4.80 ms við `m9`; mörk 16.6 ms).

**Það sem áfangi 2 breytti EKKI** (próf festa það): vopnin fjögur, rúnirnar átján, achievements sextán, hljóðin 29 og lykkjurnar 4, agnaforskriftirnar 14, sprite-gridin 31 í `SPRITES`, herbergjategundirnar sjö og kortagerðin, óvinapool 2. og 3. hæðar, Bossarnir þrír (HP, mynstur, tímar), vistunarsniðið (`version` 1) og öll gildi í kafla 23. Nýtt efni er því nýir flokkar við hliðina á þeim gömlu, ekki fleiri rúnir eða vopn.

### 30.1 Tækni sem bættist við

| Hvað | Hvar | Lýsing |
|---|---|---|
| Viðbætur | `solhvorf/addons/` | Sjálfstæðar einingar sem `RunState` finnur sjálft (`discover`), hýsir (`AddonHost`) og kallar á í föstum krókum: `on_enter`, `on_floor`, `on_exit`, `update`, `update_always`, `modify_stat`, `add_lights`, `bake_floor`, `draw_floor`, `draw_over`, `draw_emissive`, `draw_screen`. Röð eftir `order`. Viðbætur nota aldrei `run.rng`. |
| Teiknilög | `render/renderer.py` | gólfmynd hæðar (`run.floor_image`, afrit sem viðbætur baka á) → `draw_floor` → verur → `draw_over` → ljós → emissive (verur, áhrif, `draw_emissive`, agnir) → skölun ×2 → `draw_screen` → damage-tölur → HUD. |
| Aukasprites | `sprites.py`, `EXTRA_SPRITES` | Sama textasnið og `SPRITES`, stærð frjáls; `AssetFactory.sprite(nafn, …, outline=True)` finnur nöfn í báðum. |
| Hreyfimyndir | `render/anim.py` | Rammar búnir til úr myndunum sem eru til (fótaskipti, squash og stretch, halli, hala-bylgja, upplausn); stíll per tegund. |
| Senur | `solhvorf/scenes/`, `--scenes DIR`, `--scenes-compare A B UT` | Nafngreindar senur með föstum seed (valmyndir, bardagar, Bossar, nýtt efni), yfirlitsblöð og ræmur; sama útgáfa gefur sömu bæti. |
| Rofar | `main.py` | `--no-addons`, `--addons A,B` (til samanburðar og bilanaleitar). |
| Atriði til viðbótar í `Lantern` | `entities/lantern.py` | `dim_for(mult, ms)`: tímabundin minnkun ljósradíuss; lægsti margfaldari gildir. |
| Myndavél | `core/camera.py` | Framsýn (`set_look`) og bakslag (`kick`) sem aukaliðir í `offset()`. |

## 31. Útlit og hreyfing (bylgja 1 og P24a)

**Hreyfimyndir vera (P02).** Aðeins útlit: staða, hitbox og tímasetningar eru óbreytt; sjónræn hliðrun er mest 4 px; augu fylgja líkamanum; óupplýstur óvinur teiknar áfram ekkert nema augu.

| Stíll | Tegundir | Hreyfing |
|---|---|---|
| ganga | Sunna, Útilegumaður, Stúfur, Ketkrókur, Kertasníkir, Hurðaskellir, Gluggagægir, Amma, Huldukonan (sjálfgefið) | Fætur lyftast til skiptis eftir vegalengd, hopp, halli í hreyfiátt |
| svif | Draugur, Skotta, Sending | Sveimar upp og niður, faldurinn bylgjast |
| skrið | Tilberi, Útburður | Lágt, teygist og dregst saman |
| brokk | Nykur, Skuggabaldur, Jólakötturinn | Stökk með teygju |
| stökk | Skoffín | Hopp |
| þungt | Nátttröllið, Grýla, Haugbúi | Þung skref, hægur andardráttur |

Stöður: birtist (sprettur upp á 240 ms), aðdragandi (hniprar sig og titrar æ hraðar), árás (teygist og stekkur 3 → 1 px fram), vankaður (riðar), flótti (skelfur), högg (kremst), dauði (kremst og leysist upp í fjórum þrepum). Sunna: göngulota eftir vegalengd, teygja í Dash, framstökk og bakslag í árás, fall á hliðina í dauða.

**Dýpt og skraut hæða (P03, P24a).** Viðbótin `detail` bakar hverja hæð einu sinni (um 50–70 ms, enginn kostnaður per ramma): gólf sem hellur, hjarn eða troðin mold með samskeytum (eftir biome); troðnar slóðir milli dyra; veggir með framhlið (stuðlaberg, ísblokkir, hlaðið grjót og timbur), klettaáferð á toppi og skuggi á gólfi við veggi; skraut á veggjum og upp við norðurvegg sem lokar ekki leið; uppgangur með þrepum í byrjunarherbergi; rúnahringur í rúnaherbergi; ábreiður í kistuherbergi og búð; klóför í Elite-herbergi; sólarmerki og súlubrot í Boss-sal. Hættu-tile (sprungur, svell, bein) og dyr halda nákvæmlega sínum pixlum. Endurtakanlegt eftir seed og hæð.

**Aðalvalmynd og viðmót (P04).** Norðurljós sem bylgjast, tindrandi stjörnur og stjörnuhrap, snjór í tveimur lögum, fjöll í þremur lögum, sól sem púlsar, titill með bjarma; hnappar renna inn. `draw_panel`, `Button`, `Slider` og `Toggle` hafa einn stíl (tvöfaldur rammi, hornskraut, fókusbjarmi), úr cache; spjöld undir 64 × 40 px halda einfalda útlitinu.

**Baðstofan (P05).** Timburgólf, þiljaðir veggir, rekkjur, rokkur, hillur, borð, gluggi með norðurljósum, hlóðir með lifandi eldi, Amma sem prjónar og lítur upp innan 22 px, köttur við eldinn. Hvert keypt level af flík og hvert opið vopn sést í herberginu. Hnit Ömmu, kistu, dyra, elds og byrjunarstaðar eru óbreytt (kafli 6 og `HUB`).

## 32. Ljós, áhrif og tilfinning (bylgja 2 og P24b)

**Áhrifakerfi (P06, viðbótin `vfx`).** Poolað (256), atburðadrifið; glóandi áhrif á emissive, ryk og brot lýst af ljósi; frýs í hit stop; teiknar ekkert á ósýnilegu tile.

| Atburður | Áhrif |
|---|---|
| Högg (`damage_dealt`) | Neistar í höggstefnu, hringur, höggstjarna; crit: stærra, gyllt, krossgeislar |
| Sveifla, skot | Slóð eftir boganum; slóð á eftir skoti, neistar við vegg |
| Dash, ganga | Rykský, rákir í stefnu; lítið ryk við skref |
| Dauði óvinar | Svif: slæður sem stíga; aðrir: reykur og brot í litum verunnar; Elite: stærra með hring |
| Blossi | Tvöföld höggbylgja að radíus Blossans, átta geislar |
| Eldstæði | Kviknar: neistahringur og logatunga; slokknar: reykur |
| Pickup, tunna, kista, rún | Glit og agnir; stafir og dropar; lok, ljósgeisli og mynt; hringur og neistar að Sunnu |
| Herbergi hreinsað, hurðir læsast | Gyllt ljósbylgja að dyrum; rykgusa við dyr |
| Boss | Fasaskipti: hringbylgjur; dauði: röð sprenginga |

**Ljós og andrúmsloft (P07, `atmosphere`).** Þrepaskiptur bjarmi á lampa (fylgir lýsinu), eldstæðum, skotum, lýsi, rúnasteini og stiga (mest 24 í einu); lifandi logar; Hraunhellar: sprungur púlsa og gefa frá sér glóð; Íshellar: snjór í tveimur lögum, ísglampar, andardráttur; Grýluhellir: aska, sót og dauf glóð; ryk í ljósi lampans; undir 20 lýsi flöktir lampinn og sótar. Klippt við sjónlínu; `LightMap` og ambient ósnert.

**Spor og ummerki (P08, `decals`).** Teiknuð einu sinni á gólfmynd hæðarinnar (mest 400 per hæð): aska, bein eða hrímblettur eftir óvin (eftir tegund), sviðahringur eftir Blossa, sót eftir sprengingar, stafir eftir tunnu, sprungur og grjót eftir árásir Bossa, klóför, rásir eftir áhlaup, spor Sunnu í snjó Íshella (9 px á milli) og Dash-rák. Hættu- og dyra-tile ósnert.

**Myndavél (P09, `camfeel`).** Framsýn í miðunarátt: 0.15 × (miðun − staða), mest 24 px, tímafasti 120 ms; engin í læstum Boss-sal. Bakslag (dofnar á ~100 ms, mest 6 px, skalast með Screen shake): högg 2 px, crit 3, Sunna meiðist 4, Dash 2, sprenging og Elite 3, Boss 5.

**HUD og skjááhrif (P10).** Kyrrstöðuútlit óbreytt; skammlífar hreyfingar: hjarta brotnar (380 ms), draugur á lýsisstiku (220 + 380 ms) og glampi við áfyllingu (420 ms), silfur telur upp (180–700 ms) með „+n“, slot blikkar síðustu 150 ms cooldowns, rún sprettur inn (420 ms), innsigli brotnar (450 ms), Boss-stika fyllist (900 ms) og sýnir seinkaðan skaða, borðar renna inn (180 ms). Kortið sýnir tákn séðra sérherbergja og núverandi herbergi púlsar. Skjár: stefnuroði við högg (400 ms) og hjartsláttur á jaðri við eitt líf.

## 33. Bossar sem atriði og skjáir (bylgja 3)

Aðeins teikning og áhrif: HP, mynstur, vægi, tímar, árásarform og reglur Bossanna (kafli 12) eru óbreytt.

| Boss | Salur | Atriði |
|---|---|---|
| Nátttröllið (P11) | Beinahrúga, bæli, sprungur að miðju, stalaktítar, rifa í lofti | Innkoma sem klettamynd sem grjót hrynur af, augu kvikna við 1200 ms; hrammur með lyftingu og höggbylgju; grjót með vaxandi skugga; áhlaup með rykmekki; öskurbylgjur; **dagar uppi**: ljósgeisli um rifuna, steinn breiðist ofan frá; glóandi sprungur í 2. (3) og 3. fasa (8); dauði: molnar í grjóthrúgu sem situr eftir |
| Jólakötturinn (P12) | Snjóskaflar, risaloppuför, klóruð ísblokk, frosnar flíkur, grýlukerti | Augu opnast og lokast í innkomu; utan ljóss: augnaslóð og blikk (hann sést áfram EKKI); stökkrák með klóm og snjógusu; klóblik; kuldabylgja í hvæsi; skuggaslæður; glansandi feldur í ljósi; ýfður feldur frá 2. fasa; dauði í skafrenningi |
| Grýla (P13) | Risapottur sem kraumar, pokar, bein, sleifahengi, bæli Leppalúða, sólin í búri á norðurvegg | Rís úr gufunni (800–2800 ms); pokasveifla með þungum boga; ausur sem snúast; rykhringur í stappi; **Myrkrið**: dekking og fálmarar frá jöðrum, slökkt eldstæði kalla með púlsandi hring, hjúpur um Grýlu; hvert kveikt eldstæði hrekur fjórðung; með fjögur: gullið ljós og Grýla með hendur fyrir augum; dauði: sólin brýst út |

**Umgjörð (P14, `boss_frame`).** Innkoma: letterbox (40 px), kastljós á Bossinn, skraut við nafnspjaldið. Fasaskipti: ljómi um Bossinn, rómversk tala (II, III) sem rís og dofnar (1600 ms). Dauði: heimurinn missir lit í slow motion, hvít ljósbylgja í lokin. **Sigurskjár:** himinn í lögum (nótt → fjólublár → rauðgulur → gullinn á 4000 ms), sól með geislum, ský, fjöll sem lýsast, bærinn með reyk, Sunna og Amma á hlaðinu, fuglar; yfirlit frá 3800 ms. **Game over:** lampinn flöktir og slokknar við 1700 ms, reykur, augu opnast í myrkrinu; yfirlit kemur inn lið fyrir lið.

**Rúnaval, búð, pása (P15).** Rúnaspjöld snúast inn með 80 ms bili; rammi og glóandi tákn í lit rarity, ristur í bakgrunni, gullnir geislar á magnaðri rún; spjald í fókus lyftist 8 px. Búð: Huldukonan teiknuð stór, glóandi vörur, yfirstrikað verð ef silfur vantar. Pása: rúnalisti með táknum, kort í ramma með áttavita.

## 34. Nýtt efni (bylgjur 4 og 5)

Allar tölur eru í köflum pakkanna aftast í `config.py`, texti í `strings.py`, grid í `EXTRA_SPRITES`. Allt nýtt efni notar eigin slembiröð (úr seed og hæð), svo kortagerð og slembiröð spilunar eru óbreytt.

### 34.1 Atburðir úr þjóðtrú (P16; `EVENTS`)

Einn atburður á hæð, í einu bardagaherbergjanna (minnst 2 tiles frá dyrum, hlutum og miðju), nothæfur þegar herbergið er hreinsað. E opnar valspjald (`EventState`); Esc fer án vals. Röð atburðanna fimm er stokkuð per run, svo sami atburður kemur ekki tvisvar.

| Atburður | Kostur | Kostar | Áhrif |
|---|---|---|---|
| **Álfasteinn** | Leggja silfur á steininn | 15 silfur | Blessun (1/3 hver): +2 líf, +40 lýsi, eða +15% damage út hæðina |
| | Banka á steininn með vopninu | – | Bölvun: −25 lýsi og 2 Draugar (800 ms viðvörun) |
| **Haugaeldur** | Grafa (2 s) | – | 30–45 silfur; 50%: Haugbúinn rís |
| | Slökkva logann | 10 lýsi | 15 silfur |
| **Krummi** | Gefa honum bita | 10 silfur | Kort hæðarinnar sýnt; hann launar með 5–9 silfri við það sem gerist fyrst: næsta herbergi hreinsast, Boss-bardagi hefst eða Sunna fer niður stigann |
| | Reka hann burt | – | Hann eltir í fjarska (aðeins útlit) |
| **Dvergasteinn** | Láta brýna vopnið | 25 silfur | +25% damage út hæðina |
| | Biðja um lýsi | 15 silfur | +50 lýsi |
| **Draugaljós** | Elta ljósið | – | 50%: felustaður (30 lýsi + 15 silfur); annars 3 Sendingar |
| | Slökkva með Blossa / láta eiga sig | – | Ekkert |

### 34.2 Nýjar verur

Hver ný vera hefur eina reglu úr þjóðtrúnni, gerir 1 eða 2 damage og hefur viðvörun.

| Vera | Regla | HP | Hraði | Damage | Hvar |
|---|---|---|---|---|---|
| **Útburður** (P17) | Vælið dofnar ljósið: fölblár hringur (r 72) í 900 ms, svo lampinn í 55% í 3 s (ekkert damage); bit 1 (400 ms) | 14 | 34 | 1 | 1. hæð, í pool (vægi 1, mest 2, threat 2) |
| **Sending** (P17) | Finnur þig alltaf: fer í gegnum veggi; miðar innan 44 px, 450 ms línuviðvörun, stingur sér 64 px; hvílir 600 ms | 1 | 70 | 1 | Galdraveður og Draugaljós |
| **Haugbúi** (P18) | Ver fé sitt: fer aldrei lengra en 96 px frá haugnum, snýr heim ef Sunna er fjær en 140 px (læknast 4/s); högg r 30 (900 ms); haugaeldur r 20 (800 ms, 1 damage) á 7 s fresti; Blossi slekkur loga hans | 90 | 30 | 2 | Kistuherbergi (50% hæða: haugur við kistuna, rís þegar hún er opnuð), Haugaeldur |
| **Gluggagægir** (P18) | Hreyfist aðeins þegar enginn sér hann: stytta meðan hann er upplýstur OG Sunna miðar að honum (±75°); læðist á bak við hana (55 px/s, eftir 250 ms); hleypur í myrkri; árás innan 18 px (500 ms) | 40 | 120 | 1 | 3. hæð (70%), í horni eða á gangi, aldrei nær öðrum hlut en 2 tiles |

**Galdraveður** (`GALDRAVEDUR`): á 2. og 3. hæð (60%), einu sinni, á gangi eftir tvö hreinsuð bardagaherbergi: borði, vindhviða og þrjár Sendingar í 140 px fjarlægð eftir 800 ms viðvörun. Þær leysast upp þegar Boss-bardagi hefst.

### 34.3 Herbergisbragur (P19; `MOODS`)

Eitt bardagaherbergi á hæð (75%) fær brag meðan bardaginn stendur; engin hætta fyrstu 2 s; ein hætta í einu.

| Bragur | Biome | Hætta | Tölur |
|---|---|---|---|
| **Hrunhætta** | Hraunhellar | Dropasteinn fellur: rauð hringviðvörun (r 14) í 900 ms | á 2.5 s fresti (± 0.5); 1 damage á Sunnu, 20 á óvini; 60% á Sunnu, 20% á óvin |
| **Skafrenningur** | Íshellar | Hviða úr einni af fjórum áttum: viðvörun 1000 ms (ekki rauð), hviða 1500 ms | á 6 s fresti (± 1); ýtir öllu 45 px/s (Sunnu tvöfalt á svelli); ekkert damage |
| **Glóðagos** | Grýluhellir | 4–6 gígar gjósa til skiptis: rauð hringviðvörun (r 18) í 800 ms, eldsúla 300 ms; gígar lenda aldrei á né við (1 tile) dyr, eldstæði, tunnur eða aðra hluti | á 2 s fresti (± 0.3); 1 damage á Sunnu, 15 á óvini |

### 34.4 Galdrastafir (P20; `STAVES`)

Nýr flokkur safnanlegra hluta við hlið rúna (rúnirnar eru áfram átján). Varanleg áhrif út runið; ekkert vistað. Tákn stafanna eru teiknuð úr línum og hringjum í `STAVE_GLYPHS` (8 × 8 net) og sjást vinstra megin á skjánum fyrir neðan silfrið (22 × 22 px, frá (32, 140)).

**Hvaðan:** þegar Elite hæðarinnar deyr, þegar Haugbúi deyr og þegar Þorgeirsboli deyr liggur eftir **Rauðskinnublað**. E opnar valskjá (`StaveChoiceState`) með tveimur stöfum sem Sunna á ekki; Esc geymir blaðið.

| Stafur | Regla | Tala |
|---|---|---|
| **Kaupaloki** | Meira silfur | `silver_mult` × 1.25 |
| **Veiðistafur** | Óvinir sleppa oftar lýsi | `drop_chance` + 0.12 |
| **Ginfaxi** | Dash oftar | `dash_cd_mult` × 0.85 |
| **Rosahringur minni** | Fyrsta höggið í hverjum bardaga er endurgoldið, líka banahögg | 1 per bardaga |
| **Þjófastafur** | Stolið lýsi kemur strax aftur; þjófurinn glóir | × 1.0, 3000 ms |
| **Draumstafur** | Leiðin að Boss-salnum sést á kortinu strax og í byrjun hverrar hæðar | – |

### 34.5 Fundir: Fylgja og Óskasteinn (P21; `EVENTS_P21`)

Annar hópur atburða: á hverri hæð er 50% líkur á „fundi“ í öðru bardagaherbergi en atburður hæðarinnar; hver fundur kemur mest einu sinni í runi.

| Fundur | Kostur | Kostar | Áhrif |
|---|---|---|---|
| **Fylgja** (hvít tófa) | Rétta henni höndina | – | Hún fylgir Sunnu út hæðina |
| | Gefa henni bita | 10 silfur | Hún fylgir út runið |
| **Óskasteinn** | Óska þér ljóss / lífs / auðs | – | +60 lýsi, eða +2 líf (ekki við full líf), eða +35 silfur; aðeins ein ósk |

**Fylgjan** er aðeins útlit og upplýsingar (enginn árekstur, ekki óvinur, lýsir ekkert upp): hún trítlar 18 px á eftir Sunnu og **sér það sem ljósið sér ekki**: þegar óupplýstur óvinur er innan 130 px snýr hún sér að þeim næsta og lítill bláhvítur bendir púlsar 14 px frá henni í þá átt (aldrei nær óvininum en 12 px: hún bendir, hún afhjúpar ekki). Hún hvæsir þegar Skuggabaldur nálgast og bíður við hliðið í Boss-bardaga.

### 34.6 Þorgeirsboli (P22; `ENEMIES["thorgeirsboli"]`, `BOLI`)

Valfrjáls áskorun á 2. og 3. hæð (50%): húð liggur í stærsta bardagaherberginu; þegar það er hreinsað má toga í hana (E). Þá kemur boli úr dimmasta horninu eftir 1200 ms viðvörun. Hurðir læsast ekki; hann fer aldrei út úr herberginu. **Það er aðeins hægt að meiða hann innan úr herberginu hans:** meðan Sunna er utan þess stendur hann við brúnina næst henni sem dökkur, hálfgegnsær skuggi með glóandi augu, tekur ekkert damage (högg gefa aðeins daufan neista) og læknast 3 HP/s; þegar hún stígur inn líða 400 ms (`reenter_ms`) áður en hann getur hafið áhlaup eða baul.

| | Gildi |
|---|---|
| HP / hraði / radíus | 220 (× 1.4 per hæð) / 60 / 11 |
| **Regla: húðslóðin** | Svæði (r 14, 2500 ms, mest 24) á 10 px fresti sem hægja á Sunnu um 40%; ekkert damage; Blossi brennir slóðina |
| Áhlaup | Línuviðvörun 170 × 18 px í 800 ms, hlaup 230 px/s, 2 damage; á vegg: vankaður 1200 ms og tekur tvöfalt damage; á 2400 ms fresti |
| Baul | Eftir 1.5 s innan 50 px: hringviðvörun (r 60) í 700 ms, 1 damage og 48 px bakslag |
| Verðlaun | 40–60 silfur, hjarta (2 líf) og Rauðskinnublað |

## 35. Skjáir, afköst og jafnvægi (bylgja 6)

**Skjáirnir sem eftir voru (P25).** Hnit, raðir, textar og stýring eru óbreytt (kafli 14); aðeins teikningin breyttist. Sameiginlegt: titill með púlsandi bjarma og skrautlínu, dimma og ábending í einu lagi úr cache.

| Skjár | Það sem bættist við |
|---|---|
| Achievements | 16 ólík tákn í dökkri skál; opið spjald: tákn í lit með ljóma, grænn rammi, dagsetning; læst: skuggamynd og daufur rammi; framvindustika við „n / N“; verðlaunapeningur við teljarann; glit á achievements sem opnuðust í dag |
| Tölfræði | Vinstri dálkur í þremur köflum með táknum við lykiltölur; besti sigurtími og lengst náð í gulli; run-sagan sem raðir með vopnatákni og lituðu úrslitamerki (sigur gyllt, dauði rautt, hætt grátt) og skrunstiku |
| Stillingar | Táknmynd við hverja línu, skilrúm milli hópanna hljóð / skjár / leikur, og lifandi forskoðun til hægri sem fylgir línunni í fókus (stikur sem hækka með sleðanum, nótur, skjár í glugga eða fullur, „12“ yfir draug, kassi sem hristist eftir Screen shake) |
| Amma prjónar | Amma stór (×7) í stólnum með flöktandi eldbjarma, prjónarnir tifa og hnykillinn rúllar; mynd flíkur í hverri línu; level sem prjónaðar lykkjur; við kaup rennur garnþráður að nýju lykkjunni (720 ms); hak við „Fullt“ |
| Vopnakistan | Opin kista með bjarma og neistum; hvert vopn á dökkri skál með ljóma í sínum lit; valið vopn með gylltum ramma og sól; læst vopn sem skuggamynd með hengilás (gylltur ef silfur dugar) og lítil mynd af Bossinum við skilyrðið; lásinn klofnar við kaup |

**Afköst (P26).** Útlit er bæti-fyrir-bæti óbreytt (senusamanburður). Mælt með fastri atburðarás, 600 rammar eftir 60 ramma upphitun, miðgildi þriggja keyrslna á þróunarvélinni:

| Atburðarás | Meðalrammi (ms) | 99. hundraðshlutamark (ms) | Viðbætur alls (ms) |
|---|---|---|---|
| Bardagi í Hraunhellum með Hrunhættu | 1.76 | 2.92 | 0.36 |
| Bardagi í Íshellum með Skafrenningi | 1.70 | 2.95 | 0.42 |
| Bardagi í Grýluhelli með Glóðagosi | 1.69 | 2.57 | 0.46 |
| Nátttröllið / Jólakötturinn / Grýla í Myrkrinu | 1.44 / 1.57 / 1.86 | 2.43 / 3.17 / 2.87 | 0.34 / 0.45 / 0.67 |
| Þorgeirsboli með slóð, fylgju og fjóra stafi | 1.29 | 2.21 | 0.30 |
| Álagsprófið (150 óvinir) | 6.21 | 10.04 | 0.31 |
| Baðstofan / aðalvalmyndin | 0.50 / 0.65 | 0.83 / 0.85 | – |

Enginn rammi fór yfir 16.6 ms; hæðaskipti (bökun hæðar) taka 71–86 ms einu sinni. Öll cache viðbótanna hafa þak (`anim` 4096 rammar, bjarmar 192, myndir Bossa-atriða 512, strigar ummerkja 96 stærðir).

**Jafnvægi nýs efnis (P27, P28).** Talning yfir 500 seeds × 3 hæðir (hrein föll leiksins) og spilun með bot (230 run). Tíðni á hæð: atburður 100%; fundur 44 / 52 / 39%; haugur við kistu 41 / 40 / 53%; bragur 74–75%; húð Þorgeirsbola 46% (2. og 3. hæð); Galdraveður 58%; Gluggagægir 72% (3. hæð). Að meðaltali 2.6 / 3.7 / 4.4 aukaatriði á hæð og 10.7 í runi (6–15); engin hæð er án nýs efnis. Nýja efnið eykur silfur í sigur-runi um það bil 28% með dæmigerðu vali (609 → 783). Lagfært eftir mælinguna: laun Krumma (5–9 í stað 20–30: kostur sem kostar silfur skilar aldrei meira silfri en hann kostar) og fjórir gallar (gígar Glóðagoss á hlutum, Gluggagægir ofan á atburði, Þorgeirsboli sem mátti drepa áhættulaust úr dyrunum, laun Krumma sem gátu tapast). Aðrar talnatillögur mælingarinnar bíða mannlegrar prófunar (`PROGRESS.md`).

**Reglur sem próf festa um nýja efnið** (`tests/test_p27_balance.py`): hver ný vera og hver hætta gerir 1 eða 2 damage; hver árás og hætta hefur viðvörun ≥ 400 ms; bragur gefur enga hættu fyrstu 1500 ms hið minnsta (nú 2000 ms); allar líkur eru á bilinu 0–1; kostur sem kostar silfur skilar ekki meira silfri en hann kostar; pool 2. og 3. hæðar inniheldur enga nýja veru og Draugur hefur hæsta vægið á 1. hæð; enginn hlutur nýja efnisins lendir á dyrum né ofan á öðrum hlut.

## 36. Mjúkt myrkur (P30, eftir `v2`)

Eftir fyrstu spilun var teikningu myrkursins breytt; rökfræði ljóssins (kafli 8: `is_lit`, sjónlína, hvað hefur sést) er óbreytt.

| Hvað | Áður | Nú |
|---|---|---|
| Brún sjónlínumaskans | harðir 16 px kubbar (32 px á skjá) | mjúkur halli, um 12 px milli sýnilegs og séðs og 6–8 px að óséðu; horn rúnnuð. Miðja hvers tile heldur nákvæmlega fyrra gildi (ambient, hálft ambient, svart) |
| Ljós eldstæða sem er klippt við tiles | hörð kubbabrún | sama mýking |
| Mörk sýnilegs og séðs í 12 tiles fjarlægð | tröppuð hringbrún sem fylgdi Sunnu | ambient sýnilegra tiles dofnar með fjarlægð: fullt innan 60% sjónradíussins (`sight_full`), hálft við radíusinn, svo engin brún sést. Engin dofnun í Boss-sal |
| Þegar Sunna stígur á nýtt tile | maskinn smellur | rennur á 160 ms (`fade_ms`); fyrsta sjónlína hæðar og stökk lengra en 2 tiles smella |
| Glóandi áhrif (`atmosphere`) | klippt við kubbamaska | klippt við mjúka maskann, innan sýnilegra tiles |

Tölurnar eru í `SOFTLIGHT` í `config.py`. Kostnaður: `LightMap.render` 0,33 ms á göngu (var 0,24) og 0,14 ms í kyrrstöðu (var 0,23, því mýkti maskinn er geymdur). Lögun skugganna fylgir áfram tile-netinu, því sjónlínan er reiknuð á tiles (kafli 13).

## 37. Skuggastökk helst í salnum (P31, eftir `v2.1`)

Villulagfæring eftir spilun, engin ný hönnun. Skuggastökk Jólakattarins (kafli 12: „birtist við logandi eldstæði og slekkur á því“) tekur aðeins til eldstæða INNAN Boss-salarins, bæði þegar mynstrið er valið og þegar lendingarstaður er valinn; áður taldi það öll logandi eldstæði hæðarinnar, svo kötturinn stökk að eldstæði upphafsherbergisins (sem logar frá byrjun) og sat fastur utan salarins bak við lokuð hlið. Regla: enginn Boss fer nokkurn tíma út úr sal sínum. Tölur og mynstur eru óbreytt.

---

# H. Viðauki: v3

*Allt sem bættist við eftir áfanga 2, svo skjalið og leikurinn séu sammála. Kaflar 1–29 lýsa leiknum við tag `m9` og viðauki G (kaflar 30–37) því sem áfangi 2 lagði ofan á; þessi viðauki lýsir útgáfu 3.0.0 (tag `v3`). Þar sem viðaukinn og eldri kaflar segja ólíkt ræður viðaukinn. Tölur sem stýra spilun grunnleiksins (kafli 23) eru óbreyttar nema þar sem það er tekið fram hér: þær bíða mannlegrar spilunar (`PLAYTEST.md`).*

## 38. Yfirlit v3

Markmið v3, í þremur áföngum: **A „Traustur“** (bylgjur 0–4, tag `v3-alpha`): ekkert festist, ekkert tapast og leikurinn skýrir sig sjálfur; **B „Djúpur“** (bylgjur 5–7, `v3-beta`): fleiri vopn, rúnir, verur, Bossar og ástæða til að spila aftur; **C „Fágaður“** (bylgjur 8–10, `v3`): saga, hljóðheimur, stýripinni og frágangur. Unnið í 50 verkpökkum (V01–V50) í 11 bylgjum eftir `PLAN-V3.md`; staða, mælingar og ákvarðanir (X1–X43) eru í `PROGRESS.md`.

**Í tölum** (við tag `v3`): 50 verkpakkar, enginn tekinn til baka; 38 efnispakkar í `solhvorf/content/packs/`; 29 viðbætur í `solhvorf/addons/`; 342 grid í `EXTRA_SPRITES` (136 við `v2`; áfram 31 í `SPRITES`); 332 nafngreindar senur (239 við `v2`); 5120 próf (2183 við `v2`); álagsprófið sýnir 6,94 ms meðalramma (5,71 við `v2`; mörk 16,6) og 8,53 ms með tónlist; vinnsluminni eftir 45 000 sjálfspiluð skref er 198 MB (803 við `v2`).

**Það sem breyttist í tölum eldri kafla** (prófin lesa þær úr `tests/expected_counts.py`):

| Hvað | `v2` | `v3` |
|---|---|---|
| Vopn | 4 | 7 |
| Rúnir | 18 | 36 (26 rúnir og 10 bandrúnir) |
| Bossar | 3 | 5 (tveir varabossar) |
| Verur í `ENEMIES` | 16 | 24, auk níu Elite-afbrigða með nafni og reglu |
| Afrek | 16 | 34 |
| Atburðir með vali | 5 | 10, auk þriggja sjaldgæfra funda |
| Hljóð | 29 | 87; lykkjur 4 → 10 |
| Mixer | 16 rásir, mónó | 25 rásir, steríó (22050 Hz, 16 bita) |
| Agnaforskriftir | 14 | 22 |
| Vistun | `version` 1 | `version` 2 (sjálfvirk uppfærsla, afrit `save.v1.bak.json`) |
| Stillingar | 9 raðir | sömu 9 raðir í „Almennt“ og 9 nýjar: 18 sjálfgildi í fimm flipum |
| Lyklar í færslu run-sögu | 11 | 12 (`mode`; á Skammdegi ≥ 1 bætist `skammdegi` við) |

**Það sem v3 breytti EKKI** (próf festa það): sprite-gridin 31 í `SPRITES`; `FloorGenerator` og slembiröð hans (7 herbergjategundir, 10 herbergi á hæð, 4 bardagaherbergi, sama seed gefur sömu hæð); HP, hraða og damage vera sem voru til; Bossana þrjá (HP, þröskulda, mynstur og vægi); hraða Sunnu (90 px/s), Dash (64 px), i-frames og 6 líf; ljósreglurnar (`LightMap.apply`, óupplýstur óvinur teiknar aðeins augu); hit stop; ramma HUD í `ui/layout.py`; fimm hnappa aðalvalmyndar og fjóra í pásu; flíkurnar sex (17 level) og galdrastafina sex. Kerfin sem breyta budget eða pool bardaga, HP Bossa eða hraða í myrkri (Skammdegi 40.4, kvaðir Krossgatna 40.2, Álagablettur 40.7 og óvættaval 40.6) koma aðeins þegar þau hafa verið opnuð; í nýrri vistun á Skammdegisstigi 0 gilda eldri kaflar óbreyttir.

**Regla fyrsta runs.** Krossgötur, Elite-afbrigði, varabossar, óvættaval og nýju atburðirnir koma aðeins ef vistunin á lokið run (`world/variety.py`): fyrsta run nýs leikmanns er grunnleikurinn.

### 38.1 Tækni sem bættist við

| Hvað | Hvar | Lýsing |
|---|---|---|
| Efnisskrá (V03) | `solhvorf/content/`, `content/packs/v<nn>_<heiti>.py` | Pakki skráir gögn sín með `reg.config`, `reg.strings`, `reg.sprites`, `reg.enemy`, `reg.rune`, `reg.weapon`, `reg.boss`, `reg.sound`, `reg.achievement`, `reg.unlock`, `reg.save_default`, `reg.save_upgrade` o.fl. Pakkar flytja ekki inn pygame; klasar eru skráðir sem strengur (`"eining:Klasi"`). |
| `RunState` í hlutum (V04) | `states/run.py`, `run_*.py` | Sama hegðun, skipt í mixin-klasa (bardagi í herbergi, Boss-salur, feel, debug) og `run_parts.py`. |
| Talnaskrá og samhliða próf (V05) | `tests/expected_counts.py`, `tools/run_tests.py` | Fjöldi og snið sem prófin festa er á einum stað; prófin keyra í hópum (`--jobs`), tímamælandi próf ein í lokin. |
| Invariants, fuzz og umsátur (V06) | `solhvorf/qa/invariants.py`, `tools/fuzz.py`, `--invariants`, `--smoke-seed`, `--smoke-siege` | 21 regla (I01–I21) athuguð í sjálfspilun, flestar á hverju skrefi og hinar við atburði eða á 60–600 skrefa fresti: Sunna og verur innan veggja, bardagi án framvindu mest 20 s, viðvörun 250–5000 ms á undan höggi, damage 1 eða 2, o.s.frv. Umsátur lætur botinn mæta hverjum Boss þar til öll mynstur hafa sést. |
| Hljóðstjórn og mælingar (V07, V16) | `audio/policy.py`, `audio/analysis.py`, `--audio-dump DIR` | Fráteknar rásir, forgangur, hljóðstyrksflokkar (dBA) og sjálfvirk athugun á hverju hljóði (klipping, samskeyti lykkja, líkindi við önnur hljóð). |
| Vistun v2 (V08) | `core/paths.py`, `meta/save.py` | Notendamappa (39.2), atómísk skrif, afrit, uppfærsla úr `version` 1, sýnilegar tilkynningar. |
| Glugginn (V09) | `core/window.py` | Heiltöluskölun, DPI, tákn, fullscreen, pása við fókusmissi, miðunarkross. |
| Venjulegt pygame (X27) | `core/pgcompat.py` | Leikurinn keyrir á `pygame` 2.6.1 og pygame-ce 2.5.8; einingin fyllir í það sem vantar á venjulegu pygame og breytir aldrei pygame-ce. |
| Pixel-letur og viðmótskerfi (V13) | `ui/pixelfont.py`, `ui/widgets.py` | Allur texti í einu pixel-letri á 2 px neti; hnappar, sleðar, rofar, flipar og spjöld úr sömu einingum. |
| Heiðarlegur bot (V17) | `solhvorf/sim/`, `--play` | Bot sem sér aðeins það sem er teiknað og upplýst, með viðbragðstíma og miðskekkju í þremur hæfnistigum (`byrjandi`, `medal`, `godur`). Leikurinn flytur `sim/` aldrei inn. |
| Villur (V18) | `core/crash.py` | Villuskýrsla, björgun silfurs, gluggi með slóð skýrslunnar (39.9). |
| Mælingar og jafnvægi (V27, V47) | `core/metrics.py`, `core/playlog.py`, `tools/balance.py` | Hvert run skráir mælingar; `tools/balance.py` ber þær saman við markgildi og er hluti af hliðinu eftir hverja bylgju. |
| Pökkun (V31) | `pyproject.toml`, `solhvorf/__main__.py`, `--selfcheck` | `pip install .`, `python -m solhvorf`, sjálfsprófun án glugga. Enginn `.exe`. |
| Stýripinni (V40) | `core/pad.py`, `core/rumble.py`, `ui/keylabels.py` | 41.3. |
| Skipti milli skjáa (V41) | `render/transitions.py` | Iris, spjald og rennsli í stað einfalds fade. |
| Endurspilun (V44) | `core/replay.py`, `--replay` | 41.7. |

## 39. Áfangi A: Traustur (bylgjur 0–4)

### 39.1 Herbergisreglan og varðhundurinn (V01, V02)

Vera fer aldrei út úr herberginu sem hún spawnaði í: hreyfing, stökk, knockback og flutningur (Skotta) eru klemmd við herbergið, og Öskur Nátttröllsins ýtir ekki út úr salnum. Minnisleki sem lét langa lotu vaxa í 803 MB var lagaður (lokaðir `RunState` og hæðir losna). **Varðhundurinn** (`WATCHDOG`) fylgist með virkum bardaga á 1000 ms fresti: eftir 20 s án framvindu eru verur utan herbergis fluttar inn og merktar á kortinu; eftir 40 s hverfa, án herfangs, þær verur bardagans sem eru utan herbergisins eða þar sem Sunna kemst ekki að þeim (vera sem hún nær í hverfur aldrei), og tæmist herbergið við það opnast hurðirnar; Boss sem er utan salar eða óskynjanlegur í 15 s er settur í miðju salarins. Í sjálfspilun hliðsins er hvert inngrip hans talið sem villa.

### 39.2 Vistun v2 (V08)

Vistunin er í notendamöppu óháð því hvaðan leikurinn er ræstur: Windows `%APPDATA%\Solhvorf`, macOS `~/Library/Application Support/Solhvorf`, annars `$XDG_DATA_HOME/solhvorf`; `SOLHVORF_HOME` velur aðra möppu og `portable.txt` við hlið leiksins lætur hann vista í `save/` þar. Eldri vistun (`save/save.json`) er afrituð þangað einu sinni og upprunaskráin aldrei snert. Skrifað er í bráðabirgðaskrá og svo `os.replace`; `save.bak.json` er afrit af vistuninni eins og hún var á diski fyrir fyrstu skrif keyrslunnar og `save.v1.bak.json` upprunalega skráin fyrir uppfærslu; vistun úr nýrri útgáfu leiksins er lögð til hliðar (`save.v<n>.newer.json`) og ólæsileg vistun er aldrei yfirskrifuð (leikurinn keyrir þá án þess að vista). Skemmd skrá fer í `save.corrupt.json` og afritið er reynt; allt slíkt birtist sem tilkynning (toast) en stöðvar aldrei leikinn. `version` er 2; nýir lyklar koma frá efnisskránni (`reg.save_default`). Í möppunni eru líka `logs/` (`runs.jsonl`, `solhvorf.log`, `watchdog.log`, `faults.txt`, `crash-*.txt`) og `replays/`.

### 39.3 Glugginn (V09)

Heimurinn er áfram 640 × 360 skalaður ×2 í 1280 × 720. Glugginn skalar í heilum margfeldum þar sem það passar og bregst rétt við DPI-stillingu kerfisins; F11 skiptir í fullan skjá (sjálfgefið `fullscreen` í vistun er áfram `False`). Á litlum skjá (kvarði undir 2) er ræst í fullum skjá. Leikurinn fer í pásu þegar glugginn missir fókus og þagnar (hvort tveggja stillanlegt), glugginn hefur tákn (luktin) og músin er miðunarkross í bardaga.

### 39.4 Leiðsögn og svörun (V10)

- **Regluspjöld** (18): `oil`, `oil_get`, `telegraph`, `dash_safe`, `dark`, `brazier_lit`, `flare_what`, `low_oil`, `empty`, `shadow`, `seal`, `gate`, `elite`, `rune`, `merchant`, `silver`, `stairs`, `stave`. Spjald kemur í fyrsta sinn sem aðstæðurnar koma upp (mynd, titill og ein lína), sést í 6 s, mest þrjú í biðröð (spjald sem bíður í 20 s fellur út), minnst 10 s á milli og mest átta í runi; spjöldin um lítið lýsi, tóman lampa og Skuggabaldur koma strax, líka þegar slökkt er á ábendingum. Spjöldin safnast í flipann „Leiðarvísir“ í stillingum.
- **Spjald veru og Boss:** hver vera og hver Boss hefur spjald (`card=(titill, lína)`) sem sést í fyrsta sinn sem hún sést upplýst.
- **Ábendingar** með forgangi (áríðandi fyrst), dofna á 300 ms og hverfa þegar leikmaðurinn hefur gert það sem þær biðja um.
- **„Virkar ekki“-svörun:** aðgerð sem ekki er hægt (of lítið lýsi í Blossa, sérárás eða eldstæði, of lítið silfur) gefur hljóð (`ui_deny`), 4 px hristing á viðkomandi HUD-einingu og stutta skýringu við Sunnu.

### 39.5 Sunna lifnar við (V11)

Sunna hefur 34 teiknaða ramma í þremur stefnum (niður, upp og til hliðar, speglað): kyrr 2, gangur 4, árás 2 og Dash 1 í hverri stefnu, auk meiðsla, Blossa (2) og dauða (4). Vopnið sést í hendi hennar (tvö grid á vopn, austur og norðaustur, snúið og speglað eftir miðunarátt; átta grid fyrir eldri vopnin fjögur og sex fyrir þau nýju). Útlit hennar er ekki fest af prófum; hraði, Dash, i-frames og líf eru það.

### 39.6 Viðmót (V13, V19, V20)

- **Pixel-letur (V13):** eitt letur fyrir allt viðmótið, teiknað í cache; allur texti situr á 2 px neti. Merki leiksins (sólarskífa í stað Ó) og tákn takka í HUD eru grid.
- **Stillingar í fimm flipum (V19, V40):** Almennt (raðirnar níu úr kafla 25), Leikur, Aðgengi, Leiðarvísir og Stýring. Nýjar stillingar og sjálfgildi: Ábendingar (á), Pása þegar glugginn missir fókus (á), Miðunarkross (á), Þagna utan glugga (á), Skjáleiftur (100%), Skýrari viðvaranir (af), Viðvaranir blikka (á), Skrá spilun (á; V44, í „Leikur“), Einóma (af; V45, í „Aðgengi“). „Eyða vistun“ krefst þess að Enter sé haldið í 2 s.
- **Lokaskjár (V20):** Game over sýnir hvað felldi þig (mynd og nafn), eitt ráð sem á við (t.d. „Lampinn var tómur. Í myrkri eru óvinir fljótari og þú sérð ekki höggin koma.“), hvað er nýtt eftir runið og hvað næsta kaup eða afrek opnar. Fyrstu 1,5 s tekur skjárinn ekki við staðfestingu, svo enginn sleppi honum óvart. Að hætta í runi eftir 30 s eða eitt hreinsað herbergi þarf staðfestingu.

### 39.7 Sléttir skuggar (V14)

Skuggar eru reiknaðir rúmfræðilega frá brúnum veggja (`render/geo_light.py`), í hálfri upplausn og mýktir um 4 px, í stað kubbamaska; það sem Sunna hefur séð er munað í pixlum, ekki heilum tiles. `LightMap.apply` gefur áfram nákvæmlega ambient utan ljóss, hálft ambient á séðum tiles og svart á óséðum.

### 39.8 Hljóð og tónlist (V07, V15, V16, V22, V30, V37, V45)

Öll hljóð eru áfram smíðuð í kóða við ræsingu (0,92 s; tónlist er smíðuð þegar hennar er þörf).

- **Tónlist (V15, V30):** níu lög úr stofnum (bordún, laglína, slagverk) sem blandast eftir aðstæðum. Þegar bardagi við Nátttröllið, Jólaköttinn eða Grýlu hefst dofnar lag hæðarinnar og Boss-lagið kemur í stað þess; varabossarnir tveir eiga ekki eigið lag og fá Boss-lagið úr V15 (`boss_layer`) ofan á lag hæðarinnar.

| Lag | Hvar | Slög á mín. | Tóntegund |
|---|---|---|---|
| `valmynd` | Aðalvalmynd | 60 | lýdísk |
| `badstofa` | Baðstofan (3/4, raul og snark) | 54 | dórísk |
| `hraun` | 1. hæð | 72 | dórísk |
| `is` | 2. hæð | 60 | lýdísk |
| `hellir` | 3. hæð | 48 | lókrísk |
| `boss_natttroll` | Nátttröllið | 96 | frýgísk |
| `boss_jolakottur` | Jólakötturinn (12/8) | 80 | moll með hækkaðri ferund |
| `boss_gryla` | Grýla | 108 | lókrísk |
| `dogun` | Sigur | 60 | lýdísk |

- **Stef (V30):** níu stutt stef við sigur, dauða, rún, nýja hæð, innsigli, afrek og upphaf hvers hinna þriggja Boss-bardaga.
- **Ný hljóð (V22):** 27 hljóð fyrir það sem þagði (slokknun lampa, ónæmi, hvert vopn, tunnur, kistur, hlið, kaup, synjun, pása …), með tilbrigðum svo endurtekning heyrist ekki.
- **Raddir (V37):** 21 hljóð: viðvörun (telegraph) hverrar veru hefur rödd úr flokki hennar og Bossar eigin; sex verur hafa eigin rödd þegar þær verða varar við Sunnu (Útburður, Hurðaskellir, Nykur, Þorgeirsboli, Haugbúi, Tilberi); árásir Bossa hafa hljóð (skellur, grjót, stökk, skuggastökk, myrkur), Grýla hlær við fasaskipti, og dauði veru hljómar eftir því hvort hún er andi eða skepna.
- **Endurblöndun (V16):** hvert hljóð tilheyrir hljóðstyrksflokki og er stillt að honum í sýnunum sjálfum, ekki á rásinni.
- **Umhverfi og steríó (V45):** 41.8.

### 39.9 Villur drepa ekki hljóðlaust (V18)

Villa í glugga leikmannsins skrifar skýrslu í `logs/crash-ÁÁÁÁMMDD-HHMMSS.txt` (heimamappan falin sem `~`), leggur silfur runsins inn óskert og vistar, og sýnir glugga með slóð skýrslunnar. Viðbót sem kastar villu er tekin úr sambandi það sem eftir er runsins með tilkynningu, í stað þess að fella leikinn. `--smoke`, `--scenes` og `--benchmark` skila áfram 1 og traceback.

### 39.10 Opnanir: afrek opna efni (V21)

Afrekin urðu 34 (15 í V21, tvö í V26, eitt í V38), og afrek opna nú efni: það sem afrek opnar kemur ekki fyrir fyrr en afrekið er komið. Í lok hvers runs eru mest tvö afrek tilkynnt og opnuð (hin bíða næsta runs), og nýopnað efni kemur örugglega fyrir í næsta runi. Ný vistun byrjar því á minni leik sem vex (af galdrastöfunum eru t.d. aðeins Kaupaloki og Veiðistafur opnir); vistun úr útgáfu 2 sem hefur byrjað run fær allt efni útgáfu 2 opið, hljóðlaust. `--fresh` keyrir sjálfspilun með nýrri vistun og hliðin á.

| Afrek | Skilyrði | Opnar |
|---|---|---|
| Fyrsta ljósið | Kveiktu á eldstæði | atburðinn Dys |
| Dagaði uppi | Sigraðu Nátttröllið | Þorgeirsbola, Hverafugl |
| Í nýrri flík | Sigraðu Jólaköttinn með keypta flík | Óskastein, Lagarfljótsorminn |
| Sólhvörf | Sigraðu Grýlu og kláraðu run | rúnina Dag, Gáttaþef, Skammdegi |
| Ósnert | Sigraðu Boss án þess að missa líf | Rósahring, Finngálkn |
| Í myrkrinu | 30 dráp utan ljóss í einu runi | Ægishjálm, Perð |
| Síðasti dropinn | Sigraðu Boss með 5 lýsi eða minna | Tilberasmjör |
| Þjófurinn gripinn | 10 þjófar með stolið lýsi felldir | Þjófastaf, Tilberamóður |
| Vopnasafnari | Opnaðu öll 7 vopn | Marbendil |
| Meistari allra vopna | Kláraðu run með hverju vopni | Sæmund fróða |
| Rúnameistari | 6 rúnir í einu runi | Vend, Gjöf |
| Prjónaskapur | Öll level allra flíka | Mývatns-Skottu, Skeljaskrímsli |
| Dansari | 100 árásir Dash-aðar | Skyrgám, Huldufólk á faraldsfæti |
| Þrautseigja | Ljúktu 10 runum | rúnina Mann, Gráskinnu |
| Fyrsta nóttin | Ljúktu einu runi | Útburð, Fjalla-Eyvind |
| Draugar kveðnir niður | 10 Draugar felldir | Ginfaxa, Afturgöngu |
| Ljós í myrkri | 10 Blossar | Draugaljós, Leyniherbergi |
| Veðrabrigði | Ljúktu 3 runum | brag herbergja (Hrun, Skafrenning, Glóðagos), Álagablett |
| Fé í jörðu | 250 silfur lagt inn | Haugaeld, Haugbúa |
| Fimir fætur | 25 árásir Dash-aðar | Hagal, Jór |
| Hverjum fylgir sitt | Ljúktu 5 runum | Fylgju, Blótstein |
| Í nauðum | 40 hjörtu misst | Nauð, Elg |
| Kunnug í fjallinu | 40 herbergi hreinsuð | Draumstaf, Nykurinn við tjörnina |
| Steinn í slöngvu | Kauptu Slöngvu | Ýr, Útilegumannabæli |
| Í helli Grýlu | Komdu á 3. hæð | Vegvísi, Giljagaur, Bjúgnakræki |
| Góður kaupandi | 8 level af flíkum | Óðal, Nesti Ömmu |
| Bolinn felldur | Felldu Þorgeirsbola | kvaðirnar Brothætt og Gust, Svip |
| Eldvörður | 50 eldstæði kveikt | Ing |
| Dagaði aftur uppi | Sigraðu Nátttröllið tvisvar | Djáknann á Myrká |
| Þrettándinn | Sigraðu Skammdegi 13 | jólastjörnu í baðstofunni, litinn Hvítt |
| Sagnakverið fullt | Fylltu Sagnakverið | litinn Sauðsvart |

Steingarður, Fyrir sólarupprás og Þrír til byggða opna ekkert.

## 40. Áfangi B: Djúpur (bylgjur 5–7)

### 40.1 Rúnir (V23)

Átta fornrúnir bætast við þær átján (26), og tíu **bandrúnir** sem sameina tvær rúnir sem leikmaðurinn ber þegar: þegar báðar eru komnar er 50% líkur á að fyrsta spjaldið í næsta rúnavali á rúnasteini eða hjá Boss sé bandrún þeirra (fjöldi spjalda er óbreyttur; Huldukonan býður þær aldrei). Bandrún tekur ekki sæti rúnanna tveggja. Týr og Íss eru aldrei boðnar með vopni sem hefur ekki högg í návígi (Slöngva, Bogi).

| Fornrún | Merking | Flokkur | Áhrif | Opnast með |
|---|---|---|---|---|
| Jór | hestur | algeng | Eftir Dash: +35% hraði í 1,2 s | Fimir fætur |
| Vend | gleði | algeng | Hvert dráp: +6% damage, mest +30%; fellur niður eftir 3 s án dráps | Rúnameistari |
| Ing | frjósemi | algeng | Hreinsað bardagaherbergi gefur alltaf verðlaun | Eldvörður |
| Gjöf | gjöf | sjaldgæf | Rúnasteinar og Bossar bjóða einni rún fleira (fjórða spjaldið, takki 4) | Rúnameistari |
| Elgur | vörn | sjaldgæf | Þegar þú meiðist hrökkva óvinir innan 48 px frá (40 px) og vankast í 0,8 s; +400 ms i-frames | Í nauðum |
| Perð | leynd | sjaldgæf | Við 30 lýsi eða minna: +35% damage og +10% hraði; Skuggabaldur bíður 50% lengur | Í myrkrinu |
| Óðal | arfur | sjaldgæf | +1% damage fyrir hver 10 silfur sem þú berð, mest +30% | Góður kaupandi |
| Dagur | dagur | máttug | Eldstæði kosta 5 lýsi og gera 20 damage og vanka (1,2 s) óvini innan 64 px þegar þau kvikna | Sólhvörf |

| Bandrún | Úr | Áhrif |
|---|---|---|
| Miðnætursól | Sól + Úr | Ljós lampans fer aldrei undir 60% meðan lýsi er eftir |
| Hrímhagl | Hagall + Íss | Haglélið stækkar ×1,5 og frystir óvini í 1,2 s (ekki Bossa) |
| Berserksgangur | Týr + Nauð | Nauð gildir við 4 líf eða minna og þú slærð 15% hraðar á meðan |
| Skelfir | Óss + Ægishjálmur | Óttaslegnir óvinir taka +50% damage; Blossi kostar 10 lýsi |
| Gandreið | Reið + Lögur | Dash fer í gegnum óvini og gerir 10 damage á hvern |
| Gnægð | Fé + Bjarkan | Tunnur gefa líka 5–8 silfur og kistur 20 lýsi í viðbót |
| Sólbruni | Sól + Kaun | Óvinir í ljósi lampans taka 2 damage á sekúndu |
| Jötunmóður | Þurs + Ár | Ár læknar 4 líf og gefur 20 lýsi |
| Banaskot | Kaun + Ýr | Sérárásir hafa 50% líkur á crit |
| Dagrenning | Dagur + Óss | Blossi kveikir á öllum eldstæðum innan 80 px án kostnaðar |

### 40.2 Krossgötur (V24)

Milli hæða (eftir 1. og 2. hæð) situr Sunna á krossgötum og álfarnir bjóða tvær **gjafir**, hvora með **kvöð** sem gildir á næstu hæð; þriðji kosturinn er að þegja (+1 líf). Kvöðin sést sem tákn undir HUD og í pásu.

| Gjöf | Áhrif | | Kvöð | Áhrif á næstu hæð |
|---|---|---|---|---|
| Hjartagull | +2 hámarkslíf og full lækning | | Náttmyrkur | Lýsið brennur 50% hraðar |
| Kefli álfanna | Ein rún af þremur strax | | Mannfagnaður | +3 í budget hvers bardaga |
| Álfablað | Blað úr Rauðskinnu á næstu hæð | | Villuljós | Kortið sýnir ekkert |
| Álfagull | +60 silfur | | Brothætt | −2 hámarkslíf (minnst 2); opnast með Bolinn felldur |
| Lýsiskútur | Lampinn fylltur, tunnur +15 lýsi | | Gustur | Eldstæði slokkna eftir 20 s; opnast með Bolinn felldur |
| Álfastál | +20% damage | | Tollur | Huldukonan tvöfaldar verð, kistan gefur ekkert silfur |
| | | | Eltur | Skuggabaldur kemur helmingi fyrr og lampinn byrjar í 60 |

### 40.3 Elite-afbrigði með reglu (V25)

Elite hverrar hæðar er eitt af þremur nafngreindum afbrigðum með eigin reglu og borða („Móri · draugar rísa uns hann fellur“). Sjálfgefna afbrigðið kemur í nýrri vistun; hin opnast með afrekum. HP er ×2,2 af grunnverunni (Giljagaur ×4 af Stúf).

| Hæð | Afbrigði | Af | Regla |
|---|---|---|---|
| 1 | **Móri** (sjálfgefinn) | Draugur | Tveir Draugar fylgja honum og rísa aftur á 6 s fresti (800 ms viðvörun) uns hann fellur |
| 1 | **Fjalla-Eyvindur** | Útilegumaður | Kastar þremur steinum í 20° blævæng og stekkur 70 px til hliðar á 200 ms eftir hvert kast |
| 1 | **Tilberamóðir** | ný vera | Sendir Tilbera á 5 s fresti (mest 2 á lífi); stolið lýsi sem þeir skila læknar hana um 20; högg r 28 með 600 ms viðvörun |
| 2 | **Vatnanykur** (sjálfgefinn) | Nykur | Áhlaup sem hittir (2 damage) ber Sunnu með sér að veggnum; Dash losar hana |
| 2 | **Mývatns-Skotta** | Skotta | Kuldaskýið eltir Sunnu (20 px/s); flyst á 2 s fresti |
| 2 | **Finngálkn** | Skoffín | Augnaráðið sópar 40° á 600 ms (900 ms viðvörun); Blossi innan 80 px meðan það miðar speglar augnaráðið: það vankast í 2 s og tekur 40 damage |
| 3 | **Leppalúði** (sjálfgefinn) | Hurðaskellir | Tveir skellir (r 56 og 76, 400 ms viðvörun), svo hvílir hann í 2 s og tekur tvöfalt damage |
| 3 | **Giljagaur** | Stúfur | Felur sig (mest 6 s), stekkur fram úr fyrirsát innan 96 px (700 ms viðvörun, r 22) og er berskjaldaður í 2,5 s á eftir |
| 3 | **Gáttaþefur** | ný vera | Þefar í 60° geira (90 px, 700 ms) og dregur Sunnu 60 px að sér; bit r 24 (400 ms viðvörun) |

### 40.4 Skammdegi (V26)

Þrettán erfiðleikastig ofan á grunnleikinn, eitt fyrir hvern jólasvein, valin við kertin í baðstofunni. Sigur á stigi n opnar stig n + 1; stig safnast (stig 5 hefur reglur 1–5); hvert stig gefur +5% silfur. Opnast með afrekinu Sólhvörf. `--skammdegi N` byrjar á stigi N.

| Stig | Sveinn | Breyting |
|---|---|---|
| 1 | Stekkjarstaur | Dash hleðst 15% hægar |
| 2 | Giljagaur | +1 í budget hvers bardaga |
| 3 | Stúfur | Stúfar, þrír saman, birtast líka á 1. og 2. hæð |
| 4 | Þvörusleikir | Verðlaun eftir herbergi í 15% tilvika í stað 30% |
| 5 | Pottaskefill | Lýsistunna gefur 20 lýsi í stað 30 |
| 6 | Askasleikir | Hjörtu lækna 1 líf í stað 2 |
| 7 | Hurðaskellir | Næsta bylgja kemur þegar 4 óvinir lifa í stað 2 |
| 8 | Skyrgámur | Bossar hafa 20% meira líf |
| 9 | Bjúgnakrækir | Huldukonan er 25% dýrari |
| 10 | Gluggagægir | Gluggagægir getur birst á öllum hæðum |
| 11 | Gáttaþefur | Óvinir í myrkri eru 40% hraðari í stað 25% |
| 12 | Ketkrókur | Óvinir missa lýsi í 12% tilvika í stað 20% |
| 13 | Kertasníkir | Kertasníkir kemur í alla Boss-bardaga (fyrst eftir 20 s, svo á 25 s fresti, einn í einu) |

Afrek: Þrír til byggða (stig 3) og Þrettándinn (stig 13). Hæsta stig sem hvert vopn hefur sigrað er skráð.

### 40.5 Þrjú ný vopn (V28)

Vopnin eru í eigin einingu (`combat/v28_vopn.py`); `combat/weapons.py` skilgreinir áfram sömu fimm klasa.

| Vopn | Verð | Opnast | Aðalárás | Sérárás |
|---|---|---|---|---|
| **Rimmugýgur** (þungi) | 300 | Nátttröllið sigrað | Högg 16 damage, 130° bogi, 32 px, 560 ms á milli (+1 lýsi þegar það hittir); haldið í 500 ms: hringhögg 30 damage (360°, 38 px; +2 lýsi) | Skrið 96 px (160 á svelli) á 260 ms með 180 ms i-frames, 22 damage; kostar 10 lýsi; Dash hleðst 15% hægar |
| **Bogi** (drægni) | 400 | Jólakötturinn sigraður | Dregið skot: 6 → 22 damage, 240 → 380 px/s, 160 → 300 px á 700 ms (70% hraði á meðan); fulldregið skot fer í gegnum 2 og gefur 1 lýsi þegar það hittir; ör sem flýgur innan 16 px frá logandi eldstæði kviknar (×1,5 damage, ljós r 30) | Fimm örvar í 40° blævæng, 8 damage hver; kostar 12 lýsi |
| **Fótbítur** (vörn) | 500 | Grýla sigruð | Högg 10 damage, 90° bogi, 26 px, 340 ms á milli (+1 lýsi þegar það hittir) | Berðu af þér: 280 ms gluggi, kostar 4 lýsi; heppnist það vankast óvinurinn í 1,2 s og tekur tvöfalt damage, skot endurkastast (14 damage) og þú færð 8 lýsi; gegn Boss opnast 1,5 s gluggi með tvöföldu damage |

Heildarverð vopna og flíka er 3660 silfur (flíkur 1710).

### 40.6 Sex nýjar verur og óvættaval (V29)

| Vera | Hæð | Regla úr þjóðtrúnni | HP | Hraði | Damage | Opnast með |
|---|---|---|---|---|---|---|
| **Afturganga** | 1 | Rís aftur í myrkri eftir 2,5 s með hálft líf (800 ms viðvörun); felld í ljósi eldstæðis eða Blossa liggur hún kyrr | 20 | 42 | 1 | Draugar kveðnir niður |
| **Hverafugl** | 1 | Syndir í glóandi sprungum: uppi í 1,2 s af hverjum 2,5, spýr 110 px línu (500 ms viðvörun), í kafi ósnertanlegur og ósýnilegur; hreyfist ekki | 18 | 0 | 1 | Dagaði uppi |
| **Svipur** | 2 | Sést í 2 s og hverfur í 2 s; birtist 16–28 px frá Sunnu með höggi (500 ms viðvörun) | 26 | 65 | 1 | Bolinn felldur |
| **Skeljaskrímsli** | 2 | Skelin ver það að framan (högg framan frá gera 1 damage); bakið (100°) er bert; snýr sér 110°/s; Blossi vankar | 70 | 36 | 2 | Prjónaskapur |
| **Bjúgnakrækir** | 3 | Hangir í rjáfrinu í 3,5 s (aðeins skuggi á gólfinu), lætur sig falla (700 ms viðvörun) og er niðri í 2 s | 45 | 40 | 1 | Í helli Grýlu |
| **Skyrgámur** | 3 | Kastar skyri 60–150 px á 2,6 s fresti: pollur r 24 í 4 s sem hægir á Sunnu um 35% | 80 | 34 | 1 | Dansari |

Mest 2 af hverri í bardaga (Afturganga 3); vægi 2 í pool hæðarinnar. **Óvættaval:** hvert run velur einkennisveru hverrar hæðar (Draugur, Nykur, Stúfur) og 3, 4 og 4 aðrar verur úr þeim sem eru opnar, svo tvö run mæta ekki sama hópi; borði í upphafi hæðar segir hverjir eru „á kreiki“. Í nýrri vistun (áður en nokkuð hefur opnast) er pool hæðanna sá sami og í kafla 9.

### 40.7 Herbergi með lögun og afbrigði (V32)

`FloorGenerator` er óbreyttur; lögunin er lögð á bardagaherbergi eftir á (85% þeirra), án þess að loka dyrum eða leiðum (2 tiles auð við dyr og gegnum miðju, minnst 60 gólf-tiles).

- **Sjö sniðmát:** Súlnagöng (stólparaðir), Hringur (sex stólpar), Þrengsli (veggur með 3 tiles opi), Kross (horn fyllt), Hólmur (klettur í miðju), Rústir (6–9 steinar), Vinkill.
- **Þrjú afbrigði sérherbergja:**
  - *Blótsteinn* (25%; opnast með Hverjum fylgir sitt): fórnaðu 2 lífum (ef þú hefur 3 eða fleiri) fyrir rún af þremur, 40 lýsi fyrir blað úr Rauðskinnu eða 50 silfri fyrir +2 hámarkslíf (mest 10).
  - *Álagablettur* (40%; Veðrabrigði): bardagi með einni af þremur bölvunum (myrkur: ljós ×0,6; tvöfalt: budget ×1,5; tími: 45 s þar sem Sendingar bætast við á 5 s fresti) og betri verðlaunum (hjarta 2, 25–35 silfur, 50% líkur á blaði úr Rauðskinnu).
  - *Leyniherbergi* (35%; Ljós í myrkri): 5 × 4 herbergi bak við vegg sem Blossi innan 80 px sýnir og þrjú högg brjóta; Fylgja bendir á það innan 130 px.

### 40.8 Bossarnir (V33, V34, V35)

**Teiknaðir rammar (V33):** Nátttröllið, Jólakötturinn og Grýla hafa 20 teiknaða ramma (skref, hvert mynstur í aðdraganda og höggi) í stað teygðra mynda; HP, mynstur og tímar eru óbreytt.

**Varabossar:** hæð getur fengið varaboss í stað upprunalega Bossins þegar hann er opinn, vistunin á lokið run og upprunalegi Bossinn hefur verið sigraður minnst einu sinni. Nýopnaður varaboss kemur örugglega; annars fær sá sem sjaldnar hefur verið sigraður 65% líkur. `--play --boss <id>` og `--practice boss=<id>` þvinga valið.

| | **Djákninn á Myrká** (V34, 1. hæð) | **Lagarfljótsormurinn** (V35, 2. hæð) |
|---|---|---|
| HP, þröskuldar | 850; fasar við 60% og 25% | 1150; fasar við 60% og 25% |
| Regla | Ríður Faxa og tekur hálft damage. Hringdu kirkjuklukkunni (haltu í 500 ms) meðan eldstæðið við hana logar: hann fellur af baki í 2,6 s og tekur tvöfalt damage. Klukkan hvílir í 9 s (7 s í 3. fasa) | Syndir undir 14 × 8 tiles af ís og sést aðeins sem skuggi þar sem ljós fellur. Kryppurnar taka fjórðungs damage; höfuðið, sem kemur upp í tveimur mynstranna, fullt |
| Mynstur | *Reið* (650 ms viðvörun; 28 px breið lína á 300 px/s, 2 damage; 1, 2 og 3 ferðir eftir fasa) · *Krumla* (500 ms; 100° bogi, 46 px; dregur 36 px að sér) · *Grafir* (900 ms; 3, 4 og 6 grafir r 22 sem hægja um 30% í 5 s) · *Máni* (frá 2. fasa; 800 ms; slekkur á eldstæðinu við klukkuna, á 14 s fresti og 12 s í 3. fasa) | *Kryppur* (800 ms; 3, 4 og 5 kryppur r 18 brjótast upp í röð) · *Eitur* (600 ms; 3 og 5 skot í 50° blævæng; pollar r 20 í 3 s sem brenna 6 lýsi á sekúndu) · *Sporður* (600 ms; 160° sveifla 60 px, 2 damage, hrindir 30 px og 90 px á svelli) · *Vök* (3. fasi; 1000 ms; 6 × 4 tiles af ís brotna í 6 s og eru ófær) |
| Opnast með | Dagaði aftur uppi | Í nýrri flík |

### 40.9 Amma talar, heimkoman, eftirmáli og sannur endir (V36)

Amma segir eina línu þegar Sunna kemur heim, valda eftir því sem gerðist: 14 áfangalínur (fyrsta heimsókn, fyrsti dauði, fall Nátttröllsins, Jólakattarins, Djáknans og Ormsins, fyrsti bardaginn við Grýlu, fyrstu þrír sigrar, fyrsta Skammdegi, allar flíkur, öll vopn, Þrettándinn), tvær línur um hvert þeirra 29 sem geta fellt Sunnu, sjö um vopnin, tvær um kaup og 12 almennar. Eftir sigur er morgunroði í glugga baðstofunnar þegar Sunna kemur heim, og eftir fyrsta sigur er sýndur eftirmáli: sex línur (3 s hver) yfir sólarupprás sigurskjásins og svo þakkalisti. Sigur á Skammdegi 13 gefur sannan endi (átta línur) og jólastjörnu í glugganum.

### 40.10 Mælingar og jafnvægi (V17, V27)

Heiðarlegi botinn spilar heil run án glugga (`--play`, með `--skill`, `--weapon`, `--garments`, `--veteran`, `--boss`, `--seed-base`). Hvert run skráir mælingar (tími bardaga, líf, lýsi, notkun vopna og rúna, hvað felldi), og `tools/balance.py` ber þær saman við markgildi (t.d. sigurhlutfall án flíka: byrjandi ≤ 3%, meðal 8–15%, góður 35–50%). Hlið hverrar bylgju krefst minnst eins sigurs á hvert vopn (28 run góða botsins með allar flíkur) og að 230 run jafnvægishliðsins (`tools/balance.py gate`) hafi ekkert invariant-brot, ekkert inngrip varðhunds, enga festu og enga villu. Tölum grunnleiksins var ekki breytt eftir mælingum botsins einum: þær bíða mannlegrar spilunar. Leikurinn skráir líka hvert run leikmannsins í `logs/runs.jsonl` (ekkert er sent).

## 41. Áfangi C: Fágaður (bylgjur 8–10)

### 41.1 Sagnakver (V38)

Bók í baðstofunni með 108 færslum í tíu flokkum (Verur, Elite, Bossar, Atburðir og fundir, Bragur og Galdraveður, Rúnir, Galdrastafir, Vopn, Fólk og staðir, Jólasveinar). Hver færsla hefur þrjú þrep sem opnast eitt af öðru: „Í þjóðtrúnni“ (þegar hluturinn sést fyrst), „Í leiknum“ (reglan í tölum) og „Sagan“ (t.d. vera: 1 og 10 dráp; Elite, Boss, atburður, rún, stafur og vopn: 1 og 3). Óséð færsla sést sem „???“. Afrekið Sagnakverið fullt.

### 41.2 Fimm atburðir og þrír sjaldgæfir fundir (V39)

| Atburður | Kostir |
|---|---|
| **Dys** | Kasta steini: næsta hreinsað herbergi gefur örugglega verðlaun · Rjúfa: 50 silfur og Elite-Afturganga rís |
| **Tilberasmjör** | Borða: lampinn tekur 120 lýsi í þessu runi, en Tilberi kemur · Krossa yfir: +20 lýsi |
| **Nykurinn við tjörnina** | Setjast á bak: 50% líkur á að hann beri þig að hliði Bossins, annars fall (−1 líf, −20 lýsi) · Nefna nafn hans: +10 silfur |
| **Útilegumannabæli** | Borða með þeim: +2 líf, 40% líkur á að 30 silfur hverfi · Stela: +1 líf og tveir Útilegumenn |
| **Gráskinna** | Lesa: tvær rúnir að velja úr, −2 hámarkslíf (minnst 2) · Brenna: +15 lýsi |

Sjaldgæfir fundir (18% líkur á einum í runi; hann kemur þá í stað fyrsta fundar runsins): **Sæmundur fróði** (veðja: helmingslíkur · ráð fyrir 10 silfur: sýnir hæðina), **Marbendill** (15 silfur: sýnir kistu, Elite og leyniherbergi á kortinu) og **Huldufólk á faraldsfæti** (stattu kyrr í 4 s meðan sex ganga hjá: ein rún). Hver opnast með sínu afreki (39.10).

### 41.3 Stýripinni og endurkortlagning takka (V40)

Ellefu aðgerðir (hreyfing í fjórar áttir, aðalárás, sérárás, Dash, Blossi, nota, kort, pása) má binda við tvo takka hverja á lyklaborði og mús og við hnappa stýripinna, í flipanum „Stýring“. Stýripinni: vinstri pinni hreyfir, hægri miðar (miðunarör 30 px frá Sunnu í 16 stefnum; miðunaraðstoð innan 25° og 140 px, stillanleg), dauðsvæði 0,10–0,40 (sjálfgefið 0,25), titringur við högg (0,6 í 180 ms), fasaskipti Boss (0,8 í 300 ms) og Blossa (0,3 í 120 ms), stillanlegur. Takkaheiti í texta („[E]“, „[Bil]“) fylgja bindingunum og tækinu sem var snert síðast. F1 (Um leikinn), F11 (fullur skjár) og M (hljóð af) eru fastir, og F11, M og debug-lyklarnir verða ekki bundnir við annað; Esc hættir við bindingu.

### 41.4 Verur fá teiknaða ramma (V42)

Hver vera hefur þrjá teiknaða ramma til viðbótar grunnmyndinni (gangur, aðdragandi og högg): 129 grid fyrir 43 verur og afbrigði, og ljós brún (rim) á verum í ljósi svo þær skeri sig frá gólfinu. Óupplýst vera teiknar áfram aðeins augu.

### 41.5 Saga í myndum, skipti og endir (V41)

- **Upphafsatriði** fyrir fyrsta run nýrrar vistunar, fjórar myndir með einni línu hver („Á lengstu nótt ársins kom sólin ekki upp.“ … „Farðu niður og sæktu hana.“), um 14 s; hvaða takki sem er sleppir.
- **Milli hæða:** skiptin taka 1,4 s: iris lokast á Sunnu á 0,3 s, spjald sést í 0,8 s og iris opnast á 0,3 s („2. hæð · ÍSHELLAR · Kuldinn étur ljósið.“; 1. hæð: „Hraunið man enn eldinn.“; 3. hæð: „Hér býr hún.“).
- **Dauði:** iris lokast á lampann í stað svarts skjás.
- **Sigur:** sólarupprásin er ein á skjánum fyrstu 4 s, svo kemur yfirlitið inn í hægri þriðjung.
- **Valmyndir:** 120 ms rennsli milli baðstofu og aðalvalmyndar.

### 41.6 Nesti og ullarlitir (V43)

**Nesti Ömmu** (opnast með Góður kaupandi): fyrir hvert run býður Amma tvennt af fimm; eitt má kaupa og það gildir í því runi.

| Nesti | Verð | Áhrif |
|---|---|---|
| Lýsisflaska | 30 | Lampinn fær 40 lýsi sjálfkrafa þegar lýsið fer fyrst undir 20 |
| Kleinur | 40 | Fyrsta höggið í runinu meiðir ekki |
| Vasapeningar | 50 | Byrjar runið með 30 silfur |
| Rúnakefli | 70 | Byrjar með eina algenga rún (sést við kaupin) |
| Rauðskinnublað | 90 | Byrjar með eitt blað (val um tvo galdrastafi í byrjunarherberginu) |

**Rokkurinn** litar húfu og peysu Sunnu: Rauð húfa (sjálfgefið), Mórautt (200 silfur), Grátt (300), Grænt (400), Fjólublátt (500), Gullið (600), Hvítt (Þrettándinn) og Sauðsvart (Sagnakverið fullt). Aðeins útlit.

### 41.7 Seed, endurspilun og spilunarskrá (V44)

Við kertin má slá inn seed (1–2147483647) og byrja run með því; síðasta seed er sýnt. Run með innslegnu seed er merkt `mode: "seed"` í run-sögunni og telst ekki í besta tíma. Hvert run í glugga er tekið upp (inntak hvers ramma, þjappað) í `replays/ÁÁÁÁMMDD-HHMMSS_<seed>_<úrslit>.replay`, líka við hrun og við inngrip varðhunds; 20 nýjustu eru geymd. `--replay SKRÁ` spilar það aftur og ber saman kennitölu atburðarásarinnar (`--headless` sannreynir án glugga, `--until SKREF` stöðvar fyrr, `--screenshot PATH` vistar síðasta rammann; skilakóði 0 ef allt stemmir). Slökkt með „Skrá spilun“ eða `SOLHVORF_NO_RECORD`.

### 41.8 Umhverfishljóð, ducking og staðsett hljóð (V45)

- **Umhverfi:** fjórar 8 s lykkjur við −32 dBA (Hraunhellar: kraum og hvæs; Íshellar: vindur og brestir; Grýluhellir: dropar með bergmáli; baðstofan: snark), skipt á 1,5 s þegar svæðið breytist; þögn í aðalvalmynd og á sigurskjá. Logandi eldstæði snarkar á eigin rás (sama snark og í baðstofunni), hæst við eldstæðið og þagnað í 120 px fjarlægð.
- **Ducking:** tónlist og umhverfi lækka um 6 dB undir stórum augnablikum (lengd hljóðsins + 300 ms).
- **Staðsett hljóð:** hljóð óvina, viðvaranir og urr Skuggabaldurs hafa átt og fjarlægð (steríó); stillingin „Einóma“ slekkur á því. Viðvörun úr myrkri heyrist því úr réttri átt.
- **Kirkjuklukka** Djáknans hefur eigið hljóð.

### 41.9 Game feel II og minna svart (V46)

Damage-tölur í pixel-letri sem spretta upp og leggjast saman þegar sama vera fær högg aftur innan 250 ms (hæð og tími óbreytt: 20 px á 600 ms); högg á veru utan ljóss sýnir gráa tölu með tunglmerki (það bítur hálft); átta nýjar agnaforskriftir (`dust_step`, `spark_wall`, `snow_puff`, `ash_puff`, `ecto`, `bone_chip`, `coin_burst`, `heal`); **bergmassi** í stað alsvarts þar sem ekkert hefur sést (dökk áferð, hæsta litrás 24; ljósakortið er áfram svart þar); dökk umgjörð utan um baðstofuna; og myndavél sem togast að miðju lítilla herbergja svo allt herbergið sjáist.

### 41.10 Útgáfa, æfing og lokayfirferð (V47–V50)

- **Útgáfa (V48):** útgáfunúmerið er 3.0.0 (`solhvorf/_version.py`). „Um leikinn“ (F1 eða smellur á útgáfutextann í aðalvalmynd) sýnir útgáfu, Python, pygame og SDL, möppurnar þrjár (vistun, villuskýrslur og spilunarskrá, endurspilanir) og vísar í `THIRD-PARTY-NOTICES.txt`. `README.md` er á ensku og `README.is.md` á íslensku, með takkatöflu sem er búin til úr sjálfgefnu bindingunum (`tools/readme_keys.py`); `CHANGELOG.md` rekur útgáfurnar.
- **Æfing (V49):** `--practice SPEC`, með lyklunum `boss=<id>` (Bossarnir fimm; fyrri Bossar taldir sigraðir, fullt líf og lýsi, innkoman spiluð), `floor=1–3`, `weapon=<id>` (vopnin sjö, keypt eða ekki), `runes=N` (0–36), `seed=N` og `fresh` (ný vistun með opnanir á, eins og nýr leikmaður). Æfing les vistunina en skrifar aldrei: hvorki vistun, tölfræði, afrek, Sagnakver né run-sögu. Lína efst á skjánum segir „Æfing · ekkert vistast“; dauði byrjar sömu æfingu aftur með sama seed, og fallinn Boss opnar sigurskjá í stað stiga (nema í `fresh` einu sér, sem er venjulegt run). Ógilt SPEC gefur skýr skilaboð og skilakóða 2. `PLAYTEST.md` lýsir klukkutíma prófun í fimm lotum.
- **Jafnvægistól (V47):** `SOLHVORF_OVERRIDES` og `tools/balance.py sweep --set SLÓÐ=gildi,…` keyra botinn með breyttum tölum án þess að breyta skrám, með sömu seeds fyrir hvert gildi og pöruðu 95% bili á muninum; `reg.tune(slóð, gildi, ástæða)` er eina leiðin til að breyta tölu sem pakki v3 skráði, og tölu úr útgáfu 2 er aldrei breytt eftir bot. Engin tala var stillt í v3 (43. kafli).
- **Lokayfirferð (V50):** þök á skyndiminnum sem v3 bætti við (spjöld viðmóts 8 MB, takkaheiti 2048 færslur, ljósgrunnar 32 og 512, tölustafir damage-talna 256 o.fl.), hvert með prófi; grátónninn eftir dauða Boss er teiknaður á 640 × 360 (4,87 → 0,44 ms á ramma); hæðaskipti eru dreifð á fjóra ramma undir fade (lengsti rammi í sjálfspilun 150 → 87 ms), með nákvæmlega sömu atburðarás og áður; `tools/export_texts.py` skrifar alla texta leiksins (80 töflur, 1671 lykill) í eina skrá til yfirlestrar.

## 42. Skipanalínan í v3

Auk rofanna í kafla 27 og viðauka G: `--invariants`, `--smoke-seed S`, `--smoke-siege`, `--smoke-nodraw`, `--smoke-weapon-offset K`, `--fresh`, `--skammdegi N`, `--audio` (með `--benchmark`), `--audio-dump DIR`, `--play` (með `--runs-per-weapon`, `--skill`, `--weapon`, `--garments`, `--veteran`, `--boss`, `--biome`, `--seed-base`, `--min-wins`, `--play-report`, `--play-out`, `--jobs`, `--no-audio`, `--max-minutes`), `--replay SKRÁ` (`--headless`, `--until`, `--screenshot`), `--practice SPEC`, `--selfcheck`, `--report PATH`; og `python -m solhvorf`. Umhverfisbreytur: `SOLHVORF_HOME`, `SOLHVORF_NO_RECORD`, `SOLHVORF_CRASH_TEST`, `SOLHVORF_OVERRIDES`.

## 43. Skorið og ekki gert

- **Enginn `.exe`, engin zip-skrá og engin Release** (ósk notanda); PyInstaller-hluti V31 féll niður. Leikurinn er keyrður úr frumkóða (`python main.py`) eða settur upp með `pip install .`.
- **Tölur grunnleiksins** (kafli 23) eru óbreyttar frá útgáfu 2: þær bíða mannlegrar spilunar (`PLAYTEST.md`), ekki mælinga botsins.
- **Tölur nýja efnisins voru ekki stilltar eftir mælingu:** sweep-mælingar V47 voru ekki keyrðar og `TUNES` er tómt; jafnvægishlið hverrar bylgju (230 run) er eina mælingin.
- **Skorið úr pökkum:** Bil sem staðfestir ekki í valmyndum (V40; `confirm` er áfram Enter og Bil); mynd banamanns sexfölduð á Game over (V41; 48 px reitur V20 stendur); hægagangur við síðasta dráp herbergis (V46); `amb_eldur` sem sérstakt hljóð (V45; eldstæði nota snark baðstofunnar); staðsetning árásarhljóða Bossa (V45); styttri rammar við inngöngu í baðstofu og á sigurskjá (V50; 28–44 ms, undir fade).
- **Venjulegt pygame 2.6.1** var sannreynt í skýjalotu á bylgjum 0–6; á smíðavélinni er aðeins Python 3.14 með pygame-ce, svo bylgjur 7–10 eru aðeins athugaðar með kyrrstæðu prófi á notkun API (`tests/test_x32_pygame_api.py`).
- **Hönnunarskjal kennarans** (`SOLHVORF-honnunarskjal.pdf`) lýsir áfram útgáfu 2.
- **Enginn hefur spilað útgáfu 3 í glugga til enda.** Allt hér er metið af prófum, senumyndum, sjálfspilun og heiðarlegum bot.
