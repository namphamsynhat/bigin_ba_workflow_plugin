"""Change requests: open a proposed text, keep it in step, and act on the client's yes or no."""

import re
import sys

from .vault import (
    CHANGES_DIR, OPEN_CHANGE, Doc, HISTORY, add_log, by_id, die, keep, kept_copy,
    load, locked, need_vault, set_front, some, today,
)
from .questions import blockers, soft
from .merge import BANNER, body_of, hunks, merge_bodies, with_body
from .proposed import base_path, prop_path, proposed_texts
from .estimate import ESTIMATES, feature_size, fmt, number, read_sheet, request_rows, write_sheet
from .status import change_waits_for, write_index
from .approval import approval_problems, write_approval


def need_change(docs, cr_id, status=("proposed",)):
    cr = by_id(docs).get(cr_id)
    if not cr or cr.type != "change":
        die(f"{cr_id}: no change request with that id")
    if status and cr.status not in status:
        die(f"{cr.id} is {cr.status}: this is for a request that is {' or '.join(status)}", 1)
    return cr


LISTS = ("sources", "rules")  # the frontmatter lists a request may add to; the rest of the frontmatter is the file's own


def write_proposal(path, cr, live, body, revision=1, lists=None):
    """Write a proposed text: its own frontmatter, the line that says it is not agreed, then the body."""
    lists = live.meta if lists is None else lists
    front = ["---", "type: proposal", f"change: {cr.id}", f"proposes: {live.id}",
             f"base_version: {live.version() or ''}", f"revision: {revision}"]
    front += [f"{k}: [{', '.join(lists[k])}]" for k in LISTS if k in lists]
    front += [f"updated: {today()}", "---", "", BANNER.format(cr=cr.id, rel=live.rel), ""]
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("\n".join(front + [body.strip("\n"), ""]), encoding="utf-8")


def open_proposal(vault, cr, live, body=None, lists=None):
    """Start the proposed text of one file from its agreed text, and keep that agreed text beside it:
    the proposal is later read against it. `body` is given when the change is already written (adopt)."""
    base = base_path(vault, cr.id, live.id)
    base.parent.mkdir(parents=True, exist_ok=True)
    base.write_text(live.text, encoding="utf-8")
    path = prop_path(vault, cr.id, live.id)
    write_proposal(path, cr, live, body_of(live.text) if body is None else body, lists=lists)
    set_changes(cr, live.id, live.version())
    return path


def set_changes(cr, target, version):
    """Record in the request which file it changes and from which version."""
    items = [x for x in cr.meta.get("changes", []) if x.partition("@")[0] != target]
    items.append(f"{target}@{version}" if version else target)
    cr.path.write_text(set_front(cr.path.read_text(encoding="utf-8"), "changes", sorted(items)), encoding="utf-8")
    cr.meta["changes"] = sorted(items)


def may_propose(d):
    return d.type in ("use-case", "rule", "entity") and d.status not in ("removed",)


def change_open(vault, docs, cr, targets):
    ids = by_id(docs)
    for ref in targets:
        d = ids.get(ref)
        if not d or not may_propose(d):
            die(f"{ref}: a request proposes a change to a use case, a rule or an entity page that exists")
        agreed = d.type == "entity" or d.status == "approved" or d.meta.get("built_version")
        if not agreed:
            die(f"{ref} is a draft that was never approved and is not live: there is no agreed text to protect. "
                "Change it in place", 1)
        if prop_path(vault, cr.id, ref).exists():
            print(f"{ref}: already open in {prop_path(vault, cr.id, ref).relative_to(vault).as_posix()}")
            continue
        if d.type != "entity":
            keep(vault, d)
        path = open_proposal(vault, cr, d)
        print(f"{ref}: write the change in {path.relative_to(vault).as_posix()} — {d.rel} stays as it is")
    write_index(vault, load(vault))


def change_sync(vault, docs, cr):
    """The live text moved on: bring that change into each proposed text."""
    ids, bad = by_id(docs), 0
    for ref, pr in proposed_texts(vault, cr, ids).items():
        if pr["missing"] or not pr["behind"]:
            continue
        live = pr["live"]
        merged, clashes, notes = merge_bodies(body_of(pr["text"]), body_of(pr["base_text"]), body_of(live.text), "mine")
        if clashes:
            bad += 1
            print(f"{ref}: the live text and the proposal changed the same lines — nothing written for it")
            print_clashes(clashes, "the proposal", "the live text now")
            continue
        write_proposal(pr["path"], cr, live, merged, int(number(pr["revision"]) or 1) + 1, pr["meta"])
        base_path(vault, cr.id, ref).write_text(live.text, encoding="utf-8")
        set_changes(cr, ref, live.version())
        print(f"{ref}: the proposal now starts from version {live.version() or 'today'} of the live text"
              + "".join(f"\n  note: {n}" for n in notes))
    sys.exit(1 if bad else 0)


def print_clashes(clashes, mine, theirs):
    for was, m, th in clashes:
        print("  agreed:      " + (" / ".join(l.strip()[:150] for l in was) or "(nothing here)"))
        print(f"  {mine}: " + (" / ".join(l.strip()[:150] for l in m) or "(removed)"))
        print(f"  {theirs}: " + (" / ".join(l.strip()[:150] for l in th) or "(removed)"))


def change_approve(vault, docs, cr, by):
    """The client agreed: every proposed text goes into its file, or none does."""
    if cr.status != "proposed":
        die(f"{cr.id} is {cr.status}: only a request that is proposed can be approved", 1)
    if not by.strip():
        die("--by needs the name of the person who approved")
    ids = by_id(docs)
    errors, plan, notes = [], [], []
    for q in blockers(cr, docs):
        if not soft(q):
            errors.append(f"open question on the request: {q['text'][:70]}")
    props = proposed_texts(vault, cr, ids)
    for ref, pr in sorted(props.items()):
        if pr["missing"]:
            errors.append(f"{ref}: its proposed text is not there")
            continue
        live = pr["live"]
        if not pr["behind"]:
            merged, clashes, extra = body_of(pr["text"]), [], []
        else:
            merged, clashes, extra = merge_bodies(body_of(live.text), body_of(pr["base_text"]), body_of(pr["text"]))
        if clashes:
            errors.append(f"{ref}: the live text and the request changed the same lines")
            print(f"{ref}:")
            print_clashes(clashes, "the live text", f"{cr.id}      ")
        notes += [f"{ref}: {n}" for n in extra]
        plan.append((live, pr, merged))
    added = [ids[x] for x in cr.meta.get("adds", []) if x in ids and ids[x].status == "draft"]
    for d in added:
        errs, warns = approval_problems(vault, d, docs)
        errors += [f"{d.id}: {e}" for e in errs]
        notes += [f"{d.id}: {w}" for w in warns]
    if errors:
        for e in errors:
            print(f"ERROR {e}", file=sys.stderr)
        die(f"{cr.id} not approved: nothing was written. Settle these, then run it again "
            f"(a clash: change the proposed text under {CHANGES_DIR}/{cr.id}/, or bigin change {cr.id} sync)", 1)
    with locked(vault):
        for live, pr, merged in plan:
            text = with_body(live.text, merged)
            for key in LISTS:  # what the request added to the lists in the frontmatter
                more = [x for x in pr["meta"].get(key, []) + (cr.meta.get("sources", []) if key == "sources" else [])
                        if x not in live.meta.get(key, [])]
                if more and (key in live.meta or key == "sources") and live.type != "entity":
                    text = set_front(text, key, [*live.meta.get(key, []), *more])
            if live.type == "entity":
                live.path.write_text(set_front(add_log(text, f"{cr.id} agreed by the client: {cr.title}", True), "updated", today()), encoding="utf-8")
                continue
            new = live.version() + 1
            text = set_front(add_log(text, f"- v{new} ({today()}) — {cr.id} agreed by the client: {cr.title}"), "version", str(new))
            if live.status in ("approved", "done"):  # its approval stands, and now covers the change
                write_approval(vault, live, by, text, index=False)
                keep(vault, Doc(live.path, vault))
            else:
                live.path.write_text(set_front(text, "updated", today()), encoding="utf-8")
        for d in added:
            write_approval(vault, d, by, index=False)
        text = cr.path.read_text(encoding="utf-8")
        for key, value in (("status", "approved"), ("approved_by", by), ("updated", today())):
            text = set_front(text, key, value)
        cr.path.write_text(add_log(text, f"- {today()} — agreed by the client; approved by {by}"), encoding="utf-8")
        write_index(vault, load(vault))
    for n in notes:
        print(f"note  {n}")
    print(f"{cr.id} approved by {by}: {len(plan)} file(s) changed" + (f", {len(added)} new file(s) approved" if added else "")
          + f". Next: stories for the change, and when it is live: bigin built {cr.id}")


def set_signals(doc, rows, status):
    """Set the status of some signal rows of a note."""
    lines, section = doc.path.read_text(encoding="utf-8").splitlines(keepends=True), ""
    for i, line in enumerate(lines):
        if line.startswith("## "):
            section = line.strip()
        cells = line.rstrip("\n").split("|")
        if section == "## Signals" and len(cells) > 7 and cells[1].strip() in rows:
            cells[6] = f" {status} "
            lines[i] = "|".join(cells) + "\n"
    doc.path.write_text(set_front("".join(lines), "updated", today()), encoding="utf-8")


def close_rows(vault, docs, cr, outcome):
    for slug in sorted({slug for slug, c in request_rows(vault, cr.id) if not c["outcome"]}):
        kept, changes, _ = read_sheet(vault / ESTIMATES / f"{slug}.md")
        for c in changes:
            if c.get("request") == cr.id and not c["outcome"]:
                write_sheet(vault, docs, slug, None, (c["id"], c["from"], {"outcome": outcome(c)}, cr.id))


def change_reject(vault, docs, cr, why, status="rejected"):
    """The client said no: the live files never held the change, so there is nothing to undo."""
    if not why.strip():
        die("--why needs the reason and its source, e.g. --why \"the client turned it down, INT-020 #2\"")
    ids, removed, marked = by_id(docs), [], []
    with locked(vault):
        for ref in cr.meta.get("adds", []):
            d = ids.get(ref)
            if d and d.status == "draft":
                text = set_front(set_front(d.text, "status", "removed"), "updated", today())
                d.path.write_text(add_log(text, f"- v{d.version()} ({today()}) — removed: made for {cr.id}, which was {status}: {why.strip()}"), encoding="utf-8")
                removed.append(ref)
        for note_id in cr.meta.get("sources", []):
            note = ids.get(note_id)
            rows = {r["n"] for r in (note.signals() if note and note.type == "intake" else [])
                    if cr.id in r["lands"] and r["status"] in ("drafted", "new", "question")}
            if rows:
                set_signals(note, rows, "rejected" if status == "rejected" else "withdrawn")
                marked.append(f"{note_id} #" + ", #".join(sorted(rows, key=int)))
        text = cr.path.read_text(encoding="utf-8")
        for key, value in (("status", status), ("updated", today())):
            text = set_front(text, key, value)
        cr.path.write_text(add_log(text, f"- {today()} — {status}: {why.strip()}"), encoding="utf-8")
        docs = load(vault)
        close_rows(vault, docs, cr, lambda c: "taken out")
        write_index(vault, docs)
    print(f"{cr.id} is {status}. The live files were never changed; the proposed texts stay in {CHANGES_DIR}/{cr.id}/ as a record.")
    if removed:
        print("removed: " + ", ".join(removed))
    if marked:
        print(f"signals set to {'rejected' if status == 'rejected' else 'withdrawn'}: " + "; ".join(marked))
    built_on = sorted({d.id for d in docs for item in d.meta.get("built_from", []) if item.endswith("@" + cr.id)})
    if built_on:
        print(f"Built from the proposed text, so stale now: {', '.join(built_on)}")


def agreed_version(d):
    """The version of a file that holds its agreed text, when the file has changed since: the approved
    one, else the one in production. '' when the file holds no change to agreed text."""
    now, approved = str(d.version()), d.meta.get("approved_version", "")
    to = approved if approved not in ("", now) else d.meta.get("built_version", "")
    return to if to.isdigit() and int(to) < d.version() and not d.same_text(to) else ""


def give_back(vault, d, old, why):
    """Write the agreed text `old` back into the file as a new version. The file keeps its own
    frontmatter and Changelog; the body and the lists are those of the agreed text."""
    new, to = str(d.version() + 1), old.version()
    was_approved = old.status in ("approved", "done")
    text = add_log(with_body(d.text, body_of(old.text)), f"- v{new} ({today()}) — back to the text of v{to}: {why}")
    for key, value in (("version", new), ("status", "approved" if was_approved else d.status),
                       ("approved_version", new if was_approved else ""), ("restored", f"v{to} as v{new}"),
                       ("updated", today()), *((k, old.meta[k]) for k in LISTS if k in old.meta)):
        text = set_front(text, key, value)
    d.path.write_text(text, encoding="utf-8")
    return Doc(d.path, vault)


def move_sheet_row(vault, cr, d, counted_at, new):
    """The open row of a change written in place becomes the row of the request in the estimate sheet."""
    sheet = vault / ESTIMATES / f"{d.feature}.md"
    if d.type != "use-case" or not sheet.exists():
        return
    lines = sheet.read_text(encoding="utf-8").split("\n")
    for i, line in enumerate(lines):
        cells = line.split("|")  # ['', label, status, added … priced, counted at, complexity, hours, actual, by, outcome, '']
        if re.match(rf"\|\s*{d.id} from v\d+\s*\|", line) and len(cells) >= 17 and not cells[15].strip():
            cells[1] = f" {cr.id} · {d.id} from v{new} "
            for k in (10, 11):  # counted and assessed at the text that is now revision 1 of the proposal
                cells[k] = cells[k].replace(f"v{counted_at}", "r1")
            lines[i] = "|".join(cells)
    sheet.write_text("\n".join(lines), encoding="utf-8")
    write_sheet(vault, load(vault), d.feature)


def change_adopt(vault, docs, cr, targets):
    """A change that was written into an agreed file: move it under the request, and give the file its
    agreed text back."""
    ids = by_id(docs)
    for ref in targets:
        d = ids.get(ref)
        if not d or d.type not in ("use-case", "rule"):
            die(f"{ref}: give the id of a use case or a rule")
        to = agreed_version(d)
        why = ("it holds no change to an agreed version" if not to
               else f"the text of version {to} is not kept ({HISTORY}/{d.id}@{to}.md)" if not kept_copy(vault, d.id, to).exists()
               else f"{cr.id} already holds a proposed text for it" if prop_path(vault, cr.id, ref).exists() else "")
        if why:
            print(f"skipped {ref}: {why}", file=sys.stderr)
            continue
        with locked(vault):
            keep(vault, d)  # the text with the change, as it was
            live = give_back(vault, d, Doc(kept_copy(vault, d.id, to), vault),
                             f"the change since then is not agreed yet and is now proposed by {cr.id}")
            path = open_proposal(vault, cr, live, body_of(d.text), d.meta)
            move_sheet_row(vault, cr, d, d.version(), live.version())
        print(f"{ref}: version {live.version()} holds the text of version {to} again; its change is in "
              f"{path.relative_to(vault).as_posix()}")
    write_index(vault, load(vault))


def change_card(vault, docs, cr):
    """What a request changes, row by row: what a person reads before the client is asked."""
    ids = by_id(docs)
    props = proposed_texts(vault, cr, ids)
    out = [f"{cr.id} {cr.title} — change request, {cr.status}",
           "Sources: " + (", ".join(cr.meta.get("sources", [])) or "none named"), ""]
    for ref, pr in sorted(props.items()):
        live = pr["live"]
        if pr["missing"]:
            out += [f"{ref}: the proposed text is missing", ""]
            continue
        out.append(f"{ref} {live.title} — from version {pr['base_version'] or 'today'}"
                   + (" — the live text has changed since: bigin change " + cr.id + " sync" if pr["behind"] else ""))
        base, new = body_of(pr["base_text"]).split("\n"), body_of(pr["text"]).split("\n")
        shown = 0
        for s, e, lines in hunks(base, new):
            for l in base[s:e]:
                if l.strip():
                    out.append("  - " + l.strip()[:220]); shown += 1
            for l in lines:
                if l.strip():
                    out.append("  + " + l.strip()[:220]); shown += 1
        out += ["  nothing written yet" if not shown else "", ""] if not shown else [""]
    adds = [ids[x] for x in cr.meta.get("adds", []) if x in ids]
    if adds:
        out += ["New files"] + [f"  {d.id} {d.title} [{d.type}, {d.status}] {d.rel}" for d in adds] + [""]
    asks = [q for q in blockers(cr, docs)]
    if asks:
        out += [f"Open questions and proposals ({len(asks)})"] + [f"  - [{q['owner'] or 'no owner'}] {q['text']}" for q in asks] + [""]
    out += estimate_of(vault, docs, cr)
    return out


def estimate_of(vault, docs, cr):
    """The estimate of one request over every feature it touches."""
    ids, out = by_id(docs), ["Estimate"]
    low = likely = high = 0
    cfp = priced = 0
    missing = []
    features = sorted({pr["live"].feature for pr in proposed_texts(vault, cr, ids).values()
                       if pr["live"] and pr["live"].type == "use-case"} | {ids[x].feature for x in cr.meta.get("adds", []) if x in ids})
    for slug in filter(None, features):
        size = feature_size(vault, docs, slug)
        for c in size["changes"]:
            if c.get("request") != cr.id:
                continue
            if c["outcome"]:  # closed: what was counted stays readable, with no hours of today
                out.append(f"  {c['id']} change: {fmt(c['cfp'])} CFP, priced as {fmt(c['priced'])} — {c['outcome']}")
                continue
            if c["cfp"] is None or c["stale"]:
                missing.append(c["id"])
                continue
            cfp, priced = cfp + c["cfp"], priced + (c["priced"] or 0)
            h = c["hours"] or (0, 0, 0)
            low, likely, high = low + h[0], likely + h[1], high + h[2]
            out.append(f"  {c['id']} change: {fmt(c['cfp'])} CFP, priced as {fmt(c['priced'])}"
                       + (f", {c['level']}" if c["level"] else "") + (f" — {h[1]} hours ({h[0]} to {h[2]})" if c["hours"] else ""))
        for r in size["use_cases"]:
            if r["id"] in cr.meta.get("adds", []):
                if not r["cfp"] or r["stale"]:
                    missing.append(r["id"])
                    continue
                h = r["hours"] or (0, 0, 0)
                cfp, priced = cfp + r["cfp"], priced + r["cfp"]
                low, likely, high = low + h[0], likely + h[1], high + h[2]
                out.append(f"  {r['id']} new: {fmt(r['cfp'])} CFP" + (f", {r['complexity']}" if r["complexity"] else "")
                           + (f" — {h[1]} hours ({h[0]} to {h[2]})" if r["hours"] else ""))
    if len(out) == 1 and not missing:
        return ["Estimate: nothing counted yet (/bigin-ba:estimate)"]
    if cr.status not in OPEN_CHANGE:
        return out + ["  The request is closed: the hours it was quoted at are under `## Estimate` on its record."]
    out.append(f"  Total over {len(features)} feature(s): {fmt(cfp)} CFP" + (f", priced as {fmt(round(priced, 2))}" if priced != cfp else "")
               + (f" — about {likely} hours, from {low} to {high}" if likely else " — no hours: no rate is set"))
    if missing:
        out.append(f"  Not counted, or counted before the last edit: {some(sorted(set(missing)))} — the total is not complete")
    return out


def cmd_change(args):
    vault = need_vault(args)
    docs = load(vault)
    if not args.id:
        asked = sorted((d for d in docs if d.type == "change"), key=lambda d: d.id)
        for d in asked:
            props = proposed_texts(vault, d, by_id(docs)) if d.status == "proposed" else {}
            print(f"{d.id}  {d.status:<9} {d.title}" + (f" — waits for {change_waits_for(vault, d, by_id(docs), props)}" if d.status == "proposed" else ""))
        if not asked:
            print("No change request yet.")
        return
    action = args.action or "show"
    if action == "show":
        cr = need_change(docs, args.id, None)
        print("\n".join(change_card(vault, docs, cr)))
    elif action == "open":
        if not args.targets:
            die(f"name the files the request changes: bigin change {args.id} open UC-006 BR-012")
        with locked(vault):
            change_open(vault, docs, need_change(docs, args.id), args.targets)
    elif action == "sync":
        change_sync(vault, docs, need_change(docs, args.id))
    elif action == "approve":
        change_approve(vault, docs, need_change(docs, args.id), args.by or "")
    elif action in ("reject", "withdraw"):
        change_reject(vault, docs, need_change(docs, args.id), args.why or "", "rejected" if action == "reject" else "withdrawn")
    elif action == "adopt":
        if not args.targets:
            die(f"name the files whose change belongs to the request: bigin change {args.id} adopt UC-006 UC-008")
        change_adopt(vault, docs, need_change(docs, args.id), args.targets)
