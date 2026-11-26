"""Senur P06 (áhrifakerfi): ræmur sem sýna högg, crit, dauða, Dash, Blossa, eldstæði
sem kviknar og kistu sem opnast.

Ræmurnar nota prófunarherbergið (Sunna í miðjum skjá, TEST_CENTER) nema ignite_strip og
loot_strip, sem nota 1. hæð; þar stendur Sunna svo hluturinn er á föstum stað á skjánum
(myndavélin miðjar Sunnu).
"""

from pygame.math import Vector2

from ..config import VIEW
from . import SCENES, scene
from .base import (TEST_CENTER, add_enemy, aim, braziers_in, hurt, new_run, open_tile_center,
                   place, press_mouse, protect, put_player, room_of, step, tap, veteran)

CX, CY = TEST_CENTER
HIT_TARGET_DX = 30
TOUGH_HP = 999                  # draugurinn lifir höggin af (aðeins í senunni)


def _frame_on(name, run, world_pos, w, h):
    """Rammi ræmunnar miðjaður á world_pos á skjánum. Myndavélin stoppar við jaðar
    hæðarinnar, svo staðurinn er reiknaður hér (fast seed: alltaf sami rammi)."""
    ox, oy = run.camera.offset()
    x = int(round(world_pos[0] - ox - w / 2))
    y = int(round(world_pos[1] - oy - h / 2))
    x = max(0, min(VIEW[0] - w, x))
    y = max(0, min(VIEW[1] - h, y))
    SCENES[name].strip["rect"] = (x, y, w, h)


def _test_run(game, weapon="atgeir"):
    veteran(game)
    run = new_run(game, weapon=weapon, test_room=True)
    protect(run, oil=100)
    return run


def _hit_setup(game, crit=False):
    run = _test_run(game)
    p = Vector2(run.player.pos)
    target = p + Vector2(HIT_TARGET_DX, 0)
    dr = add_enemy(run, "draugur", target)
    dr.hp = TOUGH_HP
    step(game, 4)
    place(dr, target)
    dr.fsm.set_state(dr.chase_state)
    if crit:
        run.player.weapon.crit = lambda: True      # senan: þetta högg er crit
    aim(game, run, dr.pos)
    press_mouse(game, 1, game.input.mouse_pos)
    return run


@scene("hit_strip", steps=1,
       strip=dict(frames=8, every=2, rect=(CX - 16, CY - 32, 80, 56)))
def hit_strip(game):
    """Atgeirssveifla sem hittir Draug: 8 rammar með 2 skrefa bili frá högginu."""
    _hit_setup(game)


@scene("crit_strip", steps=1,
       strip=dict(frames=8, every=2, rect=(CX - 16, CY - 32, 80, 56)))
def crit_strip(game):
    """Sama og hit_strip en höggið er crit."""
    _hit_setup(game, crit=True)


@scene("kill_strip", steps=1,
       strip=dict(frames=8, every=4, rect=(CX - 4, CY - 40, 100, 60)))
def kill_strip(game):
    """Draugur (vinstri) og Útilegumaður (hægri) deyja hlið við hlið."""
    run = _test_run(game)
    p = Vector2(run.player.pos)
    dr = add_enemy(run, "draugur", p + Vector2(28, -6))
    ut = add_enemy(run, "utilegumadur", p + Vector2(62, -6))
    step(game, 2)
    place(dr, p + Vector2(28, -6))
    place(ut, p + Vector2(62, -6))
    hurt(dr, run, dr.hp)
    hurt(ut, run, ut.hp)


@scene("dash_fx_strip", steps=1,
       strip=dict(frames=12, every=1, rect=(CX - 24, CY - 18, 116, 32)))
def dash_fx_strip(game):
    """Dash til hægri frá byrjun til enda (og fyrstu skrefin á eftir)."""
    from .base import key_down
    run = _test_run(game)
    key_down(game, "d")
    step(game, 10)
    run.player.dash_cooldown_ms = 0.0
    tap(game, "space", after=1)


@scene("flare_fx_strip", steps=1,
       strip=dict(frames=8, every=3, rect=(CX - 90, CY - 92, 180, 180), scale=2))
def flare_fx_strip(game):
    """Blossi: 8 rammar með 3 skrefa bili; tveir draugar vankast."""
    run = _test_run(game)
    p = Vector2(run.player.pos)
    for off in ((-40, -20), (38, -26)):
        add_enemy(run, "draugur", p + Vector2(off), state="chase")
    step(game, 4)
    tap(game, "q", after=1)


@scene("ignite_strip", steps=1,
       strip=dict(frames=8, every=3, rect=(CX - 40, CY - 60, 80, 70)))
def ignite_strip(game):
    """Eldstæði í upphafsherberginu kveikt (Sunna stendur fyrir neðan það)."""
    veteran(game)
    run = new_run(game)
    protect(run, oil=100)
    room = run.floor.start_room
    braz = braziers_in(run, room) or list(run.braziers)
    b = min(braz, key=lambda b: (b.pos.y, b.pos.x))
    put_player(run, open_tile_center(run, b.pos + Vector2(0, 22)))
    step(game, 6)
    _frame_on("ignite_strip", run, b.pos + Vector2(0, -6), 80, 64)
    b.ignite()


@scene("loot_strip", steps=1,
       strip=dict(frames=8, every=4, rect=(CX - 50, CY - 56, 100, 80)))
def loot_strip(game):
    """Kista opnuð (lok, ljósgeisli, mynt) og lýsisdropi tekinn."""
    from ..entities.props import Chest
    veteran(game)
    run = new_run(game)
    protect(run, oil=60)
    room = room_of(run, "chest")
    chest = next(p for p in run.props if isinstance(p, Chest)
                 and run.floor.room_at(p.pos) is room)
    put_player(run, open_tile_center(run, chest.pos + Vector2(0, 18), room))
    step(game, 6)
    _frame_on("loot_strip", run, chest.pos + Vector2(0, 2), 100, 76)
    run.spawn_pickup("oil", run.player.pos + Vector2(-14, 4), 5)
    chest.interact(run.player)
