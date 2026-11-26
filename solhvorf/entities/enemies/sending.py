"""Sending (áfangi 2, P17): draugur eða fluga sem galdramaður sendir til að granda manni.

Þjóðtrúin: sendingin FINNUR alltaf þann sem hún er send á. Reglan í leiknum: **hún
fer í gegnum veggi og eltir þig hvert sem er.** Kemur aðeins í fyrirsátum
(viðbótin `galdravedur`) og atburðum, aldrei í pool bardagaherbergja.

Chase → Windup → Attack (stunga) → Recover → Chase.

- Svífur beint að Sunnu í gegnum veggi (eins og Skuggabaldur: `_move_by` án veggja).
- Innan cfg["aim_range"], á gólfi og með sjónlínu á Sunnu, stoppar hún og miðar:
  rauð LÍNU-viðvörun (segment, cfg["lunge_px"] langt) í cfg["windup_ms"] í átt að
  Sunnu eins og hún stóð þegar aðdragandinn hófst. Hún miðar aðeins úr séðum stað,
  svo viðvörunin sést alltaf (árásarform sjást aðeins ef uppruni þeirra sést).
- Stungan: hún þýtur eftir línunni á cfg["lunge_ms"]; cfg["damage"] damage ef línan
  hittir Sunnu (Attack í CollisionSystem; i-frames forða).
- Hvílir í cfg["recover_ms"] (auðvelt að slá hana) og byrjar aftur.
- hp 1: deyr við eitt högg. Blossi vankar (grunnklasinn).
"""

from pygame.math import Vector2

from ...combat.collision import Attack
from ...config import ENEMIES, LAMP, TILE

from .base import Enemy

_EPS = 1e-9


class Sending(Enemy):
    enemy_id = "sending"

    def __init__(self, world, pos, biome_index=None, elite=False):
        super().__init__(world, pos, biome_index=biome_index, elite=elite)
        self.aim_dir = Vector2(1, 0)
        self.lunge_from = None
        self.fsm.set_state("chase")     # send á Sunnu: leitar aldrei, finnur hana alltaf

    # ── Hreyfing í gegnum veggi ───────────────────
    def _move_by(self, delta):
        """Í gegnum veggi (eins og Skuggabaldur), en innan marka hæðarinnar."""
        pos = self.pos + Vector2(delta)
        floor = getattr(self.world, "floor", None)
        if floor is not None:
            pos.x = min(max(pos.x, 0.0), floor.w * TILE - _EPS)
            pos.y = min(max(pos.y, 0.0), floor.h * TILE - _EPS)
        self.pos = pos

    def in_wall(self):
        floor = getattr(self.world, "floor", None)
        return floor is not None and floor.is_wall(*floor.tile_at(self.pos))

    def can_aim(self, p):
        """Miðar aðeins af gólfi með raunverulega sjónlínu á Sunnu (viðvörunin sést)."""
        return (self.dist_to(p) <= self.cfg["aim_range"] and not self.in_wall()
                and self.has_los(p))

    def seen(self):
        return True                     # sendingin finnst líka inni í veggjum

    # ── Stöður ────────────────────────────────────
    def state_idle(self, dt):
        self.fsm.set_state("chase")

    def state_chase(self, dt):
        p = self.player
        if p is None:
            return
        if self.player_alive() and self.can_aim(p):
            self.fsm.set_state("windup")
            return
        self.move_toward(p.pos, dt, self.speed)

    def enter_windup(self):
        self.emit_telegraph()
        self.attack = None
        p = self.player
        if p is not None:
            d = p.pos - self.pos
            if d.length_squared() > _EPS:
                self.aim_dir = d.normalize()
        self.lunge_from = Vector2(self.pos)

    def lunge_end(self):
        return self.lunge_from + self.aim_dir * self.cfg["lunge_px"]

    def state_windup(self, dt):
        cfg = self.cfg
        # Formið verður til í fyrstu uppfærslu stöðunnar (eins og hjá Draugi), svo
        # telegraph og Windup enda í sama skrefi.
        if self.attack is None:
            self.add_attack(Attack("segment", damage=cfg["damage"],
                                   telegraph_ms=cfg["windup_ms"],
                                   active_ms=cfg["lunge_ms"], source=self,
                                   p0=Vector2(self.lunge_from), p1=self.lunge_end(),
                                   width=cfg["lunge_width"]))
        if self.fsm.elapsed(cfg["windup_ms"]):
            self.fsm.set_state("attack")

    def state_attack(self, dt):
        cfg = self.cfg
        f = min(1.0, self.fsm.time_ms / max(1.0, float(cfg["lunge_ms"])))
        self.pos = self.lunge_from + self.aim_dir * (cfg["lunge_px"] * f)
        self._move_by(Vector2(0, 0))    # innan marka hæðarinnar
        if self.fsm.elapsed(cfg["lunge_ms"]):
            self.attack = None
            self.fsm.set_state("recover")

    # ── Herfang: silfur (0, 1) gefur ekki tóman pening ──
    def drop_loot(self):
        world = self.world
        rng = getattr(world, "rng", None)
        spawn = getattr(world, "spawn_pickup", None)
        if rng is None or spawn is None:
            return
        pos = Vector2(self.pos)
        silver = self.cfg.get("silver")
        if silver:
            amount = rng.randint(*silver)
            if amount > 0:
                spawn("silver", pos, amount)
        stat = getattr(world, "stat", None)
        chance = stat("drop_chance", LAMP["drop_chance"]) if stat is not None \
            else LAMP["drop_chance"]
        if rng.random() < chance:
            spawn("oil", pos, LAMP["drop_oil"])


__all__ = ["Sending"]
