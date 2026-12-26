import subprocess
import tempfile
import unittest
from pathlib import Path

from scripts.publish_okf import publish


class PublishTests(unittest.TestCase):
    def test_publication_is_fast_forward_only_and_skips_unchanged_bundle(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / "source"
            root.mkdir()

            def git(*args):
                return subprocess.check_output(
                    ["git", "-c", "user.name=test", "-c", "user.email=test@localhost", *args],
                    cwd=root, text=True,
                ).strip()

            git("init", "-q", "-b", "main")
            remote = Path(tmp) / "remote.git"
            git("init", "-q", "--bare", str(remote))
            git("remote", "add", "origin", str(remote))
            (root / "models").mkdir()
            for name in ("LICENSE", "NOTICE", "README.md", "models/index.md"):
                (root / name).write_text("test\n", encoding="utf-8")
            git("add", ".")
            git("commit", "-qm", "first")
            git("push", "-q", "origin", "main")
            original = git("rev-parse", "HEAD")
            first = publish(root)
            self.assertEqual(["LICENSE", "NOTICE", "models/index.md"],
                             git("ls-tree", "-r", "--name-only", first).splitlines())
            self.assertIsNone(publish(root))
            (root / "models/index.md").write_text("updated\n", encoding="utf-8")
            second = publish(root)
            self.assertEqual(first, git("rev-parse", second + "^"))
            self.assertEqual(original, git("ls-remote", "origin", "refs/heads/main").split()[0])
            self.assertEqual("", git("diff", "--cached", "--name-only"))
            git("commit", "-qam", "ahead of main")
            (root / "models/index.md").write_text("stale\n", encoding="utf-8")
            with self.assertRaisesRegex(RuntimeError, "main advanced"):
                publish(root)
            self.assertEqual(second, git("ls-remote", "origin", "refs/heads/okf").split()[0])
