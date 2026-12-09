
# Backlog

Forward-looking backlog for turning `instructions.md` / `CLAUDE.md` from shared prose into a real Claude
Code harness — native plan mode, skills, subagents, and hooks doing the enforcement that prose currently
only asks for.

## Context for planning agents

| Look here for | Doc |
|---|---|
| How the pieces fit together | [`docs/00-agents-overview.md`](docs/00-agents-overview.md) |
| What each hook does | [`docs/01-hooks.md`](docs/01-hooks.md) |
| What each skill/subagent does | [`docs/02-skills-and-subagents.md`](docs/02-skills-and-subagents.md) |
| How cross-repo distribution works, and its gotchas | [`docs/03-cross-repo-distribution.md`](docs/03-cross-repo-distribution.md) |
| How parallel waves, the board and the coordinator fit together | [`docs/05-parallel-waves.md`](docs/05-parallel-waves.md) |

## Next Up

| Step | Wave |
|---|---|
| 1 | Messages to the user: fixed sections, steps in order, coined names spelled out |
| 2 | Topics: a backlog, an inbox and a planning session per line of work |
| 3 | Target design: binding documents every plan is checked against |
| 4 | A skill for messages the user sends to other people |
| 5 | Pilot: parallel waves on a real release |
| 6 | Every skill has a stated home and reaches the sessions that need it |

Step 3 builds on step 2, because target documents live per topic. Steps 4 and 6 depend on nothing and may
land at any time. Once steps 1 to 3 have landed, the self test (`.claude/scripts/test_coordination.py`)
runs on both machines, macOS and Windows.

### Messages to the user: fixed sections, steps in order, coined names spelled out

The user follows several sessions at once (the coordinator, one planning session per line of work,
interactive waves), reads a message once from top to bottom without going back, keeps little of an earlier
message in mind, and loses focus in long text. `instructions.md`'s "Talking to the User" already puts
attention items first, but under one heading that mixes what needs an action with what is only
information. Other habits the user depends on are written nowhere in the harness: the rule that steps come
in the order they are done exists only as a note in one machine's agent memory, so it does not hold on the
other machine or in a subagent.

The wave rewrites "Talking to the User" around these rules. They apply to every chat message, the wave
report's head and everything the coordinator relays:

| Rule | What it says |
|---|---|
| Three fixed sections | A message that closes a piece of work has up to three sections, in this order and under these headings: **Decide** (what needs the user's decision or action, each with its context, options and a recommendation), **Be aware** (what changes the user's picture and needs no action, one line each), **Done** (what was produced, at most three lines, one level above today's reporting level). An empty section is left out. These replace the single "Needs your attention" heading |
| Where we are | The first line of every message names the topic and what is open |
| Numbered decisions | Each decision has a number and a default, so "ok" or "2b" is a complete answer. At most three per message; further ones wait for the next message |
| Steps in the order they are done | Manual steps are numbered in the order the user carries them out. What to prepare, note or watch stands before the step it belongs to, never after the list |
| A message is complete on its own | A message with manual steps carries everything they need: paths, commands and prompts inline. When steps change, the whole remaining list is repeated from the current step. No reference to an earlier message, and none to a file the user would have to open only to read the steps |
| Coined names are spelled out | A name that a project, the harness or housekeeping coined (a wave, an experiment, an architecture decision, an acceptance case, a lettered group of waves) is written as a short description with its identifier in brackets, in every message and not only at first use. This widens "Naming waves" to every such name. Abbreviations of the field (A2A, MCP, SDK) stay as they are |
| Side topics are parked | A side topic that comes up is named in one line and not followed. It becomes a backlog entry only when the user agreed in the chat or the conversation had already settled it; otherwise the line is one of the numbered decisions |
| The next step closes the message | The last line names the single next step and whose it is |
| Shape | Tables and bullet lists before paragraphs, in chat as well; simple words; each item carries enough context to be understood without another message |

Files this touches: `instructions.md` ("Talking to the User", including the reporting-level table, whose
examples become the Done section); the wave skill's `report.md`, where the head's `For the user:` field
becomes a `Decide:` and a `Be aware:` field and `Outcome:` is capped at three lines; the `coordinate`
skill's "Talking to the user"; `CLAUDE.md`'s "Chat answer style"; and `copilot_instructions.md` where it
restates any of these.

Done when the four files agree, and the next real wave's closing message and the coordinator's relay of it
use the three sections without being told.

### Topics: a backlog, an inbox and a planning session per line of work

Two repos carry more than one line of work in one backlog. `Checkmate/backlog.md` (about 2,600 lines)
mixes Project Green with the legal proof of concept, kept apart by letters in front of the wave names.
`Semantic_Evaluation/backlog.md` (about 2,700 lines) mixes the evaluation system with its integration into
IDP, kept apart by sections inside Next Up. The user runs one planning session per line of work. A session
that reads the whole backlog picks up waves of the other line, and the user keeps inventing groupings
inside one file to prevent that.

The same lines of work have no owner after a merge. The wave agent, the coordinator and the planning
session each reflect on a merged wave's result, so the user is drawn into the same conversation two or
three times, and a suggested follow-up does not say whether something failed or whether an agent is only
thinking ahead. The `coordinate` skill asks for this today: on a report with attention items the
coordinator adds "what they mean for other waves", and the wave report puts a content follow-up into the
same field as a failed run. Who sends a message to another repo's agent is not settled either: sometimes
the coordinator asks the user to carry it, sometimes it files it itself.

The wave introduces the **topic**: a line of work inside a repo with its own backlog, its own inbox and
its own planning session. A repo with one line of work is one topic, and nothing changes for it.

| Repo | Topic | Backlog |
|---|---|---|
| `Checkmate` | Project Green | `project_green/backlog.md` |
| `Checkmate` | Legal proof of concept | `legal_poc/backlog.md` |
| `Semantic_Evaluation` | The evaluation system, including the RamGPT tracing work | `backlog.md` at the repo root |
| `Semantic_Evaluation` | Integration into IDP | A folder to choose when planning; none exists yet |

Unchanged: wave numbers stay unique per repo, and `docs/history/`, the integration lock and the board
folder stay one per repo.

Who tells the user what:

| Who | Tells the user | Never |
|---|---|---|
| Coordinator | That a wave started, merged, is blocked or failed. A wave's question. What did not go as planned in a run (a failed or flaky run, a missed gate, a deviation), as the wave wrote it. Effects across waves and repos: a hold, an order that should change, a conflict | Reflects on a result or proposes a follow-up |
| Planning session, one per topic | What a result means for the topic, follow-ups, changes to the topic's backlog, the next wave | Reports running state |
| Wave agent | Its own wave | |

What the wave delivers:

- **A repo states its topics** in a place the wave skill, `board.py` and the hooks can read. Decide the
  place when planning (the repo's `CLAUDE.md`, or a file under `.claude/rules/`), and whether a repo with
  topics keeps a root backlog for work that belongs to none of them.
- **Planning reads one topic.** The wave skill's Plan phase reads the backlog of the topic the wave
  belongs to, and `instructions.md`'s "single `backlog.md` at the repository root" becomes "one per
  topic".
- **An inbox per topic.** A `request` or `notice` names its topic, and `board.py inbox` filters by it. An
  entry without a topic is raised by every planning session of the repo. The session start hook and the
  statusline count per topic.
- **Content findings go to the topic, not to the coordinator.** A merged wave files what its result means
  for later work (today's "Follow-ups for the backlog" and the content part of `For the user:`) in its
  topic's inbox. The coordinator's message names only how many wait and their titles: "merged; 2 items
  wait for the Project Green planning session: …". The planning session raises them when the user next
  opens it. Decide when planning how a finding the user already answered in an interactive wave's own
  session reaches the planning session as settled, so that it is not asked a second time.
- **Agents carry their own messages.** An agent that needs something from another repo's or topic's agent
  files it on the board itself and tells the user in one line that it did. The user is asked to carry a
  message only when the recipient is a person or a repo that another team owns.
- **Two overviews.** The coordinator, and only the coordinator, keeps one list of everything that waits
  for the user across all sessions. A planning session shows the next waves of its own topic as a short
  table: wave number, one sentence on what the wave does or makes possible, batch or interactive, and what
  it waits for.

Splitting the two existing backlogs is backlog curation in `Checkmate` and `Semantic_Evaluation`, done by
a session in each repo right after this wave lands; this wave delivers the harness side.

Files this touches: `instructions.md` ("Backlog maintenance", "A repo's inbox", "Talking to the User"),
the wave skill (`SKILL.md`, `board.md`, `report.md`), the `coordinate` skill, `board.py` with
`test_coordination.py`, the hooks and the statusline that print the inbox, `docs/05-parallel-waves.md` and
`docs/glossary.md`.

Done when a planning session opened for Project Green reads only that topic's backlog and inbox; a merged
batch wave's content findings sit in its topic's inbox while the coordinator's message names only their
titles; and the self test passes on macOS and Windows.

### Target design: binding documents every plan is checked against

Waves are planned without reading the documents that describe the intended architecture and design, so
what gets built drifts away from the target state. Reading every file under `docs/` before each plan costs
too much, and nothing marks which documents are binding. Open thinking adds to the confusion: files such
as `architecture_considerations.md` hold options still under discussion next to parts that are already
decided, and a planning agent cannot tell the two apart.

The path of a document says how binding it is:

| Folder | Holds | Binding for a plan |
|---|---|---|
| `docs/target/` | Principles, the target architecture, the product specification, quality standards. The user decides what goes in, and it stays small enough to be read in full | Yes |
| `docs/considerations/` | Open thinking: options, drafts, questions | No. A part that is decided moves to `docs/target/`, a part that is built moves to the documents that describe what is built, and it is removed here |
| The rest of `docs/` | What is built | It describes; a wave's documentation upkeep keeps it true |

A topic (see the topics wave) holds its own two folders next to its backlog, for example
`project_green/docs/target/`. What binds the whole repo sits in the root `docs/target/`. A plan reads the
repo's and its topic's.

The work is checked against the target twice. The check in planning is the main one, because there the
user is present and can decide. The check on the finished work catches what drifted while building.

**In the wave skill's Plan phase:**

- The planning agent reads every target document of the repo and the topic in full.
- The plan carries a section "Fit with the target design": the target document and section each part of
  the plan rests on, and every conflict found. A plan that touches no target document says so there.
- A conflict stops the planning. The user chooses between changing the design (the target document is
  edited, in this wave or before it) and changing the wave. This holds as well when the user's own
  instruction for the wave is what contradicts the target.

**In the wave skill's Done check:**

A fresh subagent, which has not seen the implementation being written, compares the wave's diff with the
target documents and with the plan's fit section. It always runs on the strong tier (see the wave skill's
`tiers.md`); the wave agent does not pick a cheaper one, because the check is a judgment on design and a
missed conflict costs more than the run. It is skipped only when the fit section says the plan touches no
target document.

| The subagent finds | The wave does |
|---|---|
| The work fits the target | Goes on |
| The work drifted from the plan and from the target | Goes back to Implement and fixes it, like a failing test, without a question |
| The approved plan itself contradicts the target, which the planning check missed | Stops with a blocked question. The wave never settles it on its own |

A batch wave, which cannot ask the user, therefore stops only in the third case, and its question reaches
the user the way every blocked question does.

The backlog's optional "Context for planning agents" table stays what it is, a list of pointers to
documents that describe what is built. The `design-conventions` skill stays the place for principles that
hold across all repos.

Moving existing documents into the two folders happens per repo with the user, who decides what is
binding; this wave delivers the rules, the plan section and the check.

Done when a plan for a wave in a topic that has target documents carries the fit section, a
contradiction planted in a trial plan is raised with the user before the plan is approved, and a drift
planted in a trial diff is found by the subagent in the done check.

### A skill for messages the user sends to other people

When the user asks for a message or an email to a colleague, the draft reads like a report from inside the
work: what was done, which files exist, what comes next, then the goal and at last the request. In one
such message "this is the goal, this is what I need from you" would have been all the recipient needed.
The recipient was in none of the conversations and knows none of the files.

The rules the skill carries:

- Written from the user's own view: "i", never "we".
- Simple and high level, with just enough context for a reader outside the work.
- Friendly, and at the subject within a sentence or two.
- Only what the recipient needs: the goal, then the request. Nothing about files, waves or the history of
  the work.
- No capitals: a line starts in lower case, and abbreviations usually written in capitals are lower case
  too ("mcp").

Needed from the user before planning: two or three messages the user wrote and liked, which go into the
skill as examples, and whether lower case holds for email as well as for chat messages.

A skill fits better than a rule in `instructions.md`: it loads only when a message is being written, and
it can carry the examples. Its source is this repo's `.claude/skills/`, linked into `~/.claude/skills/`,
so it reaches both machines (see the skill homes wave for the kinds of home).

Done when a fresh session, asked to write a message to a colleague with a request, produces a draft that
follows the rules without being told them.

### Pilot: parallel waves on a real release

The harness can run waves in parallel ([`docs/05-parallel-waves.md`](docs/05-parallel-waves.md)), but no
batch wave has yet run across two repos with a hold between them. The pilot runs a real pair as batch
waves and adjusts the harness to what it shows: an SDK release in `Semantic_Evaluation` and the pin bump
in a pod repo that waits on it with a `merge` hold.

What to watch, and fix in the harness where it fails:

- Whether a background `wave-runner` gets every permission it needs in auto mode with the global settings
  in [`docs/05-parallel-waves.md`](docs/05-parallel-waves.md) ("The global settings waves need"), or
  stops on a denied call.
- Whether the guard catches every way the agent lands on `main` (`az repos pr` variants, `gh pr merge`).
- Whether the parked wave's handover is enough for a fresh `wave-runner` to integrate without asking.
- Token use of the coordinator, a `wave-runner` and each tier against the `autoCompactWindow` values set
  in the agent files.
- Whether four parallel waves is the right limit in the `coordinate` skill: usage limits, and how often a
  later wave has to rebase over the files every wave touches (`CHANGELOG.md`, `backlog.md`, the package
  version).

The wave skill's eval runs already use `eval-run` item selection, so the pod wave's Implement and
Verification runs follow the SDK's current defaults.

Done when both waves have merged as batch waves without manual help, or each place that needed help is a
harness fix or a backlog entry.

### Every skill has a stated home and reaches the sessions that need it

A skill that the admin of a repo uses is offered only inside that repo. `onboard-newcomer` lives in
`Semantic_Evaluation/.claude/skills/`, and Claude Code offers a repo's own skills only once a session
works on files in that repo. On the newcomer walk of `Semantic_Evaluation` (2026-11), a fresh session
opened on `~/Projects` was told "onboard testuser for the workshop" and answered without the skill. It
rebuilt the procedure from the script and the workshop pages and left out what only the runbook says:
organisation role None, the invitation from the project's own settings, the output path in a OneDrive
folder, and the message to send. The location is the probable cause; confirm it first, in a fresh session
on `~/Projects` and in one opened inside another repo.

Nothing in this repo says where a new skill belongs. [`docs/03-cross-repo-distribution.md`](docs/03-cross-repo-distribution.md)
describes how the harness's own skills and the `semeval-*` skills reach a session, but not how to
choose between the homes, and not how each kind stays current.

What the wave delivers:

- **The admin's skills reach every session.** `~/.claude/skills/onboard-newcomer` links to the skill's
  folder in `Semantic_Evaluation/.claude/skills/`, which stays the source, as for the `semeval-*` links.
  Check when planning how Claude Code treats a skill that is then offered twice inside
  `Semantic_Evaluation` (personal and project location under one name). Checked by a fresh session on
  `~/Projects`, told "onboard <name>", that invokes the skill.
- **One table of homes**, in `docs/03-cross-repo-distribution.md`, that a person adding a skill chooses
  from:

  | Kind of skill | Used by | Source of truth | Reaches a session through |
  |---|---|---|---|
  | Harness skill (`wave`, `coordinate`, `sdk-release`) | The agent in any repo on this machine | This repo's `.claude/skills/` | Its own link in `~/.claude/skills/` |
  | Skill for a consumer project's coding agent (`semeval-*`) | Any project that installs the SDK | `Semantic_Evaluation/agent_skills/`, shipped in the `semantic-evaluation` wheel | In a project: `eval-skills update` writes it to `.claude/skills/`. On this machine: a link to the checkout |
  | A repo's admin skill (`onboard-newcomer`) | The admin, from any session | That repo's `.claude/skills/` | A link in `~/.claude/skills/` |
  | Personal skill | One person | A real folder in `~/.claude/skills/` | Nothing to set up |

- **How each kind stays current**, as a section next to that table. It states the mechanism and links to
  the document that owns it, without repeating it:

  | Kind | Kept current by |
  |---|---|
  | Harness and admin skills | The link reads the checkout, so `sync_main.py` is the update; a session reloads a skill when its mechanics matter (`CLAUDE.md`, "Skill freshness") |
  | `semeval-*` in a consumer project | `eval-skills update` and its `--check`, and the `semeval-upgrade` skill, which a coding agent runs for an SDK release or for a service API version that is being retired; a release reaches the project as a `notice` on the board. Owned by the SDK's `docs/10-agent-skills.md` |
  | `semeval-*` on this machine | The links read the `main` checkout, which can be ahead of the newest release; say what that means for a session that works in a project pinned to an older SDK |

- **A check of the chain for a version bump**, from both ends: an SDK release and a retired service API
  version each lead a consumer project's coding agent to the upgrade without a person relaying the steps
  (changelog `To upgrade`, the `Deprecation` and `Sunset` headers, the board notice, `semeval-upgrade`).
  A link in the chain that the SDK or its documentation does not state becomes a `request` to
  `Semantic_Evaluation`, not a fix in this repo.

Wanted before the next onboarding from a fresh session, at the latest the closing walk of
`Semantic_Evaluation`'s workshop rebuild, which onboards the test user again.

Done when a fresh session on `~/Projects` invokes `onboard-newcomer` on "onboard <name>", and
`docs/03-cross-repo-distribution.md` answers "where does this skill go" and "how does it stay current" for
each kind.

## Planned

### Waves in a repo whose work lands on a branch other than `main`

`Drainage-2.0` is an active repo whose work does not land on `main`. Work happens on the branch `Peter`
and reaches `main` only through a pull request that the user approves, because a merge to `main`
deploys the agent service and Layer 1 to Azure; `main` refuses direct pushes (TF402455), and a colleague
shares it. Its waves already use the coordination board, but they land on `Peter` by hand: the plan entry
says `integration: pr`, and a later wave's hold reads "merged into `Peter`".

Everything in the harness assumes `main` is where a wave lands:

- `new-wave-worktree.sh` starts a new wave branch from `origin/main`.
- `sync_main.py` fast-forwards `main` only, so the session start hook and the statusline report the
  `Drainage-2.0` checkout as "not synced, checkout is on Peter" in every session.
- `coordination-guard.py` takes the integration lock and merge holds into account only for a push to
  `main` or `master` and for completing a pull request, not for a push to `Peter`.
- The `wave` skill's Integrate phase rebases on `origin/main` and completes the pull request itself.

The likely shape: a per-clone line such as `Integration branch: Peter` in the repo's untracked
`.claude/rules/integration.md`, next to the existing `Integration: push` line, read by the three scripts
and the wave skill. The pull request from `Peter` to `main` stays the user's, outside every wave. Decide
when planning whether the main checkout follows `origin/Peter` the way it follows `origin/main` today.

Done when a `Drainage-2.0` wave starts from `origin/Peter`, lands on `Peter` under the lock and the holds,
and the session start reports the checkout as synced.
