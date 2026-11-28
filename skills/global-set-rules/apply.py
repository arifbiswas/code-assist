#!/usr/bin/env python3
"""Write RULES.md (next to this file) into ~/.claude/CLAUDE.md inside a marked block. Safe to re-run."""
import os
import sys
import time
from pathlib import Path

HERE = Path(os.path.realpath(__file__)).parent
sys.path.insert(0, str(HERE.parent.parent / "scripts"))
from common import read_text, utf8_stdio, write_text  # noqa: E402

START, END = "<!-- global-rules:start -->", "<!-- global-rules:end -->"
TARGET = Path(os.path.expanduser("~")) / ".claude" / "CLAUDE.md"
BACKUP = Path(os.path.expanduser("~")) / ".claude" / "code-assist" / "backup"


def main():
    utf8_stdio()
    block = f"{START}\n{read_text(HERE / 'RULES.md').strip()}\n{END}\n"
    cur = read_text(TARGET) if TARGET.exists() else ""
    if START in cur and END in cur:
        head, rest = cur.split(START, 1)
        new = head + block + rest.split(END, 1)[1].lstrip("\n")
    else:
        if cur.strip():
            BACKUP.mkdir(parents=True, exist_ok=True)
            bk = BACKUP / f"CLAUDE.md-{time.strftime('%Y%m%d%H%M%S')}"
            write_text(bk, cur)
            print(f"   old {TARGET} backed up to {bk}")
        new = block
    if new == cur:
        print(f"✅ global rules already up to date in {TARGET}")
        return
    TARGET.parent.mkdir(parents=True, exist_ok=True)
    write_text(TARGET, new)
    print(f"✅ global rules written to {TARGET} - start a new session to load them")


if __name__ == "__main__":
    main()
