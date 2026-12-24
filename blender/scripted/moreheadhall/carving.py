"""The carved work of the portals: scrolls with urns over the door, consoles under the cornice, and
the gable with its oval window, shell and masks. Drawn simpler than it is; pure, on the wall `line`
as in portals.py."""

import math

from facade import blocks, lowroof, masonry, patchwork
from facade.lines import Line
from facade.patchwork import Piece, arc, around, box

from . import forms

WREATH = [(0.15, 0.02), (0.1, 0.09), (0.045, 0.145), (-0.045, 0.145), (-0.1, 0.09), (-0.15, 0.02),
          (-0.14, -0.06), (-0.075, -0.13), (0, -0.115), (0.075, -0.13), (0.14, -0.06)]  # fmt: skip

# A husk or a small flower, and one half of the crown of leaves on the crest with, for `shell`, how
# far a point belongs to the middle of a leaf.
HUSK = [(0.12, 0.05), (0.05, 0.11), (-0.05, 0.11), (-0.12, 0.05), (-0.09, -0.09), (0, -0.14),
        (0.09, -0.09)]  # fmt: skip
PLUME = [(0.09, 0, 0.6), (0.15, 0.04, 1), (0.165, 0.11, 0.8), (0.135, 0.135, 0),
         (0.155, 0.19, 0.8), (0.125, 0.25, 1), (0.08, 0.255, 0.8),
         (0.058, 0.225, 0), (0.035, 0.26, 0.8), (0, 0.275, 1)]  # fmt: skip
# The mask on the crest, from its brow to its chin: (up, half its width, how far it stands out from
# its edge at 0, 0.22, 0.45, 0.72 and all of that half).
VISAGE = (
    (0.19, 0.075, (0.02, 0.02, 0.01, 0, -0.02)),
    (0.14, 0.12, (0.05, 0.05, 0.045, 0.03, 0)),
    (0.09, 0.145, (0.07, 0.085, 0.095, 0.06, 0.01)),
    (0.045, 0.15, (0.06, 0.02, -0.01, 0.02, 0)),
    (0, 0.145, (0.1, 0.05, 0.05, 0.05, 0)),
    (-0.045, 0.14, (0.125, 0.07, 0.055, 0.05, 0)),
    (-0.075, 0.13, (0.07, 0.075, 0.06, 0.035, 0)),
    (-0.105, 0.12, (-0.01, 0, 0.045, 0.03, 0)),
    (-0.14, 0.105, (0.065, 0.06, 0.045, 0.02, 0)),
    (-0.19, 0.07, (0.055, 0.045, 0.03, 0.01, -0.01)),
    (-0.22, 0.03, (0.01, 0.01, 0, -0.01, -0.02)),
)


class Work:
    """Carved faces: `flat` ones, and `soft` ones that are shaded smooth."""

    def __init__(self):
        self.flat, self.soft = [], []

    def star(self, *more, **keys):
        self.soft += forms.star(*more, **keys)

    def shell(self, *more, **keys):
        soft, flat = shell(*more, **keys)
        self.soft += soft
        self.flat += flat

    def boss(self, *more, **keys):
        self.soft += forms.boss(*more, **keys)


def shell(line, root, rim, hollow, out, back=0.02, lean=0.0, tail=1.0):
    """A scalloped shell: its lobes are hollow, `hollow` proud of the wall in their middle, and
    rise to a lip along the wavy `rim`, `out` proud; it leans forward by `lean` for every metre up,
    and its back is `tail` as large as its rim.
    `rim` holds (right, up, share) from the root, the share being 1 at the middle of a lobe and 0 at
    the ridge between two; it starts and ends level with the root. Returns its hollow face, to
    be shaded smooth, and the rest."""

    def row(k, proud):
        return [(*line.at(root[0] + k * a, -proud(s) - lean * k * z), root[1] + k * z)
                for a, z, s in rim]  # fmt: skip

    rows = [row(0.5, lambda s: hollow + (1 - s) * 0.12 * (out - hollow)),
            row(0.84, lambda s: hollow + (0.55 - 0.3 * s) * (out - hollow)),
            row(0.94, lambda s: out - 0.01), row(1, lambda s: out)]  # fmt: skip
    behind = row(tail, lambda s: -back)
    near, far = (*line.at(root[0], -hollow), root[1]), (*line.at(root[0], back), root[1])
    face, rest = [], []
    for i, j in zip(range(len(rim)), range(1, len(rim)), strict=False):
        face += [[near, rows[0][i], rows[0][j]]]
        face += [[p[i], q[i], q[j], p[j]] for p, q in zip(rows, rows[1:], strict=False)]
        rest += [[rows[-1][i], behind[i], behind[j], rows[-1][j]], [behind[i], far, behind[j]]]
    first, last = [r[0] for r in rows], [r[-1] for r in rows]
    rest += [[far, behind[0], *first[::-1], near], [near, *last, behind[-1], far]]
    made = forms.outward([*face, *rest])
    return made[: len(face)], made[len(face) :]


def _waves(lobes, parts=4):
    """(how far along the rim, the share of a lobe) of the points of a rim with `lobes`."""
    n = lobes * parts
    return [(i / n, math.sin(math.pi * (i % parts) / parts)) for i in range(n + 1)]


def scrolls(work, line, v, urn):
    """The two scrolls that lean on the tall window, each with an urn on its back: a band that
    rises from its foot, turns over and winds in, and a shell in its hollow."""
    (x, z), foot, out = v["eye"], v["foot"], v["out"]
    r, c = v["crown"] - z, x + 0.02

    def curve(end, first, last, n):
        turn = [math.radians(first + (last - first) * i / n) for i in range(n + 1)]
        wide, tall = end[0] - c, end[1] - foot
        return [(c + wide * math.cos(t), foot + tall * math.sin(t)) for t in turn]

    outer, inner = curve((v["from"], v["crown"]), 0, 90, 12), curve(v["inner"], 60, 0, 8)
    roll = []  # the volute's own outline, which narrows as it turns under
    for i in range(1, 29):
        t = 90 + 10 * i
        q = r - 0.07 * min(1, (t - 90) / 180)
        roll.append((x + q * math.cos(math.radians(t)), z + q * math.sin(math.radians(t))))
    lip = curve((v["from"] - 0.04, v["crown"] - 0.045), 0, 85, 11)
    band = list(zip(outer[:-1], lip, strict=True))
    band += forms.spiral((x, z), r, 90, 1, 1.9, 19, 0.19)
    bed = [*curve(v["inner"], 0, 60, 6), (x, z), (x - 0.02, foot)]
    neck = [(x, z - 0.12), (x - 0.01, foot + 0.12), (x - 0.17, foot), (x + 0.23, foot),
            (x + 0.14, foot + 0.09), (x + 0.12, foot + 0.2), (x + 0.15, z - 0.06)]  # fmt: skip
    root, rim = (x + 0.06, foot + 0.03), []
    for f, k in _waves(5):
        a, y = curve(v["inner"], 4 + 58 * f, 0, 1)[0]
        long = 0.86 + 0.1 * k
        rim.append((long * (a - root[0]), long * (y - root[1]), k))
    for s in (1, -1):

        def turned(ring, s=s):
            return [(s * a, y) for a, y in ring]

        for ring, front in (([*outer, *roll, *inner], out), (bed, out - 0.22), (neck, out - 0.03)):
            work.flat += forms.plate(line, turned(ring), front, 0.02)
        work.flat += forms.ribbon(line, [turned(p) for p in band], out, 0.022)
        work.boss(line, (s * x, z), (0.042, 0.042), out + 0.03, back=0.0)
        ribs = [(s * a, y, k) for a, y, k in rim]
        work.shell(line, (s * root[0], root[1]), ribs, out - 0.19, out - 0.05)
        for a, y in curve((v["inner"][0] - 0.012, v["inner"][1] - 0.012), 6, 56, 5):
            work.boss(line, (s * a, y), (0.022, 0.022), out - 0.01, 5)
        for a, q in ((x - 0.11, 0.055), (x + 0.12, 0.048), (x + 0.27, 0.035)):
            work.flat += forms.coil(
                line, (s * a, foot + 0.9 * q), q, out - 0.01, s, 1.3, high=0.012, parts=8
            )
        a, o = s * urn["at"], urn["out"]
        for half, z0, z1 in urn["slabs"]:
            work.flat += masonry.block(line, (a - half, a + half), (-o - half, 0.02), (z0, z1))
        at = line.at(a, -o)
        skin, ends = blocks.turned(at, [tuple(p) for p in urn["foot"]], 12)
        work.soft += skin
        work.flat += ends
        for part in ("bowl", "neck", "bud"):
            work.flat += forms.gadroon(at, urn[part]["rows"], urn[part]["lobes"])


def consoles(work, line, v):
    """At each end of the frieze a console, whose sides wind into volutes, with a flower over it
    and a drop of husks under it."""
    ring = [tuple(p) for p in v["ring"]]
    turn = math.degrees(math.atan2(line.w[1], line.w[0]))
    for s in (-1, 1):
        x, h = s * v["at"], v["half"]
        work.flat += forms.across(line, ring, (x - h, x + h))
        for k in (-1, 1):  # the two faces that look along the wall
            side = Line(line.at(x), turn + 90 * k)
            for (o, z), r, hand in v["volutes"]:
                wind = forms.spiral((-k * o, z), r, 90 + 90 * k, k * hand, 1.5, 10, 0.26)
                work.flat += forms.ribbon(side, wind, h, 0.016)
                work.boss(side, (-k * o, z), (0.02, 0.02), h + 0.02, 6, back=0.0)
            work.flat += forms.coil(line, (x + k * 0.13, v["ear"]), 0.05, 0.1, k, 1.3, high=0.012)
        for o, z in v["beads"]:
            work.boss(line, (x, z), (0.025, 0.025), o + 0.012, 4)
        work.star(line, (x, v["flower"]), [(0.75 * a, 0.65 * b) for a, b in HUSK], 0.2)
        work.boss(line, (x, v["flower"]), (0.05, 0.05), 0.225, 6)
        for z, k in v["husks"]:
            work.star(line, (x, z), [(k * a, k * b) for a, b in HUSK], 0.1 * k)
            work.boss(line, (x, z - 0.14 * k), (0.05 * k, 0.05 * k), 0.11 * k, 6)
        work.star(line, (x, v["tail"]), [(0.045, 0.0), (0.03, 0.08), (-0.03, 0.08), (-0.045, 0.0),
                                         (0, -0.13)], 0.05)  # fmt: skip


def panels(line, plan):
    """The wreaths on the dark boards over the door and between the windows."""
    v, d, out = plan["door"]["panel"], plan["door"]["deep"] + 0.05, []
    y, e = v["ring"][0], plan["door"]["half"] - 0.076
    for x in (-e, 0, e):  # the outer two run on behind the door's frame, which cuts them in half
        out += forms.star(line, (x, y), WREATH, 0.022 - d, d + 0.01)
        out += forms.hoop(line, (x, y), (0.055, 0.055), 0.028, 0.03 - d, 10, 0.01 - d)
    (p0, p1), d = plan["window"]["panel"], plan["window"]["deep"] + 0.055
    y = (p0 + p1) / 2 + 0.01
    for s in (-1, 1):  # a vine that winds along both long edges, with a flower in every bend
        way = [(0.055 * i, y + s * (0.158 + 0.03 * math.cos(math.pi * i / 2)))
               for i in range(-12, 13)]  # fmt: skip
        out += forms.ribbon(line, [((a, z), (a, z - 0.026)) for a, z in way], 0.03 - d, 0.02)
        for i in range(-10, 11, 4):
            at = 0.055 * i, y + s * 0.15
            out += forms.boss(line, at, (0.03, 0.02), 0.05 - d, 4, back=d - 0.01)
    return out


def silhouette(v):
    """The gable's outline: the middle, and on each side a hollow curve up from the shoulder."""
    s, h = v["shoulder"], v["shoulder"]["body"]
    (z, r), e = s["scoop"], s["end"]
    x = h + r
    curve = arc((x, z), r, -math.degrees(math.acos((e - x) / r)), -180, 14)
    right = [(e, v["foot"]), *curve, (h, v["top"])]
    return [*right, *((-a, y) for a, y in reversed(right))]


def gable(work, line, v):
    """The gable's body {what: faces} and the bars of its window as rods."""
    d, deep = v["front"], v["back"] - v["front"]
    face = Line(line.at(0, d - v["face"]), 0)
    ring = silhouette(v)
    at, (ra, rz) = v["oval"]["at"], v["oval"]["radii"]
    hole, glass = forms.oval(*at, ra, rz, 32), forms.oval(*at, ra - 0.05, rz - 0.05, 32)
    pieces = [Piece(r, 0, "wall") for r in around(ring, [hole])]
    pieces += [Piece(r, 0.22, "frame") for r in around(hole, [glass])] + [
        Piece(glass, 0.26, "glass")
    ]
    body = patchwork.skin(face, pieces, deep)
    s = v["shoulder"]
    (x, z), r, e, near, far = s["centre"], s["radius"], s["lip"], s["front"] - d, s["back"] - d
    low = math.degrees(math.asin((v["foot"] - z) / r))
    high = math.degrees(math.acos((s["end"] - x) / r))
    outer, inner = arc((x, z), r, low, high, 14), arc((x, z), r - e, low, high, 14)
    in_, under = s["cap"]
    # a flat band follows the hollow curve and goes on up beside the pilaster; stones stand on it
    z0, r0 = s["scoop"]

    def bow(q, a, b, n=14):
        return arc((s["body"] + r0, z0), q, a, b, n)

    up = v["top"] - 0.02
    turn = math.degrees(math.acos((s["end"] - s["body"] - r0) / r0)) + 1
    edge = [*bow(r0, -turn, -180), (s["body"], up)]
    hem = [*bow(r0 + s["band"], -turn, -180), (s["body"] - s["band"], up)]
    for k in (1, -1):
        for part, a, b in (
            ([(s["end"], v["foot"]), *outer], near + 0.1, far),
            ([*outer, *inner[::-1]], near, near + 0.1),
            ([*edge, *hem[::-1]], -0.02, 0.0),
            *(
                ([*bow(r0 - 0.01, *t, 3), *bow(r0 + s["band"] + 0.012, *t, 3)[::-1]], -0.036, 0.0)
                for t in s["stones"]
            ),
            (box(in_, s["end"] + 0.05, under, z + r - 0.01), near + 0.02, far - 0.1),
            (box(in_ + 0.05, s["end"] + 0.05, under - 0.1, under + 0.01), near + 0.06, far - 0.14),
        ):
            work.flat += forms.loft(face, [([(k * q, y) for q, y in part], g) for g in (a, b)])
    _crown(work, face, v)
    _masks(work, face, v)
    _field(work, face, v)
    return body, _bars(face, v)


def _crown(work, line, v):
    """The gable's cornice and the round pediment, whose ends turn over into volutes."""
    c, f, a, roll = v["cornice"], v["front"], v["arch"], v["scroll"]
    h, deep = c["half"], v["back"] - f
    path = [line.at(*p) for p in ((-h, deep - 0.02), (-h, 0.02), (h, 0.02), (h, deep - 0.02))]
    work.flat += blocks.strip(path, [tuple(p) for p in c["ring"]])
    z, r, e = a["crown"] - a["radius"], a["radius"], a["thick"]
    near, far, q = a["front"] - f, a["back"] - f, math.degrees(math.acos(a["half"] / r))

    def ring(k):
        return arc((0, z), k, q, 180 - q, 28)

    for outside, inside, front in ((r, r - 0.05, near), (r - 0.05, r - e, near + 0.04)):
        band = [*ring(outside), *ring(inside)[::-1]]
        work.flat += forms.loft(line, [(band, front), (band, far)])
    low = v["top"] - 0.02  # the field stands on the gable's body and 2 cm inside the arch's back
    x = math.sqrt((r - e + 0.02) ** 2 - (low - z) ** 2)
    field = [(x, low), *(p for p in ring(r - e + 0.02) if p[1] > low + 0.02), (-x, low)]
    work.flat += forms.loft(line, [(field, 0.02), (field, far - 0.02)])
    foot = a["shell"][0][1]
    half = [(x, y - foot, k) for x, y, k in a["shell"]]
    rim = [*half, *((-x, y, k) for x, y, k in reversed(half[:-1]))]
    work.shell(line, (0, foot), rim, 0.02, 0.17)
    work.flat += masonry.block(line, (-0.9, 0.9), (-0.125, 0.02), (foot - 0.05, foot + 0.012))
    (x, y), front = roll["at"], f - roll["front"]
    turn = [tuple(p) for p in roll["outline"]]
    for s in (-1, 1):
        out = [(s * p, w) for p, w in turn]
        work.flat += forms.loft(line, [(out, -front), (out, far - 0.025)])
        lip = [((s * p, w), (s * (x + 0.8 * (p - x)), y + 0.8 * (w - y))) for p, w in turn[:4]]
        wind = [[(s * a, b) for a, b in p]
                for p in forms.spiral((x, y), roll["radius"], 0, -1, 1.7, 14, 0.24)]  # fmt: skip
        work.flat += forms.ribbon(line, [*lip, *wind], front, 0.02)
        work.boss(line, (s * x, y), (0.026, 0.026), front + 0.025, back=0.0)


def _masks(work, line, v):
    """The console with a mask under the shell, and the crest over the pediment's crown."""
    top, crown = v["top"], v["arch"]["crown"]
    # the console: narrow in its middle, a face between two pairs of scrolls
    rows = [(0.08, 0.05, top - 0.4), (0.1, 0.09, top - 0.3), (0.065, 0.12, top - 0.1),
            (0.09, 0.19, top + 0.08), (0.07, 0.17, top + 0.14)]  # fmt: skip
    rings = [[(*line.at(-w, 0.02), z), (*line.at(-w, -o), z), (*line.at(w, -o), z),
              (*line.at(w, 0.02), z)] for w, o, z in rows]  # fmt: skip
    work.flat += forms.outward(lowroof.tube(rings))
    for s in (-1, 1):
        for x, y, r, o in ((0.14, 0.09, 0.05, 0.205), (0.125, -0.02, 0.045, 0.16),
                           ):  # fmt: skip
            work.flat += forms.coil(line, (s * x, top + y), r, o, -s, 1.3, high=0.012)
    work.star(line, (0, top + 0.12), [(0.1, 0.0), (0.095, 0.055), (0.04, 0.075), (-0.04, 0.075),
                                      (-0.095, 0.055), (-0.1, 0.0)], 0.2)  # fmt: skip
    small = [(0.45 * z, 0.45 * w, [0.6 * q for q in deep]) for z, w, deep in VISAGE]
    work.soft += forms.visage(line, (0, top + 0.02), small, 0.185, -0.05)
    work.boss(line, (0, top - 0.33), (0.085, 0.045), 0.14)
    # the crest: from behind it rises like a wave, in front a mask looks out under a crown of leaves
    m = v["crest"]
    work.flat += forms.across(line, [(o, crown + z) for o, z in m["side"]], (-0.13, 0.13), 0.1)
    o, face = m["mask"][0], crown + m["mask"][1]
    work.soft += forms.visage(line, (0, face), VISAGE, o, 0.12 - o)
    for s in (-1, 1):
        work.boss(line, (s * 0.155, face), (0.03, 0.06), o - 0.03, 6, back=0.13 - o)
        work.flat += masonry.block(line, (s * 0.15 - 0.03, s * 0.15 + 0.03), (0.02 - o, 0.1 - o),
                                   (crown - 0.15, crown + 0.06))  # fmt: skip
        for x, y, r, more in ((0.14, 0.235, 0.075, -0.03), (0.22, 0.04, 0.055, -0.08),
                              (0.14, -0.15, 0.045, 0.05)):  # fmt: skip
            work.flat += forms.coil(line, (s * x, crown + y), r, m["leaf"] + more, s, 1.5,
                                    high=0.014, back=0.07 - m["leaf"])  # fmt: skip
    leaves = [*PLUME, *((-x, y, k) for x, y, k in reversed(PLUME[:-1]))]
    o = m["leaf"]
    work.shell(line, (0, crown + 0.1), leaves, o - 0.09, o - 0.01, 0.13 - o, 0.18, 0.8)
    work.boss(line, (0, crown + m["crown"] - 0.05), (0.06, 0.05), o + 0.06, 6, back=-o)


def _field(work, line, v):
    """The gable's pilasters, the moulding round the oval, and the leaves in the corners."""
    p, o = v["pilaster"], v["oval"]
    (x, z), (ra, rz) = o["at"], o["radii"]
    h, (z0, z1), front = p["half"], p["z"], p["out"]
    for s in (-1, 1):
        c = s * p["at"]
        for more, y0, y1 in (
            (0, z0, z1),
            (0.02, z0 - 0.1, z0 + 0.12),
            (0.045, z1 - 0.07, z1 + 0.02),
        ):
            work.flat += masonry.block(line, (c - h - more, c + h + more), (-front - more, 0.02),
                                       (y0, y1))  # fmt: skip
        work.soft += forms.hoop(line, (c, 146.62), (0.045, 0.075), 0.03, front + 0.02, 10)
        work.flat += masonry.block(line, (c - h - 0.015, c + h + 0.015), (-front - 0.022, 0.02),
                                   (147.2, 147.235))  # fmt: skip
        work.flat += forms.plate(line, box(c - 0.055, c + 0.055, 147.1, 147.3), front + 0.045)
        for k in (-1, 1):
            work.flat += forms.coil(line, (c + k * 0.065, 147.27), 0.045, front + 0.04, -k, 1.3,
                                    high=0.012)  # fmt: skip
        work.star(line, (c, 147.07), [(0.8 * a, 0.85 * b) for a, b in HUSK], front + 0.05)
        work.boss(line, (c, 147.09), (0.035, 0.035), front + 0.065)
        for name, out in (("high", 0.05), ("low", 0.045), ("side", o["out"] + 0.04)):
            (a, y), ring = v["leaves"][name].values()
            if s > 0:
                a, ring = -a, [(-b, w) for b, w in reversed(ring)]
            work.soft += forms.traced(line, (a, y), ring, out)
            work.boss(line, (a, y), (0.04, 0.04), out + 0.014, 6)
    e = o["thick"]
    work.soft += forms.hoop(line, (x, z), (ra, rz), e, o["out"])
    work.soft += forms.hoop(line, (x, z), (ra + e + 0.005, rz + e + 0.005), 0.04, 0.03, 20)
    for t in (42, 138, 222, 318):
        a = math.radians(t)
        u, w = (ra + e / 2) * math.cos(a), (rz + e / 2) * math.sin(a)
        m = math.atan2(w, u)
        clip = [
            (x + u + i * math.cos(m) - j * math.sin(m), z + w + i * math.sin(m) + j * math.cos(m))
            for i, j in ((-0.06, -0.035), (0.075, -0.035), (0.075, 0.035), (-0.06, 0.035))
        ]
        work.flat += forms.plate(line, clip, o["out"] + 0.016)
    for name in ("clasp", "foot"):
        work.soft += forms.traced(line, *v["leaves"][name].values(), o["out"] + 0.05)


def _bars(line, v):
    """The grille before the oval window."""
    (x, z), (ra, rz), rods = v["oval"]["at"], v["oval"]["radii"], []

    def bar(p, q):
        rods.append(("carved", 0.011, (*line.at(p[0], 0.05), p[1]), (*line.at(q[0], 0.05), q[1])))

    for i in range(5):
        a = ra * (i - 2) / 2.7
        e = rz * math.sqrt(1 - (a / ra) ** 2) + 0.01
        bar((x + a, z - e), (x + a, z + e))
    for y in (-0.13, 0.15):
        e = ra * math.sqrt(1 - (y / rz) ** 2) + 0.01
        bar((x - e, z + y), (x + e, z + y))
    return rods
