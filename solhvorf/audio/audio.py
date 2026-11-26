"""AudioManager: spilar hljóðin og lykkjurnar (kafli 17 og 20).

Null-hamur (`enabled = False`): allar aðferðir gera ekkert og kasta aldrei;
leikurinn virkar nákvæmlega eins án hljóðs. Hann tekur við ef mixerinn fæst ekki
í réttu sniði eða ef pygame kastar villu við að búa til hljóð.

Rásir: 0 = drón, 1 = Boss-lag, 2–15 = hljóðbrellur. Tímamörkin (40 ms reglan,
fade) eru mæld með klukku AudioManager (`update(dt)`), ekki veggklukku.
"""

import pygame

from ..config import AUDIO, BOSSES
from . import sounds

MUSIC_CHANNEL = 0
BOSS_CHANNEL = 1
RESERVED_CHANNELS = 2
CROSSFADE_MS = 1000.0                # skipt milli dróna: út á fyrri helmingi, inn á seinni
MUSIC_FADE_MS = CROSSFADE_MS / 2
BOSS_FADE_OUT_MS = 1000.0            # Boss-lagið dofnar út þegar hann deyr
RUN_END_FADE_MS = 1000.0             # tónlist og Boss-lag dofna út í lok runs
MS_PER_S = 1000.0
GAIN_EPS = 1e-9
TIME_EPS_MS = 1e-6
MIXER_FORMAT = (AUDIO["sample_rate"], AUDIO["bits"], AUDIO["channels"])
SETTING_DEFAULTS = {"master_volume": 1.0, "sfx_volume": 1.0, "music_volume": 1.0,
                    "muted": False}

# Atburður á EventBus → hljóð. Sía: (lykill, gildi) sem gögn atburðarins verða að hafa.
EVENT_SOUNDS = (
    ("weapon_swing", None, "swing"),
    ("attack_used", ("slot", "rmb"), "throw"),
    ("brazier_changed", ("lit", False), "snuff"),
    ("pickup_taken", ("kind", "oil"), "oil"),
    ("barrel_opened", None, "oil"),
    ("pickup_taken", ("kind", "silver"), "silver"),
    ("chest_opened", None, "silver"),
    ("oil_low", None, "low_oil"),
    ("oil_stolen", None, "steal"),
    ("rune_taken", None, "rune"),
    ("doors_locked", None, "door_lock"),
    ("room_cleared", None, "room_clear"),
    ("projectile_exploded", None, "explosion"),
    ("boss_started", None, "boss_intro"),
    ("telegraph", None, "telegraph"),
    ("shadow_appeared", None, "shadow"),
    ("achievement_unlocked", None, "rune"),
)
RUN_END_SOUNDS = {"victory": "victory", "death": "game_over"}


def _biome_index(biome):
    """floor_entered(biome=…): index (1–3) eða id ("is")."""
    if isinstance(biome, int) and not isinstance(biome, bool):
        return biome
    try:
        from ..world.biome import Biome
        return Biome.get(biome).index
    except (KeyError, TypeError):
        return None


class AudioManager:
    def __init__(self, events=None, settings=None, enabled=True):
        self.enabled = bool(enabled)
        self.sounds = {}
        self.counts = {}
        self.music = None
        self.events = events
        self.clock_ms = 0.0
        self.last_channel = None
        self.settings = dict(SETTING_DEFAULTS)
        if settings:
            self.settings.update({k: settings[k] for k in SETTING_DEFAULTS if k in settings})
        self._plays = []                 # [(sound_id, channel, endar_ms)]
        self._last_play_ms = {}          # sound_id → klukka síðustu spilunar
        self._music_on = None            # lykkjan sem er á rás 0 núna
        self._music_gain = 0.0
        self._boss_on = False
        self._boss_gain = 0.0
        self._boss_target = 0.0
        self._boss_rate = 0.0            # gain per ms
        if self.enabled and events is not None:
            self._subscribe(events)

    # ── Null-hamur ────────────────────────────────
    def _disable(self):
        self.enabled = False
        self.sounds = {}
        self._plays = []
        self._music_on = None
        self._boss_on = False

    # ── Mixer og hleðsla ──────────────────────────
    def init(self):
        """Mixer í 22050 Hz, −16 bita, mono, buffer 512, 16 rásir; annars null-hamur."""
        if not self.enabled:
            return False
        try:
            mixer = pygame.mixer
            if mixer.get_init() != MIXER_FORMAT:
                mixer.quit()
                mixer.init(AUDIO["sample_rate"], AUDIO["bits"], AUDIO["channels"],
                           AUDIO["buffer"], allowedchanges=0)
            if mixer.get_init() != MIXER_FORMAT:
                self._disable()
                return False
            mixer.set_num_channels(AUDIO["mixer_channels"])
            mixer.set_reserved(RESERVED_CHANNELS)
        except Exception:
            self._disable()
            return False
        return True

    def load(self, sound_id, samples):
        if not self.enabled:
            return False
        try:
            self.sounds[sound_id] = pygame.mixer.Sound(buffer=samples)
        except Exception:
            self._disable()
            return False
        return True

    def load_all(self):
        if not self.enabled:
            return 0
        for sid in sounds.ALL_IDS:
            if not self.load(sid, sounds.build(sid)):
                return 0
        return len(self.sounds)

    # ── Styrkur ───────────────────────────────────
    def _sfx_volume(self):
        s = self.settings
        if s["muted"]:
            return 0.0
        return float(s["sfx_volume"]) * float(s["master_volume"])

    def _music_volume(self):
        s = self.settings
        if s["muted"]:
            return 0.0
        return float(s["music_volume"]) * float(s["master_volume"])

    def _refresh_volumes(self):
        try:
            mv = self._music_volume()
            pygame.mixer.Channel(MUSIC_CHANNEL).set_volume(mv * self._music_gain)
            pygame.mixer.Channel(BOSS_CHANNEL).set_volume(mv * self._boss_gain)
            sv = self._sfx_volume()
            for _, ch, _ in self._plays:
                ch.set_volume(sv)
        except Exception:
            self._disable()

    def apply_settings(self, settings):
        if not settings:
            return
        self.settings.update({k: settings[k] for k in SETTING_DEFAULTS if k in settings})
        if self.enabled:
            self._refresh_volumes()

    # ── Hljóðbrellur ──────────────────────────────
    def _active(self, sound_id, snd):
        now = self.clock_ms
        alive = []
        for entry in self._plays:
            _, ch, end = entry
            try:
                if end > now and ch.get_sound() is not None:
                    alive.append(entry)
            except Exception:
                pass
        self._plays = alive
        return sum(1 for sid, ch, _ in alive
                   if sid == sound_id and ch.get_sound() is snd)

    def play(self, sound_id):
        """True ef hljóðið fór af stað (null-hamur, óþekkt id, þaggað, takmörk: False)."""
        if not self.enabled:
            return False
        snd = self.sounds.get(sound_id)
        if snd is None or sound_id in sounds.LOOP_IDS:
            return False
        if self.settings["muted"]:
            return False
        volume = self._sfx_volume()
        last = self._last_play_ms.get(sound_id)
        if last is not None and self.clock_ms - last < AUDIO["retrigger_ms"] - TIME_EPS_MS:
            return False
        try:
            if self._active(sound_id, snd) >= AUDIO["max_same_sound"]:
                return False
            ch = pygame.mixer.find_channel(True)
            if ch is None:
                return False
            ch.play(snd)
            ch.set_volume(volume)
            length_ms = snd.get_length() * MS_PER_S
        except Exception:
            self._disable()
            return False
        self._plays.append((sound_id, ch, self.clock_ms + length_ms))
        self._last_play_ms[sound_id] = self.clock_ms
        self.last_channel = ch
        self.counts[sound_id] = self.counts.get(sound_id, 0) + 1
        return True

    # ── Tónlist ───────────────────────────────────
    def set_music(self, loop_id):
        """Lykkja á rás 0 (None = þögn); skipt með CROSSFADE_MS crossfade."""
        if not self.enabled or loop_id == self.music:
            return
        self.music = loop_id
        try:
            self._update_music(0.0)
            self._refresh_volumes()
        except Exception:
            self._disable()

    def _start_music(self):
        snd = self.sounds.get(self.music)
        if snd is None:
            return False
        pygame.mixer.Channel(MUSIC_CHANNEL).play(snd, loops=-1)
        self._music_on = self.music
        self._music_gain = 0.0
        return True

    def _update_music(self, ms):
        ch = pygame.mixer.Channel(MUSIC_CHANNEL)
        if self._music_on is not None and self._music_on != self.music:
            self._music_gain -= ms / MUSIC_FADE_MS
            if self._music_gain > GAIN_EPS:
                return
            ms = -self._music_gain * MUSIC_FADE_MS     # afgangurinn fer í fade inn
            self._music_gain = 0.0
            ch.stop()
            self._music_on = None
        if self._music_on is None:
            if self.music is None or not self._start_music():
                return
        if self._music_gain < 1.0:
            self._music_gain = min(1.0, self._music_gain + ms / MUSIC_FADE_MS)
            if self._music_gain > 1.0 - GAIN_EPS:
                self._music_gain = 1.0

    def set_boss_layer(self, on, fade_ms):
        """Boss-lagið á rás 1 dofnar inn (on) eða út á fade_ms."""
        if not self.enabled:
            return
        try:
            on = bool(on)
            fade_ms = max(0.0, float(fade_ms))
            if on and not self._boss_on:
                snd = self.sounds.get("boss_layer")
                if snd is None:
                    return
                pygame.mixer.Channel(BOSS_CHANNEL).play(snd, loops=-1)
                self._boss_on = True
                self._boss_gain = 0.0
            if not self._boss_on:
                return
            self._boss_target = 1.0 if on else 0.0
            self._boss_rate = (1.0 / fade_ms) if fade_ms > 0 else float("inf")
            self._update_boss(0.0)
            self._refresh_volumes()
        except Exception:
            self._disable()

    def _update_boss(self, ms):
        if not self._boss_on:
            return
        step = self._boss_rate * ms if self._boss_rate != float("inf") else 1.0
        if self._boss_rate == float("inf"):
            self._boss_gain = self._boss_target
        elif self._boss_gain < self._boss_target:
            self._boss_gain = min(self._boss_target, self._boss_gain + step)
        elif self._boss_gain > self._boss_target:
            self._boss_gain = max(self._boss_target, self._boss_gain - step)
        if abs(self._boss_gain - self._boss_target) < GAIN_EPS:
            self._boss_gain = self._boss_target
        if self._boss_target == 0.0 and self._boss_gain <= 0.0:
            pygame.mixer.Channel(BOSS_CHANNEL).stop()
            self._boss_on = False

    def update(self, dt):
        if not self.enabled:
            return
        ms = float(dt) * MS_PER_S
        self.clock_ms += ms
        try:
            self._update_music(ms)
            self._update_boss(ms)
            self._refresh_volumes()
        except Exception:
            self._disable()

    def stop(self):
        """Allt þagnar strax (lokun leiks, ný keyrsla)."""
        if not self.enabled:
            return
        self.music = None
        self._music_on = None
        self._music_gain = 0.0
        self._boss_on = False
        self._boss_gain = self._boss_target = 0.0
        self._plays = []
        try:
            pygame.mixer.stop()
        except Exception:
            self._disable()

    # ── Atburðir (kafli 20) ───────────────────────
    def _subscribe(self, bus):
        for event, cond, sound_id in EVENT_SOUNDS:
            bus.subscribe(event, self._event_handler(cond, sound_id), owner=self)
        bus.subscribe("boss_started", self._on_boss_started, owner=self)
        bus.subscribe("boss_defeated", self._on_boss_defeated, owner=self)
        bus.subscribe("floor_entered", self._on_floor_entered, owner=self)
        bus.subscribe("run_ended", self._on_run_ended, owner=self)

    def _event_handler(self, cond, sound_id):
        def handler(**data):
            if cond is not None and data.get(cond[0]) != cond[1]:
                return
            self.play(sound_id)
        return handler

    def _on_boss_started(self, boss_id=None, **_):
        cfg = BOSSES.get(boss_id)
        self.set_boss_layer(True, cfg["intro_ms"] if cfg else 0.0)

    def _on_boss_defeated(self, **_):
        self.set_boss_layer(False, BOSS_FADE_OUT_MS)

    def _on_floor_entered(self, biome=None, **_):
        loop_id = sounds.DRONES.get(_biome_index(biome))
        if loop_id is not None:
            self.set_music(loop_id)

    def _on_run_ended(self, result=None, **_):
        sound_id = RUN_END_SOUNDS.get(result)
        if sound_id is not None:
            self.play(sound_id)
        self.set_music(None)
        self.set_boss_layer(False, RUN_END_FADE_MS)
