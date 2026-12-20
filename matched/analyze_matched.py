"""MATCHED analysis (MATCHED_PROTOCOL.md with Amendments 1-2): rules M1, M2, verdict, and report-only tables, from raw files.
Usage: python3 analyze_matched.py <out_dir> > out/matched_analysis.txt
Reads: out/matched_results.jsonl (their solvers, tags main_c60 / main_c600 [+ shim_c60 / shim_c600 if run]),
       out/matched_validator.txt (validator on every returned plan; section headers '=== <plan dir name>'),
       out/matched_step0.jsonl + out/matched_step0_validator.txt and, if present, out/matched_step0_shim.jsonl +
       out/matched_step0_shim_validator.txt (only for the report-only 'best of everything' table),
       out/revive_results.jsonl (F, part s0_c60 / s0_c600, size 50), out/shorten_published.json (public logs).
Makespans: F 'makespan' as in REVIVE; theirs = execution length - 1 (same convention as REVIVE's published - 1).
'Theirs' per instance and cap = shortest VALID plan among CODM, CODM-BIDIR, CODM-OPT run here; a crash, a cap hit or an
invalid plan is a failure."""
import sys, os, re, json, statistics as st
from collections import defaultdict
O = sys.argv[1]
MAPS = ["offices_range1", "parallel_range4", "pyramid_range3_3d", "small_obstacles_range3_3d"]; SOLV = ["CODM", "CODM-BIDIR", "CODM-OPT"]
def jl(f):
    p = os.path.join(O, f); return [json.loads(l) for l in open(p)] if os.path.exists(p) else []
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

# validator verdicts: (plan dir name, plan file base) -> result string
VAL = {}
for vf in ("matched_validator.txt", "matched_step0_validator.txt", "matched_step0_shim_validator.txt"):
    p = os.path.join(O, vf); sec = "step0_O2" if vf == "matched_step0_validator.txt" else ("step0_shim" if "shim" in vf else None)
    if not os.path.exists(p): continue
    for l in open(p):
        h = re.match(r"=== (\S+)", l)
        if h: sec = h.group(1); continue
        m = re.match(r"(\S+\.txt\.gz) makespan (\d+) -> (\S+)", l)
        if m: VAL[(sec, m.group(1))] = (m.group(3), int(m.group(2)))
PLANDIR = {"main_c60": "main_c60", "main_c600": "main_c600", "shim_c60": "shim_c60", "shim_c600": "shim_c600", "step0_O2": "step0_O2", "step0_shim": "step0_shim"}

rows = jl("matched_results.jsonl") + jl("matched_step0.jsonl") + jl("matched_step0_shim.jsonl")
RUN = {}  # (tag, map, inst, solver) -> row with 'ok' (valid solved) and 'mk'
dup = 0
for r in rows:
    k = (r["tag"], r["map"], r["instance"], r["solver"])
    if k in RUN: dup += 1
    v = None
    if r["status"] == "solved":
        base = f"{r['map']}_agents50_{r['instance']}_{r['solver']}.txt.gz"
        v = VAL.get((PLANDIR.get(r["tag"]), base))
    r["valid"] = None if v is None else v[0]
    r["ok"] = r["status"] == "solved" and v is not None and v[0] == "valid" and v[1] == r["makespan"]
    RUN[k] = r
print("duplicate rows:", dup)
for tag in ("main_c60", "main_c600", "shim_c60", "shim_c600"):
    rs = [r for r in rows if r["tag"] == tag]
    if not rs: print(f"[{tag}] no rows"); continue
    sc = defaultdict(int)
    for r in rs: sc[r["status"]] += 1
    unval = [(r["map"], r["instance"], r["solver"]) for r in rs if r["status"] == "solved" and r["valid"] is None]
    inval = [(r["map"], r["instance"], r["solver"], r["valid"]) for r in rs if r["status"] == "solved" and r["valid"] not in (None, "valid")]
    print(f"[{tag}] runs {len(rs)} status {dict(sc)} | solved but not validated: {unval} | invalid plans (counted as failures): {inval}")
    print(f"[{tag}] crashes (counted as failures):", sorted((r["map"], r["instance"], r["solver"], r["returncode"], r["cpu_s"]) for r in rs if r["status"] == "crash"))
    print(f"[{tag}] memory/wall kills:", sorted((r["map"], r["instance"], r["solver"], r["status"]) for r in rs if r["status"] in ("mem", "wall")))

F = {}
for r in jl("revive_results.jsonl"):
    if r.get("arm") == "F" and r["size"] == 50 and r["part"] in ("s0_c60", "s0_c600") and r["solved"] == 1 and r.get("checker") == "ok":
        F[(r["part"], r["map"], r["instance"])] = r
B0cpu = {(r["part"], r["map"], r["instance"]): r["cpu_s"] for r in jl("revive_results.jsonl") if r.get("arm") == "B0" and r["size"] == 50 and "cpu_s" in r}

def theirs(tags, m, i):
    c = [(RUN[(t, m, i, s)]["makespan"], s, t) for t in tags for s in SOLV if (t, m, i, s) in RUN and RUN[(t, m, i, s)]["ok"]]
    return min(c) if c else None

def compare(fpart, tags, m, label_cap):
    fk = {i: F[(fpart, m, i)]["makespan"] for i in range(20) if (fpart, m, i) in F}
    th = {i: theirs(tags, m, i) for i in range(20)}; tk = {i: v[0] for i, v in th.items() if v}
    both = sorted(set(fk) & set(tk))
    r = [fk[i] / tk[i] for i in both]; d = [fk[i] - tk[i] for i in both]
    W, nz, p = wilcoxon(d)
    return dict(F=len(fk), T=len(tk), both=len(both), Fonly=sorted(set(fk) - set(tk)), Tonly=sorted(set(tk) - set(fk)),
                med=med(r), Fmk=med(fk[i] for i in both), Tmk=med(tk[i] for i in both), shorter=sum(x < 0 for x in d), equal=sum(x == 0 for x in d), p=p, nz=nz,
                Fcpu=med(F[(fpart, m, i)]["cpu_s"] for i in fk), B0cpu=med(B0cpu[(fpart, m, i)] for i in fk if (fpart, m, i) in B0cpu),
                Tbestcpu=med(RUN[(th[i][2], m, i, th[i][1])]["cpu_s"] for i in tk), winners=dict(sorted(defaultdict(int, {s: sum(1 for v in th.values() if v and v[1] == s) for s in SOLV}).items())))

def rule(name, fpart, tags, thr):
    print(f"\n=== {name}: F (cap {fpart[-3:].lstrip('c')} s) / theirs ({', '.join(tags)}) <= {thr} on >= 3 of 4 maps (paired median over instances where both exist) ===")
    c = 0
    for m in MAPS:
        s = compare(fpart, tags, m, None); met = s["both"] > 0 and s["med"] <= thr; c += met
        print(f"{name} {m}: paired median {s['med']:.3f} over {s['both']} pairs -> {'met' if met else 'not met'}")
    ok = c >= 3; print(f"{name}: {c}/4 -> {'HOLDS' if ok else 'FAILS'}"); return ok

print("\nLabel: their solvers, commit ba95b94, built (-O2, output-only main.cpp patch) and run on our machine (arm64 macOS, 5 at a time).")
print("Step 0 caveat (stated with every result): on 87 runs solved both here and in the public logs, 0 had the same plan length (ours shorter 37, longer 50).")
M1 = rule("M1", "s0_c600", ["main_c600"], 0.50)
M2 = rule("M2", "s0_c60", ["main_c60"], 0.70)
fails = [n for n, v in (("M1", M1), ("M2", M2)) if not v]
print("\nVERDICT:", "MATCHED CONFIRMED" if not fails else "NOT CONFIRMED (" + ", ".join(fails) + ")")

print("\n=== Report only: per-map tables (F rows from revive_results.jsonl, seed 0; theirs = best valid of the three solvers here) ===")
for fpart, tags in (("s0_c600", ["main_c600"]), ("s0_c60", ["main_c60"])):
    print(f"\n--- cap {fpart[4:]} ---")
    for m in MAPS:
        s = compare(fpart, tags, m, None)
        print(f"{m:27s} F solved {s['F']:2d} | theirs solved {s['T']:2d} | both {s['both']:2d} | F only {s['Fonly']} | theirs only {s['Tonly']}\n"
              f"{'':27s} median makespan F {s['Fmk']} vs theirs {s['Tmk']} | paired F/theirs {s['med']:.3f} | F shorter {s['shorter']}/{s['both']} (equal {s['equal']}) | "
              f"Wilcoxon exact two-sided p {s['p']:.3g} (n nonzero {s['nz']})\n"
              f"{'':27s} CPU median: F {s['Fcpu']:.1f} s (+ B0 {s['B0cpu']:.1f} s) | their best solver {s['Tbestcpu']:.1f} s | best solver counts {s['winners']}")

print("\n=== Report only: per solver, solved (valid) / crash / cap hit, median CPU of solved runs, cap 60 vs 600 ===")
for m in MAPS:
    for s in SOLV:
        line = f"{m:27s} {s:11s}"
        for t in ("main_c60", "main_c600"):
            rs = [RUN[(t, m, i, s)] for i in range(20) if (t, m, i, s) in RUN]
            line += f" | {t[5:]}: solved {sum(r['ok'] for r in rs):2d} crash {sum(r['status'] == 'crash' for r in rs)} cap {sum(r['status'] == 'cpu_cap' for r in rs):2d} cpu {med(r['cpu_s'] for r in rs if r['ok']):.1f}"
        same = [(RUN[('main_c60', m, i, s)]["makespan"], RUN[('main_c600', m, i, s)]["makespan"]) for i in range(20)
                if RUN.get(('main_c60', m, i, s), {}).get("ok") and RUN.get(('main_c600', m, i, s), {}).get("ok")]
        line += f" | solved at both caps {len(same)}, same makespan {sum(a == b for a, b in same)}"
        print(line)
    t60 = [theirs(["main_c60"], m, i) for i in range(20)]; t600 = [theirs(["main_c600"], m, i) for i in range(20)]
    print(f"{m:27s} best-of-three: solved at 60 {sum(1 for v in t60 if v)}, at 600 {sum(1 for v in t600 if v)}; "
          f"median best at 60 {med(v[0] for v in t60 if v)}, at 600 {med(v[0] for v in t600 if v)}; instances where 600 gives a shorter best than 60: "
          f"{sum(1 for a, b in zip(t60, t600) if a and b and b[0] < a[0])}")
print("Note: their solvers usually finish far below F's cap; F runs to its cap on offices and on some instances of other maps (see CPU medians).")

if any(r["tag"].startswith("shim_c") for r in rows):
    print("\n=== Report only (Amendment 2 i): sensitivity row with the glibc-rand build ===")
    rule("M1-shim", "s0_c600", ["shim_c600"], 0.50); rule("M2-shim", "s0_c60", ["shim_c60"], 0.70)

print("\n=== Report only (Amendment 2 ii): F against the best of everything known for their solvers, per instance ===")
print("theirs_all = min over: this machine's valid runs (main caps 60 and 600, Step 0 at 120 s, glibc-rand runs if any) and the public logs (logged longest_path - 1; public plans are not validated by us)")
pub = json.load(open(os.path.join(O, "shorten_published.json")))
alltags = sorted({r["tag"] for r in rows})
for fpart in ("s0_c600", "s0_c60"):
    print(f"--- F cap {fpart[4:]} ---")
    for m in MAPS:
        rr, d, src = [], [], defaultdict(int)
        for i in range(20):
            if (fpart, m, i) not in F: continue
            c = []
            h = theirs(alltags, m, i)
            if h: c.append((h[0], "here:" + h[2]))
            e = pub.get(f"{m}|50|{i}", {})
            if e.get("published_best") is not None: c.append((e["published_best"] - 1, "public log"))
            if not c: continue
            b = min(c); src[b[1].split(":")[0] if b[1] != "public log" else "public log"] += 1
            rr.append(F[(fpart, m, i)]["makespan"] / b[0]); d.append(F[(fpart, m, i)]["makespan"] - b[0])
        W, nz, p = wilcoxon(d)
        print(f"{m:27s} pairs {len(rr):2d} | paired median F/theirs_all {med(rr):.3f} | F shorter {sum(x < 0 for x in d)}/{len(d)} | Wilcoxon p {p:.3g} | best source counts {dict(src)}")
