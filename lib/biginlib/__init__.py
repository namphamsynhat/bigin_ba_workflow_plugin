"""The code behind the `bigin` command. Python 3.9+, standard library only.

Start reading at cli.py: it lists every command and the function that runs it.

The modules are layers. Each one imports only from those listed before it, so there is never a
circle, and a change low in the list can be read without knowing what is above it:
"""
LAYERS = (
    "vault",      # where things are on disk, how a file is read, ids, statuses, frontmatter
    "questions",  # open questions, proposals and assumptions across files
    "subject",    # rules and use cases in every feature that may speak on the same thing
    "merge",      # a file's body as lines, the edits between two texts, a three-way merge by row
    "proposed",   # the proposed texts of a change request
    "estimate",   # the estimate sheet: counts, changes per request, rates, hours
    "checks",     # what `bigin check` reports
    "status",     # what is waiting, and INDEX.md
    "approval",   # a person's approval of one file, and the review card
    "library",    # files copied in word for word: sources of a note, reference documents
    "changes",    # change requests: open, sync, approve, reject, adopt
    "sizing",     # the commands size, built and restore
    "pack",       # the build pack for a coding agent
    "commands",   # the everyday commands
    "cli",        # the command line
)
