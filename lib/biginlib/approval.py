"""A person's approval of one file: what stands in its way, how it is recorded, and the review card."""

import re

from .vault import DOM_RE, Doc, HISTORY, ID_RE, RISK_RE, by_id, load, set_front, split_front, today
from .questions import blockers, soft, tally, unconfirmed
from .checks import check_doc
from .status import write_index


def approval_problems(vault, doc, docs):
    """(errors, warnings) that stand between a file and its approval."""
    features = {d.id for d in docs if d.type == "feature"}
    draft = Doc(doc.path, vault)
    draft.status, draft.meta["approved_version"] = "draft", ""
    errors, warnings = check_doc(draft, by_id(docs), features)
    final = doc.type in ("epic", "story")  # the hand-off to the build: nothing unconfirmed goes in
    for q in blockers(doc, docs):
        where = "" if q["doc"] is doc else f" (in {q['doc'].id})"
        if soft(q) and not final:
            warnings.append(f"not confirmed by the client yet{where}: {q['text'][:70]}")
            continue
        what = "open question" if q["state"] == "open" else "answer not applied to the text yet"
        errors.append(f"{what}{where}: {q['text'][:70]}")
    risky = [n for n, _, text in doc.assumptions() if RISK_RE.search(text)]
    if risky:
        warnings.append(f"this approval confirms {len(risky)} assumption(s) that are costly if wrong: {', '.join(risky)}")
    for item in (doc.meta.get("built_from", []) if doc.type == "design" else []):
        src = by_id(docs).get(item.split("@")[0])
        if src and src.status != "approved":
            warnings.append(f"built from {src.id}, which is not approved yet: the design may change with it")
    if final and not doc.meta.get("built_from"):
        errors.append("built_from is empty: name the use cases it was built from")
    for item in (doc.meta.get("built_from", []) if final else []):
        src = by_id(docs).get(item.split("@")[0])
        if src and src.status != "approved":
            errors.append(f"built from {src.id}, which is not approved yet")
    for ref, q in (unconfirmed(doc, docs) if final else []):
        errors.append(f"built from {ref}, which has a proposal the client has not confirmed: {q['text'][:70]}")
    for item in doc.meta.get("built_from", []):
        asked = by_id(docs).get(item.partition("@")[2])
        if asked and asked.status == "proposed":
            (errors if final else warnings).append(f"built from {item}: the client has not agreed {asked.id} yet")
    return errors, warnings


def write_approval(vault, doc, by, text=None, index=True):
    text = text or doc.text
    ver = split_front(text)[0].get("version", "")
    for key, value in (("status", "approved"), ("approved_version", ver), ("approved_by", by), ("updated", today())):
        text = set_front(text, key, value)
    line = f"- v{ver} ({today()}) — approved by {by}"
    if re.search(r"^## Changelog\s*$", text, re.M):
        text = text.rstrip("\n") + "\n" + line + "\n"
    doc.path.write_text(text, encoding="utf-8")
    if index:
        write_index(vault, load(vault))


def card_lines(doc, docs):
    """The review card of one file: what it is, what changed, and only the parts that need a person."""
    asks, proposals, answered, assumed, soft_steps = tally(doc, docs)
    was = doc.meta.get("approved_version", "")
    head = f"{doc.id} {doc.title} — {doc.type}, {doc.status}, version {doc.version()}"
    if was:
        head += f" (version {was} was approved by {doc.meta.get('approved_by', '?')})"
    out = [head, ""]
    built = doc.meta.get("built_version", "")
    if built.isdigit() and not doc.same_text(built):
        out += [f"Version {built} runs in production: this version is a change to it. Its text is kept in "
                f"{HISTORY}/{doc.id}@{built}.md", ""]
    summary = doc.section("Summary")
    if not summary and doc.type == "rule":
        summary = next((l for l in doc.clean.splitlines() if l.strip() and not l.startswith("#")), "")
    out += ["Summary"] + [f"  {l}" for l in (summary or "(none written - read the full text)").splitlines()] + [""]
    if doc.type in ("story", "epic"):
        titles = re.findall(r"^\s*Scenario:\s*(.+)$", doc.clean, re.M)
        if titles:
            out += [f"Acceptance scenarios ({len(titles)})"] + [f"  - {x}" for x in titles] + [""]
    if was.isdigit():
        changes = [l for l in doc.section("Changelog").splitlines()
                   for m in [re.match(r"- v(\d+)\b", l)] if m and int(m.group(1)) > int(was) and "approved by" not in l]
        out += [f"Changed since version {was}"] + [f"  {l}" for l in changes or ["  nothing recorded"]] + [""]

    def ask(q):
        where = "" if q["doc"] is doc else f" (in {q['doc'].id})"
        tag = (q["owner"] or "no owner") + (", must" if q["must"] else "")
        return [f"  - [{tag}] {q['text']}{where}"] + ([f"      options: {q['options']}"] if q["options"] else [])

    if asks:
        out += [f"Open questions ({len(asks)}) - these stop approval"] + [l for q in asks for l in ask(q)] + [""]
    if answered:
        out += [f"Answers not written into the text yet ({len(answered)}) - run /bigin-ba:process"] \
               + [l for q in answered for l in ask(q)] + [""]
    if proposals:
        out += [f"Proposals the client has not confirmed ({len(proposals)})"] + [l for q in proposals for l in ask(q)] + [""]
    risky = [a for a in assumed if RISK_RE.search(a[2])]

    def line(a):
        return f"  - {a[0]} [{a[1] or 'no owner'}] {RISK_RE.sub('', a[2])}"

    if risky:
        out += [f"Assumptions that are costly if wrong ({len(risky)}) - decide each one before you approve"] \
               + [line(a) for a in risky] + [""]
    if len(assumed) > len(risky):
        out += [f"{'Other assumptions' if risky else 'Assumptions'} ({len(assumed) - len(risky)}) - approving confirms them"] \
               + [line(a) for a in assumed if a not in risky] + [""]
    steps = doc.steps()
    if steps:
        partly = [s for s, src in steps if ID_RE.search(DOM_RE.sub("", src)) and re.search(r"assumed|proposed", src)]
        out += [f"Steps: {len(steps)}, not shown here. {len(steps) - len(soft_steps)} name a source note"
                + (f"; of these, {len(partly)} are also shaped by an assumption or a proposal above." if partly else ".")]
        if soft_steps:
            out += [f"Steps with no source at all - read these: {', '.join(soft_steps)}"]
        out += [""]
    if not (asks or answered or proposals or assumed or soft_steps):
        out += ["Nothing in this file is assumed, proposed or open.", ""]
    return out + [f"Full text: {doc.rel}"]
