"""Compute REVIVE rules C1, C2, C3, the verdict and the report-only tables from raw files
(experiments/explore/REVIVE_PROTOCOL.md, fixed before any run).
Usage: python3 analyze_revive.py <out_dir> > out/revive_analysis.txt
Reads out_dir/revive_results.jsonl (+ revive_results_rerun.jsonl for instance-runs with no program output, if any)
and out_dir/shorten_published.json (published best = shortest successful logged longest_path, minus 1 per protocol)."""
import sys, os, json, statistics as st
from collections import defaultdict
O = sys.argv[1]
MAPS = ["offices_range1", "parallel_range4", "pyramid_range3_3d", "small_obstacles_range3_3d"]
PUBSHIFT = 1
def load(f):
    p = os.path.join(O, f); return [json.loads(l) for l in open(p)] if os.path.exists(p) else []
def key(r): return (r["part"], r["map"], r["size"], r["instance"])
rows = load("revive_results.jsonl"); rr = load("revive_results_rerun.jsonl")
failed = {key(r) for r in rows if "LB" not in r}
add = [r for r in rr if key(r) in failed]
print(f"instance-runs with no program output: {sorted(failed)}; replaced by {len(add)} rows from revive_results_rerun.jsonl")
rows = [r for r in rows if key(r) not in failed] + add
R = defaultdict(dict)  # (part, arm) -> (map, size, inst) -> row
for r in rows:
    if "LB" not in r: continue
    k = (r["map"], r["size"], r["instance"])
    if k in R[(r["part"], r["arm"])]: print("DUPLICATE", r["part"], r["arm"], k)
    R[(r["part"], r["arm"])][k] = r
print("parts:", sorted({p for p, a in R}), "| binaries:", sorted({r.get("binary") for d in R.values() for r in d.values()}),
      "| F params:", sorted({r.get("fparams") for d in R.values() for r in d.values()}), "| caps:", sorted({(r["part"], r["cap"]) for d in R.values() for r in d.values()}))
bad = [(p, a, k, r.get("checker")) for (p, a), d in R.items() for k, r in d.items() if r["solved"] == 1 and r.get("checker") != "ok"]
print("solved plans failing the in-program checker:", bad)
def ok(p, a, k): r = R.get((p, a), {}).get(k); return r is not None and r["solved"] == 1 and r.get("checker") == "ok"
print("B0-solved instances without a checked F plan:", [(p, k) for (p, a), d in R.items() if a == "B0" for k in d if ok(p, "B0", k) and not ok(p, "F", k)])
pub = json.load(open(os.path.join(O, "shorten_published.json")))
def pb(m, n, i, shift=PUBSHIFT):
    e = pub.get(f"{m}|{n}|{i}"); return None if not e or e.get("published_best") is None else e["published_best"] - shift
def med(x): return st.median(x) if x else float("nan")

def wilcoxon(d):
    d = [x for x in d if x != 0]; n = len(d)
    if n == 0: return float("nan"), 0, float("nan")
    a = sorted(range(n), key=lambda i: abs(d[i])); rk = [0.0] * n; i = 0
    while i < n:
        j = i
        while j + 1 < n and abs(d[a[j + 1]]) == abs(d[a[i]]): j += 1
        for k in range(i, j + 1): rk[a[k]] = (i + j) / 2 + 1
        i = j + 1
    r2 = [int(round(2 * r)) for r in rk]; Wp = sum(r2[i] for i in range(n) if d[i] > 0); T = sum(r2)
    cnt = defaultdict(int); cnt[0] = 1
    for r in r2:
        nc = defaultdict(int)
        for s, c in cnt.items(): nc[s] += c; nc[s + r] += c
        cnt = nc
    lo = min(Wp, T - Wp)
    return Wp / 2, n, min(1.0, 2 * sum(c for s, c in cnt.items() if s <= lo) / 2 ** n)

def pubstats(part, m, shift=PUBSHIFT):
    ks = [(m, 50, i) for i in range(20)]
    pk = [k for k in ks if ok(part, "F", k) and pb(*k, shift) is not None]
    r = [R[(part, "F")][k]["makespan"] / pb(*k, shift) for k in pk]
    d = [R[(part, "F")][k]["makespan"] - pb(*k, shift) for k in pk]
    W, nz, p = wilcoxon(d)
    return dict(pairs=len(pk), med=med(r), shorter=sum(1 for x in d if x < 0), equal=sum(1 for x in d if x == 0), p=p, nz=nz,
                npub=sum(1 for k in ks if pb(*k, shift) is not None), b0=sum(1 for k in ks if ok(part, "B0", k)), fsol=sum(1 for k in ks if ok(part, "F", k)))

def table(part, n):
    print(f"\n--- part {part}, n={n} ---")
    for m in MAPS:
        ks = [(m, n, i) for i in range(20)]
        att = sum(1 for k in ks if k in R.get((part, "B0"), {}))
        b0 = [k for k in ks if ok(part, "B0", k)]
        fk = [k for k in b0 if ok(part, "F", k)]
        F = R.get((part, "F"), {}); B = R.get((part, "B0"), {})
        stops = defaultdict(int)
        for k in fk: stops[F[k]["extra"].get("stop")] += 1
        cpu = [F[k]["cpu_s"] for k in fk]
        line = (f"{m:27s} att {att} B0 solved {len(b0):2d} F checked {len(fk):2d} | B0 mk {med([B[k]['makespan'] for k in b0])} "
                f"F mk {med([F[k]['makespan'] for k in fk])} LB {med([F[k]['LB'] for k in fk])} | F/LB {med([F[k]['makespan'] / F[k]['LB'] for k in fk]):.3f} "
                f"| F cpu median {med(cpu):.1f} max {max(cpu) if cpu else float('nan'):.1f} | stops {dict(stops)}")
        if n == 50:
            s = pubstats(part, m)
            line += (f"\n{'':27s} published available {s['npub']}/20, median published-1 {med([pb(*k) for k in ks if pb(*k) is not None])}; "
                     f"paired F/(published-1) median {s['med']:.3f} over {s['pairs']} pairs; F shorter in {s['shorter']}/{s['pairs']} (equal {s['equal']}); "
                     f"Wilcoxon signed-rank exact two-sided p = {s['p']:.3g} (n nonzero {s['nz']})")
        print(line)

print("\n=== Per-map tables (published best = logged longest_path - 1) ===")
for part in ["s0_c600", "s0_c60", "s1_c60", "s2_c60"]: table(part, 50)
table("s0_c600", 150)

print("\n=== C1 (50 robots, seed 0, cap 600): F / published best <= 0.50 on >= 3 of 4 maps ===")
c1 = 0
for m in MAPS:
    s = pubstats("s0_c600", m); met = s["pairs"] > 0 and s["med"] <= 0.50; c1 += met
    print(f"C1 {m}: paired median {s['med']:.3f} over {s['pairs']} pairs -> {'met' if met else 'not met'}")
C1 = c1 >= 3; print(f"C1: {c1}/4 -> {'HOLDS' if C1 else 'FAILS'}")

print("\n=== C2 (50 robots, cap 60): F / published best <= 0.70 on >= 3 of 4 maps, for each of seeds 0, 1, 2 ===")
C2 = True
for sd in (0, 1, 2):
    c = 0
    for m in MAPS:
        s = pubstats(f"s{sd}_c60", m); met = s["pairs"] > 0 and s["med"] <= 0.70; c += met
        print(f"C2 seed {sd} {m}: paired median {s['med']:.3f} over {s['pairs']} pairs -> {'met' if met else 'not met'}")
    print(f"C2 seed {sd}: {c}/4 -> {'holds' if c >= 3 else 'fails'}"); C2 &= c >= 3
print(f"C2: {'HOLDS' if C2 else 'FAILS'}")

print("\n=== C3 (150 robots, seed 0, cap 600): F / LB <= 3.0 on >= 3 of 4 maps, each counted map with >= 10 B0-solved ===")
c3 = 0
for m in MAPS:
    ks = [(m, 150, i) for i in range(20) if ok("s0_c600", "B0", (m, 150, i))]
    # over instances solved by B0; a missing or failing F plan counts as +inf (as in FAST)
    rf = [R[("s0_c600", "F")][k]["makespan"] / R[("s0_c600", "F")][k]["LB"] if ok("s0_c600", "F", k) else float("inf") for k in ks]
    v = med(rf); met = len(ks) >= 10 and v <= 3.0; c3 += met
    print(f"C3 {m}: B0 solved {len(ks)}, F median/LB {v:.3f} -> {'met' if met else 'not met' if len(ks) >= 10 else 'not counted (< 10 B0-solved)'}")
C3 = c3 >= 3; print(f"C3: {c3}/4 -> {'HOLDS' if C3 else 'FAILS'}")
fails = [n for n, v in (("C1", C1), ("C2", C2), ("C3", C3)) if not v]
print("\nVERDICT:", "CONFIRMED" if not fails else "NOT CONFIRMED (" + ", ".join(fails) + ")")

print("\n=== Report only: sensitivity with published best = logged longest_path (no -1) ===")
for part in ["s0_c600", "s0_c60", "s1_c60", "s2_c60"]:
    print(part, {m: round(pubstats(part, m, 0)["med"], 3) for m in MAPS})

print("\n=== Report only: published solvers' own logged 'time' column at 50 robots (public CSV logs; unit not stated in the log header, likely seconds; "
      "NOT DIRECTLY COMPARABLE: different machine, different runs) ===")
for m in MAPS:
    print(m)
    for s in pub["_solvers"]:
        ts = [pub[f"{m}|50|{i}"]["runs"][s]["time"] for i in range(20) if s in pub.get(f"{m}|50|{i}", {}).get("runs", {}) and pub[f"{m}|50|{i}"]["runs"][s]["success"] == 1]
        tf = [pub[f"{m}|50|{i}"]["runs"][s]["time"] for i in range(20) if s in pub.get(f"{m}|50|{i}", {}).get("runs", {}) and pub[f"{m}|50|{i}"]["runs"][s]["success"] != 1]
        print(f"  {s:26s} successes {len(ts):2d}: time median {med(ts):.2f} max {max(ts) if ts else float('nan'):.2f} | failures {len(tf):2d}: time median {med(tf):.2f}")
    bt = [pub[f"{m}|50|{i}"]["runs"][pub[f"{m}|50|{i}"]["published_solver"]]["time"] for i in range(20) if pub.get(f"{m}|50|{i}", {}).get("published_solver")]
    print(f"  time of the solver giving the published best: median {med(bt):.2f} over {len(bt)} instances")
