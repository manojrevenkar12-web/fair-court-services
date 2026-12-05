"""Builds README.md and web/public/data/report.json from reports/. Never edit those two files by hand."""
from __future__ import annotations

import json
import re
import sys

import yaml

from ..config import lab
from ..paths import CONFIG, REPORTS, ROOT, WEB_DATA
from . import lock
from .contract import evaluate

NAMES = {
    "today": "Today's setup",
    "ratings_rules": "Ratings + rules",
    "platform": "**Platform**",
    "platform_frozen": "Platform, model never retrained",
    "platform_no_shadow_pool": "Platform, no shadow pool",
    "platform_leaky_features": "Platform, leaky training features",
    "platform_rep_matchmaking": "Platform integrity, rep matchmaking",
}
WHAT = {
    "today": "Matchmaking by rep; review when a player gets 3 reports in a week",
    "ratings_rules": "Elo ratings; fixed thresholds on telemetry send players to review",
    "platform": "Uncertainty-aware ratings and balanced teams; integrity model with shadow pool, review gate, "
                "drift-triggered retraining and a shadow-tested registry",
    "platform_frozen": "As the platform, but the first model is never replaced",
    "platform_no_shadow_pool": "As the platform, but suspects keep playing normal games until reviewed",
    "platform_leaky_features": "As the platform, but trained on features that include days after each review",
    "platform_rep_matchmaking": "The platform's integrity with today's rep matchmaking",
}


def _load(name: str) -> dict | None:
    p = REPORTS / f"{name}.json"
    return json.loads(p.read_text(encoding="utf-8")) if p.exists() else None


def pct(v, d: int = 1) -> str:
    return "–" if v is None else f"{100 * v:.{d}f}%"


def pts(v, d: int = 1) -> str:
    return "–" if v is None else f"{'+' if v >= 0 else '−'}{abs(100 * v):.{d}f} pts"


def num(v, d: int = 2) -> str:
    return "–" if v is None else f"{v:,.{d}f}"


def _table(head, rows, right=None) -> str:
    right = right if right is not None else set(range(1, len(head)))
    rule = "|" + "|".join("---:" if i in right else "---" for i in range(len(head))) + "|"
    return "\n".join(["| " + " | ".join(head) + " |", rule] + ["| " + " | ".join(r) + " |" for r in rows])


def m(r: dict, design: str, key: str):
    return r["designs"][design][key]["mean"]


def matchmaking_table(r: dict) -> str:
    rows = [[NAMES[k], pct(m(r, k, "fair_share")), pct(m(r, k, "lopsided_share")), pct(m(r, k, "smurf_lopsided"), 0),
             pct(m(r, k, "retention")), f"{m(r, k, 'honest_games') / 1e3:,.0f}k"] for k in r["designs"]]
    return _table(["Design", "Fair games", "Lopsided games", "Lopsided when a smurf plays", "Honest players kept",
                   "Honest player-games"], rows)


def integrity_table(r: dict) -> str:
    rows = []
    for k in r["designs"]:
        rows.append([NAMES[k], pct(m(r, k, "cheat_exposure")), pct(m(r, k, "afk_exposure")),
                     pct(m(r, k, "abusers_banned"), 0), num(m(r, k, "days_to_ban"), 1),
                     num(m(r, k, "false_bans_per_10k"), 1), num(m(r, k, "honest_shadow_days_per_1k"), 0),
                     pct(m(r, k, "review_precision"), 0), num(m(r, k, "review_backlog"), 0)])
    return _table(["Design", "Honest games vs a cheater", "With an AFK farmer", "Abusers banned", "Days to ban",
                   "False bans per 10k", "Honest days in shadow pool per 1k", "Reviews that were abusers",
                   "Left in review queue per day"], rows)


def mlops_table(r: dict) -> str:
    rows = []
    for k in r["designs"]:
        if m(r, k, "online_auc") is None:
            continue
        rows.append([NAMES[k], num(m(r, k, "offline_auc"), 3), num(m(r, k, "online_auc_before_shock"), 3),
                     num(m(r, k, "online_auc_after_shock"), 3), num(m(r, k, "promotions"), 1),
                     num(m(r, k, "rejections"), 1), num(m(r, k, "drift_retrains"), 1)])
    return _table(["Design", "AUC offline (own training data)", "AUC live, before the shock", "AUC live, after",
                   "Models promoted", "Rejected in shadow", "Retrains started by drift"], rows)


def paired_table(r: dict) -> str:
    label = {
        "fair_vs_today": ("Fair games, platform minus today", "pts"),
        "fair_vs_rep_matchmaking": ("Fair games, skill minus rep matchmaking (same integrity)", "pts"),
        "retention_vs_today": ("Honest players kept, platform minus today", "pts"),
        "games_vs_today": ("Honest player-games, platform vs today", "rel"),
        "cheat_exposure_vs_today": ("Fewer games against a cheater than today", "rel"),
        "cheat_exposure_vs_rules": ("Fewer games against a cheater than ratings + rules", "rel"),
        "cheat_exposure_vs_frozen": ("Fewer games against a cheater than a frozen model", "rel"),
        "cheat_exposure_vs_no_shadow": ("Fewer games against a cheater than without the shadow pool", "rel"),
        "cheat_exposure_vs_leaky": ("Fewer games against a cheater than with leaky features", "rel"),
        "false_bans_vs_rules": ("False bans per 10k, platform minus rules", "abs"),
        "auc_after_shock_vs_frozen": ("Live AUC after the shock, platform minus frozen", "abs"),
        "leaky_offline_minus_online": ("Leaky model: offline AUC minus live AUC", "abs"),
        "platform_offline_minus_online": ("Platform: offline AUC minus live AUC", "abs"),
    }
    rows = []
    for k, (lab_, kind) in label.items():
        v = r["paired"][k]
        f = (lambda x: pts(x)) if kind == "pts" else (lambda x: pct(x)) if kind == "rel" else (lambda x: num(x, 3))
        rows.append([lab_, f(v["mean"]), f"{f(v['lo'])} to {f(v['hi'])}"])
    return _table(["Comparison (same seeds)", "Mean", "95% interval"], rows)


def serving_table(s: dict | None) -> str:
    if not s:
        return "_Run `fcs serving`._"
    rows = []
    for mode, label in (("one_at_a_time", "One request at a time"), ("under_load", "32 requests in flight")):
        x = s[mode]
        for ep, name in (("lobby", "POST /v1/lobby"), ("score", "POST /v1/integrity/score (20 players)")):
            rows.append([label, name, num(x[ep]["p50_ms"], 1), num(x[ep]["p99_ms"], 1),
                         f"{x['throughput_rps']:,.0f}", str(x["errors"])])
    return _table(["Load", "Endpoint", "p50 ms", "p99 ms", "Requests/s (both)", "Errors"], rows, {2, 3, 4, 5})


def claims_md(claims) -> str:
    def f(v):
        return "–" if v is None else (f"{v:.3f}" if isinstance(v, float) else str(v))
    rows = [["✅" if c["passed"] else "❌", c["claim"], f(c["value"]), f(c["against"])] for c in claims]
    return _table(["", "Claim", "Measured", "Against"], rows, {2, 3})


def dev_vs_heldout(dev: dict, held: dict) -> str:
    rows = []
    for k in dev["designs"]:
        rows.append([NAMES[k], pct(m(dev, k, "fair_share")), pct(m(held, k, "fair_share")),
                     pct(m(dev, k, "cheat_exposure")), pct(m(held, k, "cheat_exposure")),
                     pct(m(dev, k, "retention")), pct(m(held, k, "retention"))])
    return _table(["Design", "Fair games, dev", "Fair games, held-out", "Vs a cheater, dev", "Vs a cheater, held-out",
                   "Kept, dev", "Kept, held-out"], rows)


def shocks_md(split: str) -> str:
    w = yaml.safe_load((CONFIG / "world.yml").read_text(encoding="utf-8"))
    return "\n".join(f"- day {s['day']}: {s['note']}" for s in w["shocks"][split])


def build() -> dict:
    dev = _load("dev")
    if dev is None:
        raise SystemExit("run `fcs dev` first")
    held = _load("heldout")
    serving = _load("serving")
    r = held or dev
    claims = evaluate(r, yaml.safe_load((CONFIG / "evals.yml").read_text(encoding="utf-8")))
    L = lab()
    p = r["paired"]
    v = {
        "primary_split": "three held-out seasons with shocks not seen while building, run once" if held
        else "the development seasons",
        "seeds": ", ".join(map(str, r["seeds"])),
        "matchmaking_table": matchmaking_table(r), "integrity_table": integrity_table(r),
        "mlops_table": mlops_table(r), "paired_table": paired_table(r), "serving_table": serving_table(serving),
        "claims": claims_md(claims), "claims_held": f"{sum(c['passed'] for c in claims)} of {len(claims)}",
        "dev_vs_heldout": dev_vs_heldout(dev, held) if held else "_Held-out not run yet._",
        "dev_shocks": shocks_md("dev"), "heldout_shocks": shocks_md("heldout"),
        "fair_today": pct(m(r, "today", "fair_share"), 0), "fair_platform": pct(m(r, "platform", "fair_share"), 0),
        "smurf_today": pct(m(r, "today", "smurf_lopsided"), 0),
        "smurf_platform": pct(m(r, "platform", "smurf_lopsided"), 0),
        "retention_gain": pts(p["retention_vs_today"]["mean"]), "games_gain": pct(p["games_vs_today"]["mean"]),
        "exposure_vs_today": pct(p["cheat_exposure_vs_today"]["mean"], 0),
        "exposure_vs_rules": pct(p["cheat_exposure_vs_rules"]["mean"], 0),
        "exposure_vs_frozen": pct(p["cheat_exposure_vs_frozen"]["mean"], 0),
        "exposure_vs_shadow": pct(p["cheat_exposure_vs_no_shadow"]["mean"], 0),
        "exposure_vs_leaky": pct(p["cheat_exposure_vs_leaky"]["mean"], 0),
        "leaky_offline": num(m(r, "platform_leaky_features", "offline_auc"), 3),
        "lobby_p99": num(serving["one_at_a_time"]["lobby"]["p99_ms"], 1) if serving else "–",
        "score_p99": num(serving["one_at_a_time"]["score"]["p99_ms"], 1) if serving else "–",
        "review_capacity": str(yaml.safe_load((CONFIG / "world.yml").read_text())["review"]["capacity_per_day"]),
        "shadow_max": pct(L["integrity"]["shadow_max_share"], 0),
    }
    text = (ROOT / "docs" / "README.template.md").read_text(encoding="utf-8")
    missing = sorted(set(re.findall(r"\{\{(\w+)\}\}", text)) - set(v))
    if missing:
        raise SystemExit(f"README template uses unknown variables: {missing}")
    readme = re.sub(r"\{\{(\w+)\}\}", lambda mm: v[mm.group(1)], text)
    web = {"primary": "heldout" if held else "dev", "dev": dev, "heldout": held, "serving": serving,
           "claims": claims, "names": {k: n.strip("*") for k, n in NAMES.items()}, "what": WHAT,
           "shocks": {"dev": shocks_md("dev"), "heldout": shocks_md("heldout")}}
    return {"readme": readme, "web": web, "primary": web["primary"]}


def render() -> None:
    w = build()
    (ROOT / "README.md").write_text(w["readme"], encoding="utf-8")
    WEB_DATA.mkdir(parents=True, exist_ok=True)
    (WEB_DATA / "report.json").write_text(json.dumps(w["web"], indent=1, default=float) + "\n", encoding="utf-8")
    print(f"README.md and web/public/data/report.json from {w['primary']} results", file=sys.stderr)


def check() -> int:
    held = _load("heldout")
    claims = evaluate(held or _load("dev"), yaml.safe_load((CONFIG / "evals.yml").read_text(encoding="utf-8")))
    for c in claims:
        print(f"{'PASS' if c['passed'] else 'FAIL'}  {c['id']}: {c['value']} vs {c['against']}")
    print(f"{sum(c['passed'] for c in claims)} of {len(claims)} claims hold on {'held-out' if held else 'dev'}")
    problems = lock.check()
    for p in problems:
        print(f"LOCK  {p}")
    return 1 if problems else 0
