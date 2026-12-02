"""ParticleSystem: agnir í emissive-laginu (kafli 16, „Particle-forskriftir“; kafli 24).

Geymsla er samsíða listar og teljari, ekki hlutir: mest POOLS["particles"]
agnir í einu og þegar fullt er nýjum ögnum sleppt. Agnir eru ferningar
teiknaðir með fill í emissive-laginu (BLEND_RGB_ADD), svo þær glóa í myrkri.
Birta fellur línulega í 0 yfir líftímann (í ADD-lagi jafngildir það að
liturinn dofni í svart).

Fjöldi, hraði, líftími og stærð koma úr PARTICLES í config.py; dreifing,
drag, ris/fall og sjálfgefinn litur úr töflunni í kafla 16 (PRESETS hér).
Eigið random.Random(seed): aldrei alþjóðlegt random.
"""

import math
import random

import pygame
from pygame.math import Vector2

from ..config import PARTICLES, POOLS

MS_PER_S = 1000.0
DEFAULT_DRAG = 2.5          # 1/s (kafli 16: „drag 2.5/s nema annað sé tekið fram“)
FULL_CIRCLE = 360.0
_RATE_EPS = 1e-9            # fleytitöluskekkja: 60 × (8 / 60) á að gefa 8, ekki 7

# ── Forskriftir úr kafla 16, ekki í config.py ──
# spread: keilubreidd í gráðum um `direction` (360 = allar áttir)
# direction: sjálfgefin miðja keilunnar (None = engin; x, y í heims-ásum, y niður)
# rise: lóðréttur hraði (px/s, neikvætt = upp) sem bætist við og dofnar ekki með drag
# colors: sjálfgefnir litir (valið af handahófi fyrir hverja ögn)
# waves / wave_ms: fjöldi bylgja og bil milli þeirra (boss_death)
# home: agnir stefna að `target` (pickup)
_WHITE = "#FFFFFF"
PRESETS = {
    "hit":        dict(spread=60, colors=(_WHITE,)),              # litur óvinar
    "crit":       dict(spread=360, colors=("#FFD166",)),
    "death":      dict(spread=360, colors=(_WHITE,)),             # litir sprite-sins
    "death_big":  dict(spread=360, colors=(_WHITE, "#FFD166")),   # sprite-litir og #FFD166
    "dash":       dict(spread=90, colors=("#FFC47C",)),           # aftur úr leikmanni
    "flare":      dict(spread=360, drag=5.0, colors=("#FFF0C8",)),
    "ember":      dict(spread=360, rise=-15.0, colors=("#FFC47C",)),
    "brazier":    dict(spread=360, rise=-10.0, colors=("#F08A3C",)),
    "hurt":       dict(spread=360, colors=("#D8413A",)),
    "ignite":     dict(spread=120, direction=(0, -1), colors=("#FFD166",)),
    "petrify":    dict(spread=120, direction=(0, 1), colors=("#B9BED0",)),
    "pickup":     dict(spread=60, home=True, colors=("#FFD166",)),
    "boss_death": dict(spread=360, waves=3, wave_ms=400, colors=(_WHITE,)),
    "ambient":    dict(spread=360, colors=(_WHITE,)),             # litur biome (kafli 13)
    # ── V46 ── átta nýjar forskriftir (tölurnar í content/packs/v46_feel.py; kveikjur
    # í addons/vfx.py). Rautt er ekki notað.
    "dust_step":  dict(spread=140, direction=(0, -1), drag=4.0,
                       colors=("#544C63",)),                      # litur gólfs biome
    "spark_wall": dict(spread=120, colors=("#FFD166", "#F4EFE2")),
    "snow_puff":  dict(spread=360, drag=3.0, rise=6.0, colors=("#F4EFE2", "#B9BED0")),
    "ash_puff":   dict(spread=360, drag=3.0, rise=-8.0, colors=("#555A6E", "#8B90A3")),
    "ecto":       dict(spread=360, rise=-10.0, colors=("#7FD3E8",)),
    "bone_chip":  dict(spread=360, rise=40.0, colors=("#F4EFE2", "#B9BED0")),
    "coin_burst": dict(spread=90, home=True, colors=("#FFD166",)),
    "heal":       dict(spread=360, rise=-24.0, colors=("#FFF1B8", "#F4EFE2")),
}


def _rgb(color):
    if isinstance(color, str):
        c = pygame.Color(color)
        return (c.r, c.g, c.b)
    return (int(color[0]), int(color[1]), int(color[2]))


def _palette(color):
    """Listi RGB-lita úr einum lit eða lista lita."""
    if color is None:
        return None
    if isinstance(color, str) or (len(color) in (3, 4) and isinstance(color[0], (int, float))):
        return [_rgb(color)]
    return [_rgb(c) for c in color]


def rate_of(preset):
    """Agnir á sekúndu fyrir samfellda forskrift („10/s“ -> 10.0)."""
    count = PARTICLES[preset]["count"]
    if isinstance(count, str):
        return float(count.split("/")[0])
    return float(count)


class ParticleSystem:
    def __init__(self, capacity=POOLS["particles"], seed=0):
        self.capacity = int(capacity)
        self.rng = random.Random(seed)
        self.x = []
        self.y = []
        self.vx = []
        self.vy = []
        self.life = []          # ms eftir
        self.max_life = []      # ms
        self.size = []
        self.color = []
        self.drag = []
        self.rise = []
        self.tx = []            # mark (pickup) eða None
        self.ty = []
        self.count = 0
        self.emitted = 0        # samtals agnir sem urðu til (líka þær sem eru dánar)
        self._acc = {}          # emit_rate: lykill -> brot sem safnast
        self._waves = []        # [ms eftir, kwargs] fyrir bylgjur sem bíða

    # ── Ný ögn ────────────────────────────────────
    def _spawn(self, x, y, vx, vy, life, size, color, drag, rise, tx, ty):
        if self.count >= self.capacity:
            return False
        self.x.append(x)
        self.y.append(y)
        self.vx.append(vx)
        self.vy.append(vy)
        self.life.append(life)
        self.max_life.append(life)
        self.size.append(size)
        self.color.append(color)
        self.drag.append(drag)
        self.rise.append(rise)
        self.tx.append(tx)
        self.ty.append(ty)
        self.count += 1
        self.emitted += 1
        return True

    def emit(self, preset, pos, color=None, direction=None, target=None, count=None,
             area=None, drift=None, accept=None):
        """Býr til agnir eftir forskrift. `area=(x, y, w, h)` dreifir upphafsstöðum
        um rétthyrning; `drift=(vx, vy)` er fastur hraði sem bætist við (ambient).
        `accept` (V12): fall (x, y) -> bool; ögn sem það hafnar verður ekki til, en
        slembitölur hennar eru dregnar eins (sama slembiröð með og án síunar)."""
        spec = PARTICLES[preset]
        form = PRESETS[preset]
        if count is None:
            count = spec["count"] if isinstance(spec["count"], int) else 1
        count = int(count)
        waves = form.get("waves", 1)
        if waves > 1 and count > 0:
            per = [count // waves + (1 if i < count % waves else 0) for i in range(waves)]
            args = dict(color=color, direction=direction, target=target, area=area, drift=drift,
                        accept=accept)
            self._emit_now(preset, pos, per[0], **args)
            for i in range(1, waves):
                self._waves.append([i * form["wave_ms"], dict(preset=preset, pos=tuple(pos),
                                                              count=per[i], **args)])
            return
        self._emit_now(preset, pos, count, color=color, direction=direction,
                       target=target, area=area, drift=drift, accept=accept)

    def _emit_now(self, preset, pos, count, color=None, direction=None, target=None,
                  area=None, drift=None, accept=None):
        if count <= 0 or self.count >= self.capacity:
            return
        spec = PARTICLES[preset]
        form = PRESETS[preset]
        rng = self.rng
        colors = _palette(color) or [_rgb(c) for c in form["colors"]]
        smin, smax = spec["speed"]
        lmin, lmax = spec["life_ms"]
        size = int(spec["size"])
        drag = float(form.get("drag", DEFAULT_DRAG))
        rise = float(form.get("rise", 0.0))
        dvx, dvy = (float(drift[0]), float(drift[1])) if drift is not None else (0.0, 0.0)
        spread = float(form["spread"])
        tx = ty = None
        if form.get("home") and target is not None:
            tx, ty = float(target[0]), float(target[1])
        base = direction if direction is not None else form.get("direction")
        px, py = float(pos[0]), float(pos[1])
        for _ in range(count):
            if area is not None:
                sx = area[0] + rng.random() * area[2]
                sy = area[1] + rng.random() * area[3]
            else:
                sx, sy = px, py
            if tx is not None:
                aim = Vector2(tx - sx, ty - sy)
                center = math.atan2(aim.y, aim.x) if aim.length_squared() > 0 else 0.0
                angle = center + math.radians((rng.random() - 0.5) * spread)
            elif spread >= FULL_CIRCLE or base is None:
                angle = rng.random() * 2 * math.pi
            else:
                center = math.atan2(base[1], base[0])
                angle = center + math.radians((rng.random() - 0.5) * spread)
            speed = smin + rng.random() * (smax - smin)
            life = lmin + rng.random() * (lmax - lmin)
            col = colors[0] if len(colors) == 1 else colors[rng.randrange(len(colors))]
            if accept is not None and not accept(sx, sy):
                continue                # V12: slembitölurnar dregnar, ögnin verður ekki til
            if not self._spawn(sx, sy, math.cos(angle) * speed + dvx,
                               math.sin(angle) * speed, life, size, col, drag,
                               rise + dvy, tx, ty):
                return

    def emit_rate(self, preset, pos, dt, color=None, area=None, key=None, drift=None,
                  accept=None):
        """Samfelld forskrift („10/s“): safnar brotum milli kalla.
        `key` skilur á milli uppsprettna með sömu forskrift (t.d. hvert eldstæði).
        `accept` (V12): sjá emit; hafnaðar agnir teljast með í tíðninni."""
        k = preset if key is None else key
        acc = self._acc.get(k, 0.0) + rate_of(preset) * dt
        n = int(acc + _RATE_EPS)
        self._acc[k] = max(0.0, acc - n)
        if n > 0:
            self._emit_now(preset, pos, n, color=color, area=area, drift=drift, accept=accept)

    # ── Uppfærsla ─────────────────────────────────
    def update(self, dt):
        """Óskalaður tími: agnir halda áfram í hit stop."""
        step_ms = dt * MS_PER_S
        if self._waves:
            due = []
            for w in self._waves:
                w[0] -= step_ms
                if w[0] <= 0:
                    due.append(w)
            if due:
                self._waves = [w for w in self._waves if w[0] > 0]
                for _, args in due:
                    a = dict(args)
                    self._emit_now(a.pop("preset"), a.pop("pos"), a.pop("count"), **a)
        n = self.count
        if n == 0:
            return
        xs, ys, vxs, vys = self.x, self.y, self.vx, self.vy
        life, drag, rise = self.life, self.drag, self.rise
        txs, tys = self.tx, self.ty
        i = 0
        while i < n:
            left = life[i] - step_ms
            if left <= 0:
                self._kill(i)
                n -= 1
                continue
            life[i] = left
            vx, vy = vxs[i], vys[i]
            tx = txs[i]
            if tx is not None:
                # Sogast að markinu: hraðinn snýst að því, stærðin helst.
                dx, dy = tx - xs[i], tys[i] - ys[i]
                d = math.hypot(dx, dy)
                sp = math.hypot(vx, vy)
                if d > 0:
                    vx, vy = dx / d * sp, dy / d * sp
            k = 1.0 - drag[i] * dt
            if k < 0:
                k = 0.0
            vx *= k
            vy *= k
            vxs[i] = vx
            vys[i] = vy
            xs[i] += vx * dt
            ys[i] += (vy + rise[i]) * dt
            i += 1

    def _kill(self, i):
        """Fjarlægir ögn i með því að færa síðustu ögnina í hennar stað."""
        last = self.count - 1
        for arr in (self.x, self.y, self.vx, self.vy, self.life, self.max_life,
                    self.size, self.color, self.drag, self.rise, self.tx, self.ty):
            arr[i] = arr[last]
            arr.pop()
        self.count = last

    def clear(self):
        for arr in (self.x, self.y, self.vx, self.vy, self.life, self.max_life,
                    self.size, self.color, self.drag, self.rise, self.tx, self.ty):
            arr.clear()
        self.count = 0
        self._acc.clear()
        self._waves.clear()

    # ── Teikning ──────────────────────────────────
    def draw(self, surf, cam):
        """Ferningar með fill; birta fellur línulega með líftímanum."""
        if self.count == 0:
            return
        ox, oy = cam[0], cam[1]
        w, h = surf.get_size()
        fill = surf.fill
        xs, ys, life, max_life = self.x, self.y, self.life, self.max_life
        sizes, colors = self.size, self.color
        for i in range(self.count):
            s = sizes[i]
            px = int(xs[i] - ox) - s // 2
            py = int(ys[i] - oy) - s // 2
            if px + s <= 0 or py + s <= 0 or px >= w or py >= h:
                continue
            f = life[i] / max_life[i]
            r, g, b = colors[i]
            # ── V46 ── klippt á flötinn (venjulegt pygame fyllir of stórt við neikvætt x/y)
            sw = s
            sh = s
            if px < 0:
                sw += px
                px = 0
            if py < 0:
                sh += py
                py = 0
            fill((int(r * f), int(g * f), int(b * f)), (px, py, sw, sh))
