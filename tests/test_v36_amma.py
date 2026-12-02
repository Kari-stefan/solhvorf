"""test_v36_amma.py (v3 · V36): Amma talar, heimkoman, eftirmáli og sannur endir.

Viðmið pakkalýsingarinnar (PLAN-V3.md, V36) og efnisskjalsins (tools/v3/efni_V36.md):
línuvalið (hreint fall, forgangsröð, söguáfangar einu sinni, kaup aðeins ný), lína fyrir
hvert upptök sem getur drepið, allar línur rúmast í blöðrunni, blaðran úr cache og undir
3 ms (tímapróf), eftirmálinn einu sinni og hægt að sleppa, árin og titilskjárinn,
morgunroðinn aðeins í heimsókninni eftir sigur, Þrettándinn á stigi 13, og að ekkert
breytist án `game.gating`.
"""

import copy
import time

import pygame
from pygame.math import Vector2

from _state_helpers import _steps, _victory_summary, tap
from solhvorf import strings
from solhvorf.config import GARMENTS, HUB, WEAPONS
from solhvorf.meta import story

BUBBLE_LINES_MAX = 3            # efnisskjal V36: 2 línur, 3 leyfðar þegar 2 duga ekki
BUBBLE_W = 300


# ── Hjálp ─────────────────────────────────────────
def new_game(gating=True):
    from solhvorf.game import Game
    from solhvorf.meta.unlocks import install
    game = Game(headless=True, save_path=None, audio=False)
    if gating:
        install(game, gating=True)
    return game


def entry(result, killed_by=None, weapon="atgeir", biome=1, **kw):
    e = {"date": "2026-12-21T16:42:10", "weapon": weapon, "result": result,
         "biome_reached": biome, "rooms_cleared": 3, "time_s": 100.0, "kills": 5,
         "silver": 10, "runes": [], "seed": 1,
         "killed_by": killed_by if result == "death" else None}
    e.update(kw)
    return e


def played(save, runs=5, won=0, said=None, silver=0, history=()):
    save["stats"].update(runs_started=runs, runs_won=won)
    save["stats"]["runs_by_weapon"] = {"atgeir": runs}
    save["meta"]["silver"] = silver
    save["run_history"][:] = list(history)
    st = story.ensure_story(save)
    st["said"] = list(story.MILESTONES if said is None else said)
    return save


def cheapest_garment(save):
    from solhvorf.meta.next_goals import purchases
    return next(ident for _p, _o, _n, (kind, ident) in purchases(save) if kind == "garment")


def open_hub(game):
    from solhvorf.states.hub import HubState
    game.stack.switch(HubState(game))
    return game.stack.top


def feature(hub, name):
    from solhvorf.hub_features import feature_name
    for f in hub.features:
        if feature_name(type(f)) == name:
            return f
    raise AssertionError(name)


# ══ Línurnar ══════════════════════════════════════
def test_killed_by_line_for_every_lethal_source():
    missing = story.missing_killed_lines()
    assert missing == [], f"upptök án línu Ömmu (AMMA_LINES killed_by:<id>): {missing}"
    for sid in story.lethal_sources():
        opts = story.line_options(story.KILLED_PREFIX + sid)
        if opts:
            assert len(opts) == 2, sid
    # 3b: línur V34 eru skráðar hvort sem Djákninn er kominn í ENEMY_NAMES eða ekki
    assert len(story.line_options("killed_by:djakni")) == 2
    # Verur sem gera 0 damage fá enga línu (Tilberi, Skotta, Kertasníkir)
    for sid in ("tilberi", "skotta", "kertasnikir"):
        assert sid not in story.lethal_sources()


def test_all_keys_of_the_text_document_present():
    T = strings.AMMA_LINES
    for key in story.MILESTONES + ("afford_garment", "new_weapon"):
        assert isinstance(T[key], str) and T[key], key
    assert len(T["abandoned"]) == 2 and len(T["victory"]) == 4 and len(T["general"]) == 12
    for wid in ("atgeir", "sax", "slongva", "stafur", "rimmugygur", "bogi", "fotbitur"):
        assert T["weapon:" + wid], wid
    assert T["first_visit"] == "Farðu varlega, Sunna mín. Þetta er síðasti lampinn."
    assert T["afford_garment"] == "Ég á garn í {flík}. Komdu og talaðu við mig."
    assert T["general"][0] == "Mundu: tómur lampi kallar á Skuggabaldur."
    assert T["first_visit_hint"] == "Dyrnar út í nóttina eru efst í stofunni."
    assert len(story.table_lines("STORY_AFTER")) == 3
    assert story.table_lines("STORY_AFTER")[0] == "Sólin kom upp. Svo lengdi nóttina aftur."
    assert len(story.table_lines("EPILOGUE")) == 6
    assert len(story.table_lines("THRETTANDINN")) == 8
    credits = story.table_lines("CREDITS")
    assert credits[0] == "SÓLHVÖRF · 2026" and credits[-1] == "Takk fyrir að spila."


def test_every_line_fits_bubble():
    """Hver lína (afford_garment með hverju flíkurnafni) rúmast í blöðrunni: mest 300 px
    breið og mest 3 línur í letri V13; textinn er aldrei styttur."""
    from solhvorf.hub_features.amma_talar import (BUBBLE_MAX_W, BUBBLE_PAD_X, FONT_SIZE,
                                                  wrap_lines)
    game = new_game(gating=False)
    font = game.assets.font(FONT_SIZE)
    assert BUBBLE_MAX_W == BUBBLE_W
    too_long = []
    for key, text in story.all_lines():
        lines = wrap_lines(font, text, BUBBLE_MAX_W - 2 * BUBBLE_PAD_X)
        assert " ".join(lines) == " ".join(text.split()), key          # ekkert stytt
        widest = max(font.size(line)[0] for line in lines)
        if len(lines) > BUBBLE_LINES_MAX or widest > BUBBLE_MAX_W - 2 * BUBBLE_PAD_X:
            too_long.append((key, len(lines), font.size(text)[0]))
    assert too_long == []


def test_afford_garment_uses_accusative():
    """X28: {flík} er nafn flíkurinnar í þolfalli með litlum staf (efni_V36.md, kafli 2)."""
    T = strings.AMMA_LINES
    want = {"vettlingar": "vettlinga", "hufa": "húfu", "skor": "sauðskinnsskó",
            "sokkar": "sokka", "trefill": "trefil", "peysa": "lopapeysu"}
    assert set(want) == set(GARMENTS)
    for gid, acc in want.items():
        assert strings.GARMENT_NAMES_ACC[gid] == acc, gid
        assert story.garment_text(T["afford_garment"], gid) ==             f"Ég á garn í {acc}. Komdu og talaðu við mig.", gid
    assert story.garment_text(T["afford_garment"], "vettlingar") ==         "Ég á garn í vettlinga. Komdu og talaðu við mig."
    lines = [text for key, text in story.all_lines() if key == "afford_garment"]
    assert lines == [f"Ég á garn í {want[g]}. Komdu og talaðu við mig." for g in GARMENTS]


# ══ Valið ═════════════════════════════════════════
def test_amma_line_is_pure():
    game = new_game(gating=False)
    save = played(game.save_data, said=[], history=[entry("death", "draugur")])
    save["stats"]["deaths_by_source"] = {"draugur": 1}
    before = copy.deepcopy(save)
    for _ in range(3):
        story.amma_line(save)
        story.amma_choice(save)
    assert save == before


def test_priority_order():
    """Áfangi > kaup > viðbragð > almennt."""
    game = new_game(gating=False)
    save = played(game.save_data, runs=5, said=[], silver=10_000,
                  history=[entry("death", "draugur")])
    save["stats"]["deaths_by_source"] = {"draugur": 1}
    T = strings.AMMA_LINES
    # 1 · áfangi: fyrsti dauðinn
    assert story.amma_line(save) == ("first_death", T["first_death"])
    story.record_shown(save, story.amma_choice(save))
    # 2 · kaup: ódýrasta flíkin sem silfrið dugar í
    key, text = story.amma_line(save)
    assert key == "afford_garment"
    gid = cheapest_garment(save)
    # X28 (samsetning b7): {flík} í þolfalli (GARMENT_NAMES_ACC), ekki nefnifall
    assert text == T["afford_garment"].replace("{flík}", strings.GARMENT_NAMES_ACC[gid])
    # 3 · viðbragð: ekkert kaupanlegt
    save["meta"]["silver"] = 0
    assert story.amma_line(save) == ("killed_by:draugur", T["killed_by:draugur"][0])
    save["stats"]["deaths_by_source"]["draugur"] = 2           # til skiptis
    assert story.amma_line(save) == ("killed_by:draugur", T["killed_by:draugur"][1])
    # 4 · almennt: engin run-saga
    save["run_history"].clear()
    assert story.amma_line(save) == ("general", T["general"][5 % 12])
    save["stats"]["runs_started"] = 13
    assert story.amma_line(save) == ("general", T["general"][1])


def test_reactions_weapon_abandoned_victory():
    game = new_game(gating=False)
    T = strings.AMMA_LINES
    save = played(game.save_data, runs=7, won=5, history=[entry("victory", biome=3)])
    assert story.amma_line(save) == ("victory", T["victory"][5 % 4])
    save["run_history"][0] = entry("abandoned")
    assert story.amma_line(save) == ("abandoned", T["abandoned"][7 % 2])
    # fyrsta lokna run með vopni kemur í stað 3a–3d
    save["run_history"][0] = entry("death", "nykur", weapon="sax")
    save["stats"]["runs_by_weapon"]["sax"] = 1
    assert story.amma_line(save) == ("weapon:sax", T["weapon:sax"])
    # afbrigði V25 með eigin línu
    save["run_history"][0] = entry("death", "gattathefur")
    save["stats"]["deaths_by_source"] = {"gattathefur": 3}
    assert story.amma_line(save) == ("killed_by:gattathefur", T["killed_by:gattathefur"][0])


def test_milestone_said_once():
    game = new_game(gating=False)
    save = game.save_data
    T = strings.AMMA_LINES
    assert story.amma_line(save) == ("first_visit", T["first_visit"])
    choice = story.amma_choice(save)
    assert story.record_shown(save, choice) is True
    assert story.record_shown(save, choice) is False
    assert save["meta"]["story"]["said"] == ["first_visit"]
    assert story.amma_line(save)[0] != "first_visit"
    # Sigrar: win_1, svo win_2 — hvor einu sinni, í röð töflunnar
    played(save, runs=3, won=2, said=["first_visit", "first_death"],
           history=[entry("victory", biome=3)])
    save["stats"]["bosses_defeated"] = {}
    save["meta"]["bosses_defeated"] = {"natttroll": 0, "jolakottur": 0, "gryla": 0}
    seen = []
    for _ in range(4):
        choice = story.amma_choice(save)
        story.record_shown(save, choice)
        seen.append(choice.key)
    assert seen == ["win_1", "win_2", "victory", "victory"]
    assert save["meta"]["story"]["said"].count("win_1") == 1


def test_purchase_line_only_when_new():
    game = new_game(gating=False)
    save = played(game.save_data, silver=40)
    first = story.amma_choice(save)
    gid = cheapest_garment(save)
    assert first.key == "afford_garment" and first.mention == f"garment:{gid}:1"
    assert first.panel == "amma"
    story.record_shown(save, first)
    second = story.amma_choice(save)                    # næsta flík á sama verði
    assert second.key == "afford_garment" and second.mention != first.mention
    for gid in GARMENTS:                                # allar nefndar: ekkert nýtt
        story.ensure_story(save)["mentioned"].append(f"garment:{gid}:1")
    assert story.amma_choice(save).kind != story.PURCHASE
    # Ný kaup verða til (flíkin keypt, silfur dugar í næsta level): nefnd aftur
    save["meta"]["weapons_unlocked"] = list(WEAPONS)          # aðeins flíkur í boði
    save["meta"]["garments"][gid] = 1
    save["meta"]["silver"] = GARMENTS[gid]["costs"][1]
    nxt = story.amma_choice(save)
    assert nxt.key == "afford_garment" and nxt.mention == f"garment:{gid}:2"
    # Vopn: skilyrði uppfyllt og silfur dugar → new_weapon (spjald vopnakistunnar)
    for gid in GARMENTS:
        save["meta"]["garments"][gid] = len(GARMENTS[gid]["costs"])
    save["meta"]["weapons_unlocked"] = ["atgeir"]
    wid = next(w for w, cfg in WEAPONS.items() if w not in save["meta"]["weapons_unlocked"]
               and cfg.get("requires") is None)
    save["meta"]["silver"] = WEAPONS[wid]["cost"]
    w = story.amma_choice(save)
    assert (w.key, w.mention, w.panel) == ("new_weapon", f"weapon:{wid}", "weapons")


# ══ Blaðran í baðstofunni ═════════════════════════
def test_gating_off_changes_nothing():
    game = new_game(gating=False)
    hub = open_hub(game)
    _steps(game, 3)
    for name in ("amma_talar", "gluggi"):
        assert not feature(hub, name).active()
    assert game.save_data["meta"]["story"] == {"said": [], "mentioned": [], "year": 0,
                                               "endings": []}


def test_bubble_on_first_visit_and_near_amma():
    from solhvorf.hub_features.amma_talar import BUBBLE_MS, HINT_WALK_PX
    game = new_game()
    hub = open_hub(game)
    f = feature(hub, "amma_talar")
    assert f.active() and f.bubble_visible() and f.hint
    assert game.save_data["meta"]["story"]["said"] == ["first_visit"]
    _steps(game, int(BUBBLE_MS / 1000 * 60) + 2)
    assert not f.bubble_visible()
    # Sunna gengur að Ömmu: sama lína aftur, línan undir silfrinu hverfur eftir 60 px
    hub.player.pos = Vector2(hub.amma.pos) + Vector2(HUB["interact_radius"] - 4, 0)
    hub.player.prev_pos = Vector2(hub.player.pos)
    _steps(game, 2)
    assert f.bubble_visible() and f.choice.key == "first_visit"
    assert f.walked >= HINT_WALK_PX and not f.hint
    # E opnar áfram spjaldið hjá Ömmu; línan neðst í því
    tap(game, "e")
    assert hub.panel == "amma"
    hub.draw(game.screen, 1.0)


def test_bubble_not_over_sunna_hud_or_amma():
    game = new_game()
    played(game.save_data, history=[entry("death", "skuggabaldur")])
    game.save_data["stats"]["deaths_by_source"] = {"skuggabaldur": 1}
    story.on_run_ended(game, result="death")
    hub = open_hub(game)
    f = feature(hub, "amma_talar")
    _steps(game, 2)
    assert f.bubble_visible() and len(f.lines()) == 3
    rect, below = f.placement()
    assert not below
    assert rect.width <= BUBBLE_W
    assert rect.left >= 0 and rect.right <= 1280 and rect.top >= 0
    assert not rect.colliderect(pygame.Rect(0, 0, 240, 180))        # silfrið í HUD
    ox, oy = hub.camera.offset()
    amma_top = (int(hub.amma.pos.y) - 9 - oy) * 2
    assert rect.bottom <= amma_top
    # Sunna þar sem blaðran er: hún fer undir stólinn
    sx = (rect.centerx // 2) + ox
    sy = (rect.centery // 2) + oy
    hub.player.pos = Vector2(sx, sy)
    rect2, below2 = f.placement()
    assert below2 and rect2.top > rect.bottom


def test_bubble_cached_no_new_surfaces_and_under_3ms(monkeypatch):
    """Tímapróf (3 ms): blaðran og merkið úr cache; ekkert nýtt Surface í stöðugu ástandi."""
    from solhvorf.ui import pixelfont
    game = new_game()
    played(game.save_data, silver=40, history=[entry("death", "skuggabaldur")])
    story.on_run_ended(game, result="death")
    hub = open_hub(game)
    f = feature(hub, "amma_talar")
    _steps(game, 400)                      # upphitun: allir rammar Sunnu komnir í cache
    f.show()                               # blaðran aftur (sama lína) og merkið
    _steps(game, 15)
    assert f.bubble_visible() and f.mark == "amma"
    hub.draw(game.screen, 1.0)
    sizes = (len(f._cache), pixelfont.cache_size())
    made = []

    class Counting(pygame.Surface):
        def __init__(self, *a, **k):
            made.append(a)
            super().__init__(*a, **k)

    monkeypatch.setattr(pygame, "Surface", Counting)
    for _ in range(20):
        _steps(game, 1)
        hub.draw(game.screen, 1.0)
    monkeypatch.undo()
    assert made == []
    assert (len(f._cache), pixelfont.cache_size()) == sizes
    n, best = 60, None
    for _ in range(3):
        t0 = time.perf_counter()
        for _ in range(n):
            hub.draw(game.screen, 1.0)
        ms = (time.perf_counter() - t0) * 1000.0 / n
        best = ms if best is None else min(best, ms)
    assert best < 3.0, best


def test_purchase_marks_until_panel_opened():
    game = new_game()
    played(game.save_data, silver=40, history=[entry("death", "draugur")])
    story.on_run_ended(game, result="death")
    hub = open_hub(game)
    f = feature(hub, "amma_talar")
    assert f.choice.kind == story.PURCHASE and f.mark == "amma"
    gid = cheapest_garment(game.save_data)
    assert game.save_data["meta"]["story"]["mentioned"] == [f"garment:{gid}:1"]
    hub.open_panel("amma")
    _steps(game, 1)
    assert f.mark is None


# ══ Árin, eftirmálinn og endarnir ═════════════════
def _win(game):
    from solhvorf.states.victory import VictoryState
    game.stack.switch(VictoryState(game), summary=_victory_summary())
    _steps(game, 2)
    tap(game, "return")
    return game.stack.top


def test_epilogue_once_after_first_victory_and_skippable():
    from solhvorf.states.epilogue import EpilogueState
    from solhvorf.states.hub import HubState
    game = new_game()
    top = _win(game)
    assert isinstance(top, EpilogueState) and top.variant == "sol"
    assert game.save_data["meta"]["story"]["endings"] == ["sol"]
    assert 24_000 <= top.total_ms() <= 26_000
    tap(game, "escape")
    assert isinstance(game.stack.top, HubState)
    # Annar sigur: beint í baðstofuna
    assert isinstance(_win(game), HubState)
    assert game.save_data["meta"]["story"]["endings"] == ["sol"]
    # Enter sleppir líka; án slepps fer eftirmálinn sjálfur í baðstofuna
    game2 = new_game()
    _win(game2)
    tap(game2, "return")
    assert isinstance(game2.stack.top, HubState)
    game3 = new_game()
    ep = _win(game3)
    _steps(game3, int(ep.total_ms() / 1000 * 60) + 5)
    assert isinstance(game3.stack.top, HubState)


def test_victory_without_gating_goes_to_hub():
    from solhvorf.states.hub import HubState
    game = new_game(gating=False)
    assert isinstance(_win(game), HubState)
    assert game.save_data["meta"]["story"]["endings"] == []


def test_year_follows_wins_and_title_lines():
    from solhvorf.states.main_menu import MainMenuState, STORY_LINE_MS
    game = new_game()
    menu = MainMenuState(game)
    game.stack.switch(menu)
    assert menu.story_lines() == list(strings.STORY)
    _win(game)
    assert game.save_data["meta"]["story"]["year"] == 1 == game.save_data["stats"]["runs_won"]
    menu = MainMenuState(game)
    game.stack.switch(menu)
    lines = menu.story_lines()
    assert lines == list(strings.STORY) + story.table_lines("STORY_AFTER")
    menu.story_ms = len(strings.STORY) * STORY_LINE_MS + 10
    assert menu.story_index == len(strings.STORY)
    menu.draw(game.screen, 1.0)
    # Eldri vistun: year = runs_won við fyrstu hleðslu (uppfærslan v36_story_year)
    from solhvorf.content.packs import v36_amma
    old = {"stats": {"runs_won": 4}, "meta": {}}
    v36_amma.upgrade_year(old)
    assert old["meta"]["story"]["year"] == 4


def test_dawn_window_only_that_visit():
    game = new_game()
    played(game.save_data, won=1, history=[entry("victory", biome=3)])
    story.on_run_ended(game, result="victory")
    hub = open_hub(game)
    g = feature(hub, "gluggi")
    assert g.active() and g.dawn
    _steps(game, 2)
    hub.draw(game.screen, 1.0)
    # Næsta heimsókn (án nýs runs) og heimsókn eftir dauða: norðurljósin aftur
    hub = open_hub(game)
    assert not feature(hub, "gluggi").dawn
    story.on_run_ended(game, result="death")
    hub = open_hub(game)
    assert not feature(hub, "gluggi").dawn


def test_threttandinn_card_shows_star():
    from solhvorf.meta import unlocks as U
    from solhvorf.states.achievements import AchievementsState
    assert U.items_of("threttandinn") == [("decor", "jolastjarna"), ("look", "hvitt")]   # X21: V43
    assert U.unlock_of("threttandinn") == "Jólastjarna, Hvítt"
    game = new_game(gating=False)
    state = AchievementsState(game)
    game.stack.push(state)
    _steps(game, 1)
    assert state.opens_text("threttandinn") == "Opnar: Jólastjarna, Hvítt"


def test_threttandinn_on_level_13_win():
    from solhvorf.config import SKAMMDEGI
    from solhvorf.states.epilogue import EpilogueState
    assert SKAMMDEGI["max_level"] == story.THRETTANDINN_LEVEL
    game = new_game()
    save = game.save_data
    story.ensure_story(save)["endings"] = ["sol"]
    save["meta"]["skammdegi"] = {"open": 13, "selected": 13, "best": {"atgeir": 13}}
    top = _win(game)
    assert isinstance(top, EpilogueState) and top.variant == "threttandinn"
    assert save["meta"]["story"]["endings"] == ["sol", "threttandinn"]
    assert len(top.lines()) == 8
    _steps(game, 60 * 10)
    assert top.sveinn_positions()                       # sveinarnir á leiðinni
    top.draw(game.screen, 1.0)
    tap(game, "return")
    hub = game.stack.top
    assert feature(hub, "gluggi").star()                # jólastjarnan til frambúðar
    assert isinstance(_win(game), type(hub))            # aftur: enginn eftirmáli


def test_run_ended_listener_attached_by_game_startup():
    """Lagfæring (bylgja 7): hlustandinn á run_ended er pakkans (reg.listener; pakkinn
    flytur ekki inn meta/) og content.attach tengir hann í Game.__init__, svo hann er
    virkur í hverju runi, líka áður en baðstofan hefur verið opnuð."""
    from solhvorf import content
    from solhvorf.content.packs import v36_amma
    assert ("run_ended", v36_amma.on_run_ended) in content.REGISTRY.listeners
    assert story.on_run_ended is v36_amma.on_run_ended
    assert story.HOMECOMING_ATTR == v36_amma.HOMECOMING_ATTR
    game = new_game()
    try:
        assert getattr(game, story.HOMECOMING_ATTR, None) is None
        game.save_data["stats"]["runs_won"] = 2
        story.ensure_story(game.save_data)["year"] = 0
        game.events.emit("run_ended", result="death", time_s=1.0, silver=0, biome=1)
        game.events.flush()
        assert story.year_of(game.save_data) == game.save_data["stats"]["runs_won"] >= 2
        assert story.take_homecoming(game, "amma_talar") == "death"
        assert story.take_homecoming(game, "amma_talar") is None
    finally:
        game.close()
