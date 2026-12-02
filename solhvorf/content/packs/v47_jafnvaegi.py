"""V47 · Jafnvægi nýja efnisins (PLAN-V3.md, V47): EINI staðurinn sem V47 breytir tölum á.

Ein færsla í `TUNES` á tölu: `(slóð, gildi, ástæða)`, t.d.

    ("WEAPONS.bogi.lmb.damage", 20,
     "sigur bogi/medal 41,7 → 33,3 (meðaltal vopna 30,1); tillogur_v47.md"),

`register(reg)` kallar á `reg.tune(slóð, gildi, ástæða)` fyrir hverja (V47-búturinn í
`content/__init__.py`): slóð úr v2 er `ValueError` (S7: tala úr v2 breytist ekki eftir
bot), óþekkt slóð `KeyError` og gildi af annarri tegund `TypeError`. Pakkinn hleðst á eftir
pökkunum sem hann stillir (stafrófsröð: v23 … v39 < v47), svo `git revert` á V47 skilar
sjálfgildum pakkanna. Tala fer hingað aðeins samkvæmt reglunni í
`tools/balance.py sweep --propose` (`build/balance/v3/tillogur_v47.md`), og aðallotan
skráir hverja í PROGRESS.md.

Með tóman lista breytir pakkinn engu. Flytur ekkert inn.
"""

# (slóð, gildi, ástæða): aðallotan fyllir eftir mælingarnar
TUNES = []


def register(reg):
    for path, value, reason in TUNES:
        reg.tune(path, value, reason)
