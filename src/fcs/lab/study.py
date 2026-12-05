"""The study: every design on every seed of a split, aggregated with paired comparisons."""
from __future__ import annotations

import sys
from collections import defaultdict

import numpy as np
from scipy import stats

from ..config import lab, world
from ..world.sim import Season

METRICS = ("fair_share", "lopsided_share", "smurf_lopsided", "cheat_exposure", "afk_exposure", "retention",
           "honest_games", "abusers_banned", "days_to_ban", "false_bans_per_10k", "honest_shadow_days_per_1k",
           "review_precision", "review_backlog", "online_auc", "online_auc_before_shock", "online_auc_after_shock",
           "offline_auc", "promotions", "rejections", "drift_retrains")


def _ci(x: list[float]) -> dict:
    a = np.asarray([v for v in x if v is not None], dtype=float)
    if len(a) == 0:
        return {"mean": None, "lo": None, "hi": None, "n": 0}
    m = float(a.mean())
    if len(a) < 2:
        return {"mean": m, "lo": m, "hi": m, "n": len(a)}
    h = float(stats.t.ppf(0.975, len(a) - 1) * a.std(ddof=1) / np.sqrt(len(a)))
    return {"mean": m, "lo": m - h, "hi": h + m, "n": len(a)}


def run_split(split: str) -> dict:
    L, W = lab(), world()
    runs: dict[str, list[dict]] = defaultdict(list)
    for seed in L["seeds"][split]:
        for name, d in L["designs"].items():
            r = Season(W, L, d, split, seed).run()
            runs[name].append(r)
            print(f"[{split}] seed {seed} {name:26s} fair {r['fair_share']:.3f} cheat exposure "
                  f"{r['cheat_exposure']:.3f} retention {r['retention']:.3f}", file=sys.stderr)
    return aggregate(split, L, runs)


def aggregate(split: str, L: dict, runs: dict[str, list[dict]]) -> dict:
    prim, base = L["primary"], L["baseline"]
    out = {"split": split, "seeds": L["seeds"][split], "designs": {}, "paired": {}}
    for name, rs in runs.items():
        out["designs"][name] = {k: _ci([r[k] for r in rs]) for k in METRICS}
    def rel(metric, a, b, higher_better=True):
        vals = []
        for x, y in zip(runs[a], runs[b], strict=False):
            if y[metric]:
                vals.append((x[metric] - y[metric]) / y[metric] * (1 if higher_better else -1))
        return _ci(vals)
    def diff(metric, a, b):
        return _ci([x[metric] - y[metric] for x, y in zip(runs[a], runs[b], strict=False)])
    p = out["paired"]
    p["fair_vs_today"] = diff("fair_share", prim, base)
    p["retention_vs_today"] = diff("retention", prim, base)
    p["games_vs_today"] = rel("honest_games", prim, base)
    p["cheat_exposure_vs_today"] = rel("cheat_exposure", prim, base, higher_better=False)
    p["cheat_exposure_vs_rules"] = rel("cheat_exposure", prim, "ratings_rules", higher_better=False)
    p["false_bans_vs_rules"] = diff("false_bans_per_10k", prim, "ratings_rules")
    p["auc_after_shock_vs_frozen"] = diff("online_auc_after_shock", prim, "platform_frozen")
    p["cheat_exposure_vs_frozen"] = rel("cheat_exposure", prim, "platform_frozen", higher_better=False)
    p["cheat_exposure_vs_no_shadow"] = rel("cheat_exposure", prim, "platform_no_shadow_pool", higher_better=False)
    p["cheat_exposure_vs_leaky"] = rel("cheat_exposure", prim, "platform_leaky_features", higher_better=False)
    p["fair_vs_rep_matchmaking"] = diff("fair_share", prim, "platform_rep_matchmaking")
    p["leaky_offline_minus_online"] = _ci([r["offline_auc"] - r["online_auc"] for r in runs["platform_leaky_features"]])
    p["platform_offline_minus_online"] = _ci([r["offline_auc"] - r["online_auc"] for r in runs[prim]])
    out["timeline"] = {name: [{"day": d["day"], "online_auc": d["online_auc"], "psi": d["psi"],
                               "shadowed_honest": d["shadowed_honest"], "shadowed_abusers": d["shadowed_abusers"]}
                              for d in rs[0]["daily"]] for name, rs in runs.items() if rs[0]["daily"]}
    out["shock_days"] = [s["day"] for s in world()["shocks"][split]]
    return out
