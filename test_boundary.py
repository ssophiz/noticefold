"""Development tests. The held-out questions are never loaded here."""
import unittest
from unittest.mock import patch
import agent
import boundary

class ScopeTest(unittest.TestCase):
    def ask(self, q, previous=None):
        with patch.object(agent, "retrieve", side_effect=AssertionError("premature")):
            r = boundary.prompt(dict(program="repair", day="2026-12-19",
                                     question=q, previous=previous))
        self.assertNotIn(q, str(r["trace"]))
        self.assertNotIn("value", r)
        return r

    def test_guards(self):
        for text, why in (
            ("접수는 어디서 해요？ 메일은 name＠example.org", "private"),
            ("Where can I submit a meal voucher?", "scope"),
            ("접수 기한이 내일인가요", "date"),
            ("Where and when should I apply?", "multiple"),
            ("Can I apply late through the portal?", "exception"),
            ("어디에 내야 해요? 마감일도 알려 주세요", "multiple"),
            ("포털에 올릴 파일 용량이 어떻게 돼요?", "technical"),
            ("Does the portal accept a 5MB file?", "technical"),
            ("기한 후에 신청을 받아 주나요?", "exception"),
        ):
            with self.subTest(text=text):
                r = self.ask(text)
                self.assertEqual(("unknown","clarify",why), (r["field"],r["status"],r["reason"]))

    def test_supported_request(self):
        for text, topic in (("Which documents should I submit?", "proof"),
                            ("접수처를 알려주세요", "channel"),
                            ("By when must I apply?", "deadline")):
            r = self.ask(text)
            self.assertEqual((topic,"confirm"), (r["field"],r["status"]))
        self.assertEqual(self.ask("다시", "proof")["field"],"proof")

    def test_invalid(self):
        for text in (None,""," "*3,"가"*221):
            with self.assertRaises(ValueError):
                self.ask(text)
