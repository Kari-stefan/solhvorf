"""V21 · Opnanir: afrek opna efni (PLAN-V3.md, V21): efni pakkans.

- 15 ný afrek (16 → 31), í röð töflunnar: nafn, skilyrði (orðrétt), `check(save) → int`
  (hreint fall af vistuninni: stats, meta og run-saga; lyklar sem vantar telja 0), mark og
  tákn (mynd þess sem opnast). Afrekið opnast þegar check ≥ mark (meta/achievements.py).
  `skammdegi3` og `threttandinn` skráir V26 og `codex_full` V38 (G1.7).
- Vistunarlyklar: `meta.unlocks`, `meta.unlocks_new` og `meta.unlocks_next` (listar af
  „kind:id“). Rangar tegundir verða tómir listar (klemmun V08). Uppfærsla eldri vistunar
  (`v21_open_v22`) er skráð í `meta/unlocks.py`, sem á töfluna BASE_UNLOCKS.
- Strengir: `UNLOCK_TEXT`, `TOAST["unlock_title"]`, `CLI["fresh"]` og
  `SMOKE_REPORT["unlocks"]`.
"""

from ...config import PALETTE

# ── Strengir (orðrétt úr pakkalýsingunni) ─────────
UNLOCK_TEXT = {
    "toast": "Nýtt í fjallinu: {items}",
    "next_run": "Nýtt í næsta runi",
    "opens": "Opnar: {items}",
    "waiting": "Bíður: {items}",
    "opened": "Opnaði: {items}",
}
TOAST_TEXT = {"unlock_title": "Nýtt í fjallinu"}
CLI_TEXT = {"fresh": "með --smoke: hlið á efni eru á og vistunin er ný (í minni), eins og "
                     "nýr leikmaður sér leikinn"}
SMOKE_TEXT = {"unlocks": "opnanir: {open} opnar · {waiting} bíða"}

SAVE_LISTS = ("unlocks", "unlocks_new", "unlocks_next")


# ── Lestur vistunar (hreint; lyklar sem vantar telja 0) ──
def _dict(value):
    return value if isinstance(value, dict) else {}


def _num(value):
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return 0
    if value != value:                  # NaN
        return 0
    return max(0, int(value))


def _stat(key):
    def check(save):
        return _num(_dict(save.get("stats")).get(key))
    return check


def _stat_counter(key, ident):
    def check(save):
        return _num(_dict(_dict(save.get("stats")).get(key)).get(ident))
    return check


def _meta_counter(key, ident):
    def check(save):
        return _num(_dict(_dict(save.get("meta")).get(key)).get(ident))
    return check


def _rooms_cleared(save):
    history = save.get("run_history")
    if not isinstance(history, list):
        return 0
    return sum(_num(_dict(entry).get("rooms_cleared")) for entry in history)


def _sling(save):
    weapons = _dict(save.get("meta")).get("weapons_unlocked")
    return 1 if isinstance(weapons, list) and "slongva" in weapons else 0


def _garment_levels(save):
    garments = _dict(_dict(save.get("meta")).get("garments"))
    return sum(_num(v) for v in garments.values())


# ── Táknin: (tegund, gögn, litur ljómans). Rún: rarity_color (None), stafur:
# PALETTE["e"], annað: PALETTE["y"] (viðbót ritara). ──
STAVE_GLOW = PALETTE["e"]
OTHER_GLOW = PALETTE["y"]

# (id, nafn, skilyrði, check, mark, tákn)
ACHIEVEMENTS = (
    ("first_night", "Fyrsta nóttin", "Ljúktu einu runi.",
     _stat("runs_started"), 1, ("sprite", "utburdur", OTHER_GLOW)),
    ("draugar10", "Draugar kveðnir niður", "Dreptu 10 Drauga (samtals).",
     _stat_counter("kills_by_enemy", "draugur"), 10, ("stave", "ginfaxi", STAVE_GLOW)),
    ("flares10", "Ljós í myrkri", "Notaðu Blossa 10 sinnum (samtals).",
     _stat("flares"), 10, ("sprite", "e_draugaljos_0", OTHER_GLOW)),
    ("weather", "Veðrabrigði", "Ljúktu 3 runum.",
     _stat("runs_started"), 3, ("sprite", "m_rock", OTHER_GLOW)),
    ("treasure", "Fé í jörðu", "Leggðu inn 250 silfur hjá Ömmu (samtals).",
     _stat("total_silver"), 250, ("sprite", "haugbui", OTHER_GLOW)),
    ("dodge25", "Fimir fætur", "Dash-aðu í gegnum 25 árásir án þess að meiðast (samtals).",
     _stat("iframe_dodges"), 25, ("rune", "hagall", None)),
    ("fylgja5", "Hverjum fylgir sitt", "Ljúktu 5 runum.",
     _stat("runs_started"), 5, ("sprite", "f_tofa_0", OTHER_GLOW)),
    ("near_death", "Í nauðum", "Misstu 40 hjörtu (samtals).",
     _stat("hearts_lost"), 40, ("rune", "naud", None)),
    ("rooms40", "Kunnug í fjallinu", "Hreinsaðu 40 herbergi (samtals).",
     _rooms_cleared, 40, ("stave", "draumstafur", STAVE_GLOW)),
    ("sling", "Steinn í slöngvu", "Kauptu Slöngvu.",
     _sling, 1, ("rune", "yr", None)),
    ("floor3", "Í helli Grýlu", "Komdu á 3. hæð.",
     _stat("highest_biome"), 3, ("rune", "vegvisir", None)),
    ("flikur8", "Góður kaupandi", "Kauptu 8 level af flíkum hjá Ömmu.",
     _garment_levels, 8, ("sprite", "hub_askur", OTHER_GLOW)),
    ("boli_slain", "Bolinn felldur", "Felldu Þorgeirsbola.",
     _stat_counter("kills_by_enemy", "thorgeirsboli"), 1,
     ("sprite", "thorgeirsboli", OTHER_GLOW)),
    ("braziers50", "Eldvörður", "Kveiktu á 50 eldstæðum (samtals).",
     _stat("braziers_lit"), 50, ("sprite", "eldstaedi", OTHER_GLOW)),
    ("natttroll2", "Dagaði aftur uppi", "Sigraðu Nátttröllið tvisvar.",
     _meta_counter("bosses_defeated", "natttroll"), 2, ("sprite", "natttroll", OTHER_GLOW)),
)


def _clean_list(value):
    """Listi af strengjum („kind:id“); annað fellur út (rangar tegundir: V08 klemmir)."""
    return [v for v in value if isinstance(v, str)] if isinstance(value, list) else []


def register(reg):
    for aid, name, text, check, target, icon in ACHIEVEMENTS:
        reg.achievement(aid, name, text, check, target=target, icon=icon)
    for key in SAVE_LISTS:
        reg.save_default(("meta", key), [], clamp=_clean_list)
    reg.strings("UNLOCK_TEXT", UNLOCK_TEXT)
    reg.strings("TOAST", TOAST_TEXT)
    # Ákvörðun O (samsetning bylgju 4): CLI["fresh"] er líka í strings.py (svo --help sýni
    # hann); pakkinn skráir aðeins lykla sem eru ekki þegar til
    have = getattr(reg.targets.strings, "CLI", {})
    reg.strings("CLI", {k: v for k, v in CLI_TEXT.items() if k not in have})
    reg.strings("SMOKE_REPORT", SMOKE_TEXT)
