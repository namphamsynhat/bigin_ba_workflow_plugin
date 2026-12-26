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
   row marked `changes v<n>` is a change request on a live use case: only the change is sized, in
   the table `Changes to built use cases`. If the person says a use case is live and its row shows
   neither mark, run `bigin built <UC-### or feature>` on their word, then count again. Never
   decide yourself that something is live.
2. **Pick what to measure:** each use case with an empty `CFP` cell, or with `(stale)` after its
   version. Skip a use case with no steps yet, and say so. **Pick what to assess** the same way,
   from the `Complexity` cell. For a change, pick it when its `Change CFP` or `Complexity` cell in
   the changes table is empty or `(stale)`, or the totals list it as `not marked`.
3. **Assess against the code.** If any use case is picked for it, start the `bigin-ba:solution`
   skill with the Skill tool, for the whole feature at once. It reads the use cases next to the
   code at `codebase` of `bigin.md`, writes how each one can be built - what is reused, what
   changes, what is new - scores each on seven fixed drivers, records the level with
   `bigin size UC-### --complexity <level>` and writes `## Technical assessment` in the sheet.
   Cannot start it → read `${CLAUDE_PLUGIN_ROOT}/skills/solution/SKILL.md` and follow it yourself.
   Start the agents of step 4 first, in the same message when you can, so both run together.
   Never show a `size-counter` agent the assessment, and do not look at a CFP before you score.
4. **Measure.** Give each one to a `size-counter` agent, all in one message so they run together.
   Tell each agent the use case path. It returns the functional processes, their data movements
   and the total in COSMIC function points (CFP). Cannot start the agent → rules section 8.
   **For a change**, give the agent two paths: the use case, and the text in production,
   `08-history/UC-###@<n>.md` (`<n>` is in `changes v<n>`). It returns the new total and the
   movements added, changed and removed.
   **For a use case counted before and changed since** (`(stale)` after `Measured at v<n>`, not in
   production), give two paths the same way: the use case, and the text that was counted,
   `08-history/UC-###@<n>.md`. The agent returns the new total and what the edit added, changed
   and removed. No such file → give the use case alone: the history then shows the gap in the
   total only.
   The agent counts by `cosmic.md` and the worked examples in `examples.md`, both next to this file.
5. **Record.** For each result:
   - `bigin size UC-### --cfp <total>` writes the size and the version it was measured at.
   - For a change, first follow `Pricing the changes of one request` in `cosmic.md`, then:
     `bigin size UC-### --cfp <new total> --added <a> --changed <c> --removed <r> --small <s>
     --elsewhere <e>`. Both sizes are kept: the whole use case after the change, and the change,
     with the size it is priced as.
   - For a use case counted again after an edit, the same command. It is still built as a whole,
     so its hours come from the new total; the three numbers go to `## Estimate history`.
   - `bigin size` writes `## Estimate history` itself, one line per use case and counted version.
     Never edit that table, and never remove a line.
   - Put the agent's table in the sheet under `## Measurements`, as a block headed
     `### UC-###@<version> — <total> CFP`. Replace an older block of the same use case.
   - The level and `## Technical assessment` are already written by the solution skill. Check that
     every assessed use case has its `Complexity` cell.
6. **Report.** Run `bigin size <feature>` again and show its table and totals as they are:
   - the approved part and the not-approved part, each with its own total, never added together
   - for each draft, what may still change: its open questions, proposals and assumptions
   - the hours, only if `bigin size` printed them, with the range and where the rate comes from
   - the changes to built use cases apart from new work, never added to it: what each adds, changes
     and removes, how many of those are small or counted in another use case and what the change
     is priced as, its hours, and where the rate for changes comes from. When it is the rate of new
     work, say that the number is likely too low
   - for each change, the built use cases to test again, from the technical assessment: they are in
     no size. And how to take the change out if the client says no: `/bigin-ba:draft` runs `bigin restore`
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
  level, times a rate. `bigin size` does the sum. The level comes from the scored drivers of
  the solution skill, the factor from `complexity_factors` in the plugin's `reference/estimate.md`,
  and the rate from this vault's finished use cases (5 or more), or from `hours_per_cfp` in the
  same file, which the team sets once for every project from its own earlier work. No rate →
  report size and complexity only, and say what is missing.
- **Never use a rate from a book or from another company.** They do not transfer.
- **A range, never one number.** Report low, likely and high as `bigin size` prints them.
- **A draft's number is not a commitment.** Say "not agreed yet" next to it, every time. A use case
  held by an open question is sized as written; the question is listed, not priced.
- **Do not read the client's budget or deadline before you size.** If one is in the sources, leave it
  out of the report. A known budget pulls the estimate toward it.
- **Size covers what the use case says.** Set-up, deployment, data migration and project management
  are not in it. Say so once in the report. What the code shows is needed besides - a migration, a
  refactor that must come first - is listed under `Work no use case names`, and a person prices it.
- **A small change is not a full point, and shared work is priced once.** The count is never
  lowered; the hours come from `Priced as`. Never mark a row small or counted elsewhere to reach a number.
- **A change is priced as a change.** Never size a live use case again as a whole, and never put a
  change into the total of new work. A change that changes no data movement (a heading, a value in
  a list) has size 0: list it under `Work no use case names`, and a person prices it.
- **The estimate of a change is not its approval.** The use case stays a draft until the client
  agrees. If they turn it down, the change is taken out and the sheet keeps the row as `taken out`.
- **Complexity needs evidence.** Every score names a `file:line`, a step or a rule. No `codebase`
  → say that no code was read, next to every level.
- The sheet is the only file this skill writes. Requirements, designs and stories are read-only
  here, and so is the code.
