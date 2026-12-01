"""Umsátur (`--smoke-siege`, "siege" í kóða): Bossar lifa alla fasa í sjálfvirkri prófun
(v3 · V06, PLAN-V3.md kafli 6.1; G6).

Venjulegt `--smoke` drepur Bossinn á næsta tikki, svo enginn Boss hafði komist úr 1. fasa
og 7 af 13 mynstrum höfðu aldrei keyrt. Í umsátri:

- `SiegeDirector` fer í hverju runi beint í Boss-salinn (`debug_boss_step()` → "hall"),
  og meðan Boss-bardagi stendur er Bossinn EKKI drepinn fyrr en eftir SIEGE_MAX_S af
  leiktíma (svo `debug_boss_step()` → "kill"). Sunna er ósæranleg (iframes_ms ≥
  SIEGE_IFRAMES_MS í hverju skrefi) og lýsið ≥ SIEGE_MIN_OIL; öll eldstæði salarins eru
  kveikt þegar bardaginn hefst og á SIEGE_BRAZIER_S fresti; hafi fasinn ekki breyst á
  SIEGE_PHASE_S er HP sett á þröskuld næsta fasa + 1, svo næsta högg botsins klári
  fasaskiptin eftir venjulegu leiðinni. Mynstrin eru lesin af `run.boss.pattern` í hverju
  skrefi.
- Þekja mynstra (v3-b5): meðan Boss hefur ekki sýnt ÖLL mynstur sín (sammengi lykla í
  `BOSSES[id]["weights"]`, talið yfir alla bardaga umsátursins) fellur hann ekki: í
  síðasta fasa er HP haldið í gólfi (SIEGE_HOLD_FRAC af hámarki) þar til síðasta
  mynstrið hefur sést eða bardaginn hefur staðið SIEGE_MAX_S. Fasaskipti verða áfram af
  damage botsins, og eftir að öll mynstur hafa sést fellur Bossinn af höggum hans.
- `SiegeBot(seed)` býr til inntakið: músin á Bossinum, LMB haldið, RMB á
  SIEGE_RMB_STEPS skrefa fresti, Dash með líkum SIEGE_DASH_CHANCE úr eigin Random, og
  heldur fjarlægð eftir vopni (SIEGE_RANGE_PX ± SIEGE_RANGE_TOL_PX). Esc aðeins á
  yfirlögum; aldrei F-takkar. Vopn í SIEGE_RELEASE_MS sleppa LMB í eitt skref á þeim
  fresti (vopn sem slá „á slepptu“).

Tölurnar hér stýra aðeins prófuninni, ekki spiluninni.
"""

import random

import pygame

from .. import strings
from ..config import BOSSES, FIXED_DT, KEYS, SCALE, WINDOW
from .invariants import find_run

# ── V28 ── nýju vopnin þrjú
SIEGE_RANGE_PX = {"atgeir": 26, "sax": 18, "slongva": 140, "stafur": 30, "rimmugygur": 28, "bogi": 140, "fotbitur": 22}
SIEGE_RANGE_DEFAULT_PX = 30         # vopn sem er ekki í töflunni
SIEGE_RANGE_TOL_PX = 8
SIEGE_RMB_STEPS = 90
SIEGE_DASH_CHANCE = 0.01
SIEGE_RELEASE_MS = {"rimmugygur": 600, "bogi": 720}   # ── V28 ── vopn -> ms (G3.3)
SIEGE_MAX_S = 180                   # Bossinn drepinn eftir þetta (leiktími bardagans)
SIEGE_PHASE_S = 60                  # fasi óbreyttur svona lengi: HP á þröskuld + 1
SIEGE_BRAZIER_S = 30                # eldstæði salarins kveikt á þessum fresti
SIEGE_IFRAMES_MS = 1000
SIEGE_MIN_OIL = 50
SIEGE_HOLD_FRAC = 0.1               # HP-gólf í síðasta fasa meðan mynstur vantar
SIEGE_WAIT_STEPS = 60               # skref sem yfirlag (eða skjár án runs) fær að standa
SIEGE_HALL_STEPS = 30               # skref milli debug_boss_step() utan bardaga
OVERLAY_ESC_CHANCE = 0.01           # yfirlag efst: líkur á Esc í hverju skrefi
TAP_STEPS = 2                       # KEYUP / MOUSEBUTTONUP tveimur skrefum eftir ýtingu
AXIS_SHARE = 0.38                   # ás fær takka ef hann er ≥ 38 % af lengd stefnunnar
MOVE_ACTIONS = ("move_up", "move_down", "move_left", "move_right")
LMB, RMB = 1, 3
LAST_PHASE = 3


def _key(action):
    return pygame.key.key_code(KEYS[action][0])


def fighting_boss(run):
    """Lifandi Boss í virkum Boss-bardaga, eða None."""
    if run is None or not run.ctx.boss_fight:
        return None
    boss = run.boss
    if boss is None or not boss.alive or boss.dead:
        return None
    return boss


# ══ Inntakið ═══════════════════════════════════════
class SiegeBot:
    def __init__(self, seed):
        self.rng = random.Random(seed)
        self.move_codes = {a: _key(a) for a in MOVE_ACTIONS}
        self.dash_code = _key("dash")
        self.esc_code = pygame.key.key_code("escape")
        self.mouse_pos = (WINDOW[0] // 2, WINDOW[1] // 2)
        self.held_moves = set()
        self.keys_down = set()
        self.lmb_down = False
        self.pending = {}               # skref -> [(tegund, kóði)]

    @staticmethod
    def _key_event(etype, code):
        return pygame.event.Event(etype, key=code, mod=0, unicode="", scancode=0)

    def _mouse_event(self, etype, button):
        return pygame.event.Event(etype, pos=self.mouse_pos, button=button)

    def _schedule(self, step, kind, code):
        self.pending.setdefault(step, []).append((kind, code))

    def _set_moves(self, out, new):
        for code in sorted(self.held_moves - new):
            out.append(self._key_event(pygame.KEYUP, code))
        for code in sorted(new - self.held_moves):
            out.append(self._key_event(pygame.KEYDOWN, code))
        self.held_moves = new

    def _release_lmb(self, out):
        if self.lmb_down:
            self.lmb_down = False
            out.append(self._mouse_event(pygame.MOUSEBUTTONUP, LMB))

    def _moves_toward(self, d):
        """Hreyfitakkar í stefnu d (átta áttir)."""
        length = d.length()
        if length <= 1e-9:
            return set()
        keys = set()
        share = AXIS_SHARE * length
        if d.x >= share:
            keys.add(self.move_codes["move_right"])
        elif d.x <= -share:
            keys.add(self.move_codes["move_left"])
        if d.y >= share:
            keys.add(self.move_codes["move_down"])
        elif d.y <= -share:
            keys.add(self.move_codes["move_up"])
        return keys

    def events(self, step, overlay=False, game=None):
        """Atburðir skrefs `step`; `overlay=True` ef yfirlag er efst; `game` til að finna
        Bossinn (ekkert inntak án hans nema Esc á yfirlögum)."""
        out = []
        for kind, code in self.pending.pop(step, ()):
            if kind == "k":
                self.keys_down.discard(code)
                out.append(self._key_event(pygame.KEYUP, code))
            else:
                out.append(self._mouse_event(pygame.MOUSEBUTTONUP, code))
        if overlay:
            self._set_moves(out, set())
            self._release_lmb(out)
            if self.esc_code not in self.keys_down and self.rng.random() < OVERLAY_ESC_CHANCE:
                self.keys_down.add(self.esc_code)
                out.append(self._key_event(pygame.KEYDOWN, self.esc_code))
                self._schedule(step + TAP_STEPS, "k", self.esc_code)
            return out
        run = find_run(game) if game is not None else None
        boss = fighting_boss(run)
        player = run.player if run is not None else None
        if boss is None or player is None or run.camera is None:
            self._set_moves(out, set())
            self._release_lmb(out)
            return out
        # Músin á Bossinum.
        ox, oy = run.camera.offset()
        mx = int(round((boss.pos.x - ox) * SCALE))
        my = int(round((boss.pos.y - oy) * SCALE))
        self.mouse_pos = (min(max(mx, 0), WINDOW[0] - 1), min(max(my, 0), WINDOW[1] - 1))
        out.append(pygame.event.Event(pygame.MOUSEMOTION, pos=self.mouse_pos, rel=(0, 0),
                                      buttons=(1 if self.lmb_down else 0, 0, 0)))
        # Fjarlægð eftir vopni.
        weapon = run.ctx.weapon
        want = SIEGE_RANGE_PX.get(weapon, SIEGE_RANGE_DEFAULT_PX)
        d = boss.pos - player.pos
        dist = d.length()
        if dist > want + SIEGE_RANGE_TOL_PX:
            moves = self._moves_toward(d)
        elif dist < want - SIEGE_RANGE_TOL_PX:
            moves = self._moves_toward(-d)
        else:
            moves = set()
        self._set_moves(out, moves)
        # LMB haldið (sleppt í eitt skref á SIEGE_RELEASE_MS fresti fyrir vopn í töflunni).
        release_ms = SIEGE_RELEASE_MS.get(weapon)
        if release_ms:
            every = max(2, int(round(release_ms / (FIXED_DT * 1000.0))))
            if self.lmb_down and step % every == 0:
                self._release_lmb(out)
                return out
        if not self.lmb_down:
            self.lmb_down = True
            out.append(self._mouse_event(pygame.MOUSEBUTTONDOWN, LMB))
        # RMB á SIEGE_RMB_STEPS skrefa fresti.
        if step % SIEGE_RMB_STEPS == 0:
            out.append(self._mouse_event(pygame.MOUSEBUTTONDOWN, RMB))
            self._schedule(step + 1, "m", RMB)
        # Dash.
        if self.dash_code not in self.keys_down and self.rng.random() < SIEGE_DASH_CHANCE:
            self.keys_down.add(self.dash_code)
            out.append(self._key_event(pygame.KEYDOWN, self.dash_code))
            self._schedule(step + TAP_STEPS, "k", self.dash_code)
        return out


# ══ Stýringin ══════════════════════════════════════
class BossRecord:
    """Það sem umsátrið sá af einum Boss (öll run keyrslunnar)."""

    def __init__(self, boss_id):
        self.boss_id = boss_id
        self.total = len(BOSSES[boss_id]["patterns"])
        self.fights = 0
        self.max_phase = 0
        self.patterns = []              # í þeirri röð sem þau sáust fyrst
        self.fell = 0                   # féll af damage (ekki drepinn af stýringunni)
        self.killed = 0                 # drepinn af stýringunni eftir SIEGE_MAX_S
        self.longest_s = 0.0
        self.forced = 0                 # HP sett á þröskuld + 1
        self.held = 0                   # HP lyft í gólf (mynstur vantaði)
        self.weighted = all_patterns(boss_id)

    def unused(self):
        return [p for p in BOSSES[self.boss_id]["patterns"] if p not in self.patterns]

    def missing(self):
        """Mynstur úr vægjum Bossins sem umsátrið hefur ekki enn séð."""
        return [p for p in self.weighted if p not in self.patterns]


def all_patterns(boss_id):
    """Sammengi lykla í BOSSES[boss_id]["weights"] (öllum fösum), í röð fyrstu komu."""
    out = []
    for weights in BOSSES[boss_id]["weights"]:
        for k in weights:
            if k not in out:
                out.append(k)
    return out


class _Fight:
    def __init__(self, boss, now):
        self.boss_ref = id(boss)        # engin tilvísun í Bossinn (I20 telur lifandi run)
        self.start = now
        self.lit_at = now
        self.phase = boss.phase
        self.phase_at = now
        self.killed = False
        self.ended = False


class SiegeDirector:
    def __init__(self, game):
        self.game = game
        self.records = {bid: BossRecord(bid) for bid in BOSSES}
        self._fight = None
        self._wait = 0                  # skref með yfirlag efst eða án runs
        self._hall_wait = SIEGE_HALL_STEPS

    # ── Í hverju skrefi (á undan inntaki botsins) ──
    def update(self, step=None):
        """Ein aðgerð stýringarinnar; skilar heiti hennar (eða None)."""
        game = self.game
        run = find_run(game)
        if run is None:
            self._fight = None
            self._wait += 1
            if self._wait < SIEGE_WAIT_STEPS:
                return None
            self._wait = 0
            game.stack.clear()
            game.start_run()
            return "new_run"
        top = game.stack.top
        if top is not run:
            self._wait += 1
            if self._wait < SIEGE_WAIT_STEPS:
                return "wait_overlay"
            self._wait = 0
            while game.stack.top is not run:
                game.stack.pop()
            return "close_overlay"
        self._wait = 0
        player = run.player
        if player is None or player.dead or run.floor is None:
            return None
        self._protect(player)
        boss = run.boss
        if run.ctx.boss_fight and boss is not None:
            return self._fight_step(run, boss)
        self._fight = None
        self._hall_wait += 1
        if self._hall_wait < SIEGE_HALL_STEPS:
            return None
        self._hall_wait = 0
        self._force_boss(run)                   # ── V34 ──
        return run.debug_boss_step()            # "stairs" eða "hall"

    # ── V34 ──
    def _force_boss(self, run):
        """V34: á hæð þar sem fleiri en einn Boss kemur til greina (upprunalegi og
        varabossar, world/boss_select.py) er sá þvingaður (ctx.forced_boss) sem sjaldnast
        hefur fengið umsátur; jafnt: röðin upprunalegi, svo varabossar. Einu sinni á hæð."""
        ctx = run.ctx
        floor = ctx.biome_index
        forced = getattr(ctx, "forced_boss", None)
        if isinstance(forced, dict) and floor in forced:
            return
        from ..world import boss_select
        cands = [b for b in [boss_select.original(floor)] + boss_select.alternates(floor)
                 if b in self.records]
        if len(cands) < 2:
            return
        pick = min(cands, key=lambda b: (self.records[b].fights, cands.index(b)))
        if not isinstance(forced, dict):
            forced = ctx.forced_boss = {}
        forced[floor] = pick

    @staticmethod
    def _protect(player):
        player.iframes_ms = max(player.iframes_ms, float(SIEGE_IFRAMES_MS))
        lantern = player.lantern
        if lantern.oil < SIEGE_MIN_OIL:
            lantern.gain(SIEGE_MIN_OIL - lantern.oil, "debug")

    @staticmethod
    def _light(run):
        for b in run.hall_braziers():
            if not b.lit:
                b.ignite()

    def _fight_step(self, run, boss):
        now = run.ctx.time_s
        rec = self.records.get(boss.boss_id)
        f = self._fight
        if f is None or f.boss_ref != id(boss):
            f = self._fight = _Fight(boss, now)
            if rec is not None:
                rec.fights += 1
            self._light(run)
        if boss.dead or not boss.alive:
            if not f.ended:
                f.ended = True
                if rec is not None and not f.killed:
                    rec.fell += 1
            return None
        if rec is None:
            return None
        if boss.phase > rec.max_phase:
            rec.max_phase = boss.phase
        pattern = boss.pattern
        if pattern is not None and pattern not in rec.patterns:
            rec.patterns.append(pattern)
        if boss.phase != f.phase:
            f.phase, f.phase_at = boss.phase, now
        elapsed = now - f.start
        if elapsed > rec.longest_s:
            rec.longest_s = elapsed
        if now - f.lit_at >= SIEGE_BRAZIER_S - 1e-9:
            f.lit_at = now
            self._light(run)
        if boss.phase < LAST_PHASE and now - f.phase_at >= SIEGE_PHASE_S - 1e-9:
            f.phase_at = now
            if self._force_phase(boss):
                rec.forced += 1
        if elapsed < SIEGE_MAX_S - 1e-9 and boss.phase >= LAST_PHASE and rec.missing():
            if self._hold(boss):
                rec.held += 1
        if elapsed >= SIEGE_MAX_S - 1e-9 and not f.killed:
            f.killed = True
            rec.killed += 1
            return run.debug_boss_step()        # "kill"
        return "siege"

    @staticmethod
    def _force_phase(boss):
        """HP á þröskuld næsta fasa + 1: næsta högg klárar fasaskiptin eftir venjulegu
        leiðinni. Skilar True ef HP lækkaði."""
        t2, t3 = boss.thresholds()
        target = (t2 if boss.phase <= 1 else t3) + 1
        if boss.hp <= target:
            return False
        boss.hp = target
        boss._emit("boss_hp", boss_id=boss.boss_id, hp=boss.hp, max_hp=boss.max_hp)
        return True

    @staticmethod
    def hold_floor(boss):
        """HP-gólf síðasta fasa: SIEGE_HOLD_FRAC af hámarki, minnst 1, aldrei yfir
        þröskuldi síðasta fasa (fasinn breytist ekki)."""
        _t2, t3 = boss.thresholds()
        return max(1, min(int(boss.max_hp * SIEGE_HOLD_FRAC), t3))

    @classmethod
    def _hold(cls, boss):
        """HP lyft í gólfið ef það er undir því; skilar True ef HP hækkaði."""
        floor_hp = cls.hold_floor(boss)
        if boss.hp >= floor_hp:
            return False
        boss.hp = floor_hp
        boss._emit("boss_hp", boss_id=boss.boss_id, hp=boss.hp, max_hp=boss.max_hp)
        return True

    # ── Skýrsla ───────────────────────────────────
    def report_lines(self):
        R = strings.SMOKE_REPORT
        lines = []
        for bid, rec in self.records.items():
            lines.append(R["siege_boss"].format(boss=bid, n=rec.max_phase,
                                                used=len(rec.patterns), total=rec.total))
            lines.append(R["siege_fall"].format(boss=bid, fights=rec.fights, fell=rec.fell,
                                                s=rec.longest_s))
            unused = rec.unused()
            if unused:
                lines.append(R["siege_unused"].format(boss=bid, names=", ".join(unused)))
        return lines


__all__ = ["BossRecord", "SIEGE_HOLD_FRAC", "SIEGE_MAX_S", "SIEGE_RANGE_PX",
           "SIEGE_RELEASE_MS", "SiegeBot", "SiegeDirector", "all_patterns", "fighting_boss"]
