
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

The self test (`.claude/scripts/test_coordination.py`) passes on macOS and is still to run on the Windows
machine.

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
