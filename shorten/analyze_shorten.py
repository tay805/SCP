"""Compute the SHORTEN decision rules (K1, K2, PASS) and summary tables from the raw JSONL rows.
Rules copied from experiments/explore/SHORTEN_PROTOCOL.md (fixed before the runs).
Usage: python3 analyze_shorten.py out/shorten_results.jsonl > out/shorten_analysis.txt"""
import sys, json, statistics as st
rows = [json.loads(l) for l in open(sys.argv[1])]
# Rows without program output (no "LB": the instance stream failed with a transient HTTP 307, so the solver never ran)
# are replaced by the rows of the re-run file, if given (argv[2]). Nothing else is replaced.
if len(sys.argv) > 2:
    rr = [json.loads(l) for l in open(sys.argv[2])]
    failed = {(r["map"], r["size"], r["instance"]) for r in rows if "LB" not in r}
    print("instances with no program output in the main run:", sorted(failed))
    rows = [r for r in rows if (r["map"], r["size"], r["instance"]) not in failed]
    add = [r for r in rr if (r["map"], r["size"], r["instance"]) in failed]
    print("replaced by re-run rows:", len(add), "rows for", len({(r["map"], r["size"], r["instance"]) for r in add}), "instances")
    rows += add
nolb = [(r["map"], r["size"], r["instance"]) for r in rows if "LB" not in r]
print("rows still without program output:", nolb)
rows = [r for r in rows if "LB" in r]
MAPS = ["offices_range1", "parallel_range4", "pyramid_range3_3d", "small_obstacles_range3_3d"]
R = {}
for r in rows:
    key = (r["map"], r["size"], r["instance"])
    if key in R.get(r["arm"], {}): print("DUPLICATE ROW", key, r["arm"])
    R.setdefault(r["arm"], {})[key] = r
def ok(arm, key):
    r = R.get(arm, {}).get(key)
    return r is not None and r["solved"] == 1 and r.get("checker") == "ok"
def med(x): return st.median(x) if x else float("nan")
expected = {(m, n, i) for m in MAPS for n in (50, 100) for i in range(20)}
missing = sorted(expected - set(R.get("B0", {})))
print("rows:", len(rows), "| B0 rows for", len(R.get("B0", {})), "of 160 instances | missing:", missing)
bad = [(a, k, r.get("checker")) for a in R for k, r in R[a].items() if r["solved"] == 1 and r.get("checker") != "ok"]
print("plans with solved=1 but checker != ok:", bad)
print("B2 plans with makespan < LB (would indicate a bug):", [k for k in R.get("B2", {}) if ok("B2", k) and R["B2"][k]["makespan"] < R["B2"][k]["LB"]])
print("checker results over all solved arm-plans:", {a: sum(1 for k in R[a] if ok(a, k)) for a in sorted(R)})

def stats(m, n, pubshift=0):
    keys = [(m, n, i) for i in range(20)]
    s = {}
    for arm in ("B0", "B1", "B2"):
        sol = [k for k in keys if ok(arm, k)]
        mk = [R[arm][k]["makespan"] for k in sol]
        pairs = [k for k in sol if R[arm][k]["published_best"] is not None]
        rp = [R[arm][k]["makespan"] / (R[arm][k]["published_best"] - pubshift) for k in pairs]
        rl = [R[arm][k]["makespan"] / R[arm][k]["LB"] for k in sol]
        cpu = [R[arm][k]["cpu_s"] for k in sol]
        s[arm] = dict(solved=len(sol), med_mk=med(mk), pairs=len(pairs), med_r_pub=med(rp), med_r_lb=med(rl), med_cpu=med(cpu), max_cpu=max(cpu) if cpu else float("nan"))
    pubs = [R["B0"][k]["published_best"] - pubshift for k in keys if k in R["B0"] and R["B0"][k].get("published_best") is not None]
    s["pub"] = dict(n=len(pubs), med=med(pubs))
    lbs = [R["B0"][k]["LB"] for k in keys if k in R["B0"]]
    s["LB"] = med(lbs)
    return s

def rules(pubshift=0, verbose=True):
    say = print if verbose else (lambda *a, **k: None)
    say(f"\n=== Decision rules (published makespan = logged longest_path - {pubshift}) ===")
    # K1
    k1maps = 0
    for m in MAPS:
        s = stats(m, 50, pubshift)["B1"]
        trig = s["pairs"] >= 5 and s["med_r_pub"] <= 2.0
        k1maps += trig
        say(f"K1 {m} @50: B1 paired median ratio to published = {s['med_r_pub']:.3f} over {s['pairs']} pairs -> {'<= 2.0 (triggers)' if trig else 'does not trigger'}")
    K1 = k1maps >= 3
    say(f"K1: {k1maps}/4 maps trigger (needs >= 3) -> K1 {'FIRES' if K1 else 'does not fire'}")
    # K2
    k2maps = 0
    for m in MAPS:
        keys = [(m, 100, i) for i in range(20) if ok("B0", (m, 100, i))]
        cuts = []
        for k in keys:
            if ok("B1", k) and ok("B2", k):
                b1, b2 = R["B1"][k]["makespan"], R["B2"][k]["makespan"]; cuts.append((b1 - b2) / b1)
        notB = len(keys) - len(cuts)
        c = med(cuts)
        low = len(keys) < 5 or not (c >= 0.30)
        k2maps += low
        say(f"K2 {m} @100: B0-solved {len(keys)} (B1/B2 missing or failed check on {notB}); median cut (B1-B2)/B1 = {c:.3f} "
            f"[min {min(cuts) if cuts else float('nan'):.3f}, max {max(cuts) if cuts else float('nan'):.3f}] -> {'below 0.30 / <5 solved (counts)' if low else '>= 0.30'}")
    K2 = k2maps >= 2
    say(f"K2: {k2maps}/4 maps below 0.30 (fires at >= 2) -> K2 {'FIRES' if K2 else 'does not fire'}")
    # PASS
    pm = 0
    for m in MAPS:
        keys = [(m, 50, i) for i in range(20) if ok("B1", (m, 50, i)) and ok("B2", (m, 50, i)) and R["B1"][(m, 50, i)]["published_best"] is not None]
        r1 = med([R["B1"][k]["makespan"] / (R["B1"][k]["published_best"] - pubshift) for k in keys])
        r2 = med([R["B2"][k]["makespan"] / (R["B2"][k]["published_best"] - pubshift) for k in keys])
        cond = len(keys) >= 5 and r2 <= 0.7 * r1
        pm += cond
        say(f"PASS-cond {m} @50: pairs {len(keys)}, B2 median ratio {r2:.3f} vs 0.7 x B1 median ratio {0.7*r1:.3f} (B1 {r1:.3f}) -> {'met' if cond else 'not met'}")
    PASScond = pm >= 3
    say(f"PASS condition: {pm}/4 maps (needs >= 3)")
    if K1 or K2:
        v = "KILL (" + " and ".join(x for x, f in (("K1", K1), ("K2", K2)) if f) + ")"
    elif PASScond:
        v = "PASS"
    else:
        v = "NOT SUPPORTED"
    say(f"VERDICT: {v}")
    return v

print("\n=== Per map and size: solved / median makespan / paired median ratio to published (pairs) / median ratio to LB (all solved) / median and max CPU s ===")
for m in MAPS:
    for n in (50, 100):
        s = stats(m, n)
        print(f"\n{m} n={n}: published available {s['pub']['n']}/20, median published {s['pub']['med']}, median LB {s['LB']}")
        for arm in ("B0", "B1", "B2"):
            a = s[arm]
            print(f"  {arm}: solved {a['solved']}/20  med mk {a['med_mk']}  r_pub {a['med_r_pub']:.3f} ({a['pairs']} pairs)  r_LB {a['med_r_lb']:.2f}  cpu med {a['med_cpu']:.2f} max {a['max_cpu']:.2f}")
v = rules(0)
v1 = rules(1)
print("\nSensitivity: verdict with published = longest_path - 1:", v1)
print("\n=== Extra reports ===")
for m in MAPS:
    s = stats(m, 50)["B2"]; s100 = stats(m, 100)["B2"]
    print(f"{m}: B2/published paired median @50 = {s['med_r_pub']:.3f} ({s['pairs']} pairs); B2/LB median @100 = {s100['med_r_lb']:.2f} ({s100['solved']} solved); "
          f"@100 B2/published paired median = {s100['med_r_pub']:.3f} ({s100['pairs']} pairs)")
# B2 search activity
for m in MAPS:
    for n in (50, 100):
        ex = [R["B2"][(m, n, i)]["extra"] for i in range(20) if ok("B2", (m, n, i))]
        if ex:
            print(f"B2 activity {m} n={n}: median windows {med([e['windows'] for e in ex])}, median splices {med([e['splices'] for e in ex])}, median PIBT step calls {med([e['pibt_calls'] for e in ex])}")
