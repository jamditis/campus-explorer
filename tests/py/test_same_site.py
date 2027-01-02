"""tools/ci/same_site.py: two sites are the same but for the time in the manifest."""

import json
import pathlib
import sys
import tempfile
import unittest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2] / "tools" / "ci"))

from same_site import MANIFEST, differences  # noqa: E402


class SameSite(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)

    def site(self, name, exported="today", **files):
        root = pathlib.Path(self.tmp.name) / name
        (root / MANIFEST).parent.mkdir(parents=True)
        (root / MANIFEST).write_text(json.dumps({"exported": exported, "tiles": [1]}))
        for file, text in files.items():
            (root / file).write_text(text)
        return root

    def test_only_the_time_may_differ(self):
        a, b = self.site("a", a="1"), self.site("b", exported="later", a="1")
        self.assertEqual(differences(a, b), [])

    def test_a_changed_and_a_missing_file_show(self):
        a, b = self.site("a", a="1", b="1"), self.site("b", a="2", c="1")
        self.assertEqual(differences(a, b), [f"only in {a}: b", f"only in {b}: c", "differs: a"])

    def test_the_rest_of_the_manifest_counts(self):
        a, b = self.site("a"), self.site("b")
        (b / MANIFEST).write_text(json.dumps({"exported": "today", "tiles": [2]}))
        self.assertEqual(differences(a, b), [f"differs: {MANIFEST}"])


if __name__ == "__main__":
    unittest.main()
