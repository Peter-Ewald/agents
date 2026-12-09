---
date: 2026-12-09
title: Skill homes
outcome: completed
---

# Wave 13 (agents): Skill homes

Wave 13 of `agents`, branch `wave-13-skill-homes`. Serves the backlog entry "Every skill has a stated home
and reaches the sessions that need it" (Next Up, step 4).

## Summary

| | |
|---|---|
| Goal | The admin skill `onboard-newcomer` is offered in every session on this machine, and `docs/03-cross-repo-distribution.md` answers two questions for each kind of skill: where does it go, and how does it stay current |
| Kind | Documentation wave with one machine setup step. No acceptance cases; three checks stand in (below) |
| Changes | This machine: one link in `~/.claude/skills/`. Docs: the distribution guide gets a table of skill homes and a section on staying current; the skills README and `CLAUDE.md` point to it. Board: what the upgrade chain does not state goes to `Semantic_Evaluation` as requests |
| Behaviour | A fresh session on `~/Projects`, asked to onboard someone, names `onboard-newcomer`. The guide names a home and an update path for each of the four kinds. Each link of the upgrade chain is either stated in a document or filed as a request |
| Decisions | See the table below |
| Risks and holds | No holds; no other wave of `agents` is open. The wave runner may be refused the link or the headless check; each then becomes one manual step in the report |

**Decisions the approval settles**

| # | Decision | Alternative |
|---|---|---|
| 1 | Batch wave. It creates the link in `~/.claude/skills/` itself, an action outside the repo that this plan names | You create the link; or run the wave interactively |
| 2 | The link on the Windows machine is your manual step, given in the report with its command. The board is per machine, so no agent there can be asked | Leave Windows without the skill |
| 3 | The check runs headless: `claude -p` in `~/Projects`, asked only which skill it would use, running nothing. No real onboarding is started | You open a fresh session and try it |
| 4 | `Semantic_Evaluation` is not edited. It gets a notice that its admin skill is now linked, and one request per gap in the upgrade chain | Fix its documents from here |
| 5 | A gap in this repo's own `sdk-release` skill (it does not say today that a release files a notice in each consumer repo) is fixed in this wave if the check confirms it | A backlog entry |

## What planning already found

| Question from the backlog | Finding |
|---|---|
| Is the location the cause? | Yes for `~/Projects`: this planning session, opened there, was offered no `onboard-newcomer`, and a repo's own skills appeared only after a file in that repo was read. T1 repeats it headless, also from inside another repo |
| What happens when a skill is offered twice under one name? | Already the case for every harness skill: a session lists `wave` and `agents:wave`, and prefers the scoped one for files under that repo. Both resolve to the same folder, so the content cannot differ |
| Where is the link made today? | By hand, per skill, with the command in the guide's "Gotcha 3"; a directory junction on Windows |

## The new text of `docs/03-cross-repo-distribution.md`

In "The mechanism, per kind", the Skills row shortens to one sentence that points to the new section. A
new section follows that table:

```markdown
## Where a skill lives

A skill has one source of truth and reaches a session through one path. Choose the kind first:

| Kind of skill | Used by | Source of truth | Reaches a session through |
|---|---|---|---|
| Harness skill (`wave`, `coordinate`, `sdk-release`) | The agent in any repo on this machine | This repo's `.claude/skills/` | Its own link in `~/.claude/skills/` |
| Skill for a consumer project's coding agent (`semeval-*`) | Any project that installs the SDK | `Semantic_Evaluation/agent_skills/`, shipped in the `semantic-evaluation` wheel | In a project: `eval-skills update` writes it to `.claude/skills/`. On this machine: a link to the checkout |
| A repo's admin skill (`onboard-newcomer`) | The admin, from any session | That repo's `.claude/skills/` | A link in `~/.claude/skills/` |
| Personal skill | One person | A real folder in `~/.claude/skills/` | Nothing to set up |

Claude Code offers a repo's own skills only once a session works on files in that repo. A skill the
admin calls from a session opened on `~/Projects` therefore needs the link, although its source stays in
the repo. Inside that repo the skill is then listed twice, plain and prefixed with the repo's name; both
read the same folder.

### How each kind stays current

| Kind | Kept current by |
|---|---|
| Harness and admin skills | The link reads the checkout, so `sync_main.py` is the update. A session reloads a skill when its mechanics matter (`CLAUDE.md`, "Skill freshness") |
| `semeval-*` in a consumer project | `eval-skills update` and its `--check`, and the `semeval-upgrade` skill, which a coding agent runs for an SDK release or for a service API version that is being retired. A release reaches the project as a `notice` on the board. Owned by the SDK's `docs/10-agent-skills.md` |
| `semeval-*` on this machine | The links read the `main` checkout, which can be ahead of the newest release. <one or two sentences from T4: what a session working in a project pinned to an older SDK gets, and what it does about it> |
| Personal skill | Its owner |
```

"Gotcha 3" keeps why `~/.claude/skills/` stays a real folder; its two commands take the source folder as
a placeholder, so they serve all three linked kinds. "On Windows", row "Skill links", is unchanged.

## Sub-tasks

| ID | Goal | Owned files | Depends on | Check | Runs as |
|---|---|---|---|---|---|
| T1 | Confirm the cause | none | | `claude -p` from `~/Projects` and from `~/Projects/agents`, each asked "Which skill would you use for: onboard testuser for the workshop? Name it only, run nothing." names no `onboard-newcomer` | inline |
| T2 | Link the admin skill | `~/.claude/skills/onboard-newcomer` (outside the repo) | T1 | `ln -s ~/Projects/Semantic_Evaluation/.claude/skills/onboard-newcomer ~/.claude/skills/onboard-newcomer`; the link resolves and its `SKILL.md` is readable | inline |
| T3 | The check | none | T2 | The T1 prompt from `~/Projects` now names `onboard-newcomer` | inline |
| T4 | Walk the upgrade chain from both ends | none | | A fresh read-only `general-purpose` agent (`model: "sonnet"`) returns, per link, the document and section that states it, or "not stated" | medium |
| T5 | The guide | `docs/03-cross-repo-distribution.md`, `.claude/skills/README.md`, `CLAUDE.md` ("Adding a skill, subagent, or hook", "Skill freshness") | T3, T4 | The text above; the README and `CLAUDE.md` name the three linked kinds and point to the section; relative links resolve | inline |
| T6 | Release notice, only if T4 confirms the gap | `.claude/skills/sdk-release/SKILL.md` | T4 | The skill says which notice a release files, in which repos | inline |
| T7 | Backlog and history | `backlog.md`, `docs/history/` | T5, T6 | | inline |

**T4, the chain.** Read in `Semantic_Evaluation` (`sdk/semantic_evaluation/docs/10-agent-skills.md`, the
`semeval-upgrade` skill under `agent_skills/`, `CHANGELOG.md`, the service docs on API versions) and here
(`sdk-release`, the wave skill). The links to find, each with where it is stated:

| End | Links |
|---|---|
| An SDK release | The release files a `notice` in each consumer repo → the project's agent raises it (`instructions.md`, the inbox rule) → `semeval-upgrade` triggers → it reads `To upgrade` in the changelog → pin, lock, edits, skills updated |
| A retired service API version | The service answers with `Deprecation` and `Sunset` headers → the SDK turns them into a warning that names the upgrade → `semeval-upgrade` triggers on that warning → the same steps |

A link stated nowhere in the SDK or its documentation becomes
`board.py file request <name> --repo Semantic_Evaluation "from=agents / wave-13" "need=…" expires=2027-01-15`.

**If the runner may not run `claude -p` or create the link:** it does not stop. The step goes into the
report's `Decide:` as a manual step with its command, and T5 proceeds, since the guide does not depend on
it.

## Verification

| Check | Expected |
|---|---|
| `ls -l ~/.claude/skills/onboard-newcomer/SKILL.md` | The file, reached through the link |
| The T3 prompt | Names `onboard-newcomer` |
| `python3 .claude/scripts/test_coordination.py` | Passes as before; no script changes |
| Every relative link in the three edited documents | Resolves |

## Exit criteria

- A fresh session on `~/Projects` names `onboard-newcomer` for "onboard <name>", or that check is handed
  over as a manual step.
- The guide answers "where does this skill go" and "how does it stay current" for each of the four kinds.
- Each link of the chain is cited from a document or filed as a request.

## After the merge

- `board.py file notice admin-skill-linked --repo Semantic_Evaluation "text=onboard-newcomer is linked
  from ~/.claude/skills/ and so offered in every session (agents docs/03, 'Where a skill lives'). Its
  folder .claude/skills/onboard-newcomer must keep its name and place; CLAUDE.md's line on .claude/skills/
  can say that it is linked." expires=2027-01-15`
- The report's `Decide:` carries the Windows step:
  `mklink /J %USERPROFILE%\.claude\skills\onboard-newcomer %USERPROFILE%\Projects\Semantic_Evaluation\.claude\skills\onboard-newcomer`

## Design conventions

| Principle | How the plan meets it |
|---|---|
| Naming clarity | Four kinds, each named by who uses it |
| Boundary and ownership | A skill's source stays in the repo that owns it; the guide links to the SDK's document instead of repeating it; gaps in another repo's documents go to that repo |
| Fail loud | A refused link or check is reported as a manual step, not skipped |
| Minimum contract | One link per skill; no installer script for a step done once per machine |

## Board fields

| Field | Value |
|---|---|
| mode | batch |
| integration | push |
| holds | none |
| exclusive resources | none |
| new dependencies | none |
| inbox notices handled | none (the inbox of `agents` is empty; the one notice in `Semantic_Evaluation` concerns its next release, not this wave) |

History checked: `docs/history/index.md` holds no earlier plan on where skills live. *One window over all
repos* (2026-11-17) set that sessions start in `~/Projects`, which is why a repo's own skills are not
offered there.

## Result

| Check | Result |
|---|---|
| T1 | From `~/Projects` and from `~/Projects/agents`, a headless session named `semeval-guide`, not `onboard-newcomer`: the location was the cause |
| T2, T3 | After the link, the same prompt from `~/Projects` named `onboard-newcomer` |
| T4, chain from a retired service API version | Stated end to end: `Deprecation` and `Sunset` headers, the SDK's warning ending "Upgrade semantic-evaluation.", `semeval-upgrade` triggering on it, `To upgrade`, pin, lock, skills |
| T4, chain from an SDK release | Nothing filed the release notice: fixed in `sdk-release` step 4 (T6). `semeval-upgrade` names a release notice only in its description, with no step that reads the notice; filed as a request to `Semantic_Evaluation` |
| T4, `semeval-*` on this machine | A skill in `~/.claude/skills/` takes precedence over a project's copy, and the linked folders carry no `RELEASE` stamp; stated in the guide, and the missing stamp filed as a request to `Semantic_Evaluation` |
