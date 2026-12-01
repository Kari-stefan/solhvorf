"""Lantern: lampi Sunnu (kafli 8, „Lampinn“; kafli 20).

Geymir lýsi (`oil`) sem brennur og ræður ljósradíus. Allar tölur koma úr
LAMP í config.py. Lantern er ekki Entity og teiknar ekkert.

Atburðir (ef `bus` er gefinn):
- `oil_changed(oil, delta, reason)`: við gain/spend sem breytir lýsi og við
  bruna í hvert sinn sem heiltöluhluti lýsisins breytist (reason "burn").
- `oil_low()`: einu sinni þegar lýsið fer undir low_oil.
- `oil_empty()`: einu sinni þegar lýsið nær 0.

v3 · V23: `min_radius_frac` (0.0 sjálfgefið; bandrúnin Miðnætursól setur 0.6): meðan lýsi
er eftir fer lýsisradíusinn ekki undir min_radius_frac × radius_max (á undan light_mult,
dim og dofnunum). Með 0.0 er radíusinn nákvæmlega sá sami og áður.

v3 · V39: `max_oil` er eiginleiki (property) með sjálfgildið LAMP["max_oil"]. Tilberasmjör
hækkar það út runið (100 → 120; lýsið sjálft hækkar ekki). Breyting sendir
`max_oil_changed(max_oil)` (HUD og annað sem sýnir hlutfall les það); sé hámarkið lækkað
fer lýsið ekki yfir það. Ljósradíusinn fylgir lýsinu eins og áður og fer ekki yfir
radius_max (lýsi umfram LAMP["max_oil"] lengir tímann, ekki ljósið).
"""

import math

from ..config import LAMP

MS_PER_S = 1000.0
_BOOST_EPS_MS = 1e-6        # tímamælir undir þessu (ms) telst búinn

# Flökt (kafli 8: „radíus ± 2 px á 100 ms fresti“): deterministic hash af
# númeri flökt-bilsins, ekki alþjóðlegt random. Fastar hashsins eru ekki
# spilunartölur.
_FLICKER_HASH_MUL = 2654435761
_FLICKER_HASH_SHIFT = 13
_FLICKER_HASH_MASK = 0xFFFFFFFF


def light_radius(oil):
    """r = radius_min + (radius_max − radius_min) × oil / max_oil (kafli 8)."""
    lo, hi = LAMP["radius_min"], LAMP["radius_max"]
    oil = min(oil, LAMP["max_oil"])         # V39: lýsi umfram grunnhámarkið stækkar ekki ljósið
    return float(lo + (hi - lo) * oil / LAMP["max_oil"])


def _flicker_offset(step):
    """Heiltala í [−flicker_px, flicker_px] fyrir flökt-bil númer `step`."""
    px = int(LAMP["flicker_px"])
    if px <= 0:
        return 0
    h = (step * _FLICKER_HASH_MUL) & _FLICKER_HASH_MASK
    h ^= h >> _FLICKER_HASH_SHIFT
    return h % (2 * px + 1) - px


class Lantern:
    def __init__(self, bus=None):
        self.bus = bus
        self._max_oil = float(LAMP["max_oil"])     # V39: eiginleikinn max_oil
        self.oil = float(LAMP["start_oil"])
        self.drain_mult = 1.0
        self.light_mult = 1.0
        self.min_radius_frac = 0.0      # V23: Miðnætursól (lágmark lýsisradíus meðan lýsi > 0)
        self.dim = 1.0                  # tímabundinn margfaldari (Myrkrið Grýlu), óháður rúnum
        self.boosts = []                # [[margfaldari, ms eftir]] (boost_drain)
        self.dims = []                  # [[margfaldari, ms eftir]] (dim_for, áfangi 2 P17)
        self.time_ms = 0.0
        self._burn_int = math.floor(self.oil)
        self._burn_acc = 0.0
        self._low_sent = self.low
        self._empty_sent = self.empty

    # ── Eiginleikar ───────────────────────────────
    @property
    def max_oil(self):
        """Hámarkslýsi (V39; sjálfgefið LAMP["max_oil"])."""
        return self._max_oil

    @max_oil.setter
    def max_oil(self, value):
        value = float(value)
        if value == self._max_oil:
            return
        self._max_oil = value
        if self.oil > value:
            delta = value - self.oil
            self.oil = value
            self._changed(delta, "max_oil")
        self._emit("max_oil_changed", max_oil=value)

    @property
    def low(self):
        return self.oil < LAMP["low_oil"]

    @property
    def empty(self):
        return self.oil <= 0

    def radius(self):
        """Spilunarradíus (ekkert flökt): light_radius(oil) × light_mult × dim × dim_mult.
        V23: light_radius(oil) fer ekki undir min_radius_frac × radius_max meðan lýsi > 0."""
        base = light_radius(self.oil)
        if self.min_radius_frac > 0 and self.oil > 0:
            base = max(base, self.min_radius_frac * LAMP["radius_max"])
        r = base * self.light_mult * self.dim
        if self.dims:
            r *= self.dim_mult
        return r

    def visual_radius(self):
        """radius() ± flökt; aðeins útlit."""
        step = int(self.time_ms // LAMP["flicker_ms"])
        return self.radius() + _flicker_offset(step)

    @property
    def boost_mult(self):
        """Sterkasti virki tímabundni brunamargfaldarinn (1 ef enginn)."""
        if not self.boosts:
            return 1.0
        return max(m for m, _ in self.boosts)

    @property
    def dim_mult(self):
        """Lægsti virki tímabundni radíusmargfaldarinn (1 ef enginn); leggjast ekki saman."""
        if not self.dims:
            return 1.0
        return min(m for m, _ in self.dims)

    # ── Breytingar ────────────────────────────────
    def dim_for(self, mult, ms):
        """Ljósradíus × mult í ms (leikjatími), t.d. væl Útburðar (áfangi 2, P17).
        Fleiri samtímis: lægsti margfaldarinn gildir. Lýsið breytist ekki."""
        if ms <= 0 or mult <= 0:
            return
        self.dims.append([float(mult), float(ms)])

    def clear_dims(self):
        """Allar tímabundnar dofnanir hverfa (ný hæð)."""
        self.dims = []

    def boost_drain(self, mult, ms):
        """Bruninn × mult í ms (leikjatími); sterkasti virki margfaldarinn gildir."""
        if ms <= 0 or mult <= 0:
            return
        self.boosts.append([float(mult), float(ms)])

    def _emit(self, event, **data):
        if self.bus is not None:
            self.bus.emit(event, **data)

    def _check_thresholds(self):
        if self.low:
            if not self._low_sent:
                self._low_sent = True
                self._emit("oil_low")
        else:
            self._low_sent = False
        if self.empty:
            if not self._empty_sent:
                self._empty_sent = True
                self._emit("oil_empty")
        else:
            self._empty_sent = False

    def _changed(self, delta, reason):
        self._burn_int = math.floor(self.oil)
        self._burn_acc = 0.0
        self._emit("oil_changed", oil=self.oil, delta=delta, reason=reason)
        self._check_thresholds()

    def spend(self, cost, reason="spend"):
        """Dregur `cost` frá; False (og engin breyting) ef lýsi dugar ekki."""
        cost = float(cost)
        if cost < 0 or cost > self.oil:
            return False
        if cost > 0:
            self.oil = max(0.0, self.oil - cost)
            self._changed(-cost, reason)
        return True

    def gain(self, amount, reason=""):
        """Bætir við, klemmt við hámark; skilar því sem raunverulega bættist við."""
        amount = float(amount)
        if amount <= 0:
            return 0.0
        before = self.oil
        self.oil = min(self.max_oil, self.oil + amount)
        added = self.oil - before
        if added > 0:
            self._changed(added, reason)
        return added

    def update(self, dt):
        """Lýsið brennur drain_per_s × drain_mult × boost_mult × dt; fer aldrei undir 0."""
        self.time_ms += dt * MS_PER_S
        mult = self.drain_mult * self.boost_mult
        if self.boosts:
            step_ms = dt * MS_PER_S
            for b in self.boosts:
                b[1] -= step_ms
            self.boosts = [b for b in self.boosts if b[1] > _BOOST_EPS_MS]
        if self.dims:
            step_ms = dt * MS_PER_S
            for d in self.dims:
                d[1] -= step_ms
            self.dims = [d for d in self.dims if d[1] > _BOOST_EPS_MS]
        if self.oil <= 0:
            return
        burn = min(self.oil, LAMP["drain_per_s"] * mult * dt)
        if burn <= 0:
            return
        self.oil = max(0.0, self.oil - burn)
        self._burn_acc += burn
        whole = math.floor(self.oil)
        if whole != self._burn_int or self.oil <= 0:
            delta = -self._burn_acc
            self._burn_int = whole
            self._burn_acc = 0.0
            self._emit("oil_changed", oil=self.oil, delta=delta, reason="burn")
        self._check_thresholds()
