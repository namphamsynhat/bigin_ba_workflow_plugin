# The section in the sheet

In `06-estimates/<feature>.md`, replace everything under `## Technical assessment`, up to
`## Measurements`, with this. Keep it short: a developer must be able to check it in ten minutes.

````markdown
## Technical assessment

_Assessed <date> against `<codebase>` at commit `<short hash, if it is a git repository>`._

### How the feature meets the code

- **Stack:** <languages, frameworks, database, hosting: what the code shows>
- **Touches:** <the containers and modules that change, each with its path>
- **Reuses:** <what exists and is used as it is, each with its path>
- **New:** <the parts that do not exist yet>

```mermaid
C4Container
  <only the containers this feature touches, the new ones marked "new">
```

### Approach and complexity

#### UC-###@<version> — <level> (<total>)

1. <a line of the approach> — `src/booking/form.tsx`
2. <…> — `new: src/booking/waitlist/`

| Driver | Score | Evidence |
|---|---|---|
| Reuse | 1 | closest: `src/booking/list.tsx:40` covers the list, not the form |
| … | | |

<one line: what makes this use case hard, or why it is not>

#### UC-###@<version>, change from v<n> — <level> (<total>)

<the same block for a change to a built use case: the approach and the scores of the change only>

**To test again:** <the built use cases and screens that share code or data with the change and are
not changed, each with the path they share> | none

**Already in the code:** <each step the change adds or words again: `S4 — not there` · `S4 — there,
must change: file:line, the check that fails` · `S4 — there, works as it is: file:line`> | none.
The estimate prices at nothing only the steps that work as they are.

**Work shared by several changes:** <for each cause that changes more than one use case - a rule,
an entity field: `BR-### — one place, file:line` or `BR-### — each use case has its own code:
file:line, file:line`> | none. The estimate prices a cause with one place once.

### Work no use case names

| Work | Why it is needed | Needed by | Evidence |
|---|---|---|---|
| <a migration, a refactor that must come first, a new environment, a missing test base, an upgrade> | | UC-### | `file:line` |

_Not in the size and not in the hours. A person prices each row._

### Decisions to make first

| Decision | Options | Recommended, and why | Waits on it |
|---|---|---|---|
| <a technical choice that changes the work: where a thing lives, which library, sync or queue> | <2 or 3> | | UC-### |

### Risks and unknowns

- <what could not be read or verified, each doubt from the scoring, each question whose answer would change a score, and what a short trial would settle>
````

Leave a heading with `None.` when it has nothing. Replace the block of a use case that was assessed
again; keep the others.
