"""Measures the services over real HTTP: starts uvicorn, sends mixed requests at fixed concurrency, and reports
latency percentiles and throughput. Also exports the integrity model the services load."""
from __future__ import annotations

import asyncio
import json
import socket
import subprocess
import sys
import time

import httpx
import joblib
import numpy as np

from ..config import lab, world
from ..paths import ARTIFACTS
from ..world.sim import Season


def export_model(seed: int = 1) -> dict:
    L = lab()
    s = Season(world(), L, L["designs"][L["primary"]], "dev", seed)
    s.run()
    champ = s.registry.champion
    ARTIFACTS.mkdir(exist_ok=True)
    joblib.dump(champ.clf, ARTIFACTS / "integrity_model.joblib")
    meta = {"trained_day": champ.trained_day, "seed": seed, "offline_auc": champ.offline_auc}
    (ARTIFACTS / "integrity_model.json").write_text(json.dumps(meta))
    return meta


def _port() -> int:
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


async def _load(base: str, n: int, conc: int, feats: list[str]) -> dict:
    rng = np.random.default_rng(0)
    lat = {"lobby": [], "score": []}
    errors = 0
    sem = asyncio.Semaphore(conc)

    async with httpx.AsyncClient(base_url=base, timeout=10) as c:
        async def one(i: int) -> None:
            nonlocal errors
            async with sem:
                if i % 2 == 0:
                    body = {"players": [{"id": f"p{j}", "rating": float(rng.normal()), "rating_var": 0.3}
                                        for j in range(6)]}
                    path, key = "/v1/lobby", "lobby"
                else:
                    body = {"players": [{"id": f"q{j}",
                                         "features": {f: float(abs(rng.normal(0.3, 0.2))) for f in feats}}
                                        for j in range(20)]}
                    path, key = "/v1/integrity/score", "score"
                t = time.perf_counter()
                r = await c.post(path, json=body)
                lat[key].append((time.perf_counter() - t) * 1000)
                if r.status_code != 200:
                    errors += 1
        for i in range(50):                                     # warm-up
            await one(i)
        lat = {"lobby": [], "score": []}
        t0 = time.perf_counter()
        await asyncio.gather(*(one(i) for i in range(n)))
        wall = time.perf_counter() - t0
    out = {"requests": n, "concurrency": conc, "throughput_rps": n / wall, "errors": errors}
    for k, v in lat.items():
        a = np.array(v)
        out[k] = {"p50_ms": float(np.percentile(a, 50)), "p95_ms": float(np.percentile(a, 95)),
                  "p99_ms": float(np.percentile(a, 99)), "n": len(a)}
    return out


def bench() -> dict:
    L = lab()
    port = _port()
    proc = subprocess.Popen([sys.executable, "-m", "uvicorn", "fcs.serving.app:app", "--port", str(port),
                             "--log-level", "warning", "--workers", "1"])
    try:
        base = f"http://127.0.0.1:{port}"
        for _ in range(100):
            try:
                if httpx.get(base + "/healthz", timeout=1).status_code == 200:
                    break
            except httpx.HTTPError:
                time.sleep(0.1)
        feats = L["integrity"]["model_features"]
        single = asyncio.run(_load(base, int(L["serving"]["requests"]) // 3, 1, feats))
        loaded = asyncio.run(_load(base, int(L["serving"]["requests"]), int(L["serving"]["concurrency"]), feats))
    finally:
        proc.terminate()
        proc.wait(10)
    return {"one_at_a_time": single, "under_load": loaded,
            "note": "One uvicorn worker on a 2-core CPU container; each scoring request carries 20 players."}
