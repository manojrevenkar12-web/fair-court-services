"""One simulated season of the online mode under one design, with the books kept against the answer key.

Every design sees the same seed: the same players, the same arrivals and the same daily activity draws. The 14
days before day 0 run under today's design for everyone, so each design starts from the same history and the same
reviewed cases.
"""
from __future__ import annotations

from collections import defaultdict

import numpy as np

from ..features.store import FEATURES, RAW, OfflineLog, OnlineStore
from ..integrity import model as im
from ..mm import matchmaking as mm
from . import population as P

MAX_LABEL_ROWS = 20000


class Season:
    def __init__(self, w: dict, lab: dict, design: dict, split: str, seed: int):
        self.w, self.lab, self.d, self.split, self.seed = w, lab, design, split, seed
        self.mmc, self.ic = lab["matchmaking"], lab["integrity"]
        self.scale = float(w["skill_scale"])
        self.window = int(self.ic["window_days"])
        self.pop = P.Population(cap=int(w["players"]) * 4)
        self.log = OfflineLog(self.pop.cap)
        self.online = OnlineStore(self.pop.cap, self.window)
        self.reports: dict[int, np.ndarray] = {}
        self.labels: list[tuple[int, int, int, int]] = []    # (player, day, verdict, truth)
        self.registry = im.Registry()
        self.evasion: dict[int, list[int]] = defaultdict(list)
        self.shocks = {s["kind"]: s for s in w["shocks"][split]}
        self.m = defaultdict(float)
        self.daily: list[dict] = []
        self.first_seen = np.full(self.pop.cap, 10**6)
        self._fcache: dict[int, np.ndarray] = {}
        self.cols = [FEATURES.index(f) for f in self.ic["model_features"]]

    # ---------- world dynamics ----------
    def _shock(self, kind: str, day: int, default: float = 1.0) -> float:
        s = self.shocks.get(kind)
        if not s or day < s["day"]:
            return default
        if kind == "season_launch" and day >= s["day"] + 7:
            return default
        return float(s.get("factor", s.get("shift", default)))

    def _arrivals(self, day: int, rng: np.random.Generator) -> None:
        h = self.w["honest"]
        n = rng.poisson(h["new_per_day"] * self._shock("season_launch", day))
        if n:
            self.pop.add(self.w, P.draw_kinds(self.w, n, rng, only=(P.HONEST, P.SMURF)), day, rng, veteran=False)
        for name, rate in self.w["abuse_arrivals"].items():
            k = P.KIND_NAMES.index(name)
            lam = rate * (self._shock("cheat_wave", day) if k == P.MACRO else 1.0)
            m = rng.poisson(lam)
            if m:
                self.pop.add(self.w, np.full(m, k, np.int8), day, rng, veteran=False)
        for kind in self.evasion.pop(day, []):
            self.pop.add(self.w, np.array([kind], np.int8), day, rng, veteran=False)

    def _telemetry(self, ids: np.ndarray, day: int, rng: np.random.Generator) -> tuple[np.ndarray, ...]:
        t = self.w["telemetry"]
        pop = self.pop
        k = pop.kind[ids]
        pr = t["perfect_release"]
        mu = pr["honest_mean"] + pr["per_skill"] * np.clip(pop.skill[ids], -2, 3)
        mu = np.where(k == P.MACRO, pr["macro_mean"], mu)
        mu = mu + (self._shock("patch_release", day, 0.0) if day >= 0 else 0.0)
        perfect = np.clip(rng.normal(mu, pr["sd"]), 0, 1)
        ls = t["lag_spikes"]
        lam = np.where(pop.bad_conn[ids], ls["bad_connection"], ls["honest"]) * self._shock("patch_lag", day)
        lam = np.where(k == P.LAG, ls["lag"], lam)
        lag = rng.poisson(lam)
        ir = t["idle_rate"]
        im_ = np.where(pop.casual[ids], ir["casual"], ir["honest"])
        im_ = np.where(k == P.FARM, ir["farm"], im_)
        idle = np.clip(rng.beta(2, 2 / np.maximum(im_, 1e-3) - 2), 0, 1)
        return perfect, lag.astype(float), idle

    # ---------- one day ----------
    def day(self, day: int) -> None:
        w, pop = self.w, self.pop
        rng = np.random.default_rng([self.seed, day + 1000])
        self._arrivals(day, rng)
        n = pop.n
        main = day >= 0
        mm_kind = self.d["matchmaking"] if main else "rep"
        integ = self.d["integrity"] if main else "reports"
        act = pop.alive[:n] & (rng.random(n) < pop.p_active[:n])
        games = np.where(act, rng.poisson(pop.games_mean[:n]) + 1, 0)
        games = np.minimum(games, w["slots_per_day"])
        ids = np.repeat(np.arange(n), games)
        offs = np.concatenate([np.arange(g) for g in games]) if len(ids) else np.zeros(0, int)
        hours = (np.round(pop.peak[ids] + rng.normal(0, 1.5, len(ids))).astype(int) + offs) % w["slots_per_day"]
        self.first_seen[ids] = np.minimum(self.first_seen[ids], day)
        sums = np.zeros((n, len(RAW)))
        rep_today = np.zeros(n)
        for slot in range(w["slots_per_day"]):
            q = ids[hours == slot]
            if len(q) < 6:
                continue
            sh = pop.shadow[q]
            for queue in (q[~sh], q[sh]):
                lob = mm.form(mm_kind, queue, pop, self.mmc, self.scale, rng)
                if len(lob):
                    self._play(lob, day, mm_kind, sums, rep_today, rng, main)
        self.m["reports_today"] = 0
        self.reports[day] = rep_today
        sums[:, 5] = rep_today
        played = np.nonzero(sums[:, 0] > 0)[0]
        self.log.write(day, played, sums[played])
        self.online.write(day, played, sums[played])
        self._churn(day, rng)
        self._integrity(day, integ, rng)

    def _play(self, lob, day, mm_kind, sums, rep_today, rng, main) -> None:
        pop, w = self.pop, self.w
        kinds = pop.kind[lob]
        cheat = np.isin(kinds, P.CHEAT)
        farm = kinds == P.FARM
        win_logit = float(w["kinds"]["macro"]["win_logit"])
        afk = float(w["kinds"]["farm"]["afk_logit"])
        sk = pop.skill[lob]
        base = self.scale * (sk[:, :3].mean(1) - sk[:, 3:].mean(1))
        abuse = (win_logit * (cheat[:, :3].sum(1) - cheat[:, 3:].sum(1))
                 + afk * (farm[:, :3].sum(1) - farm[:, 3:].sum(1)))
        p = mm.sigmoid(base + abuse)
        win_a = rng.random(len(lob)) < p
        q = mm.sigmoid(base)                                    # truth, skill only
        fav = np.maximum(q, 1 - q)
        flat = lob.ravel()
        perfect, lag, idle = self._telemetry(flat, day, rng)
        won = np.concatenate([np.repeat(win_a[:, None], 3, 1), np.repeat(~win_a[:, None], 3, 1)], 1)
        np.add.at(sums[:, 0], flat, 1)
        np.add.at(sums[:, 1], flat, perfect)
        np.add.at(sums[:, 2], flat, lag)
        np.add.at(sums[:, 3], flat, idle)
        np.add.at(sums[:, 4], flat, won.ravel())
        pop.rep[flat] += 1 + won.ravel()
        mm.update(mm_kind, lob, win_a, pop, self.mmc, self.scale)
        # who faced what, from the honest player's side
        honest = ~np.isin(kinds, P.ABUSE)
        opp_cheat = np.concatenate([np.repeat(cheat[:, 3:].any(1)[:, None], 3, 1),
                                    np.repeat(cheat[:, :3].any(1)[:, None], 3, 1)], 1)
        mate_farm = np.concatenate([np.repeat(farm[:, :3].any(1)[:, None], 3, 1),
                                    np.repeat(farm[:, 3:].any(1)[:, None], 3, 1)], 1)
        underdog = np.concatenate([np.repeat((q < 0.25)[:, None], 3, 1), np.repeat((q > 0.75)[:, None], 3, 1)], 1)
        lost = ~won
        c = w["churn"]
        add = (lost & underdog) * c["lopsided_loss"] + (lost & opp_cheat) * c["cheated_loss"] \
            + (lost & mate_farm) * c["afk_teammate_loss"]
        np.add.at(pop.frustration, flat, (add * honest).ravel())
        # reports
        r = w["reports"]
        rr = rng.random(lob.shape)
        rep_cheat = honest & lost & opp_cheat & (rr < r["cheated_report"])
        for i, j in zip(*np.nonzero(rep_cheat), strict=False):
            side = slice(3, 6) if j < 3 else slice(0, 3)
            targets = lob[i, side][cheat[i, side]]
            if len(targets):
                rep_today[targets[rng.integers(len(targets))]] += 1
        salt = honest & lost & underdog & (rr >= r["cheated_report"]) & (rng.random(lob.shape) < r["salt_report"])
        for i, j in zip(*np.nonzero(salt), strict=False):
            side = slice(3, 6) if j < 3 else slice(0, 3)
            rep_today[lob[i, side][rng.integers(3)]] += 1
        rep_farm = honest & lost & mate_farm & (rng.random(lob.shape) < r["afk_report"])
        for i, j in zip(*np.nonzero(rep_farm), strict=False):
            side = slice(0, 3) if j < 3 else slice(3, 6)
            targets = lob[i, side][farm[i, side]]
            if len(targets):
                rep_today[targets[0]] += 1
        if main:
            hp = honest.sum()
            self.m["honest_games"] += hp
            self.m["honest_cheated"] += (honest & opp_cheat).sum()
            self.m["honest_afk"] += (honest & mate_farm).sum()
            has_h = honest.any(1)
            self.m["matches"] += has_h.sum()
            self.m["lopsided"] += ((fav > 0.75) & has_h).sum()
            self.m["fair"] += ((fav <= 0.65) & has_h).sum()
            self.m["fav_sum"] += (fav * has_h).sum()
            smurf = (kinds == P.SMURF).any(1) & has_h
            self.m["smurf_lopsided"] += ((fav > 0.75) & smurf).sum()
            self.m["smurf_matches"] += smurf.sum()

    def _churn(self, day: int, rng) -> None:
        pop, c = self.pop, self.w["churn"]
        n = pop.n
        h = pop.alive[:n] & ~np.isin(pop.kind[:n], P.ABUSE)
        prob = np.minimum(c["max"], c["base"] + c["per_frustration"] * pop.frustration[:n])
        leave = h & (rng.random(n) < prob)
        pop.alive[:n][leave] = False
        pop.churned_day[:n][leave] = day
        pop.frustration[:n] *= c["decay"]

    # ---------- integrity ----------
    def _report_counts(self, day: int) -> np.ndarray:
        n = self.pop.n
        tot = np.zeros(n)
        for d in range(day - self.window + 1, day + 1):
            r = self.reports.get(d)
            if r is not None:
                tot[: len(r)] += r
        return tot

    def _integrity(self, day: int, kind: str, rng) -> None:
        pop, n, ic = self.pop, self.pop.n, self.ic
        eligible = pop.alive[:n] & (pop.cleared_until[:n] < day)
        reports = self._report_counts(day)
        rep_cand = np.nonzero(eligible & (reports >= ic["report_threshold"]))[0]
        rep_cand = rep_cand[np.argsort(-reports[rep_cand], kind="stable")]
        feats = self.online.read()[:n]
        scored = ~np.isnan(feats).any(1) & pop.alive[:n]
        cands: list[np.ndarray] = []
        if kind == "reports":
            cands = [rep_cand]
        elif kind == "rules":
            r = ic["rules"]
            f = np.nan_to_num(feats)
            excess = np.maximum.reduce([f[:, 0] / r["perfect_release"], f[:, 1] / r["lag_spikes"],
                                        f[:, 2] / r["idle_rate"]])
            flag = np.nonzero(eligible & scored & (excess >= 1))[0]
            cands = [flag[np.argsort(-excess[flag], kind="stable")], rep_cand]
        elif kind == "model":
            cands = [self._model_step(day, feats, scored, eligible), rep_cand]
        audit = np.nonzero(eligible & scored)[0]
        audit = rng.choice(audit, size=min(3, len(audit)), replace=False) if len(audit) else audit
        self._review(day, cands, audit, feats, rng)

    def _model_step(self, day, feats, scored, eligible) -> np.ndarray:
        pop, ic, n = self.pop, self.ic, self.pop.n
        reg = self.registry
        x = feats[scored][:, self.cols]
        if day == 0 or reg.champion is None:
            m = self._train(day)
            if m is not None:
                m.reference = x.copy()                  # drift is measured against the population it served
                reg.propose(m, day, "start")
                reg.decide(day, np.zeros((0, len(self.cols))), np.zeros(0), 0, ic["promote_margin"])
        champ = reg.champion
        if champ is None:
            return np.zeros(0, int)
        drift = im.max_psi(champ, x)
        retrain = self.d.get("retrain", True)
        if retrain and reg.challenger is None:
            due = day - champ.trained_day >= ic["retrain_every"]
            if due or drift > ic["drift_psi"]:
                m = self._train(day)
                if m is not None:
                    m.reference = x.copy()
                    reg.propose(m, day, "drift" if drift > ic["drift_psi"] and not due else "schedule")
        if reg.challenger is not None:
            rows = [r for r in self.labels if r[1] >= reg.challenger_since and r[1] < day]
            if rows:
                xs = np.stack([self._row_features(r[0], r[1]) for r in rows])
                ys = np.array([r[2] for r in rows])
                ok = ~np.isnan(xs).any(1)
                reg.decide(day, xs[ok], ys[ok], ic["shadow_days"], ic["promote_margin"])
            elif day - reg.challenger_since >= ic["shadow_days"] * 3:
                reg.challenger = None
        s = np.zeros(n)
        s[scored] = reg.champion.score(x)
        truth = np.isin(pop.kind[:n], P.ABUSE)
        a = im.auc(truth[scored].astype(int), s[scored])
        shadow_on = self.d.get("shadow_pool", True)
        pop.shadow[:n] = False
        if shadow_on:
            pool = np.nonzero(scored & eligible & (s >= ic["shadow_from"]))[0]
            k = int(ic["shadow_max_share"] * scored.sum())          # a hard ceiling, ties included
            pop.shadow[pool[np.argsort(-s[pool], kind="stable")[:k]]] = True
        self.daily.append({"day": day, "online_auc": a, "psi": drift,
                           "shadowed_honest": int((pop.shadow[:n] & ~truth).sum()),
                           "shadowed_abusers": int((pop.shadow[:n] & truth).sum())})
        c = np.nonzero(eligible & scored & (s >= ic["review_from"]))[0]
        return c[np.argsort(-s[c], kind="stable")]

    def _features_for_label_day(self, day: int) -> np.ndarray:
        """Features as they stood when a player reviewed on `day` was scored (or, for the leaky design, a window
        that also covers the days after it)."""
        if self.d.get("leaky"):
            return self.log.leaky_as_of(day + 1, self.window)
        if day not in self._fcache:                      # past days never change, so these can be cached
            self._fcache[day] = self.log.as_of(day + 1, self.window)
        return self._fcache[day]

    def _row_features(self, player: int, day: int) -> np.ndarray:
        return self._features_for_label_day(day)[player, self.cols]

    def _train(self, day: int):
        rows = self.labels[-MAX_LABEL_ROWS:]
        if not rows:
            return None
        by_day = defaultdict(list)
        for r in rows:
            by_day[r[1]].append(r)
        xs, ys = [], []
        for d, rs in by_day.items():
            f = self._features_for_label_day(d)
            for r in rs:
                xs.append(f[r[0], self.cols])
                ys.append(r[2])
        return im.train(np.array(xs), np.array(ys), day, self.seed)

    def _review(self, day, cands, audit, feats, rng) -> None:
        pop, rv = self.pop, self.w["review"]
        cap = int(rv["capacity_per_day"])
        seen = set()
        queue = []
        for c in cands:
            for p in c:
                if p not in seen:
                    seen.add(int(p))
                    queue.append(int(p))
        picked = queue[:cap] + [int(a) for a in audit if int(a) not in seen]
        for p in picked:
            truth = int(pop.kind[p] in P.ABUSE)
            confirm = rng.random() < (rv["confirm_abuser"] if truth else rv["confirm_honest"])
            self.labels.append((p, day, int(confirm), truth))
            if day >= 0:
                self.m["reviews"] += 1
                self.m["reviews_abuser"] += truth
            if confirm:
                pop.alive[p] = False
                pop.shadow[p] = False
                pop.banned_day[p] = day
                if truth and rng.random() < rv["ban_evasion"]:
                    self.evasion[day + int(rv["ban_evasion_delay"])].append(int(pop.kind[p]))
            else:
                pop.shadow[p] = False
                pop.cleared_until[p] = day + 14
        if day >= 0:
            self.m["queue_left"] += max(0, len(queue) - cap)

    # ---------- run ----------
    def run(self) -> dict:
        w = self.w
        rng = np.random.default_rng([self.seed, 7])
        kinds = P.draw_kinds(w, int(w["players"]), rng)
        start = -int(w["pre_days"])
        self.pop.add(w, kinds, start, rng, veteran=True)
        for day in range(start, int(w["days"])):
            if day == 0:
                n = self.pop.n
                self.start_alive = self.pop.alive[:n].copy()
                self.start_n = n
            self.day(day)
        return self.summary()

    def summary(self) -> dict:
        pop, m = self.pop, self.m
        n = pop.n
        kinds = pop.kind[:n]
        abuse = np.isin(kinds, P.ABUSE)
        honest = ~abuse
        sn = self.start_n
        vet = np.zeros(n, bool)
        vet[:sn] = self.start_alive & honest[:sn]
        retained = float((pop.alive[:n] & vet).sum() / max(vet.sum(), 1))
        active_ab = abuse & (self.first_seen[:n] < 10**6) & (np.maximum(self.first_seen[:n], 0) < int(self.w["days"]))
        active_ab &= (pop.banned_day[:n] >= 0)
        banned_ab = active_ab & (pop.banned_day[:n] < 10**6)
        ttb = (pop.banned_day[:n] - np.maximum(self.first_seen[:n], 0))[banned_ab]
        hon_seen = honest & (self.first_seen[:n] < 10**6)
        false_bans = honest & (pop.banned_day[:n] >= 0) & (pop.banned_day[:n] < 10**6)
        aucs = [d["online_auc"] for d in self.daily if d["online_auc"] is not None]
        shock_day = min([s["day"] for s in self.w["shocks"][self.split]], default=10**6)
        pre = [d["online_auc"] for d in self.daily if d["online_auc"] is not None and d["day"] < shock_day]
        post = [d["online_auc"] for d in self.daily if d["online_auc"] is not None and d["day"] >= shock_day]
        reg = self.registry.log
        offl = [e["offline_auc"] for e in reg if e.get("offline_auc") is not None]
        return {
            "split": self.split, "seed": self.seed,
            "fair_share": m["fair"] / m["matches"], "lopsided_share": m["lopsided"] / m["matches"],
            "smurf_lopsided": m["smurf_lopsided"] / max(m["smurf_matches"], 1),
            "cheat_exposure": m["honest_cheated"] / m["honest_games"],
            "afk_exposure": m["honest_afk"] / m["honest_games"],
            "retention": retained, "honest_games": m["honest_games"],
            "abusers_banned": float(banned_ab.sum() / max(active_ab.sum(), 1)),
            "days_to_ban": float(np.median(ttb)) if len(ttb) else None,
            "false_bans_per_10k": float(false_bans.sum() / max(hon_seen.sum(), 1) * 1e4),
            "honest_shadow_days_per_1k": float(sum(d["shadowed_honest"] for d in self.daily)
                                               / max(hon_seen.sum(), 1) * 1e3),
            "review_precision": m["reviews_abuser"] / max(m["reviews"], 1),
            "review_backlog": m["queue_left"] / int(self.w["days"]),
            "online_auc": float(np.mean(aucs)) if aucs else None,
            "online_auc_before_shock": float(np.mean(pre)) if pre else None,
            "online_auc_after_shock": float(np.mean(post)) if post else None,
            "offline_auc": float(np.mean(offl)) if offl else None,
            "promotions": sum(e["event"] == "promoted" for e in reg),
            "rejections": sum(e["event"] == "rejected" for e in reg),
            "drift_retrains": sum(e.get("reason") == "drift" for e in reg),
            "daily": self.daily,
        }
