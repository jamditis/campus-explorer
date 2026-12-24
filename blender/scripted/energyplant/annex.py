"""The Energy Plant's annex of 2018: a white box with a red sheet roof that falls to the west, a
sloped red hood round its other three sides, and a well of machines behind red screens.

Pure and in a frame of its own (s along the south wall, u along the east wall); a part is (label,
[(material key, faces), ...], rods), a face a ring of (s, u, z) that looks out.
"""

import math
from collections import defaultdict

from facade import blocks, metalroof, plates, seams
from facade.lines import Line
from facade.mass import upright

from .fittings import drum, pipe, wedge


def fall(p, s):
    """The height of the sheet roof over a value of s."""
    r, (s0, s1) = p["roof"], p["s"]
    return r["west"] + (r["east"] - r["west"]) * (s - s0) / (s1 - s0)


def leaning(p, s, u, foot, off):
    """A closed box whose top follows the roof at a height `off` over it."""
    (s0, s1), (u0, u1) = s, u
    low = [(s0, u0, foot), (s1, u0, foot), (s1, u1, foot), (s0, u1, foot)]
    high = [(a, b, fall(p, a) + off) for a, b, _ in low]
    walls = [[low[i], low[(i + 1) % 4], high[(i + 1) % 4], high[i]] for i in range(4)]
    return walls, [low[::-1]], [high]


def shell(out, p):
    """The walls and the sheet roof with its seams, gutter and snow guards."""
    (s0, s1), (u0, u1), r = p["s"], p["u"], p["roof"]
    deep = p["blinds"]["deep"]
    walls, low, high = leaning(p, (s0, s1 - deep), (u0, u1), p["foot"], -0.06)
    out["wall"] += walls + low + high
    e = r["eave"]
    walls, low, high = leaning(p, (s0 - e, s1 - 0.1), (u0 + 0.05, u1 - 0.05), 0, 0)
    under = [[(a, b, c - 0.1) for a, b, c in ring] for ring in high]
    sides = [
        [under[0][i], under[0][(i + 1) % 4], high[0][(i + 1) % 4], high[0][i]] for i in range(4)
    ]
    out["red"] += [*high, under[0][::-1], *sides]
    out["seam"] += seams.ribs(high[0], r["seam"], 0.03, 0.04, 0.02)
    z = fall(p, s0 - e)
    out["seam"] += blocks.box(
        (s0 - e - 0.1, s0 - e + 0.02), (u0 + 0.03, u1 - 0.03), (z - 0.13, z - 0.02)
    )
    g = p["guards"]
    n = round((u1 - u0 - 0.8) / g["step"])
    for i in range(n + 1):
        u = u0 + 0.4 + (u1 - u0 - 0.8) * i / n
        z = fall(p, g["s"])
        out["white"] += blocks.box(
            (g["s"] - 0.05, g["s"] + 0.05), (u - 0.06, u + 0.06), (z - 0.03, z + 0.13)
        )


def hood(out, p):
    """The red hood round the south, east and north sides: lip, slope, the flat cap over the wall
    and the inner face down to the roof."""
    h, (s0, s1), (u0, u1) = p["hood"], p["s"], p["u"]
    lip, o, ridge = h["lip"], h["out"], h["ridge"]
    profile = [
        (-0.05, lip - h["fascia"]),
        (o, lip - h["fascia"]),
        (o, lip),
        (0.06, ridge - h["face"]),
        (0.06, ridge),
        (-h["cap"], ridge),
        (-h["cap"], lip - h["fascia"] + 0.1),
    ]
    west = s0 - h["past"]
    rows = [
        [(west, u0 - a, z) for a, z in profile],
        [(s1 + a, u0 - a, z) for a, z in profile],
        [(s1 + a, u1 + a, z) for a, z in profile],
        [(west, u1 + a, z) for a, z in profile],
    ]
    n = len(profile)
    for low, high in zip(rows, rows[1:], strict=False):
        out["red"] += [[low[i], high[i], high[(i + 1) % n], low[(i + 1) % n]] for i in range(n)]
        ring = [low[2], high[2], high[3], low[3]]
        out["seam"] += seams.ribs(ring, h["seam"], 0.03, 0.045, 0.03)
    out["seam"] += [rows[0], rows[-1][::-1]]
    for row in rows[1:3]:
        out["red"] += metalroof.cap(row[2], row[3], 0.09, 0.03)


def blinds(out, p):
    """The face of the east wall, which stands before the grounds of three wide blind arches; the
    hood hides their crowns."""
    b, (u0, u1), top = p["blinds"], p["u"], p["blinds"]["top"]
    e, low = 0.014, p["foot"] - 0.014  # a hair past the walls round the corner
    ring = [(u0 - e, low), (u1 + e, low), (u1 + e, top)]
    for a0, a1 in reversed(b["u"]):
        m, r = (a0 + a1) / 2, (a1 - a0) / 2
        end = math.asin((top - b["spring"]) / r)
        arc = [
            (r * math.cos(end * i / 6), b["spring"] + r * math.sin(end * i / 6)) for i in range(7)
        ]
        ring += [(m + x, z) for x, z in reversed(arc)]
        ring += [(a1, b["sill"]), (a0, b["sill"])]
        ring += [(m - x, z) for x, z in arc]
    ring.append((u0 - e, top))
    out["wall"] += upright(Line((p["s"][1], 0), 90), ring, (0.0, b["deep"] + 0.03))
    c = p["camera"]
    at = [p["s"][1], c["u"], c["z"]]
    arm = [at, [at[0] + 0.3, *at[1:]]]
    pipe(out, {"key": "white", "radius": 0.03, "points": arm}, 6)
    rows = [(0.05, at[2] - 0.24), (0.09, at[2] - 0.16), (0.09, at[2] + 0.06)]
    drum(out, "white", (at[0] + 0.32, at[1]), rows, 10)


def fronts(out, p):
    """The door and the lamps of the south wall, the ribs and joints, the west wall's machines."""
    d, south, east = p["door"], Line((0, 0), 0), Line((p["s"][1], 0), 90)
    (s0, s1), (z0, z1) = d["s"], d["z"]
    for a, b in ((s0 - 0.05, s0 + 0.03), (s1 - 0.03, s1 + 0.05)):
        out["steel"] += blocks.box((a, b), (-0.06, 0.03), (z0 - 0.02, z1 + 0.05))
    out["steel"] += blocks.box((s0 + 0.03, s1 - 0.03), (-0.06, 0.03), (z1 - 0.03, z1 + 0.05))
    out["tan"] += blocks.box((s0 + 0.03, s1 - 0.03), (-0.028, 0.03), (z0, z1 - 0.03))
    out["glass"] += blocks.box(d["light"], (-0.045, 0.02), (z0 + 1.05, z1 - 0.3))
    out["black"] += blocks.box((s0 + 0.1, s0 + 0.16), (-0.11, 0.0), (z0 + 0.95, z0 + 1.15))
    wedge(out, south, p["lamp"]["s"], p["lamp"]["z"], 0.42, 0.34)
    for u, z in p["lamps_east"]:
        wedge(out, east, u, z, 0.3, 0.26)
    q = p["outlet"]
    out["unit"] += blocks.box(
        (q["s"] - 0.1, q["s"] + 0.1), (-0.14, 0.03), (q["z"] - 0.09, q["z"] + 0.09)
    )
    r = p["ribs"]
    for s in r["s"]:
        out["white"] += blocks.box((s - r["wide"] / 2, s + r["wide"] / 2), (-0.09, 0.03), r["z"])
    top = p["hood"]["lip"] - p["hood"]["fascia"] - 0.02
    for s in p["joints_south"]:
        out["joint"] += blocks.box((s - 0.01, s + 0.01), (-0.016, 0.03), (p["foot"] + 0.05, top))
    for u in p["joints_east"]:
        out["joint"] += blocks.box(
            (p["s"][1] - 0.03, p["s"][1] + 0.016), (u - 0.01, u + 0.01), (p["foot"] + 0.05, top)
        )
    c = p["coolers"]
    for u in c["u"]:
        a, b, (z0, z1) = u - c["wide"] / 2, u + c["wide"] / 2, c["z"]
        out["unit"] += blocks.box((-0.12 - c["deep"], -0.12), (a, b), c["z"])
        skin, ends = blocks.turned((0, 0), [(0.36, 0.0), (0.36, 0.03)], 16)
        at = (-0.12 - c["deep"], u - 0.05, (z0 + z1) / 2)
        out["dark"] += [
            [(at[0] + 0.012 - z, at[1] - x, at[2] + y) for x, y, z in ring] for ring in skin + ends
        ]
        for e in (a + 0.12, b - 0.12):
            out["steel"] += blocks.box(
                (-0.1 - c["deep"], 0.03), (e - 0.025, e + 0.025), (z0 - 0.05, z0 + 0.01)
            )
    q = p["louvres"]
    (z0, z1), n = q["z"], q["slots"]
    for u in q["u"]:
        for i in range(n):
            a = u - q["wide"] / 2 + q["wide"] * (i + 0.15) / n
            b = a + q["wide"] * 0.7 / n
            out["dark"] += blocks.box((-0.025, 0.03), (a, b), (z0, z1))
    r, z = p["bollard"]
    for at in p["bollards"]:
        drum(out, "yellow", at, [(r, p["foot"]), (r, z - 0.05), (r - 0.05, z)])


def screens(out, p):
    """The two red screens beside the well, white inside with posts, and their short returns."""
    q = p["screens"]
    (u0, u1), w, e, t = q["u"], q["west"], q["east"], 0.1
    for side, k in ((w, 1), (e, -1)):
        s, z = side["s"], side["z"]
        foot = fall(p, s) - 0.1
        a, b = sorted((s, s + k * t))
        out["red"] += blocks.box((a, b), (u0, u1), (foot, z))
        inner = sorted((s + k * (t - 0.03), s + k * (t + 0.03)))
        out["white"] += blocks.box(inner, (u0 + 0.05, u1 - 0.05), (foot, z - 0.08))
        n = round((u1 - u0) / 1.45)
        for i in range(1, n):
            u = u0 + (u1 - u0) * i / n
            out["steel"] += blocks.box(
                sorted((s + k * t, s + k * (t + 0.09))), (u - 0.04, u + 0.04), (foot, z - 0.12)
            )
        for i in range(1, round((u1 - u0) / 0.45)):  # the standing seams of the outer face
            u = u0 + 0.45 * i
            out["seam"] += blocks.box(
                sorted((s - k * 0.035, s + k * 0.02)), (u - 0.015, u + 0.015), (foot, z - 0.04)
            )
        far = sorted((s + k * 0.02, s + k * q["return"]))
        out["red"] += blocks.box(far, (u1 - 0.08, u1 + 0.02), (foot, z - 0.022))


def machines(out, p):
    """The machines in the well and south of it."""
    t = p["tower"]
    (s0, s1), (u0, u1), (z0, z1) = t["s"], t["u"], t["z"]
    ring = [(s0, u0), (s1, u0), (s1, u1), (s0, u1)]
    out["wall"] += blocks.loop(ring, [(-0.12, z0), (0, z0), (0, z1), (-0.12, z1)])
    out["red"] += blocks.loop(
        ring, [(-0.15, z1 - 0.02), (0.05, z1 - 0.02), (0.05, z1 + 0.06), (-0.15, z1 + 0.06)]
    )
    out["grate"] += blocks.box(
        (s0 + 0.05, s1 - 0.05), (u0 + 0.05, u1 - 0.05), (z0 + 0.1, z0 + 0.16)
    )
    for s in (s0 + 0.1, s1 - 0.1):
        for u in (u0 + 0.1, u1 - 0.1):
            out["steel"] += blocks.box(
                (s - 0.07, s + 0.07), (u - 0.07, u + 0.07), (fall(p, s) - 0.05, z0 + 0.05)
            )
    drum(
        out,
        "silver",
        (s1 - 1.35, u1 - 1.1),
        [(0.55, z0 + 0.14), (0.55, z1 - 0.35), (0.3, z1 - 0.2), (0.3, z1 - 0.05)],
        16,
    )
    drum(out, "tower", (s0 + 1.45, u1 - 1.0), [(0.4, z0 + 0.14), (0.4, z1 - 0.15)], 14)
    for a, b, z in (
        ((s0 + 0.1, u0 + 1.2), (s1 - 0.1, u0 + 1.2), z1 - 0.12),
        ((s0 + 1.0, u0 + 0.1), (s0 + 1.0, u1 - 0.1), z1 - 0.15),
    ):
        out["steel"] += plates.bar(((*a, z), (*b, z)), 0.09, 0.09)
    for b in p["boxes"]:
        (s0, s1), (u0, u1), (z0, z1) = b["s"], b["u"], b["z"]
        section = [
            (s0, z0),
            (s1, z0),
            (s1, z1 - 0.12),
            (s1 - 0.25, z1),
            (s0 + 0.75, z1),
            (s0, z1 - 0.65),
        ]
        low, high = ([(s, u, z) for s, z in section] for u in (u0, u1))
        out["silver"] += [low, high[::-1]]
        out["silver"] += [[low[(i + 1) % 6], low[i], high[i], high[(i + 1) % 6]] for i in range(6)]
        for u in (u0 + 1.25, u1 - 1.25):  # the straps over the top
            out["unit"] += blocks.box(
                (s0 + 0.8, s1 - 0.3), (u - 0.05, u + 0.05), (z1 - 0.02, z1 + 0.025)
            )
        out["white"] += blocks.box(
            (s1 - 0.03, s1 + 0.6), (u0 + 0.35, u1 - 0.6), (z0 + 0.1, z0 + 0.62)
        )
        for s in (s0 + 0.15, s1 - 0.15):
            for u in (u0 + 0.2, u1 - 0.2):
                out["steel"] += blocks.box(
                    (s - 0.05, s + 0.05), (u - 0.05, u + 0.05), (fall(p, s) - 0.05, z0 + 0.03)
                )
    f = p["frames"]
    for u in f["u"]:
        out["steel"] += blocks.box(f["s"], (u - 0.06, u + 0.06), (f["z"] - 0.12, f["z"]))
        for s in (f["s"][0] + 0.2, sum(f["s"]) / 2, f["s"][1] - 0.2):
            out["steel"] += blocks.box(
                (s - 0.045, s + 0.045), (u - 0.045, u + 0.045), (fall(p, s) - 0.05, f["z"] - 0.1)
            )
    for q in p["silencers"]:
        s, z, r, (u0, u1) = q["s"], q["z"], q["radius"], q["u"]
        rows = [
            (u0 - 0.9, 0.3),
            (u0 - 0.35, 0.3),
            (u0, r),
            (u1, r),
            (u1 + 0.4, 0.3),
            (q["to"], 0.3),
        ]
        skin, ends = blocks.turned((0, 0), [(b, a) for a, b in rows], 16)
        lay = [[(s + x, a, z - y) for x, y, a in ring] for ring in skin]
        out["round silver"] += lay
        out["silver"] += [[(s + x, a, z - y) for x, y, a in ring] for ring in ends]
    for k in p["stacks"]:
        (z0, z1), r = k["z"], k["radius"]
        drum(out, "silver", k["at"], [(r, z0 - 0.4), (r, z1 - 0.32)], 16)
        drum(out, "rust", k["at"], [(r + 0.03, z1 - 0.34), (r + 0.03, z1)], 16)
    c = p["curb"]
    (s0, s1), (u0, u1) = c["s"], c["u"]
    out["red"] += blocks.box((s0, s1), (u0, u1), (fall(p, s0) - 0.05, c["z"]))
    out["unit"] += blocks.loop(
        [(s0, u0), (s1, u0), (s1, u1), (s0, u1)],
        [
            (-0.12, c["z"] - 0.05),
            (0.04, c["z"] - 0.05),
            (0.04, c["z"] + 0.03),
            (-0.12, c["z"] + 0.03),
        ],
    )


def parts(p):
    out, north = defaultdict(list), defaultdict(list)
    shell(out, p)
    hood(out, p)
    blinds(out, p)
    fronts(out, p)
    screens(out, p)
    machines(out, p)
    n, (s0, s1), u = p["north_wall"], p["s"], p["u"][1]
    north["wall"] += blocks.box(
        (s0 + 0.02, s1 - 0.02), (u - 0.02, u + n["deep"]), (p["foot"] + 0.02, n["top"])
    )
    return [("", list(out.items()), []), ("_north_wall_UNVERIFIED", list(north.items()), [])]
