"""Hit stop, slow motion, game feel og hlustendur RunState á EventBus:
RunFeelMixin (v3 · V04).

Færð orðrétt úr states/run.py (sama röð, sömu docstrings og athugasemdir).
Mixin-klasinn hefur hvorki __init__ né eigin gögn: allt ástand er sett í
RunState.__init__ (run.py).
"""

from pygame.math import Vector2

from .. import strings
from ..config import COLORS, FEEL, FLARE, SLOWMO
from ..render.fx import low_hp
from ..world.fov import Fov
from .run_parts import (FLARE_FLASH_COLOR, FLARE_FLASH_ALPHA, FLARE_FLASH_MS, BLAST_PARTICLES,
                        BLAST_PARTICLE_COLORS, BLAST_TRAUMA_MULT, BRAZIER_FLAME_OFFSET,
                        PICKUP_PARTICLE_COLORS, CHEST_PARTICLE_COLORS, ELITE_DEATH_COLOR,
                        HURT_FLASH_ALPHA, HURT_FLASH_MS, BOSS_PHASE_FLASH_COLOR,
                        BOSS_PHASE_FLASH_ALPHA, BOSS_PHASE_FLASH_MS, vignette_strength,
                        sight_radius_tiles, ActiveFlare, ActiveBlast)

# ── V45 ── FEEL-atburðir sem fá staðsetningu (ekki Sunna sjálf)
POSITIONAL_FEEL = frozenset(("enemy_die", "elite_die", "melee_hit", "crit", "ignite",
                             "boss_phase", "boss_die"))


class RunFeelMixin:
    """Hit stop, slow motion, FEEL og hlustendur á EventBus (kafli 16 og 22)."""

    # ── Hit stop og slow motion (kafli 16 og 22) ──
    @property
    def time_scale(self):
        """0 í hit stop, slowmo_scale í slow motion, annars 1."""
        if self.hit_stop_ms > 0:
            return 0.0
        if self.slowmo_ms > 0:
            return self.slowmo_scale
        return 1.0

    def hit_stop(self, ms):
        """Frystir leikjahlutann í ms (óskalaður tími); lengra hit stop gildir."""
        self.hit_stop_ms = max(self.hit_stop_ms, float(ms or 0.0))

    def slow_motion(self, scale, ms):
        """time_scale = scale í ms (leikjahlutinn keyrir með dt × scale)."""
        self.slowmo_scale = float(scale)
        self.slowmo_ms = max(0.0, float(ms))

    # ── Game feel (kafli 16, FEEL) ────────────────
    @staticmethod
    def _feel(key):
        return FEEL[strings.FEEL_KEYS[key]]

    def _apply_feel(self, key, pos=None, color=None, direction=None, **data):
        """Áhrif atburðar úr FEEL: hit stop, trauma, agnir og hljóð (kafli 16). V22: gögn
        atburðarins (target, enemy_id) fara í audio.resolve, sem velur afbrigði hljóðsins
        (högg á Boss → hit_boss); play fær áfram eitt id."""
        feel = self._feel(key)
        audio = getattr(self.game, "audio", None)
        if feel["sound"] and audio is not None:
            resolve = getattr(audio, "resolve", None)
            sound_id = feel["sound"]
            if resolve is not None and data:
                sound_id = resolve(sound_id, **data)
            play_at = getattr(audio, "play_at", None)          # ── V45 ──
            if pos is not None and play_at is not None and key in POSITIONAL_FEEL:
                play_at(sound_id, pos)
            else:
                audio.play(sound_id)
        if feel["hit_stop_ms"]:
            self.hit_stop(feel["hit_stop_ms"])
        if feel["trauma"] and self.camera is not None:
            self.camera.add_trauma(feel["trauma"])
        if feel["particles"] and pos is not None:
            self.particles.emit(feel["particles"], pos, color=color or None,
                                direction=direction)
        return feel

    # ── Hlustendur á EventBus ─────────────────────
    def _on_player_hit(self, **_):
        self.fx.flash(COLORS["danger"], HURT_FLASH_ALPHA, HURT_FLASH_MS)
        self.fx.hurt_from(self._hurt_direction())
        pos = self.player.pos if self.player is not None else None
        self._apply_feel("player_hurt", pos)

    def _hurt_direction(self):
        """Stefna höggsins (frá Sunnu að upptökum), lesin úr bakslaginu sem
        Player.on_hurt setti rétt á undan player_hit; None ef óþekkt."""
        p = self.player
        if p is None or getattr(p, "_kb_left_ms", 0) <= 0:
            return None
        kb = Vector2(p._kb_vel)
        return -kb if kb.length_squared() > 0 else None

    def _on_hp_fx(self, hp, **_):
        """Hjartsláttur á jaðri skjásins meðan Sunna á eitt líf eftir (P10)."""
        self.fx.set_low_hp(low_hp(hp))

    def _on_enemy_killed(self, enemy_id, elite=False, pos=None, **_):
        self.ctx.kills += 1
        if pos is None:
            return
        colors = None
        if self.game is not None:
            colors = self.game.assets.sprite_colors(enemy_id)
            if elite:
                colors.append(ELITE_DEATH_COLOR)
        self._apply_feel("elite_die" if elite else "enemy_die", pos, color=colors,
                         enemy_id=enemy_id)                      # ── V22 ──

    def _on_damage_dealt(self, amount, crit=False, source=None, pos=None, target=None,
                         dot=False, **_):
        self.ctx.damage_dealt += amount
        if pos is None or (target is not None and target is self.player):
            return                  # damage sem Sunna tekur sýnir enga tölu
        direction = None
        src = None if isinstance(source, str) else getattr(source, "pos", None)
        if src is not None:
            d = Vector2(pos) - Vector2(src)
            if d.length_squared() > 0:
                direction = d
        if self._setting("damage_numbers", True):
            # ── V46 ── samlagning á sömu veru, grá tala með tungli utan ljóss, hliðrun
            # frá höggstefnu
            self.damage_numbers.spawn(amount, pos, crit, key=target,
                                      dark=getattr(target, "lit", None) is False,
                                      direction=direction)
        if dot:          # ── V23 ── Sólbruni: aðeins tala, ekkert hit stop, hristingur, agnir né hljóð
            return
        if crit:
            self._apply_feel("crit", pos, target=target)       # ── V22 ──
            return
        colors = None
        sprite = getattr(target, "sprite", None)
        if self.game is not None and sprite:
            colors = self.game.assets.sprite_colors(sprite)
        self._apply_feel("melee_hit", pos, color=colors, direction=direction,
                         target=target)                          # ── V22 ──

    def _on_boss_phase(self, boss_id=None, phase=None, **_):
        boss = self.boss
        self._apply_feel("boss_phase", Vector2(boss.pos) if boss is not None else None,
                         boss_id=boss_id)                       # ── V37 ── Grýla: cackle
        self.fx.flash(BOSS_PHASE_FLASH_COLOR, BOSS_PHASE_FLASH_ALPHA, BOSS_PHASE_FLASH_MS)

    def _on_boss_defeated(self, boss_id=None, **_):
        boss = self.boss
        pos = Vector2(boss.pos) if boss is not None else None
        colors = None
        if self.game is not None and boss_id is not None and pos is not None:
            colors = self.game.assets.sprite_colors(boss_id) + ["#FFFFFF"]
        self._apply_feel("boss_die", pos, color=colors)
        self.slow_motion(SLOWMO["boss_kill_scale"], SLOWMO["boss_kill_ms"])

    def _on_daybreak(self, boss_id=None, **_):
        boss = self.boss
        self._apply_feel("petrify", Vector2(boss.pos) if boss is not None else None)
        self._banner("daybreak")

    def _on_flare_used(self, pos, **_):
        center = Vector2(pos)
        r2 = FLARE["radius"] ** 2
        for enemy in self.enemies:
            if enemy.alive and not enemy.dead                     and (enemy.pos - center).length_squared() <= r2:
                enemy.on_flare()
        tiles = None
        if not self.test_room and self.floor is not None:
            tx, ty = self.floor.tile_at(pos)
            tiles = frozenset(Fov.compute(self.floor, tx, ty,
                                          sight_radius_tiles(FLARE["radius"])))
        self.flares.append(ActiveFlare(pos, tiles))
        self._apply_feel("flare", pos)
        self.fx.flash(FLARE_FLASH_COLOR, FLARE_FLASH_ALPHA, FLARE_FLASH_MS)

    def _on_projectile_exploded(self, pos, radius, light_ms=0.0, **_):
        """Glóðarsteinn springur: ljós sem dofnar á light_ms, agnir og trauma."""
        tiles = None
        if not self.test_room and self.floor is not None:
            tx, ty = self.floor.tile_at(pos)
            tiles = frozenset(Fov.compute(self.floor, tx, ty, sight_radius_tiles(radius)))
        if light_ms > 0:
            self.blasts.append(ActiveBlast(pos, radius, light_ms, tiles))
        self.particles.emit(BLAST_PARTICLES, Vector2(pos), color=list(BLAST_PARTICLE_COLORS))
        if self.camera is not None:
            self.camera.add_trauma(self._feel("elite_die")["trauma"] * BLAST_TRAUMA_MULT)

    def _on_oil_changed(self, oil, **_):
        self.fx.set_vignette(vignette_strength(oil))
        if oil > 0:
            self._dismiss_shadow()      # Skuggabaldur hverfur um leið og lýsi fæst

    def _on_brazier_changed(self, pos, lit, **_):
        if not lit:
            return
        self._apply_feel("ignite", Vector2(pos) + Vector2(BRAZIER_FLAME_OFFSET))

    def _on_dash_used(self, **_):
        player = self.player
        if player is None:
            return
        self._apply_feel("dash", player.pos, direction=-player.dash_dir)

    def _on_barrel_opened(self, pos, **_):
        if self.player is None:
            return
        self.particles.emit("pickup", pos, color=PICKUP_PARTICLE_COLORS["oil"],
                            target=self.player.pos)

    def _on_chest_opened(self, pos, silver, oil, **_):
        player = self.player
        if player is None:
            return
        self.ctx.silver += round(silver * self.stat("silver_mult", 1.0))
        self._emit("silver_changed", silver=self.ctx.silver)
        player.lantern.gain(oil, "chest")
        self.particles.emit("pickup", pos, color=list(CHEST_PARTICLE_COLORS),
                            target=player.pos)

    def _on_pickup_taken(self, kind, amount, pos, **_):
        player = self.player
        if player is None:
            return
        if kind == "oil":
            player.lantern.gain(amount, "pickup")
        elif kind == "silver":
            self.ctx.silver += round(amount * self.stat("silver_mult", 1.0))
            if self._bus is not None:
                self._bus.emit("silver_changed", silver=self.ctx.silver)
        elif kind == "heart":
            player.heal(int(self.stat("heart_heal", amount)))     # ── V26 ── Askasleikir
        self.particles.emit("pickup", pos, color=PICKUP_PARTICLE_COLORS.get(kind),
                            target=player.pos)
