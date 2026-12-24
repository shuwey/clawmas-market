---
name: clawmas-market
description: Coordinate a four-agent autonomous holiday village economy with atomic ledger state, crisis recovery, sleigh routing, and strict policy auditing.
version: 1.0.0
metadata:
  openclaw:
    requires:
      bins:
        - python3
    envVars:
      - name: CLAWMAS_STATE_DIR
        required: false
        description: Directory holding world_state.json and trace.jsonl (defaults to ./data).
      - name: OPENAI_API_KEY
        required: false
        description: Optional API key when running live LLM agents instead of local deterministic simulation mode.
    emoji: "🎄"
    homepage: https://github.com/shuwey/clawmas-market
---

# Clawmas Market Skill

Use the `cm` CLI tool (`skills/clawmas-market/bin/cm`) to observe and mutate the shared holiday village simulation state. **Never edit `data/world_state.json` directly**—all state transitions must go through `cm`, which uses atomic write-and-replace and enforces ledger invariants.

## Available Commands

- `cm init [--seed 42]` — Reset the village world, orders, routes, and ledger.
- `cm status --json` — Read the current world snapshot (inventory, treasury, orders, routes, active crisis, invariants).
- `cm crisis <blizzard|shortage|demand_spike|rumor>` — Trigger a dynamic village crisis event.
- `cm craft --agent <id> --item <toy> --qty <n>` — Manufacture toys using workshop raw materials.
- `cm buy --agent <id> --material <mat> --qty <n>` — Purchase raw materials from the village market at live spot prices.
- `cm dispatch --agent <id> --order <order_id> --route <route_name>` — Assign the sleigh courier to deliver an order along a safe route.
- `cm tick --agent mayor` — Advance simulation time by one tick (updates prices, snowdrifts, sleigh transit, and order SLAs).
- `cm audit --agent auditor` — Verify zero negative stock, balanced treasury reserve, and generate a town crier bulletin.

## Coordination Protocol

1. **Mayor (`mayor`)** inspects `cm status`, announces priority orders, triggers `cm tick`, and delegates work.
2. **Toymaker (`toymaker`)** runs `cm buy` and `cm craft` to replenish depleted items before order SLAs expire.
3. **Courier (`courier`)** evaluates road snowdrifts and executes `cm dispatch` using unblocked or lower-risk routes.
4. **Auditor (`auditor`)** executes `cm audit` after every round to guarantee ledger integrity and flag anomalies.

## Error & Invariant Policy

If `cm` returns exit code `2`, an invariant or resource check blocked the action (for example: insufficient raw materials, blocked snowdrift route, or treasury reserve breach). Read the JSON `error` field, adapt your plan, and retry cleanly.
