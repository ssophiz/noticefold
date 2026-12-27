"""Scope-aware topic proposal for the fictional notice desk.

This layer inspects only the question, never the ledger or evaluation data.
Narrow claims that cannot be established by the three filing fields stop here.
"""
import re
import unicodedata

import focus
import intake
from agent import FIELDS, interpret

MODEL = "Noticefold EN/KO · scope review 3 · TF-IDF v1.1 fallback"

# The register can name a channel or a document. It has no technical manual,
# help desk, discretion over late applications, or access to applicant records.
_LIMITS = {
    "technical": re.compile(
        r"\b(?:mb|kb|gb|megabytes?|kilobytes?|file\s*(?:size|type|extension|format|limit)|"
        r"formats?|resolution|dpi|size|pixels?|jpeg|png|jpg|pdfs?|upload limit|maximum upload|"
        r"passwords?|sign[ -]?in|log[ -]?in|accounts?|browser|app crashes|broken|error|"
        r"offline access|won.t load|can.t (?:upload|access|log)|not working)\b|"
        r"\d\s*(?:mb|kb|gb)\b|용량|메가|킬로바이트|확장자|해상도|파일\s*(?:형식|종류|크기|제한)|"
        r"파일로|형식|로그인|비밀번호|비번|먹통|오류|접속이|안\s*열|튕겨|업로드가?\s*안"
    ),
    "exception": re.compile(
        r"\b(?:exceptions?|waiv\w*|grace period|exempt\w*|special permission|"
        r"miss(?:ed|ing)?\s+(?:the\s+)?(?:dead\w*|cutoff|cut-off|closing)|"
        r"(?:file|apply|submit|accept|a day|hours?|days?) (?:it )?late|"
        r"after (?:closing|the (?:cutoff|deadline))|late (?:entry|applications?|submissions?|filing)|"
        r"(?:get|give me|request|ask for|grant)\s+(?:an? )?(?:extension|extra time)|"
        r"someone else|another person|proxy|on my behalf|on behalf of|guardian)\b|"
        r"예외|추가\s*(?:기회|시간|접수)|늦(?:게|었|어도|더라도)|지각|기한\s*후|마감\s*(?:후|뒤)|"
        r"(?:마감|기한|하루).{0,8}(?:지나|지났|넘기|넘었|놓쳤)|유예|대리|본인\s*대신|"
        r"연장.{0,6}(?:되나요|될까|가능|해\s*주|부탁|요청)"
    ),
    "outside": re.compile(
        r"\b(?:appointment|book a|office hours|business hours|opening hours|weekends?|"
        r"how many|how often|how soon|who (?:may|can)|income|value of|funding|"
        r"translation|notari\w*|certified|postage|mailing costs?|delivery time|"
        r"copies|originals?|signature|signatures|print out|download|template|"
        r"redact\w*|mask\w*|edit|resubmit|revise|reschedule|replace my|lost|"
        r"save a draft|handed in|reference number|receipt number)\b|"
        r"예약|운영\s*시간|몇\s*장|몇\s*부|몇\s*번|주말|공증|인증|번역|발급|유효\s*기간|"
        r"원본|서명|도장|재발급|출력|양식.{0,8}(?:받|다운)|가려|가리|지워|"
        r"수정|재제출|분실|잃어|접수\s*번호|대상자|소득|잔액"
    ),
    "outcome": re.compile(
        r"\b(?:claim status|did .{0,25} get|was .{0,30} accepted|went through|go through|"
        r"will (?:i|we) get (?:it|the voucher|a voucher)|am i getting|did it work|"
        r"get back|how long (?:does|will) (?:it|this) take|awards?|issue[ds]?|sent a voucher)\b|"
        r"바우처.{0,9}(?:나오|나왔|받을|받게)|접수.{0,5}(?:완료|됐|되었|됐는|된\s*건)|"
        r"신청.{0,5}(?:상태|됐|완료)|도착|잘\s*들어|처리됐|언제쯤\s*받"
    ),
}

_EVIDENCE = re.compile(
    r"\b(?:documents?|attachments?|paperwork|checklists?|certificates?|proof|evidence|letters?|"
    r"passports?|leases?|bills?|receipts?|tenancy|deeds?|records?|supporting (?:material|files?))\b|"
    r"확인서|증빙|서류|등본|여권|임대차|고지서|계약서|증명서|청구서|신분증|첨부|준비물|사본|뭘|무엇을"
)
_ASK_PROOF = re.compile(
    r"\b(?:(?:what|which) (?:else |supporting )?(?:documents?|papers?|proof|evidence|files?|attachments?)|"
    r"(?:do|would|will) (?:i|we) (?:also |really |actually )?need|"
    r"what (?:do|can|should|must) (?:i|we) (?:bring|attach|include|have ready|supply|upload|show|prepare)|"
    r"can i use|will .+ (?:do|count|work|suffice)|instead of|enough|substitute|mandatory|compulsory|"
    r"should (?:i|we) include|(?:list|checklist) (?:say|ask)|must (?:i|we) attach)\b|"
    r"(?:어떤|무슨|어느|뭔)\s*.{0,8}(?:서류|확인서|증빙|증명서|자료|준비물)|"
    r"뭘|뭐가|무엇을|뭐를|필요|갖춰|대신.{0,12}(?:내|제출|올려)|준비해|대체|도\s*되|면\s*되"
)
_WHEN = re.compile(
    r"\b(?:when (?:must|do|can|should|is|are|does)|how (?:much )?(?:longer|long) .{0,28}(?:file|apply|send|submit)|"
    r"what (?:date|time)|until when|by when|how late|last (?:chance|day|minute)|"
    r"deadline|cut[ -]?off|due date|closing (?:date|time)|stop (?:taking|accepting))\b|"
    r"언제까지|언제쯤|몇\s*시|마감일|며칠|마지막\s*날|기한이|시한이|접수\s*종료"
)
_WHERE = re.compile(
    r"\b(?:where|how (?:can|do|should) (?:we|i) (?:apply|send|file|submit)|which (?:site|portal|desk)|"
    r"who (?:takes|accepts)|where to (?:send|submit))\b|어디|어느\s*(?:창구|포털|곳)|(?:신청|제출|접수)처"
)
_ROUTE = re.compile(
    r"\b(?:in person|counter|by hand|desk|walk in|mail|email|e-mail|post|online|portal|drop off|website|"
    r"sealed envelope|letterbox|link to apply)\b|창구|봉투|직접\s*(?:가|내|방문)|밀봉|방문|접수처|우편|이메일|포털|온라인|사이트"
)
_COORD = re.compile(
    r"\b(?:and|plus|as well as|also)\b|[?？].+\S|그리고|아울러|(?:이랑|하고|고서|및|도)\s+|"
    r"(?:언제|어디).{0,20}(?:어디|언제|무슨|어떤)|(?:마감|기한|언제).{0,14}(?:랑|과|와)\s*"
)
_DUAL = re.compile(
    r"\b(?:where and when|when and where|when and how|how and when|where and what|what and where)\b|"
    r"언제.{0,9}어디|어디.{0,9}언제|기한.{0,9}접수처|접수처.{0,9}기한"
)

def classify(question, program, day, previous=None):
    text = " ".join(unicodedata.normalize("NFKC", question).casefold().split())
    # Do not discard the original gate when normalising Unicode or shortening context.
    for raw in (question, text):
        result = interpret(raw, program, day, previous)
        if result[2] != "model":
            return result
    if text.count("?") > 1 or intake._MIXED.search(text) or _DUAL.search(text):
        return "unknown", 0., "multiple"
    request = focus.focused(text)
    for reason, pattern in _LIMITS.items():
        if pattern.search(request):
            return "unknown", 0., reason
    if intake._OUTCOME.search(request):
        return "unknown", 0., "outcome"

    # Here "how much longer to file" concerns time, not the amount of an award.
    request = re.sub(r"\bhow much longer(?= .{0,30}\b(?:apply|file|submit|send)\b)", "how long", request)
    if focus._OUTSIDE.search(request) or focus._OTHER.search(focus._clean(request)):
        return "unknown", 0., "outside"

    # A field mentioned in a statement may inform a short follow-up. Only
    # borrow nouns from context, never a date, decision or a second task.
    # A connective can separate two jobs, but "the closing date is fine"
    # is background. Remove only an explicit statement of that form.
    request = re.sub(r"^(?:기한|마감일?|마감\s*시간|신청\s*기간)(?:은|는|이)?\s*"
                     r"(?:괜찮은데|아는데|알겠는데|알고\s*있는데|문제없는데)\s*[,，]?\s+", "", request)
    request = re.sub(r"\b(?:show|prove|verify) where (?:i|we) live\b", "show proof of residence", request)
    when = bool(_WHEN.search(request))
    where = bool(_WHERE.search(request))
    item = bool(_ASK_PROOF.search(request)) and bool(_EVIDENCE.search(text))
    if _COORD.search(request) and (sum([when, where, item]) > 1 or
            (when and _ROUTE.search(request) and
             re.search(r"\b(?:and|plus)\s+(?:what|which|where|when|can|should|how)\b", request)) or
            (when and _EVIDENCE.search(request) and re.search(
            r"and .{0,14}(?:paper|document|proof)|(?:랑|와|과|및)\s*(?:신청\s*)?(?:서류|증빙)", request))):
        return "unknown", 0., "multiple"

    # Explicit objects and question words outrank incidental context: a
    # portal mentioned in a question about certificates is not the request.
    if item and not where and not re.search(r"\b(?:when|what time|by when)\b|언제|몇\s*시", request):
        return "proof", 0., "evidence request"
    if when and not where and focus._FILING.search(text):
        return "deadline", 0., "cutoff request"
    if where and not when and (focus._FILING.search(text) or _ROUTE.search(text)):
        return "channel", 0., "destination request"
    if _ROUTE.search(text) and not when and not item and re.search(
            r"\b(?:apply|application|file|drop|submit|hand in|bring|send|deliver|is that how)\b|"
            r"제출|접수|보내|신청|가져가|받아\s*주|내도", request):
        return "channel", 0., "route request"
    return focus.classify(question, program, day, previous)


def prompt(payload):
    program, day = intake.validate(payload)
    q, prev = payload.get("question"), payload.get("previous")
    if not isinstance(q, str) or not q.strip() or len(q) > 220:
        raise ValueError("Use one short question")
    if prev is not None and (not isinstance(prev, str) or prev not in FIELDS):
        raise ValueError("Unknown topic")
    t = intake.new_trace()
    with t.span("step"):
        with t.span("intent.classify"):
            field, score, origin = classify(q, program, day, prev)
        with t.span("guard", {"field": field, "passed": field in FIELDS}):
            reason = origin if origin in {"private", "date", "scope", "multiple", "outcome", *_LIMITS} else "unknown"
    return dict(field=field, program=program, day=day, origin=origin, model=MODEL,
                confidence=score, trace=t.export(), engine=intake.ENGINE,
                status="confirm" if field in FIELDS else "clarify",
                reason="topic" if field in FIELDS else reason)
