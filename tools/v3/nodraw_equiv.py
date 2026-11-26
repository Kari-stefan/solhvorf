"""Uttekt f (einnota): gefur hermun AN teikningar somu atburdaras og med teikningu?
Endurgerir lykkjuna i Game.run(smoke_steps) i tveimur hattum og ber saman sha1 atburda."""
import hashlib, os, sys, time
os.environ["SDL_VIDEODRIVER"] = "dummy"
os.environ["SDL_AUDIODRIVER"] = "dummy"
sys.path.insert(0, os.getcwd())
import pygame  # noqa
from solhvorf.config import FIXED_DT, MAX_FRAME_DT, WORLD  # noqa
from solhvorf.game import GLOBAL_TOGGLES, SMOKE_SKIP_STEPS, Game  # noqa
from solhvorf.smoke import SmokeBot  # noqa
from solhvorf.states.hub import HubState  # noqa

N = int(sys.argv[1]) if len(sys.argv) > 1 else 6000


def logic_step(game, events):
    """Game._advance an teikningar, hljods og fx (sama rod: inntak, vixlar, handle_input, update)."""
    inp = game.input
    inp.begin_frame()
    for ev in events:
        inp.process_event(ev)
    for action, key in GLOBAL_TOGGLES:
        if inp.pressed(action):
            game.toggle_setting(key)
    game.stack.handle_input(inp)
    inp.update(FIXED_DT)
    game.stack.update(FIXED_DT)
    if len(game.stack) == 0:
        game.running = False


def trace(draw):
    game = Game(headless=True, audio=False)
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
    game.smoke = True
    game._track_smoke()
    game._smoke_boot()
    game.start_run()
    bot = SmokeBot(WORLD["fallback_seed"])
    t0 = time.perf_counter()
    for i in range(N):
        if not game.running or len(game.stack) == 0:
            game.running = True
            game.stack.clear()
            game.start_run()
        if (i + 1) % SMOKE_SKIP_STEPS == 0:
            game.smoke_tick()
        top = game.stack.top
        overlay = top is not None and (getattr(top, "is_overlay", False)
                                       or getattr(top, "panel", None) is not None)
        ev = bot.events(i, overlay=overlay)
        if draw:
            game.step_frame(FIXED_DT, ev)
        else:
            logic_step(game, ev)
    wall = time.perf_counter() - t0
    st = dict(game.smoke_stats)
    game.close()
    return h.hexdigest()[:16], n[0], wall, (st["runs"], st["deaths"], st["victories"], st["rooms_cleared"])


a = trace(True)
b = trace(False)
print("med teikningu:", a)
print("an teikningar:", b)
print("SAMA atburdaras" if a[0] == b[0] else "OLIK atburdaras", "| hradamunur x%.1f" % (a[2] / b[2]))
