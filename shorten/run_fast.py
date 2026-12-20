"""Runner for the FAST test (experiments/explore/FAST_PROTOCOL.md): B0 (r3.cpp, seed) then arm F (fast.cpp); derived from run_robust.py.
Extra args: seed (B0 and B2), B2 step-call budget (0 = 60 s CPU limit as in SHORTEN), per-instance CPU cap (0 = none), part tag.
Streams CODM* public instance/graph text files (not stored), feeds them to ./shorten on stdin
(B0 = r3.cpp unchanged: mode 0, 30 s, given seed; then B1 clean-up; then B2 repair, given seed),
writes one JSONL row per instance per arm, and gzips the dumped plans.
Usage: python3 run_fast.py <out.jsonl> <plan_dir> <map> <sizes comma> <first_id> <last_id> <workers> <seed> <binary> <cap> <part> [F params key=val ...]
The budget is scaled by n/50 (protocol part L; at n=50 and 100 the D part uses budget_at_50 * n/50 only if part==L)."""
import sys, re, json, subprocess, gzip, os, threading, time, platform
import concurrent.futures as cf
HERE = os.path.dirname(os.path.abspath(__file__))
B = "https://raw.githubusercontent.com/VictorienDesbois/codm_star/main/experiments/generation/"
def get(u):
    # sanity check on every stream: a complete .exp has phys_graph/comm_graph/start/goal; a complete graph ends with </graphml>
    for k in range(6):
        t = subprocess.run(["curl", "-sSfL", "-m", "90", B + u], capture_output=True, text=True).stdout
        good = (all(x in t for x in ("phys_graph", "comm_graph", "start", "goal"))) if u.endswith(".exp") else t.rstrip().endswith("</graphml>")
        if good: return t
        print("STREAM RETRY", u, k, flush=True); time.sleep(5 * (k + 1))
    raise RuntimeError("stream failed " + u)
out_path, plan_dir, fam = sys.argv[1], sys.argv[2], sys.argv[3]
sizes = [int(x) for x in sys.argv[4].split(",")]; i0, i1 = int(sys.argv[5]), int(sys.argv[6])
workers = int(sys.argv[7]); seed = int(sys.argv[8]); binary = sys.argv[9]; cap = float(sys.argv[10]); part = sys.argv[11]; fparams = sys.argv[12:]
pub = json.load(open(os.path.join(HERE, "..", "out", "shorten_published.json")))
os.makedirs(plan_dir, exist_ok=True)
lock = threading.Lock(); cache = {}

def graph(f):
    with lock:
        if f in cache: return cache[f]
    t = get("graphs/" + f); ids = {m: i for i, m in enumerate(re.findall(r'<node id="([^"]+)"', t))}
    g = len(ids), [(ids[a], ids[b]) for a, b in re.findall(r'source="([^"]+)" target="([^"]+)"', t)]
    assert g[0] > 0 and g[1], "empty graph stream " + f
    with lock: cache[f] = g
    return g

def run(n, i):
    name = f"{fam}_agents{n}_{i}"
    x = get(f"data/{name}.exp").split("\n"); k = {l.split()[0]: l.split()[1:] for l in x if l.strip()}
    V, E = graph(k["phys_graph"][0]); _, F = graph(k["comm_graph"][0])
    assert len(k["start"]) == n and len(k["goal"]) == n, "bad instance stream " + name
    s = f"{V} {len(E)}\n" + "\n".join(f"{a} {b}" for a, b in E) + f"\n{len(F)}\n" + "\n".join(f"{a} {b}" for a, b in F) \
        + f"\n{len(k['start'])}\n" + " ".join(k["start"]) + "\n" + " ".join(k["goal"]) + "\n"
    prefix = os.path.join(plan_dir, name)
    t0 = time.time()
    budget = None
    args = [os.path.join(HERE, binary), "0", "30", str(seed), "20", prefix, str(cap)] + fparams
    r = subprocess.run(args, input=s, capture_output=True, text=True)
    wall = time.time() - t0
    lines = r.stdout.strip().split("\n")
    probe_line = next((l for l in lines if re.match(r"^[01] ", l)), None)
    arms = [json.loads(l) for l in lines if l.startswith("{")]
    p = pub.get(f"{fam}|{n}|{i}", {})
    rows = []
    for a in arms:
        row = {"part": part, "seed": seed, "binary": binary, "fparams": " ".join(fparams), "cap": cap, "map": fam, "size": n, "instance": i, "arm": a["arm"], "solved": a["solved"], "makespan": a.get("mk"),
               "LB": a["LB"], "published_best": p.get("published_best"), "published_solver": p.get("published_solver"),
               "cpu_s": a["cpu"], "checker": a.get("check"), "wall_s_process": round(wall, 2),
               "extra": {kk: vv for kk, vv in a.items() if kk not in ("arm", "solved", "mk", "LB", "cpu", "check")},
               "b0_probe_line": probe_line, "returncode": r.returncode}
        rows.append(row)
    if not arms:
        rows.append({"part": part, "seed": seed, "map": fam, "size": n, "instance": i, "arm": "B0", "solved": 0, "error": r.stderr[-500:], "stdout_tail": r.stdout[-300:], "returncode": r.returncode})
    for arm in ("B0", "F"):
        f = f"{prefix}_{arm}.txt"
        if os.path.exists(f):
            with open(f, "rb") as fi, gzip.open(f + ".gz", "wb") as fo: fo.write(fi.read())
            os.remove(f)
    with lock:
        with open(out_path, "a") as fo:
            for row in rows: fo.write(json.dumps(row) + "\n")
    return name, [(row["arm"], row.get("makespan"), row.get("checker")) for row in rows]

jobs = [(n, i) for n in sizes for i in range(i0, i1 + 1)]
print("host", platform.platform(), platform.processor(), "workers", workers, flush=True)
with cf.ThreadPoolExecutor(workers) as ex:
    for name, res in ex.map(lambda j: run(*j), jobs):
        print(name, res, flush=True)
