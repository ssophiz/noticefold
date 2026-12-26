"""Run 'python -B test_intent.py' to reproduce the synthetic intent evaluation.

The smoke and 48 development cases informed model refinements. The separate
32-item holdout was authored after those refinements by the same developer.
It is a small synthetic diagnostic, not an independent measure of user success.
"""
import unittest
from collections import Counter

import intent


SMOKE = {
    "Where do I send my application?": "channel",
    "What do I need to attach?": "proof",
    "When does it close?": "deadline",
    "Where do I upload my documents?": "channel",
    "Is a photo ID required?": "proof",
    "마감은 언제인가요?": "deadline",
    "신청은 어디로 하나요?": "channel",
    "뭘 첨부해야 하나요?": "proof",
    "Where and when do I apply?": "unknown",
    "신청 마감일과 필요 서류는?": "unknown",
    "Which documents do I need?": "proof",
    "Where can I apply for a voucher?": "channel",
    "Where is the nearest bus stop?": "unknown",
}

DEVELOPMENT = {
    "deadline": [
        "What's the due date for this year's subsidy?",
        "When will the voucher portal stop taking forms?",
        "Does the last date move this winter?",
        "What time do submissions close on Friday?",
        "Am I too late for this application round?",
        "Can I get the revised deadline for filing?",
        "최종 접수일은 며칠까지예요?",
        "바우처 모집은 언제 마감돼요?",
        "신청 기한이 지난 건가요?",
        "서류 제출은 몇 시까지 해요?",
        "접수 가능한 기간이 궁금합니다.",
        "바뀐 마감일을 다시 알려 주세요.",
    ],
    "channel": [
        "Do you accept applications via email?",
        "Which website accepts the voucher form?",
        "Where should my files go when I apply?",
        "What's the new online portal?",
        "Is there an address for submitting the paperwork?",
        "Where can I upload a photo of the receipt?",
        "바우처를 어느 포털에 신청할까요?",
        "인터넷으로 신청하려면 어디에 들어가죠?",
        "신청서를 우편으로 보내도 되나요?",
        "이 서류를 어디서 접수합니까?",
        "지금도 방문 접수가 되는지 궁금해요.",
        "저는 어디로 증빙을 올리면 되죠?",
    ],
    "proof": [
        "Which evidence is needed for the voucher?",
        "Must I include an ID card?",
        "What attachments are expected this year?",
        "Do you still require proof of address?",
        "Can I provide a certificate instead?",
        "What should I bring with my application?",
        "신분증을 내야 될까요?",
        "소득 증빙도 내야 하나요?",
        "접수 전에 필요한 서류가 궁금합니다.",
        "제출할 증명서가 있습니까?",
        "신분증 사진만 있으면 될까요?",
        "신청 시 첨부할 자료가 뭔가요?",
    ],
    "unknown": [
        "When and where should the form be submitted?",
        "Which portal and what proof does it require?",
        "When will the money arrive?",
        "How do I edit a submitted form?",
        "Is my sister also eligible for this program?",
        "When does the restaurant close tonight?",
        "접수처와 기한을 모두 알려주세요.",
        "마감일, 제출 서류가 궁금해요.",
        "이번 주 날씨는 어때요?",
        "누가 신청 가능한가요?",
        "가족 대신 신청해도 되나요?",
        "바우처를 언제 사용할 수 있나요?",
    ],
}


CHALLENGE = {
    "deadline": [
        "Could you tell me the final day to apply for this benefit?",
        "What time is my registration due?",
        "Has the winter application cutoff been postponed?",
        "How late can I upload my proof?",
        "최종 신청 마감이 며칠인가요?",
        "접수 마치는 날짜가 궁금해요.",
        "보완 서류 기한도 연장됐나요?",
        "이번 모집에는 언제까지 지원하죠?",
    ],
    "channel": [
        "Which office should I mail the voucher request to?",
        "Where do signed forms get filed?",
        "Is there a portal to upload my proof of residence?",
        "Can we still apply in person at the counter?",
        "온라인 신청 링크를 알 수 있을까요?",
        "직접 신청하고 싶어요. 방문 접수가 되나요?",
        "바우처 신청서 보낼 주소를 찾고 있어요.",
        "접수하려면 어디로 가야 합니까?",
    ],
    "proof": [
        "Is evidence of residence mandatory?",
        "Do applicants have to supply a photo ID?",
        "Should I upload a scan of my certificate?",
        "Please list the documents for filing.",
        "가족관계증명서도 첨부할까요?",
        "필수 준비물이 따로 있나요?",
        "주소지 증빙은 꼭 제출해야 해요?",
        "신청할 때 챙길 자료를 알려주세요.",
    ],
    "unknown": [
        "How do I update the address on my ID?",
        "Where is my bus pass?",
        "Where can I submit and what attachments must I add?",
        "When will the voucher payments be made?",
        "신청 대상자가 어떻게 되나요?",
        "신청 마감이랑 접수 방법을 알려줘.",
        "구청 전화번호는 어떻게 돼요?",
        "제 신청이 승인됐나요?",
    ],
}


def report(dataset=CHALLENGE):
    total = Counter()
    misses = []
    for expected, questions in dataset.items():
        for text in questions:
            result = intent.predict(text)
            observed = result["field"]
            total[expected, observed] += 1
            if observed != expected:
                misses.append((expected, observed, text))
    return total, misses


class IntentTests(unittest.TestCase):
    def test_examples(self):
        for text, field in SMOKE.items():
            with self.subTest(text=text):
                self.assertEqual(intent.predict(text)["field"], field)

    def test_invalid(self):
        for text in ("", " ", None, 4, "\x00", "deadline " * 200):
            self.assertEqual(intent.predict(text), {"field":"unknown", "confidence":0.0})

    def test_disjoint_and_consistent(self):
        train = {intent._clean(q) for block in intent._EXAMPLES.values()
                 for line in block.splitlines() for q in line.split("/") if q.strip()}
        dev = {intent._clean(q) for q in SMOKE}
        dev.update(intent._clean(q) for group in DEVELOPMENT.values() for q in group)
        seen = set()
        for group in CHALLENGE.values():
            for q in group:
                clean = intent._clean(q)
                self.assertNotIn(clean, train | dev | seen)
                seen.add(clean)
                r = intent.predict(q)
                self.assertEqual(set(r), {"field", "confidence"})
                self.assertEqual(r, intent.predict(q))
                self.assertIn(r["field"], CHALLENGE)
                self.assertTrue(0.0 <= r["confidence"] <= 1.0)
        self.assertEqual(len(seen), 32)

    def test_address_proof(self):
        self.assertEqual(intent.predict("Do you still require proof of address?")["field"], "proof")

    def test_abstain_on_compound(self):
        for q in ("Where do I apply and when is the deadline?",
                  "마감일과 접수처", "신청 방법 및 증빙 서류", "What papers do I need and where do I submit them?"):
            self.assertEqual(intent.predict(q)["field"], "unknown")


if __name__ == "__main__":
    _, dev_errors = report(DEVELOPMENT)
    print(f"Development set (used for tuning): {48-len(dev_errors)}/48")
    matrix, missed = report()
    n = sum(matrix.values())
    print(f"{intent.MODEL}\n{len(intent._ROWS)} training phrases. {n-len(missed)}/{n} synthetic holdouts correct.")
    print("Rows expected, columns predicted:", list(CHALLENGE))
    for expected in CHALLENGE:
        print(expected, [matrix[expected, observed] for observed in CHALLENGE])
    for expected, observed, text in missed:
        print(expected, "->", observed, text)
    unittest.main()
