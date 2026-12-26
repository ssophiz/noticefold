"""Replay both first-topic predictions. No human actions or interventions scored."""
from pathlib import Path
from collections import Counter
import hashlib
import json
import agent
import intake
import bench

BASE=Path(__file__).resolve().parent
PROG,DAY="repair","2026-12-19"
STOP={"status":"clarify","value":"","sources":[]}
SOURCES={"channel":["N02"],"deadline":["N03"],"proof":["N06"]}
def read(name):
    return json.loads((BASE/'evidence'/name).read_text(encoding='utf8'))

def verify():
    manifest=read('frozen.json')
    for path,expect in manifest.items():
        file=BASE/('evidence/questions-60.json' if path=='../test' else path)
        if hashlib.sha256(file.read_bytes()).hexdigest()!=expect:
            raise ValueError('Frozen comparison changed. Check original archive and line endings.')
    rows=read('questions-60.json')
    if len({r["id"] for r in rows})!=60 or Counter(r["expected"] for r in rows)!={k:15 for k in (*agent.FIELDS,'hold')}:
        raise ValueError("Question set changed")
    if not all(bench.truth(PROG,k,DAY)['sources']==v for k,v in SOURCES.items()):
        raise ValueError('Reference mismatch')
    return rows

def trial(q,new):
    # This is an internal diagnostic. The second stage is simulated for scoring.
    # The web desk waits for the person's deliberate action before that stage.
    if new:
        t=intake.intake(dict(program=PROG,day=DAY,question=q))
        field,origin=t["field"],t["origin"]
        if field=='unknown':
            return "hold",origin,STOP
        request=intake.chosen(dict(program=PROG,day=DAY,field=field))
        actual=agent.run(**request,tracer=agent.Quiet())
    else:
        actual=agent.run(q,PROG,DAY,tracer=agent.Quiet())
        field,origin=actual['field'],actual['origin']
    return ('hold' if field=='unknown' else field),origin,agent.triple(actual)

def summarize(rows,version):
    regular=[x for x in rows if x['expected']!='hold']
    withheld=[x for x in rows if x['expected']=='hold']
    proposal=lambda x:x[version]['field']
    return dict(match=sum(x[version]['match'] for x in rows),
                complete=sum(x[version]['complete'] for x in rows),
                wrong_topic=sum(proposal(x) not in ('hold',x['expected']) for x in regular),
                unnecessary=sum(proposal(x)=='hold' for x in regular),
                overreach=sum(proposal(x)!='hold' for x in withheld),
                by_group={g:[sum(x[version]['match'] for x in rows if x['group']==g),
                             sum(x['group']==g for x in rows)]
                          for g in sorted({x['group'] for x in rows})})

def compare():
    if bench.grade is None: raise RuntimeError("Install local evaluation requirements")
    out=[]
    for x in verify():
        target=bench.truth(PROG,x['expected'],DAY) or STOP
        item=dict(x)
        for version in ('submitted','candidate'):
            field,origin,answer=trial(x['question'],version=='candidate')
            checked=bench.grade(answer,target)
            match=field==x['expected']
            item[version]=dict(field=field,origin=origin,answer=answer,match=match,
                               checks=checked['checks'],complete=match and checked['passed'])
        out.append(item)
    return dict(program=PROG,day=DAY,total=len(out),engine=bench.EVAL_ENGINE,
                submitted=summarize(out,"submitted"),candidate=summarize(out,"candidate"),
                rows=out)

if __name__=="__main__":
    print(json.dumps(compare(),ensure_ascii=False,indent=2))
