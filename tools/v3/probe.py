"""M9-B: jafnvægismæling á 1. hæð með sjálfspilandi bot (mælitæki, EKKI hluti af leiknum).

Botinn spilar raunverulega leikinn (Game(headless=True), RunState, Atgeir, Hraunhellar)
í gegnum tilbúna pygame-atburði (WASD, mús, LMB/RMB, Bil, E, 1). Hann LES ástand
leiksins til að ákveða sig en breytir því ekki, nema `--immortal` (líf Sunnu sett í
hámark eftir hvert skref). Mælingar eru skráðar með hlustendum á EventBus og
umbúðum um lantern.gain/spend (kalla á upprunalegu föllin, breyta engu).

Keyrsla (úr verkefnismöppunni):
    .venv/Scripts/python build/balance/probe.py                 # 12 run, results.json
    .venv/Scripts/python build/balance/probe.py --single 101 greedy 1   # eitt run, JSON út
"""

import argparse
import heapq
import json
import math
import os
import random
import subprocess
import sys
import time

os.environ["SDL_VIDEODRIVER"] = "dummy"
os.environ["SDL_AUDIODRIVER"] = "dummy"
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, ROOT)

import pygame  # noqa: E402
from pygame.math import Vector2  # noqa: E402

from solhvorf.combat.collision import (circle_hits_wall, dist_point_segment,  # noqa: E402
                                       has_los, sector_hit)
from solhvorf.config import BOSSES, ENEMIES, FIXED_DT, PLAYER, SCALE, TILE, WEAPONS, WINDOW  # noqa: E402
from solhvorf.entities.props import Barrel, Brazier, Chest, RuneStone, Stairs  # noqa: E402
from solhvorf.game import Game  # noqa: E402
from solhvorf.states.run import RunState  # noqa: E402
from solhvorf.world.floor import T_CRACK  # noqa: E402

# ── Mannleg mörk botsins (aðeins botinn, ekki spilunin) ──
REACTION_S = 0.25           # forðun tekur gildi 250 ms eftir að telegraph birtist
REPLAN_S = 0.10             # markmið endurmetin mest á 100 ms fresti
OVERLAY_READ_S = 1.0        # tími til að lesa rúnaval áður en ýtt er á 1
MAX_THROWS = 4              # Atgeirsköst á hæðinni
BRAZIERS_MAX = 2            # eldstæði kveikt á hæðinni
STUCK_S = 20.0              # engin framvinda í 20 s leiktíma = fastur
MAX_GAME_S = 15 * 60        # hámark leiktíma á run
THRIFTY_OPEN_AT = 70        # thrifty: opnar tunnu aðeins við lýsi <= 70
THRIFTY_FETCH_AT = 40       # thrifty: sækir næstu óopnuðu tunnu undir 40
GREEDY_NEAR_TILES = 14      # greedy: tunna sem hefur sést og er innan 14 tiles leiðar
DANGER_MARGIN = 2.0         # px aukalega utan um hitbox Sunnu við forðun
INTERACT_PX = 12            # gengur svona nærri prop áður en E er ýtt
# Prófíllinn "human" (--profile human): ófullkominn maður
HUMAN_AIM_SIGMA_DEG = 20.0  # skekkja í miði sveiflu
HUMAN_OVERREACH_PX = 8.0    # sveiflar þótt óvinurinn sé allt að 8 px utan færis
HUMAN_BOSS_OPEN = ("recover", "idle")   # ræðst aðeins á Bossinn í refsiglugga og hléi
HUMAN_WALK_S, HUMAN_PAUSE_S = 1.0, 0.5  # hik í könnun: ganga × 1.5 (kafli 13)

SPEED = PLAYER["speed"]
PR = PLAYER["radius"]
ATG = WEAPONS["atgeir"]
SWING_RANGE = ATG["lmb"]["range"]
SWING_ARC = ATG["lmb"]["arc"]
THROW_RANGE = ATG["rmb"]["range"]
DIRS8 = [Vector2(math.cos(math.radians(a)), math.sin(math.radians(a))) for a in range(0, 360, 45)]
pygame.init()
KEY = {n: pygame.key.key_code(n) for n in ("w", "a", "s", "d", "e", "space", "1", "escape")}


# ── Hættusvæði sem botinn forðast ──────────────────
class Danger:
    def __init__(self, hits, t_left, label):
        self.hits = hits          # fall(pos) -> bool
        self.t_left = t_left      # s þar til formið verður virkt (0 = virkt núna)
        self.label = label


def seg_danger(p0, p1, half, t_left, label):
    p0, p1 = Vector2(p0), Vector2(p1)
    lim = half + PR + DANGER_MARGIN
    return Danger(lambda q: dist_point_segment(Vector2(q), p0, p1) <= lim, t_left, label)


class Probe:
    def __init__(self, seed, strategy, immortal, verbose=False, gate_dash=True, profile="spec",
                 door_pause=False, biome_index=1):
        self.seed = seed
        self.strategy = strategy
        self.immortal = immortal
        self.verbose = verbose
        self.rng = random.Random(seed * 7919 + (1 if strategy == "thrifty" else 0))
        self.game = Game(headless=True)
        self.game.stack.switch(RunState(self.game), seed=seed, weapon="atgeir",
                              biome_index=biome_index)
        self.run = self.game.stack.top
        self.frame = 0
        # inntak
        self.held = set()
        self.release_next = []
        self.mouse = (WINDOW[0] // 2, WINDOW[1] // 2)
        # ákvarðanir
        self.last_plan = -1.0
        self.mode = "start"
        self.goal = None             # Vector2 heims-px
        self.goal_obj = None
        self.target = None           # óvinur
        self.path = []
        self._dij_key = None
        self._dist = {}
        self._parent = {}
        self._fields = {}
        self.seen_attacks = {}       # id(form) -> fyrst séð (s)
        self.overlay_since = None
        self.braziers_lit = 0
        self.brazier_plan = []
        self.throws = 0
        self.known_barrels = set()
        self.jiggle_until = -1.0
        self.jiggle_dir = None
        self.visited = set()         # herbergi (index) sem hafa verið heimsótt
        self.gate_dash = gate_dash   # Dash inn í salinn (sjá skýrslu: hliðið festir Sunnu)
        self.human = profile == "human"
        self.door_pause = door_pause    # human: má hika í dyrum (sýnir hurðagildruna)
        self.aim_rng = random.Random(seed * 104729 + 17)
        # mælingar
        self.m = {
            "seed": seed, "strategy": strategy, "immortal": bool(immortal), "died": False,
            "aborted": None, "swings": 0, "swings_hit": 0, "boss_swings": 0,
            "boss_swings_hit": 0, "kills": 0, "kills_by_type": {}, "barrels_opened": 0,
            "barrels_floor": 0, "hall_barrels_spawned": 0, "hall_barrels_opened": 0,
            "braziers_lit": 0, "throws": 0, "hp_lost": 0, "hp_lost_by": {},
            "dashes": 0, "dodge_dashes": 0, "stolen": 0.0, "steals": 0, "refunds": 0,
            "min_oil": 100.0, "oil_at_hall": None, "oil_at_stairs": None,
            "time_real_s": None, "time_game_s": None, "boss_fight_s": None,
            "boss_fight_no_intro_s": None, "boss_hp_left": None,
            "combat_rooms": [], "elite_room_s": None, "stuck": [],
            "pickups_expired": {"oil": 0, "silver": 0, "heart": 0},
            "oil_pickups_spawned": 0, "reward_oil": 0, "still_frames": 0,
            "run_frames": 0, "daybreaks": 0, "gate_dash": False, "gate_dash_option": gate_dash,
            "trapped_in_gate": False, "profile": profile,
        }
        self.gain_req = {}
        self.gain_add = {}
        self.spend = {}
        self.boss_t0 = self.boss_t1 = None
        self.room_t0 = {}
        self.last_progress_t = 0.0
        self.anchor = None
        self.tracked_pickups = {}
        self.swing_phase_boss = False
        self._instrument()
        self.m["barrels_floor"] = len(self.run.floor.barrels)
        self.visited.add(self.run.floor.start_room.index)

    # ── Mælitæki ─────────────────────────────────
    def _instrument(self):
        bus = self.game.events
        lantern = self.run.player.lantern
        orig_gain, orig_spend = lantern.gain, lantern.spend

        def gain(amount, reason=""):
            added = orig_gain(amount, reason)
            self.gain_req[reason] = self.gain_req.get(reason, 0.0) + float(amount)
            self.gain_add[reason] = self.gain_add.get(reason, 0.0) + float(added)
            return added

        def spend(cost, reason="spend"):
            ok = orig_spend(cost, reason)
            if ok:
                self.spend[reason] = self.spend.get(reason, 0.0) + float(cost)
            return ok

        lantern.gain = gain
        lantern.spend = spend
        sub = lambda name, fn: bus.subscribe(name, fn, owner=self)  # noqa: E731
        sub("weapon_swing", self._ev_swing)
        sub("enemy_killed", self._ev_kill)
        sub("attack_used", self._ev_attack)
        sub("barrel_opened", self._ev_barrel)
        sub("doors_locked", self._ev_locked)
        sub("room_cleared", self._ev_cleared)
        sub("boss_started", self._ev_boss_started)
        sub("boss_defeated", self._ev_boss_defeated)
        sub("oil_stolen", self._ev_stolen)
        sub("brazier_changed", self._ev_brazier)
        sub("dash_used", self._ev_dash)
        sub("daybreak", self._ev_daybreak)
        sub("player_hit", self._ev_player_hit)

    @property
    def t(self):
        return self.frame * FIXED_DT

    def _progress(self):
        self.last_progress_t = self.run.ctx.time_s

    def _ev_swing(self, hit=False, **_):
        self.m["swings"] += 1
        self.m["swings_hit"] += int(bool(hit))
        if self.run.ctx.boss_fight:
            self.m["boss_swings"] += 1
            self.m["boss_swings_hit"] += int(bool(hit))

    def _ev_kill(self, enemy_id=None, elite=False, **_):
        if enemy_id in BOSSES or enemy_id == "skuggabaldur":
            return
        self.m["kills"] += 1
        k = enemy_id + ("*" if elite else "")
        self.m["kills_by_type"][k] = self.m["kills_by_type"].get(k, 0) + 1
        self._progress()

    def _ev_attack(self, slot=None, **_):
        if slot == "rmb":
            self.m["throws"] += 1

    def _ev_barrel(self, pos=None, **_):
        self.m["barrels_opened"] += 1
        hall = self.run.floor.boss_room
        if pos is not None and hall is not None and hall.contains_tile(*self.run.floor.tile_at(pos)):
            self.m["hall_barrels_opened"] += 1
        self._progress()

    def _ev_locked(self, index=None, **_):
        self.room_t0[index] = self.t

    def _ev_cleared(self, index=None, **_):
        t0 = self.room_t0.get(index)
        room = next(r for r in self.run.floor.rooms if r.index == index)
        dur = None if t0 is None else round(self.t - t0, 2)
        if room.type == "elite":
            self.m["elite_room_s"] = dur
        else:
            self.m["combat_rooms"].append(dur)
        self._progress()

    def _ev_boss_started(self, **_):
        self.boss_t0 = self.t
        self.m["oil_at_hall"] = round(self.run.player.lantern.oil, 2)

    def _ev_boss_defeated(self, **_):
        if self.boss_t0 is not None:
            self.m["boss_fight_s"] = round(self.t - self.boss_t0, 2)
        if self.boss_t1 is not None:
            self.m["boss_fight_no_intro_s"] = round(self.t - self.boss_t1, 2)
        self._progress()

    def _ev_stolen(self, amount=0.0, **_):
        self.m["steals"] += 1
        self.m["stolen"] += float(amount)

    def _ev_brazier(self, lit=False, **_):
        if lit:
            self.m["braziers_lit"] += 1

    def _ev_dash(self, **_):
        self.m["dashes"] += 1

    def _ev_player_hit(self, amount=0, source_id=None, **_):
        k = str(source_id)
        self.m["hp_lost_by"][k] = self.m["hp_lost_by"].get(k, 0) + int(amount)

    def _ev_daybreak(self, **_):
        self.m["daybreaks"] += 1

    # ── Inntak ───────────────────────────────────
    def _key(self, etype, code):
        return pygame.event.Event(etype, key=code, mod=0, unicode="", scancode=0)

    def _mouse_ev(self, etype, button):
        return pygame.event.Event(etype, pos=self.mouse, button=button)

    def _tap_key(self, out, name):
        code = KEY[name]
        out.append(self._key(pygame.KEYDOWN, code))
        self.release_next.append(("k", code))

    def _click(self, out, button):
        out.append(self._mouse_ev(pygame.MOUSEBUTTONDOWN, button))
        self.release_next.append(("m", button))

    def _set_moves(self, out, direction):
        want = set()
        if direction is not None:
            if direction.x > 0.3:
                want.add(KEY["d"])
            elif direction.x < -0.3:
                want.add(KEY["a"])
            if direction.y > 0.3:
                want.add(KEY["s"])
            elif direction.y < -0.3:
                want.add(KEY["w"])
        for code in sorted(self.held - want):
            out.append(self._key(pygame.KEYUP, code))
        for code in sorted(want - self.held):
            out.append(self._key(pygame.KEYDOWN, code))
        self.held = want

    def _aim(self, out, world):
        ox, oy = self.run.camera.offset()
        x = int(round((world[0] - ox) * SCALE))
        y = int(round((world[1] - oy) * SCALE))
        x = max(0, min(WINDOW[0] - 1, x))
        y = max(0, min(WINDOW[1] - 1, y))
        if (x, y) != self.mouse:
            self.mouse = (x, y)
            out.append(pygame.event.Event(pygame.MOUSEMOTION, pos=self.mouse, rel=(0, 0),
                                          buttons=(0, 0, 0)))

    # ── Kort og leiðir ───────────────────────────
    def _walkable(self, tx, ty):
        return not self.run.floor.is_wall(tx, ty)

    def _dijkstra(self):
        floor = self.run.floor
        start = floor.tile_at(self.run.player.pos)
        key = (start, frozenset(floor.blocked))
        if key == self._dij_key:
            return
        self._dij_key = key
        self._dist, self._parent = self._dijkstra_from(start)

    def _field(self, goal_tile):
        """Fjarlægðarsvið frá goal_tile (geymt eftir goal og lokuðum hliðum)."""
        key = (goal_tile, frozenset(self.run.floor.blocked))
        cache = self._fields
        if key in cache:
            return cache[key]
        if len(cache) > 12:
            cache.clear()
        cache[key] = self._dijkstra_from(goal_tile)[0]
        return cache[key]

    def _dijkstra_from(self, start):
        floor = self.run.floor
        dist = {start: 0.0}
        parent = {start: None}
        heap = [(0.0, start)]
        wall = floor.is_wall
        tiles = floor.tiles
        while heap:
            d, (x, y) = heapq.heappop(heap)
            if d > dist.get((x, y), 1e18):
                continue
            for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1), (1, 1), (1, -1), (-1, 1), (-1, -1)):
                nx, ny = x + dx, y + dy
                if wall(nx, ny):
                    continue
                if dx and dy and (wall(x + dx, y) or wall(x, y + dy)):
                    continue
                c = 1.4142 if dx and dy else 1.0
                if tiles[ny][nx] == T_CRACK:
                    c += 3.0
                if wall(nx + 1, ny) or wall(nx - 1, ny) or wall(nx, ny + 1) or wall(nx, ny - 1):
                    c += 0.25
                nd = d + c
                if nd < dist.get((nx, ny), 1e18):
                    dist[(nx, ny)] = nd
                    parent[(nx, ny)] = (x, y)
                    heapq.heappush(heap, (nd, (nx, ny)))
        return dist, parent

    def path_dist(self, pos):
        self._dijkstra()
        return self._dist.get(self.run.floor.tile_at(pos))

    def _path_to(self, pos):
        self._dijkstra()
        floor = self.run.floor
        goal = floor.tile_at(pos)
        if goal not in self._parent:
            best, bd = None, 1e18
            for (tx, ty) in self._parent:
                d = (tx - goal[0]) ** 2 + (ty - goal[1]) ** 2
                if d < bd:
                    best, bd = (tx, ty), d
            goal = best
        out = []
        node = goal
        while node is not None:
            out.append(node)
            node = self._parent[node]
        out.reverse()
        return [Vector2((tx + 0.5) * TILE, (ty + 0.5) * TILE) for tx, ty in out]

    def _clear(self, a, b, r=PR + 1.0):
        a, b = Vector2(a), Vector2(b)
        d = b - a
        n = max(1, int(d.length() / 3))
        wall = self.run.floor.is_wall
        tiles = self.run.floor.tiles
        for i in range(1, n + 1):
            q = a + d * (i / n)
            if circle_hits_wall(wall, q.x, q.y, r):
                return False
        return True

    def _potential(self, field, q):
        tx, ty = int(q[0] // TILE), int(q[1] // TILE)
        best = None
        for dx in (-1, 0, 1):
            for dy in (-1, 0, 1):
                n = (tx + dx, ty + dy)
                d = field.get(n)
                if d is None:
                    continue
                c = Vector2((n[0] + 0.5) * TILE, (n[1] + 0.5) * TILE)
                v = d + (Vector2(q) - c).length() / TILE
                if best is None or v < best:
                    best = v
        return 1e9 if best is None else best

    def _sim(self, dv, frames=6):
        from solhvorf.combat.collision import move_circle
        p = self.run.player
        return move_circle(self.run.floor.is_wall, p.pos, p.radius, dv * (SPEED * FIXED_DT * frames))[0]

    def _steer_path(self, final):
        """Stefna (af 8) sem lækkar fjarlægðarsviðið frá markinu mest (hermt skref)."""
        pos = self.run.player.pos
        final = Vector2(final)
        if (final - pos).length() < 2.0:
            return None
        floor = self.run.floor
        gt = floor.tile_at(final)
        if floor.is_wall(*gt):
            # markið er í vegg: næsta gólf-tile
            best = None
            for dx in (-1, 0, 1):
                for dy in (-1, 0, 1):
                    t = (gt[0] + dx, gt[1] + dy)
                    if not floor.is_wall(*t):
                        best = t
                        break
            gt = best or gt
        field = self._field(gt)
        if floor.tile_at(pos) == gt or ((final - pos).length() < 2 * TILE and self._clear(pos, final, PR)):
            return final - pos
        here = self._potential(field, pos)
        best, bv = None, here - 0.02
        for dv in DIRS8:
            q = self._sim(dv)
            v = self._potential(field, q)
            if self._crack(q):
                v += 0.15
            if v < bv:
                best, bv = dv, v
        if best is None:
            return final - pos
        return best * 1.0

    # ── Hættur ───────────────────────────────────
    def _dangers(self):
        run = self.run
        now = self.t
        out = []
        visible = run.visible
        tile_at = run.floor.tile_at
        seen_now = set()
        for a in run.collision.attacks:
            if a.damage <= 0 or a.phase == "done":
                continue
            k = id(a)
            seen_now.add(k)
            if k not in self.seen_attacks:
                if tile_at(a.pos) not in visible:
                    continue
                self.seen_attacks[k] = now
            if now - self.seen_attacks[k] < REACTION_S - 1e-9:
                continue
            tl = max(0.0, (a.telegraph_ms - a.time_ms) / 1000.0) if a.phase == "telegraph" else 0.0
            out.append(Danger(lambda q, a=a: a.shape_hits(q, PR + DANGER_MARGIN), tl, "attack"))
        boss = run.boss
        if boss is not None and not boss.dead:
            w = getattr(boss, "warning", None)
            if w is not None and boss.pattern == "charge":
                k = id(w)
                seen_now.add(k)
                self.seen_attacks.setdefault(k, now)
                if now - self.seen_attacks[k] >= REACTION_S - 1e-9:
                    tl = max(0.0, (w.telegraph_ms - w.time_ms) / 1000.0)
                    out.append(seg_danger(w.p0, w.p1, w.width / 2, tl, "charge_tele"))
            if boss.pattern == "charge" and boss.fsm.state == "active":
                far = boss._wall_point(boss.charge_dir)
                out.append(seg_danger(boss.pos, far, BOSSES["natttroll"]["patterns"]["charge"]["width"] / 2,
                                      0.0, "charge"))
        for e in run.enemies:
            if e.enemy_id != "utilegumadur" or not e.alive or e.dead:
                continue
            if e.fsm.state == "windup" and e.aim_locked and e.fsm.time_ms >= REACTION_S * 1000:
                if tile_at(e.pos) not in visible:
                    continue
                d = (run.player.pos - e.pos).length()
                tl = (e.cfg["windup_ms"] - e.fsm.time_ms) / 1000.0 + d / e.cfg["proj_speed"]
                out.append(seg_danger(e.pos, e.pos + e.aim_dir * e.cfg["proj_range"], 3.0,
                                      max(0.0, tl), "aim"))
        for p in run.projectiles.active:
            if not p.alive or p.owner != "enemy" or p.velocity.length_squared() <= 0:
                continue
            v = p.velocity.normalize()
            rem = max(0.0, p.max_range - p.traveled)
            d = (run.player.pos - p.pos).length()
            out.append(seg_danger(p.pos, p.pos + v * rem, p.radius, d / p.velocity.length(), "proj"))
        # gleyma formum sem eru horfin
        if len(self.seen_attacks) > 200:
            self.seen_attacks = {k: v for k, v in self.seen_attacks.items() if k in seen_now}
        return out

    def _in_danger(self, q, dangers):
        return any(d.hits(q) for d in dangers)

    def _dodge(self, dangers):
        """(stefna, dash) ef Sunna er í hættusvæði, annars None."""
        player = self.run.player
        pos = Vector2(player.pos)
        inside = [d for d in dangers if d.hits(pos)]
        if not inside:
            return None
        tmin = min(d.t_left for d in inside)
        best = None
        for dv in DIRS8:
            for s in range(4, 84, 4):
                c = pos + dv * s
                if not self._clear(pos, c, PR):
                    break
                if not self._in_danger(c, dangers):
                    pen = s + (6 if self._crack(c) else 0)
                    if best is None or pen < best[0]:
                        best = (pen, s, dv)
                    break
        if best is None:
            return (None, False)
        _, s, dv = best
        walk_time = s / SPEED
        if walk_time <= tmin - 0.02:
            return (dv, False)
        if player.can_dash():
            dash = None
            for dv2 in DIRS8:
                c = pos + dv2 * PLAYER["dash_distance"]
                if not self._clear(pos, c, PR):
                    continue
                if not self._in_danger(c, dangers):
                    pen = abs(math.degrees(math.atan2(dv2.cross(dv), dv2.dot(dv))))
                    if dash is None or pen < dash[0]:
                        dash = (pen, dv2)
            if dash is not None:
                return (dash[1], True)
        return (dv, False)

    def _crack(self, q):
        floor = self.run.floor
        tx, ty = floor.tile_at(q)
        return floor.in_bounds(tx, ty) and floor.tiles[ty][tx] == T_CRACK

    def _choose_dir(self, desired, dangers):
        """8 stefnur: næst ósk, ekki inn í hættu, helst ekki á sprungu."""
        if desired is None or desired.length() < 0.15:
            pos = self.run.player.pos
            if self._crack(pos):           # standa ekki kyrr á glóandi sprungu
                desired = Vector2(1, 0) if desired is None or desired.length() == 0 else desired
            else:
                return None
        pos = self.run.player.pos
        u = desired.normalize()
        best, bs = None, -1e9
        for dv in DIRS8:
            q = self._sim(dv, 4)
            prog = (q - pos).length() / (SPEED * FIXED_DT * 4)
            if prog < 0.3:
                s = -2.0
            else:
                s = (q - pos).normalize().dot(u) * prog
            ahead = pos + dv * (SPEED * 0.2)
            if dangers and self._in_danger(ahead, dangers) and not self._in_danger(pos, dangers):
                s -= 5.0
            if self._crack(pos + dv * 10) and not self._crack(pos):
                s -= 0.3
            if s > bs:
                best, bs = dv, s
        if bs < -1.0:
            return None
        return best

    # ── Óvinir ───────────────────────────────────
    def _targets(self):
        run = self.run
        out = []
        room = run.room
        for e in run.enemies:
            if not e.alive or getattr(e, "dead", False) or e is run.shadow:
                continue
            if room is not None and e is not run.boss:
                er = run.floor.room_at(e.pos)
                if er is not None and er is not room:
                    continue
            out.append(e)
        return out

    def _pick_target(self, targets):
        pos = self.run.player.pos
        best, bs = None, 1e18
        for e in targets:
            d = (e.pos - pos).length()
            score = d
            if e.enemy_id == "tilberi":
                score -= 40          # þjófurinn fyrst
            if e is self.target:
                score -= 15          # heldur sig við óvininn
            if score < bs:
                best, bs = e, score
        return best

    def _barrel_wanted(self, barrel=None):
        if self.strategy == "greedy":
            return True
        return self.run.player.lantern.oil <= THRIFTY_OPEN_AT

    def _swing_ok_angle(self, angle):
        """Thrifty: sveiflan má ekki brjóta tunnu sem hann vill ekki opna."""
        if self._barrel_wanted():
            return True
        pos = self.run.player.pos
        for prop in self.run.props:
            if isinstance(prop, Barrel) and prop.alive and \
                    sector_hit(pos, angle, SWING_ARC, SWING_RANGE, prop.pos, prop.radius):
                return False
        return True

    def _try_swing(self, out, targets):
        run = self.run
        player = run.player
        weapon = player.weapon
        if weapon.primary_cd_ms > 0 or player.state in ("dash", "hooked"):
            return False
        pos = player.pos
        wall = run.floor.is_wall
        cands = []
        for e in targets:
            if getattr(e, "invulnerable", False) and e is run.boss:
                continue
            d = (e.pos - pos).length()
            reach = SWING_RANGE + e.radius - 1.0 + (HUMAN_OVERREACH_PX if self.human else 0.0)
            if self.human and e is run.boss and e.fsm.state not in HUMAN_BOSS_OPEN:
                continue
            if d <= reach and has_los(wall, pos, e.pos):
                cands.append((d, e))
        if not cands:
            return False
        cands.sort(key=lambda x: x[0])
        e = cands[0][1]
        base = math.degrees(math.atan2(e.pos.y - pos.y, e.pos.x - pos.x))
        if self.human:
            base += self.aim_rng.gauss(0.0, HUMAN_AIM_SIGMA_DEG)
            if not self._swing_ok_angle(base):
                return False
            a = math.radians(base)
            self._aim(out, pos + Vector2(math.cos(a), math.sin(a)) * 20)
            self._click(out, 1)
            return True
        for off in (0, 25, -25, 45, -45):
            ang = base + off
            if not sector_hit(pos, ang, SWING_ARC, SWING_RANGE, e.pos, e.radius):
                continue
            if self._swing_ok_angle(ang):
                a = math.radians(ang)
                self._aim(out, pos + Vector2(math.cos(a), math.sin(a)) * 20)
                self._click(out, 1)
                return True
        return False

    def _try_throw(self, out, targets):
        run = self.run
        player = run.player
        weapon = player.weapon
        if self.throws >= MAX_THROWS or weapon.secondary_cd_ms > 0:
            return False
        if player.lantern.oil < weapon.special_cost() + 15:
            return False
        pos = player.pos
        wall = run.floor.is_wall
        for e in targets:
            if e is run.boss:
                continue
            d = (e.pos - pos).length()
            loot = e.enemy_id == "tilberi" and getattr(e, "has_loot", False)
            far_shooter = e.enemy_id == "utilegumadur" and 80 <= d
            if not (loot or far_shooter):
                continue
            if d > THROW_RANGE - 10 or not has_los(wall, pos, e.pos):
                continue
            lead = e.pos + (e.pos - getattr(e, "prev_pos", e.pos)) * (d / ATG["rmb"]["speed"]) / FIXED_DT
            self._aim(out, lead)
            self._click(out, 3)
            self.throws += 1
            return True
        return False

    # ── Markmið utan bardaga ─────────────────────
    def _room_goal_pos(self, room):
        floor = self.run.floor
        cx, cy = room.center_px()
        tiles = [(tx, ty) for tx, ty in room.interior_tiles() if not floor.is_wall(tx, ty)]
        tx, ty = min(tiles, key=lambda t: ((t[0] + 0.5) * TILE - cx) ** 2 + ((t[1] + 0.5) * TILE - cy) ** 2)
        return Vector2((tx + 0.5) * TILE, (ty + 0.5) * TILE)

    def _room_done(self, room):
        run = self.run
        if room.type in ("combat", "elite"):
            return room.state == "cleared"
        if room.type == "chest":
            return not any(isinstance(p, Chest) and p.alive and room.contains_tile(*run.floor.tile_at(p.pos))
                           for p in run.props)
        if room.type == "rune":
            return all(s.used for s in run.rune_stones if room.contains_tile(*run.floor.tile_at(s.pos)))
        if room.type == "merchant":
            return room.index in self.visited
        return True

    def _plan_explore(self):
        run = self.run
        floor = run.floor
        player = run.player
        pos = player.pos
        oil = player.lantern.oil
        hall = floor.boss_room
        cur = floor.room_at(pos)
        if cur is not None and cur.type == "merchant":
            if (Vector2(cur.center_px()) - pos).length() < 3 * TILE:
                self.visited.add(cur.index)
        # 1. pickups í herberginu
        picks = []
        for pk in run.pickups:
            if not pk.alive:
                continue
            same = cur is not None and cur.contains_tile(*floor.tile_at(pk.pos))
            d = self.path_dist(pk.pos)
            if d is None:
                continue
            if same or d <= 8:
                picks.append((d, pk))
        if picks:
            picks.sort(key=lambda x: x[0])
            return ("pickup", Vector2(picks[0][1].pos), picks[0][1])
        # 2. tunnur
        for b in run.barrels:
            if b.alive and floor.tile_at(b.pos) in floor.seen:
                self.known_barrels.add(b)
        self.known_barrels = {b for b in self.known_barrels if b.alive}
        cand = []
        for b in self.known_barrels:
            d = self.path_dist(b.pos)
            if d is None:
                continue
            if self.strategy == "greedy":
                if d <= GREEDY_NEAR_TILES:
                    cand.append((d, b))
            else:
                if oil < THRIFTY_FETCH_AT or (oil <= THRIFTY_OPEN_AT and d <= GREEDY_NEAR_TILES):
                    cand.append((d, b))
        if cand:
            cand.sort(key=lambda x: x[0])
            return ("barrel", Vector2(cand[0][1].pos), cand[0][1])
        # 3. stiginn eftir Bossinn
        stairs = run.stairs()
        if stairs is not None:
            return ("stairs", Vector2(stairs.pos), stairs)
        # 4. herbergi sem eftir eru
        todo = []
        for room in floor.rooms:
            if room.type in ("start", "boss") or self._room_done(room):
                continue
            if room.type == "chest":
                obj = next((p for p in run.props if isinstance(p, Chest) and p.alive
                            and room.contains_tile(*floor.tile_at(p.pos))), None)
                gp = Vector2(obj.pos) if obj else self._room_goal_pos(room)
            elif room.type == "rune":
                obj = next((s for s in run.rune_stones if not s.used
                            and room.contains_tile(*floor.tile_at(s.pos))), None)
                gp = Vector2(obj.pos) if obj else self._room_goal_pos(room)
            else:
                obj = room
                gp = self._room_goal_pos(room)
            d = self.path_dist(gp)
            if d is None:
                continue
            todo.append((d, room.type, gp, obj))
        if todo:
            todo.sort(key=lambda x: x[0])
            d, rtype, gp, obj = todo[0]
            return ("room:" + rtype, gp, obj)
        # 5. Boss-salurinn
        if hall is not None and run.hall_boss_id() is not None:
            entry = self._gate_entry()
            if entry is not None and self.gate_dash:
                return ("hall", entry["stage"], None)
            return ("hall", self._room_goal_pos(hall), hall)
        return ("idle", Vector2(pos), None)

    # ── Ein ákvörðun á ramma ─────────────────────
    def decide(self):
        out = []
        for kind, code in self.release_next:
            if kind == "k":
                out.append(self._key(pygame.KEYUP, code))
            else:
                out.append(self._mouse_ev(pygame.MOUSEBUTTONUP, code))
        self.release_next = []
        game, run = self.game, self.run
        top = game.stack.top
        if top is not run:
            self._set_moves(out, None)
            if self.overlay_since is None:
                self.overlay_since = self.t
            if self.t - self.overlay_since >= OVERLAY_READ_S:
                if hasattr(top, "offer") and hasattr(top, "choose"):
                    self._tap_key(out, "1")
                else:
                    self._tap_key(out, "escape")
                self.overlay_since = self.t + 0.5      # bíður áður en reynt er aftur
            return out
        self.overlay_since = None
        player = run.player
        if player.dead:
            self._set_moves(out, None)
            return out
        self.m["run_frames"] += 1
        pos = Vector2(player.pos)
        dangers = self._dangers()
        boss = run.boss
        in_fight = run.director.active or (run.ctx.boss_fight and boss is not None and not boss.dead)
        targets = self._targets() if in_fight or run.enemies else []

        # Endurmat markmiða á 100 ms fresti
        if self.t - self.last_plan >= REPLAN_S - 1e-9:
            self.last_plan = self.t
            if targets:
                self.target = self._pick_target(targets)
            else:
                self.target = None
            if run.ctx.boss_fight and boss is not None:
                self.mode = "boss"
                self._plan_boss()
            elif run.director.active:
                self.mode = "fight"
                self.goal = self._room_goal_pos(run.director.room) if run.director.room else pos
                self.goal_obj = None
                self.path = self._path_to(self.goal)
            else:
                self.mode, self.goal, self.goal_obj = self._plan_explore()
                self.path = self._path_to(self.goal)

        if self.verbose and self.frame % 60 == 0:
            print(f"t={self.t:6.1f} oil={player.lantern.oil:5.1f} mode={self.mode} pos=({pos.x:.0f},{pos.y:.0f}) "
                  f"goal={None if self.goal is None else (round(self.goal.x), round(self.goal.y))} "
                  f"obj={type(self.goal_obj).__name__} tgt={getattr(self.target, 'enemy_id', None)} "
                  f"boss={None if boss is None else (boss.fsm.state, boss.pattern, boss.hp)} hp={player.hp} "
                  f"dg={[d.label for d in dangers]} in={[d.label for d in dangers if d.hits(pos)]} "
                  f"tpos={None if self.target is None else (round(self.target.pos.x), round(self.target.pos.y), self.target.fsm.state)} "
                  f"wall={circle_hits_wall(run.floor.is_wall, pos.x, pos.y, PR)} keys={sorted(self.held)}", flush=True)
        # Fastur?
        if self.human and self.mode not in ("fight", "boss") and not dangers \
                and (self.t % (HUMAN_WALK_S + HUMAN_PAUSE_S)) >= HUMAN_WALK_S \
                and (self.door_pause or not self._near_gate()):
            self._set_moves(out, None)
            self.m["still_frames"] += 1
            return out
        if self.jiggle_until > self.t:
            self._set_moves(out, self.jiggle_dir)
            return out

        # Forðun gengur fyrir
        dodge = self._dodge(dangers)
        if dodge is not None:
            dv, dash = dodge
            self._set_moves(out, dv)
            if dash and dv is not None:
                self._tap_key(out, "space")
                self.m["dodge_dashes"] += 1
            if dv is None:
                self.m["still_frames"] += 1
            # má samt sveifla ef óvinur er innan færis
            if targets:
                self._try_swing(out, targets)
            return out

        # Inngangur í Boss-salinn með Dash (svo hliðið lokist ekki ofan á Sunnu)
        if self.mode == "hall" and self.gate_dash:
            entry = self._gate_entry()
            if entry is not None and self._hall_entry(out, entry):
                return out

        desired = None
        tgt = self.target if self.target is not None and self.target.alive and not self.target.dead else None
        if tgt is not None and self.mode in ("fight", "boss") and not (self.mode == "boss" and self.brazier_plan):
            desired = self._fight_vector(tgt, targets)
        elif self.goal is not None:
            desired = self._steer_path(self.goal)
            if desired is not None and self.goal_obj is not None and self.mode != "pickup":
                if (self.goal - pos).length() <= INTERACT_PX:
                    desired = None
        dv = self._choose_dir(desired, dangers)
        self._set_moves(out, dv)
        if dv is None:
            self.m["still_frames"] += 1

        # Árásir
        if targets:
            if not self._try_swing(out, targets):
                self._try_throw(out, targets)
            if tgt is not None and not self.release_next:
                self._aim(out, tgt.pos)
        # E: prop sem er markmið og næst
        self._maybe_interact(out)
        return out

    def _near_gate(self):
        """Innan 24 px frá dyra-tile með hurð/hliði (þar stoppar botinn ekki)."""
        pos = self.run.player.pos
        for g in self.run.props:
            if type(g).__name__ != "Gate":
                continue
            for tx, ty in g.tiles:
                if (Vector2((tx + 0.5) * TILE, (ty + 0.5) * TILE) - pos).length() < 24 + TILE / 2:
                    return True
        return False

    def _gate_entry(self):
        """Hlið salarins næst Sunnu: stefna inn, mörk (B) og biðstaða 40 px utan við."""
        run = self.run
        hall = run.floor.boss_room
        if hall is None or not run.boss_gates:
            return None
        best = None
        for gate in run.boss_gates:
            gx, gy = gate.tiles[0]
            for d in ((0, -1), (0, 1), (-1, 0), (1, 0)):
                if hall.contains_tile(gx + d[0], gy + d[1]):
                    break
            else:
                continue
            dvec = Vector2(d)
            c = Vector2(gate.pos)
            if d == (0, -1):
                B = gy * TILE
            elif d == (0, 1):
                B = (gy + 1) * TILE
            elif d == (-1, 0):
                B = gx * TILE
            else:
                B = (gx + 1) * TILE
            axis = 1 if d[0] == 0 else 0
            stage = Vector2(c)
            stage[axis] = B - dvec[axis] * 40
            pd = self.path_dist(stage)
            if pd is None:
                continue
            if best is None or pd < best[0]:
                best = (pd, {"dir": dvec, "axis": axis, "B": B, "stage": stage, "gate": gate})
        return None if best is None else best[1]

    def _hall_entry(self, out, entry):
        """True ef inngangurinn stýrir inntakinu í þessum ramma."""
        run = self.run
        player = run.player
        pos = player.pos
        axis, d, B = entry["axis"], entry["dir"], entry["B"]
        lat = 1 - axis
        along = (B - pos[axis]) * d[axis]          # > 0: utan við mörkin
        if abs(pos[lat] - entry["stage"][lat]) > 3 or not (6 < along <= 44):
            return False
        step = player.dash_speed * FIXED_DT
        n = math.floor(along / step) + 1          # fyrsta skref innan marka
        landing = along - n * step                # < 0: innan marka
        ok = n <= 9 and landing <= -(PR + 0.4)
        self._set_moves(out, d)
        if ok and player.can_dash():
            self._tap_key(out, "space")
            self.m["gate_dash"] = True
        elif along < 10:
            self._set_moves(out, -d)              # of nálægt: bakkar út í biðstöðuna
        return True

    def _fight_vector(self, e, targets):
        run = self.run
        pos = run.player.pos
        d_vec = e.pos - pos
        d = d_vec.length()
        if d < 1e-6:
            return Vector2(1, 0)
        wall = run.floor.is_wall
        if not has_los(wall, pos, e.pos) or d > 6 * TILE:
            self.path = self._path_to(e.pos)
            return self._steer_path(Vector2(e.pos))
        u = d_vec / d
        if e is run.boss:
            lo, hi = 30.0, 40.0
            if e.fsm.state == "recover":
                lo, hi = 26.0, 34.0
            elif self.human and e.fsm.state not in HUMAN_BOSS_OPEN:
                lo, hi = 70.0, 95.0
        elif e.enemy_id == "draugur":
            lo, hi = 22.0 + (e.radius - 6), 30.0 + (e.radius - 6)
        elif e.enemy_id == "tilberi":
            lo, hi = 10.0, 22.0
        else:
            lo, hi = 14.0, 26.0
        v = Vector2(0, 0)
        if d > hi:
            v += u * min(1.0, (d - hi) / 8 + 0.4)
        elif d < lo:
            v -= u * min(1.0, (lo - d) / 6 + 0.4)
        for o in targets:
            if o is e or o is run.boss:
                continue
            od = o.pos - pos
            L = od.length()
            if 0 < L < 22:
                v -= od / L * (22 - L) / 22
        if v.length() < 0.15:
            return None
        return v

    def _plan_boss(self):
        run = self.run
        floor = run.floor
        hall = floor.boss_room
        boss = run.boss
        pos = run.player.pos
        if not self.brazier_plan and self.braziers_lit == 0 and boss.fsm.state == "intro":
            hb = [b for b in run.hall_braziers() if not b.lit]
            hb.sort(key=lambda b: (b.pos - pos).length())
            self.brazier_plan = hb[:BRAZIERS_MAX]
            self.braziers_lit = -1          # áætlun gerð
        self.brazier_plan = [b for b in self.brazier_plan if not b.lit]
        if self.brazier_plan:
            b = self.brazier_plan[0]
            self.goal = Vector2(b.pos)
            self.goal_obj = b
            self.path = self._path_to(self.goal)
            return
        # tunna í salnum
        if self._barrel_wanted() and boss.fsm.state not in ("telegraph", "active"):
            for bar in run.barrels:
                if bar.alive and hall.contains_tile(*floor.tile_at(bar.pos)) \
                        and (bar.pos - pos).length() < 90:
                    self.goal = Vector2(bar.pos)
                    self.goal_obj = bar
                    self.path = self._path_to(self.goal)
                    self.target = None
                    return
        if boss.dead:
            self.target = None
            self.goal = Vector2(pos)
            self.goal_obj = None
            return
        self.goal = Vector2(boss.pos)
        self.goal_obj = None
        self.path = self._path_to(self.goal)

    def _maybe_interact(self, out):
        obj = self.goal_obj
        if obj is None or not hasattr(obj, "interact"):
            return
        run = self.run
        if isinstance(obj, Barrel) and not self._barrel_wanted():
            return
        if isinstance(obj, Brazier) and (obj.lit or self.m["braziers_lit"] >= BRAZIERS_MAX):
            return
        if (obj.pos - run.player.pos).length() > INTERACT_PX + 4:
            return
        if run._nearest_prop() is not obj:
            if isinstance(obj, Barrel) and run.player.weapon.primary_cd_ms <= 0:
                self._aim(out, obj.pos)        # E nær öðru prop (t.d. stiganum): sveifla á tunnuna
                self._click(out, 1)
            return
        if any(k == "k" and c == KEY["e"] for k, c in self.release_next):
            return
        self._tap_key(out, "e")

    # ── Keyrsla ──────────────────────────────────
    def _after_step(self, hp_before):
        run = self.run
        player = run.player
        self.frame += 1
        if player.hp < hp_before:
            self.m["hp_lost"] += hp_before - player.hp
        oil = player.lantern.oil
        if run.ctx.biome_index == 1:
            self.m["min_oil"] = min(self.m["min_oil"], oil)
        boss = run.boss
        if circle_hits_wall(run.floor.is_wall, player.pos.x, player.pos.y, player.radius):
            if not self.m["trapped_in_gate"]:
                self.m["trapped_in_gate"] = True
                self.m["trapped_at"] = {"t_game": round(run.ctx.time_s, 1),
                                        "pos": [round(player.pos.x, 1), round(player.pos.y, 1)],
                                        "mode": self.mode,
                                        "room": None if run.room is None else run.room.type}
        if boss is not None and self.boss_t1 is None and self.boss_t0 is not None \
                and boss.fsm.state != "intro":
            self.boss_t1 = self.t
        # pickups: runnu út eða teknir
        for pk in run.pickups:
            if id(pk) not in self.tracked_pickups:
                self.tracked_pickups[id(pk)] = pk
                if pk.kind == "oil":
                    self.m["oil_pickups_spawned"] += 1
                    for room in run.floor.rooms:
                        if Vector2(room.center_px()) == pk.pos and room.state == "cleared":
                            self.m["reward_oil"] += 1
        for k, pk in list(self.tracked_pickups.items()):
            if not pk.alive:
                if pk.life_ms <= 0:
                    self.m["pickups_expired"][pk.kind] += 1
                del self.tracked_pickups[k]
        # framvinda
        if self.anchor is None or (player.pos - self.anchor).length() > 2 * TILE:
            self.anchor = Vector2(player.pos)
            if not (run.director.active or run.ctx.boss_fight):
                self._progress()
        if run.director.active or run.ctx.boss_fight:
            # bardagi: framvinda = damage á óvinum
            dmg = run.ctx.damage_dealt
            if dmg != getattr(self, "_last_dmg", None):
                self._last_dmg = dmg
                self._progress()
        if run.ctx.time_s - self.last_progress_t > STUCK_S:
            info = {"t_game": round(run.ctx.time_s, 1), "tile": list(run.floor.tile_at(player.pos)),
                    "mode": self.mode, "goal": None if self.goal is None else [round(self.goal.x), round(self.goal.y)],
                    "room": None if run.room is None else [run.room.index, run.room.type],
                    "targets": len(self._targets())}
            self.m["stuck"].append(info)
            if self.verbose:
                print("STUCK", info, flush=True)
            self.jiggle_dir = self.rng.choice(DIRS8)
            self.jiggle_until = self.t + 1.0
            self._dij_key = None
            self._progress()
        if self.immortal and not player.dead:
            player.hp = player.max_hp        # eina leyfða breytingin á ástandi

    def play(self):
        run = self.run
        game = self.game
        last_oil = run.player.lantern.oil
        t_start = time.perf_counter()
        while True:
            if run.ctx.biome_index != 1:
                self.m["oil_at_stairs"] = round(last_oil, 2)
                self.m["time_real_s"] = round(self.t, 2)
                self.m["time_game_s"] = round(self._game_s_before, 2)
                break
            if run.player.dead or game.stack.top is None or not isinstance(game.stack.bottom if hasattr(game.stack, "bottom") else run, RunState):
                pass
            if run.player.dead:
                self.m["died"] = True
                self.m["time_real_s"] = round(self.t, 2)
                self.m["time_game_s"] = round(run.ctx.time_s, 2)
                self.m["died_where"] = self.mode
                if run.boss is not None:
                    self.m["boss_hp_left"] = run.boss.hp
                break
            if run.ctx.time_s > MAX_GAME_S:
                self.m["aborted"] = "max_time"
                self.m["time_real_s"] = round(self.t, 2)
                self.m["time_game_s"] = round(run.ctx.time_s, 2)
                break
            if len(self.m["stuck"]) > 12:
                self.m["aborted"] = "stuck"
                self.m["time_real_s"] = round(self.t, 2)
                self.m["time_game_s"] = round(run.ctx.time_s, 2)
                break
            last_oil = run.player.lantern.oil
            self._game_s_before = run.ctx.time_s
            events = self.decide()
            hp_before = run.player.hp
            game.step_frame(FIXED_DT, events)
            self._after_step(hp_before)
        self.m["wall_s"] = round(time.perf_counter() - t_start, 1)
        self._finish()
        return self.m

    def _finish(self):
        m = self.m
        m["min_oil"] = round(m["min_oil"], 2)
        m["stolen"] = round(m["stolen"], 2)
        add = {k: round(v, 2) for k, v in self.gain_add.items()}
        req = {k: round(v, 2) for k, v in self.gain_req.items()}
        sp = {k: round(v, 2) for k, v in self.spend.items()}
        end = m["oil_at_stairs"] if m["oil_at_stairs"] is not None else self.run.player.lantern.oil
        burn = 100.0 + sum(self.gain_add.values()) - sum(self.spend.values()) - end
        m["oil"] = {
            "start": 100.0, "gain_requested": req, "gain_added": add, "spent": sp,
            "wasted_at_max": round(sum(self.gain_req.values()) - sum(self.gain_add.values()), 2),
            "wasted_by": {k: round(req[k] - add.get(k, 0.0), 2) for k in req},
            "burn": round(burn, 2), "end": round(end, 2),
        }
        rooms = [x for x in m["combat_rooms"] if x is not None]
        m["combat_room_avg_s"] = round(sum(rooms) / len(rooms), 2) if rooms else None
        m["still_frac"] = round(m["still_frames"] / max(1, m["run_frames"]), 3)
        m["hit_rate"] = round(m["swings_hit"] / max(1, m["swings"]), 3)


def run_single(seed, strategy, immortal, verbose=False, gate_dash=True, profile="spec",
               door_pause=False):
    probe = Probe(seed, strategy, immortal, verbose=verbose, gate_dash=gate_dash, profile=profile,
                  door_pause=door_pause)
    m = probe.play()
    pygame.quit()
    return m


ROW_FMT = ("{seed:>4} {strategy:<7} {imm:<3} {died:<4} {t:>6} {tg:>6} {oil:>6} {minoil:>6} "
           "{hall:>6} {boss:>6} {bossni:>6} {hits:>7} {kills:>5} {barrels:>6} {waste:>5} "
           "{braz:>4} {thr:>3} {hp:>4} {room:>6} {elite:>6}")


def fmt_row(m):
    def f(v, nd=1):
        return "-" if v is None else (f"{v:.{nd}f}" if isinstance(v, float) else str(v))
    return ROW_FMT.format(
        seed=m["seed"], strategy=m["strategy"], imm="já" if m["immortal"] else "nei",
        died=("já" if m["died"] else ("ABRT" if m["aborted"] else "nei")),
        t=f(m["time_real_s"]), tg=f(m["time_game_s"]),
        oil=f(m["oil_at_stairs"]), minoil=f(m["min_oil"]), hall=f(m["oil_at_hall"]),
        boss=f(m["boss_fight_s"]), bossni=f(m["boss_fight_no_intro_s"]),
        hits=f"{m['swings_hit']}/{m['swings']}", kills=m["kills"],
        barrels=f"{m['barrels_opened']}/{m['barrels_floor']}+{m['hall_barrels_opened']}h",
        waste=f(m["oil"]["wasted_at_max"]), braz=m["braziers_lit"], thr=m["throws"],
        hp=m["hp_lost"], room=f(m["combat_room_avg_s"]), elite=f(m["elite_room_s"]))


HEADER = ROW_FMT.format(seed="seed", strategy="stefna", imm="imm", died="dó", t="t_s",
                        tg="tleik", oil="lýsi", minoil="lægst", hall="salur", boss="boss",
                        bossni="án_inn", hits="hitt/sv", kills="dráp", barrels="tunnur",
                        waste="spillt", braz="eld", thr="kst", hp="líf-", room="herb",
                        elite="elite")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--single", nargs=3, metavar=("SEED", "STRATEGY", "IMMORTAL"))
    ap.add_argument("--seeds", nargs="*", type=int, default=[101, 202, 303])
    ap.add_argument("--strategies", nargs="*", default=["greedy", "thrifty"])
    ap.add_argument("--immortal", choices=["yes", "no", "both"], default="both")
    ap.add_argument("--jobs", type=int, default=4)
    ap.add_argument("--out", default=os.path.join(ROOT, "build", "balance", "results.json"))
    ap.add_argument("--verbose", action="store_true")
    ap.add_argument("--profile", choices=["spec", "human"], default="spec")
    ap.add_argument("--door-pause", action="store_true", help="human: hikar líka í dyrum")
    ap.add_argument("--no-gate-dash", action="store_true",
                    help="gengur inn í salinn eins og maður (festist í hliðinu)")
    args = ap.parse_args()
    if args.single:
        seed, strat, imm = int(args.single[0]), args.single[1], args.single[2] in ("1", "yes", "true")
        m = run_single(seed, strat, imm, verbose=args.verbose, gate_dash=not args.no_gate_dash,
                       profile=args.profile, door_pause=args.door_pause)
        print("RESULT " + json.dumps(m, ensure_ascii=False))
        return 0
    imms = {"yes": [True], "no": [False], "both": [True, False]}[args.immortal]
    jobs = [(s, st, im) for im in imms for s in args.seeds for st in args.strategies]
    py = sys.executable
    results = []
    running = []
    queue = list(jobs)
    while queue or running:
        while queue and len(running) < args.jobs:
            s, st, im = queue.pop(0)
            cmd = [py, os.path.abspath(__file__), "--single", str(s), st, "1" if im else "0"]
            if args.no_gate_dash:
                cmd.append("--no-gate-dash")
            cmd += ["--profile", args.profile]
            if args.door_pause:
                cmd.append("--door-pause")
            p = subprocess.Popen(cmd, stdout=subprocess.PIPE,
                                 stderr=subprocess.PIPE, text=True, encoding="utf-8", cwd=ROOT)
            running.append(((s, st, im), p))
        time.sleep(0.5)
        for item in list(running):
            key, p = item
            if p.poll() is None:
                continue
            running.remove(item)
            out, err = p.communicate()
            line = next((ln for ln in out.splitlines() if ln.startswith("RESULT ")), None)
            if line is None:
                print("FAILED", key, err[-2000:], flush=True)
                results.append({"seed": key[0], "strategy": key[1], "immortal": key[2],
                                "error": err[-2000:]})
                continue
            results.append(json.loads(line[len("RESULT "):]))
            print("done", key, flush=True)
    order = {(s, st, im): i for i, (s, st, im) in enumerate(jobs)}
    results.sort(key=lambda m: order.get((m["seed"], m["strategy"], m["immortal"]), 0))
    with open(args.out, "w", encoding="utf-8") as fh:
        json.dump(results, fh, ensure_ascii=False, indent=1)
    print(HEADER)
    for m in results:
        if "error" in m:
            print(m["seed"], m["strategy"], m["immortal"], "VILLA")
        else:
            print(fmt_row(m))
    return 0


if __name__ == "__main__":
    sys.exit(main())
