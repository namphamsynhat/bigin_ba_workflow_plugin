---
name: approve
description: Walks a person through reviewing a use case, rule, design or story, or a whole feature in one session - shows a short review card, collects their answers by choice, and records their approval. Only a person can run this.
argument-hint: "<feature slug | UC-### | BR-### | UX-### | EP-### | US-###> [more ids]"
disable-model-invocation: true
---

# Review and approve

Approval is the person's decision. Your job is to make the review short and honest: show what needs a
person, not the whole file. Read `${CLAUDE_PLUGIN_ROOT}/reference/rules.md` first.

A feature slug in `$ARGUMENTS` means one session for the whole feature: every draft file in it.

A `CR-###` in `$ARGUMENTS` is a change request the client agreed. Show `bigin change CR-###` as
it is: the rows it adds, changes and drops in each file, its new files, its questions and its
estimate. Collect the answers as step 2 says. Check that `## Decision` on the record names the
client's yes and its source; if it is empty, say so and ask the person where the yes is on record
(`/bigin-ba:intake` captures it). On **Approve**: `bigin approve CR-### --by "<their name>"`. It
writes every proposed text into its file, or none: when it lists rows that the file and the
request both changed, nothing was written - `/bigin-ba:draft` settles them, then approve again.
Then say what is next: stories for the change, and `bigin built CR-###` once it is live.

## 1. Show where things stand

Run `bigin card <feature slug>` (for a single id: `bigin card <id>`). Show its output as it is. It
lists each file, what there is to decide, and every question once.

## 2. Collect the answers, all at once

Ask every open question and proposal of the session before you show any file.

Ask them and write down what they chose as steps 3 and 4 of
`${CLAUDE_PLUGIN_ROOT}/skills/answer/SKILL.md` say.

A skipped open question: the files it holds cannot be approved in this session; say which. A skipped
proposal: the file can still be approved; its stories wait.

## 3. Show the card of each file

For each file that no open question holds, run `bigin card <id>` and show it as it is. The card has
the summary, what changed since the last approval, the assumptions, and the steps that name no
source at all. For those steps only, show the step rows from the file.

- Say plainly what the card leaves out: the steps that name a source note. Offer the full text
  ("say `full` to read all of it") and show the file when asked. Never push the person past it.
- **Assumptions that are costly if wrong** are listed first on the card. Ask about each one with
  AskUserQuestion before the decision in step 4: **Confirm** · **Change it** · **Ask the client
  first**. "Ask the client first" turns the assumption into a proposal to confirm: the file can
  still be approved, and its stories wait. Never pass over these as a list.
- Say that approving confirms every other assumption on the card. One they reject → change the text,
  raise `version`, and rewrite the line as `Rejected — …`.
- For a design, give the prototype path to open in a browser, and show its `## Flow review` table.
  Say that the prototype collects notes: "Copy feedback", then paste the text into
  `/bigin-ba:intake`. If it was built from a use case that is not approved yet, say so.
- An assumption whose `why:` names a domain fact (`DOM-002 #4`) rests on research, not on the
  client's words. Say so, with the fact's trust (`checked`, `reported` or `memory`).
- If a review of this id (`type: client-review`) exists in `04-clients/reviews/`, show its verdict
  and blockers.
- If the card warns that a rule "was not read against the rules on the same subject", say so: a
  rule in another feature may say something different. Offer to run `bigin near <id>` and show
  what it lists before they decide.
- For a Jira-sourced use case: if `jira_ready_statuses` is set and the ticket is not in one of them,
  say so.

## 4. Their decision

Ask with AskUserQuestion: approve, change, or hold. In a feature session you may ask about several
files in one call, one question per file.

- **Approve** → `bigin approve <id> --by "<their name>"`. It refuses while an open question holds the
  file. It warns about each unconfirmed proposal: pass the warning on.
- **Change** → small wording fix: edit, raise `version`, show the card again. New information or a
  changed requirement: capture it with `/bigin-ba:intake`, so the source is on record.
- **Hold** → leave it as `draft`.

## After

Say what was approved, what is held and by which question, and what is now possible:
`/bigin-ba:design` after use cases, `/bigin-ba:stories` after a design, `/bigin-ba:handoff` for an MVP.
Approving an epic does not approve its stories: each story is approved by id.
