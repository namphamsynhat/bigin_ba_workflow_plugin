"""Files copied into the vault word for word: sources of a note, and reference documents with their text copy."""

import os
import re
import shutil
import sys
import xml.etree.ElementTree as ET
import zipfile
from pathlib import Path

from .vault import (
    COMMENT_RE, INBOX, LIBRARY, by_id, die, digest_of, is_text, load,
    locked, need_note, need_vault, set_front, split_front, today,
)
from .status import write_index


def cmd_tools(args):
    """The outside tools that turn a PDF or Word file into text for the library, and how to get
    the missing ones on this machine. A workbook needs none of them."""
    def py(package):
        if shutil.which("uv"):
            return f"uv tool install '{package}'"
        if shutil.which("pipx"):
            return f"pipx install '{package}'"
        return f"{Path(sys.executable).name} -m pip install --user '{package}'"

    if shutil.which("brew"):
        poppler = "brew install poppler"
    elif shutil.which("apt-get"):
        poppler = "sudo apt-get install -y poppler-utils"
    elif shutil.which("dnf"):
        poppler = "sudo dnf install -y poppler-utils"
    else:
        poppler = "install Poppler by hand (it holds pdftotext)"
    tools = (("markitdown", "PDF, Word, PowerPoint to Markdown; small", py("markitdown[all]")),
             ("pdftotext", "PDF to text that keeps the page layout; small", poppler),
             ("docling", "PDF with tables, scanned pages; large download", py("docling")))
    missing = 0
    for name, what, install in tools:
        found = shutil.which(name)
        missing += not found
        print(f"{'ok     ' if found else 'missing'} {name} — {what}"
              + (f" — {found}" if found else f" — install: {install}"))
    print(f"{len(tools) - missing} of {len(tools)} installed. A workbook (.xlsx) needs none of them.")


def raw_block(text, kind, who, body):
    """Add one block at the end of a note's Raw section. Returns (the new text, the block's name)."""
    block = f"SRC-{len(re.findall(r'^### SRC-', COMMENT_RE.sub('', text), re.M)) + 1}"
    at = [m.start() for m in re.finditer(r"^## Signals\s*$", text, re.M)]
    if not at:
        die("the note has no '## Signals' section")
    return text[:at[-1]] + f"### {block} · {kind} · {who}\n\n{body}\n\n" + text[at[-1]:], block


def add_lines(text, name, lines):
    """Add lines at the end of one '## ' section."""
    m = re.search(rf"^## {name}\s*$", text, re.M)
    if not m:
        die(f"the file has no '## {name}' section")
    nxt = re.search(r"^## ", text[m.end():], re.M)
    end = m.end() + nxt.start() if nxt else len(text)
    return text[:end].rstrip("\n") + "\n" + "\n".join(lines) + "\n" + ("\n" + text[end:] if nxt else "")


def col_no(name):
    n = 0
    for ch in name:
        n = n * 26 + ord(ch) - 64
    return n


def col_name(n):
    name = ""
    while n:
        n, r = divmod(n - 1, 26)
        name = chr(65 + r) + name
    return name


def xlsx_text(path, max_rows=2000, max_cols=60):
    """A workbook as Markdown: every sheet with its cells, formulas, merged cells and input checks.
    Standard library only, so a client's template can be read and quoted with nothing to install."""
    x = "{http://schemas.openxmlformats.org/spreadsheetml/2006/main}"
    rid = "{http://schemas.openxmlformats.org/officeDocument/2006/relationships}id"

    def flat(value):
        return " ".join(str(value).replace("|", "/").split())

    with zipfile.ZipFile(path) as z:
        names = set(z.namelist())

        def part(name):
            return ET.fromstring(z.read(name))

        strings = (["".join(t.text or "" for t in si.iter(x + "t")) for si in part("xl/sharedStrings.xml").iter(x + "si")]
                   if "xl/sharedStrings.xml" in names else [])
        book = part("xl/workbook.xml")
        targets = {r.get("Id"): r.get("Target", "") for r in part("xl/_rels/workbook.xml.rels")}
        out = [f"# {path.name}", "",
               "A text copy of the workbook, made by `bigin`. The workbook itself is the source. A formula shows as",
               "`=formula → last value`. A date shows as Excel's day number. Charts, colours and macros are not shown."]
        defined = [(d.get("name", ""), d.text or "") for d in book.iter(x + "definedName")]
        if defined:
            out += ["", "Named ranges:"] + [f"- {flat(n)} = {flat(t)}" for n, t in defined]
        for sheet in book.iter(x + "sheet"):
            target = targets.get(sheet.get(rid), "")
            name = target.lstrip("/") if target.startswith("/") else "xl/" + target
            out += ["", f"## Sheet: {flat(sheet.get('name', ''))}"
                    + (" (hidden)" if sheet.get("state") in ("hidden", "veryHidden") else "")]
            if name not in names:
                out += ["", "Not a sheet of cells."]
                continue
            root = part(name)
            merged = [m.get("ref", "") for m in root.iter(x + "mergeCell")]
            if merged:
                out += ["", "Merged cells: " + ", ".join(merged)]
            checks = []
            for v in root.iter(x + "dataValidation"):
                given = [flat(e.text or "") for e in v if e.tag in (x + "formula1", x + "formula2")]
                checks.append(f"- {v.get('sqref', '')} — {v.get('type', 'any')}"
                              + (f" {v.get('operator')}" if v.get("operator") else "")
                              + (": " + " and ".join(given) if given else ""))
            if checks:
                out += ["", "Input checks:"] + checks
            rows = {}
            for c in root.iter(x + "c"):
                m = re.match(r"([A-Z]+)(\d+)$", c.get("r", ""))
                if not m:
                    continue
                f, v, kind = c.find(x + "f"), c.find(x + "v"), c.get("t")
                value = v.text if v is not None and v.text else ""
                if kind == "s" and value.isdigit() and int(value) < len(strings):
                    value = strings[int(value)]
                elif kind == "inlineStr":
                    value = "".join(t.text or "" for t in c.iter(x + "t"))
                elif kind == "b":
                    value = "TRUE" if value == "1" else "FALSE"
                if f is not None and f.text:
                    value = f"={f.text} → {value}"
                if value != "":
                    rows.setdefault(int(m.group(2)), {})[m.group(1)] = flat(value)
            if not rows:
                out += ["", "No cells."]
                continue
            last = max(col_no(c) for r in rows.values() for c in r)
            shown = sorted(rows)[:max_rows]
            if last > max_cols:  # too wide for a table: one line per cell
                out += [""] + [f"- {c}{n}: {v}" for n in shown for c, v in sorted(rows[n].items(), key=lambda i: col_no(i[0]))]
            else:
                wide = [col_name(i) for i in range(1, last + 1)]
                out += ["", "| | " + " | ".join(wide) + " |", "|---" * (len(wide) + 1) + "|"]
                out += [f"| {n} | " + " | ".join(rows[n].get(c, "") for c in wide) + " |" for n in shown]
            if len(rows) > max_rows:
                out += ["", f"{len(rows) - max_rows} more rows are not shown."]
    return "\n".join(out) + "\n"


def file_reference(vault, card, files, label=None, note=None, outside=False, first=False):
    """File a document in the library: copy it under the card's version, record its hash, make a text copy
    of a workbook, and point the note that delivered it at the card. A label on an existing card starts a
    new version. Returns the lines to print."""
    text = card.read_text(encoding="utf-8")
    meta = split_front(text)[0]
    ref, ver = meta["id"], int(meta.get("version") or 1)
    revise = bool(label) and not first
    if revise:
        ver += 1
    folder = vault / LIBRARY / "files" / ref / f"v{ver}"
    sources = [Path(name).expanduser().resolve() for name in files]
    for src in sources:
        if not src.is_file():
            die(f"{src}: no such file")
        if not outside and (folder / src.name).exists() and (folder / src.name).read_bytes() != src.read_bytes():
            die(f"{ref} version {ver} already holds a different {src.name}. A changed document is a new "
                f"revision: bigin attach {ref} <path> --revision \"<label>\"")
    lines, made = [], []

    def record(copy, what=""):
        size = f"{len(copy.read_text(encoding='utf-8').splitlines())} lines" if is_text(copy) else "not plain text"
        rel = copy.relative_to(card.parent).as_posix()
        if f"[{rel}]" not in text:
            lines.append(f"- v{ver} · [{rel}](<{rel}>) ({what}{size}) · sha256 {digest_of(copy)} · {today()}")
            made.append(rel)

    for src in sources:
        if outside:
            lines.append(f"- v{ver} · outside: {src} · sha256 {digest_of(src)} · {today()}")
            made.append(f"outside: {src}")
            continue
        folder.mkdir(parents=True, exist_ok=True)
        copy = folder / src.name
        if not copy.exists():
            shutil.copyfile(src, copy)
        record(copy)
        if src.suffix.lower() in (".xlsx", ".xlsm"):
            try:
                (folder / (src.name + ".md")).write_text(xlsx_text(copy), encoding="utf-8")
                record(folder / (src.name + ".md"), "text copy made by bigin, ")
            except (zipfile.BadZipFile, KeyError, ET.ParseError, ValueError):
                print(f"bigin: {src.name} could not be read as a workbook: no text copy was made", file=sys.stderr)
    if lines:
        text = add_lines(text, "Files", lines)
    if label:
        text = set_front(text, "revision", label)
    if outside:
        text = set_front(text, "store", "outside")
    if note and not meta.get("received_from"):
        text = set_front(text, "received_from", note.id)
    if first or revise:
        text = add_lines(text, "Revisions", [f"| {ver} | {(label or '').replace('|', '/')} | {today()} "
                                             f"| {note.id if note else ''} | {'first copy' if first else ''} |"])
    if revise:
        text = set_front(text, "version", str(ver))
        text = text.rstrip("\n") + f"\n- {today()} — version {ver}: revision {label}\n"
    if text != card.read_text(encoding="utf-8"):
        card.write_text(set_front(text, "updated", today()), encoding="utf-8")
    out = [f"version {ver}"] + made
    if note:  # new information enters through intake: the note that delivered it goes back to raw
        body = note.path.read_text(encoding="utf-8")
        rel = Path(os.path.relpath(card, note.path.parent)).as_posix()
        body, block = raw_block(body, "reference", f"{ref} version {ver}",
                                f"Filed in the library: [{ref} {meta.get('title', '')}](<{rel}>), version {ver}"
                                + (f" (revision {label})" if label else "")
                                + ". Read the document there: the card's outline says where each part is.")
        body = set_front(set_front(body, "status", "raw"), "updated", today())
        note.path.write_text(body.rstrip("\n") + f"\n- {today()} — added {block}: {ref} version {ver}\n", encoding="utf-8")
        out.append(f"{note.id} {block}")
    return out


def add_files(vault, note, files):
    """Copy source files into 00-inbox/files/ and add one Raw block per file. Returns the block names."""
    text = note.read_text(encoding="utf-8")
    note_id = split_front(text)[0]["id"]
    made = []
    for name in files:
        src = Path(name).expanduser()
        if not src.is_file():
            die(f"{name}: no such file")
        copy = vault / INBOX / "files" / f"{note_id}-{src.name}"
        n = 2
        while copy.exists() and copy.read_bytes() != src.read_bytes():
            copy = vault / INBOX / "files" / f"{note_id}-{src.stem}-{n}{src.suffix}"
            n += 1
        if f"[files/{copy.name}]" in text:
            continue  # this very file is already a block of the note
        shutil.copyfile(src, copy)
        try:
            size = f"{len(copy.read_text(encoding='utf-8').splitlines())} lines"
        except UnicodeDecodeError:
            size = "not plain text - open it with the Read tool"
        text, block = raw_block(text, "file", src.name, "The full source, word for word: "
                                f"[files/{copy.name}](<files/{copy.name}>) ({size}).")
        made.append(f"{block} files/{copy.name}")
    if not made:
        return made
    text = set_front(set_front(text, "status", "raw"), "updated", today())
    note.write_text(text.rstrip("\n") + f"\n- {today()} — added " + ", ".join(made) + "\n", encoding="utf-8")
    return made


def cmd_attach(args):
    vault = need_vault(args)
    docs = load(vault)
    doc = by_id(docs).get(args.id)
    if doc and doc.type == "reference":
        note = need_note(docs, args.source) if args.source else None
        with locked(vault):
            for line in file_reference(vault, doc.path, args.files, args.revision, note, args.outside):
                print(f"{args.id} {line}")
        write_index(vault, load(vault))
        return
    if not doc or doc.type != "intake":
        die(f"{args.id}: no intake note or library document with that id")
    if args.revision or args.source or args.outside:
        die("--revision, --from and --outside are for library documents: bigin attach REF-### <path>")
    if not args.files:
        die("name the file to add")
    for line in add_files(vault, doc.path, args.files):
        print(f"{args.id} {line}")
    write_index(vault, load(vault))
