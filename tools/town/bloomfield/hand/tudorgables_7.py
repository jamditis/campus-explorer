"""The brick apartment block on Monroe Place with a half-timbered top floor (looks/0_-1.json): the
kit's block, and what its look cannot say: dark boards on the white of its two pointed gables. Seen
in the street in October 2026. UNVERIFIED: the number, the places and the sizes of the boards."""

from pathlib import Path

import build as town
import looks
from shapely.geometry import LineString, Polygon
from shapely.geometry.polygon import orient

ID = "1202455716"
BOARD = 0.18


def build(m, p):
    b = next(q for q in p.d["buildings"] if q["id"] == ID)
    known = looks.table(Path(__file__).parents[1])[ID]
    look, ground, road = looks.of(b, known), Polygon(b["body"][0][0]), p.shape("road")
    near = [
        (Polygon(q["body"][0][0]).buffer(0), q["body"][0][1] or q["low"] + 7.0)
        for q in p.d["buildings"]
        if q["id"] != ID
    ]
    near = [q for q in near if q[0].distance(ground) < 2]
    detail = 2 if ground.distance(LineString(p.own.ROUTE)) < p.own.NEAR else 1
    town.block(m, p, b, known, look, near, road, detail)
    town.units(m, ground, town.first_roof(b, known), ID, [])
    ring, top = list(orient(ground).exterior.coords), b["body"][0][1]
    way = town.heading(b, known, road)
    body = town.fronts.Block(m, ring, b["low"], top, known, look["mats"], way)
    lo, hi = body.extent["front"]
    for q in known["bays"]:
        t = lo + (hi - lo) * q["at"]
        wall = next(w for w in body.walls if w[2] == "front" and body.seen(t, "front", w))
        mats = {"white": looks.material(*q["wall"]), "beam": looks.paint("#2c2826")}
        w = town.fronts.Wall(m, *wall[:2], mats)
        with m.inferred():
            timber(w, t - wall[3], top - known["parapet"], q)


def timber(w, s, z, q):
    """White and boards before the kit's gable (porches.house_roof) over a bay, its foot at `z`."""
    half, rise, out = q["wide"] / 2 * 1.08, q["rise"], q["deep"] + 0.12
    w.m.poly([w.at(s - half, z, out + 0.02), w.at(s + half, z, out + 0.02),
              w.at(s, z + rise, out + 0.02)], w.mats["white"])  # fmt: skip
    slope = rise / half
    under = BOARD * (1 + slope**2) ** 0.5  # the height of a board that lies along the slope
    top = lambda d: z + rise - slope * abs(d) - under  # noqa: E731
    w.flat(s - half + 0.06, s + half - 0.06, z, z + BOARD, "beam", out + 0.05)
    for k in (-1, 1):
        ring = [(s, z + rise - under), (s + k * (half - under / slope), z), (s + k * half, z),
                (s, z + rise)]  # fmt: skip
        ring = [w.at(*e, out + 0.05) for e in ring]
        w.m.poly(ring if k > 0 else ring[::-1], w.mats["beam"])
    for d in (-1.8, -0.9, 0.0, 0.9, 1.8):  # cut off at the slopes
        a, c = d - 0.075, d + 0.075
        ring = [(a, z + BOARD), (c, z + BOARD), (c, top(c)), *([(0.0, top(0.0))] if not d else []),
                (a, top(a))]  # fmt: skip
        if min(top(a), top(c)) > z + BOARD:
            w.m.poly([w.at(s + e, h, out + 0.05) for e, h in ring], w.mats["beam"])
