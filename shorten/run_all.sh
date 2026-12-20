#!/bin/sh
# Full SHORTEN kill-test run: 4 maps x {50,100} x instances 0-19, 5 instances in parallel.
H=${SCP_ROOT:?set SCP_ROOT to the root of this repository}
cd $H/shorten
clang++ -O2 -std=c++17 -o shorten shorten.cpp 2>/dev/null
for m in offices_range1 parallel_range4 pyramid_range3_3d small_obstacles_range3_3d; do
  python3 run_shorten.py $H/out/shorten_results.jsonl $H/out/shorten_plans $m 50,100 0 19 5
done
echo ALLDONE
