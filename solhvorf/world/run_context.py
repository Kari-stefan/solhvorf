"""RunContext: staða eins runs (kafli 20)."""

from .biome import BIOME_ORDER, Biome

SEALS_REQUIRED = 4      # kafli 13, „Innsigli“: fjögur innsigli opna hliðið að Boss-sal


class RunContext:
    def __init__(self, seed, weapon="atgeir"):
        self.seed = int(seed)
        self.weapon = weapon
        self.biome_index = 1
        self.silver = 0
        self.seals = 0
        self.time_s = 0.0
        self.kills = 0
        self.damage_dealt = 0
        self.rooms_cleared = 0
        self.runes = []
        self.fights_started = 0     # bardagaherbergi sem hafa byrjað á þessari hæð

    @property
    def biome(self):
        return Biome.get(self.biome_index)

    def next_biome(self):
        if self.biome_index >= len(BIOME_ORDER):
            return False
        self.biome_index += 1
        self.seals = 0
        self.fights_started = 0
        return True
