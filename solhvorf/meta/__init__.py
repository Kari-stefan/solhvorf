"""Meta og vistun (kafli 20): SaveManager og MetaProgression.

Hrein rökfræði: flytur ekki inn pygame.display, states/, ui/, render/ né entities/
(kafli 19, „Reglur um tengsl milli eininga“).
"""

from .progression import GarmentStats, MetaProgression
from .save import SaveManager, clamp, deep_merge, default_save, migrate_0_to_1

__all__ = ["SaveManager", "MetaProgression", "GarmentStats", "default_save",
           "deep_merge", "migrate_0_to_1", "clamp"]
