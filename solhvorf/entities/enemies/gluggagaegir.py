"""Gluggagægir (áfangi 2, P18): jólasveinninn sem gægist á glugga.

Þjóðtrúin: Gluggagægir gægist inn um glugga og leitar að einhverju að stela. Reglan
í leiknum: **hann hreyfist aðeins þegar enginn SÉR hann.** Að sjá krefst bæði ljóss
og augna.

Idle (sefur) → Stalk → Windup → Attack → Recover.

- **Idle:** stendur kyrr í horni eða á gangi þar til Sunna kemur innan
  cfg["wake_dist"].
- **Séður** (`watched`): upplýstur (`lit`) OG Sunna snýr að honum: hornið milli
  miðunar hennar (aim − pos; facing ef miðunin er á henni) og stefnunnar frá henni
  til hans er innan ±cfg["see_half_angle"]. Þá er hann stytta (steinsprite, engin
  hreyfimynd), hreyfist ekki, ýtist ekki og ræðst ekki; hægt er að slá hann.
- **Óséður í ljósi** (Sunna snýr frá): læðist að henni á cfg["sneak_speed"] (ekki
  ×1.25), í lit og læðustellingu.
- **Í myrkri:** hleypur á cfg["speed"] × 1.25 (grunnreglan); aðeins augun sjást.
- **Þíða:** eftir að hann var séður líða cfg["unfreeze_ms"] áður en hann hreyfir sig
  eða hefur aðdraganda (snögg músarhreyfing gefur ekki ókeypis skref).
- **Árás:** óséður innan cfg["hit_range"]: aðdragandi cfg["windup_ms"] með rauðri
  hringviðvörun (radíus cfg["hit_range"], nær fram fyrir Sunnu) og telegraph-
  atburðinum, svo cfg["damage"] damage í cfg["active_ms"] og hvíld í
  cfg["recover_ms"]. Verði hann séður í aðdragandanum hættir hann við og stirðnar.
- **Blossi** vankar hann (grunnklasinn) og lýsir hann upp.
- Hann er ekki hluti af bylgjum (WaveDirector): herbergi hreinsast án hans.
"""

from pygame.math import Vector2

from ...combat.collision import Attack
from ...config import ENEMIES, TIMING
from ...render import anim
from ..actor import Actor
from .base import _TIMER_EPS_MS, Enemy


class Gluggagaegir(Enemy):
    enemy_id = "gluggagaegir"
    chase_state = "stalk"
    STONE_SPRITE = "gluggagaegir_steinn"
    SNEAK_DH = -2               # læðustelling: lægri (útlit)
    SNEAK_DW = 1

    def __init__(self, world, pos, biome_index=None, elite=False):
        super().__init__(world, pos, biome_index=biome_index, elite=elite)
        self.awake = False
        self.watched = False            # séður: upplýstur OG Sunna snýr að honum
        self.thaw_ms = 0.0              # tími eftir þar til styttan má hreyfa sig

    # ── Sjón Sunnu ────────────────────────────────
    def faced_by_player(self):
        """True ef hornið milli miðunar Sunnu (aim − pos; annars facing) og stefnunnar
        frá henni til hans er innan ±see_half_angle."""
        p = self.player
        if p is None:
            return False
        to_me = self.pos - p.pos
        if to_me.length_squared() <= 1e-12:
            return True
        look = Vector2(getattr(p, "aim", p.pos)) - p.pos
        if look.length_squared() <= 1e-12:
            look = Vector2(getattr(p, "facing", 1) or 1, 0)
        angle = (look.angle_to(to_me) + 180.0) % 360.0 - 180.0
        return abs(angle) <= self.cfg["see_half_angle"]

    def is_seen(self):
        return self.lit and self.faced_by_player()

    @property
    def frozen(self):
        """Stytta: séður (upplýstur og Sunna snýr að honum) og lifandi."""
        return self.watched and not self.dead

    @property
    def thawed(self):
        return self.thaw_ms <= 0 and not self.frozen

    @property
    def sneaking(self):
        """Upplýstur en óséður: læðist (í lit)."""
        return self.lit and not self.watched and not self.dead

    @property
    def speed(self):
        if self.lit:
            return float(self.cfg["sneak_speed"])
        return self.cfg["speed"] * self.dark_mult

    # ── Stöður ────────────────────────────────────
    def state_idle(self, dt):
        p = self.player
        if self.player_alive() and self.dist_to(p) <= self.cfg["wake_dist"]:
            self.awake = True
            self.fsm.set_state("stalk")

    def state_stalk(self, dt):
        p = self.player
        if p is None or not self.thawed:
            return
        if (self.player_alive() and self.dist_to(p) <= self.cfg["hit_range"]
                and self.has_los(p)):
            self.fsm.set_state("windup")
            return
        self.steer_to(p, dt)

    def enter_windup(self):
        self.emit_telegraph()
        self.attack = None

    def state_windup(self, dt):
        if self.frozen:
            # Sunna sneri sér að honum í ljósi: hættir við og stirðnar.
            self.cancel_attack()
            self.fsm.set_state("stalk")
            return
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

    def state_fear(self, dt):
        if not self.thawed:
            if not self.feared:
                self.fsm.set_state(self.resume_state())
            return
        super().state_fear(dt)

    def on_hurt(self, amount, source):
        if self.fsm.state == "idle":
            self.awake = True
            self.fsm.set_state("stalk")

    def on_flare(self):
        if self.dead:
            return
        super().on_flare()
        self.lit = True

    def apply_knockback(self, vec):
        if self.frozen:
            return
        super().apply_knockback(vec)

    # ── Uppfærsla og teikning ─────────────────────
    def update(self, dt):
        """Eins og Enemy.update, en sjónin (watched, thaw_ms) er metin á eftir lit og á
        undan FSM, og sprite-ið fylgir henni (steinn þegar séður)."""
        Actor.update(self, dt)
        lightmap = getattr(self.world, "lightmap", None)
        self.lit = lightmap.is_lit(self.pos) if lightmap is not None else True
        if self.dead:
            self.death_ms += dt * 1000.0
            if self.death_ms >= TIMING["death_fade_ms"] - _TIMER_EPS_MS:
                self.alive = False
            return
        self._update_watch(dt)
        if self.stunned and self.fsm.state != "stunned":
            self.fsm.set_state("stunned")
        self.fsm.update(dt)
        self._tick_effects(dt * 1000.0)
        self._update_facing()
        # Steinninn helst í dauðanum ef hann deyr séður (molnar sem stytta).
        self.sprite = self.STONE_SPRITE if self.frozen else self.enemy_id

    def _update_watch(self, dt):
        self.watched = self.is_seen()
        if self.watched:
            self.thaw_ms = float(self.cfg["unfreeze_ms"])
        else:
            self.thaw_ms = max(0.0, self.thaw_ms - dt * 1000.0)

    def anim_state_pose(self):
        if self.frozen:
            return anim.NEUTRAL
        pose = super().anim_state_pose()
        if self.sneaking and self.fsm.state == "stalk":
            pose = pose._replace(dh=self.SNEAK_DH, dw=self.SNEAK_DW)
        return pose


__all__ = ["Gluggagaegir"]
