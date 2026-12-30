"""Rows of houses that the plan holds in one outline, each built as its own house with its own roof,
walls and porch (Glen Ridge nomination 1978-80, entries 289, 295 to 301, 304 and 305), and a garage
that shares an outline with a house. The place of each comes from the aerial and the scan; the
nomination gives storeys, roof form, dormers, porch form and most walls; the pale blue siding of
the house at the avenue with its wide cross gable, side windows, glazed lean-to and gabled porch
end, the blue-green gable of the next with its round window and the white fence at the avenue are on
street photographs of 2018 (their look names them), and so is the open corner of its porch. The
front of the second house, its shingles, porch piers and side bay, and the shingles, returned eaves
and side dormer of the third are on photograph 19 of the nomination. The roofs' colours, the wide
dormers and most chimneys are the aerial's of 2020.
UNVERIFIED: the other colours, where the other windows and the doors stand (`unverified`)."""

import math

import build as kit
import houses
import looks
import porches
from facade import Wall
from shapely.geometry import Point

SRC = ["Glen Ridge nomination 1978-80"]
ROOFED = ["wall", "trim", "door", "windows", "panes", "frame", "base"]  # its roof is the aerial's
GUESS = ["wall", "trim", "door", "windows", "panes", "frame", "chimneys", "roof", "base"]


def door(at):
    return [at, "door", {"light": 0.5}]


def side_gabled(x0, x1, y0, y1, back, more):
    """A house whose ridge runs along the street, its dormer in the front slope."""
    return {"parts": [[x0, x1, y0, y1, "ridge_x", 6.4, 0.86], *back], "panes": [3, 1, 1, 1]} | more


def dormer(roof, wide, windows, at=0.5):
    return [{"side": "front", "at": at, "wide": wide, "high": 1.45, "back": 0.9, "roof": roof,
             "windows": windows}]  # fmt: skip


SHED = {"kind": "open", "deep": 2.3, "roof": "shed", "posts": "square"}
GARAGE = {"front": {"1": [[0.27, "garage"], [0.73, "garage"]]},
          "left": {"1": []}, "right": {"1": []}, "back": {"1": []}}  # fmt: skip

ROWS = {
    "s-256_-3": [
        {"year": 1910, "front": "n", "wall": ["siding", "#bccfd6"], "roof": "#a19c93",
         "trim": "#eef0ee", "door": "#5a2a26", "returns": True, "panes": [1, 1, 1, 1],
         "unverified": ["door", "base"],
         "parts": [[0.4, 9.2, 2.5, 12, "ridge_y", 6.3, 0.82],
                   [0.385, 4.8, 3.7, 10.7, "ridge_x", 6.75, 0.86],
                   [0.6, 9.0, 0.3, 2.8, "ridge_x", 2.38, 0.62],
                   [0.8, 8.7, 12, 14.2, "flat", 3.8, 0]],
         "windows": {"front": {"1": [door(0.37), [0.7, "pair", {"h": 1.1}]],
                               "2": [[0.24, "sash"], [0.72, "pair"]],
                               "attic": [[0.5, "pair"]]},
                     "back": {"1": [[0.5, "ribbon", {"w": 6.4, "h": 1.35, "leaves": 7}]],
                              "2": [[0.75, "sash"]], "attic": [[0.5, "sash"]]},
                     "left": {"1": [[0.09, "pair", {"w": 1.5, "h": 1.3}], [0.23, "sash"],
                                    [0.4, "small"], [0.92, "sash", {"w": 0.9, "h": 1.2}]],
                              "2": [[0.23, "sash"], [0.68, "sash"]],
                              "attic": [[0.5, "pair"]]}},
         "porches": [{"kind": "none"}], "chimneys": [[5.4, 9.4, 11.2]]},
        side_gabled(10.6, 18.7, 2.5, 11.7, [[11, 18.3, 11.7, 14.2, "flat", 3.6, 0]],
        {"year": 1915, "front": "n", "wall": ["shingles", "#9dbfb9"], "roof": "#8d918a",
         "trim": "#efece3", "door": "#dcd8cc", "dormers": dormer("shed", 4.2, 2, 0.53), "eaves": "rafters",  # noqa: E501
         "unverified": ["trim", "door", "frame", "base"], "panes": [1, 1, 1, 1],
         "pier": ["shingles", "#9dbfb9"],
         "windows": {"front": {"1": [[0.33, "sash", {"w": 1.15, "h": 1.7, "sill": 0.6}],
                                     [0.48, "sash", {"w": 0.55, "h": 1.7, "sill": 0.6}],
                                     [0.67, "door", {"light": 0.35}]],
                               "2": [[0.33, "pair"], [0.8, "sash"]]},
                     "left": {"1": [], "2": [[0.22, "round"]], "attic": [[0.45, "sash"]]}},
         "bays": [{"side": "left", "at": 0.3, "wide": 3.2, "deep": 0.6, "floors": [1],
                   "shape": "square", "roof": "none"}],
         "porches": [SHED | {"wide": 7.4, "posts": "pier", "rail": "wall", "bays": 1}], "chimneys":
         [[15.2, 8.0, 11.4]]}),
        {"year": 1911, "front": "n", "wall": ["shingles", "#b3a68c"], "roof": "#565c60",
         "unverified": ROOFED,
         "trim": "#f2f0e8", "door": "#6a3a2a", "returns": True, "panes": [1, 1, 1, 1],
         "pents": [{"side": "front", "z": 6.3, "deep": 0.8, "rise": 0.28}],
         "dormers": [{"side": "left", "at": 0.62, "wide": 1.7, "high": 1.2, "back": 0.9,
                      "roof": "gable", "windows": 1}],
         "parts": [[19.8, 28.1, 2.6, 12.3, "ridge_y", 6.4, 1.0], [20.2, 27.7, 12.3, 14.2,
         "flat", 3.6, 0]],
         "windows": {"front": {"1": [door(0.24), [0.68, "pair"]], "2": [], "attic": [[0.5,
         "pair"]]}},
         "bays": [{"side": "front", "at": a, "wide": 2.5, "deep": 0.75, "floors": [2],
         "hangs": True,
                   "roof": "none"} for a in (0.24, 0.76)],
         "porches": [{"kind": "open", "wide": 7.6, "deep": 2.3, "roof": "hip", "posts": "round"}],
         "chimneys": [[25.2, 8.4, 11.4]]},
        side_gabled(29.2, 37.3, 2.5, 11.7, [[29.6, 36.9, 11.7, 14.2, "flat", 3.6, 0]],
        {"year": 1912, "front": "n", "wall": ["shingles", "#7f8a86"], "roof": "#8b9089",
         "unverified": ROOFED,
         "trim": "#eeebe2", "door": "#4a2c24", "dormers": dormer("shed", 5.2, 3, 0.62), "eaves": "rafters",  # noqa: E501
         "windows": {"front": {"1": [door(0.25), [0.7, "triple"]], "2": [[0.24, "sash"],
         [0.76, "sash"]]}},
         "porches": [SHED | {"wide": 7.4}], "chimneys": [[34.4, 8.3, 11.4]]}),
        {"year": 1912, "front": "n", "wall": ["siding", "#dfe1df"], "roof": "#a0a49c",
         "unverified": ROOFED,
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
        {"year": 1914, "front": "n", "wall": ["siding", "#b7b39f"], "roof": "#50565a",
         "unverified": ROOFED,
         "trim": "#edeae0", "door": "#5a2a26", "dormers": dormer("shed", 3.8, 2),
         "pier": ["stucco", "#b7b39f"],
         "windows": {"front": {"1": [door(0.25), [0.7, "pair"]], "2": [[0.25, "sash"],
         [0.75, "sash"]]}},
         "porches": [{"kind": "open", "wide": 6.2, "deep": 2.4, "roof": "hip", "posts": "pier",
                      "rail": "wall"}], "chimneys": [[12.6, 7.2, 11.6]]}),
        {"year": 1914, "front": "n", "wall": ["siding", "#e2e0d6"], "roof": "#665a4e", "unverified": ROOFED, "trim": "#f3f2ec",  # noqa: E501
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
        side_gabled(13.4, 20.3, 1.4, 12.2, [],
        {"year": 1919, "front": "s", "wall": ["shingles", "#a39479"], "roof": "#7d7c7b",
         "unverified": ROOFED,
         "trim": "#ece8dc", "door": "#2f4236", "dormers": dormer("shed", 4.0, 3), "eaves": "rafters",  # noqa: E501
         "windows": {"front": {"1": [[0.3, "triple"], door(0.74)], "2": [[0.24, "sash"],
         [0.76, "sash"]]}},
         "porches": [SHED | {"wide": 6.4, "posts": "pier", "rail": "wall"}], "chimneys":
         [[19.6, 9.1, 11.4]]}),
        side_gabled(23.2, 30.3, 1.4, 12.2, [],
        {"year": 1919, "front": "s", "wall": ["shingles", "#c9cbc4"], "roof": "#7a7a76",
         "unverified": ROOFED,
         "trim": "#f1efe8", "door": "#33404a", "dormers": dormer("gable", 2.6, 2),
         "windows": {"front": {"1": [[0.3, "triple"], door(0.74)], "2": [[0.24, "sash"],
         [0.76, "sash"]]}},
         "porches": [SHED | {"wide": 6.4}], "chimneys": [[29.4, 9.7, 11.0]]}),
    ],
    "s-406_12": [
        {"year": 1906, "front": "s", "wall": ["siding", "#d3d8d6"], "roof": "#4f5153", "trim": "#f2f1eb",  # noqa: E501
         "unverified": ROOFED,
         "door": "#5a2a26", "panes": [1, 1, 1, 1],
         "parts": [[10.6, 19.5, 4.1, 11.4, "hip", 6.3, 1.0], [19.5, 25.3, 3.3, 8.3,
         "flat", 3.9, 0]],
         "dormers": [{"side": "front", "at": 0.5, "wide": 2.6, "high": 1.3, "back": 0.9, "roof": "hip",  # noqa: E501
                      "windows": 2},
                     {"side": "back", "at": 0.5, "wide": 1.9, "high": 1.2, "back": 0.9, "roof": "hip",  # noqa: E501
                      "windows": 1}],
         "windows": {"front": {"1": [door(0.25), [0.7, "pair"]], "2": [[0.25, "sash"],
         [0.75, "sash"]]}},
         "porches": [{"kind": "open", "wide": 6.6, "deep": 2.3, "roof": "hip", "posts": "square"}],
         "chimneys": [[14.7, 9.4, 11.0]]},
        {"year": 1920, "front": "s", "wall": ["siding", "#d3d8d6"], "roof": "#5b5d5e", "trim": "#f2f1eb",  # noqa: E501
         # the scan alone has it: on the aerial trees and shade hide its place
         "unverified": [*GUESS, "parts", "garage"],
         "parts": [[42.6, 49.4, 3.0, 11.4, "hip", 2.5, 0.4]], "dormers": [], "chimneys": [],
         "porches": [{"kind": "none"}], "windows": GARAGE},
    ],
}  # fmt: skip
IDS = tuple(ROWS)
FENCE = [(-231.9, 8.6), (-221.9, -10.6), (-235.4, -15.5)]  # white boards round the yard: aerial


class Flush(houses.House):
    """A house whose left side has a gabled wall dormer in the plane of the wall: the eaves of the
    main roof stop on both sides of it."""

    def wall(self, p, s, ends, against, detail):
        """The porch is open at the corner toward the avenue, in the half of its end at the street
        and as far along its front."""
        if p.low > 3 or p.kind != "ridge_x" or against or s not in "sw":
            super().wall(p, s, ends, against, detail)
            return
        (a, b), wide = ends, 1.75
        cut = (a[0] + wide, a[1])
        if s == "s":
            super().wall(p, s, [cut, b], against, detail)
            b = cut
        w = Wall(self.m, self.xy(*a), self.xy(*b), self.mats)
        foot = min(self.ground(*self.xy(*e)) for e in ends) - 0.3
        floor, sill, z = self.low + self.base, self.low + self.base + 0.6, self.low
        head = z + min(p.z(*a), p.z(*b))
        c, d = (0.22, w.len) if s == "s" else (w.len * 0.5, w.len - 0.22)
        for w_, turn in ((w, False), (Wall(self.m, self.xy(*b), self.xy(*a), self.mats), True)):
            for e, f, low, high, mat in (
                (c, d, foot, sill, "wall"), (0, c, foot, head, "wall" if s == "w" else "trim"),
                (d, w.len, foot, head, "trim"), (c, d, head - 0.16, head, "trim"),
            ):  # fmt: skip
                e, f = (w.len - f, w.len - e) if turn else (e, f)
                w_.flat(e, f, low, high, mat, 0.0 if not turn else -0.12)
        w.slab(c, d, sill, sill + 0.05, 0.04, "trim", back=-0.14)
        if s == "w":
            ridge = p.ridge(a, b)
            if ridge:
                self.face([(*a, head - z), (*b, head - z), (*ridge, p.z(*ridge))], "wall")
            return
        x0, x1, y0, y1 = a[0], cut[0], a[1], p.side("n")[0][1]  # the open corner from inside
        flat = lambda e, f: Wall(self.m, self.xy(*e), self.xy(*f), self.mats)  # noqa: E731
        for v in (flat((x0, y1), (x1, y1)), flat((x1, y1), (x1, y0))):
            v.flat(0, v.len, floor, head, "wall")
        ring = [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]
        self.face([(*q, self.base) for q in ring], "floor")
        self.face([(*q, head - z) for q in ring[::-1]], "trim")

    def roof(self, p):
        wing = next(q for q in self.parts if q.kind == "ridge_x")
        if p is not self.main:
            super().roof(p)
            return
        p.over["w"] = houses.OVER  # the kit takes the eaves beside so wide a wing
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
        # the eaves run on under the wide gable as a narrow pent roof
        rim = [(p.x0, a), (wall + 0.05, a), (wall + 0.05, b), (p.x0, b)]
        self.face([(x, y, p.z(x, y)) for x, y in rim], "roof")
        self.face([(x, y, p.low - houses.EDGE) for x, y in rim[::-1]], "trim")
        self.face([(p.x0, b, p.low - houses.EDGE), (p.x0, a, p.low - houses.EDGE),
                   (p.x0, a, p.low), (p.x0, b, p.low)], "trim")  # fmt: skip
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


def pier(house, q, kind, z, top, round_=0.14):
    """A porch post as the second house has it: clad like the wall from the floor to the roof."""
    house.m.box(house.xy(*q), house.u, (0.24, 0.24), house.low + z, house.low + top,
                house.mats["pier"])  # fmt: skip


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
            kind = (
                Flush
                if any(r[4] == "ridge_x" and r[0] < 1 for r in says["parts"])
                else houses.House
            )
            home = kind(m, row, looks.home_mats(row, look), p.z,
                                lambda x, y: road.distance(Point(x, y)))  # fmt: skip
            with m.inferred(looks.guessed(row, look).__contains__):
                plain = porches.post
                clad = says.get("pier") == says["wall"] and says["wall"][0] == "shingles"
                porches.post = pier if clad else plain
                try:
                    home.build(p.own.detail(kit.Polygon(b["body"][0][0])))
                finally:
                    porches.post = plain
                if clad:
                    lean_to(home)
