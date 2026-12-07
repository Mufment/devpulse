<div align="center">

# 📡 DevPulse

**The daily signal for developers, without the noise.**

An autonomous tech-intelligence pipeline that ingests Hacker News, GitHub and DEV Community every day,
archives every snapshot as versioned data and publishes a fresh digest. Runs on its own.

![pipeline](https://img.shields.io/badge/pipeline-autonomous-22c55e)
![runs](https://img.shields.io/badge/runs-daily-0ea5e9)
![python](https://img.shields.io/badge/python-stdlib%20only-3776ab)
![license](https://img.shields.io/badge/license-MIT-a855f7)

</div>

---

## Today's Pulse

<!-- PULSE:START -->
**Last pulse:** 2026-12-07 16:50 UTC · **Streak:** 1 days · **Signals archived:** 40

### ⭐ Rising repos this week

- [Garume/MeatMotion](https://github.com/Garume/MeatMotion) · ★ 154 · C# — Fast, seekable tweens and sequences for Unity 6.3+, with a LitMotion-compatible API. Open source, MIT.
- [cjakey188-sketch/CCMonitor](https://github.com/cjakey188-sketch/CCMonitor) · ★ 146 · C# — 面向 Claude Code CLI 开发者的原生防漏哨兵与 IP 纯净度检测面板（macOS Liquid Glass & Windows）| Native anti-leak sentinel, IP     purity & STUN/DNS audit, and process kill-switch for Claude Code CLI.
- [shanselman/opencalendarcompanion](https://github.com/shanselman/opencalendarcompanion) · ★ 138 · C# — An open-source homage to the Microsoft 365 Calendar companion: a tiny read-only taskbar calendar with Join buttons
- [sustawsenttechnologies/.code](https://github.com/sustawsenttechnologies/.code) · ★ 123 · C# — .code 18 (2018) is a complete development environment for Windows. Write, build, run and package applications in 16 languages from one IDE, with native compilers, a professional code editor, managed t
- [isaac-btw/AmericasLauncher-linux](https://github.com/isaac-btw/AmericasLauncher-linux) · ★ 94 · C# — Americas Launcher Linux 

### ✍️ DEV Community picks

- [My read-only AI agent found 3 AWS root causes in seconds. Then I learned why it was never wrong.](https://dev.to/aws-builders/my-read-only-ai-agent-found-3-aws-root-causes-in-seconds-then-i-learned-why-it-was-never-wrong-1odd) by @sarvar_04 · ❤ 67
- [Day 100: An Alarm With No Subscriber and App Gateway Built in Seconds](https://dev.to/ndcodes/day-100-an-alarm-with-no-subscriber-and-app-gateway-built-in-seconds-4g6i) by @ndcodes · ❤ 39
- [Day 99: One Link Short and a Header I Did Not Send](https://dev.to/ndcodes/day-99-one-link-short-and-a-header-i-did-not-send-3m4k) by @ndcodes · ❤ 28
- [Cloud SQL disaster recovery across regions: one approval, a fence, and what eight failovers taught us](https://dev.to/gde/cloud-sql-disaster-recovery-across-regions-one-approval-a-fence-and-what-eight-failovers-taught-222f) by @migas_moreno · ❤ 21
- [What this week's quantum-safe SSH warning means for my own servers](https://dev.to/alexgeorgiev17/what-this-weeks-quantum-safe-ssh-warning-means-for-my-own-servers-37h9) by @alexgeorgiev17 · ❤ 16
<!-- PULSE:END -->

---

## Why

Keeping up with tech means checking a dozen tabs every morning. DevPulse does that for you and keeps the history,
so in time it becomes a **public dataset of what developers were paying attention to, day by day**.

## How it works

```mermaid
flowchart LR
    CRON["GitHub Actions<br/>scheduler + jitter"] --> PLAN["Planner<br/>picks today's stages"]
    PLAN --> HN["Hacker News<br/>top / best / show / ask"]
    PLAN --> GH["GitHub Search<br/>rising repos by language"]
    PLAN --> DEV["DEV Community<br/>top + tagged articles"]
    HN --> ARCH[("data/YYYY/MM/DD<br/>JSON snapshots")]
    GH --> ARCH
    DEV --> ARCH
    ARCH --> STATS["Aggregator<br/>stats.json"]
    STATS --> README["Digest publisher<br/>README"]
```

- **Atomic stages.** Each ingestion step is its own commit, so the git history doubles as an audit log of the data.
- **Adaptive scheduling.** A planner picks which sources to sample each day, so the load and coverage change from day to day.
- **Self-healing.** A backup run kicks in if the scheduler skips the primary one, and failed sources are skipped without breaking the run.
- **Zero dependencies.** Pure Python standard library. No API keys needed.

## Data layout

```
data/
├── stats.json                 # aggregate metrics (streak, signals, stars by language)
└── 2026/12/07/
    ├── hn-top.json
    ├── github-rust.json
    └── devto-ai.json
```

## Run locally

```bash
python scripts/pulse.py --dry-run
```

## License

MIT
