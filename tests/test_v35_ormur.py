"""test_v35_ormur.py (v3 · V35): Lagarfljótsormurinn, varaboss 2. hæðar.

Allt í ALVÖRU sal á ALVÖRU 2. hæð (Ormurinn þvingaður með `forced_boss={2: "ormur"}`).
Stillanlegar tölur eru lesnar úr `BOSSES["ormur"]`; aðeins reglurnar (1 eða 2 damage,
viðvörun ≥ 400 ms, höfuðið uppi minnst á 8 s fresti, ¼ á kryppu) eru bókstafir.
"""

import math
from types import SimpleNamespace

import pygame
import pytest
from pygame.math import Vector2

from solhvorf import strings
from solhvorf.config import BOSSES, FIXED_DT, SILVER, TILE
from solhvorf.scenes import _new_game
from solhvorf.scenes.base import SEED, force_pattern, open_tile_center, protect, put_player
from solhvorf.scenes.v35_ormur import ice_center, light_all, ormur_hall, to_phase
from solhvorf.world.floor import T_ICE

BID = "ormur"
CFG = BOSSES[BID]
PAT = CFG["patterns"]
STEP_MS = FIXED_DT * 1000.0
NAME = "Lagarfljótsormurinn"
HEAD_GAP_MAX_MS = 8000          # reglan: mest 8 s milli þess sem höfuðið er uppi


@pytest.fixture
def game():
    g = _new_game()
    yield g
    g.close()


def adv(game, run, n=1, guard=True):
    for _ in range(n):
        if guard:
            protect(run)
        game.advance_logic([])


def vulnerable(run):
    p = run.player
    p.iframes_ms = 0.0
    p.lantern.drain_mult = 0.0
    p.hp = p.max_hp


def place(e, pos):
    e.pos = Vector2(pos)
    e.prev_pos = Vector2(pos)


def ice_of(run):
    from solhvorf.entities.bosses.ormur import ice_rect
    return ice_rect(run.floor)


def on_ice(run, pos):
    x, y, w, h = ice_of(run)
    tx, ty = run.floor.tile_at(pos)
    return x <= tx < x + w and y <= ty < y + h


def far_corner(run):
    """Horn salarins fjærst Orminum (utan lampans og íssins)."""
    hall = run.floor.boss_room
    corners = [Vector2((hall.x + 1.5) * TILE, (hall.y + 1.5) * TILE),
               Vector2((hall.x + hall.w - 1.5) * TILE, (hall.y + hall.h - 1.5) * TILE),
               Vector2((hall.x + 1.5) * TILE, (hall.y + hall.h - 1.5) * TILE),
               Vector2((hall.x + hall.w - 1.5) * TILE, (hall.y + 1.5) * TILE)]
    return corners


# ══ Salurinn ═══════════════════════════════════════
def _plain_hall(game, boss_id):
    from solhvorf.scenes.base import veteran
    from solhvorf.states.run import RunState
    veteran(game)
    run = RunState(game)
    game.stack.switch(run, seed=SEED, biome_index=2, weapon="atgeir",
                      forced_boss={2: boss_id})
    return run


def test_prepare_hall_ices_center_14x8(game):
    run = _plain_hall(game, BID)
    tiles = [row[:] for row in run.floor.tiles]
    hall = run.floor.boss_room
    rect = ice_of(run)
    assert rect[2:] == tuple(CFG["ice_tiles"]) == (14, 8)
    x, y, w, h = rect
    assert (x, y) == (hall.x + (hall.w - w) // 2, hall.y + (hall.h - h) // 2)
    g2 = _new_game()
    try:
        ref = _plain_hall(g2, "jolakottur")                  # sama seed, salur Kattarins
        assert ref.floor.seed == run.floor.seed
        assert ref.hall_boss_id() == "jolakottur"
        for ty, row in enumerate(tiles):
            for tx, t in enumerate(row):
                if x <= tx < x + w and y <= ty < y + h:
                    assert t == T_ICE, (tx, ty)
                else:
                    assert t == ref.floor.tiles[ty][tx], (tx, ty)   # ekkert annað breytist
        # Salur Jólakattarins er ósnertur: miðjan er ekki öll svell þar
        assert any(ref.floor.tiles[ty][tx] != T_ICE
                   for ty in range(y, y + h) for tx in range(x, x + w))
    finally:
        g2.close()


def test_never_leaves_ice(game):
    run, boss = ormur_hall(game)
    for phase, seconds in ((1, 15), (2, 15), (3, 60)):
        if phase > 1:
            to_phase(game, run, boss, phase)
        assert boss.phase == phase
        seen = set()
        for i in range(int(seconds * 1000 / STEP_MS)):
            protect(run)
            if i % 900 == 450:                             # Sunna á ýmsa staði í salnum
                put_player(run, far_corner(run)[(i // 900) % 4])
            game.advance_logic([])
            assert on_ice(run, boss.pos), (phase, i, boss.pos, boss.pattern)
            for h in boss.live_humps():
                assert on_ice(run, h.pos), (phase, i, h.pos)
            assert run.floor.boss_room.contains_tile(*run.floor.tile_at(boss.pos))
            if boss.pattern:
                seen.add(boss.pattern)
        assert boss.alive and not boss.dead
    assert set(CFG["weights"][2]) <= seen | {"vok"}


# ══ Damage: í kafi, kryppa, höfuð ══════════════════
def test_damage_submerged_hump_head(game):
    run, boss = ormur_hall(game)
    blocked = []
    game.events.subscribe("damage_blocked", lambda **d: blocked.append(d.get("target")),
                          owner=blocked)
    boss.fsm.set_state("idle")
    assert boss.submerged and not boss.invulnerable
    hp = boss.hp
    assert run.collision.deal_damage(boss, 100, source=run.player) == 0
    game.events.flush()
    assert boss.hp == hp and blocked == [boss]             # „Ósæranlegur“ (V10)
    # kryppa: ¼
    put_player(run, boss.pos + Vector2(80, 0))
    force_pattern(boss, "kryppur")
    while boss.fsm.state != "active":
        adv(game, run)
    humps = boss.live_humps()
    assert len(humps) == PAT["kryppur"]["count"][0]
    got = run.collision.deal_damage(humps[0], 100, source=run.player)
    assert got == round(100 * CFG["hump_mult"]) == 25
    assert boss.hp == hp - 25
    # höfuðið uppi í hvíldinni: fullt
    while boss.fsm.state != "recover":
        adv(game, run)
    assert boss.head_up
    hp = boss.hp
    assert run.collision.deal_damage(boss, 100, source=run.player) == 100
    assert boss.hp == hp - 100


def test_hump_hit_damages_boss_quarter(game):
    run, boss = ormur_hall(game)
    killed = []
    game.events.subscribe("enemy_killed", lambda **d: killed.append(d), owner=killed)
    put_player(run, boss.pos + Vector2(-90, 0))
    force_pattern(boss, "kryppur")
    while boss.fsm.state != "active":
        adv(game, run)
    humps = boss.live_humps()
    assert humps and all(h in run.enemies for h in humps)
    assert all(h.extra and not h.elite and h.damage_proxy is boss for h in humps)
    assert all(h.radius == CFG["hump_radius"] and h.vulnerable_mult == CFG["hump_mult"]
               for h in humps)
    assert not any(h in run.director.enemies for h in humps)   # ekki í „mest 14 á lífi“
    hp = boss.hp
    for h in humps:
        run.collision.deal_damage(h, 40, source=run.player)
    assert boss.hp == hp - len(humps) * round(40 * CFG["hump_mult"])
    # fjarlægðar í lok mynstursins, án enemy_killed
    while boss.pattern == "kryppur":
        adv(game, run)
    adv(game, run, 2)
    game.events.flush()
    assert not any(h.alive for h in humps)
    assert not any(h in run.enemies for h in humps)
    assert killed == []


# ══ Teikning: ljósið ═══════════════════════════════
def _layer(size, alpha):
    if alpha:
        s = pygame.Surface(size, pygame.SRCALPHA)
        s.fill((0, 0, 0, 0))
    else:
        s = pygame.Surface(size)
        s.fill((0, 0, 0))
    return s


def _pixels(surf, alpha):
    w, h = surf.get_size()
    out = {}
    for y in range(h):
        for x in range(w):
            c = surf.get_at((x, y))
            if (c.a if alpha else (c.r or c.g or c.b)):
                out[(x, y)] = (c.r, c.g, c.b)
    return out


def _draw(run, boss):
    """(aðallag, emissive) Ormsins í 200 × 200 kringum hann (heimshnit)."""
    cam = (int(boss.pos.x) - 100, int(boss.pos.y) - 100)
    main = _layer((200, 200), True)
    boss.draw(main, cam, 1.0)
    em = _layer((200, 200), False)
    boss.draw_emissive(em, cam, 1.0)
    return _pixels(main, True), _pixels(em, False)


def _dark_setup(game, run, boss):
    c = ice_center(run)
    corner = max(far_corner(run), key=lambda p: (p - c).length())
    put_player(run, corner)
    place(boss, c)
    boss.fsm.set_state("idle")
    adv(game, run, 2)


def test_unlit_draws_nothing_lit_draws_shadow(game):
    run, boss = ormur_hall(game)
    assert not any(b.lit for b in run.hall_braziers())
    _dark_setup(game, run, boss)
    assert boss.seen() and not boss.lit and boss.submerged
    main, em = _draw(run, boss)
    assert main == {} and em == {}                         # í kafi: ekkert, ekki augu
    # höfuðið uppi og óupplýst: aðeins augnapixlar á emissive
    boss.pattern = "eitur"
    boss.fsm.set_state("recover")
    assert boss.head_up and boss.warning is None
    boss.lit = boss.lit_at(boss.pos)
    assert not boss.lit
    main, em = _draw(run, boss)
    assert main == {}
    from solhvorf.sprites import EXTRA_SPRITES
    eye = pygame.Color(EXTRA_SPRITES["ormur"]["eye"])
    n_eyes = sum(row.count("*") for row in EXTRA_SPRITES["ormur"]["grid"])
    assert 1 <= len(em) <= n_eyes
    assert all(c == (eye.r, eye.g, eye.b) for c in em.values())
    assert all(math.hypot(x - 100, y - 100) <= 16 for x, y in em)
    # upplýst í kafi: skugginn undir ísnum á aðallaginu, ekkert á emissive
    boss.fsm.set_state("idle")
    light_all(run)
    adv(game, run, 2)
    assert boss.lit and boss.submerged
    main, em = _draw(run, boss)
    assert len(main) > 40 and em == {}


def test_all_four_braziers_light_whole_ice(game):
    run, boss = ormur_hall(game)
    _dark_setup(game, run, boss)
    braziers = run.hall_braziers()
    assert len(braziers) == 4
    x, y, w, h = ice_of(run)
    c = Vector2((x + w / 2) * TILE, (y + h / 2) * TILE)
    for b in braziers[:3]:
        b.ignite()
    adv(game, run, 2)
    assert not boss.all_lit() and not boss.lit_at(c)
    braziers[3].ignite()
    adv(game, run, 2)
    assert boss.all_lit() and boss.lit
    assert all(boss.lit_at(((tx + 0.5) * TILE, (ty + 0.5) * TILE))
               for ty in range(y, y + h) for tx in range(x, x + w))
    braziers[0].snuff()
    adv(game, run, 2)
    assert not boss.lit


# ══ Mynstrin ═══════════════════════════════════════
def _warnings(run, boss):
    out = [a for a in run.collision.attacks if a.source is boss and a.phase == "telegraph"]
    if boss.warning is not None:
        out.append(boss.warning)
    return out


def _run_pattern(game, run, boss, pattern, frames, stop_idle=True):
    """Mynstrið þvingað; skilar (högg [(ms, damage)], fjöldi viðvarana í aðdraganda)."""
    vulnerable(run)
    force_pattern(boss, pattern)
    tele = PAT[pattern]["tele"]
    assert tele >= 400
    hits, n_warn, t = [], 0, 0.0
    hp = run.player.hp
    for _ in range(frames):
        run.player.lantern.drain_mult = 0.0
        game.advance_logic([])
        t += STEP_MS
        if boss.fsm.state == "telegraph" and boss.pattern == pattern and t < tele - 1:
            warns = _warnings(run, boss)
            assert warns, (pattern, t)                      # viðvörun allan aðdragandann
            assert all(w.damage == 0 or w.phase == "telegraph" for w in warns)
            n_warn = len(warns)
        if run.player.hp < hp:
            hits.append((t, hp - run.player.hp))
            run.player.hp = run.player.max_hp
            run.player.iframes_ms = 0.0
            hp = run.player.hp
        if stop_idle and boss.fsm.state == "idle" and t > tele:
            break
    return hits, n_warn


def test_kryppur_pattern(game):
    run, boss = ormur_hall(game)
    c = PAT["kryppur"]
    assert (c["tele"], c["active"], c["recover_by_phase"], c["damage"]) == \
        (800, 150, [1800, 1500, 1200], 1)
    center = ice_center(run)
    place(boss, center + Vector2(-60, 0))
    put_player(run, center + Vector2(12, 0))               # á annarri kryppunni (72 px)
    hits, n = _run_pattern(game, run, boss, "kryppur", 400)
    assert n == c["count"][0] == 3
    assert hits and all(d == 1 for _, d in hits) and len(hits) == 1
    assert c["tele"] - STEP_MS <= hits[0][0] <= c["tele"] + c["active"] + STEP_MS
    # fjöldi eftir fasa og hvíldin styttist
    for phase in (2, 3):
        to_phase(game, run, boss, phase)
        protect(run)
        force_pattern(boss, "kryppur")
        adv(game, run, 2)
        assert len(_warnings(run, boss)) == c["count"][phase - 1]
        assert boss.recover_ms == c["recover_by_phase"][phase - 1]
        while boss.fsm.state != "recover":
            adv(game, run)
        assert boss.head_up and boss.pos == boss.hump_line[-1]


def test_eitur_pattern(game):
    run, boss = ormur_hall(game)
    c = PAT["eitur"]
    assert (c["tele"], c["active"], c["recover"], c["damage"]) == (600, 300, 700, 1)
    assert (c["arc"], c["speed"], c["range"]) == (50, 150, 220)
    center = ice_center(run)
    place(boss, center + Vector2(-60, 0))
    put_player(run, center + Vector2(20, 0))
    force_pattern(boss, "eitur")
    adv(game, run, 1)
    assert boss.head_up and boss.warning is not None and boss.warning.shape == "sector"
    hits, n = _run_pattern(game, run, boss, "eitur", 400)
    assert n == 1
    assert hits and all(d == 1 for _, d in hits)
    assert hits[0][0] >= c["tele"] - STEP_MS                 # aðeins eftir aðdragandann
    pools = [z for z in run.zones if z.kind == "eitur" and z.source is boss]
    assert pools
    assert all(z.radius == c["pool_radius"] and z.ms == c["pool_ms"]
               and z.drain == c["pool_drain"] == 6 for z in pools)
    # 5 skot frá 2. fasa
    to_phase(game, run, boss, 2)
    force_pattern(boss, "eitur")
    adv(game, run, 1)
    assert len(boss.eitur_directions()) == c["count"][1] == 5


def test_spordur_pattern(game):
    run, boss = ormur_hall(game)
    c = PAT["spordur"]
    assert (c["tele"], c["active"], c["recover"], c["damage"]) == (600, 200, 800, 2)
    assert (c["arc"], c["range"], c["knockback_px"]) == (160, 60, 30)
    center = ice_center(run)
    place(boss, center)
    put_player(run, center + Vector2(30, 0))
    start = Vector2(run.player.pos)
    hits, n = _run_pattern(game, run, boss, "spordur", 200)
    assert n == 1
    assert hits == [(hits[0][0], 2)]
    assert c["tele"] - STEP_MS <= hits[0][0] <= c["tele"] + c["active"] + STEP_MS
    assert (run.player.pos - boss.pos).length() > (start - boss.pos).length() + 20
    assert boss.submerged                                   # höfuðið ekki uppi


def _vok_px(boss):
    x, y, w, h = boss.vok_rect
    return x * TILE, y * TILE, (x + w) * TILE, (y + h) * TILE


def _overlap(boss, pos, r, px=None):
    """Hve djúpt (px) hringurinn nær inn í vökina (≤ 0: snertir ekki)."""
    x0, y0, x1, y1 = px or _vok_px(boss)
    cx = min(max(pos.x, x0), x1)
    cy = min(max(pos.y, y0), y1)
    d = math.hypot(pos.x - cx, pos.y - cy)
    inside = x0 < pos.x < x1 and y0 < pos.y < y1
    return r + (min(pos.x - x0, x1 - pos.x, pos.y - y0, y1 - pos.y) if inside else -d)


def _open_vok(game, run, boss, place_player):
    to_phase(game, run, boss, 3)
    boss.vok_cd_ms = 0.0
    boss.head_down_ms = 0.0
    put_player(run, place_player)
    vulnerable(run)
    force_pattern(boss, "vok")


def test_vok_pattern(game):
    from solhvorf.world.fov import Fov
    run, boss = ormur_hall(game)
    c = PAT["vok"]
    assert (c["tele"], c["active"], c["recover"], c["damage"]) == (1000, 6000, 600, 1)
    assert tuple(c["tiles"]) == (6, 4) and c["cooldown_ms"] == 10000
    assert "vok" not in CFG["weights"][0] and "vok" not in CFG["weights"][1]
    assert not boss.can_use("vok")                          # 1. fasi
    floor = run.floor
    before = set(floor.blocked)
    tiles_before = [row[:] for row in floor.tiles]
    center = ice_center(run)
    _open_vok(game, run, boss, center)
    hp = run.player.hp
    game.advance_logic([])                                  # tele_vok: fyrsta skrefið
    t = STEP_MS
    while boss.fsm.state == "telegraph":
        assert boss.warning is not None and boss.warning.phase == "telegraph"
        assert set(floor.blocked) == before
        run.player.lantern.drain_mult = 0.0
        hp = run.player.hp
        game.advance_logic([])
        t += STEP_MS
    assert t >= c["tele"] - STEP_MS
    # vökin opnast: Sunna (miðjan í henni) fær 1 damage og er færð út á brúnina
    assert boss.vok_open and boss.head_up and boss.vok_hits == 1
    assert run.player.hp == hp - 1
    x, y, w, h = boss.vok_rect
    tiles = {(tx, ty) for ty in range(y, y + h) for tx in range(x, x + w)}
    assert (w, h) == (6, 4)
    assert all(on_ice(run, ((tx + 0.5) * TILE, (ty + 0.5) * TILE)) for tx, ty in tiles)
    p = run.player
    assert _overlap(boss, p.pos, p.radius) <= 0.05
    assert on_ice(run, p.pos) and not floor.is_wall(*floor.tile_at(p.pos))
    assert floor.tile_at(boss.pos) in tiles and not floor.is_wall(*floor.tile_at(boss.pos))
    # floor.blocked og floor.tiles ósnert; Fov sér reit handan vakarinnar
    assert set(floor.blocked) == before and floor.tiles == tiles_before
    ptx, pty = floor.tile_at(p.pos)
    far = (x + w // 2, y + h) if pty < y else (x + w // 2, y - 1)
    assert far not in tiles
    seen = Fov.compute(floor, ptx, pty, 12)
    assert far in seen and all(t_ in seen for t_ in tiles)
    # ófær í 6000 ms: Sunna gengur beint að miðju vakarinnar og kemst ekki inn
    from solhvorf.scenes.base import key_down, key_up
    key = "w" if pty > y else "s"
    key_down(game, key)
    t0 = run.ctx.time_s
    deepest = 0.0
    px = _vok_px(boss)
    while boss.vok_open:
        protect(run)
        game.advance_logic([])
        if boss.vok_open:                                   # (vatnið lokast í síðasta skrefi)
            deepest = max(deepest, _overlap(boss, p.pos, p.radius, px))
            assert floor.tile_at(p.pos) not in tiles
    key_up(game, key)
    open_ms = (run.ctx.time_s - t0) * 1000.0
    assert c["active"] - 2 * STEP_MS <= open_ms <= c["active"] + 2 * STEP_MS
    assert deepest <= 0.05
    assert set(floor.blocked) == before
    assert not boss.can_use("vok")
    assert boss.vok_cd_ms == pytest.approx(c["cooldown_ms"], abs=2 * STEP_MS)


def test_vok_water_does_not_hurt_after_opening(game):
    run, boss = ormur_hall(game)
    center = ice_center(run)
    x, y, w, h = boss.vok_rect_for(center)
    edge = Vector2(center.x, (y + h) * TILE + 2 * TILE)     # utan vakarinnar við opnun
    _open_vok(game, run, boss, edge)
    while not boss.vok_open:
        game.advance_logic([])
        vulnerable(run)
    assert boss.vok_hits == 0
    hp = run.player.hp
    p = run.player
    for _ in range(120):                                    # ýtt inn í vatnið (2 s)
        p.iframes_ms = 0.0
        p.pos = Vector2(p.pos.x, p.pos.y - 3)
        game.advance_logic([])
        assert _overlap(boss, p.pos, p.radius) <= 0.05
    assert run.player.hp == hp                               # vatnið meiðir ekki


def test_vok_closes_when_boss_dies(game):
    run, boss = ormur_hall(game)
    _open_vok(game, run, boss, ice_center(run))
    while not boss.vok_open:
        adv(game, run)
    run._debug_kill_all()
    assert boss.dead and not boss.vok_open and boss.water_attack() is None


def test_spordur_never_through_wall_or_gate(game):
    run, boss = ormur_hall(game)
    floor = run.floor
    hall = floor.boss_room
    gate = run.boss_gates[0]
    assert gate.closed
    gate_spot = open_tile_center(run, gate.pos, hall)
    gx, gy = floor.tile_at(gate_spot)
    for ty in range(gy - 1, gy + 2):                        # svell við hliðið
        for tx in range(gx - 1, gx + 2):
            if hall.contains_tile(tx, ty) and not floor.is_wall(tx, ty):
                floor.tiles[ty][tx] = T_ICE
    spots = [gate_spot,
             Vector2((hall.x + 0.5) * TILE, (hall.y + 0.5) * TILE),
             Vector2((hall.x + hall.w - 0.5) * TILE, (hall.y + hall.h - 0.5) * TILE)]
    knocks = 0
    slid = 0
    for k in range(200):
        spot = spots[k % len(spots)]
        put_player(run, spot)
        vulnerable(run)
        force_pattern(boss, "spordur")
        adv(game, run, 1, guard=False)
        a = boss.spordur_attack
        assert a is not None
        # upptök geirans rétt innan við Sunnu (á ská inn í salinn), stefnan að henni
        inward = (Vector2(hall.center_px()) - spot).normalize()
        a.origin = Vector2(spot + inward * 24)
        d = spot - a.origin
        a.direction_deg = math.degrees(math.atan2(d.y, d.x))
        for _ in range(int((600 + 200 + 800) / STEP_MS)):
            run.player.lantern.drain_mult = 0.0
            game.advance_logic([])
            t = floor.tile_at(run.player.pos)
            assert hall.contains_tile(*t), (k, run.player.pos)
            assert not floor.is_wall(*t), (k, run.player.pos)
            if boss.fsm.state != "telegraph" and boss.pattern != "spordur":
                break
        if boss.spordur_knocked or a.resolved:
            knocks += 1
            if run.player.on_ice():
                slid += 1
        run.player.hp = run.player.max_hp
        boss.fsm.set_state("idle")
    assert knocks > 100 and slid > 0


# ══ Fasar, höfuðið, ambient ════════════════════════
def _head_up_now(game, run, boss):
    force_pattern(boss, "eitur")
    adv(game, run, 1)
    assert boss.head_up


def test_phases_at_60_and_25_percent(game):
    run, boss = ormur_hall(game)
    t2, t3 = boss.thresholds()
    assert (t2, t3) == (int(CFG["hp"] * CFG["thresholds"][0]),
                        int(CFG["hp"] * CFG["thresholds"][1])) == (690, 287)
    boss.hp = t2 + 2
    adv(game, run, 10)
    assert boss.phase == 1
    _head_up_now(game, run, boss)
    run.collision.deal_damage(boss, 2, source=run.player)
    assert boss.hp == t2
    adv(game, run, 300)
    assert boss.phase == 2
    boss.hp = t3 + 2
    _head_up_now(game, run, boss)
    run.collision.deal_damage(boss, 2, source=run.player)
    adv(game, run, 300)
    assert boss.phase == 3
    assert boss.speed == pytest.approx(CFG["speed"] * CFG["speed_mult"][2] * boss.dark_mult)


def test_head_up_at_least_every_8_s(game):
    run, boss = ormur_hall(game)
    worst = {}
    for phase in (1, 2, 3):
        if phase > 1:
            to_phase(game, run, boss, phase)
        gap = 0.0
        top = 0.0
        ups = 0
        was = boss.head_up
        for i in range(int(120_000 / STEP_MS)):
            protect(run)
            if i % 1200 == 600:
                put_player(run, far_corner(run)[(i // 1200) % 4])
            game.advance_logic([])
            if boss.fsm.state in ("intro", "transition"):
                gap = 0.0
                continue
            if boss.head_up:
                if not was:
                    ups += 1
                gap = 0.0
            else:
                gap += STEP_MS
                top = max(top, gap)
            was = boss.head_up
        assert boss.phase == phase and not boss.dead
        assert ups >= 15, (phase, ups)
        assert top <= HEAD_GAP_MAX_MS, (phase, top)
        worst[phase] = top
    print(f"\n[V35] lengsta bil (ms) milli þess sem höfuðið er uppi: {worst}")


def test_ambient_unchanged_in_ormur_hall(game):
    run, boss = ormur_hall(game, skip=False)
    for _ in range(int(CFG["intro_ms"] / STEP_MS) + 60):
        assert run.ambient_mult() == 1.0
        adv(game, run)
    assert boss.fsm.state != "intro"
    for _ in range(300):
        assert run.ambient_mult() == 1.0
        adv(game, run)


# ══ Val varabossa ══════════════════════════════════
def _fake(defeated, history=True, fresh=()):
    save = {"meta": {"bosses_defeated": dict(defeated), "unlocks_next": list(fresh)},
            "run_history": [{"result": "death"}] if history else []}
    return SimpleNamespace(save_data=save, gating=None)


def _share(game, n=4000, floor=2):
    from solhvorf.world import boss_select
    hits = sum(1 for s in range(n)
               if boss_select.select(game, SimpleNamespace(seed=s), floor) == BID)
    return hits / n


def test_selection_needs_jolakottur_defeated(capsys):
    from solhvorf import content
    from solhvorf.meta.save import default_save
    from solhvorf.world import boss_select
    assert boss_select.alternates(2) == [BID] and CFG["alt_floor"] == 2
    assert boss_select.original(2) == "jolakottur"
    assert content.REGISTRY.unlocks[("boss", BID)] == "new_clothes"
    new = SimpleNamespace(save_data=default_save(), gating=None)
    assert _share(new) == 0.0                                # ný vistun: alltaf Kötturinn
    assert _share(_fake({"jolakottur": 0, "ormur": 5})) == 0.0
    assert _share(_fake({"jolakottur": 3}, history=False)) == 0.0   # án fjölbreytni
    even = _share(_fake({"jolakottur": 1, "ormur": 1}))
    assert abs(even - 0.5) <= 0.05
    favored = _share(_fake({"jolakottur": 2, "ormur": 0}))
    assert abs(favored - 0.65) <= 0.05
    other = _share(_fake({"jolakottur": 1, "ormur": 4}))
    assert abs(other - 0.35) <= 0.05
    # 1. hæð óbreytt: Ormurinn kemur aldrei þar
    assert _share(_fake({"natttroll": 1, "jolakottur": 1}), floor=1) == 0.0
    # þvingaður
    assert boss_select.select(new, SimpleNamespace(seed=1, forced_boss={2: BID}), 2) == BID
    with capsys.disabled():
        print(f"\n[V35] val yfir 4000 seeds: jafnt {even:.4f}, Ormurinn sjaldnar "
              f"{favored:.4f}, Kötturinn sjaldnar {other:.4f}")


def test_selection_gating_locked_never():
    from solhvorf.game import Game
    from solhvorf.meta.unlocks import gate_of, key_of
    g = Game(headless=True, save_path=None, audio=False, gating=True)
    try:
        g.save_data["run_history"].append({"result": "death"})
        g.save_data["meta"]["bosses_defeated"].update(jolakottur=1, ormur=0)
        assert not gate_of(g).is_open("boss", BID)
        assert _share(g, n=500) == 0.0
        g.save_data["meta"].setdefault("unlocks", []).append(key_of("boss", BID))
        assert gate_of(g).is_open("boss", BID)
        assert abs(_share(g, n=2000) - 0.65) <= 0.05
    finally:
        g.close()


def test_show_jolakottur_inactive_and_show_ormur_active(game):
    run, boss = ormur_hall(game)
    cat = run.addons.get("show_jolakottur")
    assert cat is not None and not cat.on
    show = run.addons.get("show_ormur")
    assert show is not None and show.active and show.floor_ok()


def test_show_ormur_inactive_elsewhere(game):
    from solhvorf.scenes.base import boss_hall
    run, boss = boss_hall(game, biome=2)
    assert boss.boss_id == "jolakottur"
    show = run.addons.get("show_ormur")
    assert show is not None and not show.active and not show.floor_ok()
    surf = _layer((640, 360), True)
    show.draw_floor(surf, (0, 0), 1.0)
    show.draw_over(surf, (0, 0), 1.0)
    show.draw_emissive(surf, (0, 0), 1.0)
    assert _pixels(surf, True) == {}


# ══ Vistun, nafn, spjald, silfur ═══════════════════
def test_default_save_has_ormur_key():
    from solhvorf.meta.save import deep_merge, default_save
    d = default_save()
    assert d["meta"]["bosses_defeated"][BID] == 0
    merged = deep_merge(default_save(), {"meta": {"bosses_defeated": {"jolakottur": 2}}})
    assert merged["meta"]["bosses_defeated"] == {**d["meta"]["bosses_defeated"],
                                                 "jolakottur": 2}


def test_boss_name_in_hud_and_card(game, monkeypatch):
    from solhvorf.states import game_over
    from solhvorf.states import run as run_mod
    from solhvorf.ui.layout import HUD
    assert strings.ENEMY_NAMES[BID] == NAME
    run, boss = ormur_hall(game, skip=False)
    texts = []
    real = run_mod.draw_text
    monkeypatch.setattr(run_mod, "draw_text",
                        lambda surf, assets, text, *a, **k: (texts.append(text),
                                                             real(surf, assets, text, *a, **k))[1])
    for _ in range(400):
        protect(run)
        game.step_frame(FIXED_DT, [])
        if run.boss_card_visible():
            break
    game.step_frame(FIXED_DT, [])
    assert NAME in texts
    assert run.hud.boss_title() == "LAGARFLJÓTSORMURINN · 1. fasi"
    font = game.assets.font(HUD["banner"]["size"])
    for text in (NAME, "LAGARFLJÓTSORMURINN · 3. fasi"):
        assert font.size(text)[0] <= 648, (text, font.size(text)[0])
    tip = game_over.death_tip({"killed_by": BID, "killer_lit": False})
    assert NAME in tip


def test_ormur_has_card_and_amma_lines(game):
    from solhvorf import guide
    from solhvorf.guide.card import card_fits
    text = guide.card_text(f"b:{BID}")
    assert text == {"title": "Lagarfljótsormurinn",
                    "line": "Hann syndir undir ísnum og sést aðeins þar sem ljós fellur. "
                            "Sláðu höfuðið þegar það kemur upp."}
    assert card_fits(game.assets, text["title"], text["line"])
    amma = strings.AMMA_LINES
    assert amma["fall_ormur"] == ("Ormurinn liggur aftur bundinn við botninn. Fljótið er "
                                  "kyrrt í nótt.")
    assert tuple(amma["killed_by:ormur"]) == (
        "Ormurinn syndir undir ísnum. Þú sérð skuggann af honum aðeins þar sem ljós fellur.",
        "Kveiktu eldana fjóra við Fljótið. Þá sérðu hvar höfuðið kemur upp.")


def test_drops_floor_two_silver_once(game):
    run, boss = ormur_hall(game)
    drops = []
    real = run.spawn_pickup
    run.spawn_pickup = lambda kind, pos, amount: (drops.append((kind, amount)),
                                                  real(kind, pos, amount))[1]
    run._debug_kill_all()
    for _ in range(1200):
        if run.boss is None:
            break
        adv(game, run)
    assert [d for d in drops if d[0] == "silver"] == [("silver", SILVER["boss"][1])]
    assert BID in run.ctx.bosses_defeated
    assert run.stairs() is not None


def test_numbers_and_rules():
    assert (CFG["hp"], CFG["radius"], CFG["speed"]) == (1150, 12, 70)
    assert tuple(CFG["thresholds"]) == (0.6, 0.25)
    assert (CFG["intro_ms"], CFG["transition_ms"], CFG["death_ms"]) == (3600, 1500, 2500)
    assert CFG["weights"] == [{"kryppur": 4, "eitur": 3, "spordur": 3},
                              {"kryppur": 4, "eitur": 3, "spordur": 3},
                              {"kryppur": 4, "eitur": 3, "spordur": 3, "vok": 2}]
    from solhvorf.config import HALL_BARREL_S
    assert HALL_BARREL_S[BID] == 30
    for p in PAT.values():
        assert p["damage"] in (1, 2) and p["tele"] >= 400
