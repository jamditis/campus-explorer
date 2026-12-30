"""Small things at houses of Spruce Street and Oak Street that a look (looks/2_1.json) cannot say:
chimneys in colours of their own (CHIMNEYS), fanlights over the two doors of s408_229, the
half-round window in the gable of s370_271, the row of small panes in garage doors (PANES), the
maroon pane in the second door of s440_187. The houses are the kit's own, from their looks. Seen in
the street in views of 2020 to 2026 and from the air. UNVERIFIED: the sizes."""

import math
from pathlib import Path

import houses
import looks
import sides
from facade import Wall
from shapely.geometry import Point

CHIMNEYS = {  # id -> its chimney's material
    "s403_218": looks.material("stucco", "#e9e7e0"),
    "s404_245": looks.material("limestone", "#c9c4b6"),
    "s440_187": looks.material("brick", "#98897a"),
}
FANLIGHTS, GABLE, PANE = "s408_229", "s370_271", "s440_187"
PANES = {"s374_212": 6, "s406_201": 4}  # id -> small panes in the top panel of each garage door
IDS = {*CHIMNEYS, *PANES, FANLIGHTS, GABLE}


def fan(w, s, z, r, high):
    """A half-round window: glass in a white rim, with its ribs."""
    line = [(math.cos(math.pi * k / 12), math.sin(math.pi * k / 12)) for k in range(13)]
    w.m.poly([w.at(s + r * c, z + high * n, 0.02) for c, n in line], w.mats["glass"])
    for (c, n), (e, f) in zip(line, line[1:], strict=False):
        q = [(r * c, high * n), ((r + 0.09) * c, (high + 0.09) * n)]
        q += [((r + 0.09) * e, (high + 0.09) * f), (r * e, high * f)]
        w.m.poly([w.at(s + a, z + b, 0.04) for a, b in q], w.mats["trim"])
    for k in (3, 6, 9):
        c, n = line[k]
        q = [(-0.015 * n, 0.015 * c), (0.015 * n, -0.015 * c)]
        q += [(r * c + 0.015 * n, high * n - 0.015 * c), (r * c - 0.015 * n, high * n + 0.015 * c)]
        w.m.poly([w.at(s + a, z + b, 0.035) for a, b in q], w.mats["trim"])
    w.slab(s - r - 0.09, s + r + 0.09, z - 0.09, z, 0.05, "trim")


def doors(home, kinds):
    """The openings of the front's first floor of one of `kinds`: (wall, middle, width, height)."""
    for at, kind, more in sides.row_of(home.look, "front", 1) or []:
        if kind in kinds:
            w, t = houses.Spots(home)("front", at, 1)
            yield w, t, *sides.size(kind, more)[:2]


def build(m, p):
    table, road = looks.table(Path(__file__).parents[1]), p.shape("road")
    for b in p.d["buildings"]:
        if b["id"] not in IDS:
            continue
        known = table[b["id"]]
        row, mats = looks.shaped(b, known), looks.home_mats(b, known)
        mats |= {"chimney": CHIMNEYS[b["id"]]} if b["id"] in CHIMNEYS else {}
        home = houses.House(m, row, mats, p.z, lambda x, y: road.distance(Point(x, y)))
        with m.inferred(looks.guessed(b, known).__contains__):
            home.build(2)
        if home.doorway:
            p.homes.append((b["id"], *home.doorway))
        p.fronts += home.fronts
        floor = home.low + home.base
        if b["id"] == FANLIGHTS:
            for w, t, wide, high in doors(home, ("door",)):
                fan(w, t, floor + high + 0.2, wide / 2, 0.34)
        elif b["id"] == GABLE:
            w, t = houses.Spots(home)("front", 0.5, 1)
            fan(w, t, home.low + home.main.low + 0.55, 0.5, 0.5)
        elif b["id"] in PANES:
            for w, t, wide, high in doors(home, ("garage", "wide_garage")):
                n, z = PANES[b["id"]], floor + high * 0.875
                for k in range(n):
                    c, half = t - wide / 2 + wide * (k + 0.5) / n, wide / n * 0.36
                    w.flat(c - half, c + half, z - 0.14, z + 0.14, "glass", -0.035)
        elif b["id"] == PANE:
            w, t, wide, _ = list(doors(home, ("door",)))[-1]
            red = mats | {"red": looks.paint("#451f27")}
            w = Wall(m, w.at(0, 0)[:2], w.at(w.len, 0)[:2], red)
            half = wide / 2 - 0.13
            w.flat(t - half, t + half, floor + 1.05, floor + 1.97, "red", -0.045)
