---
name: process
description: Processes the vault - turns captured intake notes into signals, then into use cases and rules, applies typed answers, refreshes stale designs and stories - without stopping, then puts the open questions to the person. Use for "process", "process the intake", "process the inbox", "what's next", "move this feature forward", a daily catch-up, or a status report on the project.
argument-hint: "[feature slug | omit for the whole vault]"
---

# Process the vault

Read the state, run the next step, repeat. Do not stop to ask the person anything on the way: what
needs a person is written down as a question and asked once, at the end.

## Steps

1. Run `bigin status $ARGUMENTS`. If it says there is no vault, tell the person to run
   `/bigin-ba:setup`, and stop.
2. Take the first line of the output that has work, and run its skill:

   | Line starts with | Run |
   |------------------|-----|
   | library | `/bigin-ba:library` — a filed document needs its text copy or its outline before anyone can read it |
   | changes | a request of the client, not agreed yet. The line says what it waits for: its text → `/bigin-ba:draft`; its estimate → `/bigin-ba:estimate`; an open question → asked at the end (step 6); the client's answer → nothing now, name it in the report; the client answered → a no: `/bigin-ba:draft` closes the request (`bigin change CR-### reject`); a yes: nothing, a person runs `/bigin-ba:approve CR-###` |
   | rebase | `bigin change CR-### sync` — the agreed file changed while a request waits. A row it lists as changed by both → `/bigin-ba:draft` settles it in the proposed text |
   | extract | `/bigin-ba:extract` — it also opens a change request for what the client asks to change in agreed text |
   | research | `/bigin-ba:research` — the field's knowledge, before the drafting that uses it |
   | draft | `/bigin-ba:draft` |
   | apply | `/bigin-ba:draft` — a person answered; write the answers into the text |
   | compare | `/bigin-ba:draft` — a rule was added or changed and nobody has read it against the rules on the same subject in other features (`bigin near <id>`, rules section 3) |
   | trim | the feature asks more than 5 open questions: bring it back under as rules section 5 says — merge the ones that ask for the same decision (`bigin questions --alike --feature <slug>`), then move the least important ones down to proposals or assumptions. Never cut a `(must)` question |
   | answer | nothing now — the questions are asked at the end (step 6) |
   | confirm | nothing now — the work goes on, only the stories wait; asked at the end (step 6) |
   | approve | nothing — name the features; a person runs `/bigin-ba:approve <feature>` |
   | design | `/bigin-ba:design` — with `design_from: draft`, this lists drafts that no open question holds too |
   | stories | `/bigin-ba:stories` |
   | refresh | `/bigin-ba:design` or `/bigin-ba:stories` for the stale file; `/bigin-ba:library REF-###` for a line that names a library document |

3. After an extract: for each client person who spoke in the new notes and has a profile in
   `04-clients/`, run `/bigin-ba:client-view build <person>` so the profile stays current.
   After a research that names use cases written before it: run `/bigin-ba:draft reread <feature>`
   for each feature it names, so the drafts take in the new domain knowledge.
4. Run `bigin status` again. Go on with the next line that has work you may do.
5. Go on until only `answer`, `confirm` and `approve` lines are left, or nothing is waiting.
6. Give the report below. Then, if questions or proposals are waiting and `/bigin-ba:answer` has not
   run in this conversation yet, run it: the person answers by choice, and the work goes on from there.

## Report

A short report, before the questions:

- **Done:** steps run, files created or changed, features created as `proposed`, the domain pages
  written, and the questions you merged or moved down to a proposal or an assumption while trimming
- **From the field:** what differs between what the client stated and a checked domain fact, and
  what a design found that changes a use case
- **Change requests:** each one opened or joined in this run, what it changes, its estimate when
  counted, and what it waits for. One the client has agreed: a person runs `/bigin-ba:approve CR-###`
- **Waiting on people:** questions by owner, proposals to confirm, and features ready to approve
- **Next:** the one thing the person should do now — answer the questions, or `/bigin-ba:approve <feature>`

## Rules

- Never approve, a change request included. Never answer a question for a person.
- If you split the work between forks or agents, they cannot start the `spec-reviewer` agent. Each
  reports `Needs a second reading: <ids>`; run the agent on those ids yourself before the report
  (rules section 8).
- One feature that cannot move (thin source, a conflict) does not stop the others: go on with the next.
- If the person asked for new material ("pull Jira", "check email"), run `/bigin-ba:intake sweep` first.
- If research cannot run (no web tool, no agent), it writes what it can and says so. Go on to draft:
  thin domain knowledge never stops the work.
- If `bigin status` reports check errors, run `bigin check` and fix them before anything else.
