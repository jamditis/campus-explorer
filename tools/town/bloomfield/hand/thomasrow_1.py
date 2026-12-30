"""The gabled houses at 108 to 116 Thomas Street. The outlines join three of them in one building of
the plan and two in another; here each is a house of its own, with its own colours.

The walls' and trims' colours, the bay, the curved hood, the ornate gable, the hip porch and the
gambrel
were seen in the street (October 2026). Places, heights and the roofs' colours are from the 2023
scan and
the 2020 aerial. UNVERIFIED: windows, doors, posts, rails and what else the houses have."""

import math

import houses
import looks
from facade import Wall
from shapely.affinity import affine_transform
from shapely.geometry import Point, box
from shapely.ops import unary_union

IDS = {"s-428_-504", "s-426_-484"}
LOW = 38.69
UNSURE = ["windows", "door", "roof", "porches", "chimneys", "dormers"]
SOUTH = dict(at=[-442.94, -495.2], turn=[-0.01786, -0.99984])  # x runs south, y east
NORTH = dict(at=[-440.61, -491.56], turn=[0.99999, 0.00398])  # x runs east, y north


def rows(low, up, attic, **more):
    """The windows of a house: its front, few at the sides, plain ones behind."""
    side = {"1": [[0.2, "sash"], [0.5, "sash"], [0.8, "sash"]],
            "2": [[0.2, "sash"], [0.55, "sash"], [0.8, "sash"]]}  # fmt: skip
    return {"front": {"1": low, "2": up, "3": up, "attic": attic}, "left": side, "right": side,
            "back": {"1": 1, "2": 2, "attic": []}, **more}  # fmt: skip


HOUSES = [
    dict(SOUTH, id="112", parts=[[0.2, 6.9, 9.4, 18.4, "ridge_y", 6.9, 0.79], [0.2, 5.4, 6,
    9.4, "flat", 6.4, 0],
                                 [0.2, 5, 2, 6, "ridge_y", 3.3, 0.33]], chimneys=[[1.2, 9.9, 9.4]],
         says=dict(wall=["siding", "#e4e2da"], roof="#857660", door="#5a2a26",
         trim="#f1efe8", bargeboard=True, returns=True,
                   windows=rows([[0.24, "door", {"light": 0.5}], [0.66,
                   "pair"]], 2, [[0.5, "sash"]]),
                   porches=[dict(kind="open", at=0.5, wide=6.5, deep=2.3,
                   posts="turned", roof="hip")])),
    dict(SOUTH, id="110", parts=[[7.4, 14.6, 9.2, 19.6, "ridge_y", 6.6, 0.76], [7.6, 13.5, 6,
    9.2, "flat", 3.9, 0]],
         chimneys=[[10.75, 13, 10.5]],
         says=dict(wall=["siding", "#e3d7a4"], roof="#57565a", door="#e8e6df", trim="#efeee8",
                   windows=rows([[0.26, "door", {"light": 0.5}], [0.7, "sash"]],
                   [[0.27, "sash"], [0.7, "sash"]], [[0.5, "small"]]),
                   bays=[dict(side="front", at=0.7, wide=2.9, deep=0.8,
                   floors=[1], roof="hip", wall=["siding", "#8fa0ac"])],
                   porches=[dict(kind="stoop", at=0.26, wide=2.0, deep=1.4)])),
    dict(SOUTH, id="108", parts=[[15.4, 22.8, 9, 17.6, "ridge_y", 7.0, 0.75], [15.5, 20.5, 6,
    9, "flat", 6.5, 0],
                                 [16, 20, 4, 6, "flat", 3.9, 0]], chimneys=[[20.2, 9.5, 9.6]],
         says=dict(wall=["siding", "#e6e4dc"], roof="#8d7a62", door="#2f4236", trim="#ebe7db",
                   windows=rows([[0.25, "door", {"light": 0.6}], [0.66,
                   "pair"]], 2, [[0.5, "pair"]]),
                   porches=[dict(kind="enclosed", at=0.5, wide=6.6, deep=2.0,
                   roof="shed", wall=["siding", "#e6e4dc"])])),
    dict(NORTH, id="114", parts=[[7.5, 16.5, 0.2, 8.7, "ridge_x", 6.5, 0.75], [0.6, 7.5, 2.5,
    8.2, "flat", 6.2, 0],
                                 [0.6, 7.5, 0.2, 2.5, "flat", 3.6, 0]], chimneys=[[8.4, 4.0, 11.0]],
         says=dict(wall=["siding", "#bcb3a1"], roof="#74504a", door="#5e2624", trim="#6e2d2a", frame="#e4e0d6",  # noqa: E501
                   windows=rows([[0.17, "sash"], [0.45, "sash"], [0.8, "door",
                   {"light": 0.5}]], [[0.28, "sash"], [0.72, "sash"]], [[0.5,
                   "sash"]]),
                   porches=[dict(kind="open", at=0.5, wide=8.0, deep=2.4,
                   posts="box", roof="hip")])),
    dict(NORTH, id="116", parts=[[7.8, 16.5, 9.3, 17.3, "gambrel_x", 7.0, 1.12], [2.6, 7.8,
    9.3, 15.5, "flat", 7.0, 0],
                                 [0.2, 2.6, 9.3, 13.4, "flat", 4.2, 0]], chimneys=[],
         says=dict(wall=["siding", "#c3c8bd"], roof="#5f6b66", door="#5a2a26", trim="#f0eee6",
                   dormers=[dict(side="left", at=0.72, wide=2.8, roof="shed", back=1.0, windows=2)],
                   windows=rows([[0.17, "door", {"light": 0.5}], [0.33, "door",
                   {"light": 0.5}], [0.72, "pair"]],
                                [[0.25, "door", {"light": 0.5}],
                                [0.73, "sash"]], [[0.5,
                                "triple"]]),
                   porches=[dict(kind="two", at=0.5, wide=7.6, deep=2.3,
                   posts="square", roof="flat")])),
]  # fmt: skip


def footprint():
    """The ground under the walls, which stand in from the eaves."""
    out = []
    for h in HOUSES:
        (ax, ay), (c, s) = h["at"], h["turn"]
        for x0, x1, y0, y1, *_ in h["parts"]:
            ring = box(x0 + 0.4, y0 + 0.4, x1 - 0.4, y1 - 0.4)
            out.append(affine_transform(ring, [c, -s, s, c, ax, ay]))
    return unary_union(out)


def hood(m, home, wide=1.9, deep=0.95, rise=0.5):
    """A small curved roof over the front door."""
    s = home.head
    t = home.groups[0][0]
    face, sign = home.wall_line(home.owner(s, t, 1), s), home.sign(s)
    spot = lambda q: (sign * q, face) if s in "sn" else (face, sign * q)  # noqa: E731
    w = Wall(m, home.xy(*spot(t - wide / 2)), home.xy(*spot(t + wide / 2)), home.mats)
    z = home.low + home.base + 2.4
    arc = [
        (wide * (1 - math.cos(math.pi * k / 6)) / 2, z + rise * math.sin(math.pi * k / 6))
        for k in range(7)
    ]
    m.poly([w.at(a, b, deep) for a, b in arc], home.mats["trim"])
    for (a, za), (b, zb) in zip(arc, arc[1:], strict=False):
        m.poly([w.at(a, za, deep), w.at(b, zb, deep), w.at(b, zb), w.at(a, za)], home.mats["roof"])
    w.slab(0, wide, z - 0.12, z, deep, "trim")


def build(m, p):
    road = p.shape("road")
    for h in HOUSES:
        says = h["says"] | {"front": "e", "unverified": UNSURE}
        row = {k: v for k, v in h.items() if k != "says"} | {"low": LOW, "use": "house"}
        row = looks.shaped(row, says, 1900)
        home = houses.House(
            m, row, looks.home_mats(row, says), p.z, lambda x, y: road.distance(Point(x, y))
        )
        with m.inferred(looks.guessed(row, says).__contains__):
            home.build(1)
            if h["id"] == "110":
                hood(m, home)
