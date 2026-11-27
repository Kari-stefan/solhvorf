"""V11 · Sunna lifnar við: þrjár stefnur, vopn í hendi (PLAN-V3.md, pakki V11).

Rammagrid Sunnu og vopna í efnispakkanum v11_sunna, stefna eftir miðun, rammaval,
vopn í hendi (render/handheld.py), logi lampans í teiknuðum ramma og cache án nýrra
yfirborða.
"""

import os

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")

import pygame  # noqa: E402
import pytest  # noqa: E402
from pygame.math import Vector2  # noqa: E402

from solhvorf import content  # noqa: E402
from solhvorf.combat.weapons import WEAPON_CLASSES  # noqa: E402
from solhvorf.config import FIXED_DT, PALETTE, WEAPONS  # noqa: E402
from solhvorf.content.packs import v11_sunna  # noqa: E402
from solhvorf.entities import player as player_mod  # noqa: E402
from solhvorf.entities.entity import Entity  # noqa: E402
from solhvorf.render import anim, handheld  # noqa: E402
from solhvorf.render.assets import AssetFactory  # noqa: E402
from solhvorf.sprites import EXTRA_SPRITES, SPRITES  # noqa: E402

from test_enemies import CY, make_world  # noqa: E402

LOOKS = ("d", "u", "s")
SUNNA_LETTERS = set("".join(SPRITES["sunna"]["grid"])) | {"."}
LAMP_RGB = tuple(pygame.Color(PALETTE["Y"]))[:3]
TIP_RGB = tuple(pygame.Color(PALETTE["c"]))[:3]
VIEW = (480, 224)
WEAPON_IDS = ("atgeir", "sax", "slongva", "stafur")
HELD_SIZES = {
    "hw_atgeir_e": (22, 5), "hw_atgeir_ne": (16, 16),
    "hw_sax_e": (10, 5), "hw_sax_ne": (8, 8),
    "hw_slongva_e": (10, 5), "hw_slongva_ne": (8, 8),
    "hw_stafur_e": (18, 5), "hw_stafur_ne": (13, 13),
}
SUNNA_NAMES = (
    [f"sunna_{lk}_idle_{i}" for lk in LOOKS for i in range(2)]
    + [f"sunna_{lk}_walk_{i}" for lk in LOOKS for i in range(4)]
    + [f"sunna_{lk}_atk_{i}" for lk in LOOKS for i in range(2)]
    + [f"sunna_{lk}_dash" for lk in LOOKS]
    + ["sunna_hurt", "sunna_flare_0", "sunna_flare_1"]
    + [f"sunna_death_{i}" for i in range(4)])
ALL_NAMES = SUNNA_NAMES + list(HELD_SIZES)
# Átt k (0 = austur, réttsælis) → horn miðunar í gráðum (y niður).
DIR_DEG = {k: 45.0 * k for k in range(8)}
WITHIN_PX = 16


@pytest.fixture(autouse=True)
def assets():
    old = Entity.assets
    Entity.assets = AssetFactory()
    yield Entity.assets
    Entity.assets = old


def _layer(size=VIEW):
    s = pygame.Surface(size, pygame.SRCALPHA)
    s.fill((0, 0, 0, 0))
    return s


def _pixels(surf):
    out = {}
    w, h = surf.get_size()
    for y in range(h):
        for x in range(w):
            c = surf.get_at((x, y))
            if c.a:
                out[(x, y)] = (c.r, c.g, c.b)
    return out


def _world(weapon=None):
    world = make_world(player_x=12 * 16, player_y=CY)
    p = world.player
    p.iframes_ms = 1e9
    if weapon is not None:
        p.equip(WEAPON_CLASSES[weapon](p, world))
    return world, p


def _aim_at(p, deg, dist=80.0):
    p.aim = p.pos + Vector2(1, 0).rotate(deg) * dist


LOOK_AIM = {"s": (40, 5), "u": (5, -40), "d": (5, 40)}


def _aim_look(p, look, flip):
    """Miðun (og facing) sem gefur stefnuna look og speglun flip."""
    dx, dy = LOOK_AIM[look]
    p.facing = -1 if flip else 1
    p.aim = p.pos + Vector2(-dx if flip else dx, dy)
    assert (p.look, p.look_flip) == (look, flip)


def _settle(p, deg=None):
    """Eitt skref án hreyfingar svo stefnan (look) reiknist úr miðuninni."""
    if deg is not None:
        _aim_at(p, deg)
    p.move_input = Vector2(0, 0)
    p.update(FIXED_DT)


CAM = (100, 20)


def _draw(p, weapon=True):
    """Sunna teiknuð á gegnsætt lag (án skugga á gólfinu); weapon=False: án vopns."""
    surf = _layer()
    saved = p.weapon
    if not weapon:
        p.weapon = None
    p.draw_shadow = lambda *a, **k: None
    try:
        p.draw(surf, CAM, 1.0)
    finally:
        p.weapon = saved
        del p.draw_shadow
    return surf


def _frame_rect(p):
    """Rect óbreyttrar rammamyndar Sunnu á skjánum (með útlínu)."""
    img = p.sprite_image()
    sx, sy = p.screen_pos(CAM, 1.0)
    left, top = p.sprite_topleft(img, sx, sy)
    return pygame.Rect(left, top, img.get_width(), img.get_height())


# ── Gridin ────────────────────────────────────────
def test_42_grids_shape_and_palette():
    grids = v11_sunna.GRIDS
    assert len(grids) == 42 and set(grids) == set(ALL_NAMES)
    for name in SUNNA_NAMES:
        g = grids[name]
        rows = g["grid"]
        assert len(rows) == 16 and all(len(r) == 16 for r in rows), name
        letters = set("".join(rows))
        assert letters <= SUNNA_LETTERS, (name, letters - SUNNA_LETTERS)
        assert "*" not in letters, name
        assert g["eye"] == SPRITES["sunna"]["eye"]
    for name, (w, h) in HELD_SIZES.items():
        rows = grids[name]["grid"]
        assert len(rows) == h and all(len(r) == w for r in rows), name
        assert set("".join(rows)) <= set(PALETTE) | {".", "*"}, name
        e_or_ne = name.rsplit("_", 1)[1]
        grip = (0, h // 2) if e_or_ne == "e" else (0, h - 1)
        assert rows[grip[1]][grip[0]] != ".", (name, "gripið er tómt")
    for name in ("hw_stafur_e", "hw_stafur_ne"):
        rows = grids[name]["grid"]
        assert "".join(rows).count("*") == 1
        assert grids[name]["eye"] == PALETTE["c"]


def test_one_lamp_pixel_per_frame():
    for name in SUNNA_NAMES:
        n = "".join(v11_sunna.GRIDS[name]["grid"]).count("Y")
        assert n == (0 if name == "sunna_death_3" else 1), name


def test_head_rows_shared_in_walk():
    for look in LOOKS:
        head = v11_sunna.GRIDS[f"sunna_{look}_idle_0"]["grid"][:8]
        for i in range(4):
            assert v11_sunna.GRIDS[f"sunna_{look}_walk_{i}"]["grid"][:8] == head, (look, i)
    assert v11_sunna.GRIDS["sunna_d_idle_0"]["grid"] == SPRITES["sunna"]["grid"]


def test_grids_registered_not_in_sprites_py():
    assert len(SPRITES) == 31
    entries = {(kind, ident): pack for kind, ident, pack in content.REGISTRY.entries}
    for name in ALL_NAMES:
        assert name not in SPRITES
        assert EXTRA_SPRITES[name] is v11_sunna.GRIDS[name]
        assert entries.get(("sprite", name)) == "v11_sunna", name


# ── Stefna og rammaval ────────────────────────────
@pytest.mark.parametrize("delta,facing,look,flip", [
    ((40, 5), 1, "s", False),
    ((-40, 5), 1, "s", True),
    ((5, -40), 1, "u", False),
    ((-5, 40), 1, "d", False),             # fram/baki í: facing ræður speglun
    ((5, 40), -1, "d", True),
    ((-5, -40), -1, "u", True),
    ((0, 0), -1, "s", True),
    ((0, 0), 1, "s", False),
])
def test_look_from_aim(delta, facing, look, flip):
    _, p = _world()
    p.facing = facing
    p.aim = p.pos + Vector2(delta)
    p.move_input = Vector2(0, 0)
    p.update(FIXED_DT)
    assert (p.look, p.look_flip) == (look, flip)
    assert p.facing == facing                   # facing breytist ekki af miðun


def test_four_walk_frames_in_order_per_look():
    stride = anim.STRIDE_PX[anim.WALK]
    for look, deg, move in (("d", 90, (0, 1)), ("u", -90, (0, -1)), ("s", 0, (1, 0))):
        _, p = _world()
        names = []
        for _ in range(40):
            _aim_at(p, deg)
            p.move_input = Vector2(move)
            p.update(FIXED_DT)
            assert p.look == look
            want = f"sunna_{look}_walk_{int(p.anim_dist // stride) % 4}"
            assert p.frame_name() == want
            names.append(p.frame_name())
        order = [n for i, n in enumerate(names) if i == 0 or n != names[i - 1]]
        assert order[:5] == [f"sunna_{look}_walk_{i % 4}" for i in range(5)], look


def test_attack_and_death_frame_timing():
    _, p = _world("atgeir")
    _settle(p, 0)
    assert p.frame_name() == "sunna_s_idle_0"
    p.anim_ms = player_mod.IDLE_FRAME_MS
    assert p.frame_name() == "sunna_s_idle_1"
    p.begin_attack()
    seen = []
    for _ in range(9):
        p.update(FIXED_DT)
        seen.append((_attack_elapsed(p), p.frame_name()))
    assert {name for _, name in seen} >= {"sunna_s_atk_0", "sunna_s_atk_1"}
    for elapsed, name in seen:
        if elapsed < player_mod.ATK_FOLLOW_MS:
            assert name == "sunna_s_atk_0", seen
        elif elapsed < player_mod.ATTACK_STATE_MS:
            assert name == "sunna_s_atk_1", seen
        else:
            assert name.startswith("sunna_s_idle"), seen
    # Dash, högg og Blossi
    p.move_input = Vector2(1, 0)
    assert p.dash()
    p.update(FIXED_DT)
    assert p.frame_name() == "sunna_s_dash"
    _, q = _world()
    q.iframes_ms = 0.0
    assert q.take_damage(1, "lava")
    assert q.frame_name() == "sunna_hurt"
    _, r = _world()
    r.lantern.oil = r.lantern.max_oil
    assert r.flare()
    r.update(FIXED_DT)
    assert r.frame_name() == "sunna_flare_0"
    while r.flare_anim_ms is not None and r.flare_anim_ms < player_mod.FLARE_HIGH_MS:
        r.update(FIXED_DT)
    assert r.frame_name() == "sunna_flare_1"
    for _ in range(20):
        r.update(FIXED_DT)
    assert r.frame_name().startswith("sunna_s_idle")
    # Dauði: 0–100, –200, –500 ms og svo liggur hún (snúningur hættir)
    _, d = _world()
    d.iframes_ms = 0.0
    d.hp = 1
    d.take_damage(1, "lava")
    assert d.dead
    for ms, name in ((50, 0), (150, 1), (300, 2), (499, 2), (501, 3), (2000, 3)):
        d.dead_anim_ms = ms
        assert d.frame_name() == f"sunna_death_{name}", ms
        assert d.anim_pose().rot == 0
    assert d.lamp_offset() is None              # lampinn slokknaður


def _attack_elapsed(p):
    if p.state != "attack":
        return player_mod.ATTACK_STATE_MS
    return player_mod.ATTACK_STATE_MS - p.attack_ms


def test_missing_grid_falls_back_to_sunna(monkeypatch):
    _, p = _world()
    _settle(p, 0)
    monkeypatch.delitem(EXTRA_SPRITES, "sunna_s_idle_0")
    assert p.frame_name() == "sunna"
    assert p.anim_pose() == anim.locomotion(anim.WALK, False, 0, p.anim_ms)
    assert anim.pick("ekki_til", "s_walk", 3) == "ekki_til"
    assert anim.pick("sunna", "ekki_til", 1) == "sunna"
    assert anim.pick("sunna", "s_walk", 5) == "sunna_s_walk_1"


# ── Vopn í hendi ──────────────────────────────────
def _placed(p):
    img = p.sprite_image()
    sx, sy = p.screen_pos(CAM, 1.0)
    left, top = p.sprite_topleft(img, sx, sy)
    return p.held_weapon(left, top, p.anim_pose())


@pytest.mark.parametrize("weapon", WEAPON_IDS)
def test_weapon_pixels_within_16_px_each_weapon(weapon):
    _, p = _world(weapon)
    for k, deg in DIR_DEG.items():
        for off in (-20, 0, 20):
            _settle(p, deg + off)
            held = _placed(p)
            assert held is not None, (weapon, k)
            img, (x, y) = held
            area = _frame_rect(p).inflate(2 * WITHIN_PX, 2 * WITHIN_PX)
            for (px, py) in _pixels(img):
                assert area.collidepoint(x + px, y + py), (weapon, k, off, (px, py))
            # gripið er á handarakkerinu
            ax, ay = handheld.anchor(p.look, p.look_flip)
            rect = _frame_rect(p)
            pose = p.anim_pose()
            _, grip = handheld.image(Entity.assets, weapon, handheld.direction(p.weapon))
            assert (x + grip[0], y + grip[1]) == (rect.x + 1 + ax + pose.dx,
                                                  rect.y + 1 + ay + pose.dy)
    if weapon == "atgeir":
        p.weapon.secondary_cd_ms = 900.0       # Atgeirinn á flugi eftir kast
        while p.weapon.secondary_cd_ms > 0:
            assert _placed(p) is None
            p.update(FIXED_DT)
        assert _placed(p) is not None


def test_weapon_behind_body_when_up():
    for deg, look, behind in ((-90, "u", True), (0, "s", False), (90, "d", False)):
        _, p = _world("atgeir")
        _settle(p, deg)
        assert p.look == look
        img, (x, y) = _placed(p)
        weapon_px = {(x + px, y + py): c for (px, py), c in _pixels(img).items()}
        body = _pixels(_draw(p, weapon=False))
        both = _pixels(_draw(p))
        overlap = [pt for pt in weapon_px if pt in body]
        assert len(overlap) >= 3, look
        for pt in overlap:
            assert both[pt] == (body[pt] if behind else weapon_px[pt]), (look, pt)


@pytest.mark.parametrize("weapon", WEAPON_IDS)
def test_eight_directions_exact_pixels(weapon):
    a = Entity.assets
    e = a.sprite(f"hw_{weapon}_e")
    ne = a.sprite(f"hw_{weapon}_ne")
    imgs = {k: handheld.image(a, weapon, k)[0] for k in range(8)}
    counts = {k: len(_pixels(img)) for k, img in imgs.items()}
    assert len({counts[k] for k in (0, 2, 4, 6)}) == 1
    assert len({counts[k] for k in (1, 3, 5, 7)}) == 1
    rot, flip = pygame.transform.rotate, pygame.transform.flip
    expect = {
        0: e, 1: rot(ne, -90), 2: rot(e, -90), 3: flip(rot(ne, -90), True, False),
        4: flip(e, True, False), 5: flip(ne, True, False), 6: rot(e, 90), 7: ne,
    }
    for k, img in imgs.items():
        assert img.get_size() == expect[k].get_size(), k
        assert pygame.image.tobytes(img, "RGBA") == pygame.image.tobytes(expect[k], "RGBA"), k
    # gripið flyst með: sami pixill grunnmyndar
    for k in range(8):
        img, (gx, gy) = handheld.image(a, weapon, k)
        assert img.get_at((gx, gy)).a, (weapon, k)
    _, (gx, gy) = handheld.image(a, weapon, 0)
    assert (gx, gy) == (1, 1 + (e.get_height() - 2) // 2)
    _, (gx, gy) = handheld.image(a, weapon, 7)
    assert (gx, gy) == (1, ne.get_height() - 2)
    assert handheld.image(a, weapon, 3) is handheld.image(a, weapon, 3)


@pytest.mark.parametrize("weapon", ("atgeir", "sax", "stafur"))
def test_swing_three_steps(weapon):
    _, p = _world(weapon)
    w = p.weapon
    arc = WEAPONS[weapon]["lmb"]["arc"]
    _aim_at(p, 0)
    assert handheld.direction(w) == 0
    w.swing_angle = 90.0                    # sveifla niður (suður)
    for ms, off in ((0, -arc / 2), (39, -arc / 2), (40, 0), (79, 0), (80, arc / 2),
                    (119, arc / 2)):
        w.swing_ms = float(ms)
        assert handheld.swing_offset(w) == pytest.approx(off)
        assert handheld.direction(w) == handheld.dir_index(90.0 + off), (ms, off)
    w.swing_ms = None
    assert handheld.direction(w) == 0       # miðunin aftur
    assert [handheld.dir_index(90 + o) for o in (-arc / 2, 0, arc / 2)] == [1, 2, 3]


def test_sling_flicks_between_two_directions():
    _, p = _world("slongva")
    w = p.weapon
    _aim_at(p, 0)
    w.primary_cd_ms = 0.0
    assert handheld.direction(w) == 0
    seen = []
    for cd in (380, 350, 300, 250, 200, 130, 100, 30):
        w.primary_cd_ms = float(cd)
        seen.append(handheld.direction(w))
    assert set(seen) == {0, 1}
    assert seen == [(int(cd // handheld.SLING_FLICK_MS) % 2) for cd in
                    (380, 350, 300, 250, 200, 130, 100, 30)]


def test_staff_tip_one_emissive_pixel():
    for deg in (0, 45, 90, 180, -90):
        _, p = _world("stafur")
        _settle(p, deg)
        em = pygame.Surface(VIEW)
        em.fill((0, 0, 0))
        p.draw_emissive(em, CAM, 1.0)
        lit = {}
        for y in range(VIEW[1]):
            for x in range(VIEW[0]):
                c = em.get_at((x, y))
                if (c.r, c.g, c.b) != (0, 0, 0):
                    lit[(x, y)] = (c.r, c.g, c.b)
        assert len(lit) == 1 and list(lit.values()) == [TIP_RGB], deg
        body = _pixels(_draw(p))
        (pt,) = lit
        assert body.get(pt) == TIP_RGB or p.look == "u"
    _, q = _world("atgeir")
    _settle(q, 0)
    em = pygame.Surface(VIEW)
    em.fill((0, 0, 0))
    q.draw_emissive(em, CAM, 1.0)
    assert pygame.mask.from_threshold(em, (0, 0, 0), (1, 1, 1, 255)).count() == (
        VIEW[0] * VIEW[1])


# ── Logi lampans ──────────────────────────────────
def test_lamp_offset_matches_drawn_lamp():
    stride = anim.STRIDE_PX[anim.WALK]
    for look in LOOKS:
        for flip in (False, True):
            for state in ("idle", "walk0", "walk1", "walk3", "attack"):
                _, p = _world()
                p.update(FIXED_DT)
                _aim_look(p, look, flip)
                if state.startswith("walk"):
                    p.moving = True
                    p.anim_dist = stride * int(state[-1]) + 0.5
                elif state == "attack":
                    p.state, p.attack_ms = "attack", 90.0
                off = p.lamp_offset()
                assert off is not None
                lamp = [pt for pt, c in _pixels(_draw(p)).items() if c == LAMP_RGB]
                assert len(lamp) == 1, (look, flip, state, lamp)
                sx, sy = p.screen_pos(CAM, 1.0)
                assert lamp[0] == (sx + off[0], sy + off[1]), (look, flip, state)


# ── Bjarminn (samsetning: kóðabútur V11 í addons/atmosphere.py) ──
def _halo_run():
    from solhvorf import addons
    from solhvorf.addons.atmosphere import AtmosphereAddon
    from solhvorf.config import WORLD
    from solhvorf.game import Game
    from solhvorf.states.run import RunState
    addons.select(None)
    game = Game(headless=True, save_path=None, audio=False)
    run = RunState(game)
    game.stack.switch(run, seed=WORLD["fallback_seed"], biome_index=1,
                      addon_classes=(AtmosphereAddon,))
    run.player.iframes_ms = 1e9
    run.player.lantern.drain_mult = 0.0
    run.player.lantern.oil = float(run.player.lantern.max_oil)
    # Ákvörðun C (samsetning bylgju 2): músin notuð í runinu, svo stefnan fylgi miðun
    # (p.aim) eins og prófin hér gera ráð fyrir; án hennar ræður síðasta hreyfing.
    game.input.process_event(pygame.event.Event(pygame.MOUSEMOTION, pos=(640, 360),
                                                rel=(0, 0), buttons=(0, 0, 0)))
    for _ in range(5):
        run.update(FIXED_DT)
    assert run.player.look_from_aim is True
    return game, run


def _halo(game, run, keep, monkeypatch):
    from solhvorf.addons import atmosphere as atm
    a = run.addons.get("atmosphere")
    monkeypatch.setattr(atm, "SUNNA_HALO_KEEP", keep)
    shots = []
    orig = a._draw_flames

    def spy(layer, *args):
        shots.append(layer.copy())
        return orig(layer, *args)

    a._draw_flames = spy
    try:
        run.particles.clear()
        run.draw(game.screen, 1.0)
    finally:
        del a._draw_flames
    assert len(shots) == 1
    return shots[0]


def test_halo_hole_follows_v11_frames(monkeypatch):
    """Samsetningarpróf: gat V12 í bjarmanum fylgir p.sprite_image() í göngu, árás og
    Dash, og logi lampans (a._lamp_pos) er Y-pixill teiknaða rammans (p.lamp_offset()).
    Stenst eftir að kóðabútur V11 er kominn í _lamp_pos_now í addons/atmosphere.py."""
    from solhvorf import addons
    game, run = _halo_run()
    try:
        p = run.player
        a = run.addons.get("atmosphere")
        cases = (("walk", "s", False), ("walk", "u", True), ("attack", "d", False),
                 ("dash", "s", True), ("walk", "d", True))
        for state, look, flip in cases:
            _aim_look(p, look, flip)
            p.state, p.moving = "move", state == "walk"
            p.anim_dist = 7.0
            if state == "attack":
                p.state, p.attack_ms = "attack", 90.0
            if state == "dash":
                p.state, p.dash_dir = "dash", Vector2(-1 if flip else 1, 0)
            name = p.frame_name()
            assert name.startswith(f"sunna_{look}_"), name
            cam = run.camera.offset(1.0)
            frame, fx, fy = anim.frame(p.sprite_image(), p.anim_pose(), p.anim_geometry())
            sx, sy = p.screen_pos(cam, 1.0)
            left, top = p.sprite_topleft(p.sprite_image(), sx, sy)
            pose = p.anim_pose()
            ox, oy = left + fx + pose.dx, top + fy + pose.dy
            mask = pygame.mask.from_surface(frame)
            holed = _halo(game, run, 64, monkeypatch)
            full = _halo(game, run, 255, monkeypatch)
            inside = [(ox + x, oy + y) for y in range(mask.get_size()[1])
                      for x in range(mask.get_size()[0]) if mask.get_at((x, y))]
            s_hole = sum(sum(holed.get_at(pt)[:3]) for pt in inside)
            s_full = sum(sum(full.get_at(pt)[:3]) for pt in inside)
            assert s_full > 0 and s_hole <= 0.30 * s_full, (state, look, flip)
            rp = p.render_pos(1.0)
            off = p.lamp_offset()
            assert a._lamp_pos(1.0) == (round(rp.x) + off[0], round(rp.y) + off[1]), (
                state, look, flip)
    finally:
        game.close()
        addons.select(None)


# ── Engin ný Surface eftir upphitun ───────────────
def test_no_new_surface_after_warmup(monkeypatch):
    period_aim, half_move, attack_every = 25, 75, 25
    for weapon in WEAPON_IDS:
        world, p = _world(weapon)
        surf, em = _layer(), pygame.Surface(VIEW)

        def frame(i):
            _aim_at(p, 45 * ((i // period_aim) % 8) + 10)
            p.move_input = Vector2(1 if (i // half_move) % 2 else -1, 0)
            if i % attack_every == 5:
                p.weapon.primary(pressed=True, held=False, dt=FIXED_DT)
            p.update(FIXED_DT)
            world.collision.update_attacks(FIXED_DT, p)
            p.draw(surf, CAM, 1.0)
            p.draw_emissive(em, CAM, 1.0)
            p.lamp_offset()

        for i in range(600):
            frame(i)
        built, held = anim.build_count(), handheld.cache_size()
        made = []
        real_surface = pygame.Surface
        real_rotate, real_flip = pygame.transform.rotate, pygame.transform.flip
        monkeypatch.setattr(pygame, "Surface",
                            lambda *a, **k: made.append("Surface") or real_surface(*a, **k))
        monkeypatch.setattr(pygame.transform, "rotate",
                            lambda *a, **k: made.append("rotate") or real_rotate(*a, **k))
        monkeypatch.setattr(pygame.transform, "flip",
                            lambda *a, **k: made.append("flip") or real_flip(*a, **k))
        try:
            for i in range(600, 1200):
                frame(i)
        finally:
            monkeypatch.undo()
        assert anim.build_count() == built and handheld.cache_size() == held, weapon
        assert not made, (weapon, made[:5])


# ── Samsetning bylgju 2: ákvarðanir C, D og E ──────
def _key(etype, name):
    return pygame.event.Event(etype, key=pygame.key.key_code(name), mod=0, unicode="",
                              scancode=0)


def _walk(p, move, steps=3):
    for _ in range(steps):
        p.move_input = Vector2(move)
        p.update(FIXED_DT)


def test_look_from_movement_without_mouse():
    """C: look_from_aim False → stefnan úr síðustu hreyfingu, ekki miðun; kyrr: sú
    síðasta; engin hreyfing enn: á hlið eftir facing."""
    _, p = _world()
    p.look_from_aim = False
    p.aim = p.pos + Vector2(-60, -50)           # miðun upp til vinstri: hunsuð
    p.facing = 1
    _walk(p, (0, 0), 1)
    assert (p.look, p.look_flip) == ("s", False)
    p.facing = -1
    assert (p.look, p.look_flip) == ("s", True)
    p.facing = 1
    for move, look, flip in (((1, 0), "s", False), ((-1, 0), "s", True),
                             ((0, -1), "u", True), ((0, 1), "d", True),
                             ((1, 0), "s", False), ((0, -1), "u", False),
                             ((1, 1), "s", False), ((-1, 1), "s", True)):
        _walk(p, move)
        p.aim = p.pos + Vector2(-60, -50)
        assert (p.look, p.look_flip) == (look, flip), move
        assert p.frame_name().startswith(f"sunna_{look}_walk"), move
        _walk(p, (0, 0), 2)                     # kyrr: síðasta stefna helst
        assert (p.look, p.look_flip) == (look, flip), move
        assert p.frame_name().startswith(f"sunna_{look}_idle"), move
    # Dash er hreyfing: stefnan fylgir Dash (líka án move_input, þá í átt miðunar)
    p.move_input = Vector2(0, 1)
    assert p.dash()
    p.update(FIXED_DT)
    assert p.look == "d" and p.frame_name() == "sunna_d_dash"
    # Músin notuð: miðun ræður aftur (V11)
    p.look_from_aim = True
    p.aim = p.pos + Vector2(-60, -5)
    assert (p.look, p.look_flip) == ("s", True)
    # Dauði frystir stefnuna eins og áður
    p.look_from_aim = False
    _walk(p, (1, 0), 30)
    p.iframes_ms = 0.0
    p.hp = 1
    p.take_damage(1, "lava")
    assert p.dead
    frozen = (p.look, p.look_flip)
    p.look_from_aim = True
    p.aim = p.pos + Vector2(-60, 0)
    assert (p.look, p.look_flip) == frozen


def test_input_mouse_used_flag():
    """C: InputManager.mouse_used verður satt við hreyfingu, smell eða nýja stöðu músar;
    lyklar breyta því ekki."""
    from solhvorf.core.input import InputManager
    im = InputManager()
    assert im.mouse_used is False and im.mouse_pos == (0, 0)
    im.process_event(_key(pygame.KEYDOWN, "d"))
    im.process_event(_key(pygame.KEYUP, "d"))
    im.process_event(pygame.event.Event(pygame.WINDOWFOCUSLOST))
    assert im.mouse_used is False
    im.process_event(pygame.event.Event(pygame.MOUSEMOTION, pos=(10, 20), rel=(0, 0),
                                        buttons=(0, 0, 0)))
    assert im.mouse_used is True and im.mouse_pos == (10, 20)
    im.mouse_used = False
    im.process_event(pygame.event.Event(pygame.MOUSEBUTTONDOWN, button=1))   # án pos
    assert im.mouse_used is True and im.held("primary")
    im.mouse_used = False
    im.mouse_pos = (5, 6)                       # bein stilling (senur: aim())
    assert im.mouse_used is True and im.mouse_pos == (5, 6)


def _run_game():
    from solhvorf.config import WORLD
    from solhvorf.game import Game
    from solhvorf.states.run import RunState
    game = Game(headless=True, save_path=None, audio=False)
    game.input.mouse_used = True                # úr valmynd: núllast við upphaf runs
    run = RunState(game)
    game.stack.switch(run, seed=WORLD["fallback_seed"], biome_index=1)
    run.player.iframes_ms = 1e9
    return game, run


def test_run_look_follows_mouse_only_after_use():
    """C í runi: músin ónotuð við upphaf runs → Sunna snýr eftir hreyfingu (ekki upp til
    vinstri að músinni í (0, 0)); eftir MOUSEMOTION gildir miðun; nýtt run núllar."""
    from solhvorf.config import SCALE, WORLD
    from solhvorf.states.run import RunState
    game, run = _run_game()
    try:
        inp = game.input
        assert inp.mouse_used is False
        p = run.player
        inp.process_event(_key(pygame.KEYDOWN, "d"))
        for _ in range(4):
            run.update(FIXED_DT)
        assert p.look_from_aim is False
        aim = p.aim - p.pos
        assert aim.x < 0                         # miðunin er til vinstri ...
        assert (p.look, p.look_flip) == ("s", False)     # ... en hún snýr til hægri
        inp.process_event(_key(pygame.KEYUP, "d"))
        inp.process_event(_key(pygame.KEYDOWN, "w"))
        for _ in range(3):
            run.update(FIXED_DT)
        inp.process_event(_key(pygame.KEYUP, "w"))
        for _ in range(3):
            run.update(FIXED_DT)
        assert (p.look, p.look_flip) == ("u", False)     # kyrr: síðasta stefna
        # Músin hreyfð vinstra megin við Sunnu: miðun ræður
        ox, oy = run.camera.offset()
        target = p.pos + Vector2(-120, 0)
        inp.process_event(pygame.event.Event(
            pygame.MOUSEMOTION, pos=(int((target.x - ox) * SCALE), int((target.y - oy) * SCALE)),
            rel=(0, 0), buttons=(0, 0, 0)))
        run.update(FIXED_DT)
        assert inp.mouse_used is True and p.look_from_aim is True
        assert (p.look, p.look_flip) == ("s", True)
        # Nýtt run: músin ónotuð aftur
        game.stack.switch(RunState(game), seed=WORLD["fallback_seed"], biome_index=2)
        assert inp.mouse_used is False
    finally:
        game.close()


def test_hub_look_follows_mouse_flag():
    """C í baðstofunni: player.look_from_aim fylgir InputManager.mouse_used."""
    from solhvorf.game import Game
    from solhvorf.states.hub import HubState
    game = Game(headless=True, save_path=None, audio=False)
    try:
        hub = HubState(game)
        game.stack.switch(hub)
        game.input.mouse_used = False
        hub.update(FIXED_DT)
        assert hub.player.look_from_aim is False
        game.input.mouse_used = True
        hub.update(FIXED_DT)
        assert hub.player.look_from_aim is True
    finally:
        game.close()


@pytest.mark.parametrize("weapon", ("atgeir", "sax", "stafur"))
def test_swing_mirrored_by_look_flip(weapon):
    """D: sveiflan er alltaf niðurhögg séð frá Sunnu: til hægri −arc/2 → +arc/2, til
    vinstri (look_flip) öfugt; utan sveiflu skiptir speglun engu."""
    _, p = _world(weapon)
    w = p.weapon
    arc = WEAPONS[weapon]["lmb"]["arc"]
    steps = ((0, -arc / 2), (40, 0), (80, arc / 2))
    for angle, flip in ((0.0, False), (180.0, True)):
        w.swing_angle = angle
        dirs = []
        for ms, off in steps:
            w.swing_ms = float(ms)
            assert handheld.swing_offset(w) == pytest.approx(off)
            assert handheld.swing_offset(w, flip) == pytest.approx(-off if flip else off)
            k = handheld.direction(w, flip)
            assert k == handheld.dir_index(angle + (-off if flip else off)), (ms, flip)
            dirs.append(k)
        # Niðurhögg: frá efri áttinni (5, 6, 7 = NV, N, NA) í þá neðri (1, 2, 3)
        ys = [math_sin_deg(handheld.DIR_DEG * k) for k in dirs]
        assert ys[0] < ys[-1], (weapon, flip, dirs)
    w.swing_ms = None
    _aim_at(p, 180)
    assert handheld.direction(w, True) == handheld.direction(w) == 4


def math_sin_deg(deg):
    import math
    return math.sin(math.radians(deg))


def test_held_weapon_uses_mirrored_swing():
    """D: Player.held_weapon (og þar með Player.draw og gat bjarmans) notar speglaða
    sveiflu þegar Sunna snýr til vinstri."""
    _, p = _world("atgeir")
    _settle(p, 180)
    assert (p.look, p.look_flip) == ("s", True)
    w = p.weapon
    arc = WEAPONS["atgeir"]["lmb"]["arc"]
    w.swing_angle, w.swing_ms = 180.0, 0.0
    img, _pos = _placed(p)
    want, _grip = handheld.image(Entity.assets, "atgeir", handheld.dir_index(180.0 + arc / 2))
    assert img is want
    unmirrored, _ = handheld.image(Entity.assets, "atgeir", handheld.dir_index(180.0 - arc / 2))
    assert img is not unmirrored


def _ember_calls(ps):
    calls = []
    real = ps.emit_rate

    def spy(preset, pos, dt, *a, **k):
        if preset == "ember":
            calls.append((float(pos[0]), float(pos[1])))
        return real(preset, pos, dt, *a, **k)

    ps.emit_rate = spy
    return calls


def test_run_embers_from_lamp_offset():
    """E: glóðir lampans í runi koma frá loga lampans í teiknuðum ramma
    (player.pos + lamp_offset()), annars eins og áður (LAMP_EMBER_OFFSET * facing)."""
    from solhvorf.states.run_parts import LAMP_EMBER_OFFSET
    game, run = _run_game()
    try:
        p = run.player
        calls = _ember_calls(run.particles)
        for facing, deg in ((1, 0), (-1, 180)):
            p.facing = facing
            _aim_at(p, deg)
            off = p.lamp_offset()
            assert off is not None
            calls.clear()
            run._update_particles(1.0)
            assert calls == [(p.pos.x + off[0], p.pos.y + off[1])], facing
        p.lamp_offset = lambda: None            # enginn logi (t.d. sunna_death_3)
        calls.clear()
        run._update_particles(1.0)
        assert calls == [(p.pos.x + LAMP_EMBER_OFFSET[0] * p.facing,
                          p.pos.y + LAMP_EMBER_OFFSET[1])]
    finally:
        game.close()


def test_hub_embers_from_lamp_offset():
    """E í baðstofunni: sama regla og í runi."""
    from solhvorf.game import Game
    from solhvorf.states.hub import LAMP_EMBER_OFFSET, HubState
    game = Game(headless=True, save_path=None, audio=False)
    try:
        hub = HubState(game)
        game.stack.switch(hub)
        p = hub.player
        calls = _ember_calls(hub.particles)
        for facing in (1, -1):
            p.facing = facing
            off = p.lamp_offset()
            assert off is not None
            calls.clear()
            hub._update_particles(1.0)
            assert calls == [(p.pos.x + off[0], p.pos.y + off[1])], facing
        p.lamp_offset = lambda: None
        calls.clear()
        hub._update_particles(1.0)
        assert calls == [(p.pos.x + LAMP_EMBER_OFFSET[0] * p.facing,
                          p.pos.y + LAMP_EMBER_OFFSET[1])]
    finally:
        game.close()
