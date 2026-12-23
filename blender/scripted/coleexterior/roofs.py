"""Where the roofs of Cole Hall lie. Pure; points are (s, u), heights NAVD88 metres.

The hall is the same on both sides of its middle, so a plane is a height plus the slope times `a`,
the distance from the middle, or times `u`. Each roof is what lies under all of its own planes;
where two roofs meet, the higher one shows, and the valley between them comes by itself. The lip
of the gutter runs where the planes have come down to one level, and the tiles end `edge` before.
"""

import json
from pathlib import Path

_FILE = Path(__file__).parent / "body.json"
_PLAN = json.loads(_FILE.read_text(encoding="utf-8"))["buildings"][0]
MIDDLE, ROOFS = _PLAN["middle"], _PLAN["roofs"]

# plane: (which of a and u it falls along, and whether it rises (1) or falls (-1) with it)
FALL = {
    "south": ("u", 1), "north": ("u", -1), "gable": ("a", -1), "front": ("a", -1),
    "outer": ("a", -1), "inner": ("a", 1), "hip": ("u", -1), "leg": ("a", 1), "foot": ("u", 1),
}  # fmt: skip
# the planes of each roof, and between which values of u it stands where no plane ends it
BODIES = {
    "bar": (("south", "north", "outer"), None),
    "gable": (("gable",), ("bar", "gable")),
    "front": (("front",), ("front", "bar")),
    "wing": (("outer", "inner", "hip", "south"), None),
    "leg": (("outer", "leg", "foot", "hip"), None),
}


def plane(name, a, u):
    """The height of one plane at a place `a` from the hall's middle."""
    along, way = FALL[name]
    return ROOFS["planes"][name] + way * ROOFS["slope"] * (a if along == "a" else u)


def ridge():
    """(u, z) of the main bar's ridge."""
    p, k = ROOFS["planes"], ROOFS["slope"]
    return (p["north"] - p["south"]) / (2 * k), (p["north"] + p["south"]) / 2


def height(s, u):
    """The finished roof at a point: the tiles without their waves, or a wing's flat deck. None
    where there is no roof: beside the eaves, and beyond the gables at the ends."""
    a, best = abs(s - MIDDLE), None
    ends = {**ROOFS["ends"], "bar": ridge()[0]}
    lowest = ROOFS["eave_line"] + ROOFS["slope"] * ROOFS["edge"]
    for planes, run in BODIES.values():
        h = min(plane(p, a, u) for p in planes)
        if h < lowest - 1e-9 or (run and not ends[run[0]] <= u <= ends[run[1]]):
            continue
        h = min(h, ROOFS["deck"])
        best = h if best is None else max(best, h)
    return best
