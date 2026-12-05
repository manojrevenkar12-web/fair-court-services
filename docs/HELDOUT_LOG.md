# Held-out log

The held-out split (seeds 101-103) adds shocks not seen while building: a netcode patch that triples honest
players' lag spikes, a wave of a new macro script, and a season launch with four times the usual new players. It
runs once, after the claims in `configs/evals.yml` are written. Every attempt is recorded here.

## 2026-12-05: first and only held-out run

Locked at 2026-12-05T20:51:26+00:00 with 12 claims. Seeds 101-103, seven designs. **11 of 12 claims hold.**

| Claim | Result | What happened |
|---|---|---|
| `retraining_pays` | **Failed** (interval −24% to +64%) | On average, retraining cut games against a cheater by 20% against a frozen model, but the interval over three seasons crosses zero. In these seasons the frozen model's AUC after the netcode patch stayed at 0.963 (platform 0.977): lag spikes moved, but the frozen model still ranked by perfect-release and idle rate, so it decayed less than after the shooting patch on development. |

What else moved, unplanned:
- **Fixed rules broke on the netcode patch.** Ratings + rules banned 34% of abusers (87% on development), wrongly
  banned 14.7 honest players per 10,000 (7.5 on development), and its honest players met a cheater in 13.3% of games.
  The platform's model retrained and kept its AUC at 0.977.
- Fair games stayed at 62% for the platform against 40% for today's rep matchmaking, through a season launch with
  four times the usual new players.

Likely cause of the failed claim, not tested: three seasons are too few for a 20% effect with this much spread
between seasons, and the held-out shock hit a feature the model leaned on less. The claim stays failed; nothing was
re-run.
