"""MATCHED100 analysis (experiments/explore/MATCHED100_PROTOCOL.md, rules fixed before the run), from raw files only.
Usage: python3 analyze_matched100.py <out_dir> > out/matched100_analysis.txt
Reads (read only): out/matched100_results.jsonl (tag main100_c600), out/matched100_validator.txt,
out/fast_test.jsonl (F rows: size 100, cap 600, seed 0, binary fast_frozen), out/shorten_published.json (public logs).
Makespans: F 'makespan' as in FAST/REVIVE; theirs = execution length - 1; public = logged longest_path - 1."""
import sys, os, re, json, statistics as st
from collections import defaultdict
O = sys.argv[1]
MAPS = ["offices_range1", "parallel_range4", "pyramid_range3_3d", "small_obstacles_range3_3d"]; SOLV = ["CODM", "CODM-BIDIR", "CODM-OPT"]; N = 100
def med(x): x = list(x); return st.median(x) if x else float("nan")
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

VAL = {}
for l in open(os.path.join(O, "matched100_validator.txt")):
    m = re.match(r"(\S+\.txt\.gz) makespan (\d+) -> (\S+)", l)
    if m: VAL[m.group(1)] = (m.group(3), int(m.group(2)))
rows = [json.loads(l) for l in open(os.path.join(O, "matched100_results.jsonl"))]
RUN = {}; dup = 0
for r in rows:
    assert r["tag"] == "main100_c600" and r["size"] == N and r["cap"] == 600 and r["build"] == "build_O2_patched"
    k = (r["map"], r["instance"], r["solver"]); dup += k in RUN
    v = VAL.get(f"{r['map']}_agents{N}_{r['instance']}_{r['solver']}.txt.gz") if r["status"] == "solved" else None
    r["valid"] = None if v is None else v[0]
    r["ok"] = r["status"] == "solved" and v is not None and v[0] == "valid" and v[1] == r["makespan"]
    RUN[k] = r
sc = defaultdict(int)
for r in rows: sc[r["status"]] += 1
print("Label: their solvers, commit ba95b94, built (-O2, output-only main.cpp patch) and run on our machine (arm64 macOS, at most 4 at a time).")
print("Standing limit: their solvers here do not reproduce their public logs (MATCHED Step 0: 0/87 equal lengths; glibc-rand build 0/94).")
print(f"runs {len(rows)} (expected 240), duplicates {dup}, status {dict(sc)}")
print("missing runs:", [(m, i, s) for m in MAPS for i in range(20) for s in SOLV if (m, i, s) not in RUN])
print("solved but not validated:", [(r["map"], r["instance"], r["solver"]) for r in rows if r["status"] == "solved" and r["valid"] is None])
print("invalid plans (count as no plan):", [(r["map"], r["instance"], r["solver"], r["valid"]) for r in rows if r["status"] == "solved" and r["valid"] not in (None, "valid")])
print("crashes (count as no plan):", sorted((r["map"], r["instance"], r["solver"], r["returncode"], r["cpu_s"]) for r in rows if r["status"] == "crash"))
print("memory/wall kills (count as no plan):", sorted((r["map"], r["instance"], r["solver"], r["status"]) for r in rows if r["status"] in ("mem", "wall")))

F = {}; fsrc = set()
for l in open(os.path.join(O, "fast_test.jsonl")):
    r = json.loads(l)
    if r.get("arm") == "F" and r.get("size") == N and r.get("cap") == 600 and r.get("seed") == 0 and r.get("binary") == "fast_frozen" and r["solved"] == 1 and r.get("checker") == "ok":
        k = (r["map"], r["instance"]); assert k not in F, k; F[k] = r; fsrc.add(r.get("part"))
print("F rows used:", len(F), "from fast_test.jsonl parts", sorted(fsrc))
def theirs(m, i):
    c = [(RUN[(m, i, s)]["makespan"], s) for s in SOLV if (m, i, s) in RUN and RUN[(m, i, s)]["ok"]]
    return min(c) if c else None

print("\n=== Per map (pairs = both sides have a plan; a map counts with >= 5 pairs) ===")
S = {}
for m in MAPS:
    fk = {i: F[(m, i)]["makespan"] for i in range(20) if (m, i) in F}
    th = {i: theirs(m, i) for i in range(20)}; tk = {i: v[0] for i, v in th.items() if v}
    both = sorted(set(fk) & set(tk)); r = [fk[i] / tk[i] for i in both]; d = [fk[i] - tk[i] for i in both]
    W, nz, p = wilcoxon(d)
    S[m] = dict(pairs=len(both), med=med(r))
    print(f"{m:27s} F plans {len(fk):2d} | theirs plans {len(tk):2d} | pairs {len(both):2d} | F only {sorted(set(fk) - set(tk))} | theirs only {sorted(set(tk) - set(fk))}")
    print(f"{'':27s} median makespan F {med(fk[i] for i in both)} vs theirs {med(tk[i] for i in both)} | paired median F/theirs {med(r):.3f} | F shorter {sum(x < 0 for x in d)}/{len(d)} (equal {sum(x == 0 for x in d)}) | Wilcoxon exact two-sided p {p:.3g} (n nonzero {nz})")
    print(f"{'':27s} CPU median: F {med(F[(m, i)]['cpu_s'] for i in fk):.1f} s | their best solver {med(RUN[(m, i, th[i][1])]['cpu_s'] for i in tk):.1f} s")
    for s in SOLV:
        rs = [RUN[(m, i, s)] for i in range(20) if (m, i, s) in RUN]
        print(f"{'':27s} {s:11s} valid plans {sum(x['ok'] for x in rs):2d} | crash {sum(x['status'] == 'crash' for x in rs)} | cap {sum(x['status'] == 'cpu_cap' for x in rs):2d} | other {sum(x['status'] in ('mem', 'wall') for x in rs)} | CPU median of solved {med(x['cpu_s'] for x in rs if x['ok']):.1f} s")

print("\n=== Rules (MATCHED100_PROTOCOL.md) ===")
counting = [m for m in MAPS if S[m]["pairs"] >= 5]
met = [m for m in counting if S[m]["med"] <= 0.50]
for m in MAPS:
    print(f"{m}: pairs {S[m]['pairs']} -> {'counts' if m in counting else 'does not count (< 5 pairs)'}" + (f"; paired median {S[m]['med']:.3f} -> {'<= 0.50' if m in met else '> 0.50'}" if m in counting else ""))
if len(counting) < 2: v = "INCONCLUSIVE-100 (fewer than 2 maps count; coverage only, no length claim at 100 on this machine)"
else:
    need = 3 if len(counting) >= 3 else len(counting)
    v = "CONFIRMED-100" if len(met) >= need else "FAILED-100"
    v += f" ({len(counting)} maps count; <= 0.50 on {len(met)}; needed {need})"
print("VERDICT:", v)

print("\n=== Report only: F against min(theirs here, public log) ===")
pub = json.load(open(os.path.join(O, "shorten_published.json")))
for m in MAPS:
    rr, d, src = [], [], defaultdict(int)
    for i in range(20):
        if (m, i) not in F: continue
        c = []; h = theirs(m, i)
        if h: c.append((h[0], "here"))
        e = pub.get(f"{m}|{N}|{i}", {})
        if e.get("published_best") is not None: c.append((e["published_best"] - 1, "public log"))
        if not c: continue
        b = min(c); src[b[1]] += 1; rr.append(F[(m, i)]["makespan"] / b[0]); d.append(F[(m, i)]["makespan"] - b[0])
    W, nz, p = wilcoxon(d)
    npub = sum(1 for i in range(20) if pub.get(f"{m}|{N}|{i}", {}).get("published_best") is not None)
    print(f"{m:27s} public logs with a plan {npub}/20 | pairs {len(rr):2d} | paired median F/min {med(rr):.3f} | F shorter {sum(x < 0 for x in d)}/{len(d)} | Wilcoxon p {p:.3g} | best source {dict(src)}")
