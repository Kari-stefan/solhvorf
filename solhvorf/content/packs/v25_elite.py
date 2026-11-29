"""V25 · Elite-afbrigði með reglu (3 → 9) (PLAN-V3.md, V25): efni pakkans.

- `config.ELITE_VARIANTS[variant_id]`: grunnvera (`base`), hæð (`floor`), `hp_mult`
  (2,2 eins og ELITE["hp_mult"], sem er óbreytt; Giljagaur 4), `default` (Móri,
  Vatnanykur, Leppalúði) og tölur reglunnar. Röðin er röð hæðarinnar: sjálfgildið fyrst.
  Klasarnir eru í `entities/enemies/v25_elites.py` (ELITE_CLASSES), `tilberamodir.py` og
  `gattathefur.py`.
- `strings.ELITE_VARIANTS[variant_id]`: nafn og borði (orðréttur úr pakkalýsingunni) sem
  `addons/v25_elite.py` sýnir þegar hurðir Elite-herbergis læsast.
- Tilberamóðir og Gáttaþefur: nýjar verur skráðar með `reg.enemy(...)` (threat 0, í engu
  pool, biome 1 og 3, `unlock=None`), með eigið grid (24 × 24 og 16 × 16) og regluspjald.
- Opnanir: afbrigðin sex sem eru ekki sjálfgildi, `reg.unlock("elite", id, afrek, nafn)`.

Textar regluspjaldanna (CARDS hér fyrir neðan) eru textar aðallotunnar, orðréttir
(samsetning bylgju 5, ákvörðun V25 A).
"""

# ── Tölur reglnanna (stillanlegar; próf lesa þær héðan, ekki bókstafi) ──
ELITE_VARIANTS = {
    # 1. hæð
    "mori": {
        "base": "draugur", "floor": 1, "hp_mult": 2.2, "default": True,
        "escort": "draugur", "escorts": 2, "escort_offset_px": 18,
        "rise_ms": 6000, "rise_warn_ms": 800,
    },
    "eyvindur": {
        "base": "utilegumadur", "floor": 1, "hp_mult": 2.2,
        "stones": 3, "fan_deg": 20, "leap_px": 70, "leap_ms": 200,
    },
    "tilberamodir": {
        "base": "tilberamodir", "floor": 1, "hp_mult": 2.2,
        "escort": "tilberi", "send_ms": 5000, "first_send_ms": 1500, "max_escorts": 2,
        "heal": 20, "strike_range": 30, "strike_radius": 28, "strike_warn_ms": 600,
        "strike_recover_ms": 600,
    },
    # 2. hæð
    "vatnanykur": {
        "base": "nykur", "floor": 2, "hp_mult": 2.2, "default": True,
    },
    "myvatnsskotta": {
        "base": "skotta", "floor": 2, "hp_mult": 2.2,
        "cloud_follow_speed": 20, "blink_cd_ms": 2000,
    },
    "finngalkn": {
        "base": "skoffin", "floor": 2, "hp_mult": 2.2,
        "windup_ms": 900, "sweep_deg": 40, "sweep_ms": 600,
        "mirror_px": 80, "mirror_stun_ms": 2000, "mirror_hit": 40,
    },
    # 3. hæð
    "leppaludi": {
        "base": "hurdaskellir", "floor": 3, "hp_mult": 2.2, "default": True,
        "slam_radii": (56, 76), "slam_warn_ms": 400, "rest_ms": 2000,
        "rest_vulnerable_mult": 2.0,
    },
    "giljagaur": {
        "base": "stufur", "floor": 3, "hp_mult": 4,
        "hide_max_ms": 6000, "reveal_px": 96, "ambush_warn_ms": 700, "ambush_radius": 22,
        "ambush_leap_ms": 250, "exposed_ms": 2500, "gill_max_px": 160,
    },
    "gattathefur": {
        "base": "gattathefur", "floor": 3, "hp_mult": 2.2,
        "sniff_arc_deg": 60, "sniff_range": 90, "sniff_ms": 700, "pull_px": 60,
        "bite_radius": 24, "bite_warn_ms": 400, "bite_active_ms": 100,
        "recover_ms": 600, "cooldown_ms": 1800,
    },
}

# ── Nöfn og borðar (borðarnir orðréttir úr pakkalýsingunni) ──
TEXT = {
    "mori": ("Móri", "Móri · draugar rísa uns hann fellur"),   # ── b6 (V29 A2) ── mest 648 px
    "eyvindur": ("Fjalla-Eyvindur", "Fjalla-Eyvindur · fóthvatastur allra"),
    "tilberamodir": ("Tilberamóðir", "Tilberamóðir · þýfið læknar hana"),   # ── b6 (V29 A2) ──
    "vatnanykur": ("Vatnanykur", "Vatnanykur · sá sem snertir festist"),   # ── b6 (V29 A2) ──
    "myvatnsskotta": ("Mývatns-Skotta", "Mývatns-Skotta · kuldinn eltir þig"),
    "finngalkn": ("Finngálkn", "Finngálkn · þolir ekki spegilmynd sína"),
    "leppaludi": ("Leppalúði", "Leppalúði · latur eftir tvö skelli"),
    "giljagaur": ("Giljagaur", "Giljagaur · stekkur fram úr gilinu"),
    "gattathefur": ("Gáttaþefur", "Gáttaþefur · þefar þig uppi"),
}

# ── Opnanir (afrek) afbrigðanna sex sem eru ekki sjálfgildi ──
UNLOCKS = {
    "eyvindur": "first_night",
    "tilberamodir": "thief_caught",
    "myvatnsskotta": "knitting",
    "finngalkn": "untouched",
    "giljagaur": "floor3",
    "gattathefur": "solstice",
}

# ── Nýju verurnar tvær ──
NEW_ENEMIES = {
    "tilberamodir": {
        "cls": "Tilberamodir", "biome": 1, "hp": 70, "speed": 0, "damage": 1, "radius": 8,
        "threat": 0, "size": 24, "windup_ms": 600,
    },
    "gattathefur": {
        "cls": "Gattathefur", "biome": 3, "hp": 60, "speed": 45, "damage": 2, "radius": 7,
        "threat": 0, "size": 16, "windup_ms": 400,
    },
}

# Regluspjöldin (titill, lína): textar aðallotunnar (samsetning b5, ákvörðun V25 A).
CARDS = {
    "tilberamodir": ("Tilberamóðir",
                     "Tilberar færa henni lýsið þitt og það læknar hana. "
                     "Dreptu þá á leiðinni heim."),
    "gattathefur": ("Gáttaþefur",
                    "Hann dregur þig að sér með innsoginu og bítur. "
                    "Dash-aðu burt áður en hann bítur."),
}

SPRITES = {
    "tilberamodir": dict(eye="#FFD166", grid=[
        "........................",
        "........................",
        "........................",
        "........................",
        "........................",
        "........................",
        "........................",
        "..........w......w......",
        ".........sw.....sw......",
        "........sw.....sw.......",
        ".......ttsttttttsttt....",
        ".....ttTttTttTttTttTtt..",
        "....tTttTttTttTttTttTtt.",
        "...rtTt**tTttTt**tTttTr.",
        "..rRttTttTttTttTttTttTRr",
        "..rRtTttTttTRRTttTttTtRr",
        "..rRttTttTtRRRRtTttTttRr",
        "...rtTttTttTRRTttTttTtr.",
        "....tTttTttTttTttTttTtt.",
        ".....ttTttTttTttTttTtt..",
        "......tttttttttttttttt..",
        ".......RrR..RrR..RrR....",
        "........r....r....r.....",
        "........................",
    ]),
    "gattathefur": dict(eye="#FFF1B8", grid=[
        "................",
        "......rrrr......",
        ".....rrrrrr.....",
        "....rrrrrrrr....",
        "....wwwwwwww....",
        "....h*hhhh*h....",
        "....hhhHHhhh....",
        "...hhhHHHHHhh...",
        "....hhHHHHhh....",
        "....wwhHHhww....",
        ".....wwwwww.....",
        "....rrrwwrrr....",
        "...hrrrrrrrrh...",
        "....rrrrrrrr....",
        "....xx....xx....",
        "....NN....NN....",
    ]),
}


def _classes():
    """Klasar nýju veranna sem strengir "eining:Klasi" (X17: pakkinn flytur ekki inn
    pygame; ENEMY_CLASSES fær klasana þegar entities.enemies er flutt inn)."""
    return {"tilberamodir": "entities.enemies.tilberamodir:Tilberamodir",
            "gattathefur": "entities.enemies.gattathefur:Gattathefur"}


def register(reg):
    reg.config("ELITE_VARIANTS", {k: dict(v) for k, v in ELITE_VARIANTS.items()})
    reg.strings("ELITE_VARIANTS", {k: {"name": name, "banner": banner}
                                   for k, (name, banner) in TEXT.items()})
    classes = _classes()
    for eid, cfg in NEW_ENEMIES.items():
        reg.enemy(eid, classes[eid], dict(cfg), TEXT[eid][0], card=CARDS[eid],
                  sprites={eid: SPRITES[eid]}, unlock=None)
    for vid, aid in UNLOCKS.items():
        reg.unlock("elite", vid, aid, TEXT[vid][0])
