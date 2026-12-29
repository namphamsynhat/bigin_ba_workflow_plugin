"""The build pack: the approved use cases of a feature as files a coding agent can read."""

import re
import shutil
from pathlib import Path

from .vault import (
    BRIEF, COMMENT_RE, HANDOFF, LIBRARY_ID_RE, REQ, RISK_RE, by_id, die,
    load, need_vault, split_front, today,
)
from .questions import blockers, soft
from .status import write_index


def cut(body, *names):
    """The body without the named '## ' sections."""
    for name in names:
        body = re.sub(rf"^## {name}\s*$.*?(?=^## |\Z)", "", body, flags=re.M | re.S)
    return re.sub(r"\n{3,}", "\n\n", body).strip() + "\n"


def cmd_pack(args):
    """Write the build pack of one feature: its approved use cases, as files a coding agent can read.
    Only copies text that is already in the vault; acceptance.md is written by the handoff skill."""
    vault = need_vault(args)
    docs = load(vault)
    ids, slug = by_id(docs), args.feature
    feature = ids.get(slug)
    if not feature or feature.type != "feature":
        die(f"{slug}: no feature with that slug")
    target = args.to and Path(args.to).expanduser().resolve() / slug
    if target and (vault in target.parents or target == vault):
        die("--to must be a folder outside the vault")
    ucs, left = [], []
    for d in sorted((d for d in docs if d.type == "use-case" and d.feature == slug), key=lambda d: d.id):
        hard = [q for q in blockers(d, docs) if not soft(q)]
        if d.status == "removed":
            continue
        if d.status != "approved":
            left.append(f"{d.id} {d.title} — not approved yet")
        elif hard:
            left.append(f"{d.id} {d.title} — held by an open question: {hard[0]['text'][:80]}")
        else:
            ucs.append(d)
    for cr in (d for d in docs if d.type == "change" and d.status == "proposed"):
        hit = [x.partition("@")[0] for x in cr.meta.get("changes", []) if x.partition("@")[0] in {u.id for u in ucs}]
        if hit:
            left.append(f"{cr.id} {cr.title} — a change request on {', '.join(hit)} that the client has not agreed yet: "
                        "it is not in this pack, do not build it")
    if not ucs:
        die(f"{slug}: no approved use case to hand over" + "".join(f"\n  {x}" for x in left), 1)
    wanted = {r for d in ucs for r in d.meta.get("rules", [])}
    rules = sorted((d for d in docs if d.type == "rule" and d.status != "removed"
                    and d.id in wanted), key=lambda d: d.id)
    entities = [d for d in docs if d.type == "entity" and slug in d.meta.get("features", [])]
    designs = [d for d in docs if d.type == "design" and d.feature == slug and d.status != "removed"]
    out = vault / HANDOFF / slug
    out.mkdir(parents=True, exist_ok=True)
    files = {}

    def note(d):
        return "" if d.status == "approved" else f"> Status: {d.status} — a person has not approved this yet.\n\n"

    files["brief.md"] = ("what the feature is, who uses it, what is in and out of scope",
                         cut(feature.clean, "Open questions", "Changelog"))
    files["use-cases.md"] = ("each use case step by step, then the full text of every rule",
                             "\n---\n\n".join(cut(d.clean, "Open questions", "Changelog") for d in ucs)
                             + "\n---\n\n# Rules in full\n\n"
                             + "\n".join(note(d) + re.sub(r"^# ", "## ", cut(d.clean, "Open questions", "Changelog"), flags=re.M)
                                         for d in rules))
    if entities:
        files["data.md"] = ("the business objects and their fields",
                            "\n---\n\n".join(cut(d.clean, "Open questions", "Changelog") for d in entities))
    pages = sorted((d for d in docs if d.type == "domain" and d.status != "removed"
                    and slug in d.meta.get("features", [])), key=lambda d: d.id)
    brief = vault / REQ / BRIEF
    brief = COMMENT_RE.sub("", split_front(brief.read_text(encoding="utf-8"))[1]).strip() if brief.is_file() else ""
    if pages:
        files["domain.md"] = ("what is known about the business field: its people, rules and terms. "
                              "Background, not a requirement",
                              (brief + "\n\n---\n\n" if brief else "")
                              + "\n---\n\n".join(cut(d.clean, "Changelog") for d in pages))
    if designs:
        files["screens.md"] = ("the screens and flows of the design",
                               "\n---\n\n".join(note(d) + cut(d.clean, "Open questions", "Changelog") for d in designs))
    named = {r for d in ucs + rules + entities + designs + pages for r in LIBRARY_ID_RE.findall(d.clean)}
    cards = sorted((d for d in docs if d.type == "reference" and d.status == "current"
                    and (d.id in named or slug in d.meta.get("features", []))), key=lambda d: d.id)
    parts = []
    for d in cards:
        copied = []
        if d.meta.get("kind") == "client":  # the client's own template or form: the builder needs the file itself
            for ver, path, _ in d.filed():
                if ver == d.version() and path and path.is_file():
                    (out / "references" / d.id).mkdir(parents=True, exist_ok=True)
                    shutil.copyfile(path, out / "references" / d.id / path.name)
                    copied.append(f"`references/{d.id}/{path.name}`")
        parts.append(cut(d.clean, "Files", "Not read", "Changelog").rstrip("\n") + "\n\n"
                     + ("In this pack: " + ", ".join(copied) + ".\n" if copied else
                        "The file is not in this pack. Ask the business analyst for the part you need.\n"))
    if cards:
        files["references.md"] = ("the documents the requirements name: the client's templates, manuals, "
                                  "standards. What each is, its version, and where each part is",
                                  "\n---\n\n".join(parts))
    used = ucs + rules + designs
    lines = ["# Open items", "",
             "The build may go on. These parts may still change: build them so they are easy to change.", "",
             "## Proposals the client has not confirmed", ""]
    seen = []
    for d in used:
        for q in blockers(d, docs):
            if soft(q) and q not in seen:
                seen.append(q)
                held = ", ".join(sorted({q["doc"].id, *q["refs"]} & {x.id for x in used})) or q["doc"].id
                lines.append(f"- {q['text']} ({held})")
    lines += ([] if seen else ["None."]) + ["", "## Assumptions", ""]
    count = 0
    for d in used:
        for number, owner, text in d.assumptions():
            count += 1
            lines.append(f"- {d.id} {number} [{owner or 'no owner'}]: {RISK_RE.sub('', text)}"
                         + (" (costly if wrong)" if RISK_RE.search(text) else ""))
    lines += ([] if count else ["None."]) + ["", "## Not in this pack", ""] + [f"- {x}" for x in left or ["Nothing was left out."]]
    files["open-items.md"] = ("proposals not confirmed, assumptions, and what was left out", "\n".join(lines) + "\n")
    for d in designs:
        proto = vault / d.meta.get("prototype", "") if d.meta.get("prototype") else None
        if proto and proto.is_file():
            shutil.copyfile(proto, out / "prototype.html")
    for name, (_, text) in files.items():
        (out / name).write_text(text, encoding="utf-8")
    listing = [f"| `{name}` | {what} |" for name, (what, _) in files.items()]
    listing.append("| `acceptance.md` | one testable scenario per rule and per error path "
                   + ("|" if (out / "acceptance.md").exists() else "— **not written yet**: run /bigin-ba:handoff |"))
    if (out / "prototype.html").exists():
        listing.append("| `prototype.html` | the clickable prototype: the reference for the screens |")
    built = [f"{d.id}@{d.version()}" for d in used]
    readme = ["---", "type: handoff", f"feature: {slug}", f"generated: {today()}",
              "built_from: [" + ", ".join(built) + "]", "---", "",
              f"# Build pack: {feature.title or slug}", "",
              "Generated from the requirements vault. **Do not edit these files**: they are written again",
              "when a requirement changes. Send questions and feedback to the business analyst.", "",
              "| File | Holds |", "|------|-------|", *listing, "",
              "## For the builder", "",
              "- Read `brief.md` first, then `use-cases.md`. Plan and slice the work yourself.",
              "- Every scenario in `acceptance.md` becomes a test. Name the test after its scenario.",
              "- Keep the ids (`UC-001 S2`, `BR-003`) in test names and commit messages.",
              "- `open-items.md` lists what may still change. Do not treat those parts as final.",
              "- If the pack does not answer something, stop and ask. Do not guess.", ""]
    (out / "README.md").write_text("\n".join(readme), encoding="utf-8")
    write_index(vault, docs)
    print(f"build pack: {out.relative_to(vault).as_posix()}/ — {len(ucs)} use case(s), {len(rules)} rule(s), "
          f"{len(seen)} proposal(s) not confirmed, {count} assumption(s)")
    for x in left:
        print(f"left out: {x}")
    if not (out / "acceptance.md").exists():
        print("acceptance.md is not written yet")
    if args.to:
        shutil.copytree(out, target, dirs_exist_ok=True)
        print(f"copied to {target}")
