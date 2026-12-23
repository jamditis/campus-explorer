"""The portal of Russ Hall: a carved arch with a fan light over a double door, between two turned
columns that carry a cornice with the hall's name. Pure; the numbers are in bay.json.
"""

import math

from facade import blocks, lowroof, patchwork
from facade.masonry import block
from facade.patchwork import Piece, arc, around, box

from . import carving, inscription

PARTS = 24  # pieces in the half circle of the arch


def _horseshoe(p, r0, r1):
    """The band of the arch between two radii with the legs under it, down to the sill."""
    z, foot = p["arch"]["centre"], p["foot"]
    outer, inner = (arc((0, z), r, 0, 180, PARTS) for r in (r1, r0))
    return [(r0, foot), (r1, foot), *outer, (-r1, foot), (-r0, foot), *inner[::-1]]


def _splay(p):
    """The slanting ground of the carved band, a closed wedge along the arch and its legs: it faces
    a little towards the middle of the door. Gives rings of (a, d, z)."""
    a, foot = p["arch"], p["foot"]
    (r0, r1), z, (d0, d1), back = a["rings"][1], a["centre"], a["slant"], a["depths"][1] + 0.03
    r0, r1 = r0 - 0.003, r1 + 0.003  # into what lies beside it
    turns = [math.pi * k / PARTS for k in range(PARTS + 1)]
    ways = [(1, 0, foot), *((math.cos(t), math.sin(t), z) for t in turns), (-1, 0, foot)]
    rows = [
        [(r * x, d, low + r * y) for r, d in ((r0, d0), (r1, d1), (r1, back), (r0, back))]
        for x, y, low in ways
    ]
    return [ring[::-1] for ring in lowroof.tube(rows)]


def _lunette(z, base, r, parts=PARTS):
    ring = arc((0, z), r, 0, 180, parts)
    return ring if base >= z else [(-r, base), (r, base), *ring]


def _sector(z, r0, r1, t0, t1, bar, parts):
    """The light between two spokes `bar` wide and two radii."""
    a, b = (math.degrees(math.asin(bar / 2 / r)) for r in (r0, r1))
    return [*arc((0, z), r1, t0 + b, t1 - b, parts), *arc((0, z), r0, t1 - a, t0 + a, parts)]


def _fan(p):
    """The fan light's outline, its lights, and the round bars in its outer row."""
    f, z, n = p["fan"], p["arch"]["centre"], p["fan"]["rays"]
    turn = 180 / n
    lights = [_lunette(z + 0.012, z + 1, f["hub"], 8)]
    for k in range(n):
        t = k * turn, (k + 1) * turn
        lights.append(_sector(z, *f["short"], *t, 0.022, 1))
        lights.append(_sector(z, *f["long"], *t, 0.04, 2))
        lights.append(_sector(z, *f["rim"], *t, 0.03, 2))
    for ring in lights:  # nothing under the bar on which the fan stands
        ring[:] = [(x, max(y, z + 0.012)) for x, y in ring]
    r0, r1 = f["rim"]
    small, circles = (r1 - r0) / 2, []
    for k in range(n):
        for e in (-1, 1):
            t = math.radians((k + 0.5) * turn + e * math.degrees(small / (r0 + small)) * 1.04)
            circles.append(((r0 + small) * math.cos(t), z + (r0 + small) * math.sin(t)))
    return lights, [(c, small) for c in circles]


def _door(p):
    """The double door and its frame: pieces on the wall."""
    d, foot = p["door"], p["foot"]
    half, top, deep = d["half"], d["head"], d["deep"]
    lights, leaves = [], []
    for e in (-1, 1):
        leaves.append(box(*sorted((e * d["leaf"][0], e * d["leaf"][1])), foot + 0.01, top - 0.06))
        lights.append(box(*sorted((e * d["glass"][0], e * d["glass"][1])), *d["glass_z"]))
    strips = [box(*sorted(e * a for a in d["strip"]), foot + 0.05, top - 0.1) for e in (-1, 1)]
    whole = box(-half, half, foot, top)
    out = [Piece(r, deep, "frame") for r in around(whole, leaves + strips)]
    for leaf, light in zip(leaves, lights, strict=True):
        out += [Piece(r, deep + 0.02, "frame") for r in around(leaf, [light])]
        out.append(Piece(light, deep + 0.05, "glass"))
    return out + [Piece(r, deep - 0.012, "unit") for r in strips]


def _spandrels(p):
    """The four sunk panels beside the arch and the two discs of the year."""
    s, z0 = p["spandrels"], p["arch"]["centre"]
    (rx, rz), R, r = p["roundels"]["at"], s["arch"], s["disc"]
    top, side = s["top"], s["side"]

    def cross(u, v):
        """Where the arch's outer line and the disc's meet the given edges."""
        return math.sqrt(max(u * u - v * v, 0.0))

    x0, x1 = cross(R, top - z0), rx - cross(r, top - rz)
    a0, a1 = math.degrees(math.acos(x0 / R)), None
    points = arc((0, z0), R, a0, a0 - 30, 60)
    a1 = next(k for k, q in enumerate(points) if math.dist(q, (rx, rz)) < r)
    q = points[a1]
    b0, b1 = (math.degrees(math.atan2(v[1] - rz, v[0] - rx)) for v in (q, (x1, top)))
    upper = [
        *arc((0, z0), R, a0, a0 - 30 * a1 / 60, 4),
        *arc((rx, rz), r, b0 % 360, b1 % 360, 4)[1:],
    ]
    low = arc((0, z0), R, 5, a0 - 30 * a1 / 60, 120)
    k = next(k for k, v in enumerate(low) if v[0] < side)
    m = next(k for k, v in enumerate(low) if math.dist(v, (rx, rz)) < r)
    c0 = math.degrees(math.atan2(low[m][1] - rz, low[m][0] - rx)) % 360
    end = (side, rz - cross(r, side - rx))
    c1 = math.degrees(math.atan2(end[1] - rz, end[0] - rx)) % 360
    t0, t1 = (math.degrees(math.atan2(low[i][1] - z0, low[i][0])) for i in (k, m))
    lower = [*arc((0, z0), R, t0, t1, 3), *arc((rx, rz), r, c0, c1, 4)[1:]]
    out = []
    for ring in (upper, lower):
        ring = ring if patchwork.area(ring) > 0 else ring[::-1]
        out += [ring, [(-x, y) for x, y in reversed(ring)]]
    return out, [arc((e * rx, rz), p["roundels"]["radius"], 0, 360, 24)[:-1] for e in (1, -1)]


def body(p, line):
    """The portal's face with the arch, the fan light and the door in one skin, closed behind."""
    a, f = p["arch"], p["face"]
    lights, circles = _fan(p)
    panels, discs = _spandrels(p)
    bottom, side, top = p["below"], p["pier"]["a"][0], p["frieze"]["z"][0]
    whole = _horseshoe(p, 0.0, a["band"][1])
    whole = [q for i, q in enumerate(whole[1 : PARTS + 4])]
    face = [(-side, bottom), (side, bottom), (side, top), (-side, top)]
    out = [Piece(r, -f, "carving") for r in around(face, [whole, *panels, *discs])]
    out += [Piece(r, -f + 0.02, "carving") for r in panels]
    out += [Piece(r, -f + 0.025, "carving") for r in discs]
    for (r0, r1), d in zip(a["rings"], a["depths"], strict=True):
        out.append(Piece(_horseshoe(p, r0, r1), d, "carving"))
    inner, head = a["rings"][-1][0], p["door"]["head"]
    fan = _lunette(a["centre"], head, inner)
    out += [Piece(q, p["fan"]["deep"], "carving") for q in around(fan, lights)]
    out += [Piece(q, p["fan"]["deep"] + 0.02, "glass") for q in lights]
    out += _door(p)
    (s0, s1), frieze = p["pier"]["a"], p["frieze"]
    past = p["cornice"]["inner"] + 0.02
    out += [Piece(box(-past, past, *frieze["z"]), -frieze["out"], "carving")]
    for e in (-1, 1):
        ends = [
            sorted((e * u, e * v))
            for u, v in ((s0, s0 + 0.07), (s0 + 0.07, s1 - 0.07), (s1 - 0.07, s1))
        ]
        for (x0, x1), d in zip(ends, (0.02, 0.0, 0.02), strict=True):
            out.append(Piece(box(x0, x1, bottom, frieze["z"][0]), d - p["pier"]["out"], "carving"))
        x0, x1 = sorted((e * (p["cornice"]["inner"] + 0.02), e * s1))  # behind the cornice's break
        out.append(Piece(box(x0, x1, *frieze["z"]), -p["pier"]["out"], "carving"))
    made = list(patchwork.skin(line, out, p["thick"], "carving").items())
    rings = []
    for centre, r in circles:  # the thin round bars before the glass
        t = p["fan"]["deep"] + 0.004
        shape = _hoop(centre, r, r - 0.014)
        rings += carving.laid([shape], carving.on(line, -t - 0.02))
    low = head - 0.014  # over the door's frame, whose top lies at the head
    bar = [(-p["fan"]["deep"] - 0.03, low), (-0.235, low), (-0.235, head + 0.05),
           (-0.25, head + 0.07),
           (-0.25, a["centre"] - 0.03), (-0.27, a["centre"] - 0.004),
           (-p["fan"]["deep"] - 0.03, a["centre"] - 0.004)]  # fmt: skip
    half = inner - 0.002
    rings += blocks.strip([line.at(-half), line.at(half)], bar)
    rings += [[(*line.at(x, d), h) for x, d, h in ring] for ring in _splay(p)]
    return [*made, ("carving", rings)]


def _hoop(centre, r1, r0, parts=12):
    """A thin round bar bent to a ring, with a ridge."""
    out, top, inn = (arc(centre, r, 0, 360, parts)[:-1] for r in (r1, (r0 + r1) / 2, r0))
    rows = [[(*p, -0.01), (*q, 0.018), (*r, -0.01)] for p, q, r in zip(out, top, inn, strict=True)]
    return [
        [a[k], b[k], b[(k + 1) % 3], a[(k + 1) % 3]]
        for a, b in zip(rows, [*rows[1:], rows[0]], strict=True)
        for k in range(3)
    ]


def _way(p, line, e=0.0):
    """The line that the cornice follows: it breaks forward over the columns."""
    (_, s1), s0, near, far = (
        p["pier"]["a"],
        p["cornice"]["inner"],
        p["frieze"]["out"],
        p["cornice"]["front"],
    )
    half = [(-s1, -0.1), (-s1, far), (-s0, far), (-s0, near)]
    return [line.at(a, -o) for a, o in [*half, *((-a, o) for a, o in reversed(half))]]


def entablature(p, line):
    """What lies over the columns: architrave, blocks, a row of small teeth and the cornice."""
    way, c = _way(p, line), p["cornice"]
    white = blocks.strip(way, [tuple(q) for q in c["architrave"]])
    white += blocks.strip(way, [tuple(q) for q in c["profile"]])
    (_, s1), (z0, z1) = p["pier"]["a"], c["blocks"]
    s0, far = c["inner"], c["front"]
    for e in (-1, 1):
        a = sorted((e * (s0 + 0.02), e * (s1 - 0.02)))
        white += block(
            line,
            a,
            (-far + 0.02, -0.05),
            (c["architrave"][0][1] + 0.016, c["architrave"][0][1] + 0.1),
        )
        white += block(line, a, (-far + 0.02, -0.05), (z1 + 0.02, c["profile"][-1][1] - 0.02))
        t0, t1 = sorted((e * c["tab"][0], e * c["tab"][1]))
        white += block(line, (t0, t1), (-far - 0.012, -0.05), (z0, z1 + 0.03))
        middle = (t0 + t1) / 2
        sheet = carving.on(line, far + 0.012)
        for k in range(3):
            z = z0 + 0.04 + k * 0.075
            white += carving.laid(
                [carving.leaf((middle, z), (middle, z + 0.07), 0.08, 0.012)], sheet
            )
    t = c["teeth"]
    corners = {(2, 1), (3, 0), (3, 1), (4, 0)}  # two sides' teeth would stand in one another
    for i, (p0, p1) in enumerate(zip(way, way[1:], strict=False)):
        run, long = blocks.side([p0, p1], 0)
        n = round((long - t["wide"]) / t["pitch"])
        for k in range(n + 1):
            a = t["wide"] / 2 + k * (long - t["wide"]) / n
            if (i, k / n) not in corners and run.at(a)[1] - line.at(0)[1] > 0.0:
                white += block(
                    run, (a - t["wide"] / 2, a + t["wide"] / 2), (-t["out"], -0.02), t["z"]
                )
    return white


def columns(p, line):
    """The two turned shafts on their feet, with their capitals and those of the piers behind."""
    c = p["columns"]
    skin, flat, relief = [], [], []
    x0, x1 = c["plinth"]["a"]
    for e in (-1, 1):
        a = e * c["at"]
        made, lids = carving.lathe(line.at(a, -c["out"]), c["profile"])
        skin, flat = skin + made, flat + lids
        foot = sorted((e * x0, e * x1))
        flat += block(line, foot, (-c["plinth"]["out"], -0.01), c["plinth"]["z"])
        h = c["abacus"]
        flat += block(line, (a - h["half"], a + h["half"]), (-c["out"] - h["half"], -0.05), h["z"])
        z = h["z"][0] - 0.055
        front = carving.on(line, c["out"] + 0.13)
        shapes = [
            carving.scroll((a + k * 0.1, z), 0.05, 90 + k * 40, -1.1 * k, 0.034, 0.03)
            for k in (-1, 1)
        ]
        shapes += [carving.dome((a, z + 0.005), [(0.04, -0.05), (0.036, 0.02), (0.015, 0.035)], 8)]
        shapes += carving.fan((a, z - 0.17), 0.12, 40, 140, 4, 0.05, 0.025)
        relief += carving.laid(shapes, front)
        back = carving.on(line, p["pier"]["out"] - 0.02)
        for k in p["pier"]["a"]:
            d = 1 if k > c["at"] else -1
            x = e * (k - d * 0.02)
            shapes = [carving.scroll((x, z), 0.055, 90 + d * e * 40, -1.1 * d * e, 0.036, 0.05)]
            shapes += carving.fan((x, z - 0.19), 0.13, 50, 130, 3, 0.05, 0.04)
            relief += carving.laid(shapes, back)
        band = [(-0.02, 129.5), (0.02, 129.505), (0.035, 129.53), (0.035, 129.55), (-0.02, 129.565)]
        s0, s1 = p["pier"]["a"]
        o = p["pier"]["out"]
        for u, v in ((s0, c["at"] - 0.09), (c["at"] + 0.09, s1)):
            u, v = sorted((e * u, e * v))
            flat += blocks.strip([line.at(u - 0.02, -o), line.at(v + 0.02, -o)], band)
    return [("round carving", skin + relief), ("carving", flat)]


def foliage(p, line):
    """The carved band round the door: flowers with scrolls and leaves between them: (what is
    soft, what has edges)."""
    f, (r0, r1), z = p["foliage"], p["arch"]["band"], p["arch"]["centre"]
    d0, d1 = p["arch"]["slant"]
    mid, wide = (r0 + r1) / 2, math.hypot(r1 - r0, d0 - d1)
    c, s, out = (r1 - r0) / wide, (d0 - d1) / wide, -(d0 + d1) / 2
    arch = carving.round_band((0, z), mid)
    whole = math.pi * mid

    def sheet(x, y, h):
        """A place on the slanting band: y up its slope, h square to it."""
        a, up = _along(arch, whole, mid, z, x, y * c - h * s)
        return (*line.at(a, -(out + y * s + h * c)), up)

    r = f["rosette"]
    spots = [whole / 2 + math.radians(t) * mid for t in f["turns"]]
    down = [z - v for v in f["legs"]]
    spots = sorted([*spots, *(-v for v in down), *(whole + v for v in down)])
    flowers = [carving.rosette((x, 0), r, 0.045) for x in spots]
    shapes = []
    ends = [-(z - p["foot"] - 0.1), *spots, whole + z - p["foot"] - 0.1]
    for k, (x0, x1) in enumerate(zip(ends, ends[1:], strict=False)):
        a = x0 + (r + 0.01 if k else 0.0)
        b = x1 - (r + 0.01 if k < len(ends) - 2 else 0.0)
        if b - a < 0.12:
            continue
        half = (b - a) / 2
        for start, way in ((a, 1), (b, -1)):  # the two halves of a gap mirror each other
            for shape in carving.vine(half, wide * 0.92, 0.19, 0.035):
                shapes.append(_mirrored(shape, start, way))
        shapes.append(
            carving.dome((a + half, 0), [(0.035, carving.SUNK), (0.03, 0.03), (0.01, 0.04)], 8)
        )
    return carving.laid(shapes, sheet), carving.laid(flowers, sheet)


def _mirrored(shape, start, way):
    """A shape moved along the band, turned round with `way` -1."""
    faces = [[(start + way * x, y, h) for x, y, h in ring] for ring in shape]
    return faces if way > 0 else [ring[::-1] for ring in faces]


def _along(arch, whole, mid, z, x, y):
    """The band's own line: up the left leg, over the arch, down the right leg."""
    if x < 0:
        return -mid - y, z + x
    if x > whole:
        return mid + y, z - (x - whole)
    return arch(x, y)


def year(p, line):
    """The two discs beside the arch with 19 and 15 on their shields."""
    r, black, white = p["roundels"], [], []
    (rx, rz), tall = r["at"], r["figures"]["tall"]
    for text, e in zip(r["text"], (-1, 1), strict=True):
        sheet = carving.on(line, p["face"] - 0.025)
        x = e * rx
        rim = [(0.155, carving.SUNK), (0.148, 0.02), (0.125, 0.026), (0.118, 0.014)]
        shapes = [carving.dome((x, rz), rim, 24, 0.07)]
        for k in range(8):
            t = math.radians(45 * k + 22.5)
            at = x + 0.137 * math.cos(t), rz + 0.137 * math.sin(t)
            shapes.append(carving.dome(at, [(0.024, 0.0), (0.02, 0.034), (0.008, 0.04)], 6))
        white += carving.laid(shapes, sheet)
        o = p["face"] - 0.025 + 0.014
        for figure, share in zip(text, r["figures"][text], strict=True):
            z = rz - tall / 2, rz + tall / 2
            black += inscription.sign(line, x + share * tall, z, figure, (o - 0.004, o + 0.02))
    return black, white


def name(p, line):
    """The hall's name with the four dots."""
    n, o = p["letters"], p["frieze"]["out"]
    (a0, a1), z, off = n["a"], n["z"], (o - 0.004, o + 0.018)
    black = inscription.name(line, (a0, a1), z, off)
    tall, sheet = z[1] - z[0], carving.on(line, o)
    for share, r, sides in n["dots"]:
        at = a0 + share * (a1 - a0), (z[0] + z[1]) / 2 + 0.005
        black += carving.laid(
            [carving.dome(at, [(r * tall, -0.004), (r * tall, 0.018)], sides)], sheet
        )
    return black


def parts(p, line):
    black, white = year(p, line)
    black += name(p, line)
    leaves, flowers = foliage(p, line)
    return [
        ("_portal", [*body(p, line), *columns(p, line)], []),
        (
            "_portal_carving",
            [
                ("round carving", white + leaves + flowers),
                ("carving", entablature(p, line)),
                ("letter", black),
            ],
            [],
        ),
    ]
