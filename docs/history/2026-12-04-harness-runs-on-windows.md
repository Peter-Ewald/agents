---
date: 2026-12-04
title: The harness runs on Windows
outcome: completed
---

# Wave 10 (agents): The harness runs on Windows

## Summary

| | |
|---|---|
| **Goal** | On the Windows machine (Git Bash, Windows Python), the board, sync and worktree scripts run as-is, the hooks judge `/c/...` paths correctly, the statusline shows the wave phase, and `test_coordination.py` passes. The role table names the three repos this machine works on. Not in `backlog.md`: setup work the user asked for directly |
| **Kind** | Implementation (harness); reported by file and rule |
| **Changes** | **Hook helpers:** the shell-command parser turns Git Bash paths (`/c/Users/...`) into Windows paths and names the folder the shell calls `/tmp`. **Hooks:** keep-working-directory, coordination-guard and coordination-watch use them. **Scripts:** sync_main (runs as-is, cuts off a hanging fetch on Windows), statusline (reads the phase file), release.sh (portable `sed`). **Skills:** coordinate's setup check without `jq`. **Docs and instructions:** role table, a Windows section, the semeval skill count |
| **Behaviour** | A `cd` back to the start folder written `/c/...` passes, and a `cd` into a repo is still blocked. A push to `main` under a merge hold is blocked when the repo is written `/c/...`. `sync_main.py` and `board.py` run as-is from Git Bash. The statusline shows the phase that the wave skill wrote from Git Bash. A hanging fetch is cut off on Windows as on macOS |
| **Decisions** | **D1** Role table: Active = `Semantic_Evaluation`, `agents`, `Drainage-2.0`. Every other repo leaves the table, and each of the other three roles keeps its row with "none" (instead of keeping the Context and Ignored repos for the Mac). **D2** `render_deck.py` stays macOS-only, documented as such: PowerPoint isn't installed here, so a Windows export can't be built or checked. **D3** The hooks keep `#!/usr/bin/python3`: here settings run them as `python <path>`, and on the Mac switching to `env python3` could pick up a different Python. Only `sync_main.py` changes, to `#!/usr/bin/env python3`, matching `board.py`. **D4** Drainage-2.0 waves land on `Peter` (the board's cx1 plan already does this by hand), but the scripts assume `main`. That becomes a Planned backlog entry, not part of this wave |
| **Risks and holds** | The macOS side can't be run here. Every change takes a separate branch on Windows, so on the Mac the suite should still run unchanged; it needs one run on the Mac after the merge. No holds. Drainage-2.0's cx1 wave touches no file in `agents` |

## Context

The harness was built and tested on macOS. On this Windows machine, the baseline `python test_coordination.py` passes 21 of 67 tests:

- **WinError 193 (most failures).** The tests start hooks and scripts by file path, which Windows can't do.
- **Phase file.** `/tmp/...` opened from Python means `C:\tmp`, while Git Bash's `/tmp` is `%TEMP%`.
- **sync_main.** It calls `os.killpg`, which Windows doesn't have.

Running `sync_main.py` as-is from Git Bash fails with "cannot execute: required file not found" (shebang `#!/usr/bin/python3`). `keep-working-directory` and `coordination-guard` join `/c/...` paths onto `C:\...` (giving `C:/c/Users/...`). As a result, keep-working-directory blocks correct `cd`s, and the guard can miss the repo it should check.

The settings were merged on 2026-12-04. `keep-working-directory.py` is not registered yet, and is registered after this wave merges.

## Contracts (fixed here, so no sub-task decides them)

In `.claude/scripts/shell_command.py`, whose docstring widens to "the agent's Bash shell as Python sees it":

- `to_native_path(path: str) -> str`
  - On Windows (`os.name == "nt"`):
    - `/<letter>` or `/<letter>/rest` becomes `<LETTER>:/rest` (`/c` gives `C:/`, `/d/x` gives `D:/x`).
    - Any other path is returned unchanged (`C:\x`, `C:/x`, `relative`, `/tmp/x`, `/usr/bin`).
  - Elsewhere: returned unchanged.
- `shell_tmp_dir() -> str`
  - Returns the folder the agent's shell calls `/tmp`: `tempfile.gettempdir()` on Windows (Git Bash maps `/tmp` to `%TEMP%`), the literal `/tmp` elsewhere (macOS `gettempdir()` is `$TMPDIR`, not `/tmp`).
- **Where `to_native_path` is applied.**
  - Applied to every `cd`, `-C` and `pushd` target before `os.path.join`: in `segments_with_directory`, `git_target` and `persistent_directory`.
  - Applied to the guard's `az rest --body @file` path.
- **`keep-working-directory._same(a, b)`.** Compares `os.path.normcase(os.path.realpath(to_native_path(x)))`. The event's `cwd` and `CLAUDE_PROJECT_DIR` can arrive as `c:\...` while the command says `/c/...`.
- **Temp-file paths.**
  - `coordination-watch.py` puts its state file at `os.path.join(shell_tmp_dir(), f"claude-coordination-watch-{session}.json")`.
  - `statusline.py` reads `os.path.join(shell_tmp_dir(), f"claude-wave-phase-{session_id}")`.
  - Both already put `.claude/scripts` on `sys.path` (statusline) or can do it the same way.
- **`sync_main._git` on Windows.**
  - Starts git with `creationflags=subprocess.CREATE_NEW_PROCESS_GROUP` instead of `start_new_session=True`.
  - On timeout: `taskkill /T /F /PID <pid>`, then `proc.kill()` if that fails. The result is still `timed_out=True`.
  - macOS: unchanged (`killpg`).
- **Test launcher.** `test_coordination.py` gets one helper, `_script_argv(path)`, which every test that starts a hook or script uses:
  - On Windows: `[sys.executable, path]` for `.py`; `[shutil.which("bash"), path]` for `.sh` (never a bare `bash`: CreateProcess would find WSL's `System32\bash.exe` first).
  - Elsewhere: `[path]`, so macOS keeps testing the shebang and executable bit.

## Acceptance cases

The first three cases are Windows-only, and the test returns early elsewhere, with a printed skip. The `/c/` form below means the MSYS spelling of a real temp folder.

| ID | Behaviour | Given | When | Then | Checked by |
|---|---|---|---|---|---|
| AC1 | `cd` back to the start folder in Git Bash spelling passes | event `cwd` and `CLAUDE_PROJECT_DIR` = temp folder P as `C:\...` (lower-case drive letter in `cwd`) | `cd /c/.../P && ls` | allowed (exit 0) | unit (Windows) |
| AC2 | Git Bash `cd` into a repo is still blocked, and into a worktree root allowed | the same P, with `P/Repo/.claude/worktrees/wave-1-x` | `cd /c/.../P/Repo` and `cd /c/.../P/Repo/.claude/worktrees/wave-1-x` | the first is blocked (exit 2), and its message names the target as `C:` path; the second is allowed | unit (Windows) |
| AC3 | The merge-hold guard sees a repo written in Git Bash spelling | a merge hold on the test repo's wave; the command runs from the temp root | `git -C /c/.../Repo_X push origin HEAD:main` | blocked, as with the native path | integration (Windows) |
| AC4 | Path conversion | — | `to_native_path` on `/c/Users/x`, `/D/data`, `/c`, `/tmp/x`, `/usr/bin`, `C:\x`, `rel/x` | Windows: `C:/Users/x`, `D:/data`, `C:/`, the other four unchanged; elsewhere all unchanged | unit (both) |
| AC5 | The wave's scripts run as-is from bash | — | `bash -c '"$0" --help' <script>` for `sync_main.py` and `board.py` | exit 0 and usage text | integration (both) |
| AC6 | The statusline shows a phase written by bash | session S | `bash -c 'echo "wave-10-x — Implement" > /tmp/claude-wave-phase-S'`, then the statusline | the line contains `wave-10-x — Implement` | integration (both) |
| AC7 | A hanging fetch is cut off on Windows | — | the existing `test_sync_cuts_off_hanging_remote` | it passes | existing unit |
| AC8 | The rest of the suite holds on Windows | — | `python test_coordination.py` | every test passes | suite |

## Sub-tasks

| ID | Goal | Owns | Depends on | Check | Runs as |
|---|---|---|---|---|---|
| T1 | Tests first: AC1–AC6, `_script_argv` for every launch, temp-path uses in the tests through `shell_tmp_dir` (imported from `shell_command`; a test of AC4/AC6 fails until it exists) | `.claude/scripts/test_coordination.py` | — | AC1–AC6 fail for the stated reason; the launch fix alone turns the WinError 193 tests to their real result | test-author |
| T2 | Path helpers and their use in the hooks | `.claude/scripts/shell_command.py`, `.claude/hooks/keep-working-directory.py`, `.claude/hooks/coordination-guard.py` | T1 | AC1–AC4 pass, and no keep-dir or guard test regresses | implementer-medium |
| T3 | sync_main on Windows, temp paths | `.claude/scripts/sync_main.py`, `.claude/hooks/coordination-watch.py`, `.claude/statusline.py` | T2 (`shell_tmp_dir`) | AC5–AC8 pass | implementer-medium |
| T4 | Small portability fixes | `.claude/skills/sdk-release/scripts/release.sh` (`sed -i.bak … && rm -f ….bak`), `.claude/skills/coordinate/SKILL.md` step 2 (read `~/.claude/settings.json` with Read, and accept "every absolute spelling" of the script rules), `.gitignore` (`__pycache__/`) | — | `bash -n release.sh`; the `sed` line run on a temp copy of a `pyproject.toml` in Git Bash | inline |
| T5 | Docs and instructions (upkeep) | `instructions.md` (role table per D1); `CLAUDE.md`, `README.md`, `.claude/skills/README.md`, `docs/02` (the semeval list gains `semeval-upgrade`, no count in any heading or sentence), `docs/03` (new section "On Windows": `python3` shim on PATH, hooks registered as `python C:/…/<hook>.py`, junctions, three spellings of each allow rule, `render_deck.py` macOS-only), `docs/05` settings table (rules in every absolute spelling the shell uses), `docs/01` and `docs/02` phase/watch file mentions (`/tmp` as the shell sees it, `%TEMP%` on Windows), `.claude/hooks/README.md` if it states the same, `backlog.md` | T2, T3 | doc-conventions applied; `grep -rn "nine .semeval" .` empty outside `docs/history` | inline |

**Backlog (in T5).** In the existing skill-home entry, "the nine `semeval-*` skills" becomes "the `semeval-*` skills". A new Planned entry, "Waves in a repo whose work lands on a branch other than `main`", covers the following:

- **Drainage-2.0's workflow.** Work happens on `Peter` and reaches `main` through a PR the user approves, and a merge to `main` deploys to Azure.
- **What the scripts assume today.** They assume `main`:
  - `new-wave-worktree.sh` branches from `origin/main`.
  - `sync_main.py` and the session-start hook report "on Peter, not synced" in every session.
  - The guard watches pushes to `main`.
- **What already happens by hand.** The cx1 wave already files `integration: pr` and merges into `Peter` manually.
- **The likely shape of a fix.** A per-clone `Integration branch: Peter` line in an untracked `.claude/rules/integration.md`, read by all three scripts.

## Verification

Run in the worktree, with the Windows paths:

- `python .claude/scripts/test_coordination.py`: all pass (AC1–AC8).
- `python .claude/scripts/test_render_deck.py`: same result as before the wave (it doesn't need PowerPoint, by its design; any failure is named as pre-existing).
- `ruff check` and `ruff format --check` on the touched Python files, if `ruff` is on PATH.
- **As-is smoke from Git Bash:**
  - `~/Projects/agents/.claude/scripts/sync_main.py ~/Projects/agents` prints `agents: up to date`.
  - `board.py list` runs.
  - Two hooks fed a sample event: `keep-working-directory.py` with `cd /c/Users/PTEW/Projects`, which is allowed, and `cd /c/Users/PTEW/Projects/agents`, which is blocked.
  - The statusline runs with a phase file written by bash.

## Board and integration

- **Repo:** `agents`, wave key `10`, branch `wave-10-windows-harness`.
- **Mode:** `mode: interactive` (this session runs it), `integration: push` (the agents clone's `.claude/rules/integration.md`).
- **Board fields:** holds none; exclusive none; new dependencies none.
- **After the merge, outside the repo (named here so it isn't a surprise):**
  - Register `python C:/Users/PTEW/Projects/agents/.claude/hooks/keep-working-directory.py` in the PreToolUse Bash entry of `~/.claude/settings.json`.
  - Run `sync_main.py ~/Projects/agents` as-is.
  - Ask the user to run the suite once on the Mac.

## Added during the wave, with the user's approval

The tests showed a fourth Windows defect: Python reads and writes text as cp1252 unless told otherwise,
so `reinject-instructions.py` returned the instructions garbled and the statusline failed on a `⚠`. The
fix is `"PYTHONUTF8": "1"` in the `env` block of `~/.claude/settings.json`, documented in
`docs/03-cross-repo-distribution.md` ("On Windows"); the suite starts its scripts with the same setting
and reads their output as UTF-8. Seven existing tests wrote native Windows paths with backslashes into a
Bash command, or compared a POSIX-only path; they now spell paths with forward slashes.
