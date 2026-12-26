"""Run a complete calendar sweep against a manually encoded policy key."""
from __future__ import annotations
from datetime import date,timedelta
import json
from time import perf_counter
from agent import NOTICES, run, triple, MIN_DATE, MAX_DATE, FIELDS, PROGRAMS, new_trace, Quiet
try:
    from fi_checks import grade, ENGINE as EVAL_ENGINE
except ImportError:
    grade = None
    EVAL_ENGINE = 'Install requirements.txt'

# Independent fact intervals, transcribed for this fictional desk. No access to model predictions.
KEY = {
    ('repair','channel'):[
        ('12-01','Oak desk, sealed envelope','N01'),
        ('12-10','Cedar portal only','N02'),
        ('12-20','','N07'),('12-22','Maple desk, sealed envelope','N08')],
    ('repair','proof'):[
        ('12-01','One utility bill','N01'),
        ('12-16','','N01 N05'),('12-19','Tenancy letter only','N06')],
    ('repair','deadline'):[
        ('12-01','8 Jan 2027, 17:00 KST','N01'),('12-12','15 Jan 2027, 17:00 KST','N03')],
    ('meal','channel'):[('12-02','Linden counter only','N10')],
    ('meal','deadline'):[('12-02','5 Jan 2027, 12:00 KST','N10'),('12-18','12 Jan 2027, 12:00 KST','N11')],
    ('meal','proof'):[]
}
QUESTIONS={'channel':['Where do I submit my application?', '신청은 어디로 하나요?'],
 'deadline':['When does it close?', '마감은 언제인가요?'],
 'proof':['What do I need to attach?', '뭘 첨부해야 하나요?']}

def truth(program,field,day):
    if field not in FIELDS:return None
    value=ids=''
    for start,v,s in KEY[program,field]:
        if day>='2026-'+start:
            value,ids=v,s
    return {'status':'answer' if value else 'hold','value':value,'sources':ids.split()}

def latest(program,field,day,official_only):
    # Both baselines get the correct field. The second also knows publication authority.
    options=[(n['published'],n['id'],c['value']) for n in NOTICES if n['program']==program and
             n['published']<=day and (not official_only or n['official']) for c in n['claims'] if c['field']==field]
    _,nid,v=max(options,default=('','',''))
    return {'status':'answer' if v else 'hold','value':v,'sources':[nid] if nid else []}

def score(answer):
    if grade is None or answer['field'] not in FIELDS: return None
    return grade(triple(answer), truth(answer['program'],answer['field'],answer['day']))

def benchmark():
    if grade is None: raise RuntimeError('Future AGI local evaluations are unavailable')
    started=perf_counter()
    examples=[];scores=[0,0,0]; parts={'status':0,'value':0,'sources':0}
    day=date.fromisoformat(MIN_DATE)
    while day<=date.fromisoformat(MAX_DATE):
        s=day.isoformat()
        for program in PROGRAMS:
            for field in FIELDS:
                expected=truth(program,field,s)
                actual=triple(run(QUESTIONS[field][day.day%2],program,s,tracer=Quiet()))
                decisions=[latest(program,field,s,False),latest(program,field,s,True),actual]
                results=[grade(x,expected) for x in decisions]
                for i,r in enumerate(results):scores[i]+=int(r['passed'])
                for k,v in results[-1]['checks'].items():parts[k]+=int(v)
                examples.append({'program':program,'day':s,'field':field,
                           'question':QUESTIONS[field][day.day%2],'passes':[x['passed'] for x in results],
                           'observed':decisions,'expected':expected})
        day+=timedelta(days=1)
    return dict(total=len(examples),scores=scores,parts=parts,rows=examples,
                engine=EVAL_ENGINE,elapsed_ms=round(1000*(perf_counter()-started),1))

if __name__=='__main__':
    bench=benchmark()
    print(json.dumps({k:v for k,v in bench.items() if k!='rows'},ensure_ascii=False,indent=2))
    for row in [r for r in bench['rows'] if not r['passes'][-1]][:6]:print(row)
