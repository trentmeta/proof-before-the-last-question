#!/usr/bin/env python3
"""Sealed, stratified replay of paired binary benchmark scores."""
import argparse
from fractions import Fraction as F
from functools import lru_cache
from itertools import permutations
from math import comb
import json
from pathlib import Path
from random import Random


class Population:
    """The allocation policy never receives this object or any unrevealed rows."""
    def __init__(self, data, seed):
        self.models = tuple(data["models"])
        groups = data["strata"]
        self.names = tuple(g["id"] for g in groups)
        if (len(self.models) < 3 or any(type(x) is not str or not x.strip() for x in self.models)
                or len(set(self.models)) != len(self.models)):
            raise ValueError("need at least three distinct model configurations")
        if not self.names or len(set(self.names)) != len(self.names):
            raise ValueError("need distinct nonempty strata")
        seen = set()
        rng = Random(seed)
        self._rows = []
        for g in groups:
            rows = []
            for item in sorted(g["rows"], key=lambda r:r["id"]):
                y = item["y"]
                if item["id"] in seen or len(y) != len(self.models) or any(
                    type(x) is not int or x not in (0,1) for x in y
                ):
                    raise ValueError("duplicate item or missing/nonbinary model score")
                seen.add(item["id"])
                rows.append(tuple(y))
            if not rows:
                raise ValueError("empty stratum")
            rng.shuffle(rows)
            self._rows.append(rows)
        self.sizes = tuple(map(len,self._rows))
        self._cursor = [0]*len(groups)
        self.cost = 0

    def reveal(self, h):
        if self._cursor[h] >= self.sizes[h]:
            raise ValueError("stratum exhausted")
        v = self._rows[h][self._cursor[h]]
        self._cursor[h] += 1
        self.cost += len(self.models)
        return v


def weights_min(gaps, lo, hi):
    """Minimum linear score over common box-constrained simplex weights."""
    if not (len(gaps) == len(lo) == len(hi) and
            all(0 <= x <= y <= 1 for x,y in zip(lo,hi)) and sum(lo) <= 1 <= sum(hi)):
        raise ValueError("infeasible weight box")
    w = list(lo)
    left = 1 - sum(w)
    for h in sorted(range(len(w)),key=lambda h:gaps[h]):
        d = min(left,hi[h]-w[h])
        w[h] += d
        left -= d
    assert left == 0
    return sum(a*b for a,b in zip(gaps,w)),tuple(w)


def tail(n_pop, n_draw, total, seen, upper):
    lo,hi = max(0,n_draw-n_pop+total),min(n_draw,total)
    left,right = (max(lo,seen),hi) if upper else (lo,min(hi,seen))
    return sum(comb(total,j)*comb(n_pop-total,n_draw-j) for j in range(left,right+1))


@lru_cache(maxsize=None)
def hp_bound(N,n,x,alpha,lower):
    """Inclusive one-sided exact hypergeometric interval endpoints for total successes."""
    if n == N:
        return x
    lo,hi = x,N-n+x
    denom = comb(N,n)
    def accepts(K):
        return tail(N,n,K,x,lower)*alpha.denominator > denom*alpha.numerator
    while lo < hi:
        mid = (lo+hi+(not lower))//2
        if lower:
            if accepts(mid): hi = mid
            else: lo = mid+1
        else:
            if accepts(mid): lo = mid
            else: hi = mid-1
    return lo


class State:
    def __init__(self,sizes,m,lo,hi,risk):
        self.sizes,self.m,self.lo,self.hi,self.risk = sizes,m,lo,hi,risk
        weights_min([0]*len(sizes),lo,hi)
        self.n = [0]*len(sizes)
        self.pairs = tuple(permutations(range(m),2))
        self.wins = {p:[0]*len(sizes) for p in self.pairs}
        # A fixed finite family: 2 tails × all directions × all positive local prefix lengths.
        self.share = risk/(2*len(self.pairs)*sum(sizes))

    def update(self,h,row):
        self.n[h]+=1
        for i,j in self.pairs:
            self.wins[(i,j)][h]+=row[i]>row[j]

    def lower(self,i,j,h):
        N,n = self.sizes[h],self.n[h]
        w,l = self.wins[i,j][h],self.wins[j,i][h]
        deterministic = F(w-l-(N-n),N)
        if not self.risk or not n or n==N:
            return deterministic
        statistical = F(hp_bound(N,n,w,self.share,True)-hp_bound(N,n,l,self.share,False),N)
        return max(deterministic,statistical)

    def decisions(self):
        minima = {}
        for i,j in self.pairs:
            g = [self.lower(i,j,h) for h in range(len(self.n))]
            minima[(i,j)] = weights_min(g,self.lo,self.hi)
        return [i for i in range(self.m) if all(minima[(i,j)][0]>0 for j in range(self.m) if i!=j)],minima

    def choose(self,policy,pairs):
        capacity=[h for h in range(len(self.n)) if self.n[h]<self.sizes[h]]
        if policy=="uniform":
            return min(capacity,key=lambda h:(self.n[h],h))
        if policy=="proportional":
            return min(capacity,key=lambda h:(F(self.n[h],self.sizes[h]),h))
        if policy!="adaptive":
            raise ValueError("unknown policy")
        # Work on the strongest lower-margin candidate and its blocking rival.
        # Proxy expected one-step advance uses only revealed pair outcomes plus smoothing.
        i,j = max(
            ((i,min((j for j in range(self.m) if j!=i),key=lambda j:(pairs[(i,j)][0],j)))
             for i in range(self.m)), key=lambda p:(pairs[p][0],-p[0]),
        )
        adversarial=pairs[(i,j)][1]
        return max(capacity,key=lambda h:(
            adversarial[h]*F(self.n[h]+1+self.wins[i,j][h]-self.wins[j,i][h],(self.n[h]+1)*self.sizes[h]),
            -self.n[h],-h,
        ))


def replay(data,seed,policy,lo,hi,risk):
    oracle=Population(data,seed)
    state=State(oracle.sizes,len(oracle.models),lo,hi,risk)
    certificate,checkpoint=None,None
    while sum(state.n)<sum(state.sizes):
        assigned,pairs=state.decisions()
        if assigned:
            break
        h=state.choose(policy,pairs)
        state.update(h,oracle.reveal(h))
    assigned,pairs=state.decisions()
    if len(assigned)>1:
        raise AssertionError("incompatible simultaneous strict certificates")
    if assigned:
        i=assigned[0]
        certificate=oracle.models[i]
        checkpoint={oracle.models[j]:str(pairs[(i,j)][0]) for j in range(state.m) if j!=i}
    return {"seed":seed,"policy":policy,"risk":str(risk),"certificate":certificate,
            "status":"certified" if certificate else "abstained",
            "scores_revealed":oracle.cost,"stratum_questions":dict(zip(oracle.names,state.n)),
            "certificate_lower_gaps":checkpoint}


def full_truth(data,lo,hi):
    full=Population(data,0)
    state=State(full.sizes,len(full.models),lo,hi,F(0))
    for h,N in enumerate(full.sizes):
        for _ in range(N): state.update(h,full.reveal(h))
    assigned,minima=state.decisions()
    return [full.models[i] for i in assigned],{full.models[i]:{full.models[j]:str(minima[(i,j)][0])
                 for j in range(state.m) if j!=i} for i in range(state.m)}


def experiment(data,seeds,lo,hi):
    # Score all policies first; access full truth only for offline evaluation afterwards.
    runs=[replay(data,seed,p,lo,hi,r) for r in (F(0),F(1,20)) for seed in seeds
          for p in ("uniform","proportional","adaptive")]
    truth, gaps = full_truth(data,lo,hi)
    for r in runs:
        r["wrong_certificate"] = bool(r["certificate"] and r["certificate"] not in truth)
    return {"source":data["source"],"models":data["models"],
            "full_panel_score_cost":len(data["models"])*sum(len(g["rows"]) for g in data["strata"]),
            "weights_lower":list(map(str,lo)),"weights_upper":list(map(str,hi)),
            "full_truth":truth,"full_truth_lower_gaps":gaps,"runs":runs}


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("case",type=Path)
    p.add_argument("--seeds",type=int,default=24)
    args=p.parse_args()
    data=json.loads(args.case.read_text())
    k=len(data["strata"])
    if not 1<=args.seeds<=200 or k!=2:
        p.error("the frozen first replay uses two strata and 1–200 seeds")
    result=experiment(data,list(range(args.seeds)),[F(1,4)]*2,[F(3,4)]*2)
    print(json.dumps(result,indent=2))


if __name__=="__main__":
    main()
