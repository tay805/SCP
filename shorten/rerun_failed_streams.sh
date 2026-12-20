#!/bin/sh
# Re-run the 8 instances whose first run got no program output: raw.githubusercontent.com answered with
# transient HTTP 307 redirects (curl had no -L), so the instance never reached the solver. Same binary, same settings.
H=${SCP_ROOT:?set SCP_ROOT to the root of this repository}
O=$H/out/shorten_results_rerun.jsonl
cd $H/shorten
python3 run_shorten.py $O $H/out/shorten_plans small_obstacles_range3_3d 50 8 8 1 &
python3 run_shorten.py $O $H/out/shorten_plans small_obstacles_range3_3d 50 10 10 1 &
python3 run_shorten.py $O $H/out/shorten_plans small_obstacles_range3_3d 100 1 1 1 &
python3 run_shorten.py $O $H/out/shorten_plans small_obstacles_range3_3d 100 13 13 1 &
python3 run_shorten.py $O $H/out/shorten_plans small_obstacles_range3_3d 100 14 14 1 &
wait
python3 run_shorten.py $O $H/out/shorten_plans small_obstacles_range3_3d 100 16 16 1 &
python3 run_shorten.py $O $H/out/shorten_plans small_obstacles_range3_3d 100 17 17 1 &
python3 run_shorten.py $O $H/out/shorten_plans small_obstacles_range3_3d 100 19 19 1 &
wait
echo RERUNDONE
