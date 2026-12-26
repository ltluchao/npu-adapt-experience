import tempfile
import unittest
from pathlib import Path

from scripts.check_submission import index_only, prepare
from scripts.sync_indexes import plan


class SubmissionTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name) / "source"
        self.leaf = Path("models/demo/v1/ascend/training/npu-side")
        (self.root / self.leaf).mkdir(parents=True)

    def add(self, slug):
        path = self.root / self.leaf / f"{slug}.md"
        path.write_text(f"---\ntitle: {slug}\ntype: Experience\n---\n", encoding="utf-8")

    def test_two_submissions_in_one_leaf_do_not_touch_source(self):
        self.add("first")
        self.add("second")
        preview = self.root.parent / "preview"
        self.assertGreater(prepare(self.root, preview), 0)
        self.assertEqual([], list(self.root.rglob("index.md")))
        links = (preview / self.leaf / "index.md").read_text(encoding="utf-8")
        for slug in ["first", "second"]:
            self.assertEqual(1, links.count(f"({slug}.md)"))
        self.assertEqual({}, plan(preview / "models"))

    def test_contributor_does_not_submit_generated_indexes(self):
        index = (self.leaf / "index.md").as_posix()
        doc = (self.leaf / "experience.md").as_posix()
        self.assertFalse(index_only([doc, "models/demo/v1/metadata.json"]))
        self.assertTrue(index_only([index]))
        for generated in (index, "models/index.md"):
            with self.assertRaises(ValueError):
                index_only([doc, generated])

    def test_index_maintenance_cannot_hide_missing_links(self):
        self.add("new")
        with self.assertRaises(ValueError):
            prepare(self.root, self.root.parent / "preview", strict=True)

    def test_version_move_requires_metadata_and_all_original_paths(self):
        old = ["models/old/v1/" + p for p in ("metadata.json", "a/training/cpu-side/fix.md")]
        new = [p.replace("/old/", "/new/") for p in old]
        paths = old + new + ["models/index.md"]
        self.assertTrue(index_only(paths, new, old))
        for incomplete in (new[1:], new[:1], new + ["models/new/v1/a/training/cpu-side/extra.md"]):
            with self.assertRaises(ValueError):
                index_only(paths + incomplete, incomplete, old)
