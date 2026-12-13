# UX method

A design can show every step of every use case and still be hard to use. These four parts are what
make it good for the people who will use it. They add no feature: what the system does is decided
by the use cases.

## 1. Start from the people

Before the first screen, fill `## Who uses it, and where` in the design file. One line per actor:

```
- Line mechanic — on the ramp beside the aircraft, a tablet, gloves, engine noise, called away often
  (DOMAIN.md; INT-001 #14) → large targets, a choice in place of typing, and work that is still
  there after an interruption.
```

- Take the conditions from the domain brief ("The people, and where they work"), the feature page
  ("How it works today") and the signals. Name the source of each.
- Every line ends with `→` and what it means for these screens. A condition that changes nothing is
  left out.
- No source says where or how a role works → write `not stated` and design for the `platform`. If it
  would change the layout, list your guess under `## Assumptions`.
- List the feature's pain points here too, one line each with its source. Part 3 checks each one.

## 2. Screen rules

Apply these to every screen. Each is a decision about layout or wording, so none needs a question.

| Rule | In practice |
|------|-------------|
| One main action | Each screen has one main action: the actor's next step in the use case. Everything else is quieter |
| Say what happened | After every action the screen says what the system did and what comes next |
| Prevent, then report | Offer a choice in place of free text where the values are known. Block an action before it fails, and say why it is blocked |
| An error helps | An error state says what went wrong in the user's words and what to do now. It keeps what the user typed |
| Nothing to remember | What a step needs from an earlier screen is shown again, not left to memory |
| A way back, a way out | Every screen can go back one step and out to a known place. Work in progress is kept or the user is warned |
| Show before it is final | An action that cannot be undone (sign, send, delete) first shows what will happen and to what |
| Empty is a state | An empty list says what belongs here and how to start |
| Their words | Labels use the Term from `GLOSSARY.md` and the client's own words. No system names, no ids |
| Who said it | Where the system proposes something (a draft, a suggestion, a diagnosis), the screen shows it is a proposal and where it came from, when a use case or rule covers that. If none does, it is a gap for the requirements |
| Fit the place | Follow part 1: the device, the size of targets, light, noise, one hand, a weak connection |
| Readable by all | Text contrast of 4.5:1 or better, touch targets of 44 px or more, a label on every input, a visible focus, and never colour alone to carry meaning |
| Fit the platform | `mobile`: one column, the main action within reach of the thumb, at most 5 top-level places. `web`: the main action in the same place on every screen |

## 3. Walk each flow as its actor

After every screen exists and before the prototype, take each line of `## Flows` and walk it, screen
by screen, as the actor in the conditions of part 1. Ask five things:

1. **Does it arrive?** The flow ends where the use case's `After` says. Every error path lands on a
   screen or a state that exists.
2. **Is every screen earned?** On each screen the actor does something they could not do on the one
   before or after. A screen they only pass through is merged.
3. **Can they get back?** From each screen there is a way back and a way out.
4. **Does it start where the actor is?** The first screen can be reached from where the trigger of
   the use case finds them.
5. **Does it fix what hurt?** For each pain point of part 1, and each line of "Where products like
   this fail" in the domain brief that touches this flow: name the screen and the moment where the
   actor no longer meets it. "The list is sorted by date" does not answer "I can never find what I
   worked on yesterday".

Question 5 is the one nobody catches: a flow that shows every step reads as complete, whether or not
it makes the person's day better.

**Fix what is already decided. Ask about the rest.**

| You may change, in place | You may only ask or note |
|--------------------------|--------------------------|
| the order of screens in a flow | a screen, field or action no use case grants |
| which screen an action leads to | a pain point the flows cannot fix as the use cases stand |
| the order of things on a screen | a flow that is long because a rule makes it long |
| a label that misleads | anything that changes what the system does |
| a state a flow reaches and the screen did not list, when a rule or an error flow covers it | |

Never shorten a flow by dropping a step a rule requires. Never draw the missing screen here: the
review then grades what it just built.

Write one row per flow in `## Flow review`:

```
| Flow | Actor | Screens to goal | Fixes | Verdict |
|------|-------|-----------------|-------|---------|
| UC-001 Report a squawk | Pilot | 3 | "writes it twice" (INT-001 #9) — on Review | sound |
| UC-004 Sign the entry | Mechanic | 4 → 2 | — | improved — two confirm screens merged into one |
| UC-006 Reassign work | Lead | 2 | "nobody knows who has it" (INT-003 #2) | gap → Q2 |
```

- `sound` only when you found the moment each pain point in `Fixes` is fixed.
- `improved — <what changed>`: say what, so a person can compare it with what they read before. The
  `## Flows` line must show the change too.
- `gap → Q<n>` or `gap → A<n>`: points at a question or an assumption that exists in this file.
- Walk each flow once. Do not review your own fixes a second time.

## 4. What the design tells the requirements

Walking the screens finds things no one sees in a table of steps. When a finding changes what the
system does, it goes back to the requirements, never into the screens in silence:

| The design shows | Do |
|------------------|----|
| a step is missing, or two steps are in an order no person would follow | a question on the design with `(ref: UC-003)`, `owner: team` — or `client` when it changes how their people work |
| a pain point no flow can fix | a question on the design with `(ref: <the use cases>)`, with the ways to fix it as `Options:` |
| a field a screen needs and no entity has | an assumption on the design `(owner: team)`; name the entity |
| a rule that makes a flow long or blocks the user with no way on | note it in the report under "for the requirements". Do not ask unless it stops the flow |

Sort each as rules section 5 says, and keep the feature at 5 open questions or fewer. Name them
all in your report under **for the requirements**.

## Feedback from the people who review

The prototype collects the reviewer's notes, screen by screen (see [prototype.md](prototype.md)).
The reviewer copies them and they enter through `/bigin-ba:intake`, like any other source. Extract
then splits each remark: a change to what the system does becomes a `requirement` or `rule` row and
goes to the use case; a remark on look, layout, wording or order becomes a `design` row and comes
back here. On the next run, use every `design` row that is `new`, and name it in the Changelog line.
