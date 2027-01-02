"""The names of Bloomfield's places for the viewer's labels and its search (pure): the college's
buildings, churches, schools, libraries, the town's houses, the post office and both stations, as
on OpenStreetMap or on their fronts; the town green and The Glen; and Six Points, the crossing in
the middle of the town. Shops and offices are left out: they change."""

import math
import re

CIVIC = {"college", "church", "school", "library", "fire_station", "government"}
WORDS = re.compile(r"\b(Library|Church|School|Arts Center|Gymnasium|Hall|Headquarters)\b")
SPELLED = {
    "Office of Instituional Advancement": "Office of Institutional Advancement",
    "Library": "College library",
}
NAMED = {  # buildings whose name stands on the map's point or grounds, not on their outline
    "1231077357": "Bloomfield High School",
    "1238387564": "Union Baptist Church",  # the white church; the garage beside it is no church
    "1238417689": "Sacred Heart Church",
    "1126027208": "Bloomfield Civic Center",
    "1075610646": "Children's Library",
    "786603408": "Bloomfield Post Office",  # the letters over its columns
}


def area_and_middle(ring):
    twice = x = y = 0.0
    for (ax, ay), (bx, by) in zip(ring, ring[1:] + ring[:1], strict=True):
        cross = ax * by - bx * ay
        twice, x, y = twice + cross, x + (ax + bx) * cross, y + (ay + by) * cross
    return abs(twice) / 2, x / (3 * twice), y / (3 * twice)


def places(buildings, stations, move, crossings=(), parks=(), halls=()):
    """`stations`, `crossings` and `parks`: name, x, y, ground. `halls`, parts of one outline with
    names of their own, and grounds that have no outline: name, kind, x, y, ground, radius.
    `move`: from the plan's frame to the campus's (x, y). `floor`: the ground
    there, for a view that goes to a square that has not come yet."""
    out = []
    for b in buildings:
        name = NAMED.get(b["id"]) or SPELLED.get(b.get("name"), b.get("name"))
        if not name or not (b["id"] in NAMED or b.get("use") in CIVIC or WORDS.search(name)):
            continue
        size, x, y = area_and_middle([tuple(q) for q in b["body"][0][0]])
        out.append({"name": name, "kind": "building", "x": round(x + move[0], 1),
                    "z": round(-y - move[1], 1), "floor": b["low"],
                    "r": round(math.sqrt(size / math.pi), 1),
                    "osm": f"way/{b['id']}"})  # fmt: skip
    for kind, rows in (("station", stations), ("intersection", crossings), ("landmark", parks)):
        for name, x, y, z in rows:
            out.append({"name": name, "kind": kind, "x": x + move[0], "z": -y - move[1],
                        "floor": z, "r": 60 if kind == "landmark" else 30})  # fmt: skip
            if kind == "landmark":  # found by the word too
                out[-1]["tags"] = {"alt_name": "park"}
    for name, kind, x, y, z, r in halls:
        out.append({"name": name, "kind": kind, "x": round(x + move[0], 1),
                    "z": round(-y - move[1], 1), "floor": z, "r": r})  # fmt: skip
    return sorted(out, key=lambda p: (p["name"], p["x"]))
