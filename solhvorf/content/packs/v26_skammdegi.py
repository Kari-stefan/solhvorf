"""V26 · Skammdegi (PLAN-V3.md, V26; ákvörðun S12): efni pakkans.

Erfiðleikastig sem opnast eftir fyrsta sigur: hvert stig bætir EINNI reglu ofan á þær
fyrri og hver regla er einkenni eins jólasveins (stoð 3). Öll þrettán stigin eru smíðuð
(`max_level` 13; fer í 6 aðeins ef stig 7–13 eru skorin).

- `config.SKAMMDEGI`: `max_level`, `silver_per_level` og reglur stiganna (`levels`), sem
  `world/skammdegi.py` les. Tölurnar eru upphafsgildi (V47 mælir þær).
- Strengir: `SKAMMDEGI_TEXT[n] = {"name", "epithet", "rule", "change"}` (orðrétt úr
  töflunni; viðurnefni eru aðeins í töflunni fyrir stig 1 og 2), `SKAMMDEGI_UI` (spjald
  kertanna, vopnakistan og run-sagan), `PROMPTS["kertin"]`,
  `PAUSE["run_info_skammdegi"]` og `CLI["skammdegi"]`.
- Opnun: `system:skammdegi` opnast með `solstice` (V21).
- Vistun: `meta.skammdegi = {"open": 0, "selected": 0, "best": {}}` (best: vopn →
  hæsta stig sigrað), klemmt: open 0–max_level, selected ≤ open.
- Afrekin `skammdegi3` og `threttandinn` (32. og 33.; `threttandinn` aðeins með
  max_level 13).
- Hlustendur (V21, `reg.listener`): `run_started` man stig og vopn runsins; `boss_defeated`
  (Grýla) skráir sigurinn Á UNDAN run_ended (open hækkar um 1 þegar sigrað er á hæsta opna
  stigi, best[vopn]; hlið af: open verður minnst 1); `run_ended` merkir nýjustu færslu
  run-sögunnar með `"skammdegi": n` þegar n ≥ 1; með hlið á verður open 1 þegar V21
  hefur tilkynnt `system:skammdegi` (`unlocks_announced`, og aftur í `run_ended`).
  Ekkert breytist við hleðslu.
"""

from ...config import PALETTE

# ── Gögnin (config.SKAMMDEGI; tölur töflunnar) ───
SKAMMDEGI = {
    "max_level": 13,
    "silver_per_level": 0.05,
    "levels": {
        # Stekkjarstaur: Dash cooldown 900 → 1035 ms
        1: {"sveinn": "stekkjarstaur", "stat": "dash_cd_mult", "mul": 1.15},
        # Giljagaur: budget +1 í hverju bardagaherbergi (ekki Elite)
        2: {"sveinn": "giljagaur", "hook": "fight_budget", "add": 1},
        # Stúfur: bætist í pool 1. og 2. hæðar með vægi 2
        3: {"sveinn": "stufur", "hook": "fight_pool", "enemy": "stufur", "weight": 2,
            "floors": (1, 2)},
        # Þvörusleikir: verðlaun eftir herbergi 30% → 15%
        4: {"sveinn": "thvorusleikir", "stat": "reward_chance", "mul": 0.5},
        # Pottaskefill: lýsistunna 30 → 20 (Bjarkan setur áfram 45)
        5: {"sveinn": "pottaskefill", "stat": "barrel_oil", "mul": 2 / 3},
        # Askasleikir: hjörtu lækna max(1, gildi // 2)
        6: {"sveinn": "askasleikir", "stat": "heart_heal", "div": 2, "min": 1},
        # Hurðaskellir: næsta bylgja þegar ≤ 4 lifa (var ≤ 2)
        7: {"sveinn": "hurdaskellir", "hook": "next_wave_alive", "set": 4},
        # Skyrgámur: Bossar +20% HP
        8: {"sveinn": "skyrgamur", "stat": "boss_hp_mult", "mul": 1.2},
        # Bjúgnakrækir: Huldukonan 25% dýrari
        9: {"sveinn": "bjugnakraekir", "stat": "merchant_price_mult", "mul": 1.25},
        # Gluggagægir: getur birst á öllum hæðum
        10: {"sveinn": "gluggagaegir", "haunt": "gluggagaegir", "all_floors": True},
        # Gáttaþefur: óvinir í myrkri 1,25 → 1,40 (× 1,12)
        11: {"sveinn": "gattathefur", "stat": "dark_speed_mult", "mul": 1.12},
        # Ketkrókur: lýsi fellur úr óvinum 20% → 12%
        12: {"sveinn": "ketkrokur", "stat": "drop_chance", "mul": 0.6},
        # Kertasníkir: í öllum Boss-bardögum, fyrsti eftir 20 s, svo á 25 s fresti, einn
        13: {"sveinn": "kertasnikir", "boss_extra": "kertasnikir", "first_s": 20,
             "every_s": 25, "max_alive": 1},
    },
}
MAX_LEVEL = SKAMMDEGI["max_level"]

# ── Strengir (orðrétt úr töflu pakkalýsingarinnar) ──
SKAMMDEGI_TEXT = {
    1: {"name": "Stekkjarstaur", "epithet": "stirður í fótum",
        "rule": "Dash er lengur að hlaðast",
        "change": "cooldown ×1,15 (900 → 1035 ms)"},
    2: {"name": "Giljagaur", "epithet": "felur sig í giljum",
        "rule": "fleiri bíða í fyrirsát",
        "change": "budget +1 í hverju bardagaherbergi (6–9 → 7–10, 10–13 → 11–14, "
                  "14–17 → 15–18)"},
    3: {"name": "Stúfur", "epithet": "",
        "rule": "Stúfar um allt fjall",
        "change": "Stúfur (þrír saman) bætist í pool 1. og 2. hæðar með vægi 2"},
    4: {"name": "Þvörusleikir", "epithet": "",
        "rule": "minna eftir í pottinum",
        "change": "verðlaun eftir herbergi 30% → 15%"},
    5: {"name": "Pottaskefill", "epithet": "",
        "rule": "skafið innan úr tunnunum",
        "change": "lýsistunna 30 → 20 (Bjarkan setur áfram 45)"},
    6: {"name": "Askasleikir", "epithet": "",
        "rule": "tómir askar",
        "change": "hjörtu lækna 1 í stað 2 (verðlaun, Elite, Huldukonan)"},
    7: {"name": "Hurðaskellir", "epithet": "",
        "rule": "hurðir skella fyrr",
        "change": "næsta bylgja þegar ≤ 4 lifa (var ≤ 2)"},
    8: {"name": "Skyrgámur", "epithet": "",
        "rule": "saddir og sælir",
        "change": "Bossar +20% HP (900 / 1250 / 1750 → 1080 / 1500 / 2100)"},
    9: {"name": "Bjúgnakrækir", "epithet": "",
        "rule": "krækt úr búrinu",
        "change": "Huldukonan 25% dýrari (20 / 30 / 60 → 25 / 38 / 75)"},
    10: {"name": "Gluggagægir", "epithet": "",
         "rule": "gægist á alla glugga",
         "change": "Gluggagægir getur birst á öllum hæðum (var aðeins á 3.)"},
    11: {"name": "Gáttaþefur", "epithet": "",
         "rule": "finnur lyktina",
         "change": "óvinir í myrkri 40% hraðari (var 25%)"},
    12: {"name": "Ketkrókur", "epithet": "",
         "rule": "krækir í bitann",
         "change": "lýsi fellur úr óvinum í 12% tilvika (var 20%)"},
    13: {"name": "Kertasníkir", "epithet": "",
         "rule": "eltir kertin",
         "change": "Kertasníkir kemur í alla Boss-bardaga: sá fyrsti eftir 20 s, svo á 25 s "
                   "fresti, einn í einu"},
}
SKAMMDEGI_UI = {
    "title": "KERTIN",
    "hint": "[A/D] velja stig · [Esc] eða hægri smellur: loka",
    "level": "Stig {n} · {name}",
    "reward": "Laun: +{pct}% silfur",
    "level0": "Venjuleg nótt",                  # viðbót ritara
    "weapon_best": "Skammdegi {n}",             # vopnakistan: hæsta stig vopnsins
    "history": " · {n}",                        # úrslitadálkur run-sögunnar („Sigur · 3“)
}
PROMPTS_TEXT = {"kertin": "[E] Kertin"}
PAUSE_TEXT = {"run_info_skammdegi": " · Skammdegi {n}"}
CLI_TEXT = {"skammdegi": "með --smoke: vistunin í minni fær Skammdegi N opið og valið "
                         "(open = selected = N) áður en keyrslan hefst"}

UNLOCK = ("system", "skammdegi", "solstice", "Skammdegi")
SAVE_PATH = ("meta", "skammdegi")
SAVE_VALUE = {"open": 0, "selected": 0, "best": {}}

# ── Afrekin tvö (heiti, skilyrði og tákn úr töflu V21) ──
ICON_GLOW = PALETTE["y"]                    # „annað“ en rún og stafur (V21)
ACHIEVEMENT_SKAMMDEGI3 = ("skammdegi3", "Þrír til byggða", "Sigraðu Skammdegi 3.", 3,
                          ("sprite", "hub_kerti", ICON_GLOW))
ACHIEVEMENT_THRETTANDINN = ("threttandinn", "Þrettándinn", "Sigraðu Skammdegi 13.", 13,
                            ("sprite", "kertasnikir", ICON_GLOW))
THRETTANDINN_LEVEL = 13                     # aðeins skráð þegar max_level == 13

# ── Hlustendurnir ─────────────────────────────────
VICTORY_BOSS = "gryla"                      # sigur er skráður þegar Grýla fellur
UNLOCK_KEY = "system:skammdegi"             # lykill V21 í meta.unlocks
ANNOUNCED_EVENT = "unlocks_announced"       # V21 (meta/unlocks.ANNOUNCED_EVENT)
RUN_ATTR = "_v26_skammdegi_run"             # (stig, vopn, seed) runsins á game
HISTORY_KEY = "skammdegi"


# ── Lestur vistunar (hreint; lyklar sem vantar telja 0) ──
def _int(value):
    if isinstance(value, bool) or not isinstance(value, (int, float)) or value != value:
        return 0
    try:
        return int(value)
    except (OverflowError, ValueError):
        return 0


def _section(save):
    meta = save.get("meta") if isinstance(save, dict) else None
    sk = meta.get("skammdegi") if isinstance(meta, dict) else None
    return sk if isinstance(sk, dict) else None


def best_max(save):
    """max(meta.skammdegi.best.values(), default=0): check afrekanna tveggja."""
    sk = _section(save)
    best = sk.get("best") if sk is not None else None
    if not isinstance(best, dict):
        return 0
    return max((max(0, min(_int(v), MAX_LEVEL)) for v in best.values()), default=0)


def level_of(save):
    """Stig runs sem byrjar núna (sama regla og world/skammdegi.level)."""
    sk = _section(save)
    if sk is None:
        return 0
    o = max(0, min(_int(sk.get("open")), MAX_LEVEL))
    s = max(0, min(_int(sk.get("selected")), o))
    return s if o >= 1 else 0


def clamp_save(value):
    """Klemmun vistunarlykilsins: open 0–max_level, selected 0–open, best {vopn: 1–max};
    aðrir lyklar haldast."""
    out = dict(value)
    o = max(0, min(_int(value.get("open")), MAX_LEVEL))
    out["open"] = o
    out["selected"] = max(0, min(_int(value.get("selected")), o))
    raw = value.get("best")
    best = {}
    if isinstance(raw, dict):
        for wid, v in raw.items():
            n = min(_int(v), MAX_LEVEL)
            if isinstance(wid, str) and n >= 1:
                best[wid] = n
    out["best"] = best
    return out


def _ensure(save):
    meta = save.get("meta")
    if not isinstance(meta, dict):
        meta = save["meta"] = {}
    sk = meta.get("skammdegi")
    if not isinstance(sk, dict):
        sk = meta["skammdegi"] = dict(SAVE_VALUE, best={})
    sk.update(clamp_save(sk))
    return sk


# ── Framvinda (hrein föll á vistuninni) ───────────
def record_victory(save, level, weapon, gating):
    """Sigur (Grýla fallin): hlið af → open minnst 1; sigur á stigi level == open <
    max_level → open + 1; level ≥ 1 → best[vopn] = max(...). Skilar meta.skammdegi."""
    if not isinstance(save, dict):
        return None
    sk = _ensure(save)
    level = max(0, min(_int(level), MAX_LEVEL))
    if not gating:
        sk["open"] = max(sk["open"], 1)
    if level >= 1:
        if level == sk["open"] and sk["open"] < MAX_LEVEL:
            sk["open"] += 1
        if isinstance(weapon, str):
            sk["best"][weapon] = max(sk["best"].get(weapon, 0), level)
    return sk


def tag_history(save, level, seed=None):
    """Nýjasta færsla run-sögunnar fær "skammdegi": level þegar level ≥ 1 (færslur á
    stigi 0 halda 11 lyklum). Skilar True ef merkt var."""
    level = _int(level)
    history = save.get("run_history") if isinstance(save, dict) else None
    if level < 1 or not isinstance(history, list) or not history:
        return False
    entry = history[0]
    if not isinstance(entry, dict):
        return False
    if seed is not None and "seed" in entry and entry["seed"] != seed:
        return False
    entry[HISTORY_KEY] = level
    return True


def open_from_unlocks(save):
    """Hlið á: open verður 1 þegar V21 hefur tilkynnt system:skammdegi (meta.unlocks)."""
    meta = save.get("meta") if isinstance(save, dict) else None
    unlocks = meta.get("unlocks") if isinstance(meta, dict) else None
    if not isinstance(unlocks, list) or UNLOCK_KEY not in unlocks:
        return False
    sk = _ensure(save)
    if sk["open"] >= 1:
        return False
    sk["open"] = 1
    return True


# ── Hlustendur (fn(game, **gögn)) ─────────────────
def _run_level(game):
    """Stig runsins: run.skammdegi_level ef RunState er í staflanum, annars úr vistun."""
    stack = getattr(game, "stack", None)
    for state in reversed(list(getattr(stack, "states", ()) or ())):
        n = getattr(state, "skammdegi_level", None)
        if isinstance(n, int) and not isinstance(n, bool):
            return n
    return level_of(getattr(game, "save_data", None))


def _remember(game, value):
    try:
        setattr(game, RUN_ATTR, value)
    except (AttributeError, TypeError):
        pass


def _recall(game):
    return getattr(game, RUN_ATTR, None)


def _on_run_started(game, weapon=None, seed=None, **_):
    _remember(game, (_run_level(game), weapon, seed))


def _on_boss_defeated(game, boss_id=None, **_):
    if boss_id != VICTORY_BOSS:
        return
    run = _recall(game)
    level, weapon = (run[0], run[1]) if run else (0, None)
    record_victory(getattr(game, "save_data", None), level, weapon,
                   getattr(game, "gating", False) is True)


def _on_run_ended(game, **_):
    save = getattr(game, "save_data", None)
    if not isinstance(save, dict):
        return
    run = _recall(game)
    _remember(game, None)
    if run:
        tag_history(save, run[0], run[2])
    if getattr(game, "gating", False) is True:
        open_from_unlocks(save)


def _on_unlocks_announced(game, entries=(), **_):
    """V21 tilkynnti opnanir (á eftir öllum hlustendum run_ended, óháð röð þeirra): sé
    system:skammdegi meðal þeirra opnast Skammdegi strax."""
    if getattr(game, "gating", False) is not True:
        return
    for entry in entries or ():
        items = entry.get("items", ()) if isinstance(entry, dict) else ()
        if any(tuple(item[:2]) == UNLOCK[:2] for item in items):
            open_from_unlocks(getattr(game, "save_data", None))
            return


def achievement_entries(max_level):
    """Afrekin sem pakkinn skráir: skammdegi3 alltaf, threttandinn aðeins með
    max_level 13 (svo hvert skráð afrek geti náð marki sínu)."""
    out = [ACHIEVEMENT_SKAMMDEGI3]
    if int(max_level) == THRETTANDINN_LEVEL:
        out.append(ACHIEVEMENT_THRETTANDINN)
    return out


def register(reg):
    reg.config("SKAMMDEGI", {k: v for k, v in SKAMMDEGI.items()})
    reg.strings("SKAMMDEGI_TEXT", dict(SKAMMDEGI_TEXT))
    reg.strings("SKAMMDEGI_UI", dict(SKAMMDEGI_UI))
    reg.strings("PROMPTS", dict(PROMPTS_TEXT))
    reg.strings("PAUSE", dict(PAUSE_TEXT))
    have = getattr(reg.targets.strings, "CLI", {})
    reg.strings("CLI", {k: v for k, v in CLI_TEXT.items() if k not in have})
    reg.unlock(*UNLOCK)
    reg.save_default(SAVE_PATH, dict(SAVE_VALUE, best={}), clamp=clamp_save)
    for aid, name, text, target, icon in achievement_entries(SKAMMDEGI["max_level"]):
        reg.achievement(aid, name, text, best_max, target=target, icon=icon)
    reg.listener("run_started", _on_run_started)
    reg.listener("boss_defeated", _on_boss_defeated)
    reg.listener("run_ended", _on_run_ended)
    reg.listener(ANNOUNCED_EVENT, _on_unlocks_announced)
