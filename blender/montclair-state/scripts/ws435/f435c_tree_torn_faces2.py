# sbx-cebase: second pass on torn bark faces in the tree prototypes (after ws431's f431a).
#
# Coordinator, Dec. 19: a few trees still show large torn bark triangles (dk_e_eye, by Dickson Hall). f431a removed
# bark faces with an edge over 8 times the mesh's median edge. The faces left are stitches a little shorter than that,
# that still span far more than a branch face: a bark face is deleted when it sits above a fifth of the tree's height,
# its longest edge is over max(0.4 m, 5 x median edge) and its area over max(0.05 m2, 40 x the median bark face).
# Thin twigs have long but narrow faces, so the area test leaves them. The trunk is left alone: below a fifth of the
# height, any face that reaches into the bottom tenth (the honey locust's trunk is a few faces 13 m long), and any
# face whose corners all lie within 2.5 trunk radii of the trunk's axis (read from the bottom 5%). Loose vertices go too.
# DRY=1 only prints what it would delete.
import os

import bmesh
import bpy

TAG = "FCB_TREES2"
DRY = os.environ.get("DRY") == "1"
protos = {}
for ob in bpy.data.objects:
    if ob.type == "MESH" and any(c.name.startswith("Trees") for c in ob.users_collection):
        protos.setdefault(ob.data.name, ob)
total = 0
for mn, ob in sorted(protos.items()):
    me = ob.data
    bark = {i for i, s in enumerate(ob.material_slots)
            if s.material and any(k in s.material.name for k in ("Bark", "bark", "Branch"))}
    if not bark:
        continue
    bm = bmesh.new()
    bm.from_mesh(me)
    bf = [fc for fc in bm.faces if fc.material_index in bark]
    if not bf:
        bm.free()
        continue
    areas = sorted(fc.calc_area() for fc in bf)
    med_a = areas[len(areas) // 2]
    edges = sorted(e.calc_length() for e in bm.edges)
    med_e = edges[len(edges) // 2]
    zs = [v.co.z for v in bm.verts]
    z0, z1 = min(zs), max(zs)
    low = z0 + 0.2 * (z1 - z0)
    # the trunk: vertices in the bottom 5% give its axis and radius; faces near that axis are trunk, not stitches
    foot = [v.co for v in bm.verts if v.co.z < z0 + 0.05 * (z1 - z0)] or [v.co for v in bm.verts]
    ax = sum(c.x for c in foot) / len(foot)
    ay = sum(c.y for c in foot) / len(foot)
    rad = max(0.15, max(((c.x - ax) ** 2 + (c.y - ay) ** 2) ** 0.5 for c in foot))
    lim_e, lim_a = max(0.4, 5 * med_e), max(0.05, 40 * med_a)
    kill = []
    for fc in bf:
        if fc.calc_center_median().z <= low:
            continue
        if min(v.co.z for v in fc.verts) < z0 + 0.1 * (z1 - z0):
            continue  # reaches the ground: part of a trunk built from a few long faces (honey locust)
        if all(((v.co.x - ax) ** 2 + (v.co.y - ay) ** 2) ** 0.5 < 2.5 * rad for v in fc.verts):
            continue
        ln = max(e.calc_length() for e in fc.edges)
        if ln <= lim_e:
            continue
        ar = fc.calc_area()
        if ar > lim_a:
            kill.append(fc)
    if kill:
        print(TAG, mn, "users", me.users, "bark faces", len(bf), "delete", len(kill),
              "area", round(sum(fc.calc_area() for fc in kill), 1))
        total += len(kill)
        if not DRY:
            bmesh.ops.delete(bm, geom=kill, context="FACES")
            loose = [v for v in bm.verts if not v.link_faces]
            bmesh.ops.delete(bm, geom=loose, context="VERTS")
            bm.to_mesh(me)
            me.update()
    bm.free()
print(TAG, "deleted" if not DRY else "would delete", total, "faces in", len(protos), "prototypes")
