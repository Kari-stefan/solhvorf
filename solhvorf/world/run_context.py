"""RunContext: staða eins runs (kafli 20)."""

from ..runes.manager import RuneManager
from .biome import BIOME_ORDER, Biome

SEALS_REQUIRED = 4      # kafli 13, „Innsigli“: fjögur innsigli opna hliðið að Boss-sal


class RunContext:
    def __init__(self, seed, weapon="atgeir", rune_manager=None):
        self.seed = int(seed)
        self.weapon = weapon
        self.biome_index = 1
        self.silver = 0
        self.seals = 0
        self.time_s = 0.0
        self.kills = 0
        self.damage_dealt = 0
        self.rooms_cleared = 0
        self.rune_manager = rune_manager if rune_manager is not None else RuneManager()
        self.fights_started = 0     # bardagaherbergi sem hafa byrjað á þessari hæð
        self.boss_fight = False     # Boss-bardagi hæðarinnar stendur yfir (M6)
        self.bosses_defeated = []   # boss_id sigraðra Bossa í þeirri röð sem þeir féllu

    @property
    def runes(self):
        """id rúna runsins í þeirri röð sem þær fengust (Game over og run-saga)."""
        return self.rune_manager.ids

    @property
    def biome(self):
        return Biome.get(self.biome_index)

    def next_biome(self):
        if self.biome_index >= len(BIOME_ORDER):
            return False
        self.biome_index += 1
        self.seals = 0
        self.fights_started = 0
        self.boss_fight = False
        return True
