"""P18 · Fundir (áfangi 2): hvar og hvenær Haugbúi og Gluggagægir birtast.

Hvorugur er í pool eða í bylgjum (WaveDirector): þeir eru fundir á hæðinni.

  Haugbúi   Í kistuherberginu á um HAUNTS["haug_chance"] hæða (allar hæðir): grasi
            gróinn haugur með bláum haugaeldi við hlið kistunnar (auðséður fyrirboði:
            blátt ljós utan LIT_KINDS og logi á emissive-laginu). Þegar kistan er opnuð
            (chest_opened) kemur borðinn „Haugbúinn vaknar.“, jörðin opnast og rauð
            spawn-viðvörun blikkar á haugnum í HAUNTS["rise_ms"]; svo rís Haugbúinn
            (spawn_enemy). Engar hurðir læsast; hann fer aldrei langt frá haugnum og
            hverfur með hæðinni. Kistan sjálf er óbreytt (sama innihald, sama run.rng).
  Gluggagægir  Aðeins á hæð HAUNTS["glugg_biome"] (3. hæð), einn með líkum
            HAUNTS["glugg_chance"]: stendur í horni eins bardagaherbergjanna eða á gangi
            (ekki í Boss-sal, ekki í byrjunarherbergi), óháður bardögum og hurðum.

Ákvarðanirnar nota eigin random.Random úr run.ctx.seed, númeri hæðar og salti (ALDREI
run.rng), svo sama seed gefur sömu fundi. Blossi (flare_used) slekkur loga allra
Haugbúa innan FLARE["radius"], líka þeirra sem aðrir kölluðu á (atburðurinn
Haugaeldur í P16 kallar á spawn_enemy("haugbui", pos)).
"""

import random

import pygame
from pygame.math import Vector2

from .. import strings
from ..config import COLORS, FLARE, HAUNTS, TILE
from ..combat.collision import draw_telegraph_ring, telegraph_blink_on
from ..entities.enemies.gluggagaegir import Gluggagaegir
from ..entities.enemies.haugbui import Haugbui
from ..entities.entity import Entity
from ..world.floor import T_BONES, T_FLOOR
from ..world.moods import footprint
from . import Addon

HAUG_SPRITE = "h_haugur"
HAUG_OPEN_SPRITE = "h_haugur_opinn"
HAUG_ID = "haugbui"
GLUGG_ID = "gluggagaegir"
SPAWN_RING_PX = TILE // 2 - 1       # sama og spawn-viðvörun bylgna (states/run.py)
SHAKE_PX = 1                         # haugurinn titrar á meðan hann rís (útlit)
SHAKE_MS = 60
_MASK = 0xFFFFFFFFFFFF
_GOOD_TILES = (T_FLOOR, T_BONES)
GLUGG_OBJECT_GAP = 2                 # P28: Gluggagægir minnst 2 tiles frá öllum hlutum
HAUG_KIND = "haunt"                  # V21: tegund Haugbúa í opnunartöflunni
FRESH_BIOME = 1                      # V21: nýopnaður Haugbúi kemur örugglega á 1. hæð


# ══ Ákvarðanir (hrein föll; prófuð án RunState) ═════
def haunt_rng(seed, biome_index, salt):
    """Eigin slembiröð fundanna: úr seed, hæð og salti (aldrei run.rng)."""
    h = HAUNTS
    return random.Random((int(seed) * h["seed_mul"] + int(biome_index) * h["floor_mul"]
                          + int(salt)) & _MASK)


def _tile_ok(floor, tx, ty, blocked):
    return (floor.in_bounds(tx, ty) and floor.tiles[ty][tx] in _GOOD_TILES
            and (tx, ty) not in blocked)


def _blocked_tiles(floor):
    out = set(floor.barrels)
    for room in floor.rooms:
        out.update(room.braziers)
        for door in room.doors:
            out.update(door)
    return out


def plan_haug(floor, seed, biome_index, force=False):
    """Haugur við kistuna: dict(home=Vector2, chest=Vector2) eða None.

    Fyrst líkurnar HAUNTS["haug_chance"] (V21: `force` hunsar þær; nýopnaður Haugbúi),
    svo hlið (vinstri/hægri, slembið hvor fyrst): allir tiles undir haugnum verða að vera
    venjulegt gólf (ekki dyr, eldstæði, tunnur, sprungur eða svell)."""
    h = HAUNTS
    rng = haunt_rng(seed, biome_index, h["salt_haug"])
    if rng.random() >= h["haug_chance"] and not force:
        return None
    room = next((r for r in floor.rooms if r.type == "chest"), None)
    if room is None:
        return None
    if getattr(room, "variant", None) == "blotsteinn":     # ── V32 ── ekki við blótstein
        return None
    chest = Vector2(room.center_px())
    sides = [-1, 1]
    if rng.random() < 0.5:
        sides.reverse()
    blocked = _blocked_tiles(floor)
    hw, hh = h["haug_clear"]
    for side in sides:
        home = chest + Vector2(side * h["haug_dx"], h["haug_dy"])
        tx0, ty0 = floor.tile_at((home.x - hw, home.y - hh))
        tx1, ty1 = floor.tile_at((home.x + hw - 1, home.y + hh - 1))
        if all(room.contains_tile(tx, ty) and _tile_ok(floor, tx, ty, blocked)
               for ty in range(ty0, ty1 + 1) for tx in range(tx0, tx1 + 1)):
            return {"home": home, "chest": chest, "room": room}
    return None


def haug_tiles(floor, haug):
    """Tiles undir haugnum (HAUNTS["haug_clear"] um haug["home"])."""
    hw, hh = HAUNTS["haug_clear"]
    home = haug["home"]
    tx0, ty0 = floor.tile_at((home.x - hw, home.y - hh))
    tx1, ty1 = floor.tile_at((home.x + hw - 1, home.y + hh - 1))
    return [(x, y) for y in range(ty0, ty1 + 1) for x in range(tx0, tx1 + 1)]


def _corner_tiles(room):
    x0, y0 = room.x + 1, room.y + 1
    x1, y1 = room.x + room.w - 2, room.y + room.h - 2
    return [(x0, y0), (x1, y0), (x0, y1), (x1, y1)]


def _corridor_tiles(floor, blocked, gap):
    doors = [t for room in floor.rooms for door in room.doors for t in door]
    secret = {t for s in (getattr(floor, "secrets", None) or ()) for t in s.tiles}   # V32
    out = []
    for ty, row in enumerate(floor.tiles):
        for tx, tile in enumerate(row):
            if tile != T_FLOOR or (tx, ty) in blocked:
                continue
            if any(r.contains_tile(tx, ty) for r in floor.rooms):
                continue
            if (tx, ty) in secret:                      # ── V32 ── ekki í leyniherbergi
                continue
            if any(abs(tx - dx) + abs(ty - dy) < gap for dx, dy in doors):
                continue
            out.append((tx, ty))
    return out


def near_objects(tx, ty, avoid, gap=GLUGG_OBJECT_GAP):
    """P28 · True ef eitthvert tile í `avoid` er nær (tx, ty) en `gap` (Chebyshev)."""
    return any(max(abs(tx - x), abs(ty - y)) < gap for x, y in avoid)


def plan_glugg(floor, seed, biome_index, avoid=(), all_floors=False):
    """Staður Gluggagægis (Vector2, miðja tile) eða None: aðeins á HAUNTS["glugg_biome"],
    með líkum HAUNTS["glugg_chance"]; í horni bardagaherbergis eða á gangi, minnst
    GLUGG_OBJECT_GAP tiles (Chebyshev) frá öllum tiles í `avoid` (hlutir hæðarinnar).
    ── V26 ── all_floors (Skammdegi 10, Gluggagægir): hæðarskilyrðinu sleppt."""
    h = HAUNTS
    if not all_floors and int(biome_index) != h["glugg_biome"]:
        return None
    rng = haunt_rng(seed, biome_index, h["salt_glugg"])
    if rng.random() >= h["glugg_chance"]:
        return None
    blocked = _blocked_tiles(floor)
    avoid = {tuple(t) for t in avoid}
    corridor = rng.random() < h["glugg_corridor_chance"]

    def corners():
        out = []
        for room in sorted((r for r in floor.rooms if r.type == "combat"),
                           key=lambda r: r.index):
            out.extend(t for t in _corner_tiles(room) if _tile_ok(floor, *t, blocked))
        return out

    tiles = []
    if corridor:
        tiles = _corridor_tiles(floor, blocked, h["glugg_door_gap"])
    if not tiles:
        tiles = corners()
    if not tiles:
        return None
    pick = rng.choice(tiles)
    if near_objects(*pick, avoid):
        # P28: sami staður og áður nema hann sé of nálægt hlut; þá annar laus staður
        # (sama slembiröð), gangur fyrst ef hann var valinn, svo horn.
        ok = [t for t in tiles if not near_objects(*t, avoid)]
        if not ok and corridor:
            ok = [t for t in corners() if not near_objects(*t, avoid)]
        if not ok:
            return None
        pick = ok[rng.randrange(len(ok))]
    tx, ty = pick
    return Vector2((tx + 0.5) * TILE, (ty + 0.5) * TILE)


# ══ Viðbótin ═══════════════════════════════════════
class Haunts(Addon):
    order = 90                          # P28: á eftir events (70) og boli (80), svo
                                        # Gluggagægir sjái atburð, fund og húð (var 60)
    EVENTS = ("chest_opened", "flare_used")

    def __init__(self, run):
        super().__init__(run)
        self._bus = None
        self._clear()

    def _clear(self):
        self.haug = None                 # dict(home, chest, room) eða None
        self.haug_state = None           # None | "sleeping" | "rising" | "risen"
        self.rise_ms = 0.0
        self.haugbui = None
        self.gluggagaegir = None
        self.t_ms = 0.0

    # ── Krókar ────────────────────────────────────
    def on_enter(self):
        bus = self.run.bus
        self._bus = bus
        if bus is None:
            return
        for ev in self.EVENTS:
            bus.subscribe(ev, getattr(self, f"_on_{ev}"), owner=self)

    def on_exit(self):
        if self._bus is not None:
            self._bus.unsubscribe_owner(self)
        self._bus = None
        self._clear()

    def on_floor(self):
        self._clear()
        run = self.run
        floor = run.floor
        if run.test_room or floor is None or not floor.rooms:
            return
        seed, biome = run.ctx.seed, run.ctx.biome_index
        # V21: enginn haugur meðan Haugbúi er læstur; nýopnaður kemur á 1. hæð.
        from ..meta.unlocks import gate_of
        gate = gate_of(run)
        if gate.open_all:
            self.haug = plan_haug(floor, seed, biome)
        elif gate.is_open(HAUG_KIND, HAUG_ID):
            force = biome == FRESH_BIOME and HAUG_ID in gate.fresh(HAUG_KIND)
            self.haug = plan_haug(floor, seed, biome, force=force)
        if self.haug is not None:
            self.haug_state = "sleeping"
        # P28: viðbótin keyrir á eftir events og boli (order), svo atburður, fundur og
        # húð eru komin í run.props: Gluggagægir stendur aldrei nær þeim en 2 tiles.
        self.place_glugg()

    def object_tiles(self):
        """Tiles allra hluta hæðarinnar (run.props, haugurinn, verur utan bylgna)."""
        run = self.run
        floor = run.floor
        out = set()
        for p in run.props:
            if getattr(p, "alive", True):
                out |= footprint(floor, p)
        for e in list(run.enemies) + list(run.spawn_queue):
            if e.alive and not getattr(e, "dead", False):
                out.add(tuple(floor.tile_at(e.pos)))
        if self.haug is not None:
            out.update(haug_tiles(floor, self.haug))
        return out

    def place_glugg(self):
        run = self.run
        if run.floor is None:
            return None
        from ..world import skammdegi                  # ── V26 ── Skammdegi 10
        pos = plan_glugg(run.floor, run.ctx.seed, run.ctx.biome_index,
                         avoid=self.object_tiles(),
                         all_floors=skammdegi.glugg_all_floors(skammdegi.run_level(run)))
        if pos is not None:
            self.gluggagaegir = run.spawn_enemy(GLUGG_ID, pos)
        return self.gluggagaegir

    def update(self, dt):
        self.t_ms += dt * 1000.0
        if self.haug_state != "rising":
            return
        self.rise_ms += dt * 1000.0
        if self.rise_ms >= HAUNTS["rise_ms"] - 1e-6:
            self.haug_state = "risen"
            self.haugbui = self.run.spawn_enemy(HAUG_ID, self.haug["home"])

    # ── Atburðir ──────────────────────────────────
    def _on_chest_opened(self, pos=None, **_):
        if self.haug_state != "sleeping" or pos is None:
            return
        if (Vector2(pos) - self.haug["chest"]).length() > TILE:
            return
        self.haug_state = "rising"
        self.rise_ms = 0.0
        hud = getattr(self.run, "hud", None)
        if hud is not None:
            hud.banner(strings.BANNERS["haugbui"], ms=hud.long_banner_ms())  # V10
        if self._bus is not None:
            self._bus.emit("telegraph", source_id=HAUG_ID)

    def _on_flare_used(self, pos=None, **_):
        if pos is None:
            return
        run = self.run
        for e in list(run.enemies) + list(run.spawn_queue):
            if isinstance(e, Haugbui) and e.alive:
                e.douse(pos, FLARE["radius"])

    # ── Teikning ──────────────────────────────────
    def _seen(self, pos):
        run = self.run
        if run.see_all or run.floor is None:
            return True
        return run.floor.tile_at(pos) in run.visible

    def flame_pos(self):
        return self.haug["home"] + Vector2(0, HAUNTS["flame_dy"])

    def add_lights(self, lightmap):
        if self.haug_state in ("sleeping", "rising"):
            lightmap.add_light(self.flame_pos(), HAUNTS["light_radius"],
                               HAUNTS["light_color"], kind="haugeldur")

    def draw_floor(self, surf, cam, alpha):
        if self.haug is None or Entity.assets is None:
            return
        state = self.haug_state
        dx = 0
        name = HAUG_SPRITE
        if state == "rising":
            half = HAUNTS["rise_ms"] / 2
            if self.rise_ms < half:
                dx = SHAKE_PX if int(self.rise_ms // SHAKE_MS) % 2 else -SHAKE_PX
            else:
                name = HAUG_OPEN_SPRITE
        elif state == "risen":
            name = HAUG_OPEN_SPRITE
        img = Entity.assets.sprite(name)
        w, h = img.get_size()
        home = self.haug["home"]
        surf.blit(img, (round(home.x - cam[0] - w / 2) + dx, round(home.y - cam[1] - h / 2)))

    def draw_emissive(self, surf, cam, alpha):
        run = self.run
        for e in run.enemies:
            if isinstance(e, Haugbui) and e.alive and e.flames:
                e.draw_flames(surf, cam)
        if self.haug is None or Entity.assets is None:
            return
        state = self.haug_state
        home = self.haug["home"]
        if not self._seen(home):
            return
        if state in ("sleeping", "rising"):
            fp = self.flame_pos()
            img = Entity.assets.sprite(Haugbui.FLAME_FRAMES[
                int(self.t_ms // Haugbui.FLAME_FRAME_MS) % len(Haugbui.FLAME_FRAMES)],
                outline=False)
            w, h = img.get_size()
            surf.blit(img, (round(fp.x - cam[0] - w / 2), round(fp.y - cam[1] - h + 2)))
        if state == "rising":
            if telegraph_blink_on(self.rise_ms):        # ── V19 ── blikk af: stöðugt
                c = (round(home.x - cam[0]), round(home.y - cam[1]))
                draw_telegraph_ring(surf, pygame.Color(COLORS["danger"]), c,   # ── V19 (J) ──
                                    SPAWN_RING_PX)


ADDON = Haunts
