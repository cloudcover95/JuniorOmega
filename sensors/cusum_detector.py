"""Two-sided tabular CUSUM change detector (stdlib only, additive)."""
from __future__ import annotations

import random


class Cusum:
    def __init__(self, target: float, k: float, h: float):
        if k < 0 or h <= 0:
            raise ValueError("require k>=0, h>0")
        self.target, self.k, self.h = target, k, h
        self.hi = 0.0
        self.lo = 0.0

    def update(self, x: float) -> int:
        """Return +1 on upward shift, -1 on downward shift, 0 otherwise."""
        self.hi = max(0.0, self.hi + (x - self.target) - self.k)
        self.lo = max(0.0, self.lo + (self.target - x) - self.k)
        if self.hi > self.h:
            self.hi = self.lo = 0.0
            return 1
        if self.lo > self.h:
            self.hi = self.lo = 0.0
            return -1
        return 0


def _selftest() -> None:
    rnd = random.Random(3)
    c = Cusum(0.0, 0.5, 5.0)
    assert all(c.update(rnd.gauss(0, 0.3)) == 0 for _ in range(300))
    up = next((i for i in range(200) if c.update(rnd.gauss(2, 1)) == 1), None)
    assert up is not None and up < 30, up
    c = Cusum(0.0, 0.5, 5.0)
    dn = next((i for i in range(200) if c.update(rnd.gauss(-2, 1)) == -1), None)
    assert dn is not None and dn < 30, dn
    try:
        Cusum(0, -1, 1)
    except ValueError:
        pass
    else:
        raise AssertionError
    print("cusum_detector selftest ok")


if __name__ == "__main__":
    _selftest()
