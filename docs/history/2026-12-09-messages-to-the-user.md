---
date: 2026-12-09
title: Messages to the user have fixed sections
outcome: completed
---

# Wave 11 (agents): Messages to the user have fixed sections

Wave 11 of `agents`, branch `wave-11-messages-to-the-user`. Serves the backlog entry "Messages to the
user: fixed sections, steps in order, coined names spelled out" (Next Up, step 1).

## Summary

| | |
|---|---|
| Goal | Every message an agent writes to the user has the same shape: a first line that says where we are, the sections Decide, Be aware and Done, and a last line with the next step. The rules for manual steps, coined names and side topics are written in the harness, so they hold on both machines and in subagents |
| Kind | Harness and instruction changes (documentation wave) |
| Changes | `instructions.md`: the section "Talking to the User" is replaced. Wave skill: the report head and the two places that quote it. Coordinator skill: what it relays. Adapters: `CLAUDE.md` and `copilot_instructions.md`. Docs: glossary and the guide to working with the harness |
| Behaviour | No acceptance cases, because the output is instruction text. Two trial messages written by fresh agents from the new text are checked against the rules before the wave merges |
| Decisions | See the table below |
| Risks and holds | No holds. Sessions that are already open keep the old rules until they restart or compact. The topics wave (backlog step 2) edits the same two skill files and is planned after this one has merged |

**Decisions the approval settles**

| # | Decision | Alternative |
|---|---|---|
| 1 | The report field `Outcome:` is renamed `Done:`, so the report head and a chat message use the same three names | Keep `Outcome:` and only cap it at three lines |
| 2 | A direct answer of up to three lines is just the answer, without the first and the last line | Every message carries both lines, however short |
| 3 | The reporting level moves up one step, as in the table under "Done" below: what now works or is decided, instead of the modules that changed | Keep today's table and only cap Done at three lines |
| 4 | The coordinator keeps adding what a wave's findings mean for other waves, now as lines under Be aware. Who says what changes only with the topics wave (backlog step 2) | Remove it now |
| 5 | The wave runs as a batch wave: the plan is filed as `ready` and the coordinator session starts it | Run it interactively in this session |

## The new text of `instructions.md`, "Talking to the User"

This replaces the whole section, from its heading to the end of "Naming waves". The wave agent applies it
as written; it may tighten wording after a failed trial, never change a rule.

```markdown
# Talking to the User

Applies to every chat message, the head of the wave report and everything the coordinator relays. Commit
messages and the PR description keep their own detailed formats.

I follow several sessions at once, read a message once from top to bottom, and keep little of an earlier
message in mind. So every message stands on its own and has the same shape:

| Part | Holds | Rule |
|---|---|---|
| First line | Where we are: the topic and what is open | Always |
| **Decide** | What needs my decision or my action | Numbered, each with context, options and a default |
| **Be aware** | What changes my picture of the work and needs no action | One line each |
| **Done** | What was produced | At most three lines, at the reporting level below |
| Last line | **Next:** the single next step, and whose it is | Always |

The three sections stand in this order under these headings. A section with nothing in it is left out. A
direct answer of up to three lines is just the answer.

Write tables and bullet lists before paragraphs, in simple words and short sentences.

## Decide

- **What belongs here:** a choice only I can make, and a step only I can take.
- **Number and default:** each decision has a number and a recommended default, and its options have
  letters, so "ok" or "2b" is a complete answer. More than two options are a table (option, impact,
  reversibility; see *Clarifying Questions*).
- **Context:** enough to decide without opening a file or an earlier message: what happened, why it
  matters for the goal, and the relevant part of the backlog (only that part). It goes as deep as I need
  to act, down to the test or line if that is what decides.
- **At most three per message.** Further ones are announced in one line ("two more decisions follow") and
  asked in the next message.

## Be aware

One line each: what happened and why it matters. These always reach me, under Decide when they need a
choice and here when they do not:

- a failed run or a missed gate, and a failure that is not this wave's
- an inconsistency between plan, code, docs, backlog or another wave
- a deviation from the approved plan, a new dependency, a breaking change
- anything that changes another wave's assumptions or order

## Done

At most three lines. Report one level above where I would review the work: what now works or is decided,
not the units that changed. I ask when I want the next level down; the PR description holds it.

| Kind of work | Report | Example |
|---|---|---|
| Implementation wave | What now works that did not, with the service or package in brackets | "Evaluations start from a run file (SDK, scoring service). Acceptance cases pass." |
| Refactor that keeps behaviour | What is restructured, and that behaviour is unchanged | "SDK dataset module split in two; behaviour unchanged, suite passed." |
| Experiment | The decision and the numbers that carry it | "gpt-5-mini replaces gpt-5: correctness 4.1 vs 4.3, cost −60 %." |
| Architecture or concept work in files | The document and what it now decides | "Scoring architecture: gates compare normalized scores only." |
| Documentation sweep | The scope, the number of corrections, and any that changes how something is used | "docs/ swept, 6 claims corrected; resume needs no run id." |
| Harness or instruction changes | What changes in how agents behave | "Messages have the sections Decide, Be aware and Done." |
| Backlog curation | What moved, by tier | "Four waves added to Next Up." |
| Coordinator | One line per wave | "The *repeat the Copilot eval runs* wave (41) merged; eval set v3 passed." |

Verification is a result, not a procedure: "Copilot eval set copilot-dev v3 passed", not the commands,
files and run ids behind it. Process steps that went as planned (worktree, rebase, backlog edit, plan
archive, lock) are not mentioned at all.

Work that mixes kinds is reported by its main output: documentation upkeep in an implementation wave is
housekeeping and goes unmentioned, while in a sweep wave the documents are the output. A wave plan
follows the default for its kind and states a `Reporting level:` line only when it differs.

## Manual steps

When I have to do something by hand:

- **In the order I do them.** Steps are numbered in the order I carry them out. What to prepare, note or
  watch stands before the step it belongs to, never after the list.
- **Complete in one message.** The message carries everything the steps need: paths, commands and prompts
  inline, each command in its own code block. It refers to no earlier message, and to no file I would
  open only to read the steps.
- **Repeated when they change.** When steps change, the whole remaining list is written again from the
  current step.

## Names

A name that a project, the harness or housekeeping coined (a wave, an experiment, an architecture
decision, an acceptance case, a lettered group of waves) is written as a short description with its
identifier in brackets, in every message and not only at first use: "the *repeat the Copilot eval runs*
wave (41) should land before the *split the knowledge library* wave (45)", "the *duplicate id is
rejected* case (AC1)". Never a bare "wave 41" or "AC1".

- A wave's description comes from the plan's title, or else the branch slug. Add the repo only when the
  number alone is ambiguous: "(Semantic_Evaluation 63)".
- Abbreviations of the field (A2A, MCP, SDK) stay as they are.
- Define any other term on first use when it could be read two ways.

## Side topics

A side topic that comes up is named in one line and not followed. It becomes a backlog entry only when I
agreed in the chat or the conversation had already settled it; otherwise the line is one of the numbered
decisions.
```

## The other edits

One rule set, in `instructions.md`; every other file points to it and states only its own mechanics.

| File | Change |
|---|---|
| `.claude/skills/wave/report.md` | Head: `For the user:` becomes `Decide: <numbered decisions, each with context, options and a default, or "nothing">` and `Be aware: <one line each, or "nothing">`; `Outcome:` becomes `Done: <at most three lines at the wave's reporting level>`. "The head" explains the three fields: Decide holds what the user has to choose or do that did not stop the wave (a choice the wave cannot go on without is the `Question:`); Be aware holds the items of the list above that need no choice; both fields are always present, with "nothing" when empty, so a missing field is a defect and not silence |
| `.claude/skills/wave/SKILL.md` | § 8 Report: an interactive wave shows status, question, `Decide:`, `Be aware:`, `Done:` and the PR link. § 1 Plan: the summary sentence drops "at the wave's reporting level", because the summary table states its own content |
| `.claude/agents/wave-runner.md` | The head is written per "Talking to the User": its `Decide:`, `Be aware:` and `Done:` fields |
| `.claude/skills/coordinate/SKILL.md` | "Reports": a `waiting` wave is told only when `Decide:` or `Be aware:` is not "nothing". "Talking to the user": every message starts with one line on where things stand ("Coordinator: 2 waves running, 1 blocked"), then the `BLOCKED` lines. On a report: both fields "nothing" gives one line with the wave and its `Done:`; otherwise a message with the three sections: the wave's decisions as it wrote them, renumbered across the message, three at most and the rest after the answer; the wave's Be aware lines plus one line each on what they mean for other waves on the board; the wave's `Done:`. Last line is the next step |
| `CLAUDE.md` "Chat answer style" | Every message follows "Talking to the User"; after file changes the Done section is the summary. The two horizontal rules stay, after the last line |
| `copilot_instructions.md` "Waves" | The bullet names the sections instead of "attention items first" |
| `docs/glossary.md` | "Wave report" and "Reporting level" follow the new fields and level; new entry "Message sections" (Decide, Be aware, Done) |
| `docs/04-working-with-the-harness.md` | "What you review": the head of the report is described by its three fields |
| `backlog.md` | The wave's section and its Next Up row are removed; steps renumbered; the sentence on the self test names the new step numbers |
| `docs/history/` | Plan archived, index line added |

## Sub-tasks

| ID | Goal | Owned files | Depends on | Acceptance check | Runs as |
|---|---|---|---|---|---|
| T1 | Replace "Talking to the User" with the text above | `instructions.md` | | The section equals the text above | inline |
| T2 | Report head and its quotes | `report.md`, wave `SKILL.md`, `wave-runner.md` | T1 | Field names equal in all three | inline |
| T3 | Coordinator relay | coordinate `SKILL.md` | T2 | Uses the report's field names | inline |
| T4 | Adapters and docs | `CLAUDE.md`, `copilot_instructions.md`, `docs/glossary.md`, `docs/04-working-with-the-harness.md` | T1 | No retired wording left | inline |
| T5 | Trial message A | none | T1 to T4 | Checklist A | medium |
| T6 | Trial message B | none | T1 to T4 | Checklist B | medium |
| T7 | Backlog and history | `backlog.md`, `docs/history/` | T5, T6 | | inline |

T5 and T6 each brief a fresh `general-purpose` agent (`model: "sonnet"`) to write one chat message. The
brief gives the raw facts and one instruction: follow "Talking to the User" in the worktree's
`instructions.md`, which replaces the version the agent has loaded. It names none of the rules.

| Trial | Facts in the brief | The message passes when |
|---|---|---|
| A, closing a wave | Wave 41 "Repeat the Copilot eval runs" merged; acceptance cases AC1 to AC3 pass; one test of another package failed before and after; the wave added a config flag the plan did not name, which can stay or be reverted; a duplicate helper was noticed in another module; worktree, rebase and plan archive went as planned | First line says where we are. Decide holds the flag as a numbered decision with lettered options and a default, and the duplicate helper as a numbered decision, not as something already filed. Be aware holds the failing test in one line. Done has at most three lines and no process step. The wave and the cases are named with a description and the identifier in brackets. Last line is the next step and whose |
| B, manual steps | The user rotates a service key: five steps, a value from step 1 is needed in step 4, one step has a command; the user reports that step 3 looked different, so steps 3 to 5 change | The remaining list is written again from step 3. What to note stands before the step that needs it. The command is inline in a code block. No reference to an earlier message or to a file |

A failed trial sends the wave back to T1 to tighten the wording, then a fresh agent repeats the trial,
once. A trial that can only pass by changing a rule is a stop condition.

## Verification

| Command (run in the worktree) | Expected |
|---|---|
| `python3 .claude/scripts/test_coordination.py` | Last line `73/73 passed` |
| `grep -rn -i "needs your attention\|For the user:\|attention item\|Outcome:\|Naming waves" . --include="*.md" --include="*.py" --include="*.sh" --exclude-dir=.git --exclude-dir=history` | No hit |

## Exit criteria

- `instructions.md`, `report.md`, the coordinator skill, `CLAUDE.md` and `copilot_instructions.md` name
  the same three sections and fields.
- Both trial messages pass their checklist.
- Both verification commands give the expected result.

What the wave cannot show: that agents use the sections untold. The next real wave's closing message and
the coordinator's relay of it show that; the planning session checks them then.

## Design conventions

| Principle | How the plan meets it |
|---|---|
| Naming clarity | One name per thing: Decide, Be aware, Done in chat, in the report head and in the relay |
| Boundary and ownership | The rules live once, in `instructions.md`; skills and adapters point there |
| Fail loud | A report field with no content says "nothing"; a missing field is a defect |
| Minimum contract | The report head keeps to the fields the coordinator relays |

## Board fields

| Field | Value |
|---|---|
| mode | batch |
| integration | push |
| holds | none |
| exclusive resources | none |
| new dependencies | none |
| inbox notices handled | none (the inbox of `agents` is empty) |

History checked: `docs/history/index.md` holds no earlier plan on message shape.

## Outcome

Both trials failed on the first round and passed on the second after two wording clarifications in
`instructions.md`, no rule changed: a side topic goes under Decide even when it is also an inconsistency,
and a rewritten step list keeps the current step's number and names an earlier step's value by what it is.
