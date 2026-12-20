# Idea 2: same-machine comparison against the published solvers (written 2026-12-19, before any build or run)

## Why
REVIVE is CONFIRMED, but "published best" came from the authors' machine with what looks like a 120 s limit.
A reviewer will ask what their solvers do on our machine with the same time we give ours.

## What is fixed
- Their code: experiments/third_party/codm_star at commit ba95b94 (see COMMITS.txt), built as their README says
  (meson, their default options). No source changes. If a change is needed to compile on this machine,
  record the exact patch in COMMITS.txt and keep it free of algorithm changes.
- Solvers: CODM, CODM-BIDIR, CODM-OPT, with the swap rule on (-s true). ODrM* and CCA* are left out because
  their public logs show 0 successes at 50 robots on offices; say so.
- Our side: the F rows already in out/revive_results.jsonl (50 robots, seed 0, caps 60 s and 600 s). No new F runs.
- Instances: 50 robots, four maps, instances 0-19 (same streamed files as REVIVE).
- Limits for their solvers: CPU caps 60 s and 600 s per solver per instance, about 5 runs at a time, same machine.
- Their plan length: read from the solver's own output; every plan they return is also checked by our validator
  (legal moves, no shared cell, no swap, connected at every step, right start and goal). An invalid plan counts
  as a failure and is listed.

## Step 0 (sanity, no rule): reproduction
On 10 instances per map, compare our run of each solver with its public log (success, longest_path).
Report agreement. If plan lengths differ on most instances, stop and report before the main run.

## Rules (fixed now). "Theirs" = shortest valid plan among the three solvers on our machine, per instance.
Paired medians over instances where both F and theirs exist.
- M1 (equal time, 10 min): F at cap 600 / theirs at cap 600 <= 0.50 on at least 3 of 4 maps.
- M2 (equal time, 1 min): F at cap 60 / theirs at cap 60 <= 0.70 on at least 3 of 4 maps.
- MATCHED CONFIRMED only if M1 and M2 both hold. Otherwise NOT CONFIRMED; report which; adjust nothing.
- Report without a rule: per map, solved counts for each side (and instances only one side solves), medians,
  share of instances where F is shorter, Wilcoxon p, CPU times of both sides, and whether more time shortens
  their plans (cap 60 vs 600). State plainly that their solvers usually finish faster than F's cap.

## Outputs
out/matched_results.jsonl, out/matched_plans/, out/matched_analysis.txt (by script), out/matched_validator.txt.
Never edit results by hand. No commits.

## Amendment 1 (2026-12-19, before any build or run)
- Boost is not installed system-wide. It is used from experiments/third_party/boost_1_86_0/boost-1.86.0 (headers,
  and Boost.ProgramOptions compiled from its own sources). If meson cannot find it this way, compile the solver's
  five source files plus main.cpp directly with g++ and the same include paths; the unit tests (gtest) are not needed.
  Record the exact commands.
- Their meson default is optimization level g (debug-friendly). To be fair to their solvers, the main run uses a
  build at -O2 (this can only help them on time). Step 0 also runs the default-options build on the same sample
  and reports whether plan lengths differ between the two builds. No source changes in either build.

## Amendment 2 (2026-12-19, after Step 0, before the main run)
Step 0 result: on 87 solver runs solved both here and in the public logs, 0 give the same plan length (ours
shorter 37, longer 50; ratios 0.16 to 7.0). Our three builds agree with each other, and all 93 plans returned
here pass the validator. Likely cause (not tested): the sub-planner calls unseeded rand(), which differs between
macOS and Linux C libraries; a different code version behind the logs is also possible.
Decision by the orchestrator, recorded before the main run:
- The main run goes ahead with rules M1 and M2 unchanged. It is labelled "their solvers, commit ba95b94, built
  and run on our machine". The Step 0 disagreement is stated next to every result. Crashes count as failures
  and are listed.
- Report only, no rule: (i) a build that links a glibc-compatible rand()/srand() (separate C file, no change to
  their sources) rerun on the Step 0 sample at the 120 s cap, with agreement against the public logs; if it
  reproduces the logs, say so, and also run it in the main design and report M1/M2 for it as a sensitivity row.
  (ii) For each instance, F against the best of everything known for their solvers: this machine's runs
  (both rand variants, both caps) and the public logs.
- An orchestrator's unofficial look at Step 0 rows (F at cap 600 against the best of their three solvers here at
  120 s, instances 0-9) was made before this amendment: paired median 0.36 offices, 0.21 rooms, 0.09 pyramid,
  0.15 small_obstacles. It is disclosed here because it was seen before the main run; rules were not changed.
