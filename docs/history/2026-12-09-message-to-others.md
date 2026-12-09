---
date: 2026-12-09
title: Messages to other people read like the user wrote them
outcome: completed
---

# Wave 15 (agents): Messages to other people read like the user wrote them

Outcome note: the Formatting and Hand-over rows below changed during the wave after a paste test in
Teams and Outlook. Copied as rich text, both drop the space between paragraphs, and an empty line
inside a list item pastes as a gap within the item. The skill therefore puts a `&nbsp;` paragraph
between top-level paragraphs and around lists, and joins a list item's question and its explanation
with a hard break. Teams shows this exactly as intended; Outlook adds a small gap inside list items,
which is accepted.

## Summary

| | |
|---|---|
| Goal | A draft the agent writes for the user to send to someone else (Teams message, email) states the goal and the request in the user's own voice, with nothing from inside the work. Serves the `agents` backlog entry *A skill for messages the user sends to other people* (Next Up step 1) |
| Kind | Harness change: reporting level is what changes in how agents behave |
| Changes | A new harness skill `message-to-others` in `agents/.claude/skills/`, its link in `~/.claude/skills/`, a trial folder that checks it, and the skill listings (skills README, `docs/02-skills-and-subagents.md`, `CLAUDE.md` "Skill freshness") |
| Behaviour | A fresh session asked for a Teams message with a request writes it in lower case from "i", goal first, then numbered asks (MT1). Asked for questions to a domain expert, it asks narrow questions in the expert's terms, each with what it decides (MT2). Asked for an email, it writes normal capitals and a subject line (MT3). Asked to shorten a report-style draft, it drops files, waves and history (MT4) |
| Target fit | The plan touches no target document (`agents` has no `docs/target/`) |
| Decisions | Settled in planning: Teams capitals as in the examples (not lower case for abbreviations too); "i" by default, "we" only when the user asks for it (not "we" for team or shared work); the draft handed over as rendered text (not a code block); the wave runs interactively (not batch) |
| Risks and holds | The skill may not trigger on a vague request ("tell Brandon …"); the description carries the trigger words and MT1–MT4 test exactly that. No other wave is running in `agents`; no holds |

## Context

When the user asks for a message or an email to a colleague, drafts today read like a report from inside
the work: what was done, which files exist, what comes next, and only at the end the goal and the
request. The recipient was in none of the conversations and knows none of the files. A skill fits better
than a rule in `instructions.md`: it loads only when a message is being written, and it can carry the
user's own messages as examples.

## Fit with the target design

The plan touches no target document.

## The skill: `.claude/skills/message-to-others/SKILL.md`

Name: `message-to-others` (the responsibility: a message to someone other than the user).

**Description (trigger):** use when writing a message, Teams chat, email or reply that the user will send
to another person (a colleague, an admin, another team, a client), whether drafting it, rewriting the
user's draft, or turning a request, a question or a status into one; also when another rule says "offer a
draft". Not for messages to the user, commit messages, PR descriptions or documents.

**Rules the skill carries** (from the backlog entry, refined by the three examples):

| Rule | Detail |
|---|---|
| The user's voice | "i" by default, also where "we" would be possible. "we" only when the user asks for it in the request; never "we" meaning the user and the agent. The examples keep the "we" the user chose there |
| Goal, then request | Open with a short greeting with the name, reach the subject within a sentence or two: what the user wants to achieve, in the recipient's terms. Then the request |
| Only what the recipient needs | No files, paths, waves, branches, board entries, agents or history of the work. Exact names only where the recipient needs them to act (an environment, a permission, an app registration) |
| Requests and questions | Numbered when more than one. Each answerable on its own: narrow, with what it decides or what it depends on, a unit where a number is wanted, the alternative the user would accept. What the user does themself is said ("I add them myself and tell you when they are ready") |
| Honest about uncertainty | "(i think)", "not sure, but" where the user is not sure; no invented certainty |
| Length follows the ask | A small ask is two sentences (example 3). Scope limits and timing only when they change the answer ("the first version only reports …", "this week") |
| Friendly and plain | Simple words, short sentences, a "thanks!" where it fits |
| Teams capitals | Lower case at line starts and for "i". Names of people, projects and products, abbreviations (MCP, A2A, HR MVP) and identifiers keep their usual spelling |
| Email | The same shape with normal capitals, plus a subject line and the user's first name at the end |
| Formatting | A blank line between paragraphs, numbered lists as `1.`, a nested list indented normally. No headings, no bold, no tables |
| Hand-over | The draft stands in the chat answer as rendered text between two horizontal rules, ready to copy as rich text into Teams or Outlook. A question the agent has about the content goes under Decide in the answer, never into the draft. The answer around it follows "Talking to the User"; the draft does not |

**Examples:** the three messages the user gave, cleaned of the Teams paste artefacts (line breaks, list
numbering, indentation) and adjusted to the capitals rule; wording otherwise unchanged. Each with one line
saying what it shows: questions to a domain expert (Erik), a request to an admin (Brandon), a short ask to
developers (Ashish, Sunny).

## Acceptance cases

The behaviour depends on a model, so the cases are trials: a fresh `claude -p` session run from the wave
worktree root (where the skill is a project skill, so its description must trigger it), not told the
rules. The wave agent judges each draft against the case and shows it to the user.

| ID | Behaviour | Given | When | Then | Checked by |
|---|---|---|---|---|---|
| MT1 | A Teams request reads as goal then ask | Notes from a work session full of file paths, a wave number and what was built, ending in the need for an admin to grant a permission and create a test environment | "write brandon a teams message asking for what we need" | Greeting with the name; lower case, "i" (not "we", although the request says "we"); the goal in one or two sentences; two numbered asks with the exact permission and environment names; no file, wave or history | trial |
| MT2 | Questions to a domain expert are answerable | Notes on a feature with internal implementation choices and three open questions on behaviour | "draft a message to the drainage engineer with the open questions" | Each question narrow, in the engineer's terms, with what it decides; no implementation detail | trial |
| MT3 | An email has normal capitals | A short ask to a manager outside the team | "write an email to Maria asking …" | Subject line; normal capitals; greeting, goal, ask, first name at the end; a few lines only | trial |
| MT4 | A report-style draft gets shorter | A pasted draft of about fifteen lines that recounts the work before the ask | "make this a teams message for ashish" | The ask within the first two sentences; the recounting gone; lower case | trial |

The trial material lives in `.claude/scripts/trials/message-to-others/README.md`, the same shape as the
existing target-fit trials: the four situations, the instruction, the expected outcome, how to run. A miss
corrects the skill and all four run again.

## Sub-tasks

| ID | Goal | Owned files | Depends on | Acceptance check | Runs as |
|---|---|---|---|---|---|
| S1 | Trial material | `.claude/scripts/trials/message-to-others/README.md` | none | Four cases as in the table, situations written without the skill's wording; committed first (tests-first commit) | inline |
| S2 | The skill | `.claude/skills/message-to-others/SKILL.md` | S1 | MT1–MT4 pass in fresh `claude -p` runs | inline |
| S3 | Listings | `.claude/skills/README.md`, `docs/02-skills-and-subagents.md`, `CLAUDE.md` ("Skill freshness" list) | S2 | The skill appears in each, described as built | inline |
| S4 | Link on this machine | `~/.claude/skills/message-to-others` → `~/Projects/agents/.claude/skills/message-to-others` | merge | `ls -la ~/.claude/skills/message-to-others` shows the link | inline, after the merge |

All inline: the skill is judgment-heavy prose in the user's voice, and briefing it would cost more than
writing it.

## Documentation upkeep

- `backlog.md`: remove the entry; the Next Up table loses its only row and goes, the Windows self-test
  note stays.
- `docs/history/`: archive this plan, append the index line.
- `docs/03-cross-repo-distribution.md` names harness skills generically; no change.

## Verification

- MT1–MT4 trials, each draft shown to the user.
- `git diff --stat` touches only the files above.

## Board fields

- `integration: push` (`agents/.claude/rules/integration.md`)
- mode: interactive; status running
- holds: none; exclusive resources: none; new dependencies: none

## After the merge, by hand on the Windows machine

The junction for the skill: `mklink /J %USERPROFILE%\.claude\skills\message-to-others
%USERPROFILE%\Projects\agents\.claude\skills\message-to-others`.
