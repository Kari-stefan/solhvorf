# tests/test_p10_hud.py: viðbrögð HUD og skjááhrif (áfangi 2 · P10)
import os

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")

import pygame  # noqa: E402
import pytest  # noqa: E402

from solhvorf.config import COLORS, FIXED_DT, UI, WINDOW, WORLD  # noqa: E402
from solhvorf.core.events import EventBus  # noqa: E402
from solhvorf.render import fx as fxmod  # noqa: E402
from solhvorf.render.fx import PostFX, low_hp  # noqa: E402
from solhvorf.ui import hud as hudmod  # noqa: E402
from solhvorf.ui.hud import HUD  # noqa: E402
from solhvorf.ui.minimap import Minimap  # noqa: E402

from expected_counts import EXPECTED  # noqa: E402

MS = FIXED_DT * 1000.0
BANNER_BOX = pygame.Rect(440, 76, 400, 40)
PROMPT_BOX = pygame.Rect(440, 556, 400, 28)
HINT_BOX = pygame.Rect(440, 516, 400, 28)
BOSS_STRIP = pygame.Rect(400, 632, 480, 50)


@pytest.fixture
def game():
    from solhvorf.game import Game
    g = Game(headless=True, audio=False, save_path=None)
    yield g
    g.close()


@pytest.fixture
def run_game(game):
    from solhvorf.states.run import RunState
    game.stack.switch(RunState(game), seed=WORLD["fallback_seed"])
    return game


def _rgb(c):
    return tuple(pygame.Color(c))[:3]


def _new(game, live=True):
    bus = EventBus()
    hud = HUD(game.assets, bus, Minimap(game.assets))
    hud.reset(6, 6, 100.0, 0, 1, "Hraunhellar")
    if live:
        hud.update(FIXED_DT)            # klukkan gengur eins og í leiknum
    return hud, bus


def _surf(hud):
    s = pygame.Surface(WINDOW)
    s.fill((0, 0, 0))
    hud.draw(s, None, (0, 0), 0.0)
    return s


def _bytes(surf, rect=None):
    if rect is not None:
        surf = surf.subsurface(rect)
    return pygame.image.tobytes(surf, "RGB")


def _static(game, hud):
    """Sama ástand í ferskri HUD án hreyfinga (kyrrstöðuútlitið)."""
    ref, _ = _new(game, live=False)
    for name in ("hp", "max_hp", "oil", "silver", "seals", "special_cost", "weapon",
                 "boss_id", "boss_hp", "boss_max_hp", "boss_thresholds", "boss_phase",
                 "banner_text", "banner_ms", "hint_text", "hint_ms", "time"):
        setattr(ref, name, getattr(hud, name))
    ref.runes = list(hud.runes)
    ref.cooldowns = {k: list(v) for k, v in hud.cooldowns.items()}
    return _surf(ref)


def _run(hud, ms):
    for _ in range(int(round(ms / MS))):
        hud.update(FIXED_DT)


def _emit(bus, name, **kw):
    bus.emit(name, **kw)
    bus.flush()


def _done(hud, game, dur_ms):
    """Eftir dur_ms + 1 skref: engin hreyfing og bæti fyrir bæti eins og kyrrstaðan."""
    _run(hud, dur_ms)
    hud.update(FIXED_DT)
    assert not hud.animating
    assert _bytes(_surf(hud)) == _bytes(_static(game, hud))


# ── Hjörtu ────────────────────────────────────────
def test_heart_loss_breaks_then_static(game):
    hud, bus = _new(game)
    _emit(bus, "hp_changed", hp=5, max_hp=6)
    assert hud._heart_breaks and hud._heart_flash and hud._heart_shake is not None
    static = _bytes(_static(game, hud), (0, 0, 320, 150))
    seen_below = False
    for _ in range(int(480 / MS)):
        s = _surf(hud)
        assert _bytes(s, (0, 0, 320, 150)) != static or not hud.animating
        # Brotið fellur niður fyrir hjartaröðina (pixlar utan kyrrstöðu hjartnanna).
        below = pygame.Rect(heart_x(2) - 10, 66, 70, 40)
        ref = _static(game, hud)
        if _bytes(s, below) != _bytes(ref, below):
            seen_below = True
        hud.update(FIXED_DT)
    assert seen_below
    _done(hud, game, 0)


def heart_x(i):
    return hudmod.heart_rect(i).x


def test_heart_loss_of_two_breaks_both_halves(game):
    hud, bus = _new(game)
    _emit(bus, "hp_changed", hp=4, max_hp=6)
    assert sorted(b[2] for b in hud._heart_breaks) == [-1, 1]
    assert {b[1] for b in hud._heart_breaks} == {2}
    _done(hud, game, hudmod.HEART_BREAK_MS)


def test_heart_gain_pops_with_overshoot(game):
    hud, bus = _new(game)
    hud.hp = 4
    _emit(bus, "hp_changed", hp=6, max_hp=6)
    assert set(hud._heart_pops) == {2}
    assert hudmod.ease_out_back(0.7) > 1.0          # yfirskot
    _run(hud, 50)
    assert _bytes(_surf(hud), (0, 0, 200, 70)) != _bytes(_static(game, hud), (0, 0, 200, 70))
    _done(hud, game, hudmod.HEART_POP_MS)


# ── Lýsi ──────────────────────────────────────────
def test_oil_ghost_after_snap_drop_and_gone(game):
    hud, bus = _new(game)
    _emit(bus, "oil_changed", oil=60.0, delta=-40.0, reason="flare")
    ghost = hud.oil_ghost_rect()
    assert ghost is not None and ghost.w > 0
    s = _surf(hud)
    pale = hudmod._mix(UI["text"], UI["panel"], hudmod.OIL_GHOST_MIX)
    assert tuple(s.get_at(ghost.center))[:3] == pale
    assert pale != _rgb(COLORS["focus"]) and pale != _rgb(COLORS["danger"])
    last = hud.oil_ghost_value()
    for _ in range(int((hudmod.OIL_GHOST_HOLD_MS + hudmod.OIL_GHOST_FALL_MS) / MS) - 1):
        hud.update(FIXED_DT)
        v = hud.oil_ghost_value()
        assert hud.oil <= v <= last
        last = v
    _done(hud, game, 50)


def test_oil_small_burn_has_no_ghost(game):
    hud, bus = _new(game)
    _emit(bus, "oil_changed", oil=99.0, delta=-1.0, reason="burn")
    assert hud.oil_ghost_rect() is None and not hud.animating
    assert _bytes(_surf(hud)) == _bytes(_static(game, hud))


def test_oil_glint_on_gain_and_number_bumps(game):
    hud, bus = _new(game)
    hud.oil = 50.0
    _emit(bus, "oil_changed", oil=80.0, delta=30.0, reason="barrel")
    assert hud._oil_glint is not None and hud._oil_bump is not None
    _run(hud, hudmod.OIL_GLINT_MS / 2)
    fill = hud.oil_fill_rect()
    assert _bytes(_surf(hud), fill) != _bytes(_static(game, hud), fill)
    _done(hud, game, hudmod.OIL_GLINT_MS)


# ── Silfur ────────────────────────────────────────
def test_silver_counts_up_never_above_real(game):
    hud, bus = _new(game)
    _emit(bus, "silver_changed", silver=25)
    assert hud.silver == 25
    shown = [hud.silver_shown()]
    for _ in range(int(1000 / MS)):
        hud.update(FIXED_DT)
        shown.append(hud.silver_shown())
        assert shown[-1] <= hud.silver
    assert shown == sorted(shown) and shown[0] < 25 and shown[-1] == 25
    assert len(set(shown)) > 3                      # í þrepum, ekki stökk
    _done(hud, game, hudmod.SILVER_POPUP_MS)


def test_silver_spend_is_immediate(game):
    hud, bus = _new(game)
    _emit(bus, "silver_changed", silver=40)
    _emit(bus, "silver_changed", silver=10)
    assert hud.silver_shown() == 10


# ── Slots ─────────────────────────────────────────
def test_slot_flashes_before_ready_then_exactly_ready(game):
    hud, bus = _new(game)
    ready = _bytes(_surf(hud))
    flare = pygame.Rect(hudmod.L["slot_flare"]["rect"])
    _emit(bus, "flare_used", pos=(0, 0), cooldown_ms=3000)
    _run(hud, 3000 - 75)
    assert hud.cooldown_fraction("flare") > 0 and hud.ready_flash_alpha("flare") > 0
    flashing = _surf(hud)
    r = pygame.Surface(WINDOW)
    r.fill((0, 0, 0))
    ready_s = pygame.image.frombytes(ready, WINDOW, "RGB")
    p = (flare.centerx + 10, flare.centery + 14)
    assert sum(flashing.get_at(p)[:3]) > sum(ready_s.get_at(p)[:3])
    _run(hud, 100)
    assert hud.cooldown_fraction("flare") == 0.0
    assert _bytes(_surf(hud)) == ready


def test_lmb_does_not_flash(game):
    hud, bus = _new(game)
    _emit(bus, "attack_used", slot="lmb", cooldown_ms=420)
    _run(hud, 420 - 60)
    assert hud.ready_flash_alpha("lmb") == 0


# ── Rúnir og innsigli ─────────────────────────────
def test_rune_pops_in_with_glow(game):
    hud, bus = _new(game)
    _emit(bus, "rune_taken", rune_id="tyr")
    _run(hud, 60)
    _, rect = hud.rune_rects()[-1]
    area = rect.inflate(2 * hudmod.RUNE_GLOW_PX, 2 * hudmod.RUNE_GLOW_PX)
    assert _bytes(_surf(hud), area) != _bytes(_static(game, hud), area)
    _done(hud, game, hudmod.RUNE_POP_MS)


def test_seal_counter_bumps_and_icon_breaks(game, run_game):
    run = run_game.stack.top
    hud = run.hud
    floor = run.floor
    s0 = pygame.Surface(WINDOW)
    hud.update(FIXED_DT)
    run_game.events.emit("seals_changed", seals=1)
    run_game.events.flush()
    assert hud._seal_anim is not None
    hud.update(0.1)
    area = pygame.Rect(1000, 600, 260, 40)
    s0.fill((0, 0, 0))
    hud.draw(s0, floor, run.player.pos, 0.0)
    ref = pygame.Surface(WINDOW)
    ref.fill((0, 0, 0))
    saved = hud._seal_anim
    hud._seal_anim = None
    hud.draw(ref, floor, run.player.pos, 0.0)
    hud._seal_anim = saved
    assert _bytes(s0, area) != _bytes(ref, area)
    _run(hud, hudmod.SEAL_ANIM_MS)
    assert hud._seal_anim is None


# ── Boss-stika ────────────────────────────────────
def test_boss_bar_fills_from_left_then_static(game):
    hud, bus = _new(game)
    _emit(bus, "boss_started", boss_id="natttroll", max_hp=900, thresholds=(540, 225))
    bar = pygame.Rect(hudmod.L["boss_bar"]["rect"])
    y = bar.centery
    heart = _rgb(COLORS["heart"])
    s = _surf(hud)
    assert tuple(s.get_at((bar.x + int(bar.w * 0.75), y)))[:3] != heart
    _run(hud, hudmod.BOSS_FILL_MS / 3)
    s = _surf(hud)
    assert tuple(s.get_at((bar.x + 10, y)))[:3] == heart
    _done(hud, game, hudmod.BOSS_FILL_MS)


def test_fresh_hud_shows_full_boss_bar_at_once(game):
    hud, bus = _new(game, live=False)
    _emit(bus, "boss_started", boss_id="natttroll", max_hp=900, thresholds=(540, 225))
    assert hud._boss_fill is None


def test_boss_ghost_chases_and_phase_flash(game):
    hud, bus = _new(game)
    _emit(bus, "boss_started", boss_id="natttroll", max_hp=900, thresholds=(540, 225))
    _run(hud, hudmod.BOSS_FILL_MS + 20)
    _emit(bus, "boss_hp", boss_id="natttroll", hp=450, max_hp=900)
    _emit(bus, "boss_phase", boss_id="natttroll", phase=2)
    assert hud._boss_phase_fx is not None and hud._boss_phase_fx[1] == 400 + 288
    ghost = hud.boss_ghost_rect()
    assert ghost is not None
    pale = hudmod._mix(COLORS["heart"], UI["text"], hudmod.BOSS_GHOST_MIX)
    assert pale != _rgb(COLORS["heart"])
    last = hud.boss_ghost_value()
    assert last >= hud.boss_hp
    for _ in range(int((hudmod.BOSS_GHOST_HOLD_MS + hudmod.BOSS_GHOST_FALL_MS) / MS) - 1):
        hud.update(FIXED_DT)
        v = hud.boss_ghost_value()
        assert hud.boss_hp <= v <= last
        last = v
    assert last - hud.boss_hp < 30
    _done(hud, game, 50)


def test_boss_strip_black_right_after_defeat(game):
    hud, bus = _new(game)
    blank = _bytes(_surf(hud), BOSS_STRIP)
    assert set(blank) == {0}
    _emit(bus, "boss_started", boss_id="natttroll", max_hp=900, thresholds=(540, 225))
    _run(hud, 100)
    _emit(bus, "boss_hp", boss_id="natttroll", hp=0, max_hp=900)
    _emit(bus, "boss_phase", boss_id="natttroll", phase=3)
    _emit(bus, "boss_defeated", boss_id="natttroll", no_hit=False, oil_left=0)
    assert _bytes(_surf(hud), BOSS_STRIP) == blank
    for _ in range(30):
        hud.update(FIXED_DT)
        assert _bytes(_surf(hud), BOSS_STRIP) == blank


# ── Borðar og ábendingar ─────────────────────────
def test_banner_and_hint_boxes_empty_and_still(game):
    hud, bus = _new(game)
    first = _surf(hud)
    for _ in range(120):
        hud.update(FIXED_DT)
        s = _surf(hud)
        for box in (BANNER_BOX, PROMPT_BOX, HINT_BOX):
            assert _bytes(s, box) == _bytes(first, box)
    assert set(_bytes(first, BANNER_BOX)) == {0} and set(_bytes(first, PROMPT_BOX)) == {0}


def test_banner_slides_in_and_out_then_blank(game):
    from solhvorf.config import TIMING
    hud, bus = _new(game)
    blank = _bytes(_surf(hud), BANNER_BOX)
    hud.banner("Innsigli brotið.")
    assert hud.banner_offset() < 0
    start = _bytes(_surf(hud), BANNER_BOX)
    assert start != blank
    _run(hud, hudmod.BANNER_IN_MS + 20)
    assert hud.banner_offset() == 0 and hud.banner_alpha() == 255
    settled = _bytes(_surf(hud), BANNER_BOX)
    assert settled != start
    _run(hud, TIMING["room_banner_ms"])
    assert hud.banner_text is None
    assert _bytes(_surf(hud), BANNER_BOX) == blank


def test_hint_fades_in_and_out(game):
    from solhvorf.config import TIMING
    hud, bus = _new(game)
    hud.hint("WASD: hreyfa")
    assert hud.hint_alpha() == 0
    _run(hud, hudmod.HINT_IN_MS / 2)
    assert 0 < hud.hint_alpha() < 255
    _run(hud, hudmod.HINT_IN_MS)
    assert hud.hint_alpha() == 255
    _run(hud, TIMING["hint_ms"] - 2 * hudmod.HINT_IN_MS - hudmod.HINT_OUT_MS / 2)
    assert 0 < hud.hint_alpha() < 255
    _run(hud, hudmod.HINT_OUT_MS)
    assert hud.hint_text is None and not hud.animating


# ── Kort ──────────────────────────────────────────
def _large_room_rect(floor, room, scale=4):
    ox = (WINDOW[0] - floor.w * scale) // 2
    oy = (WINDOW[1] - floor.h * scale) // 2
    return pygame.Rect(ox + room.x * scale, oy + room.y * scale, room.w * scale,
                       room.h * scale)


def test_minimap_icons_only_on_seen_special_rooms(run_game):
    from solhvorf.ui.layout import ROOM_COLORS
    run = run_game.stack.top
    floor = run.floor
    mm = Minimap(run_game.assets)
    specials = [r for r in floor.rooms if r.type in ("chest", "rune", "merchant", "elite",
                                                     "boss")]
    assert (len(specials) == EXPECTED["minimap_icon_rooms"]
            and all(r.state == "unseen" for r in specials))

    def icon_pixels(surf, room):
        r = _large_room_rect(floor, room).inflate(-4, -4)
        c = _rgb(ROOM_COLORS[room.type])
        return sum(1 for x in range(r.x, r.right) for y in range(r.y, r.bottom)
                   if tuple(surf.get_at((x, y)))[:3] == c)

    s = pygame.Surface(WINDOW)
    s.fill(_rgb(UI["panel"]))
    mm.draw_large(s, (0, 0, *WINDOW), floor, None, 4, reveal_all=True)
    assert all(icon_pixels(s, r) == 0 for r in specials)      # óséð: ekkert tákn
    for r in specials:
        r.state = "cleared"
    s.fill(_rgb(UI["panel"]))
    mm.draw_large(s, (0, 0, *WINDOW), floor, None, 4)
    assert all(icon_pixels(s, r) > 0 for r in specials)
    boss = floor.boss_room
    assert mm.icon_kind(floor, boss) == "boss"
    mm.mark_stairs()
    mm.draw_large(s, (0, 0, *WINDOW), floor, None, 4)
    assert mm.icon_kind(floor, boss) == "stairs"


def test_minimap_pulse_and_reveal_stay_in_frame(run_game):
    from solhvorf.ui.layout import HUD as LAYOUT
    run = run_game.stack.top
    floor = run.floor
    mm = Minimap(run_game.assets)
    ppos = run.player.pos
    frame = pygame.Rect(LAYOUT["minimap"]["rect"])
    sentinel = (1, 2, 3)
    images = []
    for t in (0.0, 0.3, 0.6, 1.2):
        s = pygame.Surface(WINDOW)
        s.fill(sentinel)
        mm.draw_small(s, floor, ppos, t=t)
        out = s.copy()
        out.fill(sentinel, frame)
        mask = pygame.mask.from_threshold(out, sentinel, (1, 1, 1, 255))
        assert mask.count() == WINDOW[0] * WINDOW[1]
        images.append(_bytes(s, frame))
    assert len(set(images)) > 1                                # núverandi herbergi púlsar
    # Nýséð herbergi dofnar inn: útlínan nær fullum lit eftir REVEAL_MS.
    from _state_helpers import _minimap_room_probe
    from solhvorf.ui.layout import ROOM_COLORS
    room = probe = None
    for r in floor.rooms:
        if r.state == "unseen":
            probe = _minimap_room_probe(floor, mm, ppos, r)
            if probe is not None:
                room = r
                break
    assert room is not None
    room.state = "cleared"
    s = pygame.Surface(WINDOW)
    mm.draw_small(s, floor, ppos, t=2.0)
    mm.draw_small(s, floor, ppos, t=2.1)
    assert tuple(s.get_at(probe))[:3] != _rgb(ROOM_COLORS[room.type])
    mm.draw_small(s, floor, ppos, t=2.0 + 0.41)
    assert tuple(s.get_at(probe))[:3] == _rgb(ROOM_COLORS[room.type])


# ── PostFX ────────────────────────────────────────
def _gray():
    s = pygame.Surface(WINDOW)
    s.fill((100, 100, 100))
    return s


def _red_excess(c):
    return c[0] - (c[1] + c[2]) / 2


def test_postfx_identity_without_effects():
    fx = PostFX()
    s = _gray()
    fx.update(0.5)
    fx.draw(s)
    assert pygame.transform.average_color(s)[:3] == (100, 100, 100)
    fx.set_low_hp(False)
    fx.draw(s)
    assert pygame.transform.average_color(s)[:3] == (100, 100, 100)


def test_postfx_hurt_from_left():
    fx = PostFX()
    fx.hurt_from((-1, 0))
    s = _gray()
    fx.draw(s)
    left, right = s.get_at((4, 360)), s.get_at((WINDOW[0] - 5, 360))
    assert _red_excess(left) > _red_excess(right) + 20
    assert s.get_at((640, 360))[:3] == (100, 100, 100)
    fx.update(0.5)
    s = _gray()
    fx.draw(s)
    assert pygame.transform.average_color(s)[:3] == (100, 100, 100)


def test_postfx_hurt_unknown_direction_all_edges():
    fx = PostFX()
    fx.hurt_from(None)
    s = _gray()
    fx.draw(s)
    for p in ((4, 360), (WINDOW[0] - 5, 360), (640, 4), (640, WINDOW[1] - 5)):
        assert _red_excess(s.get_at(p)) > 20
    assert fxmod.edge_weights((0, 0)) == fxmod.edge_weights(None)


def test_postfx_heartbeat_only_at_one_life():
    assert low_hp(1) and not low_hp(2) and not low_hp(0) and not low_hp(6)
    fx = PostFX()
    fx.set_low_hp(True)
    seen = []
    for _ in range(int(fxmod.HEARTBEAT_PERIOD_MS / MS)):
        s = _gray()
        fx.draw(s)
        assert s.get_at((640, 360))[:3] == (100, 100, 100)
        seen.append(_red_excess(s.get_at((3, 360))))
        fx.update(FIXED_DT)
    assert max(seen) > 10 and min(seen) < max(seen)           # púlsar
    fx.set_low_hp(False)
    s = _gray()
    fx.draw(s)
    assert pygame.transform.average_color(s)[:3] == (100, 100, 100)
    fx.set_low_hp(True)
    fx.clear()
    assert not fx.low_hp


# ── Endurtakanleiki og senur ─────────────────────
def _sequence(game):
    hud, bus = _new(game)
    out = []
    script = {0: ("hp_changed", dict(hp=5, max_hp=6)),
              3: ("oil_changed", dict(oil=70.0, delta=-30.0)),
              6: ("silver_changed", dict(silver=12)),
              9: ("rune_taken", dict(rune_id="sol"))}
    for i in range(40):
        if i in script:
            _emit(bus, script[i][0], **script[i][1])
        out.append(_bytes(_surf(hud)))
        hud.update(FIXED_DT)
    return out


def test_same_events_give_same_frames(game):
    a = _sequence(game)
    b = _sequence(game)
    assert a == b
    assert len(set(a)) > 10


def test_p10_scenes_registered():
    from solhvorf import scenes
    found = scenes.discover()
    for name in ("hud_strip", "hud_gain_strip", "bossbar_strip", "hurt_fx", "lowhp_fx",
                 "minimap_icons"):
        assert name in found
    assert found["hud_strip"].strip["frames"] == 8 and found["hud_strip"].strip["every"] == 3


def test_hud_strip_scene_shows_reaction():
    from solhvorf import scenes
    from solhvorf.states.run import RunState
    scenes.discover()
    game = scenes._new_game()
    try:
        scenes.SCENES["hud_strip"].func(game)
        game.step_frame(FIXED_DT, [])
        run = next(s for s in game.stack.states if isinstance(s, RunState))
        assert run.hud.hp == 4 and run.hud._heart_breaks
        assert run.hud._oil_ghost is not None
    finally:
        game.close()


# ── Tengt í RunState (samsetning bylgju 2) ───────
def _run_state(game):
    from solhvorf.states.run import RunState
    return next(s for s in game.stack.states if isinstance(s, RunState))


def _hit(run, amount, source=None):
    p = run.player
    p.iframes_ms = 0.0
    assert p.take_damage(amount, source)
    run.game.events.flush()


def _edges_on_gray(fx):
    s = _gray()
    fx.draw(s)
    return s


def test_run_hit_from_left_reddens_left_edge(run_game):
    from types import SimpleNamespace
    from pygame.math import Vector2
    run = _run_state(run_game)
    run.game.events.flush()
    src = SimpleNamespace(pos=run.player.pos + Vector2(-18, 0), source_id="draugur")
    _hit(run, 1, src)
    d = run._hurt_direction()
    assert d is not None and d.x < 0 and abs(d.y) < 1e-6
    assert run.fx.hurt_alpha("left") > run.fx.hurt_alpha("right")
    s = _edges_on_gray(run.fx)
    left, right = s.get_at((4, 360)), s.get_at((WINDOW[0] - 5, 360))
    assert _red_excess(left) > _red_excess(right) + 20       # leiftrið er jafnt á báðum


def test_run_hit_from_right_reddens_right_edge(run_game):
    from types import SimpleNamespace
    from pygame.math import Vector2
    run = _run_state(run_game)
    run.game.events.flush()
    src = SimpleNamespace(pos=run.player.pos + Vector2(18, 0), source_id="draugur")
    _hit(run, 1, src)
    assert run.fx.hurt_alpha("right") > run.fx.hurt_alpha("left")


def test_run_hit_without_position_reddens_all_edges(run_game):
    run = _run_state(run_game)
    run.game.events.flush()
    _hit(run, 1, "lava")
    assert run._hurt_direction() is None
    s = _edges_on_gray(run.fx)
    center = _red_excess(s.get_at((640, 360)))             # aðeins leiftrið
    for p in ((4, 360), (WINDOW[0] - 5, 360), (640, 4), (640, WINDOW[1] - 5)):
        assert _red_excess(s.get_at(p)) > center + 20


def test_run_heartbeat_at_one_life_off_after_heal(run_game):
    run = _run_state(run_game)
    run.game.events.flush()
    assert not run.fx.low_hp
    _hit(run, run.player.hp - 2)                    # 2 líf eftir: enginn hjartsláttur
    assert run.player.hp == 2 and not run.fx.low_hp
    _hit(run, 1)
    assert run.player.hp == 1 and run.fx.low_hp
    run.player.heal(1)
    run.game.events.flush()
    assert run.player.hp == 2 and not run.fx.low_hp


def test_run_heartbeat_off_on_death(run_game):
    run = _run_state(run_game)
    run.game.events.flush()
    _hit(run, run.player.hp - 1)
    assert run.fx.low_hp
    run.player.revive_hook = None
    _hit(run, 1)
    assert run.player.dead and not run.fx.low_hp


def test_new_run_starts_without_heartbeat(run_game):
    from solhvorf.states.run import RunState
    run = _run_state(run_game)
    run.game.events.flush()
    _hit(run, run.player.hp - 1)
    assert run.fx.low_hp
    run_game.stack.switch(RunState(run_game), seed=WORLD["fallback_seed"])
    run2 = _run_state(run_game)
    run2.game.events.flush()
    assert not run2.fx.low_hp and run2.fx.heartbeat_alpha() == 0
    s = _edges_on_gray(run2.fx)
    assert pygame.transform.average_color(s)[:3] == (100, 100, 100)


def test_run_floor_start_keeps_heartbeat_with_one_life(run_game):
    run = _run_state(run_game)
    run.game.events.flush()
    _hit(run, run.player.hp - 1)
    run.fx.set_low_hp(False)
    run._reset_hud()                                # byrjun hæðar les lífin aftur
    assert run.fx.low_hp
