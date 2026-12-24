"""Put the opening posters in a built site: our own renders of the opening view (tools/viewer-test/poster.mjs) as
poster-<trees>-wide.webp and poster-<trees>-tall.webp, <trees> summer, autumn or winter. poster.json names for each of
these the Release they are in and the sha256 of both files, whose names there end in wide.webp and tall.webp.

    python3 poster_fetch.py POSTER_JSON SITE_DIR

The page is marked data-poster="summer winter" with the trees that are there, and shows a still only on the days when
the trees look like it. Any failure (no network, a missing file, a wrong hash) leaves that still out with a warning line
and exits 0: the page then shows the plain loading overlay, so a publish never fails on it. To renew the posters: render
them with poster.mjs from a built site of current main, upload the files and their SHA256SUMS as a new Release (tag
poster-YYYYMMDD, not marked latest), and put the new tag and hashes in poster.json.
"""

import hashlib
import json
import os
import sys
import urllib.request

URL = "https://github.com/jamditis/campus-explorer/releases/download/{tag}/{name}"


def shape(name):
    """wide or tall, of a file's name in its Release."""
    return name.removesuffix(".webp").rsplit("-", 1)[1]


def fetch(pins, site, get=None):
    """Write each pinned still into site; returns (written, warnings). `get(url) -> bytes` is for tests."""
    get = get or (lambda url: urllib.request.urlopen(url, timeout=30).read())
    written, warnings, there = [], [], []
    for trees, pin in pins.items():
        got = {}
        for name, want in pin["files"].items():
            try:
                data = get(URL.format(tag=pin["tag"], name=name))
            except Exception as e:  # noqa: BLE001 (any fetch failure leaves the still out)
                warnings.append(f"{trees}: {name}: not fetched ({e})")
                continue
            have = hashlib.sha256(data).hexdigest()
            if have != want:
                warnings.append(
                    f"{trees}: {name}: sha256 {have[:12]} is not the pinned {want[:12]}"
                )
                continue
            got[f"poster-{trees}-{shape(name)}.webp"] = data
        # both or neither: one shape alone would show no still on half the screens
        if len(got) < len(pin["files"]):
            continue
        for name, data in got.items():
            with open(os.path.join(site, name), "wb") as fh:
                fh.write(data)
        written += got
        there.append(trees)
    if there:
        mark(site, there)
    return sorted(written), warnings


def mark(site, there):
    """Mark the built page with the stills that are in place, so that it asks for no other."""
    page = os.path.join(site, "index.html")
    if not os.path.exists(page):
        return
    with open(page, encoding="utf-8") as fh:
        html = fh.read()
    if '<html lang="en">' in html:
        with open(page, "w", encoding="utf-8") as fh:
            fh.write(
                html.replace(
                    '<html lang="en">', f'<html lang="en" data-poster="{" ".join(there)}">', 1
                )
            )


def main():
    pin_path, site = sys.argv[1], sys.argv[2]
    try:
        with open(pin_path, encoding="utf-8") as fh:
            pin = json.load(fh)
    except (OSError, ValueError) as e:
        print(f"site: warning: opening poster left out: {pin_path}: {e}")
        return 0
    written, warnings = fetch(pin, site)
    for w in warnings:
        print(f"site: warning: opening poster left out: {w}")
    if written:
        print(f"site: opening posters: {', '.join(written)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
