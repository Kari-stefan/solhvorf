"""V32 · Herbergi með lögun og afbrigði: Álagablettur, leyniherbergi og Fylgjan.

Afbrigðin eru valin í `world/variants.py` (load_floor). Viðbótin gerir þau lifandi:

Álagablettur (`room.variant == "alagablettur"`): í on_floor (á eftir atburðum, fundum,
bragi, húð Þorgeirsbola og Haugbúa/Gluggagægi, `order` 95) er afbrigðið fært í næsta
bardagaherbergi í `floor.curse_order` ef eitthvað af þeim lendir í herberginu (annars
fellur það niður). Bletturinn (`CurseMark`, Prop) liggur á gólfinu; þegar herbergið er
hreinsað kemur „[E] Rjúfa álögin“ og `run.start_curse_fight(room, budget, álög)` byrjar
bölvaða bylgju með budget herbergisins. Álögin (eigin slembiröð): „myrkur“ (light_mult ×
0,6 og eldstæði herbergisins slokkna), „tvofalt“ (budget × 1,5 í einni bylgju) eða „timi“
(eftir 45 s koma tvær Sendingar á 5 s fresti með 800 ms spawn-viðvörun gegnum director,
mest 4 á lífi í senn, merktar `extra = True`; þær hætta að koma þegar aðrar verur
bylgjunnar eru fallnar). Umbun (room_cleared(cursed=True)): hjarta (2 líf), 25–35 silfur
og 50% líkur á Rauðskinnublaði.

Leyniherbergi (`floor.secrets`): sprunginn veggur (`SecretWall`) á veggreit opsins glitrar
aðeins í ljósi eldstæðis eða Blossa (emissive-lagið, aðeins ef reiturinn sést). Blossi
innan `flare_px` eða `hits` högg (weapon_swing innan `hit_px` og `hit_deg`) opna hann:
veggreiturinn verður gólf, gólfmyndin er bökuð aftur einu sinni og innihaldið birtist
(60 silfur; hjarta og 30 lýsi; rúnaval úr 2; huldukona sem gefur staf, `StaveGift`).
Fylgjan (P21) bendir á óopnaðan vegg innan `fylgja_px` þegar hún bendir ekki á óvin.

Allt slembi kemur úr eigin slembiröð (aldrei run.rng, nema spawn-staður Sendinga sem
director velur eins og í öðrum bylgjum).
"""

import math
import random

import pygame
from pygame.math import Vector2

from ..config import PALETTE, TILE
from ..core.rng import mix_seed
from ..entities.entity import Entity
from ..entities.props import Prop, SecretWall, StaveGift
from ..world import variants as wv
from . import Addon

CURSE_SALT = 0xC0E5
SECRET_SALT = 0x5EC7
REWARD_SALT = 0x2E0A
CURSE_KINDS = ("myrkur", "tvofalt", "timi")
HEART_KIND = "heart"
GLINT_COLORS = ((255, 241, 184), (255, 209, 102), (185, 190, 208))
GLINT_PERIOD_S = 1.3
GLINT_POINTS = ((4, 5), (10, 3), (7, 10), (12, 11), (3, 12))
CRACK_PIXELS = ((7, 2), (8, 3), (8, 4), (7, 5), (7, 6), (8, 7), (9, 8), (9, 9), (8, 10))
MARK_RING = (("T", 10), ("N", 8), ("t", 6))   # visnað gras í hringjum (útlit)


def _cfg(key):
    return wv.config()[key]


class CurseMark(Prop):
    """Álagablettur: nothæfur (E) þegar herbergið er hreinsað og álögin óbrotin."""

    def __init__(self, pos, addon, room):
        super().__init__(pos)
        self.addon = addon
        self.room = room
        self.broken = False

    @property
    def prompt_key(self):
        if self.broken or self.room.state != "cleared":
            return None
        if self.addon.run.director.active:
            return None
        return "v32_curse"

    def interact(self, player):
        if self.prompt_key is not None:
            self.addon.break_curse(self)

    def draw(self, surf, cam, alpha):
        return                          # bletturinn er í draw_floor viðbótarinnar


class SecretRunes(Prop):
    """Rúnir leyniherbergisins: E opnar rúnaval úr 2 (ekki RuneStone: einn á hæð, I14)."""

    def __init__(self, pos, addon):
        super().__init__(pos, sprite="runasteinn")
        self.addon = addon
        self.used = False

    @property
    def prompt_key(self):
        return None if self.used else "v32_runes"

    def interact(self, player):
        if not self.used:
            self.addon.open_runes(self)

    def draw_emissive(self, surf, cam, alpha):
        if self.used or Entity.assets is None:
            return
        sx, sy = self.screen_pos(cam, alpha)
        img = Entity.assets.sprite(self.sprite, eyes=True)
        surf.blit(img, self.sprite_topleft(img, sx, sy))


class RoomsAddon(Addon):
    order = 95                          # á eftir events (70), boli (80) og haunts (90)

    def __init__(self, run):
        super().__init__(run)
        self._bus = None
        self.t = 0.0
        self._mark_img = None
        self._clear()

    def _clear(self):
        self.mark = None                # CurseMark eða None
        self.curse_room = None
        self.curse = None               # álögin sem koma ("myrkur", "tvofalt", "timi")
        self.curse_rng = None
        self.budget = None              # budget herbergisins (úr bardaganum)
        self.active = False             # bölvaða bylgjan er í gangi
        self.curse_ms = 0.0
        self.send_ms = 0.0
        self.snuffed = []
        self._mine = []                 # Sendingar álaganna sem bíða í director.pending
        self.rewarded = False
        self.walls = []                 # SecretWall hæðarinnar
        self.opened = []                # Secret sem hafa opnast á hæðinni

    # ── Krókar ────────────────────────────────────
    def on_enter(self):
        bus = self.run.bus
        self._bus = bus
        if bus is None:
            return
        bus.subscribe("room_cleared", self._on_room_cleared, owner=self)
        bus.subscribe("flare_used", self._on_flare_used, owner=self)
        bus.subscribe("weapon_swing", self._on_weapon_swing, owner=self)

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
        self._place_curse()
        cfg = _cfg("leyniherbergi")
        for secret in wv.secrets_of(floor):
            wx, wy = secret.wall
            wall = SecretWall(((wx + 0.5) * TILE, (wy + 0.5) * TILE), secret,
                              hits_needed=int(cfg["hits"]))
            self.walls.append(wall)

    # ── Álagablettur ──────────────────────────────
    def _taken_rooms(self):
        """Herbergi með atburð, fund, brag, húð Þorgeirsbola eða Gluggagægi."""
        run = self.run
        floor = run.floor
        out = set()
        for addon in getattr(run.addons, "addons", ()):
            for attr in ("prop", "encounter", "hide"):
                obj = getattr(addon, attr, None)
                room = getattr(obj, "room", None)
                if room is not None and hasattr(room, "index"):
                    out.add(room.index)
            mood_room = getattr(addon, "room", None)
            if mood_room is not None and hasattr(mood_room, "index") and hasattr(addon,
                                                                                 "mood_id"):
                if getattr(addon, "mood_id", None) is not None:
                    out.add(mood_room.index)
            glugg = getattr(addon, "gluggagaegir", None)
            if glugg is not None and getattr(glugg, "alive", False):
                room = floor.room_at(glugg.pos)
                if room is not None:
                    out.add(room.index)
        return out

    def _place_curse(self):
        run = self.run
        floor = run.floor
        order = list(getattr(floor, "curse_order", ()) or ())
        current = next((r for r in floor.rooms if r.variant == "alagablettur"), None)
        if current is None or not order:
            return
        taken = self._taken_rooms()
        by_index = {r.index: r for r in floor.rooms}
        room = next((by_index[i] for i in order if i in by_index and i not in taken), None)
        current.variant = None
        if room is None:
            return
        room.variant = "alagablettur"
        tile = self._free_tile(room)
        if tile is None:
            room.variant = None
            return
        self.curse_room = room
        self.curse_rng = random.Random(mix_seed(run.ctx.seed, run.ctx.biome_index)
                                       ^ int(wv.config()["salt"]) ^ CURSE_SALT ^ room.index)
        self.curse = self.curse_rng.choice(tuple(_cfg("alagablettur")["curses"]))
        self.mark = CurseMark(((tile[0] + 0.5) * TILE, (tile[1] + 0.5) * TILE), self, room)
        run.props.append(self.mark)
        run.entities.append(self.mark)

    def _free_tile(self, room):
        """Næsta lausa gólf-tile við miðju herbergisins, ekki undir hlut né nærri dyrum."""
        run = self.run
        floor = run.floor
        taken = set()
        for p in run.props:
            if getattr(p, "alive", True):
                tx, ty = floor.tile_at(p.pos)
                taken.update((tx + dx, ty + dy) for dx in (-1, 0, 1) for dy in (-1, 0, 1))
        for e in list(run.enemies) + list(run.spawn_queue):
            taken.add(tuple(floor.tile_at(e.pos)))
        taken.update(tuple(t) for t in floor.barrels)
        cx, cy = room.center_tile()
        best = None
        for tx, ty in room.interior_tiles():
            if not floor.is_floor_tile(tx, ty) or floor.is_wall(tx, ty) or (tx, ty) in taken:
                continue
            if floor.tiles[ty][tx] != 1:            # aðeins venjulegt gólf (ekki sprunga)
                continue
            key = ((tx - cx) ** 2 + (ty - cy) ** 2, ty, tx)
            if best is None or key < best[0]:
                best = (key, (tx, ty))
        return best[1] if best else None

    def break_curse(self, mark):
        """E á blettinum: bölvaða bylgjan byrjar."""
        run = self.run
        if mark.broken or self.active:
            return False
        budget = self.budget
        if budget is None:
            budgets = run.ctx.biome.budgets
            budget = budgets[min(run.ctx.fights_started, len(budgets) - 1)]
        if not run.start_curse_fight(mark.room, budget, self.curse):
            return False
        mark.broken = True
        self.active = True
        self.curse_ms = 0.0
        self.send_ms = 0.0
        if self.curse == "myrkur":
            floor = run.floor
            self.snuffed = []
            for b in run.braziers:
                if b.lit and mark.room.contains_tile(*floor.tile_at(b.pos)):
                    b.snuff()
                    self.snuffed.append(b)
            run._apply_rune_stats()
        return True

    def modify_stat(self, name, value):
        if name == "light_mult" and self.active and self.curse == "myrkur":
            return value * float(_cfg("alagablettur")["dark_light_mult"])
        return value

    def _sendings(self):
        cfg = _cfg("alagablettur")
        eid = cfg["timed_enemy"]
        director = self.run.director
        alive = [e for e in director.enemies
                 if e.alive and not getattr(e, "dead", False) and e.enemy_id == eid]
        mine = self._mine
        pending = [p for p in director.pending if any(p is m for m in mine)]
        self._mine = pending
        return alive, pending

    def _update_timed(self, ms):
        cfg = _cfg("alagablettur")
        run = self.run
        director = run.director
        eid = cfg["timed_enemy"]
        for e in director.enemies:
            if e.enemy_id == eid:
                e.extra = True              # ekki úr pool bardagans (I10)
        self.curse_ms += ms
        if self.curse_ms < float(cfg["timed_ms"]):
            return
        others = any(e.alive and not getattr(e, "dead", False) and e.enemy_id != eid
                     for e in director.enemies)
        others = others or bool(director.waves) or any(
            not any(p is m for m in self._mine) for p in director.pending)
        if not others:
            return                          # aðeins Sendingar eftir: engar fleiri koma
        self.send_ms -= ms
        if self.send_ms > 1e-6:
            return
        self.send_ms = float(cfg["timed_every_ms"])
        alive, pending = self._sendings()
        room = max(0, int(cfg["timed_max"]) - len(alive) - len(pending))
        for _ in range(min(int(cfg["timed_count"]), room)):
            entry = [eid, director.choose_spawn(), float(cfg["warn_ms"]), False]
            director.pending.append(entry)
            self._mine.append(entry)

    def _on_room_cleared(self, index=None, cursed=False, **_):
        run = self.run
        room = self.curse_room
        if room is None or index != room.index:
            return
        if not cursed:
            if not self.active:
                self.budget = run._fight_budget
            return
        if self.rewarded:
            return
        self.rewarded = True
        self.active = False
        if self.curse == "myrkur":
            run._apply_rune_stats()
        self._reward(room)

    def _reward(self, room):
        run = self.run
        cfg = _cfg("alagablettur")
        rng = random.Random(mix_seed(run.ctx.seed, run.ctx.biome_index) ^ REWARD_SALT
                            ^ room.index)
        pos = Vector2(self.mark.pos) if self.mark is not None else Vector2(room.center_px())
        run.spawn_pickup(HEART_KIND, Vector2(pos), int(cfg["reward_heart"]))
        lo, hi = cfg["reward_silver"]
        run.spawn_pickup("silver", Vector2(pos), rng.randint(int(lo), int(hi)))
        if rng.random() < float(cfg["page_chance"]):
            staves = self._staves()
            if staves is not None:
                staves.drop_page(pos)

    def _staves(self):
        for addon in getattr(self.run.addons, "addons", ()):
            if hasattr(addon, "drop_page") and hasattr(addon, "allowed_staves"):
                return addon
        return None

    # ── Leyniherbergi ─────────────────────────────
    def _on_flare_used(self, pos=None, **_):
        if pos is None or not self.walls:
            return
        r = float(_cfg("leyniherbergi")["flare_px"])
        for wall in list(self.walls):
            if not wall.opened and (wall.pos - Vector2(pos)).length() <= r + 1e-6:
                self.open_secret(wall)

    def _on_weapon_swing(self, pos=None, angle=None, **_):
        if pos is None or not self.walls:
            return
        cfg = _cfg("leyniherbergi")
        reach = float(cfg["hit_px"])
        half = float(cfg["hit_deg"])
        origin = Vector2(pos)
        for wall in list(self.walls):
            if wall.opened:
                continue
            d = wall.pos - origin
            if d.length() > reach:
                continue
            if angle is not None and d.length_squared() > 0:
                diff = (math.degrees(math.atan2(d.y, d.x)) - float(angle) + 180.0) % 360.0 - 180.0
                if abs(diff) > half:
                    continue
            if wall.hit():
                self.open_secret(wall)

    def open_secret(self, wall):
        """Veggurinn opnast: gólf, gólfmyndin bökuð aftur, innihaldið birtist."""
        run = self.run
        floor = run.floor
        secret = wall.secret
        if not wv.open_secret(floor, secret):
            return False
        self.opened.append(secret)
        self._rebake()
        run._last_tile = None
        for b in run.braziers:
            if b.lit:
                b.refresh_sight()
        self._spawn_reward(secret)
        if self._bus is not None:
            self._bus.emit("secret_opened", pos=Vector2(wall.pos), reward=secret.reward)
        return True

    def _rebake(self):
        run = self.run
        game = run.game
        floor = run.floor
        if game is None or floor is None:
            return
        game.assets.floor_surface(floor, run.ctx.biome)
        surface = floor.surface
        run.floor_image = surface.copy() if surface is not None else None
        run._floor_image_of = floor
        if run.floor_image is not None:
            run.addons.bake_floor(run.floor_image)
            guide = getattr(run, "guide", None)
            if guide is not None:
                guide.bake_floor(run.floor_image)

    def _spawn_reward(self, secret):
        run = self.run
        cfg = _cfg("leyniherbergi")
        x, y, w, h = secret.rect
        c = Vector2((x + w / 2) * TILE, (y + h / 2) * TILE)
        kind = secret.reward
        if kind == "silver":
            run.spawn_pickup("silver", Vector2(c), int(cfg["silver"]))
        elif kind == "heart_oil":
            run.spawn_pickup(HEART_KIND, Vector2(c) + Vector2(-8, 0), int(cfg["heart"]))
            run.spawn_pickup("oil", Vector2(c) + Vector2(8, 0), int(cfg["oil"]))
        elif kind == "runes":
            prop = SecretRunes(Vector2(c), self)
            run.props.append(prop)
            run.entities.append(prop)
        elif kind == "gift":
            prop = StaveGift(Vector2(c), on_use=self._use_gift)
            run.props.append(prop)
            run.entities.append(prop)

    def open_runes(self, prop):
        run = self.run

        def done(rune_id):
            if rune_id is not None:
                prop.used = True

        run.open_rune_choice(int(_cfg("leyniherbergi")["rune_offer"]), source="leyniherbergi",
                             on_done=done)

    def _use_gift(self, gift):
        """Huldukonan gefur staf: Rauðskinnublað við fætur hennar (silfur ef Sunna á alla)."""
        gift.used = True
        staves = self._staves()
        page = staves.drop_page(gift.pos + Vector2(0, TILE)) if staves is not None else None
        if page is None:
            self.run.spawn_pickup("silver", Vector2(gift.pos),
                                  int(_cfg("leyniherbergi")["silver"]))

    # ── Uppfærsla ─────────────────────────────────
    def update(self, dt):
        ms = dt * 1000.0
        if self.active and self.curse == "timi":
            self._update_timed(ms)
        self._point_fylgja()

    def update_always(self, dt):
        self.t += dt

    def _point_fylgja(self):
        walls = [w for w in self.walls if not w.opened]
        if not walls:
            return
        fylgja = next((a for a in getattr(self.run.addons, "addons", ())
                       if type(a).__module__.endswith(".fylgja")), None)
        if fylgja is None or not getattr(fylgja, "active", False):
            return
        if getattr(fylgja, "target", None) is not None or getattr(fylgja, "at_gate", False):
            return
        if getattr(fylgja, "hissing", False):
            return
        r = float(_cfg("leyniherbergi")["fylgja_px"])
        pos = Vector2(fylgja.pos)
        best = min(walls, key=lambda w: (w.pos - pos).length_squared())
        if (best.pos - pos).length() <= r:
            fylgja.target = best
            fylgja.state = "alert"
            dx = best.pos.x - pos.x
            if abs(dx) > 0.5:
                fylgja.facing = 1 if dx > 0 else -1

    # ── Teikning ──────────────────────────────────
    def bake_floor(self, surf):
        """Sprungan í óopnuðum leynivegg (dauf, aðeins sýnileg þegar ljós fellur á)."""
        floor = self.run.floor
        if floor is None:
            return
        dark = pygame.Color(PALETTE["k"])
        for secret in wv.secrets_of(floor):
            if secret.opened:
                continue
            wx, wy = secret.wall
            for px, py in CRACK_PIXELS:
                surf.fill(dark, (wx * TILE + px, wy * TILE + py, 1, 1))

    def wall_lit(self, wall):
        """Fellur ljós eldstæðis eða Blossa á vegginn?"""
        run = self.run
        floor = run.floor
        tile = floor.tile_at(wall.pos)
        for b in run.braziers:
            if (b.lit and b.light_radius > 0 and tile in b.light_tiles
                    and (b.pos - wall.pos).length() <= b.light_radius):
                return True
        from ..config import FLARE
        for fl in run.flares:
            if fl.fraction > 0 and (Vector2(fl.pos) - wall.pos).length() <= FLARE["radius"]:
                return True
        return False

    def _seen(self, wall):
        run = self.run
        if run.see_all:
            return True
        return run.floor.tile_at(wall.pos) in run.visible

    def draw_emissive(self, surf, cam, alpha):
        for wall in self.walls:
            if wall.opened or not self._seen(wall) or not self.wall_lit(wall):
                continue
            x0 = int(wall.pos.x - TILE / 2 - cam[0])
            y0 = int(wall.pos.y - TILE / 2 - cam[1])
            for k, (px, py) in enumerate(GLINT_POINTS):
                phase = (self.t / GLINT_PERIOD_S + k * 0.37) % 1.0
                if phase > 0.45:
                    continue
                c = GLINT_COLORS[k % len(GLINT_COLORS)]
                f = math.sin(math.pi * phase / 0.45)
                surf.fill((int(c[0] * f), int(c[1] * f), int(c[2] * f)), (x0 + px, y0 + py, 1, 1))

    def _mark_image(self):
        if self._mark_img is None:
            r = MARK_RING[0][1]
            img = pygame.Surface((2 * r + 1, 2 * r + 1), pygame.SRCALPHA)
            img.fill((0, 0, 0, 0))
            for key, radius in MARK_RING:
                color = pygame.Color(PALETTE[key])
                for k in range(radius * 6):
                    a = 2 * math.pi * k / (radius * 6)
                    x = int(round(r + radius * math.cos(a)))
                    y = int(round(r + radius * 0.6 * math.sin(a)))
                    if (k * 7) % 3:
                        img.fill(color, (x, y, 1, 1))
            self._mark_img = img
        return self._mark_img

    def draw_floor(self, surf, cam, alpha):
        mark = self.mark
        if mark is None or mark.broken:
            return
        img = self._mark_image()
        w, h = img.get_size()
        surf.blit(img, (round(mark.pos.x - cam[0] - w / 2), round(mark.pos.y - cam[1] - h / 2)))


ADDON = RoomsAddon
