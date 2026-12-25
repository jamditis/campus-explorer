"""What stands between the seats and the field and round it: the walk before the seats with its low
wall and what closes the stands below, the net, the foul poles and the scoreboard.

Pure: a part is (label, [(material key, faces), ...], rods); a face is a ring of (s, u, z) that
looks out.
"""

import math

from facade import blocks, mass
from facade.lines import Line

from .shapes import arch, sloped, solid


def walk(p):
    """The raised walk with its low front wall, a step before the side stands, and the walls that
    close the stands at their ends, under the seats."""
    foot = p["foot"]
    out = {"concrete": solid(p["ring"], foot, p["z"]), "wall": []}
    out["wall"] += solid(p["front"]["ring"], foot, p["front"]["top"])
    for b in p["blocks"]:
        top = sloped(b["u"], b["z"]) if "u" in b else b["z"]
        if "along" in b:  # a slope along a line of its own, not along u
            (x, y), (dx, dy) = b["along"]

            def top(s, u, x=x, y=y, dx=dx, dy=dy, b=b):
                v = (s - x) * dx + (u - y) * dy
                return b["z"][0] + (b["z"][1] - b["z"][0]) * v / b["run"]

        out[b.get("of", "wall")] += solid(b["ring"], b.get("foot", foot), top)
    return [("", list(out.items()), [])]


def sheet(p, q, thick):
    """A thin upright sheet between two uprights (s, u, foot, top)."""
    long = math.dist(p[:2], q[:2])
    line = Line(p[:2], math.degrees(math.atan2(q[1] - p[1], q[0] - p[0])))
    ring = [(0.0, p[2]), (long, q[2]), (long, q[3]), (0.0, p[3])]
    return mass.upright(line, ring, (-thick / 2, thick / 2))


def net(p):
    faces, rods = [], []
    for a, b in zip(p["net"], p["net"][1:], strict=False):
        faces += sheet(a, b, 0.012)
        rods.append(("black", 0.012, (*a[:2], a[3]), (*b[:2], b[3])))
    black = []
    for s, u, z0, z1 in p["posts"]:
        skin, ends = blocks.turned((s, u), [(0.09, z0), (0.06, z1)], 8)
        black += [*skin, *ends]
    return [("", [("net", faces), ("black", black)], rods)]


def foul_poles(p):
    """A pale pole with a narrow panel of mesh on the side of the field."""
    out = {"pole": [], "net": []}
    for q in p["poles"]:
        s, u = q["at"]
        dx, dy = q["fair"]
        skin, ends = blocks.turned((s, u), [(0.06, q["z"][0]), (0.05, q["z"][1])], 8)
        out["pole"] += [*skin, *ends]
        far = (s + dx * p["wide"], u + dy * p["wide"])
        out["net"] += sheet((s, u, *p["panel"]), (*far, *p["panel"]), 0.02)
        for z in p["panel"]:
            out["pole"] += sheet((s, u, z - 0.03, z + 0.03), (*far, z - 0.03, z + 0.03), 0.06)
    return [("", list(out.items()), [])]


def board(p):
    """The scoreboard: a blue board with a curved top on two dark posts. The words on it are not
    drawn; plain fields stand for them. The face lies at u = 0 and looks to the field."""
    face, (a0, a1), (z0, z1), d = Line((0.0, 0.0), 0.0), p["a"], p["z"], p["deep"]
    crown = arch(p["crown"]["a"], z1, p["crown"]["top"], 8)
    ring = [(a0, z0), (a1, z0), (a1, z1), *crown, (a0, z1)]
    out = {"board": mass.upright(face, ring, (0.0, d))}
    for f in p["fields"]:
        (b0, b1), (y0, y1) = f["a"], f["z"]
        ring = [(b0, y0), (b1, y0), (b1, y1), (b0, y1)]
        out.setdefault(f["of"], []).extend(mass.upright(face, ring, (-0.02, 0.02)))
    q = p["posts"]
    out["black"] = []
    for a in q["a"]:
        h = q["wide"] / 2
        out["black"] += blocks.box((a - h, a + h), (d - 0.02, d + 2 * h), (q["foot"], z1 - 0.2))
    return [("", list(out.items()), [])]


def tables(p):
    """Round picnic tables with the seats as a ring round them, each at a place (s, u, z)."""
    red = []
    for s, u, z in p["at"]:
        for r, low, high in ((0.62, 0.71, 0.76), (0.05, -0.05, 0.71)):
            skin, ends = blocks.turned((s, u), [(r, z + low), (r, z + high)], 12 if r > 0.1 else 6)
            red += [*skin, *ends]
        n, (r0, r1) = 12, p["seat"]
        for k in range(n):
            a, b = (2 * math.pi * (k + i) / n for i in (0, 1))
            ends = ((r0, a), (r1, a), (r1, b), (r0, b))
            ring = [(s + r * math.cos(t), u + r * math.sin(t)) for r, t in ends]
            piece = solid(ring, z + 0.42, z + 0.46)
            red += [piece[0], piece[1], piece[3], piece[5]]  # below, above, outside, inside
        for k in range(4):
            t = math.pi / 4 + k * math.pi / 2
            c, d = math.cos(t), math.sin(t)
            for r in (0.35, (r0 + r1) / 2):
                x, y = s + r * c, u + r * d
                top = z + (0.71 if r < 0.5 else 0.42)
                red += blocks.box((x - 0.03, x + 0.03), (y - 0.03, y + 0.03), (z - 0.05, top))
    return [("", [("table", red)], [])]
