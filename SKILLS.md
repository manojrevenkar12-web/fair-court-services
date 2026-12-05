# SKILLS.md

## Add an abuse kind
1. Add it to `kinds` and `abuse_arrivals` in `configs/world.yml`, with its telemetry signature.
2. Add the constant in `src/fcs/world/population.py` and its effect on games in `Season._play`.
3. If it needs a new signal, add the raw sum in `features/store.py` (`RAW`, `FEATURES`, `to_features`) and list it
   in `model_features` in `configs/lab.yml`.
4. `pytest -q && fcs dev && fcs report`.

## Add a design
Add it under `designs` in `configs/lab.yml` (matchmaking: rep, elo or skill; integrity: reports, rules or model;
optional `retrain`, `shadow_pool`, `leaky`), then add its name and description to `NAMES` and `WHAT` in
`src/fcs/lab/report.py`.

## Add a claim
Only before the held-out run: a check in `configs/evals.yml`, then `fcs check`.

## Refresh the serving numbers
`fcs serving` exports the platform's final model from development seed 1 and benchmarks both endpoints over HTTP.

## Run held-out
`fcs heldout --confirm` once, then `fcs report`, `fcs check` and a dated entry in `docs/HELDOUT_LOG.md`.
