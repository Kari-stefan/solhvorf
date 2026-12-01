"""test_v38_sagnakver.py (v3 · V38): Sagnakverið: færslur, þrep, baðstofan og skjárinn."""

import copy
import time
from types import SimpleNamespace

import pygame
import pytest
from pygame.math import Vector2

from solhvorf import content, strings
from solhvorf.config import FIXED_DT, RUNES, WINDOW
from solhvorf.content.packs import v38_sagnakver as pack
from solhvorf.hub_features import SLOTS
from solhvorf.meta import codex
from solhvorf.meta.save import default_save
from solhvorf.ui import layout

L = layout.CODEX
EVENTS = ("stave_taken", "event_met", "mood_started")


# ── Hjálparföll ───────────────────────────────────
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


def _save():
    return default_save()


def _entry(key):
    return next(e for e in codex.catalog() if e.key == key)


def _tier(save, key):
    return codex.tier(save, key)


def _emit(game, event, **data):
    game.events.emit(event, **data)
    game.events.flush()


def _open_codex(game):
    """Baðstofan (hlið á) og kverið opnað með E við kverið á gólfinu."""
    from solhvorf.states.codex import CodexState
    game.open_hub()
    hub = game.stack.top
    hub.player.pos = Vector2(SLOTS["sagnakver"]["pos"]) + Vector2(0, 8)
    hub.player.prev_pos = Vector2(hub.player.pos)
    _steps(game, 2)
    _tap(game, "e")
    state = game.stack.top
    assert isinstance(state, CodexState)
    return hub, state


def _select(state, key):
    i = next(k for k, e in enumerate(state.entries) if e.key == key)
    state.select(i, sound=False)
    return i


# ── Færslurnar ────────────────────────────────────
def test_every_entry_has_name_image_and_three_texts():
    """Allar færslur catalog(), líka afleiddar: nafn, mynd og þrír textar (Séð, Þekkt,
    Sagan). Færsla án texta fellur hér með nafni sínu."""
    from solhvorf.sprites import EXTRA_SPRITES, SPRITES
    from solhvorf.ui.glyphs import glyph_image  # noqa: F401  (rúnatáknin eru til)
    entries = codex.catalog()
    assert len(entries) == len({e.key for e in entries})
    missing = {}
    for e in entries:
        texts = codex.all_rule_texts(e)
        bad = [f for f in codex.FIELDS if not (isinstance(texts[f], str) and texts[f].strip())]
        if not (isinstance(e.name, str) and e.name.strip()):
            bad.append("name")
        kind, data = e.image
        if kind == "sprite":
            if data not in SPRITES and data not in EXTRA_SPRITES:
                bad.append("image")
        elif kind == "rune":
            if data not in RUNES:
                bad.append("image")
        elif kind == "stave":
            if data not in strings.STAVE_TEXT:
                bad.append("image")
        else:
            bad.append("image")
        if bad:
            missing[e.key] = bad
    assert missing == {}
    # Engin tilvísun stendur eftir óleyst
    for e in entries:
        for text in codex.all_rule_texts(e).values():
            assert not text.startswith("="), (e.key, text)


def test_categories_follow_table_and_order():
    entries = codex.catalog()
    cats = [e.cat for e in entries]
    # Flokkarnir í röð CATEGORIES, hver í einni samfelldri röð
    seen = []
    for c in cats:
        if not seen or seen[-1] != c:
            seen.append(c)
    assert seen == [c for c in pack.CATEGORIES if c in cats]
    assert len(seen) == len(set(seen))
    keys = [e.key for e in entries]
    assert keys[:16] == [f"enemy:{i}" for i in pack.FIXED_ENEMIES]
    for key in ("boss:natttroll", "boss:jolakottur", "boss:gryla", "mood:galdravedur",
                "person:sunna", "person:amma", "person:huldukona", "place:hraunhellar",
                "place:ishellar", "place:gryluhellir", "event:alfasteinn",
                "encounter:oskasteinn", "elite:mori", "elite:vatnanykur", "elite:leppaludi"):
        assert key in keys, key
    assert [e.ident for e in entries if e.cat == "stafir"] == list(
        content.REGISTRY.targets.config.STAVES["order"])
    assert [e.ident for e in entries if e.cat == "vopn"] == list(
        content.REGISTRY.targets.config.WEAPONS)


def test_derived_entries_rules():
    """Engin bandrún fær færslu; vera sem er líka Elite (threat 0, í ELITE_VARIANTS) er
    AÐEINS undir Elite; afleiddar færslur (Elite, Bossar, atburðir, afbrigði, Krossgötur,
    jólasveinar) koma úr efnisskránni."""
    config = content.REGISTRY.targets.config
    keys = {e.key: e.cat for e in codex.catalog()}
    for rid, rc in RUNES.items():
        if rc.get("rarity") == "band":
            assert f"rune:{rid}" not in keys, rid
        else:
            assert keys.get(f"rune:{rid}") == "runir", rid
    for vid in config.ELITE_VARIANTS:
        assert keys.get(f"elite:{vid}") == "elite", vid
        if config.ENEMIES.get(vid, {}).get("threat") == 0:
            assert f"enemy:{vid}" not in keys, vid
    assert "enemy:tilberamodir" not in keys and keys["elite:tilberamodir"] == "elite"
    for kind, ident, *_ in content.REGISTRY.entries:
        if kind in ("event", "encounter"):
            assert keys.get(f"{kind}:{ident}") == "atburdir", ident
        if kind == "variant":
            assert keys.get(f"variant:{ident}") == "folk", ident
        if kind == "boss":
            assert keys.get(f"boss:{ident}") == "bossar", ident
    if getattr(config, "CROSSROADS", None) is not None:
        assert keys.get("place:krossgotur") == "folk"
    # Jólasveinar: aðeins þeir sem eiga hvorki færslu sem vera né Elite
    for n, lvl in config.SKAMMDEGI["levels"].items():
        sid = lvl["sveinn"]
        own = f"enemy:{sid}" in keys or f"elite:{sid}" in keys
        assert (f"sveinn:{n}" in keys) is (not own), (n, sid)
    assert [k for k, c in keys.items() if c == "sveinar"] == [
        "sveinn:1", "sveinn:4", "sveinn:5", "sveinn:6"]


def test_registry_content_gets_entry():
    """Gervipakki skráir veru í eigin efnisskrá: færslan birtist í Verum með nafni sínu."""
    targets = SimpleNamespace(
        config=SimpleNamespace(ENEMIES={}, WAVES={"pools": {1: {}}}),
        strings=SimpleNamespace(ENEMY_NAMES={}, CODEX={}),
        sprites=SimpleNamespace(SPRITES={}, EXTRA_SPRITES={}),
        enemies=SimpleNamespace(ENEMY_CLASSES={}),
        anim=SimpleNamespace(STYLES={}))
    reg = content.Registry(targets)

    class Gervivera:
        pass

    reg.enemy("gervivera", Gervivera, {"hp": 3, "threat": 1}, "Gervivera",
              card=("Gervivera", "Hún er ekki til."))
    entries = codex.catalog(reg)
    hit = [e for e in entries if e.key == "enemy:gervivera"]
    assert len(hit) == 1
    e = hit[0]
    assert e.cat == "verur" and e.name == "Gervivera"
    verur = [x.key for x in entries if x.cat == "verur"]
    assert verur[-1] == "enemy:gervivera"
    # Spjaldið er =spjald-textinn ef pakkinn skráir hann svo
    targets.strings.CODEX["enemy:gervivera"] = {"lore": "a", "rule": "=spjald", "story": "b"}
    assert codex.resolve(e, "rule", reg) == "Hún er ekki til."


# ── Þrepin ────────────────────────────────────────
def _counts(save):
    return pack.codex_of(save, create=True)[pack.COUNTS]


@pytest.mark.parametrize("key,setter,known,story", [
    ("enemy:draugur", lambda s, n: s["stats"]["kills_by_enemy"].__setitem__("draugur", n), 1, 10),
    ("enemy:skuggabaldur", lambda s, n: _counts(s).__setitem__("enemy:skuggabaldur", n), 1, 5),
    ("elite:mori", lambda s, n: _counts(s).__setitem__("elite:mori", n), 1, 3),
    ("boss:natttroll", lambda s, n: s["stats"]["bosses_defeated"].__setitem__("natttroll", n),
     1, 3),
    ("event:krummi", lambda s, n: _counts(s).__setitem__("event:krummi", n), 1, 3),
    ("mood:hrun", lambda s, n: _counts(s).__setitem__("mood:hrun", n), 1, 3),
    ("rune:fe", lambda s, n: _counts(s).__setitem__("rune:fe", n), 1, 3),
    ("stave:ginfaxi", lambda s, n: _counts(s).__setitem__("stave:ginfaxi", n), 1, 3),
    ("person:huldukona", lambda s, n: _counts(s).__setitem__("person:huldukona", n), 1, 5),
    ("variant:blotsteinn", lambda s, n: _counts(s).__setitem__("variant:blotsteinn", n), 1, 3),
    ("place:krossgotur", lambda s, n: _counts(s).__setitem__("place:krossgotur", n), 1, 3),
])
def test_tiers_follow_counters(key, setter, known, story):
    """Eitt dæmi per flokk: 0 → Séð → Þekkt → Sagan við rétta tölu."""
    save = _save()
    assert _tier(save, key) == 0
    assert codex.progress(save, _entry(key))[1] is None
    pack.codex_of(save, create=True)[pack.SEEN].append(key)
    assert _tier(save, key) == 1
    label = pack.thresholds(key)[0]
    assert codex.progress(save, _entry(key))[1] == (label, 0, known)
    setter(save, known)
    assert _tier(save, key) == 2
    setter(save, story - 1)
    assert _tier(save, key) == 2
    assert codex.progress(save, _entry(key))[1] == (label, story - 1, story)
    setter(save, story)
    assert _tier(save, key) == 3
    assert codex.counter_text(codex.progress(save, _entry(key))[1]) == (
        strings.CODEX_UI["counters"][label].format(n=story, m=story))


def test_tiers_of_people_places_weapons_and_sveinar():
    save = _save()
    # Sunna og Amma eru séðar frá byrjun
    assert _tier(save, "person:sunna") == 1 and _tier(save, "person:amma") == 1
    save["stats"]["runs_started"] = 1
    assert _tier(save, "person:sunna") == 2
    save["stats"]["runs_started"] = 10
    assert _tier(save, "person:sunna") == 3
    save["meta"]["garments"]["hufa"] = 1
    assert _tier(save, "person:amma") == 2
    for g in save["meta"]["garments"]:
        save["meta"]["garments"][g] = 2
    assert _tier(save, "person:amma") == 3
    # Vopn: séð þegar opið, Þekkt 1 run, Sagan 3 run
    assert _tier(save, "weapon:atgeir") == 1 and _tier(save, "weapon:sax") == 0
    save["stats"]["runs_by_weapon"]["atgeir"] = 3
    assert _tier(save, "weapon:atgeir") == 3
    # Hæð: séð þegar komið er á hana, Þekkt/Sagan eftir sigrum á Boss hennar
    assert _tier(save, "place:ishellar") == 0
    save["stats"]["highest_biome"] = 2
    assert _tier(save, "place:ishellar") == 1
    save["stats"]["bosses_defeated"]["ormur"] = 1        # varaBossinn telur líka
    assert _tier(save, "place:ishellar") == 2
    save["stats"]["bosses_defeated"]["jolakottur"] = 2
    assert _tier(save, "place:ishellar") == 3
    # Jólasveinn: stigið opið → Séð; run á stiginu → Þekkt; stigið sigrað → Sagan
    assert _tier(save, "sveinn:4") == 0
    save["meta"]["skammdegi"] = {"open": 4, "selected": 4, "best": {}}
    assert _tier(save, "sveinn:4") == 1
    save["run_history"] = [{"result": "death", "skammdegi": 4}]
    assert _tier(save, "sveinn:4") == 2
    save["meta"]["skammdegi"]["best"] = {"sax": 4}
    assert _tier(save, "sveinn:4") == 3
    assert _tier(save, "sveinn:5") == 0


def test_old_save_tiers_from_stats():
    """Vistun með kills_by_enemy en tómt meta.codex sýnir rétt þrep (engin uppfærsla)."""
    from solhvorf.meta import save as save_mod
    data = _save()
    del data["meta"]["codex"]
    data["stats"]["kills_by_enemy"] = {"draugur": 12, "nykur": 1}
    data["stats"]["deaths_by_source"] = {"skoffin": 1}
    data["stats"]["bosses_defeated"] = {"natttroll": 1}
    data["stats"]["highest_biome"] = 2
    assert _tier(data, "enemy:draugur") == 3
    assert _tier(data, "enemy:nykur") == 2
    assert _tier(data, "enemy:skoffin") == 1            # drap Sunnu: séð
    assert _tier(data, "enemy:tilberi") == 0
    assert _tier(data, "boss:natttroll") == 2
    assert _tier(data, "place:hraunhellar") == 2
    assert _tier(data, "place:ishellar") == 1
    # Vistunin fær sjálfgildið þegar hún er lesin (deep_merge), þrepin óbreytt
    merged = save_mod.deep_merge(save_mod.default_save(), copy.deepcopy(data))
    assert merged["meta"]["codex"] == {"seen": [], "new": [], "counts": {}}
    assert _tier(merged, "enemy:draugur") == 3


def test_save_default_and_clamp():
    data = _save()
    assert data["meta"]["codex"] == {"seen": [], "new": [], "counts": {}}
    out = pack.clamp_save({"seen": ["a", 3, "a"], "new": "x", "counts": {"a": -2, "b": 2.7,
                                                                         4: 1},
                           "tiers": {"a": 9}, "other": 1})
    assert out == {"seen": ["a"], "new": [], "counts": {"a": 0, "b": 2}, "tiers": {"a": 3},
                   "other": 1}


def test_elite_kills_counted_per_variant():
    """enemy_killed(elite=True, variant=…) telur counts["elite:<afbrigði>"]; afbrigði halda
    enemy_id grunnverunnar, svo kills_by_enemy telur grunnveruna."""
    game = _game()
    try:
        save = game.save_data
        _emit(game, "enemy_killed", enemy_id="draugur", elite=True, lit=True, had_loot=False,
              pos=Vector2(0, 0), variant="mori")
        assert _counts(save)["elite:mori"] == 1
        assert save["stats"]["kills_by_enemy"]["draugur"] == 1
        assert _tier(save, "elite:mori") == 2 and _tier(save, "enemy:draugur") == 2
        assert "elite:vatnanykur" not in _counts(save)
        for _ in range(2):
            _emit(game, "enemy_killed", enemy_id="draugur", elite=True, lit=True,
                  had_loot=False, pos=Vector2(0, 0), variant="mori")
        assert _tier(save, "elite:mori") == 3
        # Venjuleg vera telur ekki Elite
        _emit(game, "enemy_killed", enemy_id="nykur", elite=False, lit=True, had_loot=False,
              pos=Vector2(0, 0), variant=None)
        assert "elite:vatnanykur" not in _counts(save)
        assert set(codex.new_keys(save)) >= {"elite:mori", "enemy:draugur", "enemy:nykur"}
    finally:
        game.close()


def test_listeners_count_and_mark_new():
    game = _game()
    try:
        save = game.save_data
        _emit(game, "rune_taken", rune_id="fe")
        _emit(game, "rune_taken", rune_id="midnaetursol")          # bandrún: engin færsla
        _emit(game, "shadow_appeared")
        _emit(game, "boss_started", boss_id="gryla", max_hp=1)
        _emit(game, "purchase", kind="flask", id="flask", cost=10)
        _emit(game, "player_hit", amount=1, source_id="skotta")
        _emit(game, "event_met", event_id="event:krummi", option="feed")
        _emit(game, "mood_started", mood_id="glodagos")
        _emit(game, "stave_taken", stave_id="ginfaxi")
        c = _counts(save)
        assert c["rune:fe"] == 1 and "rune:midnaetursol" not in c
        assert c["enemy:skuggabaldur"] == 1 and _tier(save, "enemy:skuggabaldur") == 2
        assert _tier(save, "boss:gryla") == 1
        assert _tier(save, "person:huldukona") == 2
        assert _tier(save, "enemy:skotta") == 1
        assert _tier(save, "event:krummi") == 2 and _tier(save, "mood:glodagos") == 2
        assert _tier(save, "stave:ginfaxi") == 2
        new = codex.new_keys(save)
        for key in ("rune:fe", "enemy:skuggabaldur", "boss:gryla", "person:huldukona",
                    "enemy:skotta", "event:krummi", "mood:glodagos", "stave:ginfaxi"):
            assert key in new, key
        assert codex.mark_opened(save, "rune:fe")
        assert "rune:fe" not in codex.new_keys(save)
        _emit(game, "rune_taken", rune_id="fe")             # sama þrep: ekki aftur nýtt
        assert "rune:fe" not in codex.new_keys(save)
        _emit(game, "rune_taken", rune_id="fe")             # Sagan: nýtt aftur
        assert "rune:fe" in codex.new_keys(save)
    finally:
        game.close()


def test_stig_line_for_sveinn_with_own_entry():
    """Jólasveinn sem á færslu sem vera fær línu Skammdegis undir reglunni þegar stigið er
    opið; sveinn:<n> hefur hana sem reglu."""
    save = _save()
    e = _entry("enemy:stufur")
    line = strings.CODEX_UI["stig"].format(n=3, change=strings.SKAMMDEGI_TEXT[3]["change"])
    assert line not in codex.texts(e, save)["rule"]
    save["meta"]["skammdegi"] = {"open": 3, "selected": 0, "best": {}}
    rule = codex.texts(e, save)["rule"]
    assert rule.endswith("\n" + line) and rule.startswith(strings.GUIDE_TEXT["e:stufur"]["line"])
    s1 = _entry("sveinn:1")
    assert codex.texts(s1, save)["rule"] == strings.CODEX_UI["stig"].format(
        n=1, change=strings.SKAMMDEGI_TEXT[1]["change"])
    assert s1.name == strings.SKAMMDEGI_TEXT[1]["name"]
    assert codex.texts(_entry("elite:giljagaur"), save)["rule"].endswith(
        strings.CODEX_UI["stig"].format(n=2, change=strings.SKAMMDEGI_TEXT[2]["change"]))


def test_references_read_existing_texts():
    from solhvorf.world import staves as st
    assert codex.resolve(_entry("enemy:draugur"), "rule") == strings.GUIDE_TEXT["e:draugur"]["line"]
    assert codex.resolve(_entry("enemy:skuggabaldur"), "rule") == strings.GUIDE_TEXT["shadow"]["line"]
    assert codex.resolve(_entry("boss:gryla"), "rule") == strings.GUIDE_TEXT["b:gryla"]["line"]
    assert codex.resolve(_entry("boss:djakni"), "rule") == content.REGISTRY.cards[
        ("boss", "djakni")][1]
    assert codex.resolve(_entry("elite:tilberamodir"), "rule") == content.REGISTRY.cards[
        ("enemy", "tilberamodir")][1]
    assert codex.resolve(_entry("rune:fe"), "rule") == strings.RUNES["fe"]["effect"]
    assert codex.resolve(_entry("stave:kaupaloki"), "rule") == st.effect_text("kaupaloki")
    assert codex.resolve(_entry("stave:kaupaloki"), "lore") == strings.STAVE_TEXT["kaupaloki"][
        "origin"]
    assert codex.resolve(_entry("weapon:sax"), "rule") == strings.WEAPON_STYLES["sax"]


# ── Afrekið ───────────────────────────────────────
def test_codex_full_registered_and_check_at_100_percent():
    from solhvorf.meta.achievements import ACHIEVEMENTS
    from solhvorf.scenes.v38_sagnakver import fill_codex
    ids = list(ACHIEVEMENTS)
    assert ids[-1] == "codex_full" and len(ids) == 34
    assert ids.index("codex_full") > max(ids.index("natttroll2"), ids.index("skammdegi3"),
                                         ids.index("threttandinn"))
    assert strings.ACHIEVEMENTS["codex_full"] == {"name": "Sagnakverið fullt",
                                                  "condition": "Fylltu Sagnakverið."}
    reg = content.REGISTRY
    assert reg.achievement_targets["codex_full"] == 1
    assert reg.achievement_icons["codex_full"][:2] == ("sprite", "hub_hilla")
    check = reg.achievements["codex_full"]
    save = _save()
    assert check(save) == 0
    fill_codex(save)
    assert codex.totals(save) == (3 * len(codex.catalog()), 3 * len(codex.catalog()), 100)
    assert check(save) == 1
    save["stats"]["kills_by_enemy"]["draugur"] = 9           # eitt þrep vantar
    assert codex.totals(save)[2] == 99 and check(save) == 0


# ── Baðstofan ─────────────────────────────────────
def test_feature_inactive_headless_and_smoke():
    from solhvorf.states.hub import HubState
    game = _game()
    try:
        game.open_hub()
        hub = game.stack.top
        names = [type(f).__name__ for f in hub.active_features()]
        assert "Sagnakver" not in names
        assert all(p.prompt_key != "sagnakver" for p in hub.props)
        assert isinstance(hub, HubState)
    finally:
        game.close()


def test_new_entry_glows_shelf_until_opened():
    game = _game(gating=True)
    try:
        game.open_hub()
        hub = game.stack.top
        feat = next(f for f in hub.active_features() if type(f).__name__ == "Sagnakver")
        assert any(p.prompt_key == "sagnakver" for p in hub.props)
        assert not feat.glowing()
        surf = pygame.Surface((640, 360), pygame.SRCALPHA)
        surf.fill((0, 0, 0, 0))
        feat.draw_emissive(surf, (0, 0), 1.0)
        assert surf.get_bounding_rect().w == 0          # engin glóð
        _emit(game, "enemy_killed", enemy_id="draugur", elite=False, lit=True,
              had_loot=False, pos=Vector2(0, 0), variant=None)
        assert codex.new_keys(game.save_data) == ["enemy:draugur"]
        assert feat.glowing()
        surf.fill((0, 0, 0, 0))
        feat.draw_emissive(surf, (0, 0), 1.0)
        r = surf.get_bounding_rect()
        assert r.w > 0
        hilla = pygame.Rect(SLOTS["hilla"]["rect"])
        assert hilla.contains(feat.glow_rect())              # innan reits hillunnar
        assert feat.glow_rect().contains(r)
        gx, gy, gw, gh = SLOTS["gluggi"]["rect"]
        assert not feat.glow_rect().colliderect(pygame.Rect(gx, gy, gw, gh))
        hub.player.pos = Vector2(SLOTS["sagnakver"]["pos"]) + Vector2(0, 8)
        hub.player.prev_pos = Vector2(hub.player.pos)
        _steps(game, 2)
        assert hub.prompt_text() == "[E] Sagnakverið"
        _tap(game, "e")
        state = game.stack.top
        assert type(state).__name__ == "CodexState"
        assert state.entry().key == "enemy:draugur"          # fyrsta nýja færslan valin
        assert not feat.glowing()
        _tap(game, "escape")
        assert game.stack.top is hub
        assert not feat.glowing()
    finally:
        game.close()


def test_book_slot_far_from_amma_and_other_slots():
    from solhvorf.config import HUB, TILE
    pos = Vector2(SLOTS["sagnakver"]["pos"])
    amma = Vector2((HUB["amma"][0] + 0.5) * TILE, (HUB["amma"][1] + 0.5) * TILE)
    assert (pos - amma).length() >= 20
    for name, slot in SLOTS.items():
        if name != "sagnakver" and slot.get("interact"):
            assert (pos - Vector2(slot["pos"])).length() >= 20, name


def test_main_menu_keeps_five_buttons():
    from solhvorf.states.main_menu import MainMenuState
    game = _game(gating=True)
    try:
        menu = MainMenuState(game)
        game.stack.switch(menu)
        _steps(game, 1)
        assert len(menu.buttons) == 5
    finally:
        game.close()


# ── Skjárinn ──────────────────────────────────────
def test_unseen_is_silhouette_and_question_marks():
    from solhvorf.states.achievements import LOCKED_ICON
    game = _game(gating=True)
    try:
        _hub, state = _open_codex(game)
        _select(state, "enemy:tilberi")
        e = state.entry()
        assert state.progress(e)[0] == 0
        rows = dict(zip([r for r in state.rows], state.row_texts()))
        row = state.rows[state.entry_row[state.sel]]
        assert rows[row][0] == "???"
        img = state.image(e, False)
        lock = pygame.Color(LOCKED_ICON)
        colors = set()
        for y in range(img.get_height()):
            for x in range(img.get_width()):
                c = img.get_at((x, y))
                if c.a:
                    colors.add((c.r, c.g, c.b))
        assert colors == {(lock.r, lock.g, lock.b)}
        texts = [t for t, _ in state.text_rects(e, 0)]
        assert texts[0] == "???"
        assert all(e.name not in t for t in texts)
        assert state.body_lines(0, codex.texts(e)) == []
        # Sunna er séð: nafn, ekki ???
        _select(state, "person:sunna")
        assert state.text_rects(state.entry(), 1)[0][0] == "Sunna"
        # Rún sem er óséð: táknið í LOCKED_ICON
        _select(state, "rune:fe")
        img = state.image(state.entry(), False)
        cols = {tuple(img.get_at((x, y)))[:3] for y in range(img.get_height())
                for x in range(img.get_width()) if img.get_at((x, y)).a == 255}
        assert cols and cols <= {(lock.r, lock.g, lock.b)}
        game.stack.pop()
    finally:
        game.close()


def tall_texts(state):
    """{(lykill, þrep): hæð textans} þar sem textinn er hærri en textareiturinn."""
    tx, ty, tw, th = L["text"]["rect"]
    out = {}
    for e in state.entries:
        for t in range(1, codex.MAX_TIER + 1):
            body = [r for _, r in state.text_rects(e, t) if r.top >= ty]
            if body and max(r.bottom for r in body) - ty > th:
                out[(e.key, t)] = max(r.bottom for r in body) - ty
    return out


def test_no_text_outside_frame():
    """Allar færslur, öll þrep: enginn texti nær út fyrir reit sinn lárétt (haus: innan
    rammans og ofan við textareitinn; textareitur: innan breiddar hans); textareitur sem er
    hærri en reiturinn skrunar, og teikningin snertir ekkert utan rammans."""
    from solhvorf.scenes.v38_sagnakver import fill_codex
    game = _game(gating=True)
    try:
        fill_codex(game.save_data)
        _hub, state = _open_codex(game)
        frame = pygame.Rect(L["list"]["rect"])
        tx, ty, tw, th = L["text"]["rect"]
        name_right = L["name"]["pos"][0] + L["name"]["w"]
        bad = []
        for e in state.entries:
            for t in range(codex.MAX_TIER + 1):
                for text, r in state.text_rects(e, t):
                    if r.top < ty:
                        ok = frame.contains(r) and r.right <= name_right and r.bottom <= ty
                    else:
                        ok = r.left >= tx and r.right <= tx + tw
                    if not ok:
                        bad.append((e.key, t, text, tuple(r)))
        assert bad == []
        # Línur listans rúmast í dálkinum (á undan þrepamerkjunum)
        spec = L["left"]
        x0, x1 = spec["x"]
        pips = x1 - spec["pips_right"] - codex.MAX_TIER * 3 * 2
        font = game.assets.font(spec["size"])
        for e in state.entries:
            assert x0 + spec["text_dx"] + font.size(e.name)[0] <= pips - 4, e.key
        for cat, label in strings.CODEX_UI["categories"].items():
            assert x0 + spec["head_dx"] + font.size(label)[0] <= x1, cat
        # Texti hærri en reiturinn: skrunar svo neðsta línan sést
        for (key, t), h in tall_texts(state).items():
            if t != codex.MAX_TIER:
                continue
            _select(state, key)
            assert state.progress(state.entry())[0] == codex.MAX_TIER
            assert state.max_text_scroll() == state.text_height() - th > 0, key
        # Teikning: ekkert utan rammans nema kyrrstæða lagið (titill, yfirlit, Loka, ábending)
        surf = pygame.Surface(WINDOW)
        ref = pygame.Surface(WINDOW)
        for e in state.entries[::5]:
            _select(state, e.key)
            state.text_scroll = 10 ** 6
            surf.fill((0, 0, 0))
            state.draw(surf, 1.0)
            ref.fill((0, 0, 0))
            state._chrome.draw(ref, state.age_ms)
            state.close_button.draw(ref, game.assets)
            outside = [pygame.Rect(0, frame.bottom + 2, WINDOW[0], WINDOW[1] - frame.bottom - 2),
                       pygame.Rect(0, frame.top - 30, frame.left - 2, frame.h + 60),
                       pygame.Rect(frame.right + 2, frame.top, WINDOW[0] - frame.right - 2,
                                   frame.h)]
            for area in outside:
                for y in range(area.top, area.bottom, 3):
                    for x in range(area.left, area.right, 3):
                        assert surf.get_at((x, y)) == ref.get_at((x, y)), (e.key, x, y)
        game.stack.pop()
    finally:
        game.close()


def _surfaces_made(fn, n):
    made = []
    real = pygame.Surface

    class Counting(real):
        def __init__(self, *a, **k):
            made.append(1)
            super().__init__(*a, **k)

    pygame.Surface = Counting
    try:
        for _ in range(n):
            fn()
    finally:
        pygame.Surface = real
    return len(made)


def test_codex_draw_under_3_ms_and_no_new_surfaces():
    from solhvorf.scenes.v38_sagnakver import fill_codex
    game = _game(gating=True)
    try:
        fill_codex(game.save_data)
        _hub, state = _open_codex(game)
        _select(state, "boss:djakni")
        surf = game.screen
        for _ in range(5):
            state.draw(surf, 1.0)
        assert _surfaces_made(lambda: (state.update(FIXED_DT), state.draw(surf, 1.0)), 120) == 0
        _steps(game, 30)
        assert _surfaces_made(lambda: game.step_frame(FIXED_DT, []), 60) == 0
        n = 120
        best = None
        for _ in range(3):
            t0 = time.perf_counter()
            for _ in range(n):
                state.draw(surf, 1.0)
            ms = (time.perf_counter() - t0) * 1000.0 / n
            best = ms if best is None else min(best, ms)
        assert best < 3.0, best
        game.stack.pop()
    finally:
        game.close()


def test_codex_input_select_jump_scroll_and_close():
    from solhvorf.scenes.v38_sagnakver import fill_codex
    game = _game(gating=True)
    try:
        fill_codex(game.save_data)
        hub, state = _open_codex(game)
        assert state.sel == 0
        _tap(game, "s")
        assert state.sel == 1
        _tap(game, "w")
        assert state.sel == 0
        _tap(game, "d")
        assert state.entry().cat == "elite"
        assert state.entry() is state.entries[state.category_starts()[1]]
        _tap(game, "a")
        assert state.sel == 0
        for _ in range(30):
            _tap(game, "s")
        row = state.entry_row[state.sel]
        assert state.scroll <= row < state.scroll + state.visible_rows()
        _select(state, "boss:ormur")
        assert state.max_text_scroll() >= 0
        _tap(game, "escape")
        assert game.stack.top is hub
    finally:
        game.close()


# ── Nýju atburðirnir (bíða kóðabúta í staves.py, moods.py og galdravedur.py) ──
def test_new_events_fire_on_real_floor():
    """Alvöru 1. hæð: atburður (force_event), Rauðskinnublað og þvingaður bragur: stave_taken,
    event_met og mood_started send nákvæmlega einu sinni hvert, og færslurnar fara úr
    óséðri í Séð (eða ofar)."""
    from solhvorf.addons.events import EventsAddon
    from solhvorf.addons.moods import MoodsAddon
    from solhvorf.addons.staves import StavesAddon
    from solhvorf.states.run import RunState
    from tests.test_p19_moods import begin_fight, combat_room
    game = _game()
    try:
        game.stack.switch(RunState(game), seed=1234, biome_index=1,
                          addon_classes=[EventsAddon, StavesAddon, MoodsAddon])
        run = game.stack.top
        run.player.iframes_ms = 1e9
        run.player.lantern.drain_mult = 0.0
        seen = {e: [] for e in EVENTS}
        for name in EVENTS:
            game.events.subscribe(name, lambda _n=name, **d: seen[_n].append(d), owner=game)
        save = game.save_data
        # Atburður
        ev_addon = run.addons.get("events")
        prop = ev_addon.force_event("krummi")
        prop.room.state = "cleared"
        assert _tier(save, "event:krummi") == 0
        assert ev_addon.choose("shoo") is not None
        _steps(game, 1)
        # Rauðskinnublað
        staves = run.addons.get("staves")
        page = staves.drop_page(run.player.pos + Vector2(20, 0))
        sid = staves.page_offer(page)[0]
        assert _tier(save, f"stave:{sid}") == 0
        assert staves.choose(page, sid)
        _steps(game, 1)
        # Bragur
        moods = run.addons.get("moods")
        room = combat_room(run)
        moods.force(room, "hrun")
        assert _tier(save, "mood:hrun") == 0
        begin_fight(game, run, room)
        _steps(game, 3)
        assert [len(seen[e]) for e in EVENTS] == [1, 1, 1], {e: seen[e] for e in EVENTS}
        assert _tier(save, "event:krummi") >= 1
        assert _tier(save, f"stave:{sid}") >= 1
        assert _tier(save, "mood:hrun") >= 1
    finally:
        game.close()
