# Cross-repo distribution

How one copy of a skill, subagent, hook script or the shared conventions reaches every repo without being
copied into any of them, what each repo still sets up for itself, and the gotchas this ran into.

## The mechanism, per kind

| Kind | Distributed via | Why this works |
|---|---|---|
| Subagents | `~/.claude/agents` symlinked once to [`../.claude/agents/`](../.claude/agents/README.md) | Documented, user-level location. It applies to every repo automatically. |
| Skills | Each skill folder symlinked individually into `~/.claude/skills/`, from the repo that owns it; see [Where a skill lives](#where-a-skill-lives) | Documented: a `<skill-name>` entry in the personal skills location may be a symlink to a directory elsewhere. `~/.claude/skills/` itself stays a real directory, see Gotcha 3. |
| Hooks | Registered once in `~/.claude/settings.json` (global) | Global settings already apply everywhere, so there is nothing to symlink. |
| Shared conventions (`CLAUDE.md`, `instructions.md`) | `~/.claude/rules/agents-harness.md`, which holds the single line `@~/Projects/agents/CLAUDE.md` | Claude Code loads every file in `~/.claude/rules/` in every project and resolves its `@`-imports at session start, so each session behaves as if the shared file were pasted in. |

The shared conventions therefore reach every project on this machine, including repos that never asked
for them, and every worktree, whether Claude Code or plain `git worktree add` created it. No repo carries
a file for them.

Claude Code loads a file once even when two places import it: it deduplicates by path. A repo that still
imports `~/Projects/agents/CLAUDE.md` itself, and this repo, whose own `CLAUDE.md` is the import target,
get one copy, not two. Measured input tokens confirm this: the rule adds about 8k tokens to a session, a
second import of the same file adds only its own line.

## Where a skill lives

A skill has one source of truth and reaches a session through one path. Choose the kind first:

| Kind of skill | Used by | Source of truth | Reaches a session through |
|---|---|---|---|
| Harness skill (`wave`, `coordinate`, `sdk-release`) | The agent in any repo on this machine | This repo's [`.claude/skills/`](../.claude/skills/README.md) | Its own link in `~/.claude/skills/` |
| Skill for a consumer project's coding agent (`semeval-*`) | Any project that installs the SDK | `Semantic_Evaluation/agent_skills/`, shipped in the `semantic-evaluation` wheel | In a project: `eval-skills update` writes it to the project's `.claude/skills/`. On this machine: a link to the checkout |
| A repo's admin skill (`onboard-newcomer`) | The admin, from any session | That repo's `.claude/skills/` | A link in `~/.claude/skills/` |
| Personal skill | One person | A real folder in `~/.claude/skills/` | Nothing to set up |

Claude Code offers a repo's own skills only once a session works on files in that repo. A skill the
admin calls from a session opened on `~/Projects` therefore needs the link, although its source stays in
the repo. Inside that repo the skill is then listed twice, plain and prefixed with the repo's name; both
read the same folder. The links on this machine:

| Link in `~/.claude/skills/` | Points at |
|---|---|
| Each harness skill | `~/Projects/agents/.claude/skills/<name>` |
| `semeval-<name>` | `~/Projects/Semantic_Evaluation/agent_skills/semeval-<name>` |
| `onboard-newcomer` | `~/Projects/Semantic_Evaluation/.claude/skills/onboard-newcomer` |

### How each kind stays current

| Kind | Kept current by |
|---|---|
| Harness and admin skills | The link reads the main checkout, so `sync_main.py` is the update. A session reloads a skill when its mechanics matter ([`CLAUDE.md`](../CLAUDE.md), "Skill freshness") |
| `semeval-*` in a consumer project | `eval-skills update` and its `--check`, and the `semeval-upgrade` skill, which a coding agent runs for an SDK release or for a service API version that is being retired. A release reaches the project as a `notice` in its inbox on the coordination board, filed by the [`sdk-release`](../.claude/skills/sdk-release/SKILL.md) skill. The SDK's `docs/10-agent-skills.md` owns the details |
| `semeval-*` on this machine | The links read the `main` checkout, which can be ahead of the newest release. A skill in `~/.claude/skills/` takes precedence over a project's copy of the same name, so a session in a project pinned to an older SDK reads the `main` version, not the project's. The linked folders carry no `RELEASE` stamp, so the skill cannot tell that it is ahead; what guards the session is the skills' own rule that the installed SDK's documentation (`eval-docs`) wins where the two disagree |
| Personal skill | Its owner |

## What each repo still sets up: `.worktreeinclude`

A worktree is a fresh checkout, so gitignored files such as `.env` are missing from it. A
`.worktreeinclude` at the repo root lists, in `.gitignore` syntax, which gitignored files Claude Code
copies from the main checkout into each worktree it creates.

| Property | Behaviour |
|---|---|
| Scope | Per repo, at the repo root. There is no user-level version, so the harness cannot set it once for all repos. |
| Which worktrees | Only the ones Claude Code creates (`--worktree`, `isolation: worktree`, desktop parallel sessions). A plain `git worktree add` copies nothing, so `.env` goes into such a worktree by hand. |
| Committed or not | Either works: an untracked `.worktreeinclude` is read from the main checkout's disk. Listing it in `.git/info/exclude` keeps it out of `git status` without touching a shared `.gitignore`. |
| Disabled by | A `WorktreeCreate` hook, which replaces worktree creation entirely. |

`Semantic_Evaluation` and `Checkmate` carry an untracked `.worktreeinclude` with `**/.env`, excluded per
clone in `.git/info/exclude`. It is for files such as `.env`; untracked `.claude/rules/*.md` files need no
entry, because `new-wave-worktree.sh` copies them itself (see below).

## What `new-wave-worktree.sh` adds per clone

Every wave runs in a worktree that [`../.claude/scripts/new-wave-worktree.sh`](../.claude/scripts/new-wave-worktree.sh)
creates. It copies the main checkout's untracked `.claude/rules/*.md` files (for example a personal
`integration.md`) into the worktree, whether or not `.worktreeinclude` lists them. It also writes two lines
into the clone's git-internal files, which are never committed and so touch no shared file:

| File | Line | Why |
|---|---|---|
| `.git/info/attributes` | `docs/history/index.md merge=union` | Parallel waves each append a line to the plan history index; a union merge keeps both instead of conflicting. |
| `.git/info/exclude` | `.claude/worktrees/` | Keeps the worktrees out of `git status` in the main checkout. |

## How a repo chooses its integration

A wave lands by a pull request unless the repo's instructions carry the line `Integration: push`, which
makes it rebase on `main` and push `main` directly. This repo carries it in
[`../.claude/rules/integration.md`](../.claude/rules/integration.md). A team repo keeps its own
`.claude/rules/integration.md` untracked and lists it in `.git/info/exclude`. `new-wave-worktree.sh` copies
it into every worktree, and nothing is committed.

## On Windows

The same mechanism runs on a Windows machine whose agent shell is Git Bash. Five things differ in the
setup, none of them in this repo's files:

| What | On Windows |
|---|---|
| Skill links | Directory junctions (`mklink /J`), not `ln -s`, see Gotcha 3 |
| Hook registration | Each hook in `~/.claude/settings.json` runs as `python C:/Users/<user>/Projects/agents/.claude/hooks/<hook>.py`: Windows cannot start a file by its shebang |
| `python3` | A two-line shim in `~/bin/python3` (first on Git Bash's `PATH`) that `exec`s the real Python. The scripts a wave runs as they are (`board.py`, `sync_main.py`) start through `#!/usr/bin/env python3`, which finds it |
| Text encoding | `"PYTHONUTF8": "1"` in the `env` block of `~/.claude/settings.json`, for the other Python tools agents run: without it Windows Python reads and writes text as cp1252. This repo's hooks and scripts do not rely on it; they name UTF-8 for every file and set their own input and output to UTF-8 |
| Allow rules for the scripts | Each script in three spellings: `~/Projects/...`, `/c/Users/<user>/Projects/...` and `C:/Users/<user>/Projects/...`, since a rule matches the command's text (see [`05-parallel-waves.md`](05-parallel-waves.md), "The global settings waves need") |

The hooks read the Git Bash spelling of a path: `shell_command.to_native_path` turns `/c/x` into `C:/x`
before a `cd` or `git -C` target is resolved, and `shell_command.shell_tmp_dir` names the folder Git Bash
calls `/tmp` (`%TEMP%`), where the wave skill writes the phase file. `render_deck.py`, which the
`deck-visual-check` agent runs, exports through PowerPoint with AppleScript and works on macOS only.

The self tests (`test_coordination.py`, sdk-release's `test_relock_editable.py`) run from any shell, Git
Bash, PowerShell or Windows Terminal: they start a shell script through `shell_command.git_bash`, which
takes `CLAUDE_CODE_GIT_BASH_PATH` when set and otherwise the `bin\bash.exe` of the Git install that `git`
comes from. A plain `bash` lookup is never used, because outside Git Bash it finds the WSL launcher in
`WindowsApps`, which cannot read Windows paths.

## Gotcha 1: a monorepo subdirectory is not a separate repo

`LLM Evaluation Architecture` and `Litellm-Model integration layer` look like separate project folders,
but they are subdirectories of one shared git repository, `Chapter_Repos`. Running
`git rev-parse --show-toplevel` from either returns `Chapter_Repos`, not the subdirectory itself.

This matters because a `.gitignore` pattern with a slash in it (like `.claude/*`) is anchored to the
directory of the `.gitignore` file that contains it. It does not cascade into subdirectories. A
"Personal Claude Code state" block in `Chapter_Repos/.gitignore` without a `**/` prefix protects only a
`.claude/` folder placed directly at the `Chapter_Repos` root, which does not exist. A `**/`-prefixed
pattern once at the shared root (`**/.claude/*`) reaches every subdirectory, present and future, instead of
a duplicated, drift-prone copy of the same block in each one. A commit touching gitignore rules for both
subdirectories is one commit in `Chapter_Repos`, not two.

## Gotcha 2: a repo shared with colleagues gets nothing committed

Repos other than this one are not all personal. `Project Green`, `Semantic Evaluation` and `Checkmate`
have colleagues with their own working style and their own `CLAUDE.md`. The user rule keeps the shared
conventions out of those repos entirely, so the committed `CLAUDE.md` stays the team's. Anything personal
that does live in such a repo, like `.worktreeinclude`, is excluded per clone in `.git/info/exclude`
rather than in the team's `.gitignore`.

A repo whose committed `.claude/settings.json` enables a plugin this harness replaces also needs that
plugin set to `false` in its `.claude/settings.local.json`. A project setting outranks the user one, so
disabling it in `~/.claude/settings.json` alone leaves it loaded.

## Gotcha 3: `~/.claude/skills/` is not this repo's to own

Claude Code writes into `~/.claude/skills/` itself: skills synced from claude.ai land in its `synced/`
folder, and third-party installers (e.g. Graphify's `graphify install`) write to
`~/.claude/skills/<name>/`. With the whole folder symlinked to this repo, all of that would land in this
repo's tracked `.claude/skills/` and show up in `git status` here. Symlinking each skill individually keeps
`~/.claude/skills/` a real directory that other writers can use, and keeps this repo holding only its own
skills. Each linked skill, of any of the three linked kinds in [Where a skill lives](#where-a-skill-lives),
needs its own link from its source folder:

```sh
ln -s <source folder> ~/.claude/skills/<name>
```

On Windows `ln -s` needs an elevated shell, and without one Git Bash silently copies the folder, which then
drifts from the repo. Without elevation use a directory junction instead, which Claude Code follows the same:

```bat
mklink /J %USERPROFILE%\.claude\skills\<name> <source folder>
```

## Gotcha 4: a context repo can bring its own harness

Every chat starts in `~/Projects`, opened in VS Code as one window over all repos (a workspace file with
the single folder `~/Projects`). That folder is not a git repo. A context repo's `CLAUDE.md` loads when the
agent reads a file in it.

Every context repo is also listed in `permissions.additionalDirectories` in the global
`~/.claude/settings.json`. A session that starts elsewhere, in a wave worktree or in one repo's folder, can
then still read it. A context repo added to the role table in `instructions.md` gets its entry there too.

A context repo may carry a team harness of its own. `Project-Green-HR-MVP` has a `.claude/` with agents and
skills, and a `CLAUDE.md` that tells an agent to use them. The role rule in `instructions.md` ("Repositories
and their roles") governs it: that workflow applies only to a contribution agreed with the team.

If such a repo's `.claude/` agents or skills ever show up in a session started in `~/Projects`, hide them in
that clone:

```sh
git sparse-checkout set --no-cone '/*' '!/.claude/'
```

Git then treats `.claude` as not checked out rather than deleted, so nothing reaches a commit.
