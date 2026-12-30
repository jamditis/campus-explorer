"""The green shingled house on the corner of Franklin and Montgomery Streets: the kit's house from
its look in looks/1_-3.json, and the low brown picket fence behind the sidewalk of both streets,
which stand askew to the house so that a look cannot say it; the pale skirt of shingles that juts out
between the two floors, and the board of an office behind the fence at the corner; after the street
photographs that the look names. UNVERIFIED: where the fence ends to the north, and its opening; the
exact place of the board, whose writing cannot be read and is left out."""

import math

import houses
import looks
import porches as fore
from shapely.geometry import LineString, Point, Polygon

ID = "1238417718"
GATE = 17.5  # metres along it
LINE = [(204.8, -468.3), (215.5, -478.5), (224.1, -487.4), (253.0, -483.7)]
BOARD = (229.0, -484.0)


def skirt(h, low=3.4, high=4.26):
    """A flared band of pale shingles from the sills of the second floor to the heads of the ground
    floor's windows, along the front gable, round the corner and round the bay beside it."""
    wing = next(p for p in h.parts if p.kind == "ridge_x")
    spec = h.look["bays"][0]
    lo, hi = h.extent["s"]
    c, d = lo + (hi - lo) * spec["at"], h.wall_line(h.main, "s")
    bay = [(c + a, d - o) for a, o in fore.outline(spec["shape"], spec["wide"], spec["deep"])]
    (x0, y0), y1 = wing.side("s")[0], wing.side("w")[0][1]
    main = h.main.side("s")
    line = [(x0, y1), (x0, y0), (main[0][0], y0), main[0], *bay, main[1]]

    def out(by):
        """The line `by` metres to the right of itself, its corners mitred."""
        ways = [((d - b) / math.dist(p, q), (a - c) / math.dist(p, q))
                for p, q in zip(line, line[1:], strict=False)
                for (a, b), (c, d) in [(p, q)]]  # fmt: skip
        rows = []
        for q, m, n in zip(line, [ways[0], *ways], [*ways, ways[-1]], strict=True):
            k = by / (1 + m[0] * n[0] + m[1] * n[1])
            rows.append((q[0] + (m[0] + n[0]) * k, q[1] + (m[1] + n[1]) * k))
        return rows

    mats = h.mats | {"skirt": looks.material("shingles", "#8fa897")}
    rows = [(out(0.02), high + 0.04), (out(0.06), high), (out(0.25), low), (out(0.0), low)]
    for (top, z1), (foot, z0) in zip(rows, rows[1:], strict=False):
        for a, b, c, d in zip(foot, foot[1:], top[1:], top, strict=False):
            q = [h.pt(*a, z0), h.pt(*b, z0), h.pt(*c, z1), h.pt(*d, z1)]
            h.m.poly(q, mats["skirt"])


def build(m, p):
    b = next((q for q in p.d["buildings"] if q["id"] == ID), None)
    if not b:
        return
    # byhand.py has loaded every module by now
    from hand_franklinhouses_3 import signboard
    from hand_steakhouse_3 import pickets

    known = looks.table(__file__.rsplit("/hand/", 1)[0])[ID]
    b = b | {"look": looks.of(b, known)}
    b = looks.shaped(b, known) if "says" not in b else b
    road = p.shape("road")
    h = houses.House(m, b, looks.home_mats(b, known), p.z,
                     lambda x, y: road.distance(Point(x, y)))  # fmt: skip
    with m.inferred(looks.guessed(b, known).__contains__):
        h.build(p.own.detail(Polygon(b["body"][0][0])))
        skirt(h)
    if h.doorway:
        p.homes.append((ID, *h.doorway))
    p.fronts += h.fronts
    line = LineString(LINE)
    pickets(m, p.z, line, "#5b4a3c", 1.0, [(GATE, 0.8)])
    way = (math.sqrt(0.5), -math.sqrt(0.5))
    signboard(m, p.z, BOARD, way, 1.3, 1.0, 1.2, "#e9ece6", "#5a2f2a", "#5f8f7a", 2)
