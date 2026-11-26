"""Einnota mæling (úttekt g): rammatímar í --smoke án prófíls, ræsitími og minni.
Keyrt headless, vistun í minni (Game(headless=True) -> save_path None)."""
import ctypes, os, sys, time
from ctypes import wintypes
os.environ["SDL_VIDEODRIVER"] = "dummy"
os.environ["SDL_AUDIODRIVER"] = "dummy"
sys.path.insert(0, os.getcwd())

class PMC(ctypes.Structure):
    _fields_ = [("cb", wintypes.DWORD), ("PageFaultCount", wintypes.DWORD),
                ("PeakWorkingSetSize", ctypes.c_size_t), ("WorkingSetSize", ctypes.c_size_t),
                ("QuotaPeakPagedPoolUsage", ctypes.c_size_t), ("QuotaPagedPoolUsage", ctypes.c_size_t),
                ("QuotaPeakNonPagedPoolUsage", ctypes.c_size_t), ("QuotaNonPagedPoolUsage", ctypes.c_size_t),
                ("PagefileUsage", ctypes.c_size_t), ("PeakPagefileUsage", ctypes.c_size_t)]

def mem_mb():
    pmc = PMC(); pmc.cb = ctypes.sizeof(PMC)
    k32 = ctypes.WinDLL("kernel32"); ps = ctypes.WinDLL("psapi")
    k32.GetCurrentProcess.restype = wintypes.HANDLE
    ps.GetProcessMemoryInfo.argtypes = [wintypes.HANDLE, ctypes.POINTER(PMC), wintypes.DWORD]
    ps.GetProcessMemoryInfo(k32.GetCurrentProcess(), ctypes.byref(pmc), pmc.cb)
    return pmc.WorkingSetSize / 2**20, pmc.PeakWorkingSetSize / 2**20, pmc.PagefileUsage / 2**20

steps = int(sys.argv[1]) if len(sys.argv) > 1 else 6000
t_start = time.perf_counter()
print("mem python start       ws/peak/commit MB: %.0f %.0f %.0f" % mem_mb())
import pygame
t_pg = time.perf_counter()
from solhvorf.game import Game
import solhvorf.states.run, solhvorf.states.hub, solhvorf.states.main_menu
t_imp = time.perf_counter()
print("mem after imports      ws/peak/commit MB: %.0f %.0f %.0f" % mem_mb())
g = Game(headless=True, audio=True)
t_game = time.perf_counter()
print("import pygame %.3f s, import solhvorf %.3f s, Game() %.3f s" % (t_pg - t_start, t_imp - t_pg, t_game - t_imp))
print("mem after Game()       ws/peak/commit MB: %.0f %.0f %.0f" % mem_mb())

times = []; tops = []
orig = g.step_frame
def timed(dt, ev):
    t = time.perf_counter(); r = orig(dt, ev); times.append((time.perf_counter() - t) * 1000.0)
    top = g.stack.top; tops.append(type(top).__name__ if top is not None else "-")
    return r
g.step_frame = timed
orig_boot = g._smoke_boot
def boot():
    t = time.perf_counter(); orig_boot(); 
    print("boot: %.3f s over %d frames (max frame %.1f ms)" % (time.perf_counter() - t, len(times), max(times)))
    print("mem after boot         ws/peak/commit MB: %.0f %.0f %.0f" % mem_mb())
    boot.n = len(times)
g._smoke_boot = boot
marks = {}
orig_tick = g.smoke_tick
t0 = time.perf_counter()
g.run(smoke_steps=steps)
total = time.perf_counter() - t0
print("mem after %d steps   ws/peak/commit MB: %.0f %.0f %.0f" % ((steps,) + mem_mb()))
ft = times[boot.n:]; tp = tops[boot.n:]
s = sorted(ft); n = len(s)
print("frames %d  total %.2f s  mean %.3f  p50 %.3f  p95 %.3f  p99 %.3f  p99.9 %.3f  max %.2f ms" % (
    n, total, sum(s) / n, s[n // 2], s[int(n * .95)], s[int(n * .99)], s[int(n * .999)], s[-1]))
print("frames > 8.3 ms: %d   > 16.6 ms: %d   > 33.3 ms: %d" % (sum(1 for x in ft if x > 8.3), sum(1 for x in ft if x > 16.6), sum(1 for x in ft if x > 33.3)))
worst = sorted(range(n), key=lambda i: -ft[i])[:25]
print("worst frames (index, ms, state on top after frame):")
for i in sorted(worst):
    print("  %6d  %7.2f  %s" % (i, ft[i], tp[i]))
by = {}
for x, t in zip(ft, tp):
    by.setdefault(t, []).append(x)
for t, xs in sorted(by.items()):
    xs.sort(); print("  %-22s n=%5d mean %.3f p95 %.3f max %.2f" % (t, len(xs), sum(xs) / len(xs), xs[int(len(xs) * .95)], xs[-1]))
