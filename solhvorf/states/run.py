"""RunState: runið sjálft (kafli 21 og 22).

M2: alvöru hæð úr seed (FloorGenerator), sjónlína (Fov), FlowField,
Props (hlið, hurðir og stigi), minimap, Tab-kort og F6 (debug).
M3: lampi (Lantern), LightMap (ljós og sjónlínumaski), EventBus og F7 (debug);
eldstæði (Brazier), tunnur (Barrel), pickups, agnir (ParticleSystem) og Blossi.

`test_room=True` heldur prufuherbergi M1: Floor(24, 16) með 20 × 12 tiles af
gólfi í (2, 2)–(21, 13), 2 tiles af vegg allt í kring og þremur 2 × 2
súlum; engin þoka, ekkert minimap og enginn stigi.
"""

import math

import pygame
from pygame.math import Vector2

from .. import config, strings
from ..config import (FEEL, FLARE, LAMP, PLAYER, POOLS, SCALE, TILE, TIMING, UI,
                      VIEW, WINDOW, WORLD)
from ..core.camera import Camera
from ..core.input import BUFFERED_ACTIONS
from ..entities.pickup import Pickup
from ..entities.player import Player
from ..entities.props import Barrel, Brazier, Gate, Stairs
from ..render.fx import PostFX
from ..render.lighting import LightMap
from ..render.particles import ParticleSystem
from ..ui import layout
from ..ui.hud import HUD
from ..ui.minimap import Minimap
from ..ui.widgets import draw_text
from ..world.biome import Biome
from ..world.floor import Floor, T_CRACK, T_FLOOR, T_WALL
from ..world.flow import FlowField
from ..world.fov import Fov
from ..world.generator import FloorGenerator
from ..world.run_context import RunContext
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

# ── Agnir (kafli 13 og 16), ekki í config.py ──
LAMP_EMBER_OFFSET = (4, -3)             # lampinn í hendi Sunnu (x speglast með facing)
BRAZIER_FLAME_OFFSET = (0, -7)          # loginn ofan á eldstæðinu
PICKUP_PARTICLE_COLORS = {"oil": "#FFD166", "silver": "#B9BED0"}
AMBIENT_DRIFT_SPEED = {"hraun": 12, "is": 20, "hellir": 8}   # px/s (kafli 13, Particles)
AMBIENT_DRIFT_DEG = {"hraun": -90, "is": 45, "hellir": -90}  # upp; snjór á ská niður
PARTICLE_SEED_SALT = 0x5A17             # agnir fá eigið seed út frá seed runsins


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
        self.test_room = False
        self.seed = WORLD["fallback_seed"]
        self._last_tile = None
        self._pending_next_floor = False
        self.lightmap = None
        self.hud = None
        self.fx = PostFX()
        self._cracks = []               # miðjur T_CRACK-tiles hæðarinnar (heims-px)
        self.braziers = []
        self.barrels = []
        self.pickups = []
        self.particles = ParticleSystem()
        self.flares = []                # ActiveFlare sem lýsa

    # ── time_s fylgir ctx.time_s ──────────────────
    @property
    def time_s(self):
        return self.ctx.time_s

    @time_s.setter
    def time_s(self, value):
        self.ctx.time_s = value

    # ── Líftími ───────────────────────────────────
    def enter(self, seed=None, test_room=False, **kwargs):
        seed = WORLD["fallback_seed"] if seed is None else int(seed)
        self.ctx = RunContext(seed)
        self.seed = self.ctx.seed
        self.test_room = bool(test_room)
        self.reveal_all = False
        self._pending_next_floor = False
        self.lightmap = LightMap()
        self.particles = ParticleSystem(seed=self.seed ^ PARTICLE_SEED_SALT)
        self.fx = PostFX()
        if self.game is not None:
            self.minimap = Minimap(self.game.assets)
            if self.hud is not None:
                self.hud.close()
            self.hud = HUD(self.game.assets, self.game.events, self.minimap)
            self._subscribe(self.game.events)
        if self.test_room:
            self._load_test_room()
        else:
            self.load_floor()

    def exit(self):
        if self.hud is not None:
            self.hud.close()
        if self.game is not None:
            self.game.events.unsubscribe_owner(self)
            self.game.events.clear()

    def _subscribe(self, bus):
        bus.unsubscribe_owner(self)
        bus.subscribe("flare_used", self._on_flare_used, owner=self)
        bus.subscribe("brazier_changed", self._on_brazier_changed, owner=self)
        bus.subscribe("dash_used", self._on_dash_used, owner=self)
        bus.subscribe("barrel_opened", self._on_barrel_opened, owner=self)
        bus.subscribe("pickup_taken", self._on_pickup_taken, owner=self)
        bus.subscribe("oil_changed", self._on_oil_changed, owner=self)

    @property
    def _bus(self):
        return self.game.events if self.game is not None else None

    def _reset_floor_objects(self):
        self.braziers = []
        self.barrels = []
        self.pickups = []
        self.flares = []
        self.particles.clear()

    def _start_player(self, pos):
        bus = self.game.events if self.game is not None else None
        self.player = Player(Vector2(pos), self.floor, bus=bus)
        self.camera = Camera()
        self.camera.set_bounds(self.floor.w * TILE, self.floor.h * TILE)
        self.camera.follow(self.player.pos)
        self.camera.snap()

    def _reset_hud(self):
        """Byrjun hæðar: HUD fær upphafsgildin og vignette fylgir lýsinu."""
        player = self.player
        oil = player.lantern.oil
        self.fx.set_vignette(vignette_strength(oil))
        if self.hud is not None:
            self.hud.reset(player.hp, player.max_hp, oil, self.ctx.silver,
                           self.ctx.biome_index, self.ctx.biome.name)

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
        self.entities = [self.player]
        self.visible = set()
        self._last_tile = None
        self._collect_lights()
        self._reset_hud()
        self._clear_buffer()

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

        # Props: hlið Boss-salar, hurðir bardagaherbergja (allt opið í M2) og stigi.
        props = []
        boss = floor.boss_room
        if boss is not None:
            for door in boss.doors:
                props.append(Gate(floor, door, kind="gate"))
        done = set()
        for room in floor.rooms:
            if room.type not in GATED_ROOM_TYPES:
                continue
            for door in room.doors:
                key = frozenset(door)
                if key in done:
                    continue
                done.add(key)
                props.append(Gate(floor, door, kind="door"))
        if boss is not None:
            props.append(Stairs(boss.center_px(), on_use=self.next_floor))

        # Eldstæði (kveikt í byrjunarherbergi ef biome.prelit) og tunnur.
        self._reset_floor_objects()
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
        self.props = props
        self.entities = [self.player] + props

        self.visible = set()
        self.reveal_all = self.reveal_all and config.DEBUG
        self._last_tile = None
        self._update_sight()
        self._collect_lights()
        self._reset_hud()
        self._clear_buffer()

    def next_floor(self):
        """Stiginn: skipt um hæð í lok update (aldrei í miðri uppfærslu)."""
        self._pending_next_floor = True

    def _do_next_floor(self):
        self._pending_next_floor = False
        if self.ctx.next_biome():
            self.game.fade(TIMING["stair_fade_ms"])
            self.load_floor()
        else:
            # Eftir 3. hæð: aðalvalmynd (VictoryState kemur í M7).
            from .main_menu import MainMenuState
            self.game.fade()
            self.game.stack.switch(MainMenuState(self.game))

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

    # ── Hlustendur á EventBus ─────────────────────
    @staticmethod
    def _feel(key):
        return FEEL[strings.FEEL_KEYS[key]]

    def _on_flare_used(self, pos, **_):
        tiles = None
        if not self.test_room and self.floor is not None:
            tx, ty = self.floor.tile_at(pos)
            tiles = frozenset(Fov.compute(self.floor, tx, ty,
                                          sight_radius_tiles(FLARE["radius"])))
        self.flares.append(ActiveFlare(pos, tiles))
        feel = self._feel("flare")
        self.particles.emit(feel["particles"], pos)
        if self.camera is not None:
            self.camera.add_trauma(feel["trauma"])
        self.fx.flash(FLARE_FLASH_COLOR, FLARE_FLASH_ALPHA, FLARE_FLASH_MS)

    def _on_oil_changed(self, oil, **_):
        self.fx.set_vignette(vignette_strength(oil))

    def _on_brazier_changed(self, pos, lit, **_):
        if not lit:
            return
        feel = self._feel("ignite")
        self.particles.emit(feel["particles"], Vector2(pos) + Vector2(BRAZIER_FLAME_OFFSET))
        if self.camera is not None:
            self.camera.add_trauma(feel["trauma"])

    def _on_dash_used(self, **_):
        player = self.player
        if player is None:
            return
        feel = self._feel("dash")
        self.particles.emit(feel["particles"], player.pos, direction=-player.dash_dir)
        if feel["trauma"] and self.camera is not None:
            self.camera.add_trauma(feel["trauma"])

    def _on_barrel_opened(self, pos, **_):
        if self.player is None:
            return
        self.particles.emit("pickup", pos, color=PICKUP_PARTICLE_COLORS["oil"],
                            target=self.player.pos)

    def _on_pickup_taken(self, kind, amount, pos, **_):
        player = self.player
        if player is None:
            return
        if kind == "oil":
            player.lantern.gain(amount, "pickup")
        elif kind == "silver":
            self.ctx.silver += amount
            if self._bus is not None:
                self._bus.emit("silver_changed", silver=self.ctx.silver)
        elif kind == "heart":
            player.heal(amount)
        self.particles.emit("pickup", pos, color=PICKUP_PARTICLE_COLORS.get(kind),
                            target=player.pos)

    # ── Inntak ────────────────────────────────────
    def handle_input(self, inp):
        if inp.pressed("pause"):
            from .pause import PauseState
            self.game.stack.push(PauseState(self.game), run=self)
            return
        if config.DEBUG and inp.pressed("debug_reveal"):
            self.reveal_all = not self.reveal_all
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
        visible = Fov.compute(floor, tx, ty, WORLD["fov_tiles"])
        self.visible = visible
        floor.seen |= visible
        for room in floor.rooms:
            if room.state == "unseen" and any(
                    room.contains_tile(x, y) for x, y in visible):
                room.state = "active"
        self.flow.compute(floor, tx, ty)
        if self.lightmap is not None:
            self.lightmap.set_visibility(floor, visible, floor.seen)

    def _collect_lights(self, alpha=None):
        """Byggir ljósalistann: lampinn, eldstæði, Blossar og sprungur (kafli 15).

        alpha=None notar raunstöðu Sunnu (rökfræði, is_lit) og tekur öll logandi
        eldstæði hæðarinnar með; annars teiknistöðu og aðeins það sem er nærri sýn.
        """
        lightmap = self.lightmap
        player = self.player
        lightmap.begin(self.ctx.biome.ambient)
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
        if self._cracks:
            radius = self.ctx.biome.rules.get("crack_light", 0)
            m = LIGHT_CULL_MARGIN + radius
            x0, y0 = ox - m, oy - m
            x1, y1 = ox + VIEW[0] + m, oy + VIEW[1] + m
            for cx, cy in self._cracks:
                if x0 <= cx <= x1 and y0 <= cy <= y1:
                    lightmap.add_light((cx, cy), radius, CRACK_LIGHT_COLOR, kind="crack")

    def update(self, dt):
        inp = self.game.input
        player = self.player

        # 1. Input
        player.move_input = inp.move_vector()
        player.aim = inp.aim_world(self.camera.offset())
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

        # 2. Player (Lantern brennur)
        player.update(dt)

        # 3. Er-í-ljósi: ljósalistinn með raunstöðu Sunnu
        self._collect_lights()

        # 6. Props og pickups
        for prop in self.props:
            prop.update(dt)
        for pickup in self.pickups:
            pickup.update(dt)

        # 7. Fov og FlowField
        self._update_sight()

        # 8. Particles, Blossar og Camera
        self._update_particles(dt)
        for fl in self.flares:
            fl.age_ms += dt * 1000.0
        if self.flares:
            self.flares = [fl for fl in self.flares if fl.age_ms < FLARE["light_ms"]]
        self.camera.update(dt)
        self.camera.follow(player.pos)
        if self.hud is not None:
            self.hud.update(dt)
        self.fx.update(dt)

        self.ctx.time_s += dt

        # 9. EventBus.flush()
        self.game.events.flush()

        # 10. Hreinsun: dauðir pickups og opnaðar tunnur
        self._remove_dead()

        if self._pending_next_floor:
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
                     area=(ox, oy, VIEW[0], VIEW[1]), drift=ambient_drift(biome.id))

    def _remove_dead(self):
        if all(p.alive for p in self.pickups) and all(p.alive for p in self.props):
            return
        self.pickups = [p for p in self.pickups if p.alive]
        self.props = [p for p in self.props if p.alive]
        self.barrels = [b for b in self.barrels if b.alive]
        self.entities = [e for e in self.entities if e.alive]

    # ── Teikning ──────────────────────────────────
    def draw(self, surf, alpha):
        lightmap = None
        if not (self.reveal_all or self.test_room):
            self._collect_lights(alpha)
            lightmap = self.lightmap
        self.game.renderer.draw_world(surf, self.floor, self.entities,
                                      self.camera, alpha, lightmap=lightmap,
                                      particles=self.particles, effects=self.flares)
        if self.reveal_all:
            self._draw_room_labels(surf, alpha)
        if self.hud is not None:
            self.hud.draw(surf, self.floor, self.player.pos, self.time_s,
                          prompt=self._prompt_text(),
                          reveal_all=self.reveal_all,
                          map_held=self.game.input.held("map"))
        self.fx.draw(surf)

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
            strings.DEBUG["seed"].format(seed=self.seed),
            strings.DEBUG["particles"].format(n=self.particles.count),
        ]
        if self.floor is not None and not self.test_room:
            lines.append(strings.DEBUG["floor"].format(seed=self.floor.seed,
                                                       attempts=self.floor.attempts))
            lines.append(strings.DEBUG["biome"].format(n=self.ctx.biome_index,
                                                       name=self.ctx.biome.name))
        return lines
