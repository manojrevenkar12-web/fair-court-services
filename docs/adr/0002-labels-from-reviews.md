# ADR 0002: Train on review verdicts, keep reports out of the model

## Context
The only labels a live service gets are review verdicts, and most early reviews come from player reports. A model
trained on them with "reports" as a feature learns "was reported" and misses abusers nobody reported; in early
development runs its live AUC was 0.67.

## Decision
Reports reach review on their own path. The model uses telemetry only: perfect-release rate, lag spikes per game,
idle rate, games per day and win rate. Three random audits a day add verdicts on players nobody flagged.

## Consequences
The model learns behaviour, so it catches unreported abusers, and model-driven reviews add labels that reports
would never produce.
