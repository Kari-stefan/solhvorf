"""Senur D3: myndir í hönnunarskjal kennarans (tools/build_teacher_doc.py).

Allar senur nota raunverulegan RunState og teikningu leiksins með föstum seed, eins
og hinar senurnar; ekkert er teiknað sérstaklega fyrir myndina.

doc_light_100   bardagaherbergi í Hraunhellum (sama og fight_b1), eldstæðin slökkt,
doc_light_45    Sunna á sama stað og fjórir kyrrstæðir óvinir á sömu stöðum (Draugur
doc_light_0     um 45 px, Útilegumaður um 85 px, Tilberi um 115 px og annar Draugur um
                100 px í aðra átt). Lýsi 100 / 45 / 0; sama myndavél. Myndin er tekin
                eftir að borðar leiksins eru horfnir (1,6 s eftir að lýsið er stillt).
doc_map_a       stóra kortið (Tab) á 1. hæð með þremur ólíkum seeds; öll hæðin sýnileg
doc_map_b       með rúninni Vegvísi (raunverulega leiðin: run.take_rune, sem setur
doc_map_c       reveal_map eins og F6 gerir fyrir kortið, en heimurinn helst upplýstur).
doc_hud         bardagi í Hraunhellum með allt viðmótið í notkun: 4 / 6 líf, lýsi 60,
                silfur, þrjár rúnir, einn galdrastafur, innsigli 2 / 4, nokkur séð
                herbergi á kortinu, Blossi í cooldown; Draugur í aðdraganda (rauður
                hringur) og Útilegumaður að miða (rauð lína).
doc_showcase    söluskot: logandi eldstæði, Sunna í Atgeirssveiflu sem hittir Draug
                (damage-tala, neistar), fimm óvinir af fjórum tegundum í ljósinu, tvær
                rauðar viðvaranir, tveir Draugar utan ljóss (aðeins augu), tunna og silfur.

Óvinirnir í ljósasenunum eru kyrrir: fyrir hvert skref eru þeir settir á sinn stað og
í stöðuna idle (idle skiptir sjálft í chase en hreyfir þá ekki í sama skrefi).
"""

from pygame.math import Vector2

from ..config import FLARE
from . import scene
from .base import (SCENE_RUNES, add_enemy, aim, begin_fight, braziers_in, key_down,
                   new_run, open_tile_center, place, press_mouse, protect, put_player,
                   room_of, set_oil, step, tap, veteran, FIGHT_ROOM_B1)

# ── Ljósið (doc_light_*) ─────────────────────────
LIGHT_PLAYER = (904, 624)           # heimshnit í bardagaherbergi 7 (miðja, vinstra megin)
LIGHT_ENEMIES = (                   # (tegund, heimshnit): fjarlægð frá Sunnu í athugasemd
    ("draugur", (944, 645)),        # 45 px
    ("utilegumadur", (972, 572)),   # 86 px
    ("tilberi", (1008, 672)),       # 115 px
    ("draugur", (840, 700)),        # 99 px, niður til vinstri
)
LIGHT_SETTLE_STEPS = 96             # 1,6 s: borðar leiksins (1200 ms) horfnir
LIGHT_MOUSE = (640, 360)            # músin í miðjum skjá: myndavélin hallar hvergi

# ── Kortið (doc_map_*) ───────────────────────────
MAP_SEEDS = {"doc_map_a": 1101, "doc_map_b": 2202, "doc_map_c": 3303}
MAP_RUNE = "vegvisir"

# ── Viðmótið (doc_hud) ───────────────────────────
HUD_HP = 4                          # af 6
HUD_OIL = 60
HUD_SILVER = 37
HUD_SEALS = 2
HUD_STAVE = "kaupaloki"
HUD_SEEN_ROOMS = 3                  # herbergi (auk þessa) sem hafa sést á kortinu

# ── Söluskotið (doc_showcase) ────────────────────
SHOW_OIL = 72


def _freeze(game, run, placed):
    """Óvinirnir í `placed` ([(óvinur, staður)]) eru kyrrir: fyrir hvert skref settir á
    sinn stað og í idle. Sunna helst líka á sínum stað."""
    orig = game.step_frame
    ppos = Vector2(run.player.pos)

    def wrapped(frame_dt, events):
        for enemy, pos in placed:
            place(enemy, pos)
            enemy.fsm.set_state("idle")
        place(run.player, ppos)
        return orig(frame_dt, events)

    game.step_frame = wrapped


def _light(game, oil):
    veteran(game)
    run = new_run(game)
    room = room_of(run, "combat", index=FIGHT_ROOM_B1)
    director = begin_fight(game, run, room)
    put_player(run, Vector2(LIGHT_PLAYER))
    game.input.mouse_pos = LIGHT_MOUSE
    placed = []
    for enemy_id, pos in LIGHT_ENEMIES:
        e = run.spawn_enemy(enemy_id, Vector2(pos))
        run._flush_spawn_queue()
        director.enemies.append(e)
        placed.append((e, Vector2(pos)))
    _freeze(game, run, placed)
    protect(run, oil=oil)
    step(game, LIGHT_SETTLE_STEPS)
    return run, [e for e, _ in placed]


@scene("doc_light_100", steps=2)
def doc_light_100(game):
    """Lýsi 100: allt herbergið og allir fjórir óvinir sjást."""
    _light(game, 100)


@scene("doc_light_45", steps=2)
def doc_light_45(game):
    """Lýsi 45: nærsti Draugurinn sést, hinir aðeins augu í myrkrinu."""
    _light(game, 45)


@scene("doc_light_0", steps=2)
def doc_light_0(game):
    """Lýsi 0: lítill hringur, allir óvinirnir aðeins augu."""
    _light(game, 0)


def _map(game, seed):
    veteran(game)
    run = new_run(game, seed=seed)
    protect(run)
    run.take_rune(MAP_RUNE)
    step(game, 30)
    key_down(game, "tab")
    return run


@scene("doc_map_a", steps=3)
def doc_map_a(game):
    """Stóra kortið á 1. hæð, seed A: öll herbergin sýnileg (Vegvísir)."""
    _map(game, MAP_SEEDS["doc_map_a"])


@scene("doc_map_b", steps=3)
def doc_map_b(game):
    """Stóra kortið á 1. hæð, seed B."""
    _map(game, MAP_SEEDS["doc_map_b"])


@scene("doc_map_c", steps=3)
def doc_map_c(game):
    """Stóra kortið á 1. hæð, seed C."""
    _map(game, MAP_SEEDS["doc_map_c"])


def _see_rooms(run, current, n):
    """n herbergi næst `current` (eftir miðju) hafa sést og verið hreinsuð."""
    floor = run.floor
    cx, cy = current.center_px()
    others = sorted((r for r in floor.rooms if r is not current and r.type != "boss"),
                    key=lambda r: ((r.center_px()[0] - cx) ** 2
                                   + (r.center_px()[1] - cy) ** 2, r.index))
    for room in others[:n]:
        room.state = "cleared"
        floor.seen.update(room.interior_tiles())
    floor.seen.update(current.interior_tiles())


@scene("doc_hud", steps=3)
def doc_hud(game):
    """Allt viðmótið í notkun í bardaga á 1. hæð."""
    veteran(game)
    run = new_run(game)
    for rid in SCENE_RUNES:
        run.take_rune(rid)
    staves = run.addons.get("staves")
    if staves is not None:
        staves.take(HUD_STAVE)
        staves._taken_at[HUD_STAVE] = -1000.0   # löngu fenginn: engin innkoma í mynd
    room = room_of(run, "combat", index=FIGHT_ROOM_B1)
    _see_rooms(run, room, HUD_SEEN_ROOMS)
    run.ctx.silver = HUD_SILVER
    run._emit("silver_changed", silver=HUD_SILVER)
    p = run.player
    p.iframes_ms = 0.0
    p.take_damage(p.hp - HUD_HP, None)          # raunverulega leiðin: hjörtun brotna
    run.ctx.seals = HUD_SEALS
    run._emit("seals_changed", seals=HUD_SEALS)
    protect(run, oil=HUD_OIL + FLARE["cost"])
    step(game, 40)                              # brotin, roðinn og innsiglin búin
    tap(game, "q")                              # Blossi í upphafsherberginu: cooldown á Q
    step(game, 40)                              # ljósið (400 ms) og lýsisdraugurinn horfin
    # Óvinirnir koma inn strax á eftir begin_fight (annars er bardaginn „búinn“).
    director = begin_fight(game, run, room)
    protect(run, oil=HUD_OIL)
    s = Vector2(p.pos)
    d1 = add_enemy(run, "draugur", s + Vector2(26, 4), room=room, director=director)
    d2 = add_enemy(run, "draugur", s + Vector2(-52, -30), room=room, director=director)
    til = add_enemy(run, "tilberi", s + Vector2(50, 36), room=room, director=director)
    util = add_enemy(run, "utilegumadur", s + Vector2(8, -92), room=room,
                     director=director)
    for e in (d1, d2, til, util):
        e.fsm.set_state(e.chase_state)
    step(game, 20)
    for e, off in ((d1, (26, 4)), (d2, (-50, -26)), (til, (52, 32)), (util, (10, -96))):
        place(e, open_tile_center(run, s + Vector2(off), room))
    put_player(run, s)
    protect(run, oil=HUD_OIL)
    d1.fsm.set_state("windup")
    d2.fsm.set_state("chase")
    util.cooldown_left_ms = 0.0
    util.fsm.set_state("windup")
    aim(game, run, d2.pos)


@scene("doc_showcase", steps=3)
def doc_showcase(game):
    """Söluskot: eldstæði logar, sveifla hittir, fimm óvinir í ljósi, augu í myrkri."""
    veteran(game)
    run = new_run(game)
    room = room_of(run, "combat", index=FIGHT_ROOM_B1)
    braz = braziers_in(run, room)
    if braz:
        min(braz, key=lambda b: (b.pos.y, b.pos.x)).ignite()    # efra eldstæðið
    director = begin_fight(game, run, room)
    protect(run, oil=SHOW_OIL)
    s = Vector2(LIGHT_PLAYER)
    put_player(run, s)
    spec = (("draugur", (30, 2)), ("draugur", (-46, 4)), ("tilberi", (60, 30)),
            ("utilegumadur", (44, -56)), ("utburdur", (16, 56)),
            ("draugur", (104, 64)), ("draugur", (108, -46)))
    enemies = [add_enemy(run, eid, s + Vector2(off), room=room, director=director)
               for eid, off in spec]
    for e in enemies:
        e.fsm.set_state(e.chase_state)
    step(game, 30)
    for e, (_, off) in zip(enemies, spec):
        place(e, open_tile_center(run, s + Vector2(off), room))
    put_player(run, s)
    protect(run, oil=SHOW_OIL)
    hit, d2, _til, util, utb, far1, far2 = enemies
    hit.fsm.set_state("chase")
    d2.fsm.set_state("windup")
    util.cooldown_left_ms = 0.0
    util.fsm.set_state("windup")
    for e in (far1, far2, utb):
        e.fsm.set_state("idle")
    aim(game, run, hit.pos)
    step(game, 3)
    aim(game, run, hit.pos)
    press_mouse(game, 1, game.input.mouse_pos)
    step(game, 1)
    set_oil(run, SHOW_OIL)
