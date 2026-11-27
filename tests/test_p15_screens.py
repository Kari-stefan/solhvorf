# tests/test_p15_screens.py: rúnaval, búð Huldukonunnar og pása (áfangi 2 · P15)
import time

import pygame
import pytest

from solhvorf.config import FIXED_DT, RARITY_COLORS, RUNE_GLYPHS, RUNES, UI, WINDOW, WORLD
from solhvorf.ui import layout

from expected_counts import EXPECTED

FRAME_BUDGET_MS = 3.0


# ── Hjálparföll ──────────────────────────────────
def _key(etype, name):
    return pygame.event.Event(etype, key=pygame.key.key_code(name), mod=0, unicode="",
                              scancode=0)


def tap(game, name):
    game.step_frame(FIXED_DT, [_key(pygame.KEYDOWN, name)])
    game.step_frame(FIXED_DT, [_key(pygame.KEYUP, name)])


def steps(game, n):
    for _ in range(n):
        game.step_frame(FIXED_DT, [])


def _rgb(c):
    return tuple(pygame.Color(c))[:3]


def _colors_in(surf, rect, step=1):
    rect = pygame.Rect(rect).clip(surf.get_rect())
    return {tuple(surf.get_at((x, y)))[:3]
            for y in range(rect.y, rect.bottom, step) for x in range(rect.x, rect.right, step)}


@pytest.fixture
def game():
    from solhvorf.game import Game
    return Game(headless=True, save_path=None, audio=False)


@pytest.fixture
def run_game(game):
    from solhvorf.states.run import RunState
    game.stack.switch(RunState(game), seed=WORLD["fallback_seed"])
    return game


OFFER3 = ["ur", "madur", "kaun"]        # algeng, Mögnuð, sjaldgæf


def _choice(run_game, offer=OFFER3, settle=0):
    run = run_game.stack.top
    run.open_rune_choice(len(offer), offer=list(offer))
    top = run_game.stack.top
    steps(run_game, settle)
    return run, top


# ── Rúnaval ──────────────────────────────────────
def test_card_final_rects_match_layout(run_game):
    for offer in (["madur"], ["tyr", "sol"], OFFER3):
        run, top = _choice(run_game, offer, settle=40)
        xs = layout.RUNE_CHOICE["card_x"][len(offer)]
        assert [r.x for r in top.card_rects()] == list(xs)
        for i, r in enumerate(top.card_rects()):
            d = top.card_draw_rect(i)
            assert d.x == r.x and d.size == r.size
            if i != top.focus:
                assert d.y == layout.RUNE_CHOICE["card_y"]
        tap(run_game, "escape")
        assert run_game.stack.top is run


def test_cards_arrive_80_ms_apart(run_game):
    from solhvorf.states.rune_choice import CARD_SLIDE_MS
    assert UI["card_stagger_ms"] == 80
    run, top = _choice(run_game)
    seen_full_first = False
    for _ in range(60):
        steps(run_game, 1)
        if top.card_progress(0) == 1 and not seen_full_first:
            seen_full_first = True
            assert top.card_progress(1) < 1
        # Spjald 2 er nákvæmlega 80 ms á eftir spjaldi 1.
        t = top.age_ms
        assert top.card_progress(1) == pytest.approx(
            max(0.0, min(1.0, (t - 80) / CARD_SLIDE_MS)))
    assert seen_full_first


@pytest.mark.parametrize("key,index", [("1", 0), ("2", 1), ("3", 2)])
def test_pick_works_in_first_frame(run_game, key, index):
    run, top = _choice(run_game)
    assert top.card_progress(2) == 0           # hreyfingin er ekki byrjuð
    run_game.step_frame(FIXED_DT, [_key(pygame.KEYDOWN, key)])
    assert run_game.stack.top is run
    assert run.ctx.runes == [OFFER3[index]]


def test_each_card_frame_has_its_rarity_color(run_game):
    run, top = _choice(run_game, settle=40)
    screen = run_game.screen
    for i, rid in enumerate(OFFER3):
        r = top.card_draw_rect(i)
        color = _rgb(RARITY_COLORS[RUNES[rid]["rarity"]])
        assert _rgb(screen.get_at((r.left, r.centery))) == color, rid
        assert _rgb(screen.get_at((r.right - 1, r.centery))) == color, rid


def test_focused_card_is_drawn_higher(run_game):
    run, top = _choice(run_game, settle=40)
    tap(run_game, "d")
    steps(run_game, 20)
    assert top.focus == 1
    rects = [top.card_draw_rect(i) for i in range(3)]
    assert rects[1].y < rects[0].y and rects[1].y < rects[2].y
    screen = run_game.screen
    mighty = _rgb(RARITY_COLORS["mighty"])
    x = rects[1].x + 40
    assert _rgb(screen.get_at((x, rects[1].top))) == mighty
    # Óbreyttu spjöldin standa á card_y.
    assert rects[0].y == rects[2].y == layout.RUNE_CHOICE["card_y"]


def _choice_frame(game, n_steps):
    from solhvorf.states.rune_choice import RuneChoiceState
    state = RuneChoiceState(game)
    state.enter(run=None, offer=list(OFFER3))
    for _ in range(n_steps):
        state.update(FIXED_DT)
    surf = pygame.Surface(WINDOW)
    surf.fill((0, 0, 0))
    state.draw(surf, 0.0)
    return pygame.image.tobytes(surf, "RGB")


def test_cards_pulse_and_are_repeatable(game):
    a = _choice_frame(game, 60)
    b = _choice_frame(game, 90)
    assert a != b                               # bjarminn púlsar
    assert _choice_frame(game, 60) == a         # sama skrefafjöldi → sama mynd


def test_all_18_card_texts_fit_inside_card(game):
    from solhvorf.states.rune_choice import CARD_INNER_INSET, FOOTER_TOP, card_text_lines
    from solhvorf.ui.widgets import PX
    w, h = layout.RUNE_CHOICE["card_size"]
    inner = pygame.Rect(0, 0, w, h).inflate(-2 * (CARD_INNER_INSET + PX),
                                            -2 * (CARD_INNER_INSET + PX))
    rarity_y = layout.RUNE_CHOICE["rarity"]["y"] - layout.RUNE_CHOICE["card_y"]
    assert len(RUNES) == EXPECTED["runes"]
    for rid in RUNES:
        for text, pos, size, _ in card_text_lines(game.assets, rid):
            tw, th = game.assets.font(size).size(text)
            r = pygame.Rect(0, 0, tw, th)
            r.center = pos
            assert inner.contains(r), (rid, text)
            if pos[1] != rarity_y:
                assert r.bottom <= FOOTER_TOP, (rid, text)   # áhrifin ná ekki í fótinn


def test_all_18_merchant_and_pause_texts_fit(game):
    from solhvorf import strings
    from solhvorf.states.merchant import row_rect
    from solhvorf.states.pause import fit_text
    from solhvorf.states.rune_choice import wrap_text
    M = layout.MERCHANT
    font = game.assets.font(M["desc"]["size"])
    name_font = game.assets.font(M["name"]["size"])
    row = row_rect(2)
    price_left = row.right - M["price"]["dx"] - 80          # verð og peningur
    R = layout.PAUSE_RUNES
    panel = pygame.Rect(layout.PAUSE["panel_runes"]["rect"])
    effect_font = game.assets.font(R["effect"]["size"])
    for rid, info in strings.RUNES.items():
        lines = wrap_text(font, info["effect"], M["desc"]["wrap"])
        bottom = M["desc"]["dy"] + (len(lines) - 1) * M["desc"]["line_h"] + font.get_height() // 2
        assert bottom <= row.h, rid
        for line in lines:
            assert row.x + M["desc"]["dx"] + font.size(line)[0] <= price_left, rid
        name = strings.MERCHANT["rune_name"].format(name=info["name"])
        assert row.x + M["name"]["dx"] + name_font.size(name)[0] <= price_left, rid
        max_w = panel.w - R["pad_right"] - R["effect"]["dx"]
        assert effect_font.size(fit_text(effect_font, info["effect"], max_w))[0] <= max_w


# ── Búð ──────────────────────────────────────────
def _merchant(game, silver=45):
    from solhvorf.states.merchant import MerchantState
    run = game.stack.top
    run.ctx.silver = silver
    npc = [p for p in run.props if type(p).__name__ == "Npc"][0]
    run.player.pos = pygame.math.Vector2(npc.pos.x, npc.pos.y + 6)
    run.player.prev_pos = pygame.math.Vector2(run.player.pos)
    tap(game, "e")
    shop = game.stack.top
    assert isinstance(shop, MerchantState)
    return run, shop


def test_merchant_rows_unchanged(run_game):
    from solhvorf.states.merchant import KINDS, row_rect
    assert row_rect(0) == pygame.Rect(252, 162, 776, 120)
    assert len(KINDS) == 3
    assert [row_rect(i).y for i in range(3)] == [162, 300, 438]


def test_unaffordable_row_is_gray(run_game):
    from solhvorf.states.merchant import row_rect
    run, shop = _merchant(run_game, silver=45)
    steps(run_game, 3)
    assert shop.can_buy("flask") and not shop.can_buy("rune")
    gold = _rgb(UI["focus"])
    screen = run_game.screen
    price = layout.MERCHANT["price"]

    def price_box(i):
        r = row_rect(i)
        return pygame.Rect(r.right - price["dx"] - 40, r.centery - 14, 40, 28)

    assert gold in _colors_in(screen, price_box(0))
    assert gold not in _colors_in(screen, price_box(2))
    # Táknið í gráu línunni er drekkt: enginn hreinn rarity-litur í tákninu.
    rc = _rgb(RARITY_COLORS[RUNES[run.merchant_rune]["rarity"]])
    ic = layout.MERCHANT["icon"]
    box = pygame.Rect(row_rect(2).x + ic["dx"], row_rect(2).centery - ic["size"][1] // 2,
                      *ic["size"])
    assert rc not in _colors_in(screen, box)


def test_buy_works_in_first_frame(run_game):
    run, shop = _merchant(run_game, silver=45)
    assert shop.age_ms <= FIXED_DT * 1000 + 1e-6
    tap(run_game, "return")
    assert run.ctx.silver == 25


def test_huldukona_left_of_list_and_not_over_rows(run_game):
    from solhvorf.states.merchant import hulda_rect, row_rect
    run, shop = _merchant(run_game)
    hr = hulda_rect()
    list_rect = pygame.Rect(layout.MERCHANT["list"]["rect"])
    assert hr.right < list_rect.x
    assert hr.w > 64 and hr.h > 96                     # stór mynd
    for i in range(3):
        assert not hr.colliderect(row_rect(i))
    surf = pygame.Surface(WINDOW)
    surf.fill((0, 0, 0))
    shop.draw(surf, 0.0)
    colors = _colors_in(surf, hr, 2)
    assert len(colors) > 6                             # hún er teiknuð (ekki bara dimma)
    blue = _rgb("#3E6FB5")
    assert blue in colors                              # bláklædd


# ── Pása ─────────────────────────────────────────
def test_pause_four_buttons_in_order(run_game):
    from solhvorf import strings
    tap(run_game, "escape")
    pause = run_game.stack.top
    P = strings.PAUSE
    assert [b.label for b in pause.buttons] == [P["resume"], P["settings"], P["abandon"],
                                                P["menu"]]
    assert [b.rect.y for b in pause.buttons] == [250, 314, 378, 442]


def test_pause_rune_list_draws_a_glyph_per_rune(run_game):
    run = run_game.stack.top
    ids = ["sol", "kaun", "vegvisir", "tyr", "bjarkan"]
    for rid in ids:
        run.take_rune(rid)
    tap(run_game, "escape")
    pause = run_game.stack.top
    steps(run_game, 15)
    boxes = pause.rune_glyph_boxes()
    assert len(boxes) == 5
    screen = run_game.screen
    for rid, box in zip(ids, boxes):
        assert _rgb(RARITY_COLORS[RUNES[rid]["rarity"]]) in _colors_in(screen, box), rid


def test_pause_freezes_run_and_esc_closes_immediately(run_game):
    run = run_game.stack.top
    tap(run_game, "escape")
    t = run.time_s
    steps(run_game, 20)
    assert run.time_s == t
    run_game.step_frame(FIXED_DT, [_key(pygame.KEYDOWN, "escape")])
    assert run_game.stack.top is run


def test_pause_esc_in_first_frame(run_game):
    from solhvorf.states.pause import PauseState
    run = run_game.stack.top
    run_game.stack.push(PauseState(run_game), run=run)
    run_game.step_frame(FIXED_DT, [_key(pygame.KEYDOWN, "escape")])
    assert run_game.stack.top is run


# ── draw_glyph óbreytt ───────────────────────────
def _old_draw_glyph(surf, rune_id, rect, color, width=2, unit=None):
    """draw_glyph eins og það var fyrir P15 (afritað óbreytt)."""
    rect = pygame.Rect(rect)
    if unit is None:
        unit = min(rect.w / 4, rect.h / 6)
    gw, gh = 4 * unit, 6 * unit
    ox = rect.x + (rect.w - gw) / 2
    oy = rect.y + (rect.h - gh) / 2
    color = pygame.Color(color)
    old_clip = surf.get_clip()
    surf.set_clip(rect.clip(old_clip))
    try:
        for x1, y1, x2, y2 in RUNE_GLYPHS[rune_id]:
            pygame.draw.line(surf, color, (ox + x1 * unit, oy + y1 * unit),
                             (ox + x2 * unit, oy + y2 * unit), width)
    finally:
        surf.set_clip(old_clip)
    return pygame.Rect(round(ox), round(oy), round(gw), round(gh))


@pytest.mark.parametrize("rect,width,unit", [((3, 5, 24, 32), 2, None),
                                             ((10, 10, 100, 140), 4, 20),
                                             ((0, 0, 72, 96), 3, None)])
def test_draw_glyph_defaults_byte_identical(rect, width, unit):
    from solhvorf.ui.glyphs import draw_glyph
    for rid in RUNES:
        color = RARITY_COLORS[RUNES[rid]["rarity"]]
        a = pygame.Surface((140, 170))
        b = pygame.Surface((140, 170))
        a.fill((12, 14, 29))
        b.fill((12, 14, 29))
        ra = draw_glyph(a, rid, rect, color, width, unit=unit)
        rb = _old_draw_glyph(b, rid, rect, color, width, unit=unit)
        assert ra == rb
        assert pygame.image.tobytes(a, "RGB") == pygame.image.tobytes(b, "RGB"), rid
    a = pygame.Surface((60, 60))
    b = pygame.Surface((60, 60))
    draw_glyph(a, "fe", (0, 0, 40, 60), "#FFFFFF")
    _old_draw_glyph(b, "fe", (0, 0, 40, 60), "#FFFFFF")
    assert pygame.image.tobytes(a, "RGB") == pygame.image.tobytes(b, "RGB")


# ── Afköst: engin ný mynd per ramma í kyrrstöðu, < 3 ms ──
class _Counter:
    def __init__(self, monkeypatch, game):
        self.n = 0
        counter = self
        real = pygame.Surface

        class CountingSurface(real):
            def __init__(self, *a, **k):
                counter.n += 1
                super().__init__(*a, **k)

        monkeypatch.setattr(pygame, "Surface", CountingSurface)
        for name in ("scale", "smoothscale", "rotate", "rotozoom", "flip",
                     "scale_by", "smoothscale_by"):
            fn = getattr(pygame.transform, name, None)
            if fn is not None:
                monkeypatch.setattr(pygame.transform, name, self._wrap(fn))
        assets = game.assets
        orig_font = assets.font

        class FontProxy:
            def __init__(self, f):
                self._f = f

            def render(self, *a, **k):
                counter.n += 1
                return self._f.render(*a, **k)

            def __getattr__(self, name):
                return getattr(self._f, name)

        proxies = {}

        def font(size):
            if size not in proxies:
                proxies[size] = FontProxy(orig_font(size))
            return proxies[size]

        monkeypatch.setattr(assets, "font", font)

    def _wrap(self, fn):
        def wrapped(*a, **k):
            self.n += 1
            return fn(*a, **k)
        return wrapped


def _settled_states(run_game):
    from solhvorf.states.merchant import MerchantState
    from solhvorf.states.pause import PauseState
    from solhvorf.states.rune_choice import RuneChoiceState
    run = run_game.stack.top
    for rid in ("sol", "kaun", "vegvisir"):
        run.take_rune(rid)
    run.merchant_rune = "tyr"
    states = []
    for cls, kwargs in ((RuneChoiceState, dict(run=run, offer=list(OFFER3))),
                        (MerchantState, dict(run=run)),
                        (PauseState, dict(run=run))):
        s = cls(run_game)
        s.enter(**kwargs)
        for _ in range(60):
            s.update(FIXED_DT)
        states.append(s)
    return states


def test_no_new_surface_per_frame_when_still(run_game, monkeypatch):
    states = _settled_states(run_game)
    surf = pygame.Surface(WINDOW)
    counter = _Counter(monkeypatch, run_game)
    for s in states:
        s.draw(surf, 0.0)                        # cache fyllt
        s.draw(surf, 0.0)
    for s in states:
        before = counter.n
        for _ in range(3):
            s.update(FIXED_DT)
            s.draw(surf, 0.0)
        assert counter.n == before, type(s).__name__
    # Teljarinn virkar: innkoma spjalda (snúningur) býr til myndir.
    from solhvorf.states.rune_choice import RuneChoiceState
    fresh = RuneChoiceState(run_game)
    fresh.enter(run=None, offer=list(OFFER3))
    fresh.update(FIXED_DT * 3)
    before = counter.n
    fresh.draw(surf, 0.0)
    assert counter.n > before


def test_draw_time_under_3_ms(run_game):
    states = _settled_states(run_game)
    surf = run_game.screen
    for s in states:
        s.draw(surf, 0.0)
        best = float("inf")
        for _ in range(3):
            t0 = time.perf_counter()
            s.draw(surf, 0.0)
            best = min(best, (time.perf_counter() - t0) * 1000.0)
        assert best < FRAME_BUDGET_MS, (type(s).__name__, best)
