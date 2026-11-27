"""V20 · Lokaskjár sem kennir og selur næsta run (PLAN-V3.md, pakki V20).

Þriðji hnappurinn og R, varnartíminn (lokaskjáir 1500 ms, rúnaval eftir Boss 500 ms),
mynd banamanns, „RÁÐ ÖMMU“, „NÆST“ (meta/next_goals.py), „Nýtt“, gögn runsins í
summary og staðfestingin í pásu (states/confirm.py).
"""

import copy

import pygame
import pytest
from pygame.math import Vector2

from solhvorf import strings
from solhvorf.config import FIXED_DT, GARMENTS, KEYS, SILVER, UI, WEAPONS, WINDOW, WORLD
from solhvorf.meta import next_goals as ng
from solhvorf.meta.save import default_save
from solhvorf.ui import layout

MS = FIXED_DT * 1000.0
L = layout.GAME_OVER
LV = layout.VICTORY_BUTTONS     # ákvörðun aðallotu (samsetning bylgju 4): sigurskjár


# ── Hjálparföll ───────────────────────────────────
def _key(etype, name):
    return pygame.event.Event(etype, key=pygame.key.key_code(name), mod=0, unicode="",
                              scancode=0)


def _tap(game, name):
    game.step_frame(FIXED_DT, [_key(pygame.KEYDOWN, name)])
    game.step_frame(FIXED_DT, [_key(pygame.KEYUP, name)])


def _steps(game, n):
    for _ in range(n):
        game.step_frame(FIXED_DT, [])


def _click(game, pos, button=1):
    pos = (int(pos[0]), int(pos[1]))
    game.step_frame(FIXED_DT, [
        pygame.event.Event(pygame.MOUSEMOTION, pos=pos, rel=(0, 0), buttons=(0, 0, 0)),
        pygame.event.Event(pygame.MOUSEBUTTONDOWN, pos=pos, button=button)])
    game.step_frame(FIXED_DT, [pygame.event.Event(pygame.MOUSEBUTTONUP, pos=pos,
                                                  button=button)])


def _summary(**kw):
    s = {"result": "death", "biome_index": 1, "biome": "hraun", "time_s": 125.0,
         "kills": 12, "damage_dealt": 340, "rooms_cleared": 2, "runes": [], "silver": 131,
         "seed": 42, "weapon": "atgeir", "killed_by": "draugur"}
    s.update(kw)
    return s


@pytest.fixture
def game():
    from solhvorf.game import Game
    g = Game(headless=True, audio=False)
    yield g
    g.close()


def _end_state(game, which, **kw):
    from solhvorf.states.game_over import GameOverState
    from solhvorf.states.victory import VictoryState
    if which == "victory":
        kw.setdefault("result", "victory")
        kw.setdefault("killed_by", None)
        kw.setdefault("biome_index", 3)
        kw.setdefault("biome", "hellir")
        state = VictoryState(game)
    else:
        state = GameOverState(game)
    game.stack.switch(state, summary=_summary(**kw))
    return state


def _run(game, **kw):
    from solhvorf.states.run import RunState
    game.stack.switch(RunState(game), seed=WORLD["fallback_seed"], **kw)
    return game.stack.top


def _die(game, run, source, limit=400):
    from solhvorf.states.game_over import GameOverState
    run.player.iframes_ms = 0.0
    run.player.take_damage(run.player.hp, source)
    for _ in range(limit):
        if isinstance(game.stack.top, GameOverState):
            break
        game.step_frame(FIXED_DT, [])
    assert isinstance(game.stack.top, GameOverState)
    return game.stack.top


# ── Varnartíminn ──────────────────────────────────
@pytest.mark.parametrize("which", ["game_over", "victory"])
def test_space_first_frame_does_nothing(game, which):
    state = _end_state(game, which)
    game.step_frame(FIXED_DT, [_key(pygame.KEYDOWN, "space")])
    assert game.stack.top is state
    game.step_frame(FIXED_DT, [_key(pygame.KEYUP, "space")])
    assert game.stack.top is state
    # Hamrað á Bil allan varnartímann: ekkert gerist
    n = 2
    while (n + 2) * MS < 1500:
        _tap(game, "space")
        n += 2
        assert game.stack.top is state
    # Enter virkar strax
    from solhvorf.states.hub import HubState
    _tap(game, "return")
    assert isinstance(game.stack.top, HubState)


@pytest.mark.parametrize("which", ["game_over", "victory"])
def test_space_works_after_guard(game, which):
    from solhvorf.states.hub import HubState
    state = _end_state(game, which)
    _steps(game, round(1500 / MS) + 2)
    assert state.anim_ms >= 1500
    _tap(game, "space")
    assert isinstance(game.stack.top, HubState)


def test_click_guard_1500_ms(game):
    from solhvorf.states.hub import HubState
    state = _end_state(game, "game_over")
    center = pygame.Rect(L["btn_hub"]["rect"]).center
    _steps(game, round(1000 / MS) - 1)
    _click(game, center)                     # smellt við 1000 ms
    assert game.stack.top is state
    _steps(game, round(600 / MS))
    assert state.anim_ms >= 1500
    _click(game, center)                     # smellt við 1600 ms
    assert isinstance(game.stack.top, HubState)


def test_click_guard_victory(game):
    from solhvorf.states.hub import HubState
    state = _end_state(game, "victory")
    center = pygame.Rect(LV["btn_hub"]["rect"]).center
    _click(game, center)
    assert game.stack.top is state
    _steps(game, round(1600 / MS))
    _click(game, center)
    assert isinstance(game.stack.top, HubState)


def _boss_choice(game):
    from solhvorf.states.rune_choice import RuneChoiceState
    run = _run(game)
    _steps(game, 2)
    offer = run.open_rune_choice(3, source="boss", can_skip=False,
                                 offer=["ur", "madur", "kaun"])
    top = game.stack.top
    assert isinstance(top, RuneChoiceState) and top.source == "boss"
    return run, top, offer


def test_boss_rune_choice_guard(game):
    run, top, offer = _boss_choice(game)
    middle = top.card_rects()[1].center
    game.step_frame(FIXED_DT, [_key(pygame.KEYDOWN, "space")])
    assert game.stack.top is top and run.ctx.runes == []
    game.step_frame(FIXED_DT, [_key(pygame.KEYUP, "space")])
    _click(game, middle)
    assert game.stack.top is top and run.ctx.runes == []
    # fókusinn (lyfting og bjarmi) kviknar ekki fyrr en eftir 500 ms
    assert all(top.focus_amount(i) == 0.0 for i in range(3))
    while top.age_ms < 500:
        _steps(game, 1)
        if top.age_ms < 500:
            assert all(top.focus_amount(i) == 0.0 for i in range(3))
    _steps(game, 6)
    assert top.focus_amount(top.focus) > 0.0
    _click(game, middle)
    assert game.stack.top is run and run.ctx.runes == [offer[1]]


@pytest.mark.parametrize("key,index", [("return", 0), ("1", 0), ("2", 1), ("3", 2)])
def test_boss_rune_choice_keys_work_at_once(game, key, index):
    run, top, offer = _boss_choice(game)
    game.step_frame(FIXED_DT, [_key(pygame.KEYDOWN, key)])
    assert game.stack.top is run and run.ctx.runes == [offer[index]]


def test_boss_rune_choice_a_d_move_focus_at_once(game):
    run, top, offer = _boss_choice(game)
    _tap(game, "d")
    _tap(game, "d")
    assert top.focus == 2
    _tap(game, "return")
    assert run.ctx.runes == [offer[2]]


def test_rune_stone_choice_has_no_guard(game):
    run = _run(game)
    _steps(game, 2)
    offer = run.open_rune_choice(3, offer=["ur", "madur", "kaun"])
    top = game.stack.top
    assert top.source == "rune_stone" and top.focus_amount(0) == 1.0
    game.step_frame(FIXED_DT, [pygame.event.Event(
        pygame.MOUSEBUTTONDOWN, pos=top.card_rects()[2].center, button=1)])
    assert run.ctx.runes == [offer[2]]


# ── R og þriðji hnappurinn ────────────────────────
def test_r_starts_run_same_weapon_new_seed(game):
    from solhvorf.states.run import RunState
    assert KEYS["again"] == ["r"]
    game.save_data["meta"]["weapons_unlocked"].append("sax")
    game.save_data["meta"]["selected_weapon"] = "sax"
    state = _end_state(game, "game_over", seed=42)
    game.step_frame(FIXED_DT, [_key(pygame.KEYDOWN, "r")])       # fyrsti ramminn
    top = game.stack.top
    assert isinstance(top, RunState) and len(game.stack) == 1
    assert top is not state and top.ctx.weapon == "sax"
    assert top.seed != 42 and 1 <= top.seed <= 2 ** 31 - 1
    assert top.ctx.biome_index == 1


def test_r_on_victory_and_run_ended_once(game):
    from solhvorf.states.run import RunState
    log = []
    game.events.subscribe("run_ended", lambda **d: log.append(d))
    game.meta.silver = 0
    _end_state(game, "victory", silver=10)
    game.step_frame(FIXED_DT, [_key(pygame.KEYDOWN, "r")])
    assert isinstance(game.stack.top, RunState)
    _steps(game, 3)
    assert len(log) == 1 and log[0]["result"] == "victory"
    assert game.meta.silver == int(10 * SILVER["kept_on_victory"]) + SILVER["victory_bonus"]


def test_three_buttons_and_focus(game):
    from solhvorf.states.run import RunState
    G = strings.GAME_OVER
    assert G["btn_again"] == "Aftur út í nóttina"
    rects = {"game_over": [(270, 620, 220, 52), (530, 620, 220, 52), (790, 620, 220, 52)],
             # ákvörðun aðallotu: á sigurskjá hægra megin svo Amma og Sunna sjáist
             "victory": [(530, 620, 220, 52), (790, 620, 220, 52), (1050, 620, 220, 52)]}
    for which in ("victory", "game_over"):
        state = _end_state(game, which)
        assert [b.label for b in state.buttons] == [G["btn_hub"], G["btn_menu"],
                                                    G["btn_again"]]
        assert [tuple(b.rect) for b in state.buttons] == rects[which]
        assert [b.focused for b in state.buttons] == [True, False, False]
    _tap(game, "d")
    _tap(game, "d")
    assert [b.focused for b in state.buttons] == [False, False, True]
    _tap(game, "d")                                  # aftast: helst
    assert state.buttons[2].focused
    _tap(game, "a")
    assert state.buttons[1].focused
    _tap(game, "d")
    _tap(game, "return")
    assert isinstance(game.stack.top, RunState) and len(game.stack) == 1


def test_victory_buttons_clear_of_amma_and_sunna(game):
    """Ákvörðun aðallotu (samsetning bylgju 4): á sigurskjánum skarast hnapparnir
    hvorki við Ömmu né Sunnu við bæinn (PEOPLE) né hver við annan og eru innan skjásins;
    smellur á hvern hnapp virkar á nýja staðnum."""
    from solhvorf.states.main_menu import MainMenuState
    from solhvorf.states.victory import (PEOPLE, PEOPLE_SCALE, _shared_layers,
                                         VictoryState)
    state = _end_state(game, "victory")
    assert isinstance(state, VictoryState)
    screen = pygame.Rect((0, 0), WINDOW)
    rects = [b.rect for b in state.buttons]
    people = []
    for (night, img, pos), (name, cx, feet) in zip(
            _shared_layers(WINDOW, game.assets)["people"], PEOPLE):
        r = img.get_bounding_rect().move(pos)
        assert r.w > 0 and abs(r.centerx - cx) <= PEOPLE_SCALE * 2, name
        people.append(r)
    for i, r in enumerate(rects):
        assert screen.contains(r)
        assert r.collidelist(people) == -1
        assert all(not r.colliderect(o) for o in rects[i + 1:])
    _steps(game, round(1600 / MS))
    _click(game, rects[1].center)                    # „Aðalvalmynd“ á nýja staðnum
    assert isinstance(game.stack.top, MainMenuState)


def test_again_button_label_fits(game):
    state = _end_state(game, "game_over")
    b = state.buttons[2]
    w = game.assets.font(layout.BUTTON_FONT).size(b.label)[0]
    assert w + 2 * (14 + 8) <= b.rect.w


# ── Mynd banamanns ────────────────────────────────
@pytest.mark.parametrize("killer,scale", [("draugur", 3), ("natttroll", 1), ("nykur", 2)])
def test_killer_sprite_fits_48_px(game, killer, scale):
    from solhvorf.sprites import EXTRA_SPRITES, SPRITES
    state = _end_state(game, "game_over", killed_by=killer)
    grid = (SPRITES.get(killer) or EXTRA_SPRITES[killer])["grid"]
    rect = state.killer_rect()
    assert rect.size == (len(grid[0]) * scale, len(grid) * scale)
    assert rect.w <= 48 and rect.h <= 48
    cause = state.cause_rect()
    assert rect.right == cause.left - 12
    assert rect.centery == L["cause"]["pos"][1]
    title = state.text_image(state.title_text(), L["title"]["size"], UI["text"]).get_rect(
        center=L["title"]["pos"])
    assert rect.top >= title.bottom                  # skarast ekki við titilinn
    assert rect.bottom <= L["stats"]["rect"][1]      # né töfluna
    # Myndin er teiknuð þegar orsakarlínan er komin inn
    _steps(game, 140)
    surf = pygame.Surface(WINDOW)
    state.draw(surf, 0.5)
    bg = pygame.Color("#0B0C12")
    assert any(surf.get_at((x, y)) != bg for x in range(rect.left, rect.right, 2)
               for y in range(rect.top, rect.bottom, 2))


@pytest.mark.parametrize("killer", [None, "lava", "dropasteinn", "glodagos", "xyz"])
def test_no_killer_sprite_without_sprite(game, killer):
    state = _end_state(game, "game_over", killed_by=killer)
    assert state.killer_rect() is None


# ── „RÁÐ ÖMMU“ ────────────────────────────────────
def _advice_fits(state):
    S = layout.GAME_OVER_SIDE
    rect = pygame.Rect(L["advice"]["rect"])
    lines = state.advice_lines()
    assert lines
    font = state.game.assets.font(S["body"]["size"])
    width = rect.w - 2 * S["pad"]
    assert all(font.size(line)[0] <= width for line in lines)
    bottom = state.side_text_bottom([(t, None, False) for t in lines])
    assert bottom <= rect.h - S["bottom_pad"], (lines, bottom)


def test_advice_for_all_22_sources(game):
    from solhvorf.states.game_over import death_tip
    ids = list(strings.ENEMY_NAMES)
    assert len(ids) >= 22
    for eid in ids:
        tip = death_tip({"killed_by": eid})
        assert tip, eid
        state = _end_state(game, "game_over", killed_by=eid)
        assert state.advice_text() == tip
        _advice_fits(state)
        # „{nafn} var utan ljóssins …“ rúmast líka
        state = _end_state(game, "game_over", killed_by=eid, killer_lit=False, oil=40.0)
        _advice_fits(state)


def test_advice_priority():
    from solhvorf.guide import card_text
    from solhvorf.states.game_over import death_tip
    T = strings.DEATH_TIPS
    assert death_tip({"killed_by": "skuggabaldur", "oil": 0.0, "killer_lit": False}) \
        == T["skuggabaldur"]
    assert death_tip({"killed_by": "draugur", "oil": 0.0, "killer_lit": False}) == T["empty"]
    assert death_tip({"killed_by": "draugur", "oil": 0, "killer_lit": None}) == T["empty"]
    assert death_tip({"killed_by": "draugur", "oil": 37.5, "killer_lit": False}) == \
        "Draugur var utan ljóssins. Kveiktu á eldstæði eða notaðu Blossa áður en þú berst."
    line = card_text("e:draugur")["line"]
    assert death_tip({"killed_by": "draugur", "oil": 37.5, "killer_lit": True}) == line
    assert death_tip({"killed_by": "draugur"}) == line
    assert death_tip({"killed_by": "gryla", "killer_lit": True}) == card_text("b:gryla")["line"]
    assert death_tip({"killed_by": "lava", "killer_lit": None, "oil": 5.0}) == T["lava"]
    assert death_tip({"killed_by": "dropasteinn"}) == T["dropasteinn"]
    assert death_tip({"killed_by": "glodagos"}) == T["glodagos"]
    assert death_tip({"killed_by": "xyz"}) is None
    assert death_tip({"killed_by": None}) is None
    assert death_tip({}) is None
    assert T["skuggabaldur"] == ("Skuggabaldur verður ekki drepinn. Hann hverfur um leið og "
                                 "lampinn fær lýsi.")
    assert T["empty"] == ("Lampinn var tómur. Í myrkri eru óvinir fljótari og þú sérð ekki "
                          "höggin koma.")


def test_advice_panel_only_on_game_over(game):
    state = _end_state(game, "victory", killed_by="draugur")
    assert state.advice_text() is None
    assert [p[0] for p in state.side_panels()] in (["next"], [])
    state = _end_state(game, "game_over", killed_by="xyz")
    assert "advice" not in [p[0] for p in state.side_panels()]


# ── „NÆST“ ────────────────────────────────────────
def _max_save():
    data = default_save()
    meta = data["meta"]
    for gid, cfg in GARMENTS.items():
        meta["garments"][gid] = len(cfg["costs"])
    meta["weapons_unlocked"] = list(WEAPONS)
    return data


def test_next_goals_five_saves():
    G = strings.GAME_OVER
    names = strings.ACHIEVEMENTS
    # 1. Ný vistun: vantar silfur í ódýrustu kaupin; afrek næst marki (allt 0: fyrst í röð)
    new = default_save()
    lines = ng.next_goals(new)
    assert lines[0] == ("Vantar 30 silfur í Sokkar", UI["text"])
    first = next(iter(ng.achievement_targets()))
    total = ng.achievement_targets()[first]
    text = G["next_ach"].format(name=names[first]["name"], n=0, total=total)
    opens = ng.unlock_text(first)                   # V21: „: opnar …“ ef afrekið opnar efni
    if opens:
        text += G["next_opens"].format(items=opens)
    assert lines[1] == (text, UI["text_dim"])
    assert len(lines) == 2 and not ng.affordable(new)
    # 2. Nóg silfur: ódýrustu kaupin sem silfrið dugar fyrir
    rich = default_save()
    rich["meta"]["silver"] = 1000
    assert ng.next_goals(rich)[0] == ("Þú hefur efni á: Sokkar (30)", UI["ok"])
    assert ng.affordable(rich)
    some = default_save()
    some["meta"]["silver"] = 45
    some["meta"]["garments"].update({"sokkar": 1, "trefill": 1})
    assert ng.next_goals(some)[0] == ("Þú hefur efni á: Vettlingar (40)", UI["ok"])
    # 3. Allt keypt: aðeins afrekið
    full = _max_save()
    full["meta"]["silver"] = 5000
    lines = ng.next_goals(full)
    assert len(lines) == 1 and lines[0][1] == UI["text_dim"]
    assert not ng.affordable(full)
    # 4. Afrek nærri marki
    near = default_save()
    near["achievements"]["dancer"]["progress"] = 95
    assert ng.next_goals(near)[1][0].startswith("Dansari 95 / 100")
    # 5. Allt búið: tómur listi
    done = _max_save()
    for entry in done["achievements"].values():
        entry["unlocked"] = True
    assert ng.next_goals(done) == []
    assert not ng.affordable(done)


def test_unlock_text_tolerates_import_error(monkeypatch):
    """Ákvörðun P (samsetning bylgju 4): unlock_text grípur ImportError (ekki aðeins
    ModuleNotFoundError) og skilar þá „“."""
    import builtins
    assert ng.unlock_text("first_night")             # V21 er komið: nöfn þess sem opnast
    real = builtins.__import__

    def fake(name, globals=None, locals=None, fromlist=(), level=0):
        if level == 1 and fromlist and "unlocks" in fromlist and \
                (globals or {}).get("__package__") == "solhvorf.meta":
            raise ImportError("cannot import name 'unlocks' (prófun)")
        return real(name, globals, locals, fromlist, level)

    monkeypatch.setattr(builtins, "__import__", fake)
    assert ng.unlock_text("first_night") == ""


def test_next_goals_weapon_needs_requirement():
    data = default_save()
    meta = data["meta"]
    for gid, cfg in GARMENTS.items():
        meta["garments"][gid] = len(cfg["costs"])
    meta["silver"] = 400
    meta["weapons_unlocked"] = ["atgeir", "sax"]
    # Slöngva (250) og Galdrastafur (350) þurfa sigraða Bossa: ekkert til að kaupa
    assert ng.purchases(data) == [] and not ng.affordable(data)
    meta["bosses_defeated"]["natttroll"] = 1
    assert ng.next_goals(data)[0] == ("Þú hefur efni á: Slöngva (250)", UI["ok"])
    meta["silver"] = 200
    assert ng.next_goals(data)[0] == ("Vantar 50 silfur í Slöngva", UI["text"])


def test_next_goals_pure_and_registered_goal(monkeypatch):
    data = default_save()
    data["meta"]["silver"] = 77
    before = copy.deepcopy(data)
    assert ng.next_goals(data) == ng.next_goals(data)
    assert data == before                           # breytir engu
    monkeypatch.setattr(ng, "_GOALS", [])
    ng.register_goal(lambda save: ("Skammdegi 1", UI["text"]))
    assert ng.next_goals(data)[2] == ("Skammdegi 1", UI["text"])
    ng.register_goal(lambda save: None)
    assert len(ng.next_goals(data)) == 3
    with pytest.raises(ValueError):
        ng.register_goal("ekki fall")


def test_next_panel_drawn_and_fits(game):
    S = layout.GAME_OVER_SIDE
    game.meta.silver = 0
    game.save_data["achievements"]["dancer"]["progress"] = 63
    state = _end_state(game, "game_over", silver=40)
    _steps(game, 2)                                  # run_ended afhent: 40 silfur inni
    goals = state.goals()
    assert goals[0] == ("Þú hefur efni á: Sokkar (30)", UI["ok"])
    lines = state.goal_lines()
    rect = pygame.Rect(L["next"]["rect"])
    assert state.side_text_bottom(lines) <= rect.h - S["bottom_pad"]
    font = game.assets.font(S["body"]["size"])
    assert all(font.size(t)[0] <= rect.w - 2 * S["pad"] for t, _, _ in lines)
    _steps(game, 240)
    surf = pygame.Surface(WINDOW)
    state.draw(surf, 0.5)
    assert tuple(surf.get_at((rect.x + 1, rect.centery)))[:3] == \
        tuple(pygame.Color(UI["line"]))[:3]          # rammi spjaldsins
    # Allt búið: ekkert spjald
    for entry in game.save_data["achievements"].values():
        entry["unlocked"] = True
    meta = game.save_data["meta"]
    for gid, cfg in GARMENTS.items():
        meta["garments"][gid] = len(cfg["costs"])
    meta["weapons_unlocked"] = list(WEAPONS)
    state = _end_state(game, "victory")
    _steps(game, 2)
    assert state.goals() == [] and state.side_panels() == []


# ── „Nýtt“ ────────────────────────────────────────
def test_new_line_records_and_achievements(game):
    from solhvorf.states.game_over import new_items, new_line
    G = strings.GAME_OVER
    data = default_save()
    data["achievements"]["first_light"]["unlocked"] = True
    start = {aid: (False, 0) for aid in data["achievements"]}
    s = _summary(biome_index=2, ach_start=start,
                 best_start={"highest_biome": 1, "best_time_s": None})
    items = new_items(s, data)
    assert items == ["Fyrsta ljósið opnað", "Lengst náð: 2. hæð"]
    assert new_line(items) == "Nýtt: Fyrsta ljósið opnað · Lengst náð: 2. hæð"
    # Sigur: besti tími (enginn áður, og betri en áður)
    s = _summary(result="victory", biome_index=3, time_s=1544.2, ach_start={},
                 best_start={"highest_biome": 3, "best_time_s": None})
    assert new_items(s, data) == ["Besti tími 25:44"]
    s["best_start"]["best_time_s"] = 1500.0
    assert new_items(s, data) == []
    s["best_start"]["best_time_s"] = 1600.0
    assert new_items(s, data) == ["Besti tími 25:44"]
    # Ekkert nýtt nema framvinda: afrekið sem færðist mest (hlutfall)
    data2 = default_save()
    data2["achievements"]["dancer"]["progress"] = 71
    data2["achievements"]["perseverance"]["progress"] = 3
    start = {aid: (False, 0) for aid in data2["achievements"]}
    start["dancer"] = (False, 63)
    start["perseverance"] = (False, 2)
    s = _summary(ach_start=start, best_start={"highest_biome": 1, "best_time_s": None})
    assert new_items(s, data2) == ["Þrautseigja 2 → 3 / 10"]
    start["perseverance"] = (False, 3)
    assert new_items(s, data2) == ["Dansari 63 → 71 / 100"]
    assert new_line(new_items(s, data2)) == "Nýtt: Dansari 63 → 71 / 100"
    # Ekkert: tómt
    start["dancer"] = (False, 71)
    assert new_items(s, data2) == [] and new_line([]) == ""
    # Án ach_start og best_start (próf búa summary til sjálf): ekkert
    assert new_items(_summary(), data) == []
    # Mest þrjú atriði; opnanir runsins (V21) fremst
    many = default_save()
    for aid in ("first_light", "daybreak", "untouched"):
        many["achievements"][aid]["unlocked"] = True
    s = _summary(biome_index=2, ach_start={aid: (False, 0) for aid in many["achievements"]},
                 best_start={"highest_biome": 1, "best_time_s": None})
    assert len(new_items(s, many)) == 3
    assert new_items(s, many, ["Útburður"])[0] == "Útburður"
    assert G["new"] == "Nýtt: {items}"


def test_new_line_from_game_unlocks(game):
    from solhvorf.states.game_over import unlock_names

    class _Unlocks:
        last_announced = [{"aid": "first_night", "items": [("enemy", "utburdur", "Útburður")]},
                          {"aid": "weather", "items": [("mood", "hrun", "Hrunhætta"),
                                                       ("mood", "glodagos", "Glóðagos")]}]

    assert unlock_names(game) == [] or hasattr(game, "unlocks")
    game.unlocks = _Unlocks()
    assert unlock_names(game) == ["Útburður", "Hrunhætta", "Glóðagos"]
    state = _end_state(game, "game_over")
    _steps(game, 2)
    assert "Útburður · Hrunhætta · Glóðagos" in state.new_text()


def test_new_line_drawn_in_ach_slot(game):
    data = game.save_data
    start = {aid: (bool(e.get("unlocked")), 0) for aid, e in data["achievements"].items()}
    state = _end_state(game, "game_over", biome_index=2, ach_start=start,
                       best_start={"highest_biome": 1, "best_time_s": None})
    _steps(game, 2)
    assert state.new_text() == "Nýtt: Lengst náð: 2. hæð"
    surf = pygame.Surface(WINDOW)
    _steps(game, 260)
    state.draw(surf, 0.5)
    x, y = L["ach"]["pos"]
    bg = pygame.Color("#0B0C12")
    assert any(surf.get_at((xx, yy)) != bg for xx in range(x - 100, x + 100, 2)
               for yy in range(y - 8, y + 8))


# ── Gögn runsins ──────────────────────────────────
def test_summary_has_new_keys_from_real_run(game):
    game.save_data["stats"]["highest_biome"] = 1
    run = _run(game, biome_index=2)
    _steps(game, 3)
    draugur = run.spawn_enemy("draugur", run.player.pos + Vector2(30, 0))
    run._flush_spawn_queue()
    run.player.iframes_ms = 0.0
    run.player.take_damage(1, draugur)
    _steps(game, 1)
    draugur.lit = False
    over = _die(game, run, draugur)
    s = over.summary
    assert s["killed_by"] == "draugur" and s["killer_lit"] is False
    assert isinstance(s["oil"], float) and s["oil"] > 0
    assert [h["source_id"] for h in s["hits"]] == ["draugur", "draugur"]
    assert all(set(h) == {"source_id", "amount", "oil"} for h in s["hits"])
    assert s["best_start"] == {"highest_biome": 1, "best_time_s": None}
    assert set(s["ach_start"]) == set(game.save_data["achievements"])
    assert over.advice_text().startswith("Draugur var utan ljóssins.")
    _steps(game, 3)
    assert "Lengst náð: 2. hæð" in over.new_text()


def test_summary_hazard_and_hits_capped(game):
    run = _run(game)
    _steps(game, 3)
    p = run.player
    p.max_hp = p.hp = 40
    for _ in range(8):
        p.iframes_ms = 0.0
        p.take_damage(1, "lava")
        _steps(game, 1)
    over = _die(game, run, "lava")
    s = over.summary
    assert s["killed_by"] == "lava" and s["killer_lit"] is None
    assert len(s["hits"]) == 5
    assert over.advice_text() == strings.DEATH_TIPS["lava"]


def test_killer_lit_of_projectile_owner():
    from types import SimpleNamespace
    from solhvorf.states.run import killer_lit_of
    owner = SimpleNamespace(lit=False)
    assert killer_lit_of(SimpleNamespace(lit=True)) is True
    assert killer_lit_of(SimpleNamespace(source=owner)) is False
    assert killer_lit_of(SimpleNamespace(source=None)) is None
    assert killer_lit_of("lava") is None and killer_lit_of(None) is None


# ── Staðfesting í pásu ────────────────────────────
def _pause_on(game, run, button_index):
    from solhvorf.states.pause import PauseState
    _tap(game, "escape")
    pause = game.stack.top
    assert isinstance(pause, PauseState)
    for _ in range(button_index):
        _tap(game, "s")
    assert pause.buttons[button_index].focused
    return pause


def test_confirm_after_30_s(game):
    from solhvorf.states.confirm import ConfirmState
    from solhvorf.states.hub import HubState
    from solhvorf.states.pause import PauseState
    from solhvorf.states.run import RunState
    log = []
    game.events.subscribe("run_ended", lambda **d: log.append(d))
    game.meta.silver = 0
    run = _run(game)
    _steps(game, 3)
    run.ctx.time_s = 31.0
    run.ctx.silver = 25
    pause = _pause_on(game, run, 2)                  # „Hætta í runi“
    _tap(game, "return")
    confirm = game.stack.top
    assert isinstance(confirm, ConfirmState)
    C = strings.CONFIRM
    assert confirm.title == "Hætta í runi?"
    assert confirm.body == ("Silfrið sem þú hefur safnað (25) leggst inn. Runið byrjar "
                            "ekki aftur þar sem frá var horfið.")
    assert [b.label for b in confirm.buttons] == [C["no"], C["yes"]] == \
        ["Nei, halda áfram", "Já, hætta"]
    assert confirm.buttons[0].focused
    _tap(game, "return")                             # Nei
    assert game.stack.top is pause and isinstance(game.stack.states[0], RunState)
    assert log == [] and not run._ended_sent
    # Esc og hægri smellur = Nei
    _tap(game, "return")
    assert isinstance(game.stack.top, ConfirmState)
    _tap(game, "escape")
    assert game.stack.top is pause
    _tap(game, "return")
    _click(game, (640, 650), button=3)             # utan allra hnappa
    assert game.stack.top is pause
    # Já: baðstofan, silfrið lagt inn einu sinni
    _tap(game, "return")
    _tap(game, "d")
    assert game.stack.top.buttons[1].focused
    _tap(game, "return")
    assert isinstance(game.stack.top, HubState) and len(game.stack) == 1
    _steps(game, 3)
    assert [d["result"] for d in log] == ["abandoned"]
    assert game.meta.silver == int(25 * SILVER["kept_on_death"])
    assert not any(isinstance(s, (PauseState, ConfirmState)) for s in game.stack.states)


def test_confirm_menu_after_room_cleared(game):
    from solhvorf.states.confirm import ConfirmState
    from solhvorf.states.main_menu import MainMenuState
    run = _run(game)
    _steps(game, 3)
    run.ctx.rooms_cleared = 1                        # tíminn < 30 s en herbergi hreinsað
    _pause_on(game, run, 3)                          # „Aðalvalmynd“
    _tap(game, "return")
    assert isinstance(game.stack.top, ConfirmState)
    _tap(game, "d")
    _tap(game, "return")
    assert isinstance(game.stack.top, MainMenuState) and len(game.stack) == 1


def test_no_confirm_early(game):
    from solhvorf.states.confirm import needs_confirm
    from solhvorf.states.hub import HubState
    run = _run(game)
    _steps(game, 3)
    assert run.ctx.time_s < 30 and run.ctx.rooms_cleared == 0
    assert not needs_confirm(run)
    _pause_on(game, run, 2)
    _tap(game, "return")
    assert isinstance(game.stack.top, HubState) and len(game.stack) == 1


def test_needs_confirm_thresholds():
    from types import SimpleNamespace
    from solhvorf.states.confirm import kept_silver_of, needs_confirm

    def run(t, rooms, silver=0, biome=1):
        return SimpleNamespace(ctx=SimpleNamespace(time_s=t, rooms_cleared=rooms,
                                                   silver=silver, biome_index=biome))

    assert not needs_confirm(run(29.9, 0))
    assert needs_confirm(run(30.0, 0))
    assert needs_confirm(run(1.0, 1))
    assert not needs_confirm(run(1.0, 0, biome=2))   # ekki eftir hæð
    assert not needs_confirm(None)
    assert kept_silver_of(run(0, 0, silver=37)) == int(37 * SILVER["kept_on_death"])


def test_confirm_state_alone(game):
    from solhvorf.states.base import GameState
    from solhvorf.states.confirm import ConfirmState
    called = []
    base = GameState(game)
    game.stack.switch(base)
    game.stack.push(ConfirmState(game, "Titill?", "Texti.", "Já", "Nei",
                                 lambda: called.append(1)))
    top = game.stack.top
    assert [b.label for b in top.buttons] == ["Nei", "Já"] and top.buttons[0].focused
    surf = pygame.Surface(WINDOW)
    top.draw(surf, 0.5)
    _click(game, pygame.Rect(layout.CONFIRM["btn_yes"]["rect"]).center)
    assert called == [1] and game.stack.top is base


def test_confirm_body_fits_panel(game):
    from solhvorf.states.confirm import ConfirmState
    C = layout.CONFIRM
    state = ConfirmState(game)
    game.stack.push(state, title=strings.CONFIRM["abandon_title"],
                    body=strings.CONFIRM["abandon_body"].format(n=99999),
                    yes=strings.CONFIRM["yes"], no=strings.CONFIRM["no"], on_yes=None)
    lines = state.body_lines()
    b = C["body"]
    assert b["top"] + len(lines) * b["line_h"] <= C["btn_no"]["rect"][1] - 8
    font = game.assets.font(b["size"])
    assert all(font.size(line)[0] <= b["wrap"] for line in lines)


# ── Afköst og cache ───────────────────────────────
@pytest.mark.parametrize("which", ["game_over", "victory"])
def test_side_panels_cached(game, monkeypatch, which):
    game.save_data["achievements"]["dancer"]["progress"] = 63
    state = _end_state(game, which)
    surf = pygame.Surface(WINDOW)
    for _ in range(400):
        _steps(game, 1)
    state.draw(surf, 0.5)
    assert state.side_panels()
    real = pygame.Surface

    def boom(*a, **k):
        raise AssertionError("ný Surface í teikningu skjásins")

    monkeypatch.setattr(pygame, "Surface", boom)
    for _ in range(20):
        _steps(game, 1)
        state.draw(surf, 0.5)
    monkeypatch.setattr(pygame, "Surface", real)
