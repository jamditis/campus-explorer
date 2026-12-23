"""The Kasser Theater without its two arcades as meshes: every part of parts.py as one object, in
its place and its materials."""

import kit
from kasseraccess import terrace

from .parts import MATERIALS, parts


def build(plan, name):
    base = name.removesuffix("_UNVERIFIED")
    m = {
        key: kit.mat(kind, label, kit.srgb(colour), rough, metal=metal)
        for key, (kind, label, colour, rough, metal) in MATERIALS.items()
    }

    def at(s, u, z):
        return (*terrace.place(plan, s, u), z)

    made = []
    for label, pieces, rods in parts(plan):
        b = kit.Builder(base + label)
        for key, faces in pieces:
            *smooth, key = key.split()
            for ring in faces:
                b.faces([at(*p) for p in ring], [range(len(ring))], m[key], smooth=bool(smooth))
        for foot, head in rods:
            b.tube(at(*foot), at(*head), 0.008, m["bronze"], sides=6)
        obj = b.finish(recalc=False)
        obj["tile"] = "kassertheater"
        made.append(obj)
    return made
