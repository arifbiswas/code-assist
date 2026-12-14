#!/usr/bin/env python3
"""Token report.   report.py [--days N] [--all]
  default: today, current project.   --all: every project.   --days 7: last 7 days.
  report.py --projects : one status line per known project (from .devdocs/project/index.md + CLIENT.md).
"""
import datetime
import json
import os
import re
import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import MEM, SESS_DIR, find_project, read_events, read_text, strip_comments, utf8_stdio  # noqa: E402


def k(n):
    return f"{n / 1_000_000:.2f}M" if n >= 1_000_000 else f"{n / 1000:.1f}k" if n >= 1000 else str(n)


def _fields(text):
    out = {}
    for line in strip_comments(text).splitlines():
        m = re.match(r"\s*-\s*([A-Za-z][\w /-]*?)\s*:\s*(.*)", line)
        if m and m.group(1).lower() not in out:
            out[m.group(1).lower()] = m.group(2).strip()
    return out


def _waiting(text):
    lines = strip_comments(text).splitlines()
    for i, line in enumerate(lines):
        low = line.lower()
        if "waiting" in low and "client" in low:
            val = line.split(":", 1)[1].strip() if ":" in line else ""
            if not val:  # heading form: take the next non-empty line
                val = next((x.strip(" -") for x in lines[i + 1:i + 4] if x.strip()), "")
            return val
    return ""


def projects():
    """Status of every project code-assist has seen on this PC."""
    paths = {e.get("project") for e in read_events() if e.get("project")}
    for f in SESS_DIR.glob("*.json") if SESS_DIR.exists() else []:
        try:
            paths.add(json.loads(f.read_text(encoding="utf-8")).get("project"))
        except (OSError, ValueError):
            pass
    rows = []
    for p in sorted(x for x in paths if x):
        mem = Path(p) / MEM
        idx = mem / "project" / "index.md"
        if not idx.exists():
            continue
        f = _fields(read_text(idx))
        client = mem / "CLIENT.md"
        wait = _waiting(read_text(client)) if client.exists() else ""
        rows.append((Path(p).name, f.get("client", ""), f.get("status", ""),
                     f.get("next milestone", ""), wait))
    print(f"# Projects ({len(rows)})\n")
    for name, client, status, nxt, wait in rows:
        print(f"- {name}" + (f" ({client})" if client else "") + f" — {status or '?'}")
        if nxt:
            print(f"    next: {nxt}")
        if wait:
            print(f"    waiting on client: {wait}")
    if not rows:
        print("- (no project has .devdocs/project/index.md yet; it is created on the next session)")


def main():
    utf8_stdio()
    if "--projects" in sys.argv:
        return projects()
    days = 1
    if "--days" in sys.argv:
        days = int(sys.argv[sys.argv.index("--days") + 1])
    all_proj = "--all" in sys.argv
    proj = None if all_proj else str(find_project() or Path(os.getcwd()).resolve())
    since = (datetime.date.today() - datetime.timedelta(days=days - 1)).isoformat()

    def mine(p):
        return all_proj or p == proj

    use = Counter()
    models = {}
    lifetime = Counter()
    sessions = 0
    for f in SESS_DIR.glob("*.json") if SESS_DIR.exists() else []:
        try:
            s = json.loads(f.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            continue
        if not mine(s.get("project")):
            continue
        hit = False
        for d, b in s.get("by_date", {}).items():
            b = dict(b)
            ms = b.pop("models", {})
            lifetime.update(b)
            if d >= since:
                use.update(b)
                for fam, mu in ms.items():
                    models.setdefault(fam, Counter()).update(mu)
                hit = True
        sessions += hit

    evs = [e for e in read_events() if mine(e.get("project"))]
    recent = [e for e in evs if e.get("date", "") >= since]
    saved_hooks = sum(e["tokens"] for e in recent if e["type"] == "saved")
    saved_life = sum(e["tokens"] for e in evs if e["type"] == "saved")
    partial = sum(1 for e in recent if e["type"] == "saved" and e["detail"].startswith("partial"))
    blocked = sum(1 for e in recent if e["type"] == "saved" and e["detail"].startswith("blocked"))
    edited = {e["detail"] for e in recent if e["type"] == "edit"}
    cache_saved = int(use["cache_read"] * 0.9)  # cache reads cost ~10% of normal input
    total = use["input"] + use["cache_write"] + use["cache_read"] + use["output"]

    label = "today" if days == 1 else f"last {days} days"
    scope = "all projects" if all_proj else Path(proj).name
    print(f"# Token report — {scope}, {label}\n")
    print("## Tokens used")
    print(f"- Sessions: {sessions}   Turns: {use['turns']}")
    print(f"- Input (new): {k(use['input'])}   Cache write: {k(use['cache_write'])}   "
          f"Cache read: {k(use['cache_read'])}   Output: {k(use['output'])}")
    print(f"- Total processed: {k(total)}")
    if total:
        print(f"- Cache hit rate: {use['cache_read'] * 100 // max(total - use['output'], 1)}%")
    if models:
        print("\n## By model (subagent turns = delegated work)")
        out_all = sum(m["output"] for m in models.values()) or 1
        for fam, m in sorted(models.items(), key=lambda x: -x[1]["output"]):
            sub = f", {m['sub_turns']} subagent" if m.get("sub_turns") else ""
            print(f"- {fam}: {m['turns']} turns{sub} — input {k(m['input'] + m['cache_write'])}, "
                  f"cache read {k(m['cache_read'])}, output {k(m['output'])} "
                  f"({m['output'] * 100 // out_all}% of output)")
        small = sum(m["output"] for f, m in models.items() if f in ("haiku", "sonnet"))
        print(f"- Output on cheaper models: {small * 100 // out_all}%  (higher = more work delegated)")
    print("\n## Tokens saved (estimates)")
    print(f"- Smart reads: {k(saved_hooks)}  ({partial} partial reads, {blocked} blocked junk/vendor reads)")
    print(f"- Prompt cache discount: ~{k(cache_saved)} token-equivalents")
    print(f"- Lifetime smart-read savings: {k(saved_life)}   Lifetime tokens processed: "
          f"{k(sum(lifetime[x] for x in ('input', 'cache_write', 'cache_read', 'output')))}")

    opt = Counter(e["detail"] for e in recent if e["type"] == "optimize")
    print(f"\n## Optimizations ({sum(opt.values())})")
    for d, c in opt.most_common(15):
        print(f"- {d}" + (f"  ×{c}" if c > 1 else ""))
    if not opt:
        print("- (none yet)")

    learned = [e["detail"] for e in recent if e["type"] == "learn"]
    print(f"\n## Learned ({len(learned)})")
    for d in learned[-15:]:
        print(f"- {d}")
    if not learned:
        print("- (nothing new)")

    done = [e["detail"] for e in recent if e["type"] == "done"]
    print(f"\n## Work done ({len(done)} tasks, {len(edited)} files edited)")
    for d in done[-10:]:
        print(f"- {d}")


if __name__ == "__main__":
    main()
