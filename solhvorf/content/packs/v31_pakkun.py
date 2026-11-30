"""V31 · Pökkun: `python -m solhvorf`, `--selfcheck` og `--report PATH` (PLAN-V3.md, V31
liðir 4–5): strengir skipanalínunnar í `strings.CLI`.

- `selfcheck`, `report`: hjálpartextar rofanna (`solhvorf/__main__.py` les þá héðan ef
  efnisskráin er ekki hlaðin þegar argparse er sett upp).
- `sc_*`: línurnar sem `--selfcheck` prentar, orðrétt úr pakkalýsingunni.
  `sc_frozen`/`sc_source` og `sc_font_ok`/`sc_font_bad` eru gildin í `{mode}` og
  `{state}` (viðbót ritara: textarnir standa í sviga í töflu pakkalýsingarinnar).
  X27: `sc_pygame` byrjar á `{dist}` ("pygame" eða "pygame-ce", `core.pgcompat.DIST_NAME`).

Flytur ekkert inn (X17: efnispakkar flytja ekki inn pygame).
"""

CLI_TEXTS = {
    "selfcheck": "athugar uppsetninguna (útgáfu, viðbætur, senur, efnispakka, letur) og "
                 "hættir; 1 ef eitthvað vantar",
    "report": "skrifar líka úttak --smoke-report, --selfcheck og --benchmark í PATH",
    "sc_version": "útgáfa: {v}",
    "sc_mode": "keyrsla: {mode}",
    "sc_frozen": "frosin",
    "sc_source": "úr kóða",
    "sc_python": "python: {v}",
    "sc_pygame": "{dist}: {v} · SDL {sdl}",             # X27
    "sc_save": "vistun: {path}",
    "sc_addons": "viðbætur: {n}",
    "sc_scenes": "senur: {n}",
    "sc_packs": "efnispakkar: {n} ({names})",
    "sc_sounds": "hljóð-id: {n}",
    "sc_font": "letur: {state}",
    "sc_font_ok": "í lagi",
    "sc_font_bad": "VANTAR",
    "sc_ok": "Sjálfsprófun: í lagi",
    "sc_fail": "Sjálfsprófun: FELLUR ({what})",
}


def register(reg):
    reg.strings("CLI", CLI_TEXTS)
