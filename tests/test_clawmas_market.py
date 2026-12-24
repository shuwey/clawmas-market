"""Automated verification tests for Clawmas Market."""

from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path

from engine.simulator import run_cm, run_simulation


class TestClawmasMarket(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = tempfile.TemporaryDirectory(prefix="clawmas_test_")
        self.state_dir = Path(self.tmp.name)

    def tearDown(self) -> None:
        self.tmp.cleanup()

    def test_init_and_status(self) -> None:
        code, payload = run_cm(["init", "--seed", "7"], self.state_dir)
        self.assertEqual(code, 0)
        self.assertTrue(payload["ok"])
        code2, st = run_cm(["status", "--json"], self.state_dir)
        self.assertEqual(code2, 0)
        self.assertEqual(st["treasury"], 290)
        self.assertEqual(st["violations"], 0)

    def test_reserve_floor_guardrail(self) -> None:
        run_cm(["init"], self.state_dir)
        # Attempt to spend 240 coins (10 * lithium@24) -> drops treasury to 50 < 120 floor
        code, err = run_cm(["buy", "--agent", "toymaker", "--material", "lithium", "--qty", "10"], self.state_dir)
        self.assertEqual(code, 2)
        self.assertEqual(err["error"], "reserve_floor_violation")
        _, st = run_cm(["status", "--json"], self.state_dir)
        self.assertEqual(st["treasury"], 290)
        self.assertEqual(st["blocked_actions"], 1)

    def test_blizzard_blocks_primary_route_and_allows_bypass(self) -> None:
        run_cm(["init"], self.state_dir)
        run_cm(["crisis", "blizzard"], self.state_dir)
        # ORD-101 is solar_lantern to north_plaza (stock already 1)
        code_blocked, err = run_cm(
            ["dispatch", "--agent", "courier", "--order", "ORD-101", "--route", "plaza_express"],
            self.state_dir,
        )
        self.assertEqual(code_blocked, 2)
        self.assertEqual(err["error"], "route_blocked")

        code_ok, res = run_cm(
            ["dispatch", "--agent", "courier", "--order", "ORD-101", "--route", "ridge_bypass"],
            self.state_dir,
        )
        self.assertEqual(code_ok, 0)
        self.assertTrue(res["ok"])
        self.assertEqual(res["order"]["status"], "delivered")

    def test_end_to_end_simulation_zero_violations(self) -> None:
        final_state = run_simulation(
            state_dir=self.state_dir,
            ticks=6,
            crisis_schedule={1: "blizzard", 3: "demand_spike", 5: "shortage"},
            seed=42,
        )
        self.assertEqual(final_state["violations"], 0)
        self.assertGreaterEqual(final_state["delivered_count"], 3)
        self.assertGreaterEqual(final_state["treasury"], final_state["reserve_floor"])
        self.assertGreaterEqual(final_state["blocked_actions"], 1)

        trace_file = self.state_dir / "trace.jsonl"
        self.assertTrue(trace_file.exists())
        lines = [json.loads(line) for line in trace_file.read_text(encoding="utf-8").splitlines() if line.strip()]
        self.assertGreater(len(lines), 15)


if __name__ == "__main__":
    unittest.main()
