"""RuneManager (kafli 10 og 20): tilboð eftir rarity, rúnir runsins og breyttar tölur."""

from ..config import RARITY_WEIGHTS, RUNES
from .base import StatRune


class RuneManager:
    def __init__(self, world=None, bus=None):
        self.world = world
        self.bus = bus
        self.runes = []             # Rune-hlutir í þeirri röð sem þeir fengust

    @property
    def ids(self):
        return [r.id for r in self.runes]

    def has(self, rune_id):
        return any(r.id == rune_id for r in self.runes)

    # ── Tilboð ────────────────────────────────────
    def offer(self, count, rng):
        """`count` ólíkar rúnir sem leikmaður á ekki: rarity eftir RARITY_WEIGHTS
        (meðal þeirra sem eiga lausa rún), svo jafnt innan rarity."""
        owned = set(self.ids)
        free = {}
        for rune_id, cfg in RUNES.items():
            if rune_id not in owned:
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
