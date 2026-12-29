"""What `bigin check` reports for one file and for the vault: errors that must be fixed, and warnings."""

import re
import sys

from .vault import (
    APPROVABLE, BACKGROUND_RE, BUILT_RE, CITE_RE, DEEP, FACT_REF_RE, LANDS_RE, MAX_CLIENT_QUESTIONS,
    MAX_FEATURE_QUESTIONS, OWNERS, REF_KINDS, REQ, SIGNAL_STATUS, SIGNAL_TYPES, SKIPPED, STATUS,
    STORES, SUMMARY_WORDS, TRUST, by_id, digest_of, some, squash,
)
from .questions import alike, home, over_budget, pending, soft, unconfirmed, words
from .subject import uncompared
from .proposed import change_errors


def replaced(doc, ids):
    """An approved story is never edited: a newer story that names it in delta_of carries the change."""
    return any(d.meta.get("delta_of") == doc.id and d.status != "removed" for d in ids.values())


def check_doc(doc, ids, features):
    """Return (errors, warnings) for one file."""
    err, warn = [], []
    if doc.status not in STATUS[doc.type]:
        err.append(f"status '{doc.status}' is not one of: {', '.join(sorted(STATUS[doc.type]))}")
    numbered = doc.type not in ("feature", "entity")
    for page, n in sorted(set(FACT_REF_RE.findall(doc.clean))) if doc.type != "intake" else []:
        src = ids.get(page)
        if src and src is not doc and n not in {row["n"] for row in src.facts()}:
            err.append(f"names {page} #{n}, but {page} has no fact #{n}")
    if numbered and not doc.path.name.startswith(doc.id + "-"):
        err.append(f"file name must start with its id '{doc.id}-'")
    if not numbered and doc.id != doc.path.stem:
        err.append(f"id '{doc.id}' must equal the file name '{doc.path.stem}'")
    for ref in sorted(doc.refs()):
        if ref not in ids:
            err.append(f"mentions {ref}, which does not exist")
    wanted = doc.meta.get("features", []) if doc.type in ("entity", "domain", "reference") else [doc.feature]
    for slug in filter(None, wanted):
        if slug not in features:
            err.append(f"feature '{slug}' has no page in {REQ}/features/")
    questions = [q for q in doc.questions() if q["state"] != "closed"]
    for q in questions:
        if q["state"] == "open" and q["owner"] not in OWNERS:
            warn.append(f"question without (owner: client|team|dev): {q['text'][:60]}")
        for ref in q["refs"]:
            if ref not in ids:
                err.append(f"question names {ref} in (ref: ...), which does not exist")
    proposed = sum(1 for q in questions if q["state"] == "open" and q["owner"] == "client" and q["confirm"])
    if proposed > MAX_CLIENT_QUESTIONS:
        warn.append(f"{proposed} proposals to confirm (at most {MAX_CLIENT_QUESTIONS}): keep the ones that "
                    "change how people work, and turn the rest into assumptions")
    if doc.status == "approved" and doc.type in APPROVABLE:
        hard = [q for q in questions if not soft(q) or doc.type in ("epic", "story")]
        if hard:
            err.append(f"approved but has {len(hard)} unsettled question(s): set status to draft")
        if str(doc.version()) != doc.meta.get("approved_version", ""):
            err.append("changed after approval (version differs from approved_version): set status to draft")
    built = doc.meta.get("built_version", "")
    if built and not (built.isdigit() and 0 < int(built) <= doc.version()):
        err.append(f"built_version '{built}' is not a version of this file: set it with `bigin built {doc.id}`")
    if doc.type in ("use-case", "story") and len(doc.section("Summary").split()) > SUMMARY_WORDS:
        warn.append(f"summary is {len(doc.section('Summary').split())} words (at most {SUMMARY_WORDS}): "
                    "it is what people read first")
    if uncompared(doc):
        warn.append(f"version {doc.version()} was not read against the rules on the same subject in other features: "
                    f"`bigin near {doc.id}`, read what it lists, then `bigin near {doc.id} --compared`")
    if doc.type in ("use-case", "rule") and doc.status != "removed" and not doc.meta.get("sources"):
        warn.append("no sources: nobody asked for this in the inbox")
    if doc.type == "use-case" and doc.status != "removed":
        alone = [s for s, src in doc.steps() if BACKGROUND_RE.search(src) and not re.search(r"INT-\d|assumed|proposed", src)]
        if alone:
            warn.append(f"step(s) {', '.join(alone)} name only a domain fact or a library document as their source. "
                        "That is knowledge, not a request: name the signal too, or mark the step assumed "
                        "(rules sections 9 and 10)")
    for ref, ver in sorted(set(CITE_RE.findall(doc.clean))) if doc.type not in ("intake", "reference") else []:
        card = ids.get(ref)
        if card and int(ver) > card.version():
            err.append(f"names {ref}@{ver}, but {ref} is at version {card.version()}")
        elif card and card.status == "withdrawn":
            warn.append(f"stale: names {ref}@{ver}, which was withdrawn")
        elif card and int(ver) < card.version():
            warn.append(f"stale: names {ref}@{ver}, but {ref} is now version {card.version()}: read what changed "
                        "in its Revisions, then correct the text and the citation")
    if doc.type == "reference":
        kind, store = doc.meta.get("kind", ""), doc.meta.get("store", "vault")
        if kind and kind not in REF_KINDS:
            err.append(f"kind '{kind}' is not one of: {', '.join(sorted(REF_KINDS))}")
        if store not in STORES:
            err.append(f"store '{store}' is not one of: {', '.join(sorted(STORES))}")
        if not doc.version():
            err.append("version must be a whole number, 1 or more")
        for ver, path, digest in doc.filed():
            if path is None:
                continue
            name = path.relative_to(doc.path.parent).as_posix()
            if not path.is_file():
                err.append(f"lists {name}, which is not there")
            elif DEEP[0] and digest_of(path) != digest:
                err.append(f"{name} was changed after it was filed. A changed document is a new revision: restore "
                           f"the file, then bigin attach {doc.id} <path> --revision \"<label>\"")
        if doc.status == "current":
            warn += [f"{gap}: /bigin-ba:library {doc.id}" for gap in doc.gaps()]
    if doc.type == "domain":
        for row in doc.facts():
            where = f"fact #{row['n']}"
            if row["shifted"]:
                err.append(f"{where}: the row does not have 5 cells. Is there a '|' inside a cell? Write '/' instead")
            elif row["trust"] not in TRUST:
                err.append(f"{where}: trust '{row['trust']}' is not one of: {', '.join(sorted(TRUST))}")
            elif row["trust"] != "memory" and not row["source"]:
                err.append(f"{where}: trust is {row['trust']} but no source is named. Name it, or set trust to memory")
    for item in doc.meta.get("built_from", []):
        if not BUILT_RE.match(item):
            err.append(f"built_from entry '{item}' must look like UC-001@2")
            continue
        ref, ver = item.split("@")
        src = ids.get(ref)
        if not ver.isdigit():
            asked = ids.get(ver)
            if not asked:
                err.append(f"built_from names {ver}, which does not exist")
            elif asked.status in ("rejected", "withdrawn"):
                warn.append(f"stale: built from {item}, and the client turned {ver} down")
            elif asked.status in ("approved", "built"):
                warn.append(f"stale: built from {item}; {ver} is agreed and in {ref} now: name the version of {ref}")
            continue
        if src and src.version() > int(ver) and not src.same_text(ver) and not replaced(doc, ids):
            warn.append(f"stale: built from {item}, but {ref} is now version {src.version()}")
        if src and src.status == "removed" and not replaced(doc, ids):
            warn.append(f"stale: built from {ref}, which was removed")
    if doc.type == "change":
        err += change_errors(doc, ids)
    if doc.meta.get("change") and doc.meta["change"] not in ids:
        err.append(f"change names {doc.meta['change']}, which does not exist")
    if doc.type == "intake":
        source, unquoted = doc.source_text(), []
        for row in doc.signals():
            where = f"signal #{row['n']}"
            if row["shifted"]:
                err.append(f"{where}: the row does not have the columns of the table header. "
                           "Is there a '|' inside a cell? Write '/' instead")
                continue  # its cells are not where they should be: nothing else can be judged
            quoted = re.findall(r'"([^"]+)"', row["quote"].replace("“", '"').replace("”", '"'))
            if source and row["status"] != "withdrawn" and not (quoted and all(
                    squash(part) in source for q in quoted for part in re.split(r"\.\.\.|…", q))):
                unquoted.append(row["n"])
            if row["type"] not in SIGNAL_TYPES:
                err.append(f"{where}: type '{row['type']}' is not valid")
            if row["status"] not in SIGNAL_STATUS:
                err.append(f"{where}: status '{row['status']}' is not valid")
            if row["status"] == "drafted" and not LANDS_RE.search(row["lands"]):
                err.append(f"{where}: status is drafted but 'Lands in' names no UC, BR or UX")
            if row["status"] == "recorded" and not row["lands"]:
                err.append(f"{where}: status is recorded but 'Lands in' does not name the page")
            slug = row["feature"]
            if slug and slug != "?" and slug not in features:
                err.append(f"{where}: feature '{slug}' has no page")
        for name in doc.unread:
            warn.append(f"quotes are not checked against {name}: it is not plain text")
        if unquoted:  # one line per note: a migrated note has thousands of these
            warn.append(f"{len(unquoted)} signal(s) whose quote is not in the source, word for word: #"
                        + ", #".join(unquoted[:10]) + (f" and {len(unquoted) - 10} more" if len(unquoted) > 10 else ""))
    return err, warn


def check_all(docs):
    ids = by_id(docs)
    features = {d.id for d in docs if d.type == "feature"}
    results, seen = {}, {}
    for doc in docs:
        err, warn = check_doc(doc, ids, features)
        if doc.id in seen:
            err.append(f"id {doc.id} is also used by {seen[doc.id]}")
        seen.setdefault(doc.id, doc.rel)
        results[doc.rel] = (err, warn)
    for q in pending(docs):
        for ref in q["refs"] if q["doc"].type != "change" else ():  # a request's questions are about its proposed text
            target = ids.get(ref)
            if target and target is not q["doc"] and target.status == "approved":
                results[target.rel][1].append(f"approved, but a question in {q['doc'].id} is about it: "
                                              f"{q['text'][:60]}")
    for doc in docs:
        if doc.type in ("epic", "story") and doc.status in ("draft", "approved"):
            for ref, q in unconfirmed(doc, docs):
                results[doc.rel][0 if doc.status == "draft" else 1].append(
                    f"built from {ref}, which has a proposal the client has not confirmed. "
                    f"Stories wait for the answer: {q['text'][:60]}")
    # A copy closed with 'A: see X (applied)' is a pointer to X, not an answer and not a second copy.
    def kept_in(q):
        return ids.get(q["see"])

    def rank(q):  # where a question asked twice stays: the feature page first, then the lowest id
        return q["doc"].type != "feature", q["doc"].id

    same, held = {}, set()  # one line per question, however many files repeat it
    for a, b in alike(docs):
        if kept_in(a) or kept_in(b):
            held.update(id(p) for p, q in ((a, b), (b, a)) if kept_in(p) is q["doc"] and not kept_in(q))
            continue
        if "open" not in (a["state"], b["state"]):
            continue
        if a["state"] == b["state"]:
            b, a = sorted((a, b), key=rank)  # both open: only the copy is warned, so two writers agree
        elif a["state"] != "open":
            a, b = b, a
        same.setdefault((a["doc"].rel, a["text"]), []).append(b)
    for (rel, text), others in same.items():
        done = [b for b in others if b["state"] != "open"]
        where = [b["doc"].id for b in sorted(done or others, key=rank)]
        where = sorted(set(where), key=where.index)
        results[rel][1].append(
            f"same question {'is already answered in' if done else 'is also open in'} {some(where, 3)}: keep it "
            f"in {where[0]}, and close this one with 'A: see {where[0]} (applied)': {text[:60]}")
    for doc in docs:
        for q in doc.questions():
            if kept_in(q) and id(q) not in held and len(words(q["text"])) >= 4:
                results[doc.rel][1].append(
                    f"closed with 'see {q['see']}', but {q['see']} does not hold this question, so nobody "
                    f"is asked. Ask it in one file: {q['text'][:60]}")
    for slug, (n, must) in sorted(over_budget(docs).items()):
        page = ids.get(slug) if slug in features else None
        files = [d for d in docs if home(d) == slug and d.type != "intake"]
        target = page or next((d for d in files if d.open_questions()), files[0])
        results[target.rel][1].append(
            f"{n} open questions in {'this feature' if page or target.feature else 'this file'} (at most "
            f"{MAX_FEATURE_QUESTIONS} at one time" + (f"; {must} marked must" if must else "")
            + "): keep the ones marked (must) and the ones that change the most, and turn the rest into "
              "proposals to confirm or assumptions (rules section 5)")
    for rel in SKIPPED:
        results[rel] = (["the frontmatter has no known 'type', so the file is not read. Fix its first lines"], [])
    return results


def print_results(results, stream=sys.stdout, warnings=True):
    errors = 0
    for rel, (err, warn) in results.items():
        for e in err:
            print(f"ERROR {rel}: {e}", file=stream)
        for w in (warn if warnings else []):
            print(f"warn  {rel}: {w}", file=stream)
        errors += len(err)
    return errors
