"""Æfing: `python -m solhvorf --practice SPEC` (v3 · V49; PLAN-V3.md, V49).

Mannleg prófun (`PLAYTEST.md`): rofi sem setur leikmanninn beint í Boss-bardaga, á hæð með
ákveðnu vopni, eða í fyrsta run nýs leikmanns, án þess að snerta vistunina hans.

SPEC er `lykill=gildi` aðskilið með kommum (`parse_spec`):

- `boss=<id>`: hvert id í `config.BOSSES` (natttroll, jolakottur, gryla, djakni, ormur). Run á
  hæð Bossins (upprunalegi Boss hæðarinnar eða `alt_floor` varabossa), Bossinn þvingaður með
  `forced_boss` (V34), Bossar fyrri hæða taldir sigraðir (`ctx.bosses_defeated`), Sunna í
  salinn eftir F10-leiðinni (`RunState._debug_boss`) með fullt líf og lýsi; innkoman spiluð.
- `floor=1|2|3`: upphafshæð (með `boss=` verður hún að vera hæð Bossins).
- `weapon=<id>`: hvert vopn í `config.WEAPONS`, keypt eða ekki.
- `runes=N`: N rúnir dregnar eftir seed við upphaf (`RuneManager.offer`, eigin slembiröð).
- `seed=<n>`: seed runsins (1 … 2³¹ − 1). Án þess er eitt seed valið við upphaf æfingar og
  sama æfing notar það aftur og aftur.
- `fresh`: ný vistun í minni (`default_save()`) og hlið V21 á, eins og nýr leikmaður sér
  leikinn: upphafsatriðið og aðalvalmyndin. Með öðrum lyklum: ný vistun og beint í runið.

Óþekktur lykill eða gildi: `SpecError` með skilaboðum (`strings.PRACTICE`); `main` prentar
þau á stderr og skilar 2 (engin traceback).

Aðeins utan vistunar: vistun notandans er LESIN (`read_user_save`: flíkur, vopn, stillingar)
og aldrei skrifuð; leikurinn vistar aðeins í minni (`game.saves = SaveManager(None)`, eins og
`--benchmark`). Upptaka (V44) og `runs.jsonl` (V27) eru á í glugga, með `mode: "practice"`.

Endurtekning: í æfingu byrjar `Game.start_run()` sömu æfingu aftur (`Practice.restart`;
bútur í game.py), og fallinn Boss opnar sigurskjáinn í stað stigans (`boss_ends_run`, bútur
í run_boss.py; ekki í `fresh` einu sér, sem er venjulegt fyrsta run).
Línan efst á skjánum (`Practice.draw`, bútur í `Game._advance`) er orðrétt
„Æfing · ekkert vistast“.

`Practice.for_sim(spec, sim)`: sama uppsetning fyrir heiðarlega botinn
(`--play N --practice SPEC`, `Sim(..., practice=SPEC)`; bútur í sim/harness.py).
"""

import inspect
import os
import random
import sys

from . import content

MODE_PRACTICE = "practice"          # Game.run_mode, run-saga, runs.jsonl og upptaka
KEYS = ("boss", "floor", "weapon", "runes", "seed", "fresh")
FLAG_KEYS = ("fresh",)              # lyklar án gildis
SEED_MIN, SEED_MAX = 1, 2 ** 31 - 1
RUNE_SALT = 0x0E49                  # slembiröð rúnanna: mix_seed(seed, hæð) ^ RUNE_SALT
ARG = "--practice"


# ── Textar ────────────────────────────────────────
def _texts():
    content.ensure_loaded()
    from . import strings
    table = getattr(strings, "PRACTICE", None)
    if isinstance(table, dict) and "banner" in table:
        return table
    from .content.packs.v49_practice import PRACTICE_TEXT
    return PRACTICE_TEXT


def _ui():
    content.ensure_loaded()
    from . import config
    table = getattr(config, "PRACTICE_UI", None)
    if isinstance(table, dict):
        return table
    from .content.packs.v49_practice import PRACTICE_UI
    return PRACTICE_UI


def banner_text():
    return _texts()["banner"]


# ── SPEC ──────────────────────────────────────────
class SpecError(ValueError):
    """Ógilt SPEC; `str(exc)` eru skilaboðin sem eru prentuð (skilakóði 2)."""


def _floors():
    from .world.biome import BIOME_ORDER
    return tuple(range(1, len(BIOME_ORDER) + 1))


def boss_floor(boss_id):
    """Hæð Bossins: hæðin sem hann er upprunalegi Boss á, annars `alt_floor` (varaboss)."""
    content.ensure_loaded()
    from .config import BOSSES
    from .world import boss_select
    for floor in _floors():
        if boss_select.original(floor) == boss_id:
            return floor
    alt = BOSSES.get(boss_id, {}).get(boss_select.ALT_KEY)
    return int(alt) if alt is not None else None


class Spec:
    """Gildi SPEC (None / 0 / False þar sem lykill var ekki gefinn)."""

    def __init__(self, boss=None, floor=None, weapon=None, runes=0, seed=None, fresh=False):
        self.boss = boss
        self.floor = floor
        self.weapon = weapon
        self.runes = int(runes)
        self.seed = seed
        self.fresh = bool(fresh)

    def has_run(self):
        """True ef SPEC segir eitthvað um runið (allt nema `fresh` eitt og sér)."""
        return bool(self.boss or self.floor or self.weapon or self.runes
                    or self.seed is not None)

    def start_floor(self):
        """Upphafshæðin: hæð Bossins, `floor=` eða None (ekki gefin)."""
        if self.boss:
            return boss_floor(self.boss)
        return self.floor

    def text(self):
        """SPEC aftur sem texti (sama röð og KEYS), t.d. "boss=gryla,runes=2"."""
        parts = []
        for key in KEYS:
            value = getattr(self, key)
            if key == "fresh":
                if value:
                    parts.append("fresh")
            elif key == "runes":
                if value:
                    parts.append("runes=%d" % value)
            elif value is not None:
                parts.append("%s=%s" % (key, value))
        return ",".join(parts)

    def __eq__(self, other):
        return isinstance(other, Spec) and self.text() == other.text()

    def __repr__(self):
        return "Spec(%r)" % self.text()


def _bad(key, value, allowed):
    T = _texts()
    raise SpecError(T["bad_value"].format(key=key, value=value, allowed=allowed))


def _int(key, value, lo, hi, allowed):
    try:
        n = int(value, 10)
    except (TypeError, ValueError):
        _bad(key, value, allowed)
    if not lo <= n <= hi:
        _bad(key, value, allowed)
    return n


def parse_spec(text):
    """SPEC-texti → Spec; ógilt → SpecError (skilaboð úr strings.PRACTICE)."""
    content.ensure_loaded()
    from .config import BOSSES, RUNES, WEAPONS
    T = _texts()
    if isinstance(text, Spec):
        return text
    parts = [p.strip() for p in str(text or "").split(",")]
    parts = [p for p in parts if p]
    if not parts:
        raise SpecError(T["empty"])
    seen = set()
    values = {}
    for part in parts:
        key, sep, value = part.partition("=")
        key, value = key.strip().lower(), value.strip()
        if key not in KEYS:
            raise SpecError(T["unknown_key"].format(key=key, keys=", ".join(KEYS)))
        if key in seen:
            raise SpecError(T["duplicate"].format(key=key))
        seen.add(key)
        if key in FLAG_KEYS:
            if sep:
                raise SpecError(T["fresh_value"])
            values[key] = True
            continue
        if not sep or not value:
            raise SpecError(T["no_value"].format(key=key))
        if key == "boss":
            if value not in BOSSES:
                _bad(key, value, ", ".join(BOSSES))
            values[key] = value
        elif key == "weapon":
            if value not in WEAPONS:
                _bad(key, value, ", ".join(WEAPONS))
            values[key] = value
        elif key == "floor":
            floors = _floors()
            values[key] = _int(key, value, floors[0], floors[-1],
                               ", ".join(str(f) for f in floors))
        elif key == "runes":
            values[key] = _int(key, value, 0, len(RUNES), "0–%d" % len(RUNES))
        elif key == "seed":
            values[key] = _int(key, value, SEED_MIN, SEED_MAX, "%d–%d" % (SEED_MIN, SEED_MAX))
    spec = Spec(**values)
    if spec.boss and spec.floor is not None:
        floor = boss_floor(spec.boss)
        if floor != spec.floor:
            raise SpecError(T["boss_floor"].format(boss=spec.boss, floor=floor, got=spec.floor))
    return spec


# ── Vistunin: aðeins lesin ────────────────────────
def user_save_path():
    """Vistun notandans sem æfing les: `paths.save_file()` ef hún er til, annars eldri
    vistun (`paths.legacy_saves()`, aðeins lesin), annars None."""
    from .core import paths
    path = paths.save_file()
    if os.path.isfile(path):
        return path
    legacy = paths.legacy_saves()
    return legacy[0] if legacy else None


def read_user_save(path=None):
    """Vistunin í `path` (sjálfgefið `user_save_path()`) lesin og uppfærð Í MINNI (migrate,
    deep_merge, uppfærslur efnispakka, clamp), eins og SaveManager.load en án nokkurra skrifa
    (hvorki afrit, `save.corrupt.json` né ný skrá). Vantar, ólæsileg eða skemmd: sjálfgildi."""
    content.ensure_loaded()
    from .meta import save as S
    if path is None:
        path = user_save_path()
    if path is None or not os.path.isfile(path):
        return S.default_save()
    data, problem, _exc = S._read_json(path)
    if problem is not None:
        return S.default_save()
    try:
        version = S._version_of(data)
        if version < S.SAVE_VERSION:
            data = S.migrate(data)
        data = S.deep_merge(S.default_save(), data)
        data, _errors = S.apply_upgrades(data)
        return S.clamp(data)
    except (TypeError, ValueError, AttributeError, KeyError):
        return S.default_save()


def make_game(spec, headless=False, audio=None, save_path=None):
    """Game æfingarinnar. `fresh`: ný vistun í minni og hlið á (`gating=True`). Annars er
    vistun notandans lesin (`read_user_save(save_path)`) og sett Á STAÐNUM í vistun leiksins
    (eins og endurspilun V44), bindingar og stillingar teknar upp aftur. Vistunin er í minni
    frá upphafi (`Game(save_path=None)`) og ekkert er skrifað."""
    from .game import Game
    spec = parse_spec(spec)
    if spec.fresh:
        game = Game(headless=headless, save_path=None, audio=audio, gating=True)
    else:
        game = Game(headless=headless, save_path=None, audio=audio)
        from .core.replay import load_save_into
        load_save_into(game, read_user_save(save_path))
        game.input.load_bindings(game.save_data.get("controls"))
        game.apply_settings()
        game.events.flush()
    from .meta.save import SaveManager
    game.saves = SaveManager(None)          # eins og --benchmark: aðeins í minni
    return game


# ── Æfingin ───────────────────────────────────────
class Practice:
    """Ein æfing (`game.practice`). `seed`, `weapon` og `floor` gefin (Sim) ráða þar sem
    SPEC þegir; annars velur `install` seed einu sinni og runið notar vistaða vopnið á 1. hæð."""

    mode = MODE_PRACTICE

    def __init__(self, spec, seed=None, weapon=None, floor=None):
        self.spec = parse_spec(spec)
        self.seed = self.spec.seed if self.spec.seed is not None else seed
        self.weapon = self.spec.weapon or weapon
        self.floor = self.spec.start_floor() or floor or 1
        self.runs = 0                   # run sem æfingin hefur byrjað
        self._banner = None             # platan með línunni (búin til einu sinni)

    @classmethod
    def for_sim(cls, spec, sim):
        """`Sim(..., practice=SPEC)`: æfing með seed, vopni og hæð Sim þar sem SPEC þegir.
        Uppfærir sim.seed, sim.weapon og sim.biome eftir SPEC (JSON-línan segir rétt frá),
        sim.boss = None (æfingin þvingar Bossinn sjálf) og sim.gating = True með `fresh`."""
        practice = cls(spec, seed=sim.seed, weapon=sim.weapon, floor=sim.biome)
        sim.seed = int(practice.seed)
        sim.weapon = practice.weapon
        sim.biome = int(practice.floor)
        sim.boss = None
        if practice.spec.fresh:
            sim.gating = True
        return practice

    # ── Uppsetning ────────────────────────────────
    def install(self, game):
        """Æfingin á leikinn: `game.practice`, vistun aðeins í minni og seed æfingarinnar
        (eitt, valið hér ef SPEC og Sim gáfu ekkert og SPEC segir eitthvað um runið)."""
        from .meta.save import SaveManager
        game.practice = self
        if getattr(game.saves, "path", None) is not None:
            game.saves = SaveManager(None)
        if self.seed is None and self.spec.has_run():
            self.seed = game.new_seed()
        return self

    def boss_ends_run(self):
        """Opnar fallinn Boss sigurskjáinn í stað stigans (bútur í run_boss.py)? Já í
        hverri æfingu sem segir eitthvað um runið (boss=, floor=, weapon=, …); nei í `fresh`
        einu sér, sem er venjulegt fyrsta run nýs leikmanns (stiginn, allar þrjár hæðir)."""
        return self.spec.has_run()

    def after_boot(self):
        """Fall fyrir `Game.play(after_boot=…)`: None með `fresh` eingöngu (BootState fer
        sína leið: upphafsatriðið og aðalvalmyndin), annars beint í æfinguna."""
        if not self.spec.has_run():
            return None
        return self.restart

    def run_kwargs(self, game):
        """Rofar RunState.enter fyrir næsta run æfingarinnar."""
        spec = self.spec
        seed = self.seed if self.seed is not None else game.new_seed()
        kwargs = {"seed": int(seed), "biome_index": int(self.floor)}
        if self.weapon:
            kwargs["weapon"] = self.weapon
        if spec.boss:
            kwargs["forced_boss"] = {int(self.floor): spec.boss}
        kwargs["practice"] = spec.text()    # RunState.enter hunsar; haus endurspilunar
        return kwargs

    def restart(self, game, run=None):
        """Byrjar run æfingarinnar (fyrsta og hvert á eftir): eins og Game.start_run
        (fade, upptaka V44 á milli gamla skjásins og RunState.enter) með `run_mode`
        "practice", svo `after_enter`. `run` (Sim): RunState sem er þegar búið til."""
        from .states.run import RunState
        game.run_mode = MODE_PRACTICE
        stats = getattr(game, "stats", None)
        if stats is not None:
            stats.run_mode = MODE_PRACTICE
        kwargs = self.run_kwargs(game)
        game.fade()
        run = RunState(game) if run is None else run
        rec = getattr(game, "replay_recorder", None)
        stack = game.stack
        if rec is None:
            stack.switch(run, **kwargs)
        else:
            if stack.states:
                stack.states.pop().exit()
            rec.begin(kwargs, MODE_PRACTICE)
            stack.push(run, **kwargs)
            rec.started(run)
        self.after_enter(run)
        self.runs += 1
        return run

    def after_enter(self, run):
        """Á eftir RunState.enter: Bossar fyrri hæða taldir sigraðir, rúnirnar og (boss=)
        Sunna í salinn eftir F10-leiðinni með fullt líf og lýsi."""
        from .world import boss_select
        ctx = run.ctx
        floor = int(ctx.biome_index)
        if self.spec.boss:
            for f in range(1, floor):
                prev = boss_select.original(f)
                if prev is not None and prev not in ctx.bosses_defeated:
                    ctx.bosses_defeated.append(prev)
        if self.spec.runes:
            from .core.rng import mix_seed
            rng = random.Random(mix_seed(int(ctx.seed), floor) ^ RUNE_SALT)
            for rune_id in ctx.rune_manager.offer(self.spec.runes, rng):
                run.take_rune(rune_id)
        if self.spec.boss:
            run._debug_boss()
            player = run.player
            if player is not None:
                player.hp = player.max_hp
                lantern = player.lantern
                if lantern.oil < lantern.max_oil:
                    lantern.gain(lantern.max_oil - lantern.oil, MODE_PRACTICE)
        return run

    # ── Línan efst á skjánum ──────────────────────
    def banner(self, assets):
        """Platan með „Æfing · ekkert vistast“ (pixel-letur V13), búin til einu sinni."""
        if self._banner is None:
            import pygame
            from .config import UI
            ui = _ui()
            text = assets.font(ui["size"]).render(banner_text(), False,
                                                  pygame.Color(UI["text"]))
            w, h = text.get_size()
            plate = pygame.Surface((w + 2 * ui["pad_x"], h + ui["pad_y"]))
            plate.fill(pygame.Color(UI["panel"]))
            plate.blit(text, (ui["pad_x"], 0))
            self._banner = plate
        return self._banner

    def banner_rect(self, assets):
        import pygame
        from .config import WINDOW
        img = self.banner(assets)
        rect = pygame.Rect((0, 0), img.get_size())
        rect.midtop = (WINDOW[0] // 2, int(_ui()["top"]))
        rect.x -= rect.x % 2                # 2 px net
        return rect

    def draw(self, surf, assets):
        """Línan ofan á allt (Game._advance, á eftir toast): ein blit, ekkert nýtt Surface."""
        surf.blit(self.banner(assets), self.banner_rect(assets))


# ── Ræsing ────────────────────────────────────────
def split_argv(argv):
    """(SPEC-texti, afgangur) úr `--practice SPEC` eða `--practice=SPEC`; vanti SPEC →
    SpecError."""
    T = _texts()
    argv = list(argv)
    spec, rest = None, []
    i = 0
    while i < len(argv):
        a = argv[i]
        if a == ARG:
            if spec is not None:
                raise SpecError(T["duplicate"].format(key=ARG))
            if i + 1 >= len(argv) or argv[i + 1].startswith("--"):
                raise SpecError(T["empty"])
            spec = argv[i + 1]
            i += 2
            continue
        if a.startswith(ARG + "="):
            if spec is not None:
                raise SpecError(T["duplicate"].format(key=ARG))
            spec = a[len(ARG) + 1:]
            i += 1
            continue
        rest.append(a)
        i += 1
    if spec is None:
        raise SpecError(T["empty"])
    return spec, rest


def play(game, practice):
    """Lykkja leikmannsins (Game.play, villuskýrsla og björgun V18) með æfingunni.
    Game.play(after_boot=…) (bútur í game.py); án bútsins fær BootState on_done beint."""
    after = practice.after_boot()
    if after is None:
        return game.play()
    if "after_boot" in inspect.signature(game.play).parameters:
        return game.play(after_boot=after)
    from .states.boot import BootState
    game.stack.switch(BootState(game), on_done=lambda: after(game))
    return game.play()


def main(argv=None):
    """`python -m solhvorf --practice SPEC` (gluggi). Ógilt SPEC eða rofi: skilaboð á
    stderr og 2. Annars skilakóði Game.play (0, eða 1 eftir villu í leiknum)."""
    argv = sys.argv[1:] if argv is None else list(argv)
    try:
        text, rest = split_argv(argv)
        if rest:
            raise SpecError(_texts()["bad_arg"].format(arg=rest[0]))
        spec = parse_spec(text)
    except SpecError as exc:
        if sys.stderr is not None:
            print(str(exc), file=sys.stderr)
        return 2
    os.environ.setdefault("SDL_WINDOWS_DPI_AWARENESS", "permonitorv2")
    import pygame
    try:
        try:
            game = make_game(spec)
        except Exception as exc:
            from .__main__ import startup_crash
            return startup_crash(exc)
        practice = Practice(spec).install(game)
        return play(game, practice)
    finally:
        pygame.quit()


__all__ = ["KEYS", "MODE_PRACTICE", "Practice", "Spec", "SpecError", "banner_text",
           "boss_floor", "main", "make_game", "parse_spec", "play", "read_user_save",
           "split_argv", "user_save_path"]
