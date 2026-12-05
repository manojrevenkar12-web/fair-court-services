# ADR 0003: A registry where new models earn promotion in shadow

## Context
Patches move telemetry (a shooting change lifts everyone's perfect-release rate; a netcode change lifts lag
spikes). A frozen model then shadows and reviews honest players. Retraining fixes that, but a retrained model can
also be worse, for example after a few days of skewed verdicts.

## Decision
Retrain every 7 days, or sooner when any model feature's PSI against the population the champion was trained on passes 0.2. The
challenger scores in shadow for 3 days and replaces the champion only if its AUC on the players reviewed in those
days is no worse than the champion's by more than 0.01.

## Consequences
Drift is handled within days, and a bad retrain is caught before it acts. The cost is a 3-day lag before a better
model serves.
