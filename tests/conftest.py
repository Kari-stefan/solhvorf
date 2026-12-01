# tests/conftest.py: engin gluggi og ekkert hljóðkort þarf
import os
os.environ["SDL_VIDEODRIVER"] = "dummy"
os.environ["SDL_AUDIODRIVER"] = "dummy"
# ── V08 ──
# Notendamappa prófanna: build/test_home/<pid>, innan verkefnismöppunnar (G2.47). Sett
# við innflutning, áður en nokkuð úr leiknum er flutt inn, og ALLTAF (líka ef breytan er
# sett fyrir), svo próf lesi hvorki save/ verkefnisins (core/paths.legacy_saves() == [])
# né notendamöppuna (%APPDATA%\Solhvorf). pid: samhliða hópar tools/run_tests.py rekast
# ekki á. Undirferli (subprocess) erfa breytuna.
_V08_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
_V08_HOME_BASE = os.path.join(_V08_ROOT, "build", "test_home")
V08_TEST_HOME = os.path.join(_V08_HOME_BASE, str(os.getpid()))
os.environ["SOLHVORF_HOME"] = V08_TEST_HOME
# ── V03 ──
from solhvorf import content
content.ensure_loaded()         # V03: öll próf sjá efnið sem pakkarnir skrá
import pygame, pytest
from solhvorf.core import pgcompat  # noqa: F401  (X27: message_box til á upstream pygame)
import shutil


@pytest.fixture(scope="session", autouse=True)
def _pygame():
    pygame.init()
    pygame.display.set_mode((1, 1))
    yield
    pygame.quit()


@pytest.fixture(scope="session", autouse=True)
def _v08_test_home():
    """V08: fjarlægir í lokin AÐEINS möppuna sem þessi keyrsla notaði
    (build/test_home/<pid>), aldrei build/test_home sjálfa né annað."""
    yield V08_TEST_HOME
    home = os.path.normcase(os.path.abspath(V08_TEST_HOME))
    base = os.path.normcase(os.path.abspath(_V08_HOME_BASE))
    if os.path.dirname(home) == base and os.path.isdir(home):
        shutil.rmtree(home, ignore_errors=True)


# ── V18 ──
@pytest.fixture(scope="module", autouse=True)
def _anim_cache_per_module():
    """── bylgja 7 ── Rammar hreyfimynda (render/anim) eru í cache ferlisins. Hver prófunarskrá
    byrjar með það tómt, eins og þegar hún er keyrð ein: próf sem mæla stærð þess
    (test_p02_anim) eiga ekki að telja ramma sem aðrar skrár skildu eftir."""
    from solhvorf.render import anim
    anim.clear_cache()
    yield


@pytest.fixture(autouse=True)
def _v18_no_message_box(monkeypatch):
    """V18: villugluggi (pygame.display.message_box) má aldrei birtast í prófum."""
    def _box(title, message, *a, **k):
        raise AssertionError(f"message_box í prófi: {message}")
    monkeypatch.setattr(pygame.display, "message_box", _box)
