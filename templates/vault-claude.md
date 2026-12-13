# Bigin BA vault

This folder is the team's second brain for one client project. The `bigin-ba` plugin maintains it.

- Settings: `bigin.md`. Current state and what is waiting: `INDEX.md` (generated).
- The daily loop: `/bigin-ba:intake` captures new material, `/bigin-ba:process` ("process") turns it
  into use cases, `/bigin-ba:answer` asks the person what is still open.
- To look something up, run `/bigin-ba:ask`.
- Before you write about the business, read `01-requirements/DOMAIN.md`: the field, its people, its
  rules and what an expert checks. It is background, never a source of requirements.
- Never edit `## Raw` in `00-inbox/`. New information always enters through `/bigin-ba:intake`.
- Only a person approves. Never set `status: approved` by hand or run `bigin approve` unasked.
