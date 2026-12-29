# Score a use case: how hard it is to build in this code

Seven drivers, each 0, 1 or 2. Score what the code shows, not what you expect. Every score of 1 or 2
names its evidence: a `file:line` in the code, or the step or rule of the use case that causes it.
When two scores are possible, take the lower one and write the doubt under `Risks and unknowns`.

| Driver | 0 | 1 | 2 | No code |
|---|---|---|---|---|
| **Reuse** | a pattern in the code covers it: copy and adapt | a new module, built the way the code already builds them | nothing alike exists: a new kind of part (first job queue, first file store, first report engine) | 1 |
| **Reach** | one container, the layers it always uses | two containers, or a shared module other features depend on | three or more containers, or a change other teams or systems must follow | from the design: 0 one app, 1 two, 2 more |
| **Data** | reads and writes fields that exist | new tables or fields, no data to move | changes the shape or meaning of live data: a migration, a backfill | 1 if it stores anything new, else 0 |
| **Integration** | none, or a call the code already makes | a new call to a system the code already talks to | a system the code has never talked to, or one we do not control and cannot test against | 0 none, 2 any outside system |
| **Logic** | show, store, validate | a state machine, a calculation with rules, permissions by role and record | money, concurrency, time zones and schedules, offline or real-time sync, anything that must not run twice | as written in the steps and rules |
| **Quality** | nothing beyond the product's usual | one stated demand: audit trail, a speed or volume target, personal data | a law or standard to prove, or a target the current design cannot meet | as written in the rules and domain pages |
| **Code state** | the code touched has tests and is easy to follow | no tests, or one tangled file must change | the change goes through code nobody can change safely: no tests, heavy coupling, a dead framework | 0 |

Add the seven scores:

| Total | Level |
|---|---|
| 0 – 2 | `low` |
| 3 – 5 | `medium` |
| 6 – 9 | `high` |
| 10 – 14 | `very-high` |

The level is the total and nothing else. Do not move a use case up or down because the number
"feels" wrong: fix the score that is wrong, with its evidence. Do not read the CFP before scoring:
size and complexity are two different things, and a big use case is not a hard one.

## A change to a built use case

Find in the code where the text in production is built. Then:

- **The approach** names only what the change touches: the lines that differ, in the files that are there.
- **Record** with the same command, `bigin size UC-### --complexity <level>`: for a change it
  writes the level in the table `Changes to built use cases`.
- **A change request.** The text in production is the agreed text, `09-changes/CR-###/base/UC-###.md`,
  and the change is its proposed text beside it. Score what the request changes, per use case, and
  record it with `bigin size UC-### --request CR-### --complexity <level>`.
- **To test again.** List the built use cases and screens that share code or data with the change
  and are not changed themselves. They are in no size: a person prices the regression test.
- Live data that must be moved or filled in for the change is a row in `Work no use case names`.
- **Already in the code.** A new flow in the text is not always new work. For each step the change
  adds or words again, find the live function and give one of three answers, with its `file:line`:

  | Answer | When | The estimate |
  |---|---|---|
  | `not there` | no function does this step | prices the row |
  | `there, must change` | a function does it, and one of the four checks below fails | prices the row |
  | `there, works as it is` | a function does it, and all four checks pass | prices it at nothing |

  That a function exists is not enough. Read it through with the new data in mind:
  1. **What it takes:** the id it is given (a move's, a booking's) still names the right thing.
  2. **What it assumes:** no "one per" in the code or the tables - a `first()`, a unique index, a
     field that holds one value - that the new data breaks.
  3. **What it writes and shows:** every record the new data adds is handled, and the screen,
     message or export after it is still right.
  4. **Who else calls it:** the other callers get the same result as before.

  A check you could not read to the end → `there, must change`, and the doubt goes to
  `Risks and unknowns`. You read the code and never run it, so each step that works as it is
  also puts its use case under `To test again`.
- **Work shared by several changes.** When one rule or one entity field changes more than one use
  case, or more than one step of a use case, find where the code does that work. Write for each:
  one place, with its `file:line`, or each has its own, with theirs. The estimate prices a cause
  with one place once, so never write "one place" without the line that shows it.

**Score the change, not the use case:** the same seven drivers, on what the change touches and
nothing else. The use case as a whole was scored when it was built.

- **Reuse** is 0 when the change follows the code that is there. It is 2 only when the change
  itself brings a new kind of part.
- **Data** is at least 1 when a table that holds live rows gets a new field, and 2 when rows that
  exist must be changed or filled in.
- **Reach** counts every other built use case that shares the code or the data being changed.
- **Code state** is about the code the change goes through: 1 when it has no tests or nobody on
  the team has worked in it, 2 when it cannot be changed safely. Name the file.

A small change in code that is hard to read may score higher than the use case did. That is right:
most of the work of a change is understanding what is there.

A draft is scored as it stands. An open question is not scored; if its answer could change a
driver, say which one under `Risks and unknowns`.
