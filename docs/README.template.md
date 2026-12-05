# fair-court-services

**Real-time ML decision services for an online basketball mode**, the kind of park and pro-am play NBA 2K runs:

- **Matchmaking:** who plays whom, and how the teams are split.
- **Integrity:** who looks like a cheater, a lag-switcher or an AFK rep farmer, and what happens next (nothing, a
  shadow pool, or a human review that can end in a ban).
- **MLOps underneath:** a feature store with point-in-time training rows and an online store that matches it, a
  model registry where a new model must earn promotion in shadow, and retraining when a patch moves the data.

The players are simulated, with an answer key: each one has a true skill and a true kind (honest, smurf, macro
user, lag-switcher, AFK farmer). Every design plays the same seasons, and the results below are from
{{primary_split}}.

![console](docs/screenshots/console.png)

## Results

### Matchmaking

{{matchmaking_table}}

A game is fair when the favourite's true chance, from skill alone, is at most 65%, and lopsided above 75%.

- **Fair games rise from {{fair_today}} to {{fair_platform}}.** Rep rewards time played, not skill, so today's
  matchmaker puts strong newcomers and smurfs among beginners. Games with a smurf in them are lopsided
  {{smurf_today}} of the time today and {{smurf_platform}} with ratings that move fast while an account is new.
- **Players stay.** Losing lopsided games, losing to cheaters and carrying AFK teammates make honest players quit.
  The platform keeps {{retention_gain}} more of them to the end of the season, and they play {{games_gain}} more
  games.

### Integrity

{{integrity_table}}

Review capacity is {{review_capacity}} players a day; every ban is a person's decision, and reviewers make mistakes
(they confirm 1% of the honest players they look at).

- **Against today's report-driven reviews, honest players meet a cheater {{exposure_vs_today}} less often.**
- **Against fixed rules, honest players meet a cheater {{exposure_vs_rules}} less often.** Rules are strong while
  the telemetry matches their thresholds and ban sooner, but they bury reviewers in a queue and break when a patch
  moves the telemetry: on the held-out netcode patch they banned far fewer abusers and more honest players
  ([held-out log](docs/HELDOUT_LOG.md)).
- **The shadow pool matters most among the platform's parts:** suspects play each other until a person has looked, which cuts
  cheated games by {{exposure_vs_shadow}} against review-only. At most {{shadow_max}} of scored players can be in it.

### MLOps

{{mlops_table}}

- **A model that is never retrained decays** after a patch. Retraining cuts cheated games by {{exposure_vs_frozen}}
  on average, but across three held-out seasons the interval crosses zero, so that claim failed
  ([held-out log](docs/HELDOUT_LOG.md)).
- **Leaky training features look better offline than they are:** AUC {{leaky_offline}} on its own data. Trained on
  windows that include the days after each review, the model learns from what happened next, and live it lets
  more cheaters through: the point-in-time platform has {{exposure_vs_leaky}} fewer cheated games.
- The online store is updated incrementally and is checked against the offline point-in-time query in the tests.

### Paired comparisons

{{paired_table}}

### Serving

{{serving_table}}

One process, one CPU worker. The lobby call is a ten-way split search; the integrity call scores 20 players with
the gradient-boosted model. One request at a time, the p99 is {{lobby_p99}} ms for a lobby and {{score_p99}} ms for
a 20-player batch. Under load the numbers are queueing on one worker; production would run more workers behind
the load balancer.

## Claims

Written in [`configs/evals.yml`](configs/evals.yml) on the development seasons before the held-out run, locked in
[`reports/heldout.lock`](reports/heldout.lock). **{{claims_held}} hold.**

{{claims}}

### Development vs held-out

{{dev_vs_heldout}}

The development seasons include:
{{dev_shocks}}

The held-out seasons face different shocks, unseen while building:
{{heldout_shocks}}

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
  {{shadow_max}}) they play in the shadow pool until reviewed. Cleared players are not reviewed again for 14 days.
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
