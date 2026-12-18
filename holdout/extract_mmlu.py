"""Pinned metadata-first pairing; main is only invoked after lock."""
import hashlib, io, json, pathlib, subprocess, sys, zipfile
PIN='f418b116db00b065c2aea046518d8fcf74d39872'
SOURCES=(
 ('Llama-2-7b-hf','57c47f6e70da9d5edf44a4803f75550c553feaadd94340dd9fef09afdeb82e09'),
 ('Meta-Llama-3-8B-Instruct','981b7216dd9075d86a832ac6900e2a0e6a6c9d16b278f03949fd149e0f9e7db8'),
 ('Mistral-7B-Instruct-v0.2','ff1c5ae8a0f6412cca52537746f192476398c24590a3fb79e8f10c300ffa8248'),
)
CAPS={'biology':40,'business':80}
def main(repo, dest):
    tables=[]
    for model, sha in SOURCES:
        name=f'model_outputs_{model}_5shots'
        path=f'eval_results/{name}.zip'
        raw=subprocess.check_output(['git','-C',repo,'show',f'{PIN}:{path}'])
        if hashlib.sha256(raw).hexdigest()!=sha: raise ValueError('archive digest mismatch')
        with zipfile.ZipFile(io.BytesIO(raw)) as z:
            rows=json.loads(z.read(f'{name}.json'))
        tab={(r['category'],int(r['question_id'])):r for r in rows}
        if len(tab)!=len(rows): raise ValueError('duplicate item')
        tables.append(tab)
    ref_ids=set(tables[0])
    groups=[]
    for cat,n in CAPS.items():
        keys=sorted(k for k in ref_ids if k[0]==cat)[:n]
        if len(keys)!=n: raise ValueError('insufficient reference items')
        out=[]
        for k in keys:
            if any(k not in t for t in tables): raise ValueError("missing reference-selected item; no replacements")
            rows=[t[k] for t in tables]
            if any("pred" not in r or "answer" not in r or r["answer"] not in "ABCDEFGHIJ" or len(r["answer"])!=1 for r in rows): raise ValueError("missing prediction field or invalid gold")
            golds={r['answer'] for r in rows}
            if len(golds)!=1 or any(r['question']!=rows[0]['question'] or r['options']!=rows[0]['options'] for r in rows): raise ValueError('unpaired item')
            out.append({'id':f'{cat}:{k[1]:05d}','y':[int(r['pred']==r['answer']) for r in rows]})
        groups.append({'id':cat,'rows':out})
    panel={'id':'mmlu-pro-fixed-5shot-biology-business','source':f'https://github.com/TIGER-AI-Lab/MMLU-Pro/tree/{PIN}/eval_results','models':[m for m,_ in SOURCES],'strata':groups}
    with pathlib.Path(dest).open('x') as f: json.dump(panel,f,indent=2);f.write('\n')
if __name__=='__main__':
    main(*sys.argv[1:])
