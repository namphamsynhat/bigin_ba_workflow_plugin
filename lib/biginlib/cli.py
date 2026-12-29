"""bigin — the bookkeeping helper for a Bigin BA vault.

The command line: every command, its arguments, and the function that runs it."""

import argparse
import os
import sys

from .vault import KINDS, NAMED, OWNERS, SIGNAL_STATUS
from .subject import NEAR_RULES, NEAR_USE_CASES
from .library import cmd_attach, cmd_tools
from .changes import cmd_change
from .sizing import cmd_built, cmd_restore, cmd_size
from .pack import cmd_pack
from .commands import (
    cmd_approve, cmd_assumptions, cmd_card, cmd_check, cmd_hook, cmd_init, cmd_near, cmd_new,
    cmd_questions, cmd_signal, cmd_status, cmd_trace,
)


def main():
    p = argparse.ArgumentParser(prog="bigin", description=__doc__.split("\n")[0])
    p.add_argument("--vault", help="vault folder (default: found from the current folder)")
    sub = p.add_subparsers(dest="cmd", required=True)

    s = sub.add_parser("init", help="create the vault folders and config")
    s.add_argument("dir", nargs="?")
    s.set_defaults(fn=cmd_init)

    s = sub.add_parser("tools", help="the tools that turn a PDF or Word file into text, and how to install the missing ones")
    s.set_defaults(fn=cmd_tools)

    s = sub.add_parser("new", help="create a file from its template, with the next id")
    s.add_argument("kind", choices=[*KINDS, *NAMED])
    s.add_argument("title")
    s.add_argument("--feature", help="feature slug")
    s.add_argument("--epic", help="EP-### (stories only)")
    s.add_argument("--file", action="append", help="int or ref: a source file to copy in, word for word")
    s.add_argument("--kind", dest="ref_kind", help="ref only: client, as-is or authority")
    s.add_argument("--revision", help="ref only: the issuer's own name for this revision, e.g. 'Rev 78'")
    s.add_argument("--from", dest="source", metavar="INT-###", help="ref, cr: the note that delivered the document, or that asked for the change")
    s.add_argument("--outside", action="store_true", help="ref only: do not copy the file; record where it is and its hash")
    s.add_argument("--change", metavar="CR-###", help="uc, br: the change request this new file is made for")
    s.set_defaults(fn=cmd_new)

    s = sub.add_parser("attach", help="add source files to an intake note, or files or a new revision to a library document")
    s.add_argument("id")
    s.add_argument("files", nargs="*")
    s.add_argument("--revision", help="REF only: start a new version, under the issuer's name for the revision")
    s.add_argument("--from", dest="source", metavar="INT-###", help="REF only: the note that delivered it")
    s.add_argument("--outside", action="store_true", help="REF only: do not copy the file; record where it is and its hash")
    s.set_defaults(fn=cmd_attach)

    s = sub.add_parser("signal", help="change signal rows of an intake note")
    s.add_argument("id", help="INT-###")
    s.add_argument("n", nargs="+", help="the row number, or several")
    s.add_argument("--status", help=" | ".join(sorted(SIGNAL_STATUS)))
    s.add_argument("--lands", help="where it was written, e.g. 'UC-003 S2'")
    s.add_argument("--feature", help="feature slug, or ?")
    s.set_defaults(fn=cmd_signal)

    s = sub.add_parser("status", help="what is waiting, in workflow order")
    s.add_argument("feature", nargs="?")
    s.add_argument("--json", action="store_true")
    s.set_defaults(fn=cmd_status)

    s = sub.add_parser("questions", help="list open questions")
    s.add_argument("--owner", choices=sorted(OWNERS))
    s.add_argument("--feature", help="feature slug or artifact id")
    s.add_argument("--kind", choices=["ask", "confirm"], help="ask: open questions; confirm: our proposals")
    s.add_argument("--alike", action="store_true",
                   help="list pairs of questions in one feature that may ask for the same decision")
    s.set_defaults(fn=cmd_questions)

    s = sub.add_parser("assumptions", help="list assumptions a person has not confirmed yet")
    s.add_argument("--owner", choices=["client", "team"])
    s.add_argument("--feature", help="feature slug or artifact id")
    s.set_defaults(fn=cmd_assumptions)

    s = sub.add_parser("check", help="check ids, links and statuses; refresh INDEX.md")
    s.add_argument("file", nargs="?")
    s.set_defaults(fn=cmd_check)

    s = sub.add_parser("approve", help="record a person's approval (refuses open questions)")
    s.add_argument("id")
    s.add_argument("--by", required=True, help="the person who approved")
    s.set_defaults(fn=cmd_approve)

    s = sub.add_parser("card", help="the review card of a file or a feature: only what a person must read")
    s.add_argument("id", help="an id, or a feature slug")
    s.set_defaults(fn=cmd_card)

    s = sub.add_parser("pack", help="write the build pack of a feature for a coding agent")
    s.add_argument("feature", help="feature slug")
    s.add_argument("--to", help="also copy the pack to <dir>/<feature>/, e.g. docs/specs in the code repository")
    s.set_defaults(fn=cmd_pack)

    s = sub.add_parser("size", help="count what there is to build, per use case at any status; keep the estimate sheet")
    s.add_argument("target", nargs="?", help="a feature slug or a use case id; omit for every feature")
    s.add_argument("--sheet", action="store_true", help="write 06-estimates/<feature>.md")
    s.add_argument("--cfp", help="record the COSMIC size of one use case, at its current version")
    s.add_argument("--complexity", help="record how hard one use case is to build in this code: low, medium, high or very-high")
    s.add_argument("--added", help="the data movements a change adds: to a built use case, or since the count of an earlier version")
    s.add_argument("--changed", help="the data movements a change changes")
    s.add_argument("--removed", help="the data movements a change removes")
    s.add_argument("--small", help="a change to a built use case: how many of its changed movements are small, one thing changes")
    s.add_argument("--elsewhere", help="a change to a built use case: how many of its movements are the same work as one counted already, in another process or use case, or work the code already does")
    s.add_argument("--actual", help="record the hours one use case, or the change to it, really took")
    s.add_argument("--by", help="record who built it, e.g. person, agent, mixed")
    s.add_argument("--request", metavar="CR-###", help="the change is the one this request proposes for the use case")
    s.add_argument("--json", action="store_true")
    s.set_defaults(fn=cmd_size)

    s = sub.add_parser("built", help="record which version of a use case runs in production; a newer version is then sized as a change")
    s.add_argument("target", help="a use case id, or a feature slug for every approved use case in it")
    s.add_argument("--version", help="the version in production (default: the approved one)")
    s.set_defaults(fn=cmd_built)

    s = sub.add_parser("restore", help="take a change out: put back the text of an approved version, as a new version")
    s.add_argument("id")
    s.add_argument("--why", required=True, help="the reason and its source, e.g. 'the client turned the change down, INT-020 #2'")
    s.add_argument("--to", help="the version to put back (default: the approved one, or the one in production)")
    s.add_argument("--all", action="store_true", help="take out everything since that version, also when more than one source changed the file")
    s.set_defaults(fn=cmd_restore)

    s = sub.add_parser("change", help="a change request the client has not agreed yet: what it changes, its estimate, "
                                      "and the client's yes or no")
    s.add_argument("id", nargs="?", help="CR-###; omit to list every request")
    s.add_argument("action", nargs="?", choices=["show", "open", "sync", "approve", "reject", "withdraw", "adopt"],
                   help="open: start the proposed text of files · sync: bring a newer live text into the proposals · "
                        "approve: the client agreed · reject: the client said no · withdraw: the request was dropped · "
                        "adopt: move a change written into a live file under the request")
    s.add_argument("targets", nargs="*", help="open, adopt: the files, e.g. UC-006 BR-012")
    s.add_argument("--by", help="approve: the person who approved")
    s.add_argument("--why", help="reject, withdraw: the reason and its source")
    s.set_defaults(fn=cmd_change)

    s = sub.add_parser("trace", help="what an id or feature uses, and what uses it")
    s.add_argument("id")
    s.set_defaults(fn=cmd_trace)

    s = sub.add_parser("near", help="rules and use cases in every feature that may speak on the same subject as a rule, a use case or a sentence")
    s.add_argument("id", nargs="?", help="a rule or a use case")
    s.add_argument("--text", help="a sentence to look for instead, such as a signal not drafted yet")
    s.add_argument("-n", type=int, help=f"how many of each to list (default: {NEAR_RULES} rules, {NEAR_USE_CASES} use cases)")
    s.add_argument("--all", action="store_true", help="list every candidate")
    s.add_argument("--compared", action="store_true", help="record that this version of the rule was read against what the command lists")
    s.set_defaults(fn=cmd_near)

    s = sub.add_parser("hook", help="PostToolUse hook entry (reads JSON on stdin)")
    s.set_defaults(fn=cmd_hook)

    args = p.parse_args()
    try:
        args.fn(args)
    except BrokenPipeError:  # the reader stopped early, as in `bigin status | head`
        os.dup2(os.open(os.devnull, os.O_WRONLY), sys.stdout.fileno())
