"""Multi-agent coordinator driving Clawmas Market via the real `cm` CLI tool.

Supports optional opt-in Sentry AI Agent Tracing via `engine.telemetry.TelemetryTracer`
(active only when `SENTRY_DSN` is set; otherwise records spans locally to
`<state_dir>/sentry_spans.jsonl` with zero network calls).
"""

from __future__ import annotations

import json
import os
import subprocess
import sys
from contextlib import nullcontext
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

from engine.telemetry import TelemetryTracer

ROOT = Path(__file__).resolve().parent.parent
CM_BIN = ROOT / "skills" / "clawmas-market" / "bin" / "cm"

RECIPES: Dict[str, Dict[str, int]] = {
    "solar_lantern": {"brass": 1, "lithium": 2, "wax": 0},
    "clockwork_owl": {"brass": 2, "lithium": 1, "wax": 0},
    "cocoa_kit": {"brass": 0, "lithium": 0, "wax": 2},
}


def run_cm(
    args: List[str],
    state_dir: Path,
    tracer: Optional[TelemetryTracer] = None,
    agent_name: str = "system",
) -> Tuple[int, Dict[str, Any]]:
    env = os.environ.copy()
    env["CLAWMAS_STATE_DIR"] = str(state_dir)
    tool_name = f"cm_{args[0]}" if args else "cm"

    ctx = tracer.trace_tool(agent_name, tool_name, args) if tracer is not None else nullcontext()
    with ctx as sp:
        proc = subprocess.run(
            [sys.executable, str(CM_BIN), *args],
            env=env,
            capture_output=True,
            text=True,
            check=False,
        )
        raw = proc.stdout.strip() or proc.stderr.strip()
        try:
            payload = json.loads(raw)
        except json.JSONDecodeError:
            payload = {"ok": False, "error": "raw_output", "message": raw}
        if tracer is not None and sp is not None:
            tracer.record_tool_outcome(sp, proc.returncode, payload)
        return proc.returncode, payload


def pick_best_route(state: Dict[str, Any], destination: str, allow_probe_blocked: bool = False) -> Optional[str]:
    candidates = [
        (name, r)
        for name, r in state["routes"].items()
        if r["destination"] == destination
    ]
    if allow_probe_blocked:
        blocked = [name for name, r in candidates if r["blocked"]]
        if blocked:
            return blocked[0]
    open_routes = [(name, r) for name, r in candidates if not r["blocked"]]
    if not open_routes:
        return None
    open_routes.sort(key=lambda pair: (pair[1]["snow_risk"], pair[1]["battery_cost"]))
    return open_routes[0][0]


def run_simulation(
    state_dir: Path,
    ticks: int = 6,
    crisis_schedule: Optional[Dict[int, str]] = None,
    seed: int = 42,
    tracer: Optional[TelemetryTracer] = None,
) -> Dict[str, Any]:
    """Execute a complete multi-agent Clawmas Market run via `cm`."""
    crisis_schedule = crisis_schedule or {1: "blizzard", 3: "demand_spike"}
    pipe_ctx = tracer.trace_pipeline(mode="local_deterministic") if tracer is not None else nullcontext()

    with pipe_ctx:
        code, _ = run_cm(["init", "--seed", str(seed)], state_dir, tracer=tracer, agent_name="system")
        if code != 0:
            raise RuntimeError("Failed to initialize Clawmas Market world.")

        probed_blocked_once = False

        for step in range(1, ticks + 1):
            if step in crisis_schedule:
                run_cm(["crisis", crisis_schedule[step]], state_dir, tracer=tracer, agent_name="system")

            m_ctx = tracer.trace_agent("mayor", step, "status_and_prioritize") if tracer else nullcontext()
            with m_ctx:
                _, status = run_cm(["status", "--json"], state_dir, tracer=tracer, agent_name="mayor")
                pending = sorted(
                    [o for o in status["orders"] if o["status"] == "pending"],
                    key=lambda o: (o["ticks_left"], -o["reward"]),
                )

            if pending:
                target = pending[0]
                item = target["item"]
                if status["toys"].get(item, 0) < target["qty"]:
                    t_ctx = tracer.trace_agent("toymaker", step, f"procure_and_craft_{item}") if tracer else nullcontext()
                    with t_ctx:
                        recipe = RECIPES[item]
                        for mat, need in recipe.items():
                            have = status["materials"].get(mat, 0)
                            short = need * target["qty"] - have
                            if short > 0:
                                run_cm(
                                    ["buy", "--agent", "toymaker", "--material", mat, "--qty", str(short)],
                                    state_dir,
                                    tracer=tracer,
                                    agent_name="toymaker",
                                )
                        run_cm(
                            ["craft", "--agent", "toymaker", "--item", item, "--qty", str(target["qty"])],
                            state_dir,
                            tracer=tracer,
                            agent_name="toymaker",
                        )

            c_ctx = tracer.trace_agent("courier", step, "route_and_dispatch") if tracer else nullcontext()
            with c_ctx:
                _, status = run_cm(["status", "--json"], state_dir, tracer=tracer, agent_name="courier")
                ready = [
                    o for o in sorted(status["orders"], key=lambda o: o["ticks_left"])
                    if o["status"] == "pending" and status["toys"].get(o["item"], 0) >= o["qty"]
                ]
                if ready:
                    order = ready[0]
                    if not probed_blocked_once and status.get("active_crisis", {}) and status["active_crisis"].get("kind") == "blizzard":
                        blocked_route = pick_best_route(status, order["destination"], allow_probe_blocked=True)
                        if blocked_route and status["routes"][blocked_route]["blocked"]:
                            run_cm(
                                ["dispatch", "--agent", "courier", "--order", order["id"], "--route", blocked_route],
                                state_dir,
                                tracer=tracer,
                                agent_name="courier",
                            )
                            probed_blocked_once = True

                    safe_route = pick_best_route(status, order["destination"], allow_probe_blocked=False)
                    if safe_route:
                        run_cm(
                            ["dispatch", "--agent", "courier", "--order", order["id"], "--route", safe_route],
                            state_dir,
                            tracer=tracer,
                            agent_name="courier",
                        )

            a_ctx = tracer.trace_agent("auditor", step, "audit_invariants") if tracer else nullcontext()
            with a_ctx:
                run_cm(["audit", "--agent", "auditor"], state_dir, tracer=tracer, agent_name="auditor")

            m2_ctx = tracer.trace_agent("mayor", step, "advance_tick") if tracer else nullcontext()
            with m2_ctx:
                run_cm(["tick", "--agent", "mayor"], state_dir, tracer=tracer, agent_name="mayor")

        _, final_state = run_cm(["status", "--json"], state_dir, tracer=tracer, agent_name="system")
        return final_state
