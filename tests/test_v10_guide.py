# tests/test_v10_guide.py: V10 · leiðsögn (ábendingar með forgangi, regluspjöld,
# gólfmerking). Allt á alvöru hæð með nýrri vistun nema annað sé sagt.
import ast
import inspect
import pathlib

import pygame
import pytest
from pygame.math import Vector2

from solhvorf import guide, strings
from solhvorf.config import BOSSES, ENEMIES, FIXED_DT, LAMP, TIMING, TILE, UI, WINDOW, WORLD
from solhvorf.guide.card import card_fits

from _state_helpers import (_clear_room, _enter, _enter_hall, _mouse, _open_tile_near_center,
                            _place, _walk_until, kdown, kup)

MS = FIXED_DT * 1000.0
SEED = WORLD["fallback_seed"]
RULES = ("oil", "oil_get", "telegraph", "dash_safe", "dark", "brazier_lit", "flare_what",
         "low_oil", "empty", "shadow", "seal", "gate", "elite", "rune", "merchant", "silver",
         "stairs", "stave")
URGENT = ("low_oil", "empty", "shadow")
# Kveikjur sem má endurtaka strax í sama runi (hinar breyta hæðinni eða staflanum).
AGAIN = ("telegraph", "dash_safe", "brazier_lit", "flare_what", "rune", "merchant",
         "silver", "stairs")


# ── Hjálparföll ───────────────────────────────────
def new_game():
    from solhvorf.game import Game
    return Game(headless=True, audio=False, save_path=None)


@pytest.fixture
def game():
    g = new_game()
    yield g
    g.close()


def start(game, biome=1, seed=SEED, **kw):
    from solhvorf.states.run import RunState
    game.stack.switch(RunState(game), seed=seed, biome_index=biome, **kw)
    game.fx.clear()
    return game.stack.top


def steps(game, n, events=None):
    for i in range(n):
        game.step_frame(FIXED_DT, list(events) if (events and i == 0) else [])


def steps_until(game, cond, limit=600):
    for n in range(limit):
        if cond():
            return n
        steps(game, 1)
    assert cond()
    return limit


def only(game, *keep):
    """Allt sem leiðsögnin merkir er „séð“ nema `keep` (g:<id> eða ábending)."""
    meta = game.meta
    for sid in guide.seen_ids():
        if sid not in keep and not meta.hint_seen(sid):
            meta.mark_hint_seen(sid)


def protect(run):
    run.player.iframes_ms = 1e9
    run.player.lantern.drain_mult = 0.0


def set_oil(run, oil, reason="test"):
    lantern = run.player.lantern
    if oil < lantern.oil:
        lantern.spend(lantern.oil - oil, reason)
    elif oil > lantern.oil:
        lantern.gain(oil - lantern.oil, reason)
    run.game.events.flush()


def quiet_room(run, rtype="combat", nth=0):
    """Herbergi sem bardagi hefst ekki í (merkt hreinsað), eldstæðin slökkt."""
    room = [r for r in run.floor.rooms if r.type == rtype][nth]
    room.state = "cleared"
    for b in run.braziers:
        if b.lit and room.contains_tile(*run.floor.tile_at(b.pos)):
            b.snuff()
    run.game.events.flush()
    return room


def shown(run):
    return run.guide.card.card_id


def dark_pair(run, room, dmin=80, dmax=150):
    """(staður Sunnu, staður veru): opin gólf-tile í herberginu, dmin–dmax px á milli,
    með sjónlínu og utan ljóss eldstæða og sprungna (aðeins lampinn lýsir)."""
    from solhvorf.combat.collision import has_los
    floor = run.floor
    tiles = [Vector2((tx + 0.5) * TILE, (ty + 0.5) * TILE)
             for tx, ty in room.interior_tiles() if not floor.is_wall(tx, ty)]
    for a in tiles:
        for b in tiles:
            d = (b - a).length()
            if not dmin <= d <= dmax or not has_los(floor.is_wall, a, b):
                continue
            if any((Vector2(c) - b).length() < 72 for c in run._cracks):
                continue
            return a, b
    raise AssertionError("enginn staður")


# ── Takkaábendingar ───────────────────────────────
def test_attack_hint_within_20_steps_of_doors_locked(game):
    run = start(game)
    hud = run.hud
    assert hud.hint_text == strings.HINTS["move"]           # önnur ábending sést
    locked = []
    game.events.subscribe("doors_locked", lambda **d: locked.append(d))
    _enter(run, run.floor.rooms_of_type("combat")[0])
    steps_until(game, lambda: bool(locked), 60)
    n = steps_until(game, lambda: hud.hint_text == strings.HINTS["attack"], 21)
    assert n <= 20
    # Víxldofnun: „WASD: hreyfa“ dofnar út á sama stað á 300 ms.
    assert hud._hint_fade is not None and hud._hint_fade[0] == strings.HINTS["move"]
    steps(game, int(guide.G("hint_fade_ms") / MS) + 1)
    assert hud._hint_fade is None and hud.hint_text == strings.HINTS["attack"]


def test_hint_dismissed_by_action(game):
    run = start(game)
    hud = run.hud
    protect(run)
    _enter(run, run.floor.rooms_of_type("combat")[0])
    steps_until(game, lambda: hud.hint_text == strings.HINTS["attack"], 60)
    steps(game, 20)
    pos = (640, 360)
    steps(game, 1, [_mouse(pygame.MOUSEBUTTONDOWN, 1, pos)])
    steps(game, 1, [_mouse(pygame.MOUSEBUTTONUP, 1, pos)])
    assert hud._hint_out is not None and 0 < hud.hint_alpha() < 255
    steps(game, int(guide.G("hint_fade_ms") / MS) + 2)
    assert strings.HINTS["attack"] not in [hud.hint_text] + hud.hint_queue
    # Dash: „Bil: Dash“ eftir 100 px göngu hverfur þegar Sunna Dash-ar. „WASD: hreyfa“
    # hvarf strax eftir 48 px.
    g2 = new_game()
    try:
        only(g2, "move", "dash")                    # tunnan og eldstæðið trufla ekki
        run2 = start(g2)
        hud2 = run2.hud
        protect(run2)
        assert hud2.hint_text == strings.HINTS["move"]
        _walk_until(g2, run2, 50)
        assert hud2._hint_out is not None or hud2.hint_text != strings.HINTS["move"]
        _walk_until(g2, run2, 100)
        steps_until(g2, lambda: hud2.hint_text == strings.HINTS["dash"], 60)
        steps(g2, 20)
        steps(g2, 1, [kdown("space")])
        steps(g2, 1, [kup("space")])
        assert hud2._hint_out is not None
        steps(g2, int(guide.G("hint_fade_ms") / MS) + 2)
        assert strings.HINTS["dash"] not in [hud2.hint_text] + hud2.hint_queue
    finally:
        g2.close()


def test_hint_panel_only_with_hint(game):
    from solhvorf.core.events import EventBus
    from solhvorf.ui.hud import HUD
    hud = HUD(game.assets, EventBus(), None)
    hud.reset(6, 6, 100.0, 0, 1, "Hraunhellar")
    text = strings.HINTS["move"]

    def surf():
        s = pygame.Surface(WINDOW)
        s.fill((0, 0, 0))
        hud.draw(s, None, (0, 0), 0.0)
        return s

    rect = hud.hint_panel_rect(text)
    pad = guide.G("hint_panel_pad")
    assert rect.w > 2 * pad and rect.h > 2 * pad
    corner = (rect.x + 2, rect.y + 2)               # á grunninum, utan við textann
    assert tuple(surf().get_at(corner))[:3] == (0, 0, 0)
    hud.hint(text)
    for _ in range(30):
        hud.update(FIXED_DT)
    assert hud.hint_alpha() == 255
    panel = pygame.Color(UI["panel"])
    k = guide.G("hint_panel_alpha") / 255.0
    got = tuple(surf().get_at(corner))[:3]
    assert got != (0, 0, 0)
    assert all(abs(g - round(c * k)) <= 2 for g, c in zip(got, panel[:3]))
    assert tuple(surf().get_at((rect.x - 3, rect.y + 2)))[:3] == (0, 0, 0)   # 12 px spássía
    for _ in range(int(TIMING["hint_ms"] / MS) + 2):
        hud.update(FIXED_DT)
    assert hud.hint_text is None
    assert tuple(surf().get_at(corner))[:3] == (0, 0, 0)


# ── Regluspjöldin 18 á alvöru hæð ─────────────────
def _trigger(rule, game, run):
    """Raunveruleg kveikja reglunnar (eða sú sem næst kemst henni)."""
    player = run.player
    if rule == "oil":
        set_oil(run, 69)
    elif rule == "oil_get":
        set_oil(run, 44)
    elif rule == "telegraph":
        from solhvorf.combat.collision import Attack
        player.iframes_ms = 0.0
        run.collision.add_attack(Attack("circle", 1, 1, 100, source_id="draugur",
                                        center=Vector2(player.pos), radius=12))
        steps(game, 3)
    elif rule == "dash_safe":
        for _ in range(2):
            player.iframes_ms = 0.0
            player.take_damage(1, "lava")
            game.events.flush()
    elif rule == "dark":
        room = quiet_room(run)
        put, spot = dark_pair(run, room)
        _place(run, put)
        set_oil(run, 20)
        steps(game, 2)
        d = run.spawn_enemy("draugur", spot)
        run._flush_spawn_queue()
        for _ in range(120):
            _place(run, put)
            d.pos = Vector2(spot)
            d.prev_pos = Vector2(spot)
            steps(game, 1)
            if shown(run) == "dark":
                break
    elif rule == "brazier_lit":
        b = next(b for b in run.braziers if not b.lit)
        b.interact(player)
    elif rule == "flare_what":
        player.flare_cooldown_ms = 0.0
        assert player.flare()
    elif rule == "low_oil":
        set_oil(run, 15)
    elif rule == "empty":
        set_oil(run, 0)
    elif rule == "shadow":
        set_oil(run, 0)
        run._shadow_ms = LAMP["shadow_delay_ms"] - 1.0
        steps(game, 2)
    elif rule in ("seal", "gate"):
        if rule == "gate":
            run.ctx.seals = 3
        _clear_room(game, run, run.floor.rooms_of_type("combat")[0])
    elif rule == "elite":
        _enter(run, run.floor.rooms_of_type("elite")[0])
    elif rule in ("rune", "merchant"):
        from solhvorf.entities.props import Npc, RuneStone
        cls = RuneStone if rule == "rune" else Npc
        prop = next(p for p in run.props if isinstance(p, cls))
        _place(run, prop.pos + Vector2(0, 40))
    elif rule == "silver":
        run.spawn_pickup("silver", Vector2(player.pos), 3)
    elif rule == "stairs":
        from solhvorf.entities.props import Stairs
        stairs = Stairs(Vector2(player.pos) + Vector2(40, 0))
        run.props.append(stairs)
        run.entities.append(stairs)
    elif rule == "stave":
        page = run.addons.get("staves").drop_page(player.pos)
        assert page is not None
        _place(run, page.pos + Vector2(0, 6))
        steps(game, 1)
        steps(game, 1, [kdown("e")])
        steps(game, 1, [kup("e")])
    else:
        raise AssertionError(rule)


@pytest.mark.parametrize("rule", RULES)
def test_each_card_once_at_trigger(rule):
    game = new_game()
    try:
        run = start(game)
        seen_id = guide.low_oil_seen_id(1) if rule == "low_oil" else f"g:{rule}"
        only(game, seen_id)
        protect(run)
        steps(game, 2)
        assert shown(run) is None
        _trigger(rule, game, run)
        steps_until(game, lambda: shown(run) == rule, 40)
        assert game.meta.hint_seen(seen_id)
        text = guide.card_text(rule)
        assert text is not None and card_fits(game.assets, text["title"], text["line"])
        if rule in URGENT:
            return
        assert run.guide.normal_shown == 1
        # Kveikjan aftur: spjaldið kemur ekki aftur (hvorki í biðröð né síðar).
        if rule in ("oil", "oil_get"):
            set_oil(run, 30)
        elif rule in AGAIN:
            _trigger(rule, game, run)
        steps(game, 20)
        assert all(r.card_id != rule for r in run.guide.queue)
        assert run.guide.normal_shown == 1
        assert not run.guide.request(rule)
    finally:
        game.close()


def test_shadow_card_every_time(game):
    run = start(game)
    protect(run)
    for _ in range(2):
        set_oil(run, 0)
        steps(game, 2)
        assert shown(run) == "empty"
        run._shadow_ms = LAMP["shadow_delay_ms"] - 1.0
        steps(game, 3)
        assert run.shadow is not None and shown(run) == "shadow"
        set_oil(run, 50)
        steps(game, 2)
        assert run.shadow is None
    # Nýtt run með sömu vistun: ★ birtist aftur.
    run = start(game)
    protect(run)
    set_oil(run, 0)
    run._shadow_ms = LAMP["shadow_delay_ms"] - 1.0
    steps(game, 3)
    assert shown(run) == "shadow"


def test_low_oil_three_times(game):
    run = start(game)
    protect(run)
    for n in range(1, 5):
        set_oil(run, 60)
        steps(game, 2)
        set_oil(run, 15)
        steps(game, 2)
        if n <= 3:
            assert shown(run) == "low_oil"
            assert game.meta.hint_seen(guide.low_oil_seen_id(n))
            run.guide.card.clear()
        else:
            assert shown(run) is None
            assert not game.meta.hint_seen("g:low_oil:4")


def test_one_card_at_a_time_gap_and_cap(game):
    run = start(game)
    protect(run)
    g = run.guide
    gap = guide.G("card_gap_ms")
    assert g.request("oil")
    g.update(FIXED_DT)
    assert shown(run) == "oil"
    for cid in ("silver", "rune", "merchant"):
        assert g.request(cid)
    assert not g.request("stairs")                  # bið mest 3
    assert [r.card_id for r in g.queue] == ["silver", "rune", "merchant"]
    for _ in range(30):                             # eitt í einu: hin bíða
        g.update(FIXED_DT)
        assert shown(run) == "oil" and len(g.queue) == 3
    # ★ birtist strax og venjulega spjaldið dofnar á sama stað.
    set_oil(run, 0)
    g.update(FIXED_DT)
    assert shown(run) == "empty" and g.card.fading is not None
    assert g.card.fading.card_id == "oil"
    # Næsta venjulega spjald: ekkert sést og 10 s frá því síðasta spjald fór að dofna.
    total = guide.G("card_in_ms") + guide.G("card_show_ms") + guide.G("card_out_ms")
    for _ in range(int(total / MS) + 2):
        g.update(FIXED_DT)
    assert g.card.idle
    waited = g.since_fade_ms
    assert waited is not None and 0 < waited < gap
    for _ in range(int((gap - waited) / MS) - 2):
        g.update(FIXED_DT)
        assert g.card.idle
    for _ in range(4):
        g.update(FIXED_DT)
    assert shown(run) == "silver" and g.normal_shown == 2
    # Mest 8 venjuleg spjöld í runi (★ teljast ekki með).
    g.queue = []
    for cid in ("rune", "merchant", "stairs", "elite", "seal", "gate"):
        g.card.clear()
        g.since_fade_ms = None
        assert g.request(cid)
        g.update(FIXED_DT)
        assert shown(run) == cid
    assert g.normal_shown == guide.G("card_max") == 8
    g.card.clear()
    g.since_fade_ms = None
    assert not g.request("telegraph")
    g.update(FIXED_DT)
    assert shown(run) is None and not game.meta.hint_seen("g:telegraph")
    set_oil(run, 30)
    set_oil(run, 15)                                # ★ low_oil birtist samt
    g.update(FIXED_DT)
    assert shown(run) == "low_oil" and g.normal_shown == 8


def test_queued_card_dropped_after_20_s_unmarked(game):
    run = start(game)
    g = run.guide
    g.request("oil")
    g.update(FIXED_DT)
    assert shown(run) == "oil"
    g.request("silver")
    g.card.dismiss()
    g.since_fade_ms = 0.0
    g.normal_shown = 1
    for _ in range(int(guide.G("queue_wait_ms") / MS) + 2):
        g.since_fade_ms = 0.0                       # biðin klárast aldrei (10 s)
        g.update(FIXED_DT)
    assert g.queue == [] and not game.meta.hint_seen("g:silver")
    assert g.request("silver")                      # getur komið aftur


# ── Verur og Bossar ───────────────────────────────
def test_creature_card_in_real_room(game):
    run = start(game)
    only(game, "g:e:draugur")
    protect(run)
    room = quiet_room(run)
    put = _open_tile_near_center(run, room)
    _place(run, put)
    steps(game, 2)
    d = run.spawn_enemy("draugur", put + Vector2(20, 0))
    run._flush_spawn_queue()
    steps_until(game, lambda: shown(run) == "e:draugur", 40)
    assert d.lit and game.meta.hint_seen("g:e:draugur")
    # Utan ljóss: ekkert spjald (ný vistun).
    g2 = new_game()
    try:
        run2 = start(g2)
        only(g2, "g:e:draugur")
        protect(run2)
        room2 = quiet_room(run2)
        put2, spot = dark_pair(run2, room2)
        _place(run2, put2)
        set_oil(run2, 10)
        steps(g2, 2)
        d2 = run2.spawn_enemy("draugur", spot)
        run2._flush_spawn_queue()
        for _ in range(90):
            _place(run2, put2)
            d2.pos = Vector2(spot)
            d2.prev_pos = Vector2(spot)
            steps(g2, 1)
            assert not d2.lit
        assert shown(run2) is None and not g2.meta.hint_seen("g:e:draugur")
    finally:
        g2.close()


def test_boss_card_until_first_win(game):
    def fight():
        run = start(game, biome=2)
        protect(run)
        boss = _enter_hall(game, run)
        assert boss is not None and boss.boss_id == "jolakottur"
        assert boss.fsm.state == "intro"
        steps(game, 30)
        assert shown(run) != "b:jolakottur"         # ekki í innkomunni
        boss.skip_intro()
        for _ in range(20):
            steps(game, 1)
            if shown(run) == "b:jolakottur":
                break
        return run

    only(game)                                      # allt séð: Boss-spjaldið kemur samt
    run = fight()
    assert shown(run) == "b:jolakottur" and game.meta.hint_seen("g:b:jolakottur")
    assert run.guide.normal_shown == 0              # telst ekki með í 8
    run = fight()                                   # næsti bardagi: aftur
    assert shown(run) == "b:jolakottur"
    game.meta.boss_defeated("jolakottur")
    run = fight()                                   # eftir fyrsta sigur: aldrei
    assert shown(run) is None


# ── Textarnir ─────────────────────────────────────
def test_all_36_texts_fit_card(game):
    texts = strings.GUIDE_TEXT
    assert len(texts) == 36
    assert set(RULES) <= set(texts) and len(RULES) == 18
    assert len([k for k in texts if k.startswith("e:")]) == 15
    assert len([k for k in texts if k.startswith("b:")]) == 3
    for key, entry in texts.items():
        assert entry["title"] and entry["line"], key
        assert card_fits(game.assets, entry["title"], entry["line"]), key
    assert texts["shadow"]["line"] == ("Hann verður ekki drepinn. Náðu í lýsi og hann hverfur "
                                       "um leið.")
    assert texts["e:draugur"]["title"] == strings.ENEMY_NAMES["draugur"]


def test_every_enemy_and_boss_has_card(game):
    for eid in ENEMIES:
        if eid == "skuggabaldur":
            assert guide.card_text("e:skuggabaldur") is None
            continue
        text = guide.card_text(f"e:{eid}")
        assert text is not None, eid
        assert card_fits(game.assets, text["title"], text["line"]), eid
    for bid in BOSSES:
        text = guide.card_text(f"b:{bid}")
        assert text is not None, bid
        assert card_fits(game.assets, text["title"], text["line"]), bid
    # Spjöld efnisskrárinnar (reg.enemy/reg.boss með card=) eru lesin við hvert kall.
    from solhvorf import content
    content.REGISTRY.cards[("enemy", "v10_gervi")] = ("Gervivera", "Hún hræðist ljósið.")
    try:
        assert guide.card_text("e:v10_gervi") == {"title": "Gervivera",
                                                  "line": "Hún hræðist ljósið."}
    finally:
        del content.REGISTRY.cards[("enemy", "v10_gervi")]
    assert guide.card_text("e:v10_gervi") is None


def test_hints_off_keeps_only_urgent(game):
    game.settings["hints"] = False
    run = start(game)
    hud = run.hud
    protect(run)
    assert hud.hint_text is None and hud.hint_queue == []
    assert not run.guide.floor_marks
    _enter(run, run.floor.rooms_of_type("combat")[0])
    steps(game, 30)
    assert hud.hint_text is None and not game.meta.hint_seen("attack")
    set_oil(run, 40)
    steps(game, 5)
    assert shown(run) is None and not game.meta.hint_seen("g:oil")
    set_oil(run, 0)
    steps(game, 2)
    assert shown(run) == "empty"                     # ★ birtist alltaf


def test_guide_never_uses_run_rng():
    """run.rng er eins eftir sömu skref með og án leiðsagnar, og guide/ minnist aldrei á
    rng."""
    src = pathlib.Path(inspect.getfile(guide)).parent
    for path in sorted(src.glob("*.py")):
        tree = ast.parse(path.read_text(encoding="utf-8"))
        names = {n.id for n in ast.walk(tree) if isinstance(n, ast.Name)}
        attrs = {n.attr for n in ast.walk(tree) if isinstance(n, ast.Attribute)}
        assert not any("rng" in x or "random" in x for x in names | attrs), path.name

    def play(with_guide):
        game = new_game()
        try:
            run = start(game)
            if not with_guide:
                run.guide.close()
                run.guide = None
            protect(run)
            room = run.floor.rooms_of_type("combat")[0]
            _enter(run, room)
            for i in range(420):
                ev = []
                if i % 12 == 0:
                    alive = [e for e in run.enemies if e.alive and not e.dead]
                    tgt = min(alive, key=lambda e: (e.pos - run.player.pos).length_squared(),
                              default=None)
                    aim = tgt.pos if tgt is not None else run.player.pos + Vector2(20, 0)
                    ox, oy = run.camera.offset()
                    sp = ((aim.x - ox) * 2, (aim.y - oy) * 2)
                    ev = [_mouse(pygame.MOUSEBUTTONDOWN, 1, sp)]
                elif i % 12 == 1:
                    ev = [_mouse(pygame.MOUSEBUTTONUP, 1, (640, 360))]
                if i == 150:
                    set_oil(run, 15)
                if i == 250:
                    set_oil(run, 0)
                game.step_frame(FIXED_DT, ev)
            shown_any = run.guide is not None and (run.guide.normal_shown > 0
                                                   or run.guide.card.card_id is not None)
            return run.rng.getstate(), shown_any, run.ctx.kills
        finally:
            game.close()

    a, shown_a, kills_a = play(True)
    b, _, kills_b = play(False)
    assert shown_a
    assert a == b and kills_a == kills_b


# ── Gólfmerking ───────────────────────────────────
def test_floor_marks_three_runs_not_in_floor_surface(game):
    from solhvorf.guide import floor_marks
    for k in range(1, 5):
        run = start(game)
        protect(run)
        g = run.guide
        floor = run.floor
        surface_before = pygame.image.tobytes(floor.surface, "RGB")
        assert g.marks_baked == 0                   # í fyrstu uppfærslu hæðarinnar
        steps(game, 1)
        assert g.marks_baked == (3 if k <= 3 else 0)
        if k <= 3:
            assert g.floor_marks and not game.meta.hint_seen(f"g:floor:{k}")
            # Merkingin er í floor_image (á eftir viðbótunum), aldrei í floor.surface.
            ref = floor.surface.copy()
            run.addons.bake_floor(ref)
            start_px = floor.start_room.center_px()
            x0 = int(start_px[0]) - guide.G("floor_gap") - 24
            y0 = int(start_px[1]) + guide.G("floor_dy") - 8
            box = pygame.Rect(x0, y0, 2 * guide.G("floor_gap") + 48, 16)
            a = pygame.image.tobytes(run.floor_image.subsurface(box), "RGB")
            b = pygame.image.tobytes(ref.subsurface(box), "RGB")
            assert a != b
            img = floor.surface.copy()
            assert floor_marks.bake(img, game.assets, start_px) == 3
            assert pygame.image.tobytes(floor.surface, "RGB") == surface_before
        else:
            assert not g.floor_marks
        run._floor_hooks()                          # krókarnir aftur: floor.surface óbreytt
        assert pygame.image.tobytes(floor.surface, "RGB") == surface_before
        # Sunna fer úr upphafsherberginu: runið telst (g:floor:k).
        other = next(r for r in floor.rooms if r is not floor.start_room
                     and r.type not in ("combat", "elite"))
        _place(run, _open_tile_near_center(run, other))
        steps(game, 20)
        assert game.meta.hint_seen(f"g:floor:{k}") == (k <= 3)
    # Run sem byrjar á 2. hæð: engin merking.
    g2 = new_game()
    try:
        run = start(g2, biome=2)
        assert not run.guide.floor_marks and run.guide.marks_baked == 0
    finally:
        g2.close()


def test_banner_ms(game):
    from solhvorf.core.events import EventBus
    from solhvorf.ui.hud import HUD
    hud = HUD(game.assets, EventBus(), None)
    hud.reset(6, 6, 100.0, 0, 1, "Hraunhellar")
    hud.banner("Innsigli brotið.")
    assert hud.banner_ms == TIMING["room_banner_ms"]
    hud.banner("Langur borði.", ms=2400)
    assert hud.banner_ms == 2400
    assert HUD.long_banner_ms() == guide.G("addon_banner_ms") == 2400
    # Löngu borðarnir fjórir (bragur, Galdraveður, Haugbúi, Boli) fá ms=long_banner_ms().
    root = pathlib.Path(inspect.getfile(guide)).parents[1] / "addons"
    for name in ("moods", "galdravedur", "haunts", "boli"):
        text = (root / f"{name}.py").read_text(encoding="utf-8")
        assert "hud.banner(" in text and "ms=hud.long_banner_ms()" in text, name
    # Bragur í alvöru bardaga: borðinn lifir 2400 ms.
    from solhvorf.scenes import base
    base.veteran(game)
    run = base.new_run(game, biome=1)
    room = base.room_of(run, "combat", index=base.FIGHT_ROOM_B1)
    run.addons.get("moods").force(room, "hrun")
    director = base.begin_fight(game, run, room)
    tough = base.add_enemy(run, "draugur", room.center_px(), room=room, director=director)
    tough.hp = 10 ** 6                              # bardaginn helst (enginn annar borði)
    banner = strings.MOOD_TEXT["banner"]["hrun"]
    assert run.hud.banner_text == banner
    steps(game, int(TIMING["room_banner_ms"] / MS) + 5)
    assert run.hud.banner_text == banner
    steps(game, int((2400 - TIMING["room_banner_ms"]) / MS) + 5)
    assert run.hud.banner_text != banner
