"""V10 · Leiðsögn og svörun (PLAN-V3.md, 6. kafli): efni pakkans.

- `strings.GUIDE_TEXT[id] = {"title", "line"}`: textarnir 36 orðrétt úr pakkalýsingunni
  (18 reglur, 15 verur `e:<id>` og 3 Bossar `b:<id>`; titill vera og Bossa er
  `ENEMY_NAMES[id]`). `guide.card_text` les þá; spjöld vera og Bossa síðari pakka koma
  úr `content.REGISTRY.cards` (`card=` í `reg.enemy`/`reg.boss`).
- `strings.HINTS`: "secondary" og "map". `strings.BANNERS["shadow_gone"]`,
  `strings.PROMPTS["brazier_poor"]`.
- `config.GUIDE`: allar tölur leiðsagnarinnar (spjöld, ábendingar, gólfmerking, svörun).
- `sprites.EXTRA_SPRITES["v10_mus"]`: músartákn gólfmerkingarinnar (7 × 10; viðbót ritara).
"""

from ... import strings

# Röð spjaldanna í töflu pakkalýsingarinnar (★ = áríðandi: low_oil, empty, shadow).
RULE_TEXT = {
    "oil": ("Lýsið er ljósið þitt",
            "Það brennur án afláts. Því minna lýsi, því minni ljóshringur."),
    "oil_get": ("Lýsi fæst víða",
                "Úr tunnum, úr föllnum óvinum og eitt fyrir hvert högg sem hittir."),
    "telegraph": ("Rautt þýðir hætta",
                  "Rautt á gólfinu sýnir hvar höggið lendir. Farðu af því."),
    "dash_safe": ("Dash ver þig",
                  "Meðan á Dash stendur særir ekkert þig. Farðu beint í gegnum höggið."),
    "dark": ("Augu í myrkrinu",
             "Utan ljóssins eru óvinir fljótari og þú sérð aðeins augun."),
    "brazier_lit": ("Eldstæðið logar áfram",
                    "Það lýsir herbergið þótt lampinn þinn dofni."),
    "flare_what": ("Blossi",
                   "Vankar alla í kring um stund og sýnir það sem felur sig."),
    "low_oil": ("Lýsið er að klárast",
                "Finndu tunnu eða sláðu óvin. Tómur lampi kallar á Skuggabaldur."),
    "empty": ("Lampinn er tómur",
              "Náðu í lýsi strax. Eftir átta sekúndur kemur Skuggabaldur."),
    "shadow": ("Skuggabaldur",
               "Hann verður ekki drepinn. Náðu í lýsi og hann hverfur um leið."),
    "seal": ("Innsigli brotið",
             "Hreinsaðu fjögur bardagaherbergi og hliðið að Boss-salnum opnast."),
    "gate": ("Hliðið er opið",
             "Boss-salurinn er rauði reiturinn á kortinu. Haltu Tab til að sjá það."),
    "elite": ("Elite",
              "Sterkur óvinur með gyllta útlínu. Hann skilur eftir hjarta og "
              "Rauðskinnublað."),
    "rune": ("Rúnasteinn",
             "Veldu eina rún. Hún fylgir þér út þetta run."),
    "merchant": ("Huldukonan",
                 "Hún selur lýsi, líf og rún fyrir silfrið sem þú hefur safnað í þessu "
                 "runi."),
    "silver": ("Silfur",
               "Það fer heim með þér þótt ljósið slokkni. Amma prjónar úr því flíkur."),
    "stairs": ("Stiginn",
               "Líf og lýsi fylgja þér niður á næstu hæð."),
    "stave": ("Rauðskinnublað",
              "Galdrastafur sem gildir út þetta run. Veldu annan af tveimur."),
}

# Verur (titill = ENEMY_NAMES[id]); Skuggabaldur hefur spjaldið "shadow".
ENEMY_LINES = {
    "draugur": "Í myrkri tekur hann hálft damage. Haltu honum inni í ljósinu.",
    "tilberi": "Hann stelur lýsi og flýr. Dreptu hann á flóttanum og þú færð meira til "
               "baka.",
    "utilegumadur": "Hann kastar þegar línan verður heil. Stígðu til hliðar eða bak við "
                    "stólpa.",
    "utburdur": "Vælið dofnar lampann um stund en meiðir ekki.",
    "nykur": "Hann æðir beint áfram. Láttu hann hlaupa á vegg: þá er hann vankaður.",
    "skoffin": "Dash-aðu þvert á línuna eða blindaðu það með Blossa.",
    "skotta": "Kuldaskýið étur lýsi. Farðu strax út úr því.",
    "stufur": "Þeir koma þrír saman. Láttu þá hópast og taktu þá í einni sveiflu.",
    "hurdaskellir": "Dash-aðu í gegnum bylgjuna og sláðu meðan hann jafnar sig.",
    "ketkrokur": "Krókurinn dregur þig til hans. Dash-aðu þvert á rauðu línuna.",
    "kertasnikir": "Hann slekkur á eldstæðunum. Stöðvaðu hann áður en hann nær loganum.",
    "sending": "Hún fer í gegnum veggi og finnur þig alltaf. Eitt högg dugar.",
    "haugbui": "Hann fer aldrei langt frá haugnum sínum. Blossi slekkur haugaeldinn.",
    "gluggagaegir": "Hann hreyfist ekki meðan þú horfir á hann í ljósi. Snúðu aldrei baki "
                    "við honum.",
    "thorgeirsboli": "Láttu hann hlaupa á vegg. Húðslóðin hægir á þér; Blossi brennir hana.",
}

BOSS_LINES = {
    "natttroll": "Láttu það hlaupa á vegg. Vankað tröll dagar uppi í ljósi Blossa eða "
                 "eldstæðis.",
    "jolakottur": "Hann sést aðeins í ljósi. Kveiktu á eldstæðunum. Blossi sýnir hann um "
                  "stund.",
    "gryla": "Þegar Myrkrið skellur á særist hún ekki fyrr en öll fjögur eldstæðin loga.",
}

URGENT = ("low_oil", "empty", "shadow")

# Myndin vinstra megin á spjaldinu: sprite (×2), ("eyes", sprite), ("elite", sprite),
# "ring" (rauður hringur) eða None. Verur og Bossar: sprite verunnar.
RULE_PICTURES = {
    "oil": "u_lukt", "oil_get": "tunna", "telegraph": "ring", "dash_safe": "sunna",
    "dark": ("eyes", "draugur"), "brazier_lit": "eldstaedi_lit", "flare_what": "u_lukt",
    "low_oil": "u_lukt", "empty": "u_lukt", "shadow": "skuggabaldur", "seal": None,
    "gate": None, "elite": ("elite", "draugur"), "rune": "runasteinn",
    "merchant": "huldukona", "silver": "silfur", "stairs": "stigi", "stave": None,
}

HINTS = {
    "secondary": "RMB: sérárás ({cost} lýsi)",
    "map": "Tab: kort",
}
# Orðin sem svífa upp (FloatTexts): höggið hafði engin áhrif; lýsi breyttist um 6 eða meira.
WORDS = {
    "blocked": "Ósæranlegur",
    "oil_loss": "−{n}",
    "oil_gain": "+{n}",
    "floor_move": "W A S D",        # gólfmerking upphafsherbergisins
    "floor_dash": "Bil",
}
BANNERS = {"shadow_gone": "Skuggabaldur hörfar undan ljósinu."}
PROMPTS = {"brazier_poor": "Of lítið lýsi ({cost})"}

GUIDE = {
    # Spjöldin (GuideCard, GuideDirector)
    "scan_ms": 250,                 # verur og hlutir skoðaðir á 250 ms fresti
    "card_in_ms": 180,              # rennur inn
    "card_show_ms": 6000,           # sést
    "card_out_ms": 300,             # dofnar
    "card_slide_px": 8,             # rennur niður um 8 px (ekki upp í borðareitinn y < 116)
    "card_gap_ms": 10000,           # minnst frá því síðasta spjald fór að dofna
    "card_max": 8,                  # venjuleg spjöld í runi (★ og Boss-spjöld ekki talin)
    "queue_max": 3,                 # bið mest 3
    "queue_wait_ms": 20000,         # spjald sem hefur beðið 20 s fellur út ómerkt
    "card_text_w": 428,             # lína sem kemst ekki fyrir brotnar í tvær
    "card_tall_h": 74,              # … og ramminn verður 74 px hár
    "card_title_size": 22,
    "card_line_size": 18,
    "card_small_size": 16,          # tvær línur
    "card_pic_scale": 2,            # mynd ×2 (×1 ef hún kemst ekki fyrir)
    "low_oil_times": 3,             # ★ low_oil fyrstu 3 skiptin (g:low_oil:1–3)
    # Kveikjur spjalda
    "oil_below": 70,                # "oil": lýsi fer fyrst undir 70
    "oil_get_below": 45,            # "oil_get": lýsi fer fyrst undir 45
    "dash_safe_hits": 2,            # "dash_safe": annað player_hit
    "dark_px": 160,                 # "dark": vakandi óvinur utan ljóss innan 160 px …
    "dark_ms": 1000,                # … í 1 s
    "prop_px": 60,                  # rúnasteinn, Huldukonan, stigi innan 60 px
    # Takkaábendingar
    "move_done_px": 48,             # "move" hverfur eftir 48 px göngu
    "secondary_hits": 3,            # "secondary" eftir þrjú högg sem hitta …
    "secondary_min_oil": 30,        # … ef lýsi ≥ 30
    "map_rooms": 3,                 # "map" í þriðja ólíka herberginu
    "hint_fade_ms": 300,            # urgent: fyrri ábendingin dofnar á 300 ms; dismiss eins
    "hint_panel_alpha": 200,        # dökkur grunnur undir ábendingu
    "hint_panel_pad": 12,
    # Gólfmerking (upphafsherbergi 1. hæðar í þremur fyrstu runum)
    "floor_runs": 3,
    "floor_dy": 32,                 # 32 px fyrir neðan upphafsstað Sunnu
    "floor_gap": 56,                # 56 px á milli
    "floor_alpha": 90,              # PALETTE["g"], alpha 90
    "floor_text_size": 12,          # letur í heimshnitum (×2 á skjánum)
    # Svörun (E2)
    "blocked_ms": 1200,             # „Ósæranlegur“ mest einu sinni á 1200 ms per veru
    "blocked_sparks": 4,            # grár neisti: "hit" með 4 ögnum
    "float_size": 18,               # FloatTexts: 18 px …
    "float_rise_px": 20,            # … 20 px …
    "float_ms": 600,                # … á 600 ms (eins og damage-tölur)
    "float_lift_px": 14,            # byrjar yfir höfði verunnar (heims-px)
    "float_pool": 8,
    "oil_float_min": 6,             # lýsi breytist um 6 eða meira í einu
    "deny_shake_px": 4,             # neitun: reitur hristist 4 px …
    "deny_shake_ms": 150,           # … í 150 ms
    "deny_oil_ms": 200,             # lýsismælirinn blikkar í 200 ms
    "deny_prompt_ms": 600,          # [E]-ábendingin dimm í 600 ms
    "shadow_pulse_alpha": 110,      # tómur mælir púlsar meðan Skuggabaldur er á ferli
    "addon_banner_ms": 2400,        # löngu borðarnir (bragur, Galdraveður, Haugbúi, Boli)
}

# Músartákn gólfmerkingarinnar (7 × 10): vinstri hnappurinn fylltur (LMB: árás).
MOUSE_SPRITE = {
    "eye": "#FFFFFF",
    "grid": [
        "..ggg..",
        ".gggg.g",
        "ggggg.g",
        "ggggg.g",
        "ggggggg",
        "g.....g",
        "g.....g",
        "g.....g",
        ".g...g.",
        "..ggg..",
    ],
}


def guide_text():
    """GUIDE_TEXT: reglurnar 18, verurnar 15 og Bossarnir 3 (36 textar)."""
    names = strings.ENEMY_NAMES
    out = {key: {"title": title, "line": line} for key, (title, line) in RULE_TEXT.items()}
    for eid, line in ENEMY_LINES.items():
        out[f"e:{eid}"] = {"title": names.get(eid, eid), "line": line}
    for bid, line in BOSS_LINES.items():
        out[f"b:{bid}"] = {"title": names.get(bid, bid), "line": line}
    return out


def guide_cards():
    """GUIDE_CARDS[id] = {"picture", "urgent"} fyrir reglurnar 18 (verur og Bossar: sprite
    verunnar, aldrei ★)."""
    return {key: {"picture": RULE_PICTURES[key], "urgent": key in URGENT}
            for key in RULE_TEXT}


def register(reg):
    reg.strings("GUIDE_TEXT", guide_text())
    reg.strings("HINTS", dict(HINTS))
    reg.strings("BANNERS", dict(BANNERS))
    reg.strings("PROMPTS", dict(PROMPTS))
    reg.strings("GUIDE_WORDS", dict(WORDS))
    reg.config("GUIDE", dict(GUIDE))
    reg.config("GUIDE_CARDS", guide_cards())
    reg.sprites({"v10_mus": MOUSE_SPRITE})
