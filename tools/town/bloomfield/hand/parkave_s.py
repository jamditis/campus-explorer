"""The apartments round a court at Park Avenue, Hillside Avenue and Edgewood Road.

Outline and heights are from the plan, the court and the row of houses in the east from the 2020
aerial. The south side is from a photograph of 2019 (commons.wikimedia.org/wiki/
File:Christ_Church_in_Bloomfield_%26_Glen_Ridge.jpg): three floors of orange brick with pale bands,
bays and iron balconies, over them two floors of pale stucco set back, dark red window frames with
blue-grey panels. That dark red bays stand over the brick at Hillside Avenue and Edgewood Road too
was seen in the street in 2026; where each stands is read off the pale caps on the 2020 aerial.
UNVERIFIED: the number and the places of the bays, their floors and windows; the rest of the other
sides, the height of the court, the entrance."""

import math

import fronts
import looks
from facade import Wall
from shapely.geometry import Polygon

ID = "289098762"
EAST, LOW, DECK, MID, TOP = 42.35, 44.98, 48.3, 55.09, 61.1
P = [(-330.49, 361.06), (-351.63, 319.72), (-354.52, 305.51), (-287.71, 291.76), (-269.75, 333.98)]
RED, PALE = "#76303a", "#e2d6bd"
# the middles of the bays' caps on the aerial: at the long building, at the houses in the east
CAPS = [(-332.5, 359.7), (-338.8, 347.7), (-345.0, 335.9), (-355.8, 311.7),
        (-352.6, 304.7), (-330.4, 299.8), (-308.8, 296.0), (-290.4, 292.7)]  # fmt: skip
BAY = {"floors": [2, 3], "shape": "square", "wide": 3.0, "deep": 0.8, "roof": "none",
       "windows": "pair", "wall": ["metal", RED]}  # fmt: skip
FACE = (-0.2016, -0.9795)  # the way the side at Park Avenue looks
LONG = [
    (-329.6, 357.6),
    (-316.02, 353.22),
    (-328.3, 319.4),
    (-318.0, 315.63),
    (-285.6, 303.8),
    (-289.0, 294.4),
    (-351.3, 307.2),
    (-348.7, 320.2),
]


METAL = looks.material(*BAY["wall"])  # of the bays only


def east(t, d):
    """A point along Edgewood Road: a share of that side from the south, metres in from it."""
    (x0, y0), (x1, y1) = P[3], P[4]
    return x0 + (x1 - x0) * t - 0.92 * d, y0 + (y1 - y0) * t + 0.391 * d


def turn(ring):
    """Anticlockwise, and closed."""
    area = sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(ring, [*ring[1:], ring[0]], strict=True))
    ring = ring if area > 0 else ring[::-1]
    return [*ring, ring[0]]


def upper(n):
    """Windows of the stucco floors: wide and narrow in turn (`panels` lie under them)."""
    row = []
    for k in range(n):
        w = 2.3 if k % 2 else 1.05
        row.append([(k + 0.5) / n, "pair" if k % 2 else "tall", {"w": w, "h": 1.6, "sill": 0.95}])
    return row


def brick(n, door=None):
    row = [
        [
            (k + 0.5) / n,
            "tall" if k % 3 else "pair",
            {"w": 1.0 if k % 3 else 1.7, "h": 1.7, "sill": 0.8},
        ]
        for k in range(n)
    ]
    if door is not None:
        row[door] = [(door + 0.5) / n, "double", {"light": 0.8}]
    return row


def footprint():
    return Polygon(P).buffer(0)


def stand(b, caps):
    """Bays on the outer walls of a block, each on the wall that is nearest to its cap. Returns
    [(wall, metres along it)]."""
    out, bays = [], []
    for x, y in caps:
        near = []
        for wall in b.walls:
            (ax, ay), (bx, by) = wall[:2]
            d = math.dist((ax, ay), (bx, by))
            ux, uy = (bx - ax) / d, (by - ay) / d
            s = (x - ax) * ux + (y - ay) * uy
            if 0 < s < d:
                near.append((abs((x - ax) * uy - (y - ay) * ux), s, d, wall))
        _, s, d, wall = min(near)
        s, (lo, hi) = (
            min(max(s, BAY["wide"] / 2 + 0.05), d - BAY["wide"] / 2 - 0.05),
            b.extent[wall[2]],
        )
        bays.append(BAY | {"side": wall[2], "at": (wall[3] + s - lo) / (hi - lo)})
        out.append((wall, s))
    b.look["bays"] = bays
    return out


def build(m, p):
    from build import roof

    mats = looks.mats("brick", "#b25a3e", RED, RED, RED) | {
        "panel": looks.paint("#7f97a3"),
        "sill": looks.paint(PALE),
        "door": looks.paint(RED, "metal"),
    }
    pale = mats | {"wall": looks.material("stucco", "#e4dac6")}
    bands = [
        {
            "z": z,
            "color": "#e2d0ab",
            "high": 0.16,
            "out": 0.04,
            "sides": ["front", "right", "back", "left"],
        }
        for z in (3.8, 7.0, 9.15)
    ]
    cap = [{"kind": "cap", "color": PALE, "sides": ["front", "right", "back", "left"]}]

    def panels(b, base):
        """The blue-grey panels under the windows of a stucco floor."""
        for wall in b.walls:
            for k, z in enumerate(b.look["levels"]):
                w = Wall(m, wall[0], wall[1], mats)
                for s, _, more in b.row(wall, k + 1, 0.0) or []:
                    half = more.get("w", 1.0) / 2
                    w.flat(s - half, s + half, base + z + 0.12, base + z + 0.83, "panel", 0.02)

    def body(ring, foot, top, look, dress, front=FACE, low=LOW, tile="#a9a8a3", caps=()):
        ring, first = turn(ring), foot is None
        base = low if first else foot
        b = fronts.Block(m, ring, base, top, look | {"parapet": 0.5, "cornices": cap}, dress, front)
        bays = stand(b, caps)
        b.build(
            lambda s, e: [(s, e, None)],
            (lambda s, e: min(p.z(*s), p.z(*e)) - 0.3) if first else (lambda s, e: foot),
            1,
            first,
        )
        roof(m, ring[:-1], top - 0.5, top, ("concrete", "roof_" + tile[1:], tile), mats["sill"])
        for wall, s in bays:  # the pale flat roof over each
            w, half = Wall(m, wall[0], wall[1], mats), BAY["wide"] / 2 + 0.15
            w.slab(s - half, s + half, top - 0.6, top - 0.42, BAY["deep"] + 0.15, "sill")
        if dress is pale:
            panels(b, base)

    guess = lambda mat: mat[1].startswith(("window", "door")) or mat == METAL  # noqa: E731
    with m.inferred(guess):
        # the deck of the court over the garage
        body(
            [
                (-315.6, 354.4),
                (-328.3, 319.4),
                (-318.0, 315.63),
                (-283.0, 302.8),
                east(0.27, 9),
                east(1, 9),
            ],
            None,
            DECK,
            {"floors": 1, "windows": {k: {"1": []} for k in ("front", "right", "back", "left")}},
            mats,
            tile="#cfc6b2",
        )
        body(
            [
                P[0],
                P[1],
                P[2],
                P[3],
                (-283.0, 302.8),
                (-318.0, 315.63),
                (-328.3, 319.4),
                (-315.6, 354.4),
            ],
            None,
            MID,
            {
                "levels": [0.0, 3.2, 6.4],
                "bands": bands,
                "windows": {
                    "front": {"1": brick(17, 8), "2": brick(17), "3": brick(17)},
                    "left": {"+": brick(13)},
                    "right": {"+": brick(3)},
                },
            },
            mats,
            caps=CAPS,
        )
        floors = {"levels": [0.0, 3.0]}
        body(
            LONG,
            MID - 0.5,
            TOP,
            floors
            | {
                "windows": {
                    "front": {"+": upper(14)},
                    "left": {"+": upper(11)},
                    "right": {"+": upper(2)},
                }
            },
            pale,
        )
        # four houses at Edgewood Road, the top floor of each set back from the street
        side = (0.92, -0.391)
        for k in range(4):
            a, b = 0.36 + 0.16 * k, 0.36 + 0.16 * (k + 1)
            row = [[0.25, "pair", {"w": 1.7, "h": 1.7}], [0.72, "tall", {"h": 1.7, "sill": 0.8}]]
            body(
                [east(a, 0.8), east(b, 0.8), east(b, 13), east(a, 13)],
                None,
                51.9,
                {
                    "levels": [0.0, 3.2, 6.3],
                    "bands": bands,
                    "windows": {
                        "front": {"1": [[0.28, "pair"], [0.76, "door", {"light": 0.4}]], "+": row},
                        "left": {"+": 3 if k == 3 else []},
                        "right": {"+": [] if k else 3},
                    },
                },
                mats,
                side,
                EAST,
                caps={0: [(-282.2, 307.8)], 3: [(-271.8, 330.9)]}.get(k, ()),
            )
            body(
                [east(a, 2.8), east(b, 2.8), east(b, 13), east(a, 13)],
                51.4,
                MID + 0.15 * (k % 2),
                {
                    "levels": [0.0],
                    "windows": {"front": {"1": upper(2)}, "left": {"1": []}, "right": {"1": []}},
                },
                pale,
                side,
            )
    # iron balconies of the second floor at Park Avenue
    w = Wall(m, P[2], P[3], mats)
    for k in (1, 4, 10, 15):  # between the bays
        s = w.len * (k + 0.5) / 17
        z = LOW + 3.25
        w.slab(s - 1.3, s + 1.3, z - 0.2, z, 1.0, "sill")
        for high in (0.35, 0.65, 0.95):
            w.slab(s - 1.3, s + 1.3, z + high, z + high + 0.04, 1.0, "iron", back=0.96)
            for e in (-1.3, 1.26):
                w.slab(s + e, s + e + 0.04, z + high, z + high + 0.04, 0.98, "iron")
        for j in range(9):
            q = s - 1.3 + 2.56 * j / 8
            w.slab(q, q + 0.04, z, z + 0.95, 1.0, "iron", back=0.96)
