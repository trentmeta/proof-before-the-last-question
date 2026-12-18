"""Independent exact certificate checks and adversarial no-peeking tests."""
import itertools,json,sys
from collections import defaultdict
from pathlib import Path
from random import Random
from blind import POLICIES,State,replay

def winners(lo,hi,N):
    """Weighted integer interval endpoints, not using the production State."""
    def wins(i,j):
        x,y=[(lo[i][h]-hi[j][h])*N[1-h] for h in range(2)]
        return min(3*x+y,x+3*y)>0
    return [i for i in range(len(lo)) if all(wins(i,j) for j in range(len(lo)) if i!=j)]

def independent_panel(d,result):
    model_count=len(d["models"]); seed_orders={}
    raw=[[r["y"] for r in sorted(g["rows"],key=lambda r:r["id"])] for g in d["strata"]]
    N=list(map(len,raw))
    full=[[sum(row[i] for row in g) for g in raw] for i in range(model_count)]
    assert result["true_winner"]==winners(full,full,N)
    checked=0
    for r in result["runs"]:
        s=r["seed"]; rows=seed_orders.get(s)
        if rows is None:
            rng=Random(s); rows=[g[:] for g in raw]
            for g in rows: rng.shuffle(g)
            seed_orders[s]=rows
        n=[[0,0] for _ in range(model_count)]; lo=[[0,0] for _ in range(model_count)]
        hi=[N[:] for _ in range(model_count)]
        assert len(r["events"])==r["cost"]
        step=model_count if r["policy"]=="paired" else 1
        assert len(r["events"])%step==0
        for k,(i,h,y) in enumerate(r["events"]):
            if k%step==0:
                assert not winners(lo,hi,N),("stopped late",r["policy"],k)
            assert y==rows[h][n[i][h]][i]
            n[i][h]+=1;lo[i][h]+=y;hi[i][h]-=1-y;checked+=1
        w=winners(lo,hi,N)
        assert w==([] if r["winner"] is None else [r["winner"]])
        assert not w or w==result["true_winner"]
        assert w or r["cost"]==sum(N)*model_count
    return checked

def exhaustive():
    def full_winner(values):
        scores=[(6*a+b+c,2*a+3*b+3*c) for a,b,c in zip(values[::3],values[1::3],values[2::3])]
        return next((i for i in range(3) if all(
            all(a>b for a,b in zip(scores[i],scores[j])) for j in range(3) if j!=i)),None)
    masks=0
    for transcript in itertools.product((-1,0,1),repeat=9):
        ix=[j for j,v in enumerate(transcript) if v==-1]
        table=State((1,2),3)
        for k,v in enumerate(transcript):
            if v!=-1: table.see(k//3,int(k%3!=0),v)
        possible=set()
        for bits in itertools.product((0,1),repeat=len(ix)):
            v=list(transcript)
            for j,b in zip(ix,bits): v[j]=b
            possible.add(full_winner(v)); masks+=1
        assert table.leader(table.gaps())==(list(possible) if len(possible)==1 and None not in possible else [])
    print("Exhaustive certificate:", 3**9, "transcripts;", masks, "actual completions.")

def adversarial():
    d={"models":["a","b","c"],"strata":[
        {"id":"x","rows":[{"id":f"x{k}","y":[1,0,0]} for k in range(4)]},
        {"id":"y","rows":[{"id":f"y{k}","y":[0,1,0]} for k in range(3)]}],"source":"synthetic"}
    for p in POLICIES:
        for seed in range(10):
            assert replay(d,seed,p)["winner"] is None # weighting reverses full winner
            early=replay(d,seed,p,9); changed=json.loads(json.dumps(d))
            counts=defaultdict(int)
            for i,h,_ in early["events"]: counts[i,h]+=1
            rng=Random(seed)
            for h,g in enumerate(changed["strata"]):
                r=sorted(g["rows"],key=lambda row:row["id"]); rng.shuffle(r)
                for i in range(3):
                    for row in r[counts[i,h]:]: row["y"][i]^=1
            assert replay(changed,seed,p,9)==early
            tied=json.loads(json.dumps(d))
            for g in tied["strata"]:
                for row in g["rows"]: row["y"]=[1,1,1]
            assert replay(tied,seed,p)["winner"] is None
    bad=json.loads(json.dumps(d)); bad["strata"][0]["rows"][0]["y"][0]=None
    try: replay(bad,0,"adaptive")
    except ValueError: pass
    else: raise AssertionError("missing score accepted")
    # An early apparent leader is overthrown by a valid completion.
    z=State((2,2),3)
    for h in (0,1): z.see(0,h,1); z.see(1,h,0)
    assert not z.leader(z.gaps())
    print("50 hidden-suffix mutation trials; weight reversal, identical models, near ties and missing-field rejection.")

if __name__=="__main__":
    exhaustive(); adversarial()
    paths=iter(sys.argv[1:])
    for x,y in zip(paths,paths):
        print(Path(y).name, "validated reveal events:", independent_panel(json.loads(Path(x).read_text()),
              json.loads(Path(y).read_text())))
