"""Exact local Future AGI checks against a separately authored answer key."""

import json
import os
from importlib.metadata import version

# Use the packaged cost map if a transitive model provider is imported.
# The grader never requests a provider or a remote evaluation.
os.environ["LITELLM_LOCAL_MODEL_COST_MAP"] = "True"

from fi.evals import evaluate


ENGINE = f"Future AGI ai-evaluation {version('ai-evaluation')} · local / equals"
_FIELDS = ("status", "value", "sources")


def _canonical(item: dict, field: str) -> str:
    """JSON preserves case, whitespace and the distinction between null and ""."""
    raw = item.get(field)
    if field == "sources":
        if not isinstance(raw, list) or any(not isinstance(s, str) or not s.strip() for s in raw):
            raise ValueError("sources must be a list of nonempty notice IDs")
        raw = sorted(set(raw))
    elif not isinstance(raw, str):
        raise ValueError(f"{field} must be a string")
    return json.dumps(raw, ensure_ascii=True, separators=(",", ":"))


def grade(actual: dict, expected: dict) -> dict:
    """Score status, literal answer and the complete unordered set of citations.

    Invalid actual fields fail individually. Bad fixtures and SDK errors raise
    exceptions, so a missing evaluator cannot be mistaken for a model score.
    """
    if expected.get("status") not in ("answer", "hold", "clarify"):
        raise ValueError("invalid reference status")
    checks = {}
    for field in _FIELDS:
        reference = _canonical(expected, field)
        try:
            observed = _canonical(actual, field)
        except ValueError:
            observed = "null"  # impossible to match a valid string or ID array
        result = evaluate(
            "equals",
            engine="local",
            config={"case_sensitive": True},
            output=observed,
            expected_response=reference,
        )
        if result.status != "completed" or result.error or result.score not in (0.0, 1.0):
            raise RuntimeError(f"Future AGI could not evaluate {field} locally")
        checks[field] = result.score == 1.0
    return {"passed": all(checks.values()), "checks": checks, "engine": ENGINE}
