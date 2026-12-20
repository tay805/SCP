#!/bin/sh
# Optional. The scripts download benchmark files from the branch "main" of the CODM* repository,
# as they did when the paper's runs were made. This script rewrites them to download from the
# commit that the paper cites instead. It changes run_fast.py and val_plans.py, so their hashes
# will no longer match out/fast_freeze.txt; the solver source is not touched.
set -e
cd "${SCP_ROOT:?set SCP_ROOT to the root of this repository}"
C=ba95b9457a38c2ad7cfa1d65e79c769bbbe19ea0
for f in shorten/run_fast.py shorten/run_robust.py shorten/run_shorten.py shorten/val_plans.py \
         shorten/check_old_new.py shorten/fetch_published.py \
         matched/fetch_data.py matched/fetch_data100.py matched/val_plans_matched.py; do
  sed -i.bak "s|codm_star/main/|codm_star/$C/|g" "$f" && rm -f "$f.bak"
done
echo "instance downloads pinned to $C"
