"""The island platform: its slab between the two tracks with the yellow strips let in, what it
stands on, the ramp at its south end and the rails there and at the north end. Pure; faces are
rings of (s, u, z) that look out."""

import math
from itertools import pairwise

from facade import blocks

from .gallery import level, turned_out


def _stations(plan):
    """All places along the platform where an edge or its height bends."""
    lines = plan["east"], plan["west"], plan["top"]
    return sorted({p[0] for line in lines for p in line})


def slab(plan):
    """One closed body whose top is concrete with a yellow strip along either edge."""
    lip, strip, thick = plan["lip"], plan["strip"], plan["thick"]
    rows = []
    for s in _stations(plan):
        e, w, z = (level(plan[k], s) for k in ("east", "west", "top"))
        across = [e, e + lip, e + lip + strip, w - lip - strip, w - lip, w]
        rows.append([*((s, u, z) for u in across), (s, w, z - thick), (s, e, z - thick)])
    out = {"concrete": [rows[0], rows[-1][::-1]], "tactile": []}
    for a, b in pairwise(rows):
        for k in range(8):
            what = "tactile" if k in (1, 3) else "concrete"
            out[what].append([a[k], b[k], b[(k + 1) % 8], a[(k + 1) % 8]])
    return out


def skirt(plan):
    """The dark mesh under the slab, set back from its edges, as one body down into the ballast."""
    rows, back = [], plan["skirt"]["back"]
    for s in _stations(plan):
        e, w, z = (level(plan[k], s) for k in ("east", "west", "top"))
        high, low = z - plan["thick"], z - plan["skirt"]["deep"]
        s = min(max(s, plan["top"][0][0] + 0.3), plan["top"][-1][0] - 0.3)
        rows.append(
            [(s, e + back, high), (s, w - back, high), (s, w - back, low), (s, e + back, low)]
        )
    faces = [rows[0], rows[-1][::-1]]
    faces += [[a[k], b[k], b[k - 3], a[k - 3]] for a, b in pairwise(rows) for k in range(4)]
    return {"skirt": turned_out(faces)}


def piers(plan):
    """The concrete piers one sees between the panels of the mesh under both edges."""
    n, out = plan["piers"], []
    s = plan["top"][0][0] + 0.6
    while s < plan["top"][-1][0] - 0.6:
        z = level(plan["top"], s) - plan["thick"]
        for edge, sign in (("east", 1), ("west", -1)):
            u = level(plan[edge], s) + sign * plan["skirt"]["back"]
            across = sorted((u - sign * 0.12, u + sign * 0.1))
            out += blocks.box((s - n["wide"] / 2, s + n["wide"] / 2), across, (z - n["deep"], z))
        s += n["step"]
    return {"concrete": out}


def ramp(plan):
    """The way down from the south end: its slab with a side wall to the ground."""
    n = plan["ramp"]
    (s1, z1), (s0, z0) = n["head"], n["foot"]
    u0, u1 = n["u"]
    ring = [(s0, z0), (s1, z1), (s1, n["low"]), (s0, n["low"])]
    rows = [[(s, u, z) for s, z in ring] for u in (u0, u1)]
    faces = [[rows[0][k], rows[1][k], rows[1][k - 3], rows[0][k - 3]] for k in range(4)]
    return {"concrete": turned_out([*faces, rows[0], rows[1][::-1]])}


def rails(plan):
    """Pipe rails with two bars along the lines of points `rails`, a post at least every `step`."""
    n, bars = plan["rail"], []
    for line in plan["rails"]:
        points = [(s, u, z) for s, u, z in line]
        for p, q in pairwise(points):
            count = max(1, math.ceil(math.dist(p, q) / n["step"]))
            for k in range(count + 1):
                x = [a + (b - a) * k / count for a, b in zip(p, q, strict=True)]
                if k or p is points[0]:
                    bars.append(
                        ("bar", n["post"], (*x[:2], x[2] - 0.05), (*x[:2], x[2] + n["high"]))
                    )
            for h in (n["high"], n["middle"]):
                bars.append(("bar", n["radius"], (*p[:2], p[2] + h), (*q[:2], q[2] + h)))
    return bars


def furniture(plan):
    """Benches of black slats, bins of black bars, and the box with the bridge plate."""
    out = {"black": [], "dark": [], "yellow": []}
    for s, u, way in plan["benches"]:
        z, n = level(plan["top"], s), plan["bench"]
        half = n["long"] / 2
        for y, h in n["seat"]:  # y: how far before the back; each slat lies along the platform
            v = u + way * y
            out["black"] += blocks.box(
                (s - half, s + half), (v - 0.03, v + 0.03), (z + h - 0.012, z + h + 0.012)
            )
        for y, h in n["back"]:
            v = u + way * y
            out["black"] += blocks.box(
                (s - half, s + half), (v - 0.012, v + 0.012), (z + h - 0.03, z + h + 0.03)
            )
        for x in (-half + 0.08, 0.0, half - 0.08):
            a, b = sorted((u + way * 0.03, u + way * 0.5))
            out["black"] += blocks.box((s + x - 0.025, s + x + 0.025), (a, b), (z + 0.36, z + 0.4))
            for y in (0.06, 0.45):
                v = u + way * y
                out["black"] += blocks.box(
                    (s + x - 0.025, s + x + 0.025), (v - 0.025, v + 0.025), (z, z + 0.36)
                )
    for s, u in plan["bins"]:
        z, r = level(plan["top"], s), plan["bin"]
        skin, ends = blocks.turned(
            (s, u),
            [
                (r["foot"], z),
                (r["foot"], z + r["high"] - 0.12),
                (r["lip"], z + r["high"]),
                (r["lip"] - 0.05, z + r["high"]),
                (r["lip"] - 0.1, z + r["high"] - 0.1),
            ],
            12,
        )
        out["black"] += [*skin, ends[0]]
        out["dark"].append(ends[1])
    for s, u in plan["plate_boxes"]:
        z = level(plan["top"], s)
        out["dark"] += blocks.box((s - 0.45, s + 0.45), (u - 0.3, u + 0.3), (z, z + 0.85))
        out["yellow"] += blocks.box(
            (s - 0.48, s + 0.48), (u - 0.33, u + 0.33), (z + 0.85, z + 0.93)
        )
    return out


def parts(plan):
    ground = {}
    for faces in (slab(plan), skirt(plan), piers(plan), ramp(plan)):
        for what, rings in faces.items():
            ground.setdefault(what, []).extend(rings)
    return [
        ("", list(ground.items()), rails(plan)),
        ("_furniture", [(k, v) for k, v in furniture(plan).items() if v], []),
    ]
