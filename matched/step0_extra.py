"""MATCHED Step 0, report only: per map, median of our/log longest_path (both solved) and our CPU vs logged time.
Usage: python3 step0_extra.py <out_dir>"""
import sys, os, json, statistics as st
O = sys.argv[1]; pub = json.load(open(os.path.join(O, "shorten_published.json")))
rows = [json.loads(l) for l in open(os.path.join(O, "matched_step0.jsonl"))]
for m in ["offices_range1", "parallel_range4", "pyramid_range3_3d", "small_obstacles_range3_3d"]:
    rl, ct = [], []
    for r in rows:
        if r["tag"] != "step0_O2" or r["map"] != m or r["status"] != "solved": continue
        lg = pub[f"{m}|50|{r['instance']}"]["runs"][r["solver"] + "_SWAPPING_logs"]
        if lg["success"]: rl.append(r["longest_path"] / lg["longest_path"]); ct.append((r["cpu_s"], lg["time"]))
    print(f"{m:27s} both solved {len(rl)}: median ours/log longest_path {st.median(rl):.2f} (min {min(rl):.2f}, max {max(rl):.2f}); "
          f"median our CPU {st.median(c for c, _ in ct):.1f} s vs median logged time {st.median(t for _, t in ct):.1f}")
