"""V44 · Seed-innsláttur (PLAN-V3.md, V44; D9): `hub_features/seed.py`, línurnar í spjaldi
Kertanna (V26) og `Game.start_run(seed=…)`.

Vistun aðeins í minni (`Game(headless=True, save_path=None)`); ekkert er skrifað á disk.
`test_seed_run_keeps_best_time` þarf kóðabút V44 í `solhvorf/meta/stats.py` (`mode` í
run-sögu, `best_time_s` aðeins í "normal") og fellur þar til samsetningin setur hann inn.
"""

import pygame
import pytest
from pygame.math import Vector2

from solhvorf import hub_features
from solhvorf.config import FIXED_DT
from solhvorf.hub_features import SLOTS
from solhvorf.hub_features import seed as seed_mod

HISTORY_SEED = 1977


def _game():
    from solhvorf.game import Game
    return Game(headless=True, save_path=None, audio=False)


def _entry(seed=HISTORY_SEED):
    return {"date": "2026-12-20T21:42:33", "weapon": "atgeir", "result": "death",
            "biome_reached": 1, "rooms_cleared": 3, "time_s": 312.4, "kills": 17,
            "silver": 41, "runes": [], "seed": seed, "killed_by": "draugur"}


def _setup(game, open_=0, history=True):
    game.save_data["meta"]["skammdegi"] = {"open": open_, "selected": 0, "best": {}}
    game.save_data["run_history"][:] = [_entry()] if history else []


def _step(game, events=None):
    game.step_frame(FIXED_DT, list(events or []))


def _key(code, down=True):
    return pygame.event.Event(pygame.KEYDOWN if down else pygame.KEYUP, key=code, mod=0)


def _tap(game, code):
    _step(game, [_key(code)])
    _step(game, [_key(code, down=False)])


def _type(game, digits, keypad=False):
    for ch in digits:
        code = (getattr(pygame, "K_KP" + ch) if keypad else pygame.key.key_code(ch))
        _tap(game, code)


def _hub(open_=0, history=True):
    game = _game()
    _setup(game, open_, history)
    game.open_hub()
    game.fx.clear()
    hub = game.stack.top
    hub.player.pos = Vector2(SLOTS["kertin"]["pos"]) + Vector2(0, 8)
    hub.player.prev_pos = Vector2(hub.player.pos)
    _step(game)
    _step(game)
    return game, hub


def _open(game, hub):
    _tap(game, pygame.K_e)
    assert hub.panel in ("seed", "kertin"), hub.panel
    feature = hub.panel_feature()
    entry = feature.entry if hub.panel == "seed" else feature.seed_entry()
    return feature, entry


# ── Innsláttur ────────────────────────────────────
@pytest.mark.parametrize("open_", [0, 2])
def test_typed_seed_starts_run_with_that_seed(open_):
    from solhvorf.states.run import RunState
    game, hub = _hub(open_=open_)
    _feature, entry = _open(game, hub)
    _type(game, "20261221")
    assert entry.text == "20261221"
    _tap(game, pygame.K_RETURN)
    run = game.stack.top
    assert isinstance(run, RunState)
    assert run.ctx.seed == 20261221 and run.seed == 20261221
    assert game.run_mode == "seed"
    assert game.stats.run_mode == "seed"
    # Innslegið seed gildir eitt run: næsta run (dyrnar, „Aftur“) er venjulegt
    game.start_run()
    assert game.run_mode == "normal" and game.stack.top.ctx.seed != 20261221 or \
        game.run_mode == "normal"
    game.close()


def test_backspace_and_ten_digit_limit():
    game, hub = _hub()
    _feature, entry = _open(game, hub)
    _type(game, "123456789012")
    assert entry.text == "1234567890"          # mest 10 tölustafir
    _tap(game, pygame.K_BACKSPACE)
    _tap(game, pygame.K_BACKSPACE)
    assert entry.text == "12345678"
    _type(game, "90", keypad=True)              # talnaborðið
    assert entry.text == "1234567890"
    for _ in range(12):
        _tap(game, pygame.K_BACKSPACE)
    assert entry.text == ""
    _tap(game, pygame.K_RETURN)                 # tómt svið: ekkert gerist
    assert game.stack.top is hub and hub.panel == "seed"
    # 1–3 eru pick_1–pick_3: baðstofan gerir ekkert við þær, spjaldið les þær sem tölur
    _type(game, "123")
    assert entry.text == "123" and hub.panel == "seed"
    game.close()


@pytest.mark.parametrize("digits", ["2147483648", "0", "9999999999", "0000"])
def test_out_of_range_rejected(digits):
    game, hub = _hub()
    _feature, entry = _open(game, hub)
    _type(game, digits)
    _tap(game, pygame.K_RETURN)
    assert game.stack.top is hub and entry.error
    assert seed_mod.ui_text("range") == "Seed er tala frá 1 upp í 2147483647."
    _tap(game, pygame.K_BACKSPACE)              # villan hverfur við næstu breytingu
    assert not entry.error
    game.close()
    game, hub = _hub()
    _feature, entry = _open(game, hub)
    _type(game, "2147483647")                   # efri mörkin gilda
    _tap(game, pygame.K_RETURN)
    assert game.stack.top is not hub and game.stack.top.ctx.seed == 2147483647
    game.close()


def test_last_seed_fills_from_history():
    game, hub = _hub(open_=1)
    _feature, entry = _open(game, hub)
    assert entry.last() == HISTORY_SEED
    _tap(game, pygame.K_s)                      # línan „Síðasta seed“
    assert entry.focus == seed_mod.ROW_LAST
    _tap(game, pygame.K_RETURN)
    assert entry.text == str(HISTORY_SEED) and entry.focus == seed_mod.ROW_SEED
    _tap(game, pygame.K_RETURN)
    assert game.stack.top.ctx.seed == HISTORY_SEED and game.run_mode == "seed"
    game.close()
    # Tóm saga (Skammdegi opið): „Síðasta seed“ óvirk, fókusinn fer ekki þangað
    game, hub = _hub(open_=1, history=False)
    _feature, entry = _open(game, hub)
    assert entry.last() is None
    _tap(game, pygame.K_s)
    assert entry.focus == seed_mod.ROW_SEED
    game.close()


def _floor_signature(run):
    """Hæðin (tiles, tunnur, tengingar) og það sem hún býður (hlutir: kista, rúnasteinn,
    persóna, …, með stað)."""
    floor = run.floor
    tiles = [list(row) for row in floor.tiles]
    props = sorted((type(p).__name__, round(p.pos.x), round(p.pos.y))
                   for p in getattr(run, "props", []) if hasattr(p, "pos"))
    return (tiles, sorted(floor.barrels), sorted(floor.connections), floor.seed, props,
            run.ctx.weapon)


def test_same_seed_twice_same_floor_and_offers():
    sigs = []
    for _ in range(2):
        game = _game()
        _setup(game, 0)
        game.start_run(seed=777001)
        run = game.stack.top
        assert run.ctx.seed == 777001
        sigs.append(_floor_signature(run))
        game.close()
    assert sigs[0] == sigs[1]
    game = _game()
    game.start_run(seed=777002)
    other = _floor_signature(game.stack.top)
    game.close()
    assert other != sigs[0]


def test_seed_run_keeps_best_time():
    """Þarf kóðabút V44 í meta/stats.py (samsetning bylgju 9)."""
    game = _game()
    stats = game.save_data["stats"]
    stats["best_time_s"] = 500.0
    bus = game.events
    game.start_run(seed=4242)
    bus.flush()
    bus.emit("run_ended", result="victory", time_s=100.0, silver=10, biome=3)
    bus.flush()
    assert stats["best_time_s"] == 500.0         # seed-run telur ekki til besta tíma
    assert stats["runs_won"] == 1                # en allt annað telur
    assert game.save_data["run_history"][0]["mode"] == "seed"
    game.stack.clear()
    game.start_run()
    bus.flush()
    bus.emit("run_ended", result="victory", time_s=100.0, silver=10, biome=3)
    bus.flush()
    assert stats["best_time_s"] == 100.0
    assert game.save_data["run_history"][0]["mode"] == "normal"
    game.close()


def test_seed_feature_only_after_first_run_while_closed():
    from solhvorf.hub_features.kertin import Kertin
    from solhvorf.hub_features.seed import SeedFeature
    assert SeedFeature in hub_features.discover()
    # Tóm vistun: enginn [E]-staður fyrir seed, enginn hlutur á reitnum
    game, hub = _hub(open_=0, history=False)
    assert not any(isinstance(f, SeedFeature) for f in hub.active_features())
    assert all(getattr(p, "prompt_key", None) != "seed" for p in hub.props)
    assert hub.prompt_text() is None
    game.close()
    # Eitt lokið run, Skammdegi lokað: „[E] Seed“
    game, hub = _hub(open_=0, history=True)
    assert any(isinstance(f, SeedFeature) for f in hub.active_features())
    assert hub.prompt_text() == "[E] Seed"
    _open(game, hub)
    assert hub.panel == "seed"
    game.close()
    # Skammdegi opið: línurnar í spjaldi Kertanna, eiginleiki V44 óvirkur
    game, hub = _hub(open_=1, history=True)
    assert not any(isinstance(f, SeedFeature) for f in hub.active_features())
    assert any(isinstance(f, Kertin) for f in hub.active_features())
    assert hub.prompt_text() == "[E] Kertin"
    _feature, entry = _open(game, hub)
    assert hub.panel == "kertin" and entry.last() == HISTORY_SEED
    game.close()
    # --smoke: óvirkt
    game, hub = _hub(open_=0, history=True)
    game.smoke = True
    assert not any(isinstance(f, SeedFeature) for f in hub.active_features())
    game.close()


def test_kertin_candles_still_work_with_seed_lines():
    """A/D velja áfram stig Skammdegis; tölustafir og Backspace breyta ekki stiginu."""
    game, hub = _hub(open_=3)
    feature, entry = _open(game, hub)
    assert feature.selected() == 0
    _tap(game, pygame.K_d)
    _tap(game, pygame.K_d)
    assert feature.selected() == 2
    _type(game, "31")
    assert feature.selected() == 2 and entry.text == "31"
    _tap(game, pygame.K_ESCAPE)
    assert hub.panel is None
    game.close()


def test_strings_registered():
    from solhvorf import config, strings
    assert strings.SEED_UI["seed"] == "Seed"
    assert strings.SEED_UI["last_seed"] == "Síðasta seed"
    assert strings.SEED_UI["hint"] == "Enter: byrja run með þessu seed"
    assert strings.SEED_UI["replay"] == "endurspilun {name}"
    assert strings.PROMPTS["seed"] == "[E] Seed"
    assert strings.SETTINGS["record"] == "Skrá spilun"
    assert config.SETTINGS_ROWS_EXTRA["record"]["kind"] == "toggle"
    from solhvorf.meta.save import default_save
    assert default_save()["settings"]["record"] is True
