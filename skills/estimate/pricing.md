# Pricing the changes of one request

For the estimate skill, after every agent and the solution skill have returned. The `size-counter`
agent does not read this: it counts what the text says and never sees the code. Here the count
meets the code. What a use case says in a new flow is not always work: the function may be there
already, and may not need to change.

Ask three questions, in this order. Each needs the `## Technical assessment` of the sheet.

## 1. Are the use cases written for the right design?

Read `Decisions to make first`. When it holds two designs and the recommended one changes fewer live
use cases than the one the use cases are written for (`Reuse before change` in the solution skill):

- The count of the written design is not the estimate. Report it as "as written", next to the
  other design and the number of live use cases each one changes.
- Never count a design that is not written. A person chooses; then `/bigin-ba:draft` writes the use
  cases for it and takes the change out of the ones that no longer need it, and you estimate again.

Example 7 in `examples.md`: 20 use cases as written, 2 with the other design.

## 2. Does the code already do it?

Read `Already in the code` of each change. It gives each step the change adds or words again one
answer: `not there`, `there, must change` or `there, works as it is`, with its `file:line`. Only
the last is not work: the text was brought up to date, or the new data has a shape the function
already handles. A function that is there and must change is priced like any other row.

- For each row of the agent's table that comes from a step that works as it is, write
  `already in the code, file:line` in its `Change` cell of the block under `## Measurements`.
- It is counted with `--elsewhere`: the row stays in the count and weighs nothing.
- No `file:line`, or no code was read → the row is priced in full, and the report says so.
- A change whose rows are all of this kind still has its row: the use case is tested again, and
  `hours_per_change` pays for that. Name it in the report under the use cases to test again.

## 3. Is the same work counted twice?

1. Put the tables of all changes side by side. Rows of different processes - in one use case or
   in several - with the same cause, the same type and the same object of interest are one piece
   of work when one place in the code does it. `Work shared by several changes` in the technical
   assessment says so for each cause.
2. Keep such a row once: in the use case with the lowest id, in its first process. Every other
   such row is counted elsewhere: write `counted in UC-### FP<n>` in its `Change` cell.
3. The assessment shows each has its own code, does not name the cause, or no code was read →
   count every row, and say so in the report. The same cause alone is never enough.

Example 6 in `examples.md` works one request through three use cases.

## Record

- Record each change with `--small <s>`, the number of its rows marked `changed, small`, and
  `--elsewhere <e>`, the number of its rows marked `already in the code` or `counted in`. A row
  that is small and also has one of these marks goes in `<e>` only. Always give both, `0` when
  there are none: a change recorded without them is priced in full, and `bigin size` lists it as
  not marked.
- `bigin size` warns when the old total + added − removed is not the new total. Then the agent's
  table is wrong: have it counted again before you report hours.

A use case holds one open change: everything edited since the version in production. Two requests
on the same use case are sized together. Say so in the report when the Changelog shows more than one.

The count of a change is never lowered by this. The hours are taken from `Priced as`: a small
changed movement weighs `small_change_weight` of the plugin's `reference/estimate.md`, and a row
with one of the two marks weighs nothing. Never mark a row to reach a number: every mark names
the line of code or the row that earns it.
