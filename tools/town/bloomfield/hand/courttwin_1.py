"""The apartment block at the corner of Park Avenue and Broad Street, the twin of the one beyond the
court (toothframes_1.py, ARCHED), with what its look (looks/0_1.json) cannot say: the high pale
stone basement, corner stones round the windows, the stone doorway with its arch and two urns, the
glass fan over its door, the stone in the two low gables of the parapet. Seen in the street, October
2026; that the two are twins, view of 2018; the corner stones also stand on the photographs of
August 2018 that the look names. UNVERIFIED: every size, and the windows of the sides."""

import math
from pathlib import Path

import build as town
import looks
import sides
from openings import Face
from shapely.geometry import LineString, Polygon
from shapely.geometry.polygon import orient
from shapely.ops import unary_union

ID = "1075613348"
IDS = {ID}


def build(m, p):
    from hand_toothframes_1 import LANDING, basement, corners, entrance

    known = looks.table(Path(__file__).parent.parent)[ID]
    b = next(b for b in p.d["buildings"] if b["id"] == ID)
    look, ground = looks.of(b, known), Polygon(b["body"][0][0])
    near = [
        (Polygon(q["body"][0][0]).buffer(0), q["body"][0][1] or q["low"] + 7.0)
        for q in p.d["buildings"]
        if q["id"] != ID
    ]
    near = [q for q in near if q[0].distance(ground) < 2]
    detail = 2 if ground.distance(LineString(p.own.ROUTE)) < p.own.NEAR else 1
    town.block(m, p, b, known, look, near, p.shape("road"), detail)
    mats = look["mats"] | {"stone": looks.material("limestone", known["trim"])}
    mats |= {"urn": looks.paint("#ece7da"), "pale": looks.material(*known["base"])}
    way = town.heading(b, known, p.shape("road"))
    ring, top = list(orient(ground).exterior.coords), b["body"][0][1]
    body = town.fronts.Block(m, ring, b["low"], top, known, mats, way)
    for wall in body.walls:
        if wall[2] == "back":
            continue
        w, doors = Face(m, wall[0], wall[1], mats), []
        for k, level in enumerate(known["levels"]):
            for s, kind, more in body.row(wall, k + 1, 0.0) or []:
                wide, tall, sill, _ = sides.size(kind, more)
                z, half = b["low"] + level + sill, wide / 2
                if kind in sides.DOORS:
                    doors.append(s)
                elif half < s < w.len - half:
                    corners(w, s - half, s + half, z, z + tall)
        basement(w, b["low"], doors)
        if wall[2] == "front" and doors:
            entrance(m, w, doors[0], b["low"])
            fan(w, doors[0], b["low"] + LANDING)
            for q in known["parapets"]:  # its gables, not the battlements
                if "front" in q["sides"] and max(h for _, h in q["line"]) > 0.6:
                    line = [(s * w.len, top + h - 0.02 * (h > 0)) for s, h in q["line"]]
                    w.sheet(Polygon(line).buffer(0), "stone", 0.03)


def fan(w, mid, low):
    """The dark glass over the door, up to the point of the stone arch, with its black bars."""
    from hand_parkstreet_5 import tudor

    half, z = 1.2, low + 2.55
    hole = Polygon(tudor(mid, half, z, z, z + 0.8)[2:])
    w.sheet(hole, "glass", 0.03)
    turns = [math.pi * k / 6 for k in range(1, 6)]
    rays = [LineString([(mid, z), (mid + 2 * math.cos(t), z + 2 * math.sin(t))]) for t in turns]
    bars = unary_union([q.buffer(0.02) for q in rays] + [hole.difference(hole.buffer(-0.06))])
    w.sheet(bars.intersection(hole), "door", 0.05)
    for s, e in ((mid - half, mid - 0.95), (mid + 0.95, mid + half)):  # beside the leaves
        w.flat(s, e, low, z, "door", 0.03)
