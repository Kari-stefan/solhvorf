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
from .sending import Sending
from .stufur import Stufur
from .tilberi import Tilberi
from .utburdur import Utburdur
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
    "utburdur": Utburdur,          # áfangi 2, P17
    "sending": Sending,            # áfangi 2, P17
}

__all__ = ["Enemy", "Draugur", "Tilberi", "Utilegumadur", "Nykur", "Skoffin", "Skotta",
           "Stufur", "Hurdaskellir", "Ketkrokur", "Kertasnikir", "Skuggabaldur",
           "Utburdur", "Sending", "ENEMY_CLASSES"]
