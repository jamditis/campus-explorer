"""The apartment block at the corner of Park Avenue and Broad Street, the twin of the one beyond the
court (toothframes_1.py, ARCHED), with what its look (looks/0_1.json) cannot say: the high pale
stone basement, corner stones round the windows, the stone doorway with its arch and two urns.
That the two are twins was seen in the street, view of 2018; the corner stones also stand on the
photographs of August 2018 that the look names. UNVERIFIED: every size, and the windows of the
sides."""

from pathlib import Path

import build as town
import looks
import sides
from openings import Face
from shapely.geometry import LineString, Polygon
from shapely.geometry.polygon import orient

ID = "1075613348"
IDS = {ID}


def build(m, p):
    from hand_toothframes_1 import basement, corners, entrance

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
