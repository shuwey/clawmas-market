"""Tests for opt-in Sentry AI Agent Tracing instrumentation (zero-config offline)."""

from __future__ import annotations

import json
import os
import tempfile
import unittest
from pathlib import Path

from engine.simulator import run_simulation
from engine.telemetry import TelemetryTracer, summarize_spans


class TestSentryTelemetry(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = tempfile.TemporaryDirectory(prefix="clawmas_sentry_test_")
        self.state_dir = Path(self.tmp.name)
        self._old_dsn = os.environ.pop("SENTRY_DSN", None)

    def tearDown(self) -> None:
        if self._old_dsn is not None:
            os.environ["SENTRY_DSN"] = self._old_dsn
        self.tmp.cleanup()

    def test_offline_zero_config_captures_nested_spans(self) -> None:
        tracer = TelemetryTracer(state_dir=self.state_dir)
        self.assertFalse(tracer.sentry_enabled)
        final_state = run_simulation(
            state_dir=self.state_dir,
            ticks=6,
            crisis_schedule={1: "blizzard", 3: "demand_spike", 5: "shortage"},
            seed=42,
            tracer=tracer,
        )
        self.assertEqual(final_state["violations"], 0)
        self.assertTrue(tracer.spans_path.exists())

        rows = [json.loads(ln) for ln in tracer.spans_path.read_text(encoding="utf-8").splitlines() if ln.strip()]
        self.assertGreater(len(rows), 20)

        ops = {r["op"] for r in rows}
        self.assertIn("gen_ai.invoke_agent", ops)
        self.assertIn("gen_ai.execute_tool", ops)

        summary = summarize_spans(tracer.spans_path)
        self.assertEqual(len(summary["error_spans"]), 1)
        self.assertEqual(summary["error_spans"][0]["agent"], "courier")
        self.assertEqual(summary["error_spans"][0]["error_type"], "route_blocked")

        ids = {r["span_id"] for r in rows}
        for r in rows:
            if r["parent_span_id"] is not None:
                self.assertIn(r["parent_span_id"], ids)


if __name__ == "__main__":
    unittest.main()
