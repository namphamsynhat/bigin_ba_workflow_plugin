"""The estimate sheet: counts per use case, changes per request, rates, hours, and the sheet file itself."""

import os
import re
from pathlib import Path

from .vault import OPEN_CHANGE, PLUGIN_ROOT, STEP_RE, by_id, some, split_front, today
from .questions import tally
from .proposed import proposed_texts

ESTIMATES = "06-estimates"
MIN_HISTORY = 5  # finished use cases with hours needed before the vault's own rate is used
KEPT = ("cfp", "at", "actual", "by")  # sheet cells the script never recounts: kept on refresh
SHEET_ROW_RE = re.compile(r"^\|\s*(UC-\d{3,})\b[^|\n]*((?:\|[^|\n]*){9,10})\|[ \t]*$", re.M)  # 9: a sheet from before 2.3.0
CHANGES = "## Changes to built use cases"
CHANGE_ROW_RE = re.compile(r"^\|\s*(?:(CR-\d{3,}) · )?(UC-\d{3,}) from v(\d*)\s*((?:\|[^|\n]*){11}(?:(?:\|[^|\n]*){3})?)\|[ \t]*$", re.M)
CHANGE_KEPT = {"added": 1, "changed": 2, "small": 3, "removed": 4, "elsewhere": 5, "at": 8, "complexity": 9,
               "actual": 11, "by": 12, "outcome": 13}
CHANGE_KEPT_OLD = {"added": 1, "changed": 2, "removed": 3, "at": 5, "complexity": 6, "actual": 8, "by": 9, "outcome": 10}  # 2.8.0
LOG = "## Estimate history"  # one line per use case and counted version: the count, the gap to the count before, and why
LOG_ROW_RE = re.compile(r"^\|\s*(\d{4}-\d{2}-\d{2})\s*\|\s*(UC-\d{3,})\s*((?:\|[^|\n]*){8})\|[ \t]*$", re.M)
LOG_CELLS = ("version", "cfp", "difference", "added", "changed", "removed", "hours", "what")
ASSESSED = "## Technical assessment"
MEASURED = "## Measurements"
LEVELS = ("low", "medium", "high", "very-high")  # how hard a use case is to build in this code (skills/solution/scoring.md)
RATE_FILE = Path(os.environ.get("BIGIN_ESTIMATE") or PLUGIN_ROOT / "reference" / "estimate.md")


def size_of(doc, docs):
    """Counts of one use case at any status: what there is to build, and what may still change."""
    rows = [m.group(1) for m in STEP_RE.finditer(doc.clean) if not re.search(r"\|\s*Dropped\b", m.group(0))]
    flows = set(re.findall(r"^### ([AE]\d+)\b", doc.clean, re.M)) | {r.split(".")[0] for r in rows if "." in r}
    asks, proposals, answered, assumed, _ = tally(doc, docs)
    approved = doc.status == "approved"
    return {"id": doc.id, "title": doc.title, "status": doc.status, "version": doc.version(),
            "steps": len(rows), "flows": 1 + len(flows) if rows else len(flows),
            "rules": len({r for r in doc.refs() if r.startswith("BR-")}),
            "questions": len(asks) + len(answered), "proposals": len(proposals),
            "assumptions": 0 if approved else len(assumed)}  # approving confirmed them


def may_change(s):
    parts = [f"{s[k]} {name}" for k, name in (("questions", "question(s)"), ("proposals", "proposal(s)"),
                                              ("assumptions", "assumption(s)")) if s[k]]
    return ", ".join(parts)


def number(text):
    m = re.search(r"\d+(?:\.\d+)?", text or "")
    return float(m.group(0)) if m else None


def read_sheet(path):
    """(kept cells by use case id, the changes to built use cases in their order, the text from
    '## Technical assessment' on) of an estimate sheet."""
    try:
        text = path.read_text(encoding="utf-8")
    except OSError:
        return {}, [], ""
    starts = [at for at in (text.find(f"\n{ASSESSED}"), text.find(f"\n{MEASURED}")) if at != -1]
    head = text[:min(starts)] if starts else text
    at = head.find(f"\n{CHANGES}")
    kept = {}
    for m in SHEET_ROW_RE.finditer(head if at == -1 else head[:at]):
        cells = [c.strip() for c in m.group(2).split("|")[1:]]
        kept[m.group(1)] = dict(zip(KEPT, cells[-4:]), complexity=cells[-5] if len(cells) == 10 else "")
    changes = []
    for m in CHANGE_ROW_RE.finditer("" if at == -1 else head[at:]):
        cells = [c.strip() for c in m.group(4).split("|")[1:]]
        where = CHANGE_KEPT if len(cells) == 14 else CHANGE_KEPT_OLD
        changes.append({"id": m.group(2), "from": m.group(3), "request": m.group(1) or "",  # request: the change it proposes; none: written in place
                        **dict.fromkeys(CHANGE_KEPT, ""), **{k: cells[i] for k, i in where.items()}})
    return kept, changes, text[min(starts) + 1:] if starts else ""


def read_log(path):
    """The estimate history of a sheet, oldest line first."""
    try:
        text = path.read_text(encoding="utf-8")
    except OSError:
        return []
    at = text.find(f"\n{LOG}")
    if at == -1:
        return []
    ends = [x for x in (text.find(f"\n{ASSESSED}", at), text.find(f"\n{MEASURED}", at)) if x != -1]
    return [dict(zip(LOG_CELLS, (c.strip() for c in m.group(3).split("|")[1:])), date=m.group(1), id=m.group(2))
            for m in LOG_ROW_RE.finditer(text[at:min(ends)] if ends else text[at:])]


def signed(n):
    return ("+" if n > 0 else "") + fmt(n)


def log_count(log, doc, size, counted=None):
    """Write the line of this use case at its current version into the estimate history: the count, the gap
    to the count before, the data movements behind the gap when they were counted, and the Changelog
    lines in between. One line per version: a second count of the same version corrects its line."""
    row = next((r for r in size["use_cases"] if r["id"] == doc.id), None)
    if not row or row["cfp"] is None or row["stale"]:
        return
    ver, mine = f"v{doc.version()}", [e for e in log if e["id"] == doc.id]
    entry = mine.pop() if mine and mine[-1]["version"] == ver else None
    before = mine[-1] if mine else None
    if not entry:
        entry = {"id": doc.id, "version": ver, **dict.fromkeys(("added", "changed", "removed"), "")}
        log.append(entry)
    entry.update(counted or {})
    was = number(before["cfp"]) if before else None
    change = next((c for c in size["changes"] if c["id"] == doc.id and c["open"] and not c.get("request")), None)
    hours = change["hours"] if change else row["hours"]
    since = int(number(before["version"]) or 0) if before else 0
    lines = [f"v{m.group(1)}: {m.group(2).strip()}" for l in doc.section("Changelog").splitlines()
             for m in [re.match(r"- v(\d+)\b[^—]*—\s*(.+)$", l)]
             if m and since < int(m.group(1)) <= doc.version() and not m.group(2).startswith("approved by")]
    entry.update(date=today(), cfp=fmt(row["cfp"]),
                 difference="first count" if was is None else signed(row["cfp"] - was),
                 hours=("change: " if change else "") + f"{hours[1]} ({hours[0]} to {hours[2]})" if hours else "",
                 what=("first count" if not before else "; ".join(lines) or "nothing in the Changelog").replace("|", "/"))


def log_lines(log):
    if not log:
        return []
    return ["", LOG, "",
            "_One line each time a use case is counted at a new version: the count, the gap to the count before, the",
            "data movements behind the gap, and what changed in the use case. Hours are those of the day of the count._", "",
            "| Date | Use case | Version | CFP | Difference | Added | Changed | Removed | Hours | What changed |",
            "|---|---|---|---|---|---|---|---|---|---|",
            *(f"| {e['date']} | {e['id']} | " + " | ".join(e[k] for k in LOG_CELLS) + " |" for e in log)]


def change_cfp(change):
    """The size of a change: its added, changed and removed data movements. None when none is recorded yet."""
    parts = [number(change[k]) for k in ("added", "changed", "removed")]
    return None if all(x is None for x in parts) else sum(x or 0 for x in parts)


def small_weight():
    """What a small change to one data movement counts, next to 1 for a full one. small_change_weight
    in the settings; not set → 1, so a small change is priced like any other."""
    given = numbers(settings().get("small_change_weight", []))
    return min(given[0], 1) if given else 1


def priced_cfp(change):
    """The size of a change that the hours are taken from. The count stays the COSMIC count; here a
    small change to a movement weighs less, and a movement whose work is counted in another use
    case of the same request weighs nothing: it is built once."""
    cfp = change_cfp(change)
    if cfp is None:
        return None
    elsewhere = min(number(change.get("elsewhere")) or 0, cfp)
    small = min(number(change.get("small")) or 0, number(change["changed"]) or 0, cfp - elsewhere)
    return round(cfp - elsewhere - small * (1 - small_weight()), 2)


def complexity_of(cell):
    """(level, the version it was assessed at) of a Complexity cell such as 'high v3 (stale)'."""
    parts = (cell or "").split()
    return (parts[0], parts[1] if len(parts) > 1 else "") if parts and parts[0] in LEVELS else ("", "")


def settings():
    try:  # one file for every project: it is in the plugin, not in the vault
        return split_front(RATE_FILE.read_text(encoding="utf-8"))[0]
    except OSError:
        return {}


def numbers(value):
    return [x for x in (number(v) for v in (value if isinstance(value, list) else [value])) if x]


def factors():
    """What each complexity level multiplies the size by. No full setting → every level counts as 1."""
    given = numbers(settings().get("complexity_factors", []))
    return dict(zip(LEVELS, given)) if len(given) == len(LEVELS) else {}


def history(vault):
    """Hours per CFP of every use case in the vault that has both a size and its actual hours."""
    out, factor = [], factors()
    for path in sorted((vault / ESTIMATES).glob("*.md")):
        for cells in read_sheet(path)[0].values():
            cfp, hours = number(cells["cfp"]), number(cells["actual"])
            if cfp and hours:  # the rate is for size after complexity, so a hard use case does not raise it
                out.append(hours / (cfp * factor.get(complexity_of(cells.get("complexity"))[0] or "medium", 1)))
    return out


def rate(vault):
    """(low, likely, high) hours per CFP and where it comes from, or (None, why not)."""
    past = history(vault)
    if len(past) >= MIN_HISTORY:
        return (min(past), sum(past) / len(past), max(past)), f"this vault's {len(past)} finished use cases"
    given = sorted(numbers(settings().get("hours_per_cfp", [])))
    if given:
        return (given[0], sum(given) / len(given), given[-1]), "hours_per_cfp in the plugin's reference/estimate.md"
    return None, (f"no hours: {len(past)} of {MIN_HISTORY} finished use cases have a size and actual hours, "
                  "and hours_per_cfp is not set in the plugin's reference/estimate.md")


def fixed_hours():
    """(low, likely, high) hours every change costs whatever its size: reading the code, the regression
    test, the release. hours_per_change in the settings; nothing set → no fixed part."""
    given = sorted(numbers(settings().get("hours_per_change", [])))
    return (given[0], sum(given) / len(given), given[-1]) if given else (0, 0, 0)


def change_rate(vault):
    """(low, likely, high) hours per changed CFP and where it comes from, or (None, why not).
    A change to built code has its own rate: it is not the rate of new work."""
    factor, fixed, past = factors(), fixed_hours()[1], []
    for path in sorted((vault / ESTIMATES).glob("*.md")):
        for c in read_sheet(path)[1]:
            cfp, hours = priced_cfp(c), number(c["actual"])
            if cfp and hours:
                past.append(max(hours - fixed, 0) / (cfp * factor.get(complexity_of(c["complexity"])[0] or "medium", 1)))
    if len(past) >= MIN_HISTORY:
        return (min(past), sum(past) / len(past), max(past)), f"this vault's {len(past)} finished changes"
    given = sorted(numbers(settings().get("hours_per_cfp_change", [])))
    if given:
        return (given[0], sum(given) / len(given), given[-1]), "hours_per_cfp_change in the plugin's reference/estimate.md"
    per_cfp, source = rate(vault)
    if per_cfp:
        return per_cfp, (f"the rate of new work ({source}), because {len(past)} of {MIN_HISTORY} finished changes have hours "
                         "and hours_per_cfp_change is not set. A change to built code usually costs more per point")
    return None, source


def feature_size(vault, docs, slug, kept=None, changes=None, log=None):
    """Everything `bigin size <feature>` reports, as one dict."""
    live = [d for d in docs if d.status not in ("removed", "withdrawn", "dropped")]
    if kept is None:
        kept, changes, _ = read_sheet(vault / ESTIMATES / f"{slug}.md")
    if log is None:
        log = read_log(vault / ESTIMATES / f"{slug}.md")
    changes = [dict(c) for c in changes or []]
    rows, factor, changing, asked, ids = [], factors(), {}, {}, by_id(docs)
    for cr in (d for d in docs if d.type == "change" and d.status in OPEN_CHANGE):  # the changes that requests propose
        for ref, pr in proposed_texts(vault, cr, ids).items():
            if pr["live"] and pr["live"].type == "use-case" and pr["live"].feature == slug and not pr["missing"]:
                asked[(ref, cr.id)] = (cr, pr)
                if not any(c["id"] == ref and c.get("request") == cr.id and not c["outcome"] for c in changes):
                    changes.append({"id": ref, "from": pr["base_version"], "request": cr.id, **dict.fromkeys(CHANGE_KEPT, "")})
    for d in sorted((d for d in live if d.type == "use-case" and d.feature == slug), key=lambda d: d.id):
        row = size_of(d, docs)
        cells = kept.get(d.id, {})
        level, assessed_at = complexity_of(cells.get("complexity"))
        built = d.meta.get("built_version", "")
        # built: it runs in production as it is. change: it runs in production, and this text changes it
        state = ("built" if d.same_text(built) else "change") if built.isdigit() else ""
        row.update(cfp=number(cells.get("cfp")), at=(cells.get("at") or "").split(" ")[0], actual=number(cells.get("actual")),
                   by=cells.get("by", ""), complexity=level, assessed_at=assessed_at, factor=factor.get(level or "medium", 1),
                   state=state, built=built)
        row["stale"] = bool(row["cfp"] and not d.same_text(row["at"][1:]))
        row["assess_again"] = bool(level and state != "change" and not d.same_text(assessed_at[1:]))
        rows.append(row)
        if state == "change" and not any(k[0] == d.id and v[0].status == "approved" for k, v in asked.items()):
            # an agreed request that is not built yet has its own row: its change is not counted a second time
            if not any(c["id"] == d.id and not c["outcome"] and not c.get("request") for c in changes):
                changes.append({"id": d.id, "from": built, "request": "", **dict.fromkeys(CHANGE_KEPT, "")})
            changing[d.id] = d
    per_change, change_source = change_rate(vault)
    fixed = fixed_hours()
    for c in changes:
        c.setdefault("request", "")
        req = None if c["outcome"] else asked.get((c["id"], c["request"]))
        d = None if c["outcome"] else (req[1]["live"] if req else None if c["request"] else changing.get(c["id"]))  # None: closed
        level, assessed_at = complexity_of(c["complexity"])
        cfp, c["at"] = change_cfp(c), c["at"].split(" ")[0]
        c.update(cfp=cfp, priced=priced_cfp(c), level=level, assessed_at=assessed_at, factor=factor.get(level or "medium", 1), open=bool(d),
                 status=f"{d.status} v{d.version()}" if d else "", title=d.title if d else "",
                 stale=bool(d and cfp is not None and not d.same_text(c["at"][1:])),
                 assess_again=bool(d and level and not d.same_text(assessed_at[1:])),
                 agreed=bool(d and d.status == "approved"),
                 unmarked=bool(d and cfp and not c["small"] and not c["elsewhere"]))  # counted before 2.9.0: priced in full
        if req:  # counted at a revision of the proposed text, and agreed when the request is
            mark = f"r{req[1]['revision']}"
            c.update(status=f"{req[0].status}, {mark}", stale=cfp is not None and c["at"] != mark,
                     assess_again=bool(level and assessed_at != mark), agreed=req[0].status == "approved")
        c["hours"] = ([round(c["priced"] * c["factor"] * r + f) for r, f in zip(per_change, fixed)]
                      if d and cfp and per_change else None)  # nothing left to price → the fixed part: it is still tested and released
    own = [d for d in live if d.feature == slug or slug in d.meta.get("features", [])]
    stories = [d for d in own if d.type == "story"]
    counts = {
        "rules": sum(d.type == "rule" for d in own),
        "entities": sum(d.type == "entity" for d in own),
        "fields": sum(len(re.findall(r"^\|(?!\s*(?:Field|-+)\s*\|)[^|\n]+\|", d.section("Fields"), re.M))
                      for d in own if d.type == "entity"),
        "screens": sum(len(re.findall(r"^### ", d.section("Screen details"), re.M)) for d in own if d.type == "design"),
        "stories": len(stories),
        "scenarios": sum(len(re.findall(r"^\s*Scenario:", d.clean, re.M)) for d in stories),
    }
    per_cfp, source = rate(vault)
    for r in rows:  # to build as a whole: what runs in production has no hours, and a change has its own
        r["hours"] = [round(r["cfp"] * r["factor"] * x) for x in per_cfp] if per_cfp and r["cfp"] and not r["state"] else None
    groups = {}
    whole = [r for r in rows if not r["state"]]  # to build as a whole: not in production yet
    for name, part in (("approved", [r for r in whole if r["status"] == "approved"]),
                       ("not approved", [r for r in whole if r["status"] != "approved"])):
        cfp = sum(r["cfp"] or 0 for r in part)
        adjusted = round(sum((r["cfp"] or 0) * r["factor"] for r in part), 1)  # size after complexity
        groups[name] = {"use_cases": len(part), "steps": sum(r["steps"] for r in part),
                        "flows": sum(r["flows"] for r in part), "cfp": cfp, "adjusted_cfp": adjusted,
                        "not_measured": [r["id"] for r in part if not r["cfp"]],
                        "not_assessed": [r["id"] for r in part if not r["complexity"]],
                        "hours": [round(adjusted * x) for x in per_cfp] if per_cfp and cfp else None}
    in_production = [r for r in rows if r["state"] == "built"]
    return {"feature": slug, "use_cases": rows, "totals": groups, "counts": counts,
            "built": {"use_cases": len(in_production), "cfp": sum(r["cfp"] or 0 for r in in_production)},
            "changes": changes, "history": log,
            "rate": [round(x, 2) for x in per_cfp] if per_cfp else None, "rate_from": source,
            "change_rate": [round(x, 2) for x in per_change] if per_change else None, "change_rate_from": change_source,
            "hours_per_change": [round(x, 2) for x in fixed] if any(fixed) else None,
            "complexity_factors": factor or None}


def fmt(n):
    return "" if n is None else (str(int(n)) if float(n).is_integer() else str(n))


def size_lines(size):
    """The report of `bigin size`: the table, the totals in two parts, and the hours when a rate exists."""
    out = ["| Use case | Status | Steps | Flows | Rules | May still change | Complexity | CFP | Measured at | Actual hours | Built by |",
           "|---|---|---|---|---|---|---|---|---|---|---|"]
    for r in size["use_cases"]:
        at = r["at"] + (" (stale)" if r["stale"] else "")
        level = f"{r['complexity']} {r['assessed_at']}".strip() + (" (stale)" if r["assess_again"] else "")
        state = {"built": " · built", "change": f" · changes v{r['built']}"}.get(r["state"], "")
        out.append(f"| {r['id']} {r['title']} | {r['status']} v{r['version']}{state} | {r['steps']} | {r['flows']} "
                   f"| {r['rules']} | {may_change(r)} | {level} | {fmt(r['cfp'])} | {at} | {fmt(r['actual'])} | {r['by']} |")
    changes = size["changes"]
    if changes:
        out += ["", CHANGES, "",
                "_A use case that runs in production is not built again. Only its change is sized: the data movements",
                "added, changed and removed. The CFP column above is the size of the whole use case after the change.",
                "`Of which small` are changed movements where one thing changes. `Counted elsewhere` are movements whose work",
                "is counted once in another row - another process, or another use case of the same request - or that the",
                "code already does. `Priced as` is",
                "the size the hours are taken from._", "",
                "| Change | Status | Added | Changed | Of which small | Removed | Counted elsewhere | Change CFP | Priced as "
                "| Counted at | Complexity | Hours | Actual hours | Built by | Outcome |",
                "|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|"]
        for c in changes:
            at = c["at"] + (" (stale)" if c["stale"] else "")
            level = f"{c['level']} {c['assessed_at']}".strip() + (" (stale)" if c["assess_again"] else "")
            hours = f"{c['hours'][1]} ({c['hours'][0]} to {c['hours'][2]})" if c["hours"] else ""
            out.append(f"| {c['request'] + ' · ' if c.get('request') else ''}{c['id']} from v{c['from']} | {c['status']} | {c['added']} | {c['changed']} | {c['small']} "
                       f"| {c['removed']} | {c['elsewhere']} | {fmt(c['cfp'])} | {fmt(c['priced'])} | {at} | {level} | {hours} | {c['actual']} | {c['by']} | {c['outcome']} |")
    out += ["", "## Totals", ""]
    for name, g in size["totals"].items():
        if not g["use_cases"]:
            continue
        line = f"- **{name.capitalize()}:** {g['use_cases']} use case(s), {g['steps']} steps, {g['flows']} flows"
        if g["cfp"]:
            line += f", {fmt(g['cfp'])} CFP"
            if g["adjusted_cfp"] != g["cfp"]:
                line += f" ({fmt(g['adjusted_cfp'])} after complexity)"
        if g["hours"]:
            low, likely, high = g["hours"]
            line += f" — about {likely} hours, from {low} to {high}"
        if g["not_measured"]:
            line += f". Not measured: {some(g['not_measured'])}"
        if g["not_assessed"]:
            line += f". Complexity not assessed, counted as medium: {some(g['not_assessed'])}"
        out.append(line + ("" if name == "approved" else ". The requirement is not agreed yet: this part may change."))
    if size["built"]["use_cases"]:
        out.append(f"- **In production:** {size['built']['use_cases']} use case(s)"
                   + (f", {fmt(size['built']['cfp'])} CFP" if size["built"]["cfp"] else "") + " — built, not in the hours")
    for name, part in (("agreed", [c for c in changes if c["open"] and c["agreed"]]),
                       ("not agreed yet", [c for c in changes if c["open"] and not c["agreed"]])):
        if not part:
            continue
        line = f"- **Changes, {name}:** {len(part)} to built use case(s)"
        counted = [c for c in part if c["cfp"]]
        if counted:
            cfp = sum(c["cfp"] for c in counted)
            priced = round(sum(c["priced"] for c in counted), 2)
            adjusted = round(sum(c["priced"] * c["factor"] for c in counted), 1)
            line += (f", {fmt(cfp)} CFP changed" + (f", priced as {fmt(priced)}" if priced != cfp else "")
                     + (f" ({fmt(adjusted)} after complexity)" if adjusted != priced else ""))
        priced = [c["hours"] for c in part if c["hours"]]
        if priced:
            low, likely, high = (sum(h[i] for h in priced) for i in range(3))
            line += f" — about {likely} hours, from {low} to {high}"
        todo = [c["id"] for c in part if c["cfp"] is None or c["stale"]]
        if todo:
            line += f". Change not counted, or counted before the last edit: {some(todo)} (/bigin-ba:estimate)"
        unmarked = [c["id"] for c in part if c["unmarked"] and c["id"] not in todo]
        if unmarked:
            line += (f". Small changes and shared work not marked, so priced in full: {some(unmarked)} "
                     "(count again: /bigin-ba:estimate)")
        unassessed = [c["id"] for c in part if not c["level"]]
        if unassessed:
            line += f". Complexity not assessed, counted as medium: {some(unassessed)}"
        out.append(line + ("" if name == "agreed" else ". If the client turns a change down: bigin change <CR> reject, "
                                                        "or for a change written in place: bigin restore <UC>."))
    c = size["counts"]
    out.append(f"- **Also in the feature:** {c['rules']} rule(s), {c['entities']} entity(ies) with {c['fields']} "
               f"field(s), {c['screens']} screen(s), {c['stories']} story(ies) with {c['scenarios']} scenario(s)")
    if size["rate"]:
        low, likely, high = size["rate"]
        out.append(f"- **Rate:** {likely} hours per CFP, from {low} to {high} ({size['rate_from']})")
    else:
        out.append(f"- **Rate:** {size['rate_from']}")
    if any(c["open"] for c in changes):
        if size["change_rate"]:
            low, likely, high = size["change_rate"]
            line = f"- **Rate for changes:** {likely} hours per changed CFP, from {low} to {high}"
            if size["hours_per_change"]:
                low, likely, high = size["hours_per_change"]
                line += f", plus {fmt(likely)} hours for every change" + (f" ({fmt(low)} to {fmt(high)})" if low != high else "")
            out.append(f"{line} ({size['change_rate_from']})")
        else:
            out.append(f"- **Rate for changes:** {size['change_rate_from']}")
    if size["complexity_factors"]:
        out.append("- **Complexity:** the size is multiplied by " + ", ".join(
            f"{fmt(v)} for {k}" for k, v in size["complexity_factors"].items()) + " (complexity_factors in the plugin's reference/estimate.md)")
    else:
        out.append("- **Complexity:** shown, not counted in the hours: complexity_factors is not set in the plugin's reference/estimate.md")
    stale = [r["id"] for r in size["use_cases"] if r["stale"]]
    if stale:
        out.append(f"- **Measure again:** {some(stale)} changed after the count (/bigin-ba:estimate)")
    again = [r["id"] for r in size["use_cases"] if r["assess_again"]]
    if again:
        out.append(f"- **Assess again:** {some(again)} changed after the technical assessment (/bigin-ba:estimate)")
    return out + log_lines(size["history"])


def write_sheet(vault, docs, slug, kept_update=None, change_update=None, counted=None):
    """Write 06-estimates/<slug>.md again: fresh counts, the kept cells and the measurements as they were.
    change_update is (use case id, the version in production, cells) for the open change of that use case.
    The use case of kept_update gets its line in the estimate history; counted is its added, changed and removed."""
    path = vault / ESTIMATES / f"{slug}.md"
    kept, changes, tail = read_sheet(path)
    log, logged = read_log(path), by_id(docs).get(kept_update[0]) if kept_update else None
    if kept_update and kept_update[1]:
        doc_id, cells = kept_update
        kept.setdefault(doc_id, dict.fromkeys((*KEPT, "complexity"), "")).update(cells)
    if change_update and change_update[2]:
        doc_id, built, cells, request = (*change_update, "")[:4]
        row = next((c for c in changes if c["id"] == doc_id and not c["outcome"] and c.get("request", "") == request), None)
        if not row:
            row = {"id": doc_id, "from": built, "request": request, **dict.fromkeys(CHANGE_KEPT, "")}
            changes.append(row)
        row.update(cells)
    feature = by_id(docs).get(slug)
    path.parent.mkdir(parents=True, exist_ok=True)
    for _ in range(2):  # twice: the rate is read from the sheets, this one included
        size = feature_size(vault, docs, slug, kept, changes, log)
        if logged:
            log_count(log, logged, size, counted)
        path.write_text("\n".join([
            "---", "type: estimate", f"feature: {slug}", f"updated: {today()}", "---", "",
            f"# Size and estimate: {feature.title if feature else slug}", "",
            "_Written by `bigin size`. The counts are made again on every run. The Complexity column, the last four",
            f"columns, the rows under `{CHANGES}` and `{LOG}`, and everything from `{ASSESSED}` on are kept: change the cells with",
            "`bigin size <UC> --complexity/--cfp/--added/--changed/--small/--removed/--elsewhere/--actual/--by`._", "",
            *size_lines(size), "",
            tail.rstrip() or f"{ASSESSED}\n\n<!-- Written by /bigin-ba:estimate: how the feature meets the code, the "
                             f"complexity of each use case with its reasons, and the work no use case names. -->\n\n"
                             f"{MEASURED}\n\n<!-- One block per use case, written by /bigin-ba:estimate: "
                             "the data movements behind its CFP. -->",
            ""]), encoding="utf-8")
    return size, path


def request_rows(vault, cr_id):
    """The rows of this request in every estimate sheet: (feature slug, row)."""
    return [(path.stem, c) for path in sorted((vault / ESTIMATES).glob("*.md"))
            for c in read_sheet(path)[1] if c.get("request") == cr_id]
