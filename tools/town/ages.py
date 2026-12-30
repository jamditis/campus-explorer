"""How old the newest picture of each building is, the oldest first: what only an old picture shows
may be gone. Later pictures of a street are checked against this list.

usage: python tools/town/ages.py PLACE_DIR [YEAR [STREET ...]]

Lists the looks whose newest source is of YEAR (2025) or before, of the named streets alone where
some are given (buildings within 35 m of one)."""

import json
import re
import sys
from pathlib import Path

from shapely.geometry import LineString, Polygon

NEAR = 35.0


def newest(look):
    """The year of the newest source of a look; 0 when none has a year."""
    text = " ".join(map(str, look.get("src", ())))
    return max(map(int, re.findall(r"\b(19\d\d|20\d\d)\b", text)), default=0)


def rows(folder, year=2025, names=()):
    """[(year, square, id, street or "", sources)]."""
    folder = Path(folder)
    at = {b["id"]: Polygon(b["body"][0][0])
          for b in json.loads((folder / "plan.json").read_text())["buildings"]}  # fmt: skip
    streets = json.loads((folder / "streets.json").read_text())["streets"]
    lines = [(s["name"], LineString(s["line"])) for s in streets if s["name"] in names]
    out = []
    for f in sorted((folder / "looks").glob("*.json")):
        for key, look in json.loads(f.read_text()).items():
            if not isinstance(look, dict) or not look.get("src") or newest(look) > year:
                continue
            by = [(g.distance(at[key]), n) for n, g in lines] if key in at else []
            far, street = min(by, default=(0 if not names else NEAR + 1, ""))
            if far <= NEAR:
                out.append((newest(look), f.stem, key, street, look["src"]))
    return sorted(out, key=lambda r: r[:3])


if __name__ == "__main__":
    folder, *rest = sys.argv[1:]
    for r in rows(folder, *([int(rest[0]), rest[1:]] if rest else [])):
        print(*r[:4], "; ".join(map(str, r[4]))[:90], sep=" | ")
