"""V24 · Krossgötur (PLAN-V3.md, pakki V24).

Dráttur spilanna (`world/crossroads.py`), stiginn og regla fyrsta runs, valið á skjánum
(`states/crossroads.py`), hver gjöf og hver kvöð á ALVÖRU hæð (gildir á næstu hæð og er
horfin á hæðinni þar á eftir), verð Huldukonunnar (`merchant_price_mult`, sameiginlegt með
Skammdegi 9 í V26) og tákn kvaðarinnar í HUD. Stillanlegar tölur eru lesnar úr
`config.CROSSROADS`; aðeins reglur (t.d. „aldrei rautt“, 2 px net) eru bókstafir.
"""

from _state_helpers import *  # noqa: F401,F403

from solhvorf import config, strings
from solhvorf.config import BOSSES, MERCHANT, PALETTE, PLAYER
from solhvorf.world import crossroads as cw

CR = config.CROSSROADS
GIFTS = ("hjarta", "run", "blad", "silfur", "lysi", "afl")
CURSES = ("nattmyrkur", "mannfagnadur", "villuljos", "brothaett", "gustur", "tollur", "eltur")
LOCKED = ("brothaett", "gustur")
HISTORY_ENTRY = {"date": "2026-12-20T20:00:00", "weapon": "atgeir", "result": "death",
                 "biome_reached": 1, "rooms_cleared": 3, "time_s": 412.0, "kills": 20,
                 "silver": 40, "runes": ["fe"], "seed": 7, "killed_by": "draugur"}


# ── Hjálp ─────────────────────────────────────────
def _new_game(veteran=True, gating=None):
    from solhvorf.game import Game
    game = Game(headless=True)
    if veteran:
        game.save_data["run_history"].append(dict(HISTORY_ENTRY))
    if gating is not None:
        from solhvorf.meta.unlocks import install
        install(game, gating=gating)
    return game


def _start(game, seed=WORLD["fallback_seed"], biome_index=1, addon_classes=None):
    from solhvorf.states.run import RunState
    kwargs = {} if addon_classes is None else {"addon_classes": addon_classes}
    game.stack.switch(RunState(game), seed=seed, biome_index=biome_index, **kwargs)
    run = game.stack.top
    game.fx.clear()
    return run


def _addon(run):
    addon = run.addons.get("v24_krossgotur")
    assert addon is not None
    return addon


def _top_name(game):
    return type(game.stack.top).__name__


def _stairs_after_boss(game, run):
    """Boss hæðarinnar felldur á raunverulegu leiðinni; rúnaval valið; stiginn."""
    boss = _enter_hall(game, run)
    _kill_boss_and_wait(game, run, boss)
    tap(game, "1")
    assert game.stack.top is run
    _steps(game, 20)
    stairs = _run_stairs(run)
    assert len(stairs) == 1
    return stairs[0]


def _use_stairs(game, run, stairs):
    _place(run, stairs.pos + Vector2(PLAYER["interact_radius"] - 4, 0))
    _steps(game, 1)
    game.step_frame(FIXED_DT, [kdown("e")])
    game.step_frame(FIXED_DT, [kup("e")])


def _open_crossroads(game, run):
    stairs = _stairs_after_boss(game, run)
    _use_stairs(game, run, stairs)
    assert _top_name(game) == "CrossroadsState"
    return game.stack.top


def _choose(game, run, gift, curse):
    """Spilið (gjöf, kvöð) valið á hæðinni og skipt um hæð (sama leið og skjárinn)."""
    floor = run.ctx.biome_index
    _addon(run).resolve([(gift, curse)], 0)
    if game.stack.top is not run:               # Kefli álfanna: rúnavalið fyrst
        tap(game, "1")
    _steps(game, 1)
    game.fx.clear()
    assert run.ctx.biome_index == floor + 1
    return run


def _next(game, run):
    floor = run.ctx.biome_index
    run.next_floor()
    _steps(game, 1)
    game.fx.clear()
    assert run.ctx.biome_index == floor + 1


def _stat_value(curse, name):
    return CR["curses"][curse]["stats"][name][1]


def _gift_stat(gift, name):
    return CR["gifts"][gift]["stats"][name][1]


# ── Dráttur spilanna ──────────────────────────────
def test_draw_cards_deterministic_and_distinct():
    gifts, curses = cw.gift_ids(), cw.curse_ids()
    assert gifts == GIFTS and curses == CURSES
    assert CR["salt"] == 0xC055
    seen_g, seen_c = set(), set()
    for seed in range(1000):
        for floor in (1, 2):
            cards = cw.draw_cards(seed, floor, gifts, curses)
            assert cards == cw.draw_cards(seed, floor, gifts, curses)
            assert len(cards) == 2
            (g1, c1), (g2, c2) = cards
            assert g1 != g2 and c1 != c2
            seen_g.update((g1, g2))
            seen_c.update((c1, c2))
    assert seen_g == set(GIFTS) and seen_c == set(CURSES)
    # Eigin slembiröð: Random(mix_seed(seed, hæð) ^ salt)
    import random
    from solhvorf.core.rng import mix_seed
    rng = random.Random(mix_seed(123, 2) ^ 0xC055)
    g, c = rng.sample(list(gifts), 2), rng.sample(list(curses), 2)
    assert cw.draw_cards(123, 2, gifts, curses) == list(zip(g, c))


def test_locked_curses_never_drawn_with_gating():
    game = _new_game(veteran=True, gating=True)
    opened = cw.open_curses(game)
    assert all(c not in opened for c in LOCKED) and len(opened) == 5
    for seed in range(1000):
        for _g, c in cw.draw_cards(seed, 1 + seed % 2, cw.gift_ids(), opened):
            assert c not in LOCKED
    # Kvaðirnar tvær opnast með Bolanum (V21: reg.unlock("kvod", id, "boli_slain", nafn))
    from solhvorf.meta import unlocks as U
    # X21 (samsetning b6): V29 opnar Svip líka með Bolanum (efnispakkinn á eftir V24)
    assert U.items_of("boli_slain") == [("kvod", "brothaett"), ("kvod", "gustur"),
                                        ("enemy", "svipur")]
    assert U.item_name("kvod", "brothaett") == "Brothætt"
    game.save_data["meta"]["unlocks"] += ["kvod:brothaett", "kvod:gustur"]
    assert cw.open_curses(game) == list(CURSES)
    # Hlið af (--smoke): allt opið
    off = _new_game(veteran=True)
    assert cw.open_curses(off) == list(CURSES)


def test_texts_and_numbers_from_package():
    C = strings.CROSSROADS
    assert C["title"] == "KROSSGÖTUR"
    assert C["line"] == "Álfarnir koma úr öllum áttum. Sá sem þiggur geldur þess."
    assert C["silence"] == "Þegja til dögunar"
    assert C["silence_text"] == "Þú situr kyrr og svarar engu. +1 líf."
    assert C["hint"] == "[1] [2] velja · [3] þegja · [Esc] þegja"
    assert cw.banner_text("nattmyrkur") == "Kvöð: Náttmyrkur"     # samsetning b5 (V24 A)
    assert [C["gifts"][g]["name"] for g in GIFTS] == [
        "Hjartagull", "Kefli álfanna", "Álfablað", "Álfagull", "Lýsiskútur", "Álfastál"]
    assert [C["curses"][c]["name"] for c in CURSES] == [
        "Náttmyrkur", "Mannfagnaður", "Villuljós", "Brothætt", "Gustur", "Tollur", "Eltur"]
    assert C["gifts"]["lysi"]["text"] == "Lampinn fylltur og tunnur gefa +15 lýsi á næstu hæð."
    assert C["curses"]["tollur"]["text"] == ("Huldukonan tvöfaldar verð og kistan gefur "
                                            "ekkert silfur.")
    assert C["curses"]["brothaett"]["text"] == "−2 hámarkslíf á þessari hæð."


# ── Stiginn og regla fyrsta runs ──────────────────
def test_first_run_has_no_crossroads():
    game = _new_game(veteran=False)
    run = _start(game)
    stairs = _stairs_after_boss(game, run)
    _use_stairs(game, run, stairs)
    assert run.ctx.biome_index == 2
    assert game.stack.top is run
    assert _addon(run).opened == 0


def test_stairs_open_crossroads_after_one_finished_run():
    game = _new_game()
    run = _start(game)
    addon = _addon(run)
    state = _open_crossroads(game, run)
    assert run.ctx.biome_index == 1                 # hæðaskiptin bíða valsins
    assert state.cards == addon.cards() == cw.draw_cards(run.ctx.seed, 1, GIFTS, CURSES)
    gift, curse = state.cards[1]
    assert state.choose(1)
    assert game.stack.top is run or _top_name(game) == "RuneChoiceState"
    assert addon.pending == {"floor": 2, "gift": gift, "curse": curse}
    assert run.ctx.biome_index == 1
    if game.stack.top is not run:
        tap(game, "1")
    _steps(game, 2)
    assert run.ctx.biome_index == 2
    # Takki [2] á skjánum velur seinna spilið (og hæðaskiptin fylgja í sama skrefi)
    game2 = _new_game()
    run2 = _start(game2)
    state2 = _open_crossroads(game2, run2)
    game2.step_frame(FIXED_DT, [kdown("2")])
    assert state2.resolved and state2.choice == 1
    assert _addon(run2).history == [(1,) + tuple(state2.cards[1])]
    assert addon.curse() == curse and addon.history == [(1, gift, curse)]
    # run.next_floor() (smoke og próf) skiptir áfram um hæð í einu skrefi
    run.next_floor()
    _steps(game, 1)
    assert run.ctx.biome_index == 3 and addon.curse() is None


def test_closing_without_choice_is_silence():
    for how in ("escape", "pop"):
        game = _new_game()
        run = _start(game)
        state = _open_crossroads(game, run)
        run.player.hp = 3
        if how == "escape":
            tap(game, "escape")
        else:
            game.stack.pop()
        assert state.resolved and state.result is None
        assert game.stack.top is run
        assert run.player.hp == 3 + CR["silence"]["heal"]
        _steps(game, 1)
        assert run.ctx.biome_index == 2
        addon = _addon(run)
        assert addon.history == [(1, None, None)] and addon.curse() is None
        assert addon.pending is None


def test_key_three_is_silence_and_mouse_picks_card():
    game = _new_game()
    run = _start(game)
    _open_crossroads(game, run)
    run.player.hp = 2
    tap(game, "3")
    assert game.stack.top is run and run.player.hp == 3
    _steps(game, 1)
    assert run.ctx.biome_index == 2
    # Mús: smellur á spil 1
    from solhvorf.states.crossroads import card_rect
    game2 = _new_game()
    run2 = _start(game2)
    state = _open_crossroads(game2, run2)
    pos = card_rect(0).center
    game2.step_frame(FIXED_DT, [pygame.event.Event(pygame.MOUSEMOTION, pos=pos, rel=(0, 0),
                                                   buttons=(0, 0, 0))])
    game2.step_frame(FIXED_DT, [_mouse(pygame.MOUSEBUTTONDOWN, 1, pos)])
    game2.step_frame(FIXED_DT, [_mouse(pygame.MOUSEBUTTONUP, 1, pos)])
    assert state.resolved and state.choice == 0
    assert _addon(run2).history == [(1,) + tuple(state.cards[0])]


def test_no_crossroads_after_gryla():
    from solhvorf.states.victory import VictoryState
    game = _new_game()
    run = _start(game)
    _floor3(game)
    addon = _addon(run)
    assert not addon.can_open()
    run2, boss = run, _enter_hall(game, run)
    boss.skip_intro()
    _steps(game, 2)
    boss.die()
    for _ in range(600):
        game.step_frame(FIXED_DT, [])
        assert _top_name(game) != "CrossroadsState"
        if isinstance(game.stack.top, VictoryState):
            break
    assert isinstance(game.stack.top, VictoryState)
    assert addon.opened == 0 and run2.ctx.biome_index == 3


def test_crossroads_not_on_test_room_or_when_overlay_open():
    game = _new_game()
    run = _start(game)
    addon = _addon(run)
    from solhvorf.states.pause import PauseState
    game.stack.push(PauseState(game), run=run)
    assert not addon.can_open()
    game.stack.pop()
    assert addon.can_open()


# ── Gjafirnar ─────────────────────────────────────
def test_gift_hjarta_now_and_capped():
    game = _new_game()
    run = _start(game)
    p = run.player
    p.hp = 2
    _choose(game, run, "hjarta", "villuljos")
    assert p.max_hp == PLAYER["max_hp"] + CR["gifts"]["hjarta"]["max_hp"] and p.hp == p.max_hp
    _next(game, run)
    assert p.max_hp == PLAYER["max_hp"] + CR["gifts"]["hjarta"]["max_hp"]   # varanlegt
    game = _new_game()
    run = _start(game)
    run.player.max_hp = PLAYER["hp_cap"] - 1
    _addon(run).resolve([("hjarta", "villuljos")], 0)
    assert run.player.max_hp == PLAYER["hp_cap"] == run.player.hp


def test_gift_run_opens_three_runes_then_floor():
    from solhvorf.states.rune_choice import RuneChoiceState
    game = _new_game()
    run = _start(game)
    _addon(run).resolve([("run", "villuljos")], 0)
    top = game.stack.top
    assert isinstance(top, RuneChoiceState)
    assert len(top.offer) == CR["gifts"]["run"]["offer"] == 3
    assert not top.can_skip and top.source == "crossroads"
    _steps(game, 3)
    assert run.ctx.biome_index == 1                 # hæðaskiptin á eftir rúnavalinu
    rune = top.offer[0]
    tap(game, "1")
    _steps(game, 1)
    assert run.ctx.biome_index == 2 and run.ctx.rune_manager.has(rune)


def test_gift_blad_page_at_feet_next_floor_only():
    game = _new_game()
    run = _start(game)
    staves = run.addons.get("staves")
    _choose(game, run, "blad", "villuljos")
    assert len(staves.pages) == 1
    page = staves.pages[0]
    assert (page.pos - run.player.pos).length() <= 3 * TILE
    _next(game, run)
    assert staves.pages == []


def test_gift_silfur_now():
    game = _new_game()
    run = _start(game)
    run.ctx.silver = 5
    log = _record(game, "silver_changed")
    _addon(run).resolve([("silfur", "villuljos")], 0)
    assert run.ctx.silver == 5 + CR["gifts"]["silfur"]["silver"]
    game.events.flush()
    assert log[-1][1]["silver"] == run.ctx.silver


def test_gift_lysi_fills_now_and_barrels_next_floor():
    game = _new_game()
    run = _start(game)
    lantern = run.player.lantern
    lantern.spend(lantern.oil - 10, "debug")
    _choose(game, run, "lysi", "villuljos")
    base = LAMP["barrel_oil"]
    add = _gift_stat("lysi", "barrel_oil")
    assert run.stat("barrel_oil", base) == base + add
    # Alvöru tunna gefur base + 15
    lantern.spend(lantern.oil - 10, "debug")
    barrel = run.barrels[0]
    barrel.interact(run.player)
    assert lantern.oil == 10 + base + add
    _next(game, run)
    assert run.stat("barrel_oil", base) == base


def test_gift_lysi_fills_lamp_immediately():
    game = _new_game()
    run = _start(game)
    lantern = run.player.lantern
    lantern.spend(lantern.oil - 12, "debug")
    _addon(run).resolve([("lysi", "villuljos")], 0)
    assert lantern.oil == lantern.max_oil


def test_gift_afl_damage_next_floor_only():
    game = _new_game()
    run = _start(game)
    before = run.stat("damage_bonus", 0.0)
    _choose(game, run, "afl", "villuljos")
    assert run.stat("damage_bonus", 0.0) == pytest.approx(
        before + _gift_stat("afl", "damage_bonus"))
    _next(game, run)
    assert run.stat("damage_bonus", 0.0) == pytest.approx(before)


# ── Kvaðirnar ─────────────────────────────────────
def test_curse_nattmyrkur_drain():
    game = _new_game()
    run = _start(game)
    lantern = run.player.lantern
    base = lantern.drain_mult
    _choose(game, run, "silfur", "nattmyrkur")
    assert lantern.drain_mult == pytest.approx(base * _stat_value("nattmyrkur", "drain_mult"))
    _next(game, run)
    assert lantern.drain_mult == pytest.approx(base)


def _fight_budgets(run):
    """Budget hvers bardagaherbergis í göngu-röð (hver bardagi hafinn og hreinsaður burt)
    og budget Elite-herbergisins."""
    out = []
    for room in run.floor.rooms_of_type("combat"):
        run._start_fight(room)
        out.append(run.director.budget)
        run._debug_kill_all()
        run.director.reset()
        run._fight_room = None
    elite = run.floor.rooms_of_type("elite")[0]
    run._start_fight(elite)
    elite_budget = run.director.budget
    run._debug_kill_all()
    run.director.reset()
    run._fight_room = None
    return out, elite_budget


def test_curse_mannfagnadur_budget_floor2_only():
    from solhvorf.world.biome import Biome
    game = _new_game()
    run = _start(game)
    _choose(game, run, "silfur", "mannfagnadur")
    add = _stat_value("mannfagnadur", "fight_budget")
    budgets, elite = _fight_budgets(run)
    assert list(Biome.get(2).budgets) == [10, 11, 12, 13]
    assert budgets == [b + add for b in Biome.get(2).budgets] == [13, 14, 15, 16]
    assert elite == Biome.get(2).elite_budget       # Elite-herbergi óbreytt
    _next(game, run)
    budgets, elite = _fight_budgets(run)
    assert budgets == list(Biome.get(3).budgets) == [14, 15, 16, 17]
    assert elite == Biome.get(3).elite_budget


def test_curse_villuljos_map_frame_only():
    game = _new_game()
    run = _start(game)
    _choose(game, run, "silfur", "villuljos")
    mm = run.minimap
    assert mm.blind and run.hud.minimap is mm
    for room in run.floor.rooms:
        room.state = "active"
    frame = mm.small_rect()

    def small(blind):
        mm.blind = blind
        surf = pygame.Surface(WINDOW)
        surf.fill((0, 0, 0))
        mm.draw_small(surf, run.floor, run.player.pos, reveal_all=True)
        return pygame.image.tobytes(surf.subsurface(frame), "RGB")

    def large(blind):
        mm.blind = blind
        surf = pygame.Surface(WINDOW)
        surf.fill((0, 0, 0))
        mm.draw_large(surf, pygame.Rect((0, 0), WINDOW), run.floor, run.player.pos, 8, True)
        return pygame.image.tobytes(surf, "RGB")

    from solhvorf.ui.widgets import draw_panel
    panel = pygame.Surface(WINDOW)
    panel.fill((0, 0, 0))
    draw_panel(panel, frame)
    assert small(True) == pygame.image.tobytes(panel.subsurface(frame), "RGB")
    assert small(False) != small(True)
    empty = pygame.Surface(WINDOW)
    empty.fill((0, 0, 0))
    assert large(True) == pygame.image.tobytes(empty, "RGB")
    assert large(False) != large(True)
    mm.blind = True
    # Vegvísir (reveal_map) breytir engu meðan kortið er blint
    run.reveal_map = True
    assert small(True) == pygame.image.tobytes(panel.subsurface(frame), "RGB")
    run.reveal_map = False
    _next(game, run)
    assert not mm.blind


def test_curse_brothaett_and_restore():
    game = _new_game()
    run = _start(game)
    p = run.player
    assert p.max_hp == p.hp == PLAYER["max_hp"]
    _choose(game, run, "silfur", "brothaett")
    cfg = CR["curses"]["brothaett"]
    assert p.max_hp == PLAYER["max_hp"] + cfg["max_hp"] and p.hp == p.max_hp
    _next(game, run)
    assert p.max_hp == PLAYER["max_hp"]
    assert p.hp == PLAYER["max_hp"] + cfg["max_hp"]      # engin lækning
    # minnst min_max_hp
    game = _new_game()
    run = _start(game)
    run.player.max_hp = 3
    run.player.hp = 3
    _choose(game, run, "silfur", "brothaett")
    assert run.player.max_hp == cfg["min_max_hp"] == run.player.hp
    _next(game, run)
    assert run.player.max_hp == 3


def test_brothaett_is_not_a_hit():
    game = _new_game()
    run = _start(game)
    log = _record(game, "player_hit", "hp_changed")
    lost = game.save_data["stats"]["hearts_lost"]
    _choose(game, run, "silfur", "brothaett")
    _steps(game, 2)
    assert [d for n, d in log if n == "player_hit"] == []
    assert any(n == "hp_changed" for n, _d in log)
    assert game.save_data["stats"]["hearts_lost"] == lost
    assert run.hud.max_hp == run.player.max_hp == PLAYER["max_hp"] - 2


def test_curse_gustur_snuffs_after_20s_floor2_only():
    game = _new_game()
    run = _start(game)
    _choose(game, run, "silfur", "gustur")
    snuff_ms = CR["curses"]["gustur"]["snuff_ms"]
    brazier = next(b for b in run.braziers if not b.lit)
    run.player.iframes_ms = 1e9
    run.player.lantern.drain_mult = 0.0
    brazier.ignite()
    _steps(game, 1)
    steps = round(snuff_ms / MS_PER_STEP)
    _steps(game, steps - 3)
    assert brazier.lit
    _steps(game, 6)
    assert not brazier.lit
    _next(game, run)
    run.player.lantern.drain_mult = 0.0
    brazier = next(b for b in run.braziers if not b.lit)
    brazier.ignite()
    _steps(game, steps + 10)
    assert brazier.lit


def test_curse_tollur_prices_and_chest():
    from solhvorf.states.merchant import MerchantState
    game = _new_game()
    run = _start(game)
    _choose(game, run, "silfur", "tollur")
    mult = _stat_value("tollur", "merchant_price_mult")
    shop = MerchantState(game)
    game.stack.push(shop, run=run)
    assert shop.cost("flask") == int(MERCHANT["flask"]["cost"] * mult + 0.5) == 40
    assert shop.cost("heart") == int(MERCHANT["heart"]["cost"] * mult + 0.5)
    assert shop.cost("rune") == int(MERCHANT["rune"]["cost"] * mult + 0.5)
    run.ctx.silver = 39
    assert not shop.can_buy("flask")
    run.ctx.silver = 40
    assert shop.buy(0) and run.ctx.silver == 0
    game.stack.pop()
    # Kistan gefur ekkert silfur (chest_silver_mult 0)
    assert run.stat("chest_silver_mult", 1.0) == _stat_value("tollur", "chest_silver_mult")
    chest = _props_of(run, "Chest")[0]
    before = run.ctx.silver
    chest.interact(run.player)
    game.events.flush()
    assert run.ctx.silver == before
    _next(game, run)
    shop = MerchantState(game)
    game.stack.push(shop, run=run)
    assert shop.cost("flask") == MERCHANT["flask"]["cost"]
    game.stack.pop()


def test_curse_eltur_oil_and_stat():
    game = _new_game()
    run = _start(game)
    lantern = run.player.lantern
    assert lantern.oil > CR["curses"]["eltur"]["oil_max"]
    _choose(game, run, "silfur", "eltur")
    assert lantern.oil == CR["curses"]["eltur"]["oil_max"]
    mult = _stat_value("eltur", "shadow_delay_ms")
    assert run.stat("shadow_delay_ms", LAMP["shadow_delay_ms"]) == \
        LAMP["shadow_delay_ms"] * mult == 4000
    _next(game, run)
    assert run.stat("shadow_delay_ms", LAMP["shadow_delay_ms"]) == LAMP["shadow_delay_ms"]


def test_curse_eltur_oil_not_raised():
    game = _new_game()
    run = _start(game)
    lantern = run.player.lantern
    lantern.spend(lantern.oil - 30, "debug")
    _choose(game, run, "silfur", "eltur")
    assert lantern.oil <= 30


def test_curse_eltur_shadow_comes_at_4000():
    """Bíður línu V25 í `_update_shadow` (self.stat("shadow_delay_ms", …))."""
    game = _new_game()
    run = _start(game)
    _choose(game, run, "silfur", "eltur")
    run.player.iframes_ms = 1e9
    lantern = run.player.lantern
    lantern.spend(lantern.oil, "debug")
    game.events.flush()
    delay = LAMP["shadow_delay_ms"] * _stat_value("eltur", "shadow_delay_ms")
    _steps(game, round(delay / MS_PER_STEP) - 3)
    assert _shadows(run) == []
    _steps(game, 6)
    assert len(_shadows(run)) == 1


def test_curse_banner_and_icon_on_next_floor():
    game = _new_game()
    run = _start(game)
    _choose(game, run, "silfur", "nattmyrkur")
    assert run.hud.banner_text == cw.banner_text("nattmyrkur")
    assert _addon(run).curse() == "nattmyrkur"


def test_tollur_and_skammdegi_share_price_key():
    """Skammdegi 9 (V26) margfaldar sama lykil (× 1,25); hér hermt með viðbót."""
    from solhvorf import addons
    from solhvorf.states.merchant import MerchantState

    class Skammdegi9(addons.Addon):
        def modify_stat(self, name, value):
            return value * 1.25 if name == "merchant_price_mult" else value

    game = _new_game()
    run = _start(game, addon_classes=list(addons.discover()) + [Skammdegi9])
    shop = MerchantState(game)
    game.stack.push(shop, run=run)
    assert shop.cost("flask") == 25 and shop.cost("heart") == 38      # int(37,5 + 0,5)
    game.stack.pop()
    _choose(game, run, "silfur", "tollur")
    shop = MerchantState(game)
    game.stack.push(shop, run=run)
    assert shop.cost("flask") == 50 and shop.cost("heart") == 75 and shop.cost("rune") == 150


def test_merchant_heart_heals_heart_heal_stat():
    from solhvorf import addons
    from solhvorf.states.merchant import MerchantState

    class AskaSleikir(addons.Addon):
        def modify_stat(self, name, value):
            return max(1, value // 2) if name == "heart_heal" else value

    game = _new_game()
    run = _start(game, addon_classes=list(addons.discover()) + [AskaSleikir])
    shop = MerchantState(game)
    game.stack.push(shop, run=run)
    assert shop.heart_heal() == 1
    run.player.hp = 2
    run.ctx.silver = 100
    assert shop.buy(1) and run.player.hp == 3
    surf = pygame.Surface(WINDOW)
    shop.draw(surf, 1.0)


def test_merchant_price_unchanged_without_curse():
    from solhvorf.states.merchant import MerchantState
    game = _new_game(veteran=False)
    run = _start(game)
    shop = MerchantState(game)
    game.stack.push(shop, run=run)
    assert [shop.cost(k) for k in ("flask", "heart", "rune")] == [
        MERCHANT[k]["cost"] for k in ("flask", "heart", "rune")]
    assert shop.heart_heal() == MERCHANT["heart"]["hp"]


# ── Teikning ──────────────────────────────────────
def test_curse_icon_6x6_on_2px_grid():
    from solhvorf.sprites import EXTRA_SPRITES
    elf = EXTRA_SPRITES[cw.ELF_SPRITE]["grid"]
    assert len(elf) == 16 and all(len(row) == 16 for row in elf)
    for curse in CURSES:
        grid = EXTRA_SPRITES[cw.icon_name(curse)]["grid"]
        assert len(grid) == 6 and all(len(row) == 6 for row in grid)
        assert all(ch == "." or ch in PALETTE for row in grid for ch in row)
        # aldrei rautt: kvöð er ekki árás
        assert not any(ch in ("r", "R") for row in grid for ch in row)
    x, y = CR["curse_icon_pos"]
    assert x % 2 == 0 and y % 2 == 0
    from solhvorf.addons.staves import HUD_ICON_POS, HUD_ICON_SIZE
    # undir stöfunum: 2 px ramminn flúttar við vinstri brún þeirra
    assert x - 2 == HUD_ICON_POS[0] and y - 2 >= HUD_ICON_POS[1] + HUD_ICON_SIZE
    game = _new_game()
    run = _start(game)
    addon = _addon(run)
    blank = pygame.Surface(WINDOW)
    blank.fill((0, 0, 0))
    addon.draw_screen(blank)
    assert pygame.image.tobytes(blank, "RGB") == bytes(WINDOW[0] * WINDOW[1] * 3)
    _choose(game, run, "silfur", "tollur")
    surf = pygame.Surface(WINDOW)
    surf.fill((0, 0, 0))
    addon.draw_screen(surf)
    rect = addon.icon_rect()
    assert rect.topleft == (x, y) and rect.size == (12, 12)
    sprite = game.assets.sprite(cw.icon_name("tollur"), outline=False)
    bg = pygame.Color(config.UI["panel"])
    for gy in range(6):
        for gx in range(6):
            block = {tuple(surf.get_at((x + 2 * gx + dx, y + 2 * gy + dy)))[:3]
                     for dx in (0, 1) for dy in (0, 1)}
            assert len(block) == 1
            c = sprite.get_at((gx, gy))
            want = (c.r, c.g, c.b) if c.a else (bg.r, bg.g, bg.b)
            assert block == {want}
    # ekkert utan táknsins og rammans
    frame = rect.inflate(4, 4)
    for py in range(0, 220, 2):
        for px in range(0, 120, 2):
            if not frame.collidepoint(px, py):
                assert tuple(surf.get_at((px, py)))[:3] == (0, 0, 0)


def test_screen_draws_texts_on_grid_and_never_red():
    game = _new_game()
    run = _start(game)
    state = _open_crossroads(game, run)
    surf = pygame.Surface(WINDOW)
    state.draw(surf, 1.0)
    from solhvorf.states.crossroads import CARD_Y, SILENCE_RECT, card_rect
    for i in range(2):
        r = card_rect(i)
        assert r.x % 2 == 0 and r.y % 2 == 0 and r.w % 2 == 0 and r.h % 2 == 0
    assert SILENCE_RECT.x % 2 == 0 and SILENCE_RECT.y % 2 == 0 and CARD_Y % 2 == 0
    red = pygame.Color(config.UI["danger"])
    for py in range(0, WINDOW[1], 3):
        for px in range(0, WINDOW[0], 3):
            assert tuple(surf.get_at((px, py)))[:3] != (red.r, red.g, red.b)
    # Engin ný Surface í kyrrstöðu: sama mynd tvisvar
    a = pygame.Surface(WINDOW)
    state.draw(a, 1.0)
    b = pygame.Surface(WINDOW)
    state.draw(b, 1.0)
    assert pygame.image.tobytes(a, "RGB") == pygame.image.tobytes(b, "RGB")


def test_addon_draws_nothing_in_test_room():
    game = _new_game()
    from solhvorf.states.run import RunState
    game.stack.switch(RunState(game), seed=WORLD["fallback_seed"], test_room=True)
    run = game.stack.top
    addon = _addon(run)
    addon.pending = {"floor": 1, "gift": "silfur", "curse": "tollur"}
    run._floor_hooks()
    surf = pygame.Surface(WINDOW)
    surf.fill((0, 0, 0))
    addon.draw_screen(surf)
    assert pygame.image.tobytes(surf, "RGB") == bytes(WINDOW[0] * WINDOW[1] * 3)
    assert not addon.can_open()


def test_bosses_two_and_three_floor_numbers():
    """Krossgötur eftir Boss 1. og 2. hæðar, ekki 3. (BIOME_ORDER hefur þrjár hæðir)."""
    from solhvorf.world.biome import BIOME_ORDER
    assert len(BIOME_ORDER) == 3 and len(BOSSES) >= 3
    game = _new_game()
    run = _start(game, biome_index=2)
    assert _addon(run).can_open()
    state = _open_crossroads(game, run)
    assert state.cards == cw.draw_cards(run.ctx.seed, 2, GIFTS, CURSES)
