"""Bossar (kafli 12 og 20): grunnklasinn Boss og Bossarnir."""

from .base import Boss
from .natttroll import Natttroll

BOSS_CLASSES = {
    "natttroll": Natttroll,
}

__all__ = ["Boss", "Natttroll", "BOSS_CLASSES"]
