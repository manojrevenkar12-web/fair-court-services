"""The integrity model, its registry and drift checks.

- Model: gradient-boosted trees on the six player features, trained on review verdicts (labels people produced,
  with their mistakes), not on the answer key.
- Registry: one champion. A retrained challenger first scores in shadow; it replaces the champion only if its AUC
  on the players reviewed during the shadow days is no worse than the champion's by more than a margin.
- Drift: population stability index (PSI) of each feature against the champion's training data.
"""
from __future__ import annotations

from dataclasses import dataclass, field

import numpy as np
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.metrics import roc_auc_score


@dataclass
class Model:
    clf: HistGradientBoostingClassifier
    trained_day: int
    reference: np.ndarray            # the scored population's features when it was trained, for drift
    offline_auc: float | None        # on a held-back part of its own training rows

    def score(self, x: np.ndarray) -> np.ndarray:
        return self.clf.predict_proba(np.nan_to_num(x, nan=0.0))[:, 1]


def train(x: np.ndarray, y: np.ndarray, day: int, seed: int) -> Model | None:
    ok = ~np.isnan(x).any(1)
    x, y = x[ok], y[ok]
    if len(y) < 40 or y.min() == y.max():
        return None
    rng = np.random.default_rng([seed, day])
    hold = rng.random(len(y)) < 0.25
    off = None
    if hold.sum() > 10 and len(set(y[hold])) == 2 and len(set(y[~hold])) == 2:
        c = HistGradientBoostingClassifier(max_iter=120, learning_rate=0.08, random_state=0).fit(x[~hold], y[~hold])
        off = float(roc_auc_score(y[hold], c.predict_proba(x[hold])[:, 1]))
    clf = HistGradientBoostingClassifier(max_iter=120, learning_rate=0.08, random_state=0).fit(x, y)
    return Model(clf, day, x.copy(), off)


def psi(ref: np.ndarray, cur: np.ndarray, bins: int = 10) -> float:
    ref, cur = ref[~np.isnan(ref)], cur[~np.isnan(cur)]
    if len(ref) < 50 or len(cur) < 50:
        return 0.0
    edges = np.unique(np.quantile(ref, np.linspace(0, 1, bins + 1)))
    if len(edges) < 3:
        return 0.0
    edges[0], edges[-1] = -np.inf, np.inf
    p = np.histogram(ref, edges)[0] / len(ref) + 1e-4
    q = np.histogram(cur, edges)[0] / len(cur) + 1e-4
    return float(((q - p) * np.log(q / p)).sum())


def max_psi(model: Model, cur: np.ndarray) -> float:
    return max(psi(model.reference[:, j], cur[:, j]) for j in range(cur.shape[1]))


def auc(y: np.ndarray, s: np.ndarray) -> float | None:
    return float(roc_auc_score(y, s)) if len(y) > 5 and 0 < y.sum() < len(y) else None


@dataclass
class Registry:
    champion: Model | None = None
    challenger: Model | None = None
    challenger_since: int | None = None
    log: list[dict] = field(default_factory=list)

    def propose(self, model: Model, day: int, reason: str) -> None:
        self.challenger, self.challenger_since = model, day
        self.log.append({"day": day, "event": "challenger", "reason": reason, "offline_auc": model.offline_auc})

    def decide(self, day: int, x: np.ndarray, y: np.ndarray, shadow_days: int, margin: float) -> None:
        """After the shadow days, promote or reject the challenger on players reviewed meanwhile."""
        if self.challenger is None or day - self.challenger_since < shadow_days:
            return
        if self.champion is None:
            self.champion, self.challenger = self.challenger, None
            self.log.append({"day": day, "event": "promoted", "reason": "first model"})
            return
        a_ch = auc(y, self.champion.score(x)) if len(y) else None
        a_new = auc(y, self.challenger.score(x)) if len(y) else None
        if a_new is not None and (a_ch is None or a_new >= a_ch - margin):
            self.champion = self.challenger
            self.log.append({"day": day, "event": "promoted", "champion_auc": a_ch, "challenger_auc": a_new})
        else:
            self.log.append({"day": day, "event": "rejected", "champion_auc": a_ch, "challenger_auc": a_new})
        self.challenger = None
