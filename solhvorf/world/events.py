"""Atburðir úr þjóðtrú (áfangi 2 · P16): gögn og rökfræði.

Einn atburður á hverri hæð venjulegs runs, í einu bardagaherbergjanna. Allt sem
hér er reiknað er hreint (engin pygame-teikning, enginn RunState): hvaða atburður
kemur á hvaða hæð (`pick_event`), hvar hann stendur (`find_spot`), hvort kostur er á
færi (`can_afford`) og hvað valið gerir (`resolve`). Viðbótin `addons/events.py`
beitir niðurstöðunni á runið og `states/event.py` sýnir valspjaldið.

Slembiröð: atburðir nota ALDREI `run.rng`. `event_rng(seed, biome_index, salt)` býr til
eigin `random.Random` úr seed runsins og númeri hæðar.

Gögnin eru í config.py (EVENTS), strings.py (EVENT_TEXT, PROMPTS) og sprites.py
(kafli P16 í EXTRA_SPRITES); kóðinn les þau í gegnum nöfnin EVENTS, EVENT_TEXT
og GRIDS.

Áfangi 2 · P21: annar hópur atburða, „fundir“ (Fylgja og Óskasteinn). Atburður
hæðarinnar (aðalhópurinn, fimm atburðir P16) er óbreyttur; auk hans stendur fundur
í ÖÐRU bardagaherbergi með líkunum EVENTS_P21["encounter_chance"] (`pick_encounter`,
`find_encounter_spot`). Hver fundur kemur mest einu sinni í runi. Gögn P21 eru í
config.py (EVENTS_P21), strings.py (EVENT_TEXT_P21, PROMPTS) og sprites.py (kafli P21).

v3 · V39: fimm atburðir bætast við aðalhópinn (`EVENTS["order_v39"]`; `EVENT_IDS` 5 → 10)
og þrír sjaldgæfir fundir (`EVENTS_P21["rare_order"]`, `RARE_IDS`), allt skráð í
efnispakkanum `content/packs/v39_atburdir.py`. `ENCOUNTER_IDS` helst Fylgja og
Óskasteinn; `ALL_IDS` og `PROMPT_KEYS` ná yfir alla. `ORIGINAL_IDS` eru fimm atburðir P16:
ný vistun (`variety_on` ósatt) sér aðeins þá (`addons/events.py` sendir þá sem `allowed`),
svo dráttur og slembiröð eru nákvæmlega eins og áður. `rare_plan(seed, plan, allowed)`:
einn sjaldgæfur fundur í runi með líkunum `EVENTS_P21["rare_chance"]` (eigin slembiröð
`Random(mix_seed(seed, 0) ^ rare_salt)`), í stað fyrsta fundar í `encounter_plan` eða á
slembna hæð 1–3 ef planið er tómt. `encounter_plan` sjálft breytist ekki.
"""

import random

from .. import content
content.ensure_loaded()         # V39: atburðir og fundir efnispakkans eru skráðir

from .. import strings as _strings                             # noqa: E402
from ..config import EVENTS, EVENTS_P21                        # noqa: E402
from ..core.rng import mix_seed                                # noqa: E402
from ..sprites import EXTRA_SPRITES                            # noqa: E402
from ..strings import EVENT_TEXT, EVENT_TEXT_P21, PROMPTS      # noqa: E402,F401
from .floor import T_FLOOR                                     # noqa: E402

# P21: gögn funda eru í config.py (EVENTS_P21), strings.py (EVENT_TEXT_P21, PROMPTS) og
# sprites.py (kafli P21 í EXTRA_SPRITES). GRIDS_P21 er sýn á gridin þar.
GRIDS_P21 = {name: EXTRA_SPRITES[name] for name in (
    "f_tofa_0",
    "f_tofa_1",
    "f_tofa_2",
    "f_tofa_3",
    "f_tofa_vor",
    "f_tofa_hvaes",
    "e_oskasteinn_0",
    "e_oskasteinn_1",
    "e_oskasteinn_tomt",
)}

# ══ Gögn pakkans eru í config.py (EVENTS), strings.py (EVENT_TEXT, PROMPTS) og sprites.py
# (kafli P16 í EXTRA_SPRITES). GRIDS er sýn á gridin þar.
GRIDS = {name: EXTRA_SPRITES[name] for name in (
    "e_alfasteinn", "e_alfasteinn_slokkt", "e_haugur", "e_krummi_flug_0",
    "e_krummi_flug_1", "e_dvergasteinn_tomur", "e_haugaeldur_0", "e_haugaeldur_1",
    "e_haugaeldur_2", "e_krummi_0", "e_krummi_1", "e_dvergasteinn_0", "e_dvergasteinn_1",
    "e_hamar_0", "e_hamar_1", "e_draugaljos_0", "e_draugaljos_1", "e_draugaljos_2",
)}

# ══ Rökfræði ══════════════════════════════════════
ORIGINAL_IDS = tuple(EVENTS["order"])               # atburðir P16 (ný vistun sér aðeins þá)
V39_IDS = tuple(EVENTS.get("order_v39", ()))        # V39: fimm nýir atburðir
EVENT_IDS = ORIGINAL_IDS + V39_IDS                  # aðalhópurinn: einn á hæð (5 → 10)
ENCOUNTER_IDS = tuple(EVENTS_P21["order"])          # fundir (P21): mest einn á hæð
RARE_IDS = tuple(EVENTS_P21.get("rare_order", ()))  # V39: sjaldgæfir fundir (mest einn í runi)
ALL_IDS = EVENT_IDS + ENCOUNTER_IDS + RARE_IDS
HAZARD_FREE = (T_FLOOR,)            # aðeins venjulegt gólf (ekki sprunga, svell né bein)

# Ábendingar hlutanna ([E] …) eru í strings.PROMPTS undir þessum lyklum
PROMPT_KEYS = {eid: f"event_{eid}" for eid in ALL_IDS}

# Salt fyrir hverja slembiröð (öll út frá EVENTS["seed_salt"])
SALT_PICK = 0x01
SALT_SPOT = 0x02
SALT_CHOICE = 0x03
SALT_FX = 0x04
SALT_ENC_PICK = 0x11                # fundir (P21): eigin sölt, ofan á EVENTS_P21["seed_salt"]
SALT_ENC_SPOT = 0x12
SALT_ENC_CHOICE = 0x13


def cfg(event_id):
    """Gögn atburðar eða fundar (EVENTS eða EVENTS_P21)."""
    data = EVENTS.get(event_id) if event_id in EVENT_IDS else None
    return data if data is not None else EVENTS_P21[event_id]


def text(event_id):
    """Textar atburðar eða fundar (EVENT_TEXT eða EVENT_TEXT_P21)."""
    if event_id in EVENT_TEXT and event_id in EVENT_IDS:
        return EVENT_TEXT[event_id]
    return EVENT_TEXT_P21[event_id]


def banner_text(key):
    banners = EVENT_TEXT["banners"]
    if key in banners:
        return banners[key]
    if key in EVENT_TEXT_P21["banners"]:
        return EVENT_TEXT_P21["banners"][key]
    return _v39_text()["banners"][key]


def _v39_text():
    """V39: tafla pakkans (borðar); tóm ef pakkinn er ekki skráður."""
    return getattr(_strings, "EVENT_TEXT_V39", None) or {"banners": {}}


def kind_of(event_id):
    """"event" (aðalhópurinn) eða "encounter" (fundir P21 og sjaldgæfir fundir V39)."""
    return "event" if event_id in EVENT_IDS else "encounter"


def met_key(event_id):
    """Auðkennið í atburðinum event_met (V38 les "event:<id>" og "encounter:<id>")."""
    return f"{kind_of(event_id)}:{event_id}"


def event_rng(seed, biome_index, salt):
    """Eigin slembiröð atburða: Random(mix_seed(seed, hæð) ^ seed_salt ^ salt)."""
    return random.Random(mix_seed(seed, biome_index) ^ EVENTS["seed_salt"] ^ (salt * 0x9E37))


def pick_event(seed, biome_index, allowed=None, fresh=()):
    """Atburður hæðar `biome_index` (1–3): runið fær röð atburðanna fimm stokkaða úr
    seed og hæð n fær n-ta atburðinn, svo sami atburður kemur ekki tvisvar í runi.

    V21: `allowed` (opnir atburðir): röðin er stokkuð úr opnum atburðum (None ef enginn
    er opinn); `fresh` (nýopnaðir) fara fremst, svo nýr atburður er atburður 1. hæðar."""
    order = list(EVENT_IDS) if allowed is None else [e for e in EVENT_IDS if e in allowed]
    if not order:
        return None
    event_rng(seed, 0, SALT_PICK).shuffle(order)
    first = [e for e in dict.fromkeys(fresh) if e in order]
    if first:
        order = first + [e for e in order if e not in first]
    return order[(int(biome_index) - 1) % len(order)]


def encounter_rng(seed, biome_index, salt):
    """Eigin slembiröð funda (P21); óháð slembiröð atburða P16 og run.rng."""
    return random.Random(mix_seed(seed, biome_index) ^ EVENTS_P21["seed_salt"]
                         ^ (salt * 0x9E37))


def encounter_plan(seed, floors=3, allowed=None, fresh=()):
    """{hæð: fundur} fyrir allt runið: hver hæð fær fund með líkunum
    encounter_chance; fundirnir koma í stokkaðri röð, hver mest einu sinni.

    V21: `allowed` (opnir fundir) síar stokkuðu röðina (sömu slembiköll); nýopnaður
    fundur (`fresh`) er á 1. hæð og líkurnar hunsaðar þar."""
    rng = encounter_rng(seed, 0, SALT_ENC_PICK)
    order = list(ENCOUNTER_IDS)
    rng.shuffle(order)
    if allowed is not None:
        order = [e for e in order if e in allowed]
    plan = {}
    first = [e for e in dict.fromkeys(fresh) if e in order]
    if first:
        plan[1] = first[0]
        order.remove(first[0])
    for n in range(1, int(floors) + 1):
        roll = rng.random()
        if n in plan:
            continue
        if roll < EVENTS_P21["encounter_chance"] and order:
            plan[n] = order.pop(0)
    return plan


def rare_rng(seed):
    """V39: eigin slembiröð sjaldgæfra funda: Random(mix_seed(seed, 0) ^ rare_salt)."""
    return random.Random(mix_seed(seed, 0) ^ int(EVENTS_P21["rare_salt"]))


def rare_plan(seed, plan=None, allowed=None, floors=3, keep=()):
    """V39: (hæð, fundur) sjaldgæfs fundar runsins eða None. Með líkunum rare_chance er
    einn af opnum sjaldgæfum fundum (`allowed`, None = allir; jafnar líkur) dreginn; hann
    kemur í stað fyrsta fundar í `plan` (encounter_plan), eða á slembna hæð 1–floors ef
    planið er tómt. `keep` (nýopnaðir fundir, V21): hæð þeirra víkur ekki; þá fyrsti annar
    fundur í planinu, eða fyrsta hæð án fundar. Hreint: sama seed gefur sama svar."""
    ids = list(RARE_IDS) if allowed is None else [e for e in RARE_IDS if e in allowed]
    rng = rare_rng(seed)
    roll = rng.random()
    pick = rng.random()
    where = rng.randrange(1, int(floors) + 1)
    if roll >= float(EVENTS_P21["rare_chance"]) or not ids:
        return None
    enc = ids[min(len(ids) - 1, int(pick * len(ids)))]
    plan = {} if plan is None else plan
    if not plan:
        return where, enc
    free = [f for f in sorted(plan) if plan[f] not in keep]
    if free:
        return free[0], enc
    empty = [f for f in range(1, int(floors) + 1) if f not in plan]
    return (empty[0], enc) if empty else None


def pick_encounter(seed, biome_index, allowed=None, fresh=()):
    """Fundur hæðar `biome_index` eða None (V21: allowed og fresh eins og í
    encounter_plan)."""
    return encounter_plan(seed, allowed=allowed, fresh=fresh).get(int(biome_index))


def find_encounter_spot(floor, seed, biome_index, exclude_room=None, avoid=()):
    """(room, (tx, ty)) fundarins: annað bardagaherbergi en `exclude_room`, sömu
    staðsetningarreglur og atburður hæðarinnar og minnst min_gap_tiles frá `avoid`."""
    rng = encounter_rng(seed, biome_index, SALT_ENC_SPOT)
    rooms = sorted((r for r in floor.rooms if r.type in EVENTS_P21["room_types"]
                    and r is not exclude_room), key=lambda r: r.index)
    rng.shuffle(rooms)
    gap = int(EVENTS["min_gap_tiles"])
    for room in rooms:
        tiles = [t for t in candidate_tiles(floor, room)
                 if all(max(abs(t[0] - ax), abs(t[1] - ay)) >= gap for ax, ay in avoid)]
        if tiles:
            return room, rng.choice(tiles)
    return None


def options(event_id):
    return tuple(cfg(event_id)["options"])


def option_cfg(event_id, option):
    return cfg(event_id)[option]


def costs(event_id, option):
    """(silfur, lýsi) sem kosturinn kostar."""
    cfg = option_cfg(event_id, option)
    return int(cfg.get("cost_silver", 0)), float(cfg.get("cost_oil", 0))


def can_afford(event_id, option, silver, oil):
    cost_s, cost_o = costs(event_id, option)
    return silver >= cost_s and oil >= cost_o


def available(event_id, option, silver, oil, hp=0, max_hp=0):
    """Má velja kostinn? Efni á honum og (Óskasteinn: líf) Sunna ekki með full líf."""
    if option not in options(event_id) or not can_afford(event_id, option, silver, oil):
        return False
    ocfg = option_cfg(event_id, option)
    if ocfg.get("needs_hurt") and hp >= max_hp:
        return False
    floor_hp = ocfg.get("min_max_hp")       # V39 (Gráskinna): hámarkslíf fer ekki undir þetta
    if floor_hp is not None and max_hp and max_hp <= int(floor_hp):
        return False
    return True


def _blocked_points(floor, room):
    """Tiles sem atburðurinn má ekki standa nærri: dyr, eldstæði, tunnur og miðjur
    sérherbergja (kista, rúnasteinn, Huldukonan)."""
    pts = set()
    for r in floor.rooms:
        for door in r.doors:
            pts.update(tuple(t) for t in door)
        pts.update(tuple(t) for t in r.braziers)
        if r.type in ("chest", "rune", "merchant"):
            pts.add(r.center_tile())
    pts.update(tuple(t) for t in floor.barrels)
    return pts


def _spot_ok(floor, tx, ty, blocked, gap, wall_gap):
    if not floor.in_bounds(tx, ty) or floor.tiles[ty][tx] not in HAZARD_FREE:
        return False
    for dy in range(-wall_gap, wall_gap + 1):
        for dx in range(-wall_gap, wall_gap + 1):
            if not floor.is_floor_tile(tx + dx, ty + dy):
                return False
    for bx, by in blocked:
        if max(abs(bx - tx), abs(by - ty)) < gap:
            return False
    return True


def candidate_tiles(floor, room):
    """Lausir staðir í herberginu (raðaðir), eftir reglunum í EVENTS."""
    blocked = _blocked_points(floor, room)
    blocked.add(room.center_tile())
    gap = int(EVENTS["min_gap_tiles"])
    cgap = int(EVENTS["center_gap_tiles"])
    wall_gap = int(EVENTS["wall_gap_tiles"])
    cx, cy = room.center_tile()
    out = []
    for tx, ty in room.interior_tiles():
        if max(abs(cx - tx), abs(cy - ty)) < cgap:
            continue
        if _spot_ok(floor, tx, ty, blocked, gap, wall_gap):
            out.append((tx, ty))
    return out


def find_spot(floor, seed, biome_index):
    """(room, (tx, ty)) fyrir atburð hæðarinnar, eða None ef enginn staður er laus.
    Bardagaherbergi er valið með eigin slembiröð; ef það hefur engan lausan stað er
    reynt við hin í sömu röð."""
    rng = event_rng(seed, biome_index, SALT_SPOT)
    rooms = sorted((r for r in floor.rooms if r.type in EVENTS["room_types"]),
                   key=lambda r: r.index)
    rng.shuffle(rooms)
    for room in rooms:
        tiles = candidate_tiles(floor, room)
        if tiles:
            return room, rng.choice(tiles)
    return None


def resolve(event_id, option, rng):
    """Hvað valið gerir (hreint: aðeins `rng` er notað). Skilar dict:

    result   lykill í EVENT_TEXT[event_id]["results"];  n: talan í niðurstöðulínunni
    pay_silver, pay_oil   kostnaður (dreginn strax)
    lose_oil, gain_oil, heal, damage_bonus, reveal, follow, crow_reward
    spawn    (enemy_id, fallback_id, fallback_elite, count) eða None
    pickups  [(kind, amount)] sem birtast við hlutinn (eða felustaðinn)
    banner   lykill í EVENT_TEXT["banners"] eða None;  sounds: hljóð-id sem eru til
    stash    True/False/None (Draugaljós);  dig_ms: graftartími (Haugaeldur)

    V39: spawn_elite / extra (vera atburðarins sem Elite / utan budget), reward_safe
    (Dys), max_oil og floor_extra (Tilberasmjör), ride / hp_cost / fade_ms (Nykurinn),
    rob (Útilegumannabæli; upphæðin dregst í viðbótinni), max_hp og stave_offer
    (Gráskinna), gamble (Sæmundur), show (Marbendill), train (Huldufólk), line_banner
    (niðurstöðulínan er borðinn), hp / oil / s (tölurnar {hp}, {oil}, {s} í línunni).
    """
    if option not in options(event_id):
        raise KeyError(f"{event_id}: óþekktur kostur {option!r}")
    cfg = option_cfg(event_id, option)
    cost_s, cost_o = costs(event_id, option)
    out = {"event": event_id, "option": option, "result": option, "n": None,
           "pay_silver": cost_s, "pay_oil": cost_o, "lose_oil": 0.0, "gain_oil": 0.0,
           "heal": 0, "damage_bonus": 0.0, "reveal": False, "follow": False,
           "crow_reward": 0, "spawn": None, "pickups": [], "banner": None, "sounds": [],
           "stash": None, "dig_ms": 0, "companion": None, "pickup_at_player": False,
           # V39
           "spawn_elite": False, "extra": False, "reward_safe": False, "max_oil": 0.0,
           "floor_extra": None, "ride": None, "hp_cost": 0, "fade_ms": 0, "rob": 0,
           "max_hp": 0, "stave_offer": 0, "gamble": None, "show": (), "train": False,
           "line_banner": None, "hp": None, "oil": None, "s": None}
    if cost_s:
        out["sounds"].append("silver")
    if event_id in V39_IDS or event_id in RARE_IDS:
        _resolve_v39(event_id, option, cfg, rng, out)
        return out
    if event_id == "alfasteinn":
        if option == "offer":
            kind = rng.choice(cfg["blessings"])
            out["result"] = f"offer_{kind}"
            if kind == "heal":
                out["heal"] = out["n"] = int(cfg["heal"])
            elif kind == "oil":
                out["gain_oil"] = out["n"] = cfg["oil"]
            else:
                out["damage_bonus"] = cfg["damage_bonus"]
                out["n"] = round(cfg["damage_bonus"] * 100)
            out["banner"] = "blessing"
            out["sounds"].append("rune")
        elif option == "knock":
            out["lose_oil"] = out["n"] = cfg["lose_oil"]
            out["spawn"] = (cfg["spawn"], cfg["spawn"], False, int(cfg["count"]))
            out["banner"] = "curse"
            out["sounds"].append("door_lock")
    elif event_id == "haugaeldur":
        if option == "dig":
            silver = rng.randint(*cfg["silver"])
            wake = rng.random() < cfg["wake_chance"]
            out["n"] = silver
            out["pickups"] = [("silver", silver)]
            out["dig_ms"] = int(cfg["dig_ms"])
            out["result"] = "dig_wake" if wake else "dig_safe"
            if wake:
                out["spawn"] = (cfg["spawn"], cfg["fallback"], bool(cfg["fallback_elite"]), 1)
                out["banner"] = "haugbui"
                out["sounds"].append("door_lock")
        elif option == "douse":
            out["n"] = int(cfg["silver"])
            out["pickups"] = [("silver", int(cfg["silver"]))]
            out["sounds"].append("oil")
    elif event_id == "krummi":
        if option == "feed":
            lo, hi = cfg["reward"]
            out["reveal"] = bool(cfg["reveal"])
            out["crow_reward"] = rng.randint(lo, hi)
        elif option == "shoo":
            out["follow"] = bool(cfg["follow"])
    elif event_id == "dvergasteinn":
        if option == "sharpen":
            out["damage_bonus"] = cfg["damage_bonus"]
            out["n"] = round(cfg["damage_bonus"] * 100)
            out["banner"] = "sharpen"
            out["sounds"].append("rune")
        elif option == "oil":
            out["gain_oil"] = out["n"] = cfg["oil"]
            out["sounds"].append("oil")
    elif event_id == "draugaljos":
        if option == "follow":
            stash = rng.random() < cfg["stash_chance"]
            out["stash"] = stash
            if stash:
                out["result"] = "follow_stash"
                out["pickups"] = [("oil", cfg["oil"]), ("silver", int(cfg["silver"]))]
            else:
                out["result"] = "follow_ambush"
                out["spawn"] = (cfg["spawn"], cfg["fallback"], False, int(cfg["count"]))
                out["banner"] = "ambush"
                out["sounds"].append("door_lock")
    elif event_id == "fylgja":
        if cfg.get("companion"):
            out["companion"] = cfg["companion"]
            out["banner"] = "fylgja"
            out["sounds"].append("rune")
    elif event_id == "oskasteinn":
        out["banner"] = "wish"
        if option == "light":
            out["gain_oil"] = out["n"] = cfg["oil"]
            out["sounds"].append("oil")
        elif option == "life":
            out["heal"] = out["n"] = int(cfg["heal"])
            out["sounds"].append("rune")
        elif option == "wealth":
            out["n"] = int(cfg["silver"])
            out["pickups"] = [("silver", int(cfg["silver"]))]
            out["pickup_at_player"] = True
            out["sounds"].append("silver")
    return out


def _resolve_v39(event_id, option, cfg, rng, out):
    """V39: niðurstöður nýju atburðanna og sjaldgæfu fundanna (hreint; aðeins `rng`)."""
    if event_id == "dys":
        if option == "kasta":
            out["reward_safe"] = True
            out["sounds"].append("rune")
        elif option == "rjufa":
            silver = int(cfg["silver"])
            out["n"] = silver
            out["pickups"] = [("silver", silver)]
            out["spawn"] = (cfg["spawn"], cfg["fallback"], bool(cfg["elite"]), int(cfg["count"]))
            out["spawn_elite"] = bool(cfg["elite"])
            out["extra"] = True
            out["banner"] = "dys"
            out["sounds"].append("door_lock")
    elif event_id == "tilberasmjor":
        if option == "borda":
            out["max_oil"] = float(cfg["max_oil"])
            out["n"] = int(cfg["max_oil"])
            out["floor_extra"] = (cfg["spawn"], int(cfg["count"]))
            out["sounds"].append("oil")
        elif option == "krossa":
            out["gain_oil"] = out["n"] = cfg["oil"]
            out["sounds"].append("oil")
    elif event_id == "nykurtjorn":
        if option == "setjast":
            ride = rng.random() < float(cfg["ride_chance"])
            out["ride"] = ride
            if ride:
                out["result"] = "setjast_ride"
                out["fade_ms"] = int(cfg["fade_ms"])
            else:
                out["result"] = "setjast_fall"
                out["hp_cost"] = out["hp"] = int(cfg["fall_hp"])
                out["lose_oil"] = float(cfg["fall_oil"])
                out["oil"] = cfg["fall_oil"]
                out["sounds"].append("door_lock")
        elif option == "nefna":
            silver = int(cfg["silver"])
            out["n"] = silver
            out["pickups"] = [("silver", silver)]
            out["sounds"].append("silver")
    elif event_id == "baeli":
        if option == "borda":
            out["heal"] = out["n"] = int(cfg["heal"])
            if rng.random() < float(cfg["rob_chance"]):
                out["result"] = "borda_rob"
                out["rob"] = out["s"] = int(cfg["rob_silver"])
            else:
                out["result"] = "borda_ok"
            out["sounds"].append("rune")
        elif option == "stela":
            out["heal"] = out["n"] = int(cfg["heal"])
            out["spawn"] = (cfg["spawn"], cfg["spawn"], False, int(cfg["count"]))
            out["extra"] = True
            out["banner"] = "baeli"
            out["sounds"].append("door_lock")
    elif event_id == "graskinna":
        if option == "lesa":
            out["max_hp"] = int(cfg["max_hp"])
            out["n"] = abs(int(cfg["max_hp"]))
            out["stave_offer"] = int(cfg["offer"])
            out["sounds"].append("rune")
        elif option == "brenna":
            out["gain_oil"] = out["n"] = cfg["oil"]
            out["sounds"].append("oil")
    elif event_id == "saemundur":
        if option == "vedja":
            win = rng.random() < float(cfg["win_chance"])
            out["gamble"] = win
            out["result"] = "vedja_win" if win else "vedja_lose"
        elif option == "rad":
            out["reveal"] = bool(cfg["reveal"])
    elif event_id == "marbendill":
        if option == "borga":
            out["show"] = tuple(cfg["show"])
            out["banner"] = "marbendill"
    elif event_id == "huldufolk":
        if option == "kyrr":
            out["train"] = True
            out["line_banner"] = "huldufolk"


def _num(value):
    value = float(value)
    return int(value) if value.is_integer() else value


def result_text(outcome):
    """Niðurstöðulínan úr EVENT_TEXT (tölurnar {n}, og V39: {hp}, {oil}, {s}, settar inn).
    V39: `line_banner` (Huldufólk: „Stattu kyrr.“) í stað línu úr results."""
    key = outcome.get("line_banner")
    if key is not None:
        return banner_text(key)
    line = text(outcome["event"])["results"][outcome["result"]]
    n = outcome.get("n")
    for name in ("n", "hp", "oil", "s"):
        mark = "{" + name + "}"
        if mark not in line:
            continue
        value = outcome.get(name)
        if value is None:
            value = n
        if value is not None:
            line = line.replace(mark, str(_num(value)))
    return line


def option_label(event_id, option):
    """Texti kostsins; V39: `{n}` verður kostnaðurinn í silfri (Sæmundur, Marbendill)."""
    label = text(event_id)["options"][option]
    if "{n}" in label:
        label = label.replace("{n}", str(costs(event_id, option)[0]))
    return label


def option_cost_text(event_id, option):
    """„15 silfur“ / „10 lýsi“ / "" (ókeypis)."""
    cost_s, cost_o = costs(event_id, option)
    ui = EVENT_TEXT["ui"]
    if cost_s:
        return ui["cost_silver"].format(n=cost_s)
    if cost_o:
        return ui["cost_oil"].format(n=int(cost_o))
    return ""
