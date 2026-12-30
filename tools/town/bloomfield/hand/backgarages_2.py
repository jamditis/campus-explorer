"""The brick court of flats by Fremont and Franklin Street: the kit's block from its look
(looks/1_-3.json) and the row of garage doors along its back. The drive there lies more than a metre
under the ground of the courts, and the kit begins every back wall at that of the courts. Seen in
the street, October 2026. UNVERIFIED: the number of the doors, their size and their places."""

from pathlib import Path

import build as town
import looks
from facade import Wall
from shapely.geometry import LineString, Polygon

ID = "1202455758"
BACK = (135.54, -362.6), (201.1, -354.71)
DOORS, WIDE, HIGH = 22, 2.45, 2.15


def build(m, p):
    b = next(q for q in p.d["buildings"] if q["id"] == ID)
    known = looks.table(Path(__file__).parent.parent)[ID]
    look, ground = looks.of(b, known), Polygon(b["body"][0][0])
    near = [
        (Polygon(q["body"][0][0]).buffer(0), q["body"][0][1] or q["low"] + 7.0)
        for q in p.d["buildings"]
        if q["id"] != ID
    ]
    near = [q for q in near if q[0].distance(ground) < 2]
    far = ground.distance(LineString(p.own.ROUTE))
    town.block(m, p, b, known, look, near, p.shape("road"), 2 if far < p.own.NEAR else 1)
    if far < 260:
        town.units(m, ground, town.first_roof(b, known), ID, [])
    mats = look["mats"] | {"garage": looks.paint(known["garage"], "metal")}
    with m.inferred():
        garages(p, Wall(m, *BACK, mats))


def garages(p, w):
    """Doors that stand on the drive, each with its three joints and a brick lintel."""
    for k in range(DOORS):
        s = w.len * (k + 0.5) / DOORS
        a, b = s - WIDE / 2, s + WIDE / 2
        feet = [p.z(*w.at(t, 0, 0.3)[:2]) for t in (a, b)]
        foot, top = min(feet) - 0.05, max(feet) + HIGH
        w.flat(a, b, foot, top, "garage", 0.03)
        for j in (1, 2, 3):
            z = foot + (top - foot) * j / 4
            w.flat(a, b, z - 0.012, z + 0.012, "iron", 0.04)
        w.slab(a - 0.1, b + 0.1, top, top + 0.2, 0.08, "wall")
