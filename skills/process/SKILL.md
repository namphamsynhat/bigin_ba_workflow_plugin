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
   | extract | `/bigin-ba:extract` |
   | draft | `/bigin-ba:draft` |
   | apply | `/bigin-ba:draft` — a person answered; write the answers into the text |
   | trim | the feature asks more than 5 open questions: bring it back under as rules section 5 says — merge the ones that ask for the same decision (`bigin questions --alike --feature <slug>`), then move the least important ones down to proposals or assumptions. Never cut a `(must)` question |
   | answer | nothing now — the questions are asked at the end (step 6) |
   | confirm | nothing now — the work goes on, only the stories wait; asked at the end (step 6) |
   | approve | nothing — name the features; a person runs `/bigin-ba:approve <feature>` |
   | design | `/bigin-ba:design` |
   | stories | `/bigin-ba:stories` |
   | refresh | `/bigin-ba:design` or `/bigin-ba:stories` for the stale file |

3. After an extract: for each client person who spoke in the new notes and has a profile in
   `04-clients/`, run `/bigin-ba:client-view build <person>` so the profile stays current.
4. Run `bigin status` again. Go on with the next line that has work you may do.
5. Go on until only `answer`, `confirm` and `approve` lines are left, or nothing is waiting.
6. Give the report below. Then, if questions or proposals are waiting and `/bigin-ba:answer` has not
   run in this conversation yet, run it: the person answers by choice, and the work goes on from there.

## Report

A short report, before the questions:

- **Done:** steps run, files created or changed, features created as `proposed`, and the questions
  you merged or moved down to a proposal or an assumption while trimming
- **Waiting on people:** questions by owner, proposals to confirm, and features ready to approve
- **Next:** the one thing the person should do now — answer the questions, or `/bigin-ba:approve <feature>`

## Rules

- Never approve. Never answer a question for a person.
- If you split the work between forks or agents, they cannot start the `spec-reviewer` agent. Each
  reports `Needs a second reading: <ids>`; run the agent on those ids yourself before the report
  (rules section 8).
- One feature that cannot move (thin source, a conflict) does not stop the others: go on with the next.
- If the person asked for new material ("pull Jira", "check email"), run `/bigin-ba:intake sweep` first.
- If `bigin status` reports check errors, run `bigin check` and fix them before anything else.
