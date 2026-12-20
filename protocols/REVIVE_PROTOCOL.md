# Idea 2 revived with a narrower claim: confirmation test (written 2026-12-18, before any run)

## Background
- SHORTEN kill test: PASS. ROBUST: seeds and fixed budget hold, scale rule fails. FAST: F1 (200 robots) and
  F3 (100 robots) hold, F2 (300 robots) fails. The author stopped the general claim and now revives a narrower one.
- Narrow claim to test: "Starting from a quick rally-sort-disperse plan, the frozen repair F gives connected,
  swap-free plans much shorter than the best published ones at 50 robots, within one minute as well as ten,
  and near the lower bound at 150 robots, on at least three of the four CODM* map families. The range-1 offices
  map is a stated weak spot. No claim above 200 robots."

## What is fixed
- Method: the FROZEN arm F exactly as in out/fast_freeze.txt (binary shorten/fast_frozen, sha256 9f0e2b02...a800,
  default settings). No code or setting changes. Check the hash before running and record it.
- Benchmark: CODM* public benchmark, swap rule on, maps offices_range1, parallel_range4, pyramid_range3_3d,
  small_obstacles_range3_3d, instances 0-19. Published best = shortest "Longest path" minus 1 over the five
  swap-rule solvers, from out/shorten_published.json (as in SHORTEN).
- Sizes 50 and 150. Neither was used to tune F (tuning used 125, 175, 250) and neither was in the FAST test set.
- Runs: seed 0 with CPU caps 600 s and 60 s; seeds 1 and 2 with cap 60 s. About 5 runs at a time.
  The cap covers F in full (distance table and clean-up included), as in FAST. B0 as in FAST (30 s, same seed).

## Rules (fixed now). Ratios are paired medians over instances where both numbers exist.
- C1 (quality, 10 min): at 50 robots, seed 0, cap 600: F makespan / published best <= 0.50 on at least 3 of 4 maps.
- C2 (speed, 1 min, all seeds): at 50 robots, cap 60: F / published best <= 0.70 on at least 3 of 4 maps,
  for each of seeds 0, 1 and 2 separately.
- C3 (mid scale): at 150 robots, seed 0, cap 600: F makespan / LB <= 3.0 on at least 3 of 4 maps, each counted
  map with at least 10 instances solved by B0.
- CONFIRMED only if C1, C2 and C3 all hold. If any fails: NOT CONFIRMED, report which, and do not adjust anything.
- Report, without a rule: per-map tables (solved counts, medians, share of instances where F is shorter than
  published, Wilcoxon signed-rank p per map at 50 robots), the offices numbers in full, stop reasons, CPU times,
  and the published solvers' own reported runtimes if the public logs give them (label them "not directly
  comparable: different machine").

## Checks
- In-program checker on every plan; the separate validator (val_plans.py) on ALL F plans of this test, with
  injected faults (shared cell, swap, disconnection).
- Streams: same sanity asserts as before; re-run only rows whose streams failed, and say so.
- Raw rows to out/revive_results.jsonl, plans to out/revive_plans/, analysis by script to out/revive_analysis.txt,
  validator log to out/revive_validator.txt. Never edit results by hand. No commits.

## Limits to state in the report
One machine; cap-bound runs depend on CPU timing; published numbers come from the authors' machine and runs;
no matched-hardware run of the published solvers (that needs their code and the author's permission to download it).
