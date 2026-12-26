"""Offline contract, nesting and privacy tests for the real TraceAI SDK."""
from concurrent.futures import ThreadPoolExecutor
import json
import unittest
from unittest.mock import patch

from fi_instrumentation import using_attributes
from opentelemetry.trace import get_tracer_provider

from fi_trace import Trace


class TestTrace(unittest.TestCase):
    def test_root_and_children(self):
        initial = get_tracer_provider()
        t = Trace()
        self.assertEqual(t.export(), [])
        with t.span("agent.run", {"case": "N1"}):
            with t.span("plan", {"field": "deadline"}):
                with t.span("retrieve", {"count": 2}):
                    pass
            with t.span("evaluate", {"passed": True, "status": "hold"}):
                pass
        self.assertIs(initial, get_tracer_provider())
        spans = json.loads(json.dumps(t.export()))
        self.assertEqual([s["kind"] for s in spans], ["AGENT", "CHAIN", "RETRIEVER", "EVALUATOR"])
        self.assertEqual(len({s["span_id"] for s in spans}), 4)
        self.assertEqual(len({s["trace_id"] for s in spans}), 1)
        self.assertEqual([s["parent_id"] for s in spans], [
            None, spans[0]["span_id"], spans[1]["span_id"], spans[0]["span_id"]
        ])
        self.assertEqual([s["attributes"] for s in spans], [
            {"case": "N1"}, {"field": "deadline"}, {"count": 2}, {"passed": True, "status": "hold"}
        ])
        self.assertTrue(all(s["status"] == "OK" and s["duration_ms"] >= 0 for s in spans))

    def test_private_context_and_failure(self):
        marker = "hidden-person@example.invalid"
        t = Trace()
        with using_attributes(user_id=marker, metadata={"question": marker}):
            with self.assertRaises(ValueError), t.span("agent.run"):
                with t.span(marker, {
                    "field": marker, "status": marker, "case": marker,
                    "count": True, "passed": 1, "input": marker, "email": marker,
                }):
                    raise ValueError(marker)
        rows = t.export()
        self.assertEqual(rows[1]["name"], "step")
        self.assertEqual(rows[1]["attributes"], {})
        self.assertTrue(all(s["status"] == "ERROR" for s in rows))
        self.assertNotIn(marker, json.dumps(rows))
        for s in t._store.get_finished_spans():
            self.assertNotIn(marker, s.to_json())
            self.assertFalse(s.events)
        with t.span("agent.run"):
            pass
        self.assertIsNone(t.export()[-1]["parent_id"])

    def test_separate_requests(self):
        def run(num):
            t = Trace()
            with t.span("agent.run"):
                with t.span("guard", {"count": num}):
                    with Trace().span("retrieve"):
                        pass
            root, child = t.export()
            self.assertEqual(root["trace_id"], child["trace_id"])
            self.assertEqual(root["span_id"], child["parent_id"])
            self.assertEqual(child["attributes"]["count"], num)
            return root["trace_id"]
        with ThreadPoolExecutor(max_workers=4) as pool:
            self.assertEqual(len(set(pool.map(run, range(32)))), 32)

    def test_no_network(self):
        with patch("socket.socket.connect", side_effect=AssertionError("socket connection")) as connect:
            with patch("socket.getaddrinfo", side_effect=AssertionError("DNS request")) as dns:
                with Trace().span("agent.run"):
                    pass
        connect.assert_not_called()
        dns.assert_not_called()


if __name__ == "__main__":
    unittest.main()
