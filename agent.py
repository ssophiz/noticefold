"""Noticefold. An extractive desk agent for curated, field-level notices."""
from __future__ import annotations
from contextlib import nullcontext
from datetime import date
from pathlib import Path
import json
import re
from intent import predict, MODEL

try:
    from fi_trace import Trace, ENGINE
except ImportError:
    Trace = None
    ENGINE = "Not installed"

PROGRAMS = {"repair": "Repair voucher", "meal": "Meal voucher"}
FIELDS = {"channel":"Where to apply", "deadline":"Filing deadline", "proof":"Documents needed"}
ROOT = Path(__file__).resolve().parent
NOTICES = json.loads((ROOT/'notices.json').read_text(encoding='utf-8'))
MIN_DATE, MAX_DATE = "2026-11-25", "2026-12-26"

def iso_day(d):
    if not isinstance(d,str) or not (MIN_DATE <= d <= MAX_DATE):
        return False
    try:
        return date.fromisoformat(d).isoformat()==d
    except ValueError:
        return False

def validate(book):
    prior,seen={},set()
    for n in book:
        assert n['program'] in PROGRAMS and n['id'] not in seen
        assert iso_day(n['published']) and iso_day(n['effective'])
        assert n['page']>0 and type(n['official']) is bool
        seen.add(n['id'])
        for c in n['claims']:
            key=(n['program'],c['field'],n['id'])
            assert c['field'] in FIELDS and key not in prior
            assert c['quote'] and (c['value'] or c['replaces'])
            assert not c['replaces'] or n['official']
            for target in c['replaces']:
                old=prior[n['program'],c['field'],target]
                assert old['official'] and old['effective']<=n['effective']
            prior[key]=n

validate(NOTICES)

def retrieve(book, program, day, field):
    # Only items already published by the selected calendar day may enter the ledger.
    return [dict(id=n['id'], title=n['title'], page=n['page'], published=n['published'],
                 effective=n['effective'], official=n['official'], **{**c,'replaces':list(c['replaces'])})
            for n in book if n['program']==program and n['published']<=day
            for c in n['claims'] if c['field']==field]

def resolve(rows,day):
    eligible=[r for r in rows if r['official'] and r['effective']<=day]
    replaced={nid:r['id'] for r in eligible for nid in r['replaces']}
    active=[]
    for r in rows:
        if not r['official']: r['state']='unverified'
        elif r['effective']>day: r['state']='pending'
        elif r['id'] in replaced:
            r['state']='replaced';r['by']=replaced[r['id']]
        else:
            r['state']='active';active.append(r)
    return active

def decide(active):
    if not active: return 'hold','','missing'
    values={r['value'] for r in active}
    if len(values)>1: return 'hold','','conflict'
    if '' in values: return 'hold','','withdrawn'
    return 'answer',next(iter(values)),'supported'

def verify(book,program,day,field,decision,rows=None):
    """Independently read the original ledger, including omitted active claims."""
    candidates={}
    exclusions=set()
    for n in book:
        if not n['official'] or n['program']!=program or max(n['effective'],n['published'])>day:
            continue
        for c in n['claims']:
            if c['field'] != field: continue
            candidates[n['id']]=c['value']
            exclusions.update(c['replaces'])
    if rows is not None:
        original={(n['id'],n['page'],n['published'],n['effective'],n['official'],n['title'],
                   c['field'],c['quote'],c['value'],tuple(c['replaces']))
                  for n in book if n['program']==program and n['published']<=day
                  for c in n['claims'] if c['field']==field}
        shown={(r.get('id'),r.get('page'),r.get('published'),r.get('effective'),r.get('official'),r.get('title'),
                r.get('field'),r.get('quote'),r.get('value'),tuple(r.get('replaces',[]))) for r in rows}
        if len(original)!=len(rows) or shown!=original:return False
    live=set(candidates)-exclusions
    values={candidates[x] for x in live}
    if set(decision['sources'])!=live or len(decision['sources'])!=len(live):return False
    if len(values)!=1 or '' in values:
        return decision['status']=='hold' and decision['value']==''
    return decision['status']=='answer' and decision['value'] in values

class Quiet:
    def span(self,*args,**kwargs):return nullcontext()
    def export(self):return []

def new_trace():
    return Trace() if Trace else Quiet()

def triple(r):
    return {k:r[k] for k in ('status','value','sources')}

def interpret(question,program,day,previous):
    # The model sees a single turn. No user text is stored, echoed or logged.
    q=question.strip()
    if not q or len(q)>220:return 'unknown',0.0,'unknown'
    if re.search(r'@|https?://|(?:\d[ .()+-]*){7,}|(?:\bname is\b|제 이름|연락처는)',q,re.I):
        return 'unknown',0.0,'private'
    if re.search(r'\b(?:tax|taxes|return|bank|school|college|food|rent|other|different|job|passport renewal|payment|payroll|tuition|refund|my bill)\b|세금|세무|장학금|보험|다른 사업|등록금|임대료|취업|병원|은행',q,re.I):
        return 'unknown',0.0,'scope'
    if re.search(r'\b(?:last|next|this)\s+(?:monday|tuesday|wednesday|thursday|friday|saturday|sunday|month|week|year)|다음\s*주|이번\s*주',q,re.I):
        return 'unknown',0.0,'date'
    if re.search(r'\b(?:update|edit|change|replace|correct|renew)\b.{0,48}\b(?:ID|address|name|phone|account)\b|(?:주소|이름|신분증|계정|연락처).{0,12}(?:변경|갱신|바꾸|수정)',q,re.I):
        return 'unknown',0.0,'unknown'
    explicit=[p for p,r in [('meal',r'\bmeal\b|식사|급식'),('repair',r'\brepair\b|수리')] if re.search(r,q,re.I)]
    if any(x!=program for x in explicit):
        return 'unknown',0.0,'scope'
    # Dates have a dedicated selector. Never silently ignore an embedded date.
    if re.search(r'\b(?:jan|dec|nov)[a-z]*\s+\d|\d{1,2}\s*월|\d{1,2}[-/.]\d{1,2}|yesterday|last week|tomorrow|어제|지난주|내일|\bas of\b|\btoday\b|오늘|\b\d{1,2}(?:st|nd|rd|th)\b',q,re.I):
        return 'unknown',0.0,'date'
    if re.fullmatch(r'(?:and (?:then|now)|same question|check again|what about then|다시|그때는)[ ?.!]*',q,re.I):
        if previous in FIELDS:return previous,1.0,'memory'
        return 'unknown',0.0,'unknown'
    label=predict(q)
    return label['field'],round(float(label['confidence']),3),'model'

def run(question, program, day, previous=None, book=NOTICES, tracer=None):
    if program not in PROGRAMS or not iso_day(day): raise ValueError("Invalid voucher or date")
    t=tracer or new_trace()
    rows=[]; steps=[]; confidence=0
    with t.span("agent.run"):
        with t.span("intent.classify"):
            field,confidence,origin=interpret(question,program,day,previous)
        with t.span("plan",{"field":field}):
            steps.append("classify")
            result={'status':'clarify','value':'','sources':[]}
            reason=origin if origin in ('private','scope','date') else 'unknown'
            checked=False
        if field in FIELDS:
            with t.span("retrieve",{"field":field}):
                rows=retrieve(book,program,day,field)
                steps.append("retrieve")
            with t.span("resolve",{"count":len(rows)}):
                active=resolve(rows,day)
                status,value,reason=decide(active)
                result=dict(status=status,value=value,sources=sorted(r['id'] for r in active))
                steps.append("resolve")
            with t.span("verify",{"status":result['status']}):
                checked=verify(book,program,day,field,result,rows)
                if not checked:
                    result=dict(status='hold',value='',sources=[]);reason='mismatch';rows=[]
                steps.append("verify")
            if result['status']=='hold':
                with t.span("human.review",{"count":len(result['sources'])}):
                    steps.append("request_review")
        with t.span("answer",{"status":result['status']}):
            steps.append(result['status'])
    return dict(**result, field=field, program=program,day=day,reason=reason,
                checked=checked, origin=origin, confidence=confidence, model=MODEL,
                rows=rows, steps=steps, trace=t.export(), engine=ENGINE)
