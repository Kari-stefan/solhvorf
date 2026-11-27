"""P02 · Hreyfimyndir vera (render/anim.py og teikning vera).

Aðeins útlit: göngulota Sunnu eftir vegalengd, hreyfistílar óvina, aðdragandi,
árás, dauði, augu sem fylgja líkamanum, cache án nýrra yfirborða og Bossar.
"""

import pygame
import pytest
from pygame.math import Vector2

from solhvorf.config import FIXED_DT, TIMING
from solhvorf.entities.bosses import Jolakottur, Natttroll
from solhvorf.entities.enemies import ENEMY_CLASSES, Draugur
from solhvorf.entities.entity import Entity
from solhvorf.entities.player import Player
from solhvorf.render import anim
from solhvorf.render.assets import AssetFactory

import test_boss_phases as tbp
from test_enemies import CY, make_floor, make_world, step

VIEW = (480, 224)
EYE_DRAUGUR = tuple(pygame.Color("#7FD3E8"))[:3]
CACHE_LIMIT = 600           # efri mörk ramma í cache eftir blandaða hreyfingu


@pytest.fixture(autouse=True)
def assets():
    old = Entity.assets
    Entity.assets = AssetFactory()
    yield Entity.assets
    Entity.assets = old


def _layer():
    s = pygame.Surface(VIEW, pygame.SRCALPHA)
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


def _frame(entity, pose=None):
    pose = entity.anim_pose() if pose is None else pose
    img = entity.sprite_image()
    return anim.frame(img, pose, entity.anim_geometry(getattr(entity, "elite", False)))[0]


def _key(surf):
    return (surf.get_size(), pygame.image.tobytes(surf, "RGBA"))


def _walker():
    p = Player(Vector2(100, CY), make_floor())
    p.lantern.drain_mult = 0.0
    return p


def _walk(p, n, direction=(1, 0)):
    poses, frames = [], []
    for _ in range(n):
        p.move_input = Vector2(direction)
        p.update(FIXED_DT)
        poses.append(p.anim_pose())
        frames.append(_key(_frame(p)))
    return poses, frames


# ── Göngulota Sunnu ───────────────────────────────
def test_sunna_walk_cycle_alternates_feet_and_has_3_images(assets):
    # V11: göngurammar Sunnu eru teiknaðir (sunna_s_walk_0..3, röð eftir vegalengd);
    # lift-vélin sem verur nota (anim.locomotion) er prófuð sér og fótbandið á "sunna".
    p = _walker()
    frames, names = [], []
    for _ in range(40):
        p.move_input = Vector2(1, 0)
        p.update(FIXED_DT)
        frames.append(_key(_frame(p)))
        names.append(p.frame_name())
    assert len(set(frames)) >= 4
    stride = anim.STRIDE_PX[anim.WALK]
    assert p.frame_name() == f"sunna_s_walk_{int(p.anim_dist // stride) % 4}"
    order = [n for i, n in enumerate(names) if i == 0 or n != names[i - 1]]
    assert order[:5] == [f"sunna_s_walk_{i % 4}" for i in range(5)]
    lifts = [q.lift for q in (anim.locomotion(anim.WALK, True, d, 0) for d in range(41))
             if q.lift]
    assert -1 in lifts and 1 in lifts
    changes = [b for a, b in zip(lifts, lifts[1:]) if a != b]
    assert changes and all(b != a for a, b in zip(changes, changes[1:]))
    # Myndin sjálf: í "vinstri upp" er neðsta röð vinstri helmings tóm.
    geom = anim.geometry(assets, "sunna")
    img = assets.sprite("sunna")
    for side in (-1, 1):
        f, _, _ = anim.frame(img, anim.Pose(lift=side), geom)
        bottom = geom.h - 2              # neðsta röð fóta (útlínan er í h − 1)
        left = sum(1 for x in range(geom.split) if f.get_at((x, bottom)).a)
        right = sum(1 for x in range(geom.split, geom.w) if f.get_at((x, bottom)).a)
        assert (left == 0) if side == -1 else (right == 0)
        assert (right > 0) if side == -1 else (left > 0)


def test_walk_cycle_follows_distance_not_time():
    p = _walker()
    _walk(p, 10)
    dist = p.anim_dist
    lift = p.anim_pose().lift
    for _ in range(90):
        p.move_input = Vector2(0, 0)
        p.update(FIXED_DT)
    assert p.anim_dist == pytest.approx(dist, abs=1.6)       # eitt skref af töf
    phase = int(p.anim_dist // anim.STRIDE_PX[anim.WALK])
    for _ in range(60):
        p.update(FIXED_DT)
        assert int(p.anim_dist // anim.STRIDE_PX[anim.WALK]) == phase
    assert lift in (-1, 0, 1)


def test_walk_is_repeatable():
    a, b = _walker(), _walker()
    pa, fa = _walk(a, 30)
    pb, fb = _walk(b, 30)
    assert pa == pb and fa == fb


def test_sunna_dash_stretches_attack_lunges_hit_squashes():
    p = _walker()
    base_h = p.sprite_image().get_height()
    p.move_input = Vector2(1, 0)
    assert p.dash()
    p.update(FIXED_DT)
    f = _frame(p)
    assert f.get_width() > p.sprite_image().get_width() and f.get_height() < base_h
    q = _walker()
    q.update(FIXED_DT)
    q.aim = q.pos + Vector2(50, 0)
    q.begin_attack()
    q.update(FIXED_DT)
    pose = q.anim_pose()
    assert 0 < pose.dx <= anim.MAX_SHIFT_PX
    r = _walker()
    r.take_damage(1)
    assert _frame(r).get_height() < base_h


# ── Hreyfistílar ──────────────────────────────────
@pytest.mark.parametrize("style", sorted(set(anim.STYLES.values())))
def test_each_style_gives_2_frames_moving(style, assets):
    name = next(n for n, s in anim.STYLES.items() if s == style)
    img = assets.sprite(name)
    geom = anim.geometry(assets, name)
    keys = set()
    for i in range(16):
        pose = anim.locomotion(style, True, i * 2.5, i * 70.0, 1.0)
        f, ox, oy = anim.frame(img, pose, geom)
        keys.add((_key(f), ox, oy, pose.dx, pose.dy))
    assert len(keys) >= 2


def test_unknown_sprite_gets_default_style(assets):
    assert anim.style_of("ny_vera_sem_er_ekki_til") == anim.DEFAULT_STYLE
    world = make_world(player_x=300)
    e = Draugur(world, (100, CY))
    e.sprite = "stufur"                 # nafn sem er ekki í töflunni fær sjálfgefið
    anim.STYLES.pop("stufur")
    try:
        step(world, [e], 20)
        e.draw(_layer(), (0, 0), 1.0)
        assert anim.style_of("stufur") == anim.DEFAULT_STYLE
    finally:
        anim.STYLES["stufur"] = anim.WALK


# ── Aðdragandi og árás ────────────────────────────
def _draugur(dist=120):
    world = make_world(player_x=100 + dist)
    world.player.iframes_ms = 1e9
    d = Draugur(world, (100, CY))
    step(world, [d], 20)               # eftir spawn
    return world, d


def test_windup_is_lower_than_idle():
    world, d = _draugur()
    d.fsm.set_state("idle")
    idle_h = min(_frame(d, anim.locomotion(anim.HOVER, False, 0, ms)).get_height()
                 for ms in range(0, 1200, 50))
    d.fsm.set_state("windup")
    for _ in range(3):
        step(world, [d])
        assert d.fsm.state == "windup"
        assert _frame(d).get_height() < idle_h


def test_attack_lunges_toward_player_max_4_px_pos_unchanged():
    world, d = _draugur(dist=14)
    d.fsm.set_state("attack")
    pos = Vector2(d.pos)
    pose = d.anim_pose()
    assert 0 < pose.dx <= 4 and abs(pose.dy) <= 4
    d.draw(_layer(), (0, 0), 1.0)
    d.draw_emissive(_layer(), (0, 0), 1.0)
    assert d.pos == pos


# ── Dauði ─────────────────────────────────────────
def test_death_squashes_and_timing_unchanged():
    world, d = _draugur()
    d.take_damage(d.hp)
    assert d.dead and d.alive
    heights = []
    steps = 0
    while d.alive:
        heights.append(_frame(d).get_height())
        step(world, [d])
        steps += 1
    assert steps == round(TIMING["death_fade_ms"] / (FIXED_DT * 1000))
    assert heights[-1] < heights[0] < d.sprite_image().get_height()


# ── Augu ──────────────────────────────────────────
def test_unlit_enemy_draws_nothing_and_only_eyes(assets):
    world = make_world(player_x=300, lit=False)
    d = Draugur(world, (100, CY))
    for state in ("chase", "windup"):
        d.fsm.set_state(state)
        step(world, [d], 25)
        layer = _layer()
        d.draw(layer, (0, 0), 1.0)
        assert _pixels(layer) == {}
        em = _layer()
        d.draw_emissive(em, (0, 0), 1.0)
        px = _pixels(em)
        assert px and set(px.values()) == {EYE_DRAUGUR}


def test_lit_eyes_follow_body():
    world = make_world(player_x=300)
    d = Draugur(world, (100, CY))
    d.fsm.set_state("chase")
    for n in range(40):
        step(world, [d])
        if n < 15:
            continue
        body, em = _layer(), _layer()
        d.draw(body, (0, 0), 1.0)
        d.draw_emissive(em, (0, 0), 1.0)
        eyes = set(_pixels(em))
        body_eyes = {p for p, c in _pixels(body).items() if c == EYE_DRAUGUR}
        assert eyes and eyes == body_eyes


# ── Cache ─────────────────────────────────────────
def _mixed_scene():
    world = make_world(player_x=200)
    world.player.iframes_ms = 1e9
    enemies = [ENEMY_CLASSES[eid](world, (120 + 12 * i, CY - 40 + 8 * (i % 4)))
               for i, eid in enumerate(("draugur", "tilberi", "utilegumadur", "stufur"))]
    for e in enemies:
        e.fsm.set_state(e.chase_state)
    surf = _layer()

    def frame(i):
        p = world.player
        p.move_input = Vector2(1 if (i // 90) % 2 else -1, 0)
        step(world, enemies)
        for e in enemies:
            e.draw(surf, (0, 0), 1.0)
            e.draw_emissive(surf, (0, 0), 1.0)
        p.draw(surf, (0, 0), 1.0)
    return frame


def test_cache_is_bounded_and_stops_growing():
    """Blönduð hreyfing (ganga, eltingar, aðdragandi, árásir, svif): eftir 600 ramma er
    cache-ið undir CACHE_LIMIT og helst þar; sjaldgæfar samsetningar (t.d. árás á ská)
    geta bæst við um stund en síðustu 600 rammarnir af 2400 búa ekkert nýtt til."""
    frame = _mixed_scene()
    for i in range(600):
        frame(i)
    assert anim.cache_size() <= CACHE_LIMIT
    for i in range(600, 1800):
        frame(i)
    size, built = anim.cache_size(), anim.build_count()
    assert size <= CACHE_LIMIT
    for i in range(1800, 2400):
        frame(i)
    assert anim.build_count() == built
    assert anim.cache_size() == size


def test_no_new_surface_per_frame_in_steady_state(monkeypatch):
    """Stöðugt ástand (Sunna gengur fram og aftur, draugur svífur kyrr): eftir 600
    ramma verður engin ný Surface til í anim (hvorki _build né pygame.Surface)."""
    world = make_world(player_x=200)
    d = Draugur(world, (100, CY))
    d.fsm.add("hold", update=lambda dt: None)
    d.fsm.set_state("hold")
    surf = _layer()

    def frame(i):
        p = world.player
        p.move_input = Vector2(1 if (i // 60) % 2 else -1, 0)
        step(world, [d])
        d.draw(surf, (0, 0), 1.0)
        d.draw_emissive(surf, (0, 0), 1.0)
        p.draw(surf, (0, 0), 1.0)

    for i in range(600):
        frame(i)
    built = anim.build_count()
    made = []
    real = pygame.Surface
    monkeypatch.setattr(anim.pygame, "Surface",
                        lambda *a, **k: made.append(1) or real(*a, **k))
    for i in range(600, 1200):
        frame(i)
    assert anim.build_count() == built and not made


# ── Bossar ────────────────────────────────────────
def test_boss_breathes():
    world = tbp.make_world()
    t = tbp.make_troll(world)
    t.fsm.add("hold", update=lambda dt: None)
    t.fsm.set_state("hold")
    keys = set()
    for _ in range(160):
        tbp.step(world, t)
        keys.add(_key(_frame(t)))
    assert len(keys) >= 2


def test_boss_telegraph_crouches_and_active_expands():
    world = tbp.make_world(player_pos=(200, tbp.CY))
    t = tbp.make_troll(world)
    tbp.step(world, t)
    h0 = t.sprite_image().get_height()
    tbp.force(t, "slam")
    tbp.step(world, t, 20)
    assert _frame(t).get_height() < h0


def test_jolakottur_outside_light_draws_nothing():
    world = tbp.make_world(lamp=False)
    c = Jolakottur(world, Vector2(120, tbp.CY))
    c.skip_intro()
    for _ in range(90):
        tbp.step(world, c)
        layer = _layer()
        c.draw(layer, (0, 0), 1.0)
        assert _pixels(layer) == {}


# ── Skuggi ────────────────────────────────────────
def test_shadow_shrinks_when_hopping():
    p = _walker()
    a, b = _layer(), _layer()
    p.draw_shadow(a, 50, 50, anim.Pose())
    p.draw_shadow(b, 50, 50, anim.Pose(dy=-3))
    wa = len({x for x, _ in _pixels(a)})
    wb = len({x for x, _ in _pixels(b)})
    assert 0 < wb < wa
    c = _layer()
    p.draw_shadow(c, 50, 50, anim.Pose(dw=2))
    assert len({x for x, _ in _pixels(c)}) > wa


# ── Samsetning bylgju 1: Jólakötturinn og blindað Skoffín ──────
from solhvorf.config import COLORS  # noqa: E402
from solhvorf.entities.bosses.jolakottur import INTRO_EYES_MS  # noqa: E402
from solhvorf.entities.enemies import Skoffin  # noqa: E402
from solhvorf.entities.enemies.base import Enemy  # noqa: E402
from solhvorf.entities.enemies.skoffin import CLOSED_EYE_PALETTE  # noqa: E402
from solhvorf.config import PALETTE  # noqa: E402


def _cat(lamp=True, intro=False):
    world = tbp.make_world(player_pos=(300, tbp.CY), lamp=lamp)
    world.player.iframes_ms = 1e9
    c = Jolakottur(world, Vector2(120, tbp.CY))
    if not intro:
        c.skip_intro()
    return world, c


def _eye_colors(name, flip=False):
    return set(_pixels(Entity.assets.sprite(name, flip=flip, eyes=True)).values())


def test_jolakottur_not_rigid():
    assert "jolakottur" not in anim.RIGID


def test_lit_jolakottur_has_several_frames_moving():
    world, c = _cat()
    keys, full = set(), False
    for _ in range(240):
        tbp.step(world, c)
        if not c.moving:
            continue
        pose = c.anim_pose()
        if pose._replace(dy=0) != anim.Pose():
            full = True
        keys.add(_key(_frame(c)))
    assert full                         # ekki aðeins lóðrétt hliðrun
    assert len(keys) >= 2


def test_lit_jolakottur_eyes_follow_body():
    world, c = _cat()
    checked = 0
    for n in range(240):
        tbp.step(world, c)
        if c.hit_flash_ms > 0 or c.hidden or c.eyes_red:
            continue
        body, em = _layer(), _layer()
        c.draw(body, (0, 0), 1.0)
        c.draw_emissive(em, (0, 0), 1.0)
        cols = _eye_colors(c.sprite, c.facing == -1)
        eyes = {p for p, col in _pixels(em).items() if col in cols}
        body_eyes = {p for p, col in _pixels(body).items() if col in cols}
        assert eyes and eyes == body_eyes
        checked += 1
    assert checked > 100


def test_jolakottur_red_eyes_follow_body_in_pounce_telegraph(monkeypatch):
    import solhvorf.entities.bosses.jolakottur as jk
    monkeypatch.setattr(jk, "draw_dashed_line", lambda *a, **k: None)   # miðlínan er líka rauð
    world, c = _cat()
    tbp.step(world, c, 30)
    tbp.force(c, "pounce")
    danger = tuple(pygame.Color(COLORS["danger"]))[:3]
    checked = 0
    for _ in range(20):
        tbp.step(world, c)
        if not c.eyes_red or c.hit_flash_ms > 0:
            continue
        body, em = _layer(), _layer()
        c.draw(body, (0, 0), 1.0)
        c.draw_emissive(em, (0, 0), 1.0)
        cols = _eye_colors(c.sprite, c.facing == -1)
        red = {p for p, col in _pixels(em).items() if col == danger}
        body_eyes = {p for p, col in _pixels(body).items() if col in cols}
        assert red and red == body_eyes
        checked += 1
    assert checked


def test_unlit_jolakottur_only_eyes_in_emissive():
    world, c = _cat(lamp=False)
    for _ in range(120):
        tbp.step(world, c)
        layer, em = _layer(), _layer()
        c.draw(layer, (0, 0), 1.0)
        assert _pixels(layer) == {}
        c.draw_emissive(em, (0, 0), 1.0)
        px = _pixels(em)
        allowed = _eye_colors(c.sprite, c.facing == -1)
        allowed.add(tuple(pygame.Color(COLORS["danger"]))[:3])
        assert px and set(px.values()) <= allowed


def test_jolakottur_intro_emissive_empty_first_800_ms():
    world, c = _cat(lamp=False, intro=True)
    while c.fsm.state == "intro" and c.fsm.time_ms < INTRO_EYES_MS - 20:
        em = _layer()
        c.draw_emissive(em, (0, 0), 1.0)
        assert _pixels(em) == {}
        tbp.step(world, c)


def test_blinded_skoffin_closed_eyes_follow_body():
    world = make_world(player_x=4 * 16 + 150)
    world.player.iframes_ms = 1e9
    s = Skoffin(world, (4 * 16, CY), biome_index=2)
    step(world, [s], 10)
    s.on_flare()
    assert s.blinded and not s.anim_rigid()
    closed = tuple(pygame.Color(PALETTE[CLOSED_EYE_PALETTE]))[:3]
    full, checked = False, 0
    for _ in range(180):
        step(world, [s])
        if not s.blinded or s.hit_flash_ms > 0:
            continue
        pose = s.anim_pose()
        if pose._replace(dy=0) != anim.Pose():
            full = True
        with_closed, bare = _layer(), _layer()
        s.draw(with_closed, (0, 0), 1.0)
        Enemy.draw(s, bare, (0, 0), 1.0)
        a, b = _pixels(with_closed), _pixels(bare)
        changed = {p for p in a if a[p] != b.get(p)}
        eyes = {p for p, col in b.items() if col in _eye_colors(s.sprite, s.facing == -1)}
        assert changed and changed == eyes
        assert all(a[p] == closed for p in changed)
        checked += 1
    assert full and checked > 100
