"""V18 · Villur drepa ekki hljóðlaust: textar villugluggans og tilkynninga viðbóta
(PLAN-V3.md, V18 lið 2).

- `strings.CRASH`: textar gluggans sem `core.crash.handle_crash` sýnir
  (`pygame.display.message_box`). `{path}` er slóð villuskýrslunnar, eða
  `CRASH["no_report"]` ef hún var ekki skrifuð. `saved` (G5, orðrétt): silfrið var
  vistað; `not_saved`: vistun brást; `startup`: villa áður en leikurinn var til.
- `strings.TOAST["addon_off_visual_*"]` (G5) og `["addon_off_*"]`: tilkynningin sem
  `addons.AddonHost` sendir (`Game.notify`) þegar viðbót kastar í varnarham og slekkur
  á sér; `{name}` er nafn viðbótarinnar.

`core/crash.py` les `CRASH_TEXTS` héðan beint ef `strings.CRASH` er ekki til (t.d. ef
skráningin náði ekki hingað), svo glugginn hafi alltaf texta.
"""

CRASH_TEXTS = {
    "saved": "Villa kom upp og leiknum var lokað. Silfrið þitt var vistað.\n"
             "Villuskýrsla: {path}",
    "not_saved": "Villa kom upp og leiknum var lokað. Ekki tókst að vista silfrið.\n"
                 "Villuskýrsla: {path}",
    "startup": "Villa kom upp við ræsingu leiksins.\nVilluskýrsla: {path}",
    "no_report": "Ekki tókst að skrifa villuskýrslu.",
}

TOAST_TEXTS = {
    "addon_off_visual_title": "Sjónræn viðbót óvirk",
    "addon_off_visual_body": "{name}",
    "addon_off_title": "Viðbót óvirk",
    "addon_off_body": "{name}",
}


def register(reg):
    reg.strings("CRASH", CRASH_TEXTS)
    reg.strings("TOAST", TOAST_TEXTS)
