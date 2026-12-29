# Rewrite notes

Version 2.0.0, a full rewrite of `bigin_ba_workflow_plugin` 1.14.0. It lives on the `v2` branch;
version 1 stays on `main`, on the `v1` branch and in the `v1.14.0` release.

## What changed, and why

| Version 1 | Version 2 |
|-----------|-----------|
| 17 skills, 9 agents, 14 role cards, 19 convention files, 16 stage guides | 16 skills, 5 agents, 1 rulebook (`reference/rules.md`) |
| A 20,000-line Python engine: change sets, ledger, worklists, migrations | One small helper (`bin/bigin`, 1,300 lines at first; since 2.11.1 a package of 15 modules in `lib/biginlib/`): ids, file copies, checks, status, approval |
| Rulebook copied into every project (`_bigin/`), with an upgrade skill | Rules stay in the plugin. A plugin update needs no project upgrade |
| Signals kept twice (note table and feature Signal Log) | Signals kept once, on the intake note |
| Hub tables kept in sync by the engine | One generated `INDEX.md` |
| Review cards, estimate sheet, build pack, Jira paste text | The story file is the hand-off: it holds everything those held |
| Open Design for prototypes | One self-contained HTML file per feature, no extra tool |

The ideas kept from version 1: capture word for word, never guess, questions with an owner, permanent
ids, a trace from every line to its source, "AI assumed" lists, stale flags, delta stories, Jira as a
living read-only note, and approval only by a person.

## Checked

- `python3 -m unittest discover tests` — 48 tests pass (ids, file copy, checks, questions, approval,
  status, stale, hook).
- `claude plugin validate .` — passes.
- Plugin facts (`bin/` on PATH, `${CLAUDE_PLUGIN_ROOT}` in skill text, hook output, frontmatter fields)
  were checked against the current Claude Code docs.

## Test run on FlightFault (2026-11-21)

A fresh version 2 vault, fed with five real sources from the FlightFault project: the first meeting,
the client's workflow spec, a BA review note, the BA's answers, and the demo call transcript. Each skill
ran in its own headless Claude Code session with only this plugin loaded. The FlightFault folder was
only read.

| Step | Result |
|------|--------|
| setup | Vault created, `bigin.md` filled. `bigin` was on the PATH. |
| intake | 5 notes. Speakers matched to contacts. It found by itself that one speaker is on the client side. |
| extract | 477 signals, 18 features proposed, 40 questions, 7 real conflicts found. A script confirmed that all 477 quotes are in their source word for word. About 14 minutes. |
| draft (one feature) | 2 use cases, 3 rules, every step sourced, 17 questions. About 6 minutes. |
| answer round | I typed 2 answers and ran `next`. One answer was written into 2 use cases and 1 rule. |
| client-view build | A profile of the client lead: 10 principles, 2 changes of mind, 12 unknowns, all sourced. |
| client-view review | UC-002 read as the client lead: "sign-off with changes", 5 issues, each with their own quote, 6 "I would ask" points. |
| design | 2 screens and a clickable prototype for the one approved use case, 7 questions. The reviewer agent caught that "Fix now" was styled as the main button, against a rule. I did not open the prototype in a browser. |
| stories | 1 epic, 3 stories with acceptance criteria and full rule text. The check caught 2 questions asked again that the use case had already answered. |

To get an approved use case for the last two steps, I closed its questions with a dummy test answer and
ran `bigin approve` myself. The whole run cost about 35 USD of model use; extract was 12 of it.

What the test changed in the plugin:

1. **Files are copied, not retyped.** The first intake made the AI retype a 29 KB transcript. Now
   `bigin new int --file` copies the file into `00-inbox/files/` and the note links to it.
2. **Raw text is not checked.** Source text that names ids (`UX-012`) no longer causes check errors.
3. **Quotes are checked.** `bigin check` warns when a signal's quote is not in its source.
4. **Questions have one home.** See rules section 5: a question on the feature page names the use
   cases it holds, an answer is "applied" by draft, and approval waits for both.
5. **`bigin status` is short.** It shows counts per feature, not every row.
6. **`design` signals no longer keep `draft` busy for ever.**

Seen in the test, not changed:

- **Many questions — fixed and re-tested.** The first draft of one feature asked 24 client questions
  for 2 use cases. Rules section 5 now makes the AI sort every gap first: park it, assume it with a
  reason, or ask. At most 5 client questions per file. The same feature, drafted again: 1 question,
  12 written assumptions (6 for the client to confirm, 6 team calls) and 5 parked items. The risk is
  now the other way: read the assumptions when you approve, because approving confirms them.
- **Proposals to confirm (added after the test, 2026-11-21).** A middle level between a question
  and an assumption: our default is written into the text and the client only says yes or no. An
  unanswered proposal warns at approval and stops only the stories, so the requirement, design and
  prototype can go to the client first. At review, a person may also give a working answer to an open
  question, which turns it into a proposal. The same feature drafted again: 1 open question, 3 proposals, 20 assumptions; the use case
  with only proposals could be approved, with a warning. Design and stories were not re-run. Two
  small things this run showed, not fixed: a parked signal has no status of its own, so the AI wrote
  two "not in the first build" rules to hold it; and `A1` names both an assumption and an alternative flow.
- **Fewer questions, asked once (added 2026-12-11, version 2.1.0).** The team said the plugin asks
  more questions than they can answer, and asks some twice. Now:
  - The limit is 5 open questions per feature at one time, over all its files and all owners (it was
    5 client questions per file). `bigin status` lists a feature that is over under `trim`, and
    `/bigin-ba:process` moves the least important ones down to proposals or assumptions.
  - `bigin questions --alike` lists pairs that may ask for the same decision in other words; the
    skills merge them before a person is asked. The old check only caught nearly identical wording.
  - `/bigin-ba:answer` offers "only the must-ask ones" and "use the recommended answer for the rest".
    The recommended answer becomes a working answer, so the question turns into a proposal: the
    work goes on, and only the stories wait for the client's yes.
  - `(must)` marks a question about money, law, safety, who may do what, or two sources that
    contradict. It is never cut by the limit and never gets a default.
  - `(risk: high)` marks an assumption that is costly if wrong. The review card lists these first,
    and `/bigin-ba:approve` asks about each one. This is the guard for the three points above:
    people tend to accept a written default without reading it.
  - Not tested on a real vault yet. The limit of 5 is a choice, not a measured number. An existing
    vault will show `trim` lines on its first `bigin status` after the update.
- **Build pack for an MVP (added 2026-11-23).** `/bigin-ba:handoff <feature>` and `bigin pack` write
  `05-handoff/<feature>/` from the approved use cases and can copy it into the code repository. It is
  not tied to one development plugin: the pack is plain Markdown with a `README.md` that lists the
  files and what they were built from. Once a plugin is chosen, add its import format if it needs one.
- **Less to read at review (added 2026-11-23).** Developers said the files are too long to read. Now:
  a review card (`bigin card`) shows only what needs a person; use cases and stories start with a
  summary of at most 120 words; questions carry answer choices; `/bigin-ba:approve <feature>` reviews
  a whole feature in one session. The risk: a person approves steps they did not read. The card says
  how many, and the second reader checks the summary against the details.
- **Client profile reads as knowledge (changed 2026-11-23).** The first profile of the client lead read
  like working notes: every remark with its timestamps, counts of how often, and notes on the
  transcript. Now the profile starts with `## In short`, each line is a conclusion with a short source,
  each principle says what it means for our work, and working notes go in the chat report. The
  profile in the test vault was rewritten by hand to the new shape; `client-view build` was not re-run.
- **Client view: fresh reader, rehearsal, hand-offs (added 2026-12-01).** Three changes, none run on a
  real vault yet. The review is now written by the `client-reviewer` agent, which gets only the
  profile and the target, so the session that drafted the work no longer reviews it. A new
  `rehearse` mode plays the client person turn by turn before a meeting and writes rehearsal notes;
  each turn names its principle, and what the profile cannot support is marked "ask the person". The
  profile now records what the person does not decide and who does. The idea of talking to a persona
  came from the Talk to Anyone plugin; its web research and its "stay in character" rule were left out.
- **Client profile: principles that carry over (changed 2026-12-08).** A profile built on a real vault
  gave ten "principles" that were mostly decisions on one topic, such as one partner's loan limit.
  They could not be used to review another feature. Now a principle is the question the person asks
  of any work: it names no feature, partner or amount, it must show on two topics, and it is tested
  against a decision that was not used to write it. At most 7. Decisions on one topic, rejections
  and changes of mind moved to `Positions on record`, used only when the work touches the topic.
  New sections: `When principles pull apart` and `What changes their mind`. The review starts with a
  principle check. `client-view rebuild <person>` rewrites an old profile. Not run on a vault yet.
- **Domain knowledge and a UX pass (added 2026-12-13, version 2.2.0).** A comparison of the
  version 1 and version 2 use cases of FlightFault showed two gaps: version 2 cited the regulation
  4 times in its use cases where version 1 did 37 times, and it had no design input. Now:
  - `/bigin-ba:research` gathers what the field knows into domain pages (`DOM-###`, one fact per
    row with source and trust) and one brief, `01-requirements/DOMAIN.md`. The `domain-researcher`
    agent reads one topic on the web. `bigin status` has a `research` line, between extract and
    draft: the whole project first, then each feature no page names.
  - Rules section 9 keeps the line: a domain fact is never the source of a step. It names the law
    a step follows, is the reason for an assumption, and shows what to ask. A `checked` fact that
    differs from what the client said becomes a must-ask question. Version 1 mixed research into
    the use cases, and that is where many of its 192 questions came from.
  - The brief holds at most 7 questions an expert asks of any use case. Draft, design and the
    `spec-reviewer` put them to the work. This is the same idea as the client profile's principles.
  - Design: `skills/design/ux.md` adds who uses the screens and where, screen rules, and a walk of
    each flow as its actor (taken from version 1's flow review). Findings about the requirements go
    back as questions with `(ref: UC-###)`. The prototype collects notes and gives them as text
    for intake. Extract splits prototype feedback: behaviour to the use case, look to the design.
  - `design_from: draft` in `bigin.md` designs a use case once no open question holds it. New
    vaults get it. A vault without the line keeps the old order (design after approval).
  - Not run on a real vault yet. Open points: research cost and how good the facts are; whether
    7 questions and 6 topics are the right limits; the first `bigin status` of an old vault shows
    a `research` line, and `/bigin-ba:process` will then run research and reread the drafts.
    Set `domain_research: off` to stop that. A domain page is not approved by a person: the guard
    is the trust column and the assumption list on the review card.
- **Many features.** Extract proposed 18 features for this project (version 1 had 13). The skill asks
  the person before it creates a feature; in the test I told it not to ask.
- **Cost.** Extracting two long sources (a 400-line spec and a 47-minute call) is the expensive step.

## Not checked — please test

1. **Jira.** `skills/intake/jira.md` names no specific MCP tool, so it works with whichever Atlassian
   server is connected. It has not been run against your Jira.
2. **Meetings.** `skills/intake/meetings.md` has exact steps for Claude Meetings, written from its tool
   descriptions but not run on a real meeting. The test used transcript files.
3. **Email sweep.** Version 1 had exact steps for Outlook and Spark. Version 2 says "use the connected
   mail tool". If the sweep is unreliable, add a short file next to `jira.md`.
4. **Windows.** `bin/bigin` is a Python script with a `#!` line. It works on macOS, Linux and Git
   Bash. Plain `cmd.exe` may need a `bigin.cmd` wrapper.
5. **`/bigin-ba:approve` as a conversation.** The test approved with `bigin approve` directly.
6. **Client view rehearsal and the `client-reviewer` agent.** Written, not run. Check that a rehearsal
   stays sourced over a long conversation, and that the agent's review is as good as the old one.

## Decisions I need from you

1. **Old projects.** Version 2 cannot read a version 1 vault (new folder names, new file layout).
   Options: keep old projects on version 1, or I write a one-time converter. Which do you want?
2. **Design before approval.** Version 1 designed from draft use cases. Since 2.2.0 this is the
   setting `design_from`: `draft` in new vaults, `approved` when the line is missing. Say if the
   default should be the other way.
3. **Jira gate.** Version 1 blocked approval until the ticket reached "Ready for Dev". Version 2 only
   warns (`jira_ready_statuses`). Say if it should block.
4. **Name.** The plugin is `bigin-ba`, so commands read `/bigin-ba:intake`. The marketplace is `bigin`.
5. **Model per agent.** Version 1 fixed every agent to Sonnet. Version 2 uses the session's model.

## Estimate (added 2026-12-10)

The estimate sheet is back, in a different shape. Version 1 asked a developer to fill hours by hand.
Version 2 counts size from the use case and learns the hours.

- `bigin size` counts steps, flows and rules of every use case, **draft or approved**. The two parts
  are totalled apart, and a draft lists what may still change. Nothing is multiplied for doubt.
- `/bigin-ba:estimate` has a `size-counter` agent count each use case in COSMIC function points by
  one fixed procedure (`skills/estimate/cosmic.md`) and worked examples (`examples.md`), and keeps `06-estimates/<feature>.md`.
- Hours come only from the team's own data: 5 or more finished use cases in the vault, or
  `hours_per_cfp` in the plugin's `reference/estimate.md`, one setting for every project. No rate, no hours. The range is the lowest and highest rate seen.
- Why this shape: the research found that borrowed rates do not transfer, that the adjustment
  factors of Use Case Points add little, that people's ranges are too narrow, and that an agent can
  count COSMIC from full use cases when it follows a fixed procedure.

Not done, and not tested on a real vault: the agent's count has not been compared with a person's
count or with real hours. `Built by` is recorded but the rate does not yet split person and agent work.
Story points, planning poker and throughput forecasts are left out.

## Estimate reads the code (added 2026-12-15, 2.3.0)

The estimate counted size from the text only, so two use cases of the same size got the same hours
whatever the code looked like. Now it has a second step.

- `/bigin-ba:estimate` runs `/bigin-ba:solution` on the `codebase` path, once per feature. Since
  2.5.0 this is a skill of the plugin, so the team sees by its name what it does: it reads the use
  cases next to the code and writes the technical approach. It can be run by hand before an
  estimate. 2.3.0 called the outside skill `senior-solution-architect`, and 2.4.0 copied that skill
  to `~/.claude/skills/` at setup; both are gone. Its way of working (discover first, one container
  diagram, alternatives for every new technology) is kept in `skills/solution/SKILL.md`. Nothing
  needs installing: the skill comes and upgrades with the plugin. A copy that 2.4.0 left in
  `~/.claude/skills/senior-solution-architect` is no longer used and can be deleted.
- Each use case is scored 0 to 2 on seven drivers, each with evidence. The total gives a level:
  `low`, `medium`, `high`, `very-high`. `bigin size UC-### --complexity <level>` records it in a new
  `Complexity` column, with the version, and marks it `(stale)` when the use case changes.
- Each use case also gets its approach: three to seven lines, each naming where the work lands.
- Hours = CFP × `complexity_factors` of the level × the rate. The factors are in
  `reference/estimate.md`: `[0.8, 1, 1.5, 2]`. **These four numbers are a first guess, not data.**
  Correct them from finished work. The learned rate is taken after the factor.
- The sheet gets `## Technical assessment`: stack, what is touched, reused and new, one container
  diagram, the scores, the work no use case names (listed, never priced), decisions to make first,
  risks. A sheet from before 2.3.0 is still read; the column appears on the next run.
- No `codebase` → scored from the requirements by a fixed column, and the report says no code was read.
- This steps back a little from "the adjustment factors of Use Case Points add little": those were
  generic project factors. These are per use case and tied to lines of code. Not yet checked against
  real hours.

## The library (added 2026-12-21, 2.6.0)

The vault had two places for a file: `00-inbox/files/` (a message, read whole into signals) and
`01-requirements/domain/files/` (a research report). Neither fits a document people look things up
in: the client's Excel template, the manual of the system in use, the maker's fault isolation manual.

- `07-library/` holds one card per document (`REF-###`), and `files/REF-###/v1/` holds the document
  and its text copy. `/bigin-ba:library` files it, makes the text copy and writes the outline.
- `bigin new ref` and `bigin attach REF-###` copy the file, record a hash, and add a block to the
  note that delivered it, so rule 8 (new information enters through intake) still holds.
  `--outside` copies nothing and records where the file is: for a document we may not copy.
- `bigin` writes the text copy of a workbook itself, from the standard library: sheets, cells,
  formulas, merged cells, input checks, named ranges. Other formats are converted by the skill with
  a tool that is installed (`docling`, `markitdown`, `pdftotext`), or read page by page.
- 2.7.0: `bigin tools` lists these three tools as installed or missing, with the install command
  for the machine (`uv`, then `pipx`, then `pip`; `brew`, `apt-get` or `dnf` for Poppler). Setup
  installs `markitdown` and `pdftotext` when missing, without asking, and asks before `docling`
  because it is a large download. Not tested: the install on Windows, on Linux, and of `docling`.
- Rules section 10 keeps the two ways into a use case as they were. A `client` document gives
  signals. An `as-is` document is read when a feature needs it. An `authority` document gives
  `checked` domain facts. A citation holds our version: `REF-003@2 §21-51-00`.
- `bigin check` reports a filed file whose hash changed, a card that lists a missing file, a step
  whose only source is a library document, and a citation of an older version. `bigin status` has a
  `library` line (a card with no kind, no outline or no text copy) and lists old citations under
  `refresh`. Quotes of a signal are checked against the text copy.
- The build pack gets `references.md`, and the files of `client` documents.
- An old vault: run `bigin init` once; it adds the folder and changes nothing else.

Not tested on a real vault. Open points:

- **How good a converted PDF is.** Secondary sources report that `docling` keeps tables far better
  than `markitdown`; we did not measure it. Try both on one chapter of a real manual.
- **The workbook copy** does not show dates as dates, charts, colours, macros, or the input checks
  some newer workbooks keep in an extension part.
- **Licence.** No source was found for the copying terms of a maker's manual. The skill files a
  document marked proprietary with `--outside` unless a person says we may keep a copy. Check the
  manual's front matter or the client's agreement.
- **Size in git.** A large PDF in the vault makes the repository heavy. Use `--outside`, or Git LFS.
- **A revision of a big manual.** The skill compares two text copies to say what changed. For a
  manual of thousands of pages, use the maker's own list of changed pages where there is one.
- The hash of each library file is compared by `bigin check`, not by the hook after every write:
  hashing large files on every write would be slow.

## Change requests on what is live (added 2026-12-23, 2.8.0)

The estimate counted a use case again as a whole when its version changed. For a use case that
runs in production that prices the whole thing a second time. And when the client turned the quote
down, the change was already written into the use case, with no way back but retyping.

- `built_version` on a use case is the version in production. A person says so: `bigin built
  <UC-### or feature>`. Recording the hours of an approved use case sets it too.
- A built use case is left out of the hours. A newer version of it is a change: the `size-counter`
  agent reads the text in production and the text now, and returns the data movements added,
  changed and removed (COSMIC Measurement Manual, rule for the size of a change). The sheet keeps
  both sizes: the whole use case after the change, and the change, in a table of its own.
- A change has its own rate, `hours_per_cfp_change`, and a fixed part, `hours_per_change`, both in
  `reference/estimate.md` and both empty at first. Empty → the rate of new work is used and the
  report says the number is likely too low. Five finished changes with hours replace the setting.
- `/bigin-ba:solution` scores the change only and lists the built use cases to test again.
- `bigin` keeps the text of every approved version in `08-history/`: at approval, and for files
  approved before this version on the next `bigin status`, `check` or `size`.
- `bigin restore <id> --why …` takes a change out: the approved text comes back as a new version,
  its approval stands, the file says `restored: v3 as v6`, and what was built from `@3` is not
  stale. The text taken out is kept. The sheet keeps the row as `taken out`.
- Why these choices: research on 2026-12-23 (COSMIC manual v4.0.2 and v5.0, the NESMA enhancement
  guide, ISBSG medians, COCOMO II). Enhancement work took about 40% more hours per point than new
  work in ISBSG data, and small tasks fit "a fixed part plus hours per point". No published factor
  is copied into the plugin: the two settings are the team's to fill.
- **Not tested on a real vault yet.** The CLI has tests; the skills were not run end to end.
- **Limits.** A use case that was approved before 2.8.0 and already changed has no kept text:
  `bigin built` says so and asks for the old text from git. `bigin restore` takes out everything
  since the approved version: two change requests in one file, with one turned down, are taken
  apart by hand, as the draft skill says. An entity page has no versions, so a field the change
  added is taken off by hand. A changed movement counts 1 CFP whether the change is small or
  large: this is the COSMIC rule, and the complexity level is what tells them apart.
- Example 2 in `skills/estimate/examples.md` was titled 5 CFP with six movements in its table. The
  title now says 6.

### The history of an estimate (added 2026-12-25, 2.8.0)

A use case that is not built yet also changes, and the sheet showed only its last count: 12 CFP at
v1, then 19 at v3, with no word on what moved it.

- `## Estimate history` in the sheet, written by `bigin size`: one line per use case and counted
  version, never removed. Date, version, CFP, the gap to the count before, the movements added,
  changed and removed, the hours of that day, and the Changelog lines between the two versions.
  A second count of the same version corrects its line. A change to a built use case and a change
  taken out by `bigin restore` get their line too.
- `bigin size UC-### --cfp` keeps the text it counted in `08-history/`. The next count gives the
  `size-counter` agent both texts, and `--added/--changed/--removed` are accepted for a use case
  that is not built: they go to the history only. It is still priced as a whole.
- A copy of a counted draft is replaced by the approved text when that version is approved, so
  `bigin restore` never puts back a draft.
- **Limits.** A sheet from before this has no history: the first line of each use case reads
  `first count`. A use case counted before this has no kept text unless it was approved: its next
  line shows the gap in the total without the movements. The hours in a line are those of the day
  of the count, at that day's rate and complexity level: they are not recalculated.
- **Not tested on a real vault.** The CLI has tests.

### Small changes and shared changes (added 2026-12-25, 2.9.0)

Two ways the estimate of a change request grew too big. A changed movement is 1 CFP by the COSMIC
rule, whether one field changes or the whole movement. And one request that changes a rule used by
five use cases was counted five times, though one place in the code applies the rule.

- The count is not touched: it stays a COSMIC count, comparable with earlier ones. A second size,
  `Priced as`, is what the hours and the learned rate for changes are taken from.
- The `size-counter` agent marks a changed movement `changed, small` when exactly one thing changes
  in it, and gives every non-same row its cause (rule id, entity field, or step). A small one
  weighs `small_change_weight` in `reference/estimate.md`: 0.5 as a first guess, empty → 1.
- `/bigin-ba:estimate` compares the causes across the use cases of a request. Same cause, type and
  object of interest, and one place in the code (from `/bigin-ba:solution`) → counted in the use
  case with the lowest id, `--elsewhere` in the others. No code read → counted in each.
- A change with nothing left to price still gets `hours_per_change`: it is tested and released.
- A sheet of 2.8.0 is still read; its rows get the new columns on the next `bigin size --sheet`.
- Audit of 2026-12-25, fixed: shared work is found between the processes of one use case too, not
  only between use cases. A new count clears the marks of the old one, and a change with no marks
  is listed as `not marked`, so a change counted before 2.9.0 is picked up again instead of staying
  priced in full. `bigin size` warns when old total + added − removed is not the new total.
  `hours_per_change` is per changed use case: what a request costs once is kept out of it. The
  example shows every row, because a table of changed rows only cannot be checked.
- Checked on the UC-012 count that started this (3 added, 27 changed, `high`, 2 hours per point):
  30 CFP and 90 hours before; with 23 of the changed rows marked small, priced as 18.5 and 56 hours.
- **Open, not fixed.** One use case holds one open change, so two requests on it are sized
  together. The assessment and the count run at the same time, so the assessment may not name a
  cause the agents found: that work is then counted in each row. Hours are rounded to whole hours.
  The rate learned from finished changes uses the weight of the day it is read, not of the day the
  change was counted. The technical assessment covers one feature: a request across features is
  compared by the estimate skill, with no assessment that spans them.
- **Limits.** Small or not is a judgement of the agent, bound by one rule (one thing changes) and
  listed under `Doubts` when unsure. New work is not deduplicated: two new use cases that reuse the
  same behaviour are told apart by the complexity level, not by the count. 0.5 is a guess, not a
  measured value. **Not tested on a real vault.**

## Rules that disagree across features (added 2026-12-25, 2.10.0)

On a real vault (2,115 rules, 110 features) a new rule said that household goods and vehicle
shipping get two bookings. An older rule in another feature still said one booking per offer, and a
third still warned that the other service is cancelled. `bigin check` said `ok`. Nothing was
broken in the plugin's own terms: no step ever looked outside the feature being drafted.

- Draft checked the use cases and rules of one feature together. The `spec-reviewer` read a use
  case against its source notes, and never the rules it lists. Extract's conflict check relied on
  what the AI remembered of the vault. `bigin check` reads ids and links, not meaning.
- `bigin near <BR or UC>` lists the rules and use cases in every feature that may speak on the same
  subject: by the words they share, weighed by how rare each is, and by pairs of words that stand
  close together. `--text "<sentence>"` does it for a signal not drafted yet.
- Draft runs it for each rule it adds or changes and settles what differs (rules section 3, "One
  subject, one answer"). The reviewer runs it too, and has a new finding, `conflict`. Extract runs
  it for `rule` and `decision` rows. Draft no longer tells the reviewer which rules to look at.
- A rule keeps `compared: <version>`, set by `bigin near BR-### --compared`. `bigin status` has a
  `compare` line for rules added or changed and not read yet; `bigin check`, the card and
  `bigin approve` warn. It never stops an approval.
- An old vault: a rule with no `compared` line is followed from its next change on (a Changelog
  line dated 2026-12-25 or later), so the first `bigin status` does not list every rule.
- **Measured on that vault, with the three rules put back as they were.** From the new rule, the
  rule about the warning is 7th of 1,891 candidates: in the default list of 12. The rule about one
  booking per offer is about 30th to 40th by words alone, whichever way the words are weighed: it
  shares only common words with the new rule. It is reached the other way: the use case that
  applies the new rule has the old "Book a marketplace quotation" use case as its closest one, and
  that use case lists the old rule. So for a rule the command also lists the three closest use
  cases to each use case of its own feature that applies it, and the skills say to read their steps
  and their `## Rules` table.
- **Limits.** The list is candidates by shared words: a rule that speaks of the same thing in
  other words is missed, and the reader still has to see the contradiction. A rule that no use
  case of its feature lists gets no use cases found this way. `--compared` records that an agent
  said it read the list, not that it did. Use cases are not followed: only a rule gets the
  `compare` line. The date above is fixed in the script.
- **Not tested end to end.** The command has tests and was run on a copy of that vault. The draft,
  extract and reviewer steps were not run with it.

## A change request the client has not agreed yet (added 2026-12-29, 2.11.0)

Since 2.8.0 a change was written into the use case in place, and `bigin restore` took it out when
the client said no. Tested on 2026-12-28 on copies of two vaults, that did not hold:

- On the real vault `bigin restore` failed for all 29 use cases of one request: none was ever
  approved, they are live on a person's word.
- While the client decides, the use case is `draft`, so the build pack leaves it out.
- Two requests and an agreed clarification in one file: rejecting one request wiped the other two
  with no warning, and neither request could be approved without the other.
- The request was not a thing in the vault: no list of what it touched, no status, no total.

Four ways were run against the same scripted edits (`docs/change-request-design.md`, section 4).
Keeping the proposed text beside the agreed file was the only one that passed every case without
merge conflicts on lines that are not requirements. Change-control practice says the same: the
baseline changes after the decision, and a request that is turned down stays in a log.

- `09-changes/CR-###-*.md` is the record of a request; `09-changes/CR-###/UC-006.md` the proposed
  text of each agreed file it changes, with the text it started from in `base/`. Agreed text is a
  file that is approved or live, and every entity page. The agreed file is not touched.
- **The agent opens the request, from the client's own words only.** Extract does it while it
  files the signals of an email, a meeting or a ticket. A note of our team never opens one; it
  joins an open request for the same ask. Not clear whether the client agreed → a request, said in
  the report. (Decided by Nam, 2026-12-28.)
- `bigin change` lists requests and what each waits for. `bigin change CR-###` shows the rows it
  changes per file and one estimate over every feature. `open`, `sync`, `reject`, `withdraw`, `adopt`.
- `bigin approve CR-### --by` merges every proposed text into its file, row by row, or none. Rows
  next to each other do not collide; the same row changed by both is listed for a person. The
  summary is not merged by line: when both rewrote it, the request's is taken and the command says
  so. An approved file stays approved at its new version; a file that is live but was never
  approved stays a draft.
- The estimate sheet keys a change by request and use case (`CR-012 · UC-006 from v2`), counted at
  the revision of the proposed text. Two requests on one use case are two rows: the 2.9.0 limit
  "one use case holds one open change" is gone for requests.
- `bigin restore` now puts back the version in production when nothing was approved, and refuses
  when more than one source changed the file since then (`--all` overrides).
- An old vault: run `bigin init` once for the folder. Changes already written in place stay as
  they are and are still sized; `bigin change CR-### adopt <ids>` moves one under a request, only
  when a person asks.
- **Tested:** the CLI has 12 new tests, and the commands were run on copies of the FlightFault
  and Agoyu vaults. **Not tested: any skill.** Whether extract tells a request from an agreed
  clarification, and whether draft keeps to the proposed text, has not been run. Run the Agoyu
  notes through extract before relying on it.
- **Limits.** A request is approved whole: a partial yes is split by hand (`skills/draft/changes.md`).
  A meeting with no `speakers:` line opens no request, because nobody is known to be the client.
  A proposed text is not seen by `bigin near <id>`: the skills use `--text`. Designs and stories
  have no proposed texts: a design for a request is its own file. The proposed text of an entity
  page has no version, so "behind" is judged by comparing the text. `revision` is raised by the
  skill, not by the script: an edit that forgets it leaves the estimate looking current.

## Change requests, run through the skills (2026-12-29, 2.11.1)

2.11.0 said "not tested: any skill". Now it is. Each skill ran in its own headless Claude Code
session with only this plugin loaded, on a copy of the FlightFault vault with five use cases
approved and live. A script then checked the vault against what the scenario expects.

The scenario: an email of the client with two unrelated asks ("quote before you start"), a review
note of our own BA that touches two live use cases, and an email of the client that confirms an
open proposal. Later a fourth email: no to the first ask, yes to the second.

| Round | Checks | What it showed |
|-------|--------|----------------|
| 1, asked | 35 of 36 (the one was the checker's own mistake) | Extract opened two requests, one per ask, from the client's email only. The BA note became two team questions, no request. The confirmation was applied, no request. The agreed files held nothing of either request. Both were drafted, read a second time and estimated |
| 1, answered | 33 of 35 | The no closed the first request; the yes was written on the record and not approved. Then `bigin approve CR-002` and `bigin built CR-002` by hand: merged, approved, live, design listed under `refresh` |
| 2, asked, after the fixes | 35 of 37 (two: see the third point below) | The same, and the confirmation now went into the agreed files |
| 2, answered | 34 of 35 after one more fix (the one is the checker expecting a total on a closed request) | The no was closed by the agent |

What the runs changed:

1. **An agreed answer was written only into a proposed text**, and went with the request when the
   client said no. Rules section 3 and `skills/draft/changes.md` now say: what is agreed goes into
   the agreed file, in place, then `bigin change CR-### sync`.
2. **A question on a request held the stories of the agreed use case.** A question on a change
   record now holds only the request (`blockers`, the status line, `bigin check`).
3. **My first fix of point 1 was wrong**: it made a confirmed proposal rewrite the step, which sets
   an approved use case back to draft. A "yes" to a proposal changes no text, in either file.
4. **A clear no was left for a person in round 2**, because the new status line said "a person's
   decision". The skill that reads the answer now closes the request itself; only a yes waits.
5. **A request with the client's answer on record still showed "waits for the client's answer."**
   It now says what to do with the answer.
6. **A closed request showed "nothing counted yet."** It now shows what was counted, as taken out.
7. **Not about change requests, found on the way:** `bigin status` listed a use case under
   `stories` while a question asked after its approval held it. Fixed.

Still open, seen in the runs and not fixed:

- **The two rounds gave different sizes for the same ask**: 15 CFP and 26 hours, then 10 CFP and
  15 hours, for the photo request. Draft wrote more flows in round 1 (stores may send a poor
  photo back). The estimate follows the text, so how much draft adds on top of the client's words
  moves the quote. Read the proposals on the record before you send a number.
- **The vault does not know which number the client saw.** Both runs reported it. The record has
  a line for "sent to the client <date>", which a person must give.
- **Cost and time:** a full round was about 22 US dollars and 25 minutes for four short notes.
  Process is most of it.
- One scenario, one vault, two rounds: this shows the path works, not how often extract gets the
  line between a request and an agreed clarification right on harder notes.
- The scenario files and the checker are not in the repository: they hold the client's names.

## The helper is a package now (2026-12-29, 2.11.1)

`bin/bigin` had grown from 1,300 to 3,460 lines in one file. It is now a short entry script, and the
code is in `lib/biginlib/`: 15 modules, one per topic, the longest under 500 lines.

- The split was mechanical: every function moved as written, by a script, and the 79 tests passed
  before and after. No behaviour changed. After it, three things were rewritten by hand, each with
  the tests passing: one function writes a proposed text, `adopt` is three named steps, and
  `bigin size` is a function that records and one that shows.
- The modules are layers. `lib/biginlib/__init__.py` lists them in reading order, and each imports
  only from those before it. A test fails when a module imports from one above it, or has no first
  line that says what it is for.
- Imports are explicit (`from .vault import Doc, load`), so a reader sees where a name comes from.
- Still long, and left as they are: `check_doc`, `waiting`, `cmd_pack`, `size_lines` and `main`
  are each over 100 lines. They are lists of independent checks or lines, read top to bottom.
- The hook and the `PATH` entry still call `bin/bigin`. Nothing changes for a vault.

## Left out on purpose

Tell me if any of these is needed; each can come back as one small skill.

- Importing rules mined from code, and settling conflicts against the code (`grounding: codebase`).
  Version 2 only reads the code to answer a dev question.
- The question packs in `06-Outbox/` (now: `bigin questions --owner client`).
- Sprint watch lists and the sprint report. A sweep reads every ticket that already has a note.
- Token metrics, run records, backups and the golden-set evaluation. Use git for history.
- Confluence pages as living notes.

## Known limits

- `/bigin-ba:client-view` learns mostly from meetings. It needs the full transcript and a `speakers:`
  line that says who is who; intake asks for it. If your meeting tool gives no speaker labels at all,
  the profile can only use emails and Jira comments. Files in `04-clients/` are not checked by `bigin check`.

- `bigin` trusts the files. It cannot see a content edit to an approved file if `version` was not
  raised. The rules tell the AI to raise it; git diff is the real record.
- `bigin new` and `bigin signal` take a short lock, so several agents can work in one vault at once.
- A file fresh from `bigin new` has no open question, so `bigin status` lists it as ready to approve
  until it is filled in.
