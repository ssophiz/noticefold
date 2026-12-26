"""Interactive desk only. Triage first, then look up an explicitly chosen topic.

No question or lookup queue persists between the two HTTP requests. This is a
workflow safeguard, not access control. The public fictional ledger is readable.
"""
import re
import unicodedata

from agent import FIELDS, PROGRAMS, new_trace, interpret, iso_day, ENGINE, MODEL
from intent import predict

# Detect the event the reader is waiting for, irrespective of how the question
# starts. Dates for a response, a review or a payment do not exist in this file.
_OUTCOME = re.compile(
    r"\b(?:decisions?|approval|approved|approve|rejected|denied|accepted yet|"
    r"responses?|reply|replies|replying|hear (?:back|from|whether|if|about)|"
    r"find out|notifications?|notif(?:y|ied)|respond|answered|confirmation|"
    r"wait(?:ing)?|outcome|pending|processed|processing|turnaround|announc\w*|"
    r"get back to|track(?:ing)?|under review|reviewed|selected|successful|"
    r"results?|status|payments?|paid|disburse\w*|awarded|check on|"
    r"know (?:if|whether)|receiv(?:ed|e) (?:an? |the |my )?(?:answer|reply|decision|voucher))\b|"
    r"선정|통보|통지|발표|결과|회신|답변|연락이|답장|심사|승인|처리\s*(?:상태|기간|결과|현황)|"
    r"당첨|진행\s*(?:상황|상태)|합격|탈락|입금|지급|지원금이|언제\s*나오"
)
# Normalize common filing synonyms before using the original trained vocabulary.
# Keep conjunctions, negations and question breaks for the existing mixed-intent check.
_ALIASES = (
    (r"\b(?:cut[\s-]?off|last (?:possible |permissible )?(?:moment|minute|time|date)|final date)\b", "deadline"),
    (r"\b(?:latest|last) (?:i|we|you) can (?:file|apply|submit|send)\b", "deadline to apply"),
    (r"\b(?:stop|stops) (?:taking|accepting|receiving)\b", "close for"),
    (r"\b(?:turn|hand|drop) (?:it |them )?in\b|\blodge\b", "submit"),
    (r"\b(?:filled out |completed |signed )?forms?\b", "application"),
    (r"\b(?:paperwork|supporting (?:material|records|information|files|items)|documentation|attachments?|records)\b", "documents"),
    (r"\b(?:verif(?:y|ication)|demonstrate|prove|show that)\b", "proof"),
    (r"\b(?:deliveries|post office box|postal address)\b", "mail address"),
    (r"\b(?:walk[- ]in|in[- ]person|on[- ]site)\b", "in person"),
    (r"\b(?:digitally|electronically|over the internet|on the web)\b", "online"),
    (r"\b(?:e-mail)\b", "email"),
    (r"\b(?:quote|estimate|invoice|deed|tenancy letter|lease|utility bill)\b", "document"),
    (r"(신청|접수|제출)(?:하는|할 수 있는)\s*(?:방법|방식|경로)", r"\1 방법"),
    (r"직접\s*가야", "방문 접수해야"),
    (r"인터넷으로", "온라인으로"),
    (r"(?:접수|신청)\s*마치는", "신청 마감"),
)
# A filing deadline and a document name can refer to two separate requests.
_MIXED = re.compile(
    r"\b(?:when|where|what|which|how)\b.{0,100}\b(?:and|plus|also|or)\s+"
    r"(?:by )?(?:when|where|how|what|which)\b|"
    r"\b(?:deadline|cut[- ]?off|closing (?:date|time))\s+(?:and|plus)\s+(?:the )?"
    r"(?:list|documents?|proof|channel|location|site|portal|paperwork)\b"
)

def validate(payload):
    if not isinstance(payload,dict):
        raise ValueError
    program,day=payload.get("program"),payload.get("day")
    if not isinstance(program,str) or program not in PROGRAMS or not iso_day(day):
        raise ValueError
    return program,day

def classify(question,program,day,previous=None):
    """Return a proposed topic only. Never resolve or retrieve notices here."""
    field,score,origin=interpret(question,program,day,previous)
    if origin in {"private","date","scope","memory"}:
        return field,score,origin
    text=" ".join(unicodedata.normalize("NFKC",question).casefold().split())
    if _OUTCOME.search(text):
        return "unknown",0.0,"outcome"
    if _MIXED.search(text):
        return "unknown",0.0,"unknown"
    if field=="unknown" and origin=="model":
        revised=text
        for pattern,replacement in _ALIASES:
            revised=re.sub(pattern,replacement,revised)
        if revised != text:
            label=predict(revised)
            if label["field"] in FIELDS:
                return label["field"],label["confidence"],"normalized"
    return field,score,origin

def intake(payload):
    program,day=validate(payload)
    question=payload.get("question")
    prev=payload.get("previous")
    if not isinstance(question,str) or not question.strip() or len(question)>220:
        raise ValueError
    if prev is not None and (not isinstance(prev,str) or prev not in FIELDS):
        raise ValueError
    t=new_trace()
    with t.span("step"):
        with t.span("intent.classify"):
            field,score,origin=classify(question,program,day,prev)
        with t.span("guard",{"field":field,"passed":field in FIELDS}):
            reason = origin if origin in {"scope","date","private","outcome"} else "unknown"
    return dict(field=field,program=program,day=day,origin=origin,model=MODEL,
                confidence=score,trace=t.export(),engine=ENGINE,
                status="confirm" if field in FIELDS else "clarify",
                reason="topic" if field in FIELDS else reason)

def chosen(payload):
    """The second request carries a topic identifier, program and date only."""
    program,day=validate(payload)
    field=payload.get("field")
    if set(payload)!={"program","day","field"} or not isinstance(field,str) or field not in FIELDS:
        raise ValueError
    return dict(question="Same question",program=program,day=day,previous=field)
