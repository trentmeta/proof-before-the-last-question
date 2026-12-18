"""Independent two-stratum deterministic path verifier; no core import."""
import json, sys
from fractions import Fraction as F
from random import Random

d,o=[json.load(open(p)) for p in sys.argv[1:]]
gs=d["strata"]; names=d["models"]; m=len(names); N=[len(g["rows"]) for g in gs]
den=4*N[0]*N[1]
def bounds(s,n):
    b={}
    for i in range(m):
        for j in range(m):
            if i==j: continue
            x,y=[(s[h][i]-s[h][j]-N[h]+n[h])*N[1-h] for h in (0,1)]
            b[i,j]=min((3*x+y,0),(x+3*y,1))
    return b
def leaders(b):
    return [i for i in range(m) if all(b[i,j][0]>0 for j in range(m) if j!=i)]

base=[[r["y"] for r in sorted(g["rows"],key=lambda r:r["id"])] for g in gs]
truth_bounds=bounds([list(map(sum,zip(*g))) for g in base],N)
truth=[names[i] for i in leaders(truth_bounds)]
assert o["full_truth"]==truth
assert o["full_truth_lower_gaps"]=={names[i]:{names[j]:str(F(truth_bounds[i,j][0],den))
       for j in range(m) if i!=j} for i in range(m)}
policies={"uniform","proportional","adaptive"}|({"weight_blind"} if "census" in o else set())
keys={(seed,p) for seed in range(24) for p in policies}; prefixes=0
for r in o["runs"]:
    if F(r["risk"]): continue
    seed,p=r["seed"],r["policy"]; keys.remove((seed,p))
    rows=[g[:] for g in base]; rng=Random(seed)
    for g in rows: rng.shuffle(g)
    n=[0,0]; s=[[0]*m,[0]*m]
    while True:
        b=bounds(s,n); won=leaders(b); prefixes+=1
        a=[h for h in (0,1) if n[h]<N[h]]
        if won or not a: break
        if p=="uniform": h=min(a,key=lambda h:(n[h],h))
        elif p=="proportional": h=min(a,key=lambda h:(F(n[h],N[h]),h))
        elif p=="weight_blind": h=min(a,key=lambda h:(N[h],h))
        else:
            blocker=[min((j for j in range(m) if i!=j),key=lambda j:(b[i,j][0],j)) for i in range(m)]
            i=max(range(m),key=lambda i:(b[i,blocker[i]][0],-i)); j=blocker[i]
            h=max(a,key=lambda h:((3 if h==b[i,j][1] else 1)*
                   F(n[h]+1+s[h][i]-s[h][j],(n[h]+1)*N[h]),-n[h],-h))
        for j,v in enumerate(rows[h][n[h]]): s[h][j]+=v
        n[h]+=1
    assert len(won)<=1
    i=won[0] if won else None; cert=names[i] if won else None
    assert not won or cert in truth
    assert r["certificate"]==cert
    assert r["certificate_lower_gaps"]==({names[j]:str(F(b[i,j][0],den)) for j in range(m) if j!=i} if won else None)
    assert r["scores_revealed"]==m*sum(n) and r["stratum_questions"]==dict(zip((g["id"] for g in gs),n))
assert not keys
print(f"Verified {24*len(policies)} deterministic runs and {prefixes} prefixes.")
