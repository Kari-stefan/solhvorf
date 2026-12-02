"""test_v21_opnanir.py (v3 · V21): afrek opna efni.

Hlið á efni (meta/unlocks.py) eru af í headless og --smoke án --fresh (S5); prófin hér
keyra þau á eins og nýr leikmaður sér leikinn: `gated(game)` setur `game.gating` og
`game.unlocks` (meta.unlocks.install, sama og Game.__init__ gerir eftir samsetningu).
Vistun aðeins í minni eða í notendamöppu prófanna (build/test_home/<pid>); save/ og
%APPDATA%\\Solhvorf eru aldrei snert.
"""

import copy
import json
import os
import random
from types import SimpleNamespace

import pygame
import pytest
from pygame.math import Vector2

from solhvorf import content, strings
from solhvorf.config import (BOSSES, ENEMIES, EVENTS, EVENTS_P21, FIXED_DT, GARMENTS, HAUNTS,
                             MOODS, RARITY_WEIGHTS, RUNES, TILE, WAVES, WEAPONS)
from solhvorf.core.events import EventBus
from solhvorf.core.rng import mix_seed
from solhvorf.meta import unlocks as U
from solhvorf.meta.achievements import ACHIEVEMENTS, AchievementManager
from solhvorf.meta.progression import MetaProgression
from solhvorf.meta.save import (SaveManager, apply_upgrades, clamp, deep_merge, default_save,
                                migrate)
from solhvorf.meta.stats import StatsTracker
from solhvorf.runes.manager import RuneManager
from solhvorf.world import events as ev
from solhvorf.world import moods as moods_mod
from solhvorf.world import staves as st
from solhvorf.world.generator import FloorGenerator
from solhvorf.world.spawner import WaveDirector, plan_waves, split_budget

from expected_counts import EXPECTED

SEEDS = range(200)
NEW_IDS = ("first_night", "draugar10", "flares10", "weather", "treasure", "dodge25",
           "fylgja5", "near_death", "rooms40", "sling", "floor3", "flikur8", "boli_slain",
           "braziers50", "natttroll2")
# Taflan „Opnar: til í dag“ í pakkalýsingunni (afrek → hlutir í röð).
OPENS_TODAY = {
    "daybreak": [("enemy", "thorgeirsboli"), ("enemy", "hverafugl")],       # X21: V29
    "new_clothes": [("encounter", "oskasteinn"), ("boss", "ormur")],        # V35
    "untouched": [("stave", "rosahringur"), ("elite", "finngalkn")],          # X15: V25
    "in_the_dark": [("rune", "aegishjalmur"), ("rune", "perd")],             # X15: V23
    "thief_caught": [("stave", "thjofastafur"), ("elite", "tilberamodir")],  # X15: V25
    "perseverance": [("rune", "madur"), ("event", "graskinna")],             # X21: V39
    "first_night": [("enemy", "utburdur"), ("elite", "eyvindur")],           # X15: V25
    "draugar10": [("stave", "ginfaxi"), ("enemy", "afturganga")],           # X21: V29
    "flares10": [("event", "draugaljos"), ("variant", "leyniherbergi")],    # X21: V32
    "weather": [("mood", "hrun"), ("mood", "skafrenningur"), ("mood", "glodagos"),
                ("variant", "alagablettur")],                                 # X21: V32
    "treasure": [("event", "haugaeldur"), ("haunt", "haugbui")],
    "dodge25": [("rune", "hagall"), ("rune", "jor")],                        # X15: V23
    "fylgja5": [("encounter", "fylgja"), ("variant", "blotsteinn")],        # X21: V32
    "near_death": [("rune", "naud"), ("rune", "elgur")],                     # X15: V23
    "rooms40": [("stave", "draumstafur"), ("event", "nykurtjorn")],         # X21: V39
    "sling": [("rune", "yr"), ("event", "baeli")],                          # X21: V39
    "floor3": [("rune", "vegvisir"), ("elite", "giljagaur"),                 # X15: V25
               ("enemy", "bjugnakraekir")],                                  # X21: V29
    # X15 (samsetning b5): opnanir V23 (rúnir), V25 (afbrigði) og V26 (Skammdegi)
    "rune_master": [("rune", "vend"), ("rune", "gjof")],
    "braziers50": [("rune", "ing")],
    "flikur8": [("rune", "odal"), ("system", "nesti")],                      # V43
    "knitting": [("elite", "myvatnsskotta"), ("enemy", "skeljaskrimsli")],  # X21: V29
    "solstice": [("rune", "dagur"), ("elite", "gattathefur"), ("system", "skammdegi")],
    # X21 (samsetning b6): V29 (verur); kvaðirnar tvær (V24) fylgja svo mengið sé nákvæmt
    "boli_slain": [("kvod", "brothaett"), ("kvod", "gustur"), ("enemy", "svipur")],
    "dancer": [("enemy", "skyrgamur"), ("encounter", "huldufolk")],         # X21: V39
    "threttandinn": [("decor", "jolastjarna"), ("look", "hvitt")],           # X21: V36; V43
    "codex_full": [("look", "saudsvart")],                                   # V43
    "natttroll2": [("boss", "djakni")],                                      # X21: V34
    "first_light": [("event", "dys")], "last_drop": [("event", "tilberasmjor")], "master": [("encounter", "saemundur")], "collector": [("encounter", "marbendill")],   # X21: V39
}
# X15 (b5, V23 F2): BASE_UNLOCKS og rúnir efnisskrárinnar sem eru læstar með unlock=
LOCKED_RUNES = {i for (k, i) in U.unlock_table() if k == "rune"}


# ── Hjálp ─────────────────────────────────────────
def fake_game(save=None, gating=True):
    """Gervileikur með gátt: hlutir sem hafa game (RuneManager(world=…)) sjá hana."""
    save = default_save() if save is None else save
    um = U.UnlockManager(None, save, None, gating)
    return SimpleNamespace(gating=gating, unlocks=um, save_data=save)


def open_items(save, *aids):
    """Hlutir afrekanna tilkynntir (í unlocks) og nýopnaðir (unlocks_next)."""
    meta = save["meta"]
    for aid in aids:
        for kind, ident in U.items_of(aid):
            key = U.key_of(kind, ident)
            meta["unlocks"].append(key)
            meta["unlocks_next"].append(key)


class Env:
    """Stjórarnir í sömu röð og í Game: Meta, Stats, Achievements, Unlocks."""

    def __init__(self, data=None, gating=True):
        self.bus = EventBus()
        self.data = default_save() if data is None else data
        self.meta = MetaProgression(self.data, self.bus)
        self.stats = StatsTracker(self.bus, self.data)
        self.am = AchievementManager(self.bus, self.data, content_checks=True)
        self.toasts = []
        self.um = U.UnlockManager(self.bus, self.data, self.am, gating,
                                  toast=self.toasts.append)
        self.events = []
        self.bus.subscribe("achievement_unlocked",
                           lambda achievement_id: self.events.append(achievement_id))

    def emit(self, event, **data):
        self.bus.emit(event, **data)
        self.bus.flush()

    def end(self, result="death", silver=0, biome=1):
        self.emit("run_started", weapon="atgeir", seed=1)
        self.emit("run_ended", result=result, time_s=600.0, silver=silver, biome=biome)
        return self.um.last_announced


def gated(game):
    U.install(game, gating=True)
    return game.unlocks


def new_game():
    from solhvorf.game import Game
    return Game(headless=True, save_path=None, audio=False)


def run_on(game, seed, biome=1):
    from solhvorf.scenes.base import new_run
    return new_run(game, biome=biome, seed=seed)


# ══ Hlið: nýjar vistanir bjóða aldrei læst efni ═══
def test_new_save_never_offers_locked_rune():
    game = fake_game()
    assert game.unlocks.gate.allowed("rune", RUNES) == [r for r in RUNES
                                                        if r not in LOCKED_RUNES]
    rng = random.Random(21)
    for i in range(1000):
        world = SimpleNamespace(game=game)
        manager = RuneManager(world)
        for rid in rng.sample([r for r in RUNES if r not in LOCKED_RUNES], i % 5):
            manager.runes.append(SimpleNamespace(id=rid))
        offer = manager.offer(1 + i % 3, rng)
        assert offer and not (set(offer) & LOCKED_RUNES), offer
        assert len(set(offer)) == len(offer)
    # Opnað afrek (tilkynnt) hleypir rúninni inn
    open_items(game.save_data, "dodge25")
    seen = set()
    for i in range(400):
        seen.update(RuneManager(SimpleNamespace(game=game)).offer(3, random.Random(i)))
    dodge25 = {i for k, i in OPENS_TODAY["dodge25"] if k == "rune"}   # X15: Hagall og Jór
    assert dodge25 == {"hagall", "jor"}
    assert "hagall" in seen and not (seen & (LOCKED_RUNES - dodge25))


def test_new_save_opens_nothing():
    save = default_save()
    assert save["meta"]["unlocks"] == [] and save["meta"]["unlocks_new"] == []
    assert save["meta"]["unlocks_next"] == []
    assert U.UPGRADE_ID in save["upgrades"]          # ný vistun: uppfærslan keyrir aldrei
    gate = fake_game(save).unlocks.gate
    for (kind, ident), aid in U.BASE_UNLOCKS.items():
        assert not gate.is_open(kind, ident), (kind, ident)
        assert gate.fresh(kind) == ()
    # Kaupaloki og Veiðistafur eru í hvorugri töflu: tveir stafir opnir frá fyrsta runi
    assert gate.allowed("stave", st.STAVE_IDS) == ["kaupaloki", "veidistafur"]
    assert len(st.offer([], 7, 1, 0, allowed=gate.allowed("stave", st.STAVE_IDS))) == 2
    before = copy.deepcopy(save)
    assert U.upgrade_open_v22(save) == before         # runs_started 0: ekkert
    # Ekkert opnast í runi án afreka
    env = Env()
    assert env.um.last_announced == []


# ══ Hlið af: nákvæmlega sama og áður ══════════════
def _ref_offer(owned, count, rng):
    free = {}
    for rune_id, cfg in RUNES.items():
        if rune_id not in owned:
            free.setdefault(cfg["rarity"], []).append(rune_id)
    out = []
    for _ in range(max(0, int(count))):
        rarities = [r for r in RARITY_WEIGHTS if free.get(r)]
        if not rarities:
            break
        total = sum(RARITY_WEIGHTS[r] for r in rarities)
        roll = rng.random() * total
        chosen = rarities[-1]
        acc = 0.0
        for r in rarities:
            acc += RARITY_WEIGHTS[r]
            if roll < acc:
                chosen = r
                break
        pool = free[chosen]
        out.append(pool.pop(rng.randrange(len(pool))))
    return out


def _ref_pick_event(seed, n, ids=None):
    order = list(ev.EVENT_IDS if ids is None else ids)
    ev.event_rng(seed, 0, ev.SALT_PICK).shuffle(order)
    return order[(int(n) - 1) % len(order)]


def _ref_encounter_plan(seed, floors=3):
    rng = ev.encounter_rng(seed, 0, ev.SALT_ENC_PICK)
    order = list(ev.ENCOUNTER_IDS)
    rng.shuffle(order)
    plan = {}
    for n in range(1, int(floors) + 1):
        if rng.random() < EVENTS_P21["encounter_chance"] and order:
            plan[n] = order.pop(0)
    return plan


def _ref_pick_mood(seed, floor_no, floor):
    rng = random.Random(moods_mod.mood_seed(seed, floor_no))
    if rng.random() >= MOODS["chance"]:
        return None, None
    mood_id = MOODS["biome_mood"].get(int(floor_no))
    if mood_id is None or floor is None:
        return None, None
    rooms = sorted((r for r in floor.rooms if r.type in MOODS["room_types"]),
                   key=lambda r: r.index)
    if not rooms:
        return None, None
    return rooms[rng.randrange(len(rooms))], mood_id


def _ref_plan_haug(floor, seed, biome):
    from solhvorf.addons.haunts import _blocked_tiles, _tile_ok, haunt_rng
    h = HAUNTS
    rng = haunt_rng(seed, biome, h["salt_haug"])
    if rng.random() >= h["haug_chance"]:
        return None
    room = next((r for r in floor.rooms if r.type == "chest"), None)
    if room is None:
        return None
    chest = Vector2(room.center_px())
    sides = [-1, 1]
    if rng.random() < 0.5:
        sides.reverse()
    blocked = _blocked_tiles(floor)
    hw, hh = h["haug_clear"]
    for side in sides:
        home = chest + Vector2(side * h["haug_dx"], h["haug_dy"])
        tx0, ty0 = floor.tile_at((home.x - hw, home.y - hh))
        tx1, ty1 = floor.tile_at((home.x + hw - 1, home.y + hh - 1))
        if all(room.contains_tile(tx, ty) and _tile_ok(floor, tx, ty, blocked)
               for ty in range(ty0, ty1 + 1) for tx in range(tx0, tx1 + 1)):
            return {"home": home, "chest": chest, "room": room}
    return None


class _World:
    """Gervi-heimur WaveDirector: alvöru hæð, Sunna í miðju herbergis, gátt af."""

    def __init__(self, floor, game=None):
        self.floor = floor
        self.game = game
        room = next(r for r in floor.rooms if r.type == "combat")
        self.room = room
        self.player = SimpleNamespace(pos=Vector2(room.center_px()))

    def spawn_enemy(self, enemy_id, pos, elite=False):
        return None


@pytest.fixture(scope="module")
def floors():
    return {b: FloorGenerator().generate(4242 + b, b) for b in (1, 2, 3)}


def test_gating_off_is_identical(floors):
    from solhvorf.addons.boli import plan_hide
    from solhvorf.addons.haunts import plan_haug
    off = fake_game(gating=False)
    assert U.gate_of(SimpleNamespace(game=off)) is U.OPEN
    for seed in SEEDS:
        a = RuneManager(SimpleNamespace(game=off)).offer(1 + seed % 3, random.Random(seed))
        assert a == _ref_offer(set(), 1 + seed % 3, random.Random(seed))
        assert RuneManager().offer(3, random.Random(seed)) == _ref_offer(set(), 3,
                                                                         random.Random(seed))
        for n in (1, 2, 3):
            assert ev.pick_event(seed, n) == _ref_pick_event(seed, n)
            floor = floors[n]
            assert moods_mod.pick_mood(seed, n, floor) == _ref_pick_mood(seed, n, floor)
            assert plan_haug(floor, seed, n) == _ref_plan_haug(floor, seed, n)
            hide = plan_hide(floor, seed, n)
            again = plan_hide(floor, seed, n, extra=(), force=False)
            assert hide == again
        assert ev.encounter_plan(seed) == _ref_encounter_plan(seed)
        assert st.offer([], seed, 1, seed % 3) == st.offer([], seed, 1, seed % 3,
                                                          allowed=None, fresh=())
    # WaveDirector.start án gáttar = plan_waves eins og áður
    for seed in SEEDS:
        biome = 1 + seed % 3
        world = _World(floors[biome], game=off)
        d = WaveDirector(world)
        budget = WAVES["budgets"][biome][seed % 4]
        d.start(world.room, budget, random.Random(seed))
        ref = plan_waves(budget, WAVES["pools"][biome], WAVES["caps"], random.Random(seed))
        assert [p[0] for p in d.pending] == (ref[0] if ref else [])
        assert d.waves == ref[1:]
        assert d.pool == WAVES["pools"][biome] and d.next_alive == WAVES["next_wave_alive"]
        assert d.wave_budgets == split_budget(budget)


def test_gating_off_real_run_matches_reference():
    """Alvöru run með hlið af: atburður, bragur og haugur eins og föllin án gáttar."""
    from solhvorf.addons.boli import plan_hide
    for seed in (3, 11, 2026):
        for biome in (1, 2, 3):
            game = new_game()
            U.install(game, gating=False)
            run = run_on(game, seed, biome)
            events = run.addons.get("events")
            if events.prop is not None:
                assert events.event_id == _ref_pick_event(seed, biome, ev.ORIGINAL_IDS)   # V39: ný vistun
            moods = run.addons.get("moods")
            assert (moods.room, moods.mood_id) == _ref_pick_mood(seed, biome, run.floor)
            haunts = run.addons.get("haunts")
            assert haunts.haug == _ref_plan_haug(run.floor, seed, biome)
            boli = run.addons.get("boli")
            if boli.plan is not None:
                assert boli.plan["room"] is plan_hide(run.floor, seed, biome,
                                                      extra=boli._prop_tiles())["room"]
            game.close()


# ══ Afrekin og opnanirnar ═════════════════════════
def test_registered_achievements_and_table():
    assert tuple(ACHIEVEMENTS)[16:31] == NEW_IDS                 # X15: V26 skráir 2 til
    assert len(ACHIEVEMENTS) == EXPECTED["achievements"]
    targets = {"first_night": 1, "draugar10": 10, "flares10": 10, "weather": 3,
               "treasure": 250, "dodge25": 25, "fylgja5": 5, "near_death": 40,
               "rooms40": 40, "sling": 1, "floor3": 3, "flikur8": 8, "boli_slain": 1,
               "braziers50": 50, "natttroll2": 2}
    assert {aid: ACHIEVEMENTS[aid] for aid in NEW_IDS} == targets
    names = {"first_night": ("Fyrsta nóttin", "Ljúktu einu runi."),
             "rooms40": ("Kunnug í fjallinu", "Hreinsaðu 40 herbergi (samtals)."),
             "natttroll2": ("Dagaði aftur uppi", "Sigraðu Nátttröllið tvisvar.")}
    for aid, (name, cond) in names.items():
        assert strings.ACHIEVEMENTS[aid] == {"name": name, "condition": cond}
    for aid in NEW_IDS:
        assert default_save()["achievements"][aid] == {"unlocked": False, "date": None,
                                                       "progress": 0}
    assert strings.UNLOCK_TEXT == {"toast": "Nýtt í fjallinu: {items}",
                                   "next_run": "Nýtt í næsta runi",
                                   "opens": "Opnar: {items}", "waiting": "Bíður: {items}",
                                   "opened": "Opnaði: {items}"}
    assert strings.TOAST["unlock_title"] == "Nýtt í fjallinu"
    assert strings.SMOKE_REPORT["unlocks"] == "opnanir: {open} opnar · {waiting} bíða"
    assert "fresh" in strings.CLI


def test_each_achievement_opens_its_items():
    for aid, items in OPENS_TODAY.items():
        assert U.items_of(aid) == items, aid
    assert U.unlock_of("weather") == "Hrunhætta, Skafrenningur, Glóðagos, Álagablettur"  # X21: V32
    assert U.unlock_of("treasure") == "Haugaeldur, Haugbúi"
    assert U.unlock_of("solstice") == "Dagur, Gáttaþefur, Skammdegi"    # X15: V23, V25, V26
    assert U.unlock_of("braziers50") == "Ing"                           # X15: V23
    for aid, items in OPENS_TODAY.items():
        env = Env()
        gate = env.um.gate
        assert all(not gate.is_open(k, i) for k, i in items)
        env.data["achievements"][aid].update(unlocked=True, date="2026-12-21T16:42:10")
        assert env.um.status(aid) == "waiting"
        announced = env.end()
        got = [a for a in announced if a["aid"] == aid]
        assert got and [(k, i) for k, i, _n in got[0]["items"]] == items, aid
        assert all(gate.is_open(k, i) for k, i in items)
        assert all(i in gate.fresh(k) for k, i in items)
        assert env.um.status(aid) == "opened"
        env.end()                                    # næsta run: ekki lengur nýopnað
        assert all(i not in gate.fresh(k) for k, i in items)
        assert all(gate.is_open(k, i) for k, i in items)


def test_at_most_two_announcements_per_run():
    env = Env()
    six = ("first_night", "draugar10", "flares10", "weather", "treasure", "dodge25")
    for aid in six:
        env.data["achievements"][aid].update(unlocked=True, date="2026-12-21T16:42:10")
    seen = []
    for _ in range(3):
        announced = env.end()
        assert len(announced) == 2
        seen.extend(a["aid"] for a in announced)
    assert seen == list(six)                         # í röð afrekatöflunnar
    assert env.end() == [] and env.data["meta"]["unlocks_new"] == []
    assert len(env.toasts) == 6
    kind, title, line = env.toasts[0]
    assert (kind, title, line) == ("unlock", "Nýtt í fjallinu",
                                   "Útburður, Fjalla-Eyvindur")         # X15: V25
    assert env.toasts[3][2] == "Hrunhætta, Skafrenningur, Glóðagos, Álagablettur"  # X21: V32
    # Hlið af: ekkert gerist
    off = Env(gating=False)
    off.data["achievements"]["first_night"].update(unlocked=True)
    assert off.end() == [] and off.data["meta"]["unlocks"] == [] and off.toasts == []


def test_abandoned_run_also_announces():
    env = Env()
    env.data["achievements"]["fylgja5"].update(unlocked=True)
    env.emit("run_ended", result="abandoned", time_s=10.0, silver=0, biome=1)
    assert [a["aid"] for a in env.um.last_announced] == ["fylgja5"]


def test_checks_evaluated_at_run_end_and_purchase():
    env = Env()
    announced = env.end()
    assert env.am.unlocked("first_night") and "first_night" in env.events
    assert [a["aid"] for a in announced] == ["first_night"]
    assert env.data["achievements"]["first_night"]["progress"] == 1
    assert env.am.progress("weather") == 1 and env.am.target("weather") == 3
    env.data["meta"]["silver"] = 10_000
    env.data["meta"]["bosses_defeated"]["natttroll"] = 1
    assert env.meta.buy_weapon("slongva")
    env.bus.flush()
    assert env.am.unlocked("sling")
    assert env.data["meta"]["unlocks_new"] == ["rune:yr", "event:baeli"]            # bíður næsta runs (V39)
    assert env.um.status("sling") == "waiting"
    assert [a["aid"] for a in env.end()] == ["sling"]
    # AchievementManager einn og sér (content_checks af): ekkert nýtt opnast
    data = default_save()
    data["stats"]["runs_started"] = 9
    am = AchievementManager(EventBus(), data)
    am._on_run_ended(result="death")
    assert not am.unlocked("first_night")


def test_fresh_items_guaranteed_next_run():
    """Ein útgáfa per röð hliðatöflunnar, á alvöru hæð: nýopnað kemur örugglega."""
    def gated_run(aids, seed, biome=1):
        game = new_game()
        gated(game)
        open_items(game.save_data, *aids)
        return game, run_on(game, seed, biome)

    # rune: fyrsta tilboð með ≥ 2 sætum hefur rúnina í sæti 0 (og ekki í 1-sæta tilboði)
    game, run = gated_run(["sling"], 5)
    rm = run.ctx.rune_manager
    one = rm.offer(1, random.Random(1))
    assert len(one) == 1
    offer = rm.offer(2, random.Random(2))
    assert offer[0] == "yr" and len(offer) == 2 and len(set(offer)) == 2
    assert rm.fresh_shown == ["yr"]                  # næsta tilboð: ekki þvingað aftur
    game.close()
    # stave: fyrsta blað runsins býður nýja stafinn fyrst
    game, run = gated_run(["draugar10"], 6)
    staves = run.addons.get("staves")
    page = staves.drop_page(run.player.pos)
    assert page is not None and page.serial == 0
    assert staves.page_offer(page)[0] == "ginfaxi"
    game.close()
    # event: nýr atburður er atburður 1. hæðar
    for seed in (1, 2, 3, 4):
        game, run = gated_run(["flares10"], seed)
        assert run.addons.get("events").event_id == "draugaljos"
        game.close()
    # encounter: nýr fundur á 1. hæð, líkurnar hunsaðar
    for seed in range(6):
        game, run = gated_run(["fylgja5"], seed)
        enc = run.addons.get("events").encounter
        assert enc is not None and enc.event_id == "fylgja", seed
        game.close()
    # mood: líkurnar hunsaðar á hæð bragsins (seed þar sem líkurnar segja nei)
    seed = next(s for s in range(500)
                if random.Random(moods_mod.mood_seed(s, 1)).random() >= MOODS["chance"])
    game, run = gated_run(["weather"], seed)
    assert _ref_pick_mood(seed, 1, run.floor) == (None, None)       # líkurnar sögðu nei
    assert run.addons.get("moods").mood_id == "hrun"
    game.close()
    # enemy (bylgjur): fyrsta kaup fyrstu bylgju fyrsta bardaga hæðarinnar
    game, run = gated_run(["first_night"], 9)
    room = next(r for r in run.floor.rooms if r.type == "combat")
    run._start_fight(room)
    assert run.director.pending[0][0] == "utburdur"
    assert run.director.pool.get("utburdur") == WAVES["pools"][1]["utburdur"]
    game.close()
    # enemy (Þorgeirsboli): húð á 2. hæð, líkurnar hunsaðar
    from solhvorf.addons.boli import boli_rng, plan_hide
    from solhvorf.config import BOLI
    placed = 0
    seeds = [s for s in range(500) if boli_rng(s, 2, BOLI["salt"]).random() >= BOLI["chance"]]
    for seed in seeds[:3]:
        game, run = gated_run(["daybreak"], seed, biome=2)
        boli = run.addons.get("boli")
        assert plan_hide(run.floor, seed, 2, extra=boli._prop_tiles()) is None
        forced = plan_hide(run.floor, seed, 2, extra=boli._prop_tiles(), force=True)
        assert (boli.hide is not None) == (forced is not None)
        placed += boli.hide is not None
        game.close()
    assert placed >= 1
    # haunt (Haugbúi): haugur á 1. hæð, líkurnar hunsaðar
    from solhvorf.addons.haunts import haunt_rng, plan_haug
    placed = 0
    seeds = [s for s in range(500)
             if haunt_rng(s, 1, HAUNTS["salt_haug"]).random() >= HAUNTS["haug_chance"]]
    for seed in seeds[:3]:
        game, run = gated_run(["treasure"], seed)
        haug = run.addons.get("haunts").haug
        assert plan_haug(run.floor, seed, 1) is None
        assert haug == plan_haug(run.floor, seed, 1, force=True)
        placed += haug is not None
        game.close()
    assert placed >= 1


def test_locked_content_absent_on_real_floors():
    """Ný vistun með hlið: ekkert læst í runi (bylgjur, atburðir, fundir, bragur, haugur,
    húð, stafir)."""
    for seed in (1, 7, 42):
        for biome in (1, 2, 3):
            game = new_game()
            gated(game)
            run = run_on(game, seed, biome)
            events = run.addons.get("events")
            assert events.event_id not in ("draugaljos", "haugaeldur")
            assert events.encounter is None
            assert run.addons.get("moods").mood_id is None
            assert run.addons.get("haunts").haug is None
            assert run.addons.get("boli").hide is None
            staves = run.addons.get("staves")
            page = staves.drop_page(run.player.pos)
            assert page is not None
            assert set(staves.page_offer(page)) <= {"kaupaloki", "veidistafur"}
            for k, room in enumerate(r for r in run.floor.rooms if r.type == "combat"):
                d = run.director
                d.start(room, WAVES["budgets"][biome][k], random.Random(seed + k),
                        pool=run.fight_pool())
                planned = [p[0] for p in d.pending] + [e for w in d.waves for e in w]
                assert "utburdur" not in planned and "utburdur" not in d.pool
                d.reset()
            game.close()


def test_spawner_hooks_and_fresh_first():
    from solhvorf.world.spawner import fresh_first, group_of
    assert fresh_first([["draugur", "tilberi"], ["draugur"]], "utburdur") == \
        [["utburdur", "tilberi"], ["draugur"]]
    assert fresh_first([["draugur"], ["utburdur", "draugur"]], "utburdur") == \
        [["utburdur", "draugur"], ["draugur"]]
    assert fresh_first([["stufur"] * 3], "draugur") == [["draugur"]]
    assert fresh_first([], "utburdur") == [["utburdur"]]
    assert group_of("stufur") == 3

    class Hooks:
        def modify_stat(self, name, value):
            if name == "fight_pool":
                return {"draugur": 1}
            if name == "fight_budget":
                return 3
            if name == "next_wave_alive":
                return 5
            return value

    floor = FloorGenerator().generate(77, 1)
    world = _World(floor)
    world.addons = Hooks()
    d = WaveDirector(world)
    d.start(world.room, 9, random.Random(1))
    assert d.pool == {"draugur": 1} and d.budget == 3 and d.next_alive == 5
    assert all(p[0] == "draugur" for p in d.pending)
    d.start(world.room, 6, random.Random(1), elite_id="draugur")
    assert d.budget == 6                                  # fight_budget aðeins án Elite


def test_old_save_gets_v22_content_open():
    v1 = {"version": 1, "stats": {"runs_started": 1, "kills_by_enemy": {"draugur": 12},
                                  "total_silver": 40},
          "meta": {"bosses_defeated": {"natttroll": 1, "jolakottur": 0, "gryla": 0}},
          "achievements": {"first_light": {"unlocked": True, "date": "2026-12-01T10:00:00",
                                           "progress": 0}}}
    # Leið load(): migrate, deep_merge, uppfærslur, clamp (aðeins í minni)
    data = migrate(copy.deepcopy(v1))
    data = deep_merge(default_save(), data)
    data, errors = apply_upgrades(data)
    data = clamp(data)
    assert errors == [] and U.UPGRADE_ID in data["upgrades"]
    keys = [U.key_of(k, i) for k, i in U.BASE_UNLOCKS]
    assert data["meta"]["unlocks"] == keys
    assert data["meta"]["unlocks_new"] == [] and data["meta"]["unlocks_next"] == []
    a = data["achievements"]
    assert a["first_night"]["unlocked"] and a["first_night"]["progress"] == 1
    assert a["first_night"]["date"]
    assert a["draugar10"]["unlocked"] and a["draugar10"]["progress"] == 10
    assert not a["weather"]["unlocked"] and not a["natttroll2"]["unlocked"]
    assert a["first_light"]["date"] == "2026-12-01T10:00:00"
    # Hljóðlaust: engin achievement_unlocked, enginn toast; allt v2.2-efni opið
    env = Env(data=data)
    assert env.events == [] and env.toasts == []
    assert all(env.um.gate.is_open(k, i) for k, i in U.BASE_UNLOCKS)
    assert env.um.gate.fresh("rune") == ()
    assert env.end() == [{"aid": "first_light",             # X21: V39
                          "items": [("event", "dys", "Dys")]},
                         {"aid": "first_night",
                          "items": [("elite", "eyvindur", "Fjalla-Eyvindur")]}]
    # Sama gegnum SaveManager á diski (notendamappa prófanna, build/test_home/<pid>)
    home = os.environ["SOLHVORF_HOME"]
    folder = os.path.join(home, "v21_old_save")
    os.makedirs(folder, exist_ok=True)
    path = os.path.join(folder, "save.json")
    with open(path, "w", encoding="utf-8") as fh:
        json.dump(v1, fh)
    loaded = SaveManager(path).load()
    assert loaded["meta"]["unlocks"] == keys and loaded["achievements"]["first_night"]["unlocked"]
    # Keyrir aðeins einu sinni
    again, _ = apply_upgrades(copy.deepcopy(data))
    assert again["meta"]["unlocks"] == keys + [U.key_of("event", "dys"), U.key_of("elite", "eyvindur")]  # í env.end()


def test_old_save_v3_items_queue_two_by_two(monkeypatch):
    """Hlutir v3 sem opin afrek eiga fara í unlocks_new eins og annað."""
    reg = content.Registry(targets=SimpleNamespace(strings=SimpleNamespace(ACHIEVEMENTS={})))
    for aid in ("first_light", "daybreak", "solstice"):
        reg.unlock("variant", f"v_{aid}", aid, f"Nafn {aid}")
    monkeypatch.setattr(U, "_registry", lambda: reg)
    data = default_save()
    data["stats"]["runs_started"] = 4
    data = U.upgrade_open_v22(data, reg=content.REGISTRY)
    for aid in ("first_light", "daybreak", "solstice"):
        data["achievements"][aid]["unlocked"] = True
    env = Env(data=data)
    first = [a["aid"] for a in env.end()]
    assert first == ["first_light", "daybreak"]
    assert [a["aid"] for a in env.end()] == ["solstice"]
    assert env.um.gate.is_open("variant", "v_solstice")


def test_checks_are_pure():
    data = full_save()
    before = copy.deepcopy(data)
    for aid, check in content.REGISTRY.achievements.items():
        if check is None:
            continue
        first, second = check(data), check(data)
        assert first == second and isinstance(first, int), aid
        assert check(default_save()) == 0, aid
        assert check({}) == 0, aid                          # lyklar sem vantar telja 0
    assert data == before


def full_save():
    """„Full“ vistun (G1.7): öll skráð sjálfgildi, hver tala í stats og meta 10⁶, hver
    teljara-dict með alla lykla ENEMIES og BOSSES á 10⁶, öll vopn, flíkur á hámarki og
    run-saga með 20 færslum (rooms_cleared 10)."""
    big = 10 ** 6
    data = default_save()
    for section in ("stats", "meta"):
        for key, value in data[section].items():
            if isinstance(value, bool):
                continue
            if isinstance(value, (int, float)) or value is None:
                data[section][key] = big
    every = {k: big for k in list(ENEMIES) + list(BOSSES)}
    for key in ("kills_by_enemy", "bosses_defeated", "deaths_by_source", "runs_by_weapon",
                "wins_by_weapon"):
        data["stats"][key] = dict(every)
    data["meta"]["bosses_defeated"] = dict(every)
    data["meta"]["weapons_unlocked"] = list(WEAPONS)
    data["meta"]["garments"] = {g: len(c["costs"]) for g, c in GARMENTS.items()}
    data["run_history"] = [{"rooms_cleared": 10, "result": "victory"} for _ in range(20)]
    # X15 (b5, V26 C5): Skammdegi allt opið og 13 á hverju vopni
    data["meta"]["skammdegi"] = {"open": 13, "selected": 13,
                                 "best": {w: 13 for w in WEAPONS}}
    # V38: Sagnakverið fullt (codex_full)
    from solhvorf.meta import codex as _codex
    data["meta"]["codex"]["counts"] = {e.key: big for e in _codex.catalog()}
    data["stats"]["runs_by_weapon"].update({w: big for w in WEAPONS})
    return data


def test_every_registered_achievement_reachable():
    data = full_save()
    for aid, check in content.REGISTRY.achievements.items():
        assert check is not None, f"{aid}: ekkert check"
        target = content.REGISTRY.achievement_targets.get(aid)
        assert check(data) >= (target if target is not None else 1), aid


# ── Byrjandinn (G2.46) ─────────────────────────────
PACING_SILVER = (57, 57, 62, 124, 124, 291, 291, 315, 456, 456, 679, 679, 679, 849, 1018)


def _pacing_bosses(n):
    if n <= 5:
        return ()
    if n <= 10:
        return ("natttroll",)
    if n <= 14:
        return ("natttroll", "jolakottur")
    return ("natttroll", "jolakottur", "gryla")


def _pacing_floor(n):
    return 1 if n <= 5 else (2 if n <= 10 else 3)


def _buy_all_affordable(m, bus):
    """Ódýrast fyrst þar til ekkert dugar (tools/v3/economy_sim.py, byrjandinn)."""
    while True:
        options = [(m.garment_cost(g), "flik", g) for g in GARMENTS if m.can_buy_garment(g)]
        options += [(WEAPONS[w]["cost"], "vopn", w) for w in WEAPONS if m.can_buy_weapon(w)]
        if not options:
            return
        _cost, kind, ident = min(options)
        (m.buy_garment if kind == "flik" else m.buy_weapon)(ident)
        bus.flush()


def pacing_counts():
    env = Env()
    counts, waiting = [], []
    for n in range(1, 16):
        e = env.bus.emit
        e("run_started", weapon="atgeir", seed=n)
        for b in range(2, _pacing_floor(n) + 1):
            e("floor_entered", biome=b)
        for k in range(10):
            e("enemy_killed", enemy_id="draugur" if k < 5 else "tilberi", elite=False,
              lit=True, had_loot=False, pos=(0, 0))
        for _ in range(3):
            e("brazier_changed", pos=(0, 0), lit=True)
        for _ in range(2):
            e("flare_used")
        for _ in range(3):
            e("iframe_dodge", source_id="draugur")
        for _ in range(8):
            e("player_hit", amount=1)
        for k in range(3):
            e("room_cleared", index=k)
        for b in _pacing_bosses(n):
            e("boss_defeated", boss_id=b, no_hit=False, oil_left=50)
        waiting.append(bool(env.data["meta"]["unlocks_new"]))
        e("run_ended", result="victory" if n == 15 else "death", time_s=1200.0,
          silver=PACING_SILVER[n - 1], biome=_pacing_floor(n))
        env.bus.flush()
        counts.append(len(env.um.last_announced))
        _buy_all_affordable(env.meta, env.bus)
    return counts, env


def test_pacing_beginner_path():
    counts, env = pacing_counts()
    assert all(c <= 2 for c in counts), counts
    # Það sem opnast er tilkynnt í lok sama runs (eða næsta, mest tvö í senn): röðin með
    # efni V21 eingöngu (síðari pakkar fylla „opnar síðar“). Sjá skýrslu V21: „minnst 1 í
    # hverju runi 1–15“ stenst ekki í runum 7, 8, 13 og 15 án efnis síðari pakka.
    # X15 (samsetning b5): opnanir V23 (rúnir) og V25 (afbrigði) bætast við
    # X21 (samsetning b7): natttroll2 opnar Djáknann (V34), vísir 6: 1 → 2
    # X21 (samsetning b8): first_light opnar Dys (V39), vísir 0: 1 → 2
    assert counts == [2, 1, 1, 1, 2, 2, 2, 0, 1, 1, 2, 2, 0, 1, 1], counts
    assert sum(counts) == 19
    # X21 (samsetning b8): síðasta vopnið, keypt eftir run 15, opnar collector → Marbendill
    # (V39), sem bíður næsta runs
    assert env.data["meta"]["unlocks_new"] == ["encounter:marbendill"]
    opened = set(env.data["meta"]["unlocks"])
    assert {"enemy:utburdur", "stave:ginfaxi", "event:draugaljos", "rune:yr"} <= opened
    assert len(opened) >= 10


# ── Efnisskráin: unlock= framfylgt ────────────────
def test_registry_unlock_gates_new_content(monkeypatch):
    class Gervivera:
        pass

    targets = SimpleNamespace(
        config=SimpleNamespace(ENEMIES={}, WAVES={"pools": {1: {}}}),
        strings=SimpleNamespace(ENEMY_NAMES={}, ACHIEVEMENTS={}),
        enemies=SimpleNamespace(ENEMY_CLASSES={}),
        sprites=SimpleNamespace(SPRITES={}, EXTRA_SPRITES={}))
    reg = content.Registry(targets=targets)
    reg.enemy("gervivera", Gervivera, {"threat": 1}, "Gervivera", card=("Gervi", "Lína."),
              pools={1: 3}, unlock="first_night")
    reg.unlock("variant", "gervi_herbergi", "first_night", "Gerviherbergi")
    reg.unlock("kvod", "gustur", "boli_slain")
    with pytest.raises(ValueError):
        reg.unlock("enemy", "x", "first_night")            # tegund með eigið fall
    with pytest.raises(ValueError):
        reg.unlock("variant", "gervi_herbergi", "first_night")    # tvítekning
    with pytest.raises(ValueError):
        reg.unlock("variant", "y", "")
    monkeypatch.setattr(U, "_registry", lambda: reg)
    assert U.unlock_table()[("enemy", "gervivera")] == "first_night"
    assert U.items_of("first_night") == [("enemy", "utburdur"), ("enemy", "gervivera"),
                                         ("variant", "gervi_herbergi")]
    assert U.item_name("variant", "gervi_herbergi") == "Gerviherbergi"
    assert U.item_name("kvod", "gustur") == "gustur"
    save = default_save()
    game = fake_game(save)
    gate = game.unlocks.gate
    assert not gate.is_open("enemy", "gervivera") and not gate.is_open("variant",
                                                                        "gervi_herbergi")
    floor = FloorGenerator().generate(5, 1)
    world = _World(floor, game=game)
    d = WaveDirector(world)
    d.start(world.room, 8, random.Random(3), pool={"draugur": 1, "gervivera": 3})
    assert "gervivera" not in d.pool
    env = Env(data=save)
    env.data["achievements"]["first_night"]["unlocked"] = True
    announced = env.end()
    assert [(k, i) for k, i, _ in announced[0]["items"]] == U.items_of("first_night")
    assert gate.is_open("enemy", "gervivera") and gate.is_open("variant", "gervi_herbergi")
    assert "Gerviherbergi" in env.toasts[0][2]


def test_achievement_registration_api():
    reg = content.Registry(targets=SimpleNamespace(strings=SimpleNamespace(ACHIEVEMENTS={})))
    reg.achievement("a1", "A", "Skilyrði.", lambda s: 1, target=3,
                    icon=("rune", "fe", None))
    reg.achievement("a2", "B", "Skilyrði.")
    assert reg.achievement_targets == {"a1": 3, "a2": None}
    assert reg.achievement_icons == {"a1": ("rune", "fe", None)}
    with pytest.raises(ValueError):
        reg.achievement("a3", "C", "K.", lambda s: 1, target=0)
    with pytest.raises(ValueError):
        reg.achievement("a3", "C", "K.", lambda s: 1, icon=("bull", "x", None))
    assert "a3" not in reg.achievements and "a3" not in reg.achievement_targets
    fn = lambda s: 2                                        # noqa: E731
    reg.achievement_check("a2", fn)
    assert reg.achievements["a2"] is fn
    with pytest.raises(ValueError):
        reg.achievement_check("a2", fn)                     # þegar til
    with pytest.raises(ValueError):
        reg.achievement_check("ekki_til", fn)
    calls = []
    reg.listener("run_ended", lambda game, **data: calls.append((game, data)))
    game = SimpleNamespace(events=EventBus())
    assert content.attach(game, reg) == 1
    game.events.emit("run_ended", result="death")
    game.events.flush()
    assert calls == [(game, {"result": "death"})]


# ── Afrekaskjárinn ────────────────────────────────
def test_screen_scroll_and_opens_line():
    from solhvorf.states.achievements import AchievementsState, card_rect
    from solhvorf.states.main_menu import MainMenuState
    from solhvorf.scenes.base import tap
    game = new_game()
    game.stack.switch(MainMenuState(game))
    state = AchievementsState(game)
    game.stack.push(state)
    for _ in range(2):
        game.step_frame(FIXED_DT, [])
    assert state.row_count() == 9 and state.max_scroll() == 5 and state.scroll == 0   # X15
    assert not state.visible(16) and state.visible(15)
    for _ in range(9):
        tap(game, "s")
    assert state.scroll == 5 and state.visible(30) and not state.visible(15)   # X15
    tap(game, "w")
    assert state.scroll == 4                                                   # X15
    for _ in range(9):
        tap(game, "w")
    assert state.scroll == 0
    # Hlið af (headless): læst → „Opnar“, opið → „Opnaði“, ekkert án verðlauna
    assert state.opens_text("daybreak") == "Opnar: Þorgeirsboli, Hverafugl"   # X21: V29
    assert state.opens_text("solstice") == "Opnar: Dagur, Gáttaþefur, Skammdegi"   # X15
    assert state.opens_text("braziers50") == "Opnar: Ing"                       # X15
    game.save_data["achievements"]["weather"].update(unlocked=True, date="2026-12-21T10:00:00")
    assert state.opens_text("weather") == "Opnaði: Hrunhætta, Skafrenningur, Glóðagos, Álagablettur"  # X21: V32
    # Hlið á: bíður og opnaði
    gated(game)
    assert state.opens_text("weather").startswith("Bíður: ")
    game.events.emit("run_ended", result="death", time_s=1.0, silver=0, biome=1)
    game.events.flush()
    assert state.opens_text("weather").startswith("Opnaði: ")
    for i, aid in enumerate(ACHIEVEMENTS):
        rect = card_rect(i)
        for role, text, pos, size, align in state.card_parts(aid):
            r = game.assets.font(size).render(text, True, (255, 255, 255)).get_rect()
            setattr(r, align, pos)
            assert rect.contains(r), (aid, role, text)
        roles = [p[0] for p in state.card_parts(aid)]
        if "opens" in roles:
            assert roles.count("cond") <= 2
    # Teikning við hámarksskrun: spjald 30 sést hliðrað, ekkert utan listans
    for _ in range(9):
        tap(game, "s")
    game.step_frame(FIXED_DT, [])
    surf = game.screen
    rect = card_rect(30).move(0, state.scroll_dy())
    assert state.list_rect().contains(rect)
    assert surf.get_at(rect.center) != surf.get_at((rect.centerx, 700))
    game.close()
