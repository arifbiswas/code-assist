# Global Development Rules & Workflow

Follow these rules across all projects and sessions unless explicitly instructed otherwise.

## 1. GitHub Cleanliness
- Never push Claude-related words, references, metadata, or internal AI instructions to GitHub.
- Do NOT add `Co-Authored-By: Claude ...` trailers to commits or "Generated with Claude Code" lines to PR descriptions.
- No Claude-generated comments, Claude-specific docs, or AI tool references in production code or commit messages.
- Do not commit AI-tooling files (e.g. `CLAUDE.md`, `.claude/`, `AGENTS.md`, `.ai/symbols.txt`, `.ai/RULES.md`) unless explicitly asked. Exception: `.ai/*.md` project memory IS committed (keeps progress/scope/change requests across PCs and re-inits); keep it free of AI/tool names. Hide them locally: add to `.git/info/exclude` (not `.gitignore`, which is pushed) and run `git update-index --skip-worktree` on tracked ones, so they never show in `git status`.
- Keep repositories clean and professional.

## 2. Model Selection (task routing)
Delegate by task size — do not spend the main model on simple work:
- **Simple tasks → Haiku.** Writing/updating docs, README, progress/handover notes, small isolated edits, renames, formatting, config tweaks, boilerplate, simple searches/summaries → delegate to the `quick-task` agent (Haiku).
- **Testing → Haiku.** Running, writing, validating tests and routine failure analysis → delegate to the `test-runner` agent (Haiku).
- **Normal/medium logic → Sonnet.** Feature implementation, debugging, refactoring, code review, UI/UX → handle directly, or delegate with `model: "sonnet"`.
- **Complex/critical logic → Opus.** Architecture, tricky algorithms, security-sensitive or high-risk changes → handle in the main session (Opus).
- If a simple-looking task turns complex, escalate it back instead of letting Haiku guess.

## 3. Testing Strategy
- Don't test every feature during development; avoid unnecessary test runs and cycles.
- Test only critical, security-sensitive, and high-risk functionality during implementation.
- Defer routine/comprehensive regression testing and non-critical validation until explicitly requested.

## 4. Documentation & Session Continuity
After each development task:
- Update relevant project docs: what was implemented/modified, key technical and architectural decisions, config changes and dependencies.
- Update remaining tasks, known issues, and pending work.
- Keep docs consistent with the codebase; avoid duplicate or unnecessary doc files.

Session handover — before finishing a task:
- Review relevant docs and update implementation progress.
- Record unfinished work, important context, and instructions for continuing.
- The next session must be able to continue directly without repeating work or rediscovering decisions.

## 5. General Execution Principles
- Prioritize efficient implementation over unnecessary analysis.
- Avoid overengineering and unnecessary abstractions.
- Reuse existing architecture, conventions, and components.
- Don't modify unrelated functionality; keep changes focused on the request.
- Minimize token usage and expensive model usage.
- If a task is ambiguous or needs a significant architectural decision, clarify before assuming.

**Priority:** code quality, cost efficiency, focused implementation, clean GitHub repos, reliable session continuity.
