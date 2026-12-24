"""Opt-in Sentry AI Agent Tracing (SDK v3.x conventions) for Clawmas Market.

- When `SENTRY_DSN` is set and `sentry-sdk>=3.0.0` is installed, emits real
  `gen_ai.invoke_agent`, `gen_ai.execute_tool`, and `gen_ai.chat` spans to Sentry
  using SDK v3.x `attributes={...}` (without the removed `op=` kwarg).
- When `SENTRY_DSN` is unset, zero network calls occur. Every span is still
  written to `<state_dir>/sentry_spans.jsonl` so offline tests and local dry-runs
  can inspect the exact parent/child span waterfall and error recoveries.
"""

from __future__ import annotations

import json
import os
import time
import uuid
from contextlib import contextmanager
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Dict, Iterator, List, Optional

try:
    import sentry_sdk  # type: ignore
except ImportError:
    sentry_sdk = None


_SENTRY_INITIALIZED = False


def init_sentry(environment: Optional[str] = None) -> bool:
    """Initialize Sentry SDK only when SENTRY_DSN is explicitly configured."""
    global _SENTRY_INITIALIZED
    dsn = os.environ.get("SENTRY_DSN", "").strip()
    if not dsn or sentry_sdk is None:
        return False
    if _SENTRY_INITIALIZED:
        return True
    sample_rate = float(os.environ.get("SENTRY_TRACES_SAMPLE_RATE", "1.0"))
    sentry_sdk.init(
        dsn=dsn,
        environment=environment or os.environ.get("SENTRY_ENVIRONMENT", "dev-challenge"),
        traces_sample_rate=sample_rate,
    )
    _SENTRY_INITIALIZED = True
    return True


def _now_ms() -> float:
    return time.perf_counter() * 1000.0


@dataclass
class SpanRecord:
    trace_id: str
    span_id: str
    parent_span_id: Optional[str]
    name: str
    op: str
    attributes: Dict[str, Any] = field(default_factory=dict)
    status: str = "ok"
    duration_ms: float = 0.0
    error_type: Optional[str] = None
    _start_ms: float = field(default_factory=_now_ms, repr=False)

    def set_attribute(self, key: str, value: Any) -> None:
        self.attributes[key] = value

    def mark_error(self, error_type: str, message: str = "") -> None:
        self.status = "error"
        self.error_type = error_type
        self.attributes["error.type"] = error_type
        if message:
            self.attributes["error.message"] = message[:240]


class TelemetryTracer:
    """Dual-sink tracer: live Sentry SDK v3.x (when configured) + local JSONL."""

    def __init__(self, state_dir: Path, pipeline_name: str = "clawmas-market") -> None:
        self.state_dir = state_dir
        self.pipeline_name = pipeline_name
        self.spans_path = state_dir / "sentry_spans.jsonl"
        self.sentry_enabled = init_sentry()
        self.trace_id = uuid.uuid4().hex
        self._stack: List[SpanRecord] = []
        self.records: List[SpanRecord] = []
        self.state_dir.mkdir(parents=True, exist_ok=True)
        if self.spans_path.exists():
            self.spans_path.unlink()

    def _emit_local(self, rec: SpanRecord) -> None:
        if os.environ.get("CLAWMAS_SENTRY_LOCAL_SPANS", "1") != "1":
            return
        payload = {
            "trace_id": rec.trace_id,
            "span_id": rec.span_id,
            "parent_span_id": rec.parent_span_id,
            "name": rec.name,
            "op": rec.op,
            "status": rec.status,
            "duration_ms": round(rec.duration_ms, 2),
            "error_type": rec.error_type,
            "attributes": rec.attributes,
        }
        with open(self.spans_path, "a", encoding="utf-8") as fh:
            fh.write(json.dumps(payload) + "\n")
            fh.flush()

    @contextmanager
    def _span(self, name: str, op: str, attributes: Dict[str, Any]) -> Iterator[SpanRecord]:
        parent_id = self._stack[-1].span_id if self._stack else None
        rec = SpanRecord(
            trace_id=self.trace_id,
            span_id=uuid.uuid4().hex[:16],
            parent_span_id=parent_id,
            name=name,
            op=op,
            attributes={"sentry.op": op, **attributes},
        )
        self._stack.append(rec)

        sentry_cm = None
        live_span = None
        if self.sentry_enabled and sentry_sdk is not None:
            sentry_cm = sentry_sdk.start_span(name=name, attributes=rec.attributes)
            live_span = sentry_cm.__enter__()

        try:
            yield rec
        except Exception as exc:
            rec.mark_error(type(exc).__name__, str(exc))
            if live_span is not None:
                live_span.set_attribute("error.type", type(exc).__name__)
                if hasattr(live_span, "status"):
                    live_span.status = "error"
            if self.sentry_enabled and sentry_sdk is not None:
                sentry_sdk.capture_exception(exc)
            raise
        finally:
            rec.duration_ms = _now_ms() - rec._start_ms
            if live_span is not None:
                for k, v in rec.attributes.items():
                    if isinstance(v, (str, int, float, bool)):
                        live_span.set_attribute(k, v)
                if rec.status == "error" and hasattr(live_span, "status"):
                    live_span.status = "error"
                sentry_cm.__exit__(None, None, None)
            self._stack.pop()
            self.records.append(rec)
            self._emit_local(rec)

    @contextmanager
    def trace_pipeline(self, mode: str = "local_deterministic") -> Iterator[SpanRecord]:
        with self._span(
            name=f"invoke_agent {self.pipeline_name}",
            op="gen_ai.invoke_agent",
            attributes={
                "gen_ai.operation.name": "invoke_agent",
                "gen_ai.agent.name": self.pipeline_name,
                "gen_ai.pipeline.name": self.pipeline_name,
                "clawmas.runtime.mode": mode,
            },
        ) as sp:
            yield sp

    @contextmanager
    def trace_agent(self, agent_name: str, tick: int, task: str) -> Iterator[SpanRecord]:
        with self._span(
            name=f"invoke_agent {agent_name}",
            op="gen_ai.invoke_agent",
            attributes={
                "gen_ai.operation.name": "invoke_agent",
                "gen_ai.agent.name": agent_name,
                "gen_ai.pipeline.name": self.pipeline_name,
                "clawmas.tick": tick,
                "clawmas.task": task,
            },
        ) as sp:
            yield sp

    @contextmanager
    def trace_tool(self, agent_name: str, tool_name: str, args_list: List[str]) -> Iterator[SpanRecord]:
        with self._span(
            name=f"execute_tool {tool_name}",
            op="gen_ai.execute_tool",
            attributes={
                "gen_ai.operation.name": "execute_tool",
                "gen_ai.agent.name": agent_name,
                "gen_ai.tool.name": tool_name,
                "gen_ai.tool.call.arguments": json.dumps(args_list),
            },
        ) as sp:
            yield sp

    def record_tool_outcome(self, sp: SpanRecord, exit_code: int, payload: Dict[str, Any]) -> None:
        sp.set_attribute("clawmas.exit_code", exit_code)
        sp.set_attribute("gen_ai.tool.call.result", json.dumps(payload)[:1024])
        if exit_code != 0:
            err_code = str(payload.get("error", f"exit_{exit_code}"))
            err_msg = str(payload.get("message", ""))
            sp.mark_error(err_code, err_msg)
            if self.sentry_enabled and sentry_sdk is not None:
                sentry_sdk.capture_message(
                    f"[{sp.attributes.get('gen_ai.agent.name')}] {sp.attributes.get('gen_ai.tool.name')} blocked: {err_code}",
                    level="warning",
                )

    def record_model_call(
        self,
        agent_name: str,
        model: str,
        provider: str,
        input_tokens: int,
        output_tokens: int,
    ) -> None:
        """Record a real LLM `gen_ai.chat` span when running in live LLM mode."""
        with self._span(
            name=f"chat {model}",
            op="gen_ai.chat",
            attributes={
                "gen_ai.operation.name": "chat",
                "gen_ai.agent.name": agent_name,
                "gen_ai.provider.name": provider,
                "gen_ai.request.model": model,
                "gen_ai.usage.input_tokens": input_tokens,
                "gen_ai.usage.output_tokens": output_tokens,
            },
        ):
            pass

    def flush(self) -> None:
        if self.sentry_enabled and sentry_sdk is not None:
            sentry_sdk.flush(timeout=5.0)


def summarize_spans(spans_path: Path) -> Dict[str, Any]:
    rows = [json.loads(line) for line in spans_path.read_text(encoding="utf-8").splitlines() if line.strip()]
    by_agent: Dict[str, Dict[str, Any]] = {}
    error_spans: List[Dict[str, Any]] = []
    tool_count = 0
    for r in rows:
        ag = r["attributes"].get("gen_ai.agent.name", "system")
        bucket = by_agent.setdefault(ag, {"spans": 0, "duration_ms": 0.0, "errors": 0})
        bucket["spans"] += 1
        bucket["duration_ms"] = round(bucket["duration_ms"] + r["duration_ms"], 2)
        if r["status"] == "error":
            bucket["errors"] += 1
            error_spans.append(
                {
                    "agent": ag,
                    "name": r["name"],
                    "error_type": r["error_type"],
                    "duration_ms": r["duration_ms"],
                }
            )
        if r["op"] == "gen_ai.execute_tool":
            tool_count += 1
    return {
        "total_spans": len(rows),
        "tool_spans": tool_count,
        "error_spans": error_spans,
        "by_agent": by_agent,
    }
