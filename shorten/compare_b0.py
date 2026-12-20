"""Check that the extended shorten.cpp leaves the seed-0 default behaviour unchanged: compare B0 plans (seed 0)
from ROBUST runs with the B0 plans dumped in the SHORTEN run (out/shorten_plans), byte for byte after decompression.
Also compares B1 plans (B1 is deterministic given B0).
Usage: python3 compare_b0.py <out_dir> <robust plan subdir> [<robust plan subdir> ...]"""
import sys, os, glob, gzip
O = sys.argv[1]
for sub in sys.argv[2:]:
    for arm in ("B0", "B1"):
        same = diff = missing = 0; bad = []
        for f in sorted(glob.glob(os.path.join(O, "robust_plans", sub, f"*_{arm}.txt.gz"))):
            ref = os.path.join(O, "shorten_plans", os.path.basename(f))
            if not os.path.exists(ref): missing += 1; continue
            if gzip.open(f).read() == gzip.open(ref).read(): same += 1
            else: diff += 1; bad.append(os.path.basename(f))
        print(f"{sub} {arm}: identical to SHORTEN run {same}, different {diff} {bad}, no SHORTEN counterpart {missing}")
