# AGENTS.md

fair-court-services: matchmaking and integrity decision services for a simulated online basketball mode, with
the MLOps underneath (feature store, registry, drift, serving).

## Invariants

1. **One answer key per seed.** `src/fcs/world/sim.py` holds each player's true skill and kind. Models never train
   on it: they train on review verdicts. The answer key is used only to score designs.
2. **Same seed, same world.** Every design sees the same players, arrivals and daily activity draws, and the same
   14-day history under today's design.
3. **Point-in-time features.** Training rows come from `OfflineLog.as_of(day)`, which uses only days before `day`.
   The online store must equal the offline query (`tests/test_features.py`). `leaky_as_of` exists only for the
   ablation that shows why.
4. **People ban, models do not.** A ban always follows a review (`tests/test_season.py`). The shadow pool is
   reversible and capped.
5. **A new model earns promotion in shadow.** The registry compares challenger and champion on players reviewed
   during the shadow days.
6. **Settings live in config.** World assumptions in `configs/world.yml`; designs, thresholds and serving load in
   `configs/lab.yml`; claims in `configs/evals.yml`.
7. **Generated files are never edited by hand:** `README.md` (from `docs/README.template.md`),
   `web/public/data/report.json`, `reports/*.json`.
8. **Held-out runs once.** `fcs heldout --confirm` writes `reports/heldout.lock`; log every attempt in
   `docs/HELDOUT_LOG.md`, failures included.

## Commands

```bash
pip install -e ".[dev]"
fcs dev && fcs serving && fcs report && fcs check
pytest -q && ruff check src tests
cd web && npm ci && npm run fixture && npx tsc -b && npm test && npm run build
```

## Conventions

- Python 3.11+, ruff, line length 120; tests in `tests/`, one file per module area.
- Frontend: feature folders under `web/src/features`, tokens in `web/src/shared/theme.css`, every view has
  loading, error and empty states, motion respects reduced motion.
- Commits: plain imperative subject; author Manoj Kumar Prakash.
