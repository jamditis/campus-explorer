"""The opening poster's fetch: both files with the pinned hashes, or none, and never an error."""

import hashlib
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools" / "web-export"))

import poster_fetch  # noqa: E402

WIDE, TALL = b"wide image", b"tall image"


def pin(wide=WIDE, tall=TALL):
    return {"tag": "poster-test", "files": {"poster-wide.webp": hashlib.sha256(wide).hexdigest(),
                                            "poster-tall.webp": hashlib.sha256(tall).hexdigest()}}


def server(files):
    def get(url):
        name = url.rsplit("/", 1)[1]
        if name not in files:
            raise OSError("404")
        return files[name]
    return get


class PosterFetch(unittest.TestCase):
    def test_both_files_written(self):
        with tempfile.TemporaryDirectory() as d:
            written, warnings = poster_fetch.fetch(pin(), d, server({"poster-wide.webp": WIDE, "poster-tall.webp": TALL}))
            self.assertEqual(written, ["poster-tall.webp", "poster-wide.webp"])
            self.assertEqual(warnings, [])
            self.assertEqual((Path(d) / "poster-wide.webp").read_bytes(), WIDE)

    def test_page_marked_only_with_the_poster(self):
        with tempfile.TemporaryDirectory() as d:
            (Path(d) / "index.html").write_text('<!DOCTYPE html>\n<html lang="en">\n')
            poster_fetch.fetch(pin(), d, server({"poster-wide.webp": WIDE}))
            self.assertNotIn("data-poster", (Path(d) / "index.html").read_text())
            poster_fetch.fetch(pin(), d, server({"poster-wide.webp": WIDE, "poster-tall.webp": TALL}))
            self.assertIn('<html lang="en" data-poster>', (Path(d) / "index.html").read_text())

    def test_wrong_hash_leaves_both_out(self):
        with tempfile.TemporaryDirectory() as d:
            written, warnings = poster_fetch.fetch(pin(), d, server({"poster-wide.webp": b"other", "poster-tall.webp": TALL}))
            self.assertEqual(written, [])
            self.assertEqual(len(warnings), 1)
            self.assertEqual(list(Path(d).iterdir()), [])

    def test_missing_file_leaves_both_out(self):
        with tempfile.TemporaryDirectory() as d:
            written, warnings = poster_fetch.fetch(pin(), d, server({"poster-wide.webp": WIDE}))
            self.assertEqual(written, [])
            self.assertIn("not fetched", warnings[0])
            self.assertEqual(list(Path(d).iterdir()), [])


if __name__ == "__main__":
    unittest.main()
