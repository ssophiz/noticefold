"""Independent paired EN/KO exercise. Topic is assessed before the operator intervenes."""
import hashlib
import json
from collections import Counter
import comparison as cmp
import focus

def cases():
    cmp.verify()
    root=cmp.BASE
    checks=cmp.read('release.json')
    checks['evidence/paired.json']='a395ea45e62250437be0b0f0af8b2e103e214b3732d0d9895632c31674e6482c'
    for name,digest in checks.items():
        if name=='../test':continue  # checked by cmp.verify above
        if hashlib.sha256((root/name).read_bytes()).hexdigest()!=digest:
            raise ValueError('Changed file in frozen evaluation: '+name)
    items=cmp.read("paired.json")
    if (len(items)!=64 or len({r["question"] for r in items})!=64 or
        Counter((r["expected"],r["lang"]) for r in items)!={(k,l):8 for k in (*cmp.agent.FIELDS,"hold") for l in ("en","ko")}):
        raise ValueError('Paired key changed')
    return items

def run_case(row):
    out=dict(row)
    for key in ('submitted','candidate'):
        q=row['question']
        if key=='submitted':
            field,origin,answer=cmp.trial(q,False)
        else:
            a=focus.prompt(dict(question=q,program=cmp.PROG,day=cmp.DAY))
            field,origin=a['field'],a['origin']
            if a['status']=='confirm':
                # Hypothetical full rule check, counted only if topic also matches.
                request=cmp.intake.chosen(dict(program=cmp.PROG,day=cmp.DAY,field=field))
                answer=cmp.agent.triple(cmp.agent.run(**request,tracer=cmp.agent.Quiet()))
            else:
                field,answer='hold',cmp.STOP
        match=field==row['expected']
        target=cmp.bench.truth(cmp.PROG,row['expected'],cmp.DAY) or cmp.STOP
        checks=cmp.bench.grade(answer,target)
        out[key]=dict(field=field,origin=origin,answer=answer,checks=checks['checks'],match=match,complete=match and checks["passed"])
    return out

def paired():
    if cmp.bench.grade is None: raise RuntimeError('Local evaluation SDK absent')
    rows=[run_case(r) for r in cases()]
    result=dict(program=cmp.PROG,day=cmp.DAY,total=len(rows),engine=cmp.bench.EVAL_ENGINE,rows=rows)
    for v in ('submitted','candidate'):
        s=result[v]=cmp.summarize(rows,v)
        s["by_language"]={lang:sum(x[v]['match'] for x in rows if x['lang']==lang) for lang in ('en','ko')}
        groups=[[x for x in rows if x['pair']==pair] for pair in sorted({x['pair'] for x in rows})]
        if len(groups)!=32 or not all(len(g)==2 and {x['lang'] for x in g}=={'en','ko'} and g[0]['expected']==g[1]['expected'] for g in groups):
            raise ValueError("Unpaired row")
        s["both"]=sum(all(x[v]["match"] for x in g) for g in groups)
        s["different"]=sum(g[0][v]['field']!=g[1][v]['field'] for g in groups)
    return result

if __name__=='__main__':
    print(json.dumps(paired(),ensure_ascii=False,indent=2))
