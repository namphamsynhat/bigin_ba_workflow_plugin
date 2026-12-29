"""The vault on disk: where things are, how a file is read, ids, statuses and frontmatter."""

import codecs
import contextlib
import datetime
import hashlib
import os
import re
import sys
import time
import unicodedata
from pathlib import Path

PLUGIN_ROOT = Path(__file__).resolve().parents[2]
TEMPLATES = PLUGIN_ROOT / "templates"
CONFIG = "bigin.md"
INDEX = "INDEX.md"
INBOX = "00-inbox"
REQ = "01-requirements"
DESIGN = "02-design"
STORIES = "03-stories"
CLIENTS = "04-clients"
HANDOFF = "05-handoff"
LIBRARY = "07-library"  # reference documents: templates, manuals, standards (rules section 10)
HISTORY = "08-history"  # the text of each approved version, kept by bigin: a change is measured against it and can be taken out
CHANGES_DIR = "09-changes"  # one record per change request the client has not agreed yet, and its proposed texts
BRIEF = "DOMAIN.md"  # the domain brief: the one page of domain knowledge every skill reads
# kind -> (id prefix, folder, template)
KINDS = {
    "int": ("INT", INBOX, "intake.md"),
    "uc": ("UC", f"{REQ}/use-cases", "use-case.md"),
    "br": ("BR", f"{REQ}/rules", "rule.md"),
    "dom": ("DOM", f"{REQ}/domain", "domain.md"),
    "ux": ("UX", DESIGN, "design.md"),
    "ep": ("EP", STORIES, "epic.md"),
    "us": ("US", STORIES, "story.md"),
    "ref": ("REF", LIBRARY, "reference.md"),
    "cr": ("CR", CHANGES_DIR, "change.md"),
}
NAMED = {  # kinds named by slug, not by number
    "feature": (f"{REQ}/features", "feature.md"),
    "entity": (f"{REQ}/entities", "entity.md"),
    "client": (CLIENTS, "client.md"),
}
FOLDERS = [INBOX, f"{INBOX}/files", f"{REQ}/features", f"{REQ}/use-cases",
           f"{REQ}/rules", f"{REQ}/entities", f"{REQ}/domain", DESIGN, f"{DESIGN}/prototypes", STORIES,
           CLIENTS, f"{CLIENTS}/reviews", LIBRARY, f"{LIBRARY}/files", CHANGES_DIR]
ID_RE = re.compile(r"\b(INT|UC|BR|UX|EP|US|DOM|REF|CR)-(\d{3,})\b")
DOM_RE = re.compile(r"\bDOM-\d{3,}\b")
FACT_REF_RE = re.compile(r"\b(DOM-\d{3,}) #(\d+)")  # one fact of a domain page, as a step or a reason names it
BACKGROUND_RE = re.compile(r"\b(?:DOM|REF)-\d{3,}\b")  # knowledge a step may name, never its only source
CITE_RE = re.compile(r"\b(REF-\d{3,})@(\d+)")  # a library document at one version, as a step or a fact names it
LIBRARY_ID_RE = re.compile(r"\bREF-\d{3,}\b")
FILED_RE = re.compile(r"^- v(\d+) · (.+) · sha256 ([0-9a-f]{12})\b", re.M)  # one line of a card's Files section
REF_KINDS = {"client", "as-is", "authority"}  # whose document it is, and so how it may be used (rules section 10)
STORES = {"vault", "outside"}
TRUST = {"checked", "reported", "memory"}  # how far a domain fact may be relied on (rules section 9)
BUILT_RE = re.compile(r"^(INT|UC|BR|UX|EP|US)-\d{3,}@(\d+|CR-\d{3,})$")  # @CR-012: built from the text that request proposes
Q_RE = re.compile(r"^\s*[-*] \[([ xX])\] Q:\s*(.+)$")
A_RE = re.compile(r"^\s*A:\s*(.*)$")
OPTIONS_RE = re.compile(r"^\s+Options:\s*(.*)$")
STEP_RE = re.compile(r"^\|\s*([SAE]\d+(?:\.\d+)?)\s*\|.*\|([^|]*)\|\s*$", re.M)
SUMMARY_WORDS = 120
OWNER_RE = re.compile(r"\(owner:\s*([a-z]+)\)", re.I)
REF_RE = re.compile(r"\(ref:\s*([^)]*)\)")
ASSUME_RE = re.compile(r"^- (A\d+):\s*(.+)$")
CONFIRM_RE = re.compile(r"\(confirm\)")
MUST_RE = re.compile(r"\(must\)")  # a question only its owner may settle: never given a working answer in bulk
RISK_RE = re.compile(r"\s*\(risk:\s*high\)", re.I)  # an assumption that is costly to change once built
MAX_CLIENT_QUESTIONS = 5  # proposals to confirm, per file
MAX_FEATURE_QUESTIONS = 5  # open questions at one time, per feature, whoever owns them
APPLIED_RE = re.compile(r"\(applied\b[^)]*\)")
SEE_RE = re.compile(r"see\s+([\w-]+)", re.I)  # "A: see UC-003 (applied)": the question is kept in that file
RAW_RE = re.compile(r"^## Raw\s*$.*?(?=^## Signals\s*$(?![\s\S]*^## Signals\s*$))", re.M | re.S)
COMMENT_RE = re.compile(r"<!--.*?-->", re.S)
STATUS = {
    "intake": {"raw", "extracted", "withdrawn"},
    "feature": {"proposed", "active", "built", "dropped"},
    "entity": {"current"},
    "domain": {"current", "removed"},
    "reference": {"current", "withdrawn"},
    "use-case": {"draft", "approved", "removed"},
    "rule": {"draft", "approved", "removed"},
    "design": {"draft", "approved", "removed"},
    "epic": {"draft", "approved", "done", "removed"},
    "story": {"draft", "approved", "done", "removed"},
    "change": {"proposed", "approved", "built", "rejected", "withdrawn"},
}
OPEN_CHANGE = ("proposed", "approved")  # a request still on its way: not decided, or agreed and not built yet
SIGNAL_STATUS = {"new", "drafted", "recorded", "question", "conflict", "rejected", "withdrawn"}
LANDS_RE = re.compile(r"\b(UC|BR|UX|CR)-\d{3,}\b")  # where a drafted signal may land
SIGNAL_TYPES = {"requirement", "rule", "as-is", "pain", "decision", "question", "design"}
OWNERS = {"client", "team", "dev"}
APPROVABLE = {"use-case", "rule", "design", "epic", "story"}
DEEP = [False]  # bigin check also compares each library file with its recorded hash; the hook does not: too slow
SKIPPED = []  # files named like a document that load() could not read as one


def today():
    return datetime.date.today().isoformat()


def die(msg, code=2):
    print(f"bigin: {msg}", file=sys.stderr)
    sys.exit(code)


def slugify(text, limit=50):
    text = text.replace("đ", "d").replace("Đ", "D")
    text = unicodedata.normalize("NFKD", text).encode("ascii", "ignore").decode()
    text = re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")
    return text[:limit].strip("-") or "untitled"


def squash(text):
    """Lower case, letters and digits only: lets a quote match its source despite quote marks and spacing."""
    return " ".join(re.findall(r"[^\W_]+", text.lower()))


def find_vault(start=None):
    env = os.environ.get("BIGIN_VAULT")
    here = Path(start or env or os.getcwd()).resolve()
    for folder in [here, *here.parents]:
        if (folder / CONFIG).is_file():
            return folder
    return None


def need_vault(args):
    vault = find_vault(getattr(args, "vault", None))
    if not vault:
        die(f"no vault here (no {CONFIG}). Run /bigin-ba:setup first.")
    return vault


def split_front(text):
    """Return (frontmatter dict, body). Values are str or list of str."""
    meta = {}
    if not text.startswith("---"):
        return meta, text
    end = text.find("\n---", 3)
    if end == -1:
        return meta, text
    for line in text[3:end].splitlines():
        if ":" not in line or line.lstrip().startswith("#"):
            continue
        key, value = line.split(":", 1)
        value = value.strip()
        if key.strip() != "title" and value.startswith("[") and value.endswith("]"):
            meta[key.strip()] = [v.strip().strip("'\"") for v in value[1:-1].split(",") if v.strip()]
        else:
            meta[key.strip()] = value.strip("'\"")
    return meta, text[end + 4:]


def set_front(text, key, value):
    """Set one frontmatter key, keeping every other line as it is."""
    if isinstance(value, list):
        value = "[" + ", ".join(value) + "]"
    end = text.find("\n---", 3)
    head, rest = text[:end], text[end:]
    line_re = re.compile(rf"^{re.escape(key)}:.*$", re.M)
    new = f"{key}: {value}"
    head = line_re.sub(lambda _m: new, head, count=1) if line_re.search(head) else f"{head}\n{new}"
    return head + rest


class Doc:
    def __init__(self, path, vault):
        self.path = path
        self.vault = vault
        self.rel = path.relative_to(vault).as_posix()
        self.text = path.read_text(encoding="utf-8")
        self.meta, self.body = split_front(self.text)
        self.type = self.meta.get("type", "")
        self.clean = COMMENT_RE.sub("", self.body)  # body without template hints
        if self.type == "intake":  # source text is data: its ids and checkboxes are not ours
            self.clean = RAW_RE.sub("## Raw\n\n", self.clean, count=1)
        self.id = self.meta.get("id", "")
        self.title = self.meta.get("title", "")
        self.status = self.meta.get("status", "")
        self.feature = self.meta.get("feature", "")
        self._questions = None

    def version(self):
        v = self.meta.get("version", "")
        return int(v) if str(v).isdigit() else 0

    def same_text(self, ver):
        """True when the file still holds the text of version `ver`: it is that version, or that version put back."""
        m = re.match(r"v(\d+) as v(\d+)$", self.meta.get("restored", ""))
        return str(ver) == str(self.version()) or bool(m and m.groups() == (str(ver), str(self.version())))

    def questions(self):
        """Every question in the file. state: open (no answer) · answered (answer not applied yet) · closed.
        confirm: the question carries our proposal, already in the text; the client only says yes or no."""
        if self._questions is None:  # parsed once: every report asks for them many times
            self._questions = self._read_questions()
        return self._questions

    def _read_questions(self):
        out, lines = [], self.clean.splitlines()
        for i, line in enumerate(lines):
            m = Q_RE.match(line)
            if not m:
                continue
            # the question may wrap over lines; then an optional "Options:" line, then "A:"
            part, at, gap = {"q": [m.group(2)], "o": [], "a": []}, "q", False
            for nxt in lines[i + 1:]:
                o, a = OPTIONS_RE.match(nxt), A_RE.match(nxt)
                if not nxt.strip():
                    gap = True
                    continue
                if re.match(r"\s*[-*] |#", nxt) or (gap and not (o or a)):
                    break
                if a and at != "a":
                    at, nxt = "a", a.group(1)
                elif o and at == "q":
                    at, nxt = "o", o.group(1)
                part[at].append(nxt.strip())
                gap = False
            text, options, answer = (" ".join(filter(None, part[k])) for k in "qoa")
            owner, ref = OWNER_RE.search(text), REF_RE.search(text)
            if APPLIED_RE.search(answer) or (m.group(1) != " " and not answer):
                state = "closed"
            else:
                state = "answered" if answer else "open"
            see = SEE_RE.match(answer)
            out.append({"state": state, "owner": owner.group(1).lower() if owner else "",
                        "see": see.group(1) if see else "",
                        "confirm": bool(CONFIRM_RE.search(text)), "options": options,
                        "must": bool(MUST_RE.search(text)),
                        "text": re.sub(r"\s{2,}", " ", MUST_RE.sub("", CONFIRM_RE.sub("", REF_RE.sub(
                            "", OWNER_RE.sub("", text))))).strip(),
                        "refs": sorted({x.group(0) for x in ID_RE.finditer(ref.group(1))} if ref else ()),
                        "doc": self})
        return out

    def assumptions(self):
        """(number, owner, text) of each line under '## Assumptions' that was not rejected."""
        m = re.search(r"^## Assumptions\s*$(.*?)(?=^## |\Z)", self.clean, re.M | re.S)
        out = []
        for line in (m.group(1).splitlines() if m else []):
            a = ASSUME_RE.match(line)
            if a and not a.group(2).startswith("Rejected"):
                owner = OWNER_RE.search(line)
                out.append((a.group(1), owner.group(1).lower() if owner else "", OWNER_RE.sub("", a.group(2)).strip()))
        return out

    def section(self, name):
        m = re.search(rf"^## {name}\s*$(.*?)(?=^## |\Z)", self.clean, re.M | re.S)
        return m.group(1).strip() if m else ""

    def steps(self):
        """(step id, source cell) of every step row in a use case's flow tables."""
        if self.type != "use-case":  # a story's flow table has no Source column
            return []
        return [(m.group(1), m.group(2).strip()) for m in STEP_RE.finditer(self.clean)]

    def open_questions(self):
        """(owner, text) of the questions nobody has answered yet."""
        return [(q["owner"], q["text"]) for q in self.questions() if q["state"] == "open"]

    def signals(self):
        """Rows of the '## Signals' table as dicts."""
        m = re.search(r"^## Signals\s*$(.*?)(?=^## |\Z)", self.clean, re.M | re.S)
        rows, width = [], 7
        for line in (m.group(1).splitlines() if m else []):
            cells = [c.strip() for c in line.strip().strip("|").split("|")]
            if cells[0] == "#":
                width = len(cells)
            elif cells[0].isdigit():
                shifted = len(cells) != width  # not the header's columns: a '|' inside a cell
                cells += [""] * (7 - len(cells))
                rows.append(dict(zip(["n", "type", "signal", "quote", "feature", "status", "lands"], cells),
                                 shifted=shifted))
        return rows

    def facts(self):
        """Rows of a domain page's '## Facts' table as dicts."""
        rows = []
        for line in self.section("Facts").splitlines():
            cells = [c.strip() for c in line.strip().strip("|").split("|")]
            if cells[0].isdigit():
                cells += [""] * (5 - len(cells))
                rows.append(dict(zip(["n", "fact", "means", "source", "trust"], cells), shifted=len(cells) != 5))
        return rows

    def source_text(self):
        """The raw source of an intake note: its Raw section plus the files it links to, for matching."""
        m = RAW_RE.search(COMMENT_RE.sub("", self.body))
        text = m.group(0) if m else ""
        self.unread = []  # sources we cannot read as text: quotes from them cannot be judged
        for name in sorted(set(re.findall(r"\[(files/[^\]]+)\]\(", text))):
            try:
                text += (self.path.parent / name).read_text(encoding="utf-8")
            except (OSError, UnicodeDecodeError):
                self.unread.append(name)
        for ref in sorted(set(LIBRARY_ID_RE.findall(text))):  # a block that points at a library document
            copies = [f for f in sorted((self.vault / LIBRARY / "files" / ref).rglob("*")) if f.is_file() and is_text(f)]
            if not copies:
                self.unread.append(f"{ref} in the library: it has no text copy")
            for f in copies:
                text += "\n" + f.read_text(encoding="utf-8")
        return squash(text)

    def filed(self):
        """Lines of a library card's Files section: (version, the file's path or None when kept outside, hash)."""
        out = []
        for ver, what, digest in FILED_RE.findall(self.section("Files")):
            link = re.search(r"\[(files/[^\]]+)\]\(", what)
            out.append((int(ver), self.path.parent / link.group(1) if link else None, digest))
        return out

    def gaps(self):
        """What a library card still needs before a skill can read the document."""
        out = [] if self.meta.get("kind") else ["no kind"]
        if len([l for l in self.section("Outline").splitlines() if l.startswith("|")]) < 3:
            out.append("no outline")
        mine = [f for ver, f, _ in self.filed() if ver == self.version()]
        if self.meta.get("store") != "outside":
            if not mine:
                out.append(f"no file of version {self.version()}")
            elif not any(f and f.is_file() and is_text(f) for f in mine):
                out.append(f"no text copy of version {self.version()}")
        return out

    def refs(self):
        """Every artifact id this file mentions, except its own."""
        head = self.text[:len(self.text) - len(self.body)]
        body = head + self.clean
        if self.type == "reference":  # its outline holds the document's own words and numbers, not ours
            body = head + self.section("Revisions")
        if self.type == "intake":  # its title, signals and analysis hold the client's words and ids, not ours
            body = " ".join([row["lands"] for row in self.signals()] + [r for q in self.questions() for r in q["refs"]])
        found = {m.group(0) for m in ID_RE.finditer(body)}
        found.discard(self.id)
        return found


def is_text(path):
    """True when the file starts as plain UTF-8 text: a skill can read it and a quote can be checked in it."""
    try:
        with open(path, "rb") as f:
            chunk = f.read(8192)
        codecs.getincrementaldecoder("utf-8")().decode(chunk)
        return b"\x00" not in chunk
    except (OSError, UnicodeDecodeError):
        return False


def digest_of(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()[:12]


def load(vault):
    docs = []
    SKIPPED.clear()
    for folder in (INBOX, REQ, DESIGN, STORIES, LIBRARY, CHANGES_DIR):
        # a request's folder holds proposed texts of files that exist: they are never a second UC-006
        for path in sorted((vault / folder).glob("*.md") if folder == CHANGES_DIR else (vault / folder).rglob("*.md")):
            if "files" in path.relative_to(vault / folder).parts[:-1]:
                continue  # raw attachments are not vault documents
            doc = Doc(path, vault)
            if doc.type in STATUS:
                docs.append(doc)
            elif ID_RE.match(path.name):
                SKIPPED.append(doc.rel)
    return docs


def config(vault):
    """The project settings in bigin.md, or {} when there is no vault to read."""
    try:
        return split_front((vault / CONFIG).read_text(encoding="utf-8"))[0] if vault else {}
    except OSError:
        return {}


def by_id(docs):
    return {d.id: d for d in docs if d.id}


def some(items, n=8):
    """A short list for a report line: the first few, then how many more."""
    items = sorted(set(items))
    return ", ".join(items[:n]) + (f" and {len(items) - n} more" if len(items) > n else "")


def kept_copy(vault, doc_id, ver):
    return vault / HISTORY / f"{doc_id}@{ver}.md"


def keep(vault, doc):
    """Keep the text of this version of a file. A copy that holds approved text is never written over:
    a copy made when a draft was counted gives way to the approved text of the same version."""
    path = kept_copy(vault, doc.id, doc.version())
    if path.exists() and (doc.status not in ("approved", "done")
                          or re.search(r"^status:\s*(approved|done)\s*$", path.read_text(encoding="utf-8"), re.M)):
        return path
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(doc.text, encoding="utf-8")
    return path


def keep_approved(vault, docs):
    """Keep the text of every approved version. A change to a built use case is measured against
    it, and a change the client turns down is taken out by putting it back (bigin restore)."""
    for d in docs:
        if (d.type in APPROVABLE and d.status in ("approved", "done")
                and str(d.version()) == d.meta.get("approved_version", "")):
            keep(vault, d)


@contextlib.contextmanager
def locked(vault):
    """One writer at a time: two agents must not take the same id or rewrite the same table."""
    lock, waited = vault / ".bigin.lock", 0
    while True:
        try:
            os.close(os.open(lock, os.O_CREAT | os.O_EXCL))
            break
        except FileExistsError:
            try:
                if time.time() - lock.stat().st_mtime > 60:  # left behind by a run that was killed
                    lock.unlink()
            except OSError:
                pass
            waited += 1
            if waited == 20:
                print("bigin: waiting for another bigin run to finish…", file=sys.stderr)
            time.sleep(0.1)
    try:
        yield
    finally:
        lock.unlink(missing_ok=True)


def need_note(docs, note_id):
    note = by_id(docs).get(note_id)
    if not note or note.type != "intake":
        die(f"{note_id}: no intake note with that id. Capture how the document arrived first: bigin new int \"<Title>\"")
    return note


def add_log(text, line, dated=False):
    """Add a Changelog line. An entity page has no versions: its lines start with the date."""
    return text.rstrip("\n") + "\n" + (f"- {today()} — {line}" if dated else line) + "\n"
