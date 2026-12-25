# Worked examples of the count

The `size-counter` agent reads these before every count. They show the right size and the common
ways a count grows too big. Add your own below: a real use case, the count a person agreed, and
the mistake it corrects. Keep each example short, and keep the same layout.

## Example 1 — a simple inquiry: 2 CFP

| Step | Actor does | System does |
|------|------------|-------------|
| S1 | Picks a day | Shows the free slots of that day |

| Process | Step | Type | Object of interest | Data moved |
|---------|------|------|--------------------|------------|
| FP1 Show free slots | S1 | E | Slot | the chosen day |
| FP1 Show free slots | S1 | R | Slot | free slots of the day |
| FP1 Show free slots | S1 | X | Slot | the list of free slots |

**Too big (7):** one Exit per column shown (time, room, price), and one Entry for opening the page.
**Why it is wrong:** columns are fields of one data group, so they are one Exit. Opening a page
moves no data.

## Example 2 — create with two rules: 6 CFP

| Step | Actor does | System does |
|------|------------|-------------|
| S1 | Picks a free slot, fills in name, phone and note, and submits | Checks the slot is still free. Checks the customer has fewer than 2 active bookings. Saves the booking and marks the slot as taken. Shows "Booked". |
| E1.1 | (slot was taken meanwhile) | Shows "This slot is no longer free" |
| E2.1 | (customer already has 2 bookings) | Shows "You already have 2 bookings" |

| Process | Step | Type | Object of interest | Data moved |
|---------|------|------|--------------------|------------|
| FP1 Book a slot | S1 | E | Booking | slot, name, phone, note |
| FP1 Book a slot | S1 | R | Slot | is it still free |
| FP1 Book a slot | S1 | R | Booking | the customer's active bookings |
| FP1 Book a slot | S1 | W | Booking | the new booking |
| FP1 Book a slot | S1 | W | Slot | marked as taken |
| FP1 Book a slot | S1, E1.1, E2.1 | X | Messages | "Booked" and both error messages |

**Too big (13):** one Entry per form field (4), one Exit per message (3), a new process for each
error flow, and a Read for each rule even when the data was already read.
**Why it is wrong:** the form is one data group, so one Entry. All messages of a process are one
Exit. An error flow the actor did not trigger belongs to the process it branches from.

## Example 3 — two processes in one use case: 3 + 4 = 7 CFP

| Step | Actor does | System does |
|------|------------|-------------|
| S1 | Opens a booking | Shows the booking |
| S2 | Reads it and decides to cancel | |
| S3 | Presses Cancel and confirms | Sets the booking to cancelled, frees the slot, shows "Cancelled" |

| Process | Step | Type | Object of interest | Data moved |
|---------|------|------|--------------------|------------|
| FP1 Show a booking | S1 | E | Booking | which booking |
| FP1 Show a booking | S1 | R | Booking | the booking |
| FP1 Show a booking | S1 | X | Booking | the booking |
| FP2 Cancel a booking | S3 | E | Booking | which booking to cancel |
| FP2 Cancel a booking | S3 | W | Booking | status cancelled |
| FP2 Cancel a booking | S3 | W | Slot | marked as free |
| FP2 Cancel a booking | S3 | X | Messages | "Cancelled" |

**Too big (10):** a third process for the "Are you sure?" dialog, and a Read of the booking again
in FP2 although the step does not need its stored data.
**Why it is wrong:** S2 is done outside the system and counts nothing. A confirm dialog is part of
the same actor action. Count a Read only when the step needs stored data.

## Example 4 — a draft that is not clear: count the smaller reading

| Step | Actor does | System does |
|------|------------|-------------|
| S4 | Approves the request | Updates the request and notifies the people involved |

| Process | Step | Type | Object of interest | Data moved |
|---------|------|------|--------------------|------------|
| FP1 Approve a request | S4 | E | Request | which request, the decision |
| FP1 Approve a request | S4 | W | Request | status approved |
| FP1 Approve a request | S4 | X | Request | the notification |

3 CFP. `Doubts: S4 - "the people involved" is not defined; counted one notification, no Read of a
recipient list.`

**Too big (6):** a Read of users, a Read of teams and an Exit per kind of recipient.
**Why it is wrong:** the text does not say them. Count what is written and list the doubt. The
open question is the BA's to settle, and the count is made again when the use case changes.

## Example 5 — a change to a built use case: 3 CFP changed, not 7

Example 2 runs in production: 6 CFP. The client now asks:
the member may add a second guest to a booking, and the limit message gets new wording.

| Step | Actor does | System does |
|------|------------|-------------|
| S1 | Picks a free slot, fills in name, phone, note and **the guests**, and submits | Checks the slot is still free. Checks the customer has fewer than 2 active bookings. Saves the booking **and its guests** and marks the slot as taken. Shows "Booked". |
| E2.1 | (customer already has 2 bookings) | Shows "**You have reached your limit of 2 bookings**" |

| Process | Step | Type | Object of interest | Data moved | Change |
|---------|------|------|--------------------|------------|--------|
| FP1 Book a slot | S1 | E | Booking | slot, name, phone, note | same |
| FP1 Book a slot | S1 | E | Guest | the guests | added |
| FP1 Book a slot | S1 | R | Slot | is it still free | same |
| FP1 Book a slot | S1 | R | Booking | the customer's active bookings | same |
| FP1 Book a slot | S1 | W | Booking | the new booking | same |
| FP1 Book a slot | S1 | W | Guest | the guests of the booking | added |
| FP1 Book a slot | S1 | W | Slot | marked as taken | same |
| FP1 Book a slot | S1, E1.1, E2.1 | X | Messages | "Booked" and both error messages | changed |

`UC-002@3 — 8 CFP, 1 functional process · change from v2: 2 added + 1 changed + 0 removed = 3 CFP`
`Check: 6 + 2 − 0 = 8`

**Too big (8):** the whole use case counted again, because "the form changed".
**Why it is wrong:** the six movements that are the same are built and run today. Only the two
new ones and the changed message are work.
**Too small (2):** the new message text left out as "only wording".
**Why it is wrong:** the text of an error message is part of its Exit. A changed text is a changed movement.

## Typical sizes

A use case that counts far above these is usually over-counted: check it against the examples.

| Kind of process | Usual size |
|-----------------|-----------|
| Show one thing, or a list | 1 to 3 CFP |
| Create or change one thing | 3 to 7 CFP |
| delete one thing | 1 to 3 CFP |
| A step that touches three or more objects of interest | 5 to 10 CFP |
