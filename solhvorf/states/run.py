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

v3 · V04: aðferðir Boss-salar (run_boss.py), bardagaherbergja og Skuggabaldurs
(run_rooms.py), debug og álagsprófs (run_debug.py) og game feel og hlustenda
(run_feel.py) eru í mixin-klösum; fastar og hjálparklasar eru í run_parts.py.
Öll nöfn sem voru á einingastigi run.py eru flutt inn hér og endurútflutt.

v3 · V32: `load_floor` kallar á `world/templates.apply` og `world/variants.apply` strax á
eftir FloorGenerator (frá öðru runi vistunar, eða ef `layout_force` er sett: senur og
próf); `_special_props` býr til `Altar` í stað `Chest` í afbrigðinu blotsteinn;
`start_curse_fight(room, budget, curse)` byrjar bölvaða bylgju Álagabletts
(`room.state = "cursed"`) og `_finish_fight` lýkur henni með `room_cleared(cursed=True)`.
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
from ..core.pad import assist_aim                       # ── V40 ── miðunaraðstoð
from ..core.pool import ObjectPool
from ..core.rng import mix_seed
from ..entities.bosses import BOSS_CLASSES
from ..entities.enemies import ENEMY_CLASSES
from ..entities.enemies.v25_elites import ELITE_CLASSES     # ── V25 ──
from ..entities.enemies.base import HEART_HP
from ..entities.enemies.utilegumadur import STONE_COLOR, STONE_RADIUS
from ..entities.pickup import Pickup
from ..entities.player import Player
from ..entities.projectile import Projectile
from ..entities.props import Altar, Barrel, Brazier, Chest, Gate, Npc, RuneStone, Stairs
from ..guide import GuideDirector
from ..render.fx import DamageNumbers, PostFX, low_hp
from ..render.lighting import LightMap
from ..render import transitions                    # ── V41 ── iris og spjald hæðar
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
from ..world import skammdegi                      # ── V26 ──
from ..world import templates as room_templates    # ── V32 ──
from ..world import variants as room_variants      # ── V32 ──
from ..world.variety import variety_on             # ── V32 ──
from .base import GameState
from .run_boss import BossHallMixin
from .run_debug import RunDebugMixin
from .run_feel import RunFeelMixin
from .run_parts import *  # noqa: F401,F403  (endurútflutt: run_parts.__all__)
from .run_rooms import RoomFightMixin

# ── V50 (A3) ── hæðaskipti um stiga: load_floor í rammanum, bökun gólfmyndar í þeim næsta
# og gc.collect() í þar næsta (allt undir fade; aðeins teikning og sorphirða færast).
SPLIT_FLOOR_CHANGE = True

# ── V23 ── D: virkur kostnaður eldstæðis (Dagur setur 5) í ábendingu og [E]-texta
def brazier_cost_shown(player):
    """Brazier.cost_for(player) sem heiltala ef hún er heil (texti eins og áður án Dags)."""
    cost = Brazier.cost_for(player) if player is not None else LAMP["brazier_cost"]
    return int(cost) if float(cost).is_integer() else cost


# ── V20 · gögn lokaskjásins ──
V20_HITS = 5                        # summary["hits"]: síðustu 5 player_hit


def killer_lit_of(source):
    """`source.lit` banamannsins (vera eða Boss), eða sendanda skots / árásarforms
    (`source.source`); None fyrir hættur (strengir og form án sendanda)."""
    if source is None or isinstance(source, str):
        return None
    for obj in (source, getattr(source, "source", None)):
        lit = getattr(obj, "lit", None)
        if isinstance(lit, bool):
            return lit
    return None


class RunState(BossHallMixin, RoomFightMixin, RunDebugMixin, RunFeelMixin, GameState):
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
        self._split_next = False        # V50 (A3): næsta load_floor (stigi) skipt á ramma
        self._split = []                # V50: verk sem bíða ("bake1", "bake2", "gc"), eitt á ramma
        self._split_drawn = False       # V50: hæðin hefur verið teiknuð einu sinni
        self._split_updated = False     # V50: update vann frestað verk síðan síðast var teiknað
        self._split_updates = 0         # V50: uppfærslur síðan bökun var frestað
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
        self.skammdegi_level = 0        # ── V26 ── stig Skammdegis (reiknað í enter)
        # ── V32 ── sniðmát og afbrigði: `layout_force` (senur og próf) = dict með
        # "templates" (id eða {index: id}) og "variants" ({id: bool}); None = venjulegt.
        self.layout_force = None
        self.layout_ms = 0.0            # tími sniðmáta og afbrigða í síðasta load_floor
        self.curse = None               # bölvuð bylgja í gangi: dict(room, curse, …) eða None
        # Boss-salur (M6)
        self._intro_skippable = False   # Bil sleppir innkomunni (Bossinn hefur sést áður)
        self._intro_rock_ms = 0.0
        self._intro_rng = random.Random(0)
        self._hall_barrel_ms = 0.0      # tími án tunnu í salnum meðan bardaginn stendur
        self._card_band = None
        # Ábendingar (kafli 14)
        self._walked_px = 0.0           # gengið samtals í runinu („Bil: Dash“)
        self._fights_begun = 0          # bardagar sem hafa hafist í runinu
        self.guide = None               # ── V10 ── GuideDirector (búinn til í enter)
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
            # Ákvörðun C (samsetning bylgju 2): músin er ónotuð við upphaf runs
            inp = getattr(self.game, "input", None)
            if inp is not None and hasattr(inp, "mouse_used"):
                inp.mouse_used = False
        seed = WORLD["fallback_seed"] if seed is None else int(seed)
        self.addons = AddonHost(self, classes=())
        meta = getattr(self.game, "meta", None)
        self.garments = meta.snapshot() if meta is not None else None
        # ── V26 ── Skammdegi: stig runsins reiknað einu sinni við upphaf runs
        self.skammdegi_level = skammdegi.level(getattr(self.game, "save_data", None))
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
        # ── V34 ── þvingaður Boss ({hæð: boss_id}; Sim(boss=...), próf, debug)
        forced_boss = kwargs.get("forced_boss")
        if forced_boss:
            self.ctx.forced_boss = {int(k): v for k, v in dict(forced_boss).items()}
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
        self._v20_reset()                   # ── V20 ── afrek og met við upphaf runs
        if self.game is not None:
            self.minimap = Minimap(self.game.assets)
            if self.hud is not None:
                self.hud.close()
            self.hud = HUD(self.game.assets, self.game.events, self.minimap)
            self._subscribe(self.game.events)
            # ── V10 ── leiðsögnin: regluspjöld, ábendingar sem hverfa og svörun
            if self.guide is not None:
                self.guide.close()
            self.guide = GuideDirector(self)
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
        # V50 (A3): undir fade (inn í run) fer bökunin í næstu ramma eins og við stigann;
        # án fade (próf, senur) er allt í þessum ramma eins og áður.
        self._split_next = self._split_allowed() and not self.test_room and bool(
            getattr(getattr(self.game, "fx", None), "fading", False))
        try:
            self._floor_hooks()
        finally:
            self._split_next = False
        self._first_floor_card()            # ── V41 ──

    def exit(self):
        self._split = []                    # V50: frestuð verk falla niður (gc hér á eftir)
        transitions.release()               # ── V41 ── maski iris losaður
        self.addons.on_exit()
        self.ctx.rune_manager.clear()
        if self.hud is not None:
            self.hud.close()
        if self.guide is not None:          # ── V10 ──
            self.guide.close()
        scope = getattr(self, "_event_scope", None)
        if scope is not None:           # v3 · V02: allar áskriftir runsins fara
            scope.close()
            self._event_scope = None
        if self.game is not None:
            self.game.events.unsubscribe_owner(self)
            self.game.events.clear()
        self._collect_garbage()

    def _split_allowed(self):
        """V50 (A3): skipting hæðaskipta á ramma aðeins í glugga og --smoke (eins og
        gc.collect, V02); próf án glugga halda röðinni bake_floor → on_floor í sama
        ramma (tests/test_p01_addons.py)."""
        game = self.game
        if not SPLIT_FLOOR_CHANGE or game is None:
            return False
        return not getattr(game, "headless", True) or bool(getattr(game, "smoke", False))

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
        bus.subscribe("player_hit", self._v20_on_player_hit, owner=self)    # ── V20 ──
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
        Player.stat notar þetta). ── V26 ── Skammdegi breytir grunngildinu fyrst."""
        base = skammdegi.value(self.skammdegi_level, name, base)    # ── V26 ──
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
            self._v20_watch_killer(self.player)     # ── V20 ── killer_lit í summary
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
        self._apply_layout(floor)               # ── V32 ── á undan öllu öðru
        self.floor = floor
        self._cracks = [((tx + 0.5) * TILE, (ty + 0.5) * TILE)
                        for ty, row in enumerate(floor.tiles)
                        for tx, tile in enumerate(row) if tile == T_CRACK]
        if self.lightmap is not None:
            self.lightmap.clear_visibility()
        self.floor_boss()                       # ── V34 ── valið reiknað einu sinni (ctx)
        self._prepare_hall(floor)               # ── V34 ── á undan floor_surface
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
        self.floor_elite()                  # ── V25 ── Elite hæðarinnar reiknað einu sinni (ctx)
        if self.player.lantern.empty and not self.player.dead:
            self._shadow_ms = 0.0       # lýsið enn 0: 8 s niðurtalningin byrjar aftur
            # ── V37 ── shadow_warn
            self._emit("shadow_near",
                       ms=self.stat("shadow_delay_ms", LAMP["shadow_delay_ms"]))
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
        props.extend(self._hall_props(floor))   # ── V34 ── t.d. klukka Djáknans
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
        if self._split_next:
            self._split_next = False
            self._split.append("gc")        # V50 (A3): á eftir bökuninni (undir fade)
        else:
            self._collect_garbage()         # v3 · V02: gamla hæðin fer (undir fade)

    def _floor_hooks(self):
        """Lok hæðar (load_floor og prufuherbergið): nýtt afrit gólfmyndarinnar í
        floor_image, svo bake_floor(floor_image) og on_floor(). floor.surface er óbreytt.
        Í enter bíða krókarnir þar til viðbæturnar eru komnar."""
        if self._defer_floor_hooks:
            return
        self._run_split(all_tasks=True)     # V50: fyrri hæðin klárast fyrst (ef eftir er)
        floor = self.floor
        surface = floor.surface if floor is not None else None
        self.floor_image = surface.copy() if surface is not None else None
        self._floor_image_of = floor
        if self._split_next and self.floor_image is not None:
            # V50 (A3): bökunin fer í næstu tvo ramma (undir fade), hvor hluti á undan allri
            # rökfræði rammans (`update`); on_floor strax eins og áður. Aðeins teikning
            # færist: fyrsti krókurinn (detail, dýrastur) í einum, hinir í röð í næsta.
            self._split = ["bake1", "bake2"]
            self._split_drawn = False
            self._split_updates = 0
            self.addons.on_floor()
            return
        self._bake_floor_image()
        self.addons.on_floor()

    def _bake_floor_image(self):
        if self.floor_image is not None:
            self.addons.bake_floor(self.floor_image)
            if self.guide is not None:      # ── V10 ── gólfmerking (aldrei í floor.surface)
                self.guide.bake_floor(self.floor_image)

    def _bake_hooks(self, lo, hi):
        """V50: bake_floor-krókar viðbótanna lo..hi (sama röð og AddonHost.bake_floor)."""
        host = self.addons
        hooks = getattr(host, "_hooks", None)
        if hooks is None:                   # annars konar hýsill: allt í fyrsta hluta
            if lo == 0:
                host.bake_floor(self.floor_image)
            return
        for f in tuple(hooks.get("bake_floor", ()))[lo:hi]:
            if getattr(host, "guard", False):
                try:
                    f(self.floor_image)
                except Exception as exc:
                    host._fail("bake_floor", f, exc)
            else:
                f(self.floor_image)

    def _run_split(self, all_tasks=False):
        """V50 (A3): eitt frestað verk hæðaskipta á ramma: "bake1" (fyrsti bake_floor-
        krókurinn), "bake2" (hinir, gólfmerking leiðsagnar og `after_bake`) og "gc"
        (gc.collect); `all_tasks`: öll sem eftir eru (ný hæð eða run hættir)."""
        while self._split:
            task = self._split.pop(0)
            if task in ("bake1", "bake2"):
                if self._floor_image_of is self.floor and self.floor_image is not None:
                    if task == "bake1":
                        self._bake_hooks(0, 1)
                    else:
                        self._bake_hooks(1, None)
                        if self.guide is not None:      # ── V10 ── gólfmerking
                            self.guide.bake_floor(self.floor_image)
                        for addon in getattr(self.addons, "addons", ()):
                            after = getattr(addon, "after_bake", None)
                            if after is not None:
                                after()
            elif task == "gc":
                self._collect_garbage()
            if not all_tasks:
                return

    # ── V32 ── sniðmát og afbrigði hæðarinnar
    def _apply_layout(self, floor):
        """Sniðmát bardagaherbergja og afbrigði sérherbergja (world/templates.py og
        world/variants.py), aðeins ef vistunin á lokið run eða `layout_force` er sett."""
        import time
        force = self.layout_force
        self.curse = None
        if force is None and not variety_on(self):
            return
        force = force or {}
        t0 = time.perf_counter()
        ctx = self.ctx
        room_templates.apply(floor, ctx.seed, ctx.biome_index, force=force.get("templates"))
        from ..meta.unlocks import gate_of
        open_ids = gate_of(self).allowed("variant", room_variants.VARIANT_IDS)
        room_variants.apply(floor, ctx.seed, ctx.biome_index, open_ids,
                            force=force.get("variants"))
        self.layout_ms = (time.perf_counter() - t0) * 1000.0

    def _use_altar(self, altar):
        """Blótsteinn: AltarState (ein fórn)."""
        if altar.used or not self.can_open_overlay():
            return
        from .altar import AltarState
        self.game.stack.push(AltarState(self.game), run=self, altar=altar)

    def start_curse_fight(self, room, budget, curse):
        """── V32 ── Bölvuð bylgja Álagabletts í hreinsuðu herbergi: room.state = "cursed",
        hurðirnar læsast og WaveDirector byrjar með `budget`; `curse` er "myrkur",
        "tvofalt" eða "timi" (áhrifin sjálf eru í addons/v32_herbergi.py). Lokið í
        _finish_fight: room_cleared(cursed=True) og room.state = "cleared". Skilar True
        ef bardaginn hófst."""
        if room is None or self.director.active or self.player is None or self.player.dead:
            return False
        if room.type not in GATED_ROOM_TYPES or room.state != "cleared":
            return False
        cfg = room_variants.config()["alagablettur"]
        budget = int(budget)
        if curse == "tvofalt":
            budget = int(round(budget * float(cfg["double_budget_mult"])))
        room.state = "cursed"
        self.curse = {"room": room, "curse": curse, "budget": budget}
        self._lock_room = None
        self._close_gates(room, self.room_gates.get(room.index, ()))
        self._gates_changed()
        self._emit("doors_locked", index=room.index, cursed=True)
        self._fight_room = room
        self._fight_budget = budget
        director = self.director
        director.start(room, budget, self.rng, None, pool=self.fight_pool())
        if curse == "tvofalt":                  # allt í einni bylgju
            while director.waves:
                director._launch(director.waves.pop(0))
        return True

    # ── V32 ── bölvuð bylgja lýkur í RoomFightMixin._finish_fight (run_rooms.py;
    # samsetning bylgju 6: aðferðir mixin-klasanna eru ekki yfirskrifaðar, test_v04_split)

    def _special_props(self, floor):
        """Kista, rúnasteinn og Huldukonan, hvert í miðju síns herbergis (kafli 13).
        ── V32 ── Blótsteinn (Altar) í stað kistu í afbrigðinu blotsteinn."""
        out = []
        for room in floor.rooms:
            pos = room.center_px()
            if room.type == "chest" and getattr(room, "variant", None) == "blotsteinn":
                out.append(Altar(pos, on_use=self._use_altar))
            elif room.type == "chest":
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
            offer = self.ctx.rune_manager.offer(count, self.rng, source=source)   # ── V23 ──
        offer = list(offer)
        if not offer:
            return None
        from .rune_choice import RuneChoiceState
        # ── V20 ── source fer áfram: eftir Boss ("boss") hefur rúnavalið varnartíma
        self.game.stack.push(RuneChoiceState(self.game), run=self, offer=offer,
                             can_skip=can_skip, on_done=on_done, source=source)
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
            # ── V41 ── iris lokast á Sunnu, spjald hæðar, iris opnast á nýju hæðinni
            # (aðeins teikning: render/transitions.py; fading og _fade_ms óbreytt)
            transitions.fade(self.game, TIMING["stair_fade_ms"],
                             iris=transitions.player_point(self), card=self.floor_card())
            self._split_next = self._split_allowed()     # V50 (A3): bökun og gc í næstu römmum
            try:
                self.load_floor()
            finally:
                self._split_next = False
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
        """Ný vera í spawn_queue; fer í enemies (og entities) í lok skrefs (kafli 24).
        V22: enemy_spawned (hljóðið spawn), ekki fyrir Skuggabaldur."""
        # ── V25 ── Elite-afbrigði (auðkenni í ELITE_CLASSES) fær sinn klasa; enemy_spawned
        # ber enemy_id grunnverunnar og variant (eins og enemy_killed)
        classes = ELITE_CLASSES if elite and enemy_id in ELITE_CLASSES else ENEMY_CLASSES
        enemy = classes[enemy_id](self, Vector2(pos), biome_index=self.ctx.biome_index,
                                  elite=elite)
        self.spawn_queue.append(enemy)
        if enemy_id != SHADOW_ID:                       # ── V22 ──
            self._emit("enemy_spawned", enemy_id=enemy.enemy_id, pos=Vector2(pos),
                       variant=getattr(enemy, "variant_id", None))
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

    # ── Hjálparföll allra eininganna (v3 · V04: _emit og _banner) ──
    def _emit(self, event, **data):
        if self._bus is not None:
            self._bus.emit(event, **data)

    def _banner(self, key):
        if self.hud is not None:
            self.hud.banner(strings.BANNERS[key])

    # ── Dauði Sunnu og Game over (kafli 14 og 21) ──
    def _on_player_died(self, source_id=None, **_):
        if self._death_ms is not None:
            return
        self._death_ms = 0.0
        self._death_summary = self.summary(killed_by=source_id)
        self.fx.set_low_hp(False)
        # ── V41 ── iris lokast á lampann (sama alpha-ferli fade_out_alpha)
        transitions.fade_out(self.fx, TIMING["game_over_fade_ms"],
                             iris=self._death_iris_point())

    # ── V41 ── skipti milli hæða og dauði ──────────
    def floor_card(self):
        """(hæð, biome-id) spjaldsins milli hæða (render/transitions.build_card)."""
        return (int(self.ctx.biome_index), self.ctx.biome.id)

    def _death_iris_point(self):
        """Skjástaða lampans við dauðann (miðja Sunnu ef enginn logi), eða None."""
        if self.player is None or getattr(self, "camera", None) is None:
            return None
        return transitions.lamp_point(self)

    def _first_floor_card(self):
        """Spjald 1. hæðar (upphafshæðar) í upphafi runs: aðeins með game.gating (venjulegur
        leikur og --fresh), svo próf og --smoke teikni eins og áður."""
        game = self.game
        if game is None or self.test_room or getattr(game, "gating", False) is not True:
            return
        fx = getattr(game, "fx", None)
        if fx is None or not transitions._accepts(fx.start_fade, "iris"):
            return
        snapshot = getattr(fx, "_fade_snapshot", None)
        if snapshot is None:
            snapshot = game.screen.copy()
        fx.start_fade(snapshot, TIMING["stair_fade_ms"],
                      iris=transitions.player_point(self), card=self.floor_card())

    def abandon(self, full_silver=False):
        """Runið endar sem "abandoned" (leiknum lokað eða „Hætta í runi“, kafli 21):
        run_ended með silfrinu (int(silver × kept_on_death)) og hæðinni er sent og
        afhent. Ekkert gerist ef runið hefur þegar sent run_ended eða Sunna er dauð.
        Skilar True ef run_ended var sent. ── V18 ── `full_silver` (villa í leiknum,
        Game.close(full_silver=True)): silfrið óskert, óháð kept_on_death."""
        if self._ended_sent or self.game is None:
            return False
        if self.player is None or self.player.dead or self._death_ms is not None:
            return False
        self._ended_sent = True
        ctx = self.ctx
        silver = (int(ctx.silver) if full_silver          # ── V18 ── villa leiksins: óskert
                  else int(ctx.silver * SILVER["kept_on_death"]))
        self.game.events.emit("run_ended", result="abandoned", time_s=ctx.time_s,
                              silver=silver, biome=ctx.biome_index)
        self.game.events.flush()
        return True

    def end_on_close(self, full_silver=False):
        """Leiknum lokað (Game.close): run í gangi endar sem "abandoned"; hafi Sunna
        dáið en Game over ekki opnast (run_ended ósent) er "death" sent með sömu
        upphæð og Game over hefði lagt inn. Skilar True ef run_ended var sent.
        ── V18 ── `full_silver` fer áfram í abandon."""
        if self.abandon(full_silver=full_silver):       # ── V18 ──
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
    def _hint(self, hint_id, urgent=False, cost=None):
        """Sýnir ábendinguna einu sinni á ævi vistunarinnar (meta.hints_seen).

        ── V10 ── `urgent` tekur við strax (HUD.hint); `cost` (sérárás) í stað föstu
        kostnaðanna; engin ábending ef slökkt er á „Ábendingum“ (V19). Textinn fer líka
        í leiðsögnina, svo hann hverfi þegar hluturinn er gerður."""
        meta = getattr(self.game, "meta", None)
        if meta is None or self.hud is None or meta.hint_seen(hint_id):
            return False
        if not self._setting("hints", True):
            return False
        meta.mark_hint_seen(hint_id)
        if cost is None:
            cost = (FLARE["cost"] if hint_id == "flare"
                    else brazier_cost_shown(self.player))      # ── V23 ── D
        text = strings.HINTS[hint_id].format(cost=cost)
        self.hud.hint(text, urgent=urgent)
        if self.guide is not None:
            self.guide.note_hint(hint_id, text)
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
        out = {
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
        out.update(self._v20_summary())     # ── V20 ── gögn lokaskjásins
        return out

    # ── V20 · gögn lokaskjásins ───────────────────
    def _v20_reset(self):
        """Við upphaf runs: afrek og met eins og þau eru í vistuninni (ach_start,
        best_start), síðustu högg (hits) og hvort banamaðurinn var í ljósi."""
        self._v20_hits = []
        self._v20_killer_lit = None
        self._v20_ach_start = {}
        self._v20_best_start = {}
        data = getattr(self.game, "save_data", None)
        if not isinstance(data, dict):
            return
        from ..meta import next_goals
        store = data.get("achievements")
        if isinstance(store, dict):
            self._v20_ach_start = {
                aid: (bool(entry.get("unlocked")), next_goals.achievement_progress(data, aid))
                for aid, entry in store.items() if isinstance(entry, dict)}
        stats = data.get("stats") if isinstance(data.get("stats"), dict) else {}
        self._v20_best_start = {"highest_biome": int(stats.get("highest_biome") or 0),
                                "best_time_s": stats.get("best_time_s")}

    def _v20_watch_killer(self, player):
        """Banahöggið: Player.die(source) er vafið á þessu eintaki svo summary fái
        `source.lit` banamannsins (atburðurinn player_died ber aðeins source_id). Skot og
        árásarform: sá sem sendi þau (`source.source`). Hættur (strengir, form án
        sendanda): None."""
        die = player.die
        run = self

        def watched(source=None):
            run._v20_killer_lit = killer_lit_of(source)
            return die(source)

        player.die = watched

    def _v20_on_player_hit(self, amount=0, source_id=None, **_):
        """Síðustu V20_HITS högg: source_id, amount og lýsið þá."""
        lantern = getattr(self.player, "lantern", None)
        oil = float(lantern.oil) if lantern is not None else None
        hits = self._v20_hits
        hits.append({"source_id": source_id, "amount": amount, "oil": oil})
        if len(hits) > V20_HITS:
            del hits[:-V20_HITS]

    def _v20_summary(self):
        """Nýju lyklar summary: oil (lýsi við dauða), killer_lit, hits, ach_start og
        best_start."""
        lantern = getattr(self.player, "lantern", None)
        return {
            "oil": float(lantern.oil) if lantern is not None else None,
            "killer_lit": getattr(self, "_v20_killer_lit", None),
            "hits": [dict(h) for h in getattr(self, "_v20_hits", ())],
            "ach_start": dict(getattr(self, "_v20_ach_start", {})),
            "best_start": dict(getattr(self, "_v20_best_start", {})),
        }

    def _game_over(self):
        from .game_over import GameOverState
        self._pending_game_over = False
        self._ended_sent = True         # GameOverState sendir run_ended
        self.game.fade()
        self.game.stack.switch(GameOverState(self.game), summary=self._death_summary)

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
        if self.guide is not None:          # ── V10 ── neitun (Q, RMB) og Tab-ábendingin
            self.guide.handle_input(inp)

    # ── V09 ── glugginn missti fókus (Game._on_focus_lost, stillingin auto_pause)
    def on_focus_lost(self):
        """v3 · V09: Alt+Tab eða lágmörkun opnar pásu eins og Esc, ef runið er efst,
        Sunna lifir og dauðaröðin er ekki hafin."""
        game = self.game
        if game.stack.top is not self or self._death_ms is not None:
            return
        if self.player is None or self.player.dead:
            return
        from .pause import PauseState
        game.stack.push(PauseState(game), run=self)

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
            # Samsetning bylgju 3 (V14, H): auga skugganna er til eftir fyrstu sjónlínu,
            # líka þegar draw_world er kallað án RunState.draw; draw setur það nákvæmar.
            self.lightmap.set_eye(self.player.pos)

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
        if self._split:                     # V50 (A3): eitt frestað verk, á undan rökfræði
            # ekki í sama ramma og hæðin var hlaðin (þá hefur ekki verið teiknað); án
            # teikningar (--smoke-nodraw, --play) í annarri uppfærslu eftir hleðslu
            self._split_updates += 1
            if self._split_drawn or self._split_updates >= 2:
                self._run_split()
                self._split_updated = True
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
        player.aim = inp.aim_world(self.camera.offset(), player.pos, player.facing)  # ── V40 ──
        if getattr(inp, "device", None) == "pad" and inp.aim_assist:     # ── V40 ── aðstoð
            player.aim = assist_aim(player, self.enemies, self.boss) or player.aim  # ── V40 ──
        # Ákvörðun C (samsetning bylgju 2): stefnan fylgir miðun aðeins eftir að músin var
        # notuð í runinu, annars síðustu hreyfingu (aðeins útlit)
        player.look_from_aim = getattr(inp, "mouse_used", True)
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
        if self.guide is not None:          # ── V10 ── spjöld, orð og kveikjur (rauntími)
            self.guide.update(dt)
        self.fx.update(dt)
        self.damage_numbers.update(dt)
        if self._death_ms is not None and not self._pending_game_over:
            self._death_ms += dt * 1000.0
            if self._death_ms >= TIMING["game_over_fade_ms"] - _TIMER_EPS_MS:
                self._pending_game_over = True
        self.addons.update_always(dt)       # viðbætur: rauntími, líka í hit stop
        self._update_shadow_voice()         # ── V37 ── urr Skuggabaldurs (rás 7)
        self._update_audio_listener()       # ── V45 ── hlustandi og eldstæði (rás 8)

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

    def _update_shadow_voice(self):
        """── V37 ── urr Skuggabaldurs á rás 7: fjarlægð hans frá Sunnu (None: enginn)."""
        audio = getattr(self.game, "audio", None)
        set_shadow = getattr(audio, "set_shadow", None)
        if set_shadow is None:
            return
        sh, player = self.shadow, self.player
        if sh is None or not sh.alive or sh.dead or player is None or player.dead:
            set_shadow(None)
        else:
            set_shadow((sh.pos - player.pos).length(), pos=sh.pos)   # ── V45 ── pan

    def _update_audio_listener(self):
        """── V45 ── hlustandinn (Sunna og miðja myndavélarinnar) og fjarlægð næsta
        logandi eldstæðis (snarkið á rás 8)."""
        audio = getattr(self.game, "audio", None)
        set_listener = getattr(audio, "set_listener", None)
        if set_listener is None:
            return
        player, cam = self.player, self.camera
        if player is None or player.dead:
            set_listener(None)
            audio.set_fire_distance(None)
            return
        if cam is not None:
            center = (cam.pos.x + cam.view[0] / 2, cam.pos.y + cam.view[1] / 2)
        else:
            center = player.pos
        set_listener(player.pos, center)
        best = None
        for b in self.braziers:
            if b.lit:
                d2 = (b.pos - player.pos).length_squared()
                if best is None or d2 < best:
                    best = d2
        audio.set_fire_distance(None if best is None else best ** 0.5)

    def _update_particles(self, dt):
        ps = self.particles
        ps.update(dt)
        player = self.player
        ox, oy = self.camera.offset()
        # Ákvörðun E (samsetning bylgju 2): glóðirnar frá loga lampans í teiknuðum ramma
        # Sunnu (Player.lamp_offset) þegar hann er til, annars eins og áður
        off = player.lamp_offset() if hasattr(player, "lamp_offset") else None
        if off is not None:
            lx, ly = player.pos.x + off[0], player.pos.y + off[1]
        else:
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
        if self._split and self._split[0] != "gc":
            # V50 (A3): bökun sem bíður fer fram hér aðeins ef update var ekki kallað síðan
            # síðast var teiknað (t.d. yfirlag efst); ekki í rammanum sem hæðin var hlaðin.
            if self._split_drawn and not self._split_updated:
                self._run_split()
            self._split_drawn = True
        self._split_updated = False
        lightmap = None
        addons = self.addons
        if not (self.reveal_all or self.test_room):
            self._collect_lights(alpha)
            addons.add_lights(self.lightmap)    # viðbætur á eftir ljósum leiksins
            lightmap = self.lightmap
            lightmap.set_sight(self.player.render_pos(alpha), self._sight_px)    # P30
            lightmap.set_eye(self.player.render_pos(alpha))     # v3 · V14: auga skugganna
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
        if self.guide is not None:          # ── V10 ── orð í heiminum og regluspjaldið
            self.guide.draw(surf, self.camera.offset(alpha))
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
        return text.format(cost=brazier_cost_shown(self.player))   # ── V23 ── D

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
