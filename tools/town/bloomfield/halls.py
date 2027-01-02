"""Clee Hall and Schweitzer Hall, twins on the lawn of Bloomfield's campus: an L of brick on a
pale plaster base with small windows, two brick storeys, a mansard of pointed and rounded slates
with a slim cream dormer over every window, and red doors in brick portals in the court of the L.

Places and heights of the walls, roofs, ventilators and the chimney are from the 2023 scan and the
2020 aerial. The sides to the streets, the ends, the drives, signs, plants and trees are as they
were seen in the street in October 2026. The court of Clee Hall is measured on a photograph (its
camera fitted to the corners in the scan), Schweitzer Hall's on another of June 2023, which shows
its brick going down to the ground there; both are on
https://inside.montclair.edu/campus-life-and-recreation/residence-life/residence-halls.
UNVERIFIED: part of the windows of Schweitzer Hall's south wing in the court, the length of the ramp
to its porch, its end wall over the link, and where the steel container stands along the drive.
"""

import math
from contextlib import nullcontext
from types import SimpleNamespace

import firstbaptist
import garden
import kerbside
import successcenter
from collegehall import STEP, TRIM
from facade import Wall
from houseparts import rod
from letters import write
from library import flat
from looks import material
from quad import (
    C_AREA,
    C_RING,
    LOW,
    S_RING,
    clee,
    schweitzer,
    sides,
    talbott,
    well,
)
from shapely.geometry import Point, Polygon, box
from shapely.ops import unary_union
from shapes import cdt
from signs import plate
from techcenter import GLASS

BRICK = material("brick", "#a67358")
STUCCO = ("plaster", "wall_dcdad2", "#dcdad2")
STAIN = ("plaster", "wall_bdbab0", "#bdbab0")  # the base's foot
SOLDIER = material("brick", "#8c5f4c")  # the courses of upright bricks
TILE = material("brick", "#5a403a")  # the dark tiles over the doors
SLATE = ("shingle", "roof_6b6660", "#6b6660")  # the joints between the slates
SLATES = [("shingle", f"roof_{c}", f"#{c}") for c in ("aba79c", "9d988c", "946e54", "86767e")]
CAP = ("shingle", "roof_8d8c86", "#8d8c86")  # over the hips
FLAT = ("shingle", "roof_8a8d8a", "#8a8d8a")
STRIP = ("shingle", "roof_4f524e", "#4f524e")  # the dark strip along a ridge
SAGE = ("plaster", "trim_f6efdc", "#f6efdc")  # the dormers' wood, cream
SASH = ("plaster", "trim_e9e9e4", "#e9e9e4")
RED = ("metal", "trim_b01620", "#b01620")
DARKRED = ("metal", "trim_8a1119", "#8a1119")
PIPE = ("metal", "trim_8b8a80", "#8b8a80")
GUTTER = ("metal", "trim_55584f", "#55584f")
VENT = ("metal", "trim_eef0f1", "#eef0f1")
BOARD, INK = ("plaster", "trim_fdf4e8", "#fdf4e8"), ("metal", "trim_1d1d1d", "#1d1d1d")
MATS = {"wall": BRICK, "trim": TRIM, "glass": GLASS, "base": STUCCO, "soldier": SOLDIER,
        "tile": TILE, "slate": SLATE, "sage": SAGE, "sash": SASH, "red": RED, "dark": DARKRED,
        "pipe": PIPE, "gutter": GUTTER, "step": STEP, "stain": STAIN, "vent": VENT, "board": BOARD,
        "ink": INK}  # fmt: skip
INSET = 0.45  # how far the mansard leans back
WIDE, HIGH = 1.02, 1.2  # a window
# Heights over the eave: the top of the pale base; (foot, height) of the windows in it and of the
# two storeys; where the wall is parted between those; the window over a portal; a portal's lintel
C_ROWS = SimpleNamespace(base=-6.25, cellar=(-7.5, 1.2), first=(-4.8, 1.2), second=(-2.1, 1.2),
                         part=-3.45, stair=(-3.3, 1.2), lintel=-4.75)  # fmt: skip
S_ROWS = SimpleNamespace(base=-6.8, cellar=(-7.9, 0.9), first=(-6.3, 1.85), second=(-2.5, 1.25),
                         part=-4.0, stair=(-3.75, 1.2), lintel=-4.75)  # fmt: skip
S_LINTEL = S_ROWS.lintel


def window(w, s, z, out=0.0, wide=WIDE, high=HIGH, depth=0.1, stone=True):
    """A white sash window of two by two panes, its middle at s; the wall leaves its hole."""
    s0, s1, z1, o = s - wide / 2, s + wide / 2, z + high, out - depth
    at, put = w.at, lambda mat, *p: w.m.poly(list(p), w.mats[mat])
    put("sash", at(s0, z, out), at(s0, z, o), at(s0, z1, o), at(s0, z1, out))
    put("sash", at(s1, z, o), at(s1, z, out), at(s1, z1, out), at(s1, z1, o))
    put("sash", at(s0, z1, o), at(s1, z1, o), at(s1, z1, out), at(s0, z1, out))
    w.flat(s0, s1, z, z1, "glass", o)
    o += 0.03
    for a, b, c, d in ((s0, s0 + 0.09, z, z1), (s1 - 0.09, s1, z, z1), (s0, s1, z, z + 0.08),
                       (s0, s1, z1 - 0.08, z1), (s0, s1, z + high / 2 - 0.04, z + high / 2 + 0.04),
                       (s - 0.02, s + 0.02, z, z1)):  # fmt: skip
        w.flat(a, b, c, d, "sash", o)
    put("trim", at(s0, z, out), at(s1, z, out), at(s1, z, out - depth), at(s0, z, out - depth))
    if stone:
        w.slab(s0 - 0.05, s1 + 0.05, z - 0.13, z, out + 0.05, "trim")


def pierced(w, z0, z1, holes, mat):
    """The wall from z0 to z1 round `holes` (s0, s1, foot, head)."""
    s = 0.0
    for a, b, foot, head in sorted(holes):
        w.flat(s, a, z0, z1, mat)
        w.flat(a, b, z0, foot, mat)
        w.flat(a, b, head, z1, mat)
        s = b
    w.flat(s, w.len, z0, z1, mat)


def doors(w, s, foot, head, out, transom):
    """Two red leaves with nine panes over a crossed panel each, under a row of small panes."""
    half, top = 0.95, foot + 2.12
    w.flat(s - half, s + half, foot, head, "red", out)
    pane = out + 0.02
    if transom:
        for k in range(8):
            a = s - half + 0.1 + k * 0.2175
            w.flat(a, a + 0.17, top + 0.12, head - 0.12, "glass", pane)
    for side in (-1, 1):
        mid = s + side * 0.47
        for i in (-1, 0, 1):
            for j in range(3):
                z = foot + 1.05 + j * 0.31
                w.flat(mid + i * 0.23 - 0.1, mid + i * 0.23 + 0.1, z, z + 0.27, "glass", pane)
        for turn in (-1, 1):  # the cross
            a, b, z0, z1 = mid - 0.32 * turn, mid + 0.32 * turn, foot + 0.2, foot + 0.9
            d = 0.035 * turn
            ring = [w.at(a - d, z0, pane), w.at(a + d, z0, pane), w.at(b + d, z1, pane),
                    w.at(b - d, z1, pane)]  # fmt: skip
            w.m.poly(ring if turn > 0 else ring[::-1], w.mats["dark"])
        w.slab(s + side * 0.1 - 0.02, s + side * 0.1 + 0.02, foot + 0.8, foot + 1.2, out + 0.07,
               "sash", back=out)  # fmt: skip
    w.flat(s - 0.012, s + 0.012, foot, top, "dark", pane)


def portal(w, s, half, eave, ground, tall, name=None, transom=True, rows=C_ROWS):
    """Brick piers and a stone lintel before the wall, dark tiles over it; `tall`: up to the
    third floor (a number: so far under the eave), with the window of the stair in it and the
    hall's name on a stone."""
    out, sill = 0.45, ground + (0.12 if transom else 0.25)
    lintel = eave + rows.lintel if transom else sill + 2.16
    top = eave - (0.32 if tall is True else tall) if tall else lintel + 1.05
    for a, b in ((s - half, s - 0.96), (s + 0.96, s + half)):
        w.slab(a, b, LOW, lintel, out, "wall", under=False)
    w.slab(s - half - 0.04, s + half + 0.04, lintel, lintel + 0.25, out + 0.05, "trim")
    w.slab(s - half, s + half, lintel + 0.25, lintel + 0.75, out, "tile", under=False)
    if tall:
        z = eave + rows.stair[0]
        over = Wall(w.m, w.at(s - half, 0, out)[:2], w.at(s + half, 0, out)[:2], w.mats)
        hole = (half - WIDE / 2, half + WIDE / 2, z, z + HIGH)
        pierced(over, lintel + 0.75, top, [hole], "wall")
        window(over, half, z)
        for q, r in ((s - half, -1), (s + half, 1)):
            pts = [w.at(q, lintel + 0.75), w.at(q, lintel + 0.75, out), w.at(q, top, out),
                   w.at(q, top)]  # fmt: skip
            w.m.poly(pts if r < 0 else pts[::-1], BRICK)
        w.slab(s - 1.15, s + 1.15, lintel + 0.75, z - 0.13, out + 0.12, "trim", back=out)
        if name:
            for k, line in enumerate(reversed(name)):
                write(over, line, 0.13, half, lintel + 0.83 + k * 0.21, "gutter", 0.14)
    w.slab(s - half - 0.05, s + half + 0.05, top - 0.14 if tall else top - 0.2, top, out + 0.05,
           "trim")  # fmt: skip
    if not tall:
        w.slab(s - half, s + half, lintel + 0.75, top - 0.2, out, "tile", under=False)
    doors(w, s, sill, lintel, 0.04, transom)
    w.slab(s - 1.3, s + 1.3, LOW, sill, out + 0.45, "step", under=False)


def dormer(w, s, eave, top):
    """A slim box of cream wood with a flat top on the mansard, a window in it."""
    half, z0, z1 = 0.58, eave + 0.22, top - 0.06
    lean = lambda z: -INSET * (z - eave) / (top - eave)  # noqa: E731
    foot = z0 + 0.22
    high = min(1.28, z1 - 0.24 - foot)
    s0, s1 = s - 0.43, s + 0.43
    for a, b, c, d in ((s - half, s0, z0, z1), (s1, s + half, z0, z1), (s0, s1, z0, foot),
                       (s0, s1, foot + high, z1)):  # fmt: skip
        w.flat(a, b, c, d, "sage", 0.0)
    window(w, s, foot, wide=0.86, high=high, depth=0.06, stone=False)
    for q, r in ((s - half, -1), (s + half, 1)):
        pts = [w.at(q, z0, lean(z0)), w.at(q, z0), w.at(q, z1), w.at(q, z1, lean(z1))]
        w.m.poly(pts if r < 0 else pts[::-1], SAGE)
    w.slab(s - half - 0.07, s + half + 0.07, z1 - 0.1, z1 + 0.02, 0.09, "sage", back=-INSET)
    w.slab(s - half - 0.03, s + half + 0.03, z0 - 0.06, z0, 0.05, "sage", back=lean(z0))


def cut(ring, inside):
    """The part of a face [(s, z)] where inside(s, z) is not negative."""
    out = []
    for p, q in zip(ring, ring[1:] + ring[:1], strict=True):
        a, b = inside(*p), inside(*q)
        if a >= 0:
            out.append(p)
        if a * b < 0:
            out.append(tuple(p[i] + (q[i] - p[i]) * a / (a - b) for i in (0, 1)))
    return out


def hips(w, eave, top, ends):
    """A narrow cap of slate over each edge where two slopes meet at an outer corner."""
    for e, foot, way in ((ends[0], 0.0, 1), (ends[1], w.len, -1)):
        if e <= 0:
            continue
        ring = []
        for z, lean in ((eave + 0.1, 0.0), (top, -INSET)):
            s = foot + way * (-lean - 0.05)
            ring += [w.at(s, z, lean + 0.05), w.at(s + way * 0.13, z, lean + 0.05)][
                :: 1 if z < top else -1
            ]
        w.m.poly(ring[::way], CAP)


def slates(w, eave, top, ends, dormers):
    """Slates with pointed and rounded ends on the mansard, single ones of them brown or purple."""
    wide, rise = 0.42, 0.3
    e0, e1 = ends
    tall = top - eave - 0.1
    count = math.ceil(tall / rise)
    hip = lambda e, z, out: e * (z - eave - 0.1) / tall - math.copysign(out, e)  # noqa: E731
    for j in range(count):
        head = top - 0.02 - j * rise
        foot = max(head - 0.46, eave + 0.12)
        lean = lambda z, j=j: -INSET * (z - eave - 0.1) / tall + 0.022 + 0.0015 * j  # noqa: E731
        out = 0.022 + 0.0015 * j
        short = min(1.0, (head - foot) / 0.3)  # the lowest row, where the slope ends
        if short < 0.1:
            continue
        for k in range(-3, math.ceil(w.len / wide) + 3):
            s = (k + 0.5 * (j % 2)) * wide
            mid = s + wide / 2
            if any(abs(mid - q) < 0.45 for q in dormers):
                continue
            if j % 2:
                ends_ = [(0.0, 0.2), (0.5, 0.0), (1.0, 0.2)]
            else:
                ends_ = [(0.0, 0.16), (0.28, 0.0), (0.72, 0.0), (1.0, 0.16)]
            pts = [(s + 0.01 + (wide - 0.02) * x, foot + y * short) for x, y in ends_]
            pts += [(s + wide - 0.01, head), (s + 0.01, head)]
            # cut where the next slope begins
            pts = cut(pts, lambda x, z, out=out: x - (hip(e0, z, out) if e0 else 0.0))
            pts = cut(pts, lambda x, z, out=out: w.len - (hip(e1, z, out) if e1 else 0.0) - x)
            if len(pts) < 3:
                continue
            dice = (k * 37 + j * 101 + k * k * j) % 43
            mat = 2 if dice in (3, 17) else 3 if dice == 29 else dice % 2
            w.m.poly([w.at(x, z, lean(z)) for x, z in pts], SLATES[mat])


def side(f, a, b, eave, top, columns, base, portals=(), pipes=(), ends=(0.0, 0.0), vents=(),
         rows=C_ROWS):  # fmt: skip
    """One wall from a to b. `columns`: the middles of its windows; `portals`: [(middle, half,
    tall, name, transom)]; `ends`: how far the mansard's upper edge is in from each end; `base`:
    the plaster round the cellar, None where the brick goes down to the ground; `pipes`: (middle,
    how far its foot is bent aside)."""
    w = Wall(f.m, f.at(*a), f.at(*b), {**MATS, "base": base})
    ground = lambda s: f.z(*w.at(s, 0, 1.0)[:2])  # noqa: E731
    low, part = eave + rows.base, eave + rows.part
    shut = lambda s, more: any(abs(s - q) < half + more for q, half, *_ in portals)  # noqa: E731
    free = [s for s in columns if not shut(s, WIDE / 2)]
    over = [q for q, _, tall, *_ in portals if not tall]
    sets = {"cellar": free if base else [], "first": free, "second": free, "stair": over}

    def cut(name):
        z, high = getattr(rows, name)
        return [(s - WIDE / 2, s + WIDE / 2, eave + z, eave + z + high) for s in sets[name]]

    foot = LOW
    if base:
        stained(w, low, cut("cellar"))
        w.slab(-0.015, w.len + 0.015, low, low + 0.23, 0.015, "soldier")
        foot = low + 0.23
    pierced(w, foot, part, cut("first"), "wall")
    pierced(w, part, eave - 0.24, cut("second") + cut("stair"), "wall")
    for name, ss in sets.items():
        z, high = getattr(rows, name)
        for s in ss:
            window(w, s, eave + z, high=high, stone=name != "cellar")
    w.flat(0, w.len, eave - 0.24, eave, "soldier")
    for s in vents:  # a panel of open brickwork over the stair's window
        w.flat(s - 0.47, s + 0.47, eave - 1.2, eave - 0.4, "soldier", 0.012)
    for s, bent in pipes:
        g = ground(s)
        w.slab(s - 0.055, s + 0.055, g, eave - 0.05, 0.12, "pipe", under=False)
        if bent:
            w.slab(*sorted((s, s + bent)), g + 0.05, g + 0.17, 0.2, "pipe", back=0.08)
    for s, half, tall, name, transom in portals:
        portal(w, s, half, eave, ground(s), tall, name, transom, rows)
    w.slab(-0.05, w.len + 0.05, eave - 0.03, eave + 0.12, 0.17, "gutter")
    e0, e1 = ends
    f.m.poly([w.at(0, eave + 0.1), w.at(w.len, eave + 0.1), w.at(w.len - e1, top, -INSET),
              w.at(e0, top, -INSET)], SLATE)  # fmt: skip
    dormers = [
        s for s in sorted([*columns, *(q for q, *_ in portals)]) if e0 + 0.5 < s < w.len - e1 - 0.5
    ]
    slates(w, eave, top, ends, dormers)
    hips(w, eave, top, ends)
    for s in dormers:
        dormer(w, s, eave, top)


def stained(w, low, holes):
    """The plaster of the base, darker at its foot."""
    dirt = min([low - 1.3, *(h[2] - 0.05 for h in holes)])
    w.flat(0, w.len, LOW, dirt, "stain")
    pierced(w, dirt, low, holes, "base")


def end_wall(f, a, b, eave, top, wins, base, rows, sills=True):
    """The brick end of a wing, up to the roof. `wins`: (middle, foot, width, height)."""
    w = Wall(f.m, f.at(*a), f.at(*b), {**MATS, "base": base})
    low = eave + rows.base
    holes = [(s - wide / 2, s + wide / 2, z, z + high) for s, z, wide, high in wins]
    stained(w, low, [h for h in holes if h[3] < low])
    w.slab(-0.015, w.len + 0.015, low, low + 0.23, 0.015, "soldier")
    shape = box(0, low + 0.23, w.len, top).difference(
        unary_union([box(p, z0, q, z1) for p, q, z0, z1 in holes])
    )
    for t in cdt(shape):
        f.m.poly([w.at(*p) for p in t], BRICK)
    for s, z, wide, high in wins:
        window(w, s, z, wide=wide, high=high, stone=z > low)
    for s, turn in ((0, 1), (w.len, -1)):
        ring = [w.at(s, eave), w.at(s, top), w.at(s, top, -0.3), w.at(s, eave, -0.3)]
        f.m.poly(ring[::turn], BRICK)
    back = [(w.len, eave), (0, eave), (0, top), (w.len, top)]
    f.m.poly([w.at(*p, -0.3) for p in back], BRICK)
    w.slab(0, w.len, top - 0.02, top + 0.12, 0.05, "gutter", back=-0.3)
    return w


def low_roof(f, e0, e1, ei, n0, n1, ni, z, ridge):
    """The low roof inside the mansard's upper edge: the outer corner at (e1, n0), the inner one
    at (ei, ni), gables at the ends e0 and n1."""
    d = math.copysign(INSET, ni - n0)
    e1, ei, n0, ni = e1 - INSET, ei + INSET, n0 + d, ni - d
    er, nr = (e1 + ei) / 2, (n0 + ni) / 2
    r = (er, nr, ridge)
    a, b, c, g = (e0, n0, z), (e1, n0, z), (ei, ni, z), (e0, ni, z)
    for pts in (
        [a, b, r, (e0, nr, ridge)],
        [g, (e0, nr, ridge), r, c],
        [b, (e1, n1, z), (er, n1, ridge), r],
        [c, r, (er, n1, ridge), (ei, n1, z)],
    ):
        f.face(pts, FLAT)
    f.face([a, g, (e0, nr, ridge)], BRICK, (-1, 0, 0))
    f.face([(ei, n1, z), (e1, n1, z), (er, n1, ridge)], BRICK, (0, math.copysign(1, n1 - n0), 0))


def ventilator(f, e0, e1, n0, n1, z0, z1, front):
    """A long low box out of the roof, light metal, louvres in the side `front`."""
    ring = flat(e0, e1, n0, n1)
    f.face([(*p, z1) for p in ring], VENT)
    for i, (a, b) in enumerate(zip(ring, ring[1:] + ring[:1], strict=True)):
        w = Wall(f.m, f.at(*a), f.at(*b), MATS)
        w.flat(0, w.len, z0, z1, "vent")
        if i == front:
            louvres(w, w.len / 2, z1 - 0.85, w.len - 0.3, 0.7)


def louvres(w, s, foot, wide, high):
    """A field of slats with dark gaps, its middle at s."""
    w.slab(s - wide / 2, s + wide / 2, foot, foot + high, 0.03, "vent")
    n = max(3, round(high / 0.13))
    for k in range(n):
        z = foot + 0.04 + (high - 0.08) * k / n
        w.flat(s - wide / 2 + 0.05, s + wide / 2 - 0.05, z, z + 0.05, "gutter", 0.035)


def spread(length, near, count):
    """Middles of `count` windows, the first and the last `near` metres from the corners."""
    return [near + (length - 2 * near) * k / (count - 1) for k in range(count)]


def around(f, ring, eave, top, spec, rows):
    """All sides of a hall. `spec`: what is known of a side by its number; `sure` says that a
    photograph shows it."""
    n = len(ring)
    gables = {i for i, s in spec.items() if "gable" in s}
    for i, (a, b) in enumerate(zip(ring, ring[1:] + ring[:1], strict=True)):
        about = dict(spec.get(i, {}))
        sure, base = about.pop("sure", False), about.pop("base", STUCCO)
        if i in gables:
            end_wall(f, a, b, eave, top, about["gable"], base, rows)
            continue
        columns = about.pop("columns")
        # the mansard is mitred at an outer corner (in) and at the court's (out), square at a gable
        ends = []
        for corner, other in ((i, (i - 1) % n), ((i + 1) % n, (i + 1) % n)):
            p, q, r = ring[corner - 1], ring[corner], ring[(corner + 1) % n]
            turn = (q[0] - p[0]) * (r[1] - q[1]) - (q[1] - p[1]) * (r[0] - q[0])
            ends.append(0.0 if other in gables else math.copysign(INSET, turn))
        with nullcontext() if sure else f.m.inferred():
            side(f, a, b, eave, top, columns, base, ends=ends, rows=rows, **about)


# Clee Hall's court on the photograph: (e, n, radius, height) of its bushes, and its seats
C_BUSHES = [(0.4, 9.1, 0.95, 1.6), (2.9, 9.6, 0.36, 0.72), (3.9, 9.6, 0.36, 0.72),
            (4.9, 9.6, 0.36, 0.72), (11.7, 9.6, 0.55, 0.9), (14.4, 9.5, 0.6, 1.3),
            (14.6, 8.1, 0.65, 1.3), (14.7, 7.0, 0.55, 1.1), (14.6, 3.1, 0.45, 0.9),
            (14.4, 1.1, 0.9, 1.7)]  # fmt: skip
C_BENCHES = [((9.5, 1.5), (11.4, 1.6)), ((11.9, 1.9), (13.4, 1.8)), ((7.6, -1.6), (9.6, -2.0))]
C_BEDS = [[(-0.2, 8.0), (4.0, 7.7), (7.3, 9.0), (7.3, 10.38), (-0.2, 10.38)],
          [(13.6, 0.3), (15.28, 0.3), (15.28, 3.5), (14.2, 3.2)]]  # fmt: skip
# along Austin Place from the south: columnar evergreens, round shrubs (e, n, radius, height)
C_CYPRESS = [(28.7, n) for n in (0.9, 1.9, 2.9, 3.9)]
C_SHRUBS = [(28.8, 6.4, 0.6, 1.1), (28.9, 8.2, 0.7, 1.2), (28.8, 10.4, 0.6, 1.0),
            (28.9, 16.2, 0.65, 1.1)]  # fmt: skip
C_WALL_BED = flat(27.65, 29.8, 0.2, 21.9)
C_ROUND = (120.6, -134.9)  # the round bed of bark under the tree at the north-west corner
C_FENCE = (14.1, 20.4, -1.7, 0.05)  # the white fence round the condensers at the south end
FIR = ("wood", "trim_33482e", "#33482e")
LEAVES = [("grass", f"SW_foliage_ground_{c}_bf", f"#{c}") for c in ("4f6b38", "5f7a3e")]
C_EAVE, C_TOP = 47.8, 50.2
C_END = [(q, C_EAVE + z, 1.02, 1.2) for q in (0.0,) for z in (-4.8, -2.1, 0.45)]
C_SPEC = {
    0: {"sure": True, "columns": [2.07, 5.68, 12.2, 14.6], "pipes": ((0.64, 0),),
        "portals": [(9.17, 1.67, True, ("LESTER H. CLEE", "HALL"), True)]},
    1: {"sure": True, "columns": [0.73, 2.6, 8.4], "pipes": ((9.8, 0),), "vents": (5.15,),
        "portals": [(5.17, 1.49, False, None, True)]},
    2: {"sure": True, "gable": [(6.15 + s, *q) for s, *q in C_END]
        + [(s, 40.35, 0.9, 1.1) for s in (2.2, 3.4, 8.9, 10.1)]},
    3: {"sure": True, "columns": spread(22.0, 2.9, 6), "pipes": ((22 - 2.9 - 1.5 * 3.24, 0.45),)},
    4: {"sure": True, "columns": spread(27.8, 2.9, 7)},
    5: {"sure": True, "gable": [(5.85 + s, *q) for s, *q in C_END]
        + [(s, 40.6, 0.75, 0.7) for s in (3.4, 8.3)]},
}  # fmt: skip
S_EAVE, S_TOP = 48.25, 50.65
S_SPEC = {
    0: {"sure": True, "columns": spread(28.4, 2.6, 7)},
    1: {"sure": True, "columns": spread(23.9, 2.0, 7)},
    2: {"sure": True, "gable": [(6.45, z, 0.7, 0.9) for z in (45.0, 47.2, 49.4)]},
    3: {"sure": True, "base": None, "columns": [2.5, 8.3, 10.7], "pipes": ((0.6, 0),),
        "vents": (5.6,), "portals": [(5.65, 1.75, 1.7, None, False)]},
    4: {"base": None, "columns": [1.2, 6.6, 13.4], "pipes": ((15.0, 0),), "vents": (3.5, 9.63),
        "portals": [(3.5, 1.5, False, None, False), (9.63, 1.5, False, None, False)]},
    5: {"gable": []},
}  # fmt: skip
SHAFT = (23.9, 26.2, 22.7, 24.4)  # the chimney at the north end, in the scan and on the aerial
# trees of the map that do not stand there, and those that do: x, y, height, crown, kind
AWAY = [(124.8, -156.2), (136.0, -161.5), (121.2, -134.3), (133.8, -126.8), (144.6, -128.6),
        (128.4, -203.2), (138.0, -199.0), (158.6, -211.8)]  # fmt: skip
TREES = [
    (127.6, -153.4, 19.5, 8.5, "PinOak"),  # three trunks in the angle of Clee Hall
    (128.7, -152.6, 18.4, 7.4, "PinOak"),
    (127.8, -152.1, 17.6, 7.0, "PinOak"),
    (*C_ROUND, 16.5, 6.8, "PinOak"),
    (133.8, -126.8, 16.0, 6.2, "LondonPlane"),  # at the curb of Liberty Street
    (157.6, -132.8, 9.5, 3.4, "HoneyLocust"),  # yellow leaves
    (154.8, -147.6, 4.6, 1.1, "RedMaple"),  # the thin young one
    (129.2, -203.2, 21.5, 10.0, "PinOak"),  # in the angle of Schweitzer Hall
    (138.0, -199.6, 15.0, 5.0, "PinOak"),
    (158.4, -212.8, 9.4, 3.3, "RedMaple"),  # dark red
    (158.0, -205.8, 9.8, 3.4, "PinOak"),
]
DECK, PALE_WOOD = ("wood", "trim_9a7b5c", "#9a7b5c"), ("wood", "trim_d9ccb4", "#d9ccb4")
DECK_RED = ("wood", "trim_a5302a", "#a5302a")
WALLING, YELLOW = ("concrete", "trim_b3aea4", "#b3aea4"), ("metal", "trim_e3b81e", "#e3b81e")
RAIL, SKIP = ("metal", "trim_a7aba6", "#a7aba6"), ("metal", "trim_3a3f42", "#3a3f42")
PORCH = (10.7, 13.3, 11.9, 13.9)  # Schweitzer Hall's glass porch, on the aerial too
RAMP = (7.4, 10.7, 12.95, 14.1)  # up to it, between brick walls


def verge(m, p):
    """The grass at the kerb of Liberty Street before Clee Hall, a young tree and two meters on it.
    UNVERIFIED: its width and the places."""
    lawn = ("grass", "city_lawn", "#4b5d2c")
    a, u, long = (126.5, -125.4), (0.9956, -0.0934), 27.5
    at = lambda s, o: (a[0] + u[0] * s + u[1] * o, a[1] + u[1] * s - u[0] * o)  # noqa: E731
    firstbaptist.turf(m, p.z, Polygon([at(0, 0), at(0, 1.6), at(long, 1.6), at(long, 0)]), lawn)
    p.d["trees"].append([*at(9.0, 0.8), 6.5, 2.0, p.d["kinds"].index("RedMaple")])
    for s in (4.0, 17.0):
        kerbside.put(p, "meter_station", at(s, 1.2))


def plaza():
    """The paving of the two courts: from the photograph (Clee Hall) and the aerial."""
    c = [(4.2, 6.2), (4.5, 1.5), (4.9, -1.8), (5.1, -4.4), (7.6, -4.7), (7.7, -0.4), (9.1, -0.3),
         (13.6, 0.9), (14.9, 3.7), (14.9, 6.6), (13.8, 8.8), (10.9, 9.7), (7.2, 9.7), (4.0, 7.5),
         (-1.8, 7.7), (-1.8, 6.4)]  # fmt: skip
    s = [(-3.0, 15.4), (3.5, 14.8), (3.7, 12.8), (15.0, 12.8), (15.0, 15.0), (13.4, 20.4),
         (9.4, 20.4), (8.6, 17.0), (3.6, 16.6), (-3.0, 17.0)]  # fmt: skip
    courts = [Polygon([f.at(*p) for p in q]) for f, q in ((clee(), c), (schweitzer(), s))]
    courts += [schweitzer().ring(q) for q in (*S_WALKS, S_SOUTH)]
    return unary_union([*courts, successcenter.paving()])


def build_clee(m, ground):
    f = clee(m)
    f.z = ground
    around(f, C_RING, C_EAVE, C_TOP, C_SPEC, C_ROWS)
    low_roof(f, -0.2, 27.6, 15.3, 22.1, 0.1, 10.4, C_TOP, 52.1)
    f.solid(20.6, 22.3, 0.12, 15.6, 51.8, 52.14, STRIP)
    for e in (8.05, 14.9):
        ventilator(f, e - 0.8, e + 0.8, 17.2, 20.8, 50.2, 51.7, 2)
    for n in (9.3, 13.0):
        ventilator(f, 22.6, 26.3, n - 0.8, n + 0.8, 50.2, 51.68, 1)
    south = Wall(m, f.at(*C_RING[2]), f.at(*C_RING[3]), MATS)
    louvres(south, 6.15, 50.95, 0.6, 0.55)
    east = Wall(m, f.at(*C_RING[3]), f.at(*C_RING[4]), MATS)
    plate(east, 20.75, 41.95, ("CLEE HALL",), 1.5, 0.5, 0.13)
    sides(f, well(f, C_AREA, 39.2, 0.4), ground)
    condensers(f, ground)


def boards(f, a, b, ground, high, mat, both=True):
    """A fence of upright boards from a to b."""
    w = Wall(f.m, f.at(*a), f.at(*b), {"board": mat})
    n = max(1, round(w.len / 0.19))
    low = min(ground(*w.at(s, 0)[:2]) for s in (0, w.len))
    w.flat(0, w.len, low - 0.1, low + high - 0.01, "board")
    for k in range(n):
        s = w.len * k / n
        w.slab(s, s + w.len / n - 0.02, low - 0.1, low + high, 0.02, "board", back=-0.02)
    if both:
        back = Wall(f.m, f.at(*b), f.at(*a), {"board": mat})
        back.flat(0, w.len, low - 0.1, low + high - 0.01, "board", 0.02)
    w.slab(0, w.len, low + 0.3, low + 0.4, -0.02, "board", back=-0.07)


def condenser(f, e, n, half, z, high):
    """An air conditioner's box with its dark grille and the ring of its fan."""
    f.solid(e - half, e + half, n - half, n + half, z, z + high, PIPE)
    f.solid(e - half - 0.02, e + half + 0.02, n - half - 0.02, n + half + 0.02, z + high,
            z + high + 0.06, VENT)  # fmt: skip
    f.solid(e - half * 0.6, e + half * 0.6, n - half * 0.6, n + half * 0.6, z + high + 0.06,
            z + high + 0.1, GUTTER)  # fmt: skip


def condensers(f, ground):
    """Clee Hall's three condensers (on the aerial) behind the tall white fence at the drive."""
    e0, e1, n0, n1 = C_FENCE
    boards(f, (e0, n1), (e0, n0), ground, 2.2, BOARD)
    boards(f, (e0, n0), (e1, n0), ground, 2.2, BOARD)
    for e in (15.6, 17.4, 19.2):
        z = ground(*f.at(e, -0.8))
        condenser(f, e, -0.8, 0.5, z - 0.1, 1.2)


def ground_plants(m, f, ground):
    """The strip of low leafy plants along Liberty Street, loose and of uneven height."""
    garden.bed(m, [f.at(*p) for p in flat(-0.1, 27.5, 22.15, 23.5)], ground)
    for k in range(46):
        for j in range(3):
            i = 3 * k + j
            e = 0.25 + 0.595 * k + 0.2 * math.sin(i * 2.7)
            n = 22.45 + 0.38 * j + 0.1 * math.sin(i * 1.9)
            r, high = 0.42 + 0.09 * math.sin(i * 3.3), 0.36 + 0.13 * math.sin(i * 2.1)
            c, z = f.at(e, n), ground(*f.at(e, n))
            foot, brow = (
                [(c[0] + q * r * math.cos(t), c[1] + q * r * math.sin(t), z + h)
                 for t in (math.pi / 3 * a + i + turn for a in range(6))]
                for q, h, turn in ((1.0, 0.02, 0.0), (0.72, high * 0.75, 0.4))
            )  # fmt: skip
            leaf = LEAVES[i * 5 % 7 // 4]
            for a in range(6):
                b = (a + 1) % 6
                m.poly([foot[a], foot[b], brow[b], brow[a]], leaf)
                m.poly([brow[a], brow[b], (*c, z + high)], leaf)


def court(m, ground):
    """The bushes, benches, table and bin of Clee Hall's court."""
    f = clee(m)
    z = lambda e, n: ground(*f.at(e, n))  # noqa: E731
    for ring in C_BEDS:
        garden.bed(m, [f.at(*p) for p in ring], ground)
    for e, n, r, high in C_BUSHES:
        garden.bush(m, f.at(e, n), z(e, n), r, high)
    garden.bed(m, [f.at(*p) for p in C_WALL_BED], ground)
    for spot in C_CYPRESS:
        garden.cypress(m, f.at(*spot), z(*spot) - 0.1, 0.5, 5.2, FIR, 10, 12)
    for e, n, r, high in C_SHRUBS:
        garden.bush(m, f.at(e, n), z(e, n), r, high)
    ground_plants(m, f, ground)
    garden.bed(m, list(Point(C_ROUND).buffer(2.0, 6).exterior.coords)[:-1], ground)
    for a, b in C_BENCHES:
        garden.bench(m, f.at(*a), f.at(*b), z(*a), garden.RED)
    garden.bench(m, f.at(11.2, 8.7), f.at(13.0, 8.7), z(12, 8.7), garden.GREY, 1)
    garden.table(
        m, f.at(9.1, 4.0), garden.along(f.at(8.2, 4.7), f.at(9.9, 3.1)), z(9, 4), garden.BLUE
    )
    garden.bin_(m, f.at(10.5, 8.6), z(10.5, 8.6))


# Schweitzer Hall's court on the university's photograph of June 2023: beds of bark under the oaks
S_BEDS = [[(0.2, 17.3), (3.6, 17.0), (8.2, 17.6), (9.0, 20.6), (6.5, 24.6), (0.6, 25.4),
           (-2.2, 22.4), (-1.6, 18.6)],
          [(10.7, 20.8), (13.6, 20.8), (13.2, 24.4), (10.7, 24.8)]]  # fmt: skip
S_WALKS = [[(8.2, 17.0), (10.6, 18.0), (10.6, 28.0), (8.4, 28.0), (9.05, 20.6)],
           [(-3.2, 14.9), (0.2, 17.2), (-1.65, 18.6), (-2.25, 22.4), (-1.2, 28.0), (-3.2, 28.0),
            (-4.3, 22.4), (-3.6, 18.0)]]  # fmt: skip
S_SOUTH = [(9.0, -3.1), (36.6, -3.1), (36.6, -1.6), (9.0, -1.6)]  # along the south side
S_BENCHES = [((8.7, 19.5), (10.2, 19.3)), ((6.9, 18.2), (8.2, 18.0)), ((3.9, 15.0), (5.2, 14.9))]
BROWN = ("wood", "trim_54392f", "#54392f")


def round_table(m, c, z, mat):
    """A round table of steel mesh with three bent seats."""
    ring = lambda r, a, b, n=20: [(c[0] + r * math.cos(a + (b - a) * k / n),  # noqa: E731
                                   c[1] + r * math.sin(a + (b - a) * k / n))
                                  for k in range(n + 1)]  # fmt: skip
    m.prism(ring(0.6, 0, 2 * math.pi)[:-1], z + 0.71, z + 0.76, mat, True)
    for k in range(3):
        t = 2 * math.pi * k / 3
        seat = ring(1.15, t - 0.5, t + 0.5, 8) + ring(0.85, t - 0.5, t + 0.5, 8)[::-1]
        m.prism(seat, z + 0.42, z + 0.46, mat, True)
        u = (math.cos(t), math.sin(t))
        for r, high in ((0.3, 0.71), (1.0, 0.42)):
            foot = (c[0] + u[0] * r, c[1] + u[1] * r)
            m.box(foot, u, (0.025, 0.025), z - 0.1, z + high, garden.IRON)
        m.box((c[0] + u[0] * 0.65, c[1] + u[1] * 0.65), u, (0.38, 0.02), z + 0.04, z + 0.08,
              garden.IRON, True)  # fmt: skip


def dining_court(m, ground):
    """The beds, tables and seats of Schweitzer Hall's court."""
    f = schweitzer(m)
    z = lambda e, n: ground(*f.at(e, n))  # noqa: E731
    for ring in S_BEDS:
        garden.bed(m, [f.at(*p) for p in ring], ground)
    round_table(m, f.at(3.0, 23.6), z(3.0, 23.6) + 0.03, garden.GREEN)
    along = garden.along(f.at(0, 0), f.at(1.0, -0.75))
    garden.table(m, f.at(5.2, 20.9), along, z(5.2, 20.9) + 0.03, garden.BLUE)
    for e, n in ((8.6, 16.4), (6.6, 15.7)):
        garden.table(m, f.at(e, n), f.E, z(e, n), BROWN)
    for a, b in S_BENCHES:
        garden.bench(m, f.at(*a), f.at(*b), z(*a), garden.RED)
    garden.bench(m, f.at(6.6, 14.2), f.at(4.9, 14.2), z(5, 14.2), garden.RED, -1)
    garden.bin_(m, f.at(4.4, 14.3), z(4.4, 14.3))
    for e, n, r, high in ((13.9, 17.4, 0.75, 1.5), (14.0, 18.9, 0.5, 0.7), (14.4, 22.8, 0.35, 0.4),
                          (2.4, 12.6, 0.35, 0.35), (0.9, 12.6, 0.35, 0.35)):  # fmt: skip
        garden.bush(m, f.at(e, n), z(e, n), r, high)


def rail(f, a, b, ground, mat, lift=0.0, high=1.0, step=2.0):
    """A rail of two tubes on posts from a to b, `lift` over the ground."""
    n = max(1, round(math.dist(a, b) / step))
    spots = [tuple(a[i] + (b[i] - a[i]) * k / n for i in (0, 1)) for k in range(n + 1)]
    spots = [(*p, ground(*f.at(*p)) + lift) for p in spots]
    for e, n_, z in spots:
        f.solid(e - 0.025, e + 0.025, n_ - 0.025, n_ + 0.025, z - 0.1, z + high, mat)
    for p, q in zip(spots, spots[1:], strict=False):
        for up in (high * 0.5, high):
            rod(f, (*p[:2], p[2] + up), (*q[:2], q[2] + up), 0.024, mat)


def porch(f, ground):
    """The glass porch before the second door and the ramp up to it, between low brick walls."""
    e0, e1, n0, n1 = PORCH
    floor, top = ground(*f.at(e0, n1)) + 0.3, S_EAVE + S_LINTEL + 0.15
    f.solid(e0, e1, n0, n1, LOW, floor, STEP)
    f.solid(e0 - 0.06, e1 + 0.06, n0, n1 + 0.06, top - 0.42, top, SASH, True)
    for a, b, doors_ in (((e0, n1), (e0, n0), True), ((e1, n1), (e0, n1), False),
                         ((e1, n0), (e1, n1), False)):  # fmt: skip
        w = Wall(f.m, f.at(*a), f.at(*b), {**MATS, "wall": BRICK})
        w.flat(0, w.len, floor, top - 0.4, "glass", -0.05)
        cuts = [0.04, 0.98, w.len - 0.04] if doors_ else [0.04, w.len / 2, w.len - 0.04]
        for s in cuts:
            w.slab(s - 0.045, s + 0.045, floor, top - 0.4, 0.02, "sash", back=-0.06, under=False)
        w.flat(0, w.len, floor + 1.25, floor + 1.33, "sash", 0.0)
        w.slab(0.98 if doors_ else 0, w.len, floor, floor + 0.55, 0.03, "wall", under=False)
    a0, a1, b0, b1 = RAMP
    low = ground(*f.at(a0, (b0 + b1) / 2)) + 0.03
    with f.m.inferred():
        f.face([(a0, b0, low), (a1, b0, floor), (a1, b1, floor), (a0, b1, low)], STEP)
        for n in (b0, b1):
            for k in range(3):
                p, q = a0 + (a1 - a0) * k / 3, a0 + (a1 - a0) * (k + 1) / 3
                z = low + (floor - low) * (k + 1) / 3 + 0.5
                f.solid(p, q, n - 0.15, n + 0.15, LOW, z, BRICK)
                f.solid(p, q, n - 0.19, n + 0.19, z, z + 0.08, TRIM)
            f.solid(a0 - 0.3, a0 + 0.3, n - 0.3, n + 0.3, LOW, low + 1.0, BRICK)
            f.solid(a0 - 0.35, a0 + 0.35, n - 0.35, n + 0.35, low + 1.0, low + 1.12, TRIM)


def chimney(f):
    """The square shaft before the north end, its corbelled head and the hall's name on it."""
    e0, e1, n0, n1 = SHAFT
    f.solid(e0, e1, n0, n1, LOW, 52.55, BRICK)
    for z0, z1, out in ((52.55, 52.72, 0.07), (52.72, 52.89, 0.14), (52.89, 53.35, 0.21)):
        f.solid(e0 - out, e1 + out, n0 - out, n1 + out, z0, z1, BRICK, True)
    f.solid(e0 - 0.26, e1 + 0.26, n0 - 0.26, n1 + 0.26, 53.35, 53.5, TRIM, True)
    w = Wall(f.m, f.at(e1, n1), f.at(e0, n1), MATS)
    w.slab(0.15, w.len - 0.15, 42.7, 43.45, 0.05, "board")
    for text, z in (("SCHWEITZER", 43.12), ("HALL", 42.82)):
        write(w, text, 0.2, w.len / 2, z, "ink", 0.06, 0.95)


def red_box(f, ground):
    """The south side's second bay: a closed red shaft over its tall window, below it a deck with
    an air conditioner behind a fence of pale boards."""
    e = S_SPEC[0]["columns"][1]
    low = ground(*f.at(e, -1.5))
    f.solid(e - 0.8, e + 0.8, -0.95, 0.0, low + 0.55, 44.05, DECK_RED, True)
    f.solid(e - 0.86, e + 0.86, -1.01, 0.0, 44.05, 44.13, DECK_RED, True)
    for k in range(5):  # its boards
        s = e - 0.64 + 0.32 * k
        f.solid(s - 0.015, s + 0.015, -0.965, -0.94, low + 0.6, 44.0, DARKRED)
    e0, e1, n0 = e - 2.0, e + 2.2, -2.5
    f.solid(e0, e1, n0, 0.0, low - 0.3, low + 0.55, DECK)
    condenser(f, e + 1.35, -1.65, 0.7, low + 0.5, 1.6)
    over = lambda x, y: low + 0.6  # noqa: E731, ARG005
    for a, b in (((e0, 0.0), (e0, n0)), ((e0, n0), (e1, n0)), ((e1, n0), (e1, 0.0))):
        boards(f, a, b, over, 1.1, PALE_WOOD)


def drive(m, ground):
    """North of Schweitzer Hall: the concrete wall of the drive on Talbott Hall's side with a grey
    tube rail, the steel container."""
    f = talbott(m)  # its ramp to the basement begins behind the wall
    y0, y1, x0, x1 = -0.62, -0.28, 11.2, 25.2
    n = 5
    for k in range(n):
        a, b = (x0 + (x1 - x0) * j / n for j in (k, k + 1))
        top = ground(*f.at((a + b) / 2, y0)) + 1.08
        f.solid(a, b, y0, y1, LOW, top, WALLING)
        for e in (a + 0.1, b - 0.1):
            f.solid(e - 0.025, e + 0.025, -0.475, -0.425, top - 0.05, top + 0.85, RAIL)
        for up in (0.45, 0.85):
            f.solid(a, b, -0.475, -0.425, top + up - 0.05, top + up, RAIL, True)
    end = ground(*f.at(x1, y0)) + 1.1
    for a, b, mat in ((x1 - 0.5, x1 - 0.02, YELLOW), (x1 - 0.02, x1 + 0.4, RED)):
        f.solid(a, b, y0 - 0.02, y1 + 0.02, LOW, end, mat)
    s = schweitzer(m)
    with m.inferred():  # the container's place along the wall
        e0, e1, n0, n1 = 16.6, 21.2, 25.0, 26.9
        z = min(ground(*s.at(e, k)) for e in (e0, e1) for k in (n0, n1))
        s.solid(e0, e1, n0, n1, z - 0.05, z + 0.12, SKIP)
        for box_ in ((e0, e1, n0, n0 + 0.08), (e0, e1, n1 - 0.08, n1), (e0, e0 + 0.08, n0, n1),
                     (e1 - 0.08, e1, n0, n1)):  # fmt: skip
            s.solid(*box_, z + 0.1, z + 1.5, SKIP)
        for k in range(5):  # its ribs
            e = e0 + 0.3 + (e1 - e0 - 0.6) * k / 4
            for a, b in ((n0 - 0.06, n0), (n1, n1 + 0.06)):
                s.solid(e - 0.05, e + 0.05, a, b, z - 0.05, z + 1.45, SKIP)


def build_schweitzer(m, ground):
    f = schweitzer(m)
    f.z = ground
    around(f, S_RING, S_EAVE, S_TOP, S_SPEC, S_ROWS)
    low_roof(f, 0.0, 28.4, 15.5, 0.0, 23.9, 11.9, S_TOP, 52.33)
    f.solid(21.1, 22.8, 6.6, 23.6, 52.0, 52.37, STRIP)
    f.solid(22.8, 26.9, 6.9, 11.0, 50.6, 51.95, STRIP)  # the box on the slope to Austin Place
    level = lambda x, y: 51.95  # noqa: E731, ARG005
    for a, b in (((22.9, 7.0), (26.8, 7.0)), ((26.8, 7.0), (26.8, 10.9)),
                 ((26.8, 10.9), (22.9, 10.9))):  # fmt: skip
        rail(f, a, b, level, PIPE, 0.0, 0.5)
    # west of the shaft the brick of the north end goes down to the ground, as on the photograph
    north = Wall(m, f.at(*S_RING[2]), f.at(*S_RING[3]), MATS)
    north.flat(S_RING[2][0] - SHAFT[0], north.len, LOW, S_EAVE + S_ROWS.base + 0.24, "wall", 0.02)
    chimney(f)
    red_box(f, ground)
    porch(f, ground)
    over = Wall(m, f.at(PORCH[1], PORCH[3] + 0.06), f.at(PORCH[0], PORCH[3] + 0.06), MATS)
    write(over, "DINING HALL", 0.17, 1.3, S_EAVE + S_LINTEL - 0.14, "gutter", 0.02)
    plate(Wall(m, f.at(*S_RING[3]), f.at(*S_RING[4]), MATS), 1.35, 43.35, ("SCHWEITZER HALL",),
          1.35, 0.45, 0.08)  # fmt: skip
    successcenter.build(m, ground)


def plant(p):
    """The trees round both halls as they stand in the street."""
    kinds = p.d["kinds"]
    rows = [t for t in p.d["trees"] if all(math.dist(t[:2], q) > 2.5 for q in AWAY)]
    for x, y, high, r, kind in TREES:
        if kind in kinds:
            rows.append([x, y, high, r, kinds.index(kind)])
            if getattr(p, "props", None):
                p.props.hold(x, y, 0.45)
    p.d["trees"] = rows


def build(m, p):
    build_clee(m, p.z)
    build_schweitzer(m, p.z)
    drive(m, p.z)
    court(m, p.z)
    dining_court(m, p.z)
    f = schweitzer(m)
    garden.bush(m, f.at(30.4, 0.6), p.z(*f.at(30.4, 0.6)), 1.15, 2.1)
    rail(f, (9.2, -1.5), (28.6, -1.5), p.z, garden.IRON)
    plant(p)
    with m.inferred():
        verge(m, p)
        successcenter.around(m, p.z)
