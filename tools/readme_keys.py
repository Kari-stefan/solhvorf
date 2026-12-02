"""Takkatafla README-skránna (v3 · V48): `python tools/readme_keys.py --lang en|is`.

Prentar Markdown-töflu sjálfgefinna bindinga, sem stendur milli `<!-- keys -->` og
`<!-- /keys -->` í `README.md` (en) og `README.is.md` (is), svo hún úreldist ekki:

- Línurnar: hver aðgerð í `config.KEYS` (eftir að efnisskráin er hlaðin) og músaraðgerðirnar
  (`core.input.MOUSE_ACTIONS`), í röð `ORDER`; aðgerð sem er ekki í `ORDER` kemur aftast í
  röð `KEYS`. Debug-lyklar eru ekki með.
- Dálkur lyklaborðs og músar: sjálfgefin nöfn (`core.input.default_names()`: KEYS,
  örvarnar V19 og músin), heiti lykla úr `strings.KEY_NAMES` (V40, á íslensku, löng heiti
  eins og á flipanum „Stýring“) eða `KEY_NAMES_EN` (á ensku).
- Dálkur stýripinna: sjálfgefna skipulagið úr `core.pad` (`GAME_TABLE`, svo `MENU_TABLE`);
  inntak sem er aðeins í valmyndatöflunni fær „(menu)“ / „(valmynd)“. Heiti hnappa úr
  `strings.PAD_NAMES`.
- Heiti aðgerða: á íslensku úr `strings.CONTROLS["action_<aðgerð>"]` (flipinn „Stýring“) og
  annars úr `ACTIONS_IS`; á ensku úr `ACTIONS_EN`.

Skrifar ekkert á disk.
"""

import argparse
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)
os.environ.setdefault("PYGAME_HIDE_SUPPORT_PROMPT", "1")

LANGS = ("en", "is")
ORDER = ("move_up", "move_down", "move_left", "move_right", "primary", "secondary",
         "dash", "flare", "interact", "map", "pause", "confirm", "tab_prev", "tab_next",
         "pick_1", "pick_2", "pick_3", "pick_4", "again", "about", "fullscreen", "mute")

ACTIONS_EN = {
    "move_up": "Move up",
    "move_down": "Move down",
    "move_left": "Move left",
    "move_right": "Move right",
    "primary": "Attack",
    "secondary": "Special attack",
    "dash": "Dash",
    "flare": "Flare (Blossi)",
    "interact": "Use / talk",
    "map": "Map",
    "pause": "Pause / back",
    "confirm": "Confirm",
    "tab_prev": "Previous tab",
    "tab_next": "Next tab",
    "pick_1": "Pick card 1",
    "pick_2": "Pick card 2",
    "pick_3": "Pick card 3",
    "pick_4": "Pick card 4",
    "again": "Play again",
    "about": "About the game",
    "fullscreen": "Fullscreen",
    "mute": "Mute",
}
# Íslensk heiti aðgerða sem eru ekki á flipanum „Stýring“ (þau ellefu koma úr strings.CONTROLS)
ACTIONS_IS = {
    "confirm": "Staðfesta",
    "tab_prev": "Fyrri flipi",
    "tab_next": "Næsti flipi",
    "pick_1": "Velja spjald 1",
    "pick_2": "Velja spjald 2",
    "pick_3": "Velja spjald 3",
    "pick_4": "Velja spjald 4",
    "again": "Aftur út í nóttina",
    "about": "Um leikinn",
    "fullscreen": "Fullscreen",
    "mute": "Hljóð af",
}
# Ensk heiti lykla þar sem íslenska heitið (strings.KEY_NAMES) á ekki við
KEY_NAMES_EN = {
    "space": "Space",
    "up": "Up",
    "down": "Down",
    "left": "Left",
    "right": "Right",
    "mouse1": "Left click",
    "mouse3": "Right click",
    "mouse2": "Middle click",
}
HEADERS = {
    "en": ("Action", "Keyboard and mouse", "Controller"),
    "is": ("Aðgerð", "Lyklaborð og mús", "Stýripinni"),
}
MENU_ONLY = {"en": "(menu)", "is": "(valmynd)"}
NONE = "–"
SEP = " / "


def _load():
    from solhvorf import content
    content.ensure_loaded()


def actions():
    """Aðgerðirnar í töflunni, í röð: ORDER, svo aðrar aðgerðir KEYS í röð sinni."""
    _load()
    from solhvorf.config import KEYS
    from solhvorf.core.input import MOUSE_ACTIONS
    present = list(KEYS) + [a for a in MOUSE_ACTIONS.values() if a not in KEYS]
    ordered = [a for a in ORDER if a in present]
    return ordered + [a for a in present if a not in ordered]


def action_name(action, lang):
    """Heiti aðgerðar á máli `lang`; KeyError ef það vantar."""
    if lang == "en":
        return ACTIONS_EN[action]
    _load()
    from solhvorf import strings
    controls = getattr(strings, "CONTROLS", {}) or {}
    key = "action_" + action
    if key in controls:
        return controls[key]
    return ACTIONS_IS[action]


def key_name(name, lang):
    from solhvorf.ui import keylabels
    if lang == "en" and name in KEY_NAMES_EN:
        return KEY_NAMES_EN[name]
    return keylabels.key_label(name, long=True)


def keyboard_cell(action, lang):
    from solhvorf.core.input import default_names
    names = default_names().get(action, [])
    return SEP.join(key_name(n, lang) for n in names) if names else NONE


def _pad_label(inp):
    from solhvorf import strings
    table = getattr(strings, "PAD_NAMES", {}) or {}
    kind, code = inp
    if kind == "s":                                  # vinstri pinni í valmynd
        arrow = table.get("dpad_" + code, code)
        return f"{table.get('stick', 'LS')} {arrow}"
    return table.get(code, code.upper())


def pad_cell(action, lang):
    from solhvorf.core import pad
    game = [inp for inp, acts in pad.GAME_TABLE.items() if action in acts]
    menu = [inp for inp, acts in pad.MENU_TABLE.items() if action in acts and inp not in game]
    parts = [_pad_label(i) for i in game]
    parts += [f"{_pad_label(i)} {MENU_ONLY[lang]}" for i in menu]
    return SEP.join(parts) if parts else NONE


def table(lang):
    """Markdown-taflan (án endalínu)."""
    if lang not in LANGS:
        raise ValueError(f"lang: {lang!r} (en eða is)")
    head = HEADERS[lang]
    rows = ["| " + " | ".join(head) + " |", "|" + "---|" * len(head)]
    for action in actions():
        rows.append(f"| {action_name(action, lang)} | {keyboard_cell(action, lang)} | "
                    f"{pad_cell(action, lang)} |")
    return "\n".join(rows)


def main(argv=None):
    parser = argparse.ArgumentParser(prog="readme_keys",
                                     description="Prentar takkatöflu README-skránna.")
    parser.add_argument("--lang", choices=LANGS, default="en")
    args = parser.parse_args(argv)
    text = table(args.lang)
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except (AttributeError, ValueError):
        pass
    sys.stdout.write(text + "\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
