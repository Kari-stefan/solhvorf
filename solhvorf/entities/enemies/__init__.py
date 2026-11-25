"""Óvinir (kafli 11 og 20): grunnklasinn Enemy og tegundirnar."""

from .base import Enemy
from .draugur import Draugur
from .skuggabaldur import Skuggabaldur
from .tilberi import Tilberi
from .utilegumadur import Utilegumadur

ENEMY_CLASSES = {
    "draugur": Draugur,
    "tilberi": Tilberi,
    "utilegumadur": Utilegumadur,
    "skuggabaldur": Skuggabaldur,
}

__all__ = ["Enemy", "Draugur", "Tilberi", "Utilegumadur", "Skuggabaldur", "ENEMY_CLASSES"]
