---
name: message-to-others
description: How to write a message the user sends to another person, in the user's own voice. Use
  whenever you write a Teams message, a chat message, an email or a reply that the user will send to
  someone else (a colleague, an admin, another team, a client, a manager), whether you draft it, rewrite
  or shorten the user's own draft, or turn a request, a question or a status into one; also when another
  rule says to offer a draft message. Not for messages to the user, commit messages, pull request
  descriptions or documents.
---

The recipient was in none of the user's conversations and knows none of the files. They need to know
what the user wants to achieve and what the user needs from them, in words they already use. Everything
else stays out.

## Before writing

Answer two questions from the material at hand, and write only what serves them:

1. What should the recipient do or decide?
2. What do they need to know for that, and nothing more?

## Rules

| Rule | How |
|---|---|
| The user's voice | Write as the user, in the first person: "i". Use "we" only when the user's request asks for it; never "we" for the user and the agent |
| Goal, then request | A short greeting with the recipient's name. Within a sentence or two, the goal: what the user wants to achieve, in the recipient's terms. Then the request |
| Only what the recipient needs | No files, paths, branches, waves, board entries, agents, tools or history of the work. Exact names only where the recipient needs them to act: an environment, a permission, an app registration, a pipeline |
| Rewriting the user's draft | The same rules hold for the user's own words: a status update, past work or plans the recipient does not need for the request come out. Name what was left out in one line under Be aware in the answer; it never stays in the draft as a compromise |
| Requests and questions | Numbered when there is more than one. Each can be answered on its own: narrow, with what it decides or depends on, a unit where a number is wanted, and the alternative the user would accept. What the user does themself is said ("i add them myself and tell you when they are ready") |
| Honest about uncertainty | Where the user is not sure, say so: "(i think)", "not sure, but …". Never invent certainty |
| Length follows the ask | A small ask is two or three sentences, and the ask itself opens the message: first what the user needs, then one sentence of why. No account of what led up to it. Scope limits and timing only where they change the answer ("this week", "the first version only reports …") |
| Friendly and plain | Simple words, short sentences, in the recipient's vocabulary. A "thanks!" at the end where it fits |
| Formatting | Short paragraphs. Numbered lists as `1.`, `2.`, with an empty line between items. An explanation under a list item starts on the next line of the same item, never after an empty line: the item's first line ends with a hard break (`\`) and the explanation is indented under it. No headings, no bold, no tables, no code formatting. The spacing for copying is in "Handing the draft over" |

### Teams and chat messages

Lower case at the start of every line and sentence and for "i", the greeting included ("hi Brandon,").
Names of people, projects and products, abbreviations and identifiers keep their usual spelling
(Brandon, Checkmate, Copilot Studio, MCP, HR MVP, checkmate-eval-client).

When the user does not say where the message goes, it is a Teams message.

### Email

The same shape with normal capitals. Above the greeting a subject line (`Subject: …`); at the end the
user's first name, after a "Thanks," where it fits.

## Handing the draft over

- The answer around the draft follows the user's chat rules ("Talking to the User"); the draft does
  not. The answer's first line names the recipient and the channel ("Teams message to Brandon").
- The draft stands in the answer as rendered text between two horizontal rules (`---`), never in a code
  block or a quote block, so it copies into Teams or Outlook with its lists and paragraphs intact.
- Teams and Outlook drop the space between paragraphs when the draft is copied as rich text. So between
  two top-level paragraphs, and before and after a list, stands a paragraph holding only `&nbsp;`, which
  pastes as an empty line. Never inside a list: there it pastes as an empty line in the middle of an
  item. The source of a short Teams draft:

  ```markdown
  hi Lena,

  &nbsp;

  the tool now works for a single run. before i build the next step, i'd need your call on two points.

  &nbsp;

  1. which run decides where a shared manhole goes?\
     each run would put it somewhere else on its own line.

  2. how close may two manholes end up after snapping?\
     right now the tool uses 5 m.

  &nbsp;

  thanks!
  ```
- A question you have about the content (a missing name, a date, which option the user prefers) goes
  under Decide in the answer, never into the draft. Where the draft needs the missing value, write a
  short placeholder in square brackets.

## Examples

Three messages the user wrote and liked. Their "we" was the user's choice. They show the wording; the
`&nbsp;` paragraphs from "Handing the draft over" are left out here.

### Questions to a domain expert

A drainage engineer decides how a tool should behave. The proposal comes as the steps he would see; each
question says what it decides and what it does not change.

```markdown
hi Erik Blomfeldt,

for the pipe following a road, i have a few questions. what i would like to show you this week as one
solution i could think of for the 'how do we find the roads' problem:

1. you click a line of the road in plan.
2. the tool shows the road it found, and you correct it by clicking if needed (select / deselect, add
   more lines).
3. you confirm the line the run should follow: either a set offset from the left/right boundary or the
   center.
4. the tool moves the run's manholes onto that line.

pipe inverts and slopes stay as they are. afterwards the usual checks run (cover, slope, crossings) and
flag anything the move broke.

steps 1 and 2 i would like to show you this week. before i actually build step 4, i'd need your call on
three points.

1. the two end manholes of the run: do they move too, or stay where they are?\
   they might be fixed by something else, for example a connection to an existing network or an outlet.
   if that depends on the case, what does it depend on?

2. after a manhole moves, does its rim go to the ground level at the new position, or keep its current
   level?\
   the ground at the new spot can be higher or lower than where the manhole was. inverts wouldn't change
   either way.

3. how far may a pipe stray from the line before you would add a manhole?\
   pipes between manholes are of course straight. where the road curves, a straight pipe between two
   manholes on the line cuts the corner and runs away from the line. roughly how far, in metres, would
   you accept before adding a manhole? the first version only reports how far each pipe strays; adding
   manholes comes later.
```

### A request to an admin

The goal in one sentence, then two numbered asks with the exact names the admin needs, an alternative
for the first, and what the user does themself.

```markdown
hi Brandon,

i have another request for a Checkmate / Project Green test.

we want to test whether our code can call a Copilot Studio agent as the signed in user, so the agent
only reads what that user is allowed to open. Copilot Studio offers this through two preview channels,
MCP client and A2A client, which only appear in early release environments.

what (i think) i would need:

1. can you move our Checkmate_Sandbox environment to the early release cycle? if not, could you create a
   new one under the same billing and policies, with me as maker (not sure, but the maker role might be
   the one you couldn't grant me in the past, because it would make me that for every environment)?
2. admin consent for two delegated permissions, MCS.InvokeAsMCP and MCS.InvokeAsA2A, on our app
   registration checkmate-eval-client. i add them myself and tell you when they are ready.

thanks!
```

### A short ask to developers

Two sentences: the ask, and why.

```markdown
good morning Ashish Gusain, Sunny Tamrakar,

i thought about it, would you guys mind, if i just go ahead and split a headless front door
orchestration from your HR MVP repo?

then i could quickly test a few things which give us better basis for deciding more architectural
questions.
```
