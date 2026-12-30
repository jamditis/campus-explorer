"""The tan-brown apartment block on Fremont Street with what its look (looks/2_-2.json) cannot say:
the toothed cream stone frames round the windows of its front, and the tall stone frame round the
door. Seen in the street, October 2026. UNVERIFIED: the sizes of the stones, and the other sides,
where no frames are drawn."""

from pathlib import Path

import build as town
import looks
import sides
from shapely.geometry import LineString, Polygon
from shapely.geometry.polygon import orient

ID = "1202455638"
STONE = looks.paint("#dbd2bb")


def build(m, p):
    b = next((q for q in p.d["buildings"] if q["id"] == ID), None)
    if not b:
        return
    known = looks.table(Path(__file__).parent.parent)[ID]
    look, ground = looks.of(b, known), Polygon(b["body"][0][0])
    near = [
        (Polygon(q["body"][0][0]).buffer(0), q["body"][0][1] or q["low"] + 7.0)
        for q in p.d["buildings"]
        if q["id"] != ID
    ]
    near = [q for q in near if q[0].distance(ground) < 2]
    detail = 2 if ground.distance(LineString(p.own.ROUTE)) < p.own.NEAR else 1
    town.block(m, p, b, known, look, near, p.shape("road"), detail)
    ring, top = list(orient(ground).exterior.coords), b["body"][0][1]
    mats = look["mats"] | {"stone": STONE}
    way = town.heading(b, known, p.shape("road"))
    body = town.fronts.Block(m, ring, b["low"], top, known, mats, way)
    for wall in [w for w in body.walls if w[2] == "front"]:
        w = town.fronts.Wall(m, wall[0], wall[1], mats)
        for k, level in enumerate(known["levels"]):
            for s, kind, more in body.row(wall, k + 1, 0.0) or []:
                wide, tall, sill, _ = sides.size(kind, more)
                z, half = b["low"] + level + sill, wide / 2
                (door if kind in sides.DOORS else frame)(w, s - half, s + half, z, z + tall)


def frame(w, a, b, z0, z1):
    """Stones long and short by turns at both sides, a head and a sill."""
    n = max(3, round((z1 - z0) / 0.3))
    step = (z1 - z0) / n
    for k in range(n):
        t = 0.36 if k % 2 == 0 else 0.17
        for s0, s1 in ((a - t, a), (b, b + t)):
            w.slab(s0, s1, z0 + step * k, z0 + step * (k + 1), 0.035, "stone")
    w.slab(a - 0.36, b + 0.36, z1, z1 + 0.26, 0.045, "stone")
    w.slab(a - 0.24, b + 0.24, z0 - 0.16, z0, 0.08, "stone")


def door(w, a, b, z0, z1):
    """Two broad posts, a panel over the door and a cornice, up to the second floor."""
    top = z1 + 1.15
    for s0, s1 in ((a - 0.5, a), (b, b + 0.5)):
        w.slab(s0, s1, z0 - 0.1, top, 0.12, "stone")
    w.slab(a, b, z1, top, 0.07, "stone")
    w.slab(a - 0.62, b + 0.62, top, top + 0.22, 0.24, "stone")
