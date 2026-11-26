"""Meta og vistun (kafli 20): SaveManager, MetaProgression, AchievementManager og
StatsTracker.

Hrein rökfræði: flytur ekki inn pygame.display, states/, ui/, render/ né entities/
(kafli 19, „Reglur um tengsl milli eininga“).
"""

from .achievements import AchievementManager
from .progression import GarmentStats, MetaProgression
from .save import SaveManager, clamp, deep_merge, default_save, migrate_0_to_1
from .stats import StatsTracker

__all__ = ["SaveManager", "MetaProgression", "GarmentStats", "AchievementManager",
           "StatsTracker", "default_save",
           "deep_merge", "migrate_0_to_1", "clamp"]
