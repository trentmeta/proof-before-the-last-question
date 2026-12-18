#!/usr/bin/env python3
"""Post-hoc oracle lower bound on cost under the deterministic certificate."""
import itertools, json, sys
from fractions import Fraction as F

d = json.load(open(sys.argv[1]))
groups = [g["rows"] for g in d["strata"]]
N = [len(g) for g in groups]
models = d["models"]
assert len(N) == 2

def robust(g):
    return min(F(1,4)*g[0]+F(3,4)*g[1], F(3,4)*g[0]+F(1,4)*g[1])

for a,name in enumerate(models):
    WL = {}
    for b in range(len(models)):
        if a != b:
            diff = [[r["y"][a]-r["y"][b] for r in g] for g in groups]
            WL[b] = [(s.count(1),s.count(-1)) for s in diff]
    if any(robust([F(w-l,size) for size,(w,l) in zip(N,wl)]) <= 0 for wl in WL.values()):
        continue
    bounds = {b:[[F(min(n,w)-max(0,n-size+l)-(size-n),size) for n in range(size+1)]
                 for size,(w,l) in zip(N,wl)] for b,wl in WL.items()}
    passes = [(n1+n2,n1,n2) for n1,n2 in itertools.product(*(range(size+1) for size in N))
              if all(robust([g1[n1],g2[n2]])>0 for g1,g2 in bounds.values())]
    cost,n1,n2 = min(passes)
    print(f"{name}: at least {cost} questions / {cost*len(models)} scores; optimistic split {n1}+{n2}")
    print("paired full-panel wins/losses:", {models[b]:wl for b,wl in WL.items()})
    # A clairvoyant witness is not a realizable blind policy. If it meets the
    # lower bound, it proves tightness for this panel; failure proves nothing.
    for lead_rival in WL:
        chosen = [sorted(rows, key=lambda r: (-(r["y"][a]-r["y"][lead_rival]),
                                  -sum(r["y"][a]-r["y"][b] for b in WL),r["id"]))[:n]
                  for rows,n in zip(groups,(n1,n2))]
        margins = {models[b]:robust([
            F(sum(r["y"][a]-r["y"][b] for r in rows)-(size-len(rows)),size)
            for rows,size in zip(chosen,N)]) for b in WL}
        if min(margins.values()) > 0:
            print("Tight by clairvoyant witness. Exact robust margins:",
                  {name:str(x) for name,x in margins.items()})
            break
    else:
        print("Tightness not established.")
