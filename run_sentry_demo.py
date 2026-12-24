#!/usr/bin/env python3
"""Run Clawmas Market with opt-in Sentry AI Agent Tracing instrumentation."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

from engine.render_dashboard import render_html
from engine.simulator import run_simulation
from engine.telemetry import TelemetryTracer, summarize_spans


def main() -> None:
    parser = argparse.ArgumentParser(description="Run Clawmas Market with Sentry Agent Tracing.")
    parser.add_argument("--ticks", type=int, default=6)
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--state-dir", type=Path, default=Path("./data"))
    parser.add_argument("--out", type=Path, default=Path("./dashboard.html"))
    args = parser.parse_args()

    state_dir = args.state_dir.resolve()
    tracer = TelemetryTracer(state_dir=state_dir)
    crisis_schedule = {1: "blizzard", 3: "demand_spike", 5: "shortage"}

    final_state = run_simulation(
        state_dir=state_dir,
        ticks=args.ticks,
        crisis_schedule=crisis_schedule,
        seed=args.seed,
        tracer=tracer,
    )
    tracer.flush()
    out_path = render_html(state_dir=state_dir, output_path=args.out.resolve())
    summary = summarize_spans(tracer.spans_path)

    mode_label = "LIVE Sentry (SENTRY_DSN detected)" if tracer.sentry_enabled else "LOCAL DRY-RUN (set SENTRY_DSN to export live)"
    print("=== Clawmas Market + Sentry Agent Tracing ===")
    print(f"Telemetry mode   : {mode_label}")
    print(f"Trace ID         : {tracer.trace_id}")
    print(f"Total spans      : {summary['total_spans']} ({summary['tool_spans']} tool calls)")
    print(f"Error/blocked    : {len(summary['error_spans'])} -> {json.dumps(summary['error_spans'])}")
    print(f"Per-agent spans  : {json.dumps(summary['by_agent'])}")
    print(f"Orders delivered : {final_state['delivered_count']} | Violations: {final_state['violations']} | Treasury: {final_state['treasury']}")
    print(f"Span log         : {tracer.spans_path}")
    print(f"Dashboard HTML   : {out_path}")


if __name__ == "__main__":
    main()
