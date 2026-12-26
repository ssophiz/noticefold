"""Fixed, key-aware replays. Only the in-repo exercises can be executed."""
from pathlib import Path
import json
from agent import FIELDS, retrieve, resolve, decide, verify, triple, new_trace, run
from bench import grade, truth, EVAL_ENGINE

EVIDENCE = Path(__file__).resolve().parent / "evidence"
ARCHIVE = "https://www.gov.uk/international-development-funding/evaluating-uk-southern-africa-higher-education-research-partnerships"
DAY = "2026-12-18"

def history():
    """Dates reconstructed from one official update history, at day precision."""
    book = []
    for ident, date, deadline, quote, replaces in (
        ("UK1","2025-12-12","9 Jan 2026","previously 9 January 2026",[]),
        ("UK2","2025-12-29","23 Jan 2026","extended to 11:59pm UK time on 23 January 2026",["UK1"]),
    ):
        # The shared resolver uses a record number in its page slot. Both
        # excerpts are on the same HTML page. No physical page is inferred.
        book.append(dict(id=ident, program="uk", title="FCDO · tender deadline",
                         page=1, published=date, effective=date, official=True,
                         claims=[dict(field="deadline",quote=quote,value=deadline,replaces=replaces)]))
    samples = []
    for day, expected_date, refs in (("2025-12-11","",[]),("2025-12-28","9 Jan 2026",["UK1"]),
                                     ("2025-12-29","23 Jan 2026",["UK2"])):
        rows = retrieve(book,"uk",day,"deadline")
        status, value, reason = decide(resolve(rows,day))
        answer = dict(status=status,value=value,sources=[r["id"] for r in rows if r["state"]=="active"])
        checked = verify(book,"uk",day,"deadline",answer,rows)
        key = dict(status="answer" if expected_date else "hold",value=expected_date,sources=refs)
        mark = grade(answer,key)
        if not checked or not mark['passed']:
            raise ValueError("Archival date or source mismatch")
        samples.append(dict(day=day,**answer,rows=rows,verified=checked,eval=mark))
    return dict(url=ARCHIVE,days=samples)

def read(name):
    return json.loads((EVIDENCE / name).read_text(encoding="utf-8"))

def replay(row):
    """Evaluate against the question writer's intent, including refusals."""
    field = row['field']
    if field not in (*FIELDS,"unknown"): raise ValueError("Invalid reference")
    target = truth("repair",field,DAY) or dict(status="clarify",value="",sources=[])
    t = new_trace()
    with t.span("step"):
        r = run(row["q"],"repair",DAY,tracer=t)
        with t.span("evaluate",dict(status=r["status"])):
            checks = grade(triple(r),target)
        passed = r["field"] == field and checks["passed"]
        with t.span("guard",dict(field=r["field"],passed=passed)):
            pass
    return dict(**row,observed=r["field"],answer=triple(r),expected=target,passes=passed,
                grade=checks,trace=t.export())

def batch(name):
    rows=read(name)
    checks=[replay(row) for row in rows]
    mismatch=[{k:v for k,v in row.items() if k!='trace'} for row in checks if not row['passes']]
    return dict(total=len(rows),passed=len(rows)-len(mismatch),misses=mismatch,
                by_language={lang:[sum(x['passes'] for x in checks if x['lang']==lang),
                                    sum(x['lang']==lang for x in checks)] for lang in ('en','ko')})

def audit():
    if grade is None: raise RuntimeError("Future AGI SDK required")
    old=read("before-40.json")
    examples=read("review-40.json")
    if len(old)!=40 or [{k:r[k] for k in ('q','lang','field')} for r in old] != examples:
        raise ValueError("Replay set and captured inputs differ")
    index=next(i for i,r in enumerate(old) if r['field']=='proof' and r['observed']=='channel')
    previous=old[index]
    current=replay(examples[index])
    # Re-evaluate the prior result under both grading methods, against the
    # original captured output. We do not fabricate a new trace for this step.
    first=grade(previous["answer"],truth("repair",previous["observed"],DAY))
    last=grade(previous["answer"],current["expected"])
    if previous['expected'] != current['expected'] or last!=previous['grade']:
        raise ValueError("The reference changed")
    return dict(previous=previous,current=current,before=sum(x['passes'] for x in old),
                field_grade=first,marked=last,engine=EVAL_ENGINE,archive=history(),
                revisited=batch("review-40.json"),fresh=batch("fresh-32.json"))

if __name__=="__main__":
    result=audit()
    print(json.dumps(result,ensure_ascii=False,indent=2))
