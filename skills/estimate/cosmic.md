# Counting a use case in COSMIC function points

One procedure, followed the same way every time, so two counts of the same use case agree.
This is an approximate count by the COSMIC rules (ISO/IEC 19761), not a certified measurement.

## The idea

The size of a piece of software is the number of **data movements** it must perform.
One data movement = 1 CFP. There are four types:

| Type | The data goes | In a use case |
|------|---------------|---------------|
| **Entry (E)** | from the actor into the system | the actor gives, picks, submits or confirms something |
| **Exit (X)** | from the system to the actor | the system shows, lists, tells, sends or prints something |
| **Read (R)** | from storage to the system | the system looks up, checks or loads stored data |
| **Write (W)** | from the system to storage | the system saves, changes or deletes stored data |

A data movement moves one **data group**: the data about one **object of interest**, the business
thing the data describes (Booking, Slot, Customer). Use the names in `01-requirements/entities/`.

## Steps

1. **Find the functional processes.** A functional process starts when the actor triggers the system
   and ends when the system has done everything that event needs. In the main flow, each point where
   the actor acts and the system then works is the start of a candidate process. Steps that belong
   to one actor action and its reply are one process.
   - "Opens the booking page; the system shows free slots" is one process (an inquiry).
   - "Submits the form; the system checks and saves" is another.
   - An alternative flow is a new process only when the actor triggers something new in it.
     Otherwise it adds movements to the process it branches from.
2. **List the data movements of each process**, one row each, with the step it comes from:
   - The triggering Entry, always: at least one Entry per process.
   - One more Entry for each further object of interest the actor gives data about.
   - One Read for each object of interest the system must look up, to show it or to check a rule.
   - One Write for each object of interest the system creates, changes or deletes.
   - One Exit for each object of interest the system shows or sends to an actor.
   - **One Exit for all error and confirmation messages of the process together.** Not one per message.
3. **Count each movement once per process.** The same type for the same object of interest in one
   process is one movement, however many steps, fields or rules mention it.
4. **Apply the rules.** A rule adds a Read only when checking it needs stored data that is not
   already read in the process. A rule that only compares data already there adds nothing.
5. **Add up.** The size of a process is its number of movements, and is never below 2. The size of
   the use case is the sum of its processes.

## Do not count

- Dropped steps.
- What the actor does outside the system (reads, decides, walks to a desk).
- Navigation with no data: opening a menu, going back, closing a window.
- Screen layout, field counts, validation of format, sorting and paging of a list already shown.
- Another system as storage: sending data to another system is an Exit to that actor, and getting
  data from it is an Entry.

## Counting a change to a built use case

When you are given two texts - the use case as it runs in production (`08-history/UC-###@<n>.md`)
and the use case as it is now - the work to do is the change, not the whole use case.

The second text may also be the one that was counted last time, for a use case that is not built
yet and was edited since. Count the same way. The use case is still built as a whole: the change
then says how far the estimate moved, and why.

1. Count the old text by the steps above. Then count the new text the same way.
2. Compare the two tables row by row: same process, same type, same object of interest.

   | The movement is | Mark it | Counts |
   |-----------------|---------|--------|
   | in the new text only | `added` | 1 CFP |
   | in both, and what it moves or how it is handled is different | `changed` | 1 CFP |
   | in the old text only | `removed` | 1 CFP |
   | in both, the same | `same` | 0 |

3. A movement is **changed** when its data group gets a field, loses one, or a field changes its
   meaning or format; or when the handling changes: a check, a calculation, a rule it applies, or
   the text of an error or confirmation message.
4. **One changed movement is 1 CFP**, however many fields or rules change in it.
   Mark it `changed, small` when exactly one thing changes in it: one field of its data group, or
   one check, one calculation or one rule it applies, or only the text of a message. Two things or
   more → `changed`. The count is the same; a small one is priced lower. In doubt → small, and list it.
5. A new process adds all its movements. A removed process removes all its movements.
6. A rule that changed, changes the one movement that applies it. When two movements could be
   meant, take one and list the doubt.
7. Size of the change = added + changed + removed. Check the sum: new total = old total + added − removed.
8. Give every added, changed and removed movement its **cause**: the id of the rule that changed
   (`BR-012`), the entity field (`Booking.note`), or else the step. The same request may change
   other use cases for the same cause; the cause is how that work is found and priced once.

Not a change, so 0: a step worded again that does the same; a heading or a label; another value in
a list or a limit kept as data; a step moved to another place in the flow.

When the rules the use case lists also changed, read their old text in `08-history/` too.

## Pricing the changes of one request

For the estimate skill, after every agent has returned. The agent does not do this.

1. Put the tables of all changes side by side. Rows of different processes - in one use case or
   in several - with the same cause, the same type and the same object of interest are one piece
   of work when one place in the code does it. `Work shared by several changes` in the technical
   assessment says so for each cause.
2. Keep such a row once: in the use case with the lowest id, in its first process. Every other
   such row is counted elsewhere: write `counted in UC-### FP<n>` in its `Change` cell of the
   block under `## Measurements`.
3. The assessment shows each has its own code, does not name the cause, or no code was read →
   count every row, and say so in the report. The same cause alone is never enough.
4. Record each change with `--small <s>`, the number of its rows marked `changed, small`, and
   `--elsewhere <e>`, the number of its rows counted elsewhere. A row that is both goes in `<e>`
   only. Always give both, `0` when there are none: a change recorded without them is priced in
   full, and `bigin size` lists it as not marked.
5. `bigin size` warns when the old total + added − removed is not the new total. Then the agent's
   table is wrong: have it counted again before you report hours.

A use case holds one open change: everything edited since the version in production. Two requests
on the same use case are sized together. Say so in the report when the Changelog shows more than one.

The count of a change is not lowered by this. The hours are taken from `Priced as`: a small
changed movement weighs `small_change_weight` of the plugin's `reference/estimate.md`, and a row
counted elsewhere weighs nothing. Example 6 in `examples.md` works one request through three use cases.

## Examples

`examples.md`, next to this file, holds worked counts and the common ways a count grows too big.
To correct how the agent counts, add an example there.

## When the text is not clear

A draft may not say what is stored or shown. Count what the step most plainly needs, and list the
doubt under `Doubts`. Do not ask a question and do not change the use case.

## Return

```
<UC-###>@<version> — <total> CFP, <n> functional process(es)

| Process | Step | Type | Object of interest | Data moved |
|---------|------|------|--------------------|------------|
| FP1 Show free slots | S1 | E | Slot | the chosen day |
| FP1 Show free slots | S1 | R | Slot | free slots of the day |
| FP1 Show free slots | S1 | X | Slot | the list of free slots |

Per process: FP1 3 · FP2 5
Doubts: <step - what is unclear and what you counted> | none
```

For a change, the table is that of the new text with two more columns, `Change`
(`added` · `changed` · `changed, small` · `same`) and `Cause` (empty for `same`), then the removed
movements as rows marked `removed`, and this first line and last line:

```
<UC-###>@<version> — <new total> CFP, <n> functional process(es) · change from v<n>: <a> added + <c> changed (<s> small) + <r> removed = <sum> CFP
…
Check: <old total> + <a> − <r> = <new total>
```
