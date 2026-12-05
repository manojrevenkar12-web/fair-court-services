# fair-court-services

**Real-time ML decision services for an online basketball mode**, the kind of park and pro-am play NBA 2K runs:

- **Matchmaking:** who plays whom, and how the teams are split.
- **Integrity:** who looks like a cheater, a lag-switcher or an AFK rep farmer, and what happens next (nothing, a
  shadow pool, or a human review that can end in a ban).
- **MLOps underneath:** a feature store with point-in-time training rows and an online store that matches it, a
  model registry where a new model must earn promotion in shadow, and retraining when a patch moves the data.

The players are simulated, with an answer key: each one has a true skill and a true kind (honest, smurf, macro
user, lag-switcher, AFK farmer). Every design plays the same seasons, and the results below are from
three held-out seasons with shocks not seen while building, run once.

![console](docs/screenshots/console.png)

## Results

### Matchmaking

| Design | Fair games | Lopsided games | Lopsided when a smurf plays | Honest players kept | Honest player-games |
|---|---:|---:|---:|---:|---:|
| Today's setup | 39.7% | 35.9% | 56% | 51.3% | 361k |
| Ratings + rules | 58.7% | 17.0% | 26% | 53.6% | 388k |
| **Platform** | 61.6% | 14.7% | 21% | 60.8% | 402k |
| Platform, model never retrained | 60.8% | 15.3% | 21% | 58.4% | 398k |
| Platform, no shadow pool | 59.5% | 16.4% | 24% | 54.2% | 384k |
| Platform, leaky training features | 59.0% | 16.7% | 23% | 55.2% | 387k |
| Platform integrity, rep matchmaking | 40.1% | 35.8% | 57% | 51.6% | 367k |

A game is fair when the favourite's true chance, from skill alone, is at most 65%, and lopsided above 75%.

- **Fair games rise from 40% to 62%.** Rep rewards time played, not skill, so today's
  matchmaker puts strong newcomers and smurfs among beginners. Games with a smurf in them are lopsided
  56% of the time today and 21% with ratings that move fast while an account is new.
- **Players stay.** Losing lopsided games, losing to cheaters and carrying AFK teammates make honest players quit.
  The platform keeps +9.4 pts more of them to the end of the season, and they play 11.5% more
  games.

### Integrity

| Design | Honest games vs a cheater | With an AFK farmer | Abusers banned | Days to ban | False bans per 10k | Honest days in shadow pool per 1k | Reviews that were abusers | Left in review queue per day |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Today's setup | 10.4% | 2.0% | 78% | 6.0 | 3.8 | 0 | 75% | 6 |
| Ratings + rules | 13.3% | 5.0% | 34% | 1.7 | 14.7 | 0 | 25% | 241 |
| **Platform** | 7.8% | 1.7% | 81% | 3.3 | 7.0 | 124 | 72% | 154 |
| Platform, model never retrained | 10.1% | 1.4% | 73% | 4.7 | 4.5 | 220 | 63% | 314 |
| Platform, no shadow pool | 12.3% | 2.4% | 80% | 4.7 | 1.9 | 0 | 70% | 144 |
| Platform, leaky training features | 11.9% | 2.0% | 76% | 0.3 | 3.8 | 209 | 65% | 146 |
| Platform integrity, rep matchmaking | 8.6% | 1.7% | 80% | 4.3 | 6.4 | 128 | 71% | 162 |

Review capacity is 10 players a day; every ban is a person's decision, and reviewers make mistakes
(they confirm 1% of the honest players they look at).

- **Against today's report-driven reviews, honest players meet a cheater 24% less often.**
- **Against fixed rules, honest players meet a cheater 41% less often.** Rules are strong while
  the telemetry matches their thresholds and ban sooner, but they bury reviewers in a queue and break when a patch
  moves the telemetry: on the held-out netcode patch they banned far fewer abusers and more honest players
  ([held-out log](docs/HELDOUT_LOG.md)).
- **The shadow pool matters most among the platform's parts:** suspects play each other until a person has looked, which cuts
  cheated games by 36% against review-only. At most 2% of scored players can be in it.

### MLOps

| Design | AUC offline (own training data) | AUC live, before the shock | AUC live, after | Models promoted | Rejected in shadow | Retrains started by drift |
|---|---:|---:|---:|---:|---:|---:|
| **Platform** | 0.929 | 0.986 | 0.977 | 7.3 | 2.0 | 1.3 |
| Platform, model never retrained | 0.941 | 0.987 | 0.963 | 1.0 | 0.0 | 0.0 |
| Platform, no shadow pool | 0.938 | 0.988 | 0.979 | 8.3 | 0.7 | 1.7 |
| Platform, leaky training features | 0.978 | 0.951 | 0.921 | 7.7 | 1.7 | 1.7 |
| Platform integrity, rep matchmaking | 0.939 | 0.987 | 0.980 | 7.3 | 1.7 | 1.0 |

- **A model that is never retrained decays** after a patch. Retraining cuts cheated games by 20%
  on average, but across three held-out seasons the interval crosses zero, so that claim failed
  ([held-out log](docs/HELDOUT_LOG.md)).
- **Leaky training features look better offline than they are:** AUC 0.978 on its own data. Trained on
  windows that include the days after each review, the model learns from what happened next, and live it lets
  more cheaters through: the point-in-time platform has 33% fewer cheated games.
- The online store is updated incrementally and is checked against the offline point-in-time query in the tests.

### Paired comparisons

| Comparison (same seeds) | Mean | 95% interval |
|---|---:|---:|
| Fair games, platform minus today | +21.9 pts | +17.6 pts to +26.2 pts |
| Fair games, skill minus rep matchmaking (same integrity) | +21.5 pts | +18.4 pts to +24.6 pts |
| Honest players kept, platform minus today | +9.4 pts | +6.6 pts to +12.3 pts |
| Honest player-games, platform vs today | 11.5% | 8.5% to 14.5% |
| Fewer games against a cheater than today | 24.2% | 16.1% to 32.3% |
| Fewer games against a cheater than ratings + rules | 40.5% | 33.6% to 47.4% |
| Fewer games against a cheater than a frozen model | 20.1% | -23.8% to 63.9% |
| Fewer games against a cheater than without the shadow pool | 36.1% | 26.4% to 45.8% |
| Fewer games against a cheater than with leaky features | 33.5% | 20.5% to 46.4% |
| False bans per 10k, platform minus rules | -7.713 | -34.393 to 18.968 |
| Live AUC after the shock, platform minus frozen | 0.015 | -0.030 to 0.059 |
| Leaky model: offline AUC minus live AUC | 0.046 | -0.066 to 0.158 |
| Platform: offline AUC minus live AUC | -0.051 | -0.070 to -0.033 |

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
| ✅ | The platform raises the share of fair games (favourite's true chance at most 65%) by at least 10 points over today. | 0.176 | 0.100 |
| ✅ | With the same integrity model, skill matchmaking adds at least 10 points of fair games over rep matchmaking. | 0.184 | 0.100 |
| ✅ | Fewer than 35% of games with a smurf in them are lopsided (today's setup is above 50%). | 0.205 | 0.350 |
| ✅ | The platform keeps at least 3 more points of honest players to the end of the season than today. | 0.066 | 0.030 |
| ✅ | Honest players play at least 5% more games than under today's setup. | 0.085 | 0.050 |
| ✅ | Honest players meet a cheater at least 10% less often than under today's report-driven reviews (mean over seasons). | 0.242 | 0.100 |
| ❌ | Retraining on drift and on schedule cuts cheated games against a frozen model (interval above zero). | -0.238 | 0.000 |
| ✅ | Holding suspects in a shadow pool until review cuts cheated games against review-only (interval above zero). | 0.264 | 0.000 |
| ✅ | Point-in-time training features cut cheated games against leaky features (interval above zero). | 0.205 | 0.000 |
| ✅ | Leaky features report a higher AUC offline than the model achieves online. | 0.046 | 0.000 |
| ✅ | Under 10 honest players per 10,000 are wrongly banned. | 7.036 | 10.000 |
| ✅ | After the patch, the serving model still ranks abusers above honest players with AUC of at least 0.90. | 0.977 | 0.900 |

### Development vs held-out

| Design | Fair games, dev | Fair games, held-out | Vs a cheater, dev | Vs a cheater, held-out | Kept, dev | Kept, held-out |
|---|---:|---:|---:|---:|---:|---:|
| Today's setup | 39.5% | 39.7% | 11.4% | 10.4% | 48.9% | 51.3% |
| Ratings + rules | 61.0% | 58.7% | 8.0% | 13.3% | 59.2% | 53.6% |
| **Platform** | 62.0% | 61.6% | 8.4% | 7.8% | 59.0% | 60.8% |
| Platform, model never retrained | 59.3% | 60.8% | 11.7% | 10.1% | 54.1% | 58.4% |
| Platform, no shadow pool | 60.0% | 59.5% | 13.0% | 12.3% | 53.0% | 54.2% |
| Platform, leaky training features | 58.5% | 59.0% | 14.2% | 11.9% | 52.2% | 55.2% |
| Platform integrity, rep matchmaking | 39.9% | 40.1% | 10.9% | 8.6% | 48.0% | 51.6% |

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
