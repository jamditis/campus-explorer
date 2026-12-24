"""Put the opening poster in a built site: our own renders of the opening view with the trees of summer, autumn and
winter, each in a wide and a tall shape (tools/viewer-test/poster.mjs), from the Release named in poster.json, each checked against the sha256 pinned there.

    python3 poster_fetch.py POSTER_JSON SITE_DIR

Any failure (no network, a missing file, a wrong hash) leaves the poster out with a warning line and exits 0: the
page then shows the plain loading overlay, so a publish never fails on it. To renew the poster: render it with
poster.mjs from a built site of current main, upload the files and their SHA256SUMS as a new Release (tag
poster-YYYYMMDD, not marked latest), and put the new tag and hashes in poster.json.
"""

import hashlib
import json
import os
import sys
import urllib.request

URL = "https://github.com/jamditis/campus-explorer/releases/download/{tag}/{name}"


def fetch(pin, site, get=None):
    """Write each pinned file into site; returns (written, warnings). `get(url) -> bytes` is for tests."""
    get = get or (lambda url: urllib.request.urlopen(url, timeout=30).read())
    got, warnings = {}, []
    for name, want in pin["files"].items():
        try:
            data = get(URL.format(tag=pin["tag"], name=name))
        except Exception as e:  # noqa: BLE001 (any fetch failure leaves the poster out)
            warnings.append(f"{name}: not fetched ({e})")
            continue
        have = hashlib.sha256(data).hexdigest()
        if have != want:
            warnings.append(f"{name}: sha256 {have[:12]} is not the pinned {want[:12]}")
            continue
        got[name] = data
    if warnings:  # all or none: a missing one would show the plain overlay on some screens or days
        return [], warnings
    for name, data in got.items():
        with open(os.path.join(site, name), "wb") as fh:
            fh.write(data)
    mark(site)
    return sorted(got), []


def mark(site):
    """Mark the built page data-poster, so the page asks for the poster only when the build placed it."""
    page = os.path.join(site, "index.html")
    if not os.path.exists(page):
        return
    with open(page, encoding="utf-8") as fh:
        html = fh.read()
    if "<html lang=\"en\">" in html:
        with open(page, "w", encoding="utf-8") as fh:
            fh.write(html.replace("<html lang=\"en\">", "<html lang=\"en\" data-poster>", 1))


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
        print(f"site: opening poster {pin['tag']}: {', '.join(written)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
