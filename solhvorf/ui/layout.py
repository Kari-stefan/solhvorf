"""Rammar og akkerispunktar UI-eininga úr töflunum í kafla 14 (1280 × 720).

Aðeins gögn. Rammar: {"rect": (x, y, w, h)} þar sem (x, y) er efra vinstra
horn. Texti: {"pos": (x, y), "size": n, "align": ...} þar sem
- "center": textinn er miðjaður um (x, y) lárétt og lóðrétt,
- "right":  hægri brún í x, miðjaður lóðrétt um y,
- "left":   vinstri brún í x, miðjaður lóðrétt um y.
"""

from ..config import UI

BUTTON_FONT = 24          # leturstærð hnappatexta
DIM_ALPHA = 170           # dimma yfir run-myndinni (overlay-skjáir)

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

# ── Skjár: Game over og sigur (GameOverState / VictoryState) ──
GAME_OVER = {
    "title": {"pos": (640, 150), "size": 72, "align": "center"},
    "cause": {"pos": (640, 214), "size": 22, "align": "center"},
    "stats": {"rect": (340, 250, 600, 250), "size": 24},
    "silver": {"pos": (640, 540), "size": 36, "align": "center"},
    "ach": {"pos": (640, 580), "size": 18, "align": "center"},
    "btn_hub": {"rect": (400, 620, 220, 52)},
    "btn_menu": {"rect": (660, 620, 220, 52)},
}
GAME_OVER_STATS_PAD = 32    # bil frá hlið spjalds að heiti (vinstri) og gildi (hægri)
GAME_OVER_STATS_ROWS = 5    # Tími · Hæð · Kills · Damage · Rúnir, jafnt dreift lóðrétt

# ── F3-yfirlag (kafli 27; staðsetning ekki í kafla 14) ──
DEBUG_OVERLAY = {
    "pos": (8, 8), "size": 18, "align": "left", "line_h": 20,
}

# ── HUD (kafli 14, HUD-taflan, einingar 1–14) ──────
# Einingar 10 og 12 eru ekki teiknaðar enn (M5–M6); aðeins hnitin.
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
              "max": 8},
    "seals": {"pos": (1248, 620), "size": 22, "align": "right"},         # 11
    "boss_bar": {"rect": (400, 664, 480, 18), "name_size": 28},          # 12
    "banner": {"pos": (640, 96), "size": 44, "align": "center"},         # 13
    "prompt": {"pos": (640, 570), "size": 24, "align": "center"},        # 14
}
HUD_SPRITE_SCALE = 3       # hjörtu, silfur og tákn í slots: sprite skalað ×3
HUD_TEXT_GAP = 10          # bil frá mæli/tákni að tölu til hægri
SLOT_LABEL_SIZE = 16       # LMB, RMB, Q, BIL undir slots
SLOT_LABEL_GAP = 10        # lóðrétt bil frá neðri brún slots að miðju merkis
SLOT_COST_SIZE = 16        # lýsiskostnaður í efra hægra horni RMB-slots
SLOT_COST_INSET = (5, 9)   # (x, y) frá efra hægra horni að akkeri tölunnar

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
    "boss": "#8A5CC2",
}
