"""V23 · Rúnir 18 → 26 og tíu bandrúnir: klasarnir átján (PLAN-V3.md, V23).

Hver ný rún og hver bandrún á einn klasa hér; tölurnar eru í RUNES[id] (skráðar í
`content/packs/v23_runir.py`). Rúnirnar teikna ekkert og flytja ekkert inn úr `states/`
eða `ui/` (kafli 19). Þær tala við `world` (RunState í leiknum, gervihlutur í prófum).

- Sameiginlegt (`_V23Rune`): atburðir á EventBus (owner=self) skráðir í on_acquire og
  afskráðir í on_remove; eftir on_remove (`removed`) leggja þær ekkert til tölu
  (`contributions` og `modify` óbreytt), svo áhrifin hverfa í lok runs.
- `tick(dt)` (Jór, Vend, Gandreið, Sólbruni, Skelfir) og `on_floor(world)` (Skelfir,
  Miðnætursól) kallar viðbótin `addons/v23_runir.py`, ekki run.py.
- Bossar hunsa vönkun, hægingu og bakslag (kafli 12): Elgur og Dagur vanka þá ekki, og
  Boss-hæging Hrímhagls (`slow(0.5, 1200)`) fer í gegnum `Boss.slow`, sem gerir ekkert.
"""

import random

from pygame.math import Vector2

from ..combat.collision import swept_hit
from ..config import RUNES
from ..core.rng import mix_seed
from .base import Rune, StatRune

SHADOW_ID = "skuggabaldur"          # Sólbruni brennir ekki Skuggabaldur
MS_PER_S = 1000.0
_TIMER_EPS_MS = 1e-6


# ── Hjálparföll ───────────────────────────────────
def _alive_enemies(world):
    for e in list(getattr(world, "enemies", ()) or ()):
        if e.alive and not getattr(e, "dead", False) and not getattr(e, "intangible", False):
            yield e                 # ── X22 (bylgja 6) ── ósnertanleg vera er ekki skotmark


def _is_boss(enemy):
    return getattr(enemy, "boss_id", None) is not None


def _stat(world, name, base):
    """world.stat(name, base), eða grunngildið ef heimurinn hefur ekkert stat."""
    stat = getattr(world, "stat", None) if world is not None else None
    return stat(name, base) if stat is not None else base


def _near(world, center, radius):
    """Lifandi óvinir innan `radius` px frá `center`."""
    center = Vector2(center)
    r2 = float(radius) ** 2
    return [e for e in _alive_enemies(world) if (e.pos - center).length_squared() <= r2]


def _away(enemy, origin, fallback_x=1.0):
    d = Vector2(enemy.pos) - Vector2(origin)
    if d.length_squared() > 0:
        return d.normalize()
    return Vector2(1.0 if fallback_x >= 0 else -1.0, 0.0)


class _V23Rune(Rune):
    """Grunnur nýju rúnanna: heimurinn, atburðir og `removed`."""

    events = ()                     # [(atburður, nafn aðferðar)]

    def __init__(self, rune_id):
        super().__init__(rune_id)
        self.world = None
        self.removed = False
        self._subscribed_bus = None

    def on_acquire(self, world):
        self.world = world
        self.removed = False
        bus = self._bus(world)
        if bus is not None and hasattr(bus, "subscribe") and self.events:
            for event, method in self.events:
                bus.subscribe(event, getattr(self, method), owner=self)
            self._subscribed_bus = bus
        super().on_acquire(world)       # StatRune: max_hp/heal (ekkert hér)

    def on_remove(self, world):
        bus = self._subscribed_bus
        if bus is not None:
            bus.unsubscribe_owner(self)
        self._subscribed_bus = None
        self.removed = True

    def contributions(self):
        """StatRune-undirklasar: ekkert eftir on_remove."""
        if self.removed:
            return []
        return super().contributions()

    def modify(self, name, value, world):
        if self.removed:
            return value
        return self._modify(name, value, world if world is not None else self.world)

    def _modify(self, name, value, world):
        return value

    @property
    def player(self):
        return self._player(self.world)

    @property
    def active(self):
        return self.world is not None and not self.removed


# ══ Bandrúnirnar tíu ═══════════════════════════════
class MidnaetursolRune(_V23Rune):
    """Miðnætursól (Sól + Úr): ljós lampans fer aldrei undir min_radius_frac meðan lýsi
    er eftir (Lantern.min_radius_frac)."""

    def _apply(self, frac):
        player = self.player
        lantern = getattr(player, "lantern", None)
        if lantern is not None:
            lantern.min_radius_frac = float(frac)

    def on_acquire(self, world):
        super().on_acquire(world)
        self._apply(self.cfg["min_radius_frac"])

    def on_floor(self, world):
        if self.active:
            self._apply(self.cfg["min_radius_frac"])

    def on_remove(self, world):
        self._apply(0.0)
        super().on_remove(world)


class HrimhaglRune(_V23Rune):
    """Hrímhagl (Hagall + Íss): hail_radius × radius_mult; óvinir í haglinu vankast
    (Boss: slow, sem Bossar hunsa)."""

    events = (("dash_used", "_on_dash_used"),)

    def _modify(self, name, value, world):
        if name == "hail_radius":
            return value * self.cfg["radius_mult"]
        return value

    def _on_dash_used(self, pos=None, **_):
        world = self.world
        if world is None or pos is None or self.removed:
            return
        radius = _stat(world, "hail_radius", RUNES["hagall"]["radius"])
        for e in _near(world, pos, radius):
            if _is_boss(e):
                e.slow(self.cfg["boss_slow"], self.cfg["boss_slow_ms"])
            else:
                e.stun(self.cfg["stun_ms"])


class BerserksgangurRune(_V23Rune, StatRune):
    """Berserksgangur (Týr + Nauð): need_hp set 4 (StatRune); meðan skilyrði Nauðar
    gildir er melee_interval_mult × interval_mult."""

    def _naud_active(self, world):
        player = self._player(world)
        if player is None:
            return False
        return player.hp <= _stat(world, "need_hp", RUNES["naud"]["hp"])

    def _modify(self, name, value, world):
        if name == "melee_interval_mult" and self._naud_active(world):
            return value * self.cfg["interval_mult"]
        return value


class SkelfirRune(_V23Rune, StatRune):
    """Skelfir (Óss + Ægishjálmur): flare_cost set 10 (StatRune); óttaslegnir óvinir taka
    × feared_mult (CollisionSystem.damage_mods; tengt aftur á hverri hæð)."""

    def __init__(self, rune_id):
        super().__init__(rune_id)
        self._collision = None

    def damage_mod(self, target):
        if getattr(target, "feared", False):
            return float(self.cfg["feared_mult"])
        return 1.0

    def _attach(self, world):
        collision = getattr(world, "collision", None) if world is not None else None
        if collision is self._collision:
            return
        self._detach()
        mods = getattr(collision, "damage_mods", None)
        if mods is None:
            return
        if self.damage_mod not in mods:
            mods.append(self.damage_mod)
        self._collision = collision

    def _detach(self):
        mods = getattr(self._collision, "damage_mods", None)
        if mods is not None:
            while self.damage_mod in mods:
                mods.remove(self.damage_mod)
        self._collision = None

    def on_acquire(self, world):
        super().on_acquire(world)
        self._attach(world)

    def on_floor(self, world):
        if self.active:
            self._attach(world)

    def tick(self, dt):
        if self.active:
            self._attach(self.world)

    def on_remove(self, world):
        self._detach()
        super().on_remove(world)


class GandreidRune(_V23Rune):
    """Gandreið (Reið + Lögur): hver óvinur sem slóð Dash-ins snertir tekur damage, einu
    sinni per Dash. Slóðin er gengin í tick frá upphafsstað dash_used að stöðu Sunnu."""

    events = (("dash_used", "_on_dash_used"),)

    def __init__(self, rune_id):
        super().__init__(rune_id)
        self._from = None               # síðasti punktur slóðarinnar (None = ekkert Dash)
        self._hit = set()               # id() óvina sem hafa fengið damage í þessu Dash

    def _on_dash_used(self, pos=None, **_):
        if self.removed or pos is None:
            return
        self._from = Vector2(pos)
        self._hit = set()

    def tick(self, dt):
        if self._from is None or not self.active:
            return
        world = self.world
        player = self.player
        if player is None:
            self._from = None
            return
        start, end = Vector2(self._from), Vector2(player.pos)
        collision = getattr(world, "collision", None)
        if collision is not None:
            radius = float(getattr(player, "radius", 0.0))
            for e in _alive_enemies(world):
                if id(e) in self._hit:
                    continue
                if swept_hit(start, end, radius, e.pos, e.radius):
                    self._hit.add(id(e))
                    collision.deal_damage(e, self.cfg["damage"], source=player)
        self._from = end
        if getattr(player, "state", None) != "dash":
            self._from = None
            self._hit = set()


class GnaegdRune(_V23Rune):
    """Gnægð (Fé + Bjarkan): tunnur gefa silfur-pickup (eigin slembiröð) og kistur
    chest_oil lýsi til viðbótar (tvöfalt)."""

    events = (("barrel_opened", "_on_barrel_opened"), ("chest_opened", "_on_chest_opened"))

    def __init__(self, rune_id):
        super().__init__(rune_id)
        self._rng = random.Random(self.cfg["salt"])

    def on_acquire(self, world):
        super().on_acquire(world)
        ctx = getattr(world, "ctx", None)
        seed = getattr(ctx, "seed", 0) if ctx is not None else 0
        self._rng = random.Random(mix_seed(seed, 0) ^ int(self.cfg["salt"]))

    def _on_barrel_opened(self, pos=None, **_):
        world = self.world
        spawn = getattr(world, "spawn_pickup", None) if world is not None else None
        if self.removed or spawn is None or pos is None:
            return
        lo, hi = self.cfg["silver"]
        spawn("silver", Vector2(pos), self._rng.randint(int(lo), int(hi)))

    def _on_chest_opened(self, **_):
        player = self.player
        if self.removed or player is None:
            return
        player.lantern.gain(self.cfg["chest_oil"], "chest")


class SolbruniRune(_V23Rune):
    """Sólbruni (Sól + Kaun): óvinir innan lantern.radius() taka damage á interval_ms
    fresti (án bónusa og crit; hvorki Skuggabaldur né ósæranlegir). Aðeins upplýstir
    óvinir (`lit`) brenna, svo bruninn fer ekki gegnum veggi (ákvörðun V23 B)."""

    def __init__(self, rune_id):
        super().__init__(rune_id)
        self._acc_ms = 0.0

    def tick(self, dt):
        if not self.active:
            return
        self._acc_ms += dt * MS_PER_S
        interval = float(self.cfg["interval_ms"])
        while self._acc_ms >= interval - _TIMER_EPS_MS:
            self._acc_ms -= interval
            self.burn()

    def burn(self):
        """Eitt brunaskref; skilar fjölda óvina sem fengu damage."""
        world = self.world
        player = self.player
        collision = getattr(world, "collision", None) if world is not None else None
        if player is None or getattr(player, "dead", False) or collision is None:
            return 0
        n = 0
        for e in _near(world, player.pos, player.lantern.radius()):
            if getattr(e, "enemy_id", None) == SHADOW_ID or getattr(e, "invulnerable", False):
                continue
            if not getattr(e, "lit", True):     # ── V23 B ── aðeins það sem lampinn lýsir
                continue
            if collision.deal_damage(e, self.cfg["damage"], source=player, dot=True) > 0:
                n += 1
        return n


class JotunmodurRune(_V23Rune):
    """Jötunmóður (Þurs + Ár): harvest_heal set heal og harvest_oil set oil (HarvestRune
    les þau gegnum world.stat)."""

    def _modify(self, name, value, world):
        if name == "harvest_heal":
            return self.cfg["heal"]
        if name == "harvest_oil":
            return self.cfg["oil"]
        return value


class BanaskotRune(_V23Rune):
    """Banaskot (Kaun + Ýr): special_crit_chance → max(gildi, chance)."""

    def _modify(self, name, value, world):
        if name == "special_crit_chance":
            return max(value, self.cfg["chance"])
        return value


class DagrenningRune(_V23Rune):
    """Dagrenning (Dagur + Óss): Blossi kveikir ókeypis á öllum slökktum eldstæðum innan
    radius px."""

    events = (("flare_used", "_on_flare_used"),)

    def _on_flare_used(self, pos=None, **_):
        world = self.world
        if self.removed or world is None or pos is None:
            return
        center = Vector2(pos)
        r2 = float(self.cfg["radius"]) ** 2
        for b in list(getattr(world, "braziers", ()) or ()):
            if not b.lit and (b.pos - center).length_squared() <= r2:
                b.ignite()


# ══ Fornrúnirnar átta ═══════════════════════════════
class JorRune(_V23Rune):
    """Jór: eftir Dash +speed í ms."""

    events = (("dash_used", "_on_dash_used"),)

    def __init__(self, rune_id):
        super().__init__(rune_id)
        self.left_ms = 0.0

    def _on_dash_used(self, **_):
        if not self.removed:
            self.left_ms = float(self.cfg["ms"])

    def tick(self, dt):
        if self.left_ms > 0:
            self.left_ms -= dt * MS_PER_S
            if self.left_ms <= _TIMER_EPS_MS:
                self.left_ms = 0.0

    def _modify(self, name, value, world):
        if name == "speed_mult" and self.left_ms > 0:
            return value + self.cfg["speed"]
        return value


class VendRune(_V23Rune):
    """Vend: hvert dráp +1 stig (mest max_stacks), damage_bonus + damage × stig; öll stig
    falla eftir decay_ms án dráps."""

    events = (("enemy_killed", "_on_enemy_killed"),)

    def __init__(self, rune_id):
        super().__init__(rune_id)
        self.stacks = 0
        self.left_ms = 0.0

    def _on_enemy_killed(self, **_):
        if self.removed:
            return
        self.stacks = min(int(self.cfg["max_stacks"]), self.stacks + 1)
        self.left_ms = float(self.cfg["decay_ms"])

    def tick(self, dt):
        if self.stacks <= 0:
            return
        self.left_ms -= dt * MS_PER_S
        if self.left_ms <= _TIMER_EPS_MS:
            self.left_ms = 0.0
            self.stacks = 0

    def _modify(self, name, value, world):
        if name == "damage_bonus" and self.stacks > 0:
            return value + self.cfg["damage"] * self.stacks
        return value


class IngRune(_V23Rune, StatRune):
    """Ing: reward_chance set 1,0 (StatRune; RoomFightMixin.roll_reward les það)."""


class GjofRune(_V23Rune):
    """Gjöf: rúnasteinar og Bossar bjóða `extra` rúnum fleira (RuneManager.offer les
    hana; Huldukonan óbreytt)."""


class ElgurRune(_V23Rune, StatRune):
    """Elgur: iframes_ms + 400 (StatRune); player_hit → óvinir innan radius hrökkva
    push_px frá (bakslag gegnum move_circle: stöðvast við vegg og læstar dyr) og vankast
    í stun_ms. Bossar: ekkert (bakslag 0)."""

    events = (("player_hit", "_on_player_hit"),)

    def _on_player_hit(self, **_):
        world = self.world
        player = self.player
        if self.removed or world is None or player is None:
            return
        push = float(self.cfg["push_px"])
        facing = getattr(player, "facing", 1)
        for e in _near(world, player.pos, self.cfg["radius"]):
            if _is_boss(e):
                continue
            e.apply_knockback(_away(e, player.pos, facing) * push)
            e.stun(self.cfg["stun_ms"])


class PerdRune(_V23Rune):
    """Perð: við oil lýsi eða minna +damage og +speed; shadow_delay_ms × shadow_mult."""

    def _dark(self, world):
        player = self._player(world)
        lantern = getattr(player, "lantern", None)
        return lantern is not None and lantern.oil <= self.cfg["oil"]

    def _modify(self, name, value, world):
        if name == "shadow_delay_ms":
            return value * self.cfg["shadow_mult"]
        if name == "damage_bonus" and self._dark(world):
            return value + self.cfg["damage"]
        if name == "speed_mult" and self._dark(world):
            return value + self.cfg["speed"]
        return value


class OdalRune(_V23Rune):
    """Óðal: damage_bonus + damage × ⌊silfur / per_silver⌋, mest max."""

    def bonus(self, world):
        ctx = getattr(world, "ctx", None) if world is not None else None
        silver = int(getattr(ctx, "silver", 0) or 0) if ctx is not None else 0
        steps = max(0, silver) // int(self.cfg["per_silver"])
        return min(float(self.cfg["max"]), self.cfg["damage"] * steps)

    def _modify(self, name, value, world):
        if name == "damage_bonus":
            return value + self.bonus(world)
        return value


class DagurRune(_V23Rune, StatRune):
    """Dagur: brazier_cost set 5 (StatRune); eldstæði sem kviknar særir óvini innan
    radius px (damage) og vankar þá (stun_ms; Boss: damage, ekkert vank)."""

    events = (("brazier_changed", "_on_brazier_changed"),)

    def _on_brazier_changed(self, pos=None, lit=False, **_):
        world = self.world
        if self.removed or not lit or world is None or pos is None:
            return
        collision = getattr(world, "collision", None)
        player = self.player
        for e in _near(world, pos, self.cfg["radius"]):
            if not _is_boss(e):
                e.stun(self.cfg["stun_ms"])
            if collision is not None:
                collision.deal_damage(e, self.cfg["damage"], source=player)


# Skráningarröðin: bandrúnirnar tíu, svo fornrúnirnar átta (content/packs/v23_runir.py).
BANDRUNE_CLASSES = {
    "midnaetursol": MidnaetursolRune,
    "hrimhagl": HrimhaglRune,
    "berserksgangur": BerserksgangurRune,
    "skelfir": SkelfirRune,
    "gandreid": GandreidRune,
    "gnaegd": GnaegdRune,
    "solbruni": SolbruniRune,
    "jotunmodur": JotunmodurRune,
    "banaskot": BanaskotRune,
    "dagrenning": DagrenningRune,
}
FORNRUNE_CLASSES = {
    "jor": JorRune,
    "vend": VendRune,
    "ing": IngRune,
    "gjof": GjofRune,
    "elgur": ElgurRune,
    "perd": PerdRune,
    "odal": OdalRune,
    "dagur": DagurRune,
}
V23_CLASSES = {**BANDRUNE_CLASSES, **FORNRUNE_CLASSES}

__all__ = ["V23_CLASSES", "BANDRUNE_CLASSES", "FORNRUNE_CLASSES"] + [
    c.__name__ for c in V23_CLASSES.values()]

