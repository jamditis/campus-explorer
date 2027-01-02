#!/usr/bin/env python3
"""Whether two built sites hold the same files, byte for byte (.github/workflows/site-cache.yml).

Only the time of the build in models/main/manifest.json (`exported`) may differ.
    python3 tools/ci/same_site.py SITE OTHER
"""

import filecmp
import json
import pathlib
import sys

MANIFEST = "models/main/manifest.json"


def files(site):
    return {p.relative_to(site).as_posix() for p in site.rglob("*") if p.is_file()}


def manifest(site):
    data = json.loads((site / MANIFEST).read_text())
    data.pop("exported", None)
    return data


def differences(a, b):
    """One line for each file that only one site has or that differs."""
    a, b = pathlib.Path(a), pathlib.Path(b)
    here, there = files(a), files(b)
    out = [f"only in {a}: {f}" for f in sorted(here - there)]
    out += [f"only in {b}: {f}" for f in sorted(there - here)]
    for f in sorted(here & there):
        if filecmp.cmp(a / f, b / f, shallow=False):
            continue
        if f != MANIFEST or manifest(a) != manifest(b):
            out.append(f"differs: {f}")
    return out


if __name__ == "__main__":
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    found = differences(*sys.argv[1:])
    print("\n".join(found) or f"same: {len(files(pathlib.Path(sys.argv[1])))} files")
    sys.exit(1 if found else 0)
