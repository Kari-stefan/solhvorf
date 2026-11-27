# tests/test_v10_feedback.py: V10 · svörun þegar eitthvað virkar ekki (E2):
# „Ósæranlegur“, neitun Blossa, sérárásar og eldstæðis, lýsistölur, Skuggabaldur.
import pygame
import pytest
from pygame.math import Vector2

from solhvorf import guide, strings
from solhvorf.config import (COLORS, FIXED_DT, LAMP, PALETTE, TIMING, UI, WEAPONS, WINDOW,
                             WORLD)

from _state_helpers import _mouse, _place, _screen_of, kdown, kup

MS = FIXED_DT * 1000.0
SEED = WORLD["fallback_seed"]
BLOCKED = "Ósæranlegur"


def new_game():
    from solhvorf.game import Game
    return Game(headless=True, audio=False, save_path=None)


@pytest.fixture
def game():
    g = new_game()
    yield g
    g.close()


def start(game, biome=1):
    """Run með vistun leikmanns sem hefur séð allt (engin spjöld né ábendingar trufla)."""
    from solhvorf.states.run import RunState
    meta = game.meta
    for sid in guide.seen_ids():
        if not meta.hint_seen(sid):
            meta.mark_hint_seen(sid)
    game.stack.switch(RunState(game), seed=SEED, biome_index=biome)
    game.fx.clear()
    run = game.stack.top
    run.player.iframes_ms = 1e9
    run.player.lantern.drain_mult = 0.0
    return run


def steps(game, n, events=None):
    for i in range(n):
        game.step_frame(FIXED_DT, list(events) if (events and i == 0) else [])


def record(game, *names):
    log = {n: [] for n in names}
    for n in names:
        game.events.subscribe(n, lambda _n=n, **d: log[_n].append(d))
    return log


def set_oil(run, oil, reason="test"):
    lantern = run.player.lantern
    if oil < lantern.oil:
        lantern.spend(lantern.oil - oil, reason)
    elif oil > lantern.oil:
        lantern.gain(oil - lantern.oil, reason)
    run.game.events.flush()


def spy_floats(monkeypatch, run):
    spawned = []
    real = run.guide.floats.spawn

    def spawn(text, pos, color, size=None):
        spawned.append((text, Vector2(pos), color))
        return real(text, pos, color, size)

    monkeypatch.setattr(run.guide.floats, "spawn", spawn)
    return spawned


def spy_sparks(monkeypatch, run):
    sparks = []
    real = run.particles.emit

    def emit(preset, pos, *a, **k):
        if preset == "hit":
            sparks.append((Vector2(pos), k.get("count"), k.get("color")))
        return real(preset, pos, *a, **k)

    monkeypatch.setattr(run.particles, "emit", emit)
    return sparks


def summon_shadow(game, run):
    set_oil(run, 0)
    run._shadow_ms = LAMP["shadow_delay_ms"] - 1.0
    steps(game, 2)
    shadow = run.shadow
    assert shadow is not None
    return shadow


def hold_shadow_near(run, shadow, offset=(18, 0)):
    shadow.pos = run.player.pos + Vector2(offset)
    shadow.prev_pos = Vector2(shadow.pos)


# ── E2.1: höggið hafði engin áhrif ────────────────
def test_hit_on_skuggabaldur_blocked_not_dealt(game, monkeypatch):
    run = start(game)
    shadow = summon_shadow(game, run)
    hold_shadow_near(run, shadow)
    steps(game, 1)
    hold_shadow_near(run, shadow)
    assert shadow.lit                               # innan lampaljóssins: teiknaður
    log = record(game, "damage_blocked", "damage_dealt")
    floats = spy_floats(monkeypatch, run)
    sparks = spy_sparks(monkeypatch, run)
    sp = _screen_of(run, shadow.pos)
    steps(game, 1, [_mouse(pygame.MOUSEBUTTONDOWN, 1, sp)])
    steps(game, 1, [_mouse(pygame.MOUSEBUTTONUP, 1, sp)])
    assert [d["target"] for d in log["damage_blocked"]] == [shadow]
    assert all(d["target"] is not shadow for d in log["damage_dealt"])
    assert log["damage_blocked"][0]["source"] is run.player
    assert [f[0] for f in floats] == [BLOCKED] and floats[0][2] == UI["text_dim"]
    assert len(sparks) == 1 and sparks[0][1] == guide.G("blocked_sparks") == 4
    assert sparks[0][2] == PALETTE["s"]
    # Beint: deal_damage skilar 0 og sendir aldrei damage_dealt.
    assert run.collision.deal_damage(shadow, 12, source=run.player) == 0
    game.events.flush()
    assert len(log["damage_blocked"]) == 2 and not any(
        d["target"] is shadow for d in log["damage_dealt"])


def test_blocked_word_rate_limited(game, monkeypatch):
    run = start(game)
    shadow = summon_shadow(game, run)
    floats = spy_floats(monkeypatch, run)
    sparks = spy_sparks(monkeypatch, run)

    def hit():
        hold_shadow_near(run, shadow)
        steps(game, 1)
        hold_shadow_near(run, shadow)
        run.collision.deal_damage(shadow, 12, source=run.player)
        game.events.flush()

    for _ in range(5):                              # fimm högg á ~80 ms
        hit()
    assert [f[0] for f in floats] == [BLOCKED] and len(sparks) == 1
    steps(game, int(guide.G("blocked_ms") / MS) - 10)
    hit()
    assert len(floats) == 1                         # enn innan 1200 ms
    steps(game, 12)
    hit()
    assert len(floats) == 2 and len(sparks) == 2
    # Þorgeirsboli hefur þegar sitt hljóð og glampa (P28): aðeins orðið.
    boli = run.spawn_enemy("thorgeirsboli", run.player.pos + Vector2(30, 0))
    run._flush_spawn_queue()
    steps(game, 1)
    boli.lit = True
    monkeypatch.setattr(type(boli), "shielded", property(lambda self: True), raising=False)
    run.collision.deal_damage(boli, 12, source=run.player)
    game.events.flush()
    assert len(floats) == 3 and len(sparks) == 2


def test_unseen_jolakottur_shows_nothing(game, monkeypatch):
    from solhvorf.scenes.base import boss_hall, force_pattern, protect
    run, cat = boss_hall(game, biome=2, weapon="sax")
    protect(run)
    force_pattern(cat, "snuff")
    steps(game, 1)
    assert cat.hidden and cat.invulnerable and not cat.show_sprite()
    floats = spy_floats(monkeypatch, run)
    sparks = spy_sparks(monkeypatch, run)
    log = record(game, "damage_blocked")
    before = pygame.Surface(WINDOW)
    run.draw(before, 1.0)
    run.collision.deal_damage(cat, 10, source=run.player)
    game.events.flush()
    after = pygame.Surface(WINDOW)
    run.draw(after, 1.0)
    assert [d["target"] for d in log["damage_blocked"]] == [cat]   # atburðurinn kom
    assert floats == [] and sparks == []
    assert pygame.image.tobytes(after, "RGB") == pygame.image.tobytes(before, "RGB")


# ── E2.2: Q og RMB sem gera ekkert ────────────────
def test_flare_denied_with_10_oil(game):
    run = start(game)
    hud = run.hud
    set_oil(run, 10)
    log = record(game, "flare_denied", "flare_used")
    steps(game, 1, [kdown("q")])
    assert "slot_flare" in hud._deny_slots and hud._oil_deny is not None
    shakes = [hud.slot_shake("slot_flare")]
    steps(game, 1, [kup("q")])
    for _ in range(10):
        shakes.append(hud.slot_shake("slot_flare"))
        steps(game, 1)
    assert [d["reason"] for d in log["flare_denied"]] == ["oil"] and log["flare_used"] == []
    assert any(abs(dx) == guide.G("deny_shake_px") for dx in shakes)
    assert hud.slot_shake("slot_flare") == 0 and "slot_flare" not in hud._deny_slots
    # Lýsismælirinn blikkar í 200 ms, rautt því lýsið er undir low_oil (20).
    assert hud.deny_color() == COLORS["danger"]
    # Í cooldown með nóg lýsi: neitun í UI["text_dim"].
    set_oil(run, 60)
    run.player.flare_cooldown_ms = 0.0
    steps(game, 1, [kdown("q")])
    steps(game, 1, [kup("q")])
    assert len(log["flare_used"]) == 1
    steps(game, 1, [kdown("q")])
    steps(game, 1, [kup("q")])
    assert [d["reason"] for d in log["flare_denied"]] == ["oil", "cooldown"]
    assert hud._oil_deny is not None and hud.deny_color() == UI["text_dim"]
    surf = pygame.Surface(WINDOW)
    surf.fill((0, 0, 0))
    hud.draw(surf, None, (0, 0), 0.0)
    from solhvorf.ui.layout import HUD as L
    x, y, w, h = L["oil_bar"]["rect"]
    assert tuple(surf.get_at((x, y + h // 2)))[:3] == tuple(pygame.Color(UI["text_dim"]))[:3]
    steps(game, int(guide.G("deny_oil_ms") / MS) + 2)
    assert hud._oil_deny is None


def test_special_denied(game):
    run = start(game)
    hud = run.hud
    cost = WEAPONS["atgeir"]["rmb"]["cost"]
    set_oil(run, cost - 3)
    log = record(game, "special_denied", "attack_used")
    sp = (700, 360)
    steps(game, 1, [_mouse(pygame.MOUSEBUTTONDOWN, 3, sp)])
    steps(game, 1, [_mouse(pygame.MOUSEBUTTONUP, 3, sp)])
    assert len(log["special_denied"]) == 1
    assert log["special_denied"][0]["cost"] == pytest.approx(cost)
    assert not any(d.get("slot") == "rmb" for d in log["attack_used"])
    assert "slot_rmb" in hud._deny_slots
    # Með nóg lýsi: sérárásin fer af stað og engin neitun.
    set_oil(run, 50)
    steps(game, 1, [_mouse(pygame.MOUSEBUTTONDOWN, 3, sp)])
    steps(game, 1, [_mouse(pygame.MOUSEBUTTONUP, 3, sp)])
    assert any(d.get("slot") == "rmb" for d in log["attack_used"])
    assert len(log["special_denied"]) == 1
    # Í cooldown (lýsi nóg): engin neitun heldur.
    steps(game, 1, [_mouse(pygame.MOUSEBUTTONDOWN, 3, sp)])
    steps(game, 1, [_mouse(pygame.MOUSEBUTTONUP, 3, sp)])
    assert len(log["special_denied"]) == 1


# ── E2.3: eldstæði án lýsis ───────────────────────
def test_brazier_denied_prompt_dim_600_ms(game, monkeypatch):
    run = start(game)
    hud = run.hud
    brazier = next(b for b in run.braziers if not b.lit)
    _place(run, brazier.pos + Vector2(0, 10))
    set_oil(run, 5)
    log = record(game, "brazier_denied", "brazier_changed")
    steps(game, 1, [kdown("e")])
    steps(game, 1, [kup("e")])
    assert len(log["brazier_denied"]) == 1 and log["brazier_changed"] == []
    assert log["brazier_denied"][0]["cost"] == LAMP["brazier_cost"]
    assert not brazier.lit
    drawn = []
    real = hud._blit_text

    def spy(surf, text, pos, size, color, *a, **k):
        drawn.append((text, color))
        return real(surf, text, pos, size, color, *a, **k)

    monkeypatch.setattr(hud, "_blit_text", spy)
    prompt = strings.PROMPTS["brazier"].format(cost=LAMP["brazier_cost"])
    poor = strings.PROMPTS["brazier_poor"].format(cost=LAMP["brazier_cost"])
    assert poor == "Of lítið lýsi (10)"
    surf = pygame.Surface(WINDOW)
    run.draw(surf, 1.0)
    assert (poor, COLORS["danger"]) in drawn        # lýsi 5 < low_oil: rautt
    assert prompt not in [t for t, _ in drawn]
    steps(game, int(guide.G("deny_prompt_ms") / MS) + 2)
    drawn.clear()
    run.draw(surf, 1.0)
    assert (prompt, UI["text"]) in drawn and poor not in [t for t, _ in drawn]
    # Lýsi ≥ low_oil: neitunin er í UI["text_dim"], aldrei rauð.
    from solhvorf.core.events import EventBus
    from solhvorf.ui.hud import HUD
    bus = EventBus()
    h = HUD(game.assets, bus, None)
    h.reset(6, 6, 25.0, 0, 1, "Hraunhellar")
    bus.emit("brazier_denied", pos=Vector2(0, 0), cost=LAMP["brazier_cost"])
    bus.flush()
    text, color, _ = h.prompt_deny_text(prompt)
    assert (text, color) == (poor, UI["text_dim"])
    assert h.prompt_deny_text("[E] Taka lýsi") == ("[E] Taka lýsi", UI["text"], 0)
    shake = []
    for _ in range(int(guide.G("deny_prompt_ms") / MS) + 2):
        shake.append(h.prompt_deny_text(prompt)[2])
        h.update(FIXED_DT)
    assert any(shake) and not any(shake[int(guide.G("deny_shake_ms") / MS) + 1:])
    assert h.prompt_deny_text(prompt) == (prompt, UI["text"], 0)


# ── E2.4: lýsistölur við Sunnu ────────────────────
def test_oil_delta_float(game, monkeypatch):
    run = start(game)
    floats = spy_floats(monkeypatch, run)
    lantern = run.player.lantern
    set_oil(run, 50, reason="debug")                # F7 og senur: engin tala
    assert floats == []
    lantern.spend(5.9, "test")
    game.events.flush()
    assert floats == []
    lantern.spend(6, "test")
    game.events.flush()
    lantern.gain(30, "barrel")
    game.events.flush()
    lantern.spend(25, "flare")
    game.events.flush()
    lantern.gain(90, "barrel")                      # fullur lampi: talan er það sem bættist við
    game.events.flush()
    assert [f[0] for f in floats] == ["−6", "+30", "−25", "+57"]
    assert all(f[2] == COLORS["focus"] for f in floats)
    assert all((f[1] - run.player.pos).length() < 1e-6 for f in floats)
    # Sama hreyfing og damage-tölur: rís 20 px á 600 ms og hverfur.
    entry = run.guide.floats.entries[-1]
    y0 = entry.world_pos().y
    steps(game, int(guide.G("float_ms") / MS) - 2)
    assert y0 - entry.world_pos().y == pytest.approx(guide.G("float_rise_px"), abs=1.0)
    steps(game, 4)
    assert run.guide.floats.count == 0


# ── E2.5 og E2.6: Skuggabaldur ────────────────────
def test_shadow_gone_banner(game):
    run = start(game)
    hud = run.hud
    log = record(game, "shadow_gone")
    summon_shadow(game, run)
    assert hud.shadow_active
    pulses = []
    for _ in range(20):
        steps(game, 1)
        pulses.append(hud.shadow_pulse_alpha())
    assert max(pulses) > 0 and len(set(pulses)) > 2   # tómur mælirinn púlsar
    set_oil(run, 30)
    steps(game, 1)
    assert run.shadow is None and len(log["shadow_gone"]) == 1
    assert hud.banner_text == strings.BANNERS["shadow_gone"] == \
        "Skuggabaldur hörfar undan ljósinu."
    assert not hud.shadow_active and hud.shadow_pulse_alpha() == 0
    set_oil(run, 40)                                # enginn Skuggabaldur: enginn borði aftur
    steps(game, 1)
    assert len(log["shadow_gone"]) == 1


def test_minimap_barrel_blinks_while_shadow(game):
    run = start(game)
    mm = run.minimap
    steps(game, 1)
    assert mm.blink is None
    summon_shadow(game, run)
    steps(game, 1)
    p = run.player.pos
    nearest = min((b for b in run.barrels if b.alive),
                  key=lambda b: (b.pos - p).length_squared())
    assert mm.blink == pytest.approx((nearest.pos.x, nearest.pos.y))
    # Tunnan í miðju litla kortsins (Sunna hjá henni) svo merkið sé innan rammans.
    _place(run, nearest.pos + Vector2(24, 0))
    steps(game, 1)
    hz = TIMING["low_oil_blink_hz"]

    def small(t):
        s = pygame.Surface(WINDOW)
        s.fill((0, 0, 0))
        mm.draw_small(s, run.floor, run.player.pos, t=t)
        return s

    on, off = small(0.0), small(0.5 / hz + 0.01)
    rect = mm.small_rect()
    vx, vy = mm.small_view_offset(run.floor, run.player.pos)
    from solhvorf.config import TILE
    from solhvorf.ui.layout import MINIMAP_SCALE
    bx = rect.x - vx + int(nearest.pos.x / TILE * MINIMAP_SCALE)
    by = rect.y - vy + int(nearest.pos.y / TILE * MINIMAP_SCALE)
    assert rect.collidepoint(bx, by)
    assert tuple(on.get_at((bx, by)))[:3] == tuple(pygame.Color(COLORS["focus"]))[:3]
    assert tuple(off.get_at((bx, by)))[:3] != tuple(pygame.Color(COLORS["focus"]))[:3]
    assert mm.blink_visible(0.0) and not mm.blink_visible(0.5 / hz + 0.01)
    # Lýsi fæst: Skuggabaldur hverfur og tunnan hættir að blikka.
    set_oil(run, 30)
    steps(game, 1)
    assert mm.blink is None
