"""Elite-afbrigði með reglu (v3 · V25; PLAN-V3.md, V25).

Hver hæð á þrjú nafngreind Elite, hvert með eina reglu úr sögunni. Afbrigði veru sem er
til er undirklasi hennar og HELDUR `enemy_id` grunnverunnar (svo `cfg`, sprite,
`kills_by_enemy` og próf sem lesa `enemy_id == "draugur"` standist) og fær `variant_id`.
Tölur reglnanna eru í `config.ELITE_VARIANTS[variant_id]` (skráð í
`content/packs/v25_elite.py`); HP Elite = HP grunnverunnar × `hp_mult` (2,2 eins og
`ELITE["hp_mult"]`, Giljagaur 4). Tilberamóðir og Gáttaþefur eru nýjar verur (eigin
einingar). `ELITE_CLASSES = {variant_id: klasi}` er sér tafla, ekki í `ENEMY_CLASSES`.

    1. hæð  Móri (sjálfgildi)   Draugur       tveir Draugar fylgja honum og rísa aftur
            Fjalla-Eyvindur     Útilegumaður  þrír steinar í blævæng, stekkur til hliðar
            Tilberamóðir        (ný)          sendir Tilbera; þýfið læknar hana
    2. hæð  Vatnanykur (sjálfg.) Nykur        áhlaup sem hittir ber Sunnu að veggnum
            Mývatns-Skotta      Skotta        Kuldaskýið eltir Sunnu
            Finngálkn           Skoffín       augnaráðið sópar; Blossi í miðun vankar það
    3. hæð  Leppalúði (sjálfg.) Hurðaskellir  tveir skellir, svo latur og særanlegri
            Giljagaur           Stúfur        leynist í gili utan ljóss og stekkur fram
            Gáttaþefur          (ný)          innsog dregur Sunnu að honum, svo bit

Fylgdarmenn (Draugar Móra, Tilberar Tilberamóður) eru EKKI í `director.enemies` né budget:
`spawn_escort` spawnar þá með `world.spawn_enemy`, merkir `extra = True` og skráir í
`ctx.escorts`. Þeir hverfa án herfangs (`alive = False`, ekkert `enemy_killed`) þegar
Elite-veran fellur (`dismiss_escorts`), eða þegar herbergið er hreinsað
(`addons/v25_elite.py`); drepnir skilja þeir ekkert herfang eftir.

Þvinguð hreyfing (burður Vatnanykurs, stökk Fjalla-Eyvindar og Giljagaurs, innsog
Gáttaþefs) fer um `push_within`: `move_circle` á `floor.is_wall` (veggir og læstar dyr),
og staða sem lendir utan herbergisins er aldrei tekin.

Val afbrigðis hæðarinnar: `choose_floor_elite(game, seed, hæð)` (RunState.floor_elite).
"""

import math

import pygame
from pygame.math import Vector2

from ... import config
from ...combat.collision import (Attack, circle_hits_wall, draw_telegraph_ring, has_los,
                                 move_circle, raycast_wall, telegraph_blink_on)
from ...config import COLORS, TILE
from ...world.variety import pick, variety_on
from ..actor import Actor
from .base import Enemy, enemy_hp
from .draugur import Draugur
from .hurdaskellir import WAVE_THICKNESS, Hurdaskellir
from .nykur import Nykur
from .skoffin import Skoffin
from .skotta import Skotta
from .stufur import ATTACK_ACTIVE_MS as BITE_ACTIVE_MS, Stufur
from .utilegumadur import STONE_COLOR, STONE_RADIUS, Utilegumadur

ELITE_SALT = 0xE117E                # salt vals afbrigðis (PLAN-V3.md, V25)
META_KEYS = frozenset(("base", "floor", "hp_mult", "default"))   # ekki rúlutölur
RISE_RING_RADIUS = TILE // 2 - 1    # viðvörunarhringur Draugs sem rís (sami og spawn)
ESCORT_ANGLES = (180.0, 0.0)        # fylgdarmenn Móra: vinstra og hægra megin við hann
CARRY_SLACK_PX = 12                 # burður: Sunna losnar sé hún lengra frá Nykri en þetta
LEAP_MIN_PX = 4                     # styttra stökk en þetta er ekki tekið
GILL_RETRY_MS = 400                 # Giljagaur leitar aftur að gili eftir þetta
GILL_ARRIVE_PX = 1.5                # kominn í gilið
_EPS = 1e-6
_NEIGHBOURS = ((1, 0), (-1, 0), (0, 1), (0, -1))


# ══ Töflurnar ══════════════════════════════════════
def variants():
    """config.ELITE_VARIANTS (efnisskráin hleðst ef taflan er ekki komin)."""
    table = getattr(config, "ELITE_VARIANTS", None)
    if table is None:
        from ... import content
        content.ensure_loaded()
        table = getattr(config, "ELITE_VARIANTS", {})
    return table


def variant_cfg(variant_id):
    return variants()[variant_id]


def floor_variants(floor):
    """Afbrigði hæðarinnar í skráningarröð (sjálfgildið fyrst)."""
    return [vid for vid, v in variants().items() if v.get("floor") == floor]


def default_variant(floor):
    """Sjálfgefna Elite hæðarinnar (Móri, Vatnanykur, Leppalúði), eða None."""
    for vid in floor_variants(floor):
        if variants()[vid].get("default"):
            return vid
    return None


def choose_floor_elite(game, seed, floor):
    """Afbrigði hæðarinnar. Sjálfgildið nema `variety_on(game)` (S16); þá jafnt úr
    sjálfgildinu og opnum afbrigðum hæðarinnar (gate.allowed("elite", …), V21), og
    nýopnað afbrigði (gate.fresh("elite")) gengur fyrir. Eigin slembiröð (pick,
    salt ELITE_SALT); run.rng er ekki snert."""
    default = default_variant(floor)
    if default is None or not variety_on(game):
        return default
    from ...meta.unlocks import gate_of
    gate = gate_of(game)
    options = list(gate.allowed("elite", floor_variants(floor)))
    if default not in options:
        options.insert(0, default)
    for vid in gate.fresh("elite"):
        if vid in options:
            return vid
    return pick(seed, floor, ELITE_SALT, options)


def variant_hp(cfg, biome_index, mult):
    """HP Elite-afbrigðis: HP grunnverunnar á hæðinni × mult (námundað eins og enemy_hp)."""
    return max(1, int(round(enemy_hp(cfg, biome_index, elite=False) * float(mult))))


# ══ Fylgdarmenn ════════════════════════════════════
def escorts_of(world):
    """ctx.escorts heimsins (búinn til ef vantar), eða None án ctx."""
    ctx = getattr(world, "ctx", None)
    if ctx is None:
        return None
    lst = getattr(ctx, "escorts", None)
    if lst is None:
        lst = ctx.escorts = []
    return lst


def spawn_escort(owner, enemy_id, pos, cls=None):
    """Fylgdarmaður `owner`: `world.spawn_enemy(enemy_id, pos)` (ekki Elite), klasinn
    `cls` (undirklasi þess sem spawn_enemy skilar), `extra = True`, `escort_of = owner`
    og skráður í ctx.escorts. Skilar verunni eða None."""
    world = owner.world
    spawn = getattr(world, "spawn_enemy", None)
    if spawn is None:
        return None
    enemy = spawn(enemy_id, Vector2(pos))
    if enemy is None:
        return None
    if cls is not None and type(enemy) is not cls and issubclass(cls, type(enemy)):
        enemy.__class__ = cls           # sama veran, regla fylgdarmannsins
    enemy.extra = True
    enemy.escort_of = owner
    lst = escorts_of(world)
    if lst is not None:
        lst[:] = [e for e in lst if e.alive]
        lst.append(enemy)
    return enemy


def vanish(enemy):
    """Veran hverfur án herfangs (eins og verur varðhundsins, V02): engin enemy_killed."""
    if not enemy.alive:
        return False
    cancel = getattr(enemy, "cancel_attack", None)
    if callable(cancel):
        cancel()
    enemy.alive = False
    return True


def dismiss_escorts(world, owner=None):
    """Fylgdarmenn `owner` (allir ef None) hverfa; skilar fjöldanum sem hvarf. Dauðir
    fylgdarmenn (í dauðafade) eru látnir dofna."""
    lst = escorts_of(world)
    if not lst:
        return 0
    n, keep = 0, []
    for e in lst:
        if owner is not None and getattr(e, "escort_of", None) is not owner:
            if e.alive:
                keep.append(e)
            continue
        if e.alive and not getattr(e, "dead", False):
            vanish(e)
            n += 1
    lst[:] = keep
    return n


# ══ Herbergið og þvinguð hreyfing ═════════════════
def fight_room(world, pos):
    """Herbergi bardagans ef pos er í því, annars herbergið sem pos er í (None á gangi
    eða í gerviheimi án herbergja)."""
    floor = getattr(world, "floor", None)
    if floor is None or not getattr(floor, "rooms", None):
        return None
    director = getattr(world, "director", None)
    room = director.room if director is not None and director.active else None
    tile = floor.tile_at(pos)
    if room is not None and room.contains_tile(*tile):
        return room
    return floor.room_at(pos)


def push_within(world, pos, radius, delta, room=None):
    """Hringur í pos færður um delta með move_circle (stöðvast við veggi og læstar dyr).
    Lendi miðjan utan `room` er ekki fært. Skilar (ný staða, True ef stöðvaðist)."""
    pos = Vector2(pos)
    delta = Vector2(delta)
    floor = getattr(world, "floor", None)
    if floor is None:
        return pos + delta, False
    new, hit_x, hit_y = move_circle(floor.is_wall, pos, radius, delta)
    if room is not None and not room.contains_tile(*floor.tile_at(new)):
        return pos, True
    return new, bool(hit_x or hit_y)


def free_spot(world, pos, radius, room=None):
    """True ef hringurinn rúmast á gólfi í pos (og í room ef gefið)."""
    floor = getattr(world, "floor", None)
    if floor is None:
        return True
    tx, ty = floor.tile_at(pos)
    if not floor.is_floor_tile(tx, ty) or floor.is_wall(tx, ty):
        return False
    if room is not None and not room.contains_tile(tx, ty):
        return False
    return not circle_hits_wall(floor.is_wall, pos.x, pos.y, radius)


def _visible(world, pos):
    if getattr(world, "see_all", False):
        return True
    floor = getattr(world, "floor", None)
    visible = getattr(world, "visible", None)
    return floor is None or visible is None or floor.tile_at(pos) in visible


# ══ Grunnur afbrigðanna ════════════════════════════
class EliteVariant:
    """Blanda á undan klasa grunnverunnar: cfg = ENEMIES[enemy_id] með tölum reglunnar
    úr ELITE_VARIANTS[variant_id] ofan á, `vcfg` = færslan sjálf, og Elite fær
    HP × vcfg["hp_mult"]."""

    variant_id = None

    def load_cfg(self):
        base = super().load_cfg()
        rule = {k: v for k, v in variant_cfg(self.variant_id).items() if k not in META_KEYS}
        return {**base, **rule}

    def __init__(self, world, pos, biome_index=None, elite=False):
        self.vcfg = variant_cfg(self.variant_id)
        super().__init__(world, pos, biome_index=biome_index, elite=elite)
        if self.elite:
            self.max_hp = self.hp = variant_hp(self.cfg, biome_index,
                                                self.vcfg.get("hp_mult", 1.0))


# ══ 1. hæð ═════════════════════════════════════════
class EscortDraugur(Draugur):
    """Fylgdarmaður Móra: venjulegur Draugur (extra) sem skilur ekkert herfang eftir."""

    def drop_loot(self):
        pass


class Mori(EliteVariant, Draugur):
    """Móri, fylgja ættarinnar: tveir Draugar koma með honum; hvor rís aftur rise_ms eftir
    dauða (rise_warn_ms viðvörun: rauður hringur þar sem hann féll) meðan Móri lifir.
    Þegar Móri fellur hverfa þeir."""

    variant_id = "mori"

    def __init__(self, world, pos, biome_index=None, elite=False):
        super().__init__(world, pos, biome_index=biome_index, elite=elite)
        n = int(self.vcfg["escorts"])
        self.escort_slots = [None] * n          # núverandi fylgdarmaður hvers sætis
        self.rise_left = [None] * n             # ms þar til hann rís aftur
        self.rise_pos = [None] * n              # hvar hann rís (þar sem hann féll)
        self.escorts_out = False

    # ── Fylgdarmennirnir ──────────────────────────
    def _escort_spot(self, pos):
        room = fight_room(self.world, self.pos)
        radius = float(config.ENEMIES[self.vcfg["escort"]]["radius"])
        pos = Vector2(pos)
        if free_spot(self.world, pos, radius, room):
            return pos
        return Vector2(self.pos)

    def _spawn(self, slot, pos):
        e = spawn_escort(self, self.vcfg["escort"], self._escort_spot(pos), EscortDraugur)
        self.escort_slots[slot] = e
        return e

    def spawn_escorts(self):
        """Fylgdarmennirnir birtast (einu sinni, í fyrstu uppfærslu Móra)."""
        self.escorts_out = True
        off = float(self.vcfg["escort_offset_px"])
        for slot in range(len(self.escort_slots)):
            a = math.radians(ESCORT_ANGLES[slot % len(ESCORT_ANGLES)])
            self._spawn(slot, self.pos + Vector2(math.cos(a), math.sin(a)) * off)

    def rising(self):
        """[(staður, ms eftir)] Drauga sem eru í viðvörun (rísa innan rise_warn_ms)."""
        warn = float(self.vcfg["rise_warn_ms"])
        return [(self.rise_pos[i], left) for i, left in enumerate(self.rise_left)
                if left is not None and left <= warn + _EPS]

    def _tick_escorts(self, ms):
        for i, e in enumerate(self.escort_slots):
            if e is not None and getattr(e, "dead", False):
                self.rise_left[i] = float(self.vcfg["rise_ms"])
                self.rise_pos[i] = Vector2(e.pos)
                self.escort_slots[i] = None
            elif e is not None and not e.alive:
                self.escort_slots[i] = None         # horfinn án dauða: rís ekki
            left = self.rise_left[i]
            if left is None:
                continue
            left -= ms
            if left <= _EPS:
                self.rise_left[i] = None
                self._spawn(i, self.rise_pos[i])
            else:
                self.rise_left[i] = left

    def update(self, dt):
        super().update(dt)
        if self.dead or not self.alive:
            return
        if not self.escorts_out:
            self.spawn_escorts()
        self._tick_escorts(dt * 1000.0)

    def die(self, source=None):
        if self.dead:
            return
        super().die(source)
        self.rise_left = [None] * len(self.rise_left)
        dismiss_escorts(self.world, owner=self)

    # ── Teikning ──────────────────────────────────
    def draw_emissive(self, surf, cam, alpha):
        if not self.dead:
            total = float(self.vcfg["rise_warn_ms"])
            color = pygame.Color(COLORS["danger"])
            for pos, left in self.rising():
                if not _visible(self.world, pos):
                    continue
                if not telegraph_blink_on(max(0.0, total - left)):
                    continue
                center = (round(pos.x - cam[0]), round(pos.y - cam[1]))
                draw_telegraph_ring(surf, color, center, RISE_RING_RADIUS)
        super().draw_emissive(surf, cam, alpha)


class Eyvindur(EliteVariant, Utilegumadur):
    """Fjalla-Eyvindur, fóthvatastur allra: kastar `stones` steinum í `fan_deg` blævæng
    (viðvörun eins og Útilegumaður) og stekkur eftir hvert kast leap_px til hliðar,
    lóðrétt á Sunnu, aldrei í vegg (hliðin sem rúmar stökkið; víxlast annars)."""

    variant_id = "eyvindur"

    def __init__(self, world, pos, biome_index=None, elite=False):
        super().__init__(world, pos, biome_index=biome_index, elite=elite)
        self.leap_dir = Vector2(0, 0)
        self.leap_left = 0.0
        self.leap_side = 1
        self.leap_room = None

    def fan_dirs(self):
        n = max(1, int(self.vcfg["stones"]))
        fan = float(self.vcfg["fan_deg"])
        if n == 1:
            return [Vector2(self.aim_dir)]
        return [self.aim_dir.rotate(-fan / 2 + fan * i / (n - 1)) for i in range(n)]

    def enter_attack(self):
        cfg = self.cfg
        spawn = getattr(self.world, "spawn_projectile", None)
        if spawn is not None:
            for d in self.fan_dirs():
                spawn(pos=Vector2(self.pos), velocity=d * cfg["proj_speed"],
                      damage=cfg["damage"], owner="enemy", radius=STONE_RADIUS,
                      max_range=cfg["proj_range"], source=self, color=STONE_COLOR)
        self.cooldown_left_ms = float(cfg["cooldown_ms"])

    def state_attack(self, dt):
        self.fsm.set_state("leap")

    def plan_leap(self):
        """Stefna og lengd stökksins: lóðrétt á Sunnu; sú hlið sem rúmar leap_px (fyrst
        sú sem víxlast að), annars sú sem rúmar lengra. Stytta en LEAP_MIN_PX: ekkert."""
        self.leap_left = 0.0
        p = self.player
        d = (Vector2(p.pos) - self.pos) if p is not None else Vector2(1, 0)
        if d.length_squared() <= _EPS:
            d = Vector2(self.facing, 0)
        perp = Vector2(-d.y, d.x).normalize()
        dist_px = float(self.vcfg["leap_px"])
        self.leap_room = fight_room(self.world, self.pos)
        best = None
        for side in (self.leap_side, -self.leap_side):
            end, _ = push_within(self.world, self.pos, self.radius, perp * side * dist_px,
                                 self.leap_room)
            got = (end - self.pos).length()
            if best is None or got > best[1] + _EPS:
                best = (side, got)
            if got >= dist_px - 0.5:
                best = (side, got)
                break
        side, got = best
        if got < LEAP_MIN_PX:
            return False
        self.leap_dir = perp * side
        self.leap_left = got
        self.leap_side = -side
        return True

    def enter_leap(self):
        self.plan_leap()

    def state_leap(self, dt):
        v = self.vcfg
        speed = float(v["leap_px"]) / (float(v["leap_ms"]) / 1000.0)
        step = min(self.leap_left, speed * dt)
        if step > _EPS:
            self.pos, blocked = push_within(self.world, self.pos, self.radius,
                                            self.leap_dir * step, self.leap_room)
            self.leap_left = 0.0 if blocked else self.leap_left - step
        if self.leap_left <= _EPS or self.fsm.elapsed(2 * float(v["leap_ms"])):
            self.leap_left = 0.0
            self.fsm.set_state("recover")


# ══ 2. hæð ═════════════════════════════════════════
class Vatnanykur(EliteVariant, Nykur):
    """Vatnanykur, sá sem snertir hann festist: áhlaup sem hittir (2 dmg eins og Nykur)
    ber Sunnu með sér að veggnum (push_within: stöðvast við vegg og læstar dyr, aldrei
    út úr herberginu). Dash losar hana, og hún losnar þegar annað hvort rekst á vegg."""

    variant_id = "vatnanykur"

    def __init__(self, world, pos, biome_index=None, elite=False):
        super().__init__(world, pos, biome_index=biome_index, elite=elite)
        self.carrying = False
        self.carry_room = None
        self.carried_px = 0.0           # hve langt Sunna hefur borist í þessu áhlaupi

    def holds_player(self):
        return self.carrying and self.player_alive()

    def release_player(self):
        self.carrying = False

    def _charge_contact(self):
        if self._charge_resolved or not self.player_alive():
            return
        p = self.player
        if (p.pos - self.pos).length() > self.radius + p.radius:
            return
        if p.invulnerable:
            self._charge_resolved = True
            self._emit("iframe_dodge", source_id=self.source_id)
        elif p.take_damage(self.cfg["damage"], self):
            self._charge_resolved = True
            self.carrying = True
            self.carried_px = 0.0
            self.carry_room = fight_room(self.world, self.pos)

    def _carry(self, moved):
        p = self.player
        if p is None or p.dead or getattr(p, "state", None) == "dash":
            self.carrying = False             # Dash losar
            return
        if moved.length_squared() <= _EPS:
            return
        before = Vector2(p.pos)
        p.pos, blocked = push_within(self.world, p.pos, p.radius, moved, self.carry_room)
        self.carried_px += (p.pos - before).length()
        if blocked or (p.pos - self.pos).length() > self.radius + p.radius + CARRY_SLACK_PX:
            self.carrying = False

    def state_charge(self, dt):
        floor = self.world.floor
        delta = self.charge_dir * (self.cfg["charge_speed"] * self.slow_mult * dt)
        before = Vector2(self.pos)
        if floor is not None:
            self.pos, hit_x, hit_y = move_circle(floor.is_wall, self.pos, self.radius, delta)
        else:
            self.pos += delta
            hit_x = hit_y = False
        if self.carrying:
            self._carry(self.pos - before)
        self._charge_contact()
        if hit_x or hit_y:
            self.carrying = False
            self._hit_wall()

    def exit_charge(self):
        self.carrying = False

    def enter_stunned(self):
        super().enter_stunned()
        self.carrying = False

    def die(self, source=None):
        self.carrying = False
        super().die(source)


class MyvatnsSkotta(EliteVariant, Skotta):
    """Mývatns-Skotta: Kuldaskýið eltir Sunnu á cloud_follow_speed meðan það lifir (og
    Skotta stendur); blink_cd_ms 2000 í stað 4000 (cfg)."""

    variant_id = "myvatnsskotta"

    def __init__(self, world, pos, biome_index=None, elite=False):
        super().__init__(world, pos, biome_index=biome_index, elite=elite)
        self.clouds = []

    def enter_cast(self):
        cfg = self.cfg
        add_zone = getattr(self.world, "add_zone", None)
        if add_zone is not None and self.cast_pos is not None:
            zone = add_zone(kind="cold", pos=Vector2(self.cast_pos),
                            radius=cfg["cloud_radius"], ms=cfg["cloud_ms"],
                            drain=cfg["cloud_drain"], slow=cfg["cloud_slow"], source=self)
            if zone is not None:
                self.clouds.append(zone)
        self.cooldown_left_ms = float(cfg["cooldown_ms"])

    def drift_clouds(self, dt):
        self.clouds = [z for z in self.clouds if z.alive]
        p = self.player
        if not self.clouds or p is None or p.dead:
            return
        step = float(self.vcfg["cloud_follow_speed"]) * dt
        for z in self.clouds:
            d = Vector2(p.pos) - z.pos
            dist = d.length()
            if dist <= step:
                z.pos = Vector2(p.pos)
            elif dist > _EPS:
                z.pos = z.pos + d * (step / dist)

    def update(self, dt):
        super().update(dt)
        if not self.dead and self.alive:
            self.drift_clouds(dt)


class Finngalkn(EliteVariant, Skoffin):
    """Finngálkn, þolir ekki spegilmynd sína: augnaráðið sópar sweep_deg á sweep_ms
    (viðvörun: rauður geiri í windup_ms). Blossi innan mirror_px meðan það miðar: vankað
    mirror_stun_ms og mirror_hit damage."""

    variant_id = "finngalkn"

    def __init__(self, world, pos, biome_index=None, elite=False):
        super().__init__(world, pos, biome_index=biome_index, elite=elite)
        self.warning = None
        self.sweep_center = 0.0         # læst stefna (gráður) við upphaf miðunar
        self.beam = None

    def sweep_angle(self, t_ms):
        v = self.vcfg
        f = max(0.0, min(1.0, t_ms / float(v["sweep_ms"])))
        return self.sweep_center - v["sweep_deg"] / 2 + v["sweep_deg"] * f

    def _beam_end(self, deg):
        d = Vector2(1, 0).rotate(deg)
        p1 = self.pos + d * self.cfg["beam_range"]
        hit = raycast_wall(self._is_wall, self.pos, p1)
        return Vector2(hit) if hit is not None else p1

    def enter_windup(self):
        self.emit_telegraph()
        self._aim_at_player()
        self.sweep_center = math.degrees(math.atan2(self.aim_dir.y, self.aim_dir.x))
        self.warning = Attack("sector", damage=0, telegraph_ms=self.cfg["windup_ms"],
                              active_ms=0, source=self, origin=Vector2(self.pos),
                              direction_deg=self.sweep_center,
                              arc_deg=self.vcfg["sweep_deg"],
                              range_px=self.cfg["beam_range"])

    def state_windup(self, dt):
        if self.blinded:
            self.fsm.set_state("idle")
            return
        if self.warning is not None:
            self.warning.update(dt)
        if self.fsm.elapsed(self.cfg["windup_ms"]):
            self.fsm.set_state("attack")

    def exit_windup(self):
        self.warning = None

    def enter_attack(self):
        cfg = self.cfg
        deg = self.sweep_angle(0.0)
        self.aim_dir = Vector2(1, 0).rotate(deg)
        self.beam = self.add_attack(Attack("segment", damage=cfg["damage"], telegraph_ms=0,
                                           active_ms=self.vcfg["sweep_ms"], source=self,
                                           p0=Vector2(self.pos), p1=self._beam_end(deg),
                                           width=cfg["beam_width"]))
        self.cooldown_left_ms = float(cfg["cooldown_ms"])

    def state_attack(self, dt):
        beam = self.beam
        if beam is not None and not beam.done:
            # Árásarformin uppfærast á eftir óvinum (kafli 22): hornið miðast við tímann
            # sem augnaráðið hefur eftir uppfærslu þessa skrefs.
            deg = self.sweep_angle(beam.time_ms + dt * 1000.0)
            self.aim_dir = Vector2(1, 0).rotate(deg)
            beam.p0 = Vector2(self.pos)
            beam.p1 = self._beam_end(deg)
        if self.fsm.elapsed(self.vcfg["sweep_ms"]):
            self.attack = None
            self.beam = None
            self.fsm.set_state("recover")

    def mirror_hit(self):
        """Blossi innan mirror_px meðan Finngálkn miðar?"""
        p = self.player
        return (self.fsm.state == "windup" and p is not None
                and self.dist_to(p) <= self.vcfg["mirror_px"] + _EPS)

    def on_flare(self):
        if self.dead:
            return
        mirror = self.mirror_hit()
        super().on_flare()
        if not mirror:
            return
        self.warning = None
        self.stun(self.vcfg["mirror_stun_ms"])
        self.fsm.set_state("stunned")
        world = self.world
        collision = getattr(world, "collision", None)
        amount = self.vcfg["mirror_hit"]
        if collision is not None:
            collision.deal_damage(self, amount, source=getattr(world, "player", None))
        else:
            self.take_damage(amount, "flare")

    def enter_stunned(self):
        super().enter_stunned()
        self.warning = None

    def die(self, source=None):
        self.warning = None
        super().die(source)

    def draw_emissive(self, surf, cam, alpha):
        if self.blinded and not self.dead:
            if self.seen():
                Actor.draw_emissive(self, surf, cam, alpha)
            return
        Enemy.draw_emissive(self, surf, cam, alpha)
        if self.dead or self.warning is None or not self.seen():
            return
        self.warning.draw_emissive(surf, cam, alpha)


# ══ 3. hæð ═════════════════════════════════════════
class Leppaludi(EliteVariant, Hurdaskellir):
    """Leppalúði, latur: skellir tvisvar (slam_warn_ms hringviðvörun á undan hvorum;
    radíus slam_radii[0] og svo slam_radii[1]), hvílir rest_ms og tekur
    rest_vulnerable_mult × damage á meðan."""

    variant_id = "leppaludi"

    def __init__(self, world, pos, biome_index=None, elite=False):
        super().__init__(world, pos, biome_index=biome_index, elite=elite)
        self.slam_index = 0

    def slam_radius(self):
        radii = self.vcfg["slam_radii"]
        return float(radii[min(self.slam_index, len(radii) - 1)])

    def windup_total_ms(self):
        return float(self.vcfg["slam_warn_ms"])

    def enter_windup(self):
        self.emit_telegraph()
        self.warning = Attack("circle", damage=0, telegraph_ms=self.vcfg["slam_warn_ms"],
                              active_ms=0, source=self, center=Vector2(self.pos),
                              radius=self.slam_radius())

    def state_windup(self, dt):
        if self.warning is not None:
            self.warning.update(dt)
        if self.fsm.elapsed(self.vcfg["slam_warn_ms"]):
            self.fsm.set_state("slam")

    def enter_slam(self):
        cfg = self.cfg
        self.snuff_braziers()
        self.wave = self.add_attack(Attack("ring", damage=cfg["damage"], telegraph_ms=0,
                                           active_ms=cfg["wave_ms"], source=self,
                                           center=Vector2(self.pos), radius=0.0,
                                           thickness=WAVE_THICKNESS))

    def state_slam(self, dt):
        cfg = self.cfg
        wave = self.wave
        if wave is not None and wave.phase == "active":
            t = (wave.time_ms + dt * 1000.0) / cfg["wave_ms"]
            wave.radius = self.slam_radius() * max(0.0, min(1.0, t))
        if self.fsm.elapsed(cfg["wave_ms"]):
            if self.slam_index + 1 < len(self.vcfg["slam_radii"]):
                self.slam_index += 1
                self.fsm.set_state("windup")
            else:
                self.fsm.set_state("rest")

    def enter_rest(self):
        self.vulnerable_mult = float(self.vcfg["rest_vulnerable_mult"])

    def state_rest(self, dt):
        if self.fsm.elapsed(self.vcfg["rest_ms"]):
            self.fsm.set_state(self.chase_state)

    def exit_rest(self):
        self.vulnerable_mult = 1.0
        self.slam_index = 0

    def resting(self):
        return self.fsm.state == "rest" and not self.dead

    def enter_chase(self):
        self.slam_index = 0

    def enter_stunned(self):
        super().enter_stunned()
        self.slam_index = 0

    def enter_fear(self):
        super().enter_fear()
        self.slam_index = 0


class Giljagaur(EliteVariant, Stufur):
    """Giljagaur leynist í gili og laumast að: kyrr á gólf-tile við vegg eða súlu utan
    ljóss er hann ósýnilegur (teiknar ekkert, ekki heldur augu) og ósæranlegur, mest
    hide_max_ms í senn. Komi Sunna innan reveal_px, lýsi ljós á gilið eða líði
    hide_max_ms kemur hann fram: ambush_warn_ms viðvörun (rauður hringur r ambush_radius
    þar sem Sunna stóð), stekkur og bítur (1 dmg); svo sýnilegur og særanlegur í
    exposed_ms og hleypur í næsta gil utan ljóss, mest gill_max_px í burtu. Finnist
    ekkert gil eltir hann eins og Stúfur. Án sjónlínu á Sunnu kemur hann fram án bits."""

    variant_id = "giljagaur"
    chase_state = "seek"

    def __init__(self, world, pos, biome_index=None, elite=False):
        super().__init__(world, pos, biome_index=biome_index, elite=elite)
        self.gill = None                # (tx, ty) gilsins sem hann stefnir á
        self.gill_retry_ms = 0.0
        self.exposed_ms = 0.0           # sýnilegur og særanlegur í þetta lengi enn
        self.hide_ms = 0.0
        self.ambush_target = None
        self.ambush_from = None
        self.ambush_dist = 0.0

    # ── Eiginleikar ───────────────────────────────
    @property
    def hiding(self):
        return self.fsm.state == "hidden" and not self.dead

    @property
    def hidden(self):
        return self.hiding

    @property
    def invulnerable(self):
        return self.hiding

    @property
    def intangible(self):                   # ── X22 (bylgja 6) ── í gili: ekki til
        return self.hiding

    def show_sprite(self):
        return not self.hiding and super().show_sprite()

    # ── Gil ───────────────────────────────────────
    def is_gill(self, tile, room=None):
        """Gólf-tile (í room) sem liggur að vegg eða súlu og hringurinn rúmast á."""
        floor = self.world.floor
        if floor is None:
            return False
        tx, ty = tile
        if not floor.is_floor_tile(tx, ty) or floor.is_wall(tx, ty):
            return False
        if room is not None and not room.contains_tile(tx, ty):
            return False
        if not any(floor.is_wall(tx + dx, ty + dy) for dx, dy in _NEIGHBOURS):
            return False
        return not circle_hits_wall(floor.is_wall, (tx + 0.5) * TILE, (ty + 0.5) * TILE,
                                    self.radius)

    def _lit(self, pos):
        lightmap = getattr(self.world, "lightmap", None)
        return lightmap.is_lit(pos) if lightmap is not None else False

    def find_gill(self):
        """Næsta gil utan ljóss í herberginu, mest gill_max_px í burtu, með sjónlínu frá
        honum og meira en reveal_px frá Sunnu. Jafnt: lægra (ty, tx). None ef ekkert."""
        floor = self.world.floor
        if floor is None:
            return None
        room = fight_room(self.world, self.pos)
        if room is None:
            return None
        v = self.vcfg
        max_d2 = float(v["gill_max_px"]) ** 2
        rev_d2 = float(v["reveal_px"]) ** 2
        p = self.player
        best = None
        for tile in room.interior_tiles():
            c = Vector2((tile[0] + 0.5) * TILE, (tile[1] + 0.5) * TILE)
            d2 = (c - self.pos).length_squared()
            if d2 > max_d2:
                continue
            if p is not None and (c - p.pos).length_squared() <= rev_d2:
                continue
            if not self.is_gill(tile, room) or self._lit(c):
                continue
            if not has_los(self._is_wall, self.pos, c):
                continue
            key = (d2, tile[1], tile[0])
            if best is None or key < best[0]:
                best = (key, tile)
        return None if best is None else best[1]

    def gill_center(self):
        if self.gill is None:
            return None
        return Vector2((self.gill[0] + 0.5) * TILE, (self.gill[1] + 0.5) * TILE)

    def can_hide(self):
        """Kyrr á gili utan ljóss, Sunna ekki innan reveal_px og ekki lengur sýnilegur."""
        if self.exposed_ms > _EPS or self.dead:
            return False
        floor = self.world.floor
        if floor is None or not self.is_gill(floor.tile_at(self.pos)):
            return False
        if self._lit(self.pos):
            return False
        p = self.player
        return p is None or self.dist_to(p) > self.vcfg["reveal_px"]

    def reveal_reason(self):
        """Hvers vegna hann kemur fram núna (None ef hann felur sig áfram)."""
        p = self.player
        if p is not None and not p.dead and self.dist_to(p) <= self.vcfg["reveal_px"]:
            return "near"
        if self._lit(self.pos):
            return "light"
        if self.hide_ms >= float(self.vcfg["hide_max_ms"]) - _EPS:
            return "time"
        return None

    # ── Stöður ────────────────────────────────────
    def state_seek(self, dt):
        ms = dt * 1000.0
        self.gill_retry_ms = max(0.0, self.gill_retry_ms - ms)
        if self.gill is None and self.gill_retry_ms <= 0:
            self.gill = self.find_gill()
            if self.gill is None:
                self.gill_retry_ms = float(GILL_RETRY_MS)
        goal = self.gill_center()
        if goal is None:
            Stufur.state_chase(self, dt)            # ekkert gil: eltir eins og Stúfur
            return
        if (goal - self.pos).length() > GILL_ARRIVE_PX:
            before = Vector2(self.pos)
            self.move_toward(goal, dt, self.speed)
            if (self.pos - before).length_squared() <= _EPS:
                self.gill = None                    # komst ekki: leitar aftur
                self.gill_retry_ms = float(GILL_RETRY_MS)
            return
        if self.can_hide():
            self.fsm.set_state("hidden")
        elif self.exposed_ms <= _EPS:
            self.gill = None                        # gilið er upplýst eða Sunna nærri
            self.gill_retry_ms = float(GILL_RETRY_MS)

    def enter_hidden(self):
        self.hide_ms = 0.0
        self.cancel_attack()

    def state_hidden(self, dt):
        self.hide_ms += dt * 1000.0
        reason = self.reveal_reason()
        if reason is None:
            return
        p = self.player
        if p is not None and not p.dead and self.has_los(p):
            self.fsm.set_state("ambush")
        else:
            self._expose()

    def _expose(self):
        self.exposed_ms = float(self.vcfg["exposed_ms"])
        self.gill = None
        self.gill_retry_ms = 0.0
        self.fsm.set_state("seek")

    def enter_ambush(self):
        self.emit_telegraph()
        v = self.vcfg
        p = self.player
        target = Vector2(p.pos) if p is not None else Vector2(self.pos)
        self.ambush_target = target
        self.ambush_from = None
        self.attack = None
        self.add_attack(Attack("circle", damage=self.cfg["damage"],
                               telegraph_ms=v["ambush_warn_ms"], active_ms=BITE_ACTIVE_MS,
                               source=self, center=Vector2(target),
                               radius=v["ambush_radius"]))

    def state_ambush(self, dt):
        v = self.vcfg
        warn = float(v["ambush_warn_ms"])
        leap = min(warn, float(v["ambush_leap_ms"]))
        t = self.fsm.time_ms
        if t >= warn - leap - _EPS and self.ambush_target is not None:
            if self.ambush_from is None:
                self.ambush_from = Vector2(self.pos)
                self.ambush_dist = (self.ambush_target - self.pos).length()
            d = self.ambush_target - self.pos
            dist = d.length()
            if dist > _EPS:
                speed = max(self.ambush_dist, 1.0) / (leap / 1000.0)
                step = min(dist, speed * dt)
                room = fight_room(self.world, self.pos)
                self.pos, _ = push_within(self.world, self.pos, self.radius,
                                          d * (step / dist), room)
        if self.fsm.elapsed(warn + BITE_ACTIVE_MS):
            self.attack = None
            self._expose()

    def update(self, dt):
        if not self.dead and self.exposed_ms > 0:
            self.exposed_ms = max(0.0, self.exposed_ms - dt * 1000.0)
        super().update(dt)

    # ── Teikning ──────────────────────────────────
    def draw(self, surf, cam, alpha):
        if self.hiding:
            return                      # í gilinu: ekkert sést
        super().draw(surf, cam, alpha)

    def draw_emissive(self, surf, cam, alpha):
        if self.hiding:
            return                      # ekki heldur augun
        super().draw_emissive(surf, cam, alpha)


# ── Taflan (nýju verurnar tvær eru í eigin einingum) ──
from .gattathefur import Gattathefur  # noqa: E402
from .tilberamodir import EscortTilberi, Tilberamodir  # noqa: E402

ELITE_CLASSES = {
    "mori": Mori,
    "eyvindur": Eyvindur,
    "tilberamodir": Tilberamodir,
    "vatnanykur": Vatnanykur,
    "myvatnsskotta": MyvatnsSkotta,
    "finngalkn": Finngalkn,
    "leppaludi": Leppaludi,
    "giljagaur": Giljagaur,
    "gattathefur": Gattathefur,
}

__all__ = ["ELITE_CLASSES", "ELITE_SALT", "EliteVariant", "EscortDraugur", "EscortTilberi",
           "Eyvindur", "Finngalkn", "Gattathefur", "Giljagaur", "Leppaludi", "Mori",
           "MyvatnsSkotta", "Tilberamodir", "Vatnanykur", "choose_floor_elite",
           "default_variant", "dismiss_escorts", "escorts_of", "fight_room",
           "floor_variants", "free_spot", "push_within", "spawn_escort", "variant_cfg",
           "variant_hp", "variants", "vanish"]
