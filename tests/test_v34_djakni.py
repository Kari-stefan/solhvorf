"""test_v34_djakni.py (v3 · V34): Djákninn á Myrká og almennt val varabossa.

Allt í ALVÖRU sal á ALVÖRU 1. hæð (Djákninn þvingaður með `forced_boss={1: "djakni"}`).
Stillanlegar tölur eru lesnar úr `BOSSES["djakni"]`; aðeins reglurnar (1 eða 2 damage,
viðvörun ≥ 400 ms) eru bókstafir.
"""

from types import SimpleNamespace

import pytest
from pygame.math import Vector2

from solhvorf import strings
from solhvorf.config import BOSSES, FIXED_DT, SILVER, TILE
from solhvorf.scenes import _new_game
from solhvorf.scenes.base import key_down, key_up, open_tile_center, protect, put_player
from solhvorf.scenes.v34_djakni import djakni_hall, light_bell, to_phase

BID = "djakni"
CFG = BOSSES[BID]
STEP_MS = FIXED_DT * 1000.0
NAME = "Djákninn á Myrká"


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


def bell_of(run):
    from solhvorf.entities.bosses.djakni import find_bell
    return find_bell(run)


def vulnerable(run):
    p = run.player
    p.iframes_ms = 0.0
    p.lantern.drain_mult = 0.0
    p.hp = p.max_hp


# ══ Reglan: hálft damage og klukkan ════════════════
def test_half_damage_except_after_bell(game):
    run, boss = djakni_hall(game)
    assert type(boss).__name__ == "Djakni" and boss.boss_id == BID
    assert boss.max_hp == CFG["hp"] and boss.radius == CFG["radius"]
    hit = lambda: run.collision.deal_damage(boss, 100, source=run.player)   # noqa: E731
    assert hit() == round(100 * CFG["vulnerable_mult"]) == 50
    light_bell(run)
    assert bell_of(run).ring()
    assert boss.dazed and boss.fsm.state == "dazed"
    assert hit() == round(100 * CFG["bell"]["stun_damage_mult"]) == 200
    adv(game, run, int(CFG["bell"]["stun_ms"] / STEP_MS) - 4)
    assert boss.fsm.time_ms < CFG["bell"]["stun_ms"]
    assert boss.dazed and hit() == 200                      # enn innan 2600 ms
    for _ in range(40):                                     # (hit stop frystir leiktímann)
        if not boss.dazed:
            break
        adv(game, run)
    assert not boss.dazed and boss.fsm.state != "dazed"
    assert hit() == 50


def _hold_bell(game, run, frames):
    for _ in range(frames):
        protect(run)
        game.advance_logic([])


def test_bell_needs_lit_brazier_and_500_ms(game):
    run, boss = djakni_hall(game)
    bell = bell_of(run)
    assert bell is not None and bell in run.props and bell in run.entities
    hall = run.floor.boss_room
    assert hall.contains_tile(*run.floor.tile_at(bell.pos))
    assert hall.contains_tile(*run.floor.tile_at(bell.brazier.pos))
    # eldstæðið fjærst hliðinu
    gate = run.boss_gates[0].pos
    far = max((Vector2(b.pos) - gate).length() for b in run.hall_braziers())
    assert (Vector2(bell.brazier.pos) - gate).length() == pytest.approx(far)
    assert (bell.pos - bell.brazier.pos).length() == pytest.approx(TILE * 2 ** 0.5)
    hold = CFG["bell"]["hold_ms"]
    put_player(run, bell.pos + Vector2(-12, 6))
    # slökkt eldstæði: ekkert, ábendingin „Klukkan þegir í myrkri“
    assert not bell.brazier.lit
    assert bell.prompt_key == "bell_dark"
    assert strings.PROMPTS["bell_dark"] == "Klukkan þegir í myrkri"
    key_down(game, "e")
    _hold_bell(game, run, 60)
    assert not boss.dazed and bell.rings == 0
    key_up(game, "e")
    adv(game, run, 2)
    # logandi: 499 ms ekkert, 500 ms hringir
    light_bell(run)
    adv(game, run, 2)
    boss.fsm.set_state("idle")
    assert bell.prompt_key == "bell"
    assert strings.PROMPTS["bell"] == "[E] Hringja klukkunni (haltu)"
    frames = int(hold // STEP_MS)                       # 29 rammar = 483 ms
    key_down(game, "e")
    _hold_bell(game, run, frames)
    assert bell.rings == 0 and not boss.dazed and bell.hold_ms < hold
    _hold_bell(game, run, 1)
    assert bell.rings == 1 and boss.dazed
    assert bell.cooldown_ms == pytest.approx(CFG["bell"]["cooldown_ms"][0] - 0.0, abs=STEP_MS)
    assert CFG["bell"]["cooldown_ms"][0] == 9000
    # cooldown: haldið áfram, hringir ekki aftur
    _hold_bell(game, run, int(CFG["bell"]["stun_ms"] / STEP_MS) + 30)
    assert bell.rings == 1 and bell.cooldown_ms > 0
    key_up(game, "e")
    adv(game, run, 1)
    # beint: 499 ms af haldi hringir ekki
    bell.cooldown_ms = 0.0
    boss.fsm.set_state("idle")
    key_down(game, "e")
    bell.update(0.499)
    assert bell.rings == 1 and bell.hold_ms == pytest.approx(499.0)
    bell.update(0.001)
    assert bell.rings == 2
    key_up(game, "e")
    # 3. fasi: 7000 ms
    adv(game, run, int(CFG["bell"]["stun_ms"] / STEP_MS) + 5)
    to_phase(game, run, boss, 3)
    assert boss.phase == 3
    bell.cooldown_ms = 0.0
    light_bell(run)
    boss.fsm.set_state("idle")
    assert bell.ring()
    assert bell.cooldown_ms == CFG["bell"]["cooldown_ms"][2] == 7000


def test_bell_rings_only_while_djakni_fights(game):
    run, boss = djakni_hall(game)
    bell = light_bell(run)
    boss.fsm.set_state("transition")
    assert bell.prompt_key is None and not bell.ring()
    boss.fsm.set_state("idle")
    assert bell.ring()
    assert not bell.ring()                                  # liggur þegar


# ══ Máninn hverfur ═════════════════════════════════
def test_mani_snuffs_bell_brazier_from_phase_2(game):
    run, boss = djakni_hall(game)
    bell = light_bell(run)
    assert "mani" not in CFG["weights"][0]
    assert not boss.can_use("mani")                         # 1. fasi
    to_phase(game, run, boss, 2)
    light_bell(run)
    assert boss.can_use("mani")
    from solhvorf.scenes.base import force_pattern
    force_pattern(boss, "mani")
    c = CFG["patterns"]["mani"]
    assert c["tele"] >= 400
    seen = 0
    while boss.fsm.state == "telegraph":
        assert boss.mani_warning() and bell.brazier.lit
        # viðvörunin er ekki rauð: ekkert árásarform frá honum
        assert not [a for a in run.collision.attacks if a.source is boss]
        assert boss.threat_shapes() == []
        adv(game, run)
        seen += 1
    assert seen * STEP_MS >= c["tele"] - STEP_MS
    assert not bell.brazier.lit
    assert boss.mani_cd_ms == pytest.approx(c["cooldown_ms"][1], abs=STEP_MS)
    assert c["cooldown_ms"][1] == 14000 and c["cooldown_ms"][2] == 12000
    assert not boss.can_use("mani")
    boss.mani_cd_ms = 0.0
    assert not boss.can_use("mani")                         # slökkt: ekkert að slökkva
    light_bell(run)
    assert boss.can_use("mani")
    to_phase(game, run, boss, 3)
    light_bell(run)
    boss.mani_cd_ms = 0.0
    force_pattern(boss, "mani")
    adv(game, run, int(c["tele"] / STEP_MS) + 2)
    assert not bell.brazier.lit
    assert boss.mani_cd_ms == pytest.approx(c["cooldown_ms"][2], abs=3 * STEP_MS)


# ══ Mynstrin ═══════════════════════════════════════
def _boss_warnings(run, boss):
    out = [a for a in run.collision.attacks if a.source is boss and a.phase == "telegraph"]
    if boss.warning is not None:
        out.append(boss.warning)
    return out


def _run_pattern(game, run, boss, pattern, place, frames):
    """Mynstrið þvingað; skilar (tímar þegar Sunna missti líf, í ms frá upphafi
    mynstursins; damage; fjöldi viðvarana í lok aðdragandans)."""
    from solhvorf.scenes.base import force_pattern
    put_player(run, place)
    vulnerable(run)
    force_pattern(boss, pattern)
    tele = CFG["patterns"][pattern]["tele"]
    assert tele >= 400
    hits = []
    t = 0.0
    n_warn = 0
    hp = run.player.hp
    for _ in range(frames):
        run.player.lantern.drain_mult = 0.0
        game.advance_logic([])
        t += STEP_MS
        if boss.fsm.state == "telegraph" and boss.pattern == pattern and t < tele - 1:
            warns = _boss_warnings(run, boss)
            assert warns, (pattern, t)                      # viðvörun allan aðdragandann
            n_warn = len(warns)
        if run.player.hp < hp:
            hits.append((t, hp - run.player.hp))
            hp = run.player.hp
            run.player.hp = run.player.max_hp
            hp = run.player.hp
        if boss.fsm.state in ("idle", "dazed") and t > tele:
            break
    return hits, n_warn


def test_reid_pattern_in_real_hall(game):
    run, boss = djakni_hall(game)
    c = CFG["patterns"]["reid"]
    assert (c["tele"], c["active"], c["recover"], c["damage"]) == (650, 1400, 900, 2)
    hall = run.floor.boss_room
    boss.pos = Vector2((hall.x + 4.5) * TILE, (hall.y + hall.h / 2) * TILE)
    boss.prev_pos = Vector2(boss.pos)
    place = open_tile_center(run, boss.pos + Vector2(8 * TILE, 0))
    hits, n = _run_pattern(game, run, boss, "reid", place, 400)
    assert n == 1
    assert hits and all(d == c["damage"] for _, d in hits)
    assert hits[0][0] >= c["tele"] - STEP_MS                 # damage aðeins í reiðinni
    # fjöldi reiða eftir fasa, hver með eigin viðvörun
    for phase in (2, 3):
        to_phase(game, run, boss, phase)
        protect(run)
        from solhvorf.scenes.base import force_pattern
        force_pattern(boss, "reid")
        # Lagfæring (bylgja 7): tilvísanir í viðvörunarhlutina sjálfa, bornar saman með
        # `is` (id() hlutar sem hefur losnað getur endurnýst fyrir þann næsta)
        warns = []
        for _ in range(900):
            protect(run)
            w = boss.warning
            if w is not None and not any(w is seen for seen in warns):
                warns.append(w)
            game.advance_logic([])
            if boss.fsm.state != "telegraph" and boss.pattern != "reid":
                break
        assert boss.ride_n == c["rides"][phase - 1] == phase
        assert len(warns) == c["rides"][phase - 1]


def test_krumla_pattern_in_real_hall(game):
    run, boss = djakni_hall(game)
    c = CFG["patterns"]["krumla"]
    assert (c["tele"], c["active"], c["recover"], c["damage"]) == (500, 150, 700, 1)
    c0 = Vector2(run.floor.boss_room.center_px())
    boss.pos = Vector2(c0)
    boss.prev_pos = Vector2(boss.pos)
    place = open_tile_center(run, c0 + Vector2(40, 0))
    hits, n = _run_pattern(game, run, boss, "krumla", place, 200)
    assert n == 1
    assert hits == [(hits[0][0], 1)]
    assert c["tele"] - STEP_MS <= hits[0][0] <= c["tele"] + c["active"] + STEP_MS
    adv(game, run, 30, guard=False)
    d = (run.player.pos - boss.pos).length()
    assert d < 40                                           # dreginn að honum


def test_grafir_pattern_in_real_hall(game):
    run, boss = djakni_hall(game)
    c = CFG["patterns"]["grafir"]
    assert (c["tele"], c["active"], c["recover"], c["damage"]) == (900, 150, 600, 1)
    c0 = Vector2(run.floor.boss_room.center_px())
    hits, n = _run_pattern(game, run, boss, "grafir", open_tile_center(run, c0), 200)
    assert n == c["count"][0] == 3
    assert hits and hits[0][1] == 1
    assert c["tele"] - STEP_MS <= hits[0][0] <= c["tele"] + c["active"] + STEP_MS
    graves = [z for z in run.zones if z.kind == "grof" and z.source is boss]
    assert len(graves) == 3
    assert all(z.ms == c["zone_ms"] and z.slow == c["slow"] and z.radius == c["radius"]
               for z in graves)
    hall = run.floor.boss_room
    assert all(hall.contains_tile(*run.floor.tile_at(z.pos)) for z in graves)


def test_grave_is_not_red(game):
    """Gröfin eftir höggið teiknar ekkert rautt (aðeins föl móða)."""
    import pygame
    from solhvorf.config import COLORS
    run, boss = djakni_hall(game)
    zone = run.add_zone(kind="grof", pos=Vector2(run.floor.boss_room.center_px()),
                        radius=22, ms=5000, slow=0.3, source=boss)
    from solhvorf.entities.bosses import djakni as D
    import types
    zone.draw_emissive = types.MethodType(D._grave_emissive, zone)
    surf = pygame.Surface((200, 200))
    surf.fill((0, 0, 0))
    zone.draw_emissive(surf, (zone.pos.x - 100, zone.pos.y - 100))
    red = pygame.Color(COLORS["danger"])
    px = {tuple(surf.get_at((x, y)))[:3] for y in range(200) for x in range(200)}
    assert (red.r, red.g, red.b) not in px
    assert all(not (r > 2 * g and r > 2 * b and r > 20) for r, g, b in px)


def test_mani_pattern_numbers():
    c = CFG["patterns"]["mani"]
    assert (c["tele"], c["active"], c["recover"], c["damage"]) == (800, 0, 500, 0)
    assert CFG["weights"] == [{"reid": 3, "krumla": 4, "grafir": 3},
                              {"reid": 4, "krumla": 3, "grafir": 3, "mani": 2},
                              {"reid": 4, "krumla": 3, "grafir": 4, "mani": 2}]
    for p in CFG["patterns"].values():
        assert p["damage"] in (0, 1, 2) and p["tele"] >= 400


# ══ Fasar, salurinn ════════════════════════════════
def test_phases_at_60_and_25_percent(game):
    run, boss = djakni_hall(game)
    t2, t3 = boss.thresholds()
    assert (t2, t3) == (int(CFG["hp"] * CFG["thresholds"][0]),
                        int(CFG["hp"] * CFG["thresholds"][1])) == (510, 212)
    boss.hp = t2 + 2
    adv(game, run, 10)
    assert boss.phase == 1
    run.collision.deal_damage(boss, 4, source=run.player)   # × 0,5 = 2
    assert boss.hp == t2
    adv(game, run, 200)
    assert boss.phase == 2
    boss.hp = t3 + 2
    run.collision.deal_damage(boss, 4, source=run.player)
    adv(game, run, 200)
    assert boss.phase == 3
    assert boss.speed == pytest.approx(CFG["speed"] * CFG["speed_mult"][2] * boss.dark_mult)


def test_never_leaves_hall(game):
    run, boss = djakni_hall(game)
    light_bell(run)
    to_phase(game, run, boss, 3)
    hall = run.floor.boss_room
    tile_at = run.floor.tile_at
    seen = set()
    for i in range(int(60_000 / STEP_MS)):
        protect(run)
        if i % 600 == 0:
            light_bell(run)
        game.advance_logic([])
        assert hall.contains_tile(*tile_at(boss.pos)), (i, boss.pos, boss.pattern)
        assert not run.floor.is_wall(*tile_at(boss.pos))
        if boss.pattern:
            seen.add(boss.pattern)
    assert boss.alive and not boss.dead
    assert {"reid", "krumla", "grafir"} <= seen


def test_krumla_never_through_wall_or_gate(game):
    from solhvorf.scenes.base import force_pattern
    run, boss = djakni_hall(game)
    floor = run.floor
    hall = floor.boss_room
    gate = run.boss_gates[0]
    assert gate.closed
    spots = [open_tile_center(run, gate.pos, hall),
             Vector2((hall.x + 0.5) * TILE, (hall.y + 0.5) * TILE),
             Vector2((hall.x + hall.w - 0.5) * TILE, (hall.y + hall.h - 0.5) * TILE)]
    pulls = 0
    for k in range(200):
        spot = spots[k % len(spots)]
        put_player(run, spot)
        # Djákninn innan seilingar, á ská inn í salinn
        inward = Vector2(hall.center_px()) - spot
        boss.pos = Vector2(spot + inward.normalize() * 30)
        boss.prev_pos = Vector2(boss.pos)
        vulnerable(run)
        force_pattern(boss, "krumla")
        for _ in range(int((500 + 150 + 300) / STEP_MS)):
            run.player.lantern.drain_mult = 0.0
            game.advance_logic([])
            t = floor.tile_at(run.player.pos)
            assert hall.contains_tile(*t), (k, run.player.pos)
            assert not floor.is_wall(*t), (k, run.player.pos)
        if boss.krumla_pulled:
            pulls += 1
        run.player.hp = run.player.max_hp
    assert pulls > 100


# ══ Val varabossa ══════════════════════════════════
def _fake(defeated, history=True, fresh=()):
    save = {"meta": {"bosses_defeated": dict(defeated), "unlocks_next": list(fresh)},
            "run_history": [{"result": "death"}] if history else []}
    return SimpleNamespace(save_data=save, gating=None)


def _share(game, n=4000, floor=1):
    from solhvorf.world import boss_select
    hits = sum(1 for s in range(n)
               if boss_select.select(game, SimpleNamespace(seed=s), floor) == BID)
    return hits / n


def test_selection_rules(capsys):
    from solhvorf.world import boss_select
    assert boss_select.alternates(1) == [BID] and CFG["alt_floor"] == 1
    assert boss_select.original(1) == "natttroll"
    # ný vistun: alltaf Nátttröllið
    from solhvorf.meta.save import default_save
    new = SimpleNamespace(save_data=default_save(), gating=None)
    assert _share(new) == 0.0
    # vistun með loknu runi en ósigruðu Nátttrölli: aldrei Djákninn
    assert _share(_fake({"natttroll": 0, "djakni": 5})) == 0.0
    # án fjölbreytni (engin lokin run): aldrei
    assert _share(_fake({"natttroll": 3}, history=False)) == 0.0
    # jafnt sigraðir: 50 / 50
    even = _share(_fake({"natttroll": 1, "djakni": 1}))
    assert abs(even - 0.5) <= 0.05
    # Djákninn sjaldnar sigraður: 65 %
    favored = _share(_fake({"natttroll": 2, "djakni": 0}))
    assert abs(favored - 0.65) <= 0.05
    # Nátttröllið sjaldnar sigrað: 35 % Djákninn
    other = _share(_fake({"natttroll": 1, "djakni": 4}))
    assert abs(other - 0.35) <= 0.05
    # þvingaður
    ctx = SimpleNamespace(seed=1, forced_boss={1: BID})
    assert boss_select.select(new, ctx, 1) == BID
    # aðrar hæðir: upprunalegi Bossinn meðan hann er ósigraður (V35: Ormurinn er varaboss 2. hæðar)
    assert boss_select.select(_fake({"natttroll": 2, "jolakottur": 0}),
                              SimpleNamespace(seed=3), 2) == "jolakottur"
    # sama seed, sama val; snertir ekki random-einingu leiksins
    g = _fake({"natttroll": 1, "djakni": 1})
    assert [boss_select.select(g, SimpleNamespace(seed=s), 1) for s in range(50)] == \
        [boss_select.select(g, SimpleNamespace(seed=s), 1) for s in range(50)]
    with capsys.disabled():
        print(f"\n[V34] val yfir 4000 seeds: jafnt {even:.4f}, Djákninn sjaldnar "
              f"{favored:.4f}, Nátttröllið sjaldnar {other:.4f}")


def test_selection_gating_locked_never(game):
    from solhvorf.game import Game
    from solhvorf.world import boss_select
    g = Game(headless=True, save_path=None, audio=False, gating=True)
    try:
        g.save_data["run_history"].append({"result": "death"})
        g.save_data["meta"]["bosses_defeated"].update(natttroll=1, djakni=0)
        from solhvorf.meta.unlocks import gate_of
        assert not gate_of(g).is_open("boss", BID)
        assert _share(g, n=500) == 0.0
        # opnaður (natttroll2): valið eins og án hliða; nýopnaður kemur örugglega
        from solhvorf.meta.unlocks import key_of
        meta = g.save_data["meta"]
        meta.setdefault("unlocks", []).append(key_of("boss", BID))
        assert gate_of(g).is_open("boss", BID)
        assert abs(_share(g, n=2000) - 0.65) <= 0.05
        meta.setdefault("unlocks_next", []).append(key_of("boss", BID))
        assert _share(g, n=200) == 1.0
    finally:
        g.close()


def test_real_run_selection_does_not_touch_run_rng(game):
    """Raunverulegt run: valið í ctx.floor_boss, run.rng og hæðin óbreytt."""
    from solhvorf.scenes.base import new_run, veteran
    veteran(game)
    game.save_data["run_history"].append({"result": "death"})
    run = new_run(game)
    assert run.ctx.floor_boss[1] in ("natttroll", BID)
    state = run.rng.getstate()
    tiles = [row[:] for row in run.floor.tiles]
    run2 = new_run(game)
    assert run2.rng.getstate() == state
    assert run2.floor.tiles == tiles
    # ný vistun: Nátttröllið
    g2 = _new_game()
    try:
        r = new_run(g2)
        assert r.floor_boss() == "natttroll" and r.hall_boss_id() == "natttroll"
    finally:
        g2.close()


def test_show_natttroll_inactive_when_djakni(game):
    """(Þarf kóðabút V34 í addons/show_natttroll.py og show_jolakottur.py.)"""
    run, boss = djakni_hall(game)
    troll = run.addons.get("show_natttroll")
    assert troll is not None
    assert not troll.floor_ok()
    show = run.addons.get("show_djakni")
    assert show is not None and show.active and show.floor_ok()


def test_show_djakni_inactive_elsewhere(game):
    from solhvorf.scenes.base import boss_hall
    run, boss = boss_hall(game, biome=1)
    assert boss.boss_id == "natttroll"
    show = run.addons.get("show_djakni")
    assert show is not None and not show.active and not show.floor_ok()


# ══ Vistun, nafn, spjald, silfur ═══════════════════
def test_default_save_has_djakni_key():
    from solhvorf.meta.save import deep_merge, default_save
    d = default_save()
    assert d["meta"]["bosses_defeated"][BID] == 0
    old = {"meta": {"bosses_defeated": {"natttroll": 3}}}
    merged = deep_merge(default_save(), old)
    assert merged["meta"]["bosses_defeated"] == {**d["meta"]["bosses_defeated"],
                                                 "natttroll": 3}


def test_boss_name_in_hud_and_card(game, monkeypatch):
    from solhvorf.states import game_over
    from solhvorf.states import run as run_mod
    from solhvorf.ui.layout import HUD
    assert strings.ENEMY_NAMES[BID] == NAME
    assert strings.BOSS_LINES[BID] == "Máninn líður, dauðinn ríður. Garún, Garún!"
    run, boss = djakni_hall(game, skip=False)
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
    assert NAME in texts and strings.BOSS_LINES[BID] in texts
    assert run.hud.boss_title() == "DJÁKNINN Á MYRKÁ · 1. fasi"
    font = game.assets.font(HUD["banner"]["size"])
    for text in (NAME, run.hud.boss_title(), strings.PROMPTS["bell"],
                 strings.PROMPTS["bell_dark"]):
        assert font.size(text)[0] <= 648, (text, font.size(text)[0])
    tip = game_over.death_tip({"killed_by": BID, "killer_lit": False})
    assert NAME in tip


def test_djakni_has_card(game):
    from solhvorf import content, guide
    from solhvorf.guide.card import card_fits
    text = guide.card_text(f"b:{BID}")
    assert text == {"title": "Djákninn á Myrká",
                    "line": "Hringdu klukkunni meðan eldstæðið við hana logar. Þá fellur "
                            "hann af baki og særist."}
    assert card_fits(game.assets, text["title"], text["line"])
    assert content.REGISTRY.unlocks[("boss", BID)] == "natttroll2"


def test_drops_floor_one_silver_once(game):
    run, boss = djakni_hall(game)
    drops = []
    real = run.spawn_pickup
    run.spawn_pickup = lambda kind, pos, amount: (drops.append((kind, amount)),
                                                  real(kind, pos, amount))[1]
    run._debug_kill_all()
    for _ in range(1200):
        if run.boss is None:
            break
        adv(game, run)
    assert [d for d in drops if d[0] == "silver"] == [("silver", SILVER["boss"][0])]
    assert BID in run.ctx.bosses_defeated
    assert run.stairs() is not None


def test_intro_rides_in_from_gate(game):
    run, boss = djakni_hall(game, skip=False)
    assert CFG["intro_ms"] == 3400
    adv(game, run, 2)
    gate = run.boss_gates[0].pos
    start = Vector2(boss.pos)
    assert (start - gate).length() <= 2 * TILE
    adv(game, run, int(CFG["intro_ride_ms"] / STEP_MS) + 5)
    assert boss.pos == boss.intro_to
    assert boss.fsm.state == "intro" and boss.invulnerable


# ══ Lagfæring (bylgja 7): fasaskiptin og vönkunin ══
# Athugun: í einu runi botsins féll Djákninn með phase_max 2. Fasaskipti eru aðeins
# athuguð í idle, active og upphafi recover (grunnklasinn); í vönkun ("dazed", 2600 ms,
# × 2 damage) eru þau ekki athuguð, og Boss deyr strax þegar HP nær 0. Fari HP frá
# yfir þröskuldi 3. fasa niður í 0 meðan hann liggur, deyr hann í 2. fasa: leyfð hegðun.
def _phase_log(game):
    log = []
    game.events.subscribe("boss_phase", lambda **d: log.append(("phase", d.get("phase"))),
                          owner=log)
    game.events.subscribe("boss_defeated", lambda **d: log.append(("defeated", None)),
                          owner=log)
    return log


def test_steady_hits_reach_phase_2_and_3_before_death(game):
    run, boss = djakni_hall(game)
    log = _phase_log(game)
    every = round(300 / STEP_MS)                            # 20 damage á 300 ms fresti
    for i in range(6000):
        protect(run)
        if i % every == 0:
            run.collision.deal_damage(boss, 20, source=run.player)
        game.advance_logic([])
        if boss.dead:
            break
    assert boss.dead and boss.falls == 0                    # engin hringing
    assert log == [("phase", 2), ("phase", 3), ("defeated", None)]


def test_threshold_crossed_while_dazed_starts_after_daze(game):
    run, boss = djakni_hall(game)
    to_phase(game, run, boss, 2)
    assert boss.phase == 2
    t2, t3 = boss.thresholds()
    log = _phase_log(game)
    boss.hp = t3 + 100
    light_bell(run)
    assert bell_of(run).ring() and boss.dazed
    run.collision.deal_damage(boss, 75, source=run.player)  # × 2 = 150: undir þröskuld 3
    assert 0 < boss.hp <= t3
    while boss.dazed:
        protect(run)
        game.advance_logic([])
        assert boss.phase == 2 and log == []                # ekki skipt í vönkun
        assert boss.fsm.time_ms < CFG["bell"]["stun_ms"] + 1000
    for _ in range(5):
        protect(run)
        game.advance_logic([])
    assert log == [("phase", 3)]
    assert boss.phase == 3 and boss.fsm.state == "transition"


def test_dies_in_phase_2_when_killed_while_dazed(game):
    run, boss = djakni_hall(game)
    to_phase(game, run, boss, 2)
    _, t3 = boss.thresholds()
    log = _phase_log(game)
    boss.hp = t3 + 40
    light_bell(run)
    assert bell_of(run).ring() and boss.dazed
    run.collision.deal_damage(boss, 200, source=run.player)  # × 2 = 400 > hp
    assert boss.dead and boss.phase == 2
    for _ in range(5):
        protect(run)
        game.advance_logic([])
    assert boss.phase == 2 and log == [("defeated", None)]
