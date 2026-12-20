#!/bin/sh
# Development runs for arm F (FAST_PROTOCOL.md): development sizes only. Usage: dev_matrix.sh <tag> <size> <ids "a b"> <params...>
H=${SCP_ROOT:?set SCP_ROOT to the root of this repository}; O=$H/out; cd $H/shorten
TAG=$1; SZ=$2; IDS=$3; shift 3
for m in offices_range1 parallel_range4 pyramid_range3_3d small_obstacles_range3_3d; do for i in $IDS; do
  echo "$m $i"
done; done | xargs -P 5 -n 2 sh -c 'python3 run_fast.py '$O'/fast_dev_'$TAG'.jsonl '$O'/fast_dev_plans/'$TAG' $0 '$SZ' $1 $1 1 0 ${BIN:-fast} 600 dev_'$TAG' '"$*"' > /dev/null'
python3 $H/shorten/dev_summary.py $O/fast_dev_$TAG.jsonl
