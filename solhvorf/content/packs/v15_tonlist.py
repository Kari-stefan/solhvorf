"""Efnispakki V15 · Tónlist I (PLAN-V3.md, V15): strengir `--benchmark --audio`.

- `BENCHMARK["p99"]`: sjötta lína álagsprófsins með hljóði (99. hundraðshlutamark).
- `CLI["audio"]`: hjálpartexti rofans `--audio` (aðeins með `--benchmark`).

Lögin sjálf, hljóðfærin og spilarinn eru í `solhvorf/audio/music*.py`; þau skrá ekkert
í `sounds.ALL_IDS` (lögin eru ekki hljóðbrellur og fara ekki í `build_all()`).
"""

BENCHMARK_TEXT = {
    "p99": "99. hundraðshlutamark: {ms:.2f} ms",
}
CLI_TEXT = {
    "audio": "--benchmark með hljóði: tónlist virk og lög smíðuð í keyrslunni",
}


def register(reg):
    reg.strings("BENCHMARK", dict(BENCHMARK_TEXT))
    reg.strings("CLI", dict(CLI_TEXT))
