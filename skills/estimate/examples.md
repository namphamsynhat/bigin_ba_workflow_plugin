# Worked examples of the count

The `size-counter` agent reads these before every count. They show the right size and the common
ways a count grows too big. Examples 6 and 7 go further than the agent does. Example 6 is also for
the estimate skill: it prices one change request that changes three use cases. Example 7 is for
the solution and estimate skills, which read the code: the design decides how many built use cases
change, and a function that already handles the new data is not changed. The agent counts the
text it is given, and does not read code. Add your own below: a real use case, the count a person agreed, and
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

## Example 2 — create with two rules: 5 CFP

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

## Example 5 — a change to a built use case: 2 CFP changed, not 7

Example 2 runs in production: 6 CFP. The client now asks:
the member may add a second guest to a booking, and the limit message gets new wording.

| Step | Actor does | System does |
|------|------------|-------------|
| S1 | Picks a free slot, fills in name, phone, note and **the guests**, and submits | Checks the slot is still free. Checks the customer has fewer than 2 active bookings. Saves the booking **and its guests** and marks the slot as taken. Shows "Booked". |
| E2.1 | (customer already has 2 bookings) | Shows "**You have reached your limit of 2 bookings**" |

| Process | Step | Type | Object of interest | Data moved | Change | Cause |
|---------|------|------|--------------------|------------|--------|-------|
| FP1 Book a slot | S1 | E | Booking | slot, name, phone, note | same | |
| FP1 Book a slot | S1 | E | Guest | the guests | added | S1 |
| FP1 Book a slot | S1 | R | Slot | is it still free | same | |
| FP1 Book a slot | S1 | R | Booking | the customer's active bookings | same | |
| FP1 Book a slot | S1 | W | Booking | the new booking | same | |
| FP1 Book a slot | S1 | W | Guest | the guests of the booking | added | S1 |
| FP1 Book a slot | S1 | W | Slot | marked as taken | same | |
| FP1 Book a slot | S1, E1.1, E2.1 | X | Messages | "Booked" and both error messages | changed, small | E2.1 |

`UC-002@3 — 8 CFP, 1 functional process · change from v2: 2 added + 1 changed (1 small) + 0 removed = 3 CFP`
`Check: 6 + 2 − 0 = 8`

The message is `changed, small`: one thing changes in it, its text. It is still 1 CFP in the count.

**Too big (8):** the whole use case counted again, because "the form changed".
**Why it is wrong:** the six movements that are the same are built and run today. Only the two
new ones and the changed message are work.
**Too small (2):** the new message text left out as "only wording".
**Why it is wrong:** the text of an error message is part of its Exit. A changed text is a changed movement.

## Example 6 — one change request, three built use cases: 6 CFP changed, priced as 3

Three use cases run in production. The client asks (INT-031): a booking cancelled less than 24
hours before its slot costs a fee of half its price (new rule BR-009). The member sees the fee
before cancelling, the fee is kept on the booking, and staff see it in their booking list.

| Use case | In production | The request changes |
|----------|---------------|---------------------|
| UC-003 Cancel a booking (Example 3) | v2, 7 CFP | the booking shown names the fee; cancelling keeps the fee; "Cancelled" names the fee |
| UC-005 List the bookings, for staff | v1, 3 CFP | the list gets a fee column |
| UC-006 Cancel a booking for a member, by staff | v1, 4 CFP | cancelling keeps the fee; the message names the fee |

**The agents count, one per use case.** Each sees its own use case only, and returns every row:
the ones that are the same too. A table with only the changed rows cannot be checked.

| Use case | Process | Type | Object of interest | Data moved | Change | Cause |
|----------|---------|------|--------------------|------------|--------|-------|
| UC-003 | FP1 Show a booking | E | Booking | which booking | same | |
| UC-003 | FP1 Show a booking | R | Booking | the booking | same | |
| UC-003 | FP1 Show a booking | X | Booking | the booking, with the fee cancelling would cost | changed, small | BR-009 |
| UC-003 | FP2 Cancel a booking | E | Booking | which booking to cancel | same | |
| UC-003 | FP2 Cancel a booking | W | Booking | status cancelled, and the fee worked out by BR-009 | changed | BR-009 |
| UC-003 | FP2 Cancel a booking | W | Slot | marked as free | same | |
| UC-003 | FP2 Cancel a booking | X | Messages | "Cancelled", now with the fee | changed, small | BR-009 |
| UC-005 | FP1 List the bookings | E | Booking | which day | same | |
| UC-005 | FP1 List the bookings | R | Booking | the bookings of the day | same | |
| UC-005 | FP1 List the bookings | X | Booking | the list, with a fee column | changed, small | Booking.fee |
| UC-006 | FP1 Cancel for a member | E | Booking | which booking to cancel | same | |
| UC-006 | FP1 Cancel for a member | W | Booking | status cancelled, and the fee worked out by BR-009 | changed | BR-009 |
| UC-006 | FP1 Cancel for a member | W | Slot | marked as free | same | |
| UC-006 | FP1 Cancel for a member | X | Messages | "Cancelled for the member", now with the fee | changed, small | BR-009 |

```
UC-003@3 — 7 CFP, 2 functional processes · change from v2: 0 added + 3 changed (2 small) + 0 removed = 3 CFP · Check: 7 + 0 − 0 = 7
UC-005@2 — 3 CFP, 1 functional process · change from v1: 0 added + 1 changed (1 small) + 0 removed = 1 CFP · Check: 3 + 0 − 0 = 3
UC-006@2 — 4 CFP, 1 functional process · change from v1: 0 added + 2 changed (1 small) + 0 removed = 2 CFP · Check: 4 + 0 − 0 = 4
```

The write in FP2 of UC-003 is `changed`, not small: a field is added and a rule is applied, two
things. The count of the request is 3 + 1 + 2 = **6 CFP**.

**The estimate skill prices the request**, by `pricing.md`, next to this file.
It looks for rows of different use cases with the same cause, type and object of interest, and
asks the technical assessment whether one place in the code does the work:

| Cause, type, object | In | The assessment says | So |
|---------------------|----|---------------------|----|
| BR-009, W, Booking | UC-003, UC-006 | one place: `CancelBookingService.php:88` cancels for both | counted in UC-003, counted elsewhere in UC-006 |
| BR-009, X, Messages | UC-003, UC-006 | each has its own: the member's screen and the staff screen | counted in both |

The fee column of UC-005 has another cause. The exit of FP1 in UC-003 moves another object of
interest than the Messages exit of FP2. Both are counted where they are.

```
bigin size UC-003 --cfp 7 --added 0 --changed 3 --removed 0 --small 2 --elsewhere 0
bigin size UC-005 --cfp 3 --added 0 --changed 1 --removed 0 --small 1 --elsewhere 0
bigin size UC-006 --cfp 4 --added 0 --changed 2 --removed 0 --small 1 --elsewhere 1
```

With `small_change_weight: [0.5]`, `hours_per_cfp_change: [4]`, `hours_per_change: [2]` and every
change at `medium`:

| Change | Change CFP | Of which small | Counted elsewhere | Priced as | Hours |
|--------|-----------|----------------|-------------------|-----------|-------|
| UC-003 from v2 | 3 | 2 | 0 | 3 − 2 × 0.5 = 2 | 2 × 4 + 2 = 10 |
| UC-005 from v1 | 1 | 1 | 0 | 1 − 1 × 0.5 = 0.5 | 0.5 × 4 + 2 = 4 |
| UC-006 from v1 | 2 | 1 | 1 | 2 − 1 − 1 × 0.5 = 0.5 | 0.5 × 4 + 2 = 4 |
| The request | 6 | 4 | 1 | 3 | 18 |

**Too big (30 hours):** every row a full point and the rule counted in both use cases that apply
it: 6 × 4 + 3 × 2.
**Why it is wrong:** four of the six movements change in one thing only, and one place in the
code works out the fee for both ways of cancelling. It is written once.
**Too small (14 hours):** UC-006 left out, because "its work is done in UC-003".
**Why it is wrong:** UC-006 keeps its row. Its message is its own work, and it is tested and
released again: that is what `hours_per_change` pays for.
**Also wrong:** marking the two message rows as counted elsewhere because the cause is the same.
The same cause is not enough: one place in the code must do the work, and the assessment says so.
No code read → count the row in each use case, and say so in the report.

## Example 7 — the design decides the size: 11 CFP, not 72

A move can hold two services in one booking. The client asks: one booking, one service, one mover.
Cancel, change of date, edit, status and history are live, and each works on a whole **move**.

| | Design A: one move, two bookings | Design B: two moves, one booking each |
|---|---|---|
| Cancel, change, status, history | each needs "only one of the two" | work as they are |
| Change to built use cases | 20 use cases, 72 CFP, priced as 43.5 | 2 use cases, 11 CFP, priced as 8 |
| Hours at 2 per CFP | 102 | 16 |

**Before you count, ask of each live function: what does it work on?** Read it in the code. Here
cancel takes the move's id and cancels every booking in it. If the new data can have the shape the
function already handles, the function does not change: 0 CFP.

| Use case | Type | Object | Data moved | Change | Cause |
|----------|------|--------|------------|--------|-------|
| Confirm a booking | W | Move | one per service instead of one | changed, small | BR-001 |
| Confirm a booking | W | Booking | one per service; both or neither | changed | BR-001 |
| Cancel a move | W | Booking | cancelled | same | |

**Too big (102 hours):** a flow "the move has two bookings" added to every live use case, then counted.
**Why it is wrong:** the flows came from a design choice, not from the client. The client asked that
one service can be cancelled alone; design B gives that with no change to cancel.
**Also too big (45 hours for confirm):** review and confirm counted as a new use case.
**Why it is wrong:** they are live. Count the change to them: 9 CFP, priced as 7, 14 hours.
**Too small (16 hours and nothing else):** the unchanged functions left out of the report.
**Why it is wrong:** they get data in a new shape. List them under `To test again`, and add a
`Regression test` row to `Work no use case names`. A person prices it.

## Typical sizes

A use case that counts far above these is usually over-counted: check it against the examples.

| Kind of process | Usual size |
|-----------------|-----------|
| Show one thing, or a list | 1 to 3 CFP |
| Create or change one thing | 2 to 5 CFP |
| delete one thing | 1 to 2 CFP |
| A step that touches three or more objects of interest | 5 to 8 CFP |
