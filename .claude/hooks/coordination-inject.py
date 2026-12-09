#!/usr/bin/python3
"""SessionStart hook — injects open coordination board entries into the session.

Inside a repo it injects that repo's board. Outside a repo (for example a window opened on a
folder of repos) it injects every repo's board, one block per repo that has open entries. Silent
when nothing is open. Nothing is deleted: expired notices, expired holds and old locks are
shown as STALE. In a repo that declares topics, an entry with a topic shows `topic=<key>` and,
when the repo has inbox entries, its block ends with `Inbox by topic: alpha 2, no topic 1`
(a broken topics table is named in the block instead). When a shown entry is a finding, request
or notice, a final line points to the inbox rule in instructions.md. An entry that cannot be read is named in its repo's block as
`unreadable: <repo>/<name>: <reason>`, so one broken file never hides the rest. See
`.claude/scripts/board.py` for the board layout.
"""

import json
import os
import sys

sys.path.insert(
    0, os.path.join(os.path.dirname(os.path.realpath(__file__)), "..", "scripts")
)
import board

MAX_CHARS = 10_000
INBOX_POINTER = (
    "Findings, requests and notices are the inbox of a repo or of one of its topics: raise "
    'them per instructions.md § "The inbox of a repo or topic" once the session\'s work '
    "concerns it."
)


def open_entries(repo):
    """Return (open entries, unreadable entries) of the repo."""
    entries, broken = board.read_board(repo)
    shown = [
        e for e in entries if not (e.kind == "hold" and e.get("status") == "satisfied")
    ]
    return shown, broken


def board_block(repo, shown, broken):
    """Return the repo's block of open and unreadable entries, or None if none."""
    if not shown and not broken:
        return None
    lines = [board.format_line(e) for e in shown]
    lines += [f"unreadable: {u.ref}: {u.reason}" for u in broken]
    if any(e.kind in board.INBOX_KINDS for e in shown):
        try:
            counts = board.inbox_counts(repo)
        except board.BoardError as exc:
            lines.append(f"topics: {exc}")
        else:
            if counts:
                lines.append(
                    "Inbox by topic: " + ", ".join(f"{k} {n}" for k, n in counts)
                )
    return f"Coordination board for {repo}:\n" + "\n".join(lines)


def main():
    sys.stdin.reconfigure(encoding="utf-8")
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")
    try:
        event = json.load(sys.stdin)
    except (json.JSONDecodeError, ValueError):
        sys.exit(0)

    cwd = event.get("cwd") or os.getcwd()
    repo = board.repo_name(cwd)
    if repo is None:
        repos = board.all_repos()
    elif os.path.isdir(board.repo_dir(repo)):
        repos = [repo]
    else:
        repos = []
    shown = {name: open_entries(name) for name in repos}
    blocks = [board_block(name, *shown[name]) for name in repos]
    blocks = [block for block in blocks if block is not None]
    if not blocks:
        sys.exit(0)
    has_inbox = any(
        e.kind in board.INBOX_KINDS for entries, _ in shown.values() for e in entries
    )

    text = "\n\n".join(blocks)
    if len(text) > MAX_CHARS:
        text = text[:MAX_CHARS] + "\n... (truncated; run board.py list for the rest)"
    if has_inbox:
        text += "\n\n" + INBOX_POINTER
    print(
        json.dumps(
            {
                "hookSpecificOutput": {
                    "hookEventName": "SessionStart",
                    "additionalContext": text,
                }
            }
        )
    )


if __name__ == "__main__":
    try:
        main()
    except SystemExit:
        raise
    except Exception as exc:  # noqa: BLE001
        print(f"coordination-inject: {exc}", file=sys.stderr)
        sys.exit(0)
