"""Rune og StatRune (kafli 10 og 20).

Rúnir eru hrein rökfræði: þær teikna ekkert og flytja ekkert inn úr `states/`
eða `ui/` (kafli 19). Þær tala við `world` (heimsviðmótið: RunState í leiknum,
gervihlutur í prófum) og við EventBus.
"""

from ..config import PLAYER, RUNES

STAT_OPS = ("set", "add", "mul")


class Rune:
    def __init__(self, rune_id):
        self.id = rune_id
        self.cfg = RUNES[rune_id]
        self.rarity = self.cfg["rarity"]

    def on_acquire(self, world):
        """Kallað einu sinni þegar rúnin fæst."""

    def on_remove(self, world):
        """Kallað í lok runs (RuneManager.clear)."""

    def modify(self, name, value, world):
        """Breytir tölu eftir aðstæðum; sjálfgefið óbreytt."""
        return value

    # ── Hjálparföll ───────────────────────────────
    @staticmethod
    def _bus(world):
        return getattr(world, "bus", None) if world is not None else None

    @staticmethod
    def _player(world):
        return getattr(world, "player", None) if world is not None else None


class StatRune(Rune):
    """Breytir einni tölu: RUNES[id] hefur "stat" og eitt af "set", "add", "mul"."""

    def __init__(self, rune_id):
        super().__init__(rune_id)
        self.stat = self.cfg["stat"]
        ops = [op for op in STAT_OPS if op in self.cfg]
        if len(ops) != 1:
            raise ValueError(f"StatRune {rune_id}: þarf nákvæmlega eitt af {STAT_OPS}")
        self.op = ops[0]
        self.amount = self.cfg[self.op]

    def contributions(self):
        """[(stat, op, amount)] sem rúnin leggur til RuneManager.stat."""
        out = [(self.stat, self.op, self.amount)]
        if "proj_speed" in self.cfg:            # Ýr: skot fljúga hraðar
            out.append(("proj_speed_mult", "add", self.cfg["proj_speed"]))
        return out

    # max_hp er ekki lesið með stat í hverjum ramma: Þurs hækkar það beint.
    def _raise_max_hp(self, player):
        if self.stat != "max_hp" or player is None:
            return 0
        before = player.max_hp
        if self.op == "add":
            new = before + self.amount
        elif self.op == "mul":
            new = before * self.amount
        else:
            new = self.amount
        player.max_hp = int(min(PLAYER["hp_cap"], max(1, new)))
        return player.max_hp - before

    def on_acquire(self, world):
        player = self._player(world)
        if player is None:
            return
        raised = self._raise_max_hp(player)
        healed = player.heal(self.cfg.get("heal", 0))
        if raised and not healed:       # heal sendir hp_changed aðeins ef hp breyttist
            player._emit("hp_changed", hp=player.hp, max_hp=player.max_hp)
