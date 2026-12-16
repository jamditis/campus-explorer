"""Build an isolated Valley Road curb study from the viewer's own triangles.

From the repo root, with the dependencies of tools/evidence/dump_tiles.mjs:
  node tools/evidence/dump_tiles.mjs /tmp/section 270 321 286 335
  blender -b -t 4 --factory-startup --python-exit-code 1 -P blender/valley_apron7.py -- /tmp/section

Use a fresh output directory for each study. No tile or maintained scene is written.
The July 2025 oblique view in #459 supports a low edge and continuous concrete walk.
UNVERIFIED: current conditions, reveal, cross slope and transition limits. The
two-centimetre target tests the silhouette, not an accessibility specification.
"""

import json
import struct
import sys
from pathlib import Path

import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree

TILE = "sw_streetspbpc_t_1_2.glb"
PLAN = Path(__file__).parent / "scripted/streets/network.json"


def frame():
    plan = json.loads(PLAN.read_text())
    apron = next(a for a in plan["areas"] if a["name"] == "apron_7")
    a, b, _, d = map(Vector, apron["ring"])
    if abs((b - a).length - 5.5) > 0.001:
        raise ValueError("Recheck entrance width")
    return (a + b) / 2, (b - a).normalized(), (d - a).normalized()


def section(folder):
    """Weld coincident corners within each layer, including curb hard edges."""
    entries = json.loads((folder / "tiles.json").read_text())["entries"]
    layers = {"curb": ({}, [], []), "ground": ({}, [], [])}
    with (folder / "tiles.bin").open("rb") as src:
        for part in entries:
            if part["tile"] != TILE:
                continue
            name = part["mesh"]
            kind = next(k for k in ("curb", "asphalt", "concrete", "lawn") if k in name)
            vertices, faces, kinds = layers["curb" if kind == "curb" else "ground"]
            src.seek(36 * part["offset"])
            for _ in range(part["tris"]):
                tri = list(struct.iter_unpack("<3f", src.read(36)))
                x, y, _z = zip(*tri, strict=True)
                if max(x) < 270 or min(x) > 286 or max(y) < 321 or min(y) > 335:
                    continue
                faces.append(tuple(vertices.setdefault(v, len(vertices)) for v in tri))
                kinds.append(kind)
    return layers


def lower(curb, ground, origin, along, across):
    """Only move crown pairs. Keep both ends and the embedded skirt fixed."""
    verts, faces, _ = ground
    tree = BVHTree.FromPolygons(list(verts), faces, all_triangles=True)
    points = list(curb[0])
    columns = {}
    for idx, (x, y, z) in enumerate(points):
        delta = Vector((x, y)) - origin
        if abs(delta.dot(along)) < 2.75 and -1.7 < delta.dot(across) < -1.4:
            columns.setdefault((x, y), []).append((z, idx))
    if len(columns) != 6:
        raise ValueError("Expected three front/back pairs; inspect the new tessellation")
    changes = []
    for (x, y), levels in columns.items():
        (base, _), (top, idx) = sorted(levels)
        hit = tree.ray_cast(Vector((x, y, top + 1)), Vector((0, 0, -1)))[0]
        if hit is None or not base < hit.z or not 0.12 < top - hit.z < 0.18:
            raise ValueError("Unexpected curb section")
        points[idx] = (x, y, hit.z + 0.02)
        changes.append((top - hit.z, idx))
    print("Source reveals (m), vertex IDs:", sorted(changes))
    # Probe between the stations too: a raised or dipping pavement triangle
    # could swallow the cap even when its corners have enough clearance.
    cap = BVHTree.FromPolygons(points, curb[1], all_triangles=True)
    gaps = []
    down = Vector((0, 0, -1))
    for step in range(-14, 15):
        for offset in (-1.59, -1.525, -1.46):
            ray = (origin + along * (step / 10) + across * offset).to_3d()
            ray.z = 110
            crown, pavement = (mesh.ray_cast(ray, down)[0] for mesh in (cap, tree))
            if crown is None or pavement is None:
                raise ValueError("Missing surface in the crossing")
            gaps.append(crown.z - pavement.z)
    print("Central reveals (m):", len(gaps), min(gaps), max(gaps))
    if not 0 < min(gaps) <= max(gaps) < 0.04:
        raise ValueError("Inspect the clearance over the central crossing")
    return points


def surface(name, layer, materials):
    verts, faces, kinds = layer
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata(list(verts), [], faces)
    mesh.update()
    for key in dict.fromkeys(kinds):
        mesh.materials.append(materials[key])
    for face, kind in zip(mesh.polygons, kinds, strict=True):
        face.material_index = mesh.materials.find(materials[kind].name)
    if mesh.validate() or any(p.area < 1e-9 for p in mesh.polygons):
        raise ValueError("Invalid section")
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.scene.collection.objects.link(obj)
    return obj


def run(folder):
    if bpy.data.filepath or not bpy.app.background:
        raise RuntimeError("Use a fresh headless factory scene")
    output = folder / "apron7_UNVERIFIED"
    output.mkdir()
    layers = section(folder)
    origin, along, across = frame()
    curb = layers["curb"]
    revised = lower(curb, layers["ground"], origin, along, across)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.render.engine = "CYCLES"
    scene.cycles.samples = 10
    scene.cycles.use_denoising = False
    scene.render.resolution_x, scene.render.resolution_y = 960, 540
    scene.render.resolution_percentage = 100
    scene.world = bpy.data.worlds.new("Soft sky")
    scene.world.color = (0.65,) * 3
    # Neutral study materials stand in for the viewer's textured pavement.
    materials = {}
    for key, rgb in {
        "asphalt": (0.12, 0.12, 0.13), "concrete": (0.44, 0.43, 0.40),
        "curb": (0.40, 0.39, 0.37), "lawn": (0.31, 0.36, 0.18),
    }.items():
        mat = bpy.data.materials.new(key)
        mat.diffuse_color = (*rgb, 1)
        materials[key] = mat
    surface("Valley_ground_UNVERIFIED", layers["ground"], materials)
    obj = surface("Valley_curb_UNVERIFIED", curb, materials)
    normals = [p.normal.copy() for p in obj.data.polygons]
    bpy.ops.object.light_add(type="SUN", rotation=(0.45, -0.6, -0.5))
    bpy.context.object.data.energy = 2
    bpy.context.object.data.angle = 0.18
    bpy.ops.object.camera_add()
    cam = scene.camera = bpy.context.object
    cam.data.lens = 34
    target = (origin - 1.525 * across).to_3d()
    target.z = 103.84
    for stage in ("before", "after"):
        if stage == "after":
            for v, co in zip(obj.data.vertices, revised, strict=True):
                v.co = co
            obj.data.update()
            for p, n in zip(obj.data.polygons, normals, strict=True):
                if p.normal.dot(n) <= 0 or p.area < 1e-9:
                    raise ValueError("Inverted or collapsed curb triangle")
        for view, s, t, h in (("air", 0, -0.2, 8), ("eye", -3.1, -4.6, 1.6)):
            cam.location = target + (s * along + t * across).to_3d() + Vector((0, 0, h))
            cam.rotation_euler = (target - cam.location).to_track_quat("-Z", "Y").to_euler()
            scene.render.filepath = str(output / f"{stage}-{view}.png")
            bpy.ops.render.render(write_still=True)
    print("Curb triangles:", len(obj.data.polygons))
    bpy.ops.wm.save_as_mainfile(filepath=str(output / "section.blend"))


if __name__ == "__main__":
    run(Path(sys.argv[sys.argv.index("--") + 1]).resolve())
