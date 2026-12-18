"""Report the preregistered comparison; no tuning or data selection."""
from pathlib import Path
import json
from collections import Counter
from fractions import Fraction as F

ok=True
for name in ("arc","gsm8k"):
    d=json.loads(Path(f"results/{name}.json").read_text())
    b,g=d["summary"]["paired"],d["summary"]["greedy"]
    gain=1-F(g["median"])/F(b["median"])
    good=bool(d["true_winner"]) and gain>=F(1,20) and g["certified"]>=b["certified"] and not any(x["wrong"] for x in d["summary"].values())
    pairs={}
    for run in d["runs"]:
        if run["policy"] not in ("paired","greedy"): continue
        pairs.setdefault(run["seed"],{})[run["policy"]]=run["cost"] if run["winner"] in d["true_winner"] else d["census"]
    counts=Counter("less" if p["greedy"]<p["paired"] else "more" if p["greedy"]>p["paired"] else "tie" for p in pairs.values())
    print(name.upper(), "winner:",", ".join(d["models"][i] for i in d["true_winner"]) or "NONE")
    for k,v in d["summary"].items(): print(" ",k,v)
    print("  median saved:",f"{float(gain):.2%}", "paired seed counts:", dict(counts), "task passed:",good)
    ok=ok and good
print("Both panels passed:",ok)
