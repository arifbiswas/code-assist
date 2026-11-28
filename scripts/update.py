#!/usr/bin/env python3
"""Self-update: pulls the skill when a new version is released (VERSION bumped on main).

  update.py check   -> at most once per CODE_ASSIST_UPDATE_HOURS (24); run in the background by SessionStart
  update.py now     -> check right away and print the result
Never touches a skill folder with local edits, on another branch, or that can't fast-forward.
Turn off with CODE_ASSIST_AUTO_UPDATE=0.
"""
import json
import os
import subprocess
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import SKILL_DIR, STORE, cfg, read_text, utf8_stdio, version, write_text  # noqa: E402

STATE = STORE / "update.json"
BRANCH = "main"


def load():
    try:
        return json.loads(read_text(STATE))
    except ValueError:
        return {}


def save(s):
    write_text(STATE, json.dumps(s))


def due():
    return (cfg("AUTO_UPDATE", 1) != 0
            and time.time() - load().get("last_check", 0) >= cfg("UPDATE_HOURS", 24) * 3600)


def _git(*args, timeout=30):
    try:
        r = subprocess.run(["git", "-C", str(SKILL_DIR), *args], capture_output=True, text=True,
                           timeout=timeout, stdin=subprocess.DEVNULL)
        return r.returncode, r.stdout.strip()
    except (OSError, subprocess.SubprocessError):
        return 1, ""


def _vt(v):
    try:
        return tuple(int(x) for x in v.strip().lstrip("v").split("."))
    except ValueError:
        return ()


def run(force=False):
    if not force and not due():
        return "checked recently"
    s = load()
    s["last_check"] = time.time()
    save(s)
    if not (SKILL_DIR / ".git").exists():
        return "not a git clone - re-run setup to update"
    rc, branch = _git("rev-parse", "--abbrev-ref", "HEAD")
    if rc or branch != BRANCH:
        return f"skipped: skill folder is on branch '{branch}'"
    rc, dirty = _git("status", "--porcelain", "--untracked-files=no")
    if rc or dirty:
        return "skipped: skill folder has local changes"
    if _git("fetch", "--quiet", "origin", BRANCH, timeout=60)[0]:
        return "skipped: offline or remote unreachable"
    local = version()
    rc, remote = _git("show", f"origin/{BRANCH}:VERSION")
    if rc or _vt(remote) <= _vt(local):
        return f"up to date (v{local})"
    if _git("merge", "--ff-only", "--quiet", f"origin/{BRANCH}")[0]:
        return "skipped: can't fast-forward (local commits?)"
    try:  # refresh global hooks + Claude Code agents with the new code
        subprocess.run([sys.executable, str(SKILL_DIR / "scripts" / "setup_agents.py")],
                       capture_output=True, timeout=120, stdin=subprocess.DEVNULL)
    except (OSError, subprocess.SubprocessError):
        pass
    s = load()
    s["notice"] = {"from": local, "to": remote}
    save(s)
    return f"updated v{local} -> v{remote}"


def whats_new(ver, n=6):
    """First bullet lines of the CHANGELOG section for this version."""
    out, inside = [], False
    for ln in read_text(SKILL_DIR / "CHANGELOG.md").splitlines():
        if ln.startswith("## "):
            if inside:
                break
            inside = ver in ln
        elif inside and ln.startswith("- "):
            out.append(ln)
    return out[:n]


def main():
    utf8_stdio()
    cmd = sys.argv[1] if len(sys.argv) > 1 else "now"
    msg = run(force=cmd == "now")
    if cmd == "now":
        print(msg)


if __name__ == "__main__":
    main()
