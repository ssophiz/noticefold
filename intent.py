"""Small EN/KO intent router for questions about a voucher application.

The synthetic training set lives in this file. Training runs once at import.
No question, document or identifier is retained. The score measures similarity
and separation on this tiny corpus. It is not a probability of correctness.
"""
from __future__ import annotations

import math
import re
import unicodedata
from collections import Counter

MODEL = "Noticefold EN/KO char TF-IDF 3-neighbor + abstention v1.1"

# One line per class, one synthetic training example per slash-delimited phrase.
_EXAMPLES = {
    "deadline": """
        deadline / application deadline / what time is the deadline
        how long can we apply / when is the last day to submit / until when
        when will applications close / closing date / closing time / when can I apply
        what is the cut off / cutoff time / when is it due / due date / how late can I submit
        has the deadline changed / is the application period extended / final day to register
        when does registration end / is it too late to apply / last date for applications
        마감 / 신청 마감일 / 몇 시에 마감해요 / 접수 기한 / 신청 기한이 어떻게 되나요
        언제 끝나나요 / 신청 기간 / 접수 기간은 언제까지 / 언제 닫히나요 / 신청은 언제
        며칠까지 신청할 수 있나요 / 마지막 날 / 제출 시한 / 기한이 연장됐나요 / 신청 마감 시간
    """,
    "channel": """
        where to apply / application channel / how do I submit an application / where can I send it
        how can we file / where should I submit my form / which portal / which website do I use
        what is the web address / what is the application link / where can I register
        which office takes applications / can we submit in person / is there an online form
        mailing address for submissions / what address accepts the paperwork
        can I apply by mail / is email accepted / which site handles uploads
        where should I upload proof / do I send this by post / which inbox takes applications
        신청 방법 / 접수처 / 신청 사이트 / 어느 포털로 접수해요 / 어디에서 신청하나요
        어떻게 접수하나요 / 어디로 제출할까요 / 서류 어디로 보내요 / 어디에 올려야 해요
        어디서 신청할 수 있어요 / 신청 링크 / 온라인 접수 / 방문 접수 / 우편으로 보내도 되나요
        이메일로 접수할 수 있나요 / 접수 주소 / 어떻게 제출해요 / 신청 경로 / 제출처
    """,
    "proof": """
        what proof is required / list of documents / required documents / proof of residence
        what proof of address is necessary / will they ask for proof of identity / 거주지 증빙 서류
        which papers should I include / what do I need to bring / what evidence must I provide
        what should I attach / what should I upload / do I need a scan of my ID
        is identification needed / is a copy of my ID necessary / do you need a photo
        what attachment do I need / which document is needed / is proof of income required
        what must I provide / supporting files / do I need a receipt / do I need identification
        제출 서류 / 필요한 서류는 무엇인가요 / 증빙 / 증명서 / 준비물 / 서류 목록
        어떤 서류를 첨부하나요 / 무슨 자료가 필요해요 / 첨부 파일 / 무엇을 내야 해요
        신분증이 필요한가요 / 신분증 사본 / 사진이 꼭 있어야 하나요 / 뭘 제출하죠
        뭘 준비해요 / 어떤 증빙이 있어야 하나요 / 등본도 필요한가요 / 필요 서류
    """,
    "unknown": """
        when do vouchers arrive / what is the amount / who is eligible / what is the opening date
        how much will I receive / when do payments start / when can I use my voucher
        when are results announced / how do I check the status / where do I spend it
        can I get a refund / how do I change my details / what is the phone number
        where is my voucher / who can apply / how do I cancel / what is the weather
        지원 대상 / 지원 금액 / 자격 조건 / 사용처 / 지급일 / 결과 발표 / 신청을 취소할 수 있나요
        사용 기한 / 언제 입금되나요 / 당첨 확인 / 언제부터 접수하나요 / 얼마를 받나요 / 연락처
    """,
}

# Scoping rules reject unsupported questions even if their wording is close to
# a training phrase. In particular, a payment date is not a filing deadline.
_OTHER = re.compile(
    r"\b(eligible|eligibility|qualify|weather|refunds?|payments?|paid|results?|"
    r"fees?|costs?|amounts?|balances?|status|spend|redeem|cancel|password|"
    r"opening|open|starts?|expiry|expire[sd]?|winners?|extensions? policy|"
    r"bus|train|passport office|flight|library|store|bank|restaurant|concert|holiday|"
    r"renew|renewal|movie|rent|dinner|withdraw|unsubscribe)\b|"
    r"how much|who can|phone number|change my|customer service|where is my|"
    r"지원\s*대상|자격|금액|비용|연령|몇\s*살|누가|발표|선정|결과|환불|취소|사용처|"
    r"사용\s*기한|입금|지급|연락처|전화번호|비밀번호|언제부터|시작|날씨|얼마|"
    r"영화|광고|지하철|버스|식당|병원|도서관|콘서트|영업|우체국\s*위치"
)
_TIME = re.compile(
    r"\b(when|deadlines?|cutoff|cut off|due|clos(?:e[sd]?|ing)|last day|last date|"
    r"final day|until|how late|too late|what time|how long)\b|"
    r"마감|기한|언제|기간|며칠까지|시한|마지막 날|몇\s*시|끝나"
)
_ROUTE = re.compile(
    r"\b(where|portals?|site|website|channel|address|inbox|link|mail|online|email|"
    r"in person|by post|which office|how (?:can|do|should) (?:i|we) (?:apply|send|submit|file))\b|"
    r"어디|어느 곳|포털|링크|접수처|신청처|제출처|경로|이메일|주소|우편|방문|사이트|온라인|"
    r"(?:신청|접수|제출)\s*방법|어떻게\s*(?:접수|제출|신청)|(?:어느|어떤|무슨)\s*창구"
)
_ITEM = re.compile(
    r"\b(documents?|papers?|proof|evidence|identification|id|photo|attachments?|receipt|"
    r"certificate|supporting files|what (?:do i need|must i|should i|to attach|to upload|"
    r"do i (?:upload|attach|bring|send|submit)))\b|"
    r"증빙|서류|등본|첨부|자료|신분증|증명서|사본|준비물|뭘|무엇[을이]|사진"
)
_SCOPE = re.compile(
    r"\b(applications?|applying|apply|filing|file|submit|submitting|submissions?|register|registration|"
    r"deadline[s]?|cutoff|cut off|due|clos(?:e[sd]?|ing)|last day|last date|final day|"
    r"send|attach|upload|bring|portals?|site|website|channel|online|email|mail|"
    r"proof|identification|id|photo|receipts?|certificates?|evidence|documents?|papers?|paperwork|"
    r"attachments?|what do i need|what must i provide|too late)\b|"
    r"신청|제출|접수|올려|보내|내야|마감|기한|시한|며칠까지|언제까지|"
    r"포털|링크|사이트|이메일|우편|온라인|증빙|서류|등본|첨부|자료|신분증|증명서|사본|준비물|사진"
)
_EXPLICIT_PROOF = re.compile(r"\b(?:what|which) (?:documents?|papers?|proof|attachments?)\b|(?:어떤|무슨)\s*(?:서류|증빙|자료)")
_SEPARATE = re.compile(r"\b(?:and|or|also|plus)\b|[?&,;/+]|그리고|또한|하고\s|이나\s|랑\s|도\s+알려|[과와고며]\s+|\s및\s")


def _clean(s: str) -> str:
    return " ".join(re.findall(r"[a-z가-힣]+", unicodedata.normalize("NFKC", s).casefold()))


def _features(s: str) -> Counter:
    # Single words and within-word substrings support text without a tokenizer.
    terms = Counter()
    for w in s.split():
        if len(w) == 1 and w.isascii():
            continue
        terms["=" + w] += 1
        padded = "^" + w + "$"
        for n in (2, 3, 4):
            terms.update(padded[i:i+n] for i in range(len(padded) - n + 1))
    return terms


def _vector(features: Counter, idf: dict) -> dict:
    weighted = {t: (1 + math.log(n)) * idf[t] for t, n in features.items() if t in idf}
    norm = math.sqrt(sum(w*w for w in weighted.values())) or 1.0
    return {t: w / norm for t, w in weighted.items()}


def _fit():
    rows = [(label, _features(_clean(phrase))) for label, text in _EXAMPLES.items()
            for line in text.splitlines() for phrase in line.split("/") if phrase.strip()]
    counts = Counter(t for _, features in rows for t in features)
    idf = {t: 1 + math.log((1 + len(rows))/(1 + n)) for t, n in counts.items()}
    return idf, [(label, _vector(f, idf)) for label, f in rows]


_IDF, _ROWS = _fit()


def _signals(s: str) -> set:
    # Residential address in a proof request is not a submission destination.
    s = re.sub(r"\b(?:proof|evidence|verification) of (?:my |your |current |residential )*address\b", "proof", s)
    s = re.sub(r"주소(?:지)?\s*(?:증명|증빙)", "증빙", s)
    s = re.sub(r"\bwhen (?:i|we) (?:apply|submit|register)\b", "", s)
    # A filing mode in the subordinate clause need not be the thing asked for.
    # Keep an explicit second question intact so the caller can abstain.
    focused = re.match(r"^(?:what|which) (?:supporting )?(?:papers|documents|paperwork|files|records|attachments|proof)\b", s)
    if focused and re.search(r"\b(?:bring|provide|needed|required|supply|attach(?:ed)?|upload|submit|include)\b",s):
        if not _TIME.search(s) and not re.search(r"\b(?:where|which office|which portal|which site|what address|what channel|how)\b",s):
            return {"proof"}
    return {name for name, pattern in (("deadline", _TIME), ("channel", _ROUTE), ("proof", _ITEM))
            if pattern.search(s)}


def predict(text: str) -> dict:
    """Route a single question, abstaining if evidence is weak or conflicting."""
    abstain = {"field": "unknown", "confidence": 0.0}
    if not isinstance(text, str) or not text or len(text) > 1500:
        return abstain
    normalized = unicodedata.normalize("NFKC", text).casefold()
    clean = _clean(normalized)
    hints = _signals(clean)
    if not hints or _OTHER.search(clean) or not _SCOPE.search(clean):
        return abstain
    parts = [_signals(_clean(part)) for part in _SEPARATE.split(normalized)]
    if len(set.union(*parts)) > 1 and sum(bool(x) for x in parts) > 1:
        return abstain
    # "Where do I upload my documents?" and "When is proof due?" each ask
    # one question. A noun in the object position is not an extra request.
    if len(hints) > 1 and ({"channel", "deadline"} <= hints or _EXPLICIT_PROOF.search(clean)):
        return abstain
    if len(hints) > 1:
        hints.discard("proof")
    feature_text = re.sub(r"\bvouchers?\b", "", clean)
    if "proof" in hints:
        feature_text = re.sub(r"\b(?:paperwork|records)\b", "documents", feature_text)
    if "channel" in hints:
        feature_text = re.sub(r"(?:어느|어떤|무슨)\s*창구", "어디", feature_text)
    vec = _vector(_features(feature_text), _IDF)
    if not vec:
        return abstain
    groups = {label: [] for label in _EXAMPLES}
    for label, row in _ROWS:
        similarity = sum(v * vec.get(k, 0.0) for k, v in row.items())
        groups[label].append(similarity)
    scores = {}
    for label, values in groups.items():
        a, b, c = sorted(values, reverse=True)[:3]
        scores[label] = 0.60*a + 0.25*b + 0.15*c
    field = next(iter(hints))
    # The intent grammar supplies a prior. Require non-trivial agreement with
    # the training corpus and avoid overriding a strong out-of-scope neighbor.
    strength = scores[field]
    if strength < 0.10 or scores["unknown"] > strength + 0.12:
        return abstain
    gap = strength - max(v for k,v in scores.items() if k != field)
    score = max(0.0, min(1.0, 0.35 + 0.7*strength + 0.25*gap))
    return {"field": field, "confidence": round(score, 3)} if score >= 0.36 else abstain
