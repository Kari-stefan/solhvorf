"""Bossar (kafli 12 og 20): grunnklasinn Boss og Bossarnir."""

from .base import Boss
from .gryla import Gryla
from .jolakottur import Jolakottur
from .natttroll import Natttroll

BOSS_CLASSES = {
    "natttroll": Natttroll,
    "jolakottur": Jolakottur,
    "gryla": Gryla,
}

__all__ = ["Boss", "Natttroll", "Jolakottur", "Gryla", "BOSS_CLASSES"]
