---
name: estimate
description: Sizes the use cases of a feature - approved or still in draft - by counting their steps, flows and COSMIC data movements, has the solution skill read the product's code to say how each use case can be built there and how hard it is, keeps one estimate sheet per feature, and turns size and complexity into hours only from the team's own past work. Use for "estimate this feature", "how big is UC-003", "size the backlog", "what will this cost", before a quote or a sprint, or to record how long a use case really took.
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
2. **Pick what to measure:** each use case with an empty `CFP` cell, or with `(stale)` after its
   version. Skip a use case with no steps yet, and say so. **Pick what to assess** the same way,
   from the `Complexity` cell.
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
   The agent counts by `cosmic.md` and the worked examples in `examples.md`, both next to this file.
5. **Record.** For each result:
   - `bigin size UC-### --cfp <total>` writes the size and the version it was measured at.
   - Put the agent's table in the sheet under `## Measurements`, as a block headed
     `### UC-###@<version> — <total> CFP`. Replace an older block of the same use case.
   - The level and `## Technical assessment` are already written by the solution skill. Check that
     every assessed use case has its `Complexity` cell.
6. **Report.** Run `bigin size <feature>` again and show its table and totals as they are:
   - the approved part and the not-approved part, each with its own total, never added together
   - for each draft, what may still change: its open questions, proposals and assumptions
   - the hours, only if `bigin size` printed them, with the range and where the rate comes from
   - the use cases the agent could not measure, and why
   - what the code changes about the picture, in the reader's words: what is reused, what is new,
     each `high` and `very-high` use case with its one-line reason, and whether code was read at all
   - the work no use case names, as a list: it is in neither the size nor the hours
   - the technical decisions to make first, and the risks and unknowns

## Actual hours

When a person says how long a use case took, record it:
`bigin size UC-### --actual <hours> --by <person | agent | mixed>`.
The rate is learned from these rows. Ask for them when a feature is built; never fill one in yourself.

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
- **Complexity needs evidence.** Every score names a `file:line`, a step or a rule. No `codebase`
  → say that no code was read, next to every level.
- The sheet is the only file this skill writes. Requirements, designs and stories are read-only
  here, and so is the code.
