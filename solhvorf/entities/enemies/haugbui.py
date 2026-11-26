"""Haugbúi (áfangi 2, P18): fornmaður sem liggur í haugi sínum hjá fé sínu.

Þjóðtrúin: haugbúinn liggur í haugnum með vopn sín og gull og ver það fyrir
haugbrjótum; yfir haugnum logar haugaeldur. Reglan í leiknum: **hann ver fé sitt og
fer aldrei langt frá haugnum.**

Idle → Chase → Windup → Attack → Recover, og Home (snýr heim og læknast).

- **Taumur:** `home` er haugurinn (staðurinn þar sem hann birtist). Hann fer aldrei
  lengra en cfg["leash"] frá honum: eltingin stefnir á stað Sunnu klemmdan inn í
  tauminn og staðan er klemmd í lok hverrar uppfærslu (líka eftir ótta og knockback).
  Sé Sunna lengra en cfg["return_dist"] frá haugnum snýr hann heim (Home), stendur
  þar og læknast um cfg["heal_per_s"] HP/s; komi hún aftur nær fer hann á eftir henni.
- **Högg:** innan cfg["hit_range"] (með sjónlínu): aðdragandi cfg["windup_ms"] með
  rauðri hringviðvörun (radíus cfg["hit_range"]) um hann, svo cfg["damage"] damage í
  cfg["active_ms"], og hvíld í cfg["recover_ms"] (refsiglugginn).
- **Haugaeldur:** á cfg["flame_cd_ms"] fresti (fyrst eftir cfg["flame_first_ms"]),
  meðan hann eltir og Sunna er innan cfg["flame_range"] með sjónlínu: blár logi
  flýgur að stað Sunnu. Rauð hringviðvörun (radíus cfg["flame_radius"]) á lendingar-
  staðnum í cfg["flame_windup_ms"], svo cfg["flame_damage"] damage í
  cfg["flame_active_ms"].
- **Blossi:** vankar hann EKKI, en slekkur alla loga hans innan FLARE["radius"] frá
  Blossanum, á flugi eða á jörðu (`douse`; viðbótin `haunts` kallar á það við
  flare_used, og on_flare þegar hann er sjálfur innan Blossans).
- Drepinn sleppir hann silfri (cfg["silver"]) í EINUM silfur-pickup (grunnklasinn).
"""

import math

from pygame.math import Vector2

from ...combat.collision import Attack, circle_hits_wall
from ...config import ENEMIES, FLARE
from ..entity import Entity
from .base import Enemy


def _clamp_to(center, pos, radius):
    """pos klemmdur inn í hring um center (Vector2)."""
    d = Vector2(pos) - center
    if d.length() <= radius or d.length_squared() <= 0:
        return Vector2(pos)
    return center + d.normalize() * radius


class Flame:
    """Einn blár logi Haugbúans: Attack (hringur) á lendingarstaðnum og flugleiðin."""

    __slots__ = ("attack", "origin", "doused", "phase_ms")

    def __init__(self, attack, origin, phase_ms=0.0):
        self.attack = attack
        self.origin = Vector2(origin)
        self.doused = False
        self.phase_ms = float(phase_ms)       # hliðrun í hreyfimynd logans (útlit)

    @property
    def target(self):
        return self.attack.center

    @property
    def landed(self):
        return self.attack.phase != "telegraph"

    def flight_pos(self):
        """Staða logans á flugi (línulega frá upphafi að lendingarstað á telegraph)."""
        if self.landed:
            return Vector2(self.target)
        f = self.attack.telegraph_fraction()
        return self.origin + (Vector2(self.target) - self.origin) * f


class Haugbui(Enemy):
    enemy_id = "haugbui"
    FLAME_FRAMES = ("h_logi_0", "h_logi_1", "h_logi_2")
    FLAME_FRAME_MS = 110
    FLAME_LIFT_PX = 14          # logi kastaður úr upplyftri hendi (útlit)
    FLAME_ARC_PX = 20           # hæð bogans á fluginu (útlit)

    def __init__(self, world, pos, biome_index=None, elite=False):
        super().__init__(world, pos, biome_index=biome_index, elite=elite)
        self.home = Vector2(pos)
        self.flames = []
        self.flame_cd_ms = float(self.cfg["flame_first_ms"])
        self._heal_acc = 0.0
        self._flame_count = 0

    # ── Taumur ────────────────────────────────────
    @property
    def leash(self):
        return float(self.cfg["leash"])

    def player_in_reach(self):
        """Sunna (lifandi) innan return_dist frá haugnum."""
        p = self.player
        return (self.player_alive()
                and (Vector2(p.pos) - self.home).length() <= self.cfg["return_dist"])

    def _clamp_leash(self):
        d = self.pos - self.home
        if d.length() <= self.leash:
            return
        new = self.home + d.normalize() * self.leash
        floor = getattr(self.world, "floor", None)
        if floor is not None and circle_hits_wall(floor.is_wall, new.x, new.y, self.radius):
            new = Vector2(self.prev_pos)
            if (new - self.home).length() > self.leash:
                new = self.home + (new - self.home).normalize() * self.leash
        self.pos = new

    # ── Stöður ────────────────────────────────────
    def state_idle(self, dt):
        if self.player_in_reach() and self.sees_player():
            self.fsm.set_state("chase")

    def state_chase(self, dt):
        p = self.player
        if p is None:
            return
        if not self.player_in_reach():
            self.fsm.set_state("home")
            return
        if self.dist_to(p) <= self.cfg["hit_range"] and self.has_los(p):
            self.fsm.set_state("windup")
            return
        if self.flame_cd_ms <= 0 and self.dist_to(p) <= self.cfg["flame_range"] \
                and self.has_los(p):
            self.cast_flame()
        goal = _clamp_to(self.home, p.pos, self.leash)
        if self.has_los(goal):
            self.move_toward(goal, dt, self.speed)
        else:
            self.steer_to(goal, dt)

    def state_home(self, dt):
        if self.player_in_reach():
            self.fsm.set_state("chase")
            return
        if (self.pos - self.home).length() > self.cfg["home_eps"]:
            self.move_toward(self.home, dt, self.speed)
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

    def enter_windup(self):
        self.emit_telegraph()
        self.attack = None

    def state_windup(self, dt):
        # Formið verður til í fyrstu uppfærslu stöðunnar (eins og hjá Draugi), svo
        # telegraph og Windup enda í sama skrefi.
        if self.attack is None:
            cfg = self.cfg
            self.add_attack(Attack("circle", damage=cfg["damage"],
                                   telegraph_ms=cfg["windup_ms"],
                                   active_ms=cfg["active_ms"], source=self,
                                   center=Vector2(self.pos), radius=cfg["hit_range"]))
        if self.fsm.elapsed(self.cfg["windup_ms"]):
            self.fsm.set_state("attack")

    def state_attack(self, dt):
        if self.fsm.elapsed(self.cfg["active_ms"]):
            self.attack = None
            self.fsm.set_state("recover")

    def resume_state(self):
        return "chase" if self.player_in_reach() else "home"

    def state_recover(self, dt):
        if self.fsm.elapsed(self.cfg["recover_ms"]):
            self.fsm.set_state(self.resume_state())

    # ── Haugaeldur ────────────────────────────────
    def cast_flame(self):
        """Blár logi að stað Sunnu: rauð hringviðvörun á lendingarstaðnum."""
        cfg = self.cfg
        p = self.player
        self.flame_cd_ms = float(cfg["flame_cd_ms"])
        self.emit_telegraph()
        attack = Attack("circle", damage=cfg["flame_damage"],
                        telegraph_ms=cfg["flame_windup_ms"],
                        active_ms=cfg["flame_active_ms"], source=self,
                        center=Vector2(p.pos), radius=cfg["flame_radius"])
        collision = getattr(self.world, "collision", None)
        if collision is not None:
            collision.add_attack(attack)
        self._flame_count += 1
        flame = Flame(attack, self.pos + Vector2(0, -self.FLAME_LIFT_PX),
                      phase_ms=self._flame_count * self.FLAME_FRAME_MS)
        self.flames.append(flame)
        return flame

    def _remove_flame(self, flame):
        flame.doused = True
        collision = getattr(self.world, "collision", None)
        if collision is not None and flame.attack in collision.attacks:
            collision.attacks.remove(flame.attack)

    def douse(self, center, radius):
        """Blossi: allir logar (á flugi eða á jörðu) innan radius frá center slokkna.
        Skilar fjölda loga sem slokknuðu."""
        center = Vector2(center)
        n = 0
        for flame in self.flames:
            if flame.doused or flame.attack.done:
                continue
            if (flame.flight_pos() - center).length() <= radius \
                    or (Vector2(flame.target) - center).length() <= radius:
                self._remove_flame(flame)
                n += 1
        if n:
            self.flames = [f for f in self.flames if not f.doused]
        return n

    def live_flames(self):
        return [f for f in self.flames if not f.doused and not f.attack.done]

    # ── Viðbrögð ──────────────────────────────────
    def on_flare(self):
        """Vankast ekki; Blossinn slekkur logana hans innan FLARE["radius"]."""
        if self.dead:
            return
        p = self.player
        if p is not None:
            self.douse(p.pos, FLARE["radius"])

    def on_hurt(self, amount, source):
        if self.fsm.state in ("idle", "home") and self.player_in_reach():
            self.fsm.set_state("chase")

    def die(self, source=None):
        if self.dead:
            return
        for flame in self.flames:
            if flame.attack.phase == "telegraph":
                self._remove_flame(flame)
        self.flames = []
        super().die(source)

    # ── Uppfærsla ─────────────────────────────────
    def update(self, dt):
        if not self.dead:
            self.flame_cd_ms = max(0.0, self.flame_cd_ms - dt * 1000.0)
        super().update(dt)
        if self.flames:
            self.flames = [f for f in self.flames if not f.doused and not f.attack.done]
        if not self.dead:
            self._clamp_leash()

    # ── Teikning ──────────────────────────────────
    def flame_frame(self, ms):
        frames = self.FLAME_FRAMES
        return frames[int(ms // self.FLAME_FRAME_MS) % len(frames)]

    def _tile_seen(self, pos):
        world = self.world
        if getattr(world, "see_all", False) or world.floor is None:
            return True
        return world.floor.tile_at(pos) in world.visible

    def draw_flames(self, surf, cam):
        """Bláu logarnir á emissive-laginu. Viðbótin `haunts` kallar á þetta í sínu
        draw_emissive, á eftir árásarformunum: fylltur kjarni rauðu viðvörunarinnar
        er teiknaður yfir lagið og myndi annars hylja logann."""
        if Entity.assets is None:
            return
        for flame in self.flames:
            if flame.doused or flame.attack.done:
                continue
            pos = flame.flight_pos()
            if not self._tile_seen(pos):
                continue
            if not flame.landed:            # bogi á fluginu (aðeins útlit)
                f = flame.attack.telegraph_fraction()
                pos = pos - Vector2(0, math.sin(math.pi * f) * self.FLAME_ARC_PX)
            img = Entity.assets.sprite(self.flame_frame(self.anim_ms + flame.phase_ms),
                                       outline=False)
            w, h = img.get_size()
            surf.blit(img, (round(pos.x - cam[0] - w / 2), round(pos.y - cam[1] - h + 2)))


__all__ = ["Haugbui", "Flame"]
