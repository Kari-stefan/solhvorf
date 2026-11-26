"""P27 · Verk 1: talning nýs efnis án spilunar (mælitæki, EKKI hluti af leiksins).

Fyrir N seeds × 3 hæðir er hver hæð búin til með FloorGenerator og hreinu
ákvörðunarföllum viðbótanna kallað í sömu röð og RunState kallar á on_floor
(haunts/moods 60 → events 70 → boli 80 → galdravedur 140). Engin spilun.
`--verify K` hleður K seeds × 3 hæðir í raunverulegum RunState (Game(headless=True))
og ber saman það sem viðbæturnar ákváðu við hreinu útkomuna.

Auk þess: hagkerfi (silfur, lýsi, líf) úr gildunum í config.py, með Monte Carlo
yfir raunverulegu plan_waves (bylgjur) og staves.offer (galdrastafir).

Keyrsla:  .venv/Scripts/python build/balance/census.py [--seeds 500] [--verify 20]
Út:       build/balance/census.json og töflur á stdout.
"""

import argparse
import json
import os
import random
import sys
from collections import Counter, defaultdict

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from pygame.math import Vector2  # noqa: E402

from solhvorf import config as C  # noqa: E402
from solhvorf.addons import boli as boli_mod  # noqa: E402
from solhvorf.addons import galdravedur as gv_mod  # noqa: E402
from solhvorf.addons import haunts as haunts_mod  # noqa: E402
from solhvorf.addons.moods import FIGHT_SALT  # noqa: E402
from solhvorf.world import events as ev  # noqa: E402
from solhvorf.world import moods as moods_mod  # noqa: E402
from solhvorf.world import spawner  # noqa: E402
from solhvorf.world import staves as st  # noqa: E402
from solhvorf.world.generator import FloorGenerator  # noqa: E402

TILE = C.TILE
FLOORS = (1, 2, 3)


# ══ Ein hæð: hvað viðbæturnar ákveða ═════════════════
def gate_tile(tiles):
    cx = sum(t[0] for t in tiles) / len(tiles)
    cy = sum(t[1] for t in tiles) / len(tiles)
    return (int((cx + 0.5) * TILE // TILE), int((cy + 0.5) * TILE // TILE))


def base_prop_tiles(floor):
    """Tiles props sem RunState.load_floor býr til (hlið, hurðir, eldstæði, tunnur,
    kista/rúnasteinn/Huldukona), eins og BoliAddon._prop_tiles sér þau."""
    out = set()
    boss = floor.boss_room
    if boss is not None:
        for door in boss.doors:
            out.add(gate_tile(door))
    done = set()
    for room in floor.rooms:
        if room.type not in ("combat", "elite"):
            continue
        for door in room.doors:
            key = frozenset(map(tuple, door))
            if key in done:
                continue
            done.add(key)
            out.add(gate_tile(door))
    for room in floor.rooms:
        out.update(tuple(t) for t in room.braziers)
    out.update(tuple(t) for t in floor.barrels)
    for room in floor.rooms:
        if room.type in ("chest", "rune", "merchant"):
            out.add(room.center_tile())
    return out


class _World:
    def __init__(self, floor):
        self.floor = floor


def plan_floor(seed, n, floor=None):
    """Allt sem viðbætur nýs efnis ákveða á hæð n (hrein föll leiksins)."""
    floor = floor or FloorGenerator().generate(seed, n)
    out = {"seed": seed, "floor": n}
    # haunts (order 60)
    haug = haunts_mod.plan_haug(floor, seed, n)
    out["haug"] = None if haug is None else {
        "home": (haug["home"].x, haug["home"].y), "room": haug["room"].index}
    glugg = haunts_mod.plan_glugg(floor, seed, n)
    out["glugg"] = None if glugg is None else floor.tile_at(glugg)
    # moods (order 60)
    mroom, mood_id = moods_mod.pick_mood(seed, n, floor)
    out["mood"] = None if mood_id is None else {"id": mood_id, "room": mroom.index}
    if mood_id == "glodagos":
        rng = random.Random(moods_mod.mood_seed(seed, n) ^ FIGHT_SALT ^ (mroom.index * 7919))
        out["mood"]["craters"] = moods_mod.crater_tiles(_World(floor), mroom, rng)
    # events (order 70)
    spot = ev.find_spot(floor, seed, n)
    main_tile = None
    main_room = None
    if spot is not None:
        main_room, main_tile = spot
        out["event"] = {"id": ev.pick_event(seed, n), "room": main_room.index,
                        "tile": main_tile}
    else:
        out["event"] = None
        out["event_would_be"] = ev.pick_event(seed, n)
    enc = ev.pick_encounter(seed, n)
    out["encounter"] = None
    out["encounter_planned"] = enc
    if enc is not None:
        espot = ev.find_encounter_spot(floor, seed, n, exclude_room=main_room,
                                       avoid=(main_tile,) if main_tile else ())
        if espot is not None:
            out["encounter"] = {"id": enc, "room": espot[0].index, "tile": espot[1]}
    # boli (order 80)
    extra = base_prop_tiles(floor)
    if main_tile:
        extra.add(main_tile)
    if out["encounter"]:
        extra.add(out["encounter"]["tile"])
    hide = boli_mod.plan_hide(floor, seed, n, extra=extra)
    out["boli"] = None if hide is None else {"room": hide["room"].index,
                                             "tiles": list(hide["tiles"])}
    if n in C.BOLI["biomes"] and hide is None:
        rr = boli_mod.boli_rng(seed, n, C.BOLI["salt"]).random()
        out["boli_no_spot"] = rr < C.BOLI["chance"]
    # galdravedur (order 140): ákvörðunin; skilyrðið (2 hreinsuð + gangur) metið hér
    happens, _, _ = gv_mod.decide(seed, n)
    out["galdravedur"] = bool(happens)
    return floor, out


# ══ Árekstrar og hleðsla ═════════════════════════════
def haug_tiles(floor, home):
    hw, hh = C.HAUNTS["haug_clear"]
    x, y = home
    tx0, ty0 = floor.tile_at((x - hw, y - hh))
    tx1, ty1 = floor.tile_at((x + hw - 1, y + hh - 1))
    return [(tx, ty) for ty in range(ty0, ty1 + 1) for tx in range(tx0, tx1 + 1)]


def objects_of(floor, plan):
    """[(nafn, herbergi, [tiles])] fyrir hluti nýja efnisins á hæðinni."""
    objs = []
    if plan["event"]:
        objs.append(("event:" + plan["event"]["id"], plan["event"]["room"], [plan["event"]["tile"]]))
    if plan["encounter"]:
        objs.append(("encounter:" + plan["encounter"]["id"], plan["encounter"]["room"],
                     [plan["encounter"]["tile"]]))
    if plan["haug"]:
        objs.append(("haug", plan["haug"]["room"], haug_tiles(floor, plan["haug"]["home"])))
    if plan["glugg"]:
        r = floor.room_at(((plan["glugg"][0] + 0.5) * TILE, (plan["glugg"][1] + 0.5) * TILE))
        objs.append(("gluggagaegir", None if r is None else r.index, [tuple(plan["glugg"])]))
    if plan["boli"]:
        objs.append(("boli_hide", plan["boli"]["room"], [tuple(t) for t in plan["boli"]["tiles"]]))
    if plan["mood"] and plan["mood"].get("craters"):
        for t in plan["mood"]["craters"]:
            objs.append(("crater", plan["mood"]["room"], [tuple(t)]))
    return objs


def blockers(floor):
    """Tiles sem enginn hlutur nýja efnisins á að lenda á: dyr, eldstæði, tunnur,
    miðjur sérherbergja (kista, rúnasteinn, Huldukona) og súlur."""
    b = {}
    for room in floor.rooms:
        for door in room.doors:
            for t in door:
                b[tuple(t)] = "door"
        for t in room.braziers:
            b[tuple(t)] = "brazier"
        for px, py in room.pillars:
            for t in ((px, py), (px + 1, py), (px, py + 1), (px + 1, py + 1)):
                b[t] = "pillar"
        if room.type in ("chest", "rune", "merchant"):
            b[room.center_tile()] = room.type
    for t in floor.barrels:
        b[tuple(t)] = "barrel"
    return b


def collisions(floor, plan):
    """(beinir árekstrar [tile undir hlut], nágrannar [Chebyshev 1]) við blockers og
    milli hluta nýja efnisins."""
    objs = objects_of(floor, plan)
    blk = blockers(floor)
    hard, near = [], []
    for name, _, tiles in objs:
        for t in tiles:
            if t in blk:
                hard.append((name, blk[t], t))
            if floor.tiles[t[1]][t[0]] == 0:
                hard.append((name, "wall", t))
        for t in tiles:
            for dx in (-1, 0, 1):
                for dy in (-1, 0, 1):
                    q = (t[0] + dx, t[1] + dy)
                    if (dx or dy) and blk.get(q) == "door" and name != "gluggagaegir":
                        near.append((name, "door", q))
    for i in range(len(objs)):
        for j in range(i + 1, len(objs)):
            a, b = objs[i], objs[j]
            if a[0] == "crater" and b[0] == "crater":
                continue
            ta, tb = set(a[2]), set(b[2])
            if ta & tb:
                hard.append((a[0], b[0], sorted(ta & tb)[0]))
            elif any(max(abs(x[0] - y[0]), abs(x[1] - y[1])) <= 1 for x in ta for y in tb):
                near.append((a[0], b[0], None))
    return hard, near


def room_load(floor, plan):
    """{herbergi: [atriði]} fyrir bardagaherbergi: atburður, fundur, bragur, húð, Gluggagægir."""
    load = defaultdict(list)
    if plan["event"]:
        load[plan["event"]["room"]].append("event")
    if plan["encounter"]:
        load[plan["encounter"]["room"]].append("encounter")
    if plan["mood"]:
        load[plan["mood"]["room"]].append("mood")
    if plan["boli"]:
        load[plan["boli"]["room"]].append("boli")
    if plan["glugg"]:
        r = floor.room_at(((plan["glugg"][0] + 0.5) * TILE, (plan["glugg"][1] + 0.5) * TILE))
        if r is not None:
            load[r.index].append("glugg")
    return load


def extras_on_floor(plan):
    """Aukaatriði hæðarinnar (fjöldi): atburður, fundur, haugur, Gluggagægir, bragur,
    húð, Galdraveður (Útburður í pool er ekki talinn: hann er í bylgjunum)."""
    names = []
    if plan["event"]:
        names.append("event")
    if plan["encounter"]:
        names.append("encounter")
    if plan["haug"]:
        names.append("haug")
    if plan["glugg"]:
        names.append("glugg")
    if plan["mood"]:
        names.append("mood")
    if plan["boli"]:
        names.append("boli")
    if plan["galdravedur"]:
        names.append("galdravedur")
    return names


# ══ Hagkerfi ═════════════════════════════════════════
def mean_range(r):
    return (r[0] + r[1]) / 2.0


def wave_census(trials=4000, seed=12345):
    """Monte Carlo yfir raunverulegu plan_waves: óvinir og silfur per hæð (4 bardagar
    + Elite-herbergi), með og án Útburðar í pool 1. hæðar."""
    res = {}
    for label, drop_utb in (("pool", False), ("pool_no_utburdur", True)):
        rng = random.Random(seed)
        per = {}
        for n in FLOORS:
            pool = dict(C.WAVES["pools"][n])
            if drop_utb:
                pool.pop("utburdur", None)
            caps = C.WAVES["caps"]
            tot_enemies = tot_silver = tot_utb = 0.0
            utb_fights = Counter()
            for _ in range(trials):
                for b in C.WAVES["budgets"][n]:
                    waves = spawner.plan_waves(b, pool, caps, rng)
                    flat = [e for w in waves for e in w]
                    tot_enemies += len(flat)
                    tot_silver += sum(mean_range(C.ENEMIES[e]["silver"]) for e in flat)
                    u = flat.count("utburdur")
                    tot_utb += u
                    utb_fights[u] += 1
                eb = C.WAVES["elite_budget"][n]
                flat = [e for w in spawner.plan_waves(eb, pool, caps, rng) for e in w]
                tot_enemies += len(flat) + 1
                eid = C.ELITE["names"][n][0]
                tot_silver += sum(mean_range(C.ENEMIES[e]["silver"]) for e in flat)
                tot_silver += mean_range(C.ENEMIES[eid]["silver"]) + C.ELITE["silver"]
                tot_utb += flat.count("utburdur")
            per[n] = {"enemies": round(tot_enemies / trials, 2),
                      "enemy_silver": round(tot_silver / trials, 2),
                      "utburdur_per_floor": round(tot_utb / trials, 3),
                      "combat_fights_with_utburdur": {k: round(v / (trials * 4), 3)
                                                       for k, v in sorted(utb_fights.items())}}
        res[label] = per
    return res


def baseline_silver(waves):
    """Silfur per hæð án nýs efnis (vænt gildi): óvinir + Elite + kista + verðlaun
    hreinsaðra herbergja (30% × 1/3 silfur = budget) + Boss; sigur-bónus sér."""
    out = {}
    for n in FLOORS:
        enemy = waves["pool"][n]["enemy_silver"]
        chest = mean_range(C.CHEST["silver"])
        budgets = list(C.WAVES["budgets"][n]) + [C.WAVES["elite_budget"][n]]
        reward = sum(C.WAVES["reward_chance"] / 3.0 * b for b in budgets)
        boss = C.SILVER["boss"][n - 1]
        out[n] = {"enemies+elite": round(enemy, 1), "chest": chest, "room_rewards": round(reward, 1),
                  "boss": boss, "total": round(enemy + chest + reward + boss, 1)}
    return out


# Silfur-EV hvers kosts (án margfaldara). "net" = silfur inn − silfur út.
def option_values():
    E, P = C.EVENTS, C.EVENTS_P21
    hb = mean_range(C.ENEMIES["haugbui"]["silver"])
    draug = mean_range(C.ENEMIES["draugur"]["silver"])
    send = mean_range(C.ENEMIES["sending"]["silver"])
    dig = E["haugaeldur"]["dig"]
    fol = E["draugaljos"]["follow"]
    v = {
        "alfasteinn": {
            "offer": {"silver": -E["alfasteinn"]["offer"]["cost_silver"],
                      "oil": E["alfasteinn"]["offer"]["oil"] / 3.0,
                      "hp": E["alfasteinn"]["offer"]["heal"] / 3.0,
                      "note": "1/3 líf +2, 1/3 lýsi +40, 1/3 +15% damage út hæðina"},
            "knock": {"silver": E["alfasteinn"]["knock"]["count"] * draug,
                      "oil": -E["alfasteinn"]["knock"]["lose_oil"], "hp": 0.0,
                      "note": "2 Draugar (silfur þeirra)"},
            "leave": {"silver": 0.0, "oil": 0.0, "hp": 0.0},
        },
        "haugaeldur": {
            "dig": {"silver": mean_range(dig["silver"]) + dig["wake_chance"] * hb,
                    "oil": 0.0, "hp": 0.0,
                    "note": "30–45 + 50% Haugbúi (20–30 silfur, Rauðskinnublað)"},
            "douse": {"silver": E["haugaeldur"]["douse"]["silver"],
                      "oil": -E["haugaeldur"]["douse"]["cost_oil"], "hp": 0.0},
            "leave": {"silver": 0.0, "oil": 0.0, "hp": 0.0},
        },
        "krummi": {
            "feed": {"silver": mean_range(E["krummi"]["feed"]["reward"])
                     - E["krummi"]["feed"]["cost_silver"], "oil": 0.0, "hp": 0.0,
                     "note": "−10 strax, 20–30 við næstu hreinsun (× silfurmargfaldari)"},
            "shoo": {"silver": 0.0, "oil": 0.0, "hp": 0.0},
        },
        "dvergasteinn": {
            "sharpen": {"silver": -E["dvergasteinn"]["sharpen"]["cost_silver"], "oil": 0.0,
                        "hp": 0.0, "note": "+25% damage út hæðina"},
            "oil": {"silver": -E["dvergasteinn"]["oil"]["cost_silver"],
                    "oil": E["dvergasteinn"]["oil"]["oil"], "hp": 0.0},
            "leave": {"silver": 0.0, "oil": 0.0, "hp": 0.0},
        },
        "draugaljos": {
            "follow": {"silver": fol["stash_chance"] * fol["silver"]
                       + (1 - fol["stash_chance"]) * fol["count"] * send,
                       "oil": fol["stash_chance"] * fol["oil"], "hp": 0.0,
                       "note": "50% lýsi 30 + silfur 15, 50% 3 Sendingar"},
            "flare": {"silver": 0.0, "oil": 0.0, "hp": 0.0, "note": "kostar ekkert"},
            "leave": {"silver": 0.0, "oil": 0.0, "hp": 0.0},
        },
        "fylgja": {
            "hand": {"silver": 0.0, "oil": 0.0, "hp": 0.0, "note": "aðeins útlit/bendir"},
            "bite": {"silver": -P["fylgja"]["bite"]["cost_silver"], "oil": 0.0, "hp": 0.0},
            "leave": {"silver": 0.0, "oil": 0.0, "hp": 0.0},
        },
        "oskasteinn": {
            "light": {"silver": 0.0, "oil": P["oskasteinn"]["light"]["oil"], "hp": 0.0},
            "life": {"silver": 0.0, "oil": 0.0, "hp": P["oskasteinn"]["life"]["heal"]},
            "wealth": {"silver": P["oskasteinn"]["wealth"]["silver"], "oil": 0.0, "hp": 0.0},
        },
    }
    return v


TYPICAL = {"alfasteinn": "offer", "haugaeldur": "dig", "krummi": "feed",
           "dvergasteinn": "sharpen", "draugaljos": "follow", "fylgja": "hand",
           "oskasteinn": None}       # None = meðaltal kostanna þriggja


def policy_value(values, eid, policy, key="silver"):
    opts = values[eid]
    if policy == "best":
        return max(o[key] for o in opts.values())
    if policy == "worst":
        return min(o[key] for o in opts.values())
    choice = TYPICAL[eid]
    if choice is None:
        return sum(o[key] for o in opts.values()) / len(opts)
    return opts[choice][key]


def stave_sim(pages_by_floor, seed, prefer=None):
    """Hæðin þar sem Kaupaloki fæst (None ef ekki), með raunverulegu staves.offer og
    raðnúmeri blaðs í runinu (eins og StavesAddon.counter). prefer="kaupaloki": velur
    hann ef hann er í boði; annars fyrsta stafinn í boði."""
    owned = []
    serial = 0
    for n in FLOORS:
        for _ in range(pages_by_floor.get(n, 0)):
            off = st.offer(owned, seed, n, serial)
            serial += 1
            if not off:
                continue
            pick = prefer if prefer in off else off[0]
            owned.append(pick)
            if pick == "kaupaloki":
                return n, owned
    return None, owned


# ══ Keyrsla ══════════════════════════════════════════
def census(n_seeds, start=1):
    rows = []
    freq = {n: Counter() for n in FLOORS}
    extras_dist = {n: Counter() for n in FLOORS}
    run_extras = Counter()
    room_stack = Counter()
    room_stack_examples = defaultdict(list)
    hard_all, near_all = Counter(), Counter()
    hard_examples = []
    empty_floor = Counter()
    for seed in range(start, start + n_seeds):
        run_total = 0
        for n in FLOORS:
            floor, plan = plan_floor(seed, n)
            rows.append(plan)
            f = freq[n]
            f["floors"] += 1
            if plan["event"]:
                f["event:" + plan["event"]["id"]] += 1
            else:
                f["event:NONE(no_spot)"] += 1
            if plan["encounter_planned"]:
                f["encounter_planned:" + plan["encounter_planned"]] += 1
            if plan["encounter"]:
                f["encounter:" + plan["encounter"]["id"]] += 1
            if plan["haug"]:
                f["haug"] += 1
            if plan["glugg"]:
                f["gluggagaegir"] += 1
            if plan["mood"]:
                f["mood:" + plan["mood"]["id"]] += 1
                if plan["mood"].get("craters") is not None:
                    f["craters_sum"] += len(plan["mood"]["craters"])
            if plan["boli"]:
                f["boli_hide"] += 1
            if plan.get("boli_no_spot"):
                f["boli_roll_but_no_spot"] += 1
            if plan["galdravedur"]:
                f["galdravedur_armed"] += 1
            ex = extras_on_floor(plan)
            extras_dist[n][len(ex)] += 1
            if not ex:
                empty_floor[n] += 1
            run_total += len(ex)
            load = room_load(floor, plan)
            for idx, items in load.items():
                k = "+".join(sorted(items))
                room_stack[(len(items), k)] += 1
                if len(items) >= 2 and len(room_stack_examples[k]) < 3:
                    room_stack_examples[k].append((seed, n, idx))
            hard, near = collisions(floor, plan)
            for h in hard:
                hard_all[(h[0].split(":")[0], h[1].split(":")[0])] += 1
                if len(hard_examples) < 20:
                    hard_examples.append({"seed": seed, "floor": n, "a": h[0], "b": h[1],
                                          "tile": h[2]})
            for h in near:
                near_all[(h[0].split(":")[0], h[1].split(":")[0])] += 1
        run_extras[run_total] += 1
    return {
        "rows": rows, "freq": {n: dict(c) for n, c in freq.items()},
        "extras_dist": {n: dict(sorted(c.items())) for n, c in extras_dist.items()},
        "empty_floor": dict(empty_floor), "run_extras": dict(sorted(run_extras.items())),
        "room_stack": {f"{k[0]}|{k[1]}": v for k, v in sorted(room_stack.items())},
        "room_stack_examples": dict(room_stack_examples),
        "hard_collisions": {f"{a}|{b}": v for (a, b), v in hard_all.items()},
        "hard_examples": hard_examples,
        "near": {f"{a}|{b}": v for (a, b), v in near_all.items()},
    }


def economy(res, n_seeds):
    values = option_values()
    waves = wave_census()
    base = baseline_silver(waves)
    rows = res["rows"]
    N = n_seeds
    # Atburðir: tíðni per hæð
    out = {"option_values": values, "waves": waves, "baseline_silver_per_floor": base}
    hb_silver = mean_range(C.ENEMIES["haugbui"]["silver"])
    boli_silver = mean_range(C.ENEMIES["thorgeirsboli"]["silver"])
    glugg_silver = mean_range(C.ENEMIES["gluggagaegir"]["silver"])
    send_silver = mean_range(C.ENEMIES["sending"]["silver"])
    kp = C.STAVES["kaupaloki"]["mul"]
    per_policy = {}
    for policy in ("best", "typical", "worst"):
        per_floor = {}
        kaup_floor = Counter()
        for n in FLOORS:
            s = oil = hp = 0.0
            items = Counter()
            for r in rows:
                if r["floor"] != n:
                    continue
                if r["event"]:
                    eid = r["event"]["id"]
                    s += policy_value(values, eid, policy)
                    oil += policy_value(values, eid, policy, "oil") if policy != "worst" else \
                        min(o["oil"] for o in values[eid].values())
                    hp += policy_value(values, eid, policy, "hp")
                if r["encounter"]:
                    eid = r["encounter"]["id"]
                    s += policy_value(values, eid, policy)
                    oil += policy_value(values, eid, policy, "oil")
                    hp += policy_value(values, eid, policy, "hp")
                if r["haug"] and policy != "worst":     # worst: opnar ekki kistuna? nei: berst ekki
                    s += hb_silver
                if r["boli"] and policy != "worst":
                    s += boli_silver
                    hp += C.ENEMIES["thorgeirsboli"]["heart_hp"]
                if r["glugg"]:
                    s += glugg_silver
                if r["galdravedur"]:
                    s += C.GALDRAVEDUR["count"] * send_silver
            per_floor[n] = {"silver": round(s / N, 2), "oil": round(oil / N, 2),
                            "hp": round(hp / N, 2)}
        # Kaupaloki: blöð per hæð (Elite + Haugbúar + boli) eftir seed
        kaup_gain = 0.0
        for seed in sorted({r["seed"] for r in rows}):
            pages = {}
            for n in FLOORS:
                r = next(x for x in rows if x["seed"] == seed and x["floor"] == n)
                p = 1
                if r["haug"] and policy != "worst":
                    p += 1
                if r["event"] and r["event"]["id"] == "haugaeldur" and policy != "worst":
                    p += C.EVENTS["haugaeldur"]["dig"]["wake_chance"]   # vænt
                if r["boli"] and policy != "worst":
                    p += 1
                pages[n] = int(round(p))
            got, _ = stave_sim(pages, seed, "kaupaloki" if policy == "best" else None)
            kaup_floor[got] += 1
            if got is not None:
                # silfur eftir að stafurinn fæst: Boss hæðarinnar og allar hæðir á eftir
                after = base[got]["boss"] + sum(base[m]["total"] for m in FLOORS if m > got)
                kaup_gain += (kp - 1.0) * after
        per_policy[policy] = {"per_floor": per_floor,
                              "kaupaloki_got_on_floor": {str(k): v for k, v in kaup_floor.items()},
                              "kaupaloki_extra_silver_per_victory_run": round(kaup_gain / N, 1)}
    out["new_content"] = per_policy
    vic_base = sum(base[n]["total"] for n in FLOORS) + C.SILVER["victory_bonus"]
    death2 = base[1]["total"] + base[2]["total"] * 0.5
    out["baseline_run"] = {"victory": round(vic_base, 1),
                           "death_mid_floor2": round(death2, 1)}
    summary = {}
    for policy, d in per_policy.items():
        pf = d["per_floor"]
        new_vic = sum(pf[n]["silver"] for n in FLOORS) + d["kaupaloki_extra_silver_per_victory_run"]
        new_d2 = pf[1]["silver"] + 0.5 * pf[2]["silver"]
        summary[policy] = {
            "victory_total": round(vic_base + new_vic, 1),
            "victory_delta_pct": round(100 * new_vic / vic_base, 1),
            "runs_to_2460_victory": round(2460 / (vic_base + new_vic), 2),
            "death2_total": round(death2 + new_d2, 1),
            "runs_to_2460_death2": round(2460 / (death2 + new_d2), 2),
            "floor1_oil": pf[1]["oil"], "floor1_hp": pf[1]["hp"],
        }
    summary["baseline"] = {"runs_to_2460_victory": round(2460 / vic_base, 2),
                           "runs_to_2460_death2": round(2460 / death2, 2)}
    out["summary"] = summary
    return out


def verify(k, start=1):
    """K seeds × 3 hæðir í raunverulegum RunState: ber saman við plan_floor."""
    import pygame  # noqa: F401
    from solhvorf.game import Game
    from solhvorf.states.run import RunState
    game = Game(headless=True)
    mism = []
    for seed in range(start, start + k):
        for n in FLOORS:
            game.stack.switch(RunState(game), seed=seed, weapon="atgeir", biome_index=n)
            run = game.stack.top
            _, plan = plan_floor(seed, n, run.floor)
            a = run.addons
            evs, hn, md, bl, gw = (a.get("events"), a.get("haunts"), a.get("moods"),
                                   a.get("boli"), a.get("galdravedur"))
            real = {
                "event": None if evs.prop is None else (evs.event_id, run.floor.tile_at(evs.prop.pos)),
                "encounter": None if evs.encounter is None else
                (evs.encounter.event_id, run.floor.tile_at(evs.encounter.pos)),
                "haug": None if hn.haug is None else (hn.haug["home"].x, hn.haug["home"].y),
                "glugg": None if hn.gluggagaegir is None else run.floor.tile_at(hn.gluggagaegir.pos),
                "mood": None if md.mood_id is None else (md.mood_id, md.room.index),
                "boli": None if bl.plan is None else [tuple(t) for t in bl.plan["tiles"]],
                "galdravedur": bool(gw.armed),
            }
            mine = {
                "event": None if plan["event"] is None else (plan["event"]["id"], tuple(plan["event"]["tile"])),
                "encounter": None if plan["encounter"] is None else
                (plan["encounter"]["id"], tuple(plan["encounter"]["tile"])),
                "haug": None if plan["haug"] is None else tuple(plan["haug"]["home"]),
                "glugg": None if plan["glugg"] is None else tuple(plan["glugg"]),
                "mood": None if plan["mood"] is None else (plan["mood"]["id"], plan["mood"]["room"]),
                "boli": None if plan["boli"] is None else [tuple(t) for t in plan["boli"]["tiles"]],
                "galdravedur": plan["galdravedur"],
            }
            for key in real:
                if real[key] != mine[key]:
                    mism.append({"seed": seed, "floor": n, "key": key, "real": str(real[key]),
                                 "pure": str(mine[key])})
            print(f"verify seed {seed} floor {n}: {'OK' if not mism or mism[-1]['seed'] != seed else 'DIFF'}",
                  flush=True)
    return {"checked": k * 3, "mismatches": mism}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--seeds", type=int, default=500)
    ap.add_argument("--start", type=int, default=1)
    ap.add_argument("--verify", type=int, default=0)
    ap.add_argument("--out", default=os.path.join(ROOT, "build", "balance", "census.json"))
    args = ap.parse_args()
    res = census(args.seeds, args.start)
    eco = economy(res, args.seeds)
    out = {k: v for k, v in res.items() if k != "rows"}
    out["n_seeds"] = args.seeds
    out["economy"] = eco
    if args.verify:
        out["verify"] = verify(args.verify, args.start)
    with open(args.out, "w", encoding="utf-8") as fh:
        json.dump(out, fh, ensure_ascii=False, indent=1, default=str)
    print(json.dumps({k: out[k] for k in ("freq", "extras_dist", "empty_floor", "run_extras",
                                           "room_stack", "hard_collisions", "near")},
                     ensure_ascii=False, indent=1, default=str))
    print(json.dumps(eco["summary"], ensure_ascii=False, indent=1))
    print(json.dumps(eco["baseline_silver_per_floor"], ensure_ascii=False))
    print(json.dumps({p: d["per_floor"] for p, d in eco["new_content"].items()}, ensure_ascii=False))
    print(json.dumps({p: (d["kaupaloki_got_on_floor"], d["kaupaloki_extra_silver_per_victory_run"])
                      for p, d in eco["new_content"].items()}, ensure_ascii=False))
    print(json.dumps(eco["waves"], ensure_ascii=False))
    if args.verify:
        print("verify mismatches:", len(out["verify"]["mismatches"]), out["verify"]["mismatches"][:10])
    return 0


if __name__ == "__main__":
    sys.exit(main())
