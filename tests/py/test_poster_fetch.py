"""The opening poster's fetch: both files with the pinned hashes, or none, and never an error."""

import hashlib
import json
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools" / "web-export"))

import poster_fetch  # noqa: E402

WIDE, TALL = b"wide image", b"tall image"
OLD = {"poster-wide.webp": WIDE, "poster-tall.webp": TALL}
WINTER = {"poster-winter-wide.webp": b"bare wide", "poster-winter-tall.webp": b"bare tall"}


def pin(**stills):
    return {
        trees: {
            "tag": f"poster-{trees}",
            "files": {n: hashlib.sha256(d).hexdigest() for n, d in files.items()},
        }
        for trees, files in stills.items()
    }


def server(files):
    def get(url):
        name = url.rsplit("/", 1)[1]
        if name not in files:
            raise OSError("404")
        return files[name]

    return get


class PosterFetch(unittest.TestCase):
    def run_fetch(self, pins, files):
        with tempfile.TemporaryDirectory() as d:
            (Path(d) / "index.html").write_text('<!DOCTYPE html>\n<html lang="en">\n')
            written, warnings = poster_fetch.fetch(pins, d, server(files))
            got = {f.name: f.read_bytes() for f in Path(d).iterdir() if f.suffix == ".webp"}
            self.assertEqual(sorted(got), written)
            return got, warnings, (Path(d) / "index.html").read_text()

    def test_each_still_under_its_trees_whatever_the_release_calls_it(self):
        got, warnings, page = self.run_fetch(pin(summer=OLD, winter=WINTER), {**OLD, **WINTER})
        self.assertEqual(got["poster-summer-wide.webp"], WIDE)
        self.assertEqual(got["poster-winter-tall.webp"], b"bare tall")
        self.assertEqual((len(got), warnings), (4, []))
        self.assertIn('<html lang="en" data-poster="summer winter">', page)

    def test_wrong_hash_or_missing_file_leaves_out_both_shapes_of_those_trees_only(self):
        for files in (
            {**OLD, **WINTER, "poster-winter-wide.webp": b"other"},
            {**OLD, "poster-winter-tall.webp": b"bare tall"},
        ):
            got, warnings, page = self.run_fetch(pin(summer=OLD, winter=WINTER), files)
            self.assertEqual(sorted(got), ["poster-summer-tall.webp", "poster-summer-wide.webp"])
            self.assertEqual(len(warnings), 1)
            self.assertIn('data-poster="summer"', page)

    def test_page_not_marked_without_a_still(self):
        got, warnings, page = self.run_fetch(pin(summer=OLD), {})
        self.assertEqual((got, len(warnings)), ({}, 2))
        self.assertNotIn("data-poster", page)

    def test_the_pins_of_the_repository_have_both_shapes(self):
        pins = json.loads((ROOT / "tools/web-export/poster.json").read_text())
        for trees, still in pins.items():
            self.assertIn(trees, ("summer", "autumn", "winter"))
            self.assertEqual(
                sorted(poster_fetch.shape(n) for n in still["files"]), ["tall", "wide"]
            )


if __name__ == "__main__":
    unittest.main()
