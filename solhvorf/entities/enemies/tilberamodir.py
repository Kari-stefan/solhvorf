"""Tilberamóðir (v3 · V25; PLAN-V3.md, V25): ný Elite-vera 1. hæðar.

Í þjóðsögunni færir tilberinn húsmóður sinni mjólkina sem hann stelur. Tilberamóðir er
kyrrstæð (speed 0) og sendir Tilbera á send_ms fresti (fyrst eftir first_send_ms), mest
max_escorts á lífi í einu: þeir eru fylgdarmenn (`extra = True`, ekki í `director.enemies`
né budget) og hverfa þegar hún fellur. Tilberi stelur lýsi eins og Tilberi og flýr svo til
hennar; kemst hann til hennar með þýfið læknar hún sig um `heal` og hann hverfur (lýsið er
farið). Hún slær frá sér þegar Sunna er innan strike_range: hringur r strike_radius með
strike_warn_ms viðvörun, cfg["damage"] (1) damage.

Tölurnar: config.ENEMIES["tilberamodir"] (HP, radíus, damage) og
config.ELITE_VARIANTS["tilberamodir"] (reglan); skráð í content/packs/v25_elite.py.
"""

from pygame.math import Vector2

from ... import config
from ...combat.collision import Attack
from .base import Enemy, enemy_hp
from .tilberi import Tilberi

ATTACK_ACTIVE_MS = 100      # virki tími höggsins og lengd Attack-stöðunnar
SEND_OFFSET_PX = 4          # Tilberi birtist svona langt utan við hana, í átt að Sunnu
REACH_PAD_PX = 2            # Tilberi nær til hennar innan summu radía + 2 px
_EPS = 1e-6


def _elites():
    """v25_elites (letilega: sú eining flytur þessa inn í ELITE_CLASSES)."""
    from . import v25_elites
    return v25_elites


def variant_numbers(variant_id):
    table = getattr(config, "ELITE_VARIANTS", None)
    if table is None:
        from ... import content
        content.ensure_loaded()
        table = config.ELITE_VARIANTS
    return table[variant_id]


class EscortTilberi(Tilberi):
    """Tilberi Tilberamóður: stelur eins og Tilberi en flýr til hennar (ekki frá Sunnu);
    án hennar flýr hann eins og Tilberi. Drepinn skilur hann ekkert herfang eftir
    (endurgreiðsla lýsisins, regla Tilbera, helst)."""

    mother = None

    def _flee_goal(self):
        m = self.mother
        if m is not None and m.alive and not m.dead:
            return Vector2(m.pos)
        return super()._flee_goal()

    def drop_loot(self):
        pass


class Tilberamodir(Enemy):
    enemy_id = "tilberamodir"
    variant_id = "tilberamodir"
    chase_state = "idle"            # hreyfist aldrei

    def __init__(self, world, pos, biome_index=None, elite=False):
        self.vcfg = variant_numbers(self.variant_id)
        super().__init__(world, pos, biome_index=biome_index, elite=elite)
        if self.elite:
            self.max_hp = self.hp = max(1, int(round(
                enemy_hp(self.cfg, biome_index) * float(self.vcfg["hp_mult"]))))
        self.send_left_ms = float(self.vcfg["first_send_ms"])
        self.escorts = []               # Tilberarnir hennar (lifandi og nýdauðir)
        self.healed = 0                 # hve mikið þýfið hefur læknað hana

    # ── Fylgdarmenn ───────────────────────────────
    def living_escorts(self):
        return [e for e in self.escorts if e.alive and not e.dead]

    def _send_pos(self):
        V = _elites()
        p = self.player
        d = (Vector2(p.pos) - self.pos) if p is not None else Vector2(1, 0)
        if d.length_squared() <= _EPS:
            d = Vector2(1, 0)
        r = float(config.ENEMIES["tilberi"]["radius"])
        pos = self.pos + d.normalize() * (self.radius + r + SEND_OFFSET_PX)
        room = V.fight_room(self.world, self.pos)
        return pos if V.free_spot(self.world, pos, r, room) else Vector2(self.pos)

    def send(self):
        """Einn Tilberi af stað (ef færri en max_escorts lifa). Skilar honum eða None."""
        if len(self.living_escorts()) >= int(self.vcfg["max_escorts"]):
            return None
        t = _elites().spawn_escort(self, self.vcfg["escort"], self._send_pos(), EscortTilberi)
        if t is None:
            return None
        t.mother = self
        self.escorts.append(t)
        return t

    def receive(self):
        """Tilberar sem eru komnir til hennar með þýfi: hún læknast um heal og þeir hverfa."""
        V = _elites()
        for t in self.living_escorts():
            if not t.has_loot:
                continue
            if (t.pos - self.pos).length() > self.radius + t.radius + REACH_PAD_PX:
                continue
            before = self.hp
            self.hp = min(self.max_hp, self.hp + int(self.vcfg["heal"]))
            self.healed += self.hp - before
            V.vanish(t)
        self.escorts = [e for e in self.escorts if e.alive]

    # ── Viðbrögð ──────────────────────────────────
    def on_hurt(self, amount, source):
        """Hún vaknar ekki í eltingu (hreyfist aldrei)."""

    def can_strike(self):
        p = self.player
        return (self.player_alive() and self.dist_to(p) <= self.vcfg["strike_range"]
                and self.has_los(p))

    # ── Stöður ────────────────────────────────────
    def state_idle(self, dt):
        if self.can_strike():
            self.fsm.set_state("windup")

    def state_chase(self, dt):
        self.fsm.set_state("idle")

    def enter_windup(self):
        self.emit_telegraph()
        self.attack = None

    def state_windup(self, dt):
        v = self.vcfg
        if self.attack is None:
            self.add_attack(Attack("circle", damage=self.cfg["damage"],
                                   telegraph_ms=v["strike_warn_ms"],
                                   active_ms=ATTACK_ACTIVE_MS, source=self,
                                   center=Vector2(self.pos), radius=v["strike_radius"]))
        if self.fsm.elapsed(v["strike_warn_ms"]):
            self.fsm.set_state("attack")

    def state_attack(self, dt):
        if self.fsm.elapsed(ATTACK_ACTIVE_MS):
            self.attack = None
            self.fsm.set_state("recover")

    def state_recover(self, dt):
        if self.fsm.elapsed(self.vcfg["strike_recover_ms"]):
            self.fsm.set_state("idle")

    def windup_total_ms(self):
        return float(self.vcfg["strike_warn_ms"])

    def update(self, dt):
        super().update(dt)
        if self.dead or not self.alive:
            return
        self.send_left_ms -= dt * 1000.0
        if self.send_left_ms <= _EPS:
            self.send_left_ms += float(self.vcfg["send_ms"])
            self.send()
        self.receive()

    def die(self, source=None):
        if self.dead:
            return
        super().die(source)
        _elites().dismiss_escorts(self.world, owner=self)
        self.escorts = []


__all__ = ["EscortTilberi", "Tilberamodir"]
