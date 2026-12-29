# Bigin BA

A Claude Code plugin that keeps the development team's **second brain**: one folder of plain Markdown
that holds what the client said, what was decided, and what will be built.

It captures client communication and Jira tickets, turns them into use cases, rules, designs and
stories, and traces every line back to its source. AI does the writing. **A person approves.**

```
capture ─► extract ─► research ─► draft ─► approve ─► design ─► approve ─► stories ─► approve ─► build
 intake     signals   the field's  use cases (person)  screens +  (person)  epic +     (person)
                      knowledge    + rules             prototype            stories
                                        ▲                  │
                                        └── feedback ◄─────┘   a prototype is made early, from drafts
```

```
what the client said (signals)  +  what the field knows (domain pages)  →  use cases that read as if
an expert wrote them: the law named in the step, the cases a first build misses, screens made for
the place where the work is done.
```

## Install

```
/plugin marketplace add https://github.com/namphamsynhat/bigin_ba_workflow_plugin.git#v2
/plugin install bigin-ba@bigin
```

Version 2 lives on the `v2` branch. Version 1 (`bigin-ba-workflow-plugin`, last release 1.14.0) stays on
`main` and on the `v1` branch. A version 2 vault cannot be read by version 1, or the other way round.

To try a local copy: `claude --plugin-dir /path/to/this/folder`.

Needs Python 3.9 or newer (`python3`). For Jira intake, connect an Atlassian MCP server. For meetings,
connect Claude Meetings (or another transcript tool). For email, connect any mail tool. Without them, paste the text or give a file.
Domain research uses web search; without it, facts come from the model's memory and are marked so.

## Daily use

| When | Run |
|------|-----|
| Once per project | `/bigin-ba:setup` |
| New material arrived | `/bigin-ba:intake` — paste text, give a file, name Jira keys, or `sweep` |
| New notes are in, or "what now?" | `/bigin-ba:process` — turns the new notes into signals, use cases and rules without stopping, then asks you the open questions |
| Questions are waiting | `/bigin-ba:answer` — answer by choice; `process` starts it for you |
| A new project, a new feature, or "what does the law say about …?" | `/bigin-ba:research` — the field's knowledge, with sources; `process` runs it for you. Give it a report you already have: `/bigin-ba:research <file>` |
| Ready to review | `/bigin-ba:approve <feature>` — one session: answer by choice, read the review cards, decide |
| The client sends a template, a manual or a standard | `/bigin-ba:library <file>` — files it with a card, a text copy and an outline; give it the next revision the same way |
| "What did the client say about …?" | `/bigin-ba:ask <question>` |
| "How would we build this?" Before an estimate or a sprint | `/bigin-ba:solution <feature>` — reads the use cases next to the code: what is reused, what changes, what is new, the approach per use case, how hard each is, the decisions to make first |
| "How big is this?" Before a quote or a sprint | `/bigin-ba:estimate <feature>` — sizes every use case, draft or approved, runs `solution` to say how hard each one is to build in the code, and gives hours once your own past work gives a rate |
| A change request on something that is agreed or live | say which use cases run in production once (`bigin built <feature>`), then intake and `process` as always. The agent opens the request (`CR-###`) from what the client said, writes the change beside the agreed files, and `/bigin-ba:estimate` sizes only the change, with one total for the request. The client says yes → `/bigin-ba:approve CR-###`. The client says no → capture that, and `process` closes the request: the agreed files never changed |
| Build an MVP to show the client | `/bigin-ba:handoff <feature>` — a folder your development plugin builds from |
| "What would the client think of this?" | `/bigin-ba:client-view build Anna`, then `review UC-003 as Anna` |
| Before a demo or a sign-off call | `/bigin-ba:client-view rehearse UC-003 as Anna` — it plays Anna, you present |

The single steps, if you want to run one by hand: `/bigin-ba:extract`, `/bigin-ba:research`,
`/bigin-ba:draft`, `/bigin-ba:design`, `/bigin-ba:stories`.

## What the vault looks like

```
bigin.md                  project settings and contacts
INDEX.md                  generated: everything that exists, and what is waiting
00-inbox/                 INT-### notes — the source, word for word, plus its signals
01-requirements/
  GLOSSARY.md             the project's terms
  DOMAIN.md               the domain brief: the field, its people, its rules, what an expert checks
  domain/                 DOM-### — what the field knows about one topic, each fact with its source
  features/               one page per feature
  use-cases/              UC-### — one user goal each
  rules/                  BR-### — one business rule each
  entities/               the data dictionary
02-design/                UX-### — screens and flows; prototypes/<feature>.html
03-stories/               EP-###/ — an epic and its US-### stories
04-clients/               one profile per client person; reviews and rehearsal notes written as them
05-handoff/               generated build packs, one folder per feature
06-estimates/             one sheet per feature: the size and complexity of each use case, the changes to built ones, the technical assessment, the hours it took
07-library/               REF-### — reference documents: the client's templates, manuals, standards; files/ holds each revision and its text copy
```

## How review works

- **Nothing is guessed.** A missing fact becomes an open question with an owner: client, team or dev.
  `/bigin-ba:answer` asks you each one with its choices and writes your answer into the text. Or
  type the answer on its `A:` line, then run `/bigin-ba:process`.
  `bigin questions --owner client` lists what to send.
- **One question, one place.** A question about one use case sits in that use case. A question about
  several sits on the feature page and names them, so one answer there frees them all.
- **Few questions, visible assumptions.** Only a real decision becomes a question, at most 5 open
  per feature at one time, and each decision is asked once. When you cannot answer them all, choose
  "use the recommended answer for the rest" and the work goes on; the client confirms later.
  A detail with a sensible default is written as an assumption, with its reason, and you confirm the
  list when you approve. `bigin assumptions --owner client` prints the list to send.
- **The work never waits for a yes.** A default that changes how the client works is a proposal:
  "We plan to do X. Is that right?" The use case, design and prototype go ahead as proposed. Only the
  stories wait for the answer. `bigin questions --kind confirm` prints the yes/no list.
- **You read a card, not a file.** `bigin card UC-003` shows the summary, what changed since the last
  approval, the questions with their choices, and the assumptions. The steps that name a source are
  counted, not shown; the full text is one word away. Use cases and stories start with a summary.
- **Everything is traced.** Each step names its source (`INT-004 #3`). Each design and story names the
  use-case version it was built from. When a use case changes, `bigin status` lists what is now stale.
- **The AI thinks inside the client's business.** `/bigin-ba:research` reads the field: the people
  and where they work, the laws and standards, how the work is done, where products like this fail.
  It writes domain pages (`DOM-002 #4`, each fact with its source and a trust level) and one short
  brief with the questions an expert asks of any use case. Draft, design and the second reader ask
  those questions of the work. A step names the law it follows. Domain knowledge is background: it
  is never the source of a step, and when it differs from what the client said, the client is asked.
  Turn it off with `domain_research: off` in `bigin.md`.
- **Documents are kept whole, and read by part.** A template of the client, the manual of the
  system in use or a maker's manual is not a message. `/bigin-ba:library` files it in
  `07-library/`: a card (what it is, whose, which revision), the file with its hash, a text copy,
  and an outline of where each part is. A workbook gets its text copy from `bigin`: sheets, cells,
  formulas and input checks. Three kinds, three ways in: the client's own document gives signals;
  a manual of today is read when a feature needs it; an outside body's document gives checked
  domain facts. It is cited with its version (`REF-003@2 §21-51-00`), never alone as the source
  of a step. A new revision becomes version 2, and `bigin status` lists what still names version 1.
  A document we may not copy stays outside: the card records where it is and its hash.
- **Design is made for the people, and talks back.** A design starts from who uses the screens and
  where, follows a short list of screen rules, and walks each flow as its actor: does it arrive, is
  every screen earned, does it fix what hurt? What the walk finds about the requirements goes back
  to the use case as a question. The prototype collects the reviewer's notes ("Copy feedback"), and
  they come back through intake. With `design_from: draft` the prototype is made as soon as a use
  case has no open question, so feedback arrives before approval, not after.
- **Approval is yours.** Only `/bigin-ba:approve`, run by a person, sets `approved`. A change to an
  approved file sets it back to `draft`.
- **Size before hours.** `/bigin-ba:estimate` counts each use case in COSMIC function points, the
  same way every time. A draft is sized too, and is reported apart from the approved part as "not
  agreed yet". Hours appear only when a rate exists: from 5 or more of your own finished use cases,
  or from `hours_per_cfp` in the plugin's `reference/estimate.md`, set once for every project. Always
  a range, never one number.
- **The code counts.** The same size costs more where nothing alike exists yet. `/bigin-ba:estimate`
  runs `/bigin-ba:solution` on the `codebase` path of `bigin.md`: it writes how each use case can be
  built there, and scores it on seven drivers - reuse, reach, data, integration,
  logic, quality demands, state of the code - each with a `file:line`, and the level (`low` to
  `very-high`) multiplies the size by `complexity_factors`. The sheet also lists what the feature
  reuses and adds, the work no use case names, the decisions to make first and the risks.
- **A change is priced as a change.** A use case that runs in production is not work to do. When
  it gets a change request, `/bigin-ba:estimate` counts only the data movements the change adds,
  changes and removes, next to the size of the whole use case, with a rate of its own
  (`hours_per_cfp_change`) and a fixed part per change (`hours_per_change`). The use cases to test
  again are listed, not sized.
- **A small change is not priced as a full point, and shared work is priced once.** COSMIC counts a
  changed data movement as 1 point whether one field changes or all of it, and counts a rule that
  five use cases apply five times. The count stays standard. The hours come from a `Priced as`
  size: a movement where one thing changes weighs `small_change_weight` (0.5 until you set your
  own), and work that one place in the code does for several use cases is counted in one of them.
- **The estimate keeps its history.** A use case changes over time, before and after it is built.
  Each time one is counted at a new version, the sheet gets a line under `Estimate history`: the
  count before and now, the data movements added, changed and removed, the hours, and the Changelog
  lines that caused it. `bigin size UC-003` shows the history of one use case.
- **A change the client has not agreed is kept apart.** What the client asks to change in a use
  case or rule that is approved or live becomes a change request, `09-changes/CR-012-*.md`. The
  agent opens it while it extracts the email, the meeting or the ticket: only the client's own
  words open one, never a note of our team. The change is written into a proposed text beside each
  file, so the requirement, the build pack and the stories still show what is agreed. One request
  may touch many use cases in many features: `bigin change CR-012` shows each row it changes and
  one estimate for all of it. A yes merges it in, row by row, and two requests on one use case
  are decided apart. A no closes it, and nothing has to be undone.
- **A change written in place and turned down leaves no trace either.** `bigin` keeps the text of
  every approved version in `08-history/`. `bigin restore` puts it back as a new version, with its
  approval, and keeps the text that was taken out in case the client asks again.
- **Two rules that disagree.** A rule in one feature may say something else than a rule in another.
  `bigin near BR-012` lists the rules and use cases in every feature that may speak on the same
  subject. Draft and the second reader run it for every rule that is added or changed, and
  `bigin status` lists under `compare` the rules nobody has read this way yet. `bigin check` reads
  ids and links, not meaning: `ok` never says that two rules agree.
- **MVP.** `/bigin-ba:handoff` writes a build pack from the approved use cases: brief, use cases with
  full rule text, data, screens, acceptance scenarios, and the list of what may still change. It may
  go out with unconfirmed proposals. Point any development plugin at its `README.md`.
- **Hand-off.** A story holds its flow, screens, full rule text and acceptance criteria. Give the file
  to the developer or their coding agent.

## What is inside the plugin

| Path | What |
|------|------|
| `skills/` | sixteen skills: `setup` `intake` `library` `extract` `research` `draft` `answer` `approve` `design` `stories` `handoff` `process` `ask` `client-view` `solution` `estimate` |
| `agents/` | `signal-extractor` (reads one note) · `domain-researcher` (researches one topic of the field) · `spec-reviewer` (independent second reading) · `client-reviewer` (reads the work as one client person) · `size-counter` (counts the size of one use case) |
| `reference/rules.md` | the one rulebook every skill and agent reads |
| `reference/estimate.md` | the team's hours per size point and its complexity factors, set once for every project |
| `templates/` | one template per file type |
| `bin/bigin` | the helper command: ids, file copies, checks, status, approval, estimates, change requests. No AI. `bigin --help` |
| `lib/biginlib/` | the code of the helper, one module per topic. `__init__.py` lists them in reading order; start at `cli.py` |
| `hooks/hooks.json` | after each write to a vault: check the file, refresh `INDEX.md` |
| `tests/` | `python3 -m unittest discover tests` |

To change how the plugin behaves, edit `reference/rules.md` first: it is the single source of the rules.

See [NOTES.md](NOTES.md) for what changed from version 1 and what is still open.
