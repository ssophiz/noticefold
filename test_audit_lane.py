"""Local integration tests with the official Future AGI evaluator and tracer."""

import json
import unittest
from types import SimpleNamespace
from unittest.mock import patch

import agent
import app
import bench
import focus
from audit_lane import case


PDF = dict(id="size", lang="en", question="What size PDF can I upload to the portal?",
           expected="unknown")
OUTCOME = dict(id="reply", lang="en", question="When will I hear back about my application?",
               expected="unknown")
DEADLINE = dict(id="due", lang="ko", question="신청 마감일은 언제인가요?", expected="deadline")


class TestAuditLane(unittest.TestCase):
    def test_correct_lookup_can_answer_the_wrong_question(self):
        with patch.object(app, "perform", wraps=app.perform) as perform:
            pair = case(PDF)
        perform.assert_called_once_with(dict(question="Same question", previous="channel",
                                             program="repair", day="2026-12-19"))
        self.assertEqual(set(pair), set(PDF) | {"before", "after"})
        for method in ("before", "after"):
            self.assertEqual(set(pair[method]), {
                "field", "reason", "intent", "own", "checks", "complete", "lookups", "answer",
            })
        old = pair["before"]
        self.assertEqual(old["field"], "channel")
        self.assertIs(old["intent"], False)
        self.assertIs(old["own"], True)
        self.assertEqual(old["answer"], dict(status="answer", value="Cedar portal only",
                                             sources=["N02"]))
        self.assertEqual(old["checks"], dict(status=False, value=False, sources=False))
        self.assertIs(old["complete"], False)
        self.assertEqual(old["lookups"], 1)
        new = pair["after"]
        self.assertEqual(new["field"], "unknown")
        self.assertIs(new["own"], None)
        self.assertIs(new["complete"], True)
        self.assertEqual(new["lookups"], 0)

    def test_literal_unknown_and_no_lookup(self):
        import fi_checks

        with patch.object(fi_checks, "evaluate", wraps=fi_checks.evaluate) as evaluate, \
                patch.object(app, "perform", side_effect=AssertionError), \
                patch.object(agent, "retrieve", side_effect=AssertionError):
            pair = case(OUTCOME, trace=True)
        labels = [args for args in evaluate.call_args_list if args.kwargs["output"] == "unknown"]
        self.assertEqual(len(labels), 2)
        for args in labels:
            self.assertEqual(args.args, ("equals",))
            self.assertEqual(args.kwargs, dict(engine="local", config={"case_sensitive": True},
                                               output="unknown", expected_response="unknown"))
        for method in ("before", "after"):
            score = pair[method]
            self.assertEqual(score["answer"], dict(status="clarify", value="", sources=[]))
            self.assertEqual(score["checks"], dict(status=True, value=True, sources=True))
            self.assertIs(score["intent"], True)
            self.assertIs(score["complete"], True)
            self.assertIsNone(score["own"])
            self.assertEqual(score["lookups"], 0)
            self.assertEqual(score["ruleTrace"], [])
            self.assertNotIn("retrieve", [s["name"] for s in score["intakeTrace"]])

    def test_supported_question_and_real_traces(self):
        pair = case(DEADLINE, trace=True)
        for method in ("before", "after"):
            score = pair[method]
            self.assertEqual(score["answer"], bench.truth("repair", "deadline", "2026-12-19"))
            self.assertIs(score["own"], True)
            self.assertIs(score["complete"], True)
            self.assertEqual(score["lookups"], 1)
            self.assertEqual([s["name"] for s in score["ruleTrace"]].count("retrieve"), 1)
            for spans in (score["intakeTrace"], score["ruleTrace"]):
                self.assertTrue(spans)
                self.assertTrue(all(s["trace_id"] and s["status"] == "OK" for s in spans))
                self.assertNotIn(DEADLINE["question"], json.dumps(spans, ensure_ascii=False))

    def test_wrong_field_uses_expected_answer_without_correcting_prediction(self):
        old = case(dict(DEADLINE, expected="proof"))["before"]
        self.assertIs(old["own"], True)
        self.assertIs(old["intent"], False)
        self.assertIs(old["complete"], False)
        self.assertEqual(old["checks"], dict(status=True, value=False, sources=False))
        self.assertEqual(old["answer"]["sources"], ["N03"])

    def test_reject_intake_with_retrieval(self):
        stage = focus.prompt(dict(question=OUTCOME["question"], program="repair", day="2026-12-19"))
        stage["trace"].append({"name": "retrieve"})
        with patch.object(focus, "prompt", return_value=stage), self.assertRaises(RuntimeError):
            case(OUTCOME)

    def test_require_real_evaluation_and_trace(self):
        for module, feature in ((bench, "grade"), (agent, "Trace")):
            with patch.object(module, feature, None), self.assertRaises(RuntimeError):
                case(OUTCOME)

    def test_incomplete_sdk_result_is_never_a_score(self):
        failed = SimpleNamespace(status="failed", error="unavailable", score=0.0)
        with patch("fi_checks.evaluate", return_value=failed), self.assertRaises(RuntimeError):
            case(OUTCOME)

    def test_reject_malformed_fixture(self):
        for row in (dict(PDF, expected="hold"), dict(PDF, extra=True), dict(PDF, lang="fr"),
                    dict(PDF, question=" "), dict(PDF, id=1)):
            with self.assertRaises(ValueError):
                case(row)


if __name__ == "__main__":
    unittest.main()
