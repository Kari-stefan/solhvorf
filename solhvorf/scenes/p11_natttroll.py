"""P11 · Nátttröllið sem atriði: salurinn, innkoman, árásirnar, Dagar uppi og dauðinn.

Allar senurnar eru í Boss-sal 1. hæðar (fast seed). Salurinn er 26 × 16 tiles og
myndavélin læst við hann, svo miðja salarins er í (320, 180) á 640 × 360 heiminum.
Í ræmunum er tröllið sett í TROLL_AT miðað við miðjuna, og ræman sýnir svæðið
kringum það (×2).
"""

from pygame.math import Vector2

from . import scene
from .base import (boss_hall, force_pattern, hall_center, hurt, new_run, open_tile_center,
                   place, protect, put_player, step, tap, veteran)

FULL_LIGHT_MULT = 3.0           # lampinn lýsir allan salinn (n_hall)
TROLL_AT = Vector2(0, -30)      # tröllið miðað við miðju salarins í ræmunum
PLAYER_AT = Vector2(-10, 60)    # Sunna fyrir neðan það
TROLL_RECT = (236, 66, 168, 128)        # svæðið kringum tröllið (heimshnit 640 × 360)
STONE_RECT = (236, 10, 168, 184)        # ... með geislanum að ofan
STRIP_SCALE = 2


def _hall_lit(run, all_braziers=True):
    braz = run.hall_braziers()
    if not all_braziers:
        braz = braz[:1]
    for b in braz:
        if not b.lit:
            b.ignite()


def _setup(game, skip=True):
    """Bardaginn hafinn; tröllið í TROLL_AT og Sunna fyrir neðan það."""
    run, boss = boss_hall(game, skip=skip)
    c = hall_center(run)
    put_player(run, open_tile_center(run, c + PLAYER_AT))
    run.camera.lock(run.hall_rect_px())
    place(boss, c + TROLL_AT)
    protect(run)
    return run, boss, c


@scene("n_hall", steps=20)
def n_hall(game):
    """Hellisskúti tröllsins án Boss, í fullri birtu: beinahrúga, bæli, sprungur að
    miðju, stalaktítar á norðurvegg og rifan í loftinu (ljósari rák á gólfinu)."""
    veteran(game)
    run = new_run(game, biome=1)
    protect(run)
    run.ctx.bosses_defeated.append("natttroll")
    run._debug_boss()
    hall = run.floor.boss_room
    put_player(run, open_tile_center(run, Vector2(hall.center_px()) + Vector2(0, 72), hall))
    run.camera.lock(run.hall_rect_px())
    run.camera.follow(run.player.pos)
    run.camera.snap()
    _hall_lit(run)
    protect(run, oil=100)
    run.player.lantern.light_mult = FULL_LIGHT_MULT
    step(game, 2)
    _hall_lit(run)


@scene("n_intro_strip", steps=14,
       strip=dict(frames=8, every=24, rect=TROLL_RECT, scale=STRIP_SCALE))
def n_intro_strip(game):
    """Innkoman: klettamynd sem grjót hrynur af, augun kvikna, ryk fellur úr lofti,
    skelin hrynur af og tröllið stendur upp (24 skrefa bil)."""
    run, boss = boss_hall(game, skip=False)
    c = hall_center(run)
    place(boss, c + TROLL_AT)
    put_player(run, open_tile_center(run, c + PLAYER_AT))
    run.camera.lock(run.hall_rect_px())
    protect(run)


@scene("n_slam_strip", steps=1,
       strip=dict(frames=8, every=7, rect=(200, 66, 240, 210), scale=STRIP_SCALE))
def n_slam_strip(game):
    """Hrammur frá aðdraganda til höggs: tröllið hniprar sig, lyftir sér og skellur
    niður; höggbylgja, grjótflísar og ryk úr lofti."""
    run, boss, c = _setup(game)
    _hall_lit(run)
    step(game, 30)
    protect(run)
    put_player(run, open_tile_center(run, c + PLAYER_AT))
    place(boss, c + TROLL_AT)
    force_pattern(boss, "slam")


@scene("n_boulders", steps=1)
def n_boulders(game):
    """Grjótkast: skuggar vaxa undir steinunum, steinarnir sjást falla síðustu rammana."""
    run, boss, c = _setup(game)
    _hall_lit(run)
    step(game, 30)
    protect(run)
    place(boss, c + Vector2(100, -60))
    put_player(run, open_tile_center(run, c + Vector2(-20, 10)))
    force_pattern(boss, "boulders")
    for _ in range(200):
        step(game)
        a = [x for x in run.collision.attacks if x.source is boss and x.phase == "telegraph"]
        if a and a[0].telegraph_ms - a[0].time_ms < 150:
            break


@scene("n_roar", steps=1)
def n_roar(game):
    """Öskur (2. fasi): hljóðbylgjur út frá munninum og ryk sem þyrlast."""
    run, boss, c = _setup(game)
    _hall_lit(run)
    boss.hp = 500
    for _ in range(200):
        protect(run)
        step(game)
        if boss.fsm.state == "idle" and boss.phase == 2:
            break
    step(game, 4)
    protect(run)
    place(boss, c + TROLL_AT)
    put_player(run, open_tile_center(run, c + PLAYER_AT))
    force_pattern(boss, "roar")
    for _ in range(100):
        step(game)
        if boss.fsm.state == "active":
            break
    step(game, 12)


@scene("n_stone_strip", steps=1,
       strip=dict(frames=8, every=6, rect=STONE_RECT, scale=STRIP_SCALE))
def n_stone_strip(game):
    """Dagar uppi: tröllið vankað eftir Áhlaup, Sunna kveikir Blossa við það; geislinn
    brýst niður og steinninn breiðist yfir það ofan frá, sprungur myndast."""
    run, boss, c = _setup(game)
    _hall_lit(run, all_braziers=False)
    step(game, 30)
    protect(run, oil=100)
    put_player(run, open_tile_center(run, c + PLAYER_AT))
    place(boss, c + TROLL_AT)
    force_pattern(boss, "charge")
    for _ in range(300):
        protect(run)
        step(game)
        if boss.fsm.state == "recover":
            break
    place(boss, c + TROLL_AT)
    put_player(run, open_tile_center(run, c + TROLL_AT + Vector2(-6, 34)))
    tap(game, "q")
    for _ in range(60):
        if boss.daybreak:
            break
        protect(run)
        step(game)


@scene("n_phase3", steps=12)
def n_phase3(game):
    """3. fasi: roðin húð með glóandi sprungum (fleiri en í 2. fasa), augun glóa."""
    run, boss, c = _setup(game)
    _hall_lit(run, all_braziers=False)
    boss.hp = 200
    for _ in range(300):
        protect(run)
        step(game)
        if boss.fsm.state == "idle" and boss.phase == 3:
            break
    protect(run)
    place(boss, c + TROLL_AT)
    put_player(run, open_tile_center(run, c + PLAYER_AT))


@scene("n_death_strip", steps=1,
       strip=dict(frames=8, every=31, rect=STONE_RECT, scale=STRIP_SCALE))
def n_death_strip(game):
    """Dauðinn: morgunljósið flæðir inn, tröllið verður að steini frá fótum og upp,
    springur og molnar í grjóthrúgu sem situr eftir (8 rammar yfir 2500 ms)."""
    run, boss, c = _setup(game)
    step(game, 20)
    protect(run)
    place(boss, c + TROLL_AT)
    put_player(run, open_tile_center(run, c + PLAYER_AT))
    boss.hp = 1
    hurt(boss, run, 5)
