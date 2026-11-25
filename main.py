"""SÓLHVÖRF: ræsir leikinn.

python main.py [--headless] [--smoke N [--smoke-report]] [--screenshot PATH]
"""

import argparse
import os
import sys
import traceback


def parse_args(argv=None):
    from solhvorf.strings import CLI    # strings.py flytur ekki inn pygame
    parser = argparse.ArgumentParser(prog="main.py")
    parser.add_argument("--headless", action="store_true", help=CLI["headless"])
    parser.add_argument("--smoke", type=int, metavar="N", default=None, help=CLI["smoke"])
    parser.add_argument("--screenshot", metavar="PATH", default=None, help=CLI["screenshot"])
    parser.add_argument("--smoke-report", action="store_true", help=CLI["smoke_report"])
    return parser.parse_args(argv)


def main(argv=None):
    args = parse_args(argv)
    headless = args.headless or args.smoke is not None
    if headless:
        # Verður að gerast áður en pygame eða solhvorf er flutt inn.
        os.environ["SDL_VIDEODRIVER"] = "dummy"
        os.environ["SDL_AUDIODRIVER"] = "dummy"

    import pygame
    try:
        from solhvorf.game import Game
        game = Game(headless=headless)
        code = game.run(smoke_steps=args.smoke, screenshot=args.screenshot)
        if args.smoke_report and args.smoke is not None:
            for line in game.smoke_report_lines():
                print(line)
        return code
    except Exception:
        traceback.print_exc()
        return 1
    finally:
        pygame.quit()


if __name__ == "__main__":
    sys.exit(main())
