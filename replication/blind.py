"""Sealed evaluation of a deterministic zero-error selective replay."""
import argparse,json
from pathlib import Path
from random import Random
from statistics import median

POLICIES=("paired","round_robin","structural","greedy","adaptive")
SEEDS=tuple(range(24))

class Oracle:
    def __init__(self,d,seed):
        self.m=len(d["models"])
        if self.m<3 or len(set(d["models"]))!=self.m or len(d["strata"])!=2: raise ValueError("panel shape")
        self.data=[]
        rng=Random(seed); ids=set()
        for g in d["strata"]:
            rows=sorted(g["rows"],key=lambda r:r["id"])
            if not rows: raise ValueError("empty stratum")
            for r in rows:
                if r["id"] in ids or len(r["y"])!=self.m or any(type(y)!=int or y not in (0,1) for y in r["y"]):
                    raise ValueError("bad or missing score")
                ids.add(r["id"])
            ys=[tuple(r["y"]) for r in rows]; rng.shuffle(ys); self.data.append(ys)
        self.N=tuple(map(len,self.data))
        self.at=[[0,0] for _ in range(self.m)]; self.cost=0
    def reveal(self,i,h):
        k=self.at[i][h]
        if k>=self.N[h]: raise ValueError("stream exhausted")
        self.at[i][h]+=1; self.cost+=1
        return self.data[h][k][i]

class State:
    def __init__(self,N,m):
        self.N=N; self.m=m
        self.n=[[0,0] for _ in range(m)]; self.s=[[0,0] for _ in range(m)]
        self.K=((3*N[1],N[0]),(N[1],3*N[0])); self.D=4*N[0]*N[1]
        self.pairs=[(i,j) for i in range(m) for j in range(m) if i!=j]
    def see(self,i,h,v):
        self.n[i][h]+=1; self.s[i][h]+=v
    def gaps(self):
        n,s,K=self.n,self.s,self.K
        return {(i,j):tuple(k[0]*(s[i][0]+n[j][0]-s[j][0])+k[1]*(s[i][1]+n[j][1]-s[j][1])-self.D
                           for k in K) for i,j in self.pairs}
    def leader(self,g):
        return [i for i in range(self.m) if all(min(g[i,j])>0 for j in range(self.m) if i!=j)]
    def choose(self,p,g):
        N,n,s,K=self.N,self.n,self.s,self.K
        acts=[(i,h) for i in range(self.m) for h in (0,1) if n[i][h]<N[h]]
        rot=lambda i,h:(n[i][h]*N[1-h],h,i) # proportional round robin
        if p=="round_robin": return min(acts,key=lambda q:rot(*q))
        if p=="structural":
            return min(acts,key=lambda q:(N[q[1]],rot(*q)))
        if p=="greedy":
            # Strong simple outcome-aware comparator: expected next maximin gap
            # under equally likely answers; priority fallback is proportional.
            def greedy(i,h):
                v=0
                for b in (0,1):
                    v+=max(min(old+K[e][h]*int((a==i and b==1) or (j==i and b==0))
                              for j in range(self.m) if j!=a for e,old in enumerate(g[a,j]))
                           for a in range(self.m))
                return (v,*map(lambda z:-z,rot(i,h)))
            return max(acts,key=lambda q:greedy(*q))
        if p!="adaptive": raise ValueError(p)
        # Two observations per stream are charged. Beyond that, choose one
        # action using only smoothed observed frequencies and current deficits.
        pilot=[(i,h) for i,h in acts if n[i][h]<2]
        if pilot: return min(pilot,key=lambda q:(n[q[0]][q[1]],q[1],q[0]))
        est=[[ (s[i][h]+1)/(n[i][h]+2) for h in (0,1)] for i in range(self.m)]
        def potential(i):
            return min(sum(k[h]*N[h]*(est[i][h]-est[j][h]) for h in (0,1))
                       for j in range(self.m) if j!=i for k in K)
        a=max(range(self.m),key=lambda i:(potential(i),min(min(g[i,j]) for j in range(self.m) if j!=i),-i))
        blockers=[(j,e,1-v) for j in range(self.m) if j!=a for e,v in enumerate(g[a,j]) if v<=0]
        # Weighted remaining shortfall: concentrate on bottlenecks, but give a
        # single leader success credit against every still-unresolved rival.
        def utility(i,h):
            val=0.0
            for j,e,d in blockers:
                if i==a or i==j:
                    prob=est[i][h] if i==a else 1-est[i][h]
                    val+=prob*min(K[e][h],d)*d
            return (val,*map(lambda z:-z,rot(i,h)))
        return max(acts,key=lambda q:utility(*q))

def replay(d,seed,p,limit=None):
    o=Oracle(d,seed); t=State(o.N,o.m)
    cap=o.m*sum(o.N); cap=min(cap,limit) if limit is not None else cap
    events=[]
    while True:
        g=t.gaps(); leaders=t.leader(g)
        assert len(leaders)<=1
        # Paired baseline can stop only after charging all models in a row.
        if leaders or o.cost>=cap: break
        if p=="paired":
            hs=[h for h in (0,1) if t.n[0][h]<o.N[h]]
            h=min(hs,key=lambda h:(t.n[0][h]*o.N[1-h],h))
            batch=[(i,h) for i in range(o.m)]
            if o.cost+len(batch)>cap: break
        else: batch=[t.choose(p,g)]
        for i,h in batch:
            v=o.reveal(i,h); t.see(i,h,v); events.append([i,h,v])
    w=leaders[0] if leaders else None
    return {"seed":seed,"policy":p,"cost":o.cost,"winner":w,"events":events,
            "min_numerator":min(min(g[w,j]) for j in range(o.m) if j!=w) if w is not None else None}

def evaluate(d):
    runs=[replay(d,b,p) for b in SEEDS for p in POLICIES]
    o=Oracle(d,0); t=State(o.N,o.m)
    for i in range(o.m):
        for h,N in enumerate(o.N):
            for _ in range(N): t.see(i,h,o.reveal(i,h))
    truth=t.leader(t.gaps()); full=o.cost
    summary={}
    for p in POLICIES:
        r=[q for q in runs if q["policy"]==p]
        costs=[x["cost"] if x["winner"] in truth else full for x in r]
        summary[p]={"median":median(costs),"min":min(costs),"max":max(costs),
                    "actual_median":median(x["cost"] for x in r),
                    "certified":sum(x["winner"] in truth for x in r),
                    "wrong":sum(x["winner"] is not None and x["winner"] not in truth for x in r)}
    best=min(POLICIES[:-1],key=lambda p:summary[p]["median"])
    a,b=summary["adaptive"],summary[best]
    gain=(b["median"]-a["median"])/b["median"]
    paired={}
    for seed in SEEDS:
        x,y=[next(r for r in runs if r["seed"]==seed and r["policy"]==p) for p in ("adaptive",best)]
        a_cost,b_cost=[v["cost"] if v["winner"] in truth else full for v in (x,y)]
        k="less" if a_cost<b_cost else "more" if a_cost>b_cost else "equal"
        paired[k]=paired.get(k,0)+1
    return {"source":d["source"],"models":d["models"],"sizes":o.N,"census":full,"true_winner":truth,
            "best_baseline":best,"median_savings":gain,"paired_seeds":paired,
            "passes_15_percent":bool(truth and gain>=.15 and a["certified"]>=b["certified"]
                                    and not any(s["wrong"] for s in summary.values())),
            "summary":summary,"runs":runs}

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("panel",type=Path);a=p.parse_args()
    print(json.dumps(evaluate(json.loads(a.panel.read_text())),separators=(",",":")))
