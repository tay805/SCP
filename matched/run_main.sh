#!/bin/sh
# MATCHED main run (protocol + Amendment 2): build_O2_patched, caps 60 s and 600 s CPU, 50 robots, 4 maps, ids 0-19, 3 solvers, 5 at a time.
M=${SCP_ROOT:?set SCP_ROOT to the root of this repository}/matched; O=$SCP_ROOT/out
export TMPDIR=${TMPDIR:-/tmp}
H=$(shasum -a 256 $M/build_O2_patched/rcmapf_solver | cut -d' ' -f1); echo "binary $H $(date)"
[ "$H" = 06d140d654aa574eae37e2474b4b4fe9aa7fb2f54de6116f53150b69ead32000 ] || { echo "HASH MISMATCH"; exit 1; }
MAPS=offices_range1,parallel_range4,pyramid_range3_3d,small_obstacles_range3_3d; S=CODM,CODM-BIDIR,CODM-OPT
python3 $M/run_matched.py $O/matched_results.jsonl $O/matched_plans/main_c60 build_O2_patched 60 main_c60 $MAPS 0 19 $S 5
python3 $M/run_matched.py $O/matched_results.jsonl $O/matched_plans/main_c600 build_O2_patched 600 main_c600 $MAPS 0 19 $S 5
echo "ALLDONE $(date)"
