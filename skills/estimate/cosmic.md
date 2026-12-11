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
