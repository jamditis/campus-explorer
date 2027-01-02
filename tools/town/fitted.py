"""The furniture and partitions of Montclair's interiors (blender/scripted: interior.py, fitout.py)
in a town's rooms. Those modules give their shapes to Blender through kit.Builder; here a stand-in
of `kit` puts the same shapes into a mesh.Mesh, so that no Blender is needed and both places have
one set of tables, shelves and doors.

  floor(m, at, plan)   a floor as rooms.py of blender/scripted reads it, in a frame of its own:
                       `at(x, y)` gives the place in the town's frame. Keys that the plan leaves
                       out get an empty list
  parts(m, at, z, sets)  only the sets of a `fitout` list, on a floor at the height `z`

blender/scripted and tools/town both have modules named rooms, letters and others. So the modules
load once with their own folder first, and sys.modules is then as it was."""

import importlib
import math
import sys
from pathlib import Path
from types import ModuleType, SimpleNamespace

import looks

SCRIPTED = Path(__file__).resolve().parents[2] / "blender" / "scripted"
# a kind of kit.KINDS -> the category of its picture (viewer/surfaces.js); none: plain colour
CATS = {
    "asphalt": "asphalt", "brick": "brick", "concrete": "concrete", "glass": "glass",
    "metal": "metal", "plaster": "plaster", "stone": "stone", "wood": "wood",
}  # fmt: skip
NAMED = {
    "books": "stone_books",
    "carpet": "stone_carpet",
    "loops": "stone_loops",
    "terrazzo": "stone_terrazzo",
}
LAMP = "#f6f7fb"  # lit at all hours: viewer/lamp-math.js alwaysLit knows it by its name


def finish(kind, colour):
    """The material of a mesh.Mesh for a kind of kit.KINDS in a colour."""
    if kind in NAMED:
        return ("stone", f"SW_{NAMED[kind]}_interior_{colour[1:]}", colour)
    if colour == LAMP:
        return ("", f"SW_coat_interior_{colour[1:]}", colour)
    if kind == "glass":
        return ("glass", "SW_glass_interior_partition", colour)
    return looks.paint(colour, CATS[kind]) if kind in CATS else ("", "trim_" + colour[1:], colour)


class _Builder:
    """What interior.py asks of kit.Builder."""

    to = None  # (mesh, at) of the floor that is drawn

    def __init__(self, name):
        self.name, self.mats = name, []

    def faces(self, verts, faces, material, smooth=False):
        m, at = self.to
        self.mats.append(material)
        pts = [(*at(v[0], v[1]), v[2]) for v in verts]
        if not smooth:
            for f in faces:
                m.poly([pts[i] for i in f], material)
            return
        normals = [[0.0, 0.0, 0.0] for _ in pts]
        for f in faces:
            a = pts[f[0]]
            for i, j in zip(f[1:], f[2:], strict=False):
                u, v = ([q[k] - a[k] for k in range(3)] for q in (pts[i], pts[j]))
                n = (u[1] * v[2] - u[2] * v[1], u[2] * v[0] - u[0] * v[2],
                     u[0] * v[1] - u[1] * v[0])  # fmt: skip
                for q in f:
                    for k in range(3):
                        normals[q][k] += n[k]
        unit = [tuple(c / (math.hypot(*n) or 1.0) for c in n) for n in normals]
        tris = [(f[0], i, j) for f in faces for i, j in zip(f[1:], f[2:], strict=False)]
        m.tris(pts, tris, material, unit)

    def finish(self, **_):
        return self.name


def _load():
    kit = ModuleType("kit")
    kit.Builder, kit.srgb = _Builder, lambda colour: colour
    kit.mat = lambda kind, name, colour, **_: finish(kind, colour)
    vectors, turns = ModuleType("mathutils"), ModuleType("mathutils.geometry")
    vectors.Vector = turns.tessellate_polygon = None  # only the words of writing.py need them
    ours = {"kit": kit, "mathutils": vectors, "mathutils.geometry": turns,
            "building": ModuleType("building")}  # fmt: skip
    names = {p.stem for p in SCRIPTED.glob("*.py")} | set(ours)
    kept = {n: sys.modules.pop(n) for n in names if n in sys.modules}
    sys.modules.update(ours)
    sys.path.insert(0, str(SCRIPTED))
    try:
        return SimpleNamespace(
            **{n: importlib.import_module(n) for n in ("interior", "fitout", "rounded")}
        )
    finally:
        sys.path.remove(str(SCRIPTED))
        for n in names:
            sys.modules.pop(n, None)
        sys.modules.update(kept)


shared = _load()
EMPTY = ("keep_out", "walls", "slabs", "blocks", "solids", "rooms", "items", "fitout")


def floor(m, at, plan):
    _Builder.to = (m, at)
    try:
        shared.interior.floor(shared.fitout.furnish({k: [] for k in EMPTY} | plan))
    finally:
        _Builder.to = None


def parts(m, at, z, sets, name="room"):
    floor(m, at, {"name": name, "floor": z, "ceiling": z + 3, "outline": [], "fitout": sets})
