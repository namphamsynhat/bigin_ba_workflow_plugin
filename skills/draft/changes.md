# Writing a change request

For the draft skill. Rules section 3, "A change request the client has not agreed yet", is the
rule; this is how to do it. `/bigin-ba:extract` opened the request and set `Lands in` of its
signals to `CR-###`.

## Write the change

1. `bigin change CR-012` shows the request: its sources, the files it changes, what is written.
2. For each agreed file a signal of the request touches: is it in the request's `changes`? If not,
   `bigin change CR-012 open <id>`. It may be a use case, a rule or an entity page, in any feature.
   Read the agreed file first, then **edit only `09-changes/CR-012/<id>.md`**. Never the agreed
   file, and never anything under `base/`.
3. Write the proposed text by the same rules as any use case or rule: every new or changed step
   names its signal, a gap is sorted as rules section 5 says, steps are never renumbered, a step
   the request drops reads `Dropped — <reason>`. Rewrite the `## Summary` of the proposed text.
   Add new note ids to `sources:` and new rule ids to `rules:` in its frontmatter.
   Then raise `revision` by 1. The estimate is counted at a revision.
4. A new use case or rule the request needs:
   `bigin new uc "<Verb phrase>" --feature <slug> --change CR-012`. It is an ordinary draft file.
   A draft file that was never approved and is not live is changed in place, request or not.
   **Only the request goes into the proposed text.** An answer the client gave or a correction
   they agreed belongs in the agreed file, in place, also when a request has that file open: write
   it there (step 2 or 5 of the skill), then run `bigin change CR-012 sync`. A "yes" to a proposal
   changes no text (step 2 of the skill): mark it `(applied)` and leave the step as it is, in the
   agreed file and in the proposed text. Do not set an approved file back to draft for it.
5. A question about the request goes on the record, `09-changes/CR-012-*.md`, with
   `(ref: UC-006, UC-008)`. It holds the request, not the agreed files.
6. Fill the record: `What the client asked`, and one row per file under `What it changes`.
7. Mark each signal: `bigin signal INT-### <n> --status drafted --lands "CR-012 · UC-006 S2"`.
8. Look outside, as step 7 of the skill says, with the proposed text: `bigin near --text "<the
   changed rule or step>"`. Read also the proposed texts of other open requests on the same file
   (`bigin change` lists them): two requests that change the same step must be settled before
   either is approved. Write that as a question on the newer record.
9. Give each proposed text to the `spec-reviewer` agent, with the agreed file as what it changes.

## The agreed file changed while the request waits

`bigin status` lists the request under `rebase`. Run `bigin change CR-012 sync`. A row that both
the agreed file and the request changed is listed, not merged. Read both, write the row in the
proposed text so that it holds what is agreed and what the request asks, and run it again. When
the two cannot both hold, it is a question on the record (`owner: client`).

## The client's answer

It arrives as a `decision` signal, through intake.

- **Yes.** Write it under `## Decision` on the record, with its source, and next to it what the
  client agreed to: the hours and the revision that stand under `## Estimate` that day. If the
  record does not say the estimate was sent, say in your report that the vault cannot show which
  number the client saw. Do not approve: a person runs `/bigin-ba:approve CR-012`.
- **No.** Write it under `## Decision` with its source, then close the request yourself:
  `bigin change CR-012 reject --why "<what they said>, INT-### #n"`. This is not an approval, so
  it needs no person: the agreed files never held the change. The command removes the request's
  new files and sets its signals to `rejected`. Close the record's open questions with the
  refusal as their answer. Then `bigin status`: a design built from the proposed text is listed
  under `refresh`. "Not now" is a no: if the client asks again later, that is a new request.
- **Yes to a part.** Open a second request for the part that waits (`bigin new cr … --from` the
  same note), move those proposed texts and `base/` copies to its folder, and correct `changes` in
  both records. Then the first can be approved whole.
- **The request is dropped** by the client before any answer: `bigin change CR-012 withdraw --why …`.

## A change that sits in an agreed file

Written before version 2.11.0, or by mistake. `bigin size` shows it as `changes v<n>` with no
request before it.

- It belongs to a request → `bigin change CR-012 adopt <id>`. The file gets its agreed text back
  as a new version, and the change becomes the proposed text. Only when a person asks: it rewrites
  an agreed file.
- The client turned it down and there is no request → `bigin restore <id> --why "<what they
  said>, INT-### #n"`. It refuses when more than one source changed the file since the agreed
  version. Then take the one change out by hand: a step it added reads `Dropped — turned down,
  INT-### #n`, and a step it changed gets its words back from `08-history/<id>@<version>.md`.
