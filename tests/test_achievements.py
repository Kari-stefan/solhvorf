"""AchievementManager (kafli 18): 16 achievements, hvert opnast einu sinni."""

from datetime import datetime

import pytest

from solhvorf.config import GARMENTS, WEAPONS
from solhvorf.core.events import EventBus
from solhvorf.meta.achievements import ACHIEVEMENTS, RUNS_FINISHED, AchievementManager
from solhvorf.meta.progression import MetaProgression
from solhvorf.meta.save import _ACHIEVEMENT_IDS, default_save
from solhvorf.meta.stats import StatsTracker

from expected_counts import EXPECTED

NOW = datetime(2026, 12, 21, 16, 42, 10, 123456)
NOW_ISO = "2026-12-21T16:42:10"


class Env:
    def __init__(self, data=None, stats_first=False, with_stats=True):
        self.bus = EventBus()
        self.data = data if data is not None else default_save()
        self.meta = MetaProgression(self.data, self.bus)
        self.stats = None
        if with_stats and stats_first:
            self.stats = StatsTracker(self.bus, self.data, now=lambda: NOW)
        self.am = AchievementManager(self.bus, self.data, now=lambda: NOW)
        if with_stats and not stats_first:
            self.stats = StatsTracker(self.bus, self.data, now=lambda: NOW)
        self.unlocked = []
        self.bus.subscribe("achievement_unlocked",
                           lambda achievement_id: self.unlocked.append(achievement_id))

    def emit(self, event, **data):
        self.bus.emit(event, **data)
        self.bus.flush()

    def run(self, weapon="atgeir", seed=1):
        self.emit("run_started", weapon=weapon, seed=seed)

    def end(self, result="victory", time_s=1200.0, silver=0, biome=3):
        self.emit("run_ended", result=result, time_s=time_s, silver=silver, biome=biome)

    def kill(self, enemy_id="draugur", lit=True, had_loot=False):
        self.emit("enemy_killed", enemy_id=enemy_id, elite=False, lit=lit, had_loot=had_loot,
                  pos=(0, 0))

    def defeat(self, boss_id="gryla", no_hit=False, oil_left=50):
        self.emit("boss_defeated", boss_id=boss_id, no_hit=no_hit, oil_left=oil_left)


@pytest.fixture
def env():
    return Env()


def assert_unlocked_once(env, aid, again):
    """aid opið með réttri dagsetningu, sent einu sinni; again() opnar ekki aftur."""
    assert env.am.unlocked(aid)
    assert env.unlocked.count(aid) == 1
    assert env.data["achievements"][aid]["date"] == NOW_ISO
    before = list(env.unlocked)
    again()
    assert env.unlocked == before
    assert env.data["achievements"][aid]["date"] == NOW_ISO


def test_table_order_and_targets():
    assert tuple(ACHIEVEMENTS) == _ACHIEVEMENT_IDS
    am = AchievementManager(EventBus(), default_save())
    assert am.target("first_light") is None
    assert am.target("stone_garden") is None
    assert am.target("in_the_dark") == 30
    assert am.target("thief_caught") == 10
    assert am.target("collector") == EXPECTED["weapons"]
    assert am.target("master") == EXPECTED["weapons"]
    assert am.target("rune_master") == 6
    assert am.target("knitting") == sum(len(c["costs"]) for c in GARMENTS.values()) == EXPECTED["garment_levels"]
    assert am.target("dancer") == 100
    assert am.target("perseverance") == 10
    assert am.count() == 0


def test_run_started_alone_unlocks_nothing(env):
    env.run()
    assert env.unlocked == [] and env.am.count() == 0


def test_unlock_direct_and_count(env):
    assert env.am.unlock("dancer") is True
    assert env.am.unlock("dancer") is False
    env.bus.flush()
    assert env.unlocked == ["dancer"]
    assert env.am.count() == 1
    assert env.am.progress("dancer") == 100      # progress fer ekki yfir markið


# ── Eitt próf á hvert af 16 ──
def test_first_light(env):
    env.emit("brazier_changed", pos=(0, 0), lit=False)
    assert not env.am.unlocked("first_light")
    env.emit("brazier_changed", pos=(0, 0), lit=True)
    assert_unlocked_once(env, "first_light",
                         lambda: env.emit("brazier_changed", pos=(0, 0), lit=True))


def test_daybreak(env):
    env.defeat("jolakottur")
    assert not env.am.unlocked("daybreak")
    env.defeat("natttroll")
    assert_unlocked_once(env, "daybreak", lambda: env.defeat("natttroll"))


def test_new_clothes_needs_a_garment(env):
    env.defeat("jolakottur")
    assert not env.am.unlocked("new_clothes")
    env.data["meta"]["silver"] = 1000
    assert env.meta.buy_garment("hufa")
    env.bus.flush()
    env.defeat("natttroll")
    assert not env.am.unlocked("new_clothes")
    env.defeat("jolakottur")
    assert_unlocked_once(env, "new_clothes", lambda: env.defeat("jolakottur"))


def test_solstice(env):
    env.run()
    env.end("death")
    env.end("abandoned")
    assert not env.am.unlocked("solstice")
    env.run()
    env.end("victory")
    assert_unlocked_once(env, "solstice", lambda: (env.run(), env.end("victory")))


def test_untouched(env):
    env.defeat("natttroll", no_hit=False)
    assert not env.am.unlocked("untouched")
    env.defeat("gryla", no_hit=True)
    assert_unlocked_once(env, "untouched", lambda: env.defeat("gryla", no_hit=True))


def test_in_the_dark_counts_only_unlit_and_resets_per_run(env):
    env.run()
    for _ in range(29):
        env.kill(lit=False)
    for _ in range(10):
        env.kill(lit=True)
    assert env.am.progress("in_the_dark") == 29
    assert not env.am.unlocked("in_the_dark")
    env.run()                                    # nýtt run: teljarinn núllstillist
    assert env.am.progress("in_the_dark") == 0
    env.kill(lit=False)
    assert not env.am.unlocked("in_the_dark")
    assert env.am.progress("in_the_dark") == 1
    for _ in range(28):
        env.kill(lit=False)
    assert not env.am.unlocked("in_the_dark")
    env.kill(lit=False)                          # 30. í sama runi
    assert env.am.progress("in_the_dark") == 30
    assert_unlocked_once(env, "in_the_dark", lambda: env.kill(lit=False))
    assert env.am.progress("in_the_dark") == 30


def test_last_drop(env):
    env.defeat("natttroll", oil_left=6)
    assert not env.am.unlocked("last_drop")
    env.defeat("natttroll", oil_left=5)
    assert_unlocked_once(env, "last_drop", lambda: env.defeat("gryla", oil_left=0))


def test_last_drop_float_oil(env):
    env.defeat("gryla", oil_left=5.4)
    assert not env.am.unlocked("last_drop")
    env.defeat("gryla", oil_left=4.9)
    assert env.am.unlocked("last_drop")


def test_thief_caught_only_thieves_with_loot_across_runs(env):
    env.run()
    for _ in range(5):
        env.kill("tilberi", had_loot=True)
    env.kill("tilberi", had_loot=False)
    env.kill("draugur", had_loot=True)
    env.end("death")
    assert env.am.progress("thief_caught") == 5
    env.run()                                    # helst milli runa
    assert env.am.progress("thief_caught") == 5
    for _ in range(4):
        env.kill("kertasnikir", had_loot=True)
    assert not env.am.unlocked("thief_caught")
    env.kill("kertasnikir", had_loot=True)
    assert_unlocked_once(env, "thief_caught", lambda: env.kill("tilberi", had_loot=True))
    assert env.am.progress("thief_caught") == 10


def test_stone_garden_three_in_same_fight(env):
    env.emit("boss_started", boss_id="natttroll", max_hp=100)
    env.emit("daybreak", boss_id="natttroll")
    env.emit("daybreak", boss_id="natttroll")
    env.emit("boss_started", boss_id="natttroll", max_hp=100)    # nýr bardagi
    env.emit("daybreak", boss_id="natttroll")
    assert not env.am.unlocked("stone_garden")
    env.emit("daybreak", boss_id="natttroll")
    assert not env.am.unlocked("stone_garden")
    env.emit("daybreak", boss_id="natttroll")
    assert_unlocked_once(env, "stone_garden",
                         lambda: env.emit("daybreak", boss_id="natttroll"))


def test_collector_on_last_weapon_purchase(env):
    meta = env.meta
    env.data["meta"]["silver"] = 100000
    for boss in env.data["meta"]["bosses_defeated"]:
        env.data["meta"]["bosses_defeated"][boss] = 1
    others = [w for w in WEAPONS if w != "atgeir"]
    for wid in others[:-1]:
        assert meta.buy_weapon(wid)
        env.bus.flush()
    assert env.am.progress("collector") == EXPECTED["weapons"] - 1
    assert not env.am.unlocked("collector")
    assert meta.buy_weapon(others[-1])
    env.bus.flush()
    assert env.am.progress("collector") == EXPECTED["weapons"]

    def again():
        env.emit("purchase", kind="weapon", id=others[-1], cost=0)
    assert_unlocked_once(env, "collector", again)


def test_collector_progress_synced_from_save():
    data = default_save()
    data["meta"]["weapons_unlocked"] = ["atgeir", "sax"]
    am = AchievementManager(EventBus(), data)
    assert am.progress("collector") == 2
    assert not am.unlocked("collector")


@pytest.mark.parametrize("stats_first", [False, True])
def test_master_four_weapons_any_listener_order(stats_first):
    env = Env(stats_first=stats_first)
    weapons = list(WEAPONS)
    N = EXPECTED["weapons"]
    for wid in weapons[:N - 1]:
        env.run(weapon=wid)
        env.end("victory")
    env.run(weapon=weapons[0])                   # sami vopn aftur: telst ekki
    env.end("victory")
    env.run(weapon=weapons[N - 1])
    env.end("death")
    assert env.am.progress("master") == N - 1
    assert not env.am.unlocked("master")
    env.run(weapon=weapons[N - 1])
    env.end("victory")
    assert env.am.progress("master") == N
    assert env.am.unlocked("master") and env.unlocked.count("master") == 1
    assert env.data["achievements"]["master"]["date"] == NOW_ISO
    before = list(env.unlocked)
    env.run(weapon=weapons[1])
    env.end("victory")                               # opnar master ekki aftur
    # Með sjö vopnum er þetta tíunda lokna runið og þrautseigjan opnast réttilega (V28)
    extra = ["perseverance"] if N + 3 == RUNS_FINISHED else []
    assert env.unlocked == before + extra
    assert env.data["achievements"]["master"]["date"] == NOW_ISO


def test_master_without_stats_tracker_uses_run_weapon():
    env = Env(with_stats=False)
    for wid in WEAPONS:
        env.run(weapon=wid)
        env.end("victory")
    # Án StatsTracker eru eldri sigrar ekki skráðir: aðeins vopn þessa runs telst.
    assert env.am.progress("master") == 1
    data = default_save()
    N = EXPECTED["weapons"]
    data["stats"]["wins_by_weapon"] = {w: 1 for w in list(WEAPONS)[:N - 1]}
    env2 = Env(data=data, with_stats=False)
    assert env2.am.progress("master") == N - 1
    env2.run(weapon=list(WEAPONS)[N - 1])
    env2.end("victory")
    assert env2.am.unlocked("master")


def test_before_dawn(env):
    env.run()
    env.end("victory", time_s=900.0)
    assert not env.am.unlocked("before_dawn")
    env.run()
    env.end("death", time_s=100.0)
    assert not env.am.unlocked("before_dawn")
    env.run()
    env.end("victory", time_s=899.9)
    assert_unlocked_once(env, "before_dawn", lambda: (env.run(), env.end("victory", 300.0)))


def test_rune_master_six_in_same_run(env):
    env.run()
    for rid in ("fe", "ur", "thurs", "oss", "reid"):
        env.emit("rune_taken", rune_id=rid)
    assert env.am.progress("rune_master") == 5
    env.end("death")
    env.run()                                    # núllstillt milli runa
    assert env.am.progress("rune_master") == 0
    env.emit("rune_taken", rune_id="fe")
    assert not env.am.unlocked("rune_master")
    for rid in ("ur", "thurs", "oss", "reid"):
        env.emit("rune_taken", rune_id=rid)
    assert not env.am.unlocked("rune_master")
    env.emit("rune_taken", rune_id="kaun")
    assert_unlocked_once(env, "rune_master", lambda: env.emit("rune_taken", rune_id="sol"))


def test_knitting_on_last_garment_level(env):
    meta = env.meta
    env.data["meta"]["silver"] = 100000
    order = [(gid, lvl) for gid, cfg in GARMENTS.items() for lvl in range(len(cfg["costs"]))]
    for gid, _ in order[:-1]:
        assert meta.buy_garment(gid)
        env.bus.flush()
    assert env.am.progress("knitting") == 16
    assert not env.am.unlocked("knitting")
    assert meta.buy_garment(order[-1][0])
    env.bus.flush()
    assert env.am.progress("knitting") == 17

    def again():
        env.emit("purchase", kind="garment", id=order[-1][0], cost=0)
    assert_unlocked_once(env, "knitting", again)


def test_dancer_hundred_dodges(env):
    for _ in range(99):
        env.emit("iframe_dodge", source_id="draugur")
    assert env.am.progress("dancer") == 99
    assert not env.am.unlocked("dancer")
    env.emit("iframe_dodge", source_id="draugur")
    assert env.am.progress("dancer") == 100
    assert_unlocked_once(env, "dancer", lambda: env.emit("iframe_dodge", source_id="x"))
    assert env.am.progress("dancer") == 100


def test_perseverance_ten_finished_runs(env):
    for _ in range(5):
        env.run()
        env.end("abandoned")
    assert env.am.progress("perseverance") == 0
    for i in range(9):
        env.run()
        env.end("death" if i % 2 else "victory")
    assert env.am.progress("perseverance") == 9
    assert not env.am.unlocked("perseverance")
    env.run()
    env.end("death")
    assert env.am.progress("perseverance") == 10
    assert_unlocked_once(env, "perseverance", lambda: (env.run(), env.end("death")))


def test_progress_persists_in_save_data(env):
    for _ in range(3):
        env.emit("iframe_dodge", source_id="x")
    assert env.data["achievements"]["dancer"]["progress"] == 3
    am2 = AchievementManager(EventBus(), env.data)
    assert am2.progress("dancer") == 3


def test_default_now_gives_iso_seconds():
    bus = EventBus()
    am = AchievementManager(bus, default_save())
    am.unlock("first_light")
    date = am.date("first_light")
    assert datetime.fromisoformat(date).microsecond == 0
    assert len(date) == len(NOW_ISO)
