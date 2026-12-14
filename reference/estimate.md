---
hours_per_cfp: [2]
complexity_factors: [0.8, 1, 1.5, 2]
---

# Estimate settings

Two settings for every project that uses this plugin.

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
(`skills/estimate/architecture.md`), with evidence from the code.

- Hours of a use case = CFP × the factor of its level × `hours_per_cfp`.
- Empty, or not four values → the level is shown but every use case counts as 1.
- A use case with no level counts as `medium`.
- Keep `medium` at 1, so the rate stays "hours for one point of ordinary work". The rate learned
  from finished use cases is taken after the factor, for the same reason.
- The values here are a first guess. Correct them from your own finished work: compare the hours
  per CFP of your `high` use cases with your `medium` ones.

The rate covers what a use case describes. Set-up, deployment, data migration and project management
are outside it.
