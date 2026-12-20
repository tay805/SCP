# Kill test: a faster connection-keeping repair for 200-300 robots
Written 2026-12-16 by the orchestrator, BEFORE any code or run. Follows ROBUST_PROTOCOL.md (NOT ROBUST: R3 scale failed because B1 clean-up and B2 repair ran out of the 600 s CPU cap at 200-300 robots). Rules may not be changed after test runs start; later changes go in a dated "Amendment (post hoc)" section and do not change the verdict.

## Question
Can a repair designed for speed make plans for 200-300 connected robots short (close to the lower bound) within the same 600 s CPU cap, where the current repair (B1 + B2) fails?

## Arm F (the faster repair), design freedom
F starts from the same B0 plan (r3.cpp rally-sort-disperse, seed 0) and must keep every step legal and connected (same checker). Its internals are open, but it must not use B1's global repeat-until-no-change clean-up as a first stage. Ideas allowed (not required): local, incremental clean-up that only re-checks steps near a change; windows chosen where the plan wastes most (window length far above the distance between its end configurations); long-jump windows (try to reach Q_t+w from Q_t for large w, e.g. 128-1024, with connection-filtered PIBT/LaCAM-style search toward the labeled targets); incremental connectivity checks. Anything that keeps a plan legal is allowed, except calling other published solvers.

## Development vs test (no peeking)
- **Development set (may tune freely):** sizes 175 and 250, all 4 maps, instances 0-19, plus anything at 50-150.
- **Test set (run once, after the design is frozen):** sizes 200 and 300, all 4 maps, instances 0-19, seed 0. Also size 100 for the no-regression rule.
- Before the test runs, record the frozen F settings and the git-free hash (sha256) of the source and binary in out/fast_freeze.txt. Test runs must use exactly that binary.

## Limits
600 s CPU per instance for F in total, including any clean-up, same machine, about 5 runs at a time (same as part L). B0 time is not counted (as before).

## Decision rules (fixed)
- **F1 (200 robots):** on at least 3 of the 4 maps, F's median makespan / LB is <= 3.0 over instances solved by B0 (at least 10 solved).
- **F2 (300 robots):** on at least 2 of the maps where B0 solves at least 5 instances, F's median makespan / LB is <= 3.0.
- **F3 (no harm at 100):** on every map, F's median makespan / LB at 100 robots is at most 1.2 x the B2 value from ROBUST part D (offices 6.93, rooms 1.38, pyramid 1.26, small_obstacles 1.08).
- **PASS** only if F1, F2 and F3 all hold. Otherwise FAIL: stop.
- Report only: per-map tables at 100, 200, 300 (F / LB, cut vs B0, CPU used, stop reason); comparison with part L's B2 at 200 and 300; paired ratio to published wherever published values exist.

## Checks
In-program checker on every plan. Separate Python validator (val_plans.py) on all F plans at 200 and 300, with injected faults caught. Raw outputs in experiments/explore/out/fast_*; nothing edited by hand; one analysis script computes the rules from raw files.
