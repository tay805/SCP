# MATCHED100: same-machine comparison at 100 robots (written 2026-12-19, before any 100-robot run of their solvers)

Why: agreed with the author on 2026-12-19: run this only if the 50-robot same-machine comparison passes. It passed
(MATCHED_PROTOCOL.md, M1 4/4, M2 4/4). After this run, Idea 2 experiments stop at the agreed scope.

What I have already seen (disclosed): F against the public logs at 100 robots (earlier tests), and the 50-robot
same-machine result. I have seen no 100-robot run of their solvers on this machine.

Setup (identical to the MATCHED main run unless stated):
- Their side: CODM, CODM-BIDIR, CODM-OPT, binary matched/build_O2_patched (commit ba95b94, output-only patch),
  same runner (run_matched.py), CPU cap 600 s, 100 robots, all four maps, instances 0-19. 240 runs.
  At most 4 runs at a time (another test is using the machine).
- Our side: no new runs. F rows are the frozen-method rows already in out/fast_test.jsonl
  (size 100, cap 600, seed 0, binary fast_frozen). They may not be re-run or replaced.
- "Theirs" per instance = shortest plan among the three solvers that passes our validator. Crash, cap or
  invalid plan = no plan. Every returned plan is validated, with injected faults.
- Pairs = instances where both sides have a plan. A map counts only if it has at least 5 pairs.

Rules (fixed now):
- CONFIRMED-100: at least 2 maps count, and paired median F/theirs <= 0.50 on at least 3 maps
  (or on all counting maps if fewer than 3 count, with at least 2).
- FAILED-100: at least 2 maps count and the above does not hold.
- INCONCLUSIVE-100: fewer than 2 maps count (their solvers return too few plans at 100 here).
  Then report coverage only; no length claim at 100 on this machine.
Report-only: solved counts per side and map, instances solved by only one side, F shorter counts, Wilcoxon p,
CPU medians, crashes, F against min(theirs here, public log).
Standing limit: their solvers here do not reproduce their public logs; label every number
"their solvers, commit ba95b94, built and run on our machine".
