"""AudioManager: spilar hljóðin og lykkjurnar (kafli 17 og 20).

Null-hamur (`enabled = False`): allar aðferðir gera ekkert og kasta aldrei;
leikurinn virkar nákvæmlega eins án hljóðs. Hann tekur við ef mixerinn fæst ekki
í réttu sniði eða ef pygame kastar villu við að búa til hljóð.

Rásir (v3 · V07, `policy.py`): 0 = drón, 1 = Boss-lag, 2–7 frátekið (tónlistarstofnar,
umhverfi, hjartsláttur), RESERVED_CHANNELS … n − 1 = hljóðbrellur. Brella fær rás
með `_pick_channel(forgangur)`, aldrei undir RESERVED_CHANNELS, svo drónið og
Boss-lagið verða aldrei klippt og fá aldrei styrk brellna. `update()` hreinsar
`_plays` í hverjum ramma og ræsir drónið og Boss-lagið aftur ef rásin þeirra þagnar.
Tímamörkin (retrigger, fade, endir brellu) eru mæld með klukku AudioManager
(`update(dt)`), ekki veggklukku.

Tónlist (v3 · V15, `music.py`): `self.player` (MusicPlayer, aðeins virkt hljóð) smíðar
lögin í bakgrunni og spilar stofnana á rásum 2–5; `set_track(id)` velur lag (`track`),
atburðirnir (floor_entered, doors_locked, room_cleared, boss_started, oil_changed,
oil_empty, boss_defeated, run_ended) velja ástand þess og `duck_pause(on)` lækkar alla
tónlist (stofna, drón og Boss-lag) í × PAUSE_GAIN. Stofnar fara aldrei gegnum `play()`.

Talning (v3 · V07): `requests[id]` (beðið), `counts[id]` (spilað) og
`dropped[id][ástæða]` (fellt; ástæður í DROP_REASONS), svo að fyrir hvert id gildir
beðið = spilað + fellt. Beiðni innan retrigger_ms er felld en hækkar styrk
eintaksins sem er í gangi (samlagning í sama ramma). `report_lines()` skilar einni
línu per id sem var beðið um.

v3 · V22 (hljóð fyrir það sem þegir, tilbrigði):
- Hljóð efnisskrárinnar (`content.REGISTRY.sound_events`: (atburður, sía) per id) bætast
  við `EVENT_SOUNDS` í `_subscribe`. `resolve(sound_id, **gögn)` velur afbrigði eftir
  gögnum atburðar (`SOUND_RESOLVERS`: vopn og combo, innsigli og hlið, Boss); án gagna
  kemur grunn-id. Atburður spilar áfram nákvæmlega eitt hljóð. `attack_used` ber ekki
  vopnið (gögn þess eru fest í prófum), svo vopn runsins (`run_started(weapon=)`) fer í
  `resolve` þegar atburðurinn nefnir ekkert vopn (`WEAPON_DEFAULT_SOUNDS`).
- Tilbrigði (`sounds.VARIANTS`) eru smíðuð í `load` og geymd í `variants[id]`, ekki sem
  ný id í `sounds`; `play` velur tilbrigði með eigin `random.Random(VARIANT_RNG_SEED)` og
  aldrei sama tvisvar í röð, og `sounds[id]` vísar þá á tilbrigðið sem spilaði síðast
  (fjöldi lykla breytist ekki). `counts`, `_plays` og `max_same` telja á grunn-id.
  Fótatak (`step`) hefur eitt sett per biome (síðasta `floor_entered`; baðstofan 1).
- `set_loop(rás, lykkja, fade_ms)`: lykkja á frátekinni rás, styrkur sfx × master × fade
  (V22: `heartbeat` á rás 7 meðan Sunna á eitt líf). `descend` við `floor_entered` frá
  annarri hæð runs (`_floors_in_run`, núllstillt við `run_started`).

v3 · V30 (tónlist II og stingers):
- Stingers (v30_stingers.py): `sting_sigur` og `sting_daudi` við `run_ended` (í stað
  `victory` og `game_over`), `sting_innsigli` við innsigli (í stað `seal`), `sting_afrek`
  við `achievement_unlocked` (í stað `rune`); `sting_run`, `sting_haed` og
  `sting_boss_<id>` eru seinkaðar spilanir í `_delayed` (klukka `update`): `sting_run`
  í næsta `update` eftir `run_started`, `sting_haed` STING_FLOOR_DELAY_MS eftir
  `floor_entered` á 2. hæð runs og síðar (á eftir `descend`), `sting_boss_<id>`
  `intro_ms` − STING_BOSS_LEAD_MS eftir `boss_started` svo það endi þegar bardaginn
  hefst. `_delayed` er hreinsað við `stop()`, `run_started` og `run_ended`.
- Boss-lag (music.BOSS_TRACKS): sé það tilbúið við `boss_started` dofnar lag hæðarinnar í
  `lok` meðan innkoman stendur og Boss-lagið fer af stað í fasa 1 þegar hún er búin
  (`intro_ms`); `boss_layer` fer þá ekki af stað og rás 1 er slagverki lagsins.
  Annars spilar `boss_layer` allan bardagann eins og í V15. `boss_phase` velur fasa.
- `dogun` hefst STING_SIGUR_MS eftir `run_ended` victory (þegar `sting_sigur` er búið).
- Forsmíði (music.FLOOR_PREFETCH): Boss hæðarinnar og næsta svæði við `floor_entered`.

v3 · V37 (raddir vera og Bossa, `voices.py`):
- `resolve` les líka `voices.VOICE_RESOLVERS`: `telegraph(source_id)` → `tg_<flokkur>` eða
  `tg_boss`, FEEL `enemy_die(enemy_id)` → `die_spirit` / `die_beast`, FEEL
  `boss_phase(boss_id="gryla")` → `cackle`. Án gagna (og vera án flokks) heldur grunn-id.
- Hlustendur: `enemy_alerted(enemy_id)` → `v_*` (`retrigger_ms` 5000 í uppskrift),
  `boss_attack(boss_id, pattern)` → árásarhljóð, `shadow_near(ms)` → `shadow_warn` (lýsi
  fæst, `oil_changed` > 0: það þagnar á SHADOW_WARN_STOP_MS, klukka `update`).
- `set_shadow(fjarlægð_px eða None)` (RunState í hverjum ramma): urrið `v_skuggabaldur` á
  rás 7 með styrk sfx × master × fade × `voices.growl_gain`; meðan það hljómar þegir
  `heartbeat` (sem fer aftur af stað ef Sunna á enn eitt líf þegar urrið hættir).

v3 · V45 (umhverfishljóð, ducking og staðsett hljóð; tölurnar í `policy.py`):
- Steríó: mixerinn fær AUDIO["channels"] (lesið við `init`, svo próf geta sett 2).
  `sounds.build` skilar áfram mono; `make_sound` víxlar sýnunum í tvær rásir þegar mixerinn
  er steríó (líka tilbrigði og stofnar tónlistar, `MusicPlayer._make_sound`).
- Umhverfi: lykkja svæðisins á rás 6 (policy.AMB_BY_BIOME eftir `floor_entered`,
  `amb_badstofa` eftir `set_track("badstofa")`, þögn í aðalvalmynd og á sigurskjá); skipt
  á AMB_SWITCH_MS (sú gamla út á helmingnum, sú nýja inn á hinum; ekkert spilar: þögn í
  fyrri helmingnum). `set_fire_distance(px eða None)` (RunState í hverjum ramma):
  snarkið (policy.FIRE_ID = amb_badstofa) á rás 8 með styrk policy.fire_gain. Umhverfið fylgir sfx × master, pásunni
  (× PAUSE_GAIN) og ducking.
- Ducking: hljóð í policy.DUCK_IDS (þegar `play` ræsir þau) lækka rásir 0–6 og 8 um
  DUCK_DB í lengd hljóðsins + DUCK_TAIL_MS, með DUCK_RAMP_MS rampi. Rás 7 fer ekki niður.
- Fókus: eftir `init` dofnar allt á FOCUS_FADE_MS eftir `pause()` áður en
  `pygame.mixer.pause()` er kallað, og kemur aftur á FOCUS_FADE_MS eftir `resume()`
  (`unpause()`). Án `init` (ekkert hljómar) gerist það strax eins og í V09.
- Staðsett hljóð: `set_listener(staða_Sunnu, miðja_myndavélar)` (RunState í hverjum
  ramma) og `play_at(id, pos)`, sem setur staðsetninguna og kallar `self.play(id)` (ein
  breyta, svo `_m9_record_play` sjái öll köll). Rásin fær (v × vinstri, v × hægri) úr
  policy.stereo_gains; `settings["mono"]` (og mono mixer) gefur vinstri == hægri.
  `_refresh_volumes` heldur (vinstri, hægri) hverrar staðsettrar rásar (`_pans`).
  Handföng atburða nota `play_at` þegar gögnin hafa `pos`; `set_shadow(fjarlægð, pos)`
  gefur urrinu á rás 7 pan.
"""

import random
from array import array

import pygame

from .. import content, strings
from ..config import AUDIO, BOSSES, LAMP
from ..core import pgcompat                  # X27: rásir með .id líka á upstream pygame
from . import policy, sounds, voices                                       # v3 · V37
from .music import BIOME_TRACKS, BOSS_TRACKS, PAUSE_GAIN, MusicPlayer      # v3 · V15
from .music import FLOOR_PREFETCH, LOK, VICTORY_TRACK                     # v3 · V30

MUSIC_CHANNEL = policy.DRONE_CHANNEL
BOSS_CHANNEL = policy.BOSS_CHANNEL
RESERVED_CHANNELS = policy.RESERVED_CHANNELS
AMBIENT_CHANNEL = policy.AMBIENT_CHANNEL            # v3 · V45
FIRE_CHANNEL = policy.FIRE_CHANNEL
AMB_CHANNELS = (AMBIENT_CHANNEL, FIRE_CHANNEL)
CROSSFADE_MS = 1000.0                # skipt milli dróna: út á fyrri helmingi, inn á seinni
MUSIC_FADE_MS = CROSSFADE_MS / 2
BOSS_FADE_OUT_MS = 1000.0            # Boss-lagið dofnar út þegar hann deyr
RUN_END_FADE_MS = 1000.0             # tónlist og Boss-lag dofna út í lok runs
MS_PER_S = 1000.0
GAIN_EPS = 1e-9
TIME_EPS_MS = 1e-6
MIXER_FORMAT = (AUDIO["sample_rate"], AUDIO["bits"], AUDIO["channels"])   # við innflutning
SETTING_DEFAULTS = {"master_volume": 1.0, "sfx_volume": 1.0, "music_volume": 1.0,
                    "muted": False, "mono": False}          # v3 · V45: mono (B10)


def mixer_format():
    """v3 · V45: snið mixersins eins og AUDIO segir NÚNA (próf geta sett channels = 2)."""
    return (AUDIO["sample_rate"], AUDIO["bits"], AUDIO["channels"])


def to_stereo(samples):
    """v3 · V45: mono array('h') → víxlað steríó (sama sýni í báðum rásum)."""
    if not isinstance(samples, array) or samples.typecode != "h":
        samples = array("h", samples)
    out = array("h", bytes(4 * len(samples)))
    out[0::2] = samples
    out[1::2] = samples
    return out


def _set_lr(ch, volume, pan):
    """v3 · V45: styrkur rásar × (vinstri, hægri); jafnt → eitt gildi (pan af)."""
    left, right = pan
    if left == right:
        ch.set_volume(volume * left)
    else:
        ch.set_volume(volume * left, volume * right)
DROP_REASONS = ("retrigger", "max_same", "priority", "muted")
# Snið línu í report_lines() þar til strings.SMOKE_REPORT["sound_line"] er komið inn
# (samsetning bylgju 1); sama texti.
SOUND_LINE = "hljóð {id}: beðið {asked}, spilað {played}, fellt {dropped}"

# Færsla í _plays: (id, rás, endar_ms, Sound, gain)
_ID, _CH, _END, _SND, _GAIN = range(5)

# ── V22 ── hlustendur, lykkjur á fráteknum rásum og tilbrigði
HEART_CHANNEL = policy.HEART_CHANNEL
HEARTBEAT_ID = "heartbeat"
HEARTBEAT_HP = 1                     # hjartsláttur meðan Sunna á eitt líf
HEARTBEAT_FADE_MS = 200.0
DESCEND_ID = "descend"
DESCEND_FROM_FLOOR = 2               # descend á annarri hæð runs og síðar
VARIANT_RNG_SEED = 1234              # val tilbrigða: eigin slembiröð (ekki run.rng)

# Atburður á EventBus → hljóð. Sía: (lykill, gildi) sem gögn atburðarins verða að hafa.
EVENT_SOUNDS = (
    ("weapon_swing", None, "swing"),
    ("attack_used", ("slot", "rmb"), "throw"),
    ("brazier_changed", ("lit", False), "snuff"),
    ("pickup_taken", ("kind", "oil"), "oil"),
    ("barrel_opened", None, "barrel"),        # v3 · V22 (var oil)
    ("pickup_taken", ("kind", "silver"), "silver"),
    ("chest_opened", None, "chest"),          # v3 · V22 (var silver)
    ("oil_low", None, "low_oil"),
    ("oil_stolen", None, "steal"),
    ("rune_taken", None, "rune"),
    ("doors_locked", None, "door_lock"),
    ("gates_closed", None, "gate_slam"),     # v3 · V07: hlið Boss-salar; V22: gate_slam
    ("room_cleared", None, "room_clear"),
    ("projectile_exploded", None, "explosion"),
    ("boss_started", None, "boss_intro"),
    ("telegraph", None, "telegraph"),
    ("shadow_appeared", None, "shadow"),
    ("achievement_unlocked", None, "sting_afrek"),     # v3 · V30 (var rune)
    # ── V10 ── svörun þegar eitthvað virkar ekki (V22: eigin hljóð)
    ("damage_blocked", None, "immune"),
    ("flare_denied", None, "ui_deny"),
    ("special_denied", None, "ui_deny"),
    ("brazier_denied", None, "ui_deny"),
)
RUN_END_SOUNDS = {"victory": "sting_sigur", "death": "sting_daudi"}   # v3 · V30

# ── V30 ── stingers og tónlist eftir atburðum
STING_RUN_ID = "sting_run"
STING_FLOOR_ID = "sting_haed"
STING_FLOOR_DELAY_MS = 700.0         # á eftir fótatakinu descend (V22)
STING_BOSS_PREFIX = "sting_boss_"
STING_BOSS_LEAD_MS = 2000.0          # stefið endar þegar bardaginn hefst (intro_ms)
STING_SIGUR_ID = "sting_sigur"
STING_SIGUR_MS = 4000.0              # lengd sting_sigur: dogun hefst þá
DELAY_PLAY, DELAY_TRACK, DELAY_BOSS = "play", "track", "boss"


# ── V22 ── val eftir gögnum atburðar: fall(gögn) → id eða None (grunn-id heldur)
SWING_BY_WEAPON = {"atgeir": "swing_atgeir", "stafur": "swing_stafur"}
SAX_THIRD = ("sax", 2, "swing_sax3")         # þriðja högg Sax (combo 0, 1, 2)
THROW_BY_WEAPON = {"sax": "knives", "slongva": "ember", "stafur": "lightbolt"}
# Hljóð sem fá vopn runsins (run_started) ef atburðurinn nefnir ekkert vopn.
WEAPON_DEFAULT_SOUNDS = frozenset(("swing", "throw"))


def _resolve_swing(data):
    weapon = data.get("weapon")
    if weapon == SAX_THIRD[0]:
        return SAX_THIRD[2] if data.get("combo") == SAX_THIRD[1] else None
    return SWING_BY_WEAPON.get(weapon)


def _resolve_throw(data):
    return THROW_BY_WEAPON.get(data.get("weapon"))


def _resolve_room_clear(data):
    if data.get("gate"):
        return "gate_open"
    if data.get("seal"):
        return "sting_innsigli"                  # v3 · V30 (var seal)
    return None


def _resolve_hit(data):
    return "hit_boss" if getattr(data.get("target"), "boss_id", None) else None


SOUND_RESOLVERS = {
    "swing": _resolve_swing,
    "throw": _resolve_throw,
    "room_clear": _resolve_room_clear,
    "hit": _resolve_hit,
}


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
        self.disabled_reason = None      # ── V18 ── None, "format" eða repr(exc) (villuskrá)
        self.sounds = {}
        self.counts = {}                 # id → spilað
        self.requests = {}               # id → beðið (v3 · V07)
        self.dropped = {}                # id → {ástæða: fjöldi} (v3 · V07)
        self.music = None
        self.events = events
        self.clock_ms = 0.0
        self.last_channel = None
        self.settings = dict(SETTING_DEFAULTS)
        if settings:
            self.settings.update({k: settings[k] for k in SETTING_DEFAULTS if k in settings})
        self._plays = []                 # [(sound_id, rás, endar_ms, Sound, gain)]
        self._last_play_ms = {}          # sound_id → klukka síðustu spilunar
        self._music_on = None            # lykkjan sem er á rás 0 núna
        self._music_gain = 0.0
        self._boss_on = False
        self._boss_gain = 0.0
        self._boss_target = 0.0
        self._boss_rate = 0.0            # gain per ms
        self._paused = False             # v3 · V09: pause() án resume() (fókus farinn)
        # v3 · V15: tónlist
        self.track = None                # lagið sem var valið (set_track), eða None
        self._duck = 1.0                 # duck_pause: × PAUSE_GAIN á alla tónlist
        # v3 · V22: tilbrigði, lykkjur á fráteknum rásum, hæðir runs og fótatak
        self.variants = {}               # id → [Sound, …] (ekki í sounds)
        self._variant_rng = random.Random(VARIANT_RNG_SEED)
        self._last_variant = {}          # id → síðasta tilbrigði (index)
        self._step_sets = {}             # biome → [Sound, …] fótataks
        self._step_biome = sounds.STEP_HUB_BIOME
        self._loops = {}                 # rás → {"id", "gain", "target", "rate", "on"}
        self._floors_in_run = 0
        self._run_weapon = None          # vopn runsins (run_started), fyrir resolve
        # v3 · V30: seinkaðar spilanir og Boss-lag sem bíður innkomunnar
        self._delayed = []               # [(klukka_ms, tegund, gildi)]
        self._boss_pending = None        # Boss-lag sem fer af stað eftir innkomu
        # v3 · V37: urr Skuggabaldurs, hjartsláttur sem bíður og brellur sem dofna út
        self._growl = None               # styrkur urrsins (voices.growl_gain) eða None
        self._heart_wanted = False       # Sunna á eitt líf (hp_changed)
        self._fade_out = {}              # id → (klukka_ms, lengd_ms): brella dofnar og þagnar
        # v3 · V45: steríó, staðsett hljóð, ducking, umhverfi og fókus
        self._inited = False             # init() tókst (fókus-fade aðeins þá)
        self._listener = None            # (x, y) Sunnu
        self._center = None              # (x, y) miðja myndavélarinnar
        self._next_pos = None            # staðsetning næsta play (play_at)
        self._pans = {}                  # rás.id → (vinstri, hægri) staðsettrar brellu
        self._duck_t0 = None             # klukka_ms: ducking hófst (rampurinn niður)
        self._duck_t1 = 0.0              # klukka_ms: ducking hættir (rampurinn upp)
        self._amb_want = None            # lykkja svæðisins sem á að hljóma (rás 6)
        self._amb_start_ms = None        # klukka_ms þegar hún fer af stað
        self._fire = None                # styrkur snarks á rás 8 (policy.fire_gain) eða None
        self._growl_pan = None           # (vinstri, hægri) urrsins á rás 7
        self._focus = 1.0                # fókus-fade (1 = allt heyrist)
        self._focus_target = 1.0
        self._mixer_paused = False       # pygame.mixer.pause() hefur verið kallað
        self.player = MusicPlayer(self) if self.enabled else None
        if self.enabled and events is not None:
            self._subscribe(events)

    # ── Null-hamur ────────────────────────────────
    def _disable(self, reason=None):
        if reason is not None and self.disabled_reason is None:     # ── V18 ── fyrsta ástæðan
            self.disabled_reason = reason
        self.enabled = False
        self.sounds = {}
        self.variants = {}               # v3 · V22
        self._step_sets = {}
        self._loops = {}
        self._plays = []
        self._music_on = None
        self._boss_on = False
        self._pans = {}                                # v3 · V45
        self._amb_want = self._amb_start_ms = None
        self._fire = None
        player, self.player = self.player, None        # v3 · V15
        if player is not None:
            try:
                player.stop()
            except Exception:
                pass

    # ── Mixer og hleðsla ──────────────────────────
    def init(self):
        """Mixer í 22050 Hz, −16 bita, AUDIO["channels"] rásir (V45: steríó), buffer 512,
        policy.mixer_channels() rásir og RESERVED_CHANNELS fráteknar; annars null-hamur."""
        if not self.enabled:
            return False
        try:
            mixer = pygame.mixer
            fmt = mixer_format()
            if mixer.get_init() != fmt:
                mixer.quit()
                mixer.init(AUDIO["sample_rate"], AUDIO["bits"], AUDIO["channels"],
                           AUDIO["buffer"], allowedchanges=0)
            if mixer.get_init() != fmt:
                self._disable("format")                 # ── V18 ──
                return False
            mixer.set_num_channels(policy.mixer_channels())
            mixer.set_reserved(RESERVED_CHANNELS)
        except Exception as exc:
            self._disable(repr(exc))                    # ── V18 ──
            return False
        self._inited = True                              # v3 · V45
        return True

    def make_sound(self, samples):
        """v3 · V45: pygame.mixer.Sound úr mono sýnum (array('h')); víxlað í steríó þegar
        mixerinn hefur tvær rásir. MusicPlayer notar þetta líka fyrir stofna."""
        if self._mixer_stereo():
            samples = to_stereo(samples)
        return pygame.mixer.Sound(buffer=samples)

    def release_build_cache(self):
        """v3 · V45 (minni): mono-sýnin í sounds._cache (og tilbrigðin) eru afrit af því sem
        er komið í mixerinn; BootState kallar þetta þegar öll hljóð eru hlaðin. Ekkert í
        leiknum les þau aftur (analysis, dump og próf smíða aftur ef þau þurfa)."""
        if self.enabled and self.sounds:
            sounds.clear_cache()

    @staticmethod
    def _mixer_stereo():
        """True ef mixerinn (eins og hann er núna) hefur tvær rásir eða fleiri."""
        fmt = pygame.mixer.get_init()
        return bool(fmt) and fmt[2] >= 2

    def load(self, sound_id, samples):
        """Hljóðið (og tilbrigði þess, V22) í mixerinn; villa → null-hamur."""
        if not self.enabled:
            return False
        try:
            self.sounds[sound_id] = self.make_sound(samples)
            self._load_variants(sound_id)
        except Exception as exc:
            self._disable(repr(exc))                    # ── V18 ──
            return False
        return True

    def _load_variants(self, sound_id):
        """v3 · V22: tilbrigðin (sounds.build_variants) í variants[sound_id]; fótatak fær
        eitt sett per biome (STEP_LP_HZ) og variants["step"] er sett biome sem gildir."""
        if not sounds.variant_count(sound_id):
            return
        make = self.make_sound                           # v3 · V45: steríó
        if sound_id == sounds.STEP_ID:
            self._step_sets = {b: [make(s) for s in sounds.build_variants(sound_id, b)]
                               for b in sounds.STEP_LP_HZ}
            self._apply_step_biome()
            return
        self.variants[sound_id] = [make(s) for s in sounds.build_variants(sound_id)]

    def _apply_step_biome(self):
        sets = self._step_sets
        chosen = sets.get(self._step_biome) or sets.get(sounds.STEP_HUB_BIOME)
        if chosen:
            self.variants[sounds.STEP_ID] = chosen

    def _set_step_biome(self, index):
        """Fótatak hæðarinnar (index biome 1–3; annað: baðstofan, STEP_HUB_BIOME)."""
        if index not in sounds.STEP_LP_HZ:
            index = sounds.STEP_HUB_BIOME
        self._step_biome = index
        self._apply_step_biome()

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
        """Drón og Boss-lag: music × master × fade × pása. Stofnar tónlistar (V15):
        music × master × gain stofnsins × pása. Brellur: sfx × master × gain færslunnar,
        mest 1,0; rás undir RESERVED_CHANNELS fær aldrei styrk brellu."""
        try:
            duck = self._duck_gain()                         # v3 · V45: ducking …
            focus = self._focus                              # … og fókus-fade
            mv = self._music_volume() * self._duck * duck * focus
            pygame.mixer.Channel(MUSIC_CHANNEL).set_volume(mv * self._music_gain)
            if self.player is None or not self.player.owns_perc_channel():   # V30
                pygame.mixer.Channel(BOSS_CHANNEL).set_volume(mv * self._boss_gain)
            if self.player is not None:
                self.player.refresh_volumes(mv)
            sv = self._sfx_volume() * focus
            top = policy.MAX_CHANNEL_VOLUME
            fades = self._fade_out
            pans = self._pans
            for entry in self._plays:
                ch = entry[_CH]
                cid = ch.id
                if cid < RESERVED_CHANNELS:
                    continue
                g = entry[_GAIN]
                if fades and entry[_ID] in fades:               # v3 · V37
                    g *= self._fade_gain(entry[_ID])
                pan = pans.get(cid) if pans else None           # v3 · V45
                if pan is None:
                    ch.set_volume(min(top, sv * g))
                else:
                    _set_lr(ch, min(top, sv * g), pan)
            amb = self._duck * duck                          # V45: pása og ducking
            for ch_id, loop in self._loops.items():          # v3 · V22: sfx × master × fade
                if loop["on"]:                               # V37: × scale (urrið)
                    v = min(top, sv * loop["gain"] * loop.get("scale", 1.0))
                    if ch_id in AMB_CHANNELS:
                        v *= amb
                    pan = loop.get("pan")
                    if pan is None:
                        pygame.mixer.Channel(ch_id).set_volume(v)
                    else:
                        _set_lr(pygame.mixer.Channel(ch_id), v, pan)
        except Exception:
            self._disable()

    def apply_settings(self, settings):
        if not settings:
            return
        self.settings.update({k: settings[k] for k in SETTING_DEFAULTS if k in settings})
        if self.enabled:
            self._refresh_volumes()

    # ── Hljóðbrellur ──────────────────────────────
    def _clean_plays(self):
        """Færsla fer þegar tími hennar er liðinn, rásin er laus eða rásin spilar
        annað hljóð."""
        now = self.clock_ms
        self._plays = [e for e in self._plays
                       if e[_END] > now and e[_CH].get_busy() and e[_CH].get_sound() is e[_SND]]

    def _active(self, sound_id):
        return sum(1 for e in self._plays if e[_ID] == sound_id)

    def _drop(self, sound_id, reason):
        per = self.dropped.setdefault(sound_id, {})
        per[reason] = per.get(reason, 0) + 1

    def _pick_channel(self, priority):
        """Rás fyrir brellu með forgang `priority`, eða None (hljóðinu sleppt).

        1. Fyrsta lausa rás á bilinu RESERVED_CHANNELS … n − 1.
        2. Annars rás á því bili sem spilar brellu sem leiktíminn telur lokið (færslan
           er farin úr _plays; gerist þegar leiktími líður hraðar en rauntími).
        3. Annars stolið frá brellunni með lægstan forgang, elstu fyrst (færslan fer
           úr _plays), ef sá forgangur er ekki hærri en `priority`.
        Rás undir RESERVED_CHANNELS er aldrei valin."""
        mixer = pygame.mixer
        n = mixer.get_num_channels()
        tracked = {e[_CH].id for e in self._plays}
        spare = None
        for i in range(RESERVED_CHANNELS, n):
            ch = pgcompat.channel(i)           # X27: mixer.Channel(i) á pygame-ce
            if not ch.get_busy():
                return ch
            if spare is None and i not in tracked:
                spare = ch
        if spare is not None:
            return spare
        victim = None
        victim_p = None
        for idx, entry in enumerate(self._plays):       # elsta fyrst
            if entry[_CH].id < RESERVED_CHANNELS:
                continue
            p = policy.priority_of(entry[_ID])
            if victim is None or p < victim_p:
                victim, victim_p = idx, p
        if victim is None or victim_p > priority:
            return None
        return self._plays.pop(victim)[_CH]

    def _boost(self, sound_id):
        """Samlagning í sama ramma: eintakið sem er í gangi (það nýjasta) hækkar um
        BOOST_STEP_DB, mest BOOST_MAX_DB; styrkur rásar aldrei yfir 1,0."""
        for idx in range(len(self._plays) - 1, -1, -1):
            entry = self._plays[idx]
            if entry[_ID] != sound_id:
                continue
            sid, ch, end, snd, gain = entry
            if not ch.get_busy() or ch.get_sound() is not snd:
                return
            gain = min(policy.BOOST_MAX_GAIN, gain * policy.BOOST_STEP_GAIN)
            self._plays[idx] = (sid, ch, end, snd, gain)
            v = min(policy.MAX_CHANNEL_VOLUME, self._sfx_volume() * self._focus * gain)
            pan = self._pans.get(ch.id)                  # v3 · V45
            if pan is None:
                ch.set_volume(v)
            else:
                _set_lr(ch, v, pan)
            return

    def play(self, sound_id):
        """True ef hljóðið fór af stað (null-hamur, óþekkt id, þaggað, takmörk: False).

        Hver beiðni um þekkta brellu er talin í requests; sú sem fer ekki af stað er
        talin í dropped eftir ástæðu. V22: hljóð með tilbrigði spilar eitt þeirra
        (_pick_variant) og sounds[sound_id] vísar á það."""
        pos, self._next_pos = self._next_pos, None      # v3 · V45: play_at
        if not self.enabled:
            return False
        snd = self.sounds.get(sound_id)
        if snd is None or sounds.is_loop(sound_id):
            return False
        self.requests[sound_id] = self.requests.get(sound_id, 0) + 1
        # Samsetning bylgju 2 (ákvörðun aðallotu, V09): meðan pause() gildir fer ekkert
        # nýtt hljóð af stað; beiðnin er talin eins og þögguð.
        if self.settings["muted"] or self._paused:
            self._drop(sound_id, "muted")
            return False
        retrigger_ms, max_same = policy.limits_of(sound_id)
        try:
            last = self._last_play_ms.get(sound_id)
            if last is not None and self.clock_ms - last < retrigger_ms - TIME_EPS_MS:
                self._boost(sound_id)
                self._drop(sound_id, "retrigger")
                return False
            self._clean_plays()
            if self._active(sound_id) >= max_same:
                self._drop(sound_id, "max_same")
                return False
            ch = self._pick_channel(policy.priority_of(sound_id))
            if ch is None:
                self._drop(sound_id, "priority")
                return False
            cid = ch.id
            self._plays = [e for e in self._plays if e[_CH].id != cid]
            snd = self._pick_variant(sound_id, snd)          # v3 · V22
            v = min(policy.MAX_CHANNEL_VOLUME, self._sfx_volume() * self._focus)
            pan = self._pan_for(pos)                         # v3 · V45
            ch.set_volume(v)
            ch.play(snd)
            if pan is None:
                self._pans.pop(cid, None)
            else:
                self._pans[cid] = pan
                _set_lr(ch, v, pan)              # eftir play: SDL hreinsar pan við nýja spilun
            length_ms = snd.get_length() * MS_PER_S
        except Exception:
            self._disable()
            return False
        self._plays.append((sound_id, ch, self.clock_ms + length_ms, snd, 1.0))
        if sound_id in policy.DUCK_IDS:                  # v3 · V45: ducking
            self._start_duck(length_ms)
        self._fade_out.pop(sound_id, None)               # v3 · V37
        self._last_play_ms[sound_id] = self.clock_ms
        self.last_channel = ch
        self.counts[sound_id] = self.counts.get(sound_id, 0) + 1
        return True

    def _pick_variant(self, sound_id, snd):
        """v3 · V22: tilbrigði úr variants[sound_id] (eigin slembiröð, aldrei sama og
        síðast); sounds[sound_id] vísar á það. Án tilbrigða: snd óbreytt."""
        options = self.variants.get(sound_id)
        if not options:
            return snd
        n = len(options)
        last = self._last_variant.get(sound_id)
        if last is None or not 0 <= last < n or n == 1:
            k = self._variant_rng.randrange(n)
        else:
            k = self._variant_rng.randrange(n - 1)
            if k >= last:
                k += 1
        self._last_variant[sound_id] = k
        chosen = options[k]
        self.sounds[sound_id] = chosen
        return chosen

    # ── Staðsett hljóð (v3 · V45, B8) ─────────────
    def play_at(self, sound_id, pos):
        """Eins og play(sound_id), með staðsetningu `pos` (x, y í heiminum): styrkur eftir
        fjarlægð frá hlustandanum og pan eftir miðju myndavélarinnar. Kallar self.play,
        svo play haldi einni breytu. pos None: play."""
        if pos is None:
            return self.play(sound_id)
        self._next_pos = pos
        try:
            return self.play(sound_id)
        finally:
            self._next_pos = None

    def set_listener(self, pos, center=None):
        """Hlustandinn: staða Sunnu og miðja myndavélarinnar (RunState í hverjum ramma);
        None: enginn (play_at spilar þá án staðsetningar)."""
        if pos is None:
            self._listener = self._center = None
            return
        self._listener = (float(pos[0]), float(pos[1]))
        c = pos if center is None else center
        self._center = (float(c[0]), float(c[1]))

    def _pan_for(self, pos):
        """(vinstri, hægri) fyrir hljóð á `pos`, eða None (ekkert pos eða enginn
        hlustandi). mono-stillingin og mono mixer: vinstri == hægri."""
        if pos is None or self._listener is None:
            return None
        mono = bool(self.settings.get("mono")) or not self._mixer_stereo()
        return policy.stereo_gains(pos, self._listener, self._center, mono)

    def channel_pan(self, channel):
        """(vinstri, hægri) margfaldarar staðsettrar brellu á rásinni (rás eða númer),
        eða None (próf og mælingar)."""
        cid = channel if isinstance(channel, int) else channel.id
        return self._pans.get(cid)

    # ── Ducking (v3 · V45) ────────────────────────
    def _duck_level(self, now):
        """Hlutfall dúkkunar (0 = ekkert, 1 = fullt DUCK_DB) á klukku `now`."""
        t0 = self._duck_t0
        if t0 is None:
            return 0.0
        ramp = policy.DUCK_RAMP_MS
        if now <= self._duck_t1:
            return min(1.0, max(0.0, (now - t0) / ramp))
        return max(0.0, 1.0 - (now - self._duck_t1) / ramp)

    def _duck_gain(self):
        f = self._duck_level(self.clock_ms)
        if f <= 0.0 and self._duck_t0 is not None and self.clock_ms > self._duck_t1:
            self._duck_t0 = None
        return 1.0 - (1.0 - policy.DUCK_GAIN) * f

    def _start_duck(self, length_ms):
        """Tónlist og umhverfi lækka um DUCK_DB í length_ms + DUCK_TAIL_MS; rampurinn
        heldur áfram frá núverandi stöðu ef dúkkun er þegar í gangi."""
        now = self.clock_ms
        end = now + float(length_ms) + policy.DUCK_TAIL_MS
        f = self._duck_level(now)
        active = self._duck_t0 is not None and f > 0.0
        self._duck_t0 = now - f * policy.DUCK_RAMP_MS
        self._duck_t1 = max(self._duck_t1, end) if active else end

    # ── Umhverfi (v3 · V45) ───────────────────────
    def _set_ambient(self, loop_id):
        """Lykkja svæðisins á rás 6 (None: þögn): sú gamla dofnar út á fyrri helmingi
        AMB_SWITCH_MS, sú nýja fer af stað þegar hann er liðinn og dofnar inn á hinum."""
        if not self.enabled:
            return
        if loop_id is not None and loop_id not in self.sounds:
            loop_id = None
        if loop_id == self._amb_want:
            return
        self._amb_want = loop_id
        half = policy.AMB_SWITCH_MS / 2.0
        cur = self._loops.get(AMBIENT_CHANNEL)
        if cur is not None and cur["target"] > 0.0:
            self.set_loop(AMBIENT_CHANNEL, None, half)
        self._amb_start_ms = None if loop_id is None else self.clock_ms + half

    def _update_ambient(self):
        at = self._amb_start_ms
        if at is None or self.clock_ms + TIME_EPS_MS < at:
            return
        self._amb_start_ms = None
        if self._amb_want is not None:
            self.set_loop(AMBIENT_CHANNEL, self._amb_want, policy.AMB_SWITCH_MS / 2.0)

    def ambient_on(self):
        """id lykkju svæðisins sem á að hljóma (rás 6), eða None."""
        return self._amb_want

    def set_fire_distance(self, dist_px):
        """Fjarlægð næsta logandi eldstæðis frá Sunnu í px (None: ekkert). Snarkið á
        rás 8 (policy.FIRE_ID) með styrk policy.fire_gain (1,0 við eldstæðið, 0 við FIRE_RANGE_PX).
        Kallað í hverjum ramma: gerir aðeins það sem breytist."""
        if not self.enabled or policy.FIRE_ID not in self.sounds:
            return
        if dist_px is None:
            if self._fire is None:
                return
            self._fire = None
            if self.loop_on(FIRE_CHANNEL) == policy.FIRE_ID:
                self.set_loop(FIRE_CHANNEL, None, policy.FIRE_FADE_MS)
            return
        self._fire = policy.fire_gain(dist_px)
        loop = self._loops.get(FIRE_CHANNEL)
        if loop is None or loop["id"] != policy.FIRE_ID or loop["target"] < 1.0:
            self.set_loop(FIRE_CHANNEL, policy.FIRE_ID, policy.FIRE_FADE_MS)
            loop = self._loops.get(FIRE_CHANNEL)
        if loop is not None:
            loop["scale"] = self._fire

    # ── Fókus gluggans (v3 · V45: fade) ───────────
    def _update_focus(self, ms):
        target = self._focus_target
        if self._focus != target:
            step = ms / policy.FOCUS_FADE_MS if policy.FOCUS_FADE_MS > 0 else 1.0
            if self._focus > target:
                self._focus = max(target, self._focus - step)
            else:
                self._focus = min(target, self._focus + step)
        if self._paused and self._focus <= 0.0 and not self._mixer_paused:
            self._mixer_paused = True
            pygame.mixer.pause()

    # ── Tónlist ───────────────────────────────────
    def set_music(self, loop_id):
        """Lykkja á rás 0 (None = þögn); skipt með CROSSFADE_MS crossfade. Samsetning
        bylgju 2 (V09): meðan pause() gildir er lykkjan aðeins valin; hún fer af stað
        í update() eftir resume()."""
        if not self.enabled or loop_id == self.music:
            return
        self.music = loop_id
        if self._paused:
            return
        try:
            self._update_music(0.0)
            self._refresh_volumes()
        except Exception:
            self._disable()

    def _start_music(self):
        snd = self.sounds.get(self.music)
        if snd is None:
            return False
        ch = pygame.mixer.Channel(MUSIC_CHANNEL)
        ch.set_volume(0.0)
        ch.play(snd, loops=-1)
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
            # Samsetning bylgju 2 (V09): engin ný lykkja meðan pause() gildir
            if self.music is None or self._paused or not self._start_music():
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
                ch = pygame.mixer.Channel(BOSS_CHANNEL)
                ch.set_volume(0.0)
                ch.play(snd, loops=-1)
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

    def _keep_loops(self):
        """Drónið (rás 0) og Boss-lagið (rás 1) eiga að spila meðan þau eru á: hafi
        rásin þagnað eða spili hún annað hljóð er lykkjan ræst aftur (sama gain)."""
        if self._music_on is not None:
            snd = self.sounds.get(self._music_on)
            ch = pygame.mixer.Channel(MUSIC_CHANNEL)
            if snd is not None and (not ch.get_busy() or ch.get_sound() is not snd):
                ch.play(snd, loops=-1)
        if self._boss_on:
            snd = self.sounds.get("boss_layer")
            ch = pygame.mixer.Channel(BOSS_CHANNEL)
            if snd is not None and (not ch.get_busy() or ch.get_sound() is not snd):
                ch.play(snd, loops=-1)
        for ch_id, loop in self._loops.items():              # v3 · V22
            snd = self.sounds.get(loop["id"])
            ch = pygame.mixer.Channel(ch_id)
            if (loop["on"] and snd is not None and not self._paused
                    and (not ch.get_busy() or ch.get_sound() is not snd)):
                ch.play(snd, loops=-1)

    def update(self, dt):
        if not self.enabled:
            return
        ms = float(dt) * MS_PER_S
        self.clock_ms += ms
        try:
            if self._focus != self._focus_target or (self._paused and not self._mixer_paused):
                self._update_focus(ms)                   # v3 · V45
            if self._delayed:                            # v3 · V30
                self._run_delayed()
            self._clean_plays()
            if self._fade_out:                           # v3 · V37
                self._update_fades()
            self._update_music(ms)
            self._update_boss(ms)
            if self._loops:                              # v3 · V22
                self._update_loops(ms)
            if self._amb_start_ms is not None:           # v3 · V45
                self._update_ambient()
            self._keep_loops()
            if self.player is not None:                # v3 · V15: smíði og stofnar
                self.player.update(ms / MS_PER_S, paused=self._paused)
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
        self._loops = {}                               # v3 · V22
        self.track = None                              # v3 · V15
        self._duck = 1.0
        self._delayed = []                             # v3 · V30
        self._boss_pending = None
        self._growl = None                             # v3 · V37
        self._heart_wanted = False
        self._fade_out = {}
        self._pans = {}                                # v3 · V45
        self._duck_t0, self._duck_t1 = None, 0.0
        self._amb_want = self._amb_start_ms = None
        self._fire = None
        self._growl_pan = None
        try:
            if self.player is not None:
                self.player.stop()
            pygame.mixer.stop()
        except Exception:
            self._disable()

    # ── Lykkjur á fráteknum rásum (v3 · V22) ──────
    def set_loop(self, channel, loop_id, fade_ms=0.0):
        """Lykkja `loop_id` (úr LOOP_IDS) á frátekinni rás `channel` dofnar inn á fade_ms;
        loop_id None: rásin dofnar út á fade_ms og þagnar (fade_ms 0: strax). Styrkur:
        sfx × master × fade (eins og brellur; tónlistarsleðinn og pásan hafa ekki áhrif).
        Önnur lykkja á sömu rás: sú gamla þagnar strax. Meðan pause() gildir fer lykkjan
        ekki af stað fyrr en eftir resume()."""
        if not self.enabled:
            return
        try:
            channel = int(channel)
            fade_ms = max(0.0, float(fade_ms))
            rate = (1.0 / fade_ms) if fade_ms > 0 else float("inf")
            loop = self._loops.get(channel)
            if loop_id is None:
                if loop is None:
                    return
                loop["target"], loop["rate"] = 0.0, rate
            else:
                if loop_id not in self.sounds or not sounds.is_loop(loop_id):
                    return
                if loop is not None and loop["id"] != loop_id:
                    if loop["on"]:
                        pygame.mixer.Channel(channel).stop()
                    loop = None
                if loop is None:
                    loop = {"id": loop_id, "gain": 0.0, "target": 1.0, "rate": rate,
                            "on": False}
                    self._loops[channel] = loop
                else:
                    loop["target"], loop["rate"] = 1.0, rate
            self._update_loops(0.0)
            self._refresh_volumes()
        except Exception:
            self._disable()

    def loop_on(self, channel):
        """id lykkjunnar á rásinni (líka meðan hún dofnar út), eða None."""
        loop = self._loops.get(channel)
        return loop["id"] if loop is not None else None

    def _update_loops(self, ms):
        for ch_id in list(self._loops):
            loop = self._loops[ch_id]
            ch = pygame.mixer.Channel(ch_id)
            if not loop["on"]:
                if loop["target"] <= 0.0:
                    del self._loops[ch_id]
                    continue
                if self._paused:
                    continue
                ch.set_volume(0.0)
                ch.play(self.sounds[loop["id"]], loops=-1)
                loop["on"] = True
            rate, target = loop["rate"], loop["target"]
            if rate == float("inf"):
                loop["gain"] = target
            elif loop["gain"] < target:
                loop["gain"] = min(target, loop["gain"] + rate * ms)
            elif loop["gain"] > target:
                loop["gain"] = max(target, loop["gain"] - rate * ms)
            if abs(loop["gain"] - target) < GAIN_EPS:
                loop["gain"] = target
            if target == 0.0 and loop["gain"] <= 0.0:
                ch.stop()
                del self._loops[ch_id]

    # ── Val eftir gögnum atburðar (v3 · V22) ──────
    @staticmethod
    def resolve(sound_id, **data):
        """id sem atburðurinn spilar: SOUND_RESOLVERS[sound_id](data) ef það skilar
        skráðu hljóði (sounds.RECIPES), annars sound_id (líka án gagna)."""
        fn = SOUND_RESOLVERS.get(sound_id) or voices.VOICE_RESOLVERS.get(sound_id)   # V37
        if fn is None or not data:
            return sound_id
        chosen = fn(data)
        if chosen is None or chosen not in sounds.RECIPES:
            return sound_id
        return chosen

    # ── Lög (v3 · V15) ────────────────────────────
    def set_track(self, track_id):
        """Lag tónlistarinnar (music.TRACKS; None = þögn). Sama lag: aðeins ástandið
        breytist, lagið er ekki endurræst. Annað lag: það gamla dofnar út, svo ræsist það
        nýja (þegar það er smíðað). Lag sem er ekki til þagnar (aðeins drón). V30:
        seinkuð lagaskipti (dogun, Boss-lag) sem bíða falla niður."""
        if not self.enabled or self.player is None:
            return
        self._delayed = [d for d in self._delayed if d[1] not in (DELAY_TRACK, DELAY_BOSS)]
        self._boss_pending = None
        if self.player.hold is not None:
            self.player.hold = None
        self._set_track(track_id)

    def _set_track(self, track_id):
        self.track = track_id
        if track_id == policy.AMB_HUB_TRACK:                 # v3 · V45: umhverfi
            self._set_ambient(policy.AMB_HUB)
        elif track_id in policy.AMB_SILENT_TRACKS:
            self._set_ambient(None)
        try:
            self.player.set_track(track_id)
            self._refresh_volumes()
        except Exception:
            self._disable()

    def duck_pause(self, on):
        """Pásuvalmyndin: öll tónlist (stofnar, drón, Boss-lag) × PAUSE_GAIN meðan on."""
        if not self.enabled:
            return
        self._duck = PAUSE_GAIN if on else 1.0
        self._refresh_volumes()

    @property
    def music_state(self):
        """Ástand lagsins (valmynd, hvild, konnun, bardagi, lagt, myrkur, lok) eða None."""
        return self.player.state if self.player is not None else None

    def _music_event(self, fn, *args):
        if self.player is None:
            return
        try:
            fn(*args)
            self._refresh_volumes()
        except Exception:
            self._disable()

    # ── Seinkaðar spilanir (v3 · V30) ─────────────
    def _after(self, ms, kind, value):
        """`value` (hljóð, lag eða Boss-lag eftir `kind`) eftir `ms` ms á klukku update."""
        if not self.enabled:
            return
        self._delayed.append((self.clock_ms + max(0.0, float(ms)), kind, value))

    def _run_delayed(self):
        now = self.clock_ms + TIME_EPS_MS
        due = [d for d in self._delayed if d[0] <= now]
        if not due:
            return
        self._delayed = [d for d in self._delayed if d[0] > now]
        for _at, kind, value in sorted(due, key=lambda d: d[0]):
            if kind == DELAY_PLAY:
                self.play(value)
            elif kind == DELAY_TRACK:
                self._set_track(value)
            elif kind == DELAY_BOSS:
                self._start_boss_track(value)
            if not self.enabled:
                return

    def pending(self):
        """[(klukka_ms, tegund, gildi)] seinkaðra spilana (próf)."""
        return list(self._delayed)

    def _start_boss_track(self, track):
        if self._boss_pending != track or self.player is None:
            return
        self._boss_pending = None
        self._set_track(track)

    # ── Fókus gluggans (v3 · V09) ─────────────────
    def pause(self):
        """Allar rásir í bið (glugginn missti fókus eða var lágmarkaður); null-hamur:
        ekkert. v3 · V45: eftir init() dofnar allt á FOCUS_FADE_MS (klukka update) áður en
        pygame.mixer.pause() er kallað; án init() (ekkert hljómar) strax. Ekkert nýtt
        hljóð fer af stað meðan pause() gildir."""
        if not self.enabled:
            return
        if not self._inited or self._focus <= 0.0:
            try:
                pygame.mixer.pause()
            except Exception:
                self._disable()
                return
            self._mixer_paused = True
        self._paused = True
        self._focus_target = 0.0

    def resume(self):
        """Rásirnar halda áfram; gerir aðeins eitthvað eftir pause(). Null-hamur: ekkert.
        v3 · V45: unpause() (ef mixerinn var kominn í bið) og allt kemur aftur á
        FOCUS_FADE_MS."""
        if not self.enabled or not self._paused:
            return
        self._paused = False
        self._focus_target = 1.0
        if not self._mixer_paused:
            return
        self._mixer_paused = False
        try:
            pygame.mixer.unpause()
        except Exception:
            self._disable()

    # ── Talning (v3 · V07) ────────────────────────
    def report_lines(self):
        """Ein lína per id sem var beðið um (röð sounds.ALL_IDS, svo önnur id):
        beðið, spilað og fellt. Null-hamur: []."""
        if not self.enabled:
            return []
        fmt = strings.SMOKE_REPORT.get("sound_line", SOUND_LINE)
        known = set(sounds.ALL_IDS)
        order = [sid for sid in sounds.ALL_IDS if sid in self.requests]
        order += [sid for sid in self.requests if sid not in known]
        lines = []
        for sid in order:
            lines.append(fmt.format(id=sid, asked=self.requests[sid],
                                    played=self.counts.get(sid, 0),
                                    dropped=sum(self.dropped.get(sid, {}).values())))
        return lines

    # ── Atburðir (kafli 20) ───────────────────────
    def _subscribe(self, bus):
        for event, cond, sound_id in EVENT_SOUNDS:
            bus.subscribe(event, self._event_handler(cond, sound_id), owner=self)
        # v3 · V22: hljóð efnisskrárinnar ((atburður, sía) per id, í skráningarröð)
        for sound_id, events in content.REGISTRY.sound_events.items():
            for event, cond in events:
                bus.subscribe(event, self._event_handler(cond, sound_id), owner=self)
        bus.subscribe("run_started", self._on_run_started, owner=self)
        bus.subscribe("hp_changed", self._on_hp_changed, owner=self)
        bus.subscribe("player_died", self._on_player_died, owner=self)
        bus.subscribe("boss_started", self._on_boss_started, owner=self)
        bus.subscribe("boss_phase", self._on_boss_phase, owner=self)          # v3 · V30
        bus.subscribe("boss_defeated", self._on_boss_defeated, owner=self)
        bus.subscribe("floor_entered", self._on_floor_entered, owner=self)
        bus.subscribe("run_ended", self._on_run_ended, owner=self)
        # v3 · V15: ástand tónlistarinnar
        bus.subscribe("doors_locked", self._on_doors_locked, owner=self)
        bus.subscribe("room_cleared", self._on_room_cleared, owner=self)
        bus.subscribe("oil_changed", self._on_oil_changed, owner=self)
        bus.subscribe("oil_empty", self._on_oil_empty, owner=self)
        # v3 · V37: raddir vera og Bossa
        bus.subscribe("enemy_alerted", self._on_enemy_alerted, owner=self)
        bus.subscribe("boss_attack", self._on_boss_attack, owner=self)
        bus.subscribe("shadow_near", self._on_shadow_near, owner=self)
        bus.subscribe("oil_changed", self._on_oil_gained, owner=self)

    def _event_handler(self, cond, sound_id):
        def handler(**data):
            if cond is not None and data.get(cond[0]) != cond[1]:
                return
            if (sound_id in WEAPON_DEFAULT_SOUNDS and "weapon" not in data
                    and self._run_weapon is not None):
                data["weapon"] = self._run_weapon
            sid = self.resolve(sound_id, **data)               # v3 · V22: resolve
            pos = data.get("pos")
            if pos is None:
                self.play(sid)
            else:
                self.play_at(sid, pos)                         # v3 · V45: staðsett
        return handler

    def _on_boss_started(self, boss_id=None, **_):
        cfg = BOSSES.get(boss_id)
        intro_ms = float(cfg["intro_ms"]) if cfg else 0.0
        # v3 · V30: stefið endar þegar bardaginn hefst
        sting = STING_BOSS_PREFIX + str(boss_id)
        if sting in self.sounds:
            self._after(max(0.0, intro_ms - STING_BOSS_LEAD_MS), DELAY_PLAY, sting)
        # v3 · V30: Boss-lagið tekur aðeins við ef það var tilbúið við boss_started
        track = BOSS_TRACKS.get(boss_id)
        player = self.player
        if player is not None:
            self._music_event(player.set_phase, 1)
        if player is not None and track is not None and player.is_ready(track):
            player.hold = track
            self._boss_pending = track
            self._music_event(player.set_state, LOK)          # lag hæðarinnar dofnar
            self._after(intro_ms, DELAY_BOSS, track)
            return
        self.set_boss_layer(True, intro_ms)
        if player is not None:                         # v3 · V15: bardagi á lagi hæðar
            self._music_event(player.set_state, "bardagi")

    def _on_boss_phase(self, phase=None, **_):
        if self.player is not None:                    # v3 · V30
            self._music_event(self.player.set_phase, phase)

    def _on_boss_defeated(self, **_):
        self.set_boss_layer(False, BOSS_FADE_OUT_MS)
        self._boss_pending = None                      # v3 · V30
        self._delayed = [d for d in self._delayed if d[1] != DELAY_BOSS]
        if self.player is not None:                    # v3 · V15
            self.player.hold = None
            self._music_event(self.player.set_state, "lok")

    def _on_floor_entered(self, biome=None, **_):
        index = _biome_index(biome)
        self._set_step_biome(index)                    # v3 · V22: fótatak hæðarinnar
        self._floors_in_run += 1
        if self._floors_in_run >= DESCEND_FROM_FLOOR:
            self.play(DESCEND_ID)
            self._after(STING_FLOOR_DELAY_MS, DELAY_PLAY, STING_FLOOR_ID)   # v3 · V30
        self._set_ambient(policy.AMB_BY_BIOME.get(index))    # v3 · V45: rás 6
        loop_id = sounds.DRONES.get(index)
        if loop_id is not None:
            self.set_music(loop_id)
        if index in BIOME_TRACKS and self.player is not None:      # v3 · V15
            self.set_track(BIOME_TRACKS[index])
            self._music_event(self.player.clear_overlays)
            self._music_event(self.player.set_state, "konnun")
            self._music_event(self.player.prefetch, FLOOR_PREFETCH.get(index, ()))  # V30

    def _on_run_ended(self, result=None, **_):
        self._delayed = []                             # v3 · V30
        self._boss_pending = None
        if self.player is not None:
            self.player.hold = None
        sound_id = RUN_END_SOUNDS.get(result)
        if sound_id is not None:
            self.play(sound_id)
        if sound_id == STING_SIGUR_ID and self.player is not None:   # v3 · V30: dogun
            self._after(STING_SIGUR_MS, DELAY_TRACK, VICTORY_TRACK)
        self.set_loop(HEART_CHANNEL, None, 0.0)       # v3 · V22: hjartslátturinn strax
        self.set_fire_distance(None)                   # v3 · V45: eldstæðið dofnar
        self._growl = None                             # v3 · V37: urrið líka
        self._heart_wanted = False
        self._set_step_biome(sounds.STEP_HUB_BIOME)
        self._run_weapon = None
        self.set_music(None)
        self.set_boss_layer(False, RUN_END_FADE_MS)
        if self.player is not None:                    # v3 · V15
            self._music_event(self.player.set_state, "lok")

    # ── v3 · V22: hæðir runs og hjartsláttur ──
    def _on_run_started(self, weapon=None, **_):
        self._floors_in_run = 0
        self._run_weapon = weapon
        self._delayed = []                             # v3 · V30: ekkert úr fyrra runi
        self._boss_pending = None
        self._after(0.0, DELAY_PLAY, STING_RUN_ID)     # v3 · V30: í næsta update

    def _on_hp_changed(self, hp=None, **_):
        """Eitt líf eftir (og Sunna lifir): heartbeat dofnar inn á rás 7; annars út."""
        if hp is None:
            return
        self._heart_wanted = hp == HEARTBEAT_HP        # v3 · V37
        if self._growl is not None:                    # urrið á rás 7: hjartslátturinn bíður
            return
        if hp == HEARTBEAT_HP:
            self.set_loop(HEART_CHANNEL, HEARTBEAT_ID, HEARTBEAT_FADE_MS)
        elif self.loop_on(HEART_CHANNEL) == HEARTBEAT_ID:
            self.set_loop(HEART_CHANNEL, None, HEARTBEAT_FADE_MS)

    def _on_player_died(self, **_):
        self._heart_wanted = False                     # v3 · V37
        if self.loop_on(HEART_CHANNEL) == HEARTBEAT_ID:
            self.set_loop(HEART_CHANNEL, None, 0.0)

    # ── v3 · V15: ástand tónlistarinnar ──
    def _on_doors_locked(self, **_):
        if self.player is not None and self._boss_pending is None:     # V30: innkoma
            self._music_event(self.player.set_state, "bardagi")

    def _on_room_cleared(self, **_):
        if self.player is not None:
            self._music_event(self.player.set_state, "konnun")

    def _on_oil_changed(self, oil=None, **_):
        if self.player is None or oil is None:
            return
        oil = float(oil)
        self._music_event(self.player.set_low, oil < LAMP["low_oil"])
        if oil > 0:
            self._music_event(self.player.set_dark, False)

    def _on_oil_empty(self, **_):
        if self.player is not None:
            self._music_event(self.player.set_dark, True)

    # ── v3 · V37: raddir vera og Bossa ──
    def _on_enemy_alerted(self, enemy_id=None, pos=None, **_):
        sound_id = voices.alert_sound(enemy_id)
        if sound_id is not None:
            self.play_at(sound_id, pos)                 # v3 · V45: pos None → play

    def _on_boss_attack(self, boss_id=None, pattern=None, pos=None, **_):
        sound_id = voices.boss_attack_sound(boss_id, pattern)
        if sound_id is not None:
            self.play_at(sound_id, pos)                 # v3 · V45: pos None → play

    def _on_shadow_near(self, **_):
        """8 s niðurtalningin byrjar: shadow_warn (eintak sem er í gangi þagnar fyrst)."""
        self._stop_sound(voices.SHADOW_WARN_ID)
        self.play(voices.SHADOW_WARN_ID)

    def _on_oil_gained(self, oil=None, **_):
        """Lýsi fæst meðan shadow_warn hljómar: það dofnar og þagnar á 200 ms."""
        sid = voices.SHADOW_WARN_ID
        if oil is None or float(oil) <= 0 or sid in self._fade_out:
            return
        if any(e[_ID] == sid for e in self._plays):
            self._fade_out[sid] = (self.clock_ms, voices.SHADOW_WARN_STOP_MS)
            self._refresh_volumes()

    def _fade_gain(self, sound_id):
        t0, dur = self._fade_out[sound_id]
        if dur <= 0:
            return 0.0
        return max(0.0, 1.0 - (self.clock_ms - t0) / dur)

    def _update_fades(self):
        for sid in list(self._fade_out):
            if self._fade_gain(sid) <= 0.0:
                del self._fade_out[sid]
                self._stop_sound(sid)

    def _stop_sound(self, sound_id):
        """Öll eintök brellunnar þagna strax (færslurnar fara úr _plays)."""
        if not self.enabled:
            return
        keep = []
        try:
            for e in self._plays:
                if e[_ID] != sound_id:
                    keep.append(e)
                elif e[_CH].get_sound() is e[_SND]:
                    e[_CH].stop()
        except Exception:
            self._disable()
            return
        self._plays = keep
        self._fade_out.pop(sound_id, None)

    def set_shadow(self, dist_px, pos=None):
        """Fjarlægð Skuggabaldurs frá Sunnu í px (None: enginn). Urrið (v_skuggabaldur) á
        rás 7 dofnar inn á GROWL_FADE_MS með styrk voices.growl_gain(fjarlægð); None: það
        dofnar út og heartbeat fer aftur af stað ef Sunna á enn eitt líf. Null-hamur:
        ekkert. Kallað í hverjum ramma: gerir aðeins það sem breytist. v3 · V45: pos
        (staða Skuggabaldurs) gefur urrinu pan eftir stefnu hans (aðeins pan: styrkurinn
        er growl_gain eins og áður)."""
        if not self.enabled:
            return
        if dist_px is None:
            self._growl_pan = None
            if self._growl is None:
                return
            self._growl = None
            if self.loop_on(HEART_CHANNEL) == voices.GROWL_ID:
                self.set_loop(HEART_CHANNEL, None, voices.GROWL_FADE_MS)
            if self._heart_wanted:
                self.set_loop(HEART_CHANNEL, HEARTBEAT_ID, HEARTBEAT_FADE_MS)
            return
        self._growl = voices.growl_gain(dist_px)
        loop = self._loops.get(HEART_CHANNEL)
        if loop is None or loop["id"] != voices.GROWL_ID or loop["target"] < 1.0:
            self.set_loop(HEART_CHANNEL, voices.GROWL_ID, voices.GROWL_FADE_MS)
            loop = self._loops.get(HEART_CHANNEL)
        if loop is not None and loop["id"] == voices.GROWL_ID:
            loop["scale"] = self._growl
            self._growl_pan = self._growl_pan_for(pos)          # v3 · V45
            if self._growl_pan is None:
                loop.pop("pan", None)
            else:
                loop["pan"] = self._growl_pan

    def _growl_pan_for(self, pos):
        """(vinstri, hægri) urrsins: aðeins stefna (pan), styrkur 1; None án pos,
        hlustanda, í mono eða með mono mixer."""
        if (pos is None or self._listener is None or self.settings.get("mono")
                or not self._mixer_stereo()):
            return None
        p = policy.pan_of(pos[0], self._center[0])
        return min(1.0, 1.0 - p), min(1.0, 1.0 + p)
