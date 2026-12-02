"""V49 · Mannleg prófun: `--practice SPEC` (PLAN-V3.md, V49): efni pakkans.

- `strings.PRACTICE["banner"]`: línan efst á skjánum í æfingu, orðrétt úr pakkalýsingunni
  („Æfing · ekkert vistast“, viðbót ritara). Hinir lyklarnir eru skilaboð `--practice` þegar
  SPEC er ógilt (tæknileg, prentuð á stderr með skilakóða 2; samin í V49, sjá skýrslu).
- `strings.CLI["play_practice"]`: hjálpartexti `--play N --practice SPEC` (solhvorf/sim/play.py).
- `config.PRACTICE_UI`: lína æfingarinnar (leturstærð og staður). Hún er efst fyrir miðju,
  0–20 px, ofan við toast-rammann (y 20) og utan allra HUD-ramma í `ui/layout.py`.

Flytur hvorki inn pygame né annað úr leiknum (X17).
"""

PRACTICE_TEXT = {
    "banner": "Æfing · ekkert vistast",
    # skilaboð --practice (stderr, skilakóði 2)
    "empty": "--practice: vantar SPEC, t.d. --practice boss=jolakottur eða --practice fresh",
    "unknown_key": "--practice: óþekktur lykill „{key}“ (leyfðir: {keys})",
    "bad_value": "--practice: ógilt gildi {key}={value} (leyfð: {allowed})",
    "no_value": "--practice: lykillinn „{key}“ þarf gildi ({key}=…)",
    "fresh_value": "--practice: „fresh“ tekur ekkert gildi",
    "duplicate": "--practice: lykillinn „{key}“ kemur tvisvar",
    "boss_floor": "--practice: {boss} er á hæð {floor}, ekki {got}",
    "bad_arg": "--practice: óþekktur rofi „{arg}“ (python -m solhvorf --practice SPEC)",
}

CLI_TEXT = {
    "play_practice": "æfing (V49): SPEC eins og í --practice, t.d. boss=jolakottur; "
                     "botinn spilar æfinguna í stað venjulegs runs",
}

PRACTICE_UI = {
    "size": 16,         # leturstærð (smatt ×2, 18 px há)
    "top": 0,           # efri brún plötunnar (px); platan er 20 px há, toast byrjar í y 20
    "pad_x": 4,         # bil frá hlið plötunnar að texta (2 px net)
    "pad_y": 2,         # bil fyrir neðan textann (platan = textahæð + pad_y)
}


def register(reg):
    reg.strings("PRACTICE", dict(PRACTICE_TEXT))
    reg.strings("CLI", dict(CLI_TEXT))
    reg.config("PRACTICE_UI", dict(PRACTICE_UI))
