"""Matchmakers and ratings. Each takes the players queued in one slot and returns lobbies of six, team A in
columns 0-2 and team B in columns 3-5.

- rep: groups players by rep (games played plus wins), the progression number players see. Rep rewards time, so
  a strong newcomer or a smurf lands among beginners.
- elo: sorts by an Elo-style rating with a fixed step; teams split at random.
- skill: an uncertainty-aware rating (new accounts move fast, settled ones slowly) and the team split, of the ten
  possible, whose predicted win chance is closest to 50%.
"""
from __future__ import annotations

import itertools

import numpy as np

SPLITS = np.array([[0, *c] for c in itertools.combinations(range(1, 6), 2)])            # team A always has slot 0
OTHER = np.array([[i for i in range(6) if i not in s] for s in SPLITS])


def sigmoid(x):
    return 1.0 / (1.0 + np.exp(-x))


def _chunk(order: np.ndarray, ids: np.ndarray) -> np.ndarray:
    k = len(ids) // 6
    return ids[order][: k * 6].reshape(k, 6)


def form(kind: str, ids: np.ndarray, pop, cfg: dict, scale: float, rng: np.random.Generator) -> np.ndarray:
    if len(ids) < 6:
        return np.zeros((0, 6), int)
    if kind == "rep":
        key = np.floor(pop.rep[ids] / cfg["rep_bucket"]) + rng.random(len(ids)) * 0.5
        lob = _chunk(np.argsort(key, kind="stable"), ids)
        return _shuffle_rows(lob, rng)
    if kind == "elo":
        lob = _chunk(np.argsort(pop.rating[ids] + rng.normal(0, 1e-6, len(ids))), ids)
        return _shuffle_rows(lob, rng)
    if kind == "skill":
        lob = _chunk(np.argsort(pop.rating[ids] + rng.normal(0, 1e-6, len(ids))), ids)
        return balance(lob, pop.rating, scale)
    raise ValueError(kind)


def _shuffle_rows(lob: np.ndarray, rng: np.random.Generator) -> np.ndarray:
    if len(lob) == 0:
        return lob
    perm = np.argsort(rng.random(lob.shape), axis=1)
    return np.take_along_axis(lob, perm, 1)


def balance(lob: np.ndarray, rating: np.ndarray, scale: float) -> np.ndarray:
    """Picks, per lobby, the split whose predicted win chance is closest to 50%."""
    if len(lob) == 0:
        return lob
    r = rating[lob]                                                                     # [k, 6]
    diff = r[:, SPLITS].mean(-1) - r[:, OTHER].mean(-1)                                 # [k, 10]
    best = np.abs(sigmoid(scale * diff) - 0.5).argmin(1)
    order = np.concatenate([SPLITS[best], OTHER[best]], 1)
    return np.take_along_axis(lob, order, 1)


def predicted_win(lob: np.ndarray, rating: np.ndarray, scale: float) -> np.ndarray:
    return sigmoid(scale * (rating[lob[:, :3]].mean(1) - rating[lob[:, 3:]].mean(1)))


def update(kind: str, lob: np.ndarray, win_a: np.ndarray, pop, cfg: dict, scale: float) -> None:
    """Rating update after a slot's games. Elo for rep and elo designs; uncertainty-aware for skill."""
    if len(lob) == 0:
        return
    exp_a = predicted_win(lob, pop.rating, scale)
    delta = win_a.astype(float) - exp_a                                                 # [k]
    sign = np.concatenate([np.ones((len(lob), 3)), -np.ones((len(lob), 3))], 1)
    if kind == "skill":
        step = cfg["skill_k"] * pop.rating_var[lob]
        np.add.at(pop.rating, lob, step * sign * delta[:, None])
        pop.rating_var[lob] = np.maximum(cfg["skill_var_floor"], pop.rating_var[lob] * cfg["skill_var_decay"])
    else:
        np.add.at(pop.rating, lob, cfg["elo_k"] * sign * delta[:, None])
