"""The west entrance of Reid Hall: the glass front that stands back under the west wing and turns
in three flats toward the white side wall, with its posts, rails and doors, and the stone with the
year beside it.

Pure; a part is (label, [(material key, faces), ...], rods).
"""

import math
from itertools import pairwise

from facade import blocks, words
from facade.lines import Line
from facade.masonry import prism
from facade.mass import upright

from . import digits


def flats(path):
    """The flats of the front from left to right, each a wall line and its length."""
    for p, q in pairwise(path):
        yield Line(p, math.degrees(math.atan2(q[1] - p[1], q[0] - p[0]))), math.dist(p, q)


def slab(line, a, d, z):
    (a0, a1), (z0, z1) = a, z
    return upright(line, [(a0, z0), (a1, z0), (a1, z1), (a0, z1)], d)


def front(plan):
    """One solid of glass between floor and ceiling, with the metal standing before it."""
    v = plan["front"]
    (z0, z1), half, out = v["z"], v["post"][0] / 2, {"frame": [], "sill": [], "door": []}
    out["glass"] = prism([*v["path"], *v["back"]], z0, z1)
    for (line, long), posts in zip(flats(v["path"]), v["posts"], strict=True):
        for a in posts:
            a = min(max(a, half), long - half)
            out["frame"] += slab(line, (a - half, a + half), (-v["post"][1], 0.0), (z0, z1))
        for z, high in v["rails"]:
            out["frame"] += slab(line, (0.02, long - 0.02), (-v["rail"], 0.0), (z, z + high))
    line, long = next(flats(v["path"]))
    d0, d1 = v["doors"][0], v["doors"][-1]
    for a in ((0.02, d0), (d1, long - 0.02)):
        out["sill"] += slab(line, a, (-0.1, 0.0), (z0, v["knee"]))
    e, rods = v["stile"], []
    for a0, a1 in pairwise(v["doors"]):
        a0, a1 = a0 + half + 0.005, a1 - half - 0.005
        for a, z in (((a0, a0 + e), v["leaf"]), ((a1 - e, a1), v["leaf"]),
                     ((a0 + e, a1 - e), (v["leaf"][0], v["leaf"][0] + 0.2)),
                     ((a0 + e, a1 - e), (v["leaf"][1] - 0.1, v["leaf"][1]))):  # fmt: skip
            out["door"] += slab(line, a, (-0.03, 0.0), z)
    middle = v["doors"][1]
    for x in (middle - 0.12, middle + 0.12):
        low, high = ((*line.at(x, -0.09), z) for z in v["pull"])
        rods.append(("coping", 0.014, low, high))
        for z in (v["pull"][0] + 0.04, v["pull"][1] - 0.04):
            rods.append(("coping", 0.01, (*line.at(x, -0.09), z), (*line.at(x, -0.02), z)))
    return out, rods


def stone(plan):
    v = plan["stone"]
    line = Line((v["face"], 0.0), 270)
    a, z = [-u for u in v["u"]], v["z"]
    (x0, x1), (y0, y1) = v["year"]
    return {
        "stone": blocks.box((v["face"] - v["thick"], v["face"] + 0.02), sorted(v["u"]), z),
        "letter": words.word(
            digits.SHAPES,
            line,
            (a[0] + x0, a[0] + x1),
            (z[0] + y0, z[0] + y1),
            (v["thick"] - 0.004, v["thick"] + 0.016),
            v["text"],
            0.14,
        ),
    }


def parts(plan):
    glass, rods = front(plan)
    floor = plan["floor"]
    step = {"sill": blocks.box(floor["s"], floor["u"], floor["z"])}
    return [
        ("_west", list(glass.items()), rods),
        ("_west_floor", list(step.items()), []),
        ("_year_stone", list(stone(plan).items()), []),
    ]
