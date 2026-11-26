"""Uttekt e: daudi -> naesta run (skref og takkar) og ovart val med Bili / LMB."""
import os
import sys

os.environ["SDL_VIDEODRIVER"] = "dummy"
os.environ["SDL_AUDIODRIVER"] = "dummy"
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
sys.path.insert(0, ROOT)

import pygame  # noqa: E402

from solhvorf.config import FIXED_DT  # noqa: E402
from solhvorf.game import Game  # noqa: E402
from solhvorf.states.game_over import GameOverState  # noqa: E402
from solhvorf.states.hub import HubState  # noqa: E402
from solhvorf.states.run import RunState  # noqa: E402
from solhvorf.states.rune_choice import RuneChoiceState  # noqa: E402

lines = []


def p(*a):
    s = " ".join(str(x) for x in a)
    lines.append(s)
    print(s)


def kev(t, name):
    return pygame.event.Event(t, key=pygame.key.key_code(name), mod=0, unicode="", scancode=0)


def step(game, evs=()):
    game.step_frame(FIXED_DT, list(evs))


# ── A: daudi -> naesta run, eins hratt og haegt er ──
game = Game(headless=True, audio=False)
game.stack.switch(RunState(game), seed=20261221, biome_index=1)
run = game.stack.top
for _ in range(30):
    step(game)
run.player.take_damage(99, "draugur")
n = 0
while not isinstance(game.stack.top, GameOverState) and n < 600:
    step(game)
    n += 1
p(f"A1 daudi -> GameOverState: {n} skref = {n * FIXED_DT:.2f} s")
go = game.stack.top
p("A2 hnappar virkir strax?  reveal buttons vid opnun:", go.reveal_of("buttons", 0),
  "| sjast fyrst eftir (ms):", go.REVEAL["buttons"][0])
step(game, [kev(pygame.KEYDOWN, "return")])
step(game, [kev(pygame.KEYUP, "return")])
p("A3 Enter i fyrsta ramma Game over ->", type(game.stack.top).__name__)
hub = game.stack.top
assert isinstance(hub, HubState)
m = 0
step(game, [kev(pygame.KEYDOWN, "w")])
while hub.prompt_text() != "[E] Út í nóttina" and m < 600:
    step(game)
    m += 1
step(game, [kev(pygame.KEYUP, "w"), kev(pygame.KEYDOWN, "e")])
k = 0
while not isinstance(game.stack.top, RunState) and k < 60:
    step(game)
    k += 1
p(f"A4 badstofa: W haldid i {m} skref = {m * FIXED_DT:.2f} s thar til [E] Ut i nottina; E -> "
  f"{type(game.stack.top).__name__} eftir {k} skref")
total = n + 2 + m + 1 + k
p(f"A5 daudi -> nytt run (lagmark): {total} skref = {total * FIXED_DT:.2f} s; takkar: Enter, W (haldid), E")
wait = go.REVEAL["buttons"][0] + go.REVEAL["buttons"][1] + go.REVEAL["buttons"][2]
p(f"A6 ef leikmadur bidur eftir ad hnapparnir sjaist ({wait} ms): "
  f"{(n + m + k) * FIXED_DT + wait / 1000:.2f} s")
game.close()

# ── B: Bil (Dash) i fyrsta ramma Game over ──
game = Game(headless=True, audio=False)
game.stack.switch(RunState(game), seed=20261221, biome_index=1)
run = game.stack.top
for _ in range(30):
    step(game)
run.player.take_damage(99, "draugur")
i = 0
seen_frames = 0
while i < 600:
    # leikmadur hamrar a Bil (Dash) 6 sinnum a sekundu
    evs = [kev(pygame.KEYDOWN, "space")] if i % 10 == 0 else ([kev(pygame.KEYUP, "space")] if i % 10 == 5 else [])
    step(game, evs)
    i += 1
    if isinstance(game.stack.top, GameOverState):
        seen_frames += 1
    if isinstance(game.stack.top, HubState):
        break
p(f"B  hamrad a Bil vid dauda: Game over sast i {seen_frames} ramma "
  f"({seen_frames * FIXED_DT * 1000:.0f} ms) adur en badstofan opnadist; titill birtist fyrst vid 1100 ms")
game.close()

# ── C: runaval eftir Boss og Bil / LMB ──
game = Game(headless=True, audio=False)
game.stack.switch(RunState(game), seed=20261221, biome_index=1)
run = game.stack.top
for _ in range(10):
    step(game)
before = list(run.ctx.runes)
run.open_rune_choice(3, source="boss", can_skip=False)
assert isinstance(game.stack.top, RuneChoiceState)
step(game, [kev(pygame.KEYDOWN, "space")])
p("C1 Bil i fyrsta ramma runavals (ekki haegt ad sleppa): efst =", type(game.stack.top).__name__,
  "| runir:", before, "->", list(run.ctx.runes))
step(game, [kev(pygame.KEYUP, "space")])
run.open_rune_choice(3, source="boss", can_skip=False)
top = game.stack.top
pos = (640, 360)   # midja skjas: thar sem musin er medan midad er i bardaga
step(game, [pygame.event.Event(pygame.MOUSEMOTION, pos=pos, rel=(0, 0), buttons=(0, 0, 0)),
            pygame.event.Event(pygame.MOUSEBUTTONDOWN, pos=pos, button=1)])
p("C2 LMB a midjum skja i fyrsta ramma runavals: efst =", type(game.stack.top).__name__,
  "| runir:", list(run.ctx.runes), "| spjald 2 nær yfir x 490-790, y 180-560")
game.close()
os.makedirs(os.path.join(ROOT, "build", "v3", "e"), exist_ok=True)
with open(os.path.join(ROOT, "build", "v3", "e", "death_loop.txt"), "w", encoding="utf-8") as fh:
    fh.write("\n".join(lines) + "\n")
