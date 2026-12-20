"""Summarise one development jsonl: per map, F/LB, F/B0, CPU, stop, phase times."""
import json, sys, statistics as st
rows = [json.loads(l) for l in open(sys.argv[1])]
for r in sorted(rows, key=lambda r: (r["map"], r["size"], r["instance"], r["arm"])):
    if r["arm"] != "F": continue
    x = r["extra"]; b0 = next((q["makespan"] for q in rows if q["arm"] == "B0" and q["map"] == r["map"] and q["size"] == r["size"] and q["instance"] == r["instance"]), None)
    print(f'{r["map"][:14]:14s} n={r["size"]} #{r["instance"]:2d} B0 {b0} F {r["makespan"]} LB {r["LB"]} F/LB {r["makespan"]/r["LB"]:.2f} cpu {r["cpu_s"]:.0f} {r["checker"]} stop {x["stop"]} '
          f'tr {x.get("t_retime",0):.0f} tj {x["t_jump"]:.0f} rt {x.get("rt_ok",0)}/{x.get("rt_tried",0)} bf {x.get("rt_batchfail",0)} hist {x["hist"][:150]}')
