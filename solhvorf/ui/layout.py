"""Rammar og akkerispunktar UI-eininga úr töflunum í kafla 14 (1280 × 720).

Aðeins gögn. Rammar: {"rect": (x, y, w, h)} þar sem (x, y) er efra vinstra
horn. Texti: {"pos": (x, y), "size": n, "align": ...} þar sem
- "center": textinn er miðjaður um (x, y) lárétt og lóðrétt,
- "right":  hægri brún í x, miðjaður lóðrétt um y,
- "left":   vinstri brún í x, miðjaður lóðrétt um y.
"""

from ..config import COLORS, UI

BUTTON_FONT = 24          # leturstærð hnappatexta
DIM_ALPHA = 170           # dimma yfir run-myndinni (overlay-skjáir)
LIST_DIM_ALPHA = 232      # dimma Stillinga, Achievements og Tölfræði (yfir aðalvalmynd)

# ── Skjár: Aðalvalmynd (MainMenuState) ─────────────
MAIN_MENU = {
    "title": {"pos": (640, 150), "size": 120, "align": "center"},
    "story": {"pos": (640, 250), "size": 24, "align": "center"},
    "btn_play": {"rect": (480, 330, 320, 52)},
    "btn_ach": {"rect": (480, 394, 320, 52)},
    "btn_stats": {"rect": (480, 458, 320, 52)},
    "btn_settings": {"rect": (480, 522, 320, 52)},
    "btn_quit": {"rect": (480, 586, 320, 52)},
    "silver": {"pos": (1248, 680), "size": 22, "align": "right"},
    "version": {"pos": (32, 680), "size": 16, "align": "left"},
}

# ── Skjár: Pása og kort (PauseState) ───────────────
PAUSE = {
    "panel_runes": {"rect": (60, 140, 340, 440)},
    "panel_menu": {"rect": (440, 140, 400, 440)},
    "title": {"pos": (640, 200), "size": 44, "align": "center"},
    "btn_resume": {"rect": (480, 250, 320, 52)},
    "btn_settings": {"rect": (480, 314, 320, 52)},
    "btn_abandon": {"rect": (480, 378, 320, 52)},
    "btn_menu": {"rect": (480, 442, 320, 52)},
    "panel_map": {"rect": (880, 140, 340, 440)},
    "run_info": {"pos": (640, 548), "size": 16, "align": "center"},
}
# Rúnalistinn í panel_runes (M5): fyrirsögn og mest 8 línur.
PAUSE_RUNES = {
    "header": {"dx": 20, "dy": 28, "size": 22},          # „Rúnir“, vinstrijafnað
    "first_row_dy": 60,                                   # efri brún fyrstu línu frá spjaldi
    "row_h": 46,
    "max": 8,
    "glyph": {"dx": 20, "size": (24, 32), "width": 2},
    "name": {"dx": 58, "dy": 10, "size": 18},             # miðja línu (dy) frá efri brún línu
    "effect": {"dx": 58, "dy": 28, "size": 16},
    "pad_right": 14,                                      # bil frá hægri brún að texta
}

# ── Skjár: Rúnaval (RuneChoiceState) ───────────────
RUNE_CHOICE = {
    "title": {"pos": (640, 110), "size": 44, "align": "center"},
    "card_size": (300, 380),
    "card_y": 180,
    "card_x": {1: (490,), 2: (330, 650), 3: (170, 490, 810),
               4: (10, 330, 650, 970)},          # ── V23 ── fjögur spjöld (Gjöf og Boss)
    "glyph": {"y": 215, "size": (100, 140), "unit": 20, "width": 4},
    "name": {"y": 385, "size": 28},
    "meaning": {"y": 410, "size": 18},
    # v3 · V13: áhrifatextinn í STORT ×2 (stærð 22); línubil ≥ hæð letursins + 2
    "effect": {"y": 440, "size": 22, "wrap": 260, "line_h": 24},
    "rarity": {"y": 530, "size": 16},
    "hint": {"pos": (640, 610), "size": 18, "align": "center"},
}

# ── Huldukonan (MerchantState): listarammi Ömmu (kafli 14, „Aðrir skjáir“) ──
MERCHANT = {
    "title": {"pos": (640, 76), "size": 44, "align": "center"},
    "silver": {"pos": (640, 118), "size": 24, "align": "center"},
    "list": {"rect": (240, 150, 800, 414)},
    "row_pitch": 138,                    # 3 línur, 138 px hver
    "row_pad": 12,                       # lína (252, 162 + n × 138), 776 × 120
    "row_h": 120,
    "icon": {"dx": 24, "size": (72, 96), "sprite_scale": 4, "glyph_width": 3},
    "name": {"dx": 128, "dy": 40, "size": 28},
    "desc": {"dx": 128, "dy": 74, "size": 22, "wrap": 520, "line_h": 24},   # V13: STORT ×2
    "price": {"dx": 24, "size": 28},     # hægrijafnað, dx frá hægri brún línu
    "hint": {"pos": (640, 612), "size": 18, "align": "center"},
}

# ── Skjár: Amma prjónar (HubState, spjald; kafli 14) ──
AMMA = {
    "title": {"pos": (640, 76), "size": 44, "align": "center"},
    "silver": {"pos": (640, 118), "size": 24, "align": "center"},
    "list": {"rect": (240, 150, 800, 414)},
    "row_pitch": 69,                     # 6 línur, 69 px hver
    "row_pad": 12,                       # lína (252, 159 + n × 69), 776 × 60
    "row_top": 9,                        # 9 px inndráttur efst svo sex línur rúmist í 414 px (kafli 14 segir 162: 3 px út fyrir)
    "row_h": 60,
    "name": {"dx": 20, "size": 24},      # vinstrijafnað, miðjað lóðrétt í línu
    "effect": {"dx": 200, "size": 18},
    "dots": {"right": 860, "radius": 7, "gap": 22, "width": 2},   # hægri brún síðasta punkts
    "btn_buy": {"rect": (880, 169, 140, 40)},                     # y + n × 69
    "btn_size": 24,
    "amma": {"rect": (120, 300, 96, 96), "sprite_scale": 6},
    "hint": {"pos": (640, 612), "size": 18, "align": "center"},
}

# ── Vopnakistan (HubState, spjald; kafli 14, „Aðrir skjáir“) ──
WEAPON_CHEST = {
    "title": {"pos": (640, 76), "size": 44, "align": "center"},
    "silver": {"pos": (640, 118), "size": 24, "align": "center"},
    "list": {"rect": (240, 150, 800, 414)},
    "row_pitch": 103,                    # 4 línur, 103 px hver
    "row_pad": 12,                       # lína (252, 162 + n × 103), 776 × 85
    "row_h": 85,
    "icon": {"dx": 24, "size": (64, 64), "sprite_scale": 4},
    "name": {"dx": 112, "dy": 28, "size": 28},
    "style": {"dx": 112, "dy": 60, "size": 18},
    "status": {"dx": 24, "dy": 28, "size": 24},   # hægrijafnað, dx frá hægri brún línu
    "hint": {"pos": (640, 612), "size": 18, "align": "center"},
    # ── V28 ── sjö vopn, fjórar línur sýnilegar; ▲ / ▼ (pixel-örvar á 2 px neti, 4 raðir
    # 1, 3, 5, 7 reita) rétt ofan og neðan við listarammann þegar meira er til
    "visible_rows": 4,
    "arrows": {"x": 640, "up_y": 140, "down_y": 568, "cell": 2, "rows": 4},
}

# ── Stillingar (SettingsState): listarammi Ömmu (kafli 14, „Aðrir skjáir“) ──
SETTINGS = {
    "title": {"pos": (640, 76), "size": 44, "align": "center"},
    "list": {"rect": (240, 150, 800, 414)},
    "row_pitch": 46,                     # 9 línur, 46 px hver
    "row_pad": 12,                       # lína (252, 154 + n × 46), 776 × 40
    "row_top": 4,                        # 4 px inndráttur efst svo níu línur rúmist í 414 px
    "row_h": 40,
    "hint": {"pos": (640, 612), "size": 18, "align": "center"},
}
# Lína með Slider eða Toggle (ui/widgets.py); dx frá vinstri brún línu, right_dx frá hægri.
SETTINGS_ROW = {
    "label": {"dx": 20, "size": 22},                     # vinstrijafnað, miðjað lóðrétt
    "track": {"dx": 360, "right_dx": 90, "h": 8},        # sleðabraut
    "knob": {"w": 6, "h": 20},                           # merki við gildið á brautinni
    "switch": {"right_dx": 90, "size": (52, 24)},        # rofi (hægri brún í right_dx)
    "value": {"right_dx": 20, "size": 22},               # „80%“ / „Á“ / „Af“, hægrijafnað
}
# ── V19 ── Stillingar: flipastika (endar við x 936, svo „Loka“ rúmist hægra megin) og
# „Loka“ á listaskjánum sex (Stillingar, Achievements, Tölfræði, Amma, Vopnakistan,
# Huldukonan), utan listarammans 240–1040 × 150–564
SETTINGS_TABS = (240, 114, 696, 30)
LIST_CLOSE = (944, 108, 96, 32)

# ── Skjár: Game over og sigur (GameOverState / VictoryState) ──
GAME_OVER = {
    "title": {"pos": (640, 150), "size": 72, "align": "center"},
    "cause": {"pos": (640, 214), "size": 22, "align": "center"},
    "stats": {"rect": (340, 250, 600, 250), "size": 24},
    "silver": {"pos": (640, 540), "size": 36, "align": "center"},
    "ach": {"pos": (640, 580), "size": 18, "align": "center"},
    # v3 · V20: þrír hnappar (voru 400 og 660); „Aftur út í nóttina“ aftast
    "btn_hub": {"rect": (270, 620, 220, 52)},
    "btn_menu": {"rect": (530, 620, 220, 52)},
    "btn_again": {"rect": (790, 620, 220, 52)},
    "seed": {"pos": (32, 680), "size": 16, "align": "left"},    # kafli 13: seed á lokaskjá
    # ── v3 · V20 ── spjöldin „NÆST“ (Game over og sigur) og „RÁÐ ÖMMU“ (aðeins Game
    # over), samhverf um töfluna; mynd banamanns vinstra megin við orsakarlínuna
    "next": {"rect": (40, 250, 280, 250)},
    "advice": {"rect": (960, 250, 280, 250)},
    "killer": {"box": 48, "gap": 12},       # reitur 48 × 48; hægri brún 12 px frá texta
}
GAME_OVER_STATS_PAD = 32    # bil frá hlið spjalds að heiti (vinstri) og gildi (hægri)
GAME_OVER_STATS_ROWS = 5    # Tími · Hæð · Kills · Damage · Rúnir, jafnt dreift lóðrétt
# v3 · V20: innihald hliðarspjaldanna („NÆST“, „RÁÐ ÖMMU“); dy frá efri brún spjalds
GAME_OVER_SIDE = {
    "pad": 20,                              # vinstri og hægri spássía texta
    "title": {"dy": 28, "size": 22},        # fyrirsögn, vinstrijöfnuð, miðja í dy
    "rule_dy": 46,                          # 2 px lína undir fyrirsögn
    "body": {"dy": 60, "size": 18, "line_h": 20},   # efri brún fyrstu línu; 18 px línur
    "item_gap": 8,                          # bil milli lína í „NÆST“
    "bottom_pad": 16,                       # textinn endar svona ofan við neðri brún
    "slide_px": 28,                         # spjöldin renna inn utan frá
}
# ── v3 · V20 (ákvörðun aðallotu, samsetning bylgju 4) ── sigurskjár: hnapparöðin færð til
# hægri (x 530, 790, 1050; sama breidd og y) svo Amma og Sunna við bæinn sjáist
# (states/victory.PEOPLE, x 268 og 316, fætur y 670–674); Game over heldur GAME_OVER
VICTORY_BUTTONS = {
    "btn_hub": {"rect": (530, 620, 220, 52)},
    "btn_menu": {"rect": (790, 620, 220, 52)},
    "btn_again": {"rect": (1050, 620, 220, 52)},
}
# ── V41 ── sigurskjár: sólarupprásin ein á skjánum fyrstu 4 s; svo rennur yfirlitið inn
# frá hægri brún og endar í hægri þriðjungi (rect: x 853–1253, y 140–600). Titill, orsök,
# tafla, silfur, „Nýtt“ og „NÆST“ eru innan rammans; hnapparnir (VICTORY_BUTTONS) og seed
# (GAME_OVER["seed"]) halda sínum stað.
VICTORY_SUMMARY = {
    "rect": (853, 140, 400, 460),
    "title": {"pos": (1053, 164), "size": 44, "align": "center"},
    "cause": {"pos": (1053, 200), "size": 22, "align": "center"},
    "stats": {"rect": (853, 218, 400, 160), "size": 24},
    "silver": {"pos": (1053, 398), "size": 28, "align": "center"},
    "ach": {"pos": (1053, 424), "size": 18, "align": "center", "line_h": 20, "max_lines": 2},
    "next": {"rect": (853, 462, 400, 138)},
}

# ── v3 · V20: staðfesting ofan á pásu (ConfirmState) ──
CONFIRM = {
    "panel": {"rect": (380, 220, 520, 270)},
    "title": {"pos": (640, 268), "size": 44, "align": "center"},
    "body": {"top": 304, "size": 18, "wrap": 440, "line_h": 20},
    "btn_no": {"rect": (410, 410, 220, 52)},
    "btn_yes": {"rect": (650, 410, 220, 52)},
    "dim_alpha": 120,                       # dimma yfir pásunni
}

# ── F3-yfirlag (kafli 27; staðsetning ekki í kafla 14) ──
DEBUG_OVERLAY = {
    "pos": (8, 8), "size": 18, "align": "left", "line_h": 20,
}

# ── HUD (kafli 14, HUD-taflan, einingar 1–14) ──────
HUD = {
    "hearts": {"pos": (24, 14), "size": (42, 48), "max": 5},            # 1
    "oil_bar": {"rect": (32, 66, 244, 22), "text_size": 24},             # 2
    "silver": {"rect": (20, 84, 48, 48), "text_size": 24},               # 3
    "minimap": {"rect": (1032, 32, 216, 132)},                           # 4
    "floor_label": {"pos": (1248, 172), "size": 22, "align": "right",    # 5
                    "line_h": 22},
    "slot_lmb": {"rect": (32, 628, 60, 60)},                             # 6
    "slot_rmb": {"rect": (100, 628, 60, 60)},                            # 7
    "slot_flare": {"rect": (168, 628, 60, 60)},                          # 8
    "slot_dash": {"rect": (236, 628, 60, 60)},                           # 9
    "runes": {"pos": (1248, 648), "size": (34, 40), "align": "right",    # 10
              "max": 8, "glyph_pad": 6, "glyph_width": 2},
    "seals": {"pos": (1248, 620), "size": 22, "align": "right"},         # 11
    "boss_bar": {"rect": (400, 664, 480, 18), "name_size": 28},          # 12
    "banner": {"pos": (640, 96), "size": 44, "align": "center"},         # 13
    "prompt": {"pos": (640, 570), "size": 24, "align": "center"},        # 14
    "hint": {"pos": (640, 530), "size": 24, "align": "center"},          # ábendingar
    "toast": {"rect": (440, 20, 400, 56)},                               # toast (kafli 14)
    # ── v3 · V10 ── regluspjald (GuideCard), beint undir borðareitnum (y 76–116);
    # tvær línur: 74 px hátt (config.GUIDE["card_tall_h"])
    "guide": {"rect": (392, 124, 496, 56)},
}
# Toast: línurnar tvær; dy er lóðrétt miðja línu frá efri brún rammans.
TOAST = {
    "title": {"dy": 17, "size": 16},     # „Achievement opnað“ (text_dim)
    "name": {"dy": 38, "size": 22},      # nafn achievements (text)
    "border": 2,                         # rammi í UI["ok"]
}

# ── Achievements (AchievementsState): listarammi Ömmu (kafli 14, „Aðrir skjáir“) ──
ACHIEVEMENTS = {
    "title": {"pos": (640, 76), "size": 44, "align": "center"},
    "count": {"pos": (640, 118), "size": 24, "align": "center"},
    "list": {"rect": (240, 150, 800, 414)},
    "cols": 4, "rows": 4,
    "card_size": (190, 96),
    "card_pitch": (203, 106),            # spjald (c, r) í (240 + 203c, 150 + 106r)
    "pad": 8,                            # innri spássía spjalds (texti)
    "name": {"dy": 13, "size": 16},      # lóðrétt miðja nafnsins frá efri brún
    "cond": {"dy": 24, "size": 16, "max_lines": 2},   # ── V21 ── mest 2 línur með „Opnar“
    "foot": {"dy": 84, "size": 16},      # lóðrétt miðja dagsetningar eða „n / N“
    "border": 2,
    "hint": {"pos": (640, 612), "size": 18, "align": "center"},
    "rows_visible": 4,                  # ── V21 ── sýnilegar raðir; skrun um eina röð
    "opens": {"dy": 68, "size": 16},    # ── V21 ── lína opnana (dy 68: ákvörðun aðallotu, ekki 66)
}

# ── Tölfræði (StatsState): listarammi Ömmu (kafli 14, „Aðrir skjáir“) ──
STATS = {
    "title": {"pos": (640, 76), "size": 44, "align": "center"},
    "list": {"rect": (240, 150, 800, 414)},
    "left": {"x": (252, 628), "top": 167, "line_h": 20, "size": 16, "gap": 12},
    "right": {"x": (656, 1040), "head_y": 168, "head_size": 18, "top": 186,
              "line_h": 26, "size": 16, "bottom": 556},
    # Dálkar run-sögunnar: (dx frá x = 656, hámarksbreidd); silfur hægrijafnað
    # right_pad frá 1040. v3 · V13: breiddir fyrir pixel-letrið („20.12. 19:39“ er 80 px,
    # „Galdrastafur“ 90 px); vopnatáknið er milli dags og vopns (stats.WEAPON_ICON_DX).
    "cols": {"date": (0, 80), "weapon": (98, 90), "result": (196, 48),
             "floor": (250, 44), "time": (302, 40)},
    "silver": {"right_pad": 12, "w": 40},
    "divider": {"x": 642, "pad": 14},    # lóðrétt lína milli helminganna
    "hint": {"pos": (640, 612), "size": 18, "align": "center"},
}
# ── V38 ── Sagnakverið (CodexState): listarammi Ömmu (sami og Achievements og Tölfræði).
# Vinstri: flokkar sem fyrirsagnir og færslur undir (skrun um eina línu); hægri: mynd ×6
# (minnkuð um heila tölu ef hún rúmast ekki í reitnum), nafn, flokkur, teljari, þrep og
# textareitur sem brýtur línur og skrunar (músarhjólið yfir reitnum).
CODEX = {
    "title": {"pos": (640, 76), "size": 44, "align": "center"},
    "count": {"pos": (640, 118), "size": 24, "align": "center"},
    "list": {"rect": (240, 150, 800, 414)},
    "left": {"x": (252, 512), "top": 160, "bottom": 556, "line_h": 22, "size": 16,
             "dot_dx": 4, "text_dx": 14, "head_dx": 0, "pips_right": 8},
    "left_scroll": {"x": 518, "w": 4},
    "divider": {"x": 530, "pad": 14},
    "image": {"rect": (546, 162, 120, 120), "scale": 6},
    "name": {"pos": (682, 182), "size": 28, "w": 344},
    "cat": {"pos": (682, 212), "size": 16},
    "counter": {"pos": (682, 236), "size": 16},
    "pips": {"pos": (682, 262), "gap": 14},
    "text": {"rect": (546, 292, 476, 264), "size": 16, "head_size": 16, "gap": 10},
    "text_scroll": {"x": 1028, "w": 4},
    "hint": {"pos": (640, 612), "size": 18, "align": "center"},
}

HUD_SPRITE_SCALE = 3       # hjörtu, silfur og tákn í slots: sprite skalað ×3
HUD_TEXT_GAP = 10          # bil frá mæli/tákni að tölu til hægri
SLOT_LABEL_SIZE = 16       # LMB, RMB, Q, BIL undir slots
SLOT_LABEL_GAP = 10        # lóðrétt bil frá neðri brún slots að miðju merkis
SLOT_COST_SIZE = 16        # lýsiskostnaður í efra hægra horni RMB-slots
SLOT_COST_INSET = (5, 9)   # (x, y) frá efra hægra horni að akkeri tölunnar
BOSS_BAR_NAME_POS = (640, 646)   # eining 12: miðja nafns Bossins fyrir ofan stikuna
BOSS_BAR_MARK_W = 2              # lóðrétt strik við phase-þröskulda (px)

# ── Nafnspjald Boss í innkomu (kafli 12, „Innkoma“) ──
BOSS_CARD = {
    "name": {"pos": (640, 300), "size": 72, "align": "center"},
    "line": {"pos": (640, 360), "size": 24, "align": "center"},
    "band": {"rect": (0, 244, 1280, 152), "alpha": 170},   # dökkur borði yfir þveran skjá
}

# ── Kort (Minimap) ─────────────────────────────────
MINIMAP_SCALE = 3          # lítið kort í HUD: 3 px á tile
PAUSE_MAP_SCALE = 4        # stórt kort í pásu: 4 px á tile
TAB_MAP_SCALE = 8          # Tab-kort: 8 px á tile
ROOM_LABEL_SIZE = 16       # F6: tegund herbergis yfir miðju þess

# Litir tegunda herbergja. Rautt (danger) er ALDREI notað hér (kafli 14).
ROOM_COLORS = {
    "start": UI["text"],
    "combat": UI["text_dim"],
    "elite": "#F08A3C",
    "chest": UI["focus"],
    "rune": UI["ok"],
    "merchant": "#3E6FB5",
    "boss": COLORS["heart"],     # #D8413A, hjartarautt eins og á mynd 16
}

# ── Hleðsla (BootState; kafli 14, „Aðrir skjáir“) ──
BOOT = {
    "title": {"pos": (640, 310), "size": 72, "align": "center"},
    "bar": {"rect": (400, 400, 480, 12)},
    "label": {"pos": (640, 436), "size": 18, "align": "center"},
}
