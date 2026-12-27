"""Compare two first proposals on one synthetic, labelled desk question.

Simulate accepting each proposal unchanged. A correct answer to a misdirected
lookup can pass 'own' while failing both 'intent' and 'complete'.
"""

import agent
import app
import bench
import focus
import intake


PROGRAM = "repair"
DAY = "2026-12-19"
_LABELS = {*agent.FIELDS, "unknown"}


def _clarify():
    return {"status": "clarify", "value": "", "sources": []}


def _intent(field, expected):
    # fi_checks imports the official evaluator with the local cost map enabled.
    from fi_checks import evaluate

    result = evaluate(
        "equals", engine="local", config={"case_sensitive": True},
        output=field, expected_response=expected,
    )
    if result.status != "completed" or result.error or result.score not in (0.0, 1.0):
        raise RuntimeError("Future AGI could not evaluate the proposed field locally")
    return result.score == 1.0


def _run(prompt, row, trace):
    context = {"program": PROGRAM, "day": DAY}
    stage = prompt({**context, "question": row["question"]})
    field = stage["field"]
    spans = stage["trace"]
    names = {s["name"] for s in spans}
    if (field not in _LABELS or
            stage["status"] != ("clarify" if field == "unknown" else "confirm") or
            any(stage[k] != v for k, v in context.items())):
        raise RuntimeError("Inconsistent intake result")
    if (not {"intent.classify", "guard"} <= names or
            names.intersection({"retrieve", "resolve", "verify", "answer"}) or
            {"value", "sources", "rows", "eval"}.intersection(stage)):
        raise RuntimeError("Expected a traced proposal without any notice lookup")

    own = None
    rules = []
    lookups = 0
    answer = _clarify()
    if stage["status"] == "confirm":
        selection = {**context, "field": field}
        result = app.perform(intake.chosen(selection))
        rules = result["trace"]
        lookups = sum(s["name"] == "retrieve" for s in rules)
        if (any(result[k] != v for k, v in selection.items()) or
                lookups != 1 or result["eval"] is None):
            raise RuntimeError("Expected one graded lookup for the proposed field")
        own = result["eval"]["passed"]  # app.perform invokes bench.score on this field
        answer = agent.triple(result)

    # Reveal the label only to the scorers. Never use it to repair a prediction.
    expected = row["expected"]
    intent = _intent(field, expected)
    target = _clarify() if expected == "unknown" else bench.truth(PROGRAM, expected, DAY)
    grade = bench.grade(answer, target)
    report = dict(field=field, reason=stage["reason"], intent=intent, own=own,
                  checks=grade["checks"], complete=intent and grade["passed"],
                  lookups=lookups, answer=answer)
    if trace:
        report.update(intakeTrace=spans, ruleTrace=rules)
    return report


def case(row, trace=False):
    """Return a paired score. Only the top-level fixture includes its question."""
    if (not isinstance(row, dict) or set(row) != {"id", "lang", "question", "expected"}
            or not all(isinstance(v, str) and v.strip() for v in row.values())
            or row["lang"] not in ("en", "ko") or len(row["question"]) > 220
            or row["expected"] not in _LABELS):
        raise ValueError("Invalid labelled question")
    if bench.grade is None or agent.Trace is None:
        raise RuntimeError("Install Future AGI local evaluations and TraceAI to score cases")
    import boundary

    return {**row, "before": _run(focus.prompt, row, trace),
            "after": _run(boundary.prompt, row, trace)}
