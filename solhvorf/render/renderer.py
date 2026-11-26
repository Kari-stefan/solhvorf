"""Renderer: teiknar heiminn í lögum (kafli 15, laga-taflan).

Lag 0 gólf og veggir, lag 1 verur raðaðar eftir y, lag 2 lightmap
(BLEND_RGB_MULT), lag 3 emissive (BLEND_RGB_ADD), lag 4 skölun
640 × 360 → 1280 × 720. Lög 5–7 teikna game states sjálf.

Lag 3 fær líka agnir (ParticleSystem) og sjónræn áhrif (`effects`).

Sjónlínumaskinn er hluti af LightMap (render/lighting.py). `lightmap=None`
þýðir full birta og engin þoka (prufuherbergi og F6).
"""

import pygame

from ..config import VIEW, WINDOW

BLACK = (0, 0, 0)


class Renderer:
    def __init__(self, assets):
        self.assets = assets
        self.world = pygame.Surface(VIEW)
        self.emissive = pygame.Surface(VIEW)

    def draw_world(self, screen, floor, entities, camera, alpha, lightmap=None,
                   particles=None, effects=(), floor_image=None, layers=None):
        """`particles` (ParticleSystem) og `effects` (hlutir með
        draw_emissive(surf, cam, alpha), t.d. hringur Blossa) fara í lag 3.

        `floor_image` (áfangi 2) er teiknað í stað `floor.surface` ef gefið.
        `layers` (AddonHost) fær draw_floor eftir gólf, draw_over eftir verur og
        draw_emissive í lag 3 á undan ögnum."""
        world = self.world
        ox, oy = camera.offset(alpha)
        cam = (ox, oy)

        # Lag 0: gólf og veggir, eitt blit.
        world.fill(BLACK)
        if floor_image is not None:
            world.blit(floor_image, (-ox, -oy))
        elif floor is not None and floor.surface is not None:
            world.blit(floor.surface, (-ox, -oy))
        if layers is not None:
            layers.draw_floor(world, cam, alpha)

        # Lag 1: hlutir og verur, raðað eftir y.
        alive = sorted((e for e in entities if e.alive), key=lambda e: e.pos.y)
        for e in alive:
            e.draw(world, cam, alpha)
        if layers is not None:
            layers.draw_over(world, cam, alpha)

        # Lag 2: lightmap × (BLEND_RGB_MULT), með sjónlínumaska.
        if lightmap is not None:
            lightmap.apply(world, cam)

        # Lag 3: emissive + (BLEND_RGB_ADD).
        emissive = self.emissive
        emissive.fill(BLACK)
        for e in alive:
            e.draw_emissive(emissive, cam, alpha)
        for fx in effects:
            fx.draw_emissive(emissive, cam, alpha)
        if layers is not None:
            layers.draw_emissive(emissive, cam, alpha)
        if particles is not None:
            particles.draw(emissive, cam)
        world.blit(emissive, (0, 0), special_flags=pygame.BLEND_RGB_ADD)

        # Lag 4: skölun ×2 (nearest).
        pygame.transform.scale(world, WINDOW, screen)
