"""test_v23_runir.py (v3 · V23): rúnir 18 → 26 og tíu bandrúnir.

Tölur rúnanna eru lesnar úr RUNES[id] og BANDRUNES (ekki bókstafir), svo stilling talna
(V47) breytir engu prófi; aðeins reglur (líkur 0–1, 1 eða 2 damage) eru bókstafir.

Sum próf hér lesa krókana sem samsetning bylgju 5 setur í sameiginlegar skrár (V23 skilaði
kóðabútunum): `RoomFightMixin.roll_reward` og `_update_shadow` (run_rooms.py, V25 setur
inn), `Player.on_hurt`/`hurt_blink_hidden` (player.py) og `open_rune_choice(source=…)`
(run.py). Þau eru merkt „bíður samsetningar“ í docstring sínu.
"""

import random
from types import SimpleNamespace

import pygame
import pytest
from pygame.math import Vector2

from solhvorf import config, strings
from solhvorf.combat.collision import circle_hits_wall
from solhvorf.config import (CHEST, FIXED_DT, FLARE, LAMP, PALETTE, PLAYER, RARITY_COLORS,
                             RARITY_WEIGHTS, RUNE_GLYPHS, RUNE_OFFERS, RUNES, TILE, WAVES,
                             WEAPONS, WINDOW)
from solhvorf.core.events import EventBus
from solhvorf.entities.lantern import light_radius
from solhvorf.entities.props import Barrel, Brazier, Chest
from solhvorf.runes import RUNE_CLASSES, RuneManager, StatRune
from solhvorf.runes import v23_runir as V
from tests.test_runes import Events, add_enemy, rune_world, swing

OLD_18 = ("fe", "ur", "thurs", "oss", "reid", "kaun", "hagall", "naud", "iss", "ar", "sol",
          "tyr", "bjarkan", "madur", "logur", "yr", "aegishjalmur", "vegvisir")
BAND_IDS = ("midnaetursol", "hrimhagl", "berserksgangur", "skelfir", "gandreid", "gnaegd",
            "solbruni", "jotunmodur", "banaskot", "dagrenning")
FORN_IDS = ("jor", "vend", "ing", "gjof", "elgur", "perd", "odal", "dagur")
PARENTS = {"midnaetursol": ("sol", "ur"), "hrimhagl": ("hagall", "iss"),
           "berserksgangur": ("tyr", "naud"), "skelfir": ("oss", "aegishjalmur"),
           "gandreid": ("reid", "logur"), "gnaegd": ("fe", "bjarkan"),
           "solbruni": ("sol", "kaun"), "jotunmodur": ("thurs", "ar"),
           "banaskot": ("kaun", "yr"), "dagrenning": ("dagur", "oss")}
UNLOCKS = {"jor": "dodge25", "vend": "rune_master", "ing": "braziers50", "gjof": "rune_master",
           "elgur": "near_death", "perd": "in_the_dark", "odal": "flikur8", "dagur": "solstice"}
MS = 1000.0


# ── Hjálp ─────────────────────────────────────────
def cfg(rid):
    return RUNES[rid]


def tick_runes(manager, ms, step_ms=FIXED_DT * MS):
    """Eins og viðbótin addons/v23_runir.py: tick(dt) á rúnum sem hafa það."""
    left = float(ms)
    while left > 1e-9:
        dt = min(step_ms, left)
        for rune in manager.runes:
            tick = getattr(rune, "tick", None)
            if tick is not None:
                tick(dt / MS)
        left -= dt


def owner_listeners(bus, owner):
    return [o for items in bus._listeners.values() for _, o in items if o is owner]


def fake_manager(owned=(), world=None):
    """RuneManager sem „á“ rúnirnar (án on_acquire): aðeins id skipta máli í tilboði."""
    m = RuneManager(world)
    for rid in owned:
        m.runes.append(SimpleNamespace(id=rid))
    return m


def offer_world(seed=7, biome=1, weapon="atgeir"):
    """Heimur tilboðs með ctx (seed, hæð) og vopni; engin gátt (OPEN)."""
    return SimpleNamespace(ctx=SimpleNamespace(seed=seed, biome_index=biome, weapon=weapon),
                           player=SimpleNamespace(weapon=SimpleNamespace(weapon_id=weapon)))


def _ref_offer(owned, count, rng):
    """Afrit af reikniriti v2.2 (RuneManager.offer fyrir V21/V23)."""
    free = {}
    for rune_id, c in RUNES.items():
        if rune_id not in owned:
            free.setdefault(c["rarity"], []).append(rune_id)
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


class BossStub:
    """Lágmarks-„Boss“ (boss_id): skráir stun, slow og bakslag; tekur damage."""

    def __init__(self, pos):
        self.boss_id = "natttroll"
        self.enemy_id = "natttroll"
        self.pos = Vector2(pos)
        self.alive = True
        self.dead = False
        self.radius = 18.0
        self.hp = 900
        self.vulnerable_mult = 1.0
        self.calls = []

    def stun(self, ms):
        self.calls.append(("stun", ms))

    def slow(self, fraction, ms):
        self.calls.append(("slow", fraction, ms))

    def apply_knockback(self, vec):
        self.calls.append(("knockback", Vector2(vec)))

    def take_damage(self, amount, source=None):
        self.hp -= amount
        return True


def new_game():
    from solhvorf.game import Game
    return Game(headless=True, save_path=None, audio=False)


def real_run(runes=(), weapon="atgeir"):
    from solhvorf.scenes.base import new_run, protect
    game = new_game()
    run = new_run(game, weapon=weapon)
    for rid in runes:
        run.take_rune(rid)
    protect(run)
    game.events.flush()
    return game, run


# ══ Skráning ═══════════════════════════════════════
def test_registration_order_and_band_never_drawn():
    ids = list(RUNES)
    assert len(ids) == 36 and ids[-1] == "dagur"
    assert tuple(ids[:18]) == OLD_18
    assert tuple(ids[18:28]) == BAND_IDS and tuple(ids[28:]) == FORN_IDS
    assert "band" not in RARITY_WEIGHTS
    assert set(strings.RARITY_NAMES) == {"common", "rare", "mighty"}
    assert RARITY_COLORS["band"] == "#C792EA" == PALETTE["v"]
    assert config.RUNE_NEEDS == {"tyr": "melee", "iss": "melee"}
    assert config.BANDRUNES == {"slot_chance": 0.5, "salt": 0xBA4D}
    assert strings.BANDRUNE == {"rarity": "Bandrún", "meaning": "{a} + {b}"}
    assert config.KEYS["pick_4"] == ["4"]
    for rid in BAND_IDS:
        c = cfg(rid)
        a, b = PARENTS[rid]
        assert c["rarity"] == "band" and tuple(c["parents"]) == (a, b)
        assert strings.RUNES[rid]["meaning"] == strings.BANDRUNE["meaning"].format(
            a=strings.RUNES[a]["name"], b=strings.RUNES[b]["name"])
        # tákn = línur beggja foreldra í sömu röð, engin lína tvisvar
        want = list(RUNE_GLYPHS[a]) + [l for l in RUNE_GLYPHS[b] if l not in RUNE_GLYPHS[a]]
        assert [tuple(l) for l in RUNE_GLYPHS[rid]] == [tuple(l) for l in want], rid
    assert [tuple(l) for l in RUNE_GLYPHS["hrimhagl"]] == [tuple(l) for l in RUNE_GLYPHS["hagall"]]
    for rid in BAND_IDS + FORN_IDS:
        assert issubclass(RUNE_CLASSES[cfg(rid)["cls"]], V._V23Rune)
        assert cfg(rid)["cls"] != "StatRune"
        for x1, y1, x2, y2 in RUNE_GLYPHS[rid]:
            assert 0 <= min(x1, x2) and max(x1, x2) <= 4 and 0 <= min(y1, y2) and max(y1, y2) <= 6
    from solhvorf import content
    unlocks = content.REGISTRY.unlocks
    for rid in BAND_IDS:
        assert unlocks[("rune", rid)] is None
    for rid, aid in UNLOCKS.items():
        assert unlocks[("rune", rid)] == aid
    # 10 000 tilboð (steinn og Boss, með heimi) án foreldra: engin bandrún
    rng = random.Random(23)
    pool = [r for r in OLD_18 + FORN_IDS]
    world = offer_world()
    band = set(BAND_IDS)
    for i in range(10000):
        owned = rng.sample(pool, i % 6)
        if any(all(p in owned for p in PARENTS[b]) for b in BAND_IDS):
            owned = owned[:1]
        m = fake_manager(owned, world)
        offer = m.offer(1 + i % 3, rng, source=("rune_stone", "boss", None)[i % 3])
        assert not band & set(offer), (owned, offer)


def test_bandrune_slot_rate():
    world = offer_world(seed=11)
    m = fake_manager(("sol", "ur"), world)
    rng = random.Random(5)
    hits, n = 0, 2000
    for i in range(n):
        source = "rune_stone" if i % 2 else "boss"
        count = RUNE_OFFERS[source]
        offer = m.offer(count, rng, source=source)
        assert len(offer) == count and len(set(offer)) == count
        bands = [r for r in offer if cfg(r)["rarity"] == "band"]
        assert len(bands) <= 1
        if bands:
            assert offer[0] == "midnaetursol"
            hits += 1
    assert m.band_offers == n
    assert abs(hits / n - config.BANDRUNES["slot_chance"]) <= 0.05
    # Aldrei hjá Huldukonu (ekkert source eða "merchant")
    for i in range(2000):
        assert "midnaetursol" not in m.offer(RUNE_OFFERS["merchant"], rng,
                                             source=(None, "merchant")[i % 2])
    # Jafnar líkur milli bandrúna sem eru í boði
    m3 = fake_manager(("sol", "ur", "kaun", "hagall", "iss"), offer_world(seed=3))
    seen = {}
    for _ in range(3000):
        for r in m3.offer(2, rng, source="rune_stone"):
            if cfg(r)["rarity"] == "band":
                seen[r] = seen.get(r, 0) + 1
    assert set(seen) == {"midnaetursol", "solbruni", "hrimhagl"}
    total = sum(seen.values())
    assert all(abs(v / total - 1 / 3) <= 0.05 for v in seen.values()), seen
    # Án heims: ekkert bandrúnarsæti
    assert all(cfg(r)["rarity"] != "band"
               for _ in range(500) for r in fake_manager(("sol", "ur")).offer(
                   2, rng, source="rune_stone"))


def test_bandrune_fills_empty_offer_and_respects_fresh_rune():
    # Venjulega tilboðið tómt: bandrún fyllir það alltaf
    every = [r for r in RUNES if cfg(r)["rarity"] != "band"]
    for seed in range(200):
        m = fake_manager(every, offer_world(seed=seed))
        offer = m.offer(2, random.Random(seed), source="boss")
        assert len(offer) == 1 and cfg(offer[0])["rarity"] == "band"
    # Nýopnuð rún V21 í sæti 0: bandrúnin fer í sæti 1
    from solhvorf.meta import unlocks as U
    from solhvorf.meta.save import default_save
    found = 0
    for seed in range(60):
        save = default_save()
        save["meta"]["unlocks"].append("rune:jor")
        save["meta"]["unlocks_next"].append("rune:jor")
        um = U.UnlockManager(None, save, None, True)
        game = SimpleNamespace(gating=True, unlocks=um, save_data=save)
        world = SimpleNamespace(game=game, ctx=SimpleNamespace(seed=seed, biome_index=1,
                                                               weapon="atgeir"))
        m = fake_manager(("sol", "ur"), world)
        offer = m.offer(2, random.Random(seed), source="rune_stone")
        assert offer[0] == "jor" and len(offer) == 2
        if offer[1] == "midnaetursol":
            found += 1
        else:
            assert "midnaetursol" not in offer
    assert found >= 10


def test_offer_skips_melee_runes_without_melee():
    assert "arc" not in WEAPONS["slongva"]["lmb"] and "arc" in WEAPONS["atgeir"]["lmb"]
    rng = random.Random(9)
    sling = fake_manager((), offer_world(weapon="slongva"))
    for _ in range(2000):
        assert not {"tyr", "iss"} & set(sling.offer(3, rng))
    seen = set()
    atgeir = fake_manager((), offer_world(weapon="atgeir"))
    for _ in range(2000):
        seen.update(atgeir.offer(3, rng))
    assert {"tyr", "iss"} <= seen
    # Í alvöru runi: vopnið (player.weapon) ræður
    game, run = real_run(weapon="slongva")
    try:
        assert run.ctx.rune_manager.weapon_id() == "slongva"
        for _ in range(500):
            assert not {"tyr", "iss"} & set(run.ctx.rune_manager.offer(3, rng))
    finally:
        game.close()


def test_offer_unchanged_without_new_rules():
    pool = [r for r in RUNES if cfg(r)["rarity"] != "band" and r != "gjof"]
    pick = random.Random(77)
    for seed in range(400):
        owned = pick.sample(pool, seed % 9)
        count = seed % 5
        for world, source in ((None, None), (None, "boss"), (offer_world(seed), None),
                              (offer_world(seed), "merchant")):
            a, b = random.Random(seed), random.Random(seed)
            m = fake_manager(owned, world)
            assert m.offer(count, a, source=source) == _ref_offer(set(owned), count, b)
            assert a.getstate() == b.getstate()
        # Steinn með heimi, án Gjafar og án foreldrapara: sama tilboð
        safe = [r for r in owned if r not in {p for ps in PARENTS.values() for p in ps}]
        a, b = random.Random(seed), random.Random(seed)
        assert (fake_manager(safe, offer_world(seed)).offer(count, a, source="rune_stone")
                == _ref_offer(set(safe), count, b))
        assert a.getstate() == b.getstate()


# ══ Gjöf og fjögur spjöld ══════════════════════════
def test_gjof_counts():
    m = fake_manager(("gjof",), offer_world())
    extra = cfg("gjof")["extra"]
    rng = random.Random(1)
    for _ in range(50):
        assert len(m.offer(RUNE_OFFERS["rune_stone"], rng, source="rune_stone")) == \
            RUNE_OFFERS["rune_stone"] + extra
        assert len(m.offer(RUNE_OFFERS["boss"], rng, source="boss")) == RUNE_OFFERS["boss"] + extra
        assert len(m.offer(RUNE_OFFERS["merchant"], rng)) == RUNE_OFFERS["merchant"]
        assert len(m.offer(RUNE_OFFERS["merchant"], rng, source="merchant")) == \
            RUNE_OFFERS["merchant"]
    # on_remove: Gjöf er klasi án talna; RuneManager les eignina (has)
    world, player, weapon, manager = rune_world()
    rune = manager.take("gjof")
    rune.on_remove(world)
    assert rune.removed


def test_gjof_four_boss_cards_fit_screen():
    from solhvorf.states.rune_choice import CARD_X_FALLBACK, RuneChoiceState
    from solhvorf.ui import layout
    assert layout.RUNE_CHOICE["card_x"].get(4, CARD_X_FALLBACK[4]) == (10, 330, 650, 970)
    game, run = real_run(("gjof",))
    try:
        offer = run.ctx.rune_manager.offer(RUNE_OFFERS["boss"], run.rng, source="boss")
        assert len(offer) == 4
        assert run.open_rune_choice(len(offer), source="boss", can_skip=False, offer=offer)
        top = game.stack.top
        assert isinstance(top, RuneChoiceState) and top.offer == offer
        rects = top.card_rects()
        screen = pygame.Rect(0, 0, *WINDOW)
        assert len(rects) == 4
        for i, r in enumerate(rects):
            assert screen.contains(r), r
            for other in rects[i + 1:]:
                assert not r.colliderect(other)
        assert "[4]" in top.hint_text()
        for _ in range(40):                     # varnartími Boss-rúnavals líður
            game.step_frame(FIXED_DT, [])
        surf = pygame.Surface(WINDOW)
        top.draw(surf, 1.0)
        for i, rid in enumerate(offer):
            r = top.card_draw_rect(i)
            color = tuple(pygame.Color(RARITY_COLORS[cfg(rid)["rarity"]]))[:3]
            assert tuple(surf.get_at((r.left, r.centery)))[:3] == color, rid
        key = pygame.key.key_code("4")
        game.step_frame(FIXED_DT, [pygame.event.Event(pygame.KEYDOWN, key=key, mod=0,
                                                      unicode="", scancode=0)])
        assert game.stack.top is run and run.ctx.runes[-1] == offer[3]
    finally:
        game.close()


def test_gjof_boss_offer_through_runstate():
    """Bíður samsetningar (run.py: open_rune_choice sendir source áfram í offer)."""
    game, run = real_run(("gjof",))
    try:
        shown = run.open_rune_choice(RUNE_OFFERS["boss"], source="boss", can_skip=False)
        assert shown is not None and len(shown) == RUNE_OFFERS["boss"] + cfg("gjof")["extra"]
        assert len(game.stack.top.card_rects()) == len(shown)
    finally:
        game.close()


# ══ Fornrúnirnar átta ══════════════════════════════
def test_jor_speed_after_dash_and_on_remove():
    world, player, weapon, manager = rune_world(player_x=10 * TILE)
    rune = manager.take("jor")
    c = cfg("jor")
    assert player.walk_speed == pytest.approx(PLAYER["speed"])
    player.move_input = Vector2(1, 0)
    assert player.dash()
    world.bus.flush()
    assert player.walk_speed == pytest.approx(PLAYER["speed"] * (1 + c["speed"]))
    tick_runes(manager, c["ms"] - 20)
    assert player.walk_speed == pytest.approx(PLAYER["speed"] * (1 + c["speed"]))
    tick_runes(manager, 40)
    assert player.walk_speed == pytest.approx(PLAYER["speed"])
    rune.left_ms = 500.0
    rune.on_remove(world)
    assert player.walk_speed == pytest.approx(PLAYER["speed"])
    assert owner_listeners(world.bus, rune) == []


def test_vend_stacks_cap_and_decay():
    world, player, weapon, manager = rune_world()
    rune = manager.take("vend")
    c = cfg("vend")
    assert manager.stat("damage_bonus", 0.0) == 0.0
    for k in range(c["max_stacks"] + 2):
        world.bus.emit("enemy_killed", enemy_id="draugur", elite=False, pos=Vector2(0, 0))
        world.bus.flush()
        n = min(k + 1, c["max_stacks"])
        assert manager.stat("damage_bonus", 0.0) == pytest.approx(c["damage"] * n)
    assert c["damage"] * c["max_stacks"] == pytest.approx(0.30)
    tick_runes(manager, c["decay_ms"] - 50)
    world.bus.emit("enemy_killed", enemy_id="draugur", elite=False, pos=Vector2(0, 0))
    world.bus.flush()                                   # dráp: klukkan byrjar aftur
    tick_runes(manager, c["decay_ms"] - 50)
    assert rune.stacks == c["max_stacks"]
    tick_runes(manager, 100)
    assert rune.stacks == 0 and manager.stat("damage_bonus", 0.0) == 0.0
    world.bus.emit("enemy_killed", enemy_id="draugur", elite=False, pos=Vector2(0, 0))
    world.bus.flush()
    rune.on_remove(world)
    assert manager.stat("damage_bonus", 0.0) == 0.0 and owner_listeners(world.bus, rune) == []


def test_ing_reward_chance_set_and_on_remove():
    world, player, weapon, manager = rune_world()
    rune = manager.take("ing")
    assert isinstance(rune, StatRune)
    assert manager.stat("reward_chance", 0.15) == cfg("ing")["set"] == 1.0
    assert manager.stat("reward_chance", WAVES["reward_chance"]) == 1.0
    rune.on_remove(world)
    assert manager.stat("reward_chance", 0.15) == 0.15


def test_ing_set_beats_lower_base(monkeypatch):
    """Bíður samsetningar (run_rooms.py: roll_reward les self.stat("reward_chance"))."""
    game, run = real_run()
    try:
        monkeypatch.setitem(WAVES, "reward_chance", 0.15)     # eins og Skammdegi 4
        room = next(r for r in run.floor.rooms if r.type == "combat")
        without = sum(run.roll_reward(room, 5) is not None for _ in range(300))
        assert without < 150
        run.take_rune("ing")
        assert all(run.roll_reward(room, 5) is not None for _ in range(300))
    finally:
        game.close()


def test_elgur_push_stun_and_iframes_stat():
    world, player, weapon, manager = rune_world(player_x=20 * TILE)
    rune = manager.take("elgur")
    c = cfg("elgur")
    assert manager.stat("iframes_ms", PLAYER["iframes_ms"]) == PLAYER["iframes_ms"] + c["add"]
    near = add_enemy(world, player.pos + Vector2(c["radius"] - 8, 0))
    up = add_enemy(world, player.pos + Vector2(0, -20))
    far = add_enemy(world, player.pos + Vector2(-(c["radius"] + 12), 0))
    boss = BossStub(player.pos + Vector2(0, 20))
    world.enemies.append(boss)
    start = {e: Vector2(e.pos) for e in (near, up, far)}
    world.bus.emit("player_hit", amount=1, source_id="draugur")
    world.bus.flush()
    for e in (near, up):
        assert e.stun_ms == pytest.approx(c["stun_ms"]) and e.knockback_active
    assert far.stun_ms == 0 and not far.knockback_active and boss.calls == []
    for _ in range(10):                                 # bakslagið (100 ms) klárast
        for e in (near, up):
            e.update(FIXED_DT)
    assert (near.pos - start[near]).length() == pytest.approx(c["push_px"], abs=1.0)
    assert near.pos.x > start[near].x
    assert up.pos.y < start[up].y
    rune.on_remove(world)
    assert manager.stat("iframes_ms", PLAYER["iframes_ms"]) == PLAYER["iframes_ms"]
    assert owner_listeners(world.bus, rune) == []


def test_elgur_iframes_1200_and_blink():
    """Bíður samsetningar (player.py: on_hurt og hurt_blink_hidden lesa
    stat("iframes_ms"))."""
    def hurt_profile(with_elgur):
        world, player, weapon, manager = rune_world()
        if with_elgur:
            manager.take("elgur")
        assert player.take_damage(1, "lava")
        total = player.iframes_ms
        assert player.hurt_ms == total
        hidden = []
        while player.hurt_ms > 0:
            hidden.append(player.hurt_blink_hidden)
            player.update(FIXED_DT)
        assert not player.invulnerable
        return total, hidden

    base, blink0 = hurt_profile(False)
    assert base == PLAYER["iframes_ms"] == 800
    total, blink1 = hurt_profile(True)
    assert total == PLAYER["iframes_ms"] + cfg("elgur")["add"] == 1200
    assert len(blink1) == pytest.approx(total / (FIXED_DT * MS), abs=1)
    # Blikkið byrjar sýnilegt og skiptir á hálfri lotu fresti alla 1200 ms (ekki 800)
    from solhvorf.entities.player import HURT_BLINK_HZ
    half = MS / (2 * HURT_BLINK_HZ)

    def changes(seq):
        return sum(1 for x, y in zip(seq, seq[1:]) if x != y)

    assert blink0[0] is False and blink1[0] is False
    assert changes(blink0) == pytest.approx(base / half - 1, abs=1)
    assert changes(blink1) == pytest.approx(total / half - 1, abs=1)
    tail = blink1[len(blink0):]
    assert True in tail and False in tail


def test_elgur_push_never_through_wall_or_locked_door():
    from solhvorf.scenes.base import begin_fight, open_tile_center, place
    game, run = real_run(("elgur",))
    try:
        floor = run.floor
        room = next(r for r in floor.rooms if r.type == "combat")
        director = begin_fight(game, run, room)
        assert director.active
        assert all(g.closed for g in run.room_gates[room.index])
        inside = [t for t in room.interior_tiles()
                  if floor.is_floor_tile(*t) and not floor.is_wall(*t)]
        door_tiles = {t for g in run.room_gates[room.index] for t in g.tiles}
        near_door = [t for t in inside
                     if any(abs(t[0] - d[0]) + abs(t[1] - d[1]) == 1 for d in door_tiles)]
        xs = [t[0] for t in inside]
        ys = [t[1] for t in inside]
        corners = [t for t in inside if t[0] in (min(xs), max(xs)) and t[1] in (min(ys), max(ys))]
        assert near_door and corners
        center = Vector2(room.center_px())
        rng = random.Random(23)
        from solhvorf.scenes.base import add_enemy as spawn
        enemies = [spawn(run, eid, center, room=room, director=director)
                   for eid in ("draugur", "utilegumadur", "tilberi")]
        radius = cfg("elgur")["radius"]
        for k in range(200):
            tile = rng.choice(near_door if k % 2 else corners)
            spot = Vector2((tile[0] + 0.5) * TILE, (tile[1] + 0.5) * TILE)
            toward = center - spot
            toward = toward.normalize() if toward.length_squared() else Vector2(1, 0)
            ppos = spot + toward.rotate(rng.uniform(-50, 50)) * rng.uniform(12, radius - 14)
            place(run.player, open_tile_center(run, ppos, room))
            for i, e in enumerate(enemies):
                jitter = Vector2(rng.uniform(-5, 5), rng.uniform(-5, 5))
                pos = spot + jitter
                if circle_hits_wall(floor.is_wall, pos.x, pos.y, e.radius):
                    pos = Vector2(spot)
                place(e, pos)
                e.stun_ms = 0.0
                e._kb_left_ms = 0.0
            game.events.emit("player_hit", amount=1, source_id="draugur")
            game.events.flush()
            for _ in range(10):
                for e in enemies:
                    e.update(FIXED_DT)
            for e in enemies:
                tx, ty = floor.tile_at(e.pos)
                assert not floor.is_wall(tx, ty), (k, e.enemy_id, (tx, ty))
                assert room.contains_tile(tx, ty), (k, e.enemy_id, (tx, ty))
                assert (tx, ty) not in door_tiles
    finally:
        game.close()


def test_perd_dark_bonus_and_shadow_delay_and_on_remove():
    world, player, weapon, manager = rune_world(oil=50.0)
    rune = manager.take("perd")
    c = cfg("perd")
    assert manager.stat("shadow_delay_ms", LAMP["shadow_delay_ms"]) == \
        pytest.approx(LAMP["shadow_delay_ms"] * c["shadow_mult"]) == pytest.approx(12000)
    player.lantern.oil = c["oil"] + 1
    assert manager.stat("damage_bonus", 0.0) == 0.0 and manager.stat("speed_mult", 1.0) == 1.0
    player.lantern.oil = c["oil"]
    assert manager.stat("damage_bonus", 0.0) == pytest.approx(c["damage"])
    assert manager.stat("speed_mult", 1.0) == pytest.approx(1.0 + c["speed"])
    d = add_enemy(world, player.pos + Vector2(20, 0))
    swing(world, weapon)
    assert d.hp == 24 - round(WEAPONS["atgeir"]["lmb"]["damage"] * (1 + c["damage"]))
    rune.on_remove(world)
    assert manager.stat("damage_bonus", 0.0) == 0.0
    assert manager.stat("shadow_delay_ms", LAMP["shadow_delay_ms"]) == LAMP["shadow_delay_ms"]


def test_perd_shadow_waits_longer():
    """Bíður samsetningar (run_rooms.py: _update_shadow les self.stat("shadow_delay_ms"))."""
    game, run = real_run(("perd",))
    try:
        delay = LAMP["shadow_delay_ms"] * cfg("perd")["shadow_mult"]
        run._shadow_ms = 0.0
        run.player.lantern.oil = 0.0
        run._update_shadow((LAMP["shadow_delay_ms"] + 500) / MS)
        assert run.shadow is None
        run._update_shadow((delay - LAMP["shadow_delay_ms"]) / MS)
        assert run.shadow is not None
    finally:
        game.close()


def test_odal_bonus_per_10_silver_capped():
    world, player, weapon, manager = rune_world()
    world.ctx = SimpleNamespace(silver=0)
    rune = manager.take("odal")
    c = cfg("odal")
    for silver, want in ((0, 0.0), (9, 0.0), (10, c["damage"]), (95, 9 * c["damage"]),
                         (299, 29 * c["damage"]), (1000, c["max"])):
        world.ctx.silver = silver
        assert manager.stat("damage_bonus", 0.0) == pytest.approx(want), silver
    rune.on_remove(world)
    assert manager.stat("damage_bonus", 0.0) == 0.0


def test_dagur_cost_damage_stun_and_on_remove():
    world, player, weapon, manager = rune_world(oil=50.0)
    rune = manager.take("dagur")
    c = cfg("dagur")
    brazier = Brazier(player.pos + Vector2(30, 0), world.floor, bus=world.bus)
    world.braziers = [brazier]
    near = add_enemy(world, brazier.pos + Vector2(0, c["radius"] - 6))
    far = add_enemy(world, brazier.pos + Vector2(c["radius"] + 10, 0))
    boss = BossStub(brazier.pos + Vector2(-20, 0))
    world.enemies.append(boss)
    brazier.interact(player)
    assert brazier.lit and player.lantern.oil == pytest.approx(50.0 - c["set"])
    world.bus.flush()
    assert near.hp == 24 - c["damage"] and near.stun_ms == pytest.approx(c["stun_ms"])
    assert far.hp == 24 and far.stun_ms == 0
    assert boss.hp == 900 - c["damage"] and boss.calls == []           # Boss: ekkert vank
    rune.on_remove(world)
    assert manager.stat("brazier_cost", LAMP["brazier_cost"]) == LAMP["brazier_cost"]
    assert owner_listeners(world.bus, rune) == []


def test_brazier_cost_without_dagur_and_without_stat():
    world, player, weapon, manager = rune_world(oil=50.0)
    b = Brazier(player.pos + Vector2(30, 0), world.floor, bus=world.bus)
    b.interact(player)
    assert player.lantern.oil == pytest.approx(50.0 - LAMP["brazier_cost"])
    plain = SimpleNamespace(lantern=player.lantern)
    b2 = Brazier(player.pos + Vector2(60, 0), world.floor, bus=world.bus)
    b2.interact(plain)
    assert player.lantern.oil == pytest.approx(50.0 - 2 * LAMP["brazier_cost"])


# ══ Bandrúnirnar tíu ═══════════════════════════════
def test_midnaetursol_min_radius_and_on_remove():
    world, player, weapon, manager = rune_world(oil=10.0)
    lamp = player.lantern
    assert lamp.min_radius_frac == 0.0
    assert lamp.radius() == pytest.approx(light_radius(10.0))
    rune = manager.take("midnaetursol")
    frac = cfg("midnaetursol")["min_radius_frac"]
    assert lamp.min_radius_frac == frac
    assert lamp.radius() == pytest.approx(frac * LAMP["radius_max"])
    lamp.oil = 90.0
    assert lamp.radius() == pytest.approx(light_radius(90.0))         # yfir lágmarkinu
    lamp.oil = 0.0
    assert lamp.radius() == pytest.approx(light_radius(0.0))          # ekkert lýsi: ekkert lágmark
    lamp.oil = 10.0
    rune.on_remove(world)
    assert lamp.min_radius_frac == 0.0 and lamp.radius() == pytest.approx(light_radius(10.0))


def test_hrimhagl_bigger_hail_stun_and_boss_slow():
    world, player, weapon, manager = rune_world(player_x=10 * TILE)
    manager.take("hagall")
    rune = manager.take("hrimhagl")
    c = cfg("hrimhagl")
    base = RUNES["hagall"]["radius"]
    assert manager.stat("hail_radius", base) == pytest.approx(base * c["radius_mult"]) == 36
    start = Vector2(player.pos)
    inside = add_enemy(world, start + Vector2(0, -30))
    outside = add_enemy(world, start + Vector2(-40, 0))
    boss = BossStub(start + Vector2(0, 30))
    world.enemies.append(boss)
    player.move_input = Vector2(1, 0)
    assert player.dash()
    world.bus.flush()
    assert inside.hp == 24 - RUNES["hagall"]["damage"]
    assert inside.stun_ms == pytest.approx(c["stun_ms"])
    assert outside.hp == 24 and outside.stun_ms == 0
    assert ("slow", c["boss_slow"], c["boss_slow_ms"]) in boss.calls
    assert not any(call[0] == "stun" for call in boss.calls)
    rune.on_remove(world)
    assert manager.stat("hail_radius", base) == base
    assert owner_listeners(world.bus, rune) == []


def test_berserksgangur_need_hp_4_and_faster_swings():
    world, player, weapon, manager = rune_world()
    manager.take("naud")
    rune = manager.take("berserksgangur")
    c = cfg("berserksgangur")
    lmb = WEAPONS["atgeir"]["lmb"]
    assert manager.stat("need_hp", RUNES["naud"]["hp"]) == c["set"] == 4
    player.hp = c["set"]
    d = add_enemy(world, player.pos + Vector2(20, 0))
    swing(world, weapon)
    assert d.hp == 24 - round(lmb["damage"] * (1 + RUNES["naud"]["damage"]))
    assert weapon.primary_cd_ms == pytest.approx(lmb["interval_ms"] * c["interval_mult"])
    player.hp = c["set"] + 1
    d2 = add_enemy(world, player.pos + Vector2(20, 0))
    d.alive = False
    swing(world, weapon)
    assert d2.hp == 24 - lmb["damage"]
    assert weapon.primary_cd_ms == pytest.approx(lmb["interval_ms"])
    player.hp = c["set"]
    rune.on_remove(world)
    swing(world, weapon)
    assert weapon.primary_cd_ms == pytest.approx(lmb["interval_ms"])
    assert manager.stat("need_hp", RUNES["naud"]["hp"]) == RUNES["naud"]["hp"]


def test_skelfir_feared_take_more_and_flare_cost():
    world, player, weapon, manager = rune_world(oil=100.0)
    manager.take("oss")
    rune = manager.take("skelfir")
    c = cfg("skelfir")
    assert player.flare_cost == c["set"] == 10
    assert rune.damage_mod in world.collision.damage_mods
    lmb = WEAPONS["atgeir"]["lmb"]
    scared = add_enemy(world, player.pos + Vector2(20, -3))
    scared.fear(2000)
    calm = add_enemy(world, player.pos + Vector2(20, 3))
    swing(world, weapon)
    assert scared.hp == 24 - round(lmb["damage"] * c["feared_mult"])
    assert calm.hp == 24 - lmb["damage"]
    # Ný hæð: nýtt CollisionSystem; on_floor (og tick) tengir aftur
    from solhvorf.combat.collision import CollisionSystem
    old = world.collision
    world.collision = CollisionSystem(world.floor, world.bus)
    rune.on_floor(world)
    assert rune.damage_mod in world.collision.damage_mods
    assert rune.damage_mod not in old.damage_mods
    rune.on_remove(world)
    assert world.collision.damage_mods == []
    assert manager.stat("flare_cost", FLARE["cost"]) == RUNES["oss"]["set"]


def test_gandreid_dash_damages_path_once():
    world, player, weapon, manager = rune_world(player_x=10 * TILE)
    rune = manager.take("gandreid")
    c = cfg("gandreid")
    start = Vector2(player.pos)
    on_path = [add_enemy(world, start + Vector2(dx, 0)) for dx in (20, 44)]
    off_path = add_enemy(world, start + Vector2(30, 30))
    behind = add_enemy(world, start + Vector2(-30, 0))
    rec = Events(world.bus, "damage_dealt")
    player.move_input = Vector2(1, 0)
    assert player.dash()
    world.bus.flush()
    for _ in range(round(PLAYER["dash_ms"] / MS / FIXED_DT) + 3):
        player.update(FIXED_DT)
        tick_runes(manager, FIXED_DT * MS)
    world.bus.flush()
    for e in on_path:
        assert e.hp == 24 - c["damage"]
    assert off_path.hp == 24 and behind.hp == 24
    hits = [h for h in rec.of("damage_dealt") if h["target"] in on_path]
    assert len(hits) == len(on_path)                    # einu sinni per Dash
    # Annað Dash til baka: aftur einu sinni hvor
    player.dash_cooldown_ms = 0.0
    player.move_input = Vector2(-1, 0)
    assert player.dash()
    world.bus.flush()
    for _ in range(round(PLAYER["dash_ms"] / MS / FIXED_DT) + 3):
        player.update(FIXED_DT)
        tick_runes(manager, FIXED_DT * MS)
    for e in on_path:
        assert e.hp == 24 - 2 * c["damage"]
    rune.on_remove(world)
    assert owner_listeners(world.bus, rune) == []


def test_gnaegd_barrel_silver_and_chest_oil():
    world, player, weapon, manager = rune_world(oil=30.0)
    world.ctx = SimpleNamespace(seed=5, silver=0)
    rune = manager.take("gnaegd")
    c = cfg("gnaegd")
    lo, hi = c["silver"]
    amounts = set()
    for i in range(60):
        Barrel(player.pos + Vector2(10, 0), bus=world.bus).interact(player)
        world.bus.flush()
        kind, pos, amount = world.pickups[-1]
        assert kind == "silver" and lo <= amount <= hi
        amounts.add(amount)
    assert amounts == set(range(lo, hi + 1))
    player.lantern.oil = 10.0
    Chest(player.pos, bus=world.bus, rng=random.Random(1)).interact(player)
    world.bus.flush()
    assert player.lantern.oil == pytest.approx(10.0 + c["chest_oil"])   # (RunState gefur hitt)
    rune.on_remove(world)
    n = len(world.pickups)
    Barrel(player.pos, bus=world.bus).interact(player)
    world.bus.flush()
    assert len(world.pickups) == n


def test_gnaegd_chest_double_oil_in_runstate():
    game, run = real_run(("gnaegd",))
    try:
        from solhvorf.scenes.base import set_oil
        set_oil(run, 30)
        chest = next(p for p in run.props if isinstance(p, Chest))
        chest.interact(run.player)
        game.events.flush()
        assert run.player.lantern.oil == pytest.approx(30 + CHEST["oil"] + cfg("gnaegd")["chest_oil"])
        assert CHEST["oil"] + cfg("gnaegd")["chest_oil"] == 2 * CHEST["oil"]
    finally:
        game.close()


def test_solbruni_burns_in_lamp_radius_only():
    from solhvorf.entities.enemies.skuggabaldur import Skuggabaldur
    world, player, weapon, manager = rune_world(oil=50.0)
    rune = manager.take("solbruni")
    c = cfg("solbruni")
    r = player.lantern.radius()
    inside = add_enemy(world, player.pos + Vector2(r - 10, 0))
    outside = add_enemy(world, player.pos + Vector2(-(r + 10), 0))
    shadow = Skuggabaldur(world, player.pos + Vector2(0, 20))
    world.enemies.append(shadow)
    rec = Events(world.bus, "damage_dealt", "damage_blocked")
    tick_runes(manager, c["interval_ms"] * 4)
    world.bus.flush()
    assert inside.hp == 24 - 4 * c["damage"]
    assert outside.hp == 24
    assert rec.of("damage_blocked") == []                # Skuggabaldur ekki snertur
    assert all(h["dot"] is True and h["crit"] is False and h["amount"] == c["damage"]
               for h in rec.of("damage_dealt"))
    assert 1000.0 / c["interval_ms"] * c["damage"] == 2   # „2 damage á sekúndu“
    rune.on_remove(world)
    tick_runes(manager, c["interval_ms"] * 4)
    assert inside.hp == 24 - 4 * c["damage"]


def test_jotunmodur_harvest_4_and_20_oil():
    world, player, weapon, manager = rune_world(oil=40.0)
    manager.take("ar")
    rune = manager.take("jotunmodur")
    c = cfg("jotunmodur")
    player.hp = 1
    world.bus.emit("floor_entered", biome="hraun")
    world.bus.flush()
    assert player.hp == 1 + c["heal"] and isinstance(player.hp, int)
    assert player.lantern.oil == pytest.approx(40.0 + c["oil"])
    rune.on_remove(world)
    player.hp = 1
    world.bus.emit("floor_entered", biome="hraun")
    world.bus.flush()
    assert player.hp == 1 + RUNES["ar"]["heal"]
    assert player.lantern.oil == pytest.approx(40.0 + c["oil"])


def test_banaskot_special_crit_half():
    world, player, weapon, manager = rune_world(seed=11)
    assert not any(weapon.crit(special=True) for _ in range(200))
    rune = manager.take("banaskot")
    chance = cfg("banaskot")["chance"]
    n = 4000
    crits = sum(weapon.crit(special=True) for _ in range(n))
    assert abs(crits / n - chance) <= 0.03
    assert not any(weapon.crit() for _ in range(200))           # grunnárás: óbreytt
    manager.take("kaun")
    assert weapon.stat("special_crit_chance", weapon.stat("crit_chance", 0.0)) == \
        pytest.approx(max(RUNES["kaun"]["chance"], chance))
    rune.on_remove(world)
    assert weapon.stat("special_crit_chance", 0.2) == pytest.approx(0.2)


@pytest.mark.parametrize("wid", ["atgeir", "sax", "slongva", "stafur"])
def test_banaskot_crit_in_all_four_specials(wid):
    from solhvorf.combat.weapons import WEAPON_CLASSES
    world, player, weapon, manager = rune_world(oil=100.0)
    weapon = WEAPON_CLASSES[wid](player, world)
    player.equip(weapon)
    manager.take("banaskot")

    class AlwaysLow(random.Random):
        def random(self):
            return 0.1          # < 0,5: crit með Banaskoti

    world.rng = AlwaysLow(1)
    assert weapon.secondary(pressed=True, dt=FIXED_DT)
    assert world.projectiles and all(p.crit for p in world.projectiles)


def test_dagrenning_flare_lights_nearby_braziers_free():
    world, player, weapon, manager = rune_world(oil=60.0)
    rune = manager.take("dagrenning")
    r = cfg("dagrenning")["radius"]
    near = Brazier(player.pos + Vector2(r - 10, 0), world.floor, bus=world.bus)
    far = Brazier(player.pos + Vector2(0, r + 20), world.floor, bus=world.bus)
    world.braziers = [near, far]
    rec = Events(world.bus, "brazier_changed")
    assert player.flare()
    oil = player.lantern.oil
    world.bus.flush()
    assert near.lit and not far.lit
    assert player.lantern.oil == pytest.approx(oil)                 # ókeypis
    assert len(rec.of("brazier_changed")) == 1
    rune.on_remove(world)
    near.snuff()
    player.flare_cooldown_ms = 0.0
    assert player.flare()
    world.bus.flush()
    assert not near.lit


# ══ Alvöru hæð: Dagur, Sólbruni og Hrímhagl (600 rammar) ═══
def _start_room_spot(run, offset):
    from solhvorf.scenes.base import open_tile_center
    room = run.floor.start_room
    return open_tile_center(run, Vector2(room.center_px()) + Vector2(offset), room)


def _frames(game, n=600):
    for _ in range(n):
        game.step_frame(FIXED_DT, [])


def test_dagur_on_real_floor():
    from solhvorf.scenes.base import add_enemy as spawn, open_tile_center, put_player, set_oil
    game, run = real_run(("dagur",))
    try:
        c = cfg("dagur")
        floor = run.floor
        room, brazier = next((r, b) for r in floor.rooms
                             if r.type in ("merchant", "rune", "chest", "start")
                             for b in run.braziers
                             if r.contains_tile(*floor.tile_at(b.pos)) and not b.lit)
        put_player(run, open_tile_center(run, brazier.pos + Vector2(-24, 24), room))
        set_oil(run, 50)
        cand = [spawn(run, "utilegumadur", brazier.pos + d, room=room)
                for d in (Vector2(-16, 16), Vector2(-40, 8), Vector2(-120, 80))]
        near = [e for e in cand if (e.pos - brazier.pos).length() <= c["radius"]]
        far = [e for e in cand if (e.pos - brazier.pos).length() > c["radius"]]
        assert near and far
        oil = run.player.lantern.oil
        brazier.interact(run.player)
        assert brazier.lit and run.player.lantern.oil == pytest.approx(oil - c["set"])
        game.events.flush()
        for e in near:
            assert e.hp == e.max_hp - c["damage"] and e.stunned
        for e in far:
            assert e.hp == e.max_hp and not e.stunned
        _frames(game)
        assert game.stack.top is run and not run.player.dead
    finally:
        game.close()


def test_solbruni_on_real_floor():
    game, run = real_run(("solbruni",))
    try:
        from solhvorf.scenes.base import add_enemy as spawn, put_player, set_oil
        put_player(run, _start_room_spot(run, (0, 0)))
        set_oil(run, 100)
        room = run.floor.start_room
        r = run.player.lantern.radius()
        inside = spawn(run, "utilegumadur", run.player.pos + Vector2(3 * TILE, 0), room=room)
        far_pos = run.player.pos + Vector2(-(r + 2 * TILE), 0)
        outside = spawn(run, "utilegumadur", far_pos, room=room)
        if (outside.pos - run.player.pos).length() <= r:
            outside.pos = Vector2(far_pos)                  # utan herbergis: sefur
        for e in (inside, outside):
            e.stun(1e9)                                     # standa kyrrir
        rec = Events(game.events, "damage_dealt")
        _frames(game)
        game.events.flush()
        ticks = [h for h in rec.of("damage_dealt") if h["target"] is inside and h.get("dot")]
        assert len(ticks) >= 15                             # 600 rammar ≈ 10 s, 2 á sekúndu
        assert inside.hp == inside.max_hp - len(ticks) * cfg("solbruni")["damage"]
        if (outside.pos - run.player.pos).length() > run.player.lantern.radius():
            assert outside.hp == outside.max_hp
    finally:
        game.close()


def test_hrimhagl_on_real_floor():
    game, run = real_run(("hagall", "iss", "hrimhagl"))
    try:
        from solhvorf.scenes.base import add_enemy as spawn, put_player, place
        put_player(run, _start_room_spot(run, (0, 0)))
        room = run.floor.start_room
        p = Vector2(run.player.pos)
        near = [spawn(run, "utilegumadur", p + Vector2(0, -2 * TILE), room=room),
                spawn(run, "utilegumadur", p + Vector2(-2 * TILE, 0), room=room)]
        far = spawn(run, "utilegumadur", p + Vector2(-4 * TILE, 0), room=room)
        radius = run.stat("hail_radius", RUNES["hagall"]["radius"])
        assert radius == pytest.approx(36)
        near = [e for e in near if (e.pos - p).length() <= radius - 2]
        assert near and (far.pos - p).length() > radius + 2
        run.player.move_input = Vector2(1, 0)
        assert run.player.dash()
        game.step_frame(FIXED_DT, [])
        for e in near:
            assert e.hp == e.max_hp - RUNES["hagall"]["damage"] and e.stunned
        assert far.hp == far.max_hp and not far.stunned
        _frames(game)
        assert game.stack.top is run
    finally:
        game.close()


# ══ Viðbótin, kennaraskjalið og senurnar ═════════
def test_addon_ticks_runes_in_runstate():
    game, run = real_run(("jor",))
    try:
        assert run.addons.get("v23_runir") is not None
        rune = next(r for r in run.ctx.rune_manager.runes if r.id == "jor")
        run.player.move_input = Vector2(1, 0)
        assert run.player.dash()
        game.step_frame(FIXED_DT, [])
        assert rune.left_ms > 0
        _frames(game, round(cfg("jor")["ms"] / MS / FIXED_DT) + 10)
        assert rune.left_ms == 0.0
    finally:
        game.close()


def test_all_36_in_one_run_and_exit_clears():
    game, run = real_run()
    try:
        for rid in RUNES:
            run.take_rune(rid)
        assert run.ctx.runes == list(RUNES)
        _frames(game, 120)
        run.exit()
        owners = {o for items in game.events._listeners.values() for _, o in items}
        assert not any(r in owners for r in run.ctx.rune_manager.runes)
        assert all(getattr(r, "removed", True) for r in run.ctx.rune_manager.runes
                   if isinstance(r, V._V23Rune))
        assert run.player.lantern.min_radius_frac == 0.0
        assert run.collision.damage_mods == []
    finally:
        game.close()


def test_teacher_doc_rune_table_names_bandrunes():
    import sys
    from pathlib import Path
    root = Path(__file__).resolve().parents[1]
    if str(root / "tools") not in sys.path:
        sys.path.insert(0, str(root / "tools"))
    from teacher_doc import facts
    rows = facts.table("runes", icons=0)["rows"]
    assert len(rows) == len(RUNES)
    rarity = {r[0].split("**")[1]: r[1] for r in rows}
    assert rarity["Sólbruni"] == strings.BANDRUNE["rarity"]
    assert rarity["Dagur"] == strings.RARITY_NAMES["mighty"]


def test_rune_choice_card_texts_and_rarity_name():
    from solhvorf.states.rune_choice import rarity_name
    assert rarity_name("band") == "Bandrún"
    for r in ("common", "rare", "mighty"):
        assert rarity_name(r) == strings.RARITY_NAMES[r]


def test_scenes_render():
    import os
    from solhvorf import scenes
    found = scenes.discover()
    names = ("rune_choice_bandrun", "rune_choice_four", "runes_26_sheet")
    assert set(names) <= set(found)
    out = os.path.join(os.environ["SOLHVORF_HOME"], "v23_scenes")
    for name in names:
        paths = scenes.render(name, out)
        img = pygame.image.load(paths[0])
        assert img.get_size() == WINDOW
    sheet = pygame.image.load(os.path.join(out, "runes_26_sheet.png"))
    colors = {tuple(sheet.get_at((x, y)))[:3] for y in range(0, WINDOW[1], 2)
              for x in range(0, WINDOW[0], 2)}
    for rarity in ("common", "rare", "mighty", "band"):
        assert tuple(pygame.Color(RARITY_COLORS[rarity]))[:3] in colors, rarity
