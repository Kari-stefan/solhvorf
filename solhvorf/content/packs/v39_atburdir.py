"""V39 · Fimm atburðir og þrír sjaldgæfir fundir (PLAN-V3.md, V39): efni pakkans.

Allir textar sem leikmaður les eru ORÐRÉTT úr `tools/v3/efni_V39.md` (aðallotan skrifar
þá). Einingin flytur hvorki inn pygame né neitt úr `solhvorf.meta` (X17).

- `config.EVENTS`: atburðirnir fimm (`dys`, `tilberasmjor`, `nykurtjorn`, `baeli`,
  `graskinna`), á sama sniði og atburðir P16 (`options` og ein tafla per kost; kostnaður í
  `cost_silver`/`cost_oil`), og röðin `order_v39`. `world/events.py`:
  `EVENT_IDS = order + order_v39`.
- `config.EVENTS_P21`: sjaldgæfu fundirnir þrír (`saemundur`, `marbendill`, `huldufolk`),
  röðin `rare_order` (EKKI `order`: `ENCOUNTER_IDS` helst Fylgja og Óskasteinn) og
  dráttur þeirra (`rare_chance`, `rare_salt`).
- `strings.EVENT_TEXT` / `strings.EVENT_TEXT_P21`: titill, ábending, tvær línur, kostir og
  niðurstöður (sama snið og þeir sem eru til). Borðar pakkans eru í nýrri töflu
  `strings.EVENT_TEXT_V39["banners"]` (`world/events.py::banner_text` les hana).
  Lyklar niðurstaðna eru þeir sem efnisskjalið leggur til. Kostir Sæmundar (`rad`) og
  Marbendils (`borga`) hafa `{n}` í stað tölunnar (kostnaðurinn úr config; textinn sem
  sést er orðréttur).
- `strings.PROMPTS`: `event_<id>` fyrir alla átta.
- `EXTRA_SPRITES`: einn hlutur per atburð og fund (`v39_*`), auk ramma (eldurinn í
  Útilegumannabæli), „notaðra“ mynda og huldufólksins í lestinni (8 × 12, tveir rammar).
- Opnanir (V21): `reg.unlock("event" | "encounter", id, afrek, titill)` eftir töflunni.
"""

EVENT_IDS = ("dys", "tilberasmjor", "nykurtjorn", "baeli", "graskinna")
RARE_IDS = ("saemundur", "marbendill", "huldufolk")

# ── Tölur (config) ────────────────────────────────
EVENTS = {
    "order_v39": EVENT_IDS,
    "dys": {
        "options": ("kasta", "rjufa"),
        "kasta": {"reward_chance": 1.0},            # næstu verðlaun hreinsaðs bardaga
        "rjufa": {"silver": 50, "spawn": "afturganga", "fallback": "draugur",
                  "elite": True, "count": 1},
    },
    "tilberasmjor": {
        "options": ("borda", "krossa"),
        "borda": {"max_oil": 120, "spawn": "tilberi", "count": 1},   # út runið / út hæðina
        "krossa": {"oil": 20},
    },
    "nykurtjorn": {
        "options": ("setjast", "nefna"),
        "setjast": {"ride_chance": 0.5, "fade_ms": 400, "gate_gap_tiles": 2,
                    "fall_hp": 1, "fall_oil": 20},
        "nefna": {"silver": 10},
    },
    "baeli": {
        "options": ("borda", "stela"),
        "borda": {"heal": 2, "rob_chance": 0.4, "rob_silver": 30},
        "stela": {"heal": 1, "spawn": "utilegumadur", "count": 2},
    },
    "graskinna": {
        "options": ("lesa", "brenna"),
        "lesa": {"offer": 2, "max_hp": -2, "min_max_hp": 2},
        "brenna": {"oil": 15},
    },
}

EVENTS_P21 = {
    "rare_order": RARE_IDS,
    "rare_chance": 0.18,                # líkur á sjaldgæfum fundi í runi (variety_on)
    "rare_salt": 0x5A3E,                # Random(mix_seed(seed, 0) ^ rare_salt)
    "saemundur": {
        "options": ("vedja", "rad"),
        "vedja": {"win_chance": 0.5},               # tvöfalt eða ekkert (eigin slembiröð)
        "rad": {"cost_silver": 10, "reveal": True},
    },
    "marbendill": {
        "options": ("borga", "leave"),
        "borga": {"cost_silver": 15, "show": ("chest", "elite", "secret")},
        "leave": {},
    },
    "huldufolk": {
        "options": ("kyrr", "leave"),
        "kyrr": {"ms": 4000, "still_px": 1.0, "offer": 1, "walkers": 6},
        "leave": {},
    },
}

# ── Textar (orðrétt úr tools/v3/efni_V39.md) ─────
EVENT_TEXT = {
    "dys": {
        "title": "Dys",
        "prompt": "[E] Skoða dysina",
        "lines": ("Grjóthrúga stendur við veginn og enginn veit lengur hver hvílir undir henni.",
                  "Sá sem fer hjá dys í fyrsta sinn kastar í hana steini, sér til fararheilla."),
        "options": {"kasta": "Kasta steini í dysina",
                    "rjufa": "Rjúfa dysina"},
        "results": {"kasta": "Steinninn skellur á hrúgunni. Sá sem hvílir þar þakkar fyrir "
                             "sig: næstu verðlaun eru vís.",
                    "rjufa": "Undir steinunum glittir í silfur: +{n} silfur. En sá sem lá þar "
                             "liggur ekki lengur."},
    },
    "tilberasmjor": {
        "title": "Tilberasmjör",
        "prompt": "[E] Skoða smjörið",
        "lines": ("Smjörskaka liggur á steini, gul og gljáandi, og enginn strokkur er nærri.",
                  "Tilberasmjör molnar ef krossmark er gert yfir því. Tilberinn vill fá sitt "
                  "aftur."),
        "options": {"borda": "Borða smjörið",
                    "krossa": "Gera krossmark yfir það"},
        "results": {"borda": "Smjörið er feitt og sætt og lampinn tekur meira en áður: "
                             "hámarkslýsi {n}. Einhver saknar þess.",
                    "krossa": "Smjörið molnar í froðu og eftir stendur lýsispollur: +{n} lýsi."},
    },
    "nykurtjorn": {
        "title": "Nykurinn við tjörnina",
        "prompt": "[E] Nálgast gráa hestinn",
        "lines": ("Grár hestur stendur við tjörnina og hófarnir á honum snúa öfugt.",
                  "Nykurinn ber þann sem sest á bak út í vatnið. Hann þolir ekki að heyra nafn "
                  "sitt nefnt."),
        "options": {"setjast": "Setjast á bak",
                    "nefna": "Nefna hann á nafn"},
        "results": {"setjast_ride": "Hann ber þig á svipstundu gegnum hellinn og nemur staðar "
                                    "við stórar dyr.",
                    "setjast_fall": "Hann steypir sér í tjörnina með þig á bakinu. Þú skríður "
                                    "köld og blaut á land: −{hp} líf, −{oil} lýsi.",
                    "nefna": "„Nykur!“ Hann hrekkur við og hverfur í tjörnina. Á bakkanum "
                             "glittir í silfur: +{n} silfur."},
    },
    "baeli": {
        "title": "Útilegumannabæli",
        "prompt": "[E] Ganga að eldinum",
        "lines": ("Eldur logar í skúta og tveir menn í skinnstökkum sitja við pott.",
                  "Útilegumenn gefa gestum að borða, en þeir treysta engum sem kemur úr byggð."),
        "options": {"borda": "Borða með þeim",
                    "stela": "Stela úr pottinum"},
        "results": {"borda_ok": "Þeir rétta þér kjötbita og þegja. Þú hvílist við eldinn: "
                                "+{n} líf.",
                    "borda_rob": "Þú sofnar við eldinn. Þegar þú vaknar eru þeir farnir og "
                                 "pyngjan léttari: +{n} líf, −{s} silfur.",
                    "stela": "Þú hrifsar bita úr pottinum: +{n} líf. Þeir stökkva á fætur!"},
    },
    "graskinna": {
        "title": "Gráskinna",
        "prompt": "[E] Opna bókina",
        "lines": ("Bók í gráu skinni liggur opin á steini og stafirnir á síðunum hreyfast.",
                  "Gráskinna kennir galdur, en hún tekur sitt af þeim sem les."),
        "options": {"lesa": "Lesa",
                    "brenna": "Brenna hana"},
        "results": {"lesa": "Þú lest þar til augun svíða. Stafirnir setjast í þig og taka "
                            "sitt: hámarkslíf −{n}.",
                    "brenna": "Bókin logar bláum loga og lampinn drekkur í sig eldinn: "
                              "+{n} lýsi."},
    },
}

EVENT_TEXT_P21 = {
    "saemundur": {
        "title": "Sæmundur fróði",
        "prompt": "[E] Tala við Sæmund",
        "lines": ("Maður í svartri kápu situr á steini og talar við skuggann sinn.",
                  "Sæmundur fróði lék þrisvar á Kölska. Nú býður hann þér að reyna."),
        "options": {"vedja": "Veðja við Kölska",
                    "rad": "Kaupa ráð fyrir {n} silfur"},
        "results": {"vedja_win": "Kölski tapar og hverfur með brennisteinsfnyk. Silfrið þitt "
                                 "tvöfaldast: +{n} silfur.",
                    "vedja_lose": "Kölski hlær og hirðir pyngjuna: −{n} silfur. Sæmundur yppir "
                                  "öxlum.",
                    "vedja_empty": "Þú átt ekkert að veðja. Kölski lítur ekki við þér.",
                    "rad": "Sæmundur dregur kort í sandinn með stafnum sínum. Nú þekkir þú "
                           "hæðina."},
    },
    "marbendill": {
        "title": "Marbendill",
        "prompt": "[E] Tala við marbendilinn",
        "lines": ("Lítill, sæblautur maður með stórt höfuð situr í polli og þegir.",
                  "Marbendill hlær aðeins að því sem mennirnir sjá ekki sjálfir."),
        "options": {"borga": "Gefa honum {n} silfur",
                    "leave": "Láta hann eiga sig"},
        "results": {"borga": "Þá hló marbendill, þrisvar. Kortið sýnir það sem þú sást ekki.",
                    "leave": "Hann horfir á eftir þér og þegir."},
    },
    "huldufolk": {
        "title": "Huldufólk á faraldsfæti",
        "prompt": "[E] Hlusta",
        "lines": ("Bjöllur klingja og blá ljós líða gegnum hellinn: huldufólkið flytur búferlum.",
                  "Sá sem stendur kyrr og þegir meðan það fer hjá fær laun. Sá sem hreyfir sig "
                  "fær ekkert."),
        "options": {"kyrr": "Standa kyrr og þegja",
                    "leave": "Ganga burt"},
        "results": {"kyrr_ok": "Lestin fer hjá. Sú síðasta leggur stein við fætur þér.",
                    "kyrr_fail": "Þú hreyfðir þig. Ljósin slokkna og lestin er horfin.",
                    "leave": "Þú gengur burt og bjöllurnar þagna að baki þér."},
    },
}

EVENT_TEXT_V39 = {
    "banners": {
        "dys": "Sá dauði rís!",
        "baeli": "Útilegumenn!",
        "marbendill": "Þá hló marbendill.",
        "huldufolk": "Stattu kyrr.",
    },
}

PROMPTS = {f"event_{eid}": text["prompt"]
           for table in (EVENT_TEXT, EVENT_TEXT_P21) for eid, text in table.items()}

# ── Opnanir (V21): afrek → atburður / fundur ──────
UNLOCKS = (
    ("event", "dys", "first_light"),
    ("event", "tilberasmjor", "last_drop"),
    ("event", "nykurtjorn", "rooms40"),
    ("event", "baeli", "sling"),
    ("event", "graskinna", "perseverance"),
    ("encounter", "saemundur", "master"),
    ("encounter", "marbendill", "collector"),
    ("encounter", "huldufolk", "dancer"),
)

# ── Myndir (EXTRA_SPRITES) ────────────────────────
SPRITES = {
    # Dys: grjóthrúga við veginn, mosi við rætur
    "v39_dys": dict(eye="#B9BED0", grid=[
        "..........xxxx..........",
        ".........xGggGx.........",
        "........xGgssgGx........",
        "........xGGggGGx........",
        ".......xxxxxxxxxx.......",
        "......xGgsgxGggsGx......",
        "......xGggGxGgggGx......",
        ".....xxxGGxxxGGGxxx.....",
        "....xGgsgxGgsgxGggGx....",
        "....xGgggxGgggxGgggx....",
        "...xxGGGxxxGGGxxGGGxx...",
        "..xGgsgxGgggsgxGgsgGGx..",
        "..xGgggxGgggggxGgggGGx..",
        ".xxGGGxxxGGGGxxxGGGGxxx.",
        ".xGgsggGxGgsgGxGgsgggGx.",
        ".xGggggGxGgggGxGgggggGx.",
        "UuxGGGGxxxGGGxxxGGGGGxuU",
        "uUUxxxxxuUxxxxUuxxxxxUUu",
        ".uUUuUUuuUUUuUUUUuUUuU..",
    ]),
    # Rofin dys: steinarnir dreifðir og myrk hola
    "v39_dys_rofin": dict(eye="#FFF1B8", grid=[
        "........xx......xx......",
        ".......xGgx....xgGx.....",
        "..xx...xGGx.xx.xGGx..xx.",
        ".xGgx...xx.xGgx.xx..xGgx",
        ".xGGx.....xxGGxx....xGGx",
        "..xx...xxKKKKKKKKxx..xx.",
        "......xKKKK*kk*KKKKx....",
        "....xxKKkkkkkkkkkkKKxx..",
        "UuxxGGxKKKKKKKKKKKKxGGxu",
        "uUUxxxxxxxxxxxxxxxxxxxUu",
        ".uUUuUUuuUUUuUUUUuUUuU..",
    ]),
    # Tilberasmjör: gul smjörskaka á steini
    "v39_smjor": dict(eye="#FFF1B8", grid=[
        "....xxxxxxxx....",
        "...xYYYYYYYYx...",
        "..xYyyyyyyyyYx..",
        "..xY*yyyyyyyyx..",
        "..xyyyyyyyyyTx..",
        "..xTyyyyyyyTTx..",
        "..xxTTTTTTTTxx..",
        ".xGGxxxxxxxxGGx.",
        "xGgsgggggggggGGx",
        "xGgggggggggggGGx",
        "xxGGGGGGGGGGGGxx",
        ".xxxxxxxxxxxxxx.",
    ]),
    "v39_smjor_tomt": dict(eye="#FFF1B8", grid=[
        ".....T..t..T....",
        "...t.TttTTt..t..",
        ".xGGxxxxxxxxGGx.",
        "xGgsgggggggggGGx",
        "xGgggggggggggGGx",
        "xxGGGGGGGGGGGGxx",
        ".xxxxxxxxxxxxxx.",
    ]),
    # Nykurinn: grár hestur við tjörn (hófarnir snúa öfugt)
    "v39_nykur": dict(eye="#B8F0FF", grid=[
        ".....xx.................",
        "....xsgx................",
        "...xsgggxx..............",
        "..xs*gggggx.............",
        ".xsgggxxsgx.............",
        ".xggx..xsggx............",
        "..xx....xsggxxxxxxxx....",
        "........xsggggggggggx...",
        "........xsgggggggggggx..",
        "........xsgggggggggGgxx.",
        ".........xggGGGGGGGgx.gx",
        ".........xgx.xgx.xgx..xg",
        ".........xgx.xgx.xgx...x",
        ".........xxs.xxs.xxs....",
        "..xxxxxxxxxxxxxxxxxxxxx.",
        ".xBBbbbbbBBBBbbbbbBBBBBx",
        "xBbbcbbbbBBbbbbcbbbbBBBx",
        "xBBbbbbBBBbbbbbbbbBBBBBx",
        ".xxBBBBBBBBBBBBBBBBBBxx.",
        "...xxxxxxxxxxxxxxxxxx...",
    ]),
    # Tjörnin ein (hesturinn farinn)
    "v39_tjorn": dict(eye="#7FD3E8", grid=[
        "..xxxxxxxxxxxxxxxxxxxxx.",
        ".xBBbbbbbBBBBbbbbbBBBBBx",
        "xBbbcbbbbBBbbbbcbbbbBBBx",
        "xBBbbbbBBBbbbbbbbbBBBBBx",
        ".xxBBBBBBBBBBBBBBBBBBxx.",
        "...xxxxxxxxxxxxxxxxxx...",
    ]),
    # Útilegumannabæli: pottur yfir eldi á hlóðum (tveir rammar)
    "v39_baeli_0": dict(eye="#FFD166", grid=[
        ".........xxxxxx.........",
        "........xKKKKKKx........",
        ".......xKkkkkkkKx.......",
        "......xKxxxxxxxxKx......",
        "......xKKKKKKKKKKx......",
        "......xKKGKKKKKKKx......",
        ".......xKKKKKKKKx.......",
        "........xxxxxxxx........",
        ".........x.r.yx.........",
        "........r.ryyrr.........",
        ".......rryy*yyrr........",
        ".......royyYyyor........",
        "......xxoyyYYyoxx.......",
        ".....xGgxNnnnnNxgGx.....",
        ".....xGGxxxxxxxxGGx.....",
        "......xx.........xx.....",
    ]),
    "v39_baeli_1": dict(eye="#FFD166", grid=[
        ".........xxxxxx.........",
        "........xKKKKKKx........",
        ".......xKkkkkkkKx.......",
        "......xKxxxxxxxxKx......",
        "......xKKKKKKKKKKx......",
        "......xKKGKKKKKKKx......",
        ".......xKKKKKKKKx.......",
        "........xxxxxxxx........",
        ".........xr.y.x.........",
        ".........rryyr.r........",
        "........rryy*yyr........",
        ".......royyYYyor........",
        "......xxoyyYYyoxx.......",
        ".....xGgxNnnnnNxgGx.....",
        ".....xGGxxxxxxxxGGx.....",
        "......xx.........xx.....",
    ]),
    # Gráskinna: opin bók í gráu skinni á steini; stafirnir glóa
    "v39_graskinna": dict(eye="#7FD3E8", grid=[
        "..xxxxxx.xxxxxx.",
        ".xsggggsxsggggsx",
        ".xgG*GggxgG*Ggx.",
        ".xgggGggxggGggsx",
        ".xg*GGggxggG*ggx",
        ".xggggggxggggggx",
        ".xgGG*ggxg*GGggx",
        ".xsggggsxsggggsx",
        "..xxxxxxNxxxxxx.",
        "...xGGGGGGGGGx..",
        "..xGgsggggggGGx.",
        "..xGgggggggggGx.",
        "..xxGGGGGGGGGxx.",
        "...xxxxxxxxxxx..",
    ]),
    # Sæmundur fróði: maður í svartri kápu á steini, með staf
    "v39_saemundur": dict(eye="#FFD166", grid=[
        "..........xxxx..........",
        ".........xKkkKx.........",
        "........xKkkkkKx........",
        "........xKhhhhKx........",
        "........xKh*h*Kx........",
        "........xKhhhhKx........",
        "........xKKhhKKx........",
        ".......xKkKKKKkKx.......",
        "......xKkkkkkkkkKx......",
        "......xKkkKkkKkkKx......",
        ".....xKkkkKkkKkkkKx.T...",
        ".....xKkkKkkkkKkkKxT....",
        ".....xKkkKkkkkKkkKT.....",
        ".....xKkkkkkkkkkkTx.....",
        "....xGxKkkkkkkkkTKx.....",
        "...xGgxxKKKKKKKTKxGx....",
        "..xGgsgggggggggggggGx...",
        "..xGgggggggggggggggGx...",
        "..xxGGGGGGGGGGGGGGGxx...",
        "...xxxxxxxxxxxxxxxxx....",
    ]),
    # Marbendill: lítill maður með stórt höfuð í polli
    "v39_marbendill": dict(eye="#B8F0FF", grid=[
        "....xxxxxxx.....",
        "...xuUUUUUux....",
        "..xuUUUUUUUux...",
        "..xU*UUUU*UUx...",
        "..xUUUUUUUUUx...",
        "..xUUUkkkUUUx...",
        "...xxUUUUUxx....",
        "....xUuUuUx.....",
        "...xUUUUUUUx....",
        "...xUxUUUxUx....",
        ".xxxCxxxxxxCxxx.",
        "xCccCCCccCCCcCCx",
        "xCCcCCCCcCCcCCCx",
        ".xxCCCCCCCCCCxx.",
        "...xxxxxxxxxx...",
    ]),
    # Huldufólk: bjalla og blátt ljós á steini (lestin fer hjá)
    "v39_bjalla": dict(eye="#7FD3E8", grid=[
        ".......x........",
        "......xcx.......",
        ".....xc*cx......",
        ".....xcccx......",
        "......xcx.......",
        ".......x........",
        "......xTx.......",
        "......xTx.......",
        ".....xyyyx......",
        ".....xyYyx......",
        "....xyyyyyx.....",
        "....xxxyxxx.....",
        "...xGGGGGGGx....",
        "..xGgsgggggGx...",
        "..xGgggggggGx...",
        "..xxxxxxxxxxx...",
    ]),
    # Huldufólk í lestinni (8 × 12): hetta, blá kápa og blátt ljós á stöng
    "v39_huldu_0": dict(eye="#7FD3E8", grid=[
        "...x....",
        "..xxx...",
        ".xsssx..",
        ".xs*sx..",
        "..xsx.c.",
        ".xbbbxT.",
        "xbbbbbx.",
        "xbbbbbx.",
        ".xbbbx..",
        ".xbxbx..",
        ".xb.xb..",
        ".x...x..",
    ]),
    "v39_huldu_1": dict(eye="#7FD3E8", grid=[
        "...x....",
        "..xxx...",
        ".xsssx..",
        ".xs*sx..",
        "..xsx..c",
        ".xbbbx.T",
        "xbbbbbxx",
        "xbbbbbx.",
        ".xbbbx..",
        ".xbxbx..",
        "..bxb...",
        "..x.x...",
    ]),
}


def register(reg):
    reg.config("EVENTS", dict(EVENTS))
    reg.config("EVENTS_P21", dict(EVENTS_P21))
    reg.strings("EVENT_TEXT", dict(EVENT_TEXT))
    reg.strings("EVENT_TEXT_P21", dict(EVENT_TEXT_P21))
    reg.strings("EVENT_TEXT_V39", dict(EVENT_TEXT_V39))
    reg.strings("PROMPTS", dict(PROMPTS))
    reg.sprites(SPRITES)
    titles = {**{k: v["title"] for k, v in EVENT_TEXT.items()},
              **{k: v["title"] for k, v in EVENT_TEXT_P21.items()}}
    for kind, ident, aid in UNLOCKS:
        reg.unlock(kind, ident, aid, titles[ident])
