"""Houses that the plan holds two to one outline, each drawn as a house of its own: 15 and 17 High
Street, 25 and 27 High Street, 209 and 211, 210 and 212 Hillside Avenue in Glen Ridge.

Storeys, walls, roof forms, porches and later changes are from the Glen Ridge nomination (1978-80),
outlines and heights from the plan. UNVERIFIED: the colours, the windows that the entries do not
name, and the porch of 211, of which there is no entry."""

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


def two(at):
    """The two front doors of a two-family house, side by side."""
    return [[at - 0.075, "door", D], [at + 0.075, "door", D]]


def look(unsure, **k):
    return {"src": SRC, "unverified": ["trim", "door", *unsure], "trim": WHITE, "chimneys": []} | k


HIGH15 = look(
    ["wall", "windows"],
    wall=["siding", "#d6d0bd"],
    door="#3b2d24",
    front="nw",
    roof="#6e7073",
    parts=[[0, 9.5, 0.5, 13.5, "hip", 5.75, 0.6]],
    chimneys=[[5.5, 6.5, 9.6]],
    porches=[
        {"kind": "open", "at": 0.72, "wide": 5.4, "deep": 2.9, "roof": "flat", "posts": "square"}
    ],
    dormers=[
        {
            "side": "front",
            "at": 0.5,
            "wide": 2.6,
            "high": 1.5,
            "back": 0.8,
            "roof": "shed",
            "windows": 2,
        }
    ],
    windows={
        "front": {"1": [[0.72, "door", D], [0.24, "pair"]], "2": [[0.24, "pair"], [0.76, "pair"]]}
    },
)
HIGH17 = look(
    ["returns", "windows"],
    wall=["siding", "#e9e7de"],
    door="#26323f",
    front="nw",
    roof="#53585c",
    parts=[[11, 20.5, 2.5, 13.5, "ridge_y", 6.3, 0.85]],
    returns=True,
    pier=["siding", "#e9e7de"],
    porches=[
        {"kind": "open", "wide": 9.2, "deep": 2.5, "roof": "flat", "posts": "pier", "rail": "wall"}
    ],
    windows={"front": {"1": [[0.24, "door", D], [0.68, "pair"]], "2": 2, "attic": [[0.5, "pair"]]}},
)
HIGH25 = look(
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
HIGH27 = look(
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
HILL211 = look(
    ["wall", "windows", "porches", "bays", "parts"],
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
HILL209 = look(
    ["windows"],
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
            "posts": "pier",
            "rail": "wall",
            "height": 3.65,
        }
    ],
    bays=[UPPER],
    windows={
        "front": {
            "1": [*two(0.76), [0.28, "pair"]],
            "2": [],
            "attic": [[0.4, "sash"], [0.6, "sash"]],
        }
    },
)
HILL212 = look(
    ["wall", "windows"],
    wall=["siding", "#dcd3bb"],
    door="#4a3b32",
    front="se",
    roof="#6a5c55",
    parts=[[4.0, 17, 0.4, 7.7, "gambrel_x", 7.2, 1.3], [17, 19, 0.6, 7.5, "flat", 7.7, 0]],
    porches=[{"kind": "enclosed", "wide": 7.1, "deep": 2.5, "roof": "flat", "height": 3.65}],
    bays=[UPPER],
    windows={
        "front": {
            "1": [*two(0.24), [0.72, "pair"]],
            "2": [],
            "attic": [[0.4, "sash"], [0.6, "sash"]],
        }
    },
)
HILL210 = look(
    [],
    wall=["siding", "#e8e6dd"],
    door="#5a2a26",
    front="se",
    roof="#a9adaa",
    parts=[[3.6, 16.6, 8.5, 16.3, "gambrel_x", 7.25, 1.2], [16.6, 19.4, 8.7, 16.1, "flat", 7.7, 0]],
    porches=[
        {"kind": "open", "wide": 7.6, "deep": 2.6, "roof": "flat", "posts": "round", "height": 3.65}
    ],
    bays=[UPPER | {"windows": "triple"}],
    windows={"front": {"1": [*two(0.24), [0.72, "pair"]], "2": [], "attic": TRIPLE}},
)

PAIRS = {  # the plan's outline: where its frame begins, the way its x runs, its ground, the houses
    "s-354_470": ([-350.87, 457.56], [0.4571, 0.88942], 54.84, [HIGH15, HIGH17]),
    "s-323_532": ([-322.18, 519.85], [0.47947, 0.87756], 54.39, [HIGH25, HIGH27]),
    "s-251_492": ([-238.46, 495.27], [-0.88404, 0.46741], 49.32, [HILL211, HILL209]),
    "s-290_512": ([-276.66, 514.65], [-0.88832, 0.45922], 51.47, [HILL212, HILL210]),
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
        home = houses.House(
            m, b, looks.home_mats(b, said), p.z, lambda s, t: road.distance(Point(s, t))
        )
        with m.inferred(looks.guessed(b, said).__contains__):
            home.build(p.own.detail(first))
        if home.doorway:
            p.homes.append((b["id"], *home.doorway))
        p.fronts += home.fronts
