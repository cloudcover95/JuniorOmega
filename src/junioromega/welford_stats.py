"""Welford online mean/variance with z-score outlier flagging (stdlib only).

Numerically stable single-pass statistics for sensor streams.
Run `python welford_stats.py` for the built-in self-check.
"""
from __future__ import annotations

import math
import random
from dataclasses import dataclass


@dataclass
class Welford:
    n: int = 0
    mean: float = 0.0
    m2: float = 0.0

    def update(self, x: float) -> None:
        self.n += 1
        d = x - self.mean
        self.mean += d / self.n
        self.m2 += d * (x - self.mean)

    @property
    def variance(self) -> float:
        return self.m2 / (self.n - 1) if self.n > 1 else 0.0

    @property
    def std(self) -> float:
        return math.sqrt(self.variance)

    def zscore(self, x: float) -> float:
        s = self.std
        return 0.0 if s == 0.0 else (x - self.mean) / s

    def is_outlier(self, x: float, threshold: float = 4.0, warmup: int = 10) -> bool:
        return self.n >= warmup and abs(self.zscore(x)) > threshold


def _selftest() -> None:
    rng = random.Random(7)
    xs = [rng.gauss(5.0, 2.0) for _ in range(500)]
    w = Welford()
    for x in xs:
        w.update(x)
    mean = sum(xs) / len(xs)
    var = sum((x - mean) ** 2 for x in xs) / (len(xs) - 1)
    assert abs(w.mean - mean) < 1e-9
    assert abs(w.variance - var) < 1e-9
    assert w.is_outlier(5.0 + 2.0 * 12)
    assert not w.is_outlier(5.0)
    assert not Welford().is_outlier(1e9)
    print("welford_stats selftest ok")


if __name__ == "__main__":
    _selftest()
