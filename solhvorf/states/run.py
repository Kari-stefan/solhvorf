"""RunState: runið sjálft (kafli 21 og 22).

M2: alvöru hæð úr seed (FloorGenerator), sjónlína (Fov), FlowField,
Props (hlið, hurðir og stigi), minimap, Tab-kort og F6 (debug).

`test_room=True` heldur prufuherbergi M1: Floor(24, 16) með 20 × 12 tiles af
gólfi í (2, 2)–(21, 13), 2 tiles af vegg allt í kring og þremur 2 × 2
súlum; engin þoka, ekkert minimap og enginn stigi.
"""

import pygame
from pygame.math import Vector2

from .. import config, strings
from ..config import PLAYER, SCALE, TILE, UI, WINDOW, WORLD
from ..core.camera import Camera
from ..core.input import BUFFERED_ACTIONS
from ..entities.player import Player
from ..entities.props import Gate, Stairs
from ..ui import layout
from ..ui.minimap import Minimap
from ..ui.widgets import draw_text, draw_text_spec
from ..world.biome import Biome
from ..world.floor import Floor, T_FLOOR, T_WALL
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
SECONDS_PER_MINUTE = 60


def build_test_floor():
    floor = Floor(*TEST_FLOOR_SIZE)
    floor.fill_rect(*TEST_ROOM, T_FLOOR)
    for tx, ty in TEST_PILLARS:
        floor.fill_rect(tx, ty, TEST_PILLAR_SIZE, TEST_PILLAR_SIZE, T_WALL)
    return floor


def format_time(seconds):
    total = int(seconds)
    return f"{total // SECONDS_PER_MINUTE:02d}:{total % SECONDS_PER_MINUTE:02d}"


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
        self._dim = None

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
        if self.game is not None:
            self.minimap = Minimap(self.game.assets)
        if self.test_room:
            self._load_test_room()
        else:
            self.load_floor()

    def _start_player(self, pos):
        self.player = Player(Vector2(pos), self.floor)
        self.camera = Camera()
        self.camera.set_bounds(self.floor.w * TILE, self.floor.h * TILE)
        self.camera.follow(self.player.pos)
        self.camera.snap()

    def _clear_buffer(self):
        if self.game is not None:
            for action in BUFFERED_ACTIONS:
                self.game.input.consume(action)

    def _load_test_room(self):
        self.floor = build_test_floor()
        if self.game is not None:
            self.game.renderer.clear_visibility()
            self.game.assets.floor_surface(self.floor, Biome.get(TEST_BIOME))
        rx, ry, rw, rh = TEST_ROOM
        self._start_player(((rx + rw / 2) * TILE, (ry + rh / 2) * TILE))
        self.props = []
        self.entities = [self.player]
        self.visible = set()
        self._last_tile = None
        self._clear_buffer()

    def load_floor(self):
        """Býr til hæð ctx.biome_index og allt sem henni fylgir."""
        ctx = self.ctx
        floor = FloorGenerator().generate(ctx.seed, ctx.biome_index)
        self.floor = floor
        if self.game is not None:
            self.game.renderer.clear_visibility()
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
        self.props = props
        self.entities = [self.player] + props

        self.visible = set()
        self.reveal_all = self.reveal_all and config.DEBUG
        self._last_tile = None
        self._update_sight()
        self._clear_buffer()

    def next_floor(self):
        """Stiginn: skipt um hæð í lok update (aldrei í miðri uppfærslu)."""
        self._pending_next_floor = True

    def _do_next_floor(self):
        self._pending_next_floor = False
        if self.ctx.next_biome():
            self.load_floor()
        else:
            # Eftir 3. hæð: aðalvalmynd (VictoryState kemur í M7).
            from .main_menu import MainMenuState
            self.game.stack.switch(MainMenuState(self.game))

    # ── Inntak ────────────────────────────────────
    def handle_input(self, inp):
        if inp.pressed("pause"):
            from .pause import PauseState
            self.game.stack.push(PauseState(self.game), run=self)
            return
        if config.DEBUG and inp.pressed("debug_reveal"):
            self.reveal_all = not self.reveal_all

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
        if self.game is not None:
            self.game.renderer.set_visibility(floor, visible, floor.seen)

    def update(self, dt):
        inp = self.game.input
        player = self.player

        # 1. Input
        player.move_input = inp.move_vector()
        player.aim = inp.aim_world(self.camera.offset())
        if inp.buffered("dash") and player.can_dash():
            player.dash()
            inp.consume("dash")
        player.target_prop = self._nearest_prop()
        if inp.buffered("interact") and player.target_prop is not None:
            player.interact()
            inp.consume("interact")

        # 2. Player
        player.update(dt)

        # 6. Props
        for prop in self.props:
            prop.update(dt)

        # 7. Fov og FlowField
        self._update_sight()

        # 8. Camera
        self.camera.update(dt)
        self.camera.follow(player.pos)

        self.ctx.time_s += dt

        if self._pending_next_floor:
            self._do_next_floor()

    # ── Teikning ──────────────────────────────────
    def draw(self, surf, alpha):
        fog = not (self.reveal_all or self.test_room)
        self.game.renderer.draw_world(surf, self.floor, self.entities,
                                      self.camera, alpha, fog=fog)
        if self.reveal_all:
            self._draw_room_labels(surf, alpha)
        self._draw_prompt(surf)
        if not self.test_room:
            self._draw_minimap(surf)
        self._draw_floor_label(surf)
        if not self.test_room and self.game.input.held("map"):
            self._draw_map_overlay(surf)

    # HUD-einingar M2. Færast í HUD-klasann í M3.
    def _draw_minimap(self, surf):
        self.minimap.draw_small(surf, self.floor, self.player.pos, self.reveal_all)

    def _draw_floor_label(self, surf):
        spec = layout.HUD["floor_label"]
        assets = self.game.assets
        text = strings.HUD["floor_label"].format(n=self.ctx.biome_index,
                                                 biome=self.ctx.biome.name)
        draw_text_spec(surf, assets, text, spec, UI["text"])
        x, y = spec["pos"]
        draw_text(surf, assets, format_time(self.time_s), (x, y + spec["line_h"]),
                  spec["size"], UI["text"], spec["align"])

    def _draw_prompt(self, surf):
        prop = self.player.target_prop if self.player is not None else None
        if prop is None or prop.prompt_key is None:
            return
        text = strings.PROMPTS.get(prop.prompt_key)
        if text:
            draw_text_spec(surf, self.game.assets, text, layout.HUD["prompt"], UI["text"])

    def _draw_map_overlay(self, surf):
        if self._dim is None:
            self._dim = pygame.Surface(WINDOW, pygame.SRCALPHA)
            self._dim.fill((0, 0, 0, layout.DIM_ALPHA))
        surf.blit(self._dim, (0, 0))
        self.minimap.draw_large(surf, pygame.Rect((0, 0), WINDOW), self.floor,
                                self.player.pos, layout.TAB_MAP_SCALE, self.reveal_all)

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
        ]
        if self.floor is not None and not self.test_room:
            lines.append(strings.DEBUG["floor"].format(seed=self.floor.seed,
                                                       attempts=self.floor.attempts))
            lines.append(strings.DEBUG["biome"].format(n=self.ctx.biome_index,
                                                       name=self.ctx.biome.name))
        return lines
