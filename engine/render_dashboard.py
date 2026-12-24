"""Render a self-contained, interactive Clawmas Market Mission Control dashboard."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Dict, List


HTML_TEMPLATE = r"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8" />
<meta name="viewport" content="width=device-width, initial-scale=1.0" />
<title>Clawmas Market — OpenClaw Multi-Agent Mission Control</title>
<style>
  :root {
    --bg: #071216;
    --bg2: #0d1f25;
    --panel: rgba(14, 31, 38, 0.88);
    --border: rgba(148, 210, 198, 0.16);
    --text: #ecf6f5;
    --muted: #8fb0ad;
    --amber: #f6b24c;
    --mint: #38d9a9;
    --sky: #60c5f1;
    --rose: #fb7185;
    --violet: #c084fc;
  }
  * { box-sizing: border-box; margin: 0; padding: 0; }
  body {
    font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, "Helvetica Neue", Arial, sans-serif;
    background: radial-gradient(circle at 20% 0%, #133138 0%, var(--bg) 55%);
    color: var(--text);
    min-height: 100vh;
    overflow-x: hidden;
  }
  #snow-canvas {
    position: fixed;
    inset: 0;
    pointer-events: none;
    z-index: 0;
    opacity: 0.45;
  }
  .shell {
    position: relative;
    z-index: 1;
    max-width: 1260px;
    margin: 0 auto;
    padding: 18px 20px 32px;
  }
  header {
    display: flex;
    flex-wrap: wrap;
    align-items: center;
    justify-content: space-between;
    gap: 12px;
    margin-bottom: 14px;
  }
  .brand {
    display: flex;
    align-items: center;
    gap: 12px;
  }
  .logo {
    width: 42px;
    height: 42px;
    border-radius: 12px;
    background: linear-gradient(135deg, #1b4d44, #0f2f38);
    border: 1px solid rgba(246, 178, 76, 0.45);
    display: grid;
    place-items: center;
    font-size: 22px;
    box-shadow: 0 0 24px rgba(246, 178, 76, 0.16);
  }
  h1 {
    font-size: 21px;
    font-weight: 700;
    letter-spacing: -0.02em;
  }
  .subtitle {
    font-size: 12px;
    color: var(--muted);
    margin-top: 2px;
  }
  .badges {
    display: flex;
    gap: 8px;
    align-items: center;
    flex-wrap: wrap;
  }
  .pill {
    font-size: 11px;
    font-weight: 600;
    padding: 5px 10px;
    border-radius: 999px;
    border: 1px solid var(--border);
    background: rgba(16, 40, 48, 0.8);
    color: var(--muted);
  }
  .pill.track { color: var(--amber); border-color: rgba(246, 178, 76, 0.38); }
  .pill.crisis { color: #ffe4e8; background: rgba(251, 113, 133, 0.2); border-color: rgba(251, 113, 133, 0.55); animation: pulse 1.8s infinite; }
  .pill.calm { color: var(--mint); border-color: rgba(56, 217, 169, 0.35); }
  @keyframes pulse { 0%, 100% { opacity: 1; } 50% { opacity: 0.72; } }

  /* Controls */
  .controls {
    display: flex;
    flex-wrap: wrap;
    align-items: center;
    gap: 10px;
    background: var(--panel);
    border: 1px solid var(--border);
    border-radius: 14px;
    padding: 10px 14px;
    margin-bottom: 14px;
    backdrop-filter: blur(8px);
  }
  button {
    background: #14323b;
    color: var(--text);
    border: 1px solid var(--border);
    border-radius: 8px;
    padding: 6px 12px;
    font-size: 12px;
    font-weight: 600;
    cursor: pointer;
    transition: background 0.15s, border-color 0.15s;
  }
  button:hover { background: #1d4652; border-color: rgba(246, 178, 76, 0.45); }
  button.primary {
    background: linear-gradient(135deg, #f6b24c, #e5932b);
    color: #0b1619;
    border-color: transparent;
  }
  button.primary:hover { filter: brightness(1.06); }
  .scrubber-wrap {
    flex: 1;
    min-width: 180px;
    display: flex;
    align-items: center;
    gap: 10px;
  }
  input[type=range] {
    flex: 1;
    accent-color: var(--amber);
    cursor: pointer;
  }
  .step-counter {
    font-size: 12px;
    font-variant-numeric: tabular-nums;
    color: var(--muted);
    min-width: 82px;
    text-align: right;
  }

  /* KPI Strip */
  .kpis {
    display: grid;
    grid-template-columns: repeat(5, minmax(0, 1fr));
    gap: 10px;
    margin-bottom: 14px;
  }
  .kpi {
    background: var(--panel);
    border: 1px solid var(--border);
    border-radius: 12px;
    padding: 11px 14px;
  }
  .kpi-label { font-size: 11px; color: var(--muted); text-transform: uppercase; letter-spacing: 0.04em; }
  .kpi-val { font-size: 22px; font-weight: 700; margin-top: 4px; font-variant-numeric: tabular-nums; }
  .kpi-sub { font-size: 11px; color: var(--muted); margin-top: 2px; }
  .val-mint { color: var(--mint); }
  .val-amber { color: var(--amber); }
  .val-rose { color: var(--rose); }
  .val-sky { color: var(--sky); }

  /* Main Grid */
  .grid {
    display: grid;
    grid-template-columns: 1.18fr 1fr;
    gap: 14px;
  }
  .card {
    background: var(--panel);
    border: 1px solid var(--border);
    border-radius: 14px;
    padding: 14px;
    backdrop-filter: blur(8px);
  }
  .card-title {
    font-size: 12px;
    font-weight: 700;
    text-transform: uppercase;
    letter-spacing: 0.06em;
    color: var(--muted);
    display: flex;
    justify-content: space-between;
    align-items: center;
    margin-bottom: 10px;
  }

  /* Village Map */
  .map-box {
    background: radial-gradient(circle at 50% 45%, #122c35 0%, #09171d 100%);
    border: 1px solid rgba(148, 210, 198, 0.14);
    border-radius: 12px;
    overflow: hidden;
    margin-bottom: 12px;
  }
  svg#village-map { display: block; width: 100%; height: 270px; }
  .route-label { font-size: 10px; fill: #a6c9c5; font-weight: 600; }
  .node-label { font-size: 12px; fill: #ecf6f5; font-weight: 700; }
  .node-sub { font-size: 10px; fill: #8fb0ad; }
  #sleigh-marker { transition: transform 0.55s cubic-bezier(0.22, 1, 0.36, 1); }

  /* Stock & Sparkline */
  .subgrid {
    display: grid;
    grid-template-columns: 1fr 1fr;
    gap: 12px;
  }
  .bar-row {
    display: flex;
    align-items: center;
    justify-content: space-between;
    font-size: 12px;
    margin-bottom: 6px;
    gap: 8px;
  }
  .bar-track {
    flex: 1;
    height: 7px;
    background: rgba(255,255,255,0.07);
    border-radius: 99px;
    overflow: hidden;
  }
  .bar-fill { height: 100%; border-radius: 99px; transition: width 0.35s ease; }

  /* Agents Row */
  .agents-row {
    display: grid;
    grid-template-columns: repeat(4, 1fr);
    gap: 8px;
    margin-bottom: 12px;
  }
  .agent-chip {
    border: 1px solid var(--border);
    background: rgba(10, 24, 30, 0.85);
    border-radius: 10px;
    padding: 8px 9px;
    transition: all 0.25s ease;
  }
  .agent-chip.active {
    border-color: var(--amber);
    box-shadow: 0 0 16px rgba(246, 178, 76, 0.22);
    background: rgba(246, 178, 76, 0.08);
  }
  .agent-name { font-size: 11px; font-weight: 700; display: flex; align-items: center; gap: 5px; }
  .agent-role { font-size: 10px; color: var(--muted); margin-top: 2px; }

  /* Tool Trace */
  .trace-list {
    height: 255px;
    overflow-y: auto;
    display: flex;
    flex-direction: column;
    gap: 6px;
    padding-right: 4px;
  }
  .trace-item {
    border: 1px solid rgba(148, 210, 198, 0.12);
    background: rgba(7, 18, 22, 0.72);
    border-radius: 9px;
    padding: 8px 10px;
    font-size: 12px;
  }
  .trace-item.current { border-color: rgba(246, 178, 76, 0.55); background: rgba(246, 178, 76, 0.06); }
  .trace-item.blocked { border-left: 3px solid var(--rose); }
  .trace-item.alert { border-left: 3px solid var(--amber); }
  .trace-item.ok { border-left: 3px solid var(--mint); }
  .trace-head {
    display: flex;
    justify-content: space-between;
    align-items: center;
    gap: 8px;
    margin-bottom: 3px;
    font-family: ui-monospace, SFMono-Regular, Menlo, Consolas, monospace;
    font-size: 11px;
  }
  .tag-agent { font-weight: 700; }
  .tag-mayor { color: var(--amber); }
  .tag-toymaker { color: var(--sky); }
  .tag-courier { color: var(--mint); }
  .tag-auditor { color: var(--violet); }
  .tag-system { color: #cbd5e1; }
  .status-badge {
    font-size: 10px;
    font-weight: 700;
    padding: 1px 6px;
    border-radius: 4px;
    text-transform: uppercase;
  }
  .st-ok { background: rgba(56, 217, 169, 0.18); color: var(--mint); }
  .st-blocked { background: rgba(251, 113, 133, 0.22); color: var(--rose); }
  .st-alert { background: rgba(246, 178, 76, 0.22); color: var(--amber); }
  .trace-summary { color: #d6e7e5; line-height: 1.38; font-size: 11.5px; }

  /* Orders & Bulletin */
  .orders-grid {
    display: grid;
    grid-template-columns: repeat(2, 1fr);
    gap: 8px;
    margin-top: 10px;
  }
  .order-card {
    background: rgba(8, 20, 25, 0.78);
    border: 1px solid rgba(148, 210, 198, 0.14);
    border-radius: 9px;
    padding: 8px 10px;
    font-size: 11.5px;
  }
  .order-card.delivered { border-color: rgba(56, 217, 169, 0.42); opacity: 0.9; }
  .order-card.expired { border-color: rgba(251, 113, 133, 0.5); }
  .bulletin {
    margin-top: 12px;
    padding: 9px 12px;
    border-radius: 10px;
    background: rgba(192, 132, 252, 0.08);
    border: 1px solid rgba(192, 132, 252, 0.28);
    font-size: 12px;
    color: #efe2ff;
  }
  .bulletin strong { color: var(--violet); }
  footer {
    margin-top: 14px;
    display: flex;
    justify-content: space-between;
    flex-wrap: wrap;
    gap: 8px;
    font-size: 11px;
    color: var(--muted);
  }
  @media (max-width: 960px) {
    .grid { grid-template-columns: 1fr; }
    .kpis { grid-template-columns: repeat(2, 1fr); }
    .agents-row { grid-template-columns: repeat(2, 1fr); }
  }
</style>
</head>
<body>
<canvas id="snow-canvas"></canvas>
<div class="shell">
  <header>
    <div class="brand">
      <div class="logo">🎄</div>
      <div>
        <h1>Clawmas Market — Mission Control</h1>
        <div class="subtitle">4 isolated OpenClaw agents • Atomic ledger CLI (`cm`) • Zero paid API keys required</div>
      </div>
    </div>
    <div class="badges">
      <span class="pill track">✨ A Clawmas Miracle</span>
      <span id="crisis-pill" class="pill calm">Calm skies</span>
    </div>
  </header>

  <div class="controls">
    <button id="btn-play" class="primary">▶ Play Demo</button>
    <button id="btn-prev">◀ Step</button>
    <button id="btn-next">Step ▶</button>
    <button id="btn-speed">Speed: 1x</button>
    <button id="btn-reset">↺ Reset</button>
    <div class="scrubber-wrap">
      <input id="scrubber" type="range" min="0" max="0" value="0" />
      <span id="step-counter" class="step-counter">Event 1/1</span>
    </div>
  </div>

  <div class="kpis">
    <div class="kpi">
      <div class="kpi-label">Simulation Tick</div>
      <div id="kpi-tick" class="kpi-val val-sky">0</div>
      <div class="kpi-sub">Discrete world clock</div>
    </div>
    <div class="kpi">
      <div class="kpi-label">Orders Delivered</div>
      <div id="kpi-delivered" class="kpi-val val-mint">0</div>
      <div id="kpi-pending" class="kpi-sub">0 pending</div>
    </div>
    <div class="kpi">
      <div class="kpi-label">Treasury</div>
      <div id="kpi-treasury" class="kpi-val val-amber">290</div>
      <div id="kpi-floor" class="kpi-sub">Reserve floor: 120</div>
    </div>
    <div class="kpi">
      <div class="kpi-label">Sleigh Battery</div>
      <div id="kpi-battery" class="kpi-val val-sky">100%</div>
      <div id="kpi-location" class="kpi-sub">At Workshop</div>
    </div>
    <div class="kpi">
      <div class="kpi-label">Ledger Guardrails</div>
      <div id="kpi-violations" class="kpi-val val-mint">0</div>
      <div id="kpi-blocked" class="kpi-sub">0 blocked & adapted</div>
    </div>
  </div>

  <div class="grid">
    <!-- Left Column: Village Map + Inventory + Sparkline -->
    <div class="card">
      <div class="card-title">
        <span>Holiday Village Logistics Graph</span>
        <span id="route-status-text" style="color:var(--mint)">All routes open</span>
      </div>
      <div class="map-box">
        <svg id="village-map" viewBox="0 0 600 260" aria-label="Village map">
          <!-- Subtle grid -->
          <defs>
            <pattern id="grid" width="30" height="30" patternUnits="userSpaceOnUse">
              <path d="M 30 0 L 0 0 0 30" fill="none" stroke="rgba(148,210,198,0.05)" stroke-width="1"/>
            </pattern>
            <filter id="glow"><feGaussianBlur stdDeviation="3.5" result="blur"/><feMerge><feMergeNode in="blur"/><feMergeNode in="SourceGraphic"/></feMerge></filter>
          </defs>
          <rect width="600" height="260" fill="url(#grid)" />

          <!-- Routes -->
          <path id="r-plaza_express" d="M 110 135 Q 245 78 360 66" fill="none" stroke="#38d9a9" stroke-width="3" opacity="0.7" />
          <text x="200" y="75" class="route-label">Plaza Express (18%)</text>

          <path id="r-ridge_bypass" d="M 110 135 Q 245 14 360 66" fill="none" stroke="#60c5f1" stroke-width="3" opacity="0.7" />
          <text x="210" y="34" class="route-label">Ridge Bypass (26%)</text>

          <path id="r-harbor_loop" d="M 110 135 Q 275 155 495 130" fill="none" stroke="#38d9a9" stroke-width="3" opacity="0.7" />
          <text x="285" y="138" class="route-label">Harbor Loop (22%)</text>

          <path id="r-pine_trail" d="M 110 135 Q 225 215 365 210" fill="none" stroke="#38d9a9" stroke-width="3" opacity="0.7" />
          <text x="195" y="218" class="route-label">Pine Trail (24%)</text>

          <path id="r-lantern_bridge" d="M 110 135 Q 250 250 365 210" fill="none" stroke="#f6b24c" stroke-width="3" opacity="0.7" />
          <text x="220" y="246" class="route-label">Lantern Bridge (30%)</text>

          <!-- District Nodes -->
          <g transform="translate(110,135)">
            <circle r="24" fill="#13333c" stroke="#f6b24c" stroke-width="2.5" filter="url(#glow)" />
            <text y="6" text-anchor="middle" font-size="18">🏭</text>
            <text y="42" text-anchor="middle" class="node-label">Workshop</text>
            <text y="54" text-anchor="middle" class="node-sub">Charger & Crafting</text>
          </g>
          <g transform="translate(360,66)">
            <circle r="21" fill="#13333c" stroke="#60c5f1" stroke-width="2" />
            <text y="6" text-anchor="middle" font-size="16">🏛️</text>
            <text y="36" text-anchor="middle" class="node-label">North Plaza</text>
          </g>
          <g transform="translate(495,130)">
            <circle r="21" fill="#13333c" stroke="#38d9a9" stroke-width="2" />
            <text y="6" text-anchor="middle" font-size="16">⚓</text>
            <text y="36" text-anchor="middle" class="node-label">Harbor Dock</text>
          </g>
          <g transform="translate(365,210)">
            <circle r="21" fill="#13333c" stroke="#c084fc" stroke-width="2" />
            <text y="6" text-anchor="middle" font-size="16">🌲</text>
            <text y="36" text-anchor="middle" class="node-label">Pine Ridge</text>
          </g>

          <!-- Animated Sleigh Marker -->
          <g id="sleigh-marker" transform="translate(110,135)">
            <circle r="13" fill="rgba(246,178,76,0.28)" stroke="#f6b24c" stroke-width="1.5" />
            <text y="5" text-anchor="middle" font-size="14">🛷</text>
          </g>
        </svg>
      </div>

      <div class="subgrid">
        <div>
          <div class="card-title"><span>Materials & Spot Prices</span></div>
          <div id="materials-panel"></div>
          <div class="card-title" style="margin-top:10px;"><span>Finished Toy Stock</span></div>
          <div id="toys-panel"></div>
        </div>
        <div>
          <div class="card-title"><span>Treasury vs. Reserve Floor</span></div>
          <svg id="treasury-spark" viewBox="0 0 260 110" style="width:100%;height:110px;background:rgba(7,18,22,0.7);border-radius:10px;border:1px solid rgba(148,210,198,0.12)"></svg>
          <div style="font-size:10.5px;color:var(--muted);margin-top:5px;">
            Dashed line = hard 120-coin floor enforced atomically by <code>cm</code>.
          </div>
        </div>
      </div>

      <div class="orders-grid" id="orders-panel"></div>
    </div>

    <!-- Right Column: Agents + Tool Trace + Bulletin -->
    <div class="card">
      <div class="card-title">
        <span>OpenClaw Agent Fleet</span>
        <span style="color:var(--amber)">openclaw.json</span>
      </div>
      <div class="agents-row">
        <div id="ag-mayor" class="agent-chip">
          <div class="agent-name">🎅 Mayor</div>
          <div class="agent-role">Coordinator</div>
        </div>
        <div id="ag-toymaker" class="agent-chip">
          <div class="agent-name">🧝 Toymaker</div>
          <div class="agent-role">Supply & Craft</div>
        </div>
        <div id="ag-courier" class="agent-chip">
          <div class="agent-name">🦌 Courier</div>
          <div class="agent-role">Sleigh Routing</div>
        </div>
        <div id="ag-auditor" class="agent-chip">
          <div class="agent-name">🦉 Auditor</div>
          <div class="agent-role">Policy Guardian</div>
        </div>
      </div>

      <div class="card-title">
        <span>Live Tool-Call Trace (<code>trace.jsonl</code>)</span>
        <span id="trace-count" style="color:var(--sky)">0 events</span>
      </div>
      <div id="trace-list" class="trace-list"></div>

      <div id="bulletin-box" class="bulletin">
        <strong>🦉 Ledger Owl Bulletin:</strong> Initializing...
      </div>
    </div>
  </div>

  <footer>
    <span>Built for <strong>OpenClaw Challenge: Round 2</strong> (#openclawchallenge) • Track: A Clawmas Miracle</span>
    <span>Atomic state writes via <code>tempfile + fsync + os.replace</code> • Zero external CDNs</span>
  </footer>
</div>

<script>
const EVENTS = __EVENTS_JSON__;

const NODE_POS = {
  workshop: [110, 135],
  north_plaza: [360, 66],
  harbor_dock: [495, 130],
  pine_ridge: [365, 210],
};

let idx = 0;
let timer = null;
let speed = 1;

const $ = (id) => document.getElementById(id);

function niceName(slug) {
  return slug.replace(/_/g, ' ').replace(/\b\w/g, (c) => c.toUpperCase());
}

function renderSparkline(history, floor) {
  const svg = $('treasury-spark');
  const w = 260, h = 110, pad = 12;
  const maxV = Math.max(...history, floor + 100, 320);
  const minV = Math.min(...history, floor - 20, 80);
  const scaleX = (i) => history.length === 1 ? w / 2 : pad + (i / (history.length - 1)) * (w - pad * 2);
  const scaleY = (v) => h - pad - ((v - minV) / (maxV - minV)) * (h - pad * 2);

  const floorY = scaleY(floor);
  const pts = history.map((v, i) => `${scaleX(i).toFixed(1)},${scaleY(v).toFixed(1)}`).join(' ');
  const last = history[history.length - 1];
  const lx = scaleX(history.length - 1), ly = scaleY(last);

  svg.innerHTML = `
    <line x1="${pad}" y1="${floorY}" x2="${w - pad}" y2="${floorY}" stroke="#fb7185" stroke-width="1.2" stroke-dasharray="4 3" />
    <text x="${w - pad - 2}" y="${floorY - 4}" text-anchor="end" font-size="9" fill="#fb7185">floor ${floor}</text>
    <polyline points="${pts}" fill="none" stroke="#f6b24c" stroke-width="2.4" stroke-linejoin="round" stroke-linecap="round" />
    <circle cx="${lx}" cy="${ly}" r="3.8" fill="#f6b24c" />
    <text x="${pad}" y="13" font-size="10" fill="#ecf6f5" font-weight="700">${last} coins</text>
  `;
}

function renderState(i) {
  idx = Math.max(0, Math.min(EVENTS.length - 1, i));
  const ev = EVENTS[idx];
  const st = ev.snapshot;

  $('scrubber').value = idx;
  $('step-counter').textContent = `Event ${idx + 1}/${EVENTS.length}`;
  $('kpi-tick').textContent = st.tick;
  $('kpi-delivered').textContent = st.delivered_count;
  const pendingCount = st.orders.filter(o => o.status === 'pending').length;
  $('kpi-pending').textContent = `${pendingCount} pending • ${st.expired_count} expired`;
  $('kpi-treasury').textContent = `${st.treasury}`;
  $('kpi-floor').textContent = `Reserve floor: ${st.reserve_floor}`;
  $('kpi-battery').textContent = `${st.sleigh.battery}%`;
  $('kpi-location').textContent = `At ${niceName(st.sleigh.location)}`;
  $('kpi-violations').textContent = st.violations;
  $('kpi-blocked').textContent = `${st.blocked_actions} blocked & adapted`;

  // Crisis pill
  const cp = $('crisis-pill');
  if (st.active_crisis) {
    cp.textContent = `⚠ ${st.active_crisis.label} (${st.active_crisis.ticks_remaining}t)`;
    cp.className = 'pill crisis';
  } else {
    cp.textContent = '✓ Calm skies';
    cp.className = 'pill calm';
  }

  // Routes
  let blockedAny = 0;
  Object.entries(st.routes).forEach(([name, info]) => {
    const el = $('r-' + name);
    if (!el) return;
    if (info.blocked) {
      blockedAny++;
      el.setAttribute('stroke', '#fb7185');
      el.setAttribute('stroke-dasharray', '6 5');
      el.setAttribute('stroke-width', '3.5');
    } else if (st.sleigh.last_route === name) {
      el.setAttribute('stroke', '#f6b24c');
      el.setAttribute('stroke-dasharray', 'none');
      el.setAttribute('stroke-width', '4.2');
    } else {
      el.setAttribute('stroke', name === 'ridge_bypass' ? '#60c5f1' : '#38d9a9');
      el.setAttribute('stroke-dasharray', 'none');
      el.setAttribute('stroke-width', '2.8');
    }
  });
  $('route-status-text').textContent = blockedAny > 0 ? `${blockedAny} route(s) blocked — rerouting` : 'All routes open';
  $('route-status-text').style.color = blockedAny > 0 ? 'var(--rose)' : 'var(--mint)';

  // Sleigh marker
  const [sx, sy] = NODE_POS[st.sleigh.location] || NODE_POS.workshop;
  $('sleigh-marker').setAttribute('transform', `translate(${sx}, ${sy - 26})`);

  // Materials
  const matColors = { brass: '#f6b24c', lithium: '#60c5f1', wax: '#c084fc' };
  $('materials-panel').innerHTML = Object.entries(st.materials).map(([m, qty]) => {
    const pct = Math.min(100, qty * 12);
    return `
      <div class="bar-row">
        <span style="min-width:68px;color:var(--text)">${niceName(m)}</span>
        <div class="bar-track"><div class="bar-fill" style="width:${pct}%;background:${matColors[m]}"></div></div>
        <span style="min-width:68px;text-align:right;font-variant-numeric:tabular-nums;color:var(--muted)">${qty} • ${st.prices[m]}¢</span>
      </div>`;
  }).join('');

  // Toys
  $('toys-panel').innerHTML = Object.entries(st.toys).map(([t, qty]) => {
    const pct = Math.min(100, qty * 33);
    return `
      <div class="bar-row">
        <span style="min-width:96px;color:var(--text)">${niceName(t)}</span>
        <div class="bar-track"><div class="bar-fill" style="width:${pct}%;background:#38d9a9"></div></div>
        <span style="min-width:26px;text-align:right;font-variant-numeric:tabular-nums;color:var(--mint)">${qty}</span>
      </div>`;
  }).join('');

  renderSparkline(st.treasury_history, st.reserve_floor);

  // Orders
  $('orders-panel').innerHTML = st.orders.map(o => {
    const icon = o.status === 'delivered' ? '✅' : (o.status === 'expired' ? '❌' : '📦');
    return `
      <div class="order-card ${o.status}">
        <div style="display:flex;justify-content:space-between;font-weight:700;">
          <span>${icon} ${o.id}</span>
          <span style="color:var(--amber)">+${o.reward}¢</span>
        </div>
        <div style="color:var(--muted);margin-top:2px;">
          ${niceName(o.item)} → ${niceName(o.destination)} • ${o.status === 'pending' ? `SLA ${o.ticks_left}t` : o.status}
        </div>
      </div>`;
  }).join('');

  // Active agent highlight
  ['mayor', 'toymaker', 'courier', 'auditor'].forEach(a => {
    $('ag-' + a).classList.toggle('active', ev.agent === a);
  });

  // Trace list up to current index (newest first)
  const slice = EVENTS.slice(0, idx + 1).reverse();
  $('trace-count').textContent = `${slice.length}/${EVENTS.length} events`;
  $('trace-list').innerHTML = slice.map((item, k) => {
    const cls = item.status === 'blocked' ? 'blocked' : (item.status === 'alert' ? 'alert' : 'ok');
    const bCls = item.status === 'blocked' ? 'st-blocked' : (item.status === 'alert' ? 'st-alert' : 'st-ok');
    const cur = k === 0 ? 'current' : '';
    return `
      <div class="trace-item ${cls} ${cur}">
        <div class="trace-head">
          <span><span class="tag-agent tag-${item.agent}">[${item.agent}]</span> <code>${item.tool}</code></span>
          <span class="status-badge ${bCls}">${item.status}</span>
        </div>
        <div class="trace-summary">${item.summary}</div>
      </div>`;
  }).join('');

  // Bulletin
  const lastB = st.bulletins[st.bulletins.length - 1];
  $('bulletin-box').innerHTML = `<strong>🦉 Ledger Owl Bulletin:</strong> ${lastB ? lastB.text : 'Ready.'}`;
}

function stopTimer() {
  if (timer) { clearInterval(timer); timer = null; }
  $('btn-play').textContent = '▶ Play Demo';
}

function togglePlay() {
  if (timer) { stopTimer(); return; }
  if (idx >= EVENTS.length - 1) idx = 0;
  $('btn-play').textContent = '⏸ Pause';
  timer = setInterval(() => {
    if (idx < EVENTS.length - 1) {
      renderState(idx + 1);
    } else {
      stopTimer();
    }
  }, Math.round(950 / speed));
}

$('scrubber').max = Math.max(0, EVENTS.length - 1);
$('btn-play').onclick = togglePlay;
$('btn-prev').onclick = () => { stopTimer(); renderState(idx - 1); };
$('btn-next').onclick = () => { stopTimer(); renderState(idx + 1); };
$('btn-reset').onclick = () => { stopTimer(); renderState(0); };
$('btn-speed').onclick = () => {
  speed = speed === 1 ? 2 : 1;
  $('btn-speed').textContent = `Speed: ${speed}x`;
  if (timer) { stopTimer(); togglePlay(); }
};
$('scrubber').oninput = (e) => { stopTimer(); renderState(Number(e.target.value)); };

// Subtle ambient snowfall
(function snow() {
  const c = $('snow-canvas');
  const ctx = c.getContext('2d');
  let W = c.width = window.innerWidth, H = c.height = window.innerHeight;
  const flakes = Array.from({ length: 48 }, () => ({
    x: Math.random() * W, y: Math.random() * H,
    r: 1 + Math.random() * 2.2, v: 0.35 + Math.random() * 0.9,
    d: (Math.random() - 0.5) * 0.4
  }));
  window.addEventListener('resize', () => { W = c.width = window.innerWidth; H = c.height = window.innerHeight; });
  function draw() {
    ctx.clearRect(0, 0, W, H);
    ctx.fillStyle = 'rgba(226, 244, 243, 0.72)';
    for (const f of flakes) {
      ctx.beginPath(); ctx.arc(f.x, f.y, f.r, 0, Math.PI * 2); ctx.fill();
      f.y += f.v; f.x += f.d;
      if (f.y > H) { f.y = -4; f.x = Math.random() * W; }
      if (f.x > W) f.x = 0; if (f.x < 0) f.x = W;
    }
    requestAnimationFrame(draw);
  }
  draw();
})();

renderState(0);
</script>
</body>
</html>
"""


def render_html(state_dir: Path, output_path: Path) -> Path:
    trace_file = state_dir / "trace.jsonl"
    events: List[Dict[str, Any]] = []
    for line in trace_file.read_text(encoding="utf-8").splitlines():
        if line.strip():
            events.append(json.loads(line))
    events_json = json.dumps(events)
    html = HTML_TEMPLATE.replace("__EVENTS_JSON__", events_json)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(html, encoding="utf-8")
    return output_path
