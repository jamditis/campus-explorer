"""Three buildings by the green of which a look says all but a few pieces (looks/-1_0.json): the
apartment house beside the church, with its flat pointed (Tudor) stone doorway and its fire escape;
the east one of the Bohr Houses, whose small brackets are as dark as its walls; and the house whose
closed porch has four sashes in a row beside the door.

The houses: National Register nomination of Bloomfield Green, photographs of 1977. The apartment
house: what shows of it beside the church on photographs of 2010 and 2024. UNVERIFIED: every size."""  # noqa: E501

import json
from pathlib import Path

import build as town
import houses
import looks
from openings import Face
from shapely.geometry import LineString, Point, Polygon
from shapely.geometry import box as rect

FLATS = "1075613346"
BOHR, CLOSED = "1289161186", "1289161182"
IDS = (FLATS, BOHR, CLOSED)
FILE = Path(__file__).parent.parent / "looks" / "-1_0.json"


class Bohr(houses.House):
    def edge_work(self, p, s, a, b):
        """The brackets in the colour of the wall."""
        trim, self.mats["trim"] = self.mats["trim"], looks.paint("#4a4d49")
        super().edge_work(p, s, a, b)
        self.mats["trim"] = trim


class ClosedPorch(houses.House):
    """Its porch is a low part of the house, so that the look's row of windows stands in it."""

    def is_porch(self, p, main):
        return False


def home(kind, more, m, p, b, known, road):
    b = looks.shaped(b, known)
    h = kind(m, b, looks.home_mats(b, known) | more, p.z, lambda x, y: road.distance(Point(x, y)))
    with m.inferred(looks.guessed(b, known).__contains__):
        h.build(2)


def tudor(mid, half, foot, spring, head):
    """A flat pointed opening: round at the shoulders, then nearly straight up to the point."""
    rise = head - spring
    right = [
        (half * s, spring + rise * z) for s, z in ((1, 0), (0.95, 0.27), (0.8, 0.48), (0.62, 0.61))
    ]
    return [(mid - half, foot), (mid + half, foot), *((mid + s, z) for s, z in right), (mid, head),
            *((mid - s, z) for s, z in right[::-1])]  # fmt: skip


def apartments(m, p, b, known, near, road, detail):
    town.block(m, p, b, known, looks.of(b, known), near, road, detail)
    ring = b["body"][0][0]
    mats = looks.of(b, known)["mats"] | {
        "iron": ("metal", "trim_3a2f2b", "#3a2f2b"),
        # fmt: skip
        "stone": looks.material("limestone", "#dcd3bd"),
    }
    f = Face(m, ring[1], ring[2], mats)  # the south front, from the west
    low, mid = b["low"], 0.43 * f.len
    with m.inferred():
        # the doorway: a stone front before the wall with a flat pointed arch in it
        half, foot = 1.2, low - 0.1
        hole = Polygon(tudor(mid, half, foot, low + 2.55, low + 3.35))
        panel = rect(mid - 1.9, foot, mid + 1.9, low + 4.3)
        f.sheet(panel.difference(hole), "stone", 0.4)
        f.rim(hole, "stone", 0.0, 0.4)
        for s in (mid - 1.9, mid + 1.6):  # its ends stand out a little more
            f.slab(s, s + 0.3, foot, low + 4.5, 0.55, "stone")
        f.slab(mid - 2.0, mid + 2.0, low + 4.3, low + 4.55, 0.6, "stone")
        # the fire escape: a balcony on each upper floor before the paired windows, stairs between
        a, c, deep = 0.55 * f.len, 0.7 * f.len, 1.05
        rows = [low + z + 0.35 for z in known["levels"][1:]]
        for z in rows:
            f.slab(a, c, z - 0.07, z, deep, "iron")
            for z1 in (z + 0.5, z + 0.95):
                m.box(
                    f.at((a + c) / 2, 0, deep)[:2],
                    f.u,
                    ((c - a) / 2, 0.02),
                    z1 - 0.04,
                    z1,
                    mats["iron"],
                    bottom=True,
                )
                for s in (a, c):
                    m.box(
                        f.at(s, 0, deep / 2)[:2],
                        f.u,
                        (0.02, deep / 2),
                        z1 - 0.04,
                        z1,
                        mats["iron"],
                        bottom=True,
                    )
            for k in range(9):
                m.box(
                    f.at(a + (c - a) * k / 8, 0, deep)[:2],
                    f.u,
                    (0.015, 0.015),
                    z,
                    z + 0.95,
                    mats["iron"],
                )
        for z0, z1 in zip(rows, rows[1:], strict=False):
            for o in (0.45, 0.95):
                s0, s1 = a + 0.5, c - 0.6
                for lift in (0.0, 0.5):
                    q = [f.at(s0, z0 + lift, o), f.at(s1, z1 + lift, o),
                    f.at(s1, z1 + lift + 0.1, o),
                         f.at(s0, z0 + lift + 0.1, o)]  # fmt: skip
                    m.poly(q, mats["iron"])
                    m.poly(q[::-1], mats["iron"])
            for k in range(1, 12):
                t = k / 12
                m.box(f.at(s0 + (s1 - s0) * t, 0, 0.7)[:2], f.u, (0.12, 0.25), z0 + (z1 - z0) * t,
                      z0 + (z1 - z0) * t + 0.03, mats["iron"], bottom=True)  # fmt: skip


def build(m, p):
    table, road = json.loads(FILE.read_text()), p.shape("road")
    rows = {b["id"]: b for b in p.d["buildings"]}
    if BOHR in rows:
        light = {"chimney": looks.material("brick", "#d8d4c8")}
        home(Bohr, light, m, p, rows[BOHR], table[BOHR], road)
    if CLOSED in rows:
        home(ClosedPorch, {}, m, p, rows[CLOSED], table[CLOSED], road)
    if FLATS in rows:
        b, whole = rows[FLATS], Polygon(rows[FLATS]["body"][0][0])
        near = [
            (Polygon(q["body"][0][0]).buffer(0), q["body"][0][1])
            for k, q in rows.items()
            # fmt: skip
            if k != FLATS and q["body"][0][1] and Polygon(q["body"][0][0]).distance(whole) < 2
        ]
        detail = 2 if whole.distance(LineString(p.own.ROUTE)) < p.own.NEAR else 1
        apartments(m, p, b, table[FLATS], near, road, detail)
