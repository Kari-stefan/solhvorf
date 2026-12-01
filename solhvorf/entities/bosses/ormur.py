"""Lagarfljótsormurinn (v3 · V35; PLAN-V3.md, V35): varaboss 2. hæðar.

Reglan er ljósið sjálft: Ormurinn syndir undir ísnum á miðju salarins (14 × 8 tiles af
svelli sem `prepare_hall` leggur á gólfið á undan `floor_surface`) og sést aðeins þar sem
ljós fellur. `lit` er satt þar sem ljós (lampi, eldstæði, Blossi) nær til hans, og alls
staðar á ísnum þegar ÖLL eldstæði salarins loga.

- Í kafi (höfuðið ekki uppi) tekur hann ekkert damage (`take_damage` → False, svo
  CollisionSystem sendir damage_blocked og V10 svarar „Ósæranlegur“); hann er samt ekki
  `invulnerable` (I11). Höfuðið uppi tekur fullt damage.
- Kryppurnar (`OrmHump`) eru í `world.enemies` meðan Kryppurnar standa (frá því þær rísa
  í upphafi virka fasans til loka mynstursins): radíus `hump_radius`, `vulnerable_mult`
  = `hump_mult` (¼) og `damage_proxy` = Ormurinn, svo högg á kryppu fer á hann. Kryppa
  teiknar ekkert sjálf (Ormurinn teiknar þær), sendir ekki enemy_killed, er ekki í bardaga
  WaveDirector (mest 14 á lífi) og hefur `extra = True` (I10).
- Teikning: óupplýstur teiknar hann EKKERT á aðallagið (hvorki skugga né kryppur); í kafi
  ekki heldur augu; höfuðið uppi og óupplýst: aðeins augnapixlar á emissive-laginu.
  Upplýstur í kafi: skugginn undir ísnum; upplýstur með höfuðið uppi: höfuðið. Viðvaranir
  (rauðar) sjást alltaf, upplýstar eða ekki.

Mynstrin (BOSSES["ormur"]["patterns"]):
- `kryppur` Kryppurnar: `count[fasi − 1]` rauðir hringir (r `radius`) í línu frá honum
  að Sunnu, `spacing` px á milli (línunni er hliðrað aftur svo hún rúmist á ísnum, og
  hver miðja klemmd inn á hann). Kryppurnar rísa í virka fasanum; í hvíld
  (`recover_by_phase[fasi − 1]` ms) stendur höfuðið upp úr við enda línunnar.
- `eitur` Eitrið: höfuðið uppi allt mynstrið; viðvörun er geiri (`arc`°, `range` px);
  `count[fasi − 1]` skot í blævængnum, `speed` px/s, drægni `range`; þar sem skot lendir
  verður pollur (r `pool_radius`, `pool_ms` ms) sem tekur `pool_drain` lýsi á sekúndu.
- `spordur` Sporðaköst: geiri (`arc`°, `range` px), `damage`; hitti hann fær Sunna
  `knockback_px` bakslag frá upptökum geirans (Actor.apply_knockback: move_circle,
  stöðvast við vegg og lokað hlið) og á svelli `ice_slide` px/s sem svellið ber áfram.
- `vok` Vök (aðeins 3. fasi, `cooldown_ms` frá því vökin lokast): rauð útlína
  `tiles` (6 × 4) á ísnum, miðja á Sunnu og klemmd inn á ísinn; svo er hún opið vatn í
  `active` ms og ófær, og höfuðið stendur upp úr miðri vökinni. Leikurinn á engan reit
  sem er ófær en gegnsær (`floor.is_wall` = veggur eða `floor.blocked`, og bæði sjónlína
  og ljós lesa það), svo vökin er svæði sem Ormurinn gætir sjálfur: `floor.blocked` og
  `floor.tiles` eru ósnert (sjón og ljós fara yfir vatnið, skot fljúga yfir það), og í
  hverju skrefi er Sunna og hver vera sem skarast við vökina færð stystu leið út á
  brúnina (aldrei í vegg, aldrei úr salnum). Standi miðja Sunnu í vökinni þegar hún
  opnast fær hún `damage`; eftir það meiðir vatnið ekki, það er aðeins ófært.
  `water_attack()` gefur vökina sem form sem skynjun botsins les.

Höfuðið kemur upp: hafi það ekki verið uppi í `head_due_ms` (innkoma og fasaskipti ekki
talin) kemur aðeins `head_patterns` (Kryppurnar eða Eitrið) til greina, svo mest 8000 ms
líði milli þess sem særa má hann að fullu.

Hann fer aldrei út fyrir ísinn: eftir hverja hreyfingu er staðan klemmd inn á hann
(`_clamp_ice`). Allt slembi úr `world.rng` (eins og hinir Bossarnir); ekkert hér breytir
vali Bossins, ambient salarins né `FloorGenerator`.
"""

import math

from pygame.math import Vector2

from ...combat.collision import Attack, circle_hits_wall
from ...config import BOSSES, PALETTE, TILE, TIMING
from ...render import anim
from ...world.floor import T_ICE, T_WALL
from ..actor import Actor
from ..enemies.base import Enemy
from ..entity import Entity
from .base import Boss

anim.STYLES.setdefault("ormur", anim.HOVER)     # hreyfistíll (X17: ekki í efnispakkanum)

BOSS_ID = "ormur"
HEAD_SPRITE = "ormur"
HUMP_SPRITE = "ormur_kryppa"
SHADOW_SPRITE = "ormur_skuggi"
POOL_ZONE = "eitur"
SHOT_COLOR = PALETTE["e"]
ICE_INSET_PX = TILE / 2         # miðjur (höfuð, kryppur) mest hálft tile frá jaðri íssins
# Hvenær höfuðið er uppi (mynstur -> stöður)
HEAD_UP = {"kryppur": ("recover",), "eitur": ("telegraph", "active", "recover"),
           "vok": ("active",)}
NO_HEAD_TIMER_STATES = ("intro", "transition", "death")
_EPS = 1e-6


def cfg():
    return BOSSES[BOSS_ID]


def ice_rect(floor):
    """(tx, ty, w, h) íssins: miðja salarins, `ice_tiles` (14 × 8), eða None án salar."""
    hall = getattr(floor, "boss_room", None) if floor is not None else None
    if hall is None:
        return None
    w, h = cfg()["ice_tiles"]
    w, h = min(int(w), hall.w), min(int(h), hall.h)
    return hall.x + (hall.w - w) // 2, hall.y + (hall.h - h) // 2, w, h


def in_rect(rect, tx, ty):
    x, y, w, h = rect
    return x <= tx < x + w and y <= ty < y + h


def warning_center(attack):
    """Miðja viðvörunar (útlína Vakar: miðja ferhyrningsins; annars upptök formsins)."""
    if attack.shape == "segment":
        return (Vector2(attack.p0) + Vector2(attack.p1)) / 2
    return Vector2(attack.pos)


def hall_braziers(world):
    fn = getattr(world, "hall_braziers", None)
    if callable(fn):
        return list(fn())
    return list(getattr(world, "braziers", ()) or ())


# ══ Kryppan ════════════════════════════════════════
class OrmHump(Entity):
    """Kryppa Ormsins upp úr ísnum: skotmark í `world.enemies` sem sendir damage á
    Orminn (`damage_proxy`). Teiknar ekkert sjálf; ekkert enemy_killed; `extra` (I10)."""
    elite = False
    extra = True
    intangible = False
    dark_halved = False
    has_loot = False
    threat = 0
    variant_id = None
    alerted = True
    stunned = False
    feared = False
    knockback_active = False

    def __init__(self, boss, pos, radius, mult):
        super().__init__(pos, radius=radius, sprite=HUMP_SPRITE)
        self.boss = boss
        self.damage_proxy = boss
        self.world = boss.world
        self.floor = getattr(self.world, "floor", None)
        self.anchor = Vector2(pos)
        self.vulnerable_mult = float(mult)
        self.enemy_id = BOSS_ID
        self.boss_id = BOSS_ID
        self.source_id = BOSS_ID
        self.dead = False
        self.lit = False
        self.slows = []
        self.fear_ms = 0.0
        self.stun_ms = 0.0
        self.death_ms = 0.0
        self.hit_flash_ms = 0.0
        self.attack = None
        self.cfg = {}

    # ── Lesið af öðrum kerfum (sömu nöfn og Enemy) ──
    @property
    def hp(self):
        return self.boss.hp

    @property
    def max_hp(self):
        return self.boss.max_hp

    @property
    def fsm(self):
        return self.boss.fsm

    @property
    def invulnerable(self):
        return self.boss.invulnerable

    def seen(self):
        world = self.world
        if getattr(world, "see_all", False):
            return True
        floor = getattr(world, "floor", None)
        if floor is None:
            return True
        return floor.tile_at(self.pos) in getattr(world, "visible", ())

    def show_sprite(self):
        return self.lit or bool(getattr(self.world, "see_all", False))

    def threat_shapes(self):
        return []

    # ── Damage ──
    def take_damage(self, amount, source=None):
        if not self.alive or self.dead:
            return False
        ok = self.damage_proxy.hump_damage(amount, source)
        if ok:
            self.hit_flash_ms = float(TIMING["hit_flash_ms"])
        return ok

    def die(self, source=None):
        """Kryppa „deyr“ aldrei sjálf: hún sekkur (ekkert enemy_killed, ekkert herfang)."""
        self.alive = False

    # Viðbrögð sem kryppur hunsa (rúnir, Blossi, knockback)
    def on_flare(self):
        pass

    def slow(self, fraction, ms):
        pass

    def fear(self, ms):
        pass

    def stun(self, ms):
        pass

    def apply_knockback(self, vec):
        pass

    def cancel_attack(self):
        pass

    def update(self, dt):
        self.pos = Vector2(self.anchor)         # hreyfist aldrei (aðskilnaður óvina)
        super().update(dt)
        self.hit_flash_ms = max(0.0, self.hit_flash_ms - dt * 1000.0)
        self.lit = self.boss.lit_at(self.pos)

    def draw(self, surf, cam, alpha):
        pass

    def draw_emissive(self, surf, cam, alpha):
        pass


# ══ Ormurinn ═══════════════════════════════════════
class Ormur(Boss):
    boss_id = BOSS_ID

    @classmethod
    def prepare_hall(cls, floor):
        """load_floor (á undan floor_surface): miðja salarins, `ice_tiles`, verður svell
        (T_ICE): ísinn á fljótinu. Veggir haldast. FloorGenerator er ósnertur."""
        rect = ice_rect(floor)
        if rect is None:
            return
        x0, y0, w, h = rect
        for ty in range(y0, y0 + h):
            row = floor.tiles[ty]
            for tx in range(x0, x0 + w):
                if floor.in_bounds(tx, ty) and row[tx] != T_WALL:
                    row[tx] = T_ICE

    def __init__(self, world, pos):
        self.humps = []
        self.hump_line = []
        self.kryppur_attacks = []
        self.warning = None             # Eitrið (geiri) og Vök (útlína): aðeins teiknað
        self.shots = []                 # [skot, síðasta staða, hraði]
        self.spordur_attack = None
        self.spordur_knocked = False
        self.vok_rect = None            # (tx, ty, w, h) meðan Vök stendur
        self.vok_open = False
        self._water = None              # opna vökin sem form (skynjun botsins)
        self.vok_cd_ms = 0.0
        self.vok_hits = 0
        self.head_down_ms = 0.0
        self._intro_placed = False
        super().__init__(world, pos)
        self._clamp_ice()
        self.prev_pos = Vector2(self.pos)

    # ── Ísinn ──
    def ice(self):
        return ice_rect(getattr(self.world, "floor", None))

    def ice_bounds(self):
        """(x0, y0, x1, y1) í px sem miðjur mega vera á, eða None án salar."""
        rect = self.ice()
        if rect is None:
            return None
        x, y, w, h = rect
        m = ICE_INSET_PX
        return x * TILE + m, y * TILE + m, (x + w) * TILE - m, (y + h) * TILE - m

    def clamp_to_ice(self, pos):
        b = self.ice_bounds()
        pos = Vector2(pos)
        if b is None:
            return pos
        return Vector2(min(max(pos.x, b[0]), b[2]), min(max(pos.y, b[1]), b[3]))

    def ice_center(self):
        rect = self.ice()
        if rect is None:
            return Vector2(self.pos)
        x, y, w, h = rect
        return Vector2((x + w / 2) * TILE, (y + h / 2) * TILE)

    def _clamp_ice(self):
        self.pos = self.clamp_to_ice(self.pos)

    # ── Ljósið ──
    def all_lit(self):
        """Öll eldstæði salarins loga (þá er allur ísinn upplýstur fyrir hann)."""
        braziers = hall_braziers(self.world)
        return bool(braziers) and all(getattr(b, "lit", False) for b in braziers)

    def lit_at(self, pos):
        if self.all_lit():
            return True
        lightmap = getattr(self.world, "lightmap", None)
        return lightmap.is_lit(pos) if lightmap is not None else True

    # ── Höfuðið ──
    @property
    def head_up(self):
        if self.dead:
            return True
        state = self.fsm.state
        if state == "intro":
            return self.fsm.time_ms >= float(self.cfg["intro_head_ms"]) - _EPS
        if state == "transition":
            return True
        states = HEAD_UP.get(self.pattern)
        return states is not None and state in states

    @property
    def submerged(self):
        return not self.head_up

    def show_sprite(self):
        return self.head_up and (self.lit or bool(getattr(self.world, "see_all", False)))

    # ── Damage ──
    def take_damage(self, amount, source=None):
        """Í kafi: ekkert (False: damage_blocked). Höfuðið uppi: fullt."""
        if not self.head_up:
            return False
        return super().take_damage(amount, source)

    def hump_damage(self, amount, source=None):
        """Högg á kryppu (upphæðin er þegar × hump_mult í deal_damage)."""
        return Boss.take_damage(self, amount, source)

    # ── Kryppurnar ──
    def _spawn_humps(self):
        self._remove_humps()
        c = self.cfg
        enemies = getattr(self.world, "enemies", None)
        for p in self.hump_line:
            hump = OrmHump(self, p, float(c["hump_radius"]), float(c["hump_mult"]))
            hump.lit = self.lit_at(hump.pos)
            self.humps.append(hump)
            if isinstance(enemies, list):
                enemies.append(hump)

    def _remove_humps(self, keep=0):
        for hump in self.humps[keep:]:
            hump.alive = False
        self.humps = self.humps[:keep]

    def live_humps(self):
        return [h for h in self.humps if h.alive]

    def _hump_line(self, n, spacing):
        """n miðjur í línu frá honum að Sunnu, `spacing` px á milli; hliðrað aftur ef línan
        kemst ekki fyrir á ísnum í þá átt, og hver miðja klemmd inn á ísinn."""
        d = self._dir_to_player()
        start = Vector2(self.pos)
        span = spacing * n
        room = self._ray_on_ice(start, d)
        if span > room:
            back = self._ray_on_ice(start, -d)
            start = start + d * max(room - span, -back)
        return [self.clamp_to_ice(start + d * (spacing * (i + 1))) for i in range(n)]

    def _ray_on_ice(self, start, d):
        """Hve langt (px) má fara frá start í stefnu d innan ice_bounds."""
        b = self.ice_bounds()
        if b is None:
            return 1e9
        best = 1e9
        for v, lo, hi in ((d.x, b[0] - start.x, b[2] - start.x),
                          (d.y, b[1] - start.y, b[3] - start.y)):
            if v > _EPS:
                best = min(best, hi / v)
            elif v < -_EPS:
                best = min(best, lo / v)
        return max(0.0, best)

    def _dir_to_player(self):
        p = self.player
        d = Vector2(p.pos) - self.pos if p is not None else Vector2(0, 0)
        if d.length_squared() <= 1e-9:
            d = Vector2(self.facing, 0)
        return d.normalize()

    def _deg_to_player(self):
        d = self._dir_to_player()
        return math.degrees(math.atan2(d.y, d.x))

    def tele_kryppur(self):
        c = self.pattern_cfg("kryppur")
        self.recover_ms = float(c["recover_by_phase"][self.phase - 1])
        n = int(c["count"][self.phase - 1])
        self.hump_line = self._hump_line(n, float(c["spacing"]))
        self.kryppur_attacks = [
            self.add_attack(Attack("circle", damage=c["damage"], telegraph_ms=c["tele"],
                                   active_ms=c["active"], source=self, center=Vector2(p),
                                   radius=c["radius"]))
            for p in self.hump_line]

    def enter_active_kryppur(self):
        self._spawn_humps()                     # kryppurnar rísa

    def enter_recover_kryppur(self):
        """Höfuðið upp við enda línunnar (í stað síðustu kryppunnar)."""
        if self.hump_line:
            self.pos = Vector2(self.hump_line[-1])
            self.prev_pos = Vector2(self.pos)
            self._remove_humps(keep=max(0, len(self.humps) - 1))

    def exit_recover_kryppur(self):
        self._remove_humps()
        self.hump_line = []
        self.kryppur_attacks = []

    # ── Eitrið ──
    def tele_eitur(self):
        c = self.pattern_cfg("eitur")
        self.eitur_deg = self._deg_to_player()
        self.warning = Attack("sector", damage=0, telegraph_ms=c["tele"], active_ms=0,
                              source=self, origin=Vector2(self.pos),
                              direction_deg=self.eitur_deg, arc_deg=c["arc"],
                              range_px=c["range"])

    def telegraph_eitur(self, dt):
        if self.warning is not None and self.warning.phase == "telegraph":
            self.warning.update(dt)

    def eitur_directions(self):
        c = self.pattern_cfg("eitur")
        n = int(c["count"][self.phase - 1])
        base = getattr(self, "eitur_deg", self._deg_to_player())
        if n <= 1:
            return [base]
        arc = float(c["arc"])
        return [base - arc / 2 + arc * i / (n - 1) for i in range(n)]

    def enter_active_eitur(self):
        c = self.pattern_cfg("eitur")
        self.warning = None
        spawn = getattr(self.world, "spawn_projectile", None)
        if spawn is None:
            return
        for deg in self.eitur_directions():
            a = math.radians(deg)
            vel = Vector2(math.cos(a), math.sin(a)) * float(c["speed"])
            proj = spawn(pos=Vector2(self.pos), velocity=vel, damage=c["damage"],
                         owner="enemy", radius=c["shot_radius"], max_range=c["range"],
                         source=self, color=SHOT_COLOR)
            if proj is not None:
                self.shots.append([proj, Vector2(proj.pos), Vector2(vel)])

    def _track_shots(self):
        """Skot sem lent hafa (vegg, Sunna, drægni) skilja eftir eiturpoll."""
        if not self.shots:
            return
        keep = []
        for entry in self.shots:
            proj, last, vel = entry
            mine = proj.source is self and proj.owner == "enemy" and proj.velocity == vel
            if proj.alive and mine:
                entry[1] = Vector2(proj.pos)
                keep.append(entry)
                continue
            self._pool(Vector2(proj.pos) if mine else last)
        self.shots = keep

    def _pool(self, pos):
        c = self.pattern_cfg("eitur")
        add_zone = getattr(self.world, "add_zone", None)
        if add_zone is not None:
            add_zone(kind=POOL_ZONE, pos=Vector2(pos), radius=c["pool_radius"],
                     ms=c["pool_ms"], drain=c["pool_drain"], source=self)

    # ── Sporðaköst ──
    def tele_spordur(self):
        c = self.pattern_cfg("spordur")
        self.spordur_knocked = False
        self.spordur_attack = self.add_attack(Attack(
            "sector", damage=c["damage"], telegraph_ms=c["tele"], active_ms=c["active"],
            source=self, origin=Vector2(self.pos), direction_deg=self._deg_to_player(),
            arc_deg=c["arc"], range_px=c["range"]))

    def _spordur_knock(self):
        a = self.spordur_attack
        if a is None or self.spordur_knocked or not a.resolved or a.dodged:
            return
        self.spordur_knocked = True
        p = self.player
        if p is None or getattr(p, "dead", False):
            return
        c = self.pattern_cfg("spordur")
        d = Vector2(p.pos) - Vector2(a.origin)
        if d.length_squared() <= 1e-9:
            r = math.radians(a.direction_deg)
            d = Vector2(math.cos(r), math.sin(r))
        d = d.normalize()
        p.apply_knockback(d * float(c["knockback_px"]))
        on_ice = getattr(p, "on_ice", None)
        if callable(on_ice) and on_ice() and hasattr(p, "ice_vel"):
            p.ice_vel = Vector2(p.ice_vel) + d * float(c["ice_slide"])

    def active_spordur(self, dt):
        self._spordur_knock()

    def recover_spordur(self, dt):
        self._spordur_knock()

    def exit_recover_spordur(self):
        self._spordur_knock()
        self.spordur_attack = None

    # ── Vök ──
    def can_use(self, pattern):
        c = self.cfg
        if pattern == "vok" and (self.phase < 3 or self.vok_cd_ms > 0):
            return False
        if self.head_down_ms >= float(c["head_due_ms"]) - _EPS \
                and pattern not in c["head_patterns"]:
            return False
        return True

    def vok_rect_for(self, pos):
        """(tx, ty, w, h) vakar með miðju á `pos`, klemmd inn á ísinn."""
        w, h = self.pattern_cfg("vok")["tiles"]
        rect = self.ice()
        if rect is None:
            tx, ty = int(pos[0] // TILE), int(pos[1] // TILE)
            return tx - w // 2, ty - h // 2, w, h
        ix, iy, iw, ih = rect
        w, h = min(int(w), iw), min(int(h), ih)
        tx = int(pos[0] // TILE) - w // 2
        ty = int(pos[1] // TILE) - h // 2
        tx = min(max(tx, ix), ix + iw - w)
        ty = min(max(ty, iy), iy + ih - h)
        return tx, ty, w, h

    def vok_tiles(self, rect=None):
        x, y, w, h = rect or self.vok_rect
        return [(tx, ty) for ty in range(y, y + h) for tx in range(x, x + w)]

    def tele_vok(self):
        c = self.pattern_cfg("vok")
        p = self.player
        self.vok_rect = self.vok_rect_for(p.pos if p is not None else self.pos)
        x, y, w, h = self.vok_rect
        cy = (y + h / 2) * TILE
        self.warning = Attack("segment", damage=0, telegraph_ms=c["tele"], active_ms=0,
                              source=self, p0=Vector2(x * TILE, cy),
                              p1=Vector2((x + w) * TILE, cy), width=h * TILE)

    def telegraph_vok(self, dt):
        if self.warning is not None and self.warning.phase == "telegraph":
            self.warning.update(dt)

    def vok_px(self):
        """(x0, y0, x1, y1) vakarinnar í px meðan hún er til, annars None."""
        if self.vok_rect is None:
            return None
        x, y, w, h = self.vok_rect
        return x * TILE, y * TILE, (x + w) * TILE, (y + h) * TILE

    def in_vok(self, pos, radius=0.0):
        """Skarast hringurinn (pos, radius) við opna vökina? (radius 0: miðjan í henni)"""
        b = self.vok_px() if self.vok_open else None
        if b is None:
            return False
        x, y = float(pos[0]), float(pos[1])
        cx = min(max(x, b[0]), b[2])
        cy = min(max(y, b[1]), b[3])
        if radius <= 0:
            return b[0] <= x < b[2] and b[1] <= y < b[3]
        return (x - cx) ** 2 + (y - cy) ** 2 < radius * radius - _EPS

    def water_attack(self):
        """Opna vökin sem form (Attack "segment", damage 0) sem aðeins er LESIÐ (skynjun
        botsins: ófært svæði); ekki í collision.attacks né threat_shapes. None ef lokuð."""
        if not self.vok_open or self.vok_rect is None:
            return None
        a = self._water
        if a is None or a.rect != self.vok_rect:
            x, y, w, h = self.vok_rect
            cy = (y + h / 2) * TILE
            a = Attack("segment", damage=0, telegraph_ms=0, active_ms=1e9, source=self,
                       p0=Vector2(x * TILE, cy), p1=Vector2((x + w) * TILE, cy),
                       width=h * TILE)
            a.phase = "active"
            a.rect = self.vok_rect
            self._water = a
        return a

    def enter_active_vok(self):
        """Vökin opnast: opið vatn (svæði sem Ormurinn gætir; floor.blocked og floor.tiles
        eru ósnert, svo sjón og ljós fara yfir vatnið). Höfuðið í miðri vökinni."""
        c = self.pattern_cfg("vok")
        self.warning = None
        if self.vok_rect is None:
            return
        self.vok_open = True
        x0, y0, x1, y1 = self.vok_px()
        self.pos = Vector2((x0 + x1) / 2, (y0 + y1) / 2)
        self.prev_pos = Vector2(self.pos)
        p = self.player
        if p is not None and not getattr(p, "dead", False) and self.in_vok(p.pos):
            self.vok_hits += 1
            if p.invulnerable:
                self._emit("iframe_dodge", source_id=self.source_id)
            else:
                p.take_damage(int(c["damage"]), self)
        self._keep_out()

    def _keep_out(self):
        """Opna vatnið er ófært: Sunna og verur (ekki Ormurinn né kryppur hans) sem skarast
        við það eru færðar stystu leið út á brúnina (aldrei í vegg, aldrei úr salnum)."""
        if not self.vok_open:
            return
        floor = getattr(self.world, "floor", None)
        if floor is None:
            return
        movers = []
        p = self.player
        if p is not None and not getattr(p, "dead", False):
            movers.append(p)
        for e in getattr(self.world, "enemies", ()) or ():
            if e is self or isinstance(e, OrmHump) or not e.alive or getattr(e, "dead", False):
                continue
            movers.append(e)
        for ent in movers:
            if self.in_vok(ent.pos, ent.radius):
                self._push_out(ent, floor)

    def _push_out(self, ent, floor):
        x0, y0, x1, y1 = self.vok_px()
        r = float(ent.radius) + 0.01
        pos = Vector2(ent.pos)
        exits = sorted(((pos.x - (x0 - r), 0, Vector2(x0 - r, pos.y)),
                        ((x1 + r) - pos.x, 1, Vector2(x1 + r, pos.y)),
                        (pos.y - (y0 - r), 2, Vector2(pos.x, y0 - r)),
                        ((y1 + r) - pos.y, 3, Vector2(pos.x, y1 + r))),
                       key=lambda c: (abs(c[0]), c[1]))
        hall = getattr(floor, "boss_room", None)
        spot = None
        for _d, _i, t in exits:
            if hall is not None and not hall.contains_tile(*floor.tile_at(t)):
                continue
            if circle_hits_wall(floor.is_wall, t.x, t.y, float(ent.radius)):
                continue
            spot = t
            break
        if spot is None:
            spot = self._outside_spot(ent, floor)
        if spot is None:
            return
        ent.pos = Vector2(spot)
        if hasattr(ent, "ice_vel"):
            ent.ice_vel = Vector2(0, 0)

    def _outside_spot(self, ent, floor):
        """Miðja næsta ís-tile utan vakarinnar þar sem hringurinn snertir engan vegg."""
        rect = self.ice()
        if rect is None:
            return None
        x, y, w, h = rect
        best = None
        for ty in range(y, y + h):
            for tx in range(x, x + w):
                if in_rect(self.vok_rect, tx, ty) or floor.is_wall(tx, ty):
                    continue
                c = Vector2((tx + 0.5) * TILE, (ty + 0.5) * TILE)
                if circle_hits_wall(floor.is_wall, c.x, c.y, ent.radius)                         or self.in_vok(c, ent.radius):
                    continue
                key = ((c - ent.pos).length_squared(), ty, tx)
                if best is None or key < best[0]:
                    best = (key, c)
        return best[1] if best is not None else None

    def _close_vok(self):
        if self.vok_open:
            self.vok_open = False
            self.vok_cd_ms = float(self.pattern_cfg("vok")["cooldown_ms"])
        self._water = None

    def enter_recover_vok(self):
        self._close_vok()
        self.vok_rect = None

    # ── Innkoman ──
    def state_intro(self, dt):
        if not self._intro_placed:
            self._intro_placed = True
            self.pos = self.ice_center()
            self.prev_pos = Vector2(self.pos)
        super().state_intro(dt)

    def skip_intro(self):
        if not self._intro_placed:
            self._intro_placed = True
            self.pos = self.ice_center()
            self.prev_pos = Vector2(self.pos)
        super().skip_intro()

    def intro_ms(self):
        if self.dead or self.fsm.state != "intro":
            return None
        return self.fsm.time_ms

    # ── Lotan ──
    def _swim(self, dt):
        """Syndir undir ísnum að Sunnu (staður hennar klemmdur inn á ísinn)."""
        p = self.player
        goal = self.clamp_to_ice(p.pos)
        d = goal - self.pos
        dist = d.length()
        near = float(self.cfg["swim_near_px"])
        if dist <= near or dist <= _EPS:
            return
        step = min(self.speed * self.slow_mult * dt, dist - near)
        self.pos = self.pos + d / dist * step

    def state_idle(self, dt):
        if self._needs_transition():
            self.start_transition()
            return
        if self.player_alive():
            self._swim(dt)
        if self.fsm.elapsed(self.idle_ms):
            self.pattern = self.choose_pattern()
            self.fsm.set_state("telegraph")

    def cancel_attacks(self, all_phases=False):
        super().cancel_attacks(all_phases)
        self.warning = None
        self.kryppur_attacks = []
        self._remove_humps()
        self.hump_line = []
        self.spordur_attack = None
        self._close_vok()
        self.vok_rect = None

    def enter_idle(self):
        super().enter_idle()
        self.warning = None

    def threat_shapes(self):
        if self.dead:
            return []
        return super().threat_shapes()

    def update(self, dt):
        Actor.update(self, dt)
        self.lit = self.lit_at(self.pos)
        if self.dead:
            self._track_shots()
            self.death_ms += dt * 1000.0
            if self.death_ms >= self.cfg["death_ms"] - _EPS:
                self.alive = False
            return
        ms = dt * 1000.0
        self.vok_cd_ms = max(0.0, self.vok_cd_ms - ms)
        self._clamp_ice()
        self.fsm.update(dt)
        self._prune_attacks()
        self._track_shots()
        self._keep_out()
        if not self.dead:
            self._clamp_ice()
            self.lit = self.lit_at(self.pos)
        self._update_facing()
        if self.head_up:
            self.head_down_ms = 0.0
        elif self.fsm.state not in NO_HEAD_TIMER_STATES:
            self.head_down_ms += ms

    # ── Teikning ──
    def _see_all(self):
        return bool(getattr(self.world, "see_all", False))

    def _visible(self, pos):
        if self._see_all():
            return True
        floor = getattr(self.world, "floor", None)
        if floor is None:
            return True
        return floor.tile_at(pos) in getattr(self.world, "visible", ())

    def draw(self, surf, cam, alpha):
        if Entity.assets is None:
            return
        see_all = self._see_all()
        for hump in self.humps:
            if hump.alive and (hump.lit or see_all) and hump.seen():
                img = Entity.assets.sprite(HUMP_SPRITE, flip=self.facing == -1,
                                           white=hump.hit_flash_ms > 0)
                sx, sy = hump.screen_pos(cam, alpha)
                surf.blit(img, (sx - img.get_width() // 2, sy - img.get_height() // 2))
        if not self.seen() or not (self.lit or see_all):
            return
        if self.head_up:
            Enemy.draw(self, surf, cam, alpha)
            return
        img = Entity.assets.sprite(SHADOW_SPRITE, flip=self.facing == -1, outline=False)
        sx, sy = self.screen_pos(cam, alpha)
        surf.blit(img, (sx - img.get_width() // 2, sy - img.get_height() // 2))

    def draw_emissive(self, surf, cam, alpha):
        if Entity.assets is None:
            return
        if self.head_up and self.seen():
            Enemy.draw_emissive(self, surf, cam, alpha)     # aðeins augun (og fade)
        if self.dead:
            return
        w = self.warning
        if w is not None and w.phase == "telegraph" and self._visible(warning_center(w)):
            w.draw_emissive(surf, cam, alpha)


__all__ = ["BOSS_ID", "OrmHump", "Ormur", "ice_rect", "in_rect"]
