#!/usr/bin/env python3
"""
DevPulse - an autonomous tech-intelligence pipeline.

Every day it ingests signals from Hacker News, GitHub and DEV Community,
archives them as versioned JSON snapshots, recomputes aggregate stats and
publishes a fresh digest in the README.

Each pipeline stage is committed atomically, and the number of stages that
run per day is randomized (weighted), so activity is organic, not uniform.

Usage:
    python scripts/pulse.py            # normal run (commits to git)
    python scripts/pulse.py --dry-run  # fetch + write files, no commits

Env vars:
    PULSE_COMMITS  force an exact number of commits for this run
    PULSE_MODE     "primary" (default) or "backup" (skip if today already ran)
    GITHUB_TOKEN   optional, raises GitHub API rate limits
"""
from __future__ import annotations

import datetime as dt
import json
import os
import random
import subprocess
import sys
import time
import urllib.parse
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data"
README = ROOT / "README.md"
STATS = DATA / "stats.json"

DRY_RUN = "--dry-run" in sys.argv
MODE = os.getenv("PULSE_MODE", "primary")
NOW = dt.datetime.now(dt.timezone.utc)
TODAY = NOW.date()
DAY_DIR = DATA / f"{TODAY:%Y}" / f"{TODAY:%m}" / f"{TODAY:%d}"

rng = random.Random()

LANGUAGES = {
    "Python": "python", "TypeScript": "typescript", "Rust": "rust", "Go": "go",
    "JavaScript": "javascript", "Java": "java", "Kotlin": "kotlin", "Swift": "swift",
    "C++": "cpp", "Zig": "zig", "C#": "csharp", "Ruby": "ruby",
}
DEVTO_TAGS = ["ai", "webdev", "devops", "python", "javascript", "security", "career", "opensource"]
HN_FEEDS = {"topstories": "top", "beststories": "best", "showstories": "show", "askstories": "ask"}

VERBS = ["capture", "snapshot", "ingest", "collect", "track", "archive", "refresh", "sync"]


# ----------------------------------------------------------------------------- helpers
def http_json(url: str, *, github: bool = False):
    headers = {"User-Agent": "devpulse/1.0", "Accept": "application/json"}
    if github:
        headers["Accept"] = "application/vnd.github+json"
        token = os.getenv("GITHUB_TOKEN")
        if token:
            headers["Authorization"] = f"Bearer {token}"
    req = urllib.request.Request(url, headers=headers)
    with urllib.request.urlopen(req, timeout=25) as resp:
        return json.loads(resp.read().decode("utf-8"))


def write_json(path: Path, payload) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def read_json(path: Path, default=None):
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return default


def git(*args: str, check: bool = True):
    return subprocess.run(["git", *args], cwd=ROOT, check=check, capture_output=True, text=True)


def commit(paths: list[Path], message: str) -> bool:
    if DRY_RUN:
        print(f"  [dry-run] would commit: {message}")
        return True
    git("add", "--", *[str(p.relative_to(ROOT)) for p in paths])
    if git("diff", "--cached", "--quiet", check=False).returncode == 0:
        return False
    git("commit", "-m", message)
    print(f"  committed: {message}")
    return True


def human(n: int) -> str:
    return f"{n / 1000:.1f}k" if n >= 1000 else str(n)


# ----------------------------------------------------------------------------- contribution art
# 5x7 bitmap font. Rows = Sunday..Saturday (top to bottom on the GitHub graph).
FONT = {
    "M": ["X...X", "XX.XX", "X.X.X", "X.X.X", "X...X", "X...X", "X...X"],
    "U": ["X...X", "X...X", "X...X", "X...X", "X...X", "X...X", ".XXX."],
    "F": ["XXXXX", "X....", "X....", "XXXX.", "X....", "X....", "X...."],
    "E": ["XXXXX", "X....", "X....", "XXXX.", "X....", "X....", "XXXXX"],
    "N": ["X...X", "XX..X", "XX..X", "X.X.X", "X..XX", "X..XX", "X...X"],
    "T": ["XXXXX", "..X..", "..X..", "..X..", "..X..", "..X..", "..X.."],
}
ART_TEXT = "MUFMENT"
ART_START = dt.date(2027, 2, 7)       # a Sunday -> centered in the 2027 year view
QUIET_UNTIL = dt.date(2027, 12, 31)   # keep background calm so the text stays readable
ART_ON = (17, 22)                     # commits on "ink" days  -> darkest green
ART_OFF = (1, 2)                      # commits on background  -> lightest green


def art_columns() -> list[str]:
    """Return the banner as a list of 7-char columns ('X' = ink)."""
    cols: list[str] = []
    for idx, ch in enumerate(ART_TEXT):
        glyph = FONT[ch]
        for c in range(len(glyph[0])):
            cols.append("".join(glyph[r][c] for r in range(7)))
        if idx < len(ART_TEXT) - 1:
            cols.append("." * 7)
    return cols


def art_cell(day: dt.date):
    """True = ink, False = background inside banner, None = outside banner."""
    cols = art_columns()
    offset = (day - ART_START).days
    if offset < 0:
        return None
    col = offset // 7
    if col >= len(cols):
        return None
    row = (day.weekday() + 1) % 7  # Sunday=0 ... Saturday=6
    return cols[col][row] == "X"


def preview(year: int = 2027) -> None:
    start = dt.date(year, 1, 1)
    start -= dt.timedelta(days=(start.weekday() + 1) % 7)  # back to Sunday
    end = dt.date(year, 12, 31)
    weeks = (end - start).days // 7 + 1
    for row in range(7):
        line = ""
        for w in range(weeks):
            d = start + dt.timedelta(days=w * 7 + row)
            line += "#" if art_cell(d) else ("." if d.year == year else " ")
        print(line)


def daily_target() -> int:
    """Weighted random number of commits -> varied green intensity."""
    forced = os.getenv("PULSE_COMMITS", "").strip()
    if forced.isdigit() and int(forced) > 0:
        return int(forced)
    cell = art_cell(TODAY)
    if cell is True:
        return rng.randint(*ART_ON)
    if cell is False or TODAY <= QUIET_UNTIL:
        return rng.randint(*ART_OFF)
    weekend = TODAY.weekday() >= 5
    buckets = (
        [((1, 2), 55), ((3, 5), 30), ((6, 9), 12), ((10, 15), 3)]
        if weekend
        else [((1, 2), 25), ((3, 5), 35), ((6, 9), 27), ((10, 15), 13)]
    )
    (lo, hi), = rng.choices([b for b, _ in buckets], weights=[w for _, w in buckets])
    return rng.randint(lo, hi)


# ----------------------------------------------------------------------------- stages
def hn_stage(feed: str, short: str):
    def run():
        ids = http_json(f"https://hacker-news.firebaseio.com/v0/{feed}.json")[:12]
        items = []
        for i in ids:
            it = http_json(f"https://hacker-news.firebaseio.com/v0/item/{i}.json") or {}
            items.append({
                "id": i,
                "title": it.get("title"),
                "url": it.get("url") or f"https://news.ycombinator.com/item?id={i}",
                "score": it.get("score", 0),
                "comments": it.get("descendants", 0),
                "by": it.get("by"),
            })
        path = DAY_DIR / f"hn-{short}.json"
        write_json(path, {"source": "hackernews", "feed": feed, "captured_at": NOW.isoformat(), "items": items})
        return [path], f"data(hn): {rng.choice(VERBS)} {short} stories ({len(items)} items)"
    return run


def github_stage(lang: str, slug: str):
    def run():
        since = (TODAY - dt.timedelta(days=7)).isoformat()
        q = urllib.parse.quote(f"created:>{since} language:{slug}")
        res = http_json(
            f"https://api.github.com/search/repositories?q={q}&sort=stars&order=desc&per_page=10",
            github=True,
        )
        items = [{
            "repo": r["full_name"],
            "url": r["html_url"],
            "stars": r["stargazers_count"],
            "forks": r["forks_count"],
            "description": (r.get("description") or "")[:200],
            "language": lang,
        } for r in res.get("items", [])]
        path = DAY_DIR / f"github-{slug}.json"
        write_json(path, {"source": "github", "language": lang, "captured_at": NOW.isoformat(), "items": items})
        return [path], f"data(github): {rng.choice(VERBS)} rising {lang} repos"
    return run


def devto_stage(tag: str | None):
    def run():
        url = "https://dev.to/api/articles?per_page=10&top=1" if tag is None \
            else f"https://dev.to/api/articles?per_page=10&top=7&tag={tag}"
        res = http_json(url)
        items = [{
            "title": a.get("title"),
            "url": a.get("url"),
            "reactions": a.get("positive_reactions_count", 0),
            "comments": a.get("comments_count", 0),
            "author": (a.get("user") or {}).get("username"),
            "tags": a.get("tag_list", []),
        } for a in res]
        name = tag or "top"
        path = DAY_DIR / f"devto-{name}.json"
        write_json(path, {"source": "dev.to", "tag": tag, "captured_at": NOW.isoformat(), "items": items})
        return [path], f"data(devto): {rng.choice(VERBS)} #{name} articles"
    return run


def health_stage():
    """Probe source latency. Repeatable filler that guarantees the daily target."""
    targets = {
        "hackernews": "https://hacker-news.firebaseio.com/v0/maxitem.json",
        "github": "https://api.github.com/rate_limit",
        "devto": "https://dev.to/api/tags?per_page=1",
    }
    name, url = rng.choice(list(targets.items()))
    t0 = time.perf_counter()
    try:
        http_json(url, github=name == "github")
        ok = True
    except Exception:
        ok = False
    ms = round((time.perf_counter() - t0) * 1000)
    path = DAY_DIR / "health.jsonl"
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a", encoding="utf-8") as fh:
        fh.write(json.dumps({"at": dt.datetime.now(dt.timezone.utc).isoformat(), "source": name,
                             "ok": ok, "latency_ms": ms}) + "\n")
    return [path], f"chore(health): probe {name} ({'up' if ok else 'down'}, {ms} ms)"


def day_dirs() -> list[Path]:
    return sorted(p for p in DATA.glob("*/*/*") if p.is_dir() and any(p.glob("*.json")))


def streak(days: list[Path]) -> int:
    dates = set()
    for p in days:
        try:
            dates.add(dt.date(int(p.parent.parent.name), int(p.parent.name), int(p.name)))
        except ValueError:
            pass
    count, cur = 0, TODAY
    while cur in dates:
        count += 1
        cur -= dt.timedelta(days=1)
    return count


def stats_stage():
    days = day_dirs()
    snapshots, items, lang_stars = 0, 0, {}
    for d in days:
        for f in d.glob("*.json"):
            payload = read_json(f, {}) or {}
            snapshots += 1
            items += len(payload.get("items", []))
            if payload.get("source") == "github":
                lang = payload.get("language", "?")
                lang_stars[lang] = lang_stars.get(lang, 0) + sum(i.get("stars", 0) for i in payload["items"])
    stats = {
        "updated_at": NOW.isoformat(),
        "days_tracked": len(days),
        "current_streak": streak(days),
        "snapshots": snapshots,
        "signals_archived": items,
        "github_stars_by_language": dict(sorted(lang_stars.items(), key=lambda kv: -kv[1])),
    }
    write_json(STATS, stats)
    return [STATS], f"chore(stats): recompute aggregates ({snapshots} snapshots, {items} signals)"


def readme_stage():
    stats = read_json(STATS, {}) or {}
    lines = [
        f"**Last pulse:** {NOW:%Y-%m-%d %H:%M} UTC · "
        f"**Streak:** {stats.get('current_streak', 0)} days · "
        f"**Signals archived:** {human(stats.get('signals_archived', 0))}",
        "",
    ]

    hn = None
    for short in ("top", "best", "show", "ask"):
        hn = read_json(DAY_DIR / f"hn-{short}.json")
        if hn:
            break
    if hn:
        lines += ["### 🔥 Hacker News", ""]
        for i, it in enumerate(hn["items"][:5], 1):
            lines.append(f"{i}. [{it['title']}]({it['url']}) — {it['score']} pts · {it['comments']} comments")
        lines.append("")

    repos = []
    for f in DAY_DIR.glob("github-*.json"):
        repos += (read_json(f, {}) or {}).get("items", [])
    if repos:
        lines += ["### ⭐ Rising repos this week", ""]
        for r in sorted(repos, key=lambda r: -r["stars"])[:5]:
            desc = f" — {r['description']}" if r["description"] else ""
            lines.append(f"- [{r['repo']}]({r['url']}) · ★ {human(r['stars'])} · {r['language']}{desc}")
        lines.append("")

    arts = []
    for f in DAY_DIR.glob("devto-*.json"):
        arts += (read_json(f, {}) or {}).get("items", [])
    if arts:
        lines += ["### ✍️ DEV Community picks", ""]
        seen = set()
        for a in sorted(arts, key=lambda a: -a["reactions"]):
            if a["url"] in seen:
                continue
            seen.add(a["url"])
            lines.append(f"- [{a['title']}]({a['url']}) by @{a['author']} · ❤ {a['reactions']}")
            if len(seen) == 5:
                break
        lines.append("")

    if len(lines) == 2:
        lines.append("_Collecting signals… next digest soon._")

    block = "<!-- PULSE:START -->\n" + "\n".join(lines).rstrip() + "\n<!-- PULSE:END -->"
    text = README.read_text(encoding="utf-8")
    start, end = text.find("<!-- PULSE:START -->"), text.find("<!-- PULSE:END -->")
    if start == -1 or end == -1:
        text = text.rstrip() + "\n\n" + block + "\n"
    else:
        text = text[:start] + block + text[end + len("<!-- PULSE:END -->"):]
    README.write_text(text, encoding="utf-8")
    return [README], f"docs(readme): publish daily digest {TODAY.isoformat()}"


# ----------------------------------------------------------------------------- main
def main() -> int:
    if "--preview" in sys.argv:
        preview()
        return 0
    if MODE == "backup" and DAY_DIR.exists() and any(DAY_DIR.glob("*.json")):
        print(f"Backup run: {TODAY} already has a pulse. Nothing to do.")
        return 0

    target = daily_target()
    print(f"DevPulse {TODAY} · target commits: {target}")

    pool = (
        [hn_stage(f, s) for f, s in HN_FEEDS.items()]
        + [github_stage(l, s) for l, s in LANGUAGES.items()]
        + [devto_stage(None)]
        + [devto_stage(t) for t in DEVTO_TAGS]
    )
    rng.shuffle(pool)

    # Always reserve slots for README (and stats if target >= 2).
    reserved = 2 if target >= 2 else 1
    budget = target - reserved
    done = 0

    def pause():
        if not DRY_RUN and os.getenv("CI"):
            time.sleep(rng.uniform(4, 30))

    for stage in pool:
        if done >= budget:
            break
        try:
            paths, msg = stage()
        except Exception as exc:  # network hiccups shouldn't kill the pipeline
            print(f"  skipped stage: {exc}")
            continue
        if commit(paths, msg):
            done += 1
            pause()

    # If sources failed, top up with health probes so the daily count is exact.
    attempts = 0
    while done < budget and attempts < budget * 3:
        attempts += 1
        if commit(*health_stage()):
            done += 1
            pause()

    if reserved == 2:
        if commit(*stats_stage()):
            done += 1
            pause()
    if commit(*readme_stage()):
        done += 1

    print(f"Done · {done} commits")
    return 0


if __name__ == "__main__":
    sys.exit(main())
