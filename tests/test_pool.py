"""ObjectPool (kafli 24; kafli 27)."""

from solhvorf.config import POOLS
from solhvorf.core.pool import ObjectPool
from solhvorf.entities.projectile import Projectile


class Thing:
    def __init__(self):
        self.alive = True
        self.tag = None


def test_acquire_release_reuses_same_object():
    pool = ObjectPool(Thing, 4)
    a = pool.acquire()
    pool.release(a)
    b = pool.acquire()
    assert b is a
    assert pool.created == 1


def test_never_creates_more_than_size():
    made = []

    def factory():
        made.append(1)
        return Thing()

    pool = ObjectPool(factory, POOLS["projectiles"])
    assert pool.size == 256
    got = [pool.acquire() for _ in range(300)]
    real = [g for g in got if g is not None]
    assert len(real) == 256
    assert got[256:] == [None] * 44
    assert pool.created == 256
    assert len(made) == 256
    assert len({id(g) for g in real}) == 256
    assert len(pool.active) == 256


def test_steal_reuses_oldest_allowed():
    pool = ObjectPool(Thing, 3)
    a, b, c = pool.acquire(), pool.acquire(), pool.acquire()
    a.tag, b.tag, c.tag = "player", "enemy", "enemy"
    got = pool.acquire(steal=lambda o: o.tag == "enemy")
    assert got is b                     # elsti sem má endurnýta (a er ekki leyfður)
    assert pool.active == [a, c, b]     # færður aftast
    assert pool.created == 3
    got2 = pool.acquire(steal=lambda o: o.tag == "enemy")
    assert got2 is c
    assert pool.acquire(steal=lambda o: False) is None


def test_release_dead_returns_dead():
    pool = ObjectPool(Thing, 5)
    items = [pool.acquire() for _ in range(4)]
    items[1].alive = False
    items[3].alive = False
    assert pool.release_dead() == 2
    assert pool.active == [items[0], items[2]]
    again = pool.acquire()
    assert again in (items[1], items[3])
    assert pool.created == 4


def test_release_inactive_does_nothing():
    pool = ObjectPool(Thing, 2)
    a = pool.acquire()
    pool.release(a)
    pool.release(a)                     # tvisvar: ekkert gerist
    pool.release(Thing())               # aldrei úr poolinu
    assert pool.active == []
    b = pool.acquire()
    c = pool.acquire()
    assert b is a and c is not a
    assert pool.acquire() is None


def test_projectile_pool_reset():
    pool = ObjectPool(Projectile, 2)
    p = pool.acquire()
    assert not p.alive
    p.reset((10, 10), (100, 0), 9, "player", 2, 190)
    assert p.alive and p.traveled == 0 and p.hit_ids == set()
    p.alive = False
    pool.release_dead()
    q = pool.acquire()
    assert q is p
    q.reset((0, 0), (0, 50), 1, "enemy", 3, 100)
    assert q.owner == "enemy" and q.alive and q.damage == 1
