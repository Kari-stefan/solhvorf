"""Rammar og akkerispunktar UI-eininga úr töflunum í kafla 14 (1280 × 720).

Aðeins gögn. Rammar: {"rect": (x, y, w, h)} þar sem (x, y) er efra vinstra
horn. Texti: {"pos": (x, y), "size": n, "align": ...} þar sem
- "center": textinn er miðjaður um (x, y) lárétt og lóðrétt,
- "right":  hægri brún í x, miðjaður lóðrétt um y,
- "left":   vinstri brún í x, miðjaður lóðrétt um y.
"""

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

# ── F3-yfirlag (kafli 27; staðsetning ekki í kafla 14) ──
DEBUG_OVERLAY = {
    "pos": (8, 8), "size": 18, "align": "left", "line_h": 20,
}
