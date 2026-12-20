"""Stream the five swap-rule solver CSV logs from the public codm_star repo and record, per instance,
the shortest logged 'longest_path' among successful runs. Output: out/shorten_published.json (not edited by hand).
Note: CODM* logs 'Longest path' = size of the longest per-agent path in the execution (src/main.cpp,
get_longest_path_size); used here as the published makespan, as in the earlier probe (may be makespan+1).
Usage: python3 fetch_published.py <out.json>"""
import subprocess, json, sys
B = "https://raw.githubusercontent.com/VictorienDesbois/codm_star/main/experiments/results/compute_results/logs/"
SOLVERS = ["CCASTAR_SWAPPING_logs", "ODRM_SWAPPING_logs", "CODM_SWAPPING_logs", "CODM-BIDIR_SWAPPING_logs", "CODM-OPT_SWAPPING_logs"]
MAPS = ["offices_range1", "parallel_range4", "pyramid_range3_3d", "small_obstacles_range3_3d"]
out = {"_source": B, "_solvers": SOLVERS, "_failed": []}
for m in MAPS:
    for n in (50, 100):
        for s in SOLVERS:
            url = f"{B}{s}/{m}_agents{n}.csv"
            t = subprocess.run(["curl", "-sSf", "-m", "90", url], capture_output=True, text=True)
            if t.returncode:
                print("FAILED", url, file=sys.stderr); out["_failed"].append(url); continue
            for l in t.stdout.strip().split("\n")[1:]:
                e, ok, lp, tm = l.split(";")
                i = int(e.rsplit("_", 1)[1]); k = f"{m}|{n}|{i}"
                r = out.setdefault(k, {"map": m, "size": n, "instance": i, "runs": {}})
                r["runs"][s] = {"success": int(ok), "longest_path": int(lp), "time": float(tm)}
for k, r in out.items():
    if k.startswith("_"): continue
    ok = sorted((v["longest_path"], s) for s, v in r["runs"].items() if v["success"] == 1)
    r["published_best"] = ok[0][0] if ok else None
    r["published_solver"] = ok[0][1] if ok else None
json.dump(out, open(sys.argv[1], "w"), indent=0, sort_keys=True)
for m in MAPS:
    for n in (50, 100):
        rs = [out.get(f"{m}|{n}|{i}") for i in range(20)]
        print(m, n, "instances with published:", sum(1 for r in rs if r and r["published_best"] is not None),
              "solver files:", len({s for r in rs if r for s in r["runs"]}))
