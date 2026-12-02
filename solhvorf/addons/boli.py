"""P22 · Þorgeirsboli (áfangi 2): valfrjáls áskorun á 2. og 3. hæð.

Á BOLI["biomes"] (2. og 3. hæð), með líkum BOLI["chance"] á hæð, liggur húð (stór,
dökk kálfshúð með daufri rauðleitri gufu) á lausu gólfi í STÆRSTA bardagaherbergi
hæðarinnar: ekki við dyr, eldstæði, tunnur né aðra hluti. Hún er óvirk þar til
herbergið er hreinsað; þá ábendingin „[E] Toga í húðina“. Það er val:

  togað   borðinn „Þú heyrir baul í myrkrinu.“, jörðin titrar (trauma og húðin
          skelfur) og rauð spawn-viðvörun blikkar í dimmasta horni herbergisins
          (fjærst Sunnu og logandi eldstæðum) í BOLI["arrive_ms"].
  kemur   Þorgeirsboli (spawn_enemy) í horninu, bundinn við herbergið (bind_room):
          hann hleypur að húðinni og bítur í hana (hún festist við halann), svo hefst
          bardaginn. Engar hurðir læsast og bardaginn er ekki hluti af bylgjum.
  dauður  húðin liggur eftir, köld, þar sem hann féll (ekkert hægt að gera við hana).

Ákvarðanir um hvar og hvort nota eigin random.Random úr run.ctx.seed, hæð og salti
(ALDREI run.rng). Blossi (flare_used) brennir slóð allra bola innan FLARE["radius"].
Slóðin (TrailZone í run.zones) er teiknuð hér sem dökk, rök rák sem dofnar.
"""

import math
import random

import pygame
from pygame.math import Vector2

from .. import strings
from ..combat.collision import draw_telegraph_ring, telegraph_blink_on
from ..config import BOLI, COLORS, FLARE, TILE
from ..entities.enemies.thorgeirsboli import Thorgeirsboli
from ..entities.entity import Entity
from ..entities.props import Prop
from ..sprites import EXTRA_SPRITES
from ..world.floor import T_FLOOR
from . import Addon
from ..core.pgcompat import fill_clipped  # V50: rect klipptur (X27)

# ══ Gögn pakkans eru í config.py (BOLI), strings.py (PROMPTS["boli_hide"], BANNERS["boli"])
# og sprites.py (kafli P22 í EXTRA_SPRITES: b_hud). Þorgeirsboli er skráður í
# entities/enemies/__init__.py og hreyfistíll hans í render/anim.py.
BOLI_ID = "thorgeirsboli"
HIDE_SPRITE = "b_hud"
PROMPT_KEY = "boli_hide"
_MASK = 0xFFFFFFFFFFFF
FRESH_BIOME = 2                 # V21: nýopnaður Þorgeirsboli kemur örugglega á 2. hæð

# ── Útlit (ekki spilun) ──
RING_PX = 11                    # spawn-viðvörunin (stærri en venjulegar: stór vera)
SHAKE_PX = 1
SHAKE_MS = 50
VAPOR_COLOR = (70, 22, 26)      # dauf rauðleit gufa (ADD-lagið; langt frá #FF3B4E)
VAPOR_WISPS = 4
VAPOR_RISE_PX = 14
VAPOR_MS = 1800
TRAIL_LEVELS = 6                # dofnunarþrep rákarinnar (cache)
TRAIL_DARK = (12, 13, 19)       # rök rák: dekkri en gólfið ...
TRAIL_SHEEN = (92, 98, 116)     # ... með blautum glampa
TRAIL_SHEEN_PX = 3


# ══ Ákvarðanir (hrein föll; prófuð án RunState) ═════
def boli_rng(seed, biome_index, salt):
    b = BOLI
    return random.Random((int(seed) * b["seed_mul"] + int(biome_index) * b["floor_mul"]
                          + int(salt)) & _MASK)


def largest_combat_room(floor):
    rooms = [r for r in floor.rooms if r.type == "combat"]
    if not rooms:
        return None
    return max(rooms, key=lambda r: (r.w * r.h, -r.index))


def _blocked(floor, extra=()):
    """Tiles sem húðin má ekki vera nálægt: eldstæði, tunnur, súlur og aðrir hlutir."""
    out = set(floor.barrels)
    for room in floor.rooms:
        out.update(room.braziers)
        for px, py in room.pillars:
            out.update({(px, py), (px + 1, py), (px, py + 1), (px + 1, py + 1)})
    out.update(extra)
    return out


def hide_tiles(floor, room, extra=()):
    """Lausir staðir fyrir húðina (tvö tile hlið við hlið: (tx, ty) og (tx + 1, ty)),
    raðað eftir hnitum."""
    b = BOLI
    blocked = _blocked(floor, extra)
    doors = [t for door in room.doors for t in door]
    cx, cy = room.center_tile()
    eg, fg, dg, cg = b["edge_gap"], b["feature_gap"], b["door_gap"], b["center_gap"]
    out = []
    for ty in range(room.y + eg, room.y + room.h - eg):
        for tx in range(room.x + eg, room.x + room.w - eg - 1):
            if abs(tx - cx) <= cg and abs(ty - cy) <= cg:
                continue
            ok = True
            for x in (tx, tx + 1):
                if floor.tiles[ty][x] != T_FLOOR or floor.is_wall(x, ty):
                    ok = False
                    break
                if any(abs(x - dx) + abs(ty - dy) < dg for dx, dy in doors):
                    ok = False
                    break
                if any(max(abs(x - bx), abs(ty - by)) < fg for bx, by in blocked):
                    ok = False
                    break
            if ok:
                out.append((tx, ty))
    return out


def plan_hide(floor, seed, biome_index, extra=(), force=False):
    """Staður húðarinnar: dict(room, pos=Vector2, tiles) eða None.

    Aðeins á BOLI["biomes"]; fyrst líkurnar BOLI["chance"] (`force` sleppir þeim, aðeins
    senur og próf), svo slembinn laus staður í stærsta bardagaherberginu."""
    b = BOLI
    if int(biome_index) not in b["biomes"]:
        return None
    rng = boli_rng(seed, biome_index, b["salt"])
    roll = rng.random()
    if roll >= b["chance"] and not force:
        return None
    room = largest_combat_room(floor)
    if room is None:
        return None
    tiles = hide_tiles(floor, room, extra)
    if not tiles:
        return None
    tx, ty = rng.choice(tiles)
    return {"room": room, "pos": Vector2((tx + 1) * TILE, (ty + 0.5) * TILE),
            "tiles": ((tx, ty), (tx + 1, ty))}


def darkest_corner(floor, room, lights, blocked=()):
    """Miðja þess horn-tile (BOLI["corner_inset"] inn frá brún) sem er fjærst
    næsta ljósi (Sunna, logandi eldstæði); laust gólf. Vector2."""
    k = BOLI["corner_inset"]
    corners = [(room.x + k, room.y + k), (room.x + room.w - 1 - k, room.y + k),
               (room.x + k, room.y + room.h - 1 - k),
               (room.x + room.w - 1 - k, room.y + room.h - 1 - k)]
    blocked = set(blocked)

    def open_tile(t):
        tx, ty = t
        return (room.contains_tile(tx, ty) and floor.is_floor_tile(tx, ty)
                and not floor.is_wall(tx, ty) and t not in blocked)

    def score(t):
        c = Vector2((t[0] + 0.5) * TILE, (t[1] + 0.5) * TILE)
        if not lights:
            return 0.0
        return min((c - Vector2(p)).length() for p in lights)

    best = None
    for corner in sorted(corners, key=lambda t: (-score(t), t)):
        if open_tile(corner):
            best = corner
            break
    if best is None:
        free = [t for t in room.interior_tiles() if open_tile(t)]
        if not free:
            return Vector2(room.center_px())
        best = max(free, key=lambda t: (score(t), t))
    return Vector2((best[0] + 0.5) * TILE, (best[1] + 0.5) * TILE)


# ══ Húðin sem hlutur ═══════════════════════════════
class BoliHide(Prop):
    """Kálfshúðin á gólfinu. Viðbótin teiknar hana (á gólflaginu, undir verum)."""

    def __init__(self, pos, addon, room):
        super().__init__(pos)
        self.addon = addon
        self.room = room
        self.state = "lying"            # "lying" | "pulled" | "taken" | "cold"

    @property
    def active(self):
        return self.state == "lying" and self.room.state == "cleared"

    @property
    def prompt_key(self):
        return PROMPT_KEY if self.active else None

    def interact(self, player):
        if self.active:
            self.addon.pull()

    def draw(self, surf, cam, alpha):
        """Teiknuð af viðbótinni (draw_floor)."""


# ══ Viðbótin ═══════════════════════════════════════
class BoliAddon(Addon):
    order = 80

    def __init__(self, run):
        super().__init__(run)
        self._bus = None
        self._trail_cache = {}
        self._clear()

    def _clear(self):
        self.plan = None
        self.hide = None
        self.state = None               # None | "lying" | "arriving" | "fight" | "done"
        self.arrive_ms = 0.0
        self.corner = None
        self.boli = None
        self.t_ms = 0.0
        self.pulls = 0

    # ── Krókar ────────────────────────────────────
    def on_enter(self):
        bus = self.run.bus
        self._bus = bus
        if bus is not None:
            bus.subscribe("flare_used", self._on_flare_used, owner=self)

    def on_exit(self):
        if self._bus is not None:
            self._bus.unsubscribe_owner(self)
        self._bus = None
        self._clear()

    def on_floor(self):
        self._clear()
        self.place()

    def _prop_tiles(self):
        run, floor = self.run, self.run.floor
        return {floor.tile_at(p.pos) for p in run.props
                if p.alive and not isinstance(p, BoliHide)}

    def place(self, force=False):
        """Húðin á hæðinni (eftir plan_hide). `force` (senur og próf): líkunum sleppt."""
        run = self.run
        floor = run.floor
        if run.test_room or floor is None or not floor.rooms:
            return None
        if self.hide is not None:
            if self.hide in run.props:
                run.props.remove(self.hide)
            if self.hide in run.entities:
                run.entities.remove(self.hide)
        self.hide = None
        self.state = None
        # V21: engin húð meðan Þorgeirsboli er læstur; nýopnaður kemur á 2. hæð (force).
        from ..meta.unlocks import gate_of
        gate = gate_of(run)
        if not gate.open_all:
            if not gate.is_open("enemy", BOLI_ID):
                self.plan = None
                return None
            if run.ctx.biome_index == FRESH_BIOME and BOLI_ID in gate.fresh("enemy"):
                force = True
        plan = plan_hide(floor, run.ctx.seed, run.ctx.biome_index,
                         extra=self._prop_tiles(), force=force)
        self.plan = plan
        if plan is None:
            return None
        self.hide = BoliHide(plan["pos"], self, plan["room"])
        self.state = "lying"
        run.props.append(self.hide)
        run.entities.append(self.hide)
        return self.hide

    def pull(self):
        """Sunna togar í húðina: borði, titringur og spawn-viðvörun í dimmasta horninu."""
        hide = self.hide
        if hide is None or not hide.active:
            return False
        run = self.run
        hide.state = "pulled"
        self.state = "arriving"
        self.arrive_ms = 0.0
        self.pulls += 1
        room = hide.room
        lights = [Vector2(run.player.pos)] if run.player is not None else []
        lights += [Vector2(b.pos) for b in run.braziers
                   if b.lit and room.contains_tile(*run.floor.tile_at(b.pos))]
        self.corner = darkest_corner(run.floor, room, lights, self._prop_tiles())
        hud = getattr(run, "hud", None)
        if hud is not None:
            hud.banner(strings.BANNERS["boli"], ms=hud.long_banner_ms())  # V10
        cam = getattr(run, "camera", None)
        if cam is not None:
            cam.add_trauma(BOLI["shake_trauma"])
        if self._bus is not None:
            # ── V37 ── baulið (v_thorgeirsboli) með borðanum; áhlaupið heldur telegraph
            self._bus.emit("enemy_alerted", enemy_id=BOLI_ID, pos=Vector2(self.corner))
        return True

    def _arrive(self):
        run = self.run
        hide = self.hide
        boli = run.spawn_enemy(BOLI_ID, self.corner)
        boli.bind_room(hide.room)
        boli.loot_rng = boli_rng(run.ctx.seed, run.ctx.biome_index, BOLI["salt_loot"])
        boli.hide_on = False
        boli.fetch_target = Vector2(hide.pos)
        boli.on_fetched = self._on_fetched
        boli.fsm.set_state("fetch")
        boli.alerted = True             # ── V37 ── baulið heyrðist þegar togað var
        self.boli = boli
        self.state = "fight"
        return boli

    def _on_fetched(self, boli):
        if self.hide is not None:
            self.hide.state = "taken"

    def update(self, dt):
        ms = dt * 1000.0
        self.t_ms += ms
        state = self.state
        if state == "arriving":
            self.arrive_ms += ms
            if self.arrive_ms >= BOLI["arrive_ms"] - 1e-6:
                self._arrive()
        elif state == "fight":
            boli = self.boli
            if boli is None:
                return
            if not boli.dead:
                boli.clamp_to_room()        # eftir sundurýtingu óvina (CollisionSystem)
                return
            self.state = "done"
            hide = self.hide
            if hide is not None:
                hide.pos = Vector2(boli.hide_pos if boli.hide_on else hide.pos)
                hide.state = "cold"
            boli.clear_trail()

    # ── Atburðir ──────────────────────────────────
    def _on_flare_used(self, pos=None, **_):
        if pos is None:
            return
        for e in list(self.run.enemies) + list(self.run.spawn_queue):
            if isinstance(e, Thorgeirsboli) and e.alive:
                e.burn_trail(pos, FLARE["radius"])

    # ── Teikning ──────────────────────────────────
    def _seen(self, pos):
        run = self.run
        if run.see_all or run.floor is None:
            return True
        return run.floor.tile_at(pos) in run.visible

    def _trail_stamp(self, r, level, seq):
        """Rök rák: óreglulegur dökkur blettur með blautum glampa (cache eftir radíus,
        dofnunarþrepi og mynstri)."""
        variant = seq % 4
        key = (r, level, variant)
        img = self._trail_cache.get(key)
        if img is not None:
            return img
        size = 2 * r + 1
        img = pygame.Surface((size, size), pygame.SRCALPHA)
        rng = random.Random(r * 131 + variant * 7)
        a_core = int(200 * level / TRAIL_LEVELS)
        for y in range(size):
            for x in range(size):
                dx, dy = x - r, (y - r) * 1.35
                d = math.hypot(dx, dy)
                edge = r * (0.78 + 0.22 * math.sin(math.atan2(dy, dx) * 3 + variant))
                if d > edge:
                    continue
                k = 1.0 - (d / max(1.0, edge)) ** 2
                a = int(a_core * (0.45 + 0.55 * k))
                img.set_at((x, y), (*TRAIL_DARK, a))
        for _ in range(TRAIL_SHEEN_PX):
            x = r + rng.randint(-r // 2, r // 2)
            y = r + rng.randint(-r // 3, r // 3)
            img.set_at((x, y), (*TRAIL_SHEEN, int(150 * level / TRAIL_LEVELS)))
        self._trail_cache[key] = img
        return img

    def draw_floor(self, surf, cam, alpha):
        run = self.run
        if Entity.assets is None or self.state is None:
            return
        boli = self.boli
        if boli is not None and boli.trail:
            vr = max(2, int(boli.cfg["trail_radius"]) - 2)
            for z in boli.trail:
                if not z.alive:
                    continue
                level = max(1, min(TRAIL_LEVELS, math.ceil(z.life * TRAIL_LEVELS)))
                img = self._trail_stamp(vr, level, z.seq)
                surf.blit(img, (round(z.pos.x - cam[0]) - vr, round(z.pos.y - cam[1]) - vr))
        hide = self.hide
        if hide is None or hide.state == "taken":
            return
        img = Entity.assets.sprite(HIDE_SPRITE)
        w, h = img.get_size()
        dx = 0
        if hide.state == "pulled":
            dx = SHAKE_PX if int(self.arrive_ms // SHAKE_MS) % 2 else -SHAKE_PX
        surf.blit(img, (round(hide.pos.x - cam[0] - w / 2) + dx,
                        round(hide.pos.y - cam[1] - h / 2)))

    def draw_emissive(self, surf, cam, alpha):
        hide = self.hide
        if hide is None:
            return
        if hide.state in ("lying", "pulled") and self._seen(hide.pos):
            self._draw_vapor(surf, cam, hide.pos)
        if self.state == "arriving" and self.corner is not None and self._seen(self.corner):
            if telegraph_blink_on(self.arrive_ms):      # ── V19 ── blikk af: stöðugt
                c = (round(self.corner.x - cam[0]), round(self.corner.y - cam[1]))
                draw_telegraph_ring(surf, pygame.Color(COLORS["danger"]), c,   # ── V19 (J) ──
                                    RING_PX)

    def _draw_vapor(self, surf, cam, pos):
        """Dauf rauðleit gufa sem stígur upp af húðinni (fáir pixlar á ADD-laginu)."""
        for i in range(VAPOR_WISPS):
            f = ((self.t_ms + i * VAPOR_MS / VAPOR_WISPS) % VAPOR_MS) / VAPOR_MS
            x = pos.x - 7 + i * 5 + math.sin(f * 6.0 + i) * 2
            y = pos.y - 2 - f * VAPOR_RISE_PX
            k = math.sin(math.pi * f)
            c = tuple(int(v * k) for v in VAPOR_COLOR)
            sx, sy = round(x - cam[0]), round(y - cam[1])
            fill_clipped(surf, c, (sx, sy, 1, 2), special_flags=pygame.BLEND_RGB_ADD)
            surf.fill(tuple(v // 2 for v in c), (sx + 1, sy - 1, 1, 1),
                      special_flags=pygame.BLEND_RGB_ADD)


ADDON = BoliAddon
