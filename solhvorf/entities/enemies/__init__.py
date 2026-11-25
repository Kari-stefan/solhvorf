"""Óvinir (kafli 11 og 20): grunnklasinn Enemy og tegundirnar."""

from .base import Enemy
from .draugur import Draugur
from .hurdaskellir import Hurdaskellir
from .kertasnikir import Kertasnikir
from .ketkrokur import Ketkrokur
from .nykur import Nykur
from .skoffin import Skoffin
from .skotta import Skotta
from .skuggabaldur import Skuggabaldur
from .stufur import Stufur
from .tilberi import Tilberi
from .utilegumadur import Utilegumadur

ENEMY_CLASSES = {
    "draugur": Draugur,
    "tilberi": Tilberi,
    "utilegumadur": Utilegumadur,
    "nykur": Nykur,
    "skoffin": Skoffin,
    "skotta": Skotta,
    "stufur": Stufur,
    "hurdaskellir": Hurdaskellir,
    "ketkrokur": Ketkrokur,
    "skuggabaldur": Skuggabaldur,
    "kertasnikir": Kertasnikir,
}

__all__ = ["Enemy", "Draugur", "Tilberi", "Utilegumadur", "Nykur", "Skoffin", "Skotta",
           "Stufur", "Hurdaskellir", "Ketkrokur", "Kertasnikir", "Skuggabaldur",
           "ENEMY_CLASSES"]
