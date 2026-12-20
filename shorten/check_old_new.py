"""Show that the extended shorten.cpp (seed / budget / cap options) leaves default seed-0 behaviour unchanged:
run the SHORTEN-era binary (shorten_v1_bin, built from shorten_v1_as_run_for_SHORTEN.cpp) and the current binary
on the same streamed inputs, with default arguments, and compare the dumped B0 and B1 plans byte for byte.
(B2 under the default 60 s CPU limit is not bit-reproducible by design; it is run here with a 0.5 s limit only.)
Usage: python3 check_old_new.py <tmpdir> inst [inst ...]"""
import re, subprocess, hashlib, sys, os
HERE = os.path.dirname(os.path.abspath(__file__))
B = "https://raw.githubusercontent.com/VictorienDesbois/codm_star/main/experiments/generation/"
get = lambda u: subprocess.run(["curl", "-sSfL", "-m", "90", B + u], capture_output=True, text=True).stdout
cache = {}
def graph(f):
    if f not in cache:
        t = get("graphs/" + f); ids = {m: i for i, m in enumerate(re.findall(r'<node id="([^"]+)"', t))}
        cache[f] = len(ids), [(ids[a], ids[b]) for a, b in re.findall(r'source="([^"]+)" target="([^"]+)"', t)]
    return cache[f]
tmp = sys.argv[1]; os.makedirs(tmp, exist_ok=True)
allsame = True
for inst in sys.argv[2:]:
    k = {l.split()[0]: l.split()[1:] for l in get(f"data/{inst}.exp").split("\n") if l.strip()}
    V, E = graph(k["phys_graph"][0]); _, F = graph(k["comm_graph"][0])
    s = f"{V} {len(E)}\n" + "\n".join(f"{a} {b}" for a, b in E) + f"\n{len(F)}\n" + "\n".join(f"{a} {b}" for a, b in F) \
        + f"\n{len(k['start'])}\n" + " ".join(k["start"]) + "\n" + " ".join(k["goal"]) + "\n"
    h = {}
    for tag, b in (("old", "shorten_v1_bin"), ("new", "shorten")):
        pre = os.path.join(tmp, f"{inst}_{tag}")
        out = subprocess.run([os.path.join(HERE, b), "0", "30", "0", "20", pre, "0.5"], input=s, capture_output=True, text=True).stdout
        line = next((l for l in out.split("\n") if re.match(r"^[01] ", l)), "")
        h[tag] = [" ".join(line.split()[:2] + [x for x in line.split() if x.startswith(("mk=", "tries=", "failRally=", "failSort="))])]  # timing fields excluded
        for arm in ("B0", "B1"):
            f = pre + f"_{arm}.txt"
            h[tag].append(hashlib.md5(open(f, "rb").read()).hexdigest() if os.path.exists(f) else None)
    same = h["old"] == h["new"]; allsame &= same
    print(inst, "old:", h["old"], "| new:", h["new"], "->", "IDENTICAL B0 and B1 plans" if same else "DIFFERENT")
print("ALL IDENTICAL" if allsame else "SOME DIFFER")
