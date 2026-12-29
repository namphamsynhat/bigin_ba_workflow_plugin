"""Text of a requirement file as lines: its body, the edits between two texts, and a three-way merge by row."""

import difflib
import re

from .vault import split_front

BANNER = "> **Proposed by {cr} — not agreed by the client.** The agreed text is `{rel}`."
BANNER_RE = re.compile(r"\A\s*> \*\*Proposed by CR-\d+[^\n]*\n+")
LOG_HEAD_RE = re.compile(r"^## Changelog[ \t]*$", re.M)
SUMMARY_RE = re.compile(r"^## Summary[ \t]*\n(.*?)(?=^## |\Z)", re.M | re.S)


def body_of(text):
    """The text between the frontmatter and the Changelog: the part a request proposes to change."""
    body = split_front(text)[1]
    m = LOG_HEAD_RE.search(body)
    return BANNER_RE.sub("", body[:m.start()] if m else body).strip("\n")


def with_body(text, body):
    """`text` with its body replaced: its frontmatter and its Changelog stay."""
    head = text[:len(text) - len(split_front(text)[1])]
    m = LOG_HEAD_RE.search(text, len(head))
    return head + "\n" + body.strip("\n") + "\n" + ("\n" + text[m.start():] if m else "")


def hunks(base, other):
    """The edits that turn `base` into `other`, as (from line, to line, new lines). Rows changed side by
    side are one edit each, so a change to one row is told apart from a change to the row next to it."""
    out = []
    for tag, i1, i2, j1, j2 in difflib.SequenceMatcher(None, base, other, autojunk=False).get_opcodes():
        if tag == "replace" and i2 - i1 == j2 - j1:
            out += [(i1 + k, i1 + k + 1, [other[j1 + k]]) for k in range(i2 - i1) if base[i1 + k] != other[j1 + k]]
        elif tag != "equal":
            out.append((i1, i2, other[j1:j2]))
    return out


def merge_lines(mine, base, theirs):
    """mine + (theirs − base), line by line. A use case is a table: one row is one line, so a change to
    one step never collides with a change to the step next to it. Returns (lines, clashes); a clash is
    (the agreed lines, mine, theirs) where both sides changed the same line, or both added at one place."""
    a, b = hunks(base, mine), hunks(base, theirs)
    out, clashes, at, ia, ib = [], [], 0, 0, 0

    def clash(x, y):
        if x[0] == x[1] and y[0] == y[1]:
            return x[0] == y[0]
        if x[0] == x[1]:
            return y[0] < x[0] < y[1]
        if y[0] == y[1]:
            return x[0] < y[0] < x[1]
        return max(x[0], y[0]) < min(x[1], y[1])

    def side(group, lo, hi):
        got, pos = [], lo
        for s, e, new in group:
            got += base[pos:s] + new
            pos = e
        return got + base[pos:hi]

    while ia < len(a) or ib < len(b):
        ha, hb = a[ia] if ia < len(a) else None, b[ib] if ib < len(b) else None
        if ha and hb and ha == hb:  # both made the same change
            out += base[at:ha[0]] + ha[2]
            at, ia, ib = ha[1], ia + 1, ib + 1
        elif ha and hb and clash(ha, hb):
            lo, hi, ga, gb = min(ha[0], hb[0]), max(ha[1], hb[1]), [ha], [hb]
            ia, ib, grew = ia + 1, ib + 1, True
            while grew:
                grew = False
                if ia < len(a) and a[ia][0] < hi:
                    ga.append(a[ia]); hi = max(hi, a[ia][1]); ia += 1; grew = True
                if ib < len(b) and b[ib][0] < hi:
                    gb.append(b[ib]); hi = max(hi, b[ib][1]); ib += 1; grew = True
            m, th = side(ga, lo, hi), side(gb, lo, hi)
            if m != th:
                clashes.append((base[lo:hi], m, th))
            out += base[at:lo] + m
            at = hi
        elif hb is None or (ha and (ha[0], ha[1]) <= (hb[0], hb[1])):
            out += base[at:ha[0]] + ha[2]
            at, ia = ha[1], ia + 1
        else:
            out += base[at:hb[0]] + hb[2]
            at, ib = hb[1], ib + 1
    return out + base[at:], clashes


def merge_bodies(mine, base, theirs, summary="theirs"):
    """Merge two edits of one body. The summary is prose that every edit rewrites, so it is not
    merged by line: when both sides rewrote it, one side's is taken and the caller is told."""
    cut, notes = {}, []
    for name, text in (("mine", mine), ("base", base), ("theirs", theirs)):
        m = SUMMARY_RE.search(text)
        cut[name] = (text[:m.start(1)] + "@@summary@@\n\n" + text[m.end(1):], m.group(1).strip()) if m else (text, None)
    lines, clashes = merge_lines(*(cut[k][0].split("\n") for k in ("mine", "base", "theirs")))
    sm, sb, st = (cut[k][1] for k in ("mine", "base", "theirs"))
    pick = sm if st == sb or st is None else st if sm == sb or sm is None or sm == st else None
    if pick is None:
        pick = st if summary == "theirs" else sm
        notes.append("both texts rewrote the summary: one was taken, so read it against the steps and write it again")
    text = "\n".join(lines)
    if pick is not None:
        text = text.replace("@@summary@@", pick, 1)
    return text, clashes, notes
