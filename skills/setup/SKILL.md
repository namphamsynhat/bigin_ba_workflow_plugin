---
name: setup
description: Creates the Bigin BA vault (the team's second brain) in the current folder, fills in the project settings and installs the skill the estimate needs. Use once per client project, or again to change a setting such as contacts or the Jira project, or after the plugin was upgraded.
argument-hint: "[client name]"
disable-model-invocation: true
---

# Set up the vault

Create the vault, then fill `bigin.md` with what the person tells you.

## Steps

1. Run `bigin init`. It creates the folders, `bigin.md`, `CLAUDE.md`, the glossary and an empty domain brief. It never
   overwrites a file that exists, so it is safe to run again. On a vault that already exists, compare
   its `CLAUDE.md` with `${CLAUDE_PLUGIN_ROOT}/templates/vault-claude.md` and offer to refresh it.
2. **The architect skill is required.** `bigin init` also installs `senior-solution-architect`, which
   `/bigin-ba:estimate` starts to read the code. It copies it from the plugin's `bundled-skills/` to
   the person's own skills folder (`~/.claude/skills/`), on a new vault and on one that exists, and
   never overwrites a copy that is already there. Read its `skill …` line:
   - `installed` or `already installed` → go on. If it was just installed and is not in your list
     of skills, tell the person to start a new session before the first estimate.
   - `NOT installed` → setup is not done. Show the line, which names the folder to copy and where
     to, and ask the person to fix it or to let you copy it. Then run `bigin init` again. Do not
     finish setup without it.
3. Read `bigin.md`. Ask only for the fields that are still blank, in one batch:
   - client name (`$ARGUMENTS` if given)
   - what is being built and for whom, in a few sentences
   - the business field, and the country or rule set the client works under, if they know it —
     write it into `## About the project`; `/bigin-ba:research` starts from it
   - platform: `web`, `mobile` or `both`
   - client contacts and team contacts (name, role, email)
   - Jira: site, project keys, and which ticket statuses mean "ready to build" — or no Jira
   - the path to the product's code, if the product already exists
   - the folder for build packs in the code repository (`handoff_path`), if an MVP will be built

   Two settings have a default; say what they are and change them only if asked: `domain_research: on`
   (the plugin researches the business field) and `design_from: draft` (a prototype is made as soon
   as a use case has no open question, before approval).
4. Write the answers into `bigin.md`. Leave a field blank when the person does not know. Never guess.
5. Check the connections this project needs and report each as connected or missing:
   - Jira: an Atlassian MCP tool is available.
   - Meetings: Claude Meetings, or another meeting-transcript tool.
   - Email: any connected mail tool.
   - Web search, for `/bigin-ba:research`. Without it, domain facts come from the model's memory
     and are marked as such.
   A missing connection blocks nothing. `/bigin-ba:intake` also takes pasted text and files.
6. Tell the person the next step: `/bigin-ba:intake`.

## Rules

- Do not create features, use cases or notes here.
- The vault holds client communication. Ask whether it may be committed to git before any commit.
