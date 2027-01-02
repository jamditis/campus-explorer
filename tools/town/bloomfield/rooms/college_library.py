"""The first floor of the library of Bloomfield's campus, behind its street door: the entrance, the
long hall with its coved ceiling and the opening to the floor over it, the front desk, the study
space, the shelves and sofas on the west side, the reading room, the computing lab, the art room
and the room behind the glass wall.

After the university's own tour of the library, looked at on January 2, 2027
(inside.montclair.edu, Library tours and maps: photographs, and a walk in pictures from all sides):
which rooms there are, where they lie, what stands in them and the colours. The places were
read from the tour's plan by eye, good to about half a metre, and moved to the windows and the door
of the outside (library.py). UNVERIFIED: all heights, the sizes of the furniture, the opening's
railing and what one sees of the floor over it. The stair's top, the staff's rooms and the floor
over the hall are not built; their doors are shut. No poster, notice or picture of the real rooms is
copied: what hangs on the walls are plain fields of colour."""

import math

import fitted
import library as outside
from looks import paint
from shaped import Shaped

KEY, at = outside.KEY, outside.at
FLOOR, TOP = 40.64, 43.84  # 127 rows of books over the sea; where the walls and low ceilings end
BEAM, COVE = 2.86, 44.35  # over the floor: a beam's foot; over the sea: the hall's ceiling
OVER, ROOF = 44.8, 48.2  # the floor over the hall and its ceiling
HALL = (7.6, 14.62, 7.54, 30.2)  # the coved ceiling: west, east, south, north
WELL = (9.1, 12.1, 10.3, 28.0)  # the opening in it
WELL_E, WELL_TOP = 5.5, 3.96  # the stair's higher ceiling: its east end, over the floor
T = 0.16

# the inside, anticlockwise from the south-west corner of the room behind the glass wall, with what
# is closed between two rooms: the floor over the hall lies over it, and has the light of the room
RING = [(7.45, -0.2), (14.85, -0.2), (14.85, -1.45), (22.7, -1.45), (22.7, -0.2), (23.6, -0.2),
        (23.6, 7.45), (22.5, 7.45), (22.5, 30.1), (18.0, 30.1), (18.0, 32.7), (14.95, 32.7),
        (14.95, 39.0), (7.45, 39.0), (7.45, 32.7), (3.2, 32.7), (3.2, 28.25), (1.55, 28.25),
        (1.55, 24.25), (2.85, 24.25), (2.85, 16.65), (-0.15, 16.65), (-0.15, 10.25),
        (2.85, 10.25), (2.85, 7.55), (7.45, 7.55)]  # fmt: skip

WALL, WOOD, GREEN = "#d8cdb5", "#a8703a", "#24443c"
SAGE, BLUE_GREY, LIME = "#8a8f7d", "#7f8b96", "#9a9f78"
CHERRY, OAK, DARK, WHITE = "#7d482b", "#c98f4a", "#2b2d31", "#efede7"
PLAIN, SHADE = ("", "trim_f2f0ea", "#f2f0ea"), ("", "trim_dedad0", "#dedad0")
BEIGE, RAIL = ("", "trim_d8cdb5", WALL), paint("#2a5a50", "metal")
HAND = paint(OAK, "wood")
BLIND, CLOTH = ("", "trim_2a3138", "#2a3138"), ("", "trim_cfc6b0", "#cfc6b0")


def box(e0, e1, n0, n1, z0, z1, colour, kind="paint"):
    """An item of a plan: a box of one colour."""
    return {"name": "SW_box", "ring": [(e0, n0), (e1, n0), (e1, n1), (e0, n1)], "z0": FLOOR + z0,
            "z1": FLOOR + z1, "kind": kind, "colour": colour}  # fmt: skip


def put(kind, e, n, face=0, **more):
    """A piece of furniture; `face`: degrees from east, the way it or its sitter looks."""
    return {"kind": kind, "at": [e, n], "face": face, **more}


def along(path, s):
    """The point `s` metres along a path."""
    for p, q in zip(path, path[1:], strict=False):
        long = math.dist(p, q)
        if s <= long or q == path[-1]:
            return [p[k] + (q[k] - p[k]) * s / long for k in (0, 1)]
        s -= long
    raise ValueError("a path has two points")


def wall(path, *openings, thick=T, **more):
    """A wall along `path`; an opening is (from, to, what) in metres along it."""
    return {"path": path, "thickness": thick, **more,
            "openings": [{"at": along(path, a), "to": along(path, b), **o}
                         for a, b, o in openings]}  # fmt: skip


SHUT, WIDE = {"shut": True, "head": 2.15}, {"head": BEAM}
OPEN, LOW = {"leaf": "left", "wood": True}, {"head": 2.1}
PANE = {"sill": 0.91, "head": None}  # a window to the outside: from 41.55 up to the ceiling


def walls():
    out, glass = [], dict(sill=0.95, head=2.55)
    # the outer walls' insides, with holes where library.py has its windows
    o = 0.06
    out += [
        wall([(7.4, -0.15 - o), (14.9, -0.15 - o)], (2.56, 5.16, PANE), thick=2 * o),
        wall([(14.84, -1.4 - o), (22.71, -1.4 - o)], (0.81, 3.41, PANE), (3.91, 6.51, PANE),
             thick=2 * o),
        wall([(22.65 + o, -1.5), (22.65 + o, -0.15 - o), (23.6, -0.15 - o)], thick=2 * o),
        wall([(23.55 + o, -0.2), (23.55 + o, 7.4)], (1.2, 3.8, PANE), (4.3, 6.9, PANE),
             thick=2 * o),
        wall([(22.45 + o, 7.3), (22.45 + o, 23.7)], (4.5, 7.1, PANE), (11.0, 13.6, PANE),
             thick=2 * o),
        wall([(7.4, 38.95 + o), (15.0, 38.95 + o)], (0.95, 3.55, PANE), (4.05, 6.65, PANE),
             thick=2 * o),
        wall([(-0.1 - o, 10.2), (-0.1 - o, 16.7)], (1.73, 4.33, PANE), thick=2 * o),
    ]  # fmt: skip
    # the entrance: a wide vestibule behind the front, the inner doors, the passage
    out += [
        wall([(17.82, 24.32), (22.6, 24.32)]),
        wall([(17.82, 28.48), (22.6, 28.48)]),
        wall([(17.9, 24.3), (17.9, 28.5)], (0.9, 3.3, {"head": None})),
        wall([(14.7, 25.12), (17.9, 25.12)]),
        wall([(14.7, 27.68), (17.9, 27.68)]),
    ]
    # the hall: east side from south to north, then the west side
    lab = [(15.95 + k, 16.95 + k, glass) for k in (0.25, 1.45)] + [(18.75, 20.55, {"head": 2.55})]
    lab += [(21.0, 22.0, glass), (22.2, 23.2, glass)]
    at_e = lambda *q: [(a - 7.5, b - 7.5, c) for a, b, c in q]  # noqa: E731
    out += [
        wall([(14.7, 7.5), (14.7, 25.2)], *at_e((8.4, 15.4, WIDE), *lab, (23.85, 24.75, SHUT))),
        wall([(14.7, 27.6), (14.7, 32.7), (14.98, 32.7), (14.98, 39.0)], (7.7, 8.6, SHUT)),
        wall([(7.45, 7.5), (7.45, 24.3)], (0.3, 5.6, WIDE), (6.05, 11.1, WIDE),
             (11.55, 15.3, WIDE), thick=0.42),
        wall([(7.45, 24.3), (7.45, 28.9)], (1.0, 3.3, {"head": 2.5}), thick=0.3),
        wall([(7.45, 28.9), (6.5, 28.9), (6.5, 30.3), (7.45, 30.3), (7.45, 39.0)],
             (5.2, 6.2, SHUT)),
    ]  # fmt: skip
    # the lounge, the two study rooms, the stair hall
    out += [
        wall([(2.9, 7.5), (2.9, 24.3)], (1.1, 2.05, SHUT), (3.1, 4.0, OPEN), (4.1, 4.9, LOW),
             (6.4, 7.3, OPEN), (7.4, 8.2, LOW), (15.0, 15.95, SHUT)),
        wall([(-0.2, 10.22), (2.9, 10.22)]), wall([(-0.2, 16.68), (2.9, 16.68)]),
        wall([(-0.2, 13.23), (2.9, 13.23)], thick=0.12),
        wall([(1.52, 24.22), (7.5, 24.22)]), wall([(1.52, 28.28), (7.5, 28.28)]),
        wall([(1.52, 24.2), (1.52, 28.3)]),
        wall([(2.8, 7.52), (7.5, 7.52)]),
    ]  # fmt: skip
    # the south side
    out += [
        wall([(7.42, -0.3), (7.42, 7.6)], (3.0, 3.95, SHUT)),
        wall([(14.82, -1.5), (14.82, 7.6)], (3.6, 5.3, {"head": 2.15})),
        wall([(14.7, 7.4), (23.7, 7.4)], thick=0.2),
        wall([(14.7, 15.95), (22.5, 15.95)], thick=0.2),
        wall([(14.7, 23.68), (22.5, 23.68)]),
    ]
    # glass: the south room, the inner doors, the lab's door
    out += [
        wall([(7.5, 7.52), (14.62, 7.52)], (0.25, 1.2, {"head": 2.3, "leaf": "right"}),
             thick=0.07, glazed=True, bars=1.45),
        wall([(17.9, 25.2), (17.9, 27.6)], (0.3, 2.1, {"head": 2.3, "leaf": "left"}),
             thick=0.07, glazed=True, bars=1.45),
        wall([(14.7, 18.75), (14.7, 20.55)], (0.06, 1.0, {"head": 2.2, "leaf": "right"}),
             thick=0.07, glazed=True, bars=1.45, top=2.55, over=T),
    ]  # fmt: skip
    return out


def area(name, ring, colour, kind="carpet"):
    return {"name": f"SW_{name}", "ring": ring, "z0": FLOOR - 0.12, "z1": FLOOR, "colour": colour,
            "kind": kind}  # fmt: skip


def square(e0, e1, n0, n1):
    return [(e0, n0), (e1, n0), (e1, n1), (e0, n1)]


def floors():
    return [
        area("hall", square(2.85, 14.72, 7.45, 24.2), SAGE),
        area("hall_north", square(6.4, 14.72, 24.2, 28.1), SAGE),
        area("study_rooms", square(-0.2, 2.9, 10.2, 16.7), SAGE),
        area("north", square(6.4, 15.0, 28.1, 39.05), "#c08d52", "wood"),
        area("stairs", square(1.5, 6.4, 24.2, 28.3), "#6e6a5c"),
        area("entrance", square(14.72, 17.9, 25.1, 27.7), BLUE_GREY),
        area("vestibule", square(17.9, 22.72, 24.3, 28.5), "#6a3a38"),
        area("south", square(7.4, 14.82, -0.3, 7.5), BLUE_GREY),
        area("art", [(14.82, -1.5), (22.75, -1.5), (22.75, -0.25), (23.65, -0.25), (23.65, 7.4),
                     (14.82, 7.4)], "#8d8377"),
        area("reading", square(14.72, 22.6, 7.4, 15.95), BLUE_GREY),
        area("lab", square(14.72, 22.6, 15.95, 23.7), LIME),
    ]  # fmt: skip


def windows():
    """The casings of the windows to the outside and of the panes between rooms."""
    wide = dict(width=2.6, base=0.91, height=2.24, depth=0.25, cols=4, tiers=3, post=1)
    out = [put("sash", e, -0.15, 90, **wide) for e in (11.26,)]
    out += [put("sash", e, -1.4, 90, **wide) for e in (16.95, 20.05)]
    out += [put("sash", 23.55, n, 180, **wide) for n in (2.3, 5.4)]
    out += [put("sash", 22.45, n, 180, **wide) for n in (13.1, 19.6)]
    out += [put("sash", e, 38.95, -90, **wide) for e in (9.65, 12.75)]
    out += [put("sash", -0.1, n, 0, **{**wide, "width": 1.24, "cols": 2, "post": 0})
            for n in (12.54, 13.92)]  # fmt: skip
    green = dict(colour=GREEN, finish="metal", glass=1, both=1, depth=T, at_depth=0.55, sill=0)
    for n in (16.7, 17.9, 21.5, 22.7):
        out.append(put("sash", 14.62, n, 180, width=1.0, base=0.95, height=1.6, cols=1, tiers=2,
                       **green))  # fmt: skip
    oak = dict(glass=1, both=1, depth=T, at_depth=0.55, sill=0, base=0.0, colour=OAK)
    for n in (12.0, 15.3):  # the glass beside the doors of the study rooms
        out.append(put("sash", 2.98, n, 0, width=0.8, height=2.1, cols=1, tiers=1, **oak))
    for side in (-1, 1):  # the art room's leaves of wood and glass stand open
        out.append(put("sash", 15.34, 2.95 + side * 0.87, 90, width=0.8, height=2.1, cols=2,
                       tiers=5, **{**oak, "depth": 0.05}))  # fmt: skip
    return out


def ceilings():
    out = []
    for e0, e1, n0, n1, face in (
        (2.9, 7.3, 7.5, 24.2, 90),
        (-0.16, 2.9, 10.2, 13.2, 90),
        (-0.16, 2.9, 13.26, 16.7, 90),
        (1.5, WELL_E, 24.2, 28.3, 90),
        (WELL_E, 7.4, 24.2, 28.3, 90),
        (7.4, 14.9, -0.27, 7.5, 90),
        (14.82, 23.67, -1.52, 7.4, 90),
        (14.7, 22.57, 7.4, 15.95, 90),
        (14.7, 22.57, 15.95, 23.7, 90),
        (17.9, 22.57, 24.3, 28.5, 90),
        (14.7, 17.9, 25.1, 27.7, 90),
        (6.4, 15.05, 30.3, 39.07, 90),
        (6.4, 7.62, 28.3, 30.3, 90),
    ):
        size = dict(width=e1 - e0, depth=n1 - n0)
        mid = ((e0 + e1) / 2, (n0 + n1) / 2)
        top = WELL_TOP if e1 == WELL_E else 3.2
        out.append(put("false_ceiling", *mid, face, height=top, **size))
        out.append(put("ceiling", *mid, face, height=top - 0.002, troffers=[], lights=[],
                       supply=[[2, 2]] if e1 - e0 > 4 else [], **size))  # fmt: skip
    hang = lambda e, n, long, face: out.append(  # noqa: E731
        put("pendant", e, n, face, length=long, height=2.62, ceiling=3.2)
    )
    for e in (4.2, 6.0):
        hang(e, 15.8, 14.6, 90)
    for n in (1.6, 4.9):
        hang(11.1, n, 6.4, 0)
        hang(19.0, n, 6.6, 0)
    for e, n, long in ((18.6, 9.9, 6.6), (18.6, 13.5, 6.6), (18.6, 18.0, 6.6), (18.6, 21.6, 6.6),
                       (11.2, 34.4, 6.0), (11.2, 37.2, 6.0), (1.4, 11.7, 2.4),
                       (1.4, 14.9, 2.4)):  # fmt: skip
        hang(e, n, long, 0)
    for e, n in ((16.2, 26.4), (20.2, 26.4), (13.9, 31.6), (8.6, 31.6), (11.2, 31.6), (5.0, 26.0)):
        out.append(put("light", e, n, 0, length=0.5, width=0.5, height=3.19))
    return out


def furniture():
    out = [put("striped_rug", 11.15, 18.5, 90, width=4.3, depth=15.0)]
    table = dict(depth=1.25, chair="#26282b")
    # the hall
    for e, n, face in ((10.15, 25.1, 0), (12.05, 25.1, 0), (12.2, 22.0, 0), (10.35, 18.35, 0),
                       (12.25, 18.35, 0), (11.75, 14.35, 0)):  # fmt: skip
        out.append(put("trestle_table", e, n, face, width=1.85, **table))
    for e, n in ((9.95, 21.9), (9.65, 14.4)):  # a tall table with a screen to look up a book
        out += [put("pedestal_table", e, n, 0, width=0.8, height=1.05),
                put("laptop", e, n - 0.1, 90, base=1.05)]  # fmt: skip
    low = dict(shelves=3, top=1)
    out += [put("bookcase", 11.0, 10.7, 90, width=4.6, **low),
            put("bookcase", 11.0, 8.9, 90, width=4.6, **low)]  # fmt: skip
    # the front desk and what stands round it
    out += [put("reading_lamp", 13.25, 28.75, base=1.1), put("reading_lamp", 13.25, 31.9, base=1.1)]
    out += [put("office_chair", 14.1, 29.5, 180), put("office_chair", 14.1, 31.2, 180)]
    out += [put("display", 14.62, 30.3, 180, width=1.3, height=1.55)]
    out += [put("easel", 7.85, 28.45, -20), put("book_cart", 7.95, 24.95, 0)]
    out += [put("bookcase", 7.53, 32.95, 0, width=1.2, back=1, shelves=4, top=1, depth=0.3)]
    # the study space
    for e, n in ((10.1, 35.0), (12.6, 35.1), (10.2, 36.6), (12.7, 36.7)):
        out.append(put("cafe_table", e, n, 0))
    out += [put("sofa", 8.0, 36.4, 0, width=2.2, colour="#b39a74"),
            put("sofa", 9.3, 38.1, -90, width=0.7, colour="#c7a06a"),
            put("sofa", 13.9, 38.1, -135, width=0.7, colour="#c9c3b4"),
            put("low_table", 11.2, 38.3, 0, width=1.4),
            put("plant", 14.4, 33.3, 0, height=1.3),
            put("bin", 8.0, 34.2, 0)]  # fmt: skip
    # the lounge: a sofa, two armchairs, oak tables, then four ranges of shelves
    grey = "#575158"
    out += [put("sofa", 4.35, 11.9, 0, width=1.3, colour=grey),
            put("sofa", 5.55, 13.5, -90, width=0.68, colour=grey),
            put("sofa", 5.55, 10.3, 90, width=0.68, colour=grey),
            put("low_table", 5.6, 11.9, 90, width=1.25, depth=0.65),
            put("low_table", 4.3, 13.4, 0, width=0.6, depth=0.6),
            put("low_table", 4.3, 10.4, 0, width=0.6, depth=0.6)]  # fmt: skip
    for n in (15.6, 17.1, 18.9, 20.4, 21.9):
        out.append(put("bookcase", 5.25, n, 90, width=3.0, shelves=6))
    for n in (11.75, 14.95):  # the study rooms
        out.append(put("table", 1.2, n, 90, width=1.5, depth=0.9, seats=2, top="#e8e6e0",
                       chair="#26282b"))  # fmt: skip
    # the room behind the glass wall
    for e in (10.3, 12.15):
        out.append(put("trestle_table", e, 6.55, 0, width=1.85, depth=1.15, seats=0))
    out += [put("table", 10.9, 0.55, 90, width=1.8, depth=0.7, seats=0, top="#3d3f43"),
            put("bin", 8.0, 0.4, 0, colour="#39424e")]  # fmt: skip
    # the art room: oak tables in a U, dark red chairs, shelves in the north wall
    red, oak = "#6e2a2c", dict(width=1.8, depth=0.95)
    for e, side in ((17.0, 1), (21.1, -1)):
        for n in (1.2, 3.0, 4.75):
            out.append(put("trestle_table", e, n, 90, seats=0, **oak))
            for d in (-0.42, 0.42):
                out.append(put("chair", e - side * 0.68, n + d, 0 if side > 0 else 180, colour=red))
    for e in (18.15, 19.95):
        out.append(put("trestle_table", e, -0.25, 0, seats=0, width=1.8, depth=0.9))
        out += [put("chair", e + d, 0.4, -90, colour=red) for d in (-0.45, 0.45)]
    shelf = dict(back=1, depth=0.34)
    for e in (16.4, 18.55, 20.7):
        out.append(put("bookcase", e, 7.3, -90, width=2.1, shelves=7, **shelf))
    out.append(put("display", 14.9, 5.6, 0, width=1.9, height=1.1))
    # the reading room
    out += [put("trestle_table", 18.0, 11.1, 90, width=1.7, **table)]
    for n in (10.1, 14.3):
        out.append(put("bookcase", 14.75, n, 0, width=2.6 if n < 12 else 1.9, **low))
    for e, face, tone in ((16.6, -90, "#8f9aa3"), (18.2, -90, "#b9b3a5"), (19.8, -90, "#8f9aa3")):
        out.append(put("sofa", e, 15.35, face, width=0.68, colour=tone))
    out += [put("low_table", e, 15.45, 0, width=0.55, depth=0.5) for e in (17.4, 19.0)]
    out.append(put("trestle_table", 21.2, 15.0, 0, width=1.5, depth=0.9, seats=0))
    for e in (16.9, 18.3, 19.7):
        out.append(put("sofa", e, 8.05, 90, width=0.68, colour="#a85a34"))
    out += [
        put("plant", 21.9, 8.0, 0, height=1.5),
        put("bookcase", 22.43, 13.1, 180, width=2.6, back=1, shelves=2, top=1, depth=0.3),
    ]
    # the computing lab
    desk = dict(monitor=1, chair="#26282b", seats=2, width=1.75)
    for n in (18.35, 20.55):
        for e, face in ((17.5, 0), (18.75, 180)):
            out.append(put("bench", e - (0.02 if face else -0.02), n + 0.1, face, **desk))
    out += [put("bench", e, 22.95, 90, **desk) for e in (17.1, 19.0, 20.9)]
    out += [put("bench", e, 16.7, -90, **desk) for e in (17.4, 19.3)]
    out += [
        put("bin", 15.2, 20.95, 0, colour="#26282c"),
        put("cabinet", 21.5, 16.08, 90, width=1.1, depth=0.6, height=0.95, colour="#dcdad5"),
        put("printer", 21.5, 16.1, 90, base=0.95),
        put("cabinet", 15.7, 16.08, 90, width=0.7, depth=0.6, height=1.0, colour="#7e8da0"),
    ]
    # the lift and plain fields of colour in frames
    steel = ("#b9bcbf", "#9b9ea1")
    out += [put("panel", 7.54, 31.45, 0, width=1.5, height=2.3, colour=steel[1], finish="metal"),
            put("panel", 7.56, 31.45 - 0.27, 0, width=0.52, height=2.12, colour=steel[0],
                finish="metal"),
            put("panel", 7.56, 31.45 + 0.27, 0, width=0.52, height=2.12, colour=steel[0],
                finish="metal")]  # fmt: skip
    for e, n, face, w, h, tone in (
        (14.61, 23.3, 180, 0.0, 0.0, ""),
        (7.61, 24.75, 0, 0.62, 0.95, "#2f4a63"),
        (14.61, 25.0, 180, 0.0, 0.0, ""),
        (16.0, 27.59, -90, 0.45, 0.6, "#7a5c3f"),
        (16.9, 27.59, -90, 0.45, 0.6, "#5d6f58"),
        (16.4, 25.21, 90, 0.6, 0.45, "#8a4b3a"),
        (7.51, 5.2, 0, 0.7, 0.9, "#4c6a78"),
        (7.51, 1.6, 0, 0.55, 0.75, "#a0703c"),
        (20.9, 7.51, 90, 0.9, 0.6, "#68794f"),
        (16.0, 15.84, -90, 0.0, 0.0, ""),
        (14.9, 37.2, 180, 1.1, 0.75, "#a84432"),
        (17.2, 23.59, -90, 0.55, 0.8, "#dcd8cc"),
    ):
        if tone:
            out.append(put("panel", e, n, face, base=1.35, width=w, height=h, colour=tone,
                           frame="dark"))  # fmt: skip
    return out


def items():
    """The front desk, the fountain's recess, the stair: boxes."""
    out = []
    # the desk, an L of red-brown wood: a high front to the hall, a lower arm to the entrance
    out += [box(13.05, 13.13, 28.45, 32.3, 0.0, 1.06, CHERRY, "wood"),
            box(13.0, 13.42, 28.4, 32.35, 1.06, 1.1, "#8f5836", "wood"),
            box(13.42, 13.9, 28.5, 32.3, 0.72, 0.75, "#8f5836", "wood"),
            box(13.13, 14.55, 28.45, 28.53, 0.0, 0.84, CHERRY, "wood"),
            box(13.13, 14.6, 28.4, 29.0, 0.84, 0.88, "#8f5836", "wood"),
            box(13.03, 13.05, 29.6, 31.1, 0.05, 0.9, "#4a2a22", "wood")]  # fmt: skip
    for n in (29.3, 31.15):
        out += [box(13.5, 13.53, n, n + 0.52, 0.85, 1.17, "#1a2333"),
                box(13.5, 13.55, n + 0.22, n + 0.3, 0.75, 0.87, DARK, "metal")]  # fmt: skip
    # the recess with the drinking fountain
    out += [box(6.6, 6.62, 29.0, 30.2, 0.0, 1.1, WOOD, "wood"),
            box(6.62, 6.95, 29.35, 29.85, 0.75, 0.95, "#b9bcbf", "metal")]  # fmt: skip
    # the stair goes up to the west behind its railing; its first landing is the end
    for k in range(9):
        out.append(box(5.4 - 0.29 * (k + 1), 5.4 - 0.29 * k, 26.6, 28.18, 0.0, 0.17 * (k + 1),
                       "#4c4a45", "concrete"))  # fmt: skip
    out.append(box(1.62, 2.79, 24.32, 28.18, 1.5, 1.7, "#4c4a45", "concrete"))
    yellow = ("#d9bd6c", "plaster")
    out += [box(1.62, 2.75, 24.32, 26.5, 0.0, 1.5, *yellow),
            box(1.6, 1.62, 24.3, 28.2, 1.7, WELL_TOP, *yellow),
            box(1.6, WELL_E, 24.3, 24.32, 0.0, WELL_TOP, *yellow),
            box(1.6, WELL_E, 28.18, 28.2, 0.0, WELL_TOP, *yellow),
            box(WELL_E, 7.29, 24.3, 24.32, 0.0, 3.18, *yellow),
            box(WELL_E, 7.29, 28.18, 28.2, 0.0, 3.18, *yellow),
            box(WELL_E, WELL_E + 0.02, 24.32, 28.18, 3.19, WELL_TOP, *yellow)]  # fmt: skip
    return out


def stair_rail(m):
    """Green bars and a wooden hand rail beside the stair's steps and along its landing."""
    for k in range(37):
        s = 0.1 * k
        foot = max(0.17, 1.7 - 0.586 * max(0.0, s - 1.1)) if s > 1.1 else 1.7
        post = k % 9 == 0
        e, r = 1.75 + s, 0.02 if post else 0.008
        m.box(at(e, 26.55), _turn((1, 0))[:2], (r, r), FLOOR + foot, FLOOR + foot + 0.9, RAIL)
    for a, z, b, y in ((1.7, 1.7, 2.85, 1.7), (2.85, 1.7, 5.45, 0.17)):
        for up, r, mat in ((0.9, 0.03, HAND), (0.12, 0.014, RAIL)):
            ring = lambda e, h, r=r: [(*at(e, 26.55 + d), FLOOR + h + u)  # noqa: E731
                                      for d, u in ((-r, -r), (r, -r), (r, r), (-r, r))]  # fmt: skip
            low, top = ring(a, z + up), ring(b, y + up)
            for k in range(4):
                j = (k + 1) % 4
                m.poly([low[k], top[k], top[j], low[j]][::-1], mat)


def cove(m):
    """The hall's ceiling: it rises in a bow from a line of light along the walls to a flat field
    round the opening."""
    e0, e1, n0, n1 = HALL
    steps = ((0.0, 43.5), (0.06, 43.72), (0.2, 43.98), (0.42, 44.17), (0.7, 44.29), (1.0, COVE))
    ring = lambda d, z: [(*at(e0 + d, n0 + d), z), (*at(e1 - d, n0 + d), z),  # noqa: E731
                         (*at(e1 - d, n1 - d), z), (*at(e0 + d, n1 - d), z)]  # fmt: skip
    mats = (fitted.finish("paint", fitted.LAMP), PLAIN, PLAIN, PLAIN, PLAIN)
    for (d, z), (c, y), mat in zip(steps, steps[1:], mats, strict=False):
        low, top = ring(d, z), ring(c, y)
        for k in range(4):
            j = (k + 1) % 4
            m.poly([low[j], low[k], top[k], top[j]], mat)
    a, b, c, d = WELL
    down = lambda q0, q1, r0, r1, z, mat: m.poly(  # noqa: E731
        [(*at(*p), z) for p in square(q0, q1, r0, r1)[::-1]], mat
    )
    for q in ((e0 + 1, a, n0 + 1, n1 - 1), (b, e1 - 1, n0 + 1, n1 - 1), (a, b, n0 + 1, c),
              (a, b, d, n1 - 1)):  # fmt: skip
        down(*q, COVE, PLAIN)
    well = square(a, b, c, d)
    for k in range(4):  # the opening's sides, then a line of wood at its edge
        p, q = (at(*well[j]) for j in (k, (k + 1) % 4))
        m.poly([(*q, COVE), (*p, COVE), (*p, OVER + 0.06), (*q, OVER + 0.06)], SHADE)
    # the beam between the hall and the low ceiling north of it
    f = box(7.5, 14.7, n1, n1 + 0.35, BEAM, 3.9, WALL)
    m.prism([at(*p) for p in f["ring"]], f["z0"], f["z1"], BEIGE, bottom=True)


def over(m):
    """What one sees of the next floor through the opening: its floor, the railing, shelves, walls,
    beams and small lamps."""
    a, b, c, d = WELL
    e0, e1, n0, n1 = 3.6, 17.6, 7.8, 32.4
    for q in ((e0, a, n0, n1), (b, e1, n0, n1), (a, b, n0, c), (a, b, d, n1)):
        m.poly([(*at(*p), OVER) for p in square(*q)], fitted.finish("carpet", SAGE))
    room = square(e0, e1, n0, n1)
    for k in range(4):
        p, q = (at(*room[j]) for j in (k, (k + 1) % 4))
        m.poly([(*q, OVER), (*p, OVER), (*p, ROOF), (*q, ROOF)], BEIGE)
    m.poly([(*at(*p), ROOF) for p in room[::-1]], PLAIN)
    for n in (12.0, 16.4, 20.8, 25.2):
        m.prism([at(*p) for p in square(e0, e1, n - 0.2, n + 0.2)], ROOF - 0.4, ROOF, BEIGE,
                bottom=True, top=False)  # fmt: skip
    # the railing: posts, thin bars, a rail of wood
    for p, q in ((a, c), (b, c)), ((b, c), (b, d)), ((b, d), (a, d)), ((a, d), (a, c)):
        long = abs(q[0] - p[0]) + abs(q[1] - p[1])
        way = ((q[0] - p[0]) / long, (q[1] - p[1]) / long)
        x = _turn(way)
        frame = Shaped(m, (*at(*p), OVER), x, (-x[1], x[0], 0))
        for z0, z1, r, mat in ((0.95, 1.0, 0.035, HAND), (0.1, 0.13, 0.015, RAIL),
                               (0.86, 0.89, 0.015, RAIL)):  # fmt: skip
            frame.box((0, long), (-r, r), (z0, z1), mat)
        count = round(long / 0.16)
        for k in range(count + 1):
            s, post = long * k / count, k % 10 == 0
            r, top = (0.022, 0.95) if post else (0.008, 0.87)
            frame.box((s - r, s + r), (-r, r), (0.0 if post else 0.11, top), RAIL)
    lamps = [put("light", e, n, 0, length=0.3, width=0.3, height=ROOF - OVER - 0.005)
             for e in (9.4, 11.8) for n in (10.2, 14.2, 18.6, 23.0, 27.2)]  # fmt: skip
    places = (11.0, 13.4, 15.2, 17.6, 19.4, 22.0, 23.8, 26.6)
    rows = [put("bookcase", e, n, 90, width=3.4, shelves=6) for e in (6.2, 15.2) for n in places]
    fitted.parts(m, at, OVER, lamps + rows, "over")


def _turn(way):
    (x0, y0), (x1, y1) = at(0, 0), at(*way)
    return (x1 - x0, y1 - y0, 0)


def blinds(m):
    """What closes the windows near this room with no room behind them, as the glass near a room
    is drawn clear (viewer/rooms-math.js GLASS_GROW): dark sheets below, pale roller blinds in the
    room's light above."""

    def sheet(p, q, low, high, mat):
        p, q = at(*p), at(*q)
        m.poly([(*p, low), (*q, low), (*q, high), (*p, high)], mat)

    for p, q in (((5.3, -0.2), (8.25, -0.2)), ((-0.15, 10.1), (-0.15, 8.0)),
                 ((-0.15, 18.4), (-0.15, 15.6))):  # fmt: skip
        sheet(p, q, 41.4, 44.0, BLIND)
    for p, q in (((5.3, 0.1), (14.8, 0.1)), ((15.0, -1.15), (22.4, -1.15)),
                 ((23.3, 0.1), (23.3, 7.3)), ((22.2, 7.6), (22.2, 30.05)),
                 ((14.8, 38.7), (7.6, 38.7)), ((0.15, 18.4), (0.15, 8.0))):  # fmt: skip
        sheet(p, q, 43.86, 48.5, CLOTH)


def draw(m):
    plan = {
        "name": "college_library", "floor": FLOOR, "ceiling": TOP, "outline": RING,
        "skirting": WOOD, "skirting_height": 0.1, "door_paint": WOOD, "bar_paint": GREEN,
        "wall_paint": WALL,
        "doors": "glass", "walls": walls(), "slabs": floors(), "items": items(),
        "fitout": windows() + ceilings() + furniture(),
    }  # fmt: skip
    fitted.floor(m, at, plan)
    stair_rail(m)
    cove(m)
    over(m)
    blinds(m)


def ways():
    """Where one walks on this floor, and its rooms for the search. The middles of the gaps between
    the furniture, from the plan above; the names are what stands in each room, not its sign."""
    points = {
        "vestibule": (21.6, 26.4), "passage": (16.2, 26.4), "hall": (13.9, 26.7),
        "hall_west": (8.75, 26.9), "west_mid": (8.5, 14.4), "west_low": (8.35, 12.0),
        "west_south": (8.25, 9.2), "south_door": (8.25, 6.9), "south": (8.5, 4.6),
        "south_east": (13.6, 2.95), "art": (15.6, 2.95),
        "east_lab": (13.9, 19.28), "lab": (16.0, 19.35), "east_mid": (13.9, 12.35),
        "reading": (16.2, 12.35), "lounge": (6.6, 12.0), "lounge_north": (5.9, 14.35),
        "study_rooms": (2.3, 14.35), "desk": (12.3, 30.4), "study": (11.4, 33.5),
        "hall_north": (12.3, 26.9),
    }  # fmt: skip
    walks = [
        ("vestibule", "passage"), ("passage", "hall"), ("hall", "hall_north"),
        ("hall_north", "hall_west"), ("hall_north", "desk"), ("desk", "study"),
        ("hall_west", "west_mid"), ("west_mid", "west_low"), ("west_low", "west_south"),
        ("west_south", "south_door"), ("south_door", "south"), ("south", "south_east"),
        ("south_east", "art"), ("hall", "east_lab"), ("east_lab", "lab"),
        ("east_lab", "east_mid"),
        ("east_mid", "reading"), ("west_low", "lounge"),
        ("west_mid", "lounge_north"), ("lounge_north", "study_rooms"),
    ]  # fmt: skip
    return {
        "building": "College library", "walks": walks,
        "points": {name: at(*p) for name, p in points.items()},
        "street": at(23.9, outside.DORMER[1]), "inside": "vestibule",
        "stairs": True,  # five steps before the only door that the photographs show (library.py)
        "rooms": {"Front desk": "desk", "Study space": "study", "Lounge": "lounge",
                  "Study rooms": "study_rooms", "Reading room": "reading",
                  "Computing lab": "lab", "Art room": "art"},
    }  # fmt: skip


def room(p):
    return {
        "door": (*at(22.45, outside.DORMER[1]), FLOOR),
        "floor": FLOOR,
        "ceiling": ROOF + 0.5,  # the light of a room ends half a metre under the top
        "ring": [at(*q) for q in RING],
        "edge": 0.02,
        "ways": ways(),
        "draw": draw,
    }
