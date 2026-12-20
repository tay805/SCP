#!/bin/sh
# MATCHED Step 0: reproduction on instances 0-9 per map, 120 s CPU cap (their logs suggest a 120 s limit), three solvers.
M=${SCP_ROOT:?set SCP_ROOT to the root of this repository}/matched; O=$SCP_ROOT/out
export TMPDIR=${TMPDIR:-/tmp}
MAPS=offices_range1,parallel_range4,pyramid_range3_3d,small_obstacles_range3_3d; S=CODM,CODM-BIDIR,CODM-OPT
python3 $M/run_matched.py $O/matched_step0.jsonl $O/matched_plans/step0_O2 build_O2_patched 120 step0_O2 $MAPS 0 9 $S 5
python3 $M/run_matched.py $O/matched_step0.jsonl $O/matched_plans/step0_default build_default_orig 120 step0_default $MAPS 0 9 $S 5
python3 $M/run_matched.py $O/matched_step0.jsonl $O/matched_plans/step0_O2orig build_O2_orig 120 step0_O2orig $MAPS 0 2 $S 5
echo ALLDONE
