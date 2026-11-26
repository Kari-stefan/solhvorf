"""SÓLHVÖRF: allur íslenskur texti leiksins, flokkaður eftir skjá."""

# ── Titilskjár (kafli 4, „Texti í leiknum“) ────────
STORY = [
    "Á lengstu nótt ársins kom sólin ekki upp.",
    "Grýla bar hana heim í pokanum sínum.",
    "Þú átt síðasta lampann sem logar enn.",
]

# ── Aðalvalmynd ────────────────────────────────────
MENU = {
    "play": "Byrja",
    "achievements": "Achievements",
    "stats": "Tölfræði",
    "settings": "Stillingar",
    "quit": "Hætta",
    "silver": "Silfur: {n}",
    "version": "v{v}",
}

# ── Pása ───────────────────────────────────────────
PAUSE = {
    "title": "PÁSA",
    "resume": "Halda áfram",
    "settings": "Stillingar",
    "abandon": "Hætta í runi",
    "menu": "Aðalvalmynd",
    "run_info": "{floor}. hæð · {time} · seed {seed}",
    "runes": "Rúnir",
}

# ── Biomes ─────────────────────────────────────────
BIOME_NAMES = {
    "hraun": "Hraunhellar",
    "is": "Íshellar",
    "hellir": "Grýluhellir",
}

# Í þágufalli: „Í Hraunhellum“ (Game over, kafli 14)
BIOME_NAMES_DATIVE = {
    "hraun": "Hraunhellum",
    "is": "Íshellum",
    "hellir": "Grýluhelli",
}

# ── Heiti óvina, Bossa og annars sem getur drepið (kafli 29) ──
ENEMY_NAMES = {
    "draugur": "Draugur",
    "tilberi": "Tilberi",
    "utilegumadur": "Útilegumaður",
    "nykur": "Nykur",
    "skoffin": "Skoffín",
    "skotta": "Skotta",
    "stufur": "Stúfur",
    "hurdaskellir": "Hurðaskellir",
    "ketkrokur": "Ketkrókur",
    "skuggabaldur": "Skuggabaldur",
    "kertasnikir": "Kertasníkir",
    "natttroll": "Nátttröllið",
    "jolakottur": "Jólakötturinn",
    "gryla": "Grýla",
    "lava": "Glóandi sprunga",
}

# ── Borðar í leiknum (kafli 4, „Texti í leiknum“) ──
BANNERS = {
    "low_oil": "Lýsið er að klárast.",
    "no_oil": "Eitthvað hreyfist í myrkrinu.",
    "seal_broken": "Innsigli brotið.",
    "gate_open": "Hliðið er opið.",
    "daybreak": "Dagaði uppi.",
    "gryla_phase3": "Kveiktu á eldstæðunum!",
    "death": "Ljósið slokknaði í {biome}.",
    "victory": "Sólin kemur upp.",
}

# ── Fyrsta lína hvers Boss (kafli 12) ─────────────
BOSS_LINES = {
    "natttroll": "Dagur er í austri.",
    "jolakottur": "Þú ert ekki í nýrri flík.",
    "gryla": "Ég finn mannaþef í helli mínum.",
}

# ── HUD (kafli 14) ─────────────────────────────────
HUD = {
    "floor_label": "{n}. hæð · {biome}",
    "slot_lmb": "LMB",
    "slot_rmb": "RMB",
    "slot_flare": "Q",
    "slot_dash": "BIL",
    "rmb_cost": "{cost}",
    "seals": "Innsigli {n} / {total}",
    "darkness": "{text}  {n} / {total}",       # fastur borði Myrkursins (Grýla, phase 3)
    "boss_title": "{name} · {n}. fasi",        # titill Boss-stikunnar (eining 12)
    "boss_phase_name": "{title}: {phase}",     # … og heiti phase ef það er til
}

# ── Heiti phase á Boss-stikunni (mynd 16) ─────────
BOSS_PHASE_NAMES = {
    "gryla": {3: "Myrkrið"},
}

# ── Game over (kafli 14, „Skjár: Game over og sigur“) ──
GAME_OVER = {
    "title": "LJÓSIÐ SLOKKNAÐI",
    "cause": "Í {biome} · {killer}",
    "cause_biome": "Í {biome}",
    "time": "Tími",
    "floor": "Hæð",
    "floor_value": "{n}. hæð · {biome}",
    "kills": "Kills",
    "damage": "Damage",
    "runes": "Rúnir",
    "silver": "+{n} silfur lagt inn",
    "btn_hub": "Í baðstofuna",
    "btn_menu": "Aðalvalmynd",
    "seed": "seed {seed}",
}

# ── Sigur (kafli 4, „Endir“; kafli 14, „Skjár: Game over og sigur“) ──
VICTORY = {
    "title": "SÓLIN KEMUR UPP",
    "cause": "Grýla er fallin.",
}

# ── --smoke-report (leyfð --smoke-viðbót í CLAUDE.md) ──
SMOKE_REPORT = {
    "runs": "run: {n}",
    "deaths": "dauðsföll: {n}",
    "victories": "sigrar: {n}",
    "rooms_cleared": "herbergi hreinsuð: {n}",
    "boss_started": "Boss-bardagar hafnir ({boss}): {n}",
    "boss_defeated": "Bossar sigraðir ({boss}): {n}",
    "weapon_runs": "run með vopni ({weapon}): {n}",
    "hub_visits": "heimsóknir í baðstofuna: {n}",
    "mode_runs": {
        "boss": "run í Boss-ham: {n}",
        "explore": "run í könnunarham: {n}",
    },
}

# ── [E]-ábendingar (HUD-eining 14) ─────────────────
PROMPTS = {
    "stairs": "[E] Niður á næstu hæð",
    "brazier": "[E] Kveikja ({cost} lýsi)",
    "barrel": "[E] Taka lýsi",
    "chest": "[E] Opna kistu",
    "rune_stone": "[E] Lesa rúnir",
    "merchant": "[E] Versla",
    "amma": "[E] Tala við Ömmu",
    "weapon_chest": "[E] Opna vopnakistuna",
    "door": "[E] Út í nóttina",
}

# ── Ábendingar í fyrsta runi (kafli 14; einu sinni hver, hints_seen) ──
# {cost}: LAMP["brazier_cost"] og FLARE["cost"] (10 og 25 í kafla 14).
HINTS = {
    "move": "WASD: hreyfa",
    "attack": "LMB: árás",
    "dash": "Bil: Dash",
    "barrel": "E: taka lýsi",
    "brazier": "E: kveikja ({cost} lýsi)",
    "flare": "Q: Blossi ({cost} lýsi)",
}

# ── Baðstofan (kafli 6 og 14) ──────────────────────
HUB = {
    "silver": "Silfur: {n}",
}

# Flíkur Ömmu (kafli 6, taflan „Flíkur Ömmu“), í röð GARMENTS.
GARMENT_NAMES = {
    "vettlingar": "Vettlingar",
    "hufa": "Húfa",
    "skor": "Sauðskinnsskór",
    "sokkar": "Sokkar",
    "trefill": "Trefill",
    "peysa": "Lopapeysa",
}
GARMENT_EFFECTS = {
    "vettlingar": "+4% damage á level",
    "hufa": "Lýsi brennur 5% hægar á level",
    "skor": "Dash cooldown 5% styttra á level",
    "sokkar": "+3% hraði á level",
    "trefill": "+10% silfur á level",
    "peysa": "+1 hámarkslíf á level",
}

# Vopnin (kafli 6 og 9: nafn, leikstíll og skilyrði).
WEAPON_NAMES = {
    "atgeir": "Atgeir",
    "sax": "Sax",
    "slongva": "Slöngva",
    "stafur": "Galdrastafur",
}
WEAPON_STYLES = {
    "atgeir": "Jafnvægi: breið sveifla og kast sem fer í gegnum allt.",
    "sax": "Hraði: þriggja högga combo upp við óvininn.",
    "slongva": "Fjarlægð: öruggt en sveltir lampann.",
    "stafur": "Ljós: stutt blik sem fyllir lampann og ljósör sem lýsir.",
}
WEAPON_REQUIREMENTS = {
    "slongva": "Nátttröllið sigrað einu sinni",
    "stafur": "Jólakötturinn sigraður einu sinni",
}

# ── Skjár: Amma prjónar (kafli 14) ─────────────────
AMMA = {
    "title": "AMMA PRJÓNAR",
    "silver": "Silfur: {n}",
    "full": "Fullt",
    "hint": "[W/S] velja · [Enter] kaupa · [Esc] loka",
}

# ── Vopnakistan (kafli 14, „Aðrir skjáir“) ─────────
WEAPON_CHEST = {
    "title": "VOPNAKISTAN",
    "silver": "Silfur: {n}",
    "selected": "Valið",
    "select": "Velja",
    "hint": "[W/S] velja · [Enter] velja eða kaupa · [Esc] loka",
}

# ── Lyklar í FEEL (config.py, kafli 16) ────────────
FEEL_KEYS = {
    "melee_hit": "Melee-högg lendir",
    "crit": "Crit",
    "enemy_die": "Óvinur deyr",
    "elite_die": "Elite deyr",
    "player_hurt": "Leikmaður meiðist",
    "dash": "Dash",
    "flare": "Blossi",
    "ignite": "Eldstæði kviknar",
    "petrify": "Nátttröll dagar uppi",
    "boss_phase": "Boss skiptir um phase",
    "boss_die": "Boss deyr",
}

# ── Tegundir herbergja (kafli 13; F6 sýnir þær) ────
ROOM_TYPES = {
    "start": "Byrjun",
    "combat": "Bardagi",
    "elite": "Elite",
    "chest": "Kista",
    "rune": "Rúnasteinn",
    "merchant": "Huldukonan",
    "boss": "Boss-salur",
}

# ── F3-yfirlag (kafli 27) ──────────────────────────
DEBUG = {
    "fps": "FPS {fps:.0f} · {ms:.1f} ms",
    "entities": "Verur: {n}",
    "seed": "Seed: {seed}",
    "floor": "Hæð: seed {seed} · {attempts} tilraunir",
    "biome": "Biome: {n} · {name}",
    "particles": "Agnir: {n}",
    "enemies": "Óvinir: {n}",
    "damage_numbers": "Damage-tölur: {n}",
    "boss": "Boss: {name} · phase {phase} · {hp} / {max_hp} · {state}",
}

# ── Skipanalína (main.py) ──────────────────────────
CLI = {
    "headless": "enginn gluggi og ekkert hljóð; bíður ekki eftir klukkunni",
    "smoke": "sjálfvirk keyrsla: bot í N skref, svo hætt með 0",
    "screenshot": "vista síðasta rammann (1280 × 720) í PATH",
    "smoke_report": "með --smoke: prentar yfirlit (run, dauðsföll, sigrar, herbergi, Bossar)",
}

# ── Rúnir (kafli 10, rúnataflan: nafn, merking og áhrif orðrétt) ──
RUNES = {
    "fe": {"name": "Fé", "meaning": "auður", "effect": "+50% silfur úr öllu."},
    "ur": {"name": "Úr", "meaning": "úði", "effect": "Lýsi brennur 20% hægar."},
    "thurs": {"name": "Þurs", "meaning": "jötunn",
              "effect": "+2 hámarkslíf (eitt hjarta) og læknar 2 strax."},
    "oss": {"name": "Óss", "meaning": "ás", "effect": "Blossi kostar 15 lýsi í stað 25."},
    "reid": {"name": "Reið", "meaning": "ferð", "effect": "+12% hraði."},
    "kaun": {"name": "Kaun", "meaning": "sár",
             "effect": "20% líkur á crit sem tvöfaldar damage."},
    "hagall": {"name": "Hagall", "meaning": "hagl",
               "effect": "Dash skilur eftir haglél: 12 damage á alla innan 24 px "
                         "frá upphafsstað."},
    "naud": {"name": "Nauð", "meaning": "neyð",
             "effect": "Við 2 líf eða minna: +30% damage og +15% hraði."},
    "iss": {"name": "Íss", "meaning": "ís",
            "effect": "Melee-högg hægja á óvinum um 30% í 1500 ms."},
    "ar": {"name": "Ár", "meaning": "gott ár", "effect": "Læknar 2 líf í byrjun hverrar hæðar."},
    "sol": {"name": "Sól", "meaning": "sól", "effect": "Ljósradíus lampans +20%."},
    "tyr": {"name": "Týr", "meaning": "guðinn Týr", "effect": "+20% melee damage."},
    "bjarkan": {"name": "Bjarkan", "meaning": "björk",
                "effect": "Lýsistunnur gefa 45 lýsi í stað 30."},
    "madur": {"name": "Maður", "meaning": "maður",
              "effect": "Einu sinni í runi: í stað þess að deyja lifnarðu við með 4 líf "
                        "og ókeypis Blossa."},
    "logur": {"name": "Lögur", "meaning": "vatn", "effect": "Dash cooldown 30% styttra."},
    "yr": {"name": "Ýr", "meaning": "bogi",
           "effect": "Sérárásir (RMB) kosta 30% minna lýsi og skot fljúga 25% hraðar."},
    "aegishjalmur": {"name": "Ægishjálmur", "meaning": "galdrastafur",
                     "effect": "Eftir Blossa flýja óvinir innan 80 px í 3000 ms og Blossi "
                               "cooldown er 2000 ms."},
    "vegvisir": {"name": "Vegvísir", "meaning": "galdrastafur",
                 "effect": "Kortið sýnir öll herbergi og tegund þeirra frá byrjun hæðar."},
}

RARITY_NAMES = {"common": "Algeng", "rare": "Sjaldgæf", "mighty": "Mögnuð"}

# ── Skjár: Rúnaval (kafli 14) ──────────────────────
RUNE_CHOICE = {
    "title": "VELDU RÚN",
    "meaning": "({meaning})",
    "pick": "[{n}]",
    "pick_suffix": " velja",
    "skip": " · [Esc] sleppa",
}

# ── Huldukonan (kafli 14, „Aðrir skjáir“) ──────────
MERCHANT = {
    "title": "HULDUKONAN",
    "silver": "Silfur: {n}",
    "flask": "Lýsisflaska",
    "heart": "Hjarta",
    "rune": "Rún",
    "rune_name": "Rún: {name}",
    "flask_desc": "+{n} lýsi",
    "heart_desc": "+{n} líf",
    "sold": "Selt",
    "hint": "[W/S] velja · [Enter] kaupa · [Esc] loka",
}

# ── Stillingar (kafli 14, „Aðrir skjáir“; kafli 25) ──
SETTINGS = {
    "title": "STILLINGAR",
    "hint": "[W/S] velja · [A/D] breyta · [Esc] loka",
    "on": "Á",
    "off": "Af",
    "percent": "{n}%",
    "master_volume": "Heild",
    "sfx_volume": "Hljóðbrellur",
    "music_volume": "Tónlist",
    "muted": "Hljóð af",
    "fullscreen": "Fullscreen",
    "vsync": "VSync",
    "damage_numbers": "Damage numbers",
    "show_fps": "FPS",
    "screen_shake": "Screen shake",
}
