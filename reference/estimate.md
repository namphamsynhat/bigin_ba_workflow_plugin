---
hours_per_cfp: [2]
---

# Estimate settings

One setting for every project that uses this plugin.

`hours_per_cfp` is how many hours your team needs for one COSMIC function point: a low and a high
value, for example `[2, 5]`. One value, `[3]`, gives no range. Take it from your own finished work:
total hours divided by total CFP. Do not copy a figure from a book or from another company.

- Empty → `bigin size` reports size only, with no hours.
- Set → hours are the size times this rate, shown as low, likely and high.
- A project with 5 or more finished use cases of its own (`bigin size UC-### --actual <hours>`) uses
  its own rate and no longer reads this one.

The rate covers what a use case describes. Set-up, deployment, data migration and project management
are outside it.
