"""Senur P19 (herbergisbragur): hrunhætta, skafrenningur og glóðagos í bardaga.

Bragurinn er settur í fast herbergi með MoodsAddon.force (valið sjálft er prófað í
tests/test_p19_moods.py). Hættur eru kallaðar beint (drop_at, begin_gust, erupt) svo
augnablikið sé alltaf það sama; allt annað fer raunverulegu leiðina (bardagi hefst
með læsingu hurða, Attack á CollisionSystem, viðbótin teiknar).
"""

from pygame.math import Vector2

from ..config import VIEW
from . import SCENES, scene
from .base import (FIGHT_ROOM_B1, FIGHT_ROOM_B2, FIGHT_ROOM_B3, add_enemy, begin_fight,
                   braziers_in, new_run, open_tile_center, place, protect, put_player,
                   room_of, step, veteran)

FAR_MS = 1e9                    # sjálfvirka tímasetningin bíður (senan ræður hættunum)
TOUGH_HP = 999


def _frame_on(name, run, world_pos, w, h):
    """Rammi ræmunnar miðjaður á world_pos á skjánum (myndavélin stoppar við jaðar)."""
    ox, oy = run.camera.offset()
    x = int(round(world_pos[0] - ox - w / 2))
    y = int(round(world_pos[1] - oy - h / 2))
    x = max(0, min(VIEW[0] - w, x))
    y = max(0, min(VIEW[1] - h, y))
    SCENES[name].strip["rect"] = (x, y, w, h)


def _mood_fight(game, biome, room_index, mood_id, weapon="atgeir", oil=80, light=True):
    """Bardagi hafinn í herbergi með brag; skilar (run, room, director, addon, mood)."""
    veteran(game)
    run = new_run(game, biome=biome, weapon=weapon)
    room = room_of(run, "combat", index=room_index)
    addon = run.addons.get("moods")
    addon.force(room, mood_id)
    if light:
        for b in braziers_in(run, room):
            if not b.lit:
                b.ignite()
    director = begin_fight(game, run, room)
    protect(run, oil=oil)
    mood = addon.mood               # bragurinn hófst í sama skrefi og bardaginn
    mood.next_ms = FAR_MS
    return run, room, director, addon, mood


def _tough(run, eid, pos, room, director, state=None):
    e = add_enemy(run, eid, pos, room=room, director=director)
    e.hp = TOUGH_HP
    if state is not None:
        e.fsm.set_state(state)
    return e


# ══ Hrunhætta ════════════════════════════════════════
def _hrun_setup(game):
    run, room, director, addon, mood = _mood_fight(game, 1, FIGHT_ROOM_B1, "hrun", oil=82)
    c = Vector2(room.center_px())
    p = open_tile_center(run, c + Vector2(-10, 10), room)
    put_player(run, p)
    protect(run, oil=82)
    enemies = [_tough(run, "draugur", p + Vector2(off), room, director, "idle")
               for off in ((-62, -30), (58, 34))]
    enemies.append(_tough(run, "utilegumadur", p + Vector2(40, -70), room, director, "idle"))
    _settle(game, run, p)
    return run, room, addon, mood, p, enemies


def _settle(game, run, p, n=24):
    """Myndavélin sest (eftirfylgd og framsýn) áður en augnablikið hefst."""
    for _ in range(n):
        protect(run)
        put_player(run, p)
        step(game)


@scene("mood_hrun", steps=1)
def mood_hrun(game):
    """Hraunhellar, hrunhætta: einn dropasteinn splundrast við draug (brot og ryk
    þeytast, grjót situr eftir) og annar fellur á Sunnu: skuggi, rauð hringviðvörun
    og steinninn í lausu lofti. Ryk hrynur úr loftinu."""
    run, room, addon, mood, p, enemies = _hrun_setup(game)
    target = enemies[1]
    spot = open_tile_center(run, p + Vector2(46, -24), room)
    place(target, spot)
    others = [(e, Vector2(e.pos)) for e in (enemies[0], enemies[2])]

    def hold():
        for e, pos in others:
            place(e, pos)
            e.fsm.set_state("idle")
    first = mood.drop_at(spot)
    mood.hazard = None              # senan fylgir fyrsta steininum sjálf (tveir í einu)
    for _ in range(6):
        protect(run, oil=82)
        put_player(run, p)
        step(game)
    mood.drop_at(p + Vector2(3, -2))
    for _ in range(80):
        protect(run, oil=82)
        put_player(run, p)
        place(target, spot + Vector2(-2, -3))
        hold()
        step(game)
        if first.phase == "active" and not getattr(first, "landed", False):
            first.landed = True
            addon._on_event("impact", Vector2(first.center))
            mood.hit_enemies(first, 20)
            break
    for _ in range(4):
        protect(run, oil=82)
        put_player(run, p)
        step(game)


@scene("mood_hrun_strip", steps=1,
       strip=dict(frames=8, every=8, rect=(0, 0, 72, 112), scale=3))
def mood_hrun_strip(game):
    """Dropasteinn frá viðvörun til höggs (8 rammar, 8 skref á milli): mylsna, skuggi
    sem stækkar, steinn sem fellur, högg og brot."""
    run, room, addon, mood, p, enemies = _hrun_setup(game)
    for e in enemies:
        place(e, open_tile_center(run, p + Vector2(-90, 60), room))
        e.fsm.set_state("idle")
    target = open_tile_center(run, p + Vector2(26, 0), room)
    mood.drop_at(target)
    _frame_on("mood_hrun_strip", run, target + Vector2(0, -24), 72, 112)


# ══ Skafrenningur ════════════════════════════════════
def _skaf_setup(game):
    run, room, director, addon, mood = _mood_fight(game, 2, FIGHT_ROOM_B2, "skafrenningur",
                                                   weapon="sax", oil=78)
    c = Vector2(room.center_px())
    p = open_tile_center(run, c, room)
    put_player(run, p)
    protect(run, oil=78)
    enemies = [_tough(run, "skoffin", p + Vector2(-50, -30), room, director, "idle"),
               _tough(run, "nykur", p + Vector2(60, 30), room, director, "idle")]
    return run, room, addon, mood, p, enemies


@scene("mood_skafrenningur", steps=1)
def mood_skafrenningur(game):
    """Íshellar, skafrenningur: hviða úr vestri í gangi; snjórákir streyma yfir
    herbergið, örvar við vesturvegginn, Sunna og óvinir berast austur."""
    run, room, addon, mood, p, enemies = _skaf_setup(game)
    skotta = _tough(run, "skotta", p + Vector2(-30, 40), room, run.director)
    skotta.cast_pos = Vector2(p + Vector2(-40, 30))
    skotta.fsm.set_state("cast")
    mood.begin_gust((1, 0))
    for _ in range(60 + 40):
        protect(run, oil=78)
        step(game)


@scene("mood_skaf_strip", steps=1,
       strip=dict(frames=8, every=12, rect=(0, 0, 200, 112), scale=2))
def mood_skaf_strip(game):
    """Viðvörun og hviða (8 rammar, 12 skref á milli): fyrst örvar og stakar rákir við
    vegginn sem vindurinn kemur frá, svo þétt hríð og Sunna rekur undan."""
    run, room, addon, mood, p, enemies = _skaf_setup(game)
    _settle(game, run, p)
    mood.begin_gust((1, 0))
    _frame_on("mood_skaf_strip", run, p + Vector2(-40, 0), 200, 112)


# ══ Glóðagos ═════════════════════════════════════════
def _glod_setup(game):
    run, room, director, addon, mood = _mood_fight(game, 3, FIGHT_ROOM_B3, "glodagos",
                                                   weapon="stafur", oil=80)
    c = Vector2(room.center_px())
    craters = sorted(mood.craters, key=lambda k: (k.pos - c).length_squared())
    return run, room, director, addon, mood, craters


@scene("mood_glodagos", steps=1)
def mood_glodagos(game):
    """Grýluhellir, glóðagos: sótugir gígar í gólfinu; einn í viðvörun (glóð og neistar
    magnast, rauður hringur) og annar að gjósa (eldsúla, neistar, ljós). Stúfar nálgast."""
    run, room, director, addon, mood, craters = _glod_setup(game)
    a, b = craters[0], craters[1]
    p = open_tile_center(run, (a.pos + b.pos) / 2 + Vector2(0, 26), room)
    put_player(run, p)
    protect(run, oil=80)
    for off in ((-56, 30), (-40, 44), (60, -20)):
        _tough(run, "stufur", p + Vector2(off), room, director, "chase")
    mood.erupt(b)
    for _ in range(30):
        protect(run, oil=80)
        put_player(run, p)
        step(game)
    mood.erupt(a)
    for _ in range(22):
        protect(run, oil=80)
        put_player(run, p)
        step(game)


@scene("mood_glod_strip", steps=1,
       strip=dict(frames=8, every=9, rect=(0, 0, 80, 96), scale=3))
def mood_glod_strip(game):
    """Eitt gos (8 rammar, 9 skref á milli): glóðin magnast í viðvörun, eldsúlan stígur
    upp og hnígur, gígurinn glóir á eftir."""
    run, room, director, addon, mood, craters = _glod_setup(game)
    c = craters[0]
    p = open_tile_center(run, c.pos + Vector2(-40, 20), room)
    put_player(run, p)
    protect(run, oil=80)
    _tough(run, "stufur", p + Vector2(-80, 40), room, director, "idle")
    _settle(game, run, p)
    mood.erupt(c)
    _frame_on("mood_glod_strip", run, c.pos + Vector2(0, -16), 80, 96)


# ══ Borðinn ══════════════════════════════════════════
@scene("mood_banner", steps=30)
def mood_banner(game):
    """Bardagi hefst í herbergi með brag: borðinn „Hrunhætta: loftið er laust.“"""
    veteran(game)
    run = new_run(game, biome=1)
    room = room_of(run, "combat", index=FIGHT_ROOM_B1)
    run.addons.get("moods").force(room, "hrun")
    director = begin_fight(game, run, room)
    protect(run, oil=90)
    p = Vector2(run.player.pos)
    for off in ((-60, -30), (56, 30)):
        _tough(run, "draugur", p + Vector2(off), room, director, "idle")
