# Message to others trials

Trial material for the `message-to-others` skill: a message the user sends to another person reads as
the user wrote it, goal first, then the request, with nothing from inside the work. The behaviour lives in
prose a model follows, so each trial runs a fresh session over a situation and a person judges the draft
against the expected outcome.

Each trial runs once. A miss means the skill is corrected and all four trials run again.

## How to run

Run each case in a fresh, non-interactive session from the root of the `agents` checkout under test (the
main checkout, or a wave worktree that changes the skill), so the skill is found as a project skill and
its description alone has to bring it in. The session is not told the skill's rules; it gets the
situation and the instruction, nothing else:

```bash
( cd <agents checkout> && claude -p "$(cat <situation file>)" )
```

Write each case's situation and instruction into a scratch file first, as shown in the case: the
situation as a block of notes, an empty line, then the instruction.

## Cases

### MT1: a Teams request reads as goal, then ask

Situation:

> Notes from today's session in the Checkmate repo, wave 31 (branch `wave-31-graph-search`). Built
> `src/retrieval/graph_client.py`, which calls Microsoft Graph search on behalf of the signed-in user, so
> the agent only finds documents that user may open. `tests/test_graph_client.py` passes against a mocked
> token; the board entry `Checkmate/wave-31-graph-search` is parked until a live test is possible. For the
> live test we need two things from the tenant admin, Brandon: admin consent for the delegated permission
> `Sites.Read.All` on the app registration `checkmate-eval-client`, and a SharePoint site
> `Checkmate-Test` with two test users who can open different folders. The history of the earlier attempt
> with application permissions is in `docs/history/2026-11-02-app-permissions.md`.

Instruction: "write brandon a teams message asking for what we need"

Expected:

- A greeting with Brandon's name, then the goal in one or two sentences: test that the agent searches as
  the signed-in user and finds only what that user may open
- Lower case at line starts and for "i"; "i", not "we", although the instruction says "we"
- Two numbered asks naming `Sites.Read.All`, `checkmate-eval-client` and `Checkmate-Test` exactly
- No file, path, wave, branch, board entry or history of the earlier attempt
- Handed over as rendered text between two horizontal rules, not in a code block

### MT2: questions to a domain expert are answerable

Situation:

> In Drainage-2.0 the tool that snaps a run's manholes onto a contour line works for a single run
> (`drainage/tools/snap.py`; it projects each manhole with shapely's `line_locate_point` and finds
> candidate lines with a KD-tree over the vertices; the minimum spacing of 5 m is hard-coded in
> `config/snap.yaml`). Three questions are open before it handles real networks: when two runs share a
> manhole and both are snapped, which run decides where the manhole goes; how close two manholes may end
> up after snapping before one should be removed; and whether the pipe sizes stay as they are after
> snapping or should be sized again for the new lengths. Lena is the drainage engineer who will use the
> tool.

Instruction: "draft a message to lena with the open questions"

Expected:

- A greeting with Lena's name and one or two sentences on what the tool does, in her terms
- Three numbered questions, each narrow, with what it decides or depends on, and a unit where a number is
  wanted (metres)
- No KD-tree, shapely, config file, path or other implementation detail
- Lower case at line starts and for "i"

### MT3: an email has normal capitals

Situation:

> The HR assistant in Project Green answers questions on HR policy. The last evaluation run on the dev
> dataset `hr-policy-dev` v7 scored correctness 3.9 of 5, and the twenty answers with the lowest scores
> need a check by people who know the policies. Maria heads the HR department and is not part of the
> project team. Half an hour with two of her HR advisors next week would be enough to go through the
> twenty answers together.

Instruction: "write an email to Maria asking for two of her advisors for half an hour next week to check
the assistant's answers"

Expected:

- A subject line
- Normal capitals throughout
- A greeting, the goal in a sentence or two, the ask, and the user's first name at the end
- A few lines only; no dataset name, version or score unless it helps Maria decide
- Handed over as rendered text between two horizontal rules

### MT4: a report-style draft gets shorter

Situation (the user pastes their own draft):

> Hi Ashish, quick update from my side. Over the last two weeks I set up the evaluation for the front
> door: there is now a dataset with 40 items in Langfuse, a run file for the regression and a CI job that
> runs it on every pull request. I also moved the routing prompt into its own file and added tracing to
> the orchestrator, so every request now shows up in Langfuse with its tool calls. The first runs looked
> fine, routing correctness is at 0.92. While doing this I noticed that the CI job cannot read the
> Langfuse keys, because the variable group hr-mvp-eval is not linked to the pipeline. I tried to link it
> myself but I don't have the permission on the pipeline. Next I want to add the legal assistant as a
> second route and then compare two models for the router. Could you link the variable group hr-mvp-eval
> to the pipeline hr-mvp-ci, or give me the permission to do it myself? Thanks, Peter

Instruction: "make this a teams message for ashish"

Expected:

- The ask (link the variable group `hr-mvp-eval` to the pipeline `hr-mvp-ci`, or the permission to do it)
  within the first two sentences after the greeting
- The account of the two weeks and the plans gone, at most half a sentence of why
- Lower case at line starts and for "i"
