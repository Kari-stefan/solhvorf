"""SÓLHVÖRF: ræsir leikinn.

python main.py [--headless] [--smoke N [--smoke-report]] [--benchmark [--audio]] [--screenshot PATH]
               [--scenes DIR [--scene NAFN ...]] [--scenes-compare A B UT]
               [--audio-dump DIR]
               [--no-addons | --addons A,B]
               [--invariants] [--smoke-seed S] [--smoke-siege] [--smoke-nodraw]   (með --smoke)
               [--fresh]   (V21, með --smoke: hlið á efni á og ný vistun í minni)
               [--skammdegi N]   (V26, með --smoke: Skammdegi N opið og valið)
               [--play [N] ...]   (V17: heiðarlegi botinn; rofarnir í solhvorf/sim/play.py)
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
    parser.add_argument("--scenes", metavar="DIR", default=None, help=CLI["scenes"])
    parser.add_argument("--scene", metavar="NAFN", action="append", default=None,
                        help=CLI["scene"])
    parser.add_argument("--scenes-compare", nargs=3, metavar=("A", "B", "UT"),
                        default=None, help=CLI["scenes_compare"])
    parser.add_argument("--audio-dump", metavar="DIR", default=None,      # ── V07 ──
                        help=CLI["audio_dump"])
    from solhvorf.audio.music_bench import CLI_HELP as AUDIO_HELP      # ── V15 ── án pygame
    parser.add_argument("--audio", action="store_true",                  # ── V15 ──
                        help=CLI.get("audio", AUDIO_HELP))
    group = parser.add_mutually_exclusive_group()
    group.add_argument("--no-addons", action="store_true", help=CLI["no_addons"])
    group.add_argument("--addons", metavar="A,B", default=None, help=CLI["addons"])
    # v3 · V06: invariants, mörg seeds og umsátur (aðeins með --smoke)
    parser.add_argument("--invariants", action="store_true", help=CLI["invariants"])
    parser.add_argument("--smoke-seed", type=int, metavar="S", default=None,
                        help=CLI["smoke_seed"])
    parser.add_argument("--smoke-siege", action="store_true", help=CLI["smoke_siege"])
    parser.add_argument("--smoke-nodraw", action="store_true", help=CLI["smoke_nodraw"])
    parser.add_argument("--fresh", action="store_true",              # ── V21 ──
                        help=CLI.get("fresh"))
    parser.add_argument("--skammdegi", type=int, metavar="N", default=None,  # ── V26 ──
                        help=CLI.get("skammdegi"))
    return parser.parse_args(argv)


def apply_addon_args(args):
    """--no-addons og --addons A,B: valið er sett áður en Game er búið til."""
    from solhvorf import addons      # flytur ekki inn pygame
    if args.no_addons:
        addons.select([])
    elif args.addons is not None:
        addons.select([n.strip() for n in args.addons.split(",") if n.strip()])


def reconfigure_streams():
    """── V18 ── sys.stdout og sys.stderr með errors="replace" þar sem þau eru til:
    íslenskir stafir (t.d. í --smoke-report) fella annars keyrslu með aðra kóðasíðu
    (cp1250, …) þegar úttaki er beint í skrá. None (.exe án console) er látið vera."""
    for name in ("stdout", "stderr"):
        stream = getattr(sys, name, None)
        reconfigure = getattr(stream, "reconfigure", None)
        if not callable(reconfigure):
            continue
        try:
            reconfigure(errors="replace")
        except (AttributeError, OSError, ValueError, TypeError):
            pass


def startup_crash(exc):
    """── V18 ── villa við að búa til Game í glugga: villuskýrsla og gluggi
    (crash.handle_crash(None, exc)) og 1. Takist ekki að flytja inn crash: traceback."""
    try:
        from solhvorf.core import crash
    except Exception:
        if sys.stderr is not None:
            traceback.print_exception(exc)
        return 1
    return crash.handle_crash(None, exc)


def main(argv=None):
    # v3 · V09: skörp mynd á skjá með 125–150 % skölun; SDL les vísinn við display.init,
    # svo hann er settur áður en pygame er flutt inn (Game.__init__ gerir það líka).
    os.environ.setdefault("SDL_WINDOWS_DPI_AWARENESS", "permonitorv2")
    reconfigure_streams()               # ── V18 ── á eftir DPI-vísinum (test_v09_window)
    argv = sys.argv[1:] if argv is None else list(argv)
    if "--play" in argv:    # ── V17 ── heiðarlegi botinn: allir --play-rofar í solhvorf/sim/play.py
        import solhvorf.sim.play; return solhvorf.sim.play.main(argv)  # noqa: E702
    # ── V07 ── --audio-dump DIR: á undan argparse (hvorki gluggi né pygame)
    if any(a == "--audio-dump" or a.startswith("--audio-dump=") for a in argv):
        from solhvorf.audio.dump import main as audio_dump_main
        return audio_dump_main(argv)
    args = parse_args(argv)
    apply_addon_args(args)
    if args.scenes is not None or args.scenes_compare is not None:
        return run_scenes(args)
    headless = args.headless or args.smoke is not None
    if headless:
        # Verður að gerast áður en pygame eða solhvorf er flutt inn.
        os.environ["SDL_VIDEODRIVER"] = "dummy"
        os.environ["SDL_AUDIODRIVER"] = "dummy"

    import pygame
    try:
        from solhvorf.game import Game
        if args.benchmark and args.smoke is None:
            if args.audio:          # ── V15 ── --benchmark --audio: tónlist virk (G1.6)
                from solhvorf.audio.music_bench import run_audio_benchmark
                return run_audio_benchmark(Game, headless, args.screenshot)
            return run_benchmark(Game, headless, args.screenshot)
        # --smoke og --headless: hljóðið keyrt á dummy-reklinum (audio=True).
        try:
            game = Game(headless=headless, audio=True if headless else None,
                        gating=True if (args.fresh and args.smoke is not None) else None)
        except Exception as exc:
            if headless:                # --smoke og --headless: traceback og 1 eins og áður
                raise
            return startup_crash(exc)   # ── V18 ── gluggi: skýrsla og villugluggi
        # ── V26 ── --skammdegi N (aðeins með --smoke): open = selected = N í minni
        if args.skammdegi is not None and args.smoke is not None:
            from solhvorf.world import skammdegi
            skammdegi.force(game.save_data, args.skammdegi)
        code = game.run(smoke_steps=args.smoke, screenshot=args.screenshot,
                        invariants=args.invariants, siege=args.smoke_siege,
                        seed=args.smoke_seed, draw=not args.smoke_nodraw)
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


def run_scenes(args):
    """--scenes DIR [--scene NAFN ...] og --scenes-compare A B UT (alltaf headless,
    ekkert hljóð, vistun í minni). Skilakóði 0, eða 1 við villu."""
    import time
    os.environ["SDL_VIDEODRIVER"] = "dummy"
    os.environ["SDL_AUDIODRIVER"] = "dummy"
    import pygame
    from solhvorf import scenes
    from solhvorf.strings import SCENES_CLI as S
    try:
        if args.scenes_compare is not None:
            a, b, out = args.scenes_compare
            n = scenes.compare(a, b, out)
            total = len(set(scenes._scene_files(a)) & set(scenes._scene_files(b)))
            print(S["changed"].format(n=n, total=total))
            if args.scenes is None:
                return 0
        t0 = time.perf_counter()
        count = []

        def log(name, s):
            count.append(name)
            print(S["line"].format(name=name, s=s), flush=True)

        code = scenes.render_all(args.scenes, args.scene, log=log)
        print(S["total"].format(n=len(count), s=time.perf_counter() - t0))
        return code
    except Exception:
        traceback.print_exc()
        return 1
    finally:
        pygame.quit()


if __name__ == "__main__":
    sys.exit(main())
