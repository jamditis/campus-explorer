"""Rows of houses that the plan holds in one outline, each built as its own house with its own
roof, walls and porch (Glen Ridge nomination 1978-80, entries 289, 295 to 301, 304 and 305). The
place of each comes from the aerial and the scan; the nomination gives storeys, roof form,
dormers, porch form and most walls. The five houses at the avenue: colours, roofs, dormers,
porches, bays, shutters and steps as seen in the street, October 2026; the wide side gable of the
first, its side windows and the gabled end of its porch, the round window of the second and the
white fence are on street photographs of 2018 (their look names them); the front windows and side
bay of the second, and the returned eaves of the third, are on photograph 19 of the nomination.
The two houses in the outline west of them, as seen in the street, October 2026: the eastern with
a red door and an oval glass, the western with a small gable over the door of its closed porch and
white lattice between brick piers below. Roofs, dormers and chimneys of all seven are as seen from
above in Google Earth, by eye, December 2026. The roofs' forms and most chimneys are the aerial's
of 2020.
UNVERIFIED: what each row names as `unverified`."""

import math

import build as kit
import houses
import looks
import porches
from facade import Wall
from shapely.geometry import Point

SRC = ["Glen Ridge nomination 1978-80"]
SEEN = [*SRC, "seen in the street, October 2026"]
ABOVE = "seen from above in Google Earth, by eye, December 2026"
GUESS = ["wall", "trim", "door", "windows", "panes", "frame", "chimneys", "roof", "base"]


def door(at):
    return [at, "door", {"light": 0.5}]


def side_gabled(x0, x1, y0, y1, back, more):
    """A house whose ridge runs along the street, its dormer in the front slope."""
    return {"parts": [[x0, x1, y0, y1, "ridge_x", 6.4, 0.86], *back], "panes": [3, 1, 1, 1]} | more


PALE = {"colors": {"roof": "#b5b8b9"}}


def dormer(roof, wide, windows, at=0.5, more=None):
    return [{"side": "front", "at": at, "wide": wide, "high": 1.45, "back": 0.9, "roof": roof,
             "windows": windows} | (more or {})]  # fmt: skip


SHED = {"kind": "open", "deep": 2.3, "roof": "shed", "posts": "square"}

ROWS = {
    "s-256_-3": [
        {"year": 1910, "front": "n", "wall": ["siding", "#cddbe1"], "roof": "#a19c93",
         "trim": "#f2f4f3", "door": "#c0902f", "returns": True, "panes": [1, 1, 1, 1],
         "src": [*SEEN, ABOVE], "unverified": ["base", "windows"], "shutters": "#f6f7f5",
         "parts": [[0.4, 9.2, 2.5, 12, "ridge_y", 6.3, 0.82],
                   [0.385, 4.8, 3.7, 10.7, "ridge_x", 6.75, 0.86],
                   [0.6, 9.0, 0.2, 2.8, "ridge_x", 3.15, 0.6],
                   [0.8, 8.7, 12, 14.2, "flat", 3.8, 0]],
         "windows": {"front": {"1": [[0.2, "sash"], door(0.58), [0.82, "sash"]],
                               "2": [[0.24, "sash"], [0.76, "sash"]], "attic": []},
                     "back": {"1": [[0.5, "ribbon", {"w": 6.4, "h": 1.35, "leaves": 7}]],
                              "2": [[0.75, "sash"]], "attic": [[0.5, "sash"]]},
                     "left": {"1": [[0.108, "pair", {"w": 1.5, "h": 1.3}],
                                    [0.275, "sash"], [0.478, "small"]],
                              "2": [[0.275, "sash"], [0.813, "sash"]],
                              "attic": [[0.6, "pair"]]}},
         "dormers": [{"side": "front", "at": 0.5, "wide": 3.0, "high": 1.15, "back": 0.8,
                      "roof": "gable", "windows": 3}],
         "porches": [{"kind": "open", "posts": "square", "steps": 0.58, "flight": 1.3,
                      "colors": {"steps": ["concrete", "#4d5155"]}}],
         "chimneys": [[5.4, 9.4, 11.2]]},
        side_gabled(10.6, 18.7, 2.5, 11.7, [[11, 18.3, 11.7, 14.2, "flat", 3.6, 0]],
        {"year": 1915, "front": "n", "wall": ["siding", "#a5c8db"], "roof": "#686d6e",
         "src": [*SEEN, ABOVE], "trim": "#f3f3ee", "door": "#f0efe9", "shutters": "#44566a",
         "dormers": dormer("shed", 4.2, 2, 0.53, PALE), "eaves": "rafters",
         "unverified": ["windows.right", "windows.back", "base"], "panes": [1, 1, 1, 1],
         "windows": {"front": {"1": [[0.33, "sash", {"w": 1.15, "h": 1.7, "sill": 0.6}],
                                     [0.48, "sash", {"w": 0.55, "h": 1.7, "sill": 0.6}],
                                     [0.67, "door", {"light": 0.35}]],
                               "2": [[0.33, "pair"], [0.8, "sash"]]},
                     "left": {"1": [], "2": [[0.22, "round"]], "attic": [[0.45, "sash"]]}},
         "bays": [{"side": "left", "at": 0.3, "wide": 3.2, "deep": 0.6, "floors": [1],
                   "shape": "square", "roof": "none"}],
         "porches": [SHED | {"wide": 7.6, "posts": "box",
                             "colors": {"steps": ["concrete", "#eceeec"]}}],
         "chimneys": [[15.2, 8.0, 11.4]]}),
        {"year": 1911, "front": "n", "wall": ["siding", "#afbdc8"], "roof": "#999d9f",
         "src": [*SEEN, ABOVE], "unverified": ["windows", "panes", "base"],
         "trim": "#f2f3f0", "door": "#dfe2e2", "returns": True, "panes": [1, 1, 1, 1],
         "pents": [{"side": "front", "z": 6.3, "deep": 0.8, "rise": 0.28}],
         "parts": [[19.8, 28.1, 2.6, 12.3, "ridge_x", 6.4, 0.86],
                   [19.81, 28.09, 2.59, 7.45, "ridge_y", 6.4, 1.0],
                   [20.2, 27.7, 12.3, 14.2, "flat", 3.6, 0]],
         "windows": {"front": {"1": [[0.3, "pair"], door(0.77)], "2": [],
                               "attic": [[0.5, "triple"]]}},
         "bays": [{"side": "front", "at": a, "wide": 2.5, "deep": 0.75, "floors": [2],
                   "hangs": True, "roof": "none"} for a in (0.24, 0.76)],
         "porches": [{"kind": "open", "wide": 7.6, "deep": 2.3, "roof": "flat", "posts": "round",
                      "colors": {"steps": ["concrete", "#e6e7e4"]}}],
         "fences": [{"kind": "hedge", "side": "front", "out": 3.7, "high": 1.5, "over": 0.0,
                     "gate": 0.77, "color": "#3c5230"}],
         "chimneys": [[22.4, 8.7, 11.3]]},
        side_gabled(29.2, 37.3, 2.5, 11.7, [[29.6, 36.9, 11.7, 14.2, "flat", 3.6, 0]],
        {"year": 1912, "front": "n", "wall": ["siding", "#b2a987"], "roof": "#5f6467",
         "src": [*SEEN, ABOVE], "unverified": ["trim", "windows", "panes", "frame", "base"],
         "trim": "#eeebe2", "door": "#2f2621",
         "dormers": dormer("shed", 5.2, 3, 0.62, PALE),
         "eaves": "rafters",
         "windows": {"front": {"1": [[0.3, "triple"], door(0.8)], "2": [[0.24, "sash"],
                                                                        [0.76, "sash"]]}},
         "porches": [{"kind": "enclosed", "at": 0.32, "wide": 4.5, "deep": 2.3, "roof": "shed",
                      "steps": False}, SHED | {"at": 0.82, "wide": 2.9,
                                                "colors": {"steps": ["concrete", "#e3dcc8"]}}],
         "chimneys": [[34.4, 8.3, 11.4]]}),
        {"year": 1912, "front": "n", "wall": ["siding", "#c5d6bf"], "roof": "#a3aba0",
         "src": [*SEEN, ABOVE], "unverified": ["windows", "panes", "frame", "base"],
         "trim": "#f5f5f1", "door": "#f1f1ec",
         "parts": [[39.8, 47.2, 2.6, 11.7, "gambrel_y", 5.95, 1.33],
                   [39.9, 47.1, 11.7, 13.9, "flat", 5.6, 0]],
         "dormers": [{"side": "right", "at": 0.5, "wide": 2.4, "high": 1.4, "back": 0.7,
                      "roof": "gable", "windows": 1},
                     {"side": "left", "at": 0.45, "wide": 4.0, "high": 1.5, "back": 0.7,
                      "roof": "shed", "windows": 2, "colors": {"roof": "#4b5054"}}],
         "windows": {"front": {"1": [[0.3, "pair"], door(0.78)], "2": [[0.76, "sash"]],
                               "attic": [[0.28, "small"], [0.5, "small"], [0.72, "small"]]}},
         "bays": [{"side": "front", "at": 0.3, "wide": 2.6, "deep": 0.75, "floors": [2],
                   "hangs": True, "roof": "hip"}],
         "porches": [{"kind": "enclosed", "wide": 6.7, "deep": 2.3, "roof": "hip",
                      "bays": 4, "colors": {"roof": "#4b5054"},
                      "wall": ["boards", "#f3f3ef"], "knee": ["brick", "#eceae4"],
                      "flight": 1.2}],
         "chimneys": [[43.6, 10.6, 11.6]]},
    ],
    "s-316_-17": [  # the eastern house, then the western one
        side_gabled(9.4, 16.3, 0.4, 10.7, [],
        {"year": 1914, "front": "n", "wall": ["siding", "#efebdf"], "roof": "#454c55",
         "src": [*SEEN, ABOVE], "unverified": ["windows.right", "windows.back", "windows.left"],
         "trim": "#f4f4f0", "door": "#a5302c", "dormers": dormer("shed", 3.8, 2),
         "base": ["block", "#8f9191"], "panes": [1, 1, 1, 1], "chimneys": [],
         "windows": {"front": {"1": [door(0.2), [0.66, "pair"]],
                               "2": [[0.26, "pair"], [0.74, "pair"]]},
                     "left": {"1": 2, "2": 2, "attic": 1}},
         "porches": [{"kind": "open", "wide": 6.2, "deep": 2.4, "roof": "hip", "posts": "square",
                      "rail": False, "colors": {"trim": "#b08d63"}}]}),
        {"year": 1914, "front": "n", "wall": ["shingles", "#bfa984"], "roof": "#5d534b",
         "src": [*SEEN, ABOVE], "unverified": ["windows.right", "windows.back", "windows.left"],
         "trim": "#f3f2ec", "door": "#f1f0ea", "panes": [1, 1, 1, 1],
         "base": ["brick", "#8a4b3c"], "dormers": [],
         "parts": [[0.4, 8.1, 0.4, 10.7, "ridge_y", 6.25, 1.05]],
         "windows": {"front": {"1": [door(0.17), [0.62, "pair"]], "2": [[0.2, "sash"]],
                               "attic": [[0.5, "sash"]]}},
         "bays": [{"side": "front", "at": 0.64, "wide": 2.9, "deep": 0.8, "floors": [2],
                   "shape": "square", "hangs": True, "roof": "gable"}],
         "porches": [{"kind": "enclosed", "wide": 6.9, "deep": 2.4, "roof": "shed",
                      "glazing": "picture", "bays": 3,
                      "colors": {"steps": ["boards", "#f0f0ec"]}}],
         "chimneys": []},
    ],
    "s-321_18": [  # the eastern house, then the western one
        side_gabled(13.4, 20.3, 1.4, 12.2, [],
        {"year": 1919, "front": "s", "wall": ["shingles", "#b9c8d2"], "roof": "#6f7478",
         "src": [*SEEN, ABOVE], "unverified": ["windows", "panes", "frame", "base"],
         "trim": "#f3f3ee", "door": "#f1f1ec", "dormers": dormer("shed", 4.4, 3),
         "eaves": "rafters", "pier": ["shingles", "#b9c8d2"], "chimneys": [],
         "windows": {"front": {"1": [[0.3, "pair"], door(0.76)],
                               "2": [[0.27, "pair"], [0.76, "sash"]]}},
         "porches": [SHED | {"wide": 6.6, "posts": "pier", "rail": "wall",
                             "colors": {"steps": ["concrete", "#e9e8e2"]}}]}),
        side_gabled(23.2, 30.3, 1.4, 12.2, [],
        {"year": 1919, "front": "s", "wall": ["shingles", "#ecebe5"], "roof": "#8a6552",
         "src": [*SEEN, ABOVE], "unverified": ["windows", "panes", "frame", "base"],
         "trim": "#f4f4f0", "door": "#3d4a47", "dormers": dormer("gable", 2.3, 1),
         "windows": {"front": {"1": [door(0.5)], "2": [[0.25, "sash"], [0.76, "sash"]]}},
         "porches": [{"kind": "enclosed", "wide": 6.6, "deep": 2.3, "roof": "shed",
                      "glazing": "picture", "colors": {"steps": ["brick", "#7d4638"]}}],
         "chimneys": [[29.4, 9.7, 11.0]]}),
    ],
    "s-406_12": [
        {"year": 1906, "front": "s", "wall": ["siding", "#dadfdc"], "roof": "#4d555e",
         "src": [*SRC, "aerial 2020", ABOVE, "seen in the street, view of 2020",
                 "seen in the street, October 2026"],
         "unverified": ["windows", "panes", "frame", "base"],
         "trim": "#f2f2ee", "door": "#1f2122", "shutters": "#61727f", "rail": "#1f2122",
         "shut": False,  # none on the glazed porch
         "panes": [1, 1, 1, 1],
         "parts": [[10.6, 19.5, 4.1, 11.4, "hip", 6.3, 1.0], [19.5, 25.3, 3.3, 8.3,
         "flat", 3.9, 0]],
         "dormers": [*({"side": "front", "at": at, "wide": 1.9, "high": 0.75, "back": 1.1,
                        "roof": "eyebrow"} for at in (0.33, 0.67)),
                     {"side": "back", "at": 0.5, "wide": 1.9, "high": 1.2, "back": 0.9, "roof": "hip",  # noqa: E501
                      "windows": 1}],
         "windows": {"front": {"1": [[0.3, "pair"], door(0.76)],
                               "2": [[0.5, "pair", {"shutters": True}]]}},
         "porches": [{"kind": "enclosed", "wide": 6.6, "deep": 2.3, "roof": "flat",
                      "glazing": "picture", "bays": 1, "flight": 1.4,
                      "colors": {"steps": ["brick", "#8c4a3b"], "roof": "#3c4146"}}],
         "fences": [{"kind": "board", "side": "right", "out": 1.4, "high": 1.8,
                     "color": "#6f5642"}],
         "chimneys": [[14.7, 9.4, 11.0]]},
    ],
}  # fmt: skip
IDS = tuple(ROWS)
FENCE = [(-231.9, 8.6), (-221.9, -10.6), (-235.4, -15.5)]  # white boards round the yard: aerial


class Corner(houses.House):
    """The house at the avenue: its roof slopes to the street too, and the gable over its left side
    stands in the plane of the wall, the eaves running on under it as a narrow pent roof."""

    def __init__(self, *args):
        super().__init__(*args)
        p = self.main
        mid, w = (p.x0 + p.x1) / 2, (p.x1 - p.x0) / 2
        p.z = lambda x, y: p.low + p.rise * min(x - p.x0, p.x1 - x, y - p.y0)
        e, f = (mid, p.y0 + w), (mid, p.y1)
        a, b, c, d = (p.x0, p.y0), (p.x1, p.y0), (p.x1, p.y1), (p.x0, p.y1)
        p.planes = lambda: [[a, b, e], [b, c, f, e], [d, a, e, f]]

    def roof(self, p):
        if p is self.main:
            p.over["w"] = houses.OVER  # the kit takes the eaves beside so wide a gable
        super().roof(p)
        if p.kind == "ridge_x" and p.low < 4:  # the porch: its gable ends over the beam
            for s in "we":
                a, b = p.side(s)
                q = p.ridge(a, b)
                self.face([(*a, p.low - 0.1), (*b, p.low - 0.1), (*b, p.z(*b)), (*q, p.z(*q)),
                           (*a, p.z(*a))], "wall")  # fmt: skip


def lean_to(home):
    """The low shed roof over the second house's box bay."""
    q = home.look["bays"][0]
    s = home.side_named(q["side"])
    (lo, hi), p = home.extent[s], home.main
    a, b = p.side(s)
    w = Wall(home.m, home.xy(*a), home.xy(*b), home.mats)
    t = lo + (hi - lo) * q["at"] - home.line(p, s)[0]
    porches.house_roof(w, t - q["wide"] / 2 - 0.15, t + q["wide"] / 2 + 0.15, q["deep"] + 0.2,
                       home.low + home.base + home.storey(p) - 0.05, "shed", 0.4)  # fmt: skip


def tall_chimney(h):
    """The chimney outside the left wall of the eastern house on Clark Street, from the ground up;
    its place along the wall is the aerial's of 2020."""
    x, y = h.main.side("e")[0][0] + 0.28, 9.1
    c = h.xy(x, y)
    h.m.box(c, h.u, (0.32, 0.45), h.ground(*c) - 0.3, h.low + 11.4, h.mats["chimney"])


def two_tone(h):
    """The lower half of the closed porch's door is white (seen in the street, October 2026)."""
    p = next(q for q in h.parts if q not in h.solids)
    w = Wall(h.m, h.xy(p.x1 - 0.25, p.y1 - 0.25), h.xy(p.x0 + 0.25, p.y1 - 0.25), h.mats)
    z = h.low + h.base
    w.flat(w.len / 2 - 0.45, w.len / 2 + 0.45, z + 0.04, z + 0.92, "trim", 0.07)


def closed_porch(h):
    """The closed porch of a house as seen in the street: its one wide pane parted into three white
    sashes with small panes above, a black flower box, a dark roof edge, an oval glass in the black
    door and brick cheeks beside the steps. UNVERIFIED: their sizes."""
    s, p = h.head, next(q for q in h.parts if q not in h.solids)
    x0, x1, y0, y1 = (k + e for k, e in zip((p.x0, p.x1, p.y0, p.y1), (0.25, -0.25) * 2,
                                            strict=True))  # fmt: skip
    a, b = {"s": ((x0, y0), (x1, y0)), "e": ((x1, y0), (x1, y1)), "n": ((x1, y1), (x0, y1)),
            "w": ((x0, y1), (x0, y0))}[s]  # fmt: skip
    w = Wall(h.m, h.xy(*a), h.xy(*b), h.mats)
    t, half = h.groups[0]
    t -= h.sign(s) * (a[0] if s in "sn" else a[1])
    z = h.low + h.base
    c, d, low, top = 0.225, t - half - 0.225, z + 0.75, z + 2.2  # the kit's pane (porches.walls)
    each = (d - c) / 3
    o = -0.03 if h.fine > 1 else 0.05  # seldom seen from near, the kit lays it all on the wall
    for k in range(3):
        e, f = c + each * k, c + each * (k + 1)
        for q in (
            (e, e + 0.11, low, top),
            (f - 0.11, f, low, top),
            (e, f, low, low + 0.09),
            (e, f, top - 0.09, top),
            (e, f, (low + top) / 2 - 0.04, (low + top) / 2 + 0.04),
        ):
            w.flat(*q, "trim", o)
        for q in range(1, 4):
            s = e + 0.11 + (each - 0.22) * q / 4
            w.flat(s - 0.015, s + 0.015, (low + top) / 2, top, "trim", o)
        w.flat(e, f, low * 0.23 + top * 0.77, low * 0.23 + top * 0.77 + 0.03, "trim", o)
    w.mats = w.mats | {"box": looks.paint("#1d1f20"), "bloom": looks.paint("#4a6b38"),
                       "cheek": looks.paint("#8c4a3b")}  # fmt: skip
    w.slab(c, d, low - 0.32, low - 0.08, 0.26, "box")
    w.slab(c + 0.05, d - 0.05, low - 0.08, low + 0.08, 0.2, "bloom")
    w.slab(-0.27, w.len + 0.27, h.low + p.low - 0.14, h.low + p.low + 0.03, 0.27, "box")
    for s in (t - 0.95, t + 0.77):
        foot = h.ground(*w.at(s, 0, 0.5)[:2]) - 0.2
        w.slab(s, s + 0.18, foot, max(foot + 0.4, z - 0.3), 0.95, "cheek")
    w.flat(t - 0.48, t + 0.48, z + 0.02, z + 2.08, "door", o)  # over the kit's own leaf
    for r, high, mat, off in ((0.27, 0.62, "trim", o + 0.01), (0.22, 0.57, "glass", o + 0.02)):
        ring = [(t + r * math.cos(math.tau * j / 20), z + 1.22 + high * math.sin(math.tau * j / 20))
                for j in range(20)]  # fmt: skip
        h.m.poly([w.at(*q, off) for q in ring], h.mats[mat])


def oval(h):
    """The oval glass in the red door."""
    p = h.main
    w = Wall(h.m, *(h.xy(*q) for q in p.side(h.head)), h.mats)
    t, z = h.groups[0][0] - h.line(p, h.head)[0], h.low + h.base + 1.25
    for r, high, mat, off in ((0.26, 0.6, "trim", 0.03), (0.2, 0.54, "glass", 0.04)):
        h.m.poly([w.at(t + r * math.cos(k * math.tau / 20), z + high * math.sin(k * math.tau / 20),
                       off) for k in range(20)], h.mats[mat])  # fmt: skip


def small_gable(h):
    """The gable over the closed porch's door, and the lattice between the piers under it."""
    p = next(q for q in h.parts if q not in h.solids)
    lattice = Wall(h.m, h.xy(p.x1 - 0.25, p.y1 - 0.25), h.xy(p.x0 + 0.25, p.y1 - 0.25), h.mats)
    t = h.groups[0][0] + p.x1 - 0.25
    porches.house_roof(lattice, t - 0.85, t + 0.85, 0.7, h.low + p.low - 0.1, "gable", 0.7)
    foot = max(h.ground(*lattice.at(s, 0, 0.3)[:2]) for s in (0.0, lattice.len))
    a, n = t + 0.8, 3
    each = (lattice.len - a) / n
    for k in range(n if h.low + h.base - 0.2 > foot + 0.1 else 0):
        lattice.flat(a + each * k + 0.15, a + each * (k + 1) - 0.15, foot, h.low + h.base - 0.14,
                     "trim", 0.03)  # fmt: skip


def fence(m, p):
    mats = {"white": looks.paint("#eceeed", "metal")}
    for a, b in zip(FENCE, FENCE[1:], strict=False):
        n = math.ceil(math.dist(a, b) / 2.4)
        at = [tuple(q + (r - q) * k / n for q, r in zip(a, b, strict=True)) for k in range(n + 1)]
        for c, d in zip(at, at[1:], strict=False):
            low = min(p.z(*c), p.z(*d))
            for e, f in ((c, d), (d, c)):
                w = Wall(m, e, f, mats)
                w.slab(0, w.len, low - 0.2, low + 1.15, 0.03, "white")
                w.slab(-0.06, 0.06, low - 0.2, low + 1.28, 0.06, "white")


def build(m, p):
    road = p.shape("road")
    fence(m, p)
    for b in p.d["buildings"]:
        for says in ROWS.get(b["id"], ()):
            look = {"src": SRC, "unverified": GUESS, "dormers": []} | says
            bare = {k: v for k, v in b.items() if k not in ("says", "usual", "given", "dormers")}
            row = looks.shaped(bare, look, says["year"])
            kind = Corner if says["year"] == 1910 else houses.House
            home = kind(m, row, looks.home_mats(row, look), p.z,
                        lambda x, y: road.distance(Point(x, y)))  # fmt: skip
            with m.inferred(looks.guessed(row, look).__contains__):
                home.build(p.own.detail(kit.Polygon(b["body"][0][0])))
                if b["id"] == "s-406_12" and home.fine:
                    closed_porch(home)
                if b["id"] == "s-321_18":
                    (two_tone if says["chimneys"] else tall_chimney)(home)
                if b["id"] == "s-316_-17":
                    (oval if says["dormers"] else small_gable)(home)
                if says["year"] == 1915:
                    lean_to(home)
