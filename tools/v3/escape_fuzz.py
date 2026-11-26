"""Uttekt f (einnota): fer einhver vera ut ur laestu bardagaherbergi / Boss ut ur sal sinum?

Alvoru haedir. Hver vera ur pool sinnar haedar ein i alvoru bardagaherbergi (hurdir laestar),
Sunna osaeranleg og gengur i ferning med alvoru inntaki (d, s, a, w; 0.7 s hver att) i 20 s.
Bossar: i alvoru sal, 3. fasi thvingadur (hp haldid vid 20%), 60 s.
Athugad i hverju skrefi: veran i sama herbergi og bardaginn; ekki i vegg; innan korts.
Skrifar ekkert a disk.  Keyrsla: .venv/Scripts/python build/v3/f/escape_fuzz.py [seeds] [rooms_per_floor]
"""
import collections, os, sys
os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")
sys.path.insert(0, os.getcwd())
from pygame.math import Vector2  # noqa: E402
from solhvorf import config as C  # noqa: E402
from solhvorf.scenes import _new_game  # noqa: E402
from solhvorf.scenes.base import (add_enemy, begin_fight, boss_hall, hall_center, key_down, key_up,  # noqa: E402
                                  new_run, protect, put_player, step)

SEEDS = int(sys.argv[1]) if len(sys.argv) > 1 else 3
ROOMS = int(sys.argv[2]) if len(sys.argv) > 2 else 2
THROUGH_WALLS = {"sending", "skuggabaldur"}
res = collections.defaultdict(lambda: {"cases": 0, "left_room": 0, "never_back": 0, "in_wall": 0, "oob": 0,
                                       "examples": []})
KEYS = ("d", "s", "a", "w")
PER = 42            # skref per att (0.7 s)


def walk(game, i, held):
    k = KEYS[(i // PER) % 4]
    if held[0] != k:
        if held[0] is not None:
            key_up(game, held[0])
        key_down(game, k)
        held[0] = k


for biome in (1, 2, 3):
    pool = list(C.WAVES["pools"][biome])
    for seed in range(1, SEEDS + 1):
        for k in range(ROOMS):
            for eid in pool:
                game = _new_game()
                run = new_run(game, biome=biome, seed=seed)
                rooms = [r for r in run.floor.rooms if r.type == "combat"]
                room = rooms[k % len(rooms)]
                director = begin_fight(game, run, room)
                if not director.active:
                    game.close()
                    continue
                p = run.player
                e = add_enemy(run, eid, p.pos + Vector2(48, 16), room=room, director=director)
                fl = run.floor
                r = res[(biome, eid)]
                r["cases"] += 1
                left = None
                out_steps = 0
                wall = oob = False
                held = [None]
                for i in range(1200):
                    protect(run)
                    walk(game, i, held)
                    step(game, 1)
                    if not e.alive or getattr(e, "dead", False):
                        break
                    tx, ty = fl.tile_at(e.pos)
                    if not fl.in_bounds(tx, ty):
                        oob = True
                    elif fl.is_wall(tx, ty) and eid not in THROUGH_WALLS:
                        wall = True
                    if fl.room_at(e.pos) is not room:
                        out_steps += 1
                        if left is None:
                            left = i
                r["left_room"] += int(left is not None)
                r["never_back"] += int(left is not None and fl.room_at(e.pos) is not room)
                r["in_wall"] += int(wall)
                r["oob"] += int(oob)
                if left is not None and len(r["examples"]) < 3:
                    r["examples"].append("seed %d herbergi %d (%dx%d): ut i skrefi %d, uti i %d skref af 1200, i lok: %s" % (
                        seed, room.index, room.w, room.h, left, out_steps,
                        "inni" if fl.room_at(e.pos) is room else "ENN UTI"))
                game.close()

print("== Verur i laestu bardagaherbergi (20 s, Sunna gengur i ferning) ==")
for (biome, eid), r in sorted(res.items()):
    print("haed %d %-13s tilvik %2d | for ut ur herbergi %2d | enn uti i lok %2d | i vegg %d | utan korts %d" % (
        biome, eid, r["cases"], r["left_room"], r["never_back"], r["in_wall"], r["oob"]))
    for ex in r["examples"]:
        print("      ", ex)

print("== Bossar i sal (3. fasi, 60 s) ==")
for biome, bid in ((1, "natttroll"), (2, "jolakottur"), (3, "gryla")):
    for seed in range(1, min(SEEDS, 2) + 1):
        game = _new_game()
        # boss_hall notar fast seed senanna; seed breytist ekki her (adeins endurtekning)
        run, boss = boss_hall(game, biome=biome, weapon="atgeir", skip=True)
        put_player(run, hall_center(run))
        fl = run.floor
        hall = fl.boss_room
        out = wall = 0
        unseen_max = unseen = 0
        pats = collections.Counter()
        held = [None]
        for i in range(3600):
            protect(run)
            boss.hp = max(1, min(boss.hp, int(boss.max_hp * 0.2))) if i > 120 else boss.hp
            if i > 120:
                boss.hp = max(boss.hp, int(boss.max_hp * 0.2))
            walk(game, i, held)
            step(game, 1)
            if boss.dead:
                break
            tx, ty = fl.tile_at(boss.pos)
            if not hall.contains_tile(tx, ty):
                out += 1
            if fl.is_wall(tx, ty):
                wall += 1
            pats[str(getattr(boss, "pattern", None))] += 1
        print("%-10s fasi i lok %s | skref utan salar %d | skref i vegg %d | mynstur %s" % (
            bid, getattr(boss, "phase", "?"), out, wall, dict(pats)))
        game.close()
