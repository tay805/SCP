# Kill test: connection-keeping plan shortening (Idea 2 / M2)
Written 2026-12-15 by the orchestrator, BEFORE any run. Rules below may not be changed after runs start. Any later change goes in a dated "Amendment" section marked post hoc, and the original rule still decides the verdict.

## Question
Our simple connected planner (rally-sort-disperse, experiments/explore/gap_probes/connected/r3.cpp) makes plans many times longer than published ones. Does a simple connection-keeping repair (windowed re-planning) shorten them by a lot more than trivial clean-up does? If trivial clean-up already closes the gap, no method is needed. If simple repair barely helps, the idea has no traction now.

## Benchmark (fixed)
- CODM* public instances (github.com/VictorienDesbois/codm_star, experiments/generation/data), swap rule ON (two robots may not exchange places in one step).
- Maps and ranges as in the probe: offices range 1; parallel (rooms) range 4; pyramid range 3 (3D); small_obstacles range 3 (3D).
- Sizes 50 and 100 robots, instances 0-19 each: 160 instances.
- Published best makespan per instance = shortest makespan among the swap-rule solver logs in that repository (all five swap-rule solvers). Only instances where a published solver succeeded have a published value.
- Lower bound LB = longest single-robot shortest path (ignores connection).

## Arms
- **B0**: the probe plan from r3.cpp (one seed 0, 30 s CPU, same settings as the earlier probe).
- **B1, trivial clean-up of B0**: (a) cut loops: if a configuration repeats, delete everything between the repeats; (b) step merging: replace Q_t, Q_t+1, Q_t+2 by Q_t, Q_t+2 whenever Q_t -> Q_t+2 is itself a legal single step (each robot stays or moves one edge, no shared cell, no swap, team connected). Repeat (a) and (b) until nothing changes. Also try (c) per-robot wait removal: move one robot's later move one step earlier when the result stays legal. Stop when no change.
- **B2, simple connection-keeping repair on top of B1**: repeated windows [t, t+w], w drawn from {8, 16, 32, 64}; endpoints Q_t and Q_t+w fixed; search for a legal connected plan from Q_t to Q_t+w shorter than w (connection-filtered PIBT/LaCAM-style search toward the labeled targets Q_t+w, bounded node budget); splice if found, then re-run B1 clean-up. 60 s CPU per instance in total for B2. Seed 0.
- Every plan of every arm passes a checker: ends correct, no shared cell, only legal moves, no swap, connected at every step. A separate Python validator re-checks a sample of at least 10 plans per arm, and must catch injected faults (shared cell, swap, disconnection).

## Metrics
Makespan; ratio to published best (paired, only instances with both); ratio to LB (all solved instances). Medians per map and size. Runtime.

## Decision rules (fixed)
- **K1, trivial closes it -> KILL.** If B1's paired median ratio to published is <= 2.0 on at least 3 of the 4 maps at 50 robots, plain clean-up is enough and no method is needed.
- **K2, simple repair gives no traction -> KILL.** Compute, per map at 100 robots (over instances solved by B0), the median relative cut (B1 - B2) / B1. If this cut is below 0.30 on 2 or more of the 4 maps, the idea is not supported.
- **PASS** only if neither K1 nor K2 fires AND, at 50 robots, B2's paired median ratio to published is at most 0.7 x B1's on at least 3 of the 4 maps.
- Anything else: NOT SUPPORTED; stop.
- If a map has fewer than 5 solved instances (or fewer than 5 published pairs for K1/PASS), it counts as failing that map's condition for PASS and as not triggering K1 for that map.

## Not in scope
No tuning of B2 on the test instances beyond the fixed settings above. No other solvers run. Results are raw files under experiments/explore/out/shorten_*; nothing edited by hand.
