"""RunState: runið sjálft (kafli 21 og 22).

M2: alvöru hæð úr seed (FloorGenerator), sjónlína (Fov), FlowField,
Props (hlið, hurðir og stigi), minimap, Tab-kort og F6 (debug).
M3: lampi (Lantern), LightMap (ljós og sjónlínumaski), EventBus og F7 (debug);
eldstæði (Brazier), tunnur (Barrel), pickups, agnir (ParticleSystem) og Blossi.
M4: CollisionSystem, óvinir (spawn_enemy, spawn_queue), skot úr ObjectPool og
árásarform óvina; rng bardaga og loot. Vopn Sunnu (Weapon), DamageNumbers,
hit stop og slow motion (time_scale), game feel úr FEEL og glóandi sprungur.
Bardagaherbergi (WaveDirector, læstar hurðir, innsigli og hlið Boss-salar),
Skuggabaldur án lýsis, verur sofa utan herbergis Sunnu, dauði og
GameOverState; F5 og F8 (debug).
M5: rúnir (RuneManager í ctx.rune_manager): take_rune(id), stat(name, base) og
reveal_map (rúnin Vegvísir). Sérherbergin: Chest, RuneStone og Npc (Huldukonan);
open_rune_choice (RuneChoiceState), MerchantState og F9 (debug).
M6: Boss-salurinn (kafli 12): hliðið skellur aftur, myndavélin læsist, innkoma
með nafnspjaldi (sleppt með Bili ef meta.intro_seen), tunna á HALL_BARREL_S
fresti, sjónlína yfir allan salinn; eftir sigur opnast hliðið, stiginn birtist
og rúnaval opnast. F10 (debug) og F5 sem hreinsar fyrst (líka notað af smoke).
M7: Jólakötturinn í sal 2. hæðar; dimmur salur (ambient helmingað meðan hann lifir).
Grýla í sal 3. hæðar (hall_braziers fyrir Myrkrið); eftir dauða hennar endar runið
(_finish_run_victory → VictoryState) í stað rúnavals og stiga. `biome_index` í enter
er upphafshæðin (1–3; aðeins smoke og próf nota annað en 1).
M8: stat(name, base) tekur flíkur Ömmu (afrit úr game.meta í enter) fyrst og rúnir
ofan á; Sunna byrjar með meta.start_max_hp() og ctx.weapon = meta.selected_weapon.
Innkomur sem má sleppa eru í meta (vistast). abandon(): run_ended("abandoned").

`test_room=True` heldur prufuherbergi M1: Floor(24, 16) með 20 × 12 tiles af
gólfi í (2, 2)–(21, 13), 2 tiles af vegg allt í kring og þremur 2 × 2
súlum; engin þoka, ekkert minimap og enginn stigi.

v3 · V02: `enter` opnar EventScope á game.events og `exit` lokar honum, svo ekkert sem
gerðist áskrifandi í runinu (t.d. Boss sem dó ekki) heldur RunState á lífi;
`gc.collect()` í lok `exit` og `load_floor` (aðeins í glugga og smoke). Varðhundurinn
(world/watchdog.py) leysir bardaga sem geta ekki klárast.
"""

import gc
import math
import random

import pygame
from pygame.math import Vector2

from .. import config, strings
from ..addons import AddonHost
from ..combat.collision import CollisionSystem, circle_hits_wall
from ..combat.weapons import WEAPON_CLASSES
from ..combat.collision import TELEGRAPH_CORE_DIM, TELEGRAPH_LINE_PX
from ..config import (COLORS, ELITE, ENEMIES, FEEL, FIXED_DT, FLARE, HALL_BARREL_S, LAMP,
                      PALETTE, PARTICLES, PLAYER, POOLS, RUNE_OFFERS, SILVER, SLOWMO,
                      SCALE, SOFTLIGHT, TILE, TIMING, UI, VIEW, WAVES, WINDOW, WORLD)
from ..core.camera import Camera
from ..core.input import BUFFERED_ACTIONS
from ..core.pool import ObjectPool
from ..core.rng import mix_seed
from ..entities.bosses import BOSS_CLASSES
from ..entities.enemies import ENEMY_CLASSES
from ..entities.enemies.base import HEART_HP
from ..entities.enemies.utilegumadur import STONE_COLOR, STONE_RADIUS
from ..entities.pickup import Pickup
from ..entities.player import Player
from ..entities.projectile import Projectile
from ..entities.props import Barrel, Brazier, Chest, Gate, Npc, RuneStone, Stairs
from ..render.fx import DamageNumbers, PostFX, low_hp
from ..render.lighting import LightMap
from ..render.particles import ParticleSystem
from ..runes.manager import RuneManager
from ..ui import layout
from ..ui.hud import HUD
from ..ui.minimap import Minimap
from ..ui.widgets import draw_text
from ..world.biome import BIOME_ORDER, Biome
from ..world.confinement import ConfinementNet
from ..world.floor import Floor, T_CRACK, T_FLOOR, T_WALL
from ..world.flow import FlowField
from ..world.fov import Fov
from ..world.generator import FloorGenerator
from ..world.run_context import SEALS_REQUIRED, RunContext
from ..world.spawner import WaveDirector
from ..world.watchdog import FightWatchdog
from .base import GameState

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
        half_period = 1000.0 / (2 * TIMING["telegraph_blink_hz"])
        total = float(WAVES["telegraph_ms"])
        color = pygame.Color(COLORS["danger"])
        check = not run.see_all and run.floor is not None
        for _, pos, ms_left, _ in pending:
            if check and run.floor.tile_at(pos) not in run.visible:
                continue
            elapsed = max(0.0, total - ms_left)
            if int(elapsed // half_period) % 2:
                continue
            center = (round(pos.x - cam[0]), round(pos.y - cam[1]))
            pygame.draw.circle(surf, color, center, SPAWN_RING_RADIUS, TELEGRAPH_LINE_PX)


def build_test_floor():
    floor = Floor(*TEST_FLOOR_SIZE)
    floor.fill_rect(*TEST_ROOM, T_FLOOR)
    for tx, ty in TEST_PILLARS:
        floor.fill_rect(tx, ty, TEST_PILLAR_SIZE, TEST_PILLAR_SIZE, T_WALL)
    return floor


class RunState(GameState):
    def __init__(self, game=None):
        super().__init__(game)
        self.ctx = RunContext(WORLD["fallback_seed"])
        self.floor = None
        self.player = None
        self.camera = None
        self.entities = []
        self.props = []
        self.visible = set()
        self.flow = FlowField()
        self.minimap = None
        self.reveal_all = False
        self.reveal_map = False         # rúnin Vegvísir: kortið sýnir öll herbergi
        self.test_room = False
        self.seed = WORLD["fallback_seed"]
        self._last_tile = None
        self._sight_tile = None         # P30: tile síðustu sjónlínu (stökk = engin dofnun)
        self._sight_px = None           # P30: sjónradíus í px fyrir dofnun með fjarlægð
        self._pending_next_floor = False
        self._pending_victory = False
        self.lightmap = None
        self.hud = None
        self.fx = PostFX()
        self._cracks = []               # miðjur T_CRACK-tiles hæðarinnar (heims-px)
        self.braziers = []
        self.barrels = []
        self.rune_stones = []
        self.pickups = []
        self.merchant_rune = None       # rúnin sem Huldukonan selur á þessari hæð
        self.merchant_sold = False
        self.particles = ParticleSystem()
        self.flares = []                # ActiveFlare sem lýsa
        self.blasts = []                # ActiveBlast (sprengingar Glóðarsteins) sem lýsa
        self.collision = CollisionSystem(None)
        self.enemies = []
        self.spawn_queue = []
        self.boss = None                # Boss sem spawn_boss bjó til (M6)
        self.zones = []                 # Zone (Kuldaský o.fl., M7); fylgja ekki milli hæða
        self.rng = random.Random(0)
        self.projectiles = ObjectPool(Projectile, POOLS["projectiles"])
        self.damage_numbers = DamageNumbers(game.assets if game is not None else None)
        self.hit_stop_ms = 0.0          # hit stop: leikjahlutinn frosinn (óskalaður tími)
        self.slowmo_scale = 1.0
        self.slowmo_ms = 0.0            # slow motion: tími eftir
        self._crack_ms = 0.0            # samfelldur tími Sunnu á glóandi sprungu
        # Bardagaherbergi
        self.director = WaveDirector(self)
        self.spawn_warnings = SpawnWarnings(self)
        self.room = None                # herbergið sem Sunna er í (None á gangi)
        self.room_gates = {}            # room.index -> [Gate] (combat og elite)
        self.boss_gates = []
        self._room_tile = None
        self._lock_room = None          # herbergi sem læsist eftir door_lock_ms
        self._lock_ms = 0.0
        self._fight_room = None
        self._fight_budget = 0
        # Skuggabaldur og dauði
        self.shadow = None
        self._shadow_ms = None          # ms án lýsis (None = ekki talið)
        self._death_ms = None           # ms frá dauða Sunnu (None = lifandi)
        self._death_summary = None
        self._pending_game_over = False
        self._ended_sent = False        # run_ended sent fyrir runið (dauði, sigur, abandon)
        self.garments = None            # GarmentStats: afrit af flíkunum í byrjun runs (M8)
        # Boss-salur (M6)
        self._intro_skippable = False   # Bil sleppir innkomunni (Bossinn hefur sést áður)
        self._intro_rock_ms = 0.0
        self._intro_rng = random.Random(0)
        self._hall_barrel_ms = 0.0      # tími án tunnu í salnum meðan bardaginn stendur
        self._card_band = None
        # Ábendingar (kafli 14)
        self._walked_px = 0.0           # gengið samtals í runinu („Bil: Dash“)
        self._fights_begun = 0          # bardagar sem hafa hafist í runinu
        # Álagspróf (--benchmark, kafli 27): Boss-bardaginn hefst ekki, Sunna ósæranleg
        self.benchmark = False
        self._bench = None              # (óvinir, skot, agnir) sem fyllt er upp í
        self._bench_tiles = []          # heims-px staðir í salnum fyrir óvini
        self._bench_area = None         # (x0, y0, x1, y1) innra gólf salarins í px
        # Viðbætur (áfangi 2, POLISH.md kafli 2): tómur host þar til enter býr til
        # hinn rétta; floor_image er afrit gólfmyndarinnar sem viðbætur baka á.
        self.addons = AddonHost(self, classes=())
        self.floor_image = None
        self._floor_image_of = None     # hæðin sem floor_image á við
        self._defer_floor_hooks = False
        # v3 · V02: áskriftir runsins (EventScope) og varðhundurinn
        self._event_scope = None
        self.watchdog = FightWatchdog(self)
        # ── V01 ── herbergisreglan: öryggisnet bardagaherbergja; krókur varðhundsins
        self.confinement = ConfinementNet(self)
        self.watchdog.relocate = self.confinement.relocate

    # ── time_s fylgir ctx.time_s ──────────────────
    @property
    def time_s(self):
        return self.ctx.time_s

    @time_s.setter
    def time_s(self, value):
        self.ctx.time_s = value

    # ── Líftími ───────────────────────────────────
    def enter(self, seed=None, test_room=False, biome_index=1, weapon=None,
              addon_classes=None, **kwargs):
        """`addon_classes` (aðeins próf): viðbótaklasar í stað discover()/select()."""
        if self.game is not None:
            # v3 · V02: allt sem gerist áskrifandi í runinu lendir í scope runsins
            # (sé runið opnað aftur án exit er gamla scope-inu lokað fyrst).
            old_scope = getattr(self, "_event_scope", None)
            if old_scope is not None:
                old_scope.close()
            self._event_scope = self.game.events.scope()
        seed = WORLD["fallback_seed"] if seed is None else int(seed)
        self.addons = AddonHost(self, classes=())
        meta = getattr(self.game, "meta", None)
        self.garments = meta.snapshot() if meta is not None else None
        self.ctx = RunContext(seed, rune_manager=RuneManager(self, self._bus))
        if meta is not None:
            self.ctx.weapon = meta.selected_weapon      # vopnið úr vopnakistunni (vistun)
        if weapon is not None:                          # aðeins smoke og próf
            self.ctx.weapon = weapon
        if self.ctx.weapon not in WEAPON_CLASSES:       # skemmd vistun: Atgeir
            self.ctx.weapon = DEFAULT_WEAPON
        biome_index = int(biome_index)
        if not 1 <= biome_index <= len(BIOME_ORDER):
            raise ValueError(f"biome_index {biome_index}")
        self.ctx.biome_index = biome_index
        self.seed = self.ctx.seed
        self.test_room = bool(test_room)
        self.reveal_all = False
        self.reveal_map = False
        self.player = None              # ný Sunna í nýju runi
        self._pending_next_floor = False
        self._pending_victory = False
        self.lightmap = LightMap()
        self.particles = ParticleSystem(seed=self.seed ^ PARTICLE_SEED_SALT)
        self.fx = PostFX()
        self._death_ms = None
        self._death_summary = None
        self._pending_game_over = False
        self._ended_sent = False
        if self.game is not None:
            self.minimap = Minimap(self.game.assets)
            if self.hud is not None:
                self.hud.close()
            self.hud = HUD(self.game.assets, self.game.events, self.minimap)
            self._subscribe(self.game.events)
            self.game.events.emit("run_started", weapon=self.ctx.weapon, seed=self.seed)
        self._walked_px = 0.0
        self._fights_begun = 0
        self._defer_floor_hooks = True      # fyrsta hæðin: krókarnir eftir on_enter
        try:
            if self.test_room:
                self._load_test_room()
            else:
                self.load_floor()
        finally:
            self._defer_floor_hooks = False
        self._hint("move")
        # Viðbætur síðast: allt annað er komið; svo fyrsta hæðin (bake_floor, on_floor).
        self.addons = AddonHost(self, classes=addon_classes)
        self.addons.on_enter()
        if self.addons.addons:
            self._apply_rune_stats()        # lampinn fær modify_stat viðbótanna strax
        self._floor_hooks()

    def exit(self):
        self.addons.on_exit()
        self.ctx.rune_manager.clear()
        if self.hud is not None:
            self.hud.close()
        scope = getattr(self, "_event_scope", None)
        if scope is not None:           # v3 · V02: allar áskriftir runsins fara
            scope.close()
            self._event_scope = None
        if self.game is not None:
            self.game.events.unsubscribe_owner(self)
            self.game.events.clear()
        self._collect_garbage()

    def _collect_garbage(self):
        """v3 · V02: gc.collect() í lok exit og load_floor (fade felur tímann), aðeins í
        glugga og smoke; próf án glugga borga það ekki."""
        game = self.game
        if game is None:
            return
        if not getattr(game, "headless", True) or getattr(game, "smoke", False):
            gc.collect()

    def _subscribe(self, bus):
        bus.unsubscribe_owner(self)
        bus.subscribe("flare_used", self._on_flare_used, owner=self)
        bus.subscribe("brazier_changed", self._on_brazier_changed, owner=self)
        bus.subscribe("dash_used", self._on_dash_used, owner=self)
        bus.subscribe("barrel_opened", self._on_barrel_opened, owner=self)
        bus.subscribe("chest_opened", self._on_chest_opened, owner=self)
        bus.subscribe("pickup_taken", self._on_pickup_taken, owner=self)
        bus.subscribe("oil_changed", self._on_oil_changed, owner=self)
        bus.subscribe("player_hit", self._on_player_hit, owner=self)
        bus.subscribe("hp_changed", self._on_hp_fx, owner=self)
        bus.subscribe("enemy_killed", self._on_enemy_killed, owner=self)
        bus.subscribe("damage_dealt", self._on_damage_dealt, owner=self)
        bus.subscribe("oil_empty", self._on_oil_empty, owner=self)
        bus.subscribe("player_died", self._on_player_died, owner=self)
        bus.subscribe("boss_phase", self._on_boss_phase, owner=self)
        bus.subscribe("boss_defeated", self._on_boss_defeated, owner=self)
        bus.subscribe("daybreak", self._on_daybreak, owner=self)
        bus.subscribe("projectile_exploded", self._on_projectile_exploded, owner=self)
        bus.subscribe("settings_changed", self._on_settings_changed, owner=self)
        self.watchdog.bind(bus)             # v3 · V02: framvinda bardaga

    @property
    def _bus(self):
        return self.game.events if self.game is not None else None

    @property
    def bus(self):
        """EventBus fyrir óvini (heimsviðmótið), eða None."""
        return self._bus

    @property
    def biome(self):
        """Biome hæðarinnar (ctx.biome; heimsviðmót viðbóta)."""
        return self.ctx.biome

    @property
    def map_reveal(self):
        """Minimap, Tab-kort og kort pásunnar sýna öll herbergi (F6 eða Vegvísir)."""
        return self.reveal_all or self.reveal_map

    # ── Rúnir (kafli 10) ──────────────────────────
    def base_stat(self, name, base):
        """Flíkur Ömmu fyrst, rúnir runsins ofan á og svo viðbætur (án vopnsins;
        Player.stat notar þetta)."""
        if self.garments is not None:
            base = self.garments.stat(name, base)
        base = self.ctx.rune_manager.stat(name, base)
        return self.addons.modify_stat(name, base)      # viðbætur síðast (áfangi 2)

    def stat(self, name, base):
        """Breytt tala (heimsviðmótið): flíkur, rúnir og svo passive vopnsins
        (gegnum Player.stat); án Sunnu aðeins flíkur og rúnir."""
        if self.player is not None:
            return self.player.stat(name, base)
        return self.base_stat(name, base)

    def take_rune(self, rune_id):
        """Tekur rúnina (RuneManager.take) og uppfærir það sem les tölur hennar."""
        rune = self.ctx.rune_manager.take(rune_id)
        self._apply_rune_stats()
        return rune

    def _apply_rune_stats(self):
        """Lampinn og kostnaður sérárásar (HUD) eftir rúnum: þegar rún er tekin og í
        byrjun hæðar, ekki í hverjum ramma."""
        player = self.player
        if player is None:
            return
        lantern = player.lantern
        lantern.drain_mult = self.stat("drain_mult", 1.0)
        lantern.light_mult = self.stat("light_mult", 1.0)
        weapon = player.weapon
        if weapon is not None and hasattr(weapon, "special_cost"):
            self._emit("special_cost_changed", cost=weapon.special_cost())

    @property
    def see_all(self):
        """Prufuherbergi og F6: engin sjónlína, allt sést."""
        return self.test_room or self.reveal_all

    def _seed_rng(self):
        self.rng = random.Random(mix_seed(self.ctx.seed, self.ctx.biome_index)
                                 ^ COMBAT_SEED_SALT)

    def _reset_floor_objects(self):
        self.braziers = []
        self.barrels = []
        self.rune_stones = []
        self.merchant_rune = None
        self.merchant_sold = False
        self.pickups = []
        self.flares = []
        self.blasts = []
        self.particles.clear()
        self.collision = CollisionSystem(self.floor, self._bus)
        self.enemies = []
        self.spawn_queue = []
        self.boss = None
        self.zones = []
        self.projectiles = ObjectPool(Projectile, POOLS["projectiles"])
        self.damage_numbers.clear()
        self.hit_stop_ms = 0.0
        self.slowmo_scale = 1.0
        self.slowmo_ms = 0.0
        self._crack_ms = 0.0
        self._seed_rng()
        self.director.reset()
        self.room = None
        self._room_tile = None
        self._lock_room = None
        self._lock_ms = 0.0
        self._fight_room = None
        self._fight_budget = 0
        self.shadow = None              # Skuggabaldur fylgir ekki milli hæða
        self._shadow_ms = None
        self.ctx.boss_fight = False
        self._intro_skippable = False
        self._intro_rock_ms = 0.0
        self._intro_rng = random.Random(mix_seed(self.ctx.seed, self.ctx.biome_index)
                                        ^ INTRO_SEED_SALT)
        self._hall_barrel_ms = 0.0
        self.watchdog.reset()               # v3 · V02: ný hæð
        self.confinement.reset()            # v3 · V01: ný hæð

    def _start_player(self, pos):
        """Sunna er búin til einu sinni í runi (fyrsta hæð); á næstu hæðum fylgir sami
        hlutur með líf, lampa, vopn og cooldowns (Player.place)."""
        if self.player is None:
            bus = self.game.events if self.game is not None else None
            self.player = Player(Vector2(pos), self.floor, bus=bus)
            cls = WEAPON_CLASSES.get(self.ctx.weapon, WEAPON_CLASSES[DEFAULT_WEAPON])
            self.player.equip(cls(self.player, self))
            self.player.stat_source = self     # flíkur og rúnir (RunState.stat)
            if self.garments is not None:
                self.player.max_hp = self.player.hp = self.garments.start_max_hp()
        else:
            self.player.place(pos, self.floor)
        self._apply_rune_stats()
        self.camera = Camera()
        self.camera.shake_scale = self._setting("screen_shake", 1.0)   # kafli 16
        self.camera.set_bounds(self.floor.w * TILE, self.floor.h * TILE)
        self.camera.follow(self.player.pos)
        self.camera.snap()

    def _setting(self, key, default):
        """Stilling úr vistuninni (game.settings), eða default ef enginn Game fylgir."""
        settings = getattr(self.game, "settings", None)
        if not isinstance(settings, dict) or key not in settings:
            return default
        return settings[key]

    def _on_settings_changed(self, settings=None, **_):
        if settings and self.camera is not None and "screen_shake" in settings:
            self.camera.shake_scale = float(settings["screen_shake"])

    def _reset_hud(self):
        """Byrjun hæðar: HUD fær upphafsgildin og vignette fylgir lýsinu."""
        player = self.player
        oil = player.lantern.oil
        self.fx.set_vignette(vignette_strength(oil))
        self.fx.set_low_hp(low_hp(player.hp))
        if self.hud is not None:
            self.hud.reset(player.hp, player.max_hp, oil, self.ctx.silver,
                           self.ctx.biome_index, self.ctx.biome.name,
                           weapon=self._weapon_id(), runes=self.ctx.runes)

    def _weapon_id(self):
        weapon = self.player.weapon if self.player is not None else None
        wid = getattr(weapon, "weapon_id", None)
        return wid if wid in WEAPON_CLASSES else DEFAULT_WEAPON

    def _clear_buffer(self):
        if self.game is not None:
            for action in BUFFERED_ACTIONS:
                self.game.input.consume(action)

    def _load_test_room(self):
        self.floor = build_test_floor()
        self._cracks = []
        if self.lightmap is not None:
            self.lightmap.clear_visibility()
        if self.game is not None:
            self.game.assets.floor_surface(self.floor, Biome.get(TEST_BIOME))
        self._reset_floor_objects()
        rx, ry, rw, rh = TEST_ROOM
        self._start_player(((rx + rw / 2) * TILE, (ry + rh / 2) * TILE))
        self.props = []
        self.room_gates = {}
        self.boss_gates = []
        self.entities = [self.player]
        self.visible = set()
        self._last_tile = None
        self._collect_lights()
        self._reset_hud()
        self._clear_buffer()
        self._floor_hooks()

    def load_floor(self):
        """Býr til hæð ctx.biome_index og allt sem henni fylgir."""
        ctx = self.ctx
        floor = FloorGenerator().generate(ctx.seed, ctx.biome_index)
        self.floor = floor
        self._cracks = [((tx + 0.5) * TILE, (ty + 0.5) * TILE)
                        for ty, row in enumerate(floor.tiles)
                        for tx, tile in enumerate(row) if tile == T_CRACK]
        if self.lightmap is not None:
            self.lightmap.clear_visibility()
        if self.game is not None:
            self.game.assets.floor_surface(floor, ctx.biome)
        self._start_player(floor.start_room.center_px())
        self.player.lantern.dim = 1.0       # Myrkur Grýlu fylgir ekki milli hæða
        self.player.lantern.clear_dims()    # væl Útburðar (áfangi 2, P17) ekki heldur

        # Props: hlið Boss-salar (lokað þar til öll innsigli eru brotin), hurðir
        # bardagaherbergja (opnar þar til Sunna gengur inn) og stigi.
        props = []
        boss = floor.boss_room
        self.boss_gates = []
        if boss is not None:
            for door in boss.doors:
                gate = Gate(floor, door, kind="gate", closed=True)
                self.boss_gates.append(gate)
                props.append(gate)
        self.room_gates = {}
        done = set()
        for room in floor.rooms:
            if room.type not in GATED_ROOM_TYPES:
                continue
            gates = self.room_gates.setdefault(room.index, [])
            for door in room.doors:
                key = frozenset(door)
                if key in done:
                    continue
                done.add(key)
                gate = Gate(floor, door, kind="door")
                gates.append(gate)
                props.append(gate)

        # Eldstæði (kveikt í byrjunarherbergi ef biome.prelit) og tunnur.
        self._reset_floor_objects()
        if self.player.lantern.empty and not self.player.dead:
            self._shadow_ms = 0.0       # lýsið enn 0: 8 s niðurtalningin byrjar aftur
        bus = self._bus
        prelit = bool(ctx.biome.prelit)
        for room in floor.rooms:
            lit = prelit and room is floor.start_room
            for tx, ty in room.braziers:
                self.braziers.append(Brazier(((tx + 0.5) * TILE, (ty + 0.5) * TILE),
                                             floor, bus=bus, lit=lit))
        for tx, ty in floor.barrels:
            self.barrels.append(Barrel(((tx + 0.5) * TILE, (ty + 0.5) * TILE), bus=bus))
        props.extend(self.braziers)
        props.extend(self.barrels)
        props.extend(self._special_props(floor))
        self.props = props
        self.entities = [self.player] + props

        self.visible = set()
        self.reveal_all = self.reveal_all and config.DEBUG
        self._last_tile = None
        self._update_sight()
        self._collect_lights()
        self._reset_hud()
        self._clear_buffer()
        if self._bus is not None:
            self._bus.emit("floor_entered", biome=ctx.biome.id)
        self._floor_hooks()
        self._collect_garbage()             # v3 · V02: gamla hæðin fer (undir fade)

    def _floor_hooks(self):
        """Lok hæðar (load_floor og prufuherbergið): nýtt afrit gólfmyndarinnar í
        floor_image, svo bake_floor(floor_image) og on_floor(). floor.surface er óbreytt.
        Í enter bíða krókarnir þar til viðbæturnar eru komnar."""
        if self._defer_floor_hooks:
            return
        floor = self.floor
        surface = floor.surface if floor is not None else None
        self.floor_image = surface.copy() if surface is not None else None
        self._floor_image_of = floor
        if self.floor_image is not None:
            self.addons.bake_floor(self.floor_image)
        self.addons.on_floor()

    def _special_props(self, floor):
        """Kista, rúnasteinn og Huldukonan, hvert í miðju síns herbergis (kafli 13)."""
        out = []
        for room in floor.rooms:
            pos = room.center_px()
            if room.type == "chest":
                out.append(Chest(pos, bus=self._bus, rng=self.rng))
            elif room.type == "rune":
                stone = RuneStone(pos, on_use=self._use_rune_stone)
                self.rune_stones.append(stone)
                out.append(stone)
            elif room.type == "merchant":
                out.append(Npc(pos, kind="merchant", on_use=self._use_merchant))
        return out

    # ── Rúnaval og Huldukonan (kafli 10, 14 og 21) ──
    def can_open_overlay(self):
        """Yfirlag opnast ekki meðan Sunna er dauð eða annað yfirlag er efst."""
        if self.game is None or self.game.stack.top is not self:
            return False
        return self._death_ms is None and not (self.player is not None and self.player.dead)

    def open_rune_choice(self, count, source="rune_stone", can_skip=True, on_done=None,
                         offer=None):
        """RuneChoiceState með `count` rúnum úr ctx.rune_manager.offer (eða `offer`).

        Skilar tilboðinu sem var sýnt, eða None ef ekkert opnaðist (tómt tilboð,
        Sunna dauð eða annað yfirlag efst)."""
        if not self.can_open_overlay():
            return None
        if offer is None:
            offer = self.ctx.rune_manager.offer(count, self.rng)
        offer = list(offer)
        if not offer:
            return None
        from .rune_choice import RuneChoiceState
        self.game.stack.push(RuneChoiceState(self.game), run=self, offer=offer,
                             can_skip=can_skip, on_done=on_done)
        return offer

    def _use_rune_stone(self, stone):
        """Sama tilboð þar til rún er valin; rúnir sem fengust annars staðar á meðan
        detta úr því (og nýtt er dregið ef ekkert er eftir)."""
        manager = self.ctx.rune_manager
        offer = [r for r in (stone.offer or ()) if not manager.has(r)] or None

        def done(rune_id):
            if rune_id is not None:
                stone.used = True
                stone.offer = None

        shown = self.open_rune_choice(RUNE_OFFERS["rune_stone"], "rune_stone",
                                      on_done=done, offer=offer)
        if shown is not None:
            stone.offer = shown

    def _use_merchant(self, npc=None):
        """MerchantState; rúnin er dregin einu sinni á hæð (ný ef Sunna á hana þegar)."""
        if not self.can_open_overlay():
            return
        manager = self.ctx.rune_manager
        if not self.merchant_sold and (self.merchant_rune is None
                                       or manager.has(self.merchant_rune)):
            offer = manager.offer(RUNE_OFFERS["merchant"], self.rng)
            self.merchant_rune = offer[0] if offer else None
        from .merchant import MerchantState
        self.game.stack.push(MerchantState(self.game), run=self)

    def next_floor(self):
        """Stiginn: skipt um hæð í lok update (aldrei í miðri uppfærslu)."""
        self._pending_next_floor = True

    def _do_next_floor(self):
        self._pending_next_floor = False
        if self.ctx.next_biome():
            self.game.fade(TIMING["stair_fade_ms"])
            self.load_floor()
        else:
            self._finish_run_victory()

    def _finish_run_victory(self):
        """Runið er unnið (Grýla dauð): VictoryState með yfirliti runsins."""
        self._pending_victory = False
        self._ended_sent = True         # VictoryState sendir run_ended
        from .victory import VictoryState
        summary = self.summary(result="victory")
        self.game.fade()
        self.game.stack.switch(VictoryState(self.game), summary=summary)

    def spawn_pickup(self, kind, pos, amount):
        """Nýr pickup sem sogast að Sunnu; mest POOLS["pickups"] (elsti hverfur)."""
        while len(self.pickups) >= POOLS["pickups"]:
            oldest = self.pickups.pop(0)
            oldest.alive = False
            if oldest in self.entities:
                self.entities.remove(oldest)
        pickup = Pickup(kind, pos, amount, target=self.player, bus=self._bus)
        self.pickups.append(pickup)
        self.entities.append(pickup)
        return pickup

    def spawn_enemy(self, enemy_id, pos, elite=False):
        """Ný vera í spawn_queue; fer í enemies (og entities) í lok skrefs (kafli 24)."""
        enemy = ENEMY_CLASSES[enemy_id](self, Vector2(pos), biome_index=self.ctx.biome_index,
                                        elite=elite)
        self.spawn_queue.append(enemy)
        return enemy

    def spawn_boss(self, boss_id, pos):
        """Boss úr BOSS_CLASSES í spawn_queue (eins og óvinir); sefur aldrei og byrjar
        á innkomunni (kafli 12)."""
        boss = BOSS_CLASSES[boss_id](self, Vector2(pos))
        self.spawn_queue.append(boss)
        self.boss = boss
        boss.play_intro()
        return boss

    def _flush_spawn_queue(self):
        if not self.spawn_queue:
            return
        queue, self.spawn_queue = self.spawn_queue, []
        for enemy in queue:
            if enemy.alive:
                self.enemies.append(enemy)
                self.entities.append(enemy)

    def add_zone(self, kind, pos, radius, ms, drain=0.0, slow=0.0, source=None):
        """Nýtt svæði á gólfinu (heimsviðmótið, t.d. Kuldaský Skottu)."""
        zone = Zone(kind, pos, radius, ms, drain=drain, slow=slow, source=source)
        self.zones.append(zone)
        return zone

    def _update_zones(self, dt):
        """Skref 6: svæðin eldast, áhrif á Sunnu og útrunnin hverfa."""
        if not self.zones:
            return
        for z in self.zones:
            z.update(dt)
        self.zones = [z for z in self.zones if z.alive]
        apply_zones(self.zones, self.player, dt)

    def spawn_projectile(self, **kwargs):
        """Úthlutar skoti úr poolinu og kallar á reset(**kwargs); fullt pool endurnýtir
        elsta skot óvinar (kafli 24). Skilar skotinu eða None."""
        proj = self.projectiles.acquire(steal=lambda p: p.owner == "enemy")
        if proj is None:
            return None
        return proj.reset(**kwargs)

    # ── Boss-salur (kafli 12) ─────────────────────
    def hall_boss_id(self, floor=None):
        """boss_id hæðarinnar ef hann er til sem klasi og er ósigraður, annars None."""
        floor = self.floor if floor is None else floor
        if self.test_room or floor is None or floor.boss_room is None:
            return None
        boss_id = self.ctx.biome.boss
        if boss_id not in BOSS_CLASSES or boss_id in self.ctx.bosses_defeated:
            return None
        return boss_id

    def in_boss_hall(self, pos=None):
        """Er staðurinn (sjálfgefið Sunna) á innra gólfi Boss-salar?"""
        floor = self.floor
        if self.test_room or floor is None or floor.boss_room is None:
            return False
        pos = self.player.pos if pos is None else pos
        return floor.boss_room.contains_tile(*floor.tile_at(pos))

    def hall_braziers(self):
        """Eldstæðin innan Boss-salarins (Grýla og HUD nota fjölda þeirra)."""
        floor = self.floor
        if self.test_room or floor is None or floor.boss_room is None:
            return []
        hall, tile_at = floor.boss_room, floor.tile_at
        return [b for b in self.braziers if hall.contains_tile(*tile_at(b.pos))]

    def hall_rect_px(self):
        """Rétthyrningur salarins í px með BOSS_HALL_WALL_TILES af vegg í kring."""
        hall = self.floor.boss_room
        m = BOSS_HALL_WALL_TILES
        return ((hall.x - m) * TILE, (hall.y - m) * TILE,
                (hall.w + 2 * m) * TILE, (hall.h + 2 * m) * TILE)

    def boss_spawn_pos(self):
        """Miðja salarins hliðruð um BOSS_SPAWN_OFFSET_TILES frá hliðinu (eftir ásnum
        frá hliði að miðju)."""
        hall = self.floor.boss_room
        center = Vector2(hall.center_px())
        if not self.boss_gates:
            return center
        d = center - self.boss_gates[0].pos
        if abs(d.x) >= abs(d.y):
            axis = Vector2(1 if d.x >= 0 else -1, 0)
        else:
            axis = Vector2(0, 1 if d.y >= 0 else -1)
        return center + axis * (BOSS_SPAWN_OFFSET_TILES * TILE)

    def intro_time_ms(self):
        """Tími frá upphafi innkomu (ms) meðan Boss-bardaginn er í innkomu, annars None."""
        boss = self.boss
        if not self.ctx.boss_fight or boss is None or boss.dead \
                or boss.fsm.state != "intro":
            return None
        return boss.fsm.time_ms

    def boss_card_visible(self):
        """Nafnspjaldið sést síðustu BOSS_CARD_MS innkomunnar."""
        t = self.intro_time_ms()
        if t is None:
            return False
        start = self.boss.cfg["intro_ms"] - BOSS_CARD_MS
        return t >= start - _TIMER_EPS_MS

    def ambient_mult(self):
        """Margfaldari ambient: dimmur salur (Jólakötturinn) frá upphafi bardagans þar til
        Bossinn deyr; dofnar línulega á DARK_HALL_FADE_MS í byrjun innkomunnar."""
        boss = self.boss
        if not self.ctx.boss_fight or boss is None or boss.dead                 or boss.boss_id not in DARK_HALL_BOSSES:
            return 1.0
        if boss.fsm.state == "intro":
            f = min(1.0, boss.fsm.time_ms / DARK_HALL_FADE_MS)
            return 1.0 - (1.0 - DARK_HALL_MULT) * f
        return DARK_HALL_MULT

    def _check_boss_fight(self):
        """Bardaginn hefst þegar Sunna er á innra gólfi salarins, Boss hæðarinnar er
        ósigraður og enginn Boss er til."""
        if self.ctx.boss_fight or self.boss is not None or self.player.dead or self.benchmark:
            return
        boss_id = self.hall_boss_id()
        if boss_id is not None and self.in_boss_hall():
            self._start_boss_fight(boss_id)

    def _start_boss_fight(self, boss_id):
        ctx = self.ctx
        self._close_gates(self.floor.boss_room, self.boss_gates)
        for gate in self.boss_gates:
            self.particles.emit("petrify", gate.pos, count=INTRO_GATE_DUST)
        self._gates_changed()
        self.camera.lock(self.hall_rect_px())
        self.camera.follow(self.player.pos)
        self.camera.snap()
        boss = self.spawn_boss(boss_id, self.boss_spawn_pos())
        ctx.boss_fight = True
        meta = getattr(self.game, "meta", None)
        self._intro_skippable = meta is not None and meta.intro_seen(boss_id)
        if meta is not None:
            meta.mark_intro_seen(boss_id)
        self._intro_rock_ms = 0.0
        self._hall_barrel_ms = 0.0
        self._emit("boss_started", boss_id=boss_id, max_hp=boss.max_hp,
                   thresholds=tuple(boss.thresholds()))

    def _hall_barrel_alive(self):
        hall = self.floor.boss_room
        tile_at = self.floor.tile_at
        return any(b.alive and hall.contains_tile(*tile_at(b.pos)) for b in self.barrels)

    def _spawn_hall_barrel(self):
        barrel = Barrel(self.floor.boss_room.center_px(), bus=self._bus)
        self.barrels.append(barrel)
        self.props.append(barrel)
        self.entities.append(barrel)
        return barrel

    def _update_boss_fight(self, dt):
        """Skref 3: innkoman (nötur og grjót), tunnan og lok bardagans."""
        ctx = self.ctx
        if not ctx.boss_fight:
            return
        boss = self.boss
        if boss is None:
            ctx.boss_fight = False
            return
        if not boss.alive:
            self._finish_boss_fight(boss)
            return
        ms = dt * 1000.0
        t = self.intro_time_ms()
        quake = INTRO_QUAKE_MS.get(boss.boss_id)
        if t is not None and quake is not None and quake[0] <= t < quake[1]:
            cam = self.camera
            if cam.trauma < INTRO_TRAUMA:
                cam.add_trauma(INTRO_TRAUMA - cam.trauma)
            self._intro_rock_ms += ms
            while self._intro_rock_ms >= INTRO_ROCK_MS - _TIMER_EPS_MS:
                self._intro_rock_ms -= INTRO_ROCK_MS
                self._drop_rock()
        if self._hall_barrel_alive():
            self._hall_barrel_ms = 0.0
        else:
            self._hall_barrel_ms += ms
            if self._hall_barrel_ms >= HALL_BARREL_S[boss.boss_id] * 1000.0 - _TIMER_EPS_MS:
                self._hall_barrel_ms = 0.0
                self._spawn_hall_barrel()

    def _drop_rock(self):
        hall = self.floor.boss_room
        rng = self._intro_rng
        x = (hall.x + rng.random() * hall.w) * TILE
        y = (hall.y + rng.random() * hall.h) * TILE
        self.particles.emit("petrify", (x, y), count=INTRO_ROCK_COUNT)

    def _finish_boss_fight(self, boss):
        """Dauðafade Bossins er búið: hliðið opnast, myndavélin aflæsist, stiginn
        birtist í miðjum sal og rúnaval opnast. Eftir Grýlu: enginn stigi og ekkert
        rúnaval; runið endar í lok skrefsins (_finish_run_victory)."""
        ctx = self.ctx
        ctx.boss_fight = False
        ctx.bosses_defeated.append(boss.boss_id)
        self.boss = None
        if boss.boss_id in NO_RUNE_CHOICE_BOSSES:
            self._pending_victory = True
            return
        for gate in self.boss_gates:
            gate.open()
        self._gates_changed()
        self.camera.lock(None)
        stairs = Stairs(self.floor.boss_room.center_px(), on_use=self.next_floor)
        self.props.append(stairs)
        self.entities.append(stairs)
        if boss.boss_id not in NO_RUNE_CHOICE_BOSSES:
            self.open_rune_choice(RUNE_OFFERS["boss"], source="boss", can_skip=False)

    def _try_skip_intro(self, inp):
        """Bil í innkomu sleppir henni ef Bossinn hefur sést áður; bilið er étið."""
        if not self._intro_skippable or not inp.buffered("dash"):
            return
        if self.intro_time_ms() is None:
            return
        self.boss.skip_intro()
        inp.consume("dash")

    def _draw_boss_card(self, surf):
        """Nafnspjald innkomunnar: heiti Bossins og fyrsta lína á dökkum borða."""
        if not self.boss_card_visible():
            return
        spec = layout.BOSS_CARD
        band = spec["band"]
        rect = pygame.Rect(band["rect"])
        if self._card_band is None or self._card_band.get_size() != rect.size:
            self._card_band = pygame.Surface(rect.size, pygame.SRCALPHA)
            self._card_band.fill((0, 0, 0, band["alpha"]))
        surf.blit(self._card_band, rect.topleft)
        boss_id = self.boss.boss_id
        assets = self.game.assets
        for key, text in (("name", strings.ENEMY_NAMES.get(boss_id, boss_id)),
                          ("line", strings.BOSS_LINES.get(boss_id, ""))):
            s = spec[key]
            if text:
                draw_text(surf, assets, text, s["pos"], s["size"], UI["text"], s["align"])

    # ── Bardagaherbergi (kafli 5, mynd 3; kafli 13, „Innsigli“) ──
    def _emit(self, event, **data):
        if self._bus is not None:
            self._bus.emit(event, **data)

    def _banner(self, key):
        if self.hud is not None:
            self.hud.banner(strings.BANNERS[key])

    def _close_gates(self, room, gates):
        """Hurðir herbergis eða hlið salar lokast (eina leiðin, kafli 12 og 13); Sunna
        er alltaf inni í herberginu og laus á eftir (_free_from_gates)."""
        for gate in gates:
            gate.close()
        self._free_from_gates(room, gates)

    def _free_from_gates(self, room, gates):
        """Skarist hringur Sunnu við lokuð tile, eða sé miðja hennar utan herbergisins
        (í dyrunum eða í ganginum), er hún færð stystu leið inn: inn fyrir brún
        herbergisins með GATE_CLEAR_EPS bili. Annars er hún ekki færð.

        Óvinir lenda ekki í lokuðum tiles: í bardagaherbergjum spawna þeir eftir
        læsinguna, Bossinn eftir að hliðið lokast og Skuggabaldur fer í gegnum veggi."""
        player = self.player
        floor = self.floor
        if player is None or room is None or floor is None:
            return
        closing = {t for g in gates for t in g.tiles}
        x, y, r = player.pos.x, player.pos.y, player.radius
        inside = room.contains_tile(*floor.tile_at(player.pos))
        if inside and not circle_hits_wall(lambda tx, ty: (tx, ty) in closing, x, y, r):
            return
        m = r + GATE_CLEAR_EPS
        x0, x1 = room.x * TILE + m, (room.x + room.w) * TILE - m
        y0, y1 = room.y * TILE + m, (room.y + room.h) * TILE - m
        nx, ny = min(max(x, x0), x1), min(max(y, y0), y1)
        if circle_hits_wall(floor.is_wall, nx, ny, r):
            # Varaleið (t.d. stólpi innan við dyrnar): næsta lausa tile herbergisins.
            free = [(tx, ty) for tx, ty in room.interior_tiles()
                    if not circle_hits_wall(floor.is_wall, (tx + 0.5) * TILE,
                                            (ty + 0.5) * TILE, r)]
            if not free:
                return
            tx, ty = min(free, key=lambda t: ((t[0] + 0.5) * TILE - x) ** 2
                         + ((t[1] + 0.5) * TILE - y) ** 2)
            nx, ny = (tx + 0.5) * TILE, (ty + 0.5) * TILE
        player.pos = Vector2(nx, ny)
        player.prev_pos = Vector2(player.pos)

    def _gates_changed(self):
        """Hurð eða hlið opnaðist eða lokaðist: sjónlína strax endurreiknuð."""
        self._last_tile = None
        for b in self.braziers:
            if b.lit:
                b.refresh_sight()

    def _update_rooms(self, dt):
        """Skref 3: núverandi herbergi, læsing hurða og WaveDirector."""
        floor = self.floor
        if self.test_room or floor is None or not floor.rooms:
            return
        player = self.player
        tile = floor.tile_at(player.pos)
        if tile != self._room_tile:
            self._room_tile = tile
            room = floor.room_at(player.pos)
            if room is not self.room:
                self.room = room
                if room is not None:
                    self._emit("room_entered", room_type=room.type, index=room.index)
        room = self.room
        self._check_boss_fight()
        self.watchdog.update(dt)            # v3 · V02: bardagi sem getur ekki klárast
        director = self.director
        if director.active:
            self.confinement.update(dt)     # v3 · V01: vera utan herbergis kemur til baka
            waves_left = len(director.waves)
            director.update(dt)
            if len(director.waves) < waves_left:
                self._hint("flare")             # önnur wave hófst
            if director.cleared:
                self._finish_fight()
            return
        if (self._lock_room is None and room is not None and room.type in GATED_ROOM_TYPES
                and room.state != "cleared" and not player.dead):
            self._lock_room = room
            self._lock_ms = float(TIMING["door_lock_ms"])
        if self._lock_room is not None:
            self._lock_ms -= dt * 1000.0
            if self._lock_ms <= _TIMER_EPS_MS:
                lock_room, self._lock_room = self._lock_room, None
                # Sunna gæti hafa stigið aftur út á 150 ms: þá læsist ekkert.
                if lock_room is room:
                    self._start_fight(lock_room)

    def fight_pool(self):
        """Pool biome óbreytt úr config (allar tegundir eru til sem klasar)."""
        return self.ctx.biome.pool

    def _start_fight(self, room):
        self._close_gates(room, self.room_gates.get(room.index, ()))
        self._gates_changed()
        self._emit("doors_locked", index=room.index)
        self._fights_begun += 1
        self._hint("attack")
        if self._fights_begun >= 2:
            self._hint("flare")
        ctx = self.ctx
        biome = ctx.biome
        elite_id = None
        if room.type == "elite":
            budget = biome.elite_budget
            elite_id = ELITE["names"][ctx.biome_index][0]
        else:
            budgets = biome.budgets
            budget = budgets[min(ctx.fights_started, len(budgets) - 1)]
            ctx.fights_started += 1
        self._fight_room = room
        self._fight_budget = budget
        self.director.start(room, budget, self.rng, elite_id, pool=self.fight_pool())

    def _finish_fight(self):
        room = self._fight_room
        self._fight_room = None
        if room is None:
            return
        for gate in self.room_gates.get(room.index, ()):
            gate.open()
        room.state = "cleared"
        ctx = self.ctx
        ctx.rooms_cleared += 1
        opened = False
        if room.type == "combat":
            ctx.seals += 1
            if ctx.seals == SEALS_REQUIRED:
                for gate in self.boss_gates:
                    gate.open()
                opened = True
        self._gates_changed()
        self._emit("room_cleared", index=room.index, seals=ctx.seals)
        if room.type == "combat":
            self._banner("gate_open" if opened else "seal_broken")
        self.roll_reward(room, self._fight_budget)

    def roll_reward(self, room, budget):
        """Með líkum WAVES["reward_chance"]: einn pickup í miðju herbergis (lýsi,
        hjarta eða silfur = budget, jafnar líkur). Skilar pickup eða None."""
        rng = self.rng
        if rng.random() >= WAVES["reward_chance"]:
            return None
        kind = rng.choice(REWARD_KINDS)
        amount = {"oil": LAMP["drop_oil"], "heart": HEART_HP, "silver": int(budget)}[kind]
        return self.spawn_pickup(kind, Vector2(room.center_px()), amount)

    def _awake(self, enemy, player_room):
        """Kafli 24: verur sofa nema í herbergi Sunnu eða á gangi; Skuggabaldur sefur aldrei."""
        if player_room is None or enemy.enemy_id == SHADOW_ID or enemy is self.boss:
            return True
        if self.director.active and enemy in self.director.enemies:
            return True                     # v3 · V01: verur virks bardaga sofa aldrei
        room = self.floor.room_at(enemy.pos)
        return room is None or room is player_room

    # ── Skuggabaldur (kafli 8, „Þegar lýsið klárast“) ──
    def _update_shadow(self, dt):
        if self._shadow_ms is None or self.shadow is not None or self.player.dead:
            return
        self._shadow_ms += dt * 1000.0
        if self._shadow_ms >= LAMP["shadow_delay_ms"] - _TIMER_EPS_MS:
            self._shadow_ms = None
            self.shadow = self.spawn_enemy(SHADOW_ID, self._shadow_spawn_pos())
            self._emit("shadow_appeared")

    def _shadow_spawn_pos(self):
        player = self.player
        angle = self.rng.uniform(0.0, 2.0 * math.pi)
        dist = ENEMIES[SHADOW_ID]["spawn_dist"]
        pos = player.pos + Vector2(math.cos(angle), math.sin(angle)) * dist
        floor = self.floor
        if floor is not None:
            r = ENEMIES[SHADOW_ID]["radius"]
            pos.x = max(r, min(floor.w * TILE - r, pos.x))
            pos.y = max(r, min(floor.h * TILE - r, pos.y))
        return pos

    def _on_oil_empty(self, **_):
        if self.shadow is None and self._shadow_ms is None:
            self._shadow_ms = 0.0

    def _dismiss_shadow(self):
        self._shadow_ms = None
        if self.shadow is not None:
            self.shadow.alive = False
            self.shadow = None

    # ── Dauði Sunnu og Game over (kafli 14 og 21) ──
    def _on_player_died(self, source_id=None, **_):
        if self._death_ms is not None:
            return
        self._death_ms = 0.0
        self._death_summary = self.summary(killed_by=source_id)
        self.fx.set_low_hp(False)
        self.fx.fade_out(TIMING["game_over_fade_ms"])

    def abandon(self):
        """Runið endar sem "abandoned" (leiknum lokað eða „Hætta í runi“, kafli 21):
        run_ended með silfrinu (int(silver × kept_on_death)) og hæðinni er sent og
        afhent. Ekkert gerist ef runið hefur þegar sent run_ended eða Sunna er dauð.
        Skilar True ef run_ended var sent."""
        if self._ended_sent or self.game is None:
            return False
        if self.player is None or self.player.dead or self._death_ms is not None:
            return False
        self._ended_sent = True
        ctx = self.ctx
        self.game.events.emit("run_ended", result="abandoned", time_s=ctx.time_s,
                              silver=int(ctx.silver * SILVER["kept_on_death"]),
                              biome=ctx.biome_index)
        self.game.events.flush()
        return True

    def end_on_close(self):
        """Leiknum lokað (Game.close): run í gangi endar sem "abandoned"; hafi Sunna
        dáið en Game over ekki opnast (run_ended ósent) er "death" sent með sömu
        upphæð og Game over hefði lagt inn. Skilar True ef run_ended var sent."""
        if self.abandon():
            return True
        if self._ended_sent or self.game is None or self.player is None:
            return False
        if not (self.player.dead or self._death_ms is not None):
            return False
        from .game_over import kept_silver
        self._ended_sent = True
        summary = self._death_summary or self.summary()
        self.game.events.emit("run_ended", result="death", time_s=summary["time_s"],
                              silver=kept_silver(summary["silver"]),
                              biome=summary["biome_index"])
        self.game.events.flush()
        return True

    # ── Ábendingar í fyrsta runi (kafli 14) ──
    def _hint(self, hint_id):
        """Sýnir ábendinguna einu sinni á ævi vistunarinnar (meta.hints_seen)."""
        meta = getattr(self.game, "meta", None)
        if meta is None or self.hud is None or meta.hint_seen(hint_id):
            return False
        meta.mark_hint_seen(hint_id)
        cost = FLARE["cost"] if hint_id == "flare" else LAMP["brazier_cost"]
        self.hud.hint(strings.HINTS[hint_id].format(cost=cost))
        return True

    def _update_hints(self):
        meta = getattr(self.game, "meta", None)
        if meta is None or self.player is None:
            return
        if self._walked_px >= HINT_DASH_WALK_PX:
            self._hint("dash")
        pos = self.player.pos
        r2 = HINT_PROP_RADIUS_PX ** 2
        if not meta.hint_seen("barrel") and any(
                b.alive and (b.pos - pos).length_squared() <= r2 for b in self.barrels):
            self._hint("barrel")
        if not meta.hint_seen("brazier") and any(
                not b.lit and (b.pos - pos).length_squared() <= r2 for b in self.braziers):
            self._hint("brazier")

    def summary(self, killed_by=None, result="death"):
        ctx = self.ctx
        return {
            "result": result,
            "biome_index": ctx.biome_index,
            "biome": ctx.biome.id,
            "time_s": ctx.time_s,
            "kills": ctx.kills,
            "damage_dealt": ctx.damage_dealt,
            "rooms_cleared": ctx.rooms_cleared,
            "runes": list(ctx.runes),
            "silver": ctx.silver,
            "seed": ctx.seed,
            "weapon": ctx.weapon,
            "killed_by": killed_by,
        }

    def _game_over(self):
        from .game_over import GameOverState
        self._pending_game_over = False
        self._ended_sent = True         # GameOverState sendir run_ended
        self.game.fade()
        self.game.stack.switch(GameOverState(self.game), summary=self._death_summary)

    # ── Debug: F5 og F8 (kafli 27) ──
    @staticmethod
    def _open_tiles(floor, tiles):
        return [(tx, ty) for tx, ty in tiles
                if floor.is_floor_tile(tx, ty) and not floor.is_wall(tx, ty)]

    def _debug_kill_all(self):
        """Allir lifandi óvinir og Boss deyja (die()), svo virkt bardagaherbergi og
        Boss-bardagi ljúki eðlilega. Skuggabaldur fylgir lýsinu, ekki herbergjum."""
        for enemy in list(self.enemies) + list(self.spawn_queue):
            if enemy.alive and not enemy.dead and enemy is not self.shadow:
                enemy.die()
        director = self.director
        if director.active:
            director.pending = []
            director.waves = []

    def debug_skip_room(self):
        """F5 (og smoke): ef stiginn er kominn er hann notaður (næsta hæð); annars er
        hreinsað fyrst og Sunna færð í næsta herbergi."""
        self._debug_skip_room()

    def debug_boss_step(self):
        """Smoke, Boss-ham: einu skrefi nær sigri. Stigi til → næsta hæð; Boss
        hæðarinnar lifandi í bardaga → hann deyr (eins og F5: die()); annars, ef
        Bossinn er ósigraður → Sunna inn í salinn (eins og F10). Skilar heiti
        aðgerðarinnar ("stairs", "kill", "hall") eða None (bíður, t.d. dauðafade)."""
        if self.test_room or self.floor is None or self.player is None or self.player.dead:
            return None
        if self.stairs() is not None:
            self.next_floor()
            return "stairs"
        boss = self.boss
        if self.ctx.boss_fight:
            if boss is not None and not boss.dead:
                self._debug_kill_all()
                return "kill"
            return None
        if boss is None and self.hall_boss_id() is not None:
            self._debug_boss()
            return "hall"
        return None

    def stairs(self):
        """Stigi hæðarinnar (birtist eftir sigur á Boss), eða None."""
        return next((p for p in self.props if isinstance(p, Stairs) and p.alive), None)

    def _debug_skip_room(self):
        floor = self.floor
        if self.test_room or floor is None or not floor.rooms:
            return
        if self.stairs() is not None:
            self.next_floor()
            return
        self._debug_kill_all()
        rooms = sorted(floor.rooms, key=lambda r: r.index)
        current = floor.room_at(self.player.pos)
        i = rooms.index(current) if current in rooms else -1
        room = rooms[(i + 1) % len(rooms)]
        cx, cy = room.center_px()
        tiles = self._open_tiles(floor, room.interior_tiles())
        if tiles:
            tx, ty = min(tiles, key=lambda t: ((t[0] + 0.5) * TILE - cx) ** 2
                         + ((t[1] + 0.5) * TILE - cy) ** 2)
            cx, cy = (tx + 0.5) * TILE, (ty + 0.5) * TILE
        player = self.player
        player.pos = Vector2(cx, cy)
        player.prev_pos = Vector2(player.pos)
        self.camera.follow(player.pos)
        self.camera.snap()
        self._last_tile = None

    def _debug_boss(self):
        """F10: öll innsigli brotin, hliðið opið, virkur bardagi hreinsaður burt og
        Sunna á innra tile salarins næst hliðinu."""
        floor = self.floor
        if self.test_room or floor is None or floor.boss_room is None:
            return
        self.ctx.seals = max(self.ctx.seals, SEALS_REQUIRED)
        self._emit("seals_changed", seals=self.ctx.seals)
        director = self.director
        if director.active:
            for enemy in director.enemies:
                enemy.alive = False
            director.reset()
        room = self._fight_room
        if room is not None:
            for gate in self.room_gates.get(room.index, ()):
                gate.open()
        self._fight_room = None
        self._lock_room = None
        for gate in self.boss_gates:
            gate.open()
        self._gates_changed()
        hall = floor.boss_room
        tiles = self._open_tiles(floor, hall.interior_tiles())
        if not tiles:
            return
        ref = self.boss_gates[0].pos if self.boss_gates else Vector2(hall.center_px())
        tx, ty = min(tiles, key=lambda t: ((t[0] + 0.5) * TILE - ref.x) ** 2
                     + ((t[1] + 0.5) * TILE - ref.y) ** 2)
        player = self.player
        player.pos = Vector2((tx + 0.5) * TILE, (ty + 0.5) * TILE)
        player.prev_pos = Vector2(player.pos)
        self.camera.follow(player.pos)
        self.camera.snap()
        self._last_tile = None

    def _debug_spawn(self):
        floor = self.floor
        player = self.player
        room = floor.room_at(player.pos) if floor.rooms else None
        if room is not None:
            tiles = self._open_tiles(floor, room.interior_tiles())
        else:
            px, py = floor.tile_at(player.pos)
            r = DEBUG_SPAWN_RADIUS_TILES
            near = [(x, y) for y in range(py - r, py + r + 1) for x in range(px - r, px + r + 1)
                    if (x - px) ** 2 + (y - py) ** 2 <= r * r]
            tiles = self._open_tiles(floor, near)
        if not tiles:
            return
        for _ in range(DEBUG_SPAWN_COUNT):
            tx, ty = self.rng.choice(tiles)
            self.spawn_enemy(DEBUG_SPAWN_ID, ((tx + 0.5) * TILE, (ty + 0.5) * TILE))

    # ── Álagspróf (--benchmark, kafli 27) ─────────
    def setup_benchmark(self, enemies, projectiles, particles):
        """Sunna í Boss-salinn (eins og F10) án Boss-bardaga; fyllt upp í óvini, skot og
        agnir (benchmark_fill). Tölur umfram stærð poolanna eru klipptar við hana.
        Skilar (óvinir, skot, agnir) sem fyllt er upp í."""
        self.benchmark = True
        self._debug_boss()
        floor, player = self.floor, self.player
        # Myndavélin læst við salinn eins og í Boss-bardaga: allur salurinn á skjánum.
        self.camera.lock(self.hall_rect_px())
        self.camera.follow(player.pos)
        self.camera.snap()
        hall = floor.boss_room
        lo2 = BENCH_MIN_PLAYER_DIST ** 2
        self._bench_tiles = [
            ((tx + 0.5) * TILE, (ty + 0.5) * TILE)
            for tx, ty in self._open_tiles(floor, hall.interior_tiles())
            if ((tx + 0.5) * TILE - player.pos.x) ** 2
            + ((ty + 0.5) * TILE - player.pos.y) ** 2 >= lo2]
        self._bench_area = (hall.x * TILE, hall.y * TILE,
                            (hall.x + hall.w) * TILE, (hall.y + hall.h) * TILE)
        self._bench = (int(enemies), min(int(projectiles), self.projectiles.size),
                       min(int(particles), self.particles.capacity))
        self.benchmark_fill()
        self._flush_spawn_queue()
        return self._bench

    def _bench_keep_player(self):
        """Sunna má ekki deyja og runið má ekki enda: i-frames, fullt líf og fullt lýsi
        (enginn Skuggabaldur)."""
        player = self.player
        player.iframes_ms = max(player.iframes_ms, BENCH_IFRAMES_MS)
        player.hp = player.max_hp
        lantern = player.lantern
        if lantern.oil < lantern.max_oil:
            lantern.gain(lantern.max_oil - lantern.oil, "debug")

    def benchmark_fill(self):
        """Fyllir upp í lifandi óvini (jafnt úr BENCH_ENEMY_IDS), skot og agnir; kallað
        fyrir hvern ramma álagsprófsins. Skilar {"enemies", "projectiles", "particles",
        "by_type"} eftir áfyllinguna."""
        n_enemies, n_proj, n_part = self._bench
        self._bench_keep_player()
        rng = self.rng
        # Óvinir: 16 eða 17 af hverri tegund (fyrstu tegundirnar fá afganginn).
        ids = BENCH_ENEMY_IDS
        base, extra = divmod(n_enemies, len(ids))
        by_type = dict.fromkeys(ids, 0)
        for e in self.enemies + self.spawn_queue:
            if e.alive and not e.dead and e.enemy_id in by_type and e is not self.boss:
                by_type[e.enemy_id] += 1
        for i, eid in enumerate(ids):
            want = base + (1 if i < extra else 0)
            while by_type[eid] < want and self._bench_tiles:
                self.spawn_enemy(eid, rng.choice(self._bench_tiles))
                by_type[eid] += 1
        # Skot: óvinaskot úr handahófskenndum stöðum í handahófskenndar áttir.
        x0, y0, x1, y1 = self._bench_area
        live = sum(1 for p in self.projectiles.active if p.alive)
        cfg = ENEMIES["utilegumadur"]
        while live < n_proj:
            angle = rng.uniform(0.0, 2.0 * math.pi)
            pos = (rng.uniform(x0, x1), rng.uniform(y0, y1))
            vel = Vector2(math.cos(angle), math.sin(angle)) * cfg["proj_speed"]
            if self.spawn_projectile(pos=pos, velocity=vel, damage=cfg["damage"],
                                     owner="enemy", radius=BENCH_PROJ_RADIUS,
                                     max_range=cfg["proj_range"],
                                     color=BENCH_PROJ_COLOR) is None:
                break
            live += 1
        # Agnir: blanda af forskriftum úr PARTICLES.
        ps = self.particles
        while ps.count < n_part:
            before = ps.count
            preset = rng.choice(BENCH_PARTICLE_PRESETS)
            spec = PARTICLES[preset]
            count = spec["count"] if isinstance(spec["count"], int) else BENCH_RATE_BURST
            ps.emit(preset, (rng.uniform(x0, x1), rng.uniform(y0, y1)),
                    count=min(count, n_part - ps.count))
            if ps.count == before:
                break
        enemies = sum(by_type.values())
        return {"enemies": enemies, "by_type": by_type,
                "projectiles": n_proj if live >= n_proj else live,
                "particles": n_part if ps.count >= n_part else ps.count}

    # ── Hit stop og slow motion (kafli 16 og 22) ──
    @property
    def time_scale(self):
        """0 í hit stop, slowmo_scale í slow motion, annars 1."""
        if self.hit_stop_ms > 0:
            return 0.0
        if self.slowmo_ms > 0:
            return self.slowmo_scale
        return 1.0

    def hit_stop(self, ms):
        """Frystir leikjahlutann í ms (óskalaður tími); lengra hit stop gildir."""
        self.hit_stop_ms = max(self.hit_stop_ms, float(ms or 0.0))

    def slow_motion(self, scale, ms):
        """time_scale = scale í ms (leikjahlutinn keyrir með dt × scale)."""
        self.slowmo_scale = float(scale)
        self.slowmo_ms = max(0.0, float(ms))

    # ── Game feel (kafli 16, FEEL) ────────────────
    @staticmethod
    def _feel(key):
        return FEEL[strings.FEEL_KEYS[key]]

    def _apply_feel(self, key, pos=None, color=None, direction=None):
        """Áhrif atburðar úr FEEL: hit stop, trauma, agnir og hljóð (kafli 16)."""
        feel = self._feel(key)
        audio = getattr(self.game, "audio", None)
        if feel["sound"] and audio is not None:
            audio.play(feel["sound"])
        if feel["hit_stop_ms"]:
            self.hit_stop(feel["hit_stop_ms"])
        if feel["trauma"] and self.camera is not None:
            self.camera.add_trauma(feel["trauma"])
        if feel["particles"] and pos is not None:
            self.particles.emit(feel["particles"], pos, color=color or None,
                                direction=direction)
        return feel

    # ── Hlustendur á EventBus ─────────────────────
    def _on_player_hit(self, **_):
        self.fx.flash(COLORS["danger"], HURT_FLASH_ALPHA, HURT_FLASH_MS)
        self.fx.hurt_from(self._hurt_direction())
        pos = self.player.pos if self.player is not None else None
        self._apply_feel("player_hurt", pos)

    def _hurt_direction(self):
        """Stefna höggsins (frá Sunnu að upptökum), lesin úr bakslaginu sem
        Player.on_hurt setti rétt á undan player_hit; None ef óþekkt."""
        p = self.player
        if p is None or getattr(p, "_kb_left_ms", 0) <= 0:
            return None
        kb = Vector2(p._kb_vel)
        return -kb if kb.length_squared() > 0 else None

    def _on_hp_fx(self, hp, **_):
        """Hjartsláttur á jaðri skjásins meðan Sunna á eitt líf eftir (P10)."""
        self.fx.set_low_hp(low_hp(hp))

    def _on_enemy_killed(self, enemy_id, elite=False, pos=None, **_):
        self.ctx.kills += 1
        if pos is None:
            return
        colors = None
        if self.game is not None:
            colors = self.game.assets.sprite_colors(enemy_id)
            if elite:
                colors.append(ELITE_DEATH_COLOR)
        self._apply_feel("elite_die" if elite else "enemy_die", pos, color=colors)

    def _on_damage_dealt(self, amount, crit=False, source=None, pos=None, target=None, **_):
        self.ctx.damage_dealt += amount
        if pos is None or (target is not None and target is self.player):
            return                  # damage sem Sunna tekur sýnir enga tölu
        if self._setting("damage_numbers", True):
            self.damage_numbers.spawn(amount, pos, crit)
        if crit:
            self._apply_feel("crit", pos)
            return
        direction = None
        src = None if isinstance(source, str) else getattr(source, "pos", None)
        if src is not None:
            d = Vector2(pos) - Vector2(src)
            if d.length_squared() > 0:
                direction = d
        colors = None
        sprite = getattr(target, "sprite", None)
        if self.game is not None and sprite:
            colors = self.game.assets.sprite_colors(sprite)
        self._apply_feel("melee_hit", pos, color=colors, direction=direction)

    def _on_boss_phase(self, boss_id=None, phase=None, **_):
        boss = self.boss
        self._apply_feel("boss_phase", Vector2(boss.pos) if boss is not None else None)
        self.fx.flash(BOSS_PHASE_FLASH_COLOR, BOSS_PHASE_FLASH_ALPHA, BOSS_PHASE_FLASH_MS)

    def _on_boss_defeated(self, boss_id=None, **_):
        boss = self.boss
        pos = Vector2(boss.pos) if boss is not None else None
        colors = None
        if self.game is not None and boss_id is not None and pos is not None:
            colors = self.game.assets.sprite_colors(boss_id) + ["#FFFFFF"]
        self._apply_feel("boss_die", pos, color=colors)
        self.slow_motion(SLOWMO["boss_kill_scale"], SLOWMO["boss_kill_ms"])

    def _on_daybreak(self, boss_id=None, **_):
        boss = self.boss
        self._apply_feel("petrify", Vector2(boss.pos) if boss is not None else None)
        self._banner("daybreak")

    def _on_flare_used(self, pos, **_):
        center = Vector2(pos)
        r2 = FLARE["radius"] ** 2
        for enemy in self.enemies:
            if enemy.alive and not enemy.dead                     and (enemy.pos - center).length_squared() <= r2:
                enemy.on_flare()
        tiles = None
        if not self.test_room and self.floor is not None:
            tx, ty = self.floor.tile_at(pos)
            tiles = frozenset(Fov.compute(self.floor, tx, ty,
                                          sight_radius_tiles(FLARE["radius"])))
        self.flares.append(ActiveFlare(pos, tiles))
        self._apply_feel("flare", pos)
        self.fx.flash(FLARE_FLASH_COLOR, FLARE_FLASH_ALPHA, FLARE_FLASH_MS)

    def _on_projectile_exploded(self, pos, radius, light_ms=0.0, **_):
        """Glóðarsteinn springur: ljós sem dofnar á light_ms, agnir og trauma."""
        tiles = None
        if not self.test_room and self.floor is not None:
            tx, ty = self.floor.tile_at(pos)
            tiles = frozenset(Fov.compute(self.floor, tx, ty, sight_radius_tiles(radius)))
        if light_ms > 0:
            self.blasts.append(ActiveBlast(pos, radius, light_ms, tiles))
        self.particles.emit(BLAST_PARTICLES, Vector2(pos), color=list(BLAST_PARTICLE_COLORS))
        if self.camera is not None:
            self.camera.add_trauma(self._feel("elite_die")["trauma"] * BLAST_TRAUMA_MULT)

    def _on_oil_changed(self, oil, **_):
        self.fx.set_vignette(vignette_strength(oil))
        if oil > 0:
            self._dismiss_shadow()      # Skuggabaldur hverfur um leið og lýsi fæst

    def _on_brazier_changed(self, pos, lit, **_):
        if not lit:
            return
        self._apply_feel("ignite", Vector2(pos) + Vector2(BRAZIER_FLAME_OFFSET))

    def _on_dash_used(self, **_):
        player = self.player
        if player is None:
            return
        self._apply_feel("dash", player.pos, direction=-player.dash_dir)

    def _on_barrel_opened(self, pos, **_):
        if self.player is None:
            return
        self.particles.emit("pickup", pos, color=PICKUP_PARTICLE_COLORS["oil"],
                            target=self.player.pos)

    def _on_chest_opened(self, pos, silver, oil, **_):
        player = self.player
        if player is None:
            return
        self.ctx.silver += round(silver * self.stat("silver_mult", 1.0))
        self._emit("silver_changed", silver=self.ctx.silver)
        player.lantern.gain(oil, "chest")
        self.particles.emit("pickup", pos, color=list(CHEST_PARTICLE_COLORS),
                            target=player.pos)

    def _on_pickup_taken(self, kind, amount, pos, **_):
        player = self.player
        if player is None:
            return
        if kind == "oil":
            player.lantern.gain(amount, "pickup")
        elif kind == "silver":
            self.ctx.silver += round(amount * self.stat("silver_mult", 1.0))
            if self._bus is not None:
                self._bus.emit("silver_changed", silver=self.ctx.silver)
        elif kind == "heart":
            player.heal(amount)
        self.particles.emit("pickup", pos, color=PICKUP_PARTICLE_COLORS.get(kind),
                            target=player.pos)

    # ── Inntak ────────────────────────────────────
    def handle_input(self, inp):
        if inp.pressed("pause") and self._death_ms is None:
            from .pause import PauseState
            self.game.stack.push(PauseState(self.game), run=self)
            return
        if config.DEBUG and inp.pressed("debug_skip_room"):
            self._debug_skip_room()
        if config.DEBUG and inp.pressed("debug_boss"):
            self._debug_boss()
        if config.DEBUG and inp.pressed("debug_spawn"):
            self._debug_spawn()
        if config.DEBUG and inp.pressed("debug_reveal"):
            self.reveal_all = not self.reveal_all
        if config.DEBUG and inp.pressed("debug_rune"):
            self.open_rune_choice(RUNE_OFFERS["boss"], source="debug")
        if config.DEBUG and inp.pressed("debug_oil") and self.player is not None:
            lantern = self.player.lantern
            if inp.shift_held():
                lantern.spend(min(DEBUG_OIL_STEP, lantern.oil), "debug")
            else:
                lantern.gain(DEBUG_OIL_STEP, "debug")

    # ── Uppfærsla (röð kafla 22) ──────────────────
    def _nearest_prop(self):
        best, best_d2 = None, PLAYER["interact_radius"] ** 2
        pos = self.player.pos
        for prop in self.props:
            if not prop.alive or prop.prompt_key is None:
                continue
            d2 = (prop.pos - pos).length_squared()
            if d2 <= best_d2:
                best, best_d2 = prop, d2
        return best

    def _update_sight(self):
        """Skref 7: Fov og FlowField, aðeins ef Sunna er á nýju tile."""
        if self.test_room:
            return
        floor = self.floor
        tile = floor.tile_at(self.player.pos)
        if tile == self._last_tile:
            return
        self._last_tile = tile
        tx, ty = tile
        radius = WORLD["fov_tiles"]
        hall = floor.boss_room
        if hall is not None and hall.contains_tile(tx, ty):
            radius = hall.w + hall.h        # salurinn er einn skjár: allur sýnilegur
        visible = Fov.compute(floor, tx, ty, radius)
        # P30: dofnun með fjarlægð fylgir sama radíus (engin í Boss-sal); stökk lengra
        # en teleport_tiles (put_player, F5/F10) smellur maskanum strax.
        self._sight_px = None if radius != WORLD["fov_tiles"] else radius * TILE
        prev = self._sight_tile
        self._sight_tile = tile
        snap = prev is None or (max(abs(tx - prev[0]), abs(ty - prev[1]))
                                > SOFTLIGHT["teleport_tiles"])
        self.visible = visible
        floor.seen |= visible
        for room in floor.rooms:
            if room.state == "unseen" and any(
                    room.contains_tile(x, y) for x, y in visible):
                room.state = "active"
        self.flow.compute(floor, tx, ty)
        if self.lightmap is not None:
            self.lightmap.set_visibility(floor, visible, floor.seen, snap=snap)

    def _collect_lights(self, alpha=None):
        """Byggir ljósalistann: lampinn, eldstæði, Blossar og sprungur (kafli 15).

        alpha=None notar raunstöðu Sunnu (rökfræði, is_lit) og tekur öll logandi
        eldstæði hæðarinnar með; annars teiknistöðu og aðeins það sem er nærri sýn.
        """
        lightmap = self.lightmap
        player = self.player
        mult = self.ambient_mult()
        lightmap.begin(tuple(c * mult for c in self.ctx.biome.ambient[:3]))
        if alpha is None:
            pos = Vector2(player.pos)
            ox, oy = self.camera.offset()
        else:
            pos = player.render_pos(alpha)
            ox, oy = self.camera.offset(alpha)
        tiles = None if self.test_room else self.visible
        lightmap.add_light(pos, player.lantern.visual_radius(), LAMP["color"],
                           kind="lamp", tiles=tiles)

        # Eldstæði: öll í rökfræði, aðeins þau nærri sýn í teikningu.
        m = LIGHT_CULL_MARGIN + LAMP["brazier_radius"]
        x0, y0 = ox - m, oy - m
        x1, y1 = ox + VIEW[0] + m, oy + VIEW[1] + m
        for b in self.braziers:
            if not b.lit or b.light_radius <= 0:
                continue
            bx, by = b.pos.x, b.pos.y
            if alpha is not None and not (x0 <= bx <= x1 and y0 <= by <= y1):
                continue
            lightmap.add_light((bx, by), b.light_radius, LAMP["brazier_color"],
                               kind="brazier", tiles=b.light_tiles)

        # Blossar: dofna á FLARE["light_ms"] í FLARE_LIGHT_STEPS þrepum.
        for fl in self.flares:
            f = round(fl.fraction * FLARE_LIGHT_STEPS) / FLARE_LIGHT_STEPS
            if f <= 0:
                continue
            color = tuple(int(c * f) for c in FLARE["color"])
            lightmap.add_light(fl.pos, FLARE["radius"], color, kind="flare", tiles=fl.tiles)
        # Sprengingar Glóðarsteins: dofna línulega á light_ms í BLAST_LIGHT_STEPS þrepum.
        for bl in self.blasts:
            f = round(bl.fraction * BLAST_LIGHT_STEPS) / BLAST_LIGHT_STEPS
            if f <= 0:
                continue
            color = tuple(int(c * f) for c in BLAST_LIGHT_COLOR)
            lightmap.add_light(bl.pos, bl.radius, color, kind="projectile", tiles=bl.tiles)
        # Skot Sunnu sem lýsa (Ljósör): telja í is_lit.
        for p in self.projectiles.active:
            if not p.alive or p.owner != "player" or p.light_radius <= 0:
                continue
            ppos = Vector2(p.pos) if alpha is None else p.render_pos(alpha)
            lightmap.add_light(ppos, p.light_radius, PROJECTILE_LIGHT_COLOR, kind="projectile")
        # Rúnasteinar: aðeins útlit (kind "rune" telur ekki í is_lit).
        m = LIGHT_CULL_MARGIN + RUNE_STONE_LIGHT_RADIUS
        for stone in self.rune_stones:
            sx, sy = stone.pos.x, stone.pos.y
            if alpha is not None and not (ox - m <= sx <= ox + VIEW[0] + m
                                          and oy - m <= sy <= oy + VIEW[1] + m):
                continue
            lightmap.add_light((sx, sy), RUNE_STONE_LIGHT_RADIUS, RUNE_STONE_LIGHT_COLOR,
                               kind="rune")
        if self._cracks:
            radius = self.ctx.biome.rules.get("crack_light", 0)
            m = LIGHT_CULL_MARGIN + radius
            x0, y0 = ox - m, oy - m
            x1, y1 = ox + VIEW[0] + m, oy + VIEW[1] + m
            for cx, cy in self._cracks:
                if x0 <= cx <= x1 and y0 <= cy <= y1:
                    lightmap.add_light((cx, cy), radius, CRACK_LIGHT_COLOR, kind="crack")

    def update(self, dt):
        # Hit stop og slow motion: leikjahlutinn (skref 1–7) fær dt × time_scale;
        # skref 8–10 keyra alltaf með óskalaðan dt (kafli 16 og 22).
        real_ms = dt * 1000.0
        game_ms = real_ms
        if self.hit_stop_ms > 0:
            used = min(real_ms, self.hit_stop_ms)
            self.hit_stop_ms -= used
            if self.hit_stop_ms <= _TIMER_EPS_MS:
                self.hit_stop_ms = 0.0
            game_ms = real_ms - used
        scale = 1.0
        if self.slowmo_ms > 0 and game_ms > _TIMER_EPS_MS:
            scale = self.slowmo_scale
            self.slowmo_ms -= game_ms
            if self.slowmo_ms <= _TIMER_EPS_MS:
                self.slowmo_ms = 0.0
        if game_ms > _TIMER_EPS_MS and scale > 0:
            self._update_game(game_ms / 1000.0 * scale)
        else:
            self._freeze()
        self._update_always(dt)

    def _freeze(self):
        """Hit stop: engin hreyfing, svo interpolation í teikningu titrar ekki."""
        for e in self.entities:
            e.prev_pos = Vector2(e.pos)
        for e in self.enemies:
            e.prev_pos = Vector2(e.pos)
        for p in self.projectiles.active:
            p.prev_pos = Vector2(p.pos)

    def _update_cracks(self, dt):
        """Glóandi sprungur (kafli 13): samfellt lengur en crack_grace_ms á T_CRACK-tile
        gefur crack_damage og tíminn byrjar aftur; núllstillist utan sprungu."""
        rules = self.ctx.biome.rules
        grace = rules.get("crack_grace_ms")
        player = self.player
        floor = self.floor
        if grace is None or player.dead or floor is None:
            self._crack_ms = 0.0
            return
        tx, ty = floor.tile_at(player.pos)
        if not floor.in_bounds(tx, ty) or floor.tiles[ty][tx] != T_CRACK:
            self._crack_ms = 0.0
            return
        self._crack_ms += dt * 1000.0
        if self._crack_ms >= grace - _TIMER_EPS_MS:
            self._crack_ms = 0.0
            player.take_damage(rules.get("crack_damage", 1), "lava")

    def _update_game(self, dt):
        """Skref 1–7 (leikjahlutinn) með skalaðan dt."""
        inp = self.game.input
        player = self.player

        # 1. Input
        player.move_input = inp.move_vector()
        player.aim = inp.aim_world(self.camera.offset())
        weapon = player.weapon
        if weapon is not None:
            self.collision.rebuild(self.enemies)
            if weapon.primary(pressed=inp.buffered("primary"), held=inp.held("primary"),
                              dt=dt):
                inp.consume("primary")
            if weapon.secondary(pressed=inp.buffered("secondary"), dt=dt):
                inp.consume("secondary")
        self._try_skip_intro(inp)
        if inp.buffered("dash") and player.can_dash():
            player.dash()
            inp.consume("dash")
        if inp.buffered("flare") and player.can_flare():
            player.flare()
            inp.consume("flare")
        player.target_prop = self._nearest_prop()
        if inp.buffered("interact") and player.target_prop is not None:
            player.interact()
            inp.consume("interact")

        # 2. Player (Lantern brennur) og glóandi sprungur
        walk_start = Vector2(player.pos)
        player.update(dt)
        if player.state in ("move", "attack"):
            self._walked_px += (player.pos - walk_start).length()
        self._update_hints()
        self._update_cracks(dt)

        # 3. Er-í-ljósi: ljósalistinn með raunstöðu Sunnu; herbergi og WaveDirector;
        #    Skuggabaldur; óvinir (sofa utan herbergis Sunnu, kafli 24)
        self._collect_lights()
        self._update_rooms(dt)
        self._update_shadow(dt)
        player_room = self.room
        for enemy in self.enemies:
            if enemy.alive and self._awake(enemy, player_room):
                enemy.update(dt)
        self._update_boss_fight(dt)

        # 4–5. Skot og collision
        collision = self.collision
        collision.rebuild(self.enemies)
        collision.separate(self.enemies, dt)
        collision.step_projectiles(self.projectiles.active, self.enemies, player, dt)
        collision.update_attacks(dt, player)

        # 6. Props og pickups
        for prop in self.props:
            prop.update(dt)
        for pickup in self.pickups:
            pickup.update(dt)
        self._update_zones(dt)

        # 7. Fov og FlowField
        self._update_sight()

        self.ctx.time_s += dt
        self.addons.update(dt)              # viðbætur: sköluð dt, ekki í hit stop

    def _update_always(self, dt):
        """Skref 8–10 með óskalaðan dt: halda áfram í hit stop."""
        player = self.player

        # 8. Particles, Blossar, Camera, HUD, PostFX og damage numbers
        self._update_particles(dt)
        for fl in self.flares:
            fl.age_ms += dt * 1000.0
        if self.flares:
            self.flares = [fl for fl in self.flares if fl.age_ms < FLARE["light_ms"]]
        for bl in self.blasts:
            bl.age_ms += dt * 1000.0
        if self.blasts:
            self.blasts = [bl for bl in self.blasts if bl.alive]
        self.camera.update(dt)
        self.camera.follow(player.pos)
        if self.lightmap is not None:
            self.lightmap.update(dt)        # P30: sjónlínan rennur (óskalaður tími)
        if self.hud is not None:
            self.hud.update(dt)
        self.fx.update(dt)
        self.damage_numbers.update(dt)
        if self._death_ms is not None and not self._pending_game_over:
            self._death_ms += dt * 1000.0
            if self._death_ms >= TIMING["game_over_fade_ms"] - _TIMER_EPS_MS:
                self._pending_game_over = True
        self.addons.update_always(dt)       # viðbætur: rauntími, líka í hit stop

        # 9. EventBus.flush()
        self.game.events.flush()

        # 10. Hreinsun: dauðir pickups, opnaðar tunnur, skot og óvinir; spawn_queue tæmd
        if not all(e.alive for e in self.enemies):
            self.enemies = [e for e in self.enemies if e.alive]
        self._remove_dead()
        self.projectiles.release_dead()
        self._flush_spawn_queue()

        if self._pending_game_over:
            self._game_over()
        elif self._pending_victory:
            self._finish_run_victory()
        elif self._pending_next_floor:
            self._do_next_floor()

    def _update_particles(self, dt):
        ps = self.particles
        ps.update(dt)
        player = self.player
        ox, oy = self.camera.offset()
        lx = player.pos.x + LAMP_EMBER_OFFSET[0] * player.facing
        ly = player.pos.y + LAMP_EMBER_OFFSET[1]
        ps.emit_rate("ember", (lx, ly), dt)
        x0, y0 = ox - LIGHT_CULL_MARGIN, oy - LIGHT_CULL_MARGIN
        x1, y1 = ox + VIEW[0] + LIGHT_CULL_MARGIN, oy + VIEW[1] + LIGHT_CULL_MARGIN
        for b in self.braziers:
            if b.lit and x0 <= b.pos.x <= x1 and y0 <= b.pos.y <= y1:
                ps.emit_rate("brazier", (b.pos.x + BRAZIER_FLAME_OFFSET[0],
                                         b.pos.y + BRAZIER_FLAME_OFFSET[1]), dt, key=b)
        biome = self.ctx.biome
        ps.emit_rate("ambient", (ox, oy), dt, color=biome.particle_color,
                     area=(ox, oy, VIEW[0], VIEW[1]), drift=ambient_drift(biome.id),
                     accept=self._ambient_ok)       # ── V12 ──

    # ── V12 ──
    def _ambient_ok(self, x, y):
        """V12: ambient-ögn verður aðeins til á tile sem Sunna hefur séð."""
        return (int(x) // TILE, int(y) // TILE) in self.floor.seen

    def _remove_dead(self):
        if all(e.alive for e in self.entities):
            return
        self.pickups = [p for p in self.pickups if p.alive]
        self.props = [p for p in self.props if p.alive]
        self.barrels = [b for b in self.barrels if b.alive]
        self.entities = [e for e in self.entities if e.alive]

    # ── Teikning ──────────────────────────────────
    def draw(self, surf, alpha):
        lightmap = None
        addons = self.addons
        if not (self.reveal_all or self.test_room):
            self._collect_lights(alpha)
            addons.add_lights(self.lightmap)    # viðbætur á eftir ljósum leiksins
            lightmap = self.lightmap
            lightmap.set_sight(self.player.render_pos(alpha), self._sight_px)    # P30
        floor_image = self.floor_image if self._floor_image_of is self.floor else None
        self.game.renderer.draw_world(surf, self.floor, self.entities,
                                      self.camera, alpha, lightmap=lightmap,
                                      particles=self.particles,
                                      effects=self._effects(),
                                      floor_image=floor_image, layers=addons)
        addons.draw_screen(surf)                # 1280 × 720, undir damage-tölum og HUD
        if self.reveal_all:
            self._draw_room_labels(surf, alpha)
        # Lag 5: damage numbers í 1280 × 720, ofan á skalaða heiminn.
        self.damage_numbers.draw(surf, self.camera.offset(alpha))
        if self.hud is not None:
            self.hud.draw(surf, self.floor, self.player.pos, self.time_s,
                          prompt=self._prompt_text() if self.game.stack.top is self else None,
                          reveal_all=self.map_reveal,
                          map_held=self.game.input.held("map"))
        self._draw_boss_card(surf)
        self.fx.draw(surf)

    def _effects(self):
        """Emissive-lagið: svæði, Blossar, virk skot og árásarform óvina (telegraphs).

        Árásarform sjást aðeins ef uppruni þeirra er í sjónlínu (kafli 8)."""
        attacks = self.collision.attacks
        zones = self.zones
        if (attacks or zones) and not self.see_all and self.floor is not None:
            visible, tile_at = self.visible, self.floor.tile_at
            attacks = [a for a in attacks if tile_at(a.pos) in visible]
            zones = [z for z in zones if tile_at(z.pos) in visible]
        weapon = self.player.weapon if self.player is not None else None
        effects = [*zones, *self.flares, *self.projectiles.active, *attacks,
                   self.spawn_warnings]
        if weapon is not None:
            effects.append(weapon)
        return effects

    def _prompt_text(self):
        prop = self.player.target_prop if self.player is not None else None
        if prop is None or prop.prompt_key is None:
            return None
        text = strings.PROMPTS.get(prop.prompt_key)
        if not text:
            return None
        return text.format(cost=LAMP["brazier_cost"])

    def _draw_room_labels(self, surf, alpha):
        ox, oy = self.camera.offset(alpha)
        assets = self.game.assets
        for room in self.floor.rooms:
            cx, cy = room.center_px()
            pos = (int((cx - ox) * SCALE), int((cy - oy) * SCALE))
            if not (0 <= pos[0] < WINDOW[0] and 0 <= pos[1] < WINDOW[1]):
                continue
            draw_text(surf, assets, strings.ROOM_TYPES.get(room.type, room.type), pos,
                      layout.ROOM_LABEL_SIZE, layout.ROOM_COLORS.get(room.type, UI["text"]))

    def debug_info(self):
        lines = [
            strings.DEBUG["entities"].format(n=len(self.entities)),
            strings.DEBUG["enemies"].format(n=len(self.enemies)),
            strings.DEBUG["seed"].format(seed=self.seed),
            strings.DEBUG["particles"].format(n=self.particles.count),
            strings.DEBUG["damage_numbers"].format(n=self.damage_numbers.count),
        ]
        if self.floor is not None and not self.test_room:
            lines.append(strings.DEBUG["floor"].format(seed=self.floor.seed,
                                                       attempts=self.floor.attempts))
            lines.append(strings.DEBUG["biome"].format(n=self.ctx.biome_index,
                                                       name=self.ctx.biome.name))
        boss = self.boss
        if boss is not None:
            lines.append(strings.DEBUG["boss"].format(
                name=strings.ENEMY_NAMES.get(boss.boss_id, boss.boss_id), phase=boss.phase,
                hp=boss.hp, max_hp=boss.max_hp, state=boss.fsm.state))
        return lines
