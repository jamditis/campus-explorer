"""The paint of the main streets as the state's aerial of 2020 shows it: lane lines, stop lines,
crossings, turn arrows and hatched medians, in place of the lines that the plan draws by rule.

A place is (s, v): metres along the street's line in streets.json from its southern end, and metres
to the left of the way north; read from the aerial drawn straight along that line, within half a
metre. Paint under trees, cars and shadows is carried on from what shows beside it (UNVERIFIED).
"""

import json
import math
import sys
from pathlib import Path

from letters import word
from shapely.geometry import LineString, Point, Polygon
from shapely.ops import linemerge, nearest_points, substring, unary_union
from shapes import areas

ROOT = Path(__file__).resolve().parents[3]
if str(ROOT / "blender/scripted") not in sys.path:
    sys.path.append(str(ROOT / "blender/scripted"))
import marks  # noqa: E402

STREETS = json.loads((Path(__file__).parent / "streets.json").read_text())["streets"]
THIN, BAR, STOP = 0.12, 0.25, 0.5  # widths of a lane line, of a crossing's lines, of a stop line

# clear: (from, to, half the width) in which the plan's paint goes.
# yellow: a double line. lane: white, whole. dash: (from, to, v there, v here, spacing), 3 m long.
# bar: a crossing's line. rungs: (one end, other end, width), a crossing like a ladder.
# hatch: (left edge, right edge, places of the bars). arrow: (s, v, shape, 1 north or -1 south).
# island: a kerbed strip of concrete with yellow lines beside it, (line, width).
# road: (left edge, right edge, width of the walks) where the roadway is wider than the plan's.
# grass, stones: kerbed islands. part: which of the pieces of a street's line, from the south, when
# it splits round a green; the longest otherwise.
AVENUE = {
    "clear": [(0, 1530, 8.3)],
    "yellow": [
        [(0, 2.6), (9, 1.8)],
        [(66, 0.8), (110, 0.85), (165, 0.8)],
        [(193, 2.4), (229.8, 2.6)],
        [(280, 1.55), (330, 1.4), (435, 1.2)],
        [(462, 1), (516.4, 1)],
        [(556.5, 0.7), (655, 0.7)],
        [(679, 1), (755, 1)],
        [(793, 1.1), (880, 0.9), (945.5, 1.2)],
        [(992.3, 1.8), (1006, 1.6)],
        [(1048, 0.5), (1100, 0.7), (1119, 0.7)],
        [(1155, 2.9), (1198, 2.6)],
        [(1224.5, 0.1), (1258, 0.1)],
        [(1296, 1.2), (1317, 1.5)],
        [(1337, 1.6), (1530, 1.6)],
    ],
    "lane": [
        [(0, -0.6), (9, -0.6)],
        [(0, -3.7), (9, -3.7)],
        [(34.4, 5.2), (44, 5.2)],
        [(151.7, -2.4), (176.6, -2.7)],
        [(195, 5.4), (210, 5.4)],
        [(211, -0.6), (229.7, -0.6)],
        [(211, -3.7), (229.7, -3.6)],
        [(449, 4.1), (462, 4)],
        [(501.7, -2), (516.3, -2)],
        [(557, 3.8), (565, 3.8)],
        [(930, -2), (945.5, -2)],
        [(992.5, 5), (1007, 5)],
        [(1155.5, 0.15), (1198.2, -0.5)],
        [(1184, -3.4), (1198.2, -3.8)],
        [(1224.7, 3.1), (1252, 3.2)],
    ],
    "dash": [
        (52, 175, 4.6, 4.2, 12.2),
        (33, 146, -3.3, -2.2, 12.2),
        (218, 228, 5.4, 5.4, 12.2),
        (289, 435, 4.6, 4.5, 12.2),
        (278, 435, -1.9, -2, 12.2),
        (470, 545, 4, 3.8, 12.2),
        (468, 499, -2, -2, 13.2),
        (569, 655, 3.8, 3.8, 13.2),
        (568.7, 655, -2.3, -2.3, 13.2),
        (689, 755, 3.9, 3.9, 13.2),
        (685, 755, -2.3, -2.3, 13.2),
        (781.5, 945, 4.25, 4.25, 13),
        (795.5, 929, -2, -2, 13),
        (1013, 1195, 5, 4.4, 13),
        (995, 1180, -2.4, -3.1, 13),
        (1264, 1530, 4.9, 4.7, 13.2),
        (1230, 1530, -2.8, -1.4, 13.2),
    ],
    "dots": [[(188, -0.2), (211, -0.6)], [(183, -3.1), (211, -3.7)]],
    "stop": [
        [(9.2, 1.8), (9.2, -7.6)],
        [(34.3, 8.6), (34.3, 2.2)],
        [(176.8, 0), (176.8, -7.4)],
        [(194.7, 8.8), (194.7, 2.8)],
        [(230, 2.6), (230, -7.2)],
        [(266.7, 8.9), (266.7, 1.5)],
        [(436.3, 0.9), (436.3, -7.4)],
        [(516.6, 1.2), (516.6, -7.6)],
        [(556, 8.7), (555.6, 0.7)],
        [(945.8, 1.2), (945.8, -7)],
        [(992.2, 8.7), (992, 1.9)],
        [(1198.7, 2.4), (1198.4, -6.2)],
        [(1224.3, 8.3), (1224.3, 0)],
    ],
    "bar": [
        [(12.6, 9), (11.1, -8)],
        [(15.3, 9), (13.6, -8.2)],
        [(25.2, 9.5), (25.7, -8.5)],
        [(27.7, 9.2), (28.2, -8.5)],
        [(180.1, 8.6), (178.8, -8)],
        [(183.3, 8.6), (181.8, -8.5)],
        [(228.3, 10.2), (236.4, -7.8)],
        [(231.5, 11), (239.8, -7.8)],
        [(259.1, 9), (264.2, -8.4)],
        [(262.3, 9.3), (266.5, -8.4)],
        [(437.4, 9), (439.5, -7.8)],
        [(440, 9), (441.9, -7.8)],
        [(551.6, 9), (549.3, -7.8)],
        [(554, 9), (551.7, -7.8)],
    ],
    "rungs": [
        ((953.7, 9.2), (949.5, -7.8), 2.6),
        ((988, 9), (988.8, -7.6), 2.3),
        ((1201.2, 9.2), (1202.5, -7.4), 2.6),
        ((1218.3, 9.2), (1222.3, -7.6), 2.6),
    ],
    "hatch": [
        ([(32, 1.9), (45, 2), (66, 0.95)], [(32, -0.4), (45, 0.1), (66, 0.65)], (33.5, 60, 3.4)),
        ([(165, 0.9), (178.6, 1.6)], [(165, 0.7), (178.6, -0.1)], (167, 178, 3.6)),
        ([(183, 1.7), (193, 2.5)], [(183, 0), (187, 0.1), (193, 2.3)], (184, 190, 3)),
        ([(267, 1.75), (280, 1.65)], [(267, 0.95), (280, 1.45)], (268, 272, 3)),
        (
            [(1119, 0.8), (1128, 1.6), (1141, 2.6), (1155, 3)],
            [(1119, 0.6), (1135, 0.8), (1142, 1.7), (1155, 2.8)],
            (1123, 1143, 3.6),
        ),
        (
            [(1258, 0.2), (1268, 1.3), (1280, 1.6), (1296, 1.3)],
            [(1258, 0), (1275, 0.1), (1288, 0.7), (1296, 1.1)],
            (1263.5, 1290, 4),
        ),
    ],
    "arrow": [
        (6.8, 0.1, "left", 1),
        (147.8, -0.75, "straight", 1),
        (147, -3.1, "straight_right", 1),
        (172.3, -1.1, "straight", 1),
        (171, -3.3, "straight_right", 1),
        (205, 0, "left", 1),
        (203.8, -1.9, "straight", 1),
        (203.3, -5.8, "straight_right", 1),
        (226.8, 0.4, "left", 1),
        (226.5, -2.1, "straight", 1),
        (225.5, -5.6, "straight_right", 1),
        (293, 6, "straight_right", -1),
        (292, 3.1, "straight", -1),
        (1157, 0.9, "left", 1),
        (1176, 0.8, "left", 1),
        (1195, 0.4, "left", 1),
        (1227, 2.3, "left", -1),
        (1250.8, 2.4, "left", -1),
    ],
    "island": [([(1006.7, 1.3), (1021, 1.3), (1035, 1), (1046.7, 0.6)], 0.8)],
}
BROAD = {
    "road": [
        (
            [(480, 6), (520, 5.7), (560, 6.9), (600, 7.3), (741, 7.4)],
            [(480, -8.4), (520, -9), (560, -7.7), (600, -7.3), (741, -7.5)],
            2.4,
        ),
    ],
    "clear": [(3, 741, 7.2)],
    "yellow": [
        [(9.8, -0.7), (40, -0.4), (110, -0.1), (160, 0), (200, 0.2), (238, 0.2)],
        [(253.5, 0.3), (277.3, 0.3)],
        [(287.2, 0.1), (313, -0.5), (322, -0.5)],
        [(328.3, -0.3), (380, 0.2), (440, 0.5), (450, 0.5)],
        [(489, -0.9), (520, -1.2), (538, -1.9), (555, -1), (570, -0.6), (610, 0.1), (641.6, 0.1)],
        [(655.8, 0.1), (741, 0)],
    ],
    "lane": [
        [(434.7, -2.8), (450, -2.9)],
        [(493, 3.4), (538, 2.3), (556, 3.1), (575, 3.8), (610, 4.3), (741, 4.3)],
        [(487, -5), (520, -5.6), (549, -6), (570, -5.1), (636, -4.2)],
        [(661.5, -4.8), (741, -5)],
    ],
    "stop": [
        [(9.7, 6), (9.7, -0.9)],
        [(450.2, 0.7), (450.2, -7.1)],
        [(489, 5.9), (489, -1.1)],
    ],
    "rungs": [
        ((6.6, 6), (4.2, -7.6), 2.3),
        ((251.6, 7), (251.6, -5.9), 2.9),
        ((325.3, 7), (325.2, -6.6), 2.9),
        ((459.4, 7), (459, -7.8), 2.3),
        ((481.1, 6.2), (476.7, -8.6), 2.2),
    ],
}
SQUARE = {  # Broad Street from the six corners to Washington Street
    "part": 0,
    "clear": [(8, 111, 8.6)],
    "yellow": [[(16, -0.8), (27, -0.6), (40, 0), (60, 0.4), (113, 0.6)]],
    "lane": [[(17.5, 2.2), (33, 2.8)]],
    "stop": [[(18.8, 6.4), (15.8, -0.7)]],
    "bar": [[(14.6, 8.4), (5.8, -8)], [(16.9, 7.6), (9.2, -7.8)]],
    "arrow": [(23, 4.3, "straight_right", -1)],  # its kind is half seen
}
COLLEGE = {  # on past the college to Franklin Street, east of the islands
    "part": 1,
    "clear": [(3, 118.4, 8.4)],
    "yellow": [[(2.4, 0.7), (21, 1.3)]],
    "lane": [
        [(39, -1.9), (54.4, -3)],
        [(39, -2), (54.4, -3.6)],
        [(104, 1.9), (118.6, 1.1)],
    ],
    "stop": [[(55.5, 3.5), (54.5, -8.2)], [(68, 6.3), (73.8, 4.8)], [(119.4, 3.5), (118.6, -2.8)]],
    "bar": [[(57.3, 3.6), (57.7, -8.8)], [(60, 3.7), (60.8, -9.5)]],
}
ISLANDS = {  # (x, y): the long one with the walk across it, and the two before Liberty Street
    "grass": [
        [(2, -217), (1.5, -177), (1.9, -157), (2.9, -161.5), (11.5, -170.2), (6.7, -180),
         (3.9, -187.8), (3, -196)],
        [(25.4, -157.8), (21.8, -168.2), (31, -172.6)],
    ],
    "stones": [
        [(2, -217), (1.7, -193.5), (3.1, -193.5)],
        [(1.7, -173.2), (1.7, -177.4), (8.2, -177.2), (10.3, -172.6), (8.6, -169.6)],
        [(16.6, -175.2), (20.4, -175.8), (18.7, -178.2)],
    ],
}  # fmt: skip
GLENWOOD = {
    "clear": [(26, 296, 7.6)],
    "yellow": [
        [(26, -1.1), (69.5, -1)],
        [(108.8, -0.5), (190, -0.4)],
        [(202, 0), (257, 0.3)],
        [(267, 0.35), (283.6, 0.4)],
    ],
    "stop": [
        [(69.6, -0.9), (69.6, -6.2)],
        [(108.9, 5.7), (108.9, -0.4)],
        [(283.8, 0.7), (284.3, -7.4)],
    ],
    "bar": [
        [(71.5, 5.4), (71.5, -6.4)],
        [(74.1, 5.4), (74.3, -7.2)],
        [(104.3, 5.8), (104.1, -7)],
        [(106.9, 5.8), (106.7, -7)],
        [(262.5, 5.8), (259.2, -7.4)],
        [(265.8, 6.4), (262.3, -7.5)],
        [(289.6, 7), (285.8, -8.4)],
        [(293.2, 6.6), (288.8, -9.2)],
    ],
}
WASHINGTON = {  # west of the six corners
    "clear": [(391, 412.4, 5.6)],
    "bar": [
        [(392.6, 5.3), (392.6, -5.4)],
        [(395.1, 5.3), (394.9, -5.4)],
        [(408.6, 5), (408.9, -5)],
        [(411.1, 5), (411.2, -5)],
    ],
}
WASHINGTON_EAST = {
    "part": 0,
    "clear": [(14, 153, 7.8)],
    "yellow": [[(14, 0.2), (129.5, 1.4), (143.6, 1.1)]],
    "stop": [[(143.9, 1.3), (143.9, -3.8)]],
    "bar": [[(144.2, 7.2), (148.8, -4.4)], [(147, 8.6), (152.2, -4.4)]],
}
FRANKLIN = {
    "clear": [(277, 533, 7.6)],
    "yellow": [[(285, 0.5), (396, 1)], [(416, 1.3), (440, 1.6), (533, 1.7)]],
    "bar": [[(281, 7.4), (279, -5.9)], [(282.6, 7.4), (281, -6)]],
    "rungs": [((412.2, 6.6), (412.2, -5.6), 2.7)],
}
BELLEVILLE = {
    "road": [
        ([(156, 7), (268, 7)], [(156, -4), (268, -4)], 2),
        ([(488, 6.3), (500, 8), (570, 8)], [(488, -4), (570, -4)], 2),
        ([(594, 7.6), (678, 7.6)], [(594, -4.2), (678, -4.2)], 2),
    ],
    "clear": [(121.8, 790, 7.4)],
    "yellow": [
        [(163, 0), (192, 0)],
        [(240, 0.85), (262, 1.2), (272, 1.2)],
        [(280, 1.2), (330, 0.7), (389, 0.4)],
        [(409, 0.3), (440, 0.1), (485, 0.5), (492, 0.8), (500, 1.9), (515, 2.9), (559.9, 2.4)],
        [(598.7, 0.7), (640, 0.9), (681.6, 1)],
        [(702.6, 1), (712, 0.3), (730, -0.7), (760, -0.4), (790, 0.7)],
    ],
    "lane": [
        [(163, 3.3), (178, 3.3)],
        [(187, 3.3), (190, 3.3)],
        [(545, -0.7), (559.9, -1.1)],
        [(598.7, 4.2), (613.5, 4.2)],
    ],
    "stop": [
        [(122.6, 1.8), (122.6, -5)],
        [(162.7, 6.8), (162.7, 0.1)],
        [(560.2, 2.6), (560.2, -3.9)],
        [(598.5, 7.3), (598.5, 0.6)],
        [(681.8, 1.1), (681.8, -4)],
    ],
    "bar": [
        [(130.8, 7.4), (134.5, -5)],
        [(132.8, 8), (137, -5.4)],
        [(153, 7), (152.2, -6)],
        [(155.5, 7), (155, -5)],
        [(193.9, 7), (193.4, -4)],
        [(196.2, 7), (195.8, -4)],
        [(212.1, 7), (212, -4)],
        [(214.5, 7), (214.4, -4)],
        [(682, 7.4), (685.8, -4)],
        [(684.3, 8), (689.4, -5.4)],
        [(697.3, 5), (699.2, -5.2)],
        [(700.6, 5), (701.7, -4.2)],
    ],
    "rungs": [((572.3, 8), (571.8, -4.4), 2.5), ((592.6, 7.6), (594, -5.5), 2.4)],
    "hatch": [
        (
            [(217, 3.2), (224, 1.9), (240, 0.95)],
            [(217, 0.5), (224, 0.6), (240, 0.75)],
            (218.5, 234, 3),
        ),
    ],
    "arrow": [(166, 2.3, "left", -1)],
}
# STOP lines and the word before them: (one end, the other end, middle of the word, the way the
# driver looks in degrees anticlockwise from east), in metres of the plan, from the same aerial
STOPS = [
    ((-92.5, 234.3), (-93.1, 229.4), (-94.5, 232.2), -12),  # Park Avenue at State Street
    ((-73.7, 235.7), (-74.5, 231.2), (-72.3, 233.2), 168),
]
MARKED = [
    ("Bloomfield Avenue", AVENUE),
    ("Broad Street", BROAD),
    ("Broad Street", SQUARE),
    ("Broad Street", COLLEGE),
    ("Glenwood Avenue", GLENWOOD),
    ("Washington Street", WASHINGTON),
    ("Washington Street", WASHINGTON_EAST),
    ("Franklin Street", FRANKLIN),
    ("Belleville Avenue", BELLEVILLE),
]


def ends(line):
    """Pieces of a street in one order on every machine: from the south, then from the east."""
    x, y = line.interpolate(0.5, normalized=True).coords[0]
    return round(line.coords[0][1]), -round(x), y


class Way:
    """A street's line; `at(s, v)` gives the point of the plan."""

    def __init__(self, name, part=None):
        whole = linemerge([LineString(s["line"]) for s in STREETS if s["name"] == name])
        lines = [
            g if g.coords[0][1] < g.coords[-1][1] else g.reverse()
            for g in getattr(whole, "geoms", [whole])
        ]
        if part is None:
            self.line = max(lines, key=lambda g: g.length)
        else:
            self.line = sorted((g for g in lines if g.length > 100), key=ends)[part]

    def frame(self, s):
        g = self.line
        p, a, b = g.interpolate(s), g.interpolate(max(0, s - 1)), g.interpolate(s + 1)
        d = a.distance(b)
        return (p.x, p.y), ((b.x - a.x) / d, (b.y - a.y) / d)

    def at(self, s, v):
        (x, y), u = self.frame(s)
        return x - u[1] * v, y + u[0] * v

    def path(self, pts, step=6.0):
        """A line through places of the street, which bends with it."""
        out = [self.at(*pts[0])]
        for (s0, v0), (s1, v1) in zip(pts, pts[1:], strict=False):
            n = max(1, round(abs(s1 - s0) / step))
            out += [
                self.at(s0 + (s1 - s0) * k / n, v0 + (v1 - v0) * k / n) for k in range(1, n + 1)
            ]
        return LineString(out)

    def strip(self, pts, wide):
        return self.path(pts).buffer(wide / 2, cap_style="flat", join_style="mitre")

    def double(self, pts):
        """Two lines 10 cm wide, 10 cm apart."""
        g = self.path(pts)
        return [
            g.parallel_offset(0.1, side).buffer(0.05, cap_style="flat")
            for side in ("left", "right")
        ]


def mean(pts, s):
    """The v of a line of places at s."""
    for (s0, v0), (s1, v1) in zip(pts, pts[1:], strict=False):
        if s0 <= s <= s1:
            return v0 + (v1 - v0) * (s - s0) / (s1 - s0)
    return pts[-1][1]


def ring(w, left, right):
    """The area between two edges."""
    return Polygon([*w.path(left).coords, *reversed(w.path(right).coords)]).buffer(0)


def drawn(name, rows):
    """(what is near, what the plan's paint leaves, white, yellow, islands) of a street."""
    w = Way(name, rows.get("part"))
    white, yellow, isles = [], [], []
    clear = [w.strip([(a, 0), (b, 0)], 2 * half) for a, b, half in rows["clear"]]
    for key, wide in (("lane", THIN), ("stop", STOP), ("bar", BAR)):
        white += [w.strip(r, wide) for r in rows.get(key, ())]
    for r in rows.get(
        "bar", ()
    ):  # the plan's own crossing goes whole, its ends past the ribbon too
        clear.append(w.path(r).buffer(1.2))
    for a, b, v0, v1, gap in rows.get("dash", ()):
        s = a
        while s + 3 <= b:
            v = v0 + (v1 - v0) * (s - a) / (b - a)
            white.append(w.strip([(s, v), (s + 3, v)], THIN))
            s += gap
    for r in rows.get("dots", ()):
        g = w.path(r)
        white += [
            substring(g, k * 1.8, k * 1.8 + 0.6).buffer(THIN / 2, cap_style="flat")
            for k in range(int(g.length // 1.8))
        ]
    for a, b, wide in rows.get("rungs", ()):
        clear.append(w.path([a, b]).buffer(wide / 2 + 1))
        white += [w.strip([(a[0] + k, a[1]), (b[0] + k, b[1])], BAR) for k in (-wide / 2, wide / 2)]
        n = round(math.dist(a, b) / 0.9)
        for k in range(1, n):
            s, v = a[0] + (b[0] - a[0]) * k / n, a[1] + (b[1] - a[1]) * k / n
            white.append(w.strip([(s - wide / 2, v), (s + wide / 2, v)], 0.3))
    for s, v, shape, way in rows.get("arrow", ()):
        _, u = w.frame(s)
        turn = math.degrees(math.atan2(u[1] * way, u[0] * way))
        white += [Polygon(r).buffer(0) for r in marks.arrow(w.at(s, v), turn, shape)]
    for r in rows.get("yellow", ()):
        yellow += w.double(r)
    for left, right, (a, b, gap) in rows.get("hatch", ()):
        inside = ring(w, left, right)
        yellow.append(inside.boundary.buffer(0.08).intersection(inside.buffer(0.02)))
        s = a
        while s <= b:  # the bars run back to the right
            lean = 0.8 * (mean(left, s) - mean(right, s))
            bar = w.path([(s, mean(left, s)), (s + lean, mean(right, s + lean))])
            yellow.append(bar.buffer(0.15, cap_style="flat").intersection(inside))
            s += gap
    for r, wide in rows.get("island", ()):
        isle = w.path(r).buffer(wide / 2)
        isles.append(isle)
        yellow.append(isle.buffer(0.3).difference(isle.buffer(0.18)))
    near = w.line.buffer(11)
    return near, *(unary_union(k) for k in (clear, white, yellow, isles))


def stops():
    """The paint of STOPS: each word 2.5 m long and 2.4 m wide, read by the driver who comes."""
    out = []
    for a, b, (x, y), look in STOPS:
        out.append(LineString([a, b]).buffer(STOP / 2, cap_style="flat"))
        rows, wide = word("STOP", 2.5)
        k, u = 2.4 / wide, (math.cos(math.radians(look)), math.sin(math.radians(look)))
        for r in rows:
            spots = [(s * k, v - 1.25) for s, v in r]
            out.append(Polygon([(x + u[1] * s + u[0] * v, y - u[0] * s + u[1] * v)
                                for s, v in spots]).buffer(0.01))  # fmt: skip
    return unary_union(out)


def mend(d):
    """The plan `d` with the roadways of "road" as wide as they are, walks beside them and the
    islands of ISLANDS; a tree that stood where the roadway is now stands at its curb."""
    wide, walks, corners = [], [], []
    for name, rows in MARKED:
        w = Way(name, rows.get("part"))
        for left, right, walk in rows.get("road", ()):
            wide.append(ring(w, left, right))
            corners += [Point(w.at(*e[k])).buffer(9) for e in (left, right) for k in (0, -1)]
            for edge, k in ((left, walk), (right, -walk)):
                walks.append(ring(w, [(s, v + k) for s, v in edge], edge))
    grass, stones = (unary_union([Polygon(r) for r in ISLANDS[k]]) for k in ("grass", "stones"))
    isles, wide, old = grass | stones, unary_union(wide), whole(d["road"])
    # round corners of the walk where a wider piece begins
    near = (old | wide).intersection(wide.buffer(20))
    round_ = near.buffer(4).buffer(-4).intersection(unary_union(corners))
    wide = (wide | round_.difference(old)).buffer(0)
    walks = unary_union(walks).difference(old | wide)
    cut(d, "road", isles)
    for key in ("lawn", "yard", "lot"):
        cut(d, key, walks | wide | isles)
    cut(d, "pave", wide)
    for key, shape in (
        ("road", wide),
        ("pave", walks | stones),
        ("lawn", grass.difference(stones)),
    ):
        d[key] = d[key] + [rings(g) for g in areas(shape)]
    curb = wide.buffer(0.9)
    foot = curb.boundary.difference((old | wide).buffer(0.3))
    for t in d["trees"]:
        q = Point(t[0], t[1])
        if curb.contains(q):
            q = nearest_points(foot, q)[0]
            t[0], t[1] = round(q.x, 2), round(q.y, 2)


def rings(g):
    return [[[round(x, 3), round(y, 3)] for x, y in r.coords] for r in (g.exterior, *g.interiors)]


def whole(rows):
    return unary_union([Polygon(r[0], r[1:]).buffer(0) for r in rows])


def cut(d, key, shape):
    """Take `shape` out of the areas of a layer that it touches."""
    out = []
    for r in d[key]:
        g = Polygon(r[0], r[1:]).buffer(0)
        out += [rings(k) for k in areas(g.difference(shape))] if g.intersects(shape) else [r]
    d[key] = out


def redraw(d):
    """The ground layers `d` with the paint of the streets in MARKED."""
    asphalt = d["road"] | d["white"] | d["yellow"]
    made = [drawn(*k) for k in MARKED]
    near, clear, white, yellow, isles = (unary_union(k) for k in zip(*made, strict=True))
    isles = isles.intersection(asphalt)
    yellow = yellow.intersection(asphalt).difference(isles)
    white = white | stops()
    white = white.intersection(asphalt).difference(yellow | isles)
    # without the stubs of lines that ended past the ribbon
    left = areas(d["white"].difference(clear | isles))
    left = [g for g in left if g.area > 0.9 or not near.contains(g.centroid)]
    d["white"] = unary_union([*left, white]).difference(yellow)
    d["yellow"] = (d["yellow"].difference(clear | isles) | yellow).difference(white)
    d["road"] = asphalt.difference(isles | d["white"] | d["yellow"])
    d["pave"] = d["pave"] | isles
    return d
