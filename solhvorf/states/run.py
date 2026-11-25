"""RunState: runið sjálft (kafli 21 og 22). M1-útgáfa: prufuherbergi.

Prufuherbergið er Floor(24, 16) með 20 × 12 tiles af gólfi í (2, 2)–(21, 13),
2 tiles af vegg allt í kring og þremur 2 × 2 súlum. Kortagerð kemur í M2.
"""

from pygame.math import Vector2

from .. import strings
from ..config import BIOMES, TILE, WORLD
from ..core.camera import Camera
from ..core.input import BUFFERED_ACTIONS
from ..entities.player import Player
from ..world.floor import Floor, T_FLOOR, T_WALL
from .base import GameState

# ── Prufuherbergi (M1), í tiles ──
TEST_FLOOR_SIZE = (24, 16)
TEST_ROOM = (2, 2, 20, 12)                       # (tx, ty, w, h) innra gólfs
TEST_PILLARS = ((6, 5), (16, 5), (11, 10))       # efri vinstri horn 2 × 2 súlna
TEST_PILLAR_SIZE = 2
TEST_BIOME = "hraun"


def build_test_floor():
    floor = Floor(*TEST_FLOOR_SIZE)
    floor.fill_rect(*TEST_ROOM, T_FLOOR)
    for tx, ty in TEST_PILLARS:
        floor.fill_rect(tx, ty, TEST_PILLAR_SIZE, TEST_PILLAR_SIZE, T_WALL)
    return floor


class RunState(GameState):
    def __init__(self, game=None):
        super().__init__(game)
        self.floor = None
        self.player = None
        self.camera = None
        self.entities = []
        self.seed = WORLD["fallback_seed"]
        self.time_s = 0.0

    # ── Líftími ───────────────────────────────────
    def enter(self, seed=None, **kwargs):
        self.seed = WORLD["fallback_seed"] if seed is None else int(seed)
        self.time_s = 0.0
        self.floor = build_test_floor()
        if self.game is not None:
            self.game.assets.floor_surface(self.floor, BIOMES[TEST_BIOME])

        rx, ry, rw, rh = TEST_ROOM
        center = Vector2((rx + rw / 2) * TILE, (ry + rh / 2) * TILE)
        self.player = Player(center, self.floor)
        self.entities = [self.player]

        self.camera = Camera()
        self.camera.set_bounds(self.floor.w * TILE, self.floor.h * TILE)
        self.camera.follow(self.player.pos)
        self.camera.snap()

        if self.game is not None:
            for action in BUFFERED_ACTIONS:
                self.game.input.consume(action)

    # ── Inntak ────────────────────────────────────
    def handle_input(self, inp):
        if inp.pressed("pause"):
            from .pause import PauseState
            self.game.stack.push(PauseState(self.game), run=self)

    # ── Uppfærsla (röð kafla 22) ──────────────────
    def update(self, dt):
        inp = self.game.input
        player = self.player

        # 1. Input
        player.move_input = inp.move_vector()
        player.aim = inp.aim_world(self.camera.offset())
        if inp.buffered("dash") and player.can_dash():
            player.dash()
            inp.consume("dash")

        # 2. Player
        player.update(dt)

        # 8. Camera
        self.camera.update(dt)
        self.camera.follow(player.pos)

        self.time_s += dt

    # ── Teikning ──────────────────────────────────
    def draw(self, surf, alpha):
        self.game.renderer.draw_world(surf, self.floor, self.entities,
                                      self.camera, alpha)

    def debug_info(self):
        return [
            strings.DEBUG["entities"].format(n=len(self.entities)),
            strings.DEBUG["seed"].format(seed=self.seed),
        ]
