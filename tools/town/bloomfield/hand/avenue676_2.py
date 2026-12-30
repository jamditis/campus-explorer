"""Three neighbours on Bloomfield Avenue, each the kit's as its look says it (looks/-2_-1.json) with
what a look cannot say. The low brick hall, from photographs in an application to the planning board
(June 2025): the board over
the entrance, the box and the dark red frame of its shutter, the frame of the large window, the two
leaves of the red door, and the blue strip on the rear wall. The board is left without its name.
The house beside it: the close white balusters of its porch, from the same photographs. The house at
the corner: the bracketed cornice of the Glen Ridge nomination (1978-80, entry 308), over its glass
porch and up its gable, where the kit hangs no brackets. UNVERIFIED: the strip's height, the size of
the balusters and brackets."""

from pathlib import Path

import build as kit
import houses
import looks
import sides
from facade import Wall
from shapely.geometry import Point

HALL, PORCH, CORNER = "1126027207", "1238417715", "s-233_-21"
IDS = {HALL: 1970, PORCH: 1890, CORNER: 1900}


def frame(w, a, b, z0, z1, mat, k=0.12, foot=True):
    for r in ((a - k, a, z0, z1), (b, b + k, z0, z1), (a - k, b + k, z1, z1 + k)):
        w.slab(*r, 0.05, mat)
    if foot:
        w.slab(a - k, b + k, z0 - k, z0, 0.05, mat)


def build(m, p):
    road, known = p.shape("road"), looks.table(Path(__file__).parents[1])
    for b in p.d["buildings"]:
        if b["id"] not in IDS:
            continue
        look = known[b["id"]]
        bare = {k: v for k, v in b.items() if k not in ("says", "usual", "given", "dormers")}
        row = looks.shaped(bare, look, IDS[b["id"]])
        home = houses.House(m, row, looks.home_mats(row, look), p.z,
                            lambda x, y: road.distance(Point(x, y)))  # fmt: skip
        fine = 2 if b["id"] == PORCH else p.own.detail(kit.Polygon(b["body"][0][0]))
        with m.inferred(looks.guessed(row, look).__contains__):
            home.build(fine)
        if b["id"] == HALL:
            hall(m, home, look)
        elif b["id"] == CORNER:
            brackets(m, home)


def brackets(m, home):
    """Under the eaves over the glass porch, and under both slopes of the front gable."""
    p, s, trim = home.main, home.head, home.mats["trim"]
    side = "senw"[("senw".index(s) + 1) % 4]  # the right one, seen from the street
    for k, up in ((side, False), (s, True)):
        a, b = p.side(k)
        w = Wall(m, home.xy(*a), home.xy(*b), {"trim": trim})
        n = round(w.len / 0.8)
        for i in range(n + 1):
            t = 0.12 + (w.len - 0.24) * i / n
            q = (a[0] + (b[0] - a[0]) * t / w.len, a[1] + (b[1] - a[1]) * t / w.len)
            top = home.low + (p.z(*q) if up else p.low + p.climb(houses.OVER)) - 0.12
            if up and abs(t - w.len / 2) < 0.3:
                continue
            w.slab(t - 0.07, t + 0.07, top - 0.42, top, 0.27, "trim")


def hall(m, home, look):
    mats = {"red": looks.paint("#7a2c2f"), "joint": looks.paint("#4a1c1f"),
            "cream": looks.paint("#ddcfac"), "edge": looks.paint("#8f7f5c"),
            "blue": looks.paint("#36639a")}  # fmt: skip
    part = home.main
    side = lambda s: Wall(m, *(home.xy(*q) for q in part.side(s)), mats)  # noqa: E731
    z, w, rows = home.low + home.base, side(home.head), look["windows"]["front"]["1"]
    (door, _, d), (shut, _, g), (pane, _, q) = rows
    s = w.len * door
    w.flat(s - 0.03, s + 0.03, z, z + d["h"], "joint", -0.08)
    s, half = w.len * shut, g["w"] / 2
    frame(w, s - half, s + half, z, z + g["h"], "red", foot=False)
    w.slab(s - half - 0.16, s + half + 0.16, z + g["h"], z + g["h"] + 0.34, 0.26, "red")
    low = z + g["h"] + 0.38
    top = min(low + 1.7, home.low + part.low + 0.75)
    w.slab(s - 0.72, s + 0.72, low, top, 0.08, "edge")
    w.flat(s - 0.67, s + 0.67, low + 0.05, top - 0.05, "cream", 0.09)
    s, half = w.len * pane, q["w"] / 2
    frame(w, s - half, s + half, z + q["sill"], z + q["sill"] + q["h"], "red")
    w = side({"s": "n", "n": "s", "e": "w", "w": "e"}[home.head])
    spots = [
        (w.len * at, kind, more) for at, kind, more in sides.items(look["windows"]["back"]["1"])
    ]
    a, kinds = 0.0, {"sash": 0.65, "door": 0.6}
    for t, kind, more in [*spots, (w.len, None, {"w": 0})]:
        half = more["w"] / 2 + 0.05 if "w" in more else kinds[kind]
        w.flat(a, t - half, z + 0.8, z + 1.3, "blue", 0.015)
        a = t + half
    s = w.len * spots[1][0]
    for a, c in ((s - 1.9, s - 0.6), (s + 0.6, s + 1.3)):  # beside the door down to the ground
        w.flat(a, c, z, z + 0.8, "blue", 0.015)
