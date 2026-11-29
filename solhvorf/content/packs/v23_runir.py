"""V23 · Rúnir 18 → 26 og tíu bandrúnir (PLAN-V3.md, V23): efni pakkans.

- 18 færslur með `reg.rune(...)` í RUNES, RUNE_CLASSES, RUNE_GLYPHS og strings.RUNES:
  bandrúnirnar tíu FYRST, svo fornrúnirnar átta, svo síðasti lykill RUNES sé venjuleg rún
  (`dagur`; tvö próf taka allar nema síðustu og vænta hennar í tilboði).
- Bandrún: `rarity: "band"` (EKKI í RARITY_WEIGHTS: aldrei dregin í venjulegu tilboði),
  `parents` (foreldrarnir tveir), `meaning` = BANDRUNE["meaning"] með nöfnum foreldra,
  tákn = línur beggja foreldra í sömu röð (lína sem er þegar komin er ekki endurtekin:
  Hrímhagl hefur línur Hagals, því Íss er stafurinn einn), `unlock=None`.
- Nýtt í config: RARITY_COLORS["band"], PALETTE["v"], RUNE_NEEDS, BANDRUNES og
  KEYS["pick_4"] (fjórða spjaldið þegar Gjöf bætir við Boss-tilboðið; viðbót ritara).
- Nýtt í strings: BANDRUNE. strings.RARITY_NAMES helst með þrjá lykla (próf festir það).
- Klasarnir eru í `solhvorf/runes/v23_runir.py` (fluttir inn í register, letilega).

Tölurnar í töflunum (RUNES[id]) eru stillanlegar (V47); próf lesa þær þaðan.
"""

# ── Fornrúnirnar átta (röð töflunnar): (id, nafn, merking, rarity, config, áhrif, tákn,
# opnun). Tölur orðrétt úr pakkalýsingunni.
FORNRUNES = (
    ("jor", "Jór", "hestur", "common",
     {"speed": 0.35, "ms": 1200},
     "Eftir Dash: +35% hraði í 1,2 s.",
     [(0, 6, 0, 0), (0, 0, 2, 2.5), (2, 2.5, 4, 0), (4, 0, 4, 6)],
     "dodge25"),
    ("vend", "Vend", "gleði", "common",
     {"damage": 0.06, "max_stacks": 5, "decay_ms": 3000},
     "Hvert dráp: +6% damage, mest +30%. Fellur niður eftir 3 s án dráps.",
     [(1, 0, 1, 6), (1, 0, 3.5, 1.5), (3.5, 1.5, 1, 3)],
     "rune_master"),
    ("ing", "Ing", "frjósemi", "common",
     {"stat": "reward_chance", "set": 1.0},
     "Hreinsað bardagaherbergi gefur alltaf verðlaun.",
     [(2, 0, 4, 3), (4, 3, 2, 6), (2, 6, 0, 3), (0, 3, 2, 0)],
     "braziers50"),
    ("gjof", "Gjöf", "gjöf", "rare",
     {"extra": 1},
     "Rúnasteinar og Bossar bjóða einni rún fleira.",
     [(0, 0, 4, 6), (4, 0, 0, 6)],
     "rune_master"),
    ("elgur", "Elgur", "vörn", "rare",
     {"stat": "iframes_ms", "add": 400, "radius": 48, "push_px": 40, "stun_ms": 800},
     "Þegar þú meiðist hrökkva nálægir óvinir frá og vankast. Lengri i-frames.",
     [(2, 0, 2, 6), (2, 4, 0, 1.5), (2, 4, 4, 1.5)],
     "near_death"),
    ("perd", "Perð", "leynd", "rare",
     {"oil": 30, "damage": 0.35, "speed": 0.10, "shadow_mult": 1.5},
     "Við 30 lýsi eða minna: +35% damage og +10% hraði. Skuggabaldur bíður lengur.",
     [(0.5, 0, 0.5, 6), (0.5, 0, 2, 1.5), (2, 1.5, 3.5, 0), (0.5, 6, 2, 4.5),
      (2, 4.5, 3.5, 6)],
     "in_the_dark"),
    ("odal", "Óðal", "arfur", "rare",
     {"damage": 0.01, "per_silver": 10, "max": 0.30},
     "+1% damage fyrir hver 10 silfur sem þú berð, mest +30%.",
     [(2, 0, 4, 2.5), (2, 0, 0, 2.5), (0, 2.5, 3.5, 6), (4, 2.5, 0.5, 6)],
     "flikur8"),
    ("dagur", "Dagur", "dagur", "mighty",
     {"stat": "brazier_cost", "set": 5, "radius": 64, "damage": 20, "stun_ms": 1200},
     "Eldstæði kosta 5 lýsi og særa og vanka óvini í ljósi sínu þegar þau kvikna.",
     [(0, 0, 0, 6), (4, 0, 4, 6), (0, 0, 4, 6), (4, 0, 0, 6)],
     "solstice"),
)

# ── Bandrúnirnar tíu (röð töflunnar): (id, nafn, foreldrar, config, áhrif) ──
BANDRUNES_TABLE = (
    ("midnaetursol", "Miðnætursól", ("sol", "ur"),
     {"min_radius_frac": 0.6},
     "Ljós lampans fer aldrei undir 60% meðan lýsi er eftir."),
    ("hrimhagl", "Hrímhagl", ("hagall", "iss"),
     {"radius_mult": 1.5, "stun_ms": 1200, "boss_slow": 0.5, "boss_slow_ms": 1200},
     "Haglélið stækkar og frystir óvini í 1,2 s."),
    ("berserksgangur", "Berserksgangur", ("tyr", "naud"),
     {"stat": "need_hp", "set": 4, "interval_mult": 0.85},
     "Nauð gildir við 4 líf eða minna og þú slærð 15% hraðar á meðan."),
    ("skelfir", "Skelfir", ("oss", "aegishjalmur"),
     {"stat": "flare_cost", "set": 10, "feared_mult": 1.5},
     "Óttaslegnir óvinir taka +50% damage. Blossi kostar 10 lýsi."),
    ("gandreid", "Gandreið", ("reid", "logur"),
     {"damage": 10},
     "Dash fer í gegnum óvini og gerir 10 damage á hvern."),
    ("gnaegd", "Gnægð", ("fe", "bjarkan"),
     {"silver": (5, 8), "chest_oil": 20, "salt": 0x6E4D},
     "Tunnur gefa líka silfur og kistur tvöfalt lýsi."),
    ("solbruni", "Sólbruni", ("sol", "kaun"),
     {"damage": 1, "interval_ms": 500},
     "Óvinir í ljósi lampans taka 2 damage á sekúndu."),
    ("jotunmodur", "Jötunmóður", ("thurs", "ar"),
     {"heal": 4, "oil": 20},
     "Ár læknar 4 líf og gefur 20 lýsi."),
    ("banaskot", "Banaskot", ("kaun", "yr"),
     {"chance": 0.5},
     "Sérárásir hafa 50% líkur á crit."),
    ("dagrenning", "Dagrenning", ("dagur", "oss"),
     {"radius": 80},
     "Blossi kveikir á öllum eldstæðum í kringum þig án kostnaðar."),
)

BAND = "band"
BAND_COLOR = "#C792EA"
RARITY_COLORS_NEW = {BAND: BAND_COLOR}
PALETTE_NEW = {"v": BAND_COLOR}
RUNE_NEEDS = {"tyr": "melee", "iss": "melee"}
BANDRUNES = {"slot_chance": 0.5, "salt": 0xBA4D}
BANDRUNE_TEXT = {"rarity": "Bandrún", "meaning": "{a} + {b}"}
KEYS_NEW = {"pick_4": ["4"]}        # viðbót ritara: fjórða spjaldið (Gjöf og Boss)


def band_glyph(lines_a, lines_b):
    """Línur beggja foreldra í sömu röð; lína sem er þegar komin kemur ekki aftur."""
    out = [tuple(line) for line in lines_a]
    for line in lines_b:
        if tuple(line) not in out:
            out.append(tuple(line))
    return out


def _name_of(strings, ident, own):
    if ident in own:
        return own[ident]
    return strings.RUNES[ident]["name"]


def rune_class(rid):
    """── X17 ── klasi rúnarinnar sem strengur (runes/v23_runir.py: <Id>Rune); pakkinn
    flytur ekki inn pygame (content/__init__.py)."""
    return f"runes.v23_runir:{rid.capitalize()}Rune"


def register(reg):
    cfg = reg.targets.config
    s = reg.targets.strings
    own_names = {rid: name for rid, name, *_ in FORNRUNES}
    own_glyphs = {rid: glyph for rid, _n, _m, _r, _c, _e, glyph, _u in FORNRUNES}

    def glyph_of(ident):
        return own_glyphs.get(ident) or cfg.RUNE_GLYPHS[ident]

    # Litir og töflur fyrst (rúnirnar sjálfar lesa þær ekki við skráningu)
    reg.config("RARITY_COLORS", dict(RARITY_COLORS_NEW))
    reg.config("PALETTE", dict(PALETTE_NEW))
    reg.config("RUNE_NEEDS", dict(RUNE_NEEDS))
    reg.config("BANDRUNES", dict(BANDRUNES))
    reg.config("KEYS", {k: list(v) for k, v in KEYS_NEW.items()})
    reg.strings("BANDRUNE", dict(BANDRUNE_TEXT))

    # Bandrúnirnar tíu
    for rid, name, parents, conf, effect in BANDRUNES_TABLE:
        a, b = parents
        meaning = BANDRUNE_TEXT["meaning"].format(a=_name_of(s, a, own_names),
                                                  b=_name_of(s, b, own_names))
        entry = {"rarity": BAND, "parents": tuple(parents), **conf}
        reg.rune(rid, rune_class(rid), entry, band_glyph(glyph_of(a), glyph_of(b)),
                 name, {"meaning": meaning, "effect": effect}, unlock=None)

    # Fornrúnirnar átta
    for rid, name, meaning, rarity, conf, effect, glyph, unlock in FORNRUNES:
        entry = {"rarity": rarity, **conf}
        reg.rune(rid, rune_class(rid), entry, [tuple(g) for g in glyph], name,
                 {"meaning": meaning, "effect": effect}, unlock=unlock)
