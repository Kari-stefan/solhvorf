"""Boss: grunnklasi allra Bossa (kafli 12, mynd 11; kafli 20).

Lotan: intro → idle → telegraph → active → recover → idle …; idle og recover
geta farið í transition (ný phase eftir HP-þröskuldum) og death þegar hp nær 0.

Mynstur eru gögn í BOSSES[boss_id]["patterns"] og föll í undirklasa (Strategy):
grunnklasinn kallar á eftirfarandi aðferðir ef þær eru til, þar sem <id> er
mynstrið (t.d. "slam"):

- `tele_<id>()`: í fyrsta skrefi telegraph (árásarform verða til þá, svo tími
  þeirra og stöðunnar haldist í hendur eins og hjá Draug),
- `telegraph_<id>(dt)`: í hverju skrefi telegraph (líka því fyrsta, á eftir tele_),
- `enter_active_<id>()`, `active_<id>(dt)`,
- `enter_recover_<id>()`, `recover_<id>(dt)`.

Lengd fasanna er í `tele_ms`, `active_ms` og `recover_ms`, sem eru sett úr config
við upphaf hvers fasa (á undan enter_-krókunum) og undirklasi má breyta. Undirklasi
má líka ljúka fasa sjálfur með `end_active()`.

Bossar vankast ekki af Blossa, hunsa slow, fear, stun og knockback og eru
ósæranlegir í innkomu, transition og dauða (kafli 12, „Sameiginlegar reglur Bossa“).
"""

import pygame
from pygame.math import Vector2

from ...config import BOSSES, SILVER
from ...render import anim
from ...sprites import EXTRA_SPRITES, SPRITES
from ..actor import Actor
from ..enemies.base import Enemy
from ..entity import Entity

TRANSITION_BLINK_HZ = 8         # hvíta útgáfan til skiptis í transition (sinnum á sekúndu)
# ── Hreyfimyndir (áfangi 2, P02), aðeins útlit ──
BIG_SPRITE_PX = 40              # sprite ≥ 40 px: tvöfaldar kremjur og teygjur
QUAKE_MS = 40                   # skjálfti í fasaskiptum: ±QUAKE_PX á 40 ms fresti
QUAKE_PX = 2
DEATH_SHAKE_UNTIL = 0.5         # hrunið skelfur fyrri helming dauðans
_TIMER_EPS_MS = 1e-6
# ── V33 · teiknaðir rammar Bossa (render.anim.FRAMESETS[grunnnafn]), aðeins útlit ──
RECOVER_FRAME_MS = 140          # árásarramminn helst fyrstu 140 ms hvíldar
FRAME_STATES = ("telegraph", "active")



class Boss(Enemy):
    boss_id = None
    chase_state = "idle"
    initial_state = "intro"

    def load_cfg(self):
        return BOSSES[self.boss_id]

    def __init__(self, world, pos):
        self.enemy_id = self.boss_id
        self.phase = 1
        self.pattern = None
        self.last_pattern = None
        self.hit_taken = False
        self.pattern_time_ms = 0.0      # tími frá upphafi mynstursins (telegraph + active + recover)
        self.tele_ms = 0.0
        self.active_ms = 0.0
        self.recover_ms = 0.0
        self._tele_started = False
        self.boss_attacks = []          # Attack sem Bossinn bjó til (í CollisionSystem)
        super().__init__(world, pos)
        # ── V26 ── Skammdegi 8 (Skyrgámur): HP × boss_hp_mult (1,0 á stigi < 8)
        stat = getattr(world, "stat", None)
        mult = stat("boss_hp_mult", 1.0) if stat is not None else 1.0
        if mult != 1.0:
            self.max_hp = self.hp = int(round(self.cfg["hp"] * mult))
        self.source_id = self.boss_id
        self.patterns = self.cfg["patterns"]
        bus = self.bus
        if bus is not None and hasattr(bus, "subscribe"):
            bus.subscribe("player_hit", self._on_player_hit, owner=self)

    # ── Eiginleikar ───────────────────────────────
    @property
    def invulnerable(self):
        return self.dead or self.fsm.state in ("intro", "transition", "death")

    @property
    def speed(self):
        return self.cfg["speed"] * self.cfg["speed_mult"][self.phase - 1] * self.dark_mult

    @property
    def idle_ms(self):
        return self.cfg["idle_ms"][self.phase - 1]

    def thresholds(self):
        t2, t3 = self.cfg["thresholds"]
        return int(self.max_hp * t2), int(self.max_hp * t3)

    def target_phase(self):
        """Phase sem hp segir til um: hp ≤ þröskuldur 2 → 3, hp ≤ þröskuldur 1 → 2."""
        t2, t3 = self.thresholds()
        if self.hp <= t3:
            return 3
        if self.hp <= t2:
            return 2
        return 1

    def pattern_cfg(self, pattern=None):
        return self.patterns[pattern or self.pattern]

    # ── Atburðir ──────────────────────────────────
    def _on_player_hit(self, **_):
        if not self.dead:
            self.hit_taken = True

    def _unsubscribe(self):
        bus = self.bus
        if bus is not None and hasattr(bus, "unsubscribe_owner"):
            bus.unsubscribe_owner(self)

    def show_sprite(self):
        """Bossar sjást líka utan ljóss (lightmap dekkir þá); Jólakötturinn yfirskrifar (kafli 12)."""
        return True

    # ── Viðbrögð sem Bossar hunsa ─────────────────
    def on_flare(self):
        """Blossi vankar ekki Bossa (undirklasi getur brugðist við öðruvísi)."""

    def slow(self, fraction, ms):
        pass

    def fear(self, ms):
        pass

    def stun(self, ms):
        pass

    def apply_knockback(self, vec):
        pass

    # ── Damage og dauði ───────────────────────────
    def take_damage(self, amount, source=None):
        if self.invulnerable:
            return False
        return super().take_damage(amount, source)

    def on_hurt(self, amount, source):
        self._emit("boss_hp", boss_id=self.boss_id, hp=self.hp, max_hp=self.max_hp)

    def die(self, source=None):
        if self.dead:
            return
        self.cancel_attacks(all_phases=True)
        super().die(source)
        self.fsm.set_state("death")
        player = self.player
        oil = player.lantern.oil if player is not None else 0
        self._emit("boss_defeated", boss_id=self.boss_id, no_hit=not self.hit_taken,
                   oil_left=oil)
        self._unsubscribe()

    def drop_loot(self):
        spawn = getattr(self.world, "spawn_pickup", None)
        if spawn is None:
            return
        spawn("silver", Vector2(self.pos), SILVER["boss"][self.cfg["biome"] - 1])

    # ── Árásir ────────────────────────────────────
    def add_attack(self, attack):
        self.boss_attacks.append(attack)
        return super().add_attack(attack)

    def cancel_attacks(self, all_phases=False):
        """Árásir í aðdraganda falla niður (all_phases: líka virkar)."""
        collision = getattr(self.world, "collision", None)
        for a in self.boss_attacks:
            if (all_phases or a.phase == "telegraph") and collision is not None \
                    and a in collision.attacks:
                collision.attacks.remove(a)
        self.boss_attacks = []
        self.attack = None

    def _prune_attacks(self):
        if self.boss_attacks:
            self.boss_attacks = [a for a in self.boss_attacks if a.phase != "done"]

    # ── Lotan ─────────────────────────────────────
    def play_intro(self):
        self.fsm.set_state("intro")

    def skip_intro(self):
        self.fsm.set_state("idle")

    def start_transition(self):
        self.cancel_attacks()
        self.pattern = None
        self.phase = max(self.phase, self.target_phase())
        self._emit("boss_phase", boss_id=self.boss_id, phase=self.phase)
        self.fsm.set_state("transition")

    def _needs_transition(self):
        return self.target_phase() > self.phase

    def choose_pattern(self):
        """Vegið val úr weights[phase − 1] með world.rng; aldrei last_pattern."""
        weights = self.cfg["weights"][self.phase - 1]
        options = [(k, w) for k, w in weights.items()
                   if k != self.last_pattern and w > 0 and self.can_use(k)]
        if not options:
            options = [(k, w) for k, w in weights.items() if k != self.last_pattern and w > 0]
        if not options:
            options = [(k, w) for k, w in weights.items() if w > 0]
        total = sum(w for _, w in options)
        r = self.world.rng.random() * total
        choice = options[-1][0]
        for k, w in options:
            if r < w:
                choice = k
                break
            r -= w
        self.last_pattern = choice
        return choice

    def can_use(self, pattern):
        """Krókur fyrir undirklasa (t.d. cooldown)."""
        return True

    def _hook(self, kind, *args):
        if self.pattern is None:
            return None
        fn = getattr(self, f"{kind}_{self.pattern}", None)
        if fn is not None:
            return fn(*args)
        return None

    def state_intro(self, dt):
        if self.fsm.elapsed(self.cfg["intro_ms"]):
            self.fsm.set_state("idle")

    def enter_idle(self):
        self.pattern = None

    def state_idle(self, dt):
        if self._needs_transition():
            self.start_transition()
            return
        if self.player_alive():
            self.steer_to(self.player, dt)
        if self.fsm.elapsed(self.idle_ms):
            self.pattern = self.choose_pattern()
            self.fsm.set_state("telegraph")

    def enter_telegraph(self):
        self.emit_telegraph()
        cfg = self.pattern_cfg()
        self.pattern_time_ms = 0.0
        self.tele_ms = float(cfg["tele"])
        self.active_ms = float(cfg["active"])
        self.recover_ms = float(cfg["recover"])
        self._tele_started = False

    def state_telegraph(self, dt):
        self.pattern_time_ms += dt * 1000.0
        if not self._tele_started:
            self._tele_started = True
            self._hook("tele")
        self._hook("telegraph", dt)
        if self.fsm.state == "telegraph" and self.fsm.elapsed(self.tele_ms):
            self.fsm.set_state("active")

    def enter_active(self):
        self._emit("boss_attack", boss_id=self.boss_id, pattern=self.pattern)
        self._hook("enter_active")

    def state_active(self, dt):
        self.pattern_time_ms += dt * 1000.0
        self._hook("active", dt)
        if self.fsm.state == "active" and self.fsm.elapsed(self.active_ms):
            self.end_active()

    def end_active(self):
        self.fsm.set_state("recover")

    def enter_recover(self):
        if self._needs_transition():
            self.start_transition()
            return
        self._hook("enter_recover")

    def state_recover(self, dt):
        self.pattern_time_ms += dt * 1000.0
        self._hook("recover", dt)
        if self.fsm.state == "recover" and self.fsm.elapsed(self.recover_ms):
            self.fsm.set_state("idle")

    def exit_recover(self):
        self._hook("exit_recover")

    def state_transition(self, dt):
        if self.fsm.elapsed(self.cfg["transition_ms"]):
            self.fsm.set_state("idle")

    def state_death(self, dt):
        pass

    # ── Uppfærsla ─────────────────────────────────
    def update(self, dt):
        Actor.update(self, dt)          # hit flash (stun og knockback eru óvirk)
        lightmap = getattr(self.world, "lightmap", None)
        self.lit = lightmap.is_lit(self.pos) if lightmap is not None else True
        if self.dead:
            self.death_ms += dt * 1000.0
            if self.death_ms >= self.cfg["death_ms"] - _TIMER_EPS_MS:
                self.alive = False
            return
        self.fsm.update(dt)
        self._prune_attacks()
        self._update_facing()

    # ── Teikning ──────────────────────────────────
    def fade_alpha(self):
        if not self.dead:
            return 255
        t = min(1.0, self.death_ms / self.cfg["death_ms"])
        return max(0, int(round(255 * (1.0 - t))))

    def outline_blink(self):
        return False

    def transition_white(self):
        """Í transition blikkar sprite-ið hvítt TRANSITION_BLINK_HZ sinnum á sekúndu."""
        if self.dead or self.fsm.state != "transition":
            return False
        half_period = 1000.0 / (2 * TRANSITION_BLINK_HZ)
        return int(self.fsm.time_ms // half_period) % 2 == 0

    # ── Hreyfimyndir (P02) ────────────────────────
    def anim_big(self):
        return 2 if self.anim_size() >= BIG_SPRITE_PX else 1

    def attack_direction(self):
        """Stefnan sem Bossinn þenst í: áhlaupsstefna í áhlaupi/stökki, annars að Sunnu."""
        if self.pattern in ("charge", "pounce"):
            d = getattr(self, f"{self.pattern}_dir", None)
            if d is not None and Vector2(d).length_squared() > 0:
                return Vector2(d)
        p = self.player
        if p is not None and (p.pos - self.pos).length_squared() > 0:
            return p.pos - self.pos
        return Vector2(self.facing, 0)

    def anim_pose(self):
        if Entity.assets is None or not self.sprite:
            return anim.NEUTRAL
        if getattr(self, "daybreak", False):
            return anim.NEUTRAL             # dagaður uppi: steinn hreyfist ekki
        if self.dead:
            t = self.death_ms / max(1.0, float(self.cfg["death_ms"]))
            pose = anim.death_pose(t, self.anim_size(), self.anim_big())
            if t < DEATH_SHAKE_UNTIL:
                pose = pose.shifted(dx=anim.shiver_dx(self.death_ms))
        else:
            pose = self.anim_state_pose()
        if self.anim_rigid():
            return anim.Pose(dy=pose.dy)
        return pose

    def anim_state_pose(self):
        big = self.anim_big()
        style = anim.style_of(self.sprite)
        mdx = self.pos.x - self.prev_pos.x
        base = anim.locomotion(style, self.moving, self.anim_dist, self.anim_ms, mdx,
                               heavy=True)
        state = self.fsm.state
        ms = self.fsm.time_ms
        if state == "transition":
            q = QUAKE_PX if int(ms // QUAKE_MS) % 2 else -QUAKE_PX
            pose = base._replace(dh=-big, lift=0, spread=0, lean=0, dx=q)
        elif state == "telegraph":
            pose = anim.windup_pose(ms, self.tele_ms, big=big, base=base)
        elif state == "active":
            d = self.attack_direction()
            pose = anim.attack_pose((d.x, d.y), ms, big=big, base=base)
        elif state == "recover":
            pose = anim.recover_pose(ms, base, big)
        elif state in ("dazed", "stunned") or getattr(self, "dazed", False):
            pose = anim.wobble_pose(self.anim_ms, base)
        else:
            pose = base
        if self.hit_flash_ms > 0 and state != "transition":
            pose = anim.hit_pose(pose)
        return pose

    # ── Teiknaðir rammar (V33) ────────────────────
    def frame_key(self):
        """(lykill, i) í anim.FRAMESETS[self.sprite] fyrir stöðuna, eða None (grunngridið).
        Aðdragandi og árás mynsturs: `<staða>_<mynstur>`; fyrstu RECOVER_FRAME_MS hvíldar:
        `recover_<mynstur>`; á ferð: `walk` (skref eftir anim_dist). Innkoma, fasaskipti,
        dauði, vank og Dagar uppi: grunngridið. Undirklasi má þrengja."""
        if self.dead or getattr(self, "daybreak", False) or getattr(self, "dazed", False):
            return None
        state = self.fsm.state
        if state in ("intro", "transition", "death"):
            return None
        if self.pattern is not None:
            if state in FRAME_STATES:
                return (f"{state}_{self.pattern}", 0)
            if state == "recover" and self.fsm.time_ms < RECOVER_FRAME_MS:
                return (f"recover_{self.pattern}", 0)
        if self.moving:
            stride = anim.STRIDE_PX.get(anim.style_of(self.sprite), anim.STRIDE_PX[anim.HEAVY])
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
        if frame != name and frame not in EXTRA_SPRITES and frame not in SPRITES:
            return name
        return frame

    def anim_geometry(self, elite=False):
        return anim.geometry(Entity.assets, self.frame_name(), flip=self.facing == -1,
                             elite=elite)

    def sprite_image(self):
        white = self.hit_flash_ms > 0 or self.transition_white()
        return Entity.assets.sprite(self.frame_name(), flip=self.facing == -1, white=white)


def surface_tint(img, color, cache, key):
    """Grá/hvít útgáfa myndar: birta hvers pixils × litur, alpha óbreytt (í cache)."""
    out = cache.get(key)
    if out is not None:
        return out
    out = img.copy()
    w, h = out.get_size()
    tr, tg, tb = color[0], color[1], color[2]
    for y in range(h):
        for x in range(w):
            c = out.get_at((x, y))
            if c.a == 0:
                continue
            lum = (0.299 * c.r + 0.587 * c.g + 0.114 * c.b) / 255.0
            lum = 0.35 + 0.65 * lum
            out.set_at((x, y), pygame.Color(int(tr * lum), int(tg * lum), int(tb * lum), c.a))
    cache[key] = out
    return out
