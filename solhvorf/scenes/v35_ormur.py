"""Senur V35 (Lagarfljótsormurinn): salurinn í myrkri og ljósi, Vök og mynstrin.

Ormurinn er þvingaður á 2. hæð með `forced_boss={2: "ormur"}` (RunState.enter), annars
sama uppsetning og senur hinna Bossanna (scenes/base.py: veteran, F10-leiðin inn í
salinn, föst seed).
"""

import itertools

from pygame.math import Vector2

from ..config import TILE
from . import scene
from .base import SEED, force_pattern, protect, put_player, step, veteran

BOSS_ID = "ormur"
FLOOR = 2
STRIP_CYCLE = ("kryppur", "eitur", "spordur", "kryppur")


def ormur_hall(game, skip=True, weapon="atgeir"):
    """Run á 2. hæð með Orminn þvingaðan, Sunna inn í salinn (F10-leiðin) og bardaginn
    hafinn; skip=True sleppir innkomunni. Skilar (run, boss)."""
    from ..states.run import RunState
    veteran(game)
    run = RunState(game)
    game.stack.switch(run, seed=SEED, biome_index=FLOOR, weapon=weapon,
                      forced_boss={FLOOR: BOSS_ID})
    game.fx.clear()
    protect(run)
    run.ctx.bosses_defeated.append("natttroll")
    run._debug_boss()
    step(game, 2)
    boss = run.boss
    if skip:
        boss.skip_intro()
        step(game, 1)
    protect(run)
    return run, boss


def light_all(run):
    """Öll eldstæði salarins kveikt (þá er allur ísinn upplýstur fyrir Orminn)."""
    for b in run.hall_braziers():
        if not b.lit:
            b.ignite()


def to_phase(game, run, boss, phase):
    """HP á þröskuld fasans og stigið þar til fasaskiptin eru búin."""
    t2, t3 = boss.thresholds()
    boss.hp = t2 if phase == 2 else t3
    for _ in range(400):
        protect(run)
        step(game)
        if boss.phase >= phase and boss.fsm.state not in ("transition", "intro"):
            break


def ice_center(run):
    from ..entities.bosses.ormur import ice_rect
    x, y, w, h = ice_rect(run.floor)
    return Vector2((x + w / 2) * TILE, (y + h / 2) * TILE)


def _place(boss, pos):
    boss.pos = Vector2(pos)
    boss.prev_pos = Vector2(pos)


@scene("boss_ormur", steps=1)
def boss_ormur(game):
    """Ormurinn í myrkri: eldstæðin slökkt, hann í kafi utan lampans; aðeins rauðu
    hringir Kryppnanna sjást."""
    run, boss = ormur_hall(game)
    c = ice_center(run)
    put_player(run, c + Vector2(-5 * TILE, 3 * TILE))
    run.camera.lock(run.hall_rect_px())
    _place(boss, c + Vector2(3 * TILE, -2 * TILE))
    boss.fsm.set_state("idle")
    step(game, 1)
    force_pattern(boss, "kryppur")
    for _ in range(30):                 # miðri viðvörun (800 ms)
        protect(run)
        step(game)


@scene("boss_ormur_lit", steps=1)
def boss_ormur_lit(game):
    """Öll fjögur eldstæði logandi: skugginn undir ísnum sést og kryppurnar standa upp
    úr ísnum."""
    run, boss = ormur_hall(game)
    light_all(run)
    c = ice_center(run)
    put_player(run, c + Vector2(-5 * TILE, 3 * TILE))
    run.camera.lock(run.hall_rect_px())
    _place(boss, c + Vector2(4 * TILE, -2 * TILE))
    boss.fsm.set_state("idle")
    step(game, 1)
    force_pattern(boss, "kryppur")
    for _ in range(52):                 # kryppurnar risnar (800 + 150 ms)
        protect(run)
        step(game)
        if boss.fsm.state == "active":
            break
    step(game, 1)


@scene("boss_ormur_vok", steps=1)
def boss_ormur_vok(game):
    """3. fasi: Vök opin á ísnum, höfuðið upp úr henni við jaðarinn; öll eldstæði logandi."""
    run, boss = ormur_hall(game)
    light_all(run)
    to_phase(game, run, boss, 3)
    light_all(run)
    c = ice_center(run)
    put_player(run, c + Vector2(TILE, TILE))
    run.camera.lock(run.hall_rect_px())
    boss.vok_cd_ms = 0.0
    force_pattern(boss, "vok")
    for _ in range(int(1000 / (1000 / 60)) + 20):
        protect(run)
        step(game)
        if boss.vok_open:
            break
    for _ in range(20):
        protect(run)
        step(game)


@scene("boss_ormur_intro", steps=4)
def boss_ormur_intro(game):
    """Innkoma Ormsins: ísinn brestur, kryppurnar risnar í ljósi lampans og höfuðið
    lyftist úr vökinni; nafnspjaldið sýnilegt."""
    run, boss = ormur_hall(game, skip=False)
    c = ice_center(run)
    put_player(run, c + Vector2(-2 * TILE, 2 * TILE))
    for _ in range(400):
        protect(run)
        step(game)
        if run.boss_card_visible():
            break
    step(game, 20)


@scene("ormur_patterns", steps=10,
       strip=dict(frames=8, every=60, rect=(144, 52, 352, 256), scale=1))
def ormur_patterns(game):
    """Mynstrin í röð í 2. fasa (Kryppur, Eitur, Sporðaköst) með logandi eldstæðum."""
    run, boss = ormur_hall(game)
    light_all(run)
    to_phase(game, run, boss, 2)
    c = ice_center(run)
    put_player(run, c + Vector2(-3 * TILE, TILE))
    run.camera.lock(run.hall_rect_px())
    cycle = itertools.cycle(STRIP_CYCLE)
    next(cycle)
    boss.choose_pattern = lambda: next(cycle)        # aðeins senan: föst röð mynstra
    _place(boss, c + Vector2(2 * TILE, 0))
    force_pattern(boss, STRIP_CYCLE[0])
    protect(run)
