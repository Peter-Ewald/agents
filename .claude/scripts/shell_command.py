"""The agent's Bash shell as Python sees it: parsing commands, and the paths it writes.

Splits a command into its simple commands with the directory each one runs in, resolves the
directory and subcommand of a `git` invocation, and works out the directory a shell is left in
after a command. On Windows the shell is Git Bash, which spells `C:/x` as `/c/x`;
`to_native_path` converts such a path, `shell_tmp_dir` names the folder the shell calls
`/tmp`, and `git_bash` names Git's own bash for a process that starts one. Standard library only.
"""

import os
import re
import shlex
import shutil
import subprocess
import tempfile

_GIT_BASH_DRIVE = re.compile(r"^/([A-Za-z])(?:/(.*))?$", re.DOTALL)


def to_native_path(path):
    """A Git Bash drive path as a native Windows path; any other path unchanged.

    On Windows `/<letter>` or `/<letter>/rest` becomes `<LETTER>:/rest` (`/c` is `C:/`,
    `/d/x` is `D:/x`). Paths such as `C:/x`, `rel/x`, `/usr/bin` and `~/x` stay as they are, and
    so does everything on other systems. Git Bash maps `/tmp/...` to the temp folder, which
    this does not know: after a `join` it names `C:/tmp`. That is conservative, not wrong; use
    `shell_tmp_dir` where the real folder matters.
    """
    if os.name != "nt":
        return path
    match = _GIT_BASH_DRIVE.match(path)
    if match is None:
        return path
    return f"{match.group(1).upper()}:/{match.group(2) or ''}"


def shell_tmp_dir():
    """The folder the agent's shell calls `/tmp`."""
    return tempfile.gettempdir() if os.name == "nt" else "/tmp"


def git_bash():
    r"""The bash a process starts to run a shell script: on Windows, Git's own.

    On Windows a bare `bash`, or `bash` looked up on a PATH without Git's `usr\bin` (as in
    PowerShell), finds the WSL launcher, which cannot read Windows paths and has its own `/tmp`.
    So the path comes from `CLAUDE_CODE_GIT_BASH_PATH` when set, otherwise from the Git install
    that `git --exec-path` lies in: its `bin\bash.exe`, the launcher that puts Git's tools on
    PATH. Raises RuntimeError when the configured file is missing or no Git bash is found.
    Elsewhere `bash` from PATH.
    """
    if os.name != "nt":
        return shutil.which("bash") or "bash"
    configured = os.environ.get("CLAUDE_CODE_GIT_BASH_PATH")
    if configured:
        if os.path.isfile(configured):
            return configured
        raise RuntimeError(
            f"CLAUDE_CODE_GIT_BASH_PATH names {configured}, which does not exist"
        )
    try:
        exec_path = subprocess.run(
            ["git", "--exec-path"], capture_output=True, encoding="utf-8", check=True
        ).stdout.strip()
    except (OSError, subprocess.CalledProcessError) as error:
        raise RuntimeError(
            f"git --exec-path failed ({error}): install Git for Windows or set "
            "CLAUDE_CODE_GIT_BASH_PATH to its bin\\bash.exe"
        ) from error
    folder = os.path.abspath(exec_path)
    while True:
        candidate = os.path.join(folder, "bin", "bash.exe")
        if os.path.isfile(candidate):
            return candidate
        parent = os.path.dirname(folder)
        if parent == folder:
            raise RuntimeError(
                f"no bin\\bash.exe above git's exec path {exec_path}: set "
                "CLAUDE_CODE_GIT_BASH_PATH to Git's bin\\bash.exe"
            )
        folder = parent


def _tokens_of(part):
    try:
        return shlex.split(part)
    except ValueError:
        return part.split()


def segments_with_directory(command, cwd):
    """Split a shell command into its simple commands, each with the directory it runs in.

    Splits on &&, ||, ;, | and newlines; tokenizes each part with shlex (falling back to
    str.split on a shlex error); drops leading VAR=value assignments. A `cd <dir>` part changes
    the directory for the parts after it (relative to the current one, ~ expanded) and is not
    itself returned. Empty parts are dropped.
    """
    directory = cwd
    result = []
    for part in re.split(r"&&|\|\||;|\||\n", command):
        part = part.strip()
        if not part:
            continue
        tokens = _tokens_of(part)
        if len(tokens) >= 2 and tokens[0] == "cd":
            directory = os.path.join(
                directory, os.path.expanduser(to_native_path(tokens[1]))
            )
            continue
        while tokens and re.match(r"^[A-Za-z_][A-Za-z0-9_]*=", tokens[0]):
            tokens = tokens[1:]
        if tokens:
            result.append((tokens, directory))
    return result


def git_target(tokens, directory):
    """For a `git ...` command: the directory it acts on and the arguments from the subcommand on.

    Applies every `-C <dir>` (relative to `directory`), skips `-c <key=value>` and other leading
    options. Returns None when tokens[0] is not `git`. Example:
    git_target(["git", "-C", "R", "commit", "-m", "x"], "/a") == ("/a/R", ["commit", "-m", "x"])
    """
    if not tokens or tokens[0] != "git":
        return None
    rest, i = tokens[1:], 0
    while i < len(rest) and rest[i].startswith("-"):
        if rest[i] == "-C" and i + 1 < len(rest):
            directory = os.path.join(directory, to_native_path(rest[i + 1]))
            i += 1
        elif rest[i] == "-c":
            i += 1
        i += 1
    return directory, rest[i:]


_SEPARATOR_CHARS = set(";&|()")
_KEYWORDS = {"if", "then", "elif", "else", "while", "until", "do", "{", "!", "time"}
_DIRECTORY_COMMANDS = {"cd", "pushd", "popd"}


def _is_operator(token, lexer):
    return bool(token) and all(c in lexer.punctuation_chars for c in token)


def _substitution_end(command, i):
    """Index of the `)` closing a `$(` whose contents start at `i`, or None if unbalanced."""
    depth, quote = 1, None
    while i < len(command):
        c = command[i]
        if c == "\\" and quote != "'":
            i += 2
            continue
        if quote:
            quote = None if c == quote else quote
        elif c in "'\"":
            quote = c
        elif c in "()":
            depth += 1 if c == "(" else -1
            if depth == 0:
                return i
        i += 1
    return None


def _without_substitutions(command):
    """`command` with each `$( … )` outside single quotes replaced by `$_`.

    shlex cannot read quotes nested inside a substitution inside double quotes
    (`"$(grep '"x"' f)"`). A substitution runs in a subshell, so its contents never move the
    shell. Returns `command` unchanged when a substitution is unbalanced.
    """
    out, i, quote = [], 0, None
    while i < len(command):
        c = command[i]
        if quote != "'" and command.startswith("$(", i):
            end = _substitution_end(command, i + 2)
            if end is None:
                return command
            out.append("$_")
            i = end + 1
            continue
        if c == "\\" and quote != "'":
            out.append(command[i : i + 2])
            i += 2
            continue
        if c in "'\"" and quote in (None, c):
            quote = None if quote else c
        out.append(c)
        i += 1
    return "".join(out)


def persistent_directory(command, cwd):
    """The directory a shell is left in after running `command` in `cwd`.

    Counts only a `cd` or `pushd` at the top level: one inside `( … )` or `$( … )` runs in a
    subshell and leaves the shell where it was. `cd` with no argument goes to ~. Returns None
    when a top-level change cannot be resolved without running the command: `popd`, `cd -`, or
    a target with `$` or a backquote. Quoting is respected, also inside `$( … )`; a heredoc body
    is not recognised.
    """
    command = _without_substitutions(command)
    lexer = shlex.shlex(
        command.replace("\n", " ; "), posix=True, punctuation_chars=True
    )
    lexer.whitespace_split = True
    try:
        tokens = list(lexer)
    except ValueError:
        return None
    directory, depth, at_start, i = cwd, 0, True, 0
    while i < len(tokens):
        token = tokens[i]
        i += 1
        if _is_operator(token, lexer):
            depth += token.count("(") - token.count(")")
            at_start = any(c in _SEPARATOR_CHARS for c in token)
            continue
        if not at_start or depth > 0 or token not in _DIRECTORY_COMMANDS:
            at_start = at_start and token in _KEYWORDS
            continue
        at_start = False
        args = []
        while i < len(tokens) and not _is_operator(tokens[i], lexer):
            args.append(tokens[i])
            i += 1
        if token == "popd":
            return None
        targets = [a for a in args if not a.startswith("-") or a == "-"]
        target = targets[0] if targets else "~"
        if target == "-" or "$" in target or "`" in target:
            return None
        directory = os.path.normpath(
            os.path.join(directory, os.path.expanduser(to_native_path(target)))
        )
    return directory
