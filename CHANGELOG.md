# Changelog

## v1.3.0 — 2026-12-14

### Added
- Project docs for running many client projects at once: `.devdocs/project/` with `index.md`
  (one-page dashboard: client, status, stack, next milestone, links) and phase docs
  `01-discovery/BRIEF.md`, `02-product/FEATURES.md`, `03-design/DESIGN.md`,
  `04-architecture/DECISIONS.md`, `05-delivery/DELIVERY.md`. Created by install and, for existing
  projects, automatically on the next session. Never auto-loaded (no extra tokens); RULES tell the
  agent which file to fill when a brief, feature, design, decision or milestone comes up.
- `log.py decide "<decision>" ["<why>"]`: dated line in DECISIONS.md, duplicates skipped.
- `report.py --projects`: one status line per project on this PC (status, next milestone,
  waiting on client).

## v1.2.0 — 2026-11-29

### Changed
- Project memory folder renamed `.ai/` -> `.devdocs/` (neutral name for client repos).
  Existing projects migrate automatically on the next session, install or log command: the folder is
  moved with every note intact, missing template files are added, `.ai/` is removed, and the
  code-assist blocks in CLAUDE.md/AGENTS.md plus `.gitignore` / `.git/info/exclude` entries are rewritten.
  If both folders already existed, `.devdocs/` versions win and conflicting old files are kept in
  `.devdocs/_old_ai/`. A foreign `.ai/` folder (no CODEMAP/PROGRESS/RULES) is left untouched.
  Commit the rename in projects where `.ai/*.md` was tracked.

### Added
- `/global-set-rules` skill: writes the standard global rules (`skills/global-set-rules/RULES.md`) into
  `~/.claude/CLAUDE.md` inside a marked block (old file backed up once). Setup links every
  `skills/<name>` folder into `~/.claude/skills/`.

## v1.1.0 — 2026-11-28

### Added
- Model routing: setup installs `quick-task`, `test-runner` (haiku) and `implementer` (sonnet)
  subagents; RULES teach the lead model when to delegate and how to brief with a task card.
- Auto-update: daily background check; a new release on `main` is pulled and applied automatically.
  `/code-assist update` checks immediately. Off with `CODE_ASSIST_AUTO_UPDATE=0`.
- Token report shows usage per model and subagent share.
- Project `.ai/RULES.md` is re-rendered automatically when the skill changes.
- Client change-request tracking: `.ai/SCOPE.md` (initial scope), `log.py change` creates one doc per
  out-of-scope request in `.ai/changes/CR-NNN-*.md` with an index in `.ai/CHANGES.md`. RULES tell the
  agent to flag and log such requests before building them.

## 2026-11-14

### Documentation
- Full English documentation in `docs/`: getting started, commands, how it works, AI tools,
  configuration, troubleshooting.

### Changed
- Claude Code hooks now go in `.claude/settings.local.json` (per PC, git-ignored). Shared
  read-deny rules stay in `.claude/settings.json`. Older installs are migrated when you re-run `init`.
- `.ai/RULES.md` and `.claude/settings.local.json` are added to `.gitignore`, because they contain
  paths for one PC.
- Data from the old `token-saver` name is now merged correctly even if `~/.claude/code-assist`
  already exists.

### Added
- **Cursor** support: global hooks in `~/.cursor/hooks.json`.
- **OpenAI Codex** support: global hooks in `~/.codex/hooks.json`, skill link in `~/.agents/skills`.
- **Google Antigravity** support: global hooks in `~/.gemini/config/hooks.json`, skill link in
  `~/.gemini/config/skills`.
- Windows support: `setup.ps1` and `install.ps1`, UTF-8-safe hooks, and automatic detection of the
  Python command.
- `AGENTS.md` block so any agent that reads it shares the same memory.

### Renamed
- `token-saver` → `code-assist` (repository, skill, data folder, environment variables).

## Initial release
- Project memory files, symbol index, Claude Code hooks, preference learning, token report.
