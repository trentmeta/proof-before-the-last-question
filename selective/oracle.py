"""Exact hindsight cell-certificate oracle for the interval [1/4,3/4]."""
from itertools import product
from pathlib import Path
import json


def solve(N, successes):
    n0,n1=N
    a,b=3*n1,n0
    c,d=n1,3*n0
    target=4*n0*n1+1
    models=range(len(successes))
    def beats(i,j):
        u,v=(successes[i][h]-successes[j][h] for h in (0,1))
        return min(a*u+b*v,c*u+d*v)>0
    winner=next((i for i in models if all(beats(i,j) for j in models if j!=i)),None)
    if winner is None: return None
    other=[j for j in models if j!=winner]
    best=None
    for x0,x1 in product(*(range(s+1) for s in successes[winner])):
        remaining=[]
        for j in other:
            z0,z1=(N[h]-successes[j][h] for h in (0,1))
            L=target-a*x0-b*x1; R=target-c*x0-d*x1
            pick=None
            for y0 in range(z0+1):
                y1=max(0,-((a*y0-L)//b),-((c*y0-R)//d))
                if y1<=z1:
                    opt=(y0+y1,y0,y1)
                    if pick is None or opt<pick: pick=opt
            if pick is None: break
            remaining.append((pick[1],pick[2]))
        else:
            opt=(x0+x1+sum(sum(z) for z in remaining),(x0,x1),tuple(remaining))
            if best is None or opt<best: best=opt
    assert best is not None
    return winner,best


def aggregate(case):
    gs=[g["population_patterns"] for g in case["strata"]]
    return [sum(g.values()) for g in gs],[
        [sum(int(k[j])*v for k,v in g.items()) for g in gs]
        for j in range(len(case["models"]))]


if __name__=="__main__":
    cases=json.loads(Path(__file__).resolve().parents[1].joinpath("aggregate_counts.json").read_text())
    for z in cases:
        N,s=aggregate(z); w,(cost,x,y)=solve(N,s)
        print(z["name"],"exact selective floor =",cost,"winner =",z["models"][w])
        print("  winner ones:",x,"rival zeros:",y,"(other models in source order)")
