"""MATCHED100 copy of fetch_data.py (size 100; graphs re-streamed and asserted identical to the saved ones; manifest MANIFEST100.txt).
MATCHED: stream the 80 CODM* instance files (4 maps, 100 robots, ids 0-19) and the graphs they name from the public
codm_star repo, with sanity asserts on every stream, and save them under matched/data/ for rcmapf_solver (-g data/graphs/ -e data/<x>.exp).
Also asserts that graphml node ids are n0..n(V-1) in file order, so the solver's node numbers (id minus its first char)
equal the validator's (index in file order). Writes data/MANIFEST.txt with sha256 of every saved file.
Usage: python3 fetch_data.py"""
import subprocess, os, re, time, hashlib
B = "https://raw.githubusercontent.com/VictorienDesbois/codm_star/main/experiments/generation/"
D = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data"); os.makedirs(os.path.join(D, "graphs"), exist_ok=True)
MAPS = ["offices_range1", "parallel_range4", "pyramid_range3_3d", "small_obstacles_range3_3d"]
def get(u):
    for k in range(6):
        t = subprocess.run(["curl", "-sSfL", "-m", "90", B + u], capture_output=True, text=True).stdout
        good = all(x in t for x in ("phys_graph", "comm_graph", "start", "goal")) if u.endswith(".exp") else t.rstrip().endswith("</graphml>")
        if good: return t
        print("STREAM RETRY", u, k, flush=True); time.sleep(5 * (k + 1))
    raise RuntimeError("stream failed " + u)
man = []; graphs = set()
for m in MAPS:
    for i in range(20):
        name = f"{m}_agents100_{i}.exp"; t = get("data/" + name)
        k = {l.split()[0]: l.split()[1:] for l in t.split("\n") if l.strip()}
        assert len(k["start"]) == 100 and len(k["goal"]) == 100, name
        graphs |= {k["phys_graph"][0], k["comm_graph"][0]}
        open(os.path.join(D, name), "w").write(t); man.append((name, t))
for g in sorted(graphs):
    t = get("graphs/" + g); ids = re.findall(r'<node id="([^"]+)"', t)
    assert ids and all(x == f"n{j}" for j, x in enumerate(ids)), "node ids not n0..n(V-1) in order: " + g
    assert re.findall(r'source="([^"]+)" target="([^"]+)"', t), "no edges " + g
    gp = os.path.join(D, "graphs", g)
    if os.path.exists(gp): assert open(gp).read() == t, "graph stream differs from saved copy: " + g
    else: open(gp, "w").write(t)
    man.append(("graphs/" + g, t))
with open(os.path.join(D, "MANIFEST100.txt"), "w") as f:
    for n, t in man: f.write(f"{hashlib.sha256(t.encode()).hexdigest()}  {n}\n")
print("saved", len(man), "files;", len(graphs), "graphs")
