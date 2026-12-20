#!/bin/sh
# REVIVE confirmation test (REVIVE_PROTOCOL.md): frozen binary, hash checked first, unchanged run_fast.py.
H=${SCP_ROOT:?set SCP_ROOT to the root of this repository}; O=$H/out; cd $H/shorten
WANT=9f0e2b02d5cade99ca8f62354e95c9ee41f197d98304f6ef0c6de42f2b54a800; HAVE=$(shasum -a 256 fast_frozen | cut -d' ' -f1)
[ "$WANT" = "$HAVE" ] || { echo "BINARY HASH MISMATCH $WANT $HAVE"; exit 1; }
echo "binary hash ok $HAVE $(date)"
MAPS="offices_range1 parallel_range4 pyramid_range3_3d small_obstacles_range3_3d"
for s in 0 1 2; do for m in $MAPS; do
  python3 run_fast.py $O/revive_results.jsonl $O/revive_plans/s${s}_c60 $m 50 0 19 5 $s fast_frozen 60 s${s}_c60
done; done
for m in $MAPS; do
  python3 run_fast.py $O/revive_results.jsonl $O/revive_plans/s0_c600 $m 50,150 0 19 5 0 fast_frozen 600 s0_c600
done
echo "ALLDONE $(date)"
