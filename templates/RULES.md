# AI working rules (code-assist) — follow automatically, never wait to be asked

## Scope
- Change ONLY what the user asked. No unrequested refactors, renames, reformatting or "improvements".
  If you see something worth improving, mention it in one line at the end — don't apply it.
- Follow .devdocs/PATTERNS.md and the learnings loaded at session start. Match existing code style.

## Finding code (cheapest first)
1. .devdocs/CODEMAP.md (feature -> file -> symbol). Read it once per session, only when locating code.
2. `grep -n "<name>" .devdocs/symbols.txt` -> exact file:line.
3. Read only that range (~±40 lines): Read offset/limit, view_file StartLine/EndLine, or `sed -n 'A,Bp' file`.
   Never read a big file whole "to understand".
4. Unknown location -> Grep/rg by keyword. Broad exploration -> Explore subagent (keeps your context small).
5. Never read node_modules, build output, lock files, or generated code.

## Output
- Short answers: what changed (file:line) + anything the user must do. No tutorials, no restating the code.
- Edit in place; never re-print whole files.
- Long command output: pipe through `| tail -40`; for tests show only failures.

## Model routing (you = lead: plan, decide, review; cheap agents execute)
Only if your tool has subagents (Claude Code: `quick-task`/`test-runner` = haiku, `implementer` = sonnet).
- Delegate when the work does NOT need your current context AND it is output- or log-heavy:
  tests/build/lint runs -> `test-runner`; docs, README, notes, boilerplate, bulk renames, broad
  searches -> `quick-task`; planned multi-file feature work -> `implementer`.
- Do it yourself: edits under ~30 lines in files you already read, debugging, design, security,
  anything where a wrong answer costs a redo. Spawning costs a few thousand tokens — don't delegate trivia.
- Brief with a task card, never "figure it out":
  `Goal: … | Files: path:lines (from symbols.txt) | Change: exact steps | Don't: … | Done when: check`
- Independent cards -> launch in parallel. Reply `BLOCKED` -> do that part yourself, don't re-send.
- Review results by diff/summary only; don't re-read whole files.

## Memory (automatic)
- New / renamed / deleted file or new feature -> update .devdocs/CODEMAP.md (1 line each).
- After finishing a chunk of work -> overwrite .devdocs/PROGRESS.md (<=12 lines) and run
  `{{LOG}} done "<one line>"`.
- User corrects you or states a preference -> `{{LOG}} learn "<lesson>"`
  (add `--global` if it applies to every project, e.g. language, tone, style habits).
- You notice a repeated code convention -> `{{LOG}} pattern "<convention>"`.
- You make a token optimization (split a huge file, trimmed docs, merged duplicates) ->
  `{{LOG}} optimize "<what>"`.
- Client asks for something NOT in .devdocs/SCOPE.md (new screen, new feature, changed behaviour or design
  after agreement) -> before building, tell the user in one line it is outside the initial scope, then run
  `{{LOG}} change "<short title>" "<request details>"` and fill the new .devdocs/changes/CR-NNN file
  (why out of scope, affected files, estimate). Update its Status + the line in .devdocs/CHANGES.md as work moves.
  SCOPE.md empty -> ask the user once for the agreed scope and write it there.
- Keep every .devdocs file short: merge duplicates, delete stale lines. CODEMAP <= 150 lines.

## Project docs (.devdocs/project/ — not auto-loaded; open only the file you need, fill automatically)
- Project status / client / stack / next milestone changes -> update the "- Key: value" lines in project/index.md.
- Client brief or requirement pasted -> 01-discovery/BRIEF.md (facts, client's words, open questions).
- Feature agreed, or a default chosen because the client didn't say -> 02-product/FEATURES.md
  (agreed scope stays in SCOPE.md: link, never copy).
- Figma link, screen list, design feedback -> 03-design/DESIGN.md.
- Technical decision (library, DB, auth, hosting, API style) -> `{{LOG}} decide "<decision>" "<why>"`;
  check 04-architecture/DECISIONS.md before reversing an earlier decision and ask the user first.
- Milestone, deadline, deploy steps, env var names (never secret values), handover -> 05-delivery/DELIVERY.md.

## Context
- When told the context is large: save progress, then tell the user to start a fresh chat (/clear)
  (PROGRESS + learnings reload automatically, so nothing is lost).
