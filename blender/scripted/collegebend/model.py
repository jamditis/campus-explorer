"""What stands round the substation above College Avenue: its two halls with their panels, and the
plain steel, transformers and cabinets of the switchyard and of the service yard below. The shapes
are pure geometry (tests/py/test_collegebend.py); the `build_` functions write them."""

import math

try:
    import kit
except ImportError:  # outside Blender: the tests use the pure part
    kit = None

MATERIALS = {
    "white": ("plaster", "kasser_wall", "#e6dfd1", 0.91, 0),
    "cream": ("plaster", "tv_transmitter_wall", "#c9c2b0", 0.92, 0),
    "red": ("metal", "uhall_red_brown", "#8a4739", 0.55, 0.1),
    "pale_roof": ("rubber", "uhall_white_membrane", "#c9cccd", 0.85, 0),
    "dark": ("metal", "service_dark_slot", "#39434b", 0.5, 0.15),
    "unit": ("metal", "tv_yard_white_unit", "#dfe1df", 0.55, 0.1),
    "grey": ("metal", "tv_yard_grey_steel", "#8d9599", 0.6, 0.3),
    "steel": ("metal", "yogi_stadium_galvanised_mast", "#a7acaf", 0.5, 0.5),
    "concrete": ("concrete", "curb_concrete", (0.40, 0.39, 0.37), 0.8, 0),
}


def mesh(pieces):
    """Several pieces [(material, points, faces)] as {material: (points, faces)}."""
    out = {}
    for key, verts, faces in pieces:
        v, f = out.setdefault(key, ([], []))
        f += [[i + len(v) for i in face] for face in faces]
        v += verts
    return out


def wall(a, b, foot, top, bays, frieze, skin, deep=0.14, slot=0.22):
    """One wall from corner `a` to `b` (its outside on the right), as pieces. Each bay [from, to],
    in metres along it, is a panel set back `deep` metres under the frieze that starts at the height
    `frieze`; a dark slot runs along its top. Between the bays the wall stands as piers."""
    long = math.dist(a, b)
    ux, uy = (b[0] - a[0]) / long, (b[1] - a[1]) / long

    def at(s, d, z):  # `d` metres behind the wall's face
        return (a[0] + ux * s - uy * d, a[1] + uy * s + ux * d, z)

    def flat(key, s0, s1, z0, z1, d=0.0):
        return (key, [at(s0, d, z0), at(s1, d, z0), at(s1, d, z1), at(s0, d, z1)], [(0, 1, 2, 3)])

    out = []
    s = 0.0
    for s0, s1 in bays:
        if s0 - s > 1e-6:
            out.append(flat(skin, s, s0, foot, frieze))
        out.append(flat(skin, s0, s1, foot, frieze - slot, deep))
        out.append(flat("dark", s0, s1, frieze - slot, frieze, deep))
        for side, (d0, d1) in ((s0, (0, deep)), (s1, (deep, 0))):  # the reveals look into the bay
            q = [at(side, d0, foot), at(side, d1, foot), at(side, d1, frieze), at(side, d0, frieze)]
            out.append((skin, q, [(0, 1, 2, 3)]))
        q = [at(s0, deep, frieze), at(s1, deep, frieze), at(s1, 0, frieze), at(s0, 0, frieze)]
        out.append((skin, q, [(0, 1, 2, 3)]))
        s = s1
    if long - s > 1e-6:
        out.append(flat(skin, s, long, foot, frieze))
    out.append(flat(skin, 0.0, long, frieze, top))
    return out


def grown(ring, d):
    """An anticlockwise four-cornered outline moved out by `d` metres on every side."""
    out = []
    for i, p in enumerate(ring):
        q, r = ring[i - 1], ring[(i + 1) % len(ring)]
        u = ((p[0] - q[0]) / math.dist(p, q), (p[1] - q[1]) / math.dist(p, q))
        v = ((r[0] - p[0]) / math.dist(p, r), (r[1] - p[1]) / math.dist(p, r))
        k = d / (u[0] * v[1] - u[1] * v[0])
        out.append((p[0] + (u[0] - v[0]) * k, p[1] + (u[1] - v[1]) * k))
    return out


def hall(plan):
    """A flat-roofed hall on the anticlockwise `ring`: four walls (`bays` for each, see wall()), a
    `coping` of its own colour that stands 6 cm proud and `cap` metres high, and the roof."""
    ring, top, cap = [tuple(p) for p in plan["ring"]], plan["top"], plan["cap"]
    out = []
    for i, bays in enumerate(plan["bays"]):
        a, b = ring[i], ring[(i + 1) % 4]
        out += wall(a, b, plan["foot"], top - cap, bays, plan["frieze"], plan["skin"])
    wide = grown(ring, 0.06)
    low, high = [(*p, top - cap) for p in wide], [(*p, top) for p in wide]
    ways = [(i, (i + 1) % 4, 4 + (i + 1) % 4, 4 + i) for i in range(4)]
    out.append((plan["coping"], low + high, ways))
    out.append((plan["coping"], [(*p, top - cap) for p in ring] + low,
                [(i, 4 + i, 4 + (i + 1) % 4, (i + 1) % 4)[::-1] for i in range(4)]))  # fmt: skip
    out.append((plan["roof"], high, [(0, 1, 2, 3)]))
    return out


def build_hall(plan, name):
    """The hall's shell as measured, and what is fixed to it (`things`: see build_yard)."""
    b = kit.Builder(name)
    for key, (verts, faces) in mesh(hall(plan)).items():
        b.faces(verts, faces, _mat(key))
    _things(b, plan)
    return [b.finish(weld=0.0, recalc=False)]


def build_yard(plan, name):
    """Plain things from boxes [x, y, foot, size along, size across, height, angle], rods [from,
    to, thickness] and pots [foot, top, radius], by material."""
    b = kit.Builder(name)
    _things(b, plan)
    return [b.finish(weld=0.0, recalc=False)]


def _things(b, plan):
    for key, rows in plan.get("boxes", {}).items():
        for x, y, z, along, across, high, angle in rows:
            b.box((x, y, z + high / 2), (along, across, high), _mat(key), angle)
    for key, rows in plan.get("rods", {}).items():
        for p, q, thick in rows:
            b.beam(p, q, thick, thick, _mat(key))
    for key, rows in plan.get("pots", {}).items():
        for p, q, r in rows:
            b.tube(p, q, r, _mat(key), 6)


def _mat(key):
    kind, name, rgb, rough, metal = MATERIALS[key]
    return kit.mat(kind, name, kit.srgb(rgb) if isinstance(rgb, str) else rgb, rough, metal)
