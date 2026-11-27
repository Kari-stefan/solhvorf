"""Atburðir úr þjóðtrú (áfangi 2 · P16): staðsetning, hlutur í heiminum og áhrif.

Á hverri hæð venjulegs runs (ekki prufuherbergi) stendur einn atburður
(`world/events.py`: pick_event, find_spot) á lausum stað í bardagaherbergi. Hluturinn
(`EventProp`, Prop en ekki Chest/RuneStone/Npc/Stairs) sést frá byrjun með daufu
ljósi og hreyfingu, en er aðeins nothæfur (prompt_key) þegar herbergið er hreinsað.
E opnar `EventState` (states/event.py) sem kallar á `EventsAddon.choose`.

Áhrif: silfur og lýsi dregin strax; verðlaun eru pickups (oil, heart, silver) eða bein
áhrif (líf, lýsi, kort, damage út hæðina gegnum modify_stat("damage_bonus")); óvinir
fara um run.spawn_enemy eftir rauða viðvörun (EVENTS["spawn_warn_ms"]). Allt slembi
kemur úr eigin slembiröð atburðarins (aldrei run.rng). Áhrif „út hæðina“ og allt
annað hverfur í on_floor. Ekkert er vistað.

P21: auk atburðar hæðarinnar getur fundur (Fylgja, Óskasteinn) staðið í öðru
bardagaherbergi (`EncounterProp`, ekki undirklasi EventProp). Sömu reglur: sést frá
byrjun, nothæfur þegar herbergið er hreinsað, eigin slembiröð, sama spjald. Valið
„Fylgja“ kallar á viðbótina `fylgja` (addons/fylgja.py).
"""

import math

import pygame
from pygame.math import Vector2

from ..config import COLORS, ENEMIES, TILE, VIEW
from ..entities.entity import Entity
from ..entities.props import Prop
from ..world import events as ev
from . import Addon

# ── Útlit (ekki spilunartölur) ────────────────────
GLOW_COLORS = {"alfasteinn": (60, 150, 200), "haugaeldur": (50, 120, 210),
               "krummi": (90, 80, 120), "dvergasteinn": (220, 150, 60),
               "draugaljos": (110, 230, 200),
               "fylgja": (90, 130, 170), "oskasteinn": (130, 115, 80)}
LIGHT_COLORS = {"alfasteinn": (40, 90, 130), "haugaeldur": (30, 70, 140),
                "krummi": (40, 40, 60), "dvergasteinn": (130, 80, 30),
                "draugaljos": (50, 120, 100),
                "fylgja": (30, 45, 60), "oskasteinn": (45, 40, 28)}
FOX_ALPHA = 200                     # tófan er hálfgegnsæ
FOX_GLOW_DIM = (70, 80, 95)         # dauf eigin mynd tófunnar í emissive-laginu (MULT)
GLINT_S = 1.9                       # Óskasteinninn glitrar
LIGHT_KIND = "event"                # telur ekki í is_lit (ekki í LIT_KINDS)
GLOW_RADIUS = 18                    # mjúkur bjarmi í emissive-laginu (px)
GLOW_LEVELS = 8                     # forbakaðar styrkleikamyndir bjarmans
GLOW_PULSE_S = 2.6
GLOW_MIN, GLOW_MAX = 0.35, 0.8
PROP_RADIUS = 6                     # neðri brún myndar = pos.y + 6
BUFF_COLORS = {"light": (70, 160, 230), "sharpen": (240, 150, 60)}
BUFF_RADIUS = 10
BUFF_PULSE_S = 1.4
BUFF_HAND = (5, -4)                 # vopnshöndin (x speglast með facing)
WARN_RADIUS = TILE // 2 - 1         # eins og SPAWN_RING_RADIUS bardaga
WARN_BLINK_HZ = 8
MOTES = 5                           # ljósdeplar sem stíga frá Álfasteini / Haugaeldi
MOTE_RISE = 14
MOTE_S = 2.2
CROW_FLY_MS = 1600                  # Krummi flýgur burt (gefinn biti)
CROW_FLY_PX = (70, -110)
FOLLOW_DIST = 64                    # Krummi eltir í fjarska (rekinn burt)
FOLLOW_SPEED = 60
FOLLOW_HOP_S = 1.1
FADE_MS = 700                       # Draugaljós dofnar (látið eiga sig)


def _hash01(*values):
    h = 2166136261
    for v in values:
        h = ((h ^ (int(v) & 0xFFFFFFFF)) * 16777619) & 0xFFFFFFFF
    return (h % 100003) / 100003.0


def layers(event_id, t, state="idle"):
    """Lög myndar atburðarins á tíma t (s): [(sprite, ox, oy)] þar sem (ox, oy) er efra
    vinstra horn gridsins miðað við akkeri (miðja, neðri brún) í grid-pixlum.
    Notað bæði í heiminum (×1) og á spjaldinu (×k). state: "idle" eða "spent"."""
    spent = state == "spent"
    if event_id == "alfasteinn":
        return [("e_alfasteinn_slokkt" if spent else "e_alfasteinn", -12, -19)]
    if event_id == "haugaeldur":
        out = [("e_haugur", -16, -11)]
        if not spent:
            f = int(t * 7) % 3
            sway = int(round(math.sin(t * 1.7)))
            bob = int(round(math.sin(t * 2.9)))
            out.append((f"e_haugaeldur_{f}", -4 + sway, -11 - 13 + bob))
        return out
    if event_id == "krummi":
        if spent:
            return []
        cyc = t % 3.1
        f = 1 if 2.3 < cyc < 2.75 else 0
        return [(f"e_krummi_{f}", -8, -16)]
    if event_id == "dvergasteinn":
        if spent:
            return [("e_dvergasteinn_tomur", -12, -19)]
        cyc = t % 1.6
        f = 1 if cyc > 1.35 else 0
        hide = (t % 7.0) > 6.2              # dvergurinn skýst inn öðru hverju
        body = "e_dvergasteinn_tomur" if hide else f"e_dvergasteinn_{f}"
        return [(body, -12, -19), (f"e_hamar_{f}", 9, -9)]
    if event_id == "draugaljos":
        if spent:
            return []
        f = int(t * 6) % 3
        bob = int(round(2 * math.sin(t * 2.2)))
        return [(f"e_draugaljos_{f}", -6, -12 - 7 + bob)]
    if event_id == "fylgja":
        if spent:
            return []
        cyc = t % 3.7
        f = 1 if 3.05 < cyc < 3.35 else 0             # deplar augum, skottið kippist
        return [(f"f_tofa_{f}", -8, -14)]
    if event_id == "oskasteinn":
        if spent:
            return [("e_oskasteinn_tomt", -11, -12)]
        f = 1 if (t % GLINT_S) > GLINT_S * 0.55 else 0
        return [(f"e_oskasteinn_{f}", -11, -12)]
    return []


def layers_bounds(event_id):
    """(x0, y0, x1, y1) allra laga í grid-pixlum (fyrir skölun á spjaldinu)."""
    from ..sprites import EXTRA_SPRITES
    xs, ys = [], []
    for t in (0.0, 0.3, 0.6, 1.0, 1.4, 2.5, 6.5):
        for name, ox, oy in layers(event_id, t):
            g = EXTRA_SPRITES[name]["grid"]
            xs += [ox, ox + len(g[0])]
            ys += [oy, oy + len(g)]
    return min(xs), min(ys), max(xs), max(ys)


class _EventPropBase(Prop):
    """Sameiginlegt EventProp (P16) og EncounterProp (P21)."""

    def __init__(self, pos, addon, event_id, room):
        super().__init__(pos, radius=PROP_RADIUS)
        self.addon = addon
        self.event_id = event_id
        self.room = room
        self.used = False
        self.hidden = False             # Krummi farinn, Draugaljós horfið
        self.fade_ms = None             # dofnar út (ms eftir)

    @property
    def active(self):
        return not self.used and self.room.state == "cleared"

    @property
    def prompt_key(self):
        if not self.active:
            return None
        return ev.PROMPT_KEYS[self.event_id]

    def interact(self, player):
        if self.active:
            self.addon.open_panel(self)

    def update(self, dt):
        super().update(dt)
        if self.fade_ms is not None:
            self.fade_ms -= dt * 1000.0
            if self.fade_ms <= 0:
                self.fade_ms = None
                self.hidden = True

    def _alpha(self):
        if self.fade_ms is None:
            return 255
        return max(0, min(255, int(255 * self.fade_ms / FADE_MS)))

    def _flip(self):
        """Tófan snýr að Sunnu (gridin horfa til hægri)."""
        if self.event_id != "fylgja":
            return False
        player = self.addon.run.player
        return player is not None and player.pos.x < self.pos.x

    def _layer_x(self, sx, ox, img):
        if self._flip():
            return sx - ox - img.get_width() + 1
        return sx + ox - 1

    def draw(self, surf, cam, alpha):
        if self.hidden or Entity.assets is None:
            return
        sx, sy = self.screen_pos(cam, alpha)
        by = sy + PROP_RADIUS
        state = "spent" if self.used and self.fade_ms is None else "idle"
        a = self._alpha()
        if self.event_id == "fylgja":
            a = a * FOX_ALPHA // 255
        flip = self._flip()
        for name, ox, oy in layers(self.event_id, self.addon.t, state):
            img = Entity.assets.sprite(name, flip=flip)
            self.blit_alpha(surf, img, (self._layer_x(sx, ox, img), by + oy - 1), a)

    def draw_emissive(self, surf, cam, alpha):
        if self.hidden or Entity.assets is None:
            return
        addon = self.addon
        if not addon.tile_visible(self.pos):
            return
        sx, sy = self.screen_pos(cam, alpha)
        by = sy + PROP_RADIUS
        spent = self.used and self.fade_ms is None
        state = "spent" if spent else "idle"
        k = 1.0 if self.fade_ms is None else self._alpha() / 255.0
        if not spent:
            pulse = 0.5 + 0.5 * math.sin(2 * math.pi * addon.t / GLOW_PULSE_S)
            level = (GLOW_MIN + (GLOW_MAX - GLOW_MIN) * pulse) * k
            glow = addon.glow_image(GLOW_COLORS[self.event_id], GLOW_RADIUS, level)
            cy = by - 8
            addon.blit_clipped(surf, glow, (sx - GLOW_RADIUS, cy - GLOW_RADIUS), cam)
            if self.event_id in ("alfasteinn", "haugaeldur", "draugaljos"):
                addon.draw_motes(surf, cam, sx, by - 10, GLOW_COLORS[self.event_id], k)
        flip = self._flip()
        for name, ox, oy in layers(self.event_id, addon.t, state):
            if self.event_id == "fylgja":
                kq = round(k * 8) / 8.0
                ghost = addon.dim_image(name, flip, tuple(int(c * kq) for c in FOX_GLOW_DIM))
                addon.blit_clipped(surf, ghost, (self._layer_x(sx, ox, ghost), by + oy - 1),
                                   cam)
            img = Entity.assets.sprite(name, eyes=True, flip=flip)
            addon.blit_clipped(surf, img, (self._layer_x(sx, ox, img), by + oy - 1), cam)


class EventProp(_EventPropBase):
    """Hlutur atburðarins í heiminum. prompt_key aðeins þegar herbergið er hreinsað og
    atburðurinn ónotaður."""


class EncounterProp(_EventPropBase):
    """Hlutur fundar (P21: Fylgja, Óskasteinn) í öðru bardagaherbergi. Sömu reglur og
    EventProp en ekki undirklasi hans (atburður hæðarinnar er enn nákvæmlega einn)."""


class EventsAddon(Addon):
    order = 70

    def __init__(self, run):
        super().__init__(run)
        self.t = 0.0
        self.prop = None
        self.event_id = None
        self.rng = None                 # eigin slembiröð vals (event_rng, SALT_CHOICE)
        self.floor_bonus = {}           # "light"/"sharpen" -> damage_bonus út hæðina
        self.pending = []               # [enemy_id, elite, pos, ms eftir, heimili eða None]
        self.crow_reward = 0            # silfur sem Krummi lætur detta (P28: næsta hreinsun,
                                        # Boss-bardagi eða ný hæð, það sem fyrst gerist)
        self.crow_fly = None            # [start Vector2, ms] Krummi flýgur burt
        self.follower = None            # Vector2: Krummi eltir í fjarska
        self.wisp = None                # [start, target, ms, outcome] Draugaljós svífur
        self._revealed = False          # kortið sýnt af Krumma (aðeins þessi hæð)
        self.open_state = None
        self._late_banner = None
        self._glows = {}
        self._scratch = {}
        self._dims = {}
        self.encounter = None           # EncounterProp (P21) eða None
        self.enc_rng = None             # eigin slembiröð fundarins (SALT_ENC_CHOICE)

    # ── Krókar ────────────────────────────────────
    def on_enter(self):
        bus = self.run.bus
        if bus is not None:
            bus.subscribe("room_cleared", self._on_room_cleared, owner=self)
            bus.subscribe("boss_started", self._on_boss_started, owner=self)

    def on_exit(self):
        bus = self.run.bus
        if bus is not None:
            bus.unsubscribe_owner(self)

    def on_floor(self):
        run = self.run
        if self._revealed and not self._has_wayfinder():
            run.reveal_map = False
        self._revealed = False
        self.prop = None
        self.event_id = None
        self.rng = None
        self.floor_bonus = {}
        self.pending = []
        self.crow_fly = None
        self.follower = None
        self.wisp = None
        self.encounter = None
        self.enc_rng = None
        self.pay_crow()                 # P28: Sunna fór niður stigann með ógreidd laun
        floor = run.floor
        if run.test_room or floor is None or not floor.rooms:
            return
        seed, n = run.ctx.seed, run.ctx.biome_index
        gate = self._gate()                         # V21: hlið á atburðum og fundum
        spot = ev.find_spot(floor, seed, n)
        if spot is not None:
            room, (tx, ty) = spot
            if gate.open_all:
                self.event_id = ev.pick_event(seed, n)
            else:
                self.event_id = ev.pick_event(seed, n,
                                              allowed=gate.allowed("event", ev.EVENT_IDS),
                                              fresh=gate.fresh("event"))
            if self.event_id is not None:
                self.rng = ev.event_rng(seed, n, ev.SALT_CHOICE)
                self.prop = EventProp(((tx + 0.5) * TILE, (ty + 0.5) * TILE), self,
                                      self.event_id, room)
                run.props.append(self.prop)
                run.entities.append(self.prop)
        if gate.open_all:
            enc = ev.pick_encounter(seed, n)
        else:
            enc = ev.pick_encounter(seed, n, allowed=gate.allowed("encounter",
                                                                  ev.ENCOUNTER_IDS),
                                    fresh=gate.fresh("encounter"))
        if enc is not None:
            self._place_encounter(enc)

    def _gate(self):
        """V21: gátt leiksins (OPEN ef hlið eru af)."""
        from ..meta.unlocks import gate_of
        return gate_of(self.run)

    def _place_encounter(self, enc_id):
        run = self.run
        seed, n = run.ctx.seed, run.ctx.biome_index
        main = self.prop
        avoid = (run.floor.tile_at(main.pos),) if main is not None else ()
        spot = ev.find_encounter_spot(run.floor, seed, n,
                                      exclude_room=main.room if main is not None else None,
                                      avoid=avoid)
        if spot is None:
            return None
        room, (tx, ty) = spot
        self.enc_rng = ev.encounter_rng(seed, n, ev.SALT_ENC_CHOICE)
        self.encounter = EncounterProp(((tx + 0.5) * TILE, (ty + 0.5) * TILE), self, enc_id,
                                       room)
        run.props.append(self.encounter)
        run.entities.append(self.encounter)
        return self.encounter

    def force_event(self, event_id):
        """Aðeins senur og próf: atburður hæðarinnar verður `event_id` (sami staður).
        Fundur (P21): fundur hæðarinnar verður `event_id`; ef enginn fundur er á hæðinni
        er hann settur í annað bardagaherbergi."""
        if event_id in ev.ENCOUNTER_IDS:
            return self.force_encounter(event_id)
        if self.prop is None or event_id not in ev.EVENT_IDS:
            return None
        self.event_id = event_id
        self.prop.event_id = event_id
        return self.prop

    def force_encounter(self, enc_id):
        """Aðeins senur og próf: fundur hæðarinnar verður `enc_id`."""
        run = self.run
        if enc_id not in ev.ENCOUNTER_IDS or run.test_room or run.floor is None:
            return None
        if self.encounter is None:
            return self._place_encounter(enc_id)
        self.encounter.event_id = enc_id
        return self.encounter

    def update_always(self, dt):
        self.t += dt

    def update(self, dt):
        ms = dt * 1000.0
        run = self.run
        if self.pending:
            keep = []
            for item in self.pending:
                item[3] -= ms
                if item[3] <= 0:
                    enemy = run.spawn_enemy(item[0], item[2], elite=item[1])
                    if item[4] is not None and hasattr(enemy, "home"):
                        enemy.home = Vector2(item[4])   # Haugbúinn á heima í haugnum
                else:
                    keep.append(item)
            self.pending = keep
        if self.crow_fly is not None:
            self.crow_fly[1] += ms
            if self.crow_fly[1] >= CROW_FLY_MS:
                self.crow_fly = None
        if self.wisp is not None:
            self.wisp[2] += ms
            if self.wisp[2] >= ev.EVENTS["draugaljos"]["follow"]["float_ms"]:
                _, target, _, outcome = self.wisp
                self.wisp = None
                self._wisp_arrived(target, outcome)
        if self.follower is not None and run.player is not None:
            d = run.player.pos - self.follower
            dist = d.length()
            if dist > FOLLOW_DIST:
                step = min(dist - FOLLOW_DIST, FOLLOW_SPEED * dt)
                self.follower += d.normalize() * step

    def modify_stat(self, name, value):
        if name == "damage_bonus" and self.floor_bonus:
            return value + sum(self.floor_bonus.values())
        return value

    def add_lights(self, lightmap):
        ox, oy = self.run.camera.offset()
        r = ev.EVENTS["light_radius"]
        for prop in (self.prop, self.encounter):
            if prop is None or prop.used or prop.hidden:
                continue
            x, y = prop.pos.x, prop.pos.y - 6
            if not (ox - r <= x <= ox + VIEW[0] + r and oy - r <= y <= oy + VIEW[1] + r):
                continue
            lightmap.add_light((x, y), r, LIGHT_COLORS[prop.event_id], kind=LIGHT_KIND)

    # ── Opnun og val ──────────────────────────────
    def open_panel(self, prop):
        run = self.run
        if prop is None or (prop is not self.prop and prop is not self.encounter) \
                or not prop.active or not run.can_open_overlay():
            return None
        from ..states.event import EventState
        state = EventState(run.game)
        run.game.stack.push(state, run=run, addon=self, event_id=prop.event_id, prop=prop)
        return state

    def _event_of(self, prop):
        return self.event_id if prop is self.prop else prop.event_id

    def can_choose(self, option, prop=None):
        run = self.run
        prop = self.prop if prop is None else prop
        if prop is None:
            return False
        eid = self._event_of(prop)
        if eid is None or option not in ev.options(eid):
            return False
        player = run.player
        oil = player.lantern.oil if player is not None else 0.0
        hp = player.hp if player is not None else 0
        max_hp = player.max_hp if player is not None else 0
        return ev.available(eid, option, run.ctx.silver, oil, hp, max_hp)

    def choose(self, option, prop=None):
        """Beitir valinu einu sinni (atburðurinn er þá notaður). Skilar niðurstöðunni
        (world.events.resolve) eða None ef ekki er hægt að velja. `prop` (P21): fundurinn
        í stað atburðar hæðarinnar."""
        prop = self.prop if prop is None else prop
        if prop is None or prop.used or not self.can_choose(option, prop):
            return None
        rng = self.rng if prop is self.prop else self.enc_rng
        outcome = ev.resolve(self._event_of(prop), option, rng)
        prop.used = True
        self._apply(prop, outcome)
        return outcome

    def _apply(self, prop, out):
        run = self.run
        player = run.player
        ctx = run.ctx
        if out["pay_silver"]:
            ctx.silver -= out["pay_silver"]
            run._emit("silver_changed", silver=ctx.silver)
        if out["pay_oil"]:
            player.lantern.spend(out["pay_oil"], "event")
        if out["lose_oil"]:
            player.lantern.spend(min(player.lantern.oil, out["lose_oil"]), "event")
        if out["gain_oil"]:
            player.lantern.gain(out["gain_oil"], "event")
        if out["heal"]:
            player.heal(out["heal"])
        if out["damage_bonus"]:
            key = "sharpen" if out["event"] == "dvergasteinn" else "light"
            self.floor_bonus[key] = self.floor_bonus.get(key, 0.0) + out["damage_bonus"]
            run._apply_rune_stats()
        if out["reveal"]:
            if not run.reveal_map:
                self._revealed = True
            run.reveal_map = True
        if out["crow_reward"]:
            self.crow_reward += out["crow_reward"]
        eid, option = out["event"], out["option"]
        if eid == "krummi":
            if option == "feed":
                self.crow_fly = [Vector2(prop.pos), 0.0]
            elif out["follow"]:
                self.follower = Vector2(prop.pos)
            prop.hidden = True
        elif eid == "draugaljos":
            if option == "follow":
                target = self._wisp_target(prop)
                self.wisp = [Vector2(prop.pos), target, 0.0, out]
                prop.hidden = True
            elif option == "flare":
                run.particles.emit("flare", prop.pos - Vector2(0, 12), color="#B8FFE0")
                prop.hidden = True
            else:
                prop.fade_ms = float(FADE_MS)
        elif eid == "fylgja":
            if out["companion"]:
                fylgja = run.addons.get("fylgja")
                if fylgja is not None:
                    fylgja.summon(out["companion"], prop.pos)
                prop.hidden = True
            else:
                prop.fade_ms = float(FADE_MS)
        elif eid == "oskasteinn":
            run.particles.emit("petrify", prop.pos - Vector2(0, 8),
                               color=["#B9BED0", "#8B90A3", "#FFF1B8"])
        if out["pickups"] and out["pickup_at_player"] and player is not None:
            for kind, amount in out["pickups"]:
                run.spawn_pickup(kind, Vector2(player.pos) + Vector2(0, 6), amount)
        elif out["pickups"] and eid != "draugaljos":
            for kind, amount in out["pickups"]:
                run.spawn_pickup(kind, Vector2(prop.pos) + Vector2(0, 4), amount)
        if out["spawn"] is not None and eid != "draugaljos":
            home = prop.pos if eid == "haugaeldur" else None   # haugur atburðarins
            self._queue_spawn(out["spawn"], prop.pos, home=home)
        if eid == "haugaeldur" and option in ("dig", "douse"):
            run.particles.emit("petrify", prop.pos, color=["#4A2F1D", "#7A4E2D"])
        if out["banner"]:
            self.banner(out["banner"])
        if out["banner"] == "blessing" or out["banner"] == "sharpen":
            run.particles.emit("ignite", prop.pos - Vector2(0, 10),
                               color=["#7FD3E8", "#FFF1B8"] if eid == "alfasteinn"
                               else ["#FFD166", "#F08A3C"])
        self._sounds(out["sounds"])

    def banner(self, key):
        """Borði (hud.banner); meðan spjaldið er opið bíður hann þar til það lokast."""
        if self.open_state is not None:
            self._late_banner = key
            return
        hud = self.run.hud
        if hud is not None:
            hud.banner(ev.banner_text(key))

    def panel_closed(self, state):
        if self.open_state is state:
            self.open_state = None
        key, self._late_banner = self._late_banner, None
        if key is not None:
            self.banner(key)

    def _sounds(self, ids):
        audio = getattr(self.run.game, "audio", None)
        if audio is None:
            return
        for sid in ids:
            audio.play(sid)

    # ── Óvinir með viðvörun ───────────────────────
    def _queue_spawn(self, spawn, near, home=None):
        from ..entities.enemies import ENEMY_CLASSES
        enemy_id, fallback, fallback_elite, count = spawn
        elite = False
        if enemy_id not in ENEMY_CLASSES:
            enemy_id, elite = fallback, fallback_elite
            home = None
        warn = float(ev.EVENTS["spawn_warn_ms"])
        stagger = float(ev.EVENTS["spawn_stagger_ms"])
        leash = ENEMIES.get(enemy_id, {}).get("leash") if home is not None else None
        if leash is None:
            home = None                 # aðeins verur með taum (Haugbúi) eiga heimili
        for i, pos in enumerate(self._spawn_spots(near, count, home=home, home_radius=leash)):
            self.pending.append([enemy_id, elite, pos, warn + i * stagger,
                                 None if home is None else Vector2(home)])

    def _open_room_tiles(self, room):
        floor = self.run.floor
        return [(tx, ty) for tx, ty in room.interior_tiles()
                if floor.is_floor_tile(tx, ty) and not floor.is_wall(tx, ty)]

    def _spawn_spots(self, near, count, home=None, home_radius=None):
        """count staðir í herberginu; með home: aðeins innan home_radius frá heimilinu
        (taumur Haugbúans), svo hann birtist aldrei utan taumsins."""
        run = self.run
        room = self.prop.room if self.prop is not None else run.floor.room_at(near)
        tiles = self._open_room_tiles(room) if room is not None else []
        if not tiles:
            return [Vector2(near)] * count
        lo, hi = ev.EVENTS["spawn_dist"]
        ppos = run.player.pos
        centers = [Vector2((tx + 0.5) * TILE, (ty + 0.5) * TILE) for tx, ty in tiles]
        if home is not None and home_radius is not None:
            centers = ([c for c in centers if (c - Vector2(home)).length() <= home_radius]
                       or [Vector2(home)])
        good = [c for c in centers if lo <= (c - ppos).length() <= hi]
        pool = good if len(good) >= count else sorted(
            centers, key=lambda c: abs((c - ppos).length() - lo))[:max(count * 3, 1)]
        pool = list(pool)
        self.rng.shuffle(pool)
        return [pool[i % len(pool)] for i in range(count)]

    def _wisp_target(self, prop):
        lo, hi = ev.EVENTS["draugaljos"]["follow"]["float_px"]
        tiles = self._open_room_tiles(prop.room)
        centers = [Vector2((tx + 0.5) * TILE, (ty + 0.5) * TILE) for tx, ty in tiles]
        good = [c for c in centers if lo <= (c - prop.pos).length() <= hi]
        if not good:
            return Vector2(prop.pos)
        return self.rng.choice(good)

    def _wisp_arrived(self, target, out):
        run = self.run
        if out["stash"]:
            for kind, amount in out["pickups"]:
                run.spawn_pickup(kind, Vector2(target), amount)
            run.particles.emit("pickup", target, color="#B8FFE0")
        else:
            self._queue_spawn(out["spawn"], target)
            run.particles.emit("death", target, color="#B8FFE0")

    def _on_room_cleared(self, **_):
        self.pay_crow()

    def _on_boss_started(self, **_):
        self.pay_crow()

    def pay_crow(self):
        """Laun Krumma (silfur við fætur Sunnu), aðeins einu sinni: P28 greiðir þau við það
        sem fyrst gerist af næsta hreinsaða herbergi, upphafi Boss-bardaga og upphafi
        næstu hæðar. Skilar upphæðinni (0 ef ekkert var ógreitt)."""
        if self.crow_reward <= 0:
            return 0
        run = self.run
        if run.player is None:
            return 0
        amount, self.crow_reward = self.crow_reward, 0
        run.spawn_pickup("silver", Vector2(run.player.pos) + Vector2(0, 6), amount)
        self.banner("crow")
        return amount

    def _has_wayfinder(self):
        mgr = getattr(self.run.ctx, "rune_manager", None)
        has = getattr(mgr, "has", None)
        return bool(has and has("vegvisir"))

    # ── Teikning ──────────────────────────────────
    def tile_visible(self, pos):
        run = self.run
        if run.see_all or run.floor is None:
            return True
        return run.floor.tile_at(pos) in run.visible

    def glow_image(self, color, radius, level):
        q = max(0, min(GLOW_LEVELS, int(round(level * GLOW_LEVELS))))
        key = (color, radius, q)
        img = self._glows.get(key)
        if img is None:
            img = pygame.Surface((2 * radius, 2 * radius))
            img.fill((0, 0, 0))
            f = q / GLOW_LEVELS
            for r in range(radius, 0, -1):
                k = (1.0 - r / radius) ** 1.6 * f
                c = tuple(int(ch * k) for ch in color)
                pygame.draw.circle(img, c, (radius, radius), r)
            self._glows[key] = img
        return img

    def dim_image(self, name, flip, dim):
        """Sprite-ið (með útlínu) margfaldað með `dim` á svörtum grunni: dauf eigin mynd
        í emissive-laginu (ADD). Í cache."""
        key = (name, bool(flip), tuple(dim))
        img = self._dims.get(key)
        if img is None:
            src = Entity.assets.sprite(name, flip=flip)
            body = src.copy()
            body.fill(tuple(dim) + (255,), special_flags=pygame.BLEND_RGBA_MULT)
            img = pygame.Surface(src.get_size())
            img.fill((0, 0, 0))
            img.blit(body, (0, 0))
            if len(self._dims) > 64:
                self._dims.clear()
            self._dims[key] = img
        return img

    def blit_clipped(self, surf, img, topleft, cam):
        """ADD-blit á emissive-lagið; ekkert lendir á tile sem er ekki í sjónlínu."""
        run = self.run
        if run.see_all or run.floor is None:
            surf.blit(img, topleft, special_flags=pygame.BLEND_RGB_ADD)
            return
        w, h = img.get_size()
        x0, y0 = topleft
        wx0, wy0 = x0 + cam[0], y0 + cam[1]
        tx0, ty0 = int(wx0 // TILE), int(wy0 // TILE)
        tx1, ty1 = int((wx0 + w - 1) // TILE), int((wy0 + h - 1) // TILE)
        visible = run.visible
        hidden = [(tx, ty) for ty in range(ty0, ty1 + 1) for tx in range(tx0, tx1 + 1)
                  if (tx, ty) not in visible]
        if not hidden:
            surf.blit(img, topleft, special_flags=pygame.BLEND_RGB_ADD)
            return
        if len(hidden) == (tx1 - tx0 + 1) * (ty1 - ty0 + 1):
            return
        key = (w, h, img.get_flags() & pygame.SRCALPHA)
        scratch = self._scratch.get(key)
        if scratch is None:
            scratch = pygame.Surface((w, h), img.get_flags() & pygame.SRCALPHA)
            self._scratch[key] = scratch
        scratch.fill((0, 0, 0, 0))
        scratch.blit(img, (0, 0))
        for tx, ty in hidden:
            scratch.fill((0, 0, 0, 0), (tx * TILE - wx0, ty * TILE - wy0, TILE, TILE))
        surf.blit(scratch, topleft, special_flags=pygame.BLEND_RGB_ADD)

    def draw_motes(self, surf, cam, sx, sy, color, k=1.0):
        for i in range(MOTES):
            u = (self.t / MOTE_S + _hash01(i, 7)) % 1.0
            x = sx + int(round((_hash01(i, 3) - 0.5) * 16 + 2 * math.sin(self.t * 2 + i)))
            y = sy - int(round(MOTE_RISE * u))
            f = math.sin(math.pi * u) * k
            if f < 0.15:
                continue
            c = tuple(min(255, int(ch * f * 1.4)) for ch in color)
            wx, wy = x + cam[0], y + cam[1]
            if not self.tile_visible((wx, wy)):
                continue
            surf.fill(c, (x, y, 1, 1))

    def draw_over(self, surf, cam, alpha):
        assets = Entity.assets
        if assets is None:
            return
        # Krummi flýgur burt.
        if self.crow_fly is not None:
            start, ms = self.crow_fly
            p = ms / CROW_FLY_MS
            pos = start + Vector2(CROW_FLY_PX[0] * p, CROW_FLY_PX[1] * p * p) - Vector2(0, 10)
            if self.tile_visible(pos):
                img = assets.sprite(f"e_krummi_flug_{int(ms / 120) % 2}")
                surf.blit(img, (round(pos.x - cam[0]) - 8, round(pos.y - cam[1]) - 5))
        # Krummi eltir í fjarska og krunkar (hoppar).
        if self.follower is not None and self.tile_visible(self.follower):
            f = self.follower
            hop = int(abs(math.sin(math.pi * self.t / FOLLOW_HOP_S)) * 3)
            cyc = self.t % 2.7
            name = "e_krummi_1" if 2.2 < cyc < 2.6 else "e_krummi_0"
            flip = self.run.player is not None and self.run.player.pos.x < f.x
            img = assets.sprite(name, flip=flip)
            surf.blit(img, (round(f.x - cam[0]) - 9, round(f.y - cam[1]) - 17 - hop))
        # Draugaljós svífur að felustaðnum.
        if self.wisp is not None:
            start, target, ms, _ = self.wisp
            p = min(1.0, ms / ev.EVENTS["draugaljos"]["follow"]["float_ms"])
            p = p * p * (3 - 2 * p)
            pos = start.lerp(target, p) - Vector2(0, 14 + 3 * math.sin(self.t * 5))
            if self.tile_visible(pos):
                img = assets.sprite(f"e_draugaljos_{int(self.t * 6) % 3}")
                surf.blit(img, (round(pos.x - cam[0]) - 7, round(pos.y - cam[1]) - 7))

    def draw_emissive(self, surf, cam, alpha):
        run = self.run
        assets = Entity.assets
        # Viðvaranir á undan óvinum (rauður hringur sem blikkar, eins og í bardaga).
        if self.pending:
            color = pygame.Color(COLORS["danger"])
            for _, _, pos, ms_left, _ in self.pending:
                if not self.tile_visible(pos):
                    continue
                if int(ms_left / (500.0 / WARN_BLINK_HZ)) % 2:
                    continue
                pygame.draw.circle(surf, color, (round(pos.x - cam[0]), round(pos.y - cam[1])),
                                   WARN_RADIUS, 1)
        # Draugaljósið á ferð glóir.
        if self.wisp is not None and assets is not None:
            start, target, ms, _ = self.wisp
            p = min(1.0, ms / ev.EVENTS["draugaljos"]["follow"]["float_ms"])
            p = p * p * (3 - 2 * p)
            pos = start.lerp(target, p) - Vector2(0, 14 + 3 * math.sin(self.t * 5))
            if self.tile_visible(pos):
                glow = self.glow_image(GLOW_COLORS["draugaljos"], GLOW_RADIUS, GLOW_MAX)
                self.blit_clipped(surf, glow, (round(pos.x - cam[0]) - GLOW_RADIUS,
                                               round(pos.y - cam[1]) - GLOW_RADIUS), cam)
                img = assets.sprite(f"e_draugaljos_{int(self.t * 6) % 3}", eyes=True)
                self.blit_clipped(surf, img, (round(pos.x - cam[0]) - 7,
                                              round(pos.y - cam[1]) - 7), cam)
        # Áhrif út hæðina: dauf glóð á vopnshönd Sunnu.
        player = run.player
        if self.floor_bonus and player is not None and not player.dead:
            pulse = 0.5 + 0.5 * math.sin(2 * math.pi * self.t / BUFF_PULSE_S)
            x = player.pos.x + BUFF_HAND[0] * player.facing - cam[0]
            y = player.pos.y + BUFF_HAND[1] - cam[1]
            for key in self.floor_bonus:
                glow = self.glow_image(BUFF_COLORS[key], BUFF_RADIUS, 0.35 + 0.35 * pulse)
                self.blit_clipped(surf, glow, (round(x) - BUFF_RADIUS, round(y) - BUFF_RADIUS),
                                  cam)


ADDON = EventsAddon
