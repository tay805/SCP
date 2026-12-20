#!/bin/sh
# MATCHED100 (MATCHED100_PROTOCOL.md): build_O2_patched, cap 600 s CPU, 100 robots, 4 maps, ids 0-19, 3 solvers, at most 4 at a time.
M=${SCP_ROOT:?set SCP_ROOT to the root of this repository}/matched; O=$SCP_ROOT/out
export TMPDIR=${TMPDIR:-/tmp}
H=$(shasum -a 256 $M/build_O2_patched/rcmapf_solver | cut -d' ' -f1); echo "binary $H $(date)"
[ "$H" = 06d140d654aa574eae37e2474b4b4fe9aa7fb2f54de6116f53150b69ead32000 ] || { echo "HASH MISMATCH"; exit 1; }
python3 $M/run_matched100.py $O/matched100_results.jsonl $O/matched_plans/main100_c600 build_O2_patched 600 main100_c600 offices_range1,parallel_range4,pyramid_range3_3d,small_obstacles_range3_3d 0 19 CODM,CODM-BIDIR,CODM-OPT 4
echo "ALLDONE $(date)"
