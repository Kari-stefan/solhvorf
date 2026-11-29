"""Óvinir (kafli 11 og 20): grunnklasinn Enemy og tegundirnar."""

from .base import Enemy
from .draugur import Draugur
from .gluggagaegir import Gluggagaegir
from .haugbui import Haugbui
from .hurdaskellir import Hurdaskellir
from .kertasnikir import Kertasnikir
from .ketkrokur import Ketkrokur
from .nykur import Nykur
from .skoffin import Skoffin
from .skotta import Skotta
from .skuggabaldur import Skuggabaldur
from .sending import Sending
from .stufur import Stufur
from .thorgeirsboli import Thorgeirsboli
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
    "haugbui": Haugbui,            # áfangi 2, P18
    "gluggagaegir": Gluggagaegir,  # áfangi 2, P18
    "thorgeirsboli": Thorgeirsboli,  # áfangi 2, P22
}

__all__ = ["Enemy", "Draugur", "Tilberi", "Utilegumadur", "Nykur", "Skoffin", "Skotta",
           "Stufur", "Hurdaskellir", "Ketkrokur", "Kertasnikir", "Skuggabaldur",
           "Utburdur", "Sending", "Haugbui", "Gluggagaegir", "Thorgeirsboli",
           "ENEMY_CLASSES"]

# ── X17 (samsetning b5) ── klasar efnispakka sem skráðir voru sem strengir
from ...content import bind_classes as _bind_classes   # noqa: E402
_bind_classes("enemies", ENEMY_CLASSES)
