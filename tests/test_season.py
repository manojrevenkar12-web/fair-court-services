import copy

from fcs.world import population as P
from fcs.world.sim import Season


def short(w, days=10):
    w = copy.deepcopy(w)
    w["players"], w["pre_days"], w["days"] = 600, 4, days
    return w


def test_season_runs_and_keeps_the_books(w, L):
    r = Season(short(w), L, L["designs"]["platform"], "dev", 3).run()
    for k in ("fair_share", "lopsided_share", "cheat_exposure", "retention", "abusers_banned"):
        assert 0.0 <= r[k] <= 1.0
    assert r["honest_games"] > 0
    assert r["fair_share"] + r["lopsided_share"] <= 1.0


def test_same_seed_same_result(w, L):
    a = Season(short(w), L, L["designs"]["today"], "dev", 4).run()
    b = Season(short(w), L, L["designs"]["today"], "dev", 4).run()
    assert a["honest_games"] == b["honest_games"] and a["cheat_exposure"] == b["cheat_exposure"]


def test_bans_need_a_review(w, L):
    s = Season(short(w), L, L["designs"]["platform"], "dev", 5)
    s.run()
    banned = (s.pop.banned_day[: s.pop.n] < 10**6).nonzero()[0]
    reviewed = {p for p, *_ in s.labels}
    assert set(banned.tolist()) <= reviewed


def test_shadow_pool_has_a_ceiling(w, L):
    s = Season(short(w, 14), L, L["designs"]["platform"], "dev", 6)
    s.run()
    for d in s.daily:
        assert d["shadowed_honest"] + d["shadowed_abusers"] <= 0.02 * s.pop.n + 1


def test_kinds_are_honest_or_known_abuse(w):
    assert set(P.ABUSE) == {P.MACRO, P.LAG, P.FARM}
