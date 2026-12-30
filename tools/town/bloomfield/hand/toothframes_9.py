"""Two brick apartment blocks on Oakland Avenue with what their looks (looks/1_-3.json) cannot say:
the toothed cream stone frames round the windows of their fronts, the tall stone frame round the
door, and before one of them balls of clipped box. The stones are those of the block of the same
type on Fremont Street (toothframes_2.py). Seen in the street, view of 2024. UNVERIFIED: the sizes
of the stones, the number of the bushes, and the other sides, where no frames are drawn."""

from pathlib import Path

import build as town
import garden
import looks
import sides
from shapely.geometry import LineString, Polygon
from shapely.geometry.polygon import orient

BOXED, STAIRS = "1289132296", "1202455639"
IDS = {BOXED, STAIRS}
STONE = looks.paint("#ddd5bf")


def build(m, p):
    table = looks.table(Path(__file__).parent.parent)
    for b in p.d["buildings"]:
        if b["id"] in IDS:
            block(m, p, b, table[b["id"]])


def block(m, p, b, known):
    from hand_toothframes_2 import door, frame

    look, ground = looks.of(b, known), Polygon(b["body"][0][0])
    near = [
        (Polygon(q["body"][0][0]).buffer(0), q["body"][0][1] or q["low"] + 7.0)
        for q in p.d["buildings"]
        if q["id"] != b["id"]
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
                z, half, is_door = b["low"] + level + sill, wide / 2, kind in sides.DOORS
                (door if is_door else frame)(w, s - half, s + half, z, z + tall)
                if is_door and b["id"] == BOXED and w.len > 10:
                    with m.inferred():
                        balls(m, p, w, s)


def balls(m, p, w, door_at):
    """Balls of clipped box along the front, free of the way to the door."""
    n = round((w.len - 1.2) / 1.35)
    for k in range(n + 1):
        s = 0.6 + (w.len - 1.2) * k / n
        if abs(s - door_at) > 1.5:
            c = w.at(s, 0, 1.15)[:2]
            garden.bush(m, c, p.z(*c) - 0.05, 0.46, 0.85)
