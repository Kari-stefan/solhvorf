"""Fylgjan (áfangi 2 · P21): lítil hvít tófa sem fylgir Sunnu eftir fundinn „Fylgja“.

Þjóðtrúin: hverjum manni fylgir fylgja, oft í dýrslíki, sem fer á undan honum og
boðar það sem koma skal. Regla hennar: HÚN SÉR ÞAÐ SEM LJÓSIÐ SÉR EKKI. Þegar
óupplýstur óvinur er innan warn_range rís feldurinn, hún snýr trýninu að þeim næsta
og lítil bláhvít ör (5–7 pixlar, daufur 1 px bjarmi, púlsar) birtist pointer_dist frá
henni í átt hans. Hún afhjúpar ekki óvininn: ekkert er teiknað nær honum en pointer_clear
og örin er alltaf jafn langt frá henni og púlsar alltaf eins (sýnir ekki fjarlægð).

Aðeins útlit og upplýsingar: hún er ekki Entity, ekki í run.enemies, run.entities
né run.props, hefur engan árekstur, meiðir engan og verður ekki meidd. Hún bætir
engu ljósi við (lightmap.is_lit óbreytt) en sést sjálf í myrkri (dauf mynd í
emissive-laginu). Notar ekki run.rng. `summon(scope, pos)`: "floor" = út hæðina,
"run" = út runið (lifir aðeins í þessu RunState; ekkert vistað).

Tölur í EVENTS_P21["companion"] (config.py, kafli P21).
"""

import math

import pygame
from pygame.math import Vector2

from ..entities.enemies.base import ATTACK_STATES, WINDUP_STATES
from ..entities.entity import Entity
from ..world.events import EVENTS_P21
from . import Addon

C = EVENTS_P21["companion"]

# ── Útlit (ekki spilunartölur) ────────────────────
FOX_ALPHA = 200                     # hálfgegnsæ
GHOST_DIM = (64, 76, 92)            # dauf eigin mynd í emissive-laginu (bláhvít)
SPARK_COLOR = (215, 248, 255)
SPARK_PERIOD_S = 0.9                # púls neistans (fastur: segir ekkert um fjarlægð)
SPARK_HISS_PERIOD_S = 0.22          # hraður púls þegar hún hvæsir
SPARK_MIN = 0.7
SPARK_MIN_DIST = 6                  # nær óvininum en þetta + clear: enginn neisti
# Örin: punktar í (fram, þvert) px miðað við miðju hennar (pointer_dist frá fylgjunni).
# Oddur fram, tveir vængir aftur: lítil ör (5–7 pixlar eftir horni).
ARROW_SHAPE = ((1.5, 0.0), (0.5, 0.0), (-0.5, 0.0), (0.0, -1.0), (0.0, 1.0),
               (-1.0, -2.0), (-1.0, 2.0))
ARROW_TIP = 1.5                     # oddurinn nær lengst fram (px)
ARROW_REACH = ARROW_TIP + 2.5       # oddur + námundun (0.7) + bjarmi (1 px, ská 1.4)
ARROW_GLOW = (70, 112, 150)         # daufur bláhvítur bjarmi (1 px kringum örina)
ARROW_GLOW_MIN = 0.35               # bjarminn púlsar meira en örin sjálf
ORIGIN_DY = -5                      # neistinn miðast við bringu hennar (px ofan fóta)
TROT_STRIDE = 5                     # px gengnir á hvern ramma trítlsins
SIT_BLINK_S = 3.7
HOP_PX = 3                          # hæð stökksins til hliðar
DODGE_CD_MS = 700
SHIVER_MS = 70
ARRIVE_EPS = 1.5
# Rammar: nafn -> (ox, oy) efra vinstra horn gridsins miðað við fætur (miðja, neðri brún)
FRAMES = {"f_tofa_0": (-8, -14), "f_tofa_1": (-8, -14), "f_tofa_2": (-9, -11),
          "f_tofa_3": (-9, -11), "f_tofa_vor": (-9, -10), "f_tofa_hvaes": (-9, -7)}


class FylgjaAddon(Addon):
    order = 75

    def __init__(self, run):
        super().__init__(run)
        self.scope = None               # None, "floor" eða "run"
        self.t = 0.0
        self._reset_body(None)
        self._dims = {}

    def _reset_body(self, pos):
        self.pos = Vector2(pos) if pos is not None else Vector2()
        self.trail = []
        self.state = "sit"
        self.facing = 1
        self.walked = 0.0
        self.still_ms = 0.0
        self.idle_ms = 1e9              # ms síðan hún hreyfði sig síðast
        self.target = None              # óvinurinn sem hún bendir á (eða None)
        self.hissing = False
        self.at_gate = False
        self.dodge = None               # [stefna Vector2, ms]
        self.dodge_cd = 0.0
        self._last_player = None

    # ── Líftími ───────────────────────────────────
    @property
    def active(self):
        return self.scope is not None

    def on_enter(self):
        self.scope = None
        self._reset_body(None)

    def on_floor(self):
        if self.scope == "floor":
            self.scope = None
        player = self.run.player
        self._reset_body(player.pos if (self.active and player is not None) else None)

    def summon(self, scope, pos):
        """Fylgjan fer með Sunnu: "floor" út hæðina, "run" út runið."""
        if self.scope != "run":
            self.scope = scope
        self._reset_body(pos)

    # ── Uppfærsla ─────────────────────────────────
    def update_always(self, dt):
        self.t += dt

    def update(self, dt):
        run = self.run
        player = run.player
        if not self.active or player is None:
            return
        ms = dt * 1000.0
        ppos = Vector2(player.pos)
        if self._last_player is not None and (ppos - self._last_player).length_squared() > 0.01:
            self.still_ms = 0.0
        else:
            self.still_ms += ms
        self._last_player = ppos
        self._update_trail(ppos)
        self.at_gate = self._boss_time()
        if self.at_gate:
            goal = self._gate_spot()
        elif (ppos - self.pos).length() <= C["follow_dist"] + 1:
            goal = Vector2(self.pos)    # nógu nærri: hún bíður (sest ef Sunna stendur kyrr)
        else:
            goal = self._trail_target(ppos)
        if (goal - self.pos).length() > C["teleport_dist"]:
            self.pos = Vector2(goal)
            self.trail = [Vector2(ppos)]
        moved = self._move_toward(goal, dt)
        self.idle_ms = 0.0 if moved > 0.05 else self.idle_ms + ms
        self._update_dodge(ms)
        # Viðvörun (ekki við hliðið í Boss-bardaga: hún truflar ekki).
        self.hissing = not self.at_gate and not player.dead and (
            run.shadow is not None or getattr(run, "_shadow_ms", None) is not None)
        self.target = None if self.at_gate else self.find_target()
        if self.target is not None:
            dx = self.target.pos.x - self.pos.x
            if abs(dx) > 0.5:
                self.facing = 1 if dx > 0 else -1
        elif moved > 0.05:
            d = goal - self.pos
            if abs(d.x) > 0.3:
                self.facing = 1 if d.x > 0 else -1
        elif self.at_gate:
            hall = run.floor.boss_room if run.floor is not None else None
            if hall is not None:
                self.facing = 1 if hall.center_px()[0] > self.pos.x else -1
        if self.hissing:
            self.state = "hiss"
        elif self.target is not None:
            self.state = "alert"
        elif moved > 0.05 or (self.idle_ms < C["sit_ms"] and self.still_ms < C["sit_ms"]):
            self.state = "trot"
        else:
            self.state = "sit"

    def _update_trail(self, ppos):
        trail = self.trail
        if not trail:
            trail.append(Vector2(ppos))
            return
        if (ppos - trail[-1]).length() >= C["trail_step"]:
            trail.append(Vector2(ppos))
            if len(trail) > C["trail_len"]:
                del trail[0]

    def _trail_target(self, ppos):
        """Punkturinn follow_dist aftur eftir slóð Sunnu (svo hún fari fyrir horn)."""
        need = float(C["follow_dist"])
        prev = ppos
        for point in reversed(self.trail):
            seg = (prev - point).length()
            if seg >= need and seg > 0:
                return prev + (point - prev) * (need / seg)
            need -= seg
            prev = point
        return Vector2(prev)

    def _move_toward(self, goal, dt):
        d = goal - self.pos
        dist = d.length()
        if dist <= ARRIVE_EPS:
            return 0.0
        speed = C["catchup_speed"] if dist > C["catchup_dist"] else C["speed"]
        step = min(dist, speed * dt)
        self.pos += d * (step / dist)
        self.walked += step
        return step

    def _boss_time(self):
        run = self.run
        if not run.boss_gates or run.floor is None or run.floor.boss_room is None:
            return False
        return bool(getattr(run.ctx, "boss_fight", False)) or run.in_boss_hall()

    def _gate_spot(self):
        run = self.run
        gate = Vector2(run.boss_gates[0].pos)
        center = Vector2(run.floor.boss_room.center_px())
        d = gate - center
        if d.length_squared() == 0:
            return gate
        return gate + d.normalize() * C["gate_px"]

    def _update_dodge(self, ms):
        if self.dodge_cd > 0:
            self.dodge_cd -= ms
        if self.dodge is not None:
            direction, left = self.dodge
            step = min(left, ms)
            self.pos += direction * (C["dodge_px"] * step / C["dodge_ms"])
            self.dodge[1] -= ms
            if self.dodge[1] <= 0:
                self.dodge = None
            return
        if self.dodge_cd > 0:
            return
        rng2 = C["dodge_range"] ** 2
        for e in self.run.enemies:
            if not e.alive or e.dead or e.fsm.state not in WINDUP_STATES | ATTACK_STATES:
                continue
            away = self.pos - e.pos
            if away.length_squared() > rng2:
                continue
            if away.length_squared() < 1e-6:
                away = Vector2(1, 0)
            side = Vector2(-away.y, away.x).normalize()
            if (int(self.t * 10) & 1):
                side = -side
            self.dodge = [side, float(C["dodge_ms"])]
            self.dodge_cd = DODGE_CD_MS
            break

    def find_target(self):
        """Næsti óupplýsti óvinur innan warn_range (eða Skuggabaldur þegar hún hvæsir).
        Upplýstir óvinir, Bossar og dauðir teljast ekki."""
        run = self.run
        if self.hissing and run.shadow is not None and run.shadow.alive:
            return run.shadow
        best, best_d = None, float(C["warn_range"]) ** 2
        for e in run.enemies:
            if not e.alive or e.dead or e is run.boss or e is run.shadow:
                continue
            if getattr(e, "lit", True):
                continue
            d = (e.pos - self.pos).length_squared()
            if d <= best_d:
                best, best_d = e, d
        return best

    # ── Bendirinn ─────────────────────────────────
    def origin(self):
        return self.pos + Vector2(0, ORIGIN_DY)

    def pointer_pixels(self):
        """Heims-pixlar neistans [(x, y)] í átt að target (tómt ef enginn)."""
        target = self.target
        if not self.active or target is None:
            return []
        o = self.origin()
        d = target.pos - o
        dist = d.length()
        if dist < 1e-6:
            return []
        u = d / dist
        pd = min(float(C["pointer_dist"]), dist - C["pointer_clear"] - ARROW_REACH)
        if pd < SPARK_MIN_DIST:
            return []
        p = o + u * pd
        n = Vector2(-u.y, u.x)
        pts = []
        for a, b in ARROW_SHAPE:
            q = p + u * a + n * b
            pt = (int(math.floor(q.x)), int(math.floor(q.y)))
            if pt not in pts:
                pts.append(pt)
        return pts

    def pointer_glow_pixels(self, pts=None):
        """Heims-pixlar daufa bjarmans: 8-nágrannar örvarinnar sem eru ekki örin sjálf."""
        if pts is None:
            pts = self.pointer_pixels()
        core = set(pts)
        out = []
        for x, y in pts:
            for dy in (-1, 0, 1):
                for dx in (-1, 0, 1):
                    q = (x + dx, y + dy)
                    if q not in core and q not in out:
                        out.append(q)
        return out

    def spark_level(self):
        period = SPARK_HISS_PERIOD_S if self.hissing else SPARK_PERIOD_S
        return SPARK_MIN + (1 - SPARK_MIN) * (0.5 + 0.5 * math.sin(2 * math.pi * self.t / period))

    # ── Teikning ──────────────────────────────────
    def frame(self):
        """(nafn, ox, oy, aukahliðrun x, y) núverandi ramma."""
        if self.state == "hiss":
            dx = 1 if int(self.t * 1000 / SHIVER_MS) % 2 else 0
            return "f_tofa_hvaes", dx, 0
        if self.state == "alert":
            return "f_tofa_vor", 0, 0
        if self.state == "trot":
            f = 2 + int(self.walked / TROT_STRIDE) % 2
            return f"f_tofa_{f}", 0, 0
        cyc = self.t % SIT_BLINK_S
        return ("f_tofa_1" if SIT_BLINK_S - 0.65 < cyc < SIT_BLINK_S - 0.35 else "f_tofa_0"), 0, 0

    def _hop(self):
        if self.dodge is None:
            return 0
        p = 1.0 - max(0.0, self.dodge[1]) / C["dodge_ms"]
        return int(round(HOP_PX * math.sin(math.pi * p)))

    def _topleft(self, name, img, cam, extra):
        ox, oy = FRAMES[name]
        sx = round(self.pos.x - cam[0]) + extra[0]
        sy = round(self.pos.y - cam[1]) + extra[1] - self._hop()
        if self.facing < 0:
            return sx - ox - img.get_width() + 1, sy + oy - 1
        return sx + ox - 1, sy + oy - 1

    def _visible(self):
        run = self.run
        if run.see_all or run.floor is None:
            return True
        return run.floor.tile_at(self.pos) in run.visible

    def draw_over(self, surf, cam, alpha):
        assets = Entity.assets
        if not self.active or assets is None or not self._visible():
            return
        name, ex, ey = self.frame()
        img = assets.sprite(name, flip=self.facing < 0)
        Entity.blit_alpha(surf, img, self._topleft(name, img, cam, (ex, ey)), FOX_ALPHA)

    def _ghost(self, name, flip):
        key = (name, flip)
        img = self._dims.get(key)
        if img is None:
            src = Entity.assets.sprite(name, flip=flip)
            body = src.copy()
            body.fill(GHOST_DIM + (255,), special_flags=pygame.BLEND_RGBA_MULT)
            img = pygame.Surface(src.get_size())
            img.fill((0, 0, 0))
            img.blit(body, (0, 0))
            self._dims[key] = img
        return img

    def draw_emissive(self, surf, cam, alpha):
        assets = Entity.assets
        if not self.active or assets is None or not self._visible():
            return
        name, ex, ey = self.frame()
        flip = self.facing < 0
        ghost = self._ghost(name, flip)
        surf.blit(ghost, self._topleft(name, ghost, cam, (ex, ey)),
                  special_flags=pygame.BLEND_RGB_ADD)
        eyes = assets.sprite(name, flip=flip, eyes=True)
        surf.blit(eyes, self._topleft(name, eyes, cam, (ex, ey)),
                  special_flags=pygame.BLEND_RGB_ADD)
        pts = self.pointer_pixels()
        if pts:
            lv = self.spark_level()
            g = ARROW_GLOW_MIN + (1 - ARROW_GLOW_MIN) * (lv - SPARK_MIN) / (1 - SPARK_MIN)
            glow = tuple(int(ch * g) for ch in ARROW_GLOW)
            for x, y in self.pointer_glow_pixels(pts):
                surf.fill(glow, (round(x - cam[0]), round(y - cam[1]), 1, 1),
                          special_flags=pygame.BLEND_RGB_ADD)
            for i, (x, y) in enumerate(pts):
                k = lv if i == 0 else lv * 0.8               # oddurinn skærastur
                c = tuple(int(ch * k) for ch in SPARK_COLOR)
                surf.fill(c, (round(x - cam[0]), round(y - cam[1]), 1, 1),
                          special_flags=pygame.BLEND_RGB_ADD)


ADDON = FylgjaAddon
