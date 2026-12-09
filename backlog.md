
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
| 1 | A skill for messages the user sends to other people |
| 2 | Pilot: parallel waves on a real release |

Both steps depend on nothing and may land in either order. The self test
(`.claude/scripts/test_coordination.py`) passes on macOS and is still to run on the Windows machine.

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
