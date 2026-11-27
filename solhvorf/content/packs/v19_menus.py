"""V19 · Valmyndir og stillingar (PLAN-V3.md, pakki V19): efni pakkans.

- Sjö nýjar stillingar (`reg.save_default(("settings", lykill), gildi)`, G3.42): flipinn
  „Leikur“ (`hints`, `auto_pause`, `crosshair`, `mute_unfocused`) og „Aðgengi“ (`flash`,
  `clear_warnings`, `telegraph_blink`). Röðin hér er röð línanna í flipunum.
- `strings.SETTINGS`: heiti nýju línanna og flipanna, textar eyðingar vistunar og tóms
  Leiðarvísis (nýir lyklar í töflu sem er til). `strings.LIST_SCREENS["close"]`: „Loka“.
- `config.KEYS`: `tab_prev` (Q) og `tab_next` (E) skipta um flipa í Stillingum (nýjar
  aðgerðir; aðgerðum sem eru til er ekki breytt).
- `config.MENUS`: haldið Enter í 2000 ms til að eyða vistun; hjólið skrunar eina línu á hak.
- `config.SETTINGS_ROWS_EXTRA` (tóm hér): línur síðari pakka, {lykill: {"tab", "kind",
  "label"}} með `reg.config`, svo `states/settings.py` breytist ekki (V44, V45).
- `EXTRA_SPRITES`: tákn nýju línanna (sama snið og `u_s_*` í sprites.py, ×2 í línu).
"""

import math

# ── Stillingarnar sjö (lykill: sjálfgildi), í röð línanna ──
SETTINGS_DEFAULTS = {
    "hints": True,
    "auto_pause": True,
    "crosshair": True,
    "mute_unfocused": True,
    "flash": 1.0,
    "clear_warnings": False,
    "telegraph_blink": True,
}

# ── Textar (orðrétt úr pakkalýsingunni; „Hér safnast …“ og „Loka“: viðbót ritara) ──
SETTINGS_TEXTS = {
    # Flipar
    "tab_almennt": "Almennt",
    "tab_leikur": "Leikur",
    "tab_adgengi": "Aðgengi",
    "tab_leidarvisir": "Leiðarvísir",
    # Línur
    "hints": "Ábendingar",
    "auto_pause": "Pása þegar glugginn missir fókus",
    "crosshair": "Miðunarkross",
    "mute_unfocused": "Þagna utan glugga",
    "flash": "Skjáleiftur",
    "clear_warnings": "Skýrari viðvaranir",
    "telegraph_blink": "Viðvaranir blikka",
    # Eyðing vistunar (aðeins úr aðalvalmynd)
    "reset_button": "Eyða vistun",
    "reset_title": "Eyða allri vistun?",
    "reset_body": "Silfur, flíkur, vopn, achievements og tölfræði hverfa. Þetta verður "
                  "ekki tekið til baka.",
    "reset_hint": "Haltu Enter í 2 sekúndur til að eyða · [Esc] hætta við",
    # Leiðarvísir
    "guide_empty": "Hér safnast spjöldin sem þú hefur séð.",
    # Ábendingalína Stillinga með flipunum (ákvörðun K, samsetning bylgju 4); „hint“ í
    # strings.py stendur óbreytt
    "hint_tabs": "[W/S] velja · [A/D] breyta · [Q/E] flipar · [Esc] eða hægri smellur: loka",
}
LIST_SCREEN_TEXTS = {"close": "Loka"}

# ── Tölur valmyndanna ──
MENUS = {
    "reset_hold_ms": 2000,          # Enter haldið svona lengi eyðir vistuninni
    "wheel_lines": 1,               # músarhjólið: línur á hvert hak (Tölfræði, Leiðarvísir)
}
KEYS_EXTRA = {"tab_prev": ["q"], "tab_next": ["e"]}

# ── Tákn nýju línanna (× 2 í línu, með útlínu eins og u_s_*) ──
EYE = "#FFFFFF"
ROW_ICON_GRIDS = {
    # Ábendingar: talblaðra með upphrópunarmerki
    "u_s_abendingar": dict(eye=EYE, grid=[
        ".ggggggggg.",
        "gKKKKyKKKKg",
        "gKKKKyKKKKg",
        "gKKKKyKKKKg",
        "gKKKKKKKKKg",
        "gKKKKyKKKKg",
        ".ggggggggg.",
        "..gg.......",
        "..g........",
    ]),
    # Pása utan glugga: skjár með pásumerki
    "u_s_pasa": dict(eye=EYE, grid=[
        "ggggggggggggg",
        "gKKKKKKKKKKKg",
        "gKKyyKKKyyKKg",
        "gKKyyKKKyyKKg",
        "gKKyyKKKyyKKg",
        "gKKyyKKKyyKKg",
        "gKKKKKKKKKKKg",
        "ggggggggggggg",
        ".....ggg.....",
    ]),
    # Miðunarkross
    "u_s_kross": dict(eye=EYE, grid=[
        ".....s.....",
        ".....w.....",
        ".....w.....",
        "...........",
        "...........",
        "sww..y..wws",
        "...........",
        "...........",
        ".....w.....",
        ".....w.....",
        ".....s.....",
    ]),
    # Þagna utan glugga: hátalari sem sefur („z“)
    "u_s_thagna": dict(eye=EYE, grid=[
        "....g.......",
        "...gg..ssss.",
        "gggsg....s..",
        "gsssg...s...",
        "gsssg..ssss.",
        "gggsg.......",
        "...gg.......",
        "....g.......",
    ]),
    # Skjáleiftur: elding
    "u_s_leiftur": dict(eye=EYE, grid=[
        ".....yyy.",
        "....yyy..",
        "...yyy...",
        "..yyy....",
        ".yyYYYYy.",
        "....yYy..",
        "...yYy...",
        "..yYy....",
        ".yYy.....",
        ".yy......",
    ]),
    # Skýrari viðvaranir: rauður hringur með hvítri innri línu og dimmum kjarna
    "u_s_vidvorun": dict(eye=EYE, grid=[
        "...rrrrr...",
        "..rWWWWWr..",
        ".rWRRRRRWr.",
        "rWRRRRRRRWr",
        "rWRRRRRRRWr",
        "rWRRRRRRRWr",
        "rWRRRRRRRWr",
        "rWRRRRRRRWr",
        ".rWRRRRRWr.",
        "..rWWWWWr..",
        "...rrrrr...",
    ]),
    # Viðvaranir blikka: slitinn rauður hringur með geislum
    "u_s_blikk": dict(eye=EYE, grid=[
        "y....r....y",
        ".y.rr.rr.y.",
        "..r.....r..",
        ".r.......r.",
        ".r.......r.",
        "r.........r",
        ".r.......r.",
        ".r.......r.",
        "..r.....r..",
        ".y.rr.rr.y.",
        "y....r....y",
    ]),
}
# Lína → tákn (línur án tákns teikna heitið á sama stað)
ROW_ICONS = {
    "hints": "u_s_abendingar", "auto_pause": "u_s_pasa", "crosshair": "u_s_kross",
    "mute_unfocused": "u_s_thagna", "flash": "u_s_leiftur",
    "clear_warnings": "u_s_vidvorun", "telegraph_blink": "u_s_blikk",
}


def clamp_unit(value):
    """Skjáleiftur: tala í [0, 1] (ógilt → 1)."""
    try:
        v = float(value)
    except (TypeError, ValueError):
        return 1.0
    if not math.isfinite(v):
        return 1.0
    return max(0.0, min(1.0, v))


def register(reg):
    for key, value in SETTINGS_DEFAULTS.items():
        clamp = clamp_unit if key == "flash" else bool
        reg.save_default(("settings", key), value, clamp=clamp)
    reg.strings("SETTINGS", dict(SETTINGS_TEXTS))
    reg.strings("LIST_SCREENS", dict(LIST_SCREEN_TEXTS))
    reg.config("KEYS", {k: list(v) for k, v in KEYS_EXTRA.items()})
    reg.config("MENUS", dict(MENUS))
    reg.config("SETTINGS_ROWS_EXTRA", {})
    reg.sprites({name: dict(grid) for name, grid in ROW_ICON_GRIDS.items()})
