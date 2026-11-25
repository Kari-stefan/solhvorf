"""Seed-blöndun hæða (kafli 13, „Seed“).

Aldrei er notað alþjóðlegt `random` né `hash()`; hver kerfishluti fær
sitt eigið `random.Random(seed)`.
"""

from ..config import SEED_MIX


def mix_seed(run_seed, biome):
    """floor_seed = (run_seed × SEED_MIX[0] + biome × SEED_MIX[1]) mod SEED_MIX[2]."""
    mul_run, mul_biome, modulo = SEED_MIX
    return (int(run_seed) * mul_run + int(biome) * mul_biome) % modulo
