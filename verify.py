"""Check exact certificate floors and witnesses from anonymous aggregate counts."""
import itertools
import json
from fractions import Fraction as F
from pathlib import Path

def robust(a,b):
    return min((3*a+b)/4,(a+3*b)/4)

def verify(case):
    groups=case["strata"]
    totals=[g["population_patterns"] for g in groups]
    witness=[g["witness_patterns"] for g in groups]
    N=[sum(g.values()) for g in totals]
    i=case["winner_index"]
    rivals=[j for j in range(len(case["models"])) if j!=i]
    assert len(N)==2 and min(N)>0
    assert all(len(k)==len(case["models"]) and set(k)<=set("01") and type(v) is int and v>0
               for g in totals+witness for k,v in g.items())
    def diff(k,j): return int(k[i])-int(k[j])
    def wl(g,j):
        return [sum(v for k,v in g.items() if diff(k,j)==u) for u in (1,-1)]
    def optimistic(n,N,w,l):
        return F(min(n,w)-max(0,n-N+l)-(N-n),N)
    assert all(robust(*(F(sum(v*diff(k,j) for k,v in g.items()),N[h])
               for h,g in enumerate(totals)))>0 for j in rivals)
    lower={j:[[optimistic(n,N[h],*wl(g,j)) for n in range(N[h]+1)]
              for h,g in enumerate(totals)] for j in rivals}
    floor=min(x+y for x,y in itertools.product(*(range(n+1) for n in N))
              if all(robust(g[0][x],g[1][y])>0 for g in lower.values()))
    n=[sum(g.values()) for g in witness]
    assert all(v<=totals[h].get(k,0) for h,g in enumerate(witness) for k,v in g.items())
    assert sum(n)==floor
    margins=[robust(*(F(sum(v*diff(k,j) for k,v in g.items())-(N[h]-n[h]),N[h])
               for h,g in enumerate(witness))) for j in rivals]
    assert min(margins)>0
    return floor,n,margins

if __name__=="__main__":
    for case in json.loads(Path(__file__).with_name("aggregate_counts.json").read_text()):
        floor,n,margins=verify(case)
        cells=floor*len(case['models'])
        ceiling=1-F(cells,case['baseline_median'])
        print(f"{case['name']}: exact floor {floor} questions / {cells} scores; witness {n}; "
              f"margins {', '.join(map(str,margins))}; savings ceiling {float(ceiling):.2%}")
