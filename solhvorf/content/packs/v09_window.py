"""Efnispakki V09 · Glugginn (PLAN-V3.md, V09): miðunarkross músarinnar.

`ui_cursor` (11 × 11): hvítur kross (`W`) með dökkri útlínu (`k` = OUTLINE) og gati í
miðju, svo það sem miðað er á sést. `core/window.py` stækkar hann eftir kvarða gluggans
(`cursor_scale`) og gerir úr honum bendil (`make_cursor`); `Game` sýnir hann í runi og í
baðstofunni þegar ekkert spjald er opið.
"""

UI_CURSOR = dict(eye="#FFFFFF", grid=[
    ".....k.....",
    "....kWk....",
    "....kWk....",
    "....kWk....",
    ".kkk.k.kkk.",
    "kWWWk.kWWWk",
    ".kkk.k.kkk.",
    "....kWk....",
    "....kWk....",
    "....kWk....",
    ".....k.....",
])


def register(reg):
    reg.sprites({"ui_cursor": UI_CURSOR})
