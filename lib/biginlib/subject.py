"""One subject, one answer: the rules and use cases in every feature that may speak on the same thing."""

import math
import re

from .vault import ID_RE, by_id
from .questions import COMMON

COMPARE_SINCE = "2026-12-25"  # a rule from before `compared:` existed is followed once it changes on or after this day
CHANGE_RE = re.compile(r"^- v(\d+) \((\d{4}-\d{2}-\d{2})\)", re.M)
APART = ("Changelog", "Open questions", "Open Questions", "Discussion")  # not what the file says the system does
NEAR_RULES, NEAR_USE_CASES, NEAR_TWINS = 12, 6, 3
# the words of our own forms, not of the subject: "(owner: client)", "(risk: high)", "— why:", "assumed A1"
FORM_RE = re.compile(r"\((?:owner|risk|ref):[^)]*\)|— (?:why|if wrong):|^#+ .*$|\b(?:assumed|proposed)\b|\(must\)|\(confirm\)", re.I | re.M)


def stems(text):
    """What carries the subject of a text: its words, plurals folded ('bookings' meets 'booking'), and each
    pair of words that stand close together in one sentence ('create two bookings' meets 'create one new
    booking'). A pair is far rarer than its two words, so it says more about the subject."""
    out = set()
    for sentence in re.split(r"[.;:!?|\n]+", ID_RE.sub(" ", text).lower()):
        found = [w[:-1] if len(w) > 3 and w.endswith("s") and not w.endswith("ss") else w
                 for w in re.findall(r"[a-z][a-z0-9]{2,}", sentence)]
        found = [w for w in found if w not in COMMON]
        out.update(found)
        out.update(" ".join(sorted((a, b))) for i, a in enumerate(found) for b in found[i + 1:i + 4] if a != b)
    return frozenset(out)


def says(doc):
    """What a rule or a use case says: its title and its text, without its questions and its history."""
    body = doc.clean
    for name in APART:
        body = re.sub(rf"^## {name}\s*$.*?(?=^## |\Z)", "", body, flags=re.M | re.S)
    return stems(f"{doc.title} {FORM_RE.sub(' ', body)}")


def uncompared(doc):
    """True for a rule that was added or changed and not yet read against the rules on the same subject."""
    if doc.type != "rule" or doc.status == "removed":
        return False
    done = doc.meta.get("compared")
    if done is None:  # written before the plugin kept this: followed from its next change on
        when = dict(CHANGE_RE.findall(doc.section("Changelog"))).get(str(doc.version()), "")
        return when >= COMPARE_SINCE
    return not (done.isdigit() and doc.same_text(done))


def near(target_words, docs, skip=None, linked=()):
    """Rules and use cases, in every feature, that may speak on the same subject as these words.
    Returns (score, doc, words shared) lists for rules and for use cases, the closest first. A word counts
    for more the fewer files use it. A reader decides: these are candidates, not findings."""
    pool = [(d, says(d)) for d in docs if d.type in ("rule", "use-case") and d.status != "removed" and d is not skip]
    count = {}
    for _, w in pool:
        for word in w:
            count[word] = count.get(word, 0) + 1
    total = len(pool) + 1

    def weight(word):
        return math.log(1 + total / (1 + count.get(word, 0))) ** 2

    def size(w):
        return math.sqrt(sum(weight(word) for word in w)) or 1

    mine, out = size(target_words), {"rule": [], "use-case": []}
    for d, w in pool:
        both = target_words & w
        if len(both) < 2:
            continue
        score = sum(weight(word) for word in both) / (mine * size(w))
        if d.id in linked:  # already tied to it by a use case: more likely to be about the same thing
            score *= 1.5
        shown = sorted(both, key=lambda word: (" " not in word, -weight(word), word))  # the pairs first: they say why
        out[d.type].append((score, d, shown))
    return [sorted(out[k], key=lambda x: (-x[0], x[1].id)) for k in ("rule", "use-case")]


def tied(target, docs):
    """{id: the use case that ties it to the target} for each rule applied together with the target."""
    ids, out = by_id(docs), {}
    around = [d for d in docs if d.type == "use-case" and (target.id in d.refs() or d is target)]
    for uc in around:
        for ref in sorted(uc.refs()):
            if ref != target.id and ids.get(ref) is not None and ids[ref].type == "rule":
                out.setdefault(ref, uc.id)
    return out
