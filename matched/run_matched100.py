"""MATCHED100 copy of run_matched.py (robot count N=100 instead of 50; nothing else changed).
MATCHED runner (experiments/explore/MATCHED_PROTOCOL.md): runs codm_star's rcmapf_solver (built in matched/build_*)
on the saved 50-robot instances under an external CPU cap (sh: ulimit -t <cap>; exec solver), about 5 at a time.
CPU seconds come from os.wait4 rusage of the solver process (user + sys). A memory watchdog kills a run whose RSS
exceeds MEM_GB (recorded as status "mem"); a wall watchdog kills at 3*cap+60 s (status "wall").
For builds that print the execution (patched main.cpp, line "EXECUTION: {[p0,p1,...,],...}"), the plan is
converted to our plan format (one line per time step, positions of all robots) and gzipped to <plan_dir>.
Usage: python3 run_matched.py <out.jsonl> <plan_dir> <build_dir> <cap_s> <tag> <maps comma> <id_first> <id_last> <solvers comma> <workers>"""
import sys, os, re, json, gzip, time, subprocess, threading, signal, platform
import concurrent.futures as cf
M = os.path.dirname(os.path.abspath(__file__))
out_path, plan_dir, build, cap, tag = sys.argv[1], sys.argv[2], sys.argv[3], int(sys.argv[4]), sys.argv[5]
maps = sys.argv[6].split(","); i0, i1 = int(sys.argv[7]), int(sys.argv[8]); solvers = sys.argv[9].split(","); workers = int(sys.argv[10])
MEM_GB = 3.0
N = 100
BIN = os.path.join(M, build, "rcmapf_solver"); assert os.path.exists(BIN), BIN
os.makedirs(plan_dir, exist_ok=True); lock = threading.Lock()
TMP = os.environ.get("TMPDIR", "/tmp")

import ctypes
_lib = ctypes.CDLL("/usr/lib/libproc.dylib")
class _RI(ctypes.Structure):  # struct rusage_info_v0 (sys/resource.h)
    _fields_ = [("uuid", ctypes.c_uint8 * 16)] + [(n, ctypes.c_uint64) for n in ("user", "system", "pkg_idle", "intr", "pageins", "wired", "resident", "phys_footprint", "start", "exit")]
def rss_kb(pid):
    # ps is blocked in this sandbox; read the child's physical footprint through libproc instead
    ri = _RI()
    return ri.phys_footprint // 1024 if _lib.proc_pid_rusage(pid, 0, ctypes.byref(ri)) == 0 else 0

def run(m, i, s):
    name = f"{m}_agents{N}_{i}"
    exp = os.path.join(M, "data", name + ".exp"); assert os.path.exists(exp)
    fo = os.path.join(TMP, f"matched_{tag}_{name}_{s}.out")
    cmd = f"ulimit -t {cap}; exec '{BIN}' -g '{os.path.join(M, 'data', 'graphs')}/' -e '{exp}' -a {s} -s true -v false"
    t0 = time.time()
    with open(fo, "w") as so:
        p = subprocess.Popen(["sh", "-c", cmd], stdout=so, stderr=subprocess.DEVNULL)
    killed = [None]; maxrss = [0]; done = threading.Event()
    def watch():
        while not done.wait(2.0):
            try: r = rss_kb(p.pid)
            except Exception: r = 0
            maxrss[0] = max(maxrss[0], r)
            if r > MEM_GB * 2**20: killed[0] = "mem"; os.kill(p.pid, signal.SIGKILL); return
            if time.time() - t0 > 3 * cap + 60: killed[0] = "wall"; os.kill(p.pid, signal.SIGKILL); return
    th = threading.Thread(target=watch, daemon=True); th.start()
    _, st, ru = os.wait4(p.pid, 0); done.set(); p.returncode = os.waitstatus_to_exitcode(st)
    wall = time.time() - t0; cpu = ru.ru_utime + ru.ru_stime
    txt = open(fo).read(); os.remove(fo)
    lp = re.search(r"Longest path: (\d+)", txt); tm = re.search(r"Time: ([0-9.eE+-]+)s", txt)
    found = "Execution found!" in txt and lp is not None
    row = {"tag": tag, "build": build, "cap": cap, "map": m, "size": N, "instance": i, "solver": s,
           "returncode": p.returncode, "cpu_s": round(cpu, 2), "wall_s": round(wall, 2), "max_rss_mb_polled": round(maxrss[0] / 1024, 1), "ru_maxrss_mb": round(ru.ru_maxrss / 2**20, 1),
           "longest_path": int(lp.group(1)) if lp else None, "solver_time_printed": float(tm.group(1)) if tm else None}
    if found: status = "solved"
    elif killed[0]: status = killed[0]
    elif p.returncode == -signal.SIGXCPU or p.returncode == -signal.SIGKILL: status = "cpu_cap"
    else: status = "crash"
    row["status"] = status
    ex = re.search(r"EXECUTION: \{(.*)\}", txt)
    if found and ex:
        paths = [list(map(int, filter(None, a.split(",")))) for a in re.findall(r"\[([^\]]*)\]", ex.group(1))]
        assert len(paths) == N and len({len(q) for q in paths}) == 1, name
        row["makespan"] = len(paths[0]) - 1; row["plan_saved"] = True
        with gzip.open(os.path.join(plan_dir, f"{name}_{s}.txt.gz"), "wt") as f:
            for t in range(len(paths[0])): f.write(" ".join(str(q[t]) for q in paths) + "\n")
    elif found: row["makespan"] = row["longest_path"] - 1; row["plan_saved"] = False
    else: row["stdout_tail"] = txt[-300:]
    with lock:
        with open(out_path, "a") as f: f.write(json.dumps(row) + "\n")
    return name, s, status, row.get("longest_path"), row["cpu_s"]

jobs = [(m, i, s) for i in range(i0, i1 + 1) for m in maps for s in solvers]
print("host", platform.platform(), "workers", workers, "build", build, "cap", cap, "jobs", len(jobs), flush=True)
with cf.ThreadPoolExecutor(workers) as ex:
    for r in ex.map(lambda j: run(*j), jobs): print(*r, flush=True)
print("DONE", tag, flush=True)
