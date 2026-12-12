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
**Last pulse:** 2026-12-12 12:28 UTC · **Streak:** 0 days · **Signals archived:** 40

_Collecting signals… next digest soon._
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
