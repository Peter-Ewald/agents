# Claude Code — Working Instructions

@instructions.md

The file above is the shared source of truth for all conventions. The sections below add Claude
Code-specific mechanics that extend or override it.

---

## Adding a skill, subagent, or hook

This repo's content doesn't reach other repos by itself — see `docs/03-cross-repo-distribution.md` for
the mechanism and its gotchas. Subagents and hooks are already covered by the existing `~/.claude/agents`
symlink and global `~/.claude/settings.json` registration. Skills are not: each one needs its own symlink
into `~/.claude/skills/`, whether it is a harness skill from this repo, a `semeval-*` skill or a repo's
admin skill (`onboard-newcomer`). The guide's "Where a skill lives" names each kind's source and how it
stays current.

## Phase tracking

The `wave` skill writes the current phase to a file the statusline shows; see that skill for the
mechanism. There is no separate todo list to keep in step.

## Token economy

Every tool call re-sends the whole conversation, so cost grows with context size times call count.

- **Locate before reading.** Grep or Glob for the symbol first, then read the relevant line range of a
  large file rather than the whole file. The same applies to commands and API calls: prefer a filtered or
  quiet form (`pytest -q`, `git log --oneline`, a `jq` filter on JSON) over raw verbose output; for
  anything fetched over HTTP (a Langfuse trace, an API response), write it to a scratch file first and
  filter before reading, rather than letting the raw payload enter context. Delegate a payload you must
  read in full (a large diff, a trace with no obvious filter) to a subagent so the raw data lives in its
  context, not this one's.
- **Delegate execution, keep judgment.** Scoped implementation goes to the implementer tiers
  (`implementer-light`, `-medium`, `-strong`; see the `wave` skill's `tiers.md`): the cheapest tier that can
  do the sub-task well, never a cheaper one. Open-ended searches go to `Explore` or a `general-purpose`
  agent, which run on Sonnet by default (`CLAUDE_CODE_SUBAGENT_MODEL`); pass `model: "haiku"` for a plain
  lookup. Forks inherit this conversation and its model, so use one only when the full context is the
  point.
- **A deck's visual check runs in `deck-visual-check`**, never in the main session, whatever the `pptx`
  skill's Visual QA says: slide images cost about 1,500 tokens each and are re-sent with every later
  call. A deck built by a script gets every slide on the first round and only the changed slides after a
  fix; a deck the user maintains that the agent edited gets only the changed slides; a deck the user
  edits in PowerPoint gets no check. The main session acts on the defect list the agent returns.
- **One session per piece of work.** After a wave commits, or when switching topic, suggest `/clear`:
  the topic's backlog, `docs/history/`, and the code carry everything across sessions.

## Skill freshness

`doc-conventions` is `paths`-triggered — Claude Code reloads its full content automatically on every
markdown read/edit, so it's structurally guaranteed fresh. Every other skill (`wave`, `coordinate`,
`ruff-cleanup`, `sdk-release`, `design-conventions`, `langfuse-upgrade`, `message-to-others`, the
`semeval-*` skills and
`onboard-newcomer`) has no file-glob trigger — it's matched by
natural language or invoked explicitly — and its content is NOT reinjected across context compaction the way
`instructions.md`/`CLAUDE.md` are via `reinject-instructions.py`. A memory of having read one of these
early in a long conversation is not the same as it actually being loaded now.

Don't work from that memory. Invoke the skill via the Skill tool at the moment its specific mechanics
actually matter — starting a wave's Implement phase, running a cleanup, cutting a release, finalizing a
design decision — so the exact procedure loads fresh rather than being reconstructed from a fading
impression of an earlier read.

## Session plan location

Claude Code's native plan mode already writes the session plan to a durable, per-session file at
`~/.claude/plans/<slug>.md` — not the scratchpad, and not discarded when the session ends. Write (and
revise) the session plan there, the same file plan mode already manages; no separate scratchpad copy is
needed. Once approved, the plan is filed as the wave's `plan` entry on the coordination board (see the
`wave` skill), and that entry is the plan the wave agent works from until it is archived.

## Plan history archiving

When a wave's Documentation update phase reaches the `docs/history/` step (see `instructions.md`, Plan
history), copy the plan (the board's plan entry body, or `~/.claude/plans/<slug>.md` for a plan never filed) into `docs/history/YYYY-MM-DD-<slug>.md`
in the target repo, prefixed with the date/title/outcome header, and append its line to
`docs/history/index.md`. Do this whether the wave completed or was dropped partway through — a dropped
plan still archives at the point the user decides not to proceed, with outcome `dropped` and the stated
reason, rather than waiting for a wave that will never reach its Documentation update phase.

## Shell commands and git

Pass commit messages via `-m "…"` directly — no HEREDOC in the `git commit` invocation, and no `Co-Authored-By` trailer. (Both diverge from Claude Code's own default git behavior, which uses a HEREDOC and adds a trailer.) Inside a wave the wave agent commits, pushes and integrates on its own once the done check passes; the plan approval is the OK. Outside a wave, draft the message in chat and run `git commit` only after I say OK.

Backlog curation I ask for (edits to a topic's backlog only: `backlog.md`, or the topic's backlog file in a repo with topics) needs no separate OK: commit it and integrate it the repo's way. That means a push where the repo integrates by push, or a pull request the agent opens and completes itself where `main` needs one. For a pull request: commit on a branch in the main checkout, complete the pull request, switch back to `main`, delete the branch, and run `~/Projects/agents/.claude/scripts/sync_main.py <repo path>` so `main` carries the change. The coordinator never reads a backlog, so such an edit needs no message on the board; it only removes a board `request` it turns into a backlog entry (see the `wave` skill's `board.md`).

Keep the session's working directory where it is. Run a command in another folder with `git -C <dir>`, absolute paths, a tool's own option (`uv --directory <dir> run …`) or a subshell `( cd <dir> && … )`, never a bare `cd <dir> && …`: in the main session a top-level `cd` carries over to every later command, and path-scoped skills (`doc-conventions`) only match files under the working directory. The `keep-working-directory.py` hook blocks such a `cd`, except back to the session's start folder or into the root of a wave worktree, where the `wave` skill moves on purpose.

## Chat vs. file updates

File changes are gated by plan mode's approval (see `instructions.md`, Working Mode) once a concrete plan
is being finalized — not by a separate verbal go-ahead. Discussion, research, and backlog curation happen
in normal mode and don't need this gate at all. Once a topic reaches the point of finalizing a concrete
plan, only touch files after exiting plan mode — either through plan mode's own approval prompt, or for
changes small enough that plan mode was skipped entirely.

This still applies per topic: in a single conversation some topics may already be past approval while
others are still being discussed. Only touch files for topics that have actually cleared plan mode.

## Chat answer style

Every message follows `instructions.md`'s "Talking to the User": first line, the sections Decide, Be
aware and Done, last line with the next step. After updating files, the Done section is the summary.
During discussion: answer in chat. For each topic or question, name it explicitly and give enough context that the answer stands on its own.
Always: visually separate distinct topics with headings, blank lines, or bullet points — don't run multiple topics together in one paragraph.

At the very end of every turn, after the last line, add to your output an empty line followed by two
horizontal rules.