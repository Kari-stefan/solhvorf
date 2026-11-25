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

# ── HUD (kafli 14) ─────────────────────────────────
HUD = {
    "floor_label": "{n}. hæð · {biome}",
    "slot_lmb": "LMB",
    "slot_rmb": "RMB",
    "slot_flare": "Q",
    "slot_dash": "BIL",
    "rmb_cost": "{cost}",
    "seals": "Innsigli {n} / {total}",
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
}

# ── [E]-ábendingar (HUD-eining 14) ─────────────────
PROMPTS = {
    "stairs": "[E] Niður á næstu hæð",
    "brazier": "[E] Kveikja ({cost} lýsi)",
    "barrel": "[E] Taka lýsi",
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
}

# ── Skipanalína (main.py) ──────────────────────────
CLI = {
    "headless": "enginn gluggi og ekkert hljóð; bíður ekki eftir klukkunni",
    "smoke": "sjálfvirk keyrsla: bot í N skref, svo hætt með 0",
    "screenshot": "vista síðasta rammann (1280 × 720) í PATH",
}
