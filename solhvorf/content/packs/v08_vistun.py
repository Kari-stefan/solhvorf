"""V08 · Vistun v2: textar tilkynninga um vistun (PLAN-V3.md, V08 lið 6).

`Game.notify(lykill, **fmt)` sýnir `("text", TOAST[lykill + "_title"],
TOAST[lykill + "_body"].format(**fmt))` með rauðum ramma. `save_failed` kemur þegar
`Game.save()` bregst (einu sinni í keyrslu); `from_backup`, `corrupt`, `newer` og
`save_unreadable` úr `SaveManager.notices`; `legacy_failed` úr
`core.paths.game_save_path(notices=…)`.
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
    # Ákvörðun A (samsetning): eldri vistun var ekki afrituð → vistun aðeins í minni
    "legacy_failed_title": "Eldri vistun ekki afrituð",
    "legacy_failed_body": "Framvinda vistast ekki í þessari keyrslu: {folder}",
    # Ákvörðun B (samsetning): save.json til en ólæsileg (OSError) → aðeins lesið
    "save_unreadable_title": "Vistun ólæsileg",
    "save_unreadable_body": "Ekki skrifað yfir hana í þessari keyrslu: {folder}",
}


def register(reg):
    reg.strings("TOAST", TOAST_TEXTS)
