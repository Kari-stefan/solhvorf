"""SÓLHVÖRF: ræsir leikinn.

python main.py [--headless] [--smoke N [--smoke-report]] [--benchmark] [--screenshot PATH]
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
    parser.add_argument("--benchmark", action="store_true", help=CLI["benchmark"])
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
        if args.benchmark and args.smoke is None:
            return run_benchmark(Game, headless, args.screenshot)
        # --smoke og --headless: hljóðið keyrt á dummy-reklinum (audio=True).
        game = Game(headless=headless, audio=True if headless else None)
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


def run_benchmark(game_cls, headless, screenshot=None):
    """--benchmark: álagsprófið (kafli 27); vistun aðeins í minni, hljóð óvirkt.
    Prentar fimm línur og skilar 0 eða 1 eftir meðalrammatímanum."""
    from solhvorf.game import benchmark_exit_code, benchmark_lines
    game = game_cls(headless=headless, save_path=None, audio=False)
    result = game.run_benchmark()
    for line in benchmark_lines(result):
        print(line)
    if screenshot is not None:
        game.save_screenshot(screenshot)
    game.close()
    return benchmark_exit_code(result)


if __name__ == "__main__":
    sys.exit(main())
