"""V08 · Vistun v2: textar tilkynninga um vistun (PLAN-V3.md, V08 lið 6).

`Game.notify(lykill, **fmt)` sýnir `("text", TOAST[lykill + "_title"],
TOAST[lykill + "_body"].format(**fmt))` með rauðum ramma. `save_failed` kemur þegar
`Game.save()` bregst (einu sinni í keyrslu); hinar þrjár úr `SaveManager.notices`.
"""

TOAST_TEXTS = {
    "save_failed_title": "Ekki tókst að vista",
    "save_failed_body": "{folder}",
    "from_backup_title": "Vistunin var skemmd",
    "from_backup_body": "Síðasta afrit var hlaðið",
    "corrupt_title": "Vistunin var skemmd",
    "corrupt_body": "Byrjað upp á nýtt · save.corrupt.json geymd",
    "newer_title": "Vistun úr nýrri útgáfu",
    "newer_body": "Afrit: {name}",
}


def register(reg):
    reg.strings("TOAST", TOAST_TEXTS)
