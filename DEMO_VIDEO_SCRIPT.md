# Clawmas Market — 75-Second Demo Video Script & Shot List

> Target length: **60–90 seconds** (sweet spot: ~75s). Record at **1080p** with `dashboard.html` open in a clean browser window.

## Shot List & Voiceover

| Time | Visual on Screen | Narration / On-Screen Caption |
| --- | --- | --- |
| **0:00–0:10** | Full **Clawmas Market Mission Control** dashboard (`Event 1/29`), gentle snowfall, glowing Workshop node. | *"Most AI demos stop at a chatbot. Meet **Clawmas Market**—four isolated OpenClaw agents keeping a snowbound holiday village alive through real-time crises."* |
| **0:10–0:22** | Quick flash of `openclaw.json` + `skills/clawmas-market/SKILL.md` in editor (zoom on 4 agents & `cm` CLI). | *"Each agent—Mayor, Toymaker, Courier, and Auditor—has its own SOUL.md, tool allowlist, and zero direct write access to world state. Everything runs through `cm`, an atomic CLI ledger."* |
| **0:22–0:36** | Press **Play Demo** (1x speed). Watch **Tick 1**: crimson **Whiteout Blizzard** pill flashes, *Plaza Express* turns dashed red. | *"When a Whiteout Blizzard hits, Plaza Express shuts down. Watch Comet the Courier attempt the primary route—and get **BLOCKED** by our tool guardrail with exit code 2."* |
| **0:36–0:48** | Next event: Courier immediately reroutes along glowing blue **Ridge Bypass**; sleigh marker glides smoothly to **North Plaza**; treasury jumps `+95`. | *"Instead of hallucinating success, the agent reads the JSON error, reroutes via Ridge Bypass, and delivers the Solar Lantern on time."* |
| **0:48–1:02** | Switch speed to **2x** through Tick 3 (*Demand Spike*) & Tick 5 (*Brass Shortage*). Highlight sparkline climbing from `290` → `698` above the dashed `120` floor. | *"Through a midnight demand spike and a brass shortage, Pip buys only what's needed without breaching the 120-coin reserve floor, while Ledger Owl audits every single tick."* |
| **1:02–1:15** | Terminal split-screen running `python3 -m unittest discover -s tests -v` (`4/4 OK`) + final KPI strip: **5 Delivered • 0 Expired • 1 Blocked & Adapted • 0 Violations**. | *"Four tests, zero paid API keys, ten seconds to verify. Five delivered, zero violations. This is **Clawmas Market**—my **A Clawmas Miracle** entry for OpenClaw Challenge: Round 2."* |

## 给老大的中文录制小贴士（快速过审）
1. **打开 `clawmas_market_dashboard.html`**：建议浏览器按 `F11` 全屏或 `1280×720 / 1920×1080` 录制，页面自带飘雪、动画雪橇和回放条，画面非常抓眼球。
2. **节奏控制**：前 10 秒直接亮出可视化地图，0:22 点击 **Play Demo**，到暴风雪 **BLOCKED → Ridge Bypass 改道** 那一帧可以手动点 **Pause** 停 2 秒让评委看清右侧日志。
3. **无配音也行**：直接加英文字幕条（用上表最后一列文案）就能清晰传达信息；如果加英文旁白，节奏保持轻快自然。
4. **上传位置**：视频传到 YouTube（设为 Unlisted 或 Public）或 Loom，把链接填进 `DEV_SUBMISSION_POST.md` 的 `Demo` 占位处即可。
5. **截止时间**：**2026年12月23日 23:59 PST**，发布时务必带上 `#openclawchallenge` 标签并选定 **A Clawmas Miracle** 赛道。
