"""ObjectPool: endurnýtir hluti (skot, damage numbers) í stað nýrra (kafli 24).

`created` fer aldrei yfir `size`. Poolið kallar ekki á reset(): kallandinn
gerir það við úthlutun.
"""


class ObjectPool:
    def __init__(self, factory, size):
        self.factory = factory
        self.size = int(size)
        self.created = 0
        self.active = []            # í notkun, elsti fremst
        self._free = []

    def __len__(self):
        return len(self.active)

    def __iter__(self):
        return iter(list(self.active))

    def acquire(self, steal=None):
        """Laus hlutur; annars nýr ef pláss; annars elsti virki sem steal() leyfir; annars None."""
        if self._free:
            obj = self._free.pop()
        elif self.created < self.size:
            obj = self.factory()
            self.created += 1
        elif steal is not None:
            for i, cand in enumerate(self.active):
                if steal(cand):
                    del self.active[i]
                    self.active.append(cand)
                    return cand
            return None
        else:
            return None
        self.active.append(obj)
        return obj

    def release(self, obj):
        for i, cand in enumerate(self.active):
            if cand is obj:
                del self.active[i]
                self._free.append(obj)
                return

    def release_dead(self):
        if all(getattr(o, "alive", True) for o in self.active):
            return 0
        keep, dead = [], []
        for o in self.active:
            (keep if getattr(o, "alive", True) else dead).append(o)
        self.active = keep
        self._free.extend(dead)
        return len(dead)
