"""Bjúgnakrækir (v3 · V29; PLAN-V3.md, V29): ný vera 3. hæðar.

Jólasveinn sem faldi sig uppi í rjáfri og krækti í bjúgun. Hann hangir í rjáfrinu: þar
er hann ósnertanlegur og sést aðeins sem skuggi á gólfinu (í myrkri aðeins augun uppi
í rjáfrinu), og skugginn færist á cfg["speed"] (40 px/s) yfir Sunnu (veggir stöðva
hann, svo hann fer ekki úr herberginu). Eftir hang_ms lætur hann sig falla: skugginn vex
í windup_ms (hringur r hit_range, viðvörun, cfg["damage"]) og hann lendir; niðri er hann
særanlegur í down_ms og klifrar svo upp á climb_ms (særanlegur meðan hann klifrar).

Uppi (hang og fall) hefur ekkert áhrif á hann: hvorki Blossi, ótti né knockback.

Tölurnar: config.ENEMIES["bjugnakraekir"]; skráð í content/packs/v29_verur.py.
"""

from pygame.math import Vector2

from ...combat.collision import Attack
from ...render import anim
from ..entity import Entity, shadow_size, shadow_surface_wh
from .base import Enemy

anim.STYLES.setdefault("bjugnakraekir", anim.HOVER)    # hreyfistíll (X17: ekki í pakkanum)

ATTACK_ACTIVE_MS = 100      # virki tími lendingarinnar og lengd Attack-stöðunnar
HANG_STATE = "hang"
DOWN_STATE = "down"
CLIMB_STATE = "climb"
ALOFT_STATES = frozenset((HANG_STATE, "windup"))
FALL_SHOW_MS = 220          # síðustu 220 ms fallsins sést hann detta
HANG_SHADOW_SCALE = 0.5     # skugginn uppi: hálf breidd skugga hans á gólfinu
_EPS = 1e-6


class Bjugnakraekir(Enemy):
    enemy_id = "bjugnakraekir"
    chase_state = HANG_STATE
    initial_state = HANG_STATE

    # ── Eiginleikar ───────────────────────────────
    @property
    def aloft(self):
        fsm = getattr(self, "fsm", None)
        return fsm is not None and fsm.state in ALOFT_STATES and not self.dead

    @property
    def invulnerable(self):
        return self.aloft or super().invulnerable

    @property
    def intangible(self):                   # ── X22 ── uppi í rjáfri: ekki til fyrir árásum
        return self.aloft

    def lift_px(self):
        """Hve hátt hann er yfir skugganum (px) í núverandi stöðu."""
        cfg = self.cfg
        top = float(cfg["hang_lift_px"])
        state, t = self.fsm.state, self.fsm.time_ms
        if state == HANG_STATE:
            return top
        if state == "windup":
            total = float(cfg["windup_ms"])
            show = total - FALL_SHOW_MS
            if t <= show:
                return top
            return top * max(0.0, 1.0 - (t - show) / FALL_SHOW_MS)
        if state == CLIMB_STATE:
            return top * min(1.0, t / max(1.0, float(cfg["climb_ms"])))
        return 0.0

    def shadow_scale(self):
        """Breidd skuggans miðað við skugga hans á gólfinu (vex í fallinu)."""
        state = self.fsm.state
        if state == HANG_STATE:
            return HANG_SHADOW_SCALE
        if state == "windup":
            f = min(1.0, self.fsm.time_ms / max(1.0, float(self.cfg["windup_ms"])))
            return HANG_SHADOW_SCALE + (1.0 - HANG_SHADOW_SCALE) * f
        if state == CLIMB_STATE:
            f = min(1.0, self.fsm.time_ms / max(1.0, float(self.cfg["climb_ms"])))
            return 1.0 - (1.0 - HANG_SHADOW_SCALE) * f
        return 1.0

    # ── Stöður ────────────────────────────────────
    def state_hang(self, dt):
        p = self.player
        if p is not None and not p.dead:
            self.move_toward(p.pos, dt, self.speed)
        if self.fsm.elapsed(self.cfg["hang_ms"]) and self.player_alive():
            self.fsm.set_state("windup")

    def enter_windup(self):
        self.emit_telegraph()
        self.attack = None

    def state_windup(self, dt):
        cfg = self.cfg
        if self.attack is None:
            self.add_attack(Attack("circle", damage=cfg["damage"],
                                   telegraph_ms=cfg["windup_ms"],
                                   active_ms=ATTACK_ACTIVE_MS, source=self,
                                   center=Vector2(self.pos), radius=cfg["hit_range"]))
        if self.fsm.elapsed(cfg["windup_ms"]):
            self.fsm.set_state("attack")

    def state_attack(self, dt):
        if self.fsm.elapsed(ATTACK_ACTIVE_MS):
            self.attack = None
            self.fsm.set_state(DOWN_STATE)

    def state_down(self, dt):
        if self.fsm.elapsed(self.cfg["down_ms"]):
            self.fsm.set_state(CLIMB_STATE)

    def state_climb(self, dt):
        if self.fsm.elapsed(self.cfg["climb_ms"]):
            self.fsm.set_state(HANG_STATE)

    def state_idle(self, dt):
        self.fsm.set_state(HANG_STATE)

    def resume_state(self):
        return DOWN_STATE

    # Uppi hefur ekkert áhrif á hann.
    def stun(self, ms):
        if not self.aloft:
            super().stun(ms)

    def fear(self, ms):
        if not self.aloft:
            super().fear(ms)

    def on_flare(self):
        if not self.aloft:
            super().on_flare()

    def apply_knockback(self, vec):
        if not self.aloft:
            super().apply_knockback(vec)

    # ── Teikning ──────────────────────────────────
    def _floor_shadow(self, surf, cam, alpha):
        sx, sy = self.screen_pos(cam, alpha)
        w, h = shadow_size(self.radius)
        f = self.shadow_scale()
        sh = shadow_surface_wh(max(2, int(round(w * f))), max(1, int(round(h * f))))
        bottom = sy + int(round(self.radius))
        surf.blit(sh, (sx - sh.get_width() // 2, bottom - sh.get_height() // 2 - 1))

    def _lifted_image(self, surf, img, cam, alpha, a=255):
        sx, sy = self.screen_pos(cam, alpha)
        left, top = self.sprite_topleft(img, sx, sy)
        self._blit(surf, img, (left, top - int(round(self.lift_px()))), a)

    def draw(self, surf, cam, alpha):
        if self.dead or self.fsm.state not in (HANG_STATE, "windup", CLIMB_STATE):
            super().draw(surf, cam, alpha)
            return
        if Entity.assets is None or not self.seen() or not self.show_sprite():
            return
        self._floor_shadow(surf, cam, alpha)
        if self.lift_px() < float(self.cfg["hang_lift_px"]) - _EPS:
            self._lifted_image(surf, self.sprite_image(), cam, alpha)

    def draw_emissive(self, surf, cam, alpha):
        if self.dead or self.fsm.state not in (HANG_STATE, "windup", CLIMB_STATE):
            super().draw_emissive(surf, cam, alpha)
            return
        if Entity.assets is None or not self.seen():
            return
        lifted = self.lift_px() >= float(self.cfg["hang_lift_px"]) - _EPS
        if lifted and self.lit:
            return                      # í ljósi sést hann aðeins sem skuggi
        eyes = Entity.assets.sprite(self.frame_name(), flip=self.facing == -1, eyes=True)
        self._lifted_image(surf, eyes, cam, alpha)


__all__ = ["Bjugnakraekir"]
