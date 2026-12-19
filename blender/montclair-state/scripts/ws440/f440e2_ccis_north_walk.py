# ccis_north_walk.py (hlo-ceccis): the paved walk at the CCIS north entrance.
# The photos show a broad concrete walk along the whole north end, right up to the doors, joined by the paths from the
# north. The model had lawn at the door and loose ends of those paths. One slab, draped on the ground, joins them.
# Run after ccis_building.py.
import math

import bmesh
import bpy
from mathutils import Vector

MAT = "QT_walk_concrete_joints_UNVERIFIED"         # the same concrete as the paths it joins
for n in ("CCIS_building",):
    if n not in bpy.data.objects:
        raise SystemExit("ccis_north_walk: object missing: " + n)
if MAT not in bpy.data.materials:
    raise SystemExit("ccis_north_walk: material missing: " + MAT)

# ground height over 138 m: rows x = 12, 14 .. 52, columns y = 234, 236 .. 256 (read from the model's ground, smoothed)
GZ = ((0.66, 0.66, 0.66, 0.66, 0.66, 0.65, 0.60, 0.60, 0.66, 0.66, 0.59, 0.39),
      (0.66, 0.66, 0.66, 0.66, 0.66, 0.66, 0.62, 0.58, 0.60, 0.61, 0.56, 0.41),
      (0.66, 0.66, 0.66, 0.66, 0.66, 0.65, 0.63, 0.59, 0.58, 0.58, 0.51, 0.41),
      (0.66, 0.66, 0.66, 0.66, 0.66, 0.66, 0.64, 0.59, 0.58, 0.59, 0.53, 0.46),
      (0.66, 0.66, 0.66, 0.66, 0.66, 0.66, 0.65, 0.58, 0.60, 0.62, 0.60, 0.58),
      (0.66, 0.66, 0.66, 0.66, 0.66, 0.66, 0.62, 0.53, 0.53, 0.59, 0.59, 0.62),
      (0.66, 0.66, 0.66, 0.66, 0.66, 0.66, 0.55, 0.51, 0.48, 0.48, 0.49, 0.58),
      (0.66, 0.65, 0.62, 0.59, 0.58, 0.56, 0.54, 0.51, 0.47, 0.46, 0.44, 0.46),
      (0.64, 0.59, 0.57, 0.56, 0.56, 0.55, 0.55, 0.53, 0.50, 0.48, 0.45, 0.44),
      (0.66, 0.64, 0.64, 0.63, 0.61, 0.58, 0.57, 0.56, 0.54, 0.50, 0.46, 0.44),
      (0.66, 0.66, 0.65, 0.65, 0.65, 0.63, 0.60, 0.56, 0.54, 0.50, 0.44, 0.40),
      (0.62, 0.62, 0.62, 0.63, 0.65, 0.64, 0.61, 0.54, 0.50, 0.47, 0.41, 0.36),
      (0.59, 0.60, 0.60, 0.61, 0.62, 0.62, 0.60, 0.53, 0.50, 0.47, 0.41, 0.35),
      (0.50, 0.53, 0.55, 0.59, 0.60, 0.59, 0.55, 0.51, 0.50, 0.47, 0.41, 0.36),
      (0.45, 0.49, 0.51, 0.56, 0.57, 0.57, 0.54, 0.51, 0.49, 0.47, 0.41, 0.35),
      (0.41, 0.42, 0.48, 0.51, 0.53, 0.54, 0.51, 0.49, 0.47, 0.45, 0.41, 0.35),
      (0.38, 0.36, 0.42, 0.43, 0.43, 0.43, 0.43, 0.44, 0.45, 0.45, 0.41, 0.34),
      (0.33, 0.29, 0.34, 0.38, 0.37, 0.36, 0.37, 0.38, 0.40, 0.41, 0.37, 0.29),
      (0.25, 0.22, 0.26, 0.31, 0.31, 0.27, 0.26, 0.27, 0.28, 0.30, 0.28, 0.20),
      (0.14, 0.16, 0.20, 0.21, 0.21, 0.19, 0.16, 0.15, 0.12, 0.13, 0.17, 0.17),
      (0.07, 0.13, 0.18, 0.15, 0.13, 0.11, 0.08, 0.07, 0.06, 0.11, 0.16, 0.19))
LIFT = 0.035


def ground(x, y):
    i, j = min(max((x - 12) / 2, 0), len(GZ) - 1.001), min(max((y - 234) / 2, 0), len(GZ[0]) - 1.001)
    a, b = int(i), int(j)
    s, t = i - a, j - b
    return 138 + (GZ[a][b] * (1 - s) + GZ[a + 1][b] * s) * (1 - t) + (GZ[a][b + 1] * (1 - s) + GZ[a + 1][b + 1] * s) * t


AX = math.atan2(39.9, 17.3)
UX = Vector((math.cos(AX), math.sin(AX)))
VX = Vector((UX.y, -UX.x))


def at(u, v):
    p = Vector((24.4, 193.3)) + UX * u + VX * v
    return p.x, p.y


WALL, EDGE = 46.55, 52.4
OUTLINE = [at(WALL, 2.4), at(EDGE, 2.4), (45.3, 252.3), (42.3, 252.3), at(EDGE, -11.2),       # doors, and the fork to the north
           at(EDGE, -22.5), (22.6, 251.6), (18.6, 252.2), (16.4, 253.0), (15.6, 250.9), (17.4, 248.9), at(WALL, -24.0)]
bm = bmesh.new()
bm.faces.new([bm.verts.new((x, y, 0)) for x, y in OUTLINE])
for axis, lo, hi in ((Vector((1, 0, 0)), 14, 50), (Vector((0, 1, 0)), 236, 254)):
    for k in range(lo, hi, 2):
        geom = bm.verts[:] + bm.edges[:] + bm.faces[:]
        bmesh.ops.bisect_plane(bm, geom=geom, plane_co=axis * k, plane_no=axis)
for f in bm.faces:
    if f.normal.z < 0:
        f.normal_flip()
bmesh.ops.triangulate(bm, faces=bm.faces[:])
rim = [e for e in bm.edges if e.is_boundary]
for v in bm.verts:
    v.co.z = ground(v.co.x, v.co.y) + LIFT
low = bmesh.ops.extrude_edge_only(bm, edges=rim)["geom"]        # a short edge down into the lawn
for v in low:
    if isinstance(v, bmesh.types.BMVert):
        v.co.z -= 0.25
bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
me = bpy.data.meshes.new("CCIS_north_walk")
bm.to_mesh(me)
n_tri = sum(len(p.vertices) - 2 for p in me.polygons)
if sum(p.normal.z * p.area for p in me.polygons) < 0:
    me.flip_normals()
bm.free()
me.materials.append(bpy.data.materials[MAT])
ob = bpy.data.objects.new("CCIS_north_walk", me)
bpy.data.objects["CCIS_building"].users_collection[0].objects.link(ob)
print("FCCISWALK built CCIS_north_walk", n_tri, "triangles, area", round(sum(p.area for p in me.polygons if p.normal.z > 0.9)), "m2")
