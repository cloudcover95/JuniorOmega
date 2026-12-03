"""P-squared streaming quantile estimator (Jain & Chlamtac, 1985). Stdlib only, O(1) memory."""
from __future__ import annotations
import random


class P2Quantile:
    def __init__(self, p: float = 0.5) -> None:
        if not 0.0 < p < 1.0:
            raise ValueError("p must be in (0, 1)")
        self.p = p
        self._init: list[float] = []
        self.q: list[float] = []
        self.n = [0, 1, 2, 3, 4]
        self.np = [0.0, 2 * p, 4 * p, 2 + 2 * p, 4.0]
        self.dn = [0.0, p / 2, p, (1 + p) / 2, 1.0]

    def update(self, x: float) -> None:
        if len(self._init) < 5:
            self._init.append(float(x))
            if len(self._init) == 5:
                self.q = sorted(self._init)
            return
        q, n = self.q, self.n
        if x < q[0]:
            q[0] = x
            k = 0
        elif x >= q[4]:
            q[4] = x
            k = 3
        else:
            k = 0
            while x >= q[k + 1]:
                k += 1
        for i in range(k + 1, 5):
            n[i] += 1
        for i in range(5):
            self.np[i] += self.dn[i]
        for i in (1, 2, 3):
            d = self.np[i] - n[i]
            if (d >= 1 and n[i + 1] - n[i] > 1) or (d <= -1 and n[i - 1] - n[i] < -1):
                s = 1 if d > 0 else -1
                cand = self._parabolic(i, s)
                if not q[i - 1] < cand < q[i + 1]:
                    cand = q[i] + s * (q[i + s] - q[i]) / (n[i + s] - n[i])
                q[i] = cand
                n[i] += s

    def _parabolic(self, i: int, s: int) -> float:
        q, n = self.q, self.n
        return q[i] + s / (n[i + 1] - n[i - 1]) * (
            (n[i] - n[i - 1] + s) * (q[i + 1] - q[i]) / (n[i + 1] - n[i])
            + (n[i + 1] - n[i] - s) * (q[i] - q[i - 1]) / (n[i] - n[i - 1])
        )

    def value(self) -> float:
        if len(self._init) < 5:
            if not self._init:
                raise ValueError("no data")
            s = sorted(self._init)
            return s[min(len(s) - 1, int(self.p * len(s)))]
        return self.q[2]


def _selftest() -> None:
    rng = random.Random(7)
    for p in (0.5, 0.9, 0.99):
        est = P2Quantile(p)
        data = [rng.random() for _ in range(20000)]
        for x in data:
            est.update(x)
        exact = sorted(data)[int(p * len(data))]
        assert abs(est.value() - exact) < 0.02, (p, est.value(), exact)
    e = P2Quantile(0.5)
    for x in (3, 1, 2):
        e.update(x)
    assert e.value() == 2
    print("p2_quantile selftest ok")


if __name__ == "__main__":
    _selftest()
