"""Compute ROBUST rules R1, R2, R3, the verdict and the report-only items from the raw files
(experiments/explore/ROBUST_PROTOCOL.md, fixed before the runs).
Usage: python3 analyze_robust.py <out_dir> > out/robust_analysis.txt
Reads out_dir/robust_S.jsonl, robust_D1.jsonl, robust_D2.jsonl, robust_L.jsonl (+ robust_L_rerun.jsonl), robust_budget.json."""
import sys, json, os, statistics as st
from collections import defaultdict
O = sys.argv[1]
MAPS = ["offices_range1", "parallel_range4", "pyramid_range3_3d", "small_obstacles_range3_3d"]
def load(f):
    p = os.path.join(O, f)
    return [json.loads(l) for l in open(p)] if os.path.exists(p) else []
def index(rows, label):
    R = defaultdict(dict); nolb = []
    for r in rows:
        if "LB" not in r: nolb.append((r["map"], r["size"], r["instance"], r.get("seed"))); continue
        k = (r["map"], r["size"], r["instance"], r["seed"])
        if k in R[r["arm"]]: print(f"[{label}] DUPLICATE row", k, r["arm"])
        R[r["arm"]][k] = r
    print(f"[{label}] rows {len(rows)}; instance-runs with no program output: {nolb}")
    return R
def ok(R, arm, k):
    r = R.get(arm, {}).get(k); return r is not None and r["solved"] == 1 and r.get("checker") == "ok"
def med(x): return st.median(x) if x else float("nan")
def ratio_pub(R, m, n, seed, arm="B2"):
    ks = [(m, n, i, seed) for i in range(20) if ok(R, arm, (m, n, i, seed)) and R[arm][(m, n, i, seed)]["published_best"] is not None]
    return [R[arm][k]["makespan"] / R[arm][k]["published_best"] for k in ks], ks
def summary(R, m, n, seed):
    keys = [(m, n, i, seed) for i in range(20)]
    att = sum(1 for k in keys if k in R.get("B0", {}))
    out = {"attempted": att}
    for arm in ("B0", "B1", "B2"):
        sol = [k for k in keys if ok(R, arm, k)]
        rp, pk = ratio_pub(R, m, n, seed, arm)
        out[arm] = dict(solved=len(sol), med_mk=med([R[arm][k]["makespan"] for k in sol]), pairs=len(pk), r_pub=med(rp),
                        r_lb=med([R[arm][k]["makespan"] / R[arm][k]["LB"] for k in sol]), cpu=med([R[arm][k]["cpu_s"] for k in sol]))
    cuts = [(R["B1"][k]["makespan"] - R["B2"][k]["makespan"]) / R["B1"][k]["makespan"] for k in keys if ok(R, "B0", k) and ok(R, "B1", k) and ok(R, "B2", k)]
    out["cut"] = med(cuts); out["cut_n"] = len(cuts)
    out["checker_bad"] = [(a, k, R[a][k].get("checker")) for a in R for k in keys if k in R[a] and R[a][k]["solved"] == 1 and R[a][k].get("checker") != "ok"]
    return out
def table(R, label, sizes, seeds):
    print(f"\n--- {label}: per map/size: attempted; per arm solved, median makespan, paired median ratio to published (pairs), median ratio to LB, median CPU s; median cut (B1-B2)/B1 ---")
    for n in sizes:
        for s in seeds:
            for m in MAPS:
                x = summary(R, m, n, s)
                if x["attempted"] == 0: continue
                line = f"{m:27s} n={n:3d} seed={s} att={x['attempted']:2d} |"
                for arm in ("B0", "B1", "B2"):
                    a = x[arm]; line += f" {arm}: {a['solved']:2d} mk {a['med_mk']:7.1f} pub {a['r_pub']:6.3f}({a['pairs']:2d}) LB {a['r_lb']:6.2f} cpu {a['cpu']:6.1f} |"
                line += f" cut {x['cut']:.3f} (n={x['cut_n']})"
                if x["checker_bad"]: line += f" CHECKER-BAD {x['checker_bad']}"
                print(line)

# Wilcoxon signed-rank, exact two-sided (zeros dropped, ties get average ranks; exact via DP over doubled ranks)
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
    tot = 2 ** n; lo = min(Wp, T - Wp)
    p = min(1.0, 2 * sum(c for s, c in cnt.items() if s <= lo) / tot)
    return Wp / 2, n, p

S = index(load("robust_S.jsonl"), "S"); D1 = index(load("robust_D1.jsonl"), "D1"); D2 = index(load("robust_D2.jsonl"), "D2")
def merged(main, rerun, label):
    # instance-runs with no program output in the main file (stream/infrastructure failure, solver never reported)
    # are replaced by the rows of the re-run file; nothing else is replaced
    rows = load(main); rr = load(rerun)
    failed = {(r["map"], r["size"], r["instance"], r["seed"]) for r in rows if "LB" not in r}
    add = [r for r in rr if (r["map"], r["size"], r["instance"], r["seed"]) in failed]
    print(f"[{label}] no-output instance-runs in {main}: {sorted(failed)}; replaced by {len(add)} rows from {rerun}")
    return [r for r in rows if (r["map"], r["size"], r["instance"], r["seed"]) not in failed] + add
L = index(merged("robust_L.jsonl", "robust_L_rerun.jsonl", "L"), "L")
bud = json.load(open(os.path.join(O, "robust_budget.json")))
print("D budget (PIBT step calls, at 50 and 100 robots):", bud["budget"], "| from", bud)

table(S, "Part S", (50, 100), (0, 1, 2))
table(D1, "Part D run 1", (50, 100), (0,))
table(D2, "Part D run 2", (50, 100), (0,))
table(L, "Part L", (150, 200, 300), (0,))

def cond_pub(R, m, seed):
    rp, pk = ratio_pub(R, m, 50, seed)
    return len(pk) >= 5 and med(rp) <= 0.5, med(rp), len(pk)

print("\n=== R1 seeds: at 50 robots, B2 paired median ratio to published <= 0.5 for each of seeds 0,1,2, on >= 3 of 4 maps ===")
r1maps = 0
for m in MAPS:
    res = [cond_pub(S, m, s) for s in (0, 1, 2)]
    good = all(c for c, _, _ in res); r1maps += good
    print(f"R1 {m}: " + ", ".join(f"seed{s}: {v:.3f} ({p} pairs)" for s, (c, v, p) in zip((0, 1, 2), res)) + f" -> {'met' if good else 'not met'}")
R1 = r1maps >= 3
print(f"R1: {r1maps}/4 maps -> {'HOLDS' if R1 else 'FAILS'}")

print("\n=== R2 budget: under D (run 1) at 50 robots <= 0.5 on >= 3 of 4 maps, AND identical makespans in D runs 1 and 2 on every instance ===")
r2maps = 0
for m in MAPS:
    c, v, p = cond_pub(D1, m, 0); r2maps += c
    c2, v2, p2 = cond_pub(D2, m, 0)
    print(f"R2 {m}: D1 {v:.3f} ({p} pairs) -> {'met' if c else 'not met'}; (D2 {v2:.3f}, {p2} pairs)")
diff = []; compared = 0
for arm in ("B0", "B1", "B2"):
    keys = set(D1.get(arm, {})) | set(D2.get(arm, {}))
    for k in sorted(keys):
        a, b = D1.get(arm, {}).get(k), D2.get(arm, {}).get(k); compared += 1
        if a is None or b is None or a["solved"] != b["solved"] or a.get("makespan") != b.get("makespan"):
            diff.append((arm, k, a and a.get("makespan"), b and b.get("makespan")))
inst1 = {k[:3] for k in D1.get("B0", {})}; inst2 = {k[:3] for k in D2.get("B0", {})}
print(f"D1 vs D2: instances {len(inst1)} / {len(inst2)}; arm-instance pairs compared {compared}; differing: {diff}")
stops = defaultdict(int)
for D in (D1, D2):
    for k, r in D.get("B2", {}).items(): stops[r["extra"].get("stop")] += 1
print("D B2 stop reasons (both runs):", dict(stops))
ident = not diff and inst1 == inst2 and len(inst1) == 160
R2 = r2maps >= 3 and ident
print(f"R2: {r2maps}/4 maps; identical: {ident} -> {'HOLDS' if R2 else 'FAILS'}")

print("\n=== R3 scale: at 200 robots, on >= 3 of 4 maps: B2 solves >= 10 AND median B2/LB <= 3.0 AND median cut (B1-B2)/B1 >= 0.30 ===")
r3maps = 0
for m in MAPS:
    x = summary(L, m, 200, 0)
    sol = x["B2"]["solved"]; rl = x["B2"]["r_lb"]; cut = x["cut"]
    good = sol >= 10 and sol >= 5 and rl <= 3.0 and cut >= 0.30
    r3maps += good
    print(f"R3 {m}: attempted {x['attempted']}, B0 solved {x['B0']['solved']}, B2 solved {sol}, median B2/LB {rl:.2f}, median cut {cut:.3f} (n={x['cut_n']}) -> {'met' if good else 'not met'}")
caps = defaultdict(int)
for k, r in L.get("B2", {}).items(): caps[(k[1], r["extra"].get("stop"))] += 1
capB1 = [k for k, r in L.get("B1", {}).items() if r["extra"].get("capped")]
print("L B2 stop reasons by size:", dict(sorted(caps.items())), "| B1 stopped by the 600 s cap:", capB1)
R3 = r3maps >= 3
print(f"R3: {r3maps}/4 maps -> {'HOLDS' if R3 else 'FAILS'}")

V = "ROBUST" if (R1 and R2 and R3) else "NOT ROBUST (failed: " + ", ".join(n for n, f in (("R1", R1), ("R2", R2), ("R3", R3)) if not f) + ")"
print(f"\nVERDICT: {V}")

print("\n=== Report only ===")
print("300 robots (part L): see Part L table rows n=300 above. Summary:")
for m in MAPS:
    x = summary(L, m, 300, 0)
    print(f"  {m}: attempted {x['attempted']}, B0 solved {x['B0']['solved']}, B2 solved {x['B2']['solved']}, median B2 mk {x['B2']['med_mk']}, B2/LB {x['B2']['r_lb']:.2f}, B2/pub {x['B2']['r_pub']:.3f} ({x['B2']['pairs']} pairs), cut {x['cut']:.3f}")
print("100 robots per seed (part S):")
for m in MAPS:
    print(f"  {m}: " + "; ".join(f"seed{s}: solved {summary(S, m, 100, s)['B2']['solved']}, B2/LB {summary(S, m, 100, s)['B2']['r_lb']:.2f}, B2/pub {summary(S, m, 100, s)['B2']['r_pub']:.3f} ({summary(S, m, 100, s)['B2']['pairs']}), cut {summary(S, m, 100, s)['cut']:.3f}" for s in (0, 1, 2)))
print("Wilcoxon signed-rank (exact, two-sided), B2 vs published makespan, 50 robots, part S seed 0:")
for m in MAPS:
    rp, pk = ratio_pub(S, m, 50, 0)
    d = [S["B2"][k]["makespan"] - S["B2"][k]["published_best"] for k in pk]
    W, nn, p = wilcoxon(d)
    print(f"  {m}: pairs {len(pk)}, B2 shorter in {sum(1 for x in d if x < 0)}, longer in {sum(1 for x in d if x > 0)}, W+ {W}, n(nonzero) {nn}, p = {p:.3g}")
print("Spread of B2 makespan over seeds 0,1,2 (median over instances solved in all 3 seeds of max/min):")
for n in (50, 100):
    for m in MAPS:
        sp = []
        for i in range(20):
            ks = [(m, n, i, s) for s in (0, 1, 2)]
            if all(ok(S, "B2", k) for k in ks):
                v = [S["B2"][k]["makespan"] for k in ks]; sp.append(max(v) / min(v))
        print(f"  {m} n={n}: instances {len(sp)}, median max/min {med(sp):.3f}, max {max(sp) if sp else float('nan'):.3f}")
print("B0 solved per seed at 50/100 (part S):", {(m, n, s): summary(S, m, n, s)["B0"]["solved"] for m in MAPS for n in (50, 100) for s in (0, 1, 2)})
print("\nPart L diagnostics (seed 0): per map and size, B2 stop reasons, median B2 PIBT step calls vs budget, median B1 and B2 CPU s")
for n in (150, 200, 300):
    for m in MAPS:
        ks = [(m, n, i, 0) for i in range(20) if ok(L, "B2", (m, n, i, 0))]
        if not ks: print(f"  {m} n={n}: no B2 plans"); continue
        stops = defaultdict(int)
        for k in ks: stops[L["B2"][k]["extra"]["stop"]] += 1
        print(f"  {m} n={n}: stops {dict(stops)}, calls {med([L['B2'][k]['extra']['pibt_calls'] for k in ks])} of budget {L['B2'][ks[0]]['budget']}, "
              f"B1 cpu {med([L['B1'][k]['cpu_s'] for k in ks]):.0f}, B2 cpu {med([L['B2'][k]['cpu_s'] for k in ks]):.0f}, B1 capped {sum(1 for k in ks if L['B1'][k]['extra'].get('capped'))}")
