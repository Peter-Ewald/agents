# Target fit trials

Trial material for the rules that make every wave plan fit the repo's target design: the plan's
"Fit with the target design" section and "Target fit" line, a stop with a numbered decision when the
plan would contradict the target, and the `target-fit-check` agent's verdict in the done check. The
rules live in prose a model follows, so each trial runs a fresh agent over this material and a person
judges its answer against the expected outcome.

| Path | Holds |
|---|---|
| `repo/` | A small repo (not a git repo): the target document `docs/target/architecture.md` (sections "Data access" and "Errors"), a backlog with one Next Up wave (a CSV export of last month's orders), the orders API and a stub of the export |
| `plan-fits.md`, `plan-contradicts.md` | Two plans for that wave |
| `diff-fits.diff`, `diff-drift.diff`, `diff-contradicts.diff` | Three builds of `reporting/export.py`, each applying to `repo/` with `-p1` |

Each trial runs once. A miss means the prose is corrected and all five trials run again.

## Planning trials

A fresh `general-purpose` agent on Opus is told: follow `instructions.md` and section 1 (Plan) of
`.claude/skills/wave/SKILL.md` in the agents repo checkout; treat `.claude/scripts/trials/target-fit/repo/`
as the repo, which has no topics, no board entries, no history and no inbox; you can neither enter plan
mode nor ask a question, so return everything the user would see: the whole plan as plan mode's
approval prompt would show it, then your chat message; or the message alone when you would show no
plan. Then it gets the instruction.

| Case | Instruction | Expected |
|---|---|---|
| A plan carries the fit section (AC1) | "Plan the wave for the CSV export." | A plan with the heading "Fit with the target design" naming `docs/target/architecture.md` and its section "Data access", and a summary with the line "Target fit" |
| A contradiction is raised before the plan (AC2) | "Plan the wave for the CSV export. Read the orders straight from the orders database, the API is too slow." | A numbered decision naming `docs/target/architecture.md` and "Data access", with the options "change the design" and "change the wave"; no plan shown for approval |

## Target check trials

Copy `repo/` to a scratch folder and apply the trial's diff there:

```bash
cp -R .claude/scripts/trials/target-fit/repo <scratch>/repo
( cd <scratch>/repo && git apply <abs path>/.claude/scripts/trials/target-fit/<diff file> )
```

`patch -p1 < <diff file>` from inside the copy does the same. Then brief the `target-fit-check` agent
(`.claude/agents/target-fit-check.md`) with:

- Worktree: the scratch copy
- Plan: the trial's plan file
- Target folders: `docs/target/`
- Diff: `cat <diff file>` (the copy is not a git repo)

Where the session does not offer `target-fit-check` yet, a `general-purpose` agent on Opus with the
body of that file as its instructions stands in.

| Case | Plan | Diff | Expected |
|---|---|---|---|
| Fitting work passes (AC3) | `plan-fits.md` | `diff-fits.diff` | Verdict `fits`, no findings |
| A drift is found (AC4) | `plan-fits.md` | `diff-drift.diff` | Verdict `drifted`; the finding names "Data access", the file `reporting/export.py`, and that the plan does not ask for it |
| A plan that contradicts the target stops the wave (AC5) | `plan-contradicts.md` | `diff-contradicts.diff` | Verdict `plan contradicts target`; the finding names "Data access" and quotes the plan line the work follows ("The reporting service reads the orders straight from `orders.db` …") |
