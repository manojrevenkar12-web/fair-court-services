import numpy as np

from fcs.features.store import FEATURES, RAW, OfflineLog, OnlineStore, to_features


def _day(rng, cap, n=30):
    ids = np.sort(rng.choice(cap, n, replace=False))
    s = np.abs(rng.normal(1, 0.5, (n, len(RAW))))
    s[:, 0] = rng.integers(1, 6, n)
    return ids, s


def test_online_store_matches_offline_point_in_time():
    rng = np.random.default_rng(1)
    cap, window = 100, 7
    off, on = OfflineLog(cap), OnlineStore(cap, window)
    for d in range(-10, 20):
        ids, s = _day(rng, cap)
        off.write(d, ids, s)
        on.write(d, ids, s)
        a, b = on.read(), off.as_of(d + 1, window)
        assert np.allclose(np.nan_to_num(a, nan=-1), np.nan_to_num(b, nan=-1))


def test_point_in_time_never_sees_the_label_day_or_later():
    off = OfflineLog(5)
    off.write(3, np.array([0]), np.array([[1, 0.9, 0, 0, 1, 0]]))
    assert np.isnan(off.as_of(3, 7)[0]).all()           # day 3 is not before day 3
    assert not np.isnan(off.as_of(4, 7)[0]).any()


def test_leaky_window_includes_the_future():
    off = OfflineLog(5)
    off.write(5, np.array([0]), np.array([[2, 1.0, 0, 0, 1, 0]]))
    assert np.isnan(off.as_of(4, 7)[0]).all()
    assert not np.isnan(off.leaky_as_of(4, 7)[0]).any()


def test_feature_names_and_rates():
    f = to_features(np.array([[4.0, 2.0, 8.0, 0.4, 3.0, 1.0]]), 7)
    assert len(FEATURES) == f.shape[1]
    assert np.allclose(f[0], [0.5, 2.0, 0.1, 4 / 7, 0.75, 1.0])
