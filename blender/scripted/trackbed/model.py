"""Meshes of the railway: the bed with its ties (bed.py), the supports of the overhead line and the
retaining wall, from the measured numbers in bed.json, line.json."""

import kit
import layout
from trackbed import bed

STEEL = ("metal", "yogi_stadium_galvanised_mast", "#a7acaf", 0.5, 0.5)
CONCRETE = ("concrete", "curb_concrete", (0.40, 0.39, 0.37), 0.8, 0.0)
TIES = {
    "concrete_worn_base": ("concrete_worn", "base", (0.28, 0.25, 0.2), 0.85, 0.0),
    "ties_dusty": ("concrete", "ties_dusty", "#78726a", 0.9, 0.0),
    "pole_creosote": ("wood", "pole_creosote", "#5a4632", 0.8, 0.0),
}


def _mat(kind, name, rgb, rough, metal):
    return kit.mat(kind, name, kit.srgb(rgb) if isinstance(rgb, str) else rgb, rough, metal)


def build_bed(plan, name):
    """The gravel and the ties in one mesh. The word "ballast" in its name keeps the site build
    from pressing it under paving (pave.mjs), "ties" the ties from being taken for paving."""
    b = kit.Builder(name)
    gravel = dict(kind="gravel", colour=plan["ballast"])
    verts, faces = bed.surface(plan)
    b.faces(verts, faces, kit.mat("gravel", layout.tone(gravel), kit.srgb(plan["ballast"]), 0.95))
    mats = {k: _mat(*TIES[k]) for k in {of for of, _ in bed.ties(plan)}}
    for of, corners in bed.ties(plan):
        b.faces(corners, [(0, 1, 2, 3)], mats[of])
    return [b.finish(weld=0.0, recalc=False)]


def _post(b, foot, top, way, steel, stone, size=0.3):
    """A wide-flange post on its concrete footing; its flanges face along `way`."""
    x, y, z = foot
    ux, uy = way
    b.beam((x, y, z - 0.4), (x, y, z + 0.2), 0.75, 0.75, stone)
    for d in (-1, 1):
        q = (x + ux * d * size / 2, y + uy * d * size / 2)
        _plate(b, q, (-uy, ux), z + 0.2, top, size, 0.025, steel)
    _plate(b, (x, y), (ux, uy), z + 0.2, top, size, 0.02, steel)


def _plate(b, at, way, z0, z1, wide, thick, material):
    """An upright plate `wide` along `way`, closed on its four sides and on top."""
    (x, y), (ux, uy) = at, way
    p = [
        (x + ux * i * wide / 2 - uy * j * thick / 2, y + uy * i * wide / 2 + ux * j * thick / 2)
        for i, j in ((-1, -1), (1, -1), (1, 1), (-1, 1))
    ]
    verts = [(*q, z0) for q in p] + [(*q, z1) for q in p]
    sides = [(i, (i + 1) % 4, 4 + (i + 1) % 4, 4 + i) for i in range(4)]
    b.faces(verts, [*sides, (4, 5, 6, 7)], material)


def _wire(b, line, material, radius=0.012):
    for p, q in zip(line, line[1:], strict=False):
        b.tube(p, q, radius, material, 3, caps=False)


def build_line(plan, name):
    """The supports of the overhead line and the wires they carry. `posts` [foot, top, way];
    `beams` [from, to, width, depth]; `rods` [from, to, thickness]; `pots`, the insulators
    [foot, top, radius]; `boxes` (the signals' heads) and `grates` (the gantries' walkways)
    [centre, size, angle]; `wires`, lines."""
    steel, stone = _mat(*STEEL), _mat(*CONCRETE)
    dark = kit.mat("metal", "signal_black", kit.srgb("#26282a"), 0.6, 0.2)
    b = kit.Builder(name)
    for foot, top, way in plan["posts"]:
        _post(b, foot, top, way, steel, stone)
    for p, q, wide, deep in plan["beams"]:
        b.beam(p, q, wide, deep, steel)
    for p, q, thick in plan["rods"]:
        b.beam(p, q, thick, thick, steel)
    for p, q, r in plan["pots"]:
        b.tube(p, q, r, stone, 6)
    for centre, size, angle in plan["boxes"]:
        b.box(centre, size, dark, angle)
    for centre, size, angle in plan.get("grates", []):
        b.box(centre, size, steel, angle)
    out = [b.finish(weld=0.0)]
    if plan.get("wires"):
        b = kit.Builder(name.removesuffix("_UNVERIFIED") + "_wires_UNVERIFIED")
        for line in plan["wires"]:
            _wire(b, line, steel)
        out.append(b.finish(weld=0.0, recalc=False))
    return out


def build_wall(plan, name):
    """A concrete retaining wall: `line` [x, y, foot, top] along its middle, `width`."""
    b, stone, w = kit.Builder(name), _mat(*CONCRETE), plan["width"] / 2
    line = plan["line"]
    rows = []
    for i, (x, y, foot, top) in enumerate(line):
        p, q = line[max(0, i - 1)], line[min(len(line) - 1, i + 1)]
        dx, dy = q[0] - p[0], q[1] - p[1]
        d = (dx * dx + dy * dy) ** 0.5
        nx, ny = -dy / d * w, dx / d * w  # to the left of the way along the wall
        rows.append(
            [(x + nx, y + ny, foot), (x + nx, y + ny, top), (x - nx, y - ny, top),
             (x - nx, y - ny, foot)]
        )  # fmt: skip
    verts = [p for row in rows for p in row]
    faces = [
        (4 * i + k, 4 * i + 4 + k, 4 * i + 5 + k, 4 * i + 1 + k)
        for i in range(len(rows) - 1)
        for k in range(3)
    ]
    faces += [(0, 1, 2, 3), tuple(4 * (len(rows) - 1) + k for k in (3, 2, 1, 0))]
    b.faces(verts, faces, stone)
    return [b.finish(weld=0.0)]
