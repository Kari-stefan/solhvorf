"""v3 · V29 (PLAN-V3.md, V29): sex nýjar verur og óvættaval.

Reglurnar eru prófaðar á ALVÖRU hæð í ALVÖRU bardagaherbergi (hurðirnar læstar,
WaveDirector virkur; bylgjunum er hent svo reglan ein sé prófuð). Stillanlegar tölur
koma úr `config.ENEMIES[id]`, `config.WAVES["pools"]` og `config.ROTATION` (ekki
bókstafir); aðeins reglurnar (1 eða 2 damage, viðvörun ≥ 400 ms) eru bókstafir.
"""

import itertools
import math
from types import SimpleNamespace

import pygame
import pytest
from pygame.math import Vector2

from solhvorf import config, content, guide, strings
from solhvorf.addons import v29_verur as addon_mod
from solhvorf.config import ENEMIES, FIXED_DT, TILE, WAVES
from solhvorf.content import Registry
from solhvorf.content.packs import v29_verur as pack
from solhvorf.entities.enemies import ENEMY_CLASSES
from solhvorf.guide.card import card_fits
from solhvorf.meta import unlocks as U
from solhvorf.scenes import _new_game
from solhvorf.scenes.base import (begin_fight, braziers_in, hurt, new_run, open_tile_center,
                                  protect, put_player, room_of, set_oil, step, veteran)
from solhvorf.world import rotation as R
from solhvorf.world.floor import T_CRACK

content.ensure_loaded()

NEW = ("afturganga", "hverafugl", "svipur", "skeljaskrimsli", "bjugnakraekir", "skyrgamur")
FLOOR_OF = {"afturganga": 1, "hverafugl": 1, "svipur": 2, "skeljaskrimsli": 2,
            "bjugnakraekir": 3, "skyrgamur": 3}
STEP_MS = FIXED_DT * 1000.0
MIN_WARN_MS = 400
ROT = config.ROTATION

# Textar aðallotunnar (tools/v3/efni_V29.md), orðréttir.
EFNI_CARDS = {
    "afturganga": ("Afturganga",
                   "Hún rís aftur í myrkri. Felldu hana í ljósi eldstæðis eða Blossa."),
    "hverafugl": ("Hverafugl",
                  "Hann kemur upp úr glóandi sprungum og spýr. Sláðu meðan hann er uppi."),
    "svipur": ("Svipur",
               "Hann hverfur og birtist við hlið þér með höggi. Sláðu meðan hann sést."),
    "skeljaskrimsli": ("Skeljaskrímsli",
                       "Skelin ver það að framan. Komdu aftan að því eða vankaðu það "
                       "með Blossa."),
    "bjugnakraekir": ("Bjúgnakrækir",
                      "Hann hangir í rjáfrinu og lætur sig falla. Forðastu skuggann og "
                      "sláðu svo."),
    "skyrgamur": ("Skyrgámur", "Hann kastar skyri sem hægir á þér. Stattu ekki í pollinum."),
}
EFNI_NAMES = ("Afturganga", "Hverafugl", "Svipur", "Skeljaskrímsli", "Bjúgnakrækir",
              "Skyrgámur")


# ══ Hjálparföll ═══════════════════════════════════
def _steps(ms):
    return int(math.ceil(ms / STEP_MS)) + 2


def _game(history=0, gating=None):
    if gating is None:
        game = _new_game()
    else:
        from solhvorf.game import Game
        game = Game(headless=True, save_path=None, audio=False, gating=gating)
    veteran(game, achievements=gating is None)
    game.save_data["run_history"] = [{"result": "death"} for _ in range(history)]
    return game


def _open_tiles(run, room):
    floor = run.floor
    return [t for t in room.interior_tiles()
            if floor.is_floor_tile(*t) and not floor.is_wall(*t)]


def _center(t):
    return Vector2((t[0] + 0.5) * TILE, (t[1] + 0.5) * TILE)


def _cracks(run, room):
    f = run.floor
    return [(x, y) for x, y in room.interior_tiles() if f.tiles[y][x] == T_CRACK]


def _fight(game, biome, room=None, seed=None):
    """Alvöru bardagi: Sunna gengur inn í bardagaherbergi, hurðirnar læsast; bylgjunum
    er hent. Skilar (run, room, director)."""
    kw = {} if seed is None else {"seed": seed}
    run = new_run(game, biome=biome, **kw)
    room = room if room is not None else room_of(run, "combat")
    if callable(room):
        room = room(run)
    director = begin_fight(game, run, room)
    assert director.active and run._fight_room is room
    assert all(g.closed for g in run.room_gates[room.index])
    for e in director.enemies:
        e.alive = False
    director.enemies = []
    return run, room, director


def _add(run, eid, pos, room, director):
    e = run.spawn_enemy(eid, open_tile_center(run, pos, room))
    run._flush_spawn_queue()
    director.enemies.append(e)
    return e


def _spot(run, room, dist):
    """Opið tile í herberginu, í sjónlínu Sunnu, sem næst `dist` px frá henni."""
    from solhvorf.combat.collision import has_los
    p = run.player.pos
    tiles = [_center(t) for t in _open_tiles(run, room)]
    seen = [c for c in tiles if has_los(run.floor.is_wall, c, p)] or tiles
    return min(seen, key=lambda c: (abs((c - p).length() - dist), c.x, c.y))


def _crack_fight(game, min_cracks=3):
    for seed in range(1, 60):
        run = new_run(game, biome=1, seed=seed)
        rooms = [r for r in run.floor.rooms if r.type == "combat"
                 and len(_cracks(run, r)) >= min_cracks]
        if rooms:
            return _fight(game, 1, room=lambda r, i=rooms[0].index: room_of(r, "combat",
                                                                             index=i),
                          seed=seed)
    raise AssertionError("ekkert herbergi með sprungum")


def _addon(run):
    a = run.addons.get("v29_verur")
    assert a is not None
    return a


# ══ Skráning ══════════════════════════════════════
def test_new_creatures_registered_in_pools_with_weights():
    for eid in NEW:
        assert ENEMY_CLASSES[eid].__name__ == ENEMIES[eid]["cls"]
        assert WAVES["pools"][FLOOR_OF[eid]][eid] == pack.WEIGHTS[eid]
        assert WAVES["caps"][eid] == pack.CAPS[eid]
        for floor, pool in WAVES["pools"].items():
            if floor != FLOOR_OF[eid]:
                assert eid not in pool
    pool1 = WAVES["pools"][1]
    top = max(pool1.values())
    assert pool1["draugur"] == top and list(pool1.values()).count(top) == 1
    assert [strings.ENEMY_NAMES[e] for e in NEW] == list(EFNI_NAMES)


def test_every_new_creature_has_card():
    game = _new_game()
    try:
        for eid in NEW:
            title, line = EFNI_CARDS[eid]
            assert content.REGISTRY.cards[("enemy", eid)] == (title, line)
            assert guide.card_text(f"e:{eid}") == {"title": title, "line": line}
            assert card_fits(game.assets, title, line), eid
    finally:
        game.close()


def test_caps_written_and_existing_key_raises():
    def targets(caps):
        return SimpleNamespace(
            config=SimpleNamespace(ENEMIES={}, WAVES={"pools": {1: {}, 2: {}, 3: {}},
                                                      "caps": caps}),
            strings=SimpleNamespace(ENEMY_NAMES={}),
            sprites=SimpleNamespace(SPRITES={}, EXTRA_SPRITES={}),
            enemies=SimpleNamespace(ENEMY_CLASSES={}),
            anim=SimpleNamespace(STYLES={}))
    t = targets({})
    pack.register(Registry(targets=t))
    assert t.config.WAVES["caps"] == pack.CAPS
    assert t.config.ROTATION == R.ROTATION == pack.ROTATION == config.ROTATION
    for eid in NEW:
        assert t.config.WAVES["pools"][FLOOR_OF[eid]][eid] == pack.WEIGHTS[eid]
    t2 = targets({"svipur": 9})
    reg = Registry(targets=t2)
    with pytest.raises(ValueError):
        pack.register(reg)
    assert t2.config.ENEMIES == {} and t2.config.WAVES["caps"] == {"svipur": 9}
    assert reg.entries == []


# ══ Reglur hönnunarinnar ══════════════════════════
def _player_damage_keys(d):
    return [k for k in d if (k == "damage" or k.endswith("_damage"))
            and not k.startswith("enemy_") and "mult" not in k]


@pytest.mark.parametrize("eid", NEW)
def test_new_creatures_damage_1_or_2_and_warn_400(eid):
    cfg = ENEMIES[eid]
    keys = _player_damage_keys(cfg)
    assert "damage" in keys
    for k in keys:
        assert cfg[k] in (1, 2), (eid, k)
    warns = [(k, v) for k, v in cfg.items()
             if "windup" in k or "telegraph" in k or k == "warn" or k.endswith("warn_ms")]
    assert any(k == "windup_ms" for k, _ in warns)
    for k, v in warns:
        assert v >= MIN_WARN_MS, (eid, k, v)


# ══ Afturganga ════════════════════════════════════
def test_afturganga_rises_in_dark_but_not_by_hearth():
    cfg = ENEMIES["afturganga"]
    game = _game()
    try:
        # Í myrkri (lampinn telur ekki): rís einu sinni með hálft líf.
        run, room, d = _fight(game, 1)
        for b in run.braziers:
            b.snuff()
        e = _add(run, "afturganga", _spot(run, room, 24), room, d)
        step(game, 2)
        assert e.lit                                    # lampaljós ...
        assert not run.lightmap.is_lit(e.pos, kinds=("flare", "brazier"))
        hurt(e, run, e.hp)
        assert e.in_grave and not e.dead and e.alive and e.invulnerable
        hurt(e, run, 5)
        assert e.hp == 0 and not e.dead
        assert d.active                                 # bardaginn heldur áfram
        rose_at = None
        for i in range(_steps(cfg["rise_ms"]) + 30):     # + hit stop
            step(game)
            protect(run)
            if not e.in_grave:
                rose_at = (i + 1) * STEP_MS
                break
        assert rose_at is not None and rose_at >= cfg["rise_ms"] - STEP_MS
        assert e.risen and e.hp == max(1, round(e.max_hp * cfg["rise_hp_frac"]))
        hurt(e, run, e.hp)
        assert e.dead and not e.in_grave                # rís aðeins einu sinni
        game.close()

        # Í ljósi eldstæðis: rís ekki.
        game = _game()
        run = new_run(game, biome=1)
        room = next(r for r in run.floor.rooms if r.type == "combat" and braziers_in(run, r))
        run, room, d = _fight(game, 1, room=lambda r, i=room.index: room_of(r, "combat",
                                                                             index=i))
        b = braziers_in(run, room)[0]
        b.ignite()
        step(game, 80)
        protect(run)
        lit = [c for c in (_center(t) for t in _open_tiles(run, room))
               if run.lightmap.is_lit(c, kinds=("brazier",))]
        assert lit
        e = _add(run, "afturganga", min(lit, key=lambda c: ((c - b.pos).length(), c.x, c.y)),
                 room, d)
        step(game)
        assert e.hearth_lit()
        hurt(e, run, e.hp)
        assert e.dead and not e.in_grave

        # Í ljósi Blossa: rís ekki.
        for br in run.braziers:
            br.snuff()
        e2 = _add(run, "afturganga", _spot(run, room, 40), room, d)
        step(game, 2)
        run._on_flare_used(pos=Vector2(e2.pos))
        step(game)
        assert e2.hearth_lit()
        hurt(e2, run, e2.hp)
        assert e2.dead and not e2.in_grave
    finally:
        game.close()


# ══ Hverafugl ═════════════════════════════════════
def test_hverafugl_only_in_cracks_and_never_outside_room():
    cfg = ENEMIES["hverafugl"]
    game = _game()
    try:
        run, room, d = _crack_fight(game)
        cracks = set(_cracks(run, room))
        e = _add(run, "hverafugl", room.center_px(), room, d)
        assert e.crack in cracks
        used = set()
        dives = 0
        was_under = False
        for _ in range(_steps(3 * cfg["dive_every_ms"])):
            step(game)
            protect(run)
            t = run.floor.tile_at(e.pos)
            assert t in cracks and room.contains_tile(*t)
            if e.under:
                assert e.invulnerable
                hp = e.hp
                hurt(e, run, 3)
                assert e.hp == hp
            elif was_under:
                dives += 1
                used.add(e.crack)
                dist = (e.pos - run.player.pos).length()
                near = [c for c in cracks if c != e.crack
                        and cfg["surface_min_px"] <= (_center(c) - run.player.pos).length()
                        <= cfg["surface_px"]]
                if near:
                    assert dist <= cfg["surface_px"] + 1e-6
            was_under = e.under
        assert dives >= 2 and len(used) >= 2
        hp = e.hp
        if not e.under:
            hurt(e, run, 3)
            assert e.hp == hp - 3
    finally:
        game.close()


def test_hverafugl_room_rule_needs_two_cracks():
    cfg = ENEMIES["hverafugl"]
    cls = ENEMY_CLASSES["hverafugl"]
    game = _game()
    try:
        run = new_run(game, biome=1)
        a = _addon(run)
        floor = run.floor
        seen = {True: 0, False: 0}
        for room in floor.rooms:
            ok = len(_cracks(run, room)) >= cfg["min_cracks"]
            assert cls.can_spawn_in(room, floor) is ok
            run._fight_room = room
            pool = a.modify_stat("fight_pool", dict(WAVES["pools"][1]))
            assert ("hverafugl" in pool) is ok
            seen[ok] += 1
        run._fight_room = None
        assert a.modify_stat("fight_pool", dict(WAVES["pools"][1])) == WAVES["pools"][1]
        assert seen[True] > 0
    finally:
        game.close()


# ══ Svipur ════════════════════════════════════════
def test_svipur_hurt_only_while_shown():
    cfg = ENEMIES["svipur"]
    lo, hi = cfg["appear_px"]
    game = _game()
    try:
        run, room, d = _fight(game, 2)
        e = _add(run, "svipur", _spot(run, room, 60), room, d)
        for _ in range(60):
            step(game)
            protect(run)
            if e.fsm.state == "shown":
                break
        assert e.fsm.state == "shown" and not e.invulnerable
        hp = e.hp
        hurt(e, run, 2)
        assert e.hp == hp - 2
        appeared = 0
        was_gone = False
        for _ in range(_steps(2 * (cfg["shown_ms"] + cfg["gone_ms"]))):
            step(game)
            protect(run)
            if e.gone:
                assert e.invulnerable
                hp = e.hp
                hurt(e, run, 2)
                assert e.hp == hp
                main = pygame.Surface(config.VIEW)
                main.fill((0, 0, 0))
                cam = run.camera.offset(1.0)
                e.draw(main, cam, 1.0)
                e.draw_emissive(main, cam, 1.0)
                assert pygame.mask.from_threshold(main, (0, 0, 0), (1, 1, 1, 255)).count() \
                    == config.VIEW[0] * config.VIEW[1]
            elif was_gone:
                appeared += 1
                dist = (e.pos - run.player.pos).length()
                assert lo - 1e-6 <= dist <= hi + 1e-6
                assert room.contains_tile(*run.floor.tile_at(e.pos))
                assert e.fsm.state == "windup"
                step(game)                      # formið verður til í fyrstu uppfærslu
                protect(run)
                assert e.attack is not None and e.attack.phase == "telegraph"
                assert e.attack.shape == "circle" and e.attack.radius == cfg["hit_range"]
                assert e.attack.center == e.pos
            was_gone = e.gone
        assert appeared >= 1
    finally:
        game.close()


# ══ Skeljaskrímsli ════════════════════════════════
def test_skeljaskrimsli_front_1_back_and_flare_full():
    cfg = ENEMIES["skeljaskrimsli"]
    game = _game()
    try:
        run, room, d = _fight(game, 2)
        e = _add(run, "skeljaskrimsli", room.center_px(), room, d)
        e.fsm.add("hold", update=lambda dt: None)
        e.fsm.set_state("hold")
        e.heading = Vector2(1, 0)
        deal = run.collision.deal_damage

        def at(deg, r=30):
            a = math.radians(deg)
            put_player(run, e.pos + Vector2(math.cos(a), math.sin(a)) * r)
            protect(run)

        back = float(cfg["back_deg"])
        cases = [(0, True), (45, True), (180 - back - 5, True), (180 - back + 5, False),
                 (180, False), (-(180 - back + 5), False)]
        for deg, front in cases:
            at(deg)
            hp = e.hp
            amount = deal(e, 10, source=run.player)
            if front:
                assert amount == cfg["front_hit"] and e.hp == hp - cfg["front_hit"], deg
            else:
                assert amount == 10 and e.hp == hp - 10, deg
        e.max_hp = e.hp = 500
        at(0)
        assert deal(e, 10, source=run.player, crit=True) == cfg["front_hit"]
        e.on_flare()
        assert e.stunned and e.flare_stunned
        hp = e.hp
        assert deal(e, 10, source=run.player) == 10 and e.hp == hp - 10
    finally:
        game.close()


# ══ Bjúgnakrækir ══════════════════════════════════
def test_bjugnakraekir_untouchable_aloft():
    cfg = ENEMIES["bjugnakraekir"]
    game = _game()
    try:
        run, room, d = _fight(game, 3)
        e = _add(run, "bjugnakraekir", _spot(run, room, 70), room, d)
        start = (e.pos - run.player.pos).length()
        hit_down = False
        moved_closer = False
        for _ in range(_steps(cfg["hang_ms"] + cfg["windup_ms"] + cfg["down_ms"])):
            step(game)
            protect(run)
            assert room.contains_tile(*run.floor.tile_at(e.pos))
            if e.fsm.state == "hang" and (e.pos - run.player.pos).length() < start - 10:
                moved_closer = True
            hp = e.hp
            if e.aloft:
                hurt(e, run, 1)
                assert e.invulnerable and e.hp == hp
                e.on_flare()
                assert not e.stunned
            elif e.fsm.state == "down" and not hit_down:    # (hit stop: eitt högg)
                hurt(e, run, 1)
                assert e.hp == hp - 1
                hit_down = True
        assert moved_closer and hit_down
    finally:
        game.close()


# ══ Skyrgámur ═════════════════════════════════════
def test_skyrgamur_puddle_slows_35():
    cfg = ENEMIES["skyrgamur"]
    game = _game()
    try:
        run, room, d = _fight(game, 3)
        e = _add(run, "skyrgamur", _spot(run, room, 100), room, d)
        zone = None
        for _ in range(400):
            step(game)
            protect(run)
            zone = next((z for z in run.zones if z.kind == "skyr" and z.alive), None)
            if zone is not None:
                break
        assert zone is not None
        assert zone.radius == cfg["puddle_r"] and zone.ms == cfg["puddle_ms"]
        put_player(run, zone.pos)
        protect(run)
        step(game)
        assert run.player.slow_mult == pytest.approx(1.0 - cfg["puddle_slow"])
        put_player(run, zone.pos + Vector2(cfg["puddle_r"] + 20, 0))
        for _ in range(30):
            step(game)
        assert run.player.slow_mult == pytest.approx(1.0)
        assert e.alive
    finally:
        game.close()


# ══ Teikning í myrkri ═════════════════════════════
def _black(surf):
    return pygame.mask.from_threshold(surf, (0, 0, 0), (1, 1, 1, 255)).count()


@pytest.mark.parametrize("eid", NEW)
def test_unlit_new_creatures_draw_only_eyes(eid):
    from solhvorf.render.assets import sprite_data
    game = _new_game()
    try:
        biome = FLOOR_OF[eid]
        run = new_run(game, biome=biome)
        protect(run)
        set_oil(run, 1)
        start = run.floor.start_room
        for b in run.braziers:
            b.snuff()
        p = run.player.pos
        spot = None
        for t in _open_tiles(run, start):
            c = _center(t)
            if (60 <= (c - p).length() <= 150 and run.floor.tile_at(c) in run.visible
                    and not run.lightmap.is_lit(c)):
                spot = c
                break
        assert spot is not None
        e = ENEMY_CLASSES[eid](run, spot, biome_index=biome)
        if eid == "hverafugl":
            e.crack = None
            e.pos = Vector2(spot)
        run.spawn_queue.append(e)
        run._flush_spawn_queue()
        e.fsm.add("hold", update=lambda dt: None)
        e.fsm.set_state("hang" if eid == "bjugnakraekir" else "hold")
        step(game, 2)
        run._update_sight()
        assert not e.lit and e.seen(), eid
        n = config.VIEW[0] * config.VIEW[1]
        cam = run.camera.offset(1.0)
        eye = pygame.Color(sprite_data(eid)["eye"])

        def check(nothing=False):
            main = pygame.Surface(config.VIEW)
            main.fill((0, 0, 0))
            e.draw(main, cam, 1.0)
            assert _black(main) == n, eid
            em = pygame.Surface(config.VIEW)
            em.fill((0, 0, 0))
            e.draw_emissive(em, cam, 1.0)
            eyes = pygame.mask.from_threshold(em, (eye.r, eye.g, eye.b), (1, 1, 1, 255)).count()
            if nothing:
                assert _black(em) == n, eid
            else:
                assert eyes > 0 and n - _black(em) == eyes, eid

        check()
        if eid == "hverafugl":
            e.fsm.set_state("under")
            check(nothing=True)
        if eid == "svipur":
            e.fsm.set_state("gone")
            check(nothing=True)
        if eid == "afturganga":
            e.die()
            assert e.in_grave
            check(nothing=True)
    finally:
        game.close()


# ══ Herbergisreglan V01 ═══════════════════════════
@pytest.mark.parametrize("eid", NEW)
def test_no_creature_leaves_room(eid):
    game = _game()
    try:
        if eid == "hverafugl":
            run, room, d = _crack_fight(game)
        else:
            run, room, d = _fight(game, FLOOR_OF[eid])
        e = _add(run, eid, _spot(run, room, 50), room, d)
        tiles = _open_tiles(run, room)
        corners = [min(tiles, key=lambda t, s=s: (s[0] * t[0] + s[1] * t[1], t))
                   for s in ((1, 1), (-1, -1), (1, -1), (-1, 1))]
        for i in range(600):
            if i % 150 == 0:
                put_player(run, _center(corners[(i // 150) % 4]))
            step(game)
            protect(run)
            if e.alive and not e.dead:
                assert room.contains_tile(*run.floor.tile_at(e.pos)), (eid, i)
    finally:
        game.close()


# ══ Óvættavalið ═══════════════════════════════════
def test_rotation_signature_always_and_sizes():
    restricted = addon_mod.restricted_ids()
    assert restricted == ("hverafugl",)
    sizes = {f: 1 + ROT["others"][f] for f in (1, 2, 3)}
    combos = {f: set() for f in (1, 2, 3)}
    for seed in range(5000):
        ch = R.choose(seed, restricted=restricted)
        for f in (1, 2, 3):
            ids = ch[f]
            assert len(ids) == sizes[f], (seed, f, ids)
            assert ROT["signature"][f] in ids
            assert set(ids) <= set(WAVES["pools"][f])
            assert R.selection_ok(ids, f, restricted)
            combos[f].add(ids)
    for f in (1, 2, 3):
        others = len(WAVES["pools"][f]) - 1
        assert len(combos[f]) >= math.comb(others, ROT["others"][f]) - 1
    # sama seed gefur sama úrval
    assert R.choose(123, restricted=restricted) == R.choose(123, restricted=restricted)


def test_rotation_budgets_spent_exactly_by_plan_waves():
    """Úrvalið getur eytt hverju budget: leiðin sem selection_ok fann er raunveruleg
    (plan_waves með slembiröð nær 0 í mörgum tilvikum og fer aldrei yfir)."""
    import random
    from solhvorf.world.spawner import plan_waves
    for seed in range(40):
        ch = R.choose(seed, restricted=("hverafugl",))
        for f in (1, 2, 3):
            pool = {e: w for e, w in WAVES["pools"][f].items() if e in ch[f]}
            for b in WAVES["budgets"][f]:
                for rs in range(5):
                    waves = plan_waves(b, pool, WAVES["caps"], random.Random(rs))
                    spent = sum(ENEMIES[e]["threat"] / ENEMIES[e].get("group", 1)
                                for w in waves for e in w)
                    assert spent <= b + 1e-9
                assert R.spends_exactly(ch[f], b)


def test_rotation_off_on_new_save():
    game = _game(history=0)
    try:
        for biome in (1, 2, 3):
            run, room, d = _fight(game, biome)
            a = _addon(run)
            assert not a.active() and a.shown == []
            want = {e: w for e, w in WAVES["pools"][biome].items()
                    if addon_mod.room_allows(e, room, run.floor)}
            assert d.pool == want
            assert run.fight_pool() == WAVES["pools"][biome]
    finally:
        game.close()


def test_rotation_on_after_one_run_and_banner():
    game = _game(history=1)
    try:
        from solhvorf.ui.layout import HUD
        hud_w = game.assets.font(HUD["banner"]["size"])
        for biome in (1, 2, 3):
            run, room, d = _fight(game, biome)
            a = _addon(run)
            assert a.active()
            chosen = a.selection()[biome]
            assert chosen == R.choose(run.ctx.seed, restricted=("hverafugl",))[biome]
            want = {e for e in chosen if addon_mod.room_allows(e, room, run.floor)}
            assert set(d.pool) == want
            assert a.shown and a.shown[-1] == a.banner_for(biome)
            text = a.shown[-1]
            assert text.startswith("Á kreiki: ")           # ── samsetning bylgju 6 (A1) ──
            assert hud_w.size(text)[0] <= addon_mod.BANNER_MAX_W == 648
            names = [strings.ENEMY_NAMES[e] for e in chosen if e != ROT["signature"][biome]]
            body = text[len("Á kreiki: "):]
            if body.endswith(" o.fl."):
                shown = body[:-len(" o.fl.")].split(", ")
                assert " og " not in body and 1 <= len(shown) < len(names)
                assert shown == names[:len(shown)]
            else:
                assert body == ", ".join(names[:-1]) + " og " + names[-1]
            assert strings.ENEMY_NAMES[ROT["signature"][biome]] not in body
    finally:
        game.close()


def test_banner_text_format_and_shortening():
    text = strings.ROTATION
    # ── samsetning bylgju 6 (V29 A1): forskeytið „Á kreiki: “ (var „Á kreiki í nótt: “) ──
    assert R.banner_text(["A"], text) == "Á kreiki: A"
    assert R.banner_text(["A", "B", "C"], text) == "Á kreiki: A, B og C"
    assert R.banner_text(["A", "B", "Ccccc"], text, fits=lambda t: len(t) <= 21) == \
        "Á kreiki: A, B o.fl."
    assert R.banner_text(["Aaaa", "B"], text, fits=lambda t: False) == \
        "Á kreiki: Aaaa o.fl."
    assert R.banner_names(("draugur", "tilberi", "afturganga"), 1, fresh=("afturganga",)) \
        == ["afturganga", "tilberi"]


def _gated_game(history=1, unlocked=(), fresh=()):
    game = _game(history=history, gating=True)
    meta = game.save_data["meta"]
    for eid in unlocked:
        meta["unlocks"].append(U.key_of("enemy", eid))
    for eid in fresh:
        meta["unlocks_next"].append(U.key_of("enemy", eid))
    return game


def test_locked_creatures_never_spawn_with_gating():
    game = _gated_game()
    try:
        for biome in (1, 2, 3):
            run = new_run(game, biome=biome)
            gate = U.gate_of(run)
            assert not gate.open_all
            for eid in NEW:
                assert not gate.is_open("enemy", eid)
            sel = _addon(run).selection()
            assert not set(sel[biome]) & set(NEW)
            for nth in range(4):
                room = room_of(run, "combat", nth)
                put_player(run, open_tile_center(run, room.center_px(), room))
                protect(run)
                for _ in range(40):
                    step(game)
                    if run.director.active:
                        break
                d = run.director
                ids = set(d.pool) | {p[0] for p in d.pending} | {e for w in d.waves for e in w}
                assert ids and not ids & set(NEW), (biome, nth, ids)
                for e in d.enemies:
                    e.alive = False
                d.enemies, d.pending, d.waves = [], [], []
                for _ in range(10):
                    step(game)
                    protect(run)
    finally:
        game.close()


def test_fresh_creature_always_selected_and_bought_first():
    for seed in range(200):
        ch = R.choose(seed, fresh=("svipur",), restricted=("hverafugl",))
        assert "svipur" in ch[2] and len(ch[2]) == 1 + ROT["others"][2]
    game = _gated_game(unlocked=("svipur",), fresh=("svipur",))
    try:
        run = new_run(game, biome=2)
        assert "svipur" in _addon(run).selection()[2]
        room = room_of(run, "combat")
        put_player(run, open_tile_center(run, room.center_px(), room))
        protect(run)
        for _ in range(40):
            step(game)
            if run.director.active:
                break
        assert run.director.pending[0][0] == "svipur"
    finally:
        game.close()


def test_rotation_runs_before_skammdegi():
    from solhvorf.addons import discover
    from solhvorf.addons.skammdegi import Skammdegi
    assert addon_mod.RotationAddon.order == 80 < Skammdegi.order == 90
    order = [c.__name__ for c in discover()]
    assert order.index("RotationAddon") < order.index("Skammdegi")
    game = _game(history=1)
    try:
        for biome in (1, 2):
            run = new_run(game, biome=biome)
            run.addons.get("skammdegi").level = 3
            for seed in range(30):
                run.ctx.seed = seed
                run._fight_room = None
                pool = run.addons.modify_stat("fight_pool", dict(WAVES["pools"][biome]))
                assert "stufur" in pool, (biome, seed)
                assert ROT["signature"][biome] in pool
    finally:
        game.close()
