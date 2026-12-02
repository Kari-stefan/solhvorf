"""test_v41_saga.py (v3 · V41): saga í myndum, skipti og endir.

Viðmið pakkalýsingarinnar (PLAN-V3.md, V41): upphafsatriðið (aðeins fyrsta sinn með
`game.gating`, sleppt með takka, smelli eða hnappi stýripinna, textarnir), iris og spjald
milli hæða (tímalína, aðeins teikning: sama atburðarás í `--smoke`), iris á lampann við
dauða, mynd þess sem drap á Game over, sólarupprásin ein á skjánum og yfirlitið í hægri
þriðjungi, REVEAL_VICTORY, 120 ms rennsli milli valmynda og engar nýjar Surface í hverjum
ramma.

Krókarnir í `render/fx.py` (PostFX.start_fade/fade_out með iris, card og slide) eru
kóðabútur V41 sem samsetningin setur inn (V46 á skrána í bylgju 9). Fixture-ið `hooks`
setur sömu króka inn með monkeypatch ef þeir eru ekki komnir, svo prófin keyri bæði fyrir
og eftir samsetningu; eftir samsetningu gerir það ekkert.
"""

import math

import pygame
import pytest

from solhvorf import strings
from solhvorf.config import FIXED_DT, TIMING, UI, WINDOW, WORLD
from solhvorf.render import transitions
from solhvorf.states.base import GameState

MS = FIXED_DT * 1000.0


# ── Hjálp ─────────────────────────────────────────
def _install_hooks(monkeypatch):
    """Krókar kóðabútsins í PostFX (render/fx.py), settir inn með monkeypatch ef þá vantar.
    Skilar True ef þeir voru settir inn hér."""
    from solhvorf.render import fx as fxmod
    P = fxmod.PostFX
    if transitions._accepts(P.start_fade, "iris"):
        return False
    o_start, o_out, o_draw, o_update, o_clear = (P.start_fade, P.fade_out, P.draw,
                                                 P.update, P.clear)

    def start_fade(self, snapshot, ms, iris=None, card=None, slide=None):
        o_start(self, snapshot, ms)
        if ms > 0:
            self._transition = transitions.make(ms, iris=iris, card=card, slide=slide)

    def fade_out(self, ms, iris=None):
        o_out(self, ms)
        self._out_iris = iris

    def draw(self, surf):
        tr = getattr(self, "_transition", None) if self.fading else None
        oi = getattr(self, "_out_iris", None) if self._out_active else None
        saved = None
        if tr is not None:
            saved, self._fade_ms = self._fade_ms, 0.0
        if oi is not None:
            self._out_active = False
        try:
            o_draw(self, surf)
        finally:
            if saved is not None:
                self._fade_ms = saved
            if oi is not None:
                self._out_active = True
        if tr is not None:
            tr.draw(surf, self._fade_snapshot, self._fade_t)
        if oi is not None:
            transitions.draw_death_iris(surf, oi, self.fade_out_alpha())

    def update(self, dt):
        o_update(self, dt)
        if not self.fading:
            self._transition = None

    def clear(self):
        o_clear(self)
        self._transition = None
        self._out_iris = None

    for name, fn in (("start_fade", start_fade), ("fade_out", fade_out), ("draw", draw),
                     ("update", update), ("clear", clear)):
        monkeypatch.setattr(P, name, fn)
    return True


@pytest.fixture
def hooks(monkeypatch):
    transitions._SIG_CACHE.clear()
    yield _install_hooks(monkeypatch)
    transitions._SIG_CACHE.clear()


def _game(gating=None):
    from solhvorf.game import Game
    return Game(headless=True, audio=False, save_path=None, gating=gating)


@pytest.fixture
def game():
    g = _game()
    yield g
    g.close()


def _steps(game, n, draw=True):
    for _ in range(n):
        if draw:
            game.step_frame(FIXED_DT, [])
        else:
            game.advance_logic([])


def _n(ms):
    return int(math.ceil(ms / MS))


def _gray():
    s = pygame.Surface(WINDOW)
    s.fill((100, 100, 100))
    return s


def _key(name, down=True):
    return pygame.event.Event(pygame.KEYDOWN if down else pygame.KEYUP,
                              key=pygame.key.key_code(name), mod=0, unicode="", scancode=0)


def _boot(game):
    from solhvorf.states.boot import BootState
    boot = BootState(game)
    game.stack.switch(boot)
    for _ in range(400):
        if boot.done:
            break
        game.advance_logic([])
    assert boot.done
    return boot


def _run(game, **kw):
    from solhvorf.states.run import RunState
    run = RunState(game)
    game.stack.switch(run, seed=WORLD["fallback_seed"], **kw)
    _steps(game, 2)
    return run


# ── Upphafsatriðið ────────────────────────────────
def test_intro_only_first_run_with_gating():
    from solhvorf.states.intro import TOTAL_MS, IntroState
    from solhvorf.states.main_menu import MainMenuState
    g = _game(gating=True)
    try:
        assert g.save_data["stats"]["runs_started"] == 0
        _boot(g)
        intro = g.stack.top
        assert isinstance(intro, IntroState)
        _steps(g, _n(TOTAL_MS) - 3, draw=False)
        assert g.stack.top is intro                 # enn í atriðinu rétt fyrir 14 s
        _steps(g, 4, draw=False)
        assert isinstance(g.stack.top, MainMenuState)
        assert intro.cache_size() == 0              # myndirnar losnuðu
    finally:
        g.close()
    # Run hafið áður: beint í aðalvalmyndina
    g = _game(gating=True)
    try:
        g.save_data["stats"]["runs_started"] = 1
        _boot(g)
        assert isinstance(g.stack.top, MainMenuState)
    finally:
        g.close()
    # Án gating (headless, --smoke, próf): beint í aðalvalmyndina
    g = _game()
    try:
        assert g.gating is False
        _boot(g)
        assert isinstance(g.stack.top, MainMenuState)
        assert len(g.stack.top.buttons) == 5
    finally:
        g.close()


@pytest.mark.parametrize("how", ["key", "click", "pad"])
def test_intro_any_key_or_click_skips(how):
    from solhvorf.states.intro import IntroState
    from solhvorf.states.main_menu import MainMenuState
    g = _game(gating=True)
    try:
        intro = IntroState(g)
        g.stack.switch(intro)
        _steps(g, 30)
        assert g.stack.top is intro
        if how == "key":
            ev = _key("x")
        elif how == "click":
            ev = pygame.event.Event(pygame.MOUSEBUTTONDOWN, pos=(640, 360), button=1)
        else:
            ev = pygame.event.Event(pygame.CONTROLLERBUTTONDOWN, button=0, instance_id=0)
        g.step_frame(FIXED_DT, [ev])
        assert isinstance(g.stack.top, MainMenuState)
        assert intro.cache_size() == 0
    finally:
        g.close()


def test_intro_texts(game):
    from solhvorf.states.intro import IMAGE_MS, TEXT_Y, IntroState, texts
    t = texts()
    assert len(t) == 4
    assert t[:3] == list(strings.STORY[:3])
    assert t[0] == "Á lengstu nótt ársins kom sólin ekki upp."
    assert t[1] == "Grýla bar hana heim í pokanum sínum."
    assert t[2] == "Þú átt síðasta lampann sem logar enn."
    assert t[3] == "Farðu niður og sæktu hana."
    font = game.assets.pixel_font("stort", 2)
    assert all(font.size(line)[0] <= WINDOW[0] - 64 for line in t)
    intro = IntroState(game)
    game.stack.switch(intro)
    seen = []
    for i in range(4):
        intro.elapsed_ms = i * IMAGE_MS + IMAGE_MS / 2
        surf = pygame.Surface(WINDOW)
        intro.draw(surf, 0.0)
        row = pygame.image.tobytes(surf.subsurface((0, TEXT_Y - 12, WINDOW[0], 24)), "RGB")
        seen.append(row)
        ink = tuple(pygame.Color(UI["text"]))[:3]
        text_px = sum(1 for x in range(200, 1080, 2) for y in range(TEXT_Y - 10, TEXT_Y + 10, 2)
                      if tuple(surf.get_at((x, y)))[:3] == ink)
        assert text_px > 10, i
    assert len(set(seen)) == 4                      # fjórar ólíkar myndir og textar


def test_intro_dither_through_black():
    from solhvorf.states.intro import IMAGE_MS, SWAP_MS, dither_level, image_index
    assert dither_level(0) == 0 and dither_level(IMAGE_MS / 2) == 0
    b = IMAGE_MS
    levels = [dither_level(b - SWAP_MS / 2 + t) for t in range(0, SWAP_MS, 10)]
    assert max(levels) == 4 and set(levels) <= {1, 2, 3, 4}
    assert image_index(b - 1) == 0 and image_index(b) == 1 and image_index(10 ** 6) == 3


# ── Milli hæða ────────────────────────────────────
def test_stairs_iris_card_timeline(game, hooks):
    run = _run(game)
    old_point = transitions.player_point(run)()
    run._do_next_floor()
    assert run.ctx.biome_index == 2
    fx = game.fx
    assert fx.fading and fx._fade_ms == TIMING["stair_fade_ms"]
    tr = fx._transition
    assert tr is not None and tr.card == (2, "is")
    assert tr.close_pos == old_point
    # 150 ms: iris hálfluktur (horn svört, Sunna sést á gömlu myndinni)
    _steps(game, _n(150) - 1)
    assert tr.phase(fx._fade_t) == "close"
    s = _gray()
    fx.draw(s)
    assert tuple(s.get_at((2, 2)))[:3] == (0, 0, 0)
    assert tuple(s.get_at((WINDOW[0] - 3, WINDOW[1] - 3)))[:3] == (0, 0, 0)
    assert tuple(s.get_at(old_point))[:3] == tuple(fx._fade_snapshot.get_at(old_point))[:3]
    t_card = run.time_s
    # 700 ms: spjaldið á svörtu, textapixlar í miðjunni
    _steps(game, _n(700) - _n(150))
    assert tr.phase(fx._fade_t) == "card"
    s = _gray()
    fx.draw(s)
    assert tuple(s.get_at((4, 4)))[:3] == (0, 0, 0)
    cx, cy = WINDOW[0] // 2, WINDOW[1] // 2
    lit = sum(1 for x in range(cx - 200, cx + 200, 2) for y in range(cy - 80, cy + 80, 2)
              if s.get_at((x, y))[:3] != (0, 0, 0))
    assert lit > 200
    assert run.time_s > t_card                      # rökfræðin bíður ekki
    _steps(game, _n(1000) - _n(700))
    assert run.time_s > t_card
    # 1500 ms: ekkert spjald (og ekkert svart): fx teiknar ekkert
    _steps(game, _n(1500) - _n(1000))
    assert fx.fading
    s = _gray()
    fx.draw(s)
    assert pygame.transform.average_color(s)[:3] == (100, 100, 100)
    _steps(game, _n(200))
    assert not fx.fading
    assert getattr(fx, "_transition", None) is None
    assert not transitions.mask_allocated()


def test_card_texts_and_width():
    from solhvorf.ui.pixelfont import PixelFont
    assert transitions.card_texts(2, "is") == ("2. hæð", "ÍSHELLAR", "Kuldinn étur ljósið.")
    assert transitions.card_texts(1, "hraun")[2] == "Hraunið man enn eldinn."
    assert transitions.card_texts(3, "hellir")[1:] == ("GRÝLUHELLIR", "Hér býr hún.")
    for n, b in ((1, "hraun"), (2, "is"), (3, "hellir")):
        img = transitions.build_card(n, b)
        assert img.get_width() <= WINDOW[0] and img.get_height() <= WINDOW[1]
    assert PixelFont("stort", 6).size("GRÝLUHELLIR")[0] < WINDOW[0]


def _event_log(monkeypatch, card):
    from solhvorf.core.events import EventBus
    from solhvorf.game import Game
    from solhvorf.states.run import RunState
    log, cards = [], []
    orig = EventBus.emit

    def emit(self, event, **data):
        log.append(event)
        return orig(self, event, **data)

    monkeypatch.setattr(EventBus, "emit", emit)
    if not card:
        monkeypatch.setattr(RunState, "floor_card", lambda self: None)
        monkeypatch.setattr(transitions, "player_point", lambda run: None)
    real_fade = transitions.fade

    def fade(game, ms, iris=None, card=None):
        cards.append(card)
        return real_fade(game, ms, iris=iris, card=card)

    monkeypatch.setattr(transitions, "fade", fade)
    g = Game(headless=True, audio=False, save_path=None)
    code = g.run(smoke_steps=1800)
    stats = dict(g.smoke_stats)
    monkeypatch.undo()
    return code, log, stats, cards


def test_card_does_not_change_events(monkeypatch):
    transitions._SIG_CACHE.clear()
    _install_hooks(monkeypatch)
    code_a, log_a, stats_a, cards_a = _event_log(monkeypatch, card=True)
    transitions._SIG_CACHE.clear()
    _install_hooks(monkeypatch)
    code_b, log_b, stats_b, cards_b = _event_log(monkeypatch, card=False)
    transitions._SIG_CACHE.clear()
    assert code_a == code_b == 0
    assert any(c is not None for c in cards_a)       # stiginn var genginn með spjaldi
    assert all(c is None for c in cards_b)
    assert log_a == log_b
    assert stats_a == stats_b


# ── Dauði ─────────────────────────────────────────
def test_death_iris_on_lamp(game, hooks):
    run = _run(game)
    run.player.take_damage(1000, "lava")
    _steps(game, 1)
    lamp = transitions.lamp_point(run)
    _steps(game, _n(1000) - 1)
    a = run.fx.fade_out_alpha()
    assert 150 < a < 200
    s = _gray()
    run.fx.draw(s)
    r = transitions.death_radius(a)
    assert 200 < r < 320
    lx, ly = lamp
    # svart utan hrings
    for dx, dy in ((r + 8, 0), (-r - 8, 0), (0, r + 8), (0, -r - 8)):
        x, y = lx + dx, ly + dy
        if 0 <= x < WINDOW[0] and 0 <= y < WINDOW[1]:
            assert tuple(s.get_at((x, y)))[:3] == (0, 0, 0)
    assert tuple(s.get_at((2, 2)))[:3] == (0, 0, 0)
    # miðja hringsins ±2 px frá lampanum
    row = [x for x in range(WINDOW[0]) if tuple(s.get_at((x, ly)))[:3] == (100, 100, 100)]
    col = [y for y in range(WINDOW[1]) if tuple(s.get_at((lx, y)))[:3] == (100, 100, 100)]
    assert row and col

    def center(span, limit):
        lo, hi = span[0], span[-1]
        if lo > 0 and hi < limit - 1:
            return (lo + hi) / 2                    # allur hringurinn á skjánum
        return lo + r if lo > 0 else hi - r         # skjábrúnin klippir aðra hliðina

    assert abs(center(row, WINDOW[0]) - lx) <= 2
    assert abs(center(col, WINDOW[1]) - ly) <= 2
    # sama alpha-ferli og áður: alsvart við 1500 ms
    _steps(game, _n(1500) - _n(1000) + 2)
    assert run.fx.fade_out_alpha() == 255


def test_death_iris_radius_formula():
    assert transitions.death_radius(0) == 760
    assert transitions.death_radius(255) == 0
    for a in range(0, 256, 15):
        r = transitions.death_radius(a)
        assert r % 2 == 0 and abs(r - (1 - a / 255) * 760) <= 2


# ── Game over: mynd þess sem drap ─────────────────
def _over(game, killed_by):
    from solhvorf.states.game_over import GameOverState
    over = GameOverState(game)
    game.stack.switch(over, summary={"result": "death", "biome_index": 1, "biome": "hraun",
                                     "time_s": 125.0, "kills": 12, "damage_dealt": 340,
                                     "runes": [], "silver": 131, "seed": 42,
                                     "killed_by": killed_by})
    return over


@pytest.mark.parametrize("killer", ["draugur", "natttroll", "lava"])
def test_killer_sprite(game, killer):
    over = _over(game, killer)
    if killer == "lava":
        assert over.killer_sprite() is None and over.killer_rect() is None
        return
    assert over.killer_sprite() == killer
    rect = over.killer_rect()
    assert rect is not None and rect.w <= 48 and rect.h <= 48
    _steps(game, 140)
    surf = pygame.Surface(WINDOW)
    over.draw(surf, 0.5)
    bg = pygame.Color("#0B0C12")
    assert any(surf.get_at((x, y)) != bg for x in range(rect.left, rect.right, 2)
               for y in range(rect.top, rect.bottom, 2))
    over.exit()
    assert over._killer is None


def test_killer_sprite_every_source():
    from solhvorf import config
    from solhvorf.states.game_over import killer_sprite_name
    for eid in list(config.ENEMIES) + list(config.BOSSES):
        assert killer_sprite_name(eid) == eid, eid
    for vid, spec in config.ELITE_VARIANTS.items():
        name = killer_sprite_name(vid)
        assert name in (vid, spec.get("base")), vid
    assert killer_sprite_name("mori") == "draugur"
    assert killer_sprite_name("leppaludi") == "leppaludi"
    for hazard in (None, "", "lava", "dropasteinn", "glodagos", "xyz"):
        assert killer_sprite_name(hazard) is None


# ── V41 (samsetning) ── orsakarlína: nafn Elite-afbrigðis (Leppalúði)
def test_cause_line_names_leppaludi(game):
    over = _over(game, "leppaludi")
    assert "Leppalúði" in over.cause_text()
    over.exit()


# ── Sigur ─────────────────────────────────────────
def _victory(game):
    from solhvorf.states.victory import VictoryState
    v = VictoryState(game)
    game.stack.switch(v, summary={"result": "victory", "biome_index": 3, "biome": "hellir",
                                  "time_s": 125.0, "kills": 12, "damage_dealt": 340,
                                  "runes": [], "silver": 131, "seed": 42})
    return v


def _bg_and_full(v):
    a = pygame.Surface(WINDOW)
    v.draw_background(a)
    b = pygame.Surface(WINDOW)
    v.draw(b, 0.5)
    return a, b


def _diff_box(a, b, y_max=610):
    """(x0, y0, x1, y1) pixla sem eru ólíkir (y < y_max), eða None."""
    pa = pygame.PixelArray(a)
    pb = pygame.PixelArray(b)
    box = None
    try:
        for x in range(0, WINDOW[0], 2):
            ca, cb = pa[x], pb[x]
            for y in range(0, y_max, 2):
                if ca[y] != cb[y]:
                    if box is None:
                        box = [x, y, x, y]
                    else:
                        box = [min(box[0], x), min(box[1], y), max(box[2], x), max(box[3], y)]
    finally:
        pa.close()
        pb.close()
    return box


def test_victory_sun_alone_then_panel_right(game):
    from solhvorf.ui.layout import VICTORY_SUMMARY
    v = _victory(game)
    x0, y0, w, h = VICTORY_SUMMARY["rect"]
    assert (x0, y0, x0 + w, y0 + h) == (853, 140, 1253, 600)
    # Fyrstu 4 s: aðeins himinn, sól, landslag og fólk (allur skjárinn)
    for target in (0, 1000, 2500, 3950):
        _steps(game, _n(target) - _n(v.anim_ms) if target else 0)
        a, b = _bg_and_full(v)
        assert pygame.image.tobytes(a, "RGB") == pygame.image.tobytes(b, "RGB"), target
    # Á leiðinni inn: allt hægra megin við lokastaðinn
    _steps(game, _n(4150) - _n(v.anim_ms))
    assert v.summary_dx() > 0
    a, b = _bg_and_full(v)
    box = _diff_box(a, b)
    assert box is None or box[0] >= 853 + v.summary_dx() - 2
    # Allt komið (7000 ms): innan rammans x 853–1253, y 140–600 (hnapparnir neðar)
    _steps(game, _n(7000) - _n(v.anim_ms))
    assert v.summary_dx() == 0
    a, b = _bg_and_full(v)
    box = _diff_box(a, b)
    assert box is not None
    assert box[0] >= 853 and box[2] <= 1253 and box[1] >= 140 and box[3] <= 600, box


def test_reveal_victory_table():
    from solhvorf.states.victory import PEOPLE_SCALE, REVEAL_VICTORY, SUNRISE_MS
    assert REVEAL_VICTORY["title"] == (4000, 300)
    assert REVEAL_VICTORY["cause"] == (4100, 300)
    assert REVEAL_VICTORY["panel"] == (4000, 280)
    assert REVEAL_VICTORY["rows"] == (4300, 170, 280)
    assert REVEAL_VICTORY["silver"] == (5500, 900)
    assert REVEAL_VICTORY["buttons"] == (5800, 100, 300)
    assert SUNRISE_MS == 4000 and PEOPLE_SCALE == 4
    start, gap, length = REVEAL_VICTORY["rows"]
    assert start + 4 * gap + length <= 7000
    assert sum(REVEAL_VICTORY["silver"]) <= 7000


# ── Rennsli milli valmynda ────────────────────────
def test_menu_slide_120_ms(game, hooks):
    from solhvorf.states.main_menu import MainMenuState
    assert transitions.UI_SLIDE_MS == 120
    game.stack.switch(MainMenuState(game))
    _steps(game, 2)
    old = game.screen.copy()
    transitions.slide(game, 1)
    fx = game.fx
    assert fx.fading and fx._fade_ms == 120
    tr = fx._transition
    assert tr is not None and tr.slide == 1
    # 60 ms: gamla myndin hálf runnin út til vinstri, í 2 px þrepum
    fx._fade_t = 60.0
    s = _gray()
    fx.draw(s)
    dx = tr.slide_dx(60.0, WINDOW[0])
    assert dx < 0 and dx % 2 == 0 and -WINDOW[0] < dx
    assert tuple(s.get_at((10, 300)))[:3] == tuple(old.get_at((10 - dx, 300)))[:3]
    assert tuple(s.get_at((WINDOW[0] - 4, 300)))[:3] == (100, 100, 100)
    # eftir 120 ms: ekkert (lifandi myndin ein)
    fx._fade_t = 121.0
    s = _gray()
    fx.draw(s)
    assert pygame.transform.average_color(s)[:3] == (100, 100, 100)
    fx.update(0.2)
    assert not fx.fading


def test_slide_used_by_menus(game, monkeypatch):
    from solhvorf.states.main_menu import MainMenuState
    calls = []
    monkeypatch.setattr(transitions, "slide", lambda g, d=1: calls.append(d))
    over = _over(game, "draugur")
    over._to_menu()
    assert calls == [-1] and isinstance(game.stack.top, MainMenuState)
    _boot(game)
    assert calls == [-1, 1] and isinstance(game.stack.top, MainMenuState)


def test_fallbacks_without_hooks(game, monkeypatch):
    """Án krókanna (gamla undirskriftin) falla hjálparföllin á venjulegt fade."""
    from solhvorf.render import fx as fxmod
    calls = []

    class OldFx:
        fading = False

        def start_fade(self, snapshot, ms):
            calls.append(("start", ms))

        def fade_out(self, ms):
            calls.append(("out", ms))

    monkeypatch.setattr(game, "fx", OldFx())
    monkeypatch.setattr(game, "fade", lambda ms=250: calls.append(("fade", ms)))
    monkeypatch.setattr(game, "slide", None)     # samsetning: Game.slide (bútur 2) ekki til
    transitions._SIG_CACHE.clear()
    transitions.fade(game, 800, iris=(1, 2), card=(2, "is"))
    transitions.slide(game, -1)
    transitions.fade_out(game.fx, 1500, iris=(3, 4))
    transitions._SIG_CACHE.clear()
    assert calls == [("fade", 800), ("fade", 250), ("out", 1500)]
    assert fxmod.PostFX is not None


# ── Afköst og minni ───────────────────────────────
def test_no_new_surfaces_intro_and_card(game, hooks, monkeypatch):
    from solhvorf.states.intro import IMAGE_MS, IntroState
    intro = IntroState(game)
    game.stack.switch(intro)
    surf = pygame.Surface(WINDOW)
    real = pygame.Surface

    def boom(*a, **k):
        raise AssertionError("ný Surface í teikningu")

    for idx in range(4):
        intro.elapsed_ms = idx * IMAGE_MS + 400
        for _ in range(3):                          # upphitun: myndin í cache
            intro.draw(surf, 0.0)
        monkeypatch.setattr(pygame, "Surface", boom)
        for _ in range(20):
            intro.elapsed_ms += MS
            intro.draw(surf, 0.0)
        monkeypatch.setattr(pygame, "Surface", real)
    # dither-skiptin: maskinn forúthlutaður, sama þrep endurteiknar ekki
    intro.elapsed_ms = IMAGE_MS - 10
    intro.draw(surf, 0.0)
    monkeypatch.setattr(pygame, "Surface", boom)
    intro.draw(surf, 0.0)
    monkeypatch.setattr(pygame, "Surface", real)
    intro.exit()
    assert intro.cache_size() == 0
    # Spjaldið og iris milli hæða (aðeins teikning PostFX: krókarnir og Transition)
    run = _run(game)
    run._do_next_floor()
    fx = game.fx
    fx._fade_t = 100.0
    fx.draw(surf)                                   # upphitun: maskinn til
    fx._fade_t = 400.0
    fx.draw(surf)                                   # spjaldið smíðað (einu sinni)
    monkeypatch.setattr(pygame, "Surface", boom)
    for t in range(100, 1400, 17):                  # iris lokast, spjald, iris opnast
        fx._fade_t = float(t)
        fx.draw(surf)
    monkeypatch.setattr(pygame, "Surface", real)
    assert fx.fading
    game.stack.switch(GameState(game))              # runið hættir: maskinn losnar
    assert not transitions.mask_allocated()
