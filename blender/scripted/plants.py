"""Bed plants: low shrubs, small conifers, tufts and ornamental grasses, one shared mesh per look.

The shapes are plain lists of vertices, faces, normals and texture places (no Blender in them, so
they are tested), 1 m high; `clump` makes the mesh once per file and places it scaled by the plant's
height. A shrub is a closed dark core with twigs standing off its surface: cards that carry the
drawn pictures of leafcard.py. The core's normals point down, so no sun reaches it and it reads as
the shade inside the plant; a card's normal follows the plant's round shape, which shades it as a
whole and not card by card. Species UNVERIFIED.
"""

import math
import re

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
    "grass": dict(rgb=(0.07, 0.1, 0.03), make="tuft", wide=0.7, blades=54),
    "straw": dict(rgb=(0.38, 0.29, 0.15), make="tuft", wide=0.5, blades=54, plumes=9),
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
    "plume": dict(rgb=(0.06, 0.1, 0.03), make="feathers", wide=0.5, blades=20, spikes=17),
    "broad": dict(rgb=(0.05, 0.075, 0.02), make="tuft", wide=0.5, blades=22, half=0.09),
}
SOLID = {"twig": (0.3, 0.19), "spray": (0.5, 0.2)}  # a covered place in the picture: the core's

TALL = 1.7  # metres: from here on a plant has twice the cards, each with four small twigs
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
    wide, cards, size, loose=0.1, card="twig", repeat=1, bloom=(80, 0.075, 0.45, 0.05), flower=False
):
    """A round shrub: a dome widest over the ground. `bloom`: how many blossoms a flowering one
    carries, their size, how far up they begin and how far they stand off."""
    s, w = Shape(card), wide
    s.core([(w * 0.74, -0.05), (w * 0.88, 0.3), (w * 0.76, 0.62), (w * 0.4, 0.86)])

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


def tuft(wide=0.7, blades=54, plumes=0, half=0.02, flower=False):
    """Ornamental grass: blades that rise from one foot and arch outward, seen from both sides;
    `half` a blade is so wide. A low core of the same green keeps the ground from showing."""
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
    for i in range(plumes):  # a feathered head on a stalk that the blades hide
        a, out = i * GOLDEN + 0.5, wide * (0.1 + 0.5 * i / plumes)
        c, d, z = math.cos(a), math.sin(a), 0.74 + 0.08 * noise(i, 6)
        x, y = out * c, out * d
        ring = [(x + 0.03 * math.cos(b), y + 0.03 * math.sin(b), z + 0.1) for b in (0.0, 2.1, 4.2)]
        v = [(0.5 * x, 0.5 * y, 0.35), *ring, (x * 1.25, y * 1.25, z + 0.34)]
        f = [(0, 2, 1), (0, 3, 2), (0, 1, 3), (1, 2, 4), (2, 3, 4), (3, 1, 4)]
        s.add(v, f, [(c, d, 0.6)] * 5)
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


def shape(look, tall=False, flower=False):
    """The geometry of one look, 1 m high. `tall`: for a plant of TALL metres and more. `flower`:
    with blossoms (a round shrub, a cushion, feathered flowers)."""
    opt = {k: v for k, v in LOOKS[look].items() if k not in ("rgb", "make")}
    if tall and "cards" in opt:
        opt |= dict(cards=2 * opt["cards"], size=0.8 * opt["size"], repeat=2)
    make = {"mound": mound, "cone": cone, "tuft": tuft, "feathers": feathers}[LOOKS[look]["make"]]
    s = make(**opt, flower=flower)
    top = max(v[2] for v in s.verts)
    s.verts = [(x, y, z / top if z > 0 else z) for x, y, z in s.verts]
    return s


def _image(name, pixels):
    """A Blender image from an (n, n) or (n, n, 3) picture. The name (and the path it is known by)
    has the form the web exporter lets through; "Color" and "Opacity" tell it what each is."""
    import bpy
    import numpy as np

    im = bpy.data.images.get(name)
    if im is None:
        n, rgba = pixels.shape[0], np.ones((*pixels.shape[:2], 4), "f4")
        rgba[..., :3] = pixels if pixels.ndim == 3 else pixels[..., None]
        im = bpy.data.images.new(name, n, n, alpha=False)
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


def _mesh(look, tall, leaf, petal):
    """The shared mesh of one look with its own colours ("#rrggbb" or None)."""
    import bpy
    import kit

    name = "_".join(["SW_clump", look, *(["tall"] if tall else [])])
    name += "".join(f"_{c[1:]}" for c in (leaf, petal) if c)
    me = bpy.data.meshes.get(name)
    if me is not None:
        return me
    s, me = shape(look, tall, bool(petal)), bpy.data.meshes.new(name)
    me.from_pydata(s.verts, [], s.faces)
    rgb, card = kit.srgb(leaf) if leaf else LOOKS[look]["rgb"], LOOKS[look].get("card")
    own = f"{leaf[1:]}_{card or 'blade'}" if leaf else look
    m = kit.mat("foliage", f"clump_{own}", rgb, rough=1.0)
    m.use_backface_culling = s.doubled
    if card:
        _picture(m, card, rgb)
        uv = me.uv_layers.new(name="UVMap")
        uv.data.foreach_set("uv", [c for f in s.faces for i in f for c in s.uvs[i]])
    me.materials.append(m)
    if petal:
        me.materials.append(kit.mat("foliage", f"blossom_{petal[1:]}", kit.srgb(petal), rough=0.9))
        me.polygons.foreach_set("material_index", s.slots)
    me.polygons.foreach_set("use_smooth", [True] * len(me.polygons))
    me.normals_split_custom_set_from_vertices(s.normals)
    return me


def clump(name, at, angle, look="green", height=0.6, *, width=None, leaf=None, flower=None,
          unverified=True):  # fmt: skip
    """A bed plant of `look`, `height` metres high and `width` across (the look's own width when
    None). `leaf` and `flower` are colours: leaves of another colour than the look's, blossoms on a
    plant that has them. All plants of one look and colour share one mesh on purpose: the web export
    draws them as instances, which the viewer leaves out of collision."""
    import bpy
    import kit

    me = _mesh(look, height >= TALL, colour(leaf), colour(flower, FLOWERS))
    side = height if width is None else width / (2 * LOOKS[look]["wide"])
    ob = bpy.data.objects.new(f"{name}_UNVERIFIED" if unverified else name, me)
    ob.location, ob.rotation_euler = at, (0, 0, math.radians(angle))
    ob.scale = (side, side, height)
    kit.collection().objects.link(ob)
    return ob
