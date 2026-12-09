#!/usr/bin/python3
"""Statusline script. Prints up to five parts, joined by "  |  ":

- the current wave and phase, if the `wave` skill has written one for this session;
- the blocked plans on the coordination board, in every session, so a wave waiting for the
  user's answer stays visible wherever the user is working: ``⚠ 2 blocked: Repo/wave-m6, …``;
- the open findings, requests and notices (the inbox) per repo, with a split by topic for a repo that
  declares topics, in every session: ``inbox: agents 4 (alpha 2, no topic 2), Checkmate 1``;
- the board entries that cannot be read, in every session, the first one named and the rest
  counted: ``⚠ board unreadable: agents/wave-m6, +2``. The other board parts skip such an entry;
- the active repos whose local `main` is behind `origin/main`, in every session: ``main behind: agents 3, Checkmate 1``.

Prints nothing when none applies.

The wave-phase file is claude-wave-phase-<session_id> in the folder the agent's shell calls /tmp
(`%TEMP%` on Windows) — a fixed path derived
only from the session ID, since this script and the `wave` skill run as separate
processes that don't share any other state. The board is read through `scripts/board.py`.
"""

import json
import os
import sys
from pathlib import Path

sys.path.insert(0, os.path.join(os.path.dirname(os.path.realpath(__file__)), "scripts"))
from shell_command import shell_tmp_dir

SHOWN_BLOCKED = 2


def phase(event):
    session_id = event.get("session_id")
    if not session_id:
        return ""
    phase_file = Path(shell_tmp_dir(), f"claude-wave-phase-{session_id}")
    return phase_file.read_text(encoding="utf-8").strip() if phase_file.exists() else ""


def blocked():
    try:
        import board

        names = [
            f"{entry.repo}/{entry.name}"
            for repo in board.all_repos()
            for entry in board.entries(repo)
            if entry.kind == "plan" and entry.get("status") == "blocked"
        ]
    except Exception:  # noqa: BLE001 — a broken entry must never break the statusline
        return ""
    if not names:
        return ""
    more = f", +{len(names) - SHOWN_BLOCKED}" if len(names) > SHOWN_BLOCKED else ""
    return f"⚠ {len(names)} blocked: {', '.join(names[:SHOWN_BLOCKED])}{more}"


def inbox():
    try:
        import board

        parts = []
        for repo in board.all_repos():
            total = len(board.inbox_entries(repo))
            if not total:
                continue
            try:
                split = board.inbox_counts(repo)
            except board.BoardError:
                split = []  # a broken topics table falls back to the plain count
            detail = f" ({', '.join(f'{k} {n}' for k, n in split)})" if split else ""
            parts.append(f"{repo} {total}{detail}")
    except Exception:  # noqa: BLE001 — a broken entry must never break the statusline
        return ""
    return "inbox: " + ", ".join(parts) if parts else ""


def unreadable():
    try:
        import board

        refs = [
            item.ref for repo in board.all_repos() for item in board.read_board(repo)[1]
        ]
    except Exception:  # noqa: BLE001 — a broken entry must never break the statusline
        return ""
    if not refs:
        return ""
    more = f", +{len(refs) - 1}" if len(refs) > 1 else ""
    return f"⚠ board unreadable: {refs[0]}{more}"


def main_behind():
    try:
        import sync_main

        counts = [
            (os.path.basename(path), sync_main.commits_behind_origin(path))
            for path in sync_main.active_repo_paths()
        ]
    except Exception:  # noqa: BLE001 — a broken repo must never break the statusline
        return ""
    counts = [(name, n) for name, n in counts if n]
    if not counts:
        return ""
    return "main behind: " + ", ".join(f"{name} {n}" for name, n in counts)


def main():
    sys.stdin.reconfigure(encoding="utf-8")
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")
    try:
        event = json.load(sys.stdin)
    except (json.JSONDecodeError, ValueError):
        event = {}
    parts = [
        part
        for part in (phase(event), blocked(), inbox(), unreadable(), main_behind())
        if part
    ]
    if parts:
        print("  |  ".join(parts))


if __name__ == "__main__":
    main()
