"""V24 · Krossgötur (PLAN-V3.md, pakki V24): efni pakkans.

Milli hæða (stiginn eftir Boss 1. og 2. hæðar, frá öðru runi vistunar) velur Sunna eitt
af tveimur spilum, hvort með einni gjöf og einni kvöð á NÆSTU hæð, eða að þegja til
dögunar (+1 líf). Rökfræðin er í `world/crossroads.py` (dráttur), `addons/v24_krossgotur.py`
(áhrifin, stiginn, táknið í HUD) og `states/crossroads.py` (skjárinn).

- `config.CROSSROADS`: `gifts` og `curses` (tölurnar úr töflum pakkalýsingarinnar; „stats“
  eru breytingar gegnum `modify_stat`: (aðgerð, gildi) með aðgerð "add", "mul" eða "set"),
  `salt` eigin slembiraðar spilanna, `curse_icon_pos` (efra vinstra horn tákns kvaðar í
  HUD, 1280 × 720, á 2 px neti, undir röð galdrastafanna í `addons/staves.py` (y 140–162);
  2 px rammi táknsins byrjar í (32, 168), vinstri brún eins og stafanna)
  og `silence` (+1 líf).
- `strings.CROSSROADS`: textar skjásins, borðans og spilanna (orðrétt úr pakkalýsingunni).
- `EXTRA_SPRITES`: tákn kvaðanna sjö (6 × 6, teiknuð ×2) og álfurinn (16 × 16).
- Opnanir (V21): kvaðirnar `brothaett` og `gustur` opnast með afrekinu `boli_slain`.
"""

GIFT_IDS = ("hjarta", "run", "blad", "silfur", "lysi", "afl")
CURSE_IDS = ("nattmyrkur", "mannfagnadur", "villuljos", "brothaett", "gustur", "tollur",
             "eltur")
LOCKED_CURSES = {"brothaett": "boli_slain", "gustur": "boli_slain"}
ICON_PREFIX = "kv_"                 # tákn kvaðar: f"kv_{id}"
ELF_SPRITE = "kv_alfur"

CROSSROADS = {
    "salt": 0xC055,
    "curse_icon_pos": (34, 170),        # 2 px ramminn (32, 168) flúttar við stafina
    "gifts": {
        "hjarta": {"max_hp": 2},                                # mest PLAYER["hp_cap"]; full lækning
        "run": {"offer": 3},                                    # rúnaval strax, ekki hægt að sleppa
        "blad": {},                                             # Rauðskinnublað við fætur Sunnu
        "silfur": {"silver": 60},
        "lysi": {"stats": {"barrel_oil": ("add", 15)}},         # og lampinn fylltur strax
        "afl": {"stats": {"damage_bonus": ("add", 0.20)}},
    },
    "curses": {
        "nattmyrkur": {"stats": {"drain_mult": ("mul", 1.5)}},
        "mannfagnadur": {"stats": {"fight_budget": ("add", 3)}},    # krókur V21, ekki Elite
        "villuljos": {},                                        # Minimap.blind
        "brothaett": {"max_hp": -2, "min_max_hp": 2},           # +2 aftur á hæðinni á eftir
        "gustur": {"snuff_ms": 20000},
        "tollur": {"stats": {"merchant_price_mult": ("mul", 2.0),
                             "chest_silver_mult": ("set", 0.0)}},
        "eltur": {"stats": {"shadow_delay_ms": ("mul", 0.5)}, "oil_max": 60},
    },
    "silence": {"heal": 1},
}

STRINGS = {
    "title": "KROSSGÖTUR",
    "line": "Álfarnir koma úr öllum áttum. Sá sem þiggur geldur þess.",
    "silence": "Þegja til dögunar",
    "silence_text": "Þú situr kyrr og svarar engu. +1 líf.",
    "hint": "[1] [2] velja · [3] þegja · [Esc] þegja",
    "banner": "Kvöð: {name}",                   # ── samsetning b5 (V24 A) ── texti í pásu
    "pause": "Kvöð: {name}. {text}",            # lína í pásu meðan kvöðin er virk
    "pause_name": "Kvöð: {name}.",              # fyrri línan ef „pause“ rúmast ekki
    "gifts": {
        "hjarta": {"name": "Hjartagull", "text": "+2 hámarkslíf og full lækning."},
        "run": {"name": "Kefli álfanna", "text": "Veldu eina rún af þremur strax."},
        "blad": {"name": "Álfablað", "text": "Blað úr Rauðskinnu bíður þín á næstu hæð."},
        "silfur": {"name": "Álfagull", "text": "+60 silfur."},
        "lysi": {"name": "Lýsiskútur",
                 "text": "Lampinn fylltur og tunnur gefa +15 lýsi á næstu hæð."},
        "afl": {"name": "Álfastál", "text": "+20% damage á næstu hæð."},
    },
    "curses": {
        "nattmyrkur": {"name": "Náttmyrkur", "text": "Lýsið brennur 50% hraðar."},
        "mannfagnadur": {"name": "Mannfagnaður", "text": "Fleiri óvinir í hverjum bardaga."},
        "villuljos": {"name": "Villuljós", "text": "Kortið sýnir ekkert á þessari hæð."},
        "brothaett": {"name": "Brothætt", "text": "−2 hámarkslíf á þessari hæð."},
        "gustur": {"name": "Gustur",
                   "text": "Eldstæði slokkna 20 sekúndum eftir að þú kveikir."},
        "tollur": {"name": "Tollur",
                   "text": "Huldukonan tvöfaldar verð og kistan gefur ekkert silfur."},
        "eltur": {"name": "Eltur", "text": "Skuggabaldur kemur fyrr og lampinn byrjar í 60."},
    },
}

# ── Sprites: tákn kvaðanna (6 × 6, aldrei rauð: kvöð er ekki árás) og álfurinn ──
SPRITES = {
    # Náttmyrkur: mjótt tungl
    "kv_nattmyrkur": dict(eye="#FFFFFF", grid=[
        "..sss.",
        ".ss...",
        "ss....",
        "ss....",
        ".ss...",
        "..sss.",
    ]),
    # Mannfagnaður: augu í myrkrinu
    "kv_mannfagnadur": dict(eye="#FFFFFF", grid=[
        "Y.Y...",
        "......",
        "...Y.Y",
        "......",
        "Y.Y...",
        "......",
    ]),
    # Villuljós: hrævareldur
    "kv_villuljos": dict(eye="#FFFFFF", grid=[
        "...c..",
        "..cc..",
        ".cCc..",
        ".cCCc.",
        "..cc..",
        "......",
    ]),
    # Brothætt: sprungið hjarta (grátt)
    "kv_brothaett": dict(eye="#FFFFFF", grid=[
        "gg..gg",
        "ggg.gg",
        "gg.ggg",
        ".gg.g.",
        "..gg..",
        "......",
    ]),
    # Gustur: vindhviður
    "kv_gustur": dict(eye="#FFFFFF", grid=[
        ".sss..",
        "....s.",
        "ssss..",
        "......",
        ".ssss.",
        ".....s",
    ]),
    # Tollur: peningur
    "kv_tollur": dict(eye="#FFFFFF", grid=[
        ".TTTT.",
        "TttttT",
        "TtTTtT",
        "TtTTtT",
        "TttttT",
        ".TTTT.",
    ]),
    # Eltur: spor sem fylgja
    "kv_eltur": dict(eye="#FFFFFF", grid=[
        "gg....",
        "gg....",
        "...gg.",
        "...gg.",
        "gg....",
        "gg....",
    ]),
    # Álfurinn á krossgötunum: ljóshærður í grænbláum kufli, álfaljós í báðum höndum
    "kv_alfur": dict(eye="#B8F0FF", grid=[
        "................",
        "......YYYY......",
        ".....YYYYYY.....",
        ".....YhhhhY.....",
        ".....Y*hh*Y.....",
        ".....YhhhhY.....",
        "....YYYhhYYY....",
        "....YCCssCCY....",
        ".c.CCCCssCCCC.c.",
        "..hCCCCssCCCCh..",
        "...CCCCCCCCCC...",
        "...CCCCCCCCCC...",
        "...CCCCCCCCCC...",
        "..CCCCCCCCCCCC..",
        "..CsCCsCCsCCsC..",
        "................",
    ]),
}


def register(reg):
    reg.config("CROSSROADS", CROSSROADS)
    reg.strings("CROSSROADS", STRINGS)
    reg.sprites(SPRITES)
    for curse_id, aid in LOCKED_CURSES.items():
        reg.unlock("kvod", curse_id, aid, STRINGS["curses"][curse_id]["name"])
