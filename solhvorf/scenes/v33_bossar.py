"""V33 · Bossarnir þrír fá teiknaða ramma: senur rammanna (fast seed, Boss-salur).

Ræmurnar sýna Bossinn einan (svæðið kringum hann, ×3) svo stellingarnar sjáist.
"""

from pygame.math import Vector2

from . import scene
from .base import (boss_hall, force_pattern, hall_center, open_tile_center, place, protect,
                   put_player, step)
from .p02_anim import _demo_walk

TROLL_AT = Vector2(0, -30)              # tröllið miðað við miðju salarins (sama og P11)
PLAYER_AT = Vector2(-10, 60)
TROLL_RECT = (268, 86, 104, 84)         # svæðið kringum tröllið (heimshnit 640 × 360)
STRIP_SCALE = 3


def _troll(game, biome=1):
    run, boss = boss_hall(game, biome=biome)
    c = hall_center(run)
    put_player(run, open_tile_center(run, c + PLAYER_AT))
    run.camera.lock(run.hall_rect_px())
    for b in run.hall_braziers():
        if not b.lit:
            b.ignite()
    step(game, 30)
    protect(run)
    put_player(run, open_tile_center(run, c + PLAYER_AT))
    place(boss, c + TROLL_AT)
    return run, boss


@scene("v33_probe_slam_strip", steps=1,
       strip=dict(frames=12, every=9, rect=TROLL_RECT, scale=STRIP_SCALE))
def v33_probe_slam_strip(game):
    """Jarðhögg frá aðdraganda til hvíldar (150 ms bil): hnipur (grunngrid), hnefarnir á
    loft (natttroll_slam_up), höggið og fyrstu 140 ms hvíldar, svo hvíld (grunngrid)."""
    run, boss = _troll(game)
    force_pattern(boss, "slam")


NATTTROLL_FRAMES = ("natttroll", "natttroll_step_0", "natttroll_step_1", "natttroll_slam_up",
                    "natttroll_slam_down", "natttroll_throw", "natttroll_charge",
                    "natttroll_roar")
FRAME_EVERY = 9                         # skref milli ramma í ræmunum
FRAME_MS = 150.0                        # = FRAME_EVERY skref á 60 Hz
FULL_LIGHT_MULT = 3.0                   # lampinn lýsir allan salinn: sama lýsing í öllum


def _hold_frames(boss, names, lit=True):
    """Bossinn stendur kyrr (FSM stöðvuð, aðeins teikning) og sýnir gridin `names` eitt
    af öðru, FRAME_MS hvert; tíminn telst frá því að senan er sett upp. lit=False:
    óupplýstur (Jólakötturinn teiknar þá aðeins augun, á emissive-lagið)."""
    clock = {"ms": 0.0}

    def update(dt):
        clock["ms"] += dt * 1000.0
        boss.lit = lit

    def frame_name():
        return names[min(len(names) - 1, int(clock["ms"] // FRAME_MS))]

    boss.update = update
    boss.frame_name = frame_name


@scene("v33_natttroll_frames_strip", steps=1,
       strip=dict(frames=len(NATTTROLL_FRAMES), every=FRAME_EVERY, rect=TROLL_RECT,
                  scale=STRIP_SCALE))
def v33_natttroll_frames_strip(game):
    """Öll grid Nátttröllsins hlið við hlið í sömu lýsingu: grunnur, step_0, step_1,
    slam_up, slam_down, throw, charge, roar (án hreyfingar ofan á)."""
    run, boss = _troll(game)
    run.player.lantern.light_mult = FULL_LIGHT_MULT
    protect(run, oil=100)
    _hold_frames(boss, NATTTROLL_FRAMES)


JOLAKOTTUR_FRAMES = ("jolakottur", "jolakottur_walk_0", "jolakottur_walk_1",
                     "jolakottur_crouch", "jolakottur_leap", "jolakottur_claw",
                     "jolakottur_hiss")
GRYLA_FRAMES = ("gryla", "gryla_walk_0", "gryla_walk_1", "gryla_sack_back",
                "gryla_sack_swing", "gryla_ladle", "gryla_stomp_up", "gryla_stomp_down")


@scene("v33_jolakottur_frames_strip", steps=1,
       strip=dict(frames=len(JOLAKOTTUR_FRAMES), every=FRAME_EVERY, rect=TROLL_RECT,
                  scale=STRIP_SCALE))
def v33_jolakottur_frames_strip(game):
    """Öll grid Jólakattarins í ljósi: grunnur, walk_0, walk_1, crouch, leap, claw, hiss."""
    run, boss = _troll(game, biome=2)
    run.player.lantern.light_mult = FULL_LIGHT_MULT
    protect(run, oil=100)
    _hold_frames(boss, JOLAKOTTUR_FRAMES)


@scene("v33_jolakottur_dark_strip", steps=1,
       strip=dict(frames=len(JOLAKOTTUR_FRAMES), every=FRAME_EVERY, rect=TROLL_RECT,
                  scale=STRIP_SCALE))
def v33_jolakottur_dark_strip(game):
    """Sömu grid Jólakattarins utan ljóss: aðeins augun sjást, í hverjum ramma."""
    run, boss = _troll(game, biome=2)
    protect(run, oil=100)
    _hold_frames(boss, JOLAKOTTUR_FRAMES, lit=False)


@scene("v33_gryla_frames_strip", steps=1,
       strip=dict(frames=len(GRYLA_FRAMES), every=FRAME_EVERY, rect=TROLL_RECT,
                  scale=STRIP_SCALE))
def v33_gryla_frames_strip(game):
    """Öll grid Grýlu í sömu lýsingu: grunnur, walk_0, walk_1, sack_back, sack_swing,
    ladle, stomp_up, stomp_down."""
    run, boss = _troll(game, biome=3)
    run.player.lantern.light_mult = FULL_LIGHT_MULT
    protect(run, oil=100)
    _hold_frames(boss, GRYLA_FRAMES)


WALK_RECT = (196, 86, 248, 84)
WALK_AT = (Vector2(-84, -30), Vector2(0, -30), Vector2(84, -30))


@scene("v33_walk_strip", steps=1,
       strip=dict(frames=8, every=6, rect=WALK_RECT, scale=2))
def v33_walk_strip(game):
    """Bossarnir þrír ganga hlið við hlið í sal Nátttröllsins (sýnistaða: fram og
    aftur lárétt á eigin hraða); gönguramminn fylgir vegalengdinni."""
    run, troll = _troll(game)
    c = hall_center(run)
    run.player.lantern.light_mult = FULL_LIGHT_MULT
    others = [run.spawn_boss(bid, c + WALK_AT[i]) for i, bid in ((0, "jolakottur"),
                                                               (2, "gryla"))]
    run._flush_spawn_queue()
    run.boss = troll
    for b in others:
        b.skip_intro()
    for b, at in zip((others[0], troll, others[1]), WALK_AT):
        place(b, c + at)
        _demo_walk(b, speed=b.cfg["speed"], period=900)
    protect(run, oil=100)
