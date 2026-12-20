"""Copy of analyze_step0.py for the glibc-rand build (Amendment 2 i). MATCHED Step 0 analysis: our runs (120 s CPU cap, instances 0-9) vs the public CSV logs (success, longest_path),
and build-to-build agreement (default -Og build vs -O2 build; -O2 unpatched vs -O2 patched).
Usage: python3 analyze_step0.py <out_dir> > out/matched_step0_analysis.txt"""
import sys, os, json
from collections import defaultdict
O = sys.argv[1]
MAPS = ["offices_range1", "parallel_range4", "pyramid_range3_3d", "small_obstacles_range3_3d"]; SOLV = ["CODM", "CODM-BIDIR", "CODM-OPT"]
pub = json.load(open(os.path.join(O, "shorten_published.json")))
R = defaultdict(dict)
for l in open(os.path.join(O, "matched_step0_shim.jsonl")):
    r = json.loads(l); R[r["tag"]][(r["map"], r["instance"], r["solver"])] = r
def ours(tag, k): r = R[tag].get(k); return None if r is None else (1 if r["status"] == "solved" else 0, r["longest_path"] if r["status"] == "solved" else 0, r)
print("=== Step 0: our -O2 glibc-rand build (cap 120 s CPU) vs public log, per map and solver, instances 0-9 ===")
print("columns: success agree | both solved | longest_path equal among both solved | ours shorter / longer | ours solved only / log solved only | our CPU median")
tot = defaultdict(int)
for m in MAPS:
    for s in SOLV:
        c = defaultdict(int); cpus = []
        for i in range(10):
            k = (m, i, s); o = ours("step0_shim", k); lg = pub.get(f"{m}|50|{i}", {}).get("runs", {}).get(s + "_SWAPPING_logs")
            if o is None or lg is None: c["missing"] += 1; continue
            cpus.append(o[2]["cpu_s"])
            c["n"] += 1; c["succ_agree"] += o[0] == lg["success"]
            if o[0] and lg["success"]:
                c["both"] += 1; c["eq"] += o[1] == lg["longest_path"]; c["shorter"] += o[1] < lg["longest_path"]; c["longer"] += o[1] > lg["longest_path"]
            c["ours_only"] += o[0] and not lg["success"]; c["log_only"] += lg["success"] and not o[0]
        for x in c: tot[x] += c[x]
        cpus.sort()
        print(f"{m:27s} {s:11s} n {c['n']:2d} | success agree {c['succ_agree']:2d} | both {c['both']:2d} | equal {c['eq']:2d} | shorter {c['shorter']:2d} longer {c['longer']:2d} | ours-only {c['ours_only']} log-only {c['log_only']} | cpu median {cpus[len(cpus)//2] if cpus else float('nan'):.1f}"
              + (f" | missing {c['missing']}" if c["missing"] else ""))
print(f"\nTOTAL: runs {tot['n']}, success agree {tot['succ_agree']}, both solved {tot['both']}, longest_path equal {tot['eq']} ({tot['eq']}/{tot['both']}), "
      f"ours shorter {tot['shorter']}, longer {tot['longer']}, ours-only {tot['ours_only']}, log-only {tot['log_only']}")
print("Stop rule: if plan lengths differ on most instances (equal < half of both-solved), stop and report before the main run ->",
      "LENGTHS DIFFER ON MOST" if tot["both"] and tot["eq"] < tot["both"] / 2 else "lengths agree on at least half")

def cmp(ta, tb, label):
    c = defaultdict(int)
    for k, ra in R[ta].items():
        rb = R[tb].get(k)
        if rb is None: continue
        c["n"] += 1; sa, sb = ra["status"] == "solved", rb["status"] == "solved"
        c["status_agree"] += sa == sb
        if sa and sb: c["both"] += 1; c["eq"] += ra["longest_path"] == rb["longest_path"]
    print(f"{label}: paired runs {c['n']}, success agree {c['status_agree']}, both solved {c['both']}, longest_path equal {c['eq']}")
print("\n=== Build agreement (no rule) ===")
#cmp("step0_default", "step0_shim", "default (-Og -g, unpatched) vs -O2 patched")
#cmp("step0_O2orig", "step0_shim", "-O2 unpatched vs -O2 patched (instances 0-2)")
print("\nStatus counts per tag:", {t: dict(sorted(defaultdict(int, {s: sum(1 for r in R[t].values() if r['status'] == s) for s in {r['status'] for r in R[t].values()}}).items())) for t in R})
