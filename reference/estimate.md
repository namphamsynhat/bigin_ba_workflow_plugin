---
hours_per_cfp: [2]
complexity_factors: [0.8, 1, 1.5, 2]
hours_per_cfp_change: []
hours_per_change: []
small_change_weight: [0.5]
---

# Estimate settings

Five settings for every project that uses this plugin.

`hours_per_cfp` is how many hours your team needs for one COSMIC function point: a low and a high
value, for example `[2, 5]`. One value, `[3]`, gives no range. Take it from your own finished work:
total hours divided by total CFP. Do not copy a figure from a book or from another company.

- Empty → `bigin size` reports size only, with no hours.
- Set → hours are the size times this rate, shown as low, likely and high.
- A project with 5 or more finished use cases of its own (`bigin size UC-### --actual <hours>`) uses
  its own rate and no longer reads this one.

`complexity_factors` is what the size of a use case is multiplied by before the rate is applied:
four values, for `low`, `medium`, `high` and `very-high`. The level says how hard the use case is to
build in the product's code. `/bigin-ba:estimate` sets it from seven scored drivers
(`skills/solution/scoring.md`), with evidence from the code.

- Hours of a use case = CFP × the factor of its level × `hours_per_cfp`.
- Empty, or not four values → the level is shown but every use case counts as 1.
- A use case with no level counts as `medium`.
- Keep `medium` at 1, so the rate stays "hours for one point of ordinary work". The rate learned
  from finished use cases is taken after the factor, for the same reason.
- The values here are a first guess. Correct them from your own finished work: compare the hours
  per CFP of your `high` use cases with your `medium` ones.

## Changes to what is already built

A use case that runs in production (`bigin built`) is not sized as work to do. When it gets a change
request, only the change is sized: the data movements added, changed and removed.

`hours_per_cfp_change` is the hours for one changed CFP: a low and a high value, like `hours_per_cfp`.
A change to live code has its own rate. It usually costs more per point than new work: the code must
be understood first, and the whole use case is tested again, not only the part that changed.

- Hours of a change = its `Priced as` size × the factor of its level × `hours_per_cfp_change`, plus `hours_per_change`.
- Empty → the rate of new work is used, and the report says so. Set it as soon as you can, from your
  own finished changes: total hours divided by total changed CFP.
- A project with 5 or more finished changes of its own (`bigin size UC-### --actual <hours>` on a
  change) uses its own rate and no longer reads this one.

`hours_per_change` is the hours every changed use case costs whatever the size of its change:
reading its code and testing it again. One value, or a low and a high one. Empty → nothing is added.
Without it a small change is priced too low: a change of 1 CFP is never one hour of work. A request
that changes three use cases gets it three times, so keep out of it what a request costs once, such
as the release: a person adds that.

`small_change_weight` is what a small change to one data movement counts, next to 1 for a full one.
By the COSMIC rule a changed movement is 1 CFP whether one field changes or all of it, so a change
request made of small edits is priced too high. The count stays as it is; the hours are taken from
the `Priced as` size, where each small changed movement weighs this much.

- A changed movement is small when one thing changes in it: one field, one check, one calculation,
  one rule, or the text of a message. The `size-counter` agent marks it.
- Empty → 1: a small change is priced like any other.
- `0.5` is a first guess. Correct it from your own finished changes.

One request can change several use cases, or several steps of one, through the same rule or the same
field. When one place in the code does that work, it is priced once: in the first row, and `Counted
elsewhere` in the others. A change counted before version 2.9.0 has no marks: it is priced in full
and `bigin size` lists it as not marked until it is counted again. Every use case still gets
`hours_per_change`, because each is tested again.

A use case can get a new flow for something the code already does: the function is there and
handles the new data as it is. The technical assessment names such a step with its line of code,
and its movements are recorded as `Counted elsewhere` too: counted, and priced at nothing.

The rate covers what a use case describes. Set-up, deployment, data migration and project management
are outside it.
