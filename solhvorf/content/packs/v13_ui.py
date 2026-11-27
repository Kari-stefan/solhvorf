"""V13 · Pixel-letur og eitt viðmótskerfi (PLAN-V3.md, pakki V13): grid viðmótsins.

Gridin fara í EXTRA_SPRITES gegnum efnisskrána (`reg.sprites`); `SPRITES` breytist ekki.
Sama snið og í sprites.py: einn stafur er einn pixill í lit úr `config.PALETTE`, `.` er
gegnsætt. Viðmótið teiknar þau án útlínu (`assets.sprite(nafn, outline=False)`) og
stækkar heiltölusinnum (merkið ×8, HUD-merkin ×2, Dash-táknið ×3 eins og önnur tákn í
slots).

- `logo_solhvorf` (62 × 11): merki leiksins, „SÓLHVÖRF“. Stafirnir í `w` (UI["text"]);
  Ó-ið er sólin í búri: skífa í `o`, `y` og `Y` bak við tvo rimla í `x`, broddurinn í `w`.
  Raðir 0–1 eru broddur Ó og tvípunktur Ö, röð 2 er auð, stafirnir eru í röðum 3–10.
- `hud_oil_flame` (4 × 6): loginn við enda lýsisstikunnar.
- `hud_key_lmb`, `hud_key_rmb` (7 × 10): mús með vinstri / hægri hnapp upplýstan.
- `hud_key_q` (9 × 9) og `hud_key_bil` (17 × 9): takkar með Q og BIL.
- `hud_dash` (10 × 8): tvöföld ör („»“) í Dash-reitnum.
"""

EYE = "#FFFFFF"

LOGO_SOLHVORF = dict(eye=EYE, grid=[
    # S       Ó         L      H       V       Ö       R       F
    ".............w...........................ww.ww................",
    "............w............................ww.ww................",
    "..............................................................",
    ".wwwww....oooo...ww.....ww...ww.ww...ww..wwwww..wwwwww..wwwwww",
    "ww...ww..oxyyxo..ww.....ww...ww.ww...ww.ww...ww.ww...ww.ww....",
    "ww......oyxYYxyo.ww.....ww...ww.ww...ww.ww...ww.ww...ww.ww....",
    ".wwwww..oyxYYxyo.ww.....wwwwwww.ww...ww.ww...ww.wwwwww..wwwww.",
    ".....ww.oyxYYxyo.ww.....ww...ww..ww.ww..ww...ww.ww.ww...ww....",
    ".....ww.oyxYYxyo.ww.....ww...ww..ww.ww..ww...ww.ww..ww..ww....",
    "ww...ww..oxyyxo..ww.....ww...ww...www...ww...ww.ww...ww.ww....",
    ".wwwww....oooo...wwwwww.ww...ww....w.....wwwww..ww...ww.ww....",
])

HUD_OIL_FLAME = dict(eye=EYE, grid=[
    "..o.",
    ".oy.",
    ".yYo",
    "oyYy",
    "oYYy",
    ".yy.",
])

HUD_KEY_LMB = dict(eye=EYE, grid=[
    ".ggggg.",
    "gwwg..g",
    "gwwg..g",
    "ggggggg",
    "g.....g",
    "g.....g",
    "g.....g",
    "g.....g",
    ".g...g.",
    "..ggg..",
])

HUD_KEY_RMB = dict(eye=EYE, grid=[
    ".ggggg.",
    "g..gwwg",
    "g..gwwg",
    "ggggggg",
    "g.....g",
    "g.....g",
    "g.....g",
    "g.....g",
    ".g...g.",
    "..ggg..",
])

HUD_KEY_Q = dict(eye=EYE, grid=[
    ".ggggggg.",
    "gKKKKKKKg",
    "gKKKwKKKg",
    "gKKwKwKKg",
    "gKKwKwKKg",
    "gKKwKwKKg",
    "gKKKwwKKg",
    "gKKKKKKKg",
    ".ggggggg.",
])

HUD_KEY_BIL = dict(eye=EYE, grid=[
    ".ggggggggggggggg.",
    "gKKKKKKKKKKKKKKKg",
    "gKKwwKKwwwKwKKKKg",
    "gKKwKwKKwKKwKKKKg",
    "gKKwwKKKwKKwKKKKg",
    "gKKwKwKKwKKwKKKKg",
    "gKKwwKKwwwKwwwKKg",
    "gKKKKKKKKKKKKKKKg",
    ".ggggggggggggggg.",
])

HUD_DASH = dict(eye=EYE, grid=[
    "ww...ww...",
    ".ww...ww..",
    "..ww...ww.",
    "...ww...ww",
    "...ww...ww",
    "..ww...ww.",
    ".ww...ww..",
    "ww...ww...",
])

SPRITES = {
    "logo_solhvorf": LOGO_SOLHVORF,
    "hud_oil_flame": HUD_OIL_FLAME,
    "hud_key_lmb": HUD_KEY_LMB,
    "hud_key_rmb": HUD_KEY_RMB,
    "hud_key_q": HUD_KEY_Q,
    "hud_key_bil": HUD_KEY_BIL,
    "hud_dash": HUD_DASH,
}


def register(reg):
    reg.sprites(dict(SPRITES))
