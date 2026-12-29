# Design: a change request the client has not agreed yet

Status: built in 2.11.0 (2026-12-29), except `split` (5.5) and the points under "As built" below.
Sections 2 and 4 describe the plugin before this change.

**As built, where it differs from the text below:**

- A file that is live but was never approved stays `draft` when a request is merged into it; only
  an approved file stays approved (decision 1: what is live is agreed text).
- The commands are `bigin change CR-### open | sync | reject | withdraw | adopt`, and
  `bigin approve CR-### --by`. The record's `status` has no `estimated` step.
- A design for a request is a design file of its own (decision 3: allowed, when a person asks).
- The 21 open Agoyu changes are left in place; `adopt` moves them when a person asks (decision 4).
- Not built: `bigin change split`, and `bigin near` reading proposed texts.

## 1. Goal

The client asks for a change. It may touch many use cases, in several features. The team writes
the change, estimates it and sends the number. Then the client decides.

- **The client agrees** → the change goes into the requirements and on to development.
- **The client says no** → the requirements show no trace of it as agreed scope.

While the client decides, which can take weeks, the requirements must still say what is agreed and
live. Other work on the same use cases must go on, and must not be lost or approved by accident.

## 2. Where the plugin stands today

Since 2.8.0 a change is written into the use case in place (rule 6). The file goes back to `draft`.
If the client says no, `/bigin-ba:draft` runs `bigin restore` on each file.

Tested on 2026-12-28, on copies of the Agoyu and FlightFault vaults:

| What was tried | Result |
|----------------|--------|
| Reject the request of INT-107 on the Agoyu copy: `bigin restore` on the 29 use cases it touched, 21 of them live | **Failed on all 29.** None was ever approved: they are live on a person's word (`bigin built --version`). Restore falls back on `approved_version`, which is empty, and with `--to 2` it refuses text that was never approved. |
| A live use case with a change waiting, then `bigin pack` | The use case is `draft`, so the pack leaves it out: "not approved yet". A feature whose live use cases all wait has no pack. |
| Two requests and one agreed clarification in the same files; the client turns one request down | Restore puts back the whole approved text. The other request and the clarification were gone in 3 of 6 files. The files then read `approved`. Nothing warned. |
| Approve one of two requests that share a use case | Not possible: approving the file approves both texts. |
| Reject a request that added a rule, a use case and an entity field | The new rule and use case stay `draft`, and the field stays, until someone fixes them by hand. |

Not a bug, but missing: **the request is not a thing in the vault.** Its intake note is all that
ties it together. There is no list of what it touched, no status, and no total: the estimate of
INT-107 sits in 16 feature sheets.

`NOTES.md` already lists two of these as limits: one use case holds one open change, and restore
takes out everything since the approved version.

## 3. Research

One agent read standards and tool pages on 2026-12-28. "Read" means the page was opened; "snippet"
means only a search result was seen.

- **The order is the same everywhere:** propose, analyse, decide, then change the baseline. NASA
  SWE-053 (read): a change is "submitted, evaluated, decided upon, and incorporated into the
  requirements baseline". PMBOK, BABOK chapter 5 and CMMI REQM say the same (snippets). A request
  that is turned down stays in a change log, not in the requirements.
- **IBM DOORS Next keeps the change apart** (read): a change set isolates the edits from the main
  stream until it is delivered. It has no rollback after delivery, so IBM advises a baseline first.
  Two change sets on one requirement conflict at delivery, and a person picks.
- **Requirements kept in git** do the same with a branch and a pull request (read: useblocks).
  Rust RFCs and Kubernetes KEPs keep a proposal as its own file, merged or marked when decided.
- **Jama and Polarion edit in place** (Jama read, Polarion partly). They rely on status, version
  history and frozen baselines, and on readers using the baseline, not the live items.
- **Partial approval is weak everywhere.** The practical answer is to split the request.
- No study was found that compares the two ways. The evidence on what goes wrong is from
  practitioners only. IEEE 828 and ISO 29148 were not read: they are behind a paywall.

## 4. Four ways, tested

Two change requests (CR1, CR2) and one clarification the client agreed at once (E) were scripted,
so each way got the same edits and the right result was known. CR1 and CR2 share two use cases: in
one they change neighbouring steps, in the other the same step. Vault: a FlightFault copy with five
use cases approved and live.

| | A: today | B: in place, with a record of each edit | C: beside the live file, merged on approval | D: one git branch per request |
|---|---|---|---|---|
| Live text is the agreed text while the request waits | 0 of 5 files | 0 of 5 | 5 of 5 | 5 of 5 |
| Reject the only request: files back to the agreed text | 4 of 5; new files left `draft` | 5 of 5 | 5 of 5, nothing to undo | 5 of 5 |
| Reject CR1 with CR2 and E in the same files: they survive | 2 of 6, no warning | 5 of 6, the real clash flagged | 6 of 6 | 6 of 6 |
| Approve the clarification while CR1 waits | no: the file holds CR1 | no | yes | yes |
| Approve CR2 while CR1 waits | no, on shared files | no | 6 of 6 | 6 of 6 |
| Then approve CR1 too | — | — | 5 of 6, the real clash flagged | conflicts in 4 files; both branches made `BR-040` |

- The clash in B and C is real: both requests rewrote the same step. A person must decide.
- A plain line merge also reported a clash for two **neighbouring** steps. Merging row by row did
  not. A use case is a table of steps, so the merge must work by row.
- D conflicts on lines that are not requirements: `version:`, the Changelog, `INDEX.md`. Each
  branch takes the next free id, so two branches get the same one.
- B makes rejection safe, but the live text still shows what is not agreed, and two requests still
  cannot be approved apart.

**Not tested:** no skill was run. The test covers what the files hold, not how well an agent
follows the steps. Estimate and design reading a proposed text were not tried.

## 5. Design

Way C, with a record per request.

### 5.1 The change record

```
09-changes/CR-012-two-services-as-two-bookings.md    the record
09-changes/CR-012/UC-006.md                          the proposed text of UC-006
09-changes/CR-012/BR-786.md
```

**The agent opens the record. Nobody on the team types a command for it.** `/bigin-ba:extract`
does it while it files the signals of a note, as 5.2 says, and `/bigin-ba:process` runs extract
as it does today. The skill calls `bigin new cr "<Title>" --from INT-107` itself, the same way
skills create every other file. The record looks like this:

```yaml
id: CR-012
type: change
status: proposed          # proposed → approved → built · rejected · withdrawn
sources: [INT-107, INT-109]
changes: [UC-006@2, UC-008@2, BR-786@3]     # each file and the version the proposal started from
adds: [UC-266, BR-3954]                     # files made for this request
```

Its body: what the client asked, in short; the files it touches and why; its open questions; its
estimate total; the client's decision with its source; a Changelog.

### 5.2 When a change goes beside the file

| The file | A change the client has not agreed |
|----------|------------------------------------|
| `approved`, or has `built_version` | goes into a proposed text under the request. The live file is not touched. |
| a `draft` never approved and not live | is written in place, as today. There is no agreed text to protect. |

An answer or a clarification the client **has** agreed is not a change request: it goes in place
(rule 6) and the file is approved again.

**How extract decides, with no question to the team.** Only the client's own words open a
request. Who spoke is known already: the note's `source` (email, meeting, Jira), its `people`, and
the contacts and `client_emails` in `bigin.md`. In a meeting, each signal's quote names its speaker.

| The signal | Extract does |
|------------|--------------|
| **from the client**, in an email, a meeting or a ticket: asks for something new or different on an approved or live file (a `requirement` or `rule` signal that `bigin near --text` or the feature's use cases place on such a file) | opens a request, or joins the open request of the same ask, and files the signal under it |
| from the client: answers an open question, confirms a proposal, or says in words that both sides agreed | no request: in place, as today |
| from the client, and not clear on whether it is agreed | **opens a request, and says so in its report.** The live text stays as it is, and nothing is lost. A person who knows it was agreed says so, and `bigin change CR-012 approve` puts it in |
| **from our team**: a BA note, a decision of our own, a review remark, a line a team member says in a meeting | **never opens a request.** About an ask that has an open request → joins it (as INT-109 did for INT-107). Otherwise it is handled as today: in place for a draft, and for an approved or live file a question first (`owner: team` or `client`), as the draft skill already says |

- A meeting holds both sides. The request is opened from the client's lines only; what our team
  said in the same meeting is filed as above.
- A speaker extract cannot place on either side is not treated as the client: no request is
  opened, and the report names the speaker so a person can add them to the contacts.
- One note may open more than one request when it asks for unrelated things. Extract splits by
  ask, not by note, and its report says how it split and why.
- A later note on the same ask (a follow-up, a correction, our own design decision such as
  INT-109) joins the open request: its id is added to `sources`.
- The report of extract lists each request it opened or joined, the files it will touch, and what
  made it a request. `bigin status` shows open requests under `changes`, so a person sees them
  without asking.
- A person can always overrule: merge two requests, split one, or say that one was agreed.

- `bigin change CR-012 open UC-006` copies the live text to `09-changes/CR-012/UC-006.md`, with
  `proposes: UC-006` and `base_version: 2`. Draft edits that copy, by the same rules as any use
  case: sources, assumptions, never renumber.
- A new use case or rule made for the request is created in its normal folder with
  `bigin new … --change CR-012`. It stays `draft`, so no pack or story takes it up.
- A new field on an entity page goes on a proposed copy of the page too.
- A question about the request lives on the record, with `(ref: UC-006, UC-008)`.

`load()` reads five folders and not `09-changes/`, so a proposed copy never counts as a second
`UC-006`. The commands below read it on purpose.

### 5.3 Who reads which text

| Reader | Reads |
|--------|-------|
| `bigin pack`, stories, `/bigin-ba:ask` "how does it work" | the live text |
| `/bigin-ba:ask` "what does CR-012 change" | the record and its proposals |
| `size-counter`, `/bigin-ba:solution` | live and proposed, side by side: the change is the gap |
| `/bigin-ba:design`, for a prototype to show the client | the proposed text: `built_from: [UC-006@CR-012]` |
| `spec-reviewer`, `bigin near` | the proposed text, against the live rules and the proposals of other open requests |
| `bigin card CR-012` | per file, the rows the request adds, changes and drops |

### 5.4 Estimate

- A row in `Changes to built use cases` is keyed by request and use case: `CR-012 · UC-006 from
  v2`. Two requests on one use case are two rows. This removes the 2.9.0 limit.
- Shared work is still priced once (2.9.0), now inside one request.
- `bigin change CR-012` prints the request's total over all features, and the new use cases it
  adds, each with its own size. The record keeps the total and the date it was sent.

### 5.5 The client agrees

The yes enters through intake, as a `decision` signal. Then a person runs
`/bigin-ba:approve CR-012`, which shows the card and runs `bigin change CR-012 approve --by "<name>"`:

1. For each proposal: the live file is still at `base_version` → the proposed text goes in. It has
   moved on → the two are merged row by row.
2. A real clash, where the live file and the proposal both changed the same row → nothing is
   written for any file. The command lists the rows, and a person decides.
3. Each file gets a new version, a Changelog line that names the request, and `approved`. The
   files in `adds` are approved with it.
4. The record becomes `approved`. Stories are written from it as delta stories. When a person
   says it is live, `bigin built` on its files, and the record becomes `built`.

All or nothing: a request is approved whole. The client agrees to part of it → split the record
first (`bigin change CR-012 split`, left for later; until then, by hand).

### 5.6 The client says no

The no enters through intake. Then `bigin change CR-012 reject --why "<reason>, INT-110 #1"`:

- the record becomes `rejected`; its proposals stay where they are, as history
- the files in `adds` get `status: removed`
- the signals of the request become `rejected`
- its rows in the estimate sheets read `taken out`
- a design built from `@CR-012` is listed under `refresh`

The live files never changed, so nothing is undone.

### 5.7 A proposal that falls behind

When a live file gets a new version, every open proposal of it is behind. `bigin status` lists
them under `rebase`. Draft then merges the live change into the proposal, or reports the clash.
A request that waits long is checked before the client's answer is acted on.

### 5.8 Requests already written in place

The Agoyu vault holds 21 live use cases with a change written in place. `bigin change adopt
CR-012 UC-006 …` moves each one: the current text becomes the proposal, and the live file gets the
text of `built_version` back from `08-history/`. A file that mixes two requests is taken apart by
hand first. This rewrites live files, so it runs only when a person asks.

### 5.9 Fixes to `bigin restore`, whichever way is chosen

- With no `approved_version`, fall back on `built_version`, and put back the text a person said is live.
- Refuse, and say why, when the file holds more than the change being taken out: a Changelog line
  since the kept version that names another source.

## 6. What changes in the plugin

| Part | Change |
|------|--------|
| `bin/bigin` | kind `cr`; `bigin change` with `open`, `approve`, `reject`, `adopt` and the summary; a row-by-row merge; `status` lines `changes` and `rebase`; `check` reads proposals; `size` keyed by request; the restore fixes |
| `reference/rules.md` | section 3: the record, the table of 5.2, who reads which text; rule 6 gets the exception |
| `skills/extract` | opens or joins a request by itself for a signal **of the client** on an approved or live file that is not agreed yet (5.2), and reports it; a signal of our team never opens one |
| `skills/process` | reports open requests and what each waits for: the estimate, the client's answer, a rebase |
| `skills/draft` | writes into the proposal; the "client turned a change down" steps become one command |
| `skills/estimate`, `agents/size-counter.md`, `skills/solution` | take the proposal as the new text; report per request |
| `skills/design`, `skills/stories` | `built_from` may name a request; delta stories from an approved request |
| `skills/approve` | takes a `CR-###` |
| `templates/` | `change.md` |
| `tests/` | the three scenarios of section 4 as tests |

Order of work: the restore fixes and the tests first, since they are small and help today. Then
the record and the commands. Then draft and estimate. Design, stories and adopt last.

## 7. Costs and risks

- Version 1 had change sets inside a 20,000-line engine, and version 2 removed them. This brings a
  small part back: one record type, one folder, one command. If it grows past that, stop.
- Every skill that reads a use case must know which text it wants. A skill that reads the wrong
  one writes a design or a count for the wrong scope.
- The row-by-row merge is new code that writes approved files. It needs the most tests.
- Two texts of one use case can confuse a person who opens the vault in Obsidian. The record must
  link to both, and the proposed copy must say on its first line that it is not agreed.
- Whether an agent keeps to "write into the proposal, not the live file" is not tested.
- The agent decides what is a request. Too eager, and every clarification becomes a request that
  waits for an approval nobody sends. Too slow, and unagreed text reaches the live file. The
  default for an unclear note is a request, because that mistake costs one command to correct and
  the other can reach development. To measure on the Agoyu notes before release.

## 8. Left out on purpose

- Git branches per request: the conflicts and double ids of section 4.
- Approving part of a request by a tick per file: split the request.
- A proposal on a proposal. A second request on the same use case starts from the live text.
- Change requests on designs and stories as proposals: they are refreshed from the use case.

## 9. Decisions needed

1. **Is a use case that is live but never approved treated as agreed text?** The design says yes.
   Without it, nothing in the Agoyu vault is protected.
2. **Settled 2026-12-28 (Nam):** the agent records the request by itself when it extracts what
   the client said in an email, a meeting or a ticket. The team does not create it by hand. What
   does not come from the client never becomes a request by itself.
3. **Does design show the client a prototype of a request before they agree?** The design allows it.
4. **Adopt the 21 open Agoyu changes, or leave them in place** and use the new way from the next request on?
5. **The name:** `CR-###` and `09-changes/`.

## 10. Sources

- NASA SWE-053, Manage Requirements Changes: https://swehb.nasa.gov/spaces/SWEHBVB/pages/32604509/SWE-053+-+Manage+Requirements+Changes
- IBM, configuration management overview: https://www.ibm.com/docs/SSYMRC_7.1/com.ibm.help.common.jazz.calm.doc/topics/c_cm_overview.html
- IBM, change sets in RM: https://jazz.net/library/article/90591
- Jama Connect, change management: https://help.jamasoftware.com/ah/en/getting-to-know-jama-connect-features/change-management.html
- Polarion, the change request work item: https://blogs.sw.siemens.com/polarion/morris-medical-monday-work-item-type-change-request/
- useblocks, review process for requirements in git: https://x-as-code.useblocks.com/explanation/review-process.html
- Rust RFCs: https://raw.githubusercontent.com/rust-lang/rfcs/master/README.md
- Kubernetes KEP process: https://raw.githubusercontent.com/kubernetes/enhancements/master/keps/sig-architecture/0000-kep-process/README.md
- The test harness and its output were kept outside the repository, in the session's scratch folder.
