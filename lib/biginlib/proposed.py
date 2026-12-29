"""The proposed texts of a change request: where they are, and whether each is still on the agreed text."""

from .vault import CHANGES_DIR, split_front
from .merge import body_of


def prop_path(vault, cr_id, target_id):
    return vault / CHANGES_DIR / cr_id / f"{target_id}.md"


def base_path(vault, cr_id, target_id):
    return vault / CHANGES_DIR / cr_id / "base" / f"{target_id}.md"


def proposed_texts(vault, cr, ids):
    """The proposed texts of a request, by the id of the file each one changes."""
    out = {}
    for item in cr.meta.get("changes", []):
        ref, _, ver = item.partition("@")
        path, base, live = prop_path(vault, cr.id, ref), base_path(vault, cr.id, ref), ids.get(ref)
        if not (path.is_file() and base.is_file() and live):
            out[ref] = {"missing": True, "behind": False, "live": live, "path": path, "revision": "", "base_version": ver}
            continue
        text, base_text = path.read_text(encoding="utf-8"), base.read_text(encoding="utf-8")
        meta = split_front(text)[0]
        out[ref] = {"missing": False, "live": live, "path": path, "text": text, "base_text": base_text,
                    "meta": meta, "revision": meta.get("revision", "1"), "base_version": ver,
                    "behind": body_of(live.text) != body_of(base_text),
                    "same": body_of(text) == body_of(base_text)}
    return out


def change_errors(cr, ids):
    err = []
    vault = cr.vault
    for ref, pr in (proposed_texts(vault, cr, ids).items() if cr.status == "proposed" else []):
        if not pr["live"]:
            err.append(f"changes {ref}, which does not exist")
        elif pr["missing"]:
            err.append(f"changes {ref}, but {CHANGES_DIR}/{cr.id}/{ref}.md is not there: bigin change {cr.id} open {ref}")
    for ref in cr.meta.get("adds", []):
        if ref not in ids:
            err.append(f"adds {ref}, which does not exist")
    return err
