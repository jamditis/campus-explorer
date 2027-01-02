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
    "1202455691": "Bloomfield Municipal Building",
    "1126027208": "Bloomfield Civic Center",
    "1075610646": "Children's Library",
    "786603408": "Bloomfield Post Office",  # the letters over its columns
}
ALSO = {"1202455691": "Bloomfield Town Hall"}  # bloomfieldtwpnj.com/m/faq
MIDDLE = {  # where the outline on the map takes in more than the building of that name
    "1202455691": (156.0, -550.0),  # the police headquarters too
}
# What a place is, for the viewer's table of kinds (viewer/labels-math.js): a word in its name,
# written large or small, else the map's own, but for church and school: on the map a parish hall
# and an office are that too.
USE = {"college": "college", "library": "library", "fire_station": "firehouse",
       "government": "townhall"}  # fmt: skip
USES = (("church", "church"), ("school", "school"), ("library", "library"), ("college", "college"),
        ("municipal building", "townhall"))  # fmt: skip
# The point of the street or walk before the main front, in the plan's frame, after the module that
# draws the front.
FOOT = {
    "1071175226": (84.3, 226.5),  # churchgreen.py
    "1289161184": (25.0, 103.1),  # parkchurch.py
    "1238417689": (3.4, -84.1),  # sacredheart.py
    "1071175227": (-5.0, -5.0),  # the court between the two library houses (esplanade.py)
    "1288160285": (138.0, -301.0),  # westminster.py
    "1231077357": (-67.0, 308.5),  # Broad Street
    "1202455691": (144.7, -517.0),  # cityhall.py
    "1075610646": (9.0, 21.0),  # the walk before the Children's Library's front
    "786595801": (115.0, -179.0),  # quad.py: the stone front to the lawn
    "Bloomfield station": (-191.8, -419.2),  # station.py
    "Bloomfield Town Green": (45.0, -70.0),  # its narrow end, toward the middle of the town
}
# Where a walker stands for a place too wide for FOOT, which ends 24 m from its middle.
STAND = {
    "Bloomfield Police Headquarters": (178.6, -512.6),  # before the front with its name
}
# When it was built, as the page named with it says.
BUILT = {
    "1071175226": (
        "from 1797",
        "https://nj.gov/dca/njht/funded/sitedetails/bloomfieldpresby.shtml",
    ),
    "Bloomfield station": ("1912", "https://npgallery.nps.gov/AssetDetail/NRIS/84002631"),
}


def area_and_middle(ring):
    twice = x = y = 0.0
    for (ax, ay), (bx, by) in zip(ring, ring[1:] + ring[:1], strict=True):
        cross = ax * by - bx * ay
        twice, x, y = twice + cross, x + (ax + bx) * cross, y + (ay + by) * cross
    return abs(twice) / 2, x / (3 * twice), y / (3 * twice)


def more(use, key, move):
    """What a place has beside its name and spot, where it is known: `use`, `foot`, `stand`,
    `built`."""
    foot, stand, built = FOOT.get(key), STAND.get(key), BUILT.get(key)
    at, on = (
        q and {"x": round(q[0] + move[0], 1), "z": round(-q[1] - move[1], 1)} for q in (foot, stand)
    )
    when = built and {"year": built[0], "source": built[1]}
    return {k: v for k, v in (("use", use), ("foot", at), ("stand", on), ("built", when)) if v}


def places(buildings, stations, move, crossings=(), parks=(), halls=()):
    """`stations`, `crossings` and `parks`: name, x, y, ground. `halls`, parts of one outline with
    names of their own, and grounds that have no outline: name, kind, x, y, ground, radius. `move`:
    from the plan's frame to the campus's (x, y). `floor`: the ground there, for a view that goes to
    a square that has not come yet. `use`: what it is. `foot`: the street or walk before its front.
    `built`: year, source."""
    out = []
    for b in buildings:
        name = NAMED.get(b["id"]) or SPELLED.get(b.get("name"), b.get("name"))
        known = b["id"] in NAMED or b.get("use") in CIVIC
        if not name or not (known or WORDS.search(name)):
            continue
        use = next((u for w, u in USES if w in name.lower()), None) or USE.get(b.get("use"))
        size, x, y = area_and_middle([tuple(q) for q in b["body"][0][0]])
        x, y = MIDDLE.get(b["id"], (x, y))
        out.append({"name": name, "kind": "building", "x": round(x + move[0], 1),
                    "z": round(-y - move[1], 1), "floor": b["low"],
                    "r": round(math.sqrt(size / math.pi), 1),
                    "osm": f"way/{b['id']}", **more(use, b['id'], move)})  # fmt: skip
        if b["id"] in ALSO:  # found by that name too
            out[-1]["tags"] = {"alt_name": ALSO[b["id"]]}
    for kind, rows in (("station", stations), ("intersection", crossings), ("landmark", parks)):
        for name, x, y, z in rows:
            use = "park" if kind == "landmark" else None
            out.append({"name": name, "kind": kind, "x": x + move[0], "z": -y - move[1],
                        "floor": z, "r": 60 if kind == "landmark" else 30,
                        **more(use, name, move)})  # fmt: skip
            if kind == "landmark":  # found by the word too
                out[-1]["tags"] = {"alt_name": "park"}
    for name, kind, x, y, z, r in halls:
        out.append({"name": name, "kind": kind, "x": round(x + move[0], 1),
                    "z": round(-y - move[1], 1), "floor": z, "r": r,
                    **more(None, name, move)})  # fmt: skip
    return sorted(out, key=lambda p: (p["name"], p["x"]))
