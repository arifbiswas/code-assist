#!/usr/bin/env python3
"""One-command memory writes (cheaper than editing files by hand).

  log.py learn "<lesson>" [--global]   -> .devdocs/LEARNINGS.md (or ~/.claude/code-assist/USER_PATTERNS.md)
  log.py pattern "<convention>"        -> .devdocs/PATTERNS.md
  log.py done "<what was finished>"    -> .devdocs/HISTORY.md (dated changelog, never loaded whole)
  log.py optimize "<what>" [tokens]    -> optimization log (shown in report)
  log.py change "<title>" ["<details>"] -> .devdocs/changes/CR-NNN-<slug>.md + index in .devdocs/CHANGES.md
                                          (client request outside the initial scope in .devdocs/SCOPE.md)
  log.py decide "<decision>" ["<why>"] -> .devdocs/project/04-architecture/DECISIONS.md (dated, never re-argued)
"""
import os
import re
import sys
from pathlib import Path

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import MEM, USER_PATTERNS, find_project, log_event, read_text, today, utf8_stdio, write_text  # noqa: E402


def append_line(path, line, header):
    text = read_text(path) if path.exists() else f"# {header}\n\n"
    body = line.split("] ", 1)[-1].strip().lower()
    if any(body == ln.split("] ", 1)[-1].strip().lower() for ln in text.splitlines()):
        return False  # duplicate
    if not text.endswith("\n"):
        text += "\n"
    write_text(path, text + line + "\n")
    return True


CR_TEMPLATE = """# {cr}: {title}

- Date requested: {date}
- Requested by: client
- Status: requested  <!-- requested | approved | in-progress | done | rejected -->
- Outside initial scope because: <why it is not in .devdocs/SCOPE.md>

## Request
{details}

## Impact
- Screens / files affected:
- Estimate (hours):
- Billing / approval note:

## Work log
- [{date}] Logged.
"""


def new_change(ai, title, details):
    folder = ai / "changes"
    folder.mkdir(parents=True, exist_ok=True)
    nums = [int(m.group(1)) for f in folder.glob("CR-*.md") if (m := re.match(r"CR-(\d+)", f.name))]
    cr = f"CR-{(max(nums) + 1) if nums else 1:03d}"
    slug = re.sub(r"[^a-z0-9]+", "-", title.lower()).strip("-")[:40] or "change"
    path = folder / f"{cr}-{slug}.md"
    write_text(path, CR_TEMPLATE.format(cr=cr, title=title, date=today(),
                                        details=details or "<client's words / screenshot summary>"))
    append_line(ai / "CHANGES.md", f"- [{today()}] {cr} {title} -> changes/{path.name} (requested)",
                "Change requests (outside initial scope)")
    return cr, path


def main():
    utf8_stdio()
    args = [a for a in sys.argv[1:] if a != "--global"]
    is_global = "--global" in sys.argv
    if len(args) < 2:
        print(__doc__)
        sys.exit(1)
    kind, text = args[0], args[1].strip()
    proj = find_project() or Path(os.getcwd())
    ai = proj / MEM
    if kind == "learn":
        target = USER_PATTERNS if is_global else ai / "LEARNINGS.md"
        header = "User preferences (all projects)" if is_global else "Project learnings"
        added = append_line(target, f"- [{today()}] {text}", header)
        if added:
            log_event(proj, "learn", text + (" (global)" if is_global else ""))
        print("learned" if added else "already known")
    elif kind == "pattern":
        added = append_line(ai / "PATTERNS.md", f"- {text}", "Code patterns")
        if added:
            log_event(proj, "learn", "pattern: " + text)
        print("pattern saved" if added else "already known")
    elif kind == "done":
        append_line(ai / "HISTORY.md", f"- [{today()}] {text}", "History")
        log_event(proj, "done", text)
        print("history updated")
    elif kind == "optimize":
        tokens = int(args[2]) if len(args) > 2 and args[2].isdigit() else 0
        log_event(proj, "optimize", text, tokens)
        print("logged")
    elif kind == "change":
        cr, path = new_change(ai, text, args[2].strip() if len(args) > 2 else "")
        log_event(proj, "done", f"change request {cr}: {text}")
        print(f"{cr} created: {path.relative_to(proj)}")
    elif kind == "decide":
        why = args[2].strip() if len(args) > 2 else ""
        target = ai / "project" / "04-architecture" / "DECISIONS.md"
        known = read_text(target).lower() if target.exists() else ""
        added = f"] {text.lower()}" not in known and append_line(
            target, f"- [{today()}] {text}" + (f" — {why}" if why else ""), "Decisions")
        if added:
            log_event(proj, "done", "decision: " + text)
        print("decision recorded" if added else "already recorded")
    else:
        print(__doc__)
        sys.exit(1)


if __name__ == "__main__":
    main()
