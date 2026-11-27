"""Fastar, hjálparföll og hjálparklasar RunState (v3 · V04).

Færð orðrétt úr states/run.py (sama röð og sömu athugasemdir) svo mixin-einingarnar
(run_boss.py, run_rooms.py, run_debug.py, run_feel.py) geti flutt þau inn án
hringtengingar við run.py. run.py flytur öll nöfnin inn aftur og endurútflytur þau:
`solhvorf.states.run.X` er sami hlutur og `solhvorf.states.run_parts.X`.
"""

import math

import pygame
from pygame.math import Vector2

from ..combat.collision import (TELEGRAPH_CORE_DIM, TELEGRAPH_LINE_PX, draw_telegraph_ring,
                               telegraph_blink_on)
from ..config import COLORS, FIXED_DT, FLARE, LAMP, PALETTE, TILE, WAVES
from ..entities.enemies.utilegumadur import STONE_COLOR, STONE_RADIUS
from ..world.floor import Floor, T_FLOOR, T_WALL

# Endurútflutt í run.py (`from .run_parts import *`): öll nöfnin hér voru á
# einingastigi gömlu run.py og eru skilgreind hér að neðan.
__all__ = (
    "TEST_FLOOR_SIZE", "TEST_ROOM", "TEST_PILLARS", "TEST_PILLAR_SIZE", "TEST_BIOME",
    "GATED_ROOM_TYPES", "CRACK_LIGHT_COLOR", "RUNE_STONE_LIGHT_RADIUS",
    "RUNE_STONE_LIGHT_COLOR", "LIGHT_CULL_MARGIN", "DEBUG_OIL_STEP", "FLARE_RING_MS",
    "FLARE_RING_COLOR", "FLARE_RING_WIDTH", "FLARE_LIGHT_STEPS", "FLARE_FLASH_COLOR",
    "FLARE_FLASH_ALPHA", "FLARE_FLASH_MS", "PROJECTILE_LIGHT_COLOR", "BLAST_LIGHT_COLOR",
    "BLAST_LIGHT_STEPS", "BLAST_PARTICLES", "BLAST_PARTICLE_COLORS", "BLAST_TRAUMA_MULT",
    "DEFAULT_WEAPON", "LAMP_EMBER_OFFSET", "BRAZIER_FLAME_OFFSET", "PICKUP_PARTICLE_COLORS",
    "CHEST_PARTICLE_COLORS", "AMBIENT_DRIFT_SPEED", "AMBIENT_DRIFT_DEG", "PARTICLE_SEED_SALT",
    "COMBAT_SEED_SALT", "ELITE_DEATH_COLOR", "HURT_FLASH_ALPHA", "HURT_FLASH_MS",
    "BOSS_PHASE_FLASH_COLOR", "BOSS_PHASE_FLASH_ALPHA", "BOSS_PHASE_FLASH_MS",
    "BOSS_SPAWN_OFFSET_TILES", "BOSS_HALL_WALL_TILES", "INTRO_QUAKE_MS", "BOSS_CARD_MS",
    "DARK_HALL_BOSSES", "DARK_HALL_MULT", "DARK_HALL_FADE_MS", "INTRO_TRAUMA",
    "INTRO_ROCK_MS", "INTRO_ROCK_COUNT", "INTRO_GATE_DUST", "INTRO_SEED_SALT",
    "NO_RUNE_CHOICE_BOSSES", "REWARD_KINDS", "SPAWN_RING_RADIUS", "SHADOW_ID",
    "ZONE_SLOW_REFRESH", "ZONE_CORE_FRACTION", "ZONE_MIST", "ZONE_MIST_DIM",
    "BENCH_ENEMY_IDS", "BENCH_MIN_PLAYER_DIST", "BENCH_IFRAMES_MS", "BENCH_PROJ_RADIUS",
    "BENCH_PROJ_COLOR", "BENCH_PARTICLE_PRESETS", "BENCH_RATE_BURST", "GATE_CLEAR_EPS",
    "DEBUG_SPAWN_COUNT", "DEBUG_SPAWN_ID", "DEBUG_SPAWN_RADIUS_TILES", "_TIMER_EPS_MS",
    "HINT_DASH_WALK_PX", "HINT_PROP_RADIUS_PX", "ambient_drift", "vignette_strength",
    "sight_radius_tiles", "ActiveFlare", "ActiveBlast", "Zone", "apply_zones",
    "SpawnWarnings", "build_test_floor",
)

# ── Prufuherbergi (M1), í tiles ──
TEST_FLOOR_SIZE = (24, 16)
TEST_ROOM = (2, 2, 20, 12)                       # (tx, ty, w, h) innra gólfs
TEST_PILLARS = ((6, 5), (16, 5), (11, 10))       # efri vinstri horn 2 × 2 súlna
TEST_PILLAR_SIZE = 2
TEST_BIOME = "hraun"

GATED_ROOM_TYPES = ("combat", "elite")           # hurðir sem læsast (M4)

# ── Ljós (kafli 15, ljósataflan), ekki í config.py ──
CRACK_LIGHT_COLOR = (150, 70, 20)       # glóandi sprunga
RUNE_STONE_LIGHT_RADIUS = 24            # rúnasteinn: 24 px
RUNE_STONE_LIGHT_COLOR = (40, 150, 100)
LIGHT_CULL_MARGIN = 2 * TILE            # spássía utan sýnar fyrir sprunguljós
DEBUG_OIL_STEP = 10                     # F7: lýsi ±10 (kafli 27)

# ── Blossi (kafli 16, „Blossi“), ekki í config.py ──
FLARE_RING_MS = 120                     # hvítur hringur stækkar í FLARE["radius"] á 120 ms
FLARE_RING_COLOR = (255, 255, 255)
FLARE_RING_WIDTH = 1
FLARE_LIGHT_STEPS = 8                   # ljós Blossa dofnar í 8 þrepum (færri geislamyndir í cache)
FLARE_FLASH_COLOR = (255, 255, 255)     # hvítur blossi yfir skjáinn (lag 7)
FLARE_FLASH_ALPHA = 40
FLARE_FLASH_MS = 120

# ── Ljós og sprengingar skota (kafli 15, ljósataflan; kafli 16), ekki í config.py ──
PROJECTILE_LIGHT_COLOR = (200, 220, 255)    # Ljósör Galdrastafs (radíus: light_radius skotsins)
BLAST_LIGHT_COLOR = (255, 150, 90)          # Glóðarsteinn (radíus blast_radius, light_ms)
BLAST_LIGHT_STEPS = FLARE_LIGHT_STEPS       # dofnar í þrepum eins og Blossaljósið
BLAST_PARTICLES = "death_big"               # agnir sprengingar í appelsínugulum lit
BLAST_PARTICLE_COLORS = ("#F08A3C", "#FFD166")
BLAST_TRAUMA_MULT = 0.5                     # trauma: „Elite deyr“ (hljóðið explosion) × 0.5
DEFAULT_WEAPON = "atgeir"                   # óþekkt vopn í vistun: Atgeir

# ── Agnir (kafli 13 og 16), ekki í config.py ──
LAMP_EMBER_OFFSET = (4, -3)             # lampinn í hendi Sunnu (x speglast með facing)
BRAZIER_FLAME_OFFSET = (0, -7)          # loginn ofan á eldstæðinu
PICKUP_PARTICLE_COLORS = {"oil": "#FFD166", "silver": "#B9BED0"}
CHEST_PARTICLE_COLORS = ("#B9BED0", "#FFD166")   # kista: silfur og lýsi
AMBIENT_DRIFT_SPEED = {"hraun": 12, "is": 20, "hellir": 8}   # px/s (kafli 13, Particles)
AMBIENT_DRIFT_DEG = {"hraun": -90, "is": 45, "hellir": -90}  # upp; snjór á ská niður
PARTICLE_SEED_SALT = 0x5A17             # agnir fá eigið seed út frá seed runsins

# ── Bardagi og loot (kafli 13: eigið Random, ekki kortagerðarinnar) ──
COMBAT_SEED_SALT = 0xC0B7A7             # rng bardaga og loot = Random(floor-seed ^ salt)
ELITE_DEATH_COLOR = "#FFD166"           # death_big: litir sprite-sins og #FFD166 (kafli 16)

# ── Leikmaður meiðist (kafli 16), ekki í config.py ──
HURT_FLASH_ALPHA = 70                   # rauður blossi yfir skjáinn, alpha 70 → 0
HURT_FLASH_MS = 200                     # á 200 ms

# ── Boss (kafli 16), ekki í config.py ──
BOSS_PHASE_FLASH_COLOR = (255, 255, 255)    # hvítur blossi: alpha 120 → 0 á 300 ms
BOSS_PHASE_FLASH_ALPHA = 120
BOSS_PHASE_FLASH_MS = 300

# ── Boss-salur (kafli 12, „Salur“ og „Innkoma“), ekki í config.py ──
BOSS_SPAWN_OFFSET_TILES = 4             # Boss birtist 4 tiles frá miðju, fjær hliðinu
BOSS_HALL_WALL_TILES = 1                # myndavélin læsist við salinn + 1 tile af vegg
INTRO_QUAKE_MS = {"natttroll": (600, 2200)}  # Nátttröllið: 600–2200 ms nötrar salurinn
BOSS_CARD_MS = 1000                     # nafnspjaldið: síðustu 1000 ms innkomunnar
DARK_HALL_BOSSES = ("jolakottur",)      # „Salurinn er dimmur: ambient er helmingað“
DARK_HALL_MULT = 0.5
DARK_HALL_FADE_MS = 800                 # 0–800 ms: „hliðið skellur aftur og ljósið dofnar“
INTRO_TRAUMA = 0.3                      # trauma haldið í 0.3 meðan salurinn nötrar
INTRO_ROCK_MS = 120                     # grjót hrynur á 120 ms fresti
INTRO_ROCK_COUNT = 8                    # agnir (petrify) í hverjum steini
INTRO_GATE_DUST = 12                    # agnir við hliðið þegar það skellur aftur
INTRO_SEED_SALT = 0x1B7A0               # grjóthrun innkomu: eigið Random
NO_RUNE_CHOICE_BOSSES = ("gryla",)      # kafli 12: rúnaval eftir Boss, ekki eftir Grýlu

# ── Bardagaherbergi (kafli 5, mynd 3; kafli 11 og 13) ──
REWARD_KINDS = ("oil", "heart", "silver")   # verðlaun hreinsaðs herbergis: jafnar líkur
SPAWN_RING_RADIUS = TILE // 2 - 1       # rauður viðvörunarhringur á spawn-stað (px)
SHADOW_ID = "skuggabaldur"

# ── Svæði (Kuldaský Skottu, kafli 11), ekki í config.py ──
ZONE_SLOW_REFRESH = 1.5                 # hæging svæðis endurnýjuð í hverju skrefi: 1.5 × dt
ZONE_CORE_FRACTION = 0.5                # fylltur kjarni: hálfur radíus (mynd 10)
ZONE_MIST = ((0.55, 0.30, 0.0, 1100, "s"), (0.45, 0.35, 2.1, 1500, "c"),
             (0.50, 0.40, 4.2, 1300, "s"), (0.35, 0.25, 1.0, 900, "c"))
                                        # (radíus, sveifla × radíus, fasi, lota ms, litur)
ZONE_MIST_DIM = 0.12                    # móðan: litur × 0.12 (ADD-lagið)

# ── Debug (kafli 27) ──
# Álagspróf (--benchmark, kafli 27): tegundirnar níu, jafnt úr hverri
BENCH_ENEMY_IDS = ("draugur", "tilberi", "utilegumadur", "nykur", "skoffin", "skotta",
                   "stufur", "hurdaskellir", "ketkrokur")
BENCH_MIN_PLAYER_DIST = 96              # óvinir ekki nær Sunnu en þetta (px)
BENCH_IFRAMES_MS = 1000.0               # i-frames Sunnu endurnýjuð í hverjum ramma
BENCH_PROJ_RADIUS = STONE_RADIUS        # skotin eru steinar Útilegumanns
BENCH_PROJ_COLOR = STONE_COLOR
BENCH_PARTICLE_PRESETS = ("hit", "crit", "death", "death_big", "dash", "flare", "ember",
                          "brazier", "hurt", "ignite", "petrify", "ambient")
BENCH_RATE_BURST = 10                   # samfelldar forskriftir („10/s“): agnir í skammti
GATE_CLEAR_EPS = 0.25                   # px bil milli hrings Sunnu og lokaðra dyra
DEBUG_SPAWN_COUNT = 150                # F8: 150 draugar (álagspróf)
DEBUG_SPAWN_ID = "draugur"
DEBUG_SPAWN_RADIUS_TILES = 12           # F8 á gangi: innan 12 tiles frá Sunnu

_TIMER_EPS_MS = 1e-6                    # tímamælir undir þessu (ms) telst búinn

# Ábendingar í fyrsta runi (kafli 14)
HINT_DASH_WALK_PX = 100                 # „Bil: Dash“ eftir 100 px göngu samtals
HINT_PROP_RADIUS_PX = 60                # tunna / slökkt eldstæði innan 60 px


def ambient_drift(biome_id):
    """Fastur hraði ambient-agna (kafli 13: neistar upp, snjór á ská, reykur upp)."""
    speed = AMBIENT_DRIFT_SPEED.get(biome_id, 0)
    rad = math.radians(AMBIENT_DRIFT_DEG.get(biome_id, -90))
    return (speed * math.cos(rad), speed * math.sin(rad))


def vignette_strength(oil):
    """Styrkur vignette við lágt lýsi: max(0, (low_oil − oil) / low_oil)."""
    low = LAMP["low_oil"]
    return max(0.0, (low - oil) / low)


def sight_radius_tiles(radius_px):
    """Radíus sjónlínu ljóss í tiles: ceil(r / TILE) + 1."""
    return math.ceil(radius_px / TILE) + 1


class ActiveFlare:
    """Blossi sem lýsir: staður, aldur og sjónlína frá staðnum."""

    def __init__(self, pos, tiles):
        self.pos = Vector2(pos)
        self.tiles = tiles
        self.age_ms = 0.0

    @property
    def fraction(self):
        """Hlutfall sem eftir er af ljósinu (1 → 0 á FLARE["light_ms"])."""
        return max(0.0, 1.0 - self.age_ms / FLARE["light_ms"])

    def draw_emissive(self, surf, cam, alpha):
        if self.age_ms >= FLARE_RING_MS:
            return
        t = self.age_ms / FLARE_RING_MS
        r = max(1, int(round(FLARE["radius"] * t)))
        f = 1.0 - t
        color = tuple(int(c * f) for c in FLARE_RING_COLOR)
        center = (round(self.pos.x - cam[0]), round(self.pos.y - cam[1]))
        pygame.draw.circle(surf, color, center, r, FLARE_RING_WIDTH)


class ActiveBlast:
    """Sprenging (Glóðarsteinn) sem lýsir: staður, radíus, líftími og sjónlína."""

    def __init__(self, pos, radius, ms, tiles=None):
        self.pos = Vector2(pos)
        self.radius = float(radius)
        self.ms = float(ms)
        self.tiles = tiles
        self.age_ms = 0.0

    @property
    def fraction(self):
        """Hlutfall sem eftir er af ljósinu (1 → 0 á ms)."""
        if self.ms <= 0:
            return 0.0
        return max(0.0, 1.0 - self.age_ms / self.ms)

    @property
    def alive(self):
        return self.age_ms < self.ms - _TIMER_EPS_MS


class Zone:
    """Svæði á gólfinu (t.d. Kuldaský Skottu): lifir í ms (leikjatími). Meðan miðja
    Sunnu er inni dregur það `drain` lýsi á sekúndu og hægir göngu um `slow`."""

    _mist_cache = {}

    def __init__(self, kind, pos, radius, ms, drain=0.0, slow=0.0, source=None):
        self.kind = kind
        self.pos = Vector2(pos)
        self.radius = float(radius)
        self.ms = float(ms)
        self.drain = float(drain)
        self.slow = float(slow)
        self.source = source
        self.age_ms = 0.0

    @property
    def alive(self):
        return self.age_ms < self.ms - _TIMER_EPS_MS

    def contains(self, pos):
        return (Vector2(pos) - self.pos).length_squared() <= self.radius * self.radius

    def update(self, dt):
        self.age_ms += dt * 1000.0

    @classmethod
    def _mist(cls, r, key):
        sk = (r, key)
        img = cls._mist_cache.get(sk)
        if img is None:
            c = pygame.Color(PALETTE[key])
            color = tuple(int(v * ZONE_MIST_DIM) for v in c[:3])
            img = pygame.Surface((2 * r + 1, 2 * r + 1))
            img.fill((0, 0, 0))
            pygame.draw.circle(img, color, (r, r), r)
            cls._mist_cache[sk] = img
        return img

    def draw_emissive(self, surf, cam, alpha=None):
        if not self.alive:
            return
        cx, cy = self.pos.x - cam[0], self.pos.y - cam[1]
        t = self.age_ms
        for rf, sway, phase, period, key in ZONE_MIST:
            r = max(1, round(self.radius * rf))
            a = phase + 2.0 * math.pi * t / period
            ox = math.cos(a) * self.radius * sway
            oy = math.sin(a * 0.7) * self.radius * sway
            surf.blit(self._mist(r, key), (round(cx + ox - r), round(cy + oy - r)),
                      special_flags=pygame.BLEND_RGB_ADD)
        color = pygame.Color(COLORS["danger"])
        core = pygame.Color(*(int(c * TELEGRAPH_CORE_DIM) for c in color[:3]))
        center = (round(cx), round(cy))
        pygame.draw.circle(surf, core, center, max(1, round(self.radius * ZONE_CORE_FRACTION)))
        pygame.draw.circle(surf, color, center, max(1, round(self.radius)), TELEGRAPH_LINE_PX)


def apply_zones(zones, player, dt):
    """Áhrif svæða á Sunnu (miðja hennar inni): sterkasta drain og sterkasta hæging
    gilda (mörg ský leggjast ekki saman). Skilar True ef hún er í svæði."""
    if player is None or getattr(player, "dead", False) or not zones:
        return False
    drain = slow = 0.0
    inside = False
    for z in zones:
        if z.alive and z.contains(player.pos):
            inside = True
            drain = max(drain, z.drain)
            slow = max(slow, z.slow)
    if not inside:
        return False
    lantern = player.lantern
    if drain > 0 and lantern.oil > 0:
        lantern.spend(min(lantern.oil, drain * dt), "cloud")
    if slow > 0:
        player.slow(slow, max(dt, FIXED_DT) * 1000.0 * ZONE_SLOW_REFRESH)
    return True


class SpawnWarnings:
    """Emissive-lagið: rauður hringur (útlína) á hverjum stað í director.pending.

    Blikkar TIMING["telegraph_blink_hz"] sinnum á sekúndu eins og önnur telegraphs
    og sést aðeins ef staðurinn er í sjónlínu Sunnu (kafli 8)."""

    def __init__(self, run):
        self.run = run

    def draw_emissive(self, surf, cam, alpha=None):
        run = self.run
        pending = run.director.pending
        if not pending:
            return
        total = float(WAVES["telegraph_ms"])
        color = pygame.Color(COLORS["danger"])
        check = not run.see_all and run.floor is not None
        for _, pos, ms_left, _ in pending:
            if check and run.floor.tile_at(pos) not in run.visible:
                continue
            elapsed = max(0.0, total - ms_left)
            if not telegraph_blink_on(elapsed):         # ── V19 ── blikk af: stöðugt
                continue
            center = (round(pos.x - cam[0]), round(pos.y - cam[1]))
            # ── V19 (J) ── stíll viðvarana (Skýrari viðvaranir: 2 px og hvít innri lína)
            draw_telegraph_ring(surf, color, center, SPAWN_RING_RADIUS)


def build_test_floor():
    floor = Floor(*TEST_FLOOR_SIZE)
    floor.fill_rect(*TEST_ROOM, T_FLOOR)
    for tx, ty in TEST_PILLARS:
        floor.fill_rect(tx, ty, TEST_PILLAR_SIZE, TEST_PILLAR_SIZE, T_WALL)
    return floor

