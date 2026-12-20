#!/bin/sh
# Full ROBUST run (experiments/explore/ROBUST_PROTOCOL.md). 5 instances at a time. Budget read from out/robust_budget.json.
H=${SCP_ROOT:?set SCP_ROOT to the root of this repository}
O=$H/out
cd $H/shorten
BUD=$(python3 -c "import json;print(json.load(open('$O/robust_budget.json'))['budget'])")
echo "budget $BUD"
MAPS="offices_range1 parallel_range4 pyramid_range3_3d small_obstacles_range3_3d"
# Part D, twice (deterministic budget, seed 0, no CPU cap)
for rep in 1 2; do for m in $MAPS; do
  python3 run_robust.py $O/robust_D$rep.jsonl $O/robust_plans/D$rep $m 50,100 0 19 5 0 $BUD 0 D$rep
done; done
echo DDONE
# Part S: seeds 0,1,2, 60 s CPU for B2
for s in 0 1 2; do for m in $MAPS; do
  python3 run_robust.py $O/robust_S.jsonl $O/robust_plans/S_seed$s $m 50,100 0 19 5 $s 0 0 S
done; done
echo SDONE
# Part L: sizes 200, 300, 150; seed 0; budget x n/50; 600 s CPU cap per instance
for sz in 200 300 150; do for m in $MAPS; do
  python3 run_robust.py $O/robust_L.jsonl $O/robust_plans/L $m $sz 0 19 5 0 $BUD 600 L
done; done
echo ALLDONE
