"""Houses that the plan holds two to one outline, each drawn as a house of its own: s-354_470,
s-323_532, s-251_492 and s-290_512.

Storeys, walls, roof forms, porches and later changes are from the Glen Ridge nomination (1978-80),
outlines and heights from the plan; what was seen in the street stands beside the houses.
UNVERIFIED: the colours, but where a source is named; the windows that no source names; the porch
of the north house of s-251_492, of which there is no entry."""

import houses
import looks
from shapely.geometry import Point, Polygon
from shapely.ops import unary_union

SRC = ["Glen Ridge nomination 1978-80"]
D = {"light": 0.55}
WHITE = "#ece9e1"
LIGHTS = [
    [-0.105, "sash", {"w": 0.55, "h": 1.05, "sill": 0.06}],
    [0, "sash", {"w": 0.85, "h": 1.35, "sill": 0.06}],
    [0.105, "sash", {"w": 0.55, "h": 1.05, "sill": 0.06}],
]
TRIPLE = [[0.5 + a, k, q] for a, k, q in LIGHTS]
SMALL = {"w": 0.7}
UPPER = {
    "side": "front",
    "at": 0.5,
    "floors": [2],
    "shape": "square",
    "wide": 6.6,
    "deep": 2.0,
    "roof": "flat",
    "windows": "pair",
}

SIDE = {"wide": 2.2, "high": 1.5, "back": 0.3, "roof": "gable", "windows": 1}


def two(at):
    """The two front doors of a two-family house, side by side."""
    return [[at - 0.075, "door", D], [at + 0.075, "door", D]]


def look(unsure, seen=(), **k):
    unsure = [key for key in ("trim", "door", *unsure) if key not in seen]
    return {"src": SRC, "unverified": unsure, "trim": WHITE, "chimneys": []} | k


# Their colours, the porches, the chimney of S354_LEFT and the middle door of S354_RIGHT: seen in
# the street, view of 2025. The shed dormer in the north slope and where the chimney stands:
# aerial 2020. Roof, siding and brown brick chimney of S354_RIGHT: seen from above in Google Earth,
# by eye, December 2026; the windows of its south wall: seen in the street, view of 2025.
S354_LEFT = look(
    ["windows"],
    wall=["siding", "#2c3d5c"],
    trim="#f2f0ea",
    door="#3b2d24",
    front="nw",
    roof="#4b5054",
    parts=[[0, 9.5, 0.5, 13.5, "hip", 5.75, 0.6]],
    porches=[
        {"kind": "open", "at": 0.74, "wide": 2.8, "deep": 2.2, "roof": "flat", "posts": "square"}
    ],
    dormers=[
        {
            "side": "left",
            "at": 0.62,
            "wide": 2.6,
            "high": 1.3,
            "back": 1.0,
            "roof": "shed",
            "windows": 2,
        }
    ],
    windows={
        "front": {
            "1": [[0.74, "door", D], [0.13, "sash"]],
            "2": [[0.13, "sash"], [0.74, "pair"]],
        }
    },
    fences=[
        {
            "kind": "hedge",
            "side": "right",
            "out": 1.6,
            "high": 1.2,
            "from": -0.45,
            "to": 0.35,
        }
    ],
)
SIDELIGHT = {"w": 0.34, "h": 2.0, "sill": 0.1, "panes": [1, 3, 1, 1]}
S354_RIGHT = look(
    ["windows.left", "windows.back", "windows.front.1", "returns"],
    seen=["trim", "door"],
    src=[
        *SRC,
        "seen in the street, view of 2025",
        "seen from above in Google Earth, by eye, December 2026",
    ],
    wall=["siding", "#c9c2b3"],
    trim="#f2f0ea",
    door="#a35f30",
    front="nw",
    roof="#525c66",
    parts=[[11, 20.5, 2.5, 13.5, "ridge_y", 6.3, 0.85]],
    chimneys=[[19.4, 7.5, 10.2]],
    chimney="#75503f",
    base_high=0.95,
    returns=True,
    porches=[
        {
            "kind": "open",
            "wide": 9.2,
            "deep": 2.5,
            "roof": "hip",
            "posts": "square",
            "steps": 0.5,
            "colors": {"roof": "#48525c", "steps": ["concrete", "#e9e6de"]},
        }
    ],
    windows={
        "front": {
            "1": [
                [0.5, "door", D],
                [0.419, "sash", SIDELIGHT],
                [0.581, "sash", SIDELIGHT],
                [0.18, "pair"],
                [0.82, "pair"],
            ],
            "2": [[0.5, "triple", {"w": 3.6, "leaves": 4}]],
            "attic": [[0.5, "square"]],
        },
        "right": {"1": [[0.3, "pair"], [0.7, "sash"]], "2": [[0.3, "sash"], [0.7, "sash"]]},
    },
)
S323_LEFT = look(
    ["wall", "windows"],
    wall=["siding", "#c9c3ae"],
    door="#5a2a26",
    front="nw",
    roof="#6b6d6e",
    parts=[[0, 9.0, 2.5, 12, "gambrel_x", 4.3, 1.24], [3, 7.5, 0, 2.5, "flat", 6.6, 0]],
    chimneys=[[4.0, 6.5, 11.4]],
    pier=["siding", "#c9c3ae"],
    porches=[
        {"kind": "open", "wide": 9.0, "deep": 2.6, "roof": "shed", "posts": "pier", "height": 3.55}
    ],
    dormers=[
        {
            "side": "front",
            "at": 0.5,
            "wide": 6.2,
            "high": 1.75,
            "back": 0.55,
            "roof": "shed",
            "windows": 4,
        }
    ],
    windows={
        "front": {"1": [[0.5, "door", D], [0.2, "pair"], [0.8, "pair"]]},
        "right": {"1": 3, "attic": 2},
        "left": {"1": 3, "attic": 2},
    },
)
S323_RIGHT = look(
    ["windows"],
    walls={
        "1": ["brick", "#8c5545"],
        "2+": ["shingles", "#dcd8ca"],
        "gable": ["shingles", "#dcd8ca"],
    },
    door="#2f4236",
    front="nw",
    roof="#77797a",
    parts=[[10.4, 20.2, 0.5, 13.2, "gambrel_y", 3.75, 1.25]],
    chimneys=[[16.0, 6.5, 10.5]],
    porches=[{"kind": "stoop", "at": 0.5, "hood": True, "roof": "gable", "wide": 2.4, "deep": 1.3}],
    windows={
        "front": {
            "1": [[0.5, "door", D], [0.18, "pair"], [0.82, "pair"]],
            "attic": [
                [0.3, "sash", {"w": 0.95, "h": 1.4}],
                [0.5, "sash", {"w": 0.95, "h": 1.4}],
                [0.7, "sash", {"w": 0.95, "h": 1.4}],
            ],
        },
        "right": {"1": 3},
        "left": {"1": 3},
    },
)
S251_NORTH = look(
    ["wall", "windows", "porches", "bays", "parts"],
    src=[*SRC, "aerial 2020"],
    wall=["siding", "#c5cbc6"],
    door="#5a2a26",
    front="nw",
    roof="#80878a",
    parts=[[4.6, 17, 0.4, 8.2, "gambrel_x", 7.2, 1.22], [0.6, 4.6, 0.8, 8.0, "flat", 7.8, 0]],
    porches=[
        {"kind": "open", "wide": 7.4, "deep": 2.4, "roof": "flat", "posts": "round", "height": 3.65}
    ],
    bays=[UPPER | {"wide": 5.4}],
    windows={
        "front": {
            "1": [*two(0.24), [0.72, "pair"]],
            "2": [[0.08, "sash", {"w": 0.6}], [0.92, "sash", {"w": 0.6}]],
            "attic": TRIPLE,
        }
    },
)
S251_SOUTH = look(
    ["walls", "windows"],
    src=[*SRC, "aerial 2020"],
    walls={
        "1": ["siding", "#e2dac4"],
        "2+": ["shingles", "#a4977c"],
        "gable": ["shingles", "#a4977c"],
    },
    door="#3b2d24",
    front="nw",
    roof="#a48d78",
    pier=["shingles", "#a4977c"],
    parts=[[5.0, 17, 9.4, 17.2, "gambrel_x", 7.2, 1.18], [0.6, 5.0, 9.6, 17.0, "flat", 7.8, 0]],
    porches=[
        {
            "kind": "open",
            "wide": 7.4,
            "deep": 2.5,
            "roof": "flat",
            "posts": "box",
            "rail": "wall",
            "height": 3.65,
        }
    ],
    bays=[UPPER],
    dormers=[SIDE | {"side": "left", "at": 0.7}],
    windows={
        "front": {
            "1": [*two(0.76), [0.28, "pair"]],
            "2": [],
            "attic": [[0.4, "sash"], [0.6, "sash"]],
        }
    },
)
S290_NORTH = {  # blurred in the street: a plain usual house on the plan's roofs
    "unverified": True,
    "front": "se",
    "parts": [[4.0, 17, 0.4, 7.7, "gambrel_x", 7.2, 1.3], [17, 19, 0.6, 7.5, "flat", 7.7, 0]],
}
# Walls, the two-storey porch right with its white rails, the yellow-orange double door on high
# steps: seen in the street, view of 2025. Roof and dormer: aerial 2020.
# UNVERIFIED: the upper door, in the white of the trim.
S290_SOUTH = look(
    ["bays", "windows"],
    seen=["trim", "door"],
    src=[*SRC, "seen in the street, view of 2025", "aerial 2020"],
    wall=["siding", "#efeee8"],
    trim="#f4f3ee",
    door="#dc9a35",
    front="se",
    roof="#949c97",
    parts=[[3.6, 16.6, 8.5, 16.3, "gambrel_x", 7.25, 1.2], [16.6, 19.4, 8.7, 16.1, "flat", 7.7, 0]],
    porches=[
        {
            "kind": "two",
            "at": 0.69,
            "wide": 4.9,
            "deep": 2.6,
            "roof": "flat",
            "posts": "round",
            "flight": 2.0,
        }
    ],
    bays=[
        {
            "side": "front",
            "at": 0.18,
            "floors": [1, 2],
            "shape": "canted",
            "wide": 2.6,
            "deep": 0.9,
            "roof": "flat",
        }
    ],
    dormers=[SIDE | {"side": "right", "at": 0.47}],
    windows={
        "front": {
            "1": [[0.55, "double", {"light": 0.6}], [0.86, "sash"]],
            "2": [[0.55, "door", D | {"mat": "trim"}], [0.84, "sash"]],
            "attic": TRIPLE,
        }
    },
)

PAIRS = {  # the plan's outline: where its frame begins, the way its x runs, its ground, the houses
    "s-354_470": ([-350.87, 457.56], [0.4571, 0.88942], 54.84, [S354_LEFT, S354_RIGHT]),
    "s-323_532": ([-322.18, 519.85], [0.47947, 0.87756], 54.39, [S323_LEFT, S323_RIGHT]),
    "s-251_492": ([-238.46, 495.27], [-0.88404, 0.46741], 49.32, [S251_NORTH, S251_SOUTH]),
    "s-290_512": ([-276.66, 514.65], [-0.88832, 0.45922], 51.47, [S290_NORTH, S290_SOUTH]),
}
IDS = set(PAIRS)


def rows():
    for key, (at, turn, low, each) in PAIRS.items():
        for said in each:
            row = {
                "id": key,
                "at": at,
                "turn": turn,
                "low": low,
                "parts": said["parts"],
                "use": "house",
            }
            yield looks.shaped(row, said, 1908), said


def front_chimney(m, p, b):
    """The broad chimney of red-brown brick before the front wall of S354_LEFT (seen in the street,
    view of 2025; its place from the aerial of 2020). UNVERIFIED: how wide it is, its shoulders."""
    u, (x, y), brick = b["turn"], b["at"], looks.material("brick", "#8c4a38")
    at = lambda s, t: (x + u[0] * s - u[1] * t, y + u[1] * s + u[0] * t)  # noqa: E731
    low, s, t = b["low"], 6.3, 13.8
    foot = p.z(*at(s, t)) - 0.3
    m.box(at(s, t), u, (0.95, 0.36), foot, low + 3.6, brick)
    m.box(at(s, t), u, (0.72, 0.36), low + 3.6, low + 8.6, brick)
    m.box(at(s, t), u, (0.8, 0.44), low + 8.6, low + 8.8, brick, bottom=True)


def footprint():
    from build import footprint as ground

    return unary_union([ground(b) for b, _ in rows()])


def build(m, p):
    road, here = p.shape("road"), {b["id"] for b in p.d["buildings"]}
    for b, said in rows():
        if b["id"] not in here:
            continue
        u, (x, y) = b["turn"], b["at"]
        q = b["parts"][0]
        first = Polygon(
            [
                (x + u[0] * s - u[1] * t, y + u[1] * s + u[0] * t)
                for s, t in ((q[0], q[2]), (q[1], q[2]), (q[1], q[3]), (q[0], q[3]))
            ]
        )
        mats = looks.home_mats(b, said)
        if "chimney" in said:
            mats["chimney"] = looks.material("brick", said["chimney"])
        home = houses.House(m, b, mats, p.z, lambda s, t: road.distance(Point(s, t)))
        with m.inferred(looks.guessed(b, said).__contains__):
            home.build(p.own.detail(first))
        if said is S354_LEFT:
            front_chimney(m, p, b)
        if home.doorway:
            p.homes.append((b["id"], *home.doorway))
        p.fronts += home.fronts
