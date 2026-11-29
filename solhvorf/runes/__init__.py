"""Rúnir (kafli 10 og 20): Rune, StatRune, átta sérrúnir og RuneManager."""

from .base import Rune, StatRune
from .manager import RuneManager
from .special import (CritRune, FrostRune, HailRune, HarvestRune, NeedRune, ReviveRune,
                      TerrorRune, WayfinderRune)

RUNE_CLASSES = {
    "StatRune": StatRune,
    "CritRune": CritRune,
    "HailRune": HailRune,
    "NeedRune": NeedRune,
    "FrostRune": FrostRune,
    "HarvestRune": HarvestRune,
    "ReviveRune": ReviveRune,
    "TerrorRune": TerrorRune,
    "WayfinderRune": WayfinderRune,
}

__all__ = ["Rune", "StatRune", "CritRune", "HailRune", "NeedRune", "FrostRune",
           "HarvestRune", "ReviveRune", "TerrorRune", "WayfinderRune", "RuneManager",
           "RUNE_CLASSES"]

# ── X17 (samsetning b5) ── klasar efnispakka sem skráðir voru sem strengir
from ..content import bind_classes as _bind_classes   # noqa: E402
_bind_classes("runes", RUNE_CLASSES)
