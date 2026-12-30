"""Rows of houses that the plan holds in one outline, each built as its own house with its own roof,
walls and porch (Glen Ridge nomination 1978-80, entries 289, 295 to 301, 304 and 305), and a garage
that shares an outline with a house. The place of each comes from the aerial and the scan; the
nomination gives storeys, roof form, dormers, porch form and most walls; the pale
blue siding of the house at the avenue, its glazed lean-to and the dark blue of the next are on
street photographs of 2018 (its look names them). UNVERIFIED: the other colours, where
the windows and doors stand, chimneys."""

import build as kit
import houses
import looks
from shapely.geometry import Point

SRC = ["Glen Ridge nomination 1978-80"]
GUESS = ["wall", "trim", "door", "windows", "panes", "frame", "chimneys", "roof", "base"]


def door(at):
    return [at, "door", {"light": 0.5}]


def side_gabled(x0, x1, y0, y1, back, more):
    """A house whose ridge runs along the street, its dormer in the front slope."""
    return {"parts": [[x0, x1, y0, y1, "ridge_x", 6.4, 0.86], *back], "panes": [3, 1, 1, 1]} | more


def dormer(roof, wide, windows):
    return [{"side": "front", "at": 0.5, "wide": wide, "high": 1.45, "back": 0.9, "roof": roof,
             "windows": windows}]  # fmt: skip


SHED = {"kind": "open", "deep": 2.3, "roof": "shed", "posts": "square"}
GARAGE = {"front": {"1": [[0.27, "garage"], [0.73, "garage"]]},
          "left": {"1": []}, "right": {"1": []}, "back": {"1": []}}  # fmt: skip

ROWS = {
    "s-256_-3": [
        {"year": 1910, "front": "n", "wall": ["siding", "#b4c8d0"], "roof": "#a3a5a1",
         "trim": "#ece8dc", "door": "#5a2a26", "returns": True, "panes": [2, 1, 1, 1],
         "parts": [[0.4, 9.2, 2.5, 12, "ridge_y", 6.3, 0.82],
                   [0.385, 4.8, 5.3, 9.1, "ridge_x", 6.6, 0.9],
                   [0.8, 8.7, 12, 14.2, "flat", 3.8, 0]],
         "windows": {"front": {"1": [door(0.22), [0.68, "pair"]], "2": [[0.24, "sash"],
         [0.72, "pair"]],
                               "attic": [[0.5, "pair"]]},
                     "back": {"1": [[0.5, "ribbon", {"w": 6.4, "h": 1.35, "leaves": 7}]],
                              "2": [[0.75, "sash"]], "attic": [[0.5, "sash"]]},
                     "left": {"1": [[0.16, "sash"], [0.42, "sash"], [0.84, "sash"]],
                              "2": [[0.16, "sash"], [0.613, "pair"], [0.84, "sash"]]}},
         "porches": [SHED | {"wide": 7.6}], "chimneys": [[5.4, 9.8, 11.2]]},
        side_gabled(10.6, 18.7, 2.5, 11.7, [[11, 18.3, 11.7, 14.2, "flat", 3.6, 0]],
        {"year": 1915, "front": "n", "wall": ["siding", "#5d7286"], "roof": "#7d8081",
         "trim": "#efece3", "door": "#2f4236", "dormers": dormer("shed", 4.4, 3), "eaves": "rafters",  # noqa: E501
         "windows": {"front": {"1": [door(0.75), [0.3, "triple"]], "2": [[0.24, "sash"],
         [0.76, "sash"]]}},
         "porches": [SHED | {"wide": 7.4, "posts": "pier", "rail": "wall"}], "chimneys":
         [[12.9, 7.6, 11.4]]}),
        {"year": 1911, "front": "n", "wall": ["siding", "#dcd6c4"], "roof": "#4d5259",
         "trim": "#f2f0e8", "door": "#6a3a2a", "returns": True, "panes": [1, 1, 1, 1],
         "walls": {"gable": ["shingles", "#c3bba4"]},
         "parts": [[19.8, 28.1, 2.6, 12.3, "ridge_y", 6.4, 1.0], [20.2, 27.7, 12.3, 14.2,
         "flat", 3.6, 0]],
         "windows": {"front": {"1": [door(0.24), [0.68, "pair"]], "2": [], "attic": [[0.5,
         "pair"]]}},
         "bays": [{"side": "front", "at": a, "wide": 2.5, "deep": 0.75, "floors": [2],
         "hangs": True,
                   "roof": "none"} for a in (0.24, 0.76)],
         "porches": [{"kind": "open", "wide": 7.6, "deep": 2.3, "roof": "hip", "posts": "round"}],
         "chimneys": [[22.4, 8.5, 11.4]]},
        side_gabled(29.2, 37.3, 2.5, 11.7, [[29.6, 36.9, 11.7, 14.2, "flat", 3.6, 0]],
        {"year": 1912, "front": "n", "wall": ["shingles", "#7f8a86"], "roof": "#85888a",
         "trim": "#eeebe2", "door": "#4a2c24", "dormers": dormer("shed", 4.4, 3), "eaves": "rafters",  # noqa: E501
         "windows": {"front": {"1": [door(0.25), [0.7, "triple"]], "2": [[0.24, "sash"],
         [0.76, "sash"]]}},
         "porches": [SHED | {"wide": 7.4}], "chimneys": [[34.3, 7.8, 11.4]]}),
        {"year": 1912, "front": "n", "wall": ["siding", "#dfe1df"], "roof": "#80837e",
         "walls": {"1": ["stucco", "#cfc7b4"]}, "trim": "#f3f2ec", "door": "#33404a",
         "parts": [[39.8, 47.2, 2.6, 11.7, "gambrel_y", 5.95, 1.33], [39.9, 47.1, 11.7,
         13.9, "flat", 5.6, 0]],
         "dormers": [{"side": "right", "at": 0.45, "wide": 4.0, "high": 1.5, "back": 0.7, "roof": "shed",  # noqa: E501
                      "windows": 2},
                     {"side": "left", "at": 0.45, "wide": 4.0, "high": 1.5, "back": 0.7, "roof": "shed",  # noqa: E501
                      "windows": 2}],
         "windows": {"front": {"1": [door(0.24), [0.68, "pair"]], "2": [[0.27, "sash"],
         [0.73, "sash"]],
                               "attic": [[0.5, "pair"]]}},
         "porches": [{"kind": "open", "wide": 6.7, "deep": 2.3, "roof": "hip", "posts": "square"}],
         "chimneys": []},
    ],
    "s-316_-17": [
        side_gabled(9.4, 16.3, 0.4, 10.7, [],
        {"year": 1914, "front": "n", "wall": ["siding", "#b7b39f"], "roof": "#565b5e",
         "trim": "#edeae0", "door": "#5a2a26", "dormers": dormer("shed", 3.8, 2),
         "pier": ["stucco", "#b7b39f"],
         "windows": {"front": {"1": [door(0.25), [0.7, "pair"]], "2": [[0.25, "sash"],
         [0.75, "sash"]]}},
         "porches": [{"kind": "open", "wide": 6.2, "deep": 2.4, "roof": "hip", "posts": "pier",
                      "rail": "wall"}], "chimneys": [[13.4, 6.2, 11.6]]}),
        {"year": 1914, "front": "n", "wall": ["siding", "#e2e0d6"], "roof": "#40444b", "trim": "#f3f2ec",  # noqa: E501
         "door": "#3b2d24", "panes": [1, 1, 1, 1],
         "parts": [[0.4, 8.1, 0.4, 10.7, "ridge_y", 6.25, 1.05]],
         "windows": {"front": {"1": [door(0.26), [0.7, "pair"]], "2": [[0.2, "sash"]],
                               "attic": [[0.5, "vent"]]}},
         "bays": [{"side": "front", "at": 0.62, "wide": 2.9, "deep": 0.8, "floors": [2],
         "hangs": True,
                   "roof": "gable"}],
         "porches": [{"kind": "enclosed", "wide": 6.9, "deep": 2.4, "roof": "shed"}],
         "chimneys": [[4.9, 6.7, 11.6]]},
    ],
    "s-321_18": [
        side_gabled(13.4, 21.3, 1.4, 12.2, [],
        {"year": 1919, "front": "s", "wall": ["shingles", "#a39479"], "roof": "#7c7f80",
         "trim": "#ece8dc", "door": "#2f4236", "dormers": dormer("shed", 4.2, 3), "eaves": "rafters",  # noqa: E501
         "windows": {"front": {"1": [[0.3, "triple"], door(0.74)], "2": [[0.24, "sash"],
         [0.76, "sash"]]}},
         "porches": [SHED | {"wide": 7.2, "posts": "pier", "rail": "wall"}], "chimneys":
         [[19.8, 7.3, 11.6]]}),
        side_gabled(22.4, 30.3, 1.4, 12.2, [],
        {"year": 1919, "front": "s", "wall": ["shingles", "#c9cbc4"], "roof": "#6f7274",
         "trim": "#f1efe8", "door": "#33404a", "dormers": dormer("gable", 2.6, 2),
         "windows": {"front": {"1": [[0.3, "triple"], door(0.74)], "2": [[0.24, "sash"],
         [0.76, "sash"]]}},
         "porches": [SHED | {"wide": 7.2}], "chimneys": [[29.0, 8.6, 11.2]]}),
    ],
    "s-406_12": [
        {"year": 1906, "front": "s", "wall": ["siding", "#d3d8d6"], "roof": "#4f5153", "trim": "#f2f1eb",  # noqa: E501
         "door": "#5a2a26", "panes": [1, 1, 1, 1],
         "parts": [[10.6, 19.5, 4.1, 11.4, "hip", 6.3, 1.0], [19.5, 25.3, 3.3, 8.3,
         "flat", 3.9, 0]],
         "dormers": [{"side": "front", "at": 0.5, "wide": 2.6, "high": 1.3, "back": 0.9, "roof": "hip",  # noqa: E501
                      "windows": 2}],
         "windows": {"front": {"1": [door(0.25), [0.7, "pair"]], "2": [[0.25, "sash"],
         [0.75, "sash"]]}},
         "porches": [{"kind": "open", "wide": 6.6, "deep": 2.3, "roof": "hip", "posts": "square"}],
         "chimneys": [[14.7, 9.4, 11.0]]},
        {"year": 1920, "front": "s", "wall": ["siding", "#d3d8d6"], "roof": "#5b5d5e", "trim": "#f2f1eb",  # noqa: E501
         "parts": [[42.6, 49.4, 3.0, 11.4, "hip", 2.5, 0.4]], "dormers": [], "chimneys": [],
         "porches": [{"kind": "none"}], "windows": GARAGE},
    ],
}  # fmt: skip
IDS = tuple(ROWS)


class Flush(houses.House):
    """A house whose left side has a gabled wall dormer in the plane of the wall: the eaves of the
    main roof stop on both sides of it."""

    def roof(self, p):
        wing = next(q for q in self.parts if q.kind == "ridge_x")
        if p is not self.main:
            super().roof(p)
            return
        a, b = wing.y0 + houses.OVER, wing.y1 - houses.OVER  # the dormer's cheeks
        for y0, y1, bare in ((p.y0, a, "n"), (b, p.y1, "s"), (a, b, "snw")):
            q = houses.Part([p.x0, p.x1, y0, y1, p.kind, p.low, p.rise])
            q.over = p.over | dict.fromkeys(bare, 0.0)
            q.next = {s: [] if s in "ew" or s in bare else p.next[s] for s in houses.SIDES}
            if "w" in bare:
                q.planes = lambda: self.behind(p, a, b)
            self.solids.append(q)  # so that it gets its returns
            super().roof(q)
            self.solids.remove(q)
        wall = p.x0 + houses.OVER
        for y, way in ((a, 1), (b, -1)):  # the cut ends of the eaves
            low = p.low - houses.EDGE
            self.face([(p.x0, y, low), (wall, y, low), (wall, y, p.z(wall, y)),
                       (p.x0, y, p.low)][::-way], "trim")  # fmt: skip

    @staticmethod
    def behind(p, a, b):
        wall, mid = p.x0 + houses.OVER, (p.x0 + p.x1) / 2
        return [
            [(wall, a), (mid, a), (mid, b), (wall, b)],
            [(mid, a), (p.x1, a), (p.x1, b), (mid, b)],
        ]


def build(m, p):
    road = p.shape("road")
    for b in p.d["buildings"]:
        for says in ROWS.get(b["id"], ()):
            look = {"src": SRC, "unverified": GUESS, "dormers": []} | says
            bare = {k: v for k, v in b.items() if k not in ("says", "usual", "given", "dormers")}
            row = looks.shaped(bare, look, says["year"])
            kind = (
                Flush
                if any(r[4] == "ridge_x" and r[0] < 1 for r in says["parts"])
                else houses.House
            )
            home = kind(m, row, looks.home_mats(row, look), p.z,
                                lambda x, y: road.distance(Point(x, y)))  # fmt: skip
            with m.inferred(looks.guessed(row, look).__contains__):
                home.build(p.own.detail(kit.Polygon(b["body"][0][0])))
