"""Two flat buildings that the plan holds as houses: the offices of two floors on West Street and
the shop of one floor on Montgomery Street, both as their looks say them (looks/3_-4.json).

The plan's edge cuts the offices to a strip 2 m deep. Their whole outline here is from the 2020
aerial, moved to the wall that the 2023 scan has, the height from the scan. Walls, upper
windows, the canopy and the two chimney stubs are from words of December 2026, seen from the air.
UNVERIFIED: the sizes of these, the lower windows and the steps.

The far plan (far.json) holds the offices a second time, as a plain gabled house over this one. As
long as it does, that house stands alone and the offices stay out; without it they are drawn."""

import json
from pathlib import Path

import build as kit
import looks
from shapely.geometry import LineString, Polygon

OFFICE, SHOP = "s530_-559", "s552_-482"
IDS = {OFFICE, SHOP}
RING = [(521.3, -559.3), (522.8, -570.5), (536.5, -568.7), (535.0, -557.5), (521.3, -559.3)]
HIGH = 6.7
STONE = "#b5b1a6"


def doubled():
    """Does the far plan still have a house where the offices stand?"""
    path = Path(__file__).parents[1] / "far.json"
    rows = json.loads(path.read_text())["buildings"] if path.exists() else []
    ours = Polygon(RING)
    return any(Polygon(r).buffer(0).intersection(ours).area > 20 for r, _ in rows)


def footprint():
    return Polygon() if doubled() else Polygon(RING)


def steps(m, door, u, half, floor):
    """A landing before a door and nine steps down to the far lawn, which is drawn 1.7 m under the
    floor; `u` runs along the wall."""
    rows = [(0.6, 0.6, 0.02)] + [(1.34 + 0.28 * k, 0.14, -0.155 - 0.175 * k) for k in range(9)]
    for out, deep, top in rows:
        mid = (door[0] + u[1] * out, door[1] - u[0] * out)
        m.box(mid, u, (half, deep), floor - 2.2, floor + top, looks.paint(STONE))


def build(m, p):
    table, road = looks.table(Path(__file__).parents[1]), p.shape("road")
    skip = {OFFICE} if doubled() else set()
    for b in p.d["buildings"]:
        if b["id"] not in IDS - skip:
            continue
        known = table[b["id"]]
        row = {k: v for k, v in b.items() if k not in ("parts", "says", "usual", "chimneys")}
        if b["id"] == OFFICE:
            row["body"] = [[RING, b["low"] + HIGH]]
        near = LineString(p.own.ROUTE).distance(Polygon(row["body"][0][0])) < p.own.NEAR
        kit.block(m, p, row, known, looks.of(row, known), [], road, 2 if near else 1)
        if b["id"] == OFFICE:  # the canopy over the door
            a, c = RING[0], RING[1]
            d = LineString((a, c)).length
            u = ((c[0] - a[0]) / d, (c[1] - a[1]) / d)
            door = ((a[0] + c[0]) / 2, (a[1] + c[1]) / 2)
            mid = (door[0] + u[1] * 0.7, door[1] - u[0] * 0.7)
            with m.inferred(lambda mat: True):
                z = b["low"] + 2.6
                m.box(mid, u, (1.6, 0.7), z, z + 0.2, looks.paint("#cfcabb"), bottom=True)
                steps(m, door, u, 1.5, b["low"])
                a, c = RING[2], RING[3]  # the back door, in the middle as the look has it
                d = LineString((a, c)).length
                back = tuple(q + (r - q) * 0.5 for q, r in zip(a, c, strict=True))
                steps(m, back, ((c[0] - a[0]) / d, (c[1] - a[1]) / d), 0.8, b["low"])
                for x, y in ((529.0, -564.0), (533.8, -559.4)):  # two short pale chimneys
                    m.box((x, y), u, (0.35, 0.35), b["low"] + HIGH - 0.6, b["low"] + HIGH + 0.45,
                          looks.paint("#c9c5ba"))  # fmt: skip
                # the outskirts' ground lies lower than the plan's: a footing under the walls
                m.prism(list(Polygon(RING).buffer(0.04, join_style="mitre").exterior.coords)[:-1],
                        b["low"] - 2.2, b["low"] - 0.2, looks.paint("#a39f94"))  # fmt: skip
