"""The parts of a measured building as mesh objects, in their place and their materials."""

import kit
from ground import sheet_material, sheet_uvs


def painted(plan):
    """What shows the paint of a plan entry (its `markings`, drawn by paint.py on one sheet over its
    `ring`): the material and the sheet, for `objects`."""
    return sheet_material("concrete", plan["sheets"][0], plan["image_dir"]), plan["sheets"][0]


def objects(parts, materials, at, tile, paint=None):
    """One mesh object for each part, (name, [(material key, faces), ...], rods).

    A key that starts with "round " is shaded smooth. `rods` are thin round bars, (material key,
    radius, foot, head). `materials` is {key: (kind, name, colour, roughness, metal)}, with a sixth
    value under 1 for what one sees through, as wire mesh; `at` gives a point (s, u, z) its place in
    the model, and `tile` is the area's name for the export. `paint` is {key: painted(plan)}: faces
    of that key show the plan's paint, mapped straight down on them.
    """
    paint = paint or {}
    m = {
        key: kit.mat(kind, label, kit.srgb(colour), rough, metal, *clear)
        for key, (kind, label, colour, rough, metal, *clear) in materials.items()
    } | {key: material for key, (material, _) in paint.items()}
    made = []
    for name, pieces, rods in parts:
        b = kit.Builder(name)
        for key, faces in pieces:
            *smooth, key = key.split()
            for ring in faces:
                b.faces([at(*p) for p in ring], [range(len(ring))], m[key], smooth=bool(smooth))
        for key, radius, foot, head in rods:
            b.tube(at(*foot), at(*head), radius, m[key], sides=6)
        for key in {key.split()[-1] for key, _ in pieces} & paint.keys():
            sheet_uvs(b, *paint[key])
        obj = b.finish(recalc=False)
        obj["tile"] = tile
        made.append(obj)
    return made
