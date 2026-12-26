"""Run this file directly to test the local evaluator with outbound sockets blocked."""

import sys
import unittest
from unittest.mock import patch


def offline_guard(event, args):
    if event in ("socket.connect", "socket.sendto", "socket.getaddrinfo", "socket.gethostbyname"):
        # On Windows even an asyncio self-pipe may require a loopback socket.
        address = args[1] if event in ("socket.connect", "socket.sendto") else args[0]
        host = address[0] if isinstance(address, tuple) else address
        if host not in ("localhost", "127.0.0.1", "::1"):
            attempts.append(event)
            raise RuntimeError("outbound connections disabled")


attempts = []
if __name__ == "__main__":
    sys.addaudithook(offline_guard)

import fi_checks


class LocalEvaluation(unittest.TestCase):
    key = {"status": "answer", "value": "14 May, 13:00 KST", "sources": ["N1", "N2"]}

    def test_uses_sdk_and_unordered_set(self):
        with patch.object(fi_checks, "evaluate", wraps=fi_checks.evaluate) as run:
            result = fi_checks.grade(dict(self.key, sources=["N2", "N1", "N1"]), self.key)
            self.assertTrue(result["passed"])
            self.assertEqual(run.call_count, 3)
            for call in run.call_args_list:
                self.assertEqual(call.args, ("equals",))
                self.assertEqual(call.kwargs["engine"], "local")
                self.assertTrue(call.kwargs["config"]["case_sensitive"])

    def test_each_field_matters(self):
        for field, wrong in [
            ("status", "hold"),
            ("value", "14 May, 13:00 kst"),
            ("value", "14 May, 13:00 KST "),
            ("sources", ["N1"]),
            ("sources", ["N1", "N2", "N3"]),
            ("sources", ["n1", "N2"]),
            ("sources", ["N1,N2"]),
            ("sources", "N1"),
            ("sources", [None]),
        ]:
            with self.subTest(field=field, wrong=wrong):
                result = fi_checks.grade({**self.key, field: wrong}, self.key)
                self.assertFalse(result["passed"])
                self.assertEqual(result["checks"], {f: f != field for f in self.key})

    def test_absence_is_not_an_empty_value(self):
        for status in ("clarify", "hold"):
            key = {"status": status, "value": "", "sources": []}
            self.assertTrue(fi_checks.grade(key, key)["passed"])
            for omitted in key:
                actual = {k: v for k, v in key.items() if k != omitted}
                self.assertFalse(fi_checks.grade(actual, key)["passed"])

    def test_invalid_reference_and_sdk_failure(self):
        with self.assertRaises(ValueError):
            fi_checks.grade(self.key, dict(self.key, status="maybe"))
        with patch.object(fi_checks, "evaluate") as run:
            run.return_value.status = "failed"
            with self.assertRaises(RuntimeError):
                fi_checks.grade(self.key, self.key)

    @classmethod
    def tearDownClass(cls):
        if attempts:
            raise AssertionError(f"Unexpected external network events: {attempts}")


if __name__ == "__main__":
    unittest.main(verbosity=2)
