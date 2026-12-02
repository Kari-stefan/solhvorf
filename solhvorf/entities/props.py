"""Props: kyrrstæðir hlutir í heiminum (kafli 20, „Entities og hlutir“).

M2: Prop (grunnklasi), Stairs (stigi niður) og Gate (hlið Boss-salar og
hurðir bardagaherbergja). M3: Brazier (eldstæði) og Barrel (lýsistunna).
M5: Chest (kista), RuneStone (rúnasteinn) og Npc (Huldukonan og Amma).

v3 · V23: Brazier.interact les kostnaðinn úr `player.stat("brazier_cost", …)` (rúnin Dagur);
leikmaður án stat greiðir LAMP["brazier_cost"]. V24 (kóðabútur, settur inn af V23):
Chest.interact margfaldar silfrið með `player.stat("chest_silver_mult", 1.0)`.

v3 · V32: Altar (Blótsteinn í stað kistu, afbrigðið blotsteinn), SecretWall (sprunginn
veggur leyniherbergis) og StaveGift (huldukona leyniherbergis sem gefur staf). Enginn
þeirra er undirklasi Chest, RuneStone né Npc (invariant I14 telur Altar sem kistu
hæðarinnar).
"""

import math
import random

import pygame
from pygame.math import Vector2

from ..config import CHEST, LAMP, PALETTE, TILE
from ..world.fov import Fov
from .entity import Entity
from ..core.pgcompat import fill_clipped  # V50: rect klipptur (X27)

# ── Fastar úr kafla 15 („Tiles, ljós og lög“), ekki í config.py ──
BAR_COLOR = PALETTE["s"]         # rimlar: #B9BED0
GATE_BEAM_COLOR = PALETTE["y"]   # slá hliðs: #FFD166
BAR_W = 2                        # breidd rimla í px
BAR_SPACING = 4                  # rimill á 4 px fresti
BAR_OFFSET = 1                   # fyrsti rimill 1 px frá brún tile
BEAM_H = 2                       # hæð þverslár í px

PROP_RADIUS = TILE / 2           # sprite (16 × 16) miðjað um pos

# Kafli 16, „Eldstæði kviknar“: ljósið vex úr 0 í fullan radíus á 300 ms.
BRAZIER_GROW_MS = 300
_TIMER_EPS = 1e-6


class Prop(Entity):
    """Kyrrstæður hlutur sem má nota með E: interact(player)."""

    prompt_key = None            # lykill í strings.PROMPTS; None = ekki hægt að nota

    def __init__(self, pos, radius=PROP_RADIUS, sprite=None):
        super().__init__(pos, radius=radius, sprite=sprite)

    def interact(self, player):
        pass

    def draw(self, surf, cam, alpha):
        # Props hoppa ekki og hafa engan skugga.
        if not self.sprite or Entity.assets is None:
            return
        sx, sy = self.screen_pos(cam, alpha)
        img = self.sprite_image()
        surf.blit(img, self.sprite_topleft(img, sx, sy))


class Stairs(Prop):
    """Stigi niður á næstu hæð."""

    prompt_key = "stairs"

    def __init__(self, pos, on_use=None):
        super().__init__(pos, sprite="stigi")
        self.on_use = on_use

    def interact(self, player):
        if self.on_use is not None:
            self.on_use()


class Gate(Prop):
    """Hlið Boss-salar (kind "gate") eða hurð bardagaherbergis (kind "door").

    Lokað hlið setur dyra-tile-in tvö í `floor.blocked`, sem stöðvar
    hreyfingu, sjónlínu og FlowField (þau lesa öll `floor.is_wall`).
    """

    def __init__(self, floor, tiles, kind="door", closed=False):
        self.floor = floor
        self.tiles = [tuple(t) for t in tiles]
        self.kind = kind
        cx = sum(tx for tx, _ in self.tiles) / len(self.tiles)
        cy = sum(ty for _, ty in self.tiles) / len(self.tiles)
        pos = Vector2((cx + 0.5) * TILE, (cy + 0.5) * TILE)
        super().__init__(pos)
        self.closed = False
        if closed:
            self.close()

    def close(self):
        self.closed = True
        self.floor.blocked.update(self.tiles)

    def open(self):
        self.closed = False
        self.floor.blocked.difference_update(self.tiles)

    def draw(self, surf, cam, alpha):
        if not self.closed:
            return                   # opið: dyra-tile-ið sést í gólfmyndinni
        bar = pygame.Color(BAR_COLOR)
        beam = pygame.Color(GATE_BEAM_COLOR)
        for tx, ty in self.tiles:
            px = tx * TILE - cam[0]
            py = ty * TILE - cam[1]
            for x in range(BAR_OFFSET, TILE, BAR_SPACING):
                fill_clipped(surf, bar, (px + x, py, BAR_W, TILE))
            if self.kind == "gate":
                fill_clipped(surf, beam, (px, py + (TILE - BEAM_H) // 2, TILE, BEAM_H))


class Brazier(Prop):
    """Eldstæði (kafli 8 og 20): kveikt fyrir LAMP["brazier_cost"] lýsi.

    `light_tiles` er sjónlína frá eldstæðinu (frozenset); nýr hlutur er búinn
    til þegar mengið breytist, svo LightMap geti borið saman með `is`.
    """

    def __init__(self, pos, floor, bus=None, lit=False):
        super().__init__(pos, sprite="eldstaedi")
        self.floor = floor
        self.bus = bus
        self.lit = False
        self.light_radius = 0.0
        self.light_tiles = frozenset()
        self._grow_ms = 0.0
        if lit:
            self.lit = True
            self.sprite = "eldstaedi_lit"
            self._grow_ms = float(BRAZIER_GROW_MS)
            self.light_radius = float(LAMP["brazier_radius"])
            self.refresh_sight()

    @property
    def prompt_key(self):
        return None if self.lit else "brazier"

    @staticmethod
    def sight_tiles():
        """Radíus sjónlínu í tiles: ceil(brazier_radius / TILE) + 1."""
        return math.ceil(LAMP["brazier_radius"] / TILE) + 1

    def refresh_sight(self):
        if self.floor is None:
            self.light_tiles = frozenset()
            return
        tx, ty = self.floor.tile_at(self.pos)
        self.light_tiles = frozenset(Fov.compute(self.floor, tx, ty, self.sight_tiles()))

    @staticmethod
    def cost_for(player):
        """V23: kostnaður eldstæðis fyrir player (stat brazier_cost; Dagur setur 5)."""
        stat = getattr(player, "stat", None)
        if stat is None:
            return LAMP["brazier_cost"]
        return stat("brazier_cost", LAMP["brazier_cost"])

    def interact(self, player):
        if self.lit:
            return
        cost = self.cost_for(player)                    # V23
        if player.lantern.spend(cost, "brazier"):
            self.ignite()
        elif self.bus is not None:
            # v3 · V10: of lítið lýsi; HUD sýnir „Of lítið lýsi (10)“ í stað [E]-ábendingar
            self.bus.emit("brazier_denied", pos=Vector2(self.pos), cost=cost)

    def _emit(self, lit):
        if self.bus is not None:
            self.bus.emit("brazier_changed", pos=Vector2(self.pos), lit=lit)

    def ignite(self):
        if self.lit:
            return
        self.lit = True
        self.sprite = "eldstaedi_lit"
        self._grow_ms = 0.0
        self.light_radius = 0.0
        self.refresh_sight()
        self._emit(True)

    def snuff(self):
        if not self.lit:
            return
        self.lit = False
        self.sprite = "eldstaedi"
        self._grow_ms = 0.0
        self.light_radius = 0.0
        self._emit(False)

    def update(self, dt):
        super().update(dt)
        if not self.lit or self._grow_ms >= BRAZIER_GROW_MS:
            return
        self._grow_ms += dt * 1000.0
        if self._grow_ms >= BRAZIER_GROW_MS - _TIMER_EPS:
            self._grow_ms = float(BRAZIER_GROW_MS)
        full = float(LAMP["brazier_radius"])
        self.light_radius = full * self._grow_ms / BRAZIER_GROW_MS

    def draw_emissive(self, surf, cam, alpha):
        # Loginn glóir í myrkri: augnalag sprite-sins.
        if not self.lit or Entity.assets is None:
            return
        sx, sy = self.screen_pos(cam, alpha)
        img = Entity.assets.sprite("eldstaedi_lit", eyes=True)
        surf.blit(img, self.sprite_topleft(img, sx, sy))


class Barrel(Prop):
    """Lýsistunna: E gefur player.stat("barrel_oil", LAMP["barrel_oil"]) lýsi og tunnan hverfur."""

    prompt_key = "barrel"

    def __init__(self, pos, bus=None):
        super().__init__(pos, sprite="tunna")
        self.bus = bus

    def interact(self, player):
        if not self.alive:
            return
        stat = getattr(player, "stat", None)
        oil = stat("barrel_oil", LAMP["barrel_oil"]) if stat is not None else LAMP["barrel_oil"]
        player.lantern.gain(oil, "barrel")
        self.alive = False
        if self.bus is not None:
            self.bus.emit("barrel_opened", pos=Vector2(self.pos))


class Chest(Prop):
    """Kista (kafli 13): E opnar hana einu sinni og sendir chest_opened.

    Kistan beitir áhrifunum ekki sjálf; RunState hlustar á chest_opened
    (silfur og lýsi)."""

    prompt_key = "chest"

    def __init__(self, pos, bus=None, rng=None):
        super().__init__(pos, sprite="kista")
        self.bus = bus
        self.rng = rng if rng is not None else random.Random()

    def interact(self, player):
        if not self.alive:
            return
        self.alive = False
        silver = self.rng.randint(*CHEST["silver"])
        if player is not None and hasattr(player, "stat"):     # ── V24 ── (V23 setur inn)
            silver = round(silver * player.stat("chest_silver_mult", 1.0))
        if self.bus is not None:
            self.bus.emit("chest_opened", pos=Vector2(self.pos), silver=silver,
                          oil=CHEST["oil"])


class RuneStone(Prop):
    """Rúnasteinn (kafli 10 og 13): E kallar á on_use(self) meðan hann er ónotaður.

    `offer` geymir tilboðið svo sama tilboð sjáist ef leikmaður lokar án vals."""

    def __init__(self, pos, on_use=None):
        super().__init__(pos, sprite="runasteinn")
        self.on_use = on_use
        self.used = False
        self.offer = None

    @property
    def prompt_key(self):
        return None if self.used else "rune_stone"

    def interact(self, player):
        if self.used or self.on_use is None:
            return
        self.on_use(self)

    def draw_emissive(self, surf, cam, alpha):
        # Rúnirnar (grænu *-pixlarnir) glóa í myrkri: augnalag sprite-sins.
        if Entity.assets is None:
            return
        sx, sy = self.screen_pos(cam, alpha)
        img = Entity.assets.sprite(self.sprite, eyes=True)
        surf.blit(img, self.sprite_topleft(img, sx, sy))


NPC_SPRITES = {"merchant": "huldukona", "amma": "amma"}
NPC_PROMPTS = {"merchant": "merchant", "amma": "amma"}


class Npc(Prop):
    """Huldukonan (kind "merchant") og Amma (kind "amma"): E kallar á on_use(self)."""

    def __init__(self, pos, kind="merchant", on_use=None):
        super().__init__(pos, sprite=NPC_SPRITES[kind])
        self.kind = kind
        self.on_use = on_use

    @property
    def prompt_key(self):
        return NPC_PROMPTS.get(self.kind)

    def interact(self, player):
        if self.on_use is not None:
            self.on_use(self)


# ── V32 ── Blótsteinn, leyniveggur og gjöf huldukonunnar
class Altar(Prop):
    """Blótsteinn (afbrigði kistuherbergis): E kallar á on_use(self) þar til ein fórn hefur
    verið færð (`used`)."""

    prompt_key_open = "v32_altar"

    def __init__(self, pos, on_use=None):
        super().__init__(pos, sprite="v32_blotsteinn")
        self.on_use = on_use
        self.used = False
        self.choice = None              # fórnin sem var færð ("hp", "oil", "silver")

    @property
    def prompt_key(self):
        return None if self.used else self.prompt_key_open

    def interact(self, player):
        if self.used or self.on_use is None:
            return
        self.on_use(self)

    def draw_emissive(self, surf, cam, alpha):
        # Glóðin í skálinni sést í myrkri meðan engin fórn hefur verið færð.
        if self.used or Entity.assets is None:
            return
        sx, sy = self.screen_pos(cam, alpha)
        img = Entity.assets.sprite(self.sprite, eyes=True)
        surf.blit(img, self.sprite_topleft(img, sx, sy))


class SecretWall(Prop):
    """Sprunginn veggur leyniherbergis (á veggreit opsins). Engin E-aðgerð: Blossi innan
    `flare_px` eða `hits` högg opna hann (viðbótin v32_herbergi). Teiknar ekkert sjálfur
    (glitrið er í emissive-lagi viðbótarinnar, aðeins í ljósi eldstæðis eða Blossa)."""

    def __init__(self, pos, secret, hits_needed=3):
        super().__init__(pos)
        self.secret = secret
        self.hits = 0
        self.hits_needed = int(hits_needed)

    @property
    def opened(self):
        return bool(getattr(self.secret, "opened", False))

    def hit(self):
        """Eitt högg; True þegar höggin eru orðin nógu mörg."""
        if self.opened:
            return False
        self.hits += 1
        return self.hits >= self.hits_needed

    def draw(self, surf, cam, alpha):
        return


class StaveGift(Prop):
    """Huldukona leyniherbergis sem gefur staf (EKKI Npc: einn Npc á hæð, I14). E kallar á
    on_use(self) einu sinni."""

    def __init__(self, pos, on_use=None):
        super().__init__(pos, sprite="huldukona")
        self.on_use = on_use
        self.used = False

    @property
    def prompt_key(self):
        return None if self.used else "v32_gift"

    def interact(self, player):
        if self.used or self.on_use is None:
            return
        self.on_use(self)
