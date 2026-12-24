#!/usr/bin/env python3
"""One-command runner for Clawmas Market (OpenClaw Challenge: Round 2)."""

from __future__ import annotations

import argparse
from pathlib import Path

from engine.render_dashboard import render_html
from engine.simulator import run_simulation


def main() -> None:
    parser = argparse.ArgumentParser(description="Run Clawmas Market multi-agent demo.")
    parser.add_argument("--ticks", type=int, default=6)
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--state-dir", type=Path, default=Path("./data"))
    parser.add_argument("--out", type=Path, default=Path("./dashboard.html"))
    args = parser.parse_args()

    state_dir = args.state_dir.resolve()
    crisis_schedule = {1: "blizzard", 3: "demand_spike", 5: "shortage"}
    final_state = run_simulation(
        state_dir=state_dir,
        ticks=args.ticks,
        crisis_schedule=crisis_schedule,
        seed=args.seed,
    )
    out_path = render_html(state_dir=state_dir, output_path=args.out.resolve())

    print("=== Clawmas Market Run Complete ===")
    print(f"Ticks run        : {final_state['tick']}")
    print(f"Orders delivered : {final_state['delivered_count']}")
    print(f"Orders expired   : {final_state['expired_count']}")
    print(f"Blocked actions  : {final_state['blocked_actions']} (caught safely by cm)")
    print(f"Violations       : {final_state['violations']}")
    print(f"Final treasury   : {final_state['treasury']} coins (floor {final_state['reserve_floor']})")
    print(f"Dashboard HTML   : {out_path}")


if __name__ == "__main__":
    main()
