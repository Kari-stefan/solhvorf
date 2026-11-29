"""SÓLHVÖRF: ræsir leikinn. v3 · V31: allt er í `solhvorf/__main__.py`
(`python -m solhvorf`); þessi skrá er þunn skel og hegðar sér nákvæmlega eins.

python main.py [--headless] [--smoke N [--smoke-report]] [--benchmark [--audio]] [--screenshot PATH]
               [--scenes DIR [--scene NAFN ...]] [--scenes-compare A B UT]
               [--audio-dump DIR]
               [--no-addons | --addons A,B]
               [--invariants] [--smoke-seed S] [--smoke-siege] [--smoke-nodraw]   (með --smoke)
               [--fresh]   (V21, með --smoke: hlið á efni á og ný vistun í minni)
               [--skammdegi N]   (V26, með --smoke: Skammdegi N opið og valið)
               [--play [N] ...]   (V17: heiðarlegi botinn; rofarnir í solhvorf/sim/play.py)
               [--selfcheck]   (V31: athugar uppsetninguna; headless, skrifar ekkert)
               [--report PATH]   (V31: úttakið, og traceback, líka skrifað í PATH, UTF-8)
"""

import os
import sys

from solhvorf import __main__ as _cli
from solhvorf.__main__ import (apply_addon_args, parse_args, reconfigure_streams,  # noqa: F401
                               run_benchmark, run_scenes, run_selfcheck, startup_crash)


def main(argv=None):
    # v3 · V09: DPI-vísirinn fyrst (test_v09_window les þetta fall); svo solhvorf.__main__.
    os.environ.setdefault("SDL_WINDOWS_DPI_AWARENESS", "permonitorv2")
    return _cli.main(argv)


if __name__ == "__main__":
    sys.exit(main())
