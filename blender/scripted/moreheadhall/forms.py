"""Shapes that the walls and the portals of Morehead Hall share: double-hung windows as pieces of a
wall's skin, roofs as slabs, and carved work that lies on a wall. Pure: faces are rings of (s, u, z)
that look out; on a wall `a` runs to the right as seen from outside, `d` goes in, `z` up."""

import math

from facade import blocks, lowroof
from facade.patchwork import Piece, around, box


def grid(a0, a1, z0, z1, cols, rows, bar):
    """The panes of a sash between its stiles and rails, parted by glazing bars."""
    w, h = (a1 - a0 - (cols - 1) * bar) / cols, (z1 - z0 - (rows - 1) * bar) / rows
    return [
        box(a0 + i * (w + bar), a0 + i * (w + bar) + w, z0 + j * (h + bar), z0 + j * (h + bar) + h)
        for i in range(cols)
        for j in range(rows)
    ]


def double_hung(a, z, meet, d, v, panes):
    """Two sashes that fill the opening between two values of `a` and of `z`: the upper one `d`
    behind the wall's face, the lower one `lower` further in, and one rail where they meet."""
    (a0, a1), (z0, z1), (cols, rows) = a, z, panes
    e, cut, out = v["stile"], meet - v["rail"] / 2, []
    for low, high, depth, foot, head in (
        (cut, z1, d, v["rail"], v["stile"]),
        (z0, cut, d + v["lower"], v["foot"], v["stile"] * 0.4),
    ):
        glass = grid(a0 + e, a1 - e, low + foot, high - head, cols, rows, v["bar"])
        out += [Piece(r, depth, "frame") for r in around(box(a0, a1, low, high), glass)]
        out += [Piece(r, depth + v["pane"], "glass") for r in glass]
    return out


def pair(c, half, z, meet, v):
    """Two double-hung windows side by side in one timber frame, with a groove down its post."""
    (z0, z1), e, p = z, v["jamb"], v["post"] / 2
    left = (c - half + e, c - p), (z0 + v["sill"], z1 - e)
    right = (c + p, c + half - e), left[1]
    groove = box(c - 0.01, c + 0.01, *left[1])
    face = box(c - half, c + half, z0, z1)
    out = [
        Piece(r, v["front"], "frame")
        for r in around(face, [box(*left[0], *left[1]), groove, box(*right[0], *right[1])])
    ]
    out.append(Piece(groove, v["front"] + 0.02, "frame"))
    for a, h in (left, right):
        out += double_hung(a, h, meet, v["sash"], v, v["panes"])
    return out


def slab(tops, thick):
    """A roof as one closed body of even thickness: (its sides, its underside) for the faces
    `tops`, so that the soffit rises with the tiles."""

    def key(p):
        return tuple(round(c, 5) for c in p)

    rim = {}
    for ring in tops:
        for p, q in zip(ring, [*ring[1:], ring[0]], strict=True):
            if rim.pop((key(q), key(p)), None) is None:
                rim[key(p), key(q)] = (p, q)

    def low(p):
        return (*p[:2], p[2] - thick)

    sides = [[low(p), low(q), q, p] for p, q in rim.values()]
    return sides, [[low(p) for p in reversed(ring)] for ring in tops]


def volume(faces):
    total, (x, y, z) = 0.0, faces[0][0]
    for ring in faces:
        at = [(p[0] - x, p[1] - y, p[2] - z) for p in ring]
        (x0, y0, z0) = at[0]
        for (x1, y1, z1), (x2, y2, z2) in zip(at[1:], at[2:], strict=False):
            total += x0 * (y1 * z2 - y2 * z1) + y0 * (z1 * x2 - z2 * x1) + z0 * (x1 * y2 - x2 * y1)
    return total


def outward(faces):
    """A closed body with its faces turned to look out, whichever way it was drawn."""
    return faces if volume(faces) > 0 else [ring[::-1] for ring in faces]


def loft(line, rows):
    """A closed body from the front to the back: [(outline in (a, z), d), ...], every outline with
    the same number of points."""
    return outward(lowroof.tube([[(*line.at(a, d), z) for a, z in ring] for ring, d in rows]))


def plate(line, ring, front, back=0.03):
    """An outline cut out of a board on the wall, `front` proud of it."""
    return loft(line, [(ring, -front), (ring, back)])


def oval(a, z, ra, rz, n=20, turn=0.0):
    c, s = math.cos(turn), math.sin(turn)
    ways = [2 * math.pi * i / n for i in range(n)]
    at = [(ra * math.cos(t), rz * math.sin(t)) for t in ways]
    return [(a + x * c - y * s, z + x * s + y * c) for x, y in at]


def boss(line, at, radii, out, n=8, turn=0.0, back=0.03):
    """A rounded knob on the wall: half of an ellipsoid. It may start in front of the wall, where
    `back` is negative."""
    (a, z), (ra, rz) = at, radii
    low = max(0, -back)
    rows = [(oval(a, z, ra * k, rz * k, n, turn), -low - (out - low) * f) for k, f in
            ((0.45, 1.0), (0.88, 0.6))]  # fmt: skip
    return loft(line, [*rows, (oval(a, z, ra, rz, n, turn), back)])


def leaf(line, foot, turn, long, wide, out, back=0.02):
    """A plain leaf with a rounded back, from its foot toward `turn` (radians from the right)."""
    c, s = math.cos(turn), math.sin(turn)
    half = [(0.0, 0.1), (0.5, 0.44), (0.87, 0.36), (1.0, 0.0)]
    edge = [(x, -y) for x, y in half] + [(x, y) for x, y in reversed(half[:-1])]

    def row(k, m, d):
        ring = [((0.5 + (x - 0.5) * m) * long, y * k * wide) for x, y in edge]
        return [(*line.at(foot[0] + x * c - y * s, d), foot[1] + x * s + y * c) for x, y in ring]

    return outward(lowroof.tube([row(0.5, 0.74, -out), row(1, 1, back)]))


def relief(line, at, edge, out, back=0.02):
    """Carved work with an upright edge: `edge` holds (right, up, share) from `at`, anticlockwise,
    the share being how high the edge stands of the `out` at the middle."""
    foot, high = [], []
    for x, z, k in edge:
        foot.append((*line.at(at[0] + x, back), at[1] + z))
        high.append((*line.at(at[0] + x, back - (back + out) * k), at[1] + z))
    middle, made = (*line.at(at[0], -out), at[1]), [foot[::-1]]
    for i in range(len(edge)):
        j = (i + 1) % len(edge)
        made += [[middle, high[i], high[j]], [high[i], foot[i], foot[j], high[j]]]
    return outward(made)


def traced(line, at, ring, out, back=0.02):
    """Such work from an outline read in a photograph; its edge is lower in the notches."""
    edge = []
    for (a, b), (x, z), (c, d) in zip([ring[-1], *ring], ring, [*ring[1:], ring[0]], strict=False):
        hollow = (x - a) * (d - z) - (z - b) * (c - x) < 0
        edge.append((x, z, 0.35 if hollow else 0.65))
    return relief(line, at, edge, out, back)


def star(line, at, tips, out, back=0.02, notch=0.72):
    """A lobed leaf or flower round `at`: `tips` are the ends of its lobes as (right, up) from
    there, anticlockwise. Every lobe is blunt, and a furrow parts it from the next."""
    edge = []
    far = [(math.hypot(*p), math.atan2(p[1], p[0])) for p in tips]
    for (r, a), (q, b) in zip(far, [*far[1:], far[0]], strict=True):
        gap = (b - a) % (2 * math.pi)
        low = min(r, q) * notch * max(0.25, math.cos(gap / 2))
        w = min(0.24 * gap, 0.3)  # half the lobe's blunt end
        edge += [(0.97 * r, a + w, 0.6), (low, a + gap / 2, 0.36), (0.97 * q, b - w, 0.6)]
    return relief(line, at, [(r * math.cos(t), r * math.sin(t), k) for r, t, k in edge], out, back)


def visage(line, at, rows, out, back):
    """A carved face, the same on both sides: `rows` go down it as (up, half width, depths), the
    depths being how far it stands out beyond `out` from its middle to its edge."""
    share, net = (0, 0.22, 0.45, 0.72, 1), []
    for z, w, deep in rows:
        half = [(at[0] + w * k, -out - q, at[1] + z) for k, q in zip(share, deep, strict=True)]
        net.append([*((2 * at[0] - a, d, y) for a, d, y in half[:0:-1]), *half])
    rim = [*net[0], *(r[-1] for r in net[1:-1]), *net[-1][::-1], *(r[0] for r in net[-2:0:-1])]
    low = [(a, back, y) for a, _, y in rim]
    made = [low] + [[rim[i], low[i], low[i - 1], rim[i - 1]] for i in range(len(rim))]
    for a, b in zip(net, net[1:], strict=False):
        for i in range(len(a) - 1):
            made += [[a[i], b[i], b[i + 1]], [a[i], b[i + 1], a[i + 1]]]
    return outward([[(*line.at(a, d), y) for a, d, y in f] for f in made])


def spiral(at, r, start, hand, turns, parts, wide, end=0.2):
    """A band that winds in to its eye, for `ribbon`: [(outer point, inner point), ...]."""
    out, n = [], round(turns * parts)
    for i in range(n + 1):
        f = i / n
        t, q = math.radians(start) + hand * turns * 2 * math.pi * f, r * (1 - (1 - end) * f)
        c, s = math.cos(t), math.sin(t)
        w = q - r * wide * (1 - 0.55 * f)
        out.append(((at[0] + q * c, at[1] + q * s), (at[0] + w * c, at[1] + w * s)))
    return out


def ribbon(line, pairs, front, high):
    """A raised band on a face that stands `front` out: sharp at its outer edge, sloping in."""
    rows = []
    for (a, z), (b, y) in pairs:
        crest = a + 0.3 * (b - a), z + 0.3 * (y - z)
        rows.append([(*line.at(a, 0.01 - front), z), (*line.at(crest[0], -front - high), crest[1]),
                     (*line.at(b, 0.01 - front), y)])  # fmt: skip
    return outward(lowroof.tube(rows))


def coil(
    line, at, r, front, hand, turns=1.9, start=90.0, wide=0.24, high=0.03, parts=None, back=0.03
):
    """A volute: a round disc whose face carries a ridge that winds in to its eye. `hand` is 1
    where it winds in anticlockwise; `parts` are its straight pieces to a turn, fewer for a small
    one, which also has no eye of its own."""
    parts = parts or (9 if r > 0.07 else 6)
    ring, high = oval(*at, r, r, 2 * parts), min(high, 0.3 * r)
    disc = loft(line, [(ring, -front), (ring, back)])
    eye = (
        []
        if r < 0.07
        else boss(line, at, (0.2 * r, 0.2 * r), front + 1.2 * high, 6, back=0.01 - front)
    )
    turn = spiral(at, r, start, hand, turns, parts, wide)
    return [*disc, *ribbon(line, turn, front, high), *eye]


def gadroon(at, rows, lobes):
    """An upright solid whose sides swell in `lobes`: `rows` are [(radius, z, how deep the furrows
    between them are as a share of the radius), ...] going up."""
    n, out = 2 * lobes, []
    for r, z, dip in rows:
        ways = [(math.pi * i / lobes, r * (1 - dip * (i % 2))) for i in range(n)]
        out.append([(at[0] + q * math.cos(t), at[1] + q * math.sin(t), z) for t, q in ways])
    return outward(lowroof.tube(out))


def across(line, ring, a, taper=0.0):
    """A closed body as wide as from a[0] to a[1] whose outline seen from the side is `ring`, of
    (out from the wall, z); toward both sides it is drawn in by `taper`."""
    c = [sum(p[k] for p in ring) / len(ring) for k in (0, 1)]
    small = [tuple(m + (v - m) * (1 - taper) for v, m in zip(p, c, strict=True)) for p in ring]
    e = 0.25 * (a[1] - a[0]) if taper else 0
    stops = [(a[0], small), (a[0] + e, ring), (a[1] - e, ring), (a[1], small)]
    return outward(lowroof.tube([
        [(*line.at(x, -o), z) for o, z in outline]
        for x, outline in (stops if taper else stops[1:3])
    ]))  # fmt: skip


def hoop(line, at, radii, thick, out, n=26, ground=0.0):
    """A half-round moulding round an oval, on a face that stands `ground` out."""
    rise = out - ground
    rows = []
    for i in range(n):
        t = 2 * math.pi * i / n
        c, s = math.cos(t), math.sin(t)
        rows.append([
            (*line.at(at[0] + (radii[0] + k) * c, -ground - h), at[1] + (radii[1] + k) * s)
            for k, h in ((0, -0.03), (thick, -0.03), (thick, 0.35 * rise),
                         (0.7 * thick, 0.92 * rise), (0.3 * thick, 0.92 * rise), (0, 0.35 * rise))
        ])  # fmt: skip
    m = len(rows[0])
    return outward([
        [r[j], t[j], t[(j + 1) % m], r[(j + 1) % m]]
        for r, t in zip(rows, [*rows[1:], rows[0]], strict=True)
        for j in range(m)
    ])  # fmt: skip


def globe(at, r, parts=14, rings=8):
    """The profile of a ball for `blocks.turned`, round the point `at` (s, u, z)."""
    turn = [math.pi * ((i + 0.15) / (rings + 0.3) - 0.5) for i in range(rings + 1)]
    return blocks.turned(at[:2], [(r * math.cos(t), at[2] + r * math.sin(t)) for t in turn], parts)
