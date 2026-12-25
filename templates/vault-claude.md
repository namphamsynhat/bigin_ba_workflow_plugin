# Bigin BA vault

This folder is the team's second brain for one client project. The `bigin-ba` plugin maintains it.

- Settings: `bigin.md`. Current state and what is waiting: `INDEX.md` (generated).
- The daily loop: `/bigin-ba:intake` captures new material, `/bigin-ba:process` ("process") turns it
  into use cases, `/bigin-ba:answer` asks the person what is still open.
- To look something up, run `/bigin-ba:ask`.
- Before you write about the business, read `01-requirements/DOMAIN.md`: the field, its people, its
  rules and what an expert checks. It is background, never a source of requirements.
- Reference documents (the client's templates, manuals, standards) are in `07-library/`. Read a
  card's outline first, then the text copy of the part you need. Cite it as `REF-002@1 §4.2`.
  Never edit a file under `07-library/files/`. File a new one with `/bigin-ba:library`.
- Never edit `## Raw` in `00-inbox/`. New information always enters through `/bigin-ba:intake`.
- `08-history/` holds the text of each approved version. `bigin` writes it; never edit it. A change
  the client turns down is taken out with `bigin restore`, never by retyping the old text.
- Only a person approves. Never set `status: approved` by hand or run `bigin approve` unasked.
