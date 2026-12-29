"""The everyday commands: init, new, signal, status, questions, check, the hook, approve, card, trace, near."""

import json
import os
import sys
from pathlib import Path

from .vault import (
    APPROVABLE, BRIEF, CHANGES_DIR, CONFIG, DEEP, DESIGN, FOLDERS, ID_RE,
    INBOX, INDEX, KINDS, LIBRARY, NAMED, REF_KINDS, REQ, RISK_RE,
    SIGNAL_STATUS, STATUS, STORIES, TEMPLATES, by_id, die, find_vault, keep_approved,
    load, locked, need_note, need_vault, set_front, slugify, today,
)
from .questions import may_repeat, pending, tally
from .subject import NEAR_RULES, NEAR_TWINS, NEAR_USE_CASES, near, says, stems, tied, uncompared
from .checks import check_all, check_doc, print_results
from .status import waiting, write_index
from .approval import approval_problems, card_lines, write_approval
from .library import add_files, file_reference
from .changes import change_approve, change_card


def cmd_init(args):
    vault = Path(args.dir or os.getcwd()).resolve()
    for folder in FOLDERS:
        (vault / folder).mkdir(parents=True, exist_ok=True)
    made = []
    for name, template in ((CONFIG, "config.md"), (f"{REQ}/GLOSSARY.md", "glossary.md"),
                           (f"{REQ}/{BRIEF}", "domain-brief.md"), ("CLAUDE.md", "vault-claude.md")):
        target = vault / name
        if not target.exists():
            text = (TEMPLATES / template).read_text(encoding="utf-8")
            target.write_text(text.replace("{{date}}", today()), encoding="utf-8")
            made.append(name)
    write_index(vault, load(vault))
    print(f"vault ready at {vault}")
    print("created: " + (", ".join(made) or "nothing new (already set up)"))


def cmd_new(args):
    vault = need_vault(args)
    with locked(vault):
        make_new(vault, args)


def make_new(vault, args):
    docs = load(vault)
    kind, title = args.kind, " ".join(args.title.replace("|", "/").split())
    if not title:
        die("the title is empty")
    if args.file and kind not in ("int", "ref"):
        die("--file is for intake notes and library documents: bigin new int|ref \"<Title>\" --file <path>")
    if kind != "ref" and (args.ref_kind or args.revision or args.outside or (args.source and kind != "cr")):
        die("--kind, --revision and --outside are for library documents, --from for those and for change requests: "
            "bigin new ref \"<Title>\"")
    request = None
    if args.change:
        request = by_id(docs).get(args.change)
        if kind not in ("uc", "br") or not request or request.type != "change" or request.status != "proposed":
            die("--change names an open change request, for a use case or a rule made for it: "
                "bigin new uc \"<Title>\" --feature <slug> --change CR-###")
    if args.ref_kind and args.ref_kind not in REF_KINDS:
        die(f"--kind must be one of: {', '.join(sorted(REF_KINDS))}")
    note = need_note(docs, args.source) if args.source else None
    for name in args.file or []:
        if not Path(name).expanduser().is_file():
            die(f"{name}: no such file")
    values = {"title": title, "date": today(), "feature": args.feature or "", "epic": args.epic or ""}
    if args.feature and args.feature not in {d.id for d in docs if d.type == "feature"}:
        die(f"feature '{args.feature}' has no page. Create it: bigin new feature \"<Name>\"")
    if kind in NAMED:
        folder, template = NAMED[kind]
        values["id"] = slugify(title)
        if values["id"] == "untitled":
            die("the file is named after the title: it needs Latin letters or digits")
        path = vault / folder / f"{values['id']}.md"
    else:
        prefix, folder, template = KINDS[kind]
        used = [int(m.group(2)) for d in docs for m in [ID_RE.fullmatch(d.id)] if m and m.group(1) == prefix]
        used += [int(m.group(2)) for f in (vault / folder).rglob(f"{prefix}-*.md")  # also files load() could not read
                 for m in [ID_RE.match(f.name)] if m and m.group(1) == prefix]
        values["id"] = f"{prefix}-{max(used, default=0) + 1:03d}"
        name = f"{values['id']}-{slugify(title)}"
        if kind == "ep":
            path = vault / folder / name / f"{name}.md"
        elif kind == "us":
            epic = next((d for d in docs if d.id == args.epic and d.type == "epic"), None)
            if not epic:
                die("a story needs its epic: --epic EP-###")
            values["feature"] = values["feature"] or epic.feature
            path = epic.path.parent / f"{name}.md"
        else:
            path = vault / folder / f"{name}.md"
    if path.exists():
        die(f"{path.relative_to(vault)} already exists")
    text = (TEMPLATES / template).read_text(encoding="utf-8")
    for key, value in values.items():
        text = text.replace("{{" + key + "}}", value)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")
    if kind == "ref":
        if args.ref_kind:
            path.write_text(set_front(path.read_text(encoding="utf-8"), "kind", args.ref_kind), encoding="utf-8")
        for line in file_reference(vault, path, args.file or [], args.revision, note, args.outside, first=True):
            print(f"{values['id']} {line}")
    elif args.file:
        for line in add_files(vault, path, args.file):
            print(f"{values['id']} {line}")
    if kind == "cr" and note:
        path.write_text(set_front(path.read_text(encoding="utf-8"), "sources", [note.id]), encoding="utf-8")
    if request:  # made for a request: it stays a draft until the client agrees, and is removed if they do not
        path.write_text(set_front(path.read_text(encoding="utf-8"), "change", request.id), encoding="utf-8")
        request.path.write_text(set_front(request.path.read_text(encoding="utf-8"), "adds",
                                          [*request.meta.get("adds", []), values["id"]]), encoding="utf-8")
    write_index(vault, load(vault))
    print(f"{values['id']} {path.relative_to(vault).as_posix()}")


def cmd_signal(args):
    """Change rows of a note's Signals table, so nobody hand-edits a long shared table."""
    vault = need_vault(args)
    rows = {n.lstrip("#") for n in args.n}
    if args.status is None and args.lands is None and args.feature is None:
        die("nothing to change: give --status, --lands or --feature")
    if args.status and args.status not in SIGNAL_STATUS:
        die(f"status '{args.status}' is not one of: {', '.join(sorted(SIGNAL_STATUS))}")
    with locked(vault):
        docs = load(vault)
        doc = by_id(docs).get(args.id)
        if not doc or doc.type != "intake":
            die(f"{args.id}: no intake note with that id")
        features = {d.id for d in docs if d.type == "feature"}
        if args.feature and args.feature != "?" and args.feature not in features:
            die(f"feature '{args.feature}' has no page. Create it: bigin new feature \"<Name>\"")
        lines, section, width, left = doc.path.read_text(encoding="utf-8").splitlines(keepends=True), "", 9, set(rows)
        for i, line in enumerate(lines):
            if line.startswith("## "):
                section = line.strip()
            cells = line.rstrip("\n").split("|")  # ['', ' 3 ', type, signal, quote, feature, status, lands, ...]
            first = cells[1].strip() if len(cells) > 1 else ""
            if section != "## Signals" or not line.startswith("|"):
                continue
            if first == "#":
                width = len(cells)
            if first not in left:
                continue
            if len(cells) != width:
                die(f"{args.id} #{first}: the row does not have the columns of the table header. "
                    "Is there a '|' inside a cell? Fix the row by hand first")
            for at, value in ((5, args.feature), (6, args.status), (7, args.lands)):
                if value is not None:
                    cells[at] = f" {value.replace('|', '/')} "
            lines[i] = "|".join(cells) + "\n"
            left.discard(first)
        if left:
            die(f"{args.id} has no signal #{', #'.join(sorted(left))}. Nothing was changed")
        doc.path.write_text(set_front("".join(lines), "updated", today()), encoding="utf-8")
        docs = load(vault)
        write_index(vault, docs)
    errors = [e for e in check_doc(by_id(docs)[args.id], by_id(docs), features)[0]
              if any(e.startswith(f"signal #{n}:") for n in rows)]
    for e in errors:
        print(f"ERROR {e}")
    print(f"{args.id} #{', #'.join(sorted(rows, key=int))} updated")
    sys.exit(1 if errors else 0)


def cmd_status(args):
    vault = need_vault(args)
    docs = load(vault)
    feature = args.feature
    if feature:  # a feature slug, or the id of something in the feature
        target = by_id(docs).get(feature)
        feature = target and (target.id if target.type == "feature" else target.feature)
        if not feature:
            die(f"{args.feature}: no feature with that slug, and no file of a feature with that id")
        docs_view = [d for d in docs if feature in (d.id, d.feature)
                     or (d.type in ("domain", "reference") and feature in d.meta.get("features", []))
                     or (d.type == "intake" and any(row["feature"] == feature for row in d.signals()))]
    else:
        docs_view = docs
    keep_approved(vault, docs)  # before a skill edits an approved file: status is the first thing it runs
    steps = waiting(docs_view, vault)
    if feature:  # keep only the signal lines of this feature
        steps = [(s, [l for l in lines if not s.startswith("draft") or l.startswith(feature + ":")])
                 for s, lines in steps]
    if args.json:
        print(json.dumps({s.split(" — ")[0]: lines for s, lines in steps}, indent=2))
        return
    errors = sum(len(e) for e, _ in check_all(docs).values())
    if errors:  # first, so it is read even when the list below is long
        print(f"{errors} check error(s): run `bigin check` and fix them first\n")
    empty = True
    for step, lines in steps:
        if lines:
            empty = False
            print(step)
            for line in lines:
                print(f"  {line}")
    if empty:
        print("Nothing is waiting.")


def cmd_questions(args):
    vault = need_vault(args)
    count = 0
    docs = load(vault)
    scope = {args.feature} | {d.id for d in docs if d.feature == args.feature or (
        d.type == "intake" and any(row["feature"] == args.feature for row in d.signals()))}
    if args.alike:
        pairs = [(a, b) for a, b in may_repeat(docs)
                 if not args.feature or scope & {a["doc"].id, b["doc"].id}]
        for a, b in pairs:
            print(f"- {a['text']}  ({a['doc'].id}, {a['state']})\n  {b['text']}  ({b['doc'].id}, {b['state']})")
        print(f"\n{len(pairs)} pair(s) that may ask for the same decision. Read each: same decision -> keep one "
              "(rules section 5); different -> leave both")
        return
    for q in sorted(pending(docs), key=lambda q: not q["must"]):  # must-ask first; the rest in file order
        doc = q["doc"]
        if args.feature and not scope & {doc.id, *q["refs"]}:
            continue
        if args.owner and q["owner"] != args.owner:
            continue
        if args.kind and (args.kind == "confirm") != q["confirm"]:
            continue
        count += 1
        tag = (q["owner"] or "no owner") + (", must" if q["must"] else "") + (", confirm" if q["confirm"] else "")
        if q["state"] == "answered":
            tag += ", answered - not applied yet"
        holds = f"  holds: {', '.join(q['refs'])}" if q["refs"] else ""
        print(f"- [{tag}] {q['text']}  ({doc.id}, {doc.rel}){holds}")
        if q["options"] and q["state"] == "open":
            print(f"    options: {q['options']}")
    print(f"\n{count} unsettled question(s)")


def cmd_assumptions(args):
    """Assumptions in files a person has not approved yet: the list to confirm."""
    docs = load(need_vault(args))
    scope = {args.feature} | {d.id for d in docs if d.feature == args.feature}
    count = 0
    for doc in docs:
        if doc.status in ("approved", "done", "removed", "withdrawn", "dropped"):
            continue
        if args.feature and doc.id not in scope:
            continue
        for number, owner, text in sorted(doc.assumptions(), key=lambda a: not RISK_RE.search(a[2])):
            if args.owner and owner != args.owner:
                continue
            count += 1
            tag = (owner or "no owner") + (", costly if wrong" if RISK_RE.search(text) else "")
            print(f"- [{tag}] {RISK_RE.sub('', text)}  ({doc.id} {number})")
    print(f"\n{count} assumption(s) not confirmed yet")


def cmd_check(args):
    vault = need_vault(args)
    docs = load(vault)
    DEEP[0] = True
    results = check_all(docs)
    if args.file:  # an id or a path
        doc = by_id(docs).get(args.file)
        target = doc.path.resolve() if doc else Path(args.file).resolve()
        results = {rel: r for rel, r in results.items() if (vault / rel).resolve() == target}
        if not results:
            die(f"{args.file}: not a file the vault checks. Give an id, or the path of a note, "
                "requirement, design or story")
    errors = print_results(results)
    write_index(vault, docs)
    if not errors:
        print(f"ok — {len(results)} file(s) checked")
    sys.exit(1 if errors else 0)


def cmd_hook(_args):
    """PostToolUse hook: check the file just written and refresh the index. Quiet outside a vault."""
    try:
        data = json.load(sys.stdin)
        written = Path(data.get("tool_input", {}).get("file_path", "")).resolve()
    except (ValueError, OSError, AttributeError, TypeError):
        return
    # start from the file: the vault may be a folder inside the project, not the project folder itself
    vault = find_vault(written.parent) or find_vault(os.environ.get("CLAUDE_PROJECT_DIR") or data.get("cwd"))
    if not vault or vault not in written.parents or written.suffix != ".md" or written.name == INDEX:
        return
    rel = written.relative_to(vault).as_posix()
    if not rel.startswith((INBOX, REQ, DESIGN, STORIES, LIBRARY, CHANGES_DIR)):
        return
    docs = load(vault)
    write_index(vault, docs)
    results = {r: v for r, v in check_all(docs).items() if r == rel}
    errors = [f"{r}: {e}" for r, (err, _) in results.items() for e in err]
    if errors:  # "block" sends the reason back to Claude; the file is already written
        reason = "bigin check failed on the file you just wrote. Fix it:\n- " + "\n- ".join(errors)
        print(json.dumps({"decision": "block", "reason": reason}))


def cmd_approve(args):
    vault = need_vault(args)
    docs = load(vault)
    doc = by_id(docs).get(args.id)
    if doc and doc.type == "change":
        return change_approve(vault, docs, doc, args.by)
    if not doc or doc.type not in APPROVABLE:
        die(f"{args.id}: nothing to approve with that id")
    if doc.status == "approved" and str(doc.version()) == doc.meta.get("approved_version", ""):
        die(f"{args.id} is already approved at version {doc.version()}", 1)
    if not args.by.strip():
        die("--by needs the name of the person who approved")
    asked = by_id(docs).get(doc.meta.get("change", ""))
    if asked and asked.status == "proposed":
        die(f"{args.id} was made for {asked.id}, which the client has not agreed yet. It is approved with the "
            f"request: bigin approve {asked.id} --by \"<name>\"", 1)
    errors, warnings = approval_problems(vault, doc, docs)
    if errors:
        for e in errors:
            print(f"ERROR {e}", file=sys.stderr)
        die(f"{args.id} not approved", 1)
    write_approval(vault, doc, args.by)
    for w in warnings:
        print(f"warn  {w}")
    print(f"{args.id} approved at version {doc.version()} by {args.by}")


def cmd_card(args):
    vault = need_vault(args)
    docs = load(vault)
    doc = by_id(docs).get(args.id)
    if not doc:
        die(f"{args.id}: nothing with that id")
    if doc.type == "change":
        print("\n".join(change_card(vault, docs, doc)))
        return
    if doc.type != "feature":
        errors, warnings = check_all(docs)[doc.rel]
        print("\n".join(card_lines(doc, docs)))
        for e in errors:
            print(f"ERROR {e}")
        for w in warnings:
            print(f"warn  {w}")
        return
    own = sorted((d for d in docs if d.feature == doc.id and d.type in APPROVABLE and d.status != "removed"),
                 key=lambda d: (list(STATUS).index(d.type), d.id))
    print(f"{doc.title or doc.id} — feature, {doc.status}. {len(own)} file(s).\n")
    seen, total = [], 0
    for d in own:
        asks, proposals, answered, assumed, soft_steps = tally(d, docs)
        total += len(d.clean.split())
        parts = [f"{len(x)} {name}" for x, name in ((asks, "question(s)"), (answered, "answer(s) to apply"),
                                                    (proposals, "proposal(s)"), (assumed, "assumption(s)")) if x]
        state = "approved" if d.status in ("approved", "done") else ("held" if asks or answered else "ready to review")
        print(f"- {d.id} {d.title} [{d.type}, v{d.version()}, {state}] " + (", ".join(parts) or "nothing to decide"))
        seen += [q for q in asks + proposals if q not in seen]
    print(f"\nThe full text is about {total} words. To decide: {sum(1 for q in seen if not q['confirm'])} "
          f"open question(s), {sum(1 for q in seen if q['confirm'])} proposal(s).")
    for q in seen:
        tag = (q["owner"] or "no owner") + (", must" if q["must"] else "") + (", confirm" if q["confirm"] else "")
        print(f"- [{tag}] {q['text']} ({q['doc'].id})" + (f"\n    options: {q['options']}" if q["options"] else ""))


def cmd_trace(args):
    vault = need_vault(args)
    docs = load(vault)
    ids = by_id(docs)
    target = ids.get(args.id)
    if not target:
        die(f"{args.id}: not found", 1)

    def line(d):
        return f"  {d.id}  {d.status:<10} {d.title}  ({d.rel})"

    print(f"{target.id} — {target.title} [{target.type}, {target.status}]  {target.rel}")
    if target.type == "feature":
        print("\nBelongs to this feature:")
        for d in docs:
            if d.feature == target.id and d is not target:
                print(line(d))
        print("\nSignals:")
        for d in docs:
            for row in (d.signals() if d.type == "intake" else []):
                if row["feature"] == target.id:
                    print(f"  {d.id} #{row['n']}  {row['status']:<9} {row['signal'][:80]}  → {row['lands'] or '-'}")
        return
    if target.type == "intake":
        print("\nSignals:")
        for row in target.signals():
            print(f"  #{row['n']}  {row['status']:<9} {row['feature'] or '?':<20} → {row['lands'] or '-'}")
    uses = [ids[r] for r in sorted(target.refs()) if r in ids]
    print("\nUses (mentions):")
    for d in uses:
        print(line(d))
    print("\nUsed by (mentioned in):")
    for d in docs:
        if target.id in d.refs():
            print(line(d))


def cmd_near(args):
    vault = need_vault(args)
    docs = load(vault)
    target = by_id(docs).get(args.id) if args.id else None
    if args.id and (not target or target.type not in ("rule", "use-case")):
        die(f"{args.id}: give the id of a rule or a use case, or --text \"<what it says>\"", 1)
    if not target and not args.text:
        die("give the id of a rule or a use case, or --text \"<what it says>\"")
    if args.compared:
        if not target or target.type != "rule":
            die("--compared records that a rule was read against what this command lists: give a BR id")
        with locked(vault):
            text = set_front(target.path.read_text(encoding="utf-8"), "compared", str(target.version()))
            target.path.write_text(text, encoding="utf-8")
        write_index(vault, load(vault))
        print(f"{target.id}: version {target.version()} recorded as read against the rules on the same subject")
        return
    linked = tied(target, docs) if target else {}
    rules, cases = near(says(target) if target else stems(args.text), docs, skip=target, linked=linked)
    # A rule is short, and the rule it contradicts may share few words with it. The use cases are long: the
    # one that does the same job in another feature is found far more surely, and it lists the rule we miss.
    twins = {}
    for uc in ([d for d in docs if d.type == "use-case" and d.status != "removed" and target.id in d.refs()]
               if target and target.type == "rule" else []):
        if uc.feature == target.feature or not target.feature:
            for found in near(says(uc), docs, skip=uc)[1][:NEAR_TWINS]:
                if target.id not in found[1].refs():
                    twins.setdefault(found[1].id, (uc.id, found))
    listed = {d.id for _, d, _ in cases[:len(cases) if args.all else args.n or NEAR_USE_CASES]}
    extra = [found for twin, (_, found) in sorted(twins.items()) if twin not in listed]
    if target:
        print(f"{target.id} — {target.title} [{target.type}, {target.status} v{target.version()}, {target.feature or 'no feature'}]\n")

    def show(found, limit, name, more=()):
        first = found if args.all else found[:limit]
        print(f"{name} that may speak on the same subject, in every feature ({len(first) + len(more)} of {len(found)}):")
        for n, (_, d, both) in enumerate([*first, *more]):
            why = f"  · applied with it in {linked[d.id]}" if d.id in linked else ""
            what = f"shares: {', '.join(both[:6])}"
            if d.id in twins:
                why += f"  · does much the same as {twins[d.id][0]}, which applies it: read its steps and its Rules table"
                if n >= len(first):  # found through that use case, so these are the words the two use cases share
                    what = f"shares with {twins[d.id][0]}: {', '.join(both[:6])}"
            print(f"  {d.id}  {d.status} v{d.version()}  {d.feature or '-'}  {d.title}\n      {what}{why}  ({d.rel})")
        if not (first or more):
            print("  none")
        print()

    show(rules, args.n or NEAR_RULES, "Rules")
    show(cases, args.n or NEAR_USE_CASES, "Use cases", extra)
    print("Candidates, picked by the words they share, the closest first: the script cannot judge meaning. Read each "
          "one against the text: how many, who, when, in what order. For a use case in another feature, read its "
          "steps and its Rules table. Different answer → rules section 3.")
    if target and target.type == "rule" and uncompared(target):
        print(f"When you have read them: bigin near {target.id} --compared")
