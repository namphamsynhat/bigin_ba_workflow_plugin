---
name: estimate
description: Sizes the use cases of a feature - approved or still in draft - by counting their steps, flows and COSMIC data movements, keeps one estimate sheet per feature, and turns size into hours only from the team's own past work. Use for "estimate this feature", "how big is UC-003", "size the backlog", "what will this cost", before a quote or a sprint, or to record how long a use case really took.
argument-hint: "[feature slug | UC-### | omit for every feature]"
---

# Size and estimate

Say how big the work is, from what is written. Read `${CLAUDE_PLUGIN_ROOT}/reference/rules.md` first.

Size comes first, hours second. Size is counted from the use case. Hours come only from what this
team's own finished work took. A use case does not need to be approved to be sized: a draft is
sized as it stands, and the report says what may still change.

## Steps

1. **Count.** Run `bigin size $ARGUMENTS --sheet`. It counts every use case that is not removed -
   steps, flows, rules, and the questions, proposals and assumptions still open - and writes
   `06-estimates/<feature>.md`. It never changes a use case.
2. **Pick what to measure:** each use case with an empty `CFP` cell, or with `(stale)` after its
   version. Skip a use case with no steps yet, and say so.
3. **Measure.** Give each one to a `size-counter` agent, all in one message so they run together.
   Tell each agent the use case path. It returns the functional processes, their data movements
   and the total in COSMIC function points (CFP). Cannot start the agent → rules section 8.
   The agent counts by `cosmic.md` and the worked examples in `examples.md`, both next to this file.
4. **Record.** For each result:
   - `bigin size UC-### --cfp <total>` writes the size and the version it was measured at.
   - Put the agent's table in the sheet under `## Measurements`, as a block headed
     `### UC-###@<version> — <total> CFP`. Replace an older block of the same use case.
5. **Report.** Run `bigin size <feature>` again and show its table and totals as they are:
   - the approved part and the not-approved part, each with its own total, never added together
   - for each draft, what may still change: its open questions, proposals and assumptions
   - the hours, only if `bigin size` printed them, with the range and where the rate comes from
   - the use cases the agent could not measure, and why

## Actual hours

When a person says how long a use case took, record it:
`bigin size UC-### --actual <hours> --by <person | agent | mixed>`.
The rate is learned from these rows. Ask for them when a feature is built; never fill one in yourself.

## Rules

- **Never give hours from your own judgement.** Hours are size times a rate, and the rate comes from
  this vault's finished use cases (5 or more), or from `hours_per_cfp` in the plugin's
  `reference/estimate.md`, which the team sets once for every project from its own earlier work. No rate → report size only, and say what is missing.
- **Never use a rate from a book or from another company.** They do not transfer.
- **A range, never one number.** Report low, likely and high as `bigin size` prints them.
- **A draft's number is not a commitment.** Say "not agreed yet" next to it, every time. A use case
  held by an open question is sized as written; the question is listed, not priced.
- **Do not read the client's budget or deadline before you size.** If one is in the sources, leave it
  out of the report. A known budget pulls the estimate toward it.
- **Size covers what the use case says.** Set-up, deployment, data migration and project management
  are not in it. Say so once in the report.
- The sheet is the only file this skill writes. Requirements, designs and stories are read-only here.
