#!/bin/sh
# MATCHED Amendment 2 (i): Step 0 sample (ids 0-9, 120 s CPU cap) with the glibc-rand build.
M=${SCP_ROOT:?set SCP_ROOT to the root of this repository}/matched; O=$SCP_ROOT/out
export TMPDIR=${TMPDIR:-/tmp}
shasum -a 256 $M/build_O2_patched_glibcrand/rcmapf_solver
python3 $M/run_matched.py $O/matched_step0_shim.jsonl $O/matched_plans/step0_shim build_O2_patched_glibcrand 120 step0_shim offices_range1,parallel_range4,pyramid_range3_3d,small_obstacles_range3_3d 0 9 CODM,CODM-BIDIR,CODM-OPT 5
python3 $M/val_plans_matched.py $O/matched_plans/step0_shim 0,1,2,3,4,5,6,7,8,9 CODM,CODM-BIDIR,CODM-OPT 50 > $O/matched_step0_shim_validator.txt 2>&1
echo ALLDONE
