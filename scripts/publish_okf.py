"""Publish a verified models/ snapshot and licensing files, never the source branch."""

import os
from pathlib import Path
import subprocess
import tempfile


def publish(root):
    env = os.environ.copy()

    def git(*args):
        return subprocess.check_output(["git", *args], cwd=root, env=env, text=True).strip()

    source = git("rev-parse", "HEAD")
    destination = "refs/heads/okf"
    parents = []
    if git("ls-remote", "--heads", "origin", destination):
        git("fetch", "--no-tags", "--depth=1", "origin", destination)
        previous = git("rev-parse", "FETCH_HEAD")
        parents = ["-p", previous]

    # A disposable index keeps workflow files, scripts and source history out of okf.
    with tempfile.TemporaryDirectory() as tmp:
        env["GIT_INDEX_FILE"] = str(Path(tmp) / "publish.index")
        git("read-tree", "--empty")
        git("add", "--force", "--", "models", "LICENSE", "NOTICE")
        tree = git("write-tree")
    env.pop("GIT_INDEX_FILE")
    if parents and tree == git("rev-parse", previous + "^{tree}"):
        print("OKF is already current.")
        return None
    if git("ls-remote", "origin", "refs/heads/main").split()[0] != source:
        raise RuntimeError("main advanced during generation. The next run will publish it.")
    commit = git("-c", "user.name=github-actions[bot]",
                 "-c", "user.email=41898282+github-actions[bot]@users.noreply.github.com",
                 "commit-tree", tree, *parents, "-m", f"chore(okf): publish models from {source[:12]}")
    git("push", "origin", f"{commit}:{destination}")
    print(f"Published {commit} from {source}")
    return commit


if __name__ == "__main__":
    if os.environ.get("GITHUB_REF") != "refs/heads/main" or os.environ.get("GITHUB_ACTIONS") != "true":
        raise SystemExit("Publication runs only in GitHub Actions on main.")
    publish(Path(__file__).resolve().parents[1])
