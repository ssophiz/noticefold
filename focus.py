"""Conservative pre-retrieval triage for the interactive desk.

Treat a separate introductory statement as context. Never discard a whole
question, a program mismatch, a date in the request or a privacy stop to do so.
The three fields in the register are the ONLY options this desk supports.
"""
import re
import unicodedata
import intake
from agent import interpret,FIELDS
from intent import _OTHER,_clean

MODEL="Noticefold EN/KO · question focus 2 · TF-IDF v1.1 fallback"
_OUTSIDE=re.compile(
    r"\b(?:retention|retain(?:ed|s)?|keep(?:s|ing)?|destroy|delete|stored?|"
    r"appeals?|rejection|declined|complaints?|accepted yet|decide[sd]?|"
    r"receive[ds]?|got (?:the|my|our|your)|arrive[sd]?|sent yet|confirmation|check if|eligib\w*|"
    r"qualif\w*|advertising|charged?|opening date|start date|amount|worth|cost|"
    r"phone|refund\w*|reimburse\w*|expir\w*|cancel\w*|withdraw\w*|"
    r"who can|how much|who is|use (?:the|my|this) voucher|cover(?:ed|s)?)\b|"
    r"반려|거절|이의|보관|파기|삭제|받았|도착|접수\s*(?:확인|됐|되었|여부)|확인해|조회|"
    r"취소|연장\s*신청|재신청|지급|쓸\s*수|사용\s*(?:기한|기간|처|가능)|시작|언제부터|"
    r"사용하|대상|자격|지원\s*금액|얼마|전화|환불|연락처|보조금이|지원\s*받|몇\s*살|나이"
)
_TIME=re.compile(r"\b(?:deadlines?|due|until|latest|cut[ -]?off|last (?:date|time|day)|"
                 r"final (?:date|time|day)|how late|too late|when|what (?:time|date)|"
                 r"by what (?:time|date)|how long|clos(?:e[sd]?|ing))\b|"
                 r"마감|마지막\s*날|마치|기한|시한|언제|몇\s*시|며칠까지|접수\s*기간|신청\s*기간|끝나")
_FILING=re.compile(r"\b(?:forms?|submit\w*|submission\w*|fil(?:e|ing)|appl(?:y|ying|ication)s?|"
                   r"registration|turn in|hand in|send|drop off|deadline|cut[ -]?off|closing date)\b|"
                   r"제출|접수|신청|마감|내야|보내|등록|시한|기한|서류")
_PLACE=re.compile(r"\b(?:where|address for (?:filing|submitting|sending)|how (?:do|can|should) (?:i|we) (?:send|apply|file|submit)|"
                  r"(?:which|what) (?:office|address|website|channel|desk|site|portal)|"
                  r"portal|online|by (?:e-?mail|post)|in person|in-person|walk[ -]?in|"
                  r"at (?:the |an? )?(?:\w+ )?(?:desk|counter)|(?:hand|give|deliver|take|drop off) .{0,40}to|"
                  r"right place|website|link|drop box)\b|"
                  r"어디|어느\s*(?:곳|창구|쪽|포털|사이트)|포털|사이트|온라인|인터넷|방문|링크|"
                  r"(?:신청|접수|제출)(?:하는)?\s*(?:법|방법)|어떻게\s*(?:접수|제출|신청)|접수처|제출처|우편|이메일")
_PAPER=re.compile(r"\b(?:documents?|paperwork|letters?|proof|documentation|passport|lease|"
                  r"bills?|deeds?|id|identification|scans?|evidence|certificate|statement|receipt|"
                  r"estimate|quote|invoice|tenancy|attachment|supporting (?:material|files?|documents?)|"
                  r"verify|prove|show where|show that|checklist|photo)\b|"
                  r"서류|증빙|신분증|여권|사본|고지서|영수증|증명|제출물|등본|첨부|준비물|뭘|사진|자료")
_ASK_ITEM=re.compile(r"\b(?:(?:what|which) (?:supporting |one )?(?:papers?|files?|documents?|proof|records?|evidence|paperwork|attachments?)|"
                     r"what (?:should|can|must|do) (?:i|we) (?:provide|need|include|submit|show|attach|upload|send|use|bring)|"
                     r"do (?:i|we) need|include|checklist|enough|instead of|required|accepted as|will .+ do|would .+ work)\b|"
                     r"(?:어떤|무슨)\s*(?:서류|자료|증빙)|준비물|증명하려|뭘|무엇을|필요|첨부해야")
_MULTIPLE=re.compile(r"\b(?:and|also|plus|as well as)\s+(?:by |at )?(?:what|where|which|how|when|do (?:i|we)|can (?:i|we)|should (?:i|we)|is (?:my|a|the))\b|"
                     r"[,;/&+]|\b(?:and|also|plus)\b|그리고|또한|[랑와과]\s+|[고며]\s+|\s및\s")
_FILING_CLOSE=re.compile(r"when (?:i|we) (?:apply|submit|register)|신청할\s*때|접수할\s*때")
_INTERROGATIVE=re.compile(r"^(?:when|where|what|which|can|could|is|are|how|do|does|would|should|may|must)\b")

def focused(text):
    # Only the final sentence may be the request, and only after clear statements.
    chunks=[x.strip() for x in re.split(r"[.!]\s+|,\s*but\s+",text) if x.strip()]
    if len(chunks)>1 and all("?" not in x and not _INTERROGATIVE.search(x) and
                             not re.search("까요|나요|습니까|알려|어디|언제|뭐|무엇",x) for x in chunks[:-1]):
        return chunks[-1]
    return text

def flags(s):
    s=_FILING_CLOSE.sub(" ",s)
    s=re.sub(r"proof of (?:my )?address|show where (?:i|we) live","proof",s)
    return frozenset(k for k,rg in (('deadline',_TIME),('channel',_PLACE),('proof',_PAPER)) if rg.search(s))

def classify(question,program,day,previous=None):
    field,score,origin=interpret(question,program,day,previous)
    if origin in {"private","date","scope","memory","unknown"}:
        return field,score,origin
    text=" ".join(unicodedata.normalize("NFKC",question).casefold().split())
    s=focused(text)
    # Apply all scope checks again after extracting the question.
    if s!=text:
        field,score,origin=interpret(s,program,day,None)
        if origin!="model":
            return field,score,origin
    if intake._OUTCOME.search(s) or re.search(r"\bdecide[sd]?\b|결정\s*(?:나|되|일)",s):
        return 'unknown',0.0,'outcome'
    if _OUTSIDE.search(s) or _OTHER.search(_clean(s)):
        return 'unknown',0.0,'outside'
    sections=[flags(p) for p in _MULTIPLE.split(s) if p.strip()]
    parts=[v for v in sections if v]
    if s.count('?')>1 or intake._MIXED.search(s) or (len(parts)>1 and not frozenset.intersection(*parts)):
        return 'unknown',0.0,'unknown'
    hints=flags(s)
    # Prefer unambiguous direct questions. A location mentioned as background
    # does not by itself determine an applicant's question.
    if "deadline" in hints and _FILING.search(s):
        if _ASK_ITEM.search(s) and "proof" in hints and not re.search(r"\b(?:when|by what (?:time|date))\b|언제|몇\s*시",s):
            return 'unknown',0.0,'unknown'
        return 'deadline',0.0,'filing cue'
    if "proof" in hints and _ASK_ITEM.search(s) and 'deadline' not in hints:
        return 'proof',0.0,'document cue'
    if "channel" in hints and "deadline" not in hints and (_FILING.search(s) or re.search(r"\b(?:where|portal|desk|counter|website)\b|어디|우편|방문|포털|창구",s)):
        return 'channel',0.0,'channel cue'
    if hints=={'proof'} and re.search(r"\b(?:letter|bill|passport|tenancy|proof|residence|documents?|lease|identification|evidence|paperwork|checklist|photocopy)\b|서류|증빙|사본|고지서|등본",s):
        return 'proof',0.0,'document cue'
    if field in FIELDS:
        return field,score,origin
    return intake.classify(s,program,day,previous)

def prompt(payload):
    program,day=intake.validate(payload)
    question=payload.get("question")
    prev=payload.get("previous")
    if not isinstance(question,str) or not question.strip() or len(question)>220:
        raise ValueError
    if prev is not None and (not isinstance(prev,str) or prev not in FIELDS):
        raise ValueError
    t=intake.new_trace()
    with t.span("step"):
        with t.span("intent.classify"):
            field,score,origin=classify(question,program,day,prev)
        with t.span("guard",{"field":field,"passed":field in FIELDS}):
            reason=origin if origin in {"scope","date","private","outcome","outside"} else "unknown"
    return dict(field=field,program=program,day=day,origin=origin,model=MODEL,
                confidence=score,trace=t.export(),engine=intake.ENGINE,
                status="confirm" if field in FIELDS else "clarify",
                reason="topic" if field in FIELDS else reason)
