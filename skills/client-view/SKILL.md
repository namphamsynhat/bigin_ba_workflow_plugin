---
name: client-view
description: Builds a sourced profile of one client person from everything they said in the vault - what they want, the few questions they ask of any work, where they stand on each topic, the words they use - then reviews a use case, rule, design, prototype or story as that person would, or plays that person so the team can rehearse a meeting. Use for "build the client view for Anna", "review UC-012 as Anna", "rehearse the demo with Anna", "what would the client think of this", or before sending work to the client.
argument-hint: "build <person> | rebuild <person> | review <id, feature or prototype path> as <person> | rehearse <id, feature or prototype path> as <person>"
---

# Client view

Learn how one client person thinks, then read our work through their eyes.
Read `${CLAUDE_PLUGIN_ROOT}/reference/rules.md` first.

The person must be a client contact in `bigin.md`. If the name matches none or several, list the
client contacts and ask. One profile per person: `04-clients/<name>.md`.

## Build or refresh a profile

1. Open the profile, or create it: `bigin new client "<Full name>"`.
2. Find the notes in `00-inbox/` that involve the person and are newer than `read_through`.
3. From each note, take only what is theirs:

   | Source | Counts as theirs |
   |--------|------------------|
   | meeting transcript | their turns, found through the `speakers:` line in the note's `## Log` |
   | email, Jira comment | what they wrote |
   | answered question | an `A:` line that names them |
   | someone else saying "Anna wants…" | `inferred` only |

   Meetings are the main source: read the whole transcript, not the recap. When the block links to a
   file in `00-inbox/files/`, the transcript is that file. If a meeting note has no
   `speakers:` line, ask the person who is who, add the line, then go on. Never guess a speaker.
4. In a meeting, look for more than requirements. Note, with the timestamp:
   - what they raise by themselves, and what they come back to more than once
   - the questions they ask, and what they ask first
   - what they agree to fast, and where they slow down, object or ask for proof
   - the reason they give for a decision ("because …")
   - what they wave away as not important
   - what they pass to someone else, and to whom ("finance decides that", "I need to ask my manager")

   Steps 3 and 4 collect evidence. Keep that list in your working notes. It is not the profile.
5. Sort the evidence in two:
   - **What they decided about one thing** — a feature, a partner, a screen, an amount. That is a
     position. It is true for that topic only.
   - **Why they decided it** — the reason they gave, or the one their behaviour shows. Group the
     reasons, not the topics. A reason that shows on two or more different topics is a principle.
6. Write each principle as [profile.md](profile.md) says, and test it.
7. Write the rest of the profile as [profile.md](profile.md) says: what we now know about the
   person, not a list of what they said.
8. What the notes do not show goes under `Unknowns`. Never invent an opinion.
9. Set `read_through` to the newest note read and `based_on` to the evidence behind the profile
   ("3 meetings, 4 emails"). Add one Changelog line: the notes read and what changed in our view of
   the person.
10. Report in the chat: notes read, principles added or changed, positions added or changed, how
    strong the evidence is ("3 meetings, 4 emails — little on design"), and any problem with a source.

`rebuild <person>` reads every note again, not only the new ones, and writes the profile from the
start. Use it when the profile has no `How they think` section, or when the principles read like a
list of requirements. Keep the numbers of principles that stay.

## Review as the person

1. Check the profile. Missing → offer to build it, and stop. Notes newer than `read_through` → say how
   many, and offer a refresh first.
2. Give the review to the `client-reviewer` agent. This conversation may have written the work, and a
   writer reads their own text kindly; the agent reads it fresh. Give it only the profile path and
   the target: an id, a feature slug or a prototype path. Do not tell it what you think of the work,
   what the team intended, or what to look for.
3. Save what it returns to `04-clients/reviews/<date>-<target>-<name>.md` and fill in `date`. Save it
   as returned: do not add, drop, reword or soften an issue. If you disagree with one, say so in the
   chat.
4. Show in the chat: the verdict, the top issues with their reason, and the number of "I would ask" points.

The review rules live in the agent: it asks every principle of the work, uses a position only where
the work touches its topic, and turns what the profile cannot support into a question.

## Rehearse with the person

A practice meeting before a demo, a walkthrough or a sign-off call: you play the client person, the
team member presents the work and answers. Follow [rehearse.md](rehearse.md).

## Rules

- This is a prediction, not the client's answer. It never replaces a real approval or a real reply.
- A review and a rehearsal hold our words, not the client's. Never capture them with
  `/bigin-ba:intake`, never cite them as a source, and never use them to fill an `A:` line or to
  build a profile.
- Write only inside `04-clients/`. Never edit the reviewed file, add a question to it, or set a status.
- To act on a point, the person fixes the draft themselves, or asks the real client and captures
  the reply with `/bigin-ba:intake`.
- Keep other people's email addresses, phone numbers and secrets out of the profile.
