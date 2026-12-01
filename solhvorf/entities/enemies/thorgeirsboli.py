"""Þorgeirsboli (áfangi 2, P22): valfrjáls áskorun á 2. og 3. hæð.

Þjóðtrúin: Þorgeir galdramaður fló kálf lifandi og sendi hann á konu sem hafði
hryggbrotið hann. Bolinn gengur aftur, fleginn, og DREGUR HÚÐINA á eftir sér á
halanum. Reglan í leiknum: **hann dregur húðina á eftir sér: slóðin hægir á þér.**

Hann er ekki í pool né bylgjum: viðbótin `boli` (addons/boli.py) lætur húðina liggja
í stærsta bardagaherbergi hæðarinnar og kallar hann fram þegar Sunna togar í hana.

Stöður: idle → chase → windup → charge (→ slide á svelli) → stunned / recover;
chase → telegraph → active (baulið) → recover; wait (Sunna utan herbergisins);
fetch (sækir húðina sína eftir innkomuna).

- **Húðslóðin:** húðin hangir í taug (cfg["rope_px"]) aftan í honum. Á hverjum
  cfg["trail_step_px"] sem hún dregst verður til svæði (TrailZone, radíus
  cfg["trail_radius"], lifir cfg["trail_ms"]) sem hægir á Sunnu um cfg["trail_slow"]
  (ekkert damage). Mest cfg["trail_max"] svæði; elsta hverfur. Svæðin fara í
  `world.zones` (RunState.apply_zones hægir á Sunnu) en teikna ekkert þar: viðbótin
  teiknar slóðina sem dökka, raka rák á gólfinu (ekki rauða: hún meiðir ekki).
- **Áhlaup:** innan cfg["trigger_dist"] (og ekki nær en cfg["charge_min_dist"]):
  aðdragandi cfg["windup_ms"] með rauðri línuviðvörun, cfg["charge_len"] px löng og
  cfg["charge_width"] px breið, í átt að Sunnu eins og hún var þegar aðdragandinn
  hófst. Svo hleypur hann eftir línunni á cfg["charge_speed"]: cfg["damage"] damage
  ef hann snertir hana (mest einu sinni; snertifjarlægð er hálf breidd línunnar +
  radíus Sunnu, svo aðeins það sem línan sýnir meiðir). Lendi hann á vegg (eða á
  brún herbergisins sem hann er bundinn við): vankaður í cfg["stun_ms"] og tekur
  cfg["stun_damage_mult"] × damage á meðan (eins og Nykur). Endi línan á svelli
  rennur hann cfg["ice_slide_px"] lengra og hægir á sér (rennslið meiðir ekki).
- **Baul:** standi Sunna innan cfg["roar_dist"] í cfg["roar_after_ms"]: aðdragandi
  cfg["roar_windup_ms"] með rauðri hringviðvörun (radíus cfg["roar_radius"]) um hann,
  svo cfg["roar_damage"] damage og bakslag (cfg["roar_push_px"]) frá honum.
- **Blossi** vankar hann EKKI, en slóðin innan FLARE["radius"] brennur upp strax.
- **Herbergið:** `bind_room(room)` bindur hann við herbergið: hann fer aldrei út fyrir
  innra gólf þess. Sé Sunna utan þess stendur hann við brúnina næst henni (í dyrunum)
  og læknast um cfg["heal_per_s"] HP/s. (P28) **Það er aðeins hægt að meiða hann innan úr herberginu
  hans:** meðan Sunna er utan þess tekur hann EKKERT damage (hvorki af vopni né skotum)
  og sést sem hálfgegnsær, dökkur skuggi með glóandi augu; högg sem lendir á honum gefur
  daufan „klang“-neista (engin damage-tala). Þegar hún stígur inn aftur líða
  cfg["reenter_ms"] áður en hann getur ráðist á hana.
- **Verðlaun** (eigin slembiröð, ekki world.rng): silfur cfg["silver"] í EINUM pickup,
  eitt hjarta (cfg["heart_hp"] líf) og, ef viðbótin `staves` er til,
  `drop_page(pos)` (Rauðskinnublað).
"""

import math
import random
from collections import deque

import pygame
from pygame.math import Vector2

from ...combat.collision import Attack, move_circle, raycast_wall, telegraph_blink_on
from ...config import ENEMIES, FLARE, TILE
from ...sprites import EXTRA_SPRITES
from ...world.floor import T_ICE
from ..entity import Entity
from .base import Enemy

# ══ Gögn pakkans eru í config.py (ENEMIES["thorgeirsboli"]), strings.py (ENEMY_NAMES)
# og sprites.py (kafli P22 í EXTRA_SPRITES: thorgeirsboli, b_hud_dregin).

_TIMER_EPS_MS = 1e-6
_FAR_TILES = 64

# ── Útlit (ekki spilun) ──
ROPE_COLOR = "#2A2E3F"          # taugin milli halans og húðarinnar (PALETTE["x"])
TAIL_TIP = (2, 16)              # halaendinn í gridinu (x, y), snýr til hægri
BURN_MS = 320                   # slóð sem Blossi brennir: glæður í 320 ms
BURN_COLOR = (150, 70, 20)      # dauf glóð (ADD-lagið; ekki rauð)
_DRAG_SPRITE = "b_hud_dregin"
# P28 · skuggi meðan Sunna er utan herbergisins (útlit, ekki spilun)
SHADOW_MULT = (46, 44, 60, 150)  # RGBA-margföldun: dökkur og hálfgegnsær
CLANG_MS = 180.0                 # „klang“-neistinn
CLANG_COLOR = (120, 124, 140)    # daufur grár (ADD-lagið; ekki rauður)
CLANG_RAYS = ((1, 0), (-1, 0), (0, 1), (0, -1), (1, 1), (-1, -1), (1, -1), (-1, 1))
_shadow_cache = {}


class TrailZone:
    """Eitt svæði húðslóðarinnar. Sama viðmót og states.run.Zone (pos, radius, drain,
    slow, alive, contains, update, draw_emissive) svo RunState.apply_zones hægi á
    Sunnu; bolinn sjálfur lætur það eldast (`tick`), RunState.update gerir ekkert, og
    það teiknar ekkert á emissive-lagið (viðbótin teiknar rákina á gólfið)."""

    __slots__ = ("kind", "pos", "radius", "ms", "drain", "slow", "source", "age_ms",
                 "seq")

    def __init__(self, pos, radius, ms, slow, source=None, seq=0):
        self.kind = "boli_trail"
        self.pos = Vector2(pos)
        self.radius = float(radius)
        self.ms = float(ms)
        self.drain = 0.0
        self.slow = float(slow)
        self.source = source
        self.age_ms = 0.0
        self.seq = int(seq)             # raðnúmer (útlit: sama rák, sama mynstur)

    @property
    def alive(self):
        return self.age_ms < self.ms - _TIMER_EPS_MS

    @property
    def life(self):
        """1 → 0 eftir aldri."""
        return max(0.0, 1.0 - self.age_ms / self.ms) if self.ms > 0 else 0.0

    def contains(self, pos):
        return (Vector2(pos) - self.pos).length_squared() <= self.radius * self.radius

    def update(self, dt):
        """RunState kallar á þetta; bolinn lætur svæðin eldast sjálfur (tick)."""

    def tick(self, dt):
        self.age_ms += dt * 1000.0

    def kill(self):
        self.age_ms = self.ms

    def draw_emissive(self, surf, cam, alpha=None):
        """Ekkert rautt: slóðin meiðir ekki (viðbótin teiknar hana á gólfið)."""


def clip_segment_to_rect(p0, p1, rect):
    """Hluti p0→p1 innan rect (x0, y0, x1, y1): (t1, endapunktur), t1 ∈ [0, 1].
    p0 er inni í rect (klemmt áður)."""
    x0, y0, x1, y1 = rect
    d = Vector2(p1) - Vector2(p0)
    t1 = 1.0
    for p, q in ((-d.x, p0.x - x0), (d.x, x1 - p0.x), (-d.y, p0.y - y0), (d.y, y1 - p0.y)):
        if p > 0:
            t = q / p
            if t < t1:
                t1 = max(0.0, t)
    return t1, Vector2(p0) + d * t1


class Thorgeirsboli(Enemy):
    enemy_id = "thorgeirsboli"

    def __init__(self, world, pos, biome_index=None, elite=False):
        super().__init__(world, pos, biome_index=biome_index, elite=False)
        cfg = self.cfg
        self.charge_dir = Vector2(1, 0)
        self.warning = None             # línuviðvörun áhlaupsins (Attack sem aðeins er teiknað)
        self.charge_end = Vector2(self.pos)
        self.charge_len = 0.0           # lengd línunnar (klippt við vegg og herbergi)
        self.charge_blocked = False     # línan endar á vegg / brún herbergis
        self.charge_traveled = 0.0
        self.slide_left = 0.0
        self.wall_stun_ms = 0.0
        self._charge_resolved = False
        self.charge_cd_ms = float(cfg["charge_first_ms"])
        self.near_ms = 0.0              # samfelldur tími Sunnu innan roar_dist
        self._pushed = False
        self.room = None
        self.room_rect = None           # (x0, y0, x1, y1) px: innra gólf herbergisins
        self._heal_acc = 0.0
        # Húðin og slóðin
        self.hide_on = True             # húðin hangir aftan í honum
        self.hide_pos = self.pos - Vector2(cfg["rope_px"], 0)
        self._hide_travel = 0.0
        self._trail_seq = 0
        self.trail = deque()
        self.burnt = []                 # [pos, ms] glæður brenndrar slóðar (útlit)
        self.fetch_target = None        # húðin á gólfinu (innkoman)
        self.on_fetched = None          # kallað þegar hann bítur í húðina
        self._fetch_ms = 0.0
        self.loot_rng = None            # viðbótin getur gefið eigin slembiröð
        # P28: aðeins hægt að meiða hann innan úr herberginu
        self.reenter_ms = 0.0           # eftir að Sunna stígur inn: engin árás fyrr en 0
        self._was_in = None             # var Sunna inni í síðasta skrefi (None: óþekkt)
        self.clang = None               # [pos, ms] „klang“-neisti (útlit)

    # ── Hreyfing ──────────────────────────────────
    @property
    def wall_radius(self):
        return float(self.cfg["wall_radius"])

    def _move_by(self, delta):
        """Á móti veggjum er hann mjórri en hitbox-ið (cfg["wall_radius"]): svo stór
        skrokkur festist annars í skörðum milli súlna."""
        floor = self.world.floor
        if floor is not None:
            self.pos, _, _ = move_circle(floor.is_wall, self.pos, self.wall_radius, delta)
        else:
            self.pos += Vector2(delta)

    # ── Herbergið ─────────────────────────────────
    def bind_room(self, room):
        """Bundinn við innra gólf herbergisins (px-rétthyrningur)."""
        self.room = room
        if room is None:
            self.room_rect = None
            return
        self.room_rect = (room.x * TILE, room.y * TILE,
                          (room.x + room.w) * TILE, (room.y + room.h) * TILE)

    def inner_rect(self):
        if self.room_rect is None:
            return None
        x0, y0, x1, y1 = self.room_rect
        m = self.radius + self.cfg["room_eps"]
        return (x0 + m, y0 + m, x1 - m, y1 - m)

    def clamp_point(self, pos):
        rect = self.inner_rect()
        if rect is None:
            return Vector2(pos)
        x0, y0, x1, y1 = rect
        return Vector2(min(max(pos[0], x0), x1), min(max(pos[1], y0), y1))

    def clamp_to_room(self):
        """Staðan klemmd inn í herbergið (eftir hreyfingu, knockback og sundurýtingu)."""
        if self.room_rect is None:
            return False
        c = self.clamp_point(self.pos)
        if c == self.pos:
            return False
        self.pos = c
        return True

    def player_in_room(self):
        p = self.player
        if p is None or getattr(p, "dead", False):
            return False
        if self.room_rect is None:
            return True
        x0, y0, x1, y1 = self.room_rect
        return x0 <= p.pos.x < x1 and y0 <= p.pos.y < y1

    @property
    def shielded(self):
        """P28 · Sunna er utan herbergisins hans: hann tekur ekkert damage."""
        return self.room_rect is not None and not self.dead and not self.player_in_room()

    def take_damage(self, amount, source=None):
        if self.shielded:
            self._clang(source)
            return False
        return super().take_damage(amount, source)

    def _clang(self, source):
        pos = Vector2(self.pos)
        sp = getattr(source, "pos", None)
        if sp is not None:
            d = Vector2(sp) - pos
            if d.length_squared() > 1e-9:
                pos += d.normalize() * self.radius
        self.clang = [pos, CLANG_MS]

    def can_attack(self):
        return self.reenter_ms <= _TIMER_EPS_MS

    # ── Slóðin ────────────────────────────────────
    def _world_zones(self):
        zones = getattr(self.world, "zones", None)
        return zones if isinstance(zones, list) else None

    def _drop_trail(self):
        cfg = self.cfg
        while len(self.trail) >= cfg["trail_max"]:
            old = self.trail.popleft()
            old.kill()
        self._trail_seq += 1
        z = TrailZone(self.hide_pos, cfg["trail_radius"], cfg["trail_ms"], cfg["trail_slow"],
                      source=self, seq=self._trail_seq)
        self.trail.append(z)
        zones = self._world_zones()
        if zones is not None:
            zones.append(z)
        return z

    def _update_hide(self):
        """Húðin í taug: dregst á eftir þegar taugin strekkist; slóð á trail_step_px."""
        if not self.hide_on:
            return
        rope = self.cfg["rope_px"]
        d = self.hide_pos - self.pos
        dist = d.length()
        if dist <= rope:
            return
        new = self.pos + (d / dist) * rope if dist > 0 else self.pos - Vector2(rope, 0)
        self._hide_travel += (new - self.hide_pos).length()
        self.hide_pos = new
        step = self.cfg["trail_step_px"]
        while self._hide_travel >= step:
            self._hide_travel -= step
            self._drop_trail()

    def _age_trail(self, dt):
        if self.burnt:
            for b in self.burnt:
                b[1] -= dt * 1000.0
            self.burnt = [b for b in self.burnt if b[1] > 0]
        if not self.trail:
            return
        for z in self.trail:
            z.tick(dt)
        while self.trail and not self.trail[0].alive:
            self.trail.popleft()
        if any(not z.alive for z in self.trail):
            self.trail = deque(z for z in self.trail if z.alive)

    def burn_trail(self, center, radius):
        """Blossi: svæði slóðarinnar innan radius frá center hverfa strax. Skilar fjölda."""
        center = Vector2(center)
        r2 = float(radius) ** 2
        n = 0
        for z in self.trail:
            if z.alive and (z.pos - center).length_squared() <= r2:
                z.kill()
                self.burnt.append([Vector2(z.pos), float(BURN_MS)])
                n += 1
        if n:
            self.trail = deque(z for z in self.trail if z.alive)
            zones = self._world_zones()
            if zones is not None:
                zones[:] = [z for z in zones if z.alive]
        return n

    def clear_trail(self):
        for z in self.trail:
            z.kill()
        self.trail.clear()

    def live_trail(self):
        return [z for z in self.trail if z.alive]

    # ── Hjálparföll áhlaups ───────────────────────
    def _plan_charge(self, direction):
        cfg = self.cfg
        p0 = Vector2(self.pos)
        far = p0 + direction * cfg["charge_len"]
        blocked = False
        floor = self.world.floor
        if floor is not None:
            hit = raycast_wall(floor.is_wall, p0, far)
            if hit is not None:
                far = Vector2(hit)
                blocked = True
        rect = self.inner_rect()
        if rect is not None:
            t, clipped = clip_segment_to_rect(p0, far, rect)
            if t < 1.0 - 1e-9:
                far = clipped
                blocked = True
        self.charge_end = far
        self.charge_len = (far - p0).length()
        self.charge_blocked = blocked

    def _on_ice(self):
        floor = self.world.floor
        if floor is None:
            return False
        tx, ty = floor.tile_at(self.pos)
        return floor.in_bounds(tx, ty) and floor.tiles[ty][tx] == T_ICE

    # ── Stöður ────────────────────────────────────
    def state_idle(self, dt):
        if self.sees_player() and self.player_in_room():
            self.fsm.set_state("chase")

    def state_chase(self, dt):
        p = self.player
        if p is None:
            return
        if not self.player_in_room():
            self.fsm.set_state("wait")
            return
        cfg = self.cfg
        dist = self.dist_to(p)
        if (self.player_alive() and self.can_attack()
                and self.near_ms >= cfg["roar_after_ms"] - _TIMER_EPS_MS):
            self.fsm.set_state("telegraph")
            return
        if (self.player_alive() and self.can_attack() and self.charge_cd_ms <= 0
                and cfg["charge_min_dist"] <= dist <= cfg["trigger_dist"]
                and self.has_los(p)):
            self.fsm.set_state("windup")
            return
        if dist > cfg["charge_min_dist"] * 0.5:
            self.steer_to(self.clamp_point(p.pos), dt)

    def state_wait(self, dt):
        """Sunna utan herbergisins: stendur við brúnina næst henni og læknast hægt
        (P28: meðan hún er úti tekur hann ekkert damage, sjá `shielded`)."""
        if self.player_in_room():
            self.fsm.set_state("chase")
            return
        p = self.player
        if p is not None:
            goal = self.clamp_point(p.pos)
            if (goal - self.pos).length() > 2.0:
                self.steer_to(goal, dt)
        self._heal(dt)

    def _heal(self, dt):
        if self.hp >= self.max_hp:
            self._heal_acc = 0.0
            return
        self._heal_acc += self.cfg["heal_per_s"] * dt
        whole = int(self._heal_acc)
        if whole > 0:
            self._heal_acc -= whole
            self.hp = min(self.max_hp, self.hp + whole)

    def state_fetch(self, dt):
        """Innkoman: hleypur að húðinni sinni og bítur í hana."""
        self._fetch_ms += dt * 1000.0
        target = self.fetch_target
        cfg = self.cfg
        if target is None:
            self._attach_hide()
            return
        if ((self.pos - target).length() <= cfg["fetch_reach"] + self.radius
                or self._fetch_ms >= cfg["fetch_max_ms"]):
            self._attach_hide()
            return
        self.steer_to(target, dt, speed=cfg["fetch_speed"] * self.dark_mult)

    def _attach_hide(self):
        target = self.fetch_target
        self.fetch_target = None
        self.hide_on = True
        if target is not None:
            self.hide_pos = Vector2(target)
        self._hide_travel = 0.0
        cb = self.on_fetched
        self.on_fetched = None
        if cb is not None:
            cb(self)
        self.fsm.set_state("chase" if self.player_in_room() else "wait")

    def enter_windup(self):
        self.emit_telegraph()
        p = self.player
        d = (Vector2(p.pos) - self.pos) if p is not None else Vector2(0, 0)
        if d.length_squared() <= 1e-9:
            d = Vector2(self.facing, 0)
        self.charge_dir = d.normalize()
        if self.charge_dir.x > 0:
            self.facing = 1
        elif self.charge_dir.x < 0:
            self.facing = -1
        self._plan_charge(self.charge_dir)
        self.warning = Attack("segment", damage=0, telegraph_ms=self.cfg["windup_ms"],
                              active_ms=0, source=self, p0=Vector2(self.pos),
                              p1=Vector2(self.charge_end), width=self.cfg["charge_width"])

    def state_windup(self, dt):
        if self.warning is not None:
            self.warning.update(dt)
        if self.fsm.elapsed(self.cfg["windup_ms"]):
            self.fsm.set_state("charge")

    def exit_windup(self):
        self.warning = None

    def enter_charge(self):
        self._charge_resolved = False
        self.charge_traveled = 0.0

    def _step_line(self, dist):
        """Færir um dist eftir charge_dir; skilar (færsla, vegg-hit)."""
        floor = self.world.floor
        delta = self.charge_dir * dist
        before = Vector2(self.pos)
        if floor is not None:
            self.pos, hit_x, hit_y = move_circle(floor.is_wall, self.pos, self.wall_radius,
                                                 delta)
        else:
            self.pos += delta
            hit_x = hit_y = False
        clamped = self.clamp_to_room()
        return (self.pos - before).length(), (hit_x or hit_y or clamped)

    def state_charge(self, dt):
        cfg = self.cfg
        left = self.charge_len - self.charge_traveled
        step = min(left, cfg["charge_speed"] * self.slow_mult * dt)
        moved, hit = self._step_line(step) if step > 0 else (0.0, False)
        self.charge_traveled += moved
        self._charge_contact()
        done = self.charge_traveled >= self.charge_len - 1e-6
        if hit or (done and self.charge_blocked):
            self._hit_wall()
            return
        if done:
            if self._on_ice() and cfg["ice_slide_px"] > 0:
                self.slide_left = float(cfg["ice_slide_px"])
                self.fsm.set_state("slide")
            else:
                self._end_charge()

    def state_slide(self, dt):
        """Svell: rennur áfram og hægir á sér línulega (meiðir ekki)."""
        cfg = self.cfg
        total = float(cfg["ice_slide_px"])
        speed = cfg["charge_speed"] * max(0.15, self.slide_left / total)
        step = min(self.slide_left, speed * dt)
        moved, hit = self._step_line(step)
        self.slide_left -= max(step, 1e-6)
        if hit:
            self._hit_wall()
            return
        if self.slide_left <= 1e-6:
            self._end_charge()

    def _end_charge(self):
        self.charge_cd_ms = float(self.cfg["charge_cd_ms"])
        self.fsm.set_state("recover")

    def _charge_contact(self):
        if self._charge_resolved or not self.player_alive():
            return
        p = self.player
        reach = self.cfg["charge_width"] / 2.0 + p.radius
        if (p.pos - self.pos).length() > reach:
            return
        if p.invulnerable:
            self._charge_resolved = True
            self._emit("iframe_dodge", source_id=self.source_id)
        elif p.take_damage(self.cfg["damage"], self):
            self._charge_resolved = True

    def _hit_wall(self):
        cfg = self.cfg
        self.charge_cd_ms = float(cfg["charge_cd_ms"])
        self.wall_stun_ms = float(cfg["stun_ms"])
        self.vulnerable_mult = float(cfg["stun_damage_mult"])
        self.stun(cfg["stun_ms"])
        self.fsm.set_state("stunned")

    def enter_stunned(self):
        super().enter_stunned()
        self.warning = None

    def exit_stunned(self):
        self.wall_stun_ms = 0.0
        self.vulnerable_mult = 1.0

    # ── Baulið ────────────────────────────────────
    def enter_telegraph(self):
        self.emit_telegraph()
        cfg = self.cfg
        self._pushed = False
        self.near_ms = 0.0
        self.add_attack(Attack("circle", damage=cfg["roar_damage"],
                               telegraph_ms=cfg["roar_windup_ms"],
                               active_ms=cfg["roar_active_ms"], source=self,
                               center=Vector2(self.pos), radius=cfg["roar_radius"]))

    def state_telegraph(self, dt):
        if self.fsm.elapsed(self.cfg["roar_windup_ms"]):
            self.fsm.set_state("active")

    def state_active(self, dt):
        a = self.attack
        if a is not None and a.resolved and not a.dodged and not self._pushed:
            self._push_player()
        if self.fsm.elapsed(self.cfg["roar_active_ms"]):
            if a is not None and a.resolved and not a.dodged and not self._pushed:
                self._push_player()
            self.attack = None
            self.fsm.set_state("recover")

    def _push_player(self):
        self._pushed = True
        p = self.player
        if p is None:
            return
        away = p.pos - self.pos
        if away.length_squared() <= 1e-9:
            away = Vector2(self.facing, 0)
        p.apply_knockback(away.normalize() * self.cfg["roar_push_px"])

    def windup_total_ms(self):
        if self.fsm.state == "telegraph":
            return float(self.cfg["roar_windup_ms"])
        return float(self.cfg["windup_ms"])

    def state_recover(self, dt):
        key = "roar_recover_ms" if self.fsm.prev_state == "active" else "recover_ms"
        if self.fsm.elapsed(self.cfg[key]):
            self.fsm.set_state(self.resume_state())

    def resume_state(self):
        if self.fetch_target is not None:
            return "fetch"
        return "chase" if self.player_in_room() else "wait"

    def state_attack(self, dt):
        self.fsm.set_state(self.resume_state())

    # ── Viðbrögð ──────────────────────────────────
    def on_flare(self):
        """Vankast ekki; slóðin innan Blossans brennur upp."""
        if self.dead:
            return
        p = self.player
        if p is not None:
            self.burn_trail(p.pos, FLARE["radius"])

    def on_hurt(self, amount, source):
        if self.fsm.state == "idle" and self.player_in_room():
            self.fsm.set_state("chase")

    def die(self, source=None):
        if self.dead:
            return
        self.warning = None
        super().die(source)

    def drop_loot(self):
        """Eitt silfur (cfg["silver"]), eitt hjarta og Rauðskinnublað ef `staves` er til.
        Eigin slembiröð (loot_rng eða úr seed og hæð), aldrei world.rng."""
        world = self.world
        spawn = getattr(world, "spawn_pickup", None)
        pos = Vector2(self.pos)
        cfg = self.cfg
        rng = self.loot_rng
        if rng is None:
            ctx = getattr(world, "ctx", None)
            seed = int(getattr(ctx, "seed", 0) or 0)
            biome = int(getattr(ctx, "biome_index", 0) or 0)
            rng = random.Random((seed * 1000003 + biome * 7919) ^ int(cfg["loot_salt"]))
        if spawn is not None:
            spawn("silver", pos, rng.randint(*cfg["silver"]))
            spawn("heart", pos, int(cfg["heart_hp"]))
        host = getattr(world, "addons", None)
        get = getattr(host, "get", None)
        staves = get("staves") if get is not None else None
        drop_page = getattr(staves, "drop_page", None)
        if drop_page is not None:
            drop_page(pos)

    # ── Uppfærsla ─────────────────────────────────
    def update(self, dt):
        ms = dt * 1000.0
        if self.clang is not None:
            self.clang[1] -= ms
            if self.clang[1] <= 0:
                self.clang = None
        if not self.dead:
            inside = self.player_in_room()
            if inside and self._was_in is False:
                self.reenter_ms = float(self.cfg["reenter_ms"])
            elif self.reenter_ms > 0:
                self.reenter_ms = max(0.0, self.reenter_ms - ms)
            self._was_in = inside
            if self.wall_stun_ms > 0:
                self.wall_stun_ms -= ms
                if self.wall_stun_ms <= _TIMER_EPS_MS:
                    self.wall_stun_ms = 0.0
                    self.vulnerable_mult = 1.0
            if self.charge_cd_ms > 0 and self.fsm.state not in ("windup", "charge", "slide"):
                self.charge_cd_ms = max(0.0, self.charge_cd_ms - ms)
            p = self.player
            if (self.player_alive() and self.fsm.state in ("chase", "recover")
                    and self.dist_to(p) <= self.cfg["roar_dist"]):
                self.near_ms += ms
            elif self.fsm.state not in ("telegraph", "active"):
                self.near_ms = 0.0
        super().update(dt)
        if not self.dead:
            self.clamp_to_room()
            self._update_hide()
        self._age_trail(dt)

    # ── Teikning ──────────────────────────────────
    def outline_blink(self):
        if self.dead or self.fsm.state not in ("windup", "telegraph"):
            return False
        return telegraph_blink_on(self.fsm.time_ms)     # ── V19 ── blikk af: stöðug

    def tail_point(self, alpha=1.0):
        """Halaendinn í heimshnitum (þar sem taugin festist)."""
        rp = self.render_pos(alpha)
        gw = len(EXTRA_SPRITES[self.sprite]["grid"][0])
        gh = len(EXTRA_SPRITES[self.sprite]["grid"])
        tx, ty = TAIL_TIP
        if self.facing == -1:
            tx = gw - 1 - tx
        left = rp.x - gw // 2
        top = rp.y + round(self.radius) - gh
        return Vector2(left + tx, top + ty)

    def draw_drag(self, surf, cam, alpha):
        """Húðin í tauginni aftan í honum (undir honum)."""
        if not self.hide_on or Entity.assets is None:
            return
        a = self.fade_alpha()
        if a <= 0:
            return
        tail = self.tail_point(alpha)
        hp = self.hide_pos
        flip = hp.x > self.pos.x
        img = Entity.assets.sprite(_DRAG_SPRITE, flip=flip)
        w, h = img.get_size()
        hx, hy = round(hp.x - cam[0]), round(hp.y - cam[1])
        ax = hx + (w // 2 - 3 if flip else -(w // 2) + 3)
        pygame.draw.line(surf, pygame.Color(ROPE_COLOR),
                         (round(tail.x - cam[0]), round(tail.y - cam[1])),
                         (ax, hy + 2), 1)
        self.blit_alpha(surf, img, (hx - w // 2, hy + round(self.radius) - h + 1 - 6), a)

    def sprite_image(self):
        img = super().sprite_image()
        if not self.shielded:
            return img
        key = (self.frame_name(), self.facing == -1, self.elite,     # ── V42 ── rammi
               self.hit_flash_ms > 0)
        shadow = _shadow_cache.get(key)
        if shadow is None:
            shadow = img.copy()
            shadow.fill(SHADOW_MULT, special_flags=pygame.BLEND_RGBA_MULT)
            _shadow_cache[key] = shadow
        return shadow

    def rim_allowed(self):
        """── V42 ── ljós brún aðeins á venjulegu myndinni, ekki skuggamyndinni."""
        return not self.shielded

    def draw(self, surf, cam, alpha):
        if (self.sprite and Entity.assets is not None and self.seen()
                and self.show_sprite()):
            self.draw_drag(surf, cam, alpha)
        super().draw(surf, cam, alpha)

    def draw_emissive(self, surf, cam, alpha):
        super().draw_emissive(surf, cam, alpha)
        if self.dead or not self.seen():
            return
        if self.warning is not None:
            self.warning.draw_emissive(surf, cam, alpha)
        if self.clang is not None:
            pos, ms = self.clang
            f = max(0.0, min(1.0, ms / CLANG_MS))
            c = tuple(int(v * f) for v in CLANG_COLOR)
            x, y = round(pos.x - cam[0]), round(pos.y - cam[1])
            r0 = 1 + round(2 * (1.0 - f))
            for dx, dy in CLANG_RAYS:
                pygame.draw.line(surf, c, (x + dx * r0, y + dy * r0),
                                 (x + dx * (r0 + 2), y + dy * (r0 + 2)), 1)
        if self.burnt:
            for pos, ms in self.burnt:
                f = max(0.0, min(1.0, ms / BURN_MS))
                c = tuple(int(v * f) for v in BURN_COLOR)
                r = max(1, round(3 + 6 * (1.0 - f)))
                pygame.draw.circle(surf, c, (round(pos.x - cam[0]), round(pos.y - cam[1])),
                                   r, 1)


__all__ = ["Thorgeirsboli", "TrailZone", "clip_segment_to_rect"]
