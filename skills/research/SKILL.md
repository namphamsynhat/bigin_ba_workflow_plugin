---
name: research
description: Gathers the domain knowledge of the project's business field - its people and where they work, the laws and standards that apply, how the work is done today, where comparable products fail - into sourced domain pages and one short domain brief that every other skill reads, so the use cases and screens think inside the client's business. Use after the first notes are extracted, when a new feature appears, or for "research the domain", "what does the regulation say about …", "use this research report".
argument-hint: "[feature slug | a topic or question | a report file | omit for whatever is waiting]"
---

# Research the domain

Find what the field knows and the client did not say, and write it where every skill reads it.
Read `${CLAUDE_PLUGIN_ROOT}/reference/rules.md` first (section 9 matters most here).

## Steps

1. **Find the work** from `$ARGUMENTS`:

   | Given | Do |
   |-------|----|
   | nothing | `bigin status` → the `research` lines: the whole project, or the features no page names |
   | a feature slug | research that feature |
   | a topic or a question | research that one topic |
   | a file path | a research report someone already made: use it (step 4), then go on with what it leaves open |

   If `domain_research: off` is set in `bigin.md`, do nothing unless the person asked by name.
2. **Read what we know.** `bigin.md` (About the project), the feature pages, `GLOSSARY.md`, the
   `## Analysis` of the intake notes, and the brief and domain pages that exist. Write down for
   yourself: the library cards of kind `authority` and `as-is` (`07-library/`, rules section 10);
   the field; the project's own case (country, kind of business, size, the rule set the
   client named); and every law, standard, document or product a source names, with its signal id.
3. **Plan the topics.** A topic is 3 to 6 questions whose answers would change a use case or a screen.

   - **The project, first run** — at most 6 topics:
     the field, its people and where they work · the laws, standards and licences that bind a
     product like this · how the work is done today: its steps, records and documents · comparable
     products and what their users complain about · where products like this fail · the data and
     the outside systems usually involved.
   - **One feature** — at most 2 topics: what the law or standard says about this exact work, and
     which cases a first build of a feature like this misses.
   - Skip a question a page already answers. Leave out a topic with no question that changes our work.
4. **Research.** Give each topic to a `domain-researcher` agent: one agent per topic, all started in
   one message. Give it the topic, its questions, the project's own case, and what the client stated
   about the topic (each line with its signal id), to check. Cannot start the agent → rules section 8.

   **A document in the library** (kind `authority`: a maker's manual, a standard the client gave
   us): it is the primary source, so read it before the web. Open the card's outline, then the
   text copy of the parts that answer the topic's questions, or give the agent the card's path to
   do so. A fact read there is `checked`, and its `Source` is `REF-003@1 §<place>`. Nothing from the
   document goes into a search.

   **A report file:** copy it into `01-requirements/domain/files/`. Read all of it, in parts if it
   is long. Its findings become facts by the same rules; `Source` names the source the report cites,
   then the report. Trust is `reported`, or `checked` when you opened the primary source yourself.
5. **Write the domain pages.** One page per topic: `bigin new dom "<Topic>"`, or add rows to the page
   that exists. Fill `In short`, the `Facts` table and `Not known`.
   - Keep a fact only when its `Means for our work` cell says something a writer or designer would do.
   - Row numbers are permanent: add below, never renumber. A fact that proved wrong reads
     `Withdrawn — <reason>`.
   - `features:` lists every feature the page informs. Each feature you researched must be named by
     at least one page, even when little was found: `bigin status` lists it until then.
   - Run `bigin check DOM-###`.
6. **Write the domain brief**, `01-requirements/DOMAIN.md`, from the pages (the file is missing in a
   vault made before version 2.2: run `bigin init`, it adds only what is not there). At most 80 lines. It is
   what the other skills read, so every line must earn its place.
   - **What an expert checks:** at most 7 questions. Test each one: it names no feature, it applies
     to at least two features, and a fact stands behind it. A question that fails the test is a
     fact for a page, not a question for the brief.
   - **The people, and where they work:** the conditions matter as much as the role. Design reads
     this to decide the device, the size of things and what must survive an interruption.
   - On a later run, change the brief only where the new pages change it.
7. **Check the vault against what you found.**

   | Found | Do |
   |-------|----|
   | The client stated something and a `checked` fact differs | One question on the feature page, `(owner: client)` `(must)`, quoting both with their sources. Do not edit a use case |
   | A rule set applies, and no source says which case the client is in | A `(must)` question on the feature page, only when the cases are built differently |
   | The field expects something of a feature and no signal asks for it | One line under `## What the field expects` on the feature page, with the fact. Not a use case, not a question: draft sorts it |
   | The field has another word for a glossary term | Add it under `Also called` in `GLOSSARY.md` |
   | A use case or rule that exists goes against a `checked` fact, or misses a step the law requires | Name it in your report. `/bigin-ba:draft <feature>` rereads the feature |

   Before you write a question, apply rules section 5: ask once, and at most 5 open per feature.
8. **Report** briefly: the pages written, the number of facts by trust, the questions of "What an
   expert checks", what differs from what the client stated, what was not found, and the use cases
   to reread. The next step is `/bigin-ba:draft`, or `/bigin-ba:process`.

## Rules

- Domain knowledge is background. It is never a signal, never the source of a step, and never
  quoted as something the client said.
- Research the field, never the client. A search holds the topic, not the client's name, its people
  or anything from the inbox.
- Prefer the primary source. A number with no method behind it is `reported`.
- Do not research how to build the software.
- A person who knows the field may correct any page or the brief by hand. Their edit wins: keep it
  on the next run, and add `(corrected by <name>, <date>)` to the row when they tell you.
