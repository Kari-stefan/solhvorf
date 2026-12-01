# Efni V39 · Fimm atburðir og þrír sjaldgæfir fundir

Textar sem aðallotan skrifar; `coder` setur þá inn ORÐRÉTT, á sama sniði og `EVENT_TEXT` og `EVENT_TEXT_P21` (`title`, `prompt`, `lines`, `options`, `results`), og `test_every_event_has_lines_and_results` fellur á texta sem vantar. Titlar, ábendingar (`prompt`) og textar kosta (`options`) eru orðréttir í töflum pakkalýsingarinnar og eru endurteknir hér til að allt sé á einum stað.

Reglur:
- `lines` eru alltaf tvær. `{n}`, `{hp}`, `{oil}`, `{s}` eru tölur sem kóðinn fyllir úr `EVENTS` / `EVENTS_P21` (aldrei bókstafur í texta).
- Lyklar í `results` hér að neðan eru tillaga; heiti lykill annað í kóðanum (t.d. vegna sniðs sem er til) stendur textinn samt orðréttur og þú segir frá vörpuninni.
- Rúmist lína ekki á spjaldi atburðar (sama breidd og hjá atburðunum sem eru til): ekki stytta hana; segðu frá með mældri breidd. `states/event.py` má fá fleiri línur ef þarf (pakkinn á skrána).
- Borðar (`banners`) mest 648 px í borðaletrinu.

## Atburðir

### `dys` · Dys · „[E] Skoða dysina“

- `lines`:
  1. Grjóthrúga stendur við veginn og enginn veit lengur hver hvílir undir henni.
  2. Sá sem fer hjá dys í fyrsta sinn kastar í hana steini, sér til fararheilla.
- `options`: `kasta`: Kasta steini í dysina · `rjufa`: Rjúfa dysina
- `results`:
  - `kasta`: Steinninn skellur á hrúgunni. Sá sem hvílir þar þakkar fyrir sig: næstu verðlaun eru vís.
  - `rjufa`: Undir steinunum glittir í silfur: +{n} silfur. En sá sem lá þar liggur ekki lengur.
- `banners`: `dys`: Sá dauði rís!

### `tilberasmjor` · Tilberasmjör · „[E] Skoða smjörið“

- `lines`:
  1. Smjörskaka liggur á steini, gul og gljáandi, og enginn strokkur er nærri.
  2. Tilberasmjör molnar ef krossmark er gert yfir því. Tilberinn vill fá sitt aftur.
- `options`: `borda`: Borða smjörið · `krossa`: Gera krossmark yfir það
- `results`:
  - `borda`: Smjörið er feitt og sætt og lampinn tekur meira en áður: hámarkslýsi {n}. Einhver saknar þess.
  - `krossa`: Smjörið molnar í froðu og eftir stendur lýsispollur: +{n} lýsi.

### `nykurtjorn` · Nykurinn við tjörnina · „[E] Nálgast gráa hestinn“

- `lines`:
  1. Grár hestur stendur við tjörnina og hófarnir á honum snúa öfugt.
  2. Nykurinn ber þann sem sest á bak út í vatnið. Hann þolir ekki að heyra nafn sitt nefnt.
- `options`: `setjast`: Setjast á bak · `nefna`: Nefna hann á nafn
- `results`:
  - `setjast_ride`: Hann ber þig á svipstundu gegnum hellinn og nemur staðar við stórar dyr.
  - `setjast_fall`: Hann steypir sér í tjörnina með þig á bakinu. Þú skríður köld og blaut á land: −{hp} líf, −{oil} lýsi.
  - `nefna`: „Nykur!“ Hann hrekkur við og hverfur í tjörnina. Á bakkanum glittir í silfur: +{n} silfur.

### `baeli` · Útilegumannabæli · „[E] Ganga að eldinum“

- `lines`:
  1. Eldur logar í skúta og tveir menn í skinnstökkum sitja við pott.
  2. Útilegumenn gefa gestum að borða, en þeir treysta engum sem kemur úr byggð.
- `options`: `borda`: Borða með þeim · `stela`: Stela úr pottinum
- `results`:
  - `borda_ok`: Þeir rétta þér kjötbita og þegja. Þú hvílist við eldinn: +{n} líf.
  - `borda_rob`: Þú sofnar við eldinn. Þegar þú vaknar eru þeir farnir og pyngjan léttari: +{n} líf, −{s} silfur.
  - `stela`: Þú hrifsar bita úr pottinum: +{n} líf. Þeir stökkva á fætur!
- `banners`: `baeli`: Útilegumenn!

### `graskinna` · Gráskinna · „[E] Opna bókina“

- `lines`:
  1. Bók í gráu skinni liggur opin á steini og stafirnir á síðunum hreyfast.
  2. Gráskinna kennir galdur, en hún tekur sitt af þeim sem les.
- `options`: `lesa`: Lesa · `brenna`: Brenna hana
- `results`:
  - `lesa`: Þú lest þar til augun svíða. Stafirnir setjast í þig og taka sitt: hámarkslíf −{n}.
  - `brenna`: Bókin logar bláum loga og lampinn drekkur í sig eldinn: +{n} lýsi.

## Sjaldgæfir fundir

### `saemundur` · Sæmundur fróði · „[E] Tala við Sæmund“

- `lines`:
  1. Maður í svartri kápu situr á steini og talar við skuggann sinn.
  2. Sæmundur fróði lék þrisvar á Kölska. Nú býður hann þér að reyna.
- `options`: `vedja`: Veðja við Kölska · `rad`: Kaupa ráð fyrir 10 silfur
- `results`:
  - `vedja_win`: Kölski tapar og hverfur með brennisteinsfnyk. Silfrið þitt tvöfaldast: +{n} silfur.
  - `vedja_lose`: Kölski hlær og hirðir pyngjuna: −{n} silfur. Sæmundur yppir öxlum.
  - `vedja_empty`: Þú átt ekkert að veðja. Kölski lítur ekki við þér.
  - `rad`: Sæmundur dregur kort í sandinn með stafnum sínum. Nú þekkir þú hæðina.
- Ath.: í `options` stendur talan 10 í texta pakkalýsingarinnar; lestu hana úr `EVENTS_P21` (`"Kaupa ráð fyrir {n} silfur"`) ef sniðið leyfir, annars orðrétt.

### `marbendill` · Marbendill · „[E] Tala við marbendilinn“

- `lines`:
  1. Lítill, sæblautur maður með stórt höfuð situr í polli og þegir.
  2. Marbendill hlær aðeins að því sem mennirnir sjá ekki sjálfir.
- `options`: `borga`: Gefa honum 15 silfur · `leave`: Láta hann eiga sig
- `results`:
  - `borga`: Þá hló marbendill, þrisvar. Kortið sýnir það sem þú sást ekki.
  - `leave`: Hann horfir á eftir þér og þegir.
- `banners`: `marbendill`: Þá hló marbendill.

### `huldufolk` · Huldufólk á faraldsfæti · „[E] Hlusta“

- `lines`:
  1. Bjöllur klingja og blá ljós líða gegnum hellinn: huldufólkið flytur búferlum.
  2. Sá sem stendur kyrr og þegir meðan það fer hjá fær laun. Sá sem hreyfir sig fær ekkert.
- `options`: `kyrr`: Standa kyrr og þegja · `leave`: Ganga burt
- `results`:
  - `kyrr_ok`: Lestin fer hjá. Sú síðasta leggur stein við fætur þér.
  - `kyrr_fail`: Þú hreyfðir þig. Ljósin slokkna og lestin er horfin.
  - `leave`: Þú gengur burt og bjöllurnar þagna að baki þér.
- `banners`: `huldufolk`: Stattu kyrr.

## Nöfn í opnunum (`reg.unlock(kind, id, afrek, nafn)`)

Nafnið í tilkynningu um opnun er titill atburðarins eða fundarins orðrétt: Dys, Tilberasmjör, Nykurinn við tjörnina, Útilegumannabæli, Gráskinna, Sæmundur fróði, Marbendill, Huldufólk á faraldsfæti.
