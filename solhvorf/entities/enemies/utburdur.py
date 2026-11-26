"""Útburður (áfangi 2, P17): barn sem var borið út og gengur aftur.

Þjóðtrúin: útburðurinn skríður á öðru hné og olnboga, og vælið hans boðar illt og
ærir menn. Reglan í leiknum: **vælið dofnar ljósið.**

Idle → Chase (skríður) → Windup (væl eða bit) → Recover / Attack → Recover.

- **Væl:** innan cfg["wail_range"] með sjónlínu og cooldown liðið. Aðdragandi
  cfg["wail_windup_ms"] með FÖLBLÁRRI hringviðvörun (radíus cfg["wail_radius"]) um
  veruna: hún meiðir ekki, svo hún er ekki rauð. Þegar vælið gellur og Sunna er innan
  hringsins (og ekki í i-frames) minnkar ljósradíus lampans í cfg["wail_light_mult"]
  í cfg["wail_ms"] (`dim_lantern`); lýsið sjálft tapast ekki. Hljóðbylgjur fara út
  frá verunni. i-frames (Dash) forða eins og frá öðrum árásum (`iframe_dodge`).
- **Bit:** innan cfg["hit_range"]: rauð hringviðvörun í cfg["windup_ms"], svo
  cfg["damage"] damage (Attack í CollisionSystem, eins og hjá Draugi).
- Blossi vankar (grunnklasinn); í myrkri gilda grunnreglurnar (hraðari, aðeins augu).
"""

import math

import pygame
from pygame.math import Vector2

from ...combat.collision import Attack, circle_hit
from ...config import ENEMIES, PALETTE

from .base import Enemy

BITE_ACTIVE_MS = 100        # virki tími bitsins og lengd Attack-stöðunnar
KIND_WAIL = "wail"
KIND_BITE = "bite"

# Útlit vælsins (aðeins teikning)
WAIL_COLOR = PALETTE["c"]           # fölblátt: viðvörun sem er EKKI hætta (rautt er damage)
WAIL_CORE_DIM = 0.18                # fyllti kjarninn vex eins og í telegraph, dimmari
WAIL_LINE_PX = 1
WAIL_DASH_DEG = 12                  # útlínan er brotin (strik og bil) svo hún er ólík rauðu
WAVE_VIS_MS = 700                   # hljóðbylgjurnar sjást í 700 ms eftir að vælið gellur
WAVE_COUNT = 3
WAVE_LAG = 0.22                     # hver bylgja kemur á eftir þeirri á undan (hlutfall)


# ══ Lampinn dofnar (Lantern.dim_for: ofan á dim og light_mult) ═══════════
def dim_lantern(lantern, mult, ms):
    """Ljósradíus lampans × mult í ms (Lantern.dim_for); lýsið (oil) breytist ekki."""
    if lantern is None:
        return
    lantern.dim_for(mult, ms)


def lantern_dim(lantern):
    """Virkur dofnunarmargfaldari lampans (1.0 ef enginn)."""
    return 1.0 if lantern is None else lantern.dim_mult


class WailWarning(Attack):
    """Hringviðvörun vælsins: sama form og stíll og telegraph, en fölblá og brotin
    útlína. Gerir ekkert damage og fer aldrei í CollisionSystem."""

    def __init__(self, center, radius, telegraph_ms, source=None):
        super().__init__("circle", damage=0, telegraph_ms=telegraph_ms, active_ms=0,
                         source=source, center=center, radius=radius)

    def draw_emissive(self, surf, cam, alpha=None):
        if self.phase != "telegraph":
            return
        color = pygame.Color(WAIL_COLOR)
        f = self.telegraph_fraction()
        if f > 0:
            core = pygame.Color(*(int(c * WAIL_CORE_DIM) for c in color[:3]))
            self._draw_shape(surf, cam, core, 0, f)
        cx, cy = self.center.x - cam[0], self.center.y - cam[1]
        r = self.radius
        step = math.radians(WAIL_DASH_DEG)
        n = max(4, int(2 * math.pi / step))
        for i in range(0, n, 2):
            a0, a1 = i * 2 * math.pi / n, (i + 1) * 2 * math.pi / n
            p0 = (round(cx + math.cos(a0) * r), round(cy + math.sin(a0) * r))
            p1 = (round(cx + math.cos(a1) * r), round(cy + math.sin(a1) * r))
            pygame.draw.line(surf, color, p0, p1, WAIL_LINE_PX)


class Utburdur(Enemy):
    enemy_id = "utburdur"

    def __init__(self, world, pos, biome_index=None, elite=False):
        super().__init__(world, pos, biome_index=biome_index, elite=elite)
        self.wail_cd_ms = 0.0
        self.kind = None                # KIND_WAIL / KIND_BITE í windup
        self.warning = None             # WailWarning í aðdraganda vælsins
        self.wave_ms = None             # tími síðan vælið gall (hljóðbylgjur), eða None
        self.wave_pos = None
        self.wails = 0                  # hve oft vælið hefur gollið (próf og senur)
        self.wail_hit = False           # hitti síðasta vælið Sunnu

    # ── Stöður ────────────────────────────────────
    def can_wail(self, p):
        cfg = self.cfg
        return (self.wail_cd_ms <= 0 and self.dist_to(p) <= cfg["wail_range"]
                and self.has_los(p))

    def state_chase(self, dt):
        p = self.player
        if p is None:
            return
        if self.player_alive():
            if self.dist_to(p) <= self.cfg["hit_range"] and self.has_los(p):
                self.start_windup(KIND_BITE)
                return
            if self.can_wail(p):
                self.start_windup(KIND_WAIL)
                return
        self.steer_to(p, dt)

    def start_windup(self, kind):
        self.kind = kind
        self.fsm.set_state("windup")

    def windup_total_ms(self):
        if self.kind == KIND_WAIL:
            return float(self.cfg["wail_windup_ms"])
        return float(self.cfg["windup_ms"])

    def enter_windup(self):
        self.emit_telegraph()
        self.attack = None
        self.warning = None
        if self.kind == KIND_WAIL:
            cfg = self.cfg
            self.wail_cd_ms = float(cfg["wail_cooldown_ms"])
            self.warning = WailWarning(Vector2(self.pos), cfg["wail_radius"],
                                       cfg["wail_windup_ms"], source=self)

    def state_windup(self, dt):
        cfg = self.cfg
        if self.kind == KIND_WAIL:
            if self.warning is not None:
                self.warning.center = Vector2(self.pos)
                self.warning.update(dt)
            if self.fsm.elapsed(cfg["wail_windup_ms"]):
                self.release_wail()
                self.fsm.set_state("recover")
            return
        # Bit: formið verður til í fyrstu uppfærslu stöðunnar (eins og hjá Draugi).
        if self.attack is None:
            self.add_attack(Attack("circle", damage=cfg["damage"],
                                   telegraph_ms=cfg["windup_ms"], active_ms=BITE_ACTIVE_MS,
                                   source=self, center=self.pos, radius=cfg["hit_range"]))
        if self.fsm.elapsed(cfg["windup_ms"]):
            self.fsm.set_state("attack")

    def exit_windup(self):
        self.warning = None

    def release_wail(self):
        """Vælið gellur: Sunna innan hringsins fær dofnaðan lampa (nema í i-frames)."""
        cfg = self.cfg
        self.wails += 1
        self.wail_hit = False
        self.wave_ms = 0.0
        self.wave_pos = Vector2(self.pos)
        p = self.player
        if not self.player_alive():
            return
        if not circle_hit(self.pos, cfg["wail_radius"], p.pos, p.radius):
            return
        if p.invulnerable:
            self._emit("iframe_dodge", source_id=self.source_id)
            return
        dim_lantern(getattr(p, "lantern", None), cfg["wail_light_mult"], cfg["wail_ms"])
        self.wail_hit = True

    def state_attack(self, dt):
        if self.fsm.elapsed(BITE_ACTIVE_MS):
            self.attack = None
            self.fsm.set_state("recover")

    def state_recover(self, dt):
        ms = self.cfg["wail_recover_ms"] if self.kind == KIND_WAIL else self.cfg["recover_ms"]
        if self.fsm.elapsed(ms):
            self.kind = None
            self.fsm.set_state(self.chase_state)

    def enter_stunned(self):
        super().enter_stunned()
        self.warning = None
        self.kind = None

    def enter_fear(self):
        super().enter_fear()
        self.warning = None
        self.kind = None

    def die(self, source=None):
        self.warning = None
        super().die(source)

    def update(self, dt):
        ms = dt * 1000.0
        if not self.dead and self.wail_cd_ms > 0:
            self.wail_cd_ms = max(0.0, self.wail_cd_ms - ms)
        if self.wave_ms is not None:
            self.wave_ms += ms
            if self.wave_ms >= WAVE_VIS_MS:
                self.wave_ms = None
        super().update(dt)

    # ── Teikning ──────────────────────────────────
    def _tile_seen(self, pos):
        world = self.world
        if getattr(world, "see_all", False) or world.floor is None:
            return True
        return world.floor.tile_at(pos) in world.visible

    def draw_emissive(self, surf, cam, alpha):
        super().draw_emissive(surf, cam, alpha)
        if self.warning is not None and not self.dead and self._tile_seen(self.warning.center):
            self.warning.draw_emissive(surf, cam, alpha)
        if self.wave_ms is not None and self.wave_pos is not None \
                and self._tile_seen(self.wave_pos):
            self._draw_waves(surf, cam)

    def _draw_waves(self, surf, cam):
        """Hljóðbylgjur: WAVE_COUNT fölbláir hringir sem þenjast út í wail_radius og dofna."""
        t = self.wave_ms / WAVE_VIS_MS
        base = pygame.Color(WAIL_COLOR)
        cx, cy = round(self.wave_pos.x - cam[0]), round(self.wave_pos.y - cam[1])
        rmax = float(self.cfg["wail_radius"])
        for i in range(WAVE_COUNT):
            f = (t - i * WAVE_LAG) / max(1e-6, 1.0 - (WAVE_COUNT - 1) * WAVE_LAG)
            if f <= 0 or f >= 1:
                continue
            r = round(4 + (rmax - 4) * f)
            k = 1.0 - f
            color = pygame.Color(*(int(c * k) for c in base[:3]))
            pygame.draw.circle(surf, color, (cx, cy), r, 1)


__all__ = ["Utburdur", "WailWarning", "dim_lantern", "lantern_dim", "KIND_WAIL", "KIND_BITE"]
