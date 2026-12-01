# tests/test_p26_perf.py: P26 · afköst (áfangi 2). Engar tímamælingar (vélarháðar):
# varnarpróf á því sem veldur hægagangi. (a) engin ný Surface í stöðugum bardaga eftir
# upphitun, í hverri viðbót; (b) helstu cache hafa þak og vaxa ekki umfram það;
# (c) viðbætur sem eiga ekki við teikna ekkert og bæta engum ljósum við.
import collections

import pygame
import pytest
from pygame.math import Vector2

from solhvorf import addons
from solhvorf.addons import addon_name
from solhvorf.config import FIXED_DT, VIEW, WINDOW

from expected_counts import EXPECTED

pytestmark = pytest.mark.slow

WARMUP = 600
STEADY = 300
# Viðbætur sem úthluta við ATBURÐ (ekki í hverjum ramma) og fá því þak, ekki núll:
# decals: strigi af nýrri stærð (fletir eru endurnýttir eftir stærð, P26);
# show_natttroll: mynd hvers nýs grjóts (seed per grjót) og skuggi af nýrri stærð;
# show_gryla: reykhnoðrar af nýjum (stærð, lit í 8-þrepum) fara í cache í fyrsta sinn.
EVENT_ALLOC_MAX = {"decals": 30, "show_natttroll": 30, "show_gryla": 30}
DRAW_FUNCS = ("line", "lines", "circle", "rect", "ellipse", "polygon", "arc", "aaline",
              "aalines")
SURFACE_METHODS = ("blit", "blits", "fblits", "fill", "set_at", "scroll", "copy",
                   "subsurface")


@pytest.fixture(autouse=True)
def _reset_select():
    addons.select(None)
    yield
    addons.select(None)


def _base():
    from solhvorf.scenes import base
    return base


def new_game():
    from solhvorf.game import Game
    return Game(headless=True, save_path=None, audio=False)


# ── Fastar atburðarásir (sama og build/p26/profile.py, styttar) ──
def _key(t, name):
    return pygame.event.Event(t, key=pygame.key.key_code(name), mod=0, unicode="",
                              scancode=0)


def bot_events(game, run, i, attack=True):
    """Gengur í ferning (30 skref í hverja átt) og slær á 10 skrefa fresti."""
    base = _base()
    dirs = ("d", "s", "a", "w")
    ev = []
    k = (i // 30) % 4
    if i % 30 == 0:
        if i > 0:
            ev.append(_key(pygame.KEYUP, dirs[(k - 1) % 4]))
        ev.append(_key(pygame.KEYDOWN, dirs[k]))
    if attack and i % 10 == 0:
        p = run.player.pos
        alive = [e for e in run.enemies if e.alive]
        tgt = min(alive, key=lambda e: (e.pos - p).length_squared()) if alive else None
        base.aim(game, run, tgt.pos if tgt is not None else p + Vector2(30, 0))
        ev.append(pygame.event.Event(pygame.MOUSEBUTTONDOWN, pos=game.input.mouse_pos,
                                     button=1))
    elif attack and i % 10 == 1:
        ev.append(pygame.event.Event(pygame.MOUSEBUTTONUP, pos=game.input.mouse_pos,
                                     button=1))
    return ev


def mood_fight(game, biome, mood_id, weapon, ids):
    """Bardagi með brag; óvinir með mikið líf (stöðugur bardagi, engin ný bylgja)."""
    base = _base()
    room_index = {1: base.FIGHT_ROOM_B1, 2: base.FIGHT_ROOM_B2, 3: base.FIGHT_ROOM_B3}[biome]
    base.veteran(game)
    run = base.new_run(game, biome=biome, weapon=weapon)
    room = base.room_of(run, "combat", index=room_index)
    run.addons.get("moods").force(room, mood_id)
    for b in base.braziers_in(run, room):
        if not b.lit:
            b.ignite()
    director = base.begin_fight(game, run, room)
    base.protect(run, oil=85)
    c = Vector2(room.center_px())
    for k, eid in enumerate(ids):
        off = Vector2(70, 0).rotate(k * 360 / len(ids))
        e = base.add_enemy(run, eid, c + off, room=room, director=director)
        e.hp = 10 ** 6
    return run


def boss_fight(game, biome, weapon):
    """Boss-bardagi sem helst í sama fasa (lífið helst; Sunna slær samt)."""
    base = _base()
    run, boss = base.boss_hall(game, biome=biome, weapon=weapon)
    for b in run.hall_braziers()[:2]:
        b.ignite()
    hp = boss.hp

    def keep():
        if run.boss is not None and run.boss.alive:
            run.boss.hp = max(run.boss.hp, hp)
    run.p26_keep = keep
    return run


def boli_fylgja(game):
    from solhvorf.scenes import p22_boli as pb
    from solhvorf.scenes.p20_staves import HUD_STAVES
    base = _base()
    run, addon, hide = pb._hide_room(game)
    b = pb._summon(game, run, addon, hide)
    c = Vector2(hide.room.center_px())
    if b is not None:
        pb._drive_serpentine(game, run, b, c, 140)
    base.put_player(run, c + Vector2(-60, 0))
    run.addons.get("fylgja").summon("run", run.player.pos + Vector2(-14, 8))
    staves = run.addons.get("staves")
    for sid in HUD_STAVES:
        staves.take(sid)
    return run


SCENARIOS = {
    "hraun": lambda g: mood_fight(g, 1, "hrun", "atgeir",
                                  ("draugur", "draugur", "tilberi", "utilegumadur")),
    "is": lambda g: mood_fight(g, 2, "skafrenningur", "sax", ("skoffin", "nykur", "skotta")),
    "hellir": lambda g: mood_fight(g, 3, "glodagos", "stafur",
                                   ("stufur", "stufur", "hurdaskellir", "ketkrokur")),
    "natttroll": lambda g: boss_fight(g, 1, "atgeir"),
    "jolakottur": lambda g: boss_fight(g, 2, "sax"),
    "gryla": lambda g: boss_fight(g, 3, "stafur"),
    "boli": boli_fylgja,
}


def play(game, run, frames, start=0):
    base = _base()
    keep = getattr(run, "p26_keep", None)
    for i in range(start, start + frames):
        base.protect(run)
        if keep is not None:
            keep()
        game.accumulator = 0.0
        game.step_frame(FIXED_DT, bot_events(game, run, i))


# ── Njósnir ──────────────────────────────────────────
class AllocSpy:
    """Telur nýjar Surface (smiður, transform án dest, image.from*) per viðbót: hver krókur
    í AddonHost er vafinn svo vitað sé hvaða viðbót er að verki."""

    def __init__(self, monkeypatch, run):
        self.current = None
        self.counts = collections.Counter()
        spy = self
        Real = pygame.Surface

        class Counted(Real):
            def __init__(self, *a, **k):
                spy._hit()
                super().__init__(*a, **k)

            def copy(self):
                spy._hit()
                return super().copy()

        monkeypatch.setattr(pygame, "Surface", Counted)
        for name in ("scale", "smoothscale", "scale_by", "smoothscale_by"):
            self._wrap_dest(monkeypatch, pygame.transform, name)
        for name in ("rotate", "rotozoom", "flip", "chop", "laplacian", "grayscale",
                     "invert"):
            self._wrap(monkeypatch, pygame.transform, name)
        for name in ("frombuffer", "fromstring", "frombytes"):
            self._wrap(monkeypatch, pygame.image, name)
        host = run.addons
        for hook, fs in list(host._hooks.items()):
            host._hooks[hook] = tuple(self._tag(f) for f in fs)

    def _hit(self):
        if self.current is not None:
            self.counts[self.current] += 1

    def _wrap(self, mp, mod, name):
        f = getattr(mod, name, None)
        if f is None:
            return

        def w(*a, **k):
            self._hit()
            return f(*a, **k)
        mp.setattr(mod, name, w)

    def _wrap_dest(self, mp, mod, name):
        f = getattr(mod, name, None)
        if f is None:
            return

        def w(*a, **k):
            if len(a) < 3 and "dest_surface" not in k:
                self._hit()
            return f(*a, **k)
        mp.setattr(mod, name, w)

    def _tag(self, f):
        name = addon_name(type(f.__self__))

        def w(*a):
            prev, self.current = self.current, name
            try:
                return f(*a)
            finally:
                self.current = prev
        return w


@pytest.mark.parametrize("name", list(SCENARIOS))
def test_no_new_surfaces_in_steady_fight(name, monkeypatch):
    """(a) Eftir upphitun býr engin viðbót til nýja Surface í 300 römmum af bardaga
    (viðbætur sem úthluta við atburð: mest EVENT_ALLOC_MAX, ekki einu sinni á ramma)."""
    game = new_game()
    try:
        run = SCENARIOS[name](game)
        play(game, run, WARMUP)
        spy = AllocSpy(monkeypatch, run)
        play(game, run, STEADY, start=WARMUP)
        monkeypatch.undo()
        per_frame = {a: n for a, n in spy.counts.items() if a not in EVENT_ALLOC_MAX}
        assert per_frame == {}, f"{name}: ný Surface í viðbótum {per_frame}"
        for a, cap in EVENT_ALLOC_MAX.items():
            assert spy.counts.get(a, 0) <= cap, (name, a, spy.counts.get(a, 0))
    finally:
        monkeypatch.undo()
        game.close()


def test_addon_alloc_counters_still_in_steady_fight():
    """(a) Teljarar viðbótanna sjálfra (líka copy() og subsurface sem njósnin sér ekki)."""
    from solhvorf.addons import atmosphere, show_gryla, show_jolakottur, show_natttroll
    from solhvorf.render import anim
    mods = (atmosphere, show_gryla, show_jolakottur, show_natttroll)
    for name in ("hraun", "is", "gryla"):
        game = new_game()
        try:
            run = SCENARIOS[name](game)
            play(game, run, WARMUP)
            before = [m.alloc_count() for m in mods]
            play(game, run, STEADY, start=WARMUP)
            assert [m.alloc_count() for m in mods] == before, name
            assert anim.cache_size() <= anim.ANIM_CACHE_MAX
        finally:
            game.close()


# ── (b) Cache með þaki ─────────────────────────────────
def capped_caches():
    from solhvorf.addons import atmosphere, show_gryla, show_natttroll, staves
    from solhvorf.render import anim
    return {
        "atmosphere._HASH_MEMO": (lambda: len(atmosphere._HASH_MEMO), atmosphere.HASH_MEMO_MAX),
        "atmosphere._HALOS": (lambda: len(atmosphere._HALOS), atmosphere.HALO_CACHE_MAX),
        "show_gryla._HASH_MEMO": (lambda: len(show_gryla._HASH_MEMO), show_gryla.HASH_MEMO_MAX),
        "show_gryla._CACHE": (lambda: len(show_gryla._CACHE), show_gryla.CACHE_MAX),
        "show_natttroll._cache": (lambda: len(show_natttroll._cache), show_natttroll.CACHE_MAX),
        "staves._IMAGE_CACHE": (lambda: len(staves._IMAGE_CACHE), staves.GLYPH_CACHE_MAX),
        "staves._GLOW_CACHE": (lambda: len(staves._GLOW_CACHE), staves.GLYPH_CACHE_MAX),
        "anim._frames": (anim.cache_size, anim.ANIM_CACHE_MAX),
    }


def test_caches_stay_under_cap_in_3000_frames():
    """(b) 3000 rammar af bardaga í Hraunhellum: ekkert cache fer yfir þakið sitt, og
    cache atmosphere-lampans og ummerkin haldast innan marka."""
    from solhvorf.addons import decals
    game = new_game()
    try:
        run = SCENARIOS["hraun"](game)
        caps = capped_caches()
        play(game, run, 3000)
        for key, (size, cap) in caps.items():
            assert size() <= cap, key
        atmo = run.addons.get("atmosphere")
        assert len(atmo._lamp_cache) <= 257
        assert run.addons.get("decals").count <= decals.DECAL_MAX + 64
        assert len(run.addons.get("moods").rubble) <= 48
    finally:
        game.close()


def test_hash_memos_are_capped_and_exact():
    """(b) Minni _hash hefur þak og skilar sama gildi og útreikningurinn."""
    from solhvorf.addons import atmosphere, show_gryla
    for mod in (atmosphere, show_gryla):
        for i in range(mod.HASH_MEMO_MAX + 50):
            assert mod._hash(i, 7, 3) == mod._hash_now((i, 7, 3))
            assert len(mod._HASH_MEMO) <= mod.HASH_MEMO_MAX
        assert mod._hash(5, 7, 3) == mod._hash_now((5, 7, 3))


def test_capped_image_caches_rebuild_identically():
    """(b) Fullt cache tæmist og myndin verður til aftur eins (bæti fyrir bæti)."""
    from solhvorf.addons import show_gryla, show_natttroll
    for mod, cache in ((show_gryla, show_gryla._CACHE), (show_natttroll, show_natttroll._cache)):
        assert cache.cap == mod.CACHE_MAX
        for i in range(mod.CACHE_MAX + 10):
            cache[("p26_test", i)] = i
            assert len(cache) <= mod.CACHE_MAX
        cache.clear()
    a = show_gryla.puff_image(4, (90, 80, 70))
    ra = pygame.image.tobytes(a, "RGBA")
    show_gryla._CACHE.clear()
    b = show_gryla.puff_image(4, (90, 80, 70))
    assert b is not a and pygame.image.tobytes(b, "RGBA") == ra


def test_anim_cache_cap_clears_and_rebuilds():
    """(b) Hreyfimyndarammar: þak á fjölda ramma; eftir tæmingu verður sami rammi til."""
    from solhvorf.render import anim
    src = pygame.Surface((12, 16), pygame.SRCALPHA)
    src.fill((200, 100, 50, 255), (3, 2, 6, 12))
    pose = anim.Pose(dh=1, dw=1)
    f1, ox1, oy1 = anim.frame(src, pose)
    raw = pygame.image.tobytes(f1, "RGBA")
    old = anim.ANIM_CACHE_MAX
    try:
        anim.ANIM_CACHE_MAX = anim.cache_size()
        f2, ox2, oy2 = anim.frame(src, anim.Pose(dh=-1))   # yfir þakið: tæmt fyrst
        assert anim.cache_size() <= max(1, anim.ANIM_CACHE_MAX)
        f3, ox3, oy3 = anim.frame(src, pose)
        assert (ox3, oy3) == (ox1, oy1)
        assert pygame.image.tobytes(f3, "RGBA") == raw
    finally:
        anim.ANIM_CACHE_MAX = old


# ── (c) Viðbætur sem eiga ekki við ─────────────────────
class SpySurface:
    """Surface-staðgengill sem skráir teikniköll (blit, fill, set_at, ...)."""

    def __init__(self, size):
        self._s = pygame.Surface(size)
        self.calls = []

    def __getattr__(self, name):
        attr = getattr(self._s, name)
        if name in SURFACE_METHODS:
            def w(*a, **k):
                self.calls.append(name)
                return attr(*a, **k)
            return w
        return attr


def _spy_draw(monkeypatch):
    calls = []
    for name in DRAW_FUNCS:
        f = getattr(pygame.draw, name)

        def w(surf, *a, _f=f, _n=name, **k):
            calls.append(_n)
            return _f(surf._s if isinstance(surf, SpySurface) else surf, *a, **k)
        monkeypatch.setattr(pygame.draw, name, w)
    return calls


def _work(run, addon, monkeypatch):
    """Teikniköll og ljós sem krókar viðbótarinnar gera í einum ramma."""
    draws = _spy_draw(monkeypatch)
    cam = run.camera.offset(1.0)
    out = []
    for hook in ("draw_floor", "draw_over", "draw_emissive"):
        s = SpySurface(VIEW)
        getattr(addon, hook)(s, cam, 1.0)
        out += [f"{hook}.{c}" for c in s.calls]
    s = SpySurface(WINDOW)
    addon.draw_screen(s)
    out += [f"draw_screen.{c}" for c in s.calls]
    out += [f"draw.{c}" for c in draws]
    lm = run.lightmap
    if lm is not None:
        n = len(lm.lights)
        addon.add_lights(lm)
        if len(lm.lights) != n:
            out.append("add_lights")
    monkeypatch.undo()
    return out


def _context(game, kind):
    base = _base()
    base.veteran(game)
    if kind == "test_room":
        run = base.new_run(game, test_room=True)
    elif kind.startswith("start_b"):
        run = base.new_run(game, biome=int(kind[-1]))
    else:
        biome = {"boss_b1": 1, "boss_b2": 2, "boss_b3": 3}[kind]
        run, _ = base.boss_hall(game, biome=biome, weapon="atgeir")
    base.protect(run)
    base.step(game, 30)
    return run


ALL = EXPECTED["addon_names"]
NOT_APPLICABLE = {      # V34 (b7): show_djakni bætist við öll nema test_room (ALL); V35: show_ormur; V40: aim_arrow; V39: v39_atburdir
    "test_room": ALL,
    "start_b1": ("boli", "boss_frame", "fylgja", "moods", "show_gryla", "show_jolakottur",
                 "show_natttroll", "show_djakni", "show_ormur", "aim_arrow", "v39_atburdir"),
    "start_b2": ("boss_frame", "fylgja", "moods", "show_gryla", "show_jolakottur",
                 "show_natttroll", "show_djakni", "show_ormur", "aim_arrow", "v39_atburdir"),
    "start_b3": ("boli", "boss_frame", "fylgja", "moods", "show_gryla", "show_jolakottur",
                 "show_natttroll", "show_djakni", "show_ormur", "aim_arrow", "v39_atburdir"),
    "boss_b1": ("boli", "fylgja", "moods", "show_gryla", "show_jolakottur", "show_djakni",
                "show_ormur", "aim_arrow", "v39_atburdir"),
    "boss_b2": ("fylgja", "moods", "show_gryla", "show_natttroll", "show_djakni",
                "show_ormur", "aim_arrow", "v39_atburdir"),
    "boss_b3": ("boli", "fylgja", "moods", "show_jolakottur", "show_natttroll", "show_djakni",
                "show_ormur", "aim_arrow", "v39_atburdir"),
}


@pytest.mark.parametrize("kind", list(NOT_APPLICABLE))
def test_inapplicable_addons_draw_nothing(kind, monkeypatch):
    """(c) Rangt biome, enginn Boss, prufuherbergi: krókarnir teikna ekkert (hvorki blit,
    fill né pygame.draw) og bæta engum ljósum við."""
    game = new_game()
    try:
        run = _context(game, kind)
        found = {}
        for addon in run.addons.addons:
            name = addon_name(type(addon))
            if name not in NOT_APPLICABLE[kind]:
                continue
            work = _work(run, addon, monkeypatch)
            if work:
                found[name] = work
        assert found == {}
        names = {addon_name(type(a)) for a in run.addons.addons}
        assert set(NOT_APPLICABLE[kind]) <= names
    finally:
        game.close()


def test_hooks_not_overridden_are_not_called():
    """(c) Hostinn kallar aðeins á króka sem viðbót yfirskrifar (engar tómar köll)."""
    game = new_game()
    try:
        run = _context(game, "start_b1")
        host = run.addons
        for hook, fs in host._hooks.items():
            for f in fs:
                cls = type(f.__self__)
                assert getattr(cls, hook) is not getattr(addons.Addon, hook), (hook, cls)
    finally:
        game.close()
