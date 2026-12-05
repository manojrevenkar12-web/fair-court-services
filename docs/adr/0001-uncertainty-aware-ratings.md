# ADR 0001: Uncertainty-aware ratings and balanced splits

## Context
Rep (games played plus wins) is a progression number. Matching on it puts strong newcomers and smurfs among
beginners, and the resulting lopsided losses are the largest driver of honest players quitting in this world.

## Decision
Each player has a rating and an uncertainty. A game moves the rating by a step proportional to the uncertainty,
which starts at 1 and shrinks by 8% per game to a floor. Lobbies are formed in rating order; of the ten ways to
split six players into two teams, the split with predicted win chance closest to 50% is used.

## Consequences
New and smurf accounts reach their level within a handful of games. Queue time is the same as today by
construction (lobbies are formed from the same queue each slot), so the trade-off between match quality and wait
is not studied here.
