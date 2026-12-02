"""SÓLHVÖRF: ræsir leikinn (v3 · V31: `python -m solhvorf`; `main.py` er þunn skel).

python -m solhvorf [--headless] [--smoke N [--smoke-report]] [--benchmark [--audio]] [--screenshot PATH]
               [--scenes DIR [--scene NAFN ...]] [--scenes-compare A B UT]
               [--audio-dump DIR]
               [--no-addons | --addons A,B]
               [--invariants] [--smoke-seed S] [--smoke-siege] [--smoke-nodraw]   (með --smoke)
               [--smoke-weapon-offset K]   (V28, með --smoke: vopnahringurinn hliðrast um K)
               [--fresh]   (V21, með --smoke: hlið á efni á og ný vistun í minni)
               [--skammdegi N]   (V26, með --smoke: Skammdegi N opið og valið)
               [--play [N] ...]   (V17: heiðarlegi botinn; rofarnir í solhvorf/sim/play.py)
               [--selfcheck]   (V31: athugar uppsetninguna; headless, skrifar ekkert)
               [--report PATH]   (V31: úttakið, og traceback, líka skrifað í PATH, UTF-8)
               [--replay SKRÁ [--headless] [--until SKREF] [--screenshot PATH]]   (V44)
"""

import argparse
import os
import platform
import sys
import traceback


def parse_args(argv=None):
    from solhvorf.strings import CLI    # strings.py flytur ekki inn pygame
    parser = argparse.ArgumentParser(prog="solhvorf")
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
    parser.add_argument("--smoke-weapon-offset", type=int, metavar="K", default=0,  # ── V28 ──
                        help=CLI.get("smoke_weapon_offset"))
    parser.add_argument("--smoke-nodraw", action="store_true", help=CLI["smoke_nodraw"])
    parser.add_argument("--fresh", action="store_true",              # ── V21 ──
                        help=CLI.get("fresh"))
    parser.add_argument("--skammdegi", type=int, metavar="N", default=None,  # ── V26 ──
                        help=CLI.get("skammdegi"))
    from solhvorf.content.packs.v31_pakkun import CLI_TEXTS as V31     # ── V31 ── án pygame
    parser.add_argument("--selfcheck", action="store_true",              # ── V31 ──
                        help=CLI.get("selfcheck", V31["selfcheck"]))
    parser.add_argument("--report", metavar="PATH", default=None,       # ── V31 ──
                        help=CLI.get("report", V31["report"]))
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
    if "--practice" in argv or any(a.startswith("--practice=") for a in argv):  # ── V49 ── æfing
        import solhvorf.practice; return solhvorf.practice.main(argv)  # noqa: E702
    if "--replay" in argv:  # ── V44 ── endurspilun: rofarnir í solhvorf/core/replay.py
        import solhvorf.core.replay; return solhvorf.core.replay.main(argv)  # noqa: E702
    # ── V07 ── --audio-dump DIR: á undan argparse (hvorki gluggi né pygame)
    if any(a == "--audio-dump" or a.startswith("--audio-dump=") for a in argv):
        from solhvorf.audio.dump import main as audio_dump_main
        return audio_dump_main(argv)
    args = parse_args(argv)
    if args.report is not None:         # ── V31 ── sama úttak líka í PATH
        return _with_report(args.report, lambda: _dispatch(args))
    return _dispatch(args)


def _dispatch(args):
    """Allt á eftir argparse (óbreytt úr main.py fyrir V31, auk --selfcheck)."""
    apply_addon_args(args)
    if args.selfcheck:                  # ── V31 ──
        return run_selfcheck()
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
        game.smoke_weapon_offset = args.smoke_weapon_offset if args.smoke is not None else 0  # ── V28 ──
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


# ── V31 ── --report PATH og --selfcheck ──────────
class _Tee:
    """Skrifar bæði í upprunalega strauminn (ef hann er til; None í .exe án console)
    og í skýrsluna."""

    def __init__(self, stream, report):
        self._stream = stream
        self._report = report

    def write(self, text):
        self._report.write(text)
        if self._stream is not None:
            return self._stream.write(text)
        return len(text)

    def flush(self):
        self._report.flush()
        if self._stream is not None:
            self._stream.flush()

    def __getattr__(self, name):
        return getattr(self._stream, name)


def _with_report(path, fn):
    """--report PATH: allt sem prentast á stdout og stderr meðan fn keyrir (línur
    --smoke-report, --selfcheck og --benchmark, og traceback) fer líka í PATH, UTF-8."""
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="\n") as report:
        old_out, old_err = sys.stdout, sys.stderr
        sys.stdout, sys.stderr = _Tee(old_out, report), _Tee(old_err, report)
        try:
            return fn()
        except Exception:
            traceback.print_exc()
            raise
        finally:
            sys.stdout, sys.stderr = old_out, old_err


def _import_packs():
    """Flytur inn hverja einingu í solhvorf/content/packs/ (pkgutil, eins og
    content.load_all); villa í einni kastar. Skilar nöfnunum."""
    import importlib
    import pkgutil
    from solhvorf import content
    package = importlib.import_module(content.PACKS_PACKAGE)
    names = sorted(i.name for i in pkgutil.iter_modules(package.__path__)
                   if not i.name.startswith("_"))
    for name in names:
        importlib.import_module(f"{content.PACKS_PACKAGE}.{name}")
    return names


def _font_renders():
    import pygame
    pygame.font.init()
    image = pygame.font.Font(None, 16).render("ÞÆÐÖ", False, (255, 255, 255))
    return image.get_width() > 0 and image.get_height() > 0


def selfcheck_lines():
    """(línur, mistök) --selfcheck: útgáfa, keyrsla, python, pygame, vistun, viðbætur,
    senur, efnispakkar, hljóð-id og letur. Headless; skrifar ekkert á disk. `mistök` eru
    heiti línanna sem féllu (textinn á undan „:“)."""
    os.environ["SDL_VIDEODRIVER"] = "dummy"
    os.environ["SDL_AUDIODRIVER"] = "dummy"
    import solhvorf
    from solhvorf import config, content
    from solhvorf.content.packs.v31_pakkun import CLI_TEXTS
    from solhvorf.strings import CLI
    failed = []

    def t(key):
        return CLI.get(key, CLI_TEXTS[key])

    def fail(key):
        what = t(key).split(":", 1)[0]
        if what not in failed:
            failed.append(what)

    def attempt(key, fn, default):
        try:
            return fn()
        except Exception:
            traceback.print_exc()
            fail(key)
            return default

    attempt("sc_packs", _import_packs, [])
    attempt("sc_packs", content.ensure_loaded, [])
    lines = [t("sc_version").format(v=solhvorf.__version__)]
    if solhvorf.__version__ != config.VERSION:
        fail("sc_version")
    frozen = getattr(sys, "frozen", False)
    lines.append(t("sc_mode").format(mode=t("sc_frozen") if frozen else t("sc_source")))
    lines.append(t("sc_python").format(v=platform.python_version()))
    import pygame
    from solhvorf.core import pgcompat      # X27: "pygame" eða "pygame-ce"
    sdl = ".".join(str(n) for n in pygame.get_sdl_version())
    lines.append(t("sc_pygame").format(dist=pgcompat.DIST_NAME, v=pygame.version.ver,
                                       sdl=sdl))
    from solhvorf.core import paths
    lines.append(t("sc_save").format(path=paths.save_file()))

    from solhvorf import addons
    found = attempt("sc_addons", addons.discover, [])
    lines.append(t("sc_addons").format(n=len(found)))
    if not found:
        fail("sc_addons")

    def discover_scenes():
        from solhvorf import scenes
        return scenes.discover()

    found = attempt("sc_scenes", discover_scenes, {})
    lines.append(t("sc_scenes").format(n=len(found)))
    if not found:
        fail("sc_scenes")
    names = list(content.REGISTRY.packs)
    lines.append(t("sc_packs").format(n=len(names), names=", ".join(names)))
    if not names:
        fail("sc_packs")

    def sound_ids():
        from solhvorf.audio import sounds
        return list(sounds.ALL_IDS)

    ids = attempt("sc_sounds", sound_ids, [])
    lines.append(t("sc_sounds").format(n=len(ids)))
    if not ids:
        fail("sc_sounds")
    font_ok = bool(attempt("sc_font", _font_renders, False))
    lines.append(t("sc_font").format(state=t("sc_font_ok") if font_ok else t("sc_font_bad")))
    if not font_ok:
        fail("sc_font")
    return lines, failed


def run_selfcheck():
    """--selfcheck: prentar línurnar og „Sjálfsprófun: í lagi“ (0) eða
    „Sjálfsprófun: FELLUR (…)“ (1)."""
    from solhvorf.content.packs.v31_pakkun import CLI_TEXTS
    from solhvorf.strings import CLI
    try:
        lines, failed = selfcheck_lines()
    except Exception:
        traceback.print_exc()
        lines, failed = [], ["?"]
    for line in lines:
        print(line)
    if failed:
        print(CLI.get("sc_fail", CLI_TEXTS["sc_fail"]).format(what=", ".join(failed)))
        return 1
    print(CLI.get("sc_ok", CLI_TEXTS["sc_ok"]))
    return 0


if __name__ == "__main__":
    sys.exit(main())
