"""Per-request Future AGI TraceAI spans, exported only to process memory.

Use one Trace per request and call export() after leaving the outer span.
No global tracer registration, background exporter or FI account is needed.
"""

from contextlib import contextmanager
from contextvars import ContextVar
from importlib.metadata import version
import re

from fi_instrumentation import FITracer, TraceConfig
from fi_instrumentation.fi_types import FiSpanKindValues as Kind, SpanAttributes
from opentelemetry.context import Context, attach, detach
from opentelemetry.sdk.resources import Resource
from opentelemetry.sdk.trace import TracerProvider
from opentelemetry.sdk.trace.export import SimpleSpanProcessor
from opentelemetry.sdk.trace.export.in_memory_span_exporter import InMemorySpanExporter
from opentelemetry.sdk.trace.sampling import ALWAYS_ON
from opentelemetry.trace import StatusCode, set_span_in_context


ENGINE = f"Future AGI TraceAI · fi-instrumentation-otel {version('fi-instrumentation-otel')}"

_KINDS = {
    "agent.run": Kind.AGENT,
    "intent.classify": Kind.TOOL,
    "plan": Kind.CHAIN,
    "retrieve": Kind.RETRIEVER,
    "resolve": Kind.TOOL,
    "verify": Kind.GUARDRAIL,
    "answer": Kind.TOOL,
    "evaluate": Kind.EVALUATOR,
    "guard": Kind.GUARDRAIL,
    "memory": Kind.TOOL,
    "human.review": Kind.TOOL,
    "step": Kind.TOOL,
}


def _safe(raw):
    """Only coarse, typed decision metadata can reach the span processor."""
    attrs = {}
    for key, values in (
        ("field", ("deadline", "channel", "proof", "unknown")),
        ("status", ("answer", "hold", "clarify")),
    ):
        v = raw.get(key)
        if type(v) is str and v in values:
            attrs[key] = v
    count = raw.get("count")
    if type(count) is int and 0 <= count <= 100_000:
        attrs["count"] = count
    passed = raw.get("passed")
    if type(passed) is bool:
        attrs["passed"] = passed
    case = raw.get("case")
    if type(case) is str and re.fullmatch(r"N[0-9]{1,4}", case):
        attrs["case"] = case
    return attrs


class Trace:
    """A private OpenTelemetry provider wrapped by the official FITracer."""

    def __init__(self):
        self._store = InMemorySpanExporter()
        provider = TracerProvider(
            resource=Resource({"service.name": "noticefold"}),
            sampler=ALWAYS_ON,
            shutdown_on_exit=False,
        )
        provider.add_span_processor(SimpleSpanProcessor(self._store))
        self._tracer = FITracer(
            provider.get_tracer("noticefold"),
            TraceConfig(hide_inputs=True, hide_outputs=True, hide_llm_invocation_parameters=True),
        )
        self._parent = ContextVar("noticefold_parent", default=None)

    @contextmanager
    def span(self, name, attributes=None):
        # A caller's ambient metadata, user or baggage must not be inherited.
        parent = self._parent.get()
        local = Context() if parent is None else set_span_in_context(parent, Context())
        token = attach(local)
        try:
            if type(name) is not str or name not in _KINDS:
                name = "step"
            with self._tracer.start_as_current_span(
                name, attributes=_safe(attributes or {}), fi_span_kind=_KINDS[name],
                record_exception=False, set_status_on_exception=False,
            ) as current:
                marker = self._parent.set(current)
                try:
                    yield
                except BaseException:
                    # Never attach the exception message, stack or input.
                    current.set_status(StatusCode.ERROR)
                    raise
                else:
                    current.set_status(StatusCode.OK)
                finally:
                    self._parent.reset(marker)
        finally:
            detach(token)

    def export(self):
        """Return completed spans in start order, with JSON-friendly IDs."""
        rows = []
        for span in sorted(self._store.get_finished_spans(), key=lambda s: s.start_time):
            attrs = span.attributes or {}
            rows.append({
                "name": span.name,
                "kind": attrs.get(SpanAttributes.GEN_AI_SPAN_KIND),
                "trace_id": f"{span.context.trace_id:032x}",
                "span_id": f"{span.context.span_id:016x}",
                "parent_id": f"{span.parent.span_id:016x}" if span.parent else None,
                "duration_ms": round((span.end_time - span.start_time) / 1_000_000, 4),
                "status": span.status.status_code.name,
                "attributes": _safe(attrs),
            })
        return rows
