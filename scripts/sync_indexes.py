"""Build OKF navigation from the checked-out experience files."""

import argparse
import re
import sys
from pathlib import Path

if __package__:
    from .validate_repo import SIDES, STAGES, read_concept
else:
    from validate_repo import SIDES, STAGES, read_concept


EMPTY = "<!-- no concepts directly in this directory yet -->"
ROOT = '---\nokf_version: "0.1"\n---\n\n'
LINK = re.compile(r"\* \[.+\]\(([^/()]+(?:/|\.md))\)( - .+)?")
MARKER = re.compile(r"^(?:<<<<<<<|=======|>>>>>>>|\|{7})(?: .*)?$")


def annotations(path, text, resolve):
    """Keep hand-written descriptions. Never guess between conflicting notes."""
    prefix, heading, body = text.partition("# Concepts\n")
    if text and (not heading or any(MARKER.fullmatch(s) for s in prefix.splitlines())):
        raise ValueError(f"{path}: inspect the header manually")
    notes = {}
    for line in body.splitlines():
        if line in ("", EMPTY, "# Subdirectories"):
            continue
        if resolve and MARKER.fullmatch(line):
            continue
        match = LINK.fullmatch(line)
        if not match:
            raise ValueError(f"{path}: inspect non-generated line: {line}")
        target, note = match.groups()
        if note and notes.setdefault(target, note) != note:
            raise ValueError(f"{path}: conflicting descriptions for {target}")
    return prefix, notes


def plan(models, resolve=False):
    """Compute all edits before writing. Do not follow symlinks."""
    if not models.is_dir() or models.is_symlink():
        raise ValueError(f"expected a models directory: {models}")
    directories = {models}
    for entry in models.rglob("*"):
        if entry.is_symlink():
            raise ValueError(f"unexpected symlink: {entry}")
        if entry.is_dir():
            directories.add(entry)
            if len(entry.relative_to(models).parts) == 3:
                for stage in STAGES:
                    directories.add(entry / stage)
                    directories.update(entry / stage / side for side in SIDES)

    children = {}
    for folder in directories - {models}:
        children.setdefault(folder.parent, []).append(folder.name)

    edits = {}
    for folder in sorted(directories):
        path = folder / "index.md"
        old = path.read_text(encoding="utf-8") if path.exists() else ""
        header, notes = annotations(path, old, resolve)
        if folder == models and not old:
            header = ROOT
        concepts = []
        for doc in sorted(folder.glob("*.md")):
            if doc == path:
                continue
            fields, error, body = read_concept(doc)
            if any(MARKER.fullmatch(s) and s.startswith("<<<<<<<") for s in body.splitlines()):
                raise ValueError(f"{doc}: resolve the experience conflict first")
            title = (fields or {}).get("title")
            if error or not isinstance(title, str) or not title.strip():
                raise ValueError(f"{doc}: {error or 'missing title'}")
            concepts.append(f"* [{title}]({doc.name})" + notes.pop(doc.name, ""))
        lines = [header + "# Concepts", "", *(concepts or [EMPTY])]
        if folder in children:
            lines.extend(["", "# Subdirectories", ""])
            for name in sorted(children[folder]):
                lines.append(f"* [{name}]({name}/)" + notes.pop(name + "/", ""))
        if notes:
            raise ValueError(f"{path}: review orphan descriptions for {sorted(notes)}")
        new = "\n".join(lines) + "\n"
        if old != new:
            edits[path] = new
    return edits


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--check", action="store_true", help="report stale indexes without writing")
    mode.add_argument("--resolve", action="store_true", help="rebuild conflicted link lists only")
    args = parser.parse_args(argv)
    root = Path(__file__).resolve().parents[1]
    try:
        edits = plan(root / "models", args.resolve)
        for path, text in edits.items():
            print(path.relative_to(root).as_posix())
            if not args.check:
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_text(text, encoding="utf-8", newline="\n")
    except (OSError, ValueError) as exc:
        print(exc, file=sys.stderr)
        return 2
    return int(args.check and bool(edits))


if __name__ == "__main__":
    sys.exit(main())
