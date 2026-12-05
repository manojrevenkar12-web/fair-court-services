import numpy as np

from fcs.integrity import model as im


def _data(rng, n=400, shift=0.0):
    y = (rng.random(n) < 0.3).astype(int)
    x = rng.normal(0, 1, (n, 5)) + y[:, None] * 1.5 + shift
    return x, y


def test_trains_and_ranks():
    rng = np.random.default_rng(0)
    x, y = _data(rng)
    m = im.train(x, y, 0, 1)
    assert m is not None and m.offline_auc > 0.85
    assert im.auc(y, m.score(x)) > 0.9


def test_too_little_data_gives_no_model():
    assert im.train(np.ones((10, 5)), np.ones(10), 0, 1) is None


def test_psi_sees_a_shift_and_not_noise():
    rng = np.random.default_rng(0)
    a = rng.normal(0, 1, 2000)
    assert im.psi(a, rng.normal(0, 1, 2000)) < 0.05
    assert im.psi(a, rng.normal(1.0, 1, 2000)) > 0.2


def test_registry_rejects_a_worse_challenger():
    rng = np.random.default_rng(0)
    x, y = _data(rng)
    good = im.train(x, y, 0, 1)
    bad = im.train(x, rng.permutation(y), 1, 1)
    reg = im.Registry(champion=good)
    reg.propose(bad, 10, "schedule")
    reg.decide(11, x, y, shadow_days=3, margin=0.01)
    assert reg.challenger is bad                        # still in shadow
    reg.decide(13, x, y, shadow_days=3, margin=0.01)
    assert reg.champion is good and reg.challenger is None
    assert reg.log[-1]["event"] == "rejected"


def test_registry_promotes_an_equal_or_better_challenger():
    rng = np.random.default_rng(0)
    x, y = _data(rng)
    a = im.train(x, y, 0, 1)
    b = im.train(x, y, 5, 2)
    reg = im.Registry(champion=a)
    reg.propose(b, 5, "drift")
    reg.decide(8, x, y, shadow_days=3, margin=0.01)
    assert reg.champion is b
