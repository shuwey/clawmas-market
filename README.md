# Clawmas Market 🎄

> **OpenClaw Challenge: Round 2** — Track: **A Clawmas Miracle** (`#openclawchallenge`)

**Clawmas Market** is a live, autonomous **four-agent holiday village micro-economy & crisis-response simulator** built on OpenClaw's multi-agent architecture. Four isolated agents—each with its own `SOUL.md`, `AGENTS.md`, and tool allowlist—coordinate through an atomic Python CLI tool (`skills/clawmas-market/bin/cm`) to craft toys, route an electric sleigh around blizzard snowdrifts, protect a hard 120-coin treasury reserve floor, and keep the village ledger violation-free.

No paid API keys are required to run or judge the full simulation.

---

## Architecture

```text
clawmas-market/
├── openclaw.json                    # 4 isolated OpenClaw agents + role-scoped tool policies
├── agents/
│   ├── mayor/{SOUL.md,AGENTS.md}    # Tick coordinator & priority dispatcher
│   ├── toymaker/{SOUL.md,AGENTS.md} # Supply chain, procurement & crafting
│   ├── courier/{SOUL.md,AGENTS.md}  # Sleigh logistics & snowdrift rerouting
│   └── auditor/{SOUL.md,AGENTS.md}  # Ledger integrity & town crier bulletins
├── skills/clawmas-market/
│   ├── SKILL.md                     # ClawHub-spec skill manifest
│   └── bin/cm                       # Atomic CLI tool (tempfile + fsync + os.replace)
├── engine/
│   ├── simulator.py                 # Multi-agent runner invoking real `cm` subprocess calls
│   └── render_dashboard.py          # Zero-CDN offline Mission Control HTML replay builder
├── tests/test_clawmas_market.py     # Automated unittest suite (guardrails + e2e)
└── run_demo.py                      # One-command runner for judges
```

## Quick Judge Test (10 Seconds, Zero API Keys)

Requires **Python 3.10+** (standard library only — zero `pip install` needed).

```bash
# 1. Run automated invariant & end-to-end tests
python3 -m unittest discover -s tests -v

# 2. Run a 6-tick crisis simulation (Blizzard -> Demand Spike -> Brass Shortage)
python3 run_demo.py --ticks 6 --seed 42 --state-dir ./data --out ./dashboard.html

# 3. Open dashboard.html in any browser and click "Play Demo"
```

### Verified Baseline Output (`seed=42`, `ticks=6`)
- **Orders delivered:** 5 / 5 (including bonus demand-spike order)
- **Orders expired:** 0
- **Blocked actions:** 1 (caught safely by `cm`, agent rerouted automatically)
- **Ledger violations:** 0
- **Final treasury:** 698 coins (started at 290, reserve floor 120)

## Connecting Live OpenClaw

1. Install OpenClaw (`npx openclaw@latest` or your existing Gateway on port `24254`).
2. Point OpenClaw at this workspace configuration:
   ```bash
   openclaw --config ./openclaw.json gateway start
   ```
3. Each agent workspace (`agents/<id>/`) loads the shared `clawmas-market` skill and calls `skills/clawmas-market/bin/cm` instead of mutating `data/world_state.json` directly.
4. Any OpenAI-compatible model endpoint (local Ollama / `llama-server` / hosted provider via Requesty) works seamlessly.

## License
MIT-0 (ClawHub compatible).
