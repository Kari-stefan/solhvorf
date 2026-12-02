"""StatsTracker (kafli 18 og 25): 20 heildartölur og run-saga."""

from datetime import datetime

import pytest

from solhvorf.config import RUN_HISTORY_MAX
from solhvorf.core.events import EventBus
from solhvorf.meta.save import default_save
from solhvorf.meta.stats import HISTORY_KEYS, StatsTracker

from expected_counts import EXPECTED

NOW = datetime(2026, 12, 21, 16, 42, 10, 999)


class Env:
    def __init__(self):
        self.bus = EventBus()
        self.data = default_save()
        self.t = StatsTracker(self.bus, self.data, now=lambda: NOW)

    @property
    def s(self):
        return self.t.stats

    def emit(self, event, **data):
        self.bus.emit(event, **data)
        self.bus.flush()

    def run(self, weapon="atgeir", seed=7):
        self.emit("run_started", weapon=weapon, seed=seed)

    def end(self, result="death", time_s=100.0, silver=10, biome=1):
        self.emit("run_ended", result=result, time_s=time_s, silver=silver, biome=biome)

    def kill(self, enemy_id="draugur", lit=True, had_loot=False):
        self.emit("enemy_killed", enemy_id=enemy_id, elite=False, lit=lit, had_loot=had_loot,
                  pos=(0, 0))


@pytest.fixture
def env():
    return Env()


def test_properties_are_save_data(env):
    assert env.t.stats is env.data["stats"]
    assert env.t.history is env.data["run_history"]
    assert len(env.t.stats) == EXPECTED["stat_keys"]


def test_runs_started_and_runs_by_weapon(env):
    env.run("atgeir")
    env.run("sax")
    env.run("sax")
    assert env.s["runs_started"] == 3
    assert env.s["runs_by_weapon"] == {"atgeir": 1, "sax": 2}


def test_runs_won_wins_by_weapon_silver_playtime(env):
    env.run("sax")
    env.end("victory", time_s=1000.5, silver=200)
    env.run("atgeir")
    env.end("death", time_s=50.0, silver=30)
    assert env.s["runs_won"] == 1
    assert env.s["wins_by_weapon"] == {"sax": 1}
    assert env.s["total_silver"] == 230
    assert env.s["playtime_s"] == pytest.approx(1050.5)


def test_kills_dark_kills_and_thieves(env):
    env.run()
    env.kill("draugur")
    env.kill("draugur", lit=False)
    env.kill("tilberi", had_loot=True)
    env.kill("tilberi", had_loot=False)
    env.kill("kertasnikir", had_loot=True)
    env.kill("nykur", had_loot=True)
    assert env.s["total_kills"] == 6
    assert env.s["kills_by_enemy"] == {"draugur": 2, "tilberi": 2, "kertasnikir": 1,
                                       "nykur": 1}
    assert env.s["dark_kills"] == 1
    assert env.s["oil_stolen_back"] == 2


def test_bosses_defeated(env):
    env.emit("boss_defeated", boss_id="natttroll", no_hit=False, oil_left=3)
    env.emit("boss_defeated", boss_id="natttroll", no_hit=True, oil_left=3)
    env.emit("boss_defeated", boss_id="gryla", no_hit=False, oil_left=3)
    assert env.s["bosses_defeated"] == {"natttroll": 2, "gryla": 1}


def test_deaths_by_source(env):
    env.run()
    env.emit("player_died", source_id="lava")
    env.end("death")
    env.run()
    env.emit("player_died", source_id="lava")
    env.end("death")
    env.run()
    env.emit("player_died", source_id="gryla")
    env.end("death")
    assert env.s["deaths_by_source"] == {"lava": 2, "gryla": 1}


def test_damage_hearts_dashes_dodges_braziers_flares(env):
    env.emit("damage_dealt", amount=12, crit=False, source=None)
    env.emit("damage_dealt", amount=24, crit=True, source=None)
    env.emit("player_hit", amount=1, source_id="draugur")
    env.emit("player_hit", amount=2, source_id="gryla")
    env.emit("dash_used", cooldown_ms=900)
    env.emit("dash_used", cooldown_ms=900)
    env.emit("iframe_dodge", source_id="draugur")
    env.emit("brazier_changed", pos=(0, 0), lit=True)
    env.emit("brazier_changed", pos=(0, 0), lit=False)
    env.emit("flare_used", pos=(0, 0))
    assert env.s["damage_dealt"] == 36
    assert env.s["hearts_lost"] == 3
    assert env.s["dashes"] == 2
    assert env.s["iframe_dodges"] == 1
    assert env.s["braziers_lit"] == 1
    assert env.s["flares"] == 1


def test_highest_biome(env):
    assert env.s["highest_biome"] == 0
    env.run()
    assert env.s["highest_biome"] == 1
    env.emit("floor_entered", biome="is")
    assert env.s["highest_biome"] == 2
    env.end("death", biome=2)
    env.run()
    env.emit("floor_entered", biome="hraun")
    assert env.s["highest_biome"] == 2
    env.emit("floor_entered", biome=3)
    assert env.s["highest_biome"] == 3


def test_best_time(env):
    assert env.s["best_time_s"] is None
    env.run()
    env.end("death", time_s=100.0)
    env.run()
    env.end("abandoned", time_s=50.0)
    assert env.s["best_time_s"] is None
    env.run()
    env.end("victory", time_s=1200.0)
    assert env.s["best_time_s"] == 1200.0
    env.run()
    env.end("victory", time_s=1300.0)
    assert env.s["best_time_s"] == 1200.0
    env.run()
    env.end("victory", time_s=880.5)
    assert env.s["best_time_s"] == 880.5
    env.run()
    env.end("death", time_s=10.0)
    assert env.s["best_time_s"] == 880.5


# ── Run-saga ──
def test_history_entry_keys_and_values(env):
    env.run("slongva", seed=20261221)
    env.emit("floor_entered", biome="hraun")
    env.emit("room_cleared", index=1, seals=1)
    env.emit("room_cleared", index=2, seals=2)
    env.kill()
    env.kill(lit=False)
    for rid in ("sol", "tyr", "reid"):
        env.emit("rune_taken", rune_id=rid)
    env.emit("floor_entered", biome="is")
    env.emit("room_cleared", index=3, seals=0)
    env.emit("player_died", source_id="jolakottur")
    env.end("death", time_s=644.23, silver=131, biome=2)
    assert len(env.t.history) == 1
    e = env.t.history[0]
    assert set(e) == set(HISTORY_KEYS) and len(e) == EXPECTED["history_keys"]
    assert e == {"date": "2026-12-21T16:42:10", "weapon": "slongva", "result": "death",
                 "biome_reached": 2, "rooms_cleared": 3, "time_s": 644.2, "kills": 2,
                 "silver": 131, "runes": ["sol", "tyr", "reid"], "seed": 20261221,
                 "killed_by": "jolakottur", "mode": "normal"}       # v3 · V44: mode


def test_history_newest_first_and_capped(env):
    for i in range(RUN_HISTORY_MAX + 1):
        env.run(seed=i)
        env.end("abandoned")
    h = env.t.history
    assert len(h) == RUN_HISTORY_MAX == 20
    assert h[0]["seed"] == RUN_HISTORY_MAX
    assert h[-1]["seed"] == 1                   # seed 0 (elsta) datt út
    assert [e["seed"] for e in h] == list(range(RUN_HISTORY_MAX, 0, -1))


def test_killed_by_only_on_death(env):
    env.run()
    env.emit("player_died", source_id="draugur")
    env.end("abandoned")
    assert env.t.history[0]["killed_by"] is None
    env.run()
    env.end("victory")
    assert env.t.history[0]["killed_by"] is None
    env.run()
    env.emit("player_died", source_id="lava")
    env.end("death")
    assert env.t.history[0]["killed_by"] == "lava"


def test_new_run_resets_entry(env):
    env.run()
    env.kill()
    env.emit("rune_taken", rune_id="fe")
    env.emit("room_cleared", index=1, seals=1)
    env.emit("floor_entered", biome="hellir")
    env.end("death", biome=3)
    env.run()
    env.end("abandoned", biome=1)
    e = env.t.history[0]
    assert e["kills"] == 0 and e["runes"] == [] and e["rooms_cleared"] == 0
    assert e["biome_reached"] == 1


def test_run_ended_without_run_started_does_not_raise(env):
    env.end("victory", time_s=500.0, silver=50, biome=2)
    e = env.t.history[0]
    assert set(e) == set(HISTORY_KEYS)
    assert e["weapon"] is None and e["seed"] is None and e["biome_reached"] == 2
    assert env.s["runs_won"] == 1 and env.s["best_time_s"] == 500.0


def test_tracker_fills_missing_keys():
    data = default_save()
    del data["stats"]["flares"]
    data["run_history"] = None
    t = StatsTracker(EventBus(), data)
    assert t.stats["flares"] == 0 and t.history == []
