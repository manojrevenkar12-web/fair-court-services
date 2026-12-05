"""The two decision services, as a game backend would call them.

- POST /v1/lobby: six queued players with their ratings -> the team split closest to an even game, and its
  predicted win chance. Called once per lobby, so it must answer in a few milliseconds.
- POST /v1/integrity/score: players with their feature-store values -> abuse probability and the action
  (none, review, or shadow pool until reviewed). The thresholds come from configs/lab.yml.
- GET /v1/model: which model is serving and when it was trained.
"""
from __future__ import annotations

import json
from pathlib import Path

import joblib
import numpy as np
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field

from ..config import lab
from ..mm import matchmaking as mm
from ..paths import ARTIFACTS

MODEL_PATH = ARTIFACTS / "integrity_model.joblib"


class Player(BaseModel):
    id: str
    rating: float
    rating_var: float = Field(1.0, ge=0)


class LobbyIn(BaseModel):
    players: list[Player] = Field(min_length=6, max_length=6)


class Scored(BaseModel):
    id: str
    features: dict[str, float]


class ScoreIn(BaseModel):
    players: list[Scored] = Field(min_length=1, max_length=500)


def create_app(model_path: Path = MODEL_PATH) -> FastAPI:
    L = lab()
    ic = L["integrity"]
    feats = ic["model_features"]
    scale = 1.6
    app = FastAPI(title="fair-court-services")
    state: dict = {}
    if model_path.exists():
        state["model"] = joblib.load(model_path)
        meta = model_path.with_suffix(".json")
        state["meta"] = json.loads(meta.read_text()) if meta.exists() else {}

    @app.get("/healthz")
    def health() -> dict:
        return {"ok": True, "model_loaded": "model" in state}

    @app.get("/v1/model")
    def model_info() -> dict:
        if "model" not in state:
            raise HTTPException(503, "no integrity model loaded; run `fcs serving`")
        return {"features": feats, **state.get("meta", {})}

    @app.post("/v1/lobby")
    def lobby(body: LobbyIn) -> dict:
        r = np.array([[p.rating for p in body.players]])
        rating = r.ravel()
        idx = np.arange(6)[None, :]
        best = mm.balance(idx, rating, scale)[0]
        win = float(mm.predicted_win(best[None, :], rating, scale)[0])
        ids = [body.players[i].id for i in best]
        return {"team_a": ids[:3], "team_b": ids[3:], "team_a_win": round(win, 4)}

    @app.post("/v1/integrity/score")
    def score(body: ScoreIn) -> dict:
        if "model" not in state:
            raise HTTPException(503, "no integrity model loaded; run `fcs serving`")
        missing = sorted({f for p in body.players for f in feats} - {k for p in body.players for k in p.features})
        if missing:
            raise HTTPException(422, f"missing features: {missing}")
        x = np.array([[p.features[f] for f in feats] for p in body.players])
        prob = state["model"].predict_proba(x)[:, 1]
        out = []
        for p, s in zip(body.players, prob, strict=False):
            action = "shadow_pool" if s >= ic["shadow_from"] else "review" if s >= ic["review_from"] else "none"
            out.append({"id": p.id, "abuse_probability": round(float(s), 4), "action": action})
        return {"players": out}

    return app


app = create_app()
