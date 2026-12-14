"""Shared helpers for code-assist (hooks, logger, report, indexer). Works on macOS, Linux, Windows."""
import datetime
import io
import json
import os
import re
import sys
from pathlib import Path

SKILL_DIR = Path(__file__).resolve().parent.parent
STORE = Path(os.path.expanduser("~")) / ".claude" / "code-assist"
EVENTS = STORE / "events.jsonl"
SESS_DIR = STORE / "sessions"
STATE_DIR = STORE / "state"
USER_PATTERNS = STORE / "USER_PATTERNS.md"
CONFIG = STORE / "config.json"
IS_WIN = os.name == "nt"
MEM = ".devdocs"     # per-project memory folder
LEGACY_MEM = ".ai"   # old name, migrated automatically
MIGRATED = []        # projects migrated in this process (hooks tell the user)

IGNORE_DIRS = {
    "node_modules", ".git", "dist", "build", ".next", ".nuxt", ".output", "out",
    "coverage", ".dart_tool", "Pods", "vendor", ".venv", "venv", "__pycache__",
    ".gradle", ".idea", ".vscode", ".turbo", ".cache", ".expo", "DerivedData",
    "storage", ".svelte-kit", "target", ".ai", ".devdocs", "bin", "obj",
}
LOCK_FILES = {
    "package-lock.json", "yarn.lock", "pnpm-lock.yaml", "pubspec.lock",
    "composer.lock", "Podfile.lock", "Cargo.lock", "poetry.lock", "bun.lockb",
    "Gemfile.lock",
}
GENERATED_SUFFIXES = (".min.js", ".min.css", ".map", ".g.dart", ".freezed.dart")
CODE_EXT = {
    ".js", ".jsx", ".ts", ".tsx", ".mjs", ".cjs", ".vue", ".svelte", ".py",
    ".dart", ".php", ".go", ".rb", ".java", ".kt", ".swift", ".rs", ".cs",
}
BINARY_EXT = {
    ".png", ".jpg", ".jpeg", ".gif", ".webp", ".svg", ".ico", ".pdf", ".zip",
    ".mp4", ".mov", ".mp3", ".woff", ".woff2", ".ttf", ".otf", ".ipynb", ".exe", ".dll",
}


def utf8_stdio():
    """Windows consoles default to cp1252; force UTF-8 so Bangla/emoji never crash a hook."""
    for name in ("stdin", "stdout", "stderr"):
        s = getattr(sys, name)
        try:
            s.reconfigure(encoding="utf-8", errors="replace")
        except (AttributeError, io.UnsupportedOperation):
            pass


def cfg(name, default):
    try:
        return int(os.environ.get("CODE_ASSIST_" + name, default))
    except ValueError:
        return default


def load_config():
    try:
        return json.loads(CONFIG.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}


def py_cmd():
    """Python launcher chosen at install time (python3 / python / py -3)."""
    return load_config().get("python") or ("python" if IS_WIN else "python3")


def script_cmd(name):
    return f'{py_cmd()} "{(SKILL_DIR / "scripts" / name).as_posix()}"'


def hook_cmd(event, agent="claude"):
    """Command line a tool's hook config runs, e.g. python3 ".../hooks.py" stop --agent codex"""
    return script_cmd("hooks.py") + f" {event}" + ("" if agent == "claude" else f" --agent {agent}")


def version():
    try:
        return (SKILL_DIR / "VERSION").read_text(encoding="utf-8").strip()
    except OSError:
        return "0"


def render_rules(proj):
    """Write .devdocs/RULES.md from the skill template; returns True if it changed (skill updated)."""
    rules = read_text(SKILL_DIR / "templates" / "RULES.md").replace("{{LOG}}", script_cmd("log.py"))
    path = Path(proj) / MEM / "RULES.md"
    if path.exists() and read_text(path) == rules:
        return False
    write_text(path, rules)
    return True


def model_family(model):
    m = (model or "").lower()
    for fam in ("haiku", "sonnet", "opus", "fable"):
        if fam in m:
            return fam
    return "other" if m else "unknown"


def _fix_lines(path, fn):
    if path.exists():
        text = read_text(path)
        new = "\n".join(fn(line) for line in text.split("\n"))
        if new != text:
            write_text(path, new)


def _ignore_line(line):
    s = line.strip()
    for pre in ("", "/"):
        if s == pre + LEGACY_MEM or s.startswith(pre + LEGACY_MEM + "/"):
            return line.replace(LEGACY_MEM, MEM, 1)
    return line


def migrate_memory(proj):
    """Move an old .ai/ folder to .devdocs/: existing notes are kept as they are, nothing is
    overwritten, then .ai/ is removed. Safe to repeat; returns True if something was migrated."""
    import shutil
    proj = Path(proj)
    old, new = proj / LEGACY_MEM, proj / MEM
    if not old.is_dir() or not any((old / f).exists() for f in ("CODEMAP.md", "PROGRESS.md", "RULES.md")):
        return False  # not ours (another tool's .ai folder): leave it alone
    if not new.exists():
        old.rename(new)
    else:  # both exist: keep real notes from .ai unless .devdocs already has its own version
        for src in sorted(old.rglob("*"), reverse=True):
            dest = new / src.relative_to(old)
            if src.is_dir():
                continue
            tpl = SKILL_DIR / "templates" / src.name
            if not dest.exists() or (src.parent == old and tpl.exists() and read_text(dest) == read_text(tpl)):
                dest.parent.mkdir(parents=True, exist_ok=True)
                shutil.move(str(src), str(dest))
        if any(f.is_file() for f in old.rglob("*")):  # both had their own version: keep the old copy too
            shutil.move(str(old), str(new / "_old_ai"))
        else:
            shutil.rmtree(old, ignore_errors=True)
    block = re.compile(r"<!-- (?:code-assist|token-saver):start -->.*?<!-- (?:code-assist|token-saver):end -->", re.S)
    for name in ("CLAUDE.md", "AGENTS.md"):
        f = proj / name
        if f.exists():
            text = read_text(f)
            new_text = block.sub(lambda m: m.group(0).replace(LEGACY_MEM + "/", MEM + "/"), text)
            if new_text != text:
                write_text(f, new_text)
    _fix_lines(proj / ".gitignore", _ignore_line)
    _fix_lines(proj / ".git" / "info" / "exclude", _ignore_line)
    MIGRATED.append(proj)
    return True


def ensure_project_docs(proj):
    """Create .devdocs/project/ (index + 01-05 phase docs) once; existing files are never touched.
    Returns True if it was created."""
    dest = Path(proj) / MEM / "project"
    if dest.exists() or not (Path(proj) / MEM / "CODEMAP.md").exists():
        return False
    src = SKILL_DIR / "templates" / "project"
    for f in src.rglob("*.md"):
        out = dest / f.relative_to(src)
        out.parent.mkdir(parents=True, exist_ok=True)
        write_text(out, read_text(f).replace("{{NAME}}", Path(proj).name).replace("{{DATE}}", today()))
    return True


def find_project(start=None):
    """Nearest folder (walking up) that has a .devdocs/ (or old .ai/, migrated on the spot) directory."""
    p = Path(start or os.environ.get("CLAUDE_PROJECT_DIR") or os.getcwd()).resolve()
    for cand in [p, *p.parents]:
        if (cand / LEGACY_MEM).is_dir():
            try:
                migrate_memory(cand)
            except Exception:  # e.g. a locked file on Windows: retried next time
                pass
        if (cand / MEM).is_dir():
            try:
                ensure_project_docs(cand)
            except Exception:
                pass
            return cand
    return None


def project_dir(data=None):
    p = os.environ.get("CLAUDE_PROJECT_DIR") or (data or {}).get("cwd") or os.getcwd()
    return find_project(p) or Path(p).resolve()


def today():
    return datetime.date.today().isoformat()


def est_tokens(chars):
    return int(chars / 4)


def rel(proj, path):
    """Project-relative path with forward slashes (same on every OS), or None if outside."""
    try:
        return Path(path).resolve().relative_to(Path(proj).resolve()).as_posix()
    except (ValueError, OSError):
        return None


def is_generated(relpath):
    parts = relpath.split("/")
    name = parts[-1] if parts else ""
    return (any(x in IGNORE_DIRS for x in parts[:-1]) or name in LOCK_FILES
            or name.endswith(GENERATED_SUFFIXES))


def read_text(path, limit_bytes=2_000_000):
    try:
        p = Path(path)
        if p.stat().st_size > limit_bytes:
            return ""
        return p.read_text(encoding="utf-8", errors="ignore")
    except OSError:
        return ""


def write_text(path, text):
    p = Path(path)
    p.parent.mkdir(parents=True, exist_ok=True)
    with open(p, "w", encoding="utf-8", newline="\n") as f:
        f.write(text)


def log_event(proj, type_, detail="", tokens=0, **extra):
    STORE.mkdir(parents=True, exist_ok=True)
    ev = {
        "ts": datetime.datetime.now().isoformat(timespec="seconds"),
        "date": today(), "project": str(proj), "type": type_,
        "tokens": int(tokens), "detail": detail,
    }
    ev.update(extra)
    with open(EVENTS, "a", encoding="utf-8") as f:
        f.write(json.dumps(ev, ensure_ascii=False) + "\n")


def read_events():
    out = []
    try:
        with open(EVENTS, encoding="utf-8") as f:
            for line in f:
                try:
                    out.append(json.loads(line))
                except ValueError:
                    pass
    except OSError:
        pass
    return out


def _safe(sid):
    return re.sub(r"[^A-Za-z0-9_-]", "", sid or "default") or "default"


def load_state(sid):
    try:
        return json.loads((STATE_DIR / f"{_safe(sid)}.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {"edits_since_progress": 0, "pending_map": [], "clear_warned_at": 0}


def save_state(sid, st):
    write_text(STATE_DIR / f"{_safe(sid)}.json", json.dumps(st))


def drop_state(sid):
    try:
        (STATE_DIR / f"{_safe(sid)}.json").unlink()
    except OSError:
        pass


def _local_date(ts):
    try:
        return datetime.datetime.fromisoformat(ts.replace("Z", "+00:00")).astimezone().date().isoformat()
    except (ValueError, AttributeError):
        return today()


def _scan(f, by_msg, codex_points, last_ctx, sub=False):
    """Collect usage lines from one transcript file; returns the latest main-context size."""
    for line in f:
        is_claude, is_codex = '"usage"' in line, '"token_count"' in line
        if not (is_claude or is_codex):
            continue
        try:
            e = json.loads(line)
        except ValueError:
            continue
        if is_codex:
            p = e.get("payload") or {}
            info = (p.get("info") or {}) if p.get("type") == "token_count" else {}
            if info.get("total_token_usage"):
                codex_points.append((e.get("timestamp", ""), info["total_token_usage"]))
            if info.get("last_token_usage"):
                last_ctx = info["last_token_usage"].get("input_tokens", 0)
            continue
        msg = e.get("message") or {}
        u = msg.get("usage")
        if e.get("type") != "assistant" or not u:
            continue
        by_msg[msg.get("id") or e.get("uuid")] = (e.get("timestamp", ""), u, msg.get("model"), sub or bool(e.get("isSidechain")))
        if not sub and not e.get("isSidechain"):
            last_ctx = (u.get("input_tokens", 0) + u.get("cache_read_input_tokens", 0)
                        + u.get("cache_creation_input_tokens", 0))
    return last_ctx


def session_usage(transcript_path):
    """Token usage per local date + current context size.
    Understands Claude Code transcripts ("usage" on assistant messages) and Codex rollouts
    ("token_count" events with cumulative totals). Other formats -> empty."""
    by_msg, codex_points = {}, []
    last_ctx = 0
    if not transcript_path:
        return {"by_date": {}, "context": 0}
    main = Path(os.path.expanduser(transcript_path))
    files = [main] + sorted((main.parent / main.stem / "subagents").glob("*.jsonl"))  # Claude Code subagents
    for path in files:
        try:
            f = open(path, encoding="utf-8", errors="ignore")
        except OSError:
            continue
        with f:
            last_ctx = _scan(f, by_msg, codex_points, last_ctx, sub=path != main)
    by_date = {}

    def bucket(ts):
        return by_date.setdefault(_local_date(ts), {"input": 0, "output": 0, "cache_read": 0,
                                                    "cache_write": 0, "turns": 0})
    for ts, u, model, sub in by_msg.values():
        b = bucket(ts)
        vals = {"input": u.get("input_tokens", 0), "output": u.get("output_tokens", 0),
                "cache_read": u.get("cache_read_input_tokens", 0),
                "cache_write": u.get("cache_creation_input_tokens", 0)}
        for key, v in vals.items():
            b[key] += v
        b["turns"] += 1
        m = b.setdefault("models", {}).setdefault(model_family(model), {})
        for key, v in vals.items():
            m[key] = m.get(key, 0) + v
        m["turns"] = m.get("turns", 0) + 1
        if sub:
            m["sub_turns"] = m.get("sub_turns", 0) + 1
    prev = {"input_tokens": 0, "cached_input_tokens": 0, "output_tokens": 0}
    for ts, tot in codex_points:  # cumulative totals -> per-request deltas
        d = {k: tot.get(k, 0) - prev.get(k, 0) for k in prev}
        if min(d.values()) < 0 or not any(d.values()):
            prev = {k: tot.get(k, 0) for k in prev}
            continue
        b = bucket(ts)
        b["input"] += d["input_tokens"] - d["cached_input_tokens"]
        b["cache_read"] += d["cached_input_tokens"]
        b["output"] += d["output_tokens"]
        b["turns"] += 1
        prev = {k: tot.get(k, 0) for k in prev}
    return {"by_date": by_date, "context": last_ctx}


def record_usage(data, proj):
    sid = data.get("session_id")
    if not sid:
        return None
    u = session_usage(data.get("transcript_path"))
    write_text(SESS_DIR / f"{_safe(sid)}.json", json.dumps({"project": str(proj), "by_date": u["by_date"]}))
    return u


def strip_comments(text):
    return re.sub(r"<!--.*?-->", "", text, flags=re.S)
