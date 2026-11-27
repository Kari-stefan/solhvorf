"""`--benchmark --headless --audio` (v3 · V15, G1.6): álagsprófið með hljóði.

Mixerinn á dummy-rekli, `MusicPlayer` virkur og lögin smíðuð í keyrslunni (smíðin tekur
mest 2 ms á ramma, 6 ms meðan beðið er eftir lagi og ekkert hljómar, og er inni í
rammatímanum). Prentar fimm línur álagsprófsins (`game.benchmark_lines`) og sjöttu
línuna `BENCHMARK["p99"]`; skilar 1 ef meðalrammi > BENCH_LIMIT_MS (16,6 ms) eða 99.
hundraðshluti > BENCH_P99_LIMIT_MS (25,0 ms).

`main.py` (kóðabútur V15) kallar á `run_audio_benchmark(Game, headless, screenshot)`
þegar `--audio` fylgir `--benchmark`. Eining án pygame við innflutning (hjálpartextinn
er lesinn áður en pygame er flutt inn).
"""

import math

PERCENTILE = 0.99
# Sama texti og efnispakkinn v15_tonlist skráir (strings.BENCHMARK["p99"], CLI["audio"]);
# notaður ef efnisskráin hefur ekki verið hlaðin (main.py les rofana fyrst).
P99_TEXT = "99. hundraðshlutamark: {ms:.2f} ms"
CLI_HELP = "--benchmark með hljóði: tónlist virk og lög smíðuð í keyrslunni"
P99_LIMIT_FALLBACK_MS = 25.0


def percentile(times, q=PERCENTILE):
    """Nearest rank (eins og 95. hundraðshlutinn í game.benchmark_result); 0 án ramma."""
    n = len(times)
    if not n:
        return 0.0
    ordered = sorted(times)
    return ordered[max(0, math.ceil(q * n) - 1)]


def p99_limit():
    from .. import game
    return getattr(game, "BENCH_P99_LIMIT_MS", P99_LIMIT_FALLBACK_MS)


def audio_exit_code(result, p99_ms):
    """0 ef meðalrammi ≤ 16,6 ms og 99. hundraðshluti ≤ BENCH_P99_LIMIT_MS, annars 1."""
    from ..game import benchmark_exit_code
    if benchmark_exit_code(result):
        return 1
    return 1 if p99_ms > p99_limit() else 0


def audio_lines(result, p99_ms):
    """Línurnar fimm og sú sjötta (99. hundraðshlutamark)."""
    from .. import strings
    from ..game import benchmark_lines
    fmt = strings.BENCHMARK.get("p99", P99_TEXT)
    return benchmark_lines(result) + [fmt.format(ms=p99_ms)]


def run_audio_benchmark(game_cls, headless, screenshot=None):
    """Game með hljóði (vistun í minni), run_benchmark með frame_times; prentar sex línur
    og skilar skilakóðanum."""
    game = game_cls(headless=headless, save_path=None, audio=True)
    times = []
    result = game.run_benchmark(frame_times=times)
    p99 = percentile(times)
    for line in audio_lines(result, p99):
        print(line)
    if screenshot is not None:
        game.save_screenshot(screenshot)
    game.close()
    return audio_exit_code(result, p99)


def build_report(game):
    """Mælingar smíðarinnar eftir keyrslu (fyrir skýrslur; ekki prentað af main)."""
    player = getattr(game.audio, "player", None)
    return player.stats() if player is not None else None
