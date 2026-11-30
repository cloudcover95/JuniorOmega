"""Rolling robust z-score (median/MAD) scorer. Stdlib only, no I/O."""
from __future__ import annotations

from collections import deque
from statistics import median


class RollingMadScorer:
    """Scores each sample against the median/MAD of the previous `window` samples."""

    K = 1.4826  # MAD -> sigma for normal data

    def __init__(self, window: int = 32, min_samples: int = 8) -> None:
        if window < 3 or min_samples < 3 or min_samples > window:
            raise ValueError("need 3 <= min_samples <= window")
        self.window = window
        self.min_samples = min_samples
        self._buf: deque = deque(maxlen=window)

    def score(self, x: float) -> float:
        """Return robust z of x vs history (0.0 until warm), then add x."""
        z = 0.0
        if len(self._buf) >= self.min_samples:
            med = median(self._buf)
            mad = median(abs(v - med) for v in self._buf)
            scale = self.K * mad
            if scale > 0:
                z = (x - med) / scale
            elif x != med:
                z = float("inf") if x > med else float("-inf")
        self._buf.append(x)
        return z


def _selftest() -> None:
    s = RollingMadScorer(window=16, min_samples=8)
    zs = [s.score(10.0 + (i % 3) * 0.1) for i in range(20)]
    assert all(z == 0.0 or abs(z) < 5 for z in zs[:8])
    assert s.score(50.0) > 10
    try:
        RollingMadScorer(window=2)
    except ValueError:
        pass
    else:
        raise AssertionError("expected ValueError")
    print("rolling_mad selftest ok")


if __name__ == "__main__":
    _selftest()
