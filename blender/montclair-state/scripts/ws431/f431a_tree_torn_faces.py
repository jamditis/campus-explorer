# sbx-cebase: delete torn branch faces in the tree prototypes.
#
# Coordinator, Dec. 19: big dark flat triangles in tree crowns, across the campus. The tree prototypes (meshes used by
# objects in Trees* collections, instanced in the tiles) were checked for bark faces with an edge far longer than the
# mesh's median edge. Two have them: Tree_LondonPlane_LOD1_v2Oct (94 faces, edges up to 10.6 m) and
# Tree_WhitePine_LOD1.001 (212 faces, up to 4.0 m). A branch in these meshes is a thin tube with short edges, so a
# bark face spanning metres is a stitch between two branch ends that should not exist. Only faces in the crown
# (centroid above a quarter of the tree's height) are deleted, so a trunk's long faces stay. Loose vertices go too.
# DRY=1 only prints what it would delete.
import os
import bmesh
import bpy

TAG = "FCB_TREES"
DRY = os.environ.get("DRY") == "1"
protos = {}
for o in bpy.data.objects:
    if o.type == "MESH" and any(c.name.startswith("Trees") for c in o.users_collection):
        protos.setdefault(o.data.name, o)
total = 0
for mn, o in sorted(protos.items()):
    me = o.data
    bark = {i for i, s in enumerate(o.material_slots) if s.material and any(k in s.material.name for k in ("Bark", "bark", "Branch"))}
    if not bark:
        continue
    bm = bmesh.new()
    bm.from_mesh(me)
    el = sorted(e.calc_length() for e in bm.edges)
    med = el[len(el) // 2] if el else 0
    zs = [v.co.z for v in bm.verts]
    z0, z1 = min(zs), max(zs)
    crown = z0 + 0.25 * (z1 - z0)
    lim = max(0.6, 8 * med)
    kill = [f for f in bm.faces if f.material_index in bark and f.calc_center_median().z > crown
            and max(e.calc_length() for e in f.edges) > lim]
    if kill:
        area = sum(f.calc_area() for f in kill)
        print(TAG, mn, "users", me.users, "faces", len(bm.faces), "delete", len(kill), "area", round(area, 1),
              "max edge", round(max(max(e.calc_length() for e in f.edges) for f in kill), 2), "limit", round(lim, 2))
        total += len(kill)
        if not DRY:
            bmesh.ops.delete(bm, geom=kill, context="FACES")
            loose = [v for v in bm.verts if not v.link_faces]
            bmesh.ops.delete(bm, geom=loose, context="VERTS")
            bm.to_mesh(me)
            me.update()
    bm.free()
print(TAG, "deleted" if not DRY else "would delete", total, "faces in", len(protos), "prototypes")
