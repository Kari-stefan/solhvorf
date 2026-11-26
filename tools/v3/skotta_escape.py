"""Uttekt f (einnota): kemst Skotta ut ur laestu bardagaherbergi med Blink?

Alvoru haed (2. haed), alvoru bardagaherbergi (hurdir laestar), ein Skotta 40 px fra
Sunnu sem stendur kyrr i midju herberginu (osaeranleg, lysid brennur ekki). Skref i 10 s.
Skrifar ekkert a disk; vistun i minni.  Keyrsla: .venv/Scripts/python build/v3/f/skotta_escape.py [seeds]
"""
import os, sys
os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")
sys.path.insert(0, os.getcwd())
from pygame.math import Vector2  # noqa: E402
from solhvorf.scenes import _new_game  # noqa: E402
from solhvorf.scenes.base import add_enemy, begin_fight, new_run, protect, step  # noqa: E402

N = int(sys.argv[1]) if len(sys.argv) > 1 else 12
total = escaped = asleep = 0
rows = []
for seed in range(1, N + 1):
    for biome in (2, 3):
        game = _new_game()
        run = new_run(game, biome=biome, seed=seed)
        rooms = [r for r in run.floor.rooms if r.type == "combat"]
        game.close()
        for k in range(len(rooms)):
            game = _new_game()
            run = new_run(game, biome=biome, seed=seed)
            room = [r for r in run.floor.rooms if r.type == "combat"][k]
            director = begin_fight(game, run, room)
            if not director.active:
                game.close()
                continue
            p = run.player
            sk = add_enemy(run, "skotta", p.pos + Vector2(40, 0), room=room, director=director)
            out_at = None
            for i in range(600):
                protect(run)
                step(game, 1)
                er = run.floor.room_at(sk.pos)
                if er is not room:
                    out_at = i
                    break
            total += 1
            if out_at is not None:
                escaped += 1
                # 20 s til vidbotar: kemur hun aftur?
                back = False
                for i in range(1200):
                    protect(run)
                    step(game, 1)
                    if run.floor.room_at(sk.pos) is room:
                        back = True
                        break
                er = run.floor.room_at(sk.pos)
                sleeping = er is not None and er is not room
                asleep += int(sleeping and not back)
                rows.append((seed, biome, room.index, (room.w, room.h), round(out_at / 60, 1),
                             "annad herbergi %s" % er.index if er is not None else "gangur",
                             "kom aftur" if back else "kom EKKI aftur a 20 s",
                             "director.active=%s" % director.active))
            game.close()
print("bardagaherbergi profud: %d; Skotta for ut ur laestu herbergi: %d (%.0f%%); "
      "thar af enn uti eftir 20 s i odru herbergi (sofandi): %d" % (
          total, escaped, 100.0 * escaped / max(1, total), asleep))
for r in rows[:40]:
    print("  seed %d haed %d herbergi %d staerd %s: ut eftir %s s -> %s; %s; %s" % r)
