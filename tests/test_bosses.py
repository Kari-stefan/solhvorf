"""Bossar M7 (kafli 12; kafli 27, test_bosses.py): Jólakötturinn.

Sami handgerði salur og gervi-`world` og í test_boss_phases.py (hjálparföllin
eru flutt inn þaðan). Kötturinn er utan ljóss þegar lampinn er ekki með
(`lamp=False`) og í ljósi þegar hann er með.
"""

import math

import pygame
import pytest
from pygame.math import Vector2

from solhvorf.config import BOSSES, COLORS, FIXED_DT, FLARE, LAMP, PLAYER, SILVER, TILE
from solhvorf.entities.bosses import BOSS_CLASSES, Boss, Jolakottur
from solhvorf.entities.bosses.jolakottur import ORBIT_MAX_PX, ORBIT_MIN_PX
from solhvorf.entities.entity import Entity
from solhvorf.entities.props import Brazier
from solhvorf.render.assets import AssetFactory

from test_boss_phases import (BOTTOM, CY, LEFT, RIGHT, TOP, count_state, force,  # noqa: F401
                              make_world, step, steps_for)

CFG = BOSSES["jolakottur"]
PAT = CFG["patterns"]
DANGER = tuple(pygame.Color(COLORS["danger"]))[:3]
EYE = tuple(pygame.Color("#FFD166"))[:3]
SIZE = (RIGHT + 2 * TILE, BOTTOM + 2 * TILE)


@pytest.fixture(autouse=True)
def _assets():
    Entity.assets = Entity.assets or AssetFactory()


def make_cat(world, pos=(120, CY), intro=False):
    c = Jolakottur(world, Vector2(pos))
    if not intro:
        c.skip_intro()
    return c


def place(world, pos):
    world.player.pos = Vector2(pos)
    world.player.prev_pos = Vector2(pos)


def layer_pixels(draw):
    """Litir (rgb) allra pixla sem `draw(surf)` breytti á gegnsæju lagi."""
    surf = pygame.Surface(SIZE, pygame.SRCALPHA)
    surf.fill((0, 0, 0, 0))
    draw(surf)
    out = {}
    w, h = surf.get_size()
    for y in range(h):
        for x in range(w):
            c = surf.get_at((x, y))
            if c.a:
                out[(x, y)] = (c.r, c.g, c.b)
    return out


def sprite_pixels(cat):
    return layer_pixels(lambda s: cat.draw(s, (0, 0), 1.0))


def emissive_pixels(cat):
    return layer_pixels(lambda s: cat.draw_emissive(s, (0, 0), 1.0))


def eye_pixels(cat):
    """Emissive-pixlar innan sprite-ramma kattarins (augun, án brotalínu)."""
    half = 24
    return {p: c for p, c in emissive_pixels(cat).items()
            if abs(p[0] - cat.pos.x) <= half and abs(p[1] - cat.pos.y) <= 2 * half}


def light_at(world, pos, kind="lamp", radius=60):
    world.lightmap.add_light(pos, radius, (255, 255, 255), kind=kind)


# ── Þröskuldar og phases ──────────────────────────
def test_thresholds_hp_and_class():
    c = make_cat(make_world())
    assert c.max_hp == c.hp == 1250
    assert c.thresholds() == (750, 312)
    assert c.radius == 14 and c.sprite == "jolakottur"
    assert isinstance(c, Boss) and BOSS_CLASSES["jolakottur"] is Jolakottur
    assert c.source_id == "jolakottur"


def test_phase_2_at_750_transition_1500_invulnerable():
    world = make_world()
    c = make_cat(world)
    c.hp = 751
    step(world, c)
    assert c.phase == 1 and c.fsm.state == "idle"
    c.hp = 750
    step(world, c)
    assert c.fsm.state == "transition" and c.phase == 2
    for _ in range(steps_for(CFG["transition_ms"]) - 1):
        assert c.take_damage(10) is False
        step(world, c)
    assert c.hp == 750
    step(world, c)
    assert c.fsm.state == "idle" and c.take_damage(10) is True


def test_phase_3_at_312():
    world = make_world()
    c = make_cat(world)
    c.phase = 2
    c.hp = 313
    step(world, c)
    assert c.phase == 2
    c.hp = 312
    step(world, c)
    assert c.phase == 3 and c.fsm.state == "transition"


def test_intro_invulnerable_hidden_then_eyes_and_circling():
    world = make_world(player_pos=(300, CY), lamp=False)
    c = make_cat(world, pos=(180, CY), intro=True)
    assert c.fsm.state == "intro"
    pos = Vector2(c.pos)
    for _ in range(steps_for(800) - 2):
        step(world, c)
        assert c.take_damage(10) is False
    assert c.pos == pos and emissive_pixels(c) == {}
    step(world, c, 10)
    assert eye_pixels(c)
    step(world, c, 30)
    assert c.pos != pos and c.fsm.state == "intro"
    assert c.take_damage(10) is False and c.hp == 1250
    done = steps_for(800) - 2 + 10 + 30
    step(world, c, steps_for(CFG["intro_ms"]) - done - 1)
    assert c.fsm.state == "intro"
    step(world, c)
    assert c.fsm.state == "idle"


# ── Sýnileiki ─────────────────────────────────────
def test_outside_light_only_eyes_are_drawn():
    world = make_world(lamp=False)
    c = make_cat(world)
    step(world, c)
    assert not c.lit and not c.show_sprite()
    assert sprite_pixels(c) == {}                       # ekkert í lag 1, ekki skuggi heldur
    eyes = eye_pixels(c)
    assert eyes and set(eyes.values()) == {EYE}


def test_in_lamp_light_sprite_is_drawn():
    world = make_world(lamp=True)
    c = make_cat(world)
    step(world, c)
    assert c.lit and c.show_sprite()
    assert len(sprite_pixels(c)) > 200


def test_in_lit_brazier_light_sprite_is_drawn():
    world = make_world(lamp=False)
    c = make_cat(world, pos=(200, CY))
    b = Brazier((200, CY - 24), world.floor, bus=world.bus, lit=True)
    world.braziers.append(b)
    world.lightmap.add_light(b.pos, b.light_radius, LAMP["brazier_color"], kind="brazier",
                             tiles=b.light_tiles)
    step(world, c)
    assert c.lit and c.show_sprite()
    assert len(sprite_pixels(c)) > 200


def test_flare_does_not_stun_but_reveals_for_3000_ms():
    world = make_world(player_pos=(300, CY), lamp=False)
    c = make_cat(world)
    c.fsm.set_state("recover")
    c.pattern = c.last_pattern = "claw"
    c.recover_ms = 1e9
    state = c.fsm.state
    c.on_flare()
    assert not c.stunned and c.fsm.state == state
    assert FLARE["reveal_ms"] == 3000
    step(world, c)
    assert not c.lit and c.show_sprite()
    assert len(sprite_pixels(c)) > 200
    step(world, c, steps_for(3000) - 3)
    assert c.show_sprite() and sprite_pixels(c)
    step(world, c, 3)
    assert not c.show_sprite() and sprite_pixels(c) == {}
    assert eye_pixels(c)


def test_eyes_red_in_pounce_warning_and_yellow_otherwise():
    world = make_world(player_pos=(300, CY), lamp=False)
    c = make_cat(world)
    step(world, c)
    assert set(eye_pixels(c).values()) == {EYE}
    force(c, "pounce")
    step(world, c)
    assert c.eyes_red
    eyes = eye_pixels(c)
    assert eyes and set(eyes.values()) == {DANGER}
    count_state(world, c, "telegraph")
    assert c.fsm.state == "active" and not c.eyes_red
    assert set(eye_pixels(c).values()) == {EYE}


def test_pounce_warning_is_dashed_line_160_px():
    world = make_world(player_pos=(400, CY), lamp=False)
    c = make_cat(world, pos=(120, CY))
    force(c, "pounce")
    step(world, c)
    px = emissive_pixels(c)
    y = int(CY)
    on_line = [x for x in range(150, 300) if px.get((x, y)) == DANGER]
    off_line = [x for x in range(150, 275) if (x, y) not in px]
    assert on_line and off_line                         # brotalína, ekki heil
    assert max(on_line) == pytest.approx(120 + PAT["pounce"]["dist"], abs=2)


# ── Stökk ─────────────────────────────────────────
def test_pounce_direction_locks_at_start():
    world = make_world(player_pos=(300, CY))
    c = make_cat(world)
    force(c, "pounce")
    step(world, c)
    assert c.pounce_dir == Vector2(1, 0)
    place(world, (120, CY + 100))
    step(world, c, 10)
    assert c.pounce_dir == Vector2(1, 0)


def test_pounce_jumps_160_px_in_350_ms():
    world = make_world(player_pos=(300, CY), lamp=False)
    world.player.iframes_ms = 1e9
    c = make_cat(world, pos=(100, CY))
    force(c, "pounce")
    step(world, c)
    place(world, (100, CY + 120))                       # stefnan er læst; Sunna burt af leiðinni
    count_state(world, c, "telegraph")
    assert c.fsm.state == "active"
    x0 = c.pos.x
    n = count_state(world, c, "active")
    assert n == steps_for(350)
    assert c.pos.x - x0 == pytest.approx(160, abs=2)
    assert c.pos.y == pytest.approx(CY)


def test_pounce_stops_at_wall():
    world = make_world(player_pos=(RIGHT - 20, CY), lamp=False)
    world.player.iframes_ms = 1e9
    c = make_cat(world, pos=(RIGHT - 80, CY))
    force(c, "pounce")
    step(world, c)
    place(world, (RIGHT - 80, CY + 100))
    count_state(world, c, "telegraph")
    count_state(world, c, "active")
    assert c.pos.x + c.radius == pytest.approx(RIGHT, abs=0.5)


def test_pounce_hits_player_once_for_2():
    world = make_world(player_pos=(220, CY), lamp=False)
    p = world.player
    c = make_cat(world, pos=(100, CY))
    hp0 = p.hp
    force(c, "pounce")
    for _ in range(steps_for(500 + 350) + 3):
        step(world, c)
        p.iframes_ms = 0.0                  # i-frames hindra ekki annað högg: reglan gerir það
    assert p.hp == hp0 - 2
    hits = world.bus.of("player_hit")
    assert len(hits) == 1 and hits[0]["source_id"] == "jolakottur"


def test_pounce_in_iframes_dodges_once():
    world = make_world(player_pos=(220, CY), lamp=False)
    p = world.player
    p.iframes_ms = 1e9
    c = make_cat(world, pos=(100, CY))
    hp0 = p.hp
    force(c, "pounce")
    step(world, c, steps_for(500 + 350) + 3)
    assert p.hp == hp0
    assert world.bus.of("iframe_dodge") == [{"source_id": "jolakottur"}]


def test_pounce_warning_does_not_hurt():
    world = make_world(player_pos=(125, CY), lamp=False)
    p = world.player
    c = make_cat(world, pos=(110, CY))
    hp0 = p.hp
    force(c, "pounce")
    step(world, c, steps_for(500) - 1)
    assert c.fsm.state == "telegraph"
    assert p.hp == hp0 and world.bus.of("iframe_dodge") == []
    assert world.collision.attacks == []


def test_pounce_phase_1_single_jump_recover_1000():
    world = make_world(player_pos=(300, CY), lamp=False)
    world.player.iframes_ms = 1e9
    c = make_cat(world, pos=(100, CY))
    force(c, "pounce")
    step(world, c)
    assert c.pounce_count == 1
    place(world, (100, CY + 120))
    count_state(world, c, "telegraph")
    assert count_state(world, c, "active") == steps_for(350)
    assert c.fsm.state == "recover"
    pos = Vector2(c.pos)
    assert count_state(world, c, "recover") == steps_for(1000)
    assert c.pos == pos


def test_pounce_phase_2_three_jumps_reaimed_and_recover_1600():
    world = make_world(player_pos=(360, CY), lamp=False)
    world.player.iframes_ms = 1e9
    c = make_cat(world, pos=(100, CY))
    c.phase = 2
    c.hp = 700
    force(c, "pounce")
    step(world, c)
    assert c.pounce_count == 3
    count_state(world, c, "telegraph")
    assert c.fsm.state == "active" and c.pounce_sub == "jump"
    step(world, c, 5)
    new_pos = Vector2(200, CY + 120)
    place(world, new_pos)                               # Sunna færð í fyrsta stökkinu
    while c.pounce_sub == "jump":
        step(world, c)
    assert c.pounce_sub == "gap" and c.eyes_red
    expected = (new_pos - c.pos).normalize()
    assert c.pounce_dir.x == pytest.approx(expected.x) and \
        c.pounce_dir.y == pytest.approx(expected.y)
    gap = 0
    while c.pounce_sub == "gap":
        step(world, c)
        gap += 1
    assert gap == steps_for(PAT["pounce"]["chain_gap_ms"])
    p_before = Vector2(c.pos)
    step(world, c, steps_for(350) - 1)
    moved = c.pos - p_before
    assert moved.normalize().dot(expected) == pytest.approx(1.0, abs=1e-3)   # að nýja staðnum
    count_state(world, c, "active")
    assert c.fsm.state == "recover"
    assert count_state(world, c, "recover") == steps_for(1600)


def test_pounce_chain_timing_phase_2_and_3():
    for phase, hp, n in ((2, 700, 3), (3, 300, 4)):
        world = make_world(player_pos=(240, CY), lamp=False)
        world.player.iframes_ms = 1e9
        c = make_cat(world, pos=(160, CY + 40))
        c.phase = phase
        c.hp = hp
        force(c, "pounce")
        count_state(world, c, "telegraph")
        start = c.fsm.state
        n_steps = 0
        dirs = []
        prev = None
        while c.fsm.state == "active":
            if c.pounce_sub == "jump" and prev != "jump":
                dirs.append(Vector2(c.pounce_dir))
            prev = c.pounce_sub
            step(world, c)
            n_steps += 1
        assert start == "active" and len(dirs) == n
        assert n_steps == steps_for(n * 350 + (n - 1) * 400)
        assert c.fsm.state == "recover"


def test_pounce_chain_each_jump_has_own_hit():
    world = make_world(player_pos=(240, CY), lamp=False)
    p = world.player
    c = make_cat(world, pos=(160, CY))
    c.phase = 2
    c.hp = 700
    force(c, "pounce")
    hits = 0
    for _ in range(steps_for(500 + 3 * 350 + 2 * 400) + 2):
        hp = p.hp
        step(world, c)
        if p.hp < hp:
            hits += 1
        p.iframes_ms = 0.0
        p.hp = max(p.hp, 4)
    assert 1 <= hits <= 3


# ── Recover í ljósi ───────────────────────────────
def test_recover_400_ms_longer_in_light():
    world = make_world(player_pos=(300, CY), lamp=True)
    world.player.iframes_ms = 1e9
    c = make_cat(world, pos=(100, CY))
    force(c, "pounce")
    step(world, c)
    place(world, (100, CY + 120))
    count_state(world, c, "telegraph")
    count_state(world, c, "active")
    assert c.fsm.state == "recover" and c.lit
    assert count_state(world, c, "recover") == steps_for(1400)


def test_claw_recover_longer_in_light_too():
    world = make_world(player_pos=(300, CY), lamp=True)
    world.player.iframes_ms = 1e9
    c = make_cat(world, pos=(100, CY))
    force(c, "claw")
    count_state(world, c, "telegraph")
    count_state(world, c, "active")
    assert count_state(world, c, "recover") == steps_for(700 + 400)


# ── Klór ──────────────────────────────────────────
def claw_world(offset):
    world = make_world(player_pos=(200, CY), lamp=False)
    c = make_cat(world, pos=(200, CY))
    place(world, Vector2(200, CY) + Vector2(offset))
    return world, c


def test_claw_three_sectors_shape():
    world, c = claw_world((25, 0))
    force(c, "claw")
    step(world, c)
    attacks = world.collision.attacks
    assert len(attacks) == 3
    assert sorted(round(a.direction_deg) for a in attacks) == [-60, 0, 60]
    for a in attacks:
        assert a.shape == "sector" and a.arc_deg == 60 and a.range_px == 44
        assert a.damage == 1 and a.telegraph_ms == 400 and a.active_ms == 200
        assert a.source_id == "jolakottur"


def test_claw_hits_in_front_after_400_ms():
    world, c = claw_world((25, 0))
    hp0 = world.player.hp
    force(c, "claw")
    hit = None
    for i in range(1, 40):
        step(world, c)
        if world.player.hp != hp0:
            hit = i
            break
    assert hit == steps_for(400)
    assert world.player.hp == hp0 - 1


@pytest.mark.parametrize("deg", [60, -60])
def test_claw_hits_60_degrees_to_side(deg):
    a = math.radians(deg)
    world, c = claw_world((25 * math.cos(a), 25 * math.sin(a)))
    c.facing = 1
    # Stefnan að Sunnu læsist við upphaf: hún stendur beint fyrir framan, svo til hliðar.
    place(world, (225, CY))
    hp0 = world.player.hp
    force(c, "claw")
    step(world, c)
    place(world, Vector2(200, CY) + Vector2(25 * math.cos(a), 25 * math.sin(a)))
    step(world, c, steps_for(400 + 200))
    assert world.player.hp == hp0 - 1


@pytest.mark.parametrize("offset", [(-25, 0), (60, 0)])
def test_claw_misses_behind_and_at_60_px(offset):
    world, c = claw_world((25, 0))
    hp0 = world.player.hp
    force(c, "claw")
    step(world, c)
    place(world, Vector2(200, CY) + Vector2(offset))
    step(world, c, steps_for(400 + 200) + 2)
    assert world.player.hp == hp0


def test_claw_never_more_than_one_life():
    a = math.radians(30)                                 # á mörkum tveggja geira
    world, c = claw_world((25, 0))
    p = world.player
    hp0 = p.hp
    force(c, "claw")
    step(world, c)
    for _ in range(steps_for(400 + 200) + 2):
        place(world, Vector2(200, CY) + Vector2(25 * math.cos(a), 25 * math.sin(a)))
        step(world, c)
        p.iframes_ms = 0.0
    assert p.hp == hp0 - 1
    assert len(world.bus.of("player_hit")) == 1
    assert world.bus.of("iframe_dodge") == []


# ── Íshvæs ────────────────────────────────────────
def hiss_world(player_pos=(230, CY)):
    world = make_world(player_pos=player_pos, lamp=False)
    c = make_cat(world, pos=(150, CY))
    c.phase = 2
    c.hp = 700
    return world, c


def test_hiss_never_in_phase_1():
    c = make_cat(make_world(seed=3))
    seq = [c.choose_pattern() for _ in range(2000)]
    assert "hiss" not in seq and "snuff" not in seq
    assert set(seq) == {"pounce", "claw"}


def test_hiss_cone_shape():
    world, c = hiss_world()
    force(c, "hiss")
    step(world, c)
    attacks = world.collision.attacks
    assert len(attacks) == 1
    a = attacks[0]
    assert a.shape == "sector" and a.arc_deg == 50 and a.range_px == 120
    assert a.damage == 1 and a.telegraph_ms == 700 and a.active_ms == 1200
    assert round(a.direction_deg) == 0


def test_hiss_hit_damages_slows_and_doubles_drain():
    world, c = hiss_world()
    p = world.player
    hp0 = p.hp
    force(c, "hiss")
    step(world, c, steps_for(700) + 2)
    assert p.hp == hp0 - 1
    assert p.slow_mult == pytest.approx(0.6)
    assert p.walk_speed * p.slow_mult == pytest.approx(54)
    # Gengur 54 px/s.
    step(world, c, 15)                                  # knockback höggsins búið
    place(world, (100, CY + 60))
    p.move_input = Vector2(1, 0)
    x0 = p.pos.x
    step(world, c, 30, player=True)
    assert (p.pos.x - x0) / (30 * FIXED_DT) == pytest.approx(54, abs=0.5)
    p.move_input = Vector2(0, 0)
    # Lýsið brennur 0.8/s á meðan.
    p.lantern.drain_mult = 1.0
    oil = p.lantern.oil
    step(world, c, 60)
    assert oil - p.lantern.oil == pytest.approx(0.8, abs=0.03)
    # Eftir 2000 ms: venjulegur hraði og bruni.
    step(world, c, steps_for(2000) - 105 + 2)
    assert p.slow_mult == 1.0 and p.lantern.boost_mult == 1.0
    oil = p.lantern.oil
    step(world, c, 60)
    assert oil - p.lantern.oil == pytest.approx(LAMP["drain_per_s"], abs=0.03)


def test_hiss_outside_cone_nothing():
    world, c = hiss_world()
    p = world.player
    hp0 = p.hp
    force(c, "hiss")
    step(world, c)
    place(world, (150, CY + 80))                        # 90° frá læstri stefnunni
    step(world, c, steps_for(700 + 1200) + 2)
    assert p.hp == hp0 and p.slows == [] and p.lantern.boosts == []


def test_hiss_far_away_nothing():
    world, c = hiss_world(player_pos=(150 + 140, CY))
    p = world.player
    hp0 = p.hp
    force(c, "hiss")
    step(world, c, steps_for(700 + 1200) + 2)
    assert p.hp == hp0 and p.slows == []


def test_hiss_in_iframes_no_slow_no_drain():
    world, c = hiss_world()
    p = world.player
    p.iframes_ms = 1e9
    hp0 = p.hp
    force(c, "hiss")
    step(world, c, steps_for(700 + 1200) + 2)
    assert p.hp == hp0 and p.slows == [] and p.lantern.boosts == []
    assert world.bus.of("iframe_dodge") == [{"source_id": "jolakottur"}]


# ── Skuggastökk ───────────────────────────────────
def snuff_world():
    world = make_world(player_pos=(100, CY), lamp=False)
    world.player.iframes_ms = 1e9
    near = Brazier((80, CY - 40), world.floor, bus=world.bus, lit=True)
    far = Brazier((RIGHT - 4 * TILE, BOTTOM - 4 * TILE), world.floor, bus=world.bus, lit=True)
    world.braziers.extend([near, far])
    c = make_cat(world, pos=(240, CY))
    c.phase = 3
    c.hp = 300
    return world, c, near, far


@pytest.mark.parametrize("phase", [1, 2])
def test_snuff_never_in_phase_1_and_2(phase):
    world, c, _, _ = snuff_world()
    c.phase = phase
    c.hp = 1250 if phase == 1 else 700
    seq = [c.choose_pattern() for _ in range(2000)]
    assert "snuff" not in seq


def test_snuff_only_with_lit_brazier():
    world, c, near, far = snuff_world()
    seq = [c.choose_pattern() for _ in range(500)]
    assert "snuff" in seq
    near.snuff()
    far.snuff()
    assert c.can_use("snuff") is False
    c.last_pattern = None
    seq = [c.choose_pattern() for _ in range(2000)]
    assert "snuff" not in seq
    assert set(seq) == {"pounce", "claw", "hiss"}


def test_snuff_hides_appears_at_farthest_lit_brazier_and_snuffs():
    world, c, near, far = snuff_world()
    hp0 = world.player.hp
    force(c, "snuff")
    step(world, c)
    assert c.hidden and c.invulnerable and c.take_damage(10) is False
    assert sprite_pixels(c) == {} and emissive_pixels(c) == {}
    n = 1 + count_state(world, c, "telegraph")
    assert n == steps_for(600)
    assert c.fsm.state == "active"
    assert (c.pos - far.pos).length() <= TILE + 1
    assert not far.lit and near.lit
    assert not c.hidden and not c.invulnerable
    assert count_state(world, c, "active") == steps_for(300)
    assert world.player.hp == hp0
    assert len([e for e in world.bus.of("brazier_changed") if not e["lit"]]) == 1


def test_snuff_cooldown_12_s():
    world, c, near, far = snuff_world()
    force(c, "snuff")
    count_state(world, c, "telegraph")
    assert not far.lit
    assert c.can_use("snuff") is False
    step(world, c, steps_for(12000) - 10)
    assert near.lit and c.can_use("snuff") is False
    step(world, c, 12)
    assert c.can_use("snuff") is True


# ── Hlé ───────────────────────────────────────────
@pytest.mark.parametrize("start", [(300, CY), (220, CY + 30), (330, CY)])
def test_idle_circles_110_to_140_px(start):
    world = make_world(player_pos=(240, CY), lamp=True)
    world.player.iframes_ms = 1e9
    c = make_cat(world, pos=start)
    positions = []
    for _ in range(steps_for(3000)):
        step(world, c)
        assert c.fsm.state == "idle"
        c.fsm.time_ms = 0.0                             # hléð heldur áfram
        positions.append(Vector2(c.pos))
    d = (c.pos - world.player.pos).length()
    assert ORBIT_MIN_PX - 10 <= d <= ORBIT_MAX_PX + 10
    assert (positions[-1] - positions[-30]).length() > 10   # hreyfist (ekki kyrr)


@pytest.mark.parametrize("phase,hp,ms", [(1, 1250, 900), (2, 700, 700), (3, 300, 500)])
def test_idle_ms_per_phase(phase, hp, ms):
    world = make_world()
    c = make_cat(world)
    c.phase = phase
    c.hp = hp
    c.skip_intro()
    assert count_state(world, c, "idle") == steps_for(ms)
    assert c.fsm.state == "telegraph"


# ── Mynsturval ────────────────────────────────────
@pytest.mark.parametrize("phase,hp", [(1, 1250), (2, 700), (3, 300)])
def test_pattern_never_twice_in_a_row(phase, hp):
    world, c, _, _ = snuff_world()
    c.phase = phase
    c.hp = hp
    seq = [c.choose_pattern() for _ in range(2000)]
    assert all(a != b for a, b in zip(seq, seq[1:]))
    assert set(seq) == set(CFG["weights"][phase - 1])


def test_phase_1_weights():
    assert CFG["weights"][0] == {"pounce": 5, "claw": 3}


def test_idle_loop_runs_patterns_without_repeat():
    world, c, _, _ = snuff_world()
    pats = []
    prev = c.fsm.state
    for _ in range(4000):
        step(world, c)
        if c.fsm.state == "telegraph" and prev != "telegraph":
            pats.append(c.pattern)
        prev = c.fsm.state
    assert len(pats) >= 5
    assert all(a != b for a, b in zip(pats, pats[1:]))


# ── Dauði ─────────────────────────────────────────
def test_death_60_silver_and_boss_defeated():
    world = make_world()
    c = make_cat(world)
    c.hp = 5
    assert world.collision.deal_damage(c, 10) == 10
    assert c.dead and c.fsm.state == "death"
    step(world, c)
    defeated = world.bus.of("boss_defeated")
    assert len(defeated) == 1 and defeated[0]["boss_id"] == "jolakottur"
    assert [(k, a) for k, _, a in world.pickups] == [("silver", SILVER["boss"][1])]
    assert world.pickups[0][2] == 60


# ══ M7-4: Grýla ═══════════════════════════════════════════════════════════════
from solhvorf.config import PALETTE  # noqa: E402
from solhvorf.entities.bosses import Gryla  # noqa: E402
from solhvorf.entities.enemies import ENEMY_CLASSES  # noqa: E402
from solhvorf.entities.props import Gate  # noqa: E402
from solhvorf.world.floor import T_FLOOR  # noqa: E402

GCFG = BOSSES["gryla"]
GPAT = GCFG["patterns"]
GATE_TILES = [(1, 9), (1, 10)]                  # hlið í vinstri vegg salarins
GATE_INSIDE = [Vector2(2.5 * TILE, 9.5 * TILE), Vector2(2.5 * TILE, 10.5 * TILE)]
GPOS = (200, CY)


def gryla_world(player_pos=(300, CY), braziers=True, seed=1):
    """Salur með fjórum slökktum eldstæðum, hliði, spawn_enemy og skráðum skotum."""
    world = make_world(player_pos=player_pos, seed=seed)
    world.player.iframes_ms = 1e9
    if braziers:
        for pos in ((LEFT + 3 * TILE, TOP + 3 * TILE), (RIGHT - 3 * TILE, TOP + 3 * TILE),
                    (LEFT + 3 * TILE, BOTTOM - 3 * TILE), (RIGHT - 3 * TILE, BOTTOM - 3 * TILE)):
            world.braziers.append(Brazier(pos, world.floor, bus=world.bus))
    world.floor.fill_rect(1, 9, 1, 2, T_FLOOR)
    world.boss_gates = [Gate(world.floor, GATE_TILES, kind="gate", closed=True)]
    world.enemies = []
    world.projectiles = []

    def spawn_enemy(enemy_id, pos, elite=False):
        e = ENEMY_CLASSES[enemy_id](world, Vector2(pos), biome_index=3)
        world.enemies.append(e)
        return e

    def spawn_projectile(**kw):
        world.projectiles.append(kw)
        return kw

    world.spawn_enemy = spawn_enemy
    world.spawn_projectile = spawn_projectile
    return world


def make_gryla(world, pos=GPOS, phase=1, intro=False):
    g = Gryla(world, Vector2(pos))
    if not intro:
        g.skip_intro()
    if phase == 2:
        g.phase, g.hp = 2, 1000
    elif phase == 3:
        g.phase, g.hp = 3, 500
    return g


def lit_count(world):
    return sum(b.lit for b in world.braziers)


def to_darkness(world, g):
    """hp í phase 3 → transition (2000 ms) → viðvörun Myrkursins (1000 ms) → Myrkrið."""
    g.hp = 577
    step(world, g)
    assert g.fsm.state == "transition" and g.phase == 3
    step(world, g, steps_for(GCFG["transition_ms"]))
    assert g.fsm.state == "telegraph" and g.pattern == "darkness"
    step(world, g, steps_for(GPAT["darkness"]["tele"]))
    assert g.shielded


def darkness_events(world):
    return world.bus.of("darkness_changed")


def sons(world):
    return [e for e in world.enemies if e.enemy_id == "kertasnikir" and e.alive]


# ── Grunngildi og phases ──────────────────────────
def test_gryla_thresholds_hp_and_class():
    g = make_gryla(gryla_world())
    assert g.max_hp == g.hp == 1750
    assert g.thresholds() == (1155, 577)
    assert g.radius == 18 and g.sprite == "gryla"
    assert isinstance(g, Boss) and BOSS_CLASSES["gryla"] is Gryla
    assert g.source_id == "gryla"
    assert g.show_sprite()                              # sést líka utan ljóss


def test_gryla_transition_2000_ms_invulnerable():
    world = gryla_world()
    g = make_gryla(world)
    g.hp = 1156
    step(world, g)
    assert g.phase == 1 and g.fsm.state == "idle"
    g.hp = 1155
    step(world, g)
    assert g.fsm.state == "transition" and g.phase == 2
    for _ in range(steps_for(2000) - 1):
        assert g.take_damage(10) is False
        step(world, g)
    assert g.hp == 1155 and g.fsm.state == "transition"
    step(world, g)
    assert g.fsm.state == "idle" and g.take_damage(10) is True


@pytest.mark.parametrize("phase,ms", [(1, 900), (2, 700), (3, 600)])
def test_gryla_idle_ms_per_phase(phase, ms):
    world = gryla_world()
    g = make_gryla(world, phase=phase)
    g.darkness_started = True                           # Myrkrið er þegar í gangi
    g.skip_intro()
    assert count_state(world, g, "idle") == steps_for(ms)
    assert g.fsm.state == "telegraph"


# ── Pokasveifla ───────────────────────────────────
def test_sack_sector_140_deg_52_px():
    world = gryla_world(player_pos=(230, CY))
    g = make_gryla(world)
    force(g, "sack")
    step(world, g)
    attacks = world.collision.attacks
    assert len(attacks) == 1
    a = attacks[0]
    assert a.shape == "sector" and a.arc_deg == 140 and a.range_px == 52
    assert a.damage == 2 and a.telegraph_ms == 600 and a.active_ms == 200
    assert round(a.direction_deg) == 0 and a.source_id == "gryla"


def test_sack_hits_in_front_for_2_after_600_ms():
    world = gryla_world(player_pos=(230, CY))
    g = make_gryla(world)
    p = world.player
    p.iframes_ms = 0.0
    hp0 = p.hp
    force(g, "sack")
    hit = None
    for i in range(1, 60):
        step(world, g)
        if p.hp != hp0:
            hit = i
            break
    assert hit == steps_for(600)
    assert p.hp == hp0 - 2


@pytest.mark.parametrize("offset", [(-30, 0), (70, 0)])
def test_sack_misses_behind_and_at_70_px(offset):
    world = gryla_world(player_pos=(230, CY))
    g = make_gryla(world)
    p = world.player
    p.iframes_ms = 0.0
    hp0 = p.hp
    force(g, "sack")
    step(world, g)
    place(world, Vector2(GPOS) + Vector2(offset))
    step(world, g, steps_for(600 + 200) + 2)
    assert p.hp == hp0


# ── Sleifakast ────────────────────────────────────
def ladle_angles(world, base_deg):
    out = []
    for kw in world.projectiles:
        v = kw["velocity"]
        d = math.degrees(math.atan2(v.y, v.x)) - base_deg
        out.append((d + 180) % 360 - 180)
    return sorted(out)


@pytest.mark.parametrize("phase,n,spread", [(1, 3, 40), (2, 5, 80), (3, 5, 80)])
def test_ladles_fan(phase, n, spread):
    world = gryla_world(player_pos=(300, CY + 100))     # 45° frá Grýlu
    g = make_gryla(world, phase=phase)
    force(g, "ladles")
    step(world, g)
    place(world, (200, CY - 100))                       # stefnan er læst við upphaf viðvörunar
    step(world, g, steps_for(500) - 2)
    assert world.projectiles == []                      # viðvörunin meiðir ekki
    step(world, g, 1)
    assert g.fsm.state == "active"
    assert len(world.projectiles) == n
    angles = ladle_angles(world, 45.0)
    assert angles[0] == pytest.approx(-spread / 2, abs=1)
    assert angles[-1] == pytest.approx(spread / 2, abs=1)
    for kw in world.projectiles:
        assert kw["velocity"].length() == pytest.approx(140)
        assert kw["owner"] == "enemy" and kw["damage"] == 1 and kw["max_range"] == 320
        assert kw["radius"] == 3 and kw["source"] is g and kw["color"] == PALETTE["n"]
    assert count_state(world, g, "active") == steps_for(300)    # virkt 300 ms
    assert len(world.projectiles) == n


def test_ladles_warning_draws_red_lines():
    world = gryla_world(player_pos=(300, CY))
    g = make_gryla(world)
    force(g, "ladles")
    step(world, g)
    px = emissive_pixels(g)
    red = [p for p, c in px.items() if c == DANGER]
    assert red
    assert max(p[0] for p in red) >= GPOS[0] + 55       # línan nær ~60 px fram


# ── Stapp ─────────────────────────────────────────
def test_stomp_and_summon_never_in_phase_1():
    g = make_gryla(gryla_world(seed=3))
    seq = [g.choose_pattern() for _ in range(2000)]
    assert set(seq) == {"sack", "ladles"}


def stomp_world(dist=60):
    world = gryla_world(player_pos=(GPOS[0] + dist, CY))
    g = make_gryla(world, phase=2)
    return world, g


def test_stomp_ring_grows_90_px_s_to_120():
    world, g = stomp_world(dist=200)
    force(g, "stomp")
    step(world, g, steps_for(700))
    assert g.fsm.state == "active"
    ring = g.stomp_ring
    assert ring is not None and ring.shape == "ring" and ring.thickness == 6
    assert ring.damage == 1 and ring.active_ms == 1300 and ring in world.collision.attacks
    while ring.time_ms < 500 - 1e-6:
        step(world, g)
    assert ring.time_ms == pytest.approx(500, abs=0.01)
    assert ring.radius == pytest.approx(45, abs=0.01)
    # Virki tíminn (1300 ms) endar áður en 120 px næst (120 / 90 = 1333 ms): radíusinn
    # fylgir 90 px/s allan tímann og fer aldrei yfir max_radius.
    radii = []
    for _ in range(200):
        if ring.done:
            break
        step(world, g)
        assert ring.radius == pytest.approx(min(120.0, 90 * ring.time_ms / 1000), abs=0.01)
        radii.append(ring.radius)
    assert ring.done and ring not in world.collision.attacks
    assert max(radii) == pytest.approx(90 * 1.3, abs=0.01) and max(radii) <= 120
    # Klemmt við max_radius ef gjörðin lifði lengur.
    ring.phase, ring.time_ms = "active", 1500.0
    g.stomp_ring = ring
    g._update_ring(FIXED_DT)
    assert ring.radius == 120


def test_stomp_warning_does_not_hurt():
    world, g = stomp_world()
    p = world.player
    p.iframes_ms = 0.0
    hp0 = p.hp
    force(g, "stomp")
    step(world, g)
    assert g.warning is not None and g.warning.radius == 120
    assert emissive_pixels(g)
    step(world, g, steps_for(700) - 2)
    assert p.hp == hp0 and g.fsm.state == "telegraph"


def test_stomp_hits_player_at_60_px_once():
    world, g = stomp_world()
    p = world.player
    p.iframes_ms = 0.0
    hp0 = p.hp
    force(g, "stomp")
    step(world, g, steps_for(700))
    radius_at_hit = None
    for _ in range(steps_for(1300) + 2):
        step(world, g)
        if p.hp != hp0 and radius_at_hit is None:
            radius_at_hit = g.stomp_ring.radius if g.stomp_ring else None
        place(world, (GPOS[0] + 60, CY))
        p.iframes_ms = 0.0
    assert p.hp == hp0 - 1
    assert radius_at_hit is not None and 50 <= radius_at_hit <= 70
    assert len(world.bus.of("player_hit")) == 1


def test_stomp_dash_iframes_dodge_once():
    world, g = stomp_world()
    p = world.player
    hp0 = p.hp
    force(g, "stomp")
    step(world, g, steps_for(700) + steps_for(1300) + 2)
    assert p.hp == hp0
    assert len(world.bus.of("iframe_dodge")) == 1


# ── Kallar á syni sína ────────────────────────────
def test_summon_two_kertasnikir_at_gate():
    world = gryla_world()
    g = make_gryla(world, phase=2)
    assert g.can_use("summon")
    force(g, "summon")
    step(world, g, steps_for(800) - 1)
    assert sons(world) == []
    step(world, g)
    s = sons(world)
    assert len(s) == 2
    assert sorted((e.pos.x, e.pos.y) for e in s) == sorted((v.x, v.y) for v in GATE_INSIDE)
    assert g.can_use("summon") is False


def test_summon_never_more_than_four_alive():
    world = gryla_world()
    g = make_gryla(world, phase=2)
    for i in range(3):
        world.spawn_enemy("kertasnikir", (300 + 10 * i, CY + 40))
    assert g.can_use("summon")
    force(g, "summon")
    step(world, g, steps_for(800))
    assert len(sons(world)) == 4


def test_summon_not_chosen_with_four_alive():
    world = gryla_world()
    g = make_gryla(world, phase=3)
    for i in range(4):
        world.spawn_enemy("kertasnikir", (300 + 10 * i, CY + 40))
    assert g.can_use("summon") is False
    seq = [g.choose_pattern() for _ in range(2000)]
    assert "summon" not in seq
    world.enemies[0].alive = False
    assert g.can_use("summon") is True


def test_summon_cooldown_10_s():
    world = gryla_world()
    g = make_gryla(world, phase=2)
    force(g, "summon")
    step(world, g, steps_for(800))
    assert len(sons(world)) == 2
    for e in world.enemies:
        e.alive = False                                 # synirnir horfnir: aðeins cooldown hindrar
    assert g.can_use("summon") is False
    step(world, g, steps_for(10000) - 5)
    assert g.can_use("summon") is False
    g.last_pattern = None
    seq = [g.choose_pattern() for _ in range(500)]
    assert "summon" not in seq
    step(world, g, 10)
    assert g.can_use("summon") is True


# ── Myrkrið ───────────────────────────────────────
def test_darkness_starts_after_transition_and_warning():
    world = gryla_world()
    g = make_gryla(world)
    world.braziers[0].ignite()
    world.braziers[1].ignite()
    p = world.player
    p.lantern.oil = 100.0
    assert p.lantern.radius() == 120
    g.hp = 577
    step(world, g)
    assert g.fsm.state == "transition" and g.phase == 3
    step(world, g, steps_for(2000))
    assert g.fsm.state == "telegraph" and g.pattern == "darkness"
    pos = Vector2(g.pos)
    step(world, g, steps_for(1000) - 1)
    assert g.pos == pos                                 # stendur kyrr í viðvöruninni
    assert lit_count(world) == 2 and not g.shielded and p.lantern.dim == 1.0
    assert darkness_events(world) == []
    step(world, g)
    assert lit_count(world) == 0
    assert g.shielded and g.invulnerable
    assert p.lantern.dim == 0.5 and p.lantern.radius() == 60
    assert darkness_events(world) == [{"active": True, "lit": 0, "total": 4}]


def test_darkness_no_damage_until_four_lit_then_dazed_double():
    world = gryla_world()
    g = make_gryla(world)
    to_darkness(world, g)
    hp = g.hp
    for i, b in enumerate(world.braziers[:3]):
        b.ignite()
        step(world, g)
        assert darkness_events(world)[-1] == {"active": True, "lit": i + 1, "total": 4}
        assert g.shielded
    assert world.collision.deal_damage(g, 12) == 0
    assert g.hp == hp
    world.braziers[3].ignite()
    step(world, g)
    assert g.fsm.state == "dazed" and g.dazed and not g.shielded
    assert world.player.lantern.dim == 1.0
    assert darkness_events(world)[-1] == {"active": False, "lit": 4, "total": 4}
    assert [e["lit"] for e in darkness_events(world)] == [0, 1, 2, 3, 4]
    assert world.collision.deal_damage(g, 12) == 24
    assert g.hp == hp - 24


def test_daze_lasts_6000_ms_then_darkness_again():
    world = gryla_world()
    g = make_gryla(world)
    to_darkness(world, g)
    for b in world.braziers:
        b.ignite()
    step(world, g)
    assert g.fsm.state == "dazed"
    pos = Vector2(g.pos)
    n = 1 + count_state(world, g, "dazed")
    assert n == steps_for(6000)
    assert g.pos == pos                                 # kyrr í vankinu
    assert g.fsm.state == "telegraph" and g.pattern == "darkness"
    assert g.vulnerable_mult == 1.0 and world.player.lantern.dim == 1.0
    step(world, g, steps_for(1000))
    assert lit_count(world) == 0 and g.shielded
    assert world.player.lantern.dim == 0.5
    assert world.collision.deal_damage(g, 12) == 0
    assert darkness_events(world)[-1] == {"active": True, "lit": 0, "total": 4}


def test_daze_not_over_at_5900_ms():
    world = gryla_world()
    g = make_gryla(world)
    to_darkness(world, g)
    for b in world.braziers:
        b.ignite()
    step(world, g)
    step(world, g, steps_for(5900) - 1)
    assert g.fsm.state == "dazed" and g.vulnerable_mult == 2.0
    assert world.player.lantern.dim == 1.0


def test_daze_stars_drawn():
    world = gryla_world()
    g = make_gryla(world)
    to_darkness(world, g)
    for b in world.braziers:
        b.ignite()
    step(world, g)
    assert g.dazed
    above = [p for p in emissive_pixels(g) if p[1] < g.pos.y - 30]
    assert above


def test_darkness_snuffs_nearest_lit_every_14_s():
    world = gryla_world()
    g = make_gryla(world)
    to_darkness(world, g)
    a, b = world.braziers[0], world.braziers[3]
    a.ignite()
    b.ignite()
    step(world, g, steps_for(14000) - 3)
    assert lit_count(world) == 2
    near = min((a, b), key=lambda br: (br.pos - g.pos).length())
    step(world, g, 4)
    assert lit_count(world) == 1 and not near.lit
    assert darkness_events(world)[-1] == {"active": True, "lit": 1, "total": 4}


def test_darkness_no_snuff_when_none_lit():
    world = gryla_world()
    g = make_gryla(world)
    to_darkness(world, g)
    n = len(world.bus.of("brazier_changed"))
    step(world, g, steps_for(14000) + 10)
    assert lit_count(world) == 0
    assert len(world.bus.of("brazier_changed")) == n
    assert g.shielded


def test_darkness_she_keeps_attacking():
    world = gryla_world()
    g = make_gryla(world)
    to_darkness(world, g)
    hp = g.hp
    pats = []
    prev = g.fsm.state
    for _ in range(steps_for(13000)):
        step(world, g)
        if g.fsm.state == "telegraph" and prev != "telegraph":
            pats.append(g.pattern)
        prev = g.fsm.state
    assert len(pats) >= 5
    assert set(pats) <= set(GCFG["weights"][2])
    assert "darkness" not in pats
    assert g.shielded and g.take_damage(50) is False and g.hp == hp


# ── Dauði ─────────────────────────────────────────
def test_gryla_death_80_silver_dim_reset_and_events():
    world = gryla_world()
    g = make_gryla(world)
    to_darkness(world, g)
    for s in range(2):
        world.spawn_enemy("kertasnikir", (300, CY + 10 * s))
    oil = world.player.lantern.oil
    assert world.player.lantern.dim == 0.5
    for b in world.braziers:
        b.ignite()
    step(world, g)
    g.hp = 5
    assert world.collision.deal_damage(g, 12) == 24
    assert g.dead and g.fsm.state == "death"
    step(world, g)
    defeated = world.bus.of("boss_defeated")
    assert len(defeated) == 1 and defeated[0]["boss_id"] == "gryla"
    assert [(k, a) for k, _, a in world.pickups] == [("silver", SILVER["boss"][2])]
    assert world.pickups[0][2] == 80
    assert world.player.lantern.dim == 1.0
    assert darkness_events(world)[-1]["active"] is False
    assert sons(world) == []                            # synirnir hverfa (án loot)
    assert world.player.lantern.oil == pytest.approx(oil)


def test_gryla_death_in_phase_1_sends_darkness_off():
    world = gryla_world()
    g = make_gryla(world)
    g.hp = 5
    world.collision.deal_damage(g, 10)
    step(world, g)
    assert darkness_events(world) and darkness_events(world)[-1]["active"] is False
    assert world.player.lantern.dim == 1.0


# ── Mynsturval ────────────────────────────────────
@pytest.mark.parametrize("phase", [1, 2, 3])
def test_gryla_pattern_never_twice_in_a_row(phase):
    g = make_gryla(gryla_world(seed=5), phase=phase)
    seq = [g.choose_pattern() for _ in range(2000)]
    assert all(a != b for a, b in zip(seq, seq[1:]))
    assert set(seq) == set(GCFG["weights"][phase - 1])
    assert "darkness" not in seq


def test_gryla_weights():
    assert GCFG["weights"][0] == {"sack": 4, "ladles": 3}
    assert "darkness" not in GCFG["weights"][2]
