---
name: extract
description: Reads raw intake notes and turns them into signals - one row per requirement, rule, pain point or decision, each with its quote - then files each under a feature and writes an analysis of what the request changes, contradicts and leaves unclear. Use after intake, when the inbox has raw notes, or when the user asks what a ticket or email affects.
argument-hint: "[INT-### | omit for every raw note]"
---

# Extract signals

Turn each raw note into signal rows. Read `${CLAUDE_PLUGIN_ROOT}/reference/rules.md` first
(sections 4 and 5 matter most here).

## Steps

Run `bigin status` to list the raw notes (or take the id in `$ARGUMENTS`). If
`01-requirements/DOMAIN.md` is filled, read it first: it tells you the field's words and rule sets,
so you file a row under the right feature and see when a source goes against the field. For each note:

1. **Extract.** Give the note to the `signal-extractor` agent, one agent per note. It returns the
   signal rows. For a note with `extracted_through` set, it reads only the blocks after that one.
   A block `· reference · REF-###` points at a library document (rules section 10). If `bigin status`
   has a `library` line for that card, run `/bigin-ba:library REF-###` first. Tell the agent the
   card's `kind`: a `client` document is read whole; an `as-is` or `authority` document gives no
   rows. For a new version, the agent reads only what the card's `Revisions` row says changed.
2. **File each row under a feature.** Read the pages in `01-requirements/features/`.
   - It fits a feature's described scope → that slug.
   - Nothing fits and it is clearly a new capability → `bigin new feature "<Name>"`, named in the
     client's words, and fill its first sentence and `In scope`. It stays `proposed`. Do not stop to
     ask: name every new feature in your report, so the person can rename or merge it.
   - Create few features: one per capability a user would name, never one per screen or per note.
     Decide the whole list for all the notes of this run before you create the first one.
   - Unsure → `?`, status `question`, and an open question (`owner: team`).
3. **Set each row's status:** `new` (ready to draft) · `question` (needs an answer first) ·
   `conflict` (contradicts a use case, a rule or another signal) · `rejected` (the feature is
   `dropped`, or the row is not a requirement at all).
   Do not rely on what you remember of the vault: for each `rule` and `decision` row, and each
   `requirement` row that changes how something works today, run `bigin near --text "<the signal>"`.
   It lists the rules and use cases in every feature that may speak on the same subject. Read the
   ones it lists; a row that gives a different answer from one of them is a `conflict`.
   A row that goes against a `checked` domain fact is a `conflict` too: its question quotes the
   source and the fact (`DOM-002 #4`), and is marked `(must)`. Never correct the row yourself.
   Feedback on a design or a prototype: check the agent split each remark as rules section 4 says —
   a change to what the system does is a `requirement` or `rule` row, not a `design` row.
   **A change request** (rules section 3). A `requirement` or `rule` row **said by the client**
   that asks for something new or different on agreed text - a use case or rule that is approved
   or live, found with `bigin near --text` and the feature's use cases - is not a conflict and not
   a question: open a request for it yourself. `bigin change` lists the open ones; join the one
   for the same ask (add the note to its `sources`), else `bigin new cr "<the ask, in the client's
   words>" --from INT-###`. Then `bigin change CR-### open <ids>` for each agreed file it touches,
   and set the row with `bigin signal INT-### <n> --lands "CR-###"`; it stays `new`. Fill the
   record's `What the client asked` and `What it changes`. Not clear whether the client agreed →
   a request all the same. **A row our team said never opens a request**: it joins an open one for
   the same ask, or is handled as before. Unrelated asks in one note are separate requests.
   A `decision` row of the client that says yes or no to an open request: write it under the
   record's `## Decision` with its source, and set the row `recorded`, `Lands in` the request.
   A no → close the request now: `bigin change CR-### reject --why "<their words>, INT-### #n"`.
   A yes → never approve it yourself: a person runs `/bigin-ba:approve CR-###`.
4. **Write the rows** into the note's `## Signals` table. Keep existing row numbers; add new rows below.
   Then run `bigin check INT-###`. It warns when a quote is not in the source word for word: fix the
   quote from the source, or remove the row.
5. **Write `## Analysis`**, short, as a BA briefing the team:
   - **Asks:** what the note wants, in two or three sentences
   - **Changes:** each feature, use case and rule it touches, with ids (`bigin trace <feature>` helps),
     also those of other features that `bigin near` listed and that must change with it
   - **Change requests:** each request you opened or joined, the files it touches, and what made
     it a request
   - **Conflicts:** each contradiction, both sides quoted, each with its id
   - **Unclear:** what is missing before this can be built
6. **Write the questions** for every `question` and `conflict` row under `## Open questions` of the
   note. Group rows about one decision into one question. A gap the source does not raise is not asked
   here: draft sorts it later. First run `bigin questions --feature <slug>`: if it is already asked, do not ask it again.
7. **Update the knowledge pages:** add each feature a filed document informs to its card's
   `features:`; add new terms to `GLOSSARY.md`; add `as-is` and `pain` rows to the
   feature page's "How it works today", each with its source. A row that only informs, and asks for
   nothing to be built, is then done: set it to `recorded` with `Lands in` naming the page.
8. **Close the note:** set `status: extracted`, `extracted_through` to the last block, add a `## Log` line.

Then report per note: rows by status, conflicts, questions, each feature you created, each change
request you opened or joined and why, and each speaker you could not place on a side. The next
step is `/bigin-ba:research` when `bigin status` has a `research` line (no domain knowledge yet, or a
new feature no domain page names), then `/bigin-ba:draft`.

## Withdrawn notes

For a note with `status: withdrawn`: set its `new` and `question` rows to `withdrawn`. For each
`drafted` row, tell the person which use case or rule holds it (`Lands in`) and run
`/bigin-ba:draft` to take it out.

## Rules

- A conflict with an **approved** use case or rule always stops: it becomes a question, never an
  edit. What the client asks to change in it becomes a change request, never an edit either.
- Answers arrive as signals too. When a row answers an open question elsewhere, fill that question's
  `A:` with the quote and its source (`INT-007 #2`). Leave the rest to `/bigin-ba:draft`.
