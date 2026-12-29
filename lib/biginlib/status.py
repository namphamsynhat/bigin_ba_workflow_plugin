"""What is waiting, in workflow order, and the generated INDEX.md."""

from .vault import (
    APPROVABLE, CITE_RE, HANDOFF, INDEX, MAX_FEATURE_QUESTIONS, by_id, config, keep_approved,
    some, split_front, today,
)
from .questions import blockers, over_budget, pending, soft
from .subject import uncompared
from .proposed import proposed_texts
from .estimate import change_cfp, request_rows
from .checks import replaced


def pack_meta(readme):
    try:
        return split_front(readme.read_text(encoding="utf-8"))[0]
    except OSError:
        return {}


def waiting(docs, vault=None):
    """What the vault is waiting for, as (step, lines) in workflow order."""
    ids = by_id(docs)
    live = [d for d in docs if d.status not in ("removed", "withdrawn", "dropped")]
    steps = []

    steps.append(("library — reference documents not ready to read (/bigin-ba:library)",
                  [f"{d.id} {d.title}: {', '.join(d.gaps())}" for d in live if d.type == "reference" and d.gaps()]))

    raw = [f"{d.id} {d.title}" for d in live if d.type == "intake" and d.status == "raw"]
    steps.append(("extract — notes not read yet", raw))

    cfg = config(vault)
    todo_research = []
    if cfg.get("domain_research", "on") != "off":
        pages = [d for d in live if d.type == "domain"]
        covered = {slug for d in pages for slug in d.meta.get("features", [])}
        if not pages:
            if any(d.type == "intake" and d.status == "extracted" for d in live):
                todo_research.append("the project: no domain page yet")
        else:
            todo_research = [f"{d.id}: no domain page names this feature" for d in live
                             if d.type == "feature" and d.status in ("proposed", "active") and d.id not in covered]
    steps.append(("research — domain knowledge not gathered yet (/bigin-ba:research)", todo_research))

    per_feature = {}
    blocked = []
    for d in live:
        if d.type != "intake":
            continue
        for row in d.signals():
            if row["status"] == "new" and row["type"] != "design":
                per_feature.setdefault(row["feature"] or "?", []).append(d.id)
            elif row["status"] in ("question", "conflict"):
                blocked.append(d.id)
    steps.append(("draft — signals not in a use case yet (rows: bigin trace <feature>)",
                  [f"{slug}: {len(rows)} from {some(rows)}"
                   for slug, rows in sorted(per_feature.items())]))
    blocked = [f"signals held by a question or conflict: {blocked.count(i)} in {i}" for i in sorted(set(blocked))]

    todo = pending(live)
    answered = {}
    for q in todo:
        if q["state"] == "answered":
            answered[q["doc"].id] = answered.get(q["doc"].id, 0) + 1
    steps.append(("apply — answers not written into the text yet",
                  [f"{doc_id}: {n} answer(s)" for doc_id, n in sorted(answered.items())]))

    loose = {}
    for d in live:
        if uncompared(d):
            loose.setdefault(d.feature or "?", []).append(d.id)
    steps.append(("compare — rules added or changed, not read yet against the same subject in other features "
                  "(bigin near <id>; /bigin-ba:draft)",
                  [f"{slug}: {len(v)} — {some(v)}" for slug, v in sorted(loose.items())]))

    steps.append(("trim — more open questions than a person can answer (rules section 5)",
                  [f"{slug}: {n} open questions, at most {max(MAX_FEATURE_QUESTIONS, must)}"
                   for slug, (n, must) in sorted(over_budget(live).items())]))

    asks = {}
    for q in todo:
        if q["state"] == "open" and not q["confirm"]:
            asks.setdefault(q["owner"] or "no owner", []).append(q["doc"].id)
    steps.append(("answer — open questions",
                  [f"{owner}: {len(v)} in {some(v)}" for owner, v in sorted(asks.items())]
                  + blocked))

    proposals = {}
    for q in todo:
        if soft(q):
            proposals.setdefault(q["owner"] or "no owner", []).append(q["doc"].id)
    steps.append(("confirm — our proposals, waiting for a yes (work goes on; stories wait)",
                  [f"{owner}: {len(v)} in {some(v)}" for owner, v in sorted(proposals.items())]))

    hard = [q for q in todo if not soft(q)]
    def names(q):  # the files a question holds besides its own; one on a change request holds only the request
        return () if q["doc"].type == "change" else q["refs"]

    held = {q["doc"].id for q in hard} | {ref for q in hard for ref in names(q)}
    waits = {q["doc"].id for q in todo if soft(q)} | {ref for q in todo if soft(q) for ref in names(q)}
    ready = {}
    for d in live:
        if d.type in APPROVABLE and d.status == "draft" and d.id not in held:
            ready.setdefault(d.feature or "?", []).append(d.id)
    steps.append(("approve — drafts with no open question (a person decides)",
                  [f"{slug}: {len(v)} — {some(v)}" for slug, v in sorted(ready.items())]))

    built = {}
    for d in live:
        for item in d.meta.get("built_from", []):
            built.setdefault(item.split("@")[0], set()).add(d.type)
    approved_ucs = [d for d in live if d.type == "use-case" and d.status == "approved"]
    early = [d for d in live if cfg.get("design_from") == "draft" and d.type == "use-case" and d.status == "draft"
             and d.id not in held and any(src for _, src in d.steps())]  # a draft that is ready for review
    steps.append(("design — use cases with no design" if early else "design — approved use cases with no design",
                  [f"{d.id} {d.title} ({d.feature}{'' if d.status == 'approved' else ', draft'})"
                   for d in sorted(approved_ucs + early, key=lambda d: d.id) if "design" not in built.get(d.id, ())]))
    steps.append(("stories — approved use cases with no story",
                  [f"{d.id} {d.title} ({d.feature})" for d in approved_ucs
                   if "story" not in built.get(d.id, ()) and d.id not in waits and d.id not in held]))  # a question that
    # arrived after the approval holds the stories too: the use case may still change

    stale = []
    for d in live:
        for item in d.meta.get("built_from", []):
            ref, _, ver = item.partition("@")
            src = ids.get(ref)
            if (src and ver.isdigit() and ((src.version() > int(ver) and not src.same_text(ver)) or src.status == "removed")
                    and not replaced(d, ids)):
                stale.append(f"{d.id} was built from {item}; {ref} is now "
                             + ("removed" if src.status == "removed" else f"version {src.version()}"))
    for d in live:
        for ref, ver in sorted(set(CITE_RE.findall(d.clean))) if d.type not in ("intake", "reference") else []:
            card = ids.get(ref)
            if card and (card.status == "withdrawn" or card.version() > int(ver)):
                stale.append(f"{d.id} names {ref}@{ver}; {ref} is now "
                             + ("withdrawn" if card.status == "withdrawn" else f"version {card.version()}")
                             + f" (/bigin-ba:library {ref})")
    for readme in sorted((vault / HANDOFF).glob("*/README.md")) if vault else []:
        for item in pack_meta(readme).get("built_from", []):
            ref, _, ver = item.partition("@")
            src = ids.get(ref)
            if src and ver.isdigit() and src.version() > int(ver) and not src.same_text(ver):
                stale.append(f"build pack {readme.parent.name} holds {item}; {ref} is now version "
                             f"{src.version()} (bigin pack {readme.parent.name})")
    for d in live:
        for item in d.meta.get("built_from", []):
            ref, _, ver = item.partition("@")
            asked = ids.get(ver)
            if asked and asked.status != "proposed":
                stale.append(f"{d.id} was built from {item}; {ver} is {asked.status}"
                             + ("" if asked.status in ("rejected", "withdrawn") else f" and in {ref} now"))
    steps.append(("refresh — built on an older version", stale))  # of a use case, or of a library document
    asked, behind = [], []
    for d in live if vault else []:
        if d.type != "change" or d.status != "proposed":
            continue
        props = proposed_texts(vault, d, ids)
        late = [k for k, pr in props.items() if pr["behind"]]
        if late:
            behind.append(f"{d.id}: {some(late)} changed after the proposal was written (bigin change {d.id} sync)")
        asked.append(f"{d.id} {d.title}: changes {len(props)} file(s), adds {len(d.meta.get('adds', []))} — "
                     + change_waits_for(vault, d, ids, props))
    steps.insert(1, ("changes — requests of the client, not agreed yet (bigin change <id>)", asked))
    steps.insert(2, ("rebase — proposed texts behind the live text", behind))
    return steps


def render_index(docs, vault=None):
    out = ["# Index", "",
           f"_Generated by `bigin` on {today()}. Do not edit: it is rewritten on every change._", "",
           "## Waiting", ""]
    steps = waiting(docs, vault)
    if not any(lines for _, lines in steps):
        out.append("Nothing is waiting.")
    for step, lines in steps:
        if lines:
            out.append(f"**{step}**")
            out += [f"- {line}" for line in lines] + [""]
    features = [d for d in docs if d.type == "feature"]
    for feat in sorted(features, key=lambda d: d.id):
        out += ["", f"## {feat.title or feat.id} (`{feat.id}`, {feat.status})", "",
                "| ID | Title | Type | Status | Version | Open questions | Assumptions |", "|---|---|---|---|---|---|---|"]
        own = [d for d in docs if d.feature == feat.id and d.type not in ("feature", "intake")]
        for d in [feat] + sorted(own, key=lambda d: d.id):
            link = f"[{d.id}]({d.rel.replace(' ', '%20')})"
            out.append(f"| {link} | {d.title} | {d.type} | {d.status} | {d.version() or ''} "
                       f"| {len(blockers(d, docs)) or ''} | {len(d.assumptions()) or ''} |")
    pages = [d for d in docs if d.type == "domain"]
    if pages:
        out += ["", "## Domain knowledge", "", "| ID | Title | Features | Facts | Status |", "|---|---|---|---|---|"]
        for d in sorted(pages, key=lambda d: d.id):
            out.append(f"| [{d.id}]({d.rel.replace(' ', '%20')}) | {d.title} | {', '.join(d.meta.get('features', []))} "
                       f"| {len(d.facts()) or ''} | {d.status} |")
    cards = [d for d in docs if d.type == "reference"]
    if cards:
        out += ["", "## Library", "", "| ID | Title | Kind | Revision | Version | Features | Status |", "|---|---|---|---|---|---|---|"]
        for d in sorted(cards, key=lambda d: d.id):
            out.append(f"| [{d.id}]({d.rel.replace(' ', '%20')}) | {d.title} | {d.meta.get('kind', '')} "
                       f"| {d.meta.get('revision', '')} | {d.version() or ''} | {', '.join(d.meta.get('features', []))} | {d.status} |")
    asked = [d for d in docs if d.type == "change"]
    if asked:
        out += ["", "## Change requests", "", "| ID | Title | Status | Changes | Adds | Sources |", "|---|---|---|---|---|---|"]
        for d in sorted(asked, key=lambda d: d.id, reverse=True):
            out.append(f"| [{d.id}]({d.rel.replace(' ', '%20')}) | {d.title} | {d.status} "
                       f"| {', '.join(x.split('@')[0] for x in d.meta.get('changes', []))} | {', '.join(d.meta.get('adds', []))} "
                       f"| {', '.join(d.meta.get('sources', []))} |")
    notes = [d for d in docs if d.type == "intake"]
    out += ["", "## Inbox", "", "| ID | Title | Source | Date | Status | Signals |", "|---|---|---|---|---|---|"]
    for d in sorted(notes, key=lambda d: d.id, reverse=True):
        out.append(f"| [{d.id}]({d.rel}) | {d.title} | {d.meta.get('source', '')} "
                   f"| {d.meta.get('date', '')} | {d.status} | {len(d.signals()) or ''} |")
    return "\n".join(out) + "\n"


def write_index(vault, docs):
    keep_approved(vault, docs)
    (vault / INDEX).write_text(render_index(docs, vault), encoding="utf-8")


def change_waits_for(vault, cr, ids, props):
    """The one thing an open request waits for, in the order the work is done."""
    rows = {c["id"]: c for _, c in request_rows(vault, cr.id) if not c["outcome"]}
    ucs = [k for k, pr in props.items() if pr["live"] and pr["live"].type == "use-case"]
    todo = [k for k in ucs if k not in rows or change_cfp(rows[k]) is None or rows[k]["at"].split(" ")[0] != f"r{props[k]['revision']}"]
    if any(q for q in blockers(cr, list(ids.values())) if not soft(q)):
        return "an open question (/bigin-ba:answer)"
    if any(pr.get("same") for pr in props.values()):
        return "its text: " + some([k for k, pr in props.items() if pr.get("same")]) + " not written yet (/bigin-ba:draft)"
    if todo:
        return f"its estimate: {some(todo)} not counted (/bigin-ba:estimate)"
    if cr.section("Decision"):  # the client's answer is on the record: the next step is a person's
        return (f"action on the client's answer — a yes: a person approves (/bigin-ba:approve {cr.id}); "
                f"a no: close it (bigin change {cr.id} reject)")
    return "the client's answer"
