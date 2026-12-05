# fair-court-services

**Real-time ML decision services for an online basketball mode**, the kind of park and pro-am play NBA 2K runs:

- **Matchmaking:** who plays whom, and how the teams are split.
- **Integrity:** who looks like a cheater, a lag-switcher or an AFK rep farmer, and what happens next (nothing, a
  shadow pool, or a human review that can end in a ban).
- **MLOps underneath:** a feature store with point-in-time training rows and an online store that matches it, a
  model registry where a new model must earn promotion in shadow, and retraining when a patch moves the data.

The players are simulated, with an answer key: each one has a true skill and a true kind (honest, smurf, macro
user, lag-switcher, AFK farmer). Every design plays the same seasons, and the results below are from
the development seasons.

![console](docs/screenshots/console.png)

## Results

### Matchmaking

| Design | Fair games | Lopsided games | Lopsided when a smurf plays | Honest players kept | Honest player-games |
|---|---:|---:|---:|---:|---:|
| Today's setup | 39.5% | 36.3% | 57% | 48.9% | 333k |
| Ratings + rules | 61.0% | 15.1% | 21% | 59.2% | 372k |
| **Platform** | 62.0% | 14.6% | 21% | 59.0% | 373k |
| Platform, model never retrained | 59.3% | 16.7% | 24% | 54.1% | 367k |
| Platform, no shadow pool | 60.0% | 16.2% | 23% | 53.0% | 360k |
| Platform, leaky training features | 58.5% | 17.4% | 26% | 52.2% | 356k |
| Platform integrity, rep matchmaking | 39.9% | 36.0% | 56% | 48.0% | 338k |

A game is fair when the favourite's true chance, from skill alone, is at most 65%, and lopsided above 75%.

- **Fair games rise from 39% to 62%.** Rep rewards time played, not skill, so today's
  matchmaker puts strong newcomers and smurfs among beginners. Games with a smurf in them are lopsided
  57% of the time today and 21% with ratings that move fast while an account is new.
- **Players stay.** Losing lopsided games, losing to cheaters and carrying AFK teammates make honest players quit.
  The platform keeps +10.1 pts more of them to the end of the season, and they play 11.8% more
  games.

### Integrity

| Design | Honest games vs a cheater | With an AFK farmer | Abusers banned | Days to ban | False bans per 10k | Honest days in shadow pool per 1k | Reviews that were abusers | Left in review queue per day |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Today's setup | 11.4% | 2.4% | 86% | 7.0 | 5.5 | 0 | 75% | 9 |
| Ratings + rules | 8.0% | 5.1% | 87% | 0.7 | 7.5 | 0 | 73% | 385 |
| **Platform** | 8.4% | 2.0% | 90% | 5.3 | 3.4 | 179 | 73% | 251 |
| Platform, model never retrained | 11.7% | 3.2% | 70% | 5.7 | 10.9 | 307 | 55% | 910 |
| Platform, no shadow pool | 13.0% | 2.9% | 87% | 6.7 | 2.7 | 0 | 71% | 217 |
| Platform, leaky training features | 14.2% | 2.4% | 78% | 1.0 | 5.5 | 229 | 60% | 178 |
| Platform integrity, rep matchmaking | 10.9% | 2.5% | 85% | 5.3 | 0.0 | 152 | 69% | 235 |

Review capacity is 10 players a day; every ban is a person's decision, and reviewers make mistakes
(they confirm 1% of the honest players they look at).

- **Against today's report-driven reviews, honest players meet a cheater 27% less often.**
- **Fixed rules are a strong baseline here, and that is worth saying:** the platform's change against them is
  -4%. Rules ban sooner but bury reviewers in a queue, and they move with every patch that shifts
  the telemetry.
- **The shadow pool is the biggest single lever:** suspects play each other until a person has looked, which cuts
  cheated games by 36% against review-only. At most 2% of scored players can be in it.

### MLOps

| Design | AUC offline (own training data) | AUC live, before the shock | AUC live, after | Models promoted | Rejected in shadow | Retrains started by drift |
|---|---:|---:|---:|---:|---:|---:|
| **Platform** | 0.943 | 0.986 | 0.963 | 8.3 | 0.7 | 2.0 |
| Platform, model never retrained | 0.953 | 0.974 | 0.790 | 1.0 | 0.0 | 0.0 |
| Platform, no shadow pool | 0.935 | 0.985 | 0.972 | 7.7 | 1.7 | 1.7 |
| Platform, leaky training features | 0.978 | 0.948 | 0.948 | 7.3 | 2.3 | 1.7 |
| Platform integrity, rep matchmaking | 0.924 | 0.982 | 0.966 | 7.3 | 2.3 | 1.7 |

- **A model that is never retrained decays** after the patch; retraining cuts cheated games by 29%.
- **Leaky training features look better offline than they are:** AUC 0.978 on its own data. Trained on
  windows that include the days after each review, the model learns from what happened next, and live it lets
  more cheaters through: the point-in-time platform has 41% fewer cheated games.
- The online store is updated incrementally and is checked against the offline point-in-time query in the tests.

### Paired comparisons

| Comparison (same seeds) | Mean | 95% interval |
|---|---:|---:|
| Fair games, platform minus today | +22.5 pts | +20.1 pts to +24.9 pts |
| Fair games, skill minus rep matchmaking (same integrity) | +22.1 pts | +19.6 pts to +24.5 pts |
| Honest players kept, platform minus today | +10.1 pts | +4.8 pts to +15.5 pts |
| Honest player-games, platform vs today | 11.8% | 8.3% to 15.4% |
| Fewer games against a cheater than today | 27.1% | -6.3% to 60.5% |
| Fewer games against a cheater than ratings + rules | -3.9% | -41.2% to 33.3% |
| Fewer games against a cheater than a frozen model | 29.3% | 5.9% to 52.7% |
| Fewer games against a cheater than without the shadow pool | 36.1% | 14.3% to 57.9% |
| Fewer games against a cheater than with leaky features | 41.2% | 16.2% to 66.2% |
| False bans per 10k, platform minus rules | -4.099 | -17.566 to 9.368 |
| Live AUC after the shock, platform minus frozen | 0.173 | -0.105 to 0.451 |
| Leaky model: offline AUC minus live AUC | 0.031 | 0.018 to 0.043 |
| Platform: offline AUC minus live AUC | -0.031 | -0.059 to -0.003 |

### Serving

| Load | Endpoint | p50 ms | p99 ms | Requests/s (both) | Errors |
|---|---|---:|---:|---:|---:|
| One request at a time | POST /v1/lobby | 1.7 | 5.6 | 350 | 0 |
| One request at a time | POST /v1/integrity/score (20 players) | 3.1 | 13.9 | 350 | 0 |
| 32 requests in flight | POST /v1/lobby | 58.4 | 96.4 | 221 | 0 |
| 32 requests in flight | POST /v1/integrity/score (20 players) | 226.7 | 356.1 | 221 | 0 |

One process, one CPU worker. The lobby call is a ten-way split search; the integrity call scores 20 players with
the gradient-boosted model. One request at a time, the p99 is 5.6 ms for a lobby and 13.9 ms for
a 20-player batch. Under load the numbers are queueing on one worker; production would run more workers behind
the load balancer.

## Claims

Written in [`configs/evals.yml`](configs/evals.yml) on the development seasons before the held-out run, locked in
[`reports/heldout.lock`](reports/heldout.lock). **11 of 12 hold.**

|  | Claim | Measured | Against |
|---|---|---:|---:|
| ✅ | The platform raises the share of fair games (favourite's true chance at most 65%) by at least 10 points over today. | 0.201 | 0.100 |
| ✅ | With the same integrity model, skill matchmaking adds at least 10 points of fair games over rep matchmaking. | 0.196 | 0.100 |
| ✅ | Fewer than 35% of games with a smurf in them are lopsided (today's setup is above 50%). | 0.208 | 0.350 |
| ✅ | The platform keeps at least 3 more points of honest players to the end of the season than today. | 0.048 | 0.030 |
| ✅ | Honest players play at least 5% more games than under today's setup. | 0.083 | 0.050 |
| ❌ | Honest players meet a cheater less often than under today's report-driven reviews (interval above zero). | -0.063 | 0.000 |
| ✅ | Retraining on drift and on schedule cuts cheated games against a frozen model (interval above zero). | 0.059 | 0.000 |
| ✅ | Holding suspects in a shadow pool until review cuts cheated games against review-only (interval above zero). | 0.143 | 0.000 |
| ✅ | Point-in-time training features cut cheated games against leaky features (interval above zero). | 0.162 | 0.000 |
| ✅ | Leaky features report a higher AUC offline than the model achieves online. | 0.031 | 0.000 |
| ✅ | Under 10 honest players per 10,000 are wrongly banned. | 3.424 | 10.000 |
| ✅ | After the patch, the serving model still ranks abusers above honest players with AUC of at least 0.90. | 0.963 | 0.900 |

### Development vs held-out

_Held-out not run yet._

The development seasons include:
- day 28: shooting patch: everyone's perfect-release rate rises by 12 points

The held-out seasons face different shocks, unseen while building:
- day 20: netcode patch: honest players' lag spikes triple
- day 35: a new macro script spreads: three times as many macro accounts arrive
- day 42: season launch: four times as many new players for a week

## How it works

- **Ratings** ([`mm/matchmaking.py`](src/fcs/mm/matchmaking.py)): each player's rating moves in proportion to its
  uncertainty, which starts high and settles game by game, so a smurf climbs out of beginner lobbies within a
  few games. Lobbies of six are formed from the queue in rating order; of the ten ways to split them, the one
  with a predicted chance closest to 50% is used.
- **Features** ([`features/store.py`](src/fcs/features/store.py)): daily per-player aggregates (perfect-release
  rate, lag spikes per game, idle rate, games per day, win rate, reports). Training rows use only days before
  the review. The online store adds today and drops the day that leaves the 7-day window.
- **Integrity model** ([`integrity/model.py`](src/fcs/integrity/model.py)): gradient-boosted trees trained on review
  verdicts, not on the answer key. Reports go to review on their own path and are not a model feature, so the
  model learns telemetry rather than "was reported" ([ADR 0002](docs/adr/0002-labels-from-reviews.md)).
- **Actions:** above one probability a player goes to review; above a higher one (and within the top
  2%) they play in the shadow pool until reviewed. Cleared players are not reviewed again for 14 days.
- **Registry** ([ADR 0003](docs/adr/0003-shadow-registry.md)): retraining every 7 days or when any feature's PSI
  passes 0.2. The new model scores in shadow for 3 days and is promoted only if its AUC on the players reviewed
  meanwhile is no worse than the champion's.
- **Serving** ([`serving/app.py`](src/fcs/serving/app.py)): FastAPI, with the lobby and integrity endpoints the
  game backend would call.

## How this maps to the role

| 2K asks for | Here |
|---|---|
| ML deployed as low-latency, high-availability prediction services; real-time and batch | FastAPI lobby and integrity services with measured p50/p99; the daily integrity pass is the batch path |
| CI/CD for models, model registry, feature stores, monitoring, drift, reproducibility | Shadow-gated registry, point-in-time feature store with an online store checked against it, PSI drift, seeded runs, CI |
| Recommenders, matchmaking, cheat/toxicity intervention, economy balancing | Matchmaking and cheat intervention here; recommenders and economy balancing are not built |
| Integration with studios on launch timelines | A patch and a season launch are part of the held-out test |
| Architectural choices across multi-component systems | Ratings, matchmaker, feature store, model, registry, review queue and services, each replaceable |

## Limits

- **Simulated players, not 2K data.** Telemetry signals, cheat behaviour and churn are assumptions in
  [`configs/world.yml`](configs/world.yml). Real cheaters adapt to the detector; these follow fixed patterns.
- **Signals are cleaner than real telemetry**, which is why fixed rules do well here.
- **No toxicity, recommender or economy work.** Chat toxicity needs text or voice data; economy balancing needs a
  model of the in-game economy. Both are next.
- **Single process.** The feature store is in memory and the services run one worker. The design maps onto a
  real store (Feast, Databricks or SageMaker) and a registry such as MLflow, which are not used here.

## Run it

```bash
pip install -e ".[dev]"
fcs dev                      # every design on the development seasons (about 2 minutes)
fcs serving                  # export the integrity model and benchmark both services over HTTP
fcs heldout --confirm        # once, after configs/evals.yml is final; writes reports/heldout.lock
fcs report                   # regenerate this README and the console data
fcs check                    # claims and the held-out lock
uvicorn fcs.serving.app:app  # the services
pytest -q
cd web && npm ci && npm run dev
```
