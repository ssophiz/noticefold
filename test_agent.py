"""Independent notice, evidence, privacy and integration regressions.

Run with python -B -X utf8 test_agent.py. No web server is needed.
The fixture expectations below are literal readings of the fictional notices,
not extracted from the agent, the classifier or bench.KEY.
"""
import json
from copy import deepcopy
from unittest import TestCase, main, skipUnless
from unittest.mock import patch

import agent
import app
import bench


WHERE = "Where do I send my application?"
WHEN = "마감은 언제인가요?"
WHAT = "Which documents do I need?"


def ask(question, day="2026-12-26", program="repair", **extra):
    return app.perform(dict(question=question, day=day, program=program, **extra))


class NoticeHistory(TestCase):
    def test_publication_and_effect_are_separate(self):
        oak, cedar = "Oak desk, sealed envelope", "Cedar portal only"
        for day, value, source, states in (
            ("2026-11-30", "", [], {}),
            ("2026-12-01", oak, ["N01"], {"N01": "active"}),
            ("2026-12-07", oak, ["N01"], {"N01": "active"}),
            ("2026-12-08", oak, ["N01"], {"N01": "active", "N02": "pending"}),
            ("2026-12-09", oak, ["N01"], {"N01": "active", "N02": "pending"}),
            ("2026-12-10", cedar, ["N02"], {"N01": "replaced", "N02": "active"}),
        ):
            with self.subTest(day=day):
                r = ask(WHERE, day)
                self.assertEqual(r["field"], "channel")
                self.assertEqual((r["value"], r["sources"]), (value, source))
                self.assertEqual(r["status"], "answer" if value else "hold")
                self.assertEqual({x["id"]: x["state"] for x in r["rows"]}, states)
                self.assertTrue(r["checked"])

    def test_deadlines_never_cross_programs(self):
        for program, day, value, source in (
            ("repair", "2026-12-11", "8 Jan 2027, 17:00 KST", "N01"),
            ("repair", "2026-12-12", "15 Jan 2027, 17:00 KST", "N03"),
            ("repair", "2026-12-23", "15 Jan 2027, 17:00 KST", "N03"),
            ("meal", "2026-12-17", "5 Jan 2027, 12:00 KST", "N10"),
            ("meal", "2026-12-18", "12 Jan 2027, 12:00 KST", "N11"),
        ):
            with self.subTest(program=program, day=day):
                r = ask(WHEN, day, program)
                self.assertEqual((r["field"], r["status"]), ("deadline", "answer"))
                self.assertEqual((r["value"], r["sources"]), (value, [source]))
                allowed = {"N10", "N11"} if program == "meal" else {"N01", "N03", "N09"}
                self.assertTrue({row["id"] for row in r["rows"]} <= allowed)

    def test_corrections_only_replace_the_named_field(self):
        # The deadline extension does not affect the prior route or proof.
        date = "2026-12-12"
        for question, field, source in (
            (WHEN, "deadline", "N03"), ("When does it close?", "deadline", "N03"),
            (WHERE, "channel", "N02"), ("신청은 어디로 하나요?", "channel", "N02"),
            (WHAT, "proof", "N01"), ("뭘 첨부해야 하나요?", "proof", "N01"),
        ):
            with self.subTest(question=question):
                r = ask(question, date)
                self.assertEqual((r["field"], r["status"], r["sources"]), (field, "answer", [source]))
                self.assertTrue(all(row["field"] == field for row in r["rows"]))

    def test_missing_proof_conflict_and_reconciliation(self):
        for program, day, reason, value, sources in (
            ("meal", "2026-12-26", "missing", "", []),
            ("repair", "2026-12-14", "supported", "One utility bill", ["N01"]),
            ("repair", "2026-12-16", "conflict", "", ["N01", "N05"]),
            ("repair", "2026-12-18", "conflict", "", ["N01", "N05"]),
            ("repair", "2026-12-19", "supported", "Tenancy letter only", ["N06"]),
        ):
            with self.subTest(day=day, program=program):
                r = ask(WHAT, day, program)
                self.assertEqual(r["field"], "proof")
                self.assertEqual((r["reason"], r["value"], r["sources"]), (reason, value, sources))
                self.assertEqual(r["status"], "answer" if value else "hold")
                if not value:
                    self.assertIn("request_review", r["steps"])
                if program == "repair":
                    flyer = next(row for row in r["rows"] if row["id"] == "N04")
                    self.assertEqual(flyer["state"], "unverified")
                    self.assertNotIn("N04", sources)

    def test_withdrawal_does_not_reactivate_an_older_channel(self):
        for day in ("2026-12-20", "2026-12-21"):
            r = ask(WHERE, day)
            self.assertEqual((r["status"], r["reason"], r["value"]), ("hold", "withdrawn", ""))
            self.assertEqual(r["sources"], ["N07"])
        r = ask("Same question", "2026-12-22", previous="channel")
        self.assertEqual((r["origin"], r["sources"]), ("memory", ["N08"]))
        self.assertEqual(r["value"], "Maple desk, sealed envelope")
        self.assertEqual(ask("Same question")["status"], "clarify")
        self.assertEqual(ask("다시", program="meal", previous="channel")["sources"], ["N10"])

    def test_invalid_scope_or_date_never_produces_an_answer(self):
        for change in ({"day": "2026-11-24"}, {"day": "2026-11-31"},
                       {"day": "2026-12-27"}, {"day": "2026-12-2"},
                       {"program": "unknown"}, {"previous": "raw text"},
                       {"question": ""}, {"question": "a" * 221}):
            with self.subTest(change=change), self.assertRaises(ValueError):
                app.perform({"day": "2026-12-10", "question": WHEN, "program": "repair", **change})


class Evidence(TestCase):
    def test_mutating_a_returned_row_does_not_rewrite_the_ledger(self):
        book = deepcopy(agent.NOTICES)
        rows = agent.retrieve(book, "repair", "2026-12-10", "channel")
        next(r for r in rows if r["id"] == "N02")["replaces"].clear()
        self.assertEqual(book, agent.NOTICES)
        incorrect = dict(status="hold", value="", sources=["N01", "N02"])
        self.assertFalse(agent.verify(book, "repair", "2026-12-10", "channel", incorrect, rows))
        correct = dict(status="answer", value="Cedar portal only", sources=["N02"])
        self.assertTrue(agent.verify(book, "repair", "2026-12-10", "channel", correct))

    def test_three_false_sources_and_wrong_value_are_rejected(self):
        verify = lambda answer: agent.verify(agent.NOTICES, "repair", "2026-12-23", "channel", answer)
        correct = dict(status="answer", value="Maple desk, sealed envelope", sources=["N08"])
        self.assertTrue(verify(correct))
        for ids in (["N02"], ["N09"], ["N10"], ["N08", "N08"], []):
            with self.subTest(ids=ids):
                self.assertFalse(verify({**correct, "sources": ids}))
        self.assertFalse(verify({**correct, "value": "Oak desk, sealed envelope"}))

    def test_incomplete_retrieval_is_stopped_by_independent_check(self):
        # Hide the second conflicting notice from the retriever only.
        rows = agent.retrieve(agent.NOTICES, "repair", "2026-12-16", "proof")
        omitted = [row for row in rows if row["id"] != "N05"]
        with patch.object(agent, "retrieve", return_value=omitted):
            r = ask(WHAT, "2026-12-16")
        self.assertEqual((r["status"], r["reason"], r["checked"]), ("hold", "mismatch", False))
        self.assertEqual((r["value"], r["sources"]), ("", []))
        self.assertIn("request_review", r["steps"])

    def test_conflicting_sources_never_support_a_single_side(self):
        verify = lambda answer: agent.verify(agent.NOTICES, "repair", "2026-12-16", "proof", answer)
        both = dict(status="hold", value="", sources=["N05", "N01"])
        self.assertTrue(verify(both))
        self.assertFalse(verify({**both, "sources": ["N01"]}))
        self.assertFalse(verify({**both, "status": "answer", "value": "One utility bill"}))

    def test_altered_display_evidence_cannot_be_returned(self):
        # Keep the real answer and ID while changing presentation evidence.
        for change in ({"quote": "Unrelated test sentence."}, {"page": 55},
                       {"title": "Different title"}, {"replaces": []},
                       {"effective": "2026-12-09"}, {"published": "2026-12-07"}):
            with self.subTest(change=change):
                rows = agent.retrieve(agent.NOTICES, "repair", "2026-12-10", "channel")
                next(row for row in rows if row["id"] == "N02").update(change)
                with patch.object(agent, "retrieve", return_value=rows):
                    result = ask(WHERE, "2026-12-10")
                self.assertEqual(result["reason"], "mismatch")
                self.assertFalse(result["checked"])
                self.assertEqual((result["status"], result["sources"], result["value"]), ("hold", [], ""))
                self.assertEqual(result["rows"], [])
                self.assertNotIn("Unrelated test sentence.", json.dumps(result))


class PrivacyAndEvaluation(TestCase):
    def test_private_or_wrong_scope_never_reaches_retrieval(self):
        for question, reason in (
            ("My contact is fern-422@example.invalid. What documents do I need?", "private"),
            ("010-0000-9988 어디로 신청하나요?", "private"),
            ("Where do I apply for the meal voucher?", "scope"),
            ("수리 신청은 어디로 하나요? 12월 10일 기준", "date"),
            ("Where do I file my tax return?", "scope"),
            ("When is the deadline to register for school?", "scope"),
            ("When is my bill due?", "scope"),
            ("When does the food voucher close?", "scope"),
            ("Does the deadline change next Monday?", "date"),
            ("다음 주에 마감은 언제인가요?", "date"),
            ("주소 변경은 어디서 신청하나요?", "unknown"),
        ):
            with self.subTest(reason=reason):
                r = ask(question)
                self.assertEqual((r["status"], r["reason"]), ("clarify", reason))
                self.assertEqual((r["rows"], r["sources"], r["value"]), ([], [], ""))
                self.assertIsNone(r["eval"])
                self.assertNotIn("retrieve", r["steps"])
                wire = json.dumps(r, ensure_ascii=False)
                for marker in (question, "fern-422", "example.invalid", "010-0000-9988"):
                    self.assertNotIn(marker, wire)

    def test_valid_question_is_not_echoed_or_saved_in_trace(self):
        r = ask(WHERE)
        self.assertEqual(r["field"], "channel")
        self.assertNotIn(WHERE, json.dumps(r, ensure_ascii=False))
        if agent.Trace is not None:
            names = {span["name"] for span in r["trace"]}
            self.assertTrue({"retrieve", "verify", "evaluate"} <= names)
            self.assertTrue(all("question" not in s["attributes"] for s in r["trace"]))

    @skipUnless(bench.grade is not None, "Future AGI evaluator optional")
    def test_correct_hold_scores_and_missing_citation_fails(self):
        r = ask(WHAT, "2026-12-16")
        self.assertTrue(r["eval"]["passed"])
        self.assertEqual(r["eval"]["checks"], {"status": True, "value": True, "sources": True})
        wrong = bench.score({**r, "sources": ["N01"]})
        self.assertFalse(wrong["passed"])
        self.assertEqual(wrong["checks"], {"status": True, "value": True, "sources": False})

    @skipUnless(bench.grade is not None, "Future AGI evaluator optional")
    def test_full_calendar_and_baseline_failures(self):
        summary = bench.benchmark()
        self.assertEqual(summary["total"], 32 * 2 * 3)
        self.assertEqual(summary["scores"], [169, 185, 192])
        self.assertEqual(summary["parts"], {"status": 192, "value": 192, "sources": 192})
        rows = {(r["program"], r["field"], r["day"]): r for r in summary["rows"]}
        self.assertEqual(len(rows), summary["total"])
        self.assertEqual(rows["repair", "proof", "2026-12-16"]["passes"], [False, False, True])
        self.assertEqual(rows["repair", "channel", "2026-12-23"]["passes"], [False, True, True])
        self.assertEqual(rows["meal", "proof", "2026-12-26"]["passes"], [True, True, True])


if __name__ == "__main__":
    main(verbosity=2)
