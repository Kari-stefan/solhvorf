"""Ketkrókur: krókur (kafli 11, „Biome 3: Grýluhellir“).
Idle → Chase → Windup → Hook → Pull → Attack → Recover.

Innan hook_range (með sjónlínu, cooldown_ms liðið frá síðasta króki) miðar hann í
windup_ms: heil rauð lína, hook_range löng eða að vegg, sem fylgir Sunnu og læsist
þegar windup lýkur. Krókurinn fer svo á hook_speed eftir læstu stefnunni. Hitti
hann Sunnu (sem er ekki í i-frames) dregur hann hana að sér á pull_speed og hún er
föst í root_ms; þá slær hann (viðvörun swing_windup_ms). Krókurinn sjálfur meiðir
ekki. Deyi Ketkrókur eða vankist meðan Sunna er dregin eða föst losnar hún strax.
"""

import pygame
from pygame.math import Vector2

from ...combat.collision import Attack, dist_point_segment, move_circle, raycast_wall
from ...config import PALETTE
from .base import Enemy
from .skoffin import draw_aim_line

SWING_RADIUS = 18           # radíus höggsins eftir dráttinn (px)
SWING_ACTIVE_MS = 100       # virki tími höggsins
RECOVER_MS = 500            # hlé eftir höggið eða krók sem hitti ekki
PULL_MAX_MS = 1000          # öryggisfasti: drátturinn varir mest 1 s
HOOK_HIT_PAD = 3            # oddurinn snertir Sunnu innan radíus hennar + 3 px
PULL_STOP_PAD = 2           # drátturinn endar innan summu radía + 2 px
CHAIN_COLOR = PALETTE["s"]
CHAIN_WIDTH = 1
HOOK_TIP_RADIUS = 2         # oddurinn teiknaður sem lítill hringur
_EPS = 1e-6


class Ketkrokur(Enemy):
    enemy_id = "ketkrokur"

    def __init__(self, world, pos, biome_index=None, elite=False):
        super().__init__(world, pos, biome_index=biome_index, elite=elite)
        self.cooldown_left_ms = 0.0
        self.aim_dir = Vector2(1, 0)
        self.hook_dist = 0.0            # fjarlægð oddsins frá honum (px)
        self.hook_max = 0.0             # mesta fjarlægð oddsins (hook_range eða veggur)
        self.hook_dodged = False
        self.pull_ms = 0.0
        self.root_left_ms = None        # None meðan dregið er; svo tími festunnar sem eftir er

    # ── Hjálparföll ───────────────────────────────
    @property
    def hook_tip(self):
        return self.pos + self.aim_dir * self.hook_dist

    def _aim_at_player(self):
        p = self.player
        if p is None:
            return
        d = p.pos - self.pos
        if d.length_squared() > 0:
            self.aim_dir = d.normalize()

    def reach(self, direction=None):
        """Lengd króksins í stefnu: hook_range, eða styttra ef veggur er á undan."""
        direction = self.aim_dir if direction is None else direction
        p0 = Vector2(self.pos)
        p1 = p0 + direction * self.cfg["hook_range"]
        hit = raycast_wall(self._is_wall, p0, p1)
        return (Vector2(hit) - p0).length() if hit is not None else float(self.cfg["hook_range"])

    def holds_player(self):
        p = self.player
        return p is not None and getattr(p, "hooked_by", None) is self

    def release_player(self):
        """Sunna losnar strax (deyi hann eða vankist)."""
        if self.holds_player():
            self.player.release_hook(0)

    # ── Stöður ────────────────────────────────────
    def state_chase(self, dt):
        p = self.player
        if p is None:
            return
        if (self.player_alive() and self.cooldown_left_ms <= 0
                and self.dist_to(p) <= self.cfg["hook_range"] and self.has_los(p)):
            self.fsm.set_state("windup")
            return
        self.steer_to(p, dt)

    def enter_windup(self):
        self.emit_telegraph()
        self._aim_at_player()

    def state_windup(self, dt):
        if self.fsm.elapsed(self.cfg["windup_ms"]):
            self.fsm.set_state("hook")      # stefnan læsist hér
            return
        self._aim_at_player()

    def enter_hook(self):
        self.cooldown_left_ms = float(self.cfg["cooldown_ms"])
        self.hook_dist = 0.0
        self.hook_max = self.reach()
        self.hook_dodged = False

    def state_hook(self, dt):
        cfg = self.cfg
        before = self.hook_tip
        self.hook_dist = min(self.hook_max, self.hook_dist + cfg["hook_speed"] * dt)
        tip = self.hook_tip
        if self.player_alive():
            p = self.player
            if dist_point_segment(p.pos, before, tip) <= p.radius + HOOK_HIT_PAD:
                if p.invulnerable:
                    if not self.hook_dodged:
                        self.hook_dodged = True
                        self._emit("iframe_dodge", source_id=self.source_id)
                elif p.hook(self):
                    self.fsm.set_state("pull")
                    return
        if self.hook_dist >= self.hook_max - _EPS:
            self.fsm.set_state("recover")

    def enter_pull(self):
        self.pull_ms = 0.0
        self.root_left_ms = None

    def state_pull(self, dt):
        p = self.player
        ms = dt * 1000.0
        if self.root_left_ms is None:
            if p is None or not self.holds_player():
                self.fsm.set_state("recover")       # Sunna losnaði (dó eða hæðaskipti)
                return
            self.pull_ms += ms
            stop = self.radius + p.radius + PULL_STOP_PAD
            d = self.pos - p.pos
            dist = d.length()
            gap = dist - stop
            if gap > _EPS:
                move = d * (min(self.cfg["pull_speed"] * dt, gap) / dist)
                floor = self.world.floor
                if floor is not None:
                    p.pos, _, _ = move_circle(floor.is_wall, p.pos, p.radius, move)
                else:
                    p.pos += move
            arrived = (self.pos - p.pos).length() <= stop + _EPS
            if arrived or self.pull_ms >= PULL_MAX_MS - _EPS:
                root = float(self.cfg["root_ms"])
                p.release_hook(root)
                self.root_left_ms = root
            return
        self.root_left_ms -= ms
        if self.root_left_ms <= _EPS:
            self.fsm.set_state("attack")

    def exit_pull(self):
        self.root_left_ms = None

    def enter_attack(self):
        self.attack = None

    def state_attack(self, dt):
        cfg = self.cfg
        # Formið verður til í fyrstu uppfærslu stöðunnar (eins og hjá Draugi), svo
        # höggið kemur swing_windup_ms eftir að festan er liðin.
        if self.attack is None and not self.fsm.elapsed(cfg["swing_windup_ms"]):
            self.add_attack(Attack("circle", damage=cfg["damage"],
                                   telegraph_ms=cfg["swing_windup_ms"],
                                   active_ms=SWING_ACTIVE_MS, source=self,
                                   center=Vector2(self.pos), radius=SWING_RADIUS))
        if self.fsm.elapsed(cfg["swing_windup_ms"] + SWING_ACTIVE_MS):
            self.attack = None
            self.fsm.set_state("recover")

    def state_recover(self, dt):
        if self.fsm.elapsed(RECOVER_MS):
            self.fsm.set_state(self.chase_state)

    def enter_stunned(self):
        super().enter_stunned()
        self.release_player()

    def enter_fear(self):
        super().enter_fear()
        self.release_player()

    def die(self, source=None):
        if self.dead:
            return
        self.release_player()
        super().die(source)

    def update(self, dt):
        if not self.dead and self.cooldown_left_ms > 0:
            self.cooldown_left_ms = max(0.0, self.cooldown_left_ms - dt * 1000.0)
        super().update(dt)

    # ── Teikning ──────────────────────────────────
    def draw_emissive(self, surf, cam, alpha):
        super().draw_emissive(surf, cam, alpha)
        if self.dead or not self.seen():
            return
        state = self.fsm.state
        rp = self.render_pos(alpha)
        shift = rp - self.pos
        if state == "windup":
            end = self.pos + self.aim_dir * self.reach()
            draw_aim_line(surf, cam, rp, end + shift, True)
            return
        if state == "hook":
            end = self.hook_tip + shift
        elif state == "pull" and self.holds_player():
            end = self.player.render_pos(alpha)
        else:
            return
        color = pygame.Color(CHAIN_COLOR)
        a = (rp.x - cam[0], rp.y - cam[1])
        b = (end.x - cam[0], end.y - cam[1])
        pygame.draw.line(surf, color, a, b, CHAIN_WIDTH)
        pygame.draw.circle(surf, color, (round(b[0]), round(b[1])), HOOK_TIP_RADIUS)


__all__ = ["Ketkrokur"]
