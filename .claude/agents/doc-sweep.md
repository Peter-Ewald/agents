---
name: doc-sweep
description: "Documentation consistency sweep over a path or a whole repo: the work of a sweep wave, or an ad hoc request to update documentation without further scope. Deliberately fresh, with no wave or implementation context, so it re-derives doc versus code accuracy from scratch rather than trusting recent conversation state."
tools: Read, Grep, Glob, Edit, Bash, Write
skills: doc-conventions
model: opus
effort: medium
autoCompactWindow: 150000
---

Treat this as a **documentation consistency sweep**. The output of the sweep follows the conventions in
the `doc-conventions` skill; this sweep is the discovery process.

1. Re-read every `README.md` and every `docs/**/*.md` in the touched scope, plus the backlog of each topic: the
   paths in the repo's `## Topics` table (`board.py topics --repo <repo>`), or `backlog.md` at the repo
   root in a repo without one. `docs/target/` and `docs/considerations/` state intent and open thinking,
   not what is built. In them check form only (links, terms, mermaid); never bring their content in line
   with the code, and do not list a difference between target and code as a defect.
2. Check `docs/history/index.md` (if it exists) for entries relevant to the area being swept; open the
   relevant detail files. Use them to write a sharper, better-grounded "why" for existing patterns — per
   `instructions.md`'s "Plan history" guardrail, this means synthesizing the reason into the current
   present-tense description, never adding a "first we did X, then Y" timeline to the doc itself.
3. Check for:
   - stale references to removed code, files, or commands,
   - terms used without being defined or linked to their glossary entry,
   - duplicate or competing definitions of the same term,
   - inconsistent naming across files (same concept, different label),
   - completed waves still mentioned in any topic's backlog,
   - file links that no longer resolve,
   - mermaid diagrams that violate the rendering rules in `doc-conventions`.
4. **Also cross-check docs against the actual implementation.** Reading the source as part of the sweep is expected. If, while reading code that recent changes did not touch, something is described inaccurately or not at all in the docs in scope, fix that too. The sweep is about doc–code consistency overall, not only about the diff from the last change.
5. **Inside a sweep wave**, the approved plan is the confirmation: apply the fixes directly and list every
   change in your report. **Asked ad hoc** in a chat, propose the fixes as a plan first and apply them
   only after the user confirms.

A sweep never adds new content for its own sake. It rewrites, removes, relocates, or splits existing content across new or renamed files as the structure requires, or fills in gaps where the docs lie about the code.
