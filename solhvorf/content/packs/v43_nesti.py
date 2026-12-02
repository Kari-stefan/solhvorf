"""V43 · Nesti og ullarlitir (PLAN-V3.md, V43): efni pakkans.

Silfur hefur tilgang eftir að allt er keypt: Amma býður nesti fyrir næsta run og rokkurinn
litar ull í húfu og peysu Sunnu (aðeins útlit). Textarnir eru ORÐRÉTT úr pakkalýsingunni.

Einingin flytur hvorki inn pygame né `solhvorf.meta` (X17, SAMEIGINLEGT.md 1. liður); hún
les aðeins `config` (rúnir) í klemmunni.

- `config.NESTI`: nestin fimm (`order`, `items` með verði), `seed_salt` (tilboð Ömmu og
  rúnin í Rúnakefli), `oil_below` 20, `oil_gain` 40, `start_silver` 30, `fallback_runs` 3
  (hlið af: virkt eftir 3 lokin run) og `min_staves` 2 (Rauðskinnublað aðeins ef gáttin
  leyfir minnst tvo galdrastafi).
- `config.LOOKS`: litirnir átta (`order`, `looks`: verð, stafir húfu (r, R) og peysu
  (b, B), afrek launalitanna) og `cache_max` (þak á litbrigðum í `render/looks.py`).
- Strengir: `NESTI_TEXT`, `LOOKS_TEXT`, `PROMPTS["nesti"]`, `PROMPTS["rokkur"]`.
- Vistun: `meta.nesti` (id eða None), `meta.nesti_rune` (rúnin sem Rúnakefli gefur) og
  `meta.looks = {"owned": ["raud"], "selected": "raud"}`, klemmt.
- Opnanir (V21): `system:nesti` undir `flikur8`, `look:hvitt` undir `threttandinn` (V26) og
  `look:saudsvart` undir `codex_full` (V38).
"""

from ... import config

# ── Nestin (taflan í pakkalýsingunni) ─────────────
NESTI_ORDER = ("lysisflaska", "kleinur", "vasapeningar", "runakefli", "raudskinnublad")
NESTI_PRICES = {"lysisflaska": 30, "kleinur": 40, "vasapeningar": 50, "runakefli": 70,
                "raudskinnublad": 90}
NESTI_ICONS = {"lysisflaska": "dropi", "kleinur": "hub_askur", "vasapeningar": "silfur",
               "runakefli": "runasteinn", "raudskinnublad": "gs_page_0"}
NESTI = {
    "order": NESTI_ORDER,
    "items": {nid: {"price": NESTI_PRICES[nid], "icon": NESTI_ICONS[nid]}
              for nid in NESTI_ORDER},
    "offer_count": 2,                   # Amma býður tvennt af fimm í hverri heimsókn
    "seed_salt": 0x4E35,                # Random(seed_salt ^ stats.runs_started)
    "rune_salt": 0x5E,                  # Rúnakefli: Random(seed_salt ^ 0x5E ^ runs_started)
    "rune_rarity": "common",
    "oil_below": 20,
    "oil_gain": 40,
    "start_silver": 30,
    "fallback_runs": 3,                 # hlið af: virkt eftir 3 lokin run (varaleið D7)
    "min_staves": 2,                    # Rauðskinnublað boðið aðeins með minnst tvo opna stafi
    "unlock": "flikur8",
}

NESTI_TEXT = {
    "title": "NESTI ÖMMU",
    "packed": "Í malnum: {nafn}",
    "names": {
        "lysisflaska": "Lýsisflaska",
        "kleinur": "Kleinur",
        "vasapeningar": "Vasapeningar",
        "runakefli": "Rúnakefli",
        "raudskinnublad": "Rauðskinnublað",
    },
    "effects": {
        "lysisflaska": "lampinn fær 40 lýsi sjálfkrafa þegar lýsið fer fyrst undir 20",
        "kleinur": "fyrsta höggið í runinu meiðir ekki",
        "vasapeningar": "byrjar runið með 30 silfur",
        "runakefli": "byrjar með eina algenga rún (sést við kaupin)",
        "raudskinnublad": "byrjar með eitt blað (val um tvo galdrastafi í byrjunarherberginu)",
    },
}

# ── Litirnir (taflan í pakkalýsingunni): (id, heiti, verð, húfa (r, R), peysa (b, B),
# afrek launalitar) ──
LOOK_TABLE = (
    ("raud", "Rauð húfa", None, ("r", "R"), ("b", "B"), None),
    ("morautt", "Mórautt", 200, ("n", "N"), ("t", "T"), None),
    ("gratt", "Grátt", 300, ("g", "G"), ("s", "g"), None),
    ("graent", "Grænt", 400, ("e", "E"), ("u", "U"), None),
    ("fjolublatt", "Fjólublátt", 500, ("p", "P"), ("m", "p"), None),
    ("gullid", "Gullið", 600, ("y", "t"), ("t", "T"), None),
    ("hvitt", "Hvítt", None, ("w", "s"), ("w", "s"), "threttandinn"),
    ("saudsvart", "Sauðsvart", None, ("x", "k"), ("x", "K"), "codex_full"),
)
DEFAULT_LOOK = "raud"
LOOK_ORDER = tuple(row[0] for row in LOOK_TABLE)
HAT_LETTERS = ("r", "R")                # stafirnir í gridum Sunnu sem eru húfan …
SWEATER_LETTERS = ("b", "B")            # … og peysan (aðeins þeim er breytt)
LOOKS = {
    "order": LOOK_ORDER,
    "default": DEFAULT_LOOK,
    "looks": {lid: {"price": price, "hat": hat, "sweater": sweater, "unlock": aid}
              for lid, _name, price, hat, sweater, aid in LOOK_TABLE},
    "hat_letters": HAT_LETTERS,
    "sweater_letters": SWEATER_LETTERS,
    # Þak á litbrigðum í cache: rammar Sunnu (35) × spegill (2) × með/án útlínu (2), aðeins
    # fyrir valinn lit (cache-ið tæmist þegar skipt er um lit).
    "cache_max": 35 * 2 * 2,
}

LOOKS_TEXT = {
    "title": "ROKKURINN",
    "opens": "Opnast með: {afrek}",
    "names": {lid: name for lid, name, *_ in LOOK_TABLE},
}

PROMPTS_TEXT = {"nesti": "[E] Nesti Ömmu", "rokkur": "[E] Rokkurinn"}

# ── Opnanir (V21) ─────────────────────────────────
UNLOCKS = (
    ("system", "nesti", "flikur8", "Nesti Ömmu"),
    ("look", "hvitt", "threttandinn", "Hvítt"),
    ("look", "saudsvart", "codex_full", "Sauðsvart"),
)

# ── Vistun ────────────────────────────────────────
SAVE_NESTI = ("meta", "nesti")
SAVE_RUNE = ("meta", "nesti_rune")
SAVE_LOOKS = ("meta", "looks")


def default_looks():
    return {"owned": [DEFAULT_LOOK], "selected": DEFAULT_LOOK}


def clamp_nesti(value):
    """meta.nesti: þekkt id eða None."""
    return value if isinstance(value, str) and value in NESTI_ORDER else None


def common_rune(value):
    """True ef value er algeng rún (RUNES[..]["rarity"] == "common")."""
    runes = getattr(config, "RUNES", {})
    entry = runes.get(value) if isinstance(value, str) else None
    return isinstance(entry, dict) and entry.get("rarity") == NESTI["rune_rarity"]


def clamp_rune(value):
    """meta.nesti_rune: algeng rún eða None."""
    return value if common_rune(value) else None


def clamp_looks(value):
    """meta.looks: `owned` listi þekktra lita (raud alltaf fyrst, engar tvítekningar);
    `selected` í `owned`, annars raud."""
    if not isinstance(value, dict):
        return default_looks()
    raw = value.get("owned")
    items = raw if isinstance(raw, list) else []
    owned = [DEFAULT_LOOK]
    for lid in items:
        if isinstance(lid, str) and lid in LOOK_ORDER and lid not in owned:
            owned.append(lid)
    selected = value.get("selected")
    if not (isinstance(selected, str) and selected in owned):
        selected = DEFAULT_LOOK
    out = dict(value)
    out["owned"] = owned
    out["selected"] = selected
    return out


def register(reg):
    reg.config("NESTI", NESTI)
    reg.config("LOOKS", LOOKS)
    reg.strings("NESTI_TEXT", NESTI_TEXT)
    reg.strings("LOOKS_TEXT", LOOKS_TEXT)
    reg.strings("PROMPTS", PROMPTS_TEXT)
    reg.save_default(SAVE_NESTI, None, clamp=clamp_nesti)
    reg.save_default(SAVE_RUNE, None, clamp=clamp_rune)
    reg.save_default(SAVE_LOOKS, default_looks(), clamp=clamp_looks)
    for kind, ident, aid, name in UNLOCKS:
        reg.unlock(kind, ident, aid, name)
