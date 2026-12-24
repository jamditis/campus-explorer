"""The gallery on the west side of Calcia Hall: a lean-to roof, half of it glass, over a brick wall
with high openings, its dark red gable with the canopy before it, and the painted wall round the
patio. Pure: a part is (label, [(material key, faces), ...], rods); a face is a ring of (s, u, z)
that looks out.
"""

import math
from itertools import pairwise

import geom
from facade import blocks, plates
from facade.carved import Side, shell

from .louvres import merged


def pull(wall, s, ring):
    """A closed solid whose cross-section `ring`, [(u, z), ...], runs along the hall between two
    values of s. `wall` is any u inside of it."""
    line = Side(wall, 180).line
    ring = [(u - wall, z) for u, z in ring]
    turn = sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(ring, [*ring[1:], ring[0]], strict=True))
    return blocks.strip([line.at(-s[1]), line.at(-s[0])], ring if turn > 0 else ring[::-1])


def level(r, u, up=0.0):
    """The height of the lean-to roof over the place u, `up` metres over its face."""
    return r["z"] - r["fall"] * (u - r["wall"]) + up


def slab(r, s, u, low, high):
    """A sheet that lies on the roof's slope between two heights over its face."""
    return pull(
        r["wall"],
        s,
        [
            (u[0], level(r, u[0], low)),
            (u[1], level(r, u[1], low)),
            (u[1], level(r, u[1], high)),
            (u[0], level(r, u[0], high)),
        ],
    )


def spread(a0, a1, step):
    """Places at about `step` from each other between two ends, both ends too."""
    n = max(1, round((a1 - a0) / step))
    return [a0 + (a1 - a0) * k / n for k in range(n + 1)]


def roof(r):
    out = {
        "pink": slab(r, r["s"], (r["wall"], r["eave"]), -r["thick"], 0.0),
        "glass": [],
        "white": [],
        "pale": [],
    }
    b, p = r["bar"], r["pane"]
    half = b["wide"] / 2
    for g in r["glass"]:
        (s0, s1), u0, u1 = g["s"], r["wall"] + 0.02, g["u"]
        out["glass"] += slab(r, (s0 + 0.02, s1 - 0.02), (u0 + 0.02, u1 - 0.02), -0.01, p)
        ribs = spread(s0 + half, s1 - half, b["along"])
        for s in ribs:
            out["pale"] += slab(r, (s - half, s + half), (u0, u1), -0.01, p + b["high"])
        for u in spread(u0 + half, u1 - half, b["across"])[1:]:
            for s, t in pairwise(ribs):
                out["pale"] += slab(
                    r, (s + half, t - half), (u - half, u + half), -0.01, p + b["high"]
                )
    s0, v = r["s"][0], r["verge"]
    out["red"] = slab(r, (s0 - v["wide"], s0), (r["wall"], r["eave"]), -v["high"], -0.05)
    out["white"] += slab(r, (s0 - v["wide"], s0 + 0.08), (r["wall"], r["eave"]), -0.05, 0.02)
    out["white"] += slab(
        r, (s0 - v["wide"], r["s"][1]), (r["eave"], r["eave"] + 0.03), -v["high"] / 2, 0.02
    )
    return out


def gable(r, v):
    """The red wall between the canopy and the roof, with a low window."""
    (u0, u1), z, (w0, w1), (h0, h1) = v["u"], v["z"], v["window"]["u"], v["window"]["z"]
    s, b = (v["face"], v["face"] + v["thick"]), v["window"]["bar"]

    def top(u):
        return level(r, u, -r["thick"])

    out = {
        "red": [],
        "glass": pull(r["wall"], (s[0] + 0.05, s[1]), [(w0, h0), (w1, h0), (w1, h1), (w0, h1)]),
    }
    for a, b0, b1 in (
        ((u0, w0), z, None),
        ((w1, u1), z, None),
        ((w0, w1), z, h0),
        ((w0, w1), h1, None),
    ):
        ring = [(a[0], b0), (a[1], b0), (a[1], b1 or top(a[1])), (a[0], b1 or top(a[0]))]
        out["red"] += pull(r["wall"], s, ring)
    edge = [
        ((w0 - b, w0), (h0 - b, h1 + b)),
        ((w1, w1 + b), (h0 - b, h1 + b)),
        ((w0, w1), (h0 - b, h0)),
        ((w0, w1), (h1, h1 + b)),
    ]
    for u, h in edge:
        out["red"] += blocks.box((s[0] - 0.02, s[0]), u, h)
    return out


def canopy(v):
    """A flat red roof that falls away from the gable, on one pale post."""
    (s0, s1), (z0, z1), (u0, u1), t, e = v["s"], v["z"], v["u"], v["thick"], v["edge"]
    line, p = Side(s0, 270).line, v["post"]
    path = [line.at(-u1), line.at(-u0)]

    def on(x, z):
        return -x, z0 + (z1 - z0) * x / (s1 - s0) + z

    def rod(x0, x1, low, high):
        return blocks.strip(path, [on(x0, low), on(x0, high), on(x1, high), on(x1, low)])

    skin, ends = blocks.turned(
        p["at"], [(p["radius"], p["foot"]), (p["radius"], z0 - t + 0.05)], 12
    )
    return {
        "pink": rod(0.05, s1 - s0, -t, 0),
        "dark": rod(0, 0.05, -e, 0.01),
        "round grey": skin,
        "grey": ends,
    }


def west(plan, r):
    """The brick wall with its three high openings, and what closes the south end by the gable."""
    v, w = plan["west"], plan["south"]
    side, (s0, s1), z = Side(v["face"], 180), v["s"], (v["split"], v["top"])
    boxes = [side.box((s0, s1), (0, v["thick"]), z, "orange")]
    for a in v["openings"]:
        boxes.append(side.box(a, (0, v["deep"]), v["z"], None))
        boxes.append(side.box(a, (v["deep"], v["deep"] + 0.1), v["z"], "glass"))
    south, (u0, u1) = Side(w["face"], 270), w["u"]
    boxes.append(south.box((u0, u1), (0, v["thick"]), (v["split"], w["top"]), "orange"))
    boxes.append(
        south.box(
            (u0, u1 - v["thick"]), (v["thick"], v["thick"] + 0.1), (v["split"], v["top"]), "dark"
        )
    )
    boxes.append(south.box((u1 - v["thick"], u1), (0, 0.25), (w["top"], v["top"]), None))
    out = shell(boxes)
    p, f = w["post"], w["face"]
    ends = level(r, u0, -r["thick"]), level(r, u1, -r["thick"])
    out["red"] = blocks.box((f, f + p), (u0, u0 + p), (w["top"], ends[0] - 0.08))
    out["red"] += blocks.box((f, f + p), (u1 - p, u1), (w["top"], ends[1] + 0.02))
    out["red"] += blocks.box((f + 0.02, f + p - 0.02), (u0 + p, u1 - p), (w["beam"], w["beam"] + p))
    return out


def hidden(plan):
    """What nobody has seen: the wall's foot, its door, and the front under the canopy."""
    v, d, w = plan["west"], plan["door"], plan["south"]
    side, z = Side(v["face"], 180), (v["foot"], v["split"])
    boxes = [side.box(v["s"], (0, v["thick"]), z, "orange")]
    boxes.append(Side(w["face"], 270).box(w["u"], (0, v["thick"]), z, "orange"))
    low = d["z"][0]
    c = sum(d["at"]) / 2
    boxes += [
        side.box(d["at"], (0, 0.08), d["z"], None),
        side.box(d["at"], (0.08, 0.2), d["z"], "frame"),
    ]
    for a in ((d["at"][0] + 0.05, c - 0.01), (c + 0.01, d["at"][1] - 0.05)):
        boxes.append(side.box(a, (0.08, 0.1), (low, d["z"][1] - 0.05), None))
        boxes.append(side.box(a, (0.1, 0.2), (low, d["z"][1] - 0.05), "door"))
    boxes.append(side.box(d["at"], (0, 0.2), (low - 0.06, low), "sill"))
    return [
        ("_west_wall_foot_UNVERIFIED", list(shell(boxes).items()), []),
        ("_front_under_canopy_UNVERIFIED", list(front(plan["front"], v["foot"]).items()), []),
    ]


def front(v, foot):
    """Dark glass in a frame under a red panel."""
    side, a, (z0, z1), e, d = Side(v["face"], 270), v["u"], v["z"], v["edge"], v["deep"]
    boxes = [
        side.box(a, (0, 0.25), (foot, z0), "sill"),
        side.box(a, (0, 0.25), (z0, v["head"]), "frame"),
        side.box(a, (0, 0.25), (v["head"], z1), "red"),
    ]
    step = (a[1] - a[0] - e) / v["lights"]
    for k in range(v["lights"]):
        x = a[0] + e + k * step, a[0] + (k + 1) * step
        for z in ((z0 + e, v["bar"] - e / 2), (v["bar"] + e / 2, v["head"] - e)):
            boxes.append(side.box(x, (0, d), z, None))
            boxes.append(side.box(x, (d, 0.25), z, "glass"))
    return shell(boxes)


def yard_wall(v):
    """The last piece of the patio's brick wall, up to the canopy."""
    cap = (v["s"][0] - 0.03, v["s"][1]), (v["u"][0] - 0.03, v["u"][1] + 0.03)
    return {"orange": blocks.box(v["s"], v["u"], (v["foot"], v["top"] - v["cap"])),
            "pale_coping": blocks.box(*cap, (v["top"] - v["cap"], v["top"]))}  # fmt: skip


def inner_face(v, frame):
    """The places along the patio wall's inner face, in the hall's own frame, from its south end.
    The ground's builder draws that wall in even straight pieces of at most `pitch`: so does this,
    and the painting starts `from` metres along it."""
    line = geom.expand(v["path"])
    count = math.ceil(geom.length(line) / v["pitch"])
    middle = [walk(line, geom.length(line) * k / count) for k in range(count + 1)]
    points = geom.offset(middle, -(v["inside"] + v["proud"]))  # the patio lies on its right
    first = next(k for k in range(count) if geom.length(points[: k + 2]) > v["from"])
    points = [walk(points, v["from"]), *points[first + 1 :]]
    (ox, oy), (dx, dy) = frame["origin"], frame["toward"]
    n = math.hypot(dx, dy)
    return [
        (((x - ox) * dx + (y - oy) * dy) / n, (-(x - ox) * dy + (y - oy) * dx) / n)
        for x, y in points
    ]


def walk(line, a):
    """The place `a` metres along a polyline."""
    for p, q in pairwise(line):
        d = math.dist(p, q)
        if a <= d + 1e-9:
            return p[0] + (q[0] - p[0]) * a / d, p[1] + (q[1] - p[1]) * a / d
        a -= d
    return line[-1]


def mural(v, frame):
    """The painting as thin sheets on the wall, whose edges run on in smooth lines."""
    points = inner_face(v, frame)
    along = [0.0]
    for p, q in pairwise(points):
        along.append(along[-1] + math.dist(p, q))
    (z0, z1), long = v["z"], along[-1]

    def height(row, a):
        x = a / long * (len(row) - 1)
        k = min(int(x), len(row) - 2)
        t = (1 - math.cos(math.pi * (x - k))) / 2
        return z0 + (z1 - z0) * (row[k] + (row[k + 1] - row[k]) * t)

    stops = sorted(
        {*along, *(long * k / round(long / v["facet"]) for k in range(1, round(long / v["facet"])))}
    )

    def place(a, z, back):
        k = max(i for i in range(len(points) - 1) if along[i] <= a + 1e-9)
        t = (a - along[k]) / (along[k + 1] - along[k])
        p, q = points[k], points[k + 1]
        n = math.dist(p, q)
        e = (v["proud"] + 0.01) * back
        w = (q[0] - p[0]) / n, (q[1] - p[1]) / n
        return (
            p[0] + t * (q[0] - p[0]) + e * w[1] * LEFT,
            p[1] + t * (q[1] - p[1]) - e * w[0] * LEFT,
            z,
        )

    out, low = {}, lambda _: z0
    for key, row in v["bands"]:
        high = lambda a, row=row: height(row, a)  # noqa: E731
        strips = [(a, b, [[(low(a), low(b)), (high(a), high(b))]]) for a, b in pairwise(stops)]
        made = plates.plate(strips, place)
        out[key] = [ring for faces in made.values() for ring in faces]
        low = high
    return out


LEFT = -1  # the wall lies on the left of its path from the south end


def parts(plan):
    """[(label, [(material key, faces), ...], rods), ...]"""
    r = plan["roof"]
    seen = [
        ("_roof", merged(roof(r), gable(r, plan["gable"]))),
        ("_canopy", canopy(plan["canopy"])),
        ("_west_wall", west(plan, r)),
        ("_yard_wall", yard_wall(plan["yard_wall"])),
        ("_mural_UNVERIFIED", mural(plan["mural"], plan["frame"])),
    ]
    return [*((label, list(made.items()), []) for label, made in seen), *hidden(plan)]
