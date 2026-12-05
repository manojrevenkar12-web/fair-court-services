import numpy as np

from fcs.mm import matchmaking as mm


def test_balance_picks_the_most_even_split():
    rating = np.array([2.0, 1.0, 0.5, 0.0, -0.5, -1.0])
    lob = mm.balance(np.arange(6)[None, :], rating, 1.6)
    p = mm.predicted_win(lob, rating, 1.6)[0]
    assert abs(p - 0.5) < 0.05
    assert sorted(lob[0]) == list(range(6))


def test_every_player_once_per_lobby(pop, L):
    rng = np.random.default_rng(0)
    ids = np.arange(60)
    for kind in ("rep", "elo", "skill"):
        lob = mm.form(kind, ids, pop, L["matchmaking"], 1.6, rng)
        assert lob.shape == (10, 6)
        assert len(np.unique(lob)) == 60


def test_skill_ratings_move_fast_then_settle(pop, L):
    lob = np.arange(6)[None, :]
    before = pop.rating[:6].copy()
    mm.update("skill", lob, np.array([True]), pop, L["matchmaking"], 1.6)
    first = np.abs(pop.rating[:6] - before).mean()
    for _ in range(40):
        mm.update("skill", lob, np.array([True]), pop, L["matchmaking"], 1.6)
    before = pop.rating[:6].copy()
    mm.update("skill", lob, np.array([True]), pop, L["matchmaking"], 1.6)
    later = np.abs(pop.rating[:6] - before).mean()
    assert later < first
    assert (pop.rating_var[:6] >= L["matchmaking"]["skill_var_floor"]).all()


def test_winners_go_up(pop, L):
    lob = np.arange(6)[None, :]
    mm.update("elo", lob, np.array([True]), pop, L["matchmaking"], 1.6)
    assert (pop.rating[:3] > 0).all() and (pop.rating[3:6] < 0).all()
