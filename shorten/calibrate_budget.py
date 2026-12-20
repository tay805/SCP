"""ROBUST part D: budget = 60 x (B2 PIBT step calls per CPU second) on offices 50 instance 0, seed 0,
rounded to 2 significant figures. Measured once, before any D run.
Usage: python3 calibrate_budget.py <robust_calibration.jsonl> <robust_budget.json>"""
import json, sys, math
r = [json.loads(l) for l in open(sys.argv[1])]
b2 = [x for x in r if x["arm"] == "B2" and x["map"] == "offices_range1" and x["size"] == 50 and x["instance"] == 0 and x["seed"] == 0][0]
rate = b2["extra"]["pibt_calls"] / b2["cpu_s"]; raw = 60 * rate
d = math.floor(math.log10(raw)); budget = int(round(raw / 10 ** (d - 1)) * 10 ** (d - 1))
out = {"pibt_calls": b2["extra"]["pibt_calls"], "b2_cpu_s": b2["cpu_s"], "rate_calls_per_cpu_s": rate, "60x_rate": raw,
       "budget": budget, "note": "measured once, single process (nothing else running), before any D run"}
json.dump(out, open(sys.argv[2], "w"), indent=1); print(out)
