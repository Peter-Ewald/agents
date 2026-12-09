# The coordination board

The board holds the rules between waves that must outlast a session: plans, holds, findings, requests,
notices and locks. It lives at `~/.claude/coordination/`, one folder per repo, named after the main checkout's
directory (`board.py repo` prints it), so every worktree of a repo maps to the same folder. Each entry is
one small file with a front matter header, so parallel sessions never edit the same file. Read and write
it only through `board.py`; `board.py list` shows the open entries.

A field value (`board.py file ... key=value`, `board.py set ... key=value`) is one line of text, stored
and read back exactly as written: `#` and brackets have no special meaning. `board.py` refuses a value
with a line break; longer text goes in the body (`--body-file`, `--append-body-file`). An entry file that
cannot be read (no closing `---`, not UTF-8) is skipped and named by every reader: `board.py list` and
`inbox` print `board.py: unreadable <repo>/<name>: <reason>` on stderr and exit 1, and the guard hook
blocks integration in that repo until the file is repaired or removed (`board.py rm <repo>/<name>`).

| Kind | Filed under | Meaning | Removed by |
|---|---|---|---|
| `plan` | The repo the wave runs in | An approved plan: the wave's brief, its status and, while `waiting`, its handover | The wave agent, after the merge |
| `hold` | The waiting repo | The waiting wave may not start, or may not merge, until the condition is true | The waiting wave, once it has used the result |
| `finding` | The wave's own repo, with the wave's `topic` | What a merged wave's result means for later work: a follow-up, a change to a backlog entry, a choice about something the run did | The topic's planning session, once the backlog carries it or it is dropped |
| `request` | The repo asked to build something | One wave asks another repo for a feature | The agent working on that repo, once it is an entry in the topic's backlog and, if needed, a hold |
| `notice` | Each repo it concerns | A fact with the steps it asks of the repo, for example "SDK 0.9.0 released" or a change the next release's `CHANGELOG.md` must cover | The agent working on that repo, once it acted on it or closed it as done or not applicable |
| `lock` (`lock.md`) | The repo being integrated | One wave is integrating; others wait before pushing to `main` or completing a PR | The holding wave, after the merge |
| `lock` (`lock-dataset-<name>.md`) | The repo that owns the dev dataset | One wave is pulling, merging and pushing that dataset | The holding wave, right after its push |

Every entry but a lock has an `expires` date. An expired entry and a lock older than two hours are shown
as `STALE`, never dropped silently.
The board holds only work in flight: history belongs in `docs/history/`, pending work in the topic's
backlog.

In a repo that declares topics (`instructions.md`'s "Topics"; `board.py topics --repo <repo>` lists
them), every `plan` and `finding` carries `topic=<key>`, and `board.py` refuses one without it; a
`request` or `notice` may carry one. A key the repo does not declare is refused too.

## Wave identity

On the board a wave is `<repo> / wave-<NN>`. Its key `wave-<NN>` comes from its branch
`wave-<NN>-<slug>` (`board.py wave` prints it). The `coordination-guard.py` hook identifies a session's
wave the same way. Messages to the user name a wave by its plan's `title` with the number in brackets
instead, per `instructions.md`'s "Talking to the User".

## Filing a plan

On approval, write the session plan to a file and file it:

```sh
board.py file plan wave-12-batch-upload --repo Project-Green-HR-MVP --body-file <plan file> \
  repo=Project-Green-HR-MVP wave=wave-12-batch-upload "title=Batch upload" topic=hr-mvp mode=batch status=ready \
  integration=pr "holds=[w12-needs-sdk-0.9]" "exclusive=[ports 8001 8002]" "new_dependencies=[httpx]" \
  approved=2026-11-16 expires=2026-11-30
```

| Field | Values |
|---|---|
| `title` | What the wave does, in a few words; messages to the user name the wave by it |
| `topic` | The topic the wave serves; required in a repo with topics, absent in one without |
| `mode` | `batch` (the coordinator runs it) or `interactive` (a session the user drives) |
| `status` | `ready`, `running`, `waiting` (parked on a merge hold), `blocked`, `interrupted` |
| `integration` | `pr` or `push` |
| `exclusive` | Resources no other wave may use at the same time, for example service ports |
| `new_dependencies` | Approved with the plan; any other is a stop condition |
| `tests_first` | SHA of the tests-first commit, set in Specify |

The body is the plan as approved: goal, the section "Fit with the target design", acceptance cases,
sub-task table, exit criteria, verification commands. Keep the status current with `board.py set <repo>/<name> status=<status>`.

A wave that stops on a stop condition appends its question, and the coordinator later the user's answer,
so the question survives a lost report or a restart:

```sh
board.py set <repo>/<name> status=blocked --append-body-file <file>   # ## Question, then Options
board.py set <repo>/<name> status=running --append-body-file <file>   # ## Answer
```

`board.py list --kind plan --status blocked` lists the plans waiting for an answer; the statusline of
every session shows them too.

## Holds

A hold is a "not before" rule between two waves, filed under the waiting repo:

```sh
board.py file hold w12-needs-sdk-0.9 --repo Project-Green-HR-MVP \
  "waiting=Project-Green-HR-MVP / wave-12" "on=Semantic_Evaluation / wave-58" \
  "condition=semantic-evaluation 0.9.0 published to Artifactory" \
  blocks=merge status=open expires=2026-11-27
```

| `blocks` | Used when | Effect |
|---|---|---|
| `start` | The waiting wave needs the other wave's code to be built at all | The coordinator does not start it until the hold is satisfied; it then starts from the new `main` |
| `merge` | It can be built on its own but must land after the other | It runs up to the done check and parks |

A hold that waits on the user, not on a wave, is written `on=user (<what>)`, for example
`"on=user (platform admin grants the role)"`; `board.py for-user` lists it.

The wave that meets the condition sets `status=satisfied` (`board.py satisfy <repo>/<name>`) right after
its merge; the waiting wave deletes the hold once it has used the result. Every order you want without a
technical dependency is a hold too. The guard blocks pushing to `main` and completing a PR while an open
`merge` hold names the session's wave.

## Locks

```sh
board.py lock <repo> --wave wave-12                    # integration lock
board.py lock <repo> --wave wave-12 --dataset hr_dev   # dataset lock
board.py unlock <repo> --wave wave-12 [--dataset hr_dev]
```

`lock` exits 1 and names the holder when another wave holds it: wait and retry. Re-locking a lock you hold
succeeds. The integration lock covers rebase, re-verify, push or PR completion and cleanup; the dataset
lock only one pull and push. The guard blocks pushing to `main`, completing a PR and
`eval-dataset push` while another wave holds the matching lock.

## Parking and the handover

A wave whose `merge` hold is still open after the done check parks:

1. Push the branch; for `integration: pr` open the PR as a draft.
2. Append the handover to the plan entry (`board.py set <repo>/<name> status=waiting --append-body-file
   <file>`), so a fresh agent can integrate without the parked one's context:

   ```markdown
   ## Handover
   - Branch: wave-12-batch-upload, worktree <path>
   - PR: <link> (draft)
   - Verified on main at: <sha>
   - Waiting on: w12-needs-sdk-0.9
   - Integration still needs: <for example: bump the semantic-evaluation pin to 0.9.0, rerun the regression>
   - Report so far: <the report's acceptance cases and done check>
   ```
3. Return the report with status `waiting`. The worktree stays.

A parked wave costs nothing and does not count against the coordinator's limit of parallel waves. When the
hold is satisfied, the coordinator starts a fresh `wave-runner` briefed with the plan entry and its
handover, which runs only Integrate.

## The inbox

A repo's open findings, requests and notices are its **inbox**; in a repo with topics, an entry with a
topic belongs to that topic's inbox and one without a topic to every topic's. The coordinator never acts
on them; the agent whose session works on the repo or topic raises them with the user and closes them,
per `instructions.md`'s "The inbox of a repo or topic". The `coordination-inject.py` hook shows each line
with its content (`from <from>: <text>` for a finding, `from <from>: <need>` for a request, the `text` of
a notice) and its `topic=`, and the statusline counts them per repo and topic
(`inbox: Checkmate 3 (project-green 2, no topic 1)`).

File one with its content in the fields the inbox shows; `expires` is the date by which it must have been
acted on, after which it is shown as `STALE`:

```sh
board.py file finding w41-flag-x --repo Checkmate topic=project-green \
  "from=Checkmate / wave-41" "text=Keep or revert the strict-citations flag (default: keep)" expires=2026-12-23
board.py file request from-green-w12-batch-api --repo Semantic_Evaluation \
  "from=Project-Green-HR-MVP / wave-12" "need=a batch upload endpoint" expires=2026-11-30
board.py file notice sdk-0.9.0-released --repo Project-Green-HR-MVP \
  "text=semantic-evaluation 0.9.0 is on Artifactory; raise the pin to >=0.9.0,<1" expires=2026-12-07
```

A wave files its findings after its merge, one per thing its result means for later work, with the text
the planning session will quote, and names their titles in its report's `For planning:` field. A
follow-up the user already decided in an interactive wave's own session goes straight into the topic's
backlog instead, and nothing is filed.

List and close them:

```sh
board.py inbox --repo Checkmate --topic project-green   # one topic and the entries without a topic
board.py inbox --repo Checkmate                         # the whole repo; without --repo, every repo
board.py rm Checkmate/sdk-4.4.1-released
board.py for-user    # what waits for the user: blocked plans, holds on the user, every inbox
```

A handled entry is deleted, not marked done: each repo has its own copy, and the commit that acted on it
is the record. A wave that acts on a notice names it in its plan and deletes it after the merge.
