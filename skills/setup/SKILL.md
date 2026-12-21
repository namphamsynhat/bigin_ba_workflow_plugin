---
name: setup
description: Creates the Bigin BA vault (the team's second brain) in the current folder and fills in the project settings. Use once per client project, or again to change a setting such as contacts or the Jira project.
argument-hint: "[client name]"
disable-model-invocation: true
---

# Set up the vault

Create the vault, then fill `bigin.md` with what the person tells you.

## Steps

1. Run `bigin init`. It creates the folders, `bigin.md`, `CLAUDE.md`, the glossary and an empty domain brief. It never
   overwrites a file that exists, so it is safe to run again. On a vault that already exists, compare
   its `CLAUDE.md` with `${CLAUDE_PLUGIN_ROOT}/templates/vault-claude.md` and offer to refresh it.
2. Read `bigin.md`. Ask only for the fields that are still blank, in one batch:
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
3. Write the answers into `bigin.md`. Leave a field blank when the person does not know. Never guess.
4. Check the connections this project needs and report each as connected or missing:
   - Jira: an Atlassian MCP tool is available.
   - Meetings: Claude Meetings, or another meeting-transcript tool.
   - Email: any connected mail tool.
   - Web search, for `/bigin-ba:research`. Without it, domain facts come from the model's memory
     and are marked as such.
   A missing connection blocks nothing. `/bigin-ba:intake` also takes pasted text and files.
5. Check the tools that turn a PDF or Word file into text for the library: run `bigin tools`. It
   lists each tool as `ok` or `missing`, with the install command for this machine.
   - `markitdown` or `pdftotext` missing → say which, then run the install command. Do not ask.
   - `docling` missing → it is a large download. Install it only when the person says the project
     has long PDF manuals with tables or scanned pages; ask this in the batch of step 2.
   - Run `bigin tools` again and report what is installed. An install that fails blocks nothing:
     give the error and the command, and go on. Never use `sudo` yourself: give the person the
     command to run.
   - Nothing to install with (no `uv`, `pipx`, `pip` or package manager) → say so. A workbook
     needs no tool, and the library skill can still read a PDF page by page.
6. Tell the person the next step: `/bigin-ba:intake`, and `/bigin-ba:library <file>` for documents
   the client already has, such as a template, a manual of the system in use, or a standard.

## Rules

- Do not create features, use cases or notes here.
- The vault holds client communication. Ask whether it may be committed to git before any commit.
