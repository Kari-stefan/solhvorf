"""V48 · Útgáfuumgjörð: „Um leikinn“ (PLAN-V3.md, V48 liður 2): efni pakkans.

- `strings.ABOUT`: línur yfirlagsins `states/about.py` (`AboutState`), í röð
  pakkalýsingarinnar. Frávik aðallotu (bylgja 10): `author_name` er tómt og línunni
  `author` er þá sleppt (ekkert nafn neins staðar); `tech` nefnir safnið með `{dist}`
  (`core.pgcompat.DIST_NAME`: „pygame“ eða „pygame-ce“, X27). `hint` er sami texti og
  lokaábending listaskjánna (`strings.py`, „[Esc] eða hægri smellur: loka“).
- `config.KEYS["about"] = ["f1"]`: F1 opnar „Um leikinn“ úr aðalvalmyndinni. Ekki í
  `core.input.REBINDABLE` (ekki endurbindanlegur).

Flytur ekkert inn (X17: efnispakkar flytja ekki inn pygame); `AboutState` fyllir gildin
(útgáfur, slóðir).
"""

TITLE = "SÓLHVÖRF"                       # = config.TITLE

ABOUT_TEXTS = {
    "title": TITLE,
    "subtitle": "Lengsta nóttin",
    "version": "Útgáfa {v}",
    "author": "Höfundur: {name}",
    "author_name": "",                   # tómt: línunni `author` er sleppt
    "made_year": "SÓLHVÖRF · 2026",
    "folklore": "Byggt á íslenskri þjóðtrú",
    "tech": "Python {py} · {dist} {pg} · SDL {sdl}",
    "made": "Öll grafík og öll hljóð eru búin til í kóða",
    "licenses": "Leyfi þriðju aðila: THIRD-PARTY-NOTICES.txt",
    "save": "Vistun: {path}",
    "logs": "Villuskýrslur og spilunarskrá: {path}",
    "replays": "Endurspilanir: {path}",
    "record": "Spilun er skráð á þessari vél og aldrei send. "
              "Slökkt í Stillingum: „Skrá spilun“.",
    "hint": "[Esc] eða hægri smellur: loka",
    "menu_hint": "[F1] Um leikinn",
}

KEYS_NEW = {"about": ["f1"]}


def register(reg):
    reg.strings("ABOUT", dict(ABOUT_TEXTS))
    reg.config("KEYS", {k: list(v) for k, v in KEYS_NEW.items()})
