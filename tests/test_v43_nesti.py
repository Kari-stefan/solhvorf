"""test_v43_nesti.py (v3 · V43): Nesti Ömmu og litir á ull (rokkurinn, litbrigði Sunnu)."""

import time

import pygame
import pytest
from pygame.math import Vector2

from solhvorf import config, strings
from solhvorf.config import FIXED_DT, PALETTE, PLAYER, RUNES
from solhvorf.content.packs import v43_nesti as pack
from solhvorf.hub_features import SLOTS
from solhvorf.hub_features import nesti as hn
from solhvorf.hub_features import rokkur as hr
from solhvorf.render import looks
from solhvorf.sprites import EXTRA_SPRITES, SPRITES

SEED = 4242
NESTI_IDS = pack.NESTI_ORDER


# ── Hjálparföll ───────────────────────────────────
@pytest.fixture(autouse=True)
def _reset_looks():
    looks.release()
    yield
    looks.release()


def _game(gating=False):
    from solhvorf.game import Game
    game = Game(headless=True, save_path=None, audio=False)
    if gating:
        from solhvorf.meta.unlocks import install
        install(game, gating=True)
    return game


def _steps(game, n):
    for _ in range(n):
        game.step_frame(FIXED_DT, [])


def _tap(game, name):
    ev = dict(key=pygame.key.key_code(name), mod=0, unicode="", scancode=0)
    game.step_frame(FIXED_DT, [pygame.event.Event(pygame.KEYDOWN, **ev)])
    game.step_frame(FIXED_DT, [pygame.event.Event(pygame.KEYUP, **ev)])


def _history(game, n=3):
    game.save_data["run_history"][:] = [
        {"weapon": "atgeir", "result": "death", "seed": 100 + i, "biome_reached": 1}
        for i in range(n)]
    stats = game.save_data["stats"]
    stats["runs_started"] = max(int(stats.get("runs_started") or 0), n)


def _hub(game):
    from solhvorf.states.hub import HubState
    game.stack.switch(HubState(game))
    return game.stack.top


def _feature(hub, cls):
    return next(f for f in hub.features if isinstance(f, cls))


def _open(game, hub, slot):
    hub.player.pos = Vector2(SLOTS[slot]["pos"]) + Vector2(0, 8)
    hub.player.prev_pos = Vector2(hub.player.pos)
    _steps(game, 2)
    _tap(game, "e")


def _runs_with(game, item, start=3):
    """Fjöldi runa (≥ start) þar sem `item` er í tilboðinu."""
    stats = game.save_data["stats"]
    gate = hn.gate_of(game)
    for n in range(start, start + 400):
        stats["runs_started"] = n
        if item in hn.offer(game.save_data, gate):
            return n
    raise AssertionError(item)


def _classes():
    from solhvorf.addons.nesti import NestiAddon
    from solhvorf.addons.staves import StavesAddon
    return [StavesAddon, NestiAddon]


def _run(game, nesti=None, rune=None, classes=None):
    from solhvorf.states.run import RunState
    meta = game.save_data["meta"]
    meta["nesti"] = nesti
    meta["nesti_rune"] = rune
    game.stack.switch(RunState(game), seed=SEED, biome_index=1, weapon="atgeir",
                      addon_classes=_classes() if classes is None else classes)
    run = game.stack.top
    run.player.lantern.drain_mult = 0.0
    game.events.flush()
    return run


def _addon(run):
    return run.addons.get("nesti")


def _enemy(run):
    from solhvorf.config import ENEMIES
    room = next(r for r in run.floor.rooms if r.type == "combat")
    enemy = run.spawn_enemy("draugur", Vector2(room.center_px()))
    run._flush_spawn_queue()
    assert "draugur" in ENEMIES
    return enemy


# ── Gögn ──────────────────────────────────────────
def test_pack_data_and_texts():
    assert config.NESTI["order"] == NESTI_IDS
    assert {n: config.NESTI["items"][n]["price"] for n in NESTI_IDS} == {
        "lysisflaska": 30, "kleinur": 40, "vasapeningar": 50, "runakefli": 70,
        "raudskinnublad": 90}
    assert (config.NESTI["oil_below"], config.NESTI["oil_gain"],
            config.NESTI["start_silver"]) == (20, 40, 30)
    T = strings.NESTI_TEXT
    assert T["names"] == {"lysisflaska": "Lýsisflaska", "kleinur": "Kleinur",
                          "vasapeningar": "Vasapeningar", "runakefli": "Rúnakefli",
                          "raudskinnublad": "Rauðskinnublað"}
    assert T["effects"]["kleinur"] == "fyrsta höggið í runinu meiðir ekki"
    assert T["packed"].format(nafn="Kleinur") == "Í malnum: Kleinur"
    assert strings.PROMPTS["nesti"] == "[E] Nesti Ömmu"
    assert strings.PROMPTS["rokkur"] == "[E] Rokkurinn"
    L = config.LOOKS["looks"]
    assert config.LOOKS["order"] == ("raud", "morautt", "gratt", "graent", "fjolublatt",
                                     "gullid", "hvitt", "saudsvart")
    assert sum(L[i]["price"] or 0 for i in L) == 2000
    for lid in L:
        for ch in L[lid]["hat"] + L[lid]["sweater"]:
            assert ch in PALETTE, (lid, ch)          # enginn nýr stafur
    assert strings.LOOKS_TEXT["opens"].format(afrek="X") == "Opnast með: X"
    # Opnanir (V21) og vistun
    from solhvorf.meta import unlocks as U
    assert U.aid_of("system", "nesti") == "flikur8"
    assert U.aid_of("look", "hvitt") == "threttandinn"
    assert U.aid_of("look", "saudsvart") == "codex_full"
    from solhvorf.meta.save import default_save
    meta = default_save()["meta"]
    assert meta["nesti"] is None and meta["nesti_rune"] is None
    assert meta["looks"] == {"owned": ["raud"], "selected": "raud"}
    assert pack.clamp_nesti("kleinur") == "kleinur" and pack.clamp_nesti("x") is None
    assert pack.clamp_rune("fe") == "fe" and pack.clamp_rune("madur") is None
    assert pack.clamp_looks({"owned": ["gratt", "zz", 3], "selected": "graent"}) == {
        "owned": ["raud", "gratt"], "selected": "raud"}


def test_pack_imports_no_pygame_nor_meta():
    import ast
    import inspect
    tree = ast.parse(inspect.getsource(pack))
    mods = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            mods.update(a.name for a in node.names)
        elif isinstance(node, ast.ImportFrom):
            mods.add("." * node.level + (node.module or ""))
    assert not any("pygame" in m or "meta" in m for m in mods), mods


# ── Baðstofan ─────────────────────────────────────
def test_hub_unchanged_on_empty_save_and_in_smoke():
    game = _game()
    hub = _hub(game)
    names = [type(f).__name__ for f in hub.active_features()]
    assert "Nesti" not in names and "Rokkur" not in names
    game.close()
    game = _game()
    _history(game, 2)
    hub = _hub(game)
    names = [type(f).__name__ for f in hub.active_features()]
    assert "Nesti" not in names and "Rokkur" in names      # 2 lokin run: rokkurinn
    game.close()
    game = _game()
    _history(game, 3)
    game.smoke = True                                       # smoke: hvorugt
    hub = _hub(game)
    names = [type(f).__name__ for f in hub.active_features()]
    assert "Nesti" not in names and "Rokkur" not in names
    game.close()


def test_offer_depends_only_on_runs():
    game = _game()
    _history(game, 3)
    save = game.save_data
    hub = _hub(game)
    feat = _feature(hub, hn.Nesti)
    first = feat.offer()
    assert len(first) == 2 and len(set(first)) == 2
    _open(game, hub, "nesti")
    assert hub.panel == "nesti"
    _tap(game, "escape")
    hub = _hub(game)                                       # út og inn: sama tilboð
    assert _feature(hub, hn.Nesti).offer() == first
    seen = set()
    for n in range(3, 40):
        save["stats"]["runs_started"] = n
        a = hn.offer(save, hn.gate_of(game))
        assert a == hn.offer(save, hn.gate_of(game))
        seen.add(tuple(a))
    assert len(seen) > 5                                    # næsta run annað tilboð
    game.close()


def test_one_nesti_per_run_and_consumed_once():
    game = _game()
    _history(game, 3)
    nid = hn.offer(game.save_data, hn.gate_of(game))[0]
    game.meta.silver = 500
    hub = _hub(game)
    _open(game, hub, "nesti")
    feat = _feature(hub, hn.Nesti)
    feat.focus = 0
    _tap(game, "return")
    meta = game.save_data["meta"]
    assert meta["nesti"] == nid
    assert meta["silver"] == 500 - hn.price(nid)
    other = hn.offer(game.save_data, hn.gate_of(game))[1]
    assert not hn.buy(game, other)                          # mest eitt per run
    assert meta["silver"] == 500 - hn.price(nid)
    # Böggullinn: room_key breytist
    assert feat.room_key() == ("nesti", True)
    # Notað í byrjun runs; tómt eftir það, líka eftir dauða
    run = _run(game, nesti=nid, rune=meta.get("nesti_rune"))
    assert _addon(run).kind == nid
    assert meta["nesti"] is None and meta["nesti_rune"] is None
    run.player.die()
    game.events.flush()
    run2 = _run(game, nesti=None)
    assert _addon(run2).kind is None
    game.close()


def test_buy_needs_silver_and_dim_price():
    game = _game()
    _history(game, 3)
    nid = hn.offer(game.save_data, hn.gate_of(game))[0]
    game.meta.silver = hn.price(nid) - 1
    assert not hn.buy(game, nid)
    assert game.save_data["meta"]["nesti"] is None
    assert game.meta.silver == hn.price(nid) - 1
    game.close()


def test_no_effect_without_nesti():
    from solhvorf.addons.staves import StavesAddon
    a_game, b_game = _game(), _game()
    a = _run(a_game, classes=[StavesAddon])
    b = _run(b_game)
    assert _addon(b).kind is None
    for _ in range(90):
        a_game.step_frame(FIXED_DT, [])
        b_game.step_frame(FIXED_DT, [])
    assert a.rng.getstate() == b.rng.getstate()
    assert (a.player.hp, a.player.lantern.oil, a.ctx.silver) == (
        b.player.hp, b.player.lantern.oil, b.ctx.silver)
    assert len(a.props) == len(b.props)
    assert [r.id for r in a.ctx.rune_manager.runes] == [
        r.id for r in b.ctx.rune_manager.runes]
    a_game.close()
    b_game.close()


# ── Áhrifin á alvöru hæð ──────────────────────────
def test_flask_at_20():
    game = _game()
    run = _run(game, nesti="lysisflaska")
    lantern = run.player.lantern
    lantern.spend(lantern.oil - 25)
    game.events.flush()
    assert lantern.oil == pytest.approx(25)
    lantern.spend(6)
    game.events.flush()
    assert lantern.oil == pytest.approx(19 + 40)
    lantern.spend(lantern.oil - 5)
    game.events.flush()
    assert lantern.oil == pytest.approx(5)                 # aðeins einu sinni
    game.close()


def test_flask_with_max_oil_120():
    game = _game()
    run = _run(game, nesti="lysisflaska")
    lantern = run.player.lantern
    lantern.max_oil = 120
    lantern.spend(lantern.oil - 19.5)
    game.events.flush()
    assert lantern.oil == pytest.approx(59.5)
    game.close()


def test_kleinur_first_hit_only():
    game = _game()
    run = _run(game, nesti="kleinur")
    p = run.player
    full = p.hp
    p.pay_hp(2)                                             # fórn: ekki högg
    game.events.flush()
    assert p.hp == full - 2 and _addon(run).kleinur_ready
    enemy = _enemy(run)
    p.iframes_ms = 0
    assert p.take_damage(1, enemy)
    game.events.flush()
    assert p.hp == full - 2                                 # endurgoldið
    assert not _addon(run).kleinur_ready
    p.iframes_ms = 0
    assert p.take_damage(1, enemy)
    game.events.flush()
    assert p.hp == full - 3                                 # aðeins fyrsta höggið
    game.close()


def test_kleinur_lethal_first_hit():
    game = _game()
    run = _run(game, nesti="kleinur")
    p = run.player
    p.pay_hp(p.hp)                                          # 1 líf eftir (fall Nykursins)
    game.events.flush()
    assert p.hp == 1
    enemy = _enemy(run)
    p.iframes_ms = 0
    p.take_damage(2, enemy)
    game.events.flush()
    assert not p.dead and p.hp == 1
    assert p.iframes_ms > 0 and _addon(run).kleinur_used
    p.iframes_ms = 0
    p.take_damage(2, enemy)
    game.events.flush()
    assert p.dead
    game.close()


def test_kleinur_guard_unwrapped_on_exit():
    game = _game()
    run = _run(game, nesti="kleinur")
    p = run.player
    inner = _addon(run)._inner_guard
    assert p.guard_hook is _addon(run)._guard_fn
    game.stack.switch(_dummy_state(game))
    assert p.guard_hook is inner
    game.close()


def _dummy_state(game):
    from solhvorf.states.base import GameState
    return GameState(game)


def test_vasapeningar_30():
    game = _game()
    base = _run(game, nesti=None).ctx.silver
    game.close()
    game = _game()
    seen = []
    game.events.subscribe("silver_changed", lambda silver=0, **_: seen.append(silver))
    run = _run(game, nesti="vasapeningar")
    assert run.ctx.silver == base + 30
    assert seen and seen[-1] == base + 30
    game.close()


def test_runakefli_shown_rune_taken():
    game = _game(gating=True)
    _history(game, 3)
    meta = game.save_data["meta"]
    meta["unlocks"].append("system:nesti")
    game.meta.silver = 999
    _runs_with(game, "runakefli")
    gate = hn.gate_of(game)
    rune = hn.rune_for(game.save_data, gate)
    assert RUNES[rune]["rarity"] == "common"
    assert rune in hn.common_runes(gate)
    assert not set(hn.common_runes(gate)) & {"jor", "vend", "ing"}   # læstar algengar rúnir
    assert hn.buy(game, "runakefli")
    assert meta["nesti_rune"] == rune
    assert strings.RUNES[rune]["name"] in hn.packed_label(game.save_data)   # sést við kaupin
    run = _run(game, nesti="runakefli", rune=rune)
    assert run.ctx.rune_manager.has(rune)
    game.close()


def test_runakefli_never_band():
    game = _game()
    for n in range(0, 300):
        game.save_data["stats"]["runs_started"] = n
        rune = hn.rune_for(game.save_data, hn.gate_of(game))
        assert RUNES[rune]["rarity"] == "common"
    game.close()


def test_raudskinnublad_page_in_start_room():
    from solhvorf.addons.staves import StavePage
    game = _game()
    run = _run(game, nesti="raudskinnublad")
    pages = [p for p in run.props if isinstance(p, StavePage) and p.alive]
    assert len(pages) == 1
    start = next(r for r in run.floor.rooms if r.type == "start")
    assert start.contains_tile(*run.floor.tile_at(pages[0].pos))
    offer = run.addons.get("staves").page_offer(pages[0])
    assert len(offer) == 2
    game.close()


def test_raudskinnublad_needs_two_staves():
    from solhvorf.meta.unlocks import UnlockGate
    from solhvorf.world import staves as st

    class _Few(UnlockGate):
        def __init__(self, allowed):
            super().__init__(None)
            self._ok = allowed

        def allowed(self, kind, ids):
            return [i for i in ids if kind != "stave" or i in self._ok]

    assert "raudskinnublad" in hn.menu(_Few(st.STAVE_IDS[:2]))
    assert "raudskinnublad" not in hn.menu(_Few(st.STAVE_IDS[:1]))


def test_locked_until_flikur8():
    game = _game(gating=True)
    _history(game, 5)
    hub = _hub(game)
    assert not _feature(hub, hn.Nesti).active()
    game.save_data["meta"]["unlocks"].append("system:nesti")
    assert _feature(hub, hn.Nesti).active()
    game.close()
    # Hlið af: eftir 3 lokin run
    game = _game()
    _history(game, 2)
    hub = _hub(game)
    assert not _feature(hub, hn.Nesti).active()
    _history(game, 3)
    assert _feature(hub, hn.Nesti).active()
    game.close()


def test_bogull_baked_only_when_packed():
    game = _game()
    _history(game, 3)
    hub = _hub(game)
    hub.draw(game.screen, 1.0)
    x, y = SLOTS["bogull"]["topleft"]
    img = hub.room._image
    before = [tuple(img.get_at(hub.room.xy(x + dx, y + dy))) for dx in range(5)
              for dy in range(5)]
    game.save_data["meta"]["nesti"] = "kleinur"
    hub.room.refresh()
    after = [tuple(img.get_at(hub.room.xy(x + dx, y + dy))) for dx in range(5)
             for dy in range(5)]
    assert before != after
    game.close()


def test_panels_draw_inside_and_fast():
    game = _game()
    _history(game, 3)
    game.save_data["achievements"]["threttandinn"]["unlocked"] = True
    game.meta.silver = 60
    hub = _hub(game)
    for slot, cls in (("nesti", hn.Nesti), ("rokkur", hr.Rokkur)):
        _open(game, hub, slot)
        feat = _feature(hub, cls)
        assert hub.panel == slot
        hub.draw(game.screen, 1.0)
        rows = ([feat.row_rect(i) for i in range(len(feat.offer()))] if slot == "nesti"
                else [feat.row_rect(i) for i in range(8)])
        outer = pygame.Rect(0, 0, 1280, 720)
        for r in feat.text_rects:
            assert outer.contains(r), (slot, r)
        list_rect = pygame.Rect(hn.LA["list"]["rect"])
        for r in rows:
            assert list_rect.contains(r), (slot, r)
        row_texts = [t for t in feat.text_rects if list_rect.colliderect(t)]
        for t in row_texts:
            assert any(r.contains(t) for r in rows), (slot, t)
        best = 1e9
        for _ in range(5):
            t0 = time.perf_counter()
            feat.draw_panel(game.screen)
            best = min(best, time.perf_counter() - t0)
        assert best < 0.003, (slot, best)
        _tap(game, "escape")
        assert hub.panel is None
    game.close()


# ── Litirnir ──────────────────────────────────────
def _frames():
    names = sorted(looks.frame_names())
    assert "sunna" in names and len(names) == 35
    assert not any(n.startswith("hw_") for n in names)
    return names


def _grid(name):
    return (SPRITES.get(name) or EXTRA_SPRITES[name])["grid"]


def test_look_changes_only_mapped_letters():
    from solhvorf.render.assets import AssetFactory
    assets = AssetFactory()
    names = _frames()
    for lid in config.LOOKS["order"]:
        m = looks.mapping(lid)
        if lid == "raud":
            assert m == {} and looks.variant("sunna", lid) is None
            continue
        assert set(m) <= {"r", "R", "b", "B"}
        for name in names:
            grid = _grid(name)
            new = looks.remap_grid(grid, lid)
            for row, nrow in zip(grid, new):
                for ch, nch in zip(row, nrow):
                    if ch in m:
                        assert nch == m[ch]
                    else:
                        assert nch == ch            # allir aðrir stafir (líka w) eins
            has_wool = any(ch in "rb" for row in grid for ch in row)
            base = assets.sprite(name)
            img = looks.variant(name, lid)
            assert img.get_size() == base.get_size()
            diff = 0
            for y in range(base.get_height()):
                for x in range(base.get_width()):
                    a, b = base.get_at((x, y)), img.get_at((x, y))
                    if a != b:
                        diff += 1
                        gx, gy = x - 1, y - 1
                        assert 0 <= gy < len(grid) and grid[gy][gx] in m, (lid, name, x, y)
            if has_wool:
                assert diff > 0, (lid, name)


def test_sprite_hook_gives_variant_for_sunna_only(monkeypatch):
    """Bútur render/assets.py (samsetningin setur hann inn): settur inn með monkeypatch."""
    from solhvorf.render.assets import AssetFactory
    orig = AssetFactory.sprite

    def patched(self, name, flip=False, white=False, eyes=False, elite=False, outline=True):
        img = looks.sprite_hook(self, name, flip, white, eyes, elite, outline)
        if img is not None:
            return img
        return orig(self, name, flip, white, eyes, elite, outline)

    monkeypatch.setattr(AssetFactory, "sprite", patched)
    assets = AssetFactory()
    base = assets.sprite("sunna_d_idle_0")
    other = AssetFactory()
    looks.select(assets, "gratt")
    img = assets.sprite("sunna_d_idle_0")
    assert other.sprite("sunna_d_idle_0") is not img          # aðeins leikurinn sem valdi
    assert img is not base and img.get_size() == base.get_size()
    assert assets.sprite("sunna_d_idle_0", white=True) is orig(assets, "sunna_d_idle_0",
                                                             white=True)
    assert assets.sprite("draugur") is orig(assets, "draugur")
    looks.select(assets, "raud")
    assert assets.sprite("sunna_d_idle_0") is base
    assert assets not in looks.SELECTED


def test_buy_select_and_reward_looks_locked():
    game = _game()
    _history(game, 1)
    st = game.save_data["meta"]["looks"]
    game.meta.silver = 250
    assert hr.status(game, "morautt") == "buy"
    assert hr.status(game, "gratt") == "poor"
    assert hr.status(game, "hvitt") == "locked"
    assert hr.status(game, "saudsvart") == "locked"
    assert not hr.choose(game, "gratt")
    assert not hr.choose(game, "hvitt")
    assert hr.choose(game, "morautt")
    assert game.meta.silver == 50
    assert st == {"owned": ["raud", "morautt"], "selected": "morautt"}
    assert looks.selected(game.assets) == "morautt"
    assert hr.choose(game, "raud") and looks.selected(game.assets) == "raud"
    assert game.meta.silver == 50                           # val kostar ekkert
    game.save_data["achievements"]["threttandinn"]["unlocked"] = True
    assert hr.status(game, "hvitt") == "select"
    assert hr.choose(game, "hvitt") and "hvitt" in st["owned"]
    assert hr.status(game, "saudsvart") == "locked"
    game.close()
    # Hlið á: launaliturinn líka háður gáttinni
    game = _game(gating=True)
    _history(game, 1)
    game.save_data["achievements"]["codex_full"]["unlocked"] = True
    assert hr.status(game, "saudsvart") == "locked"
    game.save_data["meta"]["unlocks"].append("look:saudsvart")
    assert hr.status(game, "saudsvart") == "select"
    game.close()


def test_rokkur_panel_buys_with_enter():
    game = _game()
    _history(game, 1)
    game.meta.silver = 400
    hub = _hub(game)
    _open(game, hub, "rokkur")
    assert hub.panel == "rokkur"
    feat = _feature(hub, hr.Rokkur)
    assert feat.focus == 0
    _tap(game, "s")
    _tap(game, "return")
    assert game.save_data["meta"]["looks"]["selected"] == "morautt"
    assert game.meta.silver == 200
    game.close()


def test_look_cache_no_new_surfaces():
    from solhvorf.render.assets import AssetFactory
    assets = AssetFactory()
    names = _frames()
    looks.select(assets, "graent")
    first = {(n, f, o): looks.variant(n, "graent", flip=f, outline=o)
             for n in names for f in (False, True) for o in (False, True)}
    assert looks.cache_size() == len(first) <= config.LOOKS["cache_max"]
    for key, img in first.items():
        n, f, o = key
        assert looks.variant(n, "graent", flip=f, outline=o) is img
    assert looks.cache_size() == len(first)
    per = {img.get_width() * img.get_height() * img.get_bytesize() for img in first.values()}
    assert looks.cache_bytes() <= 140 * max(per)
    looks.select(assets, "gratt")
    looks.variant("sunna", "gratt")                         # aðeins einn litur í cache
    assert looks.cache_size() == 1
    assert looks.sprite_hook(assets, "sunna") is looks.variant("sunna", "gratt")
    assert looks.sprite_hook(assets, "hw_atgeir_0") is None
    assert looks.sprite_hook(AssetFactory(), "sunna") is None
    looks.select(assets, "raud")
    assert assets not in looks.SELECTED
