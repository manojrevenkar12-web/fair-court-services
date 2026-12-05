"""Players and their hidden truth: skill, kind (honest, smurf or one of three abusers) and habits.

Kinds: 0 honest, 1 smurf (strong player on a fresh account), 2 macro (perfect-release script), 3 lag (lag
switch), 4 farm (AFK rep farming). Abusers are kinds 2-4; smurfs are a matchmaking problem, not abuse.
"""
from __future__ import annotations

from dataclasses import dataclass, field

import numpy as np

HONEST, SMURF, MACRO, LAG, FARM = 0, 1, 2, 3, 4
KIND_NAMES = ("honest", "smurf", "macro", "lag", "farm")
ABUSE = (MACRO, LAG, FARM)
CHEAT = (MACRO, LAG)


@dataclass
class Population:
    cap: int
    n: int = 0
    kind: np.ndarray = field(init=False)
    skill: np.ndarray = field(init=False)
    bad_conn: np.ndarray = field(init=False)
    casual: np.ndarray = field(init=False)
    p_active: np.ndarray = field(init=False)
    games_mean: np.ndarray = field(init=False)
    peak: np.ndarray = field(init=False)
    joined: np.ndarray = field(init=False)
    alive: np.ndarray = field(init=False)
    banned_day: np.ndarray = field(init=False)
    churned_day: np.ndarray = field(init=False)
    rep: np.ndarray = field(init=False)
    rating: np.ndarray = field(init=False)
    rating_var: np.ndarray = field(init=False)
    frustration: np.ndarray = field(init=False)
    shadow: np.ndarray = field(init=False)
    cleared_until: np.ndarray = field(init=False)

    def __post_init__(self) -> None:
        c = self.cap
        self.kind = np.zeros(c, np.int8)
        self.skill = np.zeros(c)
        self.bad_conn = np.zeros(c, bool)
        self.casual = np.zeros(c, bool)
        self.p_active = np.zeros(c)
        self.games_mean = np.zeros(c)
        self.peak = np.zeros(c)
        self.joined = np.zeros(c, int)
        self.alive = np.zeros(c, bool)
        self.banned_day = np.full(c, 10**6)
        self.churned_day = np.full(c, 10**6)
        self.rep = np.zeros(c)
        self.rating = np.zeros(c)
        self.rating_var = np.ones(c)
        self.frustration = np.zeros(c)
        self.shadow = np.zeros(c, bool)
        self.cleared_until = np.full(c, -10**6)

    @property
    def abuser(self) -> np.ndarray:
        return np.isin(self.kind[: self.n], ABUSE)

    def add(self, w: dict, kinds: np.ndarray, day: int, rng: np.random.Generator, veteran: bool) -> np.ndarray:
        """Adds players of the given kinds; returns their ids."""
        k = len(kinds)
        if self.n + k > self.cap:
            raise RuntimeError("population capacity exceeded; raise cap")
        ids = np.arange(self.n, self.n + k)
        self.n += k
        h = w["honest"]
        self.kind[ids] = kinds
        mean = 0.0 if veteran else float(h["new_skill_mean"])
        self.skill[ids] = rng.normal(mean, 1.0, k)
        smurf = kinds == SMURF
        self.skill[ids[smurf]] = rng.normal(0.3, 0.8, smurf.sum()) + float(w["kinds"]["smurf"]["skill_bonus"])
        self.bad_conn[ids] = (kinds == HONEST) & (rng.random(k) < h["bad_connection_share"])
        self.casual[ids] = (kinds == HONEST) & (rng.random(k) < h["casual_share"])
        lo, hi = h["active_prob"]
        self.p_active[ids] = rng.uniform(lo, hi, k)
        self.games_mean[ids] = h["games_mean"]
        self.peak[ids] = rng.normal(h["peak_hour"], 2.5, k)
        abuse = np.isin(kinds, ABUSE)
        self.p_active[ids[abuse]] = 0.85
        self.games_mean[ids[abuse]] = 4.0
        farm = kinds == FARM
        self.games_mean[ids[farm]] = float(w["kinds"]["farm"]["games_per_day"])
        self.peak[ids[farm]] = rng.normal(4, 2, farm.sum())                 # farms run when queues are quiet
        self.joined[ids] = day
        self.alive[ids] = True
        if veteran:
            self.rep[ids] = np.maximum(0, rng.uniform(0, 800, k) + 100 * self.skill[ids])
            self.rep[ids[smurf]] = rng.uniform(0, 50, smurf.sum())
            self.rating[ids] = 0.0
        return ids


def draw_kinds(w: dict, n: int, rng: np.random.Generator, only: tuple[int, ...] | None = None) -> np.ndarray:
    shares = np.array([w["kinds"][k]["share"] for k in KIND_NAMES], dtype=float)
    if only is not None:
        shares = np.where(np.isin(np.arange(len(shares)), only), shares, 0.0)
    shares /= shares.sum()
    return rng.choice(len(KIND_NAMES), size=n, p=shares).astype(np.int8)
