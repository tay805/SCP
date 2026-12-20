# Robustness test for the shortening result (Idea 2 / M2)
Written 2026-12-15 by the orchestrator, BEFORE any run. Follows SHORTEN_PROTOCOL.md (PASS). Rules may not be changed after runs start; later changes go in a dated "Amendment (post hoc)" section and do not change the verdict.

## Question
Does the shortening result from SHORTEN_PROTOCOL.md hold (a) across random seeds, (b) under a fixed, reproducible search budget instead of a CPU-time limit, and (c) for larger teams?

## Fixed setup
- Same code as experiments/explore/shorten/ (B0 = r3.cpp probe, B1 = clean-up, B2 = windowed connected repair), same maps, ranges, swap rule ON, same published values (out/shorten_published.json) and same lower bound.
- No change to B2's search design (windows {8,16,32,64}, LaCAM-style DFS, budget per window, re-clean after splice).

## Parts
- **S (seeds):** sizes 50 and 100, instances 0-19, seeds 0, 1, 2 for both B0 and B2 (seed 0 may reuse the earlier run only if rerun gives the same B0 plan; otherwise rerun). 60 s CPU for B2 as before.
- **D (deterministic budget):** sizes 50 and 100, seed 0. B2 stops after a fixed total count of search work (PIBT step calls, summed over windows) instead of CPU time. The count is set ONCE as follows, before any D run: on offices 50 instance 0 (already used as the smoke instance), measure step calls per CPU second at seed 0 and set budget = 60 x that rate, rounded to 2 significant figures. Record the number. Run D twice to show identical output.
- **L (larger teams):** sizes 150, 200, 300 (every instance file that exists, up to 20 per map), seed 0, D budget scaled by n/50 (the work per step grows with the team), plus a 600 s CPU cap per instance. Published values are used where any exist.

## Decision rules (fixed)
- **R1 seeds:** at 50 robots, B2's paired median ratio to published is <= 0.5 for each of the 3 seeds on at least 3 of the 4 maps.
- **R2 budget:** under D, at 50 robots, the same (<= 0.5 on at least 3 of 4 maps), AND the two D runs give identical makespans on every instance.
- **R3 scale:** at 200 robots, on at least 3 of the 4 maps: B2 solves at least 10 instances (limited by B0) AND B2's median makespan / LB is <= 3.0 AND the median cut (B1 - B2)/B1 is >= 0.30.
- **ROBUST** only if R1, R2 and R3 all hold. Otherwise NOT ROBUST: stop and report which rule failed.
- Report only (no rule): 300 robots; 100 robots per seed; per-map paired Wilcoxon signed-rank test of B2 vs published at 50 robots (seed 0), with p-values; spread of B2 makespan over seeds (median of per-instance max/min).
- A map with fewer than 5 published pairs or fewer than 5 solved instances fails that map's condition.

## Checks
In-program checker on every plan. A separate Python validator on at least 10 plans per part and on all plans at 300 robots, with injected faults (shared cell, swap, disconnection) caught.

## Out of scope
No tuning on test instances. No other solvers run. Raw outputs in experiments/explore/out/robust_*; nothing edited by hand.
