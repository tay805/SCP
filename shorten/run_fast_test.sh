#!/bin/sh
# FAST test set, run once with the frozen binary (hash checked against out/fast_freeze.txt first).
H=${SCP_ROOT:?set SCP_ROOT to the root of this repository}; O=$H/out; cd $H/shorten
WANT=$(grep " fast_frozen$" $O/fast_freeze.txt | cut -d' ' -f1); HAVE=$(shasum -a 256 fast_frozen | cut -d' ' -f1)
[ "$WANT" = "$HAVE" ] || { echo "BINARY HASH MISMATCH $WANT $HAVE"; exit 1; }
echo "binary hash ok $HAVE"
for sz in 200 300 100; do for m in offices_range1 parallel_range4 pyramid_range3_3d small_obstacles_range3_3d; do
  python3 run_fast.py $O/fast_test.jsonl $O/fast_plans/test $m $sz 0 19 5 0 fast_frozen 600 test
done; done
echo ALLDONE
