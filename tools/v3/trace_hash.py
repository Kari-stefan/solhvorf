"""Uttekt f (einnota): er --smoke endurtakanlegt MILLI ferla (olikt PYTHONHASHSEED)?
Prentar sha1 af atburdarasinni (nofn atburda + valin gildi) og lokastodu."""
import hashlib, os, sys
os.environ["SDL_VIDEODRIVER"] = "dummy"
os.environ["SDL_AUDIODRIVER"] = "dummy"
sys.path.insert(0, os.getcwd())
from solhvorf.game import Game  # noqa
from solhvorf.states.run import RunState  # noqa
steps = int(sys.argv[1]) if len(sys.argv) > 1 else 3000
game = Game(headless=True)
h = hashlib.sha1()
n = [0]
emit = game.events.emit


def rec(event, **data):
    n[0] += 1
    parts = [event]
    for k in sorted(data):
        v = data[k]
        if isinstance(v, (int, str, bool)) or v is None:
            parts.append("%s=%s" % (k, v))
        elif isinstance(v, float):
            parts.append("%s=%.4f" % (k, v))
        elif hasattr(v, "x") and hasattr(v, "y"):
            parts.append("%s=%.3f,%.3f" % (k, v.x, v.y))
    h.update("|".join(parts).encode())
    return emit(event, **data)


game.events.emit = rec
code = game.run(smoke_steps=steps)
run = next((s for s in reversed(game.stack.states) if isinstance(s, RunState)), None)
fin = "-" if run is None else "%d %d %d %.3f %.3f" % (run.ctx.kills, run.ctx.seals, run.ctx.biome_index,
                                                      run.player.pos.x, run.player.pos.y)
print("hashseed=%s steps=%d events=%d sha1=%s final=%s exit=%s" % (
    os.environ.get("PYTHONHASHSEED"), steps, n[0], h.hexdigest()[:16], fin, code))
