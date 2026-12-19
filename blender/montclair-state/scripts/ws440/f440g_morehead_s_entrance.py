"""Morehead Hall south door: a clean landing at the sill and a walk that joins the diagonal path (sbx-cesouth, Dec. 19).

Fault (eye level, 1.65 m, 5 m out): the door stands on the lawn. The landing's top (135.2) is at or under the
terrain (135.0 to 135.2 there), so only two of its corners show, as paving shards in the grass, and its top is 0.1 m
above the door's bottom. No walk reaches it.

Edits named objects only:
- `Morehead south entrance (secondary, 3i UNVERIFIED) landing`: its top at the door's sill (135.10), one flat plane.
- `Terrain_LiDAR_DTM_1m`: vertices under the landing and the new walk (grown 0.6 m) go 5 cm below them, so no grass
  shows through. Nothing else moves.
- new `SW_Morehead_S_entrance_walk`: a 1.5 m walk from the landing's front edge down to the diagonal walk
  (`OZ_walk_joints_auto_GN_UNVERIFIED`) at about (-34.6, -77.0), on the ground's own slope, in that walk's material.
Run: blender -b <model>.blend --python morehead_s_entrance.py -- [--save out.blend]
"""
import sys
import bpy
import bmesh
from mathutils import Vector

ARGS = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
LANDING = "Morehead south entrance (secondary, 3i UNVERIFIED) landing"
DOOR = "Morehead south entrance (secondary, 3i UNVERIFIED) door leaves"
TERRAIN = "Terrain_LiDAR_DTM_1m"
WALK = "OZ_walk_joints_auto_GN_UNVERIFIED"
SILL = 135.10
WIDTH = 1.5

ob = bpy.data.objects
land, door, terr, walk = ob[LANDING], ob[DOOR], ob[TERRAIN], ob[WALK]
dg = bpy.context.evaluated_depsgraph_get()
sc = bpy.context.scene


def wbox(o):
    cs = [o.matrix_world @ Vector(c) for c in o.bound_box]
    return [min(c[k] for c in cs) for k in range(3)], [max(c[k] for c in cs) for k in range(3)]


def ground(x, y, skip):
    """Height of the first surface below (x, y) that is not one of `skip`."""
    o = Vector((x, y, 200.0))
    for _ in range(8):
        hit, loc, n, i, h, m = sc.ray_cast(dg, o, Vector((0, 0, -1)))
        if not hit:
            return None
        if h.name not in skip and not h.name.startswith("Morehead"):
            return loc.z
        o = loc - Vector((0, 0, 0.01))
    return None


dlo, dhi = wbox(door)
assert abs(dlo[2] - SILL) < 0.05, f"door bottom {dlo[2]:.3f}: the model changed, check SILL"

# 1. the landing's top at the sill
me = land.data
mw, mi = land.matrix_world, land.matrix_world.inverted()
top = max((mw @ v.co).z for v in me.vertices)
for v in me.vertices:
    w = mw @ v.co
    if w.z > top - 0.05:
        w.z = SILL
        v.co = mi @ w
me.update()
llo, lhi = wbox(land)

# 2. the walk: from the landing's front edge (south, y = llo.y) at the door's middle to the diagonal walk
dx = (dlo[0] + dhi[0]) / 2
start = Vector((dx, llo[1], SILL))
end_xy = Vector((-34.6, -77.0))
skip = {TERRAIN, LANDING}
gz = ground(end_xy.x, end_xy.y, {TERRAIN, LANDING})
assert gz is not None
end = Vector((end_xy.x, end_xy.y, gz + 0.01))
axis = (end.xy - start.xy).normalized()
side = Vector((-axis.y, axis.x)) * (WIDTH / 2)
N = 10
verts, faces = [], []
for i in range(N + 1):
    t = i / N
    c = start.lerp(end, t)
    for s in (-1, 1):
        p = c.xy + side * s
        verts.append((p.x, p.y, c.z))
for i in range(N):
    a = 2 * i
    faces.append((a, a + 1, a + 3, a + 2))
wm = bpy.data.meshes.new("SW_Morehead_S_entrance_walk")
wm.from_pydata(verts, [], faces)
wmats = [m for m in walk.evaluated_get(dg).data.materials if m] or [s.material for s in land.material_slots if s.material]
wm.materials.append(wmats[0])  # the diagonal walk's own material (its geometry nodes set it), else the landing's
wo = bpy.data.objects.new("SW_Morehead_S_entrance_walk", wm)
for c in land.users_collection:
    c.objects.link(wo)
# faces up
bm = bmesh.new(); bm.from_mesh(wm)
for f in bm.faces:
    f.normal_update()
    if f.normal.z < 0:
        f.normal_flip()
bm.to_mesh(wm); bm.free()


def walk_z(x, y):
    """Height of the new walk at (x, y), or None off it (grown 0.6 m)."""
    p = Vector((x, y)) - start.xy
    L = (end.xy - start.xy).length
    t = p.dot(axis)
    d = abs(p.dot(Vector((-axis.y, axis.x))))
    if -0.6 <= t <= L + 0.6 and d <= WIDTH / 2 + 0.6:
        return start.z + (end.z - start.z) * min(max(t / L, 0), 1)
    return None


# 3. the terrain 5 cm under the landing and the walk
tm, tw, ti = terr.data, terr.matrix_world, terr.matrix_world.inverted()
moved = 0
for v in tm.vertices:
    w = tw @ v.co
    if not (llo[0] - 2 < w.x < lhi[0] + 2 and end.y - 2 < w.y < lhi[1] + 1):
        continue
    want = None
    if llo[0] - 0.6 <= w.x <= lhi[0] + 0.6 and llo[1] - 0.6 <= w.y <= lhi[1] + 0.6:
        want = SILL - 0.05
    z = walk_z(w.x, w.y)
    if z is not None:
        want = min(want, z - 0.05) if want is not None else z - 0.05
    if want is not None and w.z > want:
        w.z = want; v.co = ti @ w; moved += 1
tm.update()
print(f"MOREHEAD_S landing top {SILL}, walk {len(faces)} quads to z {end.z:.2f}, terrain vertices lowered {moved}")

if "--save" in ARGS:
    bpy.ops.wm.save_as_mainfile(filepath=ARGS[ARGS.index("--save") + 1], copy=True)
