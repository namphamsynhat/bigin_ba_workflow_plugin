"""Open questions, proposals and assumptions across files: who holds what, and what is asked twice."""

import re

from .vault import DOM_RE, ID_RE, MAX_FEATURE_QUESTIONS, by_id

_held = [None, {}, {}]  # the docs list last indexed, then its questions by file and by the id they name
COMMON = frozenset("""the and for are was were has have had not but with from that this these those what which
who whom when where why how can could may might must shall should will would does did done its their there here
than then also only any all each every some more most other into onto over under about after before between
they them you your our ours use used using need needs want wants one two yes per via still plan right because
allowed allow system user users""".split())


def pending(docs):
    """Questions that are not settled yet: open, or answered but not applied to the text."""
    return [q for d in docs if d.status not in ("removed", "withdrawn", "dropped")
            for q in d.questions() if q["state"] != "closed"]


def blockers(doc, docs):
    """Unsettled questions that stop this file: its own, and those elsewhere that name it in (ref: ...)."""
    if _held[0] is not docs:  # index the vault once, not once per file
        own, named = {}, {}
        for n, q in enumerate(pending(docs)):
            own.setdefault(id(q["doc"]), []).append((n, q))
            if q["doc"].type == "change":
                continue  # a question on a change request holds the request, never the agreed files it names
            for ref in q["refs"]:
                named.setdefault(ref, []).append((n, q))
        _held[:] = docs, own, named
    found = dict(_held[1].get(id(doc), []))
    found.update(_held[2].get(doc.id, []))
    return [found[n] for n in sorted(found)]


def soft(q):
    """A proposal the client has not confirmed yet. It warns; it stops only the stories."""
    return q["confirm"] and q["state"] == "open"


def unconfirmed(doc, docs):
    """(id, question) for each unconfirmed proposal that holds something this epic or story is built from."""
    ids, out = by_id(docs), []
    for item in doc.meta.get("built_from", []):
        src = ids.get(item.split("@")[0])
        out += [(src.id, q) for q in (blockers(src, docs) if src else []) if soft(q)]
    return out


def words(text):
    return frozenset(w for w in re.findall(r"[a-z0-9]+", text.lower()) if len(w) > 2)


def alike(docs):
    """Pairs of questions in different files that ask the same thing."""
    qs = [(q, words(q["text"])) for d in docs for q in d.questions()]
    qs = [(q, w) for q, w in qs if len(w) >= 4]
    # Two questions that share 80% of their words share one of the rarest fifth of each, so only
    # questions that meet under such a word are compared, not every question with every other.
    count = {}
    for _, w in qs:
        for word in w:
            count[word] = count.get(word, 0) + 1
    met, pairs = {}, set()
    for i, (_, w) in enumerate(qs):
        rare = sorted(w, key=lambda word: (count[word], word))[:len(w) - (4 * len(w) + 4) // 5 + 1]
        for word in rare:
            pairs.update((j, i) for j in met.get(word, ()))
            met.setdefault(word, []).append(i)
    out = []
    for i, j in sorted(pairs):
        (a, wa), (b, wb) = qs[i], qs[j]
        if a["doc"] is b["doc"]:
            continue
        if len(wa & wb) / len(wa | wb) >= 0.8:
            out.append((a, b))
    return out


def home(doc):
    """The feature a file's questions count against. A file with no feature counts alone."""
    return doc.id if doc.type == "feature" else (doc.feature or doc.rel)


def may_repeat(docs):
    """Pairs of questions in one feature that may ask for the same decision in other words, and that the
    exact check (alike) does not catch. A reader decides: these are candidates, not findings."""
    groups, exact = {}, {(id(a), id(b)) for a, b in alike(docs)}
    for d in docs:
        if d.type == "intake" or d.status in ("removed", "withdrawn", "dropped"):
            continue
        for q in d.questions():
            if not q["see"]:  # a pointer is already settled as a copy
                groups.setdefault(home(d), []).append((q, words(q["text"]) - COMMON))
    out = []
    for qs in groups.values():
        for i, (a, wa) in enumerate(qs):
            for b, wb in qs[i + 1:]:
                if "open" not in (a["state"], b["state"]) or (id(a), id(b)) in exact or (id(b), id(a)) in exact:
                    continue
                both = wa & wb
                if len(both) >= 3 and len(both) / len(wa | wb) >= 0.4:
                    out.append((a, b))
    return out


def over_budget(docs):
    """{feature: (open questions, of which must-ask)} for each feature that asks more than its budget.
    Must-ask questions are never cut, so a feature is over only by the others."""
    count = {}
    for q in pending(docs):
        if q["state"] == "open" and not q["confirm"] and q["doc"].type != "intake":
            n = count.setdefault(home(q["doc"]), [0, 0])
            n[0] += 1
            n[1] += q["must"]
    return {slug: (n, must) for slug, (n, must) in count.items() if n > max(MAX_FEATURE_QUESTIONS, must)}


def tally(doc, docs):
    """What a person must read in this file: (open questions, proposals, answers to apply, assumptions,
    steps that name no source note at all)."""
    qs = blockers(doc, docs)
    return ([q for q in qs if q["state"] == "open" and not q["confirm"]], [q for q in qs if soft(q)],
            [q for q in qs if q["state"] == "answered"], doc.assumptions(),
            [s for s, src in doc.steps() if not ID_RE.search(DOM_RE.sub("", src))])
