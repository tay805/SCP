"""MATCHED copy of shorten/val_plans.py (only the plan-file glob, name regex and default arms changed).
Separate Python validator for SHORTEN dumped plans (extends gap_probes/connected/val.py to read dumped plans).
Re-checks plans independently of the C++ checker: ends correct, no shared cell, team connected (comm graph) at every
step, only legal moves (stay or one physical edge), no swap. Then injects three faults into each plan
(shared cell, swap, disconnection) and reports whether each is caught.
Usage: python3 val_plans.py <plan_dir> <ids comma> > out/shorten_validator.txt"""
import sys, re, subprocess, gzip, copy, os, glob
B = "https://raw.githubusercontent.com/VictorienDesbois/codm_star/main/experiments/generation/"
import time
def get(u):
    # retry: raw.githubusercontent.com occasionally returns an empty or redirect body
    for k in range(6):
        t = subprocess.run(["curl", "-sSfL", "-m", "90", B + u], capture_output=True, text=True).stdout
        if ("phys_graph" in t) if u.endswith(".exp") else ("</graphml>" in t): return t
        time.sleep(5 * (k + 1))
    raise RuntimeError("stream failed: " + u)
cache = {}
def graph(f):
    if f not in cache:
        t = get("graphs/" + f); ids = {m: i for i, m in enumerate(re.findall(r'<node id="([^"]+)"', t))}
        cache[f] = len(ids), [(ids[a], ids[b]) for a, b in re.findall(r'source="([^"]+)" target="([^"]+)"', t)]
    return cache[f]

def valid(plan, S, G, E, F):
    if plan[0] != S or plan[-1] != G: return "ends"
    P = {(a, b) for a, b in E} | {(b, a) for a, b in E}; M = {}
    for a, b in F:
        if a != b: M.setdefault(a, set()).add(b); M.setdefault(b, set()).add(a)
    for t, c in enumerate(plan):
        s = set(c)
        if len(s) != len(S): return f"vertex@{t}"
        todo = [c[0]]; rest = s - {c[0]}
        while todo:
            nb = M.get(todo.pop(), set()) & rest; rest -= nb; todo += nb
        if rest: return f"disconnected@{t}"
        if t:
            mv = {(a, b) for a, b in zip(plan[t - 1], c) if a != b}
            if any(m not in P for m in mv): return f"edge@{t}"
            if any((b, a) in mv for a, b in mv): return f"swap@{t}"
    return "valid"

plan_dir = sys.argv[1]; ids = {int(x) for x in sys.argv[2].split(",")}
arms = set(sys.argv[3].split(",")) if len(sys.argv) > 3 else {"CODM", "CODM-BIDIR", "CODM-OPT"}
sizes = {int(x) for x in sys.argv[4].split(",")} if len(sys.argv) > 4 else None
files = sorted(glob.glob(os.path.join(plan_dir, "*.txt.gz")))  # MATCHED copy: any arm name (CODM, CODM-BIDIR, CODM-OPT, F)
tot = {}; faults = {"shared": [0, 0], "swap": [0, 0], "disconnect": [0, 0]}
for fn in files:
    base = os.path.basename(fn); m = re.match(r"(.+)_agents(\d+)_(\d+)_(B\d|F|CODM|CODM-BIDIR|CODM-OPT)\.txt\.gz", base)
    fam, n, i, arm = m.group(1), int(m.group(2)), int(m.group(3)), m.group(4)
    if i not in ids or arm not in arms or (sizes and n not in sizes): continue
    k = {l.split()[0]: l.split()[1:] for l in get(f"data/{fam}_agents{n}_{i}.exp").split("\n") if l.strip()}
    V, E = graph(k["phys_graph"][0]); _, F = graph(k["comm_graph"][0])
    S = list(map(int, k["start"])); G = list(map(int, k["goal"]))
    plan = [list(map(int, l.split())) for l in gzip.open(fn, "rt").read().strip().split("\n")]
    res = valid(plan, S, G, E, F)
    tot.setdefault(arm, [0, 0]); tot[arm][0] += 1; tot[arm][1] += res == "valid"
    out = [f"{base} makespan {len(plan)-1} -> {res} | injected:"]
    Eset = set(E) | {(b, a) for a, b in E}
    Mn = {}
    for a, b in F: Mn.setdefault(a, set()).add(b); Mn.setdefault(b, set()).add(a)
    t = len(plan) // 2
    # 1 shared cell: robot 0 placed on robot 1's cell at step t
    p = copy.deepcopy(plan); p[t][0] = p[t][1]; r = valid(p, S, G, E, F)
    faults["shared"][0] += 1; faults["shared"][1] += r.startswith("vertex"); out.append(f"shared->{r}")
    # 2 swap: two physically adjacent robots exchange places after the end, then swap back
    q = plan[-1][:]; pr = next((a, b) for a in range(n) for b in range(n) if (q[a], q[b]) in Eset)
    q2 = q[:]; q2[pr[0]], q2[pr[1]] = q2[pr[1]], q2[pr[0]]
    r = valid(plan + [q2, plan[-1]], S, G, E, F)
    faults["swap"][0] += 1; faults["swap"][1] += r.startswith("swap"); out.append(f"swap->{r}")
    # 3 disconnection: robot 3 at step t moved to a free cell with no comm neighbor in the team
    p = copy.deepcopy(plan); team = set(p[t])
    far = next(v for v in range(V - 1, -1, -1) if v not in team and not (Mn.get(v, set()) & (team - {p[t][3]})))
    p[t][3] = far; r = valid(p, S, G, E, F)
    faults["disconnect"][0] += 1; faults["disconnect"][1] += r.startswith("disconnected"); out.append(f"disconnect->{r}")
    print(" ".join(out), flush=True)
print("SUMMARY plans valid per arm:", {a: f"{v[1]}/{v[0]}" for a, v in sorted(tot.items())})
print("SUMMARY injected faults caught (with the right type):", {k: f"{v[1]}/{v[0]}" for k, v in faults.items()})
