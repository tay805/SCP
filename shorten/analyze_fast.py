"""Compute FAST rules F1, F2, F3, the verdict and the report-only tables from raw files
(experiments/explore/FAST_PROTOCOL.md, fixed before any code or run).
Usage: python3 analyze_fast.py <out_dir> > out/fast_analysis.txt
Reads out_dir/fast_test.jsonl (+ fast_test_rerun.jsonl for instance-runs with no program output),
robust_D1.jsonl (B2 reference at 100), robust_L.jsonl + robust_L_rerun.jsonl (part L B2 at 200/300)."""
import sys, os, json, statistics as st
from collections import defaultdict
O = sys.argv[1]
MAPS = ["offices_range1", "parallel_range4", "pyramid_range3_3d", "small_obstacles_range3_3d"]
PROTO_REF = {"offices_range1": 6.93, "parallel_range4": 1.38, "pyramid_range3_3d": 1.26, "small_obstacles_range3_3d": 1.08}
def load(f):
    p = os.path.join(O, f); return [json.loads(l) for l in open(p)] if os.path.exists(p) else []
def merged(main, rerun, label):
    rows = load(main); rr = load(rerun)
    failed = {(r["map"], r["size"], r["instance"]) for r in rows if "LB" not in r}
    add = [r for r in rr if (r["map"], r["size"], r["instance"]) in failed]
    print(f"[{label}] instance-runs with no program output in {main}: {sorted(failed)}; replaced by {len(add)} rows from {rerun}")
    return [r for r in rows if (r["map"], r["size"], r["instance"]) not in failed] + add
def index(rows):
    R = defaultdict(dict)
    for r in rows:
        if "LB" not in r: continue
        k = (r["map"], r["size"], r["instance"])
        if k in R[r["arm"]]: print("DUPLICATE", r["arm"], k)
        R[r["arm"]][k] = r
    return R
def med(x): return st.median(x) if x else float("nan")
def ok(R, a, k): r = R.get(a, {}).get(k); return r is not None and r["solved"] == 1 and r.get("checker") == "ok"

T = index(merged("fast_test.jsonl", "fast_test_rerun.jsonl", "test"))
print("binaries used in test rows:", sorted({r.get("binary") for a in T for r in T[a].values()}), "| F params:", sorted({r.get("fparams") for a in T for r in T[a].values()}))
bad = [(a, k, r.get("checker")) for a in T for k, r in T[a].items() if r["solved"] == 1 and r.get("checker") != "ok"]
print("solved plans failing the in-program checker:", bad)
fb = [k for k in T.get("B0", {}) if ok(T, "B0", k) and not ok(T, "F", k)]
print("B0-solved instances without a checked F plan:", fb)

def fstats(n, m):
    ks = [(m, n, i) for i in range(20) if ok(T, "B0", (m, n, i))]
    att = sum(1 for i in range(20) if (m, n, i) in T.get("B0", {}))
    # F ratio over instances solved by B0; an F plan that is missing or fails the checker counts as +inf
    rf = [T["F"][k]["makespan"] / T["F"][k]["LB"] if ok(T, "F", k) else float("inf") for k in ks]
    cut = [(T["B0"][k]["makespan"] - T["F"][k]["makespan"]) / T["B0"][k]["makespan"] for k in ks if ok(T, "F", k)]
    cpu = [T["F"][k]["cpu_s"] for k in ks if ok(T, "F", k)]
    stops = defaultdict(int)
    for k in ks:
        if ok(T, "F", k): stops[T["F"][k]["extra"].get("stop")] += 1
    pk = [k for k in ks if ok(T, "F", k) and T["F"][k].get("published_best")]
    rp = [T["F"][k]["makespan"] / T["F"][k]["published_best"] for k in pk]
    return dict(att=att, solved=len(ks), r_lb=med(rf), cut=med(cut), cpu=med(cpu), cpu_max=max(cpu) if cpu else float("nan"), stops=dict(stops),
                pairs=len(pk), r_pub=med(rp), mk=med([T["F"][k]["makespan"] for k in ks if ok(T, "F", k)]), b0mk=med([T["B0"][k]["makespan"] for k in ks]), lb=med([T["B0"][k]["LB"] for k in ks]))

print("\n=== Tables (test set, seed 0): per map: attempted, B0 solved, median B0 makespan, median F makespan, median LB, median F/LB, median cut (B0-F)/B0, F CPU s median/max, F stop reasons, paired F/published ===")
for n in (100, 200, 300):
    for m in MAPS:
        x = fstats(n, m)
        print(f"{m:27s} n={n}: att {x['att']:2d} B0 solved {x['solved']:2d} | B0 mk {x['b0mk']} F mk {x['mk']} LB {x['lb']} | F/LB {x['r_lb']:.2f} | cut {x['cut']:.3f} | cpu {x['cpu']:.0f}/{x['cpu_max']:.0f} | stops {x['stops']} | F/pub {x['r_pub']:.3f} ({x['pairs']} pairs)")

print("\n=== F1 (200 robots): on >= 3 of 4 maps, F median makespan/LB <= 3.0 over instances solved by B0 (>= 10 solved) ===")
f1 = 0
for m in MAPS:
    x = fstats(200, m); c = x["solved"] >= 10 and x["r_lb"] <= 3.0; f1 += c
    print(f"F1 {m}: B0 solved {x['solved']}, F median/LB {x['r_lb']:.2f} -> {'met' if c else 'not met'}")
F1 = f1 >= 3; print(f"F1: {f1}/4 -> {'HOLDS' if F1 else 'FAILS'}")

print("\n=== F2 (300 robots): on >= 2 of the maps where B0 solves >= 5, F median/LB <= 3.0 ===")
f2 = 0; elig = 0
for m in MAPS:
    x = fstats(300, m)
    if x["solved"] < 5: print(f"F2 {m}: B0 solved {x['solved']} (< 5, not eligible)"); continue
    elig += 1; c = x["r_lb"] <= 3.0; f2 += c
    print(f"F2 {m}: B0 solved {x['solved']}, F median/LB {x['r_lb']:.2f} -> {'met' if c else 'not met'}")
F2 = f2 >= 2; print(f"F2: {f2} of {elig} eligible maps -> {'HOLDS' if F2 else 'FAILS'}")

print("\n=== F3 (no harm at 100): every map, F median/LB <= 1.2 x B2 value from ROBUST part D ===")
D = index(load("robust_D1.jsonl")); f3 = 0
for m in MAPS:
    ks = [(m, 100, i) for i in range(20) if (m, 100, i) in D.get("B2", {}) and D["B2"][(m, 100, i)]["solved"] == 1 and D["B2"][(m, 100, i)].get("checker") == "ok"]
    ref_raw = med([D["B2"][k]["makespan"] / D["B2"][k]["LB"] for k in ks]); ref = PROTO_REF[m]
    x = fstats(100, m); c = x["r_lb"] <= 1.2 * ref; f3 += c
    print(f"F3 {m}: F median/LB {x['r_lb']:.3f} vs 1.2 x {ref} = {1.2*ref:.3f} (protocol value; recomputed from robust_D1: {ref_raw:.3f}) -> {'met' if c else 'not met'}")
F3 = f3 == 4; print(f"F3: {f3}/4 -> {'HOLDS' if F3 else 'FAILS'}")
V = "PASS" if (F1 and F2 and F3) else "FAIL (" + ", ".join(nm for nm, f in (("F1", F1), ("F2", F2), ("F3", F3)) if not f) + ")"
print(f"\nVERDICT: {V}")

print("\n=== Report only: comparison with ROBUST part L B2 (same instances, seed 0, 600 s cap) ===")
L = index(merged("robust_L.jsonl", "robust_L_rerun.jsonl", "robust L"))
for n in (200, 300):
    for m in MAPS:
        ks = [(m, n, i) for i in range(20) if ok(T, "B0", (m, n, i)) and ok(T, "F", (m, n, i)) and ok(L, "B2", (m, n, i))]
        same_b0 = sum(1 for k in ks if L["B0"][k]["makespan"] == T["B0"][k]["makespan"])
        print(f"{m:27s} n={n}: common {len(ks)} (same B0 makespan in {same_b0}); median B2/LB {med([L['B2'][k]['makespan']/L['B2'][k]['LB'] for k in ks]):.2f} vs F/LB {med([T['F'][k]['makespan']/T['F'][k]['LB'] for k in ks]):.2f}; "
              f"F shorter in {sum(1 for k in ks if T['F'][k]['makespan'] < L['B2'][k]['makespan'])}, equal {sum(1 for k in ks if T['F'][k]['makespan'] == L['B2'][k]['makespan'])}")
