#!/usr/bin/env python3
"""Smoke tests for the coordination board, its three hooks, new-wave-worktree.sh, and the other hooks
that parse a Bash command (require-changelog-before-commit.py, keep-working-directory.py).

Run with `python3 test_coordination.py` (or pytest). Stdlib only; everything happens in temp dirs.
"""

import filecmp
import importlib.util
import json
import os
import shutil
import subprocess
import sys
import tempfile
import time
import uuid

HERE = os.path.dirname(os.path.abspath(__file__))
HOOKS = os.path.join(HERE, "..", "hooks")
BOARD = os.path.join(HERE, "board.py")
WORKTREE_SH = os.path.join(HERE, "new-wave-worktree.sh")
REPO = "Repo_X"


def _script_argv(path):
    """The argv that starts a hook or script by path.

    Windows cannot start a file by its shebang, so there the interpreter is named: this Python for
    a .py file, Git's own bash (found by `shell_command.git_bash`, never the WSL launcher that a
    bare "bash" or a PATH lookup can find first) for a .sh file. Elsewhere the file itself, so the
    shebang stays tested.
    """
    if os.name != "nt":
        return [path]
    if path.endswith(".sh"):
        return [_shell_command().git_bash(), path]
    return [sys.executable, path]


def _bash_path(path):
    r"""PATH as an agent writes a native path into a Bash command: C:\x\y as C:/x/y.

    Unquoted backslashes are escapes in Bash (and in the hooks' shlex parsing), so a command never
    carries them. Unchanged outside Windows.
    """
    return path.replace("\\", "/")


def _shell_command():
    """shell_command.py imported on demand, so a function the wave has not written yet fails only
    the tests that call it, not the import of this module."""
    if HERE not in sys.path:
        sys.path.insert(0, HERE)
    import shell_command

    return shell_command


def _shell_tmp_dir():
    return _shell_command().shell_tmp_dir()


def _msys_path(path):
    r"""PATH (a native Windows path) in Git Bash spelling: C:\x\y becomes /c/x/y."""
    drive, rest = os.path.splitdrive(path)
    return "/" + drive[0].lower() + rest.replace("\\", "/")


GIT_ENV = {
    "GIT_AUTHOR_NAME": "t",
    "GIT_AUTHOR_EMAIL": "t@example.com",
    "GIT_COMMITTER_NAME": "t",
    "GIT_COMMITTER_EMAIL": "t@example.com",
}


class Env:
    def __init__(self):
        self.tmp = tempfile.mkdtemp(prefix="coord-test-")
        self.board = os.path.join(self.tmp, "board")
        self.remote = os.path.join(self.tmp, "remote.git")
        self.repo = os.path.join(self.tmp, REPO)
        # CLAUDE_PROJECTS_DIR points at the temp dir, so the statusline and the SessionStart sync
        # hook see only the active repos a test names, never the real ~/Projects.
        self.env = dict(
            os.environ,
            CLAUDE_COORDINATION_DIR=self.board,
            CLAUDE_PROJECTS_DIR=self.tmp,
            **GIT_ENV,
        )
        self.session = "test-" + uuid.uuid4().hex
        self.git("init", "--bare", "-b", "main", self.remote, cwd=self.tmp)
        self.git("init", "-b", "main", self.repo, cwd=self.tmp)
        with open(
            os.path.join(self.repo, "README.md"), "w", encoding="utf-8"
        ) as handle:
            handle.write("hello\n")
        self.git("add", "README.md")
        self.git("commit", "-m", "init")
        self.git("remote", "add", "origin", self.remote)
        self.git("push", "-u", "origin", "main")
        self.git("checkout", "-b", "wave-12-x")

    def git(self, *args, cwd=None):
        return subprocess.run(
            ["git", *args],
            cwd=cwd or self.repo,
            env=self.env,
            check=True,
            capture_output=True,
            encoding="utf-8",
        ).stdout.strip()

    def board_cli(self, *args):
        return subprocess.run(
            [sys.executable, BOARD, *args],
            env=self.env,
            check=False,
            capture_output=True,
            encoding="utf-8",
        )

    def hook(self, name, payload):
        return subprocess.run(
            _script_argv(os.path.join(HOOKS, name)),
            input=json.dumps(payload),
            env=self.env,
            check=False,
            capture_output=True,
            encoding="utf-8",
        )

    def guard(self, command, cwd=None):
        return self.hook(
            "coordination-guard.py",
            {
                "tool_name": "Bash",
                "tool_input": {"command": command},
                "cwd": cwd or self.repo,
            },
        )

    def watch(self):
        return self.hook(
            "coordination-watch.py", {"cwd": self.repo, "session_id": self.session}
        )

    def cleanup(self):
        try:
            tmp = _shell_tmp_dir()
        except AttributeError:
            # Without shell_tmp_dir() every test using Env would fail here; the tests that
            # depend on the folder fail on their own.
            return
        state = os.path.join(tmp, f"claude-coordination-watch-{self.session}.json")
        if os.path.exists(state):
            os.unlink(state)


def with_env(func):
    def wrapper():
        env = Env()
        try:
            func(env)
        finally:
            env.cleanup()

    wrapper.__name__ = func.__name__
    return wrapper


@with_env
def test_repo_and_wave(env):
    assert env.board_cli("repo", env.repo).stdout.strip() == REPO
    assert env.board_cli("wave", env.repo).stdout.strip() == "wave-12"
    assert env.board_cli("repo", env.tmp).returncode == 1


@with_env
def test_lock_contention(env):
    assert env.board_cli("lock", REPO, "--wave", "wave-12").returncode == 0
    assert env.board_cli("lock", REPO, "--wave", "wave-12").returncode == 0
    other = env.board_cli("lock", REPO, "--wave", "wave-13")
    assert other.returncode == 1 and "wave-12" in other.stdout
    assert env.board_cli("unlock", REPO, "--wave", "wave-13").returncode == 1
    assert env.board_cli("unlock", REPO, "--wave", "wave-12").returncode == 0
    assert env.board_cli("lock", REPO, "--wave", "wave-13").returncode == 0


@with_env
def test_merge_hold_blocks_main_push(env):
    filed = env.board_cli(
        "file", "hold", "wave-12-after-11", "--repo", REPO,
        f"waiting={REPO} / wave-12", f"on={REPO} / wave-11",
        "condition=wave 11 merged", "blocks=merge", "status=open",
        "expires=2099-01-01",
    )  # fmt: skip
    assert filed.returncode == 0, filed.stderr
    url = '"https://dev.azure.com/O/P/_apis/git/repositories/R/pullrequests/5?api-version=7.1"'
    rest = f"az rest --method patch --resource 499b84ac --url {url} "
    inline = (
        '--body "{\\"status\\":\\"completed\\",\\"lastMergeSourceCommit\\":'
        '{\\"commitId\\":\\"$HEAD_SHA\\"},\\"completionOptions\\":{\\"mergeStrategy\\":\\"rebase\\"}}"'
    )
    with open(os.path.join(env.repo, "title.json"), "w", encoding="utf-8") as handle:
        handle.write('{"title": "x"}')
    for command in (
        "git push origin main",
        "git push origin HEAD:main",
        "git push origin wave-12-x:main",
        "az repos pr update --id 5 --status completed",
        f"cd {_bash_path(env.repo)} && gh pr merge 5",
        rest + inline,
        "printf '{}' > \"$BODY\" && " + rest + '--body "@$BODY"',
    ):
        result = env.guard(command)
        assert result.returncode == 2, command
        assert "wave-12-after-11.md" in result.stderr
    assert env.guard("git push -u origin wave-12-x").returncode == 0
    assert env.guard("az repos pr create --draft --title x").returncode == 0
    assert env.guard(rest + "--body @title.json").returncode == 0
    assert env.guard(f"az rest --resource 499b84ac --url {url}").returncode == 0
    assert env.board_cli("satisfy", f"{REPO}/wave-12-after-11").returncode == 0
    assert env.guard("git push origin main").returncode == 0


@with_env
def test_integration_lock_blocks_other_wave(env):
    env.board_cli("lock", REPO, "--wave", "wave-13")
    assert env.guard("git push origin main").returncode == 2
    env.board_cli("unlock", REPO, "--wave", "wave-13")
    assert env.guard("git push origin main").returncode == 0


@with_env
def test_dataset_lock_blocks_push(env):
    env.board_cli("lock", REPO, "--wave", "wave-13", "--dataset", "hr_dev")
    command = (
        "uv run eval-dataset push --name hr_dev --source x.json --version-label 1.2"
    )
    assert env.guard(command).returncode == 2
    assert env.guard("uv run eval-dataset push-all").returncode == 2
    other = "uv run eval-dataset push --name other --source x.json"
    assert env.guard(other).returncode == 0
    env.board_cli("lock", REPO, "--wave", "wave-12", "--dataset", "mine")
    assert env.guard("eval-dataset push --name mine --source x.json").returncode == 0


@with_env
def test_guard_without_board_allows(env):
    assert env.guard("git push origin main").returncode == 0


@with_env
def test_watch(env):
    os.makedirs(os.path.join(env.board, REPO))
    first = env.watch()
    assert first.returncode == 0 and first.stdout == ""
    assert env.watch().stdout == ""
    env.board_cli("file", "notice", "hello", "--repo", REPO, "summary=wave 11 merged")
    changed = env.watch()
    assert "Coordination board changed" in changed.stdout, changed.stderr
    assert "added" in changed.stdout and "hello" in changed.stdout
    assert env.watch().stdout == ""


@with_env
def test_inject(env):
    assert env.hook("coordination-inject.py", {"cwd": env.repo}).stdout == ""
    env.board_cli("file", "notice", "old", "--repo", REPO, "expires=2000-01-01")
    env.board_cli(
        "file", "hold", "stale-hold", "--repo", REPO,
        f"waiting={REPO} / wave-12", "on=somebody", "blocks=start",
        "status=open", "expires=2000-01-01",
    )  # fmt: skip
    result = env.hook("coordination-inject.py", {"cwd": env.repo, "session_id": "s"})
    assert result.returncode == 0, result.stderr
    context = json.loads(result.stdout)["hookSpecificOutput"]["additionalContext"]
    assert context.startswith(f"Coordination board for {REPO}:")
    assert _context_line(context, f"{REPO}/stale-hold").endswith("STALE"), context
    assert _context_line(context, f"{REPO}/old").endswith("STALE"), context
    assert os.path.exists(os.path.join(env.board, REPO, "old.md"))
    assert os.path.exists(os.path.join(env.board, REPO, "stale-hold.md"))


@with_env
def test_set_preserves_body_and_order(env):
    body = os.path.join(env.tmp, "body.txt")
    with open(body, "w", encoding="utf-8") as handle:
        handle.write("Some notes.\n")
    env.board_cli(
        "file", "plan", "p", "--repo", REPO, "--body-file", body,
        "wave=wave-12", "status=ready", "holds=[a, b]",
    )  # fmt: skip
    extra = os.path.join(env.tmp, "extra.txt")
    with open(extra, "w", encoding="utf-8") as handle:
        handle.write("Handover.\n")
    env.board_cli("set", f"{REPO}/p", "status=running", "--append-body-file", extra)
    text = env.board_cli("show", f"{REPO}/p").stdout
    assert "status: running" in text and "holds: [a, b]" in text
    assert "Some notes." in text and "Handover." in text
    assert text.index("kind:") < text.index("wave:") < text.index("status:")
    assert env.board_cli("file", "plan", "p", "--repo", REPO).returncode == 1


@with_env
def test_new_wave_worktree(env):
    secret = os.path.join(env.repo, ".env")
    with open(secret, "w", encoding="utf-8") as handle:
        handle.write("TOKEN=not-a-real-secret\n")
    with open(
        os.path.join(env.repo, ".worktreeinclude"), "w", encoding="utf-8"
    ) as handle:
        handle.write(".env\n")
    env.git("checkout", "main")

    def run():
        return subprocess.run(
            [*_script_argv(WORKTREE_SH), env.repo, "wave-14-y"],
            env=env.env,
            check=False,
            capture_output=True,
            encoding="utf-8",
        )

    first = run()
    assert first.returncode == 0, first.stderr
    path = first.stdout.strip().splitlines()[-1]
    assert path.endswith(".claude/worktrees/wave-14-y") and os.path.isdir(path)
    assert env.git("rev-parse", "HEAD", cwd=path) == env.git("rev-parse", "origin/main")
    assert filecmp.cmp(secret, os.path.join(path, ".env"), shallow=False)
    attrs = os.path.join(env.repo, ".git", "info", "attributes")
    with open(attrs, encoding="utf-8") as handle:
        assert (
            handle.read().splitlines().count("docs/history/index.md merge=union") == 1
        )
    second = run()
    assert second.returncode == 0 and second.stdout.strip().splitlines()[-1] == path
    with open(attrs, encoding="utf-8") as handle:
        assert handle.read().count("merge=union") == 1


@with_env
def test_blocked_plans_listed_and_shown(env):
    for name, status in (("p1", "blocked"), ("p2", "running"), ("p3", "blocked")):
        env.board_cli("file", "plan", name, "--repo", REPO, f"status={status}")
    env.board_cli("file", "hold", "h1", "--repo", REPO, "status=blocked")
    listed = env.board_cli("list", "--kind", "plan", "--status", "blocked").stdout
    assert [line.split()[0] for line in listed.splitlines()] == [
        f"{REPO}/p1",
        f"{REPO}/p3",
    ]

    def statusline(payload):
        return _statusline(env, payload)

    assert statusline({}) == f"⚠ 2 blocked: {REPO}/p1, {REPO}/p3"
    phase_file = os.path.join(_shell_tmp_dir(), f"claude-wave-phase-{env.session}")
    with open(phase_file, "w", encoding="utf-8") as handle:
        handle.write("wave-12 — Implement\n")
    try:
        shown = statusline({"session_id": env.session})
    finally:
        os.unlink(phase_file)
    assert shown == f"wave-12 — Implement  |  ⚠ 2 blocked: {REPO}/p1, {REPO}/p3"
    env.board_cli("set", f"{REPO}/p1", "status=running")
    env.board_cli("set", f"{REPO}/p3", "status=running")
    assert statusline({}) == ""


OTHER_REPO = "Repo_Y"


@with_env
def test_inject_outside_repo_shows_all_boards(env):
    """Outside a repo the hook shows every repo's board; expired notices stay, flagged STALE."""
    for repo in (REPO, OTHER_REPO):
        env.board_cli("file", "plan", f"open-{repo}", "--repo", repo, "status=ready")
        env.board_cli(
            "file", "notice", f"old-{repo}", "--repo", repo, "expires=2000-01-01"
        )
    result = env.hook("coordination-inject.py", {"cwd": env.tmp, "session_id": "s"})
    assert result.returncode == 0, result.stderr
    assert result.stdout.strip(), "no block is printed outside a repo"
    context = json.loads(result.stdout)["hookSpecificOutput"]["additionalContext"]
    for repo in (REPO, OTHER_REPO):
        assert context.count(f"Coordination board for {repo}:") == 1, context
        assert f"open-{repo}" in context, context
        assert _context_line(context, f"{repo}/old-{repo}").endswith("STALE"), context
        assert os.path.exists(os.path.join(env.board, repo, f"old-{repo}.md")), (
            f"expired notice of {repo} deleted"
        )


@with_env
def test_inject_outside_repo_silent_when_nothing_open(env):
    """Outside a repo with no open entries anywhere the hook prints nothing."""
    empty = env.hook("coordination-inject.py", {"cwd": env.tmp, "session_id": "s"})
    assert empty.returncode == 0 and empty.stdout == "", empty.stdout
    env.board_cli("file", "hold", "done", "--repo", REPO, "status=satisfied")
    satisfied = env.hook("coordination-inject.py", {"cwd": env.tmp, "session_id": "s"})
    assert satisfied.returncode == 0 and satisfied.stdout == "", satisfied.stdout
    # An expired notice is still open: it is shown, flagged STALE, and kept.
    env.board_cli("file", "notice", "old", "--repo", REPO, "expires=2000-01-01")
    expired = env.hook("coordination-inject.py", {"cwd": env.tmp, "session_id": "s"})
    assert expired.returncode == 0, expired.stderr
    assert expired.stdout.strip(), "the expired notice was not shown"
    context = json.loads(expired.stdout)["hookSpecificOutput"]["additionalContext"]
    assert _context_line(context, f"{REPO}/old").endswith("STALE"), context
    assert os.path.exists(os.path.join(env.board, REPO, "old.md"))
    # Precondition that makes the silence meaningful: an open entry outside a repo is shown.
    env.board_cli("file", "plan", "open", "--repo", REPO, "status=ready")
    shown = env.hook("coordination-inject.py", {"cwd": env.tmp, "session_id": "s"})
    assert "open" in shown.stdout, "no block is printed outside a repo"


def _stage_version_bump(env, changelog):
    with open(
        os.path.join(env.repo, "pyproject.toml"), "w", encoding="utf-8"
    ) as handle:
        handle.write('[project]\nname = "x"\nversion = "1.0.0"\n')
    env.git("add", "pyproject.toml")
    if changelog:
        with open(
            os.path.join(env.repo, "CHANGELOG.md"), "w", encoding="utf-8"
        ) as handle:
            handle.write("## [1.0.0]\n")
        env.git("add", "CHANGELOG.md")


def _changelog_hook(env, command):
    return env.hook(
        "require-changelog-before-commit.py",
        {"tool_name": "Bash", "tool_input": {"command": command}, "cwd": env.tmp},
    )


@with_env
def test_changelog_hook_checks_repo_after_cd(env):
    """AC4: a commit after cd into a repo is checked in that repo, not the start folder."""
    _stage_version_bump(env, changelog=False)
    result = _changelog_hook(env, f"cd {_bash_path(env.repo)} && git commit -m x")
    assert result.returncode == 2, (
        f"exit {result.returncode}: the hook checks the start folder, not {env.repo}"
    )
    assert "pyproject.toml" in result.stderr, result.stderr


@with_env
def test_changelog_hook_checks_repo_of_git_dash_c(env):
    """AC5: a commit with git -C is checked in the named repo."""
    _stage_version_bump(env, changelog=False)
    result = _changelog_hook(env, f"git -C {_bash_path(env.repo)} commit -m x")
    assert result.returncode == 2, (
        f"exit {result.returncode}: the hook checks the start folder, not {env.repo}"
    )


@with_env
def test_changelog_hook_passes_complete_release_after_cd(env):
    """AC6: a version bump with its CHANGELOG.md staged passes after cd."""
    command = f"cd {_bash_path(env.repo)} && git commit -m x"
    # Precondition: the hook does look into the repo, so the pass below is due to the changelog.
    _stage_version_bump(env, changelog=False)
    blocked = _changelog_hook(env, command)
    assert blocked.returncode == 2, (
        f"exit {blocked.returncode}: the hook checks the start folder, not {env.repo}"
    )
    _stage_version_bump(env, changelog=True)
    result = _changelog_hook(env, command)
    assert result.returncode == 0, result.stderr


@with_env
def test_new_wave_worktree_copies_personal_rules(env):
    """AC8: a new worktree gets the main checkout's untracked .claude/rules files."""
    rules = os.path.join(env.repo, ".claude", "rules")
    os.makedirs(rules)
    rule = os.path.join(rules, "integration.md")
    with open(rule, "w", encoding="utf-8") as handle:
        handle.write("Integration: push\n")
    env.git("checkout", "main")
    assert not os.path.exists(os.path.join(env.repo, ".worktreeinclude"))

    def run():
        return subprocess.run(
            [*_script_argv(WORKTREE_SH), env.repo, "wave-99-x"],
            env=env.env,
            check=False,
            capture_output=True,
            encoding="utf-8",
        )

    first = run()
    assert first.returncode == 0, first.stderr
    path = first.stdout.strip().splitlines()[-1]
    copied = os.path.join(path, ".claude", "rules", "integration.md")
    assert os.path.isfile(copied), "the worktree has no .claude/rules/integration.md"
    assert filecmp.cmp(rule, copied, shallow=False)
    second = run()
    assert second.returncode == 0, second.stderr
    assert filecmp.cmp(rule, copied, shallow=False)


def _watch_once(env):
    result = env.board_cli("watch-for-work", "--once")
    assert result.returncode == 0, result.stderr
    return result.stdout.splitlines()


def _watch_baseline(env):
    os.makedirs(os.path.join(env.board, REPO), exist_ok=True)
    assert _watch_once(env) == []


def _file_batch_plan(env, name, status="ready"):
    filed = env.board_cli(
        "file", "plan", name, "--repo", REPO,
        "wave=wave-12", "mode=batch", f"status={status}",
    )  # fmt: skip
    assert filed.returncode == 0, filed.stderr


def _file_open_hold(env, name):
    filed = env.board_cli(
        "file", "hold", name, "--repo", REPO,
        f"waiting={REPO} / wave-12", "on=somebody", "blocks=start", "status=open",
    )  # fmt: skip
    assert filed.returncode == 0, filed.stderr


@with_env
def test_watch_for_work_first_run_records_silently(env):
    # AC1
    _file_batch_plan(env, "ready-plan")
    lines = _watch_once(env)
    assert lines == [], lines
    assert os.path.isfile(os.path.join(env.board, ".watch-for-work.json"))


@with_env
def test_watch_for_work_reports_new_ready_batch_plan_once(env):
    # AC2
    _watch_baseline(env)
    _file_batch_plan(env, "new-plan")
    lines = _watch_once(env)
    assert len(lines) == 1, lines
    assert lines[0].startswith("work: plan ") and "new-plan" in lines[0], lines
    assert _watch_once(env) == []


@with_env
def test_watch_for_work_ignores_other_changes(env):
    # AC3
    _watch_baseline(env)
    _file_batch_plan(env, "new-plan")
    assert len(_watch_once(env)) == 1
    assert env.board_cli("set", f"{REPO}/new-plan", "status=running").returncode == 0
    env.board_cli("file", "notice", "hello", "--repo", REPO, "summary=wave 11 merged")
    env.board_cli(
        "file", "plan", "chat-plan", "--repo", REPO,
        "wave=wave-13", "mode=interactive", "status=ready",
    )  # fmt: skip
    lines = _watch_once(env)
    assert lines == [], lines


@with_env
def test_watch_for_work_reports_interrupted_batch_plan(env):
    # AC4
    _watch_baseline(env)
    _file_batch_plan(env, "running-plan", status="running")
    assert _watch_once(env) == []
    assert (
        env.board_cli("set", f"{REPO}/running-plan", "status=interrupted").returncode
        == 0
    )
    lines = _watch_once(env)
    assert len(lines) == 1, lines
    assert lines[0].startswith("work: plan ") and "running-plan" in lines[0], lines


@with_env
def test_watch_for_work_reports_satisfied_hold(env):
    # AC5
    _watch_baseline(env)
    _file_open_hold(env, "wave-12-after-11")
    assert _watch_once(env) == []
    assert env.board_cli("satisfy", f"{REPO}/wave-12-after-11").returncode == 0
    lines = _watch_once(env)
    assert len(lines) == 1, lines
    assert lines[0].startswith("work: hold ") and "wave-12-after-11" in lines[0], lines
    assert not lines[0].startswith("work: hold removed"), lines


@with_env
def test_watch_for_work_reports_removed_open_hold(env):
    # AC6
    _watch_baseline(env)
    _file_open_hold(env, "wave-12-after-11")
    assert _watch_once(env) == []
    assert env.board_cli("rm", f"{REPO}/wave-12-after-11").returncode == 0
    lines = _watch_once(env)
    assert lines == [f"work: hold removed {REPO}/wave-12-after-11"], lines


@with_env
def test_watch_for_work_reports_unreadable_entry_once(env):
    # AC7
    _watch_baseline(env)
    with open(
        os.path.join(env.board, REPO, "broken.md"), "w", encoding="utf-8"
    ) as handle:
        handle.write("---\nkind: plan\nstatus: ready\n")
    lines = _watch_once(env)
    assert len(lines) == 1, lines
    assert lines[0].startswith("board: unreadable ") and "broken" in lines[0], lines
    assert _watch_once(env) == []


@with_env
def test_watch_for_work_loop_reports_while_running(env):
    # AC8
    import queue
    import threading
    import time

    _watch_baseline(env)
    proc = subprocess.Popen(
        [sys.executable, BOARD, "watch-for-work", "--interval", "0.2"],
        env=env.env,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        encoding="utf-8",
    )
    lines = queue.Queue()
    threading.Thread(
        target=lambda: [lines.put(line) for line in proc.stdout], daemon=True
    ).start()
    try:
        _file_batch_plan(env, "loop-plan")
        deadline = time.monotonic() + 2
        seen = []
        while time.monotonic() < deadline:
            try:
                seen.append(lines.get(timeout=max(0.01, deadline - time.monotonic())))
            except queue.Empty:
                break
            if seen[-1].startswith("work: plan ") and "loop-plan" in seen[-1]:
                break
        else:
            seen.append("<timeout>")
        assert seen and seen[-1].startswith("work: plan "), (seen, proc.poll())
        assert "loop-plan" in seen[-1], seen
    finally:
        proc.terminate()
        proc.wait(timeout=5)


@with_env
def test_watch_for_work_reports_unreadable_state(env):
    _watch_baseline(env)
    with open(
        os.path.join(env.board, ".watch-for-work.json"), "w", encoding="utf-8"
    ) as handle:
        handle.write("{not json")
    lines = _watch_once(env)
    assert len(lines) == 1 and lines[0].startswith("work: watch state reset"), lines
    assert _watch_once(env) == []


@with_env
def test_file_rejects_token_without_equals(env):
    # AC10
    result = env.board_cli("file", "notice", "n", "--repo", REPO, "stray")
    assert result.returncode == 2, (result.returncode, result.stderr)
    assert "stray" in result.stderr, result.stderr
    assert not os.path.exists(os.path.join(env.board, REPO, "n.md"))


@with_env
def test_set_accepts_pairs_after_option(env):
    # AC9 (pairs after an option, the Python 3.9 path)
    _file_batch_plan(env, "p")
    extra = os.path.join(env.tmp, "extra.txt")
    with open(extra, "w", encoding="utf-8") as handle:
        handle.write("Handover.\n")
    result = env.board_cli(
        "set", f"{REPO}/p", "--append-body-file", extra, "status=interrupted"
    )
    assert result.returncode == 0, result.stderr
    text = env.board_cli("show", f"{REPO}/p").stdout
    assert "status: interrupted" in text and "Handover." in text, text


PROJECT = "/projects"


def _keep_dir(command, cwd=PROJECT, agent_id=None, project=PROJECT):
    payload = {"tool_name": "Bash", "tool_input": {"command": command}, "cwd": cwd}
    if agent_id:
        payload["agent_id"] = agent_id
    return subprocess.run(
        _script_argv(os.path.join(HOOKS, "keep-working-directory.py")),
        input=json.dumps(payload),
        env=dict(os.environ, CLAUDE_PROJECT_DIR=project),
        check=False,
        capture_output=True,
        encoding="utf-8",
    )


def test_keep_dir_blocks_cd_into_repo():
    """A top-level cd into a repo would carry over in the main session: blocked."""
    result = _keep_dir(f"cd {PROJECT}/RepoA && git status -sb")
    assert result.returncode == 2, result.stderr
    assert (
        f"{PROJECT}/RepoA" in result.stderr.replace("\\", "/")
        and "git -C" in result.stderr
    ), result.stderr


def test_keep_dir_blocks_relative_cd_and_unresolvable_targets():
    for command in (
        "cd RepoA",
        "ls; cd RepoA/docs",
        'cd "$WT" && ls',
        "cd -",
        "popd",
        "if true; then cd RepoA; fi",
        "echo hi\ncd RepoA",
    ):
        result = _keep_dir(command)
        assert result.returncode == 2, f"{command!r} allowed"


def test_keep_dir_allows_commands_that_leave_the_directory():
    for command in (
        f"git -C {PROJECT}/RepoA status -sb",
        f"(cd {PROJECT}/RepoA && uv run pytest -q)",
        f"x=$(cd {PROJECT}/RepoA && pwd); echo $x",
        f"cd {PROJECT}/RepoA && ls; cd {PROJECT}",
        'echo "cd RepoA; rm" && grep -n cd file.txt',
        "uv --directory RepoA run pytest -q",
    ):
        result = _keep_dir(command)
        assert result.returncode == 0, f"{command!r} blocked: {result.stderr}"


def test_keep_dir_reads_quotes_nested_in_command_substitution():
    """Quotes inside `$( … )` inside double quotes don't make the command unreadable."""
    nested = 'echo "n=$(grep -o \'"entrypoint":"[^"]*"\' f | tr \'\\n\' \' \')"'
    allowed = _keep_dir(f"( cd {PROJECT}/RepoA && for f in $(ls); do {nested}; done )")
    assert allowed.returncode == 0, allowed.stderr
    blocked = _keep_dir(f"{nested}; cd RepoA")
    assert blocked.returncode == 2 and f"{PROJECT}/RepoA" in blocked.stderr.replace(
        "\\", "/"
    ), blocked.stderr


def test_keep_dir_allows_wave_worktree_root_only():
    worktree = f"{PROJECT}/RepoA/.claude/worktrees/wave-12-x"
    assert _keep_dir(f"cd {worktree}").returncode == 0
    assert _keep_dir(f"cd {worktree}/legal_poc && uv run pytest -q").returncode == 2


def test_keep_dir_allows_return_to_project_dir():
    assert _keep_dir(f"cd {PROJECT}", cwd=f"{PROJECT}/RepoA").returncode == 0
    assert _keep_dir("cd ..", cwd=f"{PROJECT}/RepoA").returncode == 0


def test_keep_dir_ignores_subagents():
    assert _keep_dir(f"cd {PROJECT}/RepoA", agent_id="abc123").returncode == 0


# --------------------------------------------------------------------------- inbox

INBOX_POINTER = (
    "Findings, requests and notices are the inbox of a repo or of one of its topics: raise "
    'them per instructions.md § "The inbox of a repo or topic" once the session\'s work '
    "concerns it."
)


def _statusline(env, payload):
    return subprocess.run(
        _script_argv(os.path.join(HERE, "..", "statusline.py")),
        input=json.dumps(payload),
        env=env.env,
        check=False,
        capture_output=True,
        encoding="utf-8",
    ).stdout.strip()


def _inject_context(env, cwd):
    result = env.hook("coordination-inject.py", {"cwd": cwd, "session_id": "s"})
    assert result.returncode == 0, result.stderr
    assert result.stdout.strip(), "the inject hook printed nothing"
    return json.loads(result.stdout)["hookSpecificOutput"]["additionalContext"]


def _context_line(context, ref):
    """The injected line of the entry REPO/NAME; fails when there is none."""
    lines = [line for line in context.splitlines() if line.startswith(ref + "  ")]
    assert len(lines) == 1, f"no single line for {ref} in:\n{context}"
    return lines[0]


def _file_inbox_board(env):
    """AC1's board: Repo_X with 2 notices, 1 request, 1 ready plan, 1 open hold;
    Repo_Y with 1 notice."""
    env.board_cli("file", "notice", "notice-a", "--repo", REPO, "text=first notice")
    env.board_cli("file", "notice", "notice-b", "--repo", REPO, "text=second notice")
    env.board_cli(
        "file", "request", "request-a", "--repo", REPO,
        f"from={OTHER_REPO} / wave-3", "need=a review",
    )  # fmt: skip
    env.board_cli("file", "plan", "plan-a", "--repo", REPO, "status=ready")
    env.board_cli(
        "file", "hold", "hold-a", "--repo", REPO,
        f"waiting={REPO} / wave-12", "on=somebody", "blocks=start", "status=open",
    )  # fmt: skip
    env.board_cli("file", "notice", "notice-y", "--repo", OTHER_REPO, "text=y notice")


@with_env
def test_statusline_counts_inbox_per_repo(env):
    # AC1
    _file_inbox_board(env)
    shown = _statusline(env, {})
    assert shown == f"inbox: {REPO} 3, {OTHER_REPO} 1", repr(shown)


@with_env
def test_statusline_orders_phase_blocked_inbox(env):
    # AC2
    _file_inbox_board(env)
    env.board_cli("file", "plan", "p1", "--repo", REPO, "status=blocked")
    phase_file = os.path.join(_shell_tmp_dir(), f"claude-wave-phase-{env.session}")
    with open(phase_file, "w", encoding="utf-8") as handle:
        handle.write("wave-12 — Implement\n")
    try:
        shown = _statusline(env, {"session_id": env.session})
    finally:
        os.unlink(phase_file)
    assert shown == (
        f"wave-12 — Implement  |  ⚠ 1 blocked: {REPO}/p1  |  inbox: {REPO} 3, {OTHER_REPO} 1"
    ), repr(shown)


@with_env
def test_statusline_silent_when_inbox_empty(env):
    # AC3
    env.board_cli("file", "plan", "p1", "--repo", REPO, "status=ready")
    env.board_cli("file", "plan", "p2", "--repo", OTHER_REPO, "status=running")
    env.board_cli(
        "file", "hold", "h1", "--repo", REPO,
        f"waiting={REPO} / wave-12", "on=somebody", "blocks=start", "status=open",
    )  # fmt: skip
    silent = _statusline(env, {})
    assert silent == "", repr(silent)
    # Precondition that makes the silence meaningful: one notice is counted.
    env.board_cli("file", "notice", "n1", "--repo", REPO, "text=hello")
    shown = _statusline(env, {})
    assert shown == f"inbox: {REPO} 1", repr(shown)


@with_env
def test_closed_notice_leaves_count_and_context(env):
    # AC4
    _file_inbox_board(env)
    assert env.board_cli("rm", f"{REPO}/notice-a").returncode == 0
    shown = _statusline(env, {})
    assert shown == f"inbox: {REPO} 2, {OTHER_REPO} 1", repr(shown)
    context = _inject_context(env, env.repo)
    assert "notice-a" not in context, context
    assert f"{REPO}/notice-b" in context, context


@with_env
def test_expired_notice_kept_and_flagged_stale(env):
    # AC5
    env.board_cli(
        "file", "notice", "pin", "--repo", REPO,
        "expires=2000-01-01", "text=raise the pin",
    )  # fmt: skip
    path = os.path.join(env.board, REPO, "pin.md")
    for cwd in (env.repo, env.tmp):
        context = _inject_context(env, cwd)
        assert os.path.exists(path), f"expired notice deleted by the hook (cwd {cwd})"
        line = _context_line(context, f"{REPO}/pin")
        assert "raise the pin" in line and line.endswith("STALE"), line
    shown = _statusline(env, {})
    assert shown == f"inbox: {REPO} 1", repr(shown)


@with_env
def test_injected_inbox_lines_carry_content(env):
    # AC6
    env.board_cli(
        "file", "request", "batch", "--repo", REPO,
        f"from={OTHER_REPO} / wave-7", "need=a batch endpoint",
    )  # fmt: skip
    env.board_cli("file", "notice", "sdk", "--repo", REPO, "text=SDK 1.2 released")
    context = _inject_context(env, env.repo)
    request = _context_line(context, f"{REPO}/batch")
    assert f"from {OTHER_REPO} / wave-7: a batch endpoint" in request, request
    notice = _context_line(context, f"{REPO}/sdk")
    assert "SDK 1.2 released" in notice, notice


@with_env
def test_board_inbox_command_lists_requests_and_notices(env):
    # AC7
    _file_inbox_board(env)
    listed = env.board_cli("list").stdout.splitlines()
    inbox_lines = [
        line for line in listed if "kind=request" in line or "kind=notice" in line
    ]
    own = env.board_cli("inbox", "--repo", REPO)
    assert own.returncode == 0, own.stderr
    assert own.stdout.splitlines() == [
        line for line in inbox_lines if line.startswith(f"{REPO}/")
    ], own.stdout
    assert len(own.stdout.splitlines()) == 3
    assert "plan-a" not in own.stdout and "hold-a" not in own.stdout
    every = env.board_cli("inbox")
    assert every.returncode == 0, every.stderr
    assert every.stdout.splitlines() == inbox_lines, every.stdout
    assert f"{OTHER_REPO}/notice-y" in every.stdout


@with_env
def test_inject_pointer_line_only_with_inbox(env):
    # AC8 (a)
    _file_inbox_board(env)
    context = _inject_context(env, env.tmp)
    assert context.splitlines()[-1] == INBOX_POINTER, context
    assert context.count(INBOX_POINTER) == 1, context


@with_env
def test_inject_no_pointer_line_without_inbox(env):
    # AC8 (b)
    env.board_cli("file", "plan", "p1", "--repo", REPO, "status=ready")
    context = _inject_context(env, env.tmp)
    assert f"{REPO}/p1" in context, context
    assert "inbox" not in context, context


# --------------------------------------------------------------------------- topics

TOPICS_TABLE = """# Repo_X

Some text before the table.

## Topics

| Topic | Name | Backlog |
|---|---|---|
| `alpha` | Alpha work | `alpha/backlog.md` |
| `beta` | Beta work | `beta/backlog.md` |

## Next section
"""


def _write_topics(env, text=TOPICS_TABLE, repo=REPO):
    """Write TEXT as the CLAUDE.md of REPO under CLAUDE_PROJECTS_DIR (env.tmp)."""
    folder = os.path.join(env.tmp, repo)
    os.makedirs(folder, exist_ok=True)
    with open(os.path.join(folder, "CLAUDE.md"), "w", encoding="utf-8") as handle:
        handle.write(text)


def _broken_table(row_lines):
    rows = "".join(line + "\n" for line in row_lines)
    return (
        "# Repo_X\n\n## Topics\n\n| Topic | Name | Backlog |\n|---|---|---|\n"
        f"{rows}\n## Next section\n"
    )


def _entry_path(env, repo, name):
    return os.path.join(env.board, repo, f"{name}.md")


def _file_topic_board(env):
    """Repo_X: inbox of 2 alpha (a finding, a notice), 1 beta (a request), 1 without topic
    (a notice), plus a ready plan with topic alpha and an open hold on somebody;
    Repo_Y: 1 notice. Returns the filing results; tests check them after their own
    assertion, so a missing feature fails on the behaviour under test first."""
    return [
        env.board_cli(
            "file", "finding", "f-alpha", "--repo", REPO, "topic=alpha",
            f"from={REPO} / wave-12", "text=Revert flag X",
        ),
        env.board_cli(
            "file", "notice", "n-alpha", "--repo", REPO, "topic=alpha",
            "text=alpha notice",
        ),
        env.board_cli(
            "file", "request", "r-beta", "--repo", REPO, "topic=beta",
            f"from={OTHER_REPO} / wave-3", "need=a beta review",
        ),
        env.board_cli("file", "notice", "n-none", "--repo", REPO, "text=plain notice"),
        env.board_cli(
            "file", "plan", "plan-alpha", "--repo", REPO, "topic=alpha", "status=ready",
        ),
        env.board_cli(
            "file", "hold", "hold-a", "--repo", REPO,
            f"waiting={REPO} / wave-12", "on=somebody", "blocks=start", "status=open",
        ),
        env.board_cli(
            "file", "notice", "notice-y", "--repo", OTHER_REPO, "text=y notice",
        ),
    ]  # fmt: skip


def _assert_filed(results):
    for result in results:
        assert result.returncode == 0, f"filing failed: {result.stderr}"


@with_env
def test_topics_command_lists_declared_topics(env):
    # AC1
    _write_topics(env)
    result = env.board_cli("topics", "--repo", REPO)
    assert result.returncode == 0, result.stderr
    assert result.stdout.splitlines() == [
        "alpha\tAlpha work\talpha/backlog.md",
        "beta\tBeta work\tbeta/backlog.md",
    ], repr(result.stdout)
    # Repo_Y without a CLAUDE.md, then with one that has no ## Topics heading.
    missing = env.board_cli("topics", "--repo", OTHER_REPO)
    assert missing.returncode == 0 and missing.stdout == "", (
        missing.returncode,
        missing.stdout,
        missing.stderr,
    )
    _write_topics(env, "# Repo_Y\n\n## Other\n\nNo topics here.\n", repo=OTHER_REPO)
    headless = env.board_cli("topics", "--repo", OTHER_REPO)
    assert headless.returncode == 0 and headless.stdout == "", (
        headless.returncode,
        headless.stdout,
        headless.stderr,
    )


@with_env
def test_topics_command_names_broken_table(env):
    # AC2
    cases = {
        "bad key": (
            _broken_table(
                ["| `alpha` | Alpha work | `alpha/backlog.md` |",
                 "| `Alpha Beta` | Mixed | `ab/backlog.md` |"]
            ),
            "Alpha Beta",
        ),
        "no row": (_broken_table([]), None),
        "duplicate key": (
            _broken_table(
                ["| `alpha` | Alpha work | `alpha/backlog.md` |",
                 "| `alpha` | Alpha again | `alpha2/backlog.md` |"]
            ),
            "Alpha again",
        ),
    }  # fmt: skip
    for label, (text, row_text) in cases.items():
        _write_topics(env, text)
        result = env.board_cli("topics", "--repo", REPO)
        message = result.stdout + result.stderr
        assert result.returncode == 1, (label, result.returncode, message)
        assert "CLAUDE.md" in message, (label, message)
        if row_text is not None:
            assert row_text in message, (label, message)


@with_env
def test_unknown_topic_refused_on_file_and_set(env):
    # AC3
    _write_topics(env)
    filed = env.board_cli(
        "file", "notice", "n1", "--repo", REPO, "topic=gamma", "text=x"
    )
    assert filed.returncode == 1, (filed.returncode, filed.stdout, filed.stderr)
    assert f"unknown topic 'gamma' for {REPO}; declared: alpha, beta" in filed.stderr, (
        filed.stderr
    )
    assert not os.path.exists(_entry_path(env, REPO, "n1")), "refused entry was written"
    existing = env.board_cli(
        "file", "notice", "n2", "--repo", REPO, "topic=alpha", "text=x"
    )
    assert existing.returncode == 0, existing.stderr
    with open(_entry_path(env, REPO, "n2"), encoding="utf-8") as handle:
        before = handle.read()
    changed = env.board_cli("set", f"{REPO}/n2", "topic=gamma")
    assert changed.returncode == 1, (changed.returncode, changed.stdout, changed.stderr)
    assert (
        f"unknown topic 'gamma' for {REPO}; declared: alpha, beta" in changed.stderr
    ), changed.stderr
    with open(_entry_path(env, REPO, "n2"), encoding="utf-8") as handle:
        assert handle.read() == before, "refused set changed the entry"


@with_env
def test_topic_refused_in_repo_without_topics(env):
    # AC4
    _write_topics(env)
    result = env.board_cli(
        "file", "notice", "n1", "--repo", OTHER_REPO, "topic=alpha", "text=x"
    )
    assert result.returncode == 1, (result.returncode, result.stdout, result.stderr)
    assert f"{OTHER_REPO} declares no topics in CLAUDE.md" in result.stderr, (
        result.stderr
    )
    assert not os.path.exists(_entry_path(env, OTHER_REPO, "n1")), (
        "refused entry was written"
    )


@with_env
def test_finding_is_an_inbox_entry(env):
    # AC5
    _write_topics(env)
    filed = env.board_cli(
        "file", "finding", "f1", "--repo", REPO, "topic=alpha",
        f"from={REPO} / wave-12", "text=Revert flag X",
    )  # fmt: skip
    assert filed.returncode == 0, filed.stderr
    inbox = env.board_cli("inbox", "--repo", REPO)
    assert inbox.returncode == 0, inbox.stderr
    assert inbox.stdout.splitlines() == [
        f"{REPO}/f1  kind=finding  status=-  topic=alpha  from {REPO} / wave-12: Revert flag X"
    ], repr(inbox.stdout)


@with_env
def test_plan_and_finding_need_topic_where_topics_exist(env):
    # AC6
    _write_topics(env)
    for kind, pairs in (
        ("plan", ["status=ready"]),
        ("finding", [f"from={REPO} / wave-12", "text=x"]),
    ):
        result = env.board_cli("file", kind, f"{kind}-1", "--repo", REPO, *pairs)
        assert result.returncode == 1, (kind, result.returncode, result.stderr)
        assert (
            f"{kind} needs topic=<key> in {REPO}; declared: alpha, beta"
            in result.stderr
        ), (kind, result.stderr)
        assert not os.path.exists(_entry_path(env, REPO, f"{kind}-1")), (
            f"refused {kind} written"
        )
        other = env.board_cli("file", kind, f"{kind}-1", "--repo", OTHER_REPO, *pairs)
        assert other.returncode == 0, (kind, other.stderr)
        assert os.path.exists(_entry_path(env, OTHER_REPO, f"{kind}-1"))


@with_env
def test_inbox_filters_by_topic(env):
    # AC7
    _write_topics(env)
    filed = _file_topic_board(env)
    every = env.board_cli("inbox", "--repo", REPO)
    assert every.returncode == 0, every.stderr
    filtered = env.board_cli("inbox", "--repo", REPO, "--topic", "alpha")
    assert filtered.returncode == 0, (filtered.returncode, filtered.stderr)
    _assert_filed(filed)
    expected = [
        line for line in every.stdout.splitlines()
        if line.split()[0] in (f"{REPO}/f-alpha", f"{REPO}/n-alpha", f"{REPO}/n-none")
    ]  # fmt: skip
    assert len(expected) == 3, every.stdout
    assert filtered.stdout.splitlines() == expected, filtered.stdout
    assert "r-beta" not in filtered.stdout and "plan-alpha" not in filtered.stdout


@with_env
def test_inbox_refuses_wrong_topic_filter(env):
    # AC8
    _write_topics(env)
    no_repo = env.board_cli("inbox", "--topic", "alpha")
    assert no_repo.returncode == 1, (no_repo.returncode, no_repo.stderr)
    unknown = env.board_cli("inbox", "--repo", REPO, "--topic", "gamma")
    assert unknown.returncode == 1, (unknown.returncode, unknown.stderr)


@with_env
def test_statusline_counts_inbox_per_topic(env):
    # AC9
    _write_topics(env)
    filed = _file_topic_board(env)
    shown = _statusline(env, {})
    assert shown == (
        f"inbox: {REPO} 4 (alpha 2, beta 1, no topic 1), {OTHER_REPO} 1"
    ), repr(shown)
    _assert_filed(filed)


def _context_block(context, repo):
    """The lines of REPO's block in the injected context, heading excluded."""
    blocks = context.split("\n\n")
    heading = f"Coordination board for {repo}:"
    found = [b for b in blocks if b.startswith(heading)]
    assert len(found) == 1, f"no single block for {repo} in:\n{context}"
    return found[0].splitlines()[1:]


@with_env
def test_inject_shows_inbox_by_topic(env):
    # AC10
    _write_topics(env)
    filed = _file_topic_board(env)
    context = _inject_context(env, env.tmp)
    own = _context_block(context, REPO)
    assert own[-1] == "Inbox by topic: alpha 2, beta 1, no topic 1", context
    for name, topic in (("f-alpha", "alpha"), ("n-alpha", "alpha"),
                        ("r-beta", "beta"), ("plan-alpha", "alpha")):  # fmt: skip
        assert f"  topic={topic}  " in _context_line(context, f"{REPO}/{name}"), context
    assert "topic=" not in _context_line(context, f"{REPO}/n-none"), context
    other = _context_block(context, OTHER_REPO)
    assert not any(line.startswith("Inbox by topic") for line in other), context
    assert context.splitlines()[-1] == INBOX_POINTER, context
    _assert_filed(filed)


@with_env
def test_for_user_lists_what_waits(env):
    # AC11
    _write_topics(env)
    filed = _file_topic_board(env)
    filed += [
        env.board_cli(
            "file", "plan", "plan-blocked", "--repo", REPO, "topic=beta", "status=blocked",
        ),
        env.board_cli(
            "file", "hold", "hold-user", "--repo", REPO,
            f"waiting={REPO} / wave-12", "on=user (platform admin)", "blocks=start",
            "status=open", "condition=grant access",
        ),
    ]  # fmt: skip
    result = env.board_cli("for-user")
    assert result.returncode == 0, (result.returncode, result.stderr)
    _assert_filed(filed)

    def line_of(ref):
        listed = env.board_cli("list").stdout.splitlines()
        found = [line for line in listed if line.split()[0] == ref]
        assert len(found) == 1, listed
        return found[0]

    inbox_x = env.board_cli("inbox", "--repo", REPO).stdout.splitlines()
    inbox_y = env.board_cli("inbox", "--repo", OTHER_REPO).stdout.splitlines()
    assert len(inbox_x) == 4 and len(inbox_y) == 1, (inbox_x, inbox_y)
    lines = result.stdout.splitlines()
    headings = ("Questions:", "Waiting on you:", "Inboxes:")
    for line in lines:
        if line in headings:
            continue
        assert line.strip() and line[0] in " \t", f"line not indented: {line!r}"
    assert [line.strip() for line in lines] == [
        "Questions:",
        line_of(f"{REPO}/plan-blocked"),
        "Waiting on you:",
        line_of(f"{REPO}/hold-user"),
        "Inboxes:",
        f"{REPO} 4 (alpha 2, beta 1, no topic 1)",
        *inbox_x,
        f"{OTHER_REPO} 1",
        *inbox_y,
    ], result.stdout
    assert "hold-a" not in result.stdout and "plan-alpha" not in result.stdout


@with_env
def test_for_user_on_empty_board(env):
    # AC11 (empty board)
    result = env.board_cli("for-user")
    assert result.returncode == 0, (result.returncode, result.stderr)
    assert result.stdout == "Nothing waits for the user.\n", repr(result.stdout)


# --------------------------------------------------------------------------- sync main

SYNC_MAIN = os.path.join(HERE, "sync_main.py")
SYNC_HOOK = os.path.join(HOOKS, "sync-main-at-start.py")
SYNC_HEADER = "Main checkouts synced at session start:"


def _sync_module():
    """sync_main.py imported as a module (the hook and the statusline import it the same way)."""
    assert os.path.exists(SYNC_MAIN), f"{SYNC_MAIN} does not exist"
    spec = importlib.util.spec_from_file_location("sync_main", SYNC_MAIN)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _sync_cli(env, *args):
    assert os.path.exists(SYNC_MAIN), f"{SYNC_MAIN} does not exist"
    return subprocess.run(
        [*_script_argv(SYNC_MAIN), *args],
        env=env.env,
        check=False,
        capture_output=True,
        encoding="utf-8",
    )


def _write(path, text):
    with open(path, "w", encoding="utf-8") as handle:
        handle.write(text)


def _read(path):
    with open(path, encoding="utf-8") as handle:
        return handle.read()


def _teammate_push(env, files=None, commits=1):
    """A teammate's clone of origin commits COMMITS times and pushes to origin/main.

    FILES maps a file name to its new content (applied in the first commit); by default a new
    file per commit, so the push never touches the main checkout's files."""
    mate = os.path.join(env.tmp, "teammate")
    if not os.path.isdir(mate):
        env.git("clone", env.remote, mate, cwd=env.tmp)
    env.git("pull", "--ff-only", "origin", "main", cwd=mate)
    for number in range(commits):
        changes = (
            files
            if (files and number == 0)
            else {f"mate-{uuid.uuid4().hex}.txt": "x\n"}
        )
        for name, content in changes.items():
            _write(os.path.join(mate, name), content)
            env.git("add", name, cwd=mate)
        env.git("commit", "-m", f"teammate {number}", cwd=mate)
    env.git("push", "origin", "main", cwd=mate)
    return env.git("rev-parse", "HEAD", cwd=mate)


def _on_main(env):
    env.git("checkout", "main")
    return env.git("rev-parse", "HEAD")


def _write_active_row(env, repos):
    agents = os.path.join(env.tmp, "agents")
    os.makedirs(agents, exist_ok=True)
    names = ", ".join(f"`{name}`" for name in repos)
    _write(
        os.path.join(agents, "instructions.md"),
        "# Working Instructions\n\n"
        "# Repositories and their roles\n\n"
        "| Role | Repositories | What an agent does there |\n"
        "|---|---|---|\n"
        f"| Active | {names} | Waves, backlog, coordination board |\n"
        "| Context | `Other_Repo` | Read, `git fetch` |\n"
        "| Later | `Training` | Nothing until this table promotes it |\n",
    )


def _sync_hook(env):
    assert os.path.exists(SYNC_HOOK), f"{SYNC_HOOK} does not exist"
    return env.hook(SYNC_HOOK, {"hook_event_name": "SessionStart", "source": "startup"})


@with_env
def test_sync_fast_forwards_clean_main_behind_origin(env):
    # AC1
    _on_main(env)
    teammate = _teammate_push(env)
    result = _sync_cli(env, env.repo)
    assert result.returncode == 0, result.stderr
    assert env.git("rev-parse", "HEAD") == teammate
    assert env.git("rev-parse", "origin/main") == teammate
    short = env.git("rev-parse", "--short", "origin/main")
    assert result.stdout.strip() == f"{REPO}: fast-forwarded 1 commit to {short}", repr(
        result.stdout
    )


@with_env
def test_sync_reports_up_to_date(env):
    # AC2
    head = _on_main(env)
    result = _sync_cli(env, env.repo)
    assert result.returncode == 0, result.stderr
    assert result.stdout.strip() == f"{REPO}: up to date", repr(result.stdout)
    assert env.git("rev-parse", "HEAD") == head


@with_env
def test_sync_leaves_other_branch_alone(env):
    # AC3
    head = env.git("rev-parse", "HEAD")
    main_before = env.git("rev-parse", "main")
    teammate = _teammate_push(env)
    result = _sync_cli(env, env.repo)
    assert result.returncode == 0, result.stderr
    assert result.stdout.strip() == f"{REPO}: not synced, checkout is on wave-12-x", (
        repr(result.stdout)
    )
    assert env.git("branch", "--show-current") == "wave-12-x"
    assert env.git("rev-parse", "HEAD") == head
    assert env.git("rev-parse", "main") == main_before
    assert env.git("rev-parse", "origin/main") == teammate


@with_env
def test_sync_refuses_main_with_unpushed_commits(env):
    # AC4
    _on_main(env)
    _write(os.path.join(env.repo, "local.txt"), "local\n")
    env.git("add", "local.txt")
    env.git("commit", "-m", "local")
    local = env.git("rev-parse", "main")
    _teammate_push(env)
    result = _sync_cli(env, env.repo)
    assert result.returncode == 0, result.stderr
    assert (
        result.stdout.strip()
        == f"{REPO}: not synced, main has 1 commit origin/main lacks"
    ), repr(result.stdout)
    assert env.git("rev-parse", "main") == local


@with_env
def test_sync_refuses_dirty_file_in_the_way(env):
    # AC5
    head = _on_main(env)
    readme = os.path.join(env.repo, "README.md")
    _write(readme, "my local edit\n")
    _teammate_push(env, files={"README.md": "teammate edit\n"})
    result = _sync_cli(env, env.repo)
    assert result.returncode == 0, result.stderr
    assert result.stdout.strip() == (
        f"{REPO}: not synced, uncommitted changes in the way (README.md)"
    ), repr(result.stdout)
    assert env.git("rev-parse", "HEAD") == head
    assert _read(readme) == "my local edit\n"


@with_env
def test_sync_fast_forwards_past_dirty_file_not_in_the_way(env):
    # AC6
    _on_main(env)
    notes = os.path.join(env.repo, "notes.txt")
    _write(notes, "notes\n")
    env.git("add", "notes.txt")
    env.git("commit", "-m", "notes")
    env.git("push", "origin", "main")
    _write(notes, "my local notes\n")
    teammate = _teammate_push(env, files={"README.md": "teammate edit\n"})
    result = _sync_cli(env, env.repo)
    assert result.returncode == 0, result.stderr
    short = env.git("rev-parse", "--short", "origin/main")
    assert result.stdout.strip() == f"{REPO}: fast-forwarded 1 commit to {short}", repr(
        result.stdout
    )
    assert env.git("rev-parse", "HEAD") == teammate
    assert _read(notes) == "my local notes\n"
    assert _read(os.path.join(env.repo, "README.md")) == "teammate edit\n"


@with_env
def test_sync_reports_unreachable_remote(env):
    # AC7
    head = _on_main(env)
    env.git("remote", "set-url", "origin", os.path.join(env.tmp, "missing.git"))
    result = _sync_cli(env, env.repo)
    assert result.returncode == 0, result.stderr
    line = result.stdout.strip()
    assert line.startswith(f"{REPO}: not synced, fetch failed (") and line.endswith(
        ")"
    ), repr(line)
    assert env.git("rev-parse", "HEAD") == head


@with_env
def test_sync_cuts_off_hanging_remote(env):
    # AC8
    sync_main = _sync_module()
    _on_main(env)
    env.git("remote", "set-url", "origin", "ssh://example.invalid/repo.git")
    # "#" comments out the host and command git appends, so ssh "connects" and then hangs.
    saved = os.environ.get("GIT_SSH_COMMAND")
    os.environ["GIT_SSH_COMMAND"] = "sleep 30 #"
    try:
        start = time.monotonic()
        line = sync_main.sync_main_checkout(env.repo, timeout=1)
        elapsed = time.monotonic() - start
    finally:
        if saved is None:
            del os.environ["GIT_SSH_COMMAND"]
        else:
            os.environ["GIT_SSH_COMMAND"] = saved
    assert elapsed < 5, f"took {elapsed:.1f} s"
    assert "fetch failed (timed out after 1 s)" in line, repr(line)
    assert line == f"{REPO}: not synced, fetch failed (timed out after 1 s)", repr(line)


@with_env
def test_sync_fetch_only_moves_origin_not_main(env):
    # AC9
    head = _on_main(env)
    teammate = _teammate_push(env)
    result = _sync_cli(env, "--fetch-only", env.repo)
    assert result.returncode == 0, result.stderr
    assert result.stdout.strip() == f"{REPO}: fetched", repr(result.stdout)
    assert env.git("rev-parse", "origin/main") == teammate
    assert env.git("rev-parse", "main") == head
    assert env.git("rev-parse", "HEAD") == head


@with_env
def test_sync_leaves_wave_worktree_untouched(env):
    # AC10
    _on_main(env)
    made = subprocess.run(
        [*_script_argv(WORKTREE_SH), env.repo, "wave-14-y"],
        env=env.env,
        check=False,
        capture_output=True,
        encoding="utf-8",
    )
    assert made.returncode == 0, made.stderr
    tree = made.stdout.strip().splitlines()[-1]
    tree_head = env.git("rev-parse", "HEAD", cwd=tree)
    tree_readme = os.path.join(tree, "README.md")
    _write(tree_readme, "wave edit\n")
    teammate = _teammate_push(env)
    # Called with the worktree's path: the script resolves the main checkout itself.
    result = _sync_cli(env, tree)
    assert result.returncode == 0, result.stderr
    short = env.git("rev-parse", "--short", "origin/main")
    assert result.stdout.strip() == f"{REPO}: fast-forwarded 1 commit to {short}", repr(
        result.stdout
    )
    assert env.git("rev-parse", "HEAD") == teammate
    assert env.git("rev-parse", "HEAD", cwd=tree) == tree_head
    assert env.git("branch", "--show-current", cwd=tree) == "wave-14-y"
    assert _read(tree_readme) == "wave edit\n"


@with_env
def test_session_start_syncs_active_repos_and_reports(env):
    # AC11
    _write_active_row(env, [REPO, "agents"])
    _on_main(env)
    teammate = _teammate_push(env)
    result = _sync_hook(env)
    assert result.returncode == 0, result.stderr
    assert result.stdout.strip(), (
        f"the sync hook printed nothing; stderr: {result.stderr}"
    )
    context = json.loads(result.stdout)["hookSpecificOutput"]["additionalContext"]
    assert context.startswith(SYNC_HEADER), repr(context)
    assert env.git("rev-parse", "HEAD") == teammate
    short = env.git("rev-parse", "--short", "origin/main")
    assert f"{REPO}: fast-forwarded 1 commit to {short}" in context, repr(context)


@with_env
def test_session_start_silent_when_all_up_to_date(env):
    # AC12
    _write_active_row(env, [REPO, "agents"])
    _on_main(env)
    result = _sync_hook(env)
    assert result.returncode == 0, result.stderr
    assert result.stdout == "", repr(result.stdout)


@with_env
def test_statusline_shows_main_behind_until_synced(env):
    # AC13
    _write_active_row(env, [REPO, "agents"])
    _on_main(env)
    _teammate_push(env, commits=2)
    env.git("fetch", "origin")
    assert not os.path.exists(env.board)
    shown = _statusline(env, {})
    assert shown == f"main behind: {REPO} 2", repr(shown)
    synced = _sync_cli(env, env.repo)
    assert synced.returncode == 0, synced.stderr
    silent = _statusline(env, {})
    assert silent == "", repr(silent)


# --------------------------------------------------------------------------- entry content

NO_CLOSING = b"---\nkind: notice\ntext: never closed\n"
NOT_UTF8 = b"\xff\xfe"


def _file_broken_board(env, content):
    """Repo_X: a good notice and broken.md holding CONTENT; Repo_Y: a good notice."""
    for repo, name in ((REPO, "good-x"), (OTHER_REPO, "good-y")):
        filed = env.board_cli(
            "file", "notice", name, "--repo", repo, f"text=good notice {repo}"
        )
        assert filed.returncode == 0, filed.stderr
    with open(os.path.join(env.board, REPO, "broken.md"), "wb") as handle:
        handle.write(content)


def _unreadable_line(stderr, ref):
    """The stderr line naming REF as unreadable; fails when there is none."""
    prefix = f"board.py: unreadable {ref}: "
    lines = [line for line in stderr.splitlines() if line.startswith(prefix)]
    assert len(lines) == 1, f"no single unreadable line for {ref} in:\n{stderr}"
    return lines[0][len(prefix) :]


def _assert_lists_around_broken(env, reason_part):
    for command in (("inbox",), ("list",)):
        result = env.board_cli(*command)
        for ref in (f"{REPO}/good-x", f"{OTHER_REPO}/good-y"):
            assert ref in result.stdout, (command, result.stdout, result.stderr)
        assert "Traceback" not in result.stderr, (command, result.stderr)
        reason = _unreadable_line(result.stderr, f"{REPO}/broken")
        assert reason_part in reason, (command, reason)
        assert result.returncode == 1, (command, result.returncode)


@with_env
def test_hash_in_value_survives_filing(env):
    # AC1
    filed = env.board_cli("file", "request", "r", "--repo", REPO, "need=fix #42 soon")
    assert filed.returncode == 0, filed.stderr
    shown = env.board_cli("show", f"{REPO}/r").stdout
    assert "need: fix #42 soon" in shown.splitlines(), shown
    listed = env.board_cli("inbox", "--repo", REPO).stdout.splitlines()
    assert len(listed) == 1 and listed[0].endswith("fix #42 soon"), listed


@with_env
def test_brackets_in_value_stay_text(env):
    # AC2
    env.board_cli("file", "notice", "n", "--repo", REPO, "text=[a, b]")
    env.board_cli(
        "file", "plan", "p", "--repo", REPO, "status=ready", "holds=[a, b]"
    )  # fmt: skip
    listed = env.board_cli("inbox", "--repo", REPO).stdout.splitlines()
    assert len(listed) == 1 and "[a, b]" in listed[0], listed
    shown = env.board_cli("show", f"{REPO}/p").stdout
    assert "holds: [a, b]" in shown.splitlines(), shown


@with_env
def test_line_break_in_value_refused(env):
    # AC3
    message = "value of text contains a line break"
    filed = env.board_cli("file", "notice", "n", "--repo", REPO, "text=one\ntwo")
    assert filed.returncode == 1, (filed.returncode, filed.stderr)
    assert message in filed.stderr and "--body-file" in filed.stderr, filed.stderr
    assert not os.path.exists(os.path.join(env.board, REPO, "n.md"))
    good = env.board_cli("file", "notice", "good", "--repo", REPO, "text=fine")
    assert good.returncode == 0, good.stderr
    path = os.path.join(env.board, REPO, "good.md")
    with open(path, "rb") as handle:
        before = handle.read()
    changed = env.board_cli("set", f"{REPO}/good", "text=one\ntwo")
    assert changed.returncode == 1, (changed.returncode, changed.stderr)
    assert message in changed.stderr and "--body-file" in changed.stderr, changed.stderr
    with open(path, "rb") as handle:
        assert handle.read() == before


@with_env
def test_list_and_inbox_name_entry_without_closing_marker(env):
    # AC4
    _file_broken_board(env, NO_CLOSING)
    _assert_lists_around_broken(env, "closing '---'")


@with_env
def test_list_and_inbox_name_non_utf8_entry(env):
    # AC5
    _file_broken_board(env, NOT_UTF8)
    _assert_lists_around_broken(env, "not UTF-8")


@with_env
def test_statusline_keeps_parts_and_names_unreadable_entry(env):
    # AC6
    _file_broken_board(env, NO_CLOSING)
    env.board_cli("file", "plan", "pb", "--repo", OTHER_REPO, "status=blocked")
    parts = _statusline(env, {}).split("  |  ")
    assert f"⚠ 1 blocked: {OTHER_REPO}/pb" in parts, parts
    assert f"inbox: {REPO} 1, {OTHER_REPO} 1" in parts, parts
    assert f"⚠ board unreadable: {REPO}/broken" in parts, parts


@with_env
def test_inject_names_unreadable_entry_in_its_repo_block(env):
    # AC7
    _file_broken_board(env, NO_CLOSING)
    context = _inject_context(env, env.tmp)
    blocks = {
        block.splitlines()[0]: block.splitlines()[1:] for block in context.split("\n\n")
    }
    own = blocks.get(f"Coordination board for {REPO}:")
    other = blocks.get(f"Coordination board for {OTHER_REPO}:")
    assert own is not None and other is not None, context
    assert any(line.startswith(f"{REPO}/good-x  ") for line in own), context
    assert any(line.startswith(f"{OTHER_REPO}/good-y  ") for line in other), context
    prefix = f"unreadable: {REPO}/broken: "
    named = [line for line in own if line.startswith(prefix)]
    assert len(named) == 1 and len(named[0]) > len(prefix), context
    assert not any(line.startswith("unreadable:") for line in other), context


@with_env
def test_guard_blocks_on_unreadable_entry_in_own_repo_only(env):
    # AC8
    _file_broken_board(env, NO_CLOSING)
    blocked = env.guard("git push origin HEAD:main")
    assert blocked.returncode == 2, (blocked.returncode, blocked.stderr)
    assert "broken.md" in blocked.stderr, blocked.stderr
    assert f"board.py rm {REPO}/broken" in blocked.stderr, blocked.stderr
    os.replace(
        os.path.join(env.board, REPO, "broken.md"),
        os.path.join(env.board, OTHER_REPO, "broken.md"),
    )
    assert os.path.isdir(os.path.join(env.board, REPO))
    allowed = env.guard("git push origin HEAD:main")
    assert allowed.returncode == 0, (allowed.returncode, allowed.stderr)


@with_env
def test_watch_for_work_reports_non_utf8_entry_once(env):
    # AC9
    _watch_baseline(env)
    with open(os.path.join(env.board, REPO, "broken.md"), "wb") as handle:
        handle.write(NOT_UTF8)
    lines = _watch_once(env)
    assert len(lines) == 1, lines
    assert lines[0].startswith("board: unreadable ") and "broken" in lines[0], lines
    assert _watch_once(env) == []


@with_env
def test_watch_hook_reports_non_utf8_entry(env):
    # AC10
    os.makedirs(os.path.join(env.board, REPO))
    first = env.watch()
    assert first.returncode == 0 and first.stdout == "", first.stderr
    with open(os.path.join(env.board, REPO, "broken.md"), "wb") as handle:
        handle.write(NOT_UTF8)
    changed = env.watch()
    assert changed.returncode == 0, changed.stderr
    assert changed.stdout.strip(), f"the watch hook printed nothing: {changed.stderr}"
    context = json.loads(changed.stdout)["hookSpecificOutput"]["additionalContext"]
    assert f"added: {REPO}/broken" in context.splitlines(), context


# --------------------------------------------------------------------------- Windows


def _native_temp_dir():
    """A fresh temp folder as a native path with its real spelling (no 8.3 short names)."""
    return os.path.realpath(tempfile.mkdtemp(prefix="win-test-"))


def test_keep_dir_allows_return_to_start_folder_in_git_bash_spelling():
    # AC1
    if os.name != "nt":
        print(
            "skip test_keep_dir_allows_return_to_start_folder_in_git_bash_spelling: Windows only"
        )
        return
    start = _native_temp_dir()
    try:
        lower_drive = start[0].lower() + start[1:]
        result = _keep_dir(
            f"cd {_msys_path(start)} && ls", cwd=lower_drive, project=start
        )
        assert result.returncode == 0, result.stderr
    finally:
        shutil.rmtree(start, ignore_errors=True)


def test_keep_dir_resolves_git_bash_spelling_of_repo_and_worktree():
    # AC2
    if os.name != "nt":
        print(
            "skip test_keep_dir_resolves_git_bash_spelling_of_repo_and_worktree: Windows only"
        )
        return
    start = _native_temp_dir()
    try:
        repo = os.path.join(start, "Repo")
        worktree = os.path.join(repo, ".claude", "worktrees", "wave-1-x")
        os.makedirs(worktree)
        cwd = start[0].lower() + start[1:]
        blocked = _keep_dir(f"cd {_msys_path(repo)}", cwd=cwd, project=start)
        assert blocked.returncode == 2, blocked.stderr
        said = blocked.stderr.replace("\\", "/").lower()
        assert repo.replace("\\", "/").lower() in said, blocked.stderr
        assert "/c/" not in said and _msys_path(repo).lower() not in said, (
            blocked.stderr
        )
        allowed = _keep_dir(f"cd {_msys_path(worktree)}", cwd=cwd, project=start)
        assert allowed.returncode == 0, allowed.stderr
    finally:
        shutil.rmtree(start, ignore_errors=True)


@with_env
def test_merge_hold_sees_repo_in_git_bash_spelling(env):
    # AC3
    if os.name != "nt":
        print("skip test_merge_hold_sees_repo_in_git_bash_spelling: Windows only")
        return
    filed = env.board_cli(
        "file", "hold", "wave-12-after-11", "--repo", REPO,
        f"waiting={REPO} / wave-12", f"on={REPO} / wave-11",
        "condition=wave 11 merged", "blocks=merge", "status=open",
        "expires=2099-01-01",
    )  # fmt: skip
    assert filed.returncode == 0, filed.stderr
    # The control writes the native path with forward slashes: unquoted backslashes are escapes
    # in bash, so a command an agent runs never spells a Windows path with them.
    native_repo = os.path.realpath(env.repo).replace("\\", "/")
    native = env.guard(f"git -C {native_repo} push origin HEAD:main", cwd=env.tmp)
    assert native.returncode == 2, ("native path not blocked", native.stderr)
    assert "wave-12-after-11.md" in native.stderr, native.stderr
    msys = _msys_path(os.path.realpath(env.repo))
    result = env.guard(f"git -C {msys} push origin HEAD:main", cwd=env.tmp)
    assert result.returncode == 2, (msys, result.returncode, result.stderr)
    assert "wave-12-after-11.md" in result.stderr, result.stderr


def test_to_native_path_converts_git_bash_drive_paths():
    # AC4
    to_native = _shell_command().to_native_path
    inputs = ["/c/Users/x", "/D/data", "/c", "/tmp/x", "/usr/bin", "C:\\x", "rel/x"]
    if os.name == "nt":
        expected = [
            "C:/Users/x",
            "D:/data",
            "C:/",
            "/tmp/x",
            "/usr/bin",
            "C:\\x",
            "rel/x",
        ]
    else:
        expected = list(inputs)
    got = [to_native(path) for path in inputs]
    assert got == expected, list(zip(inputs, got, expected))


def test_scripts_run_as_is_from_bash():
    # AC5
    bash = _shell_command().git_bash()
    for script in (SYNC_MAIN, BOARD):
        result = subprocess.run(
            [bash, "-c", '"$0" --help', script],
            check=False,
            capture_output=True,
            encoding="utf-8",
        )
        name = os.path.basename(script)
        assert result.returncode == 0, (name, result.returncode, result.stderr)
        assert "usage" in result.stdout.lower(), (name, result.stdout)


def _remove_shell_tmp_file(name):
    try:
        path = os.path.join(_shell_tmp_dir(), name)
    except AttributeError:
        subprocess.run(
            [_shell_command().git_bash(), "-c", 'rm -f "/tmp/$0"', name], check=False
        )
        return
    if os.path.exists(path):
        os.unlink(path)


@with_env
def test_statusline_shows_phase_written_by_bash(env):
    # AC6
    name = f"claude-wave-phase-{env.session}"
    try:
        written = subprocess.run(
            [
                _shell_command().git_bash(),
                "-c",
                'echo "wave-10-x — Implement" > "/tmp/$0"',
                name,
            ],
            check=False,
            capture_output=True,
            encoding="utf-8",
        )
        assert written.returncode == 0, written.stderr
        shown = _statusline(env, {"session_id": env.session})
        assert "wave-10-x — Implement" in shown, repr(shown)
    finally:
        _remove_shell_tmp_file(name)


def _env_without_utf8_mode(env_dict):
    """ENV_DICT without the variables that make a child Python read and write UTF-8 regardless of
    the code page, so a script is tested as it runs from a shell that sets neither."""
    return {
        key: value
        for key, value in env_dict.items()
        if key.upper() not in ("PYTHONUTF8", "PYTHONIOENCODING")
    }


class _EnvVars:
    """Sets and removes os.environ variables for a block, then restores what was there."""

    def __init__(self, **values):
        self.values = values
        self.saved = {}

    def __enter__(self):
        for key, value in self.values.items():
            self.saved[key] = os.environ.get(key)
            if value is None:
                os.environ.pop(key, None)
            else:
                os.environ[key] = value
        return self

    def __exit__(self, *exc):
        for key, value in self.saved.items():
            if value is None:
                os.environ.pop(key, None)
            else:
                os.environ[key] = value


def test_git_bash_found_without_git_usr_bin_on_path():
    # AC1 (wave 16)
    if os.name != "nt":
        print("skip test_git_bash_found_without_git_usr_bin_on_path: Windows only")
        return
    git = shutil.which("git")
    assert git, "no git on PATH"
    git_cmd_dir = os.path.dirname(git)
    exec_path = subprocess.run(
        ["git", "--exec-path"],
        check=True,
        capture_output=True,
        encoding="utf-8",
    ).stdout.strip()
    windows_apps = os.path.join(
        os.environ.get("LOCALAPPDATA", ""), "Microsoft", "WindowsApps"
    )
    reduced_path = os.pathsep.join([git_cmd_dir, windows_apps])
    with _EnvVars(CLAUDE_CODE_GIT_BASH_PATH=None, PATH=reduced_path):
        bash = _shell_command().git_bash()
    assert os.path.isfile(bash), bash
    assert os.path.basename(bash).lower() == "bash.exe", bash
    bin_dir = os.path.dirname(os.path.abspath(bash))
    assert os.path.basename(bin_dir).lower() == "bin", bash
    root = os.path.normcase(os.path.realpath(os.path.dirname(bin_dir)))
    native_exec = os.path.normcase(os.path.realpath(exec_path))
    assert native_exec.startswith(root + os.sep), (bash, exec_path)
    lowered = bash.lower()
    assert "windowsapps" not in lowered and "system32" not in lowered, bash


def test_git_bash_honours_claude_code_git_bash_path():
    # AC2 (wave 16)
    if os.name != "nt":
        print("skip test_git_bash_honours_claude_code_git_bash_path: Windows only")
        return
    folder = tempfile.mkdtemp(prefix="git-bash-test-")
    try:
        existing = os.path.join(folder, "bash.exe")
        with open(existing, "w", encoding="utf-8") as handle:
            handle.write("")
        with _EnvVars(CLAUDE_CODE_GIT_BASH_PATH=existing):
            assert _shell_command().git_bash() == existing
        missing = os.path.join(folder, "missing", "bash.exe")
        with _EnvVars(CLAUDE_CODE_GIT_BASH_PATH=missing):
            try:
                got = _shell_command().git_bash()
            except RuntimeError as exc:
                message = str(exc)
            else:
                raise AssertionError(f"no RuntimeError for a missing path, got {got!r}")
        assert "CLAUDE_CODE_GIT_BASH_PATH" in message, message
        assert missing in message, message
    finally:
        shutil.rmtree(folder, ignore_errors=True)


@with_env
def test_statusline_shows_utf8_phase_without_utf8_mode(env):
    # AC3 (wave 16)
    env.board_cli("file", "plan", "p1", "--repo", REPO, "status=blocked")
    phase_file = os.path.join(_shell_tmp_dir(), f"claude-wave-phase-{env.session}")
    with open(phase_file, "w", encoding="utf-8") as handle:
        handle.write("wave-15 — Implement\n")
    try:
        result = subprocess.run(
            _script_argv(os.path.join(HERE, "..", "statusline.py")),
            input=json.dumps({"session_id": env.session}),
            env=_env_without_utf8_mode(env.env),
            check=False,
            capture_output=True,
            encoding="utf-8",
        )
    finally:
        os.unlink(phase_file)
    shown = result.stdout.strip()
    assert shown == f"wave-15 — Implement  |  ⚠ 1 blocked: {REPO}/p1", (
        repr(shown),
        result.stderr,
    )


@with_env
def test_board_show_prints_utf8_body_without_utf8_mode(env):
    # AC4 (wave 16)
    body = os.path.join(env.tmp, "body.txt")
    with open(body, "w", encoding="utf-8") as handle:
        handle.write("Plan — with ⚠ in Łódź\n")
    filed = env.board_cli(
        "file", "plan", "p-utf8", "--repo", REPO, "--body-file", body, "status=ready"
    )
    assert filed.returncode == 0, filed.stderr
    result = subprocess.run(
        [sys.executable, BOARD, "show", f"{REPO}/p-utf8"],
        env=_env_without_utf8_mode(env.env),
        check=False,
        capture_output=True,
        encoding="utf-8",
    )
    assert result.returncode == 0, result.stderr
    assert "Plan — with ⚠ in Łódź" in result.stdout, repr(result.stdout)


def test_reinject_instructions_keeps_utf8_without_utf8_mode():
    # AC5 (wave 16)
    result = subprocess.run(
        _script_argv(os.path.join(HOOKS, "reinject-instructions.py")),
        input=json.dumps({"hook_event_name": "SessionStart"}),
        env=_env_without_utf8_mode(os.environ),
        check=False,
        capture_output=True,
        encoding="utf-8",
    )
    assert result.returncode == 0, result.stderr
    output = json.loads(result.stdout)
    text = output.get("systemMessage") or output["hookSpecificOutput"].get(
        "additionalContext", ""
    )
    assert "Claude Code — Working Instructions" in text, text[:200]


def main():
    tests = [(n, f) for n, f in sorted(globals().items()) if n.startswith("test_")]
    failed = 0
    for name, func in tests:
        try:
            func()
            print(f"ok    {name}")
        except Exception as exc:  # noqa: BLE001
            failed += 1
            print(f"FAIL  {name}: {type(exc).__name__}: {exc}")
    print(f"{len(tests) - failed}/{len(tests)} passed")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
