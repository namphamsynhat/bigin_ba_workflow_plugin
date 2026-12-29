"""The commands that record sizes, what runs in production, and a change taken out of a file."""

import json
import re
import sys

from .vault import (
    APPROVABLE, Doc, HISTORY, OPEN_CHANGE, add_log, by_id, die, keep,
    keep_approved, kept_copy, load, locked, need_vault, set_front, today,
)
from .proposed import proposed_texts
from .estimate import (
    ESTIMATES, LEVELS, feature_size, fmt, log_lines, number, read_log, read_sheet,
    size_lines, write_sheet,
)
from .status import write_index
from .changes import close_rows, need_change


def cmd_size(args):
    vault = need_vault(args)
    docs = load(vault)
    ids = by_id(docs)
    target = ids.get(args.target) if args.target else None
    if args.target and not target:
        die(f"{args.target}: no feature with that slug, and no file with that id")
    setting = {k: v for k, v in (("cfp", args.cfp), ("actual", args.actual), ("by", args.by), ("complexity", args.complexity),
                                 ("added", args.added), ("changed", args.changed), ("removed", args.removed),
                                 ("small", args.small), ("elsewhere", args.elsewhere)) if v is not None}
    keep_approved(vault, docs)
    if setting:
        record_size(vault, docs, target, setting, args.request)
    else:
        show_sizes(vault, docs, target, args.sheet, args.json)


def record_size(vault, docs, target, setting, request):
    """Write what was measured into the estimate sheet: the size of one use case, the size of a change
    to it, its complexity, or the hours it really took. `request` names the change request whose
    proposed text is the change; without it the change is the one written into the use case."""
    ids = by_id(docs)
    if not target or target.type != "use-case":
        die("--complexity, --cfp, --added, --changed, --small, --removed, --elsewhere, --actual and --by change one use case: "
            "give its id, e.g. bigin size UC-003 --cfp 23")
    for key in ("cfp", "actual", "added", "changed", "removed", "small", "elsewhere"):
        if key in setting and number(setting[key]) is None:
            die(f"--{key} takes a number")
    req = None
    if request:  # the change is the text a request proposes: the use case itself is not touched
        cr = need_change(docs, request, OPEN_CHANGE)
        pr = proposed_texts(vault, cr, ids).get(target.id)
        if not pr or pr["missing"]:
            die(f"{cr.id} proposes no change to {target.id}")
        req = (cr, pr)
    mark = f"r{req[1]['revision']}" if req else f"v{target.version()}"
    if "complexity" in setting:
        level = "-".join(setting["complexity"].lower().split())
        if level not in LEVELS:
            die(f"--complexity takes one of: {', '.join(LEVELS)}")
        setting["complexity"] = f"{level} {mark}"
    built, now = target.meta.get("built_version", ""), str(target.version())
    change = bool(req) or (built.isdigit() and not target.same_text(built))  # it runs in production, and this text changes it
    agreed = (req[0].status == "approved") if req else (target.status == "approved" and target.meta.get("approved_version", "") == now)
    counted = {k: setting.pop(k) for k in ("added", "changed", "removed") if k in setting}
    sheet = vault / ESTIMATES / f"{target.feature}.md"
    earlier = (not target.same_text(read_sheet(sheet)[0].get(target.id, {}).get("at", "").split(" ")[0][1:] or now)
               or any(e["id"] == target.id and e["version"] != f"v{now}" for e in read_log(sheet)))
    if counted and not change and not earlier:  # not built: the gap to the count of an earlier version
        die(f"{target.id} has no count of an earlier version and is not a change to a built use case: there is "
            f"nothing to compare with. If it runs in production, say so first: bigin built {target.id}")
    weighed = {k: setting.pop(k) for k in ("small", "elsewhere") if k in setting}
    if weighed and not change:
        die(f"--small and --elsewhere say how a change to a built use case is priced, and {target.id} is not one")
    # a new count takes the marks of the old one with it: they are given again, or the change is priced in full
    main, cells, note = {}, {**(dict(small="", elsewhere="") if counted else {}), **counted, **weighed} if change else {}, ""
    if change and counted and "cfp" in setting:  # the agent's check: old total + added − removed = new total
        old = next((number(e["cfp"]) for e in reversed(read_log(sheet))
                    if e["id"] == target.id and e["version"] == f"v{built}"), None)
        new = old is not None and old + (number(counted.get("added")) or 0) - (number(counted.get("removed")) or 0)
        if old is not None and new != number(setting["cfp"]):
            print(f"warn  the count does not add up: {fmt(old)} CFP in production (v{built}) + added − removed = {fmt(new)}, "
                  f"not {setting['cfp']}. Check the agent's table before you use the hours", file=sys.stderr)
    if counted and change:
        cells["at"] = mark
    if ("cfp" in setting or counted) and not req:
        keep(vault, target)  # the next count of this use case is compared with this text
    if "cfp" in setting and req:
        setting.pop("cfp")  # the size of the whole use case is recorded when the change is in it
    if "cfp" in setting:
        main.update(cfp=setting.pop("cfp"), at=f"v{now}")
    if "actual" in setting and change and not agreed:
        die(f"{target.id} is a change that is not approved yet. Record its hours once it is agreed and built")
    (cells if change else main).update(setting)  # complexity, actual and by are those of the change
    if "actual" in setting and agreed and built != now:  # hours mean it is built: this version runs in production
        if change:
            cells["outcome"] = f"built v{now}"
        target.path.write_text(set_front(target.text, "built_version", now), encoding="utf-8")
        docs = load(vault)
        note = f". Version {now} is recorded as the one in production"
    with locked(vault):
        _, path = write_sheet(vault, docs, target.feature, None if req else (target.id, main),
                              (target.id, req[1]["base_version"] if req else built, cells, req[0].id if req else ""), counted)
    print(f"{target.id} updated in {path.relative_to(vault).as_posix()}{note}")


def show_sizes(vault, docs, target, sheet, as_json):
    """Print the counts of one feature, of every feature, or the row and history of one use case.
    With `sheet`, write the estimate sheet again first."""
    if target:
        slugs = [target.id if target.type == "feature" else target.feature]
    else:
        slugs = sorted({d.feature for d in docs if d.type == "use-case" and d.feature and d.status != "removed"})
    result = []
    for slug in slugs:
        if sheet:
            with locked(vault):
                size, path = write_sheet(vault, docs, slug)
        else:
            size, path = feature_size(vault, docs, slug), None
        if target and target.type == "use-case":  # one use case asked for: show its row only
            size["use_cases"] = [r for r in size["use_cases"] if r["id"] == target.id]
            size["changes"] = [c for c in size["changes"] if c["id"] == target.id]
        result.append(size)
        if not as_json:
            lines = size_lines(size)
            if target and target.type == "use-case":
                size["history"] = [e for e in size["history"] if e["id"] == target.id]
                lines = lines[:lines.index("## Totals") - 1] + log_lines(size["history"])
            print(f"# {slug}\n\n" + "\n".join(lines) + (f"\n\nSheet: {path.relative_to(vault).as_posix()}" if path else "") + "\n")
    if as_json:
        print(json.dumps(result, indent=2))
    elif not result:
        print("No use case to size yet.")

def cmd_built(args):
    """Record which version of a use case runs in production. From then on the use case is not sized
    as work to do, and a newer version of it is sized as a change."""
    vault = need_vault(args)
    docs = load(vault)
    keep_approved(vault, docs)
    target = by_id(docs).get(args.target)
    if target and target.type == "change":
        if target.status != "approved":
            die(f"{target.id} is {target.status}: only a request the client agreed can be live", 1)
        done = []
        for item in target.meta.get("changes", []) + target.meta.get("adds", []):
            d = by_id(docs).get(item.partition("@")[0])
            if d and d.type == "use-case" and d.status != "removed":
                keep(vault, d)
                d.path.write_text(set_front(d.text, "built_version", str(d.version())), encoding="utf-8")
                done.append(f"{d.id} v{d.version()}")
        text = set_front(set_front(target.path.read_text(encoding="utf-8"), "status", "built"), "updated", today())
        target.path.write_text(add_log(text, f"- {today()} — in production"), encoding="utf-8")
        docs = load(vault)
        with locked(vault):
            close_rows(vault, docs, target, lambda c: "built")
        write_index(vault, docs)
        print(f"{target.id} is in production: " + (", ".join(done) or "no use case"))
        return
    if not target or target.type not in ("use-case", "feature"):
        die(f"{args.target}: no use case with that id, no feature with that slug, and no change request")
    if args.version and target.type == "feature":
        die("--version names the version of one use case: give its id")
    ucs = [target] if target.type == "use-case" else sorted(
        (d for d in docs if d.type == "use-case" and d.feature == target.id and d.status != "removed"), key=lambda d: d.id)
    done, skipped = [], []
    for d in ucs:
        ver = args.version or d.meta.get("approved_version", "")
        if not ver:
            skipped.append(f"{d.id}: no version of it was approved. Approve it, or name the version: bigin built {d.id} --version <n>")
        elif not (ver.isdigit() and 0 < int(ver) <= d.version()):
            skipped.append(f"{d.id}: it has no version {ver}")
        elif not kept_copy(vault, d.id, ver).exists() and not d.same_text(ver):
            skipped.append(f"{d.id}: the text of version {ver} is not kept, so a change cannot be measured against it. "
                           f"Put that text in {HISTORY}/{d.id}@{ver}.md (from git or a backup) and run this again")
        else:
            if not kept_copy(vault, d.id, ver).exists():  # a draft that was built as it stands
                kept_copy(vault, d.id, ver).parent.mkdir(parents=True, exist_ok=True)
                kept_copy(vault, d.id, ver).write_text(d.text, encoding="utf-8")
            d.path.write_text(set_front(d.text, "built_version", ver), encoding="utf-8")
            done.append(f"{d.id} v{ver}")
    write_index(vault, load(vault))
    if done:
        print("in production: " + ", ".join(done))
    for line in skipped:
        print(f"skipped {line}", file=sys.stderr)
    sys.exit(1 if skipped and not done else 0)


def cmd_restore(args):
    """Take a change out: put back the text of an approved version, as a new version. The approval of
    that text stands. The text that is taken out is kept too."""
    vault = need_vault(args)
    docs = load(vault)
    keep_approved(vault, docs)
    doc = by_id(docs).get(args.id)
    if not doc or doc.type not in APPROVABLE:
        die(f"{args.id}: nothing to restore with that id")
    if not args.why.strip():
        die("--why needs the reason and its source, e.g. --why \"the client turned the change down, INT-020 #2\"")
    now, approved = doc.version(), doc.meta.get("approved_version", "")
    live = doc.meta.get("built_version", "")
    to = args.to or (approved if approved not in ("", str(now)) else live)
    if not (to.isdigit() and int(to) < now) or doc.same_text(to):
        die(f"{doc.id} has no change to take out: it holds the text of version {to or now}", 1)
    source = kept_copy(vault, doc.id, to)
    if not source.exists():
        die(f"the text of {doc.id} version {to} is not kept ({HISTORY}/{doc.id}@{to}.md). Put it there from git or a "
            "backup and run this again, or take the change out by hand", 1)
    old = Doc(source, vault)
    was_approved = old.status in ("approved", "done")
    if not was_approved and to != live:  # what a person said is live is agreed text too
        die(f"version {to} of {doc.id} was never approved and is not the one in production: only agreed text is put back", 1)
    since = [m.group(2) for l in doc.section("Changelog").splitlines()
             for m in [re.match(r"- v(\d+)\b[^—]*—\s*(.+)$", l)]
             if m and int(to) < int(m.group(1)) <= now and not m.group(2).startswith(("approved by", "back to"))]
    others = sorted({x.group(0) for l in since for x in re.finditer(r"\b(?:INT|CR)-\d{3,}\b", l)})
    if len(others) > 1 and not args.all:
        die(f"{doc.id} was changed by more than one source since version {to} ({', '.join(others)}): putting version {to} "
            "back takes all of it out, also what the client agreed. Take the one change out by hand "
            "(/bigin-ba:draft), or pass --all when all of it is turned down", 1)
    with locked(vault):
        taken = kept_copy(vault, doc.id, now)
        if not (taken.exists() and doc.status in ("approved", "done")):  # nothing is lost: the client may ask again
            taken.write_text(doc.text, encoding="utf-8")
        new = str(now + 1)
        line = (f"- v{new} ({today()}) — back to the text of v{to}, "
                + (f"approved by {old.meta.get('approved_by', '?')}" if was_approved else "the one in production")
                + f": {args.why.strip()}")
        text, log = old.text, re.search(r"^## Changelog[ \t]*$", doc.text, re.M)
        cut_at = re.search(r"^## Changelog[ \t]*$", text, re.M)
        if log and cut_at:  # the history of the file is that of today, not of the day it was approved
            text = text[:cut_at.start()] + doc.text[log.start():]
        text = text.rstrip("\n") + "\n" + line + "\n"
        for key, value in (("version", new), ("approved_version", new if was_approved else ""),
                           ("restored", f"v{to} as v{new}"), ("updated", today())):
            text = set_front(text, key, value)
        if doc.meta.get("built_version"):
            text = set_front(text, "built_version", doc.meta["built_version"])
        doc.path.write_text(text, encoding="utf-8")
        docs = load(vault)
        sheet = vault / ESTIMATES / f"{doc.feature}.md"
        if doc.type == "use-case" and sheet.exists():
            kept, changes, _ = read_sheet(sheet)
            main, row = {}, next((c for c in changes if c["id"] == doc.id and not c["outcome"] and not c.get("request")), None)
            cells = kept.get(doc.id, {})
            if row and number(cells.get("cfp")) and cells.get("at", "").split(" ")[0] == f"v{now}" == row["at"].split(" ")[0]:
                was = number(cells["cfp"]) - (number(row["added"]) or 0) + (number(row["removed"]) or 0)
                main = {"cfp": fmt(was), "at": f"v{new}"}  # the size of the whole use case, without the change
            write_sheet(vault, docs, doc.feature, (doc.id, main),
                        (doc.id, to, {"outcome": f"taken out v{new}"} if row else {}))
        write_index(vault, docs)
    print(f"{doc.id} is version {new}: the text of version {to}, {'approved' if was_approved else 'the one in production'}. The text taken out is kept in "
          f"{taken.relative_to(vault).as_posix()}")
    fresh = by_id(docs)[doc.id]
    built_on = sorted({d.id for d in docs for item in d.meta.get("built_from", [])
                       if item.split("@")[0] == doc.id and not fresh.same_text(item.partition("@")[2])})
    if built_on:
        print(f"Built on a version that is taken out, so stale now: {', '.join(built_on)}")
