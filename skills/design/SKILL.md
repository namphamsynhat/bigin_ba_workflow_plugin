---
name: design
description: Produces the design for a feature from its use cases - who uses it and where, a screen list, screen details, flows reviewed as the user walks them, and one clickable HTML prototype a person can open, review and leave feedback in. Use after use cases are approved, when a design is stale, or when asked for screens, a UX spec, a mockup or a prototype.
argument-hint: "[feature slug | UX-### | omit for every feature waiting]"
---

# Design a feature

Turn the use cases into screens, then into a prototype people can click through.
Read `${CLAUDE_PLUGIN_ROOT}/reference/rules.md` first, then [ux.md](ux.md): the method for the
steps marked **UX** below.

## Steps

1. **Scope.** `bigin status $ARGUMENTS` lists the use cases with no design, and stale designs. With
   `design_from: draft` in `bigin.md` it also lists a draft use case once no open question holds it,
   marked `draft`: design it, so the client sees a prototype early. Otherwise a draft is designed
   only when the person asks for it. One design file per feature. Read the feature's use cases,
   rules, entities, `design` signals, and `platform` in `bigin.md`. A proposal the client has not
   confirmed does not stop the design: build it as proposed.
   Read the people too: the feature page (`How it works today`: the pain points), the domain brief
   `01-requirements/DOMAIN.md` (the people and where they work, where products like this fail), and
   the profile in `04-clients/` of the person who will review, if one exists.
   Read the library cards whose `features:` name the feature (rules section 10): a form or
   template of the client that a screen replaces or a file the system must produce gives the
   fields, their order and their words. Name it on the screen: `REF-001@1 Defects`.
   **A change request the client has not agreed** (`bigin change`): do not change the feature's
   design for it. When a person asks to show the client the change, make a design of its own,
   `bigin new ux "<the request>" --feature <slug>`, from the proposed text
   (`09-changes/CR-012/UC-006.md`), with `built_from: [UC-006@CR-012]`. When the request is
   decided, `bigin status` lists it under `refresh`: set it to `removed`, and when the client
   agreed, refresh the feature's design from the use case.
2. **Create or open the design:** `bigin new ux "<Feature name>" --feature <slug>`, or the existing
   `UX-###` file.
3. **UX — start from the people.** Fill `## Who uses it, and where` as [ux.md](ux.md) part 1 says.
   Every line ends with what it means for these screens.
4. **Turn flows into screens**, by the screen rules in [ux.md](ux.md) part 2:
   - Steps by the same actor in the same place are one screen.
   - A step only the system performs is not a screen.
   - A validation is a state of a screen. An error flow is a named error state.
   - Every entity field a step uses appears on a screen.
5. **Write the design file:** the `Screens` table (the `Serves` column holds `UC-003 S1–S3`), the
   details of each screen, and one flow line per use case.
6. **UX — walk each flow as its actor**, as [ux.md](ux.md) part 3 says, and fill `## Flow review`.
   Fix what is already decided; ask about the rest. Do this before the prototype, so the prototype
   shows the reviewed flow.
7. **Build the prototype**, following [prototype.md](prototype.md), at
   `02-design/prototypes/<slug>.html`. Put the path in `prototype:`.
8. **Mark what is proposed.** In the prototype and the screen details, mark each part built on an
   unconfirmed proposal with a small note: `Proposed — to confirm`. The client reviews exactly these.
9. **List what you added.** Every screen, field or action no use case, rule or signal asked for goes
   under `## Assumptions` with its reason. These are the team's own decisions: no question for them.
10. **Stamp it:** `built_from: [UC-003@2, …]` with each use case's current version. On an update, raise
   `version` and add a Changelog line that names the feedback it answers:
   `v2 — INT-009 #4: Sign moved to the last screen`. Mark each `design` signal you used:
   `bigin signal INT-### <n> --status drafted --lands UX-###`.
11. **Get a second reading** from the `spec-reviewer` agent: is every step of every use case on a
   screen, is anything on a screen that no source asked for, and is the flow review honest? Cannot
   start the agent → rules section 8.
12. **Report** the file, the prototype path, the flow review in one line (sound, improved, gaps), the
   open questions, the proposals shown as proposed, and **for the requirements**: each thing the
   design found that changes what the system does, with the use case it names. A person reviews
   with `/bigin-ba:approve UX-###`. Tell them the prototype collects their notes: "Copy feedback",
   then paste it into `/bigin-ba:intake`.

## Rules

- Requirements are read-only here. If the design shows a gap in what the system does, sort it as rules
  section 5 says, on the design, with `(ref: UC-003)` for a question. Do not edit the use case.
  This is how the design talks back to the requirements: the answer is applied to the use case by
  `/bigin-ba:draft`, and the use case's new version makes this design stale, so it is refreshed.
- A design built from a draft use case says so in its report. It may be approved, with a warning;
  stories still need approved use cases.
- A design rarely needs a question. Run `bigin questions --feature <slug>` first: do not ask again
  what is asked, answered or assumed, and keep the feature at 5 open questions or fewer.
- Keep it plain: layout and behaviour, not brand. No invented colours, logos or copy that sounds final.
