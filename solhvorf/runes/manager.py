"""RuneManager (kafli 10 og 20): tilboð eftir rarity, rúnir runsins og breyttar tölur.

v3 · V21: læstar rúnir (meta/unlocks.py) detta úr lausa listanum áður en dregið er
(sami fjöldi slembikalla). Nýopnuð rún (tilkynnt í lok síðasta runs) er í sæti 0 í
fyrsta tilboði runsins með ≥ 2 sætum (og næsta nýopnaða í því næsta). Án gáttar (hlutur
án game, --smoke) er tilboðið nákvæmlega eins og áður."""

from ..config import RARITY_WEIGHTS, RUNES
from .base import StatRune

FRESH_MIN_SLOTS = 2             # V21: nýopnuð rún fer aðeins í tilboð með ≥ 2 sætum


def _gate(world):
    from ..meta.unlocks import gate_of     # letilega: runes flytur ekki inn meta við ræsingu
    return gate_of(world)


class RuneManager:
    def __init__(self, world=None, bus=None):
        self.world = world
        self.bus = bus
        self.runes = []             # Rune-hlutir í þeirri röð sem þeir fengust
        self.fresh_shown = []       # V21: nýopnaðar rúnir sem hafa verið í sæti 0

    @property
    def ids(self):
        return [r.id for r in self.runes]

    def has(self, rune_id):
        return any(r.id == rune_id for r in self.runes)

    # ── Tilboð ────────────────────────────────────
    def offer(self, count, rng, allowed=None):
        """`count` ólíkar rúnir sem leikmaður á ekki: rarity eftir RARITY_WEIGHTS
        (meðal þeirra sem eiga lausa rún), svo jafnt innan rarity.

        V21: `allowed` (opnar rúnir) eða gátt leiksins (gate_of(world)): læstar rúnir
        detta úr lausa listanum. Með gátt fer nýopnuð rún í sæti 0 (sjá _fresh_first)."""
        owned = set(self.ids)
        gate = None
        if allowed is None:
            gate = _gate(self.world)
            if not gate.open_all:
                allowed = gate.allowed("rune", RUNES)
        allowed = None if allowed is None else set(allowed)
        free = {}
        for rune_id, cfg in RUNES.items():
            if rune_id not in owned and (allowed is None or rune_id in allowed):
                free.setdefault(cfg["rarity"], []).append(rune_id)
        out = []
        for _ in range(max(0, int(count))):
            rarities = [r for r in RARITY_WEIGHTS if free.get(r)]
            if not rarities:
                break
            total = sum(RARITY_WEIGHTS[r] for r in rarities)
            roll = rng.random() * total
            chosen = rarities[-1]
            acc = 0.0
            for r in rarities:
                acc += RARITY_WEIGHTS[r]
                if roll < acc:
                    chosen = r
                    break
            pool = free[chosen]
            out.append(pool.pop(rng.randrange(len(pool))))
        if gate is not None and not gate.open_all:
            out = self._fresh_first(out, count, gate, owned, allowed)
        return out

    def _fresh_first(self, out, count, gate, owned, allowed):
        """V21: í tilboði með ≥ 2 sætum fer fyrsta nýopnaða rúnin sem hefur ekki enn
        verið í sæti 0 í runinu (og Sunna á ekki) í sæti 0; fjöldinn helst."""
        if int(count) < FRESH_MIN_SLOTS or not out:
            return out
        for rune_id in gate.fresh("rune"):
            if (rune_id in self.fresh_shown or rune_id in owned or rune_id not in RUNES
                    or (allowed is not None and rune_id not in allowed)):
                continue
            self.fresh_shown.append(rune_id)
            if rune_id in out:
                out.remove(rune_id)
            else:
                out.pop()
            return [rune_id] + out
        return out

    # ── Rúnir runsins ─────────────────────────────
    def take(self, rune_id):
        from . import RUNE_CLASSES
        if rune_id not in RUNES:
            raise ValueError(f"óþekkt rún: {rune_id}")
        if self.has(rune_id):
            raise ValueError(f"rúnin er þegar til: {rune_id}")
        rune = RUNE_CLASSES[RUNES[rune_id]["cls"]](rune_id)
        self.runes.append(rune)
        rune.on_acquire(self.world)
        if self.bus is not None:
            self.bus.emit("rune_taken", rune_id=rune_id)
        return rune

    def clear(self):
        """Lok runs: on_remove á öllum rúnum; listinn helst (ctx.runes eftir exit())."""
        for rune in self.runes:
            rune.on_remove(self.world)

    # ── Tölur ─────────────────────────────────────
    def stat(self, name, base):
        """set (síðasta gildir) → öll add lögð saman → öll mul margfölduð → modify hverrar rúnar."""
        value = base
        adds = 0.0
        mul = 1.0
        has_add = has_mul = False
        for rune in self.runes:
            if not isinstance(rune, StatRune):
                continue
            for stat, op, amount in rune.contributions():
                if stat != name:
                    continue
                if op == "set":
                    value = amount
                elif op == "add":
                    adds += amount
                    has_add = True
                else:
                    mul *= amount
                    has_mul = True
        if has_add:
            value = value + adds
        if has_mul:
            value = value * mul
        for rune in self.runes:
            value = rune.modify(name, value, self.world)
        return value
