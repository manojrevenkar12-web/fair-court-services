import joblib
import numpy as np
from fastapi.testclient import TestClient
from sklearn.ensemble import HistGradientBoostingClassifier

from fcs.serving.app import create_app


def _client(tmp_path, L):
    rng = np.random.default_rng(0)
    x = rng.normal(0, 1, (300, len(L["integrity"]["model_features"])))
    y = (x[:, 0] > 0.5).astype(int)
    path = tmp_path / "m.joblib"
    joblib.dump(HistGradientBoostingClassifier(max_iter=20).fit(x, y), path)
    return TestClient(create_app(path))


def test_lobby_returns_an_even_split(tmp_path, L):
    c = _client(tmp_path, L)
    players = [{"id": f"p{i}", "rating": r} for i, r in enumerate([2, 1, 0.5, 0, -0.5, -1])]
    r = c.post("/v1/lobby", json={"players": players})
    assert r.status_code == 200
    body = r.json()
    assert len(body["team_a"]) == 3 and len(set(body["team_a"]) | set(body["team_b"])) == 6
    assert abs(body["team_a_win"] - 0.5) < 0.05


def test_lobby_needs_six(tmp_path, L):
    c = _client(tmp_path, L)
    assert c.post("/v1/lobby", json={"players": [{"id": "a", "rating": 0}]}).status_code == 422


def test_score_returns_actions(tmp_path, L):
    c = _client(tmp_path, L)
    feats = L["integrity"]["model_features"]
    body = {"players": [{"id": "x", "features": {f: 3.0 for f in feats}},
                        {"id": "y", "features": {f: -3.0 for f in feats}}]}
    r = c.post("/v1/integrity/score", json=body).json()["players"]
    assert r[0]["abuse_probability"] > r[1]["abuse_probability"]
    assert {p["action"] for p in r} <= {"none", "review", "shadow_pool"}


def test_score_rejects_missing_features(tmp_path, L):
    c = _client(tmp_path, L)
    r = c.post("/v1/integrity/score", json={"players": [{"id": "x", "features": {"lag_spikes": 1.0}}]})
    assert r.status_code == 422


def test_no_model_is_a_clear_503(tmp_path, L):
    c = TestClient(create_app(tmp_path / "missing.joblib"))
    assert c.get("/healthz").json()["model_loaded"] is False
    assert c.post("/v1/integrity/score", json={"players": [{"id": "x", "features": {}}]}).status_code == 503
