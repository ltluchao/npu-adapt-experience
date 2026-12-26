"""Check a contribution against a disposable, fully indexed OKF tree."""

import argparse
from collections import Counter
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

if __package__:
    from .sync_indexes import plan
else:
    from sync_indexes import plan


def moved_versions(paths):
    """Group model files by version, retaining the layout below each version."""
    versions = {}
    for path in paths:
        if not path.startswith("models/") or path.endswith("/index.md"):
            continue
        parts = path.split("/", 3)
        if len(parts) != 4:
            return Counter()
        versions.setdefault(tuple(parts[1:3]), []).append(parts[3])
    if any("metadata.json" not in files or len(files) < 2 for files in versions.values()):
        return Counter()
    return Counter(tuple(sorted(files)) for files in versions.values())


def index_only(paths, added=(), deleted=()):
    indexes = [p for p in paths if p.startswith("models/") and p.endswith("/index.md")]
    if indexes and len(indexes) != len(paths):
        # Structural moves must keep all experience paths below each version
        # and submit the exact generated indexes, checked by prepare(strict=True).
        before = moved_versions(deleted)
        if before and before == moved_versions(added):
            return True
        raise ValueError("请从投稿中移除 models/ 下的 index.md，合并后由工作流统一生成。")
    return bool(indexes)


def prepare(root, preview, *, strict=False):
    shutil.copytree(root, preview, symlinks=True,
                    ignore=shutil.ignore_patterns(".git", "__pycache__", "*.pyc", ".venv", "node_modules"))
    edits = plan(preview / "models")
    if strict and edits:
        raise ValueError("索引维护 PR 必须与最新正文一致，请重新生成。")
    for path, content in edits.items():
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content, encoding="utf-8", newline="\n")
    return len(edits)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--base", help="PR base commit for checking submitted file paths")
    parser.add_argument("--tests", action="store_true", help="run unit tests in the preview")
    args = parser.parse_args()
    root = Path(__file__).resolve().parents[1]
    strict = False
    try:
        if args.base:
            changes = subprocess.check_output(
                ["git", "diff", "--no-renames", "--name-status", "-z", args.base, "HEAD", "--"],
                cwd=root,
            ).decode("utf-8").split("\0")
            status = dict(zip(changes[1::2], changes[::2]))
            strict = index_only(status, [p for p in status if status[p] == "A"],
                                [p for p in status if status[p] == "D"])
        with tempfile.TemporaryDirectory() as tmp:
            preview = Path(tmp) / "preview"
            count = prepare(root, preview, strict=strict)
            print(f"OKF preview: regenerated {count} indexes", flush=True)
            subprocess.run([sys.executable, "scripts/validate_repo.py"], cwd=preview, check=True)
            subprocess.run([sys.executable, "scripts/sync_indexes.py", "--check"], cwd=preview, check=True)
            if args.tests:
                subprocess.run([sys.executable, "-m", "unittest", "discover", "-s", "tests", "-v"],
                               cwd=preview, check=True)
    except (OSError, ValueError, subprocess.CalledProcessError) as exc:
        print(exc, file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
