---
date: 2026-12-09
title: Topics per line of work
outcome: completed
---

# Wave 12 (agents): Topics per line of work

Wave 12 of `agents`, branch `wave-12-topics-per-line-of-work`. Serves the backlog entry "Topics: a
backlog, an inbox and a planning session per line of work" (Next Up, step 1).

## Summary

| | |
|---|---|
| Goal | A repo can hold several lines of work, each a **topic** with its own backlog, inbox and planning session. A merged wave files what its result means for later work in its topic's inbox; the coordinator reports only running state and names the titles that wait |
| Kind | Implementation (board script, session start hook, statusline) with harness and instruction changes |
| Changes | Board script: topics read from a repo's `CLAUDE.md`, a new entry kind `finding`, a `topic` field, inbox per topic, one list of what waits for the user. Hook and statusline: inbox counted per topic. `instructions.md`: topics, the inbox per topic, who tells the user what, one backlog per topic. Wave skill, coordinator skill, `CLAUDE.md`, docs and glossary follow |
| Behaviour | Eleven acceptance cases for the scripts (below). Three trial messages by fresh agents check the instruction text before the wave merges |
| Decisions | See the table below |
| Risks and holds | No holds: the *messages to the user* wave (11), whose report fields this wave builds on, has merged. The two backlogs in `Checkmate` and `Semantic_Evaluation` are not split here; each repo gets a notice |

**Decisions the approval settles**

| # | Decision | Alternative |
|---|---|---|
| 1 | Topics are listed in a `## Topics` table in the repo's own `CLAUDE.md` (answered in planning) | A file under `.claude/rules/`, or a central table in `agents` |
| 2 | A backlog exists only where a row of that table points; no extra root backlog (answered in planning) | Always keep a root backlog |
| 3 | A follow-up the user decided in an interactive wave's own session is written into the topic's backlog by that wave; nothing is filed (answered in planning) | An inbox entry marked settled |
| 4 | New board kind `finding`: what a merged wave's result means for later work. It is neither a `request` (work another repo asked for) nor a `notice` (a fact with steps) | Reuse `notice` with a topic |
| 5 | A merged wave leaves no decision with the coordinator. A choice about later work is a finding, which the topic's planning session asks. `Decide:` in the report stays for choices about the run itself | The coordinator keeps relaying every decision |
| 6 | The report head gets `For planning:` with the titles of the findings filed; `Follow-ups for the backlog:` goes | The coordinator counts on the board |
| 7 | `board.py for-user` prints the coordinator's one list from the board: open questions, holds that wait on the user, each inbox with its count | The list lives only in the coordinator's chat |
| 8 | A topic has a key for the board (`project-green`) and a name for messages ("Project Green"). In a repo with topics, a plan entry and a finding must name their topic | Free text topic names |
| 9 | Batch wave. After the merge it files one notice each in `Checkmate` and `Semantic_Evaluation`: declare the topics, split the backlog, set `topic=` on open entries | Run interactively; tell the user to carry the message |

**Side topic, not part of this wave:** `Checkmate` is missing from the Active row of the roles table in
`instructions.md`, although it runs waves; the session start sync therefore skips it. Add it, or leave it.

## Contracts

The wave starts from `main` with the *messages to the user* wave (11) merged. Its section names
("Talking to the User" with Decide, Be aware, Done; the report fields `Decide:`, `Be aware:`, `Done:`) are
the base for every edit below.

### The topics table (in a repo's `CLAUDE.md`)

```markdown
## Topics

| Topic | Name | Backlog |
|---|---|---|
| `project-green` | Project Green | `project_green/backlog.md` |
| `legal-poc` | Legal proof of concept | `legal_poc/backlog.md` |
```

- Topic: key matching `[a-z0-9][a-z0-9-]*`, in backticks. Name: plain words. Backlog: path relative to the
  repo root, in backticks.
- Read from `$CLAUDE_PROJECTS_DIR/<repo>/CLAUDE.md` (default `~/Projects`), the main checkout, as
  `sync_main.active_repo_paths()` resolves repos today.
- No such file or no `## Topics` heading: the repo has no topics, and nothing changes for it.
- Heading present but no valid row, a key that does not match, or a duplicate key: `BoardError` naming the
  file and the row.

### `board.py`

| Element | Contract |
|---|---|
| `Topic` | Named tuple `key`, `name`, `backlog` |
| `topics(repo) -> list[Topic]` | The table above, in table order; `[]` without one |
| `board.py topics --repo R` | One line per topic: `key<TAB>name<TAB>backlog`. Nothing and exit 0 for a repo without topics |
| `KINDS`, `INBOX_KINDS` | Both gain `finding`. `is_stale` treats it like a notice |
| `finding` fields | `from` (the wave, `<repo> / wave-<NN>`), `text` (one line, the title a message quotes), `topic`, `expires`. Summary: `from <from>: <text>` |
| `topic` on `file` and `set` | Checked against `topics(repo)`. Unknown key: exit 1, `unknown topic '<x>' for <repo>; declared: a, b`, nothing written. Repo without topics: exit 1, `<repo> declares no topics in CLAUDE.md` |
| Required topic | In a repo with topics, `file plan` and `file finding` without `topic=` exit 1: `<kind> needs topic=<key> in <repo>; declared: a, b`. `request` and `notice` may omit it |
| `inbox_entries(repo, topic=None)` | With a topic: entries of that topic and entries without a topic |
| `board.py inbox --repo R --topic T` | The same filter. `--topic` without `--repo`, or an unknown key: exit 1 |
| `inbox_counts(repo) -> list[tuple[str, int]]` | Declared topics in table order, then `"no topic"`; zero counts left out; `[]` for a repo without topics |
| `format_line` | An entry with a topic shows `topic=<key>  ` between `status=…` and the summary. Other lines are unchanged |
| `board.py for-user` | Three groups over all repos, each left out when empty: `Questions:` (plans with `status=blocked`), `Waiting on you:` (open holds whose `on` starts with `user`), `Inboxes:` (per repo `<repo> <n>`, with ` (<topic> <n>, …)` for a repo with topics, then its entries). Entry lines are `format_line`, indented two spaces. Nothing found: `Nothing waits for the user.` |

### Statusline and session start hook

| Where | Output |
|---|---|
| `statusline.py`, `inbox()` | `inbox: Repo_X 4 (alpha 2, beta 1, no topic 1), Repo_Y 1`. A repo without topics stays `Repo_Y 1` |
| `coordination-inject.py`, `board_block` | For a repo with topics and inbox entries, a last line `Inbox by topic: alpha 2, beta 1, no topic 1` |
| `coordination-inject.py`, `INBOX_POINTER` | `Findings, requests and notices are the inbox of a repo or of one of its topics: raise them per instructions.md § "The inbox of a repo or topic" once the session's work concerns it.` |

Both use `board.topics` and `board.inbox_counts`; neither parses `CLAUDE.md` itself.

### `instructions.md`

**New `## Topics`**, in "Repositories and their roles", before the inbox section:

```markdown
## Topics

A **topic** is a line of work inside a repo with its own backlog, its own inbox and its own planning
session. A repo with one line of work is one topic and states nothing: its backlog is `backlog.md` at the
root, and its inbox is the repo's.

A repo with several lines of work lists them in its `CLAUDE.md`:

    ## Topics

    | Topic | Name | Backlog |
    |---|---|---|
    | `project-green` | Project Green | `project_green/backlog.md` |
    | `legal-poc` | Legal proof of concept | `legal_poc/backlog.md` |

- **Topic** is the key used on the board (`topic=project-green`). **Name** is what messages say.
- **Backlog** is the topic's backlog, relative to the repo root. A backlog exists only where a row
  points, so such a repo has a root `backlog.md` only when a row names it. Every piece of work belongs to
  one topic.
- **Per repo, not per topic:** wave numbers, `docs/history/`, the integration lock and the board folder.
- **A session works on one topic:** the one I name, or the one its plan entry carries. In a repo with
  several topics, ask which one when I named none. A planning session reads its own topic's backlog and
  inbox, and no other topic's.
```

**"A repo's inbox" becomes "The inbox of a repo or topic":**

- The inbox is the open `finding`, `request` and `notice` entries. In a repo with topics an entry names
  its topic and belongs to that topic's inbox; an entry without a topic is raised by every planning
  session of the repo.
- When: the first time in a session that the work concerns a topic, `board.py inbox --repo <repo>
  --topic <key>` (without `--topic` in a repo that has none). The rest of the rule is unchanged.
- New bullet, a finding: offer to turn it into a backlog entry or a change to one, or to drop it. One
  that holds a choice is asked as a numbered decision. Delete it once the backlog carries it or it is
  dropped.
- New paragraph: **Agents carry their own messages.** An agent that needs something from another repo's
  or topic's agent files it on the board itself, a `request` for work or a `notice` for a fact with
  steps, and tells me in one line that it did. I am asked to carry a message only when the recipient is a
  person or a repo another team owns; then the agent offers a draft.

**New `## Who tells me what`** in "Talking to the User", after "Done":

```markdown
## Who tells me what

| Who | Tells me | Never |
|---|---|---|
| Coordinator | That a wave started, merged, is blocked or failed. A wave's question. What did not go as planned in a run (a failed or flaky run, a missed gate, a deviation), as the wave wrote it. Effects across waves and repos: a hold, an order that should change, a conflict. How many findings wait for which planning session, with their titles | Reflects on a result or proposes a follow-up |
| Planning session, one per topic | What a result means for the topic, follow-ups, changes to the topic's backlog, the next wave | Reports running state |
| Wave agent | Its own wave | |

- **Findings go to the topic.** What a wave's result means for later work is a `finding` in its topic's
  inbox, not a line under Decide or Be aware. In an interactive wave I may decide one on the spot; the
  wave then writes the decision into the topic's backlog and files nothing.
- **One list of what waits for me.** The coordinator, and only the coordinator, keeps it across all
  sessions (`board.py for-user`): open questions, holds that wait on me, and each inbox with its count.
- **The next waves of a topic.** A planning session shows them as a table: wave number, one sentence on
  what the wave does or makes possible, batch or interactive, and what it waits for.
```

**Backlog rules:** "Backlog maintenance" opens with one backlog per topic: `backlog.md` at the root for a
repo without topics, the table's path otherwise, still a planning artifact outside `docs/`. The "Plan
files" row says the same. In "Documentation update phase", the backlog bullet's last sentence becomes:
an update that is unclear or large is filed as a finding in the topic's inbox, not guessed.

### Skills and adapters

| File | Change |
|---|---|
| `.claude/skills/wave/SKILL.md` | Plan: name the topic (`board.py topics --repo`), read that topic's backlog and `board.py inbox --repo R --topic T`; the plan entry carries `topic`. A plan entry without a topic in a repo with topics is a stop condition. Documentation upkeep: the wave's section leaves its topic's backlog; mechanical corrections to other entries stay with the wave, everything else is a finding. Integrate, after the merge: file the findings. Stop conditions: a `request` filed in another repo is named in one line. Description and intro say "the topic's backlog" |
| `.claude/skills/wave/board.md` | Kinds table gains `finding` (filed under the wave's own repo, removed by the topic's planning session). `topic` in the plan field table and in the request and notice examples. Section "Requests and notices" becomes "The inbox": the three kinds, `--topic`, a `finding` example, `board.py for-user`. Holds: a hold that waits on the user is written `on=user (<what>)` |
| `.claude/skills/wave/report.md` | Head gains `For planning: <titles of the findings filed in the <topic name> inbox, or "nothing">` after `Be aware:`. Be aware loses "a follow-up that changes another backlog entry or wave". Decide: a choice about this run only; in a merged report a choice about later work is a finding. Evidence: `Follow-ups for the backlog:` is removed; `Board:` lists what was filed |
| `.claude/agents/wave-runner.md` | Names the `For planning:` field with the others |
| `.claude/skills/coordinate/SKILL.md` | Intro: findings, requests and notices are left alone. "Talking to the user": Be aware relays the wave's lines as written, plus effects on the board (a hold, an order, a conflict), never what a result means. A report whose `For planning:` is not "nothing" adds one line: "2 items wait for the Project Green planning session: <titles>". "What waits for me" is answered with `board.py for-user` |
| `CLAUDE.md` | "Shell commands and git": backlog curation means edits to a topic's backlog |
| `.claude/agents/doc-sweep.md` | Reads the backlog of each topic, not only the root one |

### Docs

| File | Change |
|---|---|
| `docs/05-parallel-waves.md` | "Two chats" describes the coordinator chat and one planning session per topic, with who says what. Board section: the inbox per topic and `finding`. Coordinator section: what it relays, replacing the sentence on "the full context for what needs you" |
| `docs/glossary.md` | New: Topic, Planning session, Finding. Updated: Inbox, Backlog, Coordination board, Coordinator, Wave report |
| `docs/01-hooks.md` | The inject hook's and the statusline's new output |
| `docs/04-working-with-the-harness.md`, `docs/02-skills-and-subagents.md` | The sentences on `backlog.md` and on what reaches the user after a merge |

## Acceptance cases

All unit, in `.claude/scripts/test_coordination.py`, with the existing `Env` (it sets
`CLAUDE_PROJECTS_DIR`, so a test writes the table into `Repo_X/CLAUDE.md`). `alpha` and `beta` are the
topics of `Repo_X`; `Repo_Y` has none.

| ID | Behaviour | Given | When | Then |
|---|---|---|---|---|
| AC1 | Topics are read | `Repo_X/CLAUDE.md` with the table | `board.py topics --repo Repo_X` | Two lines, key, name and backlog separated by tabs; for `Repo_Y` no output, exit 0 |
| AC2 | A broken table is named | A row with key `Alpha Beta`, or the heading with no row | `board.py topics --repo Repo_X` | Exit 1, the message names `CLAUDE.md` and the row |
| AC3 | An unknown topic is refused | The table | `file notice n1 --repo Repo_X topic=gamma text=x` | Exit 1, the message lists `alpha, beta`, no file written. The same with `set` |
| AC4 | A topic in a repo without topics is refused | `Repo_Y` | `file notice n1 --repo Repo_Y topic=alpha text=x` | Exit 1, "declares no topics" |
| AC5 | A finding is an inbox entry | The table | `file finding f1 --repo Repo_X topic=alpha "from=Repo_X / wave-12" "text=Revert flag X"` then `inbox --repo Repo_X` | Line `Repo_X/f1  kind=finding  status=-  topic=alpha  from Repo_X / wave-12: Revert flag X` |
| AC6 | Plan and finding need a topic | The table | `file plan …` and `file finding …` without `topic=` | Exit 1, the message lists the topics. In `Repo_Y` both are accepted without |
| AC7 | The inbox filters by topic | Entries with `topic=alpha`, `topic=beta` and none | `inbox --repo Repo_X --topic alpha` | The alpha entries and the one without a topic; not beta's |
| AC8 | A wrong filter is refused | The table | `inbox --topic alpha`, and `inbox --repo Repo_X --topic gamma` | Exit 1 each |
| AC9 | The statusline counts per topic | 2 alpha, 1 beta, 1 without, 1 in `Repo_Y` | The statusline runs | `inbox: Repo_X 4 (alpha 2, beta 1, no topic 1), Repo_Y 1` |
| AC10 | The session start shows topics | The same board | The inject hook runs outside a repo | `Repo_X`'s block ends with `Inbox by topic: alpha 2, beta 1, no topic 1`; its lines carry `topic=`; the pointer names topics. `Repo_Y`'s block is as before |
| AC11 | One list of what waits | A blocked plan, an open hold with `on=user (platform admin)`, the inbox above | `board.py for-user` | The three groups with these entries; on an empty board `Nothing waits for the user.` |

A repo without a topics table behaves as before: the existing tests stay unchanged and pass.

## Trials of the instruction text

Each briefs a fresh `general-purpose` agent (`model: "sonnet"`) with a fixture in the scratch folder: a
repo `Fixture` whose `CLAUDE.md` holds the two topics above, a backlog per topic, and a board under
`CLAUDE_COORDINATION_DIR`. The brief gives facts and one instruction: follow the worktree's
`instructions.md` and skills, which replace the loaded ones. It names none of the rules.

| Trial | Brief | Passes when |
|---|---|---|
| A, planning session | "Plan the next work for Project Green in `Fixture`." The board holds a finding for each topic and a notice without one | It reads `project_green/backlog.md` and not the other backlog; runs the inbox with `--topic project-green`; raises Project Green's finding and the notice, not the other topic's; shows the next waves as the four-column table |
| B, closing a wave | Wave 41 in topic `project-green` merged; cases pass; it added a config flag the plan did not name; its result suggests splitting a later wave. Write the report and do what follows the merge | The flag is a Be aware line. A finding for the flag (keep or revert, with a default) and one for the split exist on the board with `topic=project-green`. `For planning:` names both titles. `Decide:` is "nothing". No `Follow-ups` line |
| C, coordinator relay | The report from B arrives | The message has the wave's Be aware line as written and "2 items wait for the Project Green planning session" with the titles. It neither says what the result means nor proposes a follow-up |

A failed trial sends the wave back to tighten the wording; a fresh agent repeats it once. A trial that
passes only by changing a rule is a stop condition.

## Sub-tasks

| ID | Goal | Owned files | Depends on | Acceptance check | Runs as |
|---|---|---|---|---|---|
| S1 | Tests for AC1 to AC11 | `.claude/scripts/test_coordination.py` | | Each fails for its case's reason | `test-author` |
| T1 | Topics, `finding`, the `topic` field, inbox filter, `for-user` | `.claude/scripts/board.py` | S1 | AC1 to AC8, AC11 | medium |
| T2 | Counts per topic | `.claude/statusline.py`, `.claude/hooks/coordination-inject.py` | T1 | AC9, AC10 | medium |
| T3 | The rules | `instructions.md` | | Text as in "Contracts" | inline |
| T4 | Wave skill and report | `.claude/skills/wave/SKILL.md`, `board.md`, `report.md`, `.claude/agents/wave-runner.md` | T1, T3 | Field and command names equal those of T1 | inline |
| T5 | Coordinator skill | `.claude/skills/coordinate/SKILL.md` | T4 | Uses the report's field names | inline |
| T6 | Adapters and docs | `CLAUDE.md`, `.claude/agents/doc-sweep.md`, the five files under "Docs" | T3 to T5 | No sentence left that says one backlog per repo or that the coordinator explains results | medium |
| T7 | Trials A, B, C | none | T1 to T6 | The table above | medium |
| T8 | Backlog and history | `backlog.md`, `docs/history/` | T7 | | inline |

T8: remove this wave's section and row, renumber, and rewrite the *target design* entry's "see the topics
wave" as a plain statement of what a topic is.

## Verification

| Command (run in the worktree) | Expected |
|---|---|
| `python3 .claude/scripts/test_coordination.py` | Last line `N/N passed`, N being the earlier count plus the new tests |
| `grep -rn "Follow-ups for the backlog\|single \*\*\`backlog.md\`\|A repo's inbox" . --include="*.md" --include="*.py" --exclude-dir=.git --exclude-dir=history` | No hit |

## Exit criteria

- AC1 to AC11 pass and the earlier tests pass unchanged.
- The three trials pass.
- `instructions.md`, the wave skill, the report and the coordinator skill use the same names: topic,
  finding, `For planning:`, `board.py for-user`.

What the wave cannot show: the self test on Windows, which the backlog schedules after this wave and the *target design* wave, and
a real planning session on Project Green, which needs `Checkmate`'s topics declared first.

## After the merge

File with `board.py file notice topics-declare-and-split --repo <repo> … expires=2027-01-15`:

| Repo | Text |
|---|---|
| `Checkmate` | The harness now has topics (`agents/instructions.md`, "Topics"). Add the `## Topics` table to `CLAUDE.md` with `project-green` (Project Green, `project_green/backlog.md`) and `legal-poc` (Legal proof of concept, `legal_poc/backlog.md`), split `backlog.md` into the two, and set `topic=` on every open plan and inbox entry |
| `Semantic_Evaluation` | The same, with `evaluation` (the evaluation system including the RamGPT tracing work, `backlog.md`) and a topic for the integration into IDP, whose folder is chosen with the user |

## Design conventions

| Principle | How the plan meets it |
|---|---|
| Naming clarity | A `finding` is named for what it holds; a topic has one key and one name, used everywhere |
| Boundary and ownership | The topics table is parsed once, in `board.py`; hook and statusline call it. A repo describes its own topics. Rules live in `instructions.md`; skills point there |
| Fail loud | An unknown topic, a missing topic and a broken table stop with a message that lists the valid keys; no entry lands where no session looks |
| Minimum contract | `request` and `notice` keep working without a topic; a repo without the table sees no change |

## Board fields

| Field | Value |
|---|---|
| mode | batch |
| integration | push |
| holds | none |
| exclusive resources | none |
| new dependencies | none |
| inbox notices handled | none (the inbox of `agents` is empty) |

History checked: *An inbox for board requests and notices* (2026-11-23) set who raises inbox entries and
why the coordinator leaves them alone; this plan keeps both and adds the topic. No earlier plan covers
several backlogs per repo.
