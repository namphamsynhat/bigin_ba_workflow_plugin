---
name: answer
description: Puts the open questions and proposals to the person in this conversation, by choice, and writes down what they answer. Use after process or draft when questions are waiting, or for "answer the questions", "resolve the questions", "what do you need from me".
argument-hint: "[feature slug | id | omit for every question]"
---

# Answer the questions

Ask the person what the vault is waiting for, and record their answers. You never answer for them.
Read `${CLAUDE_PLUGIN_ROOT}/reference/rules.md` section 5 first.

## Steps

1. **List them.** `bigin questions` (with `--feature $ARGUMENTS` when given). Leave out a line marked
   `answered`: `/bigin-ba:draft` applies it. If none is left, say so and stop.
2. **Ask each decision once.** Run `bigin questions --alike` and read the whole list. Where two
   questions ask for the same decision, in any words, merge them as rules section 5 says before you
   ask anything. Say in one line which you merged.
3. **Say what is coming** in one line: how many open questions and how many proposals, by owner, and
   how many are must-ask. If there are more than 4 open questions, ask first how they want to go
   through them, with AskUserQuestion:
   - **Only the must-ask ones** — use our recommended answer for the rest (recommended)
   - **Every question, one by one**
   - **None now** — use our recommended answer wherever there is one

   A recommended answer used this way is a working answer: see the table in step 5. It is never used
   for a `(must)` question or a question with no recommended option: those are asked, or they wait.
4. **Ask**, with the AskUserQuestion tool, up to 4 questions per call. First the must-ask questions,
   then the open questions that hold the most files, then the other open questions, then the proposals.
   - Keep each question word for word. Do not shorten it into something else.
   - Use the question's `Options:` as the choices, the recommended one first. For a proposal the
     choices are "Yes, as proposed" and "No".
   - Add two choices to every open question: **Working answer** (build with our pick for now; the
     client confirms later) and **Skip** (wait for the owner).
   - After each call the person may stop, or say "use the recommended answer for the rest". Do not
     ask a skipped question again in this conversation.
5. **Write down each choice** in the file where the question lives, with their name and the date:

   | They chose | Do |
   |------------|----|
   | an option, or their own answer | Fill `A:`. Apply it to the text, raise `version`, add a Changelog line, tick the box, add `(applied v<version>)`. |
   | yes to a proposal | Fill `A:`, tick the box, add `(applied)`. No text changes. |
   | no to a proposal | Fill `A:` with what they want instead. Rewrite the proposed lines, raise `version`, tick the box, add `(applied v<version>)`. |
   | a working answer | Write it into the text, reword the question as a proposal with `(confirm)`, raise `version`. |
   | the recommended answer for the rest | For each open question left that has a recommended option and is not `(must)`: on an `owner: team` question it is the answer, so fill `A:` and apply it. On any other, it is a working answer: do as the row above. Add to each: `working answer: recommended, chosen for all by <name>, <date>`. |
   | skip | Leave it. |

   Apply an answer as `/bigin-ba:draft` step 2 says: to the file it is in and to every id in its
   `ref`. One answer on the feature page settles it for every file it names. On an intake note, set
   the signal row to `new` or `rejected`.
6. **Go on.** Run `bigin status`. If `draft`, `design` or `stories` lines now have work, run
   `/bigin-ba:process`.
7. **Report:** answered, merged, skipped and by whom they wait, and what is ready for
   `/bigin-ba:approve <feature>`. List every question that got the recommended answer without being
   asked, in one line each, so the person can still overrule one.

## Rules

- An answer comes only from the person in this conversation. Never pick a choice for them. Using the
  recommended answers for the rest is their choice too: offer it, never assume it.
- When the person pastes the client's own words (an email, a chat, a call note), capture them with
  `/bigin-ba:intake` and extract them. Do not type them into `A:`: the source must be on record.
- An answer does not open a new round of questions. What it leaves unclear becomes an assumption.
- A skipped `owner: client` question goes to the client: `bigin questions --owner client` prints the list.
