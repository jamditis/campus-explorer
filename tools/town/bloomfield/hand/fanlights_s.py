"""A house on Belleville Avenue: the kit's house from its look (looks/0_2.json), with what the
photograph of 1977 (Bloomfield Green nomination) shows and a look cannot say: the fan panels over
the ground floor and the triangular dormer.
And the arched fanlight over the door of a house on Elm Street (looks/1_1.json; seen in the
street, October 2026)."""

import math
from pathlib import Path

import houses
import looks
import sides
from facade import Wall

FANS, LIGHT = "s157_332", "s201_221"
IDS = (FANS, LIGHT)
YEARS = {FANS: 1886, LIGHT: 1865}


def arc(s, z, r, high, n=12):
    """The points of a flat arch over (s, z) from right to left: half its width, its height."""
    return [
        (s + r * math.cos(math.pi * k / n), z + high * math.sin(math.pi * k / n))
        for k in range(n + 1)
    ]


def band(w, outer, inner, out, mat):
    """The strip between two arches, on the plane `out` before the wall."""
    for a, b, c, d in zip(outer, outer[1:], inner[1:], inner, strict=False):
        w.m.poly([w.at(*q, out) for q in (d, a, b, c)], w.mats[mat])


def vault(w, line, o0, o1, mat, under=False):
    """The skin of an arch from `o0` to `o1` before the wall, seen from above or from below."""
    for (sa, za), (sb, zb) in zip(line, line[1:], strict=False):
        q = [w.at(sa, za, o0), w.at(sa, za, o1), w.at(sb, zb, o1), w.at(sb, zb, o0)]
        w.m.poly(q[::-1] if not under else q, w.mats[mat])


def fan(w, s, z, r, pane="trim"):
    """A half-round panel (or a fanlight, with `pane` glass) in a raised rim, with its ribs."""
    rim, edge = arc(s, z, r, r), arc(s, z, r + 0.09, r + 0.09)
    w.m.poly([w.at(*q, 0.02) for q in rim], w.mats[pane])
    band(w, edge, rim, 0.07, "trim")
    vault(w, edge, 0.0, 0.07, "trim")
    vault(w, rim, 0.02, 0.07, "trim", under=True)
    for k in range(1, 6):
        t = math.pi * k / 6
        c, d, h = math.cos(t), math.sin(t), 0.012
        p = [
            (s + c * e - d * h * f, z + d * e + c * h * f)
            for e, f in ((0.25 * r, -1), (r, -1), (r, 1), (0.25 * r, 1))
        ]
        w.m.poly([w.at(*q, 0.035) for q in p], w.mats["trim"])


def dormer(home, x, run, half, high):
    """A small triangle on the slope over the left side: `run` metres in from its eaves."""
    p, m = home.main, home.m
    y, foot = p.y1 - run, p.low + p.climb(run)
    back = y - high / p.rise  # where its ridge meets the slope
    pt = home.pt

    # noqa: E731
    def face(k, d, lift=0.0):
        return [
            pt(x + half * k, y + d, foot + lift),
            pt(x - half * k, y + d, foot + lift),
            pt(x, y + d, foot + lift + high * k),
        ]

    m.poly(face(1.0, 0.0), home.mats["trim"])
    m.poly(face(0.5, 0.03, 0.17), home.mats["glass"])
    o, e = 0.25, 1.12  # the roof stands out before the face and beside it
    a, b, c = (
        (x + half * e, y + o, foot + high * (1 - e) + 0.06),
        (x - half * e, y + o, foot + high * (1 - e) + 0.06),
        (x, y + o, foot + high + 0.06),
    )
    top = (x, back, foot + high + 0.06)
    side = [(x + half * e * k, y - 0.02, foot + high * (1 - e) + 0.06) for k in (1, -1)]
    for q, r in ((a, side[0]), (b, side[1])):
        f = [pt(*q), pt(*r), pt(*top), pt(*c)]
        g = [(v[0], v[1], v[2] - 0.09) for v in f]
        if q is a:
            m.poly(f, home.mats["roof"]), m.poly(g[::-1], home.mats["trim"])
            m.poly([f[0], f[3], g[3], g[0]], home.mats["trim"])
        else:
            m.poly(f[::-1], home.mats["roof"]), m.poly(g, home.mats["trim"])
            m.poly([f[3], f[0], g[0], g[3]], home.mats["trim"])


def build(m, p):
    table = looks.table(Path(__file__).parents[1])
    for b in p.d["buildings"]:
        if b["id"] not in IDS:
            continue
        known = table[b["id"]]
        row, mats = looks.shaped(b, known, YEARS[b["id"]]), looks.home_mats(b, known)
        home = houses.House(m, row, mats, p.z)
        with m.inferred(looks.guessed(b, known).__contains__):
            home.build(2)
        if home.doorway:
            p.homes.append((b["id"], *home.doorway))
        if b["id"] == LIGHT:
            t, s = home.groups[0][0], home.head
            ends = home.owner(s, t, 1).side(s)
            w = Wall(m, *(home.xy(*q) for q in ends), mats)
            start = home.sign(s) * ends[0][0 if s in "sn" else 1]
            fan(w, t - start, home.low + home.base + 2.1 + 0.16, 0.55, "glass")
            continue
        (lo, hi), low = home.extent[home.head], home.low
        x = home.wall_line(home.owner(home.head, home.groups[0][0], 1), home.head)
        w = Wall(m, home.xy(x, -lo), home.xy(x, -hi), mats)  # both fronts look along -x
        door, floor = home.groups[0][0] - lo, low + home.base
        fan(w, door, floor + 2.1 + 0.16, 0.6)
        at = next(q for q in sides.row_of(known, "front", 1) if q[1] == "flanked")
        fan(w, (hi - lo) * at[0], floor + at[2]["sill"] + at[2]["h"] + 0.16, 0.6)
        dormer(home, 5.0, 1.2, 1.15, 1.15)
