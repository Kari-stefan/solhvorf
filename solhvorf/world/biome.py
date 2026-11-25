"""Biome: gagnaklasi fyrir hvert biome (kafli 13 og 20)."""

from dataclasses import dataclass

from .. import strings
from ..config import BIOMES, WAVES

BIOME_ORDER = tuple(BIOMES.keys())      # ("hraun", "is", "hellir") = biome 1, 2, 3

_NAMED_KEYS = (
    "boss", "floor", "floor2", "wall", "edge", "accent",
    "ambient", "particle_color", "prelit",
)


@dataclass(frozen=True, eq=False)
class Biome:
    id: str
    index: int
    name: str
    boss: str
    floor: str
    floor2: str
    wall: str
    edge: str
    accent: str
    ambient: tuple
    particle_color: str
    prelit: bool
    pool: dict
    budgets: list
    elite_budget: int
    rules: dict

    @classmethod
    def get(cls, key):
        """Biome eftir id ("is") eða index (2). Sama hlut skilað í hvert sinn."""
        if isinstance(key, Biome):
            return key
        if isinstance(key, int) and not isinstance(key, bool):
            if not 1 <= key <= len(BIOME_ORDER):
                raise KeyError(key)
            key = BIOME_ORDER[key - 1]
        if key not in BIOMES:
            raise KeyError(key)
        biome = _CACHE.get(key)
        if biome is None:
            biome = _build(key)
            _CACHE[key] = biome
        return biome


_CACHE = {}


def _build(key):
    data = BIOMES[key]
    index = BIOME_ORDER.index(key) + 1
    return Biome(
        id=key,
        index=index,
        name=strings.BIOME_NAMES[key],
        boss=data["boss"],
        floor=data["floor"],
        floor2=data["floor2"],
        wall=data["wall"],
        edge=data["edge"],
        accent=data["accent"],
        ambient=tuple(data["ambient"]),
        particle_color=data["particle_color"],
        prelit=bool(data["prelit"]),
        pool=dict(WAVES["pools"][index]),
        budgets=list(WAVES["budgets"][index]),
        elite_budget=WAVES["elite_budget"][index],
        rules={k: v for k, v in data.items() if k not in _NAMED_KEYS},
    )
