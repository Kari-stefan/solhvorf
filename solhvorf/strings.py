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
    "sounds_loaded": "hljóð hlaðin: {n}",
    "sounds_played": "ólík hljóð spiluð: {n} (spilanir alls: {total})",
    "achievements": "achievements opnuð: {n} ({ids})",
    "run_history": "færslur í run-sögu: {n}",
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
    "hint": "[W/S] velja · [Enter] kaupa · [Esc] eða hægri smellur: loka",
}

# ── Vopnakistan (kafli 14, „Aðrir skjáir“) ─────────
WEAPON_CHEST = {
    "title": "VOPNAKISTAN",
    "silver": "Silfur: {n}",
    "selected": "Valið",
    "select": "Velja",
    "hint": "[W/S] velja · [Enter] velja eða kaupa · [Esc] eða hægri smellur: loka",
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
    "benchmark": "álagspróf: Boss-salur með 150 óvinum, 100 skotum og 1500 ögnum í 10 s; "
                 "skilakóði 1 ef meðalrammatími fer yfir 16.6 ms",
    "scenes": "teiknar nafngreindar senur með föstum seed (án glugga og hljóðs, vistun "
              "í minni) og vistar DIR/<nafn>.png, yfirlitsblöð og ræmur",
    "scene": "með --scenes: aðeins þessi sena (má endurtaka)",
    "scenes_compare": "ber saman tvær senumöppur A og B og vistar samanburðarmyndir og "
                      "_changed.txt í UT",
    "no_addons": "engar viðbætur (solhvorf/addons/) hlaðnar",
    "addons": "aðeins þessar viðbætur, kommuaðskilin einingarnöfn (t.d. detail,vfx)",
}

# ── --scenes og --scenes-compare (úttektartól áfanga 2) ──
SCENES_CLI = {
    "line": "{name:<24} {s:6.2f} s",
    "total": "Senur: {n} á {s:.1f} s",
    "changed": "Breyttar senur: {n} af {total}",
}

# ── --benchmark (kafli 27, „Álagspróf“) ──
BENCHMARK = {
    "header": "Álagspróf: {enemies} óvinir, {projectiles} skot, {particles} agnir, "
              "{frames} rammar",
    "mean": "Meðalrammatími: {ms:.2f} ms",
    "p95": "95. hundraðshlutamark: {ms:.2f} ms",
    "min_fps": "Lægsta FPS: {fps:.1f}",
    "result": "Niðurstaða: {verdict} (mörk {limit} ms)",
    "pass": "STENST",
    "fail": "FELLUR",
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
               "effect": "Dash skilur eftir haglél þar sem þú stóðst: 12 damage á alla "
                         "sem eru alveg við."},
    "naud": {"name": "Nauð", "meaning": "neyð",
             "effect": "Við 2 líf eða minna: +30% damage og +15% hraði."},
    "iss": {"name": "Íss", "meaning": "ís",
            "effect": "Melee-högg hægja á óvinum um 30% í eina og hálfa sekúndu."},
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
                     "effect": "Eftir Blossa flýja óvinir í kring í þrjár sekúndur og "
                               "Blossi er fyrr tilbúinn aftur."},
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
    "hint": "[W/S] velja · [Enter] kaupa · [Esc] eða hægri smellur: loka",
}

# ── Stillingar (kafli 14, „Aðrir skjáir“; kafli 25) ──
SETTINGS = {
    "title": "STILLINGAR",
    "hint": "[W/S] velja · [A/D] breyta · [Esc] eða hægri smellur: loka",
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

# ── Achievements (kafli 18: nöfn og skilyrði orðrétt, í röð töflunnar) ──
ACHIEVEMENTS = {
    "first_light": {"name": "Fyrsta ljósið", "condition": "Kveiktu á eldstæði."},
    "daybreak": {"name": "Dagaði uppi", "condition": "Sigraðu Nátttröllið."},
    "new_clothes": {"name": "Í nýrri flík",
                    "condition": "Sigraðu Jólaköttinn eftir að hafa keypt að minnsta "
                                 "kosti eina flík hjá Ömmu."},
    "solstice": {"name": "Sólhvörf", "condition": "Sigraðu Grýlu og kláraðu run."},
    "untouched": {"name": "Ósnert", "condition": "Sigraðu Boss án þess að missa líf."},
    "in_the_dark": {"name": "Í myrkrinu",
                    "condition": "Dreptu 30 óvini sem eru utan ljóss í einu runi."},
    "last_drop": {"name": "Síðasti dropinn",
                  "condition": "Sigraðu Boss með 5 lýsi eða minna eftir."},
    "thief_caught": {"name": "Þjófurinn gripinn",
                     "condition": "Dreptu 10 tilbera eða Kertasníka sem eru með stolið "
                                  "lýsi (samtals)."},
    "stone_garden": {"name": "Steingarður",
                     "condition": "Láttu Nátttröllið daga uppi þrisvar í sama bardaga."},
    # ── V28 ── sjö vopn
    "collector": {"name": "Vopnasafnari", "condition": "Opnaðu öll 7 vopn."},
    "master": {"name": "Meistari allra vopna", "condition": "Kláraðu run með hverju vopnanna sjö."},
    "before_dawn": {"name": "Fyrir sólarupprás",
                    "condition": "Kláraðu run á innan við 15:00."},
    "rune_master": {"name": "Rúnameistari", "condition": "Vertu með 6 rúnir í einu runi."},
    "knitting": {"name": "Prjónaskapur", "condition": "Kauptu öll level af öllum flíkum."},
    "dancer": {"name": "Dansari",
               "condition": "Dash-aðu í gegnum 100 árásir án þess að meiðast (samtals)."},
    "perseverance": {"name": "Þrautseigja",
                     "condition": "Ljúktu 10 runum (sigur eða tap)."},
}

# Toast (kafli 14): efri lína; neðri línan er nafn achievements.
TOAST = {
    "title": "Achievement opnað",
}

# ── Skjár: Achievements (kafli 14, „Aðrir skjáir“) ──
ACHIEVEMENTS_SCREEN = {
    "title": "ACHIEVEMENTS",
    "count": "{n} / {total}",
    "progress": "{n} / {total}",
    "date": "{d:02d}.{m:02d}.{y:04d}",
    "ellipsis": "…",
    "hint": "[Esc] eða hægri smellur: loka",
}

# ── Skjár: Tölfræði (kafli 14 og 18) ───────────────
# Heiti talnanna 20 (dálkurinn „Merking“ í kafla 18), í röð töflunnar.
STATS_LABELS = {
    "runs_started": "Runs hafin",
    "runs_won": "Runs unnin",
    "total_kills": "Óvinir drepnir",
    "kills_by_enemy": "Kills per óvinategund",
    "bosses_defeated": "Bosses sigraðir (per Boss)",
    "deaths_by_source": "Dauðsföll per orsök",
    "total_silver": "Silfur samtals",
    "playtime_s": "Spilatími",
    "best_time_s": "Besti sigurtími",
    "highest_biome": "Lengst náð",
    "damage_dealt": "Damage gert",
    "hearts_lost": "Líf töpuð",
    "dashes": "Dash samtals",
    "iframe_dodges": "Árásir sem þú Dash-aðir í gegnum",
    "dark_kills": "Kills utan ljóss",
    "braziers_lit": "Eldstæði kveikt",
    "flares": "Blossar",
    "oil_stolen_back": "Þjófar gripnir",
    "runs_by_weapon": "Runs per vopn",
    "wins_by_weapon": "Sigrar per vopn",
}
STATS_SCREEN = {
    "title": "TÖLFRÆÐI",
    "history": "Síðustu runs",
    "empty": "Engin run enn.",
    "none": "–",
    "entry": "{name} {n}",
    "sep": " · ",
    "ellipsis": "…",
    "playtime": "{h}:{m:02d}:{s:02d}",
    "time": "{m:02d}:{s:02d}",
    "date": "{d:02d}.{m:02d}. {hh:02d}:{mm:02d}",
    "floor": "{n}. hæð",
    "silver": "{n}",
    "results": {"victory": "Sigur", "death": "Dauði", "abandoned": "Hætt"},
    "hint": "[W/S] skruna · [Esc] eða hægri smellur: loka",
}

# ── Hleðsla (BootState) ────────────────────────────
BOOT = {
    "loading": "Hleð …",
}

# ══ Áfangi 2 ══ Nýtt efni fer í kafla síns pakka hér fyrir neðan. Akkerislínunum er ekki breytt.

# ── Áfangi 2 · P02 ──

# ── Áfangi 2 · P03 ──

# ── Áfangi 2 · P04 ──

# ── Áfangi 2 · P05 ──

# ── Áfangi 2 · lok bylgju 1 ──

# ── Áfangi 2 · P06 ──

# ── Áfangi 2 · P07 ──

# ── Áfangi 2 · P08 ──

# ── Áfangi 2 · P09 ──

# ── Áfangi 2 · P10 ──

# ── Áfangi 2 · lok bylgju 2 ──

# ── Áfangi 2 · P11 ──

# ── Áfangi 2 · P12 ──

# ── Áfangi 2 · P13 ──

# ── Áfangi 2 · P14 ──

# ── Áfangi 2 · P15 ──

# ── Áfangi 2 · lok bylgju 3 ──

# ── Áfangi 2 · P16 ──

# P16 · atburðir úr þjóðtrú (world/events.py)
EVENT_TEXT = {
    "alfasteinn": {
        "title": "Álfasteinn",
        "prompt": "[E] Skoða steininn",
        "lines": ("Stór steinn stendur einn í hellinum og blátt ljós skín úr glugga á honum.",
                  "Þar býr huldufólk, og það man bæði gjafir og móðganir."),
        "options": {"offer": "Leggja silfur á steininn",
                    "knock": "Banka á steininn með vopninu",
                    "leave": "Láta steininn í friði"},
        "results": {"offer_heal": "Hlý hönd strýkur þér um vangann: +{n} líf.",
                    "offer_oil": "Lampinn fyllist af sjálfu sér: +{n} lýsi.",
                    "offer_light": "Álfaljós leggst á vopnið: +{n}% damage á þessari hæð.",
                    "knock": "Ljósið slokknar og lampinn dofnar: −{n} lýsi. Eitthvað kemur!",
                    "leave": "Þú gengur hljóðlega framhjá. Einhver kinkar kolli í glugganum."},
    },
    "haugaeldur": {
        "title": "Haugaeldur",
        "prompt": "[E] Skoða hauginn",
        "lines": ("Blár logi flöktir yfir grasi grónum haugi.",
                  "Þar sem haugaeldur brennur er fé í jörðu, en haugbúinn sefur laust."),
        "options": {"dig": "Grafa eftir fénu",
                    "douse": "Slökkva logann með lýsi",
                    "leave": "Ganga burt"},
        "results": {"dig_safe": "Þú finnur {n} silfur. Haugurinn þegir.",
                    "dig_wake": "Þú finnur {n} silfur, en moldin rifnar: haugbúinn rís!",
                    "douse": "Loginn deyr. Í öskunni liggja {n} silfur og haugbúinn sefur.",
                    "leave": "Þú lætur hinn dauða eiga sitt."},
    },
    "krummi": {
        "title": "Krummi",
        "prompt": "[E] Gefa krumma gaum",
        "lines": ("Hrafn situr á steini, hallar undir flatt og krunkar.",
                  "„Guð launar fyrir hrafninn,“ sagði amma alltaf."),
        "options": {"feed": "Gefa honum bita",
                    "shoo": "Reka hann burt"},
        "results": {"feed": "Krummi flýgur upp og sýnir þér alla hæðina. Hann gleymir þér ekki.",
                    "shoo": "Krummi flýgur á næsta stein og fylgist með þér úr fjarska."},
    },
    "dvergasteinn": {
        "title": "Dvergasteinn",
        "prompt": "[E] Tala við dverginn",
        "lines": ("Dvergur gægist út úr klettinum með hamar og steðja.",
                  "Dvergar smíða betur en nokkur maður, en vinna aldrei fyrir ekki neitt."),
        "options": {"sharpen": "Láta brýna vopnið",
                    "oil": "Biðja um lýsi",
                    "leave": "Kveðja"},
        "results": {"sharpen": "Neistar fljúga. Vopnið bítur betur: +{n}% damage á þessari hæð.",
                    "oil": "Dvergurinn hellir á lampann: +{n} lýsi.",
                    "leave": "Dvergurinn tautar eitthvað og hverfur inn í steininn."},
    },
    "draugaljos": {
        "title": "Draugaljós",
        "prompt": "[E] Skoða ljósið",
        "lines": ("Hrævareldur svífur yfir gólfinu og bíður.",
                  "Sá sem eltir draugaljós ratar stundum á fé, en oftar í opinn dauðann."),
        "options": {"follow": "Elta ljósið",
                    "flare": "Slökkva á því með Blossa",
                    "leave": "Láta það eiga sig"},
        "results": {"follow_stash": "Ljósið leiðir þig að felustað: lýsi og silfur!",
                    "follow_ambush": "Ljósið hverfur og eitthvað kemur úr myrkrinu!",
                    "flare": "Ljósið springur í neista og er horfið.",
                    "leave": "Ljósið dofnar og svífur burt."},
    },
    "ui": {
        "hint": "[1]–[{n}] velja · [Esc] fara",
        "continue": "[Enter] Halda áfram",
        "cost_silver": "{n} silfur",
        "cost_oil": "{n} lýsi",
        "digging": "Þú grefur …",
    },
    "banners": {
        "blessing": "Huldufólkið blessar þig.",
        "curse": "Huldufólkið reiðist!",
        "haugbui": "Haugbúinn rís!",
        "ambush": "Fyrirsát!",
        "crow": "Krummi launar fyrir sig.",
        "sharpen": "Vopnið er brýnt.",
    },
}

PROMPTS.update({
    "event_alfasteinn": "[E] Skoða steininn",
    "event_haugaeldur": "[E] Skoða hauginn",
    "event_krummi": "[E] Gefa krumma gaum",
    "event_dvergasteinn": "[E] Tala við dverginn",
    "event_draugaljos": "[E] Skoða ljósið",
})

# ── Áfangi 2 · P17 ──

# P17 · Útburður og Sending, Galdraveður
ENEMY_NAMES.update({
    "utburdur": "Útburður",
    "sending": "Sending",
})
BANNERS.update({
    "galdravedur": "Galdraveður. Eitthvað var sent á þig.",
})

# ── Áfangi 2 · P18 ──

# P18 · Haugbúi og Gluggagægir
ENEMY_NAMES.update({
    "haugbui": "Haugbúi",
    "gluggagaegir": "Gluggagægir",
})
BANNERS.update({
    "haugbui": "Haugbúinn vaknar.",
})

# ── Áfangi 2 · P19 ──

# P19 · herbergisbragur (world/moods.py, addons/moods.py)
MOOD_TEXT = {
    "banner": {
        "hrun": "Hrunhætta: loftið er laust.",
        "skafrenningur": "Skafrenningur: vindurinn ber allt með sér.",
        "glodagos": "Glóðagos: jörðin kraumar.",
    },
    "name": {
        "hrun": "Hrunhætta",
        "skafrenningur": "Skafrenningur",
        "glodagos": "Glóðagos",
    },
    # Nöfn upptaka fyrir „drepin af“ (fara í strings.ENEMY_NAMES, eins og "lava")
    "sources": {
        "dropasteinn": "Dropasteinn",
        "glodagos": "Glóðagos",
    },
}

# Nöfn upptaka bragsins fyrir „drepin af“ á Game over og í tölfræði (eins og "lava")
ENEMY_NAMES.update({
    "dropasteinn": "Dropasteinn",
    "glodagos": "Glóðagos",
})

# ── Áfangi 2 · lok bylgju 4 ──

# ── Áfangi 2 · P20 ──

# P20 · galdrastafir (world/staves.py, addons/staves.py, states/stave_choice.py)
STAVE_TEXT = {
    "kaupaloki": {
        "name": "Kaupaloki",
        "origin": "Stafur til gæfu í kaupum og viðskiptum.",
        "effect": "+{pct}% silfur úr öllu.",
        "banner": "Kaupaloki: +{pct}% silfur.",
    },
    "veidistafur": {
        "name": "Veiðistafur",
        "origin": "Aflastafur, ristur á bát til að fiska vel.",
        "effect": "+{pts}% líkur á lýsi úr óvinum.",
        "banner": "Veiðistafur: meira lýsi.",
    },
    "ginfaxi": {
        "name": "Ginfaxi",
        "origin": "Glímustafur sem gefur hugrekki og snerpu.",
        "effect": "Dash cooldown {pct}% styttra.",
        "banner": "Ginfaxi: hraðara Dash.",
    },
    "rosahringur": {
        "name": "Rosahringur minni",
        "origin": "Varnarstafur gegn óvinum og illum öndum.",
        "effect": "Fyrsta höggið í hverjum bardaga er endurgoldið.",
        "banner": "Rosahringur ver þig.",
    },
    "thjofastafur": {
        "name": "Þjófastafur",
        "origin": "Stafur til að sjá og þekkja þjóf.",
        "effect": "Stolið lýsi kemur strax aftur og þjófurinn glóir.",
        "banner": "Þjófastafur: ekkert tapast.",
    },
    "draumstafur": {
        "name": "Draumstafur",
        "origin": "Til að dreyma það sem maður vill vita.",
        "effect": "Leiðin að Boss-salnum sést strax á kortinu, og á hverri nýrri hæð.",
        "banner": "Draumstafur: leiðin birtist.",
    },
    "ui": {
        "title": "Rauðskinna",
        "subtitle": "Veldu galdrastaf",
        "pick": "[{n}]",
        "pick_suffix": " eða A / D og Enter",
        "skip": " · Esc: geyma blaðið",
        "page": "Rauðskinnublað",
    },
}

PROMPTS.update({
    "stave_page": "[E] Lesa Rauðskinnublaðið",
})

# ── Áfangi 2 · P21 ──

# P21 · fundir: Fylgja og Óskasteinn (world/events.py, addons/events.py, states/event.py)
EVENT_TEXT_P21 = {
    "fylgja": {
        "title": "Fylgja",
        "prompt": "[E] Krjúpa hjá tófunni",
        "lines": ("Lítil hvít tófa situr í myrkrinu og horfir á þig. Hún er varla þarna.",
                  "Hverjum manni fylgir fylgja. Hún fer á undan og sér það sem koma skal."),
        "options": {"hand": "Rétta henni höndina",
                    "bite": "Gefa henni bita",
                    "leave": "Láta hana vera"},
        "results": {"hand": "Tófan þefar af hendinni og trítlar af stað á eftir þér.",
                    "bite": "Hún étur úr lófa þínum. Nú fylgir hún þér alla leið.",
                    "leave": "Tófan horfir lengi á þig og hverfur svo inn í myrkrið."},
    },
    "oskasteinn": {
        "title": "Óskasteinn",
        "prompt": "[E] Taka steininn",
        "lines": ("Í gömlu hrafnshreiðri glitrar lítill, sléttur steinn.",
                  "Sá sem heldur á óskasteini fær eina ósk uppfyllta. Aðeins eina."),
        "options": {"light": "Óska þér ljóss",
                    "life": "Óska þér lífs",
                    "wealth": "Óska þér auðs"},
        "results": {"light": "Steinninn hitnar og lampinn logar skært: +{n} lýsi.",
                    "life": "Hlýja streymir um þig: +{n} líf. Steinninn molnar.",
                    "wealth": "Silfur hrynur úr greipum þér: +{n} silfur. Steinninn molnar."},
    },
    "banners": {
        "fylgja": "Fylgjan fer með þér.",
        "wish": "Óskin rætist.",
    },
}

PROMPTS.update({
    "event_fylgja": "[E] Krjúpa hjá tófunni",
    "event_oskasteinn": "[E] Taka steininn",
})

# ── Áfangi 2 · P22 ──

# P22 · Þorgeirsboli (entities/enemies/thorgeirsboli.py, addons/boli.py)
ENEMY_NAMES.update({
    "thorgeirsboli": "Þorgeirsboli",
})
PROMPTS.update({
    "boli_hide": "[E] Toga í húðina",
})
BANNERS.update({
    "boli": "Þú heyrir baul í myrkrinu.",
})

# ── Áfangi 2 · P24b ──

# ── Áfangi 2 · lok bylgju 5 ──

# ── Áfangi 2 · P25 ──

# ── Áfangi 2 · P28 ──

# ── Áfangi 2 · lok bylgju 6 ──

# ══ v3 ══ Nýtt efni v3 fer í kafla síns pakka hér fyrir neðan (PLAN-V3.md).

# ── v3 · V02 ──

# V02 · lekinn og varðhundurinn (core/events.py, world/watchdog.py)
BANNERS.update({
    "watchdog": "Eitthvað flýr út í myrkrið.",
})
SMOKE_REPORT.update({
    "live_runs": "Lifandi RunState: {runs} · hlustendur: {listeners}",
    "watchdog": "inngrip varðhunds: {n}",
})

# ── v3 · V06 ──

# V06 · invariants, mörg seeds og umsátur (qa/invariants.py, qa/siege.py, main.py)
CLI.update({
    "invariants": "með --smoke: reglur leiksins (qa/invariants.py) athugaðar eftir hvert "
                  "skref; brot á reglu í raise-ham stöðvar keyrsluna með skilakóða 1",
    "smoke_seed": "með --smoke: seed allra runa og botsins (sjálfgefið fasta seed-ið "
                  "WORLD[\"fallback_seed\"])",
    "smoke_siege": "með --smoke: umsátur; hvert run fer beint í Boss-salinn og Bossinn er "
                   "ekki drepinn fyrr en eftir 180 s leiktíma",
    "smoke_nodraw": "með --smoke: engin teikning, aðeins rökfræði leiksins (hraðara)",
})
SMOKE_REPORT.update({
    "violation": "BROT {id} í skrefi {step} (seed {seed}, hæð {biome}): {msg}",
    "invariants": "invariants: {n} brot safnað ({ids})",
    "invariants_none": "engin",
    "siege_boss": "umsátur ({boss}): hæsti fasi {n}, mynstur {used}/{total}",
    "siege_unused": "VIÐVÖRUN: ónotað mynstur ({boss}): {names}",
    "siege_fall": "umsátur ({boss}): bardagar {fights}, féll af damage {fell}, "
                  "lengsti bardagi {s:.0f} s",
})
# Lýsing hvers brots (Violation.msg); lyklarnir eru reglan og afbrigði hennar.
INVARIANTS = {
    "I01": "lýsi {oil} utan bilsins [0, {max_oil}]",
    "I02_hp": "líf {hp}, hámark {max_hp}, þak {cap}: ekki 0 ≤ líf ≤ hámark ≤ þak",
    "I02_silver": "silfur {silver} < 0",
    "I02_nan": "NaN í {name}",
    "I03_finite": "staða {what} er ekki endanleg ({x}, {y})",
    "I03_bounds": "Sunna utan korts á tile {tile}",
    "I03_wall": "Sunna í vegg á ({x:.1f}, {y:.1f})",
    "I04_bounds": "{enemy} utan korts á tile {tile}",
    "I04_wall": "{enemy} á vegg-tile {tile}",
    "I05": "{boss} utan salarins á ({x:.1f}, {y:.1f})",
    "I06": "{enemy} utan herbergis bardagans í {ms:.0f} ms",
    "I07": "bardagi í herbergi {room} án framvindu í {s:.1f} s",
    "I08": "högg frá {source} án viðvörunar 250–5000 ms á undan",
    "I09": "högg frá {source} gerði {amount} damage",
    "I10_count": "{n} lifandi verur í bardaga (mest {max})",
    "I10_pool": "{enemy} er ekki í pool bardagans ({pool})",
    "I11": "{enemy} ósnertanleg í {s:.1f} s",
    "I12": "{boss} óskynjanlegur í {s:.1f} s",
    "I13_cleared": "hurð herbergis {room} lokuð eftir room_cleared",
    "I13_locked": "Sunna ekki inni og laus þegar herbergi {room} læstist",
    "I13_gates": "herbergi {room}: hurðir læstar {locked}, bardagi virkur {active}",
    "I14_count": "{n} × {kind} á hæð {biome}",
    "I14_stairs": "stigi á hæð {biome} áður en Bossinn féll",
    "I15_depth": "dýpt staflans {n} (mest {max})",
    "I15_overlay": "yfirlag {state} án RunState undir",
    "I16": "{box} er ekki svartur þegar ekkert sést",
    "I17": "atburðurinn {event} var sendur ({detail})",
    "I18": "Boss óaðgengilegur: {boss} með óbreytt HP {hp} í {s:.0f} s",
    "I19": "Sunna lokuð inni á tile {tile} án bardaga",
    "I20_runs": "{runs} RunState á lífi við run_started",
    "I20_listeners": "hlustendur {n} > grunnlína {base} + {slack}",
    "I21": "save_data er ekki JSON: {error}",
}
INVARIANT_BOXES = {
    "boss_strip": "Boss-ræman",
    "banner": "Borðakassinn",
    "hint": "Ábendingakassinn",
    "prompt": "[E]-kassinn",
}

# ── V07 ── --audio-dump og hljóðlínur --smoke-report
CLI["audio_dump"] = ("skrifar hvert hljóð sem WAV (DIR/<id>.wav), blöndurnar sex (mix_*.wav) "
                     "og mælingar (metrics.txt, metrics.json, mixes.txt) í DIR; hvorki "
                     "gluggi né pygame")
# ── V21 (ákvörðun O, samsetning bylgju 4) ── --fresh: hér svo --help sýni textann áður en
# efnispakkarnir hlaðast (sami texti og CLI_TEXT í content/packs/v21_opnanir.py)
CLI["fresh"] = ("með --smoke: hlið á efni eru á og vistunin er ný (í minni), eins og nýr "
                "leikmaður sér leikinn")
SMOKE_REPORT["sound_line"] = "hljóð {id}: beðið {asked}, spilað {played}, fellt {dropped}"
# ── V28 (ákvörðun A, samsetning bylgju 6) ── --smoke-weapon-offset K
CLI["smoke_weapon_offset"] = ("með --smoke: vopnahringurinn hliðrast um K (vopn runs n er "
                              "SMOKE_WEAPON_CYCLE[(n + K) mod 11]; 8 gefur nýju vopnin þrjú fyrst)")
