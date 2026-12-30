"""The Italianate house of 1856 at the corner of Belleville Avenue: the kit's house from its look
(looks/1_2.json), with
the arcaded porch and the carriage way of the photograph of 1977 (Bloomfield Green nomination)."""

import math
from pathlib import Path

import houses
import looks
from frame import Frame

ID = "s230_387"
BRICK = looks.material("brick", "#8a5142")  # the steps (seen in the street, October 2026)
TOP, SPRING, RISE = (
    4.62,
    2.75,
    1.05,
)  # over `low`: the porch's roof; where an arch begins; its height


def arch(f, a, b, foot, top, half, spring, rise, thick, mat):
    """A wall from a to b (its outside on the right) with a flat-arched way in its middle."""
    n, length = 12, math.dist(a, b)
    u = ((b[0] - a[0]) / length, (b[1] - a[1]) / length)
    at = lambda t, z, k: (a[0] + u[0] * t - u[1] * k, a[1] + u[1] * t + u[0] * k, z)  # noqa: E731
    mid = length / 2
    line = [
        (mid - half * math.cos(math.pi * i / n), spring + rise * math.sin(math.pi * i / n))
        for i in range(n + 1)
    ]
    ends = [(0.0, foot), (mid - half, foot), *line, (mid + half, foot), (length, foot)]
    for (t0, z0), (t1, z1) in zip(ends, ends[1:], strict=False):
        if t1 - t0 > 1e-6:
            f.face(mat, at(t0, z0, 0), at(t1, z1, 0), at(t1, top, 0), at(t0, top, 0))
            f.face(
                mat, at(t1, z1, thick), at(t0, z0, thick), at(t0, top, thick), at(t1, top, thick)
            )
        if (t0, z0) != (0.0, foot) and (t1, z1) != (length, foot):
            f.face(mat, at(t0, z0, 0), at(t0, z0, thick), at(t1, z1, thick), at(t1, z1, 0))


def build(m, p):
    b = next(q for q in p.d["buildings"] if q["id"] == ID)
    known = looks.table(Path(__file__).parents[1])[ID]
    row, mats = looks.shaped(b, known, 1856), looks.home_mats(b, known)
    home = houses.House(m, row, mats, p.z)
    with m.inferred(looks.guessed(b, known).__contains__):
        home.build(2)
    if home.doorway:
        p.homes.append((ID, *home.doorway))
    f, low, trim = Frame(m, row["at"], row["turn"]), row["low"], mats["trim"]
    base, top = low + home.base, low + TOP
    ground = lambda s, v: p.z(*f.xy(s, v))  # noqa: E731
    p.fronts.append([f.xy(*q) for q in ((19.2, 0.0), (22.9, 0.0), (22.9, 17.6), (19.2, 17.6))])
    # the floor of the porch, and its steps before the door
    foot = min(ground(22.8, 4), ground(22.8, 17.4)) - 0.3
    f.box((19.0, 22.8), (3.9, 17.5), (foot, base - 0.12), mats["base"])
    f.box((19.0, 22.85), (3.85, 17.55), (base - 0.12, base), mats["floor"], bottom=True)
    mid = 10.75
    drop = base - ground(24.0, mid)
    n = max(1, math.ceil(drop / 0.18) - 1)
    for k in range(n):
        s = 22.85 + 0.3 * k
        f.box(
            (s, s + 0.3),
            (mid - 1.2, mid + 1.2),
            (foot, base - drop * (k + 1) / (n + 1)),
            BRICK,
        )
    for v in (mid - 1.55, mid + 1.2):
        f.box((22.85, 22.85 + 0.3 * n), (v, v + 0.35), (foot, base - 0.15), trim)
    # its arches: three to the avenue, one at the east end, and the carriage way in the west
    head = top - 0.42
    cuts = [3.9, 8.6, 12.9, 17.5]
    for a, c in zip(cuts, cuts[1:], strict=False):
        arch(
            f,
            (22.75, a),
            (22.75, c),
            base,
            head,
            (c - a) / 2 - 0.42,
            low + SPRING,
            RISE,
            0.35,
            trim,
        )
        if a != cuts[1]:
            f.box(
                (22.5, 22.62), (a + 0.42, c - 0.42), (base + 0.72, base + 0.82), trim, bottom=True
            )
            k = int((c - a - 0.84) / 0.24)
            for j in range(1, k):
                v = a + 0.42 + (c - a - 0.84) * j / k
                f.box((22.53, 22.59), (v - 0.04, v + 0.04), (base, base + 0.72), trim, top=False)
    arch(f, (22.75, 17.5), (19.3, 17.5), base, head, 1.25, low + SPRING, RISE, 0.35, trim)
    way = min(ground(22.7, 2), ground(17, 2)) - 0.2
    for a, c, d in (
        ((22.75, 0.0), (22.75, 3.9), 1.55),
        ((17.0, 3.9), (17.0, 0.0), 1.55),
        ((17.0, 0.0), (22.75, 0.0), 2.3),
    ):
        arch(f, a, c, way, head, d, low + SPRING - 0.1, RISE, 0.35, trim)
    # posts on pedestals before the piers, the cornice with brackets in pairs, the roof
    for v in (0.3, *cuts):
        v = min(max(v, 0.3), 17.2)
        f.box((22.6, 22.95), (v - 0.36, v + 0.36), (way, base + 0.75), trim)
        for d in (-0.2, 0.2):
            f.box((22.7, 22.86), (v + d - 0.08, v + d + 0.08), (base + 0.75, head), trim)
            f.box(
                (22.75, 23.05),
                (v + d - 0.07, v + d + 0.07),
                (head - 0.25, top - 0.16),
                trim,
                bottom=True,
            )
    for s, v in (((19.0, 23.0), (-0.2, 17.75)), ((16.8, 19.0), (-0.2, 3.95))):
        f.box(s, v, (head, head + 0.24), trim, bottom=True)
    for s, v in (((19.0, 23.2), (-0.4, 17.95)), ((16.6, 19.0), (-0.4, 3.95))):
        f.box(s, v, (head + 0.24, top - 0.02), trim, bottom=True, top=False)
        f.box(s, v, (top - 0.02, top), mats["roof"])
    # the shutters outside each pair of windows of the second floor
    lo, hi, z = 3.85, 17.65, base + (8.6 - home.base) / 2 + 0.9
    face = 19.5 - houses.OVER
    for at in (0.12, 0.2, 0.46, 0.54, 0.8, 0.88):
        v = lo + (hi - lo) * at + (-0.8 if at in (0.12, 0.46, 0.8) else 0.8)
        front = 20.0 - houses.OVER if at in (0.46, 0.54) else face  # the middle stands out
        f.box(
            (front, front + 0.06),
            (v - 0.22, v + 0.22),
            (z - 0.05, z + 2.0),
            mats["shutter"],
            bottom=True,
        )
    # in the cross gable: the shutters of its window, and the hood on brackets over the window below
    # it
    face, mid = 20.0 - houses.OVER, 10.75
    for d in (-1, 1):
        v, z = mid + 0.57 * d, low + 9.07
        f.box(
            (face, face + 0.06), (v - 0.13, v + 0.13), (z, z + 0.85), mats["shutter"], bottom=True
        )
        v = mid + 1.02 * d
        f.box(
            (face, face + 0.32), (v - 0.07, v + 0.07), (low + 7.62, low + 7.95), trim, bottom=True
        )
        f.box((face, face + 0.16), (v - 0.07, v + 0.07), (low + 7.4, low + 7.62), trim, bottom=True)
    f.box((face, face + 0.45), (mid - 1.2, mid + 1.2), (low + 7.95, low + 8.05), trim, bottom=True)
    cap = [
        (mid + 1.12 * math.cos(math.pi * k / 10), low + 8.05 + 0.3 * math.sin(math.pi * k / 10))
        for k in range(11)
    ]
    f.face(trim, *((face + 0.4, v, z) for v, z in cap))
    for (v0, z0), (v1, z1) in zip(cap, cap[1:], strict=False):
        f.face(trim, (face, v0, z0), (face + 0.4, v0, z0), (face + 0.4, v1, z1), (face, v1, z1))
