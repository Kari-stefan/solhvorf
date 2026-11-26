"""P08 · Spor og ummerki: senur sem sýna gólfið EFTIR að eitthvað gerðist.

aftermath_b1 og aftermath_boss nota raunverulegar leiðir leiksins (damage gegnum
CollisionSystem, Blossi með Q, tunna með E, mynstur Bossins); footprints_b2 lætur
Sunnu ganga með inntaki. decal_sheet kallar beint á teikniföll viðbótarinnar til að
sýna eina af hverri gerð hlið við hlið (í Boss-sal 1. hæðar, Bossinn sigraður svo
enginn bardagi hefst; prufuherbergið fær engin ummerki).
"""

from pygame.math import Vector2

from ..config import TILE
from . import scene
from .base import (FIGHT_ROOM_B1, barrels_in, begin_fight, add_enemy, boss_hall,
                   braziers_in, force_pattern, hall_center, hurt, key_down, key_up,
                   new_run, open_tile_center, place, protect, put_player, room_of, step,
                   tap, veteran)

AFTERMATH_OIL = 90
FULL_LIGHT_MULT = 3.0
KILL_DAMAGE = 9999
FOOTPRINT_ROOM = ("elite", 8)       # Íshellar: opið herbergi með gólfi og svelli
FOOTPRINT_PATH = ((("d",), 56), (("s", "d"), 22), (("s",), 16))
FOOTPRINT_DASH = "a"                # Dash til vinstri yfir svellið (rákin klippist þar)
# (óvinur, hliðrun frá miðju herbergis, elite, með lýsi)
AFTERMATH_KILLS = (
    ("draugur", (-58, -34), False, False),
    ("draugur", (46, 40), True, False),        # Móri (Elite)
    ("utilegumadur", (52, -38), False, False),
    ("tilberi", (-50, 38), False, True),        # þjófur með lýsi
    ("utilegumadur", (-6, 52), False, False),
)


def _decals(run):
    return run.addons.get("decals")


def _full_light(run, room):
    for b in braziers_in(run, room):
        if not b.lit:
            b.ignite()
    protect(run, oil=100)
    run.player.lantern.light_mult = FULL_LIGHT_MULT


@scene("aftermath_b1", steps=30)
def aftermath_b1(game):
    """Bardagaherbergi 1. hæðar eftir bardaga: fimm óvinir drepnir á ólíkum stöðum
    (draugur, Móri, tveir Útilegumenn, Tilberi með lýsi), einn Blossi, tunna opnuð,
    skot í vegg og eitt högg á Sunnu. Engir óvinir eftir; lýsi 90."""
    veteran(game)
    run = new_run(game)
    room = room_of(run, "combat", index=FIGHT_ROOM_B1)
    braz = braziers_in(run, room)
    if braz:
        min(braz, key=lambda b: (b.pos.y, b.pos.x)).ignite()
    director = begin_fight(game, run, room)
    protect(run, oil=AFTERMATH_OIL)
    c = Vector2(room.center_px())
    enemies = []
    for eid, off, elite, loot in AFTERMATH_KILLS:
        e = add_enemy(run, eid, c + Vector2(off), elite=elite, room=room, director=director)
        e.fsm.set_state("idle")
        enemies.append((e, loot))
    step(game, 2)
    # Blossi á miðju gólfi, högg á Sunnu (raunverulegt take_damage), skot í vegg.
    put_player(run, open_tile_center(run, c + Vector2(8, -6), room))
    protect(run, oil=AFTERMATH_OIL)
    tap(game, "q")
    step(game, 3)
    player = run.player
    player.iframes_ms = 0.0
    player.take_damage(1, enemies[0][0])
    game.events.flush()
    protect(run, oil=AFTERMATH_OIL)
    run.spawn_projectile(pos=c + Vector2(-44, -30), velocity=Vector2(0, -260), damage=1,
                         owner="enemy", radius=2, max_range=400)
    for e, loot in enemies:
        if loot:
            e.has_loot = True
        hurt(e, run, KILL_DAMAGE)
        step(game, 2)
    step(game, 6)
    # Tunna herbergisins opnuð með E.
    barrels = [b for b in barrels_in(run, room) if b.alive]
    if barrels:
        b = barrels[0]
        put_player(run, open_tile_center(run, b.pos + Vector2(0, 14), room))
        protect(run, oil=AFTERMATH_OIL)
        tap(game, "e", after=2)
    put_player(run, open_tile_center(run, c + Vector2(0, 8), room))
    protect(run, oil=AFTERMATH_OIL)
    step(game, 40)
    protect(run, oil=AFTERMATH_OIL)


@scene("aftermath_boss", steps=6)
def aftermath_boss(game):
    """Salur Nátttröllsins eftir þrjá hramma, tvö grjóthrun og eitt áhlaup."""
    run, boss = boss_hall(game)
    c = hall_center(run)
    run.camera.lock(run.hall_rect_px())
    for b in run.hall_braziers():
        if not b.lit:
            b.ignite()
    place(boss, c + Vector2(120, -60))
    spots = ((-80, 30), (60, 50), (-20, -50))
    for off in spots:
        put_player(run, open_tile_center(run, c + Vector2(off)))
        protect(run)
        force_pattern(boss, "slam")
        _until_idle(game, run, boss)
    for off in ((-100, -30), (90, 10)):
        put_player(run, open_tile_center(run, c + Vector2(off)))
        protect(run)
        force_pattern(boss, "boulders")
        _until_idle(game, run, boss)
    place(boss, c + Vector2(150, 40))
    put_player(run, open_tile_center(run, c + Vector2(-150, -10)))
    protect(run)
    force_pattern(boss, "charge")
    step(game, 2)
    put_player(run, open_tile_center(run, c + Vector2(-40, 80)))
    _until_idle(game, run, boss)
    place(boss, c + Vector2(70, -78))
    put_player(run, open_tile_center(run, c + Vector2(-30, 20)))
    protect(run)


def _until_idle(game, run, boss, max_steps=240):
    for _ in range(4):
        step(game)
    for _ in range(max_steps):
        protect(run)
        step(game)
        if boss.fsm.state in ("idle", "chase") or boss.pattern is None:
            break


@scene("footprints_b2", steps=4)
def footprints_b2(game):
    """Íshellar: Sunna hefur gengið í boga um Elite-herbergið (hreinsað, engir óvinir):
    til hægri, á ská og niður, og tekið eitt Dash til vinstri yfir svellið (engin spor
    og engin rák á svelli)."""
    veteran(game)
    run = new_run(game, biome=2)
    room = room_of(run, FOOTPRINT_ROOM[0], index=FOOTPRINT_ROOM[1])
    room.state = "cleared"
    x0, y0 = room.x * TILE, room.y * TILE
    put_player(run, open_tile_center(run, Vector2(x0 + 18, y0 + 10), room))
    _full_light(run, room)
    for keys, n in FOOTPRINT_PATH:
        for k in keys:
            key_down(game, k)
        step(game, n)
        for k in keys:
            key_up(game, k)
    key_down(game, FOOTPRINT_DASH)
    step(game, 3)
    tap(game, "space", after=16)
    step(game, 4)
    key_up(game, FOOTPRINT_DASH)
    _full_light(run, room)


# ══ Sýnishorn: eitt af hverri gerð ═════════════════
@scene("decal_sheet", steps=4)
def decal_sheet(game):
    """Öll ummerkin hlið við hlið í fullri birtu í Boss-sal 1. hæðar (Bossinn sigraður,
    enginn bardagi): dauði (aska, hrím, bein, rif, blautur, lýsi, Elite), Blossi,
    sprenging, flís, tunna, kista, högg, hrammur, grjót, klóför, stapp, bylgja,
    áhlaup trölls og Nykurs."""
    veteran(game)
    run = new_run(game)
    run.ctx.bosses_defeated.append("natttroll")
    hall = run.floor.boss_room
    c = Vector2(hall.center_px())
    protect(run)
    put_player(run, open_tile_center(run, c + Vector2(0, 0), hall))
    _full_light(run, hall)
    step(game, 2)
    d = _decals(run)
    if d is not None:
        x0, y0 = hall.x * TILE, hall.y * TILE
        p = lambda tx, ty: Vector2(x0 + tx, y0 + ty)       # noqa: E731
        # Röð 1: dauði, högg, flís, tunna, kista (Boss-merkið er í miðjum sal)
        d.death("skoffin", p(28, 40))
        d.death("draugur", p(62, 40))
        d.death("utilegumadur", p(96, 40))
        d.death("tilberi", p(130, 40))
        d.death("tilberi", p(164, 40), had_loot=True)
        d.death("nykur", p(198, 40))
        d.death("draugur", p(244, 44), elite=True)
        d.hit(p(286, 40))
        d.chip(p(312, -2))
        d.barrel(p(340, 40))
        d.chest(p(384, 40))
        # Röð 2: Blossi, sprenging, klóför, bylgja
        d.flare(p(46, 120))
        d.blast(p(114, 120), 36)
        d.claw(p(272, 120), 0, 44)
        d.wave(p(370, 120))
        # Röð 3: Bossar
        d.slam(p(50, 206), 40)
        d.rubble(p(126, 206), 20)
        d.stomp(p(208, 214))
        d.streak(p(286, 184), p(404, 184), "natttroll")
        d.streak(p(286, 228), p(404, 228), "nykur")
    put_player(run, open_tile_center(run, c + Vector2(0, 0), hall))
    _full_light(run, hall)
