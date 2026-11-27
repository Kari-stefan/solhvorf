"""Senur V11 (Sunna lifnar við: þrjár stefnur, vopn í hendi), ræmur stækkaðar ×4.

v11_sunna_probe_strip          Sunna gengur til hægri með Atgeir og slær einu sinni.
v11_sunna_dirs_strip           Kyrr, miðar í átta áttir (A, SA, S, SV, V, NV, N, NA).
v11_sunna_walk_{d,u,s}_strip   Gengur á staðnum fram (niður), baki í (upp) og á hlið (til
                               hægri): átta rammar, eitt skref (6 px) á milli.
v11_sunna_attack_<vopn>_strip  Árás til hægri með hverju vopnanna fjögurra.
v11_sunna_death_strip          Sunna deyr: kiknar, fellur fram, liggur, lampinn veltur.
v11_sunna_fight_b1             Uppstilling fight_b1 (heil mynd), miðað upp til vinstri.

Sunna er í prófunarherberginu (TEST_CENTER, kyrr myndavél) nema í fight_b1. Músin er sett
á fastan heimsstað svo Sunna miði þangað (RunState reiknar player.aim úr músinni). Senur
sem breyta einhverju milli skrefa nota `_each_step`, sem vefur game.step_frame þessa leiks.
"""

import math

from pygame.math import Vector2

from . import scene
from .base import (TEST_CENTER, aim, key_down, new_run, press_mouse, protect,
                   setup_fight_b1, step, veteran)

STRIDE_PX = 6                   # eitt skref göngulotunnar (render.anim.STRIDE_PX)
AIM_PX = 120                    # músin er svona langt frá Sunnu

PROBE_RECT = (TEST_CENTER[0] - 16, TEST_CENTER[1] - 26, 96, 40)
AROUND_RECT = (TEST_CENTER[0] - 30, TEST_CENTER[1] - 34, 60, 60)
WALK_RECT = (TEST_CENTER[0] - 16, TEST_CENTER[1] - 22, 32, 32)
ATTACK_RECT = (TEST_CENTER[0] - 20, TEST_CENTER[1] - 32, 56, 52)
DEATH_RECT = (TEST_CENTER[0] - 16, TEST_CENTER[1] - 22, 32, 32)
PROBE_SWING_STEP = 14           # probe: sveiflan hefst eftir 14 skref af göngu
FIGHT_AIM = (-50, -80)          # fight_b1: miðað upp til vinstri (snýr baki í)


def _test_run(game, weapon="atgeir"):
    veteran(game)
    run = new_run(game, weapon=weapon, test_room=True)
    protect(run, oil=100)
    return run


def _each_step(game, before=None, after=None):
    """Vefur game.step_frame: before(n) á undan og after(n) á eftir hverju skrefi (n er
    fjöldi skrefa sem eru búin). Aðeins þessi leikur (senan fær nýjan Game)."""
    real = game.step_frame
    count = [0]

    def stepper(dt, events):
        if before is not None:
            before(count[0])
        out = real(dt, events)
        count[0] += 1
        if after is not None:
            after(count[0])
        return out

    game.step_frame = stepper


def _aim_dir(game, run, angle_deg, dist=AIM_PX):
    a = math.radians(angle_deg)
    aim(game, run, run.player.pos + Vector2(math.cos(a), math.sin(a)) * dist)


def _walk_in_place(game, run, key, aim_deg):
    """Sunna gengur (lykill `key`) en er færð aftur eftir hvert skref: prev_pos fer á
    upphafsstaðinn og pos jafnlangt frá honum og skrefið var, svo göngulotan fylgir
    vegalengdinni (anim_dist) en staðan á skjánum helst."""
    p = run.player
    start = Vector2(p.pos)
    _aim_dir(game, run, aim_deg)
    key_down(game, key)

    def after(n):
        back = start - p.prev_pos
        p.pos += back
        p.prev_pos += back

    _each_step(game, after=after)


@scene("v11_sunna_probe_strip", steps=1,
       strip=dict(frames=12, every=3, rect=PROBE_RECT))
def v11_sunna_probe_strip(game):
    """Sunna gengur til hægri með Atgeir, miðar til hægri og slær einu sinni."""
    run = _test_run(game)
    target = run.player.pos + Vector2(250, 0)
    aim(game, run, target)
    key_down(game, "d")

    def before(n):
        aim(game, run, target)
        if n == PROBE_SWING_STEP:
            press_mouse(game, 1, game.input.mouse_pos)

    _each_step(game, before=before)


@scene("v11_sunna_dirs_strip", steps=2,
       strip=dict(frames=8, every=3, rect=AROUND_RECT))
def v11_sunna_dirs_strip(game):
    """Kyrr Sunna með Atgeir miðar í átta áttir, ein átt á ramma (0 = austur, réttsælis)."""
    run = _test_run(game)
    steps, every = 2, 3

    def before(n):
        k = 0 if n < steps else min(7, (n - steps) // every + 1)
        _aim_dir(game, run, 45 * k)

    _each_step(game, before=before)


@scene("v11_sunna_walk_d_strip", steps=4, strip=dict(frames=8, every=4, rect=WALK_RECT))
def v11_sunna_walk_d_strip(game):
    """Gengur fram (niður), miðar niður: fjórir göngurammar tvisvar."""
    _walk_in_place(game, _test_run(game), "s", 90)


@scene("v11_sunna_walk_u_strip", steps=4, strip=dict(frames=8, every=4, rect=WALK_RECT))
def v11_sunna_walk_u_strip(game):
    """Gengur baki í (upp), miðar upp: fjórir göngurammar tvisvar."""
    _walk_in_place(game, _test_run(game), "w", -90)


@scene("v11_sunna_walk_s_strip", steps=4, strip=dict(frames=8, every=4, rect=WALK_RECT))
def v11_sunna_walk_s_strip(game):
    """Gengur á hlið (til hægri), miðar til hægri: fjórir göngurammar tvisvar."""
    _walk_in_place(game, _test_run(game), "d", 0)


def _attack_scene(game, weapon):
    run = _test_run(game, weapon)
    step(game, 4)
    _aim_dir(game, run, -20)
    step(game, 2)
    press_mouse(game, 1, game.input.mouse_pos)


ATTACK_STRIP = dict(frames=10, every=2, rect=ATTACK_RECT)


@scene("v11_sunna_attack_atgeir_strip", steps=1, strip=ATTACK_STRIP)
def v11_sunna_attack_atgeir_strip(game):
    """Atgeirssveifla upp til hægri: −arc/2, miðun, +arc/2 og eftirfylgd."""
    _attack_scene(game, "atgeir")


@scene("v11_sunna_attack_sax_strip", steps=1, strip=ATTACK_STRIP)
def v11_sunna_attack_sax_strip(game):
    """Saxhögg upp til hægri."""
    _attack_scene(game, "sax")


@scene("v11_sunna_attack_slongva_strip", steps=1, strip=ATTACK_STRIP)
def v11_sunna_attack_slongva_strip(game):
    """Steinn úr Slöngvu upp til hægri: ólin snýst meðan á bið stendur."""
    _attack_scene(game, "slongva")


@scene("v11_sunna_attack_stafur_strip", steps=1, strip=ATTACK_STRIP)
def v11_sunna_attack_stafur_strip(game):
    """Ljósblik Galdrastafsins upp til hægri; oddurinn lýsir."""
    _attack_scene(game, "stafur")


@scene("v11_sunna_death_strip", steps=1, strip=dict(frames=8, every=6, rect=DEATH_RECT))
def v11_sunna_death_strip(game):
    """Sunna deyr (miðar til hægri): rammi á 100 ms fresti."""
    run = _test_run(game)
    step(game, 2)
    _aim_dir(game, run, 0)
    step(game, 2)
    p = run.player
    p.iframes_ms = 0.0
    p.take_damage(p.hp, "lava")
    game.events.flush()


@scene("v11_sunna_fight_b1", steps=20)
def v11_sunna_fight_b1(game):
    """Bardagi á 1. hæð (uppstilling fight_b1), Sunna miðar upp til vinstri."""
    run, _ = setup_fight_b1(game, oil=68)
    aim(game, run, run.player.pos + Vector2(FIGHT_AIM))
