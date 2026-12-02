"""Djákninn á Myrká (v3 · V34; PLAN-V3.md, V34): varaboss 1. hæðar.

Djákninn er genginn aftur og tekur alltaf `vulnerable_mult` (½) × damage. Reglan er
hlutur í salnum: kirkjuklukkan (`Bell`, 1 tile innan við eldstæðið fjærst hliðinu).
Haldi Sunna E í `bell.hold_ms` við klukkuna (innan PLAYER["interact_radius"]) og logi
eldstæðið við hana, hringir hún: Djákninn fellur af baki (staðan "dazed", grid
"djakni_fallen") í `bell.stun_ms` og tekur `bell.stun_damage_mult` × damage á meðan; svo
`bell.cooldown_ms[fasi − 1]` þar til hringja má aftur.

Mynstrin (BOSSES["djakni"]["patterns"]):
- `reid` Reið: línuviðvörun þvert yfir salinn (breidd `width`) í `tele` ms; hann ríður hana
  á `speed` px/s þar til hann rekst á vegg eða `active` ms líða; `rides[fasi − 1]` reiðir í
  röð, `gap_ms` á milli og hver með eigin `tele` ms viðvörun. Snerting: `damage`.
- `krumla` Krumla: geiri (`arc`°, `range` px) í `tele` ms; hitti hún dregur hann Sunnu
  `pull_px` að sér (knockback Sunnu, sem stöðvast við vegg og lokað hlið salarins).
- `grafir` Opnar grafir: `count[fasi − 1]` hringir (r `radius`) við Sunnu; eftir höggið situr
  gröfin eftir í `zone_ms` og hægir um `slow` (`world.add_zone`, ekki rautt).
- `mani` Máninn hverfur (frá 2. fasa, `cooldown_ms[fasi − 1]` á milli): hann slekkur á
  eldstæðinu við klukkuna. Viðvörunin (`mani_warning()`) er ekki rauð: loginn flöktir og
  máninn dofnar (addons/show_djakni.py teiknar).

Innkoman (`intro_ms`): hann ríður inn frá hliðinu að upphafsstað sínum í miðjum sal á
`intro_ride_ms` og nemur staðar (nafnspjaldið og kallið í run.py). Hann fer aldrei úr
salnum: eftir hverja hreyfingu er staðan klemmd inn í salinn (`_clamp_hall`).

Allt slembi úr `world.rng` (eins og hinir Bossarnir); ekkert hér breytir vali Bossins.
"""

import math
import types

import pygame
from pygame.math import Vector2

from ...combat.collision import Attack, move_circle, raycast_wall
from ...config import BOSSES, COLORS, PLAYER, TILE
from ...render import anim
from ..entity import Entity
from ..props import Prop
from .base import Boss
from ...core.pgcompat import fill_clipped  # V50: rect klipptur (X27)

anim.STYLES.setdefault("djakni", anim.TROT)     # hreyfistíll (X17: ekki í efnispakkanum)

BOSS_ID = "djakni"
SPRITE = "djakni"
FALLEN_SPRITE = "djakni_fallen"
BELL_SPRITE = "klukka"
DAZED = "dazed"
RINGABLE_STATES = ("idle", "telegraph", "active", "recover")
GRAVE_ZONE = "grof"
GRAVE_TRIES = 24
_EPS = 1e-6

# ── Útlit grafanna: föl móða, EKKI rauð eftir höggið (Zone teiknar annars rauðan hring) ──
GRAVE_MIST = ((0.60, 0.25, 0.0, 1300, "u"), (0.45, 0.30, 2.1, 1700, "g"),
              (0.35, 0.20, 4.2, 1100, "u"))


def _grave_emissive(zone, surf, cam, alpha=None):
    """draw_emissive grafar (sett á eintak Zone): aðeins föl móða, enginn rauður hringur."""
    if not zone.alive:
        return
    cx, cy = zone.pos.x - cam[0], zone.pos.y - cam[1]
    t = zone.age_ms
    for rf, sway, phase, period, key in GRAVE_MIST:
        r = max(1, round(zone.radius * rf))
        a = phase + 2.0 * math.pi * t / period
        ox = math.cos(a) * zone.radius * sway
        oy = math.sin(a * 0.7) * zone.radius * sway
        surf.blit(zone._mist(r, key), (round(cx + ox - r), round(cy + oy - r)),
                  special_flags=pygame.BLEND_RGB_ADD)


# ── Útlit klukkunnar (aðeins teikning) ──
BELL_SWING_MS = 900             # klukkan sveiflast eftir hringingu
BELL_SWING_PX = 2
BELL_SWING_PERIOD_MS = 220
HOLD_BAR_W = 12                 # framvinda E-haldsins: 12 px strik yfir klukkunni
HOLD_BAR_LIFT = 3
HOLD_BAR_COLOR = COLORS["focus"]
HOLD_BAR_BG = (30, 26, 20)


def cfg():
    return BOSSES[BOSS_ID]


def bell_cfg():
    return cfg()["bell"]


def _hall(world):
    floor = getattr(world, "floor", None)
    return getattr(floor, "boss_room", None) if floor is not None else None


def hall_braziers(world):
    """Eldstæði salarins: `world.hall_braziers()` ef það er til, annars `world.braziers`."""
    fn = getattr(world, "hall_braziers", None)
    if callable(fn):
        return list(fn())
    return list(getattr(world, "braziers", ()) or ())


def bell_spot(world):
    """(staður, eldstæði) klukkunnar: eldstæði salarins fjærst hliðinu og 1 tile innan við
    það (á ská að miðju salarins; annars beint inn), á gólf-tile í salnum. None ef enginn
    salur eða ekkert eldstæði."""
    floor = getattr(world, "floor", None)
    hall = _hall(world)
    braziers = hall_braziers(world)
    if floor is None or hall is None or not braziers:
        return None
    gates = getattr(world, "boss_gates", None) or ()
    ref = Vector2(gates[0].pos) if gates else Vector2(hall.center_px())
    brazier = max(braziers, key=lambda b: ((Vector2(b.pos) - ref).length_squared(),
                                           -b.pos.y, -b.pos.x))
    bx, by = floor.tile_at(brazier.pos)
    cx, cy = hall.center_tile()
    sx = (cx > bx) - (cx < bx)
    sy = (cy > by) - (cy < by)
    for dx, dy in ((sx, sy), (sx, 0), (0, sy)):
        if (dx, dy) == (0, 0):
            continue
        tx, ty = bx + dx, by + dy
        if hall.contains_tile(tx, ty) and floor.is_floor_tile(tx, ty) \
                and not floor.is_wall(tx, ty):
            return Vector2((tx + 0.5) * TILE, (ty + 0.5) * TILE), brazier
    return None


def find_bell(world):
    for p in getattr(world, "props", ()) or ():
        if isinstance(p, Bell) and p.alive:
            return p
    return None


def make_bell(world):
    """Klukkan á sínum stað (bell_spot), eða None."""
    spot = bell_spot(world)
    if spot is None:
        return None
    pos, brazier = spot
    return Bell(pos, brazier, world)


# ══ Klukkan ════════════════════════════════════════
class Bell(Prop):
    """Kirkjuklukka salarins (Prop). E haldið `bell.hold_ms` innan interact_radius meðan
    eldstæðið við hana logar og Djákninn má falla → hann fellur af baki."""

    def __init__(self, pos, brazier, world):
        super().__init__(pos, sprite=BELL_SPRITE)
        self.brazier = brazier
        self.world = world
        self.hold_ms = 0.0
        self.cooldown_ms = 0.0
        self.rings = 0
        self.ring_ms = None             # tími frá síðustu hringingu (teikning)

    # ── staða ──
    def boss(self):
        b = getattr(self.world, "boss", None)
        if isinstance(b, Djakni) and b.alive and not b.dead:
            return b
        return None

    @property
    def lit(self):
        """Eldstæðið við klukkuna logar."""
        return bool(getattr(self.brazier, "lit", False))

    @property
    def ready(self):
        boss = self.boss()
        return boss is not None and boss.can_ring() and self.lit and self.cooldown_ms <= 0

    @property
    def prompt_key(self):
        boss = self.boss()
        if boss is None:
            return None
        if not self.lit:
            return "bell_dark"
        if self.cooldown_ms > 0 or not boss.can_ring():
            return None
        return "bell"

    def hold_fraction(self):
        need = float(bell_cfg()["hold_ms"])
        return max(0.0, min(1.0, self.hold_ms / need)) if need > 0 else 1.0

    def interact(self, player):
        """E (ýtt): ekkert gerist fyrr en haldið hefur verið nógu lengi (update)."""

    def _held(self):
        game = getattr(self.world, "game", None)
        inp = getattr(game, "input", None)
        return inp is not None and bool(inp.held("interact"))

    def _near(self):
        p = getattr(self.world, "player", None)
        if p is None or getattr(p, "dead", False):
            return False
        r = float(PLAYER["interact_radius"])
        return (p.pos - self.pos).length_squared() <= r * r + _EPS

    def update(self, dt):
        super().update(dt)
        ms = dt * 1000.0
        if self.cooldown_ms > 0:
            self.cooldown_ms = max(0.0, self.cooldown_ms - ms)
        if self.ring_ms is not None:
            self.ring_ms += ms
        if self.ready and self._near() and self._held():
            self.hold_ms += ms
            if self.hold_ms >= float(bell_cfg()["hold_ms"]) - _EPS:
                self.ring()
        else:
            self.hold_ms = 0.0

    def ring(self):
        """Klukkan hringir: Djákninn fellur af baki og cooldown fasans byrjar."""
        self.hold_ms = 0.0
        boss = self.boss()
        if boss is None or not boss.can_ring():
            return False
        self.cooldown_ms = float(bell_cfg()["cooldown_ms"][boss.phase - 1])
        self.rings += 1
        self.ring_ms = 0.0
        boss.fall_from_horse()
        bus = getattr(self.world, "bus", None)
        if bus is not None and hasattr(bus, "emit"):
            bus.emit("bell_rung", boss_id=BOSS_ID, pos=Vector2(self.pos), phase=boss.phase)
        return True

    # ── teikning ──
    def swing_dx(self):
        t = self.ring_ms
        if t is None or t >= BELL_SWING_MS:
            return 0
        return BELL_SWING_PX if int(t // BELL_SWING_PERIOD_MS) % 2 == 0 else -BELL_SWING_PX

    def draw(self, surf, cam, alpha):
        if not self.sprite or Entity.assets is None:
            return
        sx, sy = self.screen_pos(cam, alpha)
        img = self.sprite_image()
        left, top = self.sprite_topleft(img, sx, sy)
        surf.blit(img, (left + self.swing_dx(), top))

    def draw_emissive(self, surf, cam, alpha):
        if Entity.assets is None or self.hold_ms <= 0:
            return
        sx, sy = self.screen_pos(cam, alpha)
        img = Entity.assets.sprite(self.sprite)
        _left, top = self.sprite_topleft(img, sx, sy)
        x = int(sx) - HOLD_BAR_W // 2
        y = int(top) - HOLD_BAR_LIFT
        fill_clipped(surf, HOLD_BAR_BG, (x, y, HOLD_BAR_W, 2))
        w = int(round(HOLD_BAR_W * self.hold_fraction())) // 2 * 2
        if w > 0:
            fill_clipped(surf, HOLD_BAR_COLOR, (x, y, w, 2))


# ══ Djákninn ═══════════════════════════════════════
class Djakni(Boss):
    boss_id = BOSS_ID

    @classmethod
    def hall_props(cls, world, floor):
        """load_floor (run_boss._hall_props): klukkan í salnum."""
        bell = make_bell(world)
        return [bell] if bell is not None else []

    def __init__(self, world, pos):
        self.warning = None             # línuviðvörun Reiðar (Attack sem aðeins er teiknað)
        self.ride_line = None           # lína Reiðar meðan hann ríður (threat_shapes)
        self.ride_dir = Vector2(1, 0)
        self.ride_sub = None            # "aim" | "ride" | "gap" (meðan Reið er virk)
        self.ride_t = 0.0
        self.ride_n = 0                 # reiðir búnar í þessu mynstri
        self.ride_hit = False
        self.krumla_attack = None
        self.krumla_pulled = False
        self.grave_attacks = []
        self.mani_cd_ms = 0.0
        self.mani_brazier = None
        self.dazed = False
        self.falls = 0
        self.intro_from = None
        super().__init__(world, pos)
        self.vulnerable_mult = float(self.cfg["vulnerable_mult"])
        self.intro_to = Vector2(self.pos)
        self.ensure_bell()

    # ── klukkan ──
    def ensure_bell(self):
        """Klukkan í salnum (hún verður til í load_floor; hér ef Bossinn var þvingaður á
        eftir load_floor). Ekkert án salar."""
        world = self.world
        props = getattr(world, "props", None)
        if not isinstance(props, list) or _hall(world) is None or find_bell(world) is not None:
            return find_bell(world) if isinstance(props, list) else None
        bell = make_bell(world)
        if bell is None:
            return None
        props.append(bell)
        entities = getattr(world, "entities", None)
        if isinstance(entities, list):
            entities.append(bell)
        return bell

    def bell(self):
        return find_bell(self.world)

    def bell_brazier(self):
        b = self.bell()
        return b.brazier if b is not None else None

    def can_ring(self):
        """Má falla af baki: lifandi, ekki fallinn, ekki í innkomu, fasaskiptum né dauða."""
        return (not self.dead and self.alive and not self.dazed
                and self.fsm.state in RINGABLE_STATES)

    def fall_from_horse(self):
        """Klukkan hringdi: árásir falla niður, hann liggur í stun_ms og tekur × 2."""
        if not self.can_ring():
            return False
        bc = bell_cfg()
        self.cancel_attacks(all_phases=True)
        self.pattern = None
        self.dazed = True
        self.falls += 1
        self.vulnerable_mult = float(bc["stun_damage_mult"])
        self.sprite = FALLEN_SPRITE
        self.fsm.set_state(DAZED)
        return True

    def state_dazed(self, dt):
        if self.fsm.elapsed(bell_cfg()["stun_ms"]):
            self._get_up()
            self.fsm.set_state("idle")

    def _get_up(self):
        self.dazed = False
        self.vulnerable_mult = float(self.cfg["vulnerable_mult"])
        self.sprite = SPRITE

    # ── salurinn ──
    def _clamp_hall(self):
        """Staðan klemmd inn í salinn (radíus frá veggjum hans): fer aldrei út."""
        hall = _hall(self.world)
        if hall is None:
            return
        r = min(self.radius, TILE / 2 - 1)
        x0, y0 = hall.x * TILE + r, hall.y * TILE + r
        x1, y1 = (hall.x + hall.w) * TILE - r, (hall.y + hall.h) * TILE - r
        self.pos.x = min(max(self.pos.x, x0), x1)
        self.pos.y = min(max(self.pos.y, y0), y1)

    def _is_wall(self, tx, ty):
        floor = self.world.floor
        return floor is not None and floor.is_wall(tx, ty)

    def _move(self, delta):
        floor = self.world.floor
        if floor is not None:
            self.pos, hx, hy = move_circle(floor.is_wall, self.pos, self.radius, delta)
        else:
            self.pos += Vector2(delta)
            hx = hy = False
        self._clamp_hall()
        return hx or hy

    def _wall_point(self, direction):
        floor = self.world.floor
        if floor is None:
            return self.pos + direction * (TILE * 64)
        far = self.pos + direction * ((floor.w + floor.h) * TILE)
        hit = raycast_wall(floor.is_wall, self.pos, far)
        return Vector2(hit) if hit is not None else far

    def _dir_to_player(self):
        p = self.player
        d = Vector2(p.pos) - self.pos if p is not None else Vector2(0, 0)
        if d.length_squared() <= 1e-9:
            d = Vector2(self.facing, 0)
        return d.normalize()

    # ── Innkoman: ríður inn frá hliðinu ──
    def _intro_start(self):
        hall = _hall(self.world)
        gates = getattr(self.world, "boss_gates", None) or ()
        floor = self.world.floor
        if hall is None or not gates or floor is None:
            return Vector2(self.intro_to)
        gate = gates[0]
        best = None
        for tx, ty in gate.tiles:
            for dx, dy in ((0, 1), (0, -1), (1, 0), (-1, 0)):
                ix, iy = tx + dx, ty + dy
                if hall.contains_tile(ix, iy) and not floor.is_wall(ix, iy):
                    c = Vector2((ix + 0.5) * TILE, (iy + 0.5) * TILE)
                    key = ((c - self.intro_to).length_squared(), iy, ix)
                    if best is None or key < best[0]:
                        best = (key, c)
        return best[1] if best is not None else Vector2(self.intro_to)

    def intro_ms(self):
        """Tími frá upphafi innkomu (ms) meðan hann er í innkomu, annars None."""
        if self.dead or self.fsm.state != "intro":
            return None
        return self.fsm.time_ms

    def state_intro(self, dt):
        if self.intro_from is None:
            self.intro_from = self._intro_start()
            self.pos = Vector2(self.intro_from)
            self.prev_pos = Vector2(self.pos)
        ride = float(self.cfg["intro_ride_ms"])
        t = min(1.0, self.fsm.time_ms / ride) if ride > 0 else 1.0
        u = 1.0 - (1.0 - t) ** 2                      # hægir á sér undir lokin
        self.pos = self.intro_from + (self.intro_to - self.intro_from) * u
        self._clamp_hall()
        super().state_intro(dt)

    def skip_intro(self):
        self.pos = Vector2(self.intro_to)
        self.prev_pos = Vector2(self.pos)
        super().skip_intro()

    # ── Reið ──
    def _rides(self):
        return int(self.pattern_cfg("reid")["rides"][self.phase - 1])

    def _aim_ride(self):
        c = self.pattern_cfg("reid")
        self.ride_dir = self._dir_to_player()
        self.warning = Attack("segment", damage=0, telegraph_ms=c["tele"], active_ms=0,
                              source=self, p0=Vector2(self.pos),
                              p1=self._wall_point(self.ride_dir), width=c["width"])
        if self.ride_n > 0:
            self.emit_telegraph()           # hver reið fær eigin viðvörun (og hljóð)
        self.ride_sub = "aim"
        self.ride_t = 0.0

    def tele_reid(self):
        self.ride_n = 0
        self._aim_ride()

    def telegraph_reid(self, dt):
        if self.warning is not None:
            self.warning.update(dt)

    def enter_active_reid(self):
        self.active_ms = 1e9                # Reiðin lýkur sjálf (end_active)
        self._start_ride()

    def _start_ride(self):
        c = self.pattern_cfg("reid")
        self.warning = None
        self.ride_sub = "ride"
        self.ride_t = 0.0
        self.ride_hit = False
        self.ride_line = Attack("segment", damage=c["damage"], telegraph_ms=0, active_ms=1e9,
                                source=self, p0=Vector2(self.pos),
                                p1=self._wall_point(self.ride_dir), width=c["width"])
        self.ride_line.phase = "active"

    def active_reid(self, dt):
        c = self.pattern_cfg("reid")
        ms = dt * 1000.0
        self.ride_t += ms
        sub = self.ride_sub
        if sub == "ride":
            hit_wall = self._move(self.ride_dir * (c["speed"] * dt))
            if self.ride_line is not None:
                self.ride_line.p0 = Vector2(self.pos)
            self._ride_contact(c)
            if hit_wall or self.ride_t >= c["active"] - _EPS:
                self.ride_n += 1
                self.ride_line = None
                if self.ride_n >= self._rides():
                    self.ride_sub = None
                    self.end_active()
                    return
                self.ride_sub = "gap"
                self.ride_t = 0.0
        elif sub == "gap":
            if self.ride_t >= c["gap_ms"] - _EPS:
                self._aim_ride()
        elif sub == "aim":
            if self.warning is not None:
                self.warning.update(dt)
            if self.ride_t >= c["tele"] - _EPS:
                self._start_ride()

    def _ride_contact(self, c):
        if self.ride_hit or not self.player_alive():
            return
        p = self.player
        if (p.pos - self.pos).length() > c["width"] / 2 + p.radius:
            return
        if p.invulnerable:
            self.ride_hit = True
            self._emit("iframe_dodge", source_id=self.source_id)
        elif p.take_damage(c["damage"], self):
            self.ride_hit = True

    def exit_recover_reid(self):
        self.ride_sub = None

    # ── Krumla ──
    def tele_krumla(self):
        c = self.pattern_cfg("krumla")
        d = self._dir_to_player()
        self.krumla_pulled = False
        self.krumla_attack = self.add_attack(Attack(
            "sector", damage=c["damage"], telegraph_ms=c["tele"], active_ms=c["active"],
            source=self, origin=Vector2(self.pos),
            direction_deg=math.degrees(math.atan2(d.y, d.x)), arc_deg=c["arc"],
            range_px=c["range"]))

    def _krumla_pull(self):
        a = self.krumla_attack
        if a is None or self.krumla_pulled or not a.resolved or a.dodged:
            return
        self.krumla_pulled = True
        p = self.player
        if p is None or getattr(p, "dead", False):
            return
        d = self.pos - p.pos
        dist = d.length()
        room = dist - (self.radius + p.radius)
        pull = min(float(self.pattern_cfg("krumla")["pull_px"]), room)
        if pull <= 0 or dist <= 1e-9:
            return
        p.apply_knockback(d / dist * pull)

    def active_krumla(self, dt):
        self._krumla_pull()

    def recover_krumla(self, dt):
        self._krumla_pull()

    def exit_recover_krumla(self):
        self._krumla_pull()
        self.krumla_attack = None

    # ── Opnar grafir ──
    def _grave_ok(self, pos, taken, r):
        floor = self.world.floor
        hall = _hall(self.world)
        if floor is None:
            return True
        tx, ty = floor.tile_at(pos)
        if not floor.in_bounds(tx, ty) or not floor.is_floor_tile(tx, ty) \
                or floor.is_wall(tx, ty):
            return False
        if hall is not None and not hall.contains_tile(tx, ty):
            return False
        return all((pos - q).length_squared() >= (1.5 * r) ** 2 for q in taken)

    def grave_spots(self):
        c = self.pattern_cfg("grafir")
        n = int(c["count"][self.phase - 1])
        r = float(c["radius"])
        rng = self.world.rng
        center = Vector2(self.player.pos) if self.player is not None else Vector2(self.pos)
        spots = [center]
        lo, hi = c["spread"]
        for _ in range(n - 1):
            pick = None
            for _ in range(GRAVE_TRIES):
                a = rng.uniform(0.0, 2.0 * math.pi)
                d = rng.uniform(lo, hi)
                pos = center + Vector2(math.cos(a), math.sin(a)) * d
                if self._grave_ok(pos, spots, r):
                    pick = pos
                    break
            spots.append(pick if pick is not None else Vector2(center))
        return spots

    def tele_grafir(self):
        c = self.pattern_cfg("grafir")
        self.grave_attacks = [
            self.add_attack(Attack("circle", damage=c["damage"], telegraph_ms=c["tele"],
                                   active_ms=c["active"], source=self, center=pos,
                                   radius=c["radius"]))
            for pos in self.grave_spots()]

    def enter_active_grafir(self):
        c = self.pattern_cfg("grafir")
        add_zone = getattr(self.world, "add_zone", None)
        if add_zone is not None:
            for a in self.grave_attacks:
                zone = add_zone(kind=GRAVE_ZONE, pos=Vector2(a.center), radius=c["radius"],
                                ms=c["zone_ms"], slow=c["slow"], source=self)
                if zone is not None and hasattr(zone, "_mist"):
                    zone.draw_emissive = types.MethodType(_grave_emissive, zone)
        self.grave_attacks = []

    # ── Máninn hverfur ──
    def can_use(self, pattern):
        if pattern == "mani":
            b = self.bell_brazier()
            return self.phase >= 2 and self.mani_cd_ms <= 0 and b is not None and b.lit
        return True

    def tele_mani(self):
        self.mani_brazier = self.bell_brazier()

    def mani_warning(self):
        """Viðvörun Mánans (ekki rauð): True meðan hann býr sig undir að slökkva."""
        return (not self.dead and self.pattern == "mani"
                and self.fsm.state == "telegraph")

    def enter_active_mani(self):
        c = self.pattern_cfg("mani")
        self.mani_cd_ms = float(c["cooldown_ms"][self.phase - 1])
        b = self.mani_brazier or self.bell_brazier()
        if b is not None and b.lit:
            b.snuff()
            self._emit("moon_hidden", boss_id=self.boss_id)
        self.mani_brazier = None

    # ── Lotan ──
    def cancel_attacks(self, all_phases=False):
        super().cancel_attacks(all_phases)
        self.warning = None
        self.ride_line = None
        self.ride_sub = None
        self.krumla_attack = None
        self.grave_attacks = []
        self.mani_brazier = None

    def enter_idle(self):
        super().enter_idle()
        self.warning = None
        self.ride_line = None
        self.ride_sub = None

    def state_idle(self, dt):
        super().state_idle(dt)
        self._clamp_hall()

    def threat_shapes(self):
        """Viðvörun Reiðar (warning) og, meðan hann ríður, lína reiðarinnar (Attack sem
        aðeins er lesið; skynjun V17 og invariant I08). Breytir engu."""
        if self.dead:
            return []
        shapes = super().threat_shapes()
        if self.ride_sub == "ride" and self.ride_line is not None:
            shapes.append(self.ride_line)
        return shapes

    def die(self, source=None):
        if self.dead:
            return
        self.dazed = False
        self.sprite = SPRITE
        super().die(source)

    def update(self, dt):
        if not self.dead:
            self.mani_cd_ms = max(0.0, self.mani_cd_ms - dt * 1000.0)
        super().update(dt)
        if not self.dead:
            self._clamp_hall()

    # ── Teikning ──
    def draw_emissive(self, surf, cam, alpha):
        super().draw_emissive(surf, cam, alpha)
        if self.dead or not self.seen():
            return
        if self.warning is not None:
            self.warning.draw_emissive(surf, cam, alpha)
        if self.dazed:
            self.draw_stun_stars(surf, cam, alpha)


__all__ = ["BOSS_ID", "Bell", "Djakni", "bell_spot", "find_bell", "make_bell"]
