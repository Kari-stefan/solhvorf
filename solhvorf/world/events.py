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
"""

import random

from ..config import EVENTS
from ..core.rng import mix_seed
from ..sprites import EXTRA_SPRITES
from ..strings import EVENT_TEXT
from .floor import T_FLOOR

# ══ Gögn pakkans eru í config.py (EVENTS), strings.py (EVENT_TEXT, PROMPTS) og sprites.py
# (kafli P16 í EXTRA_SPRITES). GRIDS er sýn á gridin þar.
GRIDS = {name: EXTRA_SPRITES[name] for name in (
    "e_alfasteinn", "e_alfasteinn_slokkt", "e_haugur", "e_krummi_flug_0",
    "e_krummi_flug_1", "e_dvergasteinn_tomur", "e_haugaeldur_0", "e_haugaeldur_1",
    "e_haugaeldur_2", "e_krummi_0", "e_krummi_1", "e_dvergasteinn_0", "e_dvergasteinn_1",
    "e_hamar_0", "e_hamar_1", "e_draugaljos_0", "e_draugaljos_1", "e_draugaljos_2",
)}

# Ábendingar hlutanna ([E] …) eru í strings.PROMPTS undir þessum lyklum
PROMPT_KEYS = {eid: f"event_{eid}" for eid in EVENTS["order"]}


# ══ Rökfræði ══════════════════════════════════════
EVENT_IDS = tuple(EVENTS["order"])
HAZARD_FREE = (T_FLOOR,)            # aðeins venjulegt gólf (ekki sprunga, svell né bein)

# Salt fyrir hverja slembiröð (öll út frá EVENTS["seed_salt"])
SALT_PICK = 0x01
SALT_SPOT = 0x02
SALT_CHOICE = 0x03
SALT_FX = 0x04


def event_rng(seed, biome_index, salt):
    """Eigin slembiröð atburða: Random(mix_seed(seed, hæð) ^ seed_salt ^ salt)."""
    return random.Random(mix_seed(seed, biome_index) ^ EVENTS["seed_salt"] ^ (salt * 0x9E37))


def pick_event(seed, biome_index):
    """Atburður hæðar `biome_index` (1–3): runið fær röð atburðanna fimm stokkaða úr
    seed og hæð n fær n-ta atburðinn, svo sami atburður kemur ekki tvisvar í runi."""
    order = list(EVENT_IDS)
    event_rng(seed, 0, SALT_PICK).shuffle(order)
    return order[(int(biome_index) - 1) % len(order)]


def options(event_id):
    return tuple(EVENTS[event_id]["options"])


def option_cfg(event_id, option):
    return EVENTS[event_id][option]


def costs(event_id, option):
    """(silfur, lýsi) sem kosturinn kostar."""
    cfg = option_cfg(event_id, option)
    return int(cfg.get("cost_silver", 0)), float(cfg.get("cost_oil", 0))


def can_afford(event_id, option, silver, oil):
    cost_s, cost_o = costs(event_id, option)
    return silver >= cost_s and oil >= cost_o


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
    """
    if option not in options(event_id):
        raise KeyError(f"{event_id}: óþekktur kostur {option!r}")
    cfg = option_cfg(event_id, option)
    cost_s, cost_o = costs(event_id, option)
    out = {"event": event_id, "option": option, "result": option, "n": None,
           "pay_silver": cost_s, "pay_oil": cost_o, "lose_oil": 0.0, "gain_oil": 0.0,
           "heal": 0, "damage_bonus": 0.0, "reveal": False, "follow": False,
           "crow_reward": 0, "spawn": None, "pickups": [], "banner": None, "sounds": [],
           "stash": None, "dig_ms": 0}
    if cost_s:
        out["sounds"].append("silver")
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
    return out


def result_text(outcome):
    """Niðurstöðulínan úr EVENT_TEXT (talan n sett inn)."""
    text = EVENT_TEXT[outcome["event"]]["results"][outcome["result"]]
    n = outcome.get("n")
    if n is not None and "{n}" in text:
        n = int(n) if float(n).is_integer() else n
        text = text.format(n=n)
    return text


def option_cost_text(event_id, option):
    """„15 silfur“ / „10 lýsi“ / "" (ókeypis)."""
    cost_s, cost_o = costs(event_id, option)
    ui = EVENT_TEXT["ui"]
    if cost_s:
        return ui["cost_silver"].format(n=cost_s)
    if cost_o:
        return ui["cost_oil"].format(n=int(cost_o))
    return ""
