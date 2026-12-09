---
date: 2026-12-09
title: The self test runs from any Windows shell
outcome: completed
---

# Wave 16 (agents): The self test runs from any Windows shell

Wave 16 of `agents` (branch `wave-15-self-test-any-windows-shell`, named before another wave took number 15), interactive. Asked for directly by the user after a PowerShell run of the self test failed 7 of 85; no backlog entry.

## Summary

| | |
|---|---|
| **Goal** | `test_coordination.py` and sdk-release's `test_relock_editable.py` pass from bare PowerShell (or Windows Terminal), not only from Git Bash, and the harness's Python scripts and hooks no longer depend on `PYTHONUTF8` for correct text. Not a `backlog.md` entry: the user asked for it directly after a PowerShell run failed 7 of 85; it replaces the backlog note "passes on macOS and is still to run on the Windows machine" |
| **Kind** | Implementation (harness) |
| **Changes** | **Shell helper:** `shell_command` names Git's own bash. **Tests:** both self tests start bash through it; the coordination suite writes its files as UTF-8 and runs scripts without `PYTHONUTF8`. **Scripts and hooks:** every text file read or write names UTF-8, and every entry point sets its stdin/stdout to UTF-8. **Docs:** `docs/03` "On Windows", `docs/01` self-test line, `backlog.md` note |
| **Behaviour** | On Windows the helper returns `CLAUDE_CODE_GIT_BASH_PATH` when set, otherwise Git's `bin/bash.exe` found through `git --exec-path`, never the WSL stub; a configured path that does not exist fails loudly. Statusline, `board.py` and the reinject hook print `⚠`/`—` correctly when started without `PYTHONUTF8`. The whole suite passes with PowerShell's PATH and no `PYTHONUTF8` |
| **Target fit** | agents has no `docs/target/`; the plan touches no target document |
| **Decisions** | **D1** (user chose 2a) the scripts fix their own encoding instead of the test setting `PYTHONUTF8`. **D2** bash is `<Git>/bin/bash.exe` (the launcher that puts Git's `usr/bin` on PATH, so `sed`/`grep` work from PowerShell), not `usr/bin/bash.exe`. **D3** the helper lives in `shell_command.py` (already "the agent's Bash shell as Python sees it"); `test_relock_editable.py` imports it from `.claude/scripts`. **D4** `PYTHONUTF8` stays in `~/.claude/settings.json` as a safeguard for other Python tools agents run; docs say the harness no longer needs it |
| **Risks and holds** | The *point to an edited instructions file instead of pasting it* wave (11) is running and also edits `test_coordination.py`: whichever lands second rebases; conflicts are expected to be mechanical. macOS side can't be run here (the changes are no-ops there: UTF-8 is already the default, the helper returns `bash` from PATH); one run on the Mac after the merge. No holds |

## Context

Diagnosis, reproduced here with PowerShell's PATH (Git's `usr/bin` removed, `PYTHONUTF8` unset): the
same 7 failures as the user's run.

- **Wrong bash (5 tests).** `_script_argv` and two tests use `shutil.which("bash")`. Without Git's
  `usr/bin` on PATH that finds `%LOCALAPPDATA%\Microsoft\WindowsApps\bash.exe`, the WSL launcher,
  which cannot use Windows paths and has its own `/tmp`. `test_relock_editable.py` passes a bare
  `"bash"` to CreateProcess, same outcome.
- **Encoding (2 tests).** The suite sets `os.environ["PYTHONUTF8"] = "1"` at import, which only affects
  child processes, not the suite itself. So `open(phase_file, "w")` writes `—` as cp1252 (0x97) and
  the statusline's `read_text(encoding="utf-8")` crashes. From Git Bash this is hidden because the
  parent Python already started with `PYTHONUTF8=1` from settings.
- Same weakness in the harness itself: ~20 text `open()`/`read_text()` calls without an encoding in
  hooks, `board.py`, `sync_main.py`; and stdout/stdin follow the console code page when piped.

## Fit with the target design

The plan touches no target document.

## Contracts

- `shell_command.git_bash() -> str` (new, in `.claude/scripts/shell_command.py`):
  - not Windows: `shutil.which("bash") or "bash"`.
  - Windows: if `CLAUDE_CODE_GIT_BASH_PATH` is set: return it if the file exists, else raise
    `RuntimeError` naming the variable and the path. Otherwise run `git --exec-path`
    (`<Git>/mingw64/libexec/git-core` or `<Git>/libexec/git-core`), walk up to the folder that contains
    `bin/bash.exe`, return that path. If git is missing or no `bin/bash.exe` is found, raise
    `RuntimeError` saying to install Git for Windows or set `CLAUDE_CODE_GIT_BASH_PATH`.
  - Module docstring gains one clause naming it.
- UTF-8 pattern, applied to `.claude/hooks/*.py`, `.claude/scripts/board.py`, `sync_main.py`,
  `.claude/statusline.py`:
  - every text-mode `open`, `os.fdopen`, `read_text`, `write_text` names `encoding="utf-8"`;
  - every `subprocess` call in text mode names `encoding="utf-8"` (e.g. `sync_main._git`);
  - each entry point (the `main()` or top-level code that reads stdin or prints) starts with
    `sys.stdin.reconfigure(encoding="utf-8")` where it reads stdin and
    `sys.stdout.reconfigure(encoding="utf-8")` where it prints. No `os.name` condition, no new module.
- `test_coordination.py`: the module-level `PYTHONUTF8` block and its comment go; every text `open`
  names `encoding="utf-8"`; `_script_argv`, `_remove_shell_tmp_file` and the two bash tests use
  `_shell_command().git_bash()`.

## Acceptance cases

AC1–AC2 are Windows-only and return early elsewhere with a printed skip, like the existing Windows cases.

| ID | Behaviour | Given | When | Then | Checked by |
|---|---|---|---|---|---|
| AC1 | Git's bash is found without PATH help | `CLAUDE_CODE_GIT_BASH_PATH` unset; PATH holds only Git's `cmd` folder and WindowsApps | `git_bash()` | returns an existing `...\bin\bash.exe` under the folder that holds `git`'s exec path; the path contains neither `WindowsApps` nor `System32` | unit (Windows) |
| AC2 | The configured bash wins, a wrong one fails loudly | `CLAUDE_CODE_GIT_BASH_PATH` = an existing temp file F, then = a missing path M | `git_bash()` | returns F; then raises `RuntimeError` whose message names `CLAUDE_CODE_GIT_BASH_PATH` and M | unit (Windows) |
| AC3 | Statusline prints its marks without `PYTHONUTF8` | a blocked plan and a phase file written as UTF-8 `wave-15 — Implement`; child env without `PYTHONUTF8` and `PYTHONIOENCODING` | the statusline runs, output read as UTF-8 | `wave-15 — Implement  \|  ⚠ 1 blocked: Repo_X/p1` | integration (both) |
| AC4 | `board.py` prints an entry's text without `PYTHONUTF8` | an entry whose body holds `Plan — with ⚠` | `board.py show` in that env, read as UTF-8 | the output holds `Plan — with ⚠` unchanged | integration (both) |
| AC5 | The reinject hook keeps the instructions intact without `PYTHONUTF8` | the real `CLAUDE.md` (its first heading holds `—`) | the hook runs in that env | the parsed JSON's message contains `Claude Code — Working Instructions` | integration (both) |
| AC6 | The suites pass from bare PowerShell's environment | PATH without Git's `usr/bin`, `bin`, `mingw64/bin`; `PYTHONUTF8` unset | `python test_coordination.py`, `python test_relock_editable.py` | every test passes | verification command |

## Sub-tasks

| ID | Goal | Owned files | Depends on | Acceptance check | Runs as |
|---|---|---|---|---|---|
| S | Tests first: AC1–AC5, plus the suite contract above (no module `PYTHONUTF8`, UTF-8 writes, bash via `git_bash()`) | `.claude/scripts/test_coordination.py` | — | AC1–AC5 fail for the stated reason (missing `git_bash`, cp1252 output/garbled text) | test-author |
| T1 | `git_bash()` | `.claude/scripts/shell_command.py` | S | AC1, AC2 pass | inline |
| T2 | UTF-8 pattern across scripts and hooks | `.claude/hooks/*.py`, `.claude/scripts/board.py`, `.claude/scripts/sync_main.py`, `.claude/statusline.py` | S | AC3–AC5 pass; `grep` for text `open(`/`read_text(`/`write_text(` without `encoding=` in those files is empty | implementer-light |
| T3 | sdk-release test uses `git_bash()` | `.claude/skills/sdk-release/scripts/test_relock_editable.py` | T1 | suite passes in Git Bash and in the AC6 environment | inline |
| T4 | Docs and backlog (upkeep) | `docs/03-cross-repo-distribution.md` ("On Windows": encoding row rewritten — harness scripts set UTF-8 themselves, the setting stays for other tools; a line that both self tests run from any shell and find Git's bash via `CLAUDE_CODE_GIT_BASH_PATH` or `git`), `docs/01-hooks.md` self-test line, `.claude/hooks/README.md` if it states the same, `backlog.md` (drop the Windows note), `docs/history/` | T1–T3 | doc-conventions applied | inline |

## Verification

In the worktree:

- `python .claude/scripts/test_coordination.py` and `python .claude/skills/sdk-release/scripts/test_relock_editable.py` from Git Bash.
- Both again in the AC6 environment: `env -u PYTHONUTF8 PATH="<PATH without Git's usr/bin, bin, mingw64/bin>" python …`.
- `ruff check` / `ruff format --check` on the changed Python files, if the repo uses them.

## Board and integration

- Plan entry `agents/15`, `mode: interactive`, `status: running`, `integration: push`
  (`.claude/rules/integration.md`). Branch `wave-15-self-test-any-windows-shell`.
- No holds, no exclusive resources, no new dependencies.
- Reporting level: default for harness changes.

## Changed during the wave

- AC4: the body gained `Łódź`. The UTF-8 bytes of `—` and `⚠` are all defined in cp1252, so they pass a cp1252 round trip unchanged and the case could not fail; `Ł` (C5 81) has a byte cp1252 leaves undefined.
- The UTF-8 rule also covers stderr: `keep-working-directory.py` writes an ellipsis there, which three existing tests read as UTF-8.
