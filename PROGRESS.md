# PROGRESS: SÓLHVÖRF

Minni sjálfvirku keyrslunnar. Lesið í upphafi lotu og eftir hverja samþjöppun samhengis.

## Lokaskýrsla

*Skrifuð þegar M9 er lokið eða keyrslan stöðvast samkvæmt reglu 11 í CLAUDE.md.*

## Staða

| Milestone | Heiti | Staða |
|---|---|---|
| M1 | Grunnur | í vinnslu |
| M2 | Kort | ekki byrjað |
| M3 | Ljós | ekki byrjað |
| M4 | Bardagi | ekki byrjað |
| M5 | Rúnir og sérherbergi | ekki byrjað |
| M6 | Fyrsti Boss og heil hæð | ekki byrjað |
| M7 | Biome 2 og 3 | ekki byrjað |
| M8 | Meta, vopn og vistun | ekki byrjað |
| M9 | Hljóð, achievements og fínpússun | ekki byrjað |

## Næsta skref

Uppsetning (skref A–E) er búin. Næst: M1, verk 1 (config.py, sprites.py, strings.py og kjarnaklasar).

## Viðmið

`[x]` staðfest sjálfvirkt (próf eða smoke) · `[m]` þarf mannlega prófun · `[ ]` stenst ekki.
Viðmið hvers milestone eru skráð hér þegar það fer í gegnum hliðið (regla 8 í CLAUDE.md).

## Ákvarðanir

| # | M | Hvað var óljóst | Hvað var valið | Hvers vegna | Kafli |
|---|---|---|---|---|---|

## Þekkt vandamál

| # | Lýsing | Hvað var reynt |
|---|---|---|

## Umhverfi

- Windows 11, Git Bash. Python 3.14.6 í `.venv` (`.venv/Scripts/python`); DESIGN.md biður um 3.12+.
- pygame-ce 2.5.8 og pytest 9.2.0 (pip sótti líka colorama, iniconfig, packaging, pluggy og pygments sem pytest þarf).
- git 2.54.0, nafn og netfang stillt.
- GitHub CLI 2.105.0 er innskráð en ekki á PATH í Git Bash: kallað með fullri slóð, `"/c/Program Files/GitHub CLI/gh.exe"`.
- Engu var sleppt í uppsetningunni.
- DESIGN.md var lesið í heild. Sprite-gridin í kafla 15 (línur 1264–2033) eru hrá gögn sem `coder` afritar óbreytt; aðallotan fór yfir sniðið og heitin 31, ekki hverja línu.
