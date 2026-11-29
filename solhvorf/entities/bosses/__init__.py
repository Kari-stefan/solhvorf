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

# ── X17 (samsetning b5) ── klasar efnispakka sem skráðir voru sem strengir
from ...content import bind_classes as _bind_classes   # noqa: E402
_bind_classes("bosses", BOSS_CLASSES)
