"""Renderer: teiknar heiminn í lögum (kafli 15, laga-taflan).

Lag 0 gólf og veggir, lag 1 verur raðaðar eftir y, (lög 2–3 í M3),
lag 4 skölun 640 × 360 → 1280 × 720. Lög 5–7 teikna game states sjálf.
"""

import pygame

from ..config import VIEW, WINDOW

BLACK = (0, 0, 0)


class Renderer:
    def __init__(self, assets):
        self.assets = assets
        self.world = pygame.Surface(VIEW)

    def draw_world(self, screen, floor, entities, camera, alpha):
        world = self.world
        ox, oy = camera.offset(alpha)
        cam = (ox, oy)

        # Lag 0: gólf og veggir, eitt blit.
        world.fill(BLACK)
        if floor is not None and floor.surface is not None:
            world.blit(floor.surface, (-ox, -oy))

        # Lag 1: hlutir og verur, raðað eftir y.
        alive = sorted((e for e in entities if e.alive), key=lambda e: e.pos.y)
        for e in alive:
            e.draw(world, cam, alpha)

        # Lag 2 (lightmap, BLEND_RGB_MULT) kemur í M3.
        # Lag 3 (emissive, BLEND_RGB_ADD) kemur í M3; þangað til teikna verur
        # emissive-lagið sitt beint hér.
        for e in alive:
            e.draw_emissive(world, cam, alpha)

        # Lag 4: skölun ×2 (nearest).
        pygame.transform.scale(world, WINDOW, screen)
