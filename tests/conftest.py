# tests/conftest.py: engin gluggi og ekkert hljóðkort þarf
import os
os.environ["SDL_VIDEODRIVER"] = "dummy"
os.environ["SDL_AUDIODRIVER"] = "dummy"
# ── V03 ──
from solhvorf import content
content.ensure_loaded()         # V03: öll próf sjá efnið sem pakkarnir skrá
import pygame, pytest

@pytest.fixture(scope="session", autouse=True)
def _pygame():
    pygame.init()
    pygame.display.set_mode((1, 1))
    yield
    pygame.quit()
