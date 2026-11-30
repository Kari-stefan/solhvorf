"""SÓLHVÖRF: top-down action roguelike."""
import os

# X27: upstream pygame prentar „Hello from the pygame community“ við innflutning nema
# þessi breyta sé sett; setdefault, svo notandinn getur samt valið annað.
os.environ.setdefault("PYGAME_HIDE_SUPPORT_PROMPT", "1")

from ._version import __version__  # noqa: E402,F401  (v3 · V31: flytur hvorki inn pygame né efni)
