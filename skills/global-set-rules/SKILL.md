---
name: global-set-rules
description: Writes the user's standard global development rules into ~/.claude/CLAUDE.md on this PC (GitHub cleanliness, model routing, testing strategy, docs/handover, execution principles). Use when the user says "/global-set-rules", "set global rules", "global rules set koro", or sets up a new PC.
---

# global-set-rules

Run (use `python` or `py -3` if `python3` is missing):

```
python3 ~/.claude/skills/global-set-rules/apply.py
```

- The rules live in `RULES.md` next to this file; the script copies them into `~/.claude/CLAUDE.md`
  between `<!-- global-rules:start -->` and `<!-- global-rules:end -->`. Anything outside that block is kept.
- If `~/.claude/CLAUDE.md` exists without the block, it is backed up to `~/.claude/code-assist/backup/` first,
  then replaced.
- Report the script's one-line result to the user and tell them to start a new session so the rules load.
- To change the rules permanently, edit `RULES.md` in the code-assist repo (not `~/.claude/CLAUDE.md`), push,
  and run this skill again on each PC.
