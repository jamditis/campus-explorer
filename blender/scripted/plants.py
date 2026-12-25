"""Bed plants: low shrubs, small conifers, tufts and ornamental grasses, one shared mesh per look.

The shapes are plain lists of vertices, faces, normals and texture places (no Blender in them, so
they are tested), 1 m high; `clump` makes the mesh once per file and places it scaled by the plant's
height. A shrub is a closed dark core with twigs standing off its surface: cards that carry the
drawn pictures of leafcard.py. The core's normals point down, so no sun reaches it and it reads as
the shade inside the plant; a card's normal follows the plant's round shape, which shades it as a
whole and not card by card. Species UNVERIFIED.
"""

import bisect
import math
import re

import geom

GOLDEN = math.pi * (3 - math.sqrt(5))
# colour (linear), the picture on its cards, and the shape's own numbers
LOOKS = {
    # round evergreen shrub, as wide as it is high
    "green": dict(
        rgb=(0.05, 0.11, 0.03), card="twig", make="mound", wide=0.55, cards=150, size=0.3
    ),
    # red-leaved shrub, loose and upright
    "red": dict(
        rgb=(0.1, 0.034, 0.024),
        card="twig",
        make="mound",
        wide=0.5,
        cards=130,
        size=0.34,
        loose=0.2,
    ),
    # small conical conifer
    "cone": dict(
        rgb=(0.05, 0.11, 0.03), card="spray", make="cone", wide=0.34, cards=150, size=0.24
    ),
    # low spreading evergreen
    "juniper": dict(
        rgb=(0.04, 0.09, 0.045),
        card="spray",
        make="mound",
        wide=1.25,
        cards=170,
        size=0.55,
        loose=0.25,
    ),
    # ornamental grass: green, and dry with its plumes
    "grass": dict(rgb=(0.07, 0.1, 0.03), card="blades", make="fan", wide=0.7, cards=19),
    "straw": dict(rgb=(0.38, 0.29, 0.15), card="reeds", make="fan", wide=0.5, cards=19),
    # weeds that cover a bank by the hundred: a few loose cards and no core
    "weeds": dict(
        rgb=(0.14, 0.18, 0.045),
        card="blades",
        make="fan",
        wide=0.55,
        cards=4,
        size=0.95,
        core=False,
    ),
    # bedding plants, for a bed they fill (layout.planted): a low cushion under its blossoms
    # (petunia), feathered flowers that stand over their leaves (celosia), tall broad leaves (canna)
    "cushion": dict(
        rgb=(0.05, 0.1, 0.03),
        card="twig",
        make="mound",
        wide=1.0,
        cards=40,
        size=0.34,
        loose=0.05,
        bloom=(100, 0.21, 0.1, 0.17),
    ),
    # the same for small plants set out by the hundred
    "bedding": dict(
        rgb=(0.05, 0.1, 0.03),
        card="twig",
        make="mound",
        wide=0.7,
        cards=13,
        size=0.5,
        loose=0.05,
        sides=6,
        bloom=(24, 0.36, 0.1, 0.17),
    ),
    "plume": dict(rgb=(0.06, 0.1, 0.03), make="feathers", wide=0.5, blades=20, spikes=17),
    "broad": dict(
        rgb=(0.05, 0.075, 0.02), card="paddles", make="fan", wide=0.5, cards=11, size=0.8
    ),
}
HEDGE = (0.05, 0.085, 0.026)  # a clipped evergreen: yew or box, deep green with some yellow
SOLID = {
    "twig": (0.3, 0.19),
    "spray": (0.5, 0.2),
    "blades": (0.5, 0.012),
    "reeds": (0.5, 0.012),
    "paddles": (0.5, 0.012),
}  # a covered place in the picture: the core's

TALL = 1.7  # metres: from here on a plant has twice the cards, each with four small twigs
HIGH = 6.0  # metres: from here on the picture is drawn four times across a card, not twice
FLOWERS = {
    "white": "#f3f1ec",
    "cream": "#efe6c8",
    "yellow": "#e0b02a",
    "red": "#b3202c",
    "orange": "#d8502a",
    "pink": "#d988a5",
    "purple": "#6d4a8f",
}


def colour(text, names=()):
    """A plan's colour as "#rrggbb", or None: a name of `names`, or the six digits themselves."""
    text = names[text] if text in names else text
    return text if re.fullmatch(r"#[0-9a-fA-F]{6}", str(text)) else None


def _unit(v):
    n = math.sqrt(sum(c * c for c in v)) or 1.0
    return tuple(c / n for c in v)


def _cross(a, b):
    return (a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0])


def _sum(*parts):
    """The sum of (vector, factor) pairs."""
    return tuple(sum(v[k] * f for v, f in parts) for k in range(3))


def noise(i, k):
    """A fixed number between -1 and 1 for leaf `i` and purpose `k`: the same plant every build."""
    return 2 * (math.sin(i * 12.9898 + k * 78.233) * 43758.5453 % 1.0) - 1


class Shape:
    """Vertices, triangles, one normal and one texture place per vertex, and one material slot per
    triangle (0 the plant, 1 its blossoms). The core's triangles come first, then the cards in an
    order that spreads any first part of them evenly over the plant: a far plant is drawn with
    fewer."""

    def __init__(self, card=None):
        self.verts, self.faces, self.normals, self.slots, self.uvs = [], [], [], [], []
        self.solid = SOLID.get(card, (0.5, 0.5))
        self.doubled = False  # every leaf has two faces, each seen from its own side only

    def add(self, verts, faces, normals, slot=0, uvs=None):
        n = len(self.verts)
        self.verts += [tuple(v) for v in verts]
        self.normals += [_unit(v) for v in normals]
        self.faces += [tuple(i + n for i in f) for f in faces]
        self.slots += [slot] * len(faces)
        self.uvs += uvs or [self.solid] * len(verts)

    def core(self, profile, sides=8, up=-0.45):
        """The closed inside: rings of `profile` [(radius, height), ...] from the foot up. Its
        light comes from `up`: from below under a shrub's cards, where it is dark."""
        rings = [
            [math.tau * (i + 0.5 * (k % 2)) / sides for i in range(sides)]
            for k in range(len(profile))
        ]
        v = [
            (r * math.cos(a), r * math.sin(a), h)
            for (r, h), ring in zip(profile, rings, strict=True)
            for a in ring
        ]
        n = [(math.cos(a), math.sin(a), up) for ring in rings for a in ring]
        f = []
        for k in range(len(profile) - 1):
            for i in range(sides):
                j, p, q = (i + 1) % sides, k * sides, (k + 1) * sides
                f += [(p + i, p + j, q + j), (p + i, q + j, q + i)]
        top = len(v)
        f += [(top - sides + i, top - sides + (i + 1) % sides, top) for i in range(sides)]
        self.add([*v, (0.0, 0.0, profile[-1][1] + 0.02)], f, [*n, (0.0, 0.0, up)])

    def cards(self, surface, count, size, loose, repeat=1):
        """`count` twigs, one square card of two triangles each, on `surface(t, a)`: the point and
        the outward normal at `t` from the foot (0) to the top (1), `a` round the plant. A card
        shows the picture `repeat` times each way."""
        for i in sorted(range(count), key=lambda i: i * 0.7548776662 % 1.0):
            p, n = surface((i + 0.5) / count, i * GOLDEN)
            round_ = _unit(_cross((0.0, 0.0, 1.0), n)) if abs(n[2]) < 0.99 else (1.0, 0.0, 0.0)
            up, swing = _cross(n, round_), 1.1 * noise(i, 2)
            along = _unit(_sum((up, math.cos(swing)), (round_, math.sin(swing)), (n, 0.55)))
            across, long = _unit(_cross(n, along)), size * (1 + 0.25 * noise(i, 3))
            foot = _sum((p, 1.0), (n, loose * 0.5 * noise(i, 1)), (along, -0.5 * long))
            v = [
                _sum((foot, 1), (across, s * long / 2), (along, u * long))
                for s, u in ((-1, 0), (1, 0), (1, 1), (-1, 1))
            ]
            tone = (0.35 * noise(i, 4), 0.35 * noise(i, 5), 0.2 + 0.25 * noise(i, 6))
            k = float(repeat)
            uvs = [(0.0, 0.0), (k, 0.0), (k, k), (0.0, k)]
            self.add(v, [(1, 0, 3), (1, 3, 2)], [_sum((n, 1), (tone, 1))] * 4, uvs=uvs)

    def blossoms(self, surface, count, size, start, off):
        """`count` flat blossoms, two triangles each, `off` over `surface` from `start` up."""
        for i in range(count):
            p, n = surface(start + (1 - start) * (i + 0.5) / count, i * GOLDEN + 0.9)
            n = _unit(_sum((n, 1), ((0.0, 0.0, 1.0), 0.5)))
            u = _unit(_cross((0.3, 0.9, 0.31), n))
            w, r = _cross(n, u), size * (1 + 0.3 * noise(i, 8))
            mid = _sum((p, 1.0), (n, off + 0.02 * noise(i, 9)))
            star = ((1, 0), (0, 1), (-1, 0), (0, -1))
            v = [_sum((mid, 1), (u, a * r), (w, b * r)) for a, b in star]
            self.add(v, [(0, 1, 2), (0, 2, 3)], [n] * 4, slot=1)


def mound(
    wide,
    cards,
    size,
    loose=0.1,
    card="twig",
    repeat=1,
    sides=8,
    bloom=(80, 0.075, 0.45, 0.05),
    flower=False,
):
    """A round shrub: a dome widest over the ground. `bloom`: how many blossoms a flowering one
    carries, their size, how far up they begin and how far they stand off."""
    s, w = Shape(card), wide
    s.core([(w * 0.74, -0.05), (w * 0.88, 0.3), (w * 0.76, 0.62), (w * 0.4, 0.86)], sides=sides)

    def surface(t, a):
        up = math.radians(-25 + 115 * (1 - (1 - t) ** 0.75))  # even over the dome
        lump = 1 + 0.06 * math.sin(3 * a % math.tau) + 0.05 * math.sin(5 * a % math.tau + 2 * t)
        r, h = w * 0.95 * math.cos(up) * lump, 0.4 + 0.54 * math.sin(up) * lump
        c, d = math.cos(a), math.sin(a)
        return (r * c, r * d, h), _unit(
            (c * math.cos(up) / w, d * math.cos(up) / w, math.sin(up) / 0.55)
        )

    s.cards(surface, cards, size, loose, repeat)
    if flower:
        s.blossoms(surface, *bloom)
    return s


def cone(wide, cards, size, loose=0.04, card="spray", repeat=1, flower=False):
    """A small conical conifer."""
    s, w = Shape(card), wide
    s.core([(w * 0.74, -0.05), (w * 0.88, 0.12), (w * 0.5, 0.52), (w * 0.1, 0.9)])

    def surface(t, a):
        h = 1 - math.sqrt(1 - t)  # even over the cone's face
        r, c, d = w * (1.02 - h) * min(1.0, 0.8 + 2 * h), math.cos(a), math.sin(a)
        return (r * c, r * d, 0.02 + 0.92 * h), _unit((c, d, w))

    s.cards(surface, cards, size, loose, repeat)
    return s


def fan(wide, cards, size=0.62, card="blades", flower=False, core=True):
    """Ornamental grass: cards that carry a fan of fine blades, upright in the middle, the outer
    ones bent outward and down. A low dark `core` keeps the ground from showing between their
    feet."""
    s, w = Shape(card), wide
    if core:
        s.core([(w * 0.2, -0.05), (w * 0.26, 0.08), (w * 0.12, 0.3)], sides=7)
    for i in sorted(range(cards), key=lambda i: i * 0.7548776662 % 1.0):
        k, a = (i + 0.5) / cards, i * GOLDEN + 0.5 * noise(i, 3)
        c, d, half = math.cos(a), math.sin(a), size / 2 * (0.85 + 0.3 * k)
        turn = 0.45 * noise(i, 7)  # the card stands a little across its way out
        p, q = -d * math.cos(turn) - c * math.sin(turn), c * math.cos(turn) - d * math.sin(turn)
        top, out = (1.0 - 0.42 * k * k) * (1 + 0.07 * noise(i, 2)), w * (0.12 + 0.8 * k)
        foot = w * (0.04 + 0.2 * k)
        path = [
            (foot, -0.02, 0.0),
            (foot + 0.16 * out, 0.42 * top, 0.4),
            (foot + 0.5 * out, 0.8 * top, 0.75),
            (foot + out, top, 1.0),
        ]
        v, n, uvs = [], [], []
        for r, h, u in path:
            for side in (-1, 1):
                v.append((r * c + side * half * p, r * d + side * half * q, h))
                n.append((c + 0.25 * noise(i, 4), d + 0.25 * noise(i, 5), 0.25 + 0.5 * k * u))
                uvs.append(((side + 1) / 2, u))
        f = [t for j in (0, 2, 4) for t in ((j, j + 1, j + 3), (j, j + 3, j + 2))]
        s.add(v, f, n, uvs=uvs)
    return s


def tuft(wide, blades, half, flower=False):
    """A tuft of broad leaves: strips that rise from one foot and arch outward, seen from both
    sides; `half` a leaf is so wide. A low core of the same green keeps the ground from showing."""
    s, w = Shape(), wide
    s.doubled = True
    s.core([(w * 0.25, -0.05), (w * 0.52, 0.16), (w * 0.42, 0.3), (w * 0.15, 0.44)], up=0.1)
    for i in range(blades):
        a, k = i * GOLDEN + 0.4 * noise(i, 3), (i + 0.5) / blades
        out, top = wide * (0.1 + 0.9 * k) * (1 + 0.2 * noise(i, 1)), 0.95 - 0.35 * k * k
        top *= 1 + 0.1 * noise(i, 2)
        c, d = math.cos(a), math.sin(a)
        path = [
            (0.1 * k, -0.06),
            (0.1 * k + 0.33 * out, 0.72 * top),
            (out, top * (1 - 0.3 * k * k)),
        ]
        v = []
        for (r, h), w in zip(path, (0.8 * half, half, 0.0), strict=True):
            for side in (-1, 1) if w else (0,):
                v.append((r * c - side * w * d, r * d + side * w * c, h))
        f = [(0, 1, 3), (0, 3, 2), (2, 3, 4)]
        n = [(0.55 * c + 0.3 * noise(i, 4), 0.55 * d + 0.3 * noise(i, 5), 0.8)] * 5
        s.add(v + v, f + [tuple(j + 5 for j in q[::-1]) for q in f], n + n)
    return s


def feathers(wide, blades, spikes, flower=False):
    """Feathered flowers (celosia): slim upright spindles over a tuft of leaves."""
    s = tuft(wide, blades, half=0.06)
    s.verts = [(x, y, 0.6 * z if z > 0 else z) for x, y, z in s.verts]
    for i in range(spikes):
        a, k = i * GOLDEN + 0.7, math.sqrt((i + 0.5) / spikes)
        c, d, out = math.cos(a), math.sin(a), 0.92 * wide * k
        x, y, top = out * c, out * d, 1.0 - 0.22 * k * k + 0.05 * noise(i, 7)
        thick, foot = 0.105 * (1 + 0.2 * noise(i, 8)), 0.38 * top
        ring = [math.tau * j / 4 + a for j in range(4)]
        v = [(0.9 * x, 0.9 * y, foot), (1.06 * x, 1.06 * y, top)]
        v += [(x + thick * math.cos(b), y + thick * math.sin(b), foot + 0.3 * top) for b in ring]
        sides = [(2 + j, 2 + (j + 1) % 4) for j in range(4)]
        f = [q for one, two in sides for q in ((0, two, one), (1, one, two))]
        n = [(0.0, 0.0, -0.4), (0.4 * c, 0.4 * d, 1.0)]
        n += [(math.cos(b) + 0.4 * c, math.sin(b) + 0.4 * d, 0.45) for b in ring]
        s.add(v, f, n, slot=int(flower))
    return s


def shape(look, tall=0, flower=False):
    """The geometry of one look, 1 m high. `tall`: 1 for a plant of TALL metres and more, 2 from
    HIGH metres on. `flower`: with blossoms (a round shrub, a cushion, feathered flowers)."""
    opt = {k: v for k, v in LOOKS[look].items() if k not in ("rgb", "make")}
    if tall and "cards" in opt and LOOKS[look]["make"] != "fan":
        opt |= dict(cards=2 * opt["cards"], size=0.8 * opt["size"], repeat=2 * int(tall))
    make = {"mound": mound, "cone": cone, "fan": fan, "tuft": tuft, "feathers": feathers}[
        LOOKS[look]["make"]
    ]
    s = make(**opt, flower=flower)
    top = max(v[2] for v in s.verts)
    s.verts = [(x, y, z / top if z > 0 else z) for x, y, z in s.verts]
    return s


def row(line, height, width, ground=lambda x, y: 0.0, twig=None):
    """A clipped hedge along `line` ([(x, y), ...], metres), its foot at `ground(x, y)`: a closed
    dark core (slot 1, solid) under twigs that lie close on its top, its sides and its ends. The
    core faces the sky a little on every side, so a gap between the twigs is deep green and not a
    black hole. A tall row has larger cards, each with four small twigs. `twig` is the side of a
    card in metres where nobody comes near: larger cards are fewer, and the twigs drawn on them
    stay about 0.3 m long."""
    size, repeat = (0.6, 2) if height >= TALL else (0.28, 1)
    if twig:
        size, repeat = twig, max(1, round(twig / 0.3))
    s, at = Shape("twig"), [(p[0], p[1]) for p in geom.resample(line, 2.0)]
    # the twigs stand off this section by about a third of their length
    half, top = max(0.1, width / 2 - 0.35 * size), height - 0.35 * size
    bevel = min(0.15, 0.3 * half, 0.3 * top)
    feet, run = [ground(*p) for p in at], [0.0]
    for a, b in zip(at, at[1:], strict=False):
        run.append(run[-1] + math.dist(a, b))
    sides = [geom.offset(at, half), geom.offset(at, -half)]
    out = [[(q[0] - p[0], q[1] - p[1]) for p, q in zip(at, e, strict=True)] for e in sides]

    def place(i, f, across, up, inside=0.0):
        """The point `f` of the way from place `i` of the line to the next, `across` the row (-1 to
        1, 1 on its left) and `up`; and the way out at that side."""
        j, e = min(i + 1, len(at) - 1), out[0 if across >= 0 else 1]
        mix = lambda a, b: a + (b - a) * f  # noqa: E731
        o = [mix(e[i][k], e[j][k]) for k in (0, 1)]
        far = abs(across) * (1 - inside / half)
        x, y = (mix(at[i][k], at[j][k]) + far * o[k] for k in (0, 1))
        return (x, y, mix(feet[i], feet[j]) + up), _unit((*o, 0.0))

    # the core, 5 cm in: sections joined one to the next, the foot in the ground
    k, h = 1 - bevel / half, top - 0.05
    section = [(1, -0.1), (1, h - bevel), (k, h), (-k, h), (-1, h - bevel), (-1, -0.1)]
    n, verts, normals = len(section), [], []
    for i in range(len(at)):
        for a, u in section:
            v, o = place(i, 0.0, a, u, inside=0.05)
            verts.append(v)
            normals.append((0.0, 0.0, 1.0) if abs(a) < 1 or u == h - bevel else (*o[:2], 0.5))
    faces = []
    for i in range(len(at) - 1):
        for j in range(n):
            a, b = i * n + j, i * n + (j + 1) % n
            faces += [(a, b + n, a + n), (a, b, b + n)]
    last = (len(at) - 1) * n
    faces += [(0, j + 1, j) for j in range(1, n - 1)]
    faces += [(last, last + j, last + j + 1) for j in range(1, n - 1)]
    s.add(verts, faces, normals, slot=1)

    # round the section: up one side, over the shoulders and the top, down the other side; the top
    # counts for more than it is wide, because a walker looks down on it in the sun
    pieces = [top - bevel, math.sqrt(2) * bevel, 3.6 * (half - bevel), math.sqrt(2) * bevel]
    pieces.append(pieces[0])
    girth, end = sum(pieces), 2 * half * top
    whole = girth * run[-1] + 2 * end
    low = 0.3 * size  # a twig grows up from its place: no tip over the clipped top
    brow = max(low, top - bevel - 0.45 * size)

    def surface(t, a):
        u, area = a / math.tau % 1.0, t * whole
        if area < end or area > whole - end:
            first = area < end
            i, up = (0, area / end) if first else (len(at) - 1, (whole - area) / end)
            p, o = place(i, 0.0, 2 * u - 1, low + (brow - low) * up)
            turn = 1.0 if (2 * u - 1 >= 0) == first else -1.0
            return p, (-turn * o[1], turn * o[0], 0.0)
        q, d = (area - end) / girth, u * girth
        i = max(0, min(bisect.bisect_right(run, q) - 1, len(at) - 2))
        f = (q - run[i]) / (run[i + 1] - run[i])
        j = 0
        while j < 4 and d > pieces[j]:
            d -= pieces[j]
            j += 1
        d /= pieces[j]
        slope = bevel / half
        across, up, flat, high = [
            (1.0, low + d * (brow - low), 1.0, 0.0),
            (1 - d * slope, top - bevel * (1.4 - d), 1.0, 1.0),
            ((1 - 2 * d) * (1 - slope), top - 0.02, 0.0, 1.0),
            (-1 + (1 - d) * slope, top - bevel * (0.4 + d), 1.0, 1.0),
            (-1.0, brow - d * (brow - low), 1.0, 0.0),
        ][j]
        p, o = place(i, f, across, up)
        lean = 0.3 * high  # on the top the twigs lie every way
        way = (flat * o[0] + lean * noise(a, 7), flat * o[1] + lean * noise(a, 8), high)
        return p, _unit(way)

    s.cards(surface, round(3.5 * whole / size**2), size, 0.04, repeat)
    return s


def _image(name, pixels):
    """A Blender image from an (h, w) or (h, w, 3) picture. The name (and the path it is known by)
    has the form the web exporter lets through; "Color" and "Opacity" tell it what each is."""
    import bpy
    import numpy as np

    im = bpy.data.images.get(name)
    if im is None:
        (h, w), rgba = pixels.shape[:2], np.ones((*pixels.shape[:2], 4), "f4")
        rgba[..., :3] = pixels if pixels.ndim == 3 else pixels[..., None]
        im = bpy.data.images.new(name, w, h, alpha=False)
        im.pixels.foreach_set(rgba.ravel())
        im.filepath_raw = f"//{name}"
        im.file_format = "PNG"
        im.pack()
    return im


def _picture(m, card, rgb):
    """Give the material the card's pictures: its colour times their tone, cut out by their
    coverage. The exporter reads the wanted mean colour from the material's viewport colour."""
    import leafcard

    nt = m.node_tree
    if any(n.type == "TEX_IMAGE" for n in nt.nodes):
        return
    tone, cover = leafcard.card(card)
    mean = float(tone[cover > 0.5].mean())
    colour_, holes = (nt.nodes.new("ShaderNodeTexImage") for _ in range(2))
    colour_.image = _image(f"authored_{card}_Color.png", tone)
    holes.image = _image(f"authored_{card}_Opacity.png", cover)
    holes.image.colorspace_settings.name = "Non-Color"
    mix, p = nt.nodes.new("ShaderNodeVectorMath"), nt.nodes["Principled BSDF"]
    mix.operation = "MULTIPLY"
    mix.inputs[1].default_value = tuple(min(1.0, c / mean) for c in rgb)
    nt.links.new(colour_.outputs["Color"], mix.inputs[0])
    nt.links.new(mix.outputs[0], p.inputs["Base Color"])
    nt.links.new(holes.outputs["Color"], p.inputs["Alpha"])


def _fill(name, s, mats):
    """A Blender mesh of the shape `s` with one material for each of its slots."""
    import bpy

    me = bpy.data.meshes.new(name)
    me.from_pydata(s.verts, [], s.faces)
    uv = me.uv_layers.new(name="UVMap")
    uv.data.foreach_set("uv", [c for f in s.faces for i in f for c in s.uvs[i]])
    for m in mats:
        me.materials.append(m)
    if len(mats) > 1:
        me.polygons.foreach_set("material_index", s.slots)
    me.polygons.foreach_set("use_smooth", [True] * len(me.polygons))
    me.normals_split_custom_set_from_vertices(s.normals)
    return me


def _mesh(look, tall, leaf, petal):
    """The shared mesh of one look with its own colours ("#rrggbb" or None)."""
    import bpy
    import kit

    name = "_".join(["SW_clump", look, *[[], ["tall"], ["high"]][tall]])
    name += "".join(f"_{c[1:]}" for c in (leaf, petal) if c)
    me = bpy.data.meshes.get(name)
    if me is not None:
        return me
    s = shape(look, tall, bool(petal))
    rgb, card = kit.srgb(leaf) if leaf else LOOKS[look]["rgb"], LOOKS[look].get("card")
    own = f"{leaf[1:]}_{card or 'blade'}" if leaf else look
    m = kit.mat("foliage", f"clump_{own}", rgb, rough=1.0)
    m.use_backface_culling = s.doubled
    if card:
        _picture(m, card, rgb)
    mats = [m]
    if petal:
        mats.append(kit.mat("foliage", f"blossom_{petal[1:]}", kit.srgb(petal), rough=0.9))
    return _fill(name, s, mats)


def hedge(name, line, ground, height, width, leaf=None, twig=None):
    """A clipped hedge (`row`) as one object, evergreen unless the plan gives its colour `leaf`
    ("#rrggbb"), with cards `twig` metres long. Its core is a material of its own: a walker goes
    through leaves, not through it. Species UNVERIFIED."""
    import bpy
    import kit

    (x0, y0), z0 = line[0][:2], ground(*line[0][:2])
    near = [(p[0] - x0, p[1] - y0) for p in line]
    s = row(near, height, width, lambda x, y: ground(x + x0, y + y0) - z0, twig)
    rgb = kit.srgb(leaf) if leaf else HEDGE
    m = kit.mat("foliage", f"clump_hedge_{leaf[1:] if leaf else 'evergreen'}", rgb, rough=1.0)
    _picture(m, "twig", rgb)
    core = kit.mat("foliage", "hedge_core", tuple(0.6 * c for c in HEDGE), rough=1.0)
    ob = bpy.data.objects.new(f"{name}_UNVERIFIED", _fill(f"{name}_UNVERIFIED", s, [m, core]))
    ob.location = (x0, y0, z0)
    kit.collection().objects.link(ob)
    return ob


def clump(name, at, angle, look="green", height=0.6, *, width=None, leaf=None, flower=None,
          unverified=True):  # fmt: skip
    """A bed plant of `look`, `height` metres high and `width` across (the look's own width when
    None). `leaf` and `flower` are colours: leaves of another colour than the look's, blossoms on a
    plant that has them. All plants of one look and colour share one mesh on purpose: the web export
    draws them as instances, which the viewer leaves out of collision."""
    import bpy
    import kit

    tall = (height >= TALL) + (height >= HIGH)
    me = _mesh(look, tall, colour(leaf), colour(flower, FLOWERS))
    side = height if width is None else width / (2 * LOOKS[look]["wide"])
    ob = bpy.data.objects.new(f"{name}_UNVERIFIED" if unverified else name, me)
    ob.location, ob.rotation_euler = at, (0, 0, math.radians(angle))
    ob.scale = (side, side, height)
    kit.collection().objects.link(ob)
    return ob
