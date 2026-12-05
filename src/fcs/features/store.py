"""A small feature store: one offline log of daily per-player aggregates and one online store kept up to date
incrementally, as a real serving store would be.

- Offline, `as_of(day)` uses only days before `day`: point-in-time correct, so training rows never see the future.
- `leaky_as_of(day)` is the classic mistake, a window centred on the label day that includes days after it.
- Online, `OnlineStore` adds each new day and drops the day that falls out of the window. It must agree with the
  offline `as_of` exactly (tests/test_features.py), or the model would be served different numbers than it was
  trained on.
"""
from __future__ import annotations

import numpy as np

RAW = ("games", "perfect_sum", "lag_sum", "idle_sum", "wins", "reports")
FEATURES = ("perfect_release", "lag_spikes", "idle_rate", "games_per_day", "win_rate", "reports")


def to_features(sums: np.ndarray, window: int) -> np.ndarray:
    """sums [n, RAW] -> features [n, FEATURES]; rows with no games get NaN."""
    g = sums[:, 0]
    with np.errstate(invalid="ignore", divide="ignore"):
        out = np.stack([sums[:, 1] / g, sums[:, 2] / g, sums[:, 3] / g, g / window, sums[:, 4] / g, sums[:, 5]], 1)
    out[g == 0] = np.nan
    return out


class OfflineLog:
    def __init__(self, cap: int):
        self.cap = cap
        self.days: dict[int, tuple[np.ndarray, np.ndarray]] = {}

    def write(self, day: int, ids: np.ndarray, sums: np.ndarray) -> None:
        self.days[day] = (ids.copy(), sums.copy())

    def _sum(self, lo: int, hi: int) -> np.ndarray:
        acc = np.zeros((self.cap, len(RAW)))
        for d in range(lo, hi):
            if d in self.days:
                ids, s = self.days[d]
                np.add.at(acc, ids, s)
        return acc

    def as_of(self, day: int, window: int) -> np.ndarray:
        """Point-in-time features from days [day - window, day)."""
        return to_features(self._sum(day - window, day), window)

    def leaky_as_of(self, day: int, window: int) -> np.ndarray:
        """Wrong on purpose: a window centred on `day`, so it includes what happened afterwards."""
        half = window // 2
        return to_features(self._sum(day - half, day + window - half), window)


class OnlineStore:
    """Rolling sums for the last `window` days, updated once a day."""

    def __init__(self, cap: int, window: int):
        self.window = window
        self.sums = np.zeros((cap, len(RAW)))
        self.days: dict[int, tuple[np.ndarray, np.ndarray]] = {}

    def write(self, day: int, ids: np.ndarray, sums: np.ndarray) -> None:
        np.add.at(self.sums, ids, sums)
        self.days[day] = (ids.copy(), sums.copy())
        old = day - self.window
        if old in self.days:
            oid, os_ = self.days.pop(old)
            np.subtract.at(self.sums, oid, os_)

    def read(self) -> np.ndarray:
        """Features as they stand for scoring tomorrow."""
        return to_features(self.sums.copy(), self.window)
