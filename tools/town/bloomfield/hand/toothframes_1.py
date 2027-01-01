"""Two apartment blocks with what their looks (looks/1_-2.json, looks/-1_1.json) cannot say.
TOOTHED,
on Oakland Avenue: the toothed cream stone frames round the windows of its front and the tall stone
frame round its door, those of the block of the same type on Fremont Street (toothframes_2.py); seen
in the street, view of 2024; its side on Fremont Street has the frames too, seen October
2026. ARCHED, of the type of the twins by the green (parkstreet_5.py): the high pale stone
basement, corner stones round the windows, the stone doorway with its arch, two urns before it,
the iron fence before the court towards its twin; seen in the street, view of 2018.
UNVERIFIED: every size, the exact place of the urns, and the windows of ARCHED's sides."""

from pathlib import Path

import build as town
import looks
import sides
from entrances import lamps
from openings import Face
from shapely.geometry import LineString, Polygon
from shapely.geometry.polygon import orient

TOOTHED, ARCHED = "1202455640", "1075613349"
IDS = {TOOTHED, ARCHED}
IRON = ("metal", "trim_26282a", "#26282a")
TWIN = (-9.83, 205.54)  # the near corner of the front of ARCHED's twin
LANDING, HIGH = 0.45, 1.4  # of ARCHED: the floor behind its door, its basement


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
    mats = look["mats"] | {"stone": looks.material("limestone", known["trim"]), "iron": IRON}
    mats["urn"] = looks.paint("#ece7da")
    mats["pale"] = looks.material(*known["base"])
    way = town.heading(b, known, p.shape("road"))
    body = town.fronts.Block(m, ring, b["low"], top, known, mats, way)
    for wall in body.walls:
        head = wall[2] == "front"
        if wall[2] == "back" or (b["id"] == TOOTHED and wall[2] not in ("front", "left")):
            continue
        w = Face(m, wall[0], wall[1], mats)
        doors = []
        for k, level in enumerate(known["levels"]):
            for s, kind, more in body.row(wall, k + 1, 0.0) or []:
                wide, tall, sill, _ = sides.size(kind, more)
                z, half = b["low"] + level + sill, wide / 2
                if kind in sides.DOORS:
                    doors.append(s)
                    if b["id"] == TOOTHED:
                        door(w, s - half, s + half, z, z + tall)
                elif b["id"] == TOOTHED:
                    frame(w, s - half, s + half, z, z + tall)
                elif half < s < w.len - half:
                    corners(w, s - half, s + half, z, z + tall)
        if b["id"] == ARCHED:
            basement(w, b["low"], doors)
            if head and doors:
                for q, kind, _ in body.row(wall, 1, 0.0) or []:  # four low windows
                    if kind not in sides.DOORS and abs(q - doors[0]) > 2.6:
                        w.flat(q - 0.45, q + 0.45, b["low"] + 0.6, b["low"] + 1.15, "glass", 0.08)
                entrance(m, w, doors[0], b["low"])
                court(m, p, w)


def corners(w, a, b, z0, z1):
    """Long and short stones at both sides of a window."""
    high = (z1 - z0) / 6
    for k in range(6):
        out = 0.36 if k % 2 == 0 else 0.2
        for s, e in ((a - out, a), (b, b + out)):
            w.flat(max(s, 0), min(e, w.len), z0 + high * k, z0 + high * (k + 1) - 0.015, "stone",
                   0.03)  # fmt: skip


def basement(w, low, doors):
    cuts = [0, *(s + k for s in doors for k in (-1.9, 1.9)), w.len]
    for s, e in zip(cuts[::2], cuts[1::2], strict=True):
        w.slab(s, e, low - 0.4, low + HIGH, 0.07, "pale")
        w.slab(s, e, low + HIGH, low + HIGH + 0.2, 0.13, "stone")


def entrance(m, w, mid, low):
    """The arched stone front, a landing and two steps, an urn on a block at either side."""
    from hand_parkstreet_5 import doorway

    doorway(w, mid, low + LANDING)
    for out, z in ((1.5, LANDING), (1.82, 0.3), (2.14, 0.15)):
        w.slab(mid - 1.9, mid + 1.9, low - 0.4, low + z, out, "pale")
    lamps(w, mid, 1.75, low + LANDING + 1.75)
    along = w.u
    for s in (mid - 2.25, mid + 2.25):
        c = w.at(s, 0, 1.75)[:2]
        m.box(c, along, (0.3, 0.3), low - 0.4, low + 1.15, w.mats["stone"])
        for r, z0, z1 in ((0.2, 0, 0.1), (0.09, 0.1, 0.25), (0.2, 0.25, 0.4), (0.3, 0.4, 0.62),
                          (0.36, 0.62, 0.7)):  # fmt: skip
            m.box(c, along, (r, r), low + 1.15 + z0, low + 1.15 + z1, w.mats["urn"], bottom=True)


def court(m, p, w):
    """The iron fence from the front's left end to the twin."""
    a, b = w.at(0, 0)[:2], TWIN
    run = LineString([b, a])
    u = tuple((a[i] - b[i]) / run.length for i in (0, 1))
    spot = lambda t: tuple(b[i] + u[i] * t for i in (0, 1))  # noqa: E731
    mid, half = spot(run.length / 2), run.length / 2
    foot = p.z(*mid)
    for h in (0.15, 1.2):
        m.box(mid, u, (half, 0.02), foot + h, foot + h + 0.05, IRON, bottom=True)
    n = round(run.length / 0.15)
    for k in range(n + 1):
        c, r = spot(run.length * k / n), 0.035 if k % 8 == 0 else 0.01
        m.box(c, u, (r, r), p.z(*c) - 0.1, foot + 1.35, IRON)
