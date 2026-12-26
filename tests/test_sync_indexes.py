"""Regression tests for parallel OKF contributions."""

import tempfile
import unittest
from pathlib import Path

from scripts.sync_indexes import EMPTY, plan


class IndexTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.models = Path(tmp.name) / "models"
        self.target = self.models / "model" / "v1" / "device"
        self.leaf = self.target / "training" / "cpu-side"
        self.leaf.mkdir(parents=True)
        self.index = self.leaf / "index.md"

    def add_doc(self, name):
        (self.leaf / f"{name}.md").write_text(
            f"---\ntype: Experience\ntitle: 经验 {name}\n---\n", encoding="utf-8"
        )

    def sync(self, resolve=False):
        changes = plan(self.models, resolve)
        for path, text in changes.items():
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(text, encoding="utf-8")
        return changes

    def test_repository_indexes_are_current(self):
        changes = plan(Path(__file__).resolve().parents[1] / "models")
        self.assertFalse(changes, f"Run python scripts/sync_indexes.py for {list(changes)}")

    def test_new_model_then_two_contributions_only_touch_leaf_index(self):
        self.sync()
        self.assertTrue((self.target / "inference/npu-side/index.md").is_file())
        self.assertIn('okf_version: "0.1"', (self.models / "index.md").read_text(encoding="utf-8"))
        self.add_doc("b")
        self.add_doc("a")
        self.assertEqual([self.index], list(self.sync()))
        text = self.index.read_text(encoding="utf-8")
        self.assertLess(text.index("(a.md)"), text.index("(b.md)"))
        self.assertNotIn(EMPTY, text)
        self.assertEqual({}, self.sync())

    def test_rebuild_only_generated_conflict_and_preserve_notes(self):
        self.add_doc("a")
        self.add_doc("b")
        prefix = "<!-- description: 环境 -->\n\n# Concepts\n\n"
        conflict = "<<<<<<< HEAD\n* [A](a.md)\n=======\n* [B](b.md)\n>>>>>>> main\n"
        self.index.write_text(prefix + conflict, encoding="utf-8")
        with self.assertRaises(ValueError):
            plan(self.models)
        fixed = self.sync(resolve=True)[self.index]
        self.assertEqual(prefix + "* [经验 a](a.md)\n* [经验 b](b.md)\n", fixed)

    def test_check_detects_duplicate_and_missing_links_without_writing(self):
        self.add_doc("a")
        self.add_doc("b")
        self.sync()
        bad = "# Concepts\n\n" + "* [A](a.md)\n" * 2
        self.index.write_text(bad, encoding="utf-8")
        self.assertEqual([self.index], list(plan(self.models)))
        self.assertEqual(bad, self.index.read_text(encoding="utf-8"))

    def test_manual_conflicts_are_not_overwritten(self):
        for body in ("Keep this paragraph", "* [A](a.md) - one\n* [A](a.md) - two"):
            with self.subTest(body=body):
                self.index.write_text("# Concepts\n\n" + body, encoding="utf-8")
                with self.assertRaises(ValueError):
                    plan(self.models, resolve=True)

    def test_unresolved_experience_blocks_regeneration(self):
        self.add_doc("a")
        with (self.leaf / "a.md").open("a", encoding="utf-8") as doc:
            doc.write("<<<<<<< HEAD\nfirst\n=======\nsecond\n>>>>>>> main\n")
        with self.assertRaises(ValueError):
            plan(self.models, resolve=True)
