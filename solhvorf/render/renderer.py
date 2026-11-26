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


def _covers(img, ox, oy, world):
    """Þekur ógegnsæ img (blittuð í (−ox, −oy)) allan `world`? Með 1 px vikmörkum svo
    námundun staðsetningar skipti ekki máli."""
    if (img.get_flags() & pygame.SRCALPHA or img.get_colorkey() is not None
            or img.get_alpha() is not None):
        return False
    w, h = img.get_size()
    vw, vh = world.get_size()
    return -ox <= -1 and -oy <= -1 and w - ox >= vw + 1 and h - oy >= vh + 1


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

        # Lag 0: gólf og veggir, eitt blit. P26: ógegnsæ gólfmynd sem þekur allan
        # heiminn kemur í stað hvers pixils, svo svarta fyllingin er óþörf (sama útkoma).
        img = floor_image
        if img is None and floor is not None:
            img = floor.surface
        if img is None or not _covers(img, ox, oy, world):
            world.fill(BLACK)
        if img is not None:
            world.blit(img, (-ox, -oy))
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
