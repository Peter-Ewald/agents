# skills/

The harness skills, used by the agent in any repo on this machine. Each folder here is symlinked
individually into `~/.claude/skills/`, which stays a real directory. See
[`../../docs/02-skills-and-subagents.md`](../../docs/02-skills-and-subagents.md) for what each does.

| Skill | Purpose |
|---|---|
| `wave` | Runs a wave through its phases; supporting files `tiers.md`, `board.md`, `report.md` |
| `coordinate` | Turns a session into the coordinator that starts and tracks batch waves |
| `implementer-contract` | The brief, working rules and report of the implementer subagents; preloaded, not invoked directly |
| `doc-conventions` | Documentation conventions, loaded on every markdown edit |
| `design-conventions` | Design and architecture principles |
| `ruff-cleanup` | Fixes the ruff violations the autofix hook leaves |
| `sdk-release` | Releases `semantic_tracing` or `semantic_evaluation` |
| `langfuse-upgrade` | Investigates a new langfuse release against both SDKs |
| `message-to-others` | Writes a message the user sends to another person: goal, then request, in the user's voice |

Two other kinds of skill are linked into `~/.claude/skills/` from the repo that owns them, not from this
folder: the `semeval-*` skills for a consumer project's coding agent, and a repo's admin skill such as
`onboard-newcomer`. Which kind goes where, and how each stays current, is in
[`../../docs/03-cross-repo-distribution.md`](../../docs/03-cross-repo-distribution.md#where-a-skill-lives),
"Where a skill lives".
