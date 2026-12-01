"""EWMA control chart: exponentially weighted moving average drift detector.

Pure stdlib, additive module. Run `python ewma_chart.py` for a self-check.
"""
from __future__ import annotations

import math
import random
from dataclasses import dataclass
from typing import Iterable, List


@dataclass
class EwmaPoint:
    index: int
    value: float
    ewma: float
    ucl: float
    lcl: float
    alarm: bool


class EwmaChart:
    """EWMA chart with exact time-varying control limits."""

    def __init__(self, mean: float, sigma: float, lam: float = 0.2, width: float = 3.0):
        if not (0.0 < lam <= 1.0):
            raise ValueError("lam must be in (0, 1]")
        if sigma <= 0.0:
            raise ValueError("sigma must be > 0")
        if width <= 0.0:
            raise ValueError("width must be > 0")
        self.mean, self.sigma, self.lam, self.width = mean, sigma, lam, width
        self._z = mean
        self._n = 0

    def update(self, x: float) -> EwmaPoint:
        self._n += 1
        self._z = self.lam * x + (1.0 - self.lam) * self._z
        var = (self.lam / (2.0 - self.lam)) * (1.0 - (1.0 - self.lam) ** (2 * self._n))
        half = self.width * self.sigma * math.sqrt(var)
        ucl, lcl = self.mean + half, self.mean - half
        return EwmaPoint(self._n - 1, x, self._z, ucl, lcl, not (lcl <= self._z <= ucl))

    def run(self, xs: Iterable[float]) -> List[EwmaPoint]:
        return [self.update(x) for x in xs]


def _selftest() -> None:
    rng = random.Random(7)
    calm = [rng.gauss(0, 1) for _ in range(200)]
    pts = EwmaChart(0.0, 1.0, 0.2, 3.0).run(calm)
    assert sum(p.alarm for p in pts) <= 2, "too many false alarms"
    shifted = calm[:100] + [rng.gauss(1.5, 1) for _ in range(100)]
    pts = EwmaChart(0.0, 1.0, 0.2, 3.0).run(shifted)
    first = next((p.index for p in pts if p.alarm), None)
    assert first is not None and first >= 100, "shift not detected after onset"
    assert pts[0].ucl < pts[-1].ucl, "limits should widen to steady state"
    try:
        EwmaChart(0, 1, lam=0)
    except ValueError:
        pass
    else:
        raise AssertionError("bad lam accepted")
    print("ewma_chart selftest ok, first alarm at", first)


if __name__ == "__main__":
    _selftest()
