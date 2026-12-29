---
name: estimate
description: Sizes the use cases of a feature - approved or still in draft - by counting their steps, flows and COSMIC data movements, has the solution skill read the product's code to say how each use case can be built there and how hard it is, keeps one estimate sheet per feature, and turns size and complexity into hours only from the team's own past work. For a change request on a use case that already runs in production it sizes only the change. Use for "estimate this feature", "how big is UC-003", "estimate this change request", "size the backlog", "what will this cost", before a quote or a sprint, or to record how long a use case really took.
argument-hint: "[feature slug | UC-### | omit for every feature]"
---

# Size and estimate

Say how big the work is, from what is written. Read `${CLAUDE_PLUGIN_ROOT}/reference/rules.md` first.

Size comes first, complexity second, hours last. Size is counted from the use case. Complexity is
read from the product's code: the same size costs more where nothing alike exists yet, where live
data must change, or where the code is hard to change. Hours come only from what this team's own
finished work took. A use case does not need to be approved to be sized: a draft is sized as it
stands, and the report says what may still change.

## Steps

1. **Count.** Run `bigin size $ARGUMENTS --sheet`. It counts every use case that is not removed -
   steps, flows, rules, and the questions, proposals and assumptions still open - and writes
   `06-estimates/<feature>.md`. It never changes a use case.
   **What runs in production is not work to do.** A row marked `built` is left out of the hours. A
   change request is sized as its change only, in `Changes to built use cases`: one row per request
   and use case, `CR-012 · UC-006 from v2`; with no request before it, a change written in place.
   A person says a use case is live and its row shows no mark → `bigin built <UC-### or feature>`
   on their word, then count again. Never decide yourself that something is live.
2. **Pick what to measure:** each use case with an empty `CFP` cell, or with `(stale)` after its
   version. Skip a use case with no steps yet, and say so. **Pick what to assess** the same way,
   from the `Complexity` cell. For a change, pick it when its `Change CFP` or `Complexity` cell in
   the changes table is empty or `(stale)`, or the totals list it as `not marked`.
3. **Assess and measure, together.** Start both in one message, so they run side by side. Neither
   sees the other's work: never show an agent the assessment, and do not look at a CFP before the
   scores are written.
   - **The code:** if any use case is picked for it, start the `bigin-ba:solution` skill with the
     Skill tool, for the whole feature at once. It reads the use cases next to the code, records
     each level and writes `## Technical assessment` in the sheet.
     Cannot start it → read `${CLAUDE_PLUGIN_ROOT}/skills/solution/SKILL.md` and follow it yourself.
   - **The size:** one `size-counter` agent per use case picked; tell it the use case path. It
     counts by `cosmic.md` and `examples.md`, next to this file, and returns the functional
     processes, their data movements and the total in COSMIC function points (CFP).
     Cannot start the agent → rules section 8.
   - **Two paths when there is an earlier text.** For a request: the agreed text
     `09-changes/CR-012/base/UC-006.md`, and the proposed text `09-changes/CR-012/UC-006.md` as the
     use case to count. For a change in place: `08-history/UC-###@<n>.md` (`<n>` is in `changes
     v<n>`). For a use case counted before and edited since: the text that was counted. The agent
     then also returns the movements added, changed and removed. No such file → the use case alone.
4. **Check the changes against the code.** Read `pricing.md`, next to this file, and follow it. The
   agent counted what the text says; the assessment says what the code needs. A flow written into
   a live use case is not work when the function already does it, the same work in two use cases
   is priced once, and a design that changes fewer live use cases is shown before any hours.
5. **Record.** For each result:
   - `bigin size UC-### --cfp <total>` writes the size and the version it was measured at.
   - For a change: `bigin size UC-### --cfp <new total> --added <a> --changed <c> --removed <r>
     --small <s> --elsewhere <e>`, with the marks of step 4. For a request, add `--request CR-012`
     to this and to `--complexity`: the row is the request's, counted at its revision.
   - For a use case counted again after an edit, the same command without the marks. It is still
     built as a whole, so its hours come from the new total; the three numbers go to
     `## Estimate history`, which `bigin size` writes itself. Never edit that table.
   - Put the agent's table in the sheet under `## Measurements`, as a block headed
     `### UC-###@<version> — <total> CFP`. Replace an older block of the same use case.
   - Check that every assessed use case has its `Complexity` cell: the solution skill wrote it.
6. **Report.** Run `bigin size <feature>` again and show its table and totals as they are:
   - the approved part and the not-approved part, each with its own total, never added together
   - for each draft, what may still change: its open questions, proposals and assumptions
   - the hours, only if `bigin size` printed them, with the range and where the rate comes from
   - the changes to built use cases apart from new work, never added to it: what each adds, changes
     and removes, how many of those are small, already in the code or counted in another use case,
     what the change is priced as, its hours, and where the rate for changes comes from. When it is
     the rate of new work, say that the number is likely too low
   - for each request, its total over every feature: `bigin change CR-012`, also written under
     `## Estimate` on its record with the date, and "sent to the client <date>" once a person says so
   - when the assessment recommends a design that changes fewer live use cases than the one
     written: both, first, and the hours named "as written", not as the estimate
   - for each change, the built use cases to test again, from the technical assessment: they are in
     no size
   - for each use case counted again: the gap, from `## Estimate history` - the count before and
     now, the movements added, changed and removed, the hours before and now, and what changed in
     the use case. `bigin size UC-###` shows the history of one use case
   - the use cases the agent could not measure, and why
   - what the code changes about the picture, in the reader's words: what is reused, what is new,
     each `high` and `very-high` use case with its one-line reason, and whether code was read at all
   - the work no use case names, as a list: it is in neither the size nor the hours
   - the technical decisions to make first, and the risks and unknowns

## Actual hours

When a person says how long a use case took, record it:
`bigin size UC-### --actual <hours> --by <person | agent | mixed>`.
The rate is learned from these rows. Ask for them when a feature is built; never fill one in yourself.
The hours of an approved use case also record its version as the one in production. On a change,
the hours are those of the change: they close its row and teach the rate for changes.

## Rules

- **Never give hours from your own judgement.** Hours are size, times the factor of the complexity
  level, times a rate, and `bigin size` does the sum. The level comes from the solution skill; the
  factor and the rate from the plugin's `reference/estimate.md`, or the rate from this vault's own
  finished use cases (5 or more). No rate → report size and complexity only, and say what is missing.
- **Never use a rate from a book or from another company.** They do not transfer.
- **A range, never one number.** Report low, likely and high as `bigin size` prints them.
- **A draft's number is not a commitment.** Say "not agreed yet" next to it, every time. A use case
  held by an open question is sized as written; the question is listed, not priced.
- **Do not read the client's budget or deadline before you size.** If one is in the sources, leave it
  out of the report. A known budget pulls the estimate toward it.
- **Size covers what the use case says.** Set-up, deployment, data migration and project management
  are not in it. Say so once in the report. What the code shows is needed besides - a migration, a
  refactor that must come first - is listed under `Work no use case names`, and a person prices it.
- **A small change is not a full point, shared work is priced once, and what the code already
  does is not priced.** The count is never lowered; the hours come from `Priced as`. Never mark a
  row to reach a number: each mark names the line of code or the row that earns it.
- **A change is priced as a change.** Never size a live use case again as a whole, and never put a
  change into the total of new work. A change that changes no data movement (a heading, a value in
  a list) has size 0: list it under `Work no use case names`, and a person prices it.
- **The estimate of a change is not its approval.** A request stays `proposed` until the client
  agrees. If they turn it down, the sheet keeps the row as `taken out`.
- **Complexity needs evidence.** Every score names a `file:line`, a step or a rule. No `codebase`
  → say that no code was read, next to every level.
- The sheet is the only file this skill writes. Requirements, designs and stories are read-only
  here, and so is the code.
