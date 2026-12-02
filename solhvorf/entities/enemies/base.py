"""Enemy: grunnklasi óvina (kafli 11 og 20).

Hver tegund er undirklasi sem notar sömu StateMachine (mynd 9) og yfirskrifar
þær stöður sem hún þarf. Óvinur talar aðeins við einn hlut, `world` (RunState
í leiknum), sem hefur floor, player, flow, lightmap, visible, bus, rng,
collision, spawn_projectile(**kwargs) og spawn_pickup(kind, pos, amount).

Sameiginlegar stöður: idle, chase, windup, attack, recover, stunned og fear.
Utan ljóss eru óvinir 25% hraðari og aðeins augun eru teiknuð (emissive).
Rúnir (M5): `slow(fraction, ms)` hægir á allri hreyfingu (sterkasta hægingin
gildir, rúnin Íss) og `fear(ms)` lætur óvininn flýja frá Sunnu (Ægishjálmur).
"""

import pygame
from pygame.math import Vector2

from ...combat.collision import circle_hits_wall as _circle_hits_wall
from ...combat.collision import has_los as _has_los, telegraph_blink_on
from ...config import BIOME_HP_STEP, ELITE, ENEMIES, FLARE, LAMP, PALETTE, TILE, TIMING, WORLD
from ...core.fsm import StateMachine
from ...render import anim
from ...sprites import EXTRA_SPRITES, SPRITES
from ..actor import Actor
from ..entity import Entity

HEART_HP = 2                # hjarta sem Elite sleppir: 2 líf (kafli 8: „hvert hjarta er 2 líf“)
OUTLINE_BLINK_OFFSETS = ((1, 0), (-1, 0), (0, 1), (0, -1))   # hvít útlína í Windup
_MOVE_EPS = 1e-9
UNSTICK_MAX_PX = 3.0            # v3-b6: mest svona langt út úr vegg (skörun er ≤ 1 px)
UNSTICK_STEP_PX = 0.25
_UNSTICK_DIRS = tuple(Vector2(dx, dy).normalize() for dx, dy in
                      ((0, 1), (0, -1), (1, 0), (-1, 0), (1, 1), (-1, 1), (1, -1), (-1, -1)))


def _unstick(is_wall, pos, radius):
    """Næsti staður (styst fyrst, svo í röð _UNSTICK_DIRS) þar sem hringurinn snertir
    engan vegg, eða None."""
    n = int(round(UNSTICK_MAX_PX / UNSTICK_STEP_PX))
    for k in range(1, n + 1):
        r = k * UNSTICK_STEP_PX
        for d in _UNSTICK_DIRS:
            q = pos + d * r
            if not _circle_hits_wall(is_wall, q.x, q.y, radius):
                return Vector2(q)
    return None
_TIMER_EPS_MS = 1e-6         # 12 × (1000 / 60) má ná 200 þótt summan verði 199.999…
_NEIGHBOURS = ((0, -1), (1, 0), (0, 1), (-1, 0))


# ── Hreyfimyndir (áfangi 2, P02): FSM-stöður eftir hlutverki í útliti ──
WINDUP_STATES = frozenset({"windup", "telegraph"})
ATTACK_STATES = frozenset({"attack", "charge", "slam", "hook", "cast", "active"})
RECOIL_STATES = frozenset({"pull"})
STUN_STATES = frozenset({"stunned", "dazed"})
FLEE_STATES = frozenset({"fear", "flee"})
DEFAULT_WINDUP_MS = 600.0   # aðdragandi tegundar án windup_ms (aðeins útlit)
DIR_ATTRS = ("aim_dir", "charge_dir", "pounce_dir")
# ── V37 ── úr idle í þessar stöður er veran ekki „vör við Sunnu“ (blossi, rúnir)
ALERT_IGNORED_STATES = frozenset({"idle", "stunned", "fear"})

_body_cache = {}

# ── V42 · teiknaðir rammar vera (gridin í content/packs/v42_verur.py; X17: settin eru
# fyllt hér), aðeins útlit. Grid sem vantar: grunngridið (self.sprite) er teiknað. ──
FRAME_ENEMIES = (
    "utilegumadur", "draugur", "tilberi", "utburdur", "haugbui", "skuggabaldur", "sending",
    "nykur", "skoffin", "skotta", "thorgeirsboli", "stufur", "hurdaskellir", "ketkrokur",
    "gluggagaegir", "kertasnikir", "leppaludi", "afturganga", "hverafugl", "svipur",
    "skeljaskrimsli", "bjugnakraekir", "skyrgamur", "tilberamodir", "gattathefur")
FRAME_RECOVER_MS = 140          # árásarramminn helst fyrstu 140 ms hvíldar
FRAME_HOVER_MS = 220            # svífandi verur: göngurammi eftir tíma (220 ms hvor)


CONTACT_TELE_PX = 16            # snertiverur: aðdragandarammi innan þessa bils frá Sunnu


def _tilberi_frame(e):
    """Tilberi hefur engan windup: hniprar sig (tele) rétt áður en hann nær Sunnu og
    teygir sig (atk) fyrstu FRAME_RECOVER_MS eftir stuldinn (upphaf flóttans)."""
    state = e.fsm.state
    if state == "flee" and e.fsm.time_ms < FRAME_RECOVER_MS:
        return ("atk", 0)
    if state == "chase" and _near_player(e):
        return ("tele", 0)
    return None


def _skuggabaldur_frame(e):
    """Skuggabaldur meiðir við snertingu (án windup): kryppa (tele) þegar hann er alveg
    kominn að Sunnu og stökk (atk) fyrstu FRAME_RECOVER_MS eftir högg; á flótta undan
    blossa: grunngrid/ganga."""
    if getattr(e, "flee_ms", 0) > 0:
        return None
    cooldown = float(e.cfg.get("hit_cooldown_ms", 0) or 0)
    if cooldown > 0 and getattr(e, "hit_cooldown_ms", 0) > cooldown - FRAME_RECOVER_MS:
        return ("atk", 0)
    if _near_player(e):
        return ("tele", 0)
    return None


def _near_player(e):
    p = e.player
    if p is None or getattr(p, "dead", False):
        return False
    return e.dist_to(p) <= e.radius + p.radius + CONTACT_TELE_PX


KERTI_BLOW_MS = 300             # Kertasníkir: síðustu 300 ms við eldstæðið blæs hann (atk)


def _kertasnikir_frame(e):
    """Kertasníkir hefur enga windup-stöðu: við eldstæði teygir hann sig að loganum (tele)
    og blæs (atk) síðustu KERTI_BLOW_MS áður en logann slokknar; annars eins og Tilberi."""
    snuff = float(getattr(e, "snuff_elapsed_ms", 0.0) or 0.0)
    if e.fsm.state == "chase" and snuff > 0:
        total = float(e.cfg.get("snuff_ms", 0) or 0)
        return ("atk", 0) if snuff >= total - KERTI_BLOW_MS else ("tele", 0)
    return _tilberi_frame(e)


# Verur sem ráðast á án windup-stöðu: eigin regla um tele/atk (aðeins útlit). Reglan
# skilar (lykill, i) eða None (þá gildir almenna rammavalið).
CONTACT_FRAME_RULES = {"tilberi": _tilberi_frame, "skuggabaldur": _skuggabaldur_frame,
                       "kertasnikir": _kertasnikir_frame}
# Aðrar stöður sem teljast aðdragandi eða árás í útliti einnar veru.
STATE_FRAMES = {("gattathefur", "sniff"): "tele"}       # dregur að sér loftið
# Kyrrstæðar verur: _w1 í BLINK_MS af hverjum BLINK_PERIOD_MS (augnlok, andardráttur).
BLINK_KINDS = frozenset({"skoffin", "tilberamodir"})
BLINK_MS = 200
BLINK_PERIOD_MS = 1600
# Bjúgnakrækir hangir á króknum og sveiflast (_w1 eftir tíma, eins og svífandi verur).
SWAY_STATES = {"bjugnakraekir": frozenset({"hang"})}


def frameset(name):
    """Rammasett veru: ganga (grunngrid, _w1), aðdragandi (_tele) og árás (_atk)."""
    return {"walk": (name, f"{name}_w1"), "tele": (f"{name}_tele",),
            "atk": (f"{name}_atk",)}


def install_framesets(names=FRAME_ENEMIES):
    for n in names:
        anim.FRAMESETS.setdefault(n, frameset(n))


install_framesets()


def grid_exists(name):
    return name in SPRITES or name in EXTRA_SPRITES


# ── V42 · ljós brún: útlínupixlar efst og á hlið lampans í PALETTE["g"] ──
RIM_COLOR = tuple(pygame.Color(PALETTE["g"]))[:3]
RIM_CACHE_MAX = 256
_rim_cache = {}


def rim_image(assets, name, flip, side):
    """Sprite `name` (með útlínu) þar sem útlínupixlar ofan á líkamanum og, ef side ≠ 0,
    á hliðinni sem snýr að lampanum (side = 1: hægri, −1: vinstri, í skjáhnitum) eru
    RIM_COLOR. Augnapixlar og líkaminn óbreyttir. Í cache eftir (name, flip, side), mest
    RIM_CACHE_MAX færslur."""
    key = (name, bool(flip), int(side))
    img = _rim_cache.get(key)
    if img is not None:
        return img
    if len(_rim_cache) >= RIM_CACHE_MAX:
        _rim_cache.clear()
    src = assets.sprite(name, flip=flip)
    body = assets.sprite(name, flip=flip, outline=False)
    w, h = body.get_size()
    solid = [[body.get_at((x, y)).a > 0 for x in range(w)] for y in range(h)]

    def at(x, y):
        return 0 <= x < w and 0 <= y < h and solid[y][x]

    img = src.copy()
    for oy in range(h + 2):
        for ox in range(w + 2):
            x, y = ox - 1, oy - 1
            if at(x, y) or not src.get_at((ox, oy)).a:
                continue
            if at(x, y + 1) or (side > 0 and at(x - 1, y)) or (side < 0 and at(x + 1, y)):
                img.set_at((ox, oy), RIM_COLOR)
    _rim_cache[key] = img
    return img


def body_only(assets, name, flip=False, white=False, elite=False):
    """Sprite án útlínu (útlínupixlar gegnsæir); í cache. Notað í hvítu Windup-útlínunni."""
    key = (name, bool(flip), bool(white), bool(elite))
    img = _body_cache.get(key)
    if img is not None:
        return img
    img = assets.sprite(name, flip=flip, white=white, elite=elite).copy()
    sil = assets.sprite(name, flip=flip, white=True, elite=elite)
    w, h = img.get_size()
    for y in range(h):
        for x in range(w):
            c = sil.get_at((x, y))
            if c.a == 0 or (c.r, c.g, c.b) != (255, 255, 255):
                img.set_at((x, y), (0, 0, 0, 0))
    _body_cache[key] = img
    return img


def enemy_hp(cfg, biome_index=None, elite=False):
    """round(hp × BIOME_HP_STEP ** max(0, biome − eigið biome)); Elite × ELITE["hp_mult"]."""
    base = cfg.get("hp")
    if base is None:
        return 1
    own = cfg.get("biome")
    hp = float(base)
    if own is not None and biome_index is not None:
        hp *= BIOME_HP_STEP ** max(0, int(biome_index) - int(own))
    hp = round(hp)
    if elite:
        hp = round(hp * ELITE["hp_mult"])
    return max(1, int(hp))


def target_pos(target):
    """Vector2 úr Vector2/tuple eða hlut með `pos`."""
    pos = getattr(target, "pos", None)
    return Vector2(pos) if pos is not None else Vector2(target)


class Enemy(Actor):
    enemy_id = None
    chase_state = "chase"           # staðan sem idle, recover og stunned fara í
    initial_state = "idle"          # fyrsta staða FSM (Boss: "intro")
    # ── X22 (samsetning bylgju 6) ── True aðeins meðan veran er „ekki til“ fyrir árásum
    # Sunnu (í kafi, horfin, uppi í rjáfri, í gili): CollisionSystem og rúnir sleppa henni
    # alveg (ekkert högg, skotið fer í gegn, ekkert damage_blocked og ekkert hljóð).
    intangible = False

    def load_cfg(self):
        """Gögn tegundarinnar úr config; undirklasi (Boss) getur gefið sitt eigið."""
        return ENEMIES[self.enemy_id]

    def __init__(self, world, pos, biome_index=None, elite=False):
        cfg = self.load_cfg()
        self.world = world
        self.cfg = cfg
        self.elite = bool(elite)
        radius = float(cfg["radius"])
        if self.elite:
            radius *= ELITE["size_mult"]
        super().__init__(pos, radius=radius, sprite=self.enemy_id,
                         max_hp=enemy_hp(cfg, biome_index, self.elite),
                         floor=getattr(world, "floor", None), bus=getattr(world, "bus", None))
        self.source_id = self.enemy_id
        self.threat = int(cfg.get("threat", 0) or 0)
        self.lit = True
        self.has_loot = False
        self.vulnerable_mult = 1.0
        self.death_ms = 0.0
        self.attack = None              # Attack sem óvinurinn bjó til (telegraph)
        self.slows = []                 # [[fraction, ms eftir]] (rúnin Íss)
        self.fear_ms = 0.0              # ótti eftir (rúnin Ægishjálmur)
        self.fsm = StateMachine(owner=self, initial=self.initial_state)
        # ── V37 ── enemy_alerted einu sinni per veru (rödd hennar, audio/voices.py)
        self.alerted = False
        self._alert_prev = self.fsm.state

    # ── Eiginleikar ───────────────────────────────
    @property
    def dark_mult(self):
        if self.lit:
            return 1.0
        stat = getattr(self.world, "stat", None)          # ── V26 ── Skammdegi 11
        if stat is None:
            return LAMP["dark_speed_mult"]
        return stat("dark_speed_mult", LAMP["dark_speed_mult"])

    @property
    def speed(self):
        return self.cfg["speed"] * self.dark_mult

    @property
    def dark_halved(self):
        return False

    @property
    def slow_mult(self):
        """1 − sterkasta virka hægingin."""
        if not self.slows:
            return 1.0
        return max(0.0, 1.0 - max(f for f, _ in self.slows))

    @property
    def feared(self):
        return self.fear_ms > 0

    @property
    def player(self):
        return getattr(self.world, "player", None)

    def player_alive(self):
        p = self.player
        return p is not None and not getattr(p, "dead", False)

    def dist_to(self, target):
        return (target_pos(target) - self.pos).length()

    # ── Sjónlína og hreyfing ──────────────────────
    def _is_wall(self, tx, ty):
        floor = self.world.floor
        return floor is not None and floor.is_wall(tx, ty)

    def has_los(self, target):
        return _has_los(self._is_wall, self.pos, target_pos(target))

    def sees_player(self):
        if not self.player_alive():
            return False
        p = self.player
        return (self.dist_to(p) <= WORLD["fov_tiles"] * TILE) and self.has_los(p)

    def _move_by(self, delta):
        """── v3-b6 ── Vera sem skarast við vegg þar sem hún stendur (breiðari en tile,
        radíus 9, fædd á miðju tile við vegg) gat ekki hreyft sig: move_circle hreyfir ekki
        hring sem byrjar inni í vegg nema skrefið losi hann alveg, og skref hægra vera
        (< 1 px á ramma) er styttra en skörunin. Þá er hún fyrst færð út á næsta lausa stað
        (mest UNSTICK_MAX_PX, föst röð átta, engin slembitala); annars er ekkert breytt."""
        floor = self.floor
        if floor is not None and _circle_hits_wall(floor.is_wall, self.pos.x, self.pos.y,
                                                   self.radius):
            free = _unstick(floor.is_wall, self.pos, self.radius)
            if free is not None:
                self.pos = free
        super()._move_by(delta)

    def move_toward(self, goal, dt, speed):
        """Færir í átt að goal um mest speed × slow_mult × dt (fer ekki fram hjá)."""
        d = Vector2(goal) - self.pos
        dist = d.length()
        if dist <= _MOVE_EPS:
            return
        step = speed * self.slow_mult * dt
        self._move_by(d * min(1.0, step / dist))

    def move_dir(self, direction, dt, speed):
        d = Vector2(direction)
        if d.length_squared() <= _MOVE_EPS:
            return
        self._move_by(d.normalize() * (speed * self.slow_mult * dt))

    def steer_to(self, target, dt, speed=None):
        """Bein lína ef sjónlína er til; annars miðja næsta tile úr FlowField."""
        speed = self.speed if speed is None else speed
        tpos = target_pos(target)
        goal = tpos
        if not self.has_los(tpos):
            floor = self.world.floor
            flow = getattr(self.world, "flow", None)
            if floor is not None and flow is not None:
                tx, ty = floor.tile_at(self.pos)
                nx, ny = flow.next_step(tx, ty)
                if (nx, ny) != (tx, ty):
                    goal = Vector2((nx + 0.5) * TILE, (ny + 0.5) * TILE)
        self.move_toward(goal, dt, speed)

    def away_from_player(self):
        p = self.player
        if p is None:
            return Vector2(0, 0)
        d = self.pos - p.pos
        if d.length_squared() <= _MOVE_EPS:
            return Vector2(-self.facing, 0)
        return d

    # ── Árásir ────────────────────────────────────
    def add_attack(self, attack):
        self.attack = attack
        collision = getattr(self.world, "collision", None)
        if collision is not None:
            collision.add_attack(attack)
        return attack

    def cancel_attack(self):
        """Árás í aðdraganda (telegraph) fellur niður."""
        a = self.attack
        self.attack = None
        if a is None or a.phase != "telegraph":
            return
        collision = getattr(self.world, "collision", None)
        if collision is not None and a in collision.attacks:
            collision.attacks.remove(a)

    # ── v3 · V06: viðvaranir utan CollisionSystem ──
    def threat_shapes(self):
        """Viðvaranir verunnar sem eru EKKI í `world.collision.attacks` (list af Attack).

        Sjálfgefið: `[self.warning]` ef veran á `warning` (Attack sem aðeins er teiknað,
        t.d. línuviðvörun áhlaups Nátttröllsins, Nykurs og Þorgeirsbola, hringir Grýlu og
        Hurðaskellis, Kuldaský Skottu) og hún er ekki í collision.attacks; annars []. Dauð
        vera teiknar enga viðvörun og skilar []. Breytir engu (invariant I08 og skynjun
        V17 lesa þetta)."""
        warning = getattr(self, "warning", None)
        if warning is None or self.dead:
            return []
        collision = getattr(self.world, "collision", None)
        attacks = getattr(collision, "attacks", None)
        if attacks and any(a is warning for a in attacks):
            return []
        return [warning]

    # ── Viðbrögð ──────────────────────────────────
    def on_flare(self):
        if self.dead:
            return
        self.stun(FLARE["stun_ms"])

    def slow(self, fraction, ms):
        """Hægir á hreyfingu um fraction í ms; sterkasta virka hægingin gildir."""
        if self.dead or ms <= 0 or fraction <= 0:
            return
        self.slows.append([float(fraction), float(ms)])

    def fear(self, ms):
        """Flýr frá Sunnu í ms; vönkun gengur fyrir og óttatíminn líður á meðan."""
        if self.dead or ms <= 0:
            return
        self.fear_ms = max(self.fear_ms, float(ms))
        if not self.stunned and self.fsm.state != "fear":
            self.fsm.set_state("fear")

    def flee_goal(self):
        """Miðja nágranna-tile með hæsta FlowField-gildið (fjærst Sunnu), eða None."""
        floor = self.world.floor
        flow = getattr(self.world, "flow", None)
        if floor is None or flow is None:
            return None
        tx, ty = floor.tile_at(self.pos)
        best = flow.value(tx, ty)
        if best < 0:
            return None
        goal = None
        for ox, oy in _NEIGHBOURS:
            v = flow.value(tx + ox, ty + oy)
            if v > best:
                best = v
                goal = Vector2((tx + ox + 0.5) * TILE, (ty + oy + 0.5) * TILE)
        return goal

    def on_hurt(self, amount, source):
        if self.fsm.state == "idle":
            self.fsm.set_state(self.chase_state)

    def resume_state(self):
        """Staðan sem farið er í eftir vönkun."""
        return self.chase_state

    def die(self, source=None):
        if self.dead:
            return
        super().die(source)
        self.cancel_attack()
        self.death_ms = 0.0
        self._emit("enemy_killed", enemy_id=self.enemy_id, elite=self.elite, lit=self.lit,
                   had_loot=self.has_loot, pos=Vector2(self.pos),
                   variant=getattr(self, "variant_id", None))       # ── V25 ──
        self.drop_loot()

    def drop_loot(self):
        world = self.world
        rng = getattr(world, "rng", None)
        spawn = getattr(world, "spawn_pickup", None)
        if rng is None or spawn is None:
            return
        pos = Vector2(self.pos)
        silver = self.cfg.get("silver")
        if silver:
            spawn("silver", pos, rng.randint(*silver))
        stat = getattr(world, "stat", None)
        chance = stat("drop_chance", LAMP["drop_chance"]) if stat is not None             else LAMP["drop_chance"]
        if rng.random() < chance:
            spawn("oil", pos, LAMP["drop_oil"])
        if self.elite:
            spawn("silver", pos, ELITE["silver"])
            if ELITE["heart_drop"]:
                spawn("heart", pos, HEART_HP)

    # ── Sameiginlegar stöður (mynd 9) ─────────────
    def state_idle(self, dt):
        if self.sees_player():
            self.fsm.set_state(self.chase_state)

    def state_chase(self, dt):
        if self.player is not None:
            self.steer_to(self.player, dt)

    # ── V37 ── veran verður vör við Sunnu: enemy_alerted(enemy_id, pos)
    def _note_alert(self):
        """Fyrsta sinn sem veran fer úr idle í annað en vönkun eða ótta (sér Sunnu í
        state_idle eða fær högg í idle, on_hurt; líka undirklasar sem yfirskrifa þær):
        atburðurinn enemy_alerted einu sinni. Breytir engri hegðun og notar enga
        slembitölu."""
        state = self.fsm.state
        prev, self._alert_prev = self._alert_prev, state
        if self.alerted or prev != "idle" or state in ALERT_IGNORED_STATES:
            return
        self.alerted = True
        self._emit("enemy_alerted", enemy_id=self.enemy_id, pos=Vector2(self.pos))

    def emit_telegraph(self):
        """Atburðurinn telegraph (hljóðið `telegraph`, kafli 17): windup óvinar eða Boss.
        v3 · V45: `pos` (staða verunnar) gefur viðvöruninni átt (AudioManager.play_at)."""
        self._emit("telegraph", source_id=self.source_id, pos=Vector2(self.pos))

    def enter_windup(self):
        self.emit_telegraph()

    def state_windup(self, dt):
        if self.fsm.elapsed(self.cfg["windup_ms"]):
            self.fsm.set_state("attack")

    def state_attack(self, dt):
        self.fsm.set_state("recover")

    def state_recover(self, dt):
        if self.fsm.elapsed(self.cfg.get("recover_ms", 0)):
            self.fsm.set_state(self.chase_state)

    def enter_stunned(self):
        self.cancel_attack()

    def state_stunned(self, dt):
        if not self.stunned:
            self.fsm.set_state("fear" if self.feared else self.resume_state())

    def enter_fear(self):
        self.cancel_attack()

    def state_fear(self, dt):
        if not self.feared:
            self.fsm.set_state(self.resume_state())
            return
        goal = self.flee_goal()
        if goal is not None:
            self.move_toward(goal, dt, self.speed)
        else:
            self.move_dir(self.away_from_player(), dt, self.speed)

    def _tick_effects(self, step_ms):
        if self.slows:
            for s in self.slows:
                s[1] -= step_ms
            self.slows = [s for s in self.slows if s[1] > _TIMER_EPS_MS]
        if self.fear_ms > 0:
            self.fear_ms -= step_ms
            if self.fear_ms <= _TIMER_EPS_MS:
                self.fear_ms = 0.0

    # ── Uppfærsla (Template Method) ───────────────
    def update(self, dt):
        Actor.update(self, dt)
        lightmap = getattr(self.world, "lightmap", None)
        self.lit = lightmap.is_lit(self.pos) if lightmap is not None else True
        if self.dead:
            self.death_ms += dt * 1000.0
            if self.death_ms >= TIMING["death_fade_ms"] - _TIMER_EPS_MS:
                self.alive = False
            return
        if self.stunned and self.fsm.state != "stunned":
            self.fsm.set_state("stunned")
        self.fsm.update(dt)
        self._note_alert()                  # ── V37 ──
        self._tick_effects(dt * 1000.0)
        self._update_facing()

    def _update_facing(self):
        moved = self.pos - self.prev_pos
        self.moving = moved.length_squared() > 1e-12
        if self.moving:
            if moved.x > 0:
                self.facing = 1
            elif moved.x < 0:
                self.facing = -1
            return
        p = self.player
        if p is not None:
            dx = p.pos.x - self.pos.x
            if dx > 0:
                self.facing = 1
            elif dx < 0:
                self.facing = -1

    # ── Teikning ──────────────────────────────────
    def seen(self):
        """True ef Sunna sér tile verunnar (annars sæjust augu í gegnum veggi)."""
        world = self.world
        if getattr(world, "see_all", False):
            return True
        floor = world.floor
        if floor is None:
            return True
        return floor.tile_at(self.pos) in world.visible

    def show_sprite(self):
        return self.lit or getattr(self.world, "see_all", False)

    def fade_alpha(self):
        if not self.dead:
            return 255
        t = min(1.0, self.death_ms / TIMING["death_fade_ms"])
        return max(0, int(round(255 * (1.0 - t))))

    def outline_blink(self):
        """Í Windup blikkar útlínan hvít TIMING["telegraph_blink_hz"] sinnum á sekúndu."""
        if self.dead or self.fsm.state != "windup":
            return False
        return telegraph_blink_on(self.fsm.time_ms)     # ── V19 ── blikk af: stöðug

    def sprite_image(self):
        return Entity.assets.sprite(self.frame_name(), flip=self.facing == -1,
                                    white=self.hit_flash_ms > 0, elite=self.elite)

    # ── Teiknaðir rammar (V42) ────────────────────
    def frame_key(self):
        """(lykill, i) í anim.FRAMESETS[self.sprite] fyrir stöðuna, eða None (grunngridið).
        Aðdragandi: `tele`; árás, bakslag og fyrstu FRAME_RECOVER_MS hvíldar: `atk`; á
        ferð `walk` eftir vegalengd (svífandi verur eftir tíma). Vankaður, flótti, spawn
        og dauði: grunngridið. Undirklasi má þrengja."""
        if self.dead or self.anim_ms < anim.SPAWN_MS:
            return None
        state = self.fsm.state
        if state in STUN_STATES or self.stunned or self.feared:
            return None
        rule = CONTACT_FRAME_RULES.get(self.enemy_id)
        if rule is not None:
            key = rule(self)
            if key is not None:
                return key
        if state in FLEE_STATES:
            return None
        mapped = STATE_FRAMES.get((self.enemy_id, state))
        if mapped is not None:
            return (mapped, 0)
        if state in WINDUP_STATES:
            return ("tele", 0)
        if state in ATTACK_STATES or state in RECOIL_STATES:
            return ("atk", 0)
        if state == "recover" and self.fsm.time_ms < FRAME_RECOVER_MS:
            return ("atk", 0)
        if self.enemy_id in BLINK_KINDS:
            return ("walk", 1) if (self.anim_ms % BLINK_PERIOD_MS) < BLINK_MS else None
        style = anim.style_of(self.sprite)
        if style == anim.HOVER or state in SWAY_STATES.get(self.enemy_id, ()):
            return ("walk", int(self.anim_ms // FRAME_HOVER_MS))
        if self.moving:
            stride = anim.STRIDE_PX.get(style, anim.STRIDE_PX[anim.WALK])
            return ("walk", int(self.anim_dist // stride))
        return None

    def frame_name(self):
        """Grid-nafn rammans sem er teiknaður núna; grunnnafnið (self.sprite) ef stöðuna,
        settið eða gridið vantar. self.sprite breytist ekki."""
        name = self.sprite
        if not name or name not in anim.FRAMESETS:
            return name
        key = self.frame_key()
        if key is None:
            return name
        frame = anim.pick(name, key[0], key[1])
        if frame != name and not grid_exists(frame):
            return name
        return frame

    def has_walk_frames(self):
        """True ef veran á teiknaðan gönguramma (þá bera rammarnir skrefin)."""
        frames = anim.FRAMESETS.get(self.sprite, {}).get("walk") if self.sprite else None
        return bool(frames) and all(grid_exists(f) for f in frames)

    def rim_side(self):
        """Hlið lampa Sunnu miðað við veruna: sign(lampi.x − x) (0 án Sunnu)."""
        p = self.player
        if p is None:
            return 0
        return anim.sign(p.pos.x - self.pos.x)

    def rim_enabled(self):
        """Ljós brún: upplýst vera úr V42-töflunni, ekki Elite, teiknuð með sprite_image
        grunnklasans (undirklasi sem teiknar sjálfur fær hana ekki)."""
        return (self.lit and not self.elite and self.enemy_id in FRAME_ENEMIES
                and self.rim_allowed())

    def rim_allowed(self):
        """Undirklasi sem skilar annarri mynd úr sprite_image (t.d. skuggamynd) leyfir
        brúnina aðeins þegar myndin er venjulegi ramminn."""
        return type(self).sprite_image is Enemy.sprite_image

    def anim_geometry(self, elite=False):
        return anim.geometry(Entity.assets, self.frame_name(), flip=self.facing == -1,
                             elite=elite)

    def _blit(self, surf, img, pos, alpha):
        Entity.blit_alpha(surf, img, pos, alpha)

    # ── Hreyfimyndir (P02) ────────────────────────
    def anim_size(self):
        """Hæð sprite-sins í px (Elite stærri)."""
        if Entity.assets is None or not self.sprite:
            return int(2 * self.radius)
        h = Entity.assets.sprite_size(self.sprite)
        return int(round(h * ELITE["size_mult"])) if self.elite else int(h)

    def anim_rigid(self):
        """True ef veran má aðeins hliðrast lóðrétt (hún teiknar augu/yfirlag sjálf
        með sprite_topleft + bob_offset): verur í anim.RIGID."""
        return self.sprite in anim.RIGID

    def attack_direction(self):
        for attr in DIR_ATTRS:
            d = getattr(self, attr, None)
            if d is not None and Vector2(d).length_squared() > 0:
                return Vector2(d)
        p = self.player
        if p is not None:
            d = p.pos - self.pos
            if d.length_squared() > 0:
                return d
        return Vector2(self.facing, 0)

    def windup_total_ms(self):
        return float(self.cfg.get("windup_ms") or DEFAULT_WINDUP_MS)

    def anim_pose(self):
        """Staða hreyfimyndarinnar (render.anim.Pose) í þessum ramma: eftir FSM-stöðu,
        hreyfistíl tegundar, leiktíma og vegalengd. Breytir engu í spilun."""
        if Entity.assets is None or not self.sprite:
            return anim.NEUTRAL
        if self.dead:
            pose = anim.death_pose(self.death_ms / max(1.0, TIMING["death_fade_ms"]),
                                   self.anim_size())
        else:
            pose = self.anim_state_pose()
        if self.anim_rigid():
            return anim.Pose(dy=pose.dy)
        return pose

    def anim_state_pose(self):
        style = anim.style_of(self.sprite)
        mdx = self.pos.x - self.prev_pos.x
        base = anim.locomotion(style, self.moving, self.anim_dist, self.anim_ms, mdx)
        if (base.lift or base.spread) and self.has_walk_frames():
            base = base._replace(lift=0, spread=0)          # ── V42 ── rammarnir bera skrefin
        if self.anim_ms < anim.SPAWN_MS:
            return anim.spawn_pose(self.anim_ms, self.anim_size())
        if self.hit_flash_ms > 0:
            return anim.hit_pose(base)
        state = self.fsm.state
        ms = self.fsm.time_ms
        if state in WINDUP_STATES:
            return anim.windup_pose(ms, self.windup_total_ms(), base=base)
        if state in ATTACK_STATES:
            d = self.attack_direction()
            return anim.attack_pose((d.x, d.y), ms, base=base)
        if state in RECOIL_STATES:
            d = self.attack_direction()
            return anim.attack_pose((d.x, d.y), ms, base=base, recoil=True)
        if state in STUN_STATES or self.stunned:
            return anim.wobble_pose(self.anim_ms, base)
        if state in FLEE_STATES or self.feared:
            return base.shifted(dx=anim.shiver_dx(self.anim_ms))
        if state == "recover":
            return anim.recover_pose(ms, base)
        return base

    def bob_offset(self):
        """Lóðrétt hliðrun sprite-sins (px) í núverandi hreyfimynd."""
        return self.anim_pose().dy

    def draw(self, surf, cam, alpha):
        if not self.sprite or Entity.assets is None:
            return
        if not self.seen() or not self.show_sprite():
            return
        a = self.fade_alpha()
        if a <= 0:
            return
        sx, sy = self.screen_pos(cam, alpha)
        pose = self.anim_pose()
        if not self.dead:
            self.draw_shadow(surf, sx, sy, pose)
        img = self.sprite_image()
        geom = self.anim_geometry(self.elite)
        left, top = self.sprite_topleft(img, sx, sy)
        frame = self.frame_name()
        flip = self.facing == -1
        if self.outline_blink():
            # Hvíta útgáfan hliðruð um 1 px í fjórar áttir undir sprite-inu; sprite-ið
            # er þá teiknað án dökku útlínunnar svo útlínan sjálf verður hvít.
            white = Entity.assets.sprite(frame, flip=flip, white=True, elite=self.elite)
            for ox, oy in OUTLINE_BLINK_OFFSETS:
                self.blit_posed(surf, white, pose, geom, left + ox, top + oy)
            img = body_only(Entity.assets, frame, flip, self.hit_flash_ms > 0, self.elite)
        elif self.hit_flash_ms <= 0 and self.rim_enabled():
            img = rim_image(Entity.assets, frame, flip, self.rim_side())   # ── V42 ──
        self.blit_posed(surf, img, pose, geom, left, top, a)

    def draw_emissive(self, surf, cam, alpha):
        if not self.sprite or Entity.assets is None or not self.seen():
            return
        a = self.fade_alpha()
        if a <= 0:
            return
        sx, sy = self.screen_pos(cam, alpha)
        eyes = Entity.assets.sprite(self.frame_name(), flip=self.facing == -1, eyes=True,
                                    elite=self.elite)
        left, top = self.sprite_topleft(eyes, sx, sy)
        # Augun fá sömu umbreytingu og líkaminn (sama pose og rúmfræði), svo þau
        # fylgja honum pixil fyrir pixil.
        self.blit_posed(surf, eyes, self.anim_pose(), self.anim_geometry(self.elite),
                        left, top, a)
        if not self.dead:
            super().draw_emissive(surf, cam, alpha)
