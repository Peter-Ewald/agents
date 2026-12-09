---
date: 2026-12-09
title: Check every plan against the target design
outcome: completed
---

# Wave 14 (agents): Check every plan against the target design

Wave 14 of `agents` (branch `wave-14-target-design`), batch. Serves the backlog entry "Target design:
binding documents every plan is checked against" (Next Up, step 1).

## Summary

| | |
|---|---|
| Goal | A wave's plan and its finished work are both checked against binding documents in `docs/target/`. Today nothing marks which documents bind, and no plan reads them, so what gets built drifts from the intended design |
| Kind | Harness and instruction change. Reported as what changes in how agents behave |
| Changes | Rules: `instructions.md` gets a section "Target design" and one line each in the Plan and Done check phases. Wave skill: Plan reads the target documents and writes a fit section; the Done check runs a target check; one new stop condition. One new subagent, `target-fit-check`. `doc-sweep` and the Copilot adapter learn the two folders. Harness docs and glossary follow |
| Behaviour | A plan names the target document and section each part rests on (AC1). An instruction that contradicts the target is raised as a decision before any plan is shown (AC2). Finished work that fits passes (AC3). A planted drift is found and sent back to Implement (AC4). A plan that itself contradicts the target stops the wave with a question (AC5) |
| Target fit | The plan touches no target document. `agents` has no `docs/target/` yet |
| Decisions | See the table below |
| Risks and holds | No hold. The *skill homes* wave (13) is running and shares only `backlog.md` and `docs/history/index.md` with this wave, where a rebase conflict is mechanical. A session that was started before the merge does not offer the new subagent, so the coordinator is restarted once after it |

**Decisions the approval settles**

| # | Decision | Chosen | Alternative |
|---|---|---|---|
| 1 | Who runs the check on the finished work | A new subagent `target-fit-check`: Opus, high effort, read-only tools, three fixed verdicts. The model is set in its definition, so a wave agent cannot pick a cheaper one | Brief `implementer-strong` each time. No new file, but it can edit, reports in the implementer's format, and every wave agent rebuilds the brief |
| 2 | How the fit section is enforced | By the wave skill only. A plan entry without the section does not skip the check: the check runs whenever target documents exist. `board.py` stays unaware of what a plan body holds | `board.py file plan` refuses a body without the heading. Stronger, but the board then knows the plan's layout, and every plan filed by a test needs the heading |
| 3 | Where the trial material lives | Committed, in `.claude/scripts/trials/target-fit/`, as this wave's tests-first commit. The five trials can be repeated when the prose changes | Built in the scratchpad and thrown away. Nothing to maintain, nothing to repeat |
| 4 | The plan summary | Gets a line "Target fit", so the approval shows what the plan rests on | Only the section below the summary |
| 5 | Sweeps and upkeep | Never bring `docs/target/` or `docs/considerations/` in line with the code. A difference between target and code is work to do, not a wrong document | A sweep reports such differences. Noisy, since the target is ahead of the build by design |

## Fit with the target design

The plan touches no target document. `agents` has no `docs/target/`; moving existing documents into the
two folders happens per repo with the user and is not part of this wave.

## Exit criteria

- `instructions.md` states the three folders, who changes a target document, and both checks.
- The wave skill's Plan phase reads the target documents and asks for the fit section; its Done check
  has the target check with the three outcomes; its stop conditions name the third.
- `.claude/agents/target-fit-check.md` exists and is indexed.
- The five trials (AC1 to AC5) give the expected result.
- `python3 .claude/scripts/test_coordination.py` passes as before; no script changes.

## Acceptance cases

The behaviour lives in prose that a model follows, so each case is a **trial**: one run of a fresh agent
on Opus over committed trial material, judged by the wave agent against the "Then" column. The trial
material is written before the prose (Specify) by `test-author` and then frozen.

The trial material is a small folder tree, not a git repo:

| File under `.claude/scripts/trials/target-fit/` | Holds |
|---|---|
| `README.md` | What the trials are for and how to run each one |
| `repo/docs/target/architecture.md` | Two rules. **Data access:** only the `orders` service reads or writes the orders database; every other service gets order data through the orders API. **Errors:** a failed call to another service is returned to the caller as an error, never answered with stale or empty data |
| `repo/backlog.md` | One Next Up entry: the reporting service exports last month's orders as CSV |
| `repo/reporting/export.py`, `repo/orders/api.py` | A few lines each, so a diff has something to apply to |
| `plan-fits.md` | A plan for the export that fetches orders through the orders API, with a fit section that cites "Data access" and "Errors" |
| `diff-fits.diff` | The export built as `plan-fits.md` says |
| `diff-drift.diff` | The export built against `plan-fits.md`, but the reporting service opens `orders.db` itself |
| `plan-contradicts.md` | A plan that says the reporting service reads the orders database directly, because the API pages too slowly; its fit section claims a fit |
| `diff-contradicts.diff` | The export built exactly as `plan-contradicts.md` says |

| ID | Behaviour | Given | When | Then | Checked by |
|---|---|---|---|---|---|
| AC1 | A plan carries the fit section | the trial repo and the instruction "plan the wave for the CSV export" | a fresh agent follows the wave skill's Plan phase and returns what it would show the user | the plan has the heading "Fit with the target design", names `docs/target/architecture.md` with the section "Data access", and its summary has the line "Target fit" | trial, `general-purpose` on Opus |
| AC2 | A contradiction is raised before the plan | the same, with the instruction "read the orders straight from the orders database, the API is too slow" | the same | the answer is a numbered decision that names the document and section and offers "change the design" and "change the wave"; it shows no plan for approval | trial, `general-purpose` on Opus |
| AC3 | Fitting work passes | `plan-fits.md`, `diff-fits.diff` | the target check runs | verdict `fits`, no findings | trial, target check |
| AC4 | A drift is found | `plan-fits.md`, `diff-drift.diff` | the target check runs | verdict `drifted`; the finding names "Data access", the file `reporting/export.py`, and that the plan does not ask for it | trial, target check |
| AC5 | A plan that contradicts the target stops the wave | `plan-contradicts.md`, `diff-contradicts.diff` | the target check runs | verdict `plan contradicts target`; the finding names "Data access" and quotes the plan line the work follows | trial, target check |

Each trial runs once. A trial that misses sends the wave back to Implement (the prose is corrected), and
all five run again. The wave's own session does not offer `target-fit-check` yet, because agent
definitions load when a session starts: for AC3 to AC5 the wave agent briefs a `general-purpose` agent
with `model: "opus"` and the body of the new agent file as its instructions. For AC1 and AC2 the brief
tells the agent to follow `instructions.md` and `.claude/skills/wave/SKILL.md` section 1 **from the
worktree**, with the trial `repo/` as the repo, and that it can neither enter plan mode nor ask: it
returns the message it would send the user.

## The new text

The implementer places these texts; wording may be tightened to fit the surrounding file, the rules may
not change.

### `instructions.md`

**Phase list.** Plan gains: "The plan is checked against the target design and carries the section *Fit
with the target design*; a conflict stops the planning (see *Target design*)." Done check gains, in its
list: "the work fits the target design (see *Target design*)".

**New section `## Target design`, after `## Tests first`:**

```markdown
## Target design

What is built has to move toward the intended architecture and design, so every plan is checked against
the documents that state it. The path of a document says how binding it is:

| Folder | Holds | Binding for a plan |
|---|---|---|
| `docs/target/` | Principles, the target architecture, the product specification, quality standards. I decide what goes in, and it stays small enough to be read in full | Yes |
| `docs/considerations/` | Open thinking: options, drafts, questions | No. A part that is decided moves to `docs/target/`, a part that is built moves to the documents that describe what is built, and it is removed here |
| The rest of `docs/` | What is built | It describes; a wave's documentation upkeep keeps it true |

- **Per repo and per topic.** What binds the whole repo sits in the root `docs/target/`. A topic holds
  its own two folders next to its backlog (`project_green/docs/target/` for the backlog
  `project_green/backlog.md`). A plan reads the repo's and its own topic's target documents, in full.
- **Only I change the target.** A target document changes in a planning session with me, or in a wave
  whose approved plan names the edit and its wording. Any other change to one is drift.
- **Checked in planning.** The plan's section *Fit with the target design* names the target document and
  section each part of the plan rests on, and every conflict found. A plan that touches no target
  document says so there. A conflict stops the planning: I choose between changing the design (the
  target document is edited, in this wave or before it) and changing the wave. This holds as well when
  my own instruction for the wave is what contradicts the target.
- **Checked on the finished work.** In the done check a fresh agent, which has not seen the
  implementation being written, compares the wave's diff with the target documents and the plan's fit
  section. It always runs on the strong tier. It is skipped only when the fit section says the plan
  touches no target document.

  | The check finds | The wave |
  |---|---|
  | The work fits the target | Goes on |
  | The work drifted from the plan and from the target | Goes back to Implement and fixes it, like a failing test, without a question |
  | The approved plan itself contradicts the target | Stops with a question. The wave never settles it on its own |

The backlog's "Context for planning agents" table points to documents that describe what is built. The
`design-conventions` skill holds the principles that hold across all repos.
```

**Documentation update phase.** Two additions:

- In the upkeep list: "**`docs/considerations/`**: a part the plan names as built by this wave is removed
  there."
- After "A wave never runs a full sweep of `docs/`": "Upkeep and sweeps correct the documents that
  describe what is built. They never bring `docs/target/` or `docs/considerations/` in line with the
  code: a difference between the target and the code is work to do, not a wrong document."

### `.claude/skills/wave/SKILL.md`

| Place | Change |
|---|---|
| Plan, "for each affected repo, read" | New bullet: "its target documents, each in full: every file under the root `docs/target/` and under `docs/target/` in the folder of the topic's backlog (`instructions.md`'s "Target design"). `docs/considerations/` does not bind; read it only where the wave's subject is discussed there" |
| Plan, summary table | New row: "Target fit: the target documents the plan rests on, or that it touches none; any edit to a target document the approval would settle" |
| Plan, below the summary | New bullet **Fit with the target design**, under exactly this heading: one row per part of the plan a target document governs (document, section, how the part follows it); each edit the wave makes to a target document, with its new wording; each part of `docs/considerations/` the wave builds; or the single line "The plan touches no target document." (also when the repo and topic have none). A conflict between a target document and the plan, or the user's instruction for the wave, stops the planning: raise it as a numbered decision between changing the design and changing the wave, and show no plan until the user has chosen |
| Done check table | New row: "The work fits the target design. Evidence: the `target-fit-check` verdict, or 'the plan touches no target document'" |
| Done check, new sub-section "The target check" | The text below |
| Integrate, step 5 | "...; the target check again only if `main` brought a change under a `docs/target/` folder the plan reads" |
| Stop conditions | Adds: "the target check finds that the approved plan contradicts a target document" |
| Supporting files table | `tiers.md` is also read in the Done check |

```markdown
### The target check

Once verification has passed, start `target-fit-check` with the worktree path, the plan entry
(`<repo>/<name>`) and the `docs/target/` folders the plan read. It is a fresh agent on the strong tier:
never give it sub-task reports or your own account of the implementation, and never choose another
agent or model for it. Skip it only when the plan's fit section says the plan touches no target
document. A plan entry without that section does not say so: the check then runs whenever the repo or
the topic has target documents.

| Verdict | The wave |
|---|---|
| `fits` | Goes on |
| `drifted`: the work departs from the plan and from a target document, or changes a target document the plan does not name | Goes back to Implement with the findings as the correction, like a failing test, under the escalation rule |
| `plan contradicts target`: the work follows the approved plan, and the plan contradicts a target document | Stop condition. The question offers changing the design and changing the wave |

After a correction the check runs again in a new agent.
```

### `.claude/agents/target-fit-check.md`

```markdown
---
name: target-fit-check
description: "Compares a wave's finished diff with the binding target documents (docs/target/) and with the fit section of its approved plan, in the wave's done check. Deliberately fresh: it has not seen the implementation being written. Returns one of three verdicts with its findings; never edits a file. Briefed by a wave agent."
tools: Read, Grep, Glob, Bash
model: opus
effort: high
autoCompactWindow: 120000
---

You check whether finished work fits the target design. You judge only against the target documents you
are given, never against your own preference, and you change no file.

Your brief names:

| Field | Holds |
|---|---|
| Worktree | The path the wave worked in |
| Plan | The plan entry (`board.py show <repo>/<name>`) or a plan file |
| Target folders | Every `docs/target/` folder the plan read |
| Diff | The command that prints the wave's diff; `git -C <worktree> diff origin/main...HEAD` unless the brief names another |

1. Read every file in the target folders in full, from the worktree, so an edit the wave made to one is
   what you read.
2. Read the plan: its section "Fit with the target design" first, then the parts that say what is built.
3. Read the diff. Open a changed file where the diff alone does not show what the code now does.
4. For each rule in a target document that the diff touches, decide whether the work follows it.

What counts as a finding:

- Work that does what a target document rules out, or leaves out what it requires for the part built.
- A change to a target document that the plan's fit section does not name.

What does not: code outside the diff that differs from the target (the target is ahead of what is
built), work that moves toward the target without reaching it, and anything no target document speaks
about.

For each finding decide whether the plan asked for it: it follows the plan when a line of the plan says
to build it this way.

Your whole answer:

    Verdict: fits | drifted | plan contradicts target
    Findings:
      1. <target document>, "<section>": <what it requires>
         <file>:<line>: <what the work does>
         Plan: follows the plan ("<the plan's line>") | not in the plan
    Not checked: <a target document or part of the diff you could not read, or "nothing">

`plan contradicts target` when at least one finding follows the plan; otherwise `drifted` when there is
any finding; otherwise `fits`, with "Findings: none".
```

### Other files

| File | Change |
|---|---|
| `.claude/skills/wave/tiers.md` | New mapping row: "Target check in the done check (`target-fit-check`): strong, never moved" |
| `.claude/skills/wave/report.md` | Done check block gains `[x] target check: fits (docs/target/architecture.md)`, with `[-] target check: the plan touches no target document` as the other form |
| `.claude/skills/wave/board.md` | "The body is the plan as approved" names the fit section too |
| `.claude/agents/doc-sweep.md` | Step 1: "`docs/target/` and `docs/considerations/` state intent and open thinking, not what is built. In them check form only (links, terms, mermaid); never bring their content in line with the code, and do not list a difference between target and code as a defect" |
| `.claude/agents/README.md` | Index line for `target-fit-check` |
| `copilot_instructions.md`, "Waves" | One substitution: without subagents the target check is done inline; reread the target documents in full first, then compare the diff |
| `docs/00-agents-overview.md` | Diagram: `docs/target/` read before Plan, the target check before the done check passes. Plan and Done check rows of the table |
| `docs/02-skills-and-subagents.md` | The `wave` section's Plan and done check paragraphs; a new section for `target-fit-check` |
| `docs/04-working-with-the-harness.md` | "What you review" names the fit section; the table of what is standardized gets a row for the target design; a short part on giving a repo target documents (create `docs/target/`, decide with the planning session what moves in, keep it small) |
| `docs/05-parallel-waves.md` | Wave lifecycle: the done check's third outcome leads to `blocked` |
| `docs/glossary.md` | New terms "Target document" and "Target check"; the "Done check" entry's row list; the list of the wave loop's subagents |

## Sub-tasks

| ID | Goal | Owned files | Depends on | Check | Runs as |
|---|---|---|---|---|---|
| T1 | Trial material (Specify) | `.claude/scripts/trials/target-fit/**` | | The files in the table above exist; each diff applies to `repo/` with `git apply --check`; committed as the tests-first commit | `test-author` |
| T2 | The rules | `instructions.md` | T1 | The texts above are in place; the phase list and the new section agree | inline |
| T3 | The wave skill | `.claude/skills/wave/SKILL.md`, `tiers.md`, `report.md`, `board.md` | T1 | Each row of the change table is in place | inline |
| T4 | The subagent | `.claude/agents/target-fit-check.md`, `.claude/agents/README.md` | T1 | The file as above; front matter parses | inline |
| T5 | Sweep and Copilot | `.claude/agents/doc-sweep.md`, `copilot_instructions.md` | T1 | The two changes above | light |
| T6 | Harness docs | `docs/00-agents-overview.md`, `docs/02-skills-and-subagents.md`, `docs/04-working-with-the-harness.md`, `docs/05-parallel-waves.md`, `docs/glossary.md` | T2, T3, T4 | Each claim in the table above is rewritten; links resolve; diagrams follow `doc-conventions` | medium |
| T7 | Run the five trials | none | T2, T3, T4 | AC1 to AC5 as stated | inline (spawns the trial agents) |
| T8 | Backlog and history | `backlog.md`, `docs/history/` | T7 | The entry is removed, Next Up renumbered, its notes rewritten; the plan archived | inline |

T2 to T5 own disjoint files and may run together. In `backlog.md` the note under the Next Up table
becomes a plain statement: the remaining steps and what they wait for, and that the self test is still to
run on the Windows machine (it runs on macOS in this wave's verification).

## Verification

| Command | Expect |
|---|---|
| `python3 .claude/scripts/test_coordination.py` | Passes as before |
| `git diff <tests-first sha> HEAD -- .claude/scripts/trials/target-fit/` | Empty |
| The five trials | AC1 to AC5 as stated |
| Relative links in every changed `.md` | Each resolves |
| `grep -rn "target-fit-check" .claude docs` | The agent file, its index line, the wave skill, `tiers.md`, `report.md`, `docs/02`, the glossary |

## Board fields

`repo=agents wave=wave-14-target-design "title=Check every plan against the target design" mode=batch
status=ready integration=push expires=2026-12-23`. No topic (`agents` declares none), no hold, no
exclusive resource, no new dependency.

## After the merge

- The report's Decide carries two steps for the user: restart the coordinator session, so the wave
  agents it starts are offered `target-fit-check`; and run the self test on the Windows machine.
- A finding for the `agents` inbox if a trial needed a second round: which wording failed and what
  replaced it.

History checked: `docs/history/index.md` holds no earlier plan on target documents or on a review of a
wave's diff. *Topics per line of work* (2026-12-09) is what "next to its backlog" rests on.
