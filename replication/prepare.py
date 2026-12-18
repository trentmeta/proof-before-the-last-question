"""Version-pinned complete-case panels, selected by availability and IDs only."""
import csv,hashlib,io,json,sys,urllib.request
from pathlib import Path
PIN="4686b957a85948b54b88ea8c86611984e48d9801"
BASE=f"https://raw.githubusercontent.com/DoriaXiao/anchor-dif/{PIN}/data/constat"
MODELS=("Qwen/Qwen1.5-7B-Chat","google/gemma-1.1-7b-it","meta-llama/Meta-Llama-3-8B-Instruct")
TASKS=("arc","gsm8k")
VARIANTS=("normal","rephrase")
N=(40,80)
BIN={"0","1","0.0","1.0"}

def extract(task):
    tables={}; digests={}
    for v in VARIANTS:
        with urllib.request.urlopen(f"{BASE}/{task}_{v}.csv",timeout=25) as r: raw=r.read(2000000)
        digests[v]=hashlib.sha256(raw).hexdigest()
        reader=csv.reader(io.StringIO(raw.decode("utf8")))
        ids=[int(z) for z in next(reader)[1:]]
        if len(set(ids))!=len(ids): raise ValueError("nonunique doc IDs")
        rows={}
        for row in reader:
            model=row[0]
            if model not in MODELS: continue
            if len(row)!=len(ids)+1 or model in rows: raise ValueError("matrix alignment")
            rows[model]=dict(zip(ids,row[1:]))
        if set(rows)!=set(MODELS): raise ValueError("missing model")
        tables[v]=(ids,rows)
    first=sorted(tables["normal"][0]); second=set(tables["rephrase"][0])
    if set(first)!=second: raise ValueError("new phrasing IDs do not match")
    # Both versions eligible, predeclared removal of all IDs in the former
    # ARC selection window. Parity and order are based only on sorted IDs.
    pools=[]
    for t,v in enumerate(VARIANTS):
        complete=[x for pos,x in enumerate(first) if pos>=80 and pos%2==t
                  and all(tables[k][1][m][x] in BIN for m in MODELS for k in VARIANTS)]
        pools.append(complete[:N[t]])
        print(task,v,"eligible",len(complete),"selected",len(pools[-1]))
        if len(pools[-1])!=N[t]: raise ValueError("insufficient complete IDs")
    assert set(pools[0]).isdisjoint(pools[1])
    return {"source":BASE,"models":MODELS,"benchmark":task,"source_hashes":digests,
            "strata":[{"id":v,"rows":[{"id":f"{v}:{i:08d}","y":[int(float(tables[v][1][m][i])) for m in MODELS]}
                                      for i in ids]} for v,ids in zip(VARIANTS,pools)]}

if __name__=="__main__":
    dst=Path(sys.argv[1]); dst.mkdir(exist_ok=True)
    for task in TASKS:
        p=extract(task)
        with (dst/f"{task}.json").open("x") as f: json.dump(p,f)
