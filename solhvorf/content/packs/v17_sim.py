"""Efnispakki V17 · Heiðarlegur bot (PLAN-V3.md, V17): textar rofans `--play`.

Hjálpartextar `--play`-rofanna og skýrslulínur `--play-report` fara í `strings.CLI` (nýir
lyklar með forskeytinu `play`). `solhvorf/sim/play.py` les þá; leikurinn sjálfur flytur
`solhvorf/sim/` aldrei inn.
"""

CLI_TEXTS = {
    "play": "heiðarlegi botinn spilar N run (hvert í eigin ferli, án glugga) og prentar eina "
            "JSON-línu á run",
    "play_runs_per_weapon": "K run á hvert (vopn, færnistig); N = K × vopn × færnistig",
    "play_skill": "færnistig botsins (byrjandi, medal, godur eða all)",
    "play_weapon": "vopn (auðkenni úr WEAPONS eða all)",
    "play_seed_base": "seed fyrsta runs; run k fær seed_base + k // (vopn × færnistig)",
    "play_biome": "upphafshæð (1–3)",
    "play_garments": "flíkur Ömmu í vistuninni í minni: none eða all (hver á hámarki)",
    "play_veteran": "vistunin fær eitt lokið run áður en keyrslan hefst",
    "play_jobs": "fjöldi ferla samtímis (sjálfgefið 2)",                # ── V27 ──
    "play_fresh": "hlið á efni eru á og vistunin er ný (í minni), eins og nýr leikmaður sér "
                  "leikinn (sama og --smoke --fresh)",                    # ── V27 ──
    "play_min_wins": "skilakóði 1 ef eitthvert vopn fær færri sigra",
    "play_report": "prentar eina línu á (vopn, færnistig) og yfirlit í lokin",
    "play_out": "skrifar JSON-línurnar líka í þessa skrá",
    "play_no_audio": "ekkert hljóð (sjálfgefið: hljóð á dummy-rekli eins og --smoke)",
    "play_max_minutes": "hámark leiktíma á run í mínútum (sjálfgefið 40); svo timeout",
    "play_line": "{weapon} · {skill}: {n} run · {wins} sigrar · {deaths} dauði · {stuck} föst · "
                 "Bossar felldir {fell} · 3. fasi {phase3} · {time:.0f} s leiktími · "
                 "{wall:.1f} s á run",
    "play_sounds": "hljóð: snuff {snuff} · petrify {petrify} · boss_phase {boss_phase} · "
                   "crit {crit}",
    "play_deaths": "dauðaorsakir (vera@hæð): {causes}",
    "play_problems": "vandamál: {n} run féllu · {stuck} föst · {errors} villur · "
                     "{invariants} brot · {watchdog} varðhundur · {returned} flutt til baka · "
                     "{debug} debug-köll · {unknown} óþekkt yfirlög",
    "play_bad": "  féll: seed {seed} {weapon} {skill}: {result} ({reason}) brot {ids} "
                "varðhundur {watchdog}",
}


def register(reg):
    reg.strings("CLI", CLI_TEXTS)
