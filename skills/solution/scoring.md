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

A draft is scored as it stands. An open question is not scored; if its answer could change a
driver, say which one under `Risks and unknowns`.
