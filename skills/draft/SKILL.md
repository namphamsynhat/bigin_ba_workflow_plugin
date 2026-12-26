---
name: draft
description: Turns filed signals into use cases, business rules and data-dictionary entries, or updates existing ones, with every line traced to its source and every gap written as an open question. Use after extract, when signals are waiting, when answers were typed into a file, or when asked to write or update a use case or requirement.
argument-hint: "[feature slug | UC-### | omit for everything waiting]"
---

# Draft requirements

Write what the signals say into use cases and rules. Read `${CLAUDE_PLUGIN_ROOT}/reference/rules.md` first.

## Steps

1. **Find the work.** `bigin status $ARGUMENTS` lists three things: `draft` (signals with status `new`,
   by feature), `apply` (files with an answer not written into the text yet) and `compare` (rules
   added or changed and not read yet against the same subject in other features: do step 7's
   "look outside the feature" for each).
   Work one feature at a time. `bigin trace <feature>` lists its signal rows. Read the feature page
   and its existing use cases and rules first.
   **Read the domain** (rules section 9): the brief `01-requirements/DOMAIN.md`, and the domain pages
   whose `features:` name this feature. If `bigin status` has a `research` line for the feature,
   say so in your report; do not wait for it.
   **Read the library** (rules section 10): the cards in `07-library/` whose `features:` name this
   feature. Read the outline, then open the text copy of the part you need, never the whole
   document. An `as-is` document tells you how it works today: write it on the feature page with
   its place (`REF-002@1 §4.2`), and use it as the `why:` of an assumption before you ask.
   **Reread:** asked to "reread <feature>", with no signal waiting, read its use cases and rules
   again against the domain: name the law in each step it governs (step 4) and read as an expert
   (step 7). Change a draft as step 5 says. For an approved file, report what you would change.
2. **Apply the answers.** For each answered question (`A:` filled, no `(applied …)` yet):
   - Write the answer into the text it is about: the file it is in, and every id in its `ref`.
     A "no" removes the proposal. On an intake note, set the signal row to `new` or `rejected`.
   - Then tick the box and add `(applied v<new version>)` to the `A:` line, or `(applied)` when no
     text changed.
   - An answer that brings a new requirement is not applied here: capture it with `/bigin-ba:intake`.
   - A "yes" to a proposal changes no text: mark it `(applied)`. A "no" rewrites the proposed lines.
   - Do not open a new round of questions. What the answer leaves unclear becomes an assumption.
3. **Place each signal:**

   | Signal | Goes to |
   |--------|---------|
   | same actor and same goal as an existing use case | update that use case: a new step, flow or rule |
   | a new goal | `bigin new uc "<Verb phrase>" --feature <slug>` |
   | a condition the system must enforce | `bigin new br "<Title>" --feature <slug>`, then list it in the use case's `## Rules` and `rules:` |
   | a field or a business object | the entity page (`bigin new entity "<Name>"` if new) |
   | type `design` | leave it `new`; `/bigin-ba:design` uses it |

4. **Write** in the style of rules section 6. Write the `## Summary` last, from the finished details. Fill the `Source` column of every step. Add each note id
   to `sources:`. **Write as someone from the field would:** when a `checked` domain fact says which
   law or standard a step follows, name it in the step — "checks that the signer may sign this entry
   type (14 CFR §43.9)" — and add the fact after the source: `INT-013 #2 · DOM-002 #4`. A domain
   fact alone is never the source of a step. When a fact is missing, sort the gap as rules section 5 says: park it, assume it,
   propose it, or ask. Most gaps are assumptions. The feature may hold at most 5 open questions at one
   time, over all its files: check `bigin questions --feature <slug>` before you add one, and do not
   ask again what is already asked, answered or assumed there. Give each open question its `Options:` line. Never leave a step empty because an answer is
   missing when a proposal can fill it. A question goes in one file only: on the use case when it is
   about that use case, on the feature page with `(ref: UC-003, UC-007)` when it is about several.
5. **Changing an existing file:** raise `version`, add a Changelog line with the source, and set an
   `approved` file back to `draft`. A use case with `built_version` runs in production: the change
   is a change request. Write it in place all the same; `/bigin-ba:estimate` sizes only the change.
   **The client turned a change down** (a `decision` signal says so): take it out, so the
   requirement shows what is agreed and live.
   - The whole change of a file → `bigin restore <id> --why "<what they said>, INT-### #n"`. It puts
     the approved text back as a new version; the approval stands. Never retype the old text.
   - Part of the change, or two changes in one file → by hand: a step the change added reads
     `Dropped — turned down, INT-### #n`, and a step it changed gets its words back from
     `08-history/<id>@<approved version>.md`. Raise `version`; a person approves it again.
   - Do the same for every file the change touched: `bigin trace INT-###` of the note that asked
     for it lists them. A rule or story made only for the change gets `status: removed`. A field
     added to an entity page is taken off. A design is restored like a use case.
   - Set the signals of the change to `rejected`. Then run `bigin status <feature>`: what was
     built on the change is listed under `refresh`.
6. **Mark the signals** with `bigin signal INT-### <n> [<n> …] --status drafted --lands "UC-003 S2"`. A row
   that went only to a feature page, an entity page or the glossary is `recorded`, and `Lands in`
   names the page.
7. **Check the set.** For the feature's use cases together, look for: a goal a signal names but no use
   case covers, a step with no failure path, a rule no step applies. Sort each as rules section 5
   says; one that must be asked goes on the feature page.
   **Then look outside the feature** (rules section 3, "One subject, one answer"). The checks above
   see one feature; a rule in another feature may say something else on the same thing. For each
   rule you added or changed, and each use case whose steps now do something different, run
   `bigin near <id>`. Read every rule it lists against yours, and for each use case it marks as
   doing much the same job, read its steps and its `## Rules` table. A different answer on how many,
   who, when or in what order is settled as that section says: change the older file when the newer
   source clearly decides it, otherwise one `(must)` question that quotes both. Never leave two
   rules that disagree and say nothing. Then `bigin near BR-### --compared` for each rule.
   **Then read it as an expert from the field.** Put each question under `What an expert checks` in
   the brief to each use case, and read the feature page's `What the field expects`. Where the text
   has no answer, it is a gap: sort it as rules section 5 says, with the domain fact in `why:`.
   Most become assumptions. What the law says is cited, not asked; which case this client is in is
   asked `(must)` when no source says. When a line of `What the field expects` is handled, add
   where: `→ UC-003 A4`, `→ out of scope`, or `→ asked`. Then run `bigin check` and clear every `same question` warning: the
   warning names the file that keeps the question; close the other copy with `A: see <id> (applied)`.
   Run `bigin questions --alike --feature <slug>` and merge the pairs that ask for the same decision.
   If `bigin status <slug>` has a `trim` line, bring the feature back under 5 as rules section 5 says.
8. **Get a second reading.** Give each new or changed use case to the `spec-reviewer` agent, and
   name the rules you added or changed with it. A rule changed with no use case goes to the agent
   by itself. Do not name the rules you think it may contradict: the agent looks for them itself.
   Fix what it finds, or sort the finding as rules section 5 says. Cannot start the agent → rules section 8.
9. **Report** briefly. Do not paste file content: the person reviews with the card.
   Report: files created and changed, each file of another feature you changed because a rule of
   this one said something different, open questions by owner, proposals to confirm, the number
   of assumptions, what was parked, and what is ready for a person to review. The next step is the person's: `/bigin-ba:answer` for the questions, then `/bigin-ba:approve <feature>`, which reviews the whole feature in one session.

## Rules

- One use case is one actor reaching one goal. If an existing use case grows a second actor's goal
  or a second trigger, do not split it yourself and do not stop: write a question on it
  (`owner: team`) with the ways to split it as `Options:`.
- A use case says what happens, not how it looks. No screens, buttons or colours.
- A library document is cited after the source of a step, never alone: `INT-013 #2 · REF-001@1
  Defects col F`. A field of the client's template lands on the entity page with that citation.
- Domain knowledge never adds a use case, a step or a rule by itself. It names the law a step
  follows, gives the reason for an assumption, and shows what to ask.
- A question on a design that names a use case (`ref: UC-003`) is design feedback: when it is
  answered, apply it to the use case like any other answer.
- A signal that changes an approved use case in a way the client did not clearly decide becomes a
  question first, not an edit.
- If `codebase` is set in `bigin.md`, check how the system behaves today there before asking an
  `owner: dev` question. Cite `file:line`. Never write to the code.
