"""Figure data for the paper, from stored result files only (no solver is run).
Usage: python3 shorten/figure_data.py out figures
Reads: revive_results.jsonl (sizes 50 and 150, part s0_c600), fast_test.jsonl (sizes 100, 200, 300),
       matched_results.jsonl + matched_validator.txt (CODM solvers at 50, tag main_c600),
       matched100_results.jsonl + matched100_validator.txt (CODM solvers at 100).
Row selection and pairing follow analyze_matched.py, analyze_matched100.py, analyze_revive.py and analyze_fast.py:
our rows need solved == 1 and checker == "ok"; a CODM plan counts only if the validator calls it valid with the same makespan;
'best CODM' is the shortest valid plan of CODM, CODM-BIDIR and CODM-OPT.
Writes figures/figure_data.json (all per-instance values) and figures/figure_summary.txt (medians, for checking against the tables)."""
import sys, os, re, json, statistics as st
from collections import defaultdict
O, OUT = sys.argv[1], sys.argv[2]
MAPS = ["offices_range1", "parallel_range4", "pyramid_range3_3d", "small_obstacles_range3_3d"]; SOLV = ["CODM", "CODM-BIDIR", "CODM-OPT"]
jl = lambda f: [json.loads(l) for l in open(os.path.join(O, f)) if l.strip()]
med = lambda x: st.median(x) if x else float("nan")
# ---- our rows: (size, map, instance) -> {"B0": row, "F": row}, 600 s cap, seed 0
OUR = defaultdict(dict)
for r in jl("revive_results.jsonl"):
    if r["part"] == "s0_c600" and r["size"] in (50, 150): OUR[(r["size"], r["map"], r["instance"])][r["arm"]] = r
for r in jl("fast_test.jsonl"):
    if r.get("cap") == 600 and r.get("seed") == 0 and r.get("binary") == "fast_frozen" and r["size"] in (100, 200, 300): OUR[(r["size"], r["map"], r["instance"])][r["arm"]] = r
okr = lambda r: r is not None and r.get("solved") == 1 and r.get("checker") == "ok"
# ---- CODM rows
VAL50 = {}; sec = None
for l in open(os.path.join(O, "matched_validator.txt")):
    h = re.match(r"=== (\S+)", l)
    if h: sec = h.group(1); continue
    m = re.match(r"(\S+\.txt\.gz) makespan (\d+) -> (\S+)", l)
    if m: VAL50[(sec, m.group(1))] = (m.group(3), int(m.group(2)))
VAL100 = {}
for l in open(os.path.join(O, "matched100_validator.txt")):
    m = re.match(r"(\S+\.txt\.gz) makespan (\d+) -> (\S+)", l)
    if m: VAL100[m.group(1)] = (m.group(3), int(m.group(2)))
BEST = {}  # (size, map, instance) -> shortest valid CODM makespan
cand = defaultdict(list)
for r in jl("matched_results.jsonl"):
    if r["tag"] != "main_c600" or r["status"] != "solved": continue
    v = VAL50.get(("main_c600", f"{r['map']}_agents50_{r['instance']}_{r['solver']}.txt.gz"))
    if v and v[0] == "valid" and v[1] == r["makespan"]: cand[(50, r["map"], r["instance"])].append(r["makespan"])
for r in jl("matched100_results.jsonl"):
    if r["status"] != "solved": continue
    v = VAL100.get(f"{r['map']}_agents100_{r['instance']}_{r['solver']}.txt.gz")
    if v and v[0] == "valid" and v[1] == r["makespan"]: cand[(100, r["map"], r["instance"])].append(r["makespan"])
for k, v in cand.items(): BEST[k] = min(v)
# ---- stage trace from the 'hist' field: start > r > w > j > c (per pass) ... > p2:final
def trace(row, start):
    toks = row["extra"]["hist"].split(">"); assert int(toks[0]) == start
    R = start; rt = jp = 0; p2 = None; cur = []
    def close():
        nonlocal R, rt, jp
        if not cur: return
        end = cur[-1][1]
        if end < R:  # the pass is accepted only if it shortens the plan
            w = [v for t, v in cur if t in "rw"]; mid = w[-1] if w else R
            rt += R - mid; jp += mid - end; R = end
        cur.clear()
    for t in toks[1:]:
        if t.startswith("p2:"): close(); p2 = int(t[3:]); continue
        if t[0] == "r": close()
        cur.append((t[0], int(t[1:])))
    close()
    final = row["makespan"]; assert final == (p2 if p2 is not None else R), (row["extra"]["hist"], final)
    return dict(retime=rt, jumps=jp, windows=R - final, stage1=R)
D = []; summ = []
for (n, m, i), d in sorted(OUR.items()):
    b0, f = d.get("B0"), d.get("F")
    e = dict(size=n, map=m, instance=i, start=b0["makespan"] if okr(b0) else None, ours=None, LB=None, best_codm=BEST.get((n, m, i)))
    if okr(f):
        e.update(ours=f["makespan"], LB=f["LB"], stop=f["extra"]["stop"], cpu=f["cpu_s"]); e.update(trace(f, e["start"]))
    D.append(e)
json.dump(D, open(os.path.join(OUT, "figure_data.json"), "w"), indent=0)
with open(os.path.join(OUT, "figure_summary.txt"), "w") as fo:
    for n in (50, 100, 150, 200, 300):
        for m in MAPS:
            E = [e for e in D if e["size"] == n and e["map"] == m and e["ours"] is not None]
            if not E: fo.write(f"{n} {m}: no plan\n"); continue
            P = [e for e in E if e["best_codm"]]
            tot = [e["start"] - e["ours"] for e in E]
            sh = lambda k: med([e[k] / (e["start"] - e["ours"]) for e in E if e["start"] > e["ours"]])
            fo.write(f"{n} {m}: plans {len(E)} | median ours/LB {med([e['ours'] / e['LB'] for e in E]):.3f} | min {min(e['ours'] / e['LB'] for e in E):.3f} max {max(e['ours'] / e['LB'] for e in E):.3f}"
                     f" | median start {med([e['start'] for e in E])} ours {med([e['ours'] for e in E])} start/ours {med([e['start'] / e['ours'] for e in E]):.2f}"
                     f" | pairs {len(P)} median ours {med([e['ours'] for e in P])} codm {med([e['best_codm'] for e in P])} ratio {med([e['ours'] / e['best_codm'] for e in P]):.3f}"
                     f" | median share of removed steps: retime {sh('retime'):.3f} jumps {sh('jumps'):.3f} windows {sh('windows'):.3f}"
                     f" | sum share: retime {sum(e['retime'] for e in E) / sum(tot):.3f} jumps {sum(e['jumps'] for e in E) / sum(tot):.3f} windows {sum(e['windows'] for e in E) / sum(tot):.3f}"
                     f" | stops {dict(sorted(defaultdict(int, {s: sum(1 for e in E if e['stop'] == s) for s in set(e['stop'] for e in E)}).items()))}\n")
print(open(os.path.join(OUT, "figure_summary.txt")).read())
